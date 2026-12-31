# AWS Lambda ল্যাব: শূন্য থেকে অ্যাডভান্সড

**Domains:** Development with AWS Services, Security, Testing and Deployment, Troubleshooting and Optimization

এই ল্যাবে আপনি ধাপে ধাপে একটি ছোট order system বানাবেন। শুরু হবে কয়েক লাইনের code দিয়ে, আর শেষে থাকবে queue, সুরক্ষিত web address, নিরাপদ release, monitoring ও একটি SAM template। প্রতিটি লেভেলে বলা আছে কী চালাবেন, কী দেখতে পাবেন এবং কেন এটি কাজ করে। সব code **Python, Node.js ও Rust**-এ আছে, আপনার পছন্দেরটি বেছে নিন।

```flow
**লেভেল 1 থেকে 3:** একটি function চালানো, দেখা ও configure করা
**লেভেল 4 থেকে 5:** DynamoDB-তে order সেভ করা, আর layer দিয়ে code ভাগাভাগি
**লেভেল 6 থেকে 8:** asynchronous call | SQS queue | web address
**লেভেল 9 থেকে 12:** release, scaling, monitoring ও infrastructure as code
```

যেকোনো লেভেলের পরে থেমে পরে আবার শুরু করতে পারেন। লম্বা বিরতির আগে শেষের cleanup ধাপগুলো সেরে নিন।

## Objectives

- [ ] Command line থেকে function তৈরি, update ও invoke করা
- [ ] Function-এর log পড়া এবং cold start ব্যাখ্যা করা
- [ ] Timeout, permission-এর অভাব ও failed batch ঠিক করা
- [ ] Synchronous, asynchronous ও queue-ভিত্তিক call-এর failure সামলানো
- [ ] নতুন version ধীরে ধীরে release করা এবং rollback করা
- [ ] একটি SAM template থেকে পুরো system আবার তৈরি করা

## লেভেল 0: প্রস্তুতি

### যা যা লাগবে

- শেখার জন্য আলাদা একটি AWS account। যে account-এ আসল system চলে, সেটি কখনো নয়।
- এমন একটি IAM identity, যা Lambda, IAM, DynamoDB, SQS, CloudWatch ও CloudFormation পরিচালনা করতে পারে। Root user ব্যবহার করবেন না।
- AWS CLI version 2, `zip`, `curl` 7.75 বা পরের version, এবং bash বা zsh চলে এমন terminal। Windows-এ WSL ব্যবহার করুন।

> যেকোনো code block-এর ওপরের tab থেকে **আপনার ভাষা বেছে নিন**: Python, Node.js বা Rust। Code বদলাবে, কিন্তু AWS command একই থাকবে। শেষ পর্যন্ত একটি ভাষাতেই থাকুন। অন্যটি চেষ্টা করতে চাইলে আগে সব cleanup করুন, তারপর নতুন folder-এ শুরু করুন।

::: python
আর কিছু install করতে হবে না। Lambda runtime-এ Python-এর AWS SDK `boto3` আগে থেকেই আছে।
:::

::: node
আর কিছু install করতে হবে না। Lambda runtime-এ AWS SDK for JavaScript version 3 আগে থেকেই আছে।
:::

::: rust
[Rust](https://www.rust-lang.org/tools/install) এবং [Cargo Lambda](https://www.cargo-lambda.info/guide/installation.html) install করুন। Cargo Lambda যেকোনো computer-এ Lambda-র Linux-এর জন্য program বানাতে পারে। `cargo lambda --version` চালিয়ে দুটিই যাচাই করুন।
:::

> **খরচ:** এই ল্যাবে ব্যবহার খুব কম। আপনার account-এ Lambda, SQS ও DynamoDB-র free usage থাকলে সাধারণত তার মধ্যেই হয়ে যায়। দুটি feature-এর চার্জ হয় সময় হিসেবে, ব্যবহার হিসেবে নয়: provisioned concurrency (লেভেল 10) এবং Python-এর জন্য SnapStart (শুধু ব্যাখ্যা করা হয়েছে, ব্যবহার করা হয়নি)। আগে একটি AWS Budgets alert সেট করুন, আর শেষে অবশ্যই cleanup করুন।

### ধাপ 0.1: একটি folder ও একটি settings file তৈরি করুন

নতুন terminal খুললে আগের variable থাকে না, তাই সেগুলো একটি file-এ রাখুন।

```bash
mkdir -p ~/dva-lambda-lab
cd ~/dva-lambda-lab
```

::: python
এটি `lab.env` নামে সেভ করুন:

```bash
export AWS_REGION=ap-southeast-1
export AWS_PAGER=""
export ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
export RUNTIME=python3.13
export SOURCE=app.py
```
:::

::: node
এটি `lab.env` নামে সেভ করুন:

```bash
export AWS_REGION=ap-southeast-1
export AWS_PAGER=""
export ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
export RUNTIME=nodejs24.x
export SOURCE=app.mjs
```
:::

::: rust
এটি `lab.env` নামে সেভ করুন:

```bash
export AWS_REGION=ap-southeast-1
export AWS_PAGER=""
export ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
export RUNTIME=provided.al2023
export SOURCE=src/bin/dva-lab-orders.rs
```
:::

- `AWS_REGION` হলো যেখানে সবকিছু তৈরি হবে। এখানে Singapore ব্যবহার করা হয়েছে; যেকোনো Region চলবে, তবে পুরো ল্যাবে একটিই রাখুন।
- `AWS_PAGER=""` দিলে ফলাফল সরাসরি screen-এ আসে।
- `ACCOUNT_ID` STS-এর কাছে জেনে নেয় আপনি কোন account ব্যবহার করছেন, তাই নিজে টাইপ করতে হয় না।
- শুধু `RUNTIME` ও `SOURCE` আপনার ভাষার ওপর নির্ভর করে।

### ধাপ 0.2: Load করুন এবং নিজের পরিচয় যাচাই করুন

Settings load করুন:

```bash
source lab.env
```

কোন account ও identity ব্যবহার করছেন, দেখে নিন:

```bash
aws sts get-caller-identity
```

আপনার account number এবং user বা role-এর ARN দেখতে পাবেন। ARN-এর শেষে `:root` থাকলে থামুন এবং অন্য identity-তে যান।

> **প্রতিবার নতুন terminal খুললে** প্রথমে `cd ~/dva-lambda-lab`, তারপর `source lab.env` চালান।

- [ ] Command-টি প্রত্যাশিত account ও identity দেখাচ্ছে

## লেভেল 1: আপনার প্রথম function

**লক্ষ্য:** AWS-এ নিজের code চালানো এবং কোন অংশের কাজ কী তা জানা।

একটি function-এর তিনটি জিনিস লাগে: **code**, সেটি চালানোর **runtime**, আর function কী করতে পারবে তা বলে দেওয়া একটি **execution role**।

### ধাপ 1.1: Execution role তৈরি করুন

Trust policy বলে দেয় কে role-টি ব্যবহার করতে পারবে। এখানে সেটি Lambda service। এটি `trust.json` নামে সেভ করুন:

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

Role তৈরি করুন:

```bash
aws iam create-role --role-name dva-lab-role \
  --assume-role-policy-document file://trust.json
```

Function-কে শুধু CloudWatch-এ log লেখার permission দিন, আর কিছু নয়:

```bash
aws iam attach-role-policy --role-name dva-lab-role \
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
```

### ধাপ 1.2: Code লিখুন

::: python
এটি `app.py` নামে সেভ করুন:

```python
def handler(event, context):
    name = event.get("name", "world")
    return {"message": f"Hello, {name}!"}
```

এটি `build.sh` নামে সেভ করুন:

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

Build script-টি আপনার Python file-গুলো zip করে। পরে আরও দুটি function যোগ করবেন, তিনটিই একই zip ব্যবহার করতে পারে।
:::

::: node
এটি `app.mjs` নামে সেভ করুন:

```javascript
export const handler = async (event) => {
  const name = event.name ?? "world";
  return { message: `Hello, ${name}!` };
};
```

এটি `build.sh` নামে সেভ করুন:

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

নামের শেষে `.mjs` থাকলে Node.js বোঝে এটি একটি ES module, তাই `import` ও `export` কাজ করে। Build script-টি আপনার file-গুলো zip করে। পরে আরও দুটি function যোগ করবেন, তিনটিই একই zip ব্যবহার করতে পারে।
:::

::: rust
এটি `Cargo.toml` নামে সেভ করুন:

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

এটি `src/bin/dva-lab-orders.rs` নামে সেভ করুন:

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

Rust compile হয়ে একটি program হয়, তাই Lambda-র আলাদা কোনো language runtime লাগে না। `main` একটি loop চালু করে, যা Lambda-র কাছ থেকে event চায় এবং প্রতিটি event `handler`-কে দেয়। `src/bin`-এর প্রতিটি file আলাদা একটি function হয়। ল্যাবে যত library লাগবে সবই `Cargo.toml`-এ আগে থেকে আছে, তাই প্রথম build-এ কয়েক মিনিট লাগে, পরেরগুলো দ্রুত হয়। অব্যবহৃত library নিয়ে warning এলে উপেক্ষা করুন।
:::

- **Event** হলো input। কে function-টি call করছে, তার ওপর এর গঠন নির্ভর করে।
- **Context** এই call সম্পর্কে তথ্য দেয়, যেমন request ID ও হাতে থাকা সময়। লেভেল 2-এ এটি ব্যবহার করবেন।
- আপনি যা return করবেন, সেটিই response হবে।

### ধাপ 1.3: Package করে function তৈরি করুন

Code package করুন:

```bash
chmod +x build.sh
./build.sh
```

Function তৈরি করুন। নতুন role ready হতে একটু সময় লাগে, তাই আগে 10 সেকেন্ড অপেক্ষা:

```bash
sleep 10
aws lambda create-function --function-name dva-lab-orders \
  --runtime "$RUNTIME" --architectures arm64 --handler app.handler \
  --role "arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-role" \
  --zip-file fileb://dist/dva-lab-orders.zip
```

Function active হওয়া পর্যন্ত অপেক্ষা করুন:

```bash
aws lambda wait function-active-v2 --function-name dva-lab-orders
```

::: python
`app.handler` মানে `app.py` file-এর `handler` নামের function।
:::

::: node
`app.handler` মানে `app.mjs` file থেকে export করা `handler` নামের function।
:::

::: rust
Runtime হলো `provided.al2023`, এটি একটি **OS-only runtime**: শুধু Amazon Linux, কোনো programming language install করা নেই। Lambda আপনার zip-এর `bootstrap` নামের file-টি চালায়। Command-এ `--handler` তবু দিতে হয়, কিন্তু Rust program সেটি উপেক্ষা করে।
:::

- `arm64` দিলে function AWS Graviton processor-এ চলে, যার প্রতি millisecond-এর খরচ `x86_64`-এর চেয়ে কম।
- `fileb://` file-টিকে binary হিসেবে পাঠায়। `file://` দিলে সেটিকে text ধরে নিত এবং fail করত।
- `sleep 10` নতুন role-টি ছড়িয়ে পড়ার জন্য IAM-কে সময় দেয়। এটি না থাকলে `The role defined for the function cannot be assumed by Lambda` দেখতে পারেন। তা হলে একটু অপেক্ষা করে command-টি আবার চালান।

### ধাপ 1.4: Function-টি call করুন

বারবার function call করতে হবে, তাই একটি ছোট helper বানিয়ে নিন। এটি `invoke.sh` নামে সেভ করুন:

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

এমন দেখতে পাবেন:

```text
{
    "StatusCode": 200,
    "ExecutedVersion": "$LATEST"
}
{"message": "Hello, Ayesha!"}
```

প্রথম অংশটি Lambda-র দেওয়া। শেষ লাইনটি আপনার code-এর return করা মান। CLI version 2 সাধারণত base64 আশা করে; `--cli-binary-format` দিলে সাধারণ JSON লেখা যায়।

- [ ] Response-এ নিজের নাম দেখতে পেয়েছেন
- [ ] Trust policy ও attach করা policy-র পার্থক্য বলতে পারেন

> **পরীক্ষার জন্য:** trust policy ঠিক করে role-টি **কে assume করতে পারবে**। Permissions policy ঠিক করে role-টি **কী করতে পারবে**।

## লেভেল 2: Log ও cold start

**লক্ষ্য:** function-এর ভেতরে কী ঘটে এবং Lambda কখন environment আবার ব্যবহার করে তা দেখা।

### ধাপ 2.1: কিছু log যোগ করুন

আপনার code-এর বদলে এই version-টি দিন।

::: python
এটি `app.py` নামে সেভ করুন:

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
এটি `app.mjs` নামে সেভ করুন:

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
এটি `src/bin/dva-lab-orders.rs` নামে সেভ করুন:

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

Rust-এ `main`-এর ভেতরে `run`-এর আগের সবকিছু Init phase-এর অংশ। Context শেষ সময়টি জানায়, তাই কতটুকু সময় বাকি তা code হিসাব করে নেয়।
:::

### ধাপ 2.2: Deploy করার helper বানান

এটি `deploy.sh` নামে সেভ করুন:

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

এটি আপনার code build করে, আপনার বলা প্রতিটি function-এ upload করে এবং update শেষ হওয়া পর্যন্ত অপেক্ষা করে। বেশি তাড়াতাড়ি call করলে পুরোনো code চলতে পারে।

নতুন code deploy করুন:

```bash
chmod +x deploy.sh
./deploy.sh dva-lab-orders
```

Function-টি call করুন:

```bash
./invoke.sh dva-lab-orders '{}'
```

সঙ্গে সঙ্গে আবার call করুন:

```bash
./invoke.sh dva-lab-orders '{}'
```

`calls` প্রথমে 1, তারপর 2 হওয়ার কথা। দ্বিতীয় call একই environment আবার ব্যবহার করেছে, তাই variable-টি তখনো ছিল।

### ধাপ 2.3: Log পড়ুন

```bash
aws logs tail /aws/lambda/dva-lab-orders --since 5m
```

Log আসতে কয়েক সেকেন্ড লাগতে পারে। এই লাইনগুলো খুঁজুন:

```text
INIT: runs once for each environment
INVOKE: call 1, request 5f0c...
REPORT RequestId: 5f0c... Duration: 1.9 ms ... Init Duration: 92.4 ms
INVOKE: call 2, request 8a1d...
REPORT RequestId: 8a1d... Duration: 1.2 ms ...
```

আপনার সংখ্যাগুলো আলাদা হবে। শুধু প্রথম `REPORT` লাইনে `Init Duration` আছে: সেটিই ছিল **cold start**।

Default হিসেবে log অনির্দিষ্টকাল থেকে যায় এবং তার চার্জও হতে থাকে। তার বদলে 7 দিন পরে delete হতে দিন:

```bash
aws logs put-retention-policy --log-group-name /aws/lambda/dva-lab-orders \
  --retention-in-days 7
```

- [ ] `INIT` লাইনটি একবার এবং `INVOKE` লাইনটি দুবার পেয়েছেন
- [ ] আবার deploy করে function-টি call করুন এবং দেখুন `calls` আবার 1 হয়েছে

> **কেন এটি গুরুত্বপূর্ণ:** SDK client ও connection handler-এর বাইরে তৈরি করুন, যাতে warm call-গুলো সেগুলো আবার ব্যবহার করতে পারে। সেখানে কখনো একজন user-এর data রাখবেন না, কারণ পরের request সেটি পড়ে ফেলতে পারে।

## লেভেল 3: Memory, timeout ও environment variable

**লক্ষ্য:** code না বদলে function কীভাবে চলে তা বদলানো।

### ধাপ 3.1: মাপার মতো কিছু যোগ করুন

::: python
এটি `app.py` নামে সেভ করুন:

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
এটি `app.mjs` নামে সেভ করুন:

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
এটি `src/bin/dva-lab-orders.rs` নামে সেভ করুন:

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

যে কাজের ফলাফল কোথাও ব্যবহার হয় না, compiler যেন সেটি বাদ না দেয়, `black_box` তা নিশ্চিত করে।
:::

`sleep` একটি ধীর service-এর জন্য অপেক্ষার অভিনয় করে। `work` বারবার hash হিসাব করে CPU-কে ব্যস্ত রাখে।

### ধাপ 3.2: ইচ্ছা করে timeout ঘটান, তারপর ঠিক করুন

নতুন code deploy করুন:

```bash
./deploy.sh dva-lab-orders
```

Function-কে 5 সেকেন্ড সময় নিতে বলুন:

```bash
./invoke.sh dva-lab-orders '{"sleep": 5}'
```

`"FunctionError": "Unhandled"` এবং এমন একটি message দেখবেন, যার শেষে আছে `Task timed out after 3.00 seconds`। Default হলো তিন সেকেন্ড। লক্ষ করুন, `StatusCode` তবু 200: Lambda call-টি গ্রহণ করেছে, কিন্তু আপনার function fail করেছে। তাই সব সময় `FunctionError`-ও দেখুন।

Timeout বাড়িয়ে 10 সেকেন্ড করুন, আর greeting বদলান:

```bash
aws lambda update-function-configuration --function-name dva-lab-orders \
  --timeout 10 --environment "Variables={GREETING=Welcome}" \
  --query "[Timeout, Environment]"
```

Update শেষ হওয়া পর্যন্ত অপেক্ষা করুন:

```bash
aws lambda wait function-updated-v2 --function-name dva-lab-orders
```

সেই ধীর call-টি আবার করুন:

```bash
./invoke.sh dva-lab-orders '{"sleep": 5, "name": "Ayesha"}'
```

এবার এটি সফল হবে, আর সম্ভাষণটিও বদলে গেছে। `--environment` **সব** variable বদলে দেয়, তাই যেগুলো রাখতে চান সেগুলোও প্রতিবার লিখুন।

### ধাপ 3.3: Memory বাড়িয়ে বেশি CPU নিন

Function-কে কিছু ভারী কাজ দিন, আর `workMs` খেয়াল করুন:

```bash
./invoke.sh dva-lab-orders '{"work": 300000}'
```

Memory বাড়িয়ে 1,024 MB করুন:

```bash
aws lambda update-function-configuration --function-name dva-lab-orders \
  --memory-size 1024 --query MemorySize
```

Update শেষ হওয়া পর্যন্ত অপেক্ষা করুন:

```bash
aws lambda wait function-updated-v2 --function-name dva-lab-orders
```

একই কাজ আবার দিন:

```bash
./invoke.sh dva-lab-orders '{"work": 300000}'
```

`workMs` তুলনা করুন। 1,024 MB-তে একই কাজ কয়েক গুণ তাড়াতাড়ি শেষ হওয়ার কথা, যদিও কাজটিতে memory প্রায় লাগেই না। Lambda-তে CPU-র আলাদা কোনো setting নেই: **memory বাড়লে CPU বাড়ে**, আর 1,769 MB-তে পুরো একটি vCPU পাওয়া যায়।

আবার মাঝারি মানে ফিরিয়ে আনুন:

```bash
aws lambda update-function-configuration --function-name dva-lab-orders \
  --memory-size 256 --query MemorySize
```

Update শেষ হওয়া পর্যন্ত অপেক্ষা করুন:

```bash
aws lambda wait function-updated-v2 --function-name dva-lab-orders
```

- [ ] Timeout দেখেছেন এবং শুধু configuration বদলে ঠিক করেছেন
- [ ] দুটি `workMs` মানই লিখে রেখেছেন এবং পার্থক্যের কারণ বলতে পারেন

> **পরীক্ষার জন্য:** "CPU-bound" বা "compute-heavy" দেখলে memory বাড়ানোর কথা ভাবুন। Function যদি অন্য কিছুর জন্য অপেক্ষা করে, তাহলে memory বাড়িয়ে তেমন লাভ হয় না।

## লেভেল 4: Least privilege মেনে data সেভ করুন

**লক্ষ্য:** DynamoDB-তে লেখা, `AccessDenied` দেখা এবং ঠিকভাবে সমাধান করা।

### ধাপ 4.1: একটি table তৈরি করুন

Table তৈরি করুন:

```bash
aws dynamodb create-table --table-name dva-lab-orders \
  --attribute-definitions AttributeName=orderId,AttributeType=S \
  --key-schema AttributeName=orderId,KeyType=HASH \
  --billing-mode PAY_PER_REQUEST --query TableDescription.TableStatus
```

Table ready হওয়া পর্যন্ত অপেক্ষা করুন:

```bash
aws dynamodb wait table-exists --table-name dva-lab-orders
```

### ধাপ 4.2: Order-এর code লিখুন

মূল কাজের code আলাদা file-এ রাখুন, যাতে পরে অন্য function-ও ব্যবহার করতে পারে।

::: python
এটি `orders.py` নামে সেভ করুন:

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

এটি `app.py` নামে সেভ করুন:

```python
from orders import save_order


def handler(event, context):
    return save_order(event)
```
:::

::: node
এটি `orders.mjs` নামে সেভ করুন:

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

এটি `app.mjs` নামে সেভ করুন:

```javascript
import { saveOrder } from "./orders.mjs";

export const handler = async (event) => saveOrder(event);
```

Document client থাকায় সাধারণ JavaScript মান ব্যবহার করা যায়। মূল client দিয়ে করলে প্রতিটির জন্য `{ S: "A1" }` লিখতে হতো।
:::

::: rust
এটি `src/lib.rs` নামে সেভ করুন:

```rust
pub mod orders;
```

এটি `src/orders.rs` নামে সেভ করুন:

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

এটি `src/bin/dva-lab-orders.rs` নামে সেভ করুন:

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

`DisplayErrorContext` গুরুত্বপূর্ণ। এটি ছাড়া SDK error শুধু `service error` দেখায়, আসল কারণ আড়ালে থাকে। Rust ফলাফলের field-গুলো ভিন্ন ক্রমেও দেখাতে পারে, JSON-এ তাতে কিছু যায় আসে না।
:::

- Database client তৈরি হয় handler-এর **বাইরে**, তাই warm call-গুলো একই connection আবার ব্যবহার করে।
- টাকার হিসাব পূর্ণ সংখ্যার cent-এ রাখা হয়েছে, এতে rounding-এর ভুল হয় না।
- Condition-টির কারণে order ID নতুন হলেই কেবল order সেভ হয়। একই order দুবার পাঠালেও ক্ষতি নেই। একে **idempotent** বলে, এবং লেভেল 6 ও 7-এ এটি কাজে লাগবে।

### ধাপ 4.3: Permission ছাড়াই চালান

Function-কে জানান কোন table ব্যবহার করবে:

```bash
aws lambda update-function-configuration --function-name dva-lab-orders \
  --environment "Variables={TABLE_NAME=dva-lab-orders}" --query Environment
```

Update শেষ হওয়া পর্যন্ত অপেক্ষা করুন:

```bash
aws lambda wait function-updated-v2 --function-name dva-lab-orders
```

Order-এর code deploy করুন:

```bash
./deploy.sh dva-lab-orders
```

একটি order save করার চেষ্টা করুন:

```bash
./invoke.sh dva-lab-orders \
  '{"orderId": "A1", "items": [{"priceCents": 1250, "quantity": 2}]}'
```

একটি `AccessDeniedException` দেখতে পাবেন। ভালো করে পড়ুন। এতে **role**, **action** (`dynamodb:PutItem`) ও **resource**-এর নাম আছে। আপনার policy-তে ঠিক এই তিনটিই লাগবে।

### ধাপ 4.4: ঠিক ততটুকুই permission দিন

Policy লিখুন। এভাবে file লিখলে আপনার Region ও account number নিজে থেকেই বসে যায়:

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

Policy-টি role-এ যোগ করুন, আর IAM-এ কার্যকর হতে কয়েক সেকেন্ড সময় দিন:

```bash
aws iam put-role-policy --role-name dva-lab-role \
  --policy-name save-orders --policy-document file://table-policy.json
sleep 15
```

Order-টি আবার save করুন:

```bash
./invoke.sh dva-lab-orders \
  '{"orderId": "A1", "items": [{"priceCents": 1250, "quantity": 2}]}'
```

একই order দ্বিতীয়বার পাঠান:

```bash
./invoke.sh dva-lab-orders \
  '{"orderId": "A1", "items": [{"priceCents": 1250, "quantity": 2}]}'
```

Table-এ item-টি দেখুন:

```bash
aws dynamodb get-item --table-name dva-lab-orders \
  --key '{"orderId": {"S": "A1"}}'
```

প্রথম call-এ `"totalCents": 2500` ও `"duplicate": false` আসে। দ্বিতীয়টিতে আসে `"duplicate": true`, আর table-এ তখনো একটিই item থাকে। এখনো `AccessDeniedException` পেলে IAM-এর জন্য আরেকটু অপেক্ষা করে আবার চেষ্টা করুন।

- [ ] Error message-এ action ও resource কোনটি তা দেখাতে পারেন
- [ ] একই order আবার পাঠালেও table বদলায়নি

> **পরীক্ষার জন্য:** function তার **execution role** ব্যবহার করে, আপনার নিজের permission নয়। Code বা environment variable-এ কখনো access key রাখবেন না।

## লেভেল 5: Layer দিয়ে code ভাগাভাগি করুন

**লক্ষ্য:** একাধিক function-এর লাগে এমন কিছু তাদের package-এর বাইরে নেওয়া।

Layer হলো একটি zip file, যা Lambda `/opt`-এ খুলে রাখে। এতে library, custom runtime বা data file থাকতে পারে।

::: python
Python layer-এর code খোঁজে `python` নামের folder-এ। অন্য folder-এ রাখলে import fail করবে।
:::

::: node
Node.js-এর layer code থাকে `nodejs` নামের folder-এ। পুরোনো ধরনের `require` নাম দিয়ে `nodejs/node_modules`-এর package খুঁজে পায়, কিন্তু ES module সেখানে খোঁজে না। তাই এই ল্যাবে file-টি পুরো path দিয়ে import করা হয়েছে: `/opt/nodejs/pricing.mjs`।
:::

::: rust
Rust compile হয়ে একটিমাত্র program হয়, তাই layer দিয়ে function-গুলোর মধ্যে Rust code ভাগাভাগি করা যায় না। Code ভাগ করুন আপনার library `src/lib.rs`-এ, যা build-এর সময় প্রতিটি program-এর ভেতরে ঢুকে যায়। তবে **data file**-এর জন্য layer এখনো কাজের। এখানে এতে দামের নিয়ম রাখা হয়েছে, তাই code আবার build না করেই নিয়ম বদলানো যাবে।
:::

### ধাপ 5.1: Layer বানিয়ে publish করুন

দামের নতুন code খুব বড় পরিমাণের order-ও ফিরিয়ে দেয়।

::: python
এটি `layer/python/pricing.py` নামে সেভ করুন:

```python
MAX_QUANTITY = 100


def total_cents(items):
    if any(item["quantity"] > MAX_QUANTITY for item in items):
        raise ValueError(f"quantity must be {MAX_QUANTITY} or less")
    return sum(item["priceCents"] * item["quantity"] for item in items)
```
:::

::: node
এটি `layer/nodejs/pricing.mjs` নামে সেভ করুন:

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
এটি `layer/pricing.json` নামে সেভ করুন:

```json
{ "maxQuantity": 100 }
```

এটি `src/pricing.rs` নামে সেভ করুন:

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

`LazyLock` প্রতিটি environment-এ file-টি মাত্র একবার পড়ে, যখন প্রথম দরকার হয়।
:::

Layer-এর zip file তৈরি করুন:

```bash
(cd layer && zip -qr ../layer.zip .)
```

Layer publish করুন, আর এর ARN `lab.env`-এ রাখুন:

```bash
LAYER_ARN=$(aws lambda publish-layer-version --layer-name dva-lab-pricing \
  --zip-file fileb://layer.zip --compatible-runtimes "$RUNTIME" \
  --query LayerVersionArn --output text)
echo "export LAYER_ARN=$LAYER_ARN" >> lab.env
echo "$LAYER_ARN"
```

ARN-টির শেষে `:1` থাকে। Layer version বদলানো যায় না: পরিবর্তন publish করলে version 2 তৈরি হয়।

### ধাপ 5.2: আগে attach করুন, তারপর ব্যবহার করুন

আগে layer attach করুন, যাতে নতুন code কখনো সেটি ছাড়া না চলে।

```bash
aws lambda update-function-configuration --function-name dva-lab-orders \
  --layers "$LAYER_ARN" --query "Layers[].Arn"
```

Update শেষ হওয়া পর্যন্ত অপেক্ষা করুন:

```bash
aws lambda wait function-updated-v2 --function-name dva-lab-orders
```

এবার order-এর code বদলে এটি ব্যবহার করুন। আপনার ভাষার command-টি একবারই চালান।

::: python
```bash
perl -pi -e 's/^from botocore.*$/$&\nfrom pricing import total_cents/; s/total = sum.*$/total = total_cents(order["items"])/' orders.py
cat orders.py
```

এটি অন্য import-গুলোর নিচে `from pricing import total_cents` যোগ করে এবং মোট দাম হিসাব করতে সেটি call করে।
:::

::: node
```bash
perl -pi -e 's|^export class InvalidOrder.*$|import { InvalidOrder, getTotalCents } from "/opt/nodejs/pricing.mjs";\nexport { InvalidOrder };|; s|= items.reduce.*$|= getTotalCents(items);|' orders.mjs
cat orders.mjs
```

এটি layer থেকে `getTotalCents` ও `InvalidOrder` import করে এবং মোট দাম হিসাব করতে `getTotalCents` call করে। Error class-টি এখন layer-এ আছে, তাই অন্য file-এর জন্য `orders.mjs` সেটি আবার export করে।
:::

::: rust
```bash
echo "pub mod pricing;" >> src/lib.rs
perl -pi -e 's/= input\.items\.iter\(\)\.map.*$/= crate::pricing::total_cents(&input.items)?;/' src/orders.rs
cat src/orders.rs
```

এটি নতুন file-টি আপনার library-তে যোগ করে এবং মোট দাম হিসাব করতে `total_cents` call করে।
:::

নতুন code deploy করুন:

```bash
./deploy.sh dva-lab-orders
```

একটি সাধারণ order save করুন:

```bash
./invoke.sh dva-lab-orders \
  '{"orderId": "A2", "items": [{"priceCents": 500, "quantity": 3}]}'
```

এবার একটি item 500টি চান, যা limit-এর বেশি:

```bash
./invoke.sh dva-lab-orders \
  '{"orderId": "A3", "items": [{"priceCents": 500, "quantity": 500}]}'
```

প্রথম call `"totalCents": 1500` ফেরত দেয়। দ্বিতীয়টি `quantity must be 100 or less` দেখিয়ে fail করে। Function দামের file-টি খুঁজে না পেলে `unzip -l layer.zip` দিয়ে folder-এর নাম মিলিয়ে দেখুন।

- [ ] Function-টি layer-সহ কাজ করছে
- [ ] 500টি item-এর order ফিরিয়ে দেওয়া হয়েছে

> **পরীক্ষার জন্য:** একটি function সর্বোচ্চ 5টি layer ব্যবহার করতে পারে, আর সেগুলো 250 MB unzipped limit-এর মধ্যে গোনা হয়। Package খুব বড় হলে container image ব্যবহার করুন।

## লেভেল 6: Asynchronous call ও failure

**লক্ষ্য:** কে retry করে তা দেখা এবং failed event-এর রেকর্ড রাখা।

### ধাপ 6.1: Function-কে fail করার সুযোগ দিন

::: python
এটি `app.py` নামে সেভ করুন:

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
এটি `app.mjs` নামে সেভ করুন:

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
এটি `src/bin/dva-lab-orders.rs` নামে সেভ করুন:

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

`init_default_subscriber` structured logging চালু করে, যা লেভেল 11-এ ব্যবহার করবেন।
:::

`release` ও `version` লেভেল 9-এ কাজে লাগবে।

নতুন code deploy করুন:

```bash
./deploy.sh dva-lab-orders
```

Function-টিকে fail করান:

```bash
./invoke.sh dva-lab-orders '{"fail": true}'
```

এই call-টি **synchronous**: আপনি অপেক্ষা করেছেন এবং error-টি পেয়েছেন। Lambda এটি retry করে না। সে দায়িত্ব caller-এর।

### ধাপ 6.2: Failed event রাখার জায়গা দিন

Failed event রাখার জন্য একটি queue তৈরি করুন:

```bash
aws sqs create-queue --queue-name dva-lab-failures
```

Queue-এর address `lab.env`-এ রাখুন:

```bash
FAILURES_URL=$(aws sqs get-queue-url --queue-name dva-lab-failures \
  --query QueueUrl --output text)
echo "export FAILURES_URL=$FAILURES_URL" >> lab.env
```

শুধু এই queue-তে message পাঠানোর permission দিয়ে একটি policy লিখুন:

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

Policy-টি role-এ যোগ করুন, আর IAM-এ কার্যকর হতে কয়েক সেকেন্ড সময় দিন:

```bash
aws iam put-role-policy --role-name dva-lab-role \
  --policy-name send-failures --policy-document file://failures-policy.json
sleep 15
```

একবার retry করতে দিন, তারপর failed event queue-তে পাঠাতে বলুন:

```bash
aws lambda put-function-event-invoke-config --function-name dva-lab-orders \
  --maximum-retry-attempts 1 \
  --destination-config "OnFailure={Destination=arn:aws:sqs:${AWS_REGION}:${ACCOUNT_ID}:dva-lab-failures}"
```

Lambda সাধারণত দুবার retry করে, প্রথমে 1 মিনিট ও পরে 2 মিনিট অপেক্ষা করে। সময় বাঁচাতে ল্যাবে একবার retry রাখা হয়েছে।

### ধাপ 6.3: Asynchronous ভাবে call করুন

```bash
./invoke.sh dva-lab-orders '{"fail": true}' --invocation-type Event
```

সঙ্গে সঙ্গে `"StatusCode": 202` পাবেন, কিন্তু কোনো ফলাফল নয়। Lambda event-টি নিজের queue-এ রেখেছে। প্রায় 90 সেকেন্ড অপেক্ষা করে দেখুন:

```bash
sleep 90
aws logs tail /aws/lambda/dva-lab-orders --since 5m --filter-pattern '"payment service is down"'
```

Queue-তে থাকা record-টি পড়ুন:

```bash
aws sqs receive-message --queue-url "$FAILURES_URL" --wait-time-seconds 20 \
  --query "Messages[0].Body" --output text
```

Error-টি দুবার দেখা যাবে, প্রায় এক মিনিটের ব্যবধানে। Queue-এর record-এ `requestPayload`-এর নিচে আপনার মূল event এবং `responsePayload`-এর নিচে error-টি থাকে। Queue খালি থাকলে আরও এক মিনিট অপেক্ষা করে শেষ command-টি আবার চালান।

- [ ] Status 202 এবং তারপর log-এ retry দেখেছেন
- [ ] Failure-এর record-এর ভেতরে মূল event-টি পেয়েছেন

> **পরীক্ষার জন্য:** S3, SNS ও EventBridge Lambda-কে asynchronous ভাবে call করে। **Destination** event-এর সঙ্গে ফলাফলও রাখে, আর dead-letter queue শুধু event-টি রাখে। Retry হয় বলে code দুবার চললেও যেন সমস্যা না হয়।

## লেভেল 7: Queue থেকে কাজ করুন

**লক্ষ্য:** SQS থেকে batch পড়া, যাতে একটি খারাপ message বাকিগুলোর ক্ষতি না করে।

```flow
Order-গুলো **dva-lab-jobs**-এ অপেক্ষা করে
Lambda একটি batch পড়ে **dva-lab-worker**-কে call করে
ভালো message delete হয়ে যায় | খারাপ message queue-এ ফিরে যায়
দুবার fail করলে খারাপ message **dva-lab-jobs-dlq**-এ চলে যায়
```

### ধাপ 7.1: Queue-গুলো তৈরি করুন

আগে dead-letter queue তৈরি করুন:

```bash
aws sqs create-queue --queue-name dva-lab-jobs-dlq
```

মূল queue-এর settings লিখুন:

```bash
cat > jobs-queue.json <<EOF
{
  "VisibilityTimeout": "30",
  "RedrivePolicy": "{\"deadLetterTargetArn\":\"arn:aws:sqs:${AWS_REGION}:${ACCOUNT_ID}:dva-lab-jobs-dlq\",\"maxReceiveCount\":\"2\"}"
}
EOF
```

মূল queue তৈরি করুন:

```bash
aws sqs create-queue --queue-name dva-lab-jobs --attributes file://jobs-queue.json
```

দুটি address-ই `lab.env`-এ রাখুন:

```bash
JOBS_URL=$(aws sqs get-queue-url --queue-name dva-lab-jobs \
  --query QueueUrl --output text)
JOBS_DLQ_URL=$(aws sqs get-queue-url --queue-name dva-lab-jobs-dlq \
  --query QueueUrl --output text)
echo "export JOBS_URL=$JOBS_URL" >> lab.env
echo "export JOBS_DLQ_URL=$JOBS_DLQ_URL" >> lab.env
```

- একটি message-এর কাজ চলার সময় **visibility timeout** সেটিকে অন্য reader-দের কাছ থেকে লুকিয়ে রাখে। AWS function-এর timeout-এর অন্তত ছয় গুণ রাখার পরামর্শ দেয়। Worker-এর timeout হবে 5 সেকেন্ড, তাই 30 ঠিক আছে।
- `maxReceiveCount` হলো dead-letter queue-এ যাওয়ার আগে একটি message কতবার receive করা যাবে। সময় বাঁচাতে ল্যাবে 2 দেওয়া হয়েছে। AWS অন্তত 5 রাখার পরামর্শ দেয়।

### ধাপ 7.2: Worker লিখুন ও তৈরি করুন

::: python
এটি `worker.py` নামে সেভ করুন:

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
এটি `worker.mjs` নামে সেভ করুন:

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
এটি `src/bin/dva-lab-worker.rs` নামে সেভ করুন:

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

এটি শুধু failed message-গুলো ফেরত দেয়। বাকিগুলো Lambda queue থেকে delete করে ফেলে।

Role-কে queue থেকে পড়ার permission দিন, আর IAM-এ কার্যকর হতে কয়েক সেকেন্ড সময় দিন:

```bash
aws iam attach-role-policy --role-name dva-lab-role \
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaSQSQueueExecutionRole
sleep 15
```

Code package করুন:

```bash
./build.sh
```

Worker function তৈরি করুন:

```bash
aws lambda create-function --function-name dva-lab-worker \
  --runtime "$RUNTIME" --architectures arm64 --handler worker.handler \
  --role "arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-role" \
  --zip-file fileb://dist/dva-lab-worker.zip --timeout 5 --memory-size 256 \
  --layers "$LAYER_ARN" \
  --environment "Variables={TABLE_NAME=dva-lab-orders}"
```

Function active হওয়া পর্যন্ত অপেক্ষা করুন:

```bash
aws lambda wait function-active-v2 --function-name dva-lab-worker
```

দুটি function একই order-এর code ব্যবহার করে, তবে প্রতিটির handler আলাদা। ল্যাব ছোট রাখতে দুটিকেই একই role দেওয়া হয়েছে। আসল কাজে প্রতিটি function-কে আলাদা role দিন, শুধু প্রয়োজনীয় permission-সহ।

### ধাপ 7.3: Queue-টি যুক্ত করুন

```bash
aws lambda create-event-source-mapping --function-name dva-lab-worker \
  --event-source-arn "arn:aws:sqs:${AWS_REGION}:${ACCOUNT_ID}:dva-lab-jobs" \
  --batch-size 10 --function-response-types ReportBatchItemFailures
```

এই **event source mapping**-এর কারণে Lambda আপনার হয়ে queue-টি poll করে। SQS নিজে কখনো Lambda-কে call করে না। `ReportBatchItemFailures` না দিলে Lambda আপনার code-এর ফেরত দেওয়া list উপেক্ষা করত এবং সব message delete করে ফেলত।

### ধাপ 7.4: দুটি ভালো ও একটি খারাপ order পাঠান

এটি `jobs.json` নামে সেভ করুন:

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

Message তিনটি পাঠান:

```bash
aws sqs send-message-batch --queue-url "$JOBS_URL" --entries file://jobs.json
```

Retry শেষ হওয়া পর্যন্ত অপেক্ষা করুন, তারপর worker-এর log পড়ুন:

```bash
sleep 100
aws logs tail /aws/lambda/dva-lab-worker --since 5m
```

কোন কোন order save হয়েছে, দেখুন:

```bash
aws dynamodb scan --table-name dva-lab-orders --query "Items[].orderId.S"
```

Dead-letter queue-তে কী আছে, দেখুন:

```bash
aws sqs receive-message --queue-url "$JOBS_DLQ_URL" --wait-time-seconds 20 \
  --query "Messages[0].Body" --output text
```

Q1 ও Q3 table-এ আছে। Q2-তে কোনো item নেই, তাই সেটি প্রায় 30 সেকেন্ডের ব্যবধানে দুবার fail করে dead-letter queue-এ গেছে। Mapping চালু হতে এক মিনিট লাগতে পারে, তাই এখনো কিছু না ঘটলে একটু অপেক্ষা করে আবার দেখুন।

- [ ] শুধু খারাপ message-টিরই retry হয়েছে
- [ ] খারাপ message-টি dead-letter queue-এ আছে

> **পরীক্ষার জন্য:** SQS-এর ক্ষেত্রে dead-letter queue দিন **source queue**-এ, function-এ নয়। Function-এর নিজের dead-letter queue শুধু asynchronous call-এর জন্য।

## লেভেল 8: একটি web address দিন

**লক্ষ্য:** HTTPS দিয়ে function-টি call করা এবং অচেনা কাউকে ঢুকতে না দেওয়া।

**Function URL** হলো function-কে একটি address দেওয়ার সবচেয়ে সহজ উপায়। API key, request validation, caching বা Cognito authoriser-এর মতো feature লাগলে API Gateway বেছে নিন।

### ধাপ 8.1: একটি HTTP handler লিখুন

Web request-এর গঠন আলাদা: order-টি `body`-র ভেতরে text হিসেবে আসে।

::: python
এটি `api.py` নামে সেভ করুন:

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
এটি `api.mjs` নামে সেভ করুন:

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
এটি `src/bin/dva-lab-api.rs` নামে সেভ করুন:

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

বড় web API-র জন্য `lambda_http` library দেখুন, এটি সাধারণ HTTP request ও response type দেয়।
:::

ভুল request হলে 400 ফেরত যায়, তাই caller বোঝে ভুলটি তার। অপ্রত্যাশিত error ধরা হয় না, তাই caller একটি 5xx status পায় এবং Lambda সেটিকে failed run হিসেবে গোনে।

### ধাপ 8.2: Function ও তার URL তৈরি করুন

Code package করুন:

```bash
./build.sh
```

Function তৈরি করুন:

```bash
aws lambda create-function --function-name dva-lab-api \
  --runtime "$RUNTIME" --architectures arm64 --handler api.handler \
  --role "arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-role" \
  --zip-file fileb://dist/dva-lab-api.zip --timeout 10 --memory-size 256 \
  --layers "$LAYER_ARN" \
  --environment "Variables={TABLE_NAME=dva-lab-orders}"
```

Function active হওয়া পর্যন্ত অপেক্ষা করুন:

```bash
aws lambda wait function-active-v2 --function-name dva-lab-api
```

Address দেওয়ার আগে, যেমন request এটি পাবে তেমন একটি দিয়ে test করুন:

```bash
./invoke.sh dva-lab-api \
  '{"body": "{\"orderId\": \"T1\", \"items\": [{\"priceCents\": 700, \"quantity\": 1}]}"}'
```

এবার এমন কিছু পাঠান যা JSON নয়:

```bash
./invoke.sh dva-lab-api '{"body": "not JSON"}'
```

প্রথমটি `"statusCode": 201` এবং দ্বিতীয়টি `"statusCode": 400` ফেরত দেয়। এবার URL তৈরি করুন:

```bash
API_URL=$(aws lambda create-function-url-config --function-name dva-lab-api \
  --auth-type AWS_IAM --query FunctionUrl --output text)
echo "export API_URL=$API_URL" >> lab.env
source lab.env
echo "$API_URL"
```

`AWS_IAM` শুধু সেই request গ্রহণ করে, যা permission আছে এমন AWS credentials দিয়ে sign করা। অন্য বিকল্প `NONE` সব যাচাই আপনার code-এর ওপর ছেড়ে দেয় এবং address-টি public হয়ে যেতে পারে, তাই এই ল্যাবে সেটি ব্যবহার করা হয়নি।

### ধাপ 8.3: Signature ছাড়া ও signature-সহ call করুন

```bash
curl -s -i "$API_URL"
```

`403` দেখতে পাবেন। এবার request-টি sign করুন। এটি `call-api.sh` নামে সেভ করুন:

```bash
#!/bin/bash
eval "$(aws configure export-credentials --format env)"
curl -s -w "\nHTTP %{http_code}\n" "$API_URL" \
  --aws-sigv4 "aws:amz:${AWS_REGION}:lambda" \
  --user "${AWS_ACCESS_KEY_ID}:${AWS_SECRET_ACCESS_KEY}" \
  ${AWS_SESSION_TOKEN:+-H "x-amz-security-token: $AWS_SESSION_TOKEN"} \
  -H "Content-Type: application/json" -d "$1"
```

একটি order পাঠান:

```bash
chmod +x call-api.sh
./call-api.sh '{"orderId": "W1", "items": [{"priceCents": 700, "quantity": 1}]}'
```

একই order আবার পাঠান:

```bash
./call-api.sh '{"orderId": "W1", "items": [{"priceCents": 700, "quantity": 1}]}'
```

কোনো item ছাড়া একটি order পাঠান:

```bash
./call-api.sh '{"orderId": "W2"}'
```

প্রথমে 201, তারপর একই order-এর জন্য 200, তারপর স্পষ্ট message-সহ 400 দেখতে পাবেন। Request sign করতে script-টি আপনার বর্তমান credentials পড়ে। সেগুলো print বা সেভ করে না।

- [ ] Sign না করা request 403 পেয়েছে
- [ ] 201, 200 ও 400 তিনটিই দেখেছেন

> **পরীক্ষার জন্য:** function URL call করতে `lambda:InvokeFunctionUrl` ও `lambda:InvokeFunction` দুটিই লাগে। একই account-এ caller-এর IAM policy-তে এগুলোর permission দিলেই যথেষ্ট।

## লেভেল 9: নিরাপদে release করুন

**লক্ষ্য:** প্রথমে অল্প traffic নতুন code-এ পাঠানো এবং কয়েক সেকেন্ডে rollback করা।

### ধাপ 9.1: Version 1 publish করে একটি alias দিন

একটি version publish করুন, আর এর number মনে রাখুন:

```bash
V1=$(aws lambda publish-version --function-name dva-lab-orders \
  --query Version --output text)
```

`prod` নামে একটি alias তৈরি করে সেই version-এর দিকে point করুন:

```bash
aws lambda create-alias --function-name dva-lab-orders --name prod \
  --function-version "$V1"
```

Alias দিয়ে function-টি call করুন:

```bash
./invoke.sh dva-lab-orders '{"orderId": "R1", "items": [{"priceCents": 100, "quantity": 1}]}' \
  --qualifier prod
```

- `$LATEST` হলো আপনার কাজের copy, এটি বদলাতে পারে।
- **Version** হলো code ও setting-এর এমন একটি snapshot, যা আর বদলানো যায় না।
- **Alias** হলো একটি নাম, যা কোনো version-কে নির্দেশ করে। Caller-রা `prod` ব্যবহার করে, নম্বর জানার দরকার হয় না।

### ধাপ 9.2: Version 2 publish করুন

আপনার code-এ release-এর নাম `"one"` থেকে `"two"` করুন:

```bash
perl -pi -e 's/"one"/"two"/' "$SOURCE"
```

এটি deploy করুন:

```bash
./deploy.sh dva-lab-orders
```

Version 2 publish করুন, আর দুটি number-ই `lab.env`-এ রাখুন:

```bash
V2=$(aws lambda publish-version --function-name dva-lab-orders \
  --query Version --output text)
echo "export V1=$V1 V2=$V2" >> lab.env
echo "old: $V1, new: $V2"
```

`prod`-এর caller-রা এখনো প্রথম release পাচ্ছে। শুধু publish করলে কারও traffic সরে না।

### ধাপ 9.3: নতুন version-এ 30% traffic পাঠান

নতুন version-কে 30% call দিন:

```bash
aws lambda update-alias --function-name dva-lab-orders --name prod \
  --function-version "$V1" \
  --routing-config "{\"AdditionalVersionWeights\": {\"$V2\": 0.3}}"
```

`prod` 20 বার call করুন:

```bash
for i in $(seq 1 20); do
  ./invoke.sh dva-lab-orders "{\"orderId\": \"C$i\", \"items\": [{\"priceCents\": 100, \"quantity\": 1}]}" \
    --qualifier prod | grep release
done
```

20টি call-এর মধ্যে প্রায় ছয়টিতে `"release": "two"` আসার কথা। এটি random, তাই আপনার সংখ্যা কমবেশি হবে। আসল কাজে প্রথম ধাপে সাধারণত 5% বা 10% দেওয়া হয় এবং error-এর দিকে নজর রাখা হয়।

### ধাপ 9.4: Release শেষ করুন, তারপর rollback অনুশীলন করুন

সবাইকে version 2-এ নিন:

```bash
aws lambda update-alias --function-name dva-lab-orders --name prod \
  --function-version "$V2" --routing-config '{"AdditionalVersionWeights": {}}'
```

এবার rollback করুন। একটিই command, কিছু upload করতে হয় না:

```bash
aws lambda update-alias --function-name dva-lab-orders --name prod \
  --function-version "$V1"
```

পরের লেভেলের জন্য আবার version 2-এ ফিরে যান:

```bash
aws lambda update-alias --function-name dva-lab-orders --name prod \
  --function-version "$V2"
```

- [ ] Traffic ভাগ থাকা অবস্থায় দুটি release-ই দেখেছেন
- [ ] কোনো code deploy না করে rollback করেছেন

> **পরীক্ষার জন্য:** একটি alias দুটি **published** version-এর মধ্যে traffic ভাগ করতে পারে, `$LATEST`-এ কখনো নয়। CodeDeploy এই কাজটি automatic করে, যা লেভেল 12-এ দেখবেন।

## লেভেল 10: Concurrency ও scaling

**লক্ষ্য:** function-এর সীমা বেঁধে দেওয়া, আর খরচ করা যুক্তিযুক্ত হলে cold start দূর করা।

**Concurrency** হলো একই মুহূর্তে কতগুলো request চলছে: প্রতি সেকেন্ডের request সংখ্যা গুণ সেকেন্ডে গড় duration। যেমন, প্রতি সেকেন্ডে 100টি request এবং প্রতিটি 0.5 সেকেন্ড হলে লাগে 50।

### ধাপ 10.1: আপনার account-এর limit দেখুন

```bash
aws lambda get-account-settings --query AccountLimit
```

`ConcurrentExecutions` ওই Region-এর সব function ভাগাভাগি করে ব্যবহার করে। Default 1,000, তবে নতুন account-এ অনেক কম থাকতে পারে।

### ধাপ 10.2: Reserved concurrency-কে জরুরি brake হিসেবে ব্যবহার করুন

Function-এর limit 0 করুন, এতে সব call বন্ধ হয়ে যায়:

```bash
aws lambda put-function-concurrency --function-name dva-lab-orders \
  --reserved-concurrent-executions 0
sleep 5
```

Call করার চেষ্টা করুন:

```bash
./invoke.sh dva-lab-orders '{"fail": true}'
```

Limit সরিয়ে দিন, যাতে function আবার কাজ করে:

```bash
aws lambda delete-function-concurrency --function-name dva-lab-orders
```

`TooManyRequestsException` দেখতে পাবেন, এটি throttle (429)। CLI আগে নিজে কয়েকবার retry করে, তাই একটু সময় লাগে। Function-এর code একবারও চলেনি।

0-এর বেশি সংখ্যা দিলে reserved concurrency দুটি কাজ করে: এই function-এর জন্য capacity আলাদা করে রাখে, **এবং** তার বেশি উঠতে দেয় না। এতে database অতিরিক্ত connection থেকে রক্ষা পায়। এর বাড়তি চার্জ নেই, আর এটি cold start ঠেকায় না।

### ধাপ 10.3: ঐচ্ছিক: একটি environment তৈরি রাখুন

> **চালু থাকা পর্যন্ত এই ধাপে টাকা খরচ হয়।** একবারে শেষ করুন এবং কাজ হওয়ামাত্র delete command চালান। ধাপ 10.1-এ `ConcurrentExecutions` খুব কম দেখালে এটি বাদ দিন, কারণ AWS request-টি ফিরিয়ে দেবে।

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

Test করার আগে `READY` আসা পর্যন্ত অপেক্ষা করুন। Environment আগে থেকেই তৈরি ছিল, তাই caller-কে Init-এর জন্য অপেক্ষা করতে হয় না। এটি version বা alias-এ কাজ করে, `$LATEST`-এ কখনো নয়।

### কোনটি বেছে নেবেন?

| আপনার দরকার | বেছে নিন | বাড়তি চার্জ |
| --- | --- | --- |
| Database রক্ষা করা, বা capacity নিশ্চিত করা | Reserved concurrency | না |
| Cold start একেবারে না থাকা, আর traffic অনুমান করা যায় | Provisioned concurrency | হ্যাঁ, configure করা থাকা পর্যন্ত |
| লম্বা start কমানো, আর traffic অনিয়মিত | SnapStart | Java-তে না; Python ও .NET-এ হ্যাঁ |

SnapStart Init-এর পরে একটি snapshot রাখে এবং নতুন environment সেখান থেকে শুরু করে। এখানে এটি চালু করা হয়নি, কারণ Python-এ SnapStart ব্যবহার করে এমন প্রতিটি published version-এর জন্য সেটি delete করা পর্যন্ত চার্জ হয়।

::: python
Python 3.12 ও পরের version-এ SnapStart কাজ করে। ধীর start-এর সাধারণ কারণ হলো বড় library import করা।
:::

::: node
Node.js-এ SnapStart সমর্থিত নয়। Start দ্রুত রাখতে esbuild-এর মতো tool দিয়ে code একটি ছোট file-এ bundle করুন এবং শুধু যে SDK client লাগে সেগুলোই import করুন।
:::

::: rust
OS-only runtime-এ SnapStart সমর্থিত নয়, তাই Rust-এ এটি নেই। দরকারও কম হয়: compile করা program-এর কোনো language runtime চালু করতে হয় না।
:::

- [ ] Function-টি delete না করে থামিয়েছেন, তারপর আবার চালু করেছেন
- [ ] ধাপ 10.3 করে থাকলে provisioned concurrency delete করে ফেলেছেন

## লেভেল 11: ঠিকভাবে monitor করুন

**লক্ষ্য:** log-কে খোঁজার উপযোগী করা, একটি ব্যবসায়িক metric রাখা, request trace করা এবং alarm দেওয়া।

### ধাপ 11.1: Structured log ও একটি metric লিখুন

Order-এর code-এর বদলে এই version-টি দিন। এটি প্রতিটি ফলাফল field-সহ log করে এবং প্রতিটি order-এর মূল্য record করে।

::: python
এটি `orders.py` নামে সেভ করুন:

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
এটি `orders.mjs` নামে সেভ করুন:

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

Metric-এর জন্য `process.stdout.write` ব্যবহার করা হয়েছে, কারণ JSON log চালু থাকলে `console.log` সেটিকে আরেকটি JSON object-এর ভেতরে মুড়ে দিত, আর CloudWatch তা চিনতে পারত না।
:::

::: rust
এটি `src/metrics.rs` নামে সেভ করুন:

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

তারপর নতুন file-টি আপনার library-তে যোগ করুন এবং order-এর code থেকে call করুন:

```bash
echo "pub mod metrics;" >> src/lib.rs
perl -pi -e 's|^(\s+)return Ok\(json!\(\{ "orderId": order.id, "duplicate": true.*$|$1tracing::info!(orderId = order.id, "duplicate order");\n$&|; s|^    Ok\(json!\(\{ "orderId": order.id, "totalCents".*$|    tracing::info!(orderId = order.id, totalCents = order.total_cents, "order saved");\n    crate::metrics::record_order_value(order.total_cents);\n$&|' src/orders.rs
tail -n 28 src/orders.rs
```

Command-টি প্রতিটি ফলাফলের আগে একটি `tracing::info!` লাইন যোগ করে এবং নতুন order-এর metric record করে। `tracing` হলো structured log-এর জন্য Rust-এর প্রচলিত library।
:::

Metric-টি **embedded metric format**-এর JSON। CloudWatch নিজেই সেটিকে metric বানিয়ে নেয়, তাই function-কে বাড়তি API call করতে হয় না এবং বাড়তি permission-ও লাগে না।

### ধাপ 11.2: JSON log ও tracing চালু করুন

Role-কে X-Ray-তে trace পাঠানোর permission দিন, আর IAM-এ কার্যকর হতে কয়েক সেকেন্ড সময় দিন:

```bash
aws iam attach-role-policy --role-name dva-lab-role \
  --policy-arn arn:aws:iam::aws:policy/AWSXRayDaemonWriteAccess
sleep 15
```

JSON log ও tracing চালু করুন:

```bash
aws lambda update-function-configuration --function-name dva-lab-orders \
  --logging-config LogFormat=JSON,ApplicationLogLevel=INFO,SystemLogLevel=INFO \
  --tracing-config Mode=Active --query "[LoggingConfig, TracingConfig]"
```

Update শেষ হওয়া পর্যন্ত অপেক্ষা করুন:

```bash
aws lambda wait function-updated-v2 --function-name dva-lab-orders
```

নতুন code deploy করুন:

```bash
./deploy.sh dva-lab-orders
```

তিনটি order save করুন:

```bash
for i in 1 2 3; do
  ./invoke.sh dva-lab-orders "{\"orderId\": \"M$i\", \"items\": [{\"priceCents\": 1000, \"quantity\": $i}]}"
done
```

- `LogFormat=JSON` Lambda-র নিজের log line-গুলোকে JSON বানায় এবং আপনার ভাষার logging tool-কেও তা-ই করতে বলে।
- `ApplicationLogLevel=INFO` code না বদলেই debug message লুকিয়ে রাখে।
- `Mode=Active` AWS X-Ray-তে trace পাঠায়, এজন্যই role-এ আরেকটি policy লেগেছে।

একটি **trace** একটি request-কে সব service-এর ভেতর দিয়ে অনুসরণ করে। Code থেকে আপনি তাতে দুই ধরনের টীকা যোগ করতে পারেন:

| | Annotation | Metadata |
| --- | --- | --- |
| এটি দিয়ে খোঁজা যায়? | হ্যাঁ, যেমন `annotation.orderId = "M1"` | না |
| কীসের জন্য | Order number, customer-এর ধরন | বড় বিবরণ, যা শুধু পড়তে চান |

X-Ray প্রতিটি request রাখে না। Default-এ এটি প্রতি সেকেন্ডের প্রথম request আর বাকিগুলোর 5% রাখে। একে বলে **sampling**, আর এতে খরচ কম থাকে। তাই কোনো request-এর trace না পেলে অবাক হবেন না।

### ধাপ 11.3: Log-এ খুঁজুন

প্রতিটি ভাষা field-গুলো একটু ভিন্ন জায়গায় রাখে, তাই **Logs Insights** query-ও আলাদা।

::: python
এটি `query.txt` নামে সেভ করুন:

```sql
filter message = "order saved"
| stats count() as orders, sum(totalCents) as cents
```
:::

::: node
এটি `query.txt` নামে সেভ করুন:

```sql
filter message.message = "order saved"
| stats count() as orders, sum(message.totalCents) as cents
```

আপনি যে object log করেন, Node.js সেটি `message` নামের একটি field-এর ভেতরে রাখে।
:::

::: rust
এটি `query.txt` নামে সেভ করুন:

```sql
filter fields.message = "order saved"
| stats count() as orders, sum(fields.totalCents) as cents
```

Rust-এর `tracing` library আপনার মানগুলো `fields` নামের একটি field-এর ভেতরে রাখে।
:::

Log index হওয়ার জন্য এক মিনিট অপেক্ষা করুন, তারপর query-টি চালান:

```bash
sleep 60
QUERY_ID=$(aws logs start-query --log-group-name /aws/lambda/dva-lab-orders \
  --start-time $(($(date +%s) - 1800)) --end-time $(date +%s) \
  --query-string file://query.txt --query queryId --output text)
```

Query-কে কয়েক সেকেন্ড সময় দিন, তারপর result পড়ুন:

```bash
sleep 5
aws logs get-query-results --query-id "$QUERY_ID" --query results
```

3টি order এবং মোট 6000 cent দেখতে পাবেন। সাধারণ text log হলে এই সংখ্যাগুলো আপনাকেই বের করে নিতে হতো।

এবার আপনার Region-এ CloudWatch console খুলুন:

- **Metrics**-এ `DvaLab` namespace খুলে `OrderValueCents` দেখুন।
- **Traces**-এ সাম্প্রতিক একটি trace খুলে Init-এর সময় ও আপনার code-এর সময় তুলনা করুন। DynamoDB call-টিকে আলাদা ধাপ হিসেবে দেখতে হলে code-এ OpenTelemetry-র মতো একটি tracing library-ও লাগবে।

### ধাপ 11.4: একটি alarm দিন

এক মিনিটে একটি error হলেই বাজবে, এমন একটি alarm তৈরি করুন:

```bash
aws cloudwatch put-metric-alarm --alarm-name dva-lab-errors \
  --namespace AWS/Lambda --metric-name Errors \
  --dimensions Name=FunctionName,Value=dva-lab-orders \
  --statistic Sum --period 60 --evaluation-periods 1 \
  --threshold 1 --comparison-operator GreaterThanOrEqualToThreshold \
  --treat-missing-data notBreaching
```

একটি error ঘটান:

```bash
./invoke.sh dva-lab-orders '{"fail": true}'
```

2 মিনিট অপেক্ষা করুন, তারপর alarm-টি দেখুন:

```bash
sleep 120
aws cloudwatch describe-alarms --alarm-names dva-lab-errors \
  --query "MetricAlarms[0].StateValue" --output text
```

এটি `ALARM` দেখানোর কথা, আর কয়েক মিনিট পরে আবার `OK` হবে। `notBreaching` মানে যখন কোনো কার্যকলাপ নেই, সেই সময়কে স্বাভাবিক ধরা হবে। আসল alarm একটি SNS topic দিয়ে কাউকে জানাতও।

### ধাপ 11.5: দুটি থেকে একটি alarm

রাতে যিনি দায়িত্বে থাকেন, তিনি পাঁচটি নয়, একটি message চান। **Composite alarm** অন্য alarm-গুলোর ওপর নজর রাখে:

প্রথমে throttle-এর জন্য দ্বিতীয় একটি alarm তৈরি করুন:

```bash
aws cloudwatch put-metric-alarm --alarm-name dva-lab-throttles \
  --namespace AWS/Lambda --metric-name Throttles \
  --dimensions Name=FunctionName,Value=dva-lab-orders \
  --statistic Sum --period 60 --evaluation-periods 1 \
  --threshold 1 --comparison-operator GreaterThanOrEqualToThreshold \
  --treat-missing-data notBreaching
```

তারপর composite alarm তৈরি করুন, যা দুটির ওপরই নজর রাখে:

```bash
aws cloudwatch put-composite-alarm --alarm-name dva-lab-unhealthy \
  --alarm-rule 'ALARM("dva-lab-errors") OR ALARM("dva-lab-throttles")'
```

এর rule দেখে নিন:

```bash
aws cloudwatch describe-alarms --alarm-types CompositeAlarm \
  --alarm-names dva-lab-unhealthy --query "CompositeAlarms[0].AlarmRule"
```

শুধু `dva-lab-unhealthy` কাউকে জানাত। `AND` দিলে দুটিই না বাজা পর্যন্ত এটি চুপ থাকত। যে metric দিনের সময়ের সঙ্গে ওঠানামা করে, তার জন্য ভালো কোনো স্থির সীমা নেই। সেখানে alarm **anomaly detection** ব্যবহার করতে পারে, যা স্বাভাবিক সীমা শিখে নেয়।

- [ ] আপনার query তিনটি order পেয়েছে
- [ ] Alarm-টি বেজেছে

> **পরীক্ষার জন্য:** `Errors` metric failed run গোনে। `Throttles` গোনে ফিরিয়ে দেওয়া call, আর সেগুলো `Errors` বা `Invocations`-এর মধ্যে ধরা হয় না।

## লেভেল 12: AWS SAM দিয়ে আবার তৈরি করুন

**লক্ষ্য:** পুরো system একটি file-এ বর্ণনা করা এবং AWS-কে দিয়ে তৈরি ও নিরাপদে release করানো।

আপনি অনেক command টাইপ করেছেন। প্রতিটি environment-এর জন্য এগুলো আবার করতে কেউ চায় না। AWS SAM একটি ছোট template-কে CloudFormation-এ বদলে দেয়। আগে [AWS SAM CLI](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html) install করুন।

### ধাপ 12.1: Template লিখুন

Template-টি সব ভাষার জন্য একই, কারণ আপনি আগে থেকেই যে zip file বানাচ্ছেন এটি সেগুলোই ব্যবহার করে। এটি `template.yaml` নামে সেভ করুন:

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

- `Globals`-এ দুটি function-এর সাধারণ setting থাকে। `Runtime` একটি parameter, তাই একই template যেকোনো ভাষায় চলে।
- SAM প্রতিটি function-এর জন্য **আলাদা role** তৈরি করে, আর `DynamoDBWritePolicy` সেটিকে শুধু এই একটি table-এ সীমাবদ্ধ রাখে।
- `Events` event source mapping তৈরি করে, সঙ্গে queue পড়ার permission-ও দেয়।
- `AutoPublishAlias` প্রতিবার code বদলালে একটি version publish করে এবং `live` alias সরিয়ে নেয়।
- `DeploymentPreference` CodeDeploy-কে বলে নতুন version-এ 5 মিনিট 10% traffic পাঠাতে, তারপর বাকিটা। Alarm বাজলে সেটি rollback করে।

### ধাপ 12.2: যাচাই করে deploy করুন

Code package করুন:

```bash
./build.sh
```

Template-এ ভুল আছে কি না দেখুন:

```bash
sam validate --lint --region "$AWS_REGION"
```

Stack deploy করুন:

```bash
sam deploy --stack-name dva-lab-sam --region "$AWS_REGION" \
  --parameter-overrides "Runtime=$RUNTIME" \
  --resolve-s3 --capabilities CAPABILITY_IAM --no-confirm-changeset
```

নতুন function-টি call করুন:

```bash
sam remote invoke OrdersFunction --stack-name dva-lab-sam --region "$AWS_REGION" \
  --event '{"orderId": "S1", "items": [{"priceCents": 2000, "quantity": 2}]}'
```

- `--resolve-s3` আপনার code রাখার জন্য একটি bucket তৈরি করে।
- `--capabilities CAPABILITY_IAM` নিশ্চিত করে যে template-টি role তৈরি করবে, তা আপনি জানেন।
- বেশির ভাগ SAM project-এ `CodeUri` একটি source folder দেখায়, আর `sam build` library install করে code package করে। এই ল্যাবে আগে থেকেই build script আছে, তাই সেটি লাগছে না।

### ধাপ 12.3: একটি canary release দেখুন

Code-এ release-এর নাম বদলে `"three"` করুন:

```bash
perl -pi -e 's/"two"/"three"/' "$SOURCE"
```

Code package করুন:

```bash
./build.sh
```

Stack আবার deploy করুন:

```bash
sam deploy --stack-name dva-lab-sam --region "$AWS_REGION" \
  --parameter-overrides "Runtime=$RUNTIME" \
  --resolve-s3 --capabilities CAPABILITY_IAM --no-confirm-changeset
```

এতে 5 মিনিটের বেশি লাগে, কারণ CodeDeploy অপেক্ষা করে। চলার সময় console-এ CodeDeploy খুলে traffic সরতে দেখুন। এটি লেভেল 9-এরই কাজ, তবে এবার automatic, আর rollback হবে কি না তা alarm ঠিক করে।

- [ ] একটি command-এই পুরো system তৈরি হয়েছে
- [ ] CodeDeploy-কে traffic সরাতে দেখেছেন

> **পরীক্ষার জন্য:** `Canary` দুই ধাপে traffic সরায়, `Linear` সমান ভাগে ধাপে ধাপে সরায়, আর `AllAtOnce` একবারেই সব সরায়। `Transform: AWS::Serverless-2016-10-31` থাকলেই একটি template SAM template হয়।

## কোনো সমস্যা হলে

| যা দেখছেন | সম্ভাব্য কারণ | যা করবেন |
| --- | --- | --- |
| `cannot be assumed by Lambda` | নতুন role এখনো ছড়ায়নি, বা trust policy ভুল | 10 সেকেন্ড পরে আবার চেষ্টা করুন, তারপর `trust.json` দেখুন |
| `ResourceConflictException` | আগের update এখনো চলছে | `wait` command চালিয়ে আবার চেষ্টা করুন |
| `Unable to import module`, `Cannot find module` বা `the pricing layer is missing` | Zip-এ কোনো file নেই, বা layer-এর folder ভুল | `unzip -l` দিয়ে দেখুন |
| `Runtime.InvalidEntrypoint` বা `exec format error` | Program ভুল processor-এর জন্য build হয়েছে, বা `bootstrap` নেই | Rust-এ `--arm64` দিয়ে build করুন এবং function-ও `arm64` কি না দেখুন |
| `TABLE_NAME` উল্লেখ করা error | একটি environment variable নেই | আবার সেট করুন। মনে রাখুন, `--environment` সবগুলো বদলে দেয় |
| `AccessDeniedException` | Execution role-এ কোনো action বা resource নেই | Error message থেকে দুটিই policy-তে লিখুন |
| `Task timed out` | ধীর dependency, কম CPU, বা VPC-তে network route নেই | Timeout বাড়ানোর আগে ধীর অংশটি খুঁজুন |
| `TooManyRequestsException` | Concurrency শেষ, বা reserved concurrency 0 | Function-এর limit ও account-এর limit দেখুন |
| একই message দুবার process হচ্ছে | Visibility timeout খুব কম, বা এটি স্বাভাবিক পুনঃপ্রেরণ | Function timeout-এর ছয় গুণ দিন এবং code idempotent রাখুন |

## Clean up

`~/dva-lambda-lab` folder থেকে এগুলো চালান। শুধু ল্যাবে তৈরি জিনিসই delete হবে। কোনো লেভেল বাদ দিয়ে থাকলে তার "not found" message উপেক্ষা করুন।

### ধাপ 1: SAM system delete করুন

```bash
sam delete --stack-name dva-lab-sam --region "$AWS_REGION" --no-prompts
```

SAM-এর নিজের bucket `aws-sam-cli-managed-default` stack-এ থাকে এবং ভবিষ্যতের project-এর জন্য থেকে যায়।

### ধাপ 2: Queue-এর সংযোগ ও function delete করুন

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

Function delete করলে তার version, alias ও URL-ও delete হয়ে যায়। Layer একাধিকবার publish করে থাকলে প্রতিটি version delete করুন।

### ধাপ 3: Data, queue ও alarm delete করুন

```bash
aws dynamodb delete-table --table-name dva-lab-orders
for url in "$FAILURES_URL" "$JOBS_URL" "$JOBS_DLQ_URL"; do
  aws sqs delete-queue --queue-url "$url"
done
aws cloudwatch delete-alarms --alarm-names dva-lab-unhealthy
aws cloudwatch delete-alarms --alarm-names dva-lab-errors dva-lab-throttles
```

### ধাপ 4: Role delete করুন

Policy-গুলো সরানোর পরেই কেবল role delete করা যায়।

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

### ধাপ 5: কিছু বাকি আছে কি না দেখুন

```bash
aws lambda list-functions \
  --query "Functions[?starts_with(FunctionName, 'dva-lab')].FunctionName"
aws sqs list-queues --queue-name-prefix dva-lab
```

দুটিই খালি আসার কথা। Delete করা queue এক মিনিট পর্যন্ত list-এ দেখা যেতে পারে।

- [ ] ল্যাবের কোনো function বা queue বাকি নেই
- [ ] এক দিন পরে billing page দেখেছেন

## Flashcards

- প্রতিটি function-এর কোন তিনটি জিনিস লাগে? :: Code, একটি runtime (বা container image) এবং একটি execution role।
- Synchronous call `StatusCode` 200 ফেরত দিল। Code কি সফল হয়েছে? :: তা নিশ্চিত নয়। `FunctionError`-ও দেখুন।
- Cold start-এর পরে শুধু প্রথম `REPORT` লাইনে কী থাকে? :: `Init Duration`।
- কোন setting function-কে বেশি CPU দেয়? :: Memory।
- Layer-এর zip file-এ code কোথায় থাকে? :: Python-এর জন্য `python` নামের folder-এ। Node.js-এর জন্য `nodejs`-এ।
- Rust function কোন runtime ব্যবহার করে? :: OS-only runtime `provided.al2023`, যা `bootstrap` নামের program চালায়।
- Asynchronous function error হলে Lambda default হিসেবে কতবার retry করে? :: দুবার, 1 মিনিট ও তারপর 2 মিনিট পরে।
- Lambda `batchItemFailures` ব্যবহার করার আগে কী চালু করতে হয়? :: Event source mapping-এ `ReportBatchItemFailures`।
- Function delete না করে কীভাবে দ্রুত থামাবেন? :: Reserved concurrency 0 করে।
- Embedded metric format কীভাবে metric তৈরি করে? :: Function বিশেষ গঠনের JSON log করে, আর CloudWatch সেখান থেকে metric বের করে।
- কোন দুটি SAM setting canary release দেয়? :: `AutoPublishAlias` ও `DeploymentPreference`।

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

একটি script একটি Lambda function-কে synchronous ভাবে call করে এবং শুধু দেখে `StatusCode` 200 কি না। প্রতিটি call 200 ফেরত দিলেও কিছু order পাওয়া যাচ্ছে না।

Developer-এর কী করা উচিত?

- A. `--invocation-type Event` দিয়ে function-টি call করা
- B. Response-এ `FunctionError` আছে কি না দেখা
- C. Function-এর reserved concurrency বাড়ানো
- D. একটি version publish করে alias দিয়ে call করা

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Synchronous call-এ 200 মানে Lambda function-টি চালিয়েছে। Code কোনো error দিলে `FunctionError` সেট হয় এবং payload-এ তার বর্ণনা থাকে। Asynchronous call করলে ফলাফল পুরোপুরি আড়ালে চলে যেত। Concurrency throttling-এর ওপর প্রভাব ফেলে, আর throttling হলে 429 আসে। Version ও alias error জানানোর ধরন বদলায় না।

</details>

## Question 2

**Domain:** Development with AWS Services
**Topic:** Amazon SQS

একটি function SQS queue থেকে 10টি message-এর batch পড়ে। Failed message-এর জন্য code `batchItemFailures` ফেরত দেয়, কিন্তু সেই message-গুলো হারিয়ে যায় এবং কখনো dead-letter queue-এ পৌঁছায় না।

সবচেয়ে সম্ভাব্য (MOST likely) কারণ কী?

- A. Event source mapping-এ `ReportBatchItemFailures` সেট করা নেই
- B. Dead-letter queue function-এ configure করতে হবে
- C. Visibility timeout function timeout-এর ছয় গুণ
- D. Batch process করতে function-এর provisioned concurrency লাগবে

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** ওই setting ছাড়া Lambda ফেরত দেওয়া list উপেক্ষা করে। Function কোনো error ছাড়াই শেষ হয়েছে, তাই পুরো batch delete হয়ে যায়। SQS-এর ক্ষেত্রে dead-letter queue থাকে source queue-এ। Function timeout-এর ছয় গুণ visibility timeout-ই সুপারিশ করা মান। Provisioned concurrency শুধু cold start কমায়।

</details>

## Question 3

**Domain:** Security
**Topic:** Function URLs

একটি function URL `AWS_IAM` auth type ব্যবহার করে। একই account-এর একটি application ঠিকভাবে request sign করে, তবু 403 response পায়।

Developer-এর কী করা উচিত?

- A. Auth type `NONE` করে code-এ request যাচাই করা
- B. Function-এর execution role-এ permission যোগ করা
- C. Caller-কে `lambda:InvokeFunctionUrl` ও `lambda:InvokeFunction` ব্যবহারের permission দেওয়া
- D. একটি API key তৈরি করে request header-এ পাঠানো

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** সঠিক signature প্রমাণ করে caller কে, কিন্তু caller-এর permission-ও লাগে। একই account-এ তার IAM policy দুটি action-এরই permission দিতে পারে। Execution role ঠিক করে function কী করতে পারবে, কে তাকে call করতে পারবে তা নয়। `NONE` করলে সুরক্ষা চলে যায়। Function URL-এ API key সমর্থিত নয়।

</details>

## Question 4

**Domain:** Testing and Deployment
**Topic:** AWS SAM

একটি team চায়, প্রতিটি deployment নতুন function code-এ 10% traffic পাঠাবে, 5 মিনিট অপেক্ষা করবে এবং error বাড়লে নিজে থেকেই rollback করবে। Application-টি AWS SAM ব্যবহার করে।

কোন setting-গুলো লাগবে? (Select TWO.)

- A. `ReservedConcurrentExecutions` 10 করা
- B. একটি alias নামসহ `AutoPublishAlias`
- C. প্রতিটি version-এর জন্য আলাদা function URL
- D. Canary type ও একটি alarm-সহ `DeploymentPreference`
- E. নতুন code-সহ দ্বিতীয় একটি stack

<details>
<summary>Answer</summary>

**Answer:** B, D

**Explanation:** `AutoPublishAlias` একটি version publish করে এবং alias পরিচালনা করে। `DeploymentPreference` CodeDeploy-কে বলে traffic কীভাবে সরাতে হবে এবং কোন alarm rollback ঘটাবে। Reserved concurrency execution-এর সংখ্যা সীমিত করে, traffic ভাগ করে না। আলাদা URL বা stack দিলে কোন version call করবে তা client-দেরই ঠিক করতে হতো।

</details>

## Question 5

**Domain:** Troubleshooting and Optimization
**Topic:** Performance

একটি function image resize করে এবং 256 MB memory-তে 9 সেকেন্ড নেয়। এটি মাত্র 120 MB ব্যবহার করে এবং resize করার সময় কোনো network call করে না। User-রা আরও দ্রুত ফলাফল চান।

Developer-এর প্রথমে (FIRST) কী চেষ্টা করা উচিত?

- A. ব্যবহারের সঙ্গে মিলিয়ে memory কমিয়ে 128 MB করা
- B. Function-এর timeout বাড়িয়ে 30 সেকেন্ড করা
- C. Image library-টি একটি layer-এ সরানো
- D. Memory বাড়িয়ে আবার duration মাপা

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** কাজটির গতি CPU-তে আটকে আছে, আর বেশি memory দিলে Lambda বেশি CPU দেয়। Function কম সময় চলে বলে খরচ প্রায় একই থাকতে পারে। Memory কমালে আরও ধীর হতো। Timeout বাড়ালে শুধু ধীর run শেষ হওয়ার সুযোগ পায়। Layer package করার ধরন বদলায়, গতি নয়।

</details>
