# Testing ল্যাব: শূন্য থেকে অ্যাডভান্সড

**Domains:** Testing and Deployment, Development with AWS Services, Troubleshooting and Optimization

এই ল্যাবে একটি ছোট order service-এর জন্য test লিখবেন, তারপর সেই test-গুলোকেই আক্রমণ করবেন। নিজের code ইচ্ছা করে ভাঙবেন, আর দেখবেন কোন test তা ধরতে পারে। একটি ভুল পাবেন, যা শুধু বাস্তবের মতো একটি event-এ ধরা পড়ে, আর আরেকটি, যা ধরতে পারে শুধু AWS-এ চালানো test। Code আছে **Python, Node.js ও Rust**-এ, আপনার পছন্দেরটি বেছে নিন।

```flow
**লেভেল 1 থেকে 2:** একটি নিয়ম, আর AWS ছাড়া একটি function পরীক্ষা
**লেভেল 3:** বাস্তবের মতো একটি event, আর একটি চমক
**লেভেল 4:** AWS-এ একটি test, আর বাকি সবাই যা ধরতে পারেনি
**লেভেল 5:** একটি contract, আর backend ছাড়া একটি API
**লেভেল 6 থেকে 7:** নিজের code ছয়বার ভাঙুন, তারপর test-গুলো ক্রমে সাজান
```

## Objectives

- [ ] নিয়মকে AWS call থেকে আলাদা করা, এবং তার সীমায় পরীক্ষা করা
- [ ] DynamoDB-র জায়গায় stub বসানো, এবং একটি error নকল করা
- [ ] SAM CLI দিয়ে নমুনা event তৈরি করা
- [ ] নিজের পেছনে পরিষ্কার করে এমন integration test লেখা
- [ ] Client developer-দের contract-এর সঙ্গে মেলে এমন mock integration দেওয়া
- [ ] আপনার test ভুল ধরতে পারে কি না, মেপে দেখা

## লেভেল 0: প্রস্তুতি

### যা যা লাগবে

- শেখার জন্য আলাদা একটি AWS account। যে account-এ আসল system চলে, সেটি কখনো নয়।
- এমন একটি IAM identity, যা Lambda, IAM role, DynamoDB, API Gateway ও log পরিচালনা করতে পারে। Root user ব্যবহার করবেন না।
- AWS CLI version 2, [AWS SAM CLI](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html), `zip`, এবং bash বা zsh চলে এমন terminal। Windows-এ WSL ব্যবহার করুন।

> যেকোনো code block-এর ওপরের ট্যাব থেকে **আপনার ভাষা বেছে নিন**: Python, Node.js বা Rust। Code বদলাবে, কিন্তু AWS command একই থাকবে। শেষ পর্যন্ত একটি ভাষাতেই থাকুন।

::: python
Python 3.13 বা তার পরের version লাগবে।
:::

::: node
Node.js 22 বা তার পরের version লাগবে। Test চালানোর ব্যবস্থা এর ভেতরেই আছে।
:::

::: rust
[Rust](https://www.rust-lang.org/tools/install) এবং [Cargo Lambda](https://www.cargo-lambda.info/guide/installation.html) install করুন। `cargo lambda --version` চালিয়ে দুটিই যাচাই করুন।
:::

> **খরচ:** নিজের computer-এ চালানো test-এর কোনো খরচ নেই। লেভেল 4 থেকে 7-এর অল্প কয়েকটি request free tier-এ পড়ে, বা এক cent-এর সামান্য অংশ লাগে। বসে থাকলে এখানকার কিছুরই খরচ হয় না।

### ধাপ 0.1: একটি folder ও একটি settings file তৈরি করুন

```bash
mkdir -p ~/dva-testing-lab
cd ~/dva-testing-lab
mkdir -p tests contract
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

> **প্রতিবার নতুন terminal খুললে** `cd ~/dva-testing-lab`, তারপর `source lab.env` চালান।

### ধাপ 0.2: Test-এর tool install করুন

এগুলো আপনার computer-এই থাকে, কখনো function-এর package-এ যায় না।

::: python
একটি virtual environment তৈরি করুন:

```bash
python3 -m venv .venv
```

তাতে tool-গুলো install করুন:

```bash
.venv/bin/pip install --quiet boto3 pytest
```

এটি `tests/conftest.py` নামে সেভ করুন। test শুরুর আগে pytest এটি একবার পড়ে:

```python
import os

os.environ.setdefault("AWS_DEFAULT_REGION", os.environ.get("AWS_REGION", "ap-southeast-1"))
os.environ.setdefault("TABLE", "test-table")
```

এটি `unit.sh` নামে সেভ করুন:

```bash
#!/bin/bash
export PYTHONDONTWRITEBYTECODE=1
exec .venv/bin/python -m pytest -q tests --ignore tests/test_deployed.py
```

`PYTHONDONTWRITEBYTECODE` setting Python-এর compile করা file-এর cache বন্ধ করে। লেভেল 6-এ file সেকেন্ডে কয়েকবার বদলায়, আর cache তা টের পেত না।
:::

::: node
একটি `package.json` তৈরি করুন:

```bash
npm init -y > /dev/null
```

Tool-গুলো install করুন:

```bash
npm install --silent --save-dev @aws-sdk/client-dynamodb @aws-sdk/client-lambda aws-sdk-client-mock
```

এটি `unit.sh` নামে সেভ করুন:

```bash
#!/bin/bash
export TABLE=test-table
exec node --test --test-reporter=spec tests/*.test.mjs
```
:::

::: rust
এটি `Cargo.toml` নামে সেভ করুন। যে tool শুধু test-এর লাগে, সেগুলো `dev-dependencies`-এ আছে:

```toml
[package]
name = "dva-testing-lab"
version = "0.1.0"
edition = "2024"

[dependencies]
aws-config = "1"
aws-sdk-dynamodb = "1"
base64 = "0.22"
lambda_runtime = "1"
serde_json = "1"
tokio = { version = "1", features = ["macros"] }
uuid = { version = "1", features = ["v4"] }

[dev-dependencies]
aws-sdk-dynamodb = { version = "1", features = ["test-util"] }
aws-sdk-lambda = "1"
aws-smithy-mocks = "0.3"
```

এটি `unit.sh` নামে সেভ করুন:

```bash
#!/bin/bash
exec cargo test --quiet
```
:::

- [ ] Command-টি প্রত্যাশিত account ও identity দেখাচ্ছে

## লেভেল 1: নিয়মটি পরীক্ষা করুন

**লক্ষ্য:** test পাস করেও যে মূল্যহীন হতে পারে, তা দেখা।

দোকানের নিয়ম: **AU$100 বা তার বেশি order-এ 10% ছাড়**। সব টাকার পরিমাণ cent-এ, কারণ পূর্ণসংখ্যায় rounding-এর চমক থাকে না।

### ধাপ 1.1: নিয়মটি আলাদা file-এ

::: python
এটি `price.py` নামে সেভ করুন:

```python
DISCOUNT_FROM = 10_000


def total(items):
    """Add up the items, in cents. Orders of AU$100 or more get 10% off."""
    amount = sum(item["price"] * item["quantity"] for item in items)
    return amount * 90 // 100 if amount >= DISCOUNT_FROM else amount
```

এটি `tests/test_price.py` নামে সেভ করুন:

```python
from price import total


def test_small_order_has_full_price():
    assert total([{"price": 2500, "quantity": 2}]) == 5000


def test_large_order_gets_discount():
    assert total([{"price": 5000, "quantity": 4}]) == 18000
```
:::

::: node
এটি `price.mjs` নামে সেভ করুন:

```javascript
const DISCOUNT_FROM = 10_000;

/** Add up the items, in cents. Orders of AU$100 or more get 10% off. */
export const total = (items) => {
  const amount = items.reduce((sum, { price, quantity }) => sum + price * quantity, 0);
  return amount >= DISCOUNT_FROM ? Math.floor((amount * 90) / 100) : amount;
};
```

এটি `tests/price.test.mjs` নামে সেভ করুন:

```javascript
import assert from "node:assert/strict";
import { test } from "node:test";
import { total } from "../price.mjs";

test("a small order has the full price", () => {
  assert.equal(total([{ price: 2500, quantity: 2 }]), 5000);
});

test("a large order gets a discount", () => {
  assert.equal(total([{ price: 5000, quantity: 4 }]), 18000);
});
```
:::

::: rust
এটি `src/lib.rs` নামে সেভ করুন:

```rust
pub mod price;
```

এটি `src/price.rs` নামে সেভ করুন:

```rust
pub struct Item {
    pub price: u64,
    pub quantity: u64,
}

const DISCOUNT_FROM: u64 = 10_000;

/// Add up the items, in cents. Orders of AU$100 or more get 10% off.
pub fn total(items: &[Item]) -> u64 {
    let amount = items.iter().map(|item| item.price * item.quantity).sum();
    if amount >= DISCOUNT_FROM { amount * 90 / 100 } else { amount }
}
```

এটি `tests/price.rs` নামে সেভ করুন:

```rust
use dva_testing_lab::price::{Item, total};

#[test]
fn small_order_has_full_price() {
    assert_eq!(total(&[Item { price: 2500, quantity: 2 }]), 5000);
}

#[test]
fn large_order_gets_discount() {
    assert_eq!(total(&[Item { price: 5000, quantity: 4 }]), 18000);
}
```
:::

```bash
chmod +x unit.sh
./unit.sh
```

দুটি test-ই পাস করে, আর প্রতিটি line চালায়। Coverage বলত 100%।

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

::: rust
```bash
perl -pi -e 's/>= DISCOUNT_FROM/> DISCOUNT_FROM/' src/price.rs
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

নিয়মটি ঠিক করুন:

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

নিয়মটি ঠিক করুন:

```bash
perl -pi -e 's/> DISCOUNT_FROM/>= DISCOUNT_FROM/' price.mjs
```

Test আবার চালান:

```bash
./unit.sh
```
:::

::: rust
```bash
cat >> tests/price.rs <<'EOF'

#[test]
fn discount_starts_at_exactly_100_dollars() {
    assert_eq!(total(&[Item { price: 10_000, quantity: 1 }]), 9000);
}

#[test]
fn one_cent_less_has_full_price() {
    assert_eq!(total(&[Item { price: 9999, quantity: 1 }]), 9999);
}
EOF
```

Test চালান:

```bash
./unit.sh
```

নিয়মটি ঠিক করুন:

```bash
perl -pi -e 's/> DISCOUNT_FROM/>= DISCOUNT_FROM/' src/price.rs
```

Test আবার চালান:

```bash
./unit.sh
```
:::

প্রথমবার ব্যর্থ হয়, আর 9000-এর জায়গায় 10000 দেখায়। ঠিক করার পর সব পাস করে। এখন জানেন, এই test-এর মূল্য আছে, কারণ **আপনি এটিকে ব্যর্থ হতে দেখেছেন**।

- [ ] একটি ভুল নিয়ম দুটি test পার হয়েছে, আর তৃতীয়টি ধরেছে

> **পরীক্ষার জন্য:** Coverage দেখায় কোন line চলেছে, ভুল ধরা পড়ত কি না তা নয়। তৈরি করে দেওয়া test যাচাই করতে code ইচ্ছা করে বদলান।

## লেভেল 2: AWS ছাড়া একটি function

**লক্ষ্য:** কয়েক millisecond-এ পুরো handler পরীক্ষা করা, এমন একটি error-সহ, যা AWS-এর কাছে চেয়ে পাওয়া যায় না।

### ধাপ 2.1: Function লিখুন

এটি একটি API request-এর body পড়ে, যাচাই করে, দাম হিসাব করে এবং order-টি রাখে।

::: python
এটি `body.py` নামে সেভ করুন:

```python
import json


def read(event):
    return json.loads(event["body"])
```

এটি `orders.py` নামে সেভ করুন:

```python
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
```
:::

::: node
এটি `body.mjs` নামে সেভ করুন:

```javascript
export const read = ({ body }) => JSON.parse(body);
```

এটি `orders.mjs` নামে সেভ করুন:

```javascript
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
```
:::

::: rust
এটি `src/lib.rs` নামে সেভ করুন:

```rust
pub mod body;
pub mod orders;
pub mod price;
```

এটি `src/body.rs` নামে সেভ করুন:

```rust
use serde_json::Value;

pub fn read(event: &Value) -> Option<Value> {
    serde_json::from_str(event["body"].as_str()?).ok()
}
```

এটি `src/orders.rs` নামে সেভ করুন:

```rust
use aws_sdk_dynamodb::{
    Client,
    error::{DisplayErrorContext, ProvideErrorMetadata},
    types::AttributeValue,
};
use lambda_runtime::Error;
use serde_json::{Value, json};
use uuid::Uuid;

use crate::{body, price::{Item, total}};

const BUSY: [&str; 2] = ["ProvisionedThroughputExceededException", "ThrottlingException"];

fn whole(value: &Value, limit: u64) -> Option<u64> {
    value.as_u64().filter(|number| (1..=limit).contains(number))
}

fn valid_items(event: &Value) -> Option<Vec<Item>> {
    let content = body::read(event)?;
    let items = content["items"].as_array().filter(|items| (1..=50).contains(&items.len()))?;
    let item = |item: &Value| {
        let price = whole(&item["price"], 1_000_000)?;
        Some(Item { price, quantity: whole(&item["quantity"], 99)? })
    };
    items.iter().map(item).collect()
}

fn reply(status: u16, content: Value) -> Value {
    let headers = json!({ "Content-Type": "application/json" });
    json!({ "statusCode": status, "headers": headers, "body": content.to_string() })
}

pub async fn handler(dynamodb: &Client, table: &str, event: &Value) -> Result<Value, Error> {
    let Some(items) = valid_items(event) else {
        return Ok(reply(400, json!({ "error": "InvalidItems" })));
    };
    let (id, total) = (Uuid::new_v4().to_string(), total(&items));
    let request = dynamodb.put_item().table_name(table);
    let request = request.item("id", AttributeValue::S(id.clone()));
    match request.item("total", AttributeValue::N(total.to_string())).send().await {
        Ok(_) => Ok(reply(201, json!({ "orderId": id, "total": total, "currency": "AUD" }))),
        Err(error) if error.code().is_some_and(|code| BUSY.contains(&code)) => {
            Ok(reply(503, json!({ "error": "TryAgain" })))
        }
        Err(error) => Err(DisplayErrorContext(error).to_string().into()),
    }
}
```

এটি `src/bin/orders.rs` নামে সেভ করুন:

```rust
use std::env;

use aws_config::BehaviorVersion;
use aws_sdk_dynamodb::Client;
use dva_testing_lab::orders::handler;
use lambda_runtime::{Error, LambdaEvent, run, service_fn};
use serde_json::Value;

#[tokio::main]
async fn main() -> Result<(), Error> {
    let dynamodb = &Client::new(&aws_config::load_defaults(BehaviorVersion::latest()).await);
    let table = &env::var("TABLE")?;
    run(service_fn(|event: LambdaEvent<Value>| async move {
        handler(dynamodb, table, &event.payload).await
    }))
    .await
}
```
:::

### ধাপ 2.2: বদলি দিয়ে পরীক্ষা করুন

Test-গুলো DynamoDB-র জায়গায় বদলি বসায়। কোনো request আপনার computer ছেড়ে যায় না, credentials-ও লাগে না।

::: python
`Stubber` botocore-এর অংশ। আপনার call-এ প্রত্যাশিত parameter আছে কি না, সেটিও এটি যাচাই করে।

এটি `tests/test_orders.py` নামে সেভ করুন:

```python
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
```
:::

::: node
এটি `tests/orders.test.mjs` নামে সেভ করুন:

```javascript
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
```
:::

::: rust
এটি `tests/orders.rs` নামে সেভ করুন:

```rust
use aws_sdk_dynamodb::{
    Client,
    config::retry::RetryConfig,
    operation::put_item::{PutItemError, PutItemOutput},
    types::{AttributeValue, error::ProvisionedThroughputExceededException},
};
use aws_smithy_mocks::{RuleMode, mock, mock_client};
use dva_testing_lab::orders::handler;
use serde_json::{Value, json};

fn event() -> Value {
    json!({ "body": r#"{"items": [{"price": 10000, "quantity": 1}]}"# })
}

#[tokio::test]
async fn order_is_stored() {
    let stored = mock!(Client::put_item)
        .match_requests(|request| {
            let total = request.item().and_then(|item| item.get("total"));
            request.table_name() == Some("test-table") && total == Some(&AttributeValue::N("9000".into()))
        })
        .then_output(|| PutItemOutput::builder().build());
    let dynamodb = mock_client!(aws_sdk_dynamodb, [&stored]);
    let result = handler(&dynamodb, "test-table", &event()).await.unwrap();
    assert_eq!(result["statusCode"], 201);
    let body: Value = serde_json::from_str(result["body"].as_str().unwrap()).unwrap();
    assert_eq!(body["total"], 9000);
    assert_eq!(stored.num_calls(), 1);
}

#[tokio::test]
async fn bad_requests_are_refused() {
    let stored = mock!(Client::put_item).then_output(|| PutItemOutput::builder().build());
    let dynamodb = mock_client!(aws_sdk_dynamodb, [&stored]);
    for body in ["", "no json", "[]", r#"{"items": []}"#, r#"{"items": [{"price": -1}]}"#] {
        let result = handler(&dynamodb, "test-table", &json!({ "body": body })).await.unwrap();
        assert_eq!(result["statusCode"], 400, "body: {body}");
    }
    assert_eq!(stored.num_calls(), 0);
}

#[tokio::test]
async fn busy_table_means_try_again() {
    let busy = mock!(Client::put_item).then_error(|| {
        let error = ProvisionedThroughputExceededException::builder();
        let code = aws_sdk_dynamodb::error::ErrorMetadata::builder();
        let code = code.code("ProvisionedThroughputExceededException").build();
        PutItemError::ProvisionedThroughputExceededException(error.meta(code).build())
    });
    // Without this setting, the SDK would wait and try again, as it does in real life.
    let dynamodb = mock_client!(aws_sdk_dynamodb, RuleMode::MatchAny, [&busy], |config| {
        config.retry_config(RetryConfig::disabled())
    });
    let result = handler(&dynamodb, "test-table", &event()).await.unwrap();
    assert_eq!(result["statusCode"], 503);
}
```
:::

```bash
./unit.sh
```

তৃতীয় test-টিই বদলি ব্যবহারের কারণ। DynamoDB-কে সকাল 10টায় ব্যস্ত থাকতে বলা যায় না, কিন্তু stub আপনি যখন চান তখনই ব্যস্ত।

- [ ] সফলতা, ভুল input ও ব্যস্ত table, তিনটির জন্যই test আছে

## লেভেল 3: বাস্তবের মতো একটি event

**লক্ষ্য:** event বানিয়ে লেখা বন্ধ করা।

লেভেল 2-এর event আপনি নিজে লিখেছেন, তাই সেগুলো দেখতে তেমনই, যেমন আপনি *ভাবেন* event দেখতে হয়। SAM CLI-কে একটি তৈরি করতে দিন:

```bash
sam local generate-event apigateway aws-proxy --method POST --path orders \
  --body '{"items": [{"price": 2500, "quantity": 2}]}' > event.json
```

এর প্রথম কয়েকটি line দেখুন:

```bash
head -6 event.json
```

এবার এটি ব্যবহার করে এমন একটি test:

::: python
এটি `tests/test_event.py` নামে সেভ করুন:

```python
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
```
:::

::: node
এটি `tests/event.test.mjs` নামে সেভ করুন:

```javascript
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
```
:::

::: rust
এটি `tests/event.rs` নামে সেভ করুন:

```rust
use aws_sdk_dynamodb::{Client, operation::put_item::PutItemOutput};
use aws_smithy_mocks::{mock, mock_client};
use dva_testing_lab::orders::handler;
use serde_json::Value;

#[tokio::test]
async fn generated_event_is_understood() {
    let stored = mock!(Client::put_item).then_output(|| PutItemOutput::builder().build());
    let dynamodb = mock_client!(aws_sdk_dynamodb, [&stored]);
    let event: Value = serde_json::from_str(&std::fs::read_to_string("event.json").unwrap()).unwrap();
    let result = handler(&dynamodb, "test-table", &event).await.unwrap();
    assert_eq!(result["statusCode"], 201, "{result}");
    let body: Value = serde_json::from_str(result["body"].as_str().unwrap()).unwrap();
    assert_eq!(body["total"], 5000);
}
```
:::

```bash
./unit.sh
```

এটি 400 দিয়ে ব্যর্থ হয়। Event-টি আবার দেখুন: `isBase64Encoded` হলো `true`, আর body হলো **Base64**। API Gateway এভাবে body পাঠাতে পারে, যেমন binary media type চালু থাকলে। নিজের বানানো event আপনাকে তা কখনো বলত না। Function ঠিক করুন:

::: python
এটি `body.py` নামে সেভ করুন:

```python
import base64
import json


def read(event):
    body = event["body"]
    return json.loads(base64.b64decode(body) if event.get("isBase64Encoded") else body)
```
:::

::: node
এটি `body.mjs` নামে সেভ করুন:

```javascript
export const read = ({ body, isBase64Encoded }) =>
  JSON.parse(isBase64Encoded ? Buffer.from(body, "base64").toString() : body);
```
:::

::: rust
এটি `src/body.rs` নামে সেভ করুন:

```rust
use base64::{Engine, prelude::BASE64_STANDARD};
use serde_json::Value;

pub fn read(event: &Value) -> Option<Value> {
    let body = event["body"].as_str()?;
    if event["isBase64Encoded"] == true {
        serde_json::from_slice(&BASE64_STANDARD.decode(body).ok()?).ok()
    } else {
        serde_json::from_str(body).ok()
    }
}
```
:::

```bash
./unit.sh
```

- [ ] তৈরি করা event এমন ভুল ধরেছে, যা আপনার নিজের সব event-এ ধরা পড়েনি

## লেভেল 4: AWS-এ একটি test

**লক্ষ্য:** এমন ভুল খুঁজে পাওয়া, যা আপনার computer-এর কোনো test খুঁজে পায় না।

### ধাপ 4.1: Deploy করুন

::: python
এটি `build.sh` নামে সেভ করুন। `tests` folder বাড়িতেই থাকে:

```bash
#!/bin/bash
set -e
rm -rf dist
mkdir dist
zip -q dist/orders.zip orders.py body.py price.py
```
:::

::: node
এটি `build.sh` নামে সেভ করুন। `tests` folder বাড়িতেই থাকে:

```bash
#!/bin/bash
set -e
rm -rf dist
mkdir dist
zip -q dist/orders.zip orders.mjs body.mjs price.mjs
```
:::

::: rust
এটি `build.sh` নামে সেভ করুন:

```bash
#!/bin/bash
set -e
cargo lambda build --release --arm64 --output-format zip
rm -rf dist
mkdir dist
cp target/lambda/orders/bootstrap.zip dist/orders.zip
```

প্রথম build-এ কয়েক মিনিট লাগে, পরেরগুলো দ্রুত হয়।
:::

এটি `create-function.sh` নামে সেভ করুন:

```bash
#!/bin/bash
file=${1//-/_}
aws iam create-role --role-name "dva-lab-$1-role" --query Role.Arn \
  --assume-role-policy-document file://lambda-trust.json
aws iam attach-role-policy --role-name "dva-lab-$1-role" \
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
sleep 10
aws lambda create-function --function-name "dva-lab-$1" --query FunctionName \
  --runtime "$RUNTIME" --architectures arm64 --handler "$file.handler" \
  --role "arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-$1-role" \
  --zip-file "fileb://dist/$file.zip" --timeout 30 --memory-size 256 \
  --environment "Variables={$2}"
aws lambda wait function-active-v2 --function-name "dva-lab-$1"
```

```bash
cat > lambda-trust.json <<EOF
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
EOF
```

Script-গুলো চালানোর permission দিন:

```bash
chmod +x build.sh create-function.sh
```

Table তৈরি করুন:

```bash
aws dynamodb create-table --table-name dva-lab-test-orders \
  --attribute-definitions AttributeName=id,AttributeType=S \
  --key-schema AttributeName=id,KeyType=HASH \
  --billing-mode PAY_PER_REQUEST --query TableDescription.TableName
```

Table তৈরি হওয়া পর্যন্ত অপেক্ষা করুন:

```bash
aws dynamodb wait table-exists --table-name dva-lab-test-orders
```

Code package করুন:

```bash
./build.sh
```

Function তৈরি করুন:

```bash
./create-function.sh orders "TABLE=dva-lab-test-orders"
```

### ধাপ 4.2: Integration test লিখুন

এটি **deploy করা** function call করে, তারপর **আসল** table-এ দেখে, আর শেষে নিজের order মুছে দেয়, কোনো যাচাই ব্যর্থ হলেও।

::: python
এটি `tests/test_deployed.py` নামে সেভ করুন:

```python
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
```

এটি `integration.sh` নামে সেভ করুন:

```bash
#!/bin/bash
export PYTHONDONTWRITEBYTECODE=1
exec .venv/bin/python -m pytest -q tests/test_deployed.py
```
:::

::: node
এটি `tests/deployed.mjs` নামে সেভ করুন:

```javascript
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
```

এটি `integration.sh` নামে সেভ করুন:

```bash
#!/bin/bash
exec node --test --test-reporter=spec tests/deployed.mjs
```
:::

::: rust
`#[ignore]` এই test-কে `unit.sh`-এর বাইরে রাখে।

এটি `tests/deployed.rs` নামে সেভ করুন:

```rust
use aws_config::BehaviorVersion;
use aws_sdk_dynamodb::types::AttributeValue;
use aws_sdk_lambda::primitives::Blob;
use serde_json::{Value, json};

#[tokio::test]
#[ignore = "needs the deployed function"]
async fn order_reaches_the_table() {
    let config = aws_config::load_defaults(BehaviorVersion::latest()).await;
    let event = json!({ "body": r#"{"items": [{"price": 10000, "quantity": 1}]}"# });
    let request = aws_sdk_lambda::Client::new(&config).invoke().function_name("dva-lab-orders");
    let reply = request.payload(Blob::new(event.to_string())).send().await.unwrap();
    let result: Value = serde_json::from_slice(reply.payload().unwrap().as_ref()).unwrap();
    assert!(reply.function_error().is_none(), "{result}");
    let order: Value = serde_json::from_str(result["body"].as_str().unwrap()).unwrap();
    let id = AttributeValue::S(order["orderId"].as_str().unwrap().into());

    let dynamodb = aws_sdk_dynamodb::Client::new(&config);
    let table = "dva-lab-test-orders";
    let request = dynamodb.get_item().table_name(table).key("id", id.clone());
    let found = request.consistent_read(true).send().await.unwrap();
    dynamodb.delete_item().table_name(table).key("id", id).send().await.unwrap();
    assert_eq!(found.item.unwrap()["total"], AttributeValue::N("9000".into()));
}
```

এটি `integration.sh` নামে সেভ করুন:

```bash
#!/bin/bash
exec cargo test --quiet --test deployed -- --ignored
```
:::

Unit test চালান:

```bash
chmod +x integration.sh
./unit.sh
```

Integration test চালান:

```bash
./integration.sh
```

সব unit test পাস করে, আর integration test **ব্যর্থ হয়**: function-এর role `dynamodb:PutItem` call করতে পারে না। Stub IAM চেনে না। `sam local invoke`-ও এটি ধরতে পারত না, কারণ সে **আপনার** credentials ব্যবহার করে।

শুধু এই table-এ একটি action-এর permission দিয়ে একটি policy লিখুন:

```bash
cat > orders-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "dynamodb:PutItem",
      "Resource": "arn:aws:dynamodb:${AWS_REGION}:${ACCOUNT_ID}:table/dva-lab-test-orders"
    }
  ]
}
EOF
```

Policy-টি role-এ যোগ করুন, আর IAM-এ কার্যকর হতে কয়েক সেকেন্ড সময় দিন:

```bash
aws iam put-role-policy --role-name dva-lab-orders-role \
  --policy-name orders --policy-document file://orders-policy.json
sleep 15
```

Integration test আবার চালান:

```bash
./integration.sh
```

Table-এ কয়টি item আছে, গুনুন:

```bash
aws dynamodb scan --table-name dva-lab-test-orders --select COUNT --query Count
```

এবার পাস করে, আর table আবার খালি। Test-কে কিছুর জন্য অপেক্ষা করতে হলে, যেমন queue-এর একটি message, নির্দিষ্ট সময় ঘুমানোর বদলে একটি সময়সীমা পর্যন্ত **বারবার জিজ্ঞেস** করতে দিন।

- [ ] না থাকা permission-টি ধরেছে শুধু AWS-এ চালানো test

> **পরীক্ষার জন্য:** Unit test logic যাচাই করে, আর integration test যাচাই করে permission, configuration ও service-গুলোর সংযোগ।

## লেভেল 5: একটি contract, আর backend ছাড়া API

**লক্ষ্য:** client developer-দের আজই কাজ শুরু করতে দেওয়া।

### ধাপ 5.1: প্রতিশ্রুতিটি লিখে রাখুন

এটি `contract/order.json` নামে সেভ করুন:

```json
{ "orderId": "3f0c2a52-6c0b-4a53-9a5e-0d9d5a3f7b11", "total": 9000, "currency": "AUD" }
```

এই উদাহরণটিই **contract**: এই নাম ও এই type-এর তিনটি field। Function প্রতিশ্রুতি রাখছে কি না, একটি test তা নিশ্চিত করে:

::: python
এটি `tests/test_contract.py` নামে সেভ করুন:

```python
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
```
:::

::: node
এটি `tests/contract.test.mjs` নামে সেভ করুন:

```javascript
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
```
:::

::: rust
এটি `tests/contract.rs` নামে সেভ করুন:

```rust
use std::{collections::BTreeMap, mem::Discriminant, mem::discriminant};

use aws_sdk_dynamodb::{Client, operation::put_item::PutItemOutput};
use aws_smithy_mocks::{mock, mock_client};
use dva_testing_lab::orders::handler;
use serde_json::{Value, json};

fn types(value: &Value) -> BTreeMap<&String, Discriminant<Value>> {
    value.as_object().unwrap().iter().map(|(name, value)| (name, discriminant(value))).collect()
}

#[tokio::test]
async fn answer_matches_the_contract() {
    let contract = std::fs::read_to_string("contract/order.json").unwrap();
    let contract: Value = serde_json::from_str(&contract).unwrap();
    let stored = mock!(Client::put_item).then_output(|| PutItemOutput::builder().build());
    let dynamodb = mock_client!(aws_sdk_dynamodb, [&stored]);
    let event = json!({ "body": r#"{"items": [{"price": 10000, "quantity": 1}]}"# });
    let result = handler(&dynamodb, "test-table", &event).await.unwrap();
    let answer: Value = serde_json::from_str(result["body"].as_str().unwrap()).unwrap();
    assert_eq!(types(&answer), types(&contract));
    assert_eq!(answer["currency"], contract["currency"]);
}
```
:::

```bash
./unit.sh
```

### ধাপ 5.2: Backend ছাড়াই উত্তর দিন

**Mock integration** একই উদাহরণ API Gateway থেকেই ফেরত দেয়। কোনো function চলে না।

API তৈরি করুন, আর এর ID ও address `lab.env`-এ রাখুন:

```bash
API_ID=$(aws apigateway create-rest-api --name dva-lab-testing \
  --endpoint-configuration types=REGIONAL --query id --output text)
echo "export API_ID=$API_ID" >> lab.env
echo "export API_URL=https://${API_ID}.execute-api.${AWS_REGION}.amazonaws.com" >> lab.env
source lab.env
```

Root path `/`-এর ID বের করুন:

```bash
ROOT_ID=$(aws apigateway get-resources --rest-api-id "$API_ID" \
  --query "items[?path=='/'].id" --output text)
```

এর নিচে `/orders` path তৈরি করুন:

```bash
ORDERS_ID=$(aws apigateway create-resource --rest-api-id "$API_ID" \
  --parent-id "$ROOT_ID" --path-part orders --query id --output text)
```

সেখানে `POST` method যোগ করুন:

```bash
aws apigateway put-method --rest-api-id "$API_ID" --resource-id "$ORDERS_ID" \
  --http-method POST --authorization-type NONE --query httpMethod
```

Status code 201 ফেরত দিতে দিন:

```bash
aws apigateway put-method-response --rest-api-id "$API_ID" --resource-id "$ORDERS_ID" \
  --http-method POST --status-code 201 --query statusCode
```

API Gateway-কে নিজেই উত্তর দিতে বলুন:

```bash
aws apigateway put-integration --rest-api-id "$API_ID" --resource-id "$ORDERS_ID" \
  --http-method POST --type MOCK \
  --request-templates '{"application/json": "{\"statusCode\": 201}"}' --query type
```

উত্তর হিসেবে contract-টি দিন:

```bash
aws apigateway put-integration-response --rest-api-id "$API_ID" \
  --resource-id "$ORDERS_ID" --http-method POST --status-code 201 \
  --response-templates "application/json='$(cat contract/order.json)'" --query statusCode
```

API deploy করুন:

```bash
aws apigateway create-deployment --rest-api-id "$API_ID" --stage-name mock --query id
sleep 5
```

এটি call করুন:

```bash
curl -s -X POST -H "Content-Type: application/json" -d '{}' "$API_URL/mock/orders"
```

Contract-টিই ফেরত পান। Client team এই address দিয়ে কাজ করতে পারে, আর পরে path না বদলেই integration-এর জায়গায় আপনার function বসাবেন। এটি **REST API**-তে কাজ করে। HTTP API-তে mock integration নেই।

> মুছে না ফেলা পর্যন্ত এই API সবার জন্য খোলা। এটি শুধু উদাহরণটি ফেরত দেয়, তাই কিছু ফাঁস হওয়ার নেই।

- [ ] Test ও mock, দুটিই একই file থেকে আসে

## লেভেল 6: নিজের code ছয়বার ভাঙুন

**লক্ষ্য:** আপনার test-গুলোকে মাপা।

এই script একবারে একটি ছোট ভুল করে, unit test চালায়, তারপর file আগের মতো করে দেয়।

::: python
এটি `break.sh` নামে সেভ করুন:

```bash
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
```
:::

::: node
এটি `break.sh` নামে সেভ করুন:

```bash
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
```
:::

::: rust
এটি `break.sh` নামে সেভ করুন:

```bash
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
try src/price.rs 's/>= DISCOUNT_FROM/> DISCOUNT_FROM/' "the discount starts one cent too late"
try src/price.rs 's/\* 90/* 80/' "20% off instead of 10%"
try src/body.rs 's/== true/== "never"/' "Base64 is ignored"
try src/orders.rs 's/reply\(503/reply(500/' "a busy table looks like a crash"
try src/orders.rs 's/"currency"/"money"/' "a field has a new name"
try src/orders.rs 's/, 99\)/, 999)/' "a customer can order 999 pieces"
```
:::

```bash
chmod +x break.sh
./break.sh
```

পাঁচটি ভুল ধরা পড়ে। শেষটি পড়ে না: কোনো test কখনো 100টি জিনিস order করে না। এখন সেটি লিখুন, পাশের মানটিসহ:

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

::: rust
```bash
cat >> tests/orders.rs <<'EOF'

#[tokio::test]
async fn quantity_limit_is_99() {
    let stored = mock!(Client::put_item).then_output(|| PutItemOutput::builder().build());
    let dynamodb = mock_client!(aws_sdk_dynamodb, [&stored]);
    for (quantity, status) in [(99, 201), (100, 400)] {
        let body = json!({ "items": [{ "price": 1, "quantity": quantity }] }).to_string();
        let result = handler(&dynamodb, "test-table", &json!({ "body": body })).await.unwrap();
        assert_eq!(result["statusCode"], status);
    }
}
EOF
```

Script-টি আবার চালান:

```bash
./break.sh
```
:::

এখন ছয়টিই ধরা পড়ে। **Mutation testing**-এর tool শত শত ছোট পরিবর্তন দিয়ে এ কাজ নিজে থেকেই করে। AI tool-এর লেখা test যাচাইয়ের সৎ উপায়ও এটি: সেগুলো প্রায়ই code যা করে তা-ই আবার বলে, ভুলসহ।

- [ ] ছয়টি ভুল, ছয়বার ব্যর্থ test
- [ ] ষষ্ঠ ভুলটি সম্পর্কে coverage কী বলত, বলতে পারেন

## লেভেল 7: Test-গুলো ক্রমে সাজান

**লক্ষ্য:** pipeline-এর জন্য একটি command, আর পুরো service একটি template-এ।

### ধাপ 7.1: দ্রুত test আগে

এটি `test.sh` নামে সেভ করুন:

```bash
#!/bin/bash
set -e
./unit.sh
echo "Unit tests passed"
./build.sh
aws lambda update-function-code --function-name dva-lab-orders \
  --zip-file fileb://dist/orders.zip --query LastUpdateStatus
aws lambda wait function-updated-v2 --function-name dva-lab-orders
./integration.sh
echo "Integration tests passed"
```

```bash
chmod +x test.sh
./test.sh
echo "Exit code: $?"
```

`set -e` প্রথম ব্যর্থতাতেই থামে, তাই ভাঙা code কখনো AWS-এ পৌঁছায় না। Pipeline শুধু **exit code** দেখে: 0 মানে এগোও, অন্য কিছু মানে থামো।

### ধাপ 7.2: Service-টি একটি template-এ

এটি `template.yaml` নামে সেভ করুন:

```yaml
AWSTemplateFormatVersion: "2010-09-09"
Transform: AWS::Serverless-2016-10-31
Description: DVA lab - a tested order service

Parameters:
  Runtime:
    Type: String

Resources:
  OrdersTable:
    Type: AWS::Serverless::SimpleTable

  Orders:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri: dist/orders.zip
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
```

Settings load করুন, আর template-এ ভুল আছে কি না দেখুন:

```bash
source lab.env
sam validate --lint --region "$AWS_REGION"
```

Stack deploy করুন:

```bash
sam deploy --stack-name dva-lab-testing --region "$AWS_REGION" --resolve-s3 \
  --capabilities CAPABILITY_IAM --no-confirm-changeset \
  --parameter-overrides "Runtime=$RUNTIME"
```

নতুন function-টি call করুন:

```bash
sam remote invoke Orders --stack-name dva-lab-testing --region "$AWS_REGION" \
  --event-file event.json
```

| Command | কোথায় চলে | কার permission-এ |
| --- | --- | --- |
| `sam local invoke` | আপনার computer-এ container-এর ভেতরে (Docker বা Finch) | **আপনার** |
| `sam remote invoke` | AWS-এ | **Function-এর** role-এর |

আসল project-এ প্রতিটি branch-এর এমন নিজস্ব stack থাকতে পারে। তখন test একে অন্যকে বিরক্ত করে না, আর পরে stack মুছে ফেলেন।

- [ ] `test.sh` exit code 0 দিয়ে শেষ হয়
- [ ] লেভেল 4-এর না থাকা permission কোন command ধরতে পারত, বলতে পারেন

## কিছু ঠিকমতো না চললে

| যা দেখছেন | সম্ভাব্য কারণ | যা করবেন |
| --- | --- | --- |
| `No module named 'orders'` | pytest অন্যভাবে চালানো হয়েছে | ল্যাবের folder থেকে `python -m pytest` দিয়ে চালান |
| `You must specify a region` বা `Region is missing` | Setting load হয়নি | `source lab.env` |
| Stub অপ্রত্যাশিত call বা parameter জানায় | Test যা আশা করে, আপনার code অন্য কিছু পাঠায় | পার্থক্যটি পড়ুন: দুটির একটি ভুল |
| "Unit" test-এ credentials লাগে বা কয়েক সেকেন্ড লাগে | এটি AWS call করে | Handler চলার আগে client বদলে দিন |
| আলাদাভাবে পাস করে, একসঙ্গে ব্যর্থ হয় | Test-গুলো data বা state ভাগাভাগি করে | Stub reset করুন, প্রতিটি test-কে নিজের data দিন |
| Integration test মাঝে মাঝে ব্যর্থ হয় | নির্দিষ্ট সময়ের অপেক্ষা, বা eventually consistent read | সীমা দিয়ে বারবার দেখুন, বা strong consistency-তে পড়ুন |
| `sam local invoke`-এ চলে, AWS-এ মানা | Local-এ আপনার credentials ব্যবহার হয় | Deploy করা role দিয়ে পরীক্ষা করুন |
| Mock integration 500 দেয় | Request template-এ `statusCode` নেই, বা কোনো response মেলে না | Integration response-এর সঙ্গে মেলান |

## Clean up

`~/dva-testing-lab` folder থেকে এটি চালান। ল্যাব যা তৈরি করেছে, শুধু তা-ই মুছবে। কোনো লেভেল বাদ দিয়ে থাকলে তার "not found" message উপেক্ষা করুন।

```bash
source lab.env
sam delete --stack-name dva-lab-testing --region "$AWS_REGION" --no-prompts
aws apigateway delete-rest-api --rest-api-id "$API_ID"
aws lambda delete-function --function-name dva-lab-orders
aws logs delete-log-group --log-group-name /aws/lambda/dva-lab-orders
aws logs describe-log-groups --log-group-name-prefix /aws/lambda/dva-lab-testing- \
  --query "logGroups[].[logGroupName]" --output text > groups.txt
while read -r group; do
  aws logs delete-log-group --log-group-name "$group"
done < groups.txt
aws iam delete-role-policy --role-name dva-lab-orders-role --policy-name orders
aws iam detach-role-policy --role-name dva-lab-orders-role \
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
aws iam delete-role --role-name dva-lab-orders-role
aws dynamodb delete-table --table-name dva-lab-test-orders --query TableDescription.TableName
```

এবার যাচাই করুন, কিছু বাকি নেই:

```bash
aws lambda list-functions \
  --query "Functions[?starts_with(FunctionName, 'dva-lab')].FunctionName"
aws iam list-roles --query "Roles[?starts_with(RoleName, 'dva-lab')].RoleName"
aws dynamodb list-tables --query "TableNames[?starts_with(@, 'dva-lab')]"
aws apigateway get-rest-apis --query "items[?starts_with(name, 'dva-lab')].name"
aws logs describe-log-groups --log-group-name-prefix /aws/lambda/dva-lab \
  --query "logGroups[].logGroupName"
rm -f lab.env groups.txt
```

পাঁচটিই খালি আসার কথা, যদি না অন্য ল্যাবের resource থেকে থাকে। SAM deployment-এর জন্য নিজের একটি bucket রাখে, নাম `aws-sam-cli-managed-default…`। অন্য কোথাও SAM ব্যবহার করলে সেটি রেখে দিন।

- [ ] ল্যাবের কোনো function, role, table, API বা log group বাকি নেই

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
- [Testing with the AWS SDK for Rust](https://docs.aws.amazon.com/sdk-for-rust/latest/dg/testing.html)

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
