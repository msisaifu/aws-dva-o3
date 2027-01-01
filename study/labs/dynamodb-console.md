# DynamoDB lab in the AWS console

**Domains:** Development with AWS Services, Security, Testing and Deployment, Troubleshooting and Optimization

This is the console version of the DynamoDB lab. You build the data layer of a small online shop: products, orders that can be searched in two ways, purchases that never oversell, and sales totals that update themselves. You build it by clicking, with real screenshots of the important screens. **Every level starts with the theory, then you do it in the console.** All the code is in **Python and Node.js**.

```flow
**Levels 1 to 2:** items, then keys, Query and Scan
**Levels 3 to 4:** the first function, then a second way to search
**Levels 5 to 7:** safe updates | all-or-nothing purchases | bulk loading
**Levels 8 to 9:** react to changes with a stream, and expire old items
**Levels 10 to 11:** capacity, backups and alarms, then a template
```

The levels have the same numbers and topics as in the [CLI version](dynamodb.html). Doing both is good practice, but clean up one before you start the other, because they use the same names. Every level ends with a checklist, which is a good place to stop.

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
- An IAM identity that can manage DynamoDB, Lambda, IAM, SQS, S3, CloudWatch and CloudFormation. Don't use the root user.
- A web browser. A few steps need commands, and you run them in **AWS CloudShell**, a terminal inside the console. You install nothing.
- For Level 11 only, a way to make a zip file on your computer

New to Lambda? Do the [Lambda console lab](lambda-console.html) first. This one explains DynamoDB in full and moves quickly through roles and functions.

> **Choose your language** with the tabs on any code block: Python or Node.js. Stay with it until the end.

> **Cost:** the tables use on-demand mode, so you pay for each request and for storage. This lab makes a few hundred small requests. Level 10 turns on point-in-time recovery, which is charged by table size, and these tables are tiny. Set up an AWS Budgets alert first, and always finish with the clean-up.

### Step 0.1: Choose your Region and open CloudShell

1. Sign in to the AWS console, open the Region menu at the top right, and choose **Asia Pacific (Singapore)**, `ap-southeast-1`.
2. Choose the **CloudShell** icon at the top. When the terminal is ready, paste this:

```bash
mkdir -p ~/dva-dynamodb && cd ~/dva-dynamodb
export AWS_PAGER=""
aws sts get-caller-identity --query Account --output text
```

The last command prints your account number. The screenshots were taken in December 2026. AWS changes the console often, so a button may have moved. In the pictures and the text, `111122223333` stands for your account number. **Replace it with your own.**

If CloudShell closes later, run the first two lines again.

- [ ] CloudShell shows your account number

## Level 1: One table, one item

**Goal:** create, read, change and accidentally damage an item.

### Theory: Tables, items and attributes

A **table** holds **items**, and an item is a set of **attributes**. Only the key must be the same in every item. Everything else can differ from one item to the next.

The **partition key** decides where DynamoDB stores an item. If a table has only this key, each value can exist once.

There are two ways to write, and mixing them up destroys data:

| Action | What it does |
| --- | --- |
| `UpdateItem` | Changes only the attributes you mention |
| `PutItem` | **Replaces the whole item**, without a warning |

### Step 1.1: Create a table

1. In **DynamoDB**, open **Tables**, and choose **Create table**.
2. Enter `dva-lab-products` as the table name, and `productId` as the partition key. Leave the sort key empty.

![Name and partition key are all that a table needs.](images/dynamodb/create-products.webp)

3. Keep **Default settings**, and look at the list below them. **Capacity mode** is **On-demand**, so you don't plan any capacity.

![The default settings, with on-demand capacity.](images/dynamodb/table-settings.webp)

4. Choose **Create table**, and wait until its status is **Active**.

### Step 1.2: Write and read an item

1. Open **Explore items** in the menu on the left, and select `dva-lab-products`. Choose **Create item**.
2. Choose **JSON view**. Keep **View DynamoDB JSON** on, and replace everything with this:

```json
{
  "productId": { "S": "p-1" },
  "name": { "S": "Coffee mug" },
  "priceCents": { "N": "1800" },
  "stock": { "N": "5" }
}
```

![Every value carries its type: S for a string, N for a number.](images/dynamodb/item-json.webp)

3. Choose **Create item**.

![The item is saved. Below, the console scanned the table and shows what the read cost.](images/dynamodb/item-saved.webp)

Numbers travel as text so that no digits are lost. Turn the switch **View DynamoDB JSON** off when you open an item, and the type labels disappear. The SDKs can hide them too, as you will see in Level 3.

### Step 1.3: Try to damage it

1. Choose **Create item** again, and enter an item with the same key:

```json
{
  "productId": { "S": "p-1" },
  "priceCents": { "N": "1950" }
}
```

2. Choose **Create item**.

![The console refuses, because it adds a condition for you.](images/dynamodb/item-exists.webp)

That protection comes from the **console**, not from the table. A program that calls `PutItem` doesn't have it. Choose **Cancel**, and try the same in CloudShell:

```bash
aws dynamodb put-item --table-name dva-lab-products \
  --item '{"productId": {"S": "p-1"}, "priceCents": {"N": "1950"}}'
```

Read the item:

```bash
aws dynamodb get-item --table-name dva-lab-products --key '{"productId": {"S": "p-1"}}'
```

The name and the stock are gone.

3. In **Explore items**, choose **Run**, tick the item, and choose **Actions**, then **Delete items**. Then create the complete mug from Step 1.2 again.

### Step 1.4: Meet a reserved word

```bash
aws dynamodb update-item --table-name dva-lab-products \
  --key '{"productId": {"S": "p-1"}}' \
  --update-expression "SET name = :name" \
  --expression-attribute-values '{":name": {"S": "Blue coffee mug"}}'
```

```text
Invalid UpdateExpression: Attribute name is a reserved keyword; reserved keyword: name
```

Give the name a stand-in that starts with `#`:

```bash
aws dynamodb update-item --table-name dva-lab-products \
  --key '{"productId": {"S": "p-1"}}' \
  --update-expression "SET #n = :name" \
  --expression-attribute-names '{"#n": "name"}' \
  --expression-attribute-values '{":name": {"S": "Blue coffee mug"}}' \
  --return-values ALL_NEW
```

This time the price and the stock are still there, because `UpdateItem` changes only what you mention.

- [ ] You can explain what happened to the name and the stock in Step 1.3
- [ ] You know what `#n` and `:name` are for

> **Exam link:** `GetItem` is **eventually consistent** by default, so it may miss a write from a moment ago. Ask for a strongly consistent read to get the latest value, at twice the read cost.

## Level 2: Keys, Query and Scan

**Goal:** design keys from questions, and measure what a good key saves.

### Theory: Start with the questions

The shop asks two questions: "What did this customer order, newest first?" and "What does this warehouse still have to send?" This level answers the first one.

A key can have two parts. Items with the same **partition key** are stored together, sorted by the **sort key**. That gives you two ways to read:

| | Query | Scan |
| --- | --- | --- |
| Reads | One partition key value | The whole table |
| Needs | The partition key, with `=` | Nothing |
| Sort key | Can use `=`, `<`, `>`, `BETWEEN` and `begins_with` | Not used |

A **filter** runs **after** the read. It makes the answer smaller, but never cheaper.

A read also stops after 1 MB, or after the number of items in `Limit`. The answer then contains a `LastEvaluatedKey`. Send it back as `ExclusiveStartKey` to continue. A page can be empty and still have more after it: **only a missing `LastEvaluatedKey` means the end.**

### Step 2.1: Create a table with two-part keys

1. Create a table named `dva-lab-orders`. Use `customerId` as the partition key and `orderId` as the sort key. Keep **String** for both, and the default settings.

![The sort key keeps each customer's orders in order.](images/dynamodb/create-orders.webp)

Each order ID starts with its date, such as `2026-12-08#0035`, so sorting by ID also sorts by date.

### Step 2.2: Add 100 orders

When the table is **Active**, paste this into CloudShell:

```bash
cat > seed.sh <<'END'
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
END
```

Then run the script:

```bash
chmod +x seed.sh
./seed.sh
```

A batch can hold up to **25** puts and deletes, so 100 orders need four. Each should print `"UnprocessedItems": {}`, meaning that nothing was left out. The long `invoiceText` makes the orders big enough to measure.

### Step 2.3: Ask with a Query

1. In **Explore items**, select `dva-lab-orders`, and choose **Query**.
2. Enter `c-1` as the value of `customerId`, and tick **Sort descending**.

![A Query always names one partition key.](images/dynamodb/query-form.webp)

3. Choose **Run**.

![Twenty orders, newest first. All that was read was also returned.](images/dynamodb/query-result.webp)

4. Now change **Equal to** beside `orderId` to **Begins with**, and enter `2026-12-1`. You get the ten orders from 10 to 19 December. Then clear that value, and set it back to **Equal to**.

### Step 2.4: Add a filter, then compare a Scan

1. Open **Filters**. Enter `status`, **Equal to**, **String** and `OPEN`. Choose **Run**.

![Five orders returned, but twenty were read and paid for.](images/dynamodb/query-filter.webp)

2. Choose **Scan** at the top. Change the filter to `customerId`, **Equal to**, `c-1`, and run it.

![The same twenty orders, but the Scan read the whole table.](images/dynamodb/scan-filter.webp)

| Search | Returned | Read | Read units |
| --- | --- | --- | --- |
| Query | 20 | 20 | 1.5 |
| Query with a filter | 5 | 20 | 1.5 |
| Scan with a filter | 20 | 100 | 8 |

- The Scan read all 100 orders and threw 80 away. With a million orders it would read a million.
- The Query with a filter found fewer orders and cost the same as the first.
- The console reads in several pieces, so its Scan may cost a little more than one from the CLI.

> The console remembers your last search. If a result looks strange, choose **Reset** first.

- [ ] You can explain all three rows of the table
- [ ] You know how a program notices that there is another page

## Level 3: Read from a function

**Goal:** return a customer's orders in pages, newest first.

### Theory: Least privilege for a table

A function reaches a table with the permissions of its **execution role**. Give it only the actions it needs, on only that table. Here that is `dynamodb:Query` on `dva-lab-orders`. An index is a resource of its own, with an ARN that ends in `/index/` and its name.

The function uses `Limit` to make pages, and hands the last key to the caller as `next`.

### Step 3.1: Create a role that can only query

1. In **IAM**, create a role. Keep **AWS service**, and choose **Lambda** as the use case.
2. Search for `AWSLambdaBasicExecutionRole`, and tick it. It allows writing logs, and nothing else.
3. Name the role `dva-lab-shop-role`, and create it.
4. Open the new role. Choose **Add permissions**, then **Create inline policy**, then **JSON**. Use this, with your account number:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "dynamodb:Query",
      "Resource": "arn:aws:dynamodb:ap-southeast-1:111122223333:table/dva-lab-orders"
    }
  ]
}
```

5. Name it `read-orders`, and create it.

### Step 3.2: Create the function

You will create five functions in this lab, always in the same way. **Come back to this list each time**, and change only the name, the role, the variables and the code.

1. In **Lambda**, choose **Create function**, and name it `dva-lab-list-orders`.

::: python
2. Choose the runtime **Python 3.13**.
:::

::: node
2. Choose the runtime **Node.js 24.x**.
:::

3. Open **Additional settings**. Turn on **ARM64 architecture**.
4. Turn on **Custom execution role**. Choose **Use existing role**, and select `dva-lab-shop-role`. **Don't skip this**, or the console may create a role that can use most AWS services.
5. Create the function.
6. Open **Configuration**. Under **General configuration**, set the memory to 256 MB and the timeout to 15 seconds.
7. Under **Environment variables**, add `ORDERS_TABLE` with the value `dva-lab-orders`.

::: python
8. On the **Code** tab, replace everything in `lambda_function.py` with this, and choose **Deploy**:

```python
import os

import boto3
from boto3.dynamodb.conditions import Key

table = boto3.resource("dynamodb").Table(os.environ["ORDERS_TABLE"])


def lambda_handler(event, context):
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
:::

::: node
8. On the **Code** tab, replace everything in `index.mjs` with this, and choose **Deploy**:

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
:::

`#s` stands in for `status`, another reserved word. The projection makes the **answer** smaller, but like a filter it doesn't make the read cheaper.

### Step 3.3: Turn the pages

1. On the **Test** tab, enter `{"customerId": "c-1", "limit": 2}`, and choose **Test**. Open **Details**.

![The first page. At its end is the value for the next call.](images/dynamodb/page-result.webp)

2. The answer ends with `"next": "2026-12-19#0090"`. Send that back:

```json
{ "customerId": "c-1", "limit": 2, "next": "2026-12-19#0090" }
```

You get the next two older orders.

- [ ] The two pages don't repeat or skip an order

## Level 4: A second way to search

**Goal:** answer "What does this warehouse still have to send?" without a Scan.

### Theory: Secondary indexes

`warehouse` isn't part of the key, so a Query on the table can't use it. A **global secondary index** (GSI) is a copy of the table, arranged by other keys, which DynamoDB keeps up to date. The **projection** says which attributes it copies.

| | Global index (GSI) | Local index (LSI) |
| --- | --- | --- |
| Partition key | Any | Same as the table |
| When you can add it | Any time | Only when creating the table |
| Strongly consistent reads | No | Yes |
| Capacity | Its own | Shared with the table |
| Limit | 20 for each table, by default | 5 for each table, and 10 GB for each partition key value |

An item without the index's key attributes isn't in the index at all. Our shipped orders have no `openSince`, so the index holds only open ones. This is a **sparse index**: small, cheap and already filtered.

### Step 4.1: Add the index

1. In **Tables**, open `dva-lab-orders`. On the **Indexes** tab, choose **Create index**.
2. Name it `to-send`. Use `warehouse` as the partition key and `openSince` as the sort key.

![The index arranges the same orders by warehouse and date.](images/dynamodb/index-keys.webp)

The form offers to add more attributes. Each key of a global index can combine up to four, so you no longer have to glue values together into one attribute.

3. Keep the other settings, including the warm throughput. A higher value costs extra. Under **Attribute projections**, choose **Include**, and enter `totalCents`.

![The keys are always copied. We add one attribute, and leave out the long text.](images/dynamodb/index-projection.webp)

4. Choose **Create index**. DynamoDB now fills it from the existing orders. In our test that took nine minutes, even for 100 orders. The table keeps working meanwhile, so you can start Level 5 and come back.

### Step 4.2: Use it

1. When the index is **Active**, open **Explore items**, select `dva-lab-orders`, and choose **Query**.
2. Under **Select a table or index**, choose the index `to-send`. Enter `SYD` as `warehouse`, and choose **Run**.

![Nine open orders for Sydney, oldest first, for half a read unit.](images/dynamodb/index-result.webp)

If you already shipped a Sydney order in Level 5, you see one fewer.

- [ ] The index shows only open orders
- [ ] You can name the one situation that needs an LSI

> **Exam link:** in provisioned mode, a GSI with too little write capacity **throttles writes to the table** too. A GSI is updated a moment after the table, so it can't offer strongly consistent reads.

## Level 5: Two people, one order

**Goal:** stop one person's change from silently overwriting another's.

### Theory: Optimistic locking

```flow
Two staff members read an order at **version 1**
The first ships it, on the condition `version = 1`: it works, and the order is now version 2
The second tries the same with `version = 1`: DynamoDB **refuses**
The application shows the second person what changed
```

Nothing is locked. The write just checks that the item is still the one you read. A refused write still uses write capacity.

### Step 5.1: Create the function

Create `dva-lab-ship-order` as in Step 3.2, with the same role `dva-lab-shop-role` and the same variable `ORDERS_TABLE`. This is its code:

::: python
```python
import os

import boto3

table = boto3.resource("dynamodb").Table(os.environ["ORDERS_TABLE"])


def lambda_handler(event, context):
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

- `REMOVE openSince` also takes the order out of the `to-send` index.
- `ReturnValuesOnConditionCheckFailure` returns the item as it is now, which saves a second read.

Test it with this event:

```json
{ "customerId": "c-1", "orderId": "2026-12-05#0020", "version": 1 }
```

![The role may only query, so the update is refused.](images/dynamodb/update-denied.webp)

### Step 5.2: Allow the update and try again

1. Add another inline policy to `dva-lab-shop-role`. Name it `update-orders`:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "dynamodb:UpdateItem",
      "Resource": "arn:aws:dynamodb:ap-southeast-1:111122223333:table/dva-lab-orders"
    }
  ]
}
```

2. Back in the function, open **Configuration**, then **General configuration**, and change the timeout to 16 seconds.

> **Why change the timeout?** It makes Lambda start a fresh environment. In our test, the function that had just been refused stayed refused for more than five minutes after the policy was added. With a fresh environment it worked within seconds.

3. Send the same event twice. Then send it once more with `no-such-order` as the `orderId`.

| Call | Answer |
| --- | --- |
| First | `{"result": "shipped", "version": 2}` |
| Second | `{"result": "conflict", "currentVersion": 2}` |
| Unknown order | `{"result": "not found"}` |

![The second person learns that the order has changed. Nothing was overwritten.](images/dynamodb/conflict.webp)

- [ ] The second call was refused, and nothing was overwritten

> **Exam link:** don't retry a `ConditionalCheckFailedException` unchanged. It would fail again. Read the item, decide, and then write with the new version. The SDKs retry throttling for you, but not this.

## Level 6: Sell the last mug once

**Goal:** save an order **and** reduce the stock, or do neither.

### Theory: Transactions

If the stock were reduced first and the second write failed, a mug would vanish. A **transaction** makes both changes or none.

- There is no permission called `TransactWriteItems`. A transaction needs the permissions of the actions inside it.
- `ClientRequestToken` makes a repeated request harmless for **10 minutes**. After that, a condition on the order still stops a duplicate, because the order ID is built from the request ID.
- `CancellationReasons` has one entry for each action, in the same order, so you can tell which condition failed.

### Step 6.1: Allow it

Add a third inline policy to `dva-lab-shop-role`. Name it `place-orders`:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["dynamodb:GetItem", "dynamodb:UpdateItem"],
      "Resource": "arn:aws:dynamodb:ap-southeast-1:111122223333:table/dva-lab-products"
    },
    {
      "Effect": "Allow",
      "Action": ["dynamodb:PutItem", "dynamodb:BatchWriteItem"],
      "Resource": "arn:aws:dynamodb:ap-southeast-1:111122223333:table/dva-lab-orders"
    }
  ]
}
```

### Step 6.2: Create the function

Create `dva-lab-place-order` as in Step 3.2, with the role `dva-lab-shop-role`. It needs two variables: `ORDERS_TABLE` with `dva-lab-orders`, and `PRODUCTS_TABLE` with `dva-lab-products`.

::: python
```python
import os

import boto3

resource = boto3.resource("dynamodb")
client = resource.meta.client
ORDERS, PRODUCTS = os.environ["ORDERS_TABLE"], os.environ["PRODUCTS_TABLE"]


def lambda_handler(event, context):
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

The function reads the price from the table. Never trust a price that the caller sends.

### Step 6.3: Buy the mugs

Five mugs are in stock, and each customer wants three. Send this event twice:

```json
{ "customerId": "c-1", "productId": "p-1", "quantity": 3, "date": "2026-12-29", "requestId": "r-1" }
```

Then send a different customer's order:

```json
{ "customerId": "c-2", "productId": "p-1", "quantity": 3, "date": "2026-12-29", "requestId": "r-2" }
```

![Only two mugs are left, so the second customer gets a clear answer.](images/dynamodb/out-of-stock.webp)

The first call places the order. The second repeats it, as a nervous customer or an SDK retry would, and also reports `placed`, but nothing changes. The third is `out of stock`. Look at the mug in **Explore items**: its stock is 2, not minus one.

- [ ] The repeated request didn't take more stock
- [ ] The refused order left no trace in either table

> **Exam link:** a transaction holds up to **100** actions and 4 MB, in one account and Region, and uses **twice** the capacity of ordinary writes. An error with `TransactionConflict` means that another request was changing the same item. That one is worth retrying.

## Level 7: Load many items

**Goal:** write a large batch, and handle the part that DynamoDB didn't get to.

### Theory: A batch isn't a transaction

`BatchWriteItem` can succeed and still return some items in `UnprocessedItems`, usually because of throttling. Sending those again is your job.

| | `BatchWriteItem` | `TransactWriteItems` |
| --- | --- | --- |
| Limit | 25 puts or deletes, 16 MB | 100 actions, 4 MB |
| All or nothing | No | Yes |
| Conditions and updates | No | Yes |
| Write capacity | Normal | Double |

### Step 7.1: Create the function and run it

Create `dva-lab-load-orders` as in Step 3.2, with the role `dva-lab-shop-role` and the variable `ORDERS_TABLE`.

::: python
```python
import os

import boto3

table = boto3.resource("dynamodb").Table(os.environ["ORDERS_TABLE"])


def lambda_handler(event, context):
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

1. Test it with `{"customerId": "c-9", "count": 60}`. The answer is `{"loaded": 60}`.
2. Count the orders. In **Explore items**, query `dva-lab-orders` for the customer `c-9`, or use CloudShell:

```bash
aws dynamodb query --table-name dva-lab-orders --select COUNT \
  --key-condition-expression "customerId = :c" \
  --expression-attribute-values '{":c": {"S": "c-9"}}' --query Count
```

- [ ] All 60 orders arrived

## Level 8: React to changes

**Goal:** keep a sales total for each customer, and make it survive duplicates and bad data.

### Theory: Streams, repeats and bad records

A **stream** records every change to a table for **24 hours**. Lambda reads it and passes your function batches of records. Changes to one item always arrive in order.

- **Repeats:** Lambda delivers each record **at least once**. If the function simply added to a total, a repeat would count the same order twice. So one transaction does two things: it remembers the record's `eventID`, and it adds to the total. A repeat fails the first part, so nothing is added.
- **Bad records:** by default Lambda retries a failing record **until it expires**, which holds up everything behind it in that shard. A limit on retries and a failure queue prevent that.
- **Partial batch response:** the function reports the record that failed. Lambda keeps the earlier ones and retries from there.

### Step 8.1: Turn on the stream

1. Open the table `dva-lab-orders`, then the tab **Exports and streams**.
2. Beside **DynamoDB stream details**, choose **Turn on**. The one below it is for Kinesis, which is a different service.

![Two kinds of stream. We need the first.](images/dynamodb/stream-off.webp)

3. Choose **New image**, then **Turn on stream**.

![Each record will hold the item as it is after the change.](images/dynamodb/stream-type.webp)

### Step 8.2: Create the totals table, the queue and the role

1. In DynamoDB, create the table `dva-lab-sales` with the partition key `id`, and no sort key.
2. In **SQS**, choose **Create queue**. Keep **Standard**, name it `dva-lab-sales-failed`, and create it.
3. In IAM, create a role for Lambda with `AWSLambdaBasicExecutionRole`, as in Step 3.1. Name it `dva-lab-sales-role`, and add this inline policy with the name `count-sales`:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["dynamodb:DescribeStream", "dynamodb:GetRecords", "dynamodb:GetShardIterator"],
      "Resource": "arn:aws:dynamodb:ap-southeast-1:111122223333:table/dva-lab-orders/stream/*"
    },
    { "Effect": "Allow", "Action": "dynamodb:ListStreams", "Resource": "*" },
    {
      "Effect": "Allow",
      "Action": ["dynamodb:PutItem", "dynamodb:UpdateItem"],
      "Resource": "arn:aws:dynamodb:ap-southeast-1:111122223333:table/dva-lab-sales"
    },
    {
      "Effect": "Allow",
      "Action": "sqs:SendMessage",
      "Resource": "arn:aws:sqs:ap-southeast-1:111122223333:dva-lab-sales-failed"
    }
  ]
}
```

A stream has its own ARN, below the table's. Permission for the table doesn't include it.

### Step 8.3: Create the consumer

Create `dva-lab-count-sales` as in Step 3.2, but with the role **`dva-lab-sales-role`**. Its only variable is `SALES_TABLE` with the value `dva-lab-sales`.

::: python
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


def lambda_handler(event, context):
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

### Step 8.4: Connect it to the stream

1. On the function's page, open **Configuration**, then **Triggers**, and choose **Add trigger**. Select **DynamoDB** as the source.
2. In the table field, choose `dva-lab-orders` **from the list**. If you type the name and take the entry that starts with **Use:**, the form says "Invalid input".
3. Set **Starting position** to **Trim horizon**, which starts with the oldest record in the stream. **Latest** would start with new ones.
4. Open **Additional settings**, and set these:

| Setting | Value |
| --- | --- |
| On-failure destination | `arn:aws:sqs:ap-southeast-1:111122223333:dva-lab-sales-failed` |
| Retry attempts | `2` |
| Split batch on error | On |
| Report batch item failures | On |

![Two retries, then smaller batches, then the failure queue.](images/dynamodb/trigger-retries.webp)

5. Under **Filter criteria**, choose **Add**, and enter this. Then choose **Add** at the end of the page.

```json
{"eventName": ["INSERT"]}
```

The filter passes on only new orders. Shipping an order is a `MODIFY`, so it doesn't start the function, or cost anything. Wait until the trigger's state is **Enabled**.

### Step 8.5: Buy, ship and break something

1. Test `dva-lab-place-order` with this event:

```json
{ "customerId": "c-3", "productId": "p-1", "quantity": 1, "date": "2026-12-29", "requestId": "r-3" }
```

2. Test `dva-lab-ship-order` with this one:

```json
{ "customerId": "c-3", "orderId": "2026-12-29#r-3", "version": 1 }
```

3. In **Explore items**, create an item in `dva-lab-orders` that has no `totalCents`:

```json
{ "customerId": { "S": "c-3" }, "orderId": { "S": "2026-12-29#broken" } }
```

4. Test `dva-lab-place-order` again, with `r-4` as the `requestId`.
5. Wait a minute. Then open `dva-lab-sales` in **Explore items**.

![Two good orders, 3,600 cents, and one remembered event for each.](images/dynamodb/sales-items.webp)

The total shows **two** orders. Shipping didn't add to it, and the broken order didn't stop the one after it. The picture also shows `event#old`, which you add in the next level.

6. Find the address of the failure queue and save it. This prints nothing:

```bash
URL=$(aws sqs get-queue-url --queue-name dva-lab-sales-failed --query QueueUrl --output text)
```

Look at the message about the broken record:

```bash
aws sqs receive-message --queue-url "$URL" --wait-time-seconds 10 \
  --query "Messages[0].Body" --output text
```

It describes the failure and gives the position in the stream (`DDBStreamBatchInfo`), **not the item itself**. Use it to look up the record within 24 hours.

- [ ] The total counts each good order once
- [ ] The broken record ended up in the queue

> **Exam link:** "react to every change in a table" means DynamoDB Streams with Lambda. A growing `IteratorAge` metric means that the function can't keep up. Raise `ParallelizationFactor`, which the console calls **Concurrent batches per shard**, or make the function faster.

## Level 9: Let old items disappear

**Goal:** delete the remembered event IDs automatically and for free.

### Theory: Time to Live

The sales table gains one `event#…` item for each order. They matter only while the stream could repeat a record, so the code gives each one an `expiresAt` two days ahead. **Time to Live** (TTL) does the deleting.

- The value must be a **Number** holding Unix time in **seconds**. Milliseconds, or a text date, would never delete the item when you expect.
- TTL usually deletes within **a few days**, not at the exact moment. When it matters, filter expired items out as you read.
- TTL deletes use no write capacity. They do appear in a stream, which is useful for archiving.

### Step 9.1: Preview it, then turn it on

1. In **Explore items**, create an item in `dva-lab-sales` that expired in 2023:

```json
{ "id": { "S": "event#old" }, "expiresAt": { "N": "1700000000" } }
```

2. Open the table `dva-lab-sales`, then the tab **Settings**. Beside **Time to Live (TTL)**, choose **Turn on**.
3. Enter `expiresAt`, and choose **Run preview**.

![Before you turn it on, the preview shows what would be deleted by tomorrow.](images/dynamodb/ttl-preview.webp)

Only `event#old` is in the list. If you ever see too many items here, or none, the attribute has the wrong unit or type.

4. Choose **Turn on TTL**. The change can take up to an hour.

### Step 9.2: Read without the expired items

`event#old` is probably still in the table. This Scan leaves it out:

```bash
aws dynamodb scan --table-name dva-lab-sales \
  --filter-expression "attribute_not_exists(expiresAt) OR expiresAt > :now" \
  --expression-attribute-values "{\":now\": {\"N\": \"$(date +%s)\"}}" \
  --query "Items[].id.S"
```

- [ ] The preview listed only the expired item
- [ ] The Scan leaves out `event#old`

## Level 10: Capacity, backups and alarms

**Goal:** size a table on paper, protect it from mistakes, and hear about throttling.

### Theory: Calculate capacity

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

### Theory: Why a table is throttled

One partition supports up to **3,000 read units and 1,000 write units** a second, in either mode. A key that needs more is a **hot key**, and it is throttled even when the table has plenty left.

| Sign | Likely cause | What helps |
| --- | --- | --- |
| Throttling across the table | Too little provisioned capacity | Auto scaling, or on-demand mode |
| Throttling on one key only | Hot key | A key with more variety, or a suffix such as `SYD#1` to `SYD#4` |
| Writes throttled, but the table has capacity | An under-provisioned GSI | More write capacity for the index |
| The same items are read again and again | Hot reads | A cache, such as DynamoDB Accelerator (DAX) |

In our index, all open orders of one warehouse share a key. That is fine for a shop of this size. For thousands of orders a second you would add a suffix.

### Step 10.1: Turn on backups

1. Open the table `dva-lab-orders`, then the tab **Backups**. Beside **Point-in-time recovery (PITR)**, choose **Edit**.
2. Tick **Turn on point-in-time recovery**, and save.

![Any second of the last 35 days, or fewer if you choose so.](images/dynamodb/pitr.webp)

**Point-in-time recovery** lets you go back to any second, up to about five minutes ago. It always restores to a **new table**, so your application must then be pointed at that one.

### Step 10.2: Add an alarm for a slow consumer

1. In **CloudWatch**, open **Alarms**, and choose **Create alarm**, then **Select metric**.
2. Search for `IteratorAge dva-lab-count-sales`. Open **Lambda**, then **By Function Name**, tick the metric, and choose **Select metric**.
3. Set **Statistic** to **Maximum**, and keep 5 minutes. Under **Conditions**, keep **Greater**, and enter `60000`. The unit is milliseconds.

![The red line is the limit: a consumer more than a minute behind.](images/dynamodb/alarm.webp)

4. Choose **Next**. Remove the notification, choose **Next**, and confirm **Proceed without actions**. A real alarm should tell somebody.
5. Name it `dva-lab-sales-behind`, choose **Next**, and create it.

### Step 10.3: Add an alarm for throttling

CloudWatch offers only metrics that already have data. Your table was never throttled, so you can't find `WriteThrottleEvents` in the list. A command doesn't have that problem:

```bash
aws cloudwatch put-metric-alarm --alarm-name dva-lab-orders-throttled \
  --namespace AWS/DynamoDB --metric-name WriteThrottleEvents \
  --dimensions Name=TableName,Value=dva-lab-orders \
  --statistic Sum --period 60 --evaluation-periods 1 --threshold 1 \
  --comparison-operator GreaterThanOrEqualToThreshold --treat-missing-data notBreaching
```

Both alarms start as **Insufficient data**.

- [ ] You got all four calculations right
- [ ] Both alarms exist

## Level 11: Rebuild it from a template

**Goal:** describe the tables, functions and stream in one file.

### Theory: A shop in one template

You can't review clicks or repeat them exactly. **AWS SAM** describes the system in a template, and **AWS CloudFormation** creates it as one **stack**.

- `AWS::Serverless::SimpleTable` is a shortcut for a table with one partition key. It can't have a sort key, an index or a stream, so the orders table uses the full `AWS::DynamoDB::Table`.
- `DynamoDBWritePolicy` is a **SAM policy template**: ready-made permissions for one table.
- The `DynamoDB` event adds the stream permissions and the trigger.

> **Careful with updates:** changing a table's keys in a template makes CloudFormation create a **new, empty table**. In real systems, add `DeletionPolicy: Retain` and `UpdateReplacePolicy: Retain` to tables that hold important data.

### Step 11.1: Prepare the files

::: python
On your computer, make two zip files. Each contains one file named `lambda_function.py`, at the top of the zip and not in a folder:

| Zip file | Code from |
| --- | --- |
| `place_order.zip` | Step 6.2 |
| `count_sales.zip` | Step 8.3 |
:::

::: node
On your computer, make two zip files. Each contains one file named `index.mjs`, at the top of the zip and not in a folder:

| Zip file | Code from |
| --- | --- |
| `place_order.zip` | Step 6.2 |
| `count_sales.zip` | Step 8.3 |
:::

Save this as `template.yaml`:

```yaml
AWSTemplateFormatVersion: "2010-09-09"
Transform: AWS::Serverless-2016-10-31
Description: DVA lab - a small shop on DynamoDB

Parameters:
  Runtime:
    Type: String
    Default: python3.13
    AllowedValues: [python3.13, nodejs24.x]
  Handler:
    Type: String
    Default: lambda_function.lambda_handler
    AllowedValues: [lambda_function.lambda_handler, index.handler]
  CodeBucket:
    Type: String

Globals:
  Function:
    Runtime: !Ref Runtime
    Handler: !Ref Handler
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
      CodeUri:
        Bucket: !Ref CodeBucket
        Key: place_order.zip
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
      CodeUri:
        Bucket: !Ref CodeBucket
        Key: count_sales.zip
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

In **S3**, create a bucket. Its name must be unique in the world, so use `dva-lab-shop-code-` and some random letters and digits. Upload the three files into it. Below, `YOUR-BUCKET` stands for its name.

### Step 11.2: Make a role for CloudFormation

Without its own role, the stack would use all of your permissions. Make a narrow role first.

1. In IAM, create a role. Keep **AWS service**, choose **CloudFormation**, and select the use case **CloudFormation** below it. Name it `dva-lab-cfn-role`.
2. Add this inline policy with the name `build-the-shop`:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "ReadTheCode",
      "Effect": "Allow",
      "Action": "s3:GetObject",
      "Resource": "arn:aws:s3:::dva-lab-shop-code-*/*"
    },
    {
      "Sid": "UseTheSamTransform",
      "Effect": "Allow",
      "Action": "cloudformation:CreateChangeSet",
      "Resource": "arn:aws:cloudformation:ap-southeast-1:aws:transform/Serverless-2016-10-31"
    },
    {
      "Sid": "ManageTablesQueueAndFunctions",
      "Effect": "Allow",
      "Action": ["dynamodb:*", "sqs:*", "lambda:*"],
      "Resource": [
        "arn:aws:dynamodb:ap-southeast-1:*:table/dva-lab-shop-*",
        "arn:aws:sqs:ap-southeast-1:*:dva-lab-shop-*",
        "arn:aws:lambda:ap-southeast-1:*:function:dva-lab-shop-*"
      ]
    },
    {
      "Sid": "ConnectTheStream",
      "Effect": "Allow",
      "Action": [
        "lambda:CreateEventSourceMapping", "lambda:UpdateEventSourceMapping",
        "lambda:DeleteEventSourceMapping"
      ],
      "Resource": "*",
      "Condition": {
        "ArnLike": { "lambda:FunctionArn": "arn:aws:lambda:*:*:function:dva-lab-shop-*" }
      }
    },
    {
      "Sid": "WatchTheConnection",
      "Effect": "Allow",
      "Action": ["lambda:GetEventSourceMapping", "lambda:ListTags", "lambda:TagResource"],
      "Resource": "*"
    },
    {
      "Sid": "ManageTheFunctionRoles",
      "Effect": "Allow",
      "Action": [
        "iam:CreateRole", "iam:DeleteRole", "iam:GetRole", "iam:PassRole",
        "iam:AttachRolePolicy", "iam:DetachRolePolicy", "iam:GetRolePolicy",
        "iam:PutRolePolicy", "iam:DeleteRolePolicy", "iam:TagRole", "iam:UntagRole"
      ],
      "Resource": "arn:aws:iam::*:role/dva-lab-shop-*"
    }
  ]
}
```

Almost every resource starts with `dva-lab-shop-`, because CloudFormation begins its names with the stack's name. A trigger has no name of its own, so its statement has a condition on the function instead.

### Step 11.3: Create the stack

1. Open this **quick create** link, with your bucket's name in both places:

```text
https://ap-southeast-1.console.aws.amazon.com/cloudformation/home?region=ap-southeast-1#/stacks/create/review?templateURL=https://YOUR-BUCKET.s3.ap-southeast-1.amazonaws.com/template.yaml&stackName=dva-lab-shop&param_CodeBucket=YOUR-BUCKET
```

::: python
2. The bucket is already filled in. Keep `lambda_function.lambda_handler` and `python3.13`.
:::

::: node
2. The bucket is already filled in. Choose `index.handler` and `nodejs24.x`.
:::

3. Under **Permissions**, select `dva-lab-cfn-role`.
4. Read the three boxes at the end, tick them, and choose **Create stack**.
5. Open the **Resources** tab, and refresh it until everything is complete. It takes about a minute.

![Nine resources from one file. SAM added the two roles and the trigger.](images/dynamodb/stack-resources.webp)

### Step 11.4: Try it

1. On the **Outputs** tab, find the new products table. In **Explore items**, add the mug from Step 1.2 to it.
2. In Lambda, open the new function whose name starts with `dva-lab-shop-PlaceOrder`, and test it:

```json
{ "customerId": "c-1", "productId": "p-1", "quantity": 2, "date": "2026-12-30", "requestId": "s-1" }
```

3. After half a minute, the new sales table shows one order worth 3,600 cents.

- [ ] The stack is complete, and an order was counted

## When something goes wrong

| What you see | Likely cause | What to do |
| --- | --- | --- |
| `ResourceNotFoundException` | Wrong table name or Region, or the table isn't ready | Check the Region and the environment variables, and wait for **Active** |
| `An item with the primary key you provided already exists` | The console protects an existing item | Open that item and edit it |
| `ValidationException` about a reserved keyword | An attribute such as `name` or `status` | Use a stand-in such as `#n` |
| `The provided key element does not match the schema` | A key part is missing or has the wrong type | Give the full key, with the right types |
| `AccessDeniedException` | The role lacks the action, or the index ARN | Compare the message with the policy |
| Still `AccessDeniedException` after you added the policy | The running environment hasn't noticed | Change a setting such as the timeout, and test again |
| `KeyError` or a missing table name in the function | An environment variable is missing | Compare it with the step that creates the function |
| `ConditionalCheckFailedException` | The item changed, exists or is missing | Read it again, then decide |
| `TransactionCanceledException` | A condition failed, or another request had the item | Look at `CancellationReasons` |
| `ProvisionedThroughputExceededException` or `ThrottlingException` | Too much traffic for the table, index or one key | Back off and retry, then look for a hot key |
| `Invalid input` when you add the trigger | The table was typed, not chosen | Choose it from the list |
| The stream function never runs | The trigger is new, disabled or filtered | Check its state and the filter |
| A search shows strange results | The console remembered an old filter | Choose **Reset** |

## Clean up

Delete only what this lab created. Read the name in each box before you confirm, because a deletion can't be undone. If you skipped a level, skip its items here.

1. **Stack:** in CloudFormation, open `dva-lab-shop`, and choose **Delete stack**. Wait until it has gone. It needs `dva-lab-cfn-role`, so don't delete that role first.
2. **Bucket:** in S3, empty your `dva-lab-shop-code-` bucket, then delete it.
3. **Trigger and functions:** in Lambda, open `dva-lab-count-sales`, and delete its trigger. Then delete `dva-lab-list-orders`, `dva-lab-ship-order`, `dva-lab-place-order`, `dva-lab-load-orders` and `dva-lab-count-sales`.
4. **Queue:** in SQS, delete `dva-lab-sales-failed`.
5. **Alarms:** in CloudWatch, delete `dva-lab-orders-throttled` and `dva-lab-sales-behind`.
6. **Logs:** in CloudWatch, delete the log groups that start with `/aws/lambda/dva-lab-`, if they belong to this lab.
7. **Backups:** in DynamoDB, open `dva-lab-orders`, then **Backups**, and turn point-in-time recovery **off**. If you delete the table while it is on, DynamoDB keeps a system backup for 35 days. It is free, but it stays in your list.
8. **Tables:** delete `dva-lab-products`, `dva-lab-orders` and `dva-lab-sales`. If the page offers to delete their CloudWatch alarms too, that is fine. Don't create a backup.
9. **Roles:** in IAM, delete `dva-lab-shop-role`, `dva-lab-sales-role` and `dva-lab-cfn-role`.
10. **CloudShell:** run `rm -rf ~/dva-dynamodb`.

- [ ] No `dva-lab` table, function, queue, alarm, role, stack or bucket is left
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

- [Getting started with DynamoDB](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/GettingStartedDynamoDB.html)
- [Quick create links for stacks](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/cfn-console-create-stacks-quick-create-links.html)
- [AWS CloudShell](https://docs.aws.amazon.com/cloudshell/latest/userguide/welcome.html)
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
