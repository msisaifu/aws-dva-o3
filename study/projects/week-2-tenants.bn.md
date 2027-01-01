# সপ্তাহ 2-এর প্রজেক্ট: একটি app, অনেক company, কোনো leak নয়

**Domains:** Security, Development with AWS Services

আপনি একটি notes app চালান, যার জন্য অন্য company-রা টাকা দেয়। Red Ltd ও Blue Ltd দুটিই এটি ব্যবহার করে, আর দুটিই একই API, function ও table share করে। এমন system-কে বলে **multi-tenant** system, আর প্রতিটি customer একজন **tenant**। ব্যবসা টিকবে কি না, তা ঠিক করে একটি প্রশ্ন: Blue কি কখনো Red-এর note পড়তে পারে? প্রথম version-এ পারে, চারটি আলাদা উপায়ে। আপনি প্রতিটি খুঁজে বের করে বন্ধ করবেন।

```flow
বেন, যিনি Blue-তে কাজ করেন: token-সহ `GET /notes`
**API Gateway**: token কি **Amazon Cognito**-র দেওয়া, আর এখনো valid?
`notes` function: token-এ কোন company-র নাম আছে?
**AWS STS**: এমন credentials, যা শুধু Blue-র item খুলতে পারে
**DynamoDB**: সব company-র note একটি table-এ
```

> **প্রজেক্ট যেভাবে করবেন:** প্রতিটি পর্বে একই চারটি অংশ আছে। **সহজভাবে বানান**, **কোথায় ভাঙে দেখুন**, **সমাধান**, **প্রমাণ দেখুন**। এই প্রজেক্টে আপনি নিজেই system-এ ঢুকে পড়বেন। এটি শুধু নিজের account-এ করুন।

## Objectives

- [ ] বিশ্বাস করা header-এর বদলে যাচাই করা token ব্যবহার করা
- [ ] Function-কে শুধু সেই permission দেওয়া, যা সে ব্যবহার করে, এবং তা প্রমাণ করা
- [ ] Credentials একটি company-তে সীমাবদ্ধ রাখা, যাতে একটি bug থেকে data leak না হয়
- [ ] Access key না দিয়েই একজন partner-কে access দেওয়া
- [ ] User-কে সরানোর পরে token কতক্ষণ কাজ করে, তা বলতে পারা

## পর্ব 0: প্রস্তুতি

### যা যা লাগবে

- শেখার জন্য ব্যবহার করেন এমন একটি AWS account, আসল system চলে এমন account কখনো নয়
- এমন একটি IAM identity, যা Lambda, API Gateway, Cognito, DynamoDB, IAM ও CloudWatch Logs manage করতে পারে। Root user ব্যবহার করবেন না।
- AWS CLI version 2, `zip`, `curl`, আর bash বা zsh চলে এমন একটি terminal। Windows-এ WSL ব্যবহার করুন।

Code **Node.js**-এ লেখা, আর সেটি AWS-এ চলে। তাই কোনো ধাপে না বললে আপনাকে Node.js install করতে হবে না।

### ধাপ 0.1: একটি folder তৈরি করুন

```bash
mkdir -p ~/dva-tenants && cd ~/dva-tenants
```

এটি `lab.env` নামে সেভ করুন:

```bash
export AWS_REGION=ap-southeast-1
export AWS_PAGER=""
export ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
```

এটি load করুন। প্রতিটি নতুন terminal-এ আবার করতে হবে:

```bash
source lab.env
```

### ধাপ 0.2: তিনটি ছোট helper

আসল team-এ কেউ লম্বা command বারবার লেখে না, আপনিও লিখবেন না। এই তিনটি script বারবারের কাজগুলো করে।

এটি `role.sh` নামে সেভ করুন। Function-এর role না থাকলে এটি তৈরি করে, আর `NAME-policy.json`-এর permission দেয়:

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

এটি `deploy.sh` নামে সেভ করুন। এটি `NAME.mjs` Lambda-তে পাঠায়, আর environment variable দিলে সেগুলোও:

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

এটি `invoke.sh` নামে সেভ করুন। এটি একটি function call করে তার উত্তর দেখায়:

```bash
#!/bin/bash
rm -f reply.json
aws lambda invoke --function-name "dva-lab-$1" --payload "$2" \
  --cli-binary-format raw-in-base64-out reply.json > /dev/null || exit 1
cat reply.json
echo
```

এগুলো চালানোর অনুমতি দিন:

```bash
chmod +x *.sh
```

> **খরচ:** এখানে সবকিছুর চার্জ request বা মাসিক user হিসেবে, আর মোট খরচ কয়েক সেন্টের মধ্যে থাকে। শেষে cleanup করুন।

## পর্ব 1: Blue বলছে, "আমি Red"

**লক্ষ্য:** Caller নিজের সম্পর্কে যা বলে, তা কখনো বিশ্বাস না করা।

### সহজভাবে বানান

Table তৈরি করুন। Company হলো partition key:

```bash
aws dynamodb create-table --table-name dva-lab-notes \
  --attribute-definitions AttributeName=company,AttributeType=S AttributeName=id,AttributeType=S \
  --key-schema AttributeName=company,KeyType=HASH AttributeName=id,KeyType=RANGE \
  --billing-mode PAY_PER_REQUEST --query TableDescription.TableStatus
```

এটি ready হওয়া পর্যন্ত অপেক্ষা করুন:

```bash
aws dynamodb wait table-exists --table-name dva-lab-notes
```

App একটি header-এ company-র নাম পাঠায়, আর function সেটিই ব্যবহার করে।

এটি `notes.mjs` নামে সেভ করুন:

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

সময় বাঁচাতে কেউ একজন function-কে DynamoDB-র সব permission দিয়ে দিলেন:

```bash
cat > notes-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [{ "Effect": "Allow", "Action": "dynamodb:*", "Resource": "*" }]
}
EOF
./role.sh notes
```

Function তৈরি করুন:

```bash
./deploy.sh notes TABLE=dva-lab-notes
```

API তৈরি করুন:

```bash
API_ID=$(aws apigatewayv2 create-api --name dva-lab-notes \
  --protocol-type HTTP --query ApiId --output text)
echo "export API_ID=$API_ID" >> lab.env
echo "export API_URL=https://${API_ID}.execute-api.${AWS_REGION}.amazonaws.com" >> lab.env
source lab.env
```

Function-টি যুক্ত করুন:

```bash
INTEGRATION_ID=$(aws apigatewayv2 create-integration --api-id "$API_ID" \
  --integration-type AWS_PROXY --payload-format-version 2.0 \
  --integration-uri "arn:aws:lambda:${AWS_REGION}:${ACCOUNT_ID}:function:dva-lab-notes" \
  --query IntegrationId --output text)
```

দুটি route যোগ করুন, আর এমন একটি stage, যা নিজে নিজেই deploy হয়:

```bash
for route in "POST /notes" "GET /notes"; do
  aws apigatewayv2 create-route --api-id "$API_ID" --route-key "$route" \
    --target "integrations/$INTEGRATION_ID" --query RouteKey
done
aws apigatewayv2 create-stage --api-id "$API_ID" \
  --stage-name '$default' --auto-deploy --query StageName
```

API-কে function call করতে দিন:

```bash
aws lambda add-permission --function-name dva-lab-notes \
  --statement-id allow-api --action lambda:InvokeFunction \
  --principal apigateway.amazonaws.com \
  --source-arn "arn:aws:execute-api:${AWS_REGION}:${ACCOUNT_ID}:${API_ID}/*" --query Statement > /dev/null
```

Red একটি গোপন কথা সেভ করে:

```bash
curl -s -X POST "$API_URL/notes" -H "X-Company: red" -d '{"text": "We will buy Green Ltd in May"}'
```

Blue-ও একটি note সেভ করে:

```bash
curl -s -X POST "$API_URL/notes" -H "X-Company: blue" -d '{"text": "Order new chairs"}'
```

### কোথায় ভাঙে দেখুন

বেন Blue-তে কাজ করেন। তিনি request-এ একটি শব্দ বদলান:

```bash
curl -s "$API_URL/notes" -H "X-Company: red"
```

তিনি Red-এর গোপন কথা পড়ে ফেললেন। Header, query parameter, body, আপনার sign না করা cookie: **সবই শুধু দাবি**। App-এ header লুকিয়ে লাভ নেই, কারণ যে কেউ `curl` ব্যবহার করতে পারে।

### সমাধান: Amazon Cognito-র token

User-দের sign in করতে হবে, আর company-র নাম আসতে হবে এমন কিছু থেকে, যা তারা বদলাতে পারে না: একটি **sign করা token**। প্রতিটি company হবে একটি Cognito **group**, আর Cognito সেই group token-এ লিখে দেয়।

একটি user pool ও একটি app client তৈরি করুন:

```bash
POOL_ID=$(aws cognito-idp create-user-pool --pool-name dva-lab-companies \
  --username-attributes email --query UserPool.Id --output text)
CLIENT_ID=$(aws cognito-idp create-user-pool-client --user-pool-id "$POOL_ID" \
  --client-name dva-lab-app --no-generate-secret \
  --explicit-auth-flows ALLOW_USER_PASSWORD_AUTH ALLOW_REFRESH_TOKEN_AUTH \
  --query UserPoolClient.ClientId --output text)
```

দুটি ID রেখে দিন, সঙ্গে test user-দের জন্য একটি random password:

```bash
echo "export POOL_ID=$POOL_ID CLIENT_ID=$CLIENT_ID" >> lab.env
echo "export PASSWORD=Lab-$(openssl rand -hex 10)-Zz9" >> lab.env
source lab.env
```

নিচের script একজন user তৈরি করে তাকে তার company-র group-এ রাখে। এটি `new-user.sh` নামে সেভ করুন:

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

Red-এ আনাকে তৈরি করুন:

```bash
chmod +x new-user.sh
./new-user.sh ana red
```

Blue-তে বেনকে তৈরি করুন:

```bash
./new-user.sh ben blue
```

Function call করার আগে API যেন প্রতিটি token যাচাই করে:

```bash
AUTHORIZER_ID=$(aws apigatewayv2 create-authorizer --api-id "$API_ID" \
  --name companies --authorizer-type JWT --identity-source '$request.header.Authorization' \
  --jwt-configuration "Audience=$CLIENT_ID,Issuer=https://cognito-idp.${AWS_REGION}.amazonaws.com/${POOL_ID}" \
  --query AuthorizerId --output text)
```

দুটি route-এই এটি বাধ্যতামূলক করুন:

```bash
for id in $(aws apigatewayv2 get-routes --api-id "$API_ID" --query "Items[].RouteId" --output text); do
  aws apigatewayv2 update-route --api-id "$API_ID" --route-id "$id" \
    --authorization-type JWT --authorizer-id "$AUTHORIZER_ID" --query AuthorizationType
done
```

Company-র নাম token থেকে নিন, আর কোথাও থেকে নয়:

```bash
perl -0pi -e 's/const companyOf = .*?;\n/const companyOf = ({ requestContext }) =>\n  requestContext.authorizer.jwt.claims["cognito:groups"].replace(\/[\\[\\]]\/g, "").split(" ")[0];\n/s' notes.mjs
grep -A 1 "const companyOf" notes.mjs
```

HTTP API group-এর তালিকা text হিসেবে দেয়, যেমন `[blue]`। তাই code bracket-গুলো সরিয়ে দেয়।

Deploy করুন:

```bash
./deploy.sh notes
```

### প্রমাণ দেখুন

নিচের script একজন user-কে sign in করায়, আর access token দিয়ে note পড়ে। এটি `read.sh` নামে সেভ করুন:

```bash
#!/bin/bash
token=$(aws cognito-idp initiate-auth --client-id "$CLIENT_ID" --auth-flow USER_PASSWORD_AUTH \
  --auth-parameters "USERNAME=$1@example.com,PASSWORD=$PASSWORD" \
  --query AuthenticationResult.AccessToken --output text) || exit 1
echo "$token" > "$1.token"
curl -s -w ' [%{http_code}]\n' "$API_URL/notes$2" -H "Authorization: Bearer $token" -H "X-Company: red"
```

বেন sign in না করেই পুরোনো কৌশলটি চেষ্টা করেন:

```bash
curl -s -w ' [%{http_code}]\n' "$API_URL/notes" -H "X-Company: red"
```

তারপর তিনি sign in করেন, কিন্তু header-এ এখনো Red-এর নামই পাঠান:

```bash
chmod +x read.sh
./read.sh ben
```

প্রথম উত্তর `401`। দ্বিতীয়টিতে তিনি শুধু Blue-র note দেখেন। Header-এর আর কোনো প্রভাব নেই।

- [ ] Request-এর এমন তিনটি অংশের নাম বলতে পারেন, যা caller বানিয়ে লিখতে পারে

> **পরীক্ষার জন্য:** HTTP API দুটি setting দিয়ে JWT যাচাই করে: issuer ও audience। একই কাজের জন্য REST API-তে আছে **Cognito authoriser**। নিজের বানানো token-এর জন্য **Lambda authoriser** ব্যবহার করুন।

## পর্ব 2: Function সবকিছু করতে পারে

**লক্ষ্য:** Code নষ্ট হলেও যেন ক্ষতি কম হয়।

### কোথায় ভাঙে দেখুন

ধরুন, একজন attacker আপনার function-এ নিজের code ঢুকিয়ে দিল, হয়তো একটি সংক্রমিত npm package দিয়ে। সেই code চলে function-এর **role** নিয়ে। Role-টি কী কী করতে পারে, তা IAM-কে জিজ্ঞেস করুন:

```bash
aws iam simulate-principal-policy \
  --policy-source-arn "arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-notes-role" \
  --action-names dynamodb:Query dynamodb:PutItem dynamodb:Scan dynamodb:DeleteTable \
  --resource-arns "arn:aws:dynamodb:${AWS_REGION}:${ACCOUNT_ID}:table/payroll" \
  --query "EvaluationResults[].[EvalActionName, EvalDecision]" --output text
```

চারটিই `allowed`, তা-ও `payroll` নামের এমন একটি table-এ, যার সঙ্গে note-এর কোনো সম্পর্ক নেই। Attacker এই account-এর **প্রতিটি** table পড়তে ও delete করতে পারত।

### সমাধান: least privilege

Code দেখুন: এটি একটি table-এ `Query` ও `PutItem` ব্যবহার করে। পুরো তালিকা এটুকুই।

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

### প্রমাণ দেখুন

অন্য table-টি নিয়ে আবার জিজ্ঞেস করুন:

```bash
aws iam simulate-principal-policy \
  --policy-source-arn "arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-notes-role" \
  --action-names dynamodb:Query dynamodb:PutItem dynamodb:Scan dynamodb:DeleteTable \
  --resource-arns "arn:aws:dynamodb:${AWS_REGION}:${ACCOUNT_ID}:table/payroll" \
  --query "EvaluationResults[].[EvalActionName, EvalDecision]" --output text
```

App এখনো কাজ করে কি না দেখুন:

```bash
./read.sh ben
```

এখন সবই `implicitDeny`: কেউ এর অনুমতি দেয়নি। App-এ কোনো বদল লাগেনি।

- [ ] Code পড়ে একটি policy লিখতে পারেন

> **পরীক্ষার জন্য:** একটি role আসলে কী করেছে, তার CloudTrail record থেকে IAM Access Analyzer এমন policy লিখে দিতে পারে। **Explicit deny** সব সময় allow-এর ওপরে থাকে। Implicit deny শুধু default অবস্থা।

## পর্ব 3: একটি ভুলে যাওয়া check

**লক্ষ্য:** Code-এর একটি bug-কে নিরীহ করে দেওয়া।

### সহজভাবে বানান

Migration-এর সময় Red-এর support team অন্য একটি company-র note পড়তে চায়। একজন developer তাড়াহুড়ো করে এর জন্য একটি parameter যোগ করেন, কিন্তু কে সেটি ব্যবহার করছে তা যাচাই করতে ভুলে যান:

```bash
perl -pi -e 's/^  const company = companyOf\(event\);/  const company = event.queryStringParameters?.company ?? companyOf(event);/' notes.mjs
./deploy.sh notes
```

### কোথায় ভাঙে দেখুন

বেন সৎভাবেই sign in করেন, তারপর একটি parameter যোগ করেন:

```bash
./read.sh ben "?company=red"
```

তিনি আবার Red-এর গোপন কথা পড়ে ফেললেন। Login কাজ করছে, role-ও সীমিত। কিন্তু function সব company-কে সেবা দেয়, তাই role-কে **সব** company-র data পড়তে পারতেই হয়। ফলে code-এর প্রতিটি লাইনই শেষ প্রতিরক্ষা, আর একদিন কেউ না কেউ একটি check ভুলে যাবেই।

### সমাধান: শুধু একটি company-র credentials

সীমানাটি **IAM**-ও পাহারা দিক। Function-এর নিজের role table-এর access পুরোপুরি হারায়। প্রতিটি request-এর জন্য সে **AWS STS** থেকে দ্বিতীয় একটি role ধার নেয়, আর company-র নামটি session-এ **tag** হিসেবে লিখে দেয়। ওই role-এর policy শুধু সেই item-এর অনুমতি দেয়, যার partition key tag-এর সমান।

দ্বিতীয় role-এর trust policy লিখুন। শুধু আপনার function এটি assume ও tag করতে পারবে:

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

এর permission লিখুন। `\${...}` অংশটি প্রতিটি session-এ IAM পূরণ করে, আপনার shell নয়:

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

- **`dynamodb:LeadingKeys`** হলো request-এ যে partition key-র নাম থাকে।
- **`Null` … `false`** মানে "request-এ একটি key থাকতেই হবে"। এটি না থাকলে কোনো key ছাড়া request-এর জন্যও `ForAllValues` true হতো।

Role তৈরি করুন:

```bash
aws iam create-role --role-name dva-lab-company-role \
  --assume-role-policy-document file://company-trust.json --query Role.RoleName
aws iam put-role-policy --role-name dva-lab-company-role --policy-name access \
  --policy-document file://company-policy.json
```

Function-এর নিজের role এখন শুধু একটি কাজই করতে পারে: ওই role ধার নেওয়া।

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

অসাবধানে যোগ করা parameter-টি ইচ্ছা করেই এখনো রাখা আছে। এটি `notes.mjs` নামে সেভ করুন:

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

Deploy করুন:

```bash
./deploy.sh notes "TABLE=dva-lab-notes,ROLE=arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-company-role"
```

### প্রমাণ দেখুন

বেন আবার parameter-টি চেষ্টা করেন:

```bash
./read.sh ben "?company=red"
```

বেন নিজের company-র note পড়েন:

```bash
./read.sh ben
```

Log-এ alert-টি খুঁজুন:

```bash
aws logs tail /aws/lambda/dva-lab-notes --since 5m --format short | grep "cross-company"
```

Bug-টি এখনো code-এ আছে, কিন্তু এটি **নিরীহ**। DynamoDB নিজেই মানা করে, আর কেউ যে চেষ্টা করেছে তার পরিষ্কার চিহ্নও আপনি পান। দুটি স্বাধীন check থাকাকে বলে **defence in depth**।

Credentials প্রতিটি company-র জন্য রেখে দেওয়া হয়, আর শেষ হওয়ার আগে নতুন করে নেওয়া হয়। না হলে প্রতিটি request-এ STS call-এর জন্য বাড়তি সময় লাগত।

এবার bug-টিও সরিয়ে দিন:

```bash
perl -pi -e 's/event\.queryStringParameters\?\.company \?\? companyOf\(event\); \/\/ the bug/companyOf(event);/' notes.mjs
./deploy.sh notes
```

- [ ] Code ভুল company-র data চাইলে কী হয়, তা ব্যাখ্যা করতে পারেন

> **পরীক্ষার জন্য:** "each customer may read only their own items in a shared table" মানে `dynamodb:LeadingKeys`। Session tag থাকলে একটি role-ই সব company-র কাজ করে। না থাকলে প্রতিটির জন্য আলাদা role লাগত।

## পর্ব 4: Partner-এর হারানো key

**লক্ষ্য:** চিরকাল চলে এমন password ছাড়াই অন্য company-কে access দেওয়া।

### সহজভাবে বানান

Red-এর accountant-রা প্রতি রাতে **নিজেদের** AWS account থেকে Red-এর note copy করতে চান। সহজ উত্তর হলো access key-সহ একটি IAM user:

```bash
aws iam create-user --user-name dva-lab-accountants --query User.UserName
aws iam create-access-key --user-name dva-lab-accountants \
  --query "AccessKey.[AccessKeyId, Status]" --output text
```

বাস্তবে এখন আপনি secret key-টি email-এ পাঠাতেন।

### কোথায় ভাঙে দেখুন

Key-টির মেয়াদ কবে শেষ, জিজ্ঞেস করুন:

```bash
aws iam list-access-keys --user-name dva-lab-accountants \
  --query "AccessKeyMetadata[].[AccessKeyId, Status, CreateDate]" --output text
```

তৈরির তারিখ আছে, কিন্তু **শেষের তারিখ নেই**। কেউ মনে না করা পর্যন্ত key-টি কাজ করতেই থাকে। এটি থাকবে একটি email-এ, দুটি laptop-এ, আর একদিন একটি public repository-তে। কে এটি ব্যবহার করছে, কেউ দেখতে পায় না।

এটি সরিয়ে নিন:

```bash
KEY_ID=$(aws iam list-access-keys --user-name dva-lab-accountants \
  --query "AccessKeyMetadata[0].AccessKeyId" --output text)
aws iam delete-access-key --user-name dva-lab-accountants --access-key-id "$KEY_ID"
aws iam delete-user --user-name dva-lab-accountants
```

### সমাধান: external ID-সহ একটি role

Partner **নিজের** identity ব্যবহার করে, আর আপনার account-এর একটি role-এর জন্য STS-এর কাছে সাময়িক access চায়।

External ID আপনাকে একটি গোলমাল থেকে বাঁচায়। Accountant-রা অনেক company-র কাজ করেন। এটি না থাকলে তাঁদের অন্য কোনো customer তাঁদেরকে **আপনার** role-এর ARN দিয়ে আপনার data আনিয়ে নিতে পারত। এটিই **confused deputy** সমস্যা। তাই প্রতিটি customer আলাদা external ID পায়, আর আপনার role শুধু নিজেরটি গ্রহণ করে।

এখানে আপনার নিজের account-ই partner-এর ভূমিকায় আছে। বাস্তবে `Principal`-এ থাকে **তাঁদের** account number:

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

Role-টি Red-এর note পড়ে, আর কিছু নয়:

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

এটি তৈরি করুন:

```bash
aws iam create-role --role-name dva-lab-partner-role \
  --assume-role-policy-document file://partner-trust.json --query Role.RoleName
aws iam put-role-policy --role-name dva-lab-partner-role --policy-name access \
  --policy-document file://partner-policy.json
sleep 10
```

### প্রমাণ দেখুন

নিচের script role-টি assume করে, তারপর একটি company-র note পড়ে। এটি `partner.sh` নামে সেভ করুন:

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

External ID ছাড়া চেষ্টা করুন:

```bash
chmod +x partner.sh
./partner.sh red
```

External ID-সহ চেষ্টা করুন:

```bash
./partner.sh red red-7f3a91
```

Blue-র note পড়ার চেষ্টা করুন:

```bash
./partner.sh blue red-7f3a91
```

প্রথম চেষ্টাটি STS ফিরিয়ে দেয়, আর শেষেরটি DynamoDB। দ্বিতীয়টি কাজ করে, আর 15 মিনিট পরে নিজে থেকেই শেষ হয়। CloudTrail প্রতিটি ব্যবহার লিখে রাখে, `nightly-copy` session নাম-সহ।

- [ ] Accountant-দের উদাহরণ দিয়ে confused deputy ব্যাখ্যা করতে পারেন

> **পরীক্ষার জন্য:** "a third party needs access to your account" মানে `sts:ExternalId`-সহ একটি role। External ID গোপন কিছু নয়। শুধু প্রতিটি customer-এর জন্য আলাদা হতে হবে।

## পর্ব 5: বেন এক ঘণ্টা আগে company ছেড়েছেন

**লক্ষ্য:** একটি token কতক্ষণ বাঁচে তা জানা, আর ভেবেচিন্তে সেটি ঠিক করা।

### কোথায় ভাঙে দেখুন

বেন sign in করেন, আর তাঁর token একটি file-এ সেভ হয়:

```bash
./read.sh ben
```

Blue তাঁকে চাকরি থেকে বাদ দেয়, আর আপনি সঙ্গে সঙ্গে তাঁর account বন্ধ করেন:

```bash
aws cognito-idp admin-disable-user --user-pool-id "$POOL_ID" --username ben@example.com
```

বেনের কাছে এখনো আগের token-টি আছে:

```bash
curl -s -w ' [%{http_code}]\n' "$API_URL/notes" -H "Authorization: Bearer $(cat ben.token)"
```

এটি কাজ করে, আর **এক ঘণ্টা** পর্যন্ত কাজ করত। API Gateway signature ও মেয়াদ যাচাই করে। User এখনো আছে কি না, তা Cognito-কে জিজ্ঞেস করে না। এজন্যই token দ্রুত, আর এটিই তার দুর্বলতা।

### সমাধান: অল্প সময়ের access token

যে token শুধু signature দিয়ে যাচাই হয়, সেটি আপনি ফেরত নিতে পারেন না। কিন্তু তার মেয়াদ কমাতে পারেন। App তার **refresh token** দিয়ে নতুন token নেয়, আর সেখানে Cognito user-কে **ঠিকই** যাচাই করে।

Access ও ID token-কে 5 মিনিট দিন, যা সর্বনিম্ন, আর refresh token-কে একদিন:

```bash
aws cognito-idp update-user-pool-client --user-pool-id "$POOL_ID" --client-id "$CLIENT_ID" \
  --explicit-auth-flows ALLOW_USER_PASSWORD_AUTH ALLOW_REFRESH_TOKEN_AUTH \
  --access-token-validity 5 --id-token-validity 5 --refresh-token-validity 1 \
  --token-validity-units AccessToken=minutes,IdToken=minutes,RefreshToken=days \
  --query "UserPoolClient.[AccessTokenValidity, TokenValidityUnits.AccessToken]" --output text
```

এই command client-এর **সব** setting বদলে দেয়, তাই এতে sign-in flow-গুলো আবার লেখা আছে।

### প্রমাণ দেখুন

বেন আবার sign in করার চেষ্টা করেন:

```bash
./read.sh ben
```

তিনি পারেন না: `NotAuthorizedException`। তাঁর পুরোনো token নিজের এক ঘণ্টার মধ্যেই শেষ হয়। এখন থেকে এমন ফাঁক বড়জোর 5 মিনিটের।

- [ ] Token-এর মেয়াদ খুব কম হলে কোন জিনিসটি খারাপ হয়, তা বলতে পারেন

> **পরীক্ষার জন্য:** Access ও ID token default-এ 1 ঘণ্টা চলে, আর 5 মিনিট থেকে 1 দিন পর্যন্ত রাখা যায়। `AdminUserGlobalSignOut` ও `RevokeToken` শুধু **refresh** বন্ধ করে। যে API শুধু signature যাচাই করে, সেটি মেয়াদ শেষ না হওয়া পর্যন্ত বর্তমান access token গ্রহণ করতেই থাকে।

## যা বানালেন

| যে কারণে ভেঙেছিল | যা যোগ করলেন | মনে রাখুন |
| --- | --- | --- |
| Company-র নাম header থেকে আসত | Cognito token ও JWT authoriser | শুধু sign করা জিনিস বিশ্বাস করুন |
| Role সবকিছু করতে পারত | Least privilege | Code পড়ুন, policy লিখুন |
| একটি check বাদ পড়েছিল | Session tag ও `LeadingKeys` | IAM হোক দ্বিতীয় পাহারাদার |
| Partner একটি access key পেয়েছিল | External ID-সহ role | স্থায়ীর চেয়ে সাময়িক ভালো |
| User চলে গেলেও token চলছিল | অল্প সময়ের access token | Signature ফেরত নেওয়া যায় না |

### আরও এগিয়ে যান

- [ ] শুধু Red-এর administrator-দের note delete করতে দিন, আর কাউকে নয়। দ্বিতীয় একটি group ব্যবহার করুন।
- [ ] S3-তে `red/` ও `blue/`-এর নিচে attachment রাখুন, আর bucket policy-তে একই session tag ব্যবহার করুন।
- [ ] এমন একটি alarm লিখুন, যা log-এ `cross-company access` থাকলে বাজে।

## Clean up

API, user pool ও table delete করুন:

```bash
source lab.env
aws apigatewayv2 delete-api --api-id "$API_ID"
aws cognito-idp delete-user-pool --user-pool-id "$POOL_ID"
aws dynamodb delete-table --table-name dva-lab-notes --query TableDescription.TableStatus
```

Function delete করুন:

```bash
aws lambda delete-function --function-name dva-lab-notes
aws logs delete-log-group --log-group-name /aws/lambda/dva-lab-notes
```

Role ও token-এর file-গুলো delete করুন:

```bash
aws iam detach-role-policy --role-name dva-lab-notes-role \
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
for name in notes company partner; do
  aws iam delete-role-policy --role-name "dva-lab-$name-role" --policy-name access
  aws iam delete-role --role-name "dva-lab-$name-role"
done
rm -f *.token
```

কিছু বাকি আছে কি না দেখুন। তিনটি list-ই খালি হওয়ার কথা:

```bash
aws lambda list-functions --query "Functions[?starts_with(FunctionName, 'dva-lab')].FunctionName"
aws iam list-roles --query "Roles[?starts_with(RoleName, 'dva-lab')].RoleName"
aws cognito-idp list-user-pools --max-results 60 --query "UserPools[?starts_with(Name, 'dva-lab')].Name"
```

- [ ] তিনটি list-ই খালি

## Flashcards

- Tenant কী? :: অনেক customer মিলে ব্যবহার করে এমন system-এর একজন customer।
- Request-এর কোন অংশগুলো caller বানিয়ে লিখতে পারে? :: যা কিছু sign করা নয়: header, query parameter, path ও body।
- HTTP API-র JWT authoriser কী যাচাই করে? :: Signature, issuer, audience, মেয়াদ, আর আপনি চাইলে scope।
- কোন condition key partition key ধরে item-এর access সীমিত করে? :: `dynamodb:LeadingKeys`।
- একটি role কীভাবে নিরাপদে অনেক tenant-এর কাজ করতে পারে? :: Session tag দিয়ে, আর policy-তে `${aws:PrincipalTag/...}` রেখে।
- External ID কী ঠেকায়? :: Confused deputy: তৃতীয় পক্ষকে ঠকিয়ে অন্য কারও জন্য আপনার role ব্যবহার করানো।
- একজন user-কে disable করা হলো। JWT authoriser থাকা API-তে তার access token কি এখনো কাজ করে? :: হ্যাঁ, মেয়াদ শেষ না হওয়া পর্যন্ত।
- Implicit না explicit deny: allow কোনটিকে ছাপিয়ে যেতে পারে? :: শুধু implicit-টিকে।

## Sources

- [JWT authorizers for HTTP APIs](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-jwt-authorizer.html)
- [Passing session tags in AWS STS](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_session-tags.html)
- [Using IAM policy conditions for fine-grained access control in DynamoDB](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/specifying-conditions.html)
- [Access to AWS accounts owned by third parties](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_common-scenarios_third-party.html)
- [Understanding user pool JSON web tokens](https://docs.aws.amazon.com/cognito/latest/developerguide/amazon-cognito-user-pools-using-tokens-with-identity-providers.html)

## Question 1

**Domain:** Security
**Topic:** IAM and DynamoDB

একটি SaaS application সব customer-এর data একটি DynamoDB table-এ রাখে, partition key হলো customer ID। Company নিশ্চিত হতে চায় যে programming-এর কোনো ভুলে একজন customer-এর data অন্যজন দেখতে পাবে না।

কোন সমাধানটি এই শর্ত পূরণ করে?

- A. Lambda function-এ customer ID দিয়ে result filter করা
- B. Customer-managed KMS key দিয়ে table encrypt করা
- C. Customer-এর জন্য session tag-সহ একটি role assume করা, আর `dynamodb:LeadingKeys` tag-এর সঙ্গে মেলানো
- D. Lambda function-টি একটি private subnet-এ রাখা

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** তখন code যা-ই করুক, DynamoDB অন্য partition key-র request ফিরিয়ে দেয়। Filter (A) হলো সেই code, যাতে ভুলটি থাকতে পারে। Function পুরো table decrypt করতে পারে (B), আর network (D) customer সম্পর্কে কিছুই বলে না।

</details>

## Question 2

**Domain:** Security
**Topic:** AWS STS

একটি analytics vendor-কে আপনার account-এর একটি bucket পড়তে হবে। Vendor একটিমাত্র AWS account থেকে অনেক AWS customer-এর কাজ করে।

কোন উপায়টি সবচেয়ে বেশি (MOST) নিরাপদ?

- A. Vendor-এর জন্য একটি IAM user তৈরি করা, আর প্রতি 90 দিনে তার access key বদলানো
- B. এমন একটি role তৈরি করা, যা vendor-এর account-কে trust করে এবং আপনার external ID চায়
- C. Vendor-এর IP address-এর জন্য bucket-টি public করা
- D. যে function bucket-এ লেখে, তার credentials share করা

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Vendor সাময়িক credentials পায়, আর external ID থাকায় vendor-এর অন্য customer-রা তার মাধ্যমে আপনার role-এ পৌঁছাতে পারে না। Access key (A) অনেক দিন বেঁচে থাকে। IP address (C) কাউকে চেনায় না, আর credentials share করলে (D) কে কী করেছে তা আড়াল হয়ে যায়।

</details>

## Question 3

**Domain:** Security
**Topic:** Amazon Cognito

একটি API Cognito user pool-সহ একটি JWT authoriser ব্যবহার করে। Administrator একজন user-কে disable করার পরেও user-টি কিছুক্ষণ API call করতে পারে। Security team চায় এই সময় বড়জোর 5 মিনিট হোক।

Developer-এর কী বদলানো উচিত?

- A. App client-এ access token-এর মেয়াদ
- B. App client-এ refresh token-এর মেয়াদ
- C. User pool-এর password policy
- D. API-র throttling limit

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Access token-এর মেয়াদ শেষ না হওয়া পর্যন্ত authoriser সেটি গ্রহণ করে। সর্বনিম্ন মেয়াদ 5 মিনিট। Disable করা user-এর refresh (B) এমনিতেই fail করে। Password (C) ও throttling (D) token কতক্ষণ valid, তা বদলায় না।

</details>
