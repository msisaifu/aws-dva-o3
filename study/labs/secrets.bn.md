# Secret ও logging ল্যাব: শূন্য থেকে অ্যাডভান্সড

**Domains:** Security, Troubleshooting and Optimization, Development with AWS Services

এই ল্যাবে আপনি একটি ছোট payment function হাতে পান, যার code-এর ভেতরেই একটি key আছে। ধাপে ধাপে key-টিকে নিরাপদ জায়গায় সরাবেন, ফাঁস হয়ে গেছে ধরে নিয়ে বদলাবেন, তারপর function-এর log-কে এমন করবেন, যাতে দরকারের সময় তা আপনাকে জাগায়, কিন্তু কাউকে গ্রাহকের email address না জানায়। Code আছে **Python, Node.js ও Rust**-এ, আপনার পছন্দেরটি বেছে নিন।

```flow
**লেভেল 1 থেকে 2:** code-এর ভেতরে key, আর environment variable কেন সিন্দুক নয়
**লেভেল 3 থেকে 5:** Parameter Store, Secrets Manager, ও ফাঁস হওয়া key
**লেভেল 6 থেকে 8:** খোঁজা যায় এমন log, একটি alarm, আর ঢেকে রাখা ব্যক্তিগত data
**লেভেল 9:** সবকিছু একটি template-এ
```

## Objectives

- [ ] Package, Git history ও function-এর configuration থেকে একটি secret খুঁজে বের করা
- [ ] Parameter Store-এর hierarchy-তে setting রাখা, এবং একটি role-কে একটি শাখায় সীমিত করা
- [ ] Secrets Manager থেকে key পড়া, এবং cache করা
- [ ] Key ফাঁস হলে সঠিক ক্রমে ব্যবস্থা নেওয়া
- [ ] Request ID-সহ structured log লেখা, এবং field ধরে খোঁজা
- [ ] Log line থেকে metric ও alarm বানানো
- [ ] CloudWatch Logs-এ ব্যক্তিগত data mask করা

## লেভেল 0: প্রস্তুতি

### যা যা লাগবে

- শেখার জন্য আলাদা একটি AWS account। যে account-এ আসল system চলে, সেটি কখনো নয়।
- এমন একটি IAM identity, যা Lambda, IAM role, Secrets Manager, Parameter Store, CloudWatch ও log পরিচালনা করতে পারে, এবং CloudTrail পড়তে পারে। Root user ব্যবহার করবেন না।
- AWS CLI version 2, `git`, `zip`, `unzip`, এবং bash বা zsh চলে এমন terminal। Windows-এ WSL ব্যবহার করুন।
- শুধু লেভেল 9-এর জন্য [AWS SAM CLI](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html)

> যেকোনো code block-এর ওপরের ট্যাব থেকে **আপনার ভাষা বেছে নিন**: Python, Node.js বা Rust। Code বদলাবে, কিন্তু AWS command একই থাকবে। শেষ পর্যন্ত একটি ভাষাতেই থাকুন।

::: python
আর কিছু install করতে হবে না। Lambda runtime-এ Python-এর AWS SDK `boto3` আগে থেকেই আছে।
:::

::: node
আর কিছু install করতে হবে না। Lambda runtime-এ AWS SDK for JavaScript version 3 আগে থেকেই আছে।
:::

::: rust
[Rust](https://www.rust-lang.org/tools/install) এবং [Cargo Lambda](https://www.cargo-lambda.info/guide/installation.html) install করুন। `cargo lambda --version` চালিয়ে দুটিই যাচাই করুন।
:::

> **খরচ:** একটি secret-এর খরচ মাসে US$0.40, আর তা শুধু যতদিন secret-টি থাকে। তাই একদিনে লাগে প্রায় এক US cent। Standard parameter-এর বাড়তি খরচ নেই। একটি alarm, একটি metric ও কয়েকটি log line-এ বড়জোর কয়েক cent লাগে, আর সাধারণত তা free tier-এ পড়ে। Data protection যত gigabyte scan করে, তার জন্য অল্প খরচ নেয়।

### ধাপ 0.1: একটি folder ও একটি settings file তৈরি করুন

```bash
mkdir -p ~/dva-secrets-lab
cd ~/dva-secrets-lab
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

কোন identity ব্যবহার করছেন, দেখে নিন:

```bash
aws sts get-caller-identity
```

ARN-এর শেষে `:root` থাকলে থামুন এবং অন্য identity ব্যবহার করুন।

> **প্রতিবার নতুন terminal খুললে** `cd ~/dva-secrets-lab`, তারপর `source lab.env` চালান।

- [ ] Command-টি প্রত্যাশিত account ও identity দেখাচ্ছে

## লেভেল 1: ভুলটি

**লক্ষ্য:** code-এর ভেতরের key কত সহজে বাইরে চলে যায়, তা দেখা।

একটি payment provider আপনাকে একটি API key দিয়েছে। প্রতিটি request সেটি দিয়ে sign করতে হয়, যাতে provider জানতে পারে কে চাইছে। Function-টির প্রথম version source code-এ রাখা key দিয়ে কাজটি করে।

### ধাপ 1.1: Function লিখুন

::: python
এটি `pay.py` নামে সেভ করুন:

```python
import hashlib
import hmac

API_KEY = "demo-key-1111-2222-3333"


def handler(event, context):
    text = f"{event['orderId']}:{event['amount']}"
    signature = hmac.new(API_KEY.encode(), text.encode(), hashlib.sha256).hexdigest()
    return {"orderId": event["orderId"], "signature": signature[:12]}
```

এটি `build.sh` নামে সেভ করুন:

```bash
#!/bin/bash
set -e
rm -rf dist
mkdir dist
for file in *.py; do zip -q "dist/${file%.py}.zip" "$file"; done
```
:::

::: node
এটি `pay.mjs` নামে সেভ করুন:

```javascript
import { createHmac } from "node:crypto";

const API_KEY = "demo-key-1111-2222-3333";

export const handler = async ({ orderId, amount }) => {
  const signature = createHmac("sha256", API_KEY).update(`${orderId}:${amount}`).digest("hex");
  return { orderId, signature: signature.slice(0, 12) };
};
```

এটি `build.sh` নামে সেভ করুন:

```bash
#!/bin/bash
set -e
rm -rf dist
mkdir dist
for file in *.mjs; do zip -q "dist/${file%.mjs}.zip" "$file"; done
```
:::

::: rust
এটি `Cargo.toml` নামে সেভ করুন:

```toml
[package]
name = "dva-secrets-lab"
version = "0.1.0"
edition = "2024"

[dependencies]
aws-config = "1"
aws-sdk-secretsmanager = "1"
aws-sdk-ssm = "1"
hmac = "0.12"
lambda_runtime = "1"
serde_json = "1"
sha2 = "0.10"
tokio = { version = "1", features = ["macros", "sync"] }
```

এটি `src/bin/pay.rs` নামে সেভ করুন:

```rust
use hmac::{Hmac, Mac};
use lambda_runtime::{Error, LambdaEvent, run, service_fn};
use serde_json::{Value, json};
use sha2::Sha256;

const API_KEY: &str = "demo-key-1111-2222-3333";

async fn handler(event: LambdaEvent<Value>) -> Result<Value, Error> {
    let api_key = API_KEY;
    let order = event.payload["orderId"].as_str().ok_or("no orderId")?;
    let text = format!("{order}:{}", event.payload["amount"]);
    let mut mac = Hmac::<Sha256>::new_from_slice(api_key.as_bytes())?;
    mac.update(text.as_bytes());
    let signature = format!("{:x}", mac.finalize().into_bytes());
    Ok(json!({ "orderId": order, "signature": &signature[..12] }))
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
for file in src/bin/*.rs; do
  name=$(basename "$file" .rs)
  cp "target/lambda/$name/bootstrap.zip" "dist/$name.zip"
done
```

প্রথম build-এ কয়েক মিনিট লাগে, পরেরগুলো দ্রুত হয়। Cargo সতর্ক করতে পারে যে কয়েকটি dependency এখনো ব্যবহার হয়নি। লেভেল 4-এ সেগুলো লাগবে।
:::

Function-টি signature-এর শুধু প্রথম 12 অক্ষর ফেরত দেয়। Key বদলেছে কি না দেখার জন্য এটুকুই যথেষ্ট, আর এতে কিছু ফাঁসও হয় না।

### ধাপ 1.2: তৈরি করুন

এই তিনটি script প্রতিটি লেভেলে টাইপ করার কাজ কমায়। প্রথমটি একটি function ও তার role তৈরি করে। দ্বিতীয়টি code বদলায়, আর দিলে environment variable-ও বদলায়। তৃতীয়টি function-টিকে call করে।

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

এটি `update-function.sh` নামে সেভ করুন:

```bash
#!/bin/bash
file=${1//-/_}
aws lambda update-function-code --function-name "dva-lab-$1" \
  --zip-file "fileb://dist/$file.zip" --query LastUpdateStatus
aws lambda wait function-updated-v2 --function-name "dva-lab-$1"
[ -z "$2" ] && exit
aws lambda update-function-configuration --function-name "dva-lab-$1" \
  --environment "Variables={$2}" --query LastUpdateStatus
aws lambda wait function-updated-v2 --function-name "dva-lab-$1"
```

এটি `call.sh` নামে সেভ করুন:

```bash
#!/bin/bash
aws lambda invoke --function-name "dva-lab-$1" --payload "$2" \
  --cli-binary-format raw-in-base64-out reply.json > /dev/null && cat reply.json && echo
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

Code package করুন:

```bash
chmod +x build.sh create-function.sh update-function.sh call.sh
./build.sh
```

Function তৈরি করুন:

```bash
./create-function.sh pay "STAGE=dev"
```

এটি call করুন:

```bash
./call.sh pay '{"orderId": "42", "amount": 40}'
```

### ধাপ 1.3: Key-টি আবার খুঁজে বের করুন

যে কেউ package নামাতে পারলে key-টিও পেয়ে যায়:

```bash
unzip -p dist/pay.zip | grep -a -o "demo-key-[0-9-]*" | sort -u
```

Compile করা program-ও এটি লুকায় না। একই command Rust binary-তেও key-টি খুঁজে পায়।

এবার বেশিরভাগ মানুষ প্রথমে যা করে, তা-ই করুন: line-টি মুছে আবার commit করুন। এটি হবে আলাদা একটি ছোট repository-তে:

Repository তৈরি করুন, আর key-টি commit করুন:

```bash
git init -q leak-demo
echo 'API_KEY = "demo-key-1111-2222-3333"' > leak-demo/settings.txt
git -C leak-demo add settings.txt
git -C leak-demo -c user.name=lab -c user.email=lab@example.com commit -q -m "Add settings"
```

Key-টি সরিয়ে আবার commit করুন:

```bash
echo 'API_KEY = "see Secrets Manager"' > leak-demo/settings.txt
git -C leak-demo -c user.name=lab -c user.email=lab@example.com commit -q -a -m "Remove the key"
```

History-তে key-টি খুঁজুন:

```bash
git -C leak-demo log -p -S demo-key --format="commit: %s" | grep -E "^commit|demo-key"
```

Key-টি file-এ আর নেই, কিন্তু দুটি commit-এই রয়ে গেছে। যারা repository clone করেছে, সবার কাছেই আছে।

- [ ] Package ও history, দুই জায়গাতেই key খুঁজে পেয়েছেন
- [ ] "Line মুছে দেওয়া" কেন যথেষ্ট নয়, বলতে পারেন

> **পরীক্ষার জন্য:** commit হয়ে যাওয়া key-কে ফাঁস হওয়া ধরতে হবে। **আগে revoke বা rotate করুন**, code পরে পরিষ্কার করুন।

## লেভেল 2: Environment variable সিন্দুক নয়

**লক্ষ্য:** function-এর configuration কে পড়তে পারে, তা দেখা।

::: python
```bash
perl -pi -e 's|^API_KEY = .*|import os\n\nAPI_KEY = os.environ["API_KEY"]|' pay.py
```
:::

::: node
```bash
perl -pi -e 's|^const API_KEY = .*|const { API_KEY } = process.env;|' pay.mjs
```
:::

::: rust
```bash
perl -ni -e 'print unless /^const API_KEY/' src/bin/pay.rs
perl -pi -e 's|= API_KEY;|= std::env::var("API_KEY")?;|' src/bin/pay.rs
```
:::

Code package করুন:

```bash
./build.sh
```

Function update করুন, আর key-টি variable হিসেবে দিন:

```bash
./update-function.sh pay "API_KEY=demo-key-1111-2222-3333"
```

এটি call করুন:

```bash
./call.sh pay '{"orderId": "42", "amount": 40}'
```

Package-এ key-টি খুঁজুন:

```bash
unzip -p dist/pay.zip | grep -a -c "demo-key"
```

Function-এর configuration দেখুন:

```bash
aws lambda get-function-configuration --function-name dva-lab-pay \
  --query Environment.Variables
```

Package এখন পরিষ্কার: `grep` গুনে 0 পায়। কিন্তু শেষ command key-টি দেখিয়ে দেয়। Lambda environment variable-কে **at rest** encrypt করে, আর যারা `GetFunctionConfiguration` call করতে পারে, সবার জন্য decrypt করে দেয়। অনেক read-only role-ই তা পারে। **Customer managed key** হলে তাদের সেই key ব্যবহারের অনুমতিও লাগত।

নাম ও address-এর জন্য environment variable ঠিক আছে। Secret-এর ক্ষেত্রে শুধু **কোথায় পাওয়া যাবে**, সেটুকু রাখুন।

- [ ] Signature আগের মতোই, কারণ key একই
- [ ] আপনি function না হয়েও key-টি পড়তে পেরেছেন

## লেভেল 3: Parameter Store-এ setting

**লক্ষ্য:** setting-গুলো code-এর বাইরে রাখা, প্রতিটি environment-এর জন্য একটি শাখা।

`dev`-এর জন্য চারটি আর `prod`-এর জন্য চারটি setting তৈরি করুন:

```bash
for stage in dev prod; do
  aws ssm put-parameter --name "/dva-lab/pay/$stage/currency" --type String \
    --value AUD --query Version
  aws ssm put-parameter --name "/dva-lab/pay/$stage/max-amount" --type String \
    --value 500 --query Version
  aws ssm put-parameter --name "/dva-lab/pay/$stage/debug" --type String \
    --value off --query Version
  aws ssm put-parameter --name "/dva-lab/pay/$stage/support-code" --type SecureString \
    --value "code-for-$stage" --query Version
done
```

`dev` branch পড়ুন:

```bash
aws ssm get-parameters-by-path --path /dva-lab/pay/dev \
  --query "Parameters[].[Name, Type, Value]" --output text
```

এর encrypted value-টি decrypt করে পড়ুন:

```bash
aws ssm get-parameters-by-path --path /dva-lab/pay/dev --with-decryption \
  --query "Parameters[?Type=='SecureString'].Value" --output text
```

- নামগুলো একটি **hierarchy** তৈরি করে। একটি request-ই পুরো শাখা পড়ে।
- `SecureString` encrypted অবস্থায় রাখা হয়, আর `--with-decryption` না দিলে encrypted অবস্থাতেই ফেরত আসে। এখানে এটি AWS managed key `aws/ssm` ব্যবহার করে।
- `GetParametersByPath` প্রতি request-এ **সর্বোচ্চ 10টি** parameter দেয়, আর আরও থাকলে একটি `NextToken`। CLI নিজেই সেটি ধরে এগোয়, আর লেভেল 4-এর code একটি **paginator** ব্যবহার করে। `--recursive` না দিলে এটি একটি স্তরই পড়ে।

| | Parameter Store, standard | Parameter Store, advanced | Secrets Manager |
| --- | --- | --- | --- |
| সবচেয়ে বড় মান | 4 KB | 8 KB | 64 KB |
| বাড়তি খরচ | নেই | প্রতিটি parameter-এর জন্য | প্রতিটি secret ও request-এর জন্য |
| Automatic rotation | না | না | হ্যাঁ |
| যার জন্য ভালো | Setting | বড় setting, মেয়াদের তারিখ | যে password ও key বদলায় |

- [ ] একই parameter decryption-সহ ও ছাড়া দেখেছেন

## লেভেল 4: Secrets Manager-এ key

**লক্ষ্য:** function চলার সময় তার setting ও key পড়বে, আর কিছু নয়।

### ধাপ 4.1: Key-টি রাখুন

```bash
SECRET_ARN=$(aws secretsmanager create-secret --name dva-lab/payment \
  --secret-string '{"apiKey": "demo-key-1111-2222-3333"}' --query ARN --output text)
echo "export SECRET_ARN=$SECRET_ARN" >> lab.env
source lab.env
```

বাস্তবে command-এর ভেতরে secret টাইপ করবেন না, কারণ shell সেটি মনে রাখে। একটি file-এ রেখে `--secret-string file://…` দিন, তারপর file-টি মুছুন, অথবা console-এ paste করুন।

### ধাপ 4.2: আসল function-টি লিখুন

এই version দুটিই পড়ে, কিছুক্ষণ মনে রাখে, input যাচাই করে, আর structured log লেখে। লেভেল 5 থেকে 8-এ এর সবই কাজে লাগবে।

::: python
এটি `pay.py` নামে সেভ করুন:

```python
import hashlib
import hmac
import json
import os
import re
import time

import boto3

ssm = boto3.client("ssm")
secrets = boto3.client("secretsmanager")
cache = {"until": 0}


def load():
    if time.monotonic() >= cache["until"]:
        pages = ssm.get_paginator("get_parameters_by_path").paginate(
            Path=os.environ["SETTINGS_PATH"], WithDecryption=True)
        found = [parameter for page in pages for parameter in page["Parameters"]]
        secret = secrets.get_secret_value(SecretId=os.environ["SECRET_ID"])
        cache["settings"] = {p["Name"].rsplit("/", 1)[1]: p["Value"] for p in found}
        cache["key"] = json.loads(secret["SecretString"])["apiKey"]
        cache["until"] = time.monotonic() + int(os.environ["CACHE_SECONDS"])
    return cache["settings"], cache["key"]


def handler(event, context):
    def log(level, **fields):
        print(json.dumps({"level": level, "requestId": context.aws_request_id, **fields}))

    settings, key = load()
    if settings["debug"] == "on":
        log("DEBUG", event=event)
    order, amount = event.get("orderId"), event.get("amount")
    problem = None
    if not isinstance(order, str) or not re.fullmatch(r"[0-9]{1,10}", order):
        problem = "InvalidOrderId"
    elif type(amount) is not int or not 0 < amount <= int(settings["max-amount"]):
        problem = "InvalidAmount"
    if problem:
        log("ERROR", action="pay", error=problem)
        return {"problem": problem, "requestId": context.aws_request_id}
    signature = hmac.new(key.encode(), f"{order}:{amount}".encode(), hashlib.sha256).hexdigest()
    log("INFO", action="pay", orderId=order)
    return {"orderId": order, "currency": settings["currency"], "signature": signature[:12]}
```
:::

::: node
এটি `pay.mjs` নামে সেভ করুন:

```javascript
import { createHmac } from "node:crypto";
import { GetSecretValueCommand, SecretsManagerClient } from "@aws-sdk/client-secrets-manager";
import { paginateGetParametersByPath, SSMClient } from "@aws-sdk/client-ssm";

const { CACHE_SECONDS, SECRET_ID, SETTINGS_PATH } = process.env;
const ssm = new SSMClient();
const secrets = new SecretsManagerClient();
let cache = { until: 0 };

const load = async () => {
  if (Date.now() >= cache.until) {
    const settings = {};
    const query = { Path: SETTINGS_PATH, WithDecryption: true };
    for await (const page of paginateGetParametersByPath({ client: ssm }, query)) {
      for (const { Name, Value } of page.Parameters) settings[Name.split("/").at(-1)] = Value;
    }
    const { SecretString } = await secrets.send(new GetSecretValueCommand({ SecretId: SECRET_ID }));
    cache = {
      settings,
      key: JSON.parse(SecretString).apiKey,
      until: Date.now() + Number(CACHE_SECONDS) * 1000,
    };
  }
  return cache;
};

export const handler = async (event, { awsRequestId: requestId }) => {
  const log = (level, fields) => process.stdout.write(`${JSON.stringify({ level, requestId, ...fields })}\n`);

  const { settings, key } = await load();
  if (settings.debug === "on") log("DEBUG", { event });
  const { orderId, amount } = event;
  let problem;
  if (typeof orderId !== "string" || !/^[0-9]{1,10}$/.test(orderId)) problem = "InvalidOrderId";
  else if (!Number.isInteger(amount) || amount <= 0 || amount > Number(settings["max-amount"])) problem = "InvalidAmount";
  if (problem) {
    log("ERROR", { action: "pay", error: problem });
    return { problem, requestId };
  }
  const signature = createHmac("sha256", key).update(`${orderId}:${amount}`).digest("hex");
  log("INFO", { action: "pay", orderId });
  return { orderId, currency: settings.currency, signature: signature.slice(0, 12) };
};
```

`console.log` প্রতিটি line-এর সামনে সময় ও request ID বসায়, ফলে line-টি আর JSON থাকে না। `process.stdout.write` line-টিকে যেমন আছে তেমনই রাখে। অন্য উপায় হলো Lambda-র JSON log format, যা আপনার object-কে নিজের একটি object-এর ভেতরে রাখে।
:::

::: rust
এটি `src/bin/pay.rs` নামে সেভ করুন:

```rust
use std::collections::HashMap;
use std::env;
use std::time::{Duration, Instant};

use aws_config::BehaviorVersion;
use aws_sdk_ssm::error::DisplayErrorContext;
use hmac::{Hmac, Mac};
use lambda_runtime::{Error, LambdaEvent, run, service_fn};
use serde_json::{Value, json};
use sha2::Sha256;
use tokio::sync::Mutex;

#[derive(Clone)]
struct Config {
    settings: HashMap<String, String>,
    key: String,
    until: Instant,
}

struct App {
    ssm: aws_sdk_ssm::Client,
    secrets: aws_sdk_secretsmanager::Client,
    cache: Mutex<Option<Config>>,
}

/// SDK errors print only "service error" unless you ask for the details.
fn details(error: impl std::error::Error) -> String {
    DisplayErrorContext(error).to_string()
}

impl App {
    async fn load(&self) -> Result<Config, Error> {
        let mut cache = self.cache.lock().await;
        if let Some(config) = cache.as_ref().filter(|config| Instant::now() < config.until) {
            return Ok(config.clone());
        }
        let path = env::var("SETTINGS_PATH")?;
        let request = self.ssm.get_parameters_by_path().path(path).with_decryption(true);
        let mut settings = HashMap::new();
        let mut pages = request.into_paginator().send();
        while let Some(page) = pages.next().await {
            for parameter in page.map_err(details)?.parameters() {
                let name = parameter.name().and_then(|name| name.rsplit('/').next());
                if let (Some(name), Some(value)) = (name, parameter.value()) {
                    settings.insert(name.to_string(), value.to_string());
                }
            }
        }
        let request = self.secrets.get_secret_value().secret_id(env::var("SECRET_ID")?);
        let reply = request.send().await.map_err(details)?;
        let secret: Value = serde_json::from_str(reply.secret_string().ok_or("no secret")?)?;
        let config = Config {
            settings,
            key: secret["apiKey"].as_str().ok_or("no apiKey")?.to_string(),
            until: Instant::now() + Duration::from_secs(env::var("CACHE_SECONDS")?.parse()?),
        };
        *cache = Some(config.clone());
        Ok(config)
    }

    async fn handler(&self, event: LambdaEvent<Value>) -> Result<Value, Error> {
        let (event, context) = event.into_parts();
        let id = context.request_id;
        let Config { settings, key, .. } = self.load().await?;
        let setting = |name: &str| settings.get(name).ok_or(format!("no setting {name}"));
        if setting("debug")? == "on" {
            println!("{}", json!({ "level": "DEBUG", "requestId": id, "event": event }));
        }
        let order = event["orderId"].as_str().unwrap_or_default();
        let amount = event["amount"].as_i64().unwrap_or_default();
        let digits = order.bytes().all(|byte| byte.is_ascii_digit());
        let problem = if !digits || !(1..=10).contains(&order.len()) {
            Some("InvalidOrderId")
        } else if !(1..=setting("max-amount")?.parse()?).contains(&amount) {
            Some("InvalidAmount")
        } else {
            None
        };
        if let Some(problem) = problem {
            println!("{}", json!({ "level": "ERROR", "requestId": id, "action": "pay", "error": problem }));
            return Ok(json!({ "problem": problem, "requestId": id }));
        }
        let mut mac = Hmac::<Sha256>::new_from_slice(key.as_bytes())?;
        mac.update(format!("{order}:{amount}").as_bytes());
        let signature = format!("{:x}", mac.finalize().into_bytes());
        println!("{}", json!({ "level": "INFO", "requestId": id, "action": "pay", "orderId": order }));
        Ok(json!({ "orderId": order, "currency": setting("currency")?, "signature": &signature[..12] }))
    }
}

#[tokio::main]
async fn main() -> Result<(), Error> {
    let config = aws_config::load_defaults(BehaviorVersion::latest()).await;
    let app = App {
        ssm: aws_sdk_ssm::Client::new(&config),
        secrets: aws_sdk_secretsmanager::Client::new(&config),
        cache: Mutex::new(None),
    };
    run(service_fn(|event| app.handler(event))).await
}
```
:::

### ধাপ 4.3: Deploy করুন, এবং error-টি পড়ুন

Function-এর settings `lab.env`-এ রাখুন:

```bash
echo 'export SETTINGS="SETTINGS_PATH=/dva-lab/pay/dev,SECRET_ID=dva-lab/payment,CACHE_SECONDS=5"' >> lab.env
source lab.env
```

Code package করুন:

```bash
./build.sh
```

Function update করুন:

```bash
./update-function.sh pay "$SETTINGS"
```

এটি call করুন:

```bash
./call.sh pay '{"orderId": "42", "amount": 40}'
```

Call-টি `AccessDeniedException` দিয়ে ব্যর্থ হয়। Role-টি শুধু log লিখতে পারে, আর কিছু নয়। শুরু করার জন্য এটাই সবচেয়ে ভালো জায়গা: message যা চায়, ঠিক তা-ই যোগ করুন।

শুধু এই settings ও এই secret-এর জন্য একটি policy লিখুন:

```bash
cat > pay-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "ssm:GetParametersByPath",
      "Resource": [
        "arn:aws:ssm:${AWS_REGION}:${ACCOUNT_ID}:parameter/dva-lab/pay/dev",
        "arn:aws:ssm:${AWS_REGION}:${ACCOUNT_ID}:parameter/dva-lab/pay/dev/*"
      ]
    },
    {
      "Effect": "Allow",
      "Action": "secretsmanager:GetSecretValue",
      "Resource": "${SECRET_ARN}"
    }
  ]
}
EOF
```

Policy-টি role-এ যোগ করুন, আর IAM-এ কার্যকর হতে কয়েক সেকেন্ড সময় দিন:

```bash
aws iam put-role-policy --role-name dva-lab-pay-role \
  --policy-name read-settings --policy-document file://pay-policy.json
sleep 15
```

Function-টি আবার call করুন:

```bash
./call.sh pay '{"orderId": "42", "amount": 40}'
```

Signature লেভেল 1-এর মতোই, অর্থাৎ key একই। তবে এখন তা package-এও নেই, configuration-এও নেই।

`kms:Decrypt` লাগেনি, কারণ দুটি service-ই এখানে তাদের AWS managed key ব্যবহার করে। **Customer managed key** হলে role-এর সেটিও লাগত।

### ধাপ 4.4: অন্য environment-টি চেষ্টা করুন

Function-কে `prod`-এর settings দিন:

```bash
./update-function.sh pay "SETTINGS_PATH=/dva-lab/pay/prod,SECRET_ID=dva-lab/payment,CACHE_SECONDS=5"
```

এটি call করুন:

```bash
./call.sh pay '{"orderId": "42", "amount": 40}'
```

আবার `dev`-এ ফিরে যান:

```bash
./update-function.sh pay "$SETTINGS"
```

আবার `AccessDeniedException`: এই role `dev`-এর। ভুল setting দিয়ে production-এর মান পড়া যায় না।

- [ ] Function কাজ করে, আর `get-function-configuration` শুধু নাম দেখায়
- [ ] `dev` role `prod` শাখা পড়তে পারে না

> **পরীক্ষার জন্য:** "প্রতিটি environment শুধু নিজের parameter পড়বে" মানে একটি hierarchy, এবং `Resource`-এ path-সহ একটি IAM policy।

## লেভেল 5: Key ফাঁস হয়েছে

**লক্ষ্য:** নতুন release ছাড়াই key বদলানো, আর অপব্যবহার খোঁজা।

```flow
Key **বদলান**, যাতে পুরোনোটি অকেজো হয়ে যায়
CloudTrail-এ ব্যাখ্যা করা যায় না এমন call **খুঁজুন**
Code ও history **পরিষ্কার করুন**
প্রতিটি commit-এর আগে secret scanning দিয়ে পরেরটি **ঠেকান**
```

আসল provider-এর ক্ষেত্রে আগে নতুন key তৈরি করে জায়গামতো রাখবেন, তারপর পুরোনোটি revoke করবেন। এখানে provider কাল্পনিক:

Function-টি call করুন, আর signature খেয়াল করুন:

```bash
./call.sh pay '{"orderId": "42", "amount": 40}'
```

নতুন key রাখুন, আর cache পুরোনো হওয়া পর্যন্ত অপেক্ষা করুন:

```bash
aws secretsmanager put-secret-value --secret-id dva-lab/payment \
  --secret-string '{"apiKey": "demo-key-7777-8888-9999"}' --query VersionStages
sleep 6
```

Function-টি আবার call করুন:

```bash
./call.sh pay '{"orderId": "42", "amount": 40}'
```

Deployment ছাড়াই signature বদলে গেল। বদলানোর পর `CACHE_SECONDS` পর্যন্ত চলমান function পুরোনো key ব্যবহার করতে পারে। তাই provider কয়েক মিনিট দুটি key-ই মেনে নিলে এই ধাপে কোনো সমস্যা হয় না। পাঁচ সেকেন্ড শুধু এই ল্যাবের জন্য, সাধারণত পাঁচ মিনিট রাখা হয়।

এবার দেখুন, secret-টি কে পড়েছে:

```bash
aws cloudtrail lookup-events \
  --lookup-attributes AttributeKey=EventName,AttributeValue=GetSecretValue \
  --max-items 5 --query "Events[].[EventName, Username]"
```

`dva-lab-pay` দেখতে পাবেন, এটি function-এর session-এর নাম। নতুন event দেখা দিতে কয়েক মিনিট লাগে, তাই তালিকা খালি হলে পরে command-টি আবার চালান।

`GetSecretValue` একটি **management event**। CloudTrail কোনো প্রস্তুতি ছাড়াই এটি লিখে রাখে, আর 90 দিন দেখায়। S3-এর object পড়া একটি **data event**। Trail-এ চালু না করলে সেগুলো বন্ধ থাকে।

- [ ] নতুন key-র পর signature বদলেছে
- [ ] CloudTrail-এ function-এর নাম পেয়েছেন

## লেভেল 6: খোঁজা যায় এমন log

**লক্ষ্য:** হাজার হাজারের মধ্যে একটি request খুঁজে বের করা।

একটি সঠিক order পাঠান:

```bash
./call.sh pay '{"orderId": "43", "amount": 25}'
```

ভুল order ID দিয়ে একটি পাঠান:

```bash
./call.sh pay '{"orderId": "abc", "amount": 25}'
```

খুব বেশি amount দিয়ে একটি পাঠান:

```bash
./call.sh pay '{"orderId": "44", "amount": 9000}'
```

সব error খুঁজুন:

```bash
aws logs filter-log-events --log-group-name /aws/lambda/dva-lab-pay \
  --filter-pattern '{ $.level = "ERROR" }' --query "events[].message" --output text
```

Order 43-এর সবকিছু খুঁজুন:

```bash
aws logs filter-log-events --log-group-name /aws/lambda/dva-lab-pay \
  --filter-pattern '{ $.orderId = "43" }' --query "events[].message" --output text
```

প্রতিটি line একটি JSON object, তাই শব্দ ধরে নয়, **field** ধরে খোঁজেন। ব্যর্থ request-এর caller একটি `requestId` পেয়েছে। উত্তর থেকে সেটি নিয়ে সেভ করুন। এটি কিছু দেখাবে না:

```bash
REQUEST_ID=$(cut -d'"' -f8 reply.json)
```

সেই request-এর সব line বের করুন:

```bash
aws logs filter-log-events --log-group-name /aws/lambda/dva-lab-pay \
  --filter-pattern "\"$REQUEST_ID\"" --query "events[].message" --output text
```

Client কী জানতে পারে? পরিমাণটি ঠিক ছিল না, আর support-কে দেওয়ার জন্য একটি নম্বর। কী জানতে পারে না? আপনার setting, stack trace, বা table-এর নাম।

একটু বেশি খুঁটিয়ে দেখতে console-এ **CloudWatch Logs Insights** ব্যবহার করুন। Log group-টি বেছে নিয়ে এই query চালান:

```text
fields @timestamp, action, error, requestId
| filter level = "ERROR"
| stats count() by error
```

সবশেষে ঠিক করুন, এগুলো কতদিন রাখবেন। না বলে দিলে log group সবকিছু **চিরকাল** রাখে:

```bash
aws logs put-retention-policy --log-group-name /aws/lambda/dva-lab-pay \
  --retention-in-days 7
```

দেখে নিন:

```bash
aws logs describe-log-groups --log-group-name-prefix /aws/lambda/dva-lab-pay \
  --query "logGroups[].retentionInDays"
```

- [ ] ID দিয়ে একটি request খুঁজে পেয়েছেন
- [ ] দুটি key-র কোনোটিই log-এ নেই: `"demo-key"` খুঁজে দেখুন

```bash
aws logs filter-log-events --log-group-name /aws/lambda/dva-lab-pay \
  --filter-pattern '"demo-key"' --query "length(events)"
```

## লেভেল 7: Log-ই আপনাকে ডাকুক

**লক্ষ্য:** error দেখা দিলে alarm, কোনো code ছাড়াই।

**Metric filter** মিলে যাওয়া line গোনে, আর একটি alarm সেই সংখ্যা দেখে:

Metric filter তৈরি করুন:

```bash
aws logs put-metric-filter --log-group-name /aws/lambda/dva-lab-pay \
  --filter-name dva-lab-pay-errors --filter-pattern '{ $.level = "ERROR" }' \
  --metric-transformations \
  metricName=PayErrors,metricNamespace=DvaLab,metricValue=1,defaultValue=0
```

Alarm তৈরি করুন:

```bash
aws cloudwatch put-metric-alarm --alarm-name dva-lab-pay-errors \
  --namespace DvaLab --metric-name PayErrors --statistic Sum --period 60 \
  --evaluation-periods 1 --threshold 0 --comparison-operator GreaterThanThreshold \
  --treat-missing-data notBreaching
```

এর state দেখুন:

```bash
aws cloudwatch describe-alarms --alarm-names dva-lab-pay-errors \
  --query "MetricAlarms[].StateValue" --output text
```

একটি error ঘটান:

```bash
./call.sh pay '{"orderId": "45", "amount": -1}'
```

2 মিনিট অপেক্ষা করুন, তারপর আবার দেখুন:

```bash
sleep 120
aws cloudwatch describe-alarms --alarm-names dva-lab-pay-errors \
  --query "MetricAlarms[].StateValue" --output text
```

- লেভেল 6-এর দুটি error গোনা হয় না। Metric filter শুধু সেই line দেখে, যা filter তৈরির **পরে** আসে।
- নতুন error-এর পর state হয় `ALARM`। না হলে আরও এক মিনিট অপেক্ষা করুন। Error ছাড়া এক মিনিট গেলে আবার `OK` হয়।
- Message পেতে `--alarm-actions`-এ একটি SNS topic-এর ARN দিন।

লক্ষ্য করুন, Lambda-র নিজের `Errors` metric 0-ই থাকে। Function ভুল input সামলে নিয়ে স্বাভাবিকভাবে ফেরত দিয়েছে। ব্যাপারটি জানত শুধু আপনার log।

- [ ] Alarm `ALARM`-এ বদলেছে

> **পরীক্ষার জন্য:** "সবচেয়ে কম পরিশ্রমে log-এর একটি pattern-এর জন্য সতর্ক করা" মানে metric filter ও alarm। মিলে যাওয়া প্রতিটি line প্রায় সঙ্গে সঙ্গে **process** করতে হলে subscription filter।

## লেভেল 8: ব্যক্তিগত data

**লক্ষ্য:** কেউ কোনোদিন বেশি কিছু log করে ফেললে তার জন্য একটি নিরাপত্তা জাল।

`dev`-এ কিছু একটা ঠিক নেই, তাই এক সহকর্মী `debug` চালু করলেন। Function এখন পুরো event log করে:

`debug` চালু করুন, আর function-এ কার্যকর হওয়া পর্যন্ত অপেক্ষা করুন:

```bash
aws ssm put-parameter --name /dva-lab/pay/dev/debug --type String \
  --value on --overwrite --query Version
sleep 6
```

Email address সহ একটি order পাঠান:

```bash
./call.sh pay '{"orderId": "46", "amount": 30, "email": "ana@example.com"}'
```

Debug-এর লাইনগুলো পড়ুন:

```bash
aws logs filter-log-events --log-group-name /aws/lambda/dva-lab-pay \
  --filter-pattern '{ $.level = "DEBUG" }' --query "events[].message" --output text
```

Ana-র address এখন log-এ, যে কেউ log পড়তে পারে সে-ই দেখবে। একটি **data protection policy** যোগ করুন:

Policy লিখুন:

```bash
cat > mask.json <<EOF
{
  "Name": "dva-lab-mask",
  "Version": "2021-06-01",
  "Statement": [
    {
      "Sid": "audit",
      "DataIdentifier": ["arn:aws:dataprotection::aws:data-identifier/EmailAddress"],
      "Operation": { "Audit": { "FindingsDestination": {} } }
    },
    {
      "Sid": "mask",
      "DataIdentifier": ["arn:aws:dataprotection::aws:data-identifier/EmailAddress"],
      "Operation": { "Deidentify": { "MaskConfig": {} } }
    }
  ]
}
EOF
```

এটি log group-এ বসান:

```bash
aws logs put-data-protection-policy --log-group-identifier /aws/lambda/dva-lab-pay \
  --policy-document file://mask.json --query logGroupIdentifier
sleep 5
```

Address সহ আরেকটি order পাঠান:

```bash
./call.sh pay '{"orderId": "47", "amount": 30, "email": "ben@example.com"}'
```

Debug-এর লাইনগুলো আবার পড়ুন:

```bash
aws logs filter-log-events --log-group-name /aws/lambda/dva-lab-pay \
  --filter-pattern '{ $.level = "DEBUG" }' --query "events[].message" --output text
```

Mask ছাড়া পড়ুন, এর জন্য বিশেষ permission লাগে:

```bash
aws logs filter-log-events --log-group-name /aws/lambda/dva-lab-pay --unmask \
  --filter-pattern '{ $.level = "DEBUG" }' --query "events[].message" --output text
```

- Ben-এর address তারকা চিহ্নে ঢাকা। Ana-রটি নয়, কারণ policy শুধু সেই line-এ কাজ করে, যা এর **পরে** আসে।
- `--unmask` দিলে আসলটি দেখা যায়। তার জন্য **`logs:Unmask`** permission লাগে। এটি খুব কম মানুষকে দিন।
- Policy শুধু তার জানা pattern খোঁজে। Custom identifier যোগ না করলে আপনার নিজস্ব customer number চিনবে না।

Masking নিরাপত্তা জাল, মূল পরিকল্পনা নয়। `debug` বন্ধ করুন, আর শুধু identifier log করুন:

```bash
aws ssm put-parameter --name /dva-lab/pay/dev/debug --type String \
  --value off --overwrite --query Version
```

- [ ] একটি address ঢাকা, আর অন্যটি কেন নয়, বলতে পারেন
- [ ] কোন permission আসলটি দেখায়, জানেন

## লেভেল 9: AWS SAM দিয়ে আবার বানান

**লক্ষ্য:** setting, secret, log group ও alarm একটি file-এ বর্ণনা করা।

এটি `template.yaml` নামে সেভ করুন:

```yaml
AWSTemplateFormatVersion: "2010-09-09"
Transform: AWS::Serverless-2016-10-31
Description: DVA lab - secrets and logging

Parameters:
  Runtime:
    Type: String
  Stage:
    Type: String
    Default: test
    AllowedValues: [test, prod]

Resources:
  Currency:
    Type: AWS::SSM::Parameter
    Properties:
      Name: !Sub "/dva-lab/sam/${Stage}/currency"
      Type: String
      Value: AUD

  MaxAmount:
    Type: AWS::SSM::Parameter
    Properties:
      Name: !Sub "/dva-lab/sam/${Stage}/max-amount"
      Type: String
      Value: "500"

  Debug:
    Type: AWS::SSM::Parameter
    Properties:
      Name: !Sub "/dva-lab/sam/${Stage}/debug"
      Type: String
      Value: "off"

  PaymentKey:
    Type: AWS::SecretsManager::Secret
    Properties:
      Description: Replace the generated value with the provider's key
      GenerateSecretString:
        SecretStringTemplate: "{}"
        GenerateStringKey: apiKey
        ExcludePunctuation: true

  PayLog:
    Type: AWS::Logs::LogGroup
    DeletionPolicy: Delete
    UpdateReplacePolicy: Delete
    Properties:
      RetentionInDays: 7
      DataProtectionPolicy:
        Name: mask
        Version: "2021-06-01"
        Statement:
          - Sid: audit
            DataIdentifier: ["arn:aws:dataprotection::aws:data-identifier/EmailAddress"]
            Operation: { Audit: { FindingsDestination: {} } }
          - Sid: mask
            DataIdentifier: ["arn:aws:dataprotection::aws:data-identifier/EmailAddress"]
            Operation: { Deidentify: { MaskConfig: {} } }

  Pay:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri: dist/pay.zip
      Handler: pay.handler
      Runtime: !Ref Runtime
      Architectures: [arm64]
      MemorySize: 256
      Timeout: 30
      LoggingConfig:
        LogGroup: !Ref PayLog
      Environment:
        Variables:
          SETTINGS_PATH: !Sub "/dva-lab/sam/${Stage}"
          SECRET_ID: !Ref PaymentKey
          CACHE_SECONDS: "300"
      Policies:
        - Version: "2012-10-17"
          Statement:
            - Effect: Allow
              Action: ssm:GetParametersByPath
              Resource:
                - !Sub "arn:aws:ssm:${AWS::Region}:${AWS::AccountId}:parameter/dva-lab/sam/${Stage}"
                - !Sub "arn:aws:ssm:${AWS::Region}:${AWS::AccountId}:parameter/dva-lab/sam/${Stage}/*"
            - Effect: Allow
              Action: secretsmanager:GetSecretValue
              Resource: !Ref PaymentKey

  ErrorFilter:
    Type: AWS::Logs::MetricFilter
    Properties:
      LogGroupName: !Ref PayLog
      FilterPattern: '{ $.level = "ERROR" }'
      MetricTransformations:
        - MetricName: !Sub "PayErrors-${Stage}"
          MetricNamespace: DvaLab
          MetricValue: "1"
          DefaultValue: 0

  ErrorAlarm:
    Type: AWS::CloudWatch::Alarm
    Properties:
      Namespace: DvaLab
      MetricName: !Sub "PayErrors-${Stage}"
      Statistic: Sum
      Period: 60
      EvaluationPeriods: 1
      Threshold: 0
      ComparisonOperator: GreaterThanThreshold
      TreatMissingData: notBreaching

Outputs:
  Function:
    Value: !Ref Pay
```

Template-এ ভুল আছে কি না দেখুন:

```bash
source lab.env
sam validate --lint --region "$AWS_REGION"
```

Stack deploy করুন:

```bash
sam deploy --stack-name dva-lab-secrets --region "$AWS_REGION" --resolve-s3 \
  --capabilities CAPABILITY_IAM --no-confirm-changeset \
  --parameter-overrides "Runtime=$RUNTIME"
```

- Template-এ **কোনো key নেই**। এটি এলোমেলো মান দিয়ে একটি secret বানায়, আর provider-এর key পরে আপনি বসান, হাতে বা password manager থেকে।
- Log group stack-এর অংশ। তাই প্রথম line লেখার **আগেই** retention ও masking থাকে, আর stack-এর সঙ্গে এটিও মুছে যায়।
- অন্য কোনো resource-এর, যেমন database-এর, secret-এর মান লাগলে **dynamic reference** ব্যবহার করুন: `{{resolve:secretsmanager:NAME:SecretString:password}}`। Template-এ তখন শুধু reference থাকে। Lambda environment variable ভরতে এটি ব্যবহার করবেন না, কারণ লেভেল 2-এর মতো মানটি সেখানে দেখা যাবে।

- [ ] Template যাচাইয়ে উতরে যায়, এবং stack তৈরি হয়
- [ ] Template-এ কোনো key নেই, দেখাতে পারেন

## কিছু ঠিকমতো না চললে

| যা দেখছেন | সম্ভাব্য কারণ | যা করবেন |
| --- | --- | --- |
| `ssm:GetParametersByPath`-এর জন্য `AccessDeniedException` | Policy-র path মেলে না | `SETTINGS_PATH`-কে policy-র ARN-এর সঙ্গে মেলান |
| `AccessDeniedException`, যাতে `kms:Decrypt` লেখা | মানটি customer managed key ব্যবহার করে | সেই key-তে `kms:Decrypt` allow করুন |
| Setting আছে, তবু পাওয়া যায় না | 10টির বেশি parameter, বা আরও গভীর স্তর | Paginator ব্যবহার করুন, বা `--recursive` দিন |
| `SecureString` এলোমেলো text-এর মতো | Decrypt করা হয়নি | `WithDecryption` দিয়ে চান |
| Function পুরোনো key ব্যবহার করে | Cache-এ আছে | Cache-এর মেয়াদ শেষ হতে দিন, অথবা provider key না মানলে আবার পড়ুন |
| `{ $.level = "ERROR" }` কিছু পায় না | Line-টি খাঁটি JSON নয় | Object-এর সামনে কোনো text আছে কি না দেখুন |
| Metric খালি থাকে | Filter line-গুলোর চেয়ে নতুন | নতুন error ঘটান, কয়েক মিনিট অপেক্ষা করুন |
| Lambda-র `Errors` metric 0, কিন্তু request ব্যর্থ হয় | আপনার code error সামলে ফেরত দেয় | Metric filter দিয়ে গুনুন |
| একটি address ঢাকা হয়নি | Line-টি policy-র আগের, বা pattern অজানা | Custom identifier যোগ করুন, আর সেটি log করা বন্ধ করুন |
| Secret আবার তৈরি করলে `ResourceExistsException` | এটি মুছে যাওয়ার অপেক্ষায় | ফিরিয়ে আনুন, বা `--force-delete-without-recovery` দিয়ে মুছুন |

## Clean up

`~/dva-secrets-lab` folder থেকে এটি চালান। ল্যাব যা তৈরি করেছে, শুধু তা-ই মুছবে। কোনো লেভেল বাদ দিয়ে থাকলে তার "not found" message উপেক্ষা করুন।

```bash
source lab.env
sam delete --stack-name dva-lab-secrets --region "$AWS_REGION" --no-prompts
aws cloudwatch delete-alarms --alarm-names dva-lab-pay-errors
aws lambda delete-function --function-name dva-lab-pay
aws logs delete-log-group --log-group-name /aws/lambda/dva-lab-pay
aws iam delete-role-policy --role-name dva-lab-pay-role --policy-name read-settings
aws iam detach-role-policy --role-name dva-lab-pay-role \
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
aws iam delete-role --role-name dva-lab-pay-role
aws secretsmanager delete-secret --secret-id dva-lab/payment \
  --force-delete-without-recovery --query Name
for stage in dev prod; do
  aws ssm delete-parameters --query DeletedParameters --output text \
    --names "/dva-lab/pay/$stage/currency" "/dva-lab/pay/$stage/max-amount" \
    "/dva-lab/pay/$stage/debug" "/dva-lab/pay/$stage/support-code"
done
```

Metric filter ও masking policy log group-এর সঙ্গেই চলে যায়। পুরোনো metric data নিজে থেকেই মিলিয়ে যায়, আর তার কোনো খরচ নেই।

```bash
aws ssm get-parameters-by-path --path /dva-lab --recursive --query "Parameters[].Name"
aws secretsmanager list-secrets --query "SecretList[?starts_with(Name, 'dva-lab')].Name"
aws lambda list-functions \
  --query "Functions[?starts_with(FunctionName, 'dva-lab')].FunctionName"
aws iam list-roles --query "Roles[?starts_with(RoleName, 'dva-lab')].RoleName"
rm -rf leak-demo lab.env reply.json
```

চারটিই খালি আসার কথা, যদি না অন্য ল্যাবের resource থেকে থাকে। SAM deployment-এর জন্য নিজের একটি bucket রাখে, নাম `aws-sam-cli-managed-default…`। অন্য কোথাও SAM ব্যবহার করলে সেটি রেখে দিন।

- [ ] ল্যাবের কোনো parameter, secret, function বা role বাকি নেই

## Flashcards

- একটি key Git-এ commit হয়েছে। প্রথমে কী করবেন? :: Revoke বা rotate। History ও প্রতিটি clone-এ সেটি এখনো আছে।
- Lambda environment variable কি encrypted? :: At rest, হ্যাঁ। কিন্তু যে কেউ configuration পড়তে পারলে মানগুলো দেখে।
- কোন operation parameter-এর একটি শাখা পড়ে? :: `GetParametersByPath`, একবারে সর্বোচ্চ 10টি ফল।
- `SecureString`-এর সাধারণ মান কীভাবে পাবেন? :: `WithDecryption` দিয়ে চেয়ে। নিজের key হলে `kms:Decrypt`-ও লাগে।
- Secrets Manager-এ কী আছে, যা Parameter Store-এ নেই? :: Automatic rotation।
- Secret কেন cache করবেন? :: Request কম, খরচ কম, উত্তর দ্রুত। বিনিময়ে অল্প সময় পুরোনো মান থাকতে পারে।
- Secret-টি কে পড়েছে? কোথায় দেখবেন? :: CloudTrail-এ। `GetSecretValue` একটি management event।
- কোন CloudTrail event default-এ বন্ধ? :: Data event, যেমন S3 `GetObject` ও Lambda `Invoke`।
- Log line থেকে metric বানায় কী? :: Metric filter। এটি শুধু নতুন line গোনে।
- Log group default-এ কতদিন data রাখে? :: চিরকাল। Retention period ঠিক করে দিন।
- CloudWatch Logs-এ email address ঢাকে কী? :: Data protection policy, তবে শুধু এর পরে আসা line-এ।
- ঢাকা data কে দেখতে পারে? :: যাদের `logs:Unmask` আছে।

## Sources

- [AWS Secrets Manager best practices](https://docs.aws.amazon.com/secretsmanager/latest/userguide/best-practices.html)
- [Parameter hierarchies](https://docs.aws.amazon.com/systems-manager/latest/userguide/sysman-paramstore-hierarchies.html)
- [`GetParametersByPath`](https://docs.aws.amazon.com/systems-manager/latest/APIReference/API_GetParametersByPath.html)
- [Lambda environment variables](https://docs.aws.amazon.com/lambda/latest/dg/configuration-envvars.html)
- [CloudTrail event history](https://docs.aws.amazon.com/awscloudtrail/latest/userguide/view-cloudtrail-events.html)
- [Secrets Manager events in CloudTrail](https://docs.aws.amazon.com/secretsmanager/latest/userguide/monitoring-cloudtrail.html)
- [Filter pattern syntax](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/FilterAndPatternSyntax.html)
- [Metric filters](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/MonitoringLogData.html)
- [Masking sensitive log data](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/mask-sensitive-log-data.html)
- [Dynamic references](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/dynamic-references-secretsmanager.html)

## Question 1

**Domain:** Security
**Topic:** Environment variables

একটি Lambda function-এর environment variable-এ তৃতীয় পক্ষের একটি API key আছে। Audit-এ দেখা গেল, Lambda-তে শুধু read-only access আছে এমন কয়েকজনও key-টি দেখতে পারেন।

Developer-এর কী করা উচিত?

- A. Environment variable-এর জন্য encryption at rest চালু করা
- B. Key-টি function-এর deployment package-এ সরানো
- C. Variable-এর নাম বদলানো, যাতে উদ্দেশ্য বোঝা না যায়
- D. Key-টি AWS Secrets Manager-এ রাখা, আর variable-এ শুধু তার নাম রাখা

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Function তখন চলার সময় নিজের role দিয়ে key পড়ে, আর configuration-এ শুধু নাম দেখা যায়। Environment variable আগে থেকেই at rest encrypted, কিন্তু যে কেউ configuration পড়তে পারলে decrypt করা মান পায়। Package নামিয়ে নেওয়া যায়, আর নতুন নাম কিছুই লুকায় না।

</details>

## Question 2

**Domain:** Security
**Topic:** Parameter hierarchies

`dev` ও `prod`-এর function-গুলো Parameter Store থেকে setting পড়ে। `dev`-এর function যেন কখনো `prod`-এর setting পড়তে না পারে। প্রতি সপ্তাহে নতুন setting যোগ হয়, আর প্রতিবার policy বদলানো চলবে না।

কোন সমাধানটি শর্তগুলো পূরণ করে?

- A. Parameter-এর নাম `/app/dev/…` ও `/app/prod/…` রাখা, আর প্রতিটি role-কে শুধু নিজের path-এ allow করা
- B. সবার জন্য একটি path রাখা, আর code-এ environment যাচাই করা
- C. সব parameter একই KMS key দিয়ে encrypt করা
- D. প্রতিটি role-এর policy-তে প্রতিটি parameter-এর ARN লেখা

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Path-এর ওপর policy পরে যোগ হওয়া setting-ও ধরে। Code-এর যাচাই ভুল হতে পারে বা বাদ পড়তে পারে। সবার জন্য এক key environment আলাদা করে না, আর ARN-এর তালিকা প্রতিটি নতুন setting-এ বদলাতে হবে।

</details>

## Question 3

**Domain:** Troubleshooting and Optimization
**Topic:** Metric filters

একটি function JSON log লেখে এবং ভুল input নিজেই সামলায়, তাই Lambda-র `Errors` metric 0 থাকে। Developer `{ $.level = "ERROR" }`-এর জন্য একটি metric filter তৈরি করেন। গতকালের log-এ এমন অনেক line আছে, তবু metric কিছুই দেখায় না।

এর ব্যাখ্যা কী?

- A. Metric filter শুধু Lambda-র JSON log format-এ কাজ করে
- B. Function-এর `cloudwatch:PutMetricData` permission থাকতে হবে
- C. Metric filter শুধু সেই log event গোনে, যা filter তৈরির পরে আসে
- D. Log group-এ আগে retention period লাগবে

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Filter পেছনে তাকায় না, তাই metric-এ শুধু নতুন error দেখা যায়। গতকালের জন্য Logs Insights ব্যবহার করুন। বৈধ JSON হলে যেকোনো line মিলতে পারে, যেভাবেই লেখা হোক। Metric CloudWatch Logs নিজেই তৈরি করে, তাই function-এর কোনো permission লাগে না, আর retention-এর এতে কোনো প্রভাব নেই।

</details>

## Question 4

**Domain:** Development with AWS Services
**Topic:** Caching secrets

একটি function প্রতিটি invocation-এ একটি secret পড়ে। ব্যস্ত সময়ে latency ও Secrets Manager-এর খরচ দুটিই বাড়ে। Secret-টি মাসে একবার rotate হয়।

Developer-এর কী করা উচিত?

- A. Deployment-এর সময় secret-টি environment variable-এ কপি করা
- B. Execution environment-এ secret-টি কয়েক মিনিটের জন্য cache করা
- C. Function-এর timeout বাড়ানো
- D. Secret-টি `/tmp`-তে লেখা, আর কখনো আবার না পড়া

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Handler-এর বাইরের code দুই invocation-এর মাঝে মানটি ধরে রাখে, আর সময়সীমা নিশ্চিত করে যে rotate হওয়া secret ধরা পড়বে। Deployment-এর সময় করা কপি দেখা যায় এবং পুরোনো হয়ে যায়। বেশি timeout খরচ বা latency কোনোটিই বদলায় না। কখনো নতুন করে না পড়া কপি পরের rotation-এর পর কাজ করবে না।

</details>

## Question 5

**Domain:** Security
**Topic:** Masking log data

একটি log group-এ মাঝে মাঝে গ্রাহকদের email address আসে। Developer-দের log পড়া চালিয়ে যেতে হবে। আসল address দেখতে পারবেন শুধু security team-এর দুজন।

কোন দুটি পদক্ষেপ নেওয়া উচিত? (Select TWO.)

- A. Log group-টি customer managed key দিয়ে encrypt করা
- B. Email address ঢাকে এমন একটি data protection policy যোগ করা
- C. প্রতি রাতে log group মুছে ফেলা
- D. CloudTrail data event চালু করা
- E. শুধু ওই দুজনকে `logs:Unmask` দেওয়া

<details>
<summary>Answer</summary>

**Answer:** B, E

**Explanation:** Policy সবার জন্য address ঢেকে দেয়, আর permission-টি যাদের দরকার সেই অল্প কয়েকজনকে আসলটি দেখায়। Encryption রাখা data সুরক্ষিত করে, কিন্তু log group-এর পাঠকরা সাধারণ text-ই দেখে। Log মুছে ফেললে developer-রা তা আর পান না। CloudTrail API call লেখে, log বদলায় না।

</details>
