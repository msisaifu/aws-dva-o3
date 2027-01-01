# Week 2 project: one app, many companies, no leaks

**Domains:** Security, Development with AWS Services

You run a notes app that other companies pay for. Red Ltd and Blue Ltd both use it, and both share the same API, function and table. This is called a **multi-tenant** system, and each customer is a **tenant**. One question decides whether the business survives: can Blue ever read Red's notes? In the first version, yes, in four different ways. You find each one and close it.

```flow
Ben, who works at Blue: `GET /notes` with a token
**API Gateway**: is the token from **Amazon Cognito**, and still valid?
`notes` function: which company does the token name?
**AWS STS**: credentials that can open only Blue's items
**DynamoDB**: notes of all companies in one table
```

> **How to use a project:** every stage has the same four parts. **Build it simply**, **Watch it break**, **Fix it**, **Prove it**. In this project you break in yourself. Do it only in your own account.

## Objectives

- [ ] Replace a trusted header with a verified token
- [ ] Give a function only the permissions that it uses, and prove it
- [ ] Limit credentials to one company, so that a bug can't leak data
- [ ] Give a partner access without handing out access keys
- [ ] Say how long a token works after you remove a user

## Stage 0: Get ready

### What you need

- An AWS account that you use for learning, never one that runs real systems
- An IAM identity that can manage Lambda, API Gateway, Cognito, DynamoDB, IAM and CloudWatch Logs. Don't use the root user.
- AWS CLI version 2, `zip`, `curl`, and a terminal running bash or zsh. On Windows, use WSL.

The code is in **Node.js** and runs on AWS, so you don't have to install it, unless a stage says so.

### Step 0.1: Make a folder

```bash
mkdir -p ~/dva-tenants && cd ~/dva-tenants
```

Save this as `lab.env`:

```bash
export AWS_REGION=ap-southeast-1
export AWS_PAGER=""
export ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
```

Load it. Do this again in every new terminal:

```bash
source lab.env
```

### Step 0.2: Three small helpers

Real teams don't type long commands again and again, and you won't either. These three scripts do the repeated work.

Save this as `role.sh`. It creates a role for a function if there is none, and gives it the permissions in `NAME-policy.json`:

```bash
#!/bin/bash
set -e
role="dva-lab-$1-role"
if ! aws iam get-role --role-name "$role" > /dev/null 2>&1; then
  cat > trust.json <<EOF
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
  aws iam create-role --role-name "$role" \
    --assume-role-policy-document file://trust.json --query Role.RoleName
  aws iam attach-role-policy --role-name "$role" \
    --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
fi
if [ -f "$1-policy.json" ]; then
  aws iam put-role-policy --role-name "$role" --policy-name access \
    --policy-document "file://$1-policy.json"
fi
sleep 10
```

Save this as `deploy.sh`. It sends `NAME.mjs` to Lambda, with environment variables if you give any:

```bash
#!/bin/bash
set -e
name="dva-lab-$1"
rm -f "$1.zip"
zip -q "$1.zip" "$1.mjs"
if aws lambda get-function --function-name "$name" > /dev/null 2>&1; then
  aws lambda update-function-code --function-name "$name" \
    --zip-file "fileb://$1.zip" --query FunctionName
  aws lambda wait function-updated-v2 --function-name "$name"
  if [ -n "$2" ]; then
    aws lambda update-function-configuration --function-name "$name" \
      --environment "Variables={$2}" --query LastUpdateStatus > /dev/null
    aws lambda wait function-updated-v2 --function-name "$name"
  fi
else
  aws lambda create-function --function-name "$name" --runtime nodejs24.x \
    --architectures arm64 --handler "$1.handler" --timeout 10 --memory-size 256 \
    --role "arn:aws:iam::${ACCOUNT_ID}:role/$name-role" \
    --zip-file "fileb://$1.zip" --environment "Variables={$2}" --query FunctionName
  aws lambda wait function-active-v2 --function-name "$name"
fi
```

Save this as `invoke.sh`. It calls a function and shows its answer:

```bash
#!/bin/bash
rm -f reply.json
aws lambda invoke --function-name "dva-lab-$1" --payload "$2" \
  --cli-binary-format raw-in-base64-out reply.json > /dev/null || exit 1
cat reply.json
echo
```

Allow them to run:

```bash
chmod +x *.sh
```

> **Cost:** everything here is charged per request or per monthly user, and stays within a few cents. Finish with the clean-up.

## Stage 1: "I am Red", says Blue

**Goal:** never believe what a caller says about themselves.

### Build it simply

Create the table. The company is the partition key:

```bash
aws dynamodb create-table --table-name dva-lab-notes \
  --attribute-definitions AttributeName=company,AttributeType=S AttributeName=id,AttributeType=S \
  --key-schema AttributeName=company,KeyType=HASH AttributeName=id,KeyType=RANGE \
  --billing-mode PAY_PER_REQUEST --query TableDescription.TableStatus
```

Wait until it is ready:

```bash
aws dynamodb wait table-exists --table-name dva-lab-notes
```

The app sends the company's name in a header, and the function uses it.

Save this as `notes.mjs`:

```javascript
import { randomUUID } from "node:crypto";
import { DynamoDBClient } from "@aws-sdk/client-dynamodb";
import { DynamoDBDocumentClient, PutCommand, QueryCommand } from "@aws-sdk/lib-dynamodb";

const db = DynamoDBDocumentClient.from(new DynamoDBClient({}));
const TableName = process.env.TABLE;
const reply = (statusCode, body) => ({ statusCode, body: JSON.stringify(body) });

const companyOf = (event) => event.headers["x-company"];

export const handler = async (event) => {
  const company = companyOf(event);
  if (event.routeKey === "POST /notes") {
    const note = { company, id: randomUUID(), text: JSON.parse(event.body).text };
    await db.send(new PutCommand({ TableName, Item: note }));
    return reply(201, { id: note.id });
  }
  const { Items } = await db.send(new QueryCommand({
    TableName,
    KeyConditionExpression: "company = :company",
    ExpressionAttributeValues: { ":company": company },
  }));
  return reply(200, Items.map(({ company, text }) => ({ company, text })));
};
```

To save time, somebody gives the function every DynamoDB permission there is:

```bash
cat > notes-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [{ "Effect": "Allow", "Action": "dynamodb:*", "Resource": "*" }]
}
EOF
./role.sh notes
```

Create the function:

```bash
./deploy.sh notes TABLE=dva-lab-notes
```

Create the API:

```bash
API_ID=$(aws apigatewayv2 create-api --name dva-lab-notes \
  --protocol-type HTTP --query ApiId --output text)
echo "export API_ID=$API_ID" >> lab.env
echo "export API_URL=https://${API_ID}.execute-api.${AWS_REGION}.amazonaws.com" >> lab.env
source lab.env
```

Connect the function:

```bash
INTEGRATION_ID=$(aws apigatewayv2 create-integration --api-id "$API_ID" \
  --integration-type AWS_PROXY --payload-format-version 2.0 \
  --integration-uri "arn:aws:lambda:${AWS_REGION}:${ACCOUNT_ID}:function:dva-lab-notes" \
  --query IntegrationId --output text)
```

Add two routes, and a stage that deploys by itself:

```bash
for route in "POST /notes" "GET /notes"; do
  aws apigatewayv2 create-route --api-id "$API_ID" --route-key "$route" \
    --target "integrations/$INTEGRATION_ID" --query RouteKey
done
aws apigatewayv2 create-stage --api-id "$API_ID" \
  --stage-name '$default' --auto-deploy --query StageName
```

Let the API call the function:

```bash
aws lambda add-permission --function-name dva-lab-notes \
  --statement-id allow-api --action lambda:InvokeFunction \
  --principal apigateway.amazonaws.com \
  --source-arn "arn:aws:execute-api:${AWS_REGION}:${ACCOUNT_ID}:${API_ID}/*" --query Statement > /dev/null
```

Red saves a secret:

```bash
curl -s -X POST "$API_URL/notes" -H "X-Company: red" -d '{"text": "We will buy Green Ltd in May"}'
```

Blue saves a note too:

```bash
curl -s -X POST "$API_URL/notes" -H "X-Company: blue" -d '{"text": "Order new chairs"}'
```

### Watch it break

Ben works at Blue. He changes one word in the request:

```bash
curl -s "$API_URL/notes" -H "X-Company: red"
```

He reads Red's secret. A header, a query parameter, a body, a cookie that you didn't sign: **all of them are only claims**. Hiding the header in the app doesn't help, because anybody can use `curl`.

### Fix it: a token from Amazon Cognito

Users must sign in, and the company must come from something that they can't change: a **signed token**. Each company becomes a Cognito **group**, and Cognito writes the group into the token.

Create a user pool and an app client:

```bash
POOL_ID=$(aws cognito-idp create-user-pool --pool-name dva-lab-companies \
  --username-attributes email --query UserPool.Id --output text)
CLIENT_ID=$(aws cognito-idp create-user-pool-client --user-pool-id "$POOL_ID" \
  --client-name dva-lab-app --no-generate-secret \
  --explicit-auth-flows ALLOW_USER_PASSWORD_AUTH ALLOW_REFRESH_TOKEN_AUTH \
  --query UserPoolClient.ClientId --output text)
```

Keep both IDs, and a random password for the test users:

```bash
echo "export POOL_ID=$POOL_ID CLIENT_ID=$CLIENT_ID" >> lab.env
echo "export PASSWORD=Lab-$(openssl rand -hex 10)-Zz9" >> lab.env
source lab.env
```

Save this as `new-user.sh`. It creates a user and puts them into their company's group:

```bash
#!/bin/bash
set -e
aws cognito-idp sign-up --client-id "$CLIENT_ID" --username "$1@example.com" \
  --password "$PASSWORD" --query UserConfirmed > /dev/null
aws cognito-idp admin-confirm-sign-up --user-pool-id "$POOL_ID" --username "$1@example.com"
aws cognito-idp create-group --user-pool-id "$POOL_ID" --group-name "$2" > /dev/null
aws cognito-idp admin-add-user-to-group --user-pool-id "$POOL_ID" \
  --username "$1@example.com" --group-name "$2"
echo "$1 works at $2"
```

Create Ana at Red:

```bash
chmod +x new-user.sh
./new-user.sh ana red
```

Create Ben at Blue:

```bash
./new-user.sh ben blue
```

Let the API check every token before it calls your function:

```bash
AUTHORIZER_ID=$(aws apigatewayv2 create-authorizer --api-id "$API_ID" \
  --name companies --authorizer-type JWT --identity-source '$request.header.Authorization' \
  --jwt-configuration "Audience=$CLIENT_ID,Issuer=https://cognito-idp.${AWS_REGION}.amazonaws.com/${POOL_ID}" \
  --query AuthorizerId --output text)
```

Require it on both routes:

```bash
for id in $(aws apigatewayv2 get-routes --api-id "$API_ID" --query "Items[].RouteId" --output text); do
  aws apigatewayv2 update-route --api-id "$API_ID" --route-id "$id" \
    --authorization-type JWT --authorizer-id "$AUTHORIZER_ID" --query AuthorizationType
done
```

Take the company from the token, and from nowhere else:

```bash
perl -0pi -e 's/const companyOf = .*?;\n/const companyOf = ({ requestContext }) =>\n  requestContext.authorizer.jwt.claims["cognito:groups"].replace(\/[\\[\\]]\/g, "").split(" ")[0];\n/s' notes.mjs
grep -A 1 "const companyOf" notes.mjs
```

An HTTP API passes the list of groups as text, such as `[blue]`. That is why the code removes the brackets.

Deploy it:

```bash
./deploy.sh notes
```

### Prove it

Save this as `read.sh`. It signs a user in, and reads the notes with the access token:

```bash
#!/bin/bash
token=$(aws cognito-idp initiate-auth --client-id "$CLIENT_ID" --auth-flow USER_PASSWORD_AUTH \
  --auth-parameters "USERNAME=$1@example.com,PASSWORD=$PASSWORD" \
  --query AuthenticationResult.AccessToken --output text) || exit 1
echo "$token" > "$1.token"
curl -s -w ' [%{http_code}]\n' "$API_URL/notes$2" -H "Authorization: Bearer $token" -H "X-Company: red"
```

Ben tries the old trick without signing in:

```bash
curl -s -w ' [%{http_code}]\n' "$API_URL/notes" -H "X-Company: red"
```

Then he signs in, and still sends Red's name in the header:

```bash
chmod +x read.sh
./read.sh ben
```

The first answer is `401`. In the second, he sees only Blue's note. The header has no effect any more.

- [ ] You can name three parts of a request that a caller can invent

> **For the exam:** an HTTP API checks a JWT with two settings, the issuer and the audience. A REST API has a **Cognito authoriser** for the same job. For tokens of your own, use a **Lambda authoriser**.

## Stage 2: The function can do everything

**Goal:** make sure that broken code can do little harm.

### Watch it break

Imagine that an attacker gets code into your function, perhaps through an infected npm package. That code runs with the function's **role**. Ask IAM what the role may do:

```bash
aws iam simulate-principal-policy \
  --policy-source-arn "arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-notes-role" \
  --action-names dynamodb:Query dynamodb:PutItem dynamodb:Scan dynamodb:DeleteTable \
  --resource-arns "arn:aws:dynamodb:${AWS_REGION}:${ACCOUNT_ID}:table/payroll" \
  --query "EvaluationResults[].[EvalActionName, EvalDecision]" --output text
```

All four are `allowed`, on a table called `payroll` that has nothing to do with notes. The attacker could read and delete **every** table in the account.

### Fix it: least privilege

Look at the code: it uses `Query` and `PutItem`, on one table. That is the whole list.

```bash
cat > notes-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["dynamodb:Query", "dynamodb:PutItem"],
      "Resource": "arn:aws:dynamodb:${AWS_REGION}:${ACCOUNT_ID}:table/dva-lab-notes"
    }
  ]
}
EOF
./role.sh notes
```

### Prove it

Ask about the other table again:

```bash
aws iam simulate-principal-policy \
  --policy-source-arn "arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-notes-role" \
  --action-names dynamodb:Query dynamodb:PutItem dynamodb:Scan dynamodb:DeleteTable \
  --resource-arns "arn:aws:dynamodb:${AWS_REGION}:${ACCOUNT_ID}:table/payroll" \
  --query "EvaluationResults[].[EvalActionName, EvalDecision]" --output text
```

Make sure that the app still works:

```bash
./read.sh ben
```

Everything is `implicitDeny` now: nobody allowed it. The app needs no change.

- [ ] You can write a policy by reading the code

> **For the exam:** IAM Access Analyzer can write such a policy from CloudTrail's record of what a role really did. An **explicit deny** always wins over an allow. An implicit deny is only the default.

## Stage 3: One forgotten check

**Goal:** make a bug in your code harmless.

### Build it simply

Red's support team wants to read another company's notes during a migration. A developer adds a parameter for it in a hurry, and forgets to check who uses it:

```bash
perl -pi -e 's/^  const company = companyOf\(event\);/  const company = event.queryStringParameters?.company ?? companyOf(event);/' notes.mjs
./deploy.sh notes
```

### Watch it break

Ben signs in honestly, and adds a parameter:

```bash
./read.sh ben "?company=red"
```

He reads Red's secret again. Login works and the role is narrow, but the role must be able to read **all** companies, because the function serves all of them. So each line of code is the last line of defence, and one day somebody forgets a check.

### Fix it: credentials for one company only

Let **IAM** enforce the border as well. The function's own role loses the table completely. For each request, it borrows a second role from **AWS STS**, and writes the company into the session as a **tag**. The policy of that role allows only items whose partition key equals the tag.

Write the trust policy of the second role. Only your function may assume and tag it:

```bash
cat > company-trust.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": { "AWS": "arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-notes-role" },
      "Action": ["sts:AssumeRole", "sts:TagSession"]
    }
  ]
}
EOF
```

Write its permissions. `\${...}` is filled in by IAM for each session, not by your shell:

```bash
cat > company-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["dynamodb:Query", "dynamodb:PutItem"],
      "Resource": "arn:aws:dynamodb:${AWS_REGION}:${ACCOUNT_ID}:table/dva-lab-notes",
      "Condition": {
        "ForAllValues:StringEquals": { "dynamodb:LeadingKeys": ["\${aws:PrincipalTag/company}"] },
        "Null": { "dynamodb:LeadingKeys": "false" }
      }
    }
  ]
}
EOF
```

- **`dynamodb:LeadingKeys`** is the partition key that a request names.
- **`Null` … `false`** means "the request must name one". Without it, `ForAllValues` would also be true for a request without any key.

Create the role:

```bash
aws iam create-role --role-name dva-lab-company-role \
  --assume-role-policy-document file://company-trust.json --query Role.RoleName
aws iam put-role-policy --role-name dva-lab-company-role --policy-name access \
  --policy-document file://company-policy.json
```

The function's own role may now do only one thing: borrow that role.

```bash
cat > notes-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["sts:AssumeRole", "sts:TagSession"],
      "Resource": "arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-company-role"
    }
  ]
}
EOF
./role.sh notes
```

Save this as `notes.mjs`. The careless parameter is still there, on purpose:

```javascript
import { randomUUID } from "node:crypto";
import { DynamoDBClient } from "@aws-sdk/client-dynamodb";
import { DynamoDBDocumentClient, PutCommand, QueryCommand } from "@aws-sdk/lib-dynamodb";
import { AssumeRoleCommand, STSClient } from "@aws-sdk/client-sts";

const sts = new STSClient({});
const TableName = process.env.TABLE;
const clients = new Map();
const reply = (statusCode, body) => ({ statusCode, body: JSON.stringify(body) });

const companyOf = ({ requestContext }) =>
  requestContext.authorizer.jwt.claims["cognito:groups"].replace(/[\[\]]/g, "").split(" ")[0];

const tableFor = async (company) => {
  const known = clients.get(company);
  if (known && known.expires > Date.now() + 60_000) return known.db;
  const { Credentials } = await sts.send(new AssumeRoleCommand({
    RoleArn: process.env.ROLE,
    RoleSessionName: `notes-${company}`,
    Tags: [{ Key: "company", Value: company }],
    DurationSeconds: 900,
  }));
  const db = DynamoDBDocumentClient.from(new DynamoDBClient({
    credentials: {
      accessKeyId: Credentials.AccessKeyId,
      secretAccessKey: Credentials.SecretAccessKey,
      sessionToken: Credentials.SessionToken,
    },
  }));
  clients.set(company, { db, expires: Credentials.Expiration.getTime() });
  return db;
};

export const handler = async (event) => {
  const db = await tableFor(companyOf(event)); // always the company in the token
  const company = event.queryStringParameters?.company ?? companyOf(event); // the bug
  try {
    if (event.routeKey === "POST /notes") {
      const note = { company, id: randomUUID(), text: JSON.parse(event.body).text };
      await db.send(new PutCommand({ TableName, Item: note }));
      return reply(201, { id: note.id });
    }
    const { Items } = await db.send(new QueryCommand({
      TableName,
      KeyConditionExpression: "company = :company",
      ExpressionAttributeValues: { ":company": company },
    }));
    return reply(200, Items.map(({ company, text }) => ({ company, text })));
  } catch (error) {
    if (error.name !== "AccessDeniedException") throw error;
    console.error(JSON.stringify({ alert: "cross-company access", from: companyOf(event), to: company }));
    return reply(403, { message: "not your company" });
  }
};
```

Deploy it:

```bash
./deploy.sh notes "TABLE=dva-lab-notes,ROLE=arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-company-role"
```

### Prove it

Ben tries the parameter again:

```bash
./read.sh ben "?company=red"
```

Ben reads his own company's notes:

```bash
./read.sh ben
```

Look for the alert in the log:

```bash
aws logs tail /aws/lambda/dva-lab-notes --since 5m --format short | grep "cross-company"
```

The bug is still in the code, and it is **harmless**. DynamoDB itself refuses, and you also get a clear sign that somebody tried. Two independent checks are called **defence in depth**.

The credentials are kept for each company and renewed before they end. Otherwise, each request would pay for a call to STS.

Now remove the bug as well:

```bash
perl -pi -e 's/event\.queryStringParameters\?\.company \?\? companyOf\(event\); \/\/ the bug/companyOf(event);/' notes.mjs
./deploy.sh notes
```

- [ ] You can explain what happens if the code asks for the wrong company

> **For the exam:** "each customer may read only their own items in a shared table" means `dynamodb:LeadingKeys`. With session tags, one role serves every company. Without them, you would need one role for each.

## Stage 4: The partner's lost key

**Goal:** give another company access, without a password that lives for ever.

### Build it simply

Red's accountants want to copy Red's notes every night, from **their** AWS account. The quick answer is an IAM user with an access key:

```bash
aws iam create-user --user-name dva-lab-accountants --query User.UserName
aws iam create-access-key --user-name dva-lab-accountants \
  --query "AccessKey.[AccessKeyId, Status]" --output text
```

In real life you would now send the secret key by email.

### Watch it break

Ask when the key ends:

```bash
aws iam list-access-keys --user-name dva-lab-accountants \
  --query "AccessKeyMetadata[].[AccessKeyId, Status, CreateDate]" --output text
```

There is a creation date, and **no end date**. The key works until somebody remembers it. It will be in an email, on two laptops and, one day, in a public repository. Nobody can see who uses it.

Take it away:

```bash
KEY_ID=$(aws iam list-access-keys --user-name dva-lab-accountants \
  --query "AccessKeyMetadata[0].AccessKeyId" --output text)
aws iam delete-access-key --user-name dva-lab-accountants --access-key-id "$KEY_ID"
aws iam delete-user --user-name dva-lab-accountants
```

### Fix it: a role with an external ID

The partner uses their **own** identity, and asks STS for temporary access to a role in your account.

The external ID protects you from a mix-up. The accountants work for many companies. Without it, another customer could give them **your** role's ARN and make them fetch your data. This is the **confused deputy** problem. So each customer gets a different external ID, and your role accepts only its own.

Here your own account plays the partner. In real life, `Principal` holds **their** account number:

```bash
cat > partner-trust.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": { "AWS": "arn:aws:iam::${ACCOUNT_ID}:root" },
      "Action": "sts:AssumeRole",
      "Condition": { "StringEquals": { "sts:ExternalId": "red-7f3a91" } }
    }
  ]
}
EOF
```

The role reads Red's notes, and nothing else:

```bash
cat > partner-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "dynamodb:Query",
      "Resource": "arn:aws:dynamodb:${AWS_REGION}:${ACCOUNT_ID}:table/dva-lab-notes",
      "Condition": {
        "ForAllValues:StringEquals": { "dynamodb:LeadingKeys": ["red"] },
        "Null": { "dynamodb:LeadingKeys": "false" }
      }
    }
  ]
}
EOF
```

Create it:

```bash
aws iam create-role --role-name dva-lab-partner-role \
  --assume-role-policy-document file://partner-trust.json --query Role.RoleName
aws iam put-role-policy --role-name dva-lab-partner-role --policy-name access \
  --policy-document file://partner-policy.json
sleep 10
```

### Prove it

Save this as `partner.sh`. It assumes the role, then reads one company's notes:

```bash
#!/bin/bash
credentials=$(aws sts assume-role --role-arn "arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-partner-role" \
  --role-session-name nightly-copy --duration-seconds 900 ${2:+--external-id "$2"} --output text \
  --query "Credentials.[AccessKeyId, SecretAccessKey, SessionToken, Expiration]") || exit 1
read -r AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY AWS_SESSION_TOKEN expires <<< "$credentials"
export AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY AWS_SESSION_TOKEN
echo "access ends at $expires"
aws dynamodb query --table-name dva-lab-notes --key-condition-expression "company = :c" \
  --expression-attribute-values "{\":c\": {\"S\": \"$1\"}}" --query "Items[].text.S" --output text
```

Try without the external ID:

```bash
chmod +x partner.sh
./partner.sh red
```

Try with it:

```bash
./partner.sh red red-7f3a91
```

Try to read Blue's notes:

```bash
./partner.sh blue red-7f3a91
```

The first attempt is refused by STS and the last one by DynamoDB. The second works, and ends by itself after 15 minutes. CloudTrail records each use, with the session name `nightly-copy`.

- [ ] You can explain the confused deputy with the accountants

> **For the exam:** "a third party needs access to your account" means a role with `sts:ExternalId`. The external ID isn't a secret. It must only be different for each customer.

## Stage 5: Ben left the company an hour ago

**Goal:** know how long a token lives, and choose it on purpose.

### Watch it break

Ben signs in, and his token is saved in a file:

```bash
./read.sh ben
```

Blue dismisses him, and you block his account at once:

```bash
aws cognito-idp admin-disable-user --user-pool-id "$POOL_ID" --username ben@example.com
```

Ben still has the token from before:

```bash
curl -s -w ' [%{http_code}]\n' "$API_URL/notes" -H "Authorization: Bearer $(cat ben.token)"
```

It works, and it would for up to **one hour**. API Gateway checks the signature and the expiry time. It doesn't ask Cognito whether the user still exists. That is what makes tokens fast, and it is also their weakness.

### Fix it: short access tokens

You can't recall a token that is checked only by its signature. But you can make it short. The app gets a new one with its **refresh token**, and there Cognito **does** check the user.

Give access and ID tokens 5 minutes, the minimum, and refresh tokens one day:

```bash
aws cognito-idp update-user-pool-client --user-pool-id "$POOL_ID" --client-id "$CLIENT_ID" \
  --explicit-auth-flows ALLOW_USER_PASSWORD_AUTH ALLOW_REFRESH_TOKEN_AUTH \
  --access-token-validity 5 --id-token-validity 5 --refresh-token-validity 1 \
  --token-validity-units AccessToken=minutes,IdToken=minutes,RefreshToken=days \
  --query "UserPoolClient.[AccessTokenValidity, TokenValidityUnits.AccessToken]" --output text
```

This command replaces **all** settings of the client, so it repeats the sign-in flows.

### Prove it

Ben tries to sign in again:

```bash
./read.sh ben
```

He can't: `NotAuthorizedException`. His old token dies within its hour. From now on, such a gap is at most 5 minutes.

- [ ] You can say what gets worse when tokens are very short

> **For the exam:** access and ID tokens last 1 hour by default, and can last from 5 minutes to 1 day. `AdminUserGlobalSignOut` and `RevokeToken` stop **refreshing**. An API that checks only the signature still accepts the current access token until it expires.

## What you built

| It broke because | You added | Remember |
| --- | --- | --- |
| The company came from a header | A Cognito token and a JWT authoriser | Believe only what is signed |
| The role could do everything | Least privilege | Read the code, write the policy |
| One check was forgotten | Session tags and `LeadingKeys` | Let IAM be the second guard |
| A partner got an access key | A role with an external ID | Temporary beats permanent |
| A token outlived the user | Short access tokens | Signatures can't be called back |

### Go further

- [ ] Let Red's administrators, and nobody else, delete notes. Use a second group.
- [ ] Store attachments in S3 under `red/` and `blue/`, and use the same session tag in the bucket policy.
- [ ] Write an alarm that fires when the log contains `cross-company access`.

## Clean up

Delete the API, the user pool and the table:

```bash
source lab.env
aws apigatewayv2 delete-api --api-id "$API_ID"
aws cognito-idp delete-user-pool --user-pool-id "$POOL_ID"
aws dynamodb delete-table --table-name dva-lab-notes --query TableDescription.TableStatus
```

Delete the function:

```bash
aws lambda delete-function --function-name dva-lab-notes
aws logs delete-log-group --log-group-name /aws/lambda/dva-lab-notes
```

Delete the roles and the files with tokens:

```bash
aws iam detach-role-policy --role-name dva-lab-notes-role \
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
for name in notes company partner; do
  aws iam delete-role-policy --role-name "dva-lab-$name-role" --policy-name access
  aws iam delete-role --role-name "dva-lab-$name-role"
done
rm -f *.token
```

Check that nothing is left. All three lists should be empty:

```bash
aws lambda list-functions --query "Functions[?starts_with(FunctionName, 'dva-lab')].FunctionName"
aws iam list-roles --query "Roles[?starts_with(RoleName, 'dva-lab')].RoleName"
aws cognito-idp list-user-pools --max-results 60 --query "UserPools[?starts_with(Name, 'dva-lab')].Name"
```

- [ ] All three lists are empty

## Flashcards

- What is a tenant? :: One customer of a system that several customers share.
- Which parts of a request can a caller invent? :: All that isn't signed: headers, query parameters, the path and the body.
- What does a JWT authoriser of an HTTP API check? :: The signature, the issuer, the audience, the expiry time and, if you ask for them, scopes.
- Which condition key limits access to items by partition key? :: `dynamodb:LeadingKeys`.
- How can one role serve many tenants safely? :: With session tags, and `${aws:PrincipalTag/...}` in its policy.
- What does an external ID prevent? :: The confused deputy: a third party being tricked into using your role for somebody else.
- A user is disabled. Does their access token still work at an API with a JWT authoriser? :: Yes, until it expires.
- Implicit or explicit deny: which one can an allow overrule? :: Only the implicit one.

## Sources

- [JWT authorizers for HTTP APIs](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-jwt-authorizer.html)
- [Passing session tags in AWS STS](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_session-tags.html)
- [Using IAM policy conditions for fine-grained access control in DynamoDB](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/specifying-conditions.html)
- [Access to AWS accounts owned by third parties](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_common-scenarios_third-party.html)
- [Understanding user pool JSON web tokens](https://docs.aws.amazon.com/cognito/latest/developerguide/amazon-cognito-user-pools-using-tokens-with-identity-providers.html)

## Question 1

**Domain:** Security
**Topic:** IAM and DynamoDB

A SaaS application keeps the data of all customers in one DynamoDB table, with the customer ID as the partition key. The company wants to be sure that a programming error can't show one customer's data to another.

Which solution meets this requirement?

- A. Filter the results by customer ID in the Lambda function
- B. Encrypt the table with a customer-managed KMS key
- C. Assume a role with a session tag for the customer, and compare `dynamodb:LeadingKeys` with the tag
- D. Put the Lambda function into a private subnet

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Then DynamoDB refuses requests for other partition keys, whatever the code does. A filter (A) is the code that can have the error. The function can decrypt the whole table (B), and the network (D) says nothing about customers.

</details>

## Question 2

**Domain:** Security
**Topic:** AWS STS

An analytics vendor must read a bucket in your account. The vendor works for many AWS customers from a single AWS account.

Which approach is MOST secure?

- A. Create an IAM user for the vendor, and change its access key every 90 days
- B. Create a role that trusts the vendor's account and requires your external ID
- C. Make the bucket public for the vendor's IP addresses
- D. Share the credentials of the function that writes to the bucket

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The vendor gets temporary credentials, and the external ID stops the vendor's other customers from reaching your role through them. Access keys (A) live for a long time. IP addresses (C) don't identify anybody, and sharing credentials (D) hides who did what.

</details>

## Question 3

**Domain:** Security
**Topic:** Amazon Cognito

An API uses a JWT authoriser with a Cognito user pool. After an administrator disables a user, the user can still call the API for some time. The security team wants this time to be at most 5 minutes.

What should the developer change?

- A. The access token's validity in the app client
- B. The refresh token's validity in the app client
- C. The password policy of the user pool
- D. The throttling limits of the API

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The authoriser accepts an access token until it expires. Five minutes is the shortest validity. Refreshing (B) already fails for a disabled user. Passwords (C) and throttling (D) don't change how long a token is valid.

</details>
