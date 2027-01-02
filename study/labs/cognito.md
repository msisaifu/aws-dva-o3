# Cognito lab: from zero to advanced

**Domains:** Security, Development with AWS Services, Troubleshooting and Optimization

In this lab you add sign-up and sign-in to a small notes service. Ana and Ben each see only their own notes, an administrator sees them all, and strangers see nothing. You start with a user pool, look inside its tokens, and let API Gateway check them. Then you run your own code during sign-up, and give users temporary AWS credentials for their own files. The code comes in **Python, Node.js and Rust**: choose the one you like.

```flow
**Levels 1 to 2:** users, sign-in, and what is inside a token
**Levels 3 to 5:** an API that checks tokens, owners and groups
**Level 6:** your own rules at sign-up
**Level 7:** AWS credentials for users and guests
**Levels 8 to 9:** a REST API with three kinds of authorisation, and a firewall
**Levels 10 to 11:** signing out, sign-in for staff, and the right tool for each job
**Level 12:** the same system from an AWS SAM template
```

## Objectives

- [ ] Create a user pool and an app client, and sign users up and in
- [ ] Tell the ID, access and refresh tokens apart, and know what each is for
- [ ] Protect an HTTP API with a JWT authoriser
- [ ] Take the user's identity from verified claims, never from the request
- [ ] Use groups and scopes to limit what a user may do
- [ ] Run a Lambda trigger during sign-up
- [ ] Exchange a token for temporary AWS credentials with an identity pool
- [ ] Protect a REST API with Cognito, with your own check, and with IAM
- [ ] Block attacks, addresses and floods with AWS WAF
- [ ] Say when staff need IAM Identity Center instead of Cognito
- [ ] Explain what signing out does, and what it doesn't

## Level 0: Get ready

### What you need

- An AWS account that you use for learning, never one that runs real systems
- An IAM identity that may manage Cognito, Lambda, API Gateway, DynamoDB, S3, AWS WAF, IAM roles and logs. Don't use the root user.
- AWS CLI version 2, `curl`, `zip`, `openssl`, and a terminal running bash or zsh. On Windows, use WSL.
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

> **Cost:** close to zero. Cognito is free for the first 10,000 monthly active users who sign in directly, on the Lite and Essentials plans. A new user pool uses Essentials. The Plus plan has no free tier, so don't choose it here. The other services see only a few requests. The firewall in Level 9 costs about 1 US cent an hour while it exists.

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

## Level 3: An HTTP API that checks tokens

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
for name in notes check_sign_up who check_key; do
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
for name in notes check_sign_up who check_key; do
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
sha2 = "0.10"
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
for name in notes check_sign_up who check_key; do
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

## Level 7: AWS credentials for users and guests

**Goal:** let each user store files in S3 directly, without passing them through your API, and let guests read a public file.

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

### Step 7.3: Let guests in

A visitor should see the menu without an account. Put it in the bucket:

```bash
echo "Tea 3, coffee 4" > menu.txt
aws s3api put-object --bucket "$BUCKET" --key public/menu.txt --body menu.txt --query ETag
```

Guests get a role of their own. Its trust policy is the same as before, except for one word:

```bash
sed 's/"authenticated"/"unauthenticated"/' files-trust.json > guests-trust.json
```

Write a policy that allows only reading the public folder:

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

Create the role:

```bash
aws iam create-role --role-name dva-lab-user-guests-role \
  --assume-role-policy-document file://guests-trust.json --query Role.Arn
```

Attach the policy to it:

```bash
aws iam put-role-policy --role-name dva-lab-user-guests-role \
  --policy-name public-files --policy-document file://guests-policy.json
```

Allow guests in the identity pool. This command replaces all the settings, so it names the user pool again:

```bash
aws cognito-identity update-identity-pool --identity-pool-id "$IDENTITY_POOL_ID" \
  --identity-pool-name dva-lab-identities --allow-unauthenticated-identities \
  --cognito-identity-providers "ProviderName=$PROVIDER,ClientId=$CLIENT_ID,ServerSideTokenCheck=true" \
  --query AllowUnauthenticatedIdentities
```

Give each kind of visitor a role:

```bash
aws cognito-identity set-identity-pool-roles --identity-pool-id "$IDENTITY_POOL_ID" --roles \
  "authenticated=arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-user-files-role,unauthenticated=arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-user-guests-role"
```

Save this as `guest.sh`:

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

Read the menu as a guest:

```bash
chmod +x guest.sh
sleep 10
./guest.sh public/menu.txt
```

Save the name of Ana's private file. This prints nothing:

```bash
ANA_FILE="private/$(grep IDENTITY_ID ana.keys | cut -d'"' -f2)/hello.txt"
```

Try to read it as a guest:

```bash
./guest.sh "$ANA_FILE"
```

The same request for an identity was refused in Step 7.2. Now a guest gets keys **without any token**, and can read the menu. Ana's file gives `AccessDenied`. Everybody on the internet can become this guest, so give the role only what you would also print on a poster.

- [ ] A guest can read the menu, and nothing else
- [ ] You know that one identity pool can have two roles

> **For the exam:** "users upload directly to S3 or DynamoDB with temporary credentials" and "guest access" both mean an **identity pool**.

## Level 8: A REST API with three kinds of authorisation

**Goal:** protect an API in three ways, and see each of them refuse somebody.

An HTTP API is simpler and cheaper, and often all you need. It can also use your own code or IAM to check callers. A **REST API** costs more, and adds a ready-made Cognito authoriser and a place for a firewall. Yours checks Ana's tokens, a partner's key and AWS credentials, each on its own path.

Tokens and keys last one hour, so start with fresh ones. Sign in as Ana:

```bash
./sign-in.sh ana
```

Get new keys for her:

```bash
./get-keys.sh ana
```

### Step 8.1: Check tokens with Cognito

Every path uses the same small function, which only says who called:

::: python
Save this as `who.py`:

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
Save this as `who.mjs`:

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
Save this as `src/bin/who.rs`:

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

Package the code:

```bash
./build.sh
```

Create two roles that may write logs. The second one is for Step 8.2:

```bash
for name in who check-key; do
  aws iam create-role --role-name "dva-lab-user-$name-role" \
    --assume-role-policy-document file://lambda-trust.json --query Role.Arn
  aws iam attach-role-policy --role-name "dva-lab-user-$name-role" \
    --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
done
```

Create the function, once the new role is ready:

```bash
sleep 10
aws lambda create-function --function-name dva-lab-who \
  --runtime "$RUNTIME" --architectures arm64 --handler who.handler \
  --role "arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-user-who-role" \
  --zip-file fileb://dist/who.zip --timeout 5 --query FunctionName
```

Create the REST API, and keep its ID in `lab.env`:

```bash
REST_ID=$(aws apigateway create-rest-api --name dva-lab-tools \
  --endpoint-configuration types=REGIONAL --query id --output text)
echo "export REST_ID=$REST_ID" >> lab.env
```

Keep the ID of its first path, `/`, and the API's address too:

```bash
ROOT_ID=$(aws apigateway get-resources --rest-api-id "$REST_ID" --query "items[0].id" --output text)
echo "export ROOT_ID=$ROOT_ID" >> lab.env
echo "export REST_URL=https://${REST_ID}.execute-api.${AWS_REGION}.amazonaws.com/lab" >> lab.env
source lab.env
```

Let the API call the function:

```bash
aws lambda add-permission --function-name dva-lab-who \
  --statement-id allow-api --action lambda:InvokeFunction \
  --principal apigateway.amazonaws.com \
  --source-arn "arn:aws:execute-api:${AWS_REGION}:${ACCOUNT_ID}:${REST_ID}/*" --query Statement > /dev/null
```

Add an authoriser that checks your user pool's tokens:

```bash
POOL_AUTHORIZER=$(aws apigateway create-authorizer --rest-api-id "$REST_ID" \
  --name dva-lab-users --type COGNITO_USER_POOLS \
  --identity-source method.request.header.Authorization \
  --provider-arns "arn:aws:cognito-idp:${AWS_REGION}:${ACCOUNT_ID}:userpool/${POOL_ID}" \
  --query id --output text)
```

Save this as `add-path.sh`. It adds a path with a `GET` method, and you choose who may call it:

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

Add a path that asks for no scope:

```bash
chmod +x add-path.sh
./add-path.sh with-id COGNITO_USER_POOLS "$POOL_AUTHORIZER"
```

Add a second path that asks for one:

```bash
./add-path.sh with-access COGNITO_USER_POOLS "$POOL_AUTHORIZER" aws.cognito.signin.user.admin
```

Save this as `deploy-rest.sh`. A REST API changes only when you deploy it:

```bash
#!/bin/bash
aws apigateway create-deployment --rest-api-id "$REST_ID" --stage-name lab --query id
sleep 5
```

Deploy the API:

```bash
chmod +x deploy-rest.sh
./deploy-rest.sh
```

Save this as `call-rest.sh`:

```bash
#!/bin/bash
source "$1.tokens" || exit 1
[ "$3" = id ] && token=$ID_TOKEN || token=$ACCESS_TOKEN
curl -s -w ' [%{http_code}]\n' "$REST_URL$2" -H "authorization: Bearer $token"
```

Call the first path with Ana's ID token:

```bash
chmod +x call-rest.sh
./call-rest.sh ana /with-id id
```

Call it with her access token:

```bash
./call-rest.sh ana /with-id access
```

Call the second path with the access token:

```bash
./call-rest.sh ana /with-access access
```

Call it with the ID token:

```bash
./call-rest.sh ana /with-access id
```

You see 200, 401, 200 and 401. The method's scopes decide which token this authoriser accepts: **no scope means the ID token, and a scope means the access token**. In Level 5 the HTTP API answered `403` for a missing scope. A REST API answers `401`.

- [ ] Each path accepts only one of the two tokens
- [ ] You know where a REST API puts the claims: `requestContext.authorizer.claims`

> **For the exam:** "REST API", "Cognito" and "least work" together mean a **Cognito user pool authoriser**. REST APIs have also had JWT authorisers since November 2026, but older questions don't know that.

### Step 8.2: Check a key with your own code

A bakery wants to read your API. It has no user in your pool, only a key that you gave it. No ready-made authoriser knows that key, so write one. Make the key and its hash:

```bash
PARTNER_KEY=$(openssl rand -hex 24)
KEY_HASH=$(printf %s "$PARTNER_KEY" | openssl dgst -sha256 -r | cut -d ' ' -f 1)
echo "export PARTNER_KEY=$PARTNER_KEY KEY_HASH=$KEY_HASH" >> lab.env
source lab.env
```

The function gets only the hash, so nobody can read the key in its settings.

::: python
Save this as `check_key.py`:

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
Save this as `check_key.mjs`:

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
Save this as `src/bin/check_key.rs`:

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

The function returns an **IAM policy**, and a `context` with facts for your other function. The policy names only the path that was called. If an authoriser protects several paths, its policy must cover them all, because API Gateway keeps the answer for 5 minutes.

Package the code:

```bash
./build.sh
```

Create the function:

```bash
aws lambda create-function --function-name dva-lab-check-key \
  --runtime "$RUNTIME" --architectures arm64 --handler check_key.handler \
  --role "arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-user-check-key-role" \
  --zip-file fileb://dist/check_key.zip --timeout 5 \
  --environment "Variables={KEY_HASH=$KEY_HASH}" --query FunctionName
```

Wait until it is active:

```bash
aws lambda wait function-active-v2 --function-name dva-lab-check-key
```

Add it to the API as an authoriser:

```bash
KEY_AUTHORIZER=$(aws apigateway create-authorizer --rest-api-id "$REST_ID" \
  --name dva-lab-partners --type REQUEST \
  --identity-source method.request.header.x-partner-key \
  --authorizer-uri "arn:aws:apigateway:${AWS_REGION}:lambda:path/2015-03-31/functions/arn:aws:lambda:${AWS_REGION}:${ACCOUNT_ID}:function:dva-lab-check-key/invocations" \
  --query id --output text)
```

Let the API call it:

```bash
aws lambda add-permission --function-name dva-lab-check-key \
  --statement-id allow-api --action lambda:InvokeFunction \
  --principal apigateway.amazonaws.com \
  --source-arn "arn:aws:execute-api:${AWS_REGION}:${ACCOUNT_ID}:${REST_ID}/authorizers/${KEY_AUTHORIZER}" \
  --query Statement > /dev/null
```

Add a path for partners:

```bash
./add-path.sh partner CUSTOM "$KEY_AUTHORIZER"
```

Deploy the API:

```bash
./deploy-rest.sh
```

Call it without a key:

```bash
curl -s -w ' [%{http_code}]\n' "$REST_URL/partner"
```

Call it with a wrong key:

```bash
curl -s -w ' [%{http_code}]\n' "$REST_URL/partner" -H "x-partner-key: wrong"
```

Call it with the bakery's key:

```bash
curl -s -w ' [%{http_code}]\n' "$REST_URL/partner" -H "x-partner-key: $PARTNER_KEY"
```

You see 401, 403 and 200. Without the header, API Gateway refused the call and your authoriser never ran. With a wrong key it ran, and answered `Deny`.

- [ ] The bakery gets in with its key, and your function knows its name
- [ ] You can explain why one refusal is 401 and the other 403

### Step 8.3: Accept callers with AWS credentials

Ana already has temporary AWS keys from the identity pool. With **IAM authorisation**, a caller signs the request with such keys, and no token or code is needed. Add a path for it:

```bash
./add-path.sh signed AWS_IAM
```

Deploy the API:

```bash
./deploy-rest.sh
```

Save this as `signed-call.sh`:

```bash
#!/bin/bash
source "$1.keys" || exit 1
curl -s -w ' [%{http_code}]\n' "$REST_URL$2" \
  --aws-sigv4 "aws:amz:${AWS_REGION}:execute-api" \
  --user "$AWS_ACCESS_KEY_ID:$AWS_SECRET_ACCESS_KEY" \
  -H "x-amz-security-token: $AWS_SESSION_TOKEN"
```

Call it without a signature:

```bash
chmod +x signed-call.sh
curl -s -w ' [%{http_code}]\n' "$REST_URL/signed"
```

Call it as Ana, with a signature:

```bash
./signed-call.sh ana /signed
```

Both are refused with `403`, for different reasons. The first has no signature. The second is signed correctly, but Ana's role may only use S3. Write a policy for this one path:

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

Add it to the role of signed-in users:

```bash
aws iam put-role-policy --role-name dva-lab-user-files-role \
  --policy-name call-api --policy-document file://call-policy.json
```

Call it again as Ana:

```bash
sleep 10
./signed-call.sh ana /signed
```

Now it works, and the function sees the role that called. Ana's keys are the same as before. Only the role's policy changed, and IAM looks at it for every request.

- [ ] An unsigned call and a role without permission both get 403
- [ ] You know the permission that a caller needs: `execute-api:Invoke`

> **For the exam:** "another AWS service or account calls the API" means **IAM authorisation** with a request signed by **Signature Version 4**.

## Level 9: A firewall in front of the API

**Goal:** stop attacks, bad addresses and floods before they reach an authoriser.

**AWS WAF** looks at a request before any authoriser does. Its rules live in a **web ACL**.

> **Cost:** about 1 US cent for each hour that the web ACL exists, and much less for the requests. Do this level in one go. Its last command deletes everything again.

### Step 9.1: Write the rules

Create an empty list of bad addresses, and keep its ID and ARN:

```bash
read -r IP_SET_ID IP_SET_ARN <<< "$(aws wafv2 create-ip-set --name dva-lab-bad-addresses \
  --scope REGIONAL --ip-address-version IPV4 --addresses '[]' \
  --query 'Summary.[Id, ARN]' --output text)"
echo "export IP_SET_ID=$IP_SET_ID IP_SET_ARN=$IP_SET_ARN" >> lab.env
```

Write three rules. WAF reads them in the order of their priority:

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

- **`bad-addresses`** blocks every address in your list.
- **`sql-injection`** is a group of rules that AWS writes and updates.
- **`floods`** blocks an address that sends more than 100 requests in 5 minutes. That is too strict for most real apps, but easy to test.

### Step 9.2: Put the firewall in front of the API

Create the web ACL. Requests that no rule blocks may pass:

```bash
read -r ACL_ID ACL_ARN <<< "$(aws wafv2 create-web-acl --name dva-lab-firewall \
  --scope REGIONAL --default-action '{"Allow": {}}' --rules file://rules.json \
  --visibility-config SampledRequestsEnabled=true,CloudWatchMetricsEnabled=true,MetricName=dva-lab-firewall \
  --query 'Summary.[Id, ARN]' --output text)"
echo "export ACL_ID=$ACL_ID" >> lab.env
echo "export STAGE_ARN=arn:aws:apigateway:${AWS_REGION}::/restapis/${REST_ID}/stages/lab" >> lab.env
source lab.env
```

Save this as `remove-waf.sh`, so that you can stop the cost at any time:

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

Put the web ACL in front of the API's stage. If you see `WAFUnavailableEntityException`, wait a minute and repeat it:

```bash
chmod +x remove-waf.sh
sleep 30
aws wafv2 associate-web-acl --web-acl-arn "$ACL_ARN" --resource-arn "$STAGE_ARN"
```

### Step 9.3: Attack your own API

Give it a minute to start. Then make a harmless call without a token:

```bash
sleep 60
curl -s -w ' [%{http_code}]\n' -G "$REST_URL/with-id" --data-urlencode "name=Ana"
```

Make the same call with an attack in it:

```bash
curl -s -w ' [%{http_code}]\n' -G "$REST_URL/with-id" --data-urlencode "name=1' OR '1'='1"
```

The first gets `401` from the authoriser. The second gets `403`, although it has no token either: **WAF answered first**. If you still see 401, wait a minute and try again.

Save this as `block.sh`. It replaces the list of bad addresses:

```bash
#!/bin/bash
lock=$(aws wafv2 get-ip-set --name dva-lab-bad-addresses --scope REGIONAL \
  --id "$IP_SET_ID" --query LockToken --output text) || exit 1
aws wafv2 update-ip-set --name dva-lab-bad-addresses --scope REGIONAL \
  --id "$IP_SET_ID" --lock-token "$lock" --addresses "$1" > /dev/null
```

The **lock token** makes sure that two people don't overwrite each other's change. Block your own address:

```bash
chmod +x block.sh
./block.sh "[\"$(curl -s https://checkip.amazonaws.com)/32\"]"
```

Call the API with Ana's valid token:

```bash
sleep 30
./call-rest.sh ana /with-id id
```

Empty the list again:

```bash
./block.sh '[]'
```

Make the same call:

```bash
sleep 30
./call-rest.sh ana /with-id id
```

A valid token didn't help while the address was blocked. Now send 150 requests, which takes less than a minute:

```bash
for i in $(seq 1 150); do curl -s -o /dev/null "$REST_URL/with-id"; done
```

Call the API once more as Ana:

```bash
sleep 30
./call-rest.sh ana /with-id id
```

You get `403`, because your address sent too much. WAF counts often but not at once, so a short flood can pass before the rule works. If you see 200, wait half a minute and call again. The block ends by itself, about 5 minutes after the flood.

### Step 9.4: Delete the firewall

Delete the firewall now. If a message says that the web ACL is still in use, wait a minute and repeat it:

```bash
./remove-waf.sh
```

The same web ACL can protect a **user pool**: use the pool's ARN as the resource. It can't protect an HTTP API. There you would put CloudFront in front of the API, and WAF on CloudFront.

- [ ] You saw WAF block an attack, an address and a flood
- [ ] The web ACL is deleted

> **For the exam:** WAF blocks with `403`. API Gateway's own throttling answers `429`.

## Level 10: Sign out

**Goal:** see what happens to tokens after a sign-out.

### Step 10.1: Refresh, then sign out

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

## Level 11: Staff sign-in, and the right tool for each job

**Goal:** sign in the people who run your AWS accounts, and choose between all the tools of this lab.

### Step 11.1: Sign in your staff (optional)

Cognito is for the users of your app. **IAM Identity Center** is for the people who work on your AWS accounts. They sign in once and get temporary keys, so nobody needs an IAM user with permanent ones.

> **Read this before you start.** Identity Center itself is free, but access to accounts needs **AWS Organizations**. If your account isn't in an organisation, turning it on creates one. An account on the AWS **Free Plan** then changes to a paid plan, and **its free credits expire immediately**. If that is your account, only read this step. Also only read it if the account belongs to your company.

Check whether the account is in an organisation:

```bash
aws organizations describe-organization --query Organization.MasterAccountId
```

Continue only if you see `AWSOrganizationsNotInUseException`. Otherwise somebody else may already use Identity Center here.

Turning it on is the one part that you do in the console:

1. Open **IAM Identity Center** in the **Singapore** Region, and choose **Enable**.
2. Confirm that AWS may create an organisation, and choose **Enable** again.

Get the ID of your Identity Center and of its list of users:

```bash
read -r SSO_ARN STORE_ID <<< "$(aws sso-admin list-instances \
  --query 'Instances[0].[InstanceArn, IdentityStoreId]' --output text)"
echo "export SSO_ARN=$SSO_ARN STORE_ID=$STORE_ID" >> lab.env
```

Create a member of staff:

```bash
STAFF_ID=$(aws identitystore create-user --identity-store-id "$STORE_ID" \
  --user-name dva-lab-farah --display-name "Farah Lab" --name GivenName=Farah,FamilyName=Lab \
  --emails Value=farah@example.com,Type=work,Primary=true --query UserId --output text)
```

Create a **permission set**. It says what somebody may do in an account, and for how long:

```bash
SET_ARN=$(aws sso-admin create-permission-set --instance-arn "$SSO_ARN" \
  --name dva-lab-viewer --session-duration PT1H \
  --query PermissionSet.PermissionSetArn --output text)
echo "export STAFF_ID=$STAFF_ID SET_ARN=$SET_ARN" >> lab.env
```

Give it an AWS policy that lets people see lists, but not the data itself:

```bash
aws sso-admin attach-managed-policy-to-permission-set --instance-arn "$SSO_ARN" \
  --permission-set-arn "$SET_ARN" \
  --managed-policy-arn arn:aws:iam::aws:policy/job-function/ViewOnlyAccess
```

Join the three parts: **who**, **what** and **which account**:

```bash
aws sso-admin create-account-assignment --instance-arn "$SSO_ARN" \
  --principal-type USER --principal-id "$STAFF_ID" --permission-set-arn "$SET_ARN" \
  --target-type AWS_ACCOUNT --target-id "$ACCOUNT_ID" \
  --query AccountAssignmentCreationStatus.Status
```

A user made with a command has no password yet. In the console, open **Users**, then `dva-lab-farah`. Choose **Reset password**, and generate a one-time password.

Write a profile for the AWS CLI. It goes in a file of its own, so that your normal settings stay as they are:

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

Sign in as Farah. Your browser opens. Use the one-time password, choose a new one, and set up a second factor if you are asked:

```bash
AWS_CONFIG_FILE=staff.config aws sso login --sso-session dva-lab
```

Ask AWS who you are now:

```bash
AWS_CONFIG_FILE=staff.config aws sts get-caller-identity --profile dva-lab-staff
```

List the files in the bucket:

```bash
AWS_CONFIG_FILE=staff.config aws s3 ls "s3://$BUCKET/public/" --profile dva-lab-staff
```

Try to read one of them:

```bash
AWS_CONFIG_FILE=staff.config aws s3 cp "s3://$BUCKET/public/menu.txt" - --profile dva-lab-staff
```

The ARN contains `AWSReservedSSO_dva-lab-viewer`, a role that Identity Center made in your account. Farah can see the list, and gets `403` for the file. With ten accounts you would repeat only the assignment.

Sign out:

```bash
AWS_CONFIG_FILE=staff.config aws sso logout
```

Remove Farah's access:

```bash
aws sso-admin delete-account-assignment --instance-arn "$SSO_ARN" \
  --principal-type USER --principal-id "$STAFF_ID" --permission-set-arn "$SET_ARN" \
  --target-type AWS_ACCOUNT --target-id "$ACCOUNT_ID" \
  --query AccountAssignmentDeletionStatus.Status
```

Wait a little, then delete the permission set and the user:

```bash
sleep 20
aws sso-admin delete-permission-set --instance-arn "$SSO_ARN" --permission-set-arn "$SET_ARN"
aws identitystore delete-user --identity-store-id "$STORE_ID" --user-id "$STAFF_ID"
```

Keeping Identity Center costs nothing, and it is a good way to sign in to your own account. If you don't want it, open its **Settings**, then **Management**, and delete the configuration. After that, `aws organizations delete-organization` removes the organisation. Your account stays. Do this only if **this lab** created both.

- [ ] You can name the three parts of an assignment
- [ ] You can say when to choose Cognito, and when Identity Center

> **For the exam:** "employees", "many AWS accounts" and "single sign-on" mean **IAM Identity Center**. "Customers" or "app users" mean **Cognito**.

### Step 11.2: Choose the right tool

| You need | Choose | Try it in |
| --- | --- | --- |
| Sign-up and sign-in for an app | User pool | Level 1 |
| AWS credentials for app users | Identity pool | Level 7 |
| AWS credentials for guests | Identity pool with guest access | Step 7.3 |
| Token checks on an HTTP API | JWT authoriser | Level 3 |
| Token checks on a REST API | Cognito user pool authoriser | Step 8.1 |
| Your own rules, or tokens that aren't JWTs | Lambda authoriser | Step 8.2 |
| Callers that have AWS credentials | IAM authorisation | Step 8.3 |
| A block on SQL injection, bad IP addresses or floods of requests | AWS WAF | Level 9 |
| Sign-in for your employees across AWS accounts | IAM Identity Center | Step 11.1 |

AWS WAF can protect a REST API and a user pool, but it doesn't attach to an HTTP API. That is one reason to choose a REST API.

- [ ] You can choose between the four authorisers

## Level 12: Rebuild it with AWS SAM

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
| `401` from a REST API with a valid access token | The method asks for no scope, so it expects the ID token | Send the ID token, or add a scope to the method |
| `403` with `Missing Authentication Token` | The request isn't signed, or the path doesn't exist | Sign it, check the path, and deploy the API |
| `403` with `not authorized to perform: execute-api:Invoke` | The signature is right, but the role may not call this path | Add the permission to the role |
| `WAFUnavailableEntityException` | The new web ACL isn't ready yet | Wait a minute, and try again |
| `WAFAssociatedItemException` | The web ACL still protects something | Remove it from the stage, wait a minute, and delete it again |

## Clean up

Run this from the `~/dva-cognito-lab` folder. It deletes only what the lab created. If you stopped in the middle of Level 9, run `./remove-waf.sh` first. Step 11.1 has its own clean-up. If you skipped a level, ignore the "not found" messages for it.

### Step 1: Delete the SAM system, the API and the pools

```bash
source lab.env
sam delete --stack-name dva-lab-users --region "$AWS_REGION" --no-prompts
aws apigatewayv2 delete-api --api-id "$API_ID"
aws apigateway delete-rest-api --rest-api-id "$REST_ID"
aws cognito-identity delete-identity-pool --identity-pool-id "$IDENTITY_POOL_ID"
aws cognito-idp delete-user-pool --user-pool-id "$POOL_ID"
```

### Step 2: Delete the functions, table, bucket and roles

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

### Step 3: Check that nothing is left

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

All seven should come back empty, unless you still have resources from another lab. The last line removes the tokens, keys and password from your computer. SAM keeps its own bucket for deployments, called `aws-sam-cli-managed-default…`. Leave it if you use SAM elsewhere.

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
- How does an app give guests AWS credentials? :: With guest access in an identity pool, and a separate role for guests.
- Which token does a Cognito authoriser on a REST API expect? :: The ID token if the method has no scopes, and the access token if it has.
- What does a Lambda authoriser return? :: An IAM policy that allows or denies the call, and optional facts for the backend.
- Which permission lets a role call an API with IAM authorisation? :: `execute-api:Invoke`
- Which comes first, AWS WAF or the authoriser? :: AWS WAF.
- Cognito or IAM Identity Center? :: Cognito for an app's users, Identity Center for staff who use AWS accounts.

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
