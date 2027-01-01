# API Gateway and serverless lab: from zero to advanced

**Domains:** Development with AWS Services, Security, Testing and Deployment, Troubleshooting and Optimization

You will build a notes API with no servers to manage. It starts as a single address that returns a fixed answer. By the end it has a Lambda function, a database, checks on every request, separate test and live stages, sign-in tokens, usage limits, a queue, a web page and an AWS SAM template. All the code is in **Python, Node.js and Rust**, so choose the one you like.

```flow
**Levels 1 to 3:** a first API, then Lambda and DynamoDB, then proper errors
**Levels 4 to 5:** check requests at the door, and separate test from live
**Levels 6 to 7:** who may call | how often they may call
**Levels 8 to 9:** a queue without a function | a web page on another origin
**Levels 10 to 12:** monitoring, HTTP APIs and infrastructure as code
```

New to Lambda? Do the Lambda lab first. This one explains API Gateway closely and moves faster through roles, functions and logs.

## Objectives

- [ ] Build a REST API and explain resources, methods, integrations, deployments and stages
- [ ] Tell from a status code whether API Gateway or your code refused a request
- [ ] Reject bad requests before they reach a function
- [ ] Send each stage to its own Lambda alias, and test a canary release
- [ ] Protect an API with a resource policy, a Lambda authoriser and IAM
- [ ] Accept slow work through SQS, and fix a CORS error
- [ ] Choose between a REST API and an HTTP API

## Level 0: Get ready

### What you need

- An AWS account that you use for learning, never one that runs real systems
- An IAM identity that can manage API Gateway, Lambda, IAM, DynamoDB, SQS, CloudWatch and CloudFormation. Don't use the root user.
- AWS CLI version 2, `zip`, `openssl`, `curl` 7.75 or later, and a terminal running bash or zsh. On Windows, use WSL.
- For Level 12 only, the [AWS SAM CLI](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html)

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

> **Cost:** API Gateway charges for each request, and this lab sends fewer than a hundred. Everything else is also charged by use, in tiny amounts. **An API cache is different: it is charged for every hour it exists**, even with no requests, so this lab explains it but never turns it on. Set up an AWS Budgets alert first, and always finish with the clean-up.

### Step 0.1: Make a folder and a settings file

```bash
mkdir -p ~/dva-api-lab
cd ~/dva-api-lab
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

Protect the file, then load it:

```bash
chmod 600 lab.env
source lab.env
```

Check who you are:

```bash
aws sts get-caller-identity
```

`chmod 600` makes the file readable only by you, because it will later hold a token. The last command shows which account and identity you are using. If the ARN ends in `:root`, stop and switch to another identity.

> **Each time you open a new terminal**, run `cd ~/dva-api-lab` and then `source lab.env`.

- [ ] The command shows the account and identity you expected

## Level 1: An API with no code

**Goal:** see every part of a REST API before you add a function.

```flow
A **resource** is a path, such as `/health`
A **method** is an HTTP verb on that path, such as `GET`
An **integration** says what answers the request
A **deployment** is a snapshot of all of it
A **stage**, such as `dev`, gives one snapshot an address
```

### Step 1.1: Create the API, for your address only

An API's address is public, so decide who can use it before it exists. A **resource policy** is attached to the API itself. Yours will refuse every internet address except your own, so first look up your address and save it. This prints nothing:

```bash
MY_IP=$(curl -s https://checkip.amazonaws.com)
```

Write the policy, with your address in it:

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

Create the API with that policy, and keep its ID and address in `lab.env`:

```bash
API_ID=$(aws apigateway create-rest-api --name dva-lab-notes \
  --endpoint-configuration types=REGIONAL \
  --policy file://api-policy.json --query id --output text)
echo "export API_ID=$API_ID" >> lab.env
echo "export API_URL=https://${API_ID}.execute-api.${AWS_REGION}.amazonaws.com" >> lab.env
source lab.env
echo "$API_URL"
```

- Why a `Deny`, and not just an `Allow` for your address? Later you will add other ways to be allowed in. An explicit `Deny` beats every `Allow`, so the address check always holds.
- `REGIONAL` serves the API from your Region. The default for a REST API is edge-optimised, which sends requests through CloudFront for clients around the world.

### Step 1.2: Add GET /health

Find the ID of the root path, `/`:

```bash
ROOT_ID=$(aws apigateway get-resources --rest-api-id "$API_ID" \
  --query "items[?path=='/'].id" --output text)
```

Create the path `/health` below it:

```bash
HEALTH_ID=$(aws apigateway create-resource --rest-api-id "$API_ID" \
  --parent-id "$ROOT_ID" --path-part health --query id --output text)
```

Add the `GET` method to it:

```bash
aws apigateway put-method --rest-api-id "$API_ID" --resource-id "$HEALTH_ID" \
  --http-method GET --authorization-type NONE
```

The method exists, but nothing answers it yet. A **mock integration** lets API Gateway answer by itself. Every request passes through four stages: method request, integration request, integration response and method response. You have made the first, and these commands make the other three:

The integration request, which tells API Gateway to answer by itself:

```bash
aws apigateway put-integration --rest-api-id "$API_ID" --resource-id "$HEALTH_ID" \
  --http-method GET --type MOCK \
  --request-templates '{"application/json": "{\"statusCode\": 200}"}'
```

The method response, which lists the status codes you can return:

```bash
aws apigateway put-method-response --rest-api-id "$API_ID" \
  --resource-id "$HEALTH_ID" --http-method GET --status-code 200
```

The integration response, which holds the answer:

```bash
aws apigateway put-integration-response --rest-api-id "$API_ID" \
  --resource-id "$HEALTH_ID" --http-method GET --status-code 200 \
  --response-templates '{"application/json": "{\"status\": \"ok\"}"}'
```

### Step 1.3: Call it, then deploy it

Make two helpers. Save this as `call.sh`:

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

It calls the `dev` stage unless you set `STAGE`. If `TOKEN` or `API_KEY` has a value, it sends that too. You will need them in Levels 6 and 7. Save this as `deploy-api.sh`:

```bash
#!/bin/bash
set -e
aws apigateway create-deployment --rest-api-id "$API_ID" \
  --stage-name "${1:-dev}" --query id --output text
sleep 5
```

Call the API before you deploy it:

```bash
chmod +x call.sh deploy-api.sh
./call.sh GET /health
```

Deploy it:

```bash
./deploy-api.sh
```

Make the same call again:

```bash
./call.sh GET /health
```

Call a path that doesn't exist:

```bash
./call.sh GET /nothing
```

You should see:

```text
{"message":"Forbidden"}
HTTP 403
k3x9ab
{"status": "ok"}
HTTP 200
{"message":"Missing Authentication Token"}
HTTP 403
```

- The first call failed because there was no `dev` stage yet.
- The last call failed because `/nothing` doesn't exist. The message is misleading: it often means that the **path or method isn't there**, not that you forgot a token.

- [ ] `/health` returns 200
- [ ] You can explain both 403 responses

> **Exam link:** changes to a REST API aren't live until you **deploy** them to a stage. "It works in the console test but not on the URL" is the usual clue.

## Level 2: Add Lambda and DynamoDB

**Goal:** save and read notes, and meet the two most common setup mistakes.

### Step 2.1: Create the table and the role

Create the table:

```bash
aws dynamodb create-table --table-name dva-lab-notes \
  --attribute-definitions AttributeName=id,AttributeType=S \
  --key-schema AttributeName=id,KeyType=HASH \
  --billing-mode PAY_PER_REQUEST --query TableDescription.TableStatus
```

Wait until it is ready:

```bash
aws dynamodb wait table-exists --table-name dva-lab-notes
```

Save this as `trust.json`:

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

Write a policy for this one table:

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

Create the role:

```bash
aws iam create-role --role-name dva-lab-notes-role \
  --assume-role-policy-document file://trust.json --query Role.Arn
```

Let it write logs:

```bash
aws iam attach-role-policy --role-name dva-lab-notes-role \
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
```

Attach your own policy:

```bash
aws iam put-role-policy --role-name dva-lab-notes-role \
  --policy-name use-notes --policy-document file://notes-policy.json
```

The function may write logs, and use three actions on this one table.

### Step 2.2: Write the code

The first file looks after the data. The second one handles the request.

::: python
Save this as `notes.py`:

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

Save this as `app.py`:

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

Save this as `build.sh`:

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
Save this as `notes.mjs`:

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

Save this as `app.mjs`:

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

Save this as `build.sh`:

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
Save this as `Cargo.toml`:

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

Save this as `src/lib.rs`:

```rust
pub mod notes;
```

Save this as `src/notes.rs`:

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

Save this as `src/bin/dva-lab-notes.rs`:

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

Save this as `build.sh`:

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

The first build takes a few minutes, and later ones are quick. You can ignore a warning about unused libraries. For a bigger API, look at the `lambda_http` library, which gives you ordinary HTTP request and response types.
:::

This is a **Lambda proxy integration**: API Gateway passes the whole request to the function as an event, and returns the function's answer unchanged.

- `httpMethod`, `pathParameters` and `body` describe the request. `body` is always **text**, so the code parses it.
- `requestContext.requestId` is unique to each request, which makes it a handy ID for a new note.
- The answer needs a `statusCode`, and its `body` must also be **text**. Returning an object there is a classic cause of a 502.

### Step 2.3: Create the function

Save this as `deploy.sh`:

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

Package the code:

```bash
chmod +x build.sh deploy.sh
./build.sh
```

Create the function. The 10-second wait gives the new role time to become ready:

```bash
sleep 10
aws lambda create-function --function-name dva-lab-notes \
  --runtime "$RUNTIME" --architectures arm64 --handler app.handler \
  --role "arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-notes-role" \
  --zip-file fileb://dist/dva-lab-notes.zip --timeout 10 --memory-size 256 \
  --environment "Variables={TABLE_NAME=dva-lab-notes}" --query FunctionArn
```

Wait until the function is active:

```bash
aws lambda wait function-active-v2 --function-name dva-lab-notes
```

### Step 2.4: Connect it to the API

Save this as `add-route.sh`:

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

`--integration-http-method` is always `POST`, even for a `GET` route. It is how API Gateway calls **Lambda**, not how clients call you.

Allow the script to run:

```bash
chmod +x add-route.sh
```

Create the path `/notes`:

```bash
NOTES_ID=$(aws apigateway create-resource --rest-api-id "$API_ID" \
  --parent-id "$ROOT_ID" --path-part notes --query id --output text)
```

Create `/notes/{id}` below it:

```bash
NOTE_PATH_ID=$(aws apigateway create-resource --rest-api-id "$API_ID" \
  --parent-id "$NOTES_ID" --path-part '{id}' --query id --output text)
```

Keep the three IDs in `lab.env`:

```bash
echo "export NOTES_ID=$NOTES_ID NOTE_PATH_ID=$NOTE_PATH_ID ROOT_ID=$ROOT_ID" >> lab.env
```

Connect `POST /notes` to the function:

```bash
./add-route.sh POST /notes
```

Connect `GET /notes/{id}` too:

```bash
./add-route.sh GET '/notes/{id}'
```

`{id}` is a **path parameter**. Whatever the client puts there arrives as `pathParameters.id`.

### Step 2.5: Fix two mistakes

Try to save a note:

```bash
./call.sh POST /notes -d '{"title": "First note"}'
```

Deploy the API:

```bash
./deploy-api.sh
```

Try again:

```bash
./call.sh POST /notes -d '{"title": "First note"}'
```

The first call returns 403, `Missing Authentication Token`. You know that one: the route wasn't deployed. After the deployment you get something new:

```text
{"message": "Internal server error"}
HTTP 500
```

The function's log doesn't even exist, so it never ran. Ask API Gateway to test the method and show its own log:

```bash
aws apigateway test-invoke-method --rest-api-id "$API_ID" \
  --resource-id "$NOTES_ID" --http-method POST \
  --body '{"title": "First note"}' --query log --output text | tail -n 3
```

Look for `Invalid permissions on Lambda function`. A function has its own **resource-based policy**, which says who may call it, and API Gateway isn't on it yet:

```bash
aws lambda add-permission --function-name dva-lab-notes \
  --statement-id allow-notes-api --action lambda:InvokeFunction \
  --principal apigateway.amazonaws.com \
  --source-arn "arn:aws:execute-api:${AWS_REGION}:${ACCOUNT_ID}:${API_ID}/*/*/notes*" \
  --query Statement
sleep 5
```

Save the note again, and keep the answer in `note.txt`:

```bash
./call.sh POST /notes -d '{"title": "First note"}' | tee note.txt
```

`--source-arn` limits the permission to this API's `/notes` routes. Its parts are the API, the stage, the method and the path. Take the note's ID from the last answer, and keep it in `lab.env`:

```bash
NOTE_ID=$(sed -nE 's/.*"id": ?"([^"]+)".*/\1/p' note.txt)
echo "export NOTE_ID=$NOTE_ID" >> lab.env
```

Now read the note back:

```bash
./call.sh GET "/notes/$NOTE_ID"
```

- [ ] You saved a note and read it back
- [ ] You can say why the 403 and the 500 happened

> **Exam link:** the **execution role** says what the function can do. The function's **resource-based policy** says who can call it. The console adds the second one for you, while the CLI and most templates need it written down.

## Level 3: Proper errors

**Goal:** return errors that help the caller, without showing them your internals.

### Step 3.1: Break it

Send a note without a title:

```bash
./call.sh POST /notes -d '{"content": "I forgot the title"}'
```

Ask for a note that doesn't exist:

```bash
./call.sh GET /notes/no-such-note
```

Read the function's logs:

```bash
aws logs tail /aws/lambda/dva-lab-notes --since 5m --format short
```

- The first call returns **502** and `Internal server error`. The caller can't tell what to fix, but the log says `title is required`. An error that your code doesn't catch becomes a 502.
- The second returns 200 and `null`. That's wrong too: a missing note should be a 404.

### Step 3.2: Handle every case

::: python
Save this as `app.py`:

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
Save this as `app.mjs`:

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
Save this as `src/bin/dva-lab-notes.rs`:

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

- A mistake by the caller gives a **4xx** status and a clear message.
- A fault on your side gives a **500**. The detail goes to the log, and the caller gets only a request ID to quote when they ask for help.
- `X-Version` and `ALLOWED_ORIGIN` are for Levels 5 and 9.

Deploy the new code:

```bash
./deploy.sh dva-lab-notes
```

Add the `PUT` route:

```bash
./add-route.sh PUT '/notes/{id}'
```

Deploy the API:

```bash
./deploy-api.sh
```

Send a note without a title:

```bash
./call.sh POST /notes -d '{"content": "I forgot the title"}'
```

Ask for a note that doesn't exist:

```bash
./call.sh GET /notes/no-such-note
```

Change your note:

```bash
./call.sh PUT "/notes/$NOTE_ID" -d '{"title": "First note", "content": "Now with text"}'
```

Try to change a note that doesn't exist:

```bash
./call.sh PUT /notes/no-such-note -d '{"title": "Nobody"}'
```

You should see 400, 404, 200 and 404. New function code is live as soon as Lambda updates. Only the new `PUT` route needed an API deployment.

- [ ] Every error now has a sensible status and message

> **Exam link:** with a Lambda proxy integration, a **502** means the function failed or returned the wrong format. A **504** means it didn't answer in time. The integration timeout is 29 seconds by default, whatever the function's own timeout is.

## Level 4: Reject bad requests at the door

**Goal:** stop invalid requests before they cost you a function call.

### Step 4.1: Describe a valid note

Save this as `note-model.json`:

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

A **model** is a JSON schema that API Gateway knows by name. A **request validator** says what to check: the body, the parameters, or both.

Create the model:

```bash
aws apigateway create-model --rest-api-id "$API_ID" --name Note \
  --content-type application/json --schema file://note-model.json --query name
```

Create the validator, and keep its ID in `lab.env`:

```bash
VALIDATOR_ID=$(aws apigateway create-request-validator --rest-api-id "$API_ID" \
  --name check-body --validate-request-body --query id --output text)
echo "export VALIDATOR_ID=$VALIDATOR_ID" >> lab.env
```

Use both for `POST /notes`:

```bash
aws apigateway update-method --rest-api-id "$API_ID" --resource-id "$NOTES_ID" \
  --http-method POST --query requestModels --patch-operations \
  op=replace,path=/requestValidatorId,value="$VALIDATOR_ID" \
  op=add,path=/requestModels/application~1json,value=Note
```

Use both for `PUT /notes/{id}`:

```bash
aws apigateway update-method --rest-api-id "$API_ID" --resource-id "$NOTE_PATH_ID" \
  --http-method PUT --query requestModels --patch-operations \
  op=replace,path=/requestValidatorId,value="$VALIDATOR_ID" \
  op=add,path=/requestModels/application~1json,value=Note
```

API Gateway changes settings through **patch operations**: an action, a path and a value. In a path, `~1` stands for `/`, so `application~1json` means `application/json`.

### Step 4.2: Give a better message

By default, API Gateway says only `Invalid request body`. A **gateway response** changes what it returns when it refuses a request itself. Save this as `bad-body.json`:

```json
{
  "application/json": "{\"message\": $context.error.messageString, \"hint\": \"Send JSON. Every note needs a title of 1 to 100 characters\"}"
}
```

Use it as the answer to every bad body:

```bash
aws apigateway put-gateway-response --rest-api-id "$API_ID" \
  --response-type BAD_REQUEST_BODY --status-code 400 \
  --response-templates file://bad-body.json --query responseType
```

Deploy the API:

```bash
./deploy-api.sh
```

Send a note without a title:

```bash
./call.sh POST /notes -d '{"content": "I forgot the title"}'
```

Send a title that is a number:

```bash
./call.sh POST /notes -d '{"title": 42}'
```

Send a good note:

```bash
./call.sh POST /notes -d '{"title": "Second note"}'
```

The first two return 400 with `Invalid request body` and your hint. In Level 3 the message was `title is required`, which came from the function. This time the function never ran.

Keep the check in your code as well. If a client sends a different `Content-Type`, no model matches it and API Gateway skips the body check.

- [ ] An invalid note is refused without running the function

> **Exam link:** "reject invalid requests **before** they reach the backend" means request validation, which only REST APIs have.

## Level 5: Separate test from live

**Goal:** give `dev` and `prod` different versions of the code, then try a change on some of the live traffic.

```flow
Stage `dev` sets `alias=dev` | Stage `prod` sets `alias=prod`
Alias `dev` points to `$LATEST` | Alias `prod` points to version 1
```

### Step 5.1: Publish a version and make two aliases

Publish version 1:

```bash
aws lambda publish-version --function-name dva-lab-notes --query Version
```

Create the alias `dev`, which follows the newest code:

```bash
aws lambda create-alias --function-name dva-lab-notes --name dev \
  --function-version '$LATEST' --query AliasArn
```

Create the alias `prod`, which stays on version 1:

```bash
aws lambda create-alias --function-name dva-lab-notes --name prod \
  --function-version 1 --query AliasArn
```

Let the API call both aliases:

```bash
for alias in dev prod; do
  aws lambda add-permission --function-name dva-lab-notes --qualifier "$alias" \
    --statement-id allow-notes-api --action lambda:InvokeFunction \
    --principal apigateway.amazonaws.com \
    --source-arn "arn:aws:execute-api:${AWS_REGION}:${ACCOUNT_ID}:${API_ID}/*/*/notes*" \
    --query Statement
done
```

Each alias has its **own** resource-based policy, so each one needs the permission. Forget it, and you get the 500 from Level 2 again.

### Step 5.2: Let the stage choose the alias

A **stage variable** is a setting that belongs to one stage. Put one in the function's ARN:

```bash
URI="arn:aws:apigateway:${AWS_REGION}:lambda:path/2015-03-31/functions/arn:aws:lambda:${AWS_REGION}:${ACCOUNT_ID}:function:dva-lab-notes:\${stageVariables.alias}/invocations"
echo "[{\"op\": \"replace\", \"path\": \"/uri\", \"value\": \"$URI\"}]" > use-alias.json
```

Apply it to `POST /notes`:

```bash
aws apigateway update-integration --rest-api-id "$API_ID" --resource-id "$NOTES_ID" \
  --http-method POST --patch-operations file://use-alias.json --query uri
```

Apply it to `GET` and `PUT` on `/notes/{id}`:

```bash
for method in GET PUT; do
  aws apigateway update-integration --rest-api-id "$API_ID" \
    --resource-id "$NOTE_PATH_ID" --http-method "$method" \
    --patch-operations file://use-alias.json --query uri
done
```

Make `add-route.sh` do the same for new routes:

```bash
perl -pi -e 's/dva-lab-notes"/dva-lab-notes:\\\${stageVariables.alias}"/' add-route.sh
grep function_arn= add-route.sh
```

Set the variable for the `dev` stage:

```bash
aws apigateway update-stage --rest-api-id "$API_ID" --stage-name dev \
  --patch-operations op=replace,path=/variables/alias,value=dev --query variables
```

Deploy to `dev`:

```bash
./deploy-api.sh
```

Create the `prod` stage, with its own value:

```bash
aws apigateway create-deployment --rest-api-id "$API_ID" --stage-name prod \
  --variables alias=prod --query id
sleep 5
```

This patch is in a file, because the short `op=…,value=…` form can't contain `{` and `}`. The `perl` command makes the same change in `add-route.sh`, for the routes you add later. Now compare the stages:

Ask `dev` which version answers:

```bash
./call.sh GET "/notes/$NOTE_ID" -i | grep -i x-version
```

Ask `prod` the same:

```bash
STAGE=/prod ./call.sh GET "/notes/$NOTE_ID" -i | grep -i x-version
```

`dev` answers with `$LATEST` and `prod` with `1`. From now on, new code reaches `dev` first. `prod` changes only when you move its alias.

Both stages use the same table here, to keep the lab small. Real systems keep test data and live data apart, usually in separate accounts.

### Step 5.3: Try a canary release

A **canary** sends part of a stage's traffic to a new deployment. This one sends half of `prod` to the `dev` alias:

```bash
aws apigateway create-deployment --rest-api-id "$API_ID" --stage-name prod --query id \
  --canary-settings '{"percentTraffic": 50, "stageVariableOverrides": {"alias": "dev"}}'
sleep 5
```

Call `prod` ten times:

```bash
for i in 1 2 3 4 5 6 7 8 9 10; do
  STAGE=/prod ./call.sh GET "/notes/$NOTE_ID" -i | grep -i x-version
done
```

You should see a mixture of `1` and `$LATEST`. If the new version looked bad, you would remove the canary, which is a rollback:

```bash
aws apigateway update-stage --rest-api-id "$API_ID" --stage-name prod \
  --patch-operations op=remove,path=/canarySettings --query variables
```

If it looked good, you would **promote** it, which makes the canary's deployment the main one.

- [ ] The two stages run different versions
- [ ] You saw the canary share the traffic, then removed it

> **Exam link:** a canary on an **API stage** splits requests between API deployments. A weighted **Lambda alias** splits calls between function versions. Read which one the question is about.

## Level 6: Decide who can call

**Goal:** require a token, and protect the dangerous route with IAM.

| Method | Use it when |
| --- | --- |
| IAM | Callers have AWS credentials, such as other AWS services |
| JWT authoriser | Users sign in through Cognito or another OpenID Connect provider |
| Cognito user pool authoriser | Users sign in through Cognito, on a REST API |
| Lambda authoriser | You need your own logic, or a token that isn't a JWT |

You will use a Lambda authoriser and IAM.

> **Older material differs:** REST APIs have supported JWT authorisers since November 2026. Older courses and questions say that only HTTP APIs have them.

### Step 6.1: Make a token

Make a random token, and work out its hash:

```bash
TOKEN=$(openssl rand -hex 32)
TOKEN_HASH=$(printf %s "$TOKEN" | openssl dgst -sha256 -r | cut -d ' ' -f 1)
```

Keep both in `lab.env`, and show the hash:

```bash
echo "export TOKEN=$TOKEN TOKEN_HASH=$TOKEN_HASH" >> lab.env
source lab.env
echo "$TOKEN_HASH"
```

The function gets only the **hash**. Anyone who reads its settings learns nothing they can use, because a hash can't be turned back into the token.

### Step 6.2: Write the authoriser

An authoriser is a function that answers one question: may this caller continue? It replies with an IAM policy.

::: python
Save this as `authorizer.py`:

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
Save this as `authorizer.mjs`:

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
Save this as `src/bin/dva-lab-authorizer.rs`:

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

- Header names can arrive in capitals or small letters, so the code ignores the difference.
- The policy covers the **whole stage**, not only the path that was called. API Gateway caches it for 5 minutes and uses it for the caller's next request, which may be to another path. A policy for one path would refuse that request by mistake.

Create a role for the authoriser:

```bash
aws iam create-role --role-name dva-lab-authorizer-role \
  --assume-role-policy-document file://trust.json --query Role.Arn
```

Let it write logs:

```bash
aws iam attach-role-policy --role-name dva-lab-authorizer-role \
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
```

Package the code:

```bash
./build.sh
```

Create the function, once the new role is ready:

```bash
sleep 10
aws lambda create-function --function-name dva-lab-authorizer \
  --runtime "$RUNTIME" --architectures arm64 --handler authorizer.handler \
  --role "arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-authorizer-role" \
  --zip-file fileb://dist/dva-lab-authorizer.zip --timeout 5 --memory-size 256 \
  --environment "Variables={TOKEN_HASH=$TOKEN_HASH}" --query FunctionArn
```

Wait until it is active:

```bash
aws lambda wait function-active-v2 --function-name dva-lab-authorizer
```

### Step 6.3: Attach it to the routes

Add the authoriser to the API, and keep its ID in `lab.env`:

```bash
AUTHORIZER_ID=$(aws apigateway create-authorizer --rest-api-id "$API_ID" \
  --name check-token --type REQUEST \
  --identity-source method.request.header.Authorization \
  --authorizer-uri "arn:aws:apigateway:${AWS_REGION}:lambda:path/2015-03-31/functions/arn:aws:lambda:${AWS_REGION}:${ACCOUNT_ID}:function:dva-lab-authorizer/invocations" \
  --query id --output text)
echo "export AUTHORIZER_ID=$AUTHORIZER_ID" >> lab.env
```

Let the API call the authoriser's function:

```bash
aws lambda add-permission --function-name dva-lab-authorizer \
  --statement-id allow-notes-api --action lambda:InvokeFunction \
  --principal apigateway.amazonaws.com \
  --source-arn "arn:aws:execute-api:${AWS_REGION}:${ACCOUNT_ID}:${API_ID}/authorizers/${AUTHORIZER_ID}" \
  --query Statement
```

Save this as `require-token.sh`:

```bash
#!/bin/bash
aws apigateway update-method --rest-api-id "$API_ID" --resource-id "$1" \
  --http-method "$2" --query authorizationType --patch-operations \
  op=replace,path=/authorizationType,value=CUSTOM \
  op=replace,path=/authorizerId,value="$AUTHORIZER_ID"
```

Load the new ID, and allow the script to run:

```bash
source lab.env
chmod +x require-token.sh
```

Require a token on three routes:

```bash
./require-token.sh "$NOTES_ID" POST
./require-token.sh "$NOTE_PATH_ID" GET
./require-token.sh "$NOTE_PATH_ID" PUT
```

Deploy the API:

```bash
./deploy-api.sh
```

Call it with no token:

```bash
TOKEN="" ./call.sh GET "/notes/$NOTE_ID"
```

Call it with a wrong token:

```bash
TOKEN=wrong ./call.sh GET "/notes/$NOTE_ID"
```

Call it with the right token:

```bash
./call.sh GET "/notes/$NOTE_ID"
```

You should see **401**, **403** and **200**:

- **401:** the header named as the identity source was missing. API Gateway answered without running the authoriser.
- **403:** the authoriser ran and returned `Deny`.

### Step 6.4: Let only AWS identities delete

`add-route.sh` takes the authorisation type as a third value, so this route is protected from the start:

```bash
./add-route.sh DELETE '/notes/{id}' AWS_IAM
```

Deploy the API:

```bash
./deploy-api.sh
```

A caller now has to **sign** the request with AWS credentials. Save this as `signed-call.sh`:

```bash
#!/bin/bash
eval "$(aws configure export-credentials --format env)"
TOKEN="" ./call.sh "$@" \
  --aws-sigv4 "aws:amz:${AWS_REGION}:execute-api" \
  --user "${AWS_ACCESS_KEY_ID}:${AWS_SECRET_ACCESS_KEY}" \
  ${AWS_SESSION_TOKEN:+-H "x-amz-security-token: $AWS_SESSION_TOKEN"}
```

Make the script executable:

```bash
chmod +x signed-call.sh
```

Create a note to delete:

```bash
./call.sh POST /notes -d '{"title": "Delete me"}' | tee old.txt
```

Save its ID. This prints nothing:

```bash
OLD_ID=$(sed -nE 's/.*"id": ?"([^"]+)".*/\1/p' old.txt)
```

Try to delete it without a signature:

```bash
TOKEN="" ./call.sh DELETE "/notes/$OLD_ID"
```

Delete it with a signed request:

```bash
./signed-call.sh DELETE "/notes/$OLD_ID"
```

Send the same signed request again:

```bash
./signed-call.sh DELETE "/notes/$OLD_ID"
```

The unsigned call gets 403 and `Missing Authentication Token`, and this time the message is accurate. The signed call returns the deleted note, and the second signed call returns 404.

### Step 6.5: Don't forget the live stage

You deployed those changes to `dev` only. `prod` still serves its old snapshot, which needs no token:

```bash
TOKEN="" STAGE=/prod ./call.sh GET "/notes/$NOTE_ID"
```

Deploy to `prod`:

```bash
./deploy-api.sh prod
```

Make the same call again:

```bash
TOKEN="" STAGE=/prod ./call.sh GET "/notes/$NOTE_ID"
```

The first call returns 200, and the second returns 401. A security change protects a stage only after you deploy it there.

- [ ] You saw 401 and 403, and can explain the difference
- [ ] Only a signed request can delete a note

> **Exam link:** in the same account, an IAM caller needs an `Allow` from **either** their own policy or the API's resource policy. From another account, they need it from **both**.

## Level 7: Limit how often they call

**Goal:** give a client a key with a quota, and see a 429.

An **API key** says which client is calling. A **usage plan** sets how fast, and how often, that client may call.

> An API key is **not** a security control. It identifies a client for limits and billing. That is why this route still needs the token.

### Step 7.1: Create a key and a small quota

Require a key for `POST /notes`:

```bash
aws apigateway update-method --rest-api-id "$API_ID" --resource-id "$NOTES_ID" \
  --http-method POST --query apiKeyRequired \
  --patch-operations op=replace,path=/apiKeyRequired,value=true
```

Deploy the API:

```bash
./deploy-api.sh
```

Create a key, and read its value:

```bash
KEY_ID=$(aws apigateway create-api-key --name dva-lab-client --enabled \
  --query id --output text)
API_KEY=$(aws apigateway get-api-key --api-key "$KEY_ID" --include-value \
  --query value --output text)
```

Create a plan with a small quota:

```bash
PLAN_ID=$(aws apigateway create-usage-plan --name dva-lab-free \
  --api-stages "apiId=${API_ID},stage=dev" \
  --throttle burstLimit=5,rateLimit=2 --quota limit=5,period=DAY \
  --query id --output text)
```

Add the key to the plan:

```bash
aws apigateway create-usage-plan-key --usage-plan-id "$PLAN_ID" \
  --key-id "$KEY_ID" --key-type API_KEY --query type
```

Keep the values in `lab.env`, and give the key a minute to become active:

```bash
echo "export API_KEY=$API_KEY KEY_ID=$KEY_ID PLAN_ID=$PLAN_ID" >> lab.env
sleep 60
```

- `rateLimit` is the steady number of requests per second. `burstLimit` is how many can arrive at once.
- `quota` is the total for each day, week or month.

### Step 7.2: Use it up

Call it without the key:

```bash
./call.sh POST /notes -d '{"title": "No key"}'
```

Load the key, then send eight notes:

```bash
source lab.env
for i in 1 2 3 4 5 6 7 8; do
  ./call.sh POST /notes -d "{\"title\": \"Note $i\"}" | tail -n 1
done
```

Without a key you get 403 and `Forbidden`. With it, about five calls return 201, and then you see **429**. If a new key returns 403, wait another minute. Limits are applied on a best-effort basis, so a few extra calls may get through.

Now give the client a bigger plan, and set a limit for the whole stage:

Raise the client's quota to 1,000 a day:

```bash
aws apigateway update-usage-plan --usage-plan-id "$PLAN_ID" --query quota \
  --patch-operations op=replace,path=/quota/limit,value=1000
```

Set the limit for the stage:

```bash
aws apigateway update-stage --rest-api-id "$API_ID" --stage-name dev \
  --query "methodSettings" --patch-operations \
  'op=replace,path=/*/*/throttling/rateLimit,value=20' \
  'op=replace,path=/*/*/throttling/burstLimit,value=10'
```

Wait a minute, then try again:

```bash
sleep 60
./call.sh POST /notes -d '{"title": "Back in business"}'
```

- [ ] You used up the quota, saw a 429, and raised the limit

> **Exam link:** a client that gets a 429 should wait and retry with **exponential backoff and jitter**. "Different limits for each customer" means API keys and usage plans, which only REST APIs have.

## Level 8: Accept slow work without a function

**Goal:** put a request straight onto a queue, and answer at once.

Importing many notes could take longer than the 29-second integration timeout. So accept the job, reply **202 Accepted**, and do the work later. API Gateway can call SQS itself, with no function in between.

```flow
Client sends `POST /imports`
API Gateway checks it and puts it on the **queue**
The client gets 202 straight away
The **importer** function reads the queue and saves the notes
```

### Step 8.1: Create the queues

Create the dead-letter queue first:

```bash
aws sqs create-queue --queue-name dva-lab-imports-dlq
```

Write the settings of the main queue:

```bash
cat > imports-queue.json <<EOF
{
  "VisibilityTimeout": "60",
  "RedrivePolicy": "{\"deadLetterTargetArn\":\"arn:aws:sqs:${AWS_REGION}:${ACCOUNT_ID}:dva-lab-imports-dlq\",\"maxReceiveCount\":\"3\"}"
}
EOF
```

Create the main queue:

```bash
aws sqs create-queue --queue-name dva-lab-imports \
  --attributes file://imports-queue.json
```

A message that fails three times moves to the dead-letter queue, `dva-lab-imports-dlq`.

### Step 8.2: Let API Gateway send messages

API Gateway needs a role of its own. Save this as `gateway-trust.json`:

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

Write a policy that allows sending to this queue only:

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

Create a role for API Gateway:

```bash
aws iam create-role --role-name dva-lab-gateway-role \
  --assume-role-policy-document file://gateway-trust.json --query Role.Arn
```

Attach the policy to it:

```bash
aws iam put-role-policy --role-name dva-lab-gateway-role \
  --policy-name send-imports --policy-document file://send-policy.json
```

### Step 8.3: Add the route

Save this as `import-model.json`:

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

Create the path `/imports`:

```bash
IMPORTS_ID=$(aws apigateway create-resource --rest-api-id "$API_ID" \
  --parent-id "$ROOT_ID" --path-part imports --query id --output text)
```

Create the model:

```bash
aws apigateway create-model --rest-api-id "$API_ID" --name Import \
  --content-type application/json --schema file://import-model.json --query name
```

Add the `POST` method, with the authoriser and the validator:

```bash
aws apigateway put-method --rest-api-id "$API_ID" --resource-id "$IMPORTS_ID" \
  --http-method POST --authorization-type CUSTOM --authorizer-id "$AUTHORIZER_ID" \
  --request-validator-id "$VALIDATOR_ID" \
  --request-models application/json=Import --query httpMethod
```

Write the settings of the integration:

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

Create the integration:

```bash
aws apigateway put-integration --cli-input-json file://import-integration.json \
  --query type
```

This is a **non-proxy** integration (`AWS`, not `AWS_PROXY`), so you decide what is sent on:

- The **mapping template** turns the client's JSON into the form that SQS expects. `$input.body` is the body, and `$util.urlEncode` makes it safe to put in a form.
- `NEVER` refuses any content type without a template, with a 415.
- `credentials` is the role that API Gateway uses to call SQS.

You also decide what comes back. Save this as `accepted.json`:

```json
{
  "application/json": "{\"status\": \"accepted\", \"importId\": \"$context.requestId\"}"
}
```

Allow the status code 202:

```bash
aws apigateway put-method-response --rest-api-id "$API_ID" \
  --resource-id "$IMPORTS_ID" --http-method POST --status-code 202
```

Send your answer when SQS accepts the message:

```bash
aws apigateway put-integration-response --rest-api-id "$API_ID" \
  --resource-id "$IMPORTS_ID" --http-method POST --status-code 202 \
  --selection-pattern '2\d{2}' --response-templates file://accepted.json
```

The pattern matters. Only a 2xx answer from SQS becomes a 202. Without it, a failed `SendMessage` would also look like a success.

### Step 8.4: Write the importer

::: python
Save this as `worker.py`:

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
Save this as `worker.mjs`:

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
Save this as `src/bin/dva-lab-importer.rs`:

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

SQS can deliver a message more than once. Each note's ID comes from the message ID and its position, so a repeat writes the same notes again and creates no duplicates.

Create a role for the importer:

```bash
aws iam create-role --role-name dva-lab-importer-role \
  --assume-role-policy-document file://trust.json --query Role.Arn
```

Let it read from a queue and write logs:

```bash
aws iam attach-role-policy --role-name dva-lab-importer-role \
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaSQSQueueExecutionRole
```

Write a policy that allows saving notes:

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

Attach it to the role:

```bash
aws iam put-role-policy --role-name dva-lab-importer-role \
  --policy-name save-notes --policy-document file://import-policy.json
```

Package the code:

```bash
./build.sh
```

Create the function, once the new role is ready:

```bash
sleep 10
aws lambda create-function --function-name dva-lab-importer \
  --runtime "$RUNTIME" --architectures arm64 --handler worker.handler \
  --role "arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-importer-role" \
  --zip-file fileb://dist/dva-lab-importer.zip --timeout 10 --memory-size 256 \
  --environment "Variables={TABLE_NAME=dva-lab-notes}" --query FunctionArn
```

Wait until it is active:

```bash
aws lambda wait function-active-v2 --function-name dva-lab-importer
```

Connect the queue to the function:

```bash
aws lambda create-event-source-mapping --function-name dva-lab-importer \
  --event-source-arn "arn:aws:sqs:${AWS_REGION}:${ACCOUNT_ID}:dva-lab-imports" \
  --batch-size 1 --query State
```

`--batch-size 1` gives the function one import at a time, so one bad import can't hold up another.

### Step 8.5: Send an import

Deploy the API:

```bash
./deploy-api.sh
```

Send an import with two notes:

```bash
./call.sh POST /imports \
  -d '{"notes": [{"title": "Imported one"}, {"title": "Imported two"}]}'
```

Send an empty import:

```bash
./call.sh POST /imports -d '{"notes": []}'
```

Send plain text instead of JSON:

```bash
./call.sh POST /imports -H "Content-Type: text/plain" -d 'hello'
```

Wait half a minute, then look in the table:

```bash
sleep 30
aws dynamodb scan --table-name dva-lab-notes --output text \
  --filter-expression "begins_with(title, :start)" \
  --expression-attribute-values '{":start": {"S": "Imported"}}' \
  --query "Items[].title.S"
```

The first call returns 202 at once, and both notes appear in the table a few seconds later. The empty import returns 400.

- [ ] The client got 202, and the notes arrived afterwards
- [ ] You can explain why this route has no function

> **Exam link:** for work that takes longer than the integration timeout, don't raise the Lambda timeout. Return 202, and process the job through SQS or Step Functions.

## Level 9: Call it from a web page

**Goal:** cause a CORS error, and fix all of it.

A browser lets a page call its own site freely. A call to a **different origin** (another domain, port or protocol) needs that server's permission, given through CORS headers. Tools such as `curl` don't check, which is why an API can work in the terminal and fail in a page.

### Step 9.1: Make a small page

Save this as `page.html`:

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

The page never stores the token, and you should never write one into a page's code: every visitor could read it.

Open a **second terminal** in the same folder and start any small web server on port 8000. For example, `python3 -m http.server 8000 --bind 127.0.0.1`, or `npx http-server -p 8000 -a 127.0.0.1`. Then open `http://localhost:8000/page.html`. This command prints the three values to paste into it:

```bash
echo "${API_URL}/dev"
echo "$TOKEN"
echo "$API_KEY"
```

Press **Save**. The page says that the browser blocked the call, and the developer tools (F12) mention CORS.

### Step 9.2: See what the browser sees

Before a call like this, the browser sends a **preflight** request with the method `OPTIONS`. Send one yourself:

```bash
TOKEN="" API_KEY="" ./call.sh OPTIONS /notes -i \
  -H "Origin: http://localhost:8000" \
  -H "Access-Control-Request-Method: POST"
```

It returns 403, because there is no `OPTIONS` method.

### Step 9.3: Answer the preflight

A mock integration is ideal here, since no code has to run. Save this as `add-cors.sh`:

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

Save this as `cors-headers.json`:

```json
{
  "method.response.header.Access-Control-Allow-Origin": "'http://localhost:8000'",
  "method.response.header.Access-Control-Allow-Methods": "'GET,POST,PUT,OPTIONS'",
  "method.response.header.Access-Control-Allow-Headers": "'Content-Type,Authorization,X-Api-Key'"
}
```

The preflight must have **no authorisation**, because a browser never sends a token with it. The single quotes inside the values mark fixed text.

Add it to both paths:

```bash
chmod +x add-cors.sh
./add-cors.sh "$NOTES_ID"
./add-cors.sh "$NOTE_PATH_ID"
```

Deploy the API:

```bash
./deploy-api.sh
```

Press **Save** again. It is still blocked, but look at the table: the note **was** saved. The preflight passed and the call ran, but the answer had no CORS header, so the browser hid it from the page.

### Step 9.4: Add the header to every answer

With a proxy integration, the header on the real answer is the function's job. The code from Level 3 adds it when `ALLOWED_ORIGIN` is set:

```bash
aws lambda update-function-configuration --function-name dva-lab-notes \
  --environment "Variables={TABLE_NAME=dva-lab-notes,ALLOWED_ORIGIN=http://localhost:8000}" \
  --query Environment
```

Wait for the update to finish:

```bash
aws lambda wait function-updated-v2 --function-name dva-lab-notes
```

Errors from API Gateway itself never reach the function, so they need the header too. Otherwise the page would see a CORS error where the real problem is a 401 or a 429:

```bash
for type in DEFAULT_4XX DEFAULT_5XX; do
  aws apigateway put-gateway-response --rest-api-id "$API_ID" \
    --response-type "$type" --query responseType --response-parameters \
    "{\"gatewayresponse.header.Access-Control-Allow-Origin\": \"'http://localhost:8000'\"}"
done
```

Add it to the answer for a bad body too:

```bash
aws apigateway put-gateway-response --rest-api-id "$API_ID" \
  --response-type BAD_REQUEST_BODY --status-code 400 --query responseType \
  --response-templates file://bad-body.json --response-parameters \
  "{\"gatewayresponse.header.Access-Control-Allow-Origin\": \"'http://localhost:8000'\"}"
```

Deploy the API:

```bash
./deploy-api.sh
```

Send a good note:

```bash
./call.sh POST /notes -i -d '{"title": "From the terminal"}' | grep -iE '^(access-control|HTTP)'
```

Send one without a token:

```bash
TOKEN="" ./call.sh POST /notes -i -d '{"title": "x"}' | grep -iE '^(access-control|HTTP)'
```

Send one without a title:

```bash
./call.sh POST /notes -i -d '{}' | grep -iE '^(access-control|HTTP)'
```

`BAD_REQUEST_BODY` has its own response from Level 4, and it doesn't take anything from `DEFAULT_4XX`. All three calls should now show the header. Press **Save** in the page once more, then try it with an empty title. You see 201, then a readable 400. Stop the web server with Ctrl+C.

- [ ] The page can save a note
- [ ] The page can also read an error message

> **Exam link:** "works in curl, fails in the browser" means CORS. With a REST API and a proxy integration, the **function** returns the header on real answers. With an HTTP API, API Gateway adds it from one setting.

## Level 10: Watch it work

**Goal:** find out which requests fail, and whether the API or the backend is slow.

### Step 10.1: Let API Gateway write logs

One role serves every API in a Region, so first check whether your account already has one:

```bash
LOG_ROLE=$(aws apigateway get-account --query cloudwatchRoleArn --output text)
echo "$LOG_ROLE"
```

`None` means that there isn't one. The next command creates it only in that case, and notes that it did, so that the clean-up never removes a role that something else needs:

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

### Step 10.2: Turn on access logs

An **access log** has one line for each request, with the fields you choose. An **execution log** describes every step inside API Gateway, which is useful for finding faults. This turns on access logs, execution logs for errors only, and X-Ray tracing:

Create a log group:

```bash
aws logs create-log-group --log-group-name dva-lab-api-access
```

Keep its logs for 7 days:

```bash
aws logs put-retention-policy --log-group-name dva-lab-api-access --retention-in-days 7
```

Write the stage's log settings:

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

Apply them to `dev`, and wait a minute:

```bash
aws apigateway update-stage --rest-api-id "$API_ID" --stage-name dev \
  --patch-operations file://logging.json --query accessLogSettings.destinationArn
sleep 60
```

Never log the `Authorization` header or whole request bodies, which can contain secrets and personal data.

### Step 10.3: Ask the logs a question

Read your note three times:

```bash
for i in 1 2 3; do ./call.sh GET "/notes/$NOTE_ID" | tail -n 1; done
```

Ask for a note that doesn't exist:

```bash
./call.sh GET /notes/no-such-note
```

Call without a token:

```bash
TOKEN="" ./call.sh GET "/notes/$NOTE_ID"
```

Save this as `query.txt`:

```sql
filter ispresent(route)
| stats count() as requests, avg(`total`) as totalMs, avg(backend) as backendMs by route, status
```

`total` is a reserved word in this query language, so it needs backticks. Without them, the average is empty.

Wait a minute for the logs, then start the query:

```bash
sleep 60
QUERY_ID=$(aws logs start-query --log-group-name dva-lab-api-access \
  --start-time $(($(date +%s) - 1800)) --end-time $(date +%s) \
  --query-string file://query.txt --query queryId --output text)
```

Give the query a few seconds, then read the results:

```bash
sleep 5
aws logs get-query-results --query-id "$QUERY_ID" --query results --output text
```

You should see three groups for `GET /notes/{id}`: 200, 404 and 401. The 401 has no backend time, because API Gateway answered it alone.

- **total** is the time from receiving the request to answering it (`responseLatency`).
- **backend** is the part spent waiting for the integration (`integrationLatency`).
- If both are high, look at the function. If only the total is high, look at API Gateway, such as a slow authoriser.

### Step 10.4: Raise an alarm

Create the alarm:

```bash
aws cloudwatch put-metric-alarm --alarm-name dva-lab-api-errors \
  --namespace AWS/ApiGateway --metric-name 5XXError \
  --dimensions Name=ApiName,Value=dva-lab-notes Name=Stage,Value=dev \
  --statistic Sum --period 60 --evaluation-periods 1 \
  --threshold 1 --comparison-operator GreaterThanOrEqualToThreshold \
  --treat-missing-data notBreaching
```

Check that it exists:

```bash
aws cloudwatch describe-alarms --alarm-names dva-lab-api-errors \
  --query "MetricAlarms[0].MetricName" --output text
```

It watches for faults on your side. Alarms on 4xx errors are noisy, because callers cause them. A real alarm would also notify someone through an SNS topic.

### Should you turn on caching?

A REST API stage can keep answers and return them without calling the backend.

| | Value |
| --- | --- |
| Methods cached by default | `GET` only |
| Default time to live | 300 seconds |
| Maximum time to live | 3,600 seconds; 0 turns caching off |
| Cost | By the hour, for the cache size you choose |

It suits data that many callers read and that rarely changes. If the answer depends on a header or a query string, add it to the **cache key**, or one user may see another's answer. It isn't used in this lab because of the hourly charge.

- [ ] Your query separated successful calls, missing notes and missing tokens

> **Exam link:** compare the `Latency` and `IntegrationLatency` metrics to decide whether API Gateway or the backend is slow.

## Level 11: The same function behind an HTTP API

**Goal:** build the simpler, cheaper kind of API, and know when to choose it.

### Step 11.1: Create it

Create the API, and keep its ID in `lab.env`:

```bash
HTTP_API_ID=$(aws apigatewayv2 create-api --name dva-lab-http \
  --protocol-type HTTP --query ApiId --output text \
  --cors-configuration AllowOrigins=http://localhost:8000,AllowMethods=GET,AllowHeaders=authorization)
echo "export HTTP_API_ID=$HTTP_API_ID" >> lab.env
```

Create an integration with the function's `dev` alias:

```bash
FUNCTION_ARN="arn:aws:lambda:${AWS_REGION}:${ACCOUNT_ID}:function:dva-lab-notes:dev"
INTEGRATION_ID=$(aws apigatewayv2 create-integration --api-id "$HTTP_API_ID" \
  --integration-type AWS_PROXY --integration-uri "$FUNCTION_ARN" \
  --payload-format-version 1.0 --query IntegrationId --output text)
```

Add a route that only AWS identities may call:

```bash
aws apigatewayv2 create-route --api-id "$HTTP_API_ID" \
  --route-key 'GET /notes/{id}' --authorization-type AWS_IAM \
  --target "integrations/$INTEGRATION_ID" --query RouteKey
```

Create a stage that deploys every change by itself:

```bash
aws apigatewayv2 create-stage --api-id "$HTTP_API_ID" \
  --stage-name '$default' --auto-deploy --query StageName
```

Let this API call the function:

```bash
aws lambda add-permission --function-name dva-lab-notes --qualifier dev \
  --statement-id allow-http-api --action lambda:InvokeFunction \
  --principal apigateway.amazonaws.com \
  --source-arn "arn:aws:execute-api:${AWS_REGION}:${ACCOUNT_ID}:${HTTP_API_ID}/*/*/notes*" \
  --query Statement
sleep 5
```

- A **route** joins the method and path in one step. CORS is one setting.
- `--auto-deploy` makes changes live by themselves. The `$default` stage has no name in the address.
- HTTP APIs have **no resource policy**, so your address check doesn't exist here. The route requires IAM from the moment it is created.
- The event has two formats. `1.0` has the same shape as a REST API's, so your function works unchanged. New projects usually choose `2.0`, which is simpler but names things differently, such as `requestContext.http.method`.

### Step 11.2: Call it

Save the new API's address. This prints nothing:

```bash
HTTP_URL="https://${HTTP_API_ID}.execute-api.${AWS_REGION}.amazonaws.com"
```

Call it without a signature:

```bash
API_URL="$HTTP_URL" STAGE="" TOKEN="" ./call.sh GET "/notes/$NOTE_ID"
```

Call it with a signature:

```bash
API_URL="$HTTP_URL" STAGE="" ./signed-call.sh GET "/notes/$NOTE_ID"
```

You should see 403, then 200 with the same note.

### Which one should you choose?

| You need | REST API | HTTP API |
| --- | --- | --- |
| The lowest price for a simple proxy | No | Yes |
| Automatic deployment | No | Yes |
| Lambda, IAM and JWT authorisers | Yes | Yes |
| API keys, usage plans and per-client limits | Yes | No |
| Request validation and body mapping templates | Yes | No |
| Caching, canary releases and custom gateway responses | Yes | No |
| Resource policies, AWS WAF and private endpoints | Yes | No |

For two-way messages, such as chat or a live dashboard, there is a third kind: the **WebSocket API**.

### Your own domain name

Customers should call `api.example.com`, not a long AWS address. For that, API Gateway needs a **custom domain name** and a free certificate from AWS Certificate Manager (ACM):

| Endpoint | The certificate must be in |
| --- | --- |
| Regional | The **same Region** as the API |
| Edge-optimised | **`us-east-1`**, because CloudFront uses it |

A **base path mapping** then connects a path such as `/notes` with an API and a stage. A **private** API isn't on the internet at all: clients reach it through an interface VPC endpoint, and its resource policy must allow them.

- [ ] The same function answered through both APIs

> **Exam link:** "lowest cost, simple proxy to Lambda" points to an HTTP API. If the question names a feature that only the REST column has, choose a REST API.

## Level 12: Rebuild it with AWS SAM

**Goal:** describe the API in one file, and create it with one command.

### Step 12.1: Write the template

It works for every language, because it uses the zip files that you already build. Save this as `template.yaml`:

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

Compare it with what you did by hand:

- Each `Events` entry creates a resource, a method, an integration **and** the Lambda permission.
- `DefaultAuthorizer` protects every route, unless a route says otherwise. `Delete` uses IAM. `InvokeRole: NONE` keeps the function's own permission in charge, so callers don't need permission to call Lambda.
- `Cors` creates the `OPTIONS` methods. The function still adds the header to real answers.
- SAM deploys the API each time its definition changes, so you can't forget to.

The `/imports` route isn't here, because SAM events cover Lambda functions only. To include it, you would write the API as an OpenAPI document in `DefinitionBody`.

### Step 12.2: Check and deploy

Package the code:

```bash
./build.sh
```

Check the template for mistakes:

```bash
sam validate --lint --region "$AWS_REGION"
```

Look up your own internet address and save it. This prints nothing:

```bash
MY_IP=$(curl -s https://checkip.amazonaws.com)
```

Deploy the stack, for your address only:

```bash
sam deploy --stack-name dva-lab-api --region "$AWS_REGION" \
  --parameter-overrides "Runtime=$RUNTIME" "AllowedIp=${MY_IP}/32" "TokenHash=$TOKEN_HASH" \
  --resolve-s3 --capabilities CAPABILITY_IAM --no-confirm-changeset
```

Find the new API's address and save it. This prints nothing:

```bash
SAM_URL=$(aws cloudformation describe-stacks --stack-name dva-lab-api \
  --query "Stacks[0].Outputs[0].OutputValue" --output text)
```

Save a note through the new API:

```bash
API_URL="$SAM_URL" STAGE="" ./call.sh POST /notes -d '{"title": "From SAM"}'
```

Send a note without a title:

```bash
API_URL="$SAM_URL" STAGE="" ./call.sh POST /notes -d '{}'
```

You should see 201, then 400 from the validator. One file now describes what took you eleven levels, and you can create the same API in another account in minutes.

- [ ] One command created the API, its functions and its table
- [ ] You can find the validator, the authoriser and the resource policy in the template

> **Exam link:** `AWS::Serverless::Api` is a REST API, and `AWS::Serverless::HttpApi` is an HTTP API. In a function's events, the matching types are `Api` and `HttpApi`.

## When something goes wrong

| What you see | Likely cause | What to do |
| --- | --- | --- |
| 403 `Missing Authentication Token` | The path or method isn't on that stage, or an IAM route got an unsigned request | Check the address, then deploy the API |
| 403 `Forbidden` | No such stage, or a missing or wrong API key | Check the stage name. A new key can take a few minutes |
| 403 with `explicit deny` | Your internet address changed, or the authoriser refused the token | See the note below this table |
| 401 `Unauthorized` | The `Authorization` header is missing | Run `source lab.env`, so that `TOKEN` is set |
| 400 `Invalid request body` | The body doesn't match the model | Compare it with `note-model.json` |
| 429 | Over the rate limit or the quota | Slow down, or raise the usage plan's limit |
| 500 before the function runs | API Gateway may not invoke the function or alias | Run `test-invoke-method`, then add the permission |
| 502 | The function failed or returned the wrong format | Read the function's log. `body` must be text |
| 504 | The backend took longer than the integration timeout | Make it faster, or return 202 and use a queue |
| A change has no effect | The REST API wasn't deployed | Run `./deploy-api.sh` |
| `CloudWatch Logs role ARN must be set` | The account has no logging role | Do Step 10.1, wait, then try again |

If your internet address changed, open the API in the console and choose **Resource policy**. Replace the old address with the one from `curl -s https://checkip.amazonaws.com`, save, and deploy the API to both stages.

## Clean up

Run this from the `~/dva-api-lab` folder. It deletes only what the lab created. If you skipped a level, ignore the "not found" messages for it.

### Step 1: Delete the SAM system

```bash
source lab.env
sam delete --stack-name dva-lab-api --region "$AWS_REGION" --no-prompts
```

### Step 2: Delete the APIs, the key and the plan

A usage plan can be deleted only after its stage is removed from it.

```bash
aws apigateway update-usage-plan --usage-plan-id "$PLAN_ID" --query name \
  --patch-operations "op=remove,path=/apiStages,value=${API_ID}:dev"
aws apigateway delete-usage-plan --usage-plan-id "$PLAN_ID"
aws apigateway delete-api-key --api-key "$KEY_ID"
aws apigateway delete-rest-api --rest-api-id "$API_ID"
aws apigatewayv2 delete-api --api-id "$HTTP_API_ID"
```

### Step 3: Delete the functions, queues and table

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

### Step 4: Delete the logs, the alarm and the roles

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

The account's logging role is cleared only if this lab created it. Some execution log groups may not exist, so ignore a "not found" message for them.

### Step 5: Check that nothing is left

```bash
aws apigateway get-rest-apis --query "items[?starts_with(name, 'dva-lab')].name"
aws apigatewayv2 get-apis --query "Items[?starts_with(Name, 'dva-lab')].Name"
aws lambda list-functions \
  --query "Functions[?starts_with(FunctionName, 'dva-lab')].FunctionName"
aws iam list-roles --query "Roles[?starts_with(RoleName, 'dva-lab')].RoleName"
rm lab.env
```

All four should come back empty, unless you still have resources from another lab. The last command deletes the file that held your token and key.

- [ ] No lab APIs, functions or roles are left
- [ ] You checked the billing page a day later

## Flashcards

- When does a change to a REST API go live? :: When you deploy it to a stage.
- What two things can `Missing Authentication Token` mean? :: The path or method isn't on that stage, or an IAM-protected route got an unsigned request.
- API Gateway returns 500 and the function has no log. What is likely? :: API Gateway has no permission to invoke the function or its alias.
- What causes a 502 with a Lambda proxy integration? :: The function failed, or its answer had the wrong format, such as a body that isn't text.
- Which feature rejects a bad body before the function runs? :: Request validation, with a model, on a REST API.
- How can each stage call a different Lambda alias? :: Put a stage variable in the integration's function ARN.
- A Lambda authoriser caches its policy. What should the policy cover? :: Every path that the caller may use, not only the one that was called.
- What is an API key for? :: Identifying a client for a usage plan. It isn't a security control.
- What should an API return for work that takes longer than its timeout? :: 202 Accepted, with the work done later through a queue or Step Functions.
- Who adds the CORS header with a REST API and a proxy integration? :: The function on real answers, and gateway responses on API Gateway's own errors.
- `Latency` is high and `IntegrationLatency` is low. Where is the problem? :: In API Gateway, such as a slow authoriser, not in the backend.
- Which API type has no resource policies? :: HTTP API.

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

A developer adds a `GET /reports` method to a REST API. It works with the test feature in the console, but clients that call the stage's URL get a 403 response with the message `Missing Authentication Token`. The method doesn't use authorisation.

What should the developer do?

- A. Create an API key and send it in the `x-api-key` header
- B. Deploy the API to the stage
- C. Attach a Lambda authoriser to the method
- D. Increase the stage's throttling limits

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The console tests the current settings, but a stage serves its last deployment, which doesn't contain the new method. For an unknown path or method, API Gateway returns this misleading message. A missing API key returns `Forbidden`, and only if the method requires one. An authoriser would add a restriction, not fix the route. Throttling returns 429.

</details>

## Question 2

**Domain:** Security
**Topic:** Lambda authorisers

A REST API uses a Lambda authoriser with caching turned on. A user calls `GET /orders` successfully. A few seconds later the same user calls `GET /invoices` with the same token and gets a 403. Both are allowed for this user. The authoriser returns a policy whose `Resource` is the `methodArn` from the event.

What is the BEST fix?

- A. Return a policy that covers all the paths the user may call
- B. Increase the authoriser's timeout
- C. Add the token to a usage plan
- D. Give the authoriser's execution role the `execute-api:Invoke` permission

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** API Gateway caches the policy for the token and reuses it on the second call. That policy allows only `/orders`, so `/invoices` is refused. A policy for every allowed path works with the cache. The authoriser didn't time out. Usage plans use API keys and don't authorise. The execution role controls what the authoriser can do, not what the user can call.

</details>

## Question 3

**Domain:** Development with AWS Services
**Topic:** Asynchronous APIs

A REST API starts a report that takes about 2 minutes to create. Clients get a 504 response after 29 seconds, although the Lambda function finishes successfully. Clients don't need the report immediately.

Which solution is the MOST suitable?

- A. Increase the Lambda function's timeout to 5 minutes
- B. Turn on API caching for the method
- C. Move the API to an HTTP API, which has no timeout
- D. Put the request on an SQS queue, return 202, and process it from the queue

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** The integration timeout ends the wait, not the function's timeout, so the work should happen after the client has its answer. The function already finishes, so a longer Lambda timeout changes nothing. Caching helps repeated reads, not the first slow call. An HTTP API has an integration timeout of at most 30 seconds.

</details>

## Question 4

**Domain:** Troubleshooting and Optimization
**Topic:** CORS

A web page at `https://shop.example.com` calls a REST API with a Lambda proxy integration. The `OPTIONS` preflight succeeds. Successful calls work, but when a token expires, the browser reports a CORS error instead of the API's 401 response.

What should the developer do?

- A. Add the `Access-Control-Allow-Origin` header to the API's 4XX gateway response
- B. Require the token on the `OPTIONS` method
- C. Return the header from the Lambda function when the token has expired
- D. Change the page so that it doesn't send the `Origin` header

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** API Gateway returns the 401 itself, before the function runs, so the function can't add the header. A gateway response can. Without the header, the browser hides the real status from the page. Browsers don't send tokens with a preflight, so requiring one would break every call. The browser sets `Origin`, and a page can't remove it.

</details>

## Question 5

**Domain:** Testing and Deployment
**Topic:** Stages and aliases

A team has one REST API with the stages `test` and `prod`. Each stage must call a different alias of the same Lambda function. The team created the aliases and used `${stageVariables.alias}` in the integration. Calls to both stages now return 500, and the function has no new log entries.

Which TWO things should the team check? (Select TWO.)

- A. That each stage defines the `alias` stage variable
- B. That the function has provisioned concurrency
- C. That each alias's resource-based policy allows API Gateway to invoke it
- D. That the API has a usage plan for each stage
- E. That the function's execution role allows `lambda:InvokeFunction`

<details>
<summary>Answer</summary>

**Answer:** A, C

**Explanation:** Without the variable, API Gateway can't work out which alias to call. Each alias also needs its own permission, because a permission on the function doesn't cover its aliases. Provisioned concurrency only reduces cold starts. Usage plans limit clients. The execution role covers what the function itself calls, not who can call it.

</details>
