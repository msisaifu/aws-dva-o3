# DynamoDB ল্যাব: শূন্য থেকে অ্যাডভান্সড

**Domains:** Development with AWS Services, Security, Testing and Deployment, Troubleshooting and Optimization

এই ল্যাবে আপনি একটি ছোট online shop-এর data layer বানাবেন। শুরু হবে একটি table-এ একটি product দিয়ে। শেষে থাকবে দুইভাবে খোঁজা যায় এমন order, এমন কেনাকাটা যাতে stock-এর বেশি কখনো বিক্রি হয় না, নিজে থেকে update হওয়া বিক্রির হিসাব, আর সবকিছুর জন্য একটি AWS SAM template। Code আছে **Python, Node.js ও Rust**-এ, আপনার পছন্দেরটি বেছে নিন।

```flow
**লেভেল 1 থেকে 2:** item, তারপর key, Query ও Scan
**লেভেল 3 থেকে 4:** প্রথম function, তারপর খোঁজার দ্বিতীয় উপায়
**লেভেল 5 থেকে 7:** নিরাপদ update | সব হবে অথবা কিছুই হবে না এমন কেনাকাটা | একসঙ্গে অনেক item লোড
**লেভেল 8 থেকে 9:** stream দিয়ে পরিবর্তনে সাড়া দেওয়া, আর পুরোনো item মুছে যাওয়া
**লেভেল 10 থেকে 11:** capacity, backup ও alarm, তারপর infrastructure as code
```

Lambda নতুন লাগছে? আগে Lambda ল্যাবটি করুন। এই ল্যাবে DynamoDB বিস্তারিত বোঝানো হয়েছে, আর role ও function-এর অংশ দ্রুত এগিয়েছে।

## Objectives

- [ ] Table তৈরি করা, এবং application-এর প্রশ্ন দেখে partition key ও sort key বেছে নেওয়া
- [ ] Query ও Scan-এর পার্থক্য মেপে দেখা
- [ ] একটি global secondary index যোগ করা, এবং কখন local index ছাড়া চলবে না তা জানা
- [ ] Condition ও transaction দিয়ে হারানো update ও অতিরিক্ত বিক্রি ঠেকানো
- [ ] Page, unprocessed item ও একাধিকবার আসা stream record সামলানো
- [ ] Capacity হিসাব করা, এবং throttling-এর কারণগুলো আলাদা করা

## লেভেল 0: প্রস্তুতি

### যা যা লাগবে

- শেখার জন্য আলাদা একটি AWS account। যে account-এ আসল system চলে, সেটি কখনো নয়।
- এমন একটি IAM identity, যা DynamoDB, Lambda, IAM, SQS, CloudWatch ও CloudFormation পরিচালনা করতে পারে। Root user ব্যবহার করবেন না।
- AWS CLI version 2, `zip`, এবং bash বা zsh চলে এমন terminal। Windows-এ WSL ব্যবহার করুন।
- শুধু লেভেল 11-এর জন্য [AWS SAM CLI](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html)

> যেকোনো code block-এর ওপরের ট্যাব থেকে **আপনার ভাষা বেছে নিন**: Python, Node.js বা Rust। Code বদলাবে, কিন্তু AWS command একই থাকবে। শেষ পর্যন্ত একটি ভাষাতেই থাকুন।

::: python
আর কিছু install করতে হবে না। Lambda runtime-এ Python-এর AWS SDK `boto3` আগে থেকেই আছে।
:::

::: node
আর কিছু install করতে হবে না। Lambda runtime-এ AWS SDK for JavaScript version 3 আগে থেকেই আছে।
:::

::: rust
[Rust](https://www.rust-lang.org/tools/install) এবং [Cargo Lambda](https://www.cargo-lambda.info/guide/installation.html) install করুন। `cargo lambda --version` চালিয়ে দুটিই যাচাই করুন।
:::

> **খরচ:** table-গুলো on-demand mode-এ চলে, তাই প্রতিটি request ও storage-এর জন্য খরচ হয়। এই ল্যাবে কয়েকশো ছোট request পাঠানো হয়। লেভেল 10-এ point-in-time recovery চালু হয়, যার খরচ table-এর আকার অনুযায়ী, আর এই table-গুলো খুবই ছোট। আগে একটি AWS Budgets alert সেট করুন, আর শেষে অবশ্যই পরিষ্কার করুন।

### ধাপ 0.1: একটি folder ও একটি settings file তৈরি করুন

```bash
mkdir -p ~/dva-dynamodb-lab
cd ~/dva-dynamodb-lab
```

::: python
এটি `lab.env` নামে সেভ করুন:

```bash
export AWS_REGION=ap-southeast-1
export AWS_PAGER=""
export ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
export RUNTIME=python3.13
```
:::

::: node
এটি `lab.env` নামে সেভ করুন:

```bash
export AWS_REGION=ap-southeast-1
export AWS_PAGER=""
export ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
export RUNTIME=nodejs24.x
```
:::

::: rust
এটি `lab.env` নামে সেভ করুন:

```bash
export AWS_REGION=ap-southeast-1
export AWS_PAGER=""
export ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
export RUNTIME=provided.al2023
```
:::

Settings load করুন:

```bash
source lab.env
```

কোন account ও identity ব্যবহার করছেন, দেখে নিন:

```bash
aws sts get-caller-identity
```

ARN-এর শেষে `:root` থাকলে থামুন এবং অন্য identity ব্যবহার করুন।

> **প্রতিবার নতুন terminal খুললে** `cd ~/dva-dynamodb-lab`, তারপর `source lab.env` চালান।

- [ ] Command-টি প্রত্যাশিত account ও identity দেখাচ্ছে

## লেভেল 1: একটি table, একটি item

**লক্ষ্য:** একটি item তৈরি করা, পড়া, বদলানো এবং ভুল করে নষ্ট করা।

একটি **table**-এ থাকে **item**, আর item হলো কিছু **attribute**-এর সমষ্টি। শুধু key সব item-এ একই ধরনের হতে হয়। বাকি সবকিছু item ভেদে আলাদা হতে পারে।

### ধাপ 1.1: একটি table তৈরি করুন

Table তৈরি করুন:

```bash
aws dynamodb create-table --table-name dva-lab-products \
  --attribute-definitions AttributeName=productId,AttributeType=S \
  --key-schema AttributeName=productId,KeyType=HASH \
  --billing-mode PAY_PER_REQUEST --query TableDescription.TableStatus
```

Table প্রস্তুত হওয়া পর্যন্ত অপেক্ষা করুন:

```bash
aws dynamodb wait table-exists --table-name dva-lab-products
```

- `HASH` মানে **partition key**। এর মান দেখে DynamoDB ঠিক করে item কোথায় রাখবে।
- `attribute-definitions`-এ শুধু key-তে ব্যবহৃত attribute থাকে। `S` মানে string।
- `PAY_PER_REQUEST` হলো **on-demand mode**: capacity নিয়ে পরিকল্পনা করতে হয় না।

### ধাপ 1.2: একটি item লিখুন ও পড়ুন

এটি `mug.json` নামে সেভ করুন:

```json
{
  "productId": { "S": "p-1" },
  "name": { "S": "Coffee mug" },
  "priceCents": { "N": "1800" },
  "stock": { "N": "5" }
}
```

Item-টি লিখুন:

```bash
aws dynamodb put-item --table-name dva-lab-products --item file://mug.json
```

সেটি আবার পড়ুন:

```bash
aws dynamodb get-item --table-name dva-lab-products --key '{"productId": {"S": "p-1"}}'
```

প্রতিটি মানের সঙ্গে তার type থাকে, আর সংখ্যা text হিসেবে যায়, যাতে কোনো অঙ্ক হারিয়ে না যায়। SDK এই format আড়াল করতে পারে, লেভেল 3-এ দেখবেন।

### ধাপ 1.3: নিরাপদে বদলান, তারপর অনিরাপদে

শুধু দাম বদলান:

```bash
aws dynamodb update-item --table-name dva-lab-products \
  --key '{"productId": {"S": "p-1"}}' \
  --update-expression "SET priceCents = :price" \
  --expression-attribute-values '{":price": {"N": "1950"}}' \
  --return-values UPDATED_NEW
```

এবার `put-item` দিয়ে দাম লিখুন:

```bash
aws dynamodb put-item --table-name dva-lab-products \
  --item '{"productId": {"S": "p-1"}, "priceCents": {"N": "1950"}}'
```

Item-টি পড়ুন:

```bash
aws dynamodb get-item --table-name dva-lab-products --key '{"productId": {"S": "p-1"}}'
```

নাম ও stock হারিয়ে গেছে। `update-item` শুধু উল্লেখ করা attribute বদলায়। `put-item` কোনো সতর্কতা ছাড়াই **পুরো item বদলে দেয়**। আগের item ফিরিয়ে দিন, তারপর নাম বদলানোর চেষ্টা করুন:

```bash
aws dynamodb put-item --table-name dva-lab-products --item file://mug.json
```

নাম বদলানোর চেষ্টা করুন:

```bash
aws dynamodb update-item --table-name dva-lab-products \
  --key '{"productId": {"S": "p-1"}}' \
  --update-expression "SET name = :name" \
  --expression-attribute-values '{":name": {"S": "Blue coffee mug"}}'
```

এটি `ValidationException` দিয়ে ব্যর্থ হয়, কারণ `name` একটি **reserved word**। এর জায়গায় `#` দিয়ে শুরু হওয়া একটি বিকল্প নাম দিন:

```bash
aws dynamodb update-item --table-name dva-lab-products \
  --key '{"productId": {"S": "p-1"}}' \
  --update-expression "SET #n = :name" \
  --expression-attribute-names '{"#n": "name"}' \
  --expression-attribute-values '{":name": {"S": "Blue coffee mug"}}' \
  --return-values ALL_NEW
```

- [ ] নাম ও stock-এর কী হয়েছিল ব্যাখ্যা করতে পারেন
- [ ] `#n` ও `:name` কীসের জন্য জানেন

> **পরীক্ষার জন্য:** `GetItem` default-এ **eventually consistent**, তাই একটু আগের write না-ও দেখাতে পারে। সর্বশেষ মান পেতে `--consistent-read` দিন, এতে পড়ার খরচ দ্বিগুণ।

## লেভেল 2: Key, Query ও Scan

**লক্ষ্য:** প্রশ্ন দেখে key ডিজাইন করা, এবং ভালো key কতটা বাঁচায় তা মাপা।

Shop-এর দুটি প্রশ্ন: "এই customer কী কী order করেছেন, নতুনগুলো আগে?" এবং "এই warehouse-এর এখনো কী কী পাঠানো বাকি?" এই লেভেলে প্রথমটির উত্তর মিলবে।

### ধাপ 2.1: দুই অংশের key দিয়ে table তৈরি করুন

Table তৈরি করুন:

```bash
aws dynamodb create-table --table-name dva-lab-orders \
  --attribute-definitions AttributeName=customerId,AttributeType=S \
    AttributeName=orderId,AttributeType=S \
  --key-schema AttributeName=customerId,KeyType=HASH AttributeName=orderId,KeyType=RANGE \
  --billing-mode PAY_PER_REQUEST --query TableDescription.TableStatus
```

Table প্রস্তুত হওয়া পর্যন্ত অপেক্ষা করুন:

```bash
aws dynamodb wait table-exists --table-name dva-lab-orders
```

`RANGE` মানে **sort key**। একই `customerId`-এর order একসঙ্গে থাকে, `orderId` অনুযায়ী সাজানো। প্রতিটি order ID শুরু হয় তারিখ দিয়ে, যেমন `2026-12-08#0035`, তাই ID অনুযায়ী সাজালে তারিখ অনুযায়ীও সাজানো হয়।

### ধাপ 2.2: 100টি order যোগ করুন

এটি `seed.sh` নামে সেভ করুন:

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

একটি batch-এ সর্বোচ্চ **25**টি put ও delete থাকতে পারে, তাই 100টি order-এর জন্য চারটি লাগে। প্রতিটি `"UnprocessedItems": {}` দেখাবে, অর্থাৎ কিছুই বাদ পড়েনি। লম্বা `invoiceText` থাকায় order-গুলো মাপার মতো বড় হয়।

### ধাপ 2.3: Query দিয়ে প্রশ্ন করুন

সবচেয়ে নতুন তিনটি order নিন:

```bash
aws dynamodb query --table-name dva-lab-orders \
  --key-condition-expression "customerId = :c" \
  --expression-attribute-values '{":c": {"S": "c-1"}}' \
  --no-scan-index-forward --max-items 3 --query "Items[].orderId.S"
```

10 থেকে 19 ডিসেম্বরের দশটি order নিন:

```bash
aws dynamodb query --table-name dva-lab-orders \
  --key-condition-expression "customerId = :c AND begins_with(orderId, :day)" \
  --expression-attribute-values '{":c": {"S": "c-1"}, ":day": {"S": "2026-12-1"}}' \
  --query "Items[].orderId.S"
```

Partition key-তে সব সময় `=` লাগে। Sort key-তে `<`, `>`, `BETWEEN` ও `begins_with`-ও চলে।

### ধাপ 2.4: Scan-এর সঙ্গে তুলনা করুন

তিনটি command-ই customer `c-1`-এর order গোনে, অথবা তার খোলা order:

Customer-এর জন্য একটি Query:

```bash
aws dynamodb query --table-name dva-lab-orders --select COUNT \
  --key-condition-expression "customerId = :c" \
  --expression-attribute-values '{":c": {"S": "c-1"}}' --return-consumed-capacity TOTAL \
  --query "{Found: Count, Read: ScannedCount, Units: ConsumedCapacity.CapacityUnits}"
```

Customer-এর filter দিয়ে একটি Scan:

```bash
aws dynamodb scan --table-name dva-lab-orders --select COUNT \
  --filter-expression "customerId = :c" \
  --expression-attribute-values '{":c": {"S": "c-1"}}' --return-consumed-capacity TOTAL \
  --query "{Found: Count, Read: ScannedCount, Units: ConsumedCapacity.CapacityUnits}"
```

খোলা order-এর filter দিয়ে একটি Query:

```bash
aws dynamodb query --table-name dva-lab-orders --select COUNT \
  --key-condition-expression "customerId = :c" --filter-expression "#s = :open" \
  --expression-attribute-names '{"#s": "status"}' \
  --expression-attribute-values '{":c": {"S": "c-1"}, ":open": {"S": "OPEN"}}' \
  --return-consumed-capacity TOTAL \
  --query "{Found: Count, Read: ScannedCount, Units: ConsumedCapacity.CapacityUnits}"
```

| Command | পেয়েছে | পড়েছে | Unit |
| --- | --- | --- | --- |
| Query | 20 | 20 | 1.5 |
| Filter-সহ Scan | 20 | 100 | 6 |
| Filter-সহ Query | 5 | 20 | 1.5 |

- Scan 100টি order-ই পড়েছে এবং 80টি ফেলে দিয়েছে। দশ লাখ order থাকলে দশ লাখই পড়ত।
- শেষ Query কম order পেয়েছে, কিন্তু খরচ প্রথমটির সমান। **Filter পড়ার পরে চলে, তাই এতে কখনো capacity বাঁচে না।**

### ধাপ 2.5: একবারে একটি page নিন

```bash
aws dynamodb query --table-name dva-lab-orders \
  --key-condition-expression "customerId = :c" --filter-expression "#s = :open" \
  --expression-attribute-names '{"#s": "status"}' \
  --expression-attribute-values '{":c": {"S": "c-1"}, ":open": {"S": "OPEN"}}' \
  --limit 3 --query "{Found: Count, Read: ScannedCount, Next: LastEvaluatedKey}"
```

এটি তিনটি order পড়ে একটি খোলা order পেয়েছে। কোথায় থেমেছে তা `LastEvaluatedKey` বলে। এগোতে হলে সেটি `ExclusiveStartKey` হিসেবে ফেরত পাঠান। একটি page খালি হলেও এর পরে আরও থাকতে পারে: **শুধু `LastEvaluatedKey` না থাকলেই বুঝবেন শেষ।** 1 MB পড়া হলেও DynamoDB page শেষ করে দেয়।

### ধাপ 2.6: জানা কয়েকটি item একসঙ্গে

একটি Query একজন customer-এর data পড়ে। ভিন্ন ভিন্ন customer-এর item-এর পুরো key জানা থাকলে একটি request-এই সেগুলো চান:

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

আপনি দুটি order পাবেন। তৃতীয় key-টি নেই, আর সেটি কোনো error নয়: item-টি শুধু উত্তরে থাকে না। উত্তরের ক্রমও নির্দিষ্ট নয়।

একটি request-এ সর্বোচ্চ **100**টি item চাওয়া যায়, আর সর্বোচ্চ 16 MB ফেরে। DynamoDB কিছু item পড়তে না পারলেও সফল উত্তর দেয়, আর সেগুলোর তালিকা দেয় **`UnprocessedKeys`**-এ। ক্রমশ লম্বা বিরতি দিয়ে সেগুলো আবার চান। এটি transaction নয়: সব item একই মুহূর্তের হওয়া জরুরি হলে `TransactGetItems` ব্যবহার করুন।

- [ ] Table-এর তিনটি সারিই ব্যাখ্যা করতে পারেন
- [ ] `UnprocessedKeys` কীসের জন্য, বলতে পারেন
- [ ] `Limit` 3 দিয়েও কেন তিনটির কম order এল জানেন

## লেভেল 3: Function থেকে পড়ুন

**লক্ষ্য:** একজন customer-এর order page করে ফেরত দেওয়া, নতুনগুলো আগে।

### ধাপ 3.1: শুধু query করতে পারে এমন role তৈরি করুন

এটি `trust.json` নামে সেভ করুন:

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

শুধু orders table-এ query করার অনুমতি দিয়ে একটি policy লিখুন:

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

Role তৈরি করুন:

```bash
aws iam create-role --role-name dva-lab-shop-role \
  --assume-role-policy-document file://trust.json --query Role.Arn
```

Role-কে log লেখার অনুমতি দিন:

```bash
aws iam attach-role-policy --role-name dva-lab-shop-role \
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
```

আপনার নিজের policy যোগ করুন:

```bash
aws iam put-role-policy --role-name dva-lab-shop-role \
  --policy-name read-orders --policy-document file://read-policy.json
```

### ধাপ 3.2: Function লিখুন

::: python
এটি `list_orders.py` নামে সেভ করুন:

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

`resource` interface type-এর চিহ্নগুলো আড়াল করে। এটি সংখ্যা ফেরত দেয় `Decimal` হিসেবে, যা Lambda JSON-এ বদলাতে পারে না, তাই code সেগুলো `int` দিয়ে বদলে নেয়।

এটি `build.sh` নামে সেভ করুন:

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
এটি `list_orders.mjs` নামে সেভ করুন:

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

**Document client** type-এর চিহ্নগুলো আড়াল করে সাধারণ JavaScript মান দেয়।

এটি `build.sh` নামে সেভ করুন:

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
এটি `Cargo.toml` নামে সেভ করুন:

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

এটি `src/lib.rs` নামে সেভ করুন:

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

এটি `src/bin/list_orders.rs` নামে সেভ করুন:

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

`serde_dynamo` library item-কে আপনার নিজের type-এ বদলে দেয়।

এটি `build.sh` নামে সেভ করুন:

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

প্রথম build-এ কয়েক মিনিট লাগে, পরেরগুলো দ্রুত হয়।
:::

`#s` বসেছে `status`-এর জায়গায়, এটিও reserved word। Projection **উত্তর** ছোট করে, কিন্তু filter-এর মতোই পড়ার খরচ কমায় না।

### ধাপ 3.3: তৈরি করুন ও page উল্টে দেখুন

দুটি helper থাকলে এখন থেকে কম লিখতে হবে। এটি `create-fn.sh` নামে সেভ করুন:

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

এটি `call.sh` নামে সেভ করুন:

```bash
#!/bin/bash
aws lambda invoke --function-name "dva-lab-$1" --payload "$2" \
  --cli-binary-format raw-in-base64-out reply.json > /dev/null && cat reply.json && echo
```

Code package করুন:

```bash
chmod +x build.sh create-fn.sh call.sh
./build.sh
```

নতুন role প্রস্তুত হওয়ার জন্য একটু অপেক্ষা করে function তৈরি করুন:

```bash
sleep 10
./create-fn.sh list_orders dva-lab-shop-role
```

প্রথম page আনুন:

```bash
./call.sh list-orders '{"customerId": "c-1", "limit": 2}'
```

`next` দিয়ে দ্বিতীয় page আনুন:

```bash
./call.sh list-orders '{"customerId": "c-1", "limit": 2, "next": "2026-12-19#0090"}'
```

প্রথম page-এর শেষে থাকে `"next": "2026-12-19#0090"`। দ্বিতীয় call সেখান থেকে এগিয়ে আগের আরও দুটি order আনে।

- [ ] দুটি page-এ কোনো order দুবার আসেনি বা বাদ পড়েনি

## লেভেল 4: খোঁজার দ্বিতীয় উপায়

**লক্ষ্য:** Scan ছাড়াই উত্তর দেওয়া, "এই warehouse-এর এখনো কী কী পাঠানো বাকি?"

`warehouse` key-র অংশ নয়, তাই table-এর Query এটি ব্যবহার করতে পারে না। **Global secondary index** (GSI) হলো অন্য key দিয়ে সাজানো table-এর একটি কপি, যা DynamoDB নিজেই হালনাগাদ রাখে।

### ধাপ 4.1: Index যোগ করুন

এটি `index.json` নামে সেভ করুন:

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

Table-এ index যোগ করুন:

```bash
aws dynamodb update-table --table-name dva-lab-orders \
  --attribute-definitions AttributeName=warehouse,AttributeType=S \
    AttributeName=openSince,AttributeType=S \
  --global-secondary-index-updates file://index.json --query TableDescription.TableStatus
```

`index_status` নামে একটি ছোট shortcut তৈরি করুন, যা index-এর অবস্থা জানতে চায়। এটি শুধু shortcut-টি সেভ করে, তাই কিছু দেখাবে না:

```bash
index_status() {
  aws dynamodb describe-table --table-name dva-lab-orders \
    --query "Table.GlobalSecondaryIndexes[0].IndexStatus" --output text
}
```

এটি দিয়ে index active হওয়া পর্যন্ত অপেক্ষা করুন:

```bash
until [ "$(index_status)" = "ACTIVE" ]; do sleep 15; done
index_status
```

DynamoDB আগের order-গুলো দিয়ে index ভরছে, এতে কয়েক মিনিট লাগতে পারে। এই সময়ও table কাজ করে।

**Projection** বলে index-এ কী কপি হবে। Index ও table-এর key সব সময় থাকে। এখানে `totalCents` যোগ করা হয়েছে, আর storage ও write বাঁচাতে লম্বা `invoiceText` বাদ দেওয়া হয়েছে।

Global index-এর প্রতিটি key-তে সর্বোচ্চ চারটি attribute থাকতে পারে। পুরোনো উদাহরণের মতো কয়েকটি মান জোড়া দিয়ে একটি attribute বানানোর আর দরকার নেই।

### ধাপ 4.2: ব্যবহার করুন

একটি warehouse-এর জন্য index-এ query করুন:

```bash
aws dynamodb query --table-name dva-lab-orders --index-name to-send \
  --key-condition-expression "warehouse = :w" \
  --expression-attribute-values '{":w": {"S": "SYD"}}' \
  --query "Items[].[openSince.S, orderId.S, totalCents.N]" --output text
```

Table ও index-এর item সংখ্যা তুলনা করুন:

```bash
aws dynamodb describe-table --table-name dva-lab-orders \
  --query "Table.[ItemCount, GlobalSecondaryIndexes[0].ItemCount]"
```

Sydney-র নয়টি order দেখবেন, পুরোনোগুলো আগে, আর সবগুলোই খোলা। পাঠানো হয়ে যাওয়া order-এ `openSince` নেই, তাই সেগুলো index-এ আসেই না। একে **sparse index** বলে: ছোট, সস্তা এবং আগে থেকেই ছাঁকা। DynamoDB item-এর এই দুটি সংখ্যা প্রায় ছয় ঘণ্টা পরপর হালনাগাদ করে, তাই আজ শূন্য দেখাতে পারে।

### ধাপ 4.3: এর সীমা খুঁজুন

```bash
aws dynamodb query --table-name dva-lab-orders --index-name to-send --consistent-read \
  --key-condition-expression "warehouse = :w" \
  --expression-attribute-values '{":w": {"S": "SYD"}}' --select COUNT
```

একটি `ValidationException`: GSI হালনাগাদ হয় table-এর একটু **পরে**, তাই এতে strongly consistent read সম্ভব নয়।

| | Global index (GSI) | Local index (LSI) |
| --- | --- | --- |
| Partition key | যেকোনোটি | Table-এর মতোই |
| কখন যোগ করা যায় | যেকোনো সময় | শুধু table তৈরির সময় |
| Strongly consistent read | না | হ্যাঁ |
| Capacity | নিজস্ব | Table-এর সঙ্গে ভাগ করা |
| সীমা | প্রতি table-এ default 20টি | প্রতি table-এ 5টি, এবং প্রতিটি partition key মানের জন্য 10 GB |

- [ ] Index শুধু খোলা order দেখাচ্ছে
- [ ] যে একটি পরিস্থিতিতে LSI লাগে, সেটি বলতে পারেন

> **পরীক্ষার জন্য:** provisioned mode-এ GSI-র write capacity কম হলে **table-এর write-ও throttle হয়**। IAM index-কে আলাদা resource হিসেবে দেখে, যার ARN শেষ হয় `/index/to-send` দিয়ে।

## লেভেল 5: দুজন মানুষ, একটি order

**লক্ষ্য:** একজনের পরিবর্তন যেন চুপচাপ আরেকজনেরটি মুছে না দেয়।

```flow
দুজন কর্মী একটি order পড়েন, **version 1**
প্রথমজন `version = 1` শর্তে সেটি পাঠান: কাজ হয়, order এখন version 2
দ্বিতীয়জন একই `version = 1` শর্তে চেষ্টা করেন: DynamoDB **ফিরিয়ে দেয়**
Application দ্বিতীয়জনকে দেখায় কী বদলেছে
```

একে **optimistic locking** বলে। আসলে কিছুই lock হয় না। Write শুধু যাচাই করে, item-টি এখনো আপনার পড়া অবস্থাতেই আছে কি না।

### ধাপ 5.1: Function লিখুন

::: python
এটি `ship_order.py` নামে সেভ করুন:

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
এটি `ship_order.mjs` নামে সেভ করুন:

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

Error-এর ভেতরের item-এ type-এর চিহ্ন থেকে যেতে পারে, তাই শেষের লাইনগুলো দুই রূপই মেনে নেয়।
:::

::: rust
এটি `src/bin/ship_order.rs` নামে সেভ করুন:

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

- `REMOVE openSince` order-টিকে `to-send` index থেকেও সরিয়ে দেয়।
- `ReturnValuesOnConditionCheckFailure` item-এর বর্তমান অবস্থা ফেরত দেয়, তাই আরেকবার পড়তে হয় না।

Code package করুন:

```bash
./build.sh
```

Function তৈরি করুন:

```bash
./create-fn.sh ship_order dva-lab-shop-role
```

একটি order পাঠানোর চেষ্টা করুন:

```bash
./call.sh ship-order '{"customerId": "c-1", "orderId": "2026-12-01#0000", "version": 1}'
```

একটি error পাবেন, যাতে থাকবে `is not authorized to perform: dynamodb:UpdateItem`। এই role শুধু query করতে পারে।

### ধাপ 5.2: Update-এর অনুমতি দিন ও আবার চেষ্টা করুন

`UpdateItem`-এর অনুমতি দিয়ে একটি policy বানান:

```bash
sed 's/dynamodb:Query/dynamodb:UpdateItem/' read-policy.json > update-policy.json
```

Policy-টি role-এ যোগ করুন, আর IAM-এ কার্যকর হতে কয়েক সেকেন্ড সময় দিন:

```bash
aws iam put-role-policy --role-name dva-lab-shop-role \
  --policy-name update-orders --policy-document file://update-policy.json
sleep 15
```

একটি খোলা order পাঠান:

```bash
./call.sh ship-order '{"customerId": "c-1", "orderId": "2026-12-05#0020", "version": 1}'
```

পুরোনো version number দিয়ে সেটি আবার পাঠান:

```bash
./call.sh ship-order '{"customerId": "c-1", "orderId": "2026-12-05#0020", "version": 1}'
```

এমন একটি order পাঠান যা নেই:

```bash
./call.sh ship-order '{"customerId": "c-1", "orderId": "no-such-order", "version": 1}'
```

```text
{"result": "shipped", "version": 2}
{"result": "conflict", "currentVersion": 2}
{"result": "not found"}
```

ফিরিয়ে দেওয়া write-ও write capacity খরচ করে। প্রথম call এখনো "not authorized" বললে এক মিনিট অপেক্ষা করুন, নতুন permission ছড়াতে সময় লাগে। তাতেও কাজ না হলে একটি setting বদলান, যেমন `aws lambda update-function-configuration --function-name dva-lab-ship-order --timeout 16` দিয়ে। তখন Lambda একটি নতুন environment চালু করে। আমাদের পরীক্ষায়, একটু আগে ফিরিয়ে দেওয়া function এটি ছাড়া পাঁচ মিনিটের বেশি অনুমতি পায়নি।

- [ ] দ্বিতীয় call ফিরিয়ে দেওয়া হয়েছে, আর কিছুই মুছে যায়নি

> **পরীক্ষার জন্য:** `ConditionalCheckFailedException` পেলে একই request আবার পাঠাবেন না, আবারও ব্যর্থ হবে। Item-টি পড়ুন, সিদ্ধান্ত নিন, তারপর নতুন version দিয়ে লিখুন। SDK throttling-এ নিজেই retry করে, এতে করে না।

## লেভেল 6: শেষ mug একবারই বিক্রি করুন

**লক্ষ্য:** order সেভ করা **এবং** stock কমানো, অথবা কোনোটিই না করা।

আগে stock কমিয়ে দ্বিতীয় write ব্যর্থ হলে একটি mug হাওয়া হয়ে যেত। **Transaction** দুটি পরিবর্তনই করে, নয়তো একটিও করে না।

### ধাপ 6.1: Function লিখুন

::: python
এটি `place_order.py` নামে সেভ করুন:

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
এটি `place_order.mjs` নামে সেভ করুন:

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
এটি `src/bin/place_order.rs` নামে সেভ করুন:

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

- Function দাম পড়ে table থেকে। Caller যে দাম পাঠায়, তা কখনো বিশ্বাস করবেন না।
- `CancellationReasons`-এ প্রতিটি action-এর জন্য একটি করে অংশ থাকে, একই ক্রমে, তাই কোন শর্ত ব্যর্থ হয়েছে বোঝা যায়।
- `ClientRequestToken` **10 মিনিট** পর্যন্ত একই request আবার এলে ক্ষতি হতে দেয় না। এর পরেও `attribute_not_exists` duplicate ঠেকায়, কারণ order ID তৈরি হয় request ID থেকে।

### ধাপ 6.2: অনুমতি দিন ও mug কিনুন

দুটি table-এর জন্য একটি policy লিখুন:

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

Policy-টি role-এ যোগ করুন:

```bash
aws iam put-role-policy --role-name dva-lab-shop-role \
  --policy-name place-orders --policy-document file://place-policy.json
```

Code package করুন:

```bash
./build.sh
```

IAM-কে কয়েক সেকেন্ড সময় দিন, তারপর function তৈরি করুন:

```bash
sleep 15
./create-fn.sh place_order dva-lab-shop-role
```

`TransactWriteItems` নামে কোনো permission নেই। Transaction-এর ভেতরের action-গুলোর permission লাগে। Stock-এ পাঁচটি mug আছে, আর প্রত্যেক customer তিনটি চান:

প্রথম customer তিনটি কেনেন:

```bash
./call.sh place-order '{"customerId": "c-1", "productId": "p-1", "quantity": 3, "date": "2026-12-29", "requestId": "r-1"}'
```

একই request আবার পাঠান:

```bash
./call.sh place-order '{"customerId": "c-1", "productId": "p-1", "quantity": 3, "date": "2026-12-29", "requestId": "r-1"}'
```

দ্বিতীয় একজন customer তিনটি চান:

```bash
./call.sh place-order '{"customerId": "c-2", "productId": "p-1", "quantity": 3, "date": "2026-12-29", "requestId": "r-2"}'
```

কয়টি বাকি আছে, দেখুন:

```bash
aws dynamodb get-item --table-name dva-lab-products --consistent-read \
  --key '{"productId": {"S": "p-1"}}' --query Item.stock.N
```

প্রথম call order দেয়। দ্বিতীয়টি একই request আবার পাঠায়, যেমন অস্থির customer বা SDK-র retry করত, এবং সেটিও `placed` বলে, কিন্তু কিছুই বদলায় না। তৃতীয়টি `out of stock`। দুটি mug বাকি, মাইনাস একটি নয়।

- [ ] একই request আবার পাঠালে আরও stock কমেনি
- [ ] ফিরিয়ে দেওয়া order কোনো table-এই চিহ্ন রাখেনি

> **পরীক্ষার জন্য:** একটি transaction-এ সর্বোচ্চ **100**টি action ও 4 MB থাকতে পারে, একই account ও Region-এ, আর সাধারণ write-এর **দ্বিগুণ** capacity লাগে। Error-এ `TransactionConflict` থাকলে বুঝবেন, একই সময়ে অন্য request একই item বদলাচ্ছিল। সেটি আবার চেষ্টা করা যায়।

## লেভেল 7: অনেক item লোড করুন

**লক্ষ্য:** একটি বড় batch লেখা, এবং DynamoDB যে অংশ করতে পারেনি তা সামলানো।

`BatchWriteItem` transaction নয়। এটি সফল হয়েও কিছু item `UnprocessedItems`-এ ফেরত দিতে পারে, সাধারণত throttling-এর কারণে। সেগুলো আবার পাঠানো আপনার কাজ।

::: python
এটি `load_orders.py` নামে সেভ করুন:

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

`batch_writer` 25টি করে দল বানায় এবং unprocessed item আবার পাঠায়। নিচের স্তরের `client` ব্যবহার করলে এই loop নিজেকেই লিখতে হতো।
:::

::: node
এটি `load_orders.mjs` নামে সেভ করুন:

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

অপেক্ষার সময় প্রতিবার দ্বিগুণ হয় এবং কিছুটা এলোমেলো থাকে। একে **exponential backoff with jitter** বলে।
:::

::: rust
এটি `src/bin/load_orders.rs` নামে সেভ করুন:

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

অপেক্ষার সময় প্রতিবার দ্বিগুণ হয়, একে **exponential backoff** বলে। ব্যস্ত system-এ এর সঙ্গে এলোমেলো একটি অংশও যোগ করা হয়, যার নাম **jitter**।
:::

Code package করুন:

```bash
./build.sh
```

Function তৈরি করুন:

```bash
./create-fn.sh load_orders dva-lab-shop-role
```

60টি order load করুন:

```bash
./call.sh load-orders '{"customerId": "c-9", "count": 60}'
```

সেগুলো গুনুন:

```bash
aws dynamodb query --table-name dva-lab-orders --select COUNT \
  --key-condition-expression "customerId = :c" \
  --expression-attribute-values '{":c": {"S": "c-9"}}' --query Count
```

- [ ] 60টি order-ই পৌঁছেছে

| | `BatchWriteItem` | `TransactWriteItems` |
| --- | --- | --- |
| সীমা | 25টি put বা delete, 16 MB | 100টি action, 4 MB |
| সব হবে অথবা কিছুই না | না | হ্যাঁ |
| Condition ও update | না | হ্যাঁ |
| Write capacity | স্বাভাবিক | দ্বিগুণ |

## লেভেল 8: পরিবর্তনে সাড়া দিন

**লক্ষ্য:** প্রতিটি customer-এর মোট কেনাকাটার হিসাব রাখা, যা duplicate ও খারাপ data সামলাতে পারে।

**Stream** একটি table-এর প্রতিটি পরিবর্তন **24 ঘণ্টা** ধরে রাখে। Lambda সেটি পড়ে এবং আপনার function-কে record-এর batch দেয়। একই item-এর পরিবর্তন সব সময় ক্রম অনুযায়ী আসে।

### ধাপ 8.1: Stream চালু করুন ও হিসাবের table তৈরি করুন

Stream চালু করুন:

```bash
aws dynamodb update-table --table-name dva-lab-orders \
  --stream-specification StreamEnabled=true,StreamViewType=NEW_IMAGE \
  --query TableDescription.TableStatus
```

হিসাবের table তৈরি করুন:

```bash
aws dynamodb create-table --table-name dva-lab-sales \
  --attribute-definitions AttributeName=id,AttributeType=S \
  --key-schema AttributeName=id,KeyType=HASH \
  --billing-mode PAY_PER_REQUEST --query TableDescription.TableStatus
```

Table প্রস্তুত হওয়া পর্যন্ত অপেক্ষা করুন:

```bash
aws dynamodb wait table-exists --table-name dva-lab-sales
```

Stream-এর ARN বের করুন:

```bash
STREAM_ARN=$(aws dynamodb describe-table --table-name dva-lab-orders \
  --query Table.LatestStreamArn --output text)
```

ব্যর্থ record-এর জন্য একটি queue তৈরি করুন:

```bash
DLQ_URL=$(aws sqs create-queue --queue-name dva-lab-sales-failed --query QueueUrl --output text)
```

মানগুলো `lab.env`-এ রাখুন:

```bash
DLQ_ARN="arn:aws:sqs:${AWS_REGION}:${ACCOUNT_ID}:dva-lab-sales-failed"
echo "export STREAM_ARN=$STREAM_ARN DLQ_URL=$DLQ_URL DLQ_ARN=$DLQ_ARN" >> lab.env
```

`NEW_IMAGE` থাকলে প্রতিটি record-এ পরিবর্তনের পরের item থাকে। অন্য বিকল্পগুলো হলো `OLD_IMAGE`, `NEW_AND_OLD_IMAGES` ও `KEYS_ONLY`।

### ধাপ 8.2: Consumer লিখুন

Lambda প্রতিটি record **অন্তত একবার** দেয়। Function শুধু মোটে যোগ করলে, একই record আবার এলে একই order দুবার গোনা হতো। তাই একটি transaction দুটি কাজ করে: record-এর `eventID` মনে রাখে, আর মোটে যোগ করে। আবার এলে প্রথম অংশ ব্যর্থ হয়, তাই কিছুই যোগ হয় না।

::: python
এটি `count_sales.py` নামে সেভ করুন:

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
এটি `count_sales.mjs` নামে সেভ করুন:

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
এটি `src/bin/count_sales.rs` নামে সেভ করুন:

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

Error হলে function থেমে যায় এবং সেই record-টি জানায়। Lambda আগের record-গুলো সম্পন্ন ধরে নেয় এবং জানানো record থেকে আবার চেষ্টা করে। এই **partial batch response** না থাকলে একটি ব্যর্থতায় পুরো batch আবার চলত।

### ধাপ 8.3: Stream-এর সঙ্গে যুক্ত করুন

Stream, হিসাবের table ও queue-এর জন্য একটি policy লিখুন:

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

Consumer-এর জন্য একটি role তৈরি করুন:

```bash
aws iam create-role --role-name dva-lab-sales-role \
  --assume-role-policy-document file://trust.json --query Role.Arn
```

Role-কে log লেখার অনুমতি দিন:

```bash
aws iam attach-role-policy --role-name dva-lab-sales-role \
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
```

আপনার নিজের policy যোগ করুন:

```bash
aws iam put-role-policy --role-name dva-lab-sales-role \
  --policy-name count-sales --policy-document file://sales-policy.json
```

Code package করুন:

```bash
./build.sh
```

নতুন role প্রস্তুত হওয়ার জন্য একটু অপেক্ষা করে function তৈরি করুন:

```bash
sleep 15
./create-fn.sh count_sales dva-lab-sales-role
```

এটি `filter.json` নামে সেভ করুন:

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

- **Filter** শুধু নতুন order পাঠায়। Order পাঠানো একটি `MODIFY`, তাই তাতে function চলে না, খরচও হয় না।
- Default-এ Lambda ব্যর্থ record **মেয়াদ শেষ হওয়া পর্যন্ত** retry করে, আর সেই shard-এ এর পেছনের সবকিছু আটকে থাকে। দুটি retry ও একটি failure queue তা ঠেকায়।
- `TRIM_HORIZON` stream-এর সবচেয়ে পুরোনো record থেকে শুরু করে। `LATEST` দিলে নতুনগুলো থেকে শুরু হতো।

### ধাপ 8.4: কিনুন, পাঠান, আর কিছু ভাঙুন

একটি mug কিনুন:

```bash
./call.sh place-order '{"customerId": "c-3", "productId": "p-1", "quantity": 1, "date": "2026-12-29", "requestId": "r-3"}'
```

সেই order পাঠান:

```bash
./call.sh ship-order '{"customerId": "c-3", "orderId": "2026-12-29#r-3", "version": 1}'
```

মোট মূল্য ছাড়া একটি ভাঙা order লিখুন:

```bash
aws dynamodb put-item --table-name dva-lab-orders \
  --item '{"customerId": {"S": "c-3"}, "orderId": {"S": "2026-12-29#broken"}}'
```

আরেকটি mug কিনুন:

```bash
./call.sh place-order '{"customerId": "c-3", "productId": "p-1", "quantity": 1, "date": "2026-12-29", "requestId": "r-4"}'
```

Stream-কে 30 সেকেন্ড সময় দিন, তারপর customer-এর হিসাব দেখুন:

```bash
sleep 30
aws dynamodb get-item --table-name dva-lab-sales --key '{"id": {"S": "customer#c-3"}}'
```

ভাঙা order-এর message পড়ুন:

```bash
aws sqs receive-message --queue-url "$DLQ_URL" --wait-time-seconds 10 \
  --query "Messages[0].Body" --output text
```

মোট হিসাবে **দুটি** order দেখায়, মূল্য 3600 সেন্ট। Order পাঠানোয় কিছু যোগ হয়নি, আর `totalCents` ছাড়া ভাঙা order-টি পরেরটিকে আটকায়নি। হিসাব বা message এখনো না এলে একটু অপেক্ষা করে শেষ দুটি command আবার চালান।

Queue-র message ব্যর্থতার বর্ণনা দেয় এবং stream-এ অবস্থান জানায় (`DDBStreamBatchInfo`), **item-টি নয়**। এটি দিয়ে 24 ঘণ্টার মধ্যে record-টি খুঁজে নিন।

- [ ] প্রতিটি ভালো order একবারই গোনা হয়েছে
- [ ] ভাঙা record-টি queue-তে পৌঁছেছে

> **পরীক্ষার জন্য:** "react to every change in a table" মানে Lambda-সহ DynamoDB Streams। `IteratorAge` metric বাড়তে থাকলে function তাল মেলাতে পারছে না। `ParallelizationFactor` বাড়ান, বা function দ্রুত করুন।

## লেভেল 9: পুরোনো item নিজে থেকেই মুছুক

**লক্ষ্য:** মনে রাখা event ID-গুলো নিজে থেকে ও বিনা খরচে মুছে ফেলা।

প্রতিটি order-এর জন্য sales table-এ একটি `event#…` item যোগ হয়। Stream যতক্ষণ record আবার পাঠাতে পারে, ততক্ষণই এগুলো দরকার। তাই code প্রতিটিতে দুই দিন পরের একটি `expiresAt` দেয়। মোছার কাজ করে **Time to Live** (TTL):

```bash
aws dynamodb update-time-to-live --table-name dva-lab-sales \
  --time-to-live-specification Enabled=true,AttributeName=expiresAt
```

Setting-টি দেখে নিন:

```bash
aws dynamodb describe-time-to-live --table-name dva-lab-sales
```

মেয়াদ আগেই শেষ, এমন একটি item যোগ করুন:

```bash
aws dynamodb put-item --table-name dva-lab-sales \
  --item '{"id": {"S": "event#old"}, "expiresAt": {"N": "1700000000"}}'
```

Item-গুলোর তালিকা দেখুন:

```bash
aws dynamodb scan --table-name dva-lab-sales --query "Items[].id.S"
```

`event#old`-এর মেয়াদ শেষ হয়েছে 2023 সালে, তবু সেটি সম্ভবত এখনো তালিকায় আছে। TTL সাধারণত **কয়েক দিনের** মধ্যে মোছে, ঠিক সেই মুহূর্তে নয়। গুরুত্বপূর্ণ হলে পড়ার সময় মেয়াদ শেষ হওয়া item ছেঁকে বাদ দিন:

```bash
aws dynamodb scan --table-name dva-lab-sales \
  --filter-expression "attribute_not_exists(expiresAt) OR expiresAt > :now" \
  --expression-attribute-values "{\":now\": {\"N\": \"$(date +%s)\"}}" \
  --query "Items[].id.S"
```

- মানটি অবশ্যই **Number** হতে হবে, যাতে Unix time থাকবে **সেকেন্ডে**। মিলিসেকেন্ড বা text তারিখ দিলে item প্রত্যাশিত সময়ে কখনো মুছবে না।
- TTL দিয়ে মুছলে write capacity লাগে না। তবে সেগুলো stream-এ দেখা যায়, যা archive করতে কাজে লাগে।

- [ ] দ্বিতীয় তালিকায় `event#old` নেই

## লেভেল 10: Capacity, backup ও alarm

**লক্ষ্য:** কাগজে-কলমে table-এর capacity হিসাব করা, ভুল থেকে সুরক্ষা দেওয়া, আর throttling হলে জানা।

### ধাপ 10.1: Capacity হিসাব করুন

একটি **read unit** হলো সর্বোচ্চ 4 KB-র একটি strongly consistent read, বা দুটি eventually consistent read। একটি **write unit** হলো সর্বোচ্চ 1 KB-র একটি write। আগে **প্রতিটি item** ওপরের দিকে round করুন, তারপর গুণ করুন। উত্তর দেখার আগে নিজে চেষ্টা করুন:

| প্রতি সেকেন্ডে | হিসাব | Unit |
| --- | --- | --- |
| 6 KB-র 40টি strongly consistent read | 6 / 4 round হয়ে 2; 2 × 40 | 80 RCU |
| 6 KB-র 40টি eventually consistent read | তার অর্ধেক | 40 RCU |
| 1.2 KB-র 25টি write | 1.2 round হয়ে 2; 2 × 25 | 50 WCU |
| 1.2 KB-র 25টি transactional write | দ্বিগুণ | 100 WCU |

লেভেল 2-এর Query-ও এই হিসাবে মেলে। Query তার সব item যোগ করে **একবারই** round করে: প্রায় 9 KB round হয়ে 4 KB-র 3টি block হয়, আর eventually consistent read-এর খরচ অর্ধেক, তাই 1.5।

| | On-demand | Provisioned |
| --- | --- | --- |
| কীসের দাম দেন | Request | নির্ধারিত capacity, ব্যবহার হোক বা না হোক |
| কখন বেছে নেবেন | নতুন, অজানা বা হঠাৎ বাড়ে-কমে এমন traffic; AWS-এর default পরামর্শ | স্থির ও অনুমানযোগ্য traffic, auto scaling-সহ |

### ধাপ 10.2: কেন throttle হচ্ছে জানুন

দুই mode-এই একটি partition প্রতি সেকেন্ডে সর্বোচ্চ **3,000 read unit ও 1,000 write unit** দেয়। কোনো key-র এর বেশি লাগলে সেটি **hot key**, আর table-এ অনেক capacity বাকি থাকলেও সেটি throttle হয়।

| লক্ষণ | সম্ভাব্য কারণ | কীসে কাজ হয় |
| --- | --- | --- |
| পুরো table-এ throttling | Provisioned capacity কম | Auto scaling, বা on-demand mode |
| শুধু একটি key-তে throttling | Hot key | বেশি বৈচিত্র্যের key, বা `SYD#1` থেকে `SYD#4`-এর মতো suffix |
| Write throttle হচ্ছে, কিন্তু table-এ capacity আছে | GSI-র capacity কম | Index-এর write capacity বাড়ানো |
| একই item বারবার পড়া হচ্ছে | Hot read | Cache, যেমন DynamoDB Accelerator (DAX) |

আমাদের index-এ একটি warehouse-এর সব খোলা order একই key-তে থাকে। এই আকারের shop-এ তাতে সমস্যা নেই। প্রতি সেকেন্ডে হাজার হাজার order হলে suffix যোগ করতেন। একে বলে **write sharding**। এর দাম আছে: Sydney-র সব খোলা order পড়তে তখন প্রতিটি suffix-এর জন্য একটি করে Query চালিয়ে ফল জোড়া দিতে হয়।

### ধাপ 10.3: Backup চালু করুন ও alarm যোগ করুন

Point-in-time recovery চালু করুন:

```bash
aws dynamodb update-continuous-backups --table-name dva-lab-orders \
  --point-in-time-recovery-specification PointInTimeRecoveryEnabled=true \
  --query ContinuousBackupsDescription.PointInTimeRecoveryDescription.PointInTimeRecoveryStatus
```

Throttle হওয়া write-এর জন্য একটি alarm যোগ করুন:

```bash
aws cloudwatch put-metric-alarm --alarm-name dva-lab-orders-throttled \
  --namespace AWS/DynamoDB --metric-name WriteThrottleEvents \
  --dimensions Name=TableName,Value=dva-lab-orders \
  --statistic Sum --period 60 --evaluation-periods 1 --threshold 1 \
  --comparison-operator GreaterThanOrEqualToThreshold --treat-missing-data notBreaching
```

পিছিয়ে পড়া consumer-এর জন্য একটি alarm যোগ করুন:

```bash
aws cloudwatch put-metric-alarm --alarm-name dva-lab-sales-behind \
  --namespace AWS/Lambda --metric-name IteratorAge \
  --dimensions Name=FunctionName,Value=dva-lab-count-sales \
  --statistic Maximum --period 60 --evaluation-periods 5 --threshold 60000 \
  --comparison-operator GreaterThanThreshold --treat-missing-data notBreaching
```

দুটি alarm-ই দেখে নিন:

```bash
aws cloudwatch describe-alarms --alarm-name-prefix dva-lab \
  --query "MetricAlarms[].[AlarmName, StateValue]" --output text
```

**Point-in-time recovery** দিয়ে গত 35 দিনের যেকোনো সেকেন্ডে ফেরা যায়, প্রায় পাঁচ মিনিট আগে পর্যন্ত। এটি সব সময় **নতুন table**-এ restore করে, তাই এরপর application-কে সেই table ব্যবহার করতে বলতে হয়। দ্বিতীয় alarm নজর রাখে, consumer এক মিনিটের বেশি পিছিয়ে পড়ল কি না।

- [ ] চারটি হিসাবই ঠিক হয়েছে
- [ ] দুটি alarm-ই আছে

## লেভেল 11: AWS SAM দিয়ে আবার তৈরি করুন

**লক্ষ্য:** একটি file-এ table, function ও stream-এর বর্ণনা দেওয়া।

এটি সব ভাষায় চলে, কারণ আপনি আগে থেকেই যে zip file বানাচ্ছেন এটি সেগুলোই ব্যবহার করে। এটি `template.yaml` নামে সেভ করুন:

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

Settings load করুন, আর template-এ ভুল আছে কি না দেখুন:

```bash
source lab.env
sam validate --lint --region "$AWS_REGION"
```

Stack deploy করুন:

```bash
sam deploy --stack-name dva-lab-shop --region "$AWS_REGION" --resolve-s3 \
  --capabilities CAPABILITY_IAM --no-confirm-changeset \
  --parameter-overrides "Runtime=$RUNTIME"
```

এর output-গুলো দেখুন:

```bash
aws cloudformation describe-stacks --stack-name dva-lab-shop \
  --query "Stacks[0].Outputs[].[OutputKey, OutputValue]" --output text
```

- `AWS::Serverless::SimpleTable` হলো একটি partition key-র table বানানোর সংক্ষিপ্ত উপায়। এতে sort key, index বা stream রাখা যায় না, তাই orders table পূর্ণ `AWS::DynamoDB::Table` ব্যবহার করে।
- `DynamoDBWritePolicy` একটি **SAM policy template**: একটি table-এর জন্য তৈরি permission।
- `DynamoDB` event stream-এর permission ও mapping যোগ করে। `add-permission` লাগে না, কারণ Lambda নিজেই stream **পড়ে**।

চালিয়ে দেখতে নতুন products table-এ একটি product রাখুন, তারপর `call.sh`-এর মতো `aws lambda invoke` দিয়ে নতুন function-টি call করুন।

> **Update-এ সাবধান:** template-এ table-এর key বদলালে CloudFormation একটি **নতুন, খালি table** তৈরি করে। আসল system-এ গুরুত্বপূর্ণ data-র table-এ `DeletionPolicy: Retain` ও `UpdateReplacePolicy: Retain` দিন।

- [ ] Template যাচাইয়ে পাস করেছে, আর stack তৈরি হয়েছে

## কোনো সমস্যা হলে

| যা দেখছেন | সম্ভাব্য কারণ | যা করবেন |
| --- | --- | --- |
| `ResourceNotFoundException` | Table-এর নাম বা Region ভুল, বা table প্রস্তুত নয় | `source lab.env` চালান, তারপর `wait` command |
| `ResourceInUseException` | Table আগে থেকেই আছে, বা এখনো বদলাচ্ছে | `ACTIVE` হওয়া পর্যন্ত অপেক্ষা করুন |
| Reserved keyword নিয়ে `ValidationException` | `name` বা `status`-এর মতো attribute | `#n`-এর মতো বিকল্প নাম দিন |
| `The provided key element does not match the schema` | Key-র একটি অংশ নেই বা type ভুল | সঠিক type-সহ পুরো key দিন |
| `AccessDeniedException` | Role-এ action বা index-এর ARN নেই | Message-এর সঙ্গে policy মেলান |
| `ConditionalCheckFailedException` | Item বদলেছে, আগে থেকেই আছে বা নেই | আবার পড়ুন, তারপর সিদ্ধান্ত নিন |
| `TransactionCanceledException` | একটি শর্ত ব্যর্থ, বা অন্য request item-টি বদলাচ্ছিল | `CancellationReasons` দেখুন |
| `ProvisionedThroughputExceededException` বা `ThrottlingException` | Table, index বা একটি key-তে বেশি traffic | অপেক্ষা করে আবার চেষ্টা করুন, তারপর hot key খুঁজুন |
| `Decimal is not JSON serializable` | Python DynamoDB-র সংখ্যা `Decimal` হিসেবে দেয় | `int` বা `float` দিয়ে বদলান |
| Stream-এর function কখনো চলে না | Mapping নতুন, বন্ধ বা filter-এ আটকানো | এর `State` ও filter দেখুন |

## Clean up

`~/dva-dynamodb-lab` folder থেকে এটি চালান। এতে শুধু ল্যাবে তৈরি জিনিসই মুছবে। কোনো লেভেল বাদ দিয়ে থাকলে সেটির "not found" message উপেক্ষা করুন।

### ধাপ 1: SAM system মুছুন

```bash
source lab.env
sam delete --stack-name dva-lab-shop --region "$AWS_REGION" --no-prompts
```

### ধাপ 2: Function, queue ও alarm মুছুন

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

### ধাপ 3: Table ও role মুছুন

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

Point-in-time recovery চালু আছে এমন table মুছলে DynamoDB বিনা খরচে 35 দিন একটি **system backup** রাখে। পরে সেটি নিজেই মুছে যায়। এটি না চাইলে table মোছার আগে point-in-time recovery বন্ধ করুন।

### ধাপ 4: কিছু বাকি আছে কি না দেখুন

```bash
aws dynamodb list-tables --query "TableNames[?starts_with(@, 'dva-lab')]"
aws lambda list-functions \
  --query "Functions[?starts_with(FunctionName, 'dva-lab')].FunctionName"
aws iam list-roles --query "Roles[?starts_with(RoleName, 'dva-lab')].RoleName"
```

তিনটিই খালি আসার কথা, যদি না অন্য ল্যাবের কিছু থেকে থাকে। Table মুছতে এক মিনিট লাগতে পারে।

- [ ] ল্যাবের কোনো table, function বা role বাকি নেই
- [ ] একদিন পরে billing page দেখেছেন

## Flashcards

- `PutItem` ও `UpdateItem`-এর পার্থক্য কী? :: `PutItem` পুরো item বদলে দেয়। `UpdateItem` শুধু উল্লেখ করা attribute বদলায়।
- Expression-এ `#s` কেন লিখবেন? :: `status`-এর মতো reserved word-এর জায়গায় বসাতে।
- Filter expression কি ব্যবহৃত capacity কমায়? :: না। এটি item পড়ার পরে চলে।
- Query-র আর page নেই কীভাবে বুঝবেন? :: Response-এ `LastEvaluatedKey` থাকে না।
- Sparse index কী? :: যে index-এ শুধু তার key attribute থাকা item থাকে, যেমন খোলা order।
- কোন index-এ strongly consistent read করা যায়? :: Local secondary index-এ, যা table-এর সঙ্গেই তৈরি করতে হয়।
- Optimistic locking কীভাবে কাজ করে? :: Version নম্বর আপনার পড়া মানের সমান থাকলেই কেবল write সফল হয়।
- `ClientRequestToken` কতক্ষণ একটি transaction-কে সুরক্ষা দেয়? :: 10 মিনিট।
- `UnprocessedItems` নিয়ে কী করতে হবে? :: Exponential backoff-সহ আবার পাঠাতে হবে।
- Stream consumer কেন idempotent হতে হবে? :: Lambda প্রতিটি record অন্তত একবার দেয়, তাই একই record আবার আসতে পারে।
- Default-এ ব্যর্থ stream record-এর কী হয়? :: মেয়াদ শেষ হওয়া পর্যন্ত Lambda সেটি retry করে, আর shard-এ এর পেছনের record আটকে থাকে।
- TTL attribute-এ কী থাকে? :: একটি Number, যাতে Unix time সেকেন্ডে থাকে। সাধারণত কয়েক দিনের মধ্যে item মুছে যায়।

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

একটি table-এ 20 লাখ support ticket আছে, partition key `ticketId`। একজন agent-এর ticket দেখানোর page `agentId`-তে filter দিয়ে Scan চালায়। এটি ধীর এবং অনেক read capacity খরচ করে।

Developer-এর কী করা উচিত?

- A. Projection expression যোগ করা, যাতে কম attribute পড়া হয়
- B. `agentId` partition key দিয়ে একটি global secondary index তৈরি করে সেটি query করা
- C. `agentId` sort key দিয়ে একটি local secondary index তৈরি করা
- D. Scan-এ ছোট `Limit` দেওয়া

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** GSI-তে Query করলে শুধু ওই agent-এর ticket পড়া হয়, আর GSI আগের table-এও যোগ করা যায়। Projection কম data ফেরত দেয়, কিন্তু Scan তবু প্রতিটি item পড়ে এবং চার্জ করে। LSI table-এর সঙ্গেই তৈরি করতে হয় এবং table-এর partition key রাখে, তাই তখনো `ticketId` লাগত। ছোট limit একই কাজকে শুধু বেশি request-এ ভাগ করে।

</details>

## Question 2

**Domain:** Development with AWS Services
**Topic:** Conditional writes

দুজন editor একই article খোলেন। দুজনই `PutItem` দিয়ে পরিবর্তন সেভ করেন, আর প্রথমজনের কাজ হারিয়ে যায়। Team চায় lock না রেখেই দ্বিতীয় save ফিরিয়ে দেওয়া হোক।

কোন সমাধানে এই চাহিদা পূরণ হয়?

- A. প্রতিটি save-এর আগে strong consistency দিয়ে article পড়া
- B. প্রতিটি save `BatchWriteItem` request-এ রাখা
- C. একটি version নম্বর রাখা, আর সেটি বদলায়নি এই শর্তে লেখা
- D. DynamoDB Streams চালু করে পরে দুটি পরিবর্তন মেলানো

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** এটি optimistic locking। দ্বিতীয় write পুরোনো version আশা করে, তাই এর শর্ত ব্যর্থ হয়। Strongly consistent read সেই মুহূর্তের সর্বশেষ version দেখায়, কিন্তু লেখার আগে আরেকটি save হতেই পারে। Batch-এ condition চলে না। Stream পরিবর্তন হয়ে যাওয়ার পরে জানায়, তাই ফিরিয়ে দিতে পারে না।

</details>

## Question 3

**Domain:** Development with AWS Services
**Topic:** Transactions

একটি function `TransactWriteItems` দিয়ে wallet থেকে টাকা কাটে এবং একটি payment তৈরি করে। Request পাঠানোর পরে কখনো কখনো network ব্যর্থ হয়, আর function কয়েক সেকেন্ড পরে আবার চেষ্টা করে। কিছু customer-এর টাকা দুবার কাটা যাচ্ছে।

সবচেয়ে সহজ সমাধান কী?

- A. প্রতিটি চেষ্টায় একই `ClientRequestToken` পাঠানো
- B. এর বদলে `BatchWriteItem` ব্যবহার করা
- C. SDK-তে retry বন্ধ করা
- D. প্রতিটি চেষ্টার পরে wallet আবার পড়া

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** একই token থাকলে 10 মিনিটের মধ্যে সফল request আবার এলে কিছুই বদলায় না। Batch সব-অথবা-কিছুই-না নিয়মে চলে না, আর তাতে condition বা update রাখা যায় না। Retry না থাকলে কিছু payment উল্টো হারিয়ে যেত। পরে পড়লে wallet বদলেছে দেখা যেতে পারে, কিন্তু কেন বদলেছে তা নিশ্চিত হয় না, অন্য payment-ও সেটি বদলাতে পারে।

</details>

## Question 4

**Domain:** Troubleshooting and Optimization
**Topic:** DynamoDB Streams

একটি Lambda function default setting-এ একটি DynamoDB stream পড়ে। অপ্রত্যাশিত format-এর একটি item function-কে ব্যর্থ করে। তারপর থেকে একই shard-এর কোনো পরিবর্তন process হয়নি, আর `IteratorAge` বাড়ছেই।

কোন দুটি পরিবর্তনে কাজ এগোবে এবং ব্যর্থতার তথ্যও থাকবে? (Select TWO.)

- A. Function-এর memory বাড়ানো
- B. Retry-র সংখ্যা সীমিত করা
- C. Stream view type বদলে `KEYS_ONLY` করা
- D. Event source mapping-এ একটি on-failure destination দেওয়া
- E. Point-in-time recovery চালু করা

<details>
<summary>Answer</summary>

**Answer:** B, D

**Explanation:** Default-এ Lambda ব্যর্থ batch তার record-এর মেয়াদ শেষ হওয়া পর্যন্ত retry করে, আর shard অপেক্ষা করে। Retry-র সীমা থাকলে এটি এগিয়ে যায়, আর destination কী ব্যর্থ হয়েছে তার বিবরণ রাখে। বেশি memory খারাপ data ঠিক করে না। View type ঠিক করে record-এ কী থাকবে, ব্যর্থতা কীভাবে সামলানো হবে তা নয়। Point-in-time recovery table-এর data সুরক্ষিত রাখে।

</details>

## Question 5

**Domain:** Development with AWS Services
**Topic:** Capacity

একটি application প্রতি সেকেন্ডে 80টি eventually consistent read করে। প্রতিটি item 7 KB। Table-এর কত read capacity unit লাগবে?

- A. 40
- B. 80
- C. 140
- D. 160

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** 7 KB round হয়ে 4 KB-র দুটি block হয়, তাই একটি strongly consistent read-এ 2 unit লাগে। Eventually consistent read-এ অর্ধেক, অর্থাৎ 1 unit, তাই 80টি read-এ 80 লাগে। 160 হলো strongly consistent read-এর উত্তর। 40-এ প্রতিটি item-কে একটি block ধরা হয়েছে, আর 140-তে round করার আগেই গুণ করা হয়েছে।

</details>
