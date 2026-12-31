# AWS Lambda lab: from zero to advanced

**Domains:** Development with AWS Services, Security, Testing and Deployment, Troubleshooting and Optimization

You will build a small order system one level at a time. It starts as a few lines of code and ends with a queue, a secured web address, safe releases, monitoring and a SAM template. Every level says what to run, what you should see and why it works. All the code is in **Python, Node.js and Rust**, so choose the one you like.

```flow
**Levels 1 to 3:** run, watch and configure one function
**Levels 4 to 5:** save orders in DynamoDB, and share code in a layer
**Levels 6 to 8:** asynchronous calls | SQS queue | web address
**Levels 9 to 12:** releases, scaling, monitoring and infrastructure as code
```

You can stop after any level and come back later. Before a long break, do the clean-up at the end.

## Objectives

- [ ] Create, update and invoke a function from the command line
- [ ] Read a function's logs and explain a cold start
- [ ] Fix a timeout, a missing permission and a failed batch
- [ ] Handle failures for synchronous, asynchronous and queue-based calls
- [ ] Release a new version gradually, and roll it back
- [ ] Rebuild the whole system from one SAM template

## Level 0: Get ready

### What you need

- An AWS account that you use for learning, never one that runs real systems
- An IAM identity that can manage Lambda, IAM, DynamoDB, SQS, CloudWatch and CloudFormation. Don't use the root user.
- AWS CLI version 2, `zip`, `curl` 7.75 or later, and a terminal running bash or zsh. On Windows, use WSL.

> **Choose your language** with the tabs on any code block: Python, Node.js or Rust. The code changes, and the AWS commands stay the same. Stay with one language until the end. To try another, clean up first and start again in a new folder.

::: python
Nothing else to install. The Lambda runtime already includes `boto3`, the AWS SDK for Python.
:::

::: node
Nothing else to install. The Lambda runtime already includes version 3 of the AWS SDK for JavaScript.
:::

::: rust
Install [Rust](https://www.rust-lang.org/tools/install) and [Cargo Lambda](https://www.cargo-lambda.info/guide/installation.html), which builds programs for Lambda's Linux on any computer. Check both with `cargo lambda --version`.
:::

> **Cost:** this lab uses very little, and usually fits in the Lambda, SQS and DynamoDB free usage if your account has it. Two features charge for time, not use: provisioned concurrency (Level 10) and SnapStart for Python (explained, not used). Set up an AWS Budgets alert first, and always finish with the clean-up.

### Step 0.1: Make a folder and a settings file

A new terminal forgets its variables, so keep them in a file.

```bash
mkdir -p ~/dva-lambda-lab
cd ~/dva-lambda-lab
```

::: python
Save this as `lab.env`:

```bash
export AWS_REGION=ap-southeast-1
export AWS_PAGER=""
export ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
export RUNTIME=python3.13
export SOURCE=app.py
```
:::

::: node
Save this as `lab.env`:

```bash
export AWS_REGION=ap-southeast-1
export AWS_PAGER=""
export ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
export RUNTIME=nodejs24.x
export SOURCE=app.mjs
```
:::

::: rust
Save this as `lab.env`:

```bash
export AWS_REGION=ap-southeast-1
export AWS_PAGER=""
export ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
export RUNTIME=provided.al2023
export SOURCE=src/bin/dva-lab-orders.rs
```
:::

- `AWS_REGION` is where everything is created. Singapore is used here; any Region works if you stay in it.
- `AWS_PAGER=""` prints results straight to the screen.
- `ACCOUNT_ID` asks STS which account you are using, so you never type it by hand.
- `RUNTIME` and `SOURCE` are the only settings that depend on your language.

### Step 0.2: Load it and check who you are

Load the settings:

```bash
source lab.env
```

Check which account and identity you are using:

```bash
aws sts get-caller-identity
```

You should see your account number and the ARN of your user or role. If the ARN ends in `:root`, stop and switch to another identity.

> **Each time you open a new terminal**, run `cd ~/dva-lambda-lab` and then `source lab.env`.

- [ ] The command shows the account and identity you expected

## Level 1: Your first function

**Goal:** run your own code in AWS, and know what each part is for.

A function needs three things: **code**, a **runtime** to run it, and an **execution role** that says what it may do.

### Step 1.1: Create the execution role

The trust policy says who may use the role. Here, that is the Lambda service. Save this as `trust.json`:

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

Create the role:

```bash
aws iam create-role --role-name dva-lab-role \
  --assume-role-policy-document file://trust.json
```

Let the function write logs to CloudWatch, and nothing else:

```bash
aws iam attach-role-policy --role-name dva-lab-role \
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
```

### Step 1.2: Write the code

::: python
Save this as `app.py`:

```python
def handler(event, context):
    name = event.get("name", "world")
    return {"message": f"Hello, {name}!"}
```

Save this as `build.sh`:

```bash
#!/bin/bash
set -e
rm -rf dist
mkdir dist
zip -q dist/code.zip *.py
for name in dva-lab-orders dva-lab-worker dva-lab-api; do
  cp dist/code.zip "dist/$name.zip"
done
```

The build script zips your Python files. Later you will add two more functions, and all three can use the same zip.
:::

::: node
Save this as `app.mjs`:

```javascript
export const handler = async (event) => {
  const name = event.name ?? "world";
  return { message: `Hello, ${name}!` };
};
```

Save this as `build.sh`:

```bash
#!/bin/bash
set -e
rm -rf dist
mkdir dist
zip -q dist/code.zip *.mjs
for name in dva-lab-orders dva-lab-worker dva-lab-api; do
  cp dist/code.zip "dist/$name.zip"
done
```

The `.mjs` ending tells Node.js that this file is an ES module, so `import` and `export` work. The build script zips your files. Later you will add two more functions, and all three can use the same zip.
:::

::: rust
Save this as `Cargo.toml`:

```toml
[package]
name = "dva-lab"
version = "0.1.0"
edition = "2024"

[dependencies]
aws-config = "1"
aws-sdk-dynamodb = "1"
base64 = "0.22"
lambda_runtime = "1"
serde = { version = "1", features = ["derive"] }
serde_json = "1"
sha2 = "0.10"
tokio = { version = "1", features = ["macros", "time"] }
tracing = "0.1"
```

Save this as `src/bin/dva-lab-orders.rs`:

```rust
use lambda_runtime::{Error, LambdaEvent, run, service_fn};
use serde_json::{Value, json};

async fn handler(event: LambdaEvent<Value>) -> Result<Value, Error> {
    let name = event.payload["name"].as_str().unwrap_or("world");
    Ok(json!({ "message": format!("Hello, {name}!") }))
}

#[tokio::main]
async fn main() -> Result<(), Error> {
    run(service_fn(handler)).await
}
```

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

Rust compiles to a program, so Lambda needs no language runtime. `main` starts a loop that asks Lambda for events and passes each one to `handler`. Every file in `src/bin` becomes a separate function. `Cargo.toml` already lists every library that the lab needs, so the first build takes a few minutes and later ones are quick. You can ignore a warning about unused libraries.
:::

- The **event** is the input. Its shape depends on who calls the function.
- The **context** describes this call, such as its request ID and the time left. You will use it in Level 2.
- Whatever you return becomes the response.

### Step 1.3: Package and create the function

Package the code:

```bash
chmod +x build.sh
./build.sh
```

Create the function. The 10-second wait gives the new role time to become ready:

```bash
sleep 10
aws lambda create-function --function-name dva-lab-orders \
  --runtime "$RUNTIME" --architectures arm64 --handler app.handler \
  --role "arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-role" \
  --zip-file fileb://dist/dva-lab-orders.zip
```

Wait until the function is active:

```bash
aws lambda wait function-active-v2 --function-name dva-lab-orders
```

::: python
`app.handler` means the function called `handler` in the file `app.py`.
:::

::: node
`app.handler` means the function called `handler`, exported by the file `app.mjs`.
:::

::: rust
The runtime is `provided.al2023`, an **OS-only runtime**: just Amazon Linux, with no language installed. Lambda runs the file named `bootstrap` from your zip. The command line still requires `--handler`, but a Rust program ignores it.
:::

- `arm64` runs the function on AWS Graviton processors, which cost less per millisecond than `x86_64`.
- `fileb://` sends the file as binary data. `file://` would treat it as text and fail.
- `sleep 10` gives IAM time to spread the new role. Without it, you may see `The role defined for the function cannot be assumed by Lambda`. If so, wait and run the command again.

### Step 1.4: Call it

You will call functions often, so make a small helper. Save this as `invoke.sh`:

```bash
#!/bin/bash
name=$1
payload=$2
shift 2
aws lambda invoke --function-name "$name" --payload "$payload" \
  --cli-binary-format raw-in-base64-out "$@" out.json && cat out.json && echo
```

```bash
chmod +x invoke.sh
./invoke.sh dva-lab-orders '{"name": "Ayesha"}'
```

You should see:

```text
{
    "StatusCode": 200,
    "ExecutedVersion": "$LATEST"
}
{"message": "Hello, Ayesha!"}
```

The first part comes from Lambda. The last line is what your code returned. `--cli-binary-format` lets you type plain JSON, because CLI version 2 expects base64 by default.

- [ ] You see your own name in the response
- [ ] You can explain the difference between the trust policy and the attached policy

> **Exam link:** the trust policy controls **who can assume** the role. The permissions policy controls **what the role can do**.

## Level 2: Logs and cold starts

**Goal:** see what happens inside the function, and when Lambda reuses an environment.

### Step 2.1: Add some logging

Replace your code with this version.

::: python
Save this as `app.py`:

```python
print("INIT: runs once for each environment")
calls = 0


def handler(event, context):
    global calls
    calls += 1
    print(f"INVOKE: call {calls}, request {context.aws_request_id}")
    return {"calls": calls, "msLeft": context.get_remaining_time_in_millis()}
```
:::

::: node
Save this as `app.mjs`:

```javascript
console.log("INIT: runs once for each environment");
let calls = 0;

export const handler = async (event, context) => {
  calls += 1;
  console.log(`INVOKE: call ${calls}, request ${context.awsRequestId}`);
  return { calls, msLeft: context.getRemainingTimeInMillis() };
};
```
:::

::: rust
Save this as `src/bin/dva-lab-orders.rs`:

```rust
use std::sync::atomic::{AtomicU32, Ordering};
use std::time::{SystemTime, UNIX_EPOCH};

use lambda_runtime::{Error, LambdaEvent, run, service_fn};
use serde_json::{Value, json};

static CALLS: AtomicU32 = AtomicU32::new(0);

async fn handler(event: LambdaEvent<Value>) -> Result<Value, Error> {
    let calls = CALLS.fetch_add(1, Ordering::Relaxed) + 1;
    println!("INVOKE: call {calls}, request {}", event.context.request_id);
    let now = SystemTime::now().duration_since(UNIX_EPOCH)?.as_millis() as u64;
    Ok(json!({ "calls": calls, "msLeft": event.context.deadline.saturating_sub(now) }))
}

#[tokio::main]
async fn main() -> Result<(), Error> {
    println!("INIT: runs once for each environment");
    run(service_fn(handler)).await
}
```

In Rust, everything in `main` before `run` belongs to the Init phase. The context gives the deadline as a time, so the code works out how much is left.
:::

### Step 2.2: Make a deploy helper

Save this as `deploy.sh`:

```bash
#!/bin/bash
set -e
./build.sh
for name in "$@"; do
  aws lambda update-function-code --function-name "$name" \
    --zip-file "fileb://dist/$name.zip" --query LastModified --output text
  aws lambda wait function-updated-v2 --function-name "$name"
done
```

It builds your code, uploads it to each function you name, and waits for the update to finish. Calling a function too early could run the old code.

Deploy the new code:

```bash
chmod +x deploy.sh
./deploy.sh dva-lab-orders
```

Call the function:

```bash
./invoke.sh dva-lab-orders '{}'
```

Call it again straight away:

```bash
./invoke.sh dva-lab-orders '{}'
```

`calls` should be 1, then 2. The second call reused the same environment, so the variable was still there.

### Step 2.3: Read the logs

```bash
aws logs tail /aws/lambda/dva-lab-orders --since 5m
```

Logs can take a few seconds to arrive. Look for these lines:

```text
INIT: runs once for each environment
INVOKE: call 1, request 5f0c...
REPORT RequestId: 5f0c... Duration: 1.9 ms ... Init Duration: 92.4 ms
INVOKE: call 2, request 8a1d...
REPORT RequestId: 8a1d... Duration: 1.2 ms ...
```

Your numbers will differ. Only the first `REPORT` line has an `Init Duration`: that was the **cold start**.

By default, logs are kept, and charged for, indefinitely. Delete them after 7 days instead:

```bash
aws logs put-retention-policy --log-group-name /aws/lambda/dva-lab-orders \
  --retention-in-days 7
```

- [ ] You found the `INIT` line once and the `INVOKE` line twice
- [ ] Deploy again, call the function, and see `calls` go back to 1

> **Why it matters:** create SDK clients and connections outside the handler, so that warm calls reuse them. Never keep one user's data there, because the next request could read it.

## Level 3: Memory, timeout and environment variables

**Goal:** change how the function runs without changing its code.

### Step 3.1: Add something to measure

::: python
Save this as `app.py`:

```python
import hashlib
import os
import time

GREETING = os.environ.get("GREETING", "Hello")


def handler(event, context):
    time.sleep(event.get("sleep", 0))
    started = time.time()
    digest = b"lab"
    for _ in range(event.get("work", 0)):
        digest = hashlib.sha256(digest).digest()
    return {
        "message": f"{GREETING}, {event.get('name', 'world')}!",
        "memoryMb": int(context.memory_limit_in_mb),
        "workMs": round((time.time() - started) * 1000),
    }
```
:::

::: node
Save this as `app.mjs`:

```javascript
import { createHash } from "node:crypto";
import { setTimeout as wait } from "node:timers/promises";

const GREETING = process.env.GREETING ?? "Hello";

export const handler = async (event, context) => {
  await wait((event.sleep ?? 0) * 1000);
  const started = Date.now();
  let digest = Buffer.from("lab");
  for (let i = 0; i < (event.work ?? 0); i++) {
    digest = createHash("sha256").update(digest).digest();
  }
  return {
    message: `${GREETING}, ${event.name ?? "world"}!`,
    memoryMb: Number(context.memoryLimitInMB),
    workMs: Date.now() - started,
  };
};
```
:::

::: rust
Save this as `src/bin/dva-lab-orders.rs`:

```rust
use std::time::{Duration, Instant};

use lambda_runtime::{Error, LambdaEvent, run, service_fn};
use serde_json::{Value, json};
use sha2::{Digest, Sha256};

async fn handler(event: LambdaEvent<Value>) -> Result<Value, Error> {
    let input = event.payload;
    let greeting = std::env::var("GREETING").unwrap_or_else(|_| "Hello".to_string());
    let name = input["name"].as_str().unwrap_or("world");
    tokio::time::sleep(Duration::from_secs(input["sleep"].as_u64().unwrap_or(0))).await;

    let started = Instant::now();
    let mut digest = b"lab".to_vec();
    for _ in 0..input["work"].as_u64().unwrap_or(0) {
        digest = Sha256::digest(&digest).to_vec();
    }
    std::hint::black_box(&digest);
    Ok(json!({
        "message": format!("{greeting}, {name}!"),
        "memoryMb": event.context.env_config.memory,
        "workMs": started.elapsed().as_millis() as u64,
    }))
}

#[tokio::main]
async fn main() -> Result<(), Error> {
    run(service_fn(handler)).await
}
```

`black_box` stops the compiler from removing work whose result is never used.
:::

`sleep` pretends to wait for a slow service. `work` keeps the CPU busy by calculating a hash again and again.

### Step 3.2: Cause a timeout, then fix it

Deploy the new code:

```bash
./deploy.sh dva-lab-orders
```

Ask the function to take 5 seconds:

```bash
./invoke.sh dva-lab-orders '{"sleep": 5}'
```

You should see `"FunctionError": "Unhandled"` and a message that ends with `Task timed out after 3.00 seconds`. Three seconds is the default. Notice that `StatusCode` is still 200: Lambda accepted the call, but your function failed. Always check `FunctionError` too.

Raise the timeout to 10 seconds, and change the greeting:

```bash
aws lambda update-function-configuration --function-name dva-lab-orders \
  --timeout 10 --environment "Variables={GREETING=Welcome}" \
  --query "[Timeout, Environment]"
```

Wait for the update to finish:

```bash
aws lambda wait function-updated-v2 --function-name dva-lab-orders
```

Make the same slow call again:

```bash
./invoke.sh dva-lab-orders '{"sleep": 5, "name": "Ayesha"}'
```

Now it succeeds, and the greeting has changed. `--environment` replaces **all** the variables, so always include the ones you want to keep.

### Step 3.3: Buy more CPU with memory

Give the function some heavy work, and note `workMs`:

```bash
./invoke.sh dva-lab-orders '{"work": 300000}'
```

Raise the memory to 1,024 MB:

```bash
aws lambda update-function-configuration --function-name dva-lab-orders \
  --memory-size 1024 --query MemorySize
```

Wait for the update to finish:

```bash
aws lambda wait function-updated-v2 --function-name dva-lab-orders
```

Give it the same work again:

```bash
./invoke.sh dva-lab-orders '{"work": 300000}'
```

Compare `workMs`. At 1,024 MB the same work should finish several times faster, even though it needs almost no memory. Lambda has no CPU setting: **CPU grows with memory**, and one full vCPU arrives at 1,769 MB.

Put it back to a modest size:

```bash
aws lambda update-function-configuration --function-name dva-lab-orders \
  --memory-size 256 --query MemorySize
```

Wait for the update to finish:

```bash
aws lambda wait function-updated-v2 --function-name dva-lab-orders
```

- [ ] You saw the timeout, and fixed it with configuration only
- [ ] You wrote down both `workMs` values and can explain the difference

> **Exam link:** "CPU-bound" or "compute-heavy" points to more memory. If the function is waiting for something else, more memory won't help much.

## Level 4: Save data with least privilege

**Goal:** write to DynamoDB, meet `AccessDenied`, and fix it properly.

### Step 4.1: Create a table

Create the table:

```bash
aws dynamodb create-table --table-name dva-lab-orders \
  --attribute-definitions AttributeName=orderId,AttributeType=S \
  --key-schema AttributeName=orderId,KeyType=HASH \
  --billing-mode PAY_PER_REQUEST --query TableDescription.TableStatus
```

Wait until it is ready:

```bash
aws dynamodb wait table-exists --table-name dva-lab-orders
```

### Step 4.2: Write the order code

Keep the business code in its own file, so that other functions can use it later.

::: python
Save this as `orders.py`:

```python
import os

import boto3
from botocore.exceptions import ClientError

table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])


def save_order(order):
    if not order.get("orderId") or not order.get("items"):
        raise ValueError("orderId and items are required")
    total = sum(item["priceCents"] * item["quantity"] for item in order["items"])
    try:
        table.put_item(
            Item={"orderId": order["orderId"], "totalCents": total},
            ConditionExpression="attribute_not_exists(orderId)",
        )
    except ClientError as error:
        if error.response["Error"]["Code"] != "ConditionalCheckFailedException":
            raise
        return {"orderId": order["orderId"], "duplicate": True}
    return {"orderId": order["orderId"], "totalCents": total, "duplicate": False}
```

Save this as `app.py`:

```python
from orders import save_order


def handler(event, context):
    return save_order(event)
```
:::

::: node
Save this as `orders.mjs`:

```javascript
import { DynamoDBClient } from "@aws-sdk/client-dynamodb";
import { DynamoDBDocumentClient, PutCommand } from "@aws-sdk/lib-dynamodb";

const client = DynamoDBDocumentClient.from(new DynamoDBClient({}));

export class InvalidOrder extends Error {}

export async function saveOrder({ orderId, items }) {
  if (!orderId || !items?.length) {
    throw new InvalidOrder("orderId and items are required");
  }
  const totalCents = items.reduce((sum, item) => sum + item.priceCents * item.quantity, 0);
  try {
    await client.send(new PutCommand({
      TableName: process.env.TABLE_NAME,
      Item: { orderId, totalCents },
      ConditionExpression: "attribute_not_exists(orderId)",
    }));
  } catch (error) {
    if (error.name !== "ConditionalCheckFailedException") throw error;
    return { orderId, duplicate: true };
  }
  return { orderId, totalCents, duplicate: false };
}
```

Save this as `app.mjs`:

```javascript
import { saveOrder } from "./orders.mjs";

export const handler = async (event) => saveOrder(event);
```

The document client lets you use ordinary JavaScript values. With the basic client, you would write `{ S: "A1" }` for each one.
:::

::: rust
Save this as `src/lib.rs`:

```rust
pub mod orders;
```

Save this as `src/orders.rs`:

```rust
use aws_sdk_dynamodb::{Client, error::DisplayErrorContext, types::AttributeValue};
use lambda_runtime::Error;
use serde::Deserialize;
use serde_json::{Value, json};

#[derive(Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct Item {
    pub price_cents: i64,
    pub quantity: i64,
}

#[derive(Default, Deserialize)]
#[serde(rename_all = "camelCase", default)]
struct Input {
    order_id: String,
    items: Vec<Item>,
}

pub struct Order {
    id: String,
    total_cents: i64,
}

/// Checks the input. An `Err` here means that the caller made a mistake.
pub fn parse_order(input: Value) -> Result<Order, String> {
    let input: Input = serde_json::from_value(input).map_err(|error| error.to_string())?;
    if input.order_id.is_empty() || input.items.is_empty() {
        return Err("orderId and items are required".to_string());
    }
    let total_cents = input.items.iter().map(|item| item.price_cents * item.quantity).sum();
    Ok(Order { id: input.order_id, total_cents })
}

pub async fn save_order(client: &Client, order: &Order) -> Result<Value, Error> {
    let result = client
        .put_item()
        .table_name(std::env::var("TABLE_NAME")?)
        .item("orderId", AttributeValue::S(order.id.clone()))
        .item("totalCents", AttributeValue::N(order.total_cents.to_string()))
        .condition_expression("attribute_not_exists(orderId)")
        .send()
        .await;
    if let Err(error) = result {
        if error.as_service_error().is_some_and(|e| e.is_conditional_check_failed_exception()) {
            return Ok(json!({ "orderId": order.id, "duplicate": true }));
        }
        return Err(DisplayErrorContext(error).to_string().into());
    }
    Ok(json!({ "orderId": order.id, "totalCents": order.total_cents, "duplicate": false }))
}
```

Save this as `src/bin/dva-lab-orders.rs`:

```rust
use aws_config::BehaviorVersion;
use aws_sdk_dynamodb::Client;
use dva_lab::orders::{parse_order, save_order};
use lambda_runtime::{Error, LambdaEvent, run, service_fn};
use serde_json::Value;

async fn handler(client: &Client, event: LambdaEvent<Value>) -> Result<Value, Error> {
    let order = parse_order(event.payload)?;
    save_order(client, &order).await
}

#[tokio::main]
async fn main() -> Result<(), Error> {
    let client = Client::new(&aws_config::load_defaults(BehaviorVersion::latest()).await);
    run(service_fn(|event| handler(&client, event))).await
}
```

`DisplayErrorContext` matters. On its own, an SDK error prints only `service error`, which hides the reason. Rust may also list the fields of a result in a different order, which makes no difference in JSON.
:::

- The database client is created **outside** the handler, so warm calls reuse the connection.
- Money is stored in whole cents, which avoids rounding errors.
- The condition saves an order only if its ID is new. Sending the same order twice does no harm. This is called being **idempotent**, and you will rely on it in Levels 6 and 7.

### Step 4.3: Run it without permission

Tell the function which table to use:

```bash
aws lambda update-function-configuration --function-name dva-lab-orders \
  --environment "Variables={TABLE_NAME=dva-lab-orders}" --query Environment
```

Wait for the update to finish:

```bash
aws lambda wait function-updated-v2 --function-name dva-lab-orders
```

Deploy the order code:

```bash
./deploy.sh dva-lab-orders
```

Try to save an order:

```bash
./invoke.sh dva-lab-orders \
  '{"orderId": "A1", "items": [{"priceCents": 1250, "quantity": 2}]}'
```

You should see an `AccessDeniedException`. Read it closely. It names the **role**, the **action** (`dynamodb:PutItem`) and the **resource**. Those are the three things your policy needs.

### Step 4.4: Allow exactly that

Write the policy. This way of writing a file fills in your Region and account number for you:

```bash
cat > table-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "dynamodb:PutItem",
      "Resource": "arn:aws:dynamodb:${AWS_REGION}:${ACCOUNT_ID}:table/dva-lab-orders"
    }
  ]
}
EOF
```

Attach it to the role, and give IAM a few seconds to apply it:

```bash
aws iam put-role-policy --role-name dva-lab-role \
  --policy-name save-orders --policy-document file://table-policy.json
sleep 15
```

Save the order again:

```bash
./invoke.sh dva-lab-orders \
  '{"orderId": "A1", "items": [{"priceCents": 1250, "quantity": 2}]}'
```

Send the same order a second time:

```bash
./invoke.sh dva-lab-orders \
  '{"orderId": "A1", "items": [{"priceCents": 1250, "quantity": 2}]}'
```

Look at the item in the table:

```bash
aws dynamodb get-item --table-name dva-lab-orders \
  --key '{"orderId": {"S": "A1"}}'
```

The first call returns `"totalCents": 2500` and `"duplicate": false`. The second returns `"duplicate": true`, and the table still has one item. If you still get `AccessDeniedException`, wait a little longer for IAM and try again.

- [ ] You can point to the action and the resource in the error message
- [ ] The repeated order didn't change the table

> **Exam link:** the function uses its **execution role**, not your own permissions. Never put access keys in code or environment variables.

## Level 5: Share code with a layer

**Goal:** move something that several functions need out of their packages.

A layer is a zip file that Lambda unpacks into `/opt`. It can hold libraries, a custom runtime or data files.

::: python
Python looks for layer code in a folder named `python`. In any other folder, the import will fail.
:::

::: node
Layer code for Node.js goes in a folder named `nodejs`. Older `require` calls find packages in `nodejs/node_modules` by name, but ES modules don't search there. That is why this lab imports the file by its full path, `/opt/nodejs/pricing.mjs`.
:::

::: rust
Rust is compiled into one program, so a layer can't share Rust code between functions. Share code in your library, `src/lib.rs`, which each program includes when it's built. A layer is still useful for **data files**. Here, it holds the pricing rules, so you could change them without building the code again.
:::

### Step 5.1: Build and publish the layer

The new pricing code also refuses very large quantities.

::: python
Save this as `layer/python/pricing.py`:

```python
MAX_QUANTITY = 100


def total_cents(items):
    if any(item["quantity"] > MAX_QUANTITY for item in items):
        raise ValueError(f"quantity must be {MAX_QUANTITY} or less")
    return sum(item["priceCents"] * item["quantity"] for item in items)
```
:::

::: node
Save this as `layer/nodejs/pricing.mjs`:

```javascript
const MAX_QUANTITY = 100;

export class InvalidOrder extends Error {}

export function getTotalCents(items) {
  if (items.some((item) => item.quantity > MAX_QUANTITY)) {
    throw new InvalidOrder(`quantity must be ${MAX_QUANTITY} or less`);
  }
  return items.reduce((sum, item) => sum + item.priceCents * item.quantity, 0);
}
```
:::

::: rust
Save this as `layer/pricing.json`:

```json
{ "maxQuantity": 100 }
```

Save this as `src/pricing.rs`:

```rust
use std::{fs, sync::LazyLock};

use serde::Deserialize;

use crate::orders::Item;

#[derive(Deserialize)]
#[serde(rename_all = "camelCase")]
struct Rules {
    max_quantity: i64,
}

static RULES: LazyLock<Rules> = LazyLock::new(|| {
    let text = fs::read_to_string("/opt/pricing.json").expect("the pricing layer is missing");
    serde_json::from_str(&text).expect("pricing.json is not valid")
});

pub fn total_cents(items: &[Item]) -> Result<i64, String> {
    let max = RULES.max_quantity;
    if items.iter().any(|item| item.quantity > max) {
        return Err(format!("quantity must be {max} or less"));
    }
    Ok(items.iter().map(|item| item.price_cents * item.quantity).sum())
}
```

`LazyLock` reads the file once for each environment, the first time it's needed.
:::

Make the layer's zip file:

```bash
(cd layer && zip -qr ../layer.zip .)
```

Publish the layer, and keep its ARN in `lab.env`:

```bash
LAYER_ARN=$(aws lambda publish-layer-version --layer-name dva-lab-pricing \
  --zip-file fileb://layer.zip --compatible-runtimes "$RUNTIME" \
  --query LayerVersionArn --output text)
echo "export LAYER_ARN=$LAYER_ARN" >> lab.env
echo "$LAYER_ARN"
```

The ARN ends in `:1`. Layer versions can't be edited: publishing a change creates version 2.

### Step 5.2: Attach it, then use it

Attach the layer first, so that the new code never runs without it.

```bash
aws lambda update-function-configuration --function-name dva-lab-orders \
  --layers "$LAYER_ARN" --query "Layers[].Arn"
```

Wait for the update to finish:

```bash
aws lambda wait function-updated-v2 --function-name dva-lab-orders
```

Now change the order code to use it. Run the command for your language once.

::: python
```bash
perl -pi -e 's/^from botocore.*$/$&\nfrom pricing import total_cents/; s/total = sum.*$/total = total_cents(order["items"])/' orders.py
cat orders.py
```

This adds `from pricing import total_cents` below the other imports, and calls it to calculate the total.
:::

::: node
```bash
perl -pi -e 's|^export class InvalidOrder.*$|import { InvalidOrder, getTotalCents } from "/opt/nodejs/pricing.mjs";\nexport { InvalidOrder };|; s|= items.reduce.*$|= getTotalCents(items);|' orders.mjs
cat orders.mjs
```

This imports `getTotalCents` and `InvalidOrder` from the layer, and calls `getTotalCents` to calculate the total. The error class now lives in the layer, so `orders.mjs` exports it again for other files.
:::

::: rust
```bash
echo "pub mod pricing;" >> src/lib.rs
perl -pi -e 's/= input\.items\.iter\(\)\.map.*$/= crate::pricing::total_cents(&input.items)?;/' src/orders.rs
cat src/orders.rs
```

This adds the new file to your library, and calls `total_cents` to calculate the total.
:::

Deploy the new code:

```bash
./deploy.sh dva-lab-orders
```

Save a normal order:

```bash
./invoke.sh dva-lab-orders \
  '{"orderId": "A2", "items": [{"priceCents": 500, "quantity": 3}]}'
```

Now ask for 500 of one item, which is over the limit:

```bash
./invoke.sh dva-lab-orders \
  '{"orderId": "A3", "items": [{"priceCents": 500, "quantity": 500}]}'
```

The first call returns `"totalCents": 1500`. The second fails with `quantity must be 100 or less`. If the function can't find the pricing file, check the folder names with `unzip -l layer.zip`.

- [ ] The function works with the layer
- [ ] An order for 500 items is refused

> **Exam link:** a function can use up to 5 layers, and they count towards the 250 MB unzipped limit. If a package is too big, use a container image instead.

## Level 6: Asynchronous calls and failures

**Goal:** see who retries, and keep a record of events that fail.

### Step 6.1: Make the function able to fail

::: python
Save this as `app.py`:

```python
from orders import save_order

RELEASE = "one"


def handler(event, context):
    if event.get("fail"):
        print("payment service is down")
        raise RuntimeError("payment service is down")
    result = save_order(event)
    return {**result, "release": RELEASE, "version": context.function_version}
```
:::

::: node
Save this as `app.mjs`:

```javascript
import { saveOrder } from "./orders.mjs";

const RELEASE = "one";

export const handler = async (event, context) => {
  if (event.fail) {
    console.log("payment service is down");
    throw new Error("payment service is down");
  }
  const result = await saveOrder(event);
  return { ...result, release: RELEASE, version: context.functionVersion };
};
```
:::

::: rust
Save this as `src/bin/dva-lab-orders.rs`:

```rust
use aws_config::BehaviorVersion;
use aws_sdk_dynamodb::Client;
use dva_lab::orders::{parse_order, save_order};
use lambda_runtime::{Error, LambdaEvent, run, service_fn, tracing};
use serde_json::{Value, json};

const RELEASE: &str = "one";

async fn handler(client: &Client, event: LambdaEvent<Value>) -> Result<Value, Error> {
    if event.payload["fail"] == true {
        println!("payment service is down");
        return Err("payment service is down".into());
    }
    let order = parse_order(event.payload)?;
    let mut result = save_order(client, &order).await?;
    result["release"] = json!(RELEASE);
    result["version"] = json!(event.context.env_config.version);
    Ok(result)
}

#[tokio::main]
async fn main() -> Result<(), Error> {
    tracing::init_default_subscriber();
    let client = Client::new(&aws_config::load_defaults(BehaviorVersion::latest()).await);
    run(service_fn(|event| handler(&client, event))).await
}
```

`init_default_subscriber` sets up structured logging, which you will use in Level 11.
:::

`release` and `version` will be useful in Level 9.

Deploy the new code:

```bash
./deploy.sh dva-lab-orders
```

Make the function fail:

```bash
./invoke.sh dva-lab-orders '{"fail": true}'
```

This call is **synchronous**: you waited, and you got the error. Lambda doesn't retry it. That is up to the caller.

### Step 6.2: Add a place for failed events

Create a queue for the failed events:

```bash
aws sqs create-queue --queue-name dva-lab-failures
```

Keep the queue's address in `lab.env`:

```bash
FAILURES_URL=$(aws sqs get-queue-url --queue-name dva-lab-failures \
  --query QueueUrl --output text)
echo "export FAILURES_URL=$FAILURES_URL" >> lab.env
```

Write a policy that allows sending to this queue only:

```bash
cat > failures-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "sqs:SendMessage",
      "Resource": "arn:aws:sqs:${AWS_REGION}:${ACCOUNT_ID}:dva-lab-failures"
    }
  ]
}
EOF
```

Attach it to the role, and give IAM a few seconds to apply it:

```bash
aws iam put-role-policy --role-name dva-lab-role \
  --policy-name send-failures --policy-document file://failures-policy.json
sleep 15
```

Allow one retry, then send the failed event to the queue:

```bash
aws lambda put-function-event-invoke-config --function-name dva-lab-orders \
  --maximum-retry-attempts 1 \
  --destination-config "OnFailure={Destination=arn:aws:sqs:${AWS_REGION}:${ACCOUNT_ID}:dva-lab-failures}"
```

Lambda normally retries twice, waiting 1 minute and then 2 minutes. One retry keeps the lab short.

### Step 6.3: Call it asynchronously

```bash
./invoke.sh dva-lab-orders '{"fail": true}' --invocation-type Event
```

You get `"StatusCode": 202` straight away, and no result. Lambda has put the event in its own queue. Wait about 90 seconds, then look:

```bash
sleep 90
aws logs tail /aws/lambda/dva-lab-orders --since 5m --filter-pattern '"payment service is down"'
```

Read the record in the queue:

```bash
aws sqs receive-message --queue-url "$FAILURES_URL" --wait-time-seconds 20 \
  --query "Messages[0].Body" --output text
```

The error appears twice, about a minute apart. The queue holds a record with your original event under `requestPayload` and the error under `responsePayload`. If the queue is empty, wait another minute and repeat the last command.

- [ ] You saw status 202, then the retry in the logs
- [ ] You found your original event inside the failure record

> **Exam link:** S3, SNS and EventBridge call Lambda asynchronously. A **destination** records the result as well as the event, while a dead-letter queue keeps only the event. Because of retries, the code must be safe to run twice.

## Level 7: Process a queue

**Goal:** read batches from SQS without letting one bad message spoil the rest.

```flow
Orders wait in **dva-lab-jobs**
Lambda reads a batch and calls **dva-lab-worker**
Good messages are deleted | Bad messages return to the queue
After two failed attempts, a bad message moves to **dva-lab-jobs-dlq**
```

### Step 7.1: Create the queues

Create the dead-letter queue first:

```bash
aws sqs create-queue --queue-name dva-lab-jobs-dlq
```

Write the settings of the main queue:

```bash
cat > jobs-queue.json <<EOF
{
  "VisibilityTimeout": "30",
  "RedrivePolicy": "{\"deadLetterTargetArn\":\"arn:aws:sqs:${AWS_REGION}:${ACCOUNT_ID}:dva-lab-jobs-dlq\",\"maxReceiveCount\":\"2\"}"
}
EOF
```

Create the main queue:

```bash
aws sqs create-queue --queue-name dva-lab-jobs --attributes file://jobs-queue.json
```

Keep both addresses in `lab.env`:

```bash
JOBS_URL=$(aws sqs get-queue-url --queue-name dva-lab-jobs \
  --query QueueUrl --output text)
JOBS_DLQ_URL=$(aws sqs get-queue-url --queue-name dva-lab-jobs-dlq \
  --query QueueUrl --output text)
echo "export JOBS_URL=$JOBS_URL" >> lab.env
echo "export JOBS_DLQ_URL=$JOBS_DLQ_URL" >> lab.env
```

- While a message is being processed, the **visibility timeout** hides it from other readers. AWS recommends at least six times the function's timeout. The worker's timeout will be 5 seconds, so 30 is right.
- `maxReceiveCount` is how many times a message can be received before it moves to the dead-letter queue. The lab uses 2 to save time. AWS recommends at least 5.

### Step 7.2: Write and create the worker

::: python
Save this as `worker.py`:

```python
import json

from orders import save_order


def handler(event, context):
    failures = []
    for record in event["Records"]:
        try:
            print("saved", save_order(json.loads(record["body"])))
        except Exception as error:
            print("failed", record["messageId"], repr(error))
            failures.append({"itemIdentifier": record["messageId"]})
    return {"batchItemFailures": failures}
```
:::

::: node
Save this as `worker.mjs`:

```javascript
import { saveOrder } from "./orders.mjs";

export const handler = async (event) => {
  const batchItemFailures = [];
  for (const record of event.Records) {
    try {
      console.log("saved", await saveOrder(JSON.parse(record.body)));
    } catch (error) {
      console.log("failed", record.messageId, error.message);
      batchItemFailures.push({ itemIdentifier: record.messageId });
    }
  }
  return { batchItemFailures };
};
```
:::

::: rust
Save this as `src/bin/dva-lab-worker.rs`:

```rust
use aws_config::BehaviorVersion;
use aws_sdk_dynamodb::Client;
use dva_lab::orders::{parse_order, save_order};
use lambda_runtime::{Error, LambdaEvent, run, service_fn, tracing};
use serde::Deserialize;
use serde_json::{Value, json};

#[derive(Deserialize)]
struct Batch {
    #[serde(rename = "Records")]
    records: Vec<Record>,
}

#[derive(Deserialize)]
#[serde(rename_all = "camelCase")]
struct Record {
    message_id: String,
    body: String,
}

async fn save(client: &Client, body: &str) -> Result<Value, Error> {
    let order = parse_order(serde_json::from_str(body)?)?;
    save_order(client, &order).await
}

async fn handler(client: &Client, event: LambdaEvent<Batch>) -> Result<Value, Error> {
    let mut failures = Vec::new();
    for record in event.payload.records {
        match save(client, &record.body).await {
            Ok(result) => println!("saved {result}"),
            Err(error) => {
                println!("failed {} {error}", record.message_id);
                failures.push(json!({ "itemIdentifier": record.message_id }));
            }
        }
    }
    Ok(json!({ "batchItemFailures": failures }))
}

#[tokio::main]
async fn main() -> Result<(), Error> {
    tracing::init_default_subscriber();
    let client = Client::new(&aws_config::load_defaults(BehaviorVersion::latest()).await);
    run(service_fn(|event| handler(&client, event))).await
}
```
:::

It returns only the messages that failed. Lambda deletes the others from the queue.

Let the role read from a queue, and give IAM a few seconds to apply it:

```bash
aws iam attach-role-policy --role-name dva-lab-role \
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaSQSQueueExecutionRole
sleep 15
```

Package the code:

```bash
./build.sh
```

Create the worker function:

```bash
aws lambda create-function --function-name dva-lab-worker \
  --runtime "$RUNTIME" --architectures arm64 --handler worker.handler \
  --role "arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-role" \
  --zip-file fileb://dist/dva-lab-worker.zip --timeout 5 --memory-size 256 \
  --layers "$LAYER_ARN" \
  --environment "Variables={TABLE_NAME=dva-lab-orders}"
```

Wait until it is active:

```bash
aws lambda wait function-active-v2 --function-name dva-lab-worker
```

The two functions share the order code, and each has its own handler. They also share one role to keep the lab short. In real work, give each function its own role with only what it needs.

### Step 7.3: Connect the queue

```bash
aws lambda create-event-source-mapping --function-name dva-lab-worker \
  --event-source-arn "arn:aws:sqs:${AWS_REGION}:${ACCOUNT_ID}:dva-lab-jobs" \
  --batch-size 10 --function-response-types ReportBatchItemFailures
```

This **event source mapping** makes Lambda poll the queue for you. SQS never calls Lambda itself. Without `ReportBatchItemFailures`, Lambda would ignore the list that your code returns, and delete every message.

### Step 7.4: Send two good orders and one bad one

Save this as `jobs.json`:

```json
[
  {
    "Id": "one",
    "MessageBody": "{\"orderId\": \"Q1\", \"items\": [{\"priceCents\": 900, \"quantity\": 1}]}"
  },
  {
    "Id": "two",
    "MessageBody": "{\"orderId\": \"Q2\"}"
  },
  {
    "Id": "three",
    "MessageBody": "{\"orderId\": \"Q3\", \"items\": [{\"priceCents\": 450, \"quantity\": 2}]}"
  }
]
```

Send the three messages:

```bash
aws sqs send-message-batch --queue-url "$JOBS_URL" --entries file://jobs.json
```

Wait for the retries, then read the worker's logs:

```bash
sleep 100
aws logs tail /aws/lambda/dva-lab-worker --since 5m
```

See which orders were saved:

```bash
aws dynamodb scan --table-name dva-lab-orders --query "Items[].orderId.S"
```

Look in the dead-letter queue:

```bash
aws sqs receive-message --queue-url "$JOBS_DLQ_URL" --wait-time-seconds 20 \
  --query "Messages[0].Body" --output text
```

Q1 and Q3 are in the table. Q2 has no items, so it failed twice, about 30 seconds apart, and ended up in the dead-letter queue. A mapping can take a minute to start, so wait and check again if nothing has happened yet.

- [ ] Only the bad message was retried
- [ ] The bad message is in the dead-letter queue

> **Exam link:** for SQS, put the dead-letter queue on the **source queue**, not on the function. A function's own dead-letter queue is only for asynchronous calls.

## Level 8: Give it a web address

**Goal:** call the function over HTTPS, and keep strangers out.

A **function URL** is the simplest way to give a function an address. Choose API Gateway when you need features such as API keys, request validation, caching or a Cognito authoriser.

### Step 8.1: Write an HTTP handler

A web request arrives in a different shape: the order is text inside `body`.

::: python
Save this as `api.py`:

```python
import base64
import json

from orders import save_order


def respond(status, payload):
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(payload),
    }


def handler(event, context):
    body = event.get("body") or "{}"
    if event.get("isBase64Encoded"):
        body = base64.b64decode(body)
    try:
        result = save_order(json.loads(body))
    except ValueError as error:
        return respond(400, {"error": str(error)})
    return respond(200 if result["duplicate"] else 201, result)
```
:::

::: node
Save this as `api.mjs`:

```javascript
import { InvalidOrder, saveOrder } from "./orders.mjs";

const respond = (statusCode, payload) => ({
  statusCode,
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(payload),
});

export const handler = async (event) => {
  let body = event.body || "{}";
  if (event.isBase64Encoded) body = Buffer.from(body, "base64").toString();
  try {
    const result = await saveOrder(JSON.parse(body));
    return respond(result.duplicate ? 200 : 201, result);
  } catch (error) {
    if (error instanceof InvalidOrder || error instanceof SyntaxError) {
      return respond(400, { error: error.message });
    }
    throw error;
  }
};
```
:::

::: rust
Save this as `src/bin/dva-lab-api.rs`:

```rust
use aws_config::BehaviorVersion;
use aws_sdk_dynamodb::Client;
use base64::{Engine, engine::general_purpose::STANDARD};
use dva_lab::orders::{Order, parse_order, save_order};
use lambda_runtime::{Error, LambdaEvent, run, service_fn, tracing};
use serde_json::{Value, json};

fn respond(status: u16, payload: Value) -> Value {
    json!({
        "statusCode": status,
        "headers": { "Content-Type": "application/json" },
        "body": payload.to_string(),
    })
}

fn read_order(request: &Value) -> Result<Order, String> {
    let mut body = request["body"].as_str().unwrap_or("{}").as_bytes().to_vec();
    if request["isBase64Encoded"] == true {
        body = STANDARD.decode(body).map_err(|error| error.to_string())?;
    }
    parse_order(serde_json::from_slice(&body).map_err(|error| error.to_string())?)
}

async fn handler(client: &Client, event: LambdaEvent<Value>) -> Result<Value, Error> {
    let order = match read_order(&event.payload) {
        Ok(order) => order,
        Err(error) => return Ok(respond(400, json!({ "error": error }))),
    };
    let result = save_order(client, &order).await?;
    let status = if result["duplicate"] == true { 200 } else { 201 };
    Ok(respond(status, result))
}

#[tokio::main]
async fn main() -> Result<(), Error> {
    tracing::init_default_subscriber();
    let client = Client::new(&aws_config::load_defaults(BehaviorVersion::latest()).await);
    run(service_fn(|event| handler(&client, event))).await
}
```

For bigger web APIs, look at the `lambda_http` library, which gives you ordinary HTTP request and response types.
:::

A bad request returns 400, so the caller knows it is their mistake. An unexpected error isn't caught, so the caller gets a 5xx status and Lambda counts a failed run.

### Step 8.2: Create the function and its URL

Package the code:

```bash
./build.sh
```

Create the function:

```bash
aws lambda create-function --function-name dva-lab-api \
  --runtime "$RUNTIME" --architectures arm64 --handler api.handler \
  --role "arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-role" \
  --zip-file fileb://dist/dva-lab-api.zip --timeout 10 --memory-size 256 \
  --layers "$LAYER_ARN" \
  --environment "Variables={TABLE_NAME=dva-lab-orders}"
```

Wait until it is active:

```bash
aws lambda wait function-active-v2 --function-name dva-lab-api
```

Before you give it an address, test it with a request like the ones it will receive:

```bash
./invoke.sh dva-lab-api \
  '{"body": "{\"orderId\": \"T1\", \"items\": [{\"priceCents\": 700, \"quantity\": 1}]}"}'
```

Now send something that isn't JSON:

```bash
./invoke.sh dva-lab-api '{"body": "not JSON"}'
```

The first returns `"statusCode": 201`, and the second returns `"statusCode": 400`. Now create the URL:

```bash
API_URL=$(aws lambda create-function-url-config --function-name dva-lab-api \
  --auth-type AWS_IAM --query FunctionUrl --output text)
echo "export API_URL=$API_URL" >> lab.env
source lab.env
echo "$API_URL"
```

`AWS_IAM` accepts only requests signed with AWS credentials that have permission. The other choice, `NONE`, leaves all checking to your code and can make the address public, so this lab avoids it.

### Step 8.3: Call it without and with a signature

```bash
curl -s -i "$API_URL"
```

You should see `403`. Now sign the request. Save this as `call-api.sh`:

```bash
#!/bin/bash
eval "$(aws configure export-credentials --format env)"
curl -s -w "\nHTTP %{http_code}\n" "$API_URL" \
  --aws-sigv4 "aws:amz:${AWS_REGION}:lambda" \
  --user "${AWS_ACCESS_KEY_ID}:${AWS_SECRET_ACCESS_KEY}" \
  ${AWS_SESSION_TOKEN:+-H "x-amz-security-token: $AWS_SESSION_TOKEN"} \
  -H "Content-Type: application/json" -d "$1"
```

Send an order:

```bash
chmod +x call-api.sh
./call-api.sh '{"orderId": "W1", "items": [{"priceCents": 700, "quantity": 1}]}'
```

Send the same order again:

```bash
./call-api.sh '{"orderId": "W1", "items": [{"priceCents": 700, "quantity": 1}]}'
```

Send an order with no items:

```bash
./call-api.sh '{"orderId": "W2"}'
```

You should see 201, then 200 for the duplicate, then 400 with a clear message. The script reads your current credentials to sign the request. It doesn't print or save them.

- [ ] An unsigned request gets 403
- [ ] You saw 201, 200 and 400

> **Exam link:** callers of a function URL need both `lambda:InvokeFunctionUrl` and `lambda:InvokeFunction`. In the same account, allowing them in the caller's IAM policy is enough.

## Level 9: Release safely

**Goal:** send a little traffic to new code first, and roll back in seconds.

### Step 9.1: Publish version 1 and point an alias at it

Publish a version, and remember its number:

```bash
V1=$(aws lambda publish-version --function-name dva-lab-orders \
  --query Version --output text)
```

Create the alias `prod`, and point it at that version:

```bash
aws lambda create-alias --function-name dva-lab-orders --name prod \
  --function-version "$V1"
```

Call the function through the alias:

```bash
./invoke.sh dva-lab-orders '{"orderId": "R1", "items": [{"priceCents": 100, "quantity": 1}]}' \
  --qualifier prod
```

- `$LATEST` is your working copy, and it can change.
- A **version** is a snapshot of the code and settings that can't change.
- An **alias** is a name that points to a version. Callers use `prod` and never need to know the number.

### Step 9.2: Publish version 2

Change the release name in your code from `"one"` to `"two"`:

```bash
perl -pi -e 's/"one"/"two"/' "$SOURCE"
```

Deploy it:

```bash
./deploy.sh dva-lab-orders
```

Publish version 2, and keep both numbers in `lab.env`:

```bash
V2=$(aws lambda publish-version --function-name dva-lab-orders \
  --query Version --output text)
echo "export V1=$V1 V2=$V2" >> lab.env
echo "old: $V1, new: $V2"
```

Callers of `prod` still get release one. Publishing moves nobody.

### Step 9.3: Send 30% to the new version

Give the new version 30% of the calls:

```bash
aws lambda update-alias --function-name dva-lab-orders --name prod \
  --function-version "$V1" \
  --routing-config "{\"AdditionalVersionWeights\": {\"$V2\": 0.3}}"
```

Call `prod` 20 times:

```bash
for i in $(seq 1 20); do
  ./invoke.sh dva-lab-orders "{\"orderId\": \"C$i\", \"items\": [{\"priceCents\": 100, \"quantity\": 1}]}" \
    --qualifier prod | grep release
done
```

About six of the 20 calls should say `"release": "two"`. It is random, so your count will vary. A real first step is usually 5% or 10%, while you watch for errors.

### Step 9.4: Finish, then practise a rollback

Move everyone to version 2:

```bash
aws lambda update-alias --function-name dva-lab-orders --name prod \
  --function-version "$V2" --routing-config '{"AdditionalVersionWeights": {}}'
```

Now roll back. It is one command, with nothing to upload:

```bash
aws lambda update-alias --function-name dva-lab-orders --name prod \
  --function-version "$V1"
```

Go forward again, ready for the next level:

```bash
aws lambda update-alias --function-name dva-lab-orders --name prod \
  --function-version "$V2"
```

- [ ] You saw both releases while the traffic was split
- [ ] You rolled back without deploying any code

> **Exam link:** an alias can split traffic between two **published** versions, never `$LATEST`. CodeDeploy automates this, as you will see in Level 12.

## Level 10: Concurrency and scaling

**Goal:** limit a function, and remove cold starts when it's worth paying for.

**Concurrency** is how many requests are running at the same moment: requests per second, multiplied by the average duration in seconds. For example, 100 requests per second at 0.5 seconds each needs 50.

### Step 10.1: Check your account's limit

```bash
aws lambda get-account-settings --query AccountLimit
```

`ConcurrentExecutions` is shared by every function in the Region. The default is 1,000, but a new account may have much less.

### Step 10.2: Use reserved concurrency as an emergency brake

Set the function's limit to 0, which stops every call:

```bash
aws lambda put-function-concurrency --function-name dva-lab-orders \
  --reserved-concurrent-executions 0
sleep 5
```

Try to call it:

```bash
./invoke.sh dva-lab-orders '{"fail": true}'
```

Remove the limit, so that the function works again:

```bash
aws lambda delete-function-concurrency --function-name dva-lab-orders
```

You should see `TooManyRequestsException`, which is a throttle (429). The CLI retries first, so it takes a moment. The function's code never ran.

With a number above 0, reserved concurrency does two things: it sets capacity aside for this function, **and** stops it going higher. That protects a database from too many connections. It has no extra charge, and it doesn't prevent cold starts.

### Step 10.3: Optional: keep an environment ready

> **This step costs money while it is switched on.** Do it in one go, and run the delete command straight after. Skip it if `ConcurrentExecutions` in Step 10.1 was very low, because AWS will reject the request.

```bash
aws lambda put-provisioned-concurrency-config --function-name dva-lab-orders \
  --qualifier prod --provisioned-concurrent-executions 1
sleep 90
aws lambda get-provisioned-concurrency-config --function-name dva-lab-orders \
  --qualifier prod --query Status
./invoke.sh dva-lab-orders '{"orderId": "P1", "items": [{"priceCents": 100, "quantity": 1}]}' \
  --qualifier prod
aws lambda delete-provisioned-concurrency-config --function-name dva-lab-orders \
  --qualifier prod
```

Wait for `READY` before you test. The environment was prepared in advance, so the caller doesn't wait for Init. It works on a version or an alias, never on `$LATEST`.

### Which one should you choose?

| You need to | Choose | Extra charge |
| --- | --- | --- |
| Protect a database, or guarantee capacity | Reserved concurrency | No |
| Have no cold starts, with predictable traffic | Provisioned concurrency | Yes, while configured |
| Shorten long starts, with irregular traffic | SnapStart | No for Java; yes for Python and .NET |

SnapStart saves a snapshot after Init and starts new environments from it. It isn't switched on here, because Python charges for every published version that uses it until you delete that version.

::: python
SnapStart works with Python 3.12 and later. Importing large libraries is the usual cause of a slow start.
:::

::: node
SnapStart doesn't support Node.js. Keep starts short by bundling your code into one small file, with a tool such as esbuild, and importing only the SDK clients you use.
:::

::: rust
SnapStart doesn't support OS-only runtimes, so it isn't available for Rust. It is rarely needed: a compiled program has no language runtime to start.
:::

- [ ] You stopped the function without deleting it, then started it again
- [ ] If you did Step 10.3, provisioned concurrency is deleted

## Level 11: Monitor it properly

**Goal:** make logs searchable, record a business metric, trace a request and raise an alarm.

### Step 11.1: Write structured logs and a metric

Replace the order code with this version. It logs each result with its fields, and records the value of each order.

::: python
Save this as `orders.py`:

```python
import json
import logging
import os
import time

import boto3
from botocore.exceptions import ClientError
from pricing import total_cents

logger = logging.getLogger()
table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])


def record_metric(value):
    print(json.dumps({
        "_aws": {
            "Timestamp": int(time.time() * 1000),
            "CloudWatchMetrics": [{
                "Namespace": "DvaLab",
                "Dimensions": [["Service"]],
                "Metrics": [{"Name": "OrderValueCents", "Unit": "None"}],
            }],
        },
        "Service": "orders",
        "OrderValueCents": value,
    }))


def save_order(order):
    if not order.get("orderId") or not order.get("items"):
        raise ValueError("orderId and items are required")
    total = total_cents(order["items"])
    try:
        table.put_item(
            Item={"orderId": order["orderId"], "totalCents": total},
            ConditionExpression="attribute_not_exists(orderId)",
        )
    except ClientError as error:
        if error.response["Error"]["Code"] != "ConditionalCheckFailedException":
            raise
        logger.info("duplicate order", extra={"orderId": order["orderId"]})
        return {"orderId": order["orderId"], "duplicate": True}
    logger.info("order saved", extra={"orderId": order["orderId"], "totalCents": total})
    record_metric(total)
    return {"orderId": order["orderId"], "totalCents": total, "duplicate": False}
```
:::

::: node
Save this as `orders.mjs`:

```javascript
import { DynamoDBClient } from "@aws-sdk/client-dynamodb";
import { DynamoDBDocumentClient, PutCommand } from "@aws-sdk/lib-dynamodb";
import { InvalidOrder, getTotalCents } from "/opt/nodejs/pricing.mjs";

export { InvalidOrder };

const client = DynamoDBDocumentClient.from(new DynamoDBClient({}));

function recordMetric(value) {
  process.stdout.write(JSON.stringify({
    _aws: {
      Timestamp: Date.now(),
      CloudWatchMetrics: [{
        Namespace: "DvaLab",
        Dimensions: [["Service"]],
        Metrics: [{ Name: "OrderValueCents", Unit: "None" }],
      }],
    },
    Service: "orders",
    OrderValueCents: value,
  }) + "\n");
}

export async function saveOrder({ orderId, items }) {
  if (!orderId || !items?.length) {
    throw new InvalidOrder("orderId and items are required");
  }
  const totalCents = getTotalCents(items);
  try {
    await client.send(new PutCommand({
      TableName: process.env.TABLE_NAME,
      Item: { orderId, totalCents },
      ConditionExpression: "attribute_not_exists(orderId)",
    }));
  } catch (error) {
    if (error.name !== "ConditionalCheckFailedException") throw error;
    console.info({ message: "duplicate order", orderId });
    return { orderId, duplicate: true };
  }
  console.info({ message: "order saved", orderId, totalCents });
  recordMetric(totalCents);
  return { orderId, totalCents, duplicate: false };
}
```

The metric uses `process.stdout.write` because, with JSON logs, `console.log` would wrap it inside another JSON object, and CloudWatch wouldn't recognise it.
:::

::: rust
Save this as `src/metrics.rs`:

```rust
use std::time::{SystemTime, UNIX_EPOCH};

use serde_json::json;

pub fn record_order_value(cents: i64) {
    let now = SystemTime::now().duration_since(UNIX_EPOCH).unwrap_or_default().as_millis() as u64;
    let metric = json!({
        "_aws": {
            "Timestamp": now,
            "CloudWatchMetrics": [{
                "Namespace": "DvaLab",
                "Dimensions": [["Service"]],
                "Metrics": [{ "Name": "OrderValueCents", "Unit": "None" }],
            }],
        },
        "Service": "orders",
        "OrderValueCents": cents,
    });
    println!("{metric}");
}
```

Then add the new file to your library, and call it from the order code:

```bash
echo "pub mod metrics;" >> src/lib.rs
perl -pi -e 's|^(\s+)return Ok\(json!\(\{ "orderId": order.id, "duplicate": true.*$|$1tracing::info!(orderId = order.id, "duplicate order");\n$&|; s|^    Ok\(json!\(\{ "orderId": order.id, "totalCents".*$|    tracing::info!(orderId = order.id, totalCents = order.total_cents, "order saved");\n    crate::metrics::record_order_value(order.total_cents);\n$&|' src/orders.rs
tail -n 28 src/orders.rs
```

The command adds a `tracing::info!` line before each result, and records the metric for a new order. `tracing` is the standard Rust library for structured logs.
:::

The metric is JSON in the **embedded metric format**. CloudWatch turns it into a metric by itself, so the function makes no extra API call and needs no extra permission.

### Step 11.2: Turn on JSON logs and tracing

Let the role send traces to X-Ray, and give IAM a few seconds to apply it:

```bash
aws iam attach-role-policy --role-name dva-lab-role \
  --policy-arn arn:aws:iam::aws:policy/AWSXRayDaemonWriteAccess
sleep 15
```

Turn on JSON logs and tracing:

```bash
aws lambda update-function-configuration --function-name dva-lab-orders \
  --logging-config LogFormat=JSON,ApplicationLogLevel=INFO,SystemLogLevel=INFO \
  --tracing-config Mode=Active --query "[LoggingConfig, TracingConfig]"
```

Wait for the update to finish:

```bash
aws lambda wait function-updated-v2 --function-name dva-lab-orders
```

Deploy the new code:

```bash
./deploy.sh dva-lab-orders
```

Save three orders:

```bash
for i in 1 2 3; do
  ./invoke.sh dva-lab-orders "{\"orderId\": \"M$i\", \"items\": [{\"priceCents\": 1000, \"quantity\": $i}]}"
done
```

- `LogFormat=JSON` makes Lambda's own log lines JSON, and tells your language's logging tools to do the same.
- `ApplicationLogLevel=INFO` hides debug messages without a code change.
- `Mode=Active` sends traces to AWS X-Ray, which is why the role needed another policy.

A **trace** follows one request through all services. In your code, you can add two kinds of notes to it:

| | Annotation | Metadata |
| --- | --- | --- |
| Can you search for it? | Yes, for example `annotation.orderId = "M1"` | No |
| For | Order numbers, customer types | Large details that you only want to read |

X-Ray doesn't keep every request. By default, it records the first request of each second and 5% of the rest. This is **sampling**, and it keeps the cost low. So don't be surprised when a request has no trace.

### Step 11.3: Search the logs

Each language places the fields a little differently, so the **Logs Insights** query differs too.

::: python
Save this as `query.txt`:

```sql
filter message = "order saved"
| stats count() as orders, sum(totalCents) as cents
```
:::

::: node
Save this as `query.txt`:

```sql
filter message.message = "order saved"
| stats count() as orders, sum(message.totalCents) as cents
```

Node.js puts the object that you logged inside a field named `message`.
:::

::: rust
Save this as `query.txt`:

```sql
filter fields.message = "order saved"
| stats count() as orders, sum(fields.totalCents) as cents
```

The Rust `tracing` library puts your values inside a field named `fields`.
:::

Wait a minute for the logs to be indexed, then run the query:

```bash
sleep 60
QUERY_ID=$(aws logs start-query --log-group-name /aws/lambda/dva-lab-orders \
  --start-time $(($(date +%s) - 1800)) --end-time $(date +%s) \
  --query-string file://query.txt --query queryId --output text)
```

Give the query a few seconds, then read the results:

```bash
sleep 5
aws logs get-query-results --query-id "$QUERY_ID" --query results
```

You should see 3 orders worth 6000 cents. In plain text logs, you would have to pull those numbers out yourself.

Next, open the CloudWatch console in your Region:

- Under **Metrics**, open the `DvaLab` namespace to find `OrderValueCents`.
- Under **Traces**, open a recent trace to compare Init time with your code's time. To see the DynamoDB call as its own step, the code would also need a tracing library, such as OpenTelemetry.

### Step 11.4: Raise an alarm

Create an alarm that fires on one error in a minute:

```bash
aws cloudwatch put-metric-alarm --alarm-name dva-lab-errors \
  --namespace AWS/Lambda --metric-name Errors \
  --dimensions Name=FunctionName,Value=dva-lab-orders \
  --statistic Sum --period 60 --evaluation-periods 1 \
  --threshold 1 --comparison-operator GreaterThanOrEqualToThreshold \
  --treat-missing-data notBreaching
```

Cause an error:

```bash
./invoke.sh dva-lab-orders '{"fail": true}'
```

Wait two minutes, then check the alarm:

```bash
sleep 120
aws cloudwatch describe-alarms --alarm-names dva-lab-errors \
  --query "MetricAlarms[0].StateValue" --output text
```

It should say `ALARM`, then return to `OK` a few minutes later. `notBreaching` means that quiet periods count as healthy. A real alarm would also notify someone through an SNS topic.

### Step 11.5: One alarm out of two

Whoever is on call at night wants one message, not five. A **composite alarm** watches other alarms:

First create a second alarm, for throttles:

```bash
aws cloudwatch put-metric-alarm --alarm-name dva-lab-throttles \
  --namespace AWS/Lambda --metric-name Throttles \
  --dimensions Name=FunctionName,Value=dva-lab-orders \
  --statistic Sum --period 60 --evaluation-periods 1 \
  --threshold 1 --comparison-operator GreaterThanOrEqualToThreshold \
  --treat-missing-data notBreaching
```

Then create the composite alarm, which watches both:

```bash
aws cloudwatch put-composite-alarm --alarm-name dva-lab-unhealthy \
  --alarm-rule 'ALARM("dva-lab-errors") OR ALARM("dva-lab-throttles")'
```

Check its rule:

```bash
aws cloudwatch describe-alarms --alarm-types CompositeAlarm \
  --alarm-names dva-lab-unhealthy --query "CompositeAlarms[0].AlarmRule"
```

Only `dva-lab-unhealthy` would notify somebody. With `AND`, it would stay quiet until both have fired. A metric with a daily rhythm has no good fixed limit. For that, an alarm can use **anomaly detection**, which learns the usual range.

- [ ] Your query found three orders
- [ ] The alarm went off

> **Exam link:** the `Errors` metric counts failed runs. `Throttles` counts calls that were refused, and those aren't included in `Errors` or `Invocations`.

## Level 12: Rebuild it with AWS SAM

**Goal:** describe the system in one file, and let AWS create it and release it safely.

You have typed many commands. Nobody wants to repeat them for every environment. AWS SAM turns a short template into CloudFormation. Install the [AWS SAM CLI](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html) first.

### Step 12.1: Write the template

The template is the same for every language, because it uses the zip files that you already build. Save this as `template.yaml`:

```yaml
AWSTemplateFormatVersion: "2010-09-09"
Transform: AWS::Serverless-2016-10-31
Description: Order system from the DVA-C03 Lambda lab

Parameters:
  Runtime:
    Type: String

Globals:
  Function:
    Runtime: !Ref Runtime
    Architectures:
      - arm64
    MemorySize: 256
    Timeout: 5
    Tracing: Active
    LoggingConfig:
      LogFormat: JSON
    Layers:
      - !Ref PricingLayer
    Environment:
      Variables:
        TABLE_NAME: !Ref OrdersTable

Resources:
  PricingLayer:
    Type: AWS::Serverless::LayerVersion
    Properties:
      ContentUri: layer.zip

  OrdersTable:
    Type: AWS::Serverless::SimpleTable
    Properties:
      PrimaryKey:
        Name: orderId
        Type: String

  OrdersFunction:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri: dist/dva-lab-orders.zip
      Handler: app.handler
      Policies:
        - DynamoDBWritePolicy:
            TableName: !Ref OrdersTable
      AutoPublishAlias: live
      DeploymentPreference:
        Type: Canary10Percent5Minutes
        Alarms:
          - !Ref OrdersErrors

  OrdersErrors:
    Type: AWS::CloudWatch::Alarm
    Properties:
      Namespace: AWS/Lambda
      MetricName: Errors
      Dimensions:
        - Name: FunctionName
          Value: !Ref OrdersFunction
        - Name: Resource
          Value: !Sub "${OrdersFunction}:live"
      Statistic: Sum
      Period: 60
      EvaluationPeriods: 1
      Threshold: 1
      ComparisonOperator: GreaterThanOrEqualToThreshold
      TreatMissingData: notBreaching

  JobsDeadLetterQueue:
    Type: AWS::SQS::Queue

  JobsQueue:
    Type: AWS::SQS::Queue
    Properties:
      VisibilityTimeout: 30
      RedrivePolicy:
        deadLetterTargetArn: !GetAtt JobsDeadLetterQueue.Arn
        maxReceiveCount: 5

  WorkerFunction:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri: dist/dva-lab-worker.zip
      Handler: worker.handler
      Policies:
        - DynamoDBWritePolicy:
            TableName: !Ref OrdersTable
      Events:
        Jobs:
          Type: SQS
          Properties:
            Queue: !GetAtt JobsQueue.Arn
            BatchSize: 10
            FunctionResponseTypes:
              - ReportBatchItemFailures
```

- `Globals` holds the settings that both functions share. `Runtime` is a parameter, so one template works for any language.
- SAM creates a **separate role** for each function, and `DynamoDBWritePolicy` limits it to this one table.
- `Events` creates the event source mapping, along with the permission to read the queue.
- `AutoPublishAlias` publishes a version and moves the `live` alias each time the code changes.
- `DeploymentPreference` asks CodeDeploy to send 10% of traffic to the new version for 5 minutes, then the rest. If the alarm goes off, it rolls back.

### Step 12.2: Check and deploy

Package the code:

```bash
./build.sh
```

Check the template for mistakes:

```bash
sam validate --lint --region "$AWS_REGION"
```

Deploy the stack:

```bash
sam deploy --stack-name dva-lab-sam --region "$AWS_REGION" \
  --parameter-overrides "Runtime=$RUNTIME" \
  --resolve-s3 --capabilities CAPABILITY_IAM --no-confirm-changeset
```

Call the new function:

```bash
sam remote invoke OrdersFunction --stack-name dva-lab-sam --region "$AWS_REGION" \
  --event '{"orderId": "S1", "items": [{"priceCents": 2000, "quantity": 2}]}'
```

- `--resolve-s3` creates a bucket for your code.
- `--capabilities CAPABILITY_IAM` confirms that you know the template creates roles.
- In most SAM projects, `CodeUri` points to a source folder, and `sam build` installs the libraries and packages the code. This lab already has a build script, so it isn't needed.

### Step 12.3: Watch a canary release

Change the release name in your code to `"three"`:

```bash
perl -pi -e 's/"two"/"three"/' "$SOURCE"
```

Package the code:

```bash
./build.sh
```

Deploy the stack again:

```bash
sam deploy --stack-name dva-lab-sam --region "$AWS_REGION" \
  --parameter-overrides "Runtime=$RUNTIME" \
  --resolve-s3 --capabilities CAPABILITY_IAM --no-confirm-changeset
```

This takes more than 5 minutes, because CodeDeploy is waiting. While it runs, open CodeDeploy in the console and watch the traffic move. This is Level 9 done for you, with the alarm deciding whether to roll back.

- [ ] One command created the whole system
- [ ] You watched CodeDeploy move the traffic

> **Exam link:** `Canary` moves traffic in two steps, `Linear` moves it in equal steps, and `AllAtOnce` moves it all immediately. `Transform: AWS::Serverless-2016-10-31` is what makes a template a SAM template.

## When something goes wrong

| What you see | Likely cause | What to do |
| --- | --- | --- |
| `cannot be assumed by Lambda` | The new role hasn't spread yet, or its trust policy is wrong | Wait 10 seconds and try again, then check `trust.json` |
| `ResourceConflictException` | An update is still in progress | Run the `wait` command, then try again |
| `Unable to import module`, `Cannot find module` or `the pricing layer is missing` | A file is missing from the zip, or the layer has the wrong folder | Check with `unzip -l` |
| `Runtime.InvalidEntrypoint` or `exec format error` | The program was built for the wrong processor, or `bootstrap` is missing | For Rust, build with `--arm64` and check that the function uses `arm64` |
| An error that names `TABLE_NAME` | An environment variable is missing | Set it again. Remember that `--environment` replaces them all |
| `AccessDeniedException` | The execution role is missing an action or a resource | Copy both from the error message into the policy |
| `Task timed out` | A slow dependency, too little CPU, or no network route in a VPC | Find the slow part before you raise the timeout |
| `TooManyRequestsException` | Concurrency is used up, or reserved concurrency is 0 | Check the function's limit and the account's limit |
| Messages are processed twice | The visibility timeout is too short, or it is a normal repeat delivery | Use six times the function timeout, and keep the code idempotent |

## Clean up

Run this from the `~/dva-lambda-lab` folder. It deletes only what the lab created. If you skipped a level, ignore the "not found" messages for it.

### Step 1: Delete the SAM system

```bash
sam delete --stack-name dva-lab-sam --region "$AWS_REGION" --no-prompts
```

SAM's own bucket, in the stack `aws-sam-cli-managed-default`, stays for future projects.

### Step 2: Delete the queue connection and functions

```bash
for id in $(aws lambda list-event-source-mappings --function-name dva-lab-worker \
  --query "EventSourceMappings[].UUID" --output text); do
  aws lambda delete-event-source-mapping --uuid "$id"
done
for name in dva-lab-orders dva-lab-worker dva-lab-api; do
  aws lambda delete-function --function-name "$name"
  aws logs delete-log-group --log-group-name "/aws/lambda/$name"
done
aws lambda delete-layer-version --layer-name dva-lab-pricing --version-number 1
```

Deleting a function also removes its versions, aliases and URL. If you published the layer more than once, delete each version.

### Step 3: Delete the data, queues and alarm

```bash
aws dynamodb delete-table --table-name dva-lab-orders
for url in "$FAILURES_URL" "$JOBS_URL" "$JOBS_DLQ_URL"; do
  aws sqs delete-queue --queue-url "$url"
done
aws cloudwatch delete-alarms --alarm-names dva-lab-unhealthy
aws cloudwatch delete-alarms --alarm-names dva-lab-errors dva-lab-throttles
```

### Step 4: Delete the role

A role can be deleted only after its policies are removed.

```bash
for policy in service-role/AWSLambdaBasicExecutionRole \
  service-role/AWSLambdaSQSQueueExecutionRole AWSXRayDaemonWriteAccess; do
  aws iam detach-role-policy --role-name dva-lab-role \
    --policy-arn "arn:aws:iam::aws:policy/$policy"
done
for policy in save-orders send-failures; do
  aws iam delete-role-policy --role-name dva-lab-role --policy-name "$policy"
done
aws iam delete-role --role-name dva-lab-role
```

### Step 5: Check that nothing is left

```bash
aws lambda list-functions \
  --query "Functions[?starts_with(FunctionName, 'dva-lab')].FunctionName"
aws sqs list-queues --queue-name-prefix dva-lab
```

Both should come back empty. A deleted queue can still be listed for up to a minute.

- [ ] No lab functions or queues are left
- [ ] You checked the billing page a day later

## Flashcards

- What three things does every function need? :: Code, a runtime (or container image) and an execution role.
- A synchronous call returns `StatusCode` 200. Did the code succeed? :: Not necessarily. Check `FunctionError` as well.
- What does only the first `REPORT` line show after a cold start? :: `Init Duration`.
- Which setting gives a function more CPU? :: Memory.
- Where does code go inside a layer's zip file? :: For Python, in a folder named `python`. For Node.js, in `nodejs`.
- Which runtime does a Rust function use? :: The OS-only runtime `provided.al2023`, which runs a program named `bootstrap`.
- How many times does Lambda retry an asynchronous function error by default? :: Twice, after 1 minute and then 2 minutes.
- What must you switch on before Lambda uses `batchItemFailures`? :: `ReportBatchItemFailures` on the event source mapping.
- How do you stop a function quickly without deleting it? :: Set its reserved concurrency to 0.
- How does the embedded metric format create a metric? :: The function logs specially shaped JSON, and CloudWatch extracts the metric.
- Which two SAM settings give you a canary release? :: `AutoPublishAlias` and `DeploymentPreference`.

## Sources

- [Create your first Lambda function](https://docs.aws.amazon.com/lambda/latest/dg/getting-started.html)
- [Lambda quotas](https://docs.aws.amazon.com/lambda/latest/dg/gettingstarted-limits.html)
- [Building Lambda functions with Rust](https://docs.aws.amazon.com/lambda/latest/dg/lambda-rust.html)
- [Lambda layers for Node.js](https://docs.aws.amazon.com/lambda/latest/dg/nodejs-layers.html)
- [Logging in Node.js functions](https://docs.aws.amazon.com/lambda/latest/dg/nodejs-logging.html)
- [Lambda layers for Python](https://docs.aws.amazon.com/lambda/latest/dg/python-layers.html)
- [Asynchronous invocation](https://docs.aws.amazon.com/lambda/latest/dg/invocation-async-configuring.html)
- [Using Lambda with Amazon SQS](https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-configure.html)
- [SQS error handling](https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-errorhandling.html)
- [Access control for function URLs](https://docs.aws.amazon.com/lambda/latest/dg/urls-auth.html)
- [Function versions](https://docs.aws.amazon.com/lambda/latest/dg/configuration-versions.html)
- [Lambda concurrency](https://docs.aws.amazon.com/lambda/latest/dg/lambda-concurrency.html)
- [SnapStart](https://docs.aws.amazon.com/lambda/latest/dg/snapstart.html)
- [Logging in Python functions](https://docs.aws.amazon.com/lambda/latest/dg/python-logging.html)
- [Embedded metric format](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/CloudWatch_Embedded_Metric_Format_Specification.html)
- [Gradual deployments with SAM](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/automating-updates-to-serverless-apps.html)

## Question 1

**Domain:** Troubleshooting and Optimization
**Topic:** Errors

A script calls a Lambda function synchronously and checks only that `StatusCode` is 200. Some orders are missing, although every call returned 200.

What should the developer do?

- A. Call the function with `--invocation-type Event`
- B. Check the response for `FunctionError`
- C. Increase the function's reserved concurrency
- D. Publish a version and call it through an alias

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** For a synchronous call, 200 means that Lambda ran the function. If the code raised an error, `FunctionError` is set and the payload describes it. An asynchronous call would hide the result completely. Concurrency affects throttling, which returns 429. Versions and aliases don't change how errors are reported.

</details>

## Question 2

**Domain:** Development with AWS Services
**Topic:** Amazon SQS

A function reads batches of 10 messages from an SQS queue. Its code returns `batchItemFailures` for messages that fail, but those messages disappear and never reach the dead-letter queue.

What is the MOST likely cause?

- A. `ReportBatchItemFailures` isn't set on the event source mapping
- B. The dead-letter queue must be configured on the function
- C. The visibility timeout is six times the function timeout
- D. The function needs provisioned concurrency to process batches

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Without that setting, Lambda ignores the returned list. The function finished without an error, so the whole batch is deleted. For SQS, the dead-letter queue belongs on the source queue. A visibility timeout of six times the function timeout is the recommended value. Provisioned concurrency only reduces cold starts.

</details>

## Question 3

**Domain:** Security
**Topic:** Function URLs

A function URL uses the `AWS_IAM` auth type. An application in the same account signs its requests correctly but still receives 403 responses.

What should the developer do?

- A. Change the auth type to `NONE` and check requests in the code
- B. Add the permissions to the function's execution role
- C. Allow the caller to use `lambda:InvokeFunctionUrl` and `lambda:InvokeFunction`
- D. Create an API key and send it in a request header

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** A valid signature proves who the caller is, but the caller also needs permission. In the same account, its IAM policy can grant both actions. The execution role controls what the function can do, not who can call it. Changing to `NONE` removes the protection. Function URLs don't support API keys.

</details>

## Question 4

**Domain:** Testing and Deployment
**Topic:** AWS SAM

A team wants each deployment to send 10% of traffic to the new function code, wait 5 minutes, and roll back automatically if errors rise. The application uses AWS SAM.

Which settings are needed? (Select TWO.)

- A. `ReservedConcurrentExecutions` set to 10
- B. `AutoPublishAlias` with an alias name
- C. A function URL for each version
- D. `DeploymentPreference` with a canary type and an alarm
- E. A second stack that contains the new code

<details>
<summary>Answer</summary>

**Answer:** B, D

**Explanation:** `AutoPublishAlias` publishes a version and manages the alias. `DeploymentPreference` tells CodeDeploy how to move the traffic and which alarm triggers a rollback. Reserved concurrency limits the number of executions and doesn't split traffic. Separate URLs or stacks would make the clients choose which version to call.

</details>

## Question 5

**Domain:** Troubleshooting and Optimization
**Topic:** Performance

A function resizes images and takes 9 seconds with 256 MB of memory. It uses only 120 MB and makes no network calls while resizing. Users want a faster result.

What should the developer try FIRST?

- A. Reduce the memory to 128 MB to match what it uses
- B. Increase the function's timeout to 30 seconds
- C. Move the image library into a layer
- D. Increase the memory and measure the duration again

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** The work is limited by CPU, and Lambda gives more CPU to functions with more memory. The cost may stay about the same, because the function runs for less time. Less memory would make it slower. A longer timeout only allows slow runs to finish. A layer changes the packaging, not the speed.

</details>
