# AWS console-এ AWS Lambda ল্যাব

**Domains:** Development with AWS Services, Security, Testing and Deployment, Troubleshooting and Optimization

এটি Lambda ল্যাবের console version। Command না লিখে click করে একই ছোট order system বানাবেন। প্রতিটি গুরুত্বপূর্ণ screen-এর আসল screenshot দেওয়া আছে। **প্রতিটি লেভেলে আগে ছোট ব্যাখ্যা আছে, তারপর সেটি console-এ হাতে-কলমে করবেন।** সব code **Python, Node.js ও Rust**-এ আছে।

```flow
**লেভেল 1 থেকে 3:** function তৈরি | log পড়া | memory ও timeout ঠিক করা
**লেভেল 4:** একটি সীমিত permission দিয়ে DynamoDB-তে order সেভ করা
**লেভেল 5 থেকে 8:** layer-এ code ভাগাভাগি | Failure সামলানো | queue পড়া | web address যোগ করা
**লেভেল 9 থেকে 10:** নিরাপদ release, rollback ও concurrency নিয়ন্ত্রণ
**লেভেল 11 থেকে 12:** log, trace ও alarm দিয়ে monitoring | একটি template থেকে সব আবার তৈরি
```

লেভেলগুলোর নম্বর ও বিষয় [CLI version-এর](lambda.bn.html) মতোই। দুটিই করলে ভালো অনুশীলন হয়, তবে একটি cleanup করে অন্যটি শুরু করুন, কারণ দুটিতে একই নাম ব্যবহার করা হয়েছে। এক দিনে শেষ করতে হবে না: প্রতিটি লেভেলের শেষে একটি checklist আছে, তাই সেখানে সহজেই থামতে পারেন।

## Objectives

- [ ] একটি সীমিত execution role তৈরি করা, আর function তৈরির সময় সেটি বেছে নেওয়া
- [ ] Screen-এ cold start, timeout ও permission-এর অভাব চিনতে পারা
- [ ] Synchronous, asynchronous ও queue-ভিত্তিক invocation ব্যাখ্যা করা, আর কোনটিতে কে retry করে তা বলা
- [ ] Layer-এ code ভাগাভাগি করা, আর queue trigger ও function URL যোগ করা
- [ ] দুটি version-এর মধ্যে traffic ভাগ করা এবং rollback করা
- [ ] Concurrency নিয়ন্ত্রণ করা, আর জরুরি অবস্থায় function থামানো
- [ ] Log, metric, trace ও alarm দিয়ে সমস্যা খুঁজে বের করা
- [ ] AWS SAM template থেকে canary release-সহ system-টি deploy করা

## লেভেল 0: প্রস্তুতি

### যা যা লাগবে

- শেখার জন্য আলাদা একটি AWS account। যে account-এ আসল system চলে, সেটি কখনো নয়।
- এমন একটি IAM identity, যা Lambda, IAM, DynamoDB, SQS, S3, CloudWatch, X-Ray, CloudFormation ও CodeDeploy পরিচালনা করতে পারে। Root user ব্যবহার করবেন না।
- একটি web browser। Rust-এর জন্য একটি terminal-ও লাগবে।

> যেকোনো code block-এর ওপরের tab থেকে **আপনার ভাষা বেছে নিন**: Python, Node.js বা Rust। Screenshot-এ Python দেখানো হয়েছে, তবে তিনটির জন্যই screen প্রায় একই।

::: python
কিছু install করতে হবে না। Console-এর code editor-এই Python লিখবেন।
:::

::: node
কিছু install করতে হবে না। Console-এর code editor-এই JavaScript লিখবেন।
:::

::: rust
Console-এ Rust লেখা বা compile করা যায় না। নিজের computer-এ zip file বানিয়ে upload করবেন। [Rust](https://www.rust-lang.org/tools/install) এবং [Cargo Lambda](https://www.cargo-lambda.info/guide/installation.html) install করুন, তারপর `cargo lambda --version` চালিয়ে দুটিই যাচাই করুন।
:::

> **খরচ:** এই ল্যাবে ব্যবহার খুব কম। আপনার account-এ Lambda, DynamoDB ও CloudWatch-এর free usage থাকলে সাধারণত তার মধ্যেই হয়ে যায়। শেষে অবশ্যই cleanup করুন।

### ধাপ 0.1: Region বেছে নিন

1. AWS console-এ sign in করুন।
2. ওপরে ডান দিকের Region menu খুলে **Asia Pacific (Singapore)**, `ap-southeast-1` বেছে নিন। একটিতেই থাকলে যেকোনো Region চলবে।

> **Lambda ও DynamoDB একটি Region-এর ভেতরে থাকে, কিন্তু IAM global।** তৈরি করা কোনো জিনিস খুঁজে না পেলে আগে Region menu দেখুন। IAM-এর page-এ সেখানে **Global** লেখা থাকে।

Screenshot-গুলো ডিসেম্বর 2026-এ নেওয়া। AWS প্রায়ই console বদলায়, তাই কোনো button অন্য জায়গায় থাকতে পারে। ছবিতে account number-এর জায়গায় উদাহরণের number `111122223333` দেওয়া হয়েছে।

- [ ] Region menu-তে Singapore দেখাচ্ছে

## লেভেল 1: আপনার প্রথম function

**লক্ষ্য:** খুব কম ক্ষমতার একটি role দিয়ে AWS-এ নিজের code চালানো।

### Lambda কী চালায়

AWS Lambda আপনার code চালায়, কোনো server সামলাতে হয় না। আপনি একটি function দেন, কেউ সেটিকে একটি **event** পাঠায়, আর আপনি request ও code চলার সময়ের জন্য টাকা দেন। কেউ call না করলে function চালানোর কোনো খরচ নেই।

একটি function-এর তিনটি জিনিস লাগে:

| অংশ | এটি কী |
| --- | --- |
| Code | একটি zip file বা container image। আপনার code-এর যে function-টি Lambda call করে, সেটিই **handler**। |
| Runtime | ভাষার পরিবেশ, যেমন Python 3.13। Rust একটি OS-only runtime ব্যবহার করে, কারণ তার program-এর আলাদা language runtime লাগে না। |
| Execution role | যে IAM role দিয়ে আপনার code অন্য AWS service-কে call করে |

**Permission দুই ধরনের**, আর পরীক্ষায় এই দুটি গুলিয়ে দেওয়া হয়:

- **Execution role** বলে function কী করতে পারবে, যেমন log লেখা বা item সেভ করা।
- Function-এর ওপরের **resource-based policy** বলে কে এটিকে call করতে পারবে। S3, SNS ও API Gateway-এর জন্য এটি লাগে।

Role-এরও দুটি অংশ আছে। **Trust policy** বলে কে role-টি ব্যবহার করতে পারবে, আর **permissions policy** বলে role-টি কী করতে পারবে। আগে role বানাবেন, যাতে function খুব কম ক্ষমতা নিয়ে শুরু করে।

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
2. **Functions**, তারপর event function তৈরি করার button-টি বেছে নিন। **Author from scratch** রেখে দিন।
3. Function-এর নাম দিন `dva-lab-orders`, আর নিচের runtime বেছে নিন।

::: python
**Python 3.13** বেছে নিন। List-এ এটি **Other supported**-এর নিচে আছে।
:::

::: node
**Node.js 24.x** বেছে নিন। List-এ এটি **Other supported**-এর নিচে আছে।
:::

::: rust
**Amazon Linux 2023** বেছে নিন। List-এ এটিকে Go, Rust ও C++-এর জন্য OS-only runtime বলা হয়েছে। CLI-তে এর নাম `provided.al2023`।
:::

![নাম ও runtime। Runtime list-এর ওপরে লেখা আছে code editor কোন কোন ভাষা support করে।](images/lambda/create-name.webp)

4. **Additional settings** খুলে **ARM64 architecture** চালু করুন। এতে function AWS Graviton processor-এ চলে, যার প্রতি millisecond-এর খরচ কম।

![Additional settings-এ ARM64 চালু। পাশেই Custom execution role, যা এখানে এখনো বন্ধ।](images/lambda/create-arm64.webp)

5. **Custom execution role** চালু করুন। **এই ধাপ বাদ দেবেন না।** নিচে একটি panel খুলবে।

![Default পছন্দ Automatic permissions। এটি রাখবেন না।](images/lambda/role-automatic.webp)

নীল message-টি পড়ুন। আপনার account-এ IAM **role manager** চালু থাকলে console এমন একটি role তৈরি করে, যা বেশির ভাগ AWS service ব্যবহার করতে পারে। বেশির ভাগ account-এ এটি বন্ধ থাকে, তবে কিছু নতুন account-এ default হিসেবে চালু। এই ল্যাব পরীক্ষার সময় নতুন role-টির নাম ছিল `PowerUserRole`, আর তাতে `PowerUserAccess` policy ছিল। Code-এ কোনো নিরাপত্তার ফাঁক থাকলে আক্রমণকারী account-এ প্রায় সবকিছুই করতে পারত। যে function শুধু log লেখে, তার এসবের দরকার নেই।

6. **Use existing role** বেছে নিয়ে `dva-lab-role` select করুন, তারপর **Save**।

![ধাপ 1.1-এ তৈরি করা সীমিত role।](images/lambda/role-existing.webp)

7. নিচের button দিয়ে function তৈরি করুন।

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

### একটি environment-এর জীবন

Lambda আপনার code চালায় একটি **execution environment**-এর ভেতরে। এটি একটি ছোট, আলাদা জায়গা, যাতে আপনার বেছে নেওয়া memory থাকে। এর তিনটি ধাপ আছে।

```flow
**Init:** runtime চালু হয়, তারপর handler-এর বাইরের code চলে
**Invoke:** প্রতিটি request-এর জন্য একবার handler চলে
আরেকটি request এলে: একই environment **আবার ব্যবহার** (warm start) | কিছুক্ষণ request না এলে: **Shutdown**
```

- যে call-কে Init-এর জন্য অপেক্ষা করতে হয়, সেটিই **cold start**। প্রথম call-এ, deploy-এর পরে, আর খালি environment-এর চেয়ে বেশি request এলে এটি হয়।
- **Warm start**-এ Init লাগে না, তাই এটি দ্রুত।
- একটি environment **একবারে একটিই request** সামলায়। একই মুহূর্তে দুটি request এলে দুটি environment লাগে।
- একই environment আবার পাওয়ার সম্ভাবনা বেশি, কিন্তু নিশ্চয়তা নেই। Handler-এর বাইরের variable আর `/tmp`-এর file-কে cache ভাবুন, স্থায়ী storage নয়।

Code যা print করে, তা **Amazon CloudWatch Logs**-এ যায়। প্রতিটি function-এর একটি **log group** থাকে, আর তার ভেতরে প্রতিটি environment নিজের **log stream**-এ লেখে। প্রতিটি call-এর পরে Lambda একটি `REPORT` লাইন যোগ করে। তাতে সময়, ব্যবহৃত memory আর cold start হলে Init-এর সময় থাকে।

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

যে log কখনো delete হয় না, তা বিল বাড়াতেই থাকে।

- [ ] কোন লাইন cold start প্রমাণ করে, তা দেখাতে পারেন
- [ ] Log group এক সপ্তাহের log রাখে

> **পরীক্ষার সঙ্গে সম্পর্ক:** একেবারেই log না থাকলে সাধারণত execution role-এর log লেখার permission নেই। `AWSLambdaBasicExecutionRole` আছে কি না দেখুন।

## লেভেল 3: Memory, timeout ও environment variable

**লক্ষ্য:** একটি timeout ঠিক করা, আর memory বাড়ালে আসলে কী পাওয়া যায় তা দেখা।

### গুরুত্বপূর্ণ setting

| Setting | মান | যা মনে রাখবেন |
| --- | --- | --- |
| Memory | 128 MB থেকে 10,240 MB | এর সঙ্গে CPU-ও বাড়ে। 1,769 MB-তে পুরো একটি vCPU পাওয়া যায়। |
| Timeout | Default 3 সেকেন্ড, সর্বোচ্চ 30 মিনিট | সময় শেষ হলে Lambda code থামিয়ে দেয় |
| `/tmp` storage | 512 MB থেকে 10,240 MB | অস্থায়ী file রাখার জায়গা |
| Environment variable | সব মিলিয়ে 4 KB | নতুন code ছাড়াই বদলানো যায় এমন setting |

খরচ হয় **memory গুণ সময়** হিসেবে। তাই বেশি memory-তে প্রতি মিলিসেকেন্ডের দাম বেশি, কিন্তু function এত আগে শেষ হতে পারে যে মোট bill প্রায় একই থাকে, এমনকি কমেও যায়। যে code হিসাব করতে ব্যস্ত থাকে, তার জন্য এটি কাজ করে। এমন code-কে বলে **CPU-bound**। যে code শুধু database বা অন্য service-এর জন্য অপেক্ষা করে, তার এতে লাভ হয় না।

সবচেয়ে ধীর স্বাভাবিক run-এর চেয়ে একটু বেশি timeout দিন। খুব লম্বা timeout সমস্যা লুকিয়ে রাখে, কারণ আটকে থাকা call-এর জন্যও টাকা দিতে থাকেন।

Environment variable সংরক্ষণের সময় encrypt করা থাকে, কিন্তু যে function-এর configuration খুলতে পারে, সে এগুলো পড়তে পারে। Password রাখুন **AWS Secrets Manager** বা **Parameter Store**-এ, আর variable-এ রাখুন শুধু secret-এর নাম।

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

![Memory, timeout ও role একই page-এ। CPU-র কোনো setting নেই।](images/lambda/settings.webp)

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

## লেভেল 4: Least privilege মেনে data সেভ করা

**লক্ষ্য:** একটি permission-এর অভাব দেখা, আর ঠিক সেটিই যোগ করা।

### Function কীভাবে permission পায়

আপনার code-এ কোনো password বা access key থাকে না। Function চালু করার সময় Lambda **execution role-টি assume করে** এবং code-কে অস্থায়ী credential দেয়। AWS SDK নিজে থেকেই সেগুলো খুঁজে নেয়।

```flow
আপনার code DynamoDB-কে call করে
SDK role-এর অস্থায়ী credential দিয়ে request sign করে
IAM role-এর policy দেখে: এই **resource**-এ এই **action**-এর permission আছে?
**Permission আছে:** item সেভ হয় | **কোথাও permission নেই:** `AccessDeniedException`
```

- **কোনো policy permission না দিলে সবকিছুই নিষেধ**, আর স্পষ্ট `Deny` সব সময় জেতে।
- **Least privilege** মানে code যেসব action ব্যবহার করে শুধু সেগুলোর permission দেওয়া, আর শুধু দরকারি resource-এ।
- **AWS managed policy** AWS লেখে, আর অনেক role সেটি ব্যবহার করতে পারে। **Inline policy** একটিমাত্র role-এর, আর role delete করলে সেটিও delete হয়ে যায়।

Code-টিকে **idempotent**-ও করবেন। এর মানে একই request দুবার এলেও কাজটি দুবার হবে না। অনেক AWS service একই event একাধিকবার পাঠাতে পারে, তাই পরের প্রতিটি লেভেলে এটি গুরুত্বপূর্ণ।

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

Message-টি মন দিয়ে পড়ুন। এতে আছে **role** (`dva-lab-role`), **action** (`dynamodb:PutItem`) ও **resource** (table-এর ARN)। আপনার policy-তে শেষ দুটি লাগবে। Message-এ আরও বলা আছে, কোনো **identity-based policy** এর permission দেয় না। তাই ঠিক করার জায়গা হলো role।

### ধাপ 4.4: ঠিক ততটুকুই permission দিন

1. **Configuration**, তারপর **Permissions** খুলে role-এর নাম বেছে নিন। এটি IAM-এ খুলবে।
2. **Add permissions**, তারপর **Create inline policy** বেছে নিন।

![Inline policy শুধু এই একটি role-এর, আর role delete করলে এটিও delete হয়ে যায়।](images/lambda/add-permissions.webp)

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

![একটি table-এ একটি action। Function এখনো কিছু পড়তে, delete করতে বা scan করতে পারে না।](images/lambda/policy-json.webp)

4. **Next** বেছে নিন, policy-র নাম দিন `save-orders`, তারপর **Create policy**।

![Review page-এ সারকথা: DynamoDB, Limited: Write, একটি table-এ।](images/lambda/policy-name.webp)

### ধাপ 4.5: দুবার test করুন

Function-এ ফিরে গিয়ে একই event test করুন।

![প্রথম call order-টি সেভ করেছে।](images/lambda/order-saved.webp)

তারপর কিছু না বদলে আবার test করুন।

![দ্বিতীয় call একই ID পেয়েছে, তাই কিছুই বদলায়নি।](images/lambda/order-duplicate.webp)

এখনো `AccessDeniedException` দেখলে কয়েক সেকেন্ড পরে আবার চেষ্টা করুন। নতুন permission ছড়াতে একটু সময় লাগে।

Data দেখতে DynamoDB-তে table-টি খুলে **Explore table items** বেছে নিন।

![সেভ করা order। ছবিটি লেভেল 9-এর পরে নেওয়া, তাই এতে A2 order-ও আছে। আপাতত আপনি শুধু A1 দেখবেন।](images/lambda/items.webp)

- [ ] Error message-এ action ও resource দেখাতে পারেন
- [ ] একই order আবার পাঠালেও নতুন item যোগ হয়নি

> **পরীক্ষার সঙ্গে সম্পর্ক:** function তার **execution role** ব্যবহার করে, আপনার নিজের permission নয়। তাই আপনি নিজে DynamoDB ব্যবহার করতে পারলেও এটি fail করেছিল।

## লেভেল 5: Layer দিয়ে code ভাগাভাগি

**লক্ষ্য:** যে code অনেক function-এর লাগে, তা তাদের package থেকে বের করে আনা।

### Layer কী

**Layer** হলো একটি zip file, যা Lambda `/opt` folder-এ খুলে রাখে। অনেক function একই layer ব্যবহার করতে পারে, তাই ভাগাভাগি করা code এক জায়গায় থাকে ও এক জায়গায় update হয়। এতে library, custom runtime বা data file রাখা যায়।

| ভাষা | Zip-এর ভেতরের folder | Function যেখানে খুঁজে পায় |
| --- | --- | --- |
| Python | `python/` | `import orders` নিজে থেকেই কাজ করে |
| Node.js | `nodejs/` | ES module পুরো path দিয়ে import করতে হয়, `/opt/nodejs/orders.mjs` |
| Rust | যেকোনো folder | Program একটি file পড়ে, যেমন `/opt/pricing.json` |

- একটি layer **version** কখনো বদলায় না। Layer বদলাতে হলে পরের version publish করুন, তারপর যেসব function-এর সেটি লাগবে, প্রতিটি update করুন।
- একটি function-এ **সর্বোচ্চ 5টি layer** থাকতে পারে।
- Layer-ও **250 MB unzipped** সীমার মধ্যে গোনা হয়, তাই package খুব বড় হলে layer কাজে আসে না। তার জন্য container image ব্যবহার করুন, যা 10 GB পর্যন্ত হতে পারে।

Rust compile হয়ে একটিই program হয়, তাই layer দিয়ে Rust code ভাগ করা যায় না। Rust-এ code ভাগ হয় তার library `src/lib.rs`-এ, আর layer-এ থাকে শুধু data।

### ধাপ 5.1: Layer-এর zip file বানান

Console লেখা থেকে layer বানাতে পারে না, তাই নিজের computer-এ একটি ছোট file বানান। এই code একটি order যাচাই করে, খুব বেশি quantity ফিরিয়ে দেয়, আর order সেভ করে।

::: python
`python` নামে একটি folder বানান। তার ভেতরে `orders.py` নামে এটি সেভ করুন:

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

শুধু file নয়, পুরো **folder**-টি zip করুন। macOS বা Linux-এ folder-টির পাশে থেকে এটি চালান। Windows-এ folder-এ right-click করে zip file বানান।

```bash
zip -r layer.zip python
```
:::

::: node
`nodejs` নামে একটি folder বানান। তার ভেতরে `orders.mjs` নামে এটি সেভ করুন:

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

শুধু file নয়, পুরো **folder**-টি zip করুন। macOS বা Linux-এ folder-টির পাশে থেকে এটি চালান। Windows-এ folder-এ right-click করে zip file বানান।

```bash
zip -r layer.zip nodejs
```
:::

::: rust
Layer-এ থাকবে শুধু নিয়মগুলো। তিনটি function যে code ভাগ করবে, তা থাকবে আপনার project-এর library-তে। আগে layer বানান:

```bash
cd ~/dva-lambda-console
echo '{ "maxQuantity": 100 }' > pricing.json
zip layer.zip pricing.json
```

তারপর `src/lib.rs` নামে এটি সেভ করুন:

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

`LazyLock` প্রতিটি environment-এ file-টি একবারই পড়ে, প্রথমবার দরকার হলে।
:::

### ধাপ 5.2: Layer তৈরি করুন

1. বাঁ দিকের Lambda menu থেকে **Layers**, তারপর **Create layer** বেছে নিন।
2. নাম দিন `dva-lab-shared`। **Upload a .zip file** রেখে আপনার `layer.zip` বেছে নিন।
3. Compatible architecture হিসেবে **arm64**, আর compatible runtime হিসেবে আপনার function-এর runtime বেছে নিন। তারপর **Create** চাপুন।

![Zip file, architecture ও runtime। শেষ দুটি শুধু label, যা মানানসই layer বেছে নিতে সাহায্য করে।](images/lambda/layer-create.webp)

Layer-এর ARN-এর শেষে `:1` থাকে। এটিই version number।

### ধাপ 5.3: Function-এ layer যোগ করুন

Code বদলানোর আগেই layer যোগ করুন, যাতে নতুন code কখনো layer ছাড়া না চলে।

1. `dva-lab-orders` খুলুন। **Code** tab-এ নিচে **Layers**-এ যান, **Edit**, তারপর **Add a layer** বেছে নিন।
2. **Custom layers**, তারপর `dva-lab-shared` ও version **1** বেছে নিন। **Add**, তারপর **Save** চাপুন।

![আপনার নিজের account-এর layer-গুলোই custom layer।](images/lambda/layer-attach.webp)

### ধাপ 5.4: Layer ব্যবহার করুন

Function-এর code বদলে এই ছোট version-টি দিন, তারপর deploy করুন।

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
`src/bin/dva-lab-orders.rs`-এর সবকিছু বদলে এটি দিন:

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

`init_default_subscriber` structured logging চালু করে। এটি লেভেল 11-এ কাজে লাগবে।
:::

Function-টির এখন একটিই কাজ: event নেওয়া ও উত্তর দেওয়া। `fail` অংশটি লেভেল 6-এর জন্য, আর `release` ও `version` লেভেল 9-এর জন্য।

### ধাপ 5.5: একটি ভালো ও একটি খারাপ order test করুন

```json
{"orderId": "L1", "items": [{"priceCents": 500, "quantity": 3}]}
```

![যে code order-টি সেভ করল, তা function-এর নিজের package-এ নেই।](images/lambda/layer-saved.webp)

এবার একই জিনিস 500টি order করুন:

```json
{"orderId": "L2", "items": [{"priceCents": 500, "quantity": 500}]}
```

![নিয়মটি layer থেকে এসেছে। Python-এ error-এ /opt/python/orders.py path-ও দেখা যায়।](images/lambda/layer-refused.webp)

- [ ] সেভ করার code layer-এ থাকলেও function কাজ করছে
- [ ] 500টি item-এর order ফিরিয়ে দেওয়া হয়েছে

> **পরীক্ষার সূত্র:** layer 250 MB unzipped সীমার মধ্যে গোনা হয়। প্রশ্নে package **খুব বড়** বলা থাকলে layer নয়, container image বেছে নিন।

## লেভেল 6: Asynchronous call ও failure

**লক্ষ্য:** failed event কে retry করে তা দেখা, আর তার একটি record রাখা।

### Function call করার তিনটি উপায়

| | Synchronous | Asynchronous | Event source mapping |
| --- | --- | --- | --- |
| কীভাবে কাজ করে | Caller উত্তরের জন্য অপেক্ষা করে | Lambda event-টি নিজের queue-তে রেখে সঙ্গে সঙ্গে `202` দেয় | Lambda একটি queue বা stream পড়ে, আর function-কে একটি batch দিয়ে call করে |
| কারা ব্যবহার করে | API Gateway, function URL, SDK | S3, SNS, EventBridge | SQS, Kinesis, DynamoDB Streams |
| কে retry করে | Caller | Lambda, default-এ আরও দুবার | Lambda, source-এর নিয়ম মেনে |
| Failed event কোথায় যায় | Caller-এর কাছে, error হিসেবে | Destination বা dead-letter queue-তে | Queue-র নিজের dead-letter queue-তে, stream হলে destination-এ |

এই লেভেল দ্বিতীয় column নিয়ে। পরেরটি তৃতীয় column নিয়ে।

```flow
একটি event আসে, Lambda সেটি queue-তে রাখে
Function চলে, আর fail করে
Lambda 1 মিনিট অপেক্ষা করে আবার চেষ্টা করে
Lambda 2 মিনিট অপেক্ষা করে শেষবার চেষ্টা করে
তবু fail: **on-failure destination**-এ একটি record পাঠায়, destination না থাকলে event হারিয়ে যায়
```

**Destination** ও **dead-letter queue** (DLQ) দুটিই failed event রেখে দেয়। Destination নতুন ও ভালো: এর record-এ event **এবং** error দুটিই থাকে, আর এটি সফলতার খবরও দিতে পারে। Dead-letter queue পায় শুধু আসল event, আর error-এর অল্প কিছু তথ্য।

### ধাপ 6.1: Failure-এর জন্য একটি queue বানান

1. `SQS` লিখে খুঁজুন, **Simple Queue Service** খুলুন, আর Region দেখে নিন।
2. **Create queue** বেছে নিন। **Standard** রেখে নাম দিন `dva-lab-failures`।
3. বাকি সব যেমন আছে রেখে **Create queue** চাপুন।

### ধাপ 6.2: Function-কে সেখানে লিখতে দিন

Lambda এই record পাঠায় function-এর নিজের role দিয়ে, তাই role-টির permission লাগবে। ধাপ 4.4-এর মতো করে IAM-এ `dva-lab-role` খুলে একটি inline policy বানান। এই JSON-এ নিজের account number বসান, আর policy-র নাম দিন `send-failures`:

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

### ধাপ 6.3: Destination যোগ করুন

1. Function-এর page-এ **Configuration**, তারপর **Destinations** খুলে **Add destination** বেছে নিন।
2. Source হিসেবে **Asynchronous invocation**, আর condition হিসেবে **On failure** বেছে নিন।
3. Destination type হিসেবে **SQS queue**, তারপর `dva-lab-failures` queue বেছে নিন।
4. **Permissions** খুলে **Add required permissions**-এর টিক তুলে দিন। আপনি আগেই আরও সীমিত একটি permission দিয়েছেন। তারপর **Save** চাপুন।

![Destination। টিক রেখে দিলে, দরকারি policy না পেলে console আপনার role-এ একটি policy যোগ করে।](images/lambda/destination.webp)

### ধাপ 6.4: অপেক্ষা কমান

Lambda সাধারণত দুবার retry করে, তাতে 3 মিনিটের বেশি লাগে। এখানে একবারই যথেষ্ট।

1. **Configuration**-এর নিচে **Asynchronous invocation** খুলে **Edit** বেছে নিন।
2. **Retry attempts** বদলে `1` দিন, তারপর **Save** চাপুন।

![Function throttle হলে একটি event 6 ঘণ্টা পর্যন্ত অপেক্ষাও করতে পারে। পুরোনো dead-letter queue setting-টিও এই page-এ আছে।](images/lambda/async-settings.webp)

### ধাপ 6.5: দুইভাবে fail করান

1. **Test** tab-এ **Synchronous** রেখে এই event চালান:

```json
{"fail": true}
```

আপনি অপেক্ষা করলেন, আর `payment service is down` error পেলেন। Lambda এটি retry করে না। আপনিই caller, তাই কাজটি আপনার।

2. **Invocation type** বদলে **Asynchronous** করে আবার চালান।

![লেখা আছে succeeded, কিন্তু সফল হয়েছে শুধু পৌঁছে দেওয়া। কোনো response নেই, কারণ function তখনো শেষ হয়নি।](images/lambda/async-test.webp)

**সবুজ box-টি সাবধানে পড়ুন।** এর মানে Lambda event-টি নিয়েছে, আপনার code কাজ করেছে এমন নয়।

3. **Invocation type আবার Synchronous করুন।** Console আপনার পছন্দ মনে রাখে, তাই না বদলালে পরের test-গুলোতে কোনো response দেখবেন না।

### ধাপ 6.6: Failed event খুঁজুন

প্রায় 90 সেকেন্ড অপেক্ষা করুন। তারপর SQS-এ `dva-lab-failures` queue খুলুন।

1. **Send and receive messages**, তারপর **Poll for messages** বেছে নিন।
2. Message-এর ID-তে click করে সেটি খুলুন।

![Record-টি। RetriesExhausted ও invoke count 2 পুরো ঘটনা বলে দেয়, requestPayload হলো আপনার event, আর responsePayload হলো error।](images/lambda/failure-record.webp)

- [ ] সবুজ box মানেই কেন সফলতা নয়, তা ব্যাখ্যা করতে পারেন
- [ ] Failure record-এর ভেতরে নিজের আসল event খুঁজে পেয়েছেন

> **পরীক্ষার সূত্র:** S3, SNS ও EventBridge Lambda-কে **asynchronously** call করে। Retry হয় বলে code দুবার চললেও নিরাপদ হতে হবে।

## লেভেল 7: একটি queue process করা

**লক্ষ্য:** SQS থেকে batch পড়া, যাতে একটি খারাপ message বাকিগুলো নষ্ট না করে।

### Queue পড়ে Lambda নিজেই

SQS কখনো Lambda-কে call করে না। কাজটি করে একটি **event source mapping**: Lambda queue-টি poll করে, message জড়ো করে একটি **batch** বানায়, আর পুরো batch দিয়ে আপনার function-কে call করে। Console-এ এর নাম **trigger**।

```flow
Order অপেক্ষা করে **dva-lab-jobs**-এ
Lambda একটি batch পড়ে **dva-lab-worker**-কে call করে
ভালো message delete হয়ে যায় | খারাপ message queue-তে ফিরে যায়
দুবার fail করলে খারাপ message চলে যায় **dva-lab-jobs-dlq**-তে
```

| Setting | কী করে |
| --- | --- |
| Batch size | এক call-এ সর্বোচ্চ কতটি message। Default 10। |
| Visibility timeout | Process হওয়ার সময় message লুকিয়ে রাখে। AWS-এর পরামর্শ: function-এর timeout-এর অন্তত **6 গুণ**। |
| Maximum receives | Dead-letter queue-তে যাওয়ার আগে একটি message কতবার পড়া যাবে |
| Report batch item failures | **কোন** message-গুলো fail করেছে, function-কে তা বলতে দেয় |

শেষেরটি না থাকলে একটি খারাপ message-এর জন্য পুরো batch fail করে, আর ভালো message-গুলো আবার process হয়। এটি থাকলে আপনার code failed message-এর ID-র list ফেরত দেয়, আর Lambda বাকিগুলো delete করে দেয়।

Queue-র ক্ষেত্রে dead-letter queue থাকে **source queue**-র সঙ্গে, function-এর সঙ্গে নয়।

### ধাপ 7.1: দুটি queue বানান

1. SQS-এ default setting দিয়ে `dva-lab-jobs-dlq` নামে একটি standard queue বানান।
2. `dva-lab-jobs` নামে আরেকটি বানানো শুরু করুন। Visibility timeout **30 সেকেন্ড** রাখুন। Worker-এর timeout 3 সেকেন্ড, তাই যথেষ্ট সময় আছে।
3. তৈরি করার আগে **Dead-letter queue** **Enabled** করুন। `dva-lab-jobs-dlq` বেছে নিন, আর **Maximum receives** দিন `2`। তারপর **Create queue** চাপুন।

![দুবার fail করলে message অন্য queue-তে যায়। সময় বাঁচাতে এই ল্যাবে 2 দেওয়া হয়েছে, তবে AWS অন্তত 5 দিতে বলে।](images/lambda/queue-dlq.webp)

### ধাপ 7.2: Role-কে queue পড়তে দিন

IAM-এ `dva-lab-role` খুলুন। **Add permissions**, তারপর **Attach policies** বেছে নিন। `AWSLambdaSQSQueueExecutionRole` খুঁজে টিক দিন, আর **Add permissions** চাপুন। এটি Lambda-কে message নেওয়া ও delete করা এবং log লেখার permission দেয়।

### ধাপ 7.3: Worker তৈরি করুন

1. ধাপ 1.2-এর মতো `dva-lab-worker` নামে একটি function বানান। একই runtime ও ARM64 নিন, আর `dva-lab-role`-সহ **Custom execution role** দিতে ভুলবেন না।
2. ধাপ 5.3-এর মতো `dva-lab-shared` layer-এর version **1** যোগ করুন।
3. `TABLE_NAME` নামে environment variable যোগ করুন, মান `dva-lab-orders`।
4. এই code দিন, আর deploy করুন:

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
`src/bin/dva-lab-worker.rs` নামে এটি সেভ করুন:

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

আবার build করুন, আর নতুন function-এ `target/lambda/dva-lab-worker/bootstrap.zip` upload করুন।
:::

ল্যাব ছোট রাখতে দুটি function একই role ব্যবহার করছে। আসল কাজে প্রতিটি function-কে আলাদা role দিন, শুধু তার দরকারি permission-সহ।

### ধাপ 7.4: Trigger যোগ করুন

1. Worker-এর page-এ **Configuration**, তারপর **Triggers** খুলে **Add trigger** বেছে নিন।
2. Source হিসেবে **SQS**, আর queue হিসেবে `dva-lab-jobs` বেছে নিন। **Activate trigger**-এ টিক রাখুন।
3. **Report batch item failures**-এ টিক দিয়ে **Add** চাপুন।

![এই box-টি বাদ দেবেন না। এটি ছাড়া Lambda আপনার code-এর ফেরত দেওয়া list উপেক্ষা করে, আর সব message delete করে দেয়।](images/lambda/trigger.webp)

State `Creating` থেকে `Enabled` না হওয়া পর্যন্ত page-টি refresh করুন।

![তৈরি হওয়া trigger, বিস্তারিত খোলা অবস্থায়।](images/lambda/trigger-on.webp)

### ধাপ 7.5: দুটি ভালো ও একটি খারাপ order পাঠান

`dva-lab-jobs` queue খুলে **Send and receive messages** বেছে নিন। এই তিনটি message একটি একটি করে পাঠান। শেষটিতে কোনো item নেই।

```json
{"orderId": "Q1", "items": [{"priceCents": 900, "quantity": 1}]}
```

```json
{"orderId": "Q3", "items": [{"priceCents": 450, "quantity": 2}]}
```

```json
{"orderId": "Q2"}
```

![পাঠানোর আগে ওপরের path-এ queue-র নাম দেখে নিন।](images/lambda/send-message.webp)

এই queue-তে **Poll for messages** চাপবেন না। তাহলে একই message নিয়ে Lambda-র সঙ্গে আপনার প্রতিযোগিতা হবে।

### ধাপ 7.6: Message-গুলো কোথায় গেল দেখুন

প্রায় 90 সেকেন্ড অপেক্ষা করুন। তারপর `dva-lab-jobs-dlq` খুলে সেখানে message poll করুন।

![Dead-letter queue-তে শুধু Q2 আছে।](images/lambda/dlq-message.webp)

DynamoDB-র table-এ Q1 ও Q3 order আছে। এগুলো একবারই সেভ হয়েছে, আর খারাপ message-টির জন্য আটকে থাকেনি।

- [ ] Table-এ Q1 ও Q3 আছে
- [ ] Dead-letter queue-তে শুধু Q2 আছে

> **পরীক্ষার সূত্র:** "one bad message makes the whole batch run again" দেখলে `ReportBatchItemFailures` ভাবুন। "Messages are processed twice while the function is still working" দেখলে আরও লম্বা visibility timeout ভাবুন।

## লেভেল 8: একটি web address দেওয়া

**লক্ষ্য:** HTTPS দিয়ে function call করা, আর অচেনা লোকদের বাইরে রাখা।

### Function URL নাকি API Gateway

**Function URL** হলো একটি function-এর HTTPS address। এর জন্য বাড়তি খরচ নেই, আর বানাতে এক মিনিট লাগে।

| যা দরকার | যা বেছে নেবেন |
| --- | --- |
| একটি function বা webhook-এর সহজ address | Function URL |
| API key, usage plan, request validation, caching বা Cognito authoriser | API Gateway |

Function URL-এর দুটি **auth type** আছে:

- `AWS_IAM` শুধু সেসব request নেয়, যা permission আছে এমন AWS credential দিয়ে sign করা।
- `NONE` কিছুই যাচাই করে না। কে ব্যবহার করতে পারবে, তা আপনার code-কেই ঠিক করতে হয়, আর address-টি সবার জন্য খোলা থাকতে পারে।

Web request-এর গঠন আলাদা। Order-টি থাকে `body`-র ভেতরে **text** হিসেবে, যা Base64-এ encode করা থাকতে পারে। Function-কে ফেরত দিতে হয় `statusCode`, `headers` আর একটি `body`, সেটিও text।

ঠিক status code দিন: কাজ হলে `2xx`, caller ভুল করলে `4xx`, আর আপনার দিকে সমস্যা হলে `5xx`। Code থেকে অপ্রত্যাশিত error বের হলে caller একটি `5xx` পায়, আর Lambda সেটিকে failed run হিসেবে গোনে।

### ধাপ 8.1: Function তৈরি করুন

1. ধাপ 7.3-এর মতোই `dva-lab-api` নামে একটি function বানান: একই runtime, ARM64, `dva-lab-role`, layer version **1** ও `TABLE_NAME` variable।
2. এই code দিন, আর deploy করুন:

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
`src/bin/dva-lab-api.rs` নামে এটি সেভ করুন:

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

আবার build করুন, আর `target/lambda/dva-lab-api/bootstrap.zip` upload করুন। বড় web API-র জন্য `lambda_http` library দেখুন। এতে সাধারণ HTTP request ও response type পাওয়া যায়।
:::

### ধাপ 8.2: Address দেওয়ার আগে test করুন

এই event দেখতে web request-এর মতো। Order-টি text, তাই তার উদ্ধৃতি চিহ্নের আগে backslash আছে।

```json
{"body": "{\"orderId\": \"WEB-1\", \"items\": [{\"priceCents\": 1200, \"quantity\": 2}]}"}
```

![Status 201 মানে তৈরি হয়েছে। Body-টি text, তাই এত backslash।](images/lambda/api-created.webp)

আবার চালালে status হবে `200`, সঙ্গে `"duplicate": true`। এবার একটি খারাপ request দিন, আর `400` খুঁজুন:

```json
{"body": "not JSON"}
```

### ধাপ 8.3: Address তৈরি করুন

1. **Configuration**, তারপর **Function URL** খুলে **Edit** বেছে নিন।
2. **AWS_IAM** রেখে **Save** চাপুন।

![AWS_IAM অচেনা লোকদের বাইরে রাখে। NONE দিলে address সবার জন্য খোলা হয়, console-ও সেই সতর্কতা দেখায়।](images/lambda/url-iam.webp)

![নতুন address। আপনারটি আলাদা হবে।](images/lambda/url-ready.webp)

### ধাপ 8.4: অচেনা লোকের মতো call করুন

Link-এ click করে browser-এ address-টি খুলুন। এটি দেখার কথা, কারণ browser AWS credential দিয়ে request sign করে না:

```text
{"Message":"Forbidden"}
```

এটি status `403`, আর আপনার code চলেইনি। Sign করা request দেখতে [CLI version-এর](lambda.bn.html) ধাপ 8.3 ব্যবহার করুন।

- [ ] Test tab-এ 201, 200 ও 400 দেখেছেন
- [ ] Browser Forbidden পেয়েছে

> **পরীক্ষার সূত্র:** function URL call করতে `lambda:InvokeFunctionUrl` ও `lambda:InvokeFunction` দুটিই লাগে। প্রশ্নে API key, প্রতি customer-এর throttling বা caching থাকলে উত্তর API Gateway।

## লেভেল 9: নিরাপদে release করা

**লক্ষ্য:** নতুন version-এ কিছু traffic পাঠানো, তারপর কয়েক সেকেন্ডে আগের অবস্থায় ফেরা।

### Version ও alias

| নাম | এটি কী | বদলাতে পারে? |
| --- | --- | --- |
| `$LATEST` | যে copy আপনি edit করেন | হ্যাঁ |
| Version | Code **ও** তার setting-এর একটি নম্বর দেওয়া copy | না, কখনোই না |
| Alias | একটি নাম, যেমন `prod`, যা একটি version-কে দেখায় | হ্যাঁ, সরানো যায় |

Caller-রা **alias** ব্যবহার করে, তাই release-এর সময় তাদের কিছুই বদলাতে হয় না। আপনি শুধু নামের পেছনের জিনিসটি সরান।

একটি alias **দুটি published version**-এর মধ্যে traffic ভাগও করতে পারে। এভাবে কম ঝুঁকিতে release করা যায়:

| পরিকল্পনা | Traffic কীভাবে সরে |
| --- | --- |
| All at once | সবাই একসঙ্গে যায়। দ্রুত, কিন্তু ভুল হলে সবাই ভোগে। |
| Canary | আগে ছোট একটি অংশ, যেমন 10%, পরে বাকিটা |
| Linear | সমান ধাপে, যেমন প্রতি মিনিটে 10% |

সব পরিকল্পনাতেই ফিরে যাওয়া মানে alias-কে পুরোনো version-এ ফেরানো। কোনো code deploy হয় না, তাই কয়েক সেকেন্ড লাগে। এখানে কাজটি নিজে হাতে করবেন, আর লেভেল 12-তে AWS CodeDeploy আপনার হয়ে করবে।

### ধাপ 9.1: Version 1 publish করুন

1. **Versions** tab খুলে **Publish new version** বেছে নিন।
2. Description-এ `Release one` লিখে **Publish** বেছে নিন।

![Publish করলে code ও configuration-এর কপি হয়। সেই version-এর code পরে আর বদলানো যায় না।](images/lambda/publish-version.webp)

Console এখন **Version: 1** দেখাচ্ছে। যে function বদলানো যায় সেটিতে ফিরতে ওপরের path থেকে `dva-lab-orders` বেছে নিন।

### ধাপ 9.2: Version 2 publish করুন

1. **Code** tab-এ `RELEASE`-এর মান `one` থেকে `two` করুন, তারপর deploy করুন। Rust হলে `src/bin/dva-lab-orders.rs`-এ বদলান, তারপর আবার build ও upload করুন।
2. `Release two` description দিয়ে আরেকটি version publish করুন।

Version 1-এ এখনো পুরোনো code আছে।

### ধাপ 9.3: একটি alias তৈরি করুন

1. Function-এ ফিরে **Aliases** tab খুলে **Create alias** বেছে নিন।
2. নাম দিন `prod`, version **1** বেছে নিন, তারপর **Save**।

![prod alias version 1-কে দেখাচ্ছে।](images/lambda/alias.webp)

### ধাপ 9.4: অর্ধেক traffic version 2-তে পাঠান

1. Alias-এর page-এ **General configuration**-এ **Edit** বেছে নিন।
2. **Weighted alias** খুলুন। Additional version হিসেবে **2** নিন, weight দিন `50`, তারপর **Save** চাপুন।

![বাকি 50% version 1-এর কাছে থাকে। আসল canary release শুরু হয় 5% বা 10% দিয়ে।](images/lambda/alias-weights.webp)

3. Alias-এর page-এই থেকে **Test** tab খুলুন, আর এই event কয়েকবার চালান। প্রতিবার order ID বদলান।

```json
{"orderId": "R1", "items": [{"priceCents": 500, "quantity": 1}]}
```

![ওপরের path-এ Alias: prod লেখা, আর উত্তর দিয়েছে release two। এখানে version 4, কারণ এই function একবার delete করে আবার বানানো হয়েছিল।](images/lambda/alias-two.webp)

কখনো `release` হবে `one`, কখনো `two`। Lambda প্রতিটি call-এ এলোমেলোভাবে বেছে নেয়, তাই অল্প কয়েকটি call সমান ভাগ হবে না। এই ল্যাব test করার সময় ছয়টি call-এর পাঁচটি `two` আর একটি `one` দিয়েছিল।

> **আপনার version 3 বা তার বেশি থেকে শুরু হচ্ছে?** Lambda একই version number দুবার ব্যবহার করে না, এমনকি function delete করে একই নামে আবার বানালেও নয়। আপনার নিজের number-গুলোই ব্যবহার করুন।

### ধাপ 9.5: Rollback করুন

Alias আবার edit করুন, additional version **None** করে সেভ করুন। এখন সব call version 1 পাবে। কোনো code deploy করতে হয়নি, caller-দেরও কিছু বদলাতে হয়নি।

- [ ] একই alias দিয়ে দুটি release-ই উত্তর দিয়েছে
- [ ] Rollback-এর পরে শুধু `one` উত্তর দেয়

> **পরীক্ষার সঙ্গে সম্পর্ক:** একটি alias **সর্বোচ্চ দুটি version** দেখাতে পারে, আর দুটিই publish করা হতে হবে। Weighted alias-এ `$LATEST` ব্যবহার করা যায় না।

## লেভেল 10: Concurrency ও scaling

**লক্ষ্য:** একসঙ্গে কতগুলো copy চলতে পারে তা জানা, আর জরুরি brake ব্যবহার করা।

### Concurrency মানে কী

**Concurrency** হলো একই মুহূর্তে চলতে থাকা request-এর সংখ্যা। প্রতিটির নিজের environment লাগে।

```text
concurrency = requests per second x average duration in seconds
100 requests per second x 0.5 seconds = 50
```

একটি Region-এর সব function মিলে account-এর সীমা ভাগ করে নেয়। Default 1,000, তবে নতুন account-এ অনেক কম হতে পারে। জায়গা না থাকলে Lambda **throttle** করে: `TooManyRequestsException`, status `429` দিয়ে call ফিরিয়ে দেয়। Synchronous caller-কে আবার চেষ্টা করতে হয়। Asynchronous event 6 ঘণ্টা পর্যন্ত Lambda-র queue-তে ফিরে যায়।

| যা দরকার | যা বেছে নেবেন | বাড়তি খরচ |
| --- | --- | --- |
| Database রক্ষা করা, বা একটি function-এর জন্য capacity নিশ্চিত করা | **Reserved concurrency** | না |
| Cold start একেবারে না থাকা, traffic অনুমান করা যায় | **Provisioned concurrency** | হ্যাঁ, যতক্ষণ চালু থাকে |
| লম্বা start ছোট করা, traffic অনিয়মিত | **SnapStart** | Java-তে না; Python ও .NET-এ হ্যাঁ |

- **Reserved** concurrency একটি function-এর জন্য capacity আলাদা রাখে, **আবার** তার বেশি উঠতেও দেয় না। এটি cold start ঠেকায় না।
- **Provisioned** concurrency environment আগে থেকে তৈরি রাখে। এটি version বা alias-এ কাজ করে, `$LATEST`-এ কখনো নয়।
- **SnapStart** সেভ করা একটি copy থেকে নতুন environment চালু করে। এটি Java 11, Python 3.12, .NET 8 ও প্রতিটির পরের version-এ কাজ করে, কিন্তু Node.js বা Rust-এর মতো OS-only runtime-এ নয়।

### ধাপ 10.1: নিজের সীমা দেখুন

**Configuration**-এর নিচে **Concurrency and recursion detection** খুলে **Unreserved account concurrency** খুঁজুন। এই Region-এ যেসব function-এর reservation নেই, তারা সবাই মিলে এটুকু ভাগ করে নেয়।

### ধাপ 10.2: জরুরি brake টানুন

ধরুন, কোনো ভুলে function নিজেকেই বারবার call করছে।

1. ওপরে ডান দিকে **Throttle** বেছে নিন, message পড়ুন, তারপর **Confirm**।

![Throttle function-এর reserved concurrency শূন্য করে দেয়।](images/lambda/throttle.webp)

2. **Test** tab-এ **Test** বেছে নিন।

![Rate Exceeded। Lambda call-টি ফিরিয়ে দিয়েছে, তাই আপনার code চলেইনি।](images/lambda/throttled.webp)

কোনো program এই function call করলে status code 429-সহ `TooManyRequestsException` পেত। **Request quota increase** button-এ এখানে কাজ হবে না, কারণ limit-টি আপনি নিজেই দিয়েছেন।

### ধাপ 10.3: Brake ছাড়ুন

1. নীল message-এ **Edit concurrency** বেছে নিন।
2. **Use unreserved account concurrency** বেছে নিয়ে save করুন।

![এখানে Reserve concurrency 0। তার ওপরের সংখ্যাটি Region-এর সব function ভাগ করে নেয়, আর আপনার ক্ষেত্রে তা আলাদা হতে পারে।](images/lambda/concurrency.webp)

Function আবার কাজ করছে কি না, আরেকবার test করে দেখুন।

### ধাপ 10.4: Provisioned concurrency কোথায় আছে জানুন

**এখানে কিছু save করবেন না: traffic না থাকলেও, যতক্ষণ চালু থাকে ততক্ষণ টাকা কাটে।** `prod` alias, তারপর **Configuration** খুলে **Provisioned concurrency** খুঁজুন। সেখানে কতগুলো environment তৈরি থাকবে তা লিখতে হয়, আর status **Ready** হওয়া পর্যন্ত অপেক্ষা করতে হয়। Function-এর মূল page-এ এটি পাওয়া যায় না, কারণ সেটি `$LATEST`।

এই ধাপটি AWS-এর documentation থেকে লেখা। এই ল্যাবের জন্য এটি চালানো হয়নি।

- [ ] Function delete না করে থামিয়েছেন, তারপর আবার চালু করেছেন
- [ ] কোন concurrency cold start ঠেকায়, তা বলতে পারেন

> **পরীক্ষার সূত্র:** reserved concurrency একটি function-এর capacity নিশ্চিত করে, **আবার** সীমাও বেঁধে দেয়। "No cold starts" দেখলে provisioned concurrency ভাবুন।

## লেভেল 11: ঠিকভাবে monitor করা

**লক্ষ্য:** log খোঁজার উপযোগী করা, ব্যবসার একটি metric রাখা, একটি request অনুসরণ করা আর alarm তোলা।

### Log, metric, trace ও alarm

| Tool | যে প্রশ্নের উত্তর দেয় |
| --- | --- |
| **Metric** | কোনো সমস্যা হচ্ছে? কতবার, আর কখন থেকে? |
| **Alarm** | কাকে জানানো দরকার? |
| **Log** | এই call-এ ঠিক কী হয়েছিল? |
| **Trace** (AWS X-Ray) | Request-এর কোন অংশ ধীর ছিল? |

Lambda নিজে থেকেই এই metric-গুলো পাঠায়:

| Metric | কী বলে |
| --- | --- |
| Invocations | Code কতবার চলেছে, failed run-সহ |
| Duration | Handler কত সময় নিয়েছে, cold start বাদে। সর্বোচ্চ মানটি timeout-এর সঙ্গে মিলিয়ে দেখুন। |
| Errors | যেসব run error বা timeout দিয়ে শেষ হয়েছে |
| Throttles | যেসব call Lambda ফিরিয়ে দিয়েছে। এগুলো Invocations বা Errors-এ গোনা হয় না। |

সাধারণ text log লেখা সহজ, খোঁজা কঠিন। **Structured log** হলো JSON, তাই `orderId`-এর মতো field ধরে খোঁজা যায়, বা `totalCents` যোগ করা যায়।

ব্যবসার সংখ্যার জন্য **embedded metric format** ব্যবহার করুন: code একটি বিশেষ JSON লাইন print করে, আর CloudWatch সেটিকে metric বানায়। Function-কে বাড়তি কোনো API call করতে হয় না, বাড়তি permission-ও লাগে না।

একটি alarm একটি metric দেখে, আর তার তিনটি অবস্থা আছে: **OK**, **In alarm** ও **Insufficient data**।

### ধাপ 11.1: Metric পড়ুন

Function-এর **Monitor** tab খুলে **1h** বেছে নিন। নতুন data আসতে কয়েক মিনিট লাগতে পারে।

![এই ল্যাবের প্রথম অংশ। Duration-এর 3,000 ms চূড়াটি হলো timeout, আর error graph-এর বিন্দুগুলো হলো timeout ও permission-এর অভাব।](images/lambda/monitor.webp)

Time zone না বদলালে graph-এ UTC সময় দেখায়।

### ধাপ 11.2: আরও ভালো log লিখুন

এই version প্রতিটি ফলাফল তার field-সহ log করে, আর প্রতিটি নতুন order-এর মূল্য রেকর্ড করে।

::: python
নিজের computer-এ `python/orders.py` বদলে এটি দিন, আর zip file আবার বানান:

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
নিজের computer-এ `nodejs/orders.mjs` বদলে এটি দিন, আর zip file আবার বানান:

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

Metric-এর জন্য `process.stdout.write` ব্যবহার করা হয়েছে, কারণ JSON log চালু থাকলে `console.log` এটিকে আরেকটি JSON object-এর ভেতরে মুড়ে দিত, আর CloudWatch তা চিনতে পারত না।
:::

::: rust
Code-টি layer-এ নয়, আপনার library-তে আছে। `src/lib.rs` বদলে এটি দিন, তারপর `dva-lab-orders` আবার build ও upload করুন। ধাপ 11.3 বাদ দিতে পারেন।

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

Structured log-এর জন্য Rust-এর প্রচলিত library হলো `tracing`।
:::

### ধাপ 11.3: Layer-এর version 2 publish করুন

1. Lambda-তে **Layers**, তারপর `dva-lab-shared` খুলে **Publish layer version** বেছে নিন।
2. নতুন `layer.zip` upload করুন, একই architecture ও runtime বেছে নিন, তারপর **Publish** চাপুন।
3. `dva-lab-orders` খুলুন। **Layers**-এর নিচে **Edit** বেছে নিন, ARN-এর শেষের `:1` বদলে `:2` করুন, আর save করুন।

শুধু publish করলে কিছুই বদলায় না। Worker ও API এখনো version 1 ব্যবহার করছে, যতক্ষণ না সেগুলোও বদলান।

### ধাপ 11.4: JSON log চালু করুন

1. **Configuration**, তারপর **Monitoring and operations tools** খুলুন। **Logging configuration**-এ **Edit** বেছে নিন।
2. **JSON** বেছে নিন, দুটি level-ই **INFO** রাখুন, আর save করুন।

![INFO দিলে code না বদলেই debug message লুকানো থাকে।](images/lambda/log-json.webp)

### ধাপ 11.5: Tracing চালু করুন

1. IAM-এ ধাপ 7.2-এর মতো `dva-lab-role`-এ `AWSXRayDaemonWriteAccess` policy যোগ করুন।
2. **Monitoring and operations tools**-এ ফিরে **Additional monitoring tools**-এ **Edit** বেছে নিন।
3. **Lambda service traces**-এর নিচে **Enable**-এ টিক দিয়ে save করুন।

![Tracing সময়ের তথ্য AWS X-Ray-এ পাঠায়। বাকি দুটি বন্ধ রাখুন, কারণ সেগুলোতে খরচ বাড়তে পারে।](images/lambda/tracing.webp)

এবার **Test** tab-এ চারটি order চালান, প্রতিটিতে নতুন ID ও দাম দিন:

```json
{"orderId": "M1", "items": [{"priceCents": 1000, "quantity": 1}]}
```

### ধাপ 11.6: Log-এ খুঁজুন

1. CloudWatch-এ **Logs**, তারপর **Log Analytics** খুলুন। এর আগের নাম **Logs Insights**, আর পরীক্ষায় সেই নামই ব্যবহার হয়।
2. **Select log groups**-এ `/aws/lambda/dva-lab-orders` বেছে নিন।
3. `SOURCE` দিয়ে শুরু হওয়া প্রথম লাইনটি রেখে দিন। তার নিচের লাইনগুলোর জায়গায় আপনার ভাষার query দিন, আর **Run** চাপুন।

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

আপনি যে object log করেন, Node.js সেটিকে `message` নামের field-এর ভেতরে রাখে।
:::

::: rust
```sql
fields @timestamp, level, fields.message, fields.orderId, fields.totalCents
| filter fields.message = "order saved"
| sort @timestamp desc
```

Rust-এর `tracing` library আপনার মানগুলো `fields` নামের field-এর ভেতরে রাখে।
:::

![চারটি order পাওয়া গেছে, field-গুলো আলাদা column-এ। Text কেটে বের করতে হয়নি।](images/lambda/log-query.webp)

টাকার যোগফল চাইলে query-র শেষে একটি `stats` লাইন দিন, যেমন `| stats count(), sum(totalCents)`।

### ধাপ 11.7: নিজের metric দেখুন

CloudWatch-এ **Metrics**, তারপর **Classic metrics** খুলুন। **Custom namespaces**-এর নিচে **DvaLab**, তারপর **Service** বেছে নিয়ে `OrderValueCents`-এ টিক দিন। **Graphed metrics** tab-এ statistic **Sum** ও period **1 minute** করুন।

![এক মিনিটে 6,000 cent-এর তিনটি order, তারপর 4,000 cent-এর একটি।](images/lambda/metric.webp)

### ধাপ 11.8: একটি request অনুসরণ করুন

1. CloudWatch-এ **Application Signals (APM)**, তারপর **Traces** খুলুন।
2. List-এ সময়গুলো তুলনা করুন, আর সবচেয়ে ধীরটি খুলুন।

![সময়ের মাপে আঁকা একটি cold start। Function-এর নিজের 299 ms-এর আগে Init নিয়েছে 391 ms।](images/lambda/trace.webp)

DynamoDB call-কে আলাদা bar হিসেবে দেখতে হলে code-এ OpenTelemetry-র মতো একটি tracing library-ও লাগবে।

### ধাপ 11.9: একটি alarm তৈরি করুন

1. CloudWatch-এ **Alarms** খুলে **Create alarm**, তারপর **Select metric** বেছে নিন।
2. **Lambda**, তারপর **By Function Name** বেছে নিন। `dva-lab-orders` ও **Errors** লেখা সারিতে টিক দিয়ে **Select metric** চাপুন।
3. **Statistic** দিন **Sum**, আর **Period** দিন **1 minute**।
4. **Greater/Equal** বেছে নিন, আর threshold হিসেবে `1` লিখুন।
5. **Additional configuration** খুলে **Treat missing data as good** বেছে নিন। যে function চুপচাপ, সে সুস্থ।

![এক মিনিটে একটি error-ই যথেষ্ট। বিন্দু দেওয়া লাল রেখাটি threshold।](images/lambda/alarm-condition.webp)

6. **Next**, আবার **Next**, তারপর **Proceed without actions** বেছে নিন। আসল alarm একটি SNS topic দিয়ে কাউকে জানাত।
7. নাম দিন `dva-lab-errors`, **Next**, তারপর **Create alarm** চাপুন।

এবার function-এর **Test** tab-এ `{"fail": true}` কয়েকবার চালান, আর এক-দুই মিনিট অপেক্ষা করুন।

![In alarm। Error বন্ধ হওয়ার কয়েক মিনিট পরে এটি OK-তে ফেরে।](images/lambda/alarm-on.webp)

- [ ] আপনার query field ধরে order-গুলো খুঁজে পেয়েছে
- [ ] Trace-এ Init কোনটি, তা দেখাতে পারেন
- [ ] Alarm বেজেছে

> **পরীক্ষার সূত্র:** "find which service is slow" দেখলে X-Ray ভাবুন। "Count something in the logs without calling an API" দেখলে embedded metric format বা metric filter ভাবুন।

## লেভেল 12: Template থেকে আবার তৈরি করা

**লক্ষ্য:** পুরো system একটি file-এ লেখা, আর AWS-কে দিয়ে সেটি তৈরি ও নিরাপদে release করানো।

### Infrastructure as code

আপনি শত শত click করেছেন। Click review করা যায় না, হুবহু আবার করা যায় না, সব একসঙ্গে ফেরানোও যায় না। **Infrastructure as code**-এ আপনি কী চান তা একটি file-এ লেখা থাকে, আর AWS সেটি তৈরি করে।

- **AWS CloudFormation** একটি **template** পড়ে তার resource-গুলো একসঙ্গে তৈরি করে। এই দলটির নাম **stack**। Stack delete করলে resource-গুলোও delete হয়ে যায়।
- **AWS SAM** হলো serverless system-এর template লেখার ছোট উপায়। `Transform: AWS::Serverless-2016-10-31` লাইনটি CloudFormation-কে এটি বড় করে নিতে বলে।

| SAM template-এ যা থাকে | যা পাবেন |
| --- | --- |
| `AWS::Serverless::Function` | একটি function, আর তার নিজের role |
| `Policies: DynamoDBWritePolicy` | শুধু সেই একটি table-এ লেখার permission |
| `EventInvokeConfig` | লেভেল 6-এর retry ও destination |
| `AutoPublishAlias: live` | প্রতিবার code বদলালে নতুন version, আর সেটিকে দেখানো একটি alias |
| `DeploymentPreference` | একটি CodeDeploy release, যা আপনার হয়ে traffic সরায় |

`Canary10Percent5Minutes` 10% call নতুন version-এ পাঠায়, 5 মিনিট অপেক্ষা করে, তারপর বাকিটা পাঠায়। অপেক্ষার মধ্যে alarm বাজলে CodeDeploy সব আগের মতো করে দেয়।

### ধাপ 12.1: Template সেভ করুন

::: python
নিজের computer-এ `template.yaml` নামে এটি সেভ করুন। `InlineCode` এই ছোট function-কে template-এর ভেতরেই রাখে। বড় function আলাদা file-এ থাকে।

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
নিজের computer-এ `template.yaml` নামে এটি সেভ করুন। `InlineCode` এই ছোট function-কে template-এর ভেতরেই রাখে। বড় function আলাদা file-এ থাকে। Inline code ES module হতে পারে না, তাই এতে `require` আছে।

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
Rust inline হতে পারে না, তাই তার zip file S3-তে থাকতে হবে। আগে দুটি release-ই build করুন:

```bash
cd ~/dva-lambda-console
perl -pi -e 's/RELEASE: &str = "\w+"/RELEASE: &str = "one"/' src/bin/dva-lab-orders.rs
cargo lambda build --release --arm64 --output-format zip
cp target/lambda/dva-lab-orders/bootstrap.zip orders-one.zip
perl -pi -e 's/RELEASE: &str = "\w+"/RELEASE: &str = "two"/' src/bin/dva-lab-orders.rs
cargo lambda build --release --arm64 --output-format zip
cp target/lambda/dva-lab-orders/bootstrap.zip orders-two.zip
```

S3-তে Singapore-এ একটি bucket বানান, নাম `dva-lab-code-` ও তারপর কিছু এলোমেলো অক্ষর। **Block all public access** চালু রাখুন। `layer.zip`, `orders-one.zip` ও `orders-two.zip` upload করুন।

তারপর নিজের computer-এ `template.yaml` নামে এটি সেভ করুন:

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

### ধাপ 12.2: Stack তৈরি করুন

1. `CloudFormation` লিখে খুঁজে খুলুন, আর Region দেখে নিন। **Create stack** বেছে নিন। Menu খুললে **With new resources** বেছে নিন।
2. **Choose an existing template** রাখুন। **Upload a template file**, তারপর আপনার `template.yaml`, তারপর **Next** বেছে নিন।

![CloudFormation upload করা template S3-তে রাখে। প্রথমবার এটি cf-templates দিয়ে শুরু হওয়া নামের একটি bucket বানায়।](images/lambda/stack-upload.webp)

3. Stack-এর নাম দিন `dva-lab-sam`। Rust হলে **CodeBucket**-এ আপনার bucket-এর নামও লিখুন। **Next** চাপুন।
4. **Permissions** দেখুন। Default-এ console CloudFormation-এর জন্য এমন একটি role বানায়, যা আপনার account-এ প্রায় সবকিছু করতে পারে। দেখতে **Customize** বেছে নিন, তারপর default রাখতে **Cancel** চাপুন।

![শেখার account-এ এই default সময় বাঁচায়। কাজের জায়গায় এমন role বেছে নিন, যা শুধু template-এর দরকারি permission দেয়।](images/lambda/stack-permissions.webp)

**Stack delete করলেও এই role থেকে যায়**, তাই cleanup অংশে এর জন্য একটি ধাপ আছে।

5. শেষে নেমে তিনটি box পড়ুন। সেগুলো বলে যে এই template IAM role বানায় ও একটি transform ব্যবহার করে। টিক দিন, তারপর **Next**, তারপর **Submit** চাপুন।

![যে template পড়েননি, তার জন্য কখনো এগুলোতে টিক দেবেন না। একটি role আপনার পুরো account অন্যের হাতে তুলে দিতে পারে।](images/lambda/stack-roles.webp)

**Resources** tab খুলুন, আর সব complete না হওয়া পর্যন্ত refresh করুন। প্রায় 2 মিনিট লাগে।

![একটি ছোট file থেকে এগারোটি resource, যার মধ্যে দুটি role, একটি alias ও একটি CodeDeploy application আছে।](images/lambda/stack-created.webp)

List-এ **OrdersFunction** খুঁজে খুলুন। তার **Aliases** tab-এ গিয়ে `live` খুলুন, আর একটি order দিয়ে test করুন। উত্তরে থাকবে `"release": "one"`।

```json
{"orderId": "S1", "items": [{"priceCents": 2000, "quantity": 2}]}
```

### ধাপ 12.3: দ্বিতীয় release দিন, আর সেটি ভাঙুন

1. Release two প্রস্তুত করুন:

::: python
`template.yaml`-এ `RELEASE = "one"` বদলে `RELEASE = "two"` করুন, আর সেভ করুন।
:::

::: node
`template.yaml`-এ `RELEASE = "one"` বদলে `RELEASE = "two"` করুন, আর সেভ করুন।
:::

::: rust
File-এ কিছু বদলাতে হবে না। পরের ধাপে **CodeKey** বদলে `orders-two.zip` করবেন।
:::

2. Stack-এর page-এ **Update stack**, তারপর **Make a direct update** বেছে নিন। **Replace existing template** বেছে নিয়ে file-টি আবার upload করুন। একই ধাপগুলো পার হোন, আর **Submit** চাপার আগে **Changeset preview** পড়ুন: একটি নতুন version, আর alias-এ একটি পরিবর্তন।
3. `CodeDeploy` লিখে খুঁজুন, **Deployments** খুলুন, আর যেটি **In progress**, সেটি খুলুন। এটি আসতে প্রায় আধা মিনিট লাগে।

![Canary। পাঁচ মিনিট ধরে প্রতি দশটি call-এর একটি release two-তে যায়।](images/lambda/canary.webp)

4. অপেক্ষার মধ্যে `live` alias-এ এই event দিয়ে test করুন। এতে কোনো item নেই:

```json
{"orderId": "S2"}
```

CodeDeploy-তে ফিরে এক-দুই মিনিট অপেক্ষা করুন।

![একটি error-এই alarm বেজেছে। CodeDeploy release থামিয়ে সবাইকে release one-এ ফিরিয়ে দিয়েছে।](images/lambda/rolled-back.webp)

কাউকে কিছু লক্ষ করতে, সিদ্ধান্ত নিতে বা লিখতে হয়নি। CloudFormation-ও তার পরিবর্তন ফিরিয়ে নেয়, আর stack-এ `UPDATE_ROLLBACK_COMPLETE` দেখায়। Alarm-টি পুরো alias-এর ওপর নজর রাখে, তাই **পুরোনো** version-এ error হলেও release থেমে যায়। এই ল্যাব test করার সময় ঠিক তা-ই হয়েছিল: খারাপ call-টি গিয়েছিল version 1-এ।

### ধাপ 12.4: আবার release করুন

**Alarm OK না হওয়া পর্যন্ত অপেক্ষা করুন**, এতে 5 থেকে 10 মিনিট লাগতে পারে। Alarm বাজতে থাকলে CodeDeploy কোনো release শুরু করে না। এই ল্যাব test করার সময় বেশি আগে পাঠানো একটি update এক মিনিটের মধ্যেই থেমে গিয়েছিল।

তারপর একইভাবে stack আবার update করুন, আর এবার শুধু ভালো order পাঠান। প্রায় 6 মিনিট পরে traffic 100% হবে, stack-এ `UPDATE_COMPLETE` দেখাবে, আর `live`-এর প্রতিটি call-এ থাকবে `"release": "two"`।

- [ ] একটি file থেকে পুরো system তৈরি হয়েছে
- [ ] একটি release-কে নিজে থেকে ফিরে যেতে, আর পরেরটিকে শেষ হতে দেখেছেন

> **পরীক্ষার সূত্র:** `Canary` দুই ধাপে traffic সরায়, `Linear` সমান ধাপে, আর `AllAtOnce` সঙ্গে সঙ্গে। একই template দিয়ে হুবহু একরকম test ও production copy বানানো যায়।

## কিছু ঠিকমতো না চললে

| যা দেখছেন | সম্ভাব্য কারণ | যা করবেন |
| --- | --- | --- |
| Function বা table উধাও | আপনি অন্য Region-এ আছেন | Region menu থেকে Singapore বেছে নিন |
| Test-এ এখনো পুরোনো code চলছে | পরিবর্তন deploy হয়নি, বা আপনি একটি version বা alias test করছেন | `Undeployed` আছে কি না দেখুন, আর ওপরের path দেখুন |
| Test-এ succeeded লেখা, কিন্তু response নেই | Invocation type এখনো **Asynchronous** | Test tab-এ **Synchronous** বেছে নিন |
| Function-এর role `PowerUserRole` | তৈরির সময় **Custom execution role** বন্ধ ছিল | Configuration, General configuration, Edit-এ গিয়ে `dva-lab-role` বেছে নিন |
| `Unable to import module` বা `Cannot find module` | File-এর নাম ও handler মেলে না, বা layer নেই, বা layer-এর folder ভুল | File-টি **Handler**-এর সঙ্গে মেলান, তারপর layer-এর zip file দেখুন |
| `the pricing layer is missing` | Rust function-এ layer নেই, বা `pricing.json` zip-এর একদম ওপরে নেই | Layer যোগ করুন, আর zip আবার বানান |
| `exec format error` | Rust program ভুল processor-এর জন্য build হয়েছে | `--arm64` দিয়ে build করুন, আর function `arm64` কি না দেখুন |
| `TABLE_NAME` উল্লেখ করা error | Environment variable নেই | Configuration, Environment variables-এ যোগ করুন |
| `AccessDeniedException` | Role-এ কোনো action বা resource নেই, বা ARN-এ account বা Region ভুল | Error message থেকে দুটিই policy-তে copy করুন |
| `dva-lab-failures`-এ কিছু আসছে না | Retry শেষ হয়নি, বা `send-failures` policy ভুল | আরও এক মিনিট অপেক্ষা করুন, তারপর policy-তে queue-র ARN দেখুন |
| Message ভুল queue-তে গেছে | SQS-এর page-এ আগে খোলা queue-ই রয়ে গেছে | Page-টি reload করুন, আর ওপরের নাম দেখুন |
| `Rate Exceeded` | Function throttle করা আছে | ধাপ 10.2 ফিরিয়ে নিন, বা account-এর concurrency দেখুন |
| প্রথম version 1 নয়, 3 | আগে একই নামের একটি function ছিল | কোনো সমস্যা নেই। নিজের number-গুলো ব্যবহার করুন। |
| Stack-এ `ROLLBACK` দেখাচ্ছে | কোনো resource fail করেছে, বা alarm বেজেছে | **Events** খুলে সবচেয়ে পুরোনো failure আগে পড়ুন |
| Release শুরু হতেই থেমে যাচ্ছে | আগের error-এর জন্য alarm এখনো চালু | **OK** হওয়া পর্যন্ত অপেক্ষা করে আবার update করুন |

## Clean up

শুধু এই ল্যাবে তৈরি জিনিস delete করুন। নিশ্চিত করার আগে প্রতিটি box-এর নাম পড়ুন, কারণ delete করলে আর ফেরানো যায় না। এই ক্রমে করুন।

1. **Stack:** CloudFormation-এ `dva-lab-sam` খুলে **Delete stack** বেছে নিন। চলে যাওয়া পর্যন্ত অপেক্ষা করুন। Template যা বানিয়েছে, এতে সবই delete হয়ে যায়।
2. **Alarm:** CloudWatch-এ **Alarms** খুলুন, `dva-lab-errors`-এ টিক দিন, তারপর **Actions**, **Delete** বেছে নিন।
3. **Trigger:** Lambda-তে `dva-lab-worker`, তারপর **Configuration**, **Triggers** খুলুন। Trigger-এ টিক দিয়ে **Delete** চাপুন। Function-এর সঙ্গে এটি সব সময় delete হয় না।
4. **Function:** `dva-lab-orders`, `dva-lab-worker` ও `dva-lab-api` delete করুন। প্রতিটির জন্য **Actions**, তারপর **Delete function** বেছে নিন। Version, alias ও address সঙ্গে delete হয়ে যায়।
5. **Layer:** **Layers**-এ `dva-lab-shared` খুলে **Delete layer** বেছে নিন। এতে সব version delete হয়ে যায়। শুধু version-গুলো delete করলে খালি layer-টি list-এ থেকে যায়।
6. **Queue:** SQS-এ `dva-lab-failures`, `dva-lab-jobs` ও `dva-lab-jobs-dlq` delete করুন।
7. **Table:** DynamoDB-তে **Tables** বেছে নিন, `dva-lab-orders`-এ টিক দিয়ে **Delete** চাপুন। Backup লাগবে না।
8. **Log:** CloudWatch-এ log group-গুলো খুলে `dva-lab` খুঁজুন। প্রতিটি delete করুন, `dva-lab-sam`-এরটিও। Function delete করলে তার log delete হয় না।
9. **Role:** IAM-এ **Roles** থেকে `dva-lab-role` খুলে **Delete** চাপুন। Inline policy-গুলো সঙ্গে delete হয়ে যায়। তারপর `CloudFormationRoleManager-ap-southeast-1-stack` খুঁজুন। এটি আপনার ল্যাবের দিনেই তৈরি হয়ে থাকলে, আর এই Region-এ অন্য কোনো stack না থাকলে, এটিও delete করুন।
10. **Bucket:** S3-তে `cf-templates` দিয়ে শুরু হওয়া নামের bucket খুঁজুন। এই ল্যাব এটি বানিয়ে থাকলে, আর CloudFormation অন্য কাজে ব্যবহার না করলে, খালি করে delete করে দিন।

আপনার metric delete করা যায় না। নতুন data না এলে এর খরচ নেই, আর এটি নিজে থেকেই মেয়াদ শেষ করে। Trace-এর মেয়াদ 30 দিন।

> **Custom execution role ছাড়া কোনো function বানিয়েছিলেন?** তাহলে IAM-এ নতুন একটি `PowerUserRole`-ও থাকতে পারে। Delete করার আগে তার তৈরির তারিখ দেখুন, আর নিশ্চিত হোন যে অন্য কিছু সেটি ব্যবহার করছে না।

::: python
নিজের computer থেকে `layer.zip`, `template.yaml` ও `python` folder-ও delete করতে পারেন।
:::

::: node
নিজের computer থেকে `layer.zip`, `template.yaml` ও `nodejs` folder-ও delete করতে পারেন।
:::

::: rust
S3-তে আপনার `dva-lab-code-` bucket-টিও খালি করে delete করুন। তারপর home folder-এর `dva-lambda-console` folder delete করতে পারেন।
:::

- [ ] `dva-lab` নামের কোনো stack, alarm, function, layer, queue, table, log group বা role বাকি নেই
- [ ] এক দিন পরে billing page দেখেছেন

## Flashcards

- Lambda-র code editor-এ **Undeployed** মানে কী? :: আপনি code বদলেছেন, কিন্তু function এখনো পুরোনোটিই চালাচ্ছে।
- Function তৈরির সময় **Custom execution role** কেন চালু করবেন? :: যাতে নিজে একটি সীমিত role বেছে নিতে পারেন, স্বয়ংক্রিয় role-এর ক্ষমতা অনেক বেশি হতে পারে।
- Role-এর কোন অংশ বলে কে সেটি assume করতে পারবে? :: Trust policy।
- Log-এর কোন লাইন cold start প্রমাণ করে? :: `Init Duration` থাকা `REPORT` লাইন।
- Lambda-র default ও সর্বোচ্চ timeout কত? :: 3 সেকেন্ড ও 30 মিনিট।
- `AccessDeniedException` message কোন তিনটি জিনিসের নাম বলে? :: Role, action ও resource।
- একটি function-এ কতগুলো layer থাকতে পারে, আর সেগুলো কোথায় খোলা হয়? :: সর্বোচ্চ 5টি, `/opt` folder-এ।
- **Asynchronous** test-এর পরে সবুজ box মানে কী? :: Lambda event-টি নিয়েছে। Code তবু fail করতে পারে।
- Failed asynchronous event Lambda কতবার retry করে? :: Default-এ আরও দুবার, 1 মিনিট ও তারপর 2 মিনিট পরে।
- Dead-letter queue-র চেয়ে destination কেন ভালো? :: এর record-এ event-এর সঙ্গে error-ও থাকে, আর এটি সফলতার খবরও দিতে পারে।
- **Report batch item failures** কী করে? :: শুধু failed message-গুলো queue-তে ফেরে, আর ভালোগুলো delete হয়ে যায়।
- Lambda trigger-এর জন্য AWS কত visibility timeout দিতে বলে? :: Function-এর timeout-এর অন্তত 6 গুণ।
- Function URL-এ `AWS_IAM` auth type-এর জন্য কী লাগে? :: Permission আছে এমন AWS credential দিয়ে sign করা request।
- একটি alias কতগুলো version-কে দেখাতে পারে? :: সর্বোচ্চ দুটি, আর দুটিই published হতে হবে।
- **Throttle** button কী বদলায়? :: Function-এর reserved concurrency 0 করে দেয়।
- কোন concurrency cold start ঠেকায়? :: Provisioned concurrency। Reserved concurrency ঠেকায় না।
- Embedded metric format কী? :: একটি বিশেষ JSON log লাইন, যা CloudWatch metric বানিয়ে নেয়।
- নতুন function-এর log কত দিন থাকে? :: চিরকাল, যতক্ষণ না আপনি retention period দেন বা delete করে ফেলেন।
- Role বেছে না নিলে console CloudFormation-এর জন্য কী বানাতে পারে? :: খুব বেশি ক্ষমতার একটি role, যা stack delete করার পরেও থেকে যায়।
- `Canary10Percent5Minutes` কী করে? :: 10% traffic নতুন version-এ পাঠায়, 5 মিনিট অপেক্ষা করে, তারপর বাকিটা পাঠায়।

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
- C. `AWSLambdaBasicExecutionRole` এবং ওই table-এ `dynamodb:PutItem`-এর permission দেওয়া একটি policy-সহ role ব্যবহার করা
- D. Policy-টির জায়গায় `AmazonDynamoDBFullAccess` দেওয়া

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Basic policy log-এর কাজ মেটায়, আর দ্বিতীয় policy একটি table-এ একটি action-এর permission দেয়। Encryption role-এর ক্ষমতা কমায় না। Access key দীর্ঘমেয়াদি secret, আর function-এর সব সময় নিজের role ব্যবহার করা উচিত। DynamoDB-র full access-এ সব table ও সব action থাকে, অথচ log-এর permission থাকে না।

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

হঠাৎ একটি function-এর প্রতিটি call `TooManyRequestsException` দিয়ে fail করছে। একই account ও Region-এর অন্য function-গুলো স্বাভাবিক চলছে। Function-টির log group-এ নতুন কিছু নেই।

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
