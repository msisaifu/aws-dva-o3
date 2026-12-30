# AWS console-এ AWS Lambda ল্যাব

**Domains:** Development with AWS Services, Security, Testing and Deployment, Troubleshooting and Optimization

এটি Lambda ল্যাবের console সংস্করণ। Command না লিখে click করে একই ছোট order function বানাবেন। প্রতিটি গুরুত্বপূর্ণ পর্দার আসল screenshot দেওয়া আছে। সব code **Python, Node.js ও Rust**-এ আছে।

```flow
**লেভেল 1 থেকে 2:** function তৈরি | test | log পড়া
**লেভেল 3:** timeout ঠিক করা, আর memory দিয়ে বেশি CPU নেওয়া
**লেভেল 4:** একটি সীমিত permission দিয়ে DynamoDB-তে order সেভ করা
**লেভেল 5 থেকে 6:** নিরাপদ release, rollback, monitoring ও থামানো
```

কোন অংশ কীভাবে জুড়ে থাকে, তা দেখার সবচেয়ে দ্রুত উপায় হলো console। [CLI সংস্করণটি](lambda.bn.html) আরও এগিয়ে যায়: layer, queue, web address ও AWS SAM। দুটিই করলে ভালো অনুশীলন হয়, তবে একটি পরিষ্কার করে অন্যটি শুরু করুন, কারণ দুটিতে একই নাম ব্যবহার করা হয়েছে।

## Objectives

- [ ] একটি সীমিত execution role তৈরি করা, আর function তৈরির সময় সেটি বেছে নেওয়া
- [ ] Browser-এ code লেখা, deploy ও test করা
- [ ] পর্দায় cold start, timeout ও permission-এর অভাব চিনতে পারা
- [ ] একটি table-এ শুধু একটি action-এর অনুমতি দেওয়া
- [ ] দুটি version-এর মধ্যে traffic ভাগ করা এবং rollback করা
- [ ] Function-এর metric পড়া, আর জরুরি অবস্থায় function থামানো

## লেভেল 0: প্রস্তুতি

### যা যা লাগবে

- শেখার জন্য আলাদা একটি AWS account। যে account-এ আসল system চলে, সেটি কখনো নয়।
- এমন একটি IAM identity, যা Lambda, IAM, DynamoDB ও CloudWatch Logs পরিচালনা করতে পারে। Root user ব্যবহার করবেন না।
- একটি web browser। Rust-এর জন্য একটি terminal-ও লাগবে।

> ওপরের বোতাম থেকে **আপনার ভাষা বেছে নিন**: Python, Node.js বা Rust। Screenshot-এ Python দেখানো হয়েছে, তবে তিনটির জন্যই পর্দা প্রায় একই।

::: python
কিছু install করতে হবে না। Console-এর code editor-এই Python লিখবেন।
:::

::: node
কিছু install করতে হবে না। Console-এর code editor-এই JavaScript লিখবেন।
:::

::: rust
Console-এ Rust লেখা বা compile করা যায় না। নিজের computer-এ zip file বানিয়ে upload করবেন। [Rust](https://www.rust-lang.org/tools/install) এবং [Cargo Lambda](https://www.cargo-lambda.info/guide/installation.html) install করুন, তারপর `cargo lambda --version` চালিয়ে দুটিই যাচাই করুন।
:::

> **খরচ:** এই ল্যাবে ব্যবহার খুব কম। আপনার account-এ Lambda, DynamoDB ও CloudWatch-এর free usage থাকলে সাধারণত তার মধ্যেই হয়ে যায়। শেষে অবশ্যই পরিষ্কার করুন।

### ধাপ 0.1: Region বেছে নিন

1. AWS console-এ sign in করুন।
2. ওপরে ডান দিকের Region menu খুলে **Asia Pacific (Singapore)**, `ap-southeast-1` বেছে নিন। একটিতেই থাকলে যেকোনো Region চলবে।

> **Lambda ও DynamoDB একটি Region-এর ভেতরে থাকে, কিন্তু IAM global।** তৈরি করা কোনো জিনিস খুঁজে না পেলে আগে Region menu দেখুন। IAM-এর পাতায় সেখানে **Global** লেখা থাকে।

Screenshot-গুলো ডিসেম্বর 2026-এ নেওয়া। AWS প্রায়ই console বদলায়, তাই কোনো বোতাম অন্য জায়গায় থাকতে পারে। ছবিতে account number-এর জায়গায় উদাহরণের number `111122223333` দেওয়া হয়েছে।

- [ ] Region menu-তে Singapore দেখাচ্ছে

## লেভেল 1: আপনার প্রথম function

**লক্ষ্য:** AWS-এ নিজের code চালানো, এমন একটি role দিয়ে যা খুব কম কাজই করতে পারে।

একটি function-এর লাগে **code**, সেটি চালানোর **runtime**, আর function কী করতে পারবে তা বলে দেওয়া একটি **execution role**। আগে role তৈরি করুন।

### ধাপ 1.1: Execution role তৈরি করুন

1. ওপরের search box-এ `IAM` লিখে **IAM** খুলুন।
2. **Roles**, তারপর **Create role** বেছে নিন।
3. **AWS service** রেখে দিন। **Service or use case**-এ **Lambda** বেছে নিন। তারপর **Next**।

![ধাপ 1 বলে দেয় role-টি কে ব্যবহার করতে পারবে। Lambda বেছে নিলে trust policy নিজে থেকেই লেখা হয়ে যায়।](images/lambda/role-trust.webp)

4. `AWSLambdaBasicExecutionRole` খুঁজে টিক দিন, তারপর **Next**। এটি function-কে শুধু CloudWatch-এ log লিখতে দেয়, আর কিছু নয়।

![ধাপ 2 বলে দেয় role-টি কী করতে পারবে। আপাতত একটি ছোট AWS managed policy-ই যথেষ্ট।](images/lambda/role-policy.webp)

5. Role-এর নাম দিন `dva-lab-role`, তারপর **Create role** বেছে নিন।

![ধাপ 3-এ role-এর নাম দেওয়া হয়। নিচের trust policy Lambda service-কে role-টি assume করতে দেয়।](images/lambda/role-name.webp)

> **পরীক্ষার সঙ্গে সম্পর্ক:** trust policy ঠিক করে **কে role-টি assume করতে পারবে**। Permissions policy ঠিক করে **role-টি কী করতে পারবে**।

### ধাপ 1.2: Function তৈরি করুন

1. `Lambda` খুঁজে খুলুন, আর Region এখনো Singapore কি না দেখুন।
2. **Functions**, তারপর event function তৈরি করার বোতামটি বেছে নিন। **Author from scratch** রেখে দিন।
3. Function-এর নাম দিন `dva-lab-orders`, আর নিচের runtime বেছে নিন।

::: python
**Python 3.13** বেছে নিন। তালিকায় এটি **Other supported**-এর নিচে আছে।
:::

::: node
**Node.js 24.x** বেছে নিন। তালিকায় এটি **Other supported**-এর নিচে আছে।
:::

::: rust
**Amazon Linux 2023** বেছে নিন। তালিকায় এটিকে Go, Rust ও C++-এর জন্য OS-only runtime বলা হয়েছে। CLI-তে এর নাম `provided.al2023`।
:::

![নাম ও runtime। Runtime তালিকার ওপরে লেখা আছে code editor কোন কোন ভাষা support করে।](images/lambda/create-name.webp)

4. **Additional settings** খুলে **ARM64 architecture** চালু করুন। এতে function AWS Graviton processor-এ চলে, যার প্রতি millisecond-এর খরচ কম।

![Additional settings-এ ARM64 চালু। পাশেই Custom execution role, যা এখানে এখনো বন্ধ।](images/lambda/create-arm64.webp)

5. **Custom execution role** চালু করুন। **এই ধাপ বাদ দেবেন না।** নিচে একটি panel খুলবে।

![Default পছন্দ Automatic permissions। এটি রাখবেন না।](images/lambda/role-automatic.webp)

নীল message-টি পড়ুন। আপনার account-এ IAM **role manager** চালু থাকলে console এমন একটি role তৈরি করে, যা বেশির ভাগ AWS service ব্যবহার করতে পারে। বেশির ভাগ account-এ এটি বন্ধ থাকে, তবে কিছু নতুন account-এ default হিসেবে চালু। এই ল্যাব পরীক্ষার সময় নতুন role-টির নাম ছিল `PowerUserRole`, আর তাতে `PowerUserAccess` policy ছিল। Code-এ কোনো নিরাপত্তার ফাঁক থাকলে আক্রমণকারী account-এ প্রায় সবকিছুই করতে পারত। যে function শুধু log লেখে, তার এসবের দরকার নেই।

6. **Use existing role** বেছে নিয়ে `dva-lab-role` select করুন, তারপর **Save**।

![ধাপ 1.1-এ তৈরি করা সীমিত role।](images/lambda/role-existing.webp)

7. নিচের বোতাম দিয়ে function তৈরি করুন।

![নতুন function। Diagram-এর নিচের tab-গুলো হলো Code, Test, Monitor, Configuration, Aliases ও Versions।](images/lambda/created.webp)

যেকোনো সময় role দেখতে **Configuration**, তারপর **Permissions** খুলুন। সেখানে `dva-lab-role` থাকার কথা।

### ধাপ 1.3: Code যোগ করে deploy করুন

::: python
**Code** tab খুলুন। `lambda_function.py`-এর সবকিছু এটি দিয়ে বদলে দিন:

```python
def lambda_handler(event, context):
    name = event.get("name", "world")
    return {"message": f"Hello, {name}!"}
```

**Deploy** বেছে নিন। Function-এর handler হলো `lambda_function.lambda_handler`: আগে file, তারপর তার ভেতরের function।
:::

::: node
**Code** tab খুলুন। `index.mjs`-এর সবকিছু এটি দিয়ে বদলে দিন:

```javascript
export const handler = async (event) => {
  const name = event.name ?? "world";
  return { message: `Hello, ${name}!` };
};
```

**Deploy** বেছে নিন। Function-এর handler হলো `index.handler`: আগে file, তারপর সেটি যে function export করে।
:::

::: rust
Terminal-এ একটি project folder তৈরি করুন:

```bash
mkdir -p ~/dva-lambda-console/src/bin
cd ~/dva-lambda-console
```

এটি `Cargo.toml` নামে সেভ করুন:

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

ARM64 Linux-এর জন্য build করুন:

```bash
cargo lambda build --release --arm64 --output-format zip
```

Console-এ **Code** tab খুলে **Update**, তারপর **Update from a .zip file** বেছে নিন। `target/lambda/dva-lab-orders/bootstrap.zip` upload করে সেভ করুন। **এখন থেকে "deploy" মানে build করে আবার upload করা।** প্রথম build-এ কয়েক মিনিট লাগে।
:::

![বদলানো code, যা এখনো চালু হয়নি। Deploy শিরোনামের পাশে Undeployed লেখা আছে।](images/lambda/undeployed.webp)

**সেভ করা মানেই deploy করা নয়।** Deploy না করা পর্যন্ত test পুরোনো code-ই চালায়। কাজ শেষ হলে `Undeployed` বদলে `Current` হয়।

### ধাপ 1.4: Test করুন

1. **Test** tab খুলুন। **Create new event** ও **Synchronous** রেখে দিন।
2. **Event JSON**-এর লেখা এটি দিয়ে বদলে দিন:

```json
{"name": "Ayesha"}
```

![Event হলো সেই input, যা আপনার function পায়।](images/lambda/test-event.webp)

3. **Test** বেছে নিন, তারপর **Details** খুলুন।

![Response এবং এই run-এর সারাংশ।](images/lambda/test-result.webp)

আপনি `"message": "Hello, Ayesha!"` দেখবেন। **Function version** হলো `$LATEST`, অর্থাৎ যে কপিটি আপনি বদলান।

- [ ] Response-এ নিজের নাম দেখছেন
- [ ] Configuration, Permissions-এ `dva-lab-role` দেখাচ্ছে

## লেভেল 2: Log ও cold start

**লক্ষ্য:** function-এর ভেতরে কী হয়, আর Lambda কখন একই environment আবার ব্যবহার করে, তা দেখা।

### ধাপ 2.1: কিছু log যোগ করুন

আপনার code এই version দিয়ে বদলে deploy করুন। এর কিছু অংশ লেভেল 3-এ কাজে লাগবে।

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
`src/bin/dva-lab-orders.rs`-এর সবকিছু বদলে দিন:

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

যে হিসাবের ফল কখনো ব্যবহার হয় না, compiler তা বাদ দিয়ে দেয়। `black_box` সেটি আটকায়।
:::

### ধাপ 2.2: Cold start ও warm start তুলনা করুন

1. **Test** tab-এ **Test** বেছে নিন, **Details** খুলুন, আর **Log output** পর্যন্ত নামুন।

![প্রথম call। INIT চলেছে, আর REPORT লাইনে 85.36 ms-এর Init Duration আছে।](images/lambda/cold-start.webp)

2. মিনিটখানেকের মধ্যে আবার **Test** বেছে নিন।

![দ্বিতীয় call। INIT লাইন নেই, Init Duration-ও নেই, আর গণনা বেড়ে 2 হয়েছে।](images/lambda/warm-start.webp)

প্রথম call ছিল **cold start**: Lambda একটি environment তৈরি করেছে, code load করেছে, আর handler-এর বাইরের সবকিছু চালিয়েছে। দ্বিতীয় call সেই environment-ই আবার ব্যবহার করেছে, তাই `calls` variable-টি তখনো ছিল।

- SDK client-এর মতো ধীর প্রস্তুতি handler-এর **বাইরে** রাখুন, যাতে warm call-এ তা আর না লাগে।
- এমন variable-এ কখনো কোনো user-এর data রাখবেন না। পরের call অন্য কারও হতে পারে, বা অন্য environment-এ চলতে পারে।
- প্রথম call-এ `Billed Duration` ছিল 88 ms, দ্বিতীয়টিতে 2 ms। প্রস্তুতির সময়েরও বিল হয়েছে।

### ধাপ 2.3: Log খুঁজে বের করুন, আর জমতে দেবেন না

Console শুধু শেষ 4 KB দেখায়। সবকিছু থাকে CloudWatch Logs-এ।

1. **Monitor** tab-এ **View CloudWatch logs** বেছে নিন। Log group হলো `/aws/lambda/dva-lab-orders`, আর তার **Retention** হলো **Never expire**।
2. **Actions**, তারপর **Edit retention setting** বেছে নিন।
3. **1 week (7 days)**, তারপর **Save** বেছে নিন।

![বদলানোর পরে log group। Retention এখন 1 week।](images/lambda/retention.webp)

যে log কখনো মোছে না, তা বিল বাড়াতেই থাকে।

- [ ] কোন লাইন cold start প্রমাণ করে, তা দেখাতে পারেন
- [ ] Log group এক সপ্তাহের log রাখে

> **পরীক্ষার সঙ্গে সম্পর্ক:** একেবারেই log না থাকলে সাধারণত execution role-এর log লেখার permission নেই। `AWSLambdaBasicExecutionRole` আছে কি না দেখুন।

## লেভেল 3: Memory, timeout ও environment variable

**লক্ষ্য:** একটি timeout ঠিক করা, আর memory আসলে কী দেয় তা দেখা।

### ধাপ 3.1: Timeout ঘটান

**Test** tab-এ এই event ব্যবহার করুন। এতে function পাঁচ সেকেন্ড অপেক্ষা করে, যেমন কোনো ধীর service-এর জন্য করতে হয়।

```json
{"sleep": 5}
```

![Default timeout 3 সেকেন্ড, তাই Lambda function-টি থামিয়ে দিয়েছে।](images/lambda/timeout.webp)

### ধাপ 3.2: CPU-র কাজ মাপুন

এই event ব্যবহার করুন, আর `workMs` লিখে রাখুন:

```json
{"work": 200000}
```

![128 MB memory-তে এই Python function-এর 1,958 ms লেগেছে।](images/lambda/work-128.webp)

### ধাপ 3.3: Setting বদলান

1. **Configuration**, তারপর **General configuration** খুলে **Edit** বেছে নিন।
2. **Memory** দিন `1024` MB আর **Timeout** `0` min `10` sec। Role যে `dva-lab-role`, তা দেখে **Save** বেছে নিন।

![Memory, timeout ও role একই পাতায়। CPU-র কোনো setting নেই।](images/lambda/settings.webp)

3. **Configuration**-এর নিচে **Environment variables** খুলুন, **Edit**, তারপর **Add environment variable** বেছে নিন।
4. Key দিন `GREETING` আর value `Welcome`, তারপর **Save**।

![Environment variable code না বদলেই code-এর আচরণ বদলে দেয়।](images/lambda/env.webp)

### ধাপ 3.4: আবার test করুন

`{"work": 200000}` আরেকবার চালান।

![1,024 MB-তে একই কাজে 231 ms লেগেছে। Greeting-ও বদলেছে।](images/lambda/work-1024.webp)

প্রায় আট গুণ দ্রুত হয়েছে, যদিও code-টির memory প্রায় লাগেই না। **Memory বাড়লে CPU-ও বাড়ে**, আর 1,769 MB-তে পুরো একটি vCPU পাওয়া যায়। আপনার সংখ্যা আলাদা হবে, আর দুই মাপেই Rust অনেক দ্রুত।

এবার `{"sleep": 5}` আবার চালান। এটি সফল হবে, কারণ timeout এখন 10 সেকেন্ড।

- [ ] শুধু configuration বদলে timeout ঠিক করেছেন
- [ ] বেশি memory-তে function কেন দ্রুত হলো, তা ব্যাখ্যা করতে পারেন

> **পরীক্ষার সঙ্গে সম্পর্ক:** default timeout 3 সেকেন্ড আর সর্বোচ্চ 30 মিনিট। পুরোনো কোর্সে 15 মিনিট বলা হয়। "CPU-bound" দেখলে memory বাড়ানোর কথা ভাবুন। যে function শুধু অপেক্ষা করে, সেটি এতে তেমন দ্রুত হয় না।

## লেভেল 4: Least privilege দিয়ে data সেভ করা

**লক্ষ্য:** একটি permission-এর অভাব দেখা, আর ঠিক সেটিই যোগ করা।

### ধাপ 4.1: Table তৈরি করুন

1. `DynamoDB` খুঁজে খুলুন, আর Region দেখে নিন।
2. **Tables**, তারপর **Create table** বেছে নিন।
3. Table-এর নাম দিন `dva-lab-orders`, আর partition key-তে লিখুন `orderId`। Type **String** রেখে দিন, কারণ এটি আপনার data-র সঙ্গে মিলতে হবে।
4. **Default settings** রেখে দিন। এতে on-demand capacity থাকে, অর্থাৎ প্রতি request-এর জন্য খরচ। **Create table** বেছে নিন, আর status **Active** হওয়া পর্যন্ত অপেক্ষা করুন।

![Table-এর শুধু একটি নাম ও একটি primary key লাগে। Key-র নামে ছোট ও বড় হাতের অক্ষর আলাদা।](images/lambda/table.webp)

### ধাপ 4.2: Order সেভ করুন

আপনার code এই version দিয়ে বদলে deploy করুন।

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
`src/bin/dva-lab-orders.rs`-এর সবকিছু বদলে দিন:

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

`DisplayErrorContext` পুরো কারণটি দেখায়। এটি ছাড়া SDK error শুধু `service error` দেখায়।
:::

![Editor-এ order-এর code। Test করার আগে Deploy বেছে নিন।](images/lambda/order-code.webp)

- Database client handler-এর **বাইরে** তৈরি হয়, তাই warm call সেটি আবার ব্যবহার করে।
- ID নতুন হলেই শর্তটি order সেভ করতে দেয়। একই order দুবার পাঠালে ক্ষতি হয় না। একে **idempotent** বলে।

ধাপ 3.3-এর মতো আরেকটি environment variable যোগ করুন: key `TABLE_NAME`, value `dva-lab-orders`।

### ধাপ 4.3: Permission ছাড়া চালান

এই event দিয়ে test করুন:

```json
{"orderId": "A1", "items": [{"priceCents": 1250, "quantity": 2}]}
```

![AccessDeniedException role, action ও resource-এর নাম বলে দেয়।](images/lambda/access-denied.webp)

Message-টি মন দিয়ে পড়ুন। এতে আছে **role** (`dva-lab-role`), **action** (`dynamodb:PutItem`) ও **resource** (table-এর ARN)। আপনার policy-তে শেষ দুটি লাগবে। Message-এ আরও বলা আছে, কোনো **identity-based policy** এর অনুমতি দেয় না। তাই ঠিক করার জায়গা হলো role।

### ধাপ 4.4: ঠিক ততটুকুই অনুমতি দিন

1. **Configuration**, তারপর **Permissions** খুলে role-এর নাম বেছে নিন। এটি IAM-এ খুলবে।
2. **Add permissions**, তারপর **Create inline policy** বেছে নিন।

![Inline policy শুধু এই একটি role-এর, আর role মুছলে এটিও মুছে যায়।](images/lambda/add-permissions.webp)

3. **JSON** বেছে নিয়ে লেখাটি এই policy দিয়ে বদলে দিন। `111122223333`-এর জায়গায় **নিজের account number** দিন। Error message-এ পুরো ARN আছে, সেখান থেকে copy করতে পারেন।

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

![একটি table-এ একটি action। Function এখনো কিছু পড়তে, মুছতে বা scan করতে পারে না।](images/lambda/policy-json.webp)

4. **Next** বেছে নিন, policy-র নাম দিন `save-orders`, তারপর **Create policy**।

![Review পাতায় সারকথা: DynamoDB, Limited: Write, একটি table-এ।](images/lambda/policy-name.webp)

### ধাপ 4.5: দুবার test করুন

Function-এ ফিরে গিয়ে একই event test করুন।

![প্রথম call order-টি সেভ করেছে।](images/lambda/order-saved.webp)

তারপর কিছু না বদলে আবার test করুন।

![দ্বিতীয় call একই ID পেয়েছে, তাই কিছুই বদলায়নি।](images/lambda/order-duplicate.webp)

এখনো `AccessDeniedException` দেখলে কয়েক সেকেন্ড পরে আবার চেষ্টা করুন। নতুন permission ছড়াতে একটু সময় লাগে।

Data দেখতে DynamoDB-তে table-টি খুলে **Explore table items** বেছে নিন।

![সেভ করা order। ছবিটি লেভেল 5-এর পরে নেওয়া, তাই এতে A2 order-ও আছে। আপাতত আপনি শুধু A1 দেখবেন।](images/lambda/items.webp)

- [ ] Error message-এ action ও resource দেখাতে পারেন
- [ ] একই order আবার পাঠালেও নতুন item যোগ হয়নি

> **পরীক্ষার সঙ্গে সম্পর্ক:** function তার **execution role** ব্যবহার করে, আপনার নিজের permission নয়। তাই আপনি নিজে DynamoDB ব্যবহার করতে পারলেও এটি ব্যর্থ হয়েছিল।

## লেভেল 5: নিরাপদে release করা

**লক্ষ্য:** কিছু traffic নতুন version-এ পাঠানো, তারপর কয়েক সেকেন্ডে ফিরে আসা।

**Version** হলো code ও তার setting-এর একটি স্থির কপি। **Alias** হলো একটি নাম, যা কোনো version-কে দেখায়। Caller alias ব্যবহার করে, তাই পেছনে কী আছে তা আপনি বদলাতে পারেন।

### ধাপ 5.1: Version 1 publish করুন

1. **Versions** tab খুলে **Publish new version** বেছে নিন।
2. Description-এ `Release one` লিখে **Publish** বেছে নিন।

![Publish করলে code ও configuration-এর কপি হয়। সেই version-এর code পরে আর বদলানো যায় না।](images/lambda/publish-version.webp)

Console এখন **Version: 1** দেখাচ্ছে। যে function বদলানো যায় সেটিতে ফিরতে ওপরের path থেকে `dva-lab-orders` বেছে নিন।

### ধাপ 5.2: Version 2 publish করুন

1. **Code** tab-এ `RELEASE`-এর মান `one` থেকে `two` করে deploy করুন।
2. `Release two` description দিয়ে আরেকটি version publish করুন।

Version 1-এ এখনো পুরোনো code আছে।

### ধাপ 5.3: Alias তৈরি করুন

1. Function-এ ফিরে **Aliases** tab খুলে **Create alias** বেছে নিন।
2. নাম দিন `prod`, version **1** বেছে নিন, তারপর **Save**।

![prod alias version 1-কে দেখাচ্ছে।](images/lambda/alias.webp)

### ধাপ 5.4: অর্ধেক traffic version 2-তে পাঠান

1. Alias-এর পাতায় **General configuration**-এ **Edit** বেছে নিন।
2. **Weighted alias** খুলুন। Additional version হিসেবে **2** নিন, weight দিন `50`, তারপর **Save**।

![বাকি 50% version 1-এ থাকে। আসল canary release 5% বা 10% দিয়ে শুরু হয়।](images/lambda/alias-weights.webp)

3. Alias-এ থেকেই তার **Test** tab খুলুন, আর এই event কয়েকবার চালান:

```json
{"orderId": "A2", "items": [{"priceCents": 1250, "quantity": 2}]}
```

![ওপরের path-এ Alias: prod লেখা, আর উত্তর দিয়েছে Function version 2।](images/lambda/alias-two.webp)

`release` কখনো `one`, কখনো `two` হবে। Lambda প্রতিটি call-এর জন্য দৈবভাবে বেছে নেয়, তাই অল্প কয়েকটি call সমান ভাগ হবে না। এই ল্যাব পরীক্ষার সময় প্রথম পাঁচটি call-এ একবার `two` আর চারবার `one` এসেছিল।

### ধাপ 5.5: Rollback করুন

Alias আবার edit করুন, additional version **None** করে সেভ করুন। এখন সব call version 1 পাবে। কোনো code deploy করতে হয়নি, caller-দেরও কিছু বদলাতে হয়নি।

- [ ] একই alias দিয়ে দুটি release-ই উত্তর দিয়েছে
- [ ] Rollback-এর পরে শুধু `one` উত্তর দেয়

> **পরীক্ষার সঙ্গে সম্পর্ক:** একটি alias **সর্বোচ্চ দুটি version** দেখাতে পারে, আর দুটিই publish করা হতে হবে। Weighted alias-এ `$LATEST` ব্যবহার করা যায় না।

## লেভেল 6: Monitor করুন ও থামান

**লক্ষ্য:** আপনার ঘটানো ব্যর্থতাগুলো দেখা, আর জরুরি brake ব্যবহার করা।

### ধাপ 6.1: Metric পড়ুন

Function-এর **Monitor** tab খুলে **1h** বেছে নিন। নতুন data আসতে কয়েক মিনিট লাগতে পারে।

![আপনার পুরো session। Duration-এ 3,000 ms-এর চূড়াটি হলো timeout, আর error graph-এর বিন্দুগুলো হলো timeout ও permission-এর অভাব।](images/lambda/monitor.webp)

| Metric | যা জানায় |
| --- | --- |
| Invocations | Code কতবার চলেছে, ব্যর্থ run-সহ |
| Duration | Handler-এর কত সময় লেগেছে, cold start বাদে। সর্বোচ্চ মানটি timeout-এর সঙ্গে মিলিয়ে দেখুন। |
| Errors | যেসব run error বা timeout-এ শেষ হয়েছে |
| Throttles | খালি concurrency না থাকায় Lambda যেসব request ফিরিয়ে দিয়েছে |

Time zone না বদলালে graph-এ UTC সময় থাকে।

### ধাপ 6.2: জরুরি brake টানুন

ধরুন, কোনো ভুলে function নিজেকেই বারবার call করছে।

1. ওপরে ডান দিকে **Throttle** বেছে নিন, message পড়ুন, তারপর **Confirm**।

![Throttle function-এর reserved concurrency শূন্য করে দেয়।](images/lambda/throttle.webp)

2. **Test** tab-এ **Test** বেছে নিন।

![Rate Exceeded। Lambda call-টি ফিরিয়ে দিয়েছে, তাই আপনার code চলেইনি।](images/lambda/throttled.webp)

কোনো program এই function call করলে status code 429-সহ `TooManyRequestsException` পেত। **Request quota increase** বোতামে এখানে কাজ হবে না, কারণ limit-টি আপনি নিজেই দিয়েছেন।

### ধাপ 6.3: Brake ছাড়ুন

1. নীল message-এ **Edit concurrency** বেছে নিন।
2. **Use unreserved account concurrency** বেছে নিয়ে সেভ করুন।

![এখানে Reserve concurrency 0। ওপরের সংখ্যাটি Region-এর সব function ভাগ করে নেয়, আপনার ক্ষেত্রে তা আলাদা হতে পারে।](images/lambda/concurrency.webp)

Function আবার কাজ করছে কি না, আরেকবার test করে দেখুন।

- [ ] Duration graph-এ timeout খুঁজে পেয়েছেন
- [ ] Function না মুছে থামিয়েছেন, তারপর আবার চালু করেছেন

> **পরীক্ষার সঙ্গে সম্পর্ক:** reserved concurrency একটি function-এর জন্য capacity নিশ্চিত করে **এবং** তাকে সীমিতও করে। এটি cold start আটকায় না। সে কাজের জন্য provisioned concurrency।

### এরপর কী করবেন

| যা শিখতে চান | [CLI ল্যাবে](lambda.bn.html) যা করবেন |
| --- | --- |
| Function-গুলোর মধ্যে code ভাগাভাগি | লেভেল 5: layer |
| Asynchronous call ও ব্যর্থ event | লেভেল 6: destination |
| একসঙ্গে অনেক message process করা | লেভেল 7: SQS queue |
| Web থেকে function call করা | লেভেল 8: function URL |
| Click ছাড়াই এসব আবার করা | লেভেল 12: AWS SAM template |

শেখা ও সমস্যা দেখার জন্য console ভালো। আসল system-এ infrastructure as code ব্যবহার করুন, যাতে প্রতিটি পরিবর্তন review হয় এবং আবার করা যায়।

## কোনো সমস্যা হলে

| যা দেখছেন | সম্ভাব্য কারণ | যা করবেন |
| --- | --- | --- |
| Function বা table খুঁজে পাচ্ছেন না | আপনি অন্য Region-এ আছেন | Region menu-তে Singapore বেছে নিন |
| Test এখনো পুরোনো code চালাচ্ছে | পরিবর্তন deploy হয়নি, বা আপনি কোনো version বা alias test করছেন | `Undeployed` লেখা আছে কি না ও ওপরের path দেখুন |
| Function-এর role হলো `PowerUserRole` | তৈরির সময় **Custom execution role** বন্ধ ছিল | Configuration, General configuration, Edit থেকে `dva-lab-role` বেছে নিন |
| `Unable to import module` বা `Cannot find module` | File-এর নাম ও handler মিলছে না | Runtime settings-এর **Handler**-এর সঙ্গে file মিলিয়ে দেখুন |
| `exec format error` | Rust program ভুল processor-এর জন্য build হয়েছে | `--arm64` দিয়ে build করুন, আর function-ও `arm64` কি না দেখুন |
| `TABLE_NAME` উল্লেখ করা error | Environment variable-টি নেই | Configuration, Environment variables-এ যোগ করুন |
| `AccessDeniedException` | Role-এ কোনো action বা resource নেই, বা ARN-এ ভুল account বা Region | Error message থেকে দুটিই policy-তে copy করুন |
| `Rate Exceeded` | Function throttle করা আছে | ধাপ 6.2 ফিরিয়ে নিন, বা account-এর concurrency দেখুন |

## Clean up

শুধু এই ল্যাবে তৈরি জিনিস মুছুন। নিশ্চিত করার আগে প্রতিটি box-এ নাম পড়ুন, কারণ মুছলে আর ফেরানো যায় না।

1. **Function:** Lambda-য় `dva-lab-orders` খুলুন, **Actions**, তারপর **Delete function** বেছে নিন। এর version ও alias-ও মুছে যাবে।
2. **Log:** CloudWatch-এ `/aws/lambda/dva-lab-orders` log group খুলুন, **Actions**, তারপর **Delete log group** বেছে নিন। Function মুছলে তার log মোছে না।
3. **Table:** DynamoDB-তে **Tables** খুলে `dva-lab-orders`-এ টিক দিন, তারপর **Delete**। Backup লাগবে না।
4. **Role:** IAM-এ **Roles** থেকে `dva-lab-role` খুলে **Delete** বেছে নিন। Inline policy-ও মুছে যাবে।

> **Custom execution role ছাড়াই function তৈরি করেছিলেন?** তাহলে IAM-এ নতুন একটি `PowerUserRole`-ও থাকতে পারে। মোছার আগে তার তৈরির তারিখ দেখুন, আর অন্য কিছু সেটি ব্যবহার করছে না তা নিশ্চিত করুন।

::: python
আপনার computer থেকে কিছু মোছার নেই।
:::

::: node
আপনার computer থেকে কিছু মোছার নেই।
:::

::: rust
Home folder-এর `dva-lambda-console` folder-টিও মুছতে পারেন।
:::

- [ ] কোনো `dva-lab` function, log group, table বা role বাকি নেই
- [ ] এক দিন পরে billing page দেখেছেন

## Flashcards

- Lambda-র code editor-এ **Undeployed** মানে কী? :: আপনি code বদলেছেন, কিন্তু function এখনো পুরোনোটিই চালায়।
- Function তৈরির সময় **Custom execution role** কেন চালু করবেন? :: যাতে নিজে একটি সীমিত role বেছে নিতে পারেন। Automatic role-এর ক্ষমতা অনেক বেশি হতে পারে।
- Role-এর কোন অংশ বলে কে সেটি assume করতে পারবে? :: Trust policy।
- Log-এর কোন লাইন cold start প্রমাণ করে? :: `Init Duration`-সহ `REPORT` লাইন।
- Lambda-র default ও সর্বোচ্চ timeout কত? :: 3 সেকেন্ড ও 30 মিনিট।
- `AccessDeniedException` message কোন তিনটি জিনিসের নাম বলে? :: Role, action ও resource।
- একটি alias কয়টি version দেখাতে পারে? :: সর্বোচ্চ দুটি, আর দুটিই publish করা হতে হবে।
- **Throttle** বোতাম কী বদলায়? :: Function-এর reserved concurrency 0 করে দেয়।
- নতুন function-এর log কত দিন থাকে? :: চিরকাল, যতক্ষণ না আপনি retention ঠিক করেন বা log মোছেন।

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

একজন developer Lambda console-এ function-এর code বদলে test চালালেন। Response এলো পুরোনো code থেকে। Editor-এ `Undeployed` লেখা দেখা যাচ্ছে।

Developer-এর কী করা উচিত?

- A. Function-এর timeout বাড়ানো
- B. Deploy বেছে নিয়ে আবার test করা
- C. নতুন version publish করে আবার test করা
- D. Execution environment-এর মেয়াদ শেষ হওয়া পর্যন্ত অপেক্ষা করা

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Deploy না করা পর্যন্ত editor-এর পরিবর্তন function-এ পৌঁছায় না। Version publish করলে আগে deploy করা code-এর কপি হয়, অর্থাৎ পুরোনো code-এর। Timeout-এর সঙ্গে এর সম্পর্ক নেই। নতুন environment-এর জন্য অপেক্ষা করলে পুরোনো code-ই আবার load হবে।

</details>

## Question 2

**Domain:** Security
**Topic:** Execution roles

একটি function শুধু log লেখে আর একটি DynamoDB table-এ item রাখে। Security review-এ দেখা গেল, এর execution role-এ `PowerUserAccess` policy আছে।

কোন পরিবর্তনটি least privilege মেনে চলে?

- A. Role রেখে দিয়ে function-এর environment variable encrypt করা
- B. Function-এ একজন IAM user-এর access key রেখে role সরিয়ে ফেলা
- C. `AWSLambdaBasicExecutionRole` এবং ওই table-এ `dynamodb:PutItem`-এর অনুমতি দেওয়া একটি policy-সহ role ব্যবহার করা
- D. Policy-টির জায়গায় `AmazonDynamoDBFullAccess` দেওয়া

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Basic policy log-এর কাজ মেটায়, আর দ্বিতীয় policy একটি table-এ একটি action-এর অনুমতি দেয়। Encryption role-এর ক্ষমতা কমায় না। Access key দীর্ঘমেয়াদি secret, আর function-এর সব সময় নিজের role ব্যবহার করা উচিত। DynamoDB-র full access-এ সব table ও সব action থাকে, অথচ log-এর অনুমতি থাকে না।

</details>

## Question 3

**Domain:** Troubleshooting and Optimization
**Topic:** Memory and CPU

একটি function দুই সেকেন্ড ধরে hash হিসাব করে এবং 128 MB memory-র 40 MB ব্যবহার করে। এটি অন্য কোনো service call করে না।

Code না বদলে developer কীভাবে এটি আরও তাড়াতাড়ি শেষ করাতে পারেন?

- A. Memory setting বাড়ানো
- B. Timeout বাড়ানো
- C. Reserved concurrency যোগ করা
- D. Ephemeral storage বাড়ানো

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Lambda memory-র অনুপাতে function-কে CPU দেয়, তাই বাড়তি memory না লাগলেও CPU-bound কাজ দ্রুত হয়। Timeout বাড়ালে শুধু বেশি সময় পাওয়া যায়। Reserved concurrency ঠিক করে কয়টি কপি চলবে, প্রতিটি কত দ্রুত চলবে তা নয়। Ephemeral storage হলো file রাখার জায়গা।

</details>

## Question 4

**Domain:** Testing and Deployment
**Topic:** Aliases

একটি team চায় production request-এর 10% নতুন Lambda code ব্যবহার করুক। Caller-দের কিছু বদলানো চলবে না, আর ফিরে যেতে কয়েক সেকেন্ডের বেশি লাগা চলবে না।

Team-এর কী করা উচিত?

- A. Caller-দের `$LATEST`-এ পাঠিয়ে নতুন code deploy করা
- B. নতুন version publish করা, আর caller-রা যে alias ব্যবহার করে তাতে সেটির weight 10% দেওয়া
- C. দ্বিতীয় একটি function তৈরি করে 10% caller-কে সেটি ব্যবহার করতে বলা
- D. Function-এর reserved concurrency 10 করা

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Weighted alias দুটি publish করা version-এর মধ্যে request ভাগ করে, আর rollback করতে শুধু alias বদলালেই হয়। `$LATEST` সব request নতুন code-এ পাঠাত। দ্বিতীয় function হলে caller-দের বদলাতে হতো। Reserved concurrency একসঙ্গে কয়টি request চলবে তা সীমিত করে, version বেছে দেয় না।

</details>

## Question 5

**Domain:** Troubleshooting and Optimization
**Topic:** Throttling

হঠাৎ একটি function-এর প্রতিটি call `TooManyRequestsException` দিয়ে ব্যর্থ হচ্ছে। একই account ও Region-এর অন্য function-গুলো স্বাভাবিক চলছে। Function-টির log group-এ নতুন কিছু নেই।

সবচেয়ে সম্ভাব্য (MOST likely) কারণ কোনটি?

- A. Function-এর code-এ একটি unhandled error আছে
- B. Function-এর timeout খুব কম
- C. Execution role log লিখতে পারে না
- D. Function-এর reserved concurrency 0 করা হয়েছে

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Reserved concurrency 0 হলে code চলার আগেই Lambda প্রতিটি call ফিরিয়ে দেয়। তাই কোনো log হয় না, আর শুধু এই function-টিই আটকে যায়। Code-এর error বা timeout হলে log থাকত এবং 429 আসত না। Role log লিখতে না পারলে log না থাকার কারণ বোঝা যেত, কিন্তু throttling-এর নয়।

</details>
