# AWS console-এ Testing ল্যাব

**Domains:** Testing and Deployment, Development with AWS Services, Troubleshooting and Optimization

এটি testing ল্যাবের console সংস্করণ। আপনি একটি ছোট order service পরীক্ষা করবেন, আগে AWS ছাড়া, তারপর AWS-এর ভেতরে। নিজের code ইচ্ছা করে ভাঙবেন, আর দেখবেন কোন test তা ধরতে পারে। Lambda console-এর তৈরি একটি event একটি ভুল বের করে আনে, আর আরেকটি ভুল ধরা পড়ে শুধু AWS-এ চালানো test-এ। আপনার লাগবে শুধু একটি browser, আর গুরুত্বপূর্ণ পর্দাগুলোর আসল screenshot দেওয়া আছে। **প্রতিটি লেভেল শুরু হয় তত্ত্ব দিয়ে, তারপর সেটি হাতে-কলমে করবেন।** সব code **Python ও Node.js**-এ আছে।

```flow
**লেভেল 1 থেকে 2:** একটি নিয়ম, আর AWS ছাড়া একটি function পরীক্ষা
**লেভেল 3:** Lambda console থেকে বাস্তবের মতো একটি event, আর একটি চমক
**লেভেল 4:** AWS-এ একটি test, আর বাকি সবাই যা ধরতে পারেনি
**লেভেল 5:** একটি contract, আর backend ছাড়া একটি API
**লেভেল 6 থেকে 7:** নিজের code ছয়বার ভাঙুন, তারপর test-গুলো ক্রমে সাজান
```

লেভেলগুলোর নম্বর ও বিষয় [CLI সংস্করণের](testing.bn.html) মতোই। দুটিই করলে ভালো অনুশীলন হয়, তবে একটি পরিষ্কার করে অন্যটি শুরু করুন, কারণ দুটিতে একই নাম ব্যবহার করা হয়েছে। প্রতিটি লেভেলের শেষে একটি checklist আছে, তাই সেখানে সহজেই থামতে পারেন।

## Objectives

- [ ] নিয়মকে AWS call থেকে আলাদা করা, আর তার সীমায় পরীক্ষা করা
- [ ] DynamoDB-র জায়গায় stub বসানো, আর একটি error নকল করা
- [ ] Event template ব্যবহার করা, আর দলের সঙ্গে একটি test event ভাগ করা
- [ ] নিজের পেছনে পরিষ্কার করে এমন integration test লেখা
- [ ] Client developer-দের contract-এর সঙ্গে মেলে এমন mock integration দেওয়া
- [ ] আপনার test ভুল ধরতে পারে কি না, তা মেপে দেখা

## লেভেল 0: প্রস্তুতি

### যা যা লাগবে

- শেখার জন্য আলাদা একটি AWS account। যে account-এ আসল system চলে, সেটি কখনো নয়।
- এমন একটি IAM identity, যা Lambda, IAM role, DynamoDB, API Gateway, S3, CloudFormation ও log পরিচালনা করতে পারে। Root user ব্যবহার করবেন না।
- একটি web browser। Test চলে **AWS CloudShell**-এ। এটি console-এর ভেতরের একটি terminal, যেখানে Python ও Node.js আগে থেকেই আছে।

Lambda নতুন লাগছে? আগে [Lambda console ল্যাব](lambda-console.bn.html) করুন।

> যেকোনো code block-এর ওপরের ট্যাব থেকে **আপনার ভাষা বেছে নিন**: Python বা Node.js। শেষ পর্যন্ত সেটিই রাখুন।

> **খরচ:** CloudShell ও unit test বিনামূল্যে। লেভেল 3 থেকে 7-এর অল্প কয়েকটি request free tier-এ পড়ে, বা এক cent-এর সামান্য অংশ লাগে। বসে থাকলে এখানকার কিছুরই খরচ হয় না।

### ধাপ 0.1: Region বেছে নিন

1. AWS console-এ sign in করুন, ওপরে ডান দিকের Region menu খুলে **Asia Pacific (Singapore)**, `ap-southeast-1` বেছে নিন।

Screenshot-গুলো 2026 সালের ডিসেম্বরে নেওয়া। AWS প্রায়ই console বদলায়, তাই কোনো বোতাম অন্য জায়গায় থাকতে পারে। ছবি ও লেখায় `111122223333` মানে আপনার account number। **এর জায়গায় নিজেরটি বসান।**

### ধাপ 0.2: CloudShell প্রস্তুত করুন

1. পাতার ওপরে CloudShell icon চাপুন, আর prompt আসা পর্যন্ত অপেক্ষা করুন।
2. এই block-গুলো একটি একটি করে paste করে **Enter** চাপুন। একাধিক লাইন paste করার বিষয়ে CloudShell জিজ্ঞেস করলে **Paste** বেছে নিন।

::: python
```bash
mkdir -p ~/dva-testing-lab/tests ~/dva-testing-lab/contract
cd ~/dva-testing-lab
```

Test-এর tool install করুন:

```bash
python3 -m venv .venv
.venv/bin/pip install --quiet boto3 pytest
```
:::

::: node
```bash
mkdir -p ~/dva-testing-lab/tests ~/dva-testing-lab/contract
cd ~/dva-testing-lab
```

Test-এর tool install করুন:

```bash
npm init -y > /dev/null
npm install --silent --save-dev @aws-sdk/client-dynamodb @aws-sdk/client-lambda aws-sdk-client-mock
```
:::

3. এই block-টিও paste করুন। এটি এমন একটি command বানায়, যা সব unit test চালায়:

::: python
```bash
cat > tests/conftest.py <<'EOF'
import os

os.environ.setdefault("AWS_DEFAULT_REGION", os.environ.get("AWS_REGION", "ap-southeast-1"))
os.environ.setdefault("TABLE", "test-table")
EOF
cat > unit.sh <<'EOF'
#!/bin/bash
export PYTHONDONTWRITEBYTECODE=1
exec .venv/bin/python -m pytest -q tests --ignore tests/test_deployed.py
EOF
chmod +x unit.sh
```
:::

::: node
```bash
cat > unit.sh <<'EOF'
#!/bin/bash
export TABLE=test-table
exec node --test --test-reporter=spec tests/*.test.mjs
EOF
chmod +x unit.sh
```
:::

যে block `cat > name` দিয়ে শুরু হয়, সেটি `EOF` পর্যন্ত সবকিছু একটি file-এ লেখে। এই ল্যাবের সব file এভাবেই বানানো হয়।

> **প্রায় 20 মিনিট কিছু না লিখলে CloudShell ঘুমিয়ে পড়ে।** আপনার file থেকে যায়। ফিরে এসে আগে `cd ~/dva-testing-lab` চালান।

- [ ] Prompt-এ `dva-testing-lab` folder দেখা যাচ্ছে

## লেভেল 1: নিয়মটি পরীক্ষা করুন

**লক্ষ্য:** test পাস করেও যে মূল্যহীন হতে পারে, তা দেখা।

### তত্ত্ব: Unit test ও coverage

**Unit test** code-এর ছোট একটি অংশ পরীক্ষা করে, আশপাশের কিছু ছাড়াই। কয়েক millisecond-এ চলে, তাই শত শত রাখা যায়। সংখ্যার নিয়ম এর জন্য আদর্শ, যদি সেটি AWS call-এর মাঝখানে না থেকে আলাদা file-এ থাকে।

**Coverage** বলে test-এর সময় কোন লাইনগুলো চলেছে। কোনো ভুল ধরা পড়ত কি না, তা বলে না।

দোকানের নিয়ম: **AU$100 বা তার বেশি order-এ 10% ছাড়**। সব টাকার পরিমাণ cent-এ, কারণ পূর্ণসংখ্যায় rounding-এর চমক থাকে না।

### ধাপ 1.1: নিয়মটি আলাদা file-এ

::: python
নিয়মটি লিখুন:

```bash
cat > price.py <<'EOF'
DISCOUNT_FROM = 10_000


def total(items):
    """Add up the items, in cents. Orders of AU$100 or more get 10% off."""
    amount = sum(item["price"] * item["quantity"] for item in items)
    return amount * 90 // 100 if amount >= DISCOUNT_FROM else amount
EOF
```

দুটি test লিখুন:

```bash
cat > tests/test_price.py <<'EOF'
from price import total


def test_small_order_has_full_price():
    assert total([{"price": 2500, "quantity": 2}]) == 5000


def test_large_order_gets_discount():
    assert total([{"price": 5000, "quantity": 4}]) == 18000
EOF
```

Test চালান:

```bash
./unit.sh
```
:::

::: node
নিয়মটি লিখুন:

```bash
cat > price.mjs <<'EOF'
const DISCOUNT_FROM = 10_000;

/** Add up the items, in cents. Orders of AU$100 or more get 10% off. */
export const total = (items) => {
  const amount = items.reduce((sum, { price, quantity }) => sum + price * quantity, 0);
  return amount >= DISCOUNT_FROM ? Math.floor((amount * 90) / 100) : amount;
};
EOF
```

দুটি test লিখুন:

```bash
cat > tests/price.test.mjs <<'EOF'
import assert from "node:assert/strict";
import { test } from "node:test";
import { total } from "../price.mjs";

test("a small order has the full price", () => {
  assert.equal(total([{ price: 2500, quantity: 2 }]), 5000);
});

test("a large order gets a discount", () => {
  assert.equal(total([{ price: 5000, quantity: 4 }]), 18000);
});
EOF
```

Test চালান:

```bash
./unit.sh
```
:::

দুটি test-ই পাস করে, আর প্রতিটি লাইন চালায়। Coverage বলত 100%।

### ধাপ 1.2: নিয়মটি ভাঙুন

`>=` বদলে `>` করুন। ঠিক AU$100-এর order এখন পুরো দাম দেয়:

::: python
```bash
perl -pi -e 's/>= DISCOUNT_FROM/> DISCOUNT_FROM/' price.py
```

Test চালান:

```bash
./unit.sh
```
:::

::: node
```bash
perl -pi -e 's/>= DISCOUNT_FROM/> DISCOUNT_FROM/' price.mjs
```

Test চালান:

```bash
./unit.sh
```
:::

**এখনো সবুজ।** Code ভুল, অথচ কোনো test টের পায়নি। Test-গুলো AU$50 ও AU$200 চেষ্টা করে, কিন্তু সীমার কাছাকাছি কিছু নয়।

### ধাপ 1.3: সীমাটি পরীক্ষা করুন

সীমার দুই পাশে একটি করে, মোট দুটি test যোগ করুন:

::: python
```bash
cat >> tests/test_price.py <<'EOF'


def test_discount_starts_at_exactly_100_dollars():
    assert total([{"price": 10_000, "quantity": 1}]) == 9000


def test_one_cent_less_has_full_price():
    assert total([{"price": 9999, "quantity": 1}]) == 9999
EOF
```

Test চালান:

```bash
./unit.sh
```
:::

::: node
```bash
cat >> tests/price.test.mjs <<'EOF'

test("the discount starts at exactly 100 dollars", () => {
  assert.equal(total([{ price: 10_000, quantity: 1 }]), 9000);
});

test("one cent less has the full price", () => {
  assert.equal(total([{ price: 9999, quantity: 1 }]), 9999);
});
EOF
```

Test চালান:

```bash
./unit.sh
```
:::

এবার ব্যর্থ হয়, আর 9000-এর জায়গায় 10000 দেখায়। নিয়মটি ঠিক করুন:

::: python
```bash
perl -pi -e 's/> DISCOUNT_FROM/>= DISCOUNT_FROM/' price.py
```

Test আবার চালান:

```bash
./unit.sh
```
:::

::: node
```bash
perl -pi -e 's/> DISCOUNT_FROM/>= DISCOUNT_FROM/' price.mjs
```

Test আবার চালান:

```bash
./unit.sh
```
:::

এখন সব পাস করে, আর আপনি জানেন নতুন test-টির মূল্য আছে, কারণ **আপনি এটিকে ব্যর্থ হতে দেখেছেন**।

- [ ] একটি ভুল নিয়ম দুটি test পার হয়েছে, আর তৃতীয়টি ধরেছে

> **পরীক্ষার সূত্র:** বেশি coverage মানেই ভালো test নয়। ঠিক সীমার মানটি, আর তার এক ধাপ পাশের মানটি পরীক্ষা করুন।

## লেভেল 2: AWS ছাড়া একটি function

**লক্ষ্য:** কয়েক millisecond-এ পুরো handler পরীক্ষা করা, এমন একটি error-সহ, যা AWS-এর কাছে চেয়ে পাওয়া যায় না।

### তত্ত্ব: Stub ও mock

**Stub** বা **mock** আসল service-এর জায়গা নেয়। আপনার code আগের মতোই DynamoDB ডাকে, কিন্তু request computer ছেড়ে যায় না, আর উত্তর কী হবে তা ঠিক করে আপনার test।

- Test দ্রুত চলে, খরচ নেই, credentials লাগে না।
- বিরল error নকল করা যায়, যেমন একটি ব্যস্ত table।
- অনুপস্থিত অনুমতি বা ভুল table-এর নাম এগুলো **ধরতে পারে না**। বদলি সবসময় রাজি থাকে।

### ধাপ 2.1: Function লিখুন

এটি একটি API request-এর body পড়ে, যাচাই করে, দাম হিসাব করে, আর order-টি রাখে।

::: python
আগে একটি ছোট file, যা body পড়ে:

```bash
cat > body.py <<'EOF'
import json


def read(event):
    return json.loads(event["body"])
EOF
```

তারপর function-টি:

```bash
cat > orders.py <<'EOF'
import json
import os
import uuid

import boto3
from botocore.exceptions import ClientError

import body
from price import total

BUSY = ("ProvisionedThroughputExceededException", "ThrottlingException")
dynamodb = boto3.client("dynamodb")


def whole(value, limit):
    return type(value) is int and 0 < value <= limit


def valid(items):
    return isinstance(items, list) and 0 < len(items) <= 50 and all(
        isinstance(item, dict) and whole(item.get("price"), 1_000_000) and whole(item.get("quantity"), 99)
        for item in items
    )


def reply(status, content):
    headers = {"Content-Type": "application/json"}
    return {"statusCode": status, "headers": headers, "body": json.dumps(content)}


def handler(event, context):
    try:
        items = body.read(event)["items"]
    except (KeyError, TypeError, ValueError):
        items = None
    if not valid(items):
        return reply(400, {"error": "InvalidItems"})
    order = {"orderId": str(uuid.uuid4()), "total": total(items), "currency": "AUD"}
    try:
        dynamodb.put_item(
            TableName=os.environ["TABLE"],
            Item={"id": {"S": order["orderId"]}, "total": {"N": str(order["total"])}},
        )
    except ClientError as error:
        if error.response["Error"]["Code"] in BUSY:
            return reply(503, {"error": "TryAgain"})
        raise
    return reply(201, order)
EOF
```
:::

::: node
আগে একটি ছোট file, যা body পড়ে:

```bash
cat > body.mjs <<'EOF'
export const read = ({ body }) => JSON.parse(body);
EOF
```

তারপর function-টি:

```bash
cat > orders.mjs <<'EOF'
import { randomUUID } from "node:crypto";
import { DynamoDBClient, PutItemCommand } from "@aws-sdk/client-dynamodb";
import { read } from "./body.mjs";
import { total } from "./price.mjs";

const BUSY = ["ProvisionedThroughputExceededException", "ThrottlingException"];
const dynamodb = new DynamoDBClient({});

const whole = (value, limit) => Number.isInteger(value) && value > 0 && value <= limit;
const valid = (items) =>
  Array.isArray(items) && items.length > 0 && items.length <= 50 &&
  items.every((item) => whole(item?.price, 1_000_000) && whole(item?.quantity, 99));

const reply = (statusCode, content) => ({
  statusCode,
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(content),
});

const itemsOf = (event) => {
  try {
    return read(event).items;
  } catch {
    return null;
  }
};

export const handler = async (event) => {
  const items = itemsOf(event);
  if (!valid(items)) return reply(400, { error: "InvalidItems" });
  const order = { orderId: randomUUID(), total: total(items), currency: "AUD" };
  try {
    await dynamodb.send(new PutItemCommand({
      TableName: process.env.TABLE,
      Item: { id: { S: order.orderId }, total: { N: String(order.total) } },
    }));
  } catch (error) {
    if (BUSY.includes(error.name)) return reply(503, { error: "TryAgain" });
    throw error;
  }
  return reply(201, order);
};
EOF
```
:::

### ধাপ 2.2: বদলি দিয়ে পরীক্ষা করুন

::: python
`Stubber` botocore-এর অংশ। আপনার call-এ প্রত্যাশিত parameter আছে কি না, সেটিও এটি যাচাই করে।

তিনটি test লিখুন:

```bash
cat > tests/test_orders.py <<'EOF'
import json

import pytest
from botocore.stub import ANY, Stubber

import orders

EVENT = {"body": json.dumps({"items": [{"price": 10_000, "quantity": 1}]})}


@pytest.fixture
def table():
    with Stubber(orders.dynamodb) as stub:
        yield stub
        stub.assert_no_pending_responses()


def test_order_is_stored(table):
    expected = {"TableName": "test-table", "Item": {"id": {"S": ANY}, "total": {"N": "9000"}}}
    table.add_response("put_item", {}, expected)
    result = orders.handler(EVENT, None)
    assert result["statusCode"] == 201
    assert json.loads(result["body"])["total"] == 9000


@pytest.mark.parametrize("body", [None, "", "no json", "[]", '{"items": []}', '{"items": [{"price": -1}]}'])
def test_bad_requests_are_refused(table, body):
    assert orders.handler({"body": body}, None)["statusCode"] == 400


def test_busy_table_means_try_again(table):
    table.add_client_error("put_item", "ProvisionedThroughputExceededException")
    assert orders.handler(EVENT, None)["statusCode"] == 503
EOF
```

Test চালান:

```bash
./unit.sh
```
:::

::: node
`aws-sdk-client-mock` DynamoDB client-এর জায়গা নেয়, আর প্রতিটি call মনে রাখে।

তিনটি test লিখুন:

```bash
cat > tests/orders.test.mjs <<'EOF'
import assert from "node:assert/strict";
import { beforeEach, test } from "node:test";
import { DynamoDBClient, PutItemCommand } from "@aws-sdk/client-dynamodb";
import { mockClient } from "aws-sdk-client-mock";
import { handler } from "../orders.mjs";

const table = mockClient(DynamoDBClient);
const event = { body: JSON.stringify({ items: [{ price: 10_000, quantity: 1 }] }) };
beforeEach(() => table.reset());

test("an order is stored", async () => {
  table.on(PutItemCommand).resolves({});
  const { statusCode, body } = await handler(event);
  assert.equal(statusCode, 201);
  assert.equal(JSON.parse(body).total, 9000);
  const { TableName, Item } = table.commandCalls(PutItemCommand)[0].args[0].input;
  assert.equal(TableName, "test-table");
  assert.deepEqual(Item.total, { N: "9000" });
});

test("bad requests are refused", async () => {
  for (const body of [null, "", "no json", "[]", '{"items": []}', '{"items": [{"price": -1}]}']) {
    assert.equal((await handler({ body })).statusCode, 400, `body: ${body}`);
  }
  assert.equal(table.calls().length, 0);
});

test("a busy table means: try again", async () => {
  const error = Object.assign(new Error("busy"), { name: "ProvisionedThroughputExceededException" });
  table.on(PutItemCommand).rejects(error);
  assert.equal((await handler(event)).statusCode, 503);
});
EOF
```

Test চালান:

```bash
./unit.sh
```
:::

ব্যস্ত table-এর test-টিই বদলি ব্যবহারের কারণ। DynamoDB-কে সকাল 10টায় ব্যস্ত থাকতে বলা যায় না, কিন্তু stub আপনি যখন চান তখনই ব্যস্ত।

- [ ] সফলতা, ভুল input ও ব্যস্ত table, তিনটির জন্যই test আছে

> **পরীক্ষার সূত্র:** "AWS না ডেকে error handling পরীক্ষা করা" মানে SDK client-এর একটি mock বা stub।

## লেভেল 3: বাস্তবের মতো একটি event

**লক্ষ্য:** event বানিয়ে লেখা বন্ধ করা।

### তত্ত্ব: Lambda console-এর test event

লেভেল 2-এর event আপনি নিজে লিখেছেন, তাই সেগুলো দেখতে তেমনই, যেমন আপনি *ভাবেন* event দেখতে হয়। Lambda console-এ অনেক service-এর আসল গঠনসহ **template** আছে। নিজের computer-এ `sam local generate-event` একই কাজ করে।

Save করা test event হয় **private**, নয় **shareable**। Private event শুধু আপনি দেখতে পান। Shareable event account-এর যে কেউ ব্যবহার করতে পারে, যদি তার অনুমতি থাকে। Lambda সেটি Amazon EventBridge-এ একটি schema হিসেবে রাখে।

### ধাপ 3.1: Function তৈরি করুন

1. **IAM**-এ **AWS service**, **Lambda**-র জন্য একটি role তৈরি করুন। `AWSLambdaBasicExecutionRole` যোগ করুন, আর নাম দিন `dva-lab-orders-role`।

::: python
2. **Lambda**-তে `dva-lab-orders` function তৈরি করুন, runtime **Python 3.13** আর architecture **arm64**। **Custom execution role** চালু করে `dva-lab-orders-role` বেছে নিন।
:::

::: node
2. **Lambda**-তে `dva-lab-orders` function তৈরি করুন, runtime **Node.js 24.x** আর architecture **arm64**। **Custom execution role** চালু করে `dva-lab-orders-role` বেছে নিন।
:::

3. **Code** tab-এ নিচে **Runtime settings**-এ গিয়ে **Edit** চাপুন, আর handler বদলে `orders.handler` করুন।
4. **Configuration**, **General configuration**-এ memory 256 MB আর timeout 30 সেকেন্ড করুন। **Environment variables**-এ `TABLE` যোগ করুন, মান `dva-lab-test-orders`।

### ধাপ 3.2: আপনার code deploy করুন

CloudShell-এ একটি script বানান, যা function-টি pack করে Lambda-য় পাঠায়। `tests` folder package-এর অংশ নয়:

::: python
```bash
cat > deploy.sh <<'EOF'
#!/bin/bash
set -e
rm -rf dist
mkdir dist
zip -q dist/orders.zip orders.py body.py price.py
aws lambda update-function-code --function-name dva-lab-orders \
  --zip-file fileb://dist/orders.zip --query LastUpdateStatus
aws lambda wait function-updated-v2 --function-name dva-lab-orders
EOF
chmod +x deploy.sh
```

এটি চালান:

```bash
./deploy.sh
```
:::

::: node
```bash
cat > deploy.sh <<'EOF'
#!/bin/bash
set -e
rm -rf dist
mkdir dist
zip -q dist/orders.zip orders.mjs body.mjs price.mjs
aws lambda update-function-code --function-name dva-lab-orders \
  --zip-file fileb://dist/orders.zip --query LastUpdateStatus
aws lambda wait function-updated-v2 --function-name dva-lab-orders
EOF
chmod +x deploy.sh
```

এটি চালান:

```bash
./deploy.sh
```
:::

### ধাপ 3.3: একটি template ব্যবহার করুন

1. Function-এ **Test** tab খুলুন। Event-এর নাম দিন `api-order`।
2. **Shareable** বেছে নিন।
3. **Template**-এ **API Gateway AWS Proxy** বেছে নিন।

![API Gateway request-এর আসল গঠনসহ একটি shareable event।](images/testing/event-template.webp)

4. Event-টি দেখুন। `isBase64Encoded` হলো `true`, আর `body` পড়ার মতো লেখা নয়। `body`-র মান বদলে এটি বসান:

```text
eyJpdGVtcyI6IFt7InByaWNlIjogMjUwMCwgInF1YW50aXR5IjogMn1dfQ==
```

এটি **Base64**, আর এর মানে `{"items": [{"price": 2500, "quantity": 2}]}`।

5. **Save**, তারপর **Test** চাপুন। Function একটি সঠিক order-কেও status code `400` আর `InvalidItems` দিয়ে ফিরিয়ে দেয়।

API Gateway এভাবে body পাঠাতে পারে, যেমন binary media type চালু থাকলে। নিজের বানানো event আপনাকে তা কখনো বলত না।

### ধাপ 3.4: আগে test, তারপর সংশোধন

Event-টি একটি file-এ রাখুন, আর এমন একটি test লিখুন, যা একই কারণে ব্যর্থ হয়:

::: python
Event:

```bash
cat > event.json <<'EOF'
{
  "isBase64Encoded": true,
  "body": "eyJpdGVtcyI6IFt7InByaWNlIjogMjUwMCwgInF1YW50aXR5IjogMn1dfQ=="
}
EOF
```

Test:

```bash
cat > tests/test_event.py <<'EOF'
import json
from pathlib import Path

from botocore.stub import Stubber

import orders


def test_generated_event_is_understood():
    with Stubber(orders.dynamodb) as table:
        table.add_response("put_item", {})
        result = orders.handler(json.loads(Path("event.json").read_text()), None)
    assert result["statusCode"] == 201, result
    assert json.loads(result["body"])["total"] == 5000
EOF
```

Test চালান:

```bash
./unit.sh
```
:::

::: node
Event:

```bash
cat > event.json <<'EOF'
{
  "isBase64Encoded": true,
  "body": "eyJpdGVtcyI6IFt7InByaWNlIjogMjUwMCwgInF1YW50aXR5IjogMn1dfQ=="
}
EOF
```

Test:

```bash
cat > tests/event.test.mjs <<'EOF'
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { test } from "node:test";
import { DynamoDBClient } from "@aws-sdk/client-dynamodb";
import { mockClient } from "aws-sdk-client-mock";
import { handler } from "../orders.mjs";

test("a generated event is understood", async () => {
  mockClient(DynamoDBClient);
  const { statusCode, body } = await handler(JSON.parse(await readFile("event.json", "utf8")));
  assert.equal(statusCode, 201, body);
  assert.equal(JSON.parse(body).total, 5000);
});
EOF
```

Test চালান:

```bash
./unit.sh
```
:::

একটি test ব্যর্থ হয়। এবার function ঠিক করে deploy করুন:

::: python
```bash
cat > body.py <<'EOF'
import base64
import json


def read(event):
    body = event["body"]
    return json.loads(base64.b64decode(body) if event.get("isBase64Encoded") else body)
EOF
```

Test চালান, আর পাস করলে deploy করুন:

```bash
./unit.sh && ./deploy.sh
```
:::

::: node
```bash
cat > body.mjs <<'EOF'
export const read = ({ body, isBase64Encoded }) =>
  JSON.parse(isBase64Encoded ? Buffer.from(body, "base64").toString() : body);
EOF
```

Test চালান, আর পাস করলে deploy করুন:

```bash
./unit.sh && ./deploy.sh
```
:::

Lambda console-এ ফিরে আবার **Test** চাপুন। 400 আর নেই। কিন্তু এবার function **crash** করে, যদিও সব unit test পাস করে। কারণটি লেভেল 4-এ।

- [ ] একটি template এমন ভুল ধরেছে, যা আপনার নিজের সব event-এ ধরা পড়েনি
- [ ] Shareable test event কে ব্যবহার করতে পারে, তা বলতে পারেন

> **পরীক্ষার সূত্র:** "দলের সবাই console-এ একই test event ব্যবহার করতে চায়" মানে একটি **shareable** test event। অন্য developer-দের EventBridge থেকে সেটি পড়ার অনুমতিও লাগে।

## লেভেল 4: AWS-এ একটি test

**লক্ষ্য:** এমন ভুল খুঁজে পাওয়া, যা computer-এর কোনো test খুঁজে পায় না।

### তত্ত্ব: Integration test

**Integration test** deploy করা function ডাকে, আর আসল ফলাফল দেখে। এটি ধীর, কিন্তু বদলি যা পারে না তা যাচাই করে: **permission, configuration ও service-গুলোর সংযোগ**।

ভালো অভ্যাস:

- নিজের data নিজে বানায়, আর শেষে মুছে দেয়, কোনো যাচাই ব্যর্থ হলেও।
- একটি test environment-এ চলে, কখনো আসল গ্রাহকের data-র ওপর নয়।
- কিছুতে সময় লাগলে, যেমন queue-এর একটি message, সময়সীমা পর্যন্ত **বারবার জিজ্ঞেস করে**। নির্দিষ্ট সময়ের অপেক্ষা কোনো দিন কম পড়ে, আর বাকি সব দিন অকারণে বেশি হয়।

### ধাপ 4.1: Table তৈরি করুন

**DynamoDB**-তে **Create table** চাপুন। নাম দিন `dva-lab-test-orders`, আর partition key `id`, ধরন **String**। Default setting রেখে তৈরি করুন।

### ধাপ 4.2: Integration test লিখুন

::: python
Test-টি লিখুন:

```bash
cat > tests/test_deployed.py <<'EOF'
import json

import boto3


def test_order_reaches_the_table():
    event = {"body": json.dumps({"items": [{"price": 10_000, "quantity": 1}]})}
    reply = boto3.client("lambda").invoke(FunctionName="dva-lab-orders", Payload=json.dumps(event))
    result = json.load(reply["Payload"])
    assert "FunctionError" not in reply, result
    order = json.loads(result["body"])
    table = boto3.resource("dynamodb").Table("dva-lab-test-orders")
    key = {"id": order["orderId"]}
    try:
        assert table.get_item(Key=key, ConsistentRead=True)["Item"]["total"] == 9000
    finally:
        table.delete_item(Key=key)
EOF
```

এটি চালানোর একটি script লিখুন:

```bash
cat > integration.sh <<'EOF'
#!/bin/bash
export PYTHONDONTWRITEBYTECODE=1
exec .venv/bin/python -m pytest -q tests/test_deployed.py
EOF
chmod +x integration.sh
```

Script-টি চালান:

```bash
./integration.sh
```
:::

::: node
Test-টি লিখুন:

```bash
cat > tests/deployed.mjs <<'EOF'
import assert from "node:assert/strict";
import { test } from "node:test";
import { DeleteItemCommand, DynamoDBClient, GetItemCommand } from "@aws-sdk/client-dynamodb";
import { InvokeCommand, LambdaClient } from "@aws-sdk/client-lambda";

test("an order reaches the table", async () => {
  const event = { body: JSON.stringify({ items: [{ price: 10_000, quantity: 1 }] }) };
  const request = { FunctionName: "dva-lab-orders", Payload: JSON.stringify(event) };
  const reply = await new LambdaClient({}).send(new InvokeCommand(request));
  const text = Buffer.from(reply.Payload).toString();
  assert.equal(reply.FunctionError, undefined, text);
  const { orderId } = JSON.parse(JSON.parse(text).body);
  const dynamodb = new DynamoDBClient({});
  const target = { TableName: "dva-lab-test-orders", Key: { id: { S: orderId } } };
  try {
    const { Item } = await dynamodb.send(new GetItemCommand({ ...target, ConsistentRead: true }));
    assert.equal(Item.total.N, "9000");
  } finally {
    await dynamodb.send(new DeleteItemCommand(target));
  }
});
EOF
```

এটি চালানোর একটি script লিখুন:

```bash
cat > integration.sh <<'EOF'
#!/bin/bash
exec node --test --test-reporter=spec tests/deployed.mjs
EOF
chmod +x integration.sh
```

Script-টি চালান:

```bash
./integration.sh
```
:::

এটি ব্যর্থ হয়, আর message-এ থাকে `AccessDeniedException` ও `dynamodb:PutItem`। Function-এর role table-এ লিখতে পারে না। Stub IAM চেনে না। `sam local invoke`-ও এটি ধরতে পারত না, কারণ সে **আপনার** credentials ব্যবহার করে।

### ধাপ 4.3: অনুমতি যোগ করুন

1. IAM-এ `dva-lab-orders-role` খুলুন। `orders` নামে এই inline policy যোগ করুন:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "dynamodb:PutItem",
      "Resource": "arn:aws:dynamodb:ap-southeast-1:111122223333:table/dva-lab-test-orders"
    }
  ]
}
```

2. আবার test চালান। **নতুন অনুমতি DynamoDB-তে পৌঁছাতে কয়েক মিনিট লাগতে পারে**, তাই পাস না করা পর্যন্ত বারবার চালান:

```bash
./integration.sh
```

3. DynamoDB-তে table খুলে **Explore table items** চাপুন। সেটি খালি, কারণ test নিজের order মুছে দিয়েছে।
4. Lambda console-এ `api-order` event আরেকবার চালান। এটি `201` ফেরত দেয়। এবার একটি order table-এ থেকে যায়, কারণ হাতে চালানো test-এর পেছনে কেউ পরিষ্কার করে না।

- [ ] না থাকা অনুমতিটি ধরেছে শুধু AWS-এ চালানো test
- [ ] Integration test-এর পেছনে কে পরিষ্কার করে, তা বলতে পারেন

> **পরীক্ষার সূত্র:** Unit test logic যাচাই করে। Integration test যাচাই করে permission, configuration ও service-গুলোর সংযোগ।

## লেভেল 5: একটি contract, আর backend ছাড়া API

**লক্ষ্য:** client developer-দের আজই কাজ শুরু করতে দেওয়া।

### তত্ত্ব: Contract ও mock integration

**Contract** হলো উত্তরের গঠন নিয়ে একটি প্রতিশ্রুতি: কোন কোন field, কী নাম আর কী type। দুই পক্ষ একই contract দিয়ে পরীক্ষা করলে একসঙ্গে কাজ করতে পারে।

API Gateway-র **mock integration** একটি নির্দিষ্ট উত্তর ফেরত দেয়। কোনো function চলে না। এটি আছে শুধু **REST API** ও WebSocket API-তে, HTTP API-তে নেই।

### ধাপ 5.1: প্রতিশ্রুতিটি পরীক্ষা করুন

::: python
Contract-টি লিখুন:

```bash
cat > contract/order.json <<'EOF'
{ "orderId": "3f0c2a52-6c0b-4a53-9a5e-0d9d5a3f7b11", "total": 9000, "currency": "AUD" }
EOF
```

উত্তরকে এর সঙ্গে মেলায়, এমন একটি test লিখুন:

```bash
cat > tests/test_contract.py <<'EOF'
import json
from pathlib import Path

from botocore.stub import Stubber

import orders


def test_answer_matches_the_contract():
    contract = json.loads(Path("contract/order.json").read_text())
    event = {"body": json.dumps({"items": [{"price": 10_000, "quantity": 1}]})}
    with Stubber(orders.dynamodb) as table:
        table.add_response("put_item", {})
        answer = json.loads(orders.handler(event, None)["body"])
    assert {name: type(value) for name, value in answer.items()} == {
        name: type(value) for name, value in contract.items()
    }
    assert answer["currency"] == contract["currency"]
EOF
```

Test চালান:

```bash
./unit.sh
```
:::

::: node
Contract-টি লিখুন:

```bash
cat > contract/order.json <<'EOF'
{ "orderId": "3f0c2a52-6c0b-4a53-9a5e-0d9d5a3f7b11", "total": 9000, "currency": "AUD" }
EOF
```

উত্তরকে এর সঙ্গে মেলায়, এমন একটি test লিখুন:

```bash
cat > tests/contract.test.mjs <<'EOF'
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { test } from "node:test";
import { DynamoDBClient } from "@aws-sdk/client-dynamodb";
import { mockClient } from "aws-sdk-client-mock";
import { handler } from "../orders.mjs";

const types = (value) => Object.fromEntries(Object.entries(value).map(([name, v]) => [name, typeof v]));

test("the answer matches the contract", async () => {
  mockClient(DynamoDBClient);
  const contract = JSON.parse(await readFile("contract/order.json", "utf8"));
  const event = { body: JSON.stringify({ items: [{ price: 10_000, quantity: 1 }] }) };
  const answer = JSON.parse((await handler(event)).body);
  assert.deepEqual(types(answer), types(contract));
  assert.equal(answer.currency, contract.currency);
});
EOF
```

Test চালান:

```bash
./unit.sh
```
:::

কেউ `total`-এর নাম বদলালে কোনো client-এর আগে এই test ব্যর্থ হয়।

### ধাপ 5.2: API বানান

1. **API Gateway**-তে **Create API**, তারপর **REST API**-র **Build** চাপুন (private-টি নয়)। নাম দিন `dva-lab-testing`, আর তৈরি করুন।
2. **Create resource** চাপুন, resource name দিন `orders`, আর তৈরি করুন।
3. `/orders` বেছে নিয়ে **Create method** চাপুন। Method type **POST** আর integration type **Mock** বেছে নিয়ে তৈরি করুন।

![Mock বাছলে API Gateway নিজেই উত্তর দেয়।](images/testing/mock-type.webp)

4. **Integration response** tab খুলে **Edit** চাপুন। **Mapping templates** খুলুন। Content type হলো `application/json`। **Template body** হিসেবে contract-টি বসিয়ে save করুন:

```json
{
  "orderId": "3f0c2a52-6c0b-4a53-9a5e-0d9d5a3f7b11",
  "total": 9000,
  "currency": "AUD"
}
```

![Template-টিই সেই উত্তর, যা প্রতিটি client পায়।](images/testing/mock-response.webp)

5. **Test** tab খুলে **Test** বোতাম চাপুন:

![Contract ফেরত আসে, আর তার পেছনে কোনো function নেই।](images/testing/mock-test.webp)

Mock উত্তর দেয় status 200 দিয়ে, আর আপনার function 201 দিয়ে। দুটি সমান করতে **method response**, **integration response** আর **integration request**-এর template-এ status 201 যোগ করুন। [CLI সংস্করণ](testing.bn.html) সেভাবেই করে।

### ধাপ 5.3: একটি address দিন

1. **Deploy API**, তারপর **New stage** বেছে নিন। Stage name দিন `mock`, আর deploy করুন।
2. **Stages** পাতায় **Invoke URL** দেখা যায়। CloudShell-এ চেষ্টা করুন। `YOUR-INVOKE-URL` বদলান:

```bash
curl -s -X POST -H "Content-Type: application/json" -d '{}' "YOUR-INVOKE-URL/orders"
```

Client দল এই address দিয়ে কাজ করতে পারে। পরে path না বদলেই integration-এর জায়গায় আপনার function বসাবেন।

> মুছে না ফেলা পর্যন্ত এই API সবার জন্য খোলা। এটি শুধু উদাহরণটিই ফেরত দেয়, তাই কিছু ফাঁস হওয়ার নেই।

- [ ] একই উদাহরণ test ও mock, দুটিতেই ব্যবহার হচ্ছে

> **পরীক্ষার সূত্র:** "Backend তৈরি হওয়ার আগেই front-end দলের API দরকার" মানে একটি **mock integration**।

## লেভেল 6: নিজের code ছয়বার ভাঙুন

**লক্ষ্য:** আপনার test-গুলো মাপা।

### তত্ত্ব: Mutation testing

লেভেল 1-এ একটি test পরীক্ষা করতে আপনি হাতে code ভেঙেছেন। **Mutation testing** এটি নিজে থেকে করে: একবারে একটি ছোট ভুল করে, আর সব test চালায়। যে ভুল কেউ টের পায় না, সেটি একটি ফাঁক দেখিয়ে দেয়।

AI tool-এর লেখা test যাচাই করারও এটিই সৎ উপায়। সেগুলো প্রায়ই code যা করে তা-ই আবার বলে, ভুলসহ।

### ধাপ 6.1: ছয়টি ভুল করুন

এই script একটি ভুল করে, unit test চালায়, আর file-টি আগের মতো করে দেয়। তারপর পরেরটিতে যায়:

::: python
```bash
cat > break.sh <<'EOF'
#!/bin/bash
try() {
  cat "$1" > original.tmp
  perl -pi -e "$2" "$1"
  if cmp -s "$1" original.tmp; then result="NOTHING CHANGED"
  elif ./unit.sh > /dev/null 2>&1; then result="NOT NOTICED"
  else result="noticed"; fi
  cat original.tmp > "$1"
  rm original.tmp
  echo "$result: $3"
}
try price.py 's/>= DISCOUNT_FROM/> DISCOUNT_FROM/' "the discount starts one cent too late"
try price.py 's/\* 90/* 80/' "20% off instead of 10%"
try body.py 's/if event.get\("isBase64Encoded"\) else body/if False else body/' "Base64 is ignored"
try orders.py 's/reply\(503/reply(500/' "a busy table looks like a crash"
try orders.py 's/"currency"/"money"/' "a field has a new name"
try orders.py 's/, 99\)/, 999)/' "a customer can order 999 pieces"
EOF
chmod +x break.sh
```

এটি চালান:

```bash
./break.sh
```
:::

::: node
```bash
cat > break.sh <<'EOF'
#!/bin/bash
try() {
  cat "$1" > original.tmp
  perl -pi -e "$2" "$1"
  if cmp -s "$1" original.tmp; then result="NOTHING CHANGED"
  elif ./unit.sh > /dev/null 2>&1; then result="NOT NOTICED"
  else result="noticed"; fi
  cat original.tmp > "$1"
  rm original.tmp
  echo "$result: $3"
}
try price.mjs 's/>= DISCOUNT_FROM/> DISCOUNT_FROM/' "the discount starts one cent too late"
try price.mjs 's/\* 90/* 80/' "20% off instead of 10%"
try body.mjs 's/isBase64Encoded \?/false ?/' "Base64 is ignored"
try orders.mjs 's/reply\(503/reply(500/' "a busy table looks like a crash"
try orders.mjs 's/currency:/money:/' "a field has a new name"
try orders.mjs 's/, 99\)/, 999)/' "a customer can order 999 pieces"
EOF
chmod +x break.sh
```

এটি চালান:

```bash
./break.sh
```
:::

```text
noticed: the discount starts one cent too late
noticed: 20% off instead of 10%
noticed: Base64 is ignored
noticed: a busy table looks like a crash
noticed: a field has a new name
NOT NOTICED: a customer can order 999 pieces
```

### ধাপ 6.2: ফাঁকটি বন্ধ করুন

কোনো test কখনো 100টি অর্ডার করে না। এখনই সেটি লিখুন, পাশের সংখ্যাটিসহ:

::: python
```bash
cat >> tests/test_orders.py <<'EOF'


@pytest.mark.parametrize("quantity, status", [(99, 201), (100, 400)])
def test_quantity_limit(table, quantity, status):
    if status == 201:
        table.add_response("put_item", {})
    event = {"body": json.dumps({"items": [{"price": 1, "quantity": quantity}]})}
    assert orders.handler(event, None)["statusCode"] == status
EOF
```

Script-টি আবার চালান:

```bash
./break.sh
```
:::

::: node
```bash
cat >> tests/orders.test.mjs <<'EOF'

test("the quantity limit is 99", async () => {
  table.on(PutItemCommand).resolves({});
  const order = (quantity) => handler({ body: JSON.stringify({ items: [{ price: 1, quantity }] }) });
  assert.equal((await order(99)).statusCode, 201);
  assert.equal((await order(100)).statusCode, 400);
});
EOF
```

Script-টি আবার চালান:

```bash
./break.sh
```
:::

- [ ] ছয়টি ভুল, ছয়বারই `noticed`
- [ ] ষষ্ঠটি নিয়ে coverage কী বলত, তা বলতে পারেন

> **পরীক্ষার সূত্র:** তৈরি করে দেওয়া test যাচাই করতে code ইচ্ছা করে বদলান, আর দেখুন সেগুলো ব্যর্থ হয় কি না।

## লেভেল 7: Test-গুলো ক্রমে সাজান

**লক্ষ্য:** pipeline-এর জন্য একটি command, আর পুরো service একটি template-এ।

### তত্ত্ব: দ্রুত test আগে

দ্রুত ও সস্তা test আগে চালান, আর সেগুলো পাস করলে তবেই ধীরগুলো। Pipeline শুধু **exit code** দেখে: 0 মানে এগিয়ে যাও, আর অন্য কিছু মানে থামো।

| Command | কোথায় চলে | কার অনুমতিতে |
| --- | --- | --- |
| Lambda console-এর **Test** | AWS-এ | **Function-এর** role |
| `sam remote invoke` | AWS-এ | **Function-এর** role |
| `sam local invoke` | আপনার computer-এর একটি container-এ | **আপনার** |

আসল project-এ প্রতিটি branch-এর নিজের একটি **stack** থাকতে পারে। তখন test-গুলো একে অন্যের কাজে বাধা দেয় না, আর পরে stack-টি মুছে ফেলা যায়।

### ধাপ 7.1: সবকিছুর জন্য একটি command

Script-টি লিখুন:

```bash
cat > test.sh <<'EOF'
#!/bin/bash
set -e
./unit.sh
echo "Unit tests passed"
./deploy.sh
./integration.sh
echo "Integration tests passed"
EOF
chmod +x test.sh
```

এটি চালান, আর exit code দেখুন:

```bash
./test.sh
echo "Exit code: $?"
```

`set -e` প্রথম ব্যর্থতাতেই থামে, তাই ভাঙা code কখনো AWS-এ পৌঁছায় না।

### ধাপ 7.2: Template upload করুন

**S3**-তে Singapore-এ একটি bucket তৈরি করুন, যার নাম `dva-lab-code-` দিয়ে শুরু, আর তারপরে কয়েকটি এলোমেলো অক্ষর। বাকি সব setting যেমন আছে রাখুন। তারপর এটি CloudShell-এ paste করুন:

```bash
cat > template.yaml <<'EOF'
AWSTemplateFormatVersion: "2010-09-09"
Transform: AWS::Serverless-2016-10-31
Description: DVA lab - a tested order service

Parameters:
  Runtime:
    Type: String
    Default: python3.13
    AllowedValues: [python3.13, nodejs24.x]
  CodeBucket:
    Type: String

Resources:
  OrdersTable:
    Type: AWS::Serverless::SimpleTable

  Orders:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri:
        Bucket: !Ref CodeBucket
        Key: orders.zip
      Handler: orders.handler
      Runtime: !Ref Runtime
      Architectures: [arm64]
      MemorySize: 256
      Timeout: 10
      Environment:
        Variables:
          TABLE: !Ref OrdersTable
      Policies:
        - Version: "2012-10-17"
          Statement:
            - Effect: Allow
              Action: dynamodb:PutItem
              Resource: !GetAtt OrdersTable.Arn

Outputs:
  OrdersFunction:
    Value: !Ref Orders
  TableName:
    Value: !Ref OrdersTable
EOF
```

`YOUR-BUCKET`-এর জায়গায় আপনার bucket-এর নাম বসিয়ে সেভ করুন। এটি কিছু দেখাবে না:

```bash
BUCKET=YOUR-BUCKET
```

Template-টি upload করুন:

```bash
aws s3 cp template.yaml "s3://$BUCKET/template.yaml"
```

তারপর code upload করুন:

```bash
aws s3 cp dist/orders.zip "s3://$BUCKET/orders.zip"
```

### ধাপ 7.3: CloudFormation-এর জন্য একটি role তৈরি করুন

1. IAM-এ একটি role তৈরি করুন। **AWS service** রেখে **CloudFormation** বাছুন, আর তার নিচে use case **CloudFormation** বেছে নিন। নাম দিন `dva-lab-cfn-role`।
2. `build-testing` নামে এই inline policy যোগ করুন। এটি শুধু `dva-lab-testing-` দিয়ে শুরু হওয়া নামের অনুমতি দেয়:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "ReadTheCode",
      "Effect": "Allow",
      "Action": "s3:GetObject",
      "Resource": "arn:aws:s3:::dva-lab-code-*/*"
    },
    {
      "Sid": "UseTheSamTransform",
      "Effect": "Allow",
      "Action": "cloudformation:CreateChangeSet",
      "Resource": "arn:aws:cloudformation:ap-southeast-1:aws:transform/Serverless-2016-10-31"
    },
    {
      "Sid": "ManageTheResources",
      "Effect": "Allow",
      "Action": [
        "dynamodb:*",
        "lambda:*"
      ],
      "Resource": [
        "arn:aws:dynamodb:ap-southeast-1:*:table/dva-lab-testing-*",
        "arn:aws:lambda:ap-southeast-1:*:function:dva-lab-testing-*"
      ]
    },
    {
      "Sid": "ManageTheRole",
      "Effect": "Allow",
      "Action": [
        "iam:CreateRole", "iam:DeleteRole", "iam:GetRole", "iam:PassRole",
        "iam:AttachRolePolicy", "iam:DetachRolePolicy", "iam:GetRolePolicy", "iam:PutRolePolicy",
        "iam:DeleteRolePolicy", "iam:TagRole", "iam:UntagRole"
      ],
      "Resource": "arn:aws:iam::*:role/dva-lab-testing-*"
    }
  ]
}
```

ল্যাব শেষ হওয়ামাত্র এই role মুছে ফেলুন।

### ধাপ 7.4: Stack তৈরি করুন

1. এই **quick create** link খুলুন। দুই জায়গায় `YOUR-BUCKET` বদলান:

```text
https://ap-southeast-1.console.aws.amazon.com/cloudformation/home?region=ap-southeast-1#/stacks/create/review?templateURL=https://YOUR-BUCKET.s3.ap-southeast-1.amazonaws.com/template.yaml&stackName=dva-lab-testing-branch&param_CodeBucket=YOUR-BUCKET
```

::: python
2. Bucket আগে থেকেই বসানো আছে। Runtime `python3.13` রাখুন।
:::

::: node
2. Bucket আগে থেকেই বসানো আছে। Runtime `nodejs24.x` বেছে নিন।
:::

3. **Permissions**-এ `dva-lab-cfn-role` বাছুন। শেষের box-গুলো পড়ুন, টিক দিন, আর **Create stack** চাপুন।
4. Stack সম্পূর্ণ হলে **Outputs** tab থেকে function-এর নাম copy করুন। Lambda-য় `event.json`-এর লেখা দিয়ে সেটি test করুন। সঙ্গে সঙ্গেই `201` আসে, কারণ অনুমতিটি template-এই আছে।

![Stack-এর নিজের table, function ও role আছে। আপনারটির নাম `dva-lab-testing-branch`।](images/testing/stack.webp)

- [ ] `test.sh` exit code 0 দিয়ে শেষ হয়
- [ ] Stack-এর function একটি order রাখে, আর তার role এসেছে template থেকে

> **পরীক্ষার সূত্র:** "প্রতিটি feature branch-এর নিজের test environment দরকার" মানে একই template থেকে প্রতিটি branch-এর জন্য একটি stack।

## কোনো সমস্যা হলে

| যা দেখছেন | সম্ভাব্য কারণ | কী করবেন |
| --- | --- | --- |
| CloudShell-এ `No such file or directory` | আপনি অন্য folder-এ আছেন | `cd ~/dva-testing-lab` |
| Prompt-এ `>` দেখায়, আর কিছু হয় না | Paste করা block সম্পূর্ণ নয় | Ctrl+C চাপুন, আর পুরো block আবার paste করুন |
| `Runtime.ImportModuleError` বা `Cannot find module` | Handler `orders.handler` নয় | **Runtime settings**-এ ঠিক করুন |
| Stub অপ্রত্যাশিত call বা parameter-এর কথা বলে | Code যা পাঠায়, test তা আশা করে না | পার্থক্যটি পড়ুন: দুটির একটি ভুল |
| একটি "unit" test-এ কয়েক সেকেন্ড লাগে | সেটি AWS ডাকে | Handler চলার আগে client বদলে দিন |
| Test একা পাস করে, একসঙ্গে ব্যর্থ হয় | তারা data বা state ভাগ করে | Stub reset করুন, আর প্রতিটি test-কে নিজের data দিন |
| Integration test এখনো প্রত্যাখ্যাত হয় | নতুন অনুমতি এখনো DynamoDB-তে পৌঁছায়নি | দশ মিনিট পর্যন্ত অপেক্ষা করে আবার test করুন |
| `ResourceNotFoundException` | Table নেই, বা `TABLE`-এ অন্য নাম | দুটি নাম মিলিয়ে দেখুন |
| Mock integration 500 ফেরত দেয় | Template ঠিক নয়, বা তার status-এর সঙ্গে কোনো response মেলে না | Integration response-এর সঙ্গে মিলিয়ে দেখুন |

## Clean up

শুধু এই ল্যাবে তৈরি জিনিস মুছবেন। নিশ্চিত করার আগে প্রতিটি পাতায় নাম পড়ে নিন। কোনো লেভেল বাদ দিয়ে থাকলে এখানে তার জিনিসও বাদ দিন।

1. **Test event:** function-এ **Test** খুলে **Edit saved event** বাছুন, `api-order` বেছে নিয়ে **Delete** চাপুন।
2. **Stack:** CloudFormation-এ `dva-lab-testing-branch` stack মুছুন, আর চলে যাওয়া পর্যন্ত অপেক্ষা করুন। এর জন্য `dva-lab-cfn-role` লাগে, তাই সেটি আগে মুছবেন না।
3. **Function:** Lambda-য় `dva-lab-orders` মুছুন।
4. **API:** API Gateway-তে `dva-lab-testing` মুছুন।
5. **Table ও bucket:** DynamoDB-তে `dva-lab-test-orders` মুছুন। S3-তে আপনার `dva-lab-code-` bucket-এর জন্য **Empty**, তারপর **Delete** চাপুন।
6. **Role:** IAM-এ `dva-lab-orders-role` ও `dva-lab-cfn-role` মুছুন।
7. **Log:** CloudWatch-এ `/aws/lambda/dva-lab-orders` বা `/aws/lambda/dva-lab-testing` দিয়ে শুরু হওয়া log group-গুলো মুছুন।
8. **File:** CloudShell-এ ল্যাবের folder মুছুন:

```bash
cd ~ && rm -rf ~/dva-testing-lab
```

API Gateway console `AWSServiceRoleForAPIGateway` নামে একটি role-ও যোগ করতে পারে। এটি বিনামূল্যে, আর account-এর অন্য API-ও এটি ব্যবহার করতে পারে। তাই এই ল্যাবের API-টিই একমাত্র না হলে রেখে দিন।

প্রথম shareable event EventBridge-এ, **Schemas**-এর নিচে, `lambda-testevent-schemas` নামে একটি registry বানায়। এটি বিনামূল্যে। খালি থাকলে তবেই মুছুন, কারণ সহকর্মীদের ভাগ করা event-ও সেখানেই থাকে।

- [ ] ল্যাবের কোনো function, role, table, API, stack বা bucket আর নেই

## Flashcards

- Coverage কী জানায়? :: কোন line চলেছে। ভুল ধরা পড়ত কি না, তা নয়।
- একটি test কীভাবে যাচাই করবেন? :: Code ইচ্ছা করে ভাঙুন। Test-কে ব্যর্থ হতে হবে।
- সংখ্যার ভুল বেশিরভাগ কোথায় লুকায়? :: সীমায়। সীমা ও তার পাশের মান পরীক্ষা করুন।
- Stub কীসে ভালো? :: একটি call, আর যে error নিজে ঘটাতে পারেন না, যেমন throttling।
- Stub কী ধরতে পারে না? :: না থাকা permission ও ভুল configuration।
- ঠিক গঠনের নমুনা event কীভাবে পাবেন? :: `sam local generate-event`
- `isBase64Encoded` মানে কী? :: Event-এর body Base64, আগে decode করতে হবে।
- `sam local invoke` কার credentials ব্যবহার করে? :: আপনার, function-এর role-এর নয়।
- কোন command deploy করা function-কে একটি event দিয়ে চালায়? :: `sam remote invoke`
- Backend তৈরির আগে client developer-রা কীভাবে শুরু করেন? :: REST API-র mock integration দিয়ে।
- Test কীভাবে কিছুর জন্য অপেক্ষা করবে? :: সময়সীমা পর্যন্ত বারবার জিজ্ঞেস করে। নির্দিষ্ট sleep নয়।
- Pipeline কীভাবে জানে যে test ব্যর্থ হয়েছে? :: Command-এর exit code 0 নয়।

## Sources

- [Testing serverless functions](https://docs.aws.amazon.com/lambda/latest/dg/testing-guide.html)
- [sam local generate-event](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/using-sam-cli-local-generate-event.html)
- [sam local invoke](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/using-sam-cli-local-invoke.html)
- [sam remote invoke](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/using-sam-cli-remote-invoke.html)
- [Mock integrations](https://docs.aws.amazon.com/apigateway/latest/developerguide/how-to-mock-integration.html)
- [Lambda proxy integration events](https://docs.aws.amazon.com/apigateway/latest/developerguide/set-up-lambda-proxy-integrations.html)
- [botocore Stubber](https://docs.aws.amazon.com/botocore/latest/reference/stubber.html)

## Question 1

**Domain:** Testing and Deployment
**Topic:** Finding a missing permission

একটি function সব unit test পাস করে, আর `sam local invoke`-এও চলে। AWS-এ একটি DynamoDB call-এ এটি `AccessDeniedException` দিয়ে ব্যর্থ হয়।

কোন test release-এর আগেই সমস্যাটি ধরত?

- A. `AccessDeniedException` ফেরত দেয় এমন stub-সহ একটি unit test
- B. Deploy করা test stack-এ function call করে এমন একটি test
- C. ভিন্ন ভিন্ন event দিয়ে `sam local invoke` আরও চালানো
- D. একটি coverage report

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** শুধু deploy করা function-ই নিজের role ব্যবহার করে। Stub দেখায় error হলে code কী করে, error হবে কি না তা নয়। Event যা-ই হোক, local-এ developer-এর credentials ব্যবহার হয়। Coverage permission নিয়ে কিছু বলে না।

</details>

## Question 2

**Domain:** Testing and Deployment
**Topic:** Sample events

নিজের computer-এ একটি Lambda function পরীক্ষা করতে একজন developer-এর বাস্তবের মতো একটি Amazon S3 event লাগবে। Bucket এখনো নেই।

সবচেয়ে সহজ (EASIEST) উপায় কোনটি?

- A. Bucket তৈরি করে একটি file upload করা, আর log থেকে event কপি করা
- B. মনে করে event লেখা
- C. `sam local generate-event s3 put` চালানো
- D. AWS CloudTrail দিয়ে একটি event রেকর্ড করা

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** SAM CLI কোনো resource ছাড়াই অনেক service-এর জন্য ঠিক গঠনের event তৈরি করে। Bucket তৈরি করলেও হয়, কিন্তু সময় বেশি লাগে। মনে করে লিখলে খুঁটিনাটি বাদ পড়ে। CloudTrail API call রেকর্ড করে, অন্য format-এ।

</details>

## Question 3

**Domain:** Testing and Deployment
**Topic:** Simulating errors

Amazon DynamoDB কোনো request throttle করলে function 503 ফেরত দেয় কি না, একজন developer-কে তা যাচাই করতে হবে।

কোন পদ্ধতি সবচেয়ে নির্ভরযোগ্য (MOST)?

- A. SDK client-এ এমন stub বসানো, যা throttling error ফেরত দেয়
- B. Test account-এর একটি table-এ হাজার হাজার request পাঠানো
- C. Table-এর জন্য function-এর permission সরিয়ে নেওয়া
- D. Function-এর timeout 1 সেকেন্ড করা

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Stub প্রতিবার ঠিক এই error-টিই ফেরত দেয়, দ্রুত ও বিনা খরচে। Load test-এ throttling হতেও পারে, না-ও পারে, আর তাতে টাকা লাগে। না থাকা permission ও timeout অন্য error, যেগুলো code-এর অন্য পথে যায়।

</details>

## Question 4

**Domain:** Development with AWS Services
**Topic:** Encoded request bodies

API Gateway REST API-র পেছনের একটি Lambda function request body থেকে JSON পড়ে। API-তে binary media type চালু করার পর কিছু request-এর JSON function পড়তে পারে না।

Developer-এর কী করা উচিত?

- A. Function-এর memory বাড়ানো
- B. `isBase64Encoded` `true` হলে body decode করা
- C. Stage-এ caching চালু করা
- D. Client-দের XML পাঠাতে বলা

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** মিলে যাওয়া media type-এ API Gateway body-টি Base64 হিসেবে পাঠায়, আর event-এ তা জানিয়ে দেয়। Memory ও caching format বদলায় না। XML-ও একই encoding-এ আসত।

</details>

## Question 5

**Domain:** Testing and Deployment
**Topic:** Judging generated tests

একটি AI tool দাম হিসাবের একটি module-এর জন্য 60টি unit test লিখেছে। সব পাস করে, coverage 97%। এক সপ্তাহ পর দেখা গেল, ঠিক AU$100-এর order-এ গ্রাহকরা ছাড় পান না।

কোন দুটি পদক্ষেপ ভুলটি প্রকাশ করত? (Select TWO.)

- A. দ্রুততর একটি computer-এ 60টি test চালানো
- B. Coverage বাড়িয়ে 100% করা
- C. শর্ত অনুযায়ী ঠিক সীমায় ও তার পাশে test যোগ করা
- D. দ্বিতীয় একটি Region-এ test চালানো
- E. তুলনাটি ইচ্ছা করে বদলে দেখা, কোনো test ব্যর্থ হয় কি না

<details>
<summary>Answer</summary>

**Answer:** C, E

**Explanation:** ভুলটি সীমায়, আর সেখানকার test-ই শুধু তা দেখতে পায়। ইচ্ছাকৃত পরিবর্তন দেখিয়ে দেয় যে এমন test নেই। coverage শুধু বলে যে line-টি চলেছে, সীমাটি যাচাই হয়েছে কি না তা বলে না। তাই 100% coverage-ও কাজে আসত না, অন্য computer বা Region-ও না।

</details>
