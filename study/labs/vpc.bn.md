# VPC ল্যাব: শূন্য থেকে অ্যাডভান্সড

**Domains:** Security, Troubleshooting and Optimization, Development with AWS Services

এই ল্যাবে একটি function-কে private network-এ আটকে দেবেন, দেখবেন প্রতিটি call ঝুলে আছে, তারপর একটি একটি করে দরজা খুলবেন। Code কখনো বদলায় না। বদলায় শুধু route, endpoint ও security group, আর পরীক্ষায় ঠিক এগুলোই আসে। Code আছে **Python, Node.js ও Rust**-এ, আপনার পছন্দেরটি বেছে নিন।

```flow
**লেভেল 1 থেকে 3:** নিজের network পরীক্ষা করে এমন function, একটি private network, আর নীরবতা
**লেভেল 4 থেকে 5:** একটি gateway endpoint ও একটি interface endpoint
**লেভেল 6 থেকে 7:** দরজায় policy
**লেভেল 8:** Internet-এর জন্য একটি NAT gateway
**লেভেল 9:** সবকিছু একটি template-এ
```

## Objectives

- [ ] Private subnet, route table ও security group-সহ একটি VPC বানানো
- [ ] তাতে একটি function যুক্ত করা, এবং function কী হারায়, ব্যাখ্যা করা
- [ ] Gateway endpoint দিয়ে DynamoDB-তে, আর interface endpoint দিয়ে Secrets Manager-এ পৌঁছানো
- [ ] আটকে থাকা network আর না থাকা permission-এর পার্থক্য ধরা
- [ ] Policy দিয়ে endpoint সীমিত করা, আর একটি secret-কে একটি endpoint-এ সীমিত করা
- [ ] কখন শুধু NAT gateway-ই কাজ করে, আর তার খরচ কত, বলতে পারা

## লেভেল 0: প্রস্তুতি

### যা যা লাগবে

- শেখার জন্য আলাদা একটি AWS account। যে account-এ আসল system চলে, সেটি কখনো নয়।
- এমন একটি IAM identity, যা VPC, Lambda, IAM role, DynamoDB, Secrets Manager ও log পরিচালনা করতে পারে। Root user ব্যবহার করবেন না।
- AWS CLI version 2, `zip`, এবং bash বা zsh চলে এমন terminal। Windows-এ WSL ব্যবহার করুন।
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

> **খরচ:** VPC, subnet, route table, security group ও gateway endpoint-এর বাড়তি খরচ নেই। দুটি জিনিসের **প্রতি ঘণ্টায় খরচ হয়, কেউ ব্যবহার না করলেও**: লেভেল 5 থেকে একটি interface endpoint (প্রতিটি Availability Zone-এর জন্য এক US cent-এর একটু বেশি), আর লেভেল 8-এ একটি NAT gateway (প্রায় ছয় US cent, সঙ্গে তার public address ও data)। লেভেল 5 থেকে 8 একবারে শেষ করুন, আর একই দিনে পরিষ্কার করুন। তাহলে পুরো ল্যাবের খরচ এক US dollar-এর অনেক কম।

### ধাপ 0.1: একটি folder ও একটি settings file তৈরি করুন

```bash
mkdir -p ~/dva-vpc-lab
cd ~/dva-vpc-lab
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

কোন account ও identity ব্যবহার করছেন, দেখে নিন:

```bash
aws sts get-caller-identity
```

ARN-এর শেষে `:root` থাকলে থামুন এবং অন্য identity ব্যবহার করুন।

> **প্রতিবার নতুন terminal খুললে** `cd ~/dva-vpc-lab`, তারপর `source lab.env` চালান।

### ধাপ 0.2: পৌঁছানোর মতো দুটি জিনিস তৈরি করুন

একটি table তৈরি করুন:

```bash
aws dynamodb create-table --table-name dva-lab-orders \
  --attribute-definitions AttributeName=id,AttributeType=S \
  --key-schema AttributeName=id,KeyType=HASH \
  --billing-mode PAY_PER_REQUEST --query TableDescription.TableName
```

Table প্রস্তুত হওয়া পর্যন্ত অপেক্ষা করুন:

```bash
aws dynamodb wait table-exists --table-name dva-lab-orders
```

একটি secret তৈরি করুন, আর এর ARN `lab.env`-এ রাখুন:

```bash
SECRET_ARN=$(aws secretsmanager create-secret --name dva-lab/vpc-demo \
  --secret-string '{"password": "example-only"}' --query ARN --output text)
echo "export SECRET_ARN=$SECRET_ARN" >> lab.env
source lab.env
```

- [ ] আপনার একটি table ও একটি secret আছে

## লেভেল 1: নিজের network পরীক্ষা করে এমন function

**লক্ষ্য:** VPC-তে না থাকলে একটি function কোথায় কোথায় পৌঁছাতে পারে, তা দেখা।

### ধাপ 1.1: লিখুন

Function তিনটি কাজ চেষ্টা করে: **DynamoDB** থেকে পড়া, **Secrets Manager** থেকে একটি secret পড়া, আর **internet**-এর একটি server-এ connection খোলা। প্রতিটি চেষ্টা প্রায় দুই সেকেন্ড পায়, দ্বিতীয় সুযোগ পায় না, যাতে আপনাকে কয়েক মিনিট বসে থাকতে না হয়।

::: python
এটি `probe.py` নামে সেভ করুন:

```python
import os
import socket

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

quick = Config(connect_timeout=2, read_timeout=2, retries={"total_max_attempts": 1})
dynamodb = boto3.client("dynamodb", config=quick)
secrets = boto3.client("secretsmanager", config=quick)


def read_table():
    dynamodb.get_item(TableName=os.environ["TABLE"], Key={"id": {"S": "1"}})


def read_secret():
    secrets.get_secret_value(SecretId=os.environ["SECRET_ID"])


def reach_internet():
    host, port = os.environ["PUBLIC_HOST"].split(":")
    socket.create_connection((host, int(port)), timeout=2).close()


def attempt(action):
    try:
        action()
        return "ok"
    except ClientError as error:
        return error.response["Error"]["Code"]
    except (BotoCoreError, OSError):
        return "no answer"


def handler(event, context):
    return {
        "dynamodb": attempt(read_table),
        "secret": attempt(read_secret),
        "internet": attempt(reach_internet),
    }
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
এটি `probe.mjs` নামে সেভ করুন:

```javascript
import { connect } from "node:net";
import { DynamoDBClient, GetItemCommand } from "@aws-sdk/client-dynamodb";
import { GetSecretValueCommand, SecretsManagerClient } from "@aws-sdk/client-secrets-manager";

const { PUBLIC_HOST, SECRET_ID, TABLE } = process.env;
const quick = { maxAttempts: 1, requestHandler: { connectionTimeout: 2000, socketTimeout: 2000 } };
const dynamodb = new DynamoDBClient(quick);
const secrets = new SecretsManagerClient(quick);

const readTable = () => dynamodb.send(new GetItemCommand({ TableName: TABLE, Key: { id: { S: "1" } } }));
const readSecret = () => secrets.send(new GetSecretValueCommand({ SecretId: SECRET_ID }));
const reachInternet = () =>
  new Promise((resolve, reject) => {
    const [host, port] = PUBLIC_HOST.split(":");
    const socket = connect({ host, port: Number(port), timeout: 2000 });
    socket.once("connect", () => resolve(socket.destroy()));
    socket.once("error", reject);
    socket.once("timeout", () => reject(socket.destroy()));
  });

const attempt = async (action) => {
  try {
    await action();
    return "ok";
  } catch (error) {
    return error?.$metadata?.httpStatusCode ? error.name : "no answer";
  }
};

export const handler = async () => {
  const actions = [readTable, readSecret, reachInternet];
  const [table, secret, internet] = await Promise.all(actions.map(attempt));
  return { dynamodb: table, secret, internet };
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
name = "dva-vpc-lab"
version = "0.1.0"
edition = "2024"

[dependencies]
aws-config = "1"
aws-sdk-dynamodb = "1"
aws-sdk-secretsmanager = "1"
lambda_runtime = "1"
serde_json = "1"
tokio = { version = "1", features = ["macros", "net", "time"] }
```

এটি `src/bin/probe.rs` নামে সেভ করুন:

```rust
use std::env;
use std::time::Duration;

use aws_config::{BehaviorVersion, retry::RetryConfig, timeout::TimeoutConfig};
use aws_sdk_dynamodb::{error::ProvideErrorMetadata, types::AttributeValue};
use lambda_runtime::{Error, LambdaEvent, run, service_fn};
use serde_json::{Value, json};
use tokio::{net::TcpStream, time::timeout};

const LIMIT: Duration = Duration::from_secs(2);

/// An error with a code comes from the service. One without a code means that nobody answered.
fn outcome<T, E: ProvideErrorMetadata>(result: Result<T, E>) -> String {
    match result {
        Ok(_) => "ok".into(),
        Err(error) => error.code().unwrap_or("no answer").into(),
    }
}

struct App {
    dynamodb: aws_sdk_dynamodb::Client,
    secrets: aws_sdk_secretsmanager::Client,
}

impl App {
    async fn handler(&self, _: LambdaEvent<Value>) -> Result<Value, Error> {
        let id = AttributeValue::S("1".into());
        let table = self.dynamodb.get_item().table_name(env::var("TABLE")?).key("id", id);
        let secret = self.secrets.get_secret_value().secret_id(env::var("SECRET_ID")?);
        let internet = timeout(LIMIT, TcpStream::connect(env::var("PUBLIC_HOST")?));
        let (table, secret, internet) = tokio::join!(table.send(), secret.send(), internet);
        Ok(json!({
            "dynamodb": outcome(table),
            "secret": outcome(secret),
            "internet": if matches!(internet, Ok(Ok(_))) { "ok" } else { "no answer" },
        }))
    }
}

#[tokio::main]
async fn main() -> Result<(), Error> {
    let config = aws_config::defaults(BehaviorVersion::latest())
        .retry_config(RetryConfig::disabled())
        .timeout_config(TimeoutConfig::builder().operation_timeout(LIMIT).build())
        .load()
        .await;
    let app = App {
        dynamodb: aws_sdk_dynamodb::Client::new(&config),
        secrets: aws_sdk_secretsmanager::Client::new(&config),
    };
    run(service_fn(|event| app.handler(event))).await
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

Function কখনো secret-টি ফেরত দেয় না। শুধু বলে, পড়তে পেরেছে কি না।

### ধাপ 1.2: তৈরি করুন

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
chmod +x build.sh create-function.sh call.sh
./build.sh
```

পরীক্ষা করার তিনটি জিনিস দিয়ে function তৈরি করুন:

```bash
./create-function.sh probe "TABLE=dva-lab-orders,SECRET_ID=dva-lab/vpc-demo,PUBLIC_HOST=checkip.amazonaws.com:443"
```

Function-টি call করুন:

```bash
./call.sh probe '{}'
```

```text
{"dynamodb": "AccessDeniedException", "secret": "AccessDeniedException", "internet": "ok"}
```

**Network**-এর জন্য `AccessDeniedException` ভালো খবর: request পৌঁছেছে, আর service না বলেছে। এবার permission যোগ করুন:

```bash
cat > probe-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "dynamodb:GetItem",
      "Resource": "arn:aws:dynamodb:${AWS_REGION}:${ACCOUNT_ID}:table/dva-lab-orders"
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

এগুলো role-এ যোগ করুন, আর IAM-এ কার্যকর হতে কয়েক সেকেন্ড সময় দিন:

```bash
aws iam put-role-policy --role-name dva-lab-probe-role \
  --policy-name read --policy-document file://probe-policy.json
sleep 15
```

Function-টি আবার call করুন:

```bash
./call.sh probe '{}'
```

তিনটিই বলে `ok`। Default-এ function এমন একটি network-এ চলে, যা AWS পরিচালনা করে। সেখান থেকে internet ও AWS-এর সব public endpoint-এ পৌঁছানো যায়। যেখানে পৌঁছানো **যায় না**, তা হলো আপনার VPC-র ভেতরের private resource, যেমন একটি database।

- [ ] প্রথমে দুটি প্রত্যাখ্যান, তারপর তিনবার `ok`

## লেভেল 2: একটি private network বানান

**লক্ষ্য:** দুটি private subnet, যেগুলো কোথাও যায় না।

### ধাপ 2.1: VPC ও তার subnet

VPC তৈরি করুন:

```bash
VPC_ID=$(aws ec2 create-vpc --cidr-block 10.42.0.0/16 --query Vpc.VpcId --output text \
  --tag-specifications 'ResourceType=vpc,Tags=[{Key=Name,Value=dva-lab-vpc}]')
```

এর DNS setting দুটি চালু করুন:

```bash
aws ec2 modify-vpc-attribute --vpc-id "$VPC_ID" --enable-dns-support '{"Value": true}'
aws ec2 modify-vpc-attribute --vpc-id "$VPC_ID" --enable-dns-hostnames '{"Value": true}'
```

প্রথম zone-এ একটি subnet তৈরি করুন:

```bash
SUBNET_A=$(aws ec2 create-subnet --vpc-id "$VPC_ID" --cidr-block 10.42.1.0/24 \
  --availability-zone "${AWS_REGION}a" --query Subnet.SubnetId --output text)
```

দ্বিতীয় zone-এ আরেকটি তৈরি করুন:

```bash
SUBNET_B=$(aws ec2 create-subnet --vpc-id "$VPC_ID" --cidr-block 10.42.2.0/24 \
  --availability-zone "${AWS_REGION}b" --query Subnet.SubnetId --output text)
```

ID তিনটি `lab.env`-এ রাখুন:

```bash
cat >> lab.env <<EOF
export VPC_ID=$VPC_ID
export SUBNET_A=$SUBNET_A
export SUBNET_B=$SUBNET_B
EOF
```

- `10.42.0.0/16` হলো private address-এর একটি পরিসর। প্রতিটি subnet এর একটি অংশ পায়, **একটি** Availability Zone-এ। দুটি zone, যাতে একটি নষ্ট হলেও চলে।
- DNS setting দুটি পরে লাগবে, একটি endpoint-এর private নামের জন্য।

### ধাপ 2.2: Route table

Route table তৈরি করুন, আর এর ID `lab.env`-এ রাখুন:

```bash
PRIVATE_ROUTES=$(aws ec2 create-route-table --vpc-id "$VPC_ID" \
  --query RouteTable.RouteTableId --output text)
echo "export PRIVATE_ROUTES=$PRIVATE_ROUTES" >> lab.env
source lab.env
```

দুটি subnet-এই এটি ব্যবহার করুন:

```bash
for subnet in "$SUBNET_A" "$SUBNET_B"; do
  aws ec2 associate-route-table --route-table-id "$PRIVATE_ROUTES" \
    --subnet-id "$subnet" --query AssociationState.State
done
```

এর route-গুলো দেখুন:

```bash
aws ec2 describe-route-tables --route-table-ids "$PRIVATE_ROUTES" --output text \
  --query "RouteTables[].Routes[].[DestinationCidrBlock, GatewayId]"
```

একটিই line: `10.42.0.0/16  local`। Packet VPC-র **ভেতরে** চলতে পারে, আর কোথাও নয়। এটিই subnet-গুলোকে private করে। নামে কিছু আসে যায় না।

### ধাপ 2.3: দুটি security group

Function-এর জন্য একটি তৈরি করুন:

```bash
FUNCTION_SG=$(aws ec2 create-security-group --group-name dva-lab-function \
  --description "DVA lab function" --vpc-id "$VPC_ID" --query GroupId --output text)
```

Endpoint-এর জন্য একটি তৈরি করুন:

```bash
ENDPOINT_SG=$(aws ec2 create-security-group --group-name dva-lab-endpoint \
  --description "DVA lab endpoint" --vpc-id "$VPC_ID" --query GroupId --output text)
```

দুটি ID-ই `lab.env`-এ রাখুন:

```bash
cat >> lab.env <<EOF
export FUNCTION_SG=$FUNCTION_SG
export ENDPOINT_SG=$ENDPOINT_SG
EOF
source lab.env
```

নতুন security group সবকিছু **বাইরে** যেতে দেয়, আর কিছুই **ভেতরে** আসতে দেয় না। Function-এর জন্য এটুকুই যথেষ্ট, কারণ network থেকে কেউ তার সঙ্গে connect করে না। দ্বিতীয় group-টি লেভেল 5-এর জন্য।

- [ ] Route table-এ শুধু local route আছে

## লেভেল 3: Function যুক্ত করুন, আর কিছুই না শুনুন

**লক্ষ্য:** VPC-তে যোগ দিলে function কী হারায়, তা দেখা।

### ধাপ 3.1: Permission ছাড়া চেষ্টা করুন

```bash
aws lambda update-function-configuration --function-name dva-lab-probe \
  --vpc-config "SubnetIds=$SUBNET_A,$SUBNET_B,SecurityGroupIds=$FUNCTION_SG" \
  --query VpcConfig.VpcId
```

Lambda মানা করে: role-টি `CreateNetworkInterface` call করতে পারে না। VPC-তে যোগ দিতে Lambda আপনার subnet-এ **network interface** বসায়, আর তার জন্য function-এর role ব্যবহার করে। এই permission-গুলোর জন্য AWS-এর একটি managed policy আছে:

```bash
aws iam attach-role-policy --role-name dva-lab-probe-role \
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaVPCAccessExecutionRole
sleep 15
```

Function-টিকে আপনার দুটি subnet-এ রাখুন:

```bash
aws lambda update-function-configuration --function-name dva-lab-probe \
  --vpc-config "SubnetIds=$SUBNET_A,$SUBNET_B,SecurityGroupIds=$FUNCTION_SG" \
  --query VpcConfig.VpcId
```

Update শেষ হওয়া পর্যন্ত অপেক্ষা করুন:

```bash
aws lambda wait function-updated-v2 --function-name dva-lab-probe
```

Interface তৈরি হওয়ার সময় শেষ command-এ এক-দুই মিনিট লাগতে পারে।

### ধাপ 3.2: Call করুন

```bash
./call.sh probe '{}'
```

```text
{"dynamodb": "no answer", "secret": "no answer", "internet": "no answer"}
```

একই code, একই role, অথচ কিছুই কাজ করে না। Function-এর সব traffic এখন **আপনার** route table মেনে চলে, আর তাতে বের হওয়ার পথ নেই। ব্যর্থতার ধরনটি খেয়াল করুন: কোনো service-এর error message নেই, শুধু নীরবতা।

> **পরীক্ষার জন্য:** প্রচলিত ভুল উত্তর হলো "function-টিকে public subnet-এ সরান"। তাতে কাজ হয় না, কারণ Lambda কখনো function-কে **public IP address** দেয় না, আর internet gateway-র সেটি লাগে।

- [ ] প্রথমে permission error, তারপর নীরবতা দেখেছেন
- [ ] এখন role কেন সমস্যা নয়, বলতে পারেন

## লেভেল 4: DynamoDB-র জন্য gateway endpoint

**লক্ষ্য:** প্রথম দরজা, কোনো বাড়তি খরচ ছাড়াই।

Endpoint তৈরি করুন, আর এর ID `lab.env`-এ রাখুন:

```bash
DYNAMODB_ENDPOINT=$(aws ec2 create-vpc-endpoint --vpc-id "$VPC_ID" \
  --vpc-endpoint-type Gateway --service-name "com.amazonaws.${AWS_REGION}.dynamodb" \
  --route-table-ids "$PRIVATE_ROUTES" --query VpcEndpoint.VpcEndpointId --output text)
echo "export DYNAMODB_ENDPOINT=$DYNAMODB_ENDPOINT" >> lab.env
source lab.env
```

Route-গুলো আবার দেখুন:

```bash
aws ec2 describe-route-tables --route-table-ids "$PRIVATE_ROUTES" --output text \
  --query "RouteTables[].Routes[].[DestinationCidrBlock, DestinationPrefixListId, GatewayId]"
```

Function-টি call করুন:

```bash
./call.sh probe '{}'
```

`dynamodb` বলে `ok`। কাজটি করেছে route table-এর একটি নতুন line: **prefix list** `pl-…` এই Region-এ DynamoDB-র public address-গুলোকে বোঝায়, আর route সেগুলোকে endpoint-এ নিয়ে যায়।

| | Gateway endpoint | Interface endpoint |
| --- | --- | --- |
| যার জন্য | শুধু S3 ও DynamoDB | বেশিরভাগ AWS service |
| যেভাবে কাজ করে | একটি route দিয়ে | Private address-সহ একটি network interface দিয়ে |
| Security group | নেই | আছে |
| বাড়তি খরচ | নেই | প্রতি ঘণ্টা ও gigabyte-এর জন্য |
| অফিসের network থেকে ব্যবহার করা যায় | না | হ্যাঁ |

- [ ] DynamoDB সাড়া দেয়, আর আপনি function-এ হাতও দেননি

## লেভেল 5: Secrets Manager-এর জন্য interface endpoint

**লক্ষ্য:** দ্বিতীয় দরজা, আর যে ভুলটি প্রায় সবাই করে।

**এখান থেকে ল্যাবের প্রতি ঘণ্টায় খরচ হয়।** এখানে একটি subnet-ই যথেষ্ট। আসল system-এ প্রতিটি Availability Zone-এ একটি রাখা হয়।

### ধাপ 5.1: তৈরি করুন

Endpoint তৈরি করুন, আর এর ID `lab.env`-এ রাখুন:

```bash
SECRETS_ENDPOINT=$(aws ec2 create-vpc-endpoint --vpc-id "$VPC_ID" \
  --vpc-endpoint-type Interface \
  --service-name "com.amazonaws.${AWS_REGION}.secretsmanager" \
  --subnet-ids "$SUBNET_A" --security-group-ids "$ENDPOINT_SG" \
  --private-dns-enabled --query VpcEndpoint.VpcEndpointId --output text)
echo "export SECRETS_ENDPOINT=$SECRETS_ENDPOINT" >> lab.env
source lab.env
```

দুই মিনিট অপেক্ষা করুন, তারপর এর state দেখুন:

```bash
sleep 120
aws ec2 describe-vpc-endpoints --vpc-endpoint-ids "$SECRETS_ENDPOINT" \
  --query "VpcEndpoints[].State" --output text
```

Function-টি call করুন:

```bash
./call.sh probe '{}'
```

State এখনো `pending` হলে অপেক্ষা করে আবার দেখুন। `available` হওয়ার পরও secret `no answer` দেয়।

### ধাপ 5.2: কারণ খুঁজে বের করুন

পথ ধরে এগোন, একবারে একটি প্রশ্ন:

```flow
নামটি কি endpoint-এ নিয়ে যায়? **Private DNS** চালু আছে
Route আছে কি? Endpoint VPC-র **ভেতরেই**, তাই `local` যথেষ্ট
Function কি পাঠাতে পারে? তার group সবকিছু **বাইরে** যেতে দেয়
Endpoint কি নিতে পারে? তার group কিছুই **ভেতরে** আসতে দেয় না: এখানেই সমস্যা
```

Function-এর security group-কে ঢুকতে দিন:

```bash
aws ec2 authorize-security-group-ingress --group-id "$ENDPOINT_SG" \
  --protocol tcp --port 443 --source-group "$FUNCTION_SG" --query Return
sleep 5
```

Function-টি আবার call করুন:

```bash
./call.sh probe '{}'
```

`secret` বলে `ok`। Rule-টিতে address-এর পরিসর নয়, function-এর **security group**-এর নাম আছে। তাই address বদলালেও এটি ঠিক থাকে, আর VPC-র অন্য কেউ ঢুকতে পারে না।

উত্তর ফেরার জন্য কোনো rule যোগ করেননি। Security group **stateful**: যাকে ঢুকতে দেওয়া হয়েছে, তাকে উত্তরও দেওয়া যায়। Network ACL **stateless**, সেখানে দুই দিকের জন্যই একটি করে rule লাগত।

> **পরীক্ষার জন্য:** "private DNS-সহ একটি interface endpoint আছে, IAM ঠিক আছে, অথচ request timeout হয়" মানে endpoint-এর security group caller থেকে port **443** allow করে না।

- [ ] দুটি দরজা খোলা, আর internet এখনো বন্ধ
- [ ] Private DNS থাকায় কী বদলাতে হয়নি, ব্যাখ্যা করতে পারেন

## লেভেল 6: দরজায় একটি policy

**লক্ষ্য:** endpoint দিয়ে কী যেতে পারবে, তা সীমিত করা।

Endpoint একটি পথ, permission নয়। কিন্তু পথে পাহারাদার থাকতে পারে। শুধু অন্য একটি table-কে যেতে দিন:

```bash
cat > endpoint-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": "*",
      "Action": "dynamodb:GetItem",
      "Resource": "arn:aws:dynamodb:${AWS_REGION}:${ACCOUNT_ID}:table/another-table"
    }
  ]
}
EOF
```

Policy-টি endpoint-এ যোগ করুন:

```bash
aws ec2 modify-vpc-endpoint --vpc-endpoint-id "$DYNAMODB_ENDPOINT" \
  --policy-document file://endpoint-policy.json --query Return
sleep 5
```

Function-টি call করুন:

```bash
./call.sh probe '{}'
```

এখন `AccessDeniedException` বলে, আর সঙ্গে সঙ্গেই বলে। Network ঠিক আছে, একটি policy মানা করছে। Request-কে role-এর policy ও endpoint-এর policy, **দুটিকেই** allow করতে হবে। Table-এর নাম ঠিক করে আবার চেষ্টা করুন:

```bash
perl -pi -e 's|table/another-table|table/dva-lab-orders|' endpoint-policy.json
```

ঠিক করা policy-টি endpoint-এ দিন:

```bash
aws ec2 modify-vpc-endpoint --vpc-endpoint-id "$DYNAMODB_ENDPOINT" \
  --policy-document file://endpoint-policy.json --query Return
sleep 5
```

Function-টি call করুন:

```bash
./call.sh probe '{}'
```

নতুন policy সব জায়গায় কার্যকর হতে কয়েক মিনিট লাগতে পারে। উত্তর না বদলালে অপেক্ষা করে আবার call করুন।

Company-র বাইরে data চলে যাওয়া ঠেকাতে এটি কাজে লাগে: এই VPC-র কোনো function অন্য কারও account-এর table-এ কিছু কপি করতে পারে না।

| যা দেখছেন | যেখানে দেখবেন |
| --- | --- |
| নীরবতা, তারপর timeout | Route table, endpoint, security group, network ACL |
| সঙ্গে সঙ্গে `AccessDeniedException` | Role, endpoint policy, resource policy, KMS key policy |

- [ ] একই call-এ দুই ধরনের ব্যর্থতাই দেখেছেন

## লেভেল 7: শুধু একটি দরজার জন্য secret

**লক্ষ্য:** চুরি হওয়া credentials-কে আপনার network-এর বাইরে অকেজো করা।

Request কোন endpoint দিয়ে এসেছে, তার ID থাকে `aws:SourceVpce` condition-এ। এটি secret-এর নিজের policy-তে বসান:

```bash
cat > secret-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Deny",
      "Principal": "*",
      "Action": "secretsmanager:GetSecretValue",
      "Resource": "*",
      "Condition": { "StringNotEquals": { "aws:SourceVpce": "${SECRETS_ENDPOINT}" } }
    }
  ]
}
EOF
```

Policy-টি secret-এ যোগ করুন:

```bash
aws secretsmanager put-resource-policy --secret-id dva-lab/vpc-demo \
  --resource-policy file://secret-policy.json --query Name
sleep 5
```

আপনার নিজের terminal থেকে secret-টি চান:

```bash
aws secretsmanager get-secret-value --secret-id dva-lab/vpc-demo --query Name
```

Function-টি call করুন:

```bash
./call.sh probe '{}'
```

আপনার নিজের terminal `AccessDeniedException` পায়, আপনি administrator হলেও, কারণ সেটি internet দিয়ে আসে। Function এখনো বলে `ok`।

এমন `Deny` সাবধানে ব্যবহার করুন। এটি শুধু `GetSecretValue` deny করে, তাই আপনি এখনো policy বদলাতে ও secret মুছতে পারেন। `"Action": "secretsmanager:*"` দিলে নিজেই বাইরে আটকে যেতেন। **Bucket policy**-তে একই condition দিলে একটি S3 bucket শুধু আপনার VPC থেকেই পড়া যায়।

- [ ] Terminal প্রত্যাখ্যাত হয়, function হয় না

## লেভেল 8: Internet-এর জন্য NAT gateway

**লক্ষ্য:** এমন কিছুতে পৌঁছানো, যেখানে কোনো endpoint যায় না, আর তাতে কী কী লাগে দেখা।

Internet-এর কোনো payment provider-এর জন্য আপনার account-এ VPC endpoint নেই। তার জন্য লাগে একটি **NAT gateway**: এটি public subnet-এ থাকে, একটি public address পায়, আর private resource-এর হয়ে connection খোলে। বাইরের কেউ এটি দিয়ে ভেতরে আসতে পারে না। (IPv6-এর জন্য এ কাজ করে **egress-only internet gateway**।)

```flow
Function, একটি **private** subnet-এ
Route `0.0.0.0/0` যায় **NAT gateway**-তে, যা **public** subnet-এ
Route `0.0.0.0/0` যায় **internet gateway**-তে
Internet
```

**এটি ল্যাবের সবচেয়ে খরচের অংশ।** চাইলে শুধু পড়ে লেভেল 9-এ চলে যান।

একটি internet gateway তৈরি করে এর ID সেভ করুন। এটি কিছু দেখাবে না:

```bash
INTERNET=$(aws ec2 create-internet-gateway \
  --query InternetGateway.InternetGatewayId --output text)
```

এটি VPC-তে যুক্ত করুন:

```bash
aws ec2 attach-internet-gateway --internet-gateway-id "$INTERNET" --vpc-id "$VPC_ID"
```

একটি public subnet তৈরি করুন:

```bash
PUBLIC_SUBNET=$(aws ec2 create-subnet --vpc-id "$VPC_ID" --cidr-block 10.42.100.0/24 \
  --availability-zone "${AWS_REGION}a" --query Subnet.SubnetId --output text)
```

এর জন্য একটি route table তৈরি করে ID সেভ করুন। এটি কিছু দেখাবে না:

```bash
PUBLIC_ROUTES=$(aws ec2 create-route-table --vpc-id "$VPC_ID" \
  --query RouteTable.RouteTableId --output text)
```

Internet gateway-তে যাওয়ার একটি route যোগ করুন:

```bash
aws ec2 create-route --route-table-id "$PUBLIC_ROUTES" \
  --destination-cidr-block 0.0.0.0/0 --gateway-id "$INTERNET" --query Return
```

Route table-টি public subnet-এর সঙ্গে যুক্ত করুন:

```bash
aws ec2 associate-route-table --route-table-id "$PUBLIC_ROUTES" \
  --subnet-id "$PUBLIC_SUBNET" --query AssociationState.State
```

**এখান থেকে খরচ শুরু।** NAT gateway তৈরি করুন, private subnet-এর traffic সেখানে পাঠান, আর function call করুন, সব একবারে:

```bash
ADDRESS=$(aws ec2 allocate-address --domain vpc --query AllocationId --output text)
NAT=$(aws ec2 create-nat-gateway --subnet-id "$PUBLIC_SUBNET" --allocation-id "$ADDRESS" \
  --query NatGateway.NatGatewayId --output text)
cat >> lab.env <<EOF
export INTERNET=$INTERNET
export PUBLIC_SUBNET=$PUBLIC_SUBNET
export PUBLIC_ROUTES=$PUBLIC_ROUTES
export ADDRESS=$ADDRESS
export NAT=$NAT
EOF
source lab.env
aws ec2 wait nat-gateway-available --nat-gateway-ids "$NAT"
aws ec2 create-route --route-table-id "$PRIVATE_ROUTES" \
  --destination-cidr-block 0.0.0.0/0 --nat-gateway-id "$NAT" --query Return
./call.sh probe '{}'
```

তিনটিই বলে `ok`। দুটি route table-এর পার্থক্য দেখুন: `0.0.0.0/0` public-টিতে যায় **internet gateway**-তে, আর private-টিতে যায় **NAT gateway**-তে।

NAT gateway থাকলে endpoint ছাড়াও function DynamoDB ও Secrets Manager-এ পৌঁছাতে পারত। তবু endpoint রাখা ভালো:

- Traffic public পথে যায় না, আর একটি policy তা বাধ্যতামূলক করতে পারে।
- Gateway endpoint দিয়ে DynamoDB ও S3-এ যাওয়া data-র জন্য NAT gateway-র খরচ লাগে না। Data বেশি হলে এই পুরো ল্যাবের সবচেয়ে বড় সাশ্রয় এটিই।

NAT gateway-টি **এখনই** মুছুন, পরে নয়:

```bash
aws ec2 delete-route --route-table-id "$PRIVATE_ROUTES" --destination-cidr-block 0.0.0.0/0
aws ec2 delete-nat-gateway --nat-gateway-id "$NAT" --query NatGatewayId
aws ec2 wait nat-gateway-deleted --nat-gateway-ids "$NAT"
aws ec2 release-address --allocation-id "$ADDRESS"
```

- [ ] NAT gateway দিয়ে internet সাড়া দিয়েছে
- [ ] NAT gateway মুছে ফেলা হয়েছে, আর তার address ছেড়ে দেওয়া হয়েছে

> **পরীক্ষার জন্য:** AWS service হলে endpoint। Internet-এর অন্য যেকোনো address হলে NAT gateway। কোনোটিই নয়, private resource-ও লাগে না: function-কে VPC-র বাইরে রাখুন।

## লেভেল 9: AWS SAM দিয়ে আবার বানান

**লক্ষ্য:** private network ও তার দরজাগুলো একটি file-এ বর্ণনা করা।

এটি `template.yaml` নামে সেভ করুন:

```yaml
AWSTemplateFormatVersion: "2010-09-09"
Transform: AWS::Serverless-2016-10-31
Description: DVA lab - a function in a private network

Parameters:
  Runtime:
    Type: String

Resources:
  Network:
    Type: AWS::EC2::VPC
    Properties:
      CidrBlock: 10.43.0.0/16
      EnableDnsSupport: true
      EnableDnsHostnames: true

  SubnetA:
    Type: AWS::EC2::Subnet
    Properties:
      VpcId: !Ref Network
      CidrBlock: 10.43.1.0/24
      AvailabilityZone: !Select [0, !GetAZs ""]

  SubnetB:
    Type: AWS::EC2::Subnet
    Properties:
      VpcId: !Ref Network
      CidrBlock: 10.43.2.0/24
      AvailabilityZone: !Select [1, !GetAZs ""]

  PrivateRoutes:
    Type: AWS::EC2::RouteTable
    Properties:
      VpcId: !Ref Network

  RoutesA:
    Type: AWS::EC2::SubnetRouteTableAssociation
    Properties:
      SubnetId: !Ref SubnetA
      RouteTableId: !Ref PrivateRoutes

  RoutesB:
    Type: AWS::EC2::SubnetRouteTableAssociation
    Properties:
      SubnetId: !Ref SubnetB
      RouteTableId: !Ref PrivateRoutes

  FunctionGroup:
    Type: AWS::EC2::SecurityGroup
    Properties:
      GroupDescription: The function
      VpcId: !Ref Network

  EndpointGroup:
    Type: AWS::EC2::SecurityGroup
    Properties:
      GroupDescription: HTTPS from the function only
      VpcId: !Ref Network
      SecurityGroupIngress:
        - IpProtocol: tcp
          FromPort: 443
          ToPort: 443
          SourceSecurityGroupId: !Ref FunctionGroup

  DynamoDbEndpoint:
    Type: AWS::EC2::VPCEndpoint
    Properties:
      VpcEndpointType: Gateway
      VpcId: !Ref Network
      ServiceName: !Sub "com.amazonaws.${AWS::Region}.dynamodb"
      RouteTableIds: [!Ref PrivateRoutes]
      PolicyDocument:
        Version: "2012-10-17"
        Statement:
          - Effect: Allow
            Principal: "*"
            Action: dynamodb:GetItem
            Resource: !GetAtt Orders.Arn

  SecretsEndpoint:
    Type: AWS::EC2::VPCEndpoint
    Properties:
      VpcEndpointType: Interface
      VpcId: !Ref Network
      ServiceName: !Sub "com.amazonaws.${AWS::Region}.secretsmanager"
      SubnetIds: [!Ref SubnetA]
      SecurityGroupIds: [!Ref EndpointGroup]
      PrivateDnsEnabled: true

  Orders:
    Type: AWS::Serverless::SimpleTable

  Demo:
    Type: AWS::SecretsManager::Secret
    Properties:
      GenerateSecretString: {}

  Probe:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri: dist/probe.zip
      Handler: probe.handler
      Runtime: !Ref Runtime
      Architectures: [arm64]
      MemorySize: 256
      Timeout: 30
      VpcConfig:
        SubnetIds: [!Ref SubnetA, !Ref SubnetB]
        SecurityGroupIds: [!Ref FunctionGroup]
      Environment:
        Variables:
          TABLE: !Ref Orders
          SECRET_ID: !Ref Demo
          PUBLIC_HOST: checkip.amazonaws.com:443
      Policies:
        - Version: "2012-10-17"
          Statement:
            - Effect: Allow
              Action: dynamodb:GetItem
              Resource: !GetAtt Orders.Arn
            - Effect: Allow
              Action: secretsmanager:GetSecretValue
              Resource: !Ref Demo

Outputs:
  Function:
    Value: !Ref Probe
```

Settings load করুন, আর template-এ ভুল আছে কি না দেখুন:

```bash
source lab.env
sam validate --lint --region "$AWS_REGION"
```

Stack deploy করুন:

```bash
sam deploy --stack-name dva-lab-vpc --region "$AWS_REGION" --resolve-s3 \
  --capabilities CAPABILITY_IAM --no-confirm-changeset \
  --parameter-overrides "Runtime=$RUNTIME"
```

- `AWSLambdaVPCAccessExecutionRole` আপনাকে লিখতে হয় না। Function-এ `VpcConfig` থাকলে SAM নিজেই যোগ করে।
- Template-এ NAT gateway নেই, তাই internet-এর জন্য function `no answer` জানায়। এটি ইচ্ছাকৃত।
- এই stack-এও একটি interface endpoint আছে, আর তার **প্রতি ঘণ্টায় খরচ হয়**। দেখা হয়ে গেলে stack মুছে ফেলুন।

- [ ] Template যাচাইয়ে উতরে যায়, এবং stack তৈরি হয়

## কিছু ঠিকমতো না চললে

| যা দেখছেন | সম্ভাব্য কারণ | যা করবেন |
| --- | --- | --- |
| Function VPC-তে যোগ দেওয়ার পর `Task timed out` | যাকে call করে, সেখানে যাওয়ার route নেই | AWS service-এর জন্য endpoint, internet-এর জন্য NAT gateway |
| Role `CreateNetworkInterface` call করতে পারে না | VPC-র permission নেই | `AWSLambdaVPCAccessExecutionRole` যুক্ত করুন |
| Gateway endpoint আছে, তবু DynamoDB timeout হয় | সেটি অন্য route table-এ | **Function-এর** subnet-গুলোর table যোগ করুন |
| Interface endpoint আছে, তবু call timeout হয় | তার security group port 443 allow করে না | Function-এর security group থেকে allow করুন |
| Interface endpoint: নামটি এখনো public address-এ যায় | Private DNS বন্ধ, বা VPC-র DNS setting বন্ধ | তিনটিই চালু করুন |
| Endpoint দিয়ে গিয়ে `AccessDeniedException` | Endpoint policy, role বা resource policy মানা করে | কোন ধরনের policy, message-এ লেখা থাকে |
| Public subnet-এর function internet-এ পৌঁছায় না | তার public address নেই | Private subnet ও NAT gateway |
| Security group মোছা যায় না | Lambda-র network interface এখনো এটি ব্যবহার করছে | Function মোছার পর সর্বোচ্চ 20 মিনিট অপেক্ষা করুন |
| VPC মোছা যায় না | এর ভেতরে এখনো কিছু আছে | আগে endpoint, subnet, group ও internet gateway মুছুন |

## Clean up

`~/dva-vpc-lab` folder থেকে এটি চালান। ল্যাব যা তৈরি করেছে, শুধু তা-ই মুছবে। কোনো লেভেল বাদ দিয়ে থাকলে তার "not found" message উপেক্ষা করুন।

### ধাপ 1: ঘণ্টা ধরে যেগুলোর খরচ হয়

```bash
source lab.env
sam delete --stack-name dva-lab-vpc --region "$AWS_REGION" --no-prompts
aws ec2 delete-vpc-endpoints --query Unsuccessful \
  --vpc-endpoint-ids "$DYNAMODB_ENDPOINT" "$SECRETS_ENDPOINT"
aws ec2 describe-nat-gateways --filter "Name=vpc-id,Values=$VPC_ID" \
  --query "NatGateways[].State" --output text
```

শেষ command কিছুই দেখাবে না, অথবা `deleted` দেখাবে। `available` দেখালে লেভেল 8-এর শেষ অংশে ফিরে যান।

### ধাপ 2: Function, তার role, table ও secret

```bash
aws lambda delete-function --function-name dva-lab-probe
aws logs delete-log-group --log-group-name /aws/lambda/dva-lab-probe
aws iam delete-role-policy --role-name dva-lab-probe-role --policy-name read
for policy in AWSLambdaBasicExecutionRole AWSLambdaVPCAccessExecutionRole; do
  aws iam detach-role-policy --role-name dva-lab-probe-role \
    --policy-arn "arn:aws:iam::aws:policy/service-role/$policy"
done
aws dynamodb delete-table --table-name dva-lab-orders --query TableDescription.TableName
aws secretsmanager delete-secret --secret-id dva-lab/vpc-demo \
  --force-delete-without-recovery --query Name
```

Role-টি এখনো আছে। Network interface সরাতে Lambda-র এটি আরও কয়েক মিনিট লাগতে পারে।

### ধাপ 3: Network

Function মোছার পর interface সরাতে Lambda-র প্রায় 20 মিনিট লাগতে পারে। মাঝে মাঝে দেখুন, যতক্ষণ না এটি কিছুই দেখায় না:

```bash
aws ec2 describe-network-interfaces --filters "Name=vpc-id,Values=$VPC_ID" \
  --query "NetworkInterfaces[].Description" --output text
```

তারপর বাকিগুলো মুছুন, ভেতর থেকে বাইরের দিকে:

```bash
aws iam delete-role --role-name dva-lab-probe-role
aws ec2 delete-security-group --group-id "$ENDPOINT_SG" --query Return
aws ec2 delete-security-group --group-id "$FUNCTION_SG" --query Return
for subnet in "$SUBNET_A" "$SUBNET_B" "$PUBLIC_SUBNET"; do
  aws ec2 delete-subnet --subnet-id "$subnet"
done
aws ec2 delete-route-table --route-table-id "$PRIVATE_ROUTES"
aws ec2 delete-route-table --route-table-id "$PUBLIC_ROUTES"
aws ec2 detach-internet-gateway --internet-gateway-id "$INTERNET" --vpc-id "$VPC_ID"
aws ec2 delete-internet-gateway --internet-gateway-id "$INTERNET"
aws ec2 delete-vpc --vpc-id "$VPC_ID"
```

Endpoint-এর group আগে যায়, কারণ তার rule-এ অন্যটির নাম আছে।

### ধাপ 4: কিছু বাকি নেই, যাচাই করুন

```bash
aws ec2 describe-vpcs --filters "Name=tag:Name,Values=dva-lab-vpc" --query "Vpcs[].VpcId"
aws ec2 describe-addresses --query "Addresses[?AssociationId==null].PublicIp"
aws lambda list-functions \
  --query "Functions[?starts_with(FunctionName, 'dva-lab')].FunctionName"
aws iam list-roles --query "Roles[?starts_with(RoleName, 'dva-lab')].RoleName"
rm -f lab.env reply.json
```

চারটিই খালি আসার কথা, যদি না অন্য ল্যাবের resource থেকে থাকে। দ্বিতীয়টি এমন public address দেখায়, যার জন্য খরচ দিচ্ছেন, কিন্তু ব্যবহার করছেন না। এই ল্যাবের নয় এমন কোনো address দেখালে ছাড়ার আগে জেনে নিন সেটি কীসের। SAM deployment-এর জন্য নিজের একটি bucket রাখে, নাম `aws-sam-cli-managed-default…`। অন্য কোথাও SAM ব্যবহার করলে সেটি রেখে দিন।

- [ ] ল্যাবের কোনো VPC, address, function বা role বাকি নেই

## Flashcards

- একটি subnet কীসে public হয়? :: তার route table-এ internet gateway-র route থাকলে।
- VPC-তে যোগ দিলে function কী হারায়? :: Internet access। সব traffic আপনার route মেনে চলে।
- Public subnet কি function-কে internet access দেয়? :: না। Function public IP address পায় না। Private subnet ও NAT gateway ব্যবহার করুন।
- কোন service-এর gateway endpoint আছে? :: শুধু S3 ও DynamoDB।
- Interface endpoint-এর security group-এ কী লাগে? :: Caller থেকে port 443 inbound।
- Private DNS কী করে? :: Service-এর সাধারণ নামটিই endpoint-এ নিয়ে যায়, তাই code বদলাতে হয় না।
- Timeout, না `AccessDenied`: কোনটি network-এর সমস্যা? :: Timeout। `AccessDenied` মানে request পৌঁছেছে।
- VPC-তে যোগ দিতে function-এর কোন permission লাগে? :: `ec2:CreateNetworkInterface` ও সংশ্লিষ্ট কয়েকটি, যা `AWSLambdaVPCAccessExecutionRole`-এ আছে।
- Security group, না network ACL: কোনটি stateful? :: Security group। Network ACL-এ প্রতিটি দিকের জন্য rule লাগে।
- একটি address-এর পরিসর কীভাবে আটকাবেন? :: Network ACL-এর deny rule দিয়ে।
- কোন condition একটি request-কে একটি endpoint-এর সঙ্গে বাঁধে? :: `aws:SourceVpce`
- NAT gateway কোথায় থাকে? :: Public subnet-এ। Private route table সেটিতে নিয়ে যায়।

## Sources

- [Giving Lambda functions access to a VPC](https://docs.aws.amazon.com/lambda/latest/dg/configuration-vpc.html)
- [Internet access for functions in a VPC](https://docs.aws.amazon.com/lambda/latest/dg/configuration-vpc-internet.html)
- [Gateway endpoints](https://docs.aws.amazon.com/vpc/latest/privatelink/gateway-endpoints.html)
- [Gateway endpoints for DynamoDB](https://docs.aws.amazon.com/vpc/latest/privatelink/vpc-endpoints-ddb.html)
- [Interface endpoints](https://docs.aws.amazon.com/vpc/latest/privatelink/create-interface-endpoint.html)
- [Endpoint policies](https://docs.aws.amazon.com/vpc/latest/privatelink/vpc-endpoints-access.html)
- [Secrets Manager and VPC endpoints](https://docs.aws.amazon.com/secretsmanager/latest/userguide/vpc-endpoint-overview.html)
- [NAT gateways](https://docs.aws.amazon.com/vpc/latest/userguide/vpc-nat-gateway.html)
- [Security groups](https://docs.aws.amazon.com/vpc/latest/userguide/vpc-security-groups.html)

## Question 1

**Domain:** Troubleshooting and Optimization
**Topic:** Lambda in a VPC

একটি function ঠিকমতো চলছিল। Database-এ পৌঁছাতে একজন developer এটিকে দুটি private subnet-এ যুক্ত করলেন। এখন Amazon DynamoDB-তে তার write timeout হয়। Role বদলায়নি।

কোন সমাধান সবচেয়ে কম খরচে (LOWEST cost) access ফিরিয়ে আনে?

- A. একটি private subnet-এ NAT gateway
- B. Subnet-গুলোর route table-এ DynamoDB-র জন্য gateway endpoint
- C. প্রতিটি subnet-এ DynamoDB-র জন্য interface endpoint
- D. Function-এর role-এ `AmazonDynamoDBFullAccess`

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Function VPC-র route মেনে চলে, আর gateway endpoint বাড়তি খরচ ছাড়াই বাদ পড়া route-টি যোগ করে। NAT gateway-র খরচ আছে, আর সেটি public subnet-এ থাকতে হয়। Interface endpoint-ও কাজ করে, কিন্তু ঘণ্টা ধরে খরচ হয়। Timeout মানে permission না থাকা নয়।

</details>

## Question 2

**Domain:** Troubleshooting and Optimization
**Topic:** Endpoint security groups

একজন developer AWS Secrets Manager-এর জন্য private DNS-সহ একটি interface endpoint তৈরি করেন। একই VPC-র একটি function তবু timeout হয়। দুটি security group-ই সদ্য তৈরি, কোনোটিতে inbound rule নেই।

Developer-এর কী করা উচিত?

- A. Function-এর security group-এ endpoint থেকে port 443 inbound allow করা
- B. Route table-এ endpoint-এর জন্য একটি route যোগ করা
- C. Private DNS বন্ধ করা
- D. Endpoint-এর security group-এ function-এর security group থেকে port 443 inbound allow করা

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Connection খোলে function, তাই endpoint-কে সেটি নিতে হবে। Security group stateful বলে উত্তর নিজে থেকেই allow হয়, তাই function-এর group-এ inbound rule লাগে না। Interface endpoint-এ local route দিয়েই পৌঁছানো যায়। Private DNS না থাকলে service-এর নাম তার public address-এ নিয়ে যেত।

</details>

## Question 3

**Domain:** Security
**Topic:** Endpoint policies

একটি function gateway endpoint দিয়ে Amazon S3-এ পৌঁছায়। নিরাপত্তার নিয়ম বলে, এই VPC-র code যেন company-র বাইরের কোনো bucket-এ data কপি করতে না পারে, তার role যা-ই allow করুক।

Developer-এর কী করা উচিত?

- A. এমন একটি endpoint policy যোগ করা, যা শুধু company-র bucket allow করে
- B. Company-র bucket-গুলো customer managed key দিয়ে encrypt করা
- C. Network ACL-এ S3-এর জন্য একটি deny rule যোগ করা
- D. Function-কে VPC-র বাইরে সরানো

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Endpoint দিয়ে যাওয়া প্রতিটি request-কে role-এর পাশাপাশি endpoint policy-রও allow করতে হয়। Company-র নিজের bucket encrypt করলে অন্য bucket-এ কপি করা থামে না। Network ACL address চেনে, bucket চেনে না, তাই S3 পুরোপুরি আটকে যেত। VPC-র বাইরে গেলে endpoint-টি ব্যবহারই হতো না।

</details>

## Question 4

**Domain:** Development with AWS Services
**Topic:** When to use a VPC

একটি নতুন function Amazon DynamoDB থেকে পড়ে এবং একটি public weather API call করে। তার কোনো private resource লাগে না, আর network-এর পথ নিয়ে কোনো নিয়মও নেই।

কোন network configuration সবচেয়ে ভালো (BEST)?

- A. Internet gateway-সহ একটি public subnet
- B. NAT gateway ও gateway endpoint-সহ private subnet
- C. কোনো VPC configuration নয়
- D. Weather API-র জন্য interface endpoint-সহ private subnet

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** VPC ছাড়া function দুটিতেই পৌঁছায়, কোনো বাড়তি খরচ নেই, আর TLS ও IAM সুরক্ষা দেয়। Public subnet-এ তার public address থাকে না, বের হওয়ার পথও না। NAT gateway কাজ করে, কিন্তু শুধু শুধু খরচ হয়। Weather API endpoint দিয়ে পাওয়া যায় না।

</details>

## Question 5

**Domain:** Security
**Topic:** Restricting access to an endpoint

একটি S3 bucket শুধু একটি নির্দিষ্ট VPC endpoint দিয়ে আসা request পড়তে পারবে। Credentials ফাঁস হলে অন্য কোথাও থেকে তা অকেজো হতে হবে।

Developer bucket policy-তে কী যোগ করবেন?

- A. Function-এর private IP address-এর জন্য একটি allow statement
- B. TLS ছাড়া আসা request-এর জন্য একটি deny statement
- C. `aws:SourceIp`-এ VPC-র address-এর পরিসর দেওয়া একটি allow statement
- D. `aws:SourceVpce` endpoint-এর সঙ্গে না মিললে `s3:GetObject`-এর জন্য একটি deny statement

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Condition-টিতে endpoint-এর ID থাকে, আর explicit deny সব allow-এর চেয়ে শক্তিশালী। `aws:SourceIp`-এ public address থাকে, আর VPC endpoint দিয়ে আসা request-এ এটি পাওয়া যায় না, তাই private পরিসর সেখানে কাজ করে না। TLS বাধ্যতামূলক করা ভালো অভ্যাস, কিন্তু request কোথা থেকে আসছে তা দেখে না।

</details>
