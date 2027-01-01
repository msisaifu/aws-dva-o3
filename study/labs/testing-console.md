# Testing lab in the AWS console

**Domains:** Testing and Deployment, Development with AWS Services, Troubleshooting and Optimization

This is the console version of the testing lab. You test a small order service, first without AWS and then inside it. You break your own code on purpose and see which tests notice. A ready-made event in the Lambda console reveals one mistake, and only a test in AWS reveals another. You need nothing but a browser, and the important screens are shown in real screenshots. **Every level starts with the theory, then you do it.** All the code is in **Python and Node.js**.

```flow
**Levels 1 to 2:** test a rule, and a function without AWS
**Level 3:** a realistic event from the Lambda console, and a surprise
**Level 4:** a test in AWS, and what all the others missed
**Level 5:** a contract, and an API without a backend
**Levels 6 to 7:** break your code six times, then put the tests in order
```

The levels have the same numbers and topics as in the [CLI version](testing.html). Doing both is good practice, but clean up one before you start the other, because they use the same names. Every level ends with a checklist, which is a good place to stop.

## Objectives

- [ ] Separate a rule from the AWS calls, and test it at its limits
- [ ] Replace DynamoDB by a stub, and simulate an error
- [ ] Use an event template, and share a test event with your team
- [ ] Write an integration test that cleans up after itself
- [ ] Give client developers a mock integration that matches the contract
- [ ] Measure whether your tests notice mistakes

## Level 0: Get ready

### What you need

- An AWS account that you use for learning, never one that runs real systems
- An IAM identity that can manage Lambda, IAM roles, DynamoDB, API Gateway, S3, CloudFormation and logs. Don't use the root user.
- A web browser. The tests run in **AWS CloudShell**, a terminal inside the console with Python and Node.js already installed.

New to Lambda? Do the [Lambda console lab](lambda-console.html) first.

> **Choose your language** with the tabs on any code block: Python or Node.js. Stay with it until the end.

> **Cost:** CloudShell and the unit tests are free. The few requests in Levels 3 to 7 fit in the free tier or cost a fraction of a cent. Nothing here costs money while it stands still.

### Step 0.1: Choose your Region

1. Sign in to the AWS console, open the Region menu at the top right, and choose **Asia Pacific (Singapore)**, `ap-southeast-1`.

The screenshots were taken in December 2026. AWS changes the console often, so a button may have moved. In the pictures and the text, `111122223333` stands for your account number. **Replace it with your own.**

### Step 0.2: Prepare CloudShell

1. Choose the CloudShell icon at the top of the page, and wait for the prompt.
2. Paste these blocks one at a time, and press **Enter**. When CloudShell asks about pasting several lines, choose **Paste**.

::: python
```bash
mkdir -p ~/dva-testing-lab/tests ~/dva-testing-lab/contract
cd ~/dva-testing-lab
```

Install the test tools:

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

Install the test tools:

```bash
npm init -y > /dev/null
npm install --silent --save-dev @aws-sdk/client-dynamodb @aws-sdk/client-lambda aws-sdk-client-mock
```
:::

3. Paste this block too. It makes a command that runs all unit tests:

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

A block that starts with `cat > name` writes everything up to `EOF` into a file. All the files of this lab are made that way.

> **CloudShell sleeps after about 20 minutes without input.** Your files stay. When you come back, run `cd ~/dva-testing-lab` first.

- [ ] The prompt shows the folder `dva-testing-lab`

## Level 1: Test the rule

**Goal:** see that passing tests can be worthless.

### Theory: Unit tests and coverage

A **unit test** checks one small piece of code without anything around it. It runs in milliseconds, so you can have hundreds. Rules with numbers are ideal for it, when they are in a file of their own and not between AWS calls.

**Coverage** tells you which lines ran during the tests. It doesn't tell you whether a mistake would be noticed.

The shop's rule: **orders of AU$100 or more get 10% off**. All amounts are in cents, because whole numbers don't have rounding surprises.

### Step 1.1: The rule in a file of its own

::: python
Write the rule:

```bash
cat > price.py <<'EOF'
DISCOUNT_FROM = 10_000


def total(items):
    """Add up the items, in cents. Orders of AU$100 or more get 10% off."""
    amount = sum(item["price"] * item["quantity"] for item in items)
    return amount * 90 // 100 if amount >= DISCOUNT_FROM else amount
EOF
```

Write two tests:

```bash
cat > tests/test_price.py <<'EOF'
from price import total


def test_small_order_has_full_price():
    assert total([{"price": 2500, "quantity": 2}]) == 5000


def test_large_order_gets_discount():
    assert total([{"price": 5000, "quantity": 4}]) == 18000
EOF
```

Run the tests:

```bash
./unit.sh
```
:::

::: node
Write the rule:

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

Write two tests:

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

Run the tests:

```bash
./unit.sh
```
:::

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
:::

This run fails and shows 10000 instead of 9000. Correct the rule:

::: python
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
perl -pi -e 's/> DISCOUNT_FROM/>= DISCOUNT_FROM/' price.mjs
```

Run the tests again:

```bash
./unit.sh
```
:::

Now everything passes, and you know that the new test is worth something, because **you have seen it fail**.

- [ ] A wrong rule passed two tests, and the third one caught it

> **Exam link:** high coverage isn't proof of good tests. Test the values right at a limit, and one step beside it.

## Level 2: A function without AWS

**Goal:** test the whole handler in milliseconds, including an error that you can't order from AWS.

### Theory: Stubs and mocks

A **stub** or **mock** takes the place of a real service. Your code calls DynamoDB as usual, but the request never leaves the computer, and your test decides on the answer.

- The tests are fast, cost nothing and need no credentials.
- You can simulate rare errors, such as a busy table.
- They **can't** find a missing permission or a wrong table name. The stand-in always agrees.

### Step 2.1: Write the function

It reads the body of an API request, checks it, works out the price and stores the order.

::: python
First a small file that reads the body:

```bash
cat > body.py <<'EOF'
import json


def read(event):
    return json.loads(event["body"])
EOF
```

Then the function:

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
First a small file that reads the body:

```bash
cat > body.mjs <<'EOF'
export const read = ({ body }) => JSON.parse(body);
EOF
```

Then the function:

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

### Step 2.2: Test it with a stand-in

::: python
`Stubber` is part of botocore. It also checks that your call has the parameters you expect.

Write three tests:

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

Run the tests:

```bash
./unit.sh
```
:::

::: node
`aws-sdk-client-mock` takes the place of the DynamoDB client, and remembers every call.

Write three tests:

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

Run the tests:

```bash
./unit.sh
```
:::

The test for the busy table is the reason for stand-ins. You can't ask DynamoDB to be busy at 10 o'clock, but a stub is busy whenever you like.

- [ ] A test for success, for bad input and for a busy table

> **Exam link:** "test the error handling without calling AWS" means a mock or stub of the SDK client.

## Level 3: A realistic event

**Goal:** stop inventing events.

### Theory: Test events in the Lambda console

You wrote the events in Level 2 yourself, so they look the way you *think* that events look. The Lambda console has **templates** with the real structure for many services. On a computer, `sam local generate-event` does the same.

A saved test event is **private** or **shareable**. A private one is visible only to you. A shareable one can be used by everybody in the account who has the permission. Lambda keeps it as a schema in Amazon EventBridge.

### Step 3.1: Create the function

1. In **IAM**, create a role for **AWS service**, **Lambda**. Attach `AWSLambdaBasicExecutionRole`, and name it `dva-lab-orders-role`.

::: python
2. In **Lambda**, create the function `dva-lab-orders` with the runtime **Python 3.13** and the architecture **arm64**. Turn on **Custom execution role**, and choose `dva-lab-orders-role`.
:::

::: node
2. In **Lambda**, create the function `dva-lab-orders` with the runtime **Node.js 24.x** and the architecture **arm64**. Turn on **Custom execution role**, and choose `dva-lab-orders-role`.
:::

3. On the tab **Code**, scroll to **Runtime settings**, choose **Edit**, and change the handler to `orders.handler`.
4. Under **Configuration**, **General configuration**, set the memory to 256 MB and the timeout to 30 seconds. Under **Environment variables**, add `TABLE` with the value `dva-lab-test-orders`.

### Step 3.2: Deploy your code

In CloudShell, make a script that packs the function and sends it to Lambda. The folder `tests` isn't part of the package:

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

Run it:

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

Run it:

```bash
./deploy.sh
```
:::

### Step 3.3: Use a template

1. In the function, open the tab **Test**. Enter the event name `api-order`.
2. Choose **Shareable**.
3. Under **Template**, choose **API Gateway AWS Proxy**.

![A shareable event with the real structure of an API Gateway request.](images/testing/event-template.webp)

4. Look at the event. `isBase64Encoded` is `true`, and `body` isn't readable text. Replace the value of `body` with this one:

```text
eyJpdGVtcyI6IFt7InByaWNlIjogMjUwMCwgInF1YW50aXR5IjogMn1dfQ==
```

It is **Base64**, and it stands for `{"items": [{"price": 2500, "quantity": 2}]}`.

5. Choose **Save**, then **Test**. The function refuses a correct order with the status code `400` and `InvalidItems`.

API Gateway can send bodies like this, for example when binary media types are turned on. Your own events would never have told you.

### Step 3.4: A test first, then the correction

Keep the event as a file, and write a test that fails for the same reason:

::: python
The event:

```bash
cat > event.json <<'EOF'
{
  "isBase64Encoded": true,
  "body": "eyJpdGVtcyI6IFt7InByaWNlIjogMjUwMCwgInF1YW50aXR5IjogMn1dfQ=="
}
EOF
```

The test:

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

Run the tests:

```bash
./unit.sh
```
:::

::: node
The event:

```bash
cat > event.json <<'EOF'
{
  "isBase64Encoded": true,
  "body": "eyJpdGVtcyI6IFt7InByaWNlIjogMjUwMCwgInF1YW50aXR5IjogMn1dfQ=="
}
EOF
```

The test:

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

Run the tests:

```bash
./unit.sh
```
:::

One test fails. Now correct the function, and deploy it:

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

Run the tests, and deploy if they pass:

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

Run the tests, and deploy if they pass:

```bash
./unit.sh && ./deploy.sh
```
:::

Back in the Lambda console, choose **Test** again. The 400 is gone. But now the function **crashes**, although every unit test passes. Level 4 explains why.

- [ ] A template found a mistake that all your own events had missed
- [ ] You can say who can use a shareable test event

> **Exam link:** "the team wants to use the same test event in the console" means a **shareable** test event. The other developers also need permission to read it from EventBridge.

## Level 4: A test in AWS

**Goal:** find the mistake that no test on a computer can find.

### Theory: Integration tests

An **integration test** calls the deployed function and looks at the real result. It is slower, but it checks what stand-ins can't: **permissions, configuration and the connections between services**.

Good habits:

- It creates its own data, and deletes it at the end, even if a check fails.
- It runs in a test environment, never against real customers' data.
- If something takes time, such as a message in a queue, it **asks again and again** until a time limit. A fixed wait is too short on some days and too long on all others.

### Step 4.1: Create the table

In **DynamoDB**, choose **Create table**. Enter the name `dva-lab-test-orders` and the partition key `id` of the type **String**. Keep the default settings, and create it.

### Step 4.2: Write the integration test

::: python
Write the test:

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

Write a script that runs it:

```bash
cat > integration.sh <<'EOF'
#!/bin/bash
export PYTHONDONTWRITEBYTECODE=1
exec .venv/bin/python -m pytest -q tests/test_deployed.py
EOF
chmod +x integration.sh
```

Run the script:

```bash
./integration.sh
```
:::

::: node
Write the test:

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

Write a script that runs it:

```bash
cat > integration.sh <<'EOF'
#!/bin/bash
exec node --test --test-reporter=spec tests/deployed.mjs
EOF
chmod +x integration.sh
```

Run the script:

```bash
./integration.sh
```
:::

It fails, and the message contains `AccessDeniedException` and `dynamodb:PutItem`. The function's role isn't allowed to write to the table. A stub doesn't know IAM. `sam local invoke` wouldn't have found it either, because it uses **your** credentials.

### Step 4.3: Add the permission

1. In IAM, open `dva-lab-orders-role`. Add this inline policy with the name `orders`:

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

2. Run the test again. **A new permission can take several minutes to reach DynamoDB**, so repeat it until it passes:

```bash
./integration.sh
```

3. In DynamoDB, open the table, and choose **Explore table items**. It is empty, because the test deleted its order.
4. In the Lambda console, run the event `api-order` once more. It returns `201`. This time an order stays in the table, because nobody cleans up after a test by hand.

- [ ] Only the test in AWS found the missing permission
- [ ] You can say what cleans up after the integration test

> **Exam link:** unit tests check logic. Integration tests check permissions, configuration and the connections between services.

## Level 5: A contract, and an API without a backend

**Goal:** let client developers start today.

### Theory: Contract and mock integration

A **contract** is a promise about the shape of an answer: which fields, with which names and types. When both sides test against the same contract, they can work at the same time.

A **mock integration** in API Gateway returns a fixed answer. No function runs. It exists only for **REST APIs** and WebSocket APIs, not for HTTP APIs.

### Step 5.1: Test the promise

::: python
Write the contract:

```bash
cat > contract/order.json <<'EOF'
{ "orderId": "3f0c2a52-6c0b-4a53-9a5e-0d9d5a3f7b11", "total": 9000, "currency": "AUD" }
EOF
```

Write a test that compares the answer with it:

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

Run the tests:

```bash
./unit.sh
```
:::

::: node
Write the contract:

```bash
cat > contract/order.json <<'EOF'
{ "orderId": "3f0c2a52-6c0b-4a53-9a5e-0d9d5a3f7b11", "total": 9000, "currency": "AUD" }
EOF
```

Write a test that compares the answer with it:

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

Run the tests:

```bash
./unit.sh
```
:::

If somebody renames `total`, this test fails before a client does.

### Step 5.2: Build the API

1. In **API Gateway**, choose **Create API**, then **Build** for **REST API** (not the private one). Name it `dva-lab-testing`, and create it.
2. Choose **Create resource**, enter `orders` as the resource name, and create it.
3. Select `/orders`, and choose **Create method**. Choose the method type **POST** and the integration type **Mock**, and create it.

![With Mock, API Gateway answers by itself.](images/testing/mock-type.webp)

4. Open the tab **Integration response**, and choose **Edit**. Open **Mapping templates**. The content type is `application/json`. Enter the contract as the **Template body**, and save:

```json
{
  "orderId": "3f0c2a52-6c0b-4a53-9a5e-0d9d5a3f7b11",
  "total": 9000,
  "currency": "AUD"
}
```

![The template is the answer that every client gets.](images/testing/mock-response.webp)

5. Open the tab **Test**, and choose the button **Test**:

![The contract comes back, and there is no function behind it.](images/testing/mock-test.webp)

The mock answers with the status 200, and your function with 201. To make them equal, add the status 201 to the **method response**, the **integration response** and the template of the **integration request**. The [CLI version](testing.html) does it that way.

### Step 5.3: Give it an address

1. Choose **Deploy API**, then **New stage**. Enter the stage name `mock`, and deploy.
2. The page **Stages** shows the **Invoke URL**. Try it in CloudShell. Replace `YOUR-INVOKE-URL`:

```bash
curl -s -X POST -H "Content-Type: application/json" -d '{}' "YOUR-INVOKE-URL/orders"
```

The client team can work with this address. Later you replace the integration by your function, without changing the path.

> This API is open to everybody until you delete it. It returns only the example, so nothing can leak.

- [ ] The same example feeds the test and the mock

> **Exam link:** "the front-end team needs the API before the backend is ready" means a **mock integration**.

## Level 6: Break your code six times

**Goal:** measure your tests.

### Theory: Mutation testing

In Level 1 you broke the code by hand to test a test. **Mutation testing** does this automatically: it makes one small mistake at a time, and runs all the tests. A mistake that nobody notices shows a gap.

It is also the honest check for tests that an AI tool wrote. They often repeat what the code does, including its mistakes.

### Step 6.1: Make six mistakes

This script makes one mistake, runs the unit tests, and puts the file back. Then it goes on with the next:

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

Run it:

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

Run it:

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

### Step 6.2: Close the gap

No test ever orders 100 pieces. Write it now, together with its neighbour:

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

- [ ] Six mistakes, six times `noticed`
- [ ] You can say what coverage would have told you about the sixth one

> **Exam link:** to check generated tests, change the code on purpose, and see whether they fail.

## Level 7: Put the tests in order

**Goal:** one command for a pipeline, and the whole service in a template.

### Theory: Fast tests first

Run the fast and cheap tests first, and the slow ones only if those pass. A pipeline looks at nothing but the **exit code**: 0 means go on, and anything else means stop.

| Command | Runs where | With whose permissions |
| --- | --- | --- |
| **Test** in the Lambda console | In AWS | The **function's** role |
| `sam remote invoke` | In AWS | The **function's** role |
| `sam local invoke` | In a container on your computer | **Yours** |

In a real project, every branch can have a **stack** of its own. Tests then never disturb each other, and you delete the stack afterwards.

### Step 7.1: One command for everything

Write the script:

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

Run it, and look at the exit code:

```bash
./test.sh
echo "Exit code: $?"
```

`set -e` stops at the first failure, so broken code never reaches AWS.

### Step 7.2: Upload the template

In **S3**, create a bucket in Singapore with a name that starts with `dva-lab-code-`, followed by a few random characters. Keep all the other settings. Then paste this into CloudShell:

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

Save your bucket's name in place of `YOUR-BUCKET`. This prints nothing:

```bash
BUCKET=YOUR-BUCKET
```

Upload the template:

```bash
aws s3 cp template.yaml "s3://$BUCKET/template.yaml"
```

Then upload the code:

```bash
aws s3 cp dist/orders.zip "s3://$BUCKET/orders.zip"
```

### Step 7.3: Create a role for CloudFormation

1. In IAM, create a role. Keep **AWS service**, choose **CloudFormation**, and select the use case **CloudFormation** below it. Name it `dva-lab-cfn-role`.
2. Add this inline policy with the name `build-testing`. It allows only names that start with `dva-lab-testing-`:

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

Delete this role as soon as the lab is finished.

### Step 7.4: Create the stack

1. Open this **quick create** link. Replace `YOUR-BUCKET` twice:

```text
https://ap-southeast-1.console.aws.amazon.com/cloudformation/home?region=ap-southeast-1#/stacks/create/review?templateURL=https://YOUR-BUCKET.s3.ap-southeast-1.amazonaws.com/template.yaml&stackName=dva-lab-testing-branch&param_CodeBucket=YOUR-BUCKET
```

::: python
2. The bucket is already filled in. Keep the runtime `python3.13`.
:::

::: node
2. The bucket is already filled in. Choose the runtime `nodejs24.x`.
:::

3. Under **Permissions**, select `dva-lab-cfn-role`. Read the boxes at the end, tick them, and choose **Create stack**.
4. When the stack is complete, copy the name of the function from the tab **Outputs**. Test it in Lambda with the content of `event.json`. It returns `201` at once, because the permission is in the template.

![The stack has its own table, function and role. Yours has the name `dva-lab-testing-branch`.](images/testing/stack.webp)

- [ ] `test.sh` ends with exit code 0
- [ ] The stack's function stores an order, and its role came from the template

> **Exam link:** "each feature branch needs a test environment of its own" means one stack for each branch, from the same template.

## When something goes wrong

| What you see | Likely cause | What to do |
| --- | --- | --- |
| `No such file or directory` in CloudShell | You are in another folder | `cd ~/dva-testing-lab` |
| The prompt shows `>` and nothing happens | A pasted block isn't complete | Press Ctrl+C, and paste the whole block again |
| `Runtime.ImportModuleError` or `Cannot find module` | The handler isn't `orders.handler` | Correct it under **Runtime settings** |
| A stub reports an unexpected call or parameter | Your code sends something else than the test expects | Read the difference: one of the two is wrong |
| A "unit" test takes seconds | It calls AWS | Replace the client before the handler runs |
| Tests pass alone and fail together | They share data or state | Reset the stub, and give each test its own data |
| The integration test is still denied | The new permission hasn't reached DynamoDB yet | Wait up to ten minutes, and test again |
| `ResourceNotFoundException` | The table is missing, or `TABLE` has another name | Compare the two names |
| The mock integration returns 500 | The template isn't valid, or no response fits its status | Compare it with the integration response |

## Clean up

Delete only what this lab created. Read the name on each page before you confirm. If you skipped a level, skip its items here.

1. **Test event:** in the function, open **Test**, choose **Edit saved event**, select `api-order`, and choose **Delete**.
2. **Stack:** in CloudFormation, delete the stack `dva-lab-testing-branch`, and wait until it is gone. It needs `dva-lab-cfn-role`, so don't delete that before it.
3. **Function:** in Lambda, delete `dva-lab-orders`.
4. **API:** in API Gateway, delete `dva-lab-testing`.
5. **Table and bucket:** in DynamoDB, delete `dva-lab-test-orders`. In S3, choose **Empty** and then **Delete** for your `dva-lab-code-` bucket.
6. **Roles:** in IAM, delete `dva-lab-orders-role` and `dva-lab-cfn-role`.
7. **Logs:** in CloudWatch, delete the log groups that start with `/aws/lambda/dva-lab-orders` or `/aws/lambda/dva-lab-testing`.
8. **Files:** in CloudShell, delete the lab's folder:

```bash
cd ~ && rm -rf ~/dva-testing-lab
```

The API Gateway console may also add a role with the name `AWSServiceRoleForAPIGateway`. It is free, and other APIs in your account can use it, so leave it unless this lab was your only one.

The first shareable event makes a registry with the name `lambda-testevent-schemas` in EventBridge, under **Schemas**. It is free. Delete it only if it is empty, because your colleagues' shared events are kept there too.

- [ ] No function, role, table, API, stack or bucket of the lab is left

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
