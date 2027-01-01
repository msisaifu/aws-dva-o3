# DynamoDB lab: from zero to advanced

**Domains:** Development with AWS Services, Security, Testing and Deployment, Troubleshooting and Optimization

In this lab you build the data layer of a small online shop. You start with one product in one table. By the end you have orders that can be searched in two ways, purchases that never oversell, sales totals that update themselves, and an AWS SAM template for all of it. The code is in **Python, Node.js and Rust**, so choose the one you like.

```flow
**Levels 1 to 2:** items, then keys, Query and Scan
**Levels 3 to 4:** the first function, then a second way to search
**Levels 5 to 7:** safe updates | all-or-nothing purchases | bulk loading
**Levels 8 to 9:** react to changes with a stream, and expire old items
**Levels 10 to 11:** capacity, backups and alarms, then infrastructure as code
```

New to Lambda? Do the Lambda lab first. This one explains DynamoDB in full and moves quickly through roles and functions.

## Objectives

- [ ] Create tables, and choose partition and sort keys from the questions an application asks
- [ ] Measure the difference between a Query and a Scan
- [ ] Add a global secondary index, and know when only a local one will do
- [ ] Prevent lost updates and overselling with conditions and transactions
- [ ] Handle pages, unprocessed items and duplicate stream records
- [ ] Calculate capacity, and tell the causes of throttling apart

## Level 0: Get ready

### What you need

- An AWS account that you use for learning, never one that runs real systems
- An IAM identity that can manage DynamoDB, Lambda, IAM, SQS, CloudWatch and CloudFormation. Don't use the root user.
- AWS CLI version 2, `zip`, and a terminal running bash or zsh. On Windows, use WSL.
- For Level 11 only, the [AWS SAM CLI](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html)

> **Choose your language** with the tabs on any code block: Python, Node.js or Rust. The code changes, and the AWS commands stay the same. Stay with one language until the end.

::: python
Nothing else to install. The Lambda runtime already includes `boto3`, the AWS SDK for Python.
:::

::: node
Nothing else to install. The Lambda runtime already includes version 3 of the AWS SDK for JavaScript.
:::

::: rust
Install [Rust](https://www.rust-lang.org/tools/install) and [Cargo Lambda](https://www.cargo-lambda.info/guide/installation.html). Check both with `cargo lambda --version`.
:::

> **Cost:** the tables use on-demand mode, so you pay for each request and for storage. This lab makes a few hundred small requests. Level 10 turns on point-in-time recovery, which is charged by table size, and these tables are tiny. Set up an AWS Budgets alert first, and always finish with the clean-up.

### Step 0.1: Make a folder and a settings file

```bash
mkdir -p ~/dva-dynamodb-lab
cd ~/dva-dynamodb-lab
```

::: python
Save this as `lab.env`:

```bash
export AWS_REGION=ap-southeast-1
export AWS_PAGER=""
export ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
export RUNTIME=python3.13
```
:::

::: node
Save this as `lab.env`:

```bash
export AWS_REGION=ap-southeast-1
export AWS_PAGER=""
export ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
export RUNTIME=nodejs24.x
```
:::

::: rust
Save this as `lab.env`:

```bash
export AWS_REGION=ap-southeast-1
export AWS_PAGER=""
export ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
export RUNTIME=provided.al2023
```
:::

Load the settings:

```bash
source lab.env
```

Check which account and identity you are using:

```bash
aws sts get-caller-identity
```

If the ARN ends in `:root`, stop and switch to another identity.

> **Each time you open a new terminal**, run `cd ~/dva-dynamodb-lab` and then `source lab.env`.

- [ ] The command shows the account and identity you expected

## Level 1: One table, one item

**Goal:** create, read, change and accidentally damage an item.

A **table** holds **items**, and an item is a set of **attributes**. Only the key must be the same in every item. Everything else can differ from one item to the next.

### Step 1.1: Create a table

Create the table:

```bash
aws dynamodb create-table --table-name dva-lab-products \
  --attribute-definitions AttributeName=productId,AttributeType=S \
  --key-schema AttributeName=productId,KeyType=HASH \
  --billing-mode PAY_PER_REQUEST --query TableDescription.TableStatus
```

Wait until it is ready:

```bash
aws dynamodb wait table-exists --table-name dva-lab-products
```

- `HASH` means **partition key**. DynamoDB uses its value to decide where to store the item.
- `attribute-definitions` lists only attributes used in keys. `S` means string.
- `PAY_PER_REQUEST` is **on-demand mode**: no capacity to plan.

### Step 1.2: Write and read an item

Save this as `mug.json`:

```json
{
  "productId": { "S": "p-1" },
  "name": { "S": "Coffee mug" },
  "priceCents": { "N": "1800" },
  "stock": { "N": "5" }
}
```

Write the item:

```bash
aws dynamodb put-item --table-name dva-lab-products --item file://mug.json
```

Read it back:

```bash
aws dynamodb get-item --table-name dva-lab-products --key '{"productId": {"S": "p-1"}}'
```

Every value carries its type, and numbers travel as text so that no digits are lost. The SDKs can hide this format, as you will see in Level 3.

### Step 1.3: Change it safely, then unsafely

Change only the price:

```bash
aws dynamodb update-item --table-name dva-lab-products \
  --key '{"productId": {"S": "p-1"}}' \
  --update-expression "SET priceCents = :price" \
  --expression-attribute-values '{":price": {"N": "1950"}}' \
  --return-values UPDATED_NEW
```

Now write the price with `put-item`:

```bash
aws dynamodb put-item --table-name dva-lab-products \
  --item '{"productId": {"S": "p-1"}, "priceCents": {"N": "1950"}}'
```

Read the item:

```bash
aws dynamodb get-item --table-name dva-lab-products --key '{"productId": {"S": "p-1"}}'
```

The name and the stock are gone. `update-item` changes the attributes you mention. `put-item` **replaces the whole item**, without a warning. Put it back, then try to rename it:

```bash
aws dynamodb put-item --table-name dva-lab-products --item file://mug.json
```

Try to change the name:

```bash
aws dynamodb update-item --table-name dva-lab-products \
  --key '{"productId": {"S": "p-1"}}' \
  --update-expression "SET name = :name" \
  --expression-attribute-values '{":name": {"S": "Blue coffee mug"}}'
```

This fails with a `ValidationException`, because `name` is a **reserved word**. Give it a stand-in that starts with `#`:

```bash
aws dynamodb update-item --table-name dva-lab-products \
  --key '{"productId": {"S": "p-1"}}' \
  --update-expression "SET #n = :name" \
  --expression-attribute-names '{"#n": "name"}' \
  --expression-attribute-values '{":name": {"S": "Blue coffee mug"}}' \
  --return-values ALL_NEW
```

- [ ] You can explain what happened to the name and the stock
- [ ] You know what `#n` and `:name` are for

> **Exam link:** `GetItem` is **eventually consistent** by default, so it may miss a write from a moment ago. Add `--consistent-read` for the latest value, at twice the read cost.

## Level 2: Keys, Query and Scan

**Goal:** design keys from questions, and measure what a good key saves.

The shop asks two questions: "What did this customer order, newest first?" and "What does this warehouse still have to send?" This level answers the first one.

### Step 2.1: Create a table with two-part keys

Create the table:

```bash
aws dynamodb create-table --table-name dva-lab-orders \
  --attribute-definitions AttributeName=customerId,AttributeType=S \
    AttributeName=orderId,AttributeType=S \
  --key-schema AttributeName=customerId,KeyType=HASH AttributeName=orderId,KeyType=RANGE \
  --billing-mode PAY_PER_REQUEST --query TableDescription.TableStatus
```

Wait until it is ready:

```bash
aws dynamodb wait table-exists --table-name dva-lab-orders
```

`RANGE` means **sort key**. Orders with the same `customerId` are stored together, sorted by `orderId`. Each order ID starts with its date, such as `2026-12-08#0035`, so sorting by ID also sorts by date.

### Step 2.2: Add 100 orders

Save this as `seed.sh`:

```bash
#!/bin/bash
set -e
for part in 0 1 2 3; do
  awk -v part="$part" 'BEGIN {
    split("SYD MEL BNE", place, " ")
    text = sprintf("%370s", ""); gsub(/ /, "x", text)
    printf "{\"dva-lab-orders\": ["
    for (i = part * 25; i < part * 25 + 25; i++) {
      day = sprintf("2026-12-%02d", int(i / 5) + 1)
      open = (i % 4 == 0)
      printf "%s{\"PutRequest\": {\"Item\": {", (i > part * 25 ? ", " : "")
      printf "\"customerId\": {\"S\": \"c-%d\"}, ", i % 5 + 1
      printf "\"orderId\": {\"S\": \"%s#%04d\"}, ", day, i
      printf "\"warehouse\": {\"S\": \"%s\"}, ", place[i % 3 + 1]
      printf "\"status\": {\"S\": \"%s\"}, ", (open ? "OPEN" : "SHIPPED")
      if (open) printf "\"openSince\": {\"S\": \"%s\"}, ", day
      printf "\"totalCents\": {\"N\": \"%d\"}, \"version\": {\"N\": \"1\"}, ", 1000 + i * 10
      printf "\"invoiceText\": {\"S\": \"%s\"}}}}", text
    }
    printf "]}"
  }' > "orders-$part.json"
  aws dynamodb batch-write-item --request-items "file://orders-$part.json"
done
```

```bash
chmod +x seed.sh
./seed.sh
```

A batch can hold up to **25** puts and deletes, so 100 orders need four. Each should print `"UnprocessedItems": {}`, meaning that nothing was left out. The long `invoiceText` makes the orders big enough to measure.

### Step 2.3: Ask with a Query

Get the three newest orders:

```bash
aws dynamodb query --table-name dva-lab-orders \
  --key-condition-expression "customerId = :c" \
  --expression-attribute-values '{":c": {"S": "c-1"}}' \
  --no-scan-index-forward --max-items 3 --query "Items[].orderId.S"
```

Get the ten orders from 10 to 19 December:

```bash
aws dynamodb query --table-name dva-lab-orders \
  --key-condition-expression "customerId = :c AND begins_with(orderId, :day)" \
  --expression-attribute-values '{":c": {"S": "c-1"}, ":day": {"S": "2026-12-1"}}' \
  --query "Items[].orderId.S"
```

The partition key always needs `=`. The sort key can also use `<`, `>`, `BETWEEN` and `begins_with`.

### Step 2.4: Compare it with a Scan

All three commands count orders of customer `c-1`, or the open ones:

A Query for the customer:

```bash
aws dynamodb query --table-name dva-lab-orders --select COUNT \
  --key-condition-expression "customerId = :c" \
  --expression-attribute-values '{":c": {"S": "c-1"}}' --return-consumed-capacity TOTAL \
  --query "{Found: Count, Read: ScannedCount, Units: ConsumedCapacity.CapacityUnits}"
```

A Scan with a filter for the customer:

```bash
aws dynamodb scan --table-name dva-lab-orders --select COUNT \
  --filter-expression "customerId = :c" \
  --expression-attribute-values '{":c": {"S": "c-1"}}' --return-consumed-capacity TOTAL \
  --query "{Found: Count, Read: ScannedCount, Units: ConsumedCapacity.CapacityUnits}"
```

A Query with a filter for the open orders:

```bash
aws dynamodb query --table-name dva-lab-orders --select COUNT \
  --key-condition-expression "customerId = :c" --filter-expression "#s = :open" \
  --expression-attribute-names '{"#s": "status"}' \
  --expression-attribute-values '{":c": {"S": "c-1"}, ":open": {"S": "OPEN"}}' \
  --return-consumed-capacity TOTAL \
  --query "{Found: Count, Read: ScannedCount, Units: ConsumedCapacity.CapacityUnits}"
```

| Command | Found | Read | Units |
| --- | --- | --- | --- |
| Query | 20 | 20 | 1.5 |
| Scan with a filter | 20 | 100 | 6 |
| Query with a filter | 5 | 20 | 1.5 |

- The Scan read all 100 orders and threw 80 away. With a million orders it would read a million.
- The last Query found fewer orders and cost the same as the first. **A filter runs after the read, so it never saves capacity.**

### Step 2.5: Get one page at a time

```bash
aws dynamodb query --table-name dva-lab-orders \
  --key-condition-expression "customerId = :c" --filter-expression "#s = :open" \
  --expression-attribute-names '{"#s": "status"}' \
  --expression-attribute-values '{":c": {"S": "c-1"}, ":open": {"S": "OPEN"}}' \
  --limit 3 --query "{Found: Count, Read: ScannedCount, Next: LastEvaluatedKey}"
```

It read three orders and found one that is open. `LastEvaluatedKey` says where it stopped. Send that back as `ExclusiveStartKey` to continue. A page can even be empty and still have more after it: **only a missing `LastEvaluatedKey` means the end.** DynamoDB also ends a page after reading 1 MB.

### Step 2.6: Several known items at once

A Query reads one customer. If you know the full keys of items from different customers, ask for them in one request:

```bash
aws dynamodb batch-get-item --query "[Responses.\"dva-lab-orders\"[].orderId.S, UnprocessedKeys]" \
  --request-items '{"dva-lab-orders": {
    "Keys": [
      {"customerId": {"S": "c-1"}, "orderId": {"S": "2026-12-01#0000"}},
      {"customerId": {"S": "c-2"}, "orderId": {"S": "2026-12-01#0001"}},
      {"customerId": {"S": "c-9"}, "orderId": {"S": "nothing"}}
    ],
    "ProjectionExpression": "orderId, totalCents"
  }}'
```

You get two orders. The third key doesn't exist, and that's no error: the item is just missing from the answer. The order of the answers isn't fixed either.

One request takes up to **100** items and returns up to 16 MB. If DynamoDB can't read some of them, it still answers with success and lists them in **`UnprocessedKeys`**. Ask again for those, after a growing pause. It isn't a transaction: for items that must belong to the same moment, use `TransactGetItems`.

- [ ] You can explain all three rows of the table
- [ ] You can say what `UnprocessedKeys` is for
- [ ] You know why `Limit` 3 returned fewer than three orders

## Level 3: Read from a function

**Goal:** return a customer's orders in pages, newest first.

### Step 3.1: Create a role that can only query

Save this as `trust.json`:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": { "Service": "lambda.amazonaws.com" },
      "Action": "sts:AssumeRole"
    }
  ]
}
```

Write a policy that allows only queries on the orders table:

```bash
cat > read-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "dynamodb:Query",
      "Resource": "arn:aws:dynamodb:${AWS_REGION}:${ACCOUNT_ID}:table/dva-lab-orders"
    }
  ]
}
EOF
```

Create the role:

```bash
aws iam create-role --role-name dva-lab-shop-role \
  --assume-role-policy-document file://trust.json --query Role.Arn
```

Let it write logs:

```bash
aws iam attach-role-policy --role-name dva-lab-shop-role \
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
```

Attach your own policy:

```bash
aws iam put-role-policy --role-name dva-lab-shop-role \
  --policy-name read-orders --policy-document file://read-policy.json
```

### Step 3.2: Write the function

::: python
Save this as `list_orders.py`:

```python
import os

import boto3
from boto3.dynamodb.conditions import Key

table = boto3.resource("dynamodb").Table(os.environ["ORDERS_TABLE"])


def handler(event, context):
    customer = event["customerId"]
    options = {}
    if event.get("next"):
        options["ExclusiveStartKey"] = {"customerId": customer, "orderId": event["next"]}
    page = table.query(
        KeyConditionExpression=Key("customerId").eq(customer),
        ProjectionExpression="orderId, #s, totalCents, version",
        ExpressionAttributeNames={"#s": "status"},
        ScanIndexForward=False,
        Limit=event.get("limit", 10),
        **options,
    )
    orders = [
        {**order, "totalCents": int(order["totalCents"]), "version": int(order["version"])}
        for order in page["Items"]
    ]
    return {"orders": orders, "next": page.get("LastEvaluatedKey", {}).get("orderId")}
```

The `resource` interface hides the type labels. It returns numbers as `Decimal`, which Lambda can't turn into JSON, so the code converts them with `int`.

Save this as `build.sh`:

```bash
#!/bin/bash
set -e
rm -rf dist
mkdir dist
zip -q dist/code.zip *.py
for name in list_orders ship_order place_order load_orders count_sales; do
  cp dist/code.zip "dist/$name.zip"
done
```
:::

::: node
Save this as `list_orders.mjs`:

```javascript
import { DynamoDBClient } from "@aws-sdk/client-dynamodb";
import { DynamoDBDocumentClient, QueryCommand } from "@aws-sdk/lib-dynamodb";

const client = DynamoDBDocumentClient.from(new DynamoDBClient({}));

export const handler = async ({ customerId, limit = 10, next }) => {
  const page = await client.send(new QueryCommand({
    TableName: process.env.ORDERS_TABLE,
    KeyConditionExpression: "customerId = :customer",
    ProjectionExpression: "orderId, #s, totalCents, version",
    ExpressionAttributeNames: { "#s": "status" },
    ExpressionAttributeValues: { ":customer": customerId },
    ScanIndexForward: false,
    Limit: limit,
    ExclusiveStartKey: next ? { customerId, orderId: next } : undefined,
  }));
  return { orders: page.Items, next: page.LastEvaluatedKey?.orderId ?? null };
};
```

The **document client** hides the type labels and gives you ordinary JavaScript values.

Save this as `build.sh`:

```bash
#!/bin/bash
set -e
rm -rf dist
mkdir dist
zip -q dist/code.zip *.mjs
for name in list_orders ship_order place_order load_orders count_sales; do
  cp dist/code.zip "dist/$name.zip"
done
```
:::

::: rust
Save this as `Cargo.toml`:

```toml
[package]
name = "dva-dynamodb-lab"
version = "0.1.0"
edition = "2024"

[dependencies]
aws-config = "1"
aws-sdk-dynamodb = "1"
lambda_runtime = "1"
serde = { version = "1", features = ["derive"] }
serde_dynamo = { version = "4", features = ["aws-sdk-dynamodb+1"] }
serde_json = "1"
tokio = { version = "1", features = ["macros", "time"] }
```

Save this as `src/lib.rs`:

```rust
use aws_config::BehaviorVersion;
use aws_sdk_dynamodb::{Client, error::DisplayErrorContext, types::AttributeValue};
use lambda_runtime::Error;

pub async fn client() -> Client {
    Client::new(&aws_config::load_defaults(BehaviorVersion::latest()).await)
}

pub fn setting(name: &str) -> String {
    std::env::var(name).unwrap_or_else(|_| panic!("{name} is not set"))
}

pub fn text(value: impl Into<String>) -> AttributeValue {
    AttributeValue::S(value.into())
}

pub fn number(value: impl ToString) -> AttributeValue {
    AttributeValue::N(value.to_string())
}

/// SDK errors print only "service error" unless you ask for the details.
pub fn explain(error: impl std::error::Error) -> Error {
    DisplayErrorContext(error).to_string().into()
}
```

Save this as `src/bin/list_orders.rs`:

```rust
use aws_sdk_dynamodb::Client;
use dva_dynamodb_lab::{client, explain, setting, text};
use lambda_runtime::{Error, LambdaEvent, run, service_fn};
use serde::{Deserialize, Serialize};

#[derive(Deserialize)]
#[serde(rename_all = "camelCase")]
struct Request {
    customer_id: String,
    limit: Option<i32>,
    next: Option<String>,
}

#[derive(Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
struct Order {
    order_id: String,
    status: String,
    total_cents: u64,
    version: u32,
}

#[derive(Serialize)]
struct Page {
    orders: Vec<Order>,
    next: Option<String>,
}

async fn handler(client: &Client, event: LambdaEvent<Request>) -> Result<Page, Error> {
    let Request { customer_id, limit, next } = event.payload;
    let mut query = client
        .query()
        .table_name(setting("ORDERS_TABLE"))
        .key_condition_expression("customerId = :customer")
        .projection_expression("orderId, #s, totalCents, version")
        .expression_attribute_names("#s", "status")
        .expression_attribute_values(":customer", text(&customer_id))
        .scan_index_forward(false)
        .limit(limit.unwrap_or(10));
    if let Some(order_id) = next {
        query = query
            .exclusive_start_key("customerId", text(customer_id))
            .exclusive_start_key("orderId", text(order_id));
    }
    let page = query.send().await.map_err(explain)?;
    let last = page.last_evaluated_key.as_ref().and_then(|key| key.get("orderId")?.as_s().ok().cloned());
    Ok(Page { orders: serde_dynamo::from_items(page.items.unwrap_or_default())?, next: last })
}

#[tokio::main]
async fn main() -> Result<(), Error> {
    let client = client().await;
    run(service_fn(|event| handler(&client, event))).await
}
```

The `serde_dynamo` library turns items into your own types.

Save this as `build.sh`:

```bash
#!/bin/bash
set -e
cargo lambda build --release --arm64 --output-format zip
rm -rf dist
mkdir dist
for folder in target/lambda/*/; do
  cp "${folder}bootstrap.zip" "dist/$(basename "$folder").zip"
done
```

The first build takes a few minutes, and later ones are quick.
:::

`#s` stands in for `status`, another reserved word. The projection makes the **answer** smaller, but like a filter it doesn't make the read cheaper.

### Step 3.3: Create it and turn the pages

Two helpers save typing from here on. Save this as `create-fn.sh`:

```bash
#!/bin/bash
set -e
file=$1
name="dva-lab-${file//_/-}"
aws lambda create-function --function-name "$name" \
  --runtime "$RUNTIME" --architectures arm64 --handler "$file.handler" \
  --role "arn:aws:iam::${ACCOUNT_ID}:role/$2" \
  --zip-file "fileb://dist/$file.zip" --timeout 15 --memory-size 256 \
  --environment "Variables={ORDERS_TABLE=dva-lab-orders,PRODUCTS_TABLE=dva-lab-products,SALES_TABLE=dva-lab-sales}" \
  --query FunctionName
aws lambda wait function-active-v2 --function-name "$name"
```

Save this as `call.sh`:

```bash
#!/bin/bash
aws lambda invoke --function-name "dva-lab-$1" --payload "$2" \
  --cli-binary-format raw-in-base64-out reply.json > /dev/null && cat reply.json && echo
```

Package the code:

```bash
chmod +x build.sh create-fn.sh call.sh
./build.sh
```

Create the function, once the new role is ready:

```bash
sleep 10
./create-fn.sh list_orders dva-lab-shop-role
```

Get the first page:

```bash
./call.sh list-orders '{"customerId": "c-1", "limit": 2}'
```

Use `next` to get the second page:

```bash
./call.sh list-orders '{"customerId": "c-1", "limit": 2, "next": "2026-12-19#0090"}'
```

The first page ends with `"next": "2026-12-19#0090"`. The second call continues from there with the next two older orders.

- [ ] The two pages don't repeat or skip an order

## Level 4: A second way to search

**Goal:** answer "What does this warehouse still have to send?" without a Scan.

`warehouse` isn't part of the key, so a Query on the table can't use it. A **global secondary index** (GSI) is a copy of the table, arranged by other keys, which DynamoDB keeps up to date.

### Step 4.1: Add the index

Save this as `index.json`:

```json
[
  {
    "Create": {
      "IndexName": "to-send",
      "KeySchema": [
        { "AttributeName": "warehouse", "KeyType": "HASH" },
        { "AttributeName": "openSince", "KeyType": "RANGE" }
      ],
      "Projection": {
        "ProjectionType": "INCLUDE",
        "NonKeyAttributes": ["totalCents"]
      }
    }
  }
]
```

Add the index to the table:

```bash
aws dynamodb update-table --table-name dva-lab-orders \
  --attribute-definitions AttributeName=warehouse,AttributeType=S \
    AttributeName=openSince,AttributeType=S \
  --global-secondary-index-updates file://index.json --query TableDescription.TableStatus
```

Make a small shortcut named `index_status`, which asks for the state of the index. This only saves the shortcut, so it prints nothing:

```bash
index_status() {
  aws dynamodb describe-table --table-name dva-lab-orders \
    --query "Table.GlobalSecondaryIndexes[0].IndexStatus" --output text
}
```

Use it to wait until the index is active:

```bash
until [ "$(index_status)" = "ACTIVE" ]; do sleep 15; done
index_status
```

DynamoDB is filling the index from the existing orders, which can take several minutes. The table keeps working meanwhile.

**Projection** says what the index copies. The keys of the index and the table are always included. Here `totalCents` is added, and the long `invoiceText` is left out to save storage and writes.

Each key of a global index can combine up to four attributes. You no longer have to glue values together into one attribute, as older examples do.

### Step 4.2: Use it

Query the index for one warehouse:

```bash
aws dynamodb query --table-name dva-lab-orders --index-name to-send \
  --key-condition-expression "warehouse = :w" \
  --expression-attribute-values '{":w": {"S": "SYD"}}' \
  --query "Items[].[openSince.S, orderId.S, totalCents.N]" --output text
```

Compare the number of items in the table and in the index:

```bash
aws dynamodb describe-table --table-name dva-lab-orders \
  --query "Table.[ItemCount, GlobalSecondaryIndexes[0].ItemCount]"
```

You see nine orders for Sydney, oldest first, and all of them are open. Shipped orders have no `openSince`, so they aren't in the index at all. This is a **sparse index**: small, cheap and already filtered. DynamoDB updates the two item counts about every six hours, so they may show zero today.

### Step 4.3: Find its limit

```bash
aws dynamodb query --table-name dva-lab-orders --index-name to-send --consistent-read \
  --key-condition-expression "warehouse = :w" \
  --expression-attribute-values '{":w": {"S": "SYD"}}' --select COUNT
```

A `ValidationException`: a GSI is updated a moment **after** the table, so it can't offer strongly consistent reads.

| | Global index (GSI) | Local index (LSI) |
| --- | --- | --- |
| Partition key | Any | Same as the table |
| When you can add it | Any time | Only when creating the table |
| Strongly consistent reads | No | Yes |
| Capacity | Its own | Shared with the table |
| Limit | 20 for each table, by default | 5 for each table, and 10 GB for each partition key value |

- [ ] The index shows only open orders
- [ ] You can name the one situation that needs an LSI

> **Exam link:** in provisioned mode, a GSI with too little write capacity **throttles writes to the table** too. IAM treats an index as its own resource, with an ARN that ends in `/index/to-send`.

## Level 5: Two people, one order

**Goal:** stop one person's change from silently overwriting another's.

```flow
Two staff members read an order at **version 1**
The first ships it, on the condition `version = 1`: it works, and the order is now version 2
The second tries the same with `version = 1`: DynamoDB **refuses**
The application shows the second person what changed
```

This is **optimistic locking**. Nothing is locked. The write just checks that the item is still the one you read.

### Step 5.1: Write the function

::: python
Save this as `ship_order.py`:

```python
import os

import boto3

table = boto3.resource("dynamodb").Table(os.environ["ORDERS_TABLE"])


def handler(event, context):
    expected = event["version"]
    try:
        table.update_item(
            Key={"customerId": event["customerId"], "orderId": event["orderId"]},
            UpdateExpression="SET #s = :shipped, version = :next REMOVE openSince",
            ConditionExpression="version = :expected",
            ExpressionAttributeNames={"#s": "status"},
            ExpressionAttributeValues={
                ":shipped": "SHIPPED", ":next": expected + 1, ":expected": expected,
            },
            ReturnValuesOnConditionCheckFailure="ALL_OLD",
        )
    except table.meta.client.exceptions.ConditionalCheckFailedException as error:
        current = error.response.get("Item")
        if not current:
            return {"result": "not found"}
        return {"result": "conflict", "currentVersion": int(current["version"]["N"])}
    return {"result": "shipped", "version": expected + 1}
```
:::

::: node
Save this as `ship_order.mjs`:

```javascript
import { DynamoDBClient } from "@aws-sdk/client-dynamodb";
import { DynamoDBDocumentClient, UpdateCommand } from "@aws-sdk/lib-dynamodb";

const client = DynamoDBDocumentClient.from(new DynamoDBClient({}));

export const handler = async ({ customerId, orderId, version }) => {
  try {
    await client.send(new UpdateCommand({
      TableName: process.env.ORDERS_TABLE,
      Key: { customerId, orderId },
      UpdateExpression: "SET #s = :shipped, version = :next REMOVE openSince",
      ConditionExpression: "version = :expected",
      ExpressionAttributeNames: { "#s": "status" },
      ExpressionAttributeValues: { ":shipped": "SHIPPED", ":next": version + 1, ":expected": version },
      ReturnValuesOnConditionCheckFailure: "ALL_OLD",
    }));
  } catch (error) {
    if (error.name !== "ConditionalCheckFailedException") throw error;
    if (!error.Item) return { result: "not found" };
    return { result: "conflict", currentVersion: Number(error.Item.version.N ?? error.Item.version) };
  }
  return { result: "shipped", version: version + 1 };
};
```

An item inside an error may still have its type labels, so the last lines accept both forms.
:::

::: rust
Save this as `src/bin/ship_order.rs`:

```rust
use aws_sdk_dynamodb::{
    Client, operation::update_item::UpdateItemError, types::ReturnValuesOnConditionCheckFailure,
};
use dva_dynamodb_lab::{client, explain, number, setting, text};
use lambda_runtime::{Error, LambdaEvent, run, service_fn};
use serde::Deserialize;
use serde_json::{Value, json};

#[derive(Deserialize)]
#[serde(rename_all = "camelCase")]
struct Request {
    customer_id: String,
    order_id: String,
    version: u32,
}

async fn handler(client: &Client, event: LambdaEvent<Request>) -> Result<Value, Error> {
    let Request { customer_id, order_id, version } = event.payload;
    let update = client
        .update_item()
        .table_name(setting("ORDERS_TABLE"))
        .key("customerId", text(customer_id))
        .key("orderId", text(order_id))
        .update_expression("SET #s = :shipped, version = :next REMOVE openSince")
        .condition_expression("version = :expected")
        .expression_attribute_names("#s", "status")
        .expression_attribute_values(":shipped", text("SHIPPED"))
        .expression_attribute_values(":next", number(version + 1))
        .expression_attribute_values(":expected", number(version))
        .return_values_on_condition_check_failure(ReturnValuesOnConditionCheckFailure::AllOld);
    let Err(error) = update.send().await else {
        return Ok(json!({ "result": "shipped", "version": version + 1 }));
    };
    let Some(UpdateItemError::ConditionalCheckFailedException(failure)) = error.as_service_error() else {
        return Err(explain(error));
    };
    let current = failure.item().and_then(|item| item.get("version")?.as_n().ok()?.parse::<u32>().ok());
    Ok(match current {
        Some(current) => json!({ "result": "conflict", "currentVersion": current }),
        None => json!({ "result": "not found" }),
    })
}

#[tokio::main]
async fn main() -> Result<(), Error> {
    let client = client().await;
    run(service_fn(|event| handler(&client, event))).await
}
```
:::

- `REMOVE openSince` also takes the order out of the `to-send` index.
- `ReturnValuesOnConditionCheckFailure` returns the item as it is now, which saves a second read.

Package the code:

```bash
./build.sh
```

Create the function:

```bash
./create-fn.sh ship_order dva-lab-shop-role
```

Try to ship an order:

```bash
./call.sh ship-order '{"customerId": "c-1", "orderId": "2026-12-01#0000", "version": 1}'
```

You get an error that includes `is not authorized to perform: dynamodb:UpdateItem`. The role may only query.

### Step 5.2: Allow the update and try again

Make a policy that allows `UpdateItem`:

```bash
sed 's/dynamodb:Query/dynamodb:UpdateItem/' read-policy.json > update-policy.json
```

Attach it to the role, and give IAM a few seconds to apply it:

```bash
aws iam put-role-policy --role-name dva-lab-shop-role \
  --policy-name update-orders --policy-document file://update-policy.json
sleep 15
```

Ship an open order:

```bash
./call.sh ship-order '{"customerId": "c-1", "orderId": "2026-12-05#0020", "version": 1}'
```

Ship it again with the old version number:

```bash
./call.sh ship-order '{"customerId": "c-1", "orderId": "2026-12-05#0020", "version": 1}'
```

Ship an order that doesn't exist:

```bash
./call.sh ship-order '{"customerId": "c-1", "orderId": "no-such-order", "version": 1}'
```

```text
{"result": "shipped", "version": 2}
{"result": "conflict", "currentVersion": 2}
{"result": "not found"}
```

A refused write still uses write capacity. If the first call still says "not authorized", wait a minute for the new permission to spread. If that doesn't help, change a setting, for example with `aws lambda update-function-configuration --function-name dva-lab-ship-order --timeout 16`. Lambda then starts a fresh environment. In our test, a function that had just been refused stayed refused for more than five minutes without this.

- [ ] The second call was refused, and nothing was overwritten

> **Exam link:** don't retry a `ConditionalCheckFailedException` unchanged. It would fail again. Read the item, decide, and then write with the new version. The SDKs retry throttling for you, but not this.

## Level 6: Sell the last mug once

**Goal:** save an order **and** reduce the stock, or do neither.

If the stock were reduced first and the second write failed, a mug would vanish. A **transaction** makes both changes or none.

### Step 6.1: Write the function

::: python
Save this as `place_order.py`:

```python
import os

import boto3

resource = boto3.resource("dynamodb")
client = resource.meta.client
ORDERS, PRODUCTS = os.environ["ORDERS_TABLE"], os.environ["PRODUCTS_TABLE"]


def handler(event, context):
    product = resource.Table(PRODUCTS).get_item(Key={"productId": event["productId"]})["Item"]
    order = {
        "customerId": event["customerId"],
        "orderId": f"{event['date']}#{event['requestId']}",
        "productId": event["productId"],
        "warehouse": "SYD",
        "status": "OPEN",
        "openSince": event["date"],
        "totalCents": product["priceCents"] * event["quantity"],
        "version": 1,
    }
    take_stock = {
        "TableName": PRODUCTS,
        "Key": {"productId": event["productId"]},
        "UpdateExpression": "SET stock = stock - :quantity",
        "ConditionExpression": "stock >= :quantity",
        "ExpressionAttributeValues": {":quantity": event["quantity"]},
    }
    save_order = {
        "TableName": ORDERS,
        "Item": order,
        "ConditionExpression": "attribute_not_exists(orderId)",
    }
    try:
        client.transact_write_items(
            ClientRequestToken=event["requestId"],
            TransactItems=[{"Update": take_stock}, {"Put": save_order}],
        )
    except client.exceptions.TransactionCanceledException as error:
        stock, saved = [reason["Code"] for reason in error.response["CancellationReasons"]]
        if saved == "ConditionalCheckFailed":
            return {"result": "already placed", "orderId": order["orderId"]}
        if stock == "ConditionalCheckFailed":
            return {"result": "out of stock"}
        raise
    return {"result": "placed", "orderId": order["orderId"]}
```
:::

::: node
Save this as `place_order.mjs`:

```javascript
import { DynamoDBClient } from "@aws-sdk/client-dynamodb";
import { DynamoDBDocumentClient, GetCommand, TransactWriteCommand } from "@aws-sdk/lib-dynamodb";

const client = DynamoDBDocumentClient.from(new DynamoDBClient({}));
const { ORDERS_TABLE, PRODUCTS_TABLE } = process.env;

export const handler = async ({ customerId, productId, quantity, date, requestId }) => {
  const { Item: product } = await client.send(new GetCommand({ TableName: PRODUCTS_TABLE, Key: { productId } }));
  const orderId = `${date}#${requestId}`;
  const takeStock = {
    TableName: PRODUCTS_TABLE,
    Key: { productId },
    UpdateExpression: "SET stock = stock - :quantity",
    ConditionExpression: "stock >= :quantity",
    ExpressionAttributeValues: { ":quantity": quantity },
  };
  const saveOrder = {
    TableName: ORDERS_TABLE,
    Item: {
      customerId, orderId, productId, warehouse: "SYD", status: "OPEN", openSince: date,
      totalCents: product.priceCents * quantity, version: 1,
    },
    ConditionExpression: "attribute_not_exists(orderId)",
  };
  try {
    await client.send(new TransactWriteCommand({
      ClientRequestToken: requestId,
      TransactItems: [{ Update: takeStock }, { Put: saveOrder }],
    }));
  } catch (error) {
    if (error.name !== "TransactionCanceledException") throw error;
    const [stock, saved] = error.CancellationReasons.map((reason) => reason.Code);
    if (saved === "ConditionalCheckFailed") return { result: "already placed", orderId };
    if (stock === "ConditionalCheckFailed") return { result: "out of stock" };
    throw error;
  }
  return { result: "placed", orderId };
};
```
:::

::: rust
Save this as `src/bin/place_order.rs`:

```rust
use aws_sdk_dynamodb::{
    Client,
    operation::transact_write_items::TransactWriteItemsError,
    types::{Put, TransactWriteItem, Update},
};
use dva_dynamodb_lab::{client, explain, number, setting, text};
use lambda_runtime::{Error, LambdaEvent, run, service_fn};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};

#[derive(Deserialize)]
#[serde(rename_all = "camelCase")]
struct Request {
    customer_id: String,
    product_id: String,
    quantity: u64,
    date: String,
    request_id: String,
}

#[derive(Deserialize)]
#[serde(rename_all = "camelCase")]
struct Product {
    price_cents: u64,
}

#[derive(Serialize)]
#[serde(rename_all = "camelCase")]
struct Order {
    customer_id: String,
    order_id: String,
    product_id: String,
    warehouse: &'static str,
    status: &'static str,
    open_since: String,
    total_cents: u64,
    version: u32,
}

async fn handler(client: &Client, event: LambdaEvent<Request>) -> Result<Value, Error> {
    let request = event.payload;
    let (orders, products) = (setting("ORDERS_TABLE"), setting("PRODUCTS_TABLE"));
    let found = client.get_item().table_name(&products).key("productId", text(&request.product_id));
    let item = found.send().await.map_err(explain)?.item.ok_or("no such product")?;
    let product: Product = serde_dynamo::from_item(item)?;

    let order_id = format!("{}#{}", request.date, request.request_id);
    let take_stock = Update::builder()
        .table_name(products)
        .key("productId", text(&request.product_id))
        .update_expression("SET stock = stock - :quantity")
        .condition_expression("stock >= :quantity")
        .expression_attribute_values(":quantity", number(request.quantity))
        .build()?;
    let order = Order {
        customer_id: request.customer_id,
        order_id: order_id.clone(),
        product_id: request.product_id,
        warehouse: "SYD",
        status: "OPEN",
        open_since: request.date,
        total_cents: product.price_cents * request.quantity,
        version: 1,
    };
    let save_order = Put::builder()
        .table_name(orders)
        .set_item(Some(serde_dynamo::to_item(order)?))
        .condition_expression("attribute_not_exists(orderId)")
        .build()?;
    let transaction = client
        .transact_write_items()
        .client_request_token(request.request_id)
        .transact_items(TransactWriteItem::builder().update(take_stock).build())
        .transact_items(TransactWriteItem::builder().put(save_order).build());

    let Err(error) = transaction.send().await else {
        return Ok(json!({ "result": "placed", "orderId": order_id }));
    };
    let reasons = match error.as_service_error() {
        Some(TransactWriteItemsError::TransactionCanceledException(canceled)) => canceled.cancellation_reasons(),
        _ => &[],
    };
    let refused = |at: usize| reasons.get(at).and_then(|r| r.code()) == Some("ConditionalCheckFailed");
    if refused(1) {
        return Ok(json!({ "result": "already placed", "orderId": order_id }));
    }
    if refused(0) {
        return Ok(json!({ "result": "out of stock" }));
    }
    Err(explain(error))
}

#[tokio::main]
async fn main() -> Result<(), Error> {
    let client = client().await;
    run(service_fn(|event| handler(&client, event))).await
}
```
:::

- The function reads the price from the table. Never trust a price that the caller sends.
- `CancellationReasons` has one entry for each action, in the same order, so you can tell which condition failed.
- `ClientRequestToken` makes a repeated request harmless for **10 minutes**. After that, `attribute_not_exists` still stops a duplicate, because the order ID is built from the request ID.

### Step 6.2: Allow it and buy the mugs

Write a policy for both tables:

```bash
cat > place-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["dynamodb:GetItem", "dynamodb:UpdateItem"],
      "Resource": "arn:aws:dynamodb:${AWS_REGION}:${ACCOUNT_ID}:table/dva-lab-products"
    },
    {
      "Effect": "Allow",
      "Action": ["dynamodb:PutItem", "dynamodb:BatchWriteItem"],
      "Resource": "arn:aws:dynamodb:${AWS_REGION}:${ACCOUNT_ID}:table/dva-lab-orders"
    }
  ]
}
EOF
```

Attach it to the role:

```bash
aws iam put-role-policy --role-name dva-lab-shop-role \
  --policy-name place-orders --policy-document file://place-policy.json
```

Package the code:

```bash
./build.sh
```

Give IAM a few seconds, then create the function:

```bash
sleep 15
./create-fn.sh place_order dva-lab-shop-role
```

There is no permission called `TransactWriteItems`. A transaction needs the permissions of the actions inside it. Five mugs are in stock, and each customer wants three:

The first customer buys three:

```bash
./call.sh place-order '{"customerId": "c-1", "productId": "p-1", "quantity": 3, "date": "2026-12-29", "requestId": "r-1"}'
```

Send the same request again:

```bash
./call.sh place-order '{"customerId": "c-1", "productId": "p-1", "quantity": 3, "date": "2026-12-29", "requestId": "r-1"}'
```

A second customer wants three:

```bash
./call.sh place-order '{"customerId": "c-2", "productId": "p-1", "quantity": 3, "date": "2026-12-29", "requestId": "r-2"}'
```

See how many are left:

```bash
aws dynamodb get-item --table-name dva-lab-products --consistent-read \
  --key '{"productId": {"S": "p-1"}}' --query Item.stock.N
```

The first call places the order. The second repeats it, as a nervous customer or an SDK retry would, and also reports `placed`, but nothing changes. The third is `out of stock`. Two mugs are left, not minus one.

- [ ] The repeated request didn't take more stock
- [ ] The refused order left no trace in either table

> **Exam link:** a transaction holds up to **100** actions and 4 MB, in one account and Region, and uses **twice** the capacity of ordinary writes. An error with `TransactionConflict` means that another request was changing the same item. That one is worth retrying.

## Level 7: Load many items

**Goal:** write a large batch, and handle the part that DynamoDB didn't get to.

`BatchWriteItem` isn't a transaction. It can succeed and still return some items in `UnprocessedItems`, usually because of throttling. Sending those again is your job.

::: python
Save this as `load_orders.py`:

```python
import os

import boto3

table = boto3.resource("dynamodb").Table(os.environ["ORDERS_TABLE"])


def handler(event, context):
    with table.batch_writer() as batch:
        for number in range(event["count"]):
            batch.put_item(Item={
                "customerId": event["customerId"],
                "orderId": f"2026-11-01#{number:04}",
                "warehouse": "PER",
                "status": "SHIPPED",
                "totalCents": 500,
                "version": 1,
            })
    return {"loaded": event["count"]}
```

`batch_writer` makes groups of 25 and sends unprocessed items again. With the lower-level `client`, you would write that loop yourself.
:::

::: node
Save this as `load_orders.mjs`:

```javascript
import { setTimeout as wait } from "node:timers/promises";
import { DynamoDBClient } from "@aws-sdk/client-dynamodb";
import { BatchWriteCommand, DynamoDBDocumentClient } from "@aws-sdk/lib-dynamodb";

const client = DynamoDBDocumentClient.from(new DynamoDBClient({}));
const table = process.env.ORDERS_TABLE;

async function write(requests) {
  let waiting = { [table]: requests };
  for (let attempt = 0; attempt < 6; attempt++) {
    const reply = await client.send(new BatchWriteCommand({ RequestItems: waiting }));
    waiting = reply.UnprocessedItems ?? {};
    if (!waiting[table]?.length) return;
    await wait(Math.random() * 100 * 2 ** attempt);
  }
  throw new Error(`${waiting[table].length} items were not written`);
}

export const handler = async ({ customerId, count }) => {
  const requests = Array.from({ length: count }, (_, number) => ({
    PutRequest: {
      Item: {
        customerId,
        orderId: `2026-11-01#${String(number).padStart(4, "0")}`,
        warehouse: "PER",
        status: "SHIPPED",
        totalCents: 500,
        version: 1,
      },
    },
  }));
  for (let start = 0; start < requests.length; start += 25) {
    await write(requests.slice(start, start + 25));
  }
  return { loaded: count };
};
```

The wait doubles each time and is partly random. That is **exponential backoff with jitter**.
:::

::: rust
Save this as `src/bin/load_orders.rs`:

```rust
use std::{collections::HashMap, time::Duration};

use aws_sdk_dynamodb::{
    Client,
    types::{PutRequest, WriteRequest},
};
use dva_dynamodb_lab::{client, explain, number, setting, text};
use lambda_runtime::{Error, LambdaEvent, run, service_fn};
use serde::Deserialize;
use serde_json::{Value, json};

#[derive(Deserialize)]
#[serde(rename_all = "camelCase")]
struct Request {
    customer_id: String,
    count: u32,
}

async fn write(client: &Client, table: &str, requests: &[WriteRequest]) -> Result<(), Error> {
    let mut waiting = HashMap::from([(table.to_string(), requests.to_vec())]);
    for attempt in 0..6 {
        let reply = client.batch_write_item().set_request_items(Some(waiting)).send().await.map_err(explain)?;
        waiting = reply.unprocessed_items.unwrap_or_default();
        if waiting.values().all(Vec::is_empty) {
            return Ok(());
        }
        tokio::time::sleep(Duration::from_millis(100 << attempt)).await;
    }
    Err("some items were not written".into())
}

async fn handler(client: &Client, event: LambdaEvent<Request>) -> Result<Value, Error> {
    let Request { customer_id, count } = event.payload;
    let order = |index: u32| -> Result<WriteRequest, Error> {
        let put = PutRequest::builder()
            .item("customerId", text(&customer_id))
            .item("orderId", text(format!("2026-11-01#{index:04}")))
            .item("warehouse", text("PER"))
            .item("status", text("SHIPPED"))
            .item("totalCents", number(500))
            .item("version", number(1))
            .build()?;
        Ok(WriteRequest::builder().put_request(put).build())
    };
    let requests = (0..count).map(order).collect::<Result<Vec<_>, _>>()?;
    let table = setting("ORDERS_TABLE");
    for batch in requests.chunks(25) {
        write(client, &table, batch).await?;
    }
    Ok(json!({ "loaded": count }))
}

#[tokio::main]
async fn main() -> Result<(), Error> {
    let client = client().await;
    run(service_fn(|event| handler(&client, event))).await
}
```

The wait doubles each time, which is **exponential backoff**. Busy systems also add a random part, called **jitter**.
:::

Package the code:

```bash
./build.sh
```

Create the function:

```bash
./create-fn.sh load_orders dva-lab-shop-role
```

Load 60 orders:

```bash
./call.sh load-orders '{"customerId": "c-9", "count": 60}'
```

Count them:

```bash
aws dynamodb query --table-name dva-lab-orders --select COUNT \
  --key-condition-expression "customerId = :c" \
  --expression-attribute-values '{":c": {"S": "c-9"}}' --query Count
```

- [ ] All 60 orders arrived

| | `BatchWriteItem` | `TransactWriteItems` |
| --- | --- | --- |
| Limit | 25 puts or deletes, 16 MB | 100 actions, 4 MB |
| All or nothing | No | Yes |
| Conditions and updates | No | Yes |
| Write capacity | Normal | Double |

## Level 8: React to changes

**Goal:** keep a sales total for each customer, and make it survive duplicates and bad data.

A **stream** records every change to a table for **24 hours**. Lambda reads it and passes your function batches of records. Changes to one item always arrive in order.

### Step 8.1: Turn on the stream and make a totals table

Turn on the stream:

```bash
aws dynamodb update-table --table-name dva-lab-orders \
  --stream-specification StreamEnabled=true,StreamViewType=NEW_IMAGE \
  --query TableDescription.TableStatus
```

Create the totals table:

```bash
aws dynamodb create-table --table-name dva-lab-sales \
  --attribute-definitions AttributeName=id,AttributeType=S \
  --key-schema AttributeName=id,KeyType=HASH \
  --billing-mode PAY_PER_REQUEST --query TableDescription.TableStatus
```

Wait until it is ready:

```bash
aws dynamodb wait table-exists --table-name dva-lab-sales
```

Find the stream's ARN:

```bash
STREAM_ARN=$(aws dynamodb describe-table --table-name dva-lab-orders \
  --query Table.LatestStreamArn --output text)
```

Create a queue for records that fail:

```bash
DLQ_URL=$(aws sqs create-queue --queue-name dva-lab-sales-failed --query QueueUrl --output text)
```

Keep the values in `lab.env`:

```bash
DLQ_ARN="arn:aws:sqs:${AWS_REGION}:${ACCOUNT_ID}:dva-lab-sales-failed"
echo "export STREAM_ARN=$STREAM_ARN DLQ_URL=$DLQ_URL DLQ_ARN=$DLQ_ARN" >> lab.env
```

`NEW_IMAGE` puts the item, as it is after the change, in each record. The other choices are `OLD_IMAGE`, `NEW_AND_OLD_IMAGES` and `KEYS_ONLY`.

### Step 8.2: Write the consumer

Lambda delivers each record **at least once**. If the function simply added to a total, a repeat would count the same order twice. So one transaction does two things: it remembers the record's `eventID`, and it adds to the total. A repeat fails the first part, so nothing is added.

::: python
Save this as `count_sales.py`:

```python
import logging
import os
import time

import boto3

log = logging.getLogger()
client = boto3.resource("dynamodb").meta.client
TABLE = os.environ["SALES_TABLE"]


def count(record):
    order = record["dynamodb"]["NewImage"]
    remember = {
        "TableName": TABLE,
        "Item": {"id": f"event#{record['eventID']}", "expiresAt": int(time.time()) + 2 * 86400},
        "ConditionExpression": "attribute_not_exists(id)",
    }
    add = {
        "TableName": TABLE,
        "Key": {"id": f"customer#{order['customerId']['S']}"},
        "UpdateExpression": "ADD orders :one, spentCents :total",
        "ExpressionAttributeValues": {":one": 1, ":total": int(order["totalCents"]["N"])},
    }
    try:
        client.transact_write_items(TransactItems=[{"Put": remember}, {"Update": add}])
    except client.exceptions.TransactionCanceledException as error:
        if error.response["CancellationReasons"][0]["Code"] != "ConditionalCheckFailed":
            raise


def handler(event, context):
    for record in event["Records"]:
        try:
            count(record)
        except Exception:
            log.exception("could not count %s", record["eventID"])
            return {"batchItemFailures": [{"itemIdentifier": record["dynamodb"]["SequenceNumber"]}]}
    return {"batchItemFailures": []}
```
:::

::: node
Save this as `count_sales.mjs`:

```javascript
import { DynamoDBClient } from "@aws-sdk/client-dynamodb";
import { DynamoDBDocumentClient, TransactWriteCommand } from "@aws-sdk/lib-dynamodb";

const client = DynamoDBDocumentClient.from(new DynamoDBClient({}));
const TableName = process.env.SALES_TABLE;

async function count({ eventID, dynamodb: { NewImage: order } }) {
  const remember = {
    TableName,
    Item: { id: `event#${eventID}`, expiresAt: Math.floor(Date.now() / 1000) + 2 * 86400 },
    ConditionExpression: "attribute_not_exists(id)",
  };
  const add = {
    TableName,
    Key: { id: `customer#${order.customerId.S}` },
    UpdateExpression: "ADD orders :one, spentCents :total",
    ExpressionAttributeValues: { ":one": 1, ":total": Number(order.totalCents.N) },
  };
  try {
    await client.send(new TransactWriteCommand({ TransactItems: [{ Put: remember }, { Update: add }] }));
  } catch (error) {
    if (error.CancellationReasons?.[0].Code !== "ConditionalCheckFailed") throw error;
  }
}

export const handler = async ({ Records }) => {
  for (const record of Records) {
    try {
      await count(record);
    } catch (error) {
      console.error("could not count", record.eventID, error);
      return { batchItemFailures: [{ itemIdentifier: record.dynamodb.SequenceNumber }] };
    }
  }
  return { batchItemFailures: [] };
};
```
:::

::: rust
Save this as `src/bin/count_sales.rs`:

```rust
use std::time::{SystemTime, UNIX_EPOCH};

use aws_sdk_dynamodb::{
    Client,
    operation::transact_write_items::TransactWriteItemsError,
    types::{Put, TransactWriteItem, Update},
};
use dva_dynamodb_lab::{client, explain, number, setting, text};
use lambda_runtime::{Error, LambdaEvent, run, service_fn};
use serde_json::{Value, json};

async fn count(client: &Client, record: &Value) -> Result<(), Error> {
    let order = &record["dynamodb"]["NewImage"];
    let customer = order["customerId"]["S"].as_str().ok_or("customerId is missing")?;
    let total = order["totalCents"]["N"].as_str().ok_or("totalCents is missing")?;
    let event_id = record["eventID"].as_str().ok_or("eventID is missing")?;
    let expires_at = SystemTime::now().duration_since(UNIX_EPOCH)?.as_secs() + 2 * 86_400;

    let remember = Put::builder()
        .table_name(setting("SALES_TABLE"))
        .item("id", text(format!("event#{event_id}")))
        .item("expiresAt", number(expires_at))
        .condition_expression("attribute_not_exists(id)")
        .build()?;
    let add = Update::builder()
        .table_name(setting("SALES_TABLE"))
        .key("id", text(format!("customer#{customer}")))
        .update_expression("ADD orders :one, spentCents :total")
        .expression_attribute_values(":one", number(1))
        .expression_attribute_values(":total", number(total))
        .build()?;
    let transaction = client
        .transact_write_items()
        .transact_items(TransactWriteItem::builder().put(remember).build())
        .transact_items(TransactWriteItem::builder().update(add).build());
    let Err(error) = transaction.send().await else { return Ok(()) };
    let first_reason = match error.as_service_error() {
        Some(TransactWriteItemsError::TransactionCanceledException(canceled)) => {
            canceled.cancellation_reasons().first().and_then(|reason| reason.code())
        }
        _ => None,
    };
    if first_reason == Some("ConditionalCheckFailed") { Ok(()) } else { Err(explain(error)) }
}

async fn handler(client: &Client, event: LambdaEvent<Value>) -> Result<Value, Error> {
    for record in event.payload["Records"].as_array().into_iter().flatten() {
        if let Err(error) = count(client, record).await {
            println!("could not count {}: {error}", record["eventID"]);
            let number = &record["dynamodb"]["SequenceNumber"];
            return Ok(json!({ "batchItemFailures": [{ "itemIdentifier": number }] }));
        }
    }
    Ok(json!({ "batchItemFailures": [] }))
}

#[tokio::main]
async fn main() -> Result<(), Error> {
    let client = client().await;
    run(service_fn(|event| handler(&client, event))).await
}
```
:::

On an error the function stops and reports that record. Lambda keeps the earlier records and retries from the reported one. Without this **partial batch response**, one failure would repeat the whole batch.

### Step 8.3: Connect it to the stream

Write a policy for the stream, the totals table and the queue:

```bash
cat > sales-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["dynamodb:DescribeStream", "dynamodb:GetRecords", "dynamodb:GetShardIterator"],
      "Resource": "${STREAM_ARN}"
    },
    { "Effect": "Allow", "Action": "dynamodb:ListStreams", "Resource": "*" },
    {
      "Effect": "Allow",
      "Action": ["dynamodb:PutItem", "dynamodb:UpdateItem"],
      "Resource": "arn:aws:dynamodb:${AWS_REGION}:${ACCOUNT_ID}:table/dva-lab-sales"
    },
    { "Effect": "Allow", "Action": "sqs:SendMessage", "Resource": "${DLQ_ARN}" }
  ]
}
EOF
```

Create a role for the consumer:

```bash
aws iam create-role --role-name dva-lab-sales-role \
  --assume-role-policy-document file://trust.json --query Role.Arn
```

Let it write logs:

```bash
aws iam attach-role-policy --role-name dva-lab-sales-role \
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
```

Attach your own policy:

```bash
aws iam put-role-policy --role-name dva-lab-sales-role \
  --policy-name count-sales --policy-document file://sales-policy.json
```

Package the code:

```bash
./build.sh
```

Create the function, once the new role is ready:

```bash
sleep 15
./create-fn.sh count_sales dva-lab-sales-role
```

Save this as `filter.json`:

```json
{ "Filters": [{ "Pattern": "{\"eventName\": [\"INSERT\"]}" }] }
```

```bash
aws lambda create-event-source-mapping --function-name dva-lab-count-sales \
  --event-source-arn "$STREAM_ARN" --starting-position TRIM_HORIZON \
  --filter-criteria file://filter.json \
  --function-response-types ReportBatchItemFailures \
  --maximum-retry-attempts 2 --bisect-batch-on-function-error \
  --destination-config "{\"OnFailure\": {\"Destination\": \"${DLQ_ARN}\"}}" --query State
sleep 60
```

- The **filter** passes on only new orders. Shipping an order is a `MODIFY`, so it doesn't start the function, or cost anything.
- By default Lambda retries a failing record **until it expires**, which holds up everything behind it in that shard. Two retries and a failure queue prevent that.
- `TRIM_HORIZON` starts with the oldest record in the stream. `LATEST` would start with new ones.

### Step 8.4: Buy, ship and break something

Buy a mug:

```bash
./call.sh place-order '{"customerId": "c-3", "productId": "p-1", "quantity": 1, "date": "2026-12-29", "requestId": "r-3"}'
```

Ship that order:

```bash
./call.sh ship-order '{"customerId": "c-3", "orderId": "2026-12-29#r-3", "version": 1}'
```

Write a broken order, without a total:

```bash
aws dynamodb put-item --table-name dva-lab-orders \
  --item '{"customerId": {"S": "c-3"}, "orderId": {"S": "2026-12-29#broken"}}'
```

Buy another mug:

```bash
./call.sh place-order '{"customerId": "c-3", "productId": "p-1", "quantity": 1, "date": "2026-12-29", "requestId": "r-4"}'
```

Give the stream half a minute, then look at the customer's total:

```bash
sleep 30
aws dynamodb get-item --table-name dva-lab-sales --key '{"id": {"S": "customer#c-3"}}'
```

Read the message about the broken order:

```bash
aws sqs receive-message --queue-url "$DLQ_URL" --wait-time-seconds 10 \
  --query "Messages[0].Body" --output text
```

The total shows **two** orders worth 3600 cents. Shipping didn't add to it, and the broken order, which has no `totalCents`, didn't stop the one after it. If the total or the message isn't there yet, wait a moment and repeat the last two commands.

The message in the queue describes the failure and gives the position in the stream (`DDBStreamBatchInfo`), **not the item itself**. Use it to look up the record within 24 hours.

- [ ] The total counts each good order once
- [ ] The broken record ended up in the queue

> **Exam link:** "react to every change in a table" means DynamoDB Streams with Lambda. A growing `IteratorAge` metric means that the function can't keep up. Raise `ParallelizationFactor`, or make the function faster.

## Level 9: Let old items disappear

**Goal:** delete the remembered event IDs automatically and for free.

The sales table gains one `event#…` item for each order. They matter only while the stream could repeat a record, so the code gives each one an `expiresAt` two days ahead. **Time to Live** (TTL) does the deleting:

```bash
aws dynamodb update-time-to-live --table-name dva-lab-sales \
  --time-to-live-specification Enabled=true,AttributeName=expiresAt
```

Check the setting:

```bash
aws dynamodb describe-time-to-live --table-name dva-lab-sales
```

Add an item that has already expired:

```bash
aws dynamodb put-item --table-name dva-lab-sales \
  --item '{"id": {"S": "event#old"}, "expiresAt": {"N": "1700000000"}}'
```

List the items:

```bash
aws dynamodb scan --table-name dva-lab-sales --query "Items[].id.S"
```

`event#old` expired in 2023, and it is probably still in the list. TTL usually deletes within **a few days**, not at the exact moment. When it matters, filter expired items out as you read:

```bash
aws dynamodb scan --table-name dva-lab-sales \
  --filter-expression "attribute_not_exists(expiresAt) OR expiresAt > :now" \
  --expression-attribute-values "{\":now\": {\"N\": \"$(date +%s)\"}}" \
  --query "Items[].id.S"
```

- The value must be a **Number** holding Unix time in **seconds**. Milliseconds, or a text date, would never delete the item when you expect.
- TTL deletes use no write capacity. They do appear in a stream, which is useful for archiving.

- [ ] The second list leaves out `event#old`

## Level 10: Capacity, backups and alarms

**Goal:** size a table on paper, protect it from mistakes, and hear about throttling.

### Step 10.1: Calculate capacity

One **read unit** is one strongly consistent read of up to 4 KB, or two eventually consistent ones. One **write unit** is a write of up to 1 KB. Round **each item** up first, then multiply. Try these before you look at the answers:

| Each second | Working | Units |
| --- | --- | --- |
| 40 strongly consistent reads of 6 KB | 6 / 4 rounds up to 2; 2 × 40 | 80 RCU |
| 40 eventually consistent reads of 6 KB | Half of that | 40 RCU |
| 25 writes of 1.2 KB | 1.2 rounds up to 2; 2 × 25 | 50 WCU |
| 25 transactional writes of 1.2 KB | Double | 100 WCU |

Your Query in Level 2 fits too. A Query adds up its items and rounds **once**: about 9 KB rounds up to 3 blocks of 4 KB, and eventually consistent reads cost half, so 1.5.

| | On-demand | Provisioned |
| --- | --- | --- |
| You pay for | Requests | Capacity you set, used or not |
| Choose it for | New, unknown or spiky traffic; AWS's default advice | Steady, predictable traffic, with auto scaling |

### Step 10.2: Know why a table is throttled

One partition supports up to **3,000 read units and 1,000 write units** a second, in either mode. A key that needs more is a **hot key**, and it is throttled even when the table has plenty left.

| Sign | Likely cause | What helps |
| --- | --- | --- |
| Throttling across the table | Too little provisioned capacity | Auto scaling, or on-demand mode |
| Throttling on one key only | Hot key | A key with more variety, or a suffix such as `SYD#1` to `SYD#4` |
| Writes throttled, but the table has capacity | An under-provisioned GSI | More write capacity for the index |
| The same items are read again and again | Hot reads | A cache, such as DynamoDB Accelerator (DAX) |

In our index, all open orders of one warehouse share a key. That is fine for a shop of this size. For thousands of orders a second you would add a suffix. This is called **write sharding**. Its price: to read all open orders of Sydney, you then run one Query for each suffix, and combine the results.

### Step 10.3: Turn on backups and add alarms

Turn on point-in-time recovery:

```bash
aws dynamodb update-continuous-backups --table-name dva-lab-orders \
  --point-in-time-recovery-specification PointInTimeRecoveryEnabled=true \
  --query ContinuousBackupsDescription.PointInTimeRecoveryDescription.PointInTimeRecoveryStatus
```

Add an alarm for throttled writes:

```bash
aws cloudwatch put-metric-alarm --alarm-name dva-lab-orders-throttled \
  --namespace AWS/DynamoDB --metric-name WriteThrottleEvents \
  --dimensions Name=TableName,Value=dva-lab-orders \
  --statistic Sum --period 60 --evaluation-periods 1 --threshold 1 \
  --comparison-operator GreaterThanOrEqualToThreshold --treat-missing-data notBreaching
```

Add an alarm for a consumer that falls behind:

```bash
aws cloudwatch put-metric-alarm --alarm-name dva-lab-sales-behind \
  --namespace AWS/Lambda --metric-name IteratorAge \
  --dimensions Name=FunctionName,Value=dva-lab-count-sales \
  --statistic Maximum --period 60 --evaluation-periods 5 --threshold 60000 \
  --comparison-operator GreaterThanThreshold --treat-missing-data notBreaching
```

Check both alarms:

```bash
aws cloudwatch describe-alarms --alarm-name-prefix dva-lab \
  --query "MetricAlarms[].[AlarmName, StateValue]" --output text
```

**Point-in-time recovery** lets you go back to any second, up to about five minutes ago, for up to 35 days. It always restores to a **new table**, so your application must then be pointed at that one. The second alarm watches for a consumer more than a minute behind.

- [ ] You got all four calculations right
- [ ] Both alarms exist

## Level 11: Rebuild it with AWS SAM

**Goal:** describe the tables, functions and stream in one file.

It works for every language, because it uses the zip files that you already build. Save this as `template.yaml`:

```yaml
AWSTemplateFormatVersion: "2010-09-09"
Transform: AWS::Serverless-2016-10-31
Description: DVA lab - a small shop on DynamoDB

Parameters:
  Runtime:
    Type: String

Globals:
  Function:
    Runtime: !Ref Runtime
    Architectures: [arm64]
    Timeout: 15
    MemorySize: 256
    Environment:
      Variables:
        ORDERS_TABLE: !Ref OrdersTable
        PRODUCTS_TABLE: !Ref ProductsTable
        SALES_TABLE: !Ref SalesTable

Resources:
  ProductsTable:
    Type: AWS::Serverless::SimpleTable
    Properties:
      PrimaryKey:
        Name: productId
        Type: String

  OrdersTable:
    Type: AWS::DynamoDB::Table
    Properties:
      BillingMode: PAY_PER_REQUEST
      AttributeDefinitions:
        - { AttributeName: customerId, AttributeType: S }
        - { AttributeName: orderId, AttributeType: S }
        - { AttributeName: warehouse, AttributeType: S }
        - { AttributeName: openSince, AttributeType: S }
      KeySchema:
        - { AttributeName: customerId, KeyType: HASH }
        - { AttributeName: orderId, KeyType: RANGE }
      GlobalSecondaryIndexes:
        - IndexName: to-send
          KeySchema:
            - { AttributeName: warehouse, KeyType: HASH }
            - { AttributeName: openSince, KeyType: RANGE }
          Projection:
            ProjectionType: INCLUDE
            NonKeyAttributes: [totalCents]
      StreamSpecification:
        StreamViewType: NEW_IMAGE

  SalesTable:
    Type: AWS::DynamoDB::Table
    Properties:
      BillingMode: PAY_PER_REQUEST
      AttributeDefinitions:
        - { AttributeName: id, AttributeType: S }
      KeySchema:
        - { AttributeName: id, KeyType: HASH }
      TimeToLiveSpecification:
        AttributeName: expiresAt
        Enabled: true

  PlaceOrder:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri: dist/place_order.zip
      Handler: place_order.handler
      Policies:
        - Version: "2012-10-17"
          Statement:
            - Effect: Allow
              Action: [dynamodb:GetItem, dynamodb:UpdateItem]
              Resource: !GetAtt ProductsTable.Arn
            - Effect: Allow
              Action: dynamodb:PutItem
              Resource: !GetAtt OrdersTable.Arn

  CountSales:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri: dist/count_sales.zip
      Handler: count_sales.handler
      Policies:
        - DynamoDBWritePolicy:
            TableName: !Ref SalesTable
      Events:
        NewOrders:
          Type: DynamoDB
          Properties:
            Stream: !GetAtt OrdersTable.StreamArn
            StartingPosition: TRIM_HORIZON
            FunctionResponseTypes: [ReportBatchItemFailures]
            MaximumRetryAttempts: 2
            BisectBatchOnFunctionError: true
            FilterCriteria:
              Filters:
                - Pattern: '{"eventName": ["INSERT"]}'
            DestinationConfig:
              OnFailure:
                Type: SQS
                Destination: !GetAtt FailedSales.Arn

  FailedSales:
    Type: AWS::SQS::Queue

Outputs:
  ProductsTable:
    Value: !Ref ProductsTable
  SalesTable:
    Value: !Ref SalesTable
  PlaceOrder:
    Value: !Ref PlaceOrder
```

Load the settings, and check the template for mistakes:

```bash
source lab.env
sam validate --lint --region "$AWS_REGION"
```

Deploy the stack:

```bash
sam deploy --stack-name dva-lab-shop --region "$AWS_REGION" --resolve-s3 \
  --capabilities CAPABILITY_IAM --no-confirm-changeset \
  --parameter-overrides "Runtime=$RUNTIME"
```

Show its outputs:

```bash
aws cloudformation describe-stacks --stack-name dva-lab-shop \
  --query "Stacks[0].Outputs[].[OutputKey, OutputValue]" --output text
```

- `AWS::Serverless::SimpleTable` is a shortcut for a table with one partition key. It can't have a sort key, an index or a stream, so the orders table uses the full `AWS::DynamoDB::Table`.
- `DynamoDBWritePolicy` is a **SAM policy template**: ready-made permissions for one table.
- The `DynamoDB` event adds the stream permissions and the mapping. You need no `add-permission`, because Lambda **reads** the stream itself.

To try it, put a product in the new products table, then invoke the new function with `aws lambda invoke`, as `call.sh` does.

> **Careful with updates:** changing a table's keys in a template makes CloudFormation create a **new, empty table**. In real systems, add `DeletionPolicy: Retain` and `UpdateReplacePolicy: Retain` to tables that hold important data.

- [ ] The template passes validation, and the stack is created

## When something goes wrong

| What you see | Likely cause | What to do |
| --- | --- | --- |
| `ResourceNotFoundException` | Wrong table name or Region, or the table isn't ready | Run `source lab.env`, then the `wait` command |
| `ResourceInUseException` | The table exists, or is still changing | Wait until it is `ACTIVE` |
| `ValidationException` about a reserved keyword | An attribute such as `name` or `status` | Use a stand-in such as `#n` |
| `The provided key element does not match the schema` | A key part is missing or has the wrong type | Give the full key, with the right types |
| `AccessDeniedException` | The role lacks the action, or the index ARN | Compare the message with the policy |
| `ConditionalCheckFailedException` | The item changed, exists or is missing | Read it again, then decide |
| `TransactionCanceledException` | A condition failed, or another request had the item | Look at `CancellationReasons` |
| `ProvisionedThroughputExceededException` or `ThrottlingException` | Too much traffic for the table, index or one key | Back off and retry, then look for a hot key |
| `Decimal is not JSON serializable` | Python returns DynamoDB numbers as `Decimal` | Convert them with `int` or `float` |
| The stream function never runs | The mapping is new, disabled or filtered | Check its `State` and the filter |

## Clean up

Run this from the `~/dva-dynamodb-lab` folder. It deletes only what the lab created. If you skipped a level, ignore the "not found" messages for it.

### Step 1: Delete the SAM system

```bash
source lab.env
sam delete --stack-name dva-lab-shop --region "$AWS_REGION" --no-prompts
```

### Step 2: Delete the functions, the queue and the alarms

```bash
for id in $(aws lambda list-event-source-mappings --function-name dva-lab-count-sales \
  --query "EventSourceMappings[].UUID" --output text); do
  aws lambda delete-event-source-mapping --uuid "$id" --query State
done
for name in list-orders ship-order place-order load-orders count-sales; do
  aws lambda delete-function --function-name "dva-lab-$name"
  aws logs delete-log-group --log-group-name "/aws/lambda/dva-lab-$name"
done
aws sqs delete-queue --queue-url "$DLQ_URL"
aws cloudwatch delete-alarms --alarm-names dva-lab-orders-throttled dva-lab-sales-behind
```

### Step 3: Delete the tables and roles

```bash
for name in products orders sales; do
  aws dynamodb delete-table --table-name "dva-lab-$name" --query TableDescription.TableName
done
for role in dva-lab-shop-role dva-lab-sales-role; do
  for policy in $(aws iam list-role-policies --role-name "$role" \
    --query "PolicyNames[]" --output text); do
    aws iam delete-role-policy --role-name "$role" --policy-name "$policy"
  done
  aws iam detach-role-policy --role-name "$role" \
    --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
  aws iam delete-role --role-name "$role"
done
```

When a table with point-in-time recovery is deleted, DynamoDB keeps one **system backup** for 35 days, at no charge. It removes that by itself. To avoid it, turn point-in-time recovery off before you delete the table.

### Step 4: Check that nothing is left

```bash
aws dynamodb list-tables --query "TableNames[?starts_with(@, 'dva-lab')]"
aws lambda list-functions \
  --query "Functions[?starts_with(FunctionName, 'dva-lab')].FunctionName"
aws iam list-roles --query "Roles[?starts_with(RoleName, 'dva-lab')].RoleName"
```

All three should come back empty, unless you still have resources from another lab. A table can take a minute to disappear.

- [ ] No lab tables, functions or roles are left
- [ ] You checked the billing page a day later

## Flashcards

- What is the difference between `PutItem` and `UpdateItem`? :: `PutItem` replaces the whole item. `UpdateItem` changes only the attributes you name.
- Why would you write `#s` in an expression? :: To stand in for a reserved word, such as `status`.
- Does a filter expression reduce the capacity used? :: No. It runs after the items are read.
- How do you know that a Query has no more pages? :: The response has no `LastEvaluatedKey`.
- What is a sparse index? :: An index that holds only the items with its key attributes, such as open orders.
- Which index offers strongly consistent reads? :: A local secondary index, which must be created with the table.
- How does optimistic locking work? :: The write succeeds only if the version number is still the one you read.
- How long does a `ClientRequestToken` protect a transaction? :: 10 minutes.
- What must you do with `UnprocessedItems`? :: Send them again, with exponential backoff.
- Why must a stream consumer be idempotent? :: Lambda delivers each record at least once, so it may repeat.
- What happens to a failing stream record by default? :: Lambda retries it until it expires, and holds up the records behind it in the shard.
- What does a TTL attribute contain? :: A Number with Unix time in seconds. Deletion usually follows within a few days.

## Sources

- [Reserved words](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/ReservedWords.html)
- [Read and write operations](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/read-write-operations.html)
- [Query pagination](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/Query.Pagination.html)
- [Filter expressions](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/Query.FilterExpression.html)
- [Global secondary indexes](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/GSI.html)
- [Local secondary indexes](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/LSI.html)
- [Condition expressions](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/Expressions.ConditionExpressions.html)
- [Transactions](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/transaction-apis.html)
- [DynamoDB Streams](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/Streams.html)
- [Lambda parameters for DynamoDB streams](https://docs.aws.amazon.com/lambda/latest/dg/services-ddb-params.html)
- [Partial batch responses](https://docs.aws.amazon.com/lambda/latest/dg/services-ddb-batchfailurereporting.html)
- [Failed stream records](https://docs.aws.amazon.com/lambda/latest/dg/services-dynamodb-errors.html)
- [Time to Live](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/TTL.html)
- [Capacity modes](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/capacity-mode.html)
- [Partition key design](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/bp-partition-key-design.html)
- [Point-in-time recovery](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/PointInTimeRecovery_Howitworks.html)
- [Quotas](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/ServiceQuotas.html)

## Question 1

**Domain:** Troubleshooting and Optimization
**Topic:** Amazon DynamoDB

A table holds 2 million support tickets, with `ticketId` as its partition key. A page that lists one agent's tickets uses a Scan with a filter on `agentId`. It is slow and uses a lot of read capacity.

What should the developer do?

- A. Add a projection expression, so that fewer attributes are read
- B. Create a global secondary index with `agentId` as its partition key, and query it
- C. Create a local secondary index with `agentId` as its sort key
- D. Set a smaller `Limit` on the Scan

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** A Query on a GSI reads only that agent's tickets, and a GSI can be added to an existing table. A projection returns less data, but the Scan still reads and charges for every item. An LSI must be created with the table and keeps its partition key, so it would still need a `ticketId`. A smaller limit only splits the same work into more requests.

</details>

## Question 2

**Domain:** Development with AWS Services
**Topic:** Conditional writes

Two editors open the same article. Each saves changes with `PutItem`, and the first editor's work disappears. The team wants the second save to be refused, without holding locks.

Which solution meets these requirements?

- A. Read the article with strong consistency before each save
- B. Put each save in a `BatchWriteItem` request
- C. Store a version number, and write on the condition that it hasn't changed
- D. Turn on DynamoDB Streams and merge the two changes later

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** This is optimistic locking. The second write expects an old version, so its condition fails. A strongly consistent read shows the latest version at that moment, but another save can still happen before the write. Batches don't support conditions. A stream reports a change after it has happened, so it can't refuse one.

</details>

## Question 3

**Domain:** Development with AWS Services
**Topic:** Transactions

A function uses `TransactWriteItems` to charge a wallet and create a payment. The network sometimes fails after the request is sent, and the function tries again a few seconds later. Some customers are charged twice.

What is the simplest fix?

- A. Send the same `ClientRequestToken` with every attempt
- B. Use `BatchWriteItem` instead
- C. Turn off retries in the SDK
- D. Read the wallet again after each attempt

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** With the same token, a repeat of a successful request within 10 minutes changes nothing. A batch isn't all-or-nothing and can't include conditions or updates. Without retries, some payments would be lost instead. A later read may show that the wallet changed, but not reliably why, and another payment could have changed it.

</details>

## Question 4

**Domain:** Troubleshooting and Optimization
**Topic:** DynamoDB Streams

A Lambda function reads a DynamoDB stream with the default settings. One item with an unexpected format makes the function fail. Since then, no changes from the same shard have been processed, and `IteratorAge` keeps growing.

Which TWO changes would let processing continue and keep a record of the failure? (Select TWO.)

- A. Increase the function's memory
- B. Limit the number of retry attempts
- C. Change the stream view type to `KEYS_ONLY`
- D. Set an on-failure destination for the event source mapping
- E. Turn on point-in-time recovery

<details>
<summary>Answer</summary>

**Answer:** B, D

**Explanation:** By default, Lambda retries a failing batch until its records expire, and the shard waits. A retry limit lets it move on, and the destination keeps the details of what failed. More memory doesn't fix bad data. The view type changes what a record contains, not how failures are handled. Point-in-time recovery protects the table's data.

</details>

## Question 5

**Domain:** Development with AWS Services
**Topic:** Capacity

An application makes 80 eventually consistent reads each second. Each item is 7 KB. How many read capacity units does the table need?

- A. 40
- B. 80
- C. 140
- D. 160

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** 7 KB rounds up to two blocks of 4 KB, so one strongly consistent read uses 2 units. An eventually consistent read uses half, which is 1 unit, and 80 reads need 80. The answer 160 is for strongly consistent reads. The answer 40 treats each item as one block, and 140 multiplies before rounding.

</details>
