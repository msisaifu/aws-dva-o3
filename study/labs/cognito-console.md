# Cognito lab in the AWS console

**Domains:** Security, Development with AWS Services, Troubleshooting and Optimization

This is the console version of the Cognito lab. You add sign-up and sign-in to a small notes service. Ana and Ben each see only their own notes, an administrator sees them all, and strangers see nothing. You build it by clicking, with real screenshots of the important screens. **Every level starts with the theory, then you do it in the console.** All the code is in **Python and Node.js**.

```flow
**Levels 1 to 2:** users, sign-in, and what is inside a token
**Levels 3 to 5:** an API that checks tokens, owners and groups
**Level 6:** your own rules at sign-up
**Level 7:** AWS credentials for users and guests
**Levels 8 to 9:** a REST API with three kinds of authorisation, and a firewall
**Levels 10 to 11:** signing out, sign-in for staff, and the right tool for each job
**Level 12:** the same system from a template
```

The levels have the same numbers and topics as in the [CLI version](cognito.html). Doing both is good practice, but clean up one before you start the other, because they use the same names. Every level ends with a checklist, which is a good place to stop.

## Objectives

- [ ] Create a user pool and an app client, and sign users up and in
- [ ] Tell the ID, access and refresh tokens apart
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
- An IAM identity that can manage Cognito, Lambda, API Gateway, DynamoDB, S3, AWS WAF, IAM and CloudFormation. Don't use the root user.
- A web browser. An app signs users in, not the console. You play the app in **AWS CloudShell**, a terminal inside the console.
- For Level 12, a way to make a zip file

New to Lambda or API Gateway? Do the [Lambda](lambda-console.html) and [API Gateway](api-gateway-console.html) console labs first. This one moves quickly through functions and routes.

> **Choose your language** with the tabs on any code block: Python or Node.js. Stay with it until the end.

> **Cost:** close to zero. Cognito is free for the first 10,000 monthly active users who sign in directly, on the Lite and Essentials plans. A new user pool uses Essentials. Don't choose the Plus plan here, because it has no free tier. The firewall in Level 9 costs about 1 US cent an hour while it exists.

### Step 0.1: Choose your Region

Sign in to the AWS console, open the Region menu at the top right, and choose **Asia Pacific (Singapore)**, `ap-southeast-1`.

The screenshots were taken in December 2026. AWS changes the console often, so a button may have moved. In the pictures and the text, `111122223333` stands for your account number. **Replace it with your own.** The other IDs in the pictures will also differ from yours.

- [ ] You are in the Singapore Region

## Level 1: Sign up and sign in

**Goal:** create a user pool, and get the first user into it.

### User pools and app clients

A **user pool** is a directory of users that also signs them in. An **app client** is one application's connection to it, with its own rules about how users may sign in.

- A web or mobile app can't hide a **client secret**, so its client has none. A server can have one.
- Real apps use Cognito's sign-in pages, called **managed login**, with the **authorisation code flow and PKCE**. Or they use SRP, which never sends the password.
- `USER_PASSWORD_AUTH` sends the password to Cognito over HTTPS. It is the easiest to try from a terminal, so this lab uses it.

### Step 1.1: Create the pool and the client

1. In **Cognito**, choose **User pools**, then **Create user pool**.
2. Choose **Single-page application (SPA)**, and enter the name `dva-lab-app`.
3. Under **Options for sign-in identifiers**, tick **Email**.
4. Leave **Enable self-registration** on. Under **Required attributes for sign-up**, select **email**.

![The application type, its name and the sign-in identifier.](images/cognito/define-app.webp)

5. Leave the return URL as it is, and choose **Create user directory**.

You named only the app. The console made up a name for the pool. Open **User pools**, choose the new pool, choose **Rename**, and enter `dva-lab-users`.

> **What the console added:** a domain for the sign-in pages, a check of each email address, and **deletion protection**. A pool made with the CLI has none of these unless you ask for them.

### Step 1.2: Allow sign-in with a password

1. In the pool, choose **App clients**, then `dva-lab-app`, then **Edit**.
2. Tick **Sign in with username and password: ALLOW_USER_PASSWORD_AUTH**.

![The sign-in flows of the app client. The password flow is off until you tick it.](images/cognito/client-flows.webp)

3. Choose **Save changes**. The page shows no client secret, because you chose a single-page application.

### Step 1.3: Sign up as an app

Open **CloudShell** with the terminal icon at the top, and paste this:

```bash
mkdir -p ~/dva-cognito && cd ~/dva-cognito
umask 077
cat > lab.env <<'END'
export AWS_REGION=ap-southeast-1 AWS_PAGER=""
export POOL_ID=$(aws cognito-idp list-user-pools --max-results 60 \
  --query "UserPools[?Name=='dva-lab-users'].Id" --output text)
export CLIENT_ID=$(aws cognito-idp list-user-pool-clients --user-pool-id $POOL_ID \
  --query "UserPoolClients[0].ClientId" --output text)
END
echo "export PASSWORD=Lab-$(openssl rand -hex 10)-Zz9" >> lab.env
source lab.env
```

Sign both users up:

```bash
for name in ana ben; do
  aws cognito-idp sign-up --client-id "$CLIENT_ID" \
    --username $name@example.com --password "$PASSWORD" --query UserConfirmed
done
```

It prints `false` twice. The two test users share a random password, which stays in this folder. `sign-up` is a public operation: an app calls it without AWS credentials.

> **When CloudShell reconnects**, run `cd ~/dva-cognito` and then `source lab.env`.

### Step 1.4: Confirm the users

1. In the pool, choose **Users**. A new user is **Unconfirmed** and can't sign in yet.

![Ana is waiting, and Ben is confirmed. The user name is a long ID, not the email address.](images/cognito/users.webp)

2. Cognito emails a code to a real user. Nobody reads mail at `example.com`, so do it as an administrator: open the user, and choose **Actions**, then **Confirm account**, then **Confirm**.
3. Do the same for the other user.

The long ID is the user's **`sub`**. It never changes, even if Ana changes her email address, so use it as the key for her data.

- [ ] Both users are **Confirmed**
- [ ] You can explain what an app client is

> **Exam link:** operations that start with `Admin` need IAM permissions, and belong on your server. `SignUp` and `InitiateAuth` can be called by an app.

## Level 2: Look inside the tokens

**Goal:** see what Cognito gives an app after sign-in.

### Three tokens

| | ID token | Access token | Refresh token |
| --- | --- | --- | --- |
| Purpose | Tells the app who signed in | Calls APIs | Gets new tokens |
| `token_use` | `id` | `access` | Apps can't read it |
| Email address | Yes | No | |
| The app client | `aud` | `client_id` | |
| Scopes | No | Yes | |

A JSON Web Token (JWT) is **signed, not encrypted**. Everybody can read it, but nobody can change it unnoticed. Never put a secret in one.

ID and access tokens last 1 hour by default, and you can choose from 5 minutes to 1 day. A refresh token lasts 30 days by default, but this page of the console set it to 5 days for our app.

### Step 2.1: Sign in and read the claims

Paste this into CloudShell. It makes two small tools:

```bash
cat > sign-in.sh <<'END'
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
END
cat > show.sh <<'END'
#!/bin/bash
source "$1.tokens" || exit 1
[ "$2" = id ] && token=$ID_TOKEN || token=$ACCESS_TOKEN
claims=$(echo "$token" | cut -d. -f2 | tr '_-' '/+')
while [ $(( ${#claims} % 4 )) -ne 0 ]; do claims="$claims="; done
echo "$claims" | openssl base64 -d -A | tr ',' '\n'
echo
END
chmod +x *.sh
```

Sign in as Ana:

```bash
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

You read both tokens without any key. Find `token_use`, `sub`, `iss` and `exp` in each. The access token also has the scope `aws.cognito.signin.user.admin`, which lets Ana read and change her own profile in Cognito.

> **Treat a token like a password.** Until it expires, whoever has it can act as the user. Don't paste a real one into a website to decode it.

- [ ] You found the claim that tells the two tokens apart
- [ ] You can say why a token must not contain secrets

## Level 3: An HTTP API that checks tokens

**Goal:** let API Gateway refuse strangers, before your code runs.

### What a JWT authoriser checks

```flow
The request arrives with `Authorization: Bearer …`
API Gateway checks the **signature, issuer, audience and expiry**
A check fails: 401 | All pass: the function runs with the claims
The function reads `sub` and touches only that user's items
```

The authoriser has two important settings. The **issuer** says whose signature to accept, and API Gateway fetches the public keys from there. The **audience** says for which app client the token must have been made.

### Step 3.1: Create the table and the role

1. In **DynamoDB**, create the table `dva-lab-user-notes`. The partition key is `owner`, and the sort key is `id`, both of type **String**.
2. In **IAM**, create a role for **AWS service**, **Lambda**. Attach `AWSLambdaBasicExecutionRole`, and name it `dva-lab-user-notes-role`.
3. Add this inline policy to the role with the name `notes`. Use your account number:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["dynamodb:PutItem", "dynamodb:Query", "dynamodb:Scan"],
      "Resource": "arn:aws:dynamodb:ap-southeast-1:111122223333:table/dva-lab-user-notes"
    }
  ]
}
```

### Step 3.2: Create the function

::: python
1. In **Lambda**, create the function `dva-lab-user-notes` with the runtime **Python 3.13** and the architecture **arm64**.
:::

::: node
1. In **Lambda**, create the function `dva-lab-user-notes` with the runtime **Node.js 24.x** and the architecture **arm64**.
:::

2. Turn on **Custom execution role**, and choose the existing role `dva-lab-user-notes-role`.
3. Replace the code with this, and choose **Deploy**:

::: python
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


def lambda_handler(event, context):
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
:::

::: node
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
:::

4. Under **Configuration**, **Environment variables**, add `TABLE_NAME` with the value `dva-lab-user-notes`. Under **General configuration**, set the timeout to 15 seconds.

The function never checks a token. API Gateway has done that, and passes on the **claims**. The owner of a note is always the `sub` claim.

### Step 3.3: Create the API

1. In **API Gateway**, choose **Create API**, and build an **HTTP API** with the name `dva-lab-user-notes`.
2. Add a **Lambda** integration with the function `dva-lab-user-notes`.
3. Add three routes to it: `POST /notes`, `GET /notes` and `GET /all-notes`. Keep the stage `$default` with automatic deployment.

### Step 3.4: Add the authoriser

1. In the API, choose **Authorization**, then **Manage authorizers**, then **Create**. Keep **JWT**.
2. Enter the name `dva-lab-users`, and keep the identity source.
3. The issuer URL is `https://cognito-idp.ap-southeast-1.amazonaws.com/` followed by your **user pool ID**.
4. Choose **Add audience**, and enter the **client ID** of your app client.

![The authoriser. The issuer is your user pool, and the audience is your app client.](images/cognito/authorizer.webp)

5. Choose **Create**. Nothing is protected yet: open **Attach authorizers to routes**, choose the **GET** under `/all-notes`, select `dva-lab-users`, and choose **Attach authorizer**.

![A protected route has the label JWT Auth.](images/cognito/attached.webp)

6. Attach it to the two `/notes` routes too. **A route without the label is open to everybody.**

### Step 3.5: Call it

Paste this into CloudShell:

```bash
cat >> lab.env <<'END'
export API_URL=$(aws apigatewayv2 get-apis \
  --query "Items[?Name=='dva-lab-user-notes'].ApiEndpoint" --output text)
END
source lab.env
cat > call.sh <<'END'
#!/bin/bash
source "$1.tokens" || exit 1
[ "$4" = id ] && token=$ID_TOKEN || token=$ACCESS_TOKEN
curl -s -w ' [%{http_code}]\n' -X "$2" "$API_URL$3" \
  -H "authorization: Bearer $token" -H "content-type: application/json" ${5:+-d "$5"}
END
chmod +x call.sh
```

Call the API without a token:

```bash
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

- [ ] All three routes have the label **JWT Auth**
- [ ] Requests without a valid token get 401, and Ana can save a note

> **Exam link:** a **JWT authoriser** on an HTTP API works with any OpenID Connect provider. On a REST API, the classic choice is a **Cognito user pool authoriser**.

## Level 4: A valid token isn't enough

**Goal:** make sure that Ben can't reach Ana's notes.

### Who checks what

API Gateway knows that Ben is a real user. Only your code knows which data is his. If the code trusts an owner or a customer ID from the request, any signed-in user can read other people's data. The mistake is so common that it has names: **broken object level authorisation**, or insecure direct object reference.

### Step 4.1: Try to cheat

Sign in as Ben:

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

Ana's list is unchanged, and the note belongs to Ben. The function ignored the `owner` in the body and used the claim. To see it in the table, open **Explore table items** in DynamoDB: each item has the `sub` of the person who really sent it.

- [ ] Ben's note is in Ben's list only
- [ ] You can say who checks what: API Gateway the token, your code the owner

## Level 5: Groups and scopes

**Goal:** give one user more rights, and accept only the right kind of token.

### Rights inside a token

A **group** in the user pool appears in the user's tokens as the claim `cognito:groups`. A token never changes, so a new group only appears after the next sign-in or refresh. The same delay works against you when you **remove** a right.

A **scope** says what a token may be used for. Only access tokens have scopes. A route that asks for one therefore refuses ID tokens.

### Step 5.1: Make Ana an administrator

1. In the user pool, choose **Groups**, then **Create group**. Enter the name `admins`, and create it.
2. Open the group, choose **Add user to group**, select Ana, and choose **Add**.

![Ana joins the admins group.](images/cognito/add-to-group.webp)

3. Try it in CloudShell:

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

Ana's first call returns `403`, although she is already in the group: her token is older than that. After a new sign-in it works. Ben still gets `403`.

An HTTP API passes the list to your function as the text `[admins]`, which is why the code removes the brackets.

### Step 5.2: Accept access tokens only

First, run `./call.sh ana GET /notes id`. The API accepts the ID token, and it shouldn't.

1. In API Gateway, choose **Authorization**, and choose the **GET** under `/all-notes`.
2. Under **Authorization scopes**, choose **Add scope**, enter `aws.cognito.signin.user.admin`, and choose **Save**.

![The route now asks for a scope that only access tokens have.](images/cognito/scope.webp)

3. Do the same for the two `/notes` routes, and try both tokens:

```bash
./call.sh ana GET /notes id
```

Now the access token:

```bash
./call.sh ana GET /notes access
```

Now the ID token gets `403`, and the access token works. Real systems define their own scopes, such as `notes/read`, under **Resource servers** in the user pool. Tokens get those through managed login or the OAuth endpoints, not through `InitiateAuth`.

- [ ] You know why a new group needs a new token
- [ ] An ID token is refused

> **Exam link:** `401` means "I don't accept your token". `403` means "I accept it, but you may not do this".

## Level 6: Your own rules at sign-up

**Goal:** only accept colleagues, by running your code during sign-up.

### Lambda triggers

A user pool can call Lambda functions at certain moments. The function receives an event, may change its `response` part, and must return the whole event. Cognito waits at most 5 seconds.

| Trigger | Use it to |
| --- | --- |
| Pre sign-up | Accept, refuse or confirm a new user |
| Post confirmation | Create a profile, or send a welcome message |
| Pre token generation | Add, change or remove claims |
| Migrate user | Move users from an old system when they sign in |
| Define, create and verify auth challenge | Build your own sign-in steps |

### Step 6.1: Create the function

1. In IAM, create the role `dva-lab-user-check-sign-up-role` for Lambda, with only `AWSLambdaBasicExecutionRole`.
2. In Lambda, create the function `dva-lab-check-sign-up` with the same runtime as before. Turn on **Custom execution role**, and choose the new role.
3. Replace the code with this, and choose **Deploy**:

::: python
```python
def lambda_handler(event, context):
    email = event["request"]["userAttributes"].get("email", "")
    if not email.endswith("@example.com"):
        raise ValueError("Please use your work email address")
    event["response"]["autoConfirmUser"] = True
    return event
```
:::

::: node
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

### Step 6.2: Connect it to the pool

1. In the user pool, choose **Extensions**, then **Add Lambda trigger**.
2. Keep **Sign-up** and **Pre sign-up trigger**. Under **Assign Lambda function**, select `dva-lab-check-sign-up`.

![The trigger. The blue box says that the console adds the permission for you.](images/cognito/trigger.webp)

3. Choose **Add Lambda trigger**. With the CLI, you would have to add the permission yourself.

### Step 6.3: Try it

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

- [ ] Eve can't sign up, and Cara can
- [ ] You know what a trigger must return

> **Exam link:** "add a tenant ID to the token" means the **pre token generation** trigger.

## Level 7: AWS credentials for users and guests

**Goal:** let each user store files in S3 directly, without passing them through your API, and let guests read a public file.

### Identity pools

A user pool answers "who are you?". An **identity pool** answers "which AWS resources may you use?". It exchanges the ID token for temporary credentials of an IAM role.

- The role's **trust policy** should accept only this identity pool (`aud`), and only signed-in users (`amr`).
- In the role's permissions, `${cognito-identity.amazonaws.com:sub}` is replaced by the user's **identity ID** at each request. One role serves everybody, and each user gets their own folder.
- An identity pool can also give credentials to **guests**. You add that in Step 7.4.

### Step 7.1: Create the identity pool

1. In **S3**, create a bucket. Name it `dva-lab-files-` and some random letters and digits. Keep all the other settings.
2. In **Cognito**, choose **Identity pools**, then **Create identity pool**. Tick **Authenticated access** and **Amazon Cognito user pool**, and choose **Next**.

![Only signed-in users, and only from a user pool. Guest access stays off.](images/cognito/identity-trust.webp)

3. **Stop at the role.** Your console may offer to give the role its permissions automatically. This page said that such a role can use "most other AWS services", and every user of your app would get it. Choose **Customize**, then **Create new role**, and name it `dva-lab-user-files-role`.

![A role of your own. Automatic permissions would be far too wide for app users.](images/cognito/identity-role.webp)

4. Under the name, choose **Define parameters**. The trust policy needs the ID of the identity pool, which doesn't exist yet. Enter this ID, which belongs to nobody, and choose **Save**:

```text
ap-southeast-1:00000000-0000-0000-0000-000000000000
```

![A placeholder for the identity pool's ID. Nobody can use the role until you correct it.](images/cognito/identity-param.webp)

5. Go to the end of the panel, and choose **Create role**. Then choose **Next**.
6. Select your user pool and your app client. Keep **Use default authenticated role**, and choose **Next**.

![The identity pool trusts one user pool and one app client.](images/cognito/identity-provider.webp)

7. Enter the name `dva-lab-identities`, choose **Next**, then **Create identity pool**. Copy the **identity pool ID** from the list.

### Step 7.2: Correct the role

1. In **IAM**, open `dva-lab-user-files-role`, and choose **Trust relationships**, then **Edit trust policy**. Replace the ID full of zeros with your identity pool ID, and choose **Update policy**.

![The trust policy of the role for app users.](images/cognito/trust.webp)

2. On the **Permissions** tab, add this inline policy with the name `own-files`. Use the name of your bucket:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["s3:GetObject", "s3:PutObject"],
      "Resource": "arn:aws:s3:::YOUR-BUCKET/private/${cognito-identity.amazonaws.com:sub}/*"
    }
  ]
}
```

### Step 7.3: Exchange a token for credentials

Paste this into CloudShell. Put the name of your bucket in the first line:

```bash
echo "export BUCKET=YOUR-BUCKET" >> lab.env
cat >> lab.env <<'END'
export PROVIDER=cognito-idp.ap-southeast-1.amazonaws.com/$POOL_ID
export IDENTITY_POOL_ID=$(aws cognito-identity list-identity-pools --max-results 60 \
  --query "IdentityPools[?IdentityPoolName=='dva-lab-identities'].IdentityPoolId" --output text)
END
source lab.env
cat > get-keys.sh <<'END'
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
END
cat > files.sh <<'END'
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
END
chmod +x *.sh
echo "Hello from S3" > hello.txt
```

`files.sh ben ana get` means: as Ben, read from Ana's folder.

Ask for an identity without a token:

```bash
aws cognito-identity get-id --identity-pool-id "$IDENTITY_POOL_ID"
```

Sign both users in, and get temporary keys for them:

```bash
for name in ana ben; do ./sign-in.sh $name; ./get-keys.sh $name; done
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

- [ ] The trust policy contains your real identity pool ID
- [ ] Ana can save and read her file, and Ben can't read it

### Step 7.4: Let guests in

A visitor should see the menu without an account. Put the menu in the bucket:

```bash
echo "Tea 3, coffee 4" > menu.txt
aws s3api put-object --bucket "$BUCKET" --key public/menu.txt --body menu.txt --query ETag
```

1. In **IAM**, create a role, and choose **Custom trust policy**. Enter this policy with the ID of your identity pool. `unauthenticated` means guests:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": { "Federated": "cognito-identity.amazonaws.com" },
      "Action": "sts:AssumeRoleWithWebIdentity",
      "Condition": {
        "StringEquals": { "cognito-identity.amazonaws.com:aud": "YOUR-IDENTITY-POOL-ID" },
        "ForAnyValue:StringLike": { "cognito-identity.amazonaws.com:amr": "unauthenticated" }
      }
    }
  ]
}
```

2. Add no permissions yet, and name the role `dva-lab-user-guests-role`.
3. Open the role, and add this inline policy with the name `public-files`. Use the name of your bucket:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "s3:GetObject",
      "Resource": "arn:aws:s3:::YOUR-BUCKET/public/*"
    }
  ]
}
```

4. In **Cognito**, open the identity pool `dva-lab-identities`, and choose the **User access** tab. Under **Guest access**, turn it on, and choose the existing role `dva-lab-user-guests-role`.

Paste this into CloudShell:

```bash
cat > guest.sh <<'END'
#!/bin/bash
identity=$(aws cognito-identity get-id --identity-pool-id "$IDENTITY_POOL_ID" \
  --query IdentityId --output text) || exit 1
keys=$(aws cognito-identity get-credentials-for-identity --identity-id "$identity" \
  --output text --query "Credentials.[AccessKeyId, SecretKey, SessionToken]") || exit 1
read -r key secret token <<< "$keys"
export AWS_ACCESS_KEY_ID=$key AWS_SECRET_ACCESS_KEY=$secret AWS_SESSION_TOKEN=$token
unset AWS_PROFILE
aws s3api get-object --bucket "$BUCKET" --key "$1" copy.txt > /dev/null && cat copy.txt
END
chmod +x guest.sh
```

Read the menu as a guest:

```bash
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

A guest gets keys **without any token**, and can read the menu. Ana's file gives `AccessDenied`. Everybody on the internet can become this guest, so give the role only what you would also print on a poster.

- [ ] A guest can read the menu, and nothing else
- [ ] You know that one identity pool can have two roles

> **Exam link:** "users upload directly to S3 or DynamoDB with temporary credentials" and "guest access" both mean an **identity pool**.

## Level 8: A REST API with three kinds of authorisation

**Goal:** protect an API in three ways, and see each of them refuse somebody.

### Four ways to refuse a stranger

An HTTP API checks JWTs, and can also use your own code or IAM. A **REST API** has those last two as well, and adds a ready-made Cognito authoriser and a place for a firewall. They work in this order:

```flow
The request reaches the REST API
**AWS WAF** looks for attacks, bad addresses and floods: 403
**The authoriser** of the method checks the caller: 401 or 403
Your function runs, and knows who called
```

> Step 7.4 and Levels 8, 9 and 11 have no screenshots. The steps follow the AWS documentation, so a button may have a slightly different name.

Tokens and keys last one hour, so start with fresh ones for Ana. Run this in CloudShell:

```bash
./sign-in.sh ana && ./get-keys.sh ana
```

### Step 8.1: Check tokens with Cognito

1. In **IAM**, create two roles for **Lambda** with only `AWSLambdaBasicExecutionRole`. Name them `dva-lab-user-who-role` and `dva-lab-user-check-key-role`.
2. In **Lambda**, create the function `dva-lab-who` with your runtime and **arm64**. Turn on **Custom execution role**, and choose `dva-lab-user-who-role`.
3. Replace the code with this, and choose **Deploy**. The function only says who called:

::: python
```python
import json


def lambda_handler(event, context):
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

4. In **API Gateway**, choose **Create API**, and build a **REST API**. Name it `dva-lab-tools`, and keep **Regional**.
5. Choose **Authorizers**, then **Create authorizer**. Name it `dva-lab-users`, and choose the type **Cognito**. Select your user pool, and enter `Authorization` as the token source.
6. In **Resources**, choose **Create resource**, and name it `with-id`.
7. Select `/with-id`, and choose **Create method**. Choose **GET** and **Lambda function**, turn on **Lambda proxy integration**, and select `dva-lab-who`. Under **Method request settings**, set **Authorization** to `dva-lab-users`. Leave the scopes empty.
8. Make a second resource `with-access` with the same method. This time, add the authorisation scope `aws.cognito.signin.user.admin`.
9. Choose **Deploy API**, then **New stage**, and name the stage `lab`.

Paste this into CloudShell:

```bash
cat >> lab.env <<'END'
export REST_ID=$(aws apigateway get-rest-apis \
  --query "items[?name=='dva-lab-tools'].id" --output text)
export REST_URL=https://$REST_ID.execute-api.ap-southeast-1.amazonaws.com/lab
END
source lab.env
cat > call-rest.sh <<'END'
#!/bin/bash
source "$1.tokens" || exit 1
[ "$3" = id ] && token=$ID_TOKEN || token=$ACCESS_TOKEN
curl -s -w ' [%{http_code}]\n' "$REST_URL$2" -H "authorization: Bearer $token"
END
chmod +x call-rest.sh
```

Call the first path with Ana's ID token:

```bash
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

> **Exam link:** "REST API", "Cognito" and "least work" together mean a **Cognito user pool authoriser**. REST APIs have also had JWT authorisers since November 2026, but older questions don't know that.

### Step 8.2: Check a key with your own code

A bakery wants to read your API. It has no user in your pool, only a key that you gave it. No ready-made authoriser knows that key, so write one. Make the key in CloudShell, and print its hash:

```bash
echo "export PARTNER_KEY=$(openssl rand -hex 24)" >> lab.env
source lab.env
printf %s "$PARTNER_KEY" | openssl dgst -sha256 -r | cut -d ' ' -f 1
```

1. In **Lambda**, create the function `dva-lab-check-key` with the role `dva-lab-user-check-key-role`. Replace the code with this, and choose **Deploy**:

::: python
```python
import hashlib
import hmac
import os


def lambda_handler(event, context):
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

2. Add the environment variable `KEY_HASH` with the hash as its value. Nobody can read the key itself in the function's settings.
3. In the API `dva-lab-tools`, create another authoriser. Name it `dva-lab-partners`, choose **Lambda**, and select `dva-lab-check-key`. For the event payload, choose **Request**. For the identity source, choose **Header**, and enter `x-partner-key`.
4. Create the resource `partner` with a **GET** method for `dva-lab-who`, as before. Set **Authorization** to `dva-lab-partners`.
5. Deploy the API to `lab`.

The function returns an **IAM policy**, and a `context` with facts for your other function. The policy names only the path that was called. If an authoriser protects several paths, its policy must cover them all, because API Gateway keeps the answer for 5 minutes.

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

Ana already has temporary AWS keys from the identity pool. With **IAM authorisation**, a caller signs the request with such keys, and no token or code is needed.

1. Create the resource `signed` with a **GET** method for `dva-lab-who`. Set **Authorization** to **AWS IAM**.
2. Deploy the API to `lab`.

Paste this into CloudShell:

```bash
cat > signed-call.sh <<'END'
#!/bin/bash
source "$1.keys" || exit 1
curl -s -w ' [%{http_code}]\n' "$REST_URL$2" \
  --aws-sigv4 "aws:amz:ap-southeast-1:execute-api" \
  --user "$AWS_ACCESS_KEY_ID:$AWS_SECRET_ACCESS_KEY" \
  -H "x-amz-security-token: $AWS_SESSION_TOKEN"
END
chmod +x signed-call.sh
```

Call it without a signature:

```bash
curl -s -w ' [%{http_code}]\n' "$REST_URL/signed"
```

Call it as Ana, with a signature:

```bash
./signed-call.sh ana /signed
```

Both are refused with `403`, for different reasons. The first has no signature. The second is signed correctly, but Ana's role may only use S3.

3. In **IAM**, add this inline policy to `dva-lab-user-files-role` with the name `call-api`. Use your account number and the ID of the API:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "execute-api:Invoke",
      "Resource": "arn:aws:execute-api:ap-southeast-1:111122223333:YOUR-API-ID/lab/GET/signed"
    }
  ]
}
```

Call it again as Ana:

```bash
./signed-call.sh ana /signed
```

Now it works, and the function sees the role that called. Ana's keys are the same as before. Only the role's policy changed, and IAM looks at it for every request.

- [ ] An unsigned call and a role without permission both get 403
- [ ] You know the permission that a caller needs: `execute-api:Invoke`

> **Exam link:** "another AWS service or account calls the API" means **IAM authorisation** with a request signed by **Signature Version 4**.

## Level 9: A firewall in front of the API

**Goal:** stop attacks, bad addresses and floods before they reach an authoriser.

### What a web ACL does

**AWS WAF** looks at a request before any authoriser does. Its rules live in a **web ACL**, which the newer console also calls a **protection pack**.

> **Cost:** about 1 US cent for each hour that the web ACL exists, and much less for the requests. Do this level in one go, and delete the web ACL at the end.

### Step 9.1: Create the firewall

1. Open **WAF & Shield**. These steps use the **standard** console. If you see the new one, open the standard one from the menu on the left.
2. Choose **IP sets**, then **Create IP set**. Name it `dva-lab-bad-addresses`, and choose the Region **Asia Pacific (Singapore)** and **IPv4**. Enter `192.0.2.1/32`, an address that belongs to nobody.
3. Choose **Web ACLs**, then **Create web ACL**. Choose **Regional resources** and Singapore, and name it `dva-lab-firewall`. Under **Associated AWS resources**, add the stage `lab` of `dva-lab-tools`.
4. Add three rules:

| Rule | How to add it |
| --- | --- |
| `bad-addresses` | **Add my own rules**, **IP set**, your IP set, **Block** |
| SQL injection | **Add managed rule groups**, **AWS managed rule groups**, **SQL database** |
| `floods` | **Add my own rules**, **Rule builder**, **Rate-based rule**, limit `100`, 5 minutes, **Block** |

5. Keep **Allow** as the default action, and put the rules in the order of the table. Go to the last page, and create the web ACL.

### Step 9.2: Attack your own API

Wait a minute. Then make a harmless call without a token:

```bash
curl -s -w ' [%{http_code}]\n' -G "$REST_URL/with-id" --data-urlencode "name=Ana"
```

Make the same call with an attack in it:

```bash
curl -s -w ' [%{http_code}]\n' -G "$REST_URL/with-id" --data-urlencode "name=1' OR '1'='1"
```

The first gets `401` from the authoriser. The second gets `403`, although it has no token either: **WAF answered first**. If you still see 401, wait a minute and try again.

Print the address of your CloudShell:

```bash
curl -s https://checkip.amazonaws.com
```

1. Add that address to the IP set, with `/32` at the end. Wait half a minute, and call the API with Ana's valid token:

```bash
./call-rest.sh ana /with-id id
```

You get `403`: a valid token doesn't help while the address is blocked.

2. Delete the address from the IP set. Wait half a minute, then send 150 requests:

```bash
for i in $(seq 1 150); do curl -s -o /dev/null "$REST_URL/with-id"; done
```

Call the API once more as Ana:

```bash
./call-rest.sh ana /with-id id
```

You get `403` again, because your address sent too much. WAF counts often but not at once. If you see 200, wait half a minute and call again. The block ends by itself, about 5 minutes after the flood.

### Step 9.3: Delete the firewall

**Delete the firewall now.** Open the web ACL, and choose **Associated AWS resources**. Select the stage, and choose **Disassociate**. Then delete the web ACL, and after it the IP set.

The same web ACL can protect a **user pool**. It can't protect an HTTP API. There you would put CloudFront in front of the API, and WAF on CloudFront.

- [ ] You saw WAF block an attack, an address and a flood
- [ ] The web ACL and the IP set are deleted

> **Exam link:** WAF blocks with `403`. API Gateway's own throttling answers `429`.

## Level 10: Sign out

**Goal:** see what happens to tokens after a sign-out.

### What a sign-out can't do

Signing a user out revokes the **refresh token**. But an access token carries everything that API Gateway needs, so nobody asks Cognito about it. It keeps working until it expires.

Keep access tokens short, for example 15 minutes, and let the app refresh them. If you must lock somebody out at once, your code has to check a list of its own.

### Step 10.1: Refresh, then sign out

1. Paste this into CloudShell. The refresh gets new tokens without a password:

```bash
cat > refresh.sh <<'END'
#!/bin/bash
source "$1.tokens" || exit 1
aws cognito-idp initiate-auth --client-id "$CLIENT_ID" \
  --auth-flow REFRESH_TOKEN_AUTH --auth-parameters "REFRESH_TOKEN=$REFRESH_TOKEN" \
  --query "AuthenticationResult.[TokenType, ExpiresIn]" --output text
END
chmod +x refresh.sh
```

Sign in as Ana:

```bash
./sign-in.sh ana
```

Get new tokens for her:

```bash
./refresh.sh ana
```

2. In the user pool, open Ana's page. Choose **Actions**, then **Sign out user**, and confirm.

![The administrator's actions for one user.](images/cognito/user-actions.webp)

3. Try both again:

```bash
./refresh.sh ana
```

Call the API with the token she already has:

```bash
./call.sh ana GET /notes
```

The refresh fails with `Refresh Token has been revoked`. The API call **still works**.

- [ ] You saw a token work after a sign-out
- [ ] You can explain why short access tokens are safer

## Level 11: Staff sign-in, and the right tool for each job

**Goal:** sign in the people who run your AWS accounts, and choose between all the tools of this lab.

### Customers and colleagues

Cognito is for the users of your app. **IAM Identity Center** is for the people who work on your AWS accounts. They sign in once and get temporary keys, so nobody needs an IAM user with permanent ones.

### Step 11.1: Sign in your staff (optional)

> **Read this before you start.** Identity Center itself is free, but access to accounts needs **AWS Organizations**. If your account isn't in an organisation, turning it on creates one. An account on the AWS **Free Plan** then changes to a paid plan, and **its free credits expire immediately**. If that is your account, only read this step. Also only read it if the account belongs to your company.

1. Open **AWS Organizations**. Continue only if the account isn't in an organisation yet. Otherwise somebody else may already use Identity Center here.
2. Open **IAM Identity Center** in Singapore, and choose **Enable**. Confirm that AWS may create an organisation, and choose **Enable** again.
3. Choose **Users**, then **Add user**. Enter the username `dva-lab-farah`, a name and an email address, and choose **Generate a one-time password**. Keep the password and the address of the **AWS access portal** that you see at the end.
4. Choose **Permission sets**, then **Create permission set**. Choose **Predefined permission set** and **ViewOnlyAccess**, and name it `dva-lab-viewer`. It says what somebody may do in an account, and for how long.
5. Choose **AWS accounts**, select your account, and choose **Assign users or groups**. Select `dva-lab-farah`, then `dva-lab-viewer`, and submit. An assignment joins three parts: **who**, **what** and **which account**.
6. Open the access portal in a **private window**, and sign in as `dva-lab-farah`. Choose a new password, and set up a second factor if you are asked.
7. Open your account, and choose `dva-lab-viewer`. In S3 you can see the files in your lab bucket. Try to open `menu.txt`: access is denied.

Look at the name at the top right. It contains `AWSReservedSSO_dva-lab-viewer`, a role that Identity Center made in your account. With ten accounts you would repeat only step 5.

8. Clean up: remove the assignment under **AWS accounts**, then delete the permission set and the user.

Keeping Identity Center costs nothing, and it is a good way to sign in to your own account. If you don't want it, open its **Settings**, then **Management**, and delete the configuration. After that, you can delete the organisation in the settings of **AWS Organizations**. Your account stays. Do this only if **this lab** created both.

- [ ] You can name the three parts of an assignment
- [ ] You can say when to choose Cognito, and when Identity Center

> **Exam link:** "employees", "many AWS accounts" and "single sign-on" mean **IAM Identity Center**. "Customers" or "app users" mean **Cognito**.

### Step 11.2: Choose the right tool

| You need | Choose | Try it in |
| --- | --- | --- |
| Sign-up and sign-in for an app | User pool | Level 1 |
| AWS credentials for app users | Identity pool | Level 7 |
| AWS credentials for guests | Identity pool with guest access | Step 7.4 |
| Token checks on an HTTP API | JWT authoriser | Level 3 |
| Token checks on a REST API | Cognito user pool authoriser | Step 8.1 |
| Your own rules, or tokens that aren't JWTs | Lambda authoriser | Step 8.2 |
| Callers that have AWS credentials | IAM authorisation | Step 8.3 |
| A block on SQL injection, bad IP addresses or floods of requests | AWS WAF | Level 9 |
| Sign-in for your employees across AWS accounts | IAM Identity Center | Step 11.1 |

AWS WAF can protect a REST API and a user pool, but it doesn't attach to an HTTP API. That is one reason to choose a REST API.

- [ ] You can choose between the four authorisers

## Level 12: Rebuild it from a template

**Goal:** describe users, trigger, API and function in one file.

### Safe defaults in a template

- `DefaultAuthorizer` protects **every** route, so a new one can't be left open by accident.
- The `Cognito` event connects the trigger and adds the permission to call the function.
- `AccessTokenValidity: 15` with the unit `minutes` makes access tokens short.
- Some changes, such as `UsernameAttributes`, **replace** the pool and lose its users. For a real pool, add `DeletionPolicy: Retain` and turn on deletion protection.

### Step 12.1: Prepare the files

::: python
On your computer, make `notes.zip` and `check_sign_up.zip` with the code from Steps 3.2 and 6.1. Each contains one file named `lambda_function.py`, at the top of the zip and not in a folder.
:::

::: node
On your computer, make `notes.zip` and `check_sign_up.zip` with the code from Steps 3.2 and 6.1. Each contains one file named `index.mjs`, at the top of the zip and not in a folder.
:::

Save this as `template.yaml`:

```yaml
AWSTemplateFormatVersion: "2010-09-09"
Transform: AWS::Serverless-2016-10-31
Description: DVA lab - notes with users

Parameters:
  Runtime:
    Type: String
    Default: python3.13
    AllowedValues: [python3.13, nodejs24.x]
  Handler:
    Type: String
    Default: lambda_function.lambda_handler
    AllowedValues: [lambda_function.lambda_handler, index.handler]
  CodeBucket:
    Type: String

Globals:
  Function:
    Runtime: !Ref Runtime
    Handler: !Ref Handler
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
      CodeUri:
        Bucket: !Ref CodeBucket
        Key: notes.zip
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
      CodeUri:
        Bucket: !Ref CodeBucket
        Key: check_sign_up.zip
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

Upload the three files to the top of your `dva-lab-files-` bucket. The app users can't read them, because their role allows only their own folder.

### Step 12.2: Create a role for CloudFormation

Without its own role, the stack would use all of your permissions. Make a narrower role first.

1. In IAM, create a role. Keep **AWS service**, choose **CloudFormation**, and select the use case **CloudFormation** below it. Name it `dva-lab-cfn-role`.
2. Add this inline policy with the name `build-users`:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "ReadTheCode",
      "Effect": "Allow",
      "Action": "s3:GetObject",
      "Resource": "arn:aws:s3:::dva-lab-files-*/*.zip"
    },
    {
      "Sid": "UseTheSamTransform",
      "Effect": "Allow",
      "Action": "cloudformation:CreateChangeSet",
      "Resource": "arn:aws:cloudformation:ap-southeast-1:aws:transform/Serverless-2016-10-31"
    },
    {
      "Sid": "ManageTheUserPool",
      "Effect": "Allow",
      "Action": [
        "cognito-idp:CreateUserPool", "cognito-idp:DescribeUserPool",
        "cognito-idp:UpdateUserPool", "cognito-idp:DeleteUserPool",
        "cognito-idp:GetUserPoolMfaConfig", "cognito-idp:SetUserPoolMfaConfig",
        "cognito-idp:CreateUserPoolClient", "cognito-idp:DescribeUserPoolClient",
        "cognito-idp:UpdateUserPoolClient", "cognito-idp:DeleteUserPoolClient",
        "cognito-idp:ListTagsForResource", "cognito-idp:TagResource"
      ],
      "Resource": "*"
    },
    {
      "Sid": "ManageTheApi",
      "Effect": "Allow",
      "Action": [
        "apigateway:GET", "apigateway:POST", "apigateway:PUT",
        "apigateway:PATCH", "apigateway:DELETE", "apigateway:TagResource"
      ],
      "Resource": [
        "arn:aws:apigateway:ap-southeast-1::/apis",
        "arn:aws:apigateway:ap-southeast-1::/apis/*",
        "arn:aws:apigateway:ap-southeast-1::/tags/*"
      ]
    },
    {
      "Sid": "ManageTheTableAndFunctions",
      "Effect": "Allow",
      "Action": ["dynamodb:*", "lambda:*"],
      "Resource": [
        "arn:aws:dynamodb:ap-southeast-1:*:table/dva-lab-users-*",
        "arn:aws:lambda:ap-southeast-1:*:function:dva-lab-users-*"
      ]
    },
    {
      "Sid": "ManageTheRoles",
      "Effect": "Allow",
      "Action": [
        "iam:CreateRole", "iam:DeleteRole", "iam:GetRole", "iam:PassRole",
        "iam:AttachRolePolicy", "iam:DetachRolePolicy", "iam:GetRolePolicy",
        "iam:PutRolePolicy", "iam:DeleteRolePolicy", "iam:TagRole", "iam:UntagRole"
      ],
      "Resource": "arn:aws:iam::*:role/dva-lab-users-*"
    }
  ]
}
```

Tables, functions and roles are limited by name. A user pool's ARN contains a random ID instead of its name, so that part can't be limited in the same way. Delete this role as soon as the lab is finished.

### Step 12.3: Create the stack

1. Open this **quick create** link. Replace `YOUR-BUCKET` twice:

```text
https://ap-southeast-1.console.aws.amazon.com/cloudformation/home?region=ap-southeast-1#/stacks/create/review?templateURL=https://YOUR-BUCKET.s3.ap-southeast-1.amazonaws.com/template.yaml&stackName=dva-lab-users&param_CodeBucket=YOUR-BUCKET
```

::: python
2. The bucket is already filled in. Keep `lambda_function.lambda_handler` and `python3.13`.
:::

::: node
2. The bucket is already filled in. Choose `index.handler` and `nodejs24.x`.
:::

3. Under **Permissions**, select `dva-lab-cfn-role`.
4. Read the boxes at the end, tick them, and choose **Create stack**. It takes about two minutes.

### Step 12.4: Try it

Take the two values from the **Outputs** tab, and paste this into CloudShell:

```bash
export API_URL=YOUR-API-URL CLIENT_ID=YOUR-CLIENT-ID
```

Sign Sam up:

```bash
aws cognito-idp sign-up --client-id "$CLIENT_ID" \
  --username sam@example.com --password "$PASSWORD" --query UserConfirmed
```

Sign in as Sam:

```bash
./sign-in.sh sam
```

Save a note:

```bash
./call.sh sam POST /notes access '{"text": "From the stack"}'
```

Read it with the access token:

```bash
./call.sh sam GET /notes
```

Try the ID token:

```bash
./call.sh sam GET /notes id
```

Go back to the settings of the first system:

```bash
source lab.env
```

The trigger confirms Sam, the access token works, and the ID token gets `403`.

- [ ] The stack is complete, and Sam can save a note
- [ ] You know why a default authoriser is safer

## When something goes wrong

| What you see | Likely cause | What to do |
| --- | --- | --- |
| `UserNotConfirmedException` | The user hasn't confirmed the address | Confirm with the code, or as an administrator |
| `NotAuthorizedException: Incorrect username or password` | A wrong password, or an unknown user | The pool hides which one, on purpose |
| `InvalidParameterException: USER_PASSWORD_AUTH flow not enabled` | The app client doesn't allow this flow | Tick it in Step 1.2 |
| `401` from the API with a fresh token | A wrong issuer or audience in the authoriser | Compare them with `iss` and `client_id` in the token |
| `401` after an hour | The token has expired | Sign in again, or refresh |
| `500` from the API, and `jwt` or `authorizer` in the log | The route has no authoriser, so there are no claims | Attach it to that route |
| `403` with `Forbidden` | The token lacks the route's scope | Send the access token, not the ID token |
| `403` after joining a group | The token is older than the change | Sign in again, or refresh |
| `UserLambdaValidationException` | Your trigger refused the user | Read the message, and the function's log |
| `Policy parameters incomplete` | The new role has no identity pool ID | Choose **Define parameters** in Step 7.1 |
| `InvalidIdentityPoolConfigurationException` | The role's trust policy names another pool | Correct the ID in Step 7.2 |
| You can't delete the user pool | Deletion protection is on, or it still has a domain | Follow step 4 of the clean-up |
| `401` from a REST API with a valid access token | The method asks for no scope, so it expects the ID token | Send the ID token, or add a scope to the method |
| `403` with `Missing Authentication Token` | The request isn't signed, or the path doesn't exist | Sign it, check the path, and deploy the API |
| `403` with `not authorized to perform: execute-api:Invoke` | The signature is right, but the role may not call this path | Add the permission to the role |
| `WAFUnavailableEntityException` | The new web ACL isn't ready yet | Wait a minute, and try again |
| `WAFAssociatedItemException` | The web ACL still protects something | Remove it from the stage, wait a minute, and delete it again |

## Clean up

Delete only what this lab created. Read the name on each page before you confirm, because a deletion can't be undone. If you skipped a level, skip its items here.

1. **Stack:** in CloudFormation, open the stack `dva-lab-users`, and choose **Delete stack**. Wait until it has gone. It needs `dva-lab-cfn-role`, so don't delete that role first.
2. **APIs and firewall:** in API Gateway, delete `dva-lab-user-notes` and `dva-lab-tools`. In WAF & Shield, check that the web ACL `dva-lab-firewall` and the IP set `dva-lab-bad-addresses` are gone, because the web ACL costs money every hour.
3. **Identity pool:** in Cognito, delete `dva-lab-identities`.
4. **User pool:** in Cognito, open `dva-lab-users`, and choose **Delete user pool**. Tick both boxes, for the domain and for deletion protection, and enter the name of the pool.
5. **Functions and table:** delete the functions `dva-lab-user-notes`, `dva-lab-check-sign-up`, `dva-lab-who` and `dva-lab-check-key` in Lambda, and the table `dva-lab-user-notes` in DynamoDB.
6. **Bucket:** in S3, select your `dva-lab-files-` bucket. Choose **Empty**, then **Delete**.
7. **Roles and policy:** in IAM, delete the roles `dva-lab-user-notes-role`, `dva-lab-user-check-sign-up-role`, `dva-lab-user-files-role`, `dva-lab-user-guests-role`, `dva-lab-user-who-role`, `dva-lab-user-check-key-role` and `dva-lab-cfn-role`. Under **Policies**, delete `dva-lab-user-files-rolePolicy`, which the console made with the role. API Gateway may also have made `AWSServiceRoleForAPIGateway`. It costs nothing, so you can leave it.
8. **Logs:** in CloudWatch, delete the log groups that start with `/aws/lambda/dva-lab-`, if they belong to this lab.
9. **Tokens and password:** in CloudShell, run `rm -r ~/dva-cognito`. CloudShell keeps your files, so this matters.

- [ ] No `dva-lab` pool, API, function, table, bucket, role, policy or stack is left
- [ ] The folder with the tokens is gone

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
