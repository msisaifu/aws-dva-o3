# Testing lab: from zero to advanced

**Domains:** Testing and Deployment, Development with AWS Services, Troubleshooting and Optimization

In this lab you write tests for a small order service, and then you attack them. You break your own code on purpose and see which tests notice. You find a mistake that only a realistic event reveals, and another one that only a test in AWS can find. The code comes in **Python, Node.js and Rust**: choose the one you like.

```flow
**Levels 1 to 2:** test a rule, and a function without AWS
**Level 3:** a realistic event, and a surprise
**Level 4:** a test in AWS, and what all the others missed
**Level 5:** a contract, and an API without a backend
**Levels 6 to 7:** break your code six times, then put the tests in order
```

## Objectives

- [ ] Separate a rule from the AWS calls, and test it at its limits
- [ ] Replace DynamoDB by a stub, and simulate an error
- [ ] Generate a sample event with the SAM CLI
- [ ] Write an integration test that cleans up after itself
- [ ] Give client developers a mock integration that matches the contract
- [ ] Measure whether your tests notice mistakes

## Level 0: Get ready

### What you need

- An AWS account that you use for learning, never one that runs real systems
- An IAM identity that may manage Lambda, IAM roles, DynamoDB, API Gateway and logs. Don't use the root user.
- AWS CLI version 2, the [AWS SAM CLI](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html), `zip`, and a terminal running bash or zsh. On Windows, use WSL.

> **Choose your language** with the tabs on any code block: Python, Node.js or Rust. The code changes, and the AWS commands stay the same. Stay with one language until the end.

::: python
You need Python 3.13 or later.
:::

::: node
You need Node.js 22 or later. The test runner is built in.
:::

::: rust
Install [Rust](https://www.rust-lang.org/tools/install) and [Cargo Lambda](https://www.cargo-lambda.info/guide/installation.html). Check both with `cargo lambda --version`.
:::

> **Cost:** The tests on your computer cost nothing. The few requests in Levels 4 to 7 fit in the free tier or cost a fraction of a cent. Nothing here costs money while it stands still.

### Step 0.1: Make a folder and a settings file

```bash
mkdir -p ~/dva-testing-lab
cd ~/dva-testing-lab
mkdir -p tests contract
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

> **Each time you open a new terminal**, run `cd ~/dva-testing-lab` and then `source lab.env`.

### Step 0.2: Install the test tools

They stay on your computer and never go into the function's package.

::: python
Make a virtual environment:

```bash
python3 -m venv .venv
```

Install the tools in it:

```bash
.venv/bin/pip install --quiet boto3 pytest
```

Save this as `tests/conftest.py`. pytest reads it once, before the tests start:

```python
import os

os.environ.setdefault("AWS_DEFAULT_REGION", os.environ.get("AWS_REGION", "ap-southeast-1"))
os.environ.setdefault("TABLE", "test-table")
```

Save this as `unit.sh`:

```bash
#!/bin/bash
export PYTHONDONTWRITEBYTECODE=1
exec .venv/bin/python -m pytest -q tests --ignore tests/test_deployed.py
```

The `PYTHONDONTWRITEBYTECODE` setting turns off Python's cache of compiled files. In Level 6, files change several times a second, and the cache wouldn't notice.
:::

::: node
Make a `package.json`:

```bash
npm init -y > /dev/null
```

Install the tools:

```bash
npm install --silent --save-dev @aws-sdk/client-dynamodb @aws-sdk/client-lambda aws-sdk-client-mock
```

Save this as `unit.sh`:

```bash
#!/bin/bash
export TABLE=test-table
exec node --test --test-reporter=spec tests/*.test.mjs
```
:::

::: rust
Save this as `Cargo.toml`. Tools that only the tests need are under `dev-dependencies`:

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

Save this as `unit.sh`:

```bash
#!/bin/bash
exec cargo test --quiet
```
:::

- [ ] The command shows the account and identity you expect

## Level 1: Test the rule

**Goal:** see that passing tests can be worthless.

The shop's rule: **orders of AU$100 or more get 10% off**. All amounts are in cents, because whole numbers don't have rounding surprises.

### Step 1.1: The rule in a file of its own

::: python
Save this as `price.py`:

```python
DISCOUNT_FROM = 10_000


def total(items):
    """Add up the items, in cents. Orders of AU$100 or more get 10% off."""
    amount = sum(item["price"] * item["quantity"] for item in items)
    return amount * 90 // 100 if amount >= DISCOUNT_FROM else amount
```

Save this as `tests/test_price.py`:

```python
from price import total


def test_small_order_has_full_price():
    assert total([{"price": 2500, "quantity": 2}]) == 5000


def test_large_order_gets_discount():
    assert total([{"price": 5000, "quantity": 4}]) == 18000
```
:::

::: node
Save this as `price.mjs`:

```javascript
const DISCOUNT_FROM = 10_000;

/** Add up the items, in cents. Orders of AU$100 or more get 10% off. */
export const total = (items) => {
  const amount = items.reduce((sum, { price, quantity }) => sum + price * quantity, 0);
  return amount >= DISCOUNT_FROM ? Math.floor((amount * 90) / 100) : amount;
};
```

Save this as `tests/price.test.mjs`:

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
Save this as `src/lib.rs`:

```rust
pub mod price;
```

Save this as `src/price.rs`:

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

Save this as `tests/price.rs`:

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

Both tests pass, and they run every line. Coverage would say 100%.

### Step 1.2: Break the rule

Change `>=` to `>`. An order of exactly AU$100 now pays the full price:

::: python
```bash
perl -pi -e 's/>= DISCOUNT_FROM/> DISCOUNT_FROM/' price.py
```

Run the tests:

```bash
./unit.sh
```
:::

::: node
```bash
perl -pi -e 's/>= DISCOUNT_FROM/> DISCOUNT_FROM/' price.mjs
```

Run the tests:

```bash
./unit.sh
```
:::

::: rust
```bash
perl -pi -e 's/>= DISCOUNT_FROM/> DISCOUNT_FROM/' src/price.rs
```

Run the tests:

```bash
./unit.sh
```
:::

**Still green.** The code is wrong, and no test noticed. The tests try AU$50 and AU$200, but nothing close to the limit.

### Step 1.3: Test the limit

Add two tests, one on each side of the limit:

::: python
```bash
cat >> tests/test_price.py <<'EOF'


def test_discount_starts_at_exactly_100_dollars():
    assert total([{"price": 10_000, "quantity": 1}]) == 9000


def test_one_cent_less_has_full_price():
    assert total([{"price": 9999, "quantity": 1}]) == 9999
EOF
```

Run the tests:

```bash
./unit.sh
```

Correct the rule:

```bash
perl -pi -e 's/> DISCOUNT_FROM/>= DISCOUNT_FROM/' price.py
```

Run the tests again:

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

Run the tests:

```bash
./unit.sh
```

Correct the rule:

```bash
perl -pi -e 's/> DISCOUNT_FROM/>= DISCOUNT_FROM/' price.mjs
```

Run the tests again:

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

Run the tests:

```bash
./unit.sh
```

Correct the rule:

```bash
perl -pi -e 's/> DISCOUNT_FROM/>= DISCOUNT_FROM/' src/price.rs
```

Run the tests again:

```bash
./unit.sh
```
:::

The first run fails and shows 10000 instead of 9000. After the correction, everything passes. Now you know that this test is worth something, because **you have seen it fail**.

- [ ] A wrong rule passed two tests, and the third one caught it

> **For the exam:** coverage shows which lines ran, not whether a mistake would be noticed. To check generated tests, change the code on purpose.

## Level 2: A function without AWS

**Goal:** test the whole handler in milliseconds, including an error that you can't order from AWS.

### Step 2.1: Write the function

It reads the body of an API request, checks it, works out the price and stores the order.

::: python
Save this as `body.py`:

```python
import json


def read(event):
    return json.loads(event["body"])
```

Save this as `orders.py`:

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
Save this as `body.mjs`:

```javascript
export const read = ({ body }) => JSON.parse(body);
```

Save this as `orders.mjs`:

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
Save this as `src/lib.rs`:

```rust
pub mod body;
pub mod orders;
pub mod price;
```

Save this as `src/body.rs`:

```rust
use serde_json::Value;

pub fn read(event: &Value) -> Option<Value> {
    serde_json::from_str(event["body"].as_str()?).ok()
}
```

Save this as `src/orders.rs`:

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

Save this as `src/bin/orders.rs`:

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

### Step 2.2: Test it with a stand-in

The tests replace DynamoDB. No request leaves your computer, and you don't even need credentials.

::: python
`Stubber` is part of botocore. It also checks that your call has the parameters you expect.

Save this as `tests/test_orders.py`:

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
Save this as `tests/orders.test.mjs`:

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
Save this as `tests/orders.rs`:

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

The third test is the reason for stand-ins. You can't ask DynamoDB to be busy at 10 o'clock, but a stub is busy whenever you like.

- [ ] A test for success, for bad input and for a busy table

## Level 3: A realistic event

**Goal:** stop inventing events.

You wrote the events in Level 2 yourself, so they look the way you *think* that events look. Let the SAM CLI generate one:

```bash
sam local generate-event apigateway aws-proxy --method POST --path orders \
  --body '{"items": [{"price": 2500, "quantity": 2}]}' > event.json
```

Look at its first lines:

```bash
head -6 event.json
```

Now a test that uses it:

::: python
Save this as `tests/test_event.py`:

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
Save this as `tests/event.test.mjs`:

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
Save this as `tests/event.rs`:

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

It fails with a 400. Look at the event again: `isBase64Encoded` is `true`, and the body is **Base64**. API Gateway can send bodies like that, for example when binary media types are turned on. Your own events would never have told you. Correct the function:

::: python
Save this as `body.py`:

```python
import base64
import json


def read(event):
    body = event["body"]
    return json.loads(base64.b64decode(body) if event.get("isBase64Encoded") else body)
```
:::

::: node
Save this as `body.mjs`:

```javascript
export const read = ({ body, isBase64Encoded }) =>
  JSON.parse(isBase64Encoded ? Buffer.from(body, "base64").toString() : body);
```
:::

::: rust
Save this as `src/body.rs`:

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

- [ ] A generated event found a mistake that all your own events had missed

## Level 4: A test in AWS

**Goal:** find the mistake that no test on your computer can find.

### Step 4.1: Deploy

::: python
Save this as `build.sh`. The `tests` folder stays at home:

```bash
#!/bin/bash
set -e
rm -rf dist
mkdir dist
zip -q dist/orders.zip orders.py body.py price.py
```
:::

::: node
Save this as `build.sh`. The `tests` folder stays at home:

```bash
#!/bin/bash
set -e
rm -rf dist
mkdir dist
zip -q dist/orders.zip orders.mjs body.mjs price.mjs
```
:::

::: rust
Save this as `build.sh`:

```bash
#!/bin/bash
set -e
cargo lambda build --release --arm64 --output-format zip
rm -rf dist
mkdir dist
cp target/lambda/orders/bootstrap.zip dist/orders.zip
```

The first build takes a few minutes, and later ones are quick.
:::

Save this as `create-function.sh`:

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

Allow the scripts to run:

```bash
chmod +x build.sh create-function.sh
```

Create the table:

```bash
aws dynamodb create-table --table-name dva-lab-test-orders \
  --attribute-definitions AttributeName=id,AttributeType=S \
  --key-schema AttributeName=id,KeyType=HASH \
  --billing-mode PAY_PER_REQUEST --query TableDescription.TableName
```

Wait until it is ready:

```bash
aws dynamodb wait table-exists --table-name dva-lab-test-orders
```

Package the code:

```bash
./build.sh
```

Create the function:

```bash
./create-function.sh orders "TABLE=dva-lab-test-orders"
```

### Step 4.2: Write the integration test

It calls the **deployed** function, then looks into the **real** table, and deletes its order at the end, even if a check fails.

::: python
Save this as `tests/test_deployed.py`:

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

Save this as `integration.sh`:

```bash
#!/bin/bash
export PYTHONDONTWRITEBYTECODE=1
exec .venv/bin/python -m pytest -q tests/test_deployed.py
```
:::

::: node
Save this as `tests/deployed.mjs`:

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

Save this as `integration.sh`:

```bash
#!/bin/bash
exec node --test --test-reporter=spec tests/deployed.mjs
```
:::

::: rust
`#[ignore]` keeps this test out of `unit.sh`.

Save this as `tests/deployed.rs`:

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

Save this as `integration.sh`:

```bash
#!/bin/bash
exec cargo test --quiet --test deployed -- --ignored
```
:::

Run the unit tests:

```bash
chmod +x integration.sh
./unit.sh
```

Run the integration test:

```bash
./integration.sh
```

All unit tests pass, and the integration test **fails**: the function's role isn't allowed to call `dynamodb:PutItem`. A stub doesn't know IAM. `sam local invoke` wouldn't have found it either, because it uses **your** credentials.

Write a policy that allows one action on this one table:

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

Attach it to the role, and give IAM a few seconds to apply it:

```bash
aws iam put-role-policy --role-name dva-lab-orders-role \
  --policy-name orders --policy-document file://orders-policy.json
sleep 15
```

Run the integration test again:

```bash
./integration.sh
```

Count the items in the table:

```bash
aws dynamodb scan --table-name dva-lab-test-orders --select COUNT --query Count
```

It passes, and the table is empty again. If a test has to wait for something, such as a message in a queue, let it **ask again and again** until a time limit, instead of sleeping for a fixed time.

- [ ] Only the test in AWS found the missing permission

> **For the exam:** unit tests check logic, and integration tests check permissions, configuration and the connections between services.

## Level 5: A contract, and an API without a backend

**Goal:** let client developers start today.

### Step 5.1: Write down the promise

Save this as `contract/order.json`:

```json
{ "orderId": "3f0c2a52-6c0b-4a53-9a5e-0d9d5a3f7b11", "total": 9000, "currency": "AUD" }
```

This example is the **contract**: three fields with these names and these types. A test makes sure that the function keeps the promise:

::: python
Save this as `tests/test_contract.py`:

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
Save this as `tests/contract.test.mjs`:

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
Save this as `tests/contract.rs`:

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

### Step 5.2: Answer without a backend

A **mock integration** returns the same example from API Gateway itself. No function runs.

Create the API, and keep its ID and address in `lab.env`:

```bash
API_ID=$(aws apigateway create-rest-api --name dva-lab-testing \
  --endpoint-configuration types=REGIONAL --query id --output text)
echo "export API_ID=$API_ID" >> lab.env
echo "export API_URL=https://${API_ID}.execute-api.${AWS_REGION}.amazonaws.com" >> lab.env
source lab.env
```

Find the ID of the root path, `/`:

```bash
ROOT_ID=$(aws apigateway get-resources --rest-api-id "$API_ID" \
  --query "items[?path=='/'].id" --output text)
```

Create the path `/orders` below it:

```bash
ORDERS_ID=$(aws apigateway create-resource --rest-api-id "$API_ID" \
  --parent-id "$ROOT_ID" --path-part orders --query id --output text)
```

Add the `POST` method to it:

```bash
aws apigateway put-method --rest-api-id "$API_ID" --resource-id "$ORDERS_ID" \
  --http-method POST --authorization-type NONE --query httpMethod
```

Allow the status code 201:

```bash
aws apigateway put-method-response --rest-api-id "$API_ID" --resource-id "$ORDERS_ID" \
  --http-method POST --status-code 201 --query statusCode
```

Let API Gateway answer by itself:

```bash
aws apigateway put-integration --rest-api-id "$API_ID" --resource-id "$ORDERS_ID" \
  --http-method POST --type MOCK \
  --request-templates '{"application/json": "{\"statusCode\": 201}"}' --query type
```

Use the contract as the answer:

```bash
aws apigateway put-integration-response --rest-api-id "$API_ID" \
  --resource-id "$ORDERS_ID" --http-method POST --status-code 201 \
  --response-templates "application/json='$(cat contract/order.json)'" --query statusCode
```

Deploy the API:

```bash
aws apigateway create-deployment --rest-api-id "$API_ID" --stage-name mock --query id
sleep 5
```

Call it:

```bash
curl -s -X POST -H "Content-Type: application/json" -d '{}' "$API_URL/mock/orders"
```

You get the contract back. The client team can work with this address, and later you replace the integration by your function without changing the path. This works with a **REST API**. An HTTP API has no mock integration.

> This API is open to everybody until you delete it. It returns only the example, so nothing can leak.

- [ ] The same file feeds the test and the mock

## Level 6: Break your code six times

**Goal:** measure your tests.

This script makes one small mistake at a time, runs the unit tests and puts the file back.

::: python
Save this as `break.sh`:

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
Save this as `break.sh`:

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
Save this as `break.sh`:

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

Five mistakes are noticed. The last one isn't: no test ever orders 100 pieces. Write it now, together with its neighbour:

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

Run the script again:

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

Run the script again:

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

Run the script again:

```bash
./break.sh
```
:::

Now all six are noticed. Tools for **mutation testing** do this automatically with hundreds of small changes. It's also the honest check for tests that an AI tool wrote: they often repeat what the code does, including its mistakes.

- [ ] Six mistakes, six failing test runs
- [ ] You can say what coverage would have told you about the sixth one

## Level 7: Put the tests in order

**Goal:** one command for a pipeline, and the whole service in a template.

### Step 7.1: Fast tests first

Save this as `test.sh`:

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

`set -e` stops at the first failure, so broken code never reaches AWS. The **exit code** is all that a pipeline looks at: 0 means go on, and anything else means stop.

### Step 7.2: The service in a template

Save this as `template.yaml`:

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

Load the settings, and check the template for mistakes:

```bash
source lab.env
sam validate --lint --region "$AWS_REGION"
```

Deploy the stack:

```bash
sam deploy --stack-name dva-lab-testing --region "$AWS_REGION" --resolve-s3 \
  --capabilities CAPABILITY_IAM --no-confirm-changeset \
  --parameter-overrides "Runtime=$RUNTIME"
```

Call the new function:

```bash
sam remote invoke Orders --stack-name dva-lab-testing --region "$AWS_REGION" \
  --event-file event.json
```

| Command | Runs where | With whose permissions |
| --- | --- | --- |
| `sam local invoke` | In a container on your computer (Docker or Finch) | **Yours** |
| `sam remote invoke` | In AWS | The **function's** role |

In a real project, every branch can have a stack like this of its own. Tests then never disturb each other, and you delete the stack afterwards.

- [ ] `test.sh` ends with exit code 0
- [ ] You can say which command would have found the missing permission in Level 4

## When something goes wrong

| What you see | Likely cause | What to do |
| --- | --- | --- |
| `No module named 'orders'` | pytest was started in another way | Start it with `python -m pytest` from the lab's folder |
| `You must specify a region` or `Region is missing` | The settings aren't loaded | `source lab.env` |
| A stub reports an unexpected call or parameter | Your code sends something else than the test expects | Read the difference: one of the two is wrong |
| A "unit" test needs credentials or takes seconds | It calls AWS | Replace the client before the handler runs |
| Tests pass alone and fail together | They share data or state | Reset the stub, and give each test its own data |
| An integration test fails now and then | A fixed wait, or an eventually consistent read | Poll with a limit, or read with strong consistency |
| Works with `sam local invoke`, denied in AWS | Local runs use your credentials | Test with the deployed role |
| The mock integration returns 500 | The request template has no `statusCode`, or no response fits it | Compare it with the integration response |

## Clean up

Run this from the `~/dva-testing-lab` folder. It deletes only what the lab created. If you skipped a level, ignore the "not found" messages for it.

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

Now check that nothing is left:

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

All five should come back empty, unless you still have resources from another lab. SAM keeps its own bucket for deployments, called `aws-sam-cli-managed-default…`. Leave it if you use SAM elsewhere.

- [ ] No lab function, role, table, API or log group is left

## Flashcards

- What does coverage tell you? :: Which lines ran. Not whether a mistake would be noticed.
- How do you check a test? :: Break the code on purpose. The test must fail.
- Where do most mistakes with numbers hide? :: At the limits. Test the limit and its neighbour.
- What is a stub good for? :: One call, and errors that you can't cause, such as throttling.
- What can't a stub find? :: Missing permissions and wrong configuration.
- How do you get a sample event with the right shape? :: `sam local generate-event`
- What does `isBase64Encoded` mean? :: The body in the event is Base64 and must be decoded first.
- Whose credentials does `sam local invoke` use? :: Yours, not the function's role.
- Which command runs the deployed function with an event? :: `sam remote invoke`
- How do client developers start before the backend exists? :: With a mock integration in a REST API.
- How should a test wait for something? :: Ask repeatedly until a time limit. No fixed sleep.
- How does a pipeline know that a test failed? :: The command's exit code isn't 0.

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

A function passes all its unit tests, and it works with `sam local invoke`. In AWS, it fails with `AccessDeniedException` on a DynamoDB call.

Which test would have found the problem before the release?

- A. A unit test with a stub that returns `AccessDeniedException`
- B. A test that calls the function in a deployed test stack
- C. More runs of `sam local invoke` with different events
- D. A coverage report

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Only the deployed function uses its own role. A stub shows how the code reacts to the error, not whether the error will happen. A local run uses the developer's credentials, whatever the event. Coverage says nothing about permissions.

</details>

## Question 2

**Domain:** Testing and Deployment
**Topic:** Sample events

A developer needs a realistic Amazon S3 event to test a Lambda function on a computer. The bucket doesn't exist yet.

What is the EASIEST way?

- A. Create the bucket, upload a file and copy the event from the logs
- B. Write the event from memory
- C. Run `sam local generate-event s3 put`
- D. Use AWS CloudTrail to record an event

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The SAM CLI creates events with the right structure for many services, without any resource. Creating a bucket works but takes longer. Events from memory miss details. CloudTrail records API calls, in a different format.

</details>

## Question 3

**Domain:** Testing and Deployment
**Topic:** Simulating errors

A developer must check that a function returns a 503 when Amazon DynamoDB throttles a request.

Which approach is the MOST reliable?

- A. Stub the SDK client so that it returns the throttling error
- B. Send thousands of requests to a table in the test account
- C. Remove the function's permission for the table
- D. Set the function's timeout to 1 second

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The stub returns exactly this error in every run, quickly and without cost. A load test may or may not cause throttling, and it costs money. A missing permission and a timeout are different errors, which take other paths through the code.

</details>

## Question 4

**Domain:** Development with AWS Services
**Topic:** Encoded request bodies

A Lambda function behind an API Gateway REST API reads JSON from the request body. After binary media types are turned on for the API, the function fails to read the JSON for some requests.

What should the developer do?

- A. Raise the function's memory
- B. Decode the body when `isBase64Encoded` is `true`
- C. Turn on caching for the stage
- D. Ask clients to send XML

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** For matching media types, API Gateway passes the body as Base64 and says so in the event. Memory and caching don't change the format. XML would arrive in the same encoding.

</details>

## Question 5

**Domain:** Testing and Deployment
**Topic:** Judging generated tests

An AI tool wrote 60 unit tests for a pricing module. All pass, and coverage is 97%. A week later, customers with an order of exactly AU$100 get no discount.

Which TWO steps would have revealed the mistake? (Select TWO.)

- A. Run the 60 tests on a faster computer
- B. Raise coverage to 100%
- C. Add tests at the limit and directly next to it, based on the requirement
- D. Run the tests in a second Region
- E. Change the comparison on purpose, and see whether any test fails

<details>
<summary>Answer</summary>

**Answer:** C, E

**Explanation:** The mistake sits at the limit, and only a test there can see it. A deliberate change shows that no such test exists. Coverage only says that a line ran, not that its limit was checked, so 100% wouldn't help, and neither would another computer or Region.

</details>
