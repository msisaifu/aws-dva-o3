# Infrastructure as code lab: from zero to advanced

**Domains:** Testing and Deployment, Development with AWS Services, Security

In this lab you deploy the same small application three times: with CloudFormation, with SAM and with the CDK. In between, you preview a dangerous change, cause a failure on purpose and watch CloudFormation clean up, and catch somebody who changed things by hand. The code comes in **Python, Node.js and Rust**: choose the one you like.

```flow
**Levels 1 to 2:** one template, two stages
**Levels 3 to 4:** look before you leap, and fall softly
**Levels 5 to 6:** changes by hand, and stacks that share
**Levels 7 to 8:** the same application with SAM and with the CDK
```

## Objectives

- [ ] Read and deploy a CloudFormation template with parameters, a mapping and conditions
- [ ] Find a replacement in a change set before it costs you data
- [ ] Read the reason for a failed deployment, and explain what a rollback does
- [ ] Detect drift, and correct it
- [ ] Share a value between two stacks
- [ ] Describe the same application with SAM and with the CDK

## Level 0: Get ready

### What you need

- An AWS account that you use for learning, never one that runs real systems
- An IAM identity that may manage CloudFormation, S3, Lambda, IAM roles, DynamoDB, CloudWatch and logs, and for Level 8 also ECR and Parameter Store. Don't use the root user.
- AWS CLI version 2, `zip`, and a terminal running bash or zsh. On Windows, use WSL.
- For Level 7, the [AWS SAM CLI](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html)
- For Level 8, [Node.js](https://nodejs.org/) 22 or later, in every language: the CDK's command line tool needs it

> **Choose your language** with the tabs on any code block: Python, Node.js or Rust. The code changes, and the AWS commands stay the same. Stay with one language until the end.

::: python
Nothing else to install. The Lambda runtime already includes `boto3`, the AWS SDK for Python.
:::

::: node
Nothing else to install. The Lambda runtime already includes version 3 of the AWS SDK for JavaScript.
:::

::: rust
Install [Rust](https://www.rust-lang.org/tools/install) and [Cargo Lambda](https://www.cargo-lambda.info/guide/installation.html). Check both with `cargo lambda --version`.
:::

> **Cost:** CloudFormation, SAM and the CDK have no charge for the resources in this lab. The function, the table, the logs and the small files in S3 stay in the free tier or cost a fraction of a cent. The two alarms cost about US$0.20 for a whole month, and you delete them today.

### Step 0.1: Make a folder and a settings file

```bash
mkdir -p ~/dva-iac-lab
cd ~/dva-iac-lab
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

Choose a bucket name, and load the settings:

```bash
echo 'export BUCKET=dva-lab-iac-${ACCOUNT_ID}-${AWS_REGION}' >> lab.env
source lab.env
```

Check which account and identity you are using:

```bash
aws sts get-caller-identity
```

Create the bucket:

```bash
aws s3api create-bucket --bucket "$BUCKET" --query Location \
  --create-bucket-configuration "LocationConstraint=$AWS_REGION"
```

If the ARN ends in `:root`, stop and switch to another identity. CloudFormation will fetch the function's code from this bucket.

> **Each time you open a new terminal**, run `cd ~/dva-iac-lab` and then `source lab.env`.

### Step 0.2: The application

A function counts visits in a table. It's small on purpose, because this lab is about everything around it.

::: python
Save this as `count.py`:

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

Save this as `build.sh`:

```bash
#!/bin/bash
set -e
rm -rf dist
mkdir dist
zip -q dist/count.zip count.py
```
:::

::: node
Save this as `count.mjs`:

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

Save this as `build.sh`:

```bash
#!/bin/bash
set -e
rm -rf dist
mkdir dist
zip -q dist/count.zip count.mjs
```
:::

::: rust
Save this as `Cargo.toml`:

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

Save this as `src/bin/count.rs`:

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

Save this as `build.sh`:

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

The first build takes a few minutes, and later ones are quick.
:::

```bash
chmod +x build.sh
./build.sh
```

- [ ] `dist/count.zip` exists

## Level 1: Your first stack

**Goal:** turn a file into a running application.

### Step 1.1: The template

Read the `Resources` first. The other sections make them flexible.

Save this as `stack.yaml`:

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

You don't say in which order to create things. CloudFormation sees that the function mentions the role and the table, so it creates those first.

### Step 1.2: Deploy it

Save this as `deploy.sh`:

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

- **`package`** uploads `dist/count.zip` and writes a copy of the template with the address in S3.
- **`deploy`** creates the stack, or updates it if it exists, and waits.
- **`--capabilities CAPABILITY_IAM`** is your signature: you know that this template creates an IAM role.

Allow the script to run, and check the template for mistakes:

```bash
chmod +x deploy.sh
aws cloudformation validate-template --template-body file://stack.yaml --query Description
```

Deploy the stack:

```bash
./deploy.sh dva-lab-count
```

Show its outputs:

```bash
aws cloudformation describe-stacks --stack-name dva-lab-count --output text \
  --query "Stacks[0].Outputs[].[OutputKey, OutputValue]"
```

Save this as `visit.sh`:

```bash
#!/bin/bash
name=$(aws cloudformation describe-stacks --stack-name "$1" --output text \
  --query "Stacks[0].Outputs[?OutputKey=='FunctionName'].OutputValue")
aws lambda invoke --function-name "$name" --payload '{}' \
  --cli-binary-format raw-in-base64-out reply.json > /dev/null && cat reply.json && echo
```

Count a visit:

```bash
chmod +x visit.sh
./visit.sh dva-lab-count
```

Count another one:

```bash
./visit.sh dva-lab-count
```

You didn't choose the names of the function and the table. CloudFormation did, and that's a good thing: a second stack from the same template can't collide with the first.

### Step 1.3: See what it did

```bash
aws cloudformation describe-stack-events --stack-name dva-lab-count --output text \
  --query "reverse(StackEvents)[].[LogicalResourceId, ResourceStatus]"
```

- [ ] The counter counts
- [ ] In the events, you can find the table before the function

> **For the exam:** `Ref` gives the value of a parameter, or a resource's main identifier: for a table and a function, that's the **name**. For the ARN, use `!GetAtt`.

## Level 2: One template, two stages

**Goal:** the same file for development and production.

Deploy the same template as production:

```bash
./deploy.sh dva-lab-count-prod Stage=prod
```

Count a visit there:

```bash
./visit.sh dva-lab-count-prod
```

Compare the resources of the two stacks:

```bash
for stack in dva-lab-count dva-lab-count-prod; do
  echo "$stack"
  aws cloudformation describe-stack-resources --stack-name "$stack" --output text \
    --query "StackResources[].LogicalResourceId"
done
```

Production starts at 1 again, because it has its own table. And it has one resource more: the alarm.

| Section | In this template |
| --- | --- |
| **Parameters** | Questions at deployment: `Stage`, `Runtime`, `Reserved` |
| **Mappings** | A fixed table: 128 MB for `dev`, 256 MB for `prod` |
| **Conditions** | `IsProd` decides whether the alarm exists |
| **Resources** | The only section that every template needs |
| **Outputs** | Results, for you or for other stacks |

`!Ref "AWS::NoValue"` is a useful trick: with it, a property disappears, as if you had never written it.

- [ ] Two stacks, one file, and only one alarm

## Level 3: Look before you leap

**Goal:** tell a harmless change from a dangerous one.

Save this as `preview.sh`:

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

First a harmless change, more memory:

```bash
chmod +x preview.sh
perl -pi -e 's/Memory: 128/Memory: 192/' stack.yaml
```

Look at what would change:

```bash
./preview.sh
```

Deploy the change:

```bash
./deploy.sh dva-lab-count
```

One line says `Modify  Count  False`: the function is changed in place. Now a colleague finds that the table's key should be called `page`:

```bash
perl -pi -e 's/AttributeName: id/AttributeName: page/' stack.yaml
```

Look at what would change:

```bash
./preview.sh
```

The line for `Visits` says `Conditional`: the table **may** be replaced, and CloudFormation can't say for certain in advance. Treat it like `True`. When we executed this change on a copy, the table was replaced. **Replacement** means a new, empty table, and your function would use it. The visits so far would be in the old one. A key can't be changed in place.

You saw it in time, so take the change back:

```bash
perl -pi -e 's/AttributeName: page/AttributeName: id/' stack.yaml
```

Check that the counter still works:

```bash
./visit.sh dva-lab-count
```

Two settings protect the data if somebody doesn't look:

- **`UpdateReplacePolicy: Retain`** keeps the old table when it's replaced.
- **`DeletionPolicy: RetainExceptOnCreate`** keeps the table when the stack is deleted, but not when its very first creation fails. Plain `Retain` would leave an empty table behind even then.

- [ ] You found the possible replacement in a change set, and you didn't execute it

> **For the exam:** "check whether an update will replace a resource, before anything happens" means a **change set**.

## Level 4: Fall softly

**Goal:** cause a failure, read the reason, and see what is left.

### Step 4.1: A failed update

Reserve 5,000 concurrent executions for the function. That's more than the account has. At the same time, change something harmless, the timeout:

```bash
perl -pi -e 's/Timeout: 10/Timeout: 20/' stack.yaml
```

Deploy it with the reservation:

```bash
./deploy.sh dva-lab-count Reserved=5000
```

Ask for the stack's status:

```bash
aws cloudformation describe-stacks --stack-name dva-lab-count \
  --query "Stacks[0].StackStatus"
```

Find the reason in the events:

```bash
aws cloudformation describe-stack-events --stack-name dva-lab-count \
  --query "StackEvents[?contains(ResourceStatus, 'FAILED')].[LogicalResourceId, ResourceStatusReason]"
```

Check that the counter still works:

```bash
./visit.sh dva-lab-count
```

Check the function's memory and timeout:

```bash
aws lambda list-functions \
  --query "Functions[?starts_with(FunctionName, 'dva-lab-count-Count')].[MemorySize, Timeout]"
```

- The status is `UPDATE_ROLLBACK_COMPLETE`. That sounds bad, but it's a healthy state: everything is as it was before.
- The reason is in the **events**, not in the message from `deploy`. If there are several, the **earliest** one is the cause, and it's at the **bottom**: the list starts with the newest.
- The timeout is still 10, although nothing was wrong with it. By default, an update works completely or not at all.

### Step 4.2: A failed creation

Create a new stack with the same mistake:

```bash
./deploy.sh dva-lab-count-try Reserved=5000
```

Ask for its status:

```bash
aws cloudformation describe-stacks --stack-name dva-lab-count-try \
  --query "Stacks[0].StackStatus"
```

A new stack has no earlier state to go back to. So CloudFormation deletes what it had created, and the empty stack stays in `ROLLBACK_COMPLETE`, so that you can read the events. It can't be updated any more. Delete it:

```bash
aws cloudformation delete-stack --stack-name dva-lab-count-try
```

Wait until it is gone:

```bash
aws cloudformation wait stack-delete-complete --stack-name dva-lab-count-try
```

Take back the change of the timeout:

```bash
perl -pi -e 's/Timeout: 20/Timeout: 10/' stack.yaml
```

| Status | Meaning | What now? |
| --- | --- | --- |
| `UPDATE_ROLLBACK_COMPLETE` | Back to the last good state | Correct the template, deploy again |
| `ROLLBACK_COMPLETE` | The first creation failed | Delete the stack, then create it again |
| `UPDATE_ROLLBACK_FAILED` | The rollback got stuck too | Correct what blocks it, then `continue-update-rollback` |
| `DELETE_FAILED` | Something can't be deleted, such as a bucket with files | Empty it, or keep it, and delete again |

- [ ] You found the reason in the events
- [ ] You can say why the two failures ended in different states

## Level 5: Somebody changed it by hand

**Goal:** find a change that isn't in the template.

Find the function's name and save it. This prints nothing:

```bash
NAME=$(aws cloudformation describe-stacks --stack-name dva-lab-count --output text \
  --query "Stacks[0].Outputs[?OutputKey=='FunctionName'].OutputValue")
```

Late at night, a colleague gives the function more memory directly:

```bash
aws lambda update-function-configuration --function-name "$NAME" \
  --memory-size 1024 --query MemorySize
```

Save this as `drift.sh`:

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

Look for drift:

```bash
chmod +x drift.sh
./drift.sh dva-lab-count
```

Deploy the same template again:

```bash
./deploy.sh dva-lab-count
```

`DRIFTED`: CloudFormation expected 192 and found 1024. But deploying the same template again corrects **nothing**. CloudFormation compares the new template with the **old template**, and those are equal.

There is a special kind of change set for this. It compares the template with the **real** resources:

Save this as `revert.sh`:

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

Undo the change:

```bash
chmod +x revert.sh
./revert.sh dva-lab-count
```

Look for drift again:

```bash
./drift.sh dva-lab-count
```

If your AWS CLI doesn't know `--deployment-mode`, update it.

- [ ] You found the drift, and removed it
- [ ] You can say why a normal deployment didn't

> **For the exam:** "find out whether resources were changed outside CloudFormation" means **drift detection**. It reports, and by itself it corrects nothing.

## Level 6: Stacks that share

**Goal:** use a value from another stack, and see how it's protected.

The counter's stack exports the name of its table. A second stack, perhaps from another team, uses it:

Save this as `watch.yaml`:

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

Deploy the second stack:

```bash
aws cloudformation deploy --template-file watch.yaml --stack-name dva-lab-watch
```

List the exports:

```bash
aws cloudformation list-exports --output text \
  --query "Exports[?starts_with(Name, 'dva-lab')].[Name, Value]"
```

See who uses this one:

```bash
aws cloudformation list-imports --export-name dva-lab-count-table
```

Try to delete the counter's stack:

```bash
aws cloudformation delete-stack --stack-name dva-lab-count
```

Wait a moment, then ask what happened:

```bash
sleep 10
aws cloudformation describe-stacks --stack-name dva-lab-count \
  --query "Stacks[0].[StackStatus, StackStatusReason]"
```

CloudFormation refuses to delete the counter while another stack uses its export. The export can't be changed either. That's the protection, and also the price: the two stacks are now tied together. If you want a loose connection, put the value into Parameter Store.

An export works within **one account and one Region**, and its name must be unique there. A newer function, `Fn::GetStackOutput`, reads an output without an export, also from another account or Region. But it's a weak reference: it doesn't protect the first stack from being deleted.

- [ ] The deletion was refused, and you can say by whom the export is used

## Level 7: The same application with SAM

**Goal:** see what SAM writes for you.

Save this as `template.yaml`:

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

Check the template for mistakes:

```bash
sam validate --lint --region "$AWS_REGION"
```

Deploy it:

```bash
sam deploy --stack-name dva-lab-count-sam --region "$AWS_REGION" --resolve-s3 \
  --capabilities CAPABILITY_IAM --no-confirm-changeset \
  --parameter-overrides "Runtime=$RUNTIME"
```

Count a visit:

```bash
./visit.sh dva-lab-count-sam
```

List what SAM created:

```bash
aws cloudformation describe-stack-resources --stack-name dva-lab-count-sam \
  --query "StackResources[].[LogicalResourceId, ResourceType]" --output text
```

You described two resources and got **three**: SAM wrote the role with its trust policy. `Transform` is the line that makes CloudFormation expand the template. The result is an ordinary stack, with events, change sets and drift.

- `--resolve-s3` lets SAM create and use its own bucket, so `package` isn't needed.
- For real code with dependencies, `sam build` comes first. Here, `build.sh` does that job.

- **`sam sync --watch`** sends each change of your code to a development stack within seconds. It goes around CloudFormation for code, so the stack drifts. Never use it for production.
- A template that has become too large can be split into **nested stacks**: one parent stack contains others as `AWS::CloudFormation::Stack`. They are created and deleted together. For parts with a life of their own, use exports, as in Level 6.
- **`cfn-lint`** checks a template on your computer. `sam validate --lint` uses it too.

- [ ] You can name the resource that you didn't write

## Level 8: The same application with the CDK

**Goal:** write a program that writes the template.

### Step 8.1: The program

::: python
```bash
python3 -m venv .venv
.venv/bin/pip install --quiet aws-cdk-lib constructs
```

Save this as `app.py`:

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

Save this as `cdk.json`:

```json
{ "app": ".venv/bin/python app.py" }
```
:::

::: node
```bash
npm init -y > /dev/null
npm install --silent aws-cdk-lib constructs
```

Save this as `app.mjs`:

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

Save this as `cdk.json`:

```json
{ "app": "node app.mjs" }
```
:::

::: rust
**There is no CDK for Rust.** That's no obstacle: the language of the infrastructure doesn't have to be the language of the function. This program is in JavaScript, and it deploys your Rust function.

```bash
npm init -y > /dev/null
npm install --silent aws-cdk-lib constructs
```

Save this as `app.mjs`:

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

Save this as `cdk.json`:

```json
{ "app": "node app.mjs" }
```
:::

`TableV2` and `Function` are **constructs**: building blocks with sensible defaults. `grant` writes the policy for you, and only for the action that you name.

### Step 8.2: See the template

Run the program:

```bash
npx --yes --package aws-cdk cdk synth --quiet
```

List the types in the template:

```bash
grep '"Type": "AWS' cdk.out/dva-lab-count-cdk.template.json
```

**Synthesis** runs your program and writes a CloudFormation template to `cdk.out`. No AWS call is needed for that. You'll recognise most of the types. `GlobalTable` is what `TableV2` creates: a table that can have copies in other Regions, here with only one.

### Step 8.3: Deploy it

Prepare the account and Region:

```bash
npx --yes --package aws-cdk cdk bootstrap "aws://$ACCOUNT_ID/$AWS_REGION"
```

Look at what would change:

```bash
npx --yes --package aws-cdk cdk diff
```

Deploy the stack:

```bash
npx --yes --package aws-cdk cdk deploy --require-approval never
```

**Bootstrapping** is needed once for each account and Region. It creates a stack called `CDKToolkit`, with a bucket for files, a repository for images, and roles for deployments. `cdk diff` is the CDK's preview: look for "replace" or "destroy" in it.

```bash
./visit.sh dva-lab-count-cdk
```

| | CloudFormation | SAM | CDK |
| --- | --- | --- | --- |
| You write | YAML or JSON | Shorter YAML | A program |
| Good for | Everything, with full control | Serverless applications | Loops, tests and shared building blocks |
| Preview | Change set | Change set | `cdk diff` |
| Prepare | `package` | `sam build` | `cdk synth` |
| First needed | A bucket | `--resolve-s3` | `cdk bootstrap` |
| In the end | **A stack** | **A stack** | **A stack** |

- [ ] You found the role in the synthesized template, and you never wrote it
- [ ] You can explain the error "this stack uses assets … not bootstrapped"

## When something goes wrong

| What you see | Likely cause | What to do |
| --- | --- | --- |
| `InsufficientCapabilitiesException` | The template creates IAM resources | Add `--capabilities CAPABILITY_IAM`, or `CAPABILITY_NAMED_IAM` for roles with your own names |
| `is in ROLLBACK_COMPLETE state and can not be updated` | The first creation failed | Read the events, delete the stack, deploy again |
| `No changes to deploy` | The template is the same as before | If you changed only the code, run `package` again |
| `already exists` | A resource with a fixed name exists | Don't set names, or choose another one |
| Circular dependency | Two resources mention each other | Break the circle with a separate resource |
| `No export named … found` | Wrong name, account or Region | Look at `list-exports` |
| `DELETE_FAILED` for a bucket | It still contains objects | Empty it, then delete the stack again |
| `… is not bootstrapped` | The CDK was never prepared here | `cdk bootstrap` for this account and Region |
| A deployment takes back a change made by hand | The template has another value | Always change the template, never the resource |

## Clean up

Run this from the `~/dva-iac-lab` folder. It deletes only what the lab created. If you skipped a level, ignore the "not found" messages for it.

### Step 1: The stacks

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

SAM's and the CDK's functions wrote their own log groups, which belong to no stack:

```bash
aws logs describe-log-groups --log-group-name-prefix /aws/lambda/dva-lab-count \
  --query "logGroups[].[logGroupName]" --output text > groups.txt
while read -r group; do
  aws logs delete-log-group --log-group-name "$group"
done < groups.txt
```

### Step 2: What the policy kept

```bash
aws dynamodb list-tables --query "TableNames[?starts_with(@, 'dva-lab-count')]"
```

Two tables are left, one for each stage, exactly as `DeletionPolicy` demands. They belong to no stack any more, and nobody would remind you of them. Delete them and the bucket:

```bash
aws dynamodb list-tables --output text \
  --query "TableNames[?starts_with(@, 'dva-lab-count')]" | tr '\t' '\n' > tables.txt
while read -r table; do
  aws dynamodb delete-table --table-name "$table" --query TableDescription.TableStatus
done < tables.txt
aws s3 rm "s3://$BUCKET" --recursive --quiet
aws s3api delete-bucket --bucket "$BUCKET"
```

### Step 3: Check that nothing is left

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

All five should come back empty, unless you still have resources from another lab. Two helpers stay: SAM's bucket, `aws-sam-cli-managed-default…`, and the CDK's stack, `CDKToolkit`. They cost next to nothing. Leave them if you use SAM or the CDK elsewhere.

- [ ] No lab stack, function, table, bucket or log group is left

## Flashcards

- Which section must every template have? :: `Resources`
- What does `Ref` return for a table? :: Its name. For the ARN, use `Fn::GetAtt`.
- What does a change set do? :: It shows what an update would do. Nothing changes until you execute it.
- What does `Replacement: True` mean? :: A new resource is created, and the old one is deleted unless a policy keeps it.
- Which setting keeps a table when the stack is deleted? :: `DeletionPolicy: Retain`
- Which setting keeps the old table when it's replaced? :: `UpdateReplacePolicy: Retain`
- What happens when an update fails? :: Everything goes back to the last good state: `UPDATE_ROLLBACK_COMPLETE`.
- What can you do with a stack in `ROLLBACK_COMPLETE`? :: Only read it and delete it.
- How do you put a drifted resource back? :: With a drift-aware change set: `--deployment-mode REVERT_DRIFT`. A normal update with the same template changes nothing.
- What is drift? :: The real resource differs from the template, because somebody changed it outside CloudFormation.
- How does one stack use another's output? :: The first exports it, and the second reads it with `Fn::ImportValue`. Same account and Region.
- What does `Transform: AWS::Serverless-2016-10-31` do? :: It makes CloudFormation expand SAM's short resources.
- What does `cdk synth` do? :: It runs your program and writes a CloudFormation template.
- What is `cdk bootstrap` for? :: It prepares a bucket and roles, once for each account and Region.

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

A developer has to update a stack that contains a DynamoDB table with customer data. Nobody may lose data because of an unexpected replacement.

What should the developer do FIRST?

- A. Deploy at night, when there are few customers
- B. Create a change set and check the `Replacement` values
- C. Run drift detection
- D. Delete the stack and create it again

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** A change set lists each change and says whether it replaces the resource, before anything happens. The time of day doesn't protect data. Drift detection compares the present state with the template and doesn't look at a planned update. Deleting the stack is the very risk that should be avoided.

</details>

## Question 2

**Domain:** Testing and Deployment
**Topic:** Failed creation

The first deployment of a new stack fails. After correcting the template, the developer deploys again and reads that the stack "is in ROLLBACK_COMPLETE state and can not be updated".

What should the developer do?

- A. Delete the stack and deploy it again
- B. Call `continue-update-rollback`
- C. Create a change set of the type `UPDATE`
- D. Wait until the rollback has finished

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** After a failed creation there is no earlier state, so the stack can only be read and deleted. Continuing a rollback is for `UPDATE_ROLLBACK_FAILED`. A change set is an update too, and is refused. The rollback has already finished.

</details>

## Question 3

**Domain:** Troubleshooting and Optimization
**Topic:** Drift

A function has more memory than its CloudFormation template says. The developer deploys the unchanged template again, but the memory stays the same.

What is the reason?

- A. Lambda doesn't allow less memory
- B. The stack needs `CAPABILITY_IAM`
- C. CloudFormation compares the new template with the previous one and sees no change
- D. Drift detection must be turned on in the template

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Without a difference between the templates, nothing is updated. Drift detection would show the difference to the real function, but it isn't a setting in the template. Memory can be lowered at any time, and the capability is only needed for IAM resources.

</details>

## Question 4

**Domain:** Development with AWS Services
**Topic:** Intrinsic functions

A template creates a DynamoDB table and a role. The role's policy needs the table's ARN.

Which value should the developer use for `Resource`?

- A. `!Ref Table`
- B. `!ImportValue Table`
- C. `!FindInMap [Table, Arn]`
- D. `!GetAtt Table.Arn`

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** `Fn::GetAtt` returns an attribute such as the ARN. `Ref` returns the table's name. `Fn::ImportValue` reads an export of another stack. `Fn::FindInMap` reads fixed values from the `Mappings` section.

</details>

## Question 5

**Domain:** Testing and Deployment
**Topic:** Choosing a tool

A team knows TypeScript well. It wants to create 12 similar stacks in a loop and test the infrastructure with its usual test tools.

What should the team use?

- A. The AWS CDK
- B. One CloudFormation template for each stack
- C. The AWS CLI in a shell script
- D. Drift detection

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** With the CDK, infrastructure is a program, so loops, shared constructs and unit tests are normal. Twelve templates would repeat the same text. A script with single commands has no rollback and doesn't know the present state. Drift detection only reports differences.

</details>
