# CI/CD lab: from zero to advanced

**Domains:** Testing and Deployment, Development with AWS Services, Troubleshooting and Optimization

In this lab you build a pipeline for a small price calculator: it tests, packages, waits for your approval, and then moves the traffic over step by step. Then you release a mistake that passes every test, and watch an alarm bring the old version back. The code comes in **Python, Node.js and Rust**: choose the one you like.

```flow
**Levels 1 to 2:** versions, an alias, and a canary by hand
**Level 3:** CodeBuild runs your tests
**Level 4:** a pipeline with an approval
**Level 5:** a release that a test stops, and one that arrives
**Levels 6 to 7:** a mistake that no test notices, and the ways back
```

## Objectives

- [ ] Explain why an alias makes releases and rollbacks quick
- [ ] Write a `buildspec.yml`, and find out which phase failed
- [ ] Connect source, build, approval and deployment in CodePipeline
- [ ] Release to a small part of the traffic, with an alarm as the safety net
- [ ] Bring back an earlier release
- [ ] Choose between all-at-once, canary, linear, rolling and blue/green

## Level 0: Get ready

### What you need

- An AWS account that you use for learning, never one that runs real systems
- An IAM identity that may manage Lambda, IAM roles, S3, CodeBuild, CodePipeline, CloudWatch and logs. Don't use the root user.
- AWS CLI version 2, `zip`, and a terminal running bash or zsh. On Windows, use WSL.

> **Choose your language** with the tabs on any code block: Python, Node.js or Rust. The code changes, and the AWS commands stay the same. Stay with one language until the end.

::: python
You need Python 3.13 or later.
:::

::: node
You need Node.js 22 or later. It includes a test runner.
:::

::: rust
Install [Rust](https://www.rust-lang.org/tools/install) and [Cargo Lambda](https://www.cargo-lambda.info/guide/installation.html). Check both with `cargo lambda --version`.
:::

> **Cost:** every month, the first 100 build minutes and the first 100 minutes of pipeline actions are free. This lab uses about half of that. After that, a build minute costs US$0.004 and an action minute US$0.002 in Singapore. Waiting for an approval is free. The alarm costs about US$0.10 for a whole month, and you delete it today.

### Step 0.1: Make a folder and a settings file

```bash
mkdir -p ~/dva-cicd-lab
cd ~/dva-cicd-lab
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

Add the name of a bucket to `lab.env`, and load the settings:

```bash
echo 'export BUCKET=dva-lab-cicd-${ACCOUNT_ID}-${AWS_REGION}' >> lab.env
source lab.env
```

Check which account and identity you are using:

```bash
aws sts get-caller-identity
```

If the ARN ends in `:root`, stop and switch to another identity.

Create the bucket:

```bash
aws s3api create-bucket --bucket "$BUCKET" --query Location \
  --create-bucket-configuration "LocationConstraint=$AWS_REGION"
```

Turn on versioning:

```bash
aws s3api put-bucket-versioning --bucket "$BUCKET" \
  --versioning-configuration Status=Enabled
```

Versioning is needed because the pipeline has to know which version of your code it works with.

> **Each time you open a new terminal**, run `cd ~/dva-cicd-lab` and then `source lab.env`.

### Step 0.2: The function, its tests and its build

The rule: orders of AU$100 or more get 10% off. Amounts are in cents.

::: python
Save this as `price.py`:

```python
import os

PERCENT = 10


def handler(event, context):
    cents = event["cents"]
    if cents >= 10000:
        cents -= cents * PERCENT // 100
    return {"version": os.environ.get("AWS_LAMBDA_FUNCTION_VERSION"), "cents": cents}
```

Save this as `test_price.py`:

```python
import unittest

from price import handler


class PriceTest(unittest.TestCase):
    def test_small_order(self):
        self.assertEqual(handler({"cents": 9999}, None)["cents"], 9999)

    def test_big_order(self):
        self.assertEqual(handler({"cents": 10000}, None)["cents"], 9000)
```

Save this as `test.sh`:

```bash
#!/bin/bash
set -e
python3 -m unittest
```

Save this as `build.sh`:

```bash
#!/bin/bash
set -e
rm -rf dist
mkdir dist
cp price.py dist/
```
:::

::: node
Save this as `price.mjs`:

```javascript
const PERCENT = 10;

export const handler = async ({ cents }) => {
  const off = cents >= 10000 ? Math.floor((cents * PERCENT) / 100) : 0;
  return { version: process.env.AWS_LAMBDA_FUNCTION_VERSION, cents: cents - off };
};
```

Save this as `price.test.mjs`:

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

Save this as `test.sh`:

```bash
#!/bin/bash
set -e
node --test
```

Save this as `build.sh`:

```bash
#!/bin/bash
set -e
rm -rf dist
mkdir dist
cp price.mjs dist/
```
:::

::: rust
Save this as `Cargo.toml`:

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

Save this as `src/bin/price.rs`:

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

Save this as `test.sh`:

```bash
#!/bin/bash
set -e
cargo test --quiet
```

Save this as `build.sh`:

```bash
#!/bin/bash
set -e
cargo lambda build --release --arm64
rm -rf dist
mkdir dist
cp target/lambda/price/bootstrap dist/
```

The first build takes a few minutes, and later ones are quick.
:::

Run the tests:

```bash
chmod +x test.sh build.sh
./test.sh
```

Build the package:

```bash
./build.sh
```

The pipeline will use exactly these two scripts. So you can always try on your own computer what the build would do.

- [ ] The tests pass, and `dist` contains the function

## Level 1: Versions and an alias

**Goal:** give your callers an address that never changes.

Write the trust policy, which lets Lambda use the role:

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

Create the role:

```bash
aws iam create-role --role-name dva-lab-price-role --query Role.Arn \
  --assume-role-policy-document file://lambda-trust.json
```

Let the function write logs:

```bash
aws iam attach-role-policy --role-name dva-lab-price-role \
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
```

Zip the code and create the function, once the new role is ready:

```bash
sleep 10
(cd dist && zip -qr ../function.zip .)
aws lambda create-function --function-name dva-lab-price --query FunctionName \
  --runtime "$RUNTIME" --architectures arm64 --handler price.handler \
  --role "arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-price-role" \
  --zip-file fileb://function.zip --timeout 10 --memory-size 256
```

Wait until the function is active:

```bash
aws lambda wait function-active-v2 --function-name dva-lab-price
```

Publish version 1:

```bash
aws lambda publish-version --function-name dva-lab-price --query Version
```

Create the alias `live`, and point it at version 1:

```bash
aws lambda create-alias --function-name dva-lab-price --name live \
  --function-version 1 --query AliasArn
```

- A **version** is a photo of code and settings. It never changes again.
- `$LATEST` is the only place where you can edit.
- An **alias** is a name that points to a version. Your callers use `dva-lab-price:live`, and never notice which version is behind it.

- [ ] The alias `live` points to version 1

## Level 2: A canary by hand

**Goal:** give a new version only a small part of the traffic.

Save this as `traffic.sh`. It plays the part of your customers, and counts who answered:

```bash
#!/bin/bash
seq "$1" | xargs -P 5 -I{} aws lambda invoke --function-name dva-lab-price:live \
  --payload '{"cents": 20000}' --cli-binary-format raw-in-base64-out \
  --query '[ExecutedVersion, FunctionError]' --output text /dev/null | sort | uniq -c
```

Version 2 gets more memory. Send a quarter of the requests to it:

Allow the script to run:

```bash
chmod +x traffic.sh
```

Raise the memory to 512 MB:

```bash
aws lambda update-function-configuration --function-name dva-lab-price \
  --memory-size 512 --query MemorySize
```

Wait for the update to finish:

```bash
aws lambda wait function-updated-v2 --function-name dva-lab-price
```

Publish version 2:

```bash
aws lambda publish-version --function-name dva-lab-price --query Version
```

Give it 25% of the requests:

```bash
aws lambda update-alias --function-name dva-lab-price --name live \
  --routing-config 'AdditionalVersionWeights={2=0.25}' --query RoutingConfig
```

Send 40 requests:

```bash
./traffic.sh 40
```

The columns are the number of answers, the version and the error. `None` is good news. You won't get exactly 10 answers from version 2: chance decides for each request, and 40 requests are few.

Version 2 works, so it gets everything:

```bash
aws lambda update-alias --function-name dva-lab-price --name live \
  --function-version 2 --routing-config 'AdditionalVersionWeights={}' --query FunctionVersion
```

Send 10 requests:

```bash
./traffic.sh 10
```

A rollback would be the same command with `1`. Nothing is built or uploaded, so it takes a second. That's why every deployment tool for Lambda works with an alias.

- [ ] For a moment, two versions answered
- [ ] You can say what a rollback would be

> **For the exam:** an alias can split traffic between **two** versions at most. Both must be published, so `$LATEST` isn't allowed.

## Level 3: CodeBuild runs your tests

**Goal:** let a clean computer decide whether your code is good.

### Step 3.1: The recipe

::: python
Save this as `buildspec.yml`:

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
Save this as `buildspec.yml`:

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
Save this as `buildspec.yml`:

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

- **`runtime-versions`** chooses the language's version.
- **`pre_build`** tests. If it fails, `build` never starts.
- **`artifacts`** says what is left at the end: the files in `dist`, without the folder itself.

### Step 3.2: A role and a project

The build may write its own logs and use this one bucket, nothing else:

Write the trust policy:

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

Write the policy with the permissions:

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

Write the settings of the project:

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

Create the role:

```bash
aws iam create-role --role-name dva-lab-build-role --query Role.Arn \
  --assume-role-policy-document file://build-trust.json
```

Attach the policy to it:

```bash
aws iam put-role-policy --role-name dva-lab-build-role --policy-name build \
  --policy-document file://build-policy.json
```

Create the project, once the new role is ready:

```bash
sleep 10
aws codebuild create-project --cli-input-json file://project.json --query project.arn
```

### Step 3.3: The first build

Save this as `upload.sh`:

```bash
#!/bin/bash
rm -f app.zip
zip -qr app.zip $FILES
aws s3 cp app.zip "s3://$BUCKET/app.zip" --quiet
```

Save this as `cloud-build.sh`:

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

Load the settings, and upload the source:

```bash
source lab.env
chmod +x upload.sh cloud-build.sh
./upload.sh
```

Start the build:

```bash
./cloud-build.sh
```

You see each phase with its result, and then the last lines of the log. A new computer was started for you, and it's already gone.

- [ ] All phases say `SUCCEEDED`

> **For the exam:** if `install` or `pre_build` fails, the build ends. But if **`build`** fails, `post_build` **still runs**. So don't publish anything in `post_build` without checking `CODEBUILD_BUILD_SUCCEEDING`, or set `on-failure: ABORT`.

## Level 4: A pipeline with an approval

**Goal:** one upload, and everything else happens in order.

### Step 4.1: The safety net

```bash
aws cloudwatch put-metric-alarm --alarm-name dva-lab-price-errors \
  --namespace AWS/Lambda --metric-name Errors --statistic Sum \
  --dimensions Name=FunctionName,Value=dva-lab-price \
    Name=Resource,Value=dva-lab-price:live \
  --period 60 --evaluation-periods 1 --threshold 1 \
  --comparison-operator GreaterThanOrEqualToThreshold --treat-missing-data notBreaching
```

It counts only errors that come through the alias, so only those that customers see. One error in a minute is enough. That's right for a lab, but too nervous for a big system.

### Step 4.2: The pipeline's role

The pipeline does all this in your name, so its role is the longest of the lab:

Make its trust policy from the one for the build:

```bash
sed 's/codebuild.amazonaws/codepipeline.amazonaws/' build-trust.json > pipeline-trust.json
```

Write the policy with the permissions:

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

Create the role:

```bash
aws iam create-role --role-name dva-lab-pipeline-role --query Role.Arn \
  --assume-role-policy-document file://pipeline-trust.json
```

Attach the policy to it:

```bash
aws iam put-role-policy --role-name dva-lab-pipeline-role --policy-name pipeline \
  --policy-document file://pipeline-policy.json
```

### Step 4.3: Four stages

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

Follow the artifacts: `Source` hands over `Code`, `Build` turns it into `Package`, and `Deploy` uses exactly that package. Nothing is built twice, so what you deploy is what was tested.

`Canary20Percent5Minutes` means: 20% of the requests for 5 minutes, then the rest. If the alarm fires meanwhile, everything goes back.

From now on, the project gets its code from the pipeline:

```bash
aws codebuild update-project --name dva-lab-price --source type=CODEPIPELINE \
  --artifacts type=CODEPIPELINE --query project.source.type
```

Create the pipeline:

```bash
sleep 10
aws codepipeline create-pipeline --cli-input-json file://pipeline.json \
  --query pipeline.version
```

Keep the ID of its first run in `run.txt`:

```bash
sleep 5
aws codepipeline list-pipeline-executions --pipeline-name dva-lab-price --max-results 1 \
  --query "pipelineExecutionSummaries[0].pipelineExecutionId" --output text > run.txt
```

A new pipeline starts by itself, with the `app.zip` that you uploaded.

### Step 4.4: Watch and approve

Save this as `wait.sh`. It waits until the pipeline needs you, or until it has finished:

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

It says yes, and then waits until the first customers reach the new version. Save this as `approve.sh`:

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

`Approve  InProgress`: the pipeline is waiting for you, for up to 7 days. In a company, this is where somebody looks at a test system first. Approve, and wait for the canary:

```bash
./approve.sh
```

Wait for the end:

```bash
./wait.sh
```

Send 10 requests:

```bash
./traffic.sh 10
```

- [ ] All four actions succeeded, and version 3 answers

## Level 5: Two releases

**Goal:** see the pipeline refuse, and then deliver.

Save this as `release.sh`:

```bash
#!/bin/bash
./upload.sh
aws codepipeline start-pipeline-execution --name dva-lab-price \
  --query pipelineExecutionId --output text > run.txt
./wait.sh
```

### Step 5.1: A test says no

The discount rises to 20%. You change the code, and forget the test:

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

Release it:

```bash
chmod +x release.sh
./release.sh
```

See what the customers get:

```bash
./traffic.sh 5
```

The build failed in `PRE_BUILD`. Nobody was asked for approval, and customers still get version 3. That's what the pipeline is for.

### Step 5.2: Correct the test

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

Release it again:

```bash
./release.sh
```

Approve, and send customers straight away, while the canary runs:

```bash
./approve.sh
./traffic.sh 40
```

Wait for the end:

```bash
./wait.sh
```

Send customers again:

```bash
./traffic.sh 10
```

Keep the ID of this good release:

```bash
cp run.txt good.txt
```

The first count shows both versions, the old one with about 80% of the answers. After 5 minutes, version 4 has everything. You kept the ID of this good release in `good.txt`, and you'll need it later.

- [ ] A wrong release stopped before the approval
- [ ] You saw the canary with your own eyes

## Level 6: The mistake that no test notices

**Goal:** let the alarm save you.

Marketing wants a coupon: with `SUMMER`, customers pay AU$5 less. The new code and its tests are written quickly. All tests send a coupon, because that's what the change is about:

::: python
Save this as `price.py`:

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

Save this as `test_price.py`:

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
Save this as `price.mjs`:

```javascript
const PERCENT = 20;

export const handler = async ({ cents, coupon }) => {
  const off = cents >= 10000 ? Math.floor((cents * PERCENT) / 100) : 0;
  const extra = coupon.toUpperCase() === "SUMMER" ? 500 : 0;
  return { version: process.env.AWS_LAMBDA_FUNCTION_VERSION, cents: cents - off - extra };
};
```

Save this as `price.test.mjs`:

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
Save this as `src/bin/price.rs`:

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

Do you see the mistake? The tests don't. Release it:

```bash
./release.sh
```

Approve, and send customers straight away, while the canary runs:

```bash
./approve.sh
./traffic.sh 60
```

Wait for the end:

```bash
./wait.sh
```

Most customers have no coupon, and for them version 5 crashes. The alarm fires, and the deployment ends as `Failed`. Look at what is left:

The history of the alarm:

```bash
aws cloudwatch describe-alarm-history --alarm-name dva-lab-price-errors \
  --history-item-type StateUpdate --query "AlarmHistoryItems[].HistorySummary"
```

The alias:

```bash
aws lambda get-alias --function-name dva-lab-price --name live \
  --query "[FunctionVersion, RoutingConfig]"
```

What the customers get:

```bash
./traffic.sh 20
```

The alias points to version 4 again, and nobody sees an error. About a fifth of the customers were affected for a minute or two. With an all-at-once release, it would have been **all** of them until somebody noticed.

> **An alarm needs traffic.** Without requests there are no errors, and the bad version would have passed. For a system with few customers at night, send your own test requests during the canary.

### Correct it

First the missing test, then the code:

::: python
```bash
cat >> test_price.py <<EOF

    def test_no_coupon(self):
        self.assertEqual(handler({"cents": 9999}, None)["cents"], 9999)
EOF
```

Run the tests:

```bash
./test.sh
```

Correct the code:

```bash
perl -pi -e 's/event\["coupon"\]/event.get("coupon", "")/' price.py
```

Run the tests again:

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

Run the tests:

```bash
./test.sh
```

Correct the code:

```bash
perl -pi -e 's/cents, coupon \}/cents, coupon = "" }/' price.mjs
```

Run the tests again:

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

Run the tests:

```bash
./test.sh
```

Correct the code:

```bash
perl -pi -e 's/ok_or\("no coupon"\)\?/unwrap_or_default()/' src/bin/price.rs
```

Run the tests again:

```bash
./test.sh
```
:::

The first run fails: now a test knows the mistake. The second passes. Wait until the alarm is quiet again, and release:

```bash
while [ "$(aws cloudwatch describe-alarms --alarm-names dva-lab-price-errors \
  --query 'MetricAlarms[0].StateValue' --output text)" = ALARM ]; do sleep 10; done
```

Release the correction:

```bash
./release.sh
```

Approve, and send customers straight away, while the canary runs:

```bash
./approve.sh
./traffic.sh 40
```

Wait for the end:

```bash
./wait.sh
```

Send customers again:

```bash
./traffic.sh 10
```

- [ ] The alarm brought version 4 back, without you
- [ ] The mistake now has a test

## Level 7: The ways back

**Goal:** undo a release that is healthy, but unwanted.

There are no errors, but the coupon was announced for next week. No alarm can know that. Roll the `Deploy` stage back to the good release:

```bash
aws codepipeline rollback-stage --pipeline-name dva-lab-price --stage-name Deploy \
  --target-pipeline-execution-id "$(cat good.txt)" \
  --query pipelineExecutionId --output text > run.txt
```

Wait for the end:

```bash
./wait.sh
```

Send 10 requests:

```bash
./traffic.sh 10
```

The pipeline deployed the **old package** again, without a new build. Lambda numbers versions only upwards, so the old code has a new number.

| Situation | Way back |
| --- | --- |
| Errors during the canary | The alarm does it |
| Healthy, but unwanted | `rollback-stage`, or point the alias to the old version |
| Broken after the canary | The same. Automatic: an **On Success** condition, which watches an alarm for a while longer |
| The `Deploy` stage itself fails | Automatic: `onFailure` with `ROLLBACK` in the stage |
| A step failed by accident, such as a network error | `retry-stage-execution`, without a new release |

### Choose a strategy

| Strategy | What happens | For |
| --- | --- | --- |
| **All at once** | Everything changes in one moment | Test systems |
| **Canary** | A small part, wait, then the rest | Lambda, ECS |
| **Linear** | Equal steps, such as 10% every minute | Lambda, ECS |
| **Rolling** | A few servers at a time, in place | EC2, ECS |
| **Blue/green** | The new version stands next to the old one, then the traffic switches | EC2, ECS. CodeDeploy also calls its Lambda deployments blue/green |

### Where CodeDeploy fits

**CodeDeploy** shifts traffic in the same way for Lambda and ECS. On EC2 it updates servers instead: one at a time, half of them, or all at once. SAM uses CodeDeploy when you write `DeploymentPreference`. Instead of a pipeline setting, it has a file. Read it, you don't need to run it:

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

- This is the AppSpec file. On EC2 it must be called **`appspec.yml`**. Don't confuse it with `buildspec.yml`.
- **Hooks** are functions that test the new version. `BeforeAllowTraffic` runs **before** a customer sees it, and `AfterAllowTraffic` after the switch. The first would have caught the coupon without a single unhappy customer.
- The strategy has a name such as `CodeDeployDefault.LambdaCanary10Percent5Minutes`.
- On EC2, hooks are scripts, such as `ApplicationStop`, `BeforeInstall`, `ApplicationStart` and `ValidateService`. `ApplicationStop` comes from the **previous** release.

### Two more tools around the pipeline

You don't need to run these, but the exam names them:

| Tool | What it does | Remember |
| --- | --- | --- |
| **AWS CodeArtifact** | Stores packages for pip, npm, Maven and others, your own and copies of public ones | `aws codeartifact login --tool pip …` signs in for up to 12 hours. In a build, run it in `pre_build`, and give the build's role the permission. |
| **AWS AppConfig** | Changes settings and feature flags **without** a new release, step by step, and goes back when an alarm fires | With a flag, the coupon could have been released today and switched on next week |

- [ ] The old price is back, with a new version number
- [ ] You can say which file belongs to which service

## When something goes wrong

| What you see | Likely cause | What to do |
| --- | --- | --- |
| `YAML_FILE_ERROR` | `buildspec.yml` isn't at the root of the source | Look into `app.zip` with `unzip -l` |
| `no matching artifact paths found` | `base-directory` or `files` doesn't match | Run `./build.sh` yourself, and look into `dist` |
| `Permission denied` for `./test.sh` | The file isn't executable | `chmod +x`, then upload again |
| `AccessDenied` in the build | The **build's** role lacks a permission | Add it to `dva-lab-build-role`, not to the pipeline |
| `AccessDenied` in `Deploy` | The **pipeline's** role lacks it | Add it to `dva-lab-pipeline-role` |
| `InvalidApprovalTokenException` | The token belongs to an older run | Read the state again |
| The bad version passed the canary | No traffic, or an alarm on the wrong metric | Send requests, and check the alarm's dimensions |
| The deployment fails at once | The alarm was already in `ALARM` | Wait until it says `OK` |
| Two uploads, and only one was released | The mode `SUPERSEDED` overtakes waiting runs | Use `QUEUED` if every run has to arrive |

## Clean up

Run this from the `~/dva-cicd-lab` folder. It deletes only what the lab created. If you skipped a level, ignore the "not found" messages for it.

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

The bucket keeps **every version** of your code. Delete them all, and then the bucket:

```bash
aws s3api list-object-versions --bucket "$BUCKET" --output json \
  --query '{Objects: Versions[].{Key: Key, VersionId: VersionId}}' > old.json
aws s3api delete-objects --bucket "$BUCKET" --delete file://old.json --query Errors
aws s3api delete-bucket --bucket "$BUCKET"
```

Now check that nothing is left:

```bash
aws codepipeline list-pipelines --query "pipelines[?starts_with(name, 'dva-lab')].name"
aws codebuild list-projects --query "projects[?starts_with(@, 'dva-lab')]"
aws lambda list-functions \
  --query "Functions[?starts_with(FunctionName, 'dva-lab')].FunctionName"
aws iam list-roles --query "Roles[?starts_with(RoleName, 'dva-lab')].RoleName"
aws s3api list-buckets --query "Buckets[?starts_with(Name, 'dva-lab')].Name"
rm -f lab.env old.json
```

All five should come back empty, unless you still have resources from another lab.

- [ ] No lab pipeline, project, function, role or bucket is left

## Flashcards

- What is a Lambda alias? :: A name that points to a version. A release or a rollback only changes where it points.
- Between how many versions can an alias split traffic? :: Two, and both must be published.
- In which order do CodeBuild's phases run? :: `install`, `pre_build`, `build`, `post_build`
- Does `post_build` run after a failed `build`? :: Yes. Check `CODEBUILD_BUILD_SUCCEEDING`, or set `on-failure: ABORT`.
- What does `artifacts` in a buildspec say? :: Which files the build hands over
- Where does a pipeline keep its artifacts? :: In an S3 bucket, the artifact store
- How does a pipeline wait for a person? :: With a manual approval action, for up to 7 days by default
- What is a canary deployment? :: A small part of the traffic first, a wait, then the rest at once
- What is a linear deployment? :: The traffic moves in equal steps at equal intervals.
- How does a deployment notice that the new version is bad? :: A CloudWatch alarm fires, and the traffic goes back.
- `buildspec.yml` or `appspec.yml`? :: The first is for CodeBuild, the second for CodeDeploy.
- What are `BeforeAllowTraffic` hooks for? :: Testing the new version before customers reach it
- A step failed by accident. What now? :: `retry-stage-execution`, without a new release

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

A buildspec runs the tests in `build` and pushes the image to Amazon ECR in `post_build`. One day the tests fail, but the image is pushed anyway.

What is the reason?

- A. The tests ran in the wrong Region
- B. `post_build` also runs after a failed `build`
- C. The service role has too many permissions
- D. The artifact store was full

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** CodeBuild goes on to `post_build` even if `build` fails. Checking `CODEBUILD_BUILD_SUCCEEDING`, setting `on-failure: ABORT`, or testing in `pre_build` prevents it. The Region, the permissions and the artifact store don't decide which phases run.

</details>

## Question 2

**Domain:** Testing and Deployment
**Topic:** Canary

A team wants a new version of a Lambda function to get 10% of the traffic for 5 minutes, and then all of it. If errors rise, the old version must come back without anybody doing anything.

What should the team use?

- A. An all-at-once deployment and a dashboard
- B. A second function in another Region
- C. A canary deployment with a CloudWatch alarm
- D. A linear deployment with 10% every minute

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** A canary moves a small part first and the rest after a wait, and the alarm triggers the rollback. A linear deployment moves traffic in many equal steps. All at once affects everybody, and a dashboard needs somebody to look. Another Region doesn't split the traffic.

</details>

## Question 3

**Domain:** Testing and Deployment
**Topic:** Aliases

Clients call a Lambda function through the alias `live`. After a release, version 8 turns out to be wrong. Version 7 was fine.

What is the FASTEST way back?

- A. Point the alias `live` to version 7
- B. Upload the old code to `$LATEST`
- C. Delete version 8
- D. Give every client the ARN of version 7

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The alias change takes effect in moments, and nothing is built. The upload to `$LATEST` doesn't change what the alias points to. A version can't be deleted while an alias uses it. Changing every client is slow, and exactly what an alias avoids.

</details>

## Question 4

**Domain:** Security
**Topic:** Roles in a pipeline

The `Build` stage of a pipeline fails. The build log says `AccessDenied` for reading a parameter from Parameter Store. The developer can read the parameter.

Which identity needs the permission?

- A. The developer's IAM user
- B. The pipeline's service role
- C. The Lambda function's execution role
- D. The CodeBuild project's service role

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Commands in a build run with the project's service role. The pipeline's role only starts the build. The execution role belongs to the running function, and the developer isn't involved in the build at all.

</details>

## Question 5

**Domain:** Troubleshooting and Optimization
**Topic:** Canary without traffic

A canary deployment with an alarm on the function's errors ran at 3 am and succeeded. At 9 am, every request to the new version fails.

What is the MOST likely reason that the alarm didn't help?

- A. Alarms don't work at night
- B. There were hardly any requests during the canary, so there were no errors to count
- C. A canary always sends traffic only to the old version
- D. The function had too much memory

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Without requests, the metric stays empty and the alarm stays quiet. Test requests during the canary, or a `BeforeAllowTraffic` hook, would have found the mistake. A canary does send a part of the traffic to the new version. Memory and the time of day don't matter for the alarm.

</details>
