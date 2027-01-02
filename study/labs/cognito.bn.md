# Cognito ল্যাব: শূন্য থেকে অ্যাডভান্সড

**Domains:** Security, Development with AWS Services, Troubleshooting and Optimization

এই ল্যাবে ছোট একটি notes service-এ sign-up ও sign-in যোগ করবেন। Ana ও Ben শুধু নিজের নিজের note দেখবেন, administrator সবগুলো দেখবেন, আর অচেনা কেউ কিছুই দেখবে না। শুরু করবেন একটি user pool দিয়ে, তার token-এর ভেতরে তাকাবেন, আর API Gateway-কে সেগুলো যাচাই করতে দেবেন। তারপর sign-up-এর সময় নিজের code চালাবেন, আর user-দের নিজেদের file-এর জন্য temporary AWS credentials দেবেন। Code আছে **Python, Node.js ও Rust**-এ, আপনার পছন্দেরটি বেছে নিন।

```flow
**লেভেল 1 থেকে 2:** user, sign-in, আর token-এর ভেতরে কী আছে
**লেভেল 3 থেকে 5:** token, মালিক ও group যাচাই করে এমন API
**লেভেল 6:** sign-up-এ আপনার নিজের নিয়ম
**লেভেল 7:** user ও অতিথিদের AWS credentials
**লেভেল 8 থেকে 9:** তিন ধরনের authorisation-সহ REST API, আর একটি firewall
**লেভেল 10 থেকে 11:** sign-out, কর্মীদের sign-in, আর কোন কাজে কোন tool
**লেভেল 12:** একটি AWS SAM template থেকে একই system
```

## Objectives

- [ ] User pool ও app client তৈরি করা, এবং user-দের sign-up ও sign-in করানো
- [ ] ID, access ও refresh token আলাদা করে চেনা, আর কোনটি কীসের জন্য তা জানা
- [ ] JWT authoriser দিয়ে HTTP API সুরক্ষিত করা
- [ ] User-এর পরিচয় যাচাই করা claim থেকে নেওয়া, কখনো request থেকে নয়
- [ ] Group ও scope দিয়ে user কী করতে পারবে তা সীমিত করা
- [ ] Sign-up-এর সময় একটি Lambda trigger চালানো
- [ ] Identity pool দিয়ে token-এর বদলে temporary AWS credentials নেওয়া
- [ ] Cognito, নিজের যাচাই ও IAM দিয়ে REST API সুরক্ষিত করা
- [ ] AWS WAF দিয়ে আক্রমণ, address ও request-এর বন্যা আটকানো
- [ ] কর্মীদের জন্য কখন Cognito নয়, IAM Identity Center লাগে, বলা
- [ ] Sign-out কী করে আর কী করে না, ব্যাখ্যা করা

## লেভেল 0: প্রস্তুতি

### যা যা লাগবে

- শেখার জন্য আলাদা একটি AWS account। যে account-এ আসল system চলে, সেটি কখনো নয়।
- এমন একটি IAM identity, যা Cognito, Lambda, API Gateway, DynamoDB, S3, AWS WAF, IAM role ও log পরিচালনা করতে পারে। Root user ব্যবহার করবেন না।
- AWS CLI version 2, `curl`, `zip`, `openssl`, এবং bash বা zsh চলে এমন terminal। Windows-এ WSL ব্যবহার করুন।
- শুধু লেভেল 12-এর জন্য [AWS SAM CLI](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html)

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

> **খরচ:** প্রায় শূন্য। Lite ও Essentials plan-এ যারা সরাসরি sign-in করেন, মাসে এমন প্রথম 10,000 সক্রিয় user-এর জন্য Cognito ফ্রি। নতুন user pool Essentials ব্যবহার করে। Plus plan-এ কোনো free tier নেই, তাই এখানে সেটি বেছে নেবেন না। অন্য service-গুলো মাত্র কয়েকটি request পায়। লেভেল 9-এর firewall যতক্ষণ থাকে, ঘণ্টায় প্রায় 1 US cent খরচ হয়।

### ধাপ 0.1: একটি folder ও একটি settings file তৈরি করুন

```bash
mkdir -p ~/dva-cognito-lab
cd ~/dva-cognito-lab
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

পরীক্ষার user-রা সবাই একই random password ব্যবহার করেন, যা এই folder-এই থাকে:

```bash
umask 077
echo "export PASSWORD=Lab-$(openssl rand -hex 10)-Zz9" >> lab.env
```

পরে লাগবে এমন একটি bucket-এর নাম ঠিক করুন, আর settings load করুন:

```bash
echo "export BUCKET=dva-lab-files-$(openssl rand -hex 5)" >> lab.env
source lab.env
```

কোন identity ব্যবহার করছেন, দেখে নিন:

```bash
aws sts get-caller-identity
```

ARN-এর শেষে `:root` থাকলে থামুন এবং অন্য identity ব্যবহার করুন।

> **প্রতিবার নতুন terminal খুললে** `cd ~/dva-cognito-lab`, তারপর `source lab.env` চালান।

- [ ] Command-টি প্রত্যাশিত account ও identity দেখাচ্ছে

## লেভেল 1: Sign-up ও sign-in

**লক্ষ্য:** একটি user pool তৈরি করা, এবং তাতে প্রথম user আনা।

**User pool** হলো user-দের একটি তালিকা, যা তাদের sign-in-ও করায়। **App client** হলো এর সঙ্গে একটি application-এর সংযোগ, যেখানে user কীভাবে sign-in করতে পারবে তার নিজস্ব নিয়ম থাকে।

### ধাপ 1.1: Pool ও client তৈরি করুন

User pool তৈরি করুন, আর এর ID `lab.env`-এ রাখুন:

```bash
POOL_ID=$(aws cognito-idp create-user-pool --pool-name dva-lab-users \
  --username-attributes email --query UserPool.Id --output text)
echo "export POOL_ID=$POOL_ID" >> lab.env
```

App client তৈরি করুন, আর এর ID-ও রাখুন:

```bash
CLIENT_ID=$(aws cognito-idp create-user-pool-client --user-pool-id "$POOL_ID" \
  --client-name dva-lab-app --no-generate-secret \
  --explicit-auth-flows ALLOW_USER_PASSWORD_AUTH ALLOW_REFRESH_TOKEN_AUTH \
  --prevent-user-existence-errors ENABLED \
  --query UserPoolClient.ClientId --output text)
echo "export CLIENT_ID=$CLIENT_ID" >> lab.env
```

দুটি ID load করুন, আর দেখুন:

```bash
source lab.env
echo "$POOL_ID $CLIENT_ID"
```

- **Secret নেই:** এই client একটি web বা mobile app-এর হয়ে কাজ করে, যা secret লুকিয়ে রাখতে পারে না। Server-এর client-এ secret থাকতে পারে।
- **`ALLOW_USER_PASSWORD_AUTH`** দিয়ে terminal থেকে sign-in করা যায়। এটি HTTPS দিয়ে password Cognito-তে পাঠায়। আসল app ব্যবহার করে managed login-এর সঙ্গে **authorisation code flow ও PKCE**, অথবা SRP, যা কখনো password পাঠায় না।
- **`prevent-user-existence-errors`** ভুল password ও অজানা user, দুই ক্ষেত্রেই অচেনা মানুষকে একই উত্তর দেয়।

### ধাপ 1.2: Ana-কে sign-up করান

Ana হিসেবে sign up করুন:

```bash
aws cognito-idp sign-up --client-id "$CLIENT_ID" \
  --username ana@example.com --password "$PASSWORD" --query UserConfirmed
```

Ana হিসেবে sign in করার চেষ্টা করুন:

```bash
aws cognito-idp initiate-auth --client-id "$CLIENT_ID" --auth-flow USER_PASSWORD_AUTH \
  --auth-parameters "USERNAME=ana@example.com,PASSWORD=$PASSWORD"
```

`sign-up` একটি public operation: app এটি AWS credentials ছাড়াই call করে। Ana এখন আছেন, কিন্তু sign-in ব্যর্থ হয় `UserNotConfirmedException` দিয়ে। আসল pool ঠিকানাটি তাঁরই কি না প্রমাণ করতে email-এ একটি code পাঠাত। আমাদের pool কোনো email পাঠায় না, কারণ `example.com`-এ কেউ mail পড়ে না। তাই administrator হিসেবে Ana-কে confirm করুন:

```bash
aws cognito-idp admin-confirm-sign-up --user-pool-id "$POOL_ID" --username ana@example.com
```

Ben-কে sign up করান:

```bash
aws cognito-idp sign-up --client-id "$CLIENT_ID" \
  --username ben@example.com --password "$PASSWORD" --query UserConfirmed
```

Ben-কেও confirm করুন:

```bash
aws cognito-idp admin-confirm-sign-up --user-pool-id "$POOL_ID" --username ben@example.com
```

User-দের list দেখুন:

```bash
aws cognito-idp list-users --user-pool-id "$POOL_ID" \
  --query "Users[].[Username, UserStatus]" --output text
```

Username-গুলো email নয়, লম্বা ID। এই ID-ই user-এর **`sub`**। Ana email বদলালেও এটি কখনো বদলায় না, তাই তাঁর data-র key হিসেবে এটিই ব্যবহার করুন।

- [ ] দুজন user-ই `CONFIRMED`
- [ ] প্রথম sign-in কেন ব্যর্থ হয়েছিল, জানেন

> **পরীক্ষার জন্য:** `admin-` দিয়ে শুরু হওয়া operation-এ IAM permission লাগে, আর সেগুলোর জায়গা আপনার server-এ। `sign-up` ও `initiate-auth` একটি app call করতে পারে।

## লেভেল 2: Token-এর ভেতরে দেখুন

**লক্ষ্য:** sign-in-এর পরে Cognito একটি app-কে কী দেয়, তা দেখা।

এটি `sign-in.sh` নামে সেভ করুন:

```bash
#!/bin/bash
umask 077
tokens=$(aws cognito-idp initiate-auth --client-id "$CLIENT_ID" \
  --auth-flow USER_PASSWORD_AUTH --output text \
  --auth-parameters "USERNAME=$1@example.com,PASSWORD=$PASSWORD" \
  --query "AuthenticationResult.[IdToken, AccessToken, RefreshToken]") || exit 1
read -r id access refresh <<< "$tokens"
cat > "$1.tokens" <<EOF
ID_TOKEN="$id"
ACCESS_TOKEN="$access"
REFRESH_TOKEN="$refresh"
EOF
echo "signed in: $1"
```

এটি `show.sh` নামে সেভ করুন:

```bash
#!/bin/bash
source "$1.tokens" || exit 1
[ "$2" = id ] && token=$ID_TOKEN || token=$ACCESS_TOKEN
claims=$(echo "$token" | cut -d. -f2 | tr '_-' '/+')
while [ $(( ${#claims} % 4 )) -ne 0 ]; do claims="$claims="; done
echo "$claims" | openssl base64 -d -A | tr ',' '\n'
echo
```

Ana হিসেবে sign in করুন:

```bash
chmod +x sign-in.sh show.sh
./sign-in.sh ana
```

Ana-র ID token পড়ুন:

```bash
./show.sh ana id
```

Ana-র access token পড়ুন:

```bash
./show.sh ana access
```

কোনো key ছাড়াই দুটি token পড়লেন। JWT **signed, encrypted নয়**: সবাই পড়তে পারে, কিন্তু ধরা না পড়ে কেউ বদলাতে পারে না। দুটি তুলনা করুন:

| Claim | ID token | Access token |
| --- | --- | --- |
| `token_use` | `id` | `access` |
| `sub` | Ana-র ID | Ana-র ID |
| `email` | আছে | নেই |
| App client | `aud` | `client_id` |
| `scope` | নেই | `aws.cognito.signin.user.admin` |
| `iss` ও `exp` | User pool, আর মেয়াদ শেষের সময় | একই |

- **ID token** আপনার app-কে বলে কে sign-in করেছে।
- **Access token** API call করার জন্য। এই scope দিয়ে Ana Cognito-তে নিজের profile পড়তে ও বদলাতে পারেন।
- **Refresh token** table-এ নেই, কারণ app সেটি পড়তে পারে না। এর কাজ শুধু নতুন token আনা।

- [ ] কোন claim দুটি token আলাদা করে, খুঁজে পেয়েছেন
- [ ] Token-এ কেন গোপন কিছু রাখা যায় না, বলতে পারেন

> **পরীক্ষার জন্য:** ID ও access token default-এ 1 ঘণ্টা টেকে, আর আপনি 5 মিনিট থেকে 1 দিন পর্যন্ত বেছে নিতে পারেন। Refresh token default-এ 30 দিন টেকে।

## লেভেল 3: Token যাচাই করে এমন HTTP API

**লক্ষ্য:** আপনার code চলার আগেই API Gateway-কে দিয়ে অচেনা কাউকে ফিরিয়ে দেওয়া।

### ধাপ 3.1: Function লিখুন

::: python
এটি `notes.py` নামে সেভ করুন:

```python
import json
import os

import boto3
from boto3.dynamodb.conditions import Key

table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])


def reply(status, body):
    return {
        "statusCode": status,
        "headers": {"content-type": "application/json"},
        "body": json.dumps(body),
    }


def handler(event, context):
    claims = event["requestContext"]["authorizer"]["jwt"]["claims"]
    owner = claims["sub"]
    route = event["routeKey"]

    if route == "POST /notes":
        text = json.loads(event["body"])["text"]
        table.put_item(Item={"owner": owner, "id": event["requestContext"]["requestId"], "text": text})
        return reply(201, {"saved": text})

    if route == "GET /all-notes":
        groups = claims.get("cognito:groups", "").strip("[]").split()
        if "admins" not in groups:
            return reply(403, {"message": "Only for administrators"})
        items = table.scan()["Items"]
    else:
        items = table.query(KeyConditionExpression=Key("owner").eq(owner))["Items"]
    return reply(200, {"notes": sorted(item["text"] for item in items)})
```

এটি `build.sh` নামে সেভ করুন:

```bash
#!/bin/bash
set -e
rm -rf dist
mkdir dist
for name in notes check_sign_up who check_key; do
  if [ -f "$name.py" ]; then zip -q "dist/$name.zip" "$name.py"; fi
done
```
:::

::: node
এটি `notes.mjs` নামে সেভ করুন:

```javascript
import { DynamoDBClient } from "@aws-sdk/client-dynamodb";
import { DynamoDBDocumentClient, PutCommand, QueryCommand, ScanCommand } from "@aws-sdk/lib-dynamodb";

const table = DynamoDBDocumentClient.from(new DynamoDBClient());
const TableName = process.env.TABLE_NAME;

const reply = (statusCode, body) => ({
  statusCode,
  headers: { "content-type": "application/json" },
  body: JSON.stringify(body),
});

export const handler = async (event) => {
  const { claims } = event.requestContext.authorizer.jwt;
  const owner = claims.sub;

  if (event.routeKey === "POST /notes") {
    const { text } = JSON.parse(event.body);
    const Item = { owner, id: event.requestContext.requestId, text };
    await table.send(new PutCommand({ TableName, Item }));
    return reply(201, { saved: text });
  }

  let command = new QueryCommand({
    TableName,
    KeyConditionExpression: "#owner = :owner",
    ExpressionAttributeNames: { "#owner": "owner" },
    ExpressionAttributeValues: { ":owner": owner },
  });
  if (event.routeKey === "GET /all-notes") {
    const groups = (claims["cognito:groups"] ?? "").replace(/^\[|\]$/g, "").split(" ");
    if (!groups.includes("admins")) return reply(403, { message: "Only for administrators" });
    command = new ScanCommand({ TableName });
  }
  const { Items } = await table.send(command);
  return reply(200, { notes: Items.map(({ text }) => text).sort() });
};
```

এটি `build.sh` নামে সেভ করুন:

```bash
#!/bin/bash
set -e
rm -rf dist
mkdir dist
for name in notes check_sign_up who check_key; do
  if [ -f "$name.mjs" ]; then zip -q "dist/$name.zip" "$name.mjs"; fi
done
```
:::

::: rust
এটি `Cargo.toml` নামে সেভ করুন:

```toml
[package]
name = "dva-cognito-lab"
version = "0.1.0"
edition = "2024"

[dependencies]
aws-config = "1"
aws-sdk-dynamodb = "1"
lambda_runtime = "1"
serde_json = "1"
sha2 = "0.10"
tokio = { version = "1", features = ["macros"] }
```

এটি `src/bin/notes.rs` নামে সেভ করুন:

```rust
use aws_config::BehaviorVersion;
use aws_sdk_dynamodb::{Client, types::AttributeValue};
use lambda_runtime::{Error, LambdaEvent, run, service_fn};
use serde_json::{Value, json};

fn reply(status: u16, body: Value) -> Result<Value, Error> {
    Ok(json!({
        "statusCode": status,
        "headers": { "content-type": "application/json" },
        "body": body.to_string(),
    }))
}

async fn handler(client: &Client, table: &str, event: LambdaEvent<Value>) -> Result<Value, Error> {
    let event = event.payload;
    let context = &event["requestContext"];
    let claims = &context["authorizer"]["jwt"]["claims"];
    let owner = claims["sub"].as_str().ok_or("no sub claim")?;

    let items = match event["routeKey"].as_str() {
        Some("POST /notes") => {
            let body: Value = serde_json::from_str(event["body"].as_str().unwrap_or("{}"))?;
            let text = body["text"].as_str().ok_or("no text")?;
            let id = context["requestId"].as_str().ok_or("no request ID")?;
            client
                .put_item()
                .table_name(table)
                .item("owner", AttributeValue::S(owner.into()))
                .item("id", AttributeValue::S(id.into()))
                .item("text", AttributeValue::S(text.into()))
                .send()
                .await?;
            return reply(201, json!({ "saved": text }));
        }
        Some("GET /all-notes") => {
            let groups = claims["cognito:groups"].as_str().unwrap_or_default();
            let mut groups = groups.trim_matches(['[', ']']).split(' ');
            if !groups.any(|group| group == "admins") {
                return reply(403, json!({ "message": "Only for administrators" }));
            }
            client.scan().table_name(table).send().await?.items
        }
        _ => {
            let query = client
                .query()
                .table_name(table)
                .key_condition_expression("#owner = :owner")
                .expression_attribute_names("#owner", "owner")
                .expression_attribute_values(":owner", AttributeValue::S(owner.into()));
            query.send().await?.items
        }
    };
    let items = items.unwrap_or_default();
    let mut notes: Vec<_> = items.iter().filter_map(|item| item.get("text")?.as_s().ok()).collect();
    notes.sort();
    reply(200, json!({ "notes": notes }))
}

#[tokio::main]
async fn main() -> Result<(), Error> {
    let client = Client::new(&aws_config::load_defaults(BehaviorVersion::latest()).await);
    let table = std::env::var("TABLE_NAME")?;
    run(service_fn(|event| handler(&client, &table, event))).await
}
```

এটি `build.sh` নামে সেভ করুন:

```bash
#!/bin/bash
set -e
cargo lambda build --release --arm64 --output-format zip
rm -rf dist
mkdir dist
for name in notes check_sign_up who check_key; do
  if [ -f "src/bin/$name.rs" ]; then
    cp "target/lambda/$name/bootstrap.zip" "dist/$name.zip"
  fi
done
```

প্রথম build-এ কয়েক মিনিট লাগে, পরেরগুলো দ্রুত হয়।
:::

Function নিজে কোনো token যাচাই করে না। API Gateway তা করে ফেলেছে, আর **claim**-গুলো পাঠিয়ে দেয়। একটি note-এর মালিক সবসময় `sub` claim।

### ধাপ 3.2: Table ও function তৈরি করুন

Table তৈরি করুন:

```bash
aws dynamodb create-table --table-name dva-lab-user-notes \
  --attribute-definitions AttributeName=owner,AttributeType=S AttributeName=id,AttributeType=S \
  --key-schema AttributeName=owner,KeyType=HASH AttributeName=id,KeyType=RANGE \
  --billing-mode PAY_PER_REQUEST --query TableDescription.TableName
```

Table ready হওয়া পর্যন্ত অপেক্ষা করুন:

```bash
aws dynamodb wait table-exists --table-name dva-lab-user-notes
```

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

শুধু এই table-এর জন্য একটি policy লিখুন:

```bash
cat > notes-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["dynamodb:PutItem", "dynamodb:Query", "dynamodb:Scan"],
      "Resource": "arn:aws:dynamodb:${AWS_REGION}:${ACCOUNT_ID}:table/dva-lab-user-notes"
    }
  ]
}
EOF
```

Log লিখতে পারে এমন দুটি role তৈরি করুন। দ্বিতীয়টি লেভেল 6-এর জন্য:

```bash
for name in notes check-sign-up; do
  aws iam create-role --role-name "dva-lab-user-$name-role" \
    --assume-role-policy-document file://lambda-trust.json --query Role.Arn
  aws iam attach-role-policy --role-name "dva-lab-user-$name-role" \
    --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
done
```

Notes function-কে table ব্যবহারের permission দিন:

```bash
aws iam put-role-policy --role-name dva-lab-user-notes-role \
  --policy-name notes --policy-document file://notes-policy.json
```

Code package করুন:

```bash
chmod +x build.sh
./build.sh
```

নতুন role ready হওয়ার জন্য একটু অপেক্ষা করে function তৈরি করুন:

```bash
sleep 10
aws lambda create-function --function-name dva-lab-user-notes \
  --runtime "$RUNTIME" --architectures arm64 --handler notes.handler \
  --role "arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-user-notes-role" \
  --zip-file fileb://dist/notes.zip --timeout 15 --memory-size 256 \
  --environment "Variables={TABLE_NAME=dva-lab-user-notes}" --query FunctionName
```

Function active হওয়া পর্যন্ত অপেক্ষা করুন:

```bash
aws lambda wait function-active-v2 --function-name dva-lab-user-notes
```

### ধাপ 3.3: API ও তার authoriser তৈরি করুন

API তৈরি করুন, আর এর ID `lab.env`-এ রাখুন:

```bash
API_ID=$(aws apigatewayv2 create-api --name dva-lab-user-notes \
  --protocol-type HTTP --query ApiId --output text)
echo "export API_ID=$API_ID" >> lab.env
```

আপনার pool-এর token যাচাই করে এমন একটি authoriser যোগ করুন:

```bash
AUTHORIZER_ID=$(aws apigatewayv2 create-authorizer --api-id "$API_ID" \
  --name dva-lab-users --authorizer-type JWT \
  --identity-source '$request.header.Authorization' \
  --jwt-configuration "Audience=$CLIENT_ID,Issuer=https://cognito-idp.${AWS_REGION}.amazonaws.com/${POOL_ID}" \
  --query AuthorizerId --output text)
```

Function-টি যুক্ত করুন:

```bash
INTEGRATION_ID=$(aws apigatewayv2 create-integration --api-id "$API_ID" \
  --integration-type AWS_PROXY --payload-format-version 2.0 \
  --integration-uri "arn:aws:lambda:${AWS_REGION}:${ACCOUNT_ID}:function:dva-lab-user-notes" \
  --query IntegrationId --output text)
```

তিনটি route যোগ করুন, যেগুলোতে token লাগবে:

```bash
for route in "POST /notes" "GET /notes" "GET /all-notes"; do
  aws apigatewayv2 create-route --api-id "$API_ID" --route-key "$route" \
    --authorization-type JWT --authorizer-id "$AUTHORIZER_ID" \
    --target "integrations/$INTEGRATION_ID" --query RouteKey
done
```

এমন একটি stage তৈরি করুন যা প্রতিটি পরিবর্তন নিজেই deploy করে:

```bash
aws apigatewayv2 create-stage --api-id "$API_ID" \
  --stage-name '$default' --auto-deploy --query StageName
```

API-কে function call করার permission দিন:

```bash
aws lambda add-permission --function-name dva-lab-user-notes \
  --statement-id allow-api --action lambda:InvokeFunction \
  --principal apigateway.amazonaws.com \
  --source-arn "arn:aws:execute-api:${AWS_REGION}:${ACCOUNT_ID}:${API_ID}/*" --query Statement > /dev/null
```

API-র address `lab.env`-এ রাখুন, আর load করুন:

```bash
echo "export API_URL=https://${API_ID}.execute-api.${AWS_REGION}.amazonaws.com" >> lab.env
source lab.env
```

Authoriser-এর মাত্র দুটি setting। **Issuer** বলে কার signature মানা হবে, আর API Gateway সেখান থেকেই public key আনে। **Audience** বলে token কোন app client-এর জন্য তৈরি হতে হবে।

### ধাপ 3.4: Call করুন

এটি `call.sh` নামে সেভ করুন:

```bash
#!/bin/bash
source "$1.tokens" || exit 1
[ "$4" = id ] && token=$ID_TOKEN || token=$ACCESS_TOKEN
curl -s -w ' [%{http_code}]\n' -X "$2" "$API_URL$3" \
  -H "authorization: Bearer $token" -H "content-type: application/json" ${5:+-d "$5"}
```

Token ছাড়া API call করুন:

```bash
chmod +x call.sh
sleep 5
curl -s -w ' [%{http_code}]\n' "$API_URL/notes"
```

একটি নকল token দিয়ে call করুন:

```bash
curl -s -w ' [%{http_code}]\n' "$API_URL/notes" -H "authorization: Bearer not.a.token"
```

Ana হিসেবে একটি note সেভ করুন:

```bash
./call.sh ana POST /notes access '{"text": "Buy tea"}'
```

Ana-র note পড়ুন:

```bash
./call.sh ana GET /notes
```

প্রথম দুটি `401` ফেরত দেয়, আর function চলেইনি, তাই তার খরচও হয়নি। এরপর Ana নিজের note সেভ করেন ও পড়েন।

```flow
`Authorization: Bearer …`-সহ request আসে
API Gateway **signature, issuer, audience ও মেয়াদ** যাচাই করে
কোনোটি ব্যর্থ: 401 | সব ঠিক: claim-সহ function চলে
Function `sub` পড়ে, আর শুধু সেই user-এর item নিয়ে কাজ করে
```

- [ ] বৈধ token ছাড়া request 401 পায়
- [ ] Ana একটি note সেভ করতে ও পড়তে পারেন

> **পরীক্ষার জন্য:** HTTP API-এর **JWT authoriser** যেকোনো OpenID Connect provider-এর সঙ্গে কাজ করে। REST API-তে প্রচলিত পছন্দ হলো **Cognito user pool authoriser**।

## লেভেল 4: বৈধ token-ই যথেষ্ট নয়

**লক্ষ্য:** Ben যেন Ana-র note-এ পৌঁছাতে না পারেন, তা নিশ্চিত করা।

API Gateway জানে Ben একজন আসল user। কোন data তাঁর, সেটি জানে শুধু আপনার code। Ben হিসেবে sign in করুন:

```bash
./sign-in.sh ben
```

Ana-র user ID (`sub`) সেভ করুন, যা Ben অপব্যবহার করবেন। এটি কিছু দেখাবে না:

```bash
ANA_SUB=$(./show.sh ana access | grep '"sub"' | cut -d'"' -f4)
```

Ben চেষ্টা করছেন Ana-র নামে একটি note সেভ করতে:

```bash
./call.sh ben POST /notes access "{\"text\": \"Ben was here\", \"owner\": \"$ANA_SUB\"}"
```

Ana-র list পড়ুন:

```bash
./call.sh ana GET /notes
```

Ben-এর list পড়ুন:

```bash
./call.sh ben GET /notes
```

Ana-র তালিকা বদলায়নি, আর note-টি Ben-এর হয়েছে। Function body-র `owner` উপেক্ষা করে claim ব্যবহার করেছে। Body-কে বিশ্বাস করলে এই আক্রমণ সফল হতো। ভুলটি এত সাধারণ যে এর আলাদা নাম আছে: **broken object level authorisation**, বা insecure direct object reference।

- [ ] Ben-এর note শুধু Ben-এর তালিকায় আছে
- [ ] কে কী যাচাই করে, বলতে পারেন: API Gateway token, আপনার code মালিক

## লেভেল 5: Group ও scope

**লক্ষ্য:** একজন user-কে বেশি অধিকার দেওয়া, আর শুধু সঠিক ধরনের token গ্রহণ করা।

### ধাপ 5.1: Ana-কে administrator করুন

Group তৈরি করুন:

```bash
aws cognito-idp create-group --user-pool-id "$POOL_ID" \
  --group-name admins --query Group.GroupName
```

Ana-কে সেখানে যোগ করুন:

```bash
aws cognito-idp admin-add-user-to-group --user-pool-id "$POOL_ID" \
  --username ana@example.com --group-name admins
```

Ana হিসেবে সব note চান:

```bash
./call.sh ana GET /all-notes
```

Ana হিসেবে আবার sign in করুন:

```bash
./sign-in.sh ana
```

নতুন token-এ group-টি খুঁজুন:

```bash
./show.sh ana access | grep groups
```

আবার সব note চান:

```bash
./call.sh ana GET /all-notes
```

এবার Ben হিসেবে চান:

```bash
./call.sh ben GET /all-notes
```

Ana-র প্রথম call `403` ফেরত দেয়, যদিও তিনি ততক্ষণে group-এ আছেন। তাঁর token তৈরি হয়েছিল **তার আগে**, আর token কখনো বদলায় না। নতুন করে sign-in করলে তাতে `cognito:groups` থাকে। অধিকার **সরিয়ে নিলে** একই দেরি আপনার বিপক্ষে যায়: মেয়াদ শেষ না হওয়া পর্যন্ত পুরোনো token-এ সেটি থেকে যায়।

HTTP API `cognito:groups`-এর মতো তালিকা function-কে `[admins]` text হিসেবে পাঠায়, তাই code bracket সরিয়ে নেয়।

### ধাপ 5.2: শুধু access token গ্রহণ করুন

```bash
./call.sh ana GET /notes id
```

এটি কাজ করে, অথচ করা উচিত নয়। ID token app-এর জন্য, আর দুই ধরনের token আলাদা করার কোনো সাধারণ উপায় নেই। তাই AWS পরামর্শ দেয় route যেন একটি **scope** চায়, যা শুধু access token-এ থাকে:

```bash
for route in $(aws apigatewayv2 get-routes --api-id "$API_ID" \
  --query "Items[].RouteId" --output text); do
  aws apigatewayv2 update-route --api-id "$API_ID" --route-id "$route" \
    --authorization-scopes aws.cognito.signin.user.admin --query RouteKey
done
sleep 5
```

ID token দিয়ে call করুন:

```bash
./call.sh ana GET /notes id
```

Access token দিয়ে call করুন:

```bash
./call.sh ana GET /notes access
```

এখন ID token পায় `403`, আর access token কাজ করে। আসল system user pool-এ একটি **resource server** দিয়ে `notes/read`-এর মতো নিজের scope বানায়। Token সেগুলো পায় managed login বা OAuth endpoint দিয়ে, `initiate-auth` দিয়ে নয়।

- [ ] নতুন group-এর জন্য কেন নতুন token লাগে, জানেন
- [ ] ID token ফিরিয়ে দেওয়া হয়

> **পরীক্ষার জন্য:** `401` মানে "আপনার token মানছি না"। `403` মানে "token মানছি, কিন্তু আপনি এটি করতে পারেন না"।

## লেভেল 6: Sign-up-এ আপনার নিজের নিয়ম

**লক্ষ্য:** sign-up-এর সময় নিজের code চালিয়ে শুধু সহকর্মীদের গ্রহণ করা।

নির্দিষ্ট কিছু মুহূর্তে user pool Lambda function call করতে পারে। এগুলোকে বলে **Lambda trigger**। Function একটি event পায়, তার `response` অংশ বদলাতে পারে, আর পুরো event-টি ফেরত দিতে হয়।

::: python
এটি `check_sign_up.py` নামে সেভ করুন:

```python
def handler(event, context):
    email = event["request"]["userAttributes"].get("email", "")
    if not email.endswith("@example.com"):
        raise ValueError("Please use your work email address")
    event["response"]["autoConfirmUser"] = True
    return event
```
:::

::: node
এটি `check_sign_up.mjs` নামে সেভ করুন:

```javascript
export const handler = async (event) => {
  const { email = "" } = event.request.userAttributes;
  if (!email.endsWith("@example.com")) {
    throw new Error("Please use your work email address");
  }
  event.response.autoConfirmUser = true;
  return event;
};
```
:::

::: rust
এটি `src/bin/check_sign_up.rs` নামে সেভ করুন:

```rust
use lambda_runtime::{Error, LambdaEvent, run, service_fn};
use serde_json::Value;

async fn handler(event: LambdaEvent<Value>) -> Result<Value, Error> {
    let mut event = event.payload;
    let email = event["request"]["userAttributes"]["email"].as_str().unwrap_or_default();
    if !email.ends_with("@example.com") {
        return Err("Please use your work email address".into());
    }
    event["response"]["autoConfirmUser"] = true.into();
    Ok(event)
}

#[tokio::main]
async fn main() -> Result<(), Error> {
    run(service_fn(handler)).await
}
```
:::

Code package করুন:

```bash
./build.sh
```

Function তৈরি করুন:

```bash
aws lambda create-function --function-name dva-lab-check-sign-up \
  --runtime "$RUNTIME" --architectures arm64 --handler check_sign_up.handler \
  --role "arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-user-check-sign-up-role" \
  --zip-file fileb://dist/check_sign_up.zip --timeout 5 --query FunctionName
```

Function active হওয়া পর্যন্ত অপেক্ষা করুন:

```bash
aws lambda wait function-active-v2 --function-name dva-lab-check-sign-up
```

User pool-কে এটি call করার permission দিন:

```bash
aws lambda add-permission --function-name dva-lab-check-sign-up \
  --statement-id allow-user-pool --action lambda:InvokeFunction \
  --principal cognito-idp.amazonaws.com \
  --source-arn "arn:aws:cognito-idp:${AWS_REGION}:${ACCOUNT_ID}:userpool/${POOL_ID}" \
  --query Statement > /dev/null
```

প্রতিটি sign-up-এর আগে এটি call করতে pool-কে বলুন:

```bash
aws cognito-idp update-user-pool --user-pool-id "$POOL_ID" --lambda-config \
  "PreSignUp=arn:aws:lambda:${AWS_REGION}:${ACCOUNT_ID}:function:dva-lab-check-sign-up"
```

অন্য company-র address দিয়ে Eve-কে sign up করানোর চেষ্টা করুন:

```bash
aws cognito-idp sign-up --client-id "$CLIENT_ID" \
  --username eve@other.example --password "$PASSWORD"
```

অনুমোদিত address দিয়ে Cara-কে sign up করান:

```bash
aws cognito-idp sign-up --client-id "$CLIENT_ID" \
  --username cara@example.com --password "$PASSWORD" --query UserConfirmed
```

Cara হিসেবে sign in করুন:

```bash
./sign-in.sh cara
```

Eve-কে `UserLambdaValidationException` ও আপনার message দিয়ে ফিরিয়ে দেওয়া হয়। Cara সঙ্গে সঙ্গে confirm হয়ে যান ও sign-in করতে পারেন।

> **শুধু ল্যাবে:** ঠিকানাটি Cara-র কি না, তা যাচাই না করেই তাঁকে confirm করছি। তাই যে কেউ যেকোনো `@example.com` ঠিকানা নিজের বলে দাবি করতে পারত। আসল pool-এ `autoConfirmUser` বন্ধ রাখুন, আর Cognito-কে code পাঠাতে দিন।

> **`update-user-pool`-এর একটি ফাঁদ:** যে setting আপনি বাদ দেন, তা **default**-এ ফিরে যায়। আসল pool-এ সবগুলো আবার পাঠান, বা আরও ভালো, pool-টি template-এ রাখুন।

| Trigger | যে কাজে লাগে |
| --- | --- |
| Pre sign-up | নতুন user-কে গ্রহণ, প্রত্যাখ্যান বা confirm করা |
| Post confirmation | Profile তৈরি করা, বা স্বাগত message পাঠানো |
| Pre token generation | Claim যোগ করা, বদলানো বা সরানো |
| Migrate user | Sign-in-এর সময় পুরোনো system থেকে user আনা |
| Define, create ও verify auth challenge | Sign-in-এর নিজস্ব ধাপ বানানো |

- [ ] Eve sign-up করতে পারে না, Cara পারেন
- [ ] Trigger-কে কী ফেরত দিতে হয়, জানেন

> **পরীক্ষার জন্য:** Cognito একটি trigger-এর জন্য সর্বোচ্চ 5 সেকেন্ড অপেক্ষা করে। "Add a tenant ID to the token" মানে **pre token generation** trigger।

## লেভেল 7: User ও অতিথিদের জন্য AWS credentials

**লক্ষ্য:** প্রত্যেক user-কে আপনার API-র মধ্য দিয়ে না গিয়ে সরাসরি S3-তে file রাখতে দেওয়া, আর অতিথিদের একটি public file পড়তে দেওয়া।

User pool উত্তর দেয় "আপনি কে?" **Identity pool** উত্তর দেয় "কোন AWS resource আপনি ব্যবহার করতে পারেন?" এটি ID token-এর বদলে একটি IAM role-এর temporary credentials দেয়।

### ধাপ 7.1: Identity pool ও তার role তৈরি করুন

Bucket তৈরি করুন:

```bash
aws s3api create-bucket --bucket "$BUCKET" \
  --create-bucket-configuration "LocationConstraint=$AWS_REGION" --query Location
```

Provider হিসেবে আপনার user pool-এর নাম রাখুন:

```bash
PROVIDER="cognito-idp.${AWS_REGION}.amazonaws.com/${POOL_ID}"
echo "export PROVIDER=$PROVIDER" >> lab.env
```

Identity pool তৈরি করুন, আর এর ID `lab.env`-এ রাখুন:

```bash
IDENTITY_POOL_ID=$(aws cognito-identity create-identity-pool \
  --identity-pool-name dva-lab-identities --no-allow-unauthenticated-identities \
  --cognito-identity-providers "ProviderName=$PROVIDER,ClientId=$CLIENT_ID,ServerSideTokenCheck=true" \
  --query IdentityPoolId --output text)
echo "export IDENTITY_POOL_ID=$IDENTITY_POOL_ID" >> lab.env
source lab.env
```

Trust policy লিখুন:

```bash
cat > files-trust.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": { "Federated": "cognito-identity.amazonaws.com" },
      "Action": "sts:AssumeRoleWithWebIdentity",
      "Condition": {
        "StringEquals": { "cognito-identity.amazonaws.com:aud": "${IDENTITY_POOL_ID}" },
        "ForAnyValue:StringLike": { "cognito-identity.amazonaws.com:amr": "authenticated" }
      }
    }
  ]
}
EOF
```

শুধু user-এর নিজের folder-এর permission দিয়ে একটি policy লিখুন:

```bash
cat > files-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["s3:GetObject", "s3:PutObject"],
      "Resource": "arn:aws:s3:::${BUCKET}/private/\${cognito-identity.amazonaws.com:sub}/*"
    }
  ]
}
EOF
```

Role তৈরি করুন:

```bash
aws iam create-role --role-name dva-lab-user-files-role \
  --assume-role-policy-document file://files-trust.json --query Role.Arn
```

Policy-টি এতে যোগ করুন:

```bash
aws iam put-role-policy --role-name dva-lab-user-files-role \
  --policy-name own-files --policy-document file://files-policy.json
```

Identity pool-এর signed-in user-দের এই role দিন:

```bash
aws cognito-identity set-identity-pool-roles --identity-pool-id "$IDENTITY_POOL_ID" \
  --roles "authenticated=arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-user-files-role"
```

- Trust policy শুধু **এই** identity pool (`aud`) এবং শুধু sign-in করা user (`amr`) মেনে নেয়। প্রথম condition না থাকলে অন্য কারও identity pool আপনার role ব্যবহার করতে পারত।
- `${cognito-identity.amazonaws.com:sub}` প্রতিটি request-এ user-এর **identity ID** দিয়ে পূরণ হয়। একটি role-এই সবার কাজ চলে, আর প্রত্যেকে নিজের folder পান।

### ধাপ 7.2: Token-এর বদলে credentials নিন

এটি `get-keys.sh` নামে সেভ করুন:

```bash
#!/bin/bash
umask 077
source "$1.tokens" || exit 1
login="$PROVIDER=$ID_TOKEN"
identity=$(aws cognito-identity get-id --identity-pool-id "$IDENTITY_POOL_ID" \
  --logins "$login" --query IdentityId --output text) || exit 1
keys=$(aws cognito-identity get-credentials-for-identity --identity-id "$identity" \
  --logins "$login" --output text \
  --query "Credentials.[AccessKeyId, SecretKey, SessionToken]") || exit 1
read -r key secret token <<< "$keys"
cat > "$1.keys" <<EOF
export IDENTITY_ID="$identity"
export AWS_ACCESS_KEY_ID="$key"
export AWS_SECRET_ACCESS_KEY="$secret"
export AWS_SESSION_TOKEN="$token"
EOF
echo "$1 has the identity $identity"
```

এটি `files.sh` নামে সেভ করুন:

```bash
#!/bin/bash
source "$2.keys" || exit 1
folder=$IDENTITY_ID
source "$1.keys" || exit 1
unset AWS_PROFILE
if [ "$3" = put ]; then
  aws s3api put-object --bucket "$BUCKET" --key "private/$folder/hello.txt" \
    --body hello.txt > /dev/null && echo saved
else
  aws s3api get-object --bucket "$BUCKET" --key "private/$folder/hello.txt" \
    copy.txt > /dev/null && cat copy.txt
fi
```

`files.sh ana ben get` মানে: Ana হিসেবে Ben-এর folder থেকে পড়া।

Script দুটি চালানোর permission দিন, আর একটি ছোট file তৈরি করুন:

```bash
chmod +x get-keys.sh files.sh
echo "Hello from S3" > hello.txt
```

Token ছাড়া একটি identity চান:

```bash
sleep 10
aws cognito-identity get-id --identity-pool-id "$IDENTITY_POOL_ID"
```

Ana-র জন্য temporary key নিন:

```bash
./get-keys.sh ana
```

Ben-এর জন্য temporary key নিন:

```bash
./get-keys.sh ben
```

Ana হিসেবে Ana-র folder-এ file-টি সেভ করুন:

```bash
./files.sh ana ana put
```

Ana হিসেবে file-টি পড়ুন:

```bash
./files.sh ana ana get
```

Ben হিসেবে এটি পড়ার চেষ্টা করুন:

```bash
./files.sh ben ana get
```

Token ছাড়া request-টি ফিরিয়ে দেওয়া হয়, কারণ এই pool অতিথি মানে না। Ana নিজের folder ব্যবহার করতে পারেন, আর সেখানে Ben পান `AccessDenied`। আপনার কোনো code চলেনি: সিদ্ধান্ত নিয়েছে IAM।

- [ ] Ana নিজের file সেভ করতে ও পড়তে পারেন, Ben সেটি পড়তে পারেন না
- [ ] User pool ও identity pool এক বাক্যে করে ব্যাখ্যা করতে পারেন

### ধাপ 7.3: অতিথিদের ঢুকতে দিন

একজন অতিথি account ছাড়াই menu দেখতে পারবেন। Menu-টি bucket-এ রাখুন:

```bash
echo "Tea 3, coffee 4" > menu.txt
aws s3api put-object --bucket "$BUCKET" --key public/menu.txt --body menu.txt --query ETag
```

অতিথিদের জন্য আলাদা একটি role থাকবে। এর trust policy আগেরটির মতোই, শুধু একটি শব্দ আলাদা:

```bash
sed 's/"authenticated"/"unauthenticated"/' files-trust.json > guests-trust.json
```

এমন একটি policy লিখুন, যা শুধু public folder পড়তে দেয়:

```bash
cat > guests-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "s3:GetObject",
      "Resource": "arn:aws:s3:::${BUCKET}/public/*"
    }
  ]
}
EOF
```

Role-টি তৈরি করুন:

```bash
aws iam create-role --role-name dva-lab-user-guests-role \
  --assume-role-policy-document file://guests-trust.json --query Role.Arn
```

Policy-টি তাতে যুক্ত করুন:

```bash
aws iam put-role-policy --role-name dva-lab-user-guests-role \
  --policy-name public-files --policy-document file://guests-policy.json
```

Identity pool-এ অতিথিদের অনুমতি দিন। এই command সব setting নতুন করে বসায়, তাই user pool-এর নামও আবার দিতে হয়:

```bash
aws cognito-identity update-identity-pool --identity-pool-id "$IDENTITY_POOL_ID" \
  --identity-pool-name dva-lab-identities --allow-unauthenticated-identities \
  --cognito-identity-providers "ProviderName=$PROVIDER,ClientId=$CLIENT_ID,ServerSideTokenCheck=true" \
  --query AllowUnauthenticatedIdentities
```

দুই ধরনের user-কে একটি করে role দিন:

```bash
aws cognito-identity set-identity-pool-roles --identity-pool-id "$IDENTITY_POOL_ID" --roles \
  "authenticated=arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-user-files-role,unauthenticated=arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-user-guests-role"
```

এটি `guest.sh` নামে সেভ করুন:

```bash
#!/bin/bash
identity=$(aws cognito-identity get-id --identity-pool-id "$IDENTITY_POOL_ID" \
  --query IdentityId --output text) || exit 1
keys=$(aws cognito-identity get-credentials-for-identity --identity-id "$identity" \
  --output text --query "Credentials.[AccessKeyId, SecretKey, SessionToken]") || exit 1
read -r key secret token <<< "$keys"
export AWS_ACCESS_KEY_ID=$key AWS_SECRET_ACCESS_KEY=$secret AWS_SESSION_TOKEN=$token
unset AWS_PROFILE
aws s3api get-object --bucket "$BUCKET" --key "$1" copy.txt > /dev/null && cat copy.txt
```

অতিথি হিসেবে menu পড়ুন:

```bash
chmod +x guest.sh
sleep 10
./guest.sh public/menu.txt
```

Ana-র ব্যক্তিগত file-এর নামটি রেখে দিন। এটি কিছু দেখায় না:

```bash
ANA_FILE="private/$(grep IDENTITY_ID ana.keys | cut -d'"' -f2)/hello.txt"
```

অতিথি হিসেবে সেটি পড়ার চেষ্টা করুন:

```bash
./guest.sh "$ANA_FILE"
```

ধাপ 7.2-এ identity চেয়ে করা একই request ফিরিয়ে দেওয়া হয়েছিল। এখন একজন অতিথি **কোনো token ছাড়াই** key পান, আর menu পড়তে পারেন। Ana-র file-এ আসে `AccessDenied`। Internet-এর যে কেউ এই অতিথি হতে পারেন। তাই role-টিকে শুধু সেটুকুই দিন, যা আপনি পোস্টারে ছাপতেও রাজি।

- [ ] অতিথি menu পড়তে পারেন, আর কিছু নয়
- [ ] জানেন যে একটি identity pool-এর দুটি role থাকতে পারে

> **পরীক্ষার জন্য:** "users upload directly to S3 or DynamoDB with temporary credentials" ও "guest access" দুটিরই মানে **identity pool**।

## লেভেল 8: তিন ধরনের authorisation-সহ একটি REST API

**লক্ষ্য:** একটি API তিনভাবে সুরক্ষিত করা, আর প্রতিটিকে কাউকে না কাউকে আটকাতে দেখা।

HTTP API সহজ ও সস্তা, আর অনেক সময় সেটিই যথেষ্ট। সেখানেও নিজের code বা IAM দিয়ে caller যাচাই করা যায়। **REST API**-র খরচ বেশি, তবে তাতে তৈরি Cognito authoriser আছে, আর সামনে firewall বসানো যায়। আপনার REST API আলাদা আলাদা path-এ যাচাই করবে Ana-র token, একজন partner-এর key আর AWS credentials।

Token ও key-র মেয়াদ এক ঘণ্টা, তাই নতুন নিয়ে শুরু করুন। Ana হিসেবে sign in করুন:

```bash
./sign-in.sh ana
```

তাঁর জন্য নতুন key নিন:

```bash
./get-keys.sh ana
```

### ধাপ 8.1: Cognito দিয়ে token যাচাই করুন

প্রতিটি path একই ছোট function ব্যবহার করে, যা শুধু জানায় কে call করেছে:

::: python
এটি `who.py` নামে সেভ করুন:

```python
import json


def handler(event, context):
    request = event["requestContext"]
    authorizer = request.get("authorizer") or {}
    claims = authorizer.get("claims", {})
    caller = (claims.get("email") or claims.get("username")
              or authorizer.get("partner") or request["identity"]["userArn"])
    return {
        "statusCode": 200,
        "headers": {"content-type": "application/json"},
        "body": json.dumps({"caller": caller}),
    }
```
:::

::: node
এটি `who.mjs` নামে সেভ করুন:

```javascript
export const handler = async ({ requestContext }) => {
  const { authorizer, identity } = requestContext;
  const claims = authorizer?.claims ?? {};
  const caller = claims.email ?? claims.username ?? authorizer?.partner ?? identity.userArn;
  return {
    statusCode: 200,
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ caller }),
  };
};
```
:::

::: rust
এটি `src/bin/who.rs` নামে সেভ করুন:

```rust
use lambda_runtime::{Error, LambdaEvent, run, service_fn};
use serde_json::{Value, json};

async fn handler(event: LambdaEvent<Value>) -> Result<Value, Error> {
    let request = &event.payload["requestContext"];
    let caller = [
        "/authorizer/claims/email",
        "/authorizer/claims/username",
        "/authorizer/partner",
        "/identity/userArn",
    ]
    .iter()
    .find_map(|path| request.pointer(path)?.as_str());
    Ok(json!({
        "statusCode": 200,
        "headers": { "content-type": "application/json" },
        "body": json!({ "caller": caller }).to_string(),
    }))
}

#[tokio::main]
async fn main() -> Result<(), Error> {
    run(service_fn(handler)).await
}
```
:::

Code package করুন:

```bash
./build.sh
```

Log লিখতে পারে এমন দুটি role তৈরি করুন। দ্বিতীয়টি ধাপ 8.2-এর জন্য:

```bash
for name in who check-key; do
  aws iam create-role --role-name "dva-lab-user-$name-role" \
    --assume-role-policy-document file://lambda-trust.json --query Role.Arn
  aws iam attach-role-policy --role-name "dva-lab-user-$name-role" \
    --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
done
```

নতুন role প্রস্তুত হলে function-টি তৈরি করুন:

```bash
sleep 10
aws lambda create-function --function-name dva-lab-who \
  --runtime "$RUNTIME" --architectures arm64 --handler who.handler \
  --role "arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-user-who-role" \
  --zip-file fileb://dist/who.zip --timeout 5 --query FunctionName
```

REST API তৈরি করুন, আর এর ID `lab.env`-এ রাখুন:

```bash
REST_ID=$(aws apigateway create-rest-api --name dva-lab-tools \
  --endpoint-configuration types=REGIONAL --query id --output text)
echo "export REST_ID=$REST_ID" >> lab.env
```

এর প্রথম path `/`-এর ID আর API-এর ঠিকানাও রাখুন:

```bash
ROOT_ID=$(aws apigateway get-resources --rest-api-id "$REST_ID" --query "items[0].id" --output text)
echo "export ROOT_ID=$ROOT_ID" >> lab.env
echo "export REST_URL=https://${REST_ID}.execute-api.${AWS_REGION}.amazonaws.com/lab" >> lab.env
source lab.env
```

API-কে function-টি call করার permission দিন:

```bash
aws lambda add-permission --function-name dva-lab-who \
  --statement-id allow-api --action lambda:InvokeFunction \
  --principal apigateway.amazonaws.com \
  --source-arn "arn:aws:execute-api:${AWS_REGION}:${ACCOUNT_ID}:${REST_ID}/*" --query Statement > /dev/null
```

আপনার user pool-এর token যাচাই করে এমন একটি authoriser যোগ করুন:

```bash
POOL_AUTHORIZER=$(aws apigateway create-authorizer --rest-api-id "$REST_ID" \
  --name dva-lab-users --type COGNITO_USER_POOLS \
  --identity-source method.request.header.Authorization \
  --provider-arns "arn:aws:cognito-idp:${AWS_REGION}:${ACCOUNT_ID}:userpool/${POOL_ID}" \
  --query id --output text)
```

পরের script একটি path ও তার `GET` method যোগ করে। কে call করতে পারবে, তা আপনি বলে দেন। এটি `add-path.sh` নামে সেভ করুন:

```bash
#!/bin/bash
path_id=$(aws apigateway create-resource --rest-api-id "$REST_ID" \
  --parent-id "$ROOT_ID" --path-part "$1" --query id --output text) || exit 1
aws apigateway put-method --rest-api-id "$REST_ID" --resource-id "$path_id" \
  --http-method GET --authorization-type "$2" ${3:+--authorizer-id "$3"} \
  ${4:+--authorization-scopes "$4"} --query authorizationType
aws apigateway put-integration --rest-api-id "$REST_ID" --resource-id "$path_id" \
  --http-method GET --type AWS_PROXY --integration-http-method POST \
  --uri "arn:aws:apigateway:${AWS_REGION}:lambda:path/2015-03-31/functions/arn:aws:lambda:${AWS_REGION}:${ACCOUNT_ID}:function:dva-lab-who/invocations" \
  --query type
```

এমন একটি path যোগ করুন, যা কোনো scope চায় না:

```bash
chmod +x add-path.sh
./add-path.sh with-id COGNITO_USER_POOLS "$POOL_AUTHORIZER"
```

আরেকটি path যোগ করুন, যা একটি scope চায়:

```bash
./add-path.sh with-access COGNITO_USER_POOLS "$POOL_AUTHORIZER" aws.cognito.signin.user.admin
```

REST API-তে কোনো পরিবর্তন শুধু deploy করলেই চালু হয়। এটি `deploy-rest.sh` নামে সেভ করুন:

```bash
#!/bin/bash
aws apigateway create-deployment --rest-api-id "$REST_ID" --stage-name lab --query id
sleep 5
```

API deploy করুন:

```bash
chmod +x deploy-rest.sh
./deploy-rest.sh
```

এটি `call-rest.sh` নামে সেভ করুন:

```bash
#!/bin/bash
source "$1.tokens" || exit 1
[ "$3" = id ] && token=$ID_TOKEN || token=$ACCESS_TOKEN
curl -s -w ' [%{http_code}]\n' "$REST_URL$2" -H "authorization: Bearer $token"
```

Ana-র ID token দিয়ে প্রথম path-টি call করুন:

```bash
chmod +x call-rest.sh
./call-rest.sh ana /with-id id
```

তাঁর access token দিয়ে call করুন:

```bash
./call-rest.sh ana /with-id access
```

Access token দিয়ে দ্বিতীয় path-টি call করুন:

```bash
./call-rest.sh ana /with-access access
```

ID token দিয়ে call করুন:

```bash
./call-rest.sh ana /with-access id
```

দেখবেন 200, 401, 200 ও 401। এই authoriser কোন token নেবে, তা ঠিক করে method-এর scope: **scope না থাকলে ID token, scope থাকলে access token**। লেভেল 5-এ scope না থাকায় HTTP API `403` দিয়েছিল। REST API দেয় `401`।

- [ ] প্রতিটি path দুটি token-এর মাত্র একটি নেয়
- [ ] REST API claim-গুলো কোথায় রাখে জানেন: `requestContext.authorizer.claims`

> **পরীক্ষার জন্য:** "REST API", "Cognito" ও "least work" একসঙ্গে থাকলে উত্তর **Cognito user pool authoriser**। November 2026 থেকে REST API-তেও JWT authoriser আছে, কিন্তু পুরোনো প্রশ্ন তা জানে না।

### ধাপ 8.2: নিজের code দিয়ে key যাচাই করুন

একটি বেকারি আপনার API পড়তে চায়। আপনার pool-এ তাদের কোনো user নেই, আছে শুধু আপনার দেওয়া একটি key। তৈরি কোনো authoriser সেই key চেনে না, তাই নিজেই একটি লিখুন। Key ও তার hash বানান:

```bash
PARTNER_KEY=$(openssl rand -hex 24)
KEY_HASH=$(printf %s "$PARTNER_KEY" | openssl dgst -sha256 -r | cut -d ' ' -f 1)
echo "export PARTNER_KEY=$PARTNER_KEY KEY_HASH=$KEY_HASH" >> lab.env
source lab.env
```

Function শুধু hash পায়, তাই এর setting দেখে কেউ key জানতে পারে না।

::: python
এটি `check_key.py` নামে সেভ করুন:

```python
import hashlib
import hmac
import os


def handler(event, context):
    headers = {name.lower(): value for name, value in event["headers"].items()}
    digest = hashlib.sha256(headers["x-partner-key"].encode()).hexdigest()
    known = hmac.compare_digest(digest, os.environ["KEY_HASH"])
    return {
        "principalId": "bakery" if known else "unknown",
        "policyDocument": {
            "Version": "2012-10-17",
            "Statement": [{
                "Action": "execute-api:Invoke",
                "Effect": "Allow" if known else "Deny",
                "Resource": event["methodArn"],
            }],
        },
        "context": {"partner": "bakery" if known else "unknown"},
    }
```
:::

::: node
এটি `check_key.mjs` নামে সেভ করুন:

```javascript
import { createHash, timingSafeEqual } from "node:crypto";

export const handler = async ({ headers, methodArn }) => {
  const digest = createHash("sha256").update(new Headers(headers).get("x-partner-key")).digest();
  const known = timingSafeEqual(digest, Buffer.from(process.env.KEY_HASH, "hex"));
  const partner = known ? "bakery" : "unknown";
  return {
    principalId: partner,
    policyDocument: {
      Version: "2012-10-17",
      Statement: [{
        Action: "execute-api:Invoke",
        Effect: known ? "Allow" : "Deny",
        Resource: methodArn,
      }],
    },
    context: { partner },
  };
};
```
:::

::: rust
এটি `src/bin/check_key.rs` নামে সেভ করুন:

```rust
use lambda_runtime::{Error, LambdaEvent, run, service_fn};
use serde_json::{Value, json};
use sha2::{Digest, Sha256};

async fn handler(event: LambdaEvent<Value>) -> Result<Value, Error> {
    let request = event.payload;
    let key = request["headers"]
        .as_object()
        .and_then(|headers| headers.iter().find(|(name, _)| name.eq_ignore_ascii_case("x-partner-key")))
        .and_then(|(_, value)| value.as_str())
        .unwrap_or_default();
    let known = format!("{:x}", Sha256::digest(key)) == std::env::var("KEY_HASH")?;
    let partner = if known { "bakery" } else { "unknown" };
    Ok(json!({
        "principalId": partner,
        "policyDocument": {
            "Version": "2012-10-17",
            "Statement": [{
                "Action": "execute-api:Invoke",
                "Effect": if known { "Allow" } else { "Deny" },
                "Resource": request["methodArn"],
            }],
        },
        "context": { "partner": partner },
    }))
}

#[tokio::main]
async fn main() -> Result<(), Error> {
    run(service_fn(handler)).await
}
```
:::

Function-টি একটি **IAM policy** ফেরত দেয়, আর সঙ্গে `context`, যেখানে অন্য function-এর জন্য তথ্য থাকে। Policy-তে শুধু সেই path আছে, যেটি call করা হয়েছে। একটি authoriser কয়েকটি path সুরক্ষিত করলে policy-তে সবগুলো থাকতে হবে, কারণ API Gateway উত্তরটি 5 মিনিট মনে রাখে।

Code package করুন:

```bash
./build.sh
```

Function-টি তৈরি করুন:

```bash
aws lambda create-function --function-name dva-lab-check-key \
  --runtime "$RUNTIME" --architectures arm64 --handler check_key.handler \
  --role "arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-user-check-key-role" \
  --zip-file fileb://dist/check_key.zip --timeout 5 \
  --environment "Variables={KEY_HASH=$KEY_HASH}" --query FunctionName
```

এটি active হওয়া পর্যন্ত অপেক্ষা করুন:

```bash
aws lambda wait function-active-v2 --function-name dva-lab-check-key
```

এটিকে authoriser হিসেবে API-তে যোগ করুন:

```bash
KEY_AUTHORIZER=$(aws apigateway create-authorizer --rest-api-id "$REST_ID" \
  --name dva-lab-partners --type REQUEST \
  --identity-source method.request.header.x-partner-key \
  --authorizer-uri "arn:aws:apigateway:${AWS_REGION}:lambda:path/2015-03-31/functions/arn:aws:lambda:${AWS_REGION}:${ACCOUNT_ID}:function:dva-lab-check-key/invocations" \
  --query id --output text)
```

API-কে এটি call করার permission দিন:

```bash
aws lambda add-permission --function-name dva-lab-check-key \
  --statement-id allow-api --action lambda:InvokeFunction \
  --principal apigateway.amazonaws.com \
  --source-arn "arn:aws:execute-api:${AWS_REGION}:${ACCOUNT_ID}:${REST_ID}/authorizers/${KEY_AUTHORIZER}" \
  --query Statement > /dev/null
```

Partner-দের জন্য একটি path যোগ করুন:

```bash
./add-path.sh partner CUSTOM "$KEY_AUTHORIZER"
```

API deploy করুন:

```bash
./deploy-rest.sh
```

Key ছাড়া call করুন:

```bash
curl -s -w ' [%{http_code}]\n' "$REST_URL/partner"
```

ভুল key দিয়ে call করুন:

```bash
curl -s -w ' [%{http_code}]\n' "$REST_URL/partner" -H "x-partner-key: wrong"
```

বেকারির key দিয়ে call করুন:

```bash
curl -s -w ' [%{http_code}]\n' "$REST_URL/partner" -H "x-partner-key: $PARTNER_KEY"
```

দেখবেন 401, 403 ও 200। Header না থাকায় API Gateway নিজেই call-টি ফিরিয়ে দিয়েছে, আপনার authoriser চলেইনি। ভুল key-তে authoriser চলেছে, আর উত্তর দিয়েছে `Deny`।

- [ ] বেকারি নিজের key দিয়ে ঢুকতে পারে, আর আপনার function তার নাম জানে
- [ ] একটি কেন 401 আর অন্যটি কেন 403, ব্যাখ্যা করতে পারেন

### ধাপ 8.3: AWS credentials আছে এমন caller-দের ঢুকতে দিন

Identity pool থেকে Ana আগেই temporary AWS key পেয়েছেন। **IAM authorisation**-এ caller এমন key দিয়ে request-এ sign করে, কোনো token বা code লাগে না। এর জন্য একটি path যোগ করুন:

```bash
./add-path.sh signed AWS_IAM
```

API deploy করুন:

```bash
./deploy-rest.sh
```

এটি `signed-call.sh` নামে সেভ করুন:

```bash
#!/bin/bash
source "$1.keys" || exit 1
curl -s -w ' [%{http_code}]\n' "$REST_URL$2" \
  --aws-sigv4 "aws:amz:${AWS_REGION}:execute-api" \
  --user "$AWS_ACCESS_KEY_ID:$AWS_SECRET_ACCESS_KEY" \
  -H "x-amz-security-token: $AWS_SESSION_TOKEN"
```

Signature ছাড়া call করুন:

```bash
chmod +x signed-call.sh
curl -s -w ' [%{http_code}]\n' "$REST_URL/signed"
```

Ana হিসেবে signature-সহ call করুন:

```bash
./signed-call.sh ana /signed
```

দুটিতেই আসে `403`, কিন্তু কারণ আলাদা। প্রথমটিতে signature নেই। দ্বিতীয়টির signature ঠিক, কিন্তু Ana-র role শুধু S3 ব্যবহার করতে পারে। শুধু এই একটি path-এর জন্য policy লিখুন:

```bash
cat > call-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "execute-api:Invoke",
      "Resource": "arn:aws:execute-api:${AWS_REGION}:${ACCOUNT_ID}:${REST_ID}/lab/GET/signed"
    }
  ]
}
EOF
```

Sign-in করা user-দের role-এ এটি যোগ করুন:

```bash
aws iam put-role-policy --role-name dva-lab-user-files-role \
  --policy-name call-api --policy-document file://call-policy.json
```

Ana হিসেবে আবার call করুন:

```bash
sleep 10
./signed-call.sh ana /signed
```

এবার কাজ করে, আর function দেখতে পায় কোন role call করেছে। Ana-র key আগেরটিই আছে। বদলেছে শুধু role-এর policy, যা IAM প্রতিটি request-এ দেখে।

- [ ] Signature ছাড়া call আর permission ছাড়া role, দুটিতেই 403 আসে
- [ ] Caller-এর কোন permission লাগে জানেন: `execute-api:Invoke`

> **পরীক্ষার জন্য:** "অন্য একটি AWS service বা account API call করে" মানে **IAM authorisation**, যেখানে request-এ **Signature Version 4** দিয়ে sign করা থাকে।

## লেভেল 9: API-এর সামনে একটি firewall

**লক্ষ্য:** আক্রমণ, খারাপ address ও request-এর বন্যা authoriser পর্যন্ত পৌঁছানোর আগেই থামানো।

যেকোনো authoriser-এর আগে request দেখে **AWS WAF**। এর rule-গুলো থাকে একটি **web ACL**-এ।

> **খরচ:** web ACL যতক্ষণ আছে, ঘণ্টায় প্রায় 1 US cent। Request-এর খরচ এর চেয়ে অনেক কম। লেভেলটি একবারে শেষ করুন। শেষ command সব আবার মুছে দেয়।

### ধাপ 9.1: Rule লিখুন

খারাপ address-এর একটি খালি তালিকা তৈরি করুন, আর এর ID ও ARN রাখুন:

```bash
read -r IP_SET_ID IP_SET_ARN <<< "$(aws wafv2 create-ip-set --name dva-lab-bad-addresses \
  --scope REGIONAL --ip-address-version IPV4 --addresses '[]' \
  --query 'Summary.[Id, ARN]' --output text)"
echo "export IP_SET_ID=$IP_SET_ID IP_SET_ARN=$IP_SET_ARN" >> lab.env
```

তিনটি rule লিখুন। WAF এগুলো priority অনুযায়ী একে একে দেখে:

```bash
cat > rules.json <<EOF
[
  {
    "Name": "bad-addresses",
    "Priority": 0,
    "Statement": { "IPSetReferenceStatement": { "ARN": "${IP_SET_ARN}" } },
    "Action": { "Block": {} },
    "VisibilityConfig": {
      "SampledRequestsEnabled": true, "CloudWatchMetricsEnabled": true, "MetricName": "bad-addresses"
    }
  },
  {
    "Name": "sql-injection",
    "Priority": 1,
    "Statement": {
      "ManagedRuleGroupStatement": { "VendorName": "AWS", "Name": "AWSManagedRulesSQLiRuleSet" }
    },
    "OverrideAction": { "None": {} },
    "VisibilityConfig": {
      "SampledRequestsEnabled": true, "CloudWatchMetricsEnabled": true, "MetricName": "sql-injection"
    }
  },
  {
    "Name": "floods",
    "Priority": 2,
    "Statement": {
      "RateBasedStatement": { "Limit": 100, "AggregateKeyType": "IP" }
    },
    "Action": { "Block": {} },
    "VisibilityConfig": {
      "SampledRequestsEnabled": true, "CloudWatchMetricsEnabled": true, "MetricName": "floods"
    }
  }
]
EOF
```

- **`bad-addresses`** আপনার তালিকার প্রতিটি address আটকায়।
- **`sql-injection`** হলো একগুচ্ছ rule, যা AWS নিজে লেখে ও হালনাগাদ করে।
- **`floods`** এমন address আটকায়, যেখান থেকে 5 মিনিটে 100-র বেশি request আসে। বেশিরভাগ আসল app-এর জন্য এটি বেশি কড়া, কিন্তু পরীক্ষা করা সহজ।

### ধাপ 9.2: Firewall-টি API-এর সামনে বসান

Web ACL তৈরি করুন। কোনো rule যে request আটকায় না, তা যেতে পারবে:

```bash
read -r ACL_ID ACL_ARN <<< "$(aws wafv2 create-web-acl --name dva-lab-firewall \
  --scope REGIONAL --default-action '{"Allow": {}}' --rules file://rules.json \
  --visibility-config SampledRequestsEnabled=true,CloudWatchMetricsEnabled=true,MetricName=dva-lab-firewall \
  --query 'Summary.[Id, ARN]' --output text)"
echo "export ACL_ID=$ACL_ID" >> lab.env
echo "export STAGE_ARN=arn:aws:apigateway:${AWS_REGION}::/restapis/${REST_ID}/stages/lab" >> lab.env
source lab.env
```

এই script দিয়ে যেকোনো সময় খরচ বন্ধ করতে পারবেন। এটি `remove-waf.sh` নামে সেভ করুন:

```bash
#!/bin/bash
aws wafv2 disassociate-web-acl --resource-arn "$STAGE_ARN"
sleep 15
lock=$(aws wafv2 get-web-acl --name dva-lab-firewall --scope REGIONAL \
  --id "$ACL_ID" --query LockToken --output text) &&
  aws wafv2 delete-web-acl --name dva-lab-firewall --scope REGIONAL \
    --id "$ACL_ID" --lock-token "$lock"
lock=$(aws wafv2 get-ip-set --name dva-lab-bad-addresses --scope REGIONAL \
  --id "$IP_SET_ID" --query LockToken --output text) &&
  aws wafv2 delete-ip-set --name dva-lab-bad-addresses --scope REGIONAL \
    --id "$IP_SET_ID" --lock-token "$lock"
```

Web ACL-টি API-এর stage-এর সামনে বসান। `WAFUnavailableEntityException` দেখলে এক মিনিট পরে আবার চালান:

```bash
chmod +x remove-waf.sh
sleep 30
aws wafv2 associate-web-acl --web-acl-arn "$ACL_ARN" --resource-arn "$STAGE_ARN"
```

### ধাপ 9.3: নিজের API-তে আক্রমণ করুন

চালু হতে এক মিনিট সময় দিন। তারপর token ছাড়া একটি নিরীহ call করুন:

```bash
sleep 60
curl -s -w ' [%{http_code}]\n' -G "$REST_URL/with-id" --data-urlencode "name=Ana"
```

একই call করুন, এবার ভেতরে একটি আক্রমণ রেখে:

```bash
curl -s -w ' [%{http_code}]\n' -G "$REST_URL/with-id" --data-urlencode "name=1' OR '1'='1"
```

প্রথমটি authoriser থেকে `401` পায়। দ্বিতীয়টিতেও token নেই, তবু আসে `403`: **আগে উত্তর দিয়েছে WAF**। এখনো 401 দেখলে এক মিনিট পরে আবার চেষ্টা করুন।

পরের script খারাপ address-এর তালিকাটি বদলে দেয়। এটি `block.sh` নামে সেভ করুন:

```bash
#!/bin/bash
lock=$(aws wafv2 get-ip-set --name dva-lab-bad-addresses --scope REGIONAL \
  --id "$IP_SET_ID" --query LockToken --output text) || exit 1
aws wafv2 update-ip-set --name dva-lab-bad-addresses --scope REGIONAL \
  --id "$IP_SET_ID" --lock-token "$lock" --addresses "$1" > /dev/null
```

**Lock token** থাকায় দুজন একই সময়ে একে অন্যের পরিবর্তন মুছে ফেলতে পারেন না। আপনার নিজের address আটকান:

```bash
chmod +x block.sh
./block.sh "[\"$(curl -s https://checkip.amazonaws.com)/32\"]"
```

Ana-র বৈধ token দিয়ে API call করুন:

```bash
sleep 30
./call-rest.sh ana /with-id id
```

তালিকাটি আবার খালি করুন:

```bash
./block.sh '[]'
```

একই call আবার করুন:

```bash
sleep 30
./call-rest.sh ana /with-id id
```

Address আটকানো থাকলে বৈধ token-ও কাজে আসেনি। এবার 150টি request পাঠান, এক মিনিটের কম লাগবে:

```bash
for i in $(seq 1 150); do curl -s -o /dev/null "$REST_URL/with-id"; done
```

Ana হিসেবে API আরেকবার call করুন:

```bash
sleep 30
./call-rest.sh ana /with-id id
```

আসে `403`, কারণ আপনার address থেকে বেশি request গেছে। WAF ঘন ঘন গোনে, কিন্তু সঙ্গে সঙ্গে নয়। তাই অল্প সময়ের বন্যা rule কাজ করার আগেই পার হয়ে যেতে পারে। 200 দেখলে আধা মিনিট পরে আবার call করুন। বন্যার প্রায় 5 মিনিট পরে বাধা নিজে থেকেই উঠে যায়।

### ধাপ 9.4: Firewall মুছুন

এখনই firewall মুছুন। Web ACL এখনো ব্যবহার হচ্ছে, এমন message এলে এক মিনিট পরে আবার চালান:

```bash
./remove-waf.sh
```

একই web ACL একটি **user pool**-ও সুরক্ষিত করতে পারে: resource হিসেবে pool-এর ARN দিন। HTTP API সুরক্ষিত করতে পারে না। সেখানে API-এর সামনে CloudFront বসাতে হয়, আর WAF বসে CloudFront-এ।

- [ ] WAF-কে একটি আক্রমণ, একটি address ও একটি বন্যা আটকাতে দেখেছেন
- [ ] Web ACL মুছে ফেলা হয়েছে

> **পরীক্ষার জন্য:** WAF আটকালে আসে `403`। API Gateway-র নিজের throttling দেয় `429`।

## লেভেল 10: Sign-out

**লক্ষ্য:** sign-out-এর পরে token-এর কী হয়, তা দেখা।

### ধাপ 10.1: Refresh করুন, তারপর sign-out

এটি `refresh.sh` নামে সেভ করুন:

```bash
#!/bin/bash
source "$1.tokens" || exit 1
aws cognito-idp initiate-auth --client-id "$CLIENT_ID" \
  --auth-flow REFRESH_TOKEN_AUTH --auth-parameters "REFRESH_TOKEN=$REFRESH_TOKEN" \
  --query "AuthenticationResult.[TokenType, ExpiresIn]" --output text
```

Ana-র জন্য নতুন token নিন:

```bash
chmod +x refresh.sh
./refresh.sh ana
```

Ana-কে সব জায়গা থেকে sign out করান:

```bash
aws cognito-idp admin-user-global-sign-out --user-pool-id "$POOL_ID" --username ana@example.com
```

আবার refresh করার চেষ্টা করুন:

```bash
./refresh.sh ana
```

Ana-র কাছে থাকা token দিয়েই API call করুন:

```bash
./call.sh ana GET /notes
```

প্রথম refresh password ছাড়াই নতুন token এনেছে। Sign-out-এর পরে refresh ব্যর্থ হয়, কারণ refresh token বাতিল হয়েছে। কিন্তু শেষ command **এখনো কাজ করে**। API Gateway signature ও মেয়াদ দেখে, token বাতিল হয়েছে কি না তা Cognito-কে জিজ্ঞেস করে না।

তাই access token-এর মেয়াদ কম রাখুন, যেমন 15 মিনিট, আর app-কে refresh করতে দিন। কাউকে সঙ্গে সঙ্গে আটকাতে হলে আপনার code-কে নিজের একটি তালিকা দেখতে হবে।

- [ ] Sign-out-এর পরেও একটি token কাজ করতে দেখেছেন
- [ ] কম মেয়াদের access token কেন নিরাপদ, ব্যাখ্যা করতে পারেন

## লেভেল 11: কর্মীদের sign-in, আর কোন কাজে কোন tool

**লক্ষ্য:** যাঁরা আপনার AWS account চালান তাঁদের sign in করানো, আর এই ল্যাবের সব tool-এর মধ্যে ঠিকটি বেছে নেওয়া।

### ধাপ 11.1: কর্মীদের sign in করান (ঐচ্ছিক)

Cognito আপনার app-এর user-দের জন্য। **IAM Identity Center** তাঁদের জন্য, যাঁরা আপনার AWS account-এ কাজ করেন। তাঁরা একবার sign in করে temporary key পান, তাই স্থায়ী key-সহ IAM user কারও লাগে না।

> **শুরু করার আগে এটি পড়ুন।** Identity Center ফ্রি, কিন্তু account-এ ঢোকার ব্যবস্থার জন্য **AWS Organizations** লাগে। আপনার account কোনো organisation-এ না থাকলে এটি চালু করার সময় একটি তৈরি হয়। তখন AWS **Free Plan**-এর account paid plan-এ চলে যায়, আর **ফ্রি credit সঙ্গে সঙ্গে শেষ হয়ে যায়**। আপনার account এমন হলে ধাপটি শুধু পড়ুন। Account আপনার কোম্পানির হলেও শুধু পড়ুন।

Account কোনো organisation-এ আছে কি না দেখুন:

```bash
aws organizations describe-organization --query Organization.MasterAccountId
```

শুধু `AWSOrganizationsNotInUseException` দেখলে এগোন। না হলে এখানে হয়তো অন্য কেউ আগেই Identity Center ব্যবহার করছেন।

শুধু চালু করার কাজটি console-এ করতে হয়:

1. **Singapore** Region-এ **IAM Identity Center** খুলে **Enable** চাপুন।
2. AWS একটি organisation তৈরি করবে, তাতে সম্মতি দিয়ে আবার **Enable** চাপুন।

আপনার Identity Center ও এর user-তালিকার ID নিন:

```bash
read -r SSO_ARN STORE_ID <<< "$(aws sso-admin list-instances \
  --query 'Instances[0].[InstanceArn, IdentityStoreId]' --output text)"
echo "export SSO_ARN=$SSO_ARN STORE_ID=$STORE_ID" >> lab.env
```

একজন কর্মী তৈরি করুন:

```bash
STAFF_ID=$(aws identitystore create-user --identity-store-id "$STORE_ID" \
  --user-name dva-lab-farah --display-name "Farah Lab" --name GivenName=Farah,FamilyName=Lab \
  --emails Value=farah@example.com,Type=work,Primary=true --query UserId --output text)
```

একটি **permission set** তৈরি করুন। একটি account-এ কে কী করতে পারবেন, আর কতক্ষণ, তা এতে লেখা থাকে:

```bash
SET_ARN=$(aws sso-admin create-permission-set --instance-arn "$SSO_ARN" \
  --name dva-lab-viewer --session-duration PT1H \
  --query PermissionSet.PermissionSetArn --output text)
echo "export STAFF_ID=$STAFF_ID SET_ARN=$SET_ARN" >> lab.env
```

এতে AWS-এর এমন একটি policy যুক্ত করুন, যা তালিকা দেখতে দেয়, কিন্তু ভেতরের data নয়:

```bash
aws sso-admin attach-managed-policy-to-permission-set --instance-arn "$SSO_ARN" \
  --permission-set-arn "$SET_ARN" \
  --managed-policy-arn arn:aws:iam::aws:policy/job-function/ViewOnlyAccess
```

তিনটি অংশ জুড়ে দিন: **কে**, **কী** আর **কোন account**:

```bash
aws sso-admin create-account-assignment --instance-arn "$SSO_ARN" \
  --principal-type USER --principal-id "$STAFF_ID" --permission-set-arn "$SET_ARN" \
  --target-type AWS_ACCOUNT --target-id "$ACCOUNT_ID" \
  --query AccountAssignmentCreationStatus.Status
```

Command দিয়ে বানানো user-এর এখনো password নেই। Console-এ **Users** থেকে `dva-lab-farah` খুলুন। **Reset password** চেপে একটি one-time password তৈরি করুন।

AWS CLI-র জন্য একটি profile লিখুন। এটি আলাদা একটি file-এ থাকে, তাই আপনার সাধারণ setting বদলায় না:

```bash
cat > staff.config <<EOF
[sso-session dva-lab]
sso_region = ${AWS_REGION}
sso_start_url = https://${STORE_ID}.awsapps.com/start
sso_registration_scopes = sso:account:access

[profile dva-lab-staff]
sso_session = dva-lab
sso_account_id = ${ACCOUNT_ID}
sso_role_name = dva-lab-viewer
region = ${AWS_REGION}
EOF
```

Farah হিসেবে sign in করুন। Browser খুলবে। One-time password দিন, নতুন একটি password বেছে নিন, আর AWS বললে দ্বিতীয় একটি factor সেট করুন:

```bash
AWS_CONFIG_FILE=staff.config aws sso login --sso-session dva-lab
```

এখন আপনি কে, তা AWS-কে জিজ্ঞেস করুন:

```bash
AWS_CONFIG_FILE=staff.config aws sts get-caller-identity --profile dva-lab-staff
```

Bucket-এর file-গুলোর তালিকা দেখুন:

```bash
AWS_CONFIG_FILE=staff.config aws s3 ls "s3://$BUCKET/public/" --profile dva-lab-staff
```

একটি file পড়ার চেষ্টা করুন:

```bash
AWS_CONFIG_FILE=staff.config aws s3 cp "s3://$BUCKET/public/menu.txt" - --profile dva-lab-staff
```

ARN-এ আছে `AWSReservedSSO_dva-lab-viewer`। এই role-টি Identity Center আপনার account-এ বানিয়েছে। Farah তালিকা দেখতে পান, কিন্তু file পড়তে গেলে আসে `403`। দশটি account থাকলে শুধু assignment-টিই বারবার করতে হতো।

Sign out করুন:

```bash
AWS_CONFIG_FILE=staff.config aws sso logout
```

Farah-র প্রবেশাধিকার তুলে নিন:

```bash
aws sso-admin delete-account-assignment --instance-arn "$SSO_ARN" \
  --principal-type USER --principal-id "$STAFF_ID" --permission-set-arn "$SET_ARN" \
  --target-type AWS_ACCOUNT --target-id "$ACCOUNT_ID" \
  --query AccountAssignmentDeletionStatus.Status
```

একটু অপেক্ষা করে permission set ও user মুছুন:

```bash
sleep 20
aws sso-admin delete-permission-set --instance-arn "$SSO_ARN" --permission-set-arn "$SET_ARN"
aws identitystore delete-user --identity-store-id "$STORE_ID" --user-id "$STAFF_ID"
```

Identity Center রেখে দিলে খরচ নেই, আর নিজের account-এ sign in করার জন্যও এটি ভালো উপায়। না চাইলে এর **Settings** থেকে **Management** খুলে configuration মুছুন। এরপর `aws organizations delete-organization` organisation-টি মুছে দেয়। আপনার account থেকে যায়। এটি শুধু তখনই করুন, যখন দুটিই **এই ল্যাবে** তৈরি।

- [ ] একটি assignment-এর তিনটি অংশের নাম বলতে পারেন
- [ ] কখন Cognito আর কখন Identity Center বেছে নেবেন, বলতে পারেন

> **পরীক্ষার জন্য:** "কর্মী", "অনেক AWS account" ও "single sign-on" মানে **IAM Identity Center**। "Customer" বা "app user" মানে **Cognito**।

### ধাপ 11.2: সঠিক tool বেছে নিন

| যা দরকার | যা বেছে নেবেন | কোথায় করবেন |
| --- | --- | --- |
| App-এর sign-up ও sign-in | User pool | লেভেল 1 |
| App-এর user-দের AWS credentials | Identity pool | লেভেল 7 |
| অতিথিদের AWS credentials | Guest access-সহ identity pool | ধাপ 7.3 |
| HTTP API-তে token যাচাই | JWT authoriser | লেভেল 3 |
| REST API-তে token যাচাই | Cognito user pool authoriser | ধাপ 8.1 |
| নিজের নিয়ম, বা JWT নয় এমন token | Lambda authoriser | ধাপ 8.2 |
| যেসব caller-এর AWS credentials আছে | IAM authorisation | ধাপ 8.3 |
| SQL injection, খারাপ IP address বা request-এর বন্যা আটকানো | AWS WAF | লেভেল 9 |
| একাধিক AWS account-এ আপনার কর্মীদের sign-in | IAM Identity Center | ধাপ 11.1 |

AWS WAF একটি REST API ও একটি user pool সুরক্ষিত করতে পারে, কিন্তু HTTP API-তে যুক্ত হয় না। REST API বেছে নেওয়ার এটি একটি কারণ।

- [ ] চার ধরনের authoriser-এর মধ্যে বেছে নিতে পারেন

## লেভেল 12: AWS SAM দিয়ে আবার তৈরি করুন

**লক্ষ্য:** একটি file-এ user, trigger, API ও function-এর বর্ণনা দেওয়া।

এটি `template.yaml` নামে সেভ করুন:

```yaml
AWSTemplateFormatVersion: "2010-09-09"
Transform: AWS::Serverless-2016-10-31
Description: DVA lab - notes with users

Parameters:
  Runtime:
    Type: String

Globals:
  Function:
    Runtime: !Ref Runtime
    Architectures: [arm64]
    MemorySize: 256
    Timeout: 5

Resources:
  Users:
    Type: AWS::Cognito::UserPool
    Properties:
      UsernameAttributes: [email]

  App:
    Type: AWS::Cognito::UserPoolClient
    Properties:
      UserPoolId: !Ref Users
      ExplicitAuthFlows: [ALLOW_USER_PASSWORD_AUTH, ALLOW_REFRESH_TOKEN_AUTH]
      PreventUserExistenceErrors: ENABLED
      AccessTokenValidity: 15
      TokenValidityUnits:
        AccessToken: minutes

  Table:
    Type: AWS::DynamoDB::Table
    Properties:
      BillingMode: PAY_PER_REQUEST
      AttributeDefinitions:
        - { AttributeName: owner, AttributeType: S }
        - { AttributeName: id, AttributeType: S }
      KeySchema:
        - { AttributeName: owner, KeyType: HASH }
        - { AttributeName: id, KeyType: RANGE }

  Api:
    Type: AWS::Serverless::HttpApi
    Properties:
      Auth:
        DefaultAuthorizer: Users
        Authorizers:
          Users:
            IdentitySource: $request.header.Authorization
            AuthorizationScopes: [aws.cognito.signin.user.admin]
            JwtConfiguration:
              issuer: !Sub "https://cognito-idp.${AWS::Region}.amazonaws.com/${Users}"
              audience: [!Ref App]

  Notes:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri: dist/notes.zip
      Handler: notes.handler
      Environment:
        Variables:
          TABLE_NAME: !Ref Table
      Policies:
        - Version: "2012-10-17"
          Statement:
            - Effect: Allow
              Action: ["dynamodb:PutItem", "dynamodb:Query", "dynamodb:Scan"]
              Resource: !GetAtt Table.Arn
      Events:
        Save:
          Type: HttpApi
          Properties: { ApiId: !Ref Api, Method: POST, Path: /notes }
        List:
          Type: HttpApi
          Properties: { ApiId: !Ref Api, Method: GET, Path: /notes }
        ListAll:
          Type: HttpApi
          Properties: { ApiId: !Ref Api, Method: GET, Path: /all-notes }

  CheckSignUp:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri: dist/check_sign_up.zip
      Handler: check_sign_up.handler
      Events:
        SignUp:
          Type: Cognito
          Properties:
            UserPool: !Ref Users
            Trigger: PreSignUp

Outputs:
  ApiUrl:
    Value: !Sub "https://${Api}.execute-api.${AWS::Region}.amazonaws.com"
  ClientId:
    Value: !Ref App
```

Template-এ ভুল আছে কি না দেখুন:

```bash
source lab.env
sam validate --lint --region "$AWS_REGION"
```

Stack deploy করুন:

```bash
sam deploy --stack-name dva-lab-users --region "$AWS_REGION" --resolve-s3 \
  --capabilities CAPABILITY_IAM --no-confirm-changeset \
  --parameter-overrides "Runtime=$RUNTIME"
```

- `DefaultAuthorizer` **প্রতিটি** route সুরক্ষিত করে, তাই ভুল করে নতুন কোনো route খোলা থেকে যায় না।
- `Cognito` event trigger-টি যুক্ত করে, আর user pool যেন function call করতে পারে সেই permission-ও দেয়।
- User pool-এর অনেক পরিবর্তন সাধারণ update, কিন্তু `UsernameAttributes`-এর মতো কিছু পরিবর্তন pool-টিকেই **বদলে ফেলে**, আর user হারিয়ে যায়। আসল pool-এ `DeletionPolicy: Retain` দিন ও deletion protection চালু করুন।

- [ ] Template যাচাইয়ে পাস করেছে, আর stack তৈরি হয়েছে
- [ ] Default authoriser কেন বেশি নিরাপদ, জানেন

## কোনো সমস্যা হলে

| যা দেখছেন | সম্ভাব্য কারণ | যা করবেন |
| --- | --- | --- |
| `UserNotConfirmedException` | User ঠিকানা confirm করেননি | Code দিয়ে, বা administrator হিসেবে confirm করুন |
| `NotAuthorizedException: Incorrect username or password` | ভুল password, বা অজানা user | কোনটি, pool ইচ্ছা করেই বলে না |
| `InvalidParameterException: USER_PASSWORD_AUTH flow not enabled` | App client এই flow অনুমোদন করে না | `ExplicitAuthFlows`-এ যোগ করুন |
| `InvalidPasswordException` | Password pool-এর নিয়ম মানে না | আরও লম্বা বা বৈচিত্র্যময় করুন |
| নতুন token দিয়েও API থেকে `401` | Authoriser-এ ভুল issuer বা audience | Token-এর `iss` ও `client_id`-র সঙ্গে মেলান |
| এক ঘণ্টা পরে `401` | Token-এর মেয়াদ শেষ | Refresh করুন |
| `Forbidden`-সহ `403` | Token-এ route-এর scope নেই | ID token নয়, access token পাঠান |
| Group-এ যোগ দেওয়ার পরে `403` | Token পরিবর্তনের আগের | আবার sign-in বা refresh করুন |
| `UserLambdaValidationException` | আপনার trigger user-কে ফিরিয়ে দিয়েছে | Message ও function-এর log পড়ুন |
| `UnexpectedLambdaException` | Cognito-র trigger call করার permission নেই | `cognito-idp.amazonaws.com`-এর জন্য permission দিন |
| `InvalidIdentityPoolConfigurationException` | Pool-এর role নেই, বা role-এর trust policy মেলে না | Trust policy-র `aud` ও `amr` দেখুন |
| বৈধ access token দিয়েও REST API থেকে `401` | Method কোনো scope চায় না, তাই ID token আশা করে | ID token পাঠান, বা method-এ scope যোগ করুন |
| `Missing Authentication Token`-সহ `403` | Request-এ signature নেই, বা path-টি নেই | Sign করুন, path দেখুন, আর API deploy করুন |
| `not authorized to perform: execute-api:Invoke`-সহ `403` | Signature ঠিক, কিন্তু role এই path call করতে পারে না | Role-এ permission যোগ করুন |
| `WAFUnavailableEntityException` | নতুন web ACL এখনো প্রস্তুত নয় | এক মিনিট পরে আবার চেষ্টা করুন |
| `WAFAssociatedItemException` | Web ACL এখনো কিছু একটা সুরক্ষিত করছে | Stage থেকে সরান, এক মিনিট পরে আবার মুছুন |

## Clean up

`~/dva-cognito-lab` folder থেকে এটি চালান। এতে শুধু ল্যাবে তৈরি জিনিসই মুছবে। লেভেল 9-এর মাঝখানে থেমে থাকলে আগে `./remove-waf.sh` চালান। ধাপ 11.1-এর cleanup সেই ধাপেই আছে। কোনো লেভেল বাদ দিয়ে থাকলে সেটির "not found" message উপেক্ষা করুন।

### ধাপ 1: SAM system, API ও pool মুছুন

```bash
source lab.env
sam delete --stack-name dva-lab-users --region "$AWS_REGION" --no-prompts
aws apigatewayv2 delete-api --api-id "$API_ID"
aws apigateway delete-rest-api --rest-api-id "$REST_ID"
aws cognito-identity delete-identity-pool --identity-pool-id "$IDENTITY_POOL_ID"
aws cognito-idp delete-user-pool --user-pool-id "$POOL_ID"
```

### ধাপ 2: Function, table, bucket ও role মুছুন

```bash
for name in user-notes check-sign-up who check-key; do
  aws lambda delete-function --function-name "dva-lab-$name"
  aws logs delete-log-group --log-group-name "/aws/lambda/dva-lab-$name"
done
aws dynamodb delete-table --table-name dva-lab-user-notes --query TableDescription.TableName
aws s3 rm "s3://$BUCKET" --recursive --quiet
aws s3api delete-bucket --bucket "$BUCKET"
for name in notes check-sign-up who check-key; do
  aws iam detach-role-policy --role-name "dva-lab-user-$name-role" \
    --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
done
aws iam delete-role-policy --role-name dva-lab-user-notes-role --policy-name notes
aws iam delete-role-policy --role-name dva-lab-user-files-role --policy-name own-files
aws iam delete-role-policy --role-name dva-lab-user-files-role --policy-name call-api
aws iam delete-role-policy --role-name dva-lab-user-guests-role --policy-name public-files
for name in notes check-sign-up who check-key files guests; do
  aws iam delete-role --role-name "dva-lab-user-$name-role"
done
```

### ধাপ 3: কিছু বাকি আছে কি না দেখুন

```bash
aws cognito-idp list-user-pools --max-results 60 \
  --query "UserPools[?starts_with(Name, 'dva-lab')].Name"
aws cognito-identity list-identity-pools --max-results 60 \
  --query "IdentityPools[?starts_with(IdentityPoolName, 'dva-lab')].IdentityPoolName"
aws apigatewayv2 get-apis --query "Items[?starts_with(Name, 'dva-lab')].Name"
aws apigateway get-rest-apis --query "items[?starts_with(name, 'dva-lab')].name"
aws wafv2 list-web-acls --scope REGIONAL \
  --query "WebACLs[?starts_with(Name, 'dva-lab')].Name"
aws lambda list-functions \
  --query "Functions[?starts_with(FunctionName, 'dva-lab')].FunctionName"
aws iam list-roles --query "Roles[?starts_with(RoleName, 'dva-lab')].RoleName"
rm -f {ana,ben,cara}.{tokens,keys} staff.config lab.env
```

সাতটিই খালি আসার কথা, যদি না অন্য ল্যাবের কিছু থেকে থাকে। শেষ লাইনটি আপনার computer থেকে token, key ও password মুছে ফেলে। Deployment-এর জন্য SAM নিজের একটি bucket রাখে, নাম `aws-sam-cli-managed-default…`। অন্য কোথাও SAM ব্যবহার করলে সেটি রেখে দিন।

- [ ] ল্যাবের কোনো pool, API, function বা role বাকি নেই

## Flashcards

- User pool কী করে? :: User-দের রাখে, sign-in করায়, আর app-কে token দেয়।
- Identity pool কী করে? :: Token-এর বদলে একটি IAM role-এর temporary AWS credentials দেয়।
- API-র কোন token গ্রহণ করা উচিত? :: Access token।
- কোন claim ID token ও access token আলাদা করে? :: `token_use`।
- JWT কি encrypted? :: না। এটি signed: সবাই পড়তে পারে, কিন্তু ধরা না পড়ে কেউ বদলাতে পারে না।
- User-এর data-র key কোন claim হওয়া উচিত? :: `sub`, কারণ এটি কখনো বদলায় না।
- JWT authoriser কী যাচাই করে? :: Signature, issuer, audience বা client ID, সময়, আর route যে scope চায়।
- নতুন group সঙ্গে সঙ্গে কাজ করে না কেন? :: পুরোনো token-এ সেটি নেই। User-এর নতুন token লাগে।
- কোন trigger নতুন user-কে ফিরিয়ে দিতে পারে? :: Pre sign-up।
- কোন trigger token-এ claim যোগ করে? :: Pre token generation।
- Sign-out করলে কি API Gateway-তে access token থেমে যায়? :: না। মেয়াদ শেষ না হওয়া পর্যন্ত কাজ করে।
- কোন policy variable প্রত্যেক identity pool user-কে নিজের folder দেয়? :: `${cognito-identity.amazonaws.com:sub}`
- App কীভাবে অতিথিদের AWS credentials দেয়? :: Identity pool-এর guest access দিয়ে, আর অতিথিদের জন্য আলাদা একটি role দিয়ে।
- REST API-এর Cognito authoriser কোন token আশা করে? :: Method-এ scope না থাকলে ID token, থাকলে access token।
- Lambda authoriser কী ফেরত দেয়? :: একটি IAM policy, যা call-টি অনুমোদন করে বা আটকায়, আর চাইলে backend-এর জন্য কিছু তথ্য।
- IAM authorisation-সহ API call করতে role-এর কোন permission লাগে? :: `execute-api:Invoke`
- কে আগে দেখে, AWS WAF না authoriser? :: AWS WAF।
- Cognito, না IAM Identity Center? :: App-এর user-দের জন্য Cognito, AWS account ব্যবহার করেন এমন কর্মীদের জন্য Identity Center।

## Sources

- [Amazon Cognito user pools](https://docs.aws.amazon.com/cognito/latest/developerguide/cognito-user-pools.html)
- [Authentication flows](https://docs.aws.amazon.com/cognito/latest/developerguide/amazon-cognito-user-pools-authentication-flow-methods.html)
- [ID tokens](https://docs.aws.amazon.com/cognito/latest/developerguide/amazon-cognito-user-pools-using-the-id-token.html)
- [Access tokens](https://docs.aws.amazon.com/cognito/latest/developerguide/amazon-cognito-user-pools-using-the-access-token.html)
- [Ending sessions with token revocation](https://docs.aws.amazon.com/cognito/latest/developerguide/token-revocation.html)
- [JWT authorisers for HTTP APIs](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-jwt-authorizer.html)
- [Lambda triggers](https://docs.aws.amazon.com/cognito/latest/developerguide/cognito-user-pools-working-with-lambda-triggers.html)
- [Pre sign-up trigger](https://docs.aws.amazon.com/cognito/latest/developerguide/user-pool-lambda-pre-sign-up.html)
- [Identity pools and IAM roles](https://docs.aws.amazon.com/cognito/latest/developerguide/iam-roles.html)
- [Identity pool authentication flow](https://docs.aws.amazon.com/cognito/latest/developerguide/authentication-flow.html)
- [Feature plans](https://docs.aws.amazon.com/cognito/latest/developerguide/cognito-sign-in-feature-plans.html)
- [Amazon Cognito pricing](https://aws.amazon.com/cognito/pricing/)
- [Cognito authorisers for REST APIs](https://docs.aws.amazon.com/apigateway/latest/developerguide/apigateway-integrate-with-cognito.html)
- [Lambda authorisers](https://docs.aws.amazon.com/apigateway/latest/developerguide/apigateway-use-lambda-authorizer.html)
- [AWS WAF and API Gateway](https://docs.aws.amazon.com/apigateway/latest/developerguide/apigateway-control-access-aws-waf.html)
- [Rate-based rules](https://docs.aws.amazon.com/waf/latest/developerguide/waf-rule-statement-type-rate-based-high-level-settings.html)
- [AWS WAF pricing](https://aws.amazon.com/waf/pricing/)
- [Turning on IAM Identity Center](https://docs.aws.amazon.com/singlesignon/latest/userguide/enable-identity-center.html)

## Question 1

**Domain:** Security
**Topic:** User pools and identity pools

একটি mobile app-এ user-দের email ও password দিয়ে sign-up করতে দিতে হবে। Sign-in-এর পরে প্রত্যেক user সরাসরি একটি Amazon S3 bucket-এ নিজের prefix-এ ছবি upload করেন।

Developer-এর কোন সমন্বয়টি ব্যবহার করা উচিত?

- A. Sign-in-এর জন্য user pool, আর temporary AWS credentials-এর জন্য identity pool
- B. Sign-in-এর জন্য identity pool, আর temporary AWS credentials-এর জন্য user pool
- C. শুধু user pool, কারণ Amazon S3 তার access token গ্রহণ করে
- D. প্রত্যেকের জন্য একটি IAM user, যা একটি Lambda trigger তৈরি করে

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Sign-up ও sign-in সামলায় user pool। Identity pool ID token-এর বদলে একটি role-এর temporary credentials দেয়, আর সেই role-এর policy identity ID-কে prefix হিসেবে ব্যবহার করতে পারে। S3 user pool-এর token গ্রহণ করে না। IAM user আপনার account-এর মানুষ ও tool-এর জন্য, app-এর user-দের জন্য নয়।

</details>

## Question 2

**Domain:** Security
**Topic:** Authorisation in code

একটি HTTP API Amazon Cognito user pool-সহ JWT authoriser ব্যবহার করে। পরীক্ষায় দেখা গেল, sign-in করা user query string-এর `customerId` বদলে অন্য গ্রাহকের order পড়তে পারে।

Developer কীভাবে এটি ঠিক করবেন?

- A. Access token-এর মেয়াদ কমিয়ে 5 মিনিট করা
- B. Token-এর সঙ্গে API key-ও বাধ্যতামূলক করা
- C. Request context-এর `sub` claim-কে customer ID হিসেবে ব্যবহার করা, আর query string উপেক্ষা করা
- D. User pool-এ MFA চালু করা

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Authoriser প্রমাণ করে caller কে, কিন্তু কোন data তার, সেটি code-কে ঠিক করতে হয়। যাচাই করা claim caller বদলাতে পারে না। কম মেয়াদের token, API key বা MFA আসল একজন user-কে অন্যের data চাওয়া থেকে আটকায় না।

</details>

## Question 3

**Domain:** Development with AWS Services
**Topic:** Lambda triggers

একটি SaaS application-এর Amazon Cognito user pool যত token দেয়, তার প্রতিটিতে `tenant_id` claim দরকার। মানটি একটি DynamoDB table-এ আছে।

Developer-এর কোন সমাধান ব্যবহার করা উচিত?

- A. Token-এ claim লেখে এমন একটি pre sign-up trigger
- B. Table পড়ে claim যোগ করে এমন একটি pre token generation trigger
- C. `tenant_id` দিয়ে `AdminUpdateUserAttributes` call করে এমন একটি post confirmation trigger
- D. Token-এ claim যোগ করে এমন একটি Lambda authoriser

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Pre token generation trigger প্রতিবার token তৈরির সময় চলে, আর claim যোগ করতে, বদলাতে বা সরাতে পারে। Pre sign-up চলে user তৈরির আগে, token বদলাতে পারে না। User attribute শুধু ID token-এ custom attribute হিসেবে আসে, সব token-এ নয়। Authoriser context পাঠাতে পারে, কিন্তু signed token বদলাতে পারে না।

</details>

## Question 4

**Domain:** Troubleshooting and Optimization
**Topic:** Token revocation

একজন administrator `AdminUserGlobalSignOut` দিয়ে একজন user-কে সব device থেকে sign-out করান। User তারপরও কিছুক্ষণ company-র HTTP API call করতে পারেন। API-তে একটি JWT authoriser আছে।

এর ব্যাখ্যা কী?

- A. Authoriser token-এর signature ও মেয়াদ দেখে, কিন্তু সেটি বাতিল হয়েছে কি না তা দেখে না
- B. API Gateway function-এর response 1 ঘণ্টা cache করে
- C. User-এর refresh token এখনো বৈধ
- D. Global sign-out শুধু identity pool-এ খাটে

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Authoriser-এর যা দরকার সব token-এই আছে, তাই কেউ Cognito-কে জিজ্ঞেস করে না। মেয়াদ শেষ না হওয়া পর্যন্ত এটি কাজ করে, তাই access token-এর মেয়াদ কম রাখা ভালো। HTTP API response cache করে না। Global sign-out refresh token বাতিল করে, আর এটি user pool-এরই বিষয়।

</details>

## Question 5

**Domain:** Troubleshooting and Optimization
**Topic:** JWT authorisers

একজন developer একটি HTTP API-তে JWT authoriser যোগ করেন। এক মিনিট আগে পাওয়া token দিয়েও প্রতিটি request `401` ফেরত দেয়। Function-এর log খালি।

কোন দুটি কারণ সম্ভব? (Select TWO.)

- A. Function-এর role user pool পড়তে পারে না
- B. Authoriser-এর audience-এ app client-এর ID নেই
- C. User সঠিক group-এ নেই
- D. Authoriser-এর issuer URL অন্য একটি user pool-এর
- E. Function একটি error ফেরত দিয়েছে

<details>
<summary>Answer</summary>

**Answer:** B, D

**Explanation:** API Gateway token-এর সঙ্গে issuer এবং audience বা client ID মেলায়, আর না মিললে function চলার আগেই `401` দেয়। Log-ও সে কারণেই খালি। এই যাচাইয়ে function-এর role-এর কোনো ভূমিকা নেই। Group যাচাই করে আপনার code, আর function-এর error হলে `500` আসত।

</details>
