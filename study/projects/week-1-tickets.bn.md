# সপ্তাহ 1-এর প্রজেক্ট: বাড়তি বিক্রি ছাড়া concert-এর ticket বিক্রি

**Domains:** Development with AWS Services, Troubleshooting and Optimization

একটি band ছোট একটি concert-এর ticket বিক্রি করছে। Seat মাত্র 5টি, আর একই সেকেন্ডে শত শত fan "Buy" চাপছে। বেশির ভাগ মানুষ প্রথমে যেভাবে বানায়, আপনিও দোকানটি সেভাবেই বানাবেন। তারপর দেখবেন সেটি data হারাচ্ছে, একই seat দুবার বিক্রি করছে, আর একই email বারবার পাঠাচ্ছে। প্রতিবার আপনি সেই একটি AWS feature যোগ করবেন, যা সমস্যাটির সমাধান করে।

```flow
Fan: `POST /tickets`
**API Gateway** HTTP API
`buy` function: seat ধরে রাখে, ticket save করে
**DynamoDB**: seat ও ticket | **SQS**: যে email পাঠাতে হবে
`mail` function, সঙ্গে একটি dead-letter queue
```

> **প্রজেক্ট যেভাবে করবেন:** প্রতিটি পর্বে একই চারটি অংশ আছে। **সহজভাবে বানান**, **কোথায় ভাঙে দেখুন**, **সমাধান**, **প্রমাণ দেখুন**। দ্বিতীয়টি বাদ দেবেন না। সামনে পড়ার আগে মুখে বলুন, কেন ভাঙল আর আপনি হলে কী করতেন।

## Objectives

- [ ] Function কেন নিজের memory-তে data রাখতে পারে না, তা ব্যাখ্যা করা
- [ ] Conditional write দিয়ে দুজন ক্রেতার একই শেষ seat পাওয়া ঠেকানো
- [ ] Idempotency key দিয়ে একই request আবার পাঠানো নিরাপদ করা
- [ ] ধীর কাজ একটি queue-র পেছনে সরানো
- [ ] একটি খারাপ message যেন অন্যগুলোর ক্ষতি না করে, তা নিশ্চিত করা
- [ ] Scan-এর জায়গায় index-এর ওপর Query ব্যবহার করা

## পর্ব 0: প্রস্তুতি

### যা যা লাগবে

- শেখার জন্য ব্যবহার করেন এমন একটি AWS account, আসল system চলে এমন account কখনো নয়
- এমন একটি IAM identity, যা Lambda, API Gateway, DynamoDB, SQS, IAM ও CloudWatch Logs manage করতে পারে। Root user ব্যবহার করবেন না।
- AWS CLI version 2, `zip`, `curl`, আর bash বা zsh চলে এমন একটি terminal। Windows-এ WSL ব্যবহার করুন।

Code **Node.js**-এ লেখা, আর সেটি AWS-এ চলে। তাই কোনো ধাপে না বললে আপনাকে Node.js install করতে হবে না।

### ধাপ 0.1: একটি folder তৈরি করুন

```bash
mkdir -p ~/dva-tickets && cd ~/dva-tickets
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

> **খরচ:** এখানে সবকিছুর দাম request হিসেবে, আর প্রজেক্টটি কয়েক হাজার request পাঠায়। খরচ US$0.05-এর কম হওয়ার কথা। শেষে cleanup করুন।

## পর্ব 1: দোকান ভুলে যায় কী বিক্রি করেছে

**লক্ষ্য:** Function-এর memory কেন data রাখার জায়গা নয়, তা দেখা।

### সহজভাবে বানান

Seat গোনার সবচেয়ে দ্রুত উপায় হলো একটি variable।

এটি `buy.mjs` নামে সেভ করুন:

```javascript
let seats = 5;

const reply = (statusCode, body) => ({ statusCode, body: JSON.stringify(body) });

export const handler = async (event) => {
  const { buyer } = JSON.parse(event.body);
  if (seats === 0) return reply(409, { message: "sold out" });
  seats -= 1;
  return reply(201, { buyer, seatsLeft: seats });
};
```

Function-এর role তৈরি করুন:

```bash
./role.sh buy
```

Function তৈরি করুন:

```bash
./deploy.sh buy
```

একটি HTTP API তৈরি করুন, যা সব request function-এ পাঠাবে:

```bash
API_ID=$(aws apigatewayv2 create-api --name dva-lab-tickets \
  --protocol-type HTTP --query ApiId --output text)
echo "export API_ID=$API_ID" >> lab.env
echo "export API_URL=https://${API_ID}.execute-api.${AWS_REGION}.amazonaws.com" >> lab.env
source lab.env
```

Function-টি এর সঙ্গে যুক্ত করুন:

```bash
INTEGRATION_ID=$(aws apigatewayv2 create-integration --api-id "$API_ID" \
  --integration-type AWS_PROXY --payload-format-version 2.0 \
  --integration-uri "arn:aws:lambda:${AWS_REGION}:${ACCOUNT_ID}:function:dva-lab-buy" \
  --query IntegrationId --output text)
```

Route যোগ করুন:

```bash
aws apigatewayv2 create-route --api-id "$API_ID" --route-key "POST /tickets" \
  --target "integrations/$INTEGRATION_ID" --query RouteKey
```

একটি stage তৈরি করুন, যা প্রতিটি পরিবর্তন নিজে থেকেই deploy করে:

```bash
aws apigatewayv2 create-stage --api-id "$API_ID" \
  --stage-name '$default' --auto-deploy --query StageName
```

API-কে function call করার অনুমতি দিন:

```bash
aws lambda add-permission --function-name dva-lab-buy \
  --statement-id allow-api --action lambda:InvokeFunction \
  --principal apigateway.amazonaws.com \
  --source-arn "arn:aws:execute-api:${AWS_REGION}:${ACCOUNT_ID}:${API_ID}/*" --query Statement > /dev/null
```

এবার ticket কেনার script। এটি একটি ticket কেনে। দ্বিতীয় value-টি optional, সেটি লাগবে পর্ব 3-এ। এটি `buy.sh` নামে সেভ করুন:

```bash
#!/bin/bash
curl -s -w ' [%{http_code}, %{time_total}s]\n' -X POST "$API_URL/tickets" \
  -H "Content-Type: application/json" ${2:+-H "Idempotency-Key: $2"} \
  -d "{\"buyer\": \"$1\"}"
```

এটি চালানোর অনুমতি দিন, আর আনার জন্য একটি ticket কিনুন:

```bash
chmod +x buy.sh
./buy.sh ana
```

আনা `"seatsLeft":4` পায়। কাজ করছে, তাই দোকান চালু হয়ে গেল।

### কোথায় ভাঙে দেখুন

একজন সহকর্মী একটি বানান ভুল ঠিক করে function-টি আবার deploy করেন:

```bash
./deploy.sh buy
```

বেন একটি ticket কেনে:

```bash
./buy.sh ben
```

বেনও `"seatsLeft":4` দেখে। আনার ticket-এর কথা দোকান ভুলে গেছে।

পরের script-এ অনেক fan একসঙ্গে ticket কেনে, আর উত্তরগুলো status code ধরে গোনা হয়। এটি `rush.sh` নামে সেভ করুন:

```bash
#!/bin/bash
seq "$1" | xargs -P 20 -I{} curl -s -o /dev/null -w '%{http_code}\n' \
  -X POST "$API_URL/tickets" -H "Content-Type: application/json" \
  -d '{"buyer": "fan-{}"}' | sort | uniq -c
```

20 জন fan-কে ঢুকতে দিন:

```bash
chmod +x rush.sh
./rush.sh 20
```

5 জনের বেশি `201` পায়। (নতুন AWS account-এ একসঙ্গে মাত্র 10টি function চলতে পারে। তখন কয়েকটি উত্তর `503` হয়, তাতে মূল শিক্ষা বদলায় না।) Function-এর প্রতিটি কপির (একটি **execution environment**) **নিজের** `seats` variable আছে। ব্যস্ত হলে Lambda আরও কপি চালু করে, আর যখন ইচ্ছা সেগুলো ফেলে দেয়।

### সমাধান: data রাখুন DynamoDB-তে

একটি table-এই concert ও তার ticket থাকে। এদের partition key একই, তাই একটি Query দিয়ে সব একসঙ্গে পড়া যায়:

```bash
aws dynamodb create-table --table-name dva-lab-tickets \
  --attribute-definitions AttributeName=pk,AttributeType=S AttributeName=sk,AttributeType=S \
  --key-schema AttributeName=pk,KeyType=HASH AttributeName=sk,KeyType=RANGE \
  --billing-mode PAY_PER_REQUEST --query TableDescription.TableStatus
```

Table ready হওয়া পর্যন্ত অপেক্ষা করুন:

```bash
aws dynamodb wait table-exists --table-name dva-lab-tickets
```

পরের script table খালি করে আবার 5টি seat বিক্রির জন্য রাখে। এটি `reset.sh` নামে সেভ করুন:

```bash
#!/bin/bash
aws dynamodb scan --table-name dva-lab-tickets --output text \
  --query "Items[].[pk.S, sk.S]" | while read -r pk sk; do
  [ -z "$sk" ] || aws dynamodb delete-item --table-name dva-lab-tickets \
    --key "{\"pk\": {\"S\": \"$pk\"}, \"sk\": {\"S\": \"$sk\"}}"
done
aws dynamodb put-item --table-name dva-lab-tickets \
  --item '{"pk": {"S": "CONCERT#rock"}, "sk": {"S": "INFO"}, "seats": {"N": "5"}}'
```

পরেরটি বাকি seat আর আসলে থাকা ticket-এর সংখ্যা তুলনা করে। এটি `count.sh` নামে সেভ করুন:

```bash
#!/bin/bash
aws dynamodb get-item --table-name dva-lab-tickets --consistent-read \
  --key '{"pk": {"S": "CONCERT#rock"}, "sk": {"S": "INFO"}}' \
  --query "{seatsLeft: Item.seats.N}" --output text | sed 's/^/seats left:   /'
aws dynamodb query --table-name dva-lab-tickets --consistent-read --select COUNT \
  --key-condition-expression "pk = :pk AND begins_with(sk, :sk)" \
  --expression-attribute-values '{":pk": {"S": "CONCERT#rock"}, ":sk": {"S": "TICKET#"}}' \
  --query Count --output text | sed 's/^/tickets sold: /'
```

Seat বিক্রির জন্য রাখুন:

```bash
chmod +x reset.sh count.sh
./reset.sh
```

এবার function-টি seat-এর সংখ্যা পড়ে, card থেকে টাকা নেয়, তারপর নতুন সংখ্যা save করে। এটি `buy.mjs` নামে সেভ করুন:

```javascript
import { randomUUID } from "node:crypto";
import { setTimeout as wait } from "node:timers/promises";
import { DynamoDBClient } from "@aws-sdk/client-dynamodb";
import { DynamoDBDocumentClient, GetCommand, PutCommand } from "@aws-sdk/lib-dynamodb";

const db = DynamoDBDocumentClient.from(new DynamoDBClient({}));
const TableName = process.env.TABLE;
const reply = (statusCode, body) => ({ statusCode, body: JSON.stringify(body) });
const chargeCard = () => wait(300); // stands in for a payment provider

export const handler = async (event) => {
  const { buyer } = JSON.parse(event.body);
  const { Item: concert } = await db.send(new GetCommand({
    TableName, Key: { pk: "CONCERT#rock", sk: "INFO" }, ConsistentRead: true,
  }));
  if (concert.seats === 0) return reply(409, { message: "sold out" });

  await chargeCard();
  const ticketId = randomUUID();
  await db.send(new PutCommand({ TableName, Item: { ...concert, seats: concert.seats - 1 } }));
  await db.send(new PutCommand({ TableName, Item: { pk: "CONCERT#rock", sk: `TICKET#${ticketId}`, buyer } }));
  return reply(201, { ticketId, buyer, seatsLeft: concert.seats - 1 });
};
```

Permission লিখুন। এতে একটি table-এ শুধু দুটি action-এর অনুমতি আছে, আর কিছুর নয়:

```bash
cat > buy-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["dynamodb:GetItem", "dynamodb:PutItem"],
      "Resource": "arn:aws:dynamodb:${AWS_REGION}:${ACCOUNT_ID}:table/dva-lab-tickets"
    }
  ]
}
EOF
```

এগুলো role-কে দিন:

```bash
./role.sh buy
```

নতুন code deploy করুন:

```bash
./deploy.sh buy TABLE=dva-lab-tickets
```

### প্রমাণ দেখুন

আনা একটি ticket কেনে:

```bash
./buy.sh ana
```

সহকর্মীর মতো আবার deploy করুন:

```bash
./deploy.sh buy
```

বেন একটি ticket কেনে:

```bash
./buy.sh ben
```

এবার বেন `"seatsLeft":3` দেখে। প্রতিটি deployment-এর পরেও data থেকে যায়।

- [ ] Lambda কখন নতুন execution environment তৈরি করে, তা বলতে পারেন
- [ ] Deployment-এর পরেও seat-এর সংখ্যা ঠিক আছে

> **পরীক্ষার জন্য:** "stateless function" মানে, memory বা `/tmp`-এর কোনো কিছু পরে **দরকার** হওয়া চলবে না। Database client handler-এর বাইরে রাখা ঠিক আছে, কারণ সেটি হারালে শুধু একটু সময় নষ্ট হয়।

## পর্ব 2: বিশজন মানুষ, পাঁচটি seat

**লক্ষ্য:** দুটি request যেন একই seat বিক্রি করতে না পারে।

### কোথায় ভাঙে দেখুন

Data এখন নিরাপদ, তাই এবার ticket সত্যিই বিক্রি শুরু। Seat reset করুন:

```bash
./reset.sh
```

একসঙ্গে 20 জন fan-কে ঢুকতে দিন:

```bash
./rush.sh 20
```

Seat ও ticket-এর সংখ্যা মেলান:

```bash
./count.sh
```

5টির অনেক বেশি ticket বিক্রি হয়েছে, আর দুটি সংখ্যা যোগ করলে 5-ও হয় না।

এটি একটি **race condition**। বিশটি function একই সময়ে পড়ে "5টি seat আছে"। সবাই ধরে নেয় seat আছে, আর সবাই লেখে "4"। `ConsistentRead`-এও লাভ হয় না: পড়ার মুহূর্তে সংখ্যাটি ঠিক ছিল, 300 মিলিসেকেন্ড পরেই পুরোনো।

### সমাধান: একটি conditional write

পড়া, সিদ্ধান্ত নেওয়া আর লেখা, এই তিনটি আলাদা ধাপে করবেন না। DynamoDB-কে **এক** ধাপে করতে দিন: "একটি seat কমাও, তবে অন্তত একটি বাকি থাকলেই"। DynamoDB একটি item একবারে একটি request-এর জন্যই বদলায়।

এটি `buy.mjs` নামে সেভ করুন:

```javascript
import { randomUUID } from "node:crypto";
import { setTimeout as wait } from "node:timers/promises";
import { DynamoDBClient } from "@aws-sdk/client-dynamodb";
import { DynamoDBDocumentClient, PutCommand, UpdateCommand } from "@aws-sdk/lib-dynamodb";

const db = DynamoDBDocumentClient.from(new DynamoDBClient({}));
const TableName = process.env.TABLE;
const reply = (statusCode, body) => ({ statusCode, body: JSON.stringify(body) });
const chargeCard = () => wait(300); // stands in for a payment provider

export const handler = async (event) => {
  const { buyer } = JSON.parse(event.body);
  let seatsLeft;
  try {
    const { Attributes } = await db.send(new UpdateCommand({
      TableName,
      Key: { pk: "CONCERT#rock", sk: "INFO" },
      UpdateExpression: "SET seats = seats - :one",
      ConditionExpression: "seats >= :one",
      ExpressionAttributeValues: { ":one": 1 },
      ReturnValues: "UPDATED_NEW",
    }));
    seatsLeft = Attributes.seats;
  } catch (error) {
    if (error.name !== "ConditionalCheckFailedException") throw error;
    return reply(409, { message: "sold out" });
  }

  await chargeCard();
  const ticketId = randomUUID();
  await db.send(new PutCommand({ TableName, Item: { pk: "CONCERT#rock", sk: `TICKET#${ticketId}`, buyer } }));
  return reply(201, { ticketId, buyer, seatsLeft });
};
```

`GetItem`-এর বদলে `UpdateItem`-এর অনুমতি দিন:

```bash
perl -pi -e 's/dynamodb:GetItem/dynamodb:UpdateItem/' buy-policy.json
./role.sh buy
```

Deploy করুন:

```bash
./deploy.sh buy
```

### প্রমাণ দেখুন

Seat reset করুন:

```bash
./reset.sh
```

আবার 20 জন fan-কে ঢুকতে দিন:

```bash
./rush.sh 20
```

গুনে দেখুন:

```bash
./count.sh
```

ঠিক 5টি উত্তর `201`, আর 15টি `409`। Seat বাকি 0টি, ticket 5টি।

- [ ] Strongly consistent read কেন race ঠেকাতে পারেনি, তা ব্যাখ্যা করতে পারেন

> **পরীক্ষার জন্য:** "prevent overselling", "two users update the same item" বা "without locking the table" দেখলেই ভাবুন **conditional write**। Error-টি হলো `ConditionalCheckFailedException`। SDK এটি retry করে না, কারণ উত্তর একই হতো।

## পর্ব 3: একজন fan দুবার টাকা দেয়

**লক্ষ্য:** একই request আবার পাঠানো নিরাপদ করা।

### কোথায় ভাঙে দেখুন

Seat reset করুন:

```bash
./reset.sh
```

কার্লা train-এ আছে। সে একটি ticket কেনে, কিন্তু উত্তরটি তার ফোনে কখনো পৌঁছায় না:

```bash
./buy.sh carla > /dev/null
```

ভালো app যা করে, তার app-ও তা-ই করে, আবার চেষ্টা করে:

```bash
./buy.sh carla
```

গুনে দেখুন:

```bash
./count.sh
```

কার্লার এখন 2টি ticket, আর তার থেকে টাকা কাটা হয়েছে দুবার। দ্বিতীয় request যে আসলে প্রথমটিই, server তা জানতে পারে না। সেটি কোনো বন্ধুর জন্য দ্বিতীয় ticket-ও হতে পারত।

### সমাধান: transaction-এর ভেতরে একটি idempotency key

এটি যে একই কেনাকাটা, তা শুধু **client** জানে। তাই app প্রতিটি কেনাকাটার জন্য একবার একটি random key তৈরি করে, আর প্রতিটি চেষ্টার সঙ্গে সেই একই key পাঠায়। Server সেটিকেই ticket-এর ID হিসেবে ব্যবহার করে।

Seat নেওয়া আর ticket save করা, দুটি কাজ **একসঙ্গে** সফলও হতে হবে। নইলে মাঝখানে crash হলে একটি seat হারিয়ে যায়। এর নাম **transaction**।

এটি `buy.mjs` নামে সেভ করুন:

```javascript
import { setTimeout as wait } from "node:timers/promises";
import { DynamoDBClient } from "@aws-sdk/client-dynamodb";
import { DynamoDBDocumentClient, GetCommand, TransactWriteCommand } from "@aws-sdk/lib-dynamodb";

const db = DynamoDBDocumentClient.from(new DynamoDBClient({}));
const TableName = process.env.TABLE;
const reply = (statusCode, body) => ({ statusCode, body: JSON.stringify(body) });

const takeSeat = async (ticket) => {
  for (let attempt = 1; ; attempt += 1) {
    try {
      await db.send(new TransactWriteCommand({
        TransactItems: [
          { Put: { TableName, Item: ticket, ConditionExpression: "attribute_not_exists(pk)" } },
          { Update: {
            TableName,
            Key: { pk: "CONCERT#rock", sk: "INFO" },
            UpdateExpression: "SET seats = seats - :one",
            ConditionExpression: "seats >= :one",
            ExpressionAttributeValues: { ":one": 1 },
          } },
        ],
      }));
      return "sold";
    } catch (error) {
      if (error.name !== "TransactionCanceledException") throw error;
      const [onTicket, onSeats] = error.CancellationReasons.map(({ Code }) => Code);
      if (onTicket === "ConditionalCheckFailed") return "repeated";
      if (onSeats === "ConditionalCheckFailed") return "sold out";
      if (attempt === 8) throw error;
      await wait(Math.random() * 50 * 2 ** attempt); // another buyer was in the way: back off, then try again
    }
  }
};

export const handler = async (event) => {
  const { buyer } = JSON.parse(event.body);
  const ticketId = event.headers["idempotency-key"];
  if (!ticketId) return reply(400, { message: "send an Idempotency-Key header" });

  const ticket = { pk: "CONCERT#rock", sk: `TICKET#${ticketId}`, buyer, ticketId };
  const result = await takeSeat(ticket);
  if (result === "sold out") return reply(409, { message: "sold out" });
  if (result === "sold") return reply(201, { ticketId, buyer });

  const { Item: first } = await db.send(new GetCommand({
    TableName, Key: { pk: ticket.pk, sk: ticket.sk }, ConsistentRead: true,
  }));
  return reply(200, { ticketId, buyer: first.buyer, repeated: true });
};
```

- Ticket-এর ওপর **`attribute_not_exists(pk)`** বলে, "শুধু কেনাকাটাটি নতুন হলে"।
- **`CancellationReasons`** প্রতিটি অংশের কারণ একই ক্রমে দেয়। এভাবেই code "sold out" আর "already bought" আলাদা করে।
- **`TransactionConflict`** হলো তৃতীয় কারণ: ঠিক তখনই আরেকটি request একই seat বদলাচ্ছিল। এটি সাময়িক, তাই code একটু random সময় অপেক্ষা করে আবার চেষ্টা করে, আর প্রতিবার সময়টা বাড়ে।

নতুন permission লিখুন। Transaction-এর প্রতিটি অংশের permission লাগে:

```bash
cat > buy-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["dynamodb:GetItem", "dynamodb:PutItem", "dynamodb:UpdateItem"],
      "Resource": "arn:aws:dynamodb:${AWS_REGION}:${ACCOUNT_ID}:table/dva-lab-tickets"
    }
  ]
}
EOF
./role.sh buy
```

Deploy করুন:

```bash
./deploy.sh buy
```

আসল app-ও key পাঠায়, তাই `rush.sh` ঠিক করুন:

```bash
perl -pi -e 's/-d .\{"buyer"/-H "Idempotency-Key: rush-{}" -d \x27{"buyer"/' rush.sh
```

### প্রমাণ দেখুন

Seat reset করুন:

```bash
./reset.sh
```

কার্লা একটি key-সহ কেনে:

```bash
./buy.sh carla order-77
```

তার app একই request আবার পাঠায়:

```bash
./buy.sh carla order-77
```

প্রথম উত্তর `201`, আর দ্বিতীয়টি `200`, সঙ্গে `"repeated":true` ও একই ticket। এবার ভিড়, 4টি seat বাকি থাকতে:

```bash
./rush.sh 20
```

গুনে দেখুন:

```bash
./count.sh
```

এখনো ঠিক 5টি ticket।

- [ ] Idempotency key কে তৈরি করে, আর কখন, তা বলতে পারেন

> **পরীক্ষার জন্য:** **Idempotent** মানে, কাজটি দুবার করলেও ফল একবার করার মতোই। প্রতিটি retry-র জন্য এটি দরকার: client, SDK, SQS, asynchronous Lambda call ও EventBridge, সবাই একই জিনিস আবার পাঠাতে পারে।

## পর্ব 4: Email-এর জন্য সবাইকে অপেক্ষা করতে হয়

**লক্ষ্য:** আগে fan-কে উত্তর দেওয়া, ধীর কাজ পরে করা।

### সহজভাবে বানান

প্রত্যেক ক্রেতার একটি email পাওয়া উচিত। সহজ উপায় হলো উত্তর দেওয়ার আগেই সেটি পাঠানো। Email provider-এর 3 সেকেন্ড লাগে, আর মাঝে মাঝে সেটি বন্ধ থাকে।

এটি `buy.mjs`-এ যোগ করুন:

```bash
cat >> buy.mjs <<'EOF'

const sendMail = async () => {
  await wait(3000); // stands in for an email provider
  if (process.env.MAIL === "down") throw new Error("the email provider doesn't answer");
};
EOF
perl -pi -e 's/^  if \(result === "sold"\) return/  if (result === "sold") await sendMail();\n$&/' buy.mjs
```

Deploy করুন:

```bash
./deploy.sh buy TABLE=dva-lab-tickets
```

### কোথায় ভাঙে দেখুন

Seat reset করে একটি ticket কিনুন:

```bash
./reset.sh
./buy.sh dina order-80
```

সময়টা দেখুন: 3 সেকেন্ডের বেশি। এবার email provider-এ সমস্যা দেখা দিল:

```bash
./deploy.sh buy TABLE=dva-lab-tickets,MAIL=down
```

এমিল একটি ticket কেনে:

```bash
./buy.sh emil order-81
```

গুনে দেখুন:

```bash
./count.sh
```

এমিল দেখে **500**, "Internal Server Error", অথচ তার জন্য একটি ticket আছে। একটি **email**-এর সমস্যা **বিক্রি** থামিয়ে দিয়েছে, আর customer-কে ভুল কথা বলেছে।

### সমাধান: মাঝখানে একটি queue রাখুন

বিক্রির জন্য এখন শুধু একটি নিশ্চয়তা দরকার: email-টি পাঠানো **হবে**। SQS-এ একটি message লিখতে কয়েক মিলিসেকেন্ড লাগে।

Queue তৈরি করুন, আর তার ঠিকানা রেখে দিন:

```bash
MAIL_URL=$(aws sqs create-queue --queue-name dva-lab-mail --query QueueUrl --output text)
echo "export MAIL_URL=$MAIL_URL" >> lab.env
source lab.env
```

বিক্রির code থেকে ধীর email-টি সরান:

```bash
perl -0pi -e 's/\nconst sendMail = .*//s; s/await sendMail\(\)/await queueMail(ticket)/' buy.mjs
```

তার বদলে একটি message পাঠান:

```bash
cat >> buy.mjs <<'EOF'

const sqs = new SQSClient({});
const queueMail = ({ ticketId, buyer }) => sqs.send(new SendMessageCommand({
  QueueUrl: process.env.MAIL_URL,
  MessageBody: JSON.stringify({ ticketId, email: `${buyer}@example.com` }),
}));
EOF
perl -0pi -e 's/^/import { SQSClient, SendMessageCommand } from "\@aws-sdk\/client-sqs";\n/' buy.mjs
```

এরপর সেই function, যা queue পড়ে। এটি `mail.mjs` নামে সেভ করুন:

```javascript
import { setTimeout as wait } from "node:timers/promises";

const sendMail = async ({ ticketId, email }) => {
  if (!email?.includes("@")) throw new Error(`"${email}" is not an email address`);
  await wait(500); // stands in for an email provider
  console.log(`mail sent to ${email} for ${ticketId}`);
};

export const handler = async ({ Records }) => {
  for (const { body } of Records) await sendMail(JSON.parse(body));
};
```

`buy`-কে queue-তে পাঠানোর অনুমতি দিন:

```bash
cat > buy-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["dynamodb:GetItem", "dynamodb:PutItem", "dynamodb:UpdateItem"],
      "Resource": "arn:aws:dynamodb:${AWS_REGION}:${ACCOUNT_ID}:table/dva-lab-tickets"
    },
    {
      "Effect": "Allow",
      "Action": "sqs:SendMessage",
      "Resource": "arn:aws:sqs:${AWS_REGION}:${ACCOUNT_ID}:dva-lab-mail"
    }
  ]
}
EOF
./role.sh buy
```

`mail`-কে সেটি পড়ার অনুমতি দিন। আপনার হয়ে Lambda-ই queue পড়ে, function-এর role দিয়ে:

```bash
cat > mail-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["sqs:ReceiveMessage", "sqs:DeleteMessage", "sqs:GetQueueAttributes"],
      "Resource": "arn:aws:sqs:${AWS_REGION}:${ACCOUNT_ID}:dva-lab-mail"
    }
  ]
}
EOF
./role.sh mail
```

বিক্রির function deploy করুন:

```bash
./deploy.sh buy "TABLE=dva-lab-tickets,MAIL_URL=$MAIL_URL"
```

Mail function deploy করুন:

```bash
./deploy.sh mail
```

Queue-টি এর সঙ্গে যুক্ত করুন, আর সংযোগের ID রেখে দিন:

```bash
MAPPING_ID=$(aws lambda create-event-source-mapping --function-name dva-lab-mail \
  --event-source-arn "arn:aws:sqs:${AWS_REGION}:${ACCOUNT_ID}:dva-lab-mail" \
  --batch-size 10 --query UUID --output text)
echo "export MAPPING_ID=$MAPPING_ID" >> lab.env
```

### প্রমাণ দেখুন

একটি ticket কিনুন:

```bash
./buy.sh farah order-82
```

আধা মিনিট অপেক্ষা করুন, তারপর mail function-এর log পড়ুন:

```bash
sleep 30
aws logs tail /aws/lambda/dva-lab-mail --since 5m --format short | grep "mail sent"
```

Fan এক সেকেন্ডের অনেক কম সময়ে উত্তর পায়, email আসে পরে। Provider বন্ধ থাকলে message queue-তে অপেক্ষা করে, default হিসেবে 4 দিন পর্যন্ত।

> **এখনো একটি সীমা আছে:** Transaction-এর পরে কিন্তু message পাঠানোর আগে `buy` crash করলে সেই ticket-এর কোনো email যায় না। যে system এটি মানতে পারে না, সেটি নতুন ticket পড়ে **DynamoDB Streams** থেকে: তখন ticket save করাটা **নিজেই** message। কীভাবে, তা DynamoDB ল্যাবে আছে।

- [ ] কোন কাজ উত্তরের আগে শেষ হতে হবে আর কোনটি পরে হলেও চলে, তা বলতে পারেন

> **পরীক্ষার জন্য:** "slow third party", "must not lose requests" ও "spikes" দেখলে দুই অংশের মাঝে SQS ভাবুন। এর নাম **decoupling**।

## পর্ব 5: একটি ভুল ঠিকানা, একশো email

**লক্ষ্য:** একটি নষ্ট message-এর জন্য ভালোগুলো যেন বারবার না চলে।

### কোথায় ভাঙে দেখুন

একটি পুরোনো client এমন message পাঠায়, যাতে আসল email ঠিকানা নেই।

এটি `batch.json` নামে সেভ করুন:

```json
[
  { "Id": "a", "MessageBody": "{\"ticketId\": \"t-1\", \"email\": \"gita@example.com\"}" },
  { "Id": "b", "MessageBody": "{\"ticketId\": \"t-2\", \"email\": \"no address\"}" },
  { "Id": "c", "MessageBody": "{\"ticketId\": \"t-3\", \"email\": \"hugo@example.com\"}" }
]
```

Retry-র আগের সময় 30 থেকে কমিয়ে 20 সেকেন্ড করুন, যাতে বেশি অপেক্ষা করতে না হয়:

```bash
aws sqs set-queue-attributes --queue-url "$MAIL_URL" --attributes VisibilityTimeout=20
```

তিনটি message একসঙ্গে পাঠান:

```bash
aws sqs send-message-batch --queue-url "$MAIL_URL" --entries file://batch.json \
  --query "length(Successful)"
```

90 সেকেন্ড অপেক্ষা করুন, তারপর কে কয়টি email পেল গুনুন:

```bash
sleep 90
aws logs tail /aws/lambda/dva-lab-mail --since 3m --format short \
  | grep -oE "sent to (gita|hugo)[^ ]*" | sort | uniq -c
```

গীতা একই email কয়েকবার পেতে পারে, আর হুগোকে অপেক্ষা করতে হতে পারে। মাঝের message-টি error দেয়, তাই Lambda **পুরো batch** ফেরত রাখে, গীতার শেষ হওয়া message-সহ। আর খারাপ message-টি বারবার ফিরে আসে, 4 দিন পরে মেয়াদ শেষ না হওয়া পর্যন্ত। একে বলে **poison message**।

ঠিক সংখ্যাটা একেকবার একেক রকম হয়, কারণ Lambda কখনো কখনো message-গুলো আলাদা batch-এ রাখে।

### সমাধান: failed message জানান, আর সেগুলো আলাদা রাখুন

এখানে দুটি feature একসঙ্গে লাগে। **Partial batch response** দিয়ে function শুধু failed message-গুলোর নাম জানায়। আর কয়েকবার চেষ্টার পরে **dead-letter queue** সেগুলো সরিয়ে নেয়।

এটি `mail.mjs` নামে সেভ করুন:

```javascript
import { setTimeout as wait } from "node:timers/promises";

const sendMail = async ({ ticketId, email }) => {
  if (!email?.includes("@")) throw new Error(`"${email}" is not an email address`);
  await wait(500); // stands in for an email provider
  console.log(`mail sent to ${email} for ${ticketId}`);
};

export const handler = async ({ Records }) => {
  const results = await Promise.allSettled(Records.map(async ({ body }) => sendMail(JSON.parse(body))));
  const batchItemFailures = [];
  results.forEach(({ status, reason }, i) => {
    if (status === "fulfilled") return;
    console.error(`failed ${Records[i].messageId}: ${reason.message}`);
    batchItemFailures.push({ itemIdentifier: Records[i].messageId });
  });
  return { batchItemFailures };
};
```

Dead-letter queue তৈরি করুন। এটি message রাখে 14 দিন, যা সর্বোচ্চ সীমা, যাতে কেউ সেগুলো দেখার সময় পায়:

```bash
DLQ_URL=$(aws sqs create-queue --queue-name dva-lab-mail-dlq \
  --attributes MessageRetentionPeriod=1209600 --query QueueUrl --output text)
echo "export DLQ_URL=$DLQ_URL" >> lab.env
```

Mail queue-কে বলুন 2 বার চেষ্টার পরে এটি ব্যবহার করতে:

```bash
cat > redrive.json <<EOF
{
  "VisibilityTimeout": "60",
  "RedrivePolicy": "{\"deadLetterTargetArn\": \"arn:aws:sqs:${AWS_REGION}:${ACCOUNT_ID}:dva-lab-mail-dlq\", \"maxReceiveCount\": \"2\"}"
}
EOF
aws sqs set-queue-attributes --queue-url "$MAIL_URL" --attributes file://redrive.json
```

নতুন code deploy করুন:

```bash
./deploy.sh mail
```

Partial batch response চালু করুন। এই setting ছাড়া Lambda list-টি উপেক্ষা করে:

```bash
aws lambda update-event-source-mapping --uuid "$MAPPING_ID" \
  --function-response-types ReportBatchItemFailures --query State
```

### প্রমাণ দেখুন

পুরোনো message যেন পরীক্ষায় গোলমাল না করে, তাই queue খালি করুন। Delete হতে এক মিনিট লাগতে পারে:

```bash
aws sqs purge-queue --queue-url "$MAIL_URL"
sleep 60
```

একই রকম batch আবার পাঠান, এবার আইডা ও জনের জন্য:

```bash
sed 's/gita/ida/; s/hugo/jon/' batch.json > batch-2.json
aws sqs send-message-batch --queue-url "$MAIL_URL" --entries file://batch-2.json \
  --query "length(Successful)"
```

3 মিনিট অপেক্ষা করুন, তারপর email গুনুন:

```bash
sleep 180
aws logs tail /aws/lambda/dva-lab-mail --since 5m --format short \
  | grep -oE "sent to (ida|jon)[^ ]*" | sort | uniq -c
```

Dead-letter queue-তে দেখুন:

```bash
aws sqs receive-message --queue-url "$DLQ_URL" --max-number-of-messages 10 \
  --wait-time-seconds 5 --visibility-timeout 5 --query "Messages[].Body"
```

আইডা ও জন ঠিক একটি করে email পায়। খারাপ message-টি আলাদা রাখা আছে। সেখানে এটি কারও ক্ষতি করে না, একজন মানুষের অপেক্ষায় থাকে। সেখানে আপনার প্রথম পরীক্ষার message-ও পেতে পারেন। আপনি সীমা ঠিক করার সময়ই সেগুলো সীমার চেয়ে বেশিবার failed হয়েছিল।

- [ ] Partial batch response যে দুই জায়গায় চালু করতে হয়, তা বলতে পারেন: code ও event source mapping

> **পরীক্ষার জন্য:** Queue-র visibility timeout রাখুন function-এর timeout-এর অন্তত **ছয় গুণ**, আর আসল system-এ `maxReceiveCount` অন্তত 5। এখানে সেটি 2, যাতে বেশি অপেক্ষা করতে না হয়।

## পর্ব 6: "আমার ticket" প্রতিদিন আরও ধীর হয়

**লক্ষ্য:** সবার ticket না পড়ে একজন fan-এর ticket খুঁজে বের করা।

### সহজভাবে বানান

পরের function একজন ক্রেতার জন্য পুরো table খোঁজে, আর তাতে কত খরচ হলো তা জানায়। এটি `mine.mjs` নামে সেভ করুন:

```javascript
import { DynamoDBClient } from "@aws-sdk/client-dynamodb";
import { DynamoDBDocumentClient, ScanCommand } from "@aws-sdk/lib-dynamodb";

const db = DynamoDBDocumentClient.from(new DynamoDBClient({}));

export const handler = async ({ buyer }) => {
  const { Count, ScannedCount, ConsumedCapacity } = await db.send(new ScanCommand({
    TableName: process.env.TABLE,
    FilterExpression: "buyer = :buyer",
    ExpressionAttributeValues: { ":buyer": buyer },
    ReturnConsumedCapacity: "TOTAL",
  }));
  return { tickets: Count, itemsRead: ScannedCount, readUnits: ConsumedCapacity.CapacityUnits };
};
```

এর permission লিখুন:

```bash
cat > mine-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "dynamodb:Scan",
      "Resource": "arn:aws:dynamodb:${AWS_REGION}:${ACCOUNT_ID}:table/dva-lab-tickets"
    }
  ]
}
EOF
./role.sh mine
```

Deploy করুন:

```bash
./deploy.sh mine TABLE=dva-lab-tickets
```

### কোথায় ভাঙে দেখুন

5টি ticket থাকলে এটি দ্রুত। পরের script আরও 500টি পুরোনো ticket যোগ করে, প্রতিটিতে একটি ছোট barcode। এটি `load.sh` নামে সেভ করুন:

```bash
#!/bin/bash
barcode=$(printf 'x%.0s' $(seq 400))
for page in $(seq 20); do
  for i in $(seq 25); do
    n=$(((page - 1) * 25 + i))
    printf '{"PutRequest": {"Item": {"pk": {"S": "CONCERT#jazz"}, "sk": {"S": "TICKET#%s"}, ' "$n"
    printf '"buyer": {"S": "fan-%s"}, "barcode": {"S": "%s"}}}}\n' "$((n % 100))" "$barcode"
  done | paste -sd, - | sed 's/^/{"dva-lab-tickets": [/; s/$/]}/' > page.json
  aws dynamodb batch-write-item --request-items file://page.json --query UnprocessedItems > /dev/null
done
```

এটি চালান। প্রায় আধা মিনিট লাগে:

```bash
chmod +x load.sh
./load.sh
```

একজন fan-এর ticket চান:

```bash
./invoke.sh mine '{"buyer": "fan-7"}'
```

এটি 5টি ticket খুঁজে পায়, কিন্তু 500টির সবগুলো পড়ে, আর সবগুলোর দাম দেয়। Filter চলে পড়ার **পরে**। দশ লাখ ticket থাকলে এই request দশ লাখ item পড়ত, 1 MB-র একেকটি page ধরে, আর কয়েক মিনিট লাগত।

### সমাধান: এই প্রশ্নের জন্য একটি index

Table সাজানো concert ধরে, কিন্তু প্রশ্নটি একজন ক্রেতাকে নিয়ে। **Global secondary index** হলো table-এর একটি কপি, অন্য একটি key ধরে সাজানো।

```bash
aws dynamodb update-table --table-name dva-lab-tickets \
  --attribute-definitions AttributeName=buyer,AttributeType=S AttributeName=sk,AttributeType=S \
  --global-secondary-index-updates '[{"Create": {
    "IndexName": "by-buyer",
    "KeySchema": [{"AttributeName": "buyer", "KeyType": "HASH"}, {"AttributeName": "sk", "KeyType": "RANGE"}],
    "Projection": {"ProjectionType": "KEYS_ONLY"}}}]' --query TableDescription.TableStatus
```

DynamoDB এটি ভরে ফেলা পর্যন্ত অপেক্ষা করুন, কয়েক মিনিট লাগতে পারে:

```bash
until [ "$(aws dynamodb describe-table --table-name dva-lab-tickets --output text \
  --query "Table.GlobalSecondaryIndexes[0].IndexStatus")" = ACTIVE ]; do sleep 15; done
echo ready
```

Scan-কে index-এর ওপর Query-তে বদলান:

```bash
perl -pi -e 's/ScanCommand/QueryCommand/g; s/FilterExpression:/IndexName: "by-buyer",\n    KeyConditionExpression:/' mine.mjs
```

শুধু ওই index-এ Query করার অনুমতি দিন:

```bash
perl -pi -e 's/dynamodb:Scan/dynamodb:Query/; s/(table\/dva-lab-tickets)/$1\/index\/by-buyer/' mine-policy.json
./role.sh mine
```

Deploy করুন:

```bash
./deploy.sh mine
```

### প্রমাণ দেখুন

আবার চান:

```bash
./invoke.sh mine '{"buyer": "fan-7"}'
```

এটি 5টি item পড়ে, 5টিই ফেরত দেয়। খরচ কয়েক ডজন read unit থেকে নেমে আধা unit হয়, আর যত ticket-ই বিক্রি করুন, সেখানেই থাকে।

- [ ] প্রথম version-এর filter কেন কোনো টাকা বাঁচায়নি, তা বলতে পারেন

> **পরীক্ষার জন্য:** GSI যেকোনো সময় যোগ করা যায়, আর এতে শুধু **eventually consistent** read হয়। LSI তৈরি করতে হয় table-এর সঙ্গেই, আর তাতে consistent read করা যায়।

## যা বানালেন

| যে কারণে ভেঙেছিল | যা যোগ করলেন | মনে রাখুন |
| --- | --- | --- |
| প্রতিটি environment-এর নিজের memory | DynamoDB | Function stateless |
| আগে পড়া, তারপর সিদ্ধান্ত, তারপর লেখা | একটি conditional write | সিদ্ধান্ত database-কে নিতে দিন |
| Retry দেখতে নতুন order-এর মতো | Transaction-এর ভেতরে idempotency key | Key তৈরি করে client |
| ধীর কাজ বিক্রি আটকে দিয়েছিল | একটি SQS queue | আগে উত্তর, পরে কাজ |
| একটি error পুরো batch ফেরত পাঠিয়েছিল | Partial batch response ও dead-letter queue | যা process করতে পারেন না, তা আলাদা রাখুন |
| Filter চলে পড়ার পরে | একটি global secondary index | আপনার প্রশ্ন অনুযায়ী key সাজান |

### আরও এগিয়ে যান

এগুলো সাহায্য ছাড়া করে দেখুন। চাকরিতে এমন কাজই পাবেন:

- [ ] Fan-কে ticket cancel করতে দিন। Request দুবার এলেও seat ঠিক একবারই ফেরত আসতে হবে।
- [ ] Fan টাকা দেওয়ার সময় seat-টি 2 মিনিট ধরে রাখুন। Item-এ একটি সময় রাখুন, আর ব্যাখ্যা করুন কেন শুধু **TTL** যথেষ্ট নিখুঁত নয়।
- [ ] পুরো system একটি AWS SAM template-এ লিখুন, আর দ্বিতীয় stack হিসেবে deploy করুন।

## Clean up

সংযোগ ও function-গুলো delete করুন:

```bash
source lab.env
aws lambda delete-event-source-mapping --uuid "$MAPPING_ID" --query State
for name in buy mail mine; do
  aws lambda delete-function --function-name "dva-lab-$name"
  aws logs delete-log-group --log-group-name "/aws/lambda/dva-lab-$name"
done
```

API, table ও queue delete করুন:

```bash
aws apigatewayv2 delete-api --api-id "$API_ID"
aws dynamodb delete-table --table-name dva-lab-tickets --query TableDescription.TableStatus
aws sqs delete-queue --queue-url "$MAIL_URL"
aws sqs delete-queue --queue-url "$DLQ_URL"
```

Role-গুলো delete করুন:

```bash
for name in buy mail mine; do
  aws iam delete-role-policy --role-name "dva-lab-$name-role" --policy-name access
  aws iam detach-role-policy --role-name "dva-lab-$name-role" \
    --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
  aws iam delete-role --role-name "dva-lab-$name-role"
done
```

কিছু বাকি আছে কি না দেখুন। দুটি list-ই খালি হওয়ার কথা:

```bash
aws lambda list-functions --query "Functions[?starts_with(FunctionName, 'dva-lab')].FunctionName"
aws iam list-roles --query "Roles[?starts_with(RoleName, 'dva-lab')].RoleName"
```

- [ ] দুটি list-ই খালি

## Flashcards

- Deployment-এর পরে seat-গুলো ফিরে এসেছিল কেন? :: সংখ্যাটি ছিল একটি execution environment-এর memory-তে, আর deployment নতুন environment চালু করে।
- শেষ item বাড়তি বিক্রি হওয়া কোন feature ঠেকায়? :: একটি conditional write, যেমন `seats >= :one`।
- Strongly consistent read কেন race ঠেকায় না? :: পড়ার সময় value ঠিক থাকে, কিন্তু আপনি লেখার আগেই অন্য request সেটি বদলাতে পারে।
- Idempotency key কে তৈরি করে? :: Client, প্রতিটি কেনাকাটার জন্য একবার, আর প্রতিটি retry-তে একই key পাঠায়।
- DynamoDB transaction-এর কোন অংশ failed হয়েছে, কীভাবে জানবেন? :: `CancellationReasons` থেকে, যেখানে প্রতিটি অংশের জন্য ক্রম অনুযায়ী একটি করে entry থাকে।
- Function error দিলে batch-এর কী হয়? :: পুরো batch আবার visible হয়, আগেই process হওয়া message-সহ।
- Partial batch response-এর দুটি setting কী? :: `batchItemFailures` return করা, আর event source mapping-এ `ReportBatchItemFailures` সেট করা।
- `FilterExpression` কি Scan-এর খরচ কমায়? :: না। Filter-এর আগে পড়া প্রতিটি item-এর দাম দিতে হয়।

## Sources

- [Best practices for working with AWS Lambda functions](https://docs.aws.amazon.com/lambda/latest/dg/best-practices.html)
- [DynamoDB condition expressions](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/Expressions.ConditionExpressions.html)
- [DynamoDB transactions](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/transaction-apis.html)
- [Using Lambda with Amazon SQS](https://docs.aws.amazon.com/lambda/latest/dg/with-sqs.html)
- [Handling errors for an SQS event source](https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-errorhandling.html)
- [Using global secondary indexes](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/GSI.html)

## Question 1

**Domain:** Development with AWS Services
**Topic:** DynamoDB

একটি online দোকান সীমিত সংখ্যার পণ্য বিক্রি করে। একটি Lambda function strongly consistent read দিয়ে stock পড়ে, সেটি 0-এর বেশি কি না দেখে, তারপর নতুন value লেখে। Sale-এর সময় যত পণ্য আছে তার চেয়ে বেশি বিক্রি হয়ে যায়।

সবচেয়ে কম (LEAST) পরিশ্রমে কোন পরিবর্তন সমস্যাটির সমাধান করে?

- A. একটি global secondary index থেকে stock পড়া
- B. পড়া ও লেখার বদলে condition expression-সহ একটি `UpdateItem` ব্যবহার করা
- C. Function-এর memory বাড়ানো, যাতে দ্রুত শেষ হয়
- D. Stock লিখতে `BatchWriteItem` ব্যবহার করা

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Condition ও লেখা এক ধাপেই হয়, তাই মাঝখানে অন্য কোনো request ঢুকতে পারে না। Index (A) শুধু eventually consistent, যা আরও খারাপ। দ্রুত function (C) race কমায়, কিন্তু অসম্ভব করে না। `BatchWriteItem` (D) condition expression support করে না।

</details>

## Question 2

**Domain:** Troubleshooting and Optimization
**Topic:** SQS

একটি Lambda function 10টির batch-এ SQS message process করে। একটি message invalid হলে বাকি নয়টির customer-রা একই notification কয়েকবার পান।

কোন দুটি (TWO) পরিবর্তন এটি ঠিক করে? (Select TWO.)

- A. Failed message-গুলোর ID `batchItemFailures`-এ return করা
- B. Queue-তে long polling চালু করা
- C. Event source mapping-এ `ReportBatchItemFailures` যোগ করা
- D. Queue-র message retention period কমানো
- E. Batch size বাড়িয়ে 100 করা

<details>
<summary>Answer</summary>

**Answer:** A, C

**Explanation:** Function-কে failed message-গুলোর নাম জানাতে হবে, আর event source mapping-কে সেই list পড়তে বলতে হবে। তখন শুধু invalid message-টি ফিরে আসে। Long polling (B) খালি request কমায়। Retention কমালে (D) ভালো message হারাতে পারে, আর বড় batch (E) আরও বেশি customer-কে ভোগায়।

</details>

## Question 3

**Domain:** Development with AWS Services
**Topic:** Idempotency

একটি mobile app এমন একটি API call করে, যা payment তৈরি করে। Network ধীর হলে app request-টি আবার পাঠায়, আর কিছু customer দুবার টাকা দেন।

Developer-এর কী করা উচিত?

- A. Mobile app-এ retry বন্ধ করা
- B. টাকার অঙ্ক ও customer আগের payment-এর সঙ্গে মিলিয়ে দেখা, আর এক হলে উপেক্ষা করা
- C. App-কে প্রতিটি payment-এর জন্য একটি unique key পাঠাতে দেওয়া, আর key-টি নতুন হলেই payment save করা
- D. Payment-গুলো একটি SQS standard queue-তে রাখা

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** এটি একই payment কি না, তা শুধু client জানে। তার key ও একটি conditional write থাকলে একই request আবার এলেও কিছু বদলায় না। Retry ছাড়া (A) payment হারিয়ে যায়। একই রকম দুটি payment (B) দুটিই ইচ্ছাকৃত হতে পারে। Standard queue (D) নিজেই একটি message একাধিকবার দিতে পারে।

</details>
