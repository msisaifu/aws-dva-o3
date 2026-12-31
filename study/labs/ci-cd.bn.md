# CI/CD ল্যাব: শূন্য থেকে অ্যাডভান্সড

**Domains:** Testing and Deployment, Development with AWS Services, Troubleshooting and Optimization

এই ল্যাবে দাম হিসাব করার একটি ছোট function-এর জন্য pipeline বানাবেন: সেটি test করে, package বানায়, আপনার অনুমোদনের জন্য অপেক্ষা করে, তারপর ধাপে ধাপে traffic সরিয়ে নেয়। এরপর এমন একটি ভুল release করবেন, যা সব test পাস করে, আর দেখবেন একটি alarm কীভাবে পুরোনো version ফিরিয়ে আনে। Code আছে **Python, Node.js ও Rust**-এ, আপনার পছন্দেরটি বেছে নিন।

```flow
**লেভেল 1 থেকে 2:** version, একটি alias, আর হাতে করা একটি canary
**লেভেল 3:** CodeBuild আপনার test চালায়
**লেভেল 4:** অনুমোদন সহ একটি pipeline
**লেভেল 5:** একটি release test-এ আটকে যায়, আরেকটি পৌঁছে যায়
**লেভেল 6 থেকে 7:** যে ভুল কোনো test ধরে না, আর ফেরার পথ
```

## Objectives

- [ ] Alias থাকলে release ও rollback কেন দ্রুত হয়, ব্যাখ্যা করা
- [ ] `buildspec.yml` লেখা, আর কোন phase ব্যর্থ হয়েছে খুঁজে বের করা
- [ ] CodePipeline-এ source, build, অনুমোদন ও deployment জোড়া দেওয়া
- [ ] Traffic-এর ছোট একটি অংশে release করা, নিরাপত্তার জাল হিসেবে একটি alarm রেখে
- [ ] আগের একটি release ফিরিয়ে আনা
- [ ] All-at-once, canary, linear, rolling ও blue/green-এর মধ্যে বেছে নেওয়া

## লেভেল 0: প্রস্তুতি

### যা যা লাগবে

- শেখার জন্য আলাদা একটি AWS account। যে account-এ আসল system চলে, সেটি কখনো নয়।
- এমন একটি IAM identity, যা Lambda, IAM role, S3, CodeBuild, CodePipeline, CloudWatch ও log পরিচালনা করতে পারে। Root user ব্যবহার করবেন না।
- AWS CLI version 2, `zip`, এবং bash বা zsh চলে এমন terminal। Windows-এ WSL ব্যবহার করুন।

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

> **খরচ:** প্রতি মাসে প্রথম 100 build minute আর pipeline action-এর প্রথম 100 minute বিনামূল্যে। এই ল্যাবে তার প্রায় অর্ধেক লাগে। এরপর Singapore-তে এক build minute-এর দাম US$0.004, আর এক action minute-এর US$0.002। অনুমোদনের জন্য অপেক্ষা বিনামূল্যে। Alarm-টির খরচ পুরো মাসে প্রায় US$0.10, আর সেটি আপনি আজই মুছে ফেলবেন।

### ধাপ 0.1: একটি folder ও একটি settings file তৈরি করুন

```bash
mkdir -p ~/dva-cicd-lab
cd ~/dva-cicd-lab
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

`lab.env`-এ একটি bucket-এর নাম যোগ করুন, আর settings load করুন:

```bash
echo 'export BUCKET=dva-lab-cicd-${ACCOUNT_ID}-${AWS_REGION}' >> lab.env
source lab.env
```

কোন account ও identity ব্যবহার করছেন, দেখে নিন:

```bash
aws sts get-caller-identity
```

ARN-এর শেষে `:root` থাকলে থামুন, আর অন্য identity ব্যবহার করুন।

Bucket তৈরি করুন:

```bash
aws s3api create-bucket --bucket "$BUCKET" --query Location \
  --create-bucket-configuration "LocationConstraint=$AWS_REGION"
```

Versioning চালু করুন:

```bash
aws s3api put-bucket-versioning --bucket "$BUCKET" \
  --versioning-configuration Status=Enabled
```

Versioning লাগবে, কারণ আপনার code-এর কোন version নিয়ে কাজ হচ্ছে, pipeline-কে তা জানতে হয়।

> **প্রতিবার নতুন terminal খুললে** `cd ~/dva-cicd-lab`, তারপর `source lab.env` চালান।

### ধাপ 0.2: Function, তার test ও তার build

নিয়মটি হলো: AU$100 বা তার বেশি দামের order-এ 10% ছাড়। টাকার অঙ্ক cent-এ লেখা।

::: python
এটি `price.py` নামে সেভ করুন:

```python
import os

PERCENT = 10


def handler(event, context):
    cents = event["cents"]
    if cents >= 10000:
        cents -= cents * PERCENT // 100
    return {"version": os.environ.get("AWS_LAMBDA_FUNCTION_VERSION"), "cents": cents}
```

এটি `test_price.py` নামে সেভ করুন:

```python
import unittest

from price import handler


class PriceTest(unittest.TestCase):
    def test_small_order(self):
        self.assertEqual(handler({"cents": 9999}, None)["cents"], 9999)

    def test_big_order(self):
        self.assertEqual(handler({"cents": 10000}, None)["cents"], 9000)
```

এটি `test.sh` নামে সেভ করুন:

```bash
#!/bin/bash
set -e
python3 -m unittest
```

এটি `build.sh` নামে সেভ করুন:

```bash
#!/bin/bash
set -e
rm -rf dist
mkdir dist
cp price.py dist/
```
:::

::: node
এটি `price.mjs` নামে সেভ করুন:

```javascript
const PERCENT = 10;

export const handler = async ({ cents }) => {
  const off = cents >= 10000 ? Math.floor((cents * PERCENT) / 100) : 0;
  return { version: process.env.AWS_LAMBDA_FUNCTION_VERSION, cents: cents - off };
};
```

এটি `price.test.mjs` নামে সেভ করুন:

```javascript
import assert from "node:assert/strict";
import { test } from "node:test";
import { handler } from "./price.mjs";

test("a small order", async () => {
  assert.equal((await handler({ cents: 9999 })).cents, 9999);
});

test("a big order", async () => {
  assert.equal((await handler({ cents: 10000 })).cents, 9000);
});
```

এটি `test.sh` নামে সেভ করুন:

```bash
#!/bin/bash
set -e
node --test
```

এটি `build.sh` নামে সেভ করুন:

```bash
#!/bin/bash
set -e
rm -rf dist
mkdir dist
cp price.mjs dist/
```
:::

::: rust
এটি `Cargo.toml` নামে সেভ করুন:

```toml
[package]
name = "dva-cicd-lab"
version = "0.1.0"
edition = "2024"

[dependencies]
lambda_runtime = "1"
serde_json = "1"
tokio = { version = "1", features = ["macros"] }
```

এটি `src/bin/price.rs` নামে সেভ করুন:

```rust
use std::env;

use lambda_runtime::{Error, LambdaEvent, run, service_fn};
use serde_json::{Value, json};

const PERCENT: u64 = 10;

fn price(event: &Value) -> Result<u64, Error> {
    let cents = event["cents"].as_u64().ok_or("no cents")?;
    let off = if cents >= 10000 { cents * PERCENT / 100 } else { 0 };
    Ok(cents - off)
}

async fn handler(event: LambdaEvent<Value>) -> Result<Value, Error> {
    let version = env::var("AWS_LAMBDA_FUNCTION_VERSION")?;
    Ok(json!({ "version": version, "cents": price(&event.payload)? }))
}

#[tokio::main]
async fn main() -> Result<(), Error> {
    run(service_fn(handler)).await
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn small_order() {
        assert_eq!(price(&json!({ "cents": 9999 })).unwrap(), 9999);
    }

    #[test]
    fn big_order() {
        assert_eq!(price(&json!({ "cents": 10000 })).unwrap(), 9000);
    }
}
```

এটি `test.sh` নামে সেভ করুন:

```bash
#!/bin/bash
set -e
cargo test --quiet
```

এটি `build.sh` নামে সেভ করুন:

```bash
#!/bin/bash
set -e
cargo lambda build --release --arm64
rm -rf dist
mkdir dist
cp target/lambda/price/bootstrap dist/
```

প্রথম build-এ কয়েক মিনিট লাগে, পরেরগুলো দ্রুত হয়।
:::

Test চালান:

```bash
chmod +x test.sh build.sh
./test.sh
```

Package build করুন:

```bash
./build.sh
```

Pipeline ঠিক এই দুটি script-ই চালাবে। তাই build কী করবে, তা সব সময় নিজের computer-এ চালিয়ে দেখতে পারেন।

- [ ] Test পাস করে, আর `dist`-এ function আছে

## লেভেল 1: Version ও একটি alias

**লক্ষ্য:** যারা function-টি call করে, তাদের এমন ঠিকানা দেওয়া, যা কখনো বদলায় না।

Trust policy লিখুন, যা Lambda-কে role ব্যবহার করতে দেয়:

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

Role তৈরি করুন:

```bash
aws iam create-role --role-name dva-lab-price-role --query Role.Arn \
  --assume-role-policy-document file://lambda-trust.json
```

Function-কে log লেখার permission দিন:

```bash
aws iam attach-role-policy --role-name dva-lab-price-role \
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
```

নতুন role ready হওয়ার জন্য একটু অপেক্ষা করে code zip করুন, আর function তৈরি করুন:

```bash
sleep 10
(cd dist && zip -qr ../function.zip .)
aws lambda create-function --function-name dva-lab-price --query FunctionName \
  --runtime "$RUNTIME" --architectures arm64 --handler price.handler \
  --role "arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-price-role" \
  --zip-file fileb://function.zip --timeout 10 --memory-size 256
```

Function active হওয়া পর্যন্ত অপেক্ষা করুন:

```bash
aws lambda wait function-active-v2 --function-name dva-lab-price
```

Version 1 publish করুন:

```bash
aws lambda publish-version --function-name dva-lab-price --query Version
```

`live` নামে একটি alias তৈরি করে version 1-এর দিকে point করুন:

```bash
aws lambda create-alias --function-name dva-lab-price --name live \
  --function-version 1 --query AliasArn
```

- **Version** হলো code ও setting-এর একটি ছবি। এটি আর কখনো বদলায় না।
- শুধু `$LATEST`-এই পরিবর্তন করা যায়।
- **Alias** একটি নাম, যা একটি version-এর দিকে তাকিয়ে থাকে। সবাই `dva-lab-price:live` call করে, আর পেছনে কোন version আছে তা টেরও পায় না।

- [ ] `live` alias version 1-এর দিকে তাকিয়ে আছে

## লেভেল 2: হাতে করা canary

**লক্ষ্য:** নতুন version-কে traffic-এর শুধু ছোট একটি অংশ দেওয়া।

`traffic.sh` নামে এটি সেভ করুন। এটি আপনার গ্রাহকদের ভূমিকায় থাকে, আর গোনে কে উত্তর দিল:

```bash
#!/bin/bash
seq "$1" | xargs -P 5 -I{} aws lambda invoke --function-name dva-lab-price:live \
  --payload '{"cents": 20000}' --cli-binary-format raw-in-base64-out \
  --query '[ExecutedVersion, FunctionError]' --output text /dev/null | sort | uniq -c
```

Version 2 বেশি memory পায়। চার ভাগের এক ভাগ request তার কাছে পাঠান:

Script-টি চালানোর permission দিন:

```bash
chmod +x traffic.sh
```

Memory বাড়িয়ে 512 MB করুন:

```bash
aws lambda update-function-configuration --function-name dva-lab-price \
  --memory-size 512 --query MemorySize
```

Update শেষ হওয়া পর্যন্ত অপেক্ষা করুন:

```bash
aws lambda wait function-updated-v2 --function-name dva-lab-price
```

Version 2 publish করুন:

```bash
aws lambda publish-version --function-name dva-lab-price --query Version
```

একে 25% request দিন:

```bash
aws lambda update-alias --function-name dva-lab-price --name live \
  --routing-config 'AdditionalVersionWeights={2=0.25}' --query RoutingConfig
```

40টি request পাঠান:

```bash
./traffic.sh 40
```

Column-গুলো হলো উত্তরের সংখ্যা, version, আর error। `None` মানে ভালো খবর। Version 2 থেকে ঠিক 10টি উত্তর পাবেন না: প্রতিটি request-এর ক্ষেত্রে ভাগ্য ঠিক করে, আর 40টি request খুব কম।

Version 2 ঠিকমতো চলছে, তাই এবার সব traffic তার:

```bash
aws lambda update-alias --function-name dva-lab-price --name live \
  --function-version 2 --routing-config 'AdditionalVersionWeights={}' --query FunctionVersion
```

10টি request পাঠান:

```bash
./traffic.sh 10
```

Rollback হতো একই command, শুধু `1` দিয়ে। কিছু build বা upload করতে হয় না, তাই এক সেকেন্ড লাগে। এই কারণেই Lambda-র সব deployment tool একটি alias নিয়ে কাজ করে।

- [ ] কিছুক্ষণ দুটি version উত্তর দিয়েছে
- [ ] Rollback কী হতো, বলতে পারেন

> **পরীক্ষার জন্য:** একটি alias সর্বোচ্চ **দুটি** version-এর মধ্যে traffic ভাগ করতে পারে। দুটিই publish করা হতে হবে, তাই `$LATEST` চলে না।

## লেভেল 3: CodeBuild আপনার test চালায়

**লক্ষ্য:** আপনার code ভালো কি না, তা একটি পরিষ্কার computer-কে ঠিক করতে দেওয়া।

### ধাপ 3.1: রেসিপি

::: python
এটি `buildspec.yml` নামে সেভ করুন:

```yaml
version: 0.2
phases:
  install:
    runtime-versions:
      python: 3.13
  pre_build:
    commands:
      - ./test.sh
  build:
    commands:
      - ./build.sh
artifacts:
  base-directory: dist
  files:
    - "**/*"
```

```bash
echo 'export FILES="buildspec.yml test.sh build.sh price.py test_price.py"' >> lab.env
```
:::

::: node
এটি `buildspec.yml` নামে সেভ করুন:

```yaml
version: 0.2
phases:
  install:
    runtime-versions:
      nodejs: 24
  pre_build:
    commands:
      - ./test.sh
  build:
    commands:
      - ./build.sh
artifacts:
  base-directory: dist
  files:
    - "**/*"
```

```bash
echo 'export FILES="buildspec.yml test.sh build.sh price.mjs price.test.mjs"' >> lab.env
```
:::

::: rust
এটি `buildspec.yml` নামে সেভ করুন:

```yaml
version: 0.2
phases:
  install:
    runtime-versions:
      rust: 1.99
    commands:
      - pip3 install cargo-lambda
  pre_build:
    commands:
      - ./test.sh
  build:
    commands:
      - ./build.sh
artifacts:
  base-directory: dist
  files:
    - "**/*"
```

```bash
echo 'export FILES="buildspec.yml test.sh build.sh Cargo.toml Cargo.lock src"' >> lab.env
```
:::

- **`runtime-versions`** ভাষার version ঠিক করে।
- **`pre_build`** test চালায়। এটি ব্যর্থ হলে `build` শুরুই হয় না।
- **`artifacts`** বলে শেষে কী থাকবে: `dist`-এর ভেতরের file, folder-টি নিজে নয়।

### ধাপ 3.2: একটি role ও একটি project

Build শুধু নিজের log লিখতে আর এই একটি bucket ব্যবহার করতে পারে, আর কিছু নয়:

Trust policy লিখুন:

```bash
cat > build-trust.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": { "Service": "codebuild.amazonaws.com" },
      "Action": "sts:AssumeRole"
    }
  ]
}
EOF
```

Permission-এর policy লিখুন:

```bash
cat > build-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["logs:CreateLogGroup", "logs:CreateLogStream", "logs:PutLogEvents"],
      "Resource": "arn:aws:logs:${AWS_REGION}:${ACCOUNT_ID}:log-group:/aws/codebuild/dva-lab-price*"
    },
    {
      "Effect": "Allow",
      "Action": ["s3:GetObject", "s3:GetObjectVersion", "s3:PutObject"],
      "Resource": "arn:aws:s3:::${BUCKET}/*"
    },
    {
      "Effect": "Allow",
      "Action": ["s3:GetBucketAcl", "s3:GetBucketLocation"],
      "Resource": "arn:aws:s3:::${BUCKET}"
    }
  ]
}
EOF
```

Project-এর settings লিখুন:

```bash
cat > project.json <<EOF
{
  "name": "dva-lab-price",
  "source": { "type": "S3", "location": "${BUCKET}/app.zip" },
  "artifacts": { "type": "NO_ARTIFACTS" },
  "environment": {
    "type": "ARM_CONTAINER",
    "image": "aws/codebuild/amazonlinux-aarch64-standard:4.0",
    "computeType": "BUILD_GENERAL1_SMALL"
  },
  "serviceRole": "arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-build-role"
}
EOF
```

Role তৈরি করুন:

```bash
aws iam create-role --role-name dva-lab-build-role --query Role.Arn \
  --assume-role-policy-document file://build-trust.json
```

Policy-টি এতে যোগ করুন:

```bash
aws iam put-role-policy --role-name dva-lab-build-role --policy-name build \
  --policy-document file://build-policy.json
```

নতুন role ready হওয়ার জন্য একটু অপেক্ষা করে project তৈরি করুন:

```bash
sleep 10
aws codebuild create-project --cli-input-json file://project.json --query project.arn
```

### ধাপ 3.3: প্রথম build

এটি `upload.sh` নামে সেভ করুন:

```bash
#!/bin/bash
rm -f app.zip
zip -qr app.zip $FILES
aws s3 cp app.zip "s3://$BUCKET/app.zip" --quiet
```

এটি `cloud-build.sh` নামে সেভ করুন:

```bash
#!/bin/bash
id=$(aws codebuild start-build --project-name dva-lab-price --query build.id --output text)
while [ "$(aws codebuild batch-get-builds --ids "$id" --output text \
  --query 'builds[0].buildComplete')" != True ]; do
  sleep 10
done
aws codebuild batch-get-builds --ids "$id" --output text \
  --query "builds[0].phases[].[phaseType, phaseStatus]"
aws logs get-log-events --log-group-name /aws/codebuild/dva-lab-price \
  --log-stream-name "${id#*:}" --query "events[].[message]" --output text | tail -n 12
```

Settings load করুন, আর source upload করুন:

```bash
source lab.env
chmod +x upload.sh cloud-build.sh
./upload.sh
```

Build শুরু করুন:

```bash
./cloud-build.sh
```

প্রতিটি phase ও তার ফল দেখবেন, তারপর log-এর শেষ কয়েকটি line। আপনার জন্য নতুন একটি computer চালু হয়েছিল, আর সেটি এর মধ্যেই চলে গেছে।

- [ ] সব phase-এ লেখা `SUCCEEDED`

> **পরীক্ষার জন্য:** `install` বা `pre_build` ব্যর্থ হলে build শেষ হয়ে যায়। কিন্তু **`build`** ব্যর্থ হলেও `post_build` **চলে**। তাই `CODEBUILD_BUILD_SUCCEEDING` না দেখে `post_build`-এ কিছু publish করবেন না, বা `on-failure: ABORT` দিন।

## লেভেল 4: অনুমোদন সহ একটি pipeline

**লক্ষ্য:** একটি upload, আর বাকি সব নিজে থেকে একের পর এক ঘটে।

### ধাপ 4.1: নিরাপত্তার জাল

```bash
aws cloudwatch put-metric-alarm --alarm-name dva-lab-price-errors \
  --namespace AWS/Lambda --metric-name Errors --statistic Sum \
  --dimensions Name=FunctionName,Value=dva-lab-price \
    Name=Resource,Value=dva-lab-price:live \
  --period 60 --evaluation-periods 1 --threshold 1 \
  --comparison-operator GreaterThanOrEqualToThreshold --treat-missing-data notBreaching
```

এটি শুধু alias দিয়ে আসা error গোনে, অর্থাৎ শুধু সেগুলোই, যা গ্রাহকরা দেখে। এক মিনিটে একটি error-ই যথেষ্ট। ল্যাবের জন্য এটি ঠিক, কিন্তু বড় system-এর জন্য বেশি সংবেদনশীল।

### ধাপ 4.2: Pipeline-এর role

Pipeline এই সব কাজ আপনার হয়ে করে, তাই ল্যাবের সবচেয়ে লম্বা role এটিই:

Build-এর trust policy থেকে এর trust policy বানান:

```bash
sed 's/codebuild.amazonaws/codepipeline.amazonaws/' build-trust.json > pipeline-trust.json
```

Permission-এর policy লিখুন:

```bash
cat > pipeline-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "s3:GetObject", "s3:GetObjectVersion", "s3:GetObjectTagging",
        "s3:GetObjectVersionTagging", "s3:PutObject", "s3:PutObjectAcl"
      ],
      "Resource": "arn:aws:s3:::${BUCKET}/*"
    },
    {
      "Effect": "Allow",
      "Action": ["s3:GetBucketVersioning", "s3:GetBucketAcl", "s3:GetBucketLocation"],
      "Resource": "arn:aws:s3:::${BUCKET}"
    },
    {
      "Effect": "Allow",
      "Action": ["codebuild:StartBuild", "codebuild:BatchGetBuilds"],
      "Resource": "arn:aws:codebuild:${AWS_REGION}:${ACCOUNT_ID}:project/dva-lab-price"
    },
    {
      "Effect": "Allow",
      "Action": [
        "lambda:GetAlias", "lambda:GetFunctionConfiguration",
        "lambda:GetProvisionedConcurrencyConfig", "lambda:PublishVersion",
        "lambda:UpdateAlias", "lambda:UpdateFunctionCode"
      ],
      "Resource": [
        "arn:aws:lambda:${AWS_REGION}:${ACCOUNT_ID}:function:dva-lab-price",
        "arn:aws:lambda:${AWS_REGION}:${ACCOUNT_ID}:function:dva-lab-price:*"
      ]
    },
    {
      "Effect": "Allow",
      "Action": "cloudwatch:DescribeAlarms",
      "Resource": "arn:aws:cloudwatch:${AWS_REGION}:${ACCOUNT_ID}:alarm:*"
    },
    {
      "Effect": "Allow",
      "Action": ["logs:CreateLogGroup", "logs:CreateLogStream", "logs:PutLogEvents"],
      "Resource": "arn:aws:logs:${AWS_REGION}:${ACCOUNT_ID}:log-group:/*/codepipeline/dva-lab-price*"
    }
  ]
}
EOF
```

Role তৈরি করুন:

```bash
aws iam create-role --role-name dva-lab-pipeline-role --query Role.Arn \
  --assume-role-policy-document file://pipeline-trust.json
```

Policy-টি এতে যোগ করুন:

```bash
aws iam put-role-policy --role-name dva-lab-pipeline-role --policy-name pipeline \
  --policy-document file://pipeline-policy.json
```

### ধাপ 4.3: চারটি stage

```bash
cat > pipeline.json <<EOF
{
  "pipeline": {
    "name": "dva-lab-price",
    "pipelineType": "V2",
    "roleArn": "arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-pipeline-role",
    "artifactStore": { "type": "S3", "location": "${BUCKET}" },
    "stages": [
      {
        "name": "Source",
        "actions": [{
          "name": "Source",
          "actionTypeId": {
            "category": "Source", "owner": "AWS", "provider": "S3", "version": "1"
          },
          "configuration": {
            "S3Bucket": "${BUCKET}", "S3ObjectKey": "app.zip", "PollForSourceChanges": "false"
          },
          "outputArtifacts": [{ "name": "Code" }]
        }]
      },
      {
        "name": "Build",
        "actions": [{
          "name": "Build",
          "actionTypeId": {
            "category": "Build", "owner": "AWS", "provider": "CodeBuild", "version": "1"
          },
          "configuration": { "ProjectName": "dva-lab-price" },
          "inputArtifacts": [{ "name": "Code" }],
          "outputArtifacts": [{ "name": "Package" }]
        }]
      },
      {
        "name": "Approve",
        "actions": [{
          "name": "Approve",
          "actionTypeId": {
            "category": "Approval", "owner": "AWS", "provider": "Manual", "version": "1"
          }
        }]
      },
      {
        "name": "Deploy",
        "actions": [{
          "name": "Deploy",
          "actionTypeId": {
            "category": "Deploy", "owner": "AWS", "provider": "Lambda", "version": "1"
          },
          "configuration": {
            "FunctionName": "dva-lab-price",
            "FunctionAlias": "live",
            "DeployStrategy": "Canary20Percent5Minutes",
            "Alarms": "dva-lab-price-errors"
          },
          "inputArtifacts": [{ "name": "Package" }]
        }]
      }
    ]
  }
}
EOF
```

Artifact-গুলো অনুসরণ করুন: `Source` দেয় `Code`, `Build` তা থেকে বানায় `Package`, আর `Deploy` ঠিক সেই package-ই ব্যবহার করে। কিছুই দুবার build হয় না, তাই যা test হয়েছে তা-ই deploy হয়।

`Canary20Percent5Minutes` মানে: 5 মিনিট ধরে 20% request, তারপর বাকিটা। এর মধ্যে alarm বাজলে সব আগের জায়গায় ফিরে যায়।

এখন থেকে project তার code পাবে pipeline থেকে:

```bash
aws codebuild update-project --name dva-lab-price --source type=CODEPIPELINE \
  --artifacts type=CODEPIPELINE --query project.source.type
```

Pipeline তৈরি করুন:

```bash
sleep 10
aws codepipeline create-pipeline --cli-input-json file://pipeline.json \
  --query pipeline.version
```

এর প্রথম run-এর ID `run.txt`-এ রাখুন:

```bash
sleep 5
aws codepipeline list-pipeline-executions --pipeline-name dva-lab-price --max-results 1 \
  --query "pipelineExecutionSummaries[0].pipelineExecutionId" --output text > run.txt
```

নতুন pipeline নিজে থেকেই শুরু হয়, আপনার upload করা `app.zip` দিয়ে।

### ধাপ 4.4: দেখুন ও অনুমোদন দিন

`wait.sh` নামে এটি সেভ করুন। Pipeline-এর আপনাকে দরকার হওয়া পর্যন্ত, বা কাজ শেষ হওয়া পর্যন্ত এটি অপেক্ষা করে:

```bash
#!/bin/bash
id=$(cat run.txt)
while true; do
  sleep 5
  status=$(aws codepipeline get-pipeline-execution --pipeline-name dva-lab-price \
    --pipeline-execution-id "$id" --query pipelineExecution.status --output text)
  steps=$(aws codepipeline list-action-executions --pipeline-name dva-lab-price \
    --filter "pipelineExecutionId=$id" --output text \
    --query "reverse(actionExecutionDetails)[].[actionName, status]")
  [ "$status" != InProgress ] && break
  echo "$steps" | grep -q "Approve.*InProgress" && break
done
echo "$steps"
aws codepipeline list-action-executions --pipeline-name dva-lab-price \
  --filter "pipelineExecutionId=$id" --output text --query \
  "actionExecutionDetails[?status=='Failed'].output.executionResult.errorDetails.message"
```

এটি "হ্যাঁ" বলে, তারপর প্রথম গ্রাহকরা নতুন version-এ পৌঁছানো পর্যন্ত অপেক্ষা করে। `approve.sh` নামে এটি সেভ করুন:

```bash
#!/bin/bash
token=$(aws codepipeline get-pipeline-state --name dva-lab-price --output text --query \
  "stageStates[?stageName=='Approve'].actionStates[0].latestExecution.token")
aws codepipeline put-approval-result --pipeline-name dva-lab-price \
  --stage-name Approve --action-name Approve --token "$token" \
  --result "status=Approved,summary=Looks good" --query approvedAt > /dev/null
for _ in $(seq 40); do
  weights=$(aws lambda get-alias --function-name dva-lab-price --name live \
    --query "RoutingConfig.AdditionalVersionWeights" --output text)
  [ -n "$weights" ] && [ "$weights" != None ] && break
  sleep 3
done
```

```bash
chmod +x wait.sh approve.sh
./wait.sh
```

`Approve  InProgress`: pipeline আপনার জন্য অপেক্ষা করছে, সর্বোচ্চ 7 দিন। কোম্পানিতে এই সময়েই কেউ আগে একটি test system দেখে নেন। অনুমোদন দিন, আর canary শেষ হওয়া পর্যন্ত অপেক্ষা করুন:

```bash
./approve.sh
```

শেষ হওয়া পর্যন্ত অপেক্ষা করুন:

```bash
./wait.sh
```

10টি request পাঠান:

```bash
./traffic.sh 10
```

- [ ] চারটি action-ই সফল, আর version 3 উত্তর দিচ্ছে

## লেভেল 5: দুটি release

**লক্ষ্য:** দেখা, pipeline কীভাবে ফিরিয়ে দেয়, আর কীভাবে পৌঁছে দেয়।

এটি `release.sh` নামে সেভ করুন:

```bash
#!/bin/bash
./upload.sh
aws codepipeline start-pipeline-execution --name dva-lab-price \
  --query pipelineExecutionId --output text > run.txt
./wait.sh
```

### ধাপ 5.1: একটি test "না" বলে

ছাড় বেড়ে 20% হলো। আপনি code বদলালেন, কিন্তু test-এর কথা ভুলে গেলেন:

::: python
```bash
perl -pi -e 's/PERCENT = 10/PERCENT = 20/' price.py
```
:::

::: node
```bash
perl -pi -e 's/PERCENT = 10/PERCENT = 20/' price.mjs
```
:::

::: rust
```bash
perl -pi -e 's/PERCENT: u64 = 10/PERCENT: u64 = 20/' src/bin/price.rs
```
:::

Release করুন:

```bash
chmod +x release.sh
./release.sh
```

গ্রাহকরা কী পাচ্ছেন, দেখুন:

```bash
./traffic.sh 5
```

Build ব্যর্থ হয়েছে `PRE_BUILD`-এ। কারও কাছে অনুমোদন চাওয়াই হয়নি, আর গ্রাহকরা এখনো version 3 পাচ্ছেন। Pipeline এর জন্যই।

### ধাপ 5.2: Test ঠিক করুন

::: python
```bash
perl -pi -e 's/9000/8000/' test_price.py
```
:::

::: node
```bash
perl -pi -e 's/9000/8000/' price.test.mjs
```
:::

::: rust
```bash
perl -pi -e 's/9000/8000/' src/bin/price.rs
```
:::

আবার release করুন:

```bash
./release.sh
```

অনুমোদন দিন, আর canary চলতে থাকা অবস্থায় সঙ্গে সঙ্গে গ্রাহক পাঠান:

```bash
./approve.sh
./traffic.sh 40
```

শেষ হওয়া পর্যন্ত অপেক্ষা করুন:

```bash
./wait.sh
```

আবার গ্রাহক পাঠান:

```bash
./traffic.sh 10
```

এই ভালো release-এর ID রাখুন:

```bash
cp run.txt good.txt
```

প্রথম গণনায় দুটি version-ই দেখা যায়, পুরোনোটি প্রায় 80% উত্তর দেয়। 5 মিনিট পর সব যায় version 4-এ। এই ভালো release-এর ID `good.txt`-এ রেখেছেন, পরে লাগবে।

- [ ] ভুল release অনুমোদনের আগেই থেমে গেছে
- [ ] Canary নিজের চোখে দেখেছেন

## লেভেল 6: যে ভুল কোনো test ধরে না

**লক্ষ্য:** Alarm-কে আপনাকে বাঁচাতে দেওয়া।

Marketing একটি coupon চায়: `SUMMER` দিলে গ্রাহক AU$5 কম দেবেন। নতুন code ও তার test তাড়াতাড়ি লেখা হলো। সব test-ই একটি coupon পাঠায়, কারণ পরিবর্তনটি তো তা নিয়েই:

::: python
এটি `price.py` নামে সেভ করুন:

```python
import os

PERCENT = 20


def handler(event, context):
    cents = event["cents"]
    if cents >= 10000:
        cents -= cents * PERCENT // 100
    if event["coupon"].upper() == "SUMMER":
        cents -= 500
    return {"version": os.environ.get("AWS_LAMBDA_FUNCTION_VERSION"), "cents": cents}
```

এটি `test_price.py` নামে সেভ করুন:

```python
import unittest

from price import handler


class PriceTest(unittest.TestCase):
    def test_coupon(self):
        order = {"cents": 9999, "coupon": "summer"}
        self.assertEqual(handler(order, None)["cents"], 9499)

    def test_other_coupon(self):
        order = {"cents": 10000, "coupon": "WINTER"}
        self.assertEqual(handler(order, None)["cents"], 8000)
```
:::

::: node
এটি `price.mjs` নামে সেভ করুন:

```javascript
const PERCENT = 20;

export const handler = async ({ cents, coupon }) => {
  const off = cents >= 10000 ? Math.floor((cents * PERCENT) / 100) : 0;
  const extra = coupon.toUpperCase() === "SUMMER" ? 500 : 0;
  return { version: process.env.AWS_LAMBDA_FUNCTION_VERSION, cents: cents - off - extra };
};
```

এটি `price.test.mjs` নামে সেভ করুন:

```javascript
import assert from "node:assert/strict";
import { test } from "node:test";
import { handler } from "./price.mjs";

test("a coupon", async () => {
  assert.equal((await handler({ cents: 9999, coupon: "summer" })).cents, 9499);
});

test("another coupon", async () => {
  assert.equal((await handler({ cents: 10000, coupon: "WINTER" })).cents, 8000);
});
```
:::

::: rust
এটি `src/bin/price.rs` নামে সেভ করুন:

```rust
use std::env;

use lambda_runtime::{Error, LambdaEvent, run, service_fn};
use serde_json::{Value, json};

const PERCENT: u64 = 20;

fn price(event: &Value) -> Result<u64, Error> {
    let cents = event["cents"].as_u64().ok_or("no cents")?;
    let coupon = event["coupon"].as_str().ok_or("no coupon")?;
    let off = if cents >= 10000 { cents * PERCENT / 100 } else { 0 };
    let extra = if coupon.eq_ignore_ascii_case("summer") { 500 } else { 0 };
    Ok(cents - off - extra)
}

async fn handler(event: LambdaEvent<Value>) -> Result<Value, Error> {
    let version = env::var("AWS_LAMBDA_FUNCTION_VERSION")?;
    Ok(json!({ "version": version, "cents": price(&event.payload)? }))
}

#[tokio::main]
async fn main() -> Result<(), Error> {
    run(service_fn(handler)).await
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn coupon() {
        let order = json!({ "cents": 9999, "coupon": "summer" });
        assert_eq!(price(&order).unwrap(), 9499);
    }

    #[test]
    fn other_coupon() {
        let order = json!({ "cents": 10000, "coupon": "WINTER" });
        assert_eq!(price(&order).unwrap(), 8000);
    }
}
```
:::

ভুলটি দেখতে পাচ্ছেন? Test-গুলো পায় না। Release করুন:

```bash
./release.sh
```

অনুমোদন দিন, আর canary চলতে থাকা অবস্থায় সঙ্গে সঙ্গে গ্রাহক পাঠান:

```bash
./approve.sh
./traffic.sh 60
```

শেষ হওয়া পর্যন্ত অপেক্ষা করুন:

```bash
./wait.sh
```

বেশির ভাগ গ্রাহকের কোনো coupon নেই, আর তাঁদের ক্ষেত্রে version 5 ভেঙে পড়ে। Alarm বাজে, আর deployment শেষ হয় `Failed` হয়ে। দেখুন কী রইল:

Alarm-এর history:

```bash
aws cloudwatch describe-alarm-history --alarm-name dva-lab-price-errors \
  --history-item-type StateUpdate --query "AlarmHistoryItems[].HistorySummary"
```

Alias:

```bash
aws lambda get-alias --function-name dva-lab-price --name live \
  --query "[FunctionVersion, RoutingConfig]"
```

গ্রাহকরা যা পাচ্ছেন:

```bash
./traffic.sh 20
```

Alias আবার version 4-এর দিকে তাকিয়ে আছে, আর কেউ error দেখছে না। এক বা দুই মিনিট ধরে প্রায় পাঁচ ভাগের এক ভাগ গ্রাহক সমস্যায় পড়েছেন। All-at-once release হলে কেউ টের না পাওয়া পর্যন্ত **সবাই** পড়তেন।

> **Alarm-এর traffic লাগে।** Request না থাকলে error-ও নেই, আর খারাপ version-টি পার হয়ে যেত। রাতে কম গ্রাহক আসে এমন system-এ canary চলার সময় নিজেই test request পাঠান।

### ঠিক করুন

আগে যে test-টি ছিল না সেটি, তারপর code:

::: python
```bash
cat >> test_price.py <<EOF

    def test_no_coupon(self):
        self.assertEqual(handler({"cents": 9999}, None)["cents"], 9999)
EOF
```

Test চালান:

```bash
./test.sh
```

Code ঠিক করুন:

```bash
perl -pi -e 's/event\["coupon"\]/event.get("coupon", "")/' price.py
```

Test আবার চালান:

```bash
./test.sh
```
:::

::: node
```bash
cat >> price.test.mjs <<EOF

test("no coupon", async () => {
  assert.equal((await handler({ cents: 9999 })).cents, 9999);
});
EOF
```

Test চালান:

```bash
./test.sh
```

Code ঠিক করুন:

```bash
perl -pi -e 's/cents, coupon \}/cents, coupon = "" }/' price.mjs
```

Test আবার চালান:

```bash
./test.sh
```
:::

::: rust
```bash
cat >> src/bin/price.rs <<EOF

#[test]
fn no_coupon() {
    assert_eq!(price(&json!({ "cents": 9999 })).unwrap(), 9999);
}
EOF
```

Test চালান:

```bash
./test.sh
```

Code ঠিক করুন:

```bash
perl -pi -e 's/ok_or\("no coupon"\)\?/unwrap_or_default()/' src/bin/price.rs
```

Test আবার চালান:

```bash
./test.sh
```
:::

প্রথমবার ব্যর্থ হয়: এখন একটি test ভুলটি চেনে। দ্বিতীয়বার পাস করে। Alarm আবার শান্ত হওয়া পর্যন্ত অপেক্ষা করুন, তারপর release করুন:

```bash
while [ "$(aws cloudwatch describe-alarms --alarm-names dva-lab-price-errors \
  --query 'MetricAlarms[0].StateValue' --output text)" = ALARM ]; do sleep 10; done
```

সংশোধনটি release করুন:

```bash
./release.sh
```

অনুমোদন দিন, আর canary চলতে থাকা অবস্থায় সঙ্গে সঙ্গে গ্রাহক পাঠান:

```bash
./approve.sh
./traffic.sh 40
```

শেষ হওয়া পর্যন্ত অপেক্ষা করুন:

```bash
./wait.sh
```

আবার গ্রাহক পাঠান:

```bash
./traffic.sh 10
```

- [ ] Alarm আপনাকে ছাড়াই version 4 ফিরিয়ে এনেছে
- [ ] ভুলটির জন্য এখন একটি test আছে

## লেভেল 7: ফেরার পথ

**লক্ষ্য:** সুস্থ, কিন্তু অনাকাঙ্ক্ষিত একটি release ফিরিয়ে নেওয়া।

কোনো error নেই, কিন্তু coupon-টি ঘোষণা করা হয়েছিল আগামী সপ্তাহের জন্য। কোনো alarm তা জানতে পারে না। `Deploy` stage-কে ভালো release-টিতে ফিরিয়ে নিন:

```bash
aws codepipeline rollback-stage --pipeline-name dva-lab-price --stage-name Deploy \
  --target-pipeline-execution-id "$(cat good.txt)" \
  --query pipelineExecutionId --output text > run.txt
```

শেষ হওয়া পর্যন্ত অপেক্ষা করুন:

```bash
./wait.sh
```

10টি request পাঠান:

```bash
./traffic.sh 10
```

Pipeline **পুরোনো package**-টি আবার deploy করেছে, নতুন build ছাড়াই। Lambda-র version নম্বর শুধু বাড়ে, তাই পুরোনো code-এর এখন নতুন নম্বর।

| পরিস্থিতি | ফেরার পথ |
| --- | --- |
| Canary চলার সময় error | Alarm নিজেই করে |
| সুস্থ, কিন্তু অনাকাঙ্ক্ষিত | `rollback-stage`, বা alias-কে পুরোনো version-এর দিকে ফেরানো |
| Canary-র পরে ভাঙা | একই। স্বয়ংক্রিয়ভাবে চাইলে একটি **On Success** condition, যা আরও কিছুক্ষণ একটি alarm-এ নজর রাখে |
| `Deploy` stage নিজেই ব্যর্থ হয় | স্বয়ংক্রিয়: stage-এ `onFailure` ও `ROLLBACK` |
| কোনো ধাপ দুর্ঘটনায় ব্যর্থ, যেমন network error | `retry-stage-execution`, নতুন release ছাড়াই |

### কৌশল বেছে নিন

| কৌশল | কী ঘটে | কোথায় |
| --- | --- | --- |
| **All at once** | এক মুহূর্তে সব বদলে যায় | Test system |
| **Canary** | ছোট একটি অংশ, অপেক্ষা, তারপর বাকিটা | Lambda, ECS |
| **Linear** | সমান ধাপ, যেমন প্রতি মিনিটে 10% | Lambda, ECS |
| **Rolling** | একবারে কয়েকটি server, জায়গায় রেখেই | EC2, ECS |
| **Blue/green** | নতুন version পুরোনোটির পাশে দাঁড়ায়, তারপর traffic বদলে যায় | EC2, ECS। CodeDeploy তার Lambda deployment-কেও blue/green বলে |

### CodeDeploy কোথায় মানায়

**CodeDeploy** Lambda ও ECS-এর জন্য একইভাবে traffic সরায়। EC2-তে এটি server update করে: একটি একটি করে, অর্ধেক করে, বা সব একসঙ্গে। `DeploymentPreference` লিখলে SAM CodeDeploy-ই ব্যবহার করে। Pipeline-এর setting-এর বদলে এর একটি file আছে। পড়ুন, চালাতে হবে না:

```yaml
version: 0.0
Resources:
  - price:
      Type: AWS::Lambda::Function
      Properties:
        Name: dva-lab-price
        Alias: live
        CurrentVersion: "4"
        TargetVersion: "5"
Hooks:
  - BeforeAllowTraffic: check-before
  - AfterAllowTraffic: check-after
```

- এটি AppSpec file। EC2-তে এর নাম হতেই হবে **`appspec.yml`**। `buildspec.yml`-এর সঙ্গে গুলিয়ে ফেলবেন না।
- **Hook** হলো এমন function, যা নতুন version পরীক্ষা করে। `BeforeAllowTraffic` চলে কোনো গ্রাহক দেখার **আগে**, আর `AfterAllowTraffic` চলে বদলের পরে। প্রথমটি থাকলে একজন গ্রাহকও অসন্তুষ্ট না হয়েই coupon-এর ভুলটি ধরা পড়ত।
- কৌশলের একটি নাম থাকে, যেমন `CodeDeployDefault.LambdaCanary10Percent5Minutes`।
- EC2-তে hook হলো script, যেমন `ApplicationStop`, `BeforeInstall`, `ApplicationStart` ও `ValidateService`। `ApplicationStop` আসে **আগের** release থেকে।

### Pipeline-এর চারপাশের আরও দুটি tool

এগুলো চালাতে হবে না, তবে পরীক্ষায় নাম আসে:

| Tool | কী করে | মনে রাখুন |
| --- | --- | --- |
| **AWS CodeArtifact** | pip, npm, Maven ইত্যাদির package রাখে, আপনার নিজের ও public package-এর copy | `aws codeartifact login --tool pip …` সর্বোচ্চ 12 ঘণ্টার জন্য sign in করে। Build-এ এটি `pre_build`-এ চালান, আর build-এর role-কে permission দিন। |
| **AWS AppConfig** | নতুন release **ছাড়াই** setting ও feature flag বদলায়, ধাপে ধাপে, আর alarm বাজলে ফিরে যায় | Flag থাকলে coupon আজ release করে আগামী সপ্তাহে চালু করা যেত |

- [ ] পুরোনো দাম ফিরে এসেছে, নতুন version নম্বরে
- [ ] কোন file কোন service-এর, বলতে পারেন

## কিছু ভুল হলে

| যা দেখছেন | সম্ভাব্য কারণ | যা করবেন |
| --- | --- | --- |
| `YAML_FILE_ERROR` | `buildspec.yml` source-এর একেবারে ওপরের স্তরে নেই | `unzip -l` দিয়ে `app.zip`-এর ভেতরে দেখুন |
| `no matching artifact paths found` | `base-directory` বা `files` মিলছে না | নিজে `./build.sh` চালিয়ে `dist`-এ দেখুন |
| `./test.sh`-এর জন্য `Permission denied` | File-টি executable নয় | `chmod +x`, তারপর আবার upload |
| Build-এ `AccessDenied` | **Build**-এর role-এ permission নেই | `dva-lab-build-role`-এ যোগ করুন, pipeline-এ নয় |
| `Deploy`-এ `AccessDenied` | **Pipeline**-এর role-এ নেই | `dva-lab-pipeline-role`-এ যোগ করুন |
| `InvalidApprovalTokenException` | Token-টি আগের একটি run-এর | State আবার পড়ুন |
| খারাপ version canary পার হয়ে গেছে | Traffic ছিল না, বা alarm ভুল metric দেখছে | Request পাঠান, আর alarm-এর dimension দেখুন |
| Deployment সঙ্গে সঙ্গে ব্যর্থ হয় | Alarm আগে থেকেই `ALARM` অবস্থায় | `OK` হওয়া পর্যন্ত অপেক্ষা করুন |
| দুটি upload, কিন্তু release হলো একটি | `SUPERSEDED` mode অপেক্ষমাণ run-কে টপকে যায় | প্রতিটি run পৌঁছাতেই হলে `QUEUED` ব্যবহার করুন |

## Clean up

`~/dva-cicd-lab` folder থেকে এটি চালান। শুধু ল্যাবের তৈরি জিনিসই মুছবে। কোনো লেভেল বাদ দিয়ে থাকলে তার "not found" message উপেক্ষা করুন।

```bash
source lab.env
aws codepipeline delete-pipeline --name dva-lab-price
aws codebuild delete-project --name dva-lab-price
aws cloudwatch delete-alarms --alarm-names dva-lab-price-errors
aws lambda delete-function --function-name dva-lab-price
for group in /aws/lambda/dva-lab-price /aws/codebuild/dva-lab-price \
  /aws/codepipeline/dva-lab-price; do
  aws logs delete-log-group --log-group-name "$group"
done
aws iam detach-role-policy --role-name dva-lab-price-role \
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
aws iam delete-role-policy --role-name dva-lab-build-role --policy-name build
aws iam delete-role-policy --role-name dva-lab-pipeline-role --policy-name pipeline
for role in price build pipeline; do
  aws iam delete-role --role-name "dva-lab-$role-role"
done
```

Bucket-এ আপনার code-এর **প্রতিটি version** থাকে। সব মুছুন, তারপর bucket:

```bash
aws s3api list-object-versions --bucket "$BUCKET" --output json \
  --query '{Objects: Versions[].{Key: Key, VersionId: VersionId}}' > old.json
aws s3api delete-objects --bucket "$BUCKET" --delete file://old.json --query Errors
aws s3api delete-bucket --bucket "$BUCKET"
```

এবার যাচাই করুন যে কিছু বাকি নেই:

```bash
aws codepipeline list-pipelines --query "pipelines[?starts_with(name, 'dva-lab')].name"
aws codebuild list-projects --query "projects[?starts_with(@, 'dva-lab')]"
aws lambda list-functions \
  --query "Functions[?starts_with(FunctionName, 'dva-lab')].FunctionName"
aws iam list-roles --query "Roles[?starts_with(RoleName, 'dva-lab')].RoleName"
aws s3api list-buckets --query "Buckets[?starts_with(Name, 'dva-lab')].Name"
rm -f lab.env old.json
```

পাঁচটিই খালি আসার কথা, যদি না অন্য ল্যাবের resource থেকে থাকে।

- [ ] ল্যাবের কোনো pipeline, project, function, role বা bucket বাকি নেই

## Flashcards

- Lambda alias কী? :: একটি নাম, যা একটি version-এর দিকে তাকিয়ে থাকে। Release বা rollback শুধু বদলায় এটি কোন দিকে তাকাবে।
- একটি alias কয়টি version-এর মধ্যে traffic ভাগ করতে পারে? :: দুটি, আর দুটিই publish করা হতে হবে।
- CodeBuild-এর phase-গুলো কোন ক্রমে চলে? :: `install`, `pre_build`, `build`, `post_build`
- `build` ব্যর্থ হলে `post_build` কি চলে? :: হ্যাঁ। `CODEBUILD_BUILD_SUCCEEDING` দেখুন, বা `on-failure: ABORT` দিন।
- Buildspec-এর `artifacts` কী বলে? :: Build কোন কোন file হস্তান্তর করবে
- Pipeline তার artifact কোথায় রাখে? :: একটি S3 bucket-এ, যার নাম artifact store
- Pipeline কীভাবে একজন মানুষের জন্য অপেক্ষা করে? :: Manual approval action দিয়ে, default-এ সর্বোচ্চ 7 দিন
- Canary deployment কী? :: আগে traffic-এর ছোট একটি অংশ, তারপর অপেক্ষা, তারপর বাকিটা একবারে
- Linear deployment কী? :: Traffic সমান বিরতিতে সমান ধাপে সরে।
- নতুন version খারাপ, deployment তা কীভাবে টের পায়? :: একটি CloudWatch alarm বাজে, আর traffic ফিরে যায়।
- `buildspec.yml` না `appspec.yml`? :: প্রথমটি CodeBuild-এর, দ্বিতীয়টি CodeDeploy-এর।
- `BeforeAllowTraffic` hook কীসের জন্য? :: গ্রাহকদের কাছে পৌঁছানোর আগেই নতুন version পরীক্ষা করতে
- একটি ধাপ দুর্ঘটনায় ব্যর্থ হয়েছে। এখন? :: `retry-stage-execution`, নতুন release ছাড়াই

## Sources

- [Lambda aliases with two versions](https://docs.aws.amazon.com/lambda/latest/dg/configuring-alias-routing.html)
- [buildspec reference](https://docs.aws.amazon.com/codebuild/latest/userguide/build-spec-ref.html)
- [How CodeBuild moves from phase to phase](https://docs.aws.amazon.com/codebuild/latest/userguide/view-build-details-phases.html)
- [Lambda deploy action](https://docs.aws.amazon.com/codepipeline/latest/userguide/action-reference-LambdaDeploy.html)
- [Approvals](https://docs.aws.amazon.com/codepipeline/latest/userguide/approvals-approve-or-reject.html)
- [Rolling back a stage](https://docs.aws.amazon.com/codepipeline/latest/userguide/stage-rollback.html)
- [Deployment configurations in CodeDeploy](https://docs.aws.amazon.com/codedeploy/latest/userguide/deployment-configurations.html)
- [AppSpec hooks](https://docs.aws.amazon.com/codedeploy/latest/userguide/reference-appspec-file-structure-hooks.html)

## Question 1

**Domain:** Testing and Deployment
**Topic:** Buildspec phases

একটি buildspec `build`-এ test চালায়, আর `post_build`-এ image-টি Amazon ECR-এ push করে। একদিন test ব্যর্থ হলো, তবু image push হয়ে গেল।

কারণ কী?

- A. Test ভুল Region-এ চলেছে
- B. ব্যর্থ `build`-এর পরেও `post_build` চলে
- C. Service role-এর permission বেশি
- D. Artifact store ভরে গিয়েছিল

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** `build` ব্যর্থ হলেও CodeBuild `post_build`-এ যায়। `CODEBUILD_BUILD_SUCCEEDING` দেখা, `on-failure: ABORT` দেওয়া, বা test `pre_build`-এ চালানো তা ঠেকায়। কোন phase চলবে, তা Region, permission বা artifact store ঠিক করে না।

</details>

## Question 2

**Domain:** Testing and Deployment
**Topic:** Canary

একটি team চায়, Lambda function-এর নতুন version 5 মিনিট ধরে 10% traffic পাক, তারপর সবটা। Error বাড়লে কারও কিছু না করেই পুরোনো version ফিরে আসতে হবে।

Team-টির কী ব্যবহার করা উচিত?

- A. All-at-once deployment ও একটি dashboard
- B. অন্য Region-এ দ্বিতীয় একটি function
- C. একটি CloudWatch alarm সহ canary deployment
- D. প্রতি মিনিটে 10% করে linear deployment

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Canary আগে ছোট একটি অংশ সরায়, অপেক্ষার পর বাকিটা, আর alarm rollback চালু করে। Linear deployment অনেকগুলো সমান ধাপে traffic সরায়। All at once সবাইকে একসঙ্গে প্রভাবিত করে, আর dashboard দেখার জন্য মানুষ লাগে। অন্য Region traffic ভাগ করে না।

</details>

## Question 3

**Domain:** Testing and Deployment
**Topic:** Aliases

Client-রা `live` alias দিয়ে একটি Lambda function call করে। একটি release-এর পর দেখা গেল version 8 ভুল। Version 7 ঠিক ছিল।

ফেরার সবচেয়ে দ্রুত (FASTEST) পথ কোনটি?

- A. `live` alias-কে version 7-এর দিকে ফেরানো
- B. পুরোনো code `$LATEST`-এ upload করা
- C. Version 8 মুছে ফেলা
- D. প্রতিটি client-কে version 7-এর ARN দেওয়া

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Alias-এর পরিবর্তন কয়েক মুহূর্তেই কাজ করে, আর কিছু build করতে হয় না। `$LATEST`-এ upload করলে alias কোন দিকে তাকায় তা বদলায় না। কোনো alias ব্যবহার করলে সেই version মোছা যায় না। সব client বদলানো ধীর, আর alias ঠিক এটিই এড়ায়।

</details>

## Question 4

**Domain:** Security
**Topic:** Roles in a pipeline

একটি pipeline-এর `Build` stage ব্যর্থ হলো। Build log-এ Parameter Store থেকে একটি parameter পড়ার জন্য `AccessDenied` লেখা। Developer নিজে parameter-টি পড়তে পারেন।

কোন identity-র permission দরকার?

- A. Developer-এর IAM user
- B. Pipeline-এর service role
- C. Lambda function-এর execution role
- D. CodeBuild project-এর service role

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Build-এর ভেতরের command চলে project-এর service role দিয়ে। Pipeline-এর role শুধু build শুরু করে। Execution role চলমান function-এর, আর build-এ developer-এর কোনো ভূমিকাই নেই।

</details>

## Question 5

**Domain:** Troubleshooting and Optimization
**Topic:** Canary without traffic

Function-এর error-এর ওপর alarm সহ একটি canary deployment রাত 3টায় চলল আর সফল হলো। সকাল 9টায় নতুন version-এর সব request ব্যর্থ হচ্ছে।

Alarm কাজে না আসার সবচেয়ে সম্ভাব্য (MOST likely) কারণ কী?

- A. Alarm রাতে কাজ করে না
- B. Canary চলার সময় প্রায় কোনো request ছিল না, তাই গোনার মতো error-ও ছিল না
- C. Canary সব সময় শুধু পুরোনো version-এ traffic পাঠায়
- D. Function-এর memory বেশি ছিল

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Request না থাকলে metric খালি থাকে, আর alarm চুপ থাকে। Canary চলার সময় test request, বা একটি `BeforeAllowTraffic` hook, ভুলটি ধরতে পারত। Canary নতুন version-এও traffic-এর একটি অংশ পাঠায়। Alarm-এর জন্য memory বা দিনের সময়ের কোনো গুরুত্ব নেই।

</details>
