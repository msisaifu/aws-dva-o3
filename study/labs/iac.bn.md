# Infrastructure as code ল্যাব: শূন্য থেকে অ্যাডভান্সড

**Domains:** Testing and Deployment, Development with AWS Services, Security

এই ল্যাবে একই ছোট application তিনবার deploy করবেন: CloudFormation দিয়ে, SAM দিয়ে, আর CDK দিয়ে। এর মাঝে একটি বিপজ্জনক পরিবর্তন আগেভাগে দেখে নেবেন, ইচ্ছা করে একটি ব্যর্থতা ঘটাবেন আর দেখবেন CloudFormation কীভাবে সব গুছিয়ে নেয়, এবং ধরে ফেলবেন কেউ হাতে কিছু বদলেছে কি না। Code আছে **Python, Node.js ও Rust**-এ, আপনার পছন্দেরটি বেছে নিন।

```flow
**লেভেল 1 থেকে 2:** একটি template, দুটি stage
**লেভেল 3 থেকে 4:** লাফ দেওয়ার আগে দেখা, আর পড়লেও নরম মাটিতে
**লেভেল 5 থেকে 6:** হাতে করা পরিবর্তন, আর যেসব stack ভাগাভাগি করে
**লেভেল 7 থেকে 8:** একই application SAM দিয়ে, তারপর CDK দিয়ে
```

## Objectives

- [ ] Parameter, mapping ও condition সহ একটি CloudFormation template পড়া ও deploy করা
- [ ] Data হারানোর আগেই change set-এ replacement খুঁজে পাওয়া
- [ ] ব্যর্থ deployment-এর কারণ পড়া, আর rollback কী করে তা ব্যাখ্যা করা
- [ ] Drift শনাক্ত করা, এবং ঠিক করা
- [ ] দুটি stack-এর মধ্যে একটি মান ভাগ করা
- [ ] একই application SAM ও CDK দিয়ে বর্ণনা করা

## লেভেল 0: প্রস্তুতি

### যা যা লাগবে

- শেখার জন্য আলাদা একটি AWS account। যে account-এ আসল system চলে, সেটি কখনো নয়।
- এমন একটি IAM identity, যা CloudFormation, S3, Lambda, IAM role, DynamoDB, CloudWatch ও log পরিচালনা করতে পারে, আর লেভেল 8-এর জন্য ECR ও Parameter Store-ও। Root user ব্যবহার করবেন না।
- AWS CLI version 2, `zip`, এবং bash বা zsh চলে এমন terminal। Windows-এ WSL ব্যবহার করুন।
- লেভেল 7-এর জন্য [AWS SAM CLI](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html)
- লেভেল 8-এর জন্য [Node.js](https://nodejs.org/) 22 বা তার পরের version, যে ভাষাই বেছে নিন না কেন: CDK-র command line tool-এর এটি দরকার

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

> **খরচ:** এই ল্যাবের resource-এর জন্য CloudFormation, SAM ও CDK কোনো টাকা নেয় না। Function, table, log ও S3-এর ছোট file-গুলো free tier-এ থাকে, বা এক cent-এর সামান্য অংশ লাগে। দুটি alarm-এর খরচ পুরো মাসে প্রায় US$0.20, আর সেগুলো আপনি আজই মুছে ফেলবেন।

### ধাপ 0.1: একটি folder ও একটি settings file তৈরি করুন

```bash
mkdir -p ~/dva-iac-lab
cd ~/dva-iac-lab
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

একটি bucket-এর নাম ঠিক করে settings load করুন:

```bash
echo 'export BUCKET=dva-lab-iac-${ACCOUNT_ID}-${AWS_REGION}' >> lab.env
source lab.env
```

কোন account ও identity ব্যবহার করছেন, দেখে নিন:

```bash
aws sts get-caller-identity
```

Bucket তৈরি করুন:

```bash
aws s3api create-bucket --bucket "$BUCKET" --query Location \
  --create-bucket-configuration "LocationConstraint=$AWS_REGION"
```

ARN-এর শেষে `:root` থাকলে থামুন, আর অন্য identity ব্যবহার করুন। CloudFormation এই bucket থেকেই function-এর code নেবে।

> **প্রতিবার নতুন terminal খুললে** `cd ~/dva-iac-lab`, তারপর `source lab.env` চালান।

### ধাপ 0.2: Application

একটি function একটি table-এ দর্শন গোনে। এটি ইচ্ছা করেই ছোট, কারণ এই ল্যাব আসলে এর চারপাশের সবকিছু নিয়ে।

::: python
এটি `count.py` নামে সেভ করুন:

```python
import os

import boto3

table = boto3.resource("dynamodb").Table(os.environ["TABLE"])


def handler(event, context):
    reply = table.update_item(
        Key={"id": event.get("page", "home")},
        UpdateExpression="ADD visits :one",
        ExpressionAttributeValues={":one": 1},
        ReturnValues="UPDATED_NEW",
    )
    return {"stage": os.environ["STAGE"], "visits": int(reply["Attributes"]["visits"])}
```

এটি `build.sh` নামে সেভ করুন:

```bash
#!/bin/bash
set -e
rm -rf dist
mkdir dist
zip -q dist/count.zip count.py
```
:::

::: node
এটি `count.mjs` নামে সেভ করুন:

```javascript
import { DynamoDBClient, UpdateItemCommand } from "@aws-sdk/client-dynamodb";

const { STAGE, TABLE } = process.env;
const dynamodb = new DynamoDBClient({});

export const handler = async ({ page = "home" }) => {
  const { Attributes } = await dynamodb.send(new UpdateItemCommand({
    TableName: TABLE,
    Key: { id: { S: page } },
    UpdateExpression: "ADD visits :one",
    ExpressionAttributeValues: { ":one": { N: "1" } },
    ReturnValues: "UPDATED_NEW",
  }));
  return { stage: STAGE, visits: Number(Attributes.visits.N) };
};
```

এটি `build.sh` নামে সেভ করুন:

```bash
#!/bin/bash
set -e
rm -rf dist
mkdir dist
zip -q dist/count.zip count.mjs
```
:::

::: rust
এটি `Cargo.toml` নামে সেভ করুন:

```toml
[package]
name = "dva-iac-lab"
version = "0.1.0"
edition = "2024"

[dependencies]
aws-config = "1"
aws-sdk-dynamodb = "1"
lambda_runtime = "1"
serde_json = "1"
tokio = { version = "1", features = ["macros"] }
```

এটি `src/bin/count.rs` নামে সেভ করুন:

```rust
use std::env;

use aws_config::BehaviorVersion;
use aws_sdk_dynamodb::{Client, error::DisplayErrorContext, types::{AttributeValue, ReturnValue}};
use lambda_runtime::{Error, LambdaEvent, run, service_fn};
use serde_json::{Value, json};

async fn handler(dynamodb: &Client, event: LambdaEvent<Value>) -> Result<Value, Error> {
    let page = event.payload["page"].as_str().unwrap_or("home");
    let request = dynamodb.update_item().table_name(env::var("TABLE")?);
    let reply = request
        .key("id", AttributeValue::S(page.into()))
        .update_expression("ADD visits :one")
        .expression_attribute_values(":one", AttributeValue::N("1".into()))
        .return_values(ReturnValue::UpdatedNew)
        .send()
        .await
        .map_err(|error| DisplayErrorContext(error).to_string())?;
    let visits = reply.attributes().and_then(|fields| fields.get("visits")?.as_n().ok());
    let visits: u64 = visits.ok_or("no visits in the reply")?.parse()?;
    Ok(json!({ "stage": env::var("STAGE")?, "visits": visits }))
}

#[tokio::main]
async fn main() -> Result<(), Error> {
    let config = aws_config::load_defaults(BehaviorVersion::latest()).await;
    let dynamodb = &Client::new(&config);
    run(service_fn(|event| handler(dynamodb, event))).await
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

প্রথম build-এ কয়েক মিনিট লাগে, পরেরগুলো দ্রুত হয়।
:::

```bash
chmod +x build.sh
./build.sh
```

- [ ] `dist/count.zip` আছে

## লেভেল 1: আপনার প্রথম stack

**লক্ষ্য:** একটি file-কে চালু application-এ পরিণত করা।

### ধাপ 1.1: Template

আগে `Resources` পড়ুন। অন্য section-গুলো সেগুলোকে নমনীয় করে।

এটি `stack.yaml` নামে সেভ করুন:

```yaml
AWSTemplateFormatVersion: "2010-09-09"
Description: DVA lab - a visit counter

Parameters:
  Runtime:
    Type: String
  Stage:
    Type: String
    AllowedValues: [dev, prod]
    Default: dev
  Reserved:
    Type: Number
    Default: 0
    Description: Reserved concurrency, or 0 for none

Mappings:
  Size:
    dev:
      Memory: 128
    prod:
      Memory: 256

Conditions:
  IsProd: !Equals [!Ref Stage, prod]
  NoReserved: !Equals [!Ref Reserved, 0]

Resources:
  Visits:
    Type: AWS::DynamoDB::Table
    DeletionPolicy: RetainExceptOnCreate
    UpdateReplacePolicy: Retain
    Properties:
      BillingMode: PAY_PER_REQUEST
      AttributeDefinitions:
        - AttributeName: id
          AttributeType: S
      KeySchema:
        - AttributeName: id
          KeyType: HASH

  CountRole:
    Type: AWS::IAM::Role
    Properties:
      AssumeRolePolicyDocument:
        Version: "2012-10-17"
        Statement:
          - Effect: Allow
            Principal:
              Service: lambda.amazonaws.com
            Action: sts:AssumeRole
      ManagedPolicyArns:
        - !Sub "arn:${AWS::Partition}:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
      Policies:
        - PolicyName: count
          PolicyDocument:
            Version: "2012-10-17"
            Statement:
              - Effect: Allow
                Action: dynamodb:UpdateItem
                Resource: !GetAtt Visits.Arn

  Count:
    Type: AWS::Lambda::Function
    Properties:
      Code: dist/count.zip
      Handler: count.handler
      Runtime: !Ref Runtime
      Architectures: [arm64]
      Role: !GetAtt CountRole.Arn
      Timeout: 10
      MemorySize: !FindInMap [Size, !Ref Stage, Memory]
      ReservedConcurrentExecutions: !If [NoReserved, !Ref "AWS::NoValue", !Ref Reserved]
      Environment:
        Variables:
          STAGE: !Ref Stage
          TABLE: !Ref Visits

  CountLogs:
    Type: AWS::Logs::LogGroup
    Properties:
      LogGroupName: !Sub "/aws/lambda/${Count}"
      RetentionInDays: 7

  ErrorAlarm:
    Type: AWS::CloudWatch::Alarm
    Condition: IsProd
    Properties:
      Namespace: AWS/Lambda
      MetricName: Errors
      Dimensions:
        - Name: FunctionName
          Value: !Ref Count
      Statistic: Sum
      Period: 60
      EvaluationPeriods: 1
      Threshold: 1
      ComparisonOperator: GreaterThanOrEqualToThreshold
      TreatMissingData: notBreaching

Outputs:
  FunctionName:
    Value: !Ref Count
  TableName:
    Value: !Ref Visits
    Export:
      Name: !Sub "${AWS::StackName}-table"
```

কোনটির পর কোনটি তৈরি হবে, তা আপনি বলে দেন না। CloudFormation দেখে যে function-এ role ও table-এর উল্লেখ আছে, তাই সেগুলো আগে তৈরি করে।

### ধাপ 1.2: Deploy করুন

এটি `deploy.sh` নামে সেভ করুন:

```bash
#!/bin/bash
stack=$1
shift
aws cloudformation package --template-file stack.yaml \
  --s3-bucket "$BUCKET" --output-template-file packaged.yaml > /dev/null
aws cloudformation deploy --template-file packaged.yaml --stack-name "$stack" \
  --capabilities CAPABILITY_IAM --no-fail-on-empty-changeset \
  --parameter-overrides "Runtime=$RUNTIME" "$@"
```

- **`package`** `dist/count.zip` upload করে, আর template-এর একটি কপি লেখে, যাতে S3-এর ঠিকানা থাকে।
- **`deploy`** stack তৈরি করে, বা আগে থেকে থাকলে update করে, আর অপেক্ষা করে।
- **`--capabilities CAPABILITY_IAM`** হলো আপনার স্বাক্ষর: আপনি জানেন যে এই template একটি IAM role তৈরি করে।

Script-টি চালানোর permission দিন, আর template-এ ভুল আছে কি না দেখুন:

```bash
chmod +x deploy.sh
aws cloudformation validate-template --template-body file://stack.yaml --query Description
```

Stack deploy করুন:

```bash
./deploy.sh dva-lab-count
```

এর output দেখুন:

```bash
aws cloudformation describe-stacks --stack-name dva-lab-count --output text \
  --query "Stacks[0].Outputs[].[OutputKey, OutputValue]"
```

এটি `visit.sh` নামে সেভ করুন:

```bash
#!/bin/bash
name=$(aws cloudformation describe-stacks --stack-name "$1" --output text \
  --query "Stacks[0].Outputs[?OutputKey=='FunctionName'].OutputValue")
aws lambda invoke --function-name "$name" --payload '{}' \
  --cli-binary-format raw-in-base64-out reply.json > /dev/null && cat reply.json && echo
```

একটি visit গুনুন:

```bash
chmod +x visit.sh
./visit.sh dva-lab-count
```

আরেকটি গুনুন:

```bash
./visit.sh dva-lab-count
```

Function ও table-এর নাম আপনি ঠিক করেননি, করেছে CloudFormation। এটি ভালো: একই template থেকে তৈরি দ্বিতীয় stack প্রথমটির সঙ্গে ধাক্কা খায় না।

### ধাপ 1.3: কী কী করেছে, দেখুন

```bash
aws cloudformation describe-stack-events --stack-name dva-lab-count --output text \
  --query "reverse(StackEvents)[].[LogicalResourceId, ResourceStatus]"
```

- [ ] Counter গুনছে
- [ ] Event-এর তালিকায় function-এর আগে table দেখতে পাচ্ছেন

> **পরীক্ষার জন্য:** `Ref` একটি parameter-এর মান দেয়, বা একটি resource-এর মূল পরিচয়। Table ও function-এর ক্ষেত্রে সেটি হলো **নাম**। ARN-এর জন্য `!GetAtt` ব্যবহার করুন।

## লেভেল 2: একটি template, দুটি stage

**লক্ষ্য:** development ও production-এর জন্য একই file।

একই template production হিসেবে deploy করুন:

```bash
./deploy.sh dva-lab-count-prod Stage=prod
```

সেখানে একটি visit গুনুন:

```bash
./visit.sh dva-lab-count-prod
```

দুটি stack-এর resource মিলিয়ে দেখুন:

```bash
for stack in dva-lab-count dva-lab-count-prod; do
  echo "$stack"
  aws cloudformation describe-stack-resources --stack-name "$stack" --output text \
    --query "StackResources[].LogicalResourceId"
done
```

Production আবার 1 থেকে শুরু করে, কারণ তার নিজের table আছে। আর তার একটি resource বেশি: alarm।

| Section | এই template-এ |
| --- | --- |
| **Parameters** | Deploy-এর সময়কার প্রশ্ন: `Stage`, `Runtime`, `Reserved` |
| **Mappings** | একটি নির্দিষ্ট সারণি: `dev`-এ 128 MB, `prod`-এ 256 MB |
| **Conditions** | Alarm থাকবে কি না, `IsProd` ঠিক করে |
| **Resources** | একমাত্র section, যা সব template-এ লাগে |
| **Outputs** | ফলাফল, আপনার বা অন্য stack-এর জন্য |

`!Ref "AWS::NoValue"` একটি কাজের কৌশল: এতে property-টি উধাও হয়ে যায়, যেন আপনি তা কখনো লেখেনইনি।

- [ ] দুটি stack, একটি file, আর মাত্র একটি alarm

## লেভেল 3: লাফ দেওয়ার আগে দেখুন

**লক্ষ্য:** নিরীহ পরিবর্তন আর বিপজ্জনক পরিবর্তনের তফাত বোঝা।

এটি `preview.sh` নামে সেভ করুন:

```bash
#!/bin/bash
aws cloudformation package --template-file stack.yaml \
  --s3-bucket "$BUCKET" --output-template-file packaged.yaml > /dev/null
aws cloudformation create-change-set --stack-name dva-lab-count \
  --change-set-name preview --template-body file://packaged.yaml \
  --capabilities CAPABILITY_IAM --query StackId > /dev/null --parameters \
  ParameterKey=Runtime,UsePreviousValue=true ParameterKey=Stage,UsePreviousValue=true \
  ParameterKey=Reserved,UsePreviousValue=true
aws cloudformation wait change-set-create-complete \
  --stack-name dva-lab-count --change-set-name preview
aws cloudformation describe-change-set --output text \
  --stack-name dva-lab-count --change-set-name preview \
  --query "Changes[].ResourceChange.[Action, LogicalResourceId, Replacement]"
aws cloudformation delete-change-set --stack-name dva-lab-count --change-set-name preview
```

প্রথমে একটি নিরীহ পরিবর্তন, একটু বেশি memory:

```bash
chmod +x preview.sh
perl -pi -e 's/Memory: 128/Memory: 192/' stack.yaml
```

কী কী বদলাবে, দেখুন:

```bash
./preview.sh
```

পরিবর্তনটি deploy করুন:

```bash
./deploy.sh dva-lab-count
```

একটি line বলে `Modify  Count  False`: function-টি জায়গায় রেখেই বদলানো হবে। এবার এক সহকর্মীর মনে হলো, table-এর key-র নাম হওয়া উচিত `page`:

```bash
perl -pi -e 's/AttributeName: id/AttributeName: page/' stack.yaml
```

কী কী বদলাবে, দেখুন:

```bash
./preview.sh
```

`Visits`-এর line-এ লেখা `Conditional`: table replace **হতে পারে**, CloudFormation আগে থেকে নিশ্চিত বলতে পারে না। একে `True` ধরে নিন। আমরা একটি কপিতে এই পরিবর্তন execute করলে table সত্যিই replace হয়েছে। **Replacement** মানে একটি নতুন, খালি table, আর আপনার function সেটিই ব্যবহার করবে। এতদিনের দর্শনের হিসাব পড়ে থাকবে পুরোনোটিতে। Key জায়গায় রেখে বদলানো যায় না।

আপনি সময়মতো দেখে ফেলেছেন, তাই পরিবর্তনটি ফিরিয়ে নিন:

```bash
perl -pi -e 's/AttributeName: page/AttributeName: id/' stack.yaml
```

Counter এখনো কাজ করে কি না দেখুন:

```bash
./visit.sh dva-lab-count
```

কেউ না দেখলেও দুটি setting data বাঁচায়:

- **`UpdateReplacePolicy: Retain`** replace হওয়ার সময় পুরোনো table রেখে দেয়।
- **`DeletionPolicy: RetainExceptOnCreate`** stack মুছলেও table রেখে দেয়, কিন্তু একেবারে প্রথমবার তৈরি করতে গিয়ে ব্যর্থ হলে রাখে না। সাধারণ `Retain` তখনও একটি খালি table ফেলে রাখত।

- [ ] Change set-এ সম্ভাব্য replacement খুঁজে পেয়েছেন, আর সেটি execute করেননি

> **পরীক্ষার জন্য:** "কিছু ঘটার আগেই দেখা দরকার, update কোনো resource replace করবে কি না", এর মানে **change set**।

## লেভেল 4: নরম মাটিতে পড়া

**লক্ষ্য:** একটি ব্যর্থতা ঘটানো, কারণ পড়া, আর কী থাকে তা দেখা।

### ধাপ 4.1: ব্যর্থ update

Function-এর জন্য 5,000 concurrent execution reserve করুন। Account-এ এত নেই। একই সঙ্গে একটি নিরীহ জিনিস বদলান, timeout:

```bash
perl -pi -e 's/Timeout: 10/Timeout: 20/' stack.yaml
```

Reserve করা সংখ্যাটি সহ deploy করুন:

```bash
./deploy.sh dva-lab-count Reserved=5000
```

Stack-এর status দেখুন:

```bash
aws cloudformation describe-stacks --stack-name dva-lab-count \
  --query "Stacks[0].StackStatus"
```

Event-এ কারণটি খুঁজুন:

```bash
aws cloudformation describe-stack-events --stack-name dva-lab-count \
  --query "StackEvents[?contains(ResourceStatus, 'FAILED')].[LogicalResourceId, ResourceStatusReason]"
```

Counter এখনো কাজ করে কি না দেখুন:

```bash
./visit.sh dva-lab-count
```

Function-এর memory ও timeout দেখুন:

```bash
aws lambda list-functions \
  --query "Functions[?starts_with(FunctionName, 'dva-lab-count-Count')].[MemorySize, Timeout]"
```

- Status হলো `UPDATE_ROLLBACK_COMPLETE`। শুনতে খারাপ, কিন্তু এটি সুস্থ অবস্থা: সব আগের মতোই আছে।
- কারণ লেখা থাকে **event**-এ, `deploy`-এর message-এ নয়। একাধিক থাকলে **সবচেয়ে আগেরটিই** কারণ, আর সেটি থাকে **সবার নিচে**: তালিকা শুরু হয় সবচেয়ে নতুনটি দিয়ে।
- Timeout এখনো 10, যদিও তাতে কোনো ভুল ছিল না। Default-এ একটি update হয় পুরোটা কাজ করে, নয়তো একেবারেই না।

### ধাপ 4.2: ব্যর্থ creation

একই ভুল দিয়ে নতুন একটি stack তৈরি করুন:

```bash
./deploy.sh dva-lab-count-try Reserved=5000
```

এর status দেখুন:

```bash
aws cloudformation describe-stacks --stack-name dva-lab-count-try \
  --query "Stacks[0].StackStatus"
```

নতুন stack-এর ফিরে যাওয়ার মতো আগের কোনো অবস্থা নেই। তাই CloudFormation যা তৈরি করেছিল তা মুছে ফেলে, আর খালি stack-টি `ROLLBACK_COMPLETE` অবস্থায় থেকে যায়, যাতে আপনি event পড়তে পারেন। এটি আর update করা যায় না। মুছে ফেলুন:

```bash
aws cloudformation delete-stack --stack-name dva-lab-count-try
```

মুছে যাওয়া পর্যন্ত অপেক্ষা করুন:

```bash
aws cloudformation wait stack-delete-complete --stack-name dva-lab-count-try
```

Timeout-এর পরিবর্তনটি ফিরিয়ে নিন:

```bash
perl -pi -e 's/Timeout: 20/Timeout: 10/' stack.yaml
```

| Status | মানে | এখন কী? |
| --- | --- | --- |
| `UPDATE_ROLLBACK_COMPLETE` | শেষ ভালো অবস্থায় ফিরেছে | Template ঠিক করে আবার deploy করুন |
| `ROLLBACK_COMPLETE` | প্রথমবার তৈরি করা ব্যর্থ হয়েছে | Stack মুছে আবার তৈরি করুন |
| `UPDATE_ROLLBACK_FAILED` | Rollback নিজেও আটকে গেছে | যা আটকাচ্ছে তা ঠিক করে `continue-update-rollback` |
| `DELETE_FAILED` | কিছু একটা মোছা যাচ্ছে না, যেমন file সহ একটি bucket | খালি করুন বা রেখে দিন, তারপর আবার মুছুন |

- [ ] Event-এ কারণটি খুঁজে পেয়েছেন
- [ ] দুটি ব্যর্থতা কেন আলাদা অবস্থায় শেষ হলো, বলতে পারেন

## লেভেল 5: কেউ হাতে বদলে দিয়েছে

**লক্ষ্য:** এমন পরিবর্তন খুঁজে বের করা, যা template-এ নেই।

Function-এর নাম বের করে সেভ করুন। এটি কিছু দেখাবে না:

```bash
NAME=$(aws cloudformation describe-stacks --stack-name dva-lab-count --output text \
  --query "Stacks[0].Outputs[?OutputKey=='FunctionName'].OutputValue")
```

গভীর রাতে এক সহকর্মী সরাসরি function-এর memory বাড়িয়ে দিলেন:

```bash
aws lambda update-function-configuration --function-name "$NAME" \
  --memory-size 1024 --query MemorySize
```

এটি `drift.sh` নামে সেভ করুন:

```bash
#!/bin/bash
id=$(aws cloudformation detect-stack-drift --stack-name "$1" \
  --query StackDriftDetectionId --output text)
while [ "$(aws cloudformation describe-stack-drift-detection-status --output text \
  --stack-drift-detection-id "$id" --query DetectionStatus)" = DETECTION_IN_PROGRESS ]; do
  sleep 5
done
aws cloudformation describe-stack-drift-detection-status \
  --stack-drift-detection-id "$id" --query StackDriftStatus
aws cloudformation describe-stack-resource-drifts --stack-name "$1" \
  --stack-resource-drift-status-filters MODIFIED DELETED --query \
  "StackResourceDrifts[].{resource: LogicalResourceId, differences: PropertyDifferences}"
```

Drift আছে কি না দেখুন:

```bash
chmod +x drift.sh
./drift.sh dva-lab-count
```

একই template আবার deploy করুন:

```bash
./deploy.sh dva-lab-count
```

`DRIFTED`: CloudFormation 192 আশা করেছিল, পেয়েছে 1024। কিন্তু একই template আবার deploy করলে **কিছুই** ঠিক হয় না। CloudFormation নতুন template-কে মেলায় **পুরোনো template**-এর সঙ্গে, আর সে দুটি এক।

এর জন্য একটি বিশেষ ধরনের change set আছে। সেটি template-কে মেলায় **আসল** resource-এর সঙ্গে:

এটি `revert.sh` নামে সেভ করুন:

```bash
#!/bin/bash
names=(--stack-name "$1" --change-set-name revert)
aws cloudformation create-change-set "${names[@]}" --deployment-mode REVERT_DRIFT \
  --use-previous-template --capabilities CAPABILITY_IAM --query StackId > /dev/null \
  --parameters ParameterKey=Runtime,UsePreviousValue=true \
  ParameterKey=Stage,UsePreviousValue=true ParameterKey=Reserved,UsePreviousValue=true
aws cloudformation wait change-set-create-complete "${names[@]}"
aws cloudformation describe-change-set "${names[@]}" --output text \
  --query "Changes[].ResourceChange.[Action, LogicalResourceId, Replacement]"
aws cloudformation execute-change-set "${names[@]}"
aws cloudformation wait stack-update-complete --stack-name "$1"
```

পরিবর্তনটি ফিরিয়ে নিন:

```bash
chmod +x revert.sh
./revert.sh dva-lab-count
```

Drift আছে কি না আবার দেখুন:

```bash
./drift.sh dva-lab-count
```

আপনার AWS CLI `--deployment-mode` না চিনলে সেটি update করুন।

- [ ] Drift খুঁজে পেয়েছেন, আর দূর করেছেন
- [ ] সাধারণ deployment কেন তা পারেনি, বলতে পারেন

> **পরীক্ষার জন্য:** "CloudFormation-এর বাইরে resource বদলানো হয়েছে কি না জানা দরকার", এর মানে **drift detection**। এটি শুধু জানায়, নিজে থেকে কিছু ঠিক করে না।

## লেভেল 6: যেসব stack ভাগাভাগি করে

**লক্ষ্য:** অন্য stack-এর একটি মান ব্যবহার করা, আর সেটি কীভাবে সুরক্ষিত থাকে তা দেখা।

Counter-এর stack তার table-এর নাম export করে। দ্বিতীয় একটি stack, হয়তো অন্য team-এর, সেটি ব্যবহার করে:

এটি `watch.yaml` নামে সেভ করুন:

```yaml
AWSTemplateFormatVersion: "2010-09-09"
Description: DVA lab - watches the counter's table

Resources:
  SlowDown:
    Type: AWS::CloudWatch::Alarm
    Properties:
      Namespace: AWS/DynamoDB
      MetricName: WriteThrottleEvents
      Dimensions:
        - Name: TableName
          Value: !ImportValue dva-lab-count-table
      Statistic: Sum
      Period: 60
      EvaluationPeriods: 1
      Threshold: 1
      ComparisonOperator: GreaterThanOrEqualToThreshold
      TreatMissingData: notBreaching
```

দ্বিতীয় stack-টি deploy করুন:

```bash
aws cloudformation deploy --template-file watch.yaml --stack-name dva-lab-watch
```

Export-গুলোর তালিকা দেখুন:

```bash
aws cloudformation list-exports --output text \
  --query "Exports[?starts_with(Name, 'dva-lab')].[Name, Value]"
```

এই export কে ব্যবহার করে, দেখুন:

```bash
aws cloudformation list-imports --export-name dva-lab-count-table
```

Counter-এর stack মোছার চেষ্টা করুন:

```bash
aws cloudformation delete-stack --stack-name dva-lab-count
```

একটু অপেক্ষা করুন, তারপর কী হলো দেখুন:

```bash
sleep 10
aws cloudformation describe-stacks --stack-name dva-lab-count \
  --query "Stacks[0].[StackStatus, StackStatusReason]"
```

অন্য stack যতক্ষণ export-টি ব্যবহার করছে, CloudFormation ততক্ষণ counter-এর stack মুছতে রাজি হয় না। Export-টি বদলানোও যায় না। এটিই সুরক্ষা, আবার এটিই মূল্য: দুটি stack এখন একসঙ্গে বাঁধা। আলগা সংযোগ চাইলে মানটি Parameter Store-এ রাখুন।

Export কাজ করে **একই account ও একই Region**-এর ভেতরে, আর সেখানে তার নাম অনন্য হতে হয়। নতুন একটি function, `Fn::GetStackOutput`, export ছাড়াই output পড়তে পারে, অন্য account বা Region থেকেও। কিন্তু এটি দুর্বল সংযোগ: প্রথম stack-কে মুছে যাওয়া থেকে বাঁচায় না।

- [ ] মোছার অনুরোধ ফিরিয়ে দেওয়া হয়েছে, আর export-টি কে ব্যবহার করছে তা বলতে পারেন

## লেভেল 7: একই application SAM দিয়ে

**লক্ষ্য:** SAM আপনার হয়ে কী কী লেখে, তা দেখা।

এটি `template.yaml` নামে সেভ করুন:

```yaml
AWSTemplateFormatVersion: "2010-09-09"
Transform: AWS::Serverless-2016-10-31
Description: DVA lab - the visit counter with SAM

Parameters:
  Runtime:
    Type: String

Resources:
  Visits:
    Type: AWS::Serverless::SimpleTable

  Count:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri: dist/count.zip
      Handler: count.handler
      Runtime: !Ref Runtime
      Architectures: [arm64]
      MemorySize: 128
      Timeout: 10
      Environment:
        Variables:
          STAGE: sam
          TABLE: !Ref Visits
      Policies:
        - Version: "2012-10-17"
          Statement:
            - Effect: Allow
              Action: dynamodb:UpdateItem
              Resource: !GetAtt Visits.Arn

Outputs:
  FunctionName:
    Value: !Ref Count
```

Template-এ ভুল আছে কি না দেখুন:

```bash
sam validate --lint --region "$AWS_REGION"
```

Deploy করুন:

```bash
sam deploy --stack-name dva-lab-count-sam --region "$AWS_REGION" --resolve-s3 \
  --capabilities CAPABILITY_IAM --no-confirm-changeset \
  --parameter-overrides "Runtime=$RUNTIME"
```

একটি visit গুনুন:

```bash
./visit.sh dva-lab-count-sam
```

SAM কী কী তৈরি করেছে, দেখুন:

```bash
aws cloudformation describe-stack-resources --stack-name dva-lab-count-sam \
  --query "StackResources[].[LogicalResourceId, ResourceType]" --output text
```

আপনি দুটি resource বর্ণনা করেছেন, পেয়েছেন **তিনটি**: trust policy সহ role-টি SAM লিখেছে। `Transform` line-টির কারণেই CloudFormation template-টিকে বিস্তৃত করে। ফলাফল একটি সাধারণ stack, যার event, change set ও drift সবই আছে।

- `--resolve-s3` দিলে SAM নিজের একটি bucket তৈরি করে ব্যবহার করে, তাই `package` লাগে না।
- Dependency সহ আসল code-এর ক্ষেত্রে আগে `sam build` চালাতে হয়। এখানে সেই কাজ করে `build.sh`।

- **`sam sync --watch`** code-এর প্রতিটি পরিবর্তন কয়েক সেকেন্ডে একটি development stack-এ পাঠায়। Code-এর ক্ষেত্রে এটি CloudFormation-কে পাশ কাটায়, তাই stack-এ drift হয়। Production-এ কখনো ব্যবহার করবেন না।
- Template খুব বড় হয়ে গেলে **nested stack**-এ ভাগ করা যায়: একটি মূল stack-এর ভেতরে অন্যগুলো থাকে `AWS::CloudFormation::Stack` হিসেবে। এগুলো একসঙ্গে তৈরি হয় ও মোছে। যে অংশের নিজস্ব জীবন আছে, তার জন্য লেভেল 6-এর মতো export ব্যবহার করুন।
- **`cfn-lint`** আপনার computer-এই template যাচাই করে। `sam validate --lint`-ও এটি ব্যবহার করে।

- [ ] যে resource আপনি লেখেননি, তার নাম বলতে পারেন

## লেভেল 8: একই application CDK দিয়ে

**লক্ষ্য:** এমন একটি program লেখা, যা template লিখে দেয়।

### ধাপ 8.1: Program

::: python
```bash
python3 -m venv .venv
.venv/bin/pip install --quiet aws-cdk-lib constructs
```

এটি `app.py` নামে সেভ করুন:

```python
import os

from aws_cdk import App, CfnOutput, Duration, RemovalPolicy, Stack
from aws_cdk import aws_dynamodb as dynamodb
from aws_cdk import aws_lambda as lambda_


class CounterStack(Stack):
    def __init__(self, scope, name):
        super().__init__(scope, name)
        visits = dynamodb.TableV2(
            self, "Visits",
            partition_key=dynamodb.Attribute(name="id", type=dynamodb.AttributeType.STRING),
            removal_policy=RemovalPolicy.DESTROY,
        )
        count = lambda_.Function(
            self, "Count",
            code=lambda_.Code.from_asset("dist/count.zip"),
            handler="count.handler",
            runtime=lambda_.Runtime(os.environ["RUNTIME"]),
            architecture=lambda_.Architecture.ARM_64,
            timeout=Duration.seconds(10),
            environment={"STAGE": "cdk", "TABLE": visits.table_name},
        )
        visits.grant(count, "dynamodb:UpdateItem")
        CfnOutput(self, "FunctionName", value=count.function_name)


app = App()
CounterStack(app, "dva-lab-count-cdk")
app.synth()
```

এটি `cdk.json` নামে সেভ করুন:

```json
{ "app": ".venv/bin/python app.py" }
```
:::

::: node
```bash
npm init -y > /dev/null
npm install --silent aws-cdk-lib constructs
```

এটি `app.mjs` নামে সেভ করুন:

```javascript
import { App, CfnOutput, Duration, RemovalPolicy, Stack } from "aws-cdk-lib";
import * as dynamodb from "aws-cdk-lib/aws-dynamodb";
import * as lambda from "aws-cdk-lib/aws-lambda";

class CounterStack extends Stack {
  constructor(scope, name) {
    super(scope, name);
    const visits = new dynamodb.TableV2(this, "Visits", {
      partitionKey: { name: "id", type: dynamodb.AttributeType.STRING },
      removalPolicy: RemovalPolicy.DESTROY,
    });
    const count = new lambda.Function(this, "Count", {
      code: lambda.Code.fromAsset("dist/count.zip"),
      handler: "count.handler",
      runtime: new lambda.Runtime(process.env.RUNTIME),
      architecture: lambda.Architecture.ARM_64,
      timeout: Duration.seconds(10),
      environment: { STAGE: "cdk", TABLE: visits.tableName },
    });
    visits.grant(count, "dynamodb:UpdateItem");
    new CfnOutput(this, "FunctionName", { value: count.functionName });
  }
}

new CounterStack(new App(), "dva-lab-count-cdk");
```

এটি `cdk.json` নামে সেভ করুন:

```json
{ "app": "node app.mjs" }
```
:::

::: rust
**Rust-এর জন্য কোনো CDK নেই।** এতে সমস্যা হয় না: infrastructure-এর ভাষা আর function-এর ভাষা এক হতে হবে, এমন নয়। এই program JavaScript-এ লেখা, আর এটি আপনার Rust function-ই deploy করে।

```bash
npm init -y > /dev/null
npm install --silent aws-cdk-lib constructs
```

এটি `app.mjs` নামে সেভ করুন:

```javascript
import { App, CfnOutput, Duration, RemovalPolicy, Stack } from "aws-cdk-lib";
import * as dynamodb from "aws-cdk-lib/aws-dynamodb";
import * as lambda from "aws-cdk-lib/aws-lambda";

class CounterStack extends Stack {
  constructor(scope, name) {
    super(scope, name);
    const visits = new dynamodb.TableV2(this, "Visits", {
      partitionKey: { name: "id", type: dynamodb.AttributeType.STRING },
      removalPolicy: RemovalPolicy.DESTROY,
    });
    const count = new lambda.Function(this, "Count", {
      code: lambda.Code.fromAsset("dist/count.zip"),
      handler: "count.handler",
      runtime: new lambda.Runtime(process.env.RUNTIME),
      architecture: lambda.Architecture.ARM_64,
      timeout: Duration.seconds(10),
      environment: { STAGE: "cdk", TABLE: visits.tableName },
    });
    visits.grant(count, "dynamodb:UpdateItem");
    new CfnOutput(this, "FunctionName", { value: count.functionName });
  }
}

new CounterStack(new App(), "dva-lab-count-cdk");
```

এটি `cdk.json` নামে সেভ করুন:

```json
{ "app": "node app.mjs" }
```
:::

`TableV2` ও `Function` হলো **construct**: বুঝেশুনে ঠিক করা default সহ তৈরি অংশ। `grant` আপনার হয়ে policy লিখে দেয়, আর শুধু সেই action-এর জন্য, যার নাম আপনি বলেছেন।

### ধাপ 8.2: Template দেখুন

Program-টি চালান:

```bash
npx --yes --package aws-cdk cdk synth --quiet
```

Template-এর type-গুলো দেখুন:

```bash
grep '"Type": "AWS' cdk.out/dva-lab-count-cdk.template.json
```

**Synthesis** আপনার program চালায়, আর `cdk.out`-এ একটি CloudFormation template লেখে। এর জন্য AWS-এ কোনো call লাগে না। বেশির ভাগ type আপনার চেনা। `TableV2` যা তৈরি করে, তা হলো `GlobalTable`: এমন table, যার কপি অন্য Region-এও থাকতে পারে, এখানে আছে মাত্র একটি।

### ধাপ 8.3: Deploy করুন

Account ও Region প্রস্তুত করুন:

```bash
npx --yes --package aws-cdk cdk bootstrap "aws://$ACCOUNT_ID/$AWS_REGION"
```

কী কী বদলাবে, দেখুন:

```bash
npx --yes --package aws-cdk cdk diff
```

Stack deploy করুন:

```bash
npx --yes --package aws-cdk cdk deploy --require-approval never
```

প্রতিটি account ও Region-এ একবার **bootstrapping** লাগে। এতে `CDKToolkit` নামে একটি stack তৈরি হয়, যাতে file রাখার bucket, image রাখার repository ও deployment-এর role থাকে। `cdk diff` হলো CDK-র আগাম দর্শন: এতে "replace" বা "destroy" খুঁজুন।

```bash
./visit.sh dva-lab-count-cdk
```

| | CloudFormation | SAM | CDK |
| --- | --- | --- | --- |
| আপনি লেখেন | YAML বা JSON | আরও ছোট YAML | একটি program |
| যেখানে ভালো | সবকিছু, পূর্ণ নিয়ন্ত্রণ সহ | Serverless application | Loop, test ও ভাগ করা অংশ |
| আগাম দর্শন | Change set | Change set | `cdk diff` |
| প্রস্তুতি | `package` | `sam build` | `cdk synth` |
| শুরুতে লাগে | একটি bucket | `--resolve-s3` | `cdk bootstrap` |
| শেষ পর্যন্ত | **একটি stack** | **একটি stack** | **একটি stack** |

- [ ] Synthesize করা template-এ role খুঁজে পেয়েছেন, অথচ আপনি তা লেখেননি
- [ ] "this stack uses assets … not bootstrapped" error-টি ব্যাখ্যা করতে পারেন

## কিছু ভুল হলে

| যা দেখছেন | সম্ভাব্য কারণ | যা করবেন |
| --- | --- | --- |
| `InsufficientCapabilitiesException` | Template IAM resource তৈরি করে | `--capabilities CAPABILITY_IAM` যোগ করুন, আর role-এর নাম নিজে দিলে `CAPABILITY_NAMED_IAM` |
| `is in ROLLBACK_COMPLETE state and can not be updated` | প্রথমবার তৈরি করা ব্যর্থ হয়েছে | Event পড়ুন, stack মুছুন, আবার deploy করুন |
| `No changes to deploy` | Template আগের মতোই আছে | শুধু code বদলে থাকলে আবার `package` চালান |
| `already exists` | নির্দিষ্ট নামের resource আগে থেকেই আছে | নাম নিজে দেবেন না, বা অন্য নাম দিন |
| Circular dependency | দুটি resource একে অন্যের উল্লেখ করে | আলাদা একটি resource দিয়ে চক্রটি ভাঙুন |
| `No export named … found` | ভুল নাম, account বা Region | `list-exports` দেখুন |
| Bucket-এর জন্য `DELETE_FAILED` | এখনো object আছে | খালি করে আবার stack মুছুন |
| `… is not bootstrapped` | এখানে CDK কখনো প্রস্তুত করা হয়নি | এই account ও Region-এর জন্য `cdk bootstrap` |
| Deployment হাতে করা পরিবর্তন ফিরিয়ে নেয় | Template-এ অন্য মান আছে | সব সময় template বদলান, কখনো resource নয় |

## Clean up

`~/dva-iac-lab` folder থেকে এটি চালান। শুধু ল্যাবের তৈরি জিনিসই মুছবে। কোনো লেভেল বাদ দিয়ে থাকলে তার "not found" message উপেক্ষা করুন।

### ধাপ 1: Stack-গুলো

```bash
source lab.env
npx --yes --package aws-cdk cdk destroy --force
sam delete --stack-name dva-lab-count-sam --region "$AWS_REGION" --no-prompts
aws cloudformation delete-stack --stack-name dva-lab-watch
aws cloudformation wait stack-delete-complete --stack-name dva-lab-watch
for stack in dva-lab-count dva-lab-count-prod; do
  aws cloudformation delete-stack --stack-name "$stack"
  aws cloudformation wait stack-delete-complete --stack-name "$stack"
done
```

SAM ও CDK-র function নিজেদের log group লিখেছে, যা কোনো stack-এর অংশ নয়:

```bash
aws logs describe-log-groups --log-group-name-prefix /aws/lambda/dva-lab-count \
  --query "logGroups[].[logGroupName]" --output text > groups.txt
while read -r group; do
  aws logs delete-log-group --log-group-name "$group"
done < groups.txt
```

### ধাপ 2: Policy যা রেখে দিয়েছে

```bash
aws dynamodb list-tables --query "TableNames[?starts_with(@, 'dva-lab-count')]"
```

দুটি table রয়ে গেছে, প্রতিটি stage-এর একটি করে, ঠিক যেমন `DeletionPolicy` বলেছে। এগুলো আর কোনো stack-এর অংশ নয়, আর কেউ আপনাকে মনেও করিয়ে দিত না। এগুলো ও bucket মুছে ফেলুন:

```bash
aws dynamodb list-tables --output text \
  --query "TableNames[?starts_with(@, 'dva-lab-count')]" | tr '\t' '\n' > tables.txt
while read -r table; do
  aws dynamodb delete-table --table-name "$table" --query TableDescription.TableStatus
done < tables.txt
aws s3 rm "s3://$BUCKET" --recursive --quiet
aws s3api delete-bucket --bucket "$BUCKET"
```

### ধাপ 3: কিছু বাকি নেই, যাচাই করুন

```bash
aws cloudformation describe-stacks \
  --query "Stacks[?starts_with(StackName, 'dva-lab')].StackName"
aws lambda list-functions \
  --query "Functions[?starts_with(FunctionName, 'dva-lab')].FunctionName"
aws dynamodb list-tables --query "TableNames[?starts_with(@, 'dva-lab')]"
aws s3api list-buckets --query "Buckets[?starts_with(Name, 'dva-lab')].Name"
aws logs describe-log-groups --log-group-name-prefix /aws/lambda/dva-lab \
  --query "logGroups[].logGroupName"
rm -f lab.env reply.json tables.txt groups.txt packaged.yaml
```

পাঁচটিই খালি আসার কথা, যদি না অন্য ল্যাবের resource থেকে থাকে। দুটি সহায়ক জিনিস থেকে যায়: SAM-এর bucket `aws-sam-cli-managed-default…`, আর CDK-র stack `CDKToolkit`। খরচ প্রায় শূন্য। অন্য কোথাও SAM বা CDK ব্যবহার করলে রেখে দিন।

- [ ] ল্যাবের কোনো stack, function, table, bucket বা log group বাকি নেই

## Flashcards

- কোন section সব template-এ থাকতেই হবে? :: `Resources`
- Table-এর জন্য `Ref` কী দেয়? :: তার নাম। ARN-এর জন্য `Fn::GetAtt`।
- Change set কী করে? :: Update কী কী করবে তা দেখায়। Execute না করা পর্যন্ত কিছুই বদলায় না।
- `Replacement: True` মানে কী? :: নতুন একটি resource তৈরি হয়, আর কোনো policy না রাখলে পুরোনোটি মুছে যায়।
- Stack মুছলেও table রাখে কোন setting? :: `DeletionPolicy: Retain`
- Replace হওয়ার সময় পুরোনো table রাখে কোন setting? :: `UpdateReplacePolicy: Retain`
- Update ব্যর্থ হলে কী হয়? :: সব শেষ ভালো অবস্থায় ফিরে যায়: `UPDATE_ROLLBACK_COMPLETE`।
- `ROLLBACK_COMPLETE` অবস্থার stack দিয়ে কী করা যায়? :: শুধু পড়া আর মোছা।
- Drift হওয়া resource কীভাবে আগের অবস্থায় আনবেন? :: Drift-aware change set দিয়ে: `--deployment-mode REVERT_DRIFT`। একই template দিয়ে সাধারণ update কিছুই বদলায় না।
- Drift কী? :: আসল resource template থেকে আলাদা, কারণ কেউ CloudFormation-এর বাইরে তা বদলেছে।
- একটি stack অন্যটির output কীভাবে ব্যবহার করে? :: প্রথমটি export করে, দ্বিতীয়টি `Fn::ImportValue` দিয়ে পড়ে। একই account ও Region-এ।
- `Transform: AWS::Serverless-2016-10-31` কী করে? :: এর কারণে CloudFormation SAM-এর ছোট resource-গুলোকে বিস্তৃত করে।
- `cdk synth` কী করে? :: আপনার program চালায়, আর একটি CloudFormation template লেখে।
- `cdk bootstrap` কীসের জন্য? :: প্রতিটি account ও Region-এ একবার একটি bucket ও কিছু role প্রস্তুত করতে।

## Sources

- [Change sets](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/using-cfn-updating-stacks-changesets.html)
- [DeletionPolicy](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/aws-attribute-deletionpolicy.html)
- [UpdateReplacePolicy](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/aws-attribute-updatereplacepolicy.html)
- [Drift](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/using-cfn-stack-drift.html)
- [Drift-aware change sets](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/drift-aware-change-sets.html)
- [Exports](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/using-cfn-stack-exports.html)
- [Troubleshooting CloudFormation](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/troubleshooting.html)
- [What SAM generates for a function](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/sam-specification-generated-resources-function.html)
- [CDK bootstrapping](https://docs.aws.amazon.com/cdk/v2/guide/bootstrapping.html)

## Question 1

**Domain:** Testing and Deployment
**Topic:** Change sets

একজন developer-কে এমন একটি stack update করতে হবে, যাতে গ্রাহকদের data সহ একটি DynamoDB table আছে। অপ্রত্যাশিত replacement-এর কারণে data হারানো চলবে না।

Developer-এর সবার আগে (FIRST) কী করা উচিত?

- A. রাতে deploy করা, যখন গ্রাহক কম
- B. একটি change set তৈরি করে `Replacement`-এর মান দেখা
- C. Drift detection চালানো
- D. Stack মুছে আবার তৈরি করা

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Change set প্রতিটি পরিবর্তন দেখায়, আর কিছু ঘটার আগেই বলে দেয় তা resource replace করবে কি না। দিনের কোন সময়, তা data বাঁচায় না। Drift detection বর্তমান অবস্থাকে template-এর সঙ্গে মেলায়, পরিকল্পিত update দেখে না। Stack মোছা তো সেই ঝুঁকিটাই, যা এড়ানো দরকার।

</details>

## Question 2

**Domain:** Testing and Deployment
**Topic:** Failed creation

একটি নতুন stack-এর প্রথম deployment ব্যর্থ হলো। Template ঠিক করে developer আবার deploy করলেন, আর দেখলেন stack-টি "is in ROLLBACK_COMPLETE state and can not be updated"।

Developer-এর কী করা উচিত?

- A. Stack মুছে আবার deploy করা
- B. `continue-update-rollback` call করা
- C. `UPDATE` ধরনের একটি change set তৈরি করা
- D. Rollback শেষ হওয়া পর্যন্ত অপেক্ষা করা

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** ব্যর্থ creation-এর পর আগের কোনো অবস্থা থাকে না, তাই stack-টি শুধু পড়া আর মোছা যায়। Rollback চালিয়ে যাওয়ার command হলো `UPDATE_ROLLBACK_FAILED`-এর জন্য। Change set-ও একটি update, তাই তা-ও ফিরিয়ে দেওয়া হয়। Rollback তো আগেই শেষ।

</details>

## Question 3

**Domain:** Troubleshooting and Optimization
**Topic:** Drift

একটি function-এর memory তার CloudFormation template-এ যা লেখা, তার চেয়ে বেশি। Developer অপরিবর্তিত template আবার deploy করলেন, কিন্তু memory একই রইল।

কারণ কী?

- A. Lambda memory কমাতে দেয় না
- B. Stack-এর `CAPABILITY_IAM` লাগবে
- C. CloudFormation নতুন template-কে আগেরটির সঙ্গে মেলায়, আর কোনো পরিবর্তন দেখে না
- D. Template-এ drift detection চালু করতে হবে

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** দুই template-এ তফাত না থাকলে কিছুই update হয় না। Drift detection আসল function-এর সঙ্গে তফাতটি দেখাত, কিন্তু এটি template-এর কোনো setting নয়। Memory যেকোনো সময় কমানো যায়, আর capability লাগে শুধু IAM resource-এর জন্য।

</details>

## Question 4

**Domain:** Development with AWS Services
**Topic:** Intrinsic functions

একটি template একটি DynamoDB table ও একটি role তৈরি করে। Role-এর policy-তে table-এর ARN দরকার।

`Resource`-এর জন্য developer কোন মান ব্যবহার করবেন?

- A. `!Ref Table`
- B. `!ImportValue Table`
- C. `!FindInMap [Table, Arn]`
- D. `!GetAtt Table.Arn`

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** `Fn::GetAtt` ARN-এর মতো attribute দেয়। `Ref` দেয় table-এর নাম। `Fn::ImportValue` অন্য stack-এর export পড়ে। `Fn::FindInMap` পড়ে `Mappings` section-এর নির্দিষ্ট মান।

</details>

## Question 5

**Domain:** Testing and Deployment
**Topic:** Choosing a tool

একটি team TypeScript ভালো জানে। তারা একটি loop-এ 12টি প্রায় একই রকম stack তৈরি করতে চায়, আর infrastructure পরীক্ষা করতে চায় তাদের চেনা test tool দিয়ে।

Team-টির কী ব্যবহার করা উচিত?

- A. AWS CDK
- B. প্রতিটি stack-এর জন্য একটি করে CloudFormation template
- C. একটি shell script-এ AWS CLI
- D. Drift detection

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** CDK-তে infrastructure একটি program, তাই loop, ভাগ করা construct ও unit test স্বাভাবিক ব্যাপার। 12টি template-এ একই লেখা বারবার থাকত। আলাদা আলাদা command-এর script-এ rollback নেই, আর তা বর্তমান অবস্থা জানে না। Drift detection শুধু তফাত জানায়।

</details>
