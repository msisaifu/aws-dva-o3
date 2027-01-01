# AWS console-এ DynamoDB ল্যাব

**Domains:** Development with AWS Services, Security, Testing and Deployment, Troubleshooting and Optimization

এটি DynamoDB ল্যাবের console সংস্করণ। আপনি একটি ছোট online shop-এর data layer বানাবেন: product, দুইভাবে খোঁজা যায় এমন order, এমন কেনাকাটা যাতে stock-এর বেশি কখনো বিক্রি হয় না, আর নিজে থেকে update হওয়া বিক্রির হিসাব। সবকিছু click করে বানাবেন, আর গুরুত্বপূর্ণ পর্দাগুলোর আসল screenshot দেওয়া আছে। **প্রতিটি লেভেল শুরু হয় তত্ত্ব দিয়ে, তারপর সেটি console-এ হাতে-কলমে করবেন।** সব code **Python ও Node.js**-এ আছে।

```flow
**লেভেল 1 থেকে 2:** item, তারপর key, Query ও Scan
**লেভেল 3 থেকে 4:** প্রথম function, তারপর খোঁজার দ্বিতীয় উপায়
**লেভেল 5 থেকে 7:** নিরাপদ update | সব হবে অথবা কিছুই হবে না এমন কেনাকাটা | একসঙ্গে অনেক item লোড
**লেভেল 8 থেকে 9:** stream দিয়ে পরিবর্তনে সাড়া দেওয়া, আর পুরোনো item মুছে যাওয়া
**লেভেল 10 থেকে 11:** capacity, backup ও alarm, তারপর একটি template
```

লেভেলগুলোর নম্বর ও বিষয় [CLI সংস্করণের](dynamodb.bn.html) মতোই। দুটিই করলে ভালো অনুশীলন হয়, তবে একটি পরিষ্কার করে অন্যটি শুরু করুন, কারণ দুটিতে একই নাম ব্যবহার করা হয়েছে। প্রতিটি লেভেলের শেষে একটি checklist আছে, তাই সেখানে সহজেই থামতে পারেন।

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
- এমন একটি IAM identity, যা DynamoDB, Lambda, IAM, SQS, S3, CloudWatch ও CloudFormation পরিচালনা করতে পারে। Root user ব্যবহার করবেন না।
- একটি web browser। কয়েকটি ধাপে command লাগে। সেগুলো চালাবেন **AWS CloudShell**-এ, যা console-এর ভেতরের একটি terminal। কিছু install করতে হবে না।
- শুধু লেভেল 11-এর জন্য, আপনার computer-এ zip file বানানোর একটি উপায়

Lambda নতুন লাগছে? আগে [Lambda console ল্যাবটি](lambda-console.bn.html) করুন। এই ল্যাবে DynamoDB বিস্তারিত বোঝানো হয়েছে, আর role ও function-এর অংশ দ্রুত এগিয়েছে।

> যেকোনো code block-এর ওপরের ট্যাব থেকে **আপনার ভাষা বেছে নিন**: Python বা Node.js। শেষ পর্যন্ত সেটিই রাখুন।

> **খরচ:** table-গুলো on-demand mode-এ চলে, তাই প্রতিটি request ও storage-এর জন্য টাকা দেন। এই ল্যাবে কয়েকশো ছোট request হয়। লেভেল 10-এ point-in-time recovery চালু হয়, যার দাম table-এর আকার অনুযায়ী, আর এই table-গুলো খুবই ছোট। আগে একটি AWS Budgets alert বানান, আর শেষে অবশ্যই পরিষ্কার করুন।

### ধাপ 0.1: Region বেছে নিন ও CloudShell খুলুন

1. AWS console-এ sign in করুন, ওপরে ডান দিকের Region menu খুলে **Asia Pacific (Singapore)**, `ap-southeast-1` বেছে নিন।
2. ওপরের **CloudShell** icon-এ চাপুন। Terminal প্রস্তুত হলে এটি paste করুন:

```bash
mkdir -p ~/dva-dynamodb && cd ~/dva-dynamodb
export AWS_PAGER=""
aws sts get-caller-identity --query Account --output text
```

শেষ command আপনার account number দেখায়। Screenshot-গুলো 2026 সালের ডিসেম্বরে নেওয়া। AWS প্রায়ই console বদলায়, তাই কোনো বোতাম অন্য জায়গায় থাকতে পারে। ছবি ও লেখায় `111122223333` মানে আপনার account number। **এর জায়গায় নিজেরটি বসান।**

পরে CloudShell বন্ধ হয়ে গেলে প্রথম দুটি লাইন আবার চালান।

- [ ] CloudShell আপনার account number দেখাচ্ছে

## লেভেল 1: একটি table, একটি item

**লক্ষ্য:** একটি item তৈরি করা, পড়া, বদলানো এবং ভুল করে নষ্ট করা।

### তত্ত্ব: Table, item ও attribute

একটি **table**-এ থাকে **item**, আর item হলো কিছু **attribute**-এর সমষ্টি। শুধু key সব item-এ একই ধরনের হতে হয়। বাকি সবকিছু item ভেদে আলাদা হতে পারে।

**Partition key** দেখে DynamoDB ঠিক করে item কোথায় রাখবে। Table-এ শুধু এই key থাকলে প্রতিটি মান একবারই থাকতে পারে।

লেখার দুটি উপায় আছে, আর দুটি গুলিয়ে ফেললে data নষ্ট হয়:

| Action | যা করে |
| --- | --- |
| `UpdateItem` | শুধু উল্লেখ করা attribute বদলায় |
| `PutItem` | কোনো সতর্কতা ছাড়াই **পুরো item বদলে দেয়** |

### ধাপ 1.1: একটি table তৈরি করুন

1. **DynamoDB**-তে **Tables** খুলে **Create table** চাপুন।
2. Table-এর নাম দিন `dva-lab-products`, আর partition key দিন `productId`। Sort key খালি রাখুন।

![একটি table-এর জন্য নাম ও partition key-ই যথেষ্ট।](images/dynamodb/create-products.webp)

3. **Default settings** রাখুন, আর নিচের তালিকাটি দেখুন। **Capacity mode** হলো **On-demand**, তাই capacity নিয়ে পরিকল্পনা করতে হয় না।

![Default setting, on-demand capacity-সহ।](images/dynamodb/table-settings.webp)

4. **Create table** চাপুন, আর status **Active** হওয়া পর্যন্ত অপেক্ষা করুন।

### ধাপ 1.2: একটি item লিখুন ও পড়ুন

1. বাঁ দিকের menu থেকে **Explore items** খুলে `dva-lab-products` select করুন। **Create item** চাপুন।
2. **JSON view** বেছে নিন। **View DynamoDB JSON** চালু রেখে সবকিছু মুছে এটি বসান:

```json
{
  "productId": { "S": "p-1" },
  "name": { "S": "Coffee mug" },
  "priceCents": { "N": "1800" },
  "stock": { "N": "5" }
}
```

![প্রতিটি মানের সঙ্গে তার type থাকে: string-এর জন্য S, number-এর জন্য N।](images/dynamodb/item-json.webp)

3. **Create item** চাপুন।

![Item সেভ হয়েছে। নিচে console table-টি scan করে পড়ার খরচ দেখাচ্ছে।](images/dynamodb/item-saved.webp)

সংখ্যা text হিসেবে যায়, যাতে কোনো অঙ্ক হারিয়ে না যায়। কোনো item খুলে **View DynamoDB JSON** switch বন্ধ করলে type-এর চিহ্নগুলো চলে যায়। SDK-ও এগুলো আড়াল করতে পারে, লেভেল 3-এ দেখবেন।

### ধাপ 1.3: নষ্ট করার চেষ্টা করুন

1. আবার **Create item** চাপুন, আর একই key দিয়ে একটি item লিখুন:

```json
{
  "productId": { "S": "p-1" },
  "priceCents": { "N": "1950" }
}
```

2. **Create item** চাপুন।

![Console ফিরিয়ে দেয়, কারণ এটি আপনার হয়ে একটি শর্ত যোগ করে।](images/dynamodb/item-exists.webp)

এই সুরক্ষা আসে **console** থেকে, table থেকে নয়। যে program `PutItem` ডাকে, তার এই সুরক্ষা নেই। **Cancel** চেপে CloudShell-এ একই চেষ্টা করুন:

```bash
aws dynamodb put-item --table-name dva-lab-products \
  --item '{"productId": {"S": "p-1"}, "priceCents": {"N": "1950"}}'
```

Item-টি পড়ুন:

```bash
aws dynamodb get-item --table-name dva-lab-products --key '{"productId": {"S": "p-1"}}'
```

নাম ও stock হারিয়ে গেছে।

3. **Explore items**-এ **Run** চাপুন, item-টিতে টিক দিন, তারপর **Actions** থেকে **Delete items** বেছে নিন। এরপর ধাপ 1.2-এর পুরো mug-টি আবার তৈরি করুন।

### ধাপ 1.4: একটি reserved word

```bash
aws dynamodb update-item --table-name dva-lab-products \
  --key '{"productId": {"S": "p-1"}}' \
  --update-expression "SET name = :name" \
  --expression-attribute-values '{":name": {"S": "Blue coffee mug"}}'
```

```text
Invalid UpdateExpression: Attribute name is a reserved keyword; reserved keyword: name
```

নামটির জায়গায় `#` দিয়ে শুরু হওয়া একটি বিকল্প নাম দিন:

```bash
aws dynamodb update-item --table-name dva-lab-products \
  --key '{"productId": {"S": "p-1"}}' \
  --update-expression "SET #n = :name" \
  --expression-attribute-names '{"#n": "name"}' \
  --expression-attribute-values '{":name": {"S": "Blue coffee mug"}}' \
  --return-values ALL_NEW
```

এবার দাম ও stock আগের মতোই আছে, কারণ `UpdateItem` শুধু উল্লেখ করা জিনিস বদলায়।

- [ ] ধাপ 1.3-এ নাম ও stock-এর কী হয়েছিল ব্যাখ্যা করতে পারেন
- [ ] `#n` ও `:name` কীসের জন্য জানেন

> **পরীক্ষার সূত্র:** `GetItem` default-এ **eventually consistent**, তাই একটু আগের write না-ও দেখাতে পারে। সর্বশেষ মান পেতে strongly consistent read চান, এতে পড়ার খরচ দ্বিগুণ।

## লেভেল 2: Key, Query ও Scan

**লক্ষ্য:** প্রশ্ন দেখে key ডিজাইন করা, এবং ভালো key কতটা বাঁচায় তা মাপা।

### তত্ত্ব: প্রশ্ন দিয়ে শুরু করুন

Shop-এর দুটি প্রশ্ন: "এই customer কী কী order করেছেন, নতুনগুলো আগে?" এবং "এই warehouse-এর এখনো কী কী পাঠানো বাকি?" এই লেভেলে প্রথমটির উত্তর মিলবে।

একটি key-র দুটি অংশ থাকতে পারে। একই **partition key**-র item একসঙ্গে থাকে, **sort key** অনুযায়ী সাজানো। তাই পড়ার দুটি উপায় আছে:

| | Query | Scan |
| --- | --- | --- |
| যা পড়ে | একটি partition key-র মান | পুরো table |
| যা লাগে | Partition key, `=` দিয়ে | কিছুই না |
| Sort key | `=`, `<`, `>`, `BETWEEN` ও `begins_with` চলে | ব্যবহার হয় না |

**Filter** চলে পড়ার **পরে**। এতে উত্তর ছোট হয়, কিন্তু খরচ কখনো কমে না।

1 MB পড়া হলে, বা `Limit`-এ দেওয়া সংখ্যক item পড়া হলেও পড়া থেমে যায়। তখন উত্তরে একটি `LastEvaluatedKey` থাকে। এগোতে হলে সেটি `ExclusiveStartKey` হিসেবে ফেরত পাঠান। একটি page খালি হলেও এর পরে আরও থাকতে পারে: **শুধু `LastEvaluatedKey` না থাকলেই বুঝবেন শেষ।**

### ধাপ 2.1: দুই অংশের key দিয়ে table তৈরি করুন

1. `dva-lab-orders` নামে একটি table তৈরি করুন। Partition key দিন `customerId`, আর sort key `orderId`। দুটিতেই **String** রাখুন, আর default setting রাখুন।

![Sort key প্রত্যেক customer-এর order সাজিয়ে রাখে।](images/dynamodb/create-orders.webp)

প্রতিটি order ID শুরু হয় তারিখ দিয়ে, যেমন `2026-12-08#0035`, তাই ID অনুযায়ী সাজালে তারিখ অনুযায়ীও সাজানো হয়।

### ধাপ 2.2: 100টি order যোগ করুন

Table **Active** হলে CloudShell-এ এটি paste করুন:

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

তারপর script-টি চালান:

```bash
chmod +x seed.sh
./seed.sh
```

একটি batch-এ সর্বোচ্চ **25**টি put ও delete থাকতে পারে, তাই 100টি order-এর জন্য চারটি লাগে। প্রতিটি `"UnprocessedItems": {}` দেখাবে, অর্থাৎ কিছুই বাদ পড়েনি। লম্বা `invoiceText` থাকায় order-গুলো মাপার মতো বড় হয়।

### ধাপ 2.3: Query দিয়ে প্রশ্ন করুন

1. **Explore items**-এ `dva-lab-orders` select করে **Query** বেছে নিন।
2. `customerId`-এর মান দিন `c-1`, আর **Sort descending**-এ টিক দিন।

![Query সব সময় একটি partition key উল্লেখ করে।](images/dynamodb/query-form.webp)

3. **Run** চাপুন।

![বিশটি order, নতুনগুলো আগে। যা পড়া হয়েছে, সবই ফেরত এসেছে।](images/dynamodb/query-result.webp)

4. এবার `orderId`-এর পাশের **Equal to** বদলে **Begins with** করুন, আর লিখুন `2026-12-1`। 10 থেকে 19 ডিসেম্বরের দশটি order পাবেন। তারপর মানটি মুছে আবার **Equal to** করে দিন।

### ধাপ 2.4: Filter যোগ করুন, তারপর Scan-এর সঙ্গে তুলনা করুন

1. **Filters** খুলুন। দিন `status`, **Equal to**, **String** ও `OPEN`। **Run** চাপুন।

![পাঁচটি order ফেরত এসেছে, কিন্তু বিশটি পড়া হয়েছে, দামও বিশটির।](images/dynamodb/query-filter.webp)

2. ওপরে **Scan** বেছে নিন। Filter বদলে `customerId`, **Equal to**, `c-1` করে চালান।

![একই বিশটি order, কিন্তু Scan পুরো table পড়েছে।](images/dynamodb/scan-filter.webp)

| খোঁজা | ফেরত এসেছে | পড়েছে | Read unit |
| --- | --- | --- | --- |
| Query | 20 | 20 | 1.5 |
| Filter-সহ Query | 5 | 20 | 1.5 |
| Filter-সহ Scan | 20 | 100 | 8 |

- Scan 100টি order-ই পড়েছে এবং 80টি ফেলে দিয়েছে। দশ লাখ order থাকলে দশ লাখই পড়ত।
- Filter-সহ Query কম order পেয়েছে, কিন্তু খরচ প্রথমটির সমান।
- Console কয়েক ভাগে পড়ে, তাই এর Scan-এর খরচ CLI-র চেয়ে একটু বেশি হতে পারে।

> Console আপনার শেষ খোঁজাটি মনে রাখে। ফল অদ্ভুত লাগলে আগে **Reset** চাপুন।

- [ ] Table-এর তিনটি সারিই ব্যাখ্যা করতে পারেন
- [ ] আরও page আছে কি না, program কীভাবে বোঝে জানেন

## লেভেল 3: Function থেকে পড়ুন

**লক্ষ্য:** একজন customer-এর order page করে ফেরত দেওয়া, নতুনগুলো আগে।

### তত্ত্ব: Table-এর জন্য least privilege

Function তার **execution role**-এর permission দিয়ে table-এ পৌঁছায়। শুধু দরকারি action দিন, আর শুধু সেই table-এ। এখানে তা হলো `dva-lab-orders`-এ `dynamodb:Query`। Index একটি আলাদা resource, যার ARN শেষ হয় `/index/` ও তার নাম দিয়ে।

Function `Limit` দিয়ে page বানায়, আর শেষ key-টি `next` হিসেবে caller-কে দেয়।

### ধাপ 3.1: শুধু query করতে পারে এমন role তৈরি করুন

1. **IAM**-এ একটি role তৈরি করুন। **AWS service** রাখুন, আর use case হিসেবে **Lambda** বেছে নিন।
2. `AWSLambdaBasicExecutionRole` খুঁজে টিক দিন। এটি log লিখতে দেয়, আর কিছু নয়।
3. Role-এর নাম দিন `dva-lab-shop-role`, আর তৈরি করুন।
4. নতুন role-টি খুলুন। **Add permissions**, তারপর **Create inline policy**, তারপর **JSON** চাপুন। নিজের account number দিয়ে এটি বসান:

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

5. নাম দিন `read-orders`, আর তৈরি করুন।

### ধাপ 3.2: Function তৈরি করুন

এই ল্যাবে একই নিয়মে পাঁচটি function তৈরি করবেন। **প্রতিবার এই তালিকায় ফিরে আসুন**, আর শুধু নাম, role, variable ও code বদলান।

1. **Lambda**-তে **Create function** চেপে নাম দিন `dva-lab-list-orders`।

::: python
2. Runtime হিসেবে **Python 3.13** বেছে নিন।
:::

::: node
2. Runtime হিসেবে **Node.js 24.x** বেছে নিন।
:::

3. **Additional settings** খুলুন। **ARM64 architecture** চালু করুন।
4. **Custom execution role** চালু করুন। **Use existing role** বেছে `dva-lab-shop-role` select করুন। **এটি বাদ দেবেন না**, নইলে console এমন একটি role বানাতে পারে, যা বেশির ভাগ AWS service ব্যবহার করতে পারে।
5. Function-টি তৈরি করুন।
6. **Configuration** খুলুন। **General configuration**-এ memory 256 MB ও timeout 15 সেকেন্ড দিন।
7. **Environment variables**-এ `ORDERS_TABLE` যোগ করুন, মান `dva-lab-orders`।

::: python
8. **Code** tab-এ `lambda_function.py`-এর সবকিছু মুছে এটি বসান, তারপর **Deploy** চাপুন:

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

`resource` interface type-এর চিহ্নগুলো আড়াল করে। এটি সংখ্যা ফেরত দেয় `Decimal` হিসেবে, যা Lambda JSON-এ বদলাতে পারে না, তাই code সেগুলো `int` দিয়ে বদলে নেয়।
:::

::: node
8. **Code** tab-এ `index.mjs`-এর সবকিছু মুছে এটি বসান, তারপর **Deploy** চাপুন:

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
:::

`#s` বসেছে `status`-এর জায়গায়, এটিও reserved word। Projection **উত্তর** ছোট করে, কিন্তু filter-এর মতোই পড়ার খরচ কমায় না।

### ধাপ 3.3: Page উল্টে দেখুন

1. **Test** tab-এ `{"customerId": "c-1", "limit": 2}` লিখে **Test** চাপুন। **Details** খুলুন।

![প্রথম page। এর শেষে আছে পরের call-এর মান।](images/dynamodb/page-result.webp)

2. উত্তরের শেষে থাকে `"next": "2026-12-19#0090"`। সেটি ফেরত পাঠান:

```json
{ "customerId": "c-1", "limit": 2, "next": "2026-12-19#0090" }
```

এর আগের আরও দুটি order পাবেন।

- [ ] দুটি page-এ কোনো order দুবার আসেনি বা বাদ পড়েনি

## লেভেল 4: খোঁজার দ্বিতীয় উপায়

**লক্ষ্য:** Scan ছাড়াই উত্তর দেওয়া, "এই warehouse-এর এখনো কী কী পাঠানো বাকি?"

### তত্ত্ব: Secondary index

`warehouse` key-র অংশ নয়, তাই table-এর Query এটি ব্যবহার করতে পারে না। **Global secondary index** (GSI) হলো অন্য key দিয়ে সাজানো table-এর একটি কপি, যা DynamoDB নিজেই হালনাগাদ রাখে। কোন attribute কপি হবে, তা বলে **projection**।

| | Global index (GSI) | Local index (LSI) |
| --- | --- | --- |
| Partition key | যেকোনোটি | Table-এর মতোই |
| কখন যোগ করা যায় | যেকোনো সময় | শুধু table তৈরির সময় |
| Strongly consistent read | না | হ্যাঁ |
| Capacity | নিজস্ব | Table-এর সঙ্গে ভাগ করা |
| সীমা | প্রতি table-এ default 20টি | প্রতি table-এ 5টি, এবং প্রতিটি partition key মানের জন্য 10 GB |

যে item-এ index-এর key attribute নেই, সেটি index-এ আসেই না। পাঠানো হয়ে যাওয়া order-এ `openSince` নেই, তাই index-এ শুধু খোলা order থাকে। একে **sparse index** বলে: ছোট, সস্তা এবং আগে থেকেই ছাঁকা।

### ধাপ 4.1: Index যোগ করুন

1. **Tables**-এ `dva-lab-orders` খুলুন। **Indexes** tab-এ **Create index** চাপুন।
2. নাম দিন `to-send`। Partition key দিন `warehouse`, আর sort key `openSince`।

![Index একই order-গুলো warehouse ও তারিখ অনুযায়ী সাজায়।](images/dynamodb/index-keys.webp)

Form-এ আরও attribute যোগ করার সুযোগ আছে। Global index-এর প্রতিটি key-তে সর্বোচ্চ চারটি attribute থাকতে পারে, তাই কয়েকটি মান জোড়া দিয়ে একটি attribute বানানোর আর দরকার নেই।

3. Warm throughput-সহ বাকি setting যেমন আছে রাখুন। বেশি মান দিলে বাড়তি খরচ হয়। **Attribute projections**-এ **Include** বেছে `totalCents` লিখুন।

![Key সব সময় কপি হয়। আমরা একটি attribute যোগ করি, আর লম্বা text বাদ দিই।](images/dynamodb/index-projection.webp)

4. **Create index** চাপুন। DynamoDB এখন আগের order-গুলো দিয়ে index ভরে। আমাদের পরীক্ষায় মাত্র 100টি order-এও নয় মিনিট লেগেছে। এই সময়ও table কাজ করে, তাই লেভেল 5 শুরু করে পরে ফিরে আসতে পারেন।

### ধাপ 4.2: ব্যবহার করুন

1. Index **Active** হলে **Explore items** খুলে `dva-lab-orders` select করুন, আর **Query** বেছে নিন।
2. **Select a table or index**-এ `to-send` index বেছে নিন। `warehouse`-এ `SYD` লিখে **Run** চাপুন।

![Sydney-র নয়টি খোলা order, পুরোনোগুলো আগে, খরচ আধা read unit।](images/dynamodb/index-result.webp)

লেভেল 5-এ Sydney-র কোনো order আগেই পাঠিয়ে থাকলে একটি কম দেখবেন।

- [ ] Index শুধু খোলা order দেখাচ্ছে
- [ ] যে একটি পরিস্থিতিতে LSI লাগে, সেটি বলতে পারেন

> **পরীক্ষার সূত্র:** provisioned mode-এ GSI-র write capacity কম হলে **table-এর write-ও throttle হয়**। GSI হালনাগাদ হয় table-এর একটু পরে, তাই এতে strongly consistent read সম্ভব নয়।

## লেভেল 5: দুজন মানুষ, একটি order

**লক্ষ্য:** একজনের পরিবর্তন যেন চুপচাপ আরেকজনেরটি মুছে না দেয়।

### তত্ত্ব: Optimistic locking

```flow
দুজন কর্মী একটি order পড়েন, **version 1**
প্রথমজন `version = 1` শর্তে সেটি পাঠান: কাজ হয়, order এখন version 2
দ্বিতীয়জন একই `version = 1` শর্তে চেষ্টা করেন: DynamoDB **ফিরিয়ে দেয়**
Application দ্বিতীয়জনকে দেখায় কী বদলেছে
```

আসলে কিছুই lock হয় না। Write শুধু যাচাই করে, item-টি এখনো আপনার পড়া অবস্থাতেই আছে কি না। ফিরিয়ে দেওয়া write-ও write capacity খরচ করে।

### ধাপ 5.1: Function তৈরি করুন

ধাপ 3.2-এর মতো `dva-lab-ship-order` তৈরি করুন, একই role `dva-lab-shop-role` ও একই variable `ORDERS_TABLE` দিয়ে। এর code:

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

Error-এর ভেতরের item-এ type-এর চিহ্ন থেকে যেতে পারে, তাই শেষের লাইনগুলো দুই রূপই মেনে নেয়।
:::

- `REMOVE openSince` order-টিকে `to-send` index থেকেও সরিয়ে দেয়।
- `ReturnValuesOnConditionCheckFailure` item-এর বর্তমান অবস্থা ফেরত দেয়, তাই আরেকবার পড়তে হয় না।

এই event দিয়ে পরীক্ষা করুন:

```json
{ "customerId": "c-1", "orderId": "2026-12-05#0020", "version": 1 }
```

![Role শুধু query করতে পারে, তাই update ফিরিয়ে দেওয়া হয়েছে।](images/dynamodb/update-denied.webp)

### ধাপ 5.2: Update-এর অনুমতি দিন ও আবার চেষ্টা করুন

1. `dva-lab-shop-role`-এ আরেকটি inline policy যোগ করুন। নাম দিন `update-orders`:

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

2. Function-এ ফিরে **Configuration**, তারপর **General configuration** খুলে timeout 16 সেকেন্ড করুন।

> **Timeout বদলাচ্ছেন কেন?** এতে Lambda একটি নতুন environment চালু করে। আমাদের পরীক্ষায়, একটু আগে ফিরিয়ে দেওয়া function policy যোগ করার পরেও পাঁচ মিনিটের বেশি অনুমতি পায়নি। নতুন environment-এ কয়েক সেকেন্ডেই কাজ করেছে।

3. একই event দুবার পাঠান। তারপর `orderId`-তে `no-such-order` দিয়ে আরেকবার পাঠান।

| Call | উত্তর |
| --- | --- |
| প্রথম | `{"result": "shipped", "version": 2}` |
| দ্বিতীয় | `{"result": "conflict", "currentVersion": 2}` |
| অজানা order | `{"result": "not found"}` |

![দ্বিতীয়জন জানতে পারেন যে order বদলে গেছে। কিছুই মুছে যায়নি।](images/dynamodb/conflict.webp)

- [ ] দ্বিতীয় call ফিরিয়ে দেওয়া হয়েছে, আর কিছুই মুছে যায়নি

> **পরীক্ষার সূত্র:** `ConditionalCheckFailedException` পেলে একই request আবার পাঠাবেন না, আবারও ব্যর্থ হবে। Item-টি পড়ুন, সিদ্ধান্ত নিন, তারপর নতুন version দিয়ে লিখুন। SDK throttling-এ নিজেই retry করে, এতে করে না।

## লেভেল 6: শেষ mug একবারই বিক্রি করুন

**লক্ষ্য:** order সেভ করা **এবং** stock কমানো, অথবা কোনোটিই না করা।

### তত্ত্ব: Transaction

আগে stock কমিয়ে দ্বিতীয় write ব্যর্থ হলে একটি mug হাওয়া হয়ে যেত। **Transaction** দুটি পরিবর্তনই করে, নয়তো একটিও করে না।

- `TransactWriteItems` নামে কোনো permission নেই। Transaction-এর ভেতরের action-গুলোর permission লাগে।
- `ClientRequestToken` **10 মিনিট** পর্যন্ত একই request আবার এলে ক্ষতি হতে দেয় না। এর পরেও order-এর একটি শর্ত duplicate ঠেকায়, কারণ order ID তৈরি হয় request ID থেকে।
- `CancellationReasons`-এ প্রতিটি action-এর জন্য একটি করে অংশ থাকে, একই ক্রমে, তাই কোন শর্ত ব্যর্থ হয়েছে বোঝা যায়।

### ধাপ 6.1: অনুমতি দিন

`dva-lab-shop-role`-এ তৃতীয় একটি inline policy যোগ করুন। নাম দিন `place-orders`:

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

### ধাপ 6.2: Function তৈরি করুন

ধাপ 3.2-এর মতো `dva-lab-place-order` তৈরি করুন, role `dva-lab-shop-role`। এর দুটি variable লাগে: `ORDERS_TABLE`, মান `dva-lab-orders`, আর `PRODUCTS_TABLE`, মান `dva-lab-products`।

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

Function দাম পড়ে table থেকে। Caller যে দাম পাঠায়, তা কখনো বিশ্বাস করবেন না।

### ধাপ 6.3: Mug কিনুন

Stock-এ পাঁচটি mug আছে, আর প্রত্যেক customer তিনটি চান। এই event দুবার পাঠান:

```json
{ "customerId": "c-1", "productId": "p-1", "quantity": 3, "date": "2026-12-29", "requestId": "r-1" }
```

তারপর অন্য একজন customer-এর order পাঠান:

```json
{ "customerId": "c-2", "productId": "p-1", "quantity": 3, "date": "2026-12-29", "requestId": "r-2" }
```

![মাত্র দুটি mug বাকি, তাই দ্বিতীয় customer পরিষ্কার উত্তর পান।](images/dynamodb/out-of-stock.webp)

প্রথম call order দেয়। দ্বিতীয়টি একই request আবার পাঠায়, যেমন অস্থির customer বা SDK-র retry করত, এবং সেটিও `placed` বলে, কিন্তু কিছুই বদলায় না। তৃতীয়টি `out of stock`। **Explore items**-এ mug-টি দেখুন: এর stock 2, মাইনাস এক নয়।

- [ ] একই request আবার পাঠালে আরও stock কমেনি
- [ ] ফিরিয়ে দেওয়া order কোনো table-এই চিহ্ন রাখেনি

> **পরীক্ষার সূত্র:** একটি transaction-এ সর্বোচ্চ **100**টি action ও 4 MB থাকতে পারে, একই account ও Region-এ, আর সাধারণ write-এর **দ্বিগুণ** capacity লাগে। Error-এ `TransactionConflict` থাকলে বুঝবেন, একই সময়ে অন্য request একই item বদলাচ্ছিল। সেটি আবার চেষ্টা করা যায়।

## লেভেল 7: অনেক item লোড করুন

**লক্ষ্য:** একটি বড় batch লেখা, এবং DynamoDB যে অংশ করতে পারেনি তা সামলানো।

### তত্ত্ব: Batch মানে transaction নয়

`BatchWriteItem` সফল হয়েও কিছু item `UnprocessedItems`-এ ফেরত দিতে পারে, সাধারণত throttling-এর কারণে। সেগুলো আবার পাঠানো আপনার কাজ।

| | `BatchWriteItem` | `TransactWriteItems` |
| --- | --- | --- |
| সীমা | 25টি put বা delete, 16 MB | 100টি action, 4 MB |
| সব হবে অথবা কিছুই না | না | হ্যাঁ |
| Condition ও update | না | হ্যাঁ |
| Write capacity | স্বাভাবিক | দ্বিগুণ |

### ধাপ 7.1: Function তৈরি করে চালান

ধাপ 3.2-এর মতো `dva-lab-load-orders` তৈরি করুন, role `dva-lab-shop-role` ও variable `ORDERS_TABLE` দিয়ে।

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

`batch_writer` 25টি করে দল বানায় এবং unprocessed item আবার পাঠায়। নিচের স্তরের `client` ব্যবহার করলে এই loop নিজেকেই লিখতে হতো।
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

অপেক্ষার সময় প্রতিবার দ্বিগুণ হয় এবং কিছুটা এলোমেলো থাকে। একে **exponential backoff with jitter** বলে।
:::

1. `{"customerId": "c-9", "count": 60}` দিয়ে পরীক্ষা করুন। উত্তর আসবে `{"loaded": 60}`।
2. Order-গুলো গুনুন। **Explore items**-এ `dva-lab-orders`-এ customer `c-9`-এর Query চালান, অথবা CloudShell ব্যবহার করুন:

```bash
aws dynamodb query --table-name dva-lab-orders --select COUNT \
  --key-condition-expression "customerId = :c" \
  --expression-attribute-values '{":c": {"S": "c-9"}}' --query Count
```

- [ ] 60টি order-ই পৌঁছেছে

## লেভেল 8: পরিবর্তনে সাড়া দিন

**লক্ষ্য:** প্রতিটি customer-এর মোট কেনাকাটার হিসাব রাখা, যা duplicate ও খারাপ data সামলাতে পারে।

### তত্ত্ব: Stream, পুনরাবৃত্তি ও খারাপ record

**Stream** একটি table-এর প্রতিটি পরিবর্তন **24 ঘণ্টা** ধরে রাখে। Lambda সেটি পড়ে এবং আপনার function-কে record-এর batch দেয়। একই item-এর পরিবর্তন সব সময় ক্রম অনুযায়ী আসে।

- **পুনরাবৃত্তি:** Lambda প্রতিটি record **অন্তত একবার** দেয়। Function শুধু মোটে যোগ করলে, একই record আবার এলে একই order দুবার গোনা হতো। তাই একটি transaction দুটি কাজ করে: record-এর `eventID` মনে রাখে, আর মোটে যোগ করে। আবার এলে প্রথম অংশ ব্যর্থ হয়, তাই কিছুই যোগ হয় না।
- **খারাপ record:** default-এ Lambda ব্যর্থ record **মেয়াদ শেষ হওয়া পর্যন্ত** retry করে, আর সেই shard-এ এর পেছনের সবকিছু আটকে থাকে। Retry-র সীমা ও একটি failure queue তা ঠেকায়।
- **Partial batch response:** function ব্যর্থ record-টি জানায়। Lambda আগেরগুলো সম্পন্ন ধরে নেয় এবং সেখান থেকে আবার চেষ্টা করে।

### ধাপ 8.1: Stream চালু করুন

1. `dva-lab-orders` table খুলুন, তারপর **Exports and streams** tab।
2. **DynamoDB stream details**-এর পাশে **Turn on** চাপুন। এর নিচেরটি Kinesis-এর জন্য, সেটি আলাদা service।

![দুই ধরনের stream। আমাদের প্রথমটি দরকার।](images/dynamodb/stream-off.webp)

3. **New image** বেছে **Turn on stream** চাপুন।

![প্রতিটি record-এ পরিবর্তনের পরের item থাকবে।](images/dynamodb/stream-type.webp)

### ধাপ 8.2: হিসাবের table, queue ও role তৈরি করুন

1. DynamoDB-তে `dva-lab-sales` table তৈরি করুন, partition key `id`, sort key ছাড়া।
2. **SQS**-এ **Create queue** চাপুন। **Standard** রেখে নাম দিন `dva-lab-sales-failed`, আর তৈরি করুন।
3. IAM-এ ধাপ 3.1-এর মতো `AWSLambdaBasicExecutionRole`-সহ Lambda-র জন্য একটি role তৈরি করুন। নাম দিন `dva-lab-sales-role`, আর `count-sales` নামে এই inline policy যোগ করুন:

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

Stream-এর নিজস্ব ARN আছে, table-এর ARN-এর নিচে। Table-এর permission-এ সেটি পড়ে না।

### ধাপ 8.3: Consumer তৈরি করুন

ধাপ 3.2-এর মতো `dva-lab-count-sales` তৈরি করুন, তবে role হবে **`dva-lab-sales-role`**। এর একমাত্র variable `SALES_TABLE`, মান `dva-lab-sales`।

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

### ধাপ 8.4: Stream-এর সঙ্গে যুক্ত করুন

1. Function-এর পাতায় **Configuration**, তারপর **Triggers** খুলে **Add trigger** চাপুন। Source হিসেবে **DynamoDB** বেছে নিন।
2. Table-এর ঘরে **তালিকা থেকে** `dva-lab-orders` বেছে নিন। নাম লিখে **Use:** দিয়ে শুরু হওয়া অংশটি নিলে form বলে "Invalid input"।
3. **Starting position** দিন **Trim horizon**, যা stream-এর সবচেয়ে পুরোনো record থেকে শুরু করে। **Latest** দিলে নতুনগুলো থেকে শুরু হতো।
4. **Additional settings** খুলে এগুলো দিন:

| Setting | মান |
| --- | --- |
| On-failure destination | `arn:aws:sqs:ap-southeast-1:111122223333:dva-lab-sales-failed` |
| Retry attempts | `2` |
| Split batch on error | চালু |
| Report batch item failures | চালু |

![দুটি retry, তারপর ছোট batch, তারপর failure queue।](images/dynamodb/trigger-retries.webp)

5. **Filter criteria**-তে **Add** চেপে এটি লিখুন। তারপর পাতার শেষে **Add** চাপুন।

```json
{"eventName": ["INSERT"]}
```

Filter শুধু নতুন order পাঠায়। Order পাঠানো একটি `MODIFY`, তাই তাতে function চলে না, খরচও হয় না। Trigger-এর state **Enabled** হওয়া পর্যন্ত অপেক্ষা করুন।

### ধাপ 8.5: কিনুন, পাঠান, আর কিছু ভাঙুন

1. এই event দিয়ে `dva-lab-place-order` পরীক্ষা করুন:

```json
{ "customerId": "c-3", "productId": "p-1", "quantity": 1, "date": "2026-12-29", "requestId": "r-3" }
```

2. এটি দিয়ে `dva-lab-ship-order` পরীক্ষা করুন:

```json
{ "customerId": "c-3", "orderId": "2026-12-29#r-3", "version": 1 }
```

3. **Explore items**-এ `dva-lab-orders`-এ `totalCents` ছাড়া একটি item তৈরি করুন:

```json
{ "customerId": { "S": "c-3" }, "orderId": { "S": "2026-12-29#broken" } }
```

4. `requestId`-তে `r-4` দিয়ে আবার `dva-lab-place-order` পরীক্ষা করুন।
5. এক মিনিট অপেক্ষা করুন। তারপর **Explore items**-এ `dva-lab-sales` খুলুন।

![দুটি ভালো order, 3,600 সেন্ট, আর প্রতিটির জন্য মনে রাখা একটি event।](images/dynamodb/sales-items.webp)

মোট হিসাবে **দুটি** order দেখায়। Order পাঠানোয় কিছু যোগ হয়নি, আর ভাঙা order-টি পরেরটিকে আটকায়নি। ছবিতে `event#old`-ও আছে, সেটি পরের লেভেলে যোগ করবেন।

6. Failure queue-এর address বের করে সেভ করুন। এটি কিছু দেখাবে না:

```bash
URL=$(aws sqs get-queue-url --queue-name dva-lab-sales-failed --query QueueUrl --output text)
```

ভাঙা record-এর message-টি দেখুন:

```bash
aws sqs receive-message --queue-url "$URL" --wait-time-seconds 10 \
  --query "Messages[0].Body" --output text
```

এটি ব্যর্থতার বর্ণনা দেয় এবং stream-এ অবস্থান জানায় (`DDBStreamBatchInfo`), **item-টি নয়**। এটি দিয়ে 24 ঘণ্টার মধ্যে record-টি খুঁজে নিন।

- [ ] প্রতিটি ভালো order একবারই গোনা হয়েছে
- [ ] ভাঙা record-টি queue-তে পৌঁছেছে

> **পরীক্ষার সূত্র:** "react to every change in a table" মানে Lambda-সহ DynamoDB Streams। `IteratorAge` metric বাড়তে থাকলে function তাল মেলাতে পারছে না। `ParallelizationFactor` বাড়ান, console-এ যার নাম **Concurrent batches per shard**, বা function দ্রুত করুন।

## লেভেল 9: পুরোনো item নিজে থেকেই মুছুক

**লক্ষ্য:** মনে রাখা event ID-গুলো নিজে থেকে ও বিনা খরচে মুছে ফেলা।

### তত্ত্ব: Time to Live

প্রতিটি order-এর জন্য sales table-এ একটি `event#…` item যোগ হয়। Stream যতক্ষণ record আবার পাঠাতে পারে, ততক্ষণই এগুলো দরকার। তাই code প্রতিটিতে দুই দিন পরের একটি `expiresAt` দেয়। মোছার কাজ করে **Time to Live** (TTL)।

- মানটি অবশ্যই **Number** হতে হবে, যাতে Unix time থাকবে **সেকেন্ডে**। মিলিসেকেন্ড বা text তারিখ দিলে item প্রত্যাশিত সময়ে কখনো মুছবে না।
- TTL সাধারণত **কয়েক দিনের** মধ্যে মোছে, ঠিক সেই মুহূর্তে নয়। গুরুত্বপূর্ণ হলে পড়ার সময় মেয়াদ শেষ হওয়া item ছেঁকে বাদ দিন।
- TTL দিয়ে মুছলে write capacity লাগে না। তবে সেগুলো stream-এ দেখা যায়, যা archive করতে কাজে লাগে।

### ধাপ 9.1: আগে preview দেখুন, তারপর চালু করুন

1. **Explore items**-এ `dva-lab-sales`-এ এমন একটি item তৈরি করুন, যার মেয়াদ 2023 সালে শেষ হয়েছে:

```json
{ "id": { "S": "event#old" }, "expiresAt": { "N": "1700000000" } }
```

2. `dva-lab-sales` table খুলুন, তারপর **Settings** tab। **Time to Live (TTL)**-এর পাশে **Turn on** চাপুন।
3. `expiresAt` লিখে **Run preview** চাপুন।

![চালু করার আগেই preview দেখায়, আগামীকালের মধ্যে কী মুছে যেত।](images/dynamodb/ttl-preview.webp)

তালিকায় শুধু `event#old` আছে। এখানে কখনো খুব বেশি item দেখলে, বা একটিও না দেখলে, attribute-এর একক বা type ভুল।

4. **Turn on TTL** চাপুন। পরিবর্তনটি কার্যকর হতে এক ঘণ্টা পর্যন্ত লাগতে পারে।

### ধাপ 9.2: মেয়াদ শেষ হওয়া item বাদ দিয়ে পড়ুন

`event#old` সম্ভবত এখনো table-এ আছে। এই Scan সেটি বাদ দেয়:

```bash
aws dynamodb scan --table-name dva-lab-sales \
  --filter-expression "attribute_not_exists(expiresAt) OR expiresAt > :now" \
  --expression-attribute-values "{\":now\": {\"N\": \"$(date +%s)\"}}" \
  --query "Items[].id.S"
```

- [ ] Preview শুধু মেয়াদ শেষ হওয়া item দেখিয়েছে
- [ ] Scan-এর ফলে `event#old` নেই

## লেভেল 10: Capacity, backup ও alarm

**লক্ষ্য:** কাগজে-কলমে table-এর capacity হিসাব করা, ভুল থেকে সুরক্ষা দেওয়া, আর throttling হলে জানা।

### তত্ত্ব: Capacity হিসাব করা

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

### তত্ত্ব: কেন table throttle হয়

দুই mode-এই একটি partition প্রতি সেকেন্ডে সর্বোচ্চ **3,000 read unit ও 1,000 write unit** দেয়। কোনো key-র এর বেশি লাগলে সেটি **hot key**, আর table-এ অনেক capacity বাকি থাকলেও সেটি throttle হয়।

| লক্ষণ | সম্ভাব্য কারণ | কীসে কাজ হয় |
| --- | --- | --- |
| পুরো table-এ throttling | Provisioned capacity কম | Auto scaling, বা on-demand mode |
| শুধু একটি key-তে throttling | Hot key | বেশি বৈচিত্র্যের key, বা `SYD#1` থেকে `SYD#4`-এর মতো suffix |
| Write throttle হচ্ছে, কিন্তু table-এ capacity আছে | GSI-র capacity কম | Index-এর write capacity বাড়ানো |
| একই item বারবার পড়া হচ্ছে | Hot read | Cache, যেমন DynamoDB Accelerator (DAX) |

আমাদের index-এ একটি warehouse-এর সব খোলা order একই key-তে থাকে। এই আকারের shop-এ তাতে সমস্যা নেই। প্রতি সেকেন্ডে হাজার হাজার order হলে suffix যোগ করতেন।

### ধাপ 10.1: Backup চালু করুন

1. `dva-lab-orders` table খুলুন, তারপর **Backups** tab। **Point-in-time recovery (PITR)**-এর পাশে **Edit** চাপুন।
2. **Turn on point-in-time recovery**-তে টিক দিয়ে সেভ করুন।

![গত 35 দিনের যেকোনো সেকেন্ড, চাইলে আরও কম দিন।](images/dynamodb/pitr.webp)

**Point-in-time recovery** দিয়ে যেকোনো সেকেন্ডে ফেরা যায়, প্রায় পাঁচ মিনিট আগে পর্যন্ত। এটি সব সময় **নতুন table**-এ restore করে, তাই এরপর application-কে সেই table ব্যবহার করতে বলতে হয়।

### ধাপ 10.2: পিছিয়ে পড়া consumer-এর জন্য alarm যোগ করুন

1. **CloudWatch**-এ **Alarms** খুলে **Create alarm**, তারপর **Select metric** চাপুন।
2. `IteratorAge dva-lab-count-sales` খুঁজুন। **Lambda**, তারপর **By Function Name** খুলে metric-টিতে টিক দিন, আর **Select metric** চাপুন।
3. **Statistic** দিন **Maximum**, আর 5 minutes রাখুন। **Conditions**-এ **Greater** রেখে `60000` লিখুন। একক মিলিসেকেন্ড।

![লাল রেখাটি সীমা: consumer এক মিনিটের বেশি পিছিয়ে।](images/dynamodb/alarm.webp)

4. **Next** চাপুন। Notification সরিয়ে **Next** চাপুন, আর **Proceed without actions** দিয়ে নিশ্চিত করুন। আসল alarm-এর কাউকে জানানো উচিত।
5. নাম দিন `dva-lab-sales-behind`, **Next** চেপে তৈরি করুন।

### ধাপ 10.3: Throttling-এর জন্য alarm যোগ করুন

CloudWatch শুধু সেই metric দেখায়, যার data আগে থেকেই আছে। আপনার table কখনো throttle হয়নি, তাই তালিকায় `WriteThrottleEvents` পাবেন না। Command-এ এই সমস্যা নেই:

```bash
aws cloudwatch put-metric-alarm --alarm-name dva-lab-orders-throttled \
  --namespace AWS/DynamoDB --metric-name WriteThrottleEvents \
  --dimensions Name=TableName,Value=dva-lab-orders \
  --statistic Sum --period 60 --evaluation-periods 1 --threshold 1 \
  --comparison-operator GreaterThanOrEqualToThreshold --treat-missing-data notBreaching
```

দুটি alarm-ই শুরুতে **Insufficient data** দেখায়।

- [ ] চারটি হিসাবই ঠিক হয়েছে
- [ ] দুটি alarm-ই আছে

## লেভেল 11: Template থেকে আবার তৈরি করুন

**লক্ষ্য:** একটি file-এ table, function ও stream-এর বর্ণনা দেওয়া।

### তত্ত্ব: এক template-এ পুরো shop

Click-এর কাজ review করা যায় না, হুবহু আবার করাও যায় না। **AWS SAM** একটি template-এ system-এর বর্ণনা দেয়, আর **AWS CloudFormation** সেটি একটি **stack** হিসেবে তৈরি করে।

- `AWS::Serverless::SimpleTable` হলো একটি partition key-র table বানানোর সংক্ষিপ্ত উপায়। এতে sort key, index বা stream রাখা যায় না, তাই orders table পূর্ণ `AWS::DynamoDB::Table` ব্যবহার করে।
- `DynamoDBWritePolicy` একটি **SAM policy template**: একটি table-এর জন্য তৈরি permission।
- `DynamoDB` event stream-এর permission ও trigger যোগ করে।

> **Update-এ সাবধান:** template-এ table-এর key বদলালে CloudFormation একটি **নতুন, খালি table** তৈরি করে। আসল system-এ গুরুত্বপূর্ণ data-র table-এ `DeletionPolicy: Retain` ও `UpdateReplacePolicy: Retain` দিন।

### ধাপ 11.1: File-গুলো প্রস্তুত করুন

::: python
আপনার computer-এ দুটি zip file বানান। প্রতিটিতে `lambda_function.py` নামে একটি file থাকবে, zip-এর একেবারে ওপরে, কোনো folder-এর ভেতরে নয়:

| Zip file | যে ধাপের code |
| --- | --- |
| `place_order.zip` | ধাপ 6.2 |
| `count_sales.zip` | ধাপ 8.3 |
:::

::: node
আপনার computer-এ দুটি zip file বানান। প্রতিটিতে `index.mjs` নামে একটি file থাকবে, zip-এর একেবারে ওপরে, কোনো folder-এর ভেতরে নয়:

| Zip file | যে ধাপের code |
| --- | --- |
| `place_order.zip` | ধাপ 6.2 |
| `count_sales.zip` | ধাপ 8.3 |
:::

এটি `template.yaml` নামে সেভ করুন:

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

**S3**-তে একটি bucket তৈরি করুন। নামটি সারা পৃথিবীতে একটিই হতে হবে, তাই `dva-lab-shop-code-`-এর পরে এলোমেলো কিছু অক্ষর ও সংখ্যা দিন। তিনটি file-ই এতে upload করুন। নিচে `YOUR-BUCKET` মানে এই bucket-এর নাম।

### ধাপ 11.2: CloudFormation-এর জন্য role তৈরি করুন

নিজের role না থাকলে stack আপনার সব permission ব্যবহার করত। আগে একটি সীমিত role বানান।

1. IAM-এ একটি role তৈরি করুন। **AWS service** রাখুন, **CloudFormation** বেছে নিন, আর এর নিচের **CloudFormation** use case select করুন। নাম দিন `dva-lab-cfn-role`।
2. `build-the-shop` নামে এই inline policy যোগ করুন:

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

প্রায় প্রতিটি resource `dva-lab-shop-` দিয়ে শুরু হয়, কারণ CloudFormation নামের শুরুতে stack-এর নাম বসায়। Trigger-এর নিজের কোনো নাম নেই, তাই তার statement-এ function-এর ওপর একটি condition আছে।

### ধাপ 11.3: Stack তৈরি করুন

1. এই **quick create** link-টি খুলুন, দুই জায়গাতেই আপনার bucket-এর নাম বসিয়ে:

```text
https://ap-southeast-1.console.aws.amazon.com/cloudformation/home?region=ap-southeast-1#/stacks/create/review?templateURL=https://YOUR-BUCKET.s3.ap-southeast-1.amazonaws.com/template.yaml&stackName=dva-lab-shop&param_CodeBucket=YOUR-BUCKET
```

::: python
2. Bucket-এর নাম আগে থেকেই বসানো আছে। `lambda_function.lambda_handler` ও `python3.13` রাখুন।
:::

::: node
2. Bucket-এর নাম আগে থেকেই বসানো আছে। `index.handler` ও `nodejs24.x` বেছে নিন।
:::

3. **Permissions**-এ `dva-lab-cfn-role` select করুন।
4. শেষের তিনটি বাক্স পড়ে টিক দিন, আর **Create stack** চাপুন।
5. **Resources** tab খুলে সব complete না হওয়া পর্যন্ত refresh করুন। প্রায় এক মিনিট লাগে।

![একটি file থেকে নয়টি resource। দুটি role ও trigger যোগ করেছে SAM।](images/dynamodb/stack-resources.webp)

### ধাপ 11.4: চালিয়ে দেখুন

1. **Outputs** tab-এ নতুন products table-এর নাম খুঁজুন। **Explore items**-এ সেই table-এ ধাপ 1.2-এর mug যোগ করুন।
2. Lambda-তে `dva-lab-shop-PlaceOrder` দিয়ে শুরু হওয়া নতুন function-টি খুলে পরীক্ষা করুন:

```json
{ "customerId": "c-1", "productId": "p-1", "quantity": 2, "date": "2026-12-30", "requestId": "s-1" }
```

3. আধা মিনিট পরে নতুন sales table-এ 3,600 সেন্টের একটি order দেখা যাবে।

- [ ] Stack complete, আর একটি order গোনা হয়েছে

## কোনো সমস্যা হলে

| যা দেখছেন | সম্ভাব্য কারণ | যা করবেন |
| --- | --- | --- |
| `ResourceNotFoundException` | Table-এর নাম বা Region ভুল, বা table প্রস্তুত নয় | Region ও environment variable দেখুন, আর **Active** হওয়া পর্যন্ত অপেক্ষা করুন |
| `An item with the primary key you provided already exists` | Console আগে থেকে থাকা item রক্ষা করছে | সেই item খুলে সম্পাদনা করুন |
| Reserved keyword নিয়ে `ValidationException` | `name` বা `status`-এর মতো attribute | `#n`-এর মতো বিকল্প নাম দিন |
| `The provided key element does not match the schema` | Key-র একটি অংশ নেই বা type ভুল | সঠিক type-সহ পুরো key দিন |
| `AccessDeniedException` | Role-এ action বা index-এর ARN নেই | Message-এর সঙ্গে policy মেলান |
| Policy যোগ করার পরেও `AccessDeniedException` | চলমান environment এখনো টের পায়নি | Timeout-এর মতো একটি setting বদলে আবার পরীক্ষা করুন |
| Function-এ `KeyError` বা table-এর নাম নেই | একটি environment variable নেই | যে ধাপে function তৈরি করেছেন, তার সঙ্গে মেলান |
| `ConditionalCheckFailedException` | Item বদলেছে, আগে থেকেই আছে বা নেই | আবার পড়ুন, তারপর সিদ্ধান্ত নিন |
| `TransactionCanceledException` | একটি শর্ত ব্যর্থ, বা অন্য request item-টি বদলাচ্ছিল | `CancellationReasons` দেখুন |
| `ProvisionedThroughputExceededException` বা `ThrottlingException` | Table, index বা একটি key-তে বেশি traffic | অপেক্ষা করে আবার চেষ্টা করুন, তারপর hot key খুঁজুন |
| Trigger যোগ করার সময় `Invalid input` | Table-এর নাম লেখা হয়েছে, বাছা হয়নি | তালিকা থেকে বেছে নিন |
| Stream-এর function কখনো চলে না | Trigger নতুন, বন্ধ বা filter-এ আটকানো | এর state ও filter দেখুন |
| খোঁজার ফল অদ্ভুত | Console পুরোনো একটি filter মনে রেখেছে | **Reset** চাপুন |

## Clean up

শুধু এই ল্যাবে যা তৈরি হয়েছে, তা-ই মুছুন। নিশ্চিত করার আগে প্রতিটি বাক্সের নাম পড়ুন, কারণ মুছে ফেললে আর ফেরানো যায় না। কোনো লেভেল বাদ দিয়ে থাকলে এখানেও সেটির জিনিস বাদ দিন।

1. **Stack:** CloudFormation-এ `dva-lab-shop` খুলে **Delete stack** চাপুন। এটি চলে যাওয়া পর্যন্ত অপেক্ষা করুন। এর জন্য `dva-lab-cfn-role` লাগে, তাই সেই role আগে মুছবেন না।
2. **Bucket:** S3-তে আপনার `dva-lab-shop-code-` bucket খালি করে তারপর মুছুন।
3. **Trigger ও function:** Lambda-তে `dva-lab-count-sales` খুলে তার trigger মুছুন। তারপর `dva-lab-list-orders`, `dva-lab-ship-order`, `dva-lab-place-order`, `dva-lab-load-orders` ও `dva-lab-count-sales` মুছুন।
4. **Queue:** SQS-এ `dva-lab-sales-failed` মুছুন।
5. **Alarm:** CloudWatch-এ `dva-lab-orders-throttled` ও `dva-lab-sales-behind` মুছুন।
6. **Log:** CloudWatch-এ `/aws/lambda/dva-lab-` দিয়ে শুরু log group-গুলো মুছুন, যদি সেগুলো এই ল্যাবের হয়।
7. **Backup:** DynamoDB-তে `dva-lab-orders`, তারপর **Backups** খুলে point-in-time recovery **বন্ধ** করুন। চালু থাকা অবস্থায় table মুছলে DynamoDB 35 দিন একটি system backup রাখে। এতে খরচ নেই, তবে সেটি আপনার তালিকায় থেকে যায়।
8. **Table:** `dva-lab-products`, `dva-lab-orders` ও `dva-lab-sales` মুছুন। পাতাটি এগুলোর CloudWatch alarm-ও মুছতে চাইলে সমস্যা নেই। Backup তৈরি করবেন না।
9. **Role:** IAM-এ `dva-lab-shop-role`, `dva-lab-sales-role` ও `dva-lab-cfn-role` মুছুন।
10. **CloudShell:** `rm -rf ~/dva-dynamodb` চালান।

- [ ] কোনো `dva-lab` table, function, queue, alarm, role, stack বা bucket বাকি নেই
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
