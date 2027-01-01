# Cognito lab: from zero to advanced

**Domains:** Security, Development with AWS Services, Troubleshooting and Optimization

In this lab you add sign-up and sign-in to a small notes service. Ana and Ben each see only their own notes, an administrator sees them all, and strangers see nothing. You start with a user pool, look inside its tokens, and let API Gateway check them. Then you run your own code during sign-up, and give users temporary AWS credentials for their own files. The code comes in **Python, Node.js and Rust**: choose the one you like.

```flow
**Levels 1 to 2:** users, sign-in, and what is inside a token
**Levels 3 to 5:** an API that checks tokens, owners and groups
**Level 6:** your own rules at sign-up
**Levels 7 to 9:** AWS credentials for users, signing out, and AWS SAM
```

## Objectives

- [ ] Create a user pool and an app client, and sign users up and in
- [ ] Tell the ID, access and refresh tokens apart, and know what each is for
- [ ] Protect an HTTP API with a JWT authoriser
- [ ] Take the user's identity from verified claims, never from the request
- [ ] Use groups and scopes to limit what a user may do
- [ ] Run a Lambda trigger during sign-up
- [ ] Exchange a token for temporary AWS credentials with an identity pool
- [ ] Explain what signing out does, and what it doesn't

## Level 0: Get ready

### What you need

- An AWS account that you use for learning, never one that runs real systems
- An IAM identity that may manage Cognito, Lambda, API Gateway, DynamoDB, S3, IAM roles and logs. Don't use the root user.
- AWS CLI version 2, `curl`, `zip`, `openssl`, and a terminal running bash or zsh. On Windows, use WSL.
- For Level 9 only, the [AWS SAM CLI](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html)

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

> **Cost:** close to zero. Cognito is free for the first 10,000 monthly active users who sign in directly, on the Lite and Essentials plans. A new user pool uses Essentials. The Plus plan has no free tier, so don't choose it here. The other services see only a few requests.

### Step 0.1: Make a folder and a settings file

```bash
mkdir -p ~/dva-cognito-lab
cd ~/dva-cognito-lab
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

The test users share one random password, which stays in this folder:

```bash
umask 077
echo "export PASSWORD=Lab-$(openssl rand -hex 10)-Zz9" >> lab.env
```

Choose a name for a bucket that you need later, and load the settings:

```bash
echo "export BUCKET=dva-lab-files-$(openssl rand -hex 5)" >> lab.env
source lab.env
```

Check which identity you are using:

```bash
aws sts get-caller-identity
```

If the ARN ends in `:root`, stop and switch to another identity.

> **Each time you open a new terminal**, run `cd ~/dva-cognito-lab` and then `source lab.env`.

- [ ] The command shows the account and identity you expected

## Level 1: Sign up and sign in

**Goal:** create a user pool, and get the first user into it.

A **user pool** is a directory of users that also signs them in. An **app client** is one application's connection to it, with its own rules about how users may sign in.

### Step 1.1: Create the pool and the client

Create the user pool, and keep its ID in `lab.env`:

```bash
POOL_ID=$(aws cognito-idp create-user-pool --pool-name dva-lab-users \
  --username-attributes email --query UserPool.Id --output text)
echo "export POOL_ID=$POOL_ID" >> lab.env
```

Create the app client, and keep its ID too:

```bash
CLIENT_ID=$(aws cognito-idp create-user-pool-client --user-pool-id "$POOL_ID" \
  --client-name dva-lab-app --no-generate-secret \
  --explicit-auth-flows ALLOW_USER_PASSWORD_AUTH ALLOW_REFRESH_TOKEN_AUTH \
  --prevent-user-existence-errors ENABLED \
  --query UserPoolClient.ClientId --output text)
echo "export CLIENT_ID=$CLIENT_ID" >> lab.env
```

Load both IDs, and show them:

```bash
source lab.env
echo "$POOL_ID $CLIENT_ID"
```

- **No secret:** this client stands for a web or mobile app, which can't hide one. A server can have a client with a secret.
- **`ALLOW_USER_PASSWORD_AUTH`** lets us sign in from the terminal. It sends the password to Cognito over HTTPS. Real apps use managed login with the **authorisation code flow and PKCE**, or SRP, which never sends the password.
- **`prevent-user-existence-errors`** gives strangers the same answer for a wrong password and for an unknown user.

### Step 1.2: Sign Ana up

Sign up as Ana:

```bash
aws cognito-idp sign-up --client-id "$CLIENT_ID" \
  --username ana@example.com --password "$PASSWORD" --query UserConfirmed
```

Try to sign in as her:

```bash
aws cognito-idp initiate-auth --client-id "$CLIENT_ID" --auth-flow USER_PASSWORD_AUTH \
  --auth-parameters "USERNAME=ana@example.com,PASSWORD=$PASSWORD"
```

`sign-up` is a public operation: an app calls it without AWS credentials. Ana now exists, but signing in fails with `UserNotConfirmedException`. A real pool would email a code to prove that the address is hers. Our pool sends no emails, because nobody reads mail at `example.com`, so confirm Ana as an administrator:

```bash
aws cognito-idp admin-confirm-sign-up --user-pool-id "$POOL_ID" --username ana@example.com
```

Sign Ben up:

```bash
aws cognito-idp sign-up --client-id "$CLIENT_ID" \
  --username ben@example.com --password "$PASSWORD" --query UserConfirmed
```

Confirm Ben too:

```bash
aws cognito-idp admin-confirm-sign-up --user-pool-id "$POOL_ID" --username ben@example.com
```

List the users:

```bash
aws cognito-idp list-users --user-pool-id "$POOL_ID" \
  --query "Users[].[Username, UserStatus]" --output text
```

The usernames are long IDs, not email addresses. This ID is the user's **`sub`**. It never changes, even if Ana changes her email, so use it as the key for her data.

- [ ] Both users are `CONFIRMED`
- [ ] You know why the first sign-in failed

> **For the exam:** operations that start with `admin-` need IAM permissions, and belong on your server. `sign-up` and `initiate-auth` can be called by an app.

## Level 2: Look inside the tokens

**Goal:** see what Cognito gives an app after sign-in.

Save this as `sign-in.sh`:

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

Save this as `show.sh`:

```bash
#!/bin/bash
source "$1.tokens" || exit 1
[ "$2" = id ] && token=$ID_TOKEN || token=$ACCESS_TOKEN
claims=$(echo "$token" | cut -d. -f2 | tr '_-' '/+')
while [ $(( ${#claims} % 4 )) -ne 0 ]; do claims="$claims="; done
echo "$claims" | openssl base64 -d -A | tr ',' '\n'
echo
```

Sign in as Ana:

```bash
chmod +x sign-in.sh show.sh
./sign-in.sh ana
```

Read her ID token:

```bash
./show.sh ana id
```

Read her access token:

```bash
./show.sh ana access
```

You read both tokens without any key. A JWT is **signed, not encrypted**: everybody can read it, but nobody can change it unnoticed. Compare the two:

| Claim | ID token | Access token |
| --- | --- | --- |
| `token_use` | `id` | `access` |
| `sub` | Ana's ID | Ana's ID |
| `email` | Yes | No |
| The app client | `aud` | `client_id` |
| `scope` | No | `aws.cognito.signin.user.admin` |
| `iss` and `exp` | The user pool, and the expiry time | The same |

- The **ID token** tells your app who signed in.
- The **access token** is for calling APIs. This scope lets Ana read and change her own profile in Cognito.
- The **refresh token** isn't in the table, because apps can't read it. It only gets new tokens.

- [ ] You found the claim that tells the two tokens apart
- [ ] You can say why a token must not contain secrets

> **For the exam:** ID and access tokens last 1 hour by default, and you can choose from 5 minutes to 1 day. Refresh tokens last 30 days by default.

## Level 3: An API that checks tokens

**Goal:** let API Gateway refuse strangers, before your code runs.

### Step 3.1: Write the function

::: python
Save this as `notes.py`:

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

Save this as `build.sh`:

```bash
#!/bin/bash
set -e
rm -rf dist
mkdir dist
for name in notes check_sign_up; do
  if [ -f "$name.py" ]; then zip -q "dist/$name.zip" "$name.py"; fi
done
```
:::

::: node
Save this as `notes.mjs`:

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

Save this as `build.sh`:

```bash
#!/bin/bash
set -e
rm -rf dist
mkdir dist
for name in notes check_sign_up; do
  if [ -f "$name.mjs" ]; then zip -q "dist/$name.zip" "$name.mjs"; fi
done
```
:::

::: rust
Save this as `Cargo.toml`:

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
tokio = { version = "1", features = ["macros"] }
```

Save this as `src/bin/notes.rs`:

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

Save this as `build.sh`:

```bash
#!/bin/bash
set -e
cargo lambda build --release --arm64 --output-format zip
rm -rf dist
mkdir dist
for name in notes check_sign_up; do
  if [ -f "src/bin/$name.rs" ]; then
    cp "target/lambda/$name/bootstrap.zip" "dist/$name.zip"
  fi
done
```

The first build takes a few minutes, and later ones are quick.
:::

The function never checks a token. API Gateway has done that, and passes on the **claims**. The owner of a note is always the `sub` claim.

### Step 3.2: Create the table and the function

Create the table:

```bash
aws dynamodb create-table --table-name dva-lab-user-notes \
  --attribute-definitions AttributeName=owner,AttributeType=S AttributeName=id,AttributeType=S \
  --key-schema AttributeName=owner,KeyType=HASH AttributeName=id,KeyType=RANGE \
  --billing-mode PAY_PER_REQUEST --query TableDescription.TableName
```

Wait until it is ready:

```bash
aws dynamodb wait table-exists --table-name dva-lab-user-notes
```

Write the trust policy, which lets Lambda use a role:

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

Write a policy for this one table:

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

Create two roles that may write logs. The second one is for Level 6:

```bash
for name in notes check-sign-up; do
  aws iam create-role --role-name "dva-lab-user-$name-role" \
    --assume-role-policy-document file://lambda-trust.json --query Role.Arn
  aws iam attach-role-policy --role-name "dva-lab-user-$name-role" \
    --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
done
```

Let the notes function use the table:

```bash
aws iam put-role-policy --role-name dva-lab-user-notes-role \
  --policy-name notes --policy-document file://notes-policy.json
```

Package the code:

```bash
chmod +x build.sh
./build.sh
```

Create the function, once the new role is ready:

```bash
sleep 10
aws lambda create-function --function-name dva-lab-user-notes \
  --runtime "$RUNTIME" --architectures arm64 --handler notes.handler \
  --role "arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-user-notes-role" \
  --zip-file fileb://dist/notes.zip --timeout 15 --memory-size 256 \
  --environment "Variables={TABLE_NAME=dva-lab-user-notes}" --query FunctionName
```

Wait until the function is active:

```bash
aws lambda wait function-active-v2 --function-name dva-lab-user-notes
```

### Step 3.3: Create the API and its authoriser

Create the API, and keep its ID in `lab.env`:

```bash
API_ID=$(aws apigatewayv2 create-api --name dva-lab-user-notes \
  --protocol-type HTTP --query ApiId --output text)
echo "export API_ID=$API_ID" >> lab.env
```

Add an authoriser that checks your pool's tokens:

```bash
AUTHORIZER_ID=$(aws apigatewayv2 create-authorizer --api-id "$API_ID" \
  --name dva-lab-users --authorizer-type JWT \
  --identity-source '$request.header.Authorization' \
  --jwt-configuration "Audience=$CLIENT_ID,Issuer=https://cognito-idp.${AWS_REGION}.amazonaws.com/${POOL_ID}" \
  --query AuthorizerId --output text)
```

Connect the function:

```bash
INTEGRATION_ID=$(aws apigatewayv2 create-integration --api-id "$API_ID" \
  --integration-type AWS_PROXY --payload-format-version 2.0 \
  --integration-uri "arn:aws:lambda:${AWS_REGION}:${ACCOUNT_ID}:function:dva-lab-user-notes" \
  --query IntegrationId --output text)
```

Add three routes that need a token:

```bash
for route in "POST /notes" "GET /notes" "GET /all-notes"; do
  aws apigatewayv2 create-route --api-id "$API_ID" --route-key "$route" \
    --authorization-type JWT --authorizer-id "$AUTHORIZER_ID" \
    --target "integrations/$INTEGRATION_ID" --query RouteKey
done
```

Create a stage that deploys every change by itself:

```bash
aws apigatewayv2 create-stage --api-id "$API_ID" \
  --stage-name '$default' --auto-deploy --query StageName
```

Let the API call the function:

```bash
aws lambda add-permission --function-name dva-lab-user-notes \
  --statement-id allow-api --action lambda:InvokeFunction \
  --principal apigateway.amazonaws.com \
  --source-arn "arn:aws:execute-api:${AWS_REGION}:${ACCOUNT_ID}:${API_ID}/*" --query Statement > /dev/null
```

Keep the API's address in `lab.env`, and load it:

```bash
echo "export API_URL=https://${API_ID}.execute-api.${AWS_REGION}.amazonaws.com" >> lab.env
source lab.env
```

The authoriser has only two settings. The **issuer** says whose signature to accept, and API Gateway fetches the public keys from there. The **audience** says for which app client the token must have been made.

### Step 3.4: Call it

Save this as `call.sh`:

```bash
#!/bin/bash
source "$1.tokens" || exit 1
[ "$4" = id ] && token=$ID_TOKEN || token=$ACCESS_TOKEN
curl -s -w ' [%{http_code}]\n' -X "$2" "$API_URL$3" \
  -H "authorization: Bearer $token" -H "content-type: application/json" ${5:+-d "$5"}
```

Call the API without a token:

```bash
chmod +x call.sh
sleep 5
curl -s -w ' [%{http_code}]\n' "$API_URL/notes"
```

Call it with a token that isn't real:

```bash
curl -s -w ' [%{http_code}]\n' "$API_URL/notes" -H "authorization: Bearer not.a.token"
```

Save a note as Ana:

```bash
./call.sh ana POST /notes access '{"text": "Buy tea"}'
```

Read Ana's notes:

```bash
./call.sh ana GET /notes
```

The first two return `401`, and the function never ran, so you didn't pay for it. Then Ana saves and reads her note.

```flow
The request arrives with `Authorization: Bearer …`
API Gateway checks the **signature, issuer, audience and expiry**
A check fails: 401 | All pass: the function runs with the claims
The function reads `sub` and touches only that user's items
```

- [ ] Requests without a valid token get 401
- [ ] Ana can save and read a note

> **For the exam:** a **JWT authoriser** on an HTTP API works with any OpenID Connect provider. On a REST API, the classic choice is a **Cognito user pool authoriser**.

## Level 4: A valid token isn't enough

**Goal:** make sure that Ben can't reach Ana's notes.

API Gateway knows that Ben is a real user. Only your code knows which data is his. Sign in as Ben:

```bash
./sign-in.sh ben
```

Save Ana's user ID (`sub`), which Ben will misuse. This prints nothing:

```bash
ANA_SUB=$(./show.sh ana access | grep '"sub"' | cut -d'"' -f4)
```

Ben tries to save a note in Ana's name:

```bash
./call.sh ben POST /notes access "{\"text\": \"Ben was here\", \"owner\": \"$ANA_SUB\"}"
```

Read Ana's list:

```bash
./call.sh ana GET /notes
```

Read Ben's list:

```bash
./call.sh ben GET /notes
```

Ana's list is unchanged, and the note belongs to Ben. The function ignored the `owner` in the body and used the claim. If it had trusted the body, this attack would have worked. The mistake is so common that it has names: **broken object level authorisation**, or insecure direct object reference.

- [ ] Ben's note is in Ben's list only
- [ ] You can say who checks what: API Gateway the token, your code the owner

## Level 5: Groups and scopes

**Goal:** give one user more rights, and accept only the right kind of token.

### Step 5.1: Make Ana an administrator

Create the group:

```bash
aws cognito-idp create-group --user-pool-id "$POOL_ID" \
  --group-name admins --query Group.GroupName
```

Add Ana to it:

```bash
aws cognito-idp admin-add-user-to-group --user-pool-id "$POOL_ID" \
  --username ana@example.com --group-name admins
```

Ask for all notes as Ana:

```bash
./call.sh ana GET /all-notes
```

Sign in as Ana again:

```bash
./sign-in.sh ana
```

Look for the group in her new token:

```bash
./show.sh ana access | grep groups
```

Ask for all notes again:

```bash
./call.sh ana GET /all-notes
```

Ask for them as Ben:

```bash
./call.sh ben GET /all-notes
```

Ana's first call returns `403`, although she is already in the group. Her token was made **before** that, and a token never changes. After a new sign-in, it contains `cognito:groups`. The same delay works against you when you **remove** a right: the old token keeps it until it expires.

An HTTP API passes a list such as `cognito:groups` to your function as the text `[admins]`, which is why the code removes the brackets.

### Step 5.2: Accept access tokens only

```bash
./call.sh ana GET /notes id
```

This works, and it shouldn't. An ID token is meant for the app, and there is no general way to tell the two kinds apart. AWS therefore recommends that a route asks for a **scope**, which only access tokens have:

```bash
for route in $(aws apigatewayv2 get-routes --api-id "$API_ID" \
  --query "Items[].RouteId" --output text); do
  aws apigatewayv2 update-route --api-id "$API_ID" --route-id "$route" \
    --authorization-scopes aws.cognito.signin.user.admin --query RouteKey
done
sleep 5
```

Call with the ID token:

```bash
./call.sh ana GET /notes id
```

Call with the access token:

```bash
./call.sh ana GET /notes access
```

Now the ID token gets `403`, and the access token works. Real systems define their own scopes, such as `notes/read`, with a **resource server** in the user pool. Tokens get those through managed login or the OAuth endpoints, not through `initiate-auth`.

- [ ] You know why a new group needs a new token
- [ ] An ID token is refused

> **For the exam:** `401` means "I don't accept your token". `403` means "I accept it, but you may not do this".

## Level 6: Your own rules at sign-up

**Goal:** only accept colleagues, by running your code during sign-up.

A user pool can call Lambda functions at certain moments. These are **Lambda triggers**. The function receives an event, may change its `response` part, and must return the whole event.

::: python
Save this as `check_sign_up.py`:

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
Save this as `check_sign_up.mjs`:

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
Save this as `src/bin/check_sign_up.rs`:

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

Package the code:

```bash
./build.sh
```

Create the function:

```bash
aws lambda create-function --function-name dva-lab-check-sign-up \
  --runtime "$RUNTIME" --architectures arm64 --handler check_sign_up.handler \
  --role "arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-user-check-sign-up-role" \
  --zip-file fileb://dist/check_sign_up.zip --timeout 5 --query FunctionName
```

Wait until it is active:

```bash
aws lambda wait function-active-v2 --function-name dva-lab-check-sign-up
```

Let the user pool call it:

```bash
aws lambda add-permission --function-name dva-lab-check-sign-up \
  --statement-id allow-user-pool --action lambda:InvokeFunction \
  --principal cognito-idp.amazonaws.com \
  --source-arn "arn:aws:cognito-idp:${AWS_REGION}:${ACCOUNT_ID}:userpool/${POOL_ID}" \
  --query Statement > /dev/null
```

Tell the pool to call it before every sign-up:

```bash
aws cognito-idp update-user-pool --user-pool-id "$POOL_ID" --lambda-config \
  "PreSignUp=arn:aws:lambda:${AWS_REGION}:${ACCOUNT_ID}:function:dva-lab-check-sign-up"
```

Sign Eve up, with an address from another company:

```bash
aws cognito-idp sign-up --client-id "$CLIENT_ID" \
  --username eve@other.example --password "$PASSWORD"
```

Sign Cara up, with an allowed address:

```bash
aws cognito-idp sign-up --client-id "$CLIENT_ID" \
  --username cara@example.com --password "$PASSWORD" --query UserConfirmed
```

Sign in as Cara:

```bash
./sign-in.sh cara
```

Eve is refused with `UserLambdaValidationException` and your message. Cara is confirmed at once and can sign in.

> **Only in a lab:** we confirm Cara without checking that the address is hers, so anybody could claim any `@example.com` address. In a real pool, leave `autoConfirmUser` off, and let Cognito send a code.

> **A trap in `update-user-pool`:** settings that you leave out go back to their **defaults**. In a real pool, pass all of them again, or better, keep the pool in a template.

| Trigger | Use it to |
| --- | --- |
| Pre sign-up | Accept, refuse or confirm a new user |
| Post confirmation | Create a profile, or send a welcome message |
| Pre token generation | Add, change or remove claims |
| Migrate user | Move users from an old system when they sign in |
| Define, create and verify auth challenge | Build your own sign-in steps |

- [ ] Eve can't sign up, and Cara can
- [ ] You know what a trigger must return

> **For the exam:** Cognito waits at most 5 seconds for a trigger. "Add a tenant ID to the token" means the **pre token generation** trigger.

## Level 7: AWS credentials for users

**Goal:** let each user store files in S3 directly, without passing them through your API.

A user pool answers "who are you?". An **identity pool** answers "which AWS resources may you use?". It exchanges the ID token for temporary credentials of an IAM role.

### Step 7.1: Create the identity pool and its role

Create the bucket:

```bash
aws s3api create-bucket --bucket "$BUCKET" \
  --create-bucket-configuration "LocationConstraint=$AWS_REGION" --query Location
```

Keep the name of your user pool as a provider:

```bash
PROVIDER="cognito-idp.${AWS_REGION}.amazonaws.com/${POOL_ID}"
echo "export PROVIDER=$PROVIDER" >> lab.env
```

Create the identity pool, and keep its ID in `lab.env`:

```bash
IDENTITY_POOL_ID=$(aws cognito-identity create-identity-pool \
  --identity-pool-name dva-lab-identities --no-allow-unauthenticated-identities \
  --cognito-identity-providers "ProviderName=$PROVIDER,ClientId=$CLIENT_ID,ServerSideTokenCheck=true" \
  --query IdentityPoolId --output text)
echo "export IDENTITY_POOL_ID=$IDENTITY_POOL_ID" >> lab.env
source lab.env
```

Write the trust policy:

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

Write a policy that allows only a user's own folder:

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

Create the role:

```bash
aws iam create-role --role-name dva-lab-user-files-role \
  --assume-role-policy-document file://files-trust.json --query Role.Arn
```

Attach the policy to it:

```bash
aws iam put-role-policy --role-name dva-lab-user-files-role \
  --policy-name own-files --policy-document file://files-policy.json
```

Give this role to signed-in users of the identity pool:

```bash
aws cognito-identity set-identity-pool-roles --identity-pool-id "$IDENTITY_POOL_ID" \
  --roles "authenticated=arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-user-files-role"
```

- The trust policy accepts only **this** identity pool (`aud`), and only signed-in users (`amr`). Without the first condition, somebody else's identity pool could use your role.
- `${cognito-identity.amazonaws.com:sub}` is filled in for each request with the user's **identity ID**. One role serves everybody, and each user gets their own folder.

### Step 7.2: Exchange a token for credentials

Save this as `get-keys.sh`:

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

Save this as `files.sh`:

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

`files.sh ana ben get` means: as Ana, read from Ben's folder.

Allow the scripts to run, and make a small file:

```bash
chmod +x get-keys.sh files.sh
echo "Hello from S3" > hello.txt
```

Ask for an identity without a token:

```bash
sleep 10
aws cognito-identity get-id --identity-pool-id "$IDENTITY_POOL_ID"
```

Get temporary keys for Ana:

```bash
./get-keys.sh ana
```

Get temporary keys for Ben:

```bash
./get-keys.sh ben
```

Save the file in Ana's folder, as Ana:

```bash
./files.sh ana ana put
```

Read it as Ana:

```bash
./files.sh ana ana get
```

Try to read it as Ben:

```bash
./files.sh ben ana get
```

The request without a token is refused, because this pool allows no guests. Ana can use her folder, and Ben gets `AccessDenied` on it. No code of yours ran: IAM decided.

- [ ] Ana can save and read her file, and Ben can't read it
- [ ] You can explain user pool and identity pool in one sentence each

> **For the exam:** "users upload directly to S3 or DynamoDB with temporary credentials" and "guest access" both mean an **identity pool**.

## Level 8: Sign out, and choose the right tool

**Goal:** see what happens to tokens after a sign-out.

### Step 8.1: Refresh, then sign out

Save this as `refresh.sh`:

```bash
#!/bin/bash
source "$1.tokens" || exit 1
aws cognito-idp initiate-auth --client-id "$CLIENT_ID" \
  --auth-flow REFRESH_TOKEN_AUTH --auth-parameters "REFRESH_TOKEN=$REFRESH_TOKEN" \
  --query "AuthenticationResult.[TokenType, ExpiresIn]" --output text
```

Get new tokens for Ana:

```bash
chmod +x refresh.sh
./refresh.sh ana
```

Sign Ana out everywhere:

```bash
aws cognito-idp admin-user-global-sign-out --user-pool-id "$POOL_ID" --username ana@example.com
```

Try to refresh again:

```bash
./refresh.sh ana
```

Call the API with the token she already has:

```bash
./call.sh ana GET /notes
```

The first refresh returned new tokens, without a password. After the sign-out, refreshing fails, because the refresh token is revoked. But the last command **still works**. API Gateway checks the signature and the expiry, and doesn't ask Cognito whether the token was revoked.

So keep access tokens short, for example 15 minutes, and let the app refresh them. If you must lock somebody out at once, your code has to check a list of its own.

- [ ] You saw a token work after a sign-out
- [ ] You can explain why short access tokens are safer

### Step 8.2: Choose the right tool

| You need | Choose |
| --- | --- |
| Sign-up and sign-in for an app | User pool |
| AWS credentials for app users or guests | Identity pool |
| Token checks on an HTTP API | JWT authoriser |
| Token checks on a REST API | Cognito user pool authoriser |
| Your own rules, or tokens that aren't JWTs | Lambda authoriser |
| Callers that have AWS credentials | IAM authorisation |
| Sign-in for your employees across AWS accounts | IAM Identity Center |
| A block on SQL injection, bad IP addresses or floods of requests | AWS WAF |

AWS WAF can protect a REST API and a user pool, but it doesn't attach to an HTTP API. We don't create it here, because a web ACL has a monthly charge.

- [ ] You can choose between the four authorisers

## Level 9: Rebuild it with AWS SAM

**Goal:** describe users, trigger, API and function in one file.

Save this as `template.yaml`:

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

Check the template for mistakes:

```bash
source lab.env
sam validate --lint --region "$AWS_REGION"
```

Deploy the stack:

```bash
sam deploy --stack-name dva-lab-users --region "$AWS_REGION" --resolve-s3 \
  --capabilities CAPABILITY_IAM --no-confirm-changeset \
  --parameter-overrides "Runtime=$RUNTIME"
```

- `DefaultAuthorizer` protects **every** route, so a new one can't be left open by accident.
- The `Cognito` event connects the trigger and adds the permission for the user pool to call the function.
- Many changes to a user pool are updates, but some, such as `UsernameAttributes`, **replace** the pool and lose its users. For a real pool, add `DeletionPolicy: Retain` and turn on deletion protection.

- [ ] The template passes validation, and the stack is created
- [ ] You know why a default authoriser is safer

## When something goes wrong

| What you see | Likely cause | What to do |
| --- | --- | --- |
| `UserNotConfirmedException` | The user hasn't confirmed the address | Confirm with the code, or as an administrator |
| `NotAuthorizedException: Incorrect username or password` | A wrong password, or an unknown user | The pool hides which one, on purpose |
| `InvalidParameterException: USER_PASSWORD_AUTH flow not enabled` | The app client doesn't allow this flow | Add it to `ExplicitAuthFlows` |
| `InvalidPasswordException` | The password doesn't meet the pool's policy | Make it longer or more varied |
| `401` from the API with a fresh token | A wrong issuer or audience in the authoriser | Compare them with `iss` and `client_id` in the token |
| `401` after an hour | The token has expired | Refresh it |
| `403` with `Forbidden` | The token lacks the route's scope | Send the access token, not the ID token |
| `403` after joining a group | The token is older than the change | Sign in again, or refresh |
| `UserLambdaValidationException` | Your trigger refused the user | Read the message, and the function's log |
| `UnexpectedLambdaException` | Cognito may not call the trigger | Add the permission for `cognito-idp.amazonaws.com` |
| `InvalidIdentityPoolConfigurationException` | The pool has no role, or the role's trust policy doesn't match | Check `aud` and `amr` in the trust policy |

## Clean up

Run this from the `~/dva-cognito-lab` folder. It deletes only what the lab created. If you skipped a level, ignore the "not found" messages for it.

### Step 1: Delete the SAM system, the API and the pools

```bash
source lab.env
sam delete --stack-name dva-lab-users --region "$AWS_REGION" --no-prompts
aws apigatewayv2 delete-api --api-id "$API_ID"
aws cognito-identity delete-identity-pool --identity-pool-id "$IDENTITY_POOL_ID"
aws cognito-idp delete-user-pool --user-pool-id "$POOL_ID"
```

### Step 2: Delete the functions, table, bucket and roles

```bash
for name in user-notes check-sign-up; do
  aws lambda delete-function --function-name "dva-lab-$name"
  aws logs delete-log-group --log-group-name "/aws/lambda/dva-lab-$name"
done
aws dynamodb delete-table --table-name dva-lab-user-notes --query TableDescription.TableName
aws s3 rm "s3://$BUCKET" --recursive --quiet
aws s3api delete-bucket --bucket "$BUCKET"
for name in notes check-sign-up; do
  aws iam detach-role-policy --role-name "dva-lab-user-$name-role" \
    --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
done
aws iam delete-role-policy --role-name dva-lab-user-notes-role --policy-name notes
aws iam delete-role-policy --role-name dva-lab-user-files-role --policy-name own-files
for name in notes check-sign-up files; do
  aws iam delete-role --role-name "dva-lab-user-$name-role"
done
```

### Step 3: Check that nothing is left

```bash
aws cognito-idp list-user-pools --max-results 60 \
  --query "UserPools[?starts_with(Name, 'dva-lab')].Name"
aws cognito-identity list-identity-pools --max-results 60 \
  --query "IdentityPools[?starts_with(IdentityPoolName, 'dva-lab')].IdentityPoolName"
aws apigatewayv2 get-apis --query "Items[?starts_with(Name, 'dva-lab')].Name"
aws lambda list-functions \
  --query "Functions[?starts_with(FunctionName, 'dva-lab')].FunctionName"
aws iam list-roles --query "Roles[?starts_with(RoleName, 'dva-lab')].RoleName"
rm -f {ana,ben,cara}.{tokens,keys} lab.env
```

All five should come back empty, unless you still have resources from another lab. The last line removes the tokens, keys and password from your computer. SAM keeps its own bucket for deployments, called `aws-sam-cli-managed-default…`. Leave it if you use SAM elsewhere.

- [ ] No lab pools, APIs, functions or roles are left

## Flashcards

- What does a user pool do? :: It stores users, signs them in and gives the app tokens.
- What does an identity pool do? :: It exchanges a token for temporary AWS credentials of an IAM role.
- Which token should an API accept? :: The access token.
- Which claim tells an ID token from an access token? :: `token_use`.
- Is a JWT encrypted? :: No. It is signed: everybody can read it, but nobody can change it unnoticed.
- Which claim should be the key for a user's data? :: `sub`, because it never changes.
- What does a JWT authoriser check? :: The signature, issuer, audience or client ID, times, and any scopes that the route asks for.
- Why does a new group not work at once? :: The old token doesn't contain it. The user needs a new token.
- Which trigger can refuse a new user? :: Pre sign-up.
- Which trigger adds claims to a token? :: Pre token generation.
- Does signing out stop an access token at API Gateway? :: No. It works until it expires.
- Which policy variable gives each identity pool user a private folder? :: `${cognito-identity.amazonaws.com:sub}`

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

## Question 1

**Domain:** Security
**Topic:** User pools and identity pools

A mobile app must let users sign up with an email address and password. After signing in, each user uploads photos directly to their own prefix in an Amazon S3 bucket.

Which combination should the developer use?

- A. A user pool for sign-in, and an identity pool for temporary AWS credentials
- B. An identity pool for sign-in, and a user pool for temporary AWS credentials
- C. A user pool only, because its access token is accepted by Amazon S3
- D. An IAM user for each person, created by a Lambda trigger

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The user pool handles sign-up and sign-in. The identity pool exchanges the ID token for temporary credentials of a role, whose policy can use the identity ID as the prefix. S3 doesn't accept user pool tokens. IAM users are for people and tools in your account, not for app users.

</details>

## Question 2

**Domain:** Security
**Topic:** Authorisation in code

An HTTP API uses a JWT authoriser with an Amazon Cognito user pool. A test shows that a signed-in user can read another customer's orders by changing `customerId` in the query string.

How should the developer fix this?

- A. Reduce the validity of the access token to 5 minutes
- B. Require an API key as well as the token
- C. Use the `sub` claim from the request context as the customer ID, and ignore the query string
- D. Turn on MFA in the user pool

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The authoriser proves who the caller is, but the code must decide which data belongs to them. The verified claim can't be changed by the caller. Shorter tokens, API keys and MFA don't stop a real user from asking for someone else's data.

</details>

## Question 3

**Domain:** Development with AWS Services
**Topic:** Lambda triggers

A SaaS application needs a `tenant_id` claim in every token that its Amazon Cognito user pool issues. The value is stored in a DynamoDB table.

Which solution should the developer use?

- A. A pre sign-up trigger that writes the claim to the token
- B. A pre token generation trigger that reads the table and adds the claim
- C. A post confirmation trigger that calls `AdminUpdateUserAttributes` with `tenant_id`
- D. A Lambda authoriser that adds the claim to the token

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The pre token generation trigger runs each time tokens are made and can add, change or remove claims. Pre sign-up runs before the user exists and can't change tokens. A user attribute appears only as a custom attribute in the ID token, not in every token. An authoriser can pass on context, but it can't change a signed token.

</details>

## Question 4

**Domain:** Troubleshooting and Optimization
**Topic:** Token revocation

An administrator signs a user out of all devices with `AdminUserGlobalSignOut`. The user can still call the company's HTTP API for some time. The API has a JWT authoriser.

What explains this?

- A. The authoriser checks the token's signature and expiry, but not whether it was revoked
- B. API Gateway caches the function's responses for 1 hour
- C. The user's refresh token is still valid
- D. Global sign-out only affects identity pools

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The token carries everything the authoriser needs, so nobody asks Cognito. It keeps working until it expires, which is a reason for short access tokens. HTTP APIs don't cache responses. Global sign-out does revoke refresh tokens, and it belongs to user pools.

</details>

## Question 5

**Domain:** Troubleshooting and Optimization
**Topic:** JWT authorisers

A developer adds a JWT authoriser to an HTTP API. Every request returns `401`, even with a token that was issued a minute ago. The function's log is empty.

Which TWO causes are possible? (Select TWO.)

- A. The function's role can't read the user pool
- B. The authoriser's audience doesn't contain the app client's ID
- C. The user isn't in the right group
- D. The issuer URL in the authoriser names another user pool
- E. The function returned an error

<details>
<summary>Answer</summary>

**Answer:** B, D

**Explanation:** API Gateway compares the issuer and the audience or client ID with the token, and refuses it with `401` before the function runs. That is also why the log is empty. The function's role plays no part in this check. Groups are checked by your code, and a function error would be a `500`.

</details>
