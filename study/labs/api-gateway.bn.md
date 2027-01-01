# API Gateway ও serverless ল্যাব: শূন্য থেকে অ্যাডভান্সড

**Domains:** Development with AWS Services, Security, Testing and Deployment, Troubleshooting and Optimization

এই ল্যাবে আপনি একটি notes API বানাবেন, যেখানে কোনো server সামলাতে হবে না। শুরু হবে একটিমাত্র address দিয়ে, যা সব সময় একই উত্তর দেয়। শেষে এতে থাকবে একটি Lambda function, database, প্রতিটি request-এর যাচাই, test ও live-এর আলাদা stage, token, ব্যবহারের সীমা, queue, একটি web page এবং একটি AWS SAM template। সব code **Python, Node.js ও Rust**-এ আছে, আপনার পছন্দেরটি বেছে নিন।

```flow
**লেভেল 1 থেকে 3:** প্রথম API, তারপর Lambda ও DynamoDB, তারপর ঠিকঠাক error
**লেভেল 4 থেকে 5:** দরজাতেই request যাচাই, আর test ও live আলাদা করা
**লেভেল 6 থেকে 7:** কে call করতে পারবে | কতবার call করতে পারবে
**লেভেল 8 থেকে 9:** function ছাড়া queue | অন্য origin-এর web page
**লেভেল 10 থেকে 12:** monitoring, HTTP API ও infrastructure as code
```

Lambda নতুন লাগছে? আগে Lambda ল্যাবটি করুন। এই ল্যাবে API Gateway বিস্তারিত বোঝানো হয়েছে, আর role, function ও log-এর অংশ দ্রুত এগিয়েছে।

## Objectives

- [ ] একটি REST API বানানো এবং resource, method, integration, deployment ও stage ব্যাখ্যা করা
- [ ] Status code দেখে বলা, request-টি API Gateway ফিরিয়েছে নাকি আপনার code
- [ ] ভুল request function-এ পৌঁছানোর আগেই ফিরিয়ে দেওয়া
- [ ] প্রতিটি stage-কে আলাদা Lambda alias-এ পাঠানো এবং canary release পরীক্ষা করা
- [ ] Resource policy, Lambda authoriser ও IAM দিয়ে API সুরক্ষিত করা
- [ ] SQS দিয়ে সময়সাপেক্ষ কাজ নেওয়া এবং CORS error ঠিক করা
- [ ] REST API ও HTTP API-এর মধ্যে সঠিকটি বেছে নেওয়া

## লেভেল 0: প্রস্তুতি

### যা যা লাগবে

- শেখার জন্য আলাদা একটি AWS account। যে account-এ আসল system চলে, সেটি কখনো নয়।
- এমন একটি IAM identity, যা API Gateway, Lambda, IAM, DynamoDB, SQS, CloudWatch ও CloudFormation পরিচালনা করতে পারে। Root user ব্যবহার করবেন না।
- AWS CLI version 2, `zip`, `openssl`, `curl` 7.75 বা পরের version, এবং bash বা zsh চলে এমন terminal। Windows-এ WSL ব্যবহার করুন।
- শুধু লেভেল 12-এর জন্য [AWS SAM CLI](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html)

> যেকোনো code block-এর ওপরের tab থেকে **আপনার ভাষা বেছে নিন**: Python, Node.js বা Rust। Code বদলাবে, কিন্তু AWS command একই থাকবে। শেষ পর্যন্ত একটি ভাষাতেই থাকুন।

::: python
আর কিছু install করতে হবে না। Lambda runtime-এ Python-এর AWS SDK `boto3` আগে থেকেই আছে।
:::

::: node
আর কিছু install করতে হবে না। Lambda runtime-এ AWS SDK for JavaScript version 3 আগে থেকেই আছে।
:::

::: rust
[Rust](https://www.rust-lang.org/tools/install) এবং [Cargo Lambda](https://www.cargo-lambda.info/guide/installation.html) install করুন। `cargo lambda --version` চালিয়ে দুটিই যাচাই করুন।
:::

> **খরচ:** API Gateway প্রতিটি request-এর জন্য চার্জ করে, আর এই ল্যাবে একশোরও কম request পাঠানো হয়। বাকি সবকিছুর চার্জও ব্যবহার অনুযায়ী, পরিমাণ খুব সামান্য। **API cache আলাদা: এটি যতক্ষণ থাকে, প্রতি ঘণ্টায় চার্জ হয়**, কোনো request না এলেও। তাই এই ল্যাবে এটি শুধু ব্যাখ্যা করা হয়েছে, কখনো চালু করা হয়নি। আগে একটি AWS Budgets alert সেট করুন, আর শেষে অবশ্যই cleanup করুন।

### ধাপ 0.1: একটি folder ও একটি settings file তৈরি করুন

```bash
mkdir -p ~/dva-api-lab
cd ~/dva-api-lab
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

File-টি সুরক্ষিত করুন, তারপর load করুন:

```bash
chmod 600 lab.env
source lab.env
```

আপনি কোন identity ব্যবহার করছেন, দেখে নিন:

```bash
aws sts get-caller-identity
```

`chmod 600` দিলে file-টি শুধু আপনি পড়তে পারেন, কারণ পরে এতে একটি token থাকবে। শেষ command দেখায় আপনি কোন account ও identity ব্যবহার করছেন। ARN-এর শেষে `:root` থাকলে থামুন এবং অন্য identity ব্যবহার করুন।

> **প্রতিবার নতুন terminal খুললে** `cd ~/dva-api-lab`, তারপর `source lab.env` চালান।

- [ ] Command-টি প্রত্যাশিত account ও identity দেখাচ্ছে

## লেভেল 1: Code ছাড়া একটি API

**লক্ষ্য:** Function যোগ করার আগে REST API-র প্রতিটি অংশ দেখা।

```flow
**Resource** হলো একটি path, যেমন `/health`
**Method** হলো সেই path-এর একটি HTTP verb, যেমন `GET`
**Integration** ঠিক করে request-এর উত্তর কে দেবে
**Deployment** হলো এই সবকিছুর একটি snapshot
**Stage**, যেমন `dev`, একটি snapshot-কে address দেয়
```

### ধাপ 1.1: শুধু আপনার address-এর জন্য API তৈরি করুন

API-র address public, তাই সেটি তৈরি হওয়ার আগেই ঠিক করুন কে ব্যবহার করতে পারবে। **Resource policy** সরাসরি API-র সঙ্গে যুক্ত থাকে। আপনার policy নিজের address ছাড়া সব internet address ফিরিয়ে দেবে। তাই প্রথমে নিজের address বের করে সেভ করুন। এটি কিছু দেখাবে না:

```bash
MY_IP=$(curl -s https://checkip.amazonaws.com)
```

আপনার address বসিয়ে policy-টি লিখুন:

```bash
cat > api-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": "*",
      "Action": "execute-api:Invoke",
      "Resource": "execute-api:/*"
    },
    {
      "Effect": "Deny",
      "Principal": "*",
      "Action": "execute-api:Invoke",
      "Resource": "execute-api:/*",
      "Condition": { "NotIpAddress": { "aws:SourceIp": "${MY_IP}/32" } }
    }
  ]
}
EOF
```

সেই policy দিয়ে API তৈরি করুন, আর এর ID ও address `lab.env`-এ রাখুন:

```bash
API_ID=$(aws apigateway create-rest-api --name dva-lab-notes \
  --endpoint-configuration types=REGIONAL \
  --policy file://api-policy.json --query id --output text)
echo "export API_ID=$API_ID" >> lab.env
echo "export API_URL=https://${API_ID}.execute-api.${AWS_REGION}.amazonaws.com" >> lab.env
source lab.env
echo "$API_URL"
```

- শুধু আপনার address-কে `Allow` না করে `Deny` কেন? পরে আপনি ঢোকার আরও উপায় যোগ করবেন। স্পষ্ট `Deny` সব `Allow`-কে হারিয়ে দেয়, তাই address যাচাই সব সময় কার্যকর থাকে।
- `REGIONAL` দিলে API আপনার Region থেকেই চলে। REST API-র default হলো edge-optimised, যা সারা বিশ্বের client-এর জন্য request CloudFront দিয়ে পাঠায়।

### ধাপ 1.2: GET /health যোগ করুন

Root path `/`-এর ID বের করুন:

```bash
ROOT_ID=$(aws apigateway get-resources --rest-api-id "$API_ID" \
  --query "items[?path=='/'].id" --output text)
```

এর নিচে `/health` path তৈরি করুন:

```bash
HEALTH_ID=$(aws apigateway create-resource --rest-api-id "$API_ID" \
  --parent-id "$ROOT_ID" --path-part health --query id --output text)
```

সেখানে `GET` method যোগ করুন:

```bash
aws apigateway put-method --rest-api-id "$API_ID" --resource-id "$HEALTH_ID" \
  --http-method GET --authorization-type NONE
```

Method আছে, কিন্তু উত্তর দেওয়ার কেউ নেই। **Mock integration** থাকলে API Gateway নিজেই উত্তর দেয়। প্রতিটি request চারটি পর্যায় পার হয়: method request, integration request, integration response ও method response। প্রথমটি বানিয়েছেন, এই command-গুলো বাকি তিনটি বানায়:

Integration request, যা API Gateway-কে নিজেই answer দিতে বলে:

```bash
aws apigateway put-integration --rest-api-id "$API_ID" --resource-id "$HEALTH_ID" \
  --http-method GET --type MOCK \
  --request-templates '{"application/json": "{\"statusCode\": 200}"}'
```

Method response, যেখানে থাকে কোন কোন status code ফেরত দেওয়া যায়:

```bash
aws apigateway put-method-response --rest-api-id "$API_ID" \
  --resource-id "$HEALTH_ID" --http-method GET --status-code 200
```

Integration response, যেখানে answer-টি থাকে:

```bash
aws apigateway put-integration-response --rest-api-id "$API_ID" \
  --resource-id "$HEALTH_ID" --http-method GET --status-code 200 \
  --response-templates '{"application/json": "{\"status\": \"ok\"}"}'
```

### ধাপ 1.3: Call করুন, তারপর deploy করুন

দুটি helper বানান। এটি `call.sh` নামে সেভ করুন:

```bash
#!/bin/bash
method=$1
path=$2
shift 2
curl -s -X "$method" "${API_URL}${STAGE-/dev}${path}" \
  -H "Content-Type: application/json" \
  ${TOKEN:+-H "Authorization: Bearer $TOKEN"} \
  ${API_KEY:+-H "x-api-key: $API_KEY"} \
  -w "\nHTTP %{http_code}\n" "$@"
```

`STAGE` না দিলে এটি `dev` stage-কে call করে। `TOKEN` বা `API_KEY`-র মান থাকলে সেটিও পাঠায়। লেভেল 6 ও 7-এ এগুলো লাগবে। এটি `deploy-api.sh` নামে সেভ করুন:

```bash
#!/bin/bash
set -e
aws apigateway create-deployment --rest-api-id "$API_ID" \
  --stage-name "${1:-dev}" --query id --output text
sleep 5
```

Deploy করার আগেই API call করুন:

```bash
chmod +x call.sh deploy-api.sh
./call.sh GET /health
```

API deploy করুন:

```bash
./deploy-api.sh
```

একই call আবার করুন:

```bash
./call.sh GET /health
```

এমন একটি path call করুন যা নেই:

```bash
./call.sh GET /nothing
```

এমন দেখতে পাবেন:

```text
{"message":"Forbidden"}
HTTP 403
k3x9ab
{"status": "ok"}
HTTP 200
{"message":"Missing Authentication Token"}
HTTP 403
```

- প্রথম call fail করেছে, কারণ তখনো কোনো `dev` stage ছিল না।
- শেষ call fail করেছে, কারণ `/nothing` নেই। Message-টি বিভ্রান্তিকর: অনেক সময় এর মানে **path বা method-টি নেই**, token দিতে ভুলে গেছেন তা নয়।

- [ ] `/health` 200 ফেরত দেয়
- [ ] দুটি 403-এর কারণ ব্যাখ্যা করতে পারেন

> **পরীক্ষার জন্য:** REST API-র পরিবর্তন কোনো stage-এ **deploy** না করা পর্যন্ত live হয় না। প্রশ্নে সাধারণত এভাবে থাকে: "It works in the console test but not on the URL"।

## লেভেল 2: Lambda ও DynamoDB যোগ করুন

**লক্ষ্য:** Note সেভ করা ও পড়া, এবং setup-এর সবচেয়ে সাধারণ দুটি ভুলের মুখোমুখি হওয়া।

### ধাপ 2.1: Table ও role তৈরি করুন

Table তৈরি করুন:

```bash
aws dynamodb create-table --table-name dva-lab-notes \
  --attribute-definitions AttributeName=id,AttributeType=S \
  --key-schema AttributeName=id,KeyType=HASH \
  --billing-mode PAY_PER_REQUEST --query TableDescription.TableStatus
```

Table ready হওয়া পর্যন্ত অপেক্ষা করুন:

```bash
aws dynamodb wait table-exists --table-name dva-lab-notes
```

এটি `trust.json` নামে সেভ করুন:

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

শুধু এই table-এর জন্য একটি policy লিখুন:

```bash
cat > notes-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["dynamodb:PutItem", "dynamodb:GetItem", "dynamodb:DeleteItem"],
      "Resource": "arn:aws:dynamodb:${AWS_REGION}:${ACCOUNT_ID}:table/dva-lab-notes"
    }
  ]
}
EOF
```

Role তৈরি করুন:

```bash
aws iam create-role --role-name dva-lab-notes-role \
  --assume-role-policy-document file://trust.json --query Role.Arn
```

Role-কে log লেখার permission দিন:

```bash
aws iam attach-role-policy --role-name dva-lab-notes-role \
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
```

আপনার নিজের policy যোগ করুন:

```bash
aws iam put-role-policy --role-name dva-lab-notes-role \
  --policy-name use-notes --policy-document file://notes-policy.json
```

Function-টি log লিখতে পারে এবং শুধু এই table-এ তিনটি action ব্যবহার করতে পারে।

### ধাপ 2.2: Code লিখুন

প্রথম file data সামলায়। দ্বিতীয়টি request সামলায়।

::: python
এটি `notes.py` নামে সেভ করুন:

```python
import os

import boto3

table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])


class InvalidNote(Exception):
    pass


def save(note_id, data, replace=False):
    if not data.get("title"):
        raise InvalidNote("title is required")
    note = {"id": note_id, "title": data["title"], "content": data.get("content", "")}
    condition = {"ConditionExpression": "attribute_exists(id)"} if replace else {}
    try:
        table.put_item(Item=note, **condition)
    except table.meta.client.exceptions.ConditionalCheckFailedException:
        return None
    return note


def find(note_id):
    return table.get_item(Key={"id": note_id}).get("Item")


def remove(note_id):
    reply = table.delete_item(Key={"id": note_id}, ReturnValues="ALL_OLD")
    return reply.get("Attributes")
```

এটি `app.py` নামে সেভ করুন:

```python
import json

import notes


def handler(event, context):
    if event["httpMethod"] == "POST":
        new_id = event["requestContext"]["requestId"]
        note = notes.save(new_id, json.loads(event["body"]))
    else:
        note = notes.find(event["pathParameters"]["id"])
    return {
        "statusCode": 200,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(note),
    }
```

এটি `build.sh` নামে সেভ করুন:

```bash
#!/bin/bash
set -e
rm -rf dist
mkdir dist
zip -q dist/code.zip *.py
for name in dva-lab-notes dva-lab-authorizer dva-lab-importer; do
  cp dist/code.zip "dist/$name.zip"
done
```
:::

::: node
এটি `notes.mjs` নামে সেভ করুন:

```javascript
import { DynamoDBClient } from "@aws-sdk/client-dynamodb";
import { DeleteCommand, DynamoDBDocumentClient, GetCommand, PutCommand } from "@aws-sdk/lib-dynamodb";

const client = DynamoDBDocumentClient.from(new DynamoDBClient({}));
const TableName = process.env.TABLE_NAME;

export class InvalidNote extends Error {}

export async function save(id, { title, content = "" }, { replace = false } = {}) {
  if (!title) throw new InvalidNote("title is required");
  const note = { id, title, content };
  try {
    await client.send(new PutCommand({
      TableName,
      Item: note,
      ConditionExpression: replace ? "attribute_exists(id)" : undefined,
    }));
  } catch (error) {
    if (error.name === "ConditionalCheckFailedException") return undefined;
    throw error;
  }
  return note;
}

export async function find(id) {
  const { Item } = await client.send(new GetCommand({ TableName, Key: { id } }));
  return Item;
}

export async function remove(id) {
  const { Attributes } = await client.send(
    new DeleteCommand({ TableName, Key: { id }, ReturnValues: "ALL_OLD" }),
  );
  return Attributes;
}
```

এটি `app.mjs` নামে সেভ করুন:

```javascript
import * as notes from "./notes.mjs";

export const handler = async (event) => {
  const note = event.httpMethod === "POST"
    ? await notes.save(event.requestContext.requestId, JSON.parse(event.body))
    : await notes.find(event.pathParameters.id);
  return {
    statusCode: 200,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(note ?? null),
  };
};
```

এটি `build.sh` নামে সেভ করুন:

```bash
#!/bin/bash
set -e
rm -rf dist
mkdir dist
zip -q dist/code.zip *.mjs
for name in dva-lab-notes dva-lab-authorizer dva-lab-importer; do
  cp dist/code.zip "dist/$name.zip"
done
```
:::

::: rust
এটি `Cargo.toml` নামে সেভ করুন:

```toml
[package]
name = "dva-api-lab"
version = "0.1.0"
edition = "2024"

[dependencies]
aws-config = "1"
aws-sdk-dynamodb = "1"
lambda_runtime = "1"
serde = { version = "1", features = ["derive"] }
serde_json = "1"
sha2 = "0.10"
tokio = { version = "1", features = ["macros"] }
```

এটি `src/lib.rs` নামে সেভ করুন:

```rust
pub mod notes;
```

এটি `src/notes.rs` নামে সেভ করুন:

```rust
use std::collections::HashMap;

use aws_sdk_dynamodb::{
    Client,
    error::DisplayErrorContext,
    types::{AttributeValue, ReturnValue},
};
use lambda_runtime::Error;
use serde::{Deserialize, Serialize};

/// What a caller sends.
#[derive(Default, Deserialize)]
#[serde(default)]
pub struct Draft {
    title: String,
    content: String,
}

/// What the table holds.
#[derive(Serialize)]
pub struct Note {
    id: String,
    title: String,
    content: String,
}

impl Draft {
    /// An `Err` here means that the caller made a mistake.
    pub fn parse(text: &str) -> Result<Self, String> {
        let draft: Self = serde_json::from_str(text).map_err(|error| error.to_string())?;
        if draft.title.is_empty() {
            return Err("title is required".to_string());
        }
        Ok(draft)
    }
}

fn table() -> String {
    std::env::var("TABLE_NAME").expect("TABLE_NAME is not set")
}

fn from_item(item: HashMap<String, AttributeValue>) -> Option<Note> {
    let text = |name: &str| item.get(name)?.as_s().ok().cloned();
    Some(Note { id: text("id")?, title: text("title")?, content: text("content")? })
}

pub async fn save(client: &Client, id: &str, draft: Draft, replace: bool) -> Result<Option<Note>, Error> {
    let note = Note { id: id.to_string(), title: draft.title, content: draft.content };
    let mut request = client
        .put_item()
        .table_name(table())
        .item("id", AttributeValue::S(note.id.clone()))
        .item("title", AttributeValue::S(note.title.clone()))
        .item("content", AttributeValue::S(note.content.clone()));
    if replace {
        request = request.condition_expression("attribute_exists(id)");
    }
    match request.send().await {
        Ok(_) => Ok(Some(note)),
        Err(error) if error.as_service_error().is_some_and(|e| e.is_conditional_check_failed_exception()) => Ok(None),
        Err(error) => Err(DisplayErrorContext(error).to_string().into()),
    }
}

pub async fn find(client: &Client, id: &str) -> Result<Option<Note>, Error> {
    let request = client.get_item().table_name(table()).key("id", AttributeValue::S(id.to_string()));
    let reply = request.send().await.map_err(|error| DisplayErrorContext(error).to_string())?;
    Ok(reply.item.and_then(from_item))
}

pub async fn remove(client: &Client, id: &str) -> Result<Option<Note>, Error> {
    let request = client
        .delete_item()
        .table_name(table())
        .key("id", AttributeValue::S(id.to_string()))
        .return_values(ReturnValue::AllOld);
    let reply = request.send().await.map_err(|error| DisplayErrorContext(error).to_string())?;
    Ok(reply.attributes.and_then(from_item))
}
```

এটি `src/bin/dva-lab-notes.rs` নামে সেভ করুন:

```rust
use aws_config::BehaviorVersion;
use aws_sdk_dynamodb::Client;
use dva_api_lab::notes::{self, Draft};
use lambda_runtime::{Error, LambdaEvent, run, service_fn};
use serde_json::{Value, json};

async fn handler(client: &Client, event: LambdaEvent<Value>) -> Result<Value, Error> {
    let request = event.payload;
    let note = if request["httpMethod"] == "POST" {
        let new_id = request["requestContext"]["requestId"].as_str().unwrap_or_default();
        let draft = Draft::parse(request["body"].as_str().unwrap_or_default())?;
        notes::save(client, new_id, draft, false).await?
    } else {
        let id = request["pathParameters"]["id"].as_str().unwrap_or_default();
        notes::find(client, id).await?
    };
    Ok(json!({
        "statusCode": 200,
        "headers": { "Content-Type": "application/json" },
        "body": serde_json::to_string(&note)?,
    }))
}

#[tokio::main]
async fn main() -> Result<(), Error> {
    let client = Client::new(&aws_config::load_defaults(BehaviorVersion::latest()).await);
    run(service_fn(|event| handler(&client, event))).await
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

প্রথম build-এ কয়েক মিনিট লাগে, পরেরগুলো দ্রুত হয়। অব্যবহৃত library নিয়ে warning এলে উপেক্ষা করুন। বড় API-র জন্য `lambda_http` library দেখুন, এটি সাধারণ HTTP request ও response type দেয়।
:::

এটি একটি **Lambda proxy integration**: API Gateway পুরো request-টি event হিসেবে function-কে দেয় এবং function-এর উত্তর অপরিবর্তিত ফেরত পাঠায়।

- `httpMethod`, `pathParameters` ও `body` request-টির বর্ণনা দেয়। `body` সব সময় **text**, তাই code সেটি parse করে।
- `requestContext.requestId` প্রতিটি request-এ আলাদা, তাই নতুন note-এর ID হিসেবে এটি সুবিধাজনক।
- উত্তরে `statusCode` থাকতে হবে, আর `body`-কেও **text** হতে হবে। সেখানে object ফেরত দেওয়া 502-এর একটি পরিচিত কারণ।

### ধাপ 2.3: Function তৈরি করুন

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

Code package করুন:

```bash
chmod +x build.sh deploy.sh
./build.sh
```

Function তৈরি করুন। নতুন role ready হতে একটু সময় লাগে, তাই আগে 10 সেকেন্ড অপেক্ষা:

```bash
sleep 10
aws lambda create-function --function-name dva-lab-notes \
  --runtime "$RUNTIME" --architectures arm64 --handler app.handler \
  --role "arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-notes-role" \
  --zip-file fileb://dist/dva-lab-notes.zip --timeout 10 --memory-size 256 \
  --environment "Variables={TABLE_NAME=dva-lab-notes}" --query FunctionArn
```

Function active হওয়া পর্যন্ত অপেক্ষা করুন:

```bash
aws lambda wait function-active-v2 --function-name dva-lab-notes
```

### ধাপ 2.4: API-র সঙ্গে যুক্ত করুন

এটি `add-route.sh` নামে সেভ করুন:

```bash
#!/bin/bash
set -e
method=$1
path=$2
function_arn="arn:aws:lambda:${AWS_REGION}:${ACCOUNT_ID}:function:dva-lab-notes"
resource_id=$(aws apigateway get-resources --rest-api-id "$API_ID" \
  --query "items[?path=='${path}'].id" --output text)
aws apigateway put-method --rest-api-id "$API_ID" --resource-id "$resource_id" \
  --http-method "$method" --authorization-type "${3:-NONE}" --query httpMethod
aws apigateway put-integration --rest-api-id "$API_ID" --resource-id "$resource_id" \
  --http-method "$method" --type AWS_PROXY --integration-http-method POST \
  --uri "arn:aws:apigateway:${AWS_REGION}:lambda:path/2015-03-31/functions/${function_arn}/invocations" \
  --query type
```

`--integration-http-method` সব সময় `POST`, `GET` route হলেও। এটি API Gateway কীভাবে **Lambda**-কে call করে তা বোঝায়, client কীভাবে আপনাকে call করে তা নয়।

Script-টি চালানোর permission দিন:

```bash
chmod +x add-route.sh
```

`/notes` path তৈরি করুন:

```bash
NOTES_ID=$(aws apigateway create-resource --rest-api-id "$API_ID" \
  --parent-id "$ROOT_ID" --path-part notes --query id --output text)
```

এর নিচে `/notes/{id}` তৈরি করুন:

```bash
NOTE_PATH_ID=$(aws apigateway create-resource --rest-api-id "$API_ID" \
  --parent-id "$NOTES_ID" --path-part '{id}' --query id --output text)
```

ID তিনটি `lab.env`-এ রাখুন:

```bash
echo "export NOTES_ID=$NOTES_ID NOTE_PATH_ID=$NOTE_PATH_ID ROOT_ID=$ROOT_ID" >> lab.env
```

`POST /notes`-কে function-এর সঙ্গে যুক্ত করুন:

```bash
./add-route.sh POST /notes
```

`GET /notes/{id}`-কেও যুক্ত করুন:

```bash
./add-route.sh GET '/notes/{id}'
```

`{id}` একটি **path parameter**। Client সেখানে যা দেয়, তা `pathParameters.id` হিসেবে আসে।

### ধাপ 2.5: দুটি ভুল ঠিক করুন

একটি note save করার চেষ্টা করুন:

```bash
./call.sh POST /notes -d '{"title": "First note"}'
```

API deploy করুন:

```bash
./deploy-api.sh
```

আবার চেষ্টা করুন:

```bash
./call.sh POST /notes -d '{"title": "First note"}'
```

প্রথম call 403 ও `Missing Authentication Token` ফেরত দেয়। এটি আপনার চেনা: route-টি deploy করা হয়নি। Deploy-এর পরে নতুন কিছু দেখবেন:

```text
{"message": "Internal server error"}
HTTP 500
```

Function-এর কোনো log-ই নেই, অর্থাৎ সেটি একবারও চলেনি। API Gateway-কে method-টি test করে নিজের log দেখাতে বলুন:

```bash
aws apigateway test-invoke-method --rest-api-id "$API_ID" \
  --resource-id "$NOTES_ID" --http-method POST \
  --body '{"title": "First note"}' --query log --output text | tail -n 3
```

`Invalid permissions on Lambda function` খুঁজুন। প্রতিটি function-এর নিজস্ব **resource-based policy** থাকে, যা বলে কে তাকে call করতে পারবে। API Gateway সেখানে এখনো নেই:

```bash
aws lambda add-permission --function-name dva-lab-notes \
  --statement-id allow-notes-api --action lambda:InvokeFunction \
  --principal apigateway.amazonaws.com \
  --source-arn "arn:aws:execute-api:${AWS_REGION}:${ACCOUNT_ID}:${API_ID}/*/*/notes*" \
  --query Statement
sleep 5
```

Note-টি আবার save করুন, আর answer-টি `note.txt`-এ রাখুন:

```bash
./call.sh POST /notes -d '{"title": "First note"}' | tee note.txt
```

`--source-arn` permission-টিকে শুধু এই API-র `/notes` route-এ সীমাবদ্ধ রাখে। এর অংশগুলো হলো API, stage, method ও path। আগের উত্তর থেকে note-এর ID নিয়ে `lab.env`-এ রাখুন:

```bash
NOTE_ID=$(sed -nE 's/.*"id": ?"([^"]+)".*/\1/p' note.txt)
echo "export NOTE_ID=$NOTE_ID" >> lab.env
```

এবার note-টি আবার পড়ুন:

```bash
./call.sh GET "/notes/$NOTE_ID"
```

- [ ] একটি note সেভ করে আবার পড়েছেন
- [ ] 403 ও 500 কেন হয়েছিল বলতে পারেন

> **পরীক্ষার জন্য:** **Execution role** বলে function কী করতে পারে। Function-এর **resource-based policy** বলে কে তাকে call করতে পারে। Console দ্বিতীয়টি নিজেই যোগ করে, কিন্তু CLI ও বেশির ভাগ template-এ সেটি লিখে দিতে হয়।

## লেভেল 3: ঠিকঠাক error

**লক্ষ্য:** এমন error ফেরত দেওয়া, যা caller-কে সাহায্য করে কিন্তু ভেতরের তথ্য দেখায় না।

### ধাপ 3.1: ভেঙে দেখুন

Title ছাড়া একটি note পাঠান:

```bash
./call.sh POST /notes -d '{"content": "I forgot the title"}'
```

এমন একটি note চান যা নেই:

```bash
./call.sh GET /notes/no-such-note
```

Function-এর log পড়ুন:

```bash
aws logs tail /aws/lambda/dva-lab-notes --since 5m --format short
```

- প্রথম call **502** ও `Internal server error` ফেরত দেয়। কী ঠিক করতে হবে caller বুঝতে পারে না, কিন্তু log-এ লেখা আছে `title is required`। Code যে error ধরে না, সেটি 502 হয়ে যায়।
- দ্বিতীয়টি 200 ও `null` ফেরত দেয়। এটিও ভুল: note না থাকলে 404 হওয়া উচিত।

### ধাপ 3.2: সব পরিস্থিতি সামলান

::: python
এটি `app.py` নামে সেভ করুন:

```python
import json
import logging
import os

import notes

logger = logging.getLogger()
ORIGIN = os.environ.get("ALLOWED_ORIGIN")


def route(event):
    method = event["httpMethod"]
    request_id = event["requestContext"]["requestId"]
    note_id = (event["pathParameters"] or {}).get("id", request_id)
    if method == "GET":
        return 200, notes.find(note_id)
    if method == "DELETE":
        return 200, notes.remove(note_id)
    data = json.loads(event["body"] or "{}")
    if method == "PUT":
        return 200, notes.save(note_id, data, replace=True)
    return 201, notes.save(note_id, data)


def handler(event, context):
    request_id = event["requestContext"]["requestId"]
    try:
        status, payload = route(event)
        if payload is None:
            status, payload = 404, {"message": "note not found"}
    except (notes.InvalidNote, json.JSONDecodeError) as error:
        status, payload = 400, {"message": str(error)}
    except Exception:
        logger.exception("request %s failed", request_id)
        status, payload = 500, {"message": "something went wrong", "requestId": request_id}

    headers = {"Content-Type": "application/json", "X-Version": context.function_version}
    if ORIGIN:
        headers["Access-Control-Allow-Origin"] = ORIGIN
    return {"statusCode": status, "headers": headers, "body": json.dumps(payload)}
```
:::

::: node
এটি `app.mjs` নামে সেভ করুন:

```javascript
import * as notes from "./notes.mjs";

const ORIGIN = process.env.ALLOWED_ORIGIN;

async function route({ httpMethod, pathParameters, requestContext, body }) {
  const id = pathParameters?.id ?? requestContext.requestId;
  const data = () => JSON.parse(body || "{}");
  switch (httpMethod) {
    case "GET": return [200, await notes.find(id)];
    case "DELETE": return [200, await notes.remove(id)];
    case "PUT": return [200, await notes.save(id, data(), { replace: true })];
    default: return [201, await notes.save(id, data())];
  }
}

export const handler = async (event, context) => {
  const { requestId } = event.requestContext;
  let status, payload;
  try {
    [status, payload] = await route(event);
    if (!payload) [status, payload] = [404, { message: "note not found" }];
  } catch (error) {
    if (error instanceof notes.InvalidNote || error instanceof SyntaxError) {
      [status, payload] = [400, { message: error.message }];
    } else {
      console.error(`request ${requestId} failed`, error);
      [status, payload] = [500, { message: "something went wrong", requestId }];
    }
  }
  const headers = { "Content-Type": "application/json", "X-Version": context.functionVersion };
  if (ORIGIN) headers["Access-Control-Allow-Origin"] = ORIGIN;
  return { statusCode: status, headers, body: JSON.stringify(payload) };
};
```
:::

::: rust
এটি `src/bin/dva-lab-notes.rs` নামে সেভ করুন:

```rust
use aws_config::BehaviorVersion;
use aws_sdk_dynamodb::Client;
use dva_api_lab::notes::{self, Draft, Note};
use lambda_runtime::{Error, LambdaEvent, run, service_fn, tracing};
use serde_json::{Value, json};

enum Failure {
    Invalid(String),
    Internal(Error),
}

impl From<Error> for Failure {
    fn from(error: Error) -> Self {
        Self::Internal(error)
    }
}

async fn route(client: &Client, request: &Value, request_id: &str) -> Result<(u16, Option<Note>), Failure> {
    let id = request["pathParameters"]["id"].as_str().unwrap_or(request_id);
    let draft = || Draft::parse(request["body"].as_str().unwrap_or("{}")).map_err(Failure::Invalid);
    Ok(match request["httpMethod"].as_str() {
        Some("GET") => (200, notes::find(client, id).await?),
        Some("DELETE") => (200, notes::remove(client, id).await?),
        Some("PUT") => (200, notes::save(client, id, draft()?, true).await?),
        _ => (201, notes::save(client, id, draft()?, false).await?),
    })
}

async fn handler(client: &Client, event: LambdaEvent<Value>) -> Result<Value, Error> {
    let request = event.payload;
    let request_id = request["requestContext"]["requestId"].as_str().unwrap_or_default();
    let (status, payload) = match route(client, &request, request_id).await {
        Ok((status, Some(note))) => (status, serde_json::to_value(note)?),
        Ok((_, None)) => (404, json!({ "message": "note not found" })),
        Err(Failure::Invalid(message)) => (400, json!({ "message": message })),
        Err(Failure::Internal(error)) => {
            tracing::error!(request_id, %error, "request failed");
            (500, json!({ "message": "something went wrong", "requestId": request_id }))
        }
    };
    let mut headers = json!({
        "Content-Type": "application/json",
        "X-Version": event.context.env_config.version,
    });
    if let Ok(origin) = std::env::var("ALLOWED_ORIGIN") {
        headers["Access-Control-Allow-Origin"] = json!(origin);
    }
    Ok(json!({ "statusCode": status, "headers": headers, "body": payload.to_string() }))
}

#[tokio::main]
async fn main() -> Result<(), Error> {
    tracing::init_default_subscriber();
    let client = Client::new(&aws_config::load_defaults(BehaviorVersion::latest()).await);
    run(service_fn(|event| handler(&client, event))).await
}
```
:::

- Caller-এর ভুল হলে **4xx** status ও স্পষ্ট message যায়।
- আপনার দিকের সমস্যা হলে **500** যায়। বিস্তারিত থাকে log-এ, আর caller পায় শুধু একটি request ID, যা সাহায্য চাওয়ার সময় জানাতে পারে।
- `X-Version` ও `ALLOWED_ORIGIN` লেভেল 5 ও 9-এর জন্য।

নতুন code deploy করুন:

```bash
./deploy.sh dva-lab-notes
```

`PUT` route যোগ করুন:

```bash
./add-route.sh PUT '/notes/{id}'
```

API deploy করুন:

```bash
./deploy-api.sh
```

Title ছাড়া একটি note পাঠান:

```bash
./call.sh POST /notes -d '{"content": "I forgot the title"}'
```

এমন একটি note চান যা নেই:

```bash
./call.sh GET /notes/no-such-note
```

আপনার note-টি বদলান:

```bash
./call.sh PUT "/notes/$NOTE_ID" -d '{"title": "First note", "content": "Now with text"}'
```

যে note নেই, সেটি বদলানোর চেষ্টা করুন:

```bash
./call.sh PUT /notes/no-such-note -d '{"title": "Nobody"}'
```

400, 404, 200 ও 404 দেখতে পাবেন। Lambda update হওয়ামাত্র function-এর নতুন code live হয়। API deploy করতে হয়েছে শুধু নতুন `PUT` route-এর জন্য।

- [ ] প্রতিটি error-এর এখন অর্থপূর্ণ status ও message আছে

> **পরীক্ষার জন্য:** Lambda proxy integration-এ **502** মানে function fail করেছে বা ভুল format ফেরত দিয়েছে। **504** মানে সময়মতো উত্তর দেয়নি। Integration timeout default-এ 29 সেকেন্ড, function-এর নিজের timeout যা-ই হোক।

## লেভেল 4: ভুল request দরজাতেই ফিরিয়ে দিন

**লক্ষ্য:** ভুল request-এর জন্য function call-এর খরচ হওয়ার আগেই সেটি থামানো।

### ধাপ 4.1: সঠিক note-এর বর্ণনা দিন

এটি `note-model.json` নামে সেভ করুন:

```json
{
  "$schema": "http://json-schema.org/draft-04/schema#",
  "title": "Note",
  "type": "object",
  "required": ["title"],
  "properties": {
    "title": { "type": "string", "minLength": 1, "maxLength": 100 },
    "content": { "type": "string", "maxLength": 5000 }
  }
}
```

**Model** হলো একটি JSON schema, যাকে API Gateway নাম দিয়ে চেনে। **Request validator** বলে কী যাচাই হবে: body, parameter, নাকি দুটিই।

Model তৈরি করুন:

```bash
aws apigateway create-model --rest-api-id "$API_ID" --name Note \
  --content-type application/json --schema file://note-model.json --query name
```

Validator তৈরি করুন, আর এর ID `lab.env`-এ রাখুন:

```bash
VALIDATOR_ID=$(aws apigateway create-request-validator --rest-api-id "$API_ID" \
  --name check-body --validate-request-body --query id --output text)
echo "export VALIDATOR_ID=$VALIDATOR_ID" >> lab.env
```

`POST /notes`-এ দুটিই ব্যবহার করুন:

```bash
aws apigateway update-method --rest-api-id "$API_ID" --resource-id "$NOTES_ID" \
  --http-method POST --query requestModels --patch-operations \
  op=replace,path=/requestValidatorId,value="$VALIDATOR_ID" \
  op=add,path=/requestModels/application~1json,value=Note
```

`PUT /notes/{id}`-এও দুটি ব্যবহার করুন:

```bash
aws apigateway update-method --rest-api-id "$API_ID" --resource-id "$NOTE_PATH_ID" \
  --http-method PUT --query requestModels --patch-operations \
  op=replace,path=/requestValidatorId,value="$VALIDATOR_ID" \
  op=add,path=/requestModels/application~1json,value=Note
```

API Gateway setting বদলায় **patch operation** দিয়ে: একটি কাজ, একটি path ও একটি মান। Path-এ `~1` মানে `/`, তাই `application~1json` মানে `application/json`।

### ধাপ 4.2: আরও ভালো message দিন

Default-এ API Gateway শুধু `Invalid request body` বলে। API Gateway নিজে কোনো request ফিরিয়ে দিলে কী ফেরত যাবে, তা **gateway response** দিয়ে বদলানো যায়। এটি `bad-body.json` নামে সেভ করুন:

```json
{
  "application/json": "{\"message\": $context.error.messageString, \"hint\": \"Send JSON. Every note needs a title of 1 to 100 characters\"}"
}
```

Body ভুল হলে এটিই answer হিসেবে দিতে বলুন:

```bash
aws apigateway put-gateway-response --rest-api-id "$API_ID" \
  --response-type BAD_REQUEST_BODY --status-code 400 \
  --response-templates file://bad-body.json --query responseType
```

API deploy করুন:

```bash
./deploy-api.sh
```

Title ছাড়া একটি note পাঠান:

```bash
./call.sh POST /notes -d '{"content": "I forgot the title"}'
```

Title হিসেবে একটি number পাঠান:

```bash
./call.sh POST /notes -d '{"title": 42}'
```

একটি সঠিক note পাঠান:

```bash
./call.sh POST /notes -d '{"title": "Second note"}'
```

প্রথম দুটি 400 ফেরত দেয়, সঙ্গে `Invalid request body` ও আপনার hint। লেভেল 3-এ message ছিল `title is required`, যা function থেকে এসেছিল। এবার function একবারও চলেনি।

Code-এর যাচাইটিও রেখে দিন। Client অন্য `Content-Type` পাঠালে কোনো model মেলে না, তখন API Gateway body যাচাই করে না।

- [ ] ভুল note function না চালিয়েই ফিরিয়ে দেওয়া হচ্ছে

> **পরীক্ষার জন্য:** "reject invalid requests **before** they reach the backend" মানে request validation, যা শুধু REST API-তে আছে।

## লেভেল 5: Test ও live আলাদা করুন

**লক্ষ্য:** `dev` ও `prod`-এ code-এর আলাদা version চালানো, তারপর live traffic-এর কিছু অংশে একটি পরিবর্তন পরীক্ষা করা।

```flow
Stage `dev`-এ `alias=dev` | Stage `prod`-এ `alias=prod`
Alias `dev` দেখায় `$LATEST` | Alias `prod` দেখায় version 1
```

### ধাপ 5.1: একটি version publish করে দুটি alias বানান

Version 1 publish করুন:

```bash
aws lambda publish-version --function-name dva-lab-notes --query Version
```

`dev` alias তৈরি করুন, যা সবসময় সবচেয়ে নতুন code-এ থাকে:

```bash
aws lambda create-alias --function-name dva-lab-notes --name dev \
  --function-version '$LATEST' --query AliasArn
```

`prod` alias তৈরি করুন, যা version 1-এ থাকে:

```bash
aws lambda create-alias --function-name dva-lab-notes --name prod \
  --function-version 1 --query AliasArn
```

API-কে দুটি alias-ই call করার permission দিন:

```bash
for alias in dev prod; do
  aws lambda add-permission --function-name dva-lab-notes --qualifier "$alias" \
    --statement-id allow-notes-api --action lambda:InvokeFunction \
    --principal apigateway.amazonaws.com \
    --source-arn "arn:aws:execute-api:${AWS_REGION}:${ACCOUNT_ID}:${API_ID}/*/*/notes*" \
    --query Statement
done
```

প্রতিটি alias-এর **নিজস্ব** resource-based policy থাকে, তাই দুটিতেই permission লাগে। ভুলে গেলে লেভেল 2-এর সেই 500 আবার দেখবেন।

### ধাপ 5.2: Stage-কে alias বেছে নিতে দিন

**Stage variable** হলো একটি stage-এর নিজস্ব setting। Function-এর ARN-এ একটি বসান:

```bash
URI="arn:aws:apigateway:${AWS_REGION}:lambda:path/2015-03-31/functions/arn:aws:lambda:${AWS_REGION}:${ACCOUNT_ID}:function:dva-lab-notes:\${stageVariables.alias}/invocations"
echo "[{\"op\": \"replace\", \"path\": \"/uri\", \"value\": \"$URI\"}]" > use-alias.json
```

এটি `POST /notes`-এ বসান:

```bash
aws apigateway update-integration --rest-api-id "$API_ID" --resource-id "$NOTES_ID" \
  --http-method POST --patch-operations file://use-alias.json --query uri
```

এটি `/notes/{id}`-এর `GET` ও `PUT`-এ বসান:

```bash
for method in GET PUT; do
  aws apigateway update-integration --rest-api-id "$API_ID" \
    --resource-id "$NOTE_PATH_ID" --http-method "$method" \
    --patch-operations file://use-alias.json --query uri
done
```

নতুন route-এর জন্য `add-route.sh`-এও একই পরিবর্তন করুন:

```bash
perl -pi -e 's/dva-lab-notes"/dva-lab-notes:\\\${stageVariables.alias}"/' add-route.sh
grep function_arn= add-route.sh
```

`dev` stage-এর variable ঠিক করুন:

```bash
aws apigateway update-stage --rest-api-id "$API_ID" --stage-name dev \
  --patch-operations op=replace,path=/variables/alias,value=dev --query variables
```

`dev`-এ deploy করুন:

```bash
./deploy-api.sh
```

`prod` stage তৈরি করুন, এর নিজের value দিয়ে:

```bash
aws apigateway create-deployment --rest-api-id "$API_ID" --stage-name prod \
  --variables alias=prod --query id
sleep 5
```

Patch-টি file-এ রাখা হয়েছে, কারণ ছোট `op=…,value=…` রূপে `{` ও `}` রাখা যায় না। `perl` command একই পরিবর্তন `add-route.sh`-এ করে, পরে যোগ করা route-গুলোর জন্য। এবার stage দুটি তুলনা করুন:

`dev`-এ কোন version answer দেয়, দেখুন:

```bash
./call.sh GET "/notes/$NOTE_ID" -i | grep -i x-version
```

`prod`-এও একই জিনিস দেখুন:

```bash
STAGE=/prod ./call.sh GET "/notes/$NOTE_ID" -i | grep -i x-version
```

`dev` উত্তর দেয় `$LATEST` দিয়ে, `prod` দেয় `1` দিয়ে। এখন থেকে নতুন code আগে `dev`-এ যায়। `prod` বদলায় কেবল আপনি তার alias সরালে।

ল্যাব ছোট রাখতে এখানে দুটি stage একই table ব্যবহার করে। আসল system-এ test ও live data আলাদা থাকে, সাধারণত আলাদা account-এ।

### ধাপ 5.3: একটি canary release চেষ্টা করুন

**Canary** একটি stage-এর traffic-এর কিছু অংশ নতুন deployment-এ পাঠায়। এটি `prod`-এর অর্ধেক পাঠায় `dev` alias-এ:

```bash
aws apigateway create-deployment --rest-api-id "$API_ID" --stage-name prod --query id \
  --canary-settings '{"percentTraffic": 50, "stageVariableOverrides": {"alias": "dev"}}'
sleep 5
```

`prod` 10 বার call করুন:

```bash
for i in 1 2 3 4 5 6 7 8 9 10; do
  STAGE=/prod ./call.sh GET "/notes/$NOTE_ID" -i | grep -i x-version
done
```

`1` ও `$LATEST` মেশানো দেখতে পাবেন। নতুন version-এ সমস্যা দেখলে canary সরিয়ে দিতেন, এটিই rollback:

```bash
aws apigateway update-stage --rest-api-id "$API_ID" --stage-name prod \
  --patch-operations op=remove,path=/canarySettings --query variables
```

ভালো চললে সেটিকে **promote** করতেন, তাতে canary-র deployment-ই মূল deployment হয়ে যায়।

- [ ] দুটি stage আলাদা version চালাচ্ছে
- [ ] Canary-কে traffic ভাগ করতে দেখেছেন, তারপর সরিয়েছেন

> **পরীক্ষার জন্য:** **API stage**-এর canary request ভাগ করে API deployment-এর মধ্যে। Weighted **Lambda alias** call ভাগ করে function version-এর মধ্যে। প্রশ্নটি কোনটি নিয়ে, খেয়াল করুন।

## লেভেল 6: কে call করতে পারবে ঠিক করুন

**লক্ষ্য:** Token বাধ্যতামূলক করা, আর ঝুঁকিপূর্ণ route-টি IAM দিয়ে সুরক্ষিত করা।

| পদ্ধতি | কখন ব্যবহার করবেন |
| --- | --- |
| IAM | Caller-দের AWS credentials আছে, যেমন অন্য AWS service |
| JWT authoriser | User-রা Cognito বা অন্য OpenID Connect provider দিয়ে sign in করে |
| Cognito user pool authoriser | User-রা Cognito দিয়ে sign in করে, REST API-তে |
| Lambda authoriser | নিজস্ব logic লাগবে, বা token-টি JWT নয় |

আপনি Lambda authoriser ও IAM ব্যবহার করবেন।

> **পুরোনো উপকরণে ভিন্ন তথ্য আছে:** REST API নভেম্বর 2026 থেকে JWT authoriser সমর্থন করে। পুরোনো course ও প্রশ্নে বলা থাকে, এটি শুধু HTTP API-তে আছে।

### ধাপ 6.1: একটি token বানান

একটি random token তৈরি করুন, আর এর hash বের করুন:

```bash
TOKEN=$(openssl rand -hex 32)
TOKEN_HASH=$(printf %s "$TOKEN" | openssl dgst -sha256 -r | cut -d ' ' -f 1)
```

দুটিই `lab.env`-এ রাখুন, আর hash-টি দেখুন:

```bash
echo "export TOKEN=$TOKEN TOKEN_HASH=$TOKEN_HASH" >> lab.env
source lab.env
echo "$TOKEN_HASH"
```

Function শুধু **hash** পায়। কেউ তার setting দেখলেও কাজে লাগানোর মতো কিছু পাবে না, কারণ hash থেকে token ফিরে পাওয়া যায় না।

### ধাপ 6.2: Authoriser লিখুন

Authoriser এমন একটি function, যা একটিই প্রশ্নের উত্তর দেয়: এই caller কি এগোতে পারবে? উত্তর দেয় একটি IAM policy দিয়ে।

::: python
এটি `authorizer.py` নামে সেভ করুন:

```python
import hashlib
import os


def handler(event, context):
    headers = {name.lower(): value for name, value in event["headers"].items()}
    token = headers["authorization"].removeprefix("Bearer ")
    known = hashlib.sha256(token.encode()).hexdigest() == os.environ["TOKEN_HASH"]
    api_and_stage = "/".join(event["methodArn"].split("/")[:2])
    return {
        "principalId": "lab-client",
        "policyDocument": {
            "Version": "2012-10-17",
            "Statement": [{
                "Action": "execute-api:Invoke",
                "Effect": "Allow" if known else "Deny",
                "Resource": f"{api_and_stage}/*",
            }],
        },
    }
```
:::

::: node
এটি `authorizer.mjs` নামে সেভ করুন:

```javascript
import { createHash } from "node:crypto";

export const handler = async (event) => {
  const headers = new Headers(event.headers);
  const token = headers.get("authorization").replace(/^Bearer /, "");
  const known = createHash("sha256").update(token).digest("hex") === process.env.TOKEN_HASH;
  const apiAndStage = event.methodArn.split("/").slice(0, 2).join("/");
  return {
    principalId: "lab-client",
    policyDocument: {
      Version: "2012-10-17",
      Statement: [{
        Action: "execute-api:Invoke",
        Effect: known ? "Allow" : "Deny",
        Resource: `${apiAndStage}/*`,
      }],
    },
  };
};
```
:::

::: rust
এটি `src/bin/dva-lab-authorizer.rs` নামে সেভ করুন:

```rust
use std::collections::HashMap;

use lambda_runtime::{Error, LambdaEvent, run, service_fn};
use serde::Deserialize;
use serde_json::{Value, json};
use sha2::{Digest, Sha256};

#[derive(Deserialize)]
#[serde(rename_all = "camelCase")]
struct Request {
    method_arn: String,
    headers: HashMap<String, String>,
}

async fn handler(event: LambdaEvent<Request>) -> Result<Value, Error> {
    let Request { method_arn, headers } = event.payload;
    let header = headers
        .iter()
        .find(|(name, _)| name.eq_ignore_ascii_case("authorization"))
        .map_or("", |(_, value)| value.as_str());
    let token = header.strip_prefix("Bearer ").unwrap_or(header);
    let known = format!("{:x}", Sha256::digest(token)) == std::env::var("TOKEN_HASH")?;
    let api_and_stage = method_arn.split('/').take(2).collect::<Vec<_>>().join("/");
    Ok(json!({
        "principalId": "lab-client",
        "policyDocument": {
            "Version": "2012-10-17",
            "Statement": [{
                "Action": "execute-api:Invoke",
                "Effect": if known { "Allow" } else { "Deny" },
                "Resource": format!("{api_and_stage}/*"),
            }],
        },
    }))
}

#[tokio::main]
async fn main() -> Result<(), Error> {
    run(service_fn(handler)).await
}
```
:::

- Header-এর নাম বড় বা ছোট হাতের অক্ষরে আসতে পারে, তাই code সেই পার্থক্য উপেক্ষা করে।
- Policy-টি **পুরো stage**-এর জন্য, শুধু যে path call হয়েছে তার জন্য নয়। API Gateway এটি 5 মিনিট cache করে এবং caller-এর পরের request-এও ব্যবহার করে, যা অন্য path-এ হতে পারে। একটি path-এর policy দিলে সেই request ভুল করে ফিরিয়ে দেওয়া হতো।

Authoriser-এর জন্য একটি role তৈরি করুন:

```bash
aws iam create-role --role-name dva-lab-authorizer-role \
  --assume-role-policy-document file://trust.json --query Role.Arn
```

Role-কে log লেখার permission দিন:

```bash
aws iam attach-role-policy --role-name dva-lab-authorizer-role \
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
```

Code package করুন:

```bash
./build.sh
```

নতুন role ready হওয়ার জন্য একটু অপেক্ষা করে function তৈরি করুন:

```bash
sleep 10
aws lambda create-function --function-name dva-lab-authorizer \
  --runtime "$RUNTIME" --architectures arm64 --handler authorizer.handler \
  --role "arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-authorizer-role" \
  --zip-file fileb://dist/dva-lab-authorizer.zip --timeout 5 --memory-size 256 \
  --environment "Variables={TOKEN_HASH=$TOKEN_HASH}" --query FunctionArn
```

Function active হওয়া পর্যন্ত অপেক্ষা করুন:

```bash
aws lambda wait function-active-v2 --function-name dva-lab-authorizer
```

### ধাপ 6.3: Route-গুলোতে যুক্ত করুন

API-তে authoriser যোগ করুন, আর এর ID `lab.env`-এ রাখুন:

```bash
AUTHORIZER_ID=$(aws apigateway create-authorizer --rest-api-id "$API_ID" \
  --name check-token --type REQUEST \
  --identity-source method.request.header.Authorization \
  --authorizer-uri "arn:aws:apigateway:${AWS_REGION}:lambda:path/2015-03-31/functions/arn:aws:lambda:${AWS_REGION}:${ACCOUNT_ID}:function:dva-lab-authorizer/invocations" \
  --query id --output text)
echo "export AUTHORIZER_ID=$AUTHORIZER_ID" >> lab.env
```

API-কে authoriser-এর function call করার permission দিন:

```bash
aws lambda add-permission --function-name dva-lab-authorizer \
  --statement-id allow-notes-api --action lambda:InvokeFunction \
  --principal apigateway.amazonaws.com \
  --source-arn "arn:aws:execute-api:${AWS_REGION}:${ACCOUNT_ID}:${API_ID}/authorizers/${AUTHORIZER_ID}" \
  --query Statement
```

এটি `require-token.sh` নামে সেভ করুন:

```bash
#!/bin/bash
aws apigateway update-method --rest-api-id "$API_ID" --resource-id "$1" \
  --http-method "$2" --query authorizationType --patch-operations \
  op=replace,path=/authorizationType,value=CUSTOM \
  op=replace,path=/authorizerId,value="$AUTHORIZER_ID"
```

নতুন ID load করুন, আর script-টি চালানোর permission দিন:

```bash
source lab.env
chmod +x require-token.sh
```

তিনটি route-এ token বাধ্যতামূলক করুন:

```bash
./require-token.sh "$NOTES_ID" POST
./require-token.sh "$NOTE_PATH_ID" GET
./require-token.sh "$NOTE_PATH_ID" PUT
```

API deploy করুন:

```bash
./deploy-api.sh
```

Token ছাড়া call করুন:

```bash
TOKEN="" ./call.sh GET "/notes/$NOTE_ID"
```

ভুল token দিয়ে call করুন:

```bash
TOKEN=wrong ./call.sh GET "/notes/$NOTE_ID"
```

সঠিক token দিয়ে call করুন:

```bash
./call.sh GET "/notes/$NOTE_ID"
```

**401**, **403** ও **200** দেখতে পাবেন:

- **401:** Identity source হিসেবে দেওয়া header-টি ছিল না। API Gateway authoriser না চালিয়েই উত্তর দিয়েছে।
- **403:** Authoriser চলেছে এবং `Deny` ফেরত দিয়েছে।

### ধাপ 6.4: শুধু AWS identity-কে delete করতে দিন

`add-route.sh` তৃতীয় মান হিসেবে authorisation type নেয়, তাই এই route শুরু থেকেই সুরক্ষিত:

```bash
./add-route.sh DELETE '/notes/{id}' AWS_IAM
```

API deploy করুন:

```bash
./deploy-api.sh
```

Caller-কে এখন AWS credentials দিয়ে request **sign** করতে হবে। এটি `signed-call.sh` নামে সেভ করুন:

```bash
#!/bin/bash
eval "$(aws configure export-credentials --format env)"
TOKEN="" ./call.sh "$@" \
  --aws-sigv4 "aws:amz:${AWS_REGION}:execute-api" \
  --user "${AWS_ACCESS_KEY_ID}:${AWS_SECRET_ACCESS_KEY}" \
  ${AWS_SESSION_TOKEN:+-H "x-amz-security-token: $AWS_SESSION_TOKEN"}
```

Script-টি চালানোর উপযোগী করুন:

```bash
chmod +x signed-call.sh
```

Delete করার জন্য একটি note তৈরি করুন:

```bash
./call.sh POST /notes -d '{"title": "Delete me"}' | tee old.txt
```

এর ID সেভ করুন। এটি কিছু দেখাবে না:

```bash
OLD_ID=$(sed -nE 's/.*"id": ?"([^"]+)".*/\1/p' old.txt)
```

Signature ছাড়া এটি delete করার চেষ্টা করুন:

```bash
TOKEN="" ./call.sh DELETE "/notes/$OLD_ID"
```

Signed request দিয়ে delete করুন:

```bash
./signed-call.sh DELETE "/notes/$OLD_ID"
```

একই signed request আবার পাঠান:

```bash
./signed-call.sh DELETE "/notes/$OLD_ID"
```

Sign না করা call 403 ও `Missing Authentication Token` পায়, আর এবার message-টি সঠিক। Sign করা call delete করা note-টি ফেরত দেয়, দ্বিতীয়বার sign করা call 404 দেয়।

### ধাপ 6.5: Live stage-এর কথা ভুলবেন না

এই পরিবর্তনগুলো শুধু `dev`-এ deploy করেছেন। `prod` এখনো পুরোনো snapshot চালাচ্ছে, যেখানে token লাগে না:

```bash
TOKEN="" STAGE=/prod ./call.sh GET "/notes/$NOTE_ID"
```

`prod`-এ deploy করুন:

```bash
./deploy-api.sh prod
```

একই call আবার করুন:

```bash
TOKEN="" STAGE=/prod ./call.sh GET "/notes/$NOTE_ID"
```

প্রথম call 200 ফেরত দেয়, দ্বিতীয়টি 401। নিরাপত্তার পরিবর্তন কোনো stage-কে সুরক্ষা দেয় কেবল সেখানে deploy করার পরেই।

- [ ] 401 ও 403 দেখেছেন এবং পার্থক্য বলতে পারেন
- [ ] শুধু sign করা request note delete করতে পারে

> **পরীক্ষার জন্য:** একই account-এ IAM caller-এর `Allow` লাগে নিজের policy **অথবা** API-র resource policy থেকে, যেকোনো একটিতে হলেই চলে। অন্য account থেকে হলে **দুটিতেই** লাগে।

## লেভেল 7: কতবার call করবে তা সীমিত করুন

**লক্ষ্য:** একজন client-কে quota-সহ key দেওয়া এবং একটি 429 দেখা।

**API key** বলে কোন client call করছে। **Usage plan** ঠিক করে সেই client কত দ্রুত ও কতবার call করতে পারবে।

> API key **নিরাপত্তার ব্যবস্থা নয়**। এটি সীমা ও billing-এর জন্য client-কে চেনায়। এজন্যই এই route-এ token এখনো লাগে।

### ধাপ 7.1: একটি key ও ছোট quota তৈরি করুন

`POST /notes`-এ key বাধ্যতামূলক করুন:

```bash
aws apigateway update-method --rest-api-id "$API_ID" --resource-id "$NOTES_ID" \
  --http-method POST --query apiKeyRequired \
  --patch-operations op=replace,path=/apiKeyRequired,value=true
```

API deploy করুন:

```bash
./deploy-api.sh
```

একটি key তৈরি করুন, আর এর value পড়ুন:

```bash
KEY_ID=$(aws apigateway create-api-key --name dva-lab-client --enabled \
  --query id --output text)
API_KEY=$(aws apigateway get-api-key --api-key "$KEY_ID" --include-value \
  --query value --output text)
```

ছোট quota দিয়ে একটি plan তৈরি করুন:

```bash
PLAN_ID=$(aws apigateway create-usage-plan --name dva-lab-free \
  --api-stages "apiId=${API_ID},stage=dev" \
  --throttle burstLimit=5,rateLimit=2 --quota limit=5,period=DAY \
  --query id --output text)
```

Key-টি plan-এ যোগ করুন:

```bash
aws apigateway create-usage-plan-key --usage-plan-id "$PLAN_ID" \
  --key-id "$KEY_ID" --key-type API_KEY --query type
```

Value-গুলো `lab.env`-এ রাখুন, আর key active হতে 1 মিনিট সময় দিন:

```bash
echo "export API_KEY=$API_KEY KEY_ID=$KEY_ID PLAN_ID=$PLAN_ID" >> lab.env
sleep 60
```

- `rateLimit` হলো প্রতি সেকেন্ডে নিয়মিত request-এর সংখ্যা। `burstLimit` হলো একসঙ্গে কতগুলো আসতে পারে।
- `quota` হলো প্রতি দিন, সপ্তাহ বা মাসের মোট সংখ্যা।

### ধাপ 7.2: Quota শেষ করুন

Key ছাড়া call করুন:

```bash
./call.sh POST /notes -d '{"title": "No key"}'
```

Key load করুন, তারপর 8টি note পাঠান:

```bash
source lab.env
for i in 1 2 3 4 5 6 7 8; do
  ./call.sh POST /notes -d "{\"title\": \"Note $i\"}" | tail -n 1
done
```

Key ছাড়া 403 ও `Forbidden` পাবেন। Key দিলে প্রায় পাঁচটি call 201 ফেরত দেয়, তারপর **429** দেখবেন। নতুন key 403 দিলে আরও এক মিনিট অপেক্ষা করুন। সীমাগুলো best-effort ভিত্তিতে কার্যকর হয়, তাই কয়েকটি বাড়তি call পার হয়ে যেতে পারে।

এবার client-কে বড় plan দিন এবং পুরো stage-এর জন্য একটি সীমা ঠিক করুন:

Client-এর quota বাড়িয়ে দিনে 1,000 করুন:

```bash
aws apigateway update-usage-plan --usage-plan-id "$PLAN_ID" --query quota \
  --patch-operations op=replace,path=/quota/limit,value=1000
```

Stage-এর limit ঠিক করুন:

```bash
aws apigateway update-stage --rest-api-id "$API_ID" --stage-name dev \
  --query "methodSettings" --patch-operations \
  'op=replace,path=/*/*/throttling/rateLimit,value=20' \
  'op=replace,path=/*/*/throttling/burstLimit,value=10'
```

1 মিনিট অপেক্ষা করুন, তারপর আবার চেষ্টা করুন:

```bash
sleep 60
./call.sh POST /notes -d '{"title": "Back in business"}'
```

- [ ] Quota শেষ করেছেন, 429 দেখেছেন এবং সীমা বাড়িয়েছেন

> **পরীক্ষার জন্য:** 429 পেলে client-এর উচিত অপেক্ষা করে **exponential backoff and jitter**-সহ আবার চেষ্টা করা। "Different limits for each customer" মানে API key ও usage plan, যা শুধু REST API-তে আছে।

## লেভেল 8: Function ছাড়াই সময়সাপেক্ষ কাজ নিন

**লক্ষ্য:** Request সরাসরি একটি queue-এ রাখা এবং সঙ্গে সঙ্গে উত্তর দেওয়া।

অনেক note import করতে 29 সেকেন্ডের integration timeout-এর বেশি লাগতে পারে। তাই কাজটি গ্রহণ করুন, **202 Accepted** উত্তর দিন, আর কাজ পরে করুন। API Gateway নিজেই SQS-কে call করতে পারে, মাঝে কোনো function লাগে না।

```flow
Client `POST /imports` পাঠায়
API Gateway যাচাই করে **queue**-এ রাখে
Client সঙ্গে সঙ্গে 202 পায়
**Importer** function queue পড়ে note-গুলো সেভ করে
```

### ধাপ 8.1: Queue তৈরি করুন

আগে dead-letter queue তৈরি করুন:

```bash
aws sqs create-queue --queue-name dva-lab-imports-dlq
```

মূল queue-এর settings লিখুন:

```bash
cat > imports-queue.json <<EOF
{
  "VisibilityTimeout": "60",
  "RedrivePolicy": "{\"deadLetterTargetArn\":\"arn:aws:sqs:${AWS_REGION}:${ACCOUNT_ID}:dva-lab-imports-dlq\",\"maxReceiveCount\":\"3\"}"
}
EOF
```

মূল queue তৈরি করুন:

```bash
aws sqs create-queue --queue-name dva-lab-imports \
  --attributes file://imports-queue.json
```

কোনো message তিনবার fail করলে সেটি dead-letter queue `dva-lab-imports-dlq`-এ চলে যায়।

### ধাপ 8.2: API Gateway-কে message পাঠাতে দিন

API Gateway-র নিজের একটি role লাগবে। এটি `gateway-trust.json` নামে সেভ করুন:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": { "Service": "apigateway.amazonaws.com" },
      "Action": "sts:AssumeRole"
    }
  ]
}
```

শুধু এই queue-তে message পাঠানোর permission দিয়ে একটি policy লিখুন:

```bash
cat > send-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "sqs:SendMessage",
      "Resource": "arn:aws:sqs:${AWS_REGION}:${ACCOUNT_ID}:dva-lab-imports"
    }
  ]
}
EOF
```

API Gateway-র জন্য একটি role তৈরি করুন:

```bash
aws iam create-role --role-name dva-lab-gateway-role \
  --assume-role-policy-document file://gateway-trust.json --query Role.Arn
```

Policy-টি এতে যোগ করুন:

```bash
aws iam put-role-policy --role-name dva-lab-gateway-role \
  --policy-name send-imports --policy-document file://send-policy.json
```

### ধাপ 8.3: Route যোগ করুন

এটি `import-model.json` নামে সেভ করুন:

```json
{
  "$schema": "http://json-schema.org/draft-04/schema#",
  "title": "Import",
  "type": "object",
  "required": ["notes"],
  "properties": {
    "notes": {
      "type": "array",
      "minItems": 1,
      "maxItems": 25,
      "items": {
        "type": "object",
        "required": ["title"],
        "properties": {
          "title": { "type": "string", "minLength": 1, "maxLength": 100 },
          "content": { "type": "string", "maxLength": 5000 }
        }
      }
    }
  }
}
```

`/imports` path তৈরি করুন:

```bash
IMPORTS_ID=$(aws apigateway create-resource --rest-api-id "$API_ID" \
  --parent-id "$ROOT_ID" --path-part imports --query id --output text)
```

Model তৈরি করুন:

```bash
aws apigateway create-model --rest-api-id "$API_ID" --name Import \
  --content-type application/json --schema file://import-model.json --query name
```

Authoriser ও validator সহ `POST` method যোগ করুন:

```bash
aws apigateway put-method --rest-api-id "$API_ID" --resource-id "$IMPORTS_ID" \
  --http-method POST --authorization-type CUSTOM --authorizer-id "$AUTHORIZER_ID" \
  --request-validator-id "$VALIDATOR_ID" \
  --request-models application/json=Import --query httpMethod
```

Integration-এর settings লিখুন:

```bash
cat > import-integration.json <<EOF
{
  "restApiId": "$API_ID",
  "resourceId": "$IMPORTS_ID",
  "httpMethod": "POST",
  "type": "AWS",
  "integrationHttpMethod": "POST",
  "uri": "arn:aws:apigateway:${AWS_REGION}:sqs:path/${ACCOUNT_ID}/dva-lab-imports",
  "credentials": "arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-gateway-role",
  "passthroughBehavior": "NEVER",
  "requestParameters": {
    "integration.request.header.Content-Type": "'application/x-www-form-urlencoded'"
  },
  "requestTemplates": {
    "application/json": "Action=SendMessage&MessageBody=\$util.urlEncode(\$input.body)"
  }
}
EOF
```

Integration তৈরি করুন:

```bash
aws apigateway put-integration --cli-input-json file://import-integration.json \
  --query type
```

এটি একটি **non-proxy** integration (`AWS`, `AWS_PROXY` নয়), তাই কী পাঠানো হবে তা আপনি ঠিক করেন:

- **Mapping template** client-এর JSON-কে SQS যে form চায় তাতে বদলায়। `$input.body` হলো body, আর `$util.urlEncode` সেটিকে form-এ রাখার উপযোগী করে।
- `NEVER` থাকায় template নেই এমন content type 415 দিয়ে ফিরিয়ে দেওয়া হয়।
- `credentials` হলো সেই role, যা দিয়ে API Gateway SQS-কে call করে।

কী ফেরত যাবে, সেটিও আপনি ঠিক করেন। এটি `accepted.json` নামে সেভ করুন:

```json
{
  "application/json": "{\"status\": \"accepted\", \"importId\": \"$context.requestId\"}"
}
```

Status code 202 ফেরত দিতে দিন:

```bash
aws apigateway put-method-response --rest-api-id "$API_ID" \
  --resource-id "$IMPORTS_ID" --http-method POST --status-code 202
```

SQS message গ্রহণ করলে আপনার answer পাঠাতে বলুন:

```bash
aws apigateway put-integration-response --rest-api-id "$API_ID" \
  --resource-id "$IMPORTS_ID" --http-method POST --status-code 202 \
  --selection-pattern '2\d{2}' --response-templates file://accepted.json
```

Pattern-টি গুরুত্বপূর্ণ। SQS-এর 2xx উত্তরই কেবল 202 হয়। এটি না থাকলে failed `SendMessage`-ও সফল বলে মনে হতো।

### ধাপ 8.4: Importer লিখুন

::: python
এটি `worker.py` নামে সেভ করুন:

```python
import json

import notes


def handler(event, context):
    for record in event["Records"]:
        for number, note in enumerate(json.loads(record["body"])["notes"]):
            saved = notes.save(f"{record['messageId']}-{number}", note)
            print("imported", saved["id"])
```
:::

::: node
এটি `worker.mjs` নামে সেভ করুন:

```javascript
import { save } from "./notes.mjs";

export const handler = async (event) => {
  for (const { messageId, body } of event.Records) {
    for (const [number, note] of JSON.parse(body).notes.entries()) {
      const saved = await save(`${messageId}-${number}`, note);
      console.log("imported", saved.id);
    }
  }
};
```
:::

::: rust
এটি `src/bin/dva-lab-importer.rs` নামে সেভ করুন:

```rust
use aws_config::BehaviorVersion;
use aws_sdk_dynamodb::Client;
use dva_api_lab::notes::{self, Draft};
use lambda_runtime::{Error, LambdaEvent, run, service_fn};
use serde::Deserialize;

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

#[derive(Deserialize)]
struct Import {
    notes: Vec<Draft>,
}

async fn handler(client: &Client, event: LambdaEvent<Batch>) -> Result<(), Error> {
    for record in event.payload.records {
        let import: Import = serde_json::from_str(&record.body)?;
        for (number, draft) in import.notes.into_iter().enumerate() {
            let id = format!("{}-{number}", record.message_id);
            notes::save(client, &id, draft, false).await?;
            println!("imported {id}");
        }
    }
    Ok(())
}

#[tokio::main]
async fn main() -> Result<(), Error> {
    let client = Client::new(&aws_config::load_defaults(BehaviorVersion::latest()).await);
    run(service_fn(|event| handler(&client, event))).await
}
```
:::

SQS একই message একাধিকবার দিতে পারে। প্রতিটি note-এর ID তৈরি হয় message ID ও তার অবস্থান থেকে, তাই আবার এলে একই note-গুলোই আবার লেখা হয়, duplicate তৈরি হয় না।

Importer-এর জন্য একটি role তৈরি করুন:

```bash
aws iam create-role --role-name dva-lab-importer-role \
  --assume-role-policy-document file://trust.json --query Role.Arn
```

Role-কে queue থেকে পড়া ও log লেখার permission দিন:

```bash
aws iam attach-role-policy --role-name dva-lab-importer-role \
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaSQSQueueExecutionRole
```

Note save করার permission দিয়ে একটি policy লিখুন:

```bash
cat > import-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "dynamodb:PutItem",
      "Resource": "arn:aws:dynamodb:${AWS_REGION}:${ACCOUNT_ID}:table/dva-lab-notes"
    }
  ]
}
EOF
```

Policy-টি role-এ যোগ করুন:

```bash
aws iam put-role-policy --role-name dva-lab-importer-role \
  --policy-name save-notes --policy-document file://import-policy.json
```

Code package করুন:

```bash
./build.sh
```

নতুন role ready হওয়ার জন্য একটু অপেক্ষা করে function তৈরি করুন:

```bash
sleep 10
aws lambda create-function --function-name dva-lab-importer \
  --runtime "$RUNTIME" --architectures arm64 --handler worker.handler \
  --role "arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-importer-role" \
  --zip-file fileb://dist/dva-lab-importer.zip --timeout 10 --memory-size 256 \
  --environment "Variables={TABLE_NAME=dva-lab-notes}" --query FunctionArn
```

Function active হওয়া পর্যন্ত অপেক্ষা করুন:

```bash
aws lambda wait function-active-v2 --function-name dva-lab-importer
```

Queue-টিকে function-এর সঙ্গে যুক্ত করুন:

```bash
aws lambda create-event-source-mapping --function-name dva-lab-importer \
  --event-source-arn "arn:aws:sqs:${AWS_REGION}:${ACCOUNT_ID}:dva-lab-imports" \
  --batch-size 1 --query State
```

`--batch-size 1` দিলে function একবারে একটি import পায়, তাই একটি খারাপ import অন্যটিকে আটকাতে পারে না।

### ধাপ 8.5: একটি import পাঠান

API deploy করুন:

```bash
./deploy-api.sh
```

দুটি note সহ একটি import পাঠান:

```bash
./call.sh POST /imports \
  -d '{"notes": [{"title": "Imported one"}, {"title": "Imported two"}]}'
```

একটি খালি import পাঠান:

```bash
./call.sh POST /imports -d '{"notes": []}'
```

JSON-এর বদলে plain text পাঠান:

```bash
./call.sh POST /imports -H "Content-Type: text/plain" -d 'hello'
```

30 সেকেন্ড অপেক্ষা করুন, তারপর table-এ দেখুন:

```bash
sleep 30
aws dynamodb scan --table-name dva-lab-notes --output text \
  --filter-expression "begins_with(title, :start)" \
  --expression-attribute-values '{":start": {"S": "Imported"}}' \
  --query "Items[].title.S"
```

প্রথম call সঙ্গে সঙ্গে 202 ফেরত দেয়, আর কয়েক সেকেন্ড পরে দুটি note-ই table-এ দেখা যায়। খালি import 400 ফেরত দেয়।

- [ ] Client 202 পেয়েছে, note-গুলো পরে এসেছে
- [ ] এই route-এ কেন function নেই, ব্যাখ্যা করতে পারেন

> **পরীক্ষার জন্য:** যে কাজে integration timeout-এর বেশি সময় লাগে, তার জন্য Lambda timeout বাড়াবেন না। 202 ফেরত দিন এবং SQS বা Step Functions দিয়ে কাজটি করুন।

## লেভেল 9: Web page থেকে call করুন

**লক্ষ্য:** একটি CORS error ঘটানো এবং পুরোটা ঠিক করা।

Browser একটি page-কে তার নিজের site অবাধে call করতে দেয়। **ভিন্ন origin**-এ (অন্য domain, port বা protocol) call করতে সেই server-এর permission লাগে, যা CORS header দিয়ে দেওয়া হয়। `curl`-এর মতো tool এটি যাচাই করে না, তাই API terminal-এ চললেও page-এ fail করতে পারে।

### ধাপ 9.1: একটি ছোট page বানান

এটি `page.html` নামে সেভ করুন:

```html
<!DOCTYPE html>
<html lang="en">
<meta charset="utf-8">
<title>Notes</title>
<h1>Add a note</h1>
<form>
  <p><label>Stage address <input name="url" size="70" required></label></p>
  <p><label>Token <input name="token" type="password" required></label></p>
  <p><label>API key <input name="key" type="password" required></label></p>
  <p><label>Title <input name="title"></label></p>
  <button>Save</button>
</form>
<pre></pre>
<script>
  const form = document.querySelector("form");
  const result = document.querySelector("pre");
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const { url, token, key, title } = Object.fromEntries(new FormData(form));
    try {
      const response = await fetch(`${url}/notes`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
          "x-api-key": key,
        },
        body: JSON.stringify({ title }),
      });
      result.textContent = `${response.status} ${await response.text()}`;
    } catch (error) {
      result.textContent = `The browser blocked the call: ${error.message}`;
    }
  });
</script>
</html>
```

Page-টি কখনো token জমা রাখে না, আর আপনিও page-এর code-এ কখনো token লিখবেন না: প্রত্যেক visitor সেটি পড়তে পারত।

একই folder-এ **দ্বিতীয় একটি terminal** খুলুন এবং port 8000-এ যেকোনো ছোট web server চালু করুন। যেমন `python3 -m http.server 8000 --bind 127.0.0.1`, বা `npx http-server -p 8000 -a 127.0.0.1`। তারপর `http://localhost:8000/page.html` খুলুন। Page-এ যে তিনটি মান বসাতে হবে, এই command সেগুলো দেখায়:

```bash
echo "${API_URL}/dev"
echo "$TOKEN"
echo "$API_KEY"
```

**Save** চাপুন। Page বলবে browser call-টি আটকে দিয়েছে, আর developer tools-এ (F12) CORS-এর উল্লেখ দেখবেন।

### ধাপ 9.2: Browser যা দেখে তা দেখুন

এমন call-এর আগে browser `OPTIONS` method দিয়ে একটি **preflight** request পাঠায়। নিজেই একটি পাঠান:

```bash
TOKEN="" API_KEY="" ./call.sh OPTIONS /notes -i \
  -H "Origin: http://localhost:8000" \
  -H "Access-Control-Request-Method: POST"
```

এটি 403 ফেরত দেয়, কারণ কোনো `OPTIONS` method নেই।

### ধাপ 9.3: Preflight-এর উত্তর দিন

এখানে mock integration সবচেয়ে মানানসই, কারণ কোনো code চালাতে হয় না। এটি `add-cors.sh` নামে সেভ করুন:

```bash
#!/bin/bash
set -e
aws apigateway put-method --rest-api-id "$API_ID" --resource-id "$1" \
  --http-method OPTIONS --authorization-type NONE --query httpMethod
aws apigateway put-integration --rest-api-id "$API_ID" --resource-id "$1" \
  --http-method OPTIONS --type MOCK --query type \
  --request-templates '{"application/json": "{\"statusCode\": 200}"}'
aws apigateway put-method-response --rest-api-id "$API_ID" --resource-id "$1" \
  --http-method OPTIONS --status-code 200 --query statusCode --response-parameters \
  '{"method.response.header.Access-Control-Allow-Origin": false,
    "method.response.header.Access-Control-Allow-Methods": false,
    "method.response.header.Access-Control-Allow-Headers": false}'
aws apigateway put-integration-response --rest-api-id "$API_ID" --resource-id "$1" \
  --http-method OPTIONS --status-code 200 --query statusCode \
  --response-parameters file://cors-headers.json
```

এটি `cors-headers.json` নামে সেভ করুন:

```json
{
  "method.response.header.Access-Control-Allow-Origin": "'http://localhost:8000'",
  "method.response.header.Access-Control-Allow-Methods": "'GET,POST,PUT,OPTIONS'",
  "method.response.header.Access-Control-Allow-Headers": "'Content-Type,Authorization,X-Api-Key'"
}
```

Preflight-এ **কোনো authorisation রাখা যাবে না**, কারণ browser এর সঙ্গে কখনো token পাঠায় না। মানের ভেতরের single quote মানে সেটি নির্দিষ্ট text।

এটি দুটি path-এই যোগ করুন:

```bash
chmod +x add-cors.sh
./add-cors.sh "$NOTES_ID"
./add-cors.sh "$NOTE_PATH_ID"
```

API deploy করুন:

```bash
./deploy-api.sh
```

আবার **Save** চাপুন। এখনো আটকে আছে, কিন্তু table দেখুন: note-টি **সেভ হয়েছে**। Preflight পার হয়েছে, call-ও চলেছে, কিন্তু উত্তরে CORS header ছিল না, তাই browser সেটি page-এর কাছ থেকে লুকিয়েছে।

### ধাপ 9.4: প্রতিটি উত্তরে header যোগ করুন

Proxy integration-এ আসল উত্তরে header দেওয়া function-এর কাজ। `ALLOWED_ORIGIN` সেট করা থাকলে লেভেল 3-এর code সেটি যোগ করে:

```bash
aws lambda update-function-configuration --function-name dva-lab-notes \
  --environment "Variables={TABLE_NAME=dva-lab-notes,ALLOWED_ORIGIN=http://localhost:8000}" \
  --query Environment
```

Update শেষ হওয়া পর্যন্ত অপেক্ষা করুন:

```bash
aws lambda wait function-updated-v2 --function-name dva-lab-notes
```

API Gateway-র নিজের error কখনো function পর্যন্ত যায় না, তাই সেগুলোতেও header লাগবে। নইলে আসল সমস্যা 401 বা 429 হলেও page CORS error দেখবে:

```bash
for type in DEFAULT_4XX DEFAULT_5XX; do
  aws apigateway put-gateway-response --rest-api-id "$API_ID" \
    --response-type "$type" --query responseType --response-parameters \
    "{\"gatewayresponse.header.Access-Control-Allow-Origin\": \"'http://localhost:8000'\"}"
done
```

Body ভুল হলে যে answer যায়, তাতেও এটি যোগ করুন:

```bash
aws apigateway put-gateway-response --rest-api-id "$API_ID" \
  --response-type BAD_REQUEST_BODY --status-code 400 --query responseType \
  --response-templates file://bad-body.json --response-parameters \
  "{\"gatewayresponse.header.Access-Control-Allow-Origin\": \"'http://localhost:8000'\"}"
```

API deploy করুন:

```bash
./deploy-api.sh
```

একটি সঠিক note পাঠান:

```bash
./call.sh POST /notes -i -d '{"title": "From the terminal"}' | grep -iE '^(access-control|HTTP)'
```

Token ছাড়া একটি পাঠান:

```bash
TOKEN="" ./call.sh POST /notes -i -d '{"title": "x"}' | grep -iE '^(access-control|HTTP)'
```

Title ছাড়া একটি পাঠান:

```bash
./call.sh POST /notes -i -d '{}' | grep -iE '^(access-control|HTTP)'
```

`BAD_REQUEST_BODY`-এর নিজস্ব response আছে লেভেল 4 থেকে, আর সেটি `DEFAULT_4XX` থেকে কিছু নেয় না। তিনটি call-এই এখন header দেখা যাওয়ার কথা। Page-এ আরেকবার **Save** চাপুন, তারপর খালি title দিয়ে চেষ্টা করুন। প্রথমে 201, তারপর পড়া যায় এমন একটি 400 দেখবেন। Ctrl+C দিয়ে web server থামান।

- [ ] Page থেকে note সেভ করা যায়
- [ ] Page error message-ও পড়তে পারে

> **পরীক্ষার জন্য:** "works in curl, fails in the browser" মানে CORS। REST API ও proxy integration-এ আসল উত্তরে header দেয় **function**। HTTP API-তে একটি setting থেকেই API Gateway সেটি যোগ করে।

## লেভেল 10: কাজ করতে দেখুন

**লক্ষ্য:** কোন request fail করছে, আর ধীর অংশটি API নাকি backend, তা খুঁজে বের করা।

### ধাপ 10.1: API Gateway-কে log লিখতে দিন

একটি Region-এর সব API একটিই role ব্যবহার করে, তাই আগে দেখুন আপনার account-এ সেটি আছে কি না:

```bash
LOG_ROLE=$(aws apigateway get-account --query cloudwatchRoleArn --output text)
echo "$LOG_ROLE"
```

`None` মানে নেই। পরের command কেবল তখনই সেটি তৈরি করে এবং তা লিখে রাখে, যাতে cleanup-এর সময় অন্য কিছুর দরকারি role delete হয়ে না যায়:

```bash
if [ "$LOG_ROLE" = "None" ]; then
  aws iam create-role --role-name dva-lab-gateway-logs \
    --assume-role-policy-document file://gateway-trust.json --query Role.Arn
  aws iam attach-role-policy --role-name dva-lab-gateway-logs --policy-arn \
    arn:aws:iam::aws:policy/service-role/AmazonAPIGatewayPushToCloudWatchLogs
  sleep 15
  aws apigateway update-account --patch-operations \
    "op=replace,path=/cloudwatchRoleArn,value=arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-gateway-logs"
  echo "export MADE_LOG_ROLE=yes" >> lab.env
fi
```

### ধাপ 10.2: Access log চালু করুন

**Access log**-এ প্রতিটি request-এর জন্য একটি লাইন থাকে, আপনার বেছে নেওয়া field-সহ। **Execution log** API Gateway-র ভেতরের প্রতিটি ধাপ বর্ণনা করে, যা error খুঁজতে কাজে লাগে। এটি access log, শুধু error-এর জন্য execution log এবং X-Ray tracing চালু করে:

একটি log group তৈরি করুন:

```bash
aws logs create-log-group --log-group-name dva-lab-api-access
```

Log 7 দিন রাখতে বলুন:

```bash
aws logs put-retention-policy --log-group-name dva-lab-api-access --retention-in-days 7
```

Stage-এর log settings লিখুন:

```bash
cat > logging.json <<EOF
[
  {
    "op": "replace",
    "path": "/accessLogSettings/destinationArn",
    "value": "arn:aws:logs:${AWS_REGION}:${ACCOUNT_ID}:log-group:dva-lab-api-access"
  },
  {
    "op": "replace",
    "path": "/accessLogSettings/format",
    "value": "{\"requestId\":\"\$context.requestId\",\"route\":\"\$context.httpMethod \$context.resourcePath\",\"status\":\"\$context.status\",\"total\":\"\$context.responseLatency\",\"backend\":\"\$context.integrationLatency\",\"error\":\"\$context.error.message\"}"
  },
  { "op": "replace", "path": "/*/*/logging/loglevel", "value": "ERROR" },
  { "op": "replace", "path": "/tracingEnabled", "value": "true" }
]
EOF
```

Settings-গুলো `dev`-এ বসান, আর 1 মিনিট অপেক্ষা করুন:

```bash
aws apigateway update-stage --rest-api-id "$API_ID" --stage-name dev \
  --patch-operations file://logging.json --query accessLogSettings.destinationArn
sleep 60
```

`Authorization` header বা পুরো request body কখনো log করবেন না, এতে গোপন ও ব্যক্তিগত তথ্য থাকতে পারে।

### ধাপ 10.3: Log-কে প্রশ্ন করুন

আপনার note-টি 3 বার পড়ুন:

```bash
for i in 1 2 3; do ./call.sh GET "/notes/$NOTE_ID" | tail -n 1; done
```

এমন একটি note চান যা নেই:

```bash
./call.sh GET /notes/no-such-note
```

Token ছাড়া call করুন:

```bash
TOKEN="" ./call.sh GET "/notes/$NOTE_ID"
```

এটি `query.txt` নামে সেভ করুন:

```sql
filter ispresent(route)
| stats count() as requests, avg(`total`) as totalMs, avg(backend) as backendMs by route, status
```

এই query-র ভাষায় `total` একটি সংরক্ষিত শব্দ, তাই এতে backtick লাগে। না দিলে গড়টি খালি আসে।

Log আসার জন্য 1 মিনিট অপেক্ষা করুন, তারপর query শুরু করুন:

```bash
sleep 60
QUERY_ID=$(aws logs start-query --log-group-name dva-lab-api-access \
  --start-time $(($(date +%s) - 1800)) --end-time $(date +%s) \
  --query-string file://query.txt --query queryId --output text)
```

Query-কে কয়েক সেকেন্ড সময় দিন, তারপর result পড়ুন:

```bash
sleep 5
aws logs get-query-results --query-id "$QUERY_ID" --query results --output text
```

`GET /notes/{id}`-এর জন্য তিনটি দল দেখতে পাবেন: 200, 404 ও 401। 401-এর কোনো backend সময় নেই, কারণ API Gateway একাই তার উত্তর দিয়েছে।

- **total** হলো request পাওয়া থেকে উত্তর দেওয়া পর্যন্ত সময় (`responseLatency`)।
- **backend** হলো তার যে অংশ integration-এর অপেক্ষায় গেছে (`integrationLatency`)।
- দুটিই বেশি হলে function দেখুন। শুধু total বেশি হলে API Gateway দেখুন, যেমন ধীর authoriser।

### ধাপ 10.4: Alarm দিন

Alarm তৈরি করুন:

```bash
aws cloudwatch put-metric-alarm --alarm-name dva-lab-api-errors \
  --namespace AWS/ApiGateway --metric-name 5XXError \
  --dimensions Name=ApiName,Value=dva-lab-notes Name=Stage,Value=dev \
  --statistic Sum --period 60 --evaluation-periods 1 \
  --threshold 1 --comparison-operator GreaterThanOrEqualToThreshold \
  --treat-missing-data notBreaching
```

Alarm-টি তৈরি হয়েছে কি না দেখুন:

```bash
aws cloudwatch describe-alarms --alarm-names dva-lab-api-errors \
  --query "MetricAlarms[0].MetricName" --output text
```

এটি আপনার দিকের error-এর ওপর নজর রাখে। 4xx error-এর alarm ঘন ঘন বাজে, কারণ সেগুলো caller-দের ভুল। আসল alarm SNS topic দিয়ে কাউকে জানাতও।

### Caching কি চালু করবেন?

REST API-র stage উত্তর জমা রেখে backend call না করেই সেটি ফেরত দিতে পারে।

| | মান |
| --- | --- |
| Default-এ যে method cache হয় | শুধু `GET` |
| Default time to live | 300 সেকেন্ড |
| সর্বোচ্চ time to live | 3,600 সেকেন্ড; 0 দিলে caching বন্ধ |
| খরচ | প্রতি ঘণ্টায়, আপনার বেছে নেওয়া cache-এর আকার অনুযায়ী |

যে data অনেকে পড়ে কিন্তু কম বদলায়, তার জন্য এটি উপযোগী। উত্তর কোনো header বা query string-এর ওপর নির্ভর করলে সেটি **cache key**-তে যোগ করুন, নইলে একজন user আরেকজনের উত্তর দেখতে পারে। প্রতি ঘণ্টার চার্জের কারণে এই ল্যাবে এটি ব্যবহার করা হয়নি।

- [ ] আপনার query সফল call, না-থাকা note ও না-থাকা token আলাদা করেছে

> **পরীক্ষার জন্য:** API Gateway নাকি backend ধীর, তা বুঝতে `Latency` ও `IntegrationLatency` metric তুলনা করুন।

## লেভেল 11: একই function, HTTP API-র পেছনে

**লক্ষ্য:** সহজ ও সস্তা ধরনের API বানানো, এবং কখন সেটি বেছে নেবেন তা জানা।

### ধাপ 11.1: তৈরি করুন

API তৈরি করুন, আর এর ID `lab.env`-এ রাখুন:

```bash
HTTP_API_ID=$(aws apigatewayv2 create-api --name dva-lab-http \
  --protocol-type HTTP --query ApiId --output text \
  --cors-configuration AllowOrigins=http://localhost:8000,AllowMethods=GET,AllowHeaders=authorization)
echo "export HTTP_API_ID=$HTTP_API_ID" >> lab.env
```

Function-এর `dev` alias-এর সঙ্গে একটি integration তৈরি করুন:

```bash
FUNCTION_ARN="arn:aws:lambda:${AWS_REGION}:${ACCOUNT_ID}:function:dva-lab-notes:dev"
INTEGRATION_ID=$(aws apigatewayv2 create-integration --api-id "$HTTP_API_ID" \
  --integration-type AWS_PROXY --integration-uri "$FUNCTION_ARN" \
  --payload-format-version 1.0 --query IntegrationId --output text)
```

এমন একটি route যোগ করুন যা শুধু AWS identity call করতে পারে:

```bash
aws apigatewayv2 create-route --api-id "$HTTP_API_ID" \
  --route-key 'GET /notes/{id}' --authorization-type AWS_IAM \
  --target "integrations/$INTEGRATION_ID" --query RouteKey
```

এমন একটি stage তৈরি করুন যা প্রতিটি পরিবর্তন নিজেই deploy করে:

```bash
aws apigatewayv2 create-stage --api-id "$HTTP_API_ID" \
  --stage-name '$default' --auto-deploy --query StageName
```

এই API-কে function call করার permission দিন:

```bash
aws lambda add-permission --function-name dva-lab-notes --qualifier dev \
  --statement-id allow-http-api --action lambda:InvokeFunction \
  --principal apigateway.amazonaws.com \
  --source-arn "arn:aws:execute-api:${AWS_REGION}:${ACCOUNT_ID}:${HTTP_API_ID}/*/*/notes*" \
  --query Statement
sleep 5
```

- একটি **route**-এ method ও path একসঙ্গে থাকে। CORS একটিই setting।
- `--auto-deploy` পরিবর্তনগুলো নিজে থেকেই live করে। `$default` stage-এর নাম address-এ থাকে না।
- HTTP API-তে **resource policy নেই**, তাই আপনার address যাচাই এখানে নেই। Route-টি তৈরির মুহূর্ত থেকেই IAM চায়।
- Event-এর দুটি format আছে। `1.0`-এর গঠন REST API-র মতোই, তাই আপনার function অপরিবর্তিত চলে। নতুন project-এ সাধারণত `2.0` নেওয়া হয়, যা সহজ কিন্তু নামগুলো আলাদা, যেমন `requestContext.http.method`।

### ধাপ 11.2: Call করুন

নতুন API-র address সেভ করুন। এটি কিছু দেখাবে না:

```bash
HTTP_URL="https://${HTTP_API_ID}.execute-api.${AWS_REGION}.amazonaws.com"
```

Signature ছাড়া call করুন:

```bash
API_URL="$HTTP_URL" STAGE="" TOKEN="" ./call.sh GET "/notes/$NOTE_ID"
```

Signature সহ call করুন:

```bash
API_URL="$HTTP_URL" STAGE="" ./signed-call.sh GET "/notes/$NOTE_ID"
```

প্রথমে 403, তারপর একই note-সহ 200 দেখতে পাবেন।

### কোনটি বেছে নেবেন?

| আপনার দরকার | REST API | HTTP API |
| --- | --- | --- |
| সাধারণ proxy-র জন্য সবচেয়ে কম দাম | না | হ্যাঁ |
| Automatic deployment | না | হ্যাঁ |
| Lambda, IAM ও JWT authoriser | হ্যাঁ | হ্যাঁ |
| API key, usage plan ও client অনুযায়ী সীমা | হ্যাঁ | না |
| Request validation ও body mapping template | হ্যাঁ | না |
| Caching, canary release ও নিজস্ব gateway response | হ্যাঁ | না |
| Resource policy, AWS WAF ও private endpoint | হ্যাঁ | না |

Chat বা live dashboard-এর মতো দুই দিকের message-এর জন্য তৃতীয় একটি ধরন আছে: **WebSocket API**।

### আপনার নিজের domain name

Customer-রা লম্বা AWS ঠিকানা নয়, `api.example.com` call করবেন। এর জন্য API Gateway-র লাগে একটি **custom domain name**, আর AWS Certificate Manager (ACM)-এর একটি বিনামূল্যের certificate:

| Endpoint | Certificate কোথায় থাকতে হবে |
| --- | --- |
| Regional | API-র **একই Region**-এ |
| Edge-optimised | **`us-east-1`**-এ, কারণ CloudFront এটি ব্যবহার করে |

এরপর একটি **base path mapping** `/notes`-এর মতো path-কে একটি API ও stage-এর সঙ্গে জুড়ে দেয়। **Private** API internet-এ থাকেই না: client-রা interface VPC endpoint দিয়ে পৌঁছায়, আর এর resource policy-তে তাদের permission থাকতে হয়।

- [ ] একই function দুটি API দিয়েই উত্তর দিয়েছে

> **পরীক্ষার জন্য:** "lowest cost, simple proxy to Lambda" মানে HTTP API। প্রশ্নে এমন feature থাকলে যা শুধু REST কলামে আছে, REST API বেছে নিন।

## লেভেল 12: AWS SAM দিয়ে আবার তৈরি করুন

**লক্ষ্য:** একটি file-এ API-র বর্ণনা দেওয়া এবং একটি command-এ সেটি তৈরি করা।

### ধাপ 12.1: Template লিখুন

এটি সব ভাষায় চলে, কারণ আপনি আগে থেকেই যে zip file বানাচ্ছেন এটি সেগুলোই ব্যবহার করে। এটি `template.yaml` নামে সেভ করুন:

```yaml
AWSTemplateFormatVersion: "2010-09-09"
Transform: AWS::Serverless-2016-10-31
Description: Notes API from the DVA-C03 API Gateway lab

Parameters:
  Runtime:
    Type: String
  AllowedIp:
    Type: String
  TokenHash:
    Type: String
    NoEcho: true

Globals:
  Function:
    Runtime: !Ref Runtime
    Architectures:
      - arm64
    MemorySize: 256
    Timeout: 10

Resources:
  NotesApi:
    Type: AWS::Serverless::Api
    Properties:
      StageName: live
      EndpointConfiguration:
        Type: REGIONAL
      TracingEnabled: true
      Cors:
        AllowOrigin: "'http://localhost:8000'"
        AllowMethods: "'GET,POST,PUT,OPTIONS'"
        AllowHeaders: "'Content-Type,Authorization'"
      Auth:
        DefaultAuthorizer: TokenAuthorizer
        AddDefaultAuthorizerToCorsPreflight: false
        Authorizers:
          TokenAuthorizer:
            FunctionPayloadType: REQUEST
            FunctionArn: !GetAtt AuthorizerFunction.Arn
            Identity:
              Headers:
                - Authorization
        ResourcePolicy:
          CustomStatements:
            - Effect: Allow
              Principal: "*"
              Action: execute-api:Invoke
              Resource: execute-api:/*
            - Effect: Deny
              Principal: "*"
              Action: execute-api:Invoke
              Resource: execute-api:/*
              Condition:
                NotIpAddress:
                  aws:SourceIp: !Ref AllowedIp
      Models:
        Note:
          type: object
          required:
            - title
          properties:
            title:
              type: string
              minLength: 1
              maxLength: 100
            content:
              type: string
              maxLength: 5000
      GatewayResponses:
        DEFAULT_4XX:
          ResponseParameters:
            Headers:
              Access-Control-Allow-Origin: "'http://localhost:8000'"
        DEFAULT_5XX:
          ResponseParameters:
            Headers:
              Access-Control-Allow-Origin: "'http://localhost:8000'"

  NotesTable:
    Type: AWS::Serverless::SimpleTable
    Properties:
      PrimaryKey:
        Name: id
        Type: String

  AuthorizerFunction:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri: dist/dva-lab-authorizer.zip
      Handler: authorizer.handler
      Environment:
        Variables:
          TOKEN_HASH: !Ref TokenHash

  NotesFunction:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri: dist/dva-lab-notes.zip
      Handler: app.handler
      AutoPublishAlias: live
      Environment:
        Variables:
          TABLE_NAME: !Ref NotesTable
          ALLOWED_ORIGIN: http://localhost:8000
      Policies:
        - DynamoDBCrudPolicy:
            TableName: !Ref NotesTable
      Events:
        Create:
          Type: Api
          Properties:
            RestApiId: !Ref NotesApi
            Path: /notes
            Method: POST
            RequestModel:
              Model: Note
              ValidateBody: true
        Read:
          Type: Api
          Properties:
            RestApiId: !Ref NotesApi
            Path: /notes/{id}
            Method: GET
        Replace:
          Type: Api
          Properties:
            RestApiId: !Ref NotesApi
            Path: /notes/{id}
            Method: PUT
            RequestModel:
              Model: Note
              ValidateBody: true
        Delete:
          Type: Api
          Properties:
            RestApiId: !Ref NotesApi
            Path: /notes/{id}
            Method: DELETE
            Auth:
              Authorizer: AWS_IAM
              InvokeRole: NONE

Outputs:
  Url:
    Value: !Sub "https://${NotesApi}.execute-api.${AWS::Region}.amazonaws.com/live"
```

হাতে যা করেছেন তার সঙ্গে মিলিয়ে দেখুন:

- প্রতিটি `Events` অংশ একটি resource, method, integration **এবং** Lambda permission তৈরি করে।
- `DefaultAuthorizer` সব route সুরক্ষিত করে, যদি না কোনো route অন্য কিছু বলে। `Delete` IAM ব্যবহার করে। `InvokeRole: NONE` থাকায় function-এর নিজস্ব permission-ই কার্যকর থাকে, তাই caller-দের Lambda call করার permission লাগে না।
- `Cors` `OPTIONS` method-গুলো তৈরি করে। আসল উত্তরে header এখনো function-ই যোগ করে।
- API-র বর্ণনা বদলালেই SAM সেটি deploy করে, তাই ভুলে যাওয়ার সুযোগ নেই।

`/imports` route এখানে নেই, কারণ SAM event শুধু Lambda function-এর জন্য। সেটি রাখতে হলে `DefinitionBody`-তে API-টি OpenAPI document হিসেবে লিখতে হতো।

### ধাপ 12.2: যাচাই করে deploy করুন

Code package করুন:

```bash
./build.sh
```

Template-এ ভুল আছে কি না দেখুন:

```bash
sam validate --lint --region "$AWS_REGION"
```

নিজের internet address বের করে সেভ করুন। এটি কিছু দেখাবে না:

```bash
MY_IP=$(curl -s https://checkip.amazonaws.com)
```

শুধু আপনার address-এর জন্য stack deploy করুন:

```bash
sam deploy --stack-name dva-lab-api --region "$AWS_REGION" \
  --parameter-overrides "Runtime=$RUNTIME" "AllowedIp=${MY_IP}/32" "TokenHash=$TOKEN_HASH" \
  --resolve-s3 --capabilities CAPABILITY_IAM --no-confirm-changeset
```

নতুন API-র address বের করে সেভ করুন। এটি কিছু দেখাবে না:

```bash
SAM_URL=$(aws cloudformation describe-stacks --stack-name dva-lab-api \
  --query "Stacks[0].Outputs[0].OutputValue" --output text)
```

নতুন API দিয়ে একটি note সেভ করুন:

```bash
API_URL="$SAM_URL" STAGE="" ./call.sh POST /notes -d '{"title": "From SAM"}'
```

Title ছাড়া একটি note পাঠান:

```bash
API_URL="$SAM_URL" STAGE="" ./call.sh POST /notes -d '{}'
```

প্রথমে 201, তারপর validator থেকে 400 দেখতে পাবেন। এগারোটি লেভেলে যা করেছেন, একটি file এখন তার বর্ণনা দেয়, আর কয়েক মিনিটেই অন্য account-এ একই API তৈরি করা যায়।

- [ ] একটি command-এই API, তার function-গুলো ও table তৈরি হয়েছে
- [ ] Template-এ validator, authoriser ও resource policy খুঁজে পেয়েছেন

> **পরীক্ষার জন্য:** `AWS::Serverless::Api` হলো REST API, আর `AWS::Serverless::HttpApi` হলো HTTP API। Function-এর event-এ সংশ্লিষ্ট type হলো `Api` ও `HttpApi`।

## কোনো সমস্যা হলে

| যা দেখছেন | সম্ভাব্য কারণ | যা করবেন |
| --- | --- | --- |
| 403 `Missing Authentication Token` | Path বা method ওই stage-এ নেই, বা IAM route-এ sign না করা request এসেছে | Address দেখুন, তারপর API deploy করুন |
| 403 `Forbidden` | এমন stage নেই, বা API key নেই কিংবা ভুল | Stage-এর নাম দেখুন। নতুন key কাজ করতে কয়েক মিনিট লাগতে পারে |
| 403, সঙ্গে `explicit deny` | আপনার internet address বদলেছে, বা authoriser token-টি ফিরিয়ে দিয়েছে | Table-এর নিচের নোট দেখুন |
| 401 `Unauthorized` | `Authorization` header নেই | `source lab.env` চালান, যাতে `TOKEN` সেট হয় |
| 400 `Invalid request body` | Body model-এর সঙ্গে মেলে না | `note-model.json`-এর সঙ্গে মিলিয়ে দেখুন |
| 429 | Rate limit বা quota পার হয়েছে | গতি কমান, বা usage plan-এর সীমা বাড়ান |
| Function চলার আগেই 500 | API Gateway-র function বা alias invoke করার permission নেই | `test-invoke-method` চালান, তারপর permission দিন |
| 502 | Function fail করেছে বা ভুল format ফেরত দিয়েছে | Function-এর log পড়ুন। `body` text হতে হবে |
| 504 | Backend integration timeout-এর চেয়ে বেশি সময় নিয়েছে | সেটি দ্রুত করুন, বা 202 ফেরত দিয়ে queue ব্যবহার করুন |
| পরিবর্তনের কোনো প্রভাব নেই | REST API deploy করা হয়নি | `./deploy-api.sh` চালান |
| `CloudWatch Logs role ARN must be set` | Account-এ logging role নেই | ধাপ 10.1 করুন, অপেক্ষা করুন, তারপর আবার চেষ্টা করুন |

আপনার internet address বদলে গেলে console-এ API-টি খুলে **Resource policy** বেছে নিন। পুরোনো address-এর জায়গায় `curl -s https://checkip.amazonaws.com` থেকে পাওয়া address বসান, সেভ করুন, তারপর দুটি stage-এই API deploy করুন।

## Clean up

`~/dva-api-lab` folder থেকে এটি চালান। এতে শুধু ল্যাবে তৈরি জিনিসই delete হবে। কোনো লেভেল বাদ দিয়ে থাকলে সেটির "not found" message উপেক্ষা করুন।

### ধাপ 1: SAM system delete করুন

```bash
source lab.env
sam delete --stack-name dva-lab-api --region "$AWS_REGION" --no-prompts
```

### ধাপ 2: API, key ও plan delete করুন

Usage plan থেকে তার stage সরানোর পরেই সেটি delete করা যায়।

```bash
aws apigateway update-usage-plan --usage-plan-id "$PLAN_ID" --query name \
  --patch-operations "op=remove,path=/apiStages,value=${API_ID}:dev"
aws apigateway delete-usage-plan --usage-plan-id "$PLAN_ID"
aws apigateway delete-api-key --api-key "$KEY_ID"
aws apigateway delete-rest-api --rest-api-id "$API_ID"
aws apigatewayv2 delete-api --api-id "$HTTP_API_ID"
```

### ধাপ 3: Function, queue ও table delete করুন

```bash
for id in $(aws lambda list-event-source-mappings --function-name dva-lab-importer \
  --query "EventSourceMappings[].UUID" --output text); do
  aws lambda delete-event-source-mapping --uuid "$id" --query State
done
for name in dva-lab-notes dva-lab-authorizer dva-lab-importer; do
  aws lambda delete-function --function-name "$name"
  aws logs delete-log-group --log-group-name "/aws/lambda/$name"
done
for name in dva-lab-imports dva-lab-imports-dlq; do
  aws sqs delete-queue --queue-url "$(aws sqs get-queue-url --queue-name "$name" \
    --query QueueUrl --output text)"
done
aws dynamodb delete-table --table-name dva-lab-notes --query TableDescription.TableStatus
```

### ধাপ 4: Log, alarm ও role delete করুন

```bash
aws cloudwatch delete-alarms --alarm-names dva-lab-api-errors
aws logs delete-log-group --log-group-name dva-lab-api-access
for stage in dev prod; do
  aws logs delete-log-group \
    --log-group-name "API-Gateway-Execution-Logs_${API_ID}/${stage}"
done
if [ "$MADE_LOG_ROLE" = "yes" ]; then
  aws apigateway update-account \
    --patch-operations 'op=replace,path=/cloudwatchRoleArn,value='
fi
for role in dva-lab-notes-role dva-lab-authorizer-role dva-lab-gateway-role \
  dva-lab-importer-role dva-lab-gateway-logs; do
  for arn in $(aws iam list-attached-role-policies --role-name "$role" \
    --query "AttachedPolicies[].PolicyArn" --output text); do
    aws iam detach-role-policy --role-name "$role" --policy-arn "$arn"
  done
  for policy in $(aws iam list-role-policies --role-name "$role" \
    --query "PolicyNames[]" --output text); do
    aws iam delete-role-policy --role-name "$role" --policy-name "$policy"
  done
  aws iam delete-role --role-name "$role"
done
```

Account-এর logging role কেবল তখনই সরানো হয়, যদি এই ল্যাব সেটি তৈরি করে থাকে। কিছু execution log group না-ও থাকতে পারে, তাই সেগুলোর "not found" message উপেক্ষা করুন।

### ধাপ 5: কিছু বাকি আছে কি না দেখুন

```bash
aws apigateway get-rest-apis --query "items[?starts_with(name, 'dva-lab')].name"
aws apigatewayv2 get-apis --query "Items[?starts_with(Name, 'dva-lab')].Name"
aws lambda list-functions \
  --query "Functions[?starts_with(FunctionName, 'dva-lab')].FunctionName"
aws iam list-roles --query "Roles[?starts_with(RoleName, 'dva-lab')].RoleName"
rm lab.env
```

চারটিই খালি আসার কথা, যদি না অন্য ল্যাবের কিছু থেকে থাকে। শেষ command আপনার token ও key রাখা file-টি delete করে দেয়।

- [ ] ল্যাবের কোনো API, function বা role বাকি নেই
- [ ] একদিন পরে billing page দেখেছেন

## Flashcards

- REST API-র পরিবর্তন কখন live হয়? :: যখন সেটি একটি stage-এ deploy করেন।
- `Missing Authentication Token`-এর দুটি মানে কী হতে পারে? :: Path বা method ওই stage-এ নেই, অথবা IAM দিয়ে সুরক্ষিত route-এ sign না করা request এসেছে।
- API Gateway 500 দেয়, আর function-এর কোনো log নেই। সম্ভাব্য কারণ? :: Function বা তার alias invoke করার permission API Gateway-র নেই।
- Lambda proxy integration-এ 502 কেন হয়? :: Function fail করেছে, বা উত্তরের format ভুল, যেমন body text নয়।
- কোন feature function চলার আগেই ভুল body ফিরিয়ে দেয়? :: REST API-তে model-সহ request validation।
- প্রতিটি stage কীভাবে আলাদা Lambda alias call করতে পারে? :: Integration-এর function ARN-এ একটি stage variable বসিয়ে।
- Lambda authoriser তার policy cache করে। Policy-তে কী থাকা উচিত? :: Caller যত path ব্যবহার করতে পারে সব, শুধু যেটি call হয়েছে সেটি নয়।
- API key কীসের জন্য? :: Usage plan-এর জন্য client চেনা। এটি নিরাপত্তার ব্যবস্থা নয়।
- Timeout-এর চেয়ে বেশি সময় লাগে এমন কাজে API কী ফেরত দেবে? :: 202 Accepted, আর কাজটি পরে queue বা Step Functions দিয়ে হবে।
- REST API ও proxy integration-এ CORS header কে যোগ করে? :: আসল উত্তরে function, আর API Gateway-র নিজের error-এ gateway response।
- `Latency` বেশি, `IntegrationLatency` কম। সমস্যা কোথায়? :: API Gateway-তে, যেমন ধীর authoriser, backend-এ নয়।
- কোন ধরনের API-তে resource policy নেই? :: HTTP API।

## Sources

- [Choosing between REST and HTTP APIs](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-vs-rest.html)
- [Lambda proxy integrations](https://docs.aws.amazon.com/apigateway/latest/developerguide/set-up-lambda-proxy-integrations.html)
- [Mock integrations](https://docs.aws.amazon.com/apigateway/latest/developerguide/how-to-mock-integration.html)
- [Resource policies and authorisation](https://docs.aws.amazon.com/apigateway/latest/developerguide/apigateway-authorization-flow.html)
- [Request validation](https://docs.aws.amazon.com/apigateway/latest/developerguide/api-gateway-method-request-validation.html)
- [Gateway response types](https://docs.aws.amazon.com/apigateway/latest/developerguide/supported-gateway-response-types.html)
- [Stage variables](https://docs.aws.amazon.com/apigateway/latest/developerguide/stage-variables.html)
- [Canary releases](https://docs.aws.amazon.com/apigateway/latest/developerguide/create-canary-deployment.html)
- [Lambda authorisers](https://docs.aws.amazon.com/apigateway/latest/developerguide/apigateway-use-lambda-authorizer.html)
- [JWT authorisers for REST APIs](https://docs.aws.amazon.com/apigateway/latest/developerguide/rest-api-jwt-authorizer.html)
- [Usage plans and API keys](https://docs.aws.amazon.com/apigateway/latest/developerguide/api-gateway-api-usage-plans.html)
- [Mapping template reference](https://docs.aws.amazon.com/apigateway/latest/developerguide/api-gateway-mapping-template-reference.html)
- [CORS for REST APIs](https://docs.aws.amazon.com/apigateway/latest/developerguide/how-to-cors.html)
- [CloudWatch logs for REST APIs](https://docs.aws.amazon.com/apigateway/latest/developerguide/set-up-logging.html)
- [Patch operations](https://docs.aws.amazon.com/apigateway/latest/api/patch-operations.html)
- [REST API quotas](https://docs.aws.amazon.com/apigateway/latest/developerguide/api-gateway-execution-service-limits-table.html)
- [Lambda integrations for HTTP APIs](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-develop-integrations-lambda.html)
- [AWS::Serverless::Api](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/sam-resource-api.html)

## Question 1

**Domain:** Troubleshooting and Optimization
**Topic:** Amazon API Gateway

একজন developer একটি REST API-তে `GET /reports` method যোগ করেছেন। Console-এর test feature-এ সেটি কাজ করে, কিন্তু যে client-রা stage-এর URL call করে তারা `Missing Authentication Token` message-সহ 403 পায়। Method-টিতে কোনো authorisation নেই।

Developer-এর কী করা উচিত?

- A. একটি API key তৈরি করে `x-api-key` header-এ পাঠানো
- B. API-টি ওই stage-এ deploy করা
- C. Method-টিতে একটি Lambda authoriser যুক্ত করা
- D. Stage-এর throttling limit বাড়ানো

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Console বর্তমান setting test করে, কিন্তু stage চালায় তার শেষ deployment, যাতে নতুন method নেই। অজানা path বা method-এর জন্য API Gateway এই বিভ্রান্তিকর message ফেরত দেয়। API key না থাকলে `Forbidden` আসে, তা-ও কেবল method-এ key বাধ্যতামূলক হলে। Authoriser নতুন বাধা যোগ করত, route ঠিক করত না। Throttling হলে 429 আসে।

</details>

## Question 2

**Domain:** Security
**Topic:** Lambda authorisers

একটি REST API-তে caching চালু করা Lambda authoriser আছে। একজন user সফলভাবে `GET /orders` call করেন। কয়েক সেকেন্ড পরে একই user একই token দিয়ে `GET /invoices` call করে 403 পান। দুটিই এই user-এর জন্য অনুমোদিত। Authoriser যে policy ফেরত দেয়, তার `Resource` হলো event-এর `methodArn`।

সবচেয়ে ভালো (BEST) সমাধান কোনটি?

- A. User যত path call করতে পারেন, সবগুলোর জন্য policy ফেরত দেওয়া
- B. Authoriser-এর timeout বাড়ানো
- C. Token-টি একটি usage plan-এ যোগ করা
- D. Authoriser-এর execution role-কে `execute-api:Invoke` permission দেওয়া

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** API Gateway ওই token-এর policy cache করে এবং দ্বিতীয় call-এ সেটিই ব্যবহার করে। সেই policy শুধু `/orders` অনুমোদন করে, তাই `/invoices` ফিরিয়ে দেওয়া হয়। সব অনুমোদিত path-এর policy দিলে cache-সহ ঠিকঠাক চলে। Authoriser-এর timeout হয়নি। Usage plan API key ব্যবহার করে, authorise করে না। Execution role ঠিক করে authoriser কী করতে পারে, user কী call করতে পারেন তা নয়।

</details>

## Question 3

**Domain:** Development with AWS Services
**Topic:** Asynchronous APIs

একটি REST API এমন একটি report তৈরি শুরু করে, যাতে প্রায় 2 মিনিট লাগে। Client-রা 29 সেকেন্ড পরে 504 পায়, যদিও Lambda function সফলভাবে শেষ হয়। Client-দের report-টি তখনই দরকার নেই।

কোন সমাধানটি সবচেয়ে উপযোগী (MOST)?

- A. Lambda function-এর timeout বাড়িয়ে 5 মিনিট করা
- B. Method-টির জন্য API caching চালু করা
- C. HTTP API-তে চলে যাওয়া, যাতে কোনো timeout নেই
- D. Request-টি একটি SQS queue-এ রাখা, 202 ফেরত দেওয়া এবং queue থেকে কাজ করা

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** অপেক্ষা শেষ হয় integration timeout-এ, function-এর timeout-এ নয়, তাই client উত্তর পাওয়ার পরে কাজটি হওয়া উচিত। Function আগে থেকেই শেষ হচ্ছে, তাই লম্বা Lambda timeout-এ কিছু বদলায় না। Caching বারবার পড়ার কাজে সাহায্য করে, প্রথম ধীর call-এ নয়। HTTP API-রও integration timeout আছে, সর্বোচ্চ 30 সেকেন্ড।

</details>

## Question 4

**Domain:** Troubleshooting and Optimization
**Topic:** CORS

`https://shop.example.com`-এর একটি web page Lambda proxy integration-সহ একটি REST API call করে। `OPTIONS` preflight সফল হয়। সফল call-গুলো কাজ করে, কিন্তু token-এর মেয়াদ শেষ হলে browser API-র 401 response-এর বদলে CORS error দেখায়।

Developer-এর কী করা উচিত?

- A. API-র 4XX gateway response-এ `Access-Control-Allow-Origin` header যোগ করা
- B. `OPTIONS` method-এ token বাধ্যতামূলক করা
- C. Token-এর মেয়াদ শেষ হলে Lambda function থেকে header-টি ফেরত দেওয়া
- D. Page যেন `Origin` header না পাঠায়, সেভাবে বদলানো

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Function চলার আগেই API Gateway নিজে 401 ফেরত দেয়, তাই function header যোগ করতে পারে না। Gateway response পারে। Header না থাকলে browser আসল status page-এর কাছ থেকে লুকিয়ে রাখে। Browser preflight-এর সঙ্গে token পাঠায় না, তাই সেটি বাধ্যতামূলক করলে সব call ভেঙে যেত। `Origin` browser বসায়, page সেটি সরাতে পারে না।

</details>

## Question 5

**Domain:** Testing and Deployment
**Topic:** Stages and aliases

একটি team-এর একটি REST API-তে `test` ও `prod` stage আছে। প্রতিটি stage-কে একই Lambda function-এর আলাদা alias call করতে হবে। Team alias-গুলো তৈরি করেছে এবং integration-এ `${stageVariables.alias}` ব্যবহার করেছে। এখন দুটি stage-এর call-ই 500 ফেরত দেয়, আর function-এ নতুন কোনো log নেই।

Team-এর কোন দুটি বিষয় দেখা উচিত? (Select TWO.)

- A. প্রতিটি stage-এ `alias` stage variable দেওয়া আছে কি না
- B. Function-এর provisioned concurrency আছে কি না
- C. প্রতিটি alias-এর resource-based policy API Gateway-কে invoke করতে দেয় কি না
- D. প্রতিটি stage-এর জন্য API-র usage plan আছে কি না
- E. Function-এর execution role `lambda:InvokeFunction` অনুমোদন করে কি না

<details>
<summary>Answer</summary>

**Answer:** A, C

**Explanation:** Variable না থাকলে কোন alias call করতে হবে API Gateway তা বুঝতে পারে না। প্রতিটি alias-এর নিজস্ব permission-ও লাগে, কারণ function-এর permission তার alias-গুলোতে খাটে না। Provisioned concurrency শুধু cold start কমায়। Usage plan client-দের সীমিত করে। Execution role ঠিক করে function নিজে কী call করতে পারে, কে তাকে call করতে পারে তা নয়।

</details>
