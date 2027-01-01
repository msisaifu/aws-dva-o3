# সপ্তাহ 4-এর প্রজেক্ট: একটি order, দুটি pizza, তিনবার charge

**Domains:** Development with AWS Services, Troubleshooting and Optimization

একটি delivery service দ্রুত বড় হয়েছে, আর তার queue-গুলো এখন খুব ব্যস্ত। কিন্তু অভিযোগগুলো অদ্ভুত: "আমি দুটি pizza পেয়েছি", "আমার কাছ থেকে দুবার টাকা কেটেছে", "আমি cancel করেছি, তবু এসেছে", "টাকা দিয়েছি, কেউ আসেনি"। Log-এর কোনো লাইনে `error` লেখা নেই। প্রতিটি অংশ ঠিক তা-ই করে, যা AWS কথা দিয়েছে। System-টি আসলে এমন কিছু কথার ওপর দাঁড়িয়ে আছে, যা AWS কখনো দেয়নি।

```flow
Order-এর event: placed, cancelled
**SQS FIFO** queue: **প্রতিটি customer-এর order-এর** event ক্রমে রাখে
`kitchen` function: রান্না করে, আর আগে করা কাজ বাদ দেয়
**Step Functions**: charge, তারপর courier খোঁজা, কেউ না এলে refund
**DynamoDB**: শেষ হওয়া কাজ এক দিন মনে রাখে
```

> **প্রজেক্ট যেভাবে করবেন:** প্রতিটি পর্বে একই চারটি অংশ আছে। **সহজভাবে বানান**, **কোথায় ভাঙে দেখুন**, **সমাধান**, **প্রমাণ দেখুন**। সমাধান পড়ার আগে লিখে ফেলুন, আপনি কোন কথার ওপর ভরসা করেছিলেন।

## Objectives

- [ ] কাজের সঙ্গে মানানসই visibility timeout বেছে নেওয়া
- [ ] একটি consumer-কে idempotent করা, যার স্মৃতি নিজেই নিজেকে cleanup করে
- [ ] সবার জন্য একটি ধীর queue না বানিয়েই event-এর ক্রম ঠিক রাখা
- [ ] পরের কোনো ধাপ fail করলে শেষ হওয়া ধাপগুলো ফিরিয়ে নেওয়া

## পর্ব 0: প্রস্তুতি

### যা যা লাগবে

- শেখার জন্য ব্যবহার করেন এমন একটি AWS account, আসল system চলে এমন account কখনো নয়
- এমন একটি IAM identity, যা Lambda, SQS, Step Functions, DynamoDB, IAM ও CloudWatch Logs manage করতে পারে। Root user ব্যবহার করবেন না।
- AWS CLI version 2, `zip`, `curl`, আর bash বা zsh চলে এমন একটি terminal। Windows-এ WSL ব্যবহার করুন।

Code **Node.js**-এ লেখা, আর সেটি AWS-এ চলে। তাই কোনো ধাপে না বললে আপনাকে Node.js install করতে হবে না।

### ধাপ 0.1: একটি folder তৈরি করুন

```bash
mkdir -p ~/dva-duplicates && cd ~/dva-duplicates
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

> **খরচ:** কয়েকশো request, আর service-গুলোর প্রতি মাসে কিছু ব্যবহার বিনামূল্যে। খরচ US$0.01-এর কম হওয়ার কথা। শেষে cleanup করুন।

## পর্ব 1: দুজন রাঁধুনি, একটি pizza-র order

**লক্ষ্য:** যতক্ষণ কেউ একটি message নিয়ে কাজ করছে, ততক্ষণ সেটি যেন লুকানো থাকে।

### সহজভাবে বানান

Order-এর জন্য একটি queue তৈরি করুন। কেউ একজন ভেবেছিলেন, মাত্র 3 সেকেন্ড লুকিয়ে রাখলে system আরও দ্রুত হবে:

```bash
ORDERS_URL=$(aws sqs create-queue --queue-name dva-lab-orders \
  --attributes VisibilityTimeout=3 --query QueueUrl --output text)
echo "export ORDERS_URL=$ORDERS_URL" >> lab.env
source lab.env
```

এটি `cook.sh` নামে সেভ করুন। একজন রাঁধুনি queue থেকে একটি order নেন, 5 সেকেন্ড কাজ করেন, তারপর message-টি delete করেন:

```bash
#!/bin/bash
read -r handle order <<< "$(aws sqs receive-message --queue-url "$ORDERS_URL" --wait-time-seconds 5 \
  --query "Messages[0].[ReceiptHandle, Body]" --output text)"
if [ -z "$order" ]; then echo "$1 has nothing to do"; exit; fi
echo "$1 starts: $order"
sleep 5
aws sqs delete-message --queue-url "$ORDERS_URL" --receipt-handle "$handle"
echo "$1 is done: $order"
```

এটি `shift.sh` নামে সেভ করুন। আনা শুরু করেন, আর 4 সেকেন্ড পরে বেন যোগ দেন:

```bash
#!/bin/bash
./cook.sh Ana &
sleep 4
./cook.sh Ben
wait
```

### কোথায় ভাঙে দেখুন

একটি pizza-র order এসেছে, আর দুজন রাঁধুনিই কাজে আছেন:

```bash
chmod +x cook.sh shift.sh
aws sqs send-message --queue-url "$ORDERS_URL" --message-body "one pizza for Gita" --query MessageId
./shift.sh
```

দুজনই **একই** pizza রান্না করেন। আনা এখনো কাজ করছেন কি না, SQS জানে না। এটি শুধু জানে, 3 সেকেন্ড পার হয়েছে কিন্তু message delete হয়নি। তাই ধরে নেয় আনা order-টি ছেড়ে দিয়েছেন, আর পরের জনকে দিয়ে দেয়। নিয়মটি ভালো: এটি না থাকলে কোনো worker crash করলে order হারিয়ে যেত। শুধু সময়টা ভুল ছিল।

### সমাধান: মানানসই visibility timeout

কাজে সবচেয়ে বেশি যত সময় লাগতে পারে, message-কে তার চেয়েও বেশি সময় লুকানো থাকতে হবে, হাতে কিছু বাড়তি সময় রেখে:

```bash
aws sqs set-queue-attributes --queue-url "$ORDERS_URL" --attributes VisibilityTimeout=60
```

### প্রমাণ দেখুন

আরেকটি order, আর একই shift:

```bash
aws sqs send-message --queue-url "$ORDERS_URL" --message-body "one pizza for Hugo" --query MessageId
./shift.sh
```

আনা রান্না করেন, বেনের কিছু করার থাকে না।

কাজে কত সময় লাগবে তা জানা না থাকলে অল্প সময় দিয়ে শুরু করুন, আর কাজ চলতে চলতে `aws sqs change-message-visibility` দিয়ে সময় **বাড়ান**। একে heartbeat বলে।

- [ ] বলতে পারেন, অনেক বেশি **লম্বা** timeout crash-এর পরে কী করত

> **পরীক্ষার জন্য:** Lambda queue পড়লে visibility timeout দিন function-এর timeout-এর অন্তত **6 গুণ**। একটি message সর্বোচ্চ 12 ঘণ্টা লুকানো থাকতে পারে।

## পর্ব 2: দুবার charge

**লক্ষ্য:** একই message আবার এলেও যেন ক্ষতি না হয়।

### সহজভাবে বানান

একটি function একই queue পড়ে এবং customer-দের charge করে। Charge-এর table তৈরি করুন:

```bash
aws dynamodb create-table --table-name dva-lab-charges \
  --attribute-definitions AttributeName=orderId,AttributeType=S AttributeName=id,AttributeType=S \
  --key-schema AttributeName=orderId,KeyType=HASH AttributeName=id,KeyType=RANGE \
  --billing-mode PAY_PER_REQUEST --query TableDescription.TableStatus
aws dynamodb wait table-exists --table-name dva-lab-charges
```

এটি `bill.mjs` নামে সেভ করুন:

```javascript
import { randomUUID } from "node:crypto";
import { DynamoDBClient } from "@aws-sdk/client-dynamodb";
import { DynamoDBDocumentClient, PutCommand } from "@aws-sdk/lib-dynamodb";

const db = DynamoDBDocumentClient.from(new DynamoDBClient({}));

export const handler = async ({ Records }) => {
  for (const { body } of Records) {
    const { orderId, cents } = JSON.parse(body);
    await db.send(new PutCommand({ TableName: "dva-lab-charges", Item: { orderId, id: randomUUID(), cents } }));
    console.log(`${orderId}: charged ${cents}`);
  }
};
```

এটি queue পড়তে আর দুটি table-এ লিখতে পারবে। দ্বিতীয়টি পরে লাগবে:

```bash
cat > bill-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["sqs:ReceiveMessage", "sqs:DeleteMessage", "sqs:GetQueueAttributes"],
      "Resource": "arn:aws:sqs:${AWS_REGION}:${ACCOUNT_ID}:dva-lab-orders"
    },
    {
      "Effect": "Allow",
      "Action": "dynamodb:PutItem",
      "Resource": [
        "arn:aws:dynamodb:${AWS_REGION}:${ACCOUNT_ID}:table/dva-lab-charges",
        "arn:aws:dynamodb:${AWS_REGION}:${ACCOUNT_ID}:table/dva-lab-done"
      ]
    }
  ]
}
EOF
./role.sh bill
./deploy.sh bill
```

Queue-টি function-এর সঙ্গে যুক্ত করুন:

```bash
aws lambda create-event-source-mapping --function-name dva-lab-bill --batch-size 5 \
  --event-source-arn "arn:aws:sqs:${AWS_REGION}:${ACCOUNT_ID}:dva-lab-orders" --query State
```

### কোথায় ভাঙে দেখুন

এটি `order.sh` নামে সেভ করুন:

```bash
#!/bin/bash
aws sqs send-message --queue-url "$ORDERS_URL" --query MessageId \
  --message-body "{\"orderId\": \"$1\", \"cents\": $2}" > /dev/null
echo "sent $1"
```

এটি `charges.sh` নামে সেভ করুন। প্রত্যেক customer কত দিয়েছেন, তার list দেখায়:

```bash
#!/bin/bash
aws dynamodb scan --table-name dva-lab-charges --consistent-read \
  --query "Items[].[orderId.S, cents.N]" --output text | sort
```

আইডা lift-এ বসে order করেন। Message পৌঁছায়, কিন্তু উত্তরটি হারিয়ে যায়, তাই তাঁর app আবার পাঠায়:

```bash
chmod +x order.sh charges.sh
./order.sh ida-1 2500
./order.sh ida-1 2500
```

Charge-গুলো দেখুন:

```bash
sleep 30
./charges.sh
```

আইডা দুবার টাকা দিয়েছেন। সঠিক visibility timeout এখানে কাজে আসে না, কারণ এগুলো **দুটি message**। আর app ভুল না করলেও standard queue কথা দেয় **at least once**: কখনো কখনো এটি একই message দুবার দেয়। তাই একই message আবার আসা স্বাভাবিক, আর আপনার code-কে এর জন্য তৈরি থাকতে হবে।

### সমাধান: কী করেছেন, মনে রাখুন

Charge করার আগে function-টি order-এর ID লিখে রাখে, তবে শুধু যদি সেটি আগে থেকে না থাকে। দুটিই হয় **একটি transaction-এ**: হয় নোট ও charge দুটিই থাকে, নয়তো কোনোটিই না।

স্মৃতির জন্য table তৈরি করুন। **TTL**-এর কারণে entry-গুলো এক দিন পরে নিজে থেকেই চলে যায়:

```bash
aws dynamodb create-table --table-name dva-lab-done \
  --attribute-definitions AttributeName=id,AttributeType=S \
  --key-schema AttributeName=id,KeyType=HASH \
  --billing-mode PAY_PER_REQUEST --query TableDescription.TableStatus
aws dynamodb wait table-exists --table-name dva-lab-done
aws dynamodb update-time-to-live --table-name dva-lab-done \
  --time-to-live-specification "Enabled=true,AttributeName=expires" \
  --query TimeToLiveSpecification.Enabled
```

এটি `bill.mjs` নামে সেভ করুন:

```javascript
import { randomUUID } from "node:crypto";
import { DynamoDBClient } from "@aws-sdk/client-dynamodb";
import { DynamoDBDocumentClient, TransactWriteCommand } from "@aws-sdk/lib-dynamodb";

const db = DynamoDBDocumentClient.from(new DynamoDBClient({}));
const oneDay = 24 * 60 * 60;

const chargeOnce = async ({ orderId, cents }) => {
  const note = { id: `charge#${orderId}`, expires: Math.floor(Date.now() / 1000) + oneDay };
  try {
    await db.send(new TransactWriteCommand({
      TransactItems: [
        { Put: { TableName: "dva-lab-done", Item: note, ConditionExpression: "attribute_not_exists(id)" } },
        { Put: { TableName: "dva-lab-charges", Item: { orderId, id: randomUUID(), cents } } },
      ],
    }));
    console.log(`${orderId}: charged ${cents}`);
  } catch (error) {
    if (error.CancellationReasons?.[0]?.Code !== "ConditionalCheckFailed") throw error;
    console.log(`${orderId}: already charged, nothing to do`);
  }
};

export const handler = async ({ Records }) => {
  for (const { body } of Records) await chargeOnce(JSON.parse(body));
};
```

আবার আসা message কোনো error নয়। Function স্বাভাবিকভাবে শেষ হয়, তাই SQS message-টি delete করে।

Deploy করুন:

```bash
./deploy.sh bill
```

### প্রমাণ দেখুন

জনের app তাঁর order তিনবার পাঠায়:

```bash
for n in 1 2 3; do ./order.sh jon-1 1800; done
```

Charge ও log দেখুন:

```bash
sleep 30
./charges.sh
aws logs tail /aws/lambda/dva-lab-bill --since 5m --format short | grep -o "jon-1.*" | sort | uniq -c
```

তিনটি message, একটি charge। দুবার করলেও ফল একবার করার মতোই: এটিই **idempotent**।

> **এখনো একটি সীমা আছে:** transaction শুধু DynamoDB-র data-কে রক্ষা করে। আসল bank টাকা নিলে order-এর ID-টি **idempotency key** হিসেবে সঙ্গে পাঠান। তাহলে bank দ্বিতীয়বারের request ফিরিয়ে দেবে।

- [ ] বলতে পারেন, transaction ছাড়া আগে নোট লিখে পরে charge করলে কী ভুল হতে পারে

> **পরীক্ষার জন্য:** standard queue-তে "duplicates must not be processed twice" মানে **conditional write**-সহ একটি idempotent consumer। মেয়াদ শেষ হওয়ার পর TTL কয়েক দিনের মধ্যে item delete করে, সেকেন্ড ধরে নয়। **Powertools for AWS Lambda**-তে তৈরি একটি idempotency tool আছে।

## পর্ব 3: Cancel করা, তবু রান্না হলো

**লক্ষ্য:** একটি order-এর event-গুলো যে ক্রমে ঘটেছে, সেই ক্রমেই process করা।

### সহজভাবে বানান

Kitchen দুই ধরনের event পায়: `placed` ও `cancelled`। এর জন্য একটি queue ও একটি table তৈরি করুন:

```bash
EVENTS_URL=$(aws sqs create-queue --queue-name dva-lab-events \
  --attributes VisibilityTimeout=60 --query QueueUrl --output text)
echo "export EVENTS_URL=$EVENTS_URL" >> lab.env
source lab.env
aws dynamodb create-table --table-name dva-lab-kitchen \
  --attribute-definitions AttributeName=orderId,AttributeType=S \
  --key-schema AttributeName=orderId,KeyType=HASH \
  --billing-mode PAY_PER_REQUEST --query TableDescription.TableStatus
aws dynamodb wait table-exists --table-name dva-lab-kitchen
```

এটি `kitchen.mjs` নামে সেভ করুন। `ovenBusy` সাধারণ একটি ছোট সমস্যার ভূমিকা নেয়: প্রথম চেষ্টা fail করে, দ্বিতীয়টি কাজ করে:

```javascript
import { DynamoDBClient } from "@aws-sdk/client-dynamodb";
import { DynamoDBDocumentClient, GetCommand, PutCommand } from "@aws-sdk/lib-dynamodb";

const db = DynamoDBDocumentClient.from(new DynamoDBClient({}));
const TableName = "dva-lab-kitchen";

const work = async ({ orderId, type, ovenBusy }, attempt) => {
  if (type === "placed") {
    if (ovenBusy && attempt === 1) throw new Error("no oven is free");
    await db.send(new PutCommand({ TableName, Item: { orderId, state: "cooking" } }));
    return "cooking";
  }
  const { Item } = await db.send(new GetCommand({ TableName, Key: { orderId } }));
  if (!Item) return "nothing to cancel";
  await db.send(new PutCommand({ TableName, Item: { orderId, state: "cancelled" } }));
  return "cancelled";
};

export const handler = async ({ Records }) => {
  const batchItemFailures = [];
  for (const { messageId, body, attributes } of Records) {
    const event = JSON.parse(body);
    try {
      const result = await work(event, Number(attributes.ApproximateReceiveCount));
      console.log(`${event.orderId} ${event.type}: ${result}`);
    } catch (error) {
      console.log(`${event.orderId} ${event.type}: ${error.message}, try again later`);
      batchItemFailures.push({ itemIdentifier: messageId });
    }
  }
  return { batchItemFailures };
};
```

এটি এই পর্বের দুটি queue-ই পড়তে এবং নিজের table ব্যবহার করতে পারবে:

```bash
cat > kitchen-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["sqs:ReceiveMessage", "sqs:DeleteMessage", "sqs:GetQueueAttributes"],
      "Resource": [
        "arn:aws:sqs:${AWS_REGION}:${ACCOUNT_ID}:dva-lab-events",
        "arn:aws:sqs:${AWS_REGION}:${ACCOUNT_ID}:dva-lab-events.fifo"
      ]
    },
    {
      "Effect": "Allow",
      "Action": ["dynamodb:GetItem", "dynamodb:PutItem"],
      "Resource": "arn:aws:dynamodb:${AWS_REGION}:${ACCOUNT_ID}:table/dva-lab-kitchen"
    }
  ]
}
EOF
./role.sh kitchen
./deploy.sh kitchen
```

Queue-টি যুক্ত করুন, আর function-কে একেকটি failure আলাদা করে জানাতে দিন:

```bash
MAPPING_ID=$(aws lambda create-event-source-mapping --function-name dva-lab-kitchen --batch-size 10 \
  --event-source-arn "arn:aws:sqs:${AWS_REGION}:${ACCOUNT_ID}:dva-lab-events" \
  --function-response-types ReportBatchItemFailures --query UUID --output text)
```

### কোথায় ভাঙে দেখুন

এটি `event.sh` নামে সেভ করুন:

```bash
#!/bin/bash
aws sqs send-message --queue-url "$EVENTS_URL" --query MessageId \
  --message-body "{\"orderId\": \"$1\", \"type\": \"$2\", \"ovenBusy\": ${3:-false}}" > /dev/null
echo "$1 $2"
```

Oven ব্যস্ত থাকতেই কার্লা order করেন, আর একটু পরেই cancel করেন:

```bash
chmod +x event.sh
./event.sh carla-1 placed true
./event.sh carla-1 cancelled
```

Failed message-টি ফিরে আসা পর্যন্ত অপেক্ষা করুন, তারপর log ও table দেখুন:

```bash
sleep 90
aws logs tail /aws/lambda/dva-lab-kitchen --since 5m --format short | grep -o "carla-1.*"
aws dynamodb scan --table-name dva-lab-kitchen --query "Items[].[orderId.S, state.S]" --output text
```

Cancel হয়ে যাওয়া একটি order kitchen **রান্না করছে**। `placed` fail করে অপেক্ষায় ছিল। এর মধ্যে `cancelled` এসে cancel করার মতো কিছু পায়নি। তারপর `placed` ফিরে এল, যেন কিছুই হয়নি। Standard queue ক্রমের ব্যাপারে শুধু **best effort**-এর কথা দেয়, আর প্রতিটি retry সেই ক্রম এলোমেলো করে।

### সমাধান: একটি FIFO queue, প্রতিটি order-এর জন্য একটি group

**FIFO** queue একটি **message group**-এর ভেতরে ক্রম ঠিক রাখে। একটি group-এর কোনো message শেষ না হওয়া পর্যন্ত সেই group-এর পরেরটিকে অপেক্ষা করতে হয়। অন্য group চলতে থাকে।

এমন একটি queue তৈরি করুন, আর পুরোনোটির সংযোগ খুলে দিন:

```bash
aws lambda delete-event-source-mapping --uuid "$MAPPING_ID" --query State
FIFO_URL=$(aws sqs create-queue --queue-name dva-lab-events.fifo \
  --attributes FifoQueue=true,VisibilityTimeout=60 --query QueueUrl --output text)
echo "export FIFO_URL=$FIFO_URL" >> lab.env
source lab.env
```

এখানে একটি ফাঁদ আছে। একই batch-এ `placed` **ও** `cancelled` দুটিই থাকতে পারে। শুধু প্রথমটিকে failed বললে দ্বিতীয়টি শেষ হয়ে যায়, আর ক্রম আবার নষ্ট হয়। তাই একটি failure-এর পরে function-কে **একই group**-এর পরের সবকিছুও ফেরত দিতে হবে:

```bash
perl -0pi -e 's/  const batchItemFailures = \[\];\n/  const batchItemFailures = [];\n  const stopped = new Set();\n/; s/    try \{\n      const result/    if (stopped.has(event.orderId)) {\n      console.log(`\${event.orderId} \${event.type}: has to wait`);\n      batchItemFailures.push({ itemIdentifier: messageId });\n      continue;\n    }\n    try {\n      const result/; s/      batchItemFailures\.push\(\{ itemIdentifier: messageId \}\);\n    \}\n  \}/      batchItemFailures.push({ itemIdentifier: messageId });\n      stopped.add(event.orderId);\n    }\n  }/' kitchen.mjs
sed -n '/^export const handler/,$p' kitchen.mjs
```

Deploy করুন, আর নতুন queue-টি যুক্ত করুন:

```bash
./deploy.sh kitchen
aws lambda create-event-source-mapping --function-name dva-lab-kitchen --batch-size 10 \
  --event-source-arn "arn:aws:sqs:${AWS_REGION}:${ACCOUNT_ID}:dva-lab-events.fifo" \
  --function-response-types ReportBatchItemFailures --query State
```

এটি `event.sh` নামে সেভ করুন। Order-ই হলো group, আর একই event দুবার পাঠালে একবার গোনা হয়:

```bash
#!/bin/bash
aws sqs send-message --queue-url "$FIFO_URL" --query MessageId \
  --message-group-id "$1" --message-deduplication-id "$1-$2" \
  --message-body "{\"orderId\": \"$1\", \"type\": \"$2\", \"ovenBusy\": ${3:-false}}" > /dev/null
echo "$1 $2"
```

### প্রমাণ দেখুন

দিনা কার্লার মতোই করেন। একই সময়ে এমিল order করেন, কোনো ঝামেলা ছাড়াই:

```bash
./event.sh dina-1 placed true
./event.sh dina-1 cancelled
./event.sh emil-1 placed
```

Log ও table দেখুন:

```bash
sleep 90
aws logs tail /aws/lambda/dva-lab-kitchen --since 3m --format short | grep -oE "(dina|emil)-1.*"
aws dynamodb scan --table-name dva-lab-kitchen --query "Items[].[orderId.S, state.S]" --output text | sort
```

দিনার order শেষে `cancelled` হয়। তাঁর event-গুলো একে অন্যের জন্য অপেক্ষা করেছে, আর এমিলকে দিনার জন্য অপেক্ষা করতে হয়নি।

- [ ] বলতে পারেন, সব order-এর জন্য একটিমাত্র group ID দিলে কী হতো

> **পরীক্ষার জন্য:** FIFO queue-র নামের শেষে `.fifo` লাগে। একই **deduplication ID**-র message এটি **5 মিনিট** পর্যন্ত বাদ দেয়। এর পরে আবার এলে ঢুকে যায়, তাই consumer-কে তবু idempotent হতে হবে। প্রতিটি group-এ একসঙ্গে শুধু একটি batch process হয়, তাই group বেশি হলে গতিও বেশি।

## পর্ব 4: টাকা দিলেন, কেউ এল না

**লক্ষ্য:** দ্বিতীয় ধাপ fail করলে প্রথমটি ফিরিয়ে নেওয়া।

### সহজভাবে বানান

Kitchen শুরু করার আগে দুটি কাজ হতে হবে: customer টাকা দেবেন, আর একজন courier পাওয়া যাবে। দুটি function সেই কাজ করে।

এটি `pay.mjs` নামে সেভ করুন। Entry-র ID হলো action, তাই charge বা refund আবার করলে কিছুই বদলায় না:

```javascript
import { DynamoDBClient } from "@aws-sdk/client-dynamodb";
import { DynamoDBDocumentClient, PutCommand } from "@aws-sdk/lib-dynamodb";

const db = DynamoDBDocumentClient.from(new DynamoDBClient({}));

export const handler = async ({ orderId, cents, action }) => {
  const amount = action === "refund" ? -cents : cents;
  await db.send(new PutCommand({ TableName: "dva-lab-charges", Item: { orderId, id: action, cents: amount } }));
  return { orderId, action, amount };
};
```

এটি `courier.mjs` নামে সেভ করুন। কিছু ঠিকানায় কেউ যায় না, আর কিছু রাস্তার জন্য কয়েকবার জিজ্ঞেস করতে হয়:

```javascript
const problem = (name, message) => Object.assign(new Error(message), { name });

export const handler = async ({ address, attempt = 0 }) => {
  if (address === "far away") throw problem("NoCourier", "nobody drives there");
  if (address === "busy street" && attempt < 2) throw problem("CourierBusy", "all couriers are on the road");
  return { courier: "Farah", attempt };
};
```

দুটিই তৈরি করুন:

```bash
cat > pay-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "dynamodb:PutItem",
      "Resource": "arn:aws:dynamodb:${AWS_REGION}:${ACCOUNT_ID}:table/dva-lab-charges"
    }
  ]
}
EOF
for name in pay courier; do
  ./role.sh "$name"
  ./deploy.sh "$name"
done
```

এটি `accept.mjs` নামে সেভ করুন। এটি শুধু একটির পর আরেকটি call করে:

```javascript
import { InvokeCommand, LambdaClient } from "@aws-sdk/client-lambda";

const lambda = new LambdaClient({});

const call = async (name, input) => {
  const { FunctionError, Payload } = await lambda.send(new InvokeCommand({
    FunctionName: `dva-lab-${name}`,
    Payload: JSON.stringify(input),
  }));
  const answer = JSON.parse(Buffer.from(Payload).toString());
  if (FunctionError) throw new Error(answer.errorMessage);
  return answer;
};

export const handler = async (order) => {
  await call("pay", { ...order, action: "charge" });
  return call("courier", order);
};
```

এটি তৈরি করুন:

```bash
cat > accept-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "lambda:InvokeFunction",
      "Resource": [
        "arn:aws:lambda:${AWS_REGION}:${ACCOUNT_ID}:function:dva-lab-pay",
        "arn:aws:lambda:${AWS_REGION}:${ACCOUNT_ID}:function:dva-lab-courier"
      ]
    }
  ]
}
EOF
./role.sh accept
./deploy.sh accept
```

### কোথায় ভাঙে দেখুন

আনা অনেক দূরে থাকেন:

```bash
./invoke.sh accept '{"orderId": "ana-1", "cents": 3200, "address": "far away"}'
```

তাঁর charge দেখুন:

```bash
./charges.sh | grep ana
```

আনা 32 dollar দিয়েছেন, আর কেউ আসবে না। আপনি `try` ও `catch` দিয়ে refund যোগ করতে পারতেন। কিন্তু দুটি call-এর **মাঝখানে** যদি function-এর timeout হয়, বা তার environment বন্ধ হয়ে যায়? তখন কোনো `catch` চলে না, আর order কতদূর এগিয়েছিল কেউ জানে না। পর্ব 2-এর মতো transaction-ও কাজে আসে না: bank আর courier কোম্পানির একই database নেই।

### সমাধান: Step Functions-এ একটি saga

যে ধাপ এমনিতে ফেরানো যায় না, **saga**-তে তার প্রতিটির একটি উল্টো ধাপ থাকে: `charge`-এর জন্য `refund`। **Step Functions** প্রতিটি ধাপের পরে মনে রাখে order কোথায় আছে, চারপাশের সবকিছু crash করলেও।

এটি `saga.json` নামে সেভ করুন:

```json
{
  "Comment": "DVA lab - accept an order, or undo it",
  "QueryLanguage": "JSONata",
  "StartAt": "Charge",
  "States": {
    "Charge": {
      "Type": "Task",
      "Resource": "arn:aws:states:::lambda:invoke",
      "Arguments": {
        "FunctionName": "dva-lab-pay",
        "Payload": "{% $merge([$states.input, { 'action': 'charge' }]) %}"
      },
      "Assign": { "order": "{% $states.input %}" },
      "Retry": [{ "ErrorEquals": ["States.ALL"], "IntervalSeconds": 1, "BackoffRate": 2, "MaxAttempts": 3, "JitterStrategy": "FULL" }],
      "Next": "FindCourier"
    },
    "FindCourier": {
      "Type": "Task",
      "Resource": "arn:aws:states:::lambda:invoke",
      "Arguments": {
        "FunctionName": "dva-lab-courier",
        "Payload": "{% $merge([$order, { 'attempt': $states.context.State.RetryCount }]) %}"
      },
      "Retry": [{ "ErrorEquals": ["CourierBusy"], "IntervalSeconds": 1, "BackoffRate": 2, "MaxAttempts": 4, "JitterStrategy": "FULL" }],
      "Catch": [{ "ErrorEquals": ["States.ALL"], "Assign": { "reason": "{% $states.errorOutput.Error %}" }, "Next": "Refund" }],
      "Output": "{% $states.result.Payload %}",
      "End": true
    },
    "Refund": {
      "Type": "Task",
      "Resource": "arn:aws:states:::lambda:invoke",
      "Arguments": {
        "FunctionName": "dva-lab-pay",
        "Payload": "{% $merge([$order, { 'action': 'refund' }]) %}"
      },
      "Retry": [{ "ErrorEquals": ["States.ALL"], "IntervalSeconds": 2, "BackoffRate": 2, "MaxAttempts": 8 }],
      "Next": "NotAccepted"
    },
    "NotAccepted": {
      "Type": "Fail",
      "Error": "NotAccepted",
      "Cause": "{% $reason %}"
    }
  }
}
```

- **`Retry`** সেই সমস্যার জন্য, যা কেটে যায়: অপেক্ষার সময় প্রতিবার দ্বিগুণ হয়, আর **jitter** চেষ্টাগুলো ছড়িয়ে দেয়, যাতে হাজারটি order একই মুহূর্তে জিজ্ঞেস না করে।
- **`Catch`** সেই সমস্যার জন্য, যা থেকে যায়। `NoCourier` retry list-এ নেই, তাই এটি সঙ্গে সঙ্গে `Refund`-এ যায়।
- **`Refund`** অন্যগুলোর চেয়ে অনেক বেশি চেষ্টা করে। এখানে হাল ছাড়া মানে কারও টাকা রেখে দেওয়া।

Workflow-র role তৈরি করুন:

```bash
cat > saga-trust.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": { "Service": "states.amazonaws.com" },
      "Action": "sts:AssumeRole"
    }
  ]
}
EOF
aws iam create-role --role-name dva-lab-saga-role \
  --assume-role-policy-document file://saga-trust.json --query Role.RoleName
aws iam put-role-policy --role-name dva-lab-saga-role --policy-name access \
  --policy-document file://accept-policy.json
sleep 10
```

Workflow তৈরি করুন:

```bash
MACHINE_ARN=$(aws stepfunctions create-state-machine --name dva-lab-accept --type STANDARD \
  --definition file://saga.json --role-arn "arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-saga-role" \
  --query stateMachineArn --output text)
echo "export MACHINE_ARN=$MACHINE_ARN" >> lab.env
source lab.env
```

### প্রমাণ দেখুন

এটি `accept.sh` নামে সেভ করুন। এটি workflow চালু করে, শেষ হওয়া পর্যন্ত অপেক্ষা করে, আর customer-এর charge দেখায়:

```bash
#!/bin/bash
run=$(aws stepfunctions start-execution --state-machine-arn "$MACHINE_ARN" --query executionArn --output text \
  --input "{\"orderId\": \"$1\", \"cents\": 3200, \"address\": \"$2\"}")
status=RUNNING
while [ "$status" = RUNNING ]; do
  sleep 3
  status=$(aws stepfunctions describe-execution --execution-arn "$run" --query status --output text)
done
aws stepfunctions describe-execution --execution-arn "$run" --query "[status, output, cause]" --output text
./charges.sh | grep "$1"
```

বেন কাছেই থাকেন:

```bash
chmod +x accept.sh
./accept.sh ben-1 "main street"
```

কার্লা একটি ব্যস্ত রাস্তায় থাকেন:

```bash
./accept.sh carla-2 "busy street"
```

আনা আবার চেষ্টা করেন, আর এখনো অনেক দূরেই থাকেন:

```bash
./accept.sh ana-2 "far away"
```

বেন ও কার্লা খাবার পান। কার্লার courier পাওয়া গেছে তৃতীয় চেষ্টায়, তবু তাঁর charge হয়েছে একবারই। আনার charge-এর পরে refund হয়েছে, তাই শেষ পর্যন্ত তাঁর কোনো টাকা লাগেনি।

- [ ] "একটি email পাঠানো"-র উল্টো ধাপ কী, বলতে পারেন

> **পরীক্ষার জন্য:** "several services, and all steps must succeed or be undone" মানে Step Functions-এ **saga** pattern। **Standard** workflow প্রতিটি ধাপ ঠিক একবার চালায়, যদি না আপনি `Retry` দেন, আর এক বছর পর্যন্ত চলতে পারে। **Express** workflow ছোট ও ঘন ঘন কাজের জন্য সস্তা, আর অন্তত একবার (at least once) চলে।

## যা বানালেন

| যে কারণে ভেঙেছিল | যা যোগ করলেন | মনে রাখুন |
| --- | --- | --- |
| Message আগেভাগে ফিরে এসেছিল | মানানসই visibility timeout | সবসময় কাজের চেয়ে লম্বা |
| একটি message দুবার ছিল | TTL-সহ conditional write | প্রতিটি message দুবার আসবে ধরে নিন |
| একটি retry ক্রম বদলে দিয়েছিল | Group-সহ FIFO queue | Group-এর ভেতরে ক্রম, group-এর মধ্যে গতি |
| দ্বিতীয় ধাপ fail করেছিল | Refund-সহ একটি saga | প্রতিটি ধাপের ফেরার পথ লাগে |

### আরও এগিয়ে যান

- [ ] দুটি queue-তেই একটি dead-letter queue যোগ করুন, আর সেখানে কিছু এলে যেন alarm বাজে।
- [ ] Saga-র শেষ ধাপ থেকে কোনো function ছাড়াই FIFO queue-তে `placed` event পাঠান।
- [ ] `bill.mjs`-এ নিজের বানানো স্মৃতির বদলে Powertools for AWS Lambda-র idempotency tool ব্যবহার করুন।

## Clean up

আগে সংযোগগুলো delete করুন, যাতে আর কোনো function চালু না হয়:

```bash
source lab.env
for name in bill kitchen; do
  for id in $(aws lambda list-event-source-mappings --function-name "dva-lab-$name" \
    --query "EventSourceMappings[].UUID" --output text); do
    aws lambda delete-event-source-mapping --uuid "$id" --query State
  done
done
```

Workflow, queue ও table delete করুন:

```bash
aws stepfunctions delete-state-machine --state-machine-arn "$MACHINE_ARN"
for url in "$ORDERS_URL" "$EVENTS_URL" "$FIFO_URL"; do
  aws sqs delete-queue --queue-url "$url"
done
for table in charges done kitchen; do
  aws dynamodb delete-table --table-name "dva-lab-$table" --query TableDescription.TableStatus
done
```

Function ও role delete করুন:

```bash
for name in bill kitchen pay courier accept; do
  aws lambda delete-function --function-name "dva-lab-$name"
  aws logs delete-log-group --log-group-name "/aws/lambda/dva-lab-$name"
  aws iam delete-role-policy --role-name "dva-lab-$name-role" --policy-name access
  aws iam detach-role-policy --role-name "dva-lab-$name-role" \
    --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
  aws iam delete-role --role-name "dva-lab-$name-role"
done
aws iam delete-role-policy --role-name dva-lab-saga-role --policy-name access
aws iam delete-role --role-name dva-lab-saga-role
```

`courier`-এর নিজের কোনো policy কখনো ছিল না, তাই একটি "not found" message উপেক্ষা করুন। কিছু বাকি আছে কি না দেখুন। চারটি list-ই খালি থাকার কথা:

```bash
sleep 60
aws lambda list-functions --query "Functions[?starts_with(FunctionName, 'dva-lab')].FunctionName"
aws sqs list-queues --queue-name-prefix dva-lab --query QueueUrls
aws stepfunctions list-state-machines --query "stateMachines[?starts_with(name, 'dva-lab')].name"
aws iam list-roles --query "Roles[?starts_with(RoleName, 'dva-lab')].RoleName"
```

- [ ] চারটি list-ই খালি

## Flashcards

- Visibility timeout কী করে? :: নেওয়া message অন্যদের কাছ থেকে লুকিয়ে রাখে, যতক্ষণ না সেটি delete হয় বা সময় শেষ হয়।
- Lambda যে queue পড়ে, তার visibility timeout কত হওয়া উচিত? :: Function-এর timeout-এর অন্তত 6 গুণ।
- Standard queue delivery নিয়ে কী কথা দেয়? :: অন্তত একবার (at least once), মোটামুটি সঠিক ক্রমে।
- Idempotent মানে কী? :: কোনো কাজ আবার করলে নতুন কোনো প্রভাব পড়ে না।
- DynamoDB দিয়ে আবার আসা message কীভাবে চিনবেন? :: Conditional write দিয়ে: ID-র ওপর `attribute_not_exists`।
- FIFO queue কীসের ভেতরে ক্রম ঠিক রাখে? :: একটি message group-এর ভেতরে।
- FIFO batch-এর একটি message fail করেছে। Function-কে কী জানাতে হবে? :: এই message আর একই group-এর পরের সবগুলো।
- Saga কী? :: কয়েকটি ধাপের একটি ধারা, যেখানে প্রতিটি ধাপ ফিরিয়ে নেওয়ার একটি উল্টো ধাপ আছে।

## Sources

- [Amazon SQS visibility timeout](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-visibility-timeout.html)
- [Using Lambda with Amazon SQS](https://docs.aws.amazon.com/lambda/latest/dg/with-sqs.html)
- [Handling errors for an SQS event source in Lambda](https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-errorhandling.html)
- [Using time to live (TTL) in DynamoDB](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/TTL.html)
- [Handling errors in Step Functions workflows](https://docs.aws.amazon.com/step-functions/latest/dg/concepts-error-handling.html)

## Question 1

**Domain:** Development with AWS Services
**Topic:** Amazon SQS

কয়েকটি worker একটি standard queue থেকে message পড়ে। একটি কাজে 4 মিনিট পর্যন্ত লাগে। কিছু কাজ আলাদা worker দুবার করে, যদিও কোনো worker fail করে না। Queue-টি default setting-এ চলে।

কারণ কী?

- A. Message-গুলো অনেক বড়
- B. Visibility timeout কাজের সময়ের চেয়ে কম
- C. Queue-টির কোনো dead-letter queue নেই
- D. Worker-রা long polling ব্যবহার করে

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Default হলো 30 সেকেন্ড। এরপর message আবার দেখা দেয়, আর অন্য worker সেটি নিয়ে নেয়। আকার (A) ও long polling (D)-এর কারণে একই message আবার আসে না। Dead-letter queue (C) বারবার fail করা message জমা রাখে।

</details>

## Question 2

**Domain:** Development with AWS Services
**Topic:** Amazon SQS FIFO

একটি application-কে প্রতিটি account-এর event ক্রম মেনে process করতে হবে। Account আছে 50,000টি, আর আলাদা account-এর event একে অন্যের ওপর নির্ভর করে না। Throughput গুরুত্বপূর্ণ।

কোন design সবচেয়ে ভালো (BEST) মানায়?

- A. প্রতিটি message-এ timestamp-সহ একটি standard queue
- B. সব message-এর জন্য একই message group ID-সহ একটি FIFO queue
- C. Account ID-কে message group ID হিসেবে নিয়ে একটি FIFO queue
- D. প্রতিটি account-এর জন্য একটি standard queue

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** প্রতিটি account-এর ভেতরে ক্রম ঠিক থাকে, আর আলাদা account পাশাপাশি চলে। একটি group (B) হলে সবকিছু এক লাইনে অপেক্ষা করে। Standard queue (A) যেকোনো ক্রমে দিতে পারে, আর 50,000টি queue (D) সামলানো অনেক কাজ, তবু ক্রমের কোনো নিশ্চয়তা দেয় না।

</details>

## Question 3

**Domain:** Development with AWS Services
**Topic:** AWS Step Functions

একটি booking-এ তিনটি call থাকে: card charge করা, hotel reserve করা, flight reserve করা। পরের কোনো call পুরোপুরি fail করলে আগেরগুলো ফিরিয়ে নিতে হবে। Call কখনো কখনো অল্প সময়ের জন্য fail করে।

Developer-এর কী ব্যবহার করা উচিত?

- A. `Retry`-সহ একটি Step Functions workflow, যার `Catch` ক্ষতিপূরণের (compensating) ধাপে নিয়ে যায়
- B. তিনটি call ঘিরে একটি DynamoDB transaction
- C. লম্বা timeout-সহ একটিমাত্র Lambda function
- D. তিনটি subscriber-সহ একটি SNS topic

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** `Retry` অল্প সময়ের failure সামলায়, আর `Catch` সেই ধাপগুলো চালু করে, যা আগের কাজ ফিরিয়ে নেয়। DynamoDB transaction (B) অন্য কোম্পানির system-কে নিতে পারে না। একটি function (C) দুটি call-এর মাঝখানে থেমে গিয়ে নিজের অবস্থা ভুলে যেতে পারে, আর SNS (D) দিয়ে কেউ জানে না তিনটিই সফল হয়েছে কি না।

</details>
