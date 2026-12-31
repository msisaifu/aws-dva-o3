# AWS Lambda lab in the AWS console

**Domains:** Development with AWS Services, Security, Testing and Deployment, Troubleshooting and Optimization

This is the console version of the Lambda lab. You will build the same small order system by clicking instead of typing commands, with a real screenshot for each important screen. **Every level starts with the theory, then you do it in the console.** All the code is in **Python, Node.js and Rust**.

```flow
**Levels 1 to 3:** create a function | read its logs | set memory and timeout
**Level 4:** save orders in DynamoDB with one narrow permission
**Levels 5 to 8:** share code in a layer | handle failures | read a queue | add a web address
**Levels 9 to 10:** release safely, roll back and control concurrency
**Levels 11 to 12:** monitor with logs, traces and alarms | rebuild it all from one template
```

The levels have the same numbers and topics as the [CLI version](lambda.html). Doing both is good practice, but clean up one before you start the other, because they use the same names. You don't have to finish in one day: each level ends with a checklist, so it is easy to stop there.

## Objectives

- [ ] Create a narrow execution role, and choose it when you create a function
- [ ] Recognise a cold start, a timeout and a missing permission on screen
- [ ] Explain synchronous, asynchronous and queue-based invocation, and who retries in each
- [ ] Share code in a layer, and add a queue trigger and a function URL
- [ ] Split traffic between two versions, and roll back
- [ ] Control concurrency, and stop a function in an emergency
- [ ] Find a problem with logs, metrics, traces and an alarm
- [ ] Deploy the system from an AWS SAM template, with a canary release

## Level 0: Get ready

### What you need

- An AWS account that you use for learning, never one that runs real systems
- An IAM identity that can manage Lambda, IAM, DynamoDB, SQS, S3, CloudWatch, X-Ray, CloudFormation and CodeDeploy. Don't use the root user.
- A web browser. For Rust, you also need a terminal.

> **Choose your language** with the tabs on any code block: Python, Node.js or Rust. The screenshots show Python, but the screens are almost the same for all three.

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

### Theory: What Lambda runs

AWS Lambda runs your code without a server for you to manage. You give it a function, something sends the function an **event**, and you pay for the requests and for the time the code runs. When nothing calls it, you pay nothing for running it.

A function needs three things:

| Part | What it is |
| --- | --- |
| Code | A zip file or a container image. The **handler** is the function in your code that Lambda calls. |
| Runtime | The language environment, such as Python 3.13. Rust uses an OS-only runtime, because its program needs no language runtime. |
| Execution role | The IAM role that your code uses to call other AWS services |

There are **two kinds of permission**, and the exam likes to mix them up:

- The **execution role** says what the function may do, such as write logs or save an item.
- A **resource-based policy** on the function says who may call it. S3, SNS and API Gateway need this one.

A role also has two parts. Its **trust policy** says who may use the role, and its **permissions policies** say what the role may do. You make the role first, so that the function starts with very little power.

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

### Theory: The life of an environment

Lambda runs your code inside an **execution environment**: a small, isolated space with the memory you chose. It goes through three phases.

```flow
**Init:** start the runtime, then run the code outside the handler
**Invoke:** run the handler, once for each request
Another request arrives: **reuse** the environment (warm start) | No requests for a while: **Shutdown**
```

- A **cold start** is a call that has to wait for Init. It happens on the first call, after a deployment, and when more requests arrive than there are free environments.
- A **warm start** skips Init, so it is faster.
- One environment handles **one request at a time**. Two requests at the same moment need two environments.
- Reuse is likely, but never guaranteed. Treat variables outside the handler and files in `/tmp` as a cache, not as storage.

Everything the code prints goes to **Amazon CloudWatch Logs**. Each function has a **log group**, and each environment writes its own **log stream** inside it. Lambda adds a `REPORT` line after every call, with the duration, the memory used and, for a cold start, the Init time.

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

### Theory: The settings that matter

| Setting | Values | What to remember |
| --- | --- | --- |
| Memory | 128 MB to 10,240 MB | CPU grows with it. 1,769 MB gives one full vCPU. |
| Timeout | 3 seconds by default, 30 minutes at most | Lambda stops the code when the time is up |
| `/tmp` storage | 512 MB to 10,240 MB | Space for temporary files |
| Environment variables | 4 KB in total | Settings that change without new code |

You pay for **memory multiplied by time**. So more memory costs more for each millisecond, but the function may finish so much sooner that the bill stays about the same, or even falls. This helps code that is busy calculating, which is called **CPU-bound**. It doesn't help code that is only waiting for a database or another service.

Choose a timeout a little above the slowest normal run. A very long timeout hides problems, because you keep paying while a broken call waits.

Environment variables are encrypted when stored, but anyone who can open the function's configuration can read them. Keep passwords in **AWS Secrets Manager** or **Parameter Store**, and put only the secret's name in the variable.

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

### Theory: How a function gets permission

Your code holds no password and no access key. When Lambda starts the function, it **assumes the execution role** and gives the code temporary credentials. The AWS SDK finds them by itself.

```flow
Your code calls DynamoDB
The SDK signs the request with the role's temporary credentials
IAM checks the role's policies: is this **action** allowed on this **resource**?
**Allowed:** the item is saved | **Nothing allows it:** `AccessDeniedException`
```

- Everything is **denied unless a policy allows it**, and an explicit `Deny` always wins.
- **Least privilege** means that you allow only the actions the code uses, on only the resources it needs.
- An **AWS managed policy** is written by AWS and can be shared by many roles. An **inline policy** belongs to one role and is deleted with it.

You will also make the code **idempotent**, which means that the same request can arrive twice without doing the work twice. Many AWS services may deliver an event more than once, so this is important in every level after this one.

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

![The saved orders. This picture was taken after Level 9, so it also has the order A2. You should see only A1 for now.](images/lambda/items.webp)

- [ ] You can point to the action and the resource in the error message
- [ ] The repeated order didn't add an item

> **Exam link:** the function uses its **execution role**, not your own permissions. That is why it failed although you can use DynamoDB yourself.

## Level 5: Share code with a layer

**Goal:** move code that several functions need out of their packages.

### Theory: What a layer is

A **layer** is a zip file that Lambda unpacks into the folder `/opt`. Several functions can use the same layer, so shared code is stored and updated in one place. It can hold libraries, a custom runtime or data files.

| Language | Folder inside the zip | Where the function finds it |
| --- | --- | --- |
| Python | `python/` | `import orders` works by itself |
| Node.js | `nodejs/` | An ES module is imported by its full path, `/opt/nodejs/orders.mjs` |
| Rust | Any folder | The program reads a file, such as `/opt/pricing.json` |

- A layer **version** never changes. To change a layer, publish the next version, and then update each function that should use it.
- A function can have **up to 5 layers**.
- Layers count towards the **250 MB unzipped** limit, so they don't help a package that is too big. Use a container image for that, which can be up to 10 GB.

Rust is compiled into one program, so a layer can't share Rust code. Rust shares code in its library, `src/lib.rs`, and uses the layer only for data.

### Step 5.1: Make the layer's zip file

The console can't build a layer from text, so make one small file on your computer. This code checks an order, refuses large quantities and saves it.

::: python
Make a folder named `python`. Inside it, save this as `orders.py`:

```python
import os

import boto3
from botocore.exceptions import ClientError

MAX_QUANTITY = 100
table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])


def save_order(order):
    if not order.get("orderId") or not order.get("items"):
        raise ValueError("orderId and items are required")
    if any(item["quantity"] > MAX_QUANTITY for item in order["items"]):
        raise ValueError(f"quantity must be {MAX_QUANTITY} or less")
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

Zip the **folder**, not only the file. On macOS or Linux, run this beside the folder. On Windows, right-click the folder and compress it to a zip file.

```bash
zip -r layer.zip python
```
:::

::: node
Make a folder named `nodejs`. Inside it, save this as `orders.mjs`:

```javascript
import { DynamoDBClient } from "@aws-sdk/client-dynamodb";
import { DynamoDBDocumentClient, PutCommand } from "@aws-sdk/lib-dynamodb";

const MAX_QUANTITY = 100;
const client = DynamoDBDocumentClient.from(new DynamoDBClient({}));

export class InvalidOrder extends Error {}

export async function saveOrder({ orderId, items }) {
  if (!orderId || !items?.length) {
    throw new InvalidOrder("orderId and items are required");
  }
  if (items.some((item) => item.quantity > MAX_QUANTITY)) {
    throw new InvalidOrder(`quantity must be ${MAX_QUANTITY} or less`);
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

Zip the **folder**, not only the file. On macOS or Linux, run this beside the folder. On Windows, right-click the folder and compress it to a zip file.

```bash
zip -r layer.zip nodejs
```
:::

::: rust
The layer holds only the rules. Your project's library holds the code that all three functions will share. Make the layer first:

```bash
cd ~/dva-lambda-console
echo '{ "maxQuantity": 100 }' > pricing.json
zip layer.zip pricing.json
```

Then save this as `src/lib.rs`:

```rust
use std::{fs, sync::LazyLock};

use aws_sdk_dynamodb::{Client, error::DisplayErrorContext, types::AttributeValue};
use lambda_runtime::Error;
use serde::Deserialize;
use serde_json::{Value, json};

#[derive(Deserialize)]
#[serde(rename_all = "camelCase")]
struct Rules {
    max_quantity: i64,
}

static RULES: LazyLock<Rules> = LazyLock::new(|| {
    let text = fs::read_to_string("/opt/pricing.json").expect("the pricing layer is missing");
    serde_json::from_str(&text).expect("pricing.json is not valid")
});

#[derive(Deserialize)]
#[serde(rename_all = "camelCase")]
struct Item {
    price_cents: i64,
    quantity: i64,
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
    let max = RULES.max_quantity;
    if input.items.iter().any(|item| item.quantity > max) {
        return Err(format!("quantity must be {max} or less"));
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

`LazyLock` reads the file once for each environment, the first time it is needed.
:::

### Step 5.2: Create the layer

1. In the Lambda menu on the left, choose **Layers**, then **Create layer**.
2. Name it `dva-lab-shared`. Keep **Upload a .zip file**, and choose your `layer.zip`.
3. Choose **arm64** as the compatible architecture, and your function's runtime as the compatible runtime. Then choose **Create**.

![The zip file, the architecture and the runtime. The last two are labels that help you choose a layer that fits.](images/lambda/layer-create.webp)

The layer's ARN ends in `:1`, which is its version number.

### Step 5.3: Attach it to the function

Attach the layer before you change the code, so that the new code never runs without it.

1. Open `dva-lab-orders`. On the **Code** tab, scroll down to **Layers**, and choose **Edit**, then **Add a layer**.
2. Choose **Custom layers**, then `dva-lab-shared` and version **1**. Choose **Add**, then **Save**.

![Custom layers are the ones in your own account.](images/lambda/layer-attach.webp)

### Step 5.4: Use it

Replace the function's code with this shorter version, and deploy it.

::: python
```python
from orders import save_order

RELEASE = "one"


def lambda_handler(event, context):
    if event.get("fail"):
        print("payment service is down")
        raise RuntimeError("payment service is down")
    result = save_order(event)
    return {**result, "release": RELEASE, "version": context.function_version}
```
:::

::: node
```javascript
import { saveOrder } from "/opt/nodejs/orders.mjs";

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
Replace everything in `src/bin/dva-lab-orders.rs`:

```rust
use aws_config::BehaviorVersion;
use aws_sdk_dynamodb::Client;
use dva_lab::{parse_order, save_order};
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

`init_default_subscriber` turns on structured logging, which you will use in Level 11.
:::

The function now has one job: receive the event and answer. The part with `fail` is for Level 6, and `release` and `version` are for Level 9.

### Step 5.5: Test a good order and a bad one

```json
{"orderId": "L1", "items": [{"priceCents": 500, "quantity": 3}]}
```

![The order was saved by code that isn't in the function's own package.](images/lambda/layer-saved.webp)

Now order 500 of something:

```json
{"orderId": "L2", "items": [{"priceCents": 500, "quantity": 500}]}
```

![The rule comes from the layer. In Python, the error even shows the path /opt/python/orders.py.](images/lambda/layer-refused.webp)

- [ ] The function works, although the saving code is in the layer
- [ ] An order for 500 items is refused

> **Exam link:** layers count towards the 250 MB unzipped limit. If the question says that the package is **too big**, choose a container image, not a layer.

## Level 6: Asynchronous calls and failures

**Goal:** see who retries a failed event, and keep a record of it.

### Theory: Three ways to call a function

| | Synchronous | Asynchronous | Event source mapping |
| --- | --- | --- | --- |
| How it works | The caller waits for the answer | Lambda puts the event in its own queue and answers `202` at once | Lambda reads a queue or stream, and calls the function with a batch |
| Used by | API Gateway, function URLs, the SDK | S3, SNS, EventBridge | SQS, Kinesis, DynamoDB Streams |
| Who retries | The caller | Lambda, two more times by default | Lambda, using the rules of the source |
| Failed events go to | The caller, as an error | A destination or a dead-letter queue | The queue's own dead-letter queue, or a destination for streams |

This level is about the second column. The next one is about the third.

```flow
An event arrives, and Lambda queues it
The function runs, and fails
Lambda waits 1 minute and tries again
Lambda waits 2 minutes and tries a last time
It still fails: send a record to the **on-failure destination**, or lose the event if there is none
```

A **destination** and a **dead-letter queue** (DLQ) both keep failed events. A destination is newer and better: its record holds the event **and** the error, and it can also report success. A dead-letter queue gets only the original event, with a few details of the error.

### Step 6.1: Create a queue for failures

1. Search for `SQS`, open **Simple Queue Service**, and check the Region.
2. Choose **Create queue**. Keep **Standard**, and name it `dva-lab-failures`.
3. Keep everything else, and choose **Create queue**.

### Step 6.2: Let the function write to it

Lambda sends the record with the function's own role, so the role needs permission. Follow Step 4.4 again to open `dva-lab-role` in IAM and create an inline policy. Use this JSON, with your own account number, and name the policy `send-failures`:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "sqs:SendMessage",
      "Resource": "arn:aws:sqs:ap-southeast-1:111122223333:dva-lab-failures"
    }
  ]
}
```

### Step 6.3: Add the destination

1. On the function's page, open **Configuration**, then **Destinations**, and choose **Add destination**.
2. Choose **Asynchronous invocation** as the source, and **On failure** as the condition.
3. Choose **SQS queue** as the destination type, then the queue `dva-lab-failures`.
4. Open **Permissions**, and untick **Add required permissions**. You have already added a narrower one. Then choose **Save**.

![The destination. If the box stays ticked, the console adds a policy to your role when it finds one missing.](images/lambda/destination.webp)

### Step 6.4: Shorten the wait

Lambda normally retries twice, which takes more than 3 minutes. One retry is enough here.

1. Under **Configuration**, open **Asynchronous invocation**, and choose **Edit**.
2. Change **Retry attempts** to `1`, and choose **Save**.

![An event may also wait for up to 6 hours if the function is throttled. The older dead-letter queue setting is on the same page.](images/lambda/async-settings.webp)

### Step 6.5: Fail in both ways

1. On the **Test** tab, keep **Synchronous**, and run this event:

```json
{"fail": true}
```

You waited, and you got the error `payment service is down`. Lambda doesn't retry this one. You are the caller, so that is your job.

2. Change **Invocation type** to **Asynchronous**, and run it again.

![It says succeeded, but only the delivery succeeded. There is no response, because the function hadn't finished.](images/lambda/async-test.webp)

**Read that green box with care.** It means that Lambda accepted the event, not that your code worked.

3. **Change the invocation type back to Synchronous.** The console remembers your choice, and later tests would show no response.

### Step 6.6: Find the failed event

Wait about 90 seconds. Then open the queue `dva-lab-failures` in SQS.

1. Choose **Send and receive messages**, then **Poll for messages**.
2. Choose the message's ID to open it.

![The record. RetriesExhausted and an invoke count of 2 tell the story, requestPayload is your event, and responsePayload is the error.](images/lambda/failure-record.webp)

- [ ] You can explain why the green box didn't mean success
- [ ] You found your original event inside the failure record

> **Exam link:** S3, SNS and EventBridge call Lambda **asynchronously**. Because of retries, the code must be safe to run twice.

## Level 7: Process a queue

**Goal:** read batches from SQS without letting one bad message spoil the rest.

### Theory: Lambda reads the queue for you

SQS never calls Lambda. An **event source mapping** does the work: Lambda polls the queue, collects messages into a **batch**, and calls your function with the whole batch. The console calls this a **trigger**.

```flow
Orders wait in **dva-lab-jobs**
Lambda reads a batch and calls **dva-lab-worker**
Good messages are deleted | Bad messages return to the queue
After two failed attempts, a bad message moves to **dva-lab-jobs-dlq**
```

| Setting | What it does |
| --- | --- |
| Batch size | The most messages in one call. The default is 10. |
| Visibility timeout | Hides a message while it is being processed. AWS recommends at least **6 times** the function's timeout. |
| Maximum receives | How many times a message may be read before it moves to the dead-letter queue |
| Report batch item failures | Lets the function say **which** messages failed |

Without the last one, a single bad message makes the whole batch fail, and the good messages are processed again. With it, your code returns a list of the failed message IDs, and Lambda deletes the rest.

For a queue, the dead-letter queue belongs to the **source queue**, not to the function.

### Step 7.1: Create two queues

1. In SQS, create a standard queue named `dva-lab-jobs-dlq`, with the default settings.
2. Create another one named `dva-lab-jobs`. Keep its visibility timeout of **30 seconds**. The worker's timeout is 3 seconds, so there is plenty of room.
3. Before you create it, set **Dead-letter queue** to **Enabled**. Choose `dva-lab-jobs-dlq`, and set **Maximum receives** to `2`. Then choose **Create queue**.

![After two failed attempts, a message moves to the other queue. The lab uses 2 to save time, but AWS recommends at least 5.](images/lambda/queue-dlq.webp)

### Step 7.2: Let the role read a queue

In IAM, open `dva-lab-role`. Choose **Add permissions**, then **Attach policies**. Search for `AWSLambdaSQSQueueExecutionRole`, tick it, and choose **Add permissions**. It lets Lambda receive and delete messages, and write logs.

### Step 7.3: Create the worker

1. Create a function named `dva-lab-worker`, as in Step 1.2. Use the same runtime and ARM64, and remember **Custom execution role** with `dva-lab-role`.
2. Attach the layer `dva-lab-shared`, version **1**, as in Step 5.3.
3. Add the environment variable `TABLE_NAME` with the value `dva-lab-orders`.
4. Add this code, and deploy it:

::: python
```python
import json

from orders import save_order


def lambda_handler(event, context):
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
```javascript
import { saveOrder } from "/opt/nodejs/orders.mjs";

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
use dva_lab::{parse_order, save_order};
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

Build again, and upload `target/lambda/dva-lab-worker/bootstrap.zip` to the new function.
:::

The two functions share one role to keep the lab short. In real work, give each function its own role with only what it needs.

### Step 7.4: Add the trigger

1. On the worker's page, open **Configuration**, then **Triggers**, and choose **Add trigger**.
2. Choose **SQS** as the source, and `dva-lab-jobs` as the queue. Keep **Activate trigger** ticked.
3. Tick **Report batch item failures**, and choose **Add**.

![Don't miss this box. Without it, Lambda ignores the list that your code returns, and deletes every message.](images/lambda/trigger.webp)

Refresh the page until the state changes from `Creating` to `Enabled`.

![The finished trigger, with its details open.](images/lambda/trigger-on.webp)

### Step 7.5: Send two good orders and one bad one

Open the queue `dva-lab-jobs`, and choose **Send and receive messages**. Send these three messages, one at a time. The last one has no items.

```json
{"orderId": "Q1", "items": [{"priceCents": 900, "quantity": 1}]}
```

```json
{"orderId": "Q3", "items": [{"priceCents": 450, "quantity": 2}]}
```

```json
{"orderId": "Q2"}
```

![Check the queue's name in the path at the top before you send.](images/lambda/send-message.webp)

Don't choose **Poll for messages** on this queue. You would be competing with Lambda for the same messages.

### Step 7.6: See where they went

Wait about 90 seconds. Then open `dva-lab-jobs-dlq`, and poll for messages there.

![Only Q2 is in the dead-letter queue.](images/lambda/dlq-message.webp)

In DynamoDB, the table has the orders Q1 and Q3. They were saved once, and weren't held back by the bad message.

- [ ] Q1 and Q3 are in the table
- [ ] Only Q2 is in the dead-letter queue

> **Exam link:** "one bad message makes the whole batch run again" points to `ReportBatchItemFailures`. "Messages are processed twice while the function is still working" points to a longer visibility timeout.

## Level 8: Give it a web address

**Goal:** call the function over HTTPS, and keep strangers out.

### Theory: Function URL or API Gateway

A **function URL** is an HTTPS address for one function. It costs nothing extra and takes one minute to make.

| You need | Choose |
| --- | --- |
| A simple address for one function or a webhook | Function URL |
| API keys, usage plans, request validation, caching or a Cognito authoriser | API Gateway |

A function URL has two **auth types**:

- `AWS_IAM` accepts only requests that are signed with AWS credentials that have permission.
- `NONE` does no checking. Your own code must decide who may use it, and the address can be open to everyone.

A web request arrives in a different shape. The order is **text** inside `body`, which may be encoded as Base64. The function must return a `statusCode`, `headers` and a `body` that is text too.

Use the right status code: `2xx` when it worked, `4xx` when the caller made a mistake, and `5xx` when your side failed. If the code throws an unexpected error, the caller gets a `5xx`, and Lambda counts a failed run.

### Step 8.1: Create the function

1. Create a function named `dva-lab-api`, exactly as you did in Step 7.3: same runtime, ARM64, `dva-lab-role`, layer version **1** and the variable `TABLE_NAME`.
2. Add this code, and deploy it:

::: python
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


def lambda_handler(event, context):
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
```javascript
import { InvalidOrder, saveOrder } from "/opt/nodejs/orders.mjs";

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
use dva_lab::{Order, parse_order, save_order};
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

Build again, and upload `target/lambda/dva-lab-api/bootstrap.zip`. For bigger web APIs, look at the `lambda_http` library, which gives you ordinary HTTP request and response types.
:::

### Step 8.2: Test it before it has an address

This event looks like a web request. The order is text, so its quotation marks are escaped.

```json
{"body": "{\"orderId\": \"WEB-1\", \"items\": [{\"priceCents\": 1200, \"quantity\": 2}]}"}
```

![Status 201 means created. The body is text, which is why it is full of backslashes.](images/lambda/api-created.webp)

Run it again, and the status is `200` with `"duplicate": true`. Then try a bad request, and look for `400`:

```json
{"body": "not JSON"}
```

### Step 8.3: Create the address

1. Open **Configuration**, then **Function URL**, and choose **Edit**.
2. Keep **AWS_IAM**, and choose **Save**.

![AWS_IAM keeps strangers out. The console warns you that NONE makes the address public.](images/lambda/url-iam.webp)

![The new address. Yours will be different.](images/lambda/url-ready.webp)

### Step 8.4: Call it like a stranger

Choose the link to open the address in your browser. You should see this, because a browser doesn't sign requests with AWS credentials:

```text
{"Message":"Forbidden"}
```

That is status `403`, and your code never ran. To see a signed request, use Step 8.3 of the [CLI version](lambda.html).

- [ ] You saw 201, 200 and 400 on the Test tab
- [ ] The browser gets Forbidden

> **Exam link:** callers of a function URL need both `lambda:InvokeFunctionUrl` and `lambda:InvokeFunction`. API Gateway is the answer when a question mentions API keys, throttling for each customer, or caching.

## Level 9: Release safely

**Goal:** send some traffic to a new version, then go back in seconds.

### Theory: Versions and aliases

| Name | What it is | Can it change? |
| --- | --- | --- |
| `$LATEST` | The working copy that you edit | Yes |
| Version | A numbered copy of the code **and** its settings | No, never |
| Alias | A name, such as `prod`, that points to a version | Yes, you can move it |

Callers use the **alias**, so they change nothing when you release. You only move what is behind the name.

An alias can also share traffic between **two published versions**. This is how you release with little risk:

| Plan | How the traffic moves |
| --- | --- |
| All at once | Everybody moves together. Fast, but a mistake reaches everyone. |
| Canary | A small part first, such as 10%, and the rest later |
| Linear | Equal steps, such as 10% every minute |

In every plan, going back means pointing the alias at the old version. No code is deployed, so it takes seconds. Here you will do it by hand, and in Level 12 AWS CodeDeploy does it for you.

### Step 9.1: Publish version 1

1. Open the **Versions** tab, and choose **Publish new version**.
2. Type the description `Release one`, and choose **Publish**.

![Publishing copies the code and the configuration. You can't change that version's code later.](images/lambda/publish-version.webp)

The console now shows **Version: 1**. To go back to the function that you can edit, choose `dva-lab-orders` in the path at the top.

### Step 9.2: Publish version 2

1. On the **Code** tab, change the value of `RELEASE` from `one` to `two`, and deploy. For Rust, change it in `src/bin/dva-lab-orders.rs`, then build and upload again.
2. Publish another version, with the description `Release two`.

Version 1 still has the old code.

### Step 9.3: Create an alias

1. Go back to the function, open the **Aliases** tab, and choose **Create alias**.
2. Name it `prod`, choose version **1**, and choose **Save**.

![The alias prod points to version 1.](images/lambda/alias.webp)

### Step 9.4: Send half the traffic to version 2

1. On the alias page, choose **Edit** in **General configuration**.
2. Open **Weighted alias**. Choose **2** as the additional version, set its weight to `50`, and choose **Save**.

![Version 1 keeps the other 50%. A real canary release would start with 5% or 10%.](images/lambda/alias-weights.webp)

3. Stay on the alias, open its **Test** tab, and run this event several times. Change the order ID each time.

```json
{"orderId": "R1", "items": [{"priceCents": 500, "quantity": 1}]}
```

![The path at the top says Alias: prod, and release two answered. The version is 4 here, because this function had been deleted and made again.](images/lambda/alias-two.webp)

Sometimes `release` is `one`, and sometimes it is `two`. Lambda chooses at random for each call, so a few calls won't split evenly. When this lab was tested, six calls gave `two` five times and `one` once.

> **Your versions start at 3 or higher?** Lambda never uses a version number twice, even if you delete the function and create it again with the same name. Use your own numbers.

### Step 9.5: Roll back

Edit the alias again, set the additional version to **None**, and save. Every call now gets version 1. No code was deployed, and callers changed nothing.

- [ ] Both releases answered through the same alias
- [ ] After the rollback, only `one` answers

> **Exam link:** an alias can point to **at most two versions**, and both must be published. A weighted alias can't use `$LATEST`.

## Level 10: Concurrency and scaling

**Goal:** know how many copies can run at once, and use the emergency brake.

### Theory: What concurrency means

**Concurrency** is the number of requests that are running at the same moment. Each one needs its own environment.

```text
concurrency = requests per second x average duration in seconds
100 requests per second x 0.5 seconds = 50
```

All the functions in a Region share the account's limit. The default is 1,000, but a new account may have much less. When there is no room, Lambda **throttles**: it refuses the call with `TooManyRequestsException`, status `429`. A synchronous caller must try again. An asynchronous event goes back to Lambda's queue for up to 6 hours.

| You need to | Choose | Extra charge |
| --- | --- | --- |
| Protect a database, or guarantee capacity for one function | **Reserved concurrency** | No |
| Have no cold starts, with predictable traffic | **Provisioned concurrency** | Yes, while it is configured |
| Shorten long starts, with irregular traffic | **SnapStart** | No for Java; yes for Python and .NET |

- **Reserved** concurrency sets capacity aside for one function **and** stops it going higher. It doesn't prevent cold starts.
- **Provisioned** concurrency keeps environments ready. It works on a version or an alias, never on `$LATEST`.
- **SnapStart** starts new environments from a saved copy. It works with Java 11, Python 3.12, .NET 8 and later versions of each, but not with Node.js or OS-only runtimes such as Rust's.

### Step 10.1: Look at your limit

Under **Configuration**, open **Concurrency and recursion detection**, and find **Unreserved account concurrency**. That is what all the functions without a reservation share in this Region.

### Step 10.2: Pull the emergency brake

Imagine that a mistake makes the function call itself without end.

1. Choose **Throttle** at the top right, read the message, and choose **Confirm**.

![Throttle sets the function's reserved concurrency to zero.](images/lambda/throttle.webp)

2. On the **Test** tab, choose **Test**.

![Rate Exceeded. Lambda refused the call, so your code never ran.](images/lambda/throttled.webp)

A program that calls the function would get `TooManyRequestsException`, with the status code 429. The **Request quota increase** button wouldn't help here, because you set this limit yourself.

### Step 10.3: Release the brake

1. Choose **Edit concurrency** in the blue message.
2. Choose **Use unreserved account concurrency**, and save.

![Reserve concurrency is 0 here. The number above it is what all the functions in the Region share, and yours may be different.](images/lambda/concurrency.webp)

Test once more to make sure that the function works again.

### Step 10.4: Know where provisioned concurrency is

**Don't save anything here: it costs money for as long as it is configured, even with no traffic.** Open the alias `prod`, then **Configuration**, and look for **Provisioned concurrency**. You would enter the number of environments to keep ready, and wait until the status is **Ready**. It isn't available on the function's main page, because that is `$LATEST`.

This step was written from the AWS documentation. It wasn't run for this lab.

- [ ] You stopped the function without deleting it, then started it again
- [ ] You can say which kind of concurrency prevents cold starts

> **Exam link:** reserved concurrency guarantees capacity for one function **and** limits it. "No cold starts" points to provisioned concurrency.

## Level 11: Monitor it properly

**Goal:** make logs searchable, record a business metric, follow a request and raise an alarm.

### Theory: Logs, metrics, traces and alarms

| Tool | The question it answers |
| --- | --- |
| **Metrics** | Is something wrong? How often, and since when? |
| **Alarms** | Who should know about it? |
| **Logs** | What exactly happened in this call? |
| **Traces** (AWS X-Ray) | Which part of the request was slow? |

Lambda sends these metrics by itself:

| Metric | What it tells you |
| --- | --- |
| Invocations | How often the code ran, including runs that failed |
| Duration | How long the handler took, without the cold start. Compare the maximum with the timeout. |
| Errors | Runs that ended with an error or a timeout |
| Throttles | Calls that Lambda refused. They aren't counted in Invocations or Errors. |

Plain text logs are easy to write and hard to search. **Structured logs** are JSON, so you can search a field such as `orderId`, or add up `totalCents`.

For numbers about your business, use the **embedded metric format**: the code prints a special JSON line, and CloudWatch turns it into a metric. The function makes no extra API call and needs no extra permission.

An alarm watches one metric and has three states: **OK**, **In alarm** and **Insufficient data**.

### Step 11.1: Read the metrics

Open the function's **Monitor** tab, and choose **1h**. New data can take a few minutes to appear.

![The first part of this lab. The peak in Duration at 3,000 ms is the timeout, and the points in the error graph are the timeout and the missing permission.](images/lambda/monitor.webp)

The graphs use UTC unless you change the time zone.

### Step 11.2: Write better logs

This version logs each result with its fields, and records the value of each new order.

::: python
Replace `python/orders.py` on your computer, and make the zip file again:

```python
import json
import logging
import os
import time

import boto3
from botocore.exceptions import ClientError

MAX_QUANTITY = 100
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
    if any(item["quantity"] > MAX_QUANTITY for item in order["items"]):
        raise ValueError(f"quantity must be {MAX_QUANTITY} or less")
    total = sum(item["priceCents"] * item["quantity"] for item in order["items"])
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
Replace `nodejs/orders.mjs` on your computer, and make the zip file again:

```javascript
import { DynamoDBClient } from "@aws-sdk/client-dynamodb";
import { DynamoDBDocumentClient, PutCommand } from "@aws-sdk/lib-dynamodb";

const MAX_QUANTITY = 100;
const client = DynamoDBDocumentClient.from(new DynamoDBClient({}));

export class InvalidOrder extends Error {}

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
  if (items.some((item) => item.quantity > MAX_QUANTITY)) {
    throw new InvalidOrder(`quantity must be ${MAX_QUANTITY} or less`);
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
The code is in your library, not in the layer. Replace `src/lib.rs`, then build and upload `dva-lab-orders` again. You can skip Step 11.3.

```rust
use std::{
    fs,
    sync::LazyLock,
    time::{SystemTime, UNIX_EPOCH},
};

use aws_sdk_dynamodb::{Client, error::DisplayErrorContext, types::AttributeValue};
use lambda_runtime::Error;
use serde::Deserialize;
use serde_json::{Value, json};

#[derive(Deserialize)]
#[serde(rename_all = "camelCase")]
struct Rules {
    max_quantity: i64,
}

static RULES: LazyLock<Rules> = LazyLock::new(|| {
    let text = fs::read_to_string("/opt/pricing.json").expect("the pricing layer is missing");
    serde_json::from_str(&text).expect("pricing.json is not valid")
});

#[derive(Deserialize)]
#[serde(rename_all = "camelCase")]
struct Item {
    price_cents: i64,
    quantity: i64,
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
    let max = RULES.max_quantity;
    if input.items.iter().any(|item| item.quantity > max) {
        return Err(format!("quantity must be {max} or less"));
    }
    let total_cents = input.items.iter().map(|item| item.price_cents * item.quantity).sum();
    Ok(Order { id: input.order_id, total_cents })
}

fn record_order_value(cents: i64) {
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
            tracing::info!(orderId = order.id, "duplicate order");
            return Ok(json!({ "orderId": order.id, "duplicate": true }));
        }
        return Err(DisplayErrorContext(error).to_string().into());
    }
    tracing::info!(orderId = order.id, totalCents = order.total_cents, "order saved");
    record_order_value(order.total_cents);
    Ok(json!({ "orderId": order.id, "totalCents": order.total_cents, "duplicate": false }))
}
```

`tracing` is the standard Rust library for structured logs.
:::

### Step 11.3: Publish version 2 of the layer

1. In Lambda, open **Layers**, then `dva-lab-shared`, and choose **Publish layer version**.
2. Upload the new `layer.zip`, choose the same architecture and runtime, and choose **Publish**.
3. Open `dva-lab-orders`. Under **Layers**, choose **Edit**, change the end of the ARN from `:1` to `:2`, and save.

Publishing changed nothing by itself. The worker and the API still use version 1, until you change them too.

### Step 11.4: Turn on JSON logs

1. Open **Configuration**, then **Monitoring and operations tools**. In **Logging configuration**, choose **Edit**.
2. Choose **JSON**, keep both levels at **INFO**, and save.

![With INFO, debug messages are hidden without a code change.](images/lambda/log-json.webp)

### Step 11.5: Turn on tracing

1. In IAM, attach the policy `AWSXRayDaemonWriteAccess` to `dva-lab-role`, as in Step 7.2.
2. Back in **Monitoring and operations tools**, choose **Edit** in **Additional monitoring tools**.
3. Under **Lambda service traces**, tick **Enable**, and save.

![Tracing sends timing data to AWS X-Ray. Leave the other two off, because they can add cost.](images/lambda/tracing.webp)

Now run four orders on the **Test** tab, each with a new ID and price:

```json
{"orderId": "M1", "items": [{"priceCents": 1000, "quantity": 1}]}
```

### Step 11.6: Search the logs

1. In CloudWatch, open **Logs**, then **Log Analytics**. It used to be called **Logs Insights**, and the exam uses that name.
2. In **Select log groups**, choose `/aws/lambda/dva-lab-orders`.
3. Keep the first line, which starts with `SOURCE`. Replace the lines below it with the query for your language, and choose **Run**.

::: python
```sql
fields @timestamp, level, message, orderId, totalCents
| filter message = "order saved"
| sort @timestamp desc
```
:::

::: node
```sql
fields @timestamp, level, message.message, message.orderId, message.totalCents
| filter message.message = "order saved"
| sort @timestamp desc
```

Node.js puts the object that you logged inside a field named `message`.
:::

::: rust
```sql
fields @timestamp, level, fields.message, fields.orderId, fields.totalCents
| filter fields.message = "order saved"
| sort @timestamp desc
```

The Rust `tracing` library puts your values inside a field named `fields`.
:::

![Four orders found, with their fields in columns. No text to pull apart.](images/lambda/log-query.webp)

To add up the money instead, end the query with a `stats` line, such as `| stats count(), sum(totalCents)`.

### Step 11.7: See your own metric

In CloudWatch, open **Metrics**, then **Classic metrics**. Under **Custom namespaces**, choose **DvaLab**, then **Service**, and tick `OrderValueCents`. On the **Graphed metrics** tab, set the statistic to **Sum** and the period to **1 minute**.

![Three orders worth 6,000 cents in one minute, then one worth 4,000.](images/lambda/metric.webp)

### Step 11.8: Follow one request

1. In CloudWatch, open **Application Signals (APM)**, then **Traces**.
2. In the list, compare the durations, and open the slowest one.

![A cold start, drawn to scale. Init took 391 ms before the function's own 299 ms.](images/lambda/trace.webp)

To see the DynamoDB call as its own bar, the code would also need a tracing library, such as OpenTelemetry.

### Step 11.9: Raise an alarm

1. In CloudWatch, open **Alarms**, and choose **Create alarm**, then **Select metric**.
2. Choose **Lambda**, then **By Function Name**. Tick the row with `dva-lab-orders` and **Errors**, and choose **Select metric**.
3. Set **Statistic** to **Sum** and **Period** to **1 minute**.
4. Choose **Greater/Equal**, and type `1` as the threshold.
5. Open **Additional configuration**, and choose **Treat missing data as good**. A quiet function is a healthy one.

![One error in one minute is enough. The dotted red line is the threshold.](images/lambda/alarm-condition.webp)

6. Choose **Next**, then **Next** again, and **Proceed without actions**. A real alarm would tell someone through an SNS topic.
7. Name it `dva-lab-errors`, choose **Next**, and choose **Create alarm**.

Now run `{"fail": true}` a few times on the function's **Test** tab, and wait a minute or two.

![In alarm. It returns to OK a few minutes after the errors stop.](images/lambda/alarm-on.webp)

- [ ] Your query found the orders by their fields
- [ ] You can point to Init in a trace
- [ ] The alarm went off

> **Exam link:** "find which service is slow" points to X-Ray. "Count something in the logs without calling an API" points to the embedded metric format or a metric filter.

## Level 12: Rebuild it from a template

**Goal:** describe the system in one file, and let AWS create it and release it safely.

### Theory: Infrastructure as code

You have clicked hundreds of times. You can't review clicks, repeat them exactly or undo them all. With **infrastructure as code**, a file describes what you want, and AWS makes it.

- **AWS CloudFormation** reads a **template** and creates its resources together, as a **stack**. Deleting the stack deletes them.
- **AWS SAM** is a shorter way to write a template for serverless systems. The line `Transform: AWS::Serverless-2016-10-31` tells CloudFormation to expand it.

| In the SAM template | What you get |
| --- | --- |
| `AWS::Serverless::Function` | A function, and a role of its own |
| `Policies: DynamoDBWritePolicy` | Permission to write to that one table |
| `EventInvokeConfig` | The retries and the destination from Level 6 |
| `AutoPublishAlias: live` | A new version for each code change, and an alias that points to it |
| `DeploymentPreference` | A CodeDeploy release that moves the traffic for you |

`Canary10Percent5Minutes` sends 10% of the calls to the new version, waits 5 minutes, then sends the rest. If the alarm goes off while it waits, CodeDeploy puts everything back.

### Step 12.1: Save the template

::: python
Save this as `template.yaml` on your computer. `InlineCode` keeps this small function inside the template. Bigger functions stay in their own files.

```yaml
AWSTemplateFormatVersion: "2010-09-09"
Transform: AWS::Serverless-2016-10-31
Description: Order system from the DVA-C03 Lambda console lab

Resources:
  OrdersTable:
    Type: AWS::Serverless::SimpleTable
    Properties:
      PrimaryKey:
        Name: orderId
        Type: String

  OrdersFunction:
    Type: AWS::Serverless::Function
    Properties:
      Runtime: python3.13
      Handler: index.handler
      Architectures:
        - arm64
      MemorySize: 256
      Timeout: 5
      Tracing: Active
      Environment:
        Variables:
          TABLE_NAME: !Ref OrdersTable
      Policies:
        - DynamoDBWritePolicy:
            TableName: !Ref OrdersTable
      EventInvokeConfig:
        MaximumRetryAttempts: 1
        DestinationConfig:
          OnFailure:
            Type: SQS
            Destination: !GetAtt FailuresQueue.Arn
      AutoPublishAlias: live
      DeploymentPreference:
        Type: Canary10Percent5Minutes
        Alarms:
          - !Ref OrdersErrors
      InlineCode: |
        import os

        import boto3

        RELEASE = "one"
        table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])


        def handler(event, context):
            total = sum(item["priceCents"] * item["quantity"] for item in event["items"])
            table.put_item(Item={"orderId": event["orderId"], "totalCents": total})
            return {"orderId": event["orderId"], "totalCents": total, "release": RELEASE}

  FailuresQueue:
    Type: AWS::SQS::Queue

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
```
:::

::: node
Save this as `template.yaml` on your computer. `InlineCode` keeps this small function inside the template. Bigger functions stay in their own files. Inline code can't be an ES module, so it uses `require`.

```yaml
AWSTemplateFormatVersion: "2010-09-09"
Transform: AWS::Serverless-2016-10-31
Description: Order system from the DVA-C03 Lambda console lab

Resources:
  OrdersTable:
    Type: AWS::Serverless::SimpleTable
    Properties:
      PrimaryKey:
        Name: orderId
        Type: String

  OrdersFunction:
    Type: AWS::Serverless::Function
    Properties:
      Runtime: nodejs24.x
      Handler: index.handler
      Architectures:
        - arm64
      MemorySize: 256
      Timeout: 5
      Tracing: Active
      Environment:
        Variables:
          TABLE_NAME: !Ref OrdersTable
      Policies:
        - DynamoDBWritePolicy:
            TableName: !Ref OrdersTable
      EventInvokeConfig:
        MaximumRetryAttempts: 1
        DestinationConfig:
          OnFailure:
            Type: SQS
            Destination: !GetAtt FailuresQueue.Arn
      AutoPublishAlias: live
      DeploymentPreference:
        Type: Canary10Percent5Minutes
        Alarms:
          - !Ref OrdersErrors
      InlineCode: |
        const { DynamoDBClient } = require("@aws-sdk/client-dynamodb");
        const { DynamoDBDocumentClient, PutCommand } = require("@aws-sdk/lib-dynamodb");

        const RELEASE = "one";
        const client = DynamoDBDocumentClient.from(new DynamoDBClient({}));

        exports.handler = async ({ orderId, items }) => {
          const totalCents = items.reduce((sum, item) => sum + item.priceCents * item.quantity, 0);
          await client.send(new PutCommand({
            TableName: process.env.TABLE_NAME,
            Item: { orderId, totalCents },
          }));
          return { orderId, totalCents, release: RELEASE };
        };

  FailuresQueue:
    Type: AWS::SQS::Queue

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
```
:::

::: rust
Rust can't be inline, so its zip files must be in S3. First build both releases:

```bash
cd ~/dva-lambda-console
perl -pi -e 's/RELEASE: &str = "\w+"/RELEASE: &str = "one"/' src/bin/dva-lab-orders.rs
cargo lambda build --release --arm64 --output-format zip
cp target/lambda/dva-lab-orders/bootstrap.zip orders-one.zip
perl -pi -e 's/RELEASE: &str = "\w+"/RELEASE: &str = "two"/' src/bin/dva-lab-orders.rs
cargo lambda build --release --arm64 --output-format zip
cp target/lambda/dva-lab-orders/bootstrap.zip orders-two.zip
```

In S3, create a bucket in Singapore with a name like `dva-lab-code-` and some random letters. Keep **Block all public access** on. Upload `layer.zip`, `orders-one.zip` and `orders-two.zip`.

Then save this as `template.yaml` on your computer:

```yaml
AWSTemplateFormatVersion: "2010-09-09"
Transform: AWS::Serverless-2016-10-31
Description: Order system from the DVA-C03 Lambda console lab

Parameters:
  CodeBucket:
    Type: String
  CodeKey:
    Type: String
    Default: orders-one.zip

Resources:
  PricingLayer:
    Type: AWS::Serverless::LayerVersion
    Properties:
      ContentUri:
        Bucket: !Ref CodeBucket
        Key: layer.zip

  OrdersTable:
    Type: AWS::Serverless::SimpleTable
    Properties:
      PrimaryKey:
        Name: orderId
        Type: String

  OrdersFunction:
    Type: AWS::Serverless::Function
    Properties:
      Runtime: provided.al2023
      Handler: bootstrap
      Architectures:
        - arm64
      MemorySize: 256
      Timeout: 5
      Tracing: Active
      Environment:
        Variables:
          TABLE_NAME: !Ref OrdersTable
      Policies:
        - DynamoDBWritePolicy:
            TableName: !Ref OrdersTable
      EventInvokeConfig:
        MaximumRetryAttempts: 1
        DestinationConfig:
          OnFailure:
            Type: SQS
            Destination: !GetAtt FailuresQueue.Arn
      AutoPublishAlias: live
      DeploymentPreference:
        Type: Canary10Percent5Minutes
        Alarms:
          - !Ref OrdersErrors
      CodeUri:
        Bucket: !Ref CodeBucket
        Key: !Ref CodeKey
      Layers:
        - !Ref PricingLayer

  FailuresQueue:
    Type: AWS::SQS::Queue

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
```
:::

### Step 12.2: Create the stack

1. Search for `CloudFormation`, open it, and check the Region. Choose **Create stack**. If it opens a menu, choose **With new resources**.
2. Keep **Choose an existing template**. Choose **Upload a template file**, then your `template.yaml`, and **Next**.

![CloudFormation keeps uploaded templates in S3. The first time, it makes a bucket whose name starts with cf-templates.](images/lambda/stack-upload.webp)

3. Name the stack `dva-lab-sam`. For Rust, also type your bucket's name in **CodeBucket**. Choose **Next**.
4. Look at **Permissions**. By default, the console creates a role for CloudFormation that can do almost anything in your account. Choose **Customize** to see it, then **Cancel** to keep the default.

![This default saves time in a learning account. At work, choose a role that allows only what the template needs.](images/lambda/stack-permissions.webp)

**This role stays when you delete the stack**, so the clean-up has a step for it.

5. Scroll to the end, and read the three boxes. They say that this template creates IAM roles and uses a transform. Tick them, and choose **Next**, then **Submit**.

![Never tick these for a template that you haven't read. A role can give away your whole account.](images/lambda/stack-roles.webp)

Open the **Resources** tab, and refresh it until everything is complete. It takes about 2 minutes.

![Eleven resources from one short file, including two roles, an alias and a CodeDeploy application.](images/lambda/stack-created.webp)

Find **OrdersFunction** in the list, and open it. Go to its **Aliases** tab, open `live`, and test it with an order. The answer says `"release": "one"`.

```json
{"orderId": "S1", "items": [{"priceCents": 2000, "quantity": 2}]}
```

### Step 12.3: Release version two, and break it

1. Prepare release two:

::: python
In `template.yaml`, change `RELEASE = "one"` to `RELEASE = "two"`, and save it.
:::

::: node
In `template.yaml`, change `RELEASE = "one"` to `RELEASE = "two"`, and save it.
:::

::: rust
There is nothing to change in the file. You will change **CodeKey** to `orders-two.zip` in the next step.
:::

2. On the stack's page, choose **Update stack**, then **Make a direct update**. Choose **Replace existing template**, and upload the file again. Go through the same steps, and read the **Changeset preview** before you choose **Submit**: a new version, and a change to the alias.
3. Search for `CodeDeploy`, open **Deployments**, and open the one that is **In progress**. It appears after about half a minute.

![The canary. For five minutes, one call in ten goes to release two.](images/lambda/canary.webp)

4. While it waits, test the alias `live` with this event, which has no items:

```json
{"orderId": "S2"}
```

Go back to CodeDeploy, and wait a minute or two.

![One error set off the alarm. CodeDeploy stopped the release and moved everyone back to release one.](images/lambda/rolled-back.webp)

Nobody had to notice, decide or type anything. CloudFormation undoes its change too, and the stack shows `UPDATE_ROLLBACK_COMPLETE`. The alarm watches the whole alias, so an error in the **old** version stops the release as well. When this lab was tested, that is exactly what happened: the bad call went to version 1.

### Step 12.4: Release it again

**Wait until the alarm is OK**, which can take 5 to 10 minutes. CodeDeploy won't start a release while its alarm is on. When this lab was tested, an update that was sent too early was stopped within a minute.

Then update the stack once more, in the same way, and send only good orders this time. After about 6 minutes, the traffic is at 100%, the stack shows `UPDATE_COMPLETE`, and every call to `live` says `"release": "two"`.

- [ ] One file created the whole system
- [ ] You watched one release undo itself, and the next one finish

> **Exam link:** `Canary` moves traffic in two steps, `Linear` in equal steps, and `AllAtOnce` immediately. The same template can create a test copy and a production copy that match.

## When something goes wrong

| What you see | Likely cause | What to do |
| --- | --- | --- |
| The function or table has disappeared | You are in another Region | Choose Singapore in the Region menu |
| The test still runs the old code | The change wasn't deployed, or you are testing a version or alias | Look for `Undeployed`, and check the path at the top |
| A test says succeeded, but shows no response | The invocation type is still **Asynchronous** | Choose **Synchronous** on the Test tab |
| The function's role is `PowerUserRole` | **Custom execution role** was off when you created it | Choose `dva-lab-role` in Configuration, General configuration, Edit |
| `Unable to import module` or `Cannot find module` | The file name and the handler don't match, or the layer is missing or has the wrong folder | Compare the file with **Handler**, then check the layer's zip file |
| `the pricing layer is missing` | The Rust function has no layer, or `pricing.json` isn't at the top of the zip | Attach the layer, and make the zip again |
| `exec format error` | A Rust program was built for the wrong processor | Build with `--arm64`, and check that the function uses `arm64` |
| An error that names `TABLE_NAME` | The environment variable is missing | Add it under Configuration, Environment variables |
| `AccessDeniedException` | The role is missing an action or a resource, or the ARN has the wrong account or Region | Copy both from the error message into the policy |
| Nothing arrives in `dva-lab-failures` | The retry hasn't finished, or the `send-failures` policy is wrong | Wait another minute, then check the queue's ARN in the policy |
| Messages went to the wrong queue | The SQS page still had the queue that you opened before | Reload the page, and check the name at the top |
| `Rate Exceeded` | The function is throttled | Undo Step 10.2, or check the account's concurrency |
| The first version is 3, not 1 | An earlier function had the same name | Nothing is wrong. Use your own numbers. |
| The stack shows `ROLLBACK` | A resource failed, or the alarm went off | Open **Events**, and read the oldest failure first |
| A release stops as soon as it starts | The alarm is still on from an earlier error | Wait until it is **OK**, then update again |

## Clean up

Delete only what this lab created. Read the name in each box before you confirm, because a deletion can't be undone. Work in this order.

1. **Stack:** in CloudFormation, open `dva-lab-sam`, and choose **Delete stack**. Wait until it has gone. This removes everything that the template made.
2. **Alarm:** in CloudWatch, open **Alarms**, tick `dva-lab-errors`, and choose **Actions**, then **Delete**.
3. **Trigger:** in Lambda, open `dva-lab-worker`, then **Configuration**, **Triggers**. Tick the trigger, and choose **Delete**. It isn't always deleted with the function.
4. **Functions:** delete `dva-lab-orders`, `dva-lab-worker` and `dva-lab-api`. For each one, choose **Actions**, then **Delete function**. Versions, aliases and the address go with them.
5. **Layer:** in **Layers**, open `dva-lab-shared`, and choose **Delete layer**. This deletes every version. If you delete only the versions, an empty layer stays in the list.
6. **Queues:** in SQS, delete `dva-lab-failures`, `dva-lab-jobs` and `dva-lab-jobs-dlq`.
7. **Table:** in DynamoDB, choose **Tables**, tick `dva-lab-orders`, and choose **Delete**. You don't need a backup.
8. **Logs:** in CloudWatch, open the log groups, and search for `dva-lab`. Delete each one, including the one for `dva-lab-sam`. Deleting a function doesn't delete its logs.
9. **Roles:** in IAM, choose **Roles**, open `dva-lab-role`, and choose **Delete**. Its inline policies go with it. Then look for `CloudFormationRoleManager-ap-southeast-1-stack`. If it was created on the day of your lab, and you have no other stacks in this Region, delete it too.
10. **Buckets:** in S3, look for a bucket whose name starts with `cf-templates`. If this lab made it and you don't use CloudFormation for anything else, empty it and delete it.

Your metric can't be deleted. It costs nothing when no new data arrives, and it expires by itself. Traces expire after 30 days.

> **Did you create a function without a custom execution role?** Then IAM may also have a new `PowerUserRole`. Check its creation date, and make sure that nothing else uses it, before you delete it.

::: python
You can also delete `layer.zip`, `template.yaml` and the folder `python` from your computer.
:::

::: node
You can also delete `layer.zip`, `template.yaml` and the folder `nodejs` from your computer.
:::

::: rust
Also empty and delete your `dva-lab-code-` bucket in S3. Then you can delete the folder `dva-lambda-console` in your home folder.
:::

- [ ] No `dva-lab` stack, alarm, function, layer, queue, table, log group or role is left
- [ ] You checked the billing page a day later

## Flashcards

- What does **Undeployed** mean in the Lambda code editor? :: You changed the code, but the function still runs the old one.
- Why turn on **Custom execution role** when you create a function? :: So that you choose a narrow role, instead of an automatic one that may be far too powerful.
- Which part of a role says who can assume it? :: The trust policy.
- Which line in the log proves a cold start? :: The `REPORT` line with an `Init Duration`.
- What are Lambda's default and maximum timeouts? :: 3 seconds and 30 minutes.
- What three things does an `AccessDeniedException` message name? :: The role, the action and the resource.
- How many layers can a function have, and where are they unpacked? :: Up to 5, in the folder `/opt`.
- What does a green box mean after an **asynchronous** test? :: Lambda accepted the event. The code may still fail.
- How often does Lambda retry an asynchronous event that fails? :: Twice more by default, after 1 minute and then 2 minutes.
- Why is a destination better than a dead-letter queue? :: Its record holds the error as well as the event, and it can report success too.
- What does **Report batch item failures** do? :: Only the failed messages return to the queue, and the good ones are deleted.
- What visibility timeout does AWS recommend for a Lambda trigger? :: At least 6 times the function's timeout.
- What does the auth type `AWS_IAM` require on a function URL? :: Requests that are signed with AWS credentials that have permission.
- How many versions can one alias point to? :: Two at most, and both must be published.
- What does the **Throttle** button change? :: It sets the function's reserved concurrency to 0.
- Which kind of concurrency prevents cold starts? :: Provisioned concurrency. Reserved concurrency doesn't.
- What is the embedded metric format? :: A special JSON log line that CloudWatch turns into a metric.
- How long are a new function's logs kept? :: For ever, until you set a retention period or delete them.
- What may the console create for CloudFormation if you don't choose a role? :: A role with very broad access, which stays after the stack is deleted.
- What does `Canary10Percent5Minutes` do? :: It sends 10% of the traffic to the new version, waits 5 minutes, then sends the rest.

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
- [Managing Lambda dependencies with layers](https://docs.aws.amazon.com/lambda/latest/dg/chapter-layers.html)
- [Asynchronous invocation](https://docs.aws.amazon.com/lambda/latest/dg/invocation-async.html)
- [Using Lambda with Amazon SQS](https://docs.aws.amazon.com/lambda/latest/dg/with-sqs.html)
- [Lambda function URLs](https://docs.aws.amazon.com/lambda/latest/dg/urls-configuration.html)
- [Provisioned concurrency](https://docs.aws.amazon.com/lambda/latest/dg/provisioned-concurrency.html)
- [Lambda SnapStart](https://docs.aws.amazon.com/lambda/latest/dg/snapstart.html)
- [CloudWatch embedded metric format](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/CloudWatch_Embedded_Metric_Format.html)
- [Deploying serverless applications gradually with AWS SAM](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/automating-updates-to-serverless-apps.html)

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
