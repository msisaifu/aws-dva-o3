# AWS Lambda lab in the AWS console

**Domains:** Development with AWS Services, Security, Testing and Deployment, Troubleshooting and Optimization

This is the console version of the Lambda lab. You will build the same small order function by clicking instead of typing commands, with a real screenshot for each important screen. All the code is in **Python, Node.js and Rust**.

```flow
**Levels 1 to 2:** create a function | test it | read its logs
**Level 3:** fix a timeout, and buy more CPU with memory
**Level 4:** save orders in DynamoDB with one narrow permission
**Levels 5 to 6:** release safely, roll back, monitor and stop
```

The console is the quickest way to see how the parts fit together. The [CLI version](lambda.html) goes further, with layers, queues, a web address and AWS SAM. Doing both is good practice, but clean up one before you start the other, because they use the same names.

## Objectives

- [ ] Create a narrow execution role, and choose it when you create a function
- [ ] Edit, deploy and test code in the browser
- [ ] Recognise a cold start, a timeout and a missing permission on screen
- [ ] Allow one action on one table
- [ ] Split traffic between two versions, and roll back
- [ ] Read a function's metrics, and stop it in an emergency

## Level 0: Get ready

### What you need

- An AWS account that you use for learning, never one that runs real systems
- An IAM identity that can manage Lambda, IAM, DynamoDB and CloudWatch Logs. Don't use the root user.
- A web browser. For Rust, you also need a terminal.

> **Choose your language** with the buttons at the top: Python, Node.js or Rust. The screenshots show Python, but the screens are almost the same for all three.

::: python
Nothing to install. You will write Python in the console's code editor.
:::

::: node
Nothing to install. You will write JavaScript in the console's code editor.
:::

::: rust
The console can't edit or compile Rust. You will build a zip file on your computer and upload it. Install [Rust](https://www.rust-lang.org/tools/install) and [Cargo Lambda](https://www.cargo-lambda.info/guide/installation.html), then check both with `cargo lambda --version`.
:::

> **Cost:** this lab uses very little, and usually fits in the Lambda, DynamoDB and CloudWatch free usage if your account has it. Finish with the clean-up.

### Step 0.1: Choose your Region

1. Sign in to the AWS console.
2. Open the Region menu at the top right, and choose **Asia Pacific (Singapore)**, `ap-southeast-1`. Any Region works if you stay in it.

> **Lambda and DynamoDB belong to a Region, but IAM is global.** If something you made has disappeared, check the Region menu first. IAM pages show **Global** there.

The screenshots were taken in December 2026. AWS changes the console often, so a button may have moved. Account numbers in them are replaced with the example number `111122223333`.

- [ ] The Region menu shows Singapore

## Level 1: Your first function

**Goal:** run your own code in AWS, using a role that can do very little.

A function needs **code**, a **runtime** to run it, and an **execution role** that says what it may do. Make the role first.

### Step 1.1: Create the execution role

1. Type `IAM` in the search box at the top, and open **IAM**.
2. Choose **Roles**, then **Create role**.
3. Keep **AWS service**. Under **Service or use case**, choose **Lambda**. Then choose **Next**.

![Step 1 says who may use the role. Choosing Lambda writes the trust policy for you.](images/lambda/role-trust.webp)

4. Search for `AWSLambdaBasicExecutionRole`, tick it, and choose **Next**. It lets the function write logs to CloudWatch, and nothing else.

![Step 2 says what the role may do. One small AWS managed policy is enough for now.](images/lambda/role-policy.webp)

5. Name the role `dva-lab-role`, and choose **Create role**.

![Step 3 names the role. The trust policy at the bottom allows the Lambda service to assume it.](images/lambda/role-name.webp)

> **Exam link:** the trust policy controls **who can assume** the role. The permissions policy controls **what the role can do**.

### Step 1.2: Create the function

1. Search for `Lambda`, open it, and check that the Region is still Singapore.
2. Choose **Functions**, then the button to create an event function. Keep **Author from scratch**.
3. Name the function `dva-lab-orders`, and choose the runtime below.

::: python
Choose **Python 3.13**. It is under **Other supported** in the list.
:::

::: node
Choose **Node.js 24.x**. It is under **Other supported** in the list.
:::

::: rust
Choose **Amazon Linux 2023**, which the list describes as an OS-only runtime for Go, Rust and C++. In the CLI, its name is `provided.al2023`.
:::

![The name and the runtime. The note above the runtime list says which languages the code editor supports.](images/lambda/create-name.webp)

4. Open **Additional settings**, and turn on **ARM64 architecture**. It runs the function on AWS Graviton processors, which cost less per millisecond.

![Additional settings, with ARM64 turned on. Custom execution role is beside it, and is still off here.](images/lambda/create-arm64.webp)

5. Turn on **Custom execution role**. **Don't skip this step.** A panel opens at the bottom.

![The default choice, Automatic permissions. Don't keep it.](images/lambda/role-automatic.webp)

Read the blue message. If your account has IAM **role manager** turned on, the console creates a role that can use most AWS services. It is off in most accounts, but on by default in some newer ones. When this lab was tested, the new role was called `PowerUserRole` and had the `PowerUserAccess` policy. If your code had a security hole, an attacker could do almost anything in the account. A function that only writes logs doesn't need that.

6. Choose **Use existing role**, select `dva-lab-role`, and choose **Save**.

![The narrow role that you made in Step 1.1.](images/lambda/role-existing.webp)

7. Choose the button at the bottom to create the function.

![The new function. The tabs below the diagram are Code, Test, Monitor, Configuration, Aliases and Versions.](images/lambda/created.webp)

To check the role at any time, open **Configuration**, then **Permissions**. You should see `dva-lab-role`.

### Step 1.3: Add the code and deploy it

::: python
Open the **Code** tab. Replace everything in `lambda_function.py` with this:

```python
def lambda_handler(event, context):
    name = event.get("name", "world")
    return {"message": f"Hello, {name}!"}
```

Choose **Deploy**. The function's handler is `lambda_function.lambda_handler`: the file, then the function in it.
:::

::: node
Open the **Code** tab. Replace everything in `index.mjs` with this:

```javascript
export const handler = async (event) => {
  const name = event.name ?? "world";
  return { message: `Hello, ${name}!` };
};
```

Choose **Deploy**. The function's handler is `index.handler`: the file, then the function it exports.
:::

::: rust
In a terminal, make a project folder:

```bash
mkdir -p ~/dva-lambda-console/src/bin
cd ~/dva-lambda-console
```

Save this as `Cargo.toml`:

```toml
[package]
name = "dva-lab"
version = "0.1.0"
edition = "2024"

[dependencies]
aws-config = "1"
aws-sdk-dynamodb = "1"
lambda_runtime = "1"
serde_json = "1"
sha2 = "0.10"
tokio = { version = "1", features = ["macros", "time"] }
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

Build it for ARM64 Linux:

```bash
cargo lambda build --release --arm64 --output-format zip
```

In the console, open the **Code** tab, choose **Update**, then **Update from a .zip file**. Upload `target/lambda/dva-lab-orders/bootstrap.zip` and save. **From now on, "deploy" means build and upload again.** The first build takes a few minutes.
:::

![Changed code that isn't live yet. The word Undeployed is beside the Deploy heading.](images/lambda/undeployed.webp)

**Saving isn't deploying.** Until you deploy, a test runs the old code. When it is done, `Undeployed` changes to `Current`.

### Step 1.4: Test it

1. Open the **Test** tab. Keep **Create new event** and **Synchronous**.
2. Replace the **Event JSON** with this:

```json
{"name": "Ayesha"}
```

![The event is the input that your function receives.](images/lambda/test-event.webp)

3. Choose **Test**, then open **Details**.

![The response, and a summary of the run.](images/lambda/test-result.webp)

You should see `"message": "Hello, Ayesha!"`. The **Function version** is `$LATEST`, the working copy that you edit.

- [ ] You see your own name in the response
- [ ] Configuration, Permissions shows `dva-lab-role`

## Level 2: Logs and cold starts

**Goal:** see what happens inside the function, and when Lambda reuses an environment.

### Step 2.1: Add some logging

Replace your code with this version, and deploy it. It also has a few parts that you will use in Level 3.

::: python
```python
import hashlib
import os
import time

print("INIT: runs once for each environment")
GREETING = os.environ.get("GREETING", "Hello")
calls = 0


def lambda_handler(event, context):
    global calls
    calls += 1
    print(f"INVOKE: call {calls}")
    time.sleep(event.get("sleep", 0))
    started = time.time()
    digest = b"lab"
    for _ in range(event.get("work", 0)):
        digest = hashlib.sha256(digest).digest()
    return {
        "message": f"{GREETING}, {event.get('name', 'world')}!",
        "calls": calls,
        "memoryMb": int(context.memory_limit_in_mb),
        "workMs": round((time.time() - started) * 1000),
    }
```
:::

::: node
```javascript
import { createHash } from "node:crypto";
import { setTimeout as wait } from "node:timers/promises";

console.log("INIT: runs once for each environment");
const GREETING = process.env.GREETING ?? "Hello";
let calls = 0;

export const handler = async (event, context) => {
  calls += 1;
  console.log(`INVOKE: call ${calls}`);
  await wait((event.sleep ?? 0) * 1000);
  const started = Date.now();
  let digest = Buffer.from("lab");
  for (let i = 0; i < (event.work ?? 0); i++) {
    digest = createHash("sha256").update(digest).digest();
  }
  return {
    message: `${GREETING}, ${event.name ?? "world"}!`,
    calls,
    memoryMb: Number(context.memoryLimitInMB),
    workMs: Date.now() - started,
  };
};
```
:::

::: rust
Replace everything in `src/bin/dva-lab-orders.rs`:

```rust
use std::sync::atomic::{AtomicU32, Ordering};
use std::time::{Duration, Instant};

use lambda_runtime::{Error, LambdaEvent, run, service_fn};
use serde_json::{Value, json};
use sha2::{Digest, Sha256};

static CALLS: AtomicU32 = AtomicU32::new(0);

async fn handler(event: LambdaEvent<Value>) -> Result<Value, Error> {
    let calls = CALLS.fetch_add(1, Ordering::Relaxed) + 1;
    println!("INVOKE: call {calls}");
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
        "calls": calls,
        "memoryMb": event.context.env_config.memory,
        "workMs": started.elapsed().as_millis() as u64,
    }))
}

#[tokio::main]
async fn main() -> Result<(), Error> {
    println!("INIT: runs once for each environment");
    run(service_fn(handler)).await
}
```

`black_box` stops the compiler from removing work whose result is never used.
:::

### Step 2.2: Compare a cold start with a warm one

1. On the **Test** tab, choose **Test**, open **Details**, and scroll down to **Log output**.

![The first call. INIT ran, and the REPORT line includes an Init Duration of 85.36 ms.](images/lambda/cold-start.webp)

2. Choose **Test** again within a minute or so.

![The second call. There is no INIT line and no Init Duration, and the counter went up to 2.](images/lambda/warm-start.webp)

The first call was a **cold start**: Lambda made an environment, loaded your code and ran everything outside the handler. The second call reused that environment, so the variable `calls` was still there.

- Put slow setup, such as SDK clients, **outside** the handler, so that warm calls skip it.
- Never keep a user's data in such a variable. The next call may be for somebody else, or may run in another environment.
- `Billed Duration` was 88 ms for the first call and 2 ms for the second. The setup time was billed too.

### Step 2.3: Find the logs, and stop them piling up

The console shows only the last 4 KB. Everything is in CloudWatch Logs.

1. On the **Monitor** tab, choose **View CloudWatch logs**. The log group is `/aws/lambda/dva-lab-orders`, and its **Retention** is **Never expire**.
2. Choose **Actions**, then **Edit retention setting**.
3. Choose **1 week (7 days)**, then **Save**.

![The log group after the change. Retention is now 1 week.](images/lambda/retention.webp)

Logs that never expire keep adding to your bill.

- [ ] You can point to the line that proves a cold start
- [ ] The log group keeps its logs for one week

> **Exam link:** no logs at all usually means that the execution role can't write them. Look for `AWSLambdaBasicExecutionRole`.

## Level 3: Memory, timeout and environment variables

**Goal:** fix a timeout, and see what memory really buys.

### Step 3.1: Cause a timeout

On the **Test** tab, use this event. It makes the function wait for five seconds, like a slow service would.

```json
{"sleep": 5}
```

![The default timeout is 3 seconds, so Lambda stopped the function.](images/lambda/timeout.webp)

### Step 3.2: Measure some CPU work

Use this event, and write down `workMs`:

```json
{"work": 200000}
```

![With 128 MB of memory, this Python function needed 1,958 ms.](images/lambda/work-128.webp)

### Step 3.3: Change the settings

1. Open **Configuration**, then **General configuration**, and choose **Edit**.
2. Set **Memory** to `1024` MB and **Timeout** to `0` min `10` sec. Check that the role is `dva-lab-role`, and choose **Save**.

![Memory, timeout and role are on one page. There is no CPU setting.](images/lambda/settings.webp)

3. Under **Configuration**, open **Environment variables**, and choose **Edit**, then **Add environment variable**.
4. Enter the key `GREETING` and the value `Welcome`, and choose **Save**.

![Environment variables change how the code behaves without changing the code.](images/lambda/env.webp)

### Step 3.4: Test again

Run `{"work": 200000}` once more.

![With 1,024 MB, the same work took 231 ms. The greeting has changed too.](images/lambda/work-1024.webp)

It was about eight times faster, although the code needs almost no memory. **CPU grows with memory**, and one full vCPU arrives at 1,769 MB. Your numbers will differ, and Rust is much faster at both sizes.

Now run `{"sleep": 5}` again. It succeeds, because the timeout is 10 seconds.

- [ ] You fixed the timeout with configuration only
- [ ] You can explain why more memory made the function faster

> **Exam link:** the default timeout is 3 seconds and the maximum is 30 minutes. Older courses say 15 minutes. "CPU-bound" points to more memory. A function that is only waiting won't get much faster.

## Level 4: Save data with least privilege

**Goal:** meet a missing permission, and add exactly that one.

### Step 4.1: Create a table

1. Search for `DynamoDB`, open it, and check the Region.
2. Choose **Tables**, then **Create table**.
3. Name the table `dva-lab-orders`, and type `orderId` as the partition key. Keep the type **String**, because it must match your data.
4. Keep **Default settings**, which include on-demand capacity: you pay per request. Choose **Create table**, and wait until the status is **Active**.

![A table needs only a name and a primary key. The key's name is case-sensitive.](images/lambda/table.webp)

### Step 4.2: Save an order

Replace your code with this version, and deploy it.

::: python
```python
import os

import boto3
from botocore.exceptions import ClientError

RELEASE = "one"
table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])


def lambda_handler(event, context):
    total = sum(item["priceCents"] * item["quantity"] for item in event["items"])
    item = {"orderId": event["orderId"], "totalCents": total}
    result = {"release": RELEASE, "orderId": event["orderId"], "duplicate": False}
    try:
        table.put_item(Item=item, ConditionExpression="attribute_not_exists(orderId)")
    except ClientError as error:
        if error.response["Error"]["Code"] != "ConditionalCheckFailedException":
            raise
        result["duplicate"] = True
    return result
```
:::

::: node
```javascript
import { DynamoDBClient } from "@aws-sdk/client-dynamodb";
import { DynamoDBDocumentClient, PutCommand } from "@aws-sdk/lib-dynamodb";

const RELEASE = "one";
const client = DynamoDBDocumentClient.from(new DynamoDBClient({}));

export const handler = async ({ orderId, items }) => {
  const totalCents = items.reduce((sum, item) => sum + item.priceCents * item.quantity, 0);
  const result = { release: RELEASE, orderId, duplicate: false };
  try {
    await client.send(new PutCommand({
      TableName: process.env.TABLE_NAME,
      Item: { orderId, totalCents },
      ConditionExpression: "attribute_not_exists(orderId)",
    }));
  } catch (error) {
    if (error.name !== "ConditionalCheckFailedException") throw error;
    result.duplicate = true;
  }
  return result;
};
```
:::

::: rust
Replace everything in `src/bin/dva-lab-orders.rs`:

```rust
use aws_config::BehaviorVersion;
use aws_sdk_dynamodb::{Client, error::DisplayErrorContext, types::AttributeValue};
use lambda_runtime::{Error, LambdaEvent, run, service_fn};
use serde_json::{Value, json};

const RELEASE: &str = "one";

async fn handler(client: &Client, event: LambdaEvent<Value>) -> Result<Value, Error> {
    let order = event.payload;
    let id = order["orderId"].as_str().ok_or("orderId is required")?;
    let items = order["items"].as_array().ok_or("items are required")?;
    let total: i64 = items
        .iter()
        .map(|item| item["priceCents"].as_i64().unwrap_or(0) * item["quantity"].as_i64().unwrap_or(0))
        .sum();
    let result = client
        .put_item()
        .table_name(std::env::var("TABLE_NAME")?)
        .item("orderId", AttributeValue::S(id.to_string()))
        .item("totalCents", AttributeValue::N(total.to_string()))
        .condition_expression("attribute_not_exists(orderId)")
        .send()
        .await;
    let duplicate = match result {
        Ok(_) => false,
        Err(error) if error.as_service_error().is_some_and(|e| e.is_conditional_check_failed_exception()) => true,
        Err(error) => return Err(DisplayErrorContext(error).to_string().into()),
    };
    Ok(json!({ "release": RELEASE, "orderId": id, "duplicate": duplicate }))
}

#[tokio::main]
async fn main() -> Result<(), Error> {
    let client = Client::new(&aws_config::load_defaults(BehaviorVersion::latest()).await);
    run(service_fn(|event| handler(&client, event))).await
}
```

`DisplayErrorContext` prints the whole reason. On its own, an SDK error prints only `service error`.
:::

![The order code in the editor. Choose Deploy before you test.](images/lambda/order-code.webp)

- The database client is created **outside** the handler, so warm calls reuse it.
- The condition saves an order only if its ID is new. Sending it twice does no harm, which is called being **idempotent**.

Add one more environment variable, as in Step 3.3: the key `TABLE_NAME` with the value `dva-lab-orders`.

### Step 4.3: Run it without permission

Test with this event:

```json
{"orderId": "A1", "items": [{"priceCents": 1250, "quantity": 2}]}
```

![AccessDeniedException names the role, the action and the resource.](images/lambda/access-denied.webp)

Read the message closely. It names the **role** (`dva-lab-role`), the **action** (`dynamodb:PutItem`) and the **resource** (the table's ARN). Your policy needs the last two. The message also says that no **identity-based policy** allows it, so the place to fix it is the role.

### Step 4.4: Allow exactly that

1. Open **Configuration**, then **Permissions**, and choose the role's name. It opens in IAM.
2. Choose **Add permissions**, then **Create inline policy**.

![An inline policy belongs to this one role, and is deleted with it.](images/lambda/add-permissions.webp)

3. Choose **JSON**, and replace the text with this policy. Use **your own account number** instead of `111122223333`. The error message has the full ARN, ready to copy.

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "dynamodb:PutItem",
      "Resource": "arn:aws:dynamodb:ap-southeast-1:111122223333:table/dva-lab-orders"
    }
  ]
}
```

![One action on one table. The function still can't read, delete or scan anything.](images/lambda/policy-json.webp)

4. Choose **Next**, name the policy `save-orders`, and choose **Create policy**.

![The review page sums it up: DynamoDB, Limited: Write, on one table.](images/lambda/policy-name.webp)

### Step 4.5: Test twice

Go back to the function and test the same event.

![The first call saved the order.](images/lambda/order-saved.webp)

Then test it again without changing anything.

![The second call found the same ID, and changed nothing.](images/lambda/order-duplicate.webp)

If you still see `AccessDeniedException`, wait a few seconds and try again. A new permission takes a moment to spread.

To look at the data, open the table in DynamoDB and choose **Explore table items**.

![The saved orders. This picture was taken after Level 5, so it also has the order A2. You should see only A1 for now.](images/lambda/items.webp)

- [ ] You can point to the action and the resource in the error message
- [ ] The repeated order didn't add an item

> **Exam link:** the function uses its **execution role**, not your own permissions. That is why it failed although you can use DynamoDB yourself.

## Level 5: Release safely

**Goal:** send some traffic to a new version, then go back in seconds.

A **version** is a fixed copy of the code and its settings. An **alias** is a name that points to a version. Callers use the alias, so you can change what is behind it.

### Step 5.1: Publish version 1

1. Open the **Versions** tab, and choose **Publish new version**.
2. Type the description `Release one`, and choose **Publish**.

![Publishing copies the code and the configuration. You can't change that version's code later.](images/lambda/publish-version.webp)

The console now shows **Version: 1**. To go back to the function that you can edit, choose `dva-lab-orders` in the path at the top.

### Step 5.2: Publish version 2

1. On the **Code** tab, change the value of `RELEASE` from `one` to `two`, and deploy.
2. Publish another version, with the description `Release two`.

Version 1 still has the old code.

### Step 5.3: Create an alias

1. Go back to the function, open the **Aliases** tab, and choose **Create alias**.
2. Name it `prod`, choose version **1**, and choose **Save**.

![The alias prod points to version 1.](images/lambda/alias.webp)

### Step 5.4: Send half the traffic to version 2

1. On the alias page, choose **Edit** in **General configuration**.
2. Open **Weighted alias**. Choose **2** as the additional version, set its weight to `50`, and choose **Save**.

![Version 1 keeps the other 50%. A real canary release would start with 5% or 10%.](images/lambda/alias-weights.webp)

3. Stay on the alias, open its **Test** tab, and run this event several times:

```json
{"orderId": "A2", "items": [{"priceCents": 1250, "quantity": 2}]}
```

![The path at the top says Alias: prod, and Function version 2 answered.](images/lambda/alias-two.webp)

Sometimes `release` is `one`, and sometimes it is `two`. Lambda chooses at random for each call, so a few calls won't split evenly. When this lab was tested, the first five calls gave `two` once and `one` four times.

### Step 5.5: Roll back

Edit the alias again, set the additional version to **None**, and save. Every call now gets version 1. No code was deployed, and callers changed nothing.

- [ ] Both releases answered through the same alias
- [ ] After the rollback, only `one` answers

> **Exam link:** an alias can point to **at most two versions**, and both must be published. A weighted alias can't use `$LATEST`.

## Level 6: Monitor it and stop it

**Goal:** see the failures you caused, and use the emergency brake.

### Step 6.1: Read the metrics

Open the function's **Monitor** tab, and choose **1h**. New data can take a few minutes to appear.

![Your whole session. The peak in Duration at 3,000 ms is the timeout, and the points in the error graph are the timeout and the missing permission.](images/lambda/monitor.webp)

| Metric | What it tells you |
| --- | --- |
| Invocations | How often the code ran, including runs that failed |
| Duration | How long the handler took, without the cold start. Compare the maximum with the timeout. |
| Errors | Runs that ended with an error or a timeout |
| Throttles | Requests that Lambda refused, because no concurrency was free |

The graphs use UTC unless you change the time zone.

### Step 6.2: Pull the emergency brake

Imagine that a mistake makes the function call itself without end.

1. Choose **Throttle** at the top right, read the message, and choose **Confirm**.

![Throttle sets the function's reserved concurrency to zero.](images/lambda/throttle.webp)

2. On the **Test** tab, choose **Test**.

![Rate Exceeded. Lambda refused the call, so your code never ran.](images/lambda/throttled.webp)

A program that calls the function would get `TooManyRequestsException`, with the status code 429. The **Request quota increase** button wouldn't help here, because you set this limit yourself.

### Step 6.3: Release the brake

1. Choose **Edit concurrency** in the blue message.
2. Choose **Use unreserved account concurrency**, and save.

![Reserve concurrency is 0 here. The number above it is what all the functions in the Region share, and yours may be different.](images/lambda/concurrency.webp)

Test once more to make sure that the function works again.

- [ ] You found the timeout in the Duration graph
- [ ] You stopped the function without deleting it, then started it again

> **Exam link:** reserved concurrency guarantees capacity for one function **and** limits it. It doesn't prevent cold starts. That is what provisioned concurrency is for.

### What to do next

| To learn about | Do this in the [CLI lab](lambda.html) |
| --- | --- |
| Sharing code between functions | Level 5: a layer |
| Asynchronous calls and failed events | Level 6: a destination |
| Processing messages in batches | Level 7: an SQS queue |
| Calling the function from the web | Level 8: a function URL |
| Repeating all of this without clicking | Level 12: an AWS SAM template |

The console is good for learning and for looking at problems. For real systems, use infrastructure as code, so that every change is reviewed and can be repeated.

## When something goes wrong

| What you see | Likely cause | What to do |
| --- | --- | --- |
| The function or table has disappeared | You are in another Region | Choose Singapore in the Region menu |
| The test still runs the old code | The change wasn't deployed, or you are testing a version or alias | Look for `Undeployed`, and check the path at the top |
| The function's role is `PowerUserRole` | **Custom execution role** was off when you created it | Choose `dva-lab-role` in Configuration, General configuration, Edit |
| `Unable to import module` or `Cannot find module` | The file name and the handler don't match | Compare the file with **Handler** in the runtime settings |
| `exec format error` | A Rust program was built for the wrong processor | Build with `--arm64`, and check that the function uses `arm64` |
| An error that names `TABLE_NAME` | The environment variable is missing | Add it under Configuration, Environment variables |
| `AccessDeniedException` | The role is missing an action or a resource, or the ARN has the wrong account or Region | Copy both from the error message into the policy |
| `Rate Exceeded` | The function is throttled | Undo Step 6.2, or check the account's concurrency |

## Clean up

Delete only what this lab created. Read the name in each box before you confirm, because a deletion can't be undone.

1. **Function:** in Lambda, open `dva-lab-orders`, choose **Actions**, then **Delete function**. Its versions and alias go with it.
2. **Logs:** in CloudWatch, open the log group `/aws/lambda/dva-lab-orders`, choose **Actions**, then **Delete log group**. Deleting a function doesn't delete its logs.
3. **Table:** in DynamoDB, choose **Tables**, tick `dva-lab-orders`, and choose **Delete**. You don't need a backup.
4. **Role:** in IAM, choose **Roles**, open `dva-lab-role`, and choose **Delete**. The inline policy goes with it.

> **Did you create the function without a custom execution role?** Then IAM may also have a new `PowerUserRole`. Check its creation date, and make sure that nothing else uses it, before you delete it.

::: python
There is nothing to remove from your computer.
:::

::: node
There is nothing to remove from your computer.
:::

::: rust
You can also delete the folder `dva-lambda-console` in your home folder.
:::

- [ ] No `dva-lab` function, log group, table or role is left
- [ ] You checked the billing page a day later

## Flashcards

- What does **Undeployed** mean in the Lambda code editor? :: You changed the code, but the function still runs the old one.
- Why turn on **Custom execution role** when you create a function? :: So that you choose a narrow role, instead of an automatic one that may be far too powerful.
- Which part of a role says who can assume it? :: The trust policy.
- Which line in the log proves a cold start? :: The `REPORT` line with an `Init Duration`.
- What are Lambda's default and maximum timeouts? :: 3 seconds and 30 minutes.
- What three things does an `AccessDeniedException` message name? :: The role, the action and the resource.
- How many versions can one alias point to? :: Two at most, and both must be published.
- What does the **Throttle** button change? :: It sets the function's reserved concurrency to 0.
- How long are a new function's logs kept? :: For ever, until you set a retention period or delete them.

## Sources

- [Create your first Lambda function](https://docs.aws.amazon.com/lambda/latest/dg/getting-started.html)
- [Defining Lambda function permissions with an execution role](https://docs.aws.amazon.com/lambda/latest/dg/lambda-intro-execution-role.html)
- [Create roles automatically with role manager](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_create_role-manager.html)
- [Lambda runtimes](https://docs.aws.amazon.com/lambda/latest/dg/lambda-runtimes.html)
- [Testing Lambda functions in the console](https://docs.aws.amazon.com/lambda/latest/dg/testing-functions.html)
- [Configure Lambda function timeout](https://docs.aws.amazon.com/lambda/latest/dg/configuration-timeout.html)
- [Configure Lambda function memory](https://docs.aws.amazon.com/lambda/latest/dg/configuration-memory.html)
- [Lambda quotas](https://docs.aws.amazon.com/lambda/latest/dg/gettingstarted-limits.html)
- [Function versions](https://docs.aws.amazon.com/lambda/latest/dg/configuration-versions.html)
- [Weighted aliases](https://docs.aws.amazon.com/lambda/latest/dg/configuring-alias-routing.html)
- [Reserved concurrency](https://docs.aws.amazon.com/lambda/latest/dg/configuration-concurrency.html)
- [Lambda metrics](https://docs.aws.amazon.com/lambda/latest/dg/monitoring-metrics-types.html)

## Question 1

**Domain:** Development with AWS Services
**Topic:** Deploying code

A developer changes a function's code in the Lambda console and runs a test. The response comes from the old code. The editor shows the word `Undeployed`.

What should the developer do?

- A. Increase the function's timeout
- B. Choose Deploy, then test again
- C. Publish a new version, then test again
- D. Wait for the execution environment to expire

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Changes in the editor don't reach the function until they are deployed. Publishing a version copies the code that is already deployed, so it would copy the old code. The timeout has nothing to do with it. Waiting for a new environment would only load the old code again.

</details>

## Question 2

**Domain:** Security
**Topic:** Execution roles

A function only writes logs and puts items into one DynamoDB table. A security review finds that its execution role has the `PowerUserAccess` policy.

Which change follows least privilege?

- A. Keep the role, and encrypt the function's environment variables
- B. Store an IAM user's access keys in the function, and remove the role
- C. Use a role with `AWSLambdaBasicExecutionRole` and a policy that allows `dynamodb:PutItem` on that table
- D. Replace the policy with `AmazonDynamoDBFullAccess`

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The basic policy covers the logs, and the second policy allows one action on one table. Encryption doesn't reduce what the role can do. Access keys are long-lived secrets, and a function should always use its role. Full access to DynamoDB includes every table and every action, and it wouldn't cover the logs.

</details>

## Question 3

**Domain:** Troubleshooting and Optimization
**Topic:** Memory and CPU

A function calculates hashes for two seconds and uses 40 MB of its 128 MB of memory. It calls no other service.

How can the developer make it finish sooner without changing the code?

- A. Increase the memory setting
- B. Increase the timeout
- C. Add reserved concurrency
- D. Increase the ephemeral storage

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Lambda gives a function CPU in proportion to its memory, so more memory speeds up CPU-bound work even if the memory isn't needed. A longer timeout only allows more time. Reserved concurrency controls how many copies run, not how fast each one is. Ephemeral storage is space for files.

</details>

## Question 4

**Domain:** Testing and Deployment
**Topic:** Aliases

A team wants 10% of production requests to use new Lambda code. Callers must not change anything, and going back must take seconds.

What should the team do?

- A. Point callers to `$LATEST`, and deploy the new code
- B. Publish the new version, and give it a weight of 10% on the alias that callers use
- C. Create a second function, and ask 10% of the callers to use it
- D. Set the function's reserved concurrency to 10

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** A weighted alias splits requests between two published versions, and a rollback only changes the alias. `$LATEST` would send every request to the new code. A second function means that callers must change. Reserved concurrency limits how many requests run at once and doesn't choose a version.

</details>

## Question 5

**Domain:** Troubleshooting and Optimization
**Topic:** Throttling

Every call to one function suddenly fails with `TooManyRequestsException`. Other functions in the same account and Region work normally. The function's log group has no new entries.

What is the MOST likely cause?

- A. The function's code has an unhandled error
- B. The function's timeout is too short
- C. The execution role can't write logs
- D. The function's reserved concurrency was set to 0

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** With reserved concurrency at 0, Lambda refuses every call before the code runs, so nothing is logged and only this function is affected. An error in the code or a timeout would leave log entries and wouldn't return 429. A role that can't write logs would explain the silence, but not the throttling.

</details>
