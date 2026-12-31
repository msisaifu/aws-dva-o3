# Messaging ও workflow ল্যাব: শূন্য থেকে অ্যাডভান্সড

**Domains:** Development with AWS Services, Security, Testing and Deployment, Troubleshooting and Optimization

এই ল্যাবে আপনি একটি অনলাইন দোকানের পেছনের কাজগুলো বানাবেন। Order আসে একটি event হয়ে, একটি workflow card থেকে টাকা নেয় ও বড় order-এ একজন মানুষের অনুমোদন চায়, আর warehouse-এর function টাকা দেওয়া order প্যাক করে। অংশগুলো একে অন্যকে সরাসরি call করে না, তাই একটি ব্যর্থ বা ধীর হলেও বাকিগুলো থামে না। Code আছে **Python, Node.js ও Rust**-এ, আপনার পছন্দেরটি বেছে নিন।

```flow
`place_order` function
**EventBridge** bus: কোন কোন system এই event চায়?
**Step Functions** workflow: অনুমোদন, টাকা নেওয়া, আবার চেষ্টা, বাতিল
**SNS** topic: order-এর টাকা পাওয়া গেছে
**SQS** packing queue: সব order | **SQS** express queue: শুধু express order
`pack` function, আর বারবার ব্যর্থ message-এর জন্য একটি dead-letter queue
```

Lambda নতুন লাগছে? আগে Lambda ল্যাবটি করুন। এই ল্যাবে messaging বিস্তারিত বোঝানো হয়েছে, আর role ও function-এর অংশ দ্রুত এগিয়েছে।

## Objectives

- [ ] SQS message পাঠানো, নেওয়া, লুকানো ও মোছা, এবং visibility timeout ব্যাখ্যা করা
- [ ] ক্রম ও deduplication-এর জন্য FIFO queue ব্যবহার করা
- [ ] Filter-সহ SNS থেকে একাধিক queue-তে fan-out করা
- [ ] Lambda দিয়ে batch process করা, এবং ব্যর্থ message আলাদা করা
- [ ] EventBridge rule দিয়ে event ঠিক জায়গায় পাঠানো
- [ ] Choice, retry, error handling ও মানুষের অনুমোদনসহ একটি workflow বানানো
- [ ] SQS, SNS, EventBridge ও Step Functions-এর মধ্যে সঠিকটি বেছে নেওয়া

## লেভেল 0: প্রস্তুতি

### যা যা লাগবে

- শেখার জন্য আলাদা একটি AWS account। যে account-এ আসল system চলে, সেটি কখনো নয়।
- এমন একটি IAM identity, যা SQS, SNS, EventBridge, Kinesis, Step Functions, Lambda, IAM, CloudWatch ও CloudFormation পরিচালনা করতে পারে। Root user ব্যবহার করবেন না।
- AWS CLI version 2, `zip`, এবং bash বা zsh চলে এমন terminal। Windows-এ WSL ব্যবহার করুন।
- শুধু লেভেল 9-এর জন্য [AWS SAM CLI](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html)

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

> **খরচ:** এই service-গুলো request, event ও workflow-র ধাপের জন্য চার্জ করে। এই ল্যাবে সেগুলো বড়জোর কয়েকশো, তাই খরচ খুব সামান্য। কিছু না ঘটলেও event source mapping queue দেখতেই থাকে, আর সেগুলোও request। তাই শেষে অবশ্যই পরিষ্কার করুন, আর আগে একটি AWS Budgets alert সেট করুন। শুধু ধাপ 5.4-এর stream-এর খরচ ঘণ্টা হিসেবে, কয়েক US cent, আর সেটি আপনি একই ধাপে মুছে ফেলেন।

### ধাপ 0.1: একটি folder ও একটি settings file তৈরি করুন

```bash
mkdir -p ~/dva-messaging-lab
cd ~/dva-messaging-lab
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

Settings load করুন:

```bash
source lab.env
```

কোন account ও identity ব্যবহার করছেন, দেখে নিন:

```bash
aws sts get-caller-identity
```

ARN-এর শেষে `:root` থাকলে থামুন এবং অন্য identity ব্যবহার করুন।

> **প্রতিবার নতুন terminal খুললে** `cd ~/dva-messaging-lab`, তারপর `source lab.env` চালান।

- [ ] Command-টি প্রত্যাশিত account ও identity দেখাচ্ছে

## লেভেল 1: একটি queue

**লক্ষ্য:** queue-তে একটি message রাখা, এবং দেখা যে নিলেই সেটি সরে যায় না।

### ধাপ 1.1: পাঠান ও নিন

একটি queue তৈরি করুন, আর এর address `lab.env`-এ রাখুন:

```bash
export PACKING_URL=$(aws sqs create-queue --queue-name dva-lab-packing \
  --attributes ReceiveMessageWaitTimeSeconds=10 --query QueueUrl --output text)
echo "export PACKING_URL=$PACKING_URL" >> lab.env
```

একটি message পাঠান:

```bash
aws sqs send-message --queue-url "$PACKING_URL" \
  --message-body '{"orderId": "o-1", "shipping": "standard"}' --query MessageId
```

Message-টি নিন:

```bash
aws sqs receive-message --queue-url "$PACKING_URL" --visibility-timeout 5 \
  --attribute-names ApproximateReceiveCount
```

উত্তরে message-এর body ও একটি লম্বা **receipt handle** থাকে, যা শুধু এই একবারের delivery বোঝায়। `ReceiveMessageWaitTimeSeconds` **long polling** চালু করে: request সঙ্গে সঙ্গে খালি হাতে না ফিরে message-এর জন্য 10 সেকেন্ড পর্যন্ত অপেক্ষা করে। সর্বোচ্চ 20 সেকেন্ড। এতে request কমে, বিলও কমে।

### ধাপ 1.2: Message লুকাতে ও ফিরে আসতে দেখুন

সঙ্গে সঙ্গে message-টি আবার চান:

```bash
aws sqs receive-message --queue-url "$PACKING_URL" --visibility-timeout 5 --wait-time-seconds 1 \
  --query "Messages[].Body"
```

সেটি আবার দেখা যাওয়া পর্যন্ত অপেক্ষা করুন, তারপর আরেকবার চান:

```bash
sleep 6
aws sqs receive-message --queue-url "$PACKING_URL" --visibility-timeout 5 \
  --attribute-names ApproximateReceiveCount \
  --query "Messages[].[Body, Attributes.ApproximateReceiveCount]"
```

প্রথম request কিছু পায় না। Message queue-তেই আছে, কিন্তু visibility timeout পর্যন্ত **লুকানো**, যাতে দুটি worker একসঙ্গে সেটি না নেয়। কেউ মোছেনি, তাই 5 সেকেন্ড পরে সেটি ফিরে আসে, receive count 2 নিয়ে।

5 সেকেন্ডের বেশি দেরি হলে message আগেই ফিরে আসে: তখন সেটি সঙ্গে সঙ্গে দেখা যায়, আর count আরও বেশি হয়। খালি উত্তর দেখতে প্রথম command-টি দ্রুত পরপর দুবার চালান।

### ধাপ 1.3: কাজ শেষ করুন

Message-টি আরেকবার নিন, আর delete করুন:

```bash
sleep 6
HANDLE=$(aws sqs receive-message --queue-url "$PACKING_URL" \
  --query "Messages[0].ReceiptHandle" --output text)
aws sqs delete-message --queue-url "$PACKING_URL" --receipt-handle "$HANDLE"
```

Queue-তে কী বাকি আছে, গুনুন:

```bash
aws sqs get-queue-attributes --queue-url "$PACKING_URL" \
  --attribute-names ApproximateNumberOfMessages ApproximateNumberOfMessagesNotVisible
```

```flow
**Receive:** message লুকায়, আর worker একটি receipt handle পায়
Worker সময়মতো শেষ করে: message **মুছে দেয়** | Worker crash করে বা দেরি করে: message **আবার দেখা দেয়**
```

এ কারণেই standard queue message পৌঁছায় **অন্তত একবার**। একই message দুবার এলেও আপনার code-কে সামলাতে হবে।

- [ ] Message লুকাতে ও ফিরতে দেখেছেন
- [ ] Worker-কে কেন message মুছতে হয়, ব্যাখ্যা করতে পারেন

> **পরীক্ষার জন্য:** "messages are processed twice" মানে সাধারণত visibility timeout কাজের সময়ের চেয়ে কম। এটি বাড়ান, অথবা কাজ চলাকালে `ChangeMessageVisibility` call করুন। Default 30 সেকেন্ড, সর্বোচ্চ 12 ঘণ্টা।

## লেভেল 2: যখন ক্রম গুরুত্বপূর্ণ

**লক্ষ্য:** দেখা যে FIFO queue duplicate বাদ দেয় ও ক্রম ঠিক রাখে।

একটি FIFO queue তৈরি করুন:

```bash
FIFO_URL=$(aws sqs create-queue --queue-name dva-lab-steps.fifo \
  --attributes FifoQueue=true,ContentBasedDeduplication=true --query QueueUrl --output text)
```

চারটি message পাঠান, যার দুটি একই:

```bash
for step in paid paid packed shipped; do
  aws sqs send-message --queue-url "$FIFO_URL" --message-group-id order-1 \
    --message-body "order-1 $step" --query MessageId
done
```

Message-গুলো নিন:

```bash
aws sqs receive-message --queue-url "$FIFO_URL" --max-number-of-messages 10 \
  --query "Messages[].Body"
```

Queue-টি delete করুন:

```bash
aws sqs delete-queue --queue-url "$FIFO_URL"
```

চারটি message পাঠিয়ে তিনটি পেয়েছেন: `paid`, `packed`, `shipped`, ঠিক এই ক্রমে। Queue একই body চিনে ফেলেছে, কারণ `ContentBasedDeduplication` body থেকেই একটি ID বানায়। Duplicate বাদ পড়ে **5 মিনিট** পর্যন্ত। দুটি আসল message দেখতে এক হতে পারলে নিজের `--message-deduplication-id` পাঠান।

ক্রম ঠিক থাকে **একটি message group-এর ভেতরে**। Group-গুলো আলাদা, তাই সবকিছুর জন্য এক group না দিয়ে order-এর ID দিন, নইলে সব কাজ এক সারিতে অপেক্ষা করবে।

- [ ] Duplicate বাদ পড়েছে
- [ ] Group ID গতির জন্য কেন গুরুত্বপূর্ণ, জানেন

## লেভেল 3: এক message, একাধিক পাঠক

**লক্ষ্য:** টাকা দেওয়া প্রতিটি order দুটি queue-তে কপি করা, যার একটিতে শুধু express order যাবে।

একটি queue-তে দুটি worker থাকলে তারা message **ভাগ করে** নেয়। প্রতিটি system-কে নিজের কপি দিতে একটি SNS topic-এ publish করুন, আর প্রতিটি system-এর জন্য একটি queue subscribe করান। একে বলে **fan-out**।

### ধাপ 3.1: Topic তৈরি করে queue subscribe করান

Topic তৈরি করুন, আর এর ARN `lab.env`-এ রাখুন:

```bash
export TOPIC_ARN=$(aws sns create-topic --name dva-lab-paid-orders --query TopicArn --output text)
echo "export TOPIC_ARN=$TOPIC_ARN" >> lab.env
```

Express order-এর জন্য দ্বিতীয় একটি queue তৈরি করুন:

```bash
export EXPRESS_URL=$(aws sqs create-queue --queue-name dva-lab-express \
  --query QueueUrl --output text)
echo "export EXPRESS_URL=$EXPRESS_URL" >> lab.env
```

এটি `subscribe.sh` নামে সেভ করুন:

```bash
#!/bin/bash
aws sns subscribe --topic-arn "$TOPIC_ARN" --protocol sqs --return-subscription-arn \
  --notification-endpoint "arn:aws:sqs:${AWS_REGION}:${ACCOUNT_ID}:$1" \
  --attributes "file://$2" --query SubscriptionArn
```

এটি `every-order.json` নামে সেভ করুন:

```json
{ "RawMessageDelivery": "true" }
```

এটি `express-only.json` নামে সেভ করুন:

```json
{ "RawMessageDelivery": "true", "FilterPolicy": "{\"shipping\": [\"express\"]}" }
```

এটি `publish.sh` নামে সেভ করুন:

```bash
#!/bin/bash
aws sns publish --topic-arn "$TOPIC_ARN" \
  --message "{\"orderId\": \"$1\", \"shipping\": \"$2\"}" \
  --message-attributes "{\"shipping\": {\"DataType\": \"String\", \"StringValue\": \"$2\"}}" \
  --query MessageId
```

Packing queue-কে সব order-এর জন্য subscribe করান:

```bash
chmod +x subscribe.sh publish.sh
./subscribe.sh dva-lab-packing every-order.json
```

Express queue-কে শুধু express order-এর জন্য subscribe করান:

```bash
./subscribe.sh dva-lab-express express-only.json
```

একটি order publish করুন:

```bash
./publish.sh o-lost express
```

Packing queue-তে সেটি খুঁজুন:

```bash
sleep 5
aws sqs receive-message --queue-url "$PACKING_URL" --wait-time-seconds 3 --query "Messages[].Body"
```

SNS message নিয়েছে, কিন্তু কিছুই পৌঁছায়নি, আর কেউ আপনাকে error-ও দেখায়নি। Queue-র **access policy** অনুমতি না দিলে সেটি topic-এর message ফিরিয়ে দেয়।

### ধাপ 3.2: Topic-কে অনুমতি দিন

```bash
for name in dva-lab-packing dva-lab-express; do
  cat > queue-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": { "Service": "sns.amazonaws.com" },
      "Action": "sqs:SendMessage",
      "Resource": "arn:aws:sqs:${AWS_REGION}:${ACCOUNT_ID}:${name}",
      "Condition": { "ArnEquals": { "aws:SourceArn": "${TOPIC_ARN}" } }
    }
  ]
}
EOF
  sed -e 's/"/\\"/g' queue-policy.json | tr -d '\n' \
    | sed -e 's/^/{"Policy": "/' -e 's/$/"}/' > queue-attributes.json
  aws sqs set-queue-attributes --attributes file://queue-attributes.json \
    --queue-url "https://sqs.${AWS_REGION}.amazonaws.com/${ACCOUNT_ID}/${name}"
done
```

`Condition` গুরুত্বপূর্ণ। এটি না থাকলে যেকোনো account-এর topic আপনার queue-তে message পাঠাতে পারত। `sed`-এর দুটি লাইন শুধু মোড়ক বানায়: API পুরো policy একটিমাত্র text হিসেবে চায়।

### ধাপ 3.3: আবার publish করুন

কয়েক সেকেন্ড অপেক্ষা করুন, তারপর একটি express order publish করুন:

```bash
sleep 10
./publish.sh o-2 express
```

একটি standard order publish করুন:

```bash
./publish.sh o-3 standard
```

দুটি queue-তে কয়টি message আছে, গুনুন:

```bash
sleep 5
for url in "$PACKING_URL" "$EXPRESS_URL"; do
  aws sqs get-queue-attributes --queue-url "$url" \
    --attribute-names ApproximateNumberOfMessages --query Attributes
done
```

Express queue পড়ুন:

```bash
aws sqs receive-message --queue-url "$EXPRESS_URL" --wait-time-seconds 3 --query "Messages[].Body"
```

Packing queue-তে 2টি আর express queue-তে 1টি message আছে। Filter default-এ message-এর **attribute** দেখে। Body দেখে filter করতে `FilterPolicyScope`-এ `MessageBody` দিন।

`RawMessageDelivery` queue-তে শুধু আপনার message রাখে। এটি না থাকলে body হয় SNS-এর একটি বড় JSON document, যার ভেতরে আপনার message থাকে text হিসেবে।

- [ ] দুটি queue-ই express order পেয়েছে
- [ ] Subscribe করা queue খালি থাকার দুটি কারণ জানেন: তার policy ও filter

## লেভেল 4: খারাপ message সামলাতে পারা worker

**লক্ষ্য:** Lambda দিয়ে order process করা, এবং একটি খারাপ message যেন বাকিগুলো আটকাতে না পারে।

### ধাপ 4.1: Function-গুলো লিখুন

Project-এ তিনটি function। সবগুলো এখনই লিখুন, যাতে একবারই build করতে হয়।

`pack` একসঙ্গে এক batch message সামলায়। `charge` একটি payment provider-এর ভূমিকা নেয়, আর চাইলে দুইভাবে ব্যর্থ হয়। `place_order` event publish করে, যা লেভেল 5-এ ব্যবহার করবেন।

::: python
এটি `pack.py` নামে সেভ করুন:

```python
import json


def pack(order):
    print(f"packed {order['orderId']} ({order['shipping']})")


def handler(event, context):
    failures = []
    for message in event["Records"]:
        try:
            pack(json.loads(message["body"]))
        except Exception as error:
            print(f"failed {message['messageId']}: {error!r}")
            failures.append({"itemIdentifier": message["messageId"]})
    return {"batchItemFailures": failures}
```

এটি `charge.py` নামে সেভ করুন:

```python
class CardDeclined(Exception):
    pass


class BankBusy(Exception):
    pass


def handler(event, context):
    order, attempt = event["order"], event["attempt"]
    if order.get("card") == "declined":
        raise CardDeclined("the bank refused the card")
    if order.get("card") == "busy" and attempt < 2:
        raise BankBusy(f"no answer on attempt {attempt + 1}")
    print(f"charged {order['totalCents']} cents for {order['orderId']}")
    return {"paymentId": f"pay-{order['orderId']}"}
```

Step Functions **exception class-এর নামকেই** error-এর নাম হিসেবে ব্যবহার করে।

এটি `place_order.py` নামে সেভ করুন:

```python
import json
import os

import boto3

events = boto3.client("events")


def handler(event, context):
    orders = event["orders"]
    reply = events.put_events(
        Entries=[
            {
                "EventBusName": os.environ["BUS"],
                "Source": "dva.shop",
                "DetailType": "OrderPlaced",
                "Detail": json.dumps(order),
            }
            for order in orders
        ]
    )
    failed = [order["orderId"] for order, entry in zip(orders, reply["Entries"]) if "ErrorCode" in entry]
    return {"sent": len(orders) - len(failed), "failed": failed}
```

এটি `build.sh` নামে সেভ করুন:

```bash
#!/bin/bash
set -e
rm -rf dist
mkdir dist
zip -q dist/code.zip *.py
for name in pack charge place_order; do
  cp dist/code.zip "dist/$name.zip"
done
```
:::

::: node
এটি `pack.mjs` নামে সেভ করুন:

```javascript
const pack = (order) => {
  if (!order.orderId) throw new Error("the order has no orderId");
  console.log(`packed ${order.orderId} (${order.shipping})`);
};

export const handler = async ({ Records }) => {
  const batchItemFailures = [];
  for (const { messageId, body } of Records) {
    try {
      pack(JSON.parse(body));
    } catch (error) {
      console.log(`failed ${messageId}: ${error.message}`);
      batchItemFailures.push({ itemIdentifier: messageId });
    }
  }
  return { batchItemFailures };
};
```

এটি `charge.mjs` নামে সেভ করুন:

```javascript
class PaymentError extends Error {
  constructor(name, message) {
    super(message);
    this.name = name;
  }
}

export const handler = async ({ order, attempt }) => {
  if (order.card === "declined") throw new PaymentError("CardDeclined", "the bank refused the card");
  if (order.card === "busy" && attempt < 2) {
    throw new PaymentError("BankBusy", `no answer on attempt ${attempt + 1}`);
  }
  console.log(`charged ${order.totalCents} cents for ${order.orderId}`);
  return { paymentId: `pay-${order.orderId}` };
};
```

Step Functions error-এর `name` ব্যবহার করে। সাধারণ `Error`-এর নাম সবসময় `Error`-ই হতো, তাই নামটি নিজে বসান।

এটি `place_order.mjs` নামে সেভ করুন:

```javascript
import { EventBridgeClient, PutEventsCommand } from "@aws-sdk/client-eventbridge";

const events = new EventBridgeClient();

export const handler = async ({ orders }) => {
  const { Entries } = await events.send(
    new PutEventsCommand({
      Entries: orders.map((order) => ({
        EventBusName: process.env.BUS,
        Source: "dva.shop",
        DetailType: "OrderPlaced",
        Detail: JSON.stringify(order),
      })),
    }),
  );
  const failed = orders.filter((_, i) => Entries[i].ErrorCode).map(({ orderId }) => orderId);
  return { sent: orders.length - failed.length, failed };
};
```

এটি `build.sh` নামে সেভ করুন:

```bash
#!/bin/bash
set -e
rm -rf dist
mkdir dist
zip -q dist/code.zip *.mjs
for name in pack charge place_order; do
  cp dist/code.zip "dist/$name.zip"
done
```
:::

::: rust
এটি `Cargo.toml` নামে সেভ করুন:

```toml
[package]
name = "dva-messaging-lab"
version = "0.1.0"
edition = "2024"

[dependencies]
aws-config = "1"
aws-sdk-eventbridge = "1"
lambda_runtime = "1"
serde = { version = "1", features = ["derive"] }
serde_json = "1"
tokio = { version = "1", features = ["macros"] }
```

এটি `src/bin/pack.rs` নামে সেভ করুন:

```rust
use lambda_runtime::{Error, LambdaEvent, run, service_fn};
use serde::Deserialize;
use serde_json::{Value, json};

#[derive(Deserialize)]
struct Batch {
    #[serde(rename = "Records")]
    records: Vec<Message>,
}

#[derive(Deserialize)]
#[serde(rename_all = "camelCase")]
struct Message {
    message_id: String,
    body: String,
}

#[derive(Deserialize)]
#[serde(rename_all = "camelCase")]
struct Order {
    order_id: String,
    shipping: String,
}

fn pack(body: &str) -> Result<(), Error> {
    let order: Order = serde_json::from_str(body)?;
    println!("packed {} ({})", order.order_id, order.shipping);
    Ok(())
}

async fn handler(event: LambdaEvent<Batch>) -> Result<Value, Error> {
    let mut failures = Vec::new();
    for message in event.payload.records {
        if let Err(error) = pack(&message.body) {
            println!("failed {}: {error}", message.message_id);
            failures.push(json!({ "itemIdentifier": message.message_id }));
        }
    }
    Ok(json!({ "batchItemFailures": failures }))
}

#[tokio::main]
async fn main() -> Result<(), Error> {
    run(service_fn(handler)).await
}
```

এটি `src/bin/charge.rs` নামে সেভ করুন:

```rust
use lambda_runtime::{Diagnostic, Error, LambdaEvent, run, service_fn};
use serde::Deserialize;
use serde_json::{Value, json};

#[derive(Deserialize)]
struct Request {
    order: Order,
    attempt: u32,
}

#[derive(Deserialize)]
#[serde(rename_all = "camelCase")]
struct Order {
    order_id: String,
    total_cents: u64,
    card: Option<String>,
}

fn failure(name: &str, message: String) -> Diagnostic {
    Diagnostic { error_type: name.into(), error_message: message }
}

async fn handler(event: LambdaEvent<Request>) -> Result<Value, Diagnostic> {
    let Request { order, attempt } = event.payload;
    match order.card.as_deref() {
        Some("declined") => Err(failure("CardDeclined", "the bank refused the card".into())),
        Some("busy") if attempt < 2 => {
            Err(failure("BankBusy", format!("no answer on attempt {}", attempt + 1)))
        }
        _ => {
            println!("charged {} cents for {}", order.total_cents, order.order_id);
            Ok(json!({ "paymentId": format!("pay-{}", order.order_id) }))
        }
    }
}

#[tokio::main]
async fn main() -> Result<(), Error> {
    run(service_fn(handler)).await
}
```

Step Functions `Diagnostic`-এর `error_type`-কে error-এর নাম হিসেবে ব্যবহার করে।

এটি `src/bin/place_order.rs` নামে সেভ করুন:

```rust
use aws_config::BehaviorVersion;
use aws_sdk_eventbridge::{Client, error::DisplayErrorContext, types::PutEventsRequestEntry};
use lambda_runtime::{Error, LambdaEvent, run, service_fn};
use serde::Deserialize;
use serde_json::{Value, json};

#[derive(Deserialize)]
struct Request {
    orders: Vec<Value>,
}

async fn handler(client: &Client, event: LambdaEvent<Request>) -> Result<Value, Error> {
    let (orders, bus) = (event.payload.orders, std::env::var("BUS")?);
    let entries = orders.iter().map(|order| {
        PutEventsRequestEntry::builder()
            .event_bus_name(&bus)
            .source("dva.shop")
            .detail_type("OrderPlaced")
            .detail(order.to_string())
            .build()
    });
    let reply = client
        .put_events()
        .set_entries(Some(entries.collect()))
        .send()
        .await
        .map_err(|error| DisplayErrorContext(error).to_string())?;
    let failed: Vec<&Value> = orders
        .iter()
        .zip(reply.entries())
        .filter(|(_, entry)| entry.error_code().is_some())
        .map(|(order, _)| &order["orderId"])
        .collect();
    Ok(json!({ "sent": orders.len() - failed.len(), "failed": failed }))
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

প্রথম build-এ কয়েক মিনিট লাগে, পরেরগুলো দ্রুত হয়।
:::

### ধাপ 4.2: `pack` function তৈরি করুন

এটি `create-role.sh` নামে সেভ করুন:

```bash
#!/bin/bash
set -e
role="dva-lab-$1-role"
cat > trust.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": { "Service": "$2.amazonaws.com" },
      "Action": "sts:AssumeRole"
    }
  ]
}
EOF
aws iam create-role --role-name "$role" \
  --assume-role-policy-document file://trust.json --query Role.Arn
if [ "$2" = lambda ]; then
  aws iam attach-role-policy --role-name "$role" \
    --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
fi
if [ -n "$3" ]; then
  aws iam put-role-policy --role-name "$role" --policy-name lab --policy-document "file://$3"
fi
```

এটি `create-fn.sh` নামে সেভ করুন:

```bash
#!/bin/bash
set -e
name="dva-lab-${1//_/-}"
aws lambda create-function --function-name "$name" \
  --runtime "$RUNTIME" --architectures arm64 --handler "$1.handler" \
  --role "arn:aws:iam::${ACCOUNT_ID}:role/$name-role" \
  --zip-file "fileb://dist/$1.zip" --timeout 10 --memory-size 256 \
  --environment "Variables={BUS=dva-lab-shop}" --query FunctionName
aws lambda wait function-active-v2 --function-name "$name"
```

Packing queue-এর জন্য একটি policy লিখুন:

```bash
cat > pack-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["sqs:ReceiveMessage", "sqs:DeleteMessage", "sqs:GetQueueAttributes"],
      "Resource": "arn:aws:sqs:${AWS_REGION}:${ACCOUNT_ID}:dva-lab-packing"
    }
  ]
}
EOF
```

Code package করুন:

```bash
chmod +x build.sh create-role.sh create-fn.sh
./build.sh
```

Role তৈরি করুন:

```bash
./create-role.sh pack lambda pack-policy.json
```

নতুন role ready হওয়ার জন্য একটু অপেক্ষা করে function তৈরি করুন:

```bash
sleep 10
./create-fn.sh pack
```

Lambda function-এর role ব্যবহার করে **আপনার হয়ে** queue পড়ে। তাই আপনার code কখনো message নেয় বা মোছে না, তবু role-এর সেই অনুমতি লাগে।

### ধাপ 4.3: একটি dead-letter queue যোগ করে function যুক্ত করুন

Dead-letter queue তৈরি করুন, আর এর address `lab.env`-এ রাখুন:

```bash
export DLQ_URL=$(aws sqs create-queue --queue-name dva-lab-packing-dlq \
  --attributes MessageRetentionPeriod=1209600 --query QueueUrl --output text)
echo "export DLQ_URL=$DLQ_URL" >> lab.env
```

Packing queue-এর নতুন settings লিখুন:

```bash
cat > redrive.json <<EOF
{
  "VisibilityTimeout": "60",
  "RedrivePolicy": "{\"deadLetterTargetArn\": \"arn:aws:sqs:${AWS_REGION}:${ACCOUNT_ID}:dva-lab-packing-dlq\", \"maxReceiveCount\": \"2\"}"
}
EOF
```

সেগুলো বসান:

```bash
aws sqs set-queue-attributes --queue-url "$PACKING_URL" --attributes file://redrive.json
```

Queue-টিকে function-এর সঙ্গে যুক্ত করুন:

```bash
aws lambda create-event-source-mapping --function-name dva-lab-pack \
  --event-source-arn "arn:aws:sqs:${AWS_REGION}:${ACCOUNT_ID}:dva-lab-packing" \
  --batch-size 10 --function-response-types ReportBatchItemFailures \
  --scaling-config MaximumConcurrency=2 --query UUID
```

- **60 সেকেন্ডের visibility timeout:** AWS function-এর timeout-এর অন্তত **ছয় গুণ** রাখতে বলে, যা এখানে 10 সেকেন্ড।
- **`maxReceiveCount` 2** রাখলে ফল দ্রুত দেখা যায়। আসল system-এ AWS অন্তত 5 রাখতে বলে।
- Dead-letter queue-তে **14 দিনের retention**। Standard queue-র message সরে গেলেও তার আসল তারিখ থাকে, তাই dead-letter queue-কে প্রথম queue-র চেয়ে বেশি দিন message রাখতে হয়।
- **`MaximumConcurrency`** ঠিক করে এই queue function-এর কয়টি copy ব্যবহার করতে পারবে। যেমন এটি একটি ধীর database-কে বাঁচায়।

### ধাপ 4.4: ভালো ও খারাপ message একসঙ্গে পাঠান

এটি `batch.json` নামে সেভ করুন:

```json
[
  { "Id": "a", "MessageBody": "{\"orderId\": \"o-4\", \"shipping\": \"standard\"}" },
  { "Id": "b", "MessageBody": "{\"note\": \"this is not an order\"}" },
  { "Id": "c", "MessageBody": "{\"orderId\": \"o-5\", \"shipping\": \"express\"}" }
]
```

সংযোগ চালু হতে 30 সেকেন্ড সময় দিন, তারপর batch-টি পাঠান:

```bash
sleep 30
aws sqs send-message-batch --queue-url "$PACKING_URL" --entries file://batch.json \
  --query "[length(Successful), Failed]"
```

Retry-র জন্য 3 মিনিট অপেক্ষা করুন, তারপর log পড়ুন:

```bash
sleep 180
aws logs tail /aws/lambda/dva-lab-pack --since 10m --format short | grep -E "packed|failed"
```

Dead-letter queue-তে কী আছে, দেখুন:

```bash
aws sqs receive-message --queue-url "$DLQ_URL" --visibility-timeout 5 --wait-time-seconds 3 \
  --query "Messages[].Body"
```

প্রতিটি ভালো order একবার প্যাক হয়েছে, লেভেল 3 থেকে অপেক্ষায় থাকা `o-2` ও `o-3`-সহ। খারাপ message **দুবার** ব্যর্থ হয়ে dead-letter queue-তে গেছে।

এবার `batchItemFailures` ছাড়া কী হতো ভাবুন। Function error দিলে **পুরো batch** ফিরে আসত, আর ভালো order আবার প্যাক হতো। Error লুকিয়ে ফেললে Lambda খারাপ message মুছে দিত, আপনি জানতেও পারতেন না।

### ধাপ 4.5: ঠিক করার পরে ফেরত পাঠান

ব্যর্থতার কারণ ঠিক করার পরে message-গুলো যে queue থেকে এসেছিল সেখানে ফেরত পাঠাতে পারেন। একে বলে **redrive**:

```bash
sleep 6
aws sqs start-message-move-task \
  --source-arn "arn:aws:sqs:${AWS_REGION}:${ACCOUNT_ID}:dva-lab-packing-dlq"
```

3 মিনিট অপেক্ষা করুন, তারপর log-এ ব্যর্থতাগুলো গুনুন:

```bash
sleep 180
aws logs tail /aws/lambda/dva-lab-pack --since 20m --format short | grep -c "failed"
```

Dead-letter queue খালি করুন:

```bash
aws sqs purge-queue --queue-url "$DLQ_URL"
```

আমরা কিছু ঠিক করিনি, তাই message আরও দুবার ব্যর্থ হয়, log-এ মোট 4টি ব্যর্থতা দেখা যায়, আর সেটি dead-letter queue-তে ফিরে যায়।

- [ ] ভালো order প্যাক হয়েছে, শুধু খারাপ message সরেছে
- [ ] খালি `batchItemFailures` তালিকার মানে বলতে পারেন

> **পরীক্ষার জন্য:** খালি তালিকা মানে **সবকিছু** সফল। FIFO queue-তে প্রথম ব্যর্থতাতেই থামুন, এবং সেটি ও তার পরের সব message ফেরত দিন, নইলে ক্রম নষ্ট হয়।

## লেভেল 5: বিষয়বস্তু দেখে event পাঠান

**লক্ষ্য:** কে শুনছে না জেনেই জানানো যে একটি order এসেছে।

SNS subscriber-দের একটি তালিকায় পাঠায়। **EventBridge** প্রতিটি event-এর ভেতরে দেখে, আর যে যে rule মেলে সবগুলোতে পাঠায়। এটি AWS service ও partner-দের event-ও নেয়।

> **দুই ধরনের bus:** 2026 সালের সেপ্টেম্বর থেকে EventBridge-এ একটি নতুন custom event bus-ও আছে, যেখানে rule-এর বদলে subscriber থাকে। `aws events` command পুরোনো ধরনটি তৈরি করে, console এখন যাকে **classic** বলে। এটি আগের মতোই কাজ করে, আর rule ও target এতেই থাকে।

### ধাপ 5.1: একটি bus ও একটি rule তৈরি করুন

এটি `order-pattern.json` নামে সেভ করুন:

```json
{
  "source": ["dva.shop"],
  "detail-type": ["OrderPlaced"],
  "detail": { "totalCents": [{ "numeric": [">", 0] }] }
}
```

এটি `sample-event.json` নামে সেভ করুন:

```json
{
  "id": "1",
  "account": "123456789012",
  "region": "ap-southeast-1",
  "time": "2026-01-01T00:00:00Z",
  "resources": [],
  "source": "dva.shop",
  "detail-type": "OrderPlaced",
  "detail": { "orderId": "o-6", "totalCents": 0 }
}
```

Bus তৈরি করুন:

```bash
aws events create-event-bus --name dva-lab-shop --query EventBusArn
```

Rule তৈরি করুন:

```bash
aws events put-rule --name dva-lab-orders --event-bus-name dva-lab-shop \
  --event-pattern file://order-pattern.json --query RuleArn
```

নমুনা event দিয়ে pattern-টি পরীক্ষা করুন:

```bash
aws events test-event-pattern --event-pattern file://order-pattern.json \
  --event file://sample-event.json
```

Test-এর উত্তর `false`, কারণ total 0। Pattern আগে এভাবে পরীক্ষা করুন: কোনো rule-এ না মিললে event স্রেফ হারিয়ে যায়।

Pattern-এ শুধু আপনার দরকারি field থাকে। মান সবসময় একটি তালিকায় থাকে, যার অর্থ "এগুলোর যেকোনোটি", আর আলাদা field-গুলোর **সবকটি** মিলতে হয়।

### ধাপ 5.2: একটি target যোগ করুন

আপাতত একটি queue প্রতিটি event-এর কপি রাখবে, যাতে আপনি একটি দেখতে পারেন:

Queue তৈরি করুন, আর এর address `lab.env`-এ রাখুন:

```bash
export AUDIT_URL=$(aws sqs create-queue --queue-name dva-lab-audit --query QueueUrl --output text)
echo "export AUDIT_URL=$AUDIT_URL" >> lab.env
```

শুধু এই rule-কে message পাঠাতে দেয়, এমন একটি policy লিখুন:

```bash
cat > audit-attributes.json <<EOF
{
  "Policy": "{\"Version\": \"2012-10-17\", \"Statement\": [{\"Effect\": \"Allow\", \"Principal\": {\"Service\": \"events.amazonaws.com\"}, \"Action\": \"sqs:SendMessage\", \"Resource\": \"arn:aws:sqs:${AWS_REGION}:${ACCOUNT_ID}:dva-lab-audit\", \"Condition\": {\"ArnEquals\": {\"aws:SourceArn\": \"arn:aws:events:${AWS_REGION}:${ACCOUNT_ID}:rule/dva-lab-shop/dva-lab-orders\"}}}]}"
}
EOF
```

সেটি queue-তে বসান:

```bash
aws sqs set-queue-attributes --queue-url "$AUDIT_URL" --attributes file://audit-attributes.json
```

Rule-এ target হিসেবে queue-টি যোগ করুন:

```bash
aws events put-targets --rule dva-lab-orders --event-bus-name dva-lab-shop \
  --targets "Id=audit,Arn=arn:aws:sqs:${AWS_REGION}:${ACCOUNT_ID}:dva-lab-audit" \
  --query FailedEntryCount
```

### ধাপ 5.3: Code থেকে publish করুন

শুধু এই bus-এ event পাঠানোর permission দিয়ে একটি policy লিখুন:

```bash
cat > place-order-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "events:PutEvents",
      "Resource": "arn:aws:events:${AWS_REGION}:${ACCOUNT_ID}:event-bus/dva-lab-shop"
    }
  ]
}
EOF
```

Role তৈরি করুন:

```bash
./create-role.sh place-order lambda place-order-policy.json
```

নতুন role ready হওয়ার জন্য একটু অপেক্ষা করে function তৈরি করুন:

```bash
sleep 10
./create-fn.sh place_order
```

এটি `call.sh` নামে সেভ করুন:

```bash
#!/bin/bash
aws lambda invoke --function-name "dva-lab-$1" --payload "$2" \
  --cli-binary-format raw-in-base64-out reply.json > /dev/null && cat reply.json && echo
```

দুটি order দিন, যার একটির total 0:

```bash
chmod +x call.sh
./call.sh place-order '{"orders": [
  {"orderId": "o-7", "totalCents": 4500, "shipping": "standard"},
  {"orderId": "o-8", "totalCents": 0, "shipping": "standard"}
]}'
```

Queue-তে কী আছে, দেখুন:

```bash
sleep 5
aws sqs receive-message --queue-url "$AUDIT_URL" --wait-time-seconds 3 \
  --max-number-of-messages 10 --query "Messages[].Body" --output text
```

দুটি event-ই পাঠানো হয়েছে, কিন্তু queue-তে পৌঁছেছে শুধু `o-7`। EventBridge order-টিকে একটি **খামে** ভরেছে, যাতে `source`, `detail-type`, `time` ইত্যাদি আছে, আর আপনার data আছে `detail`-এ।

Code আবার দেখুন। **কিছু entry ব্যর্থ হলেও** `PutEvents` **200** ফেরত দিতে পারে, তাই function প্রতিটি entry-তে `ErrorCode` খোঁজে। Entry-গুলো যে ক্রমে পাঠিয়েছেন সেই ক্রমেই ফেরে। একটি request-এ সর্বোচ্চ 10টি থাকে।

### ধাপ 5.4: একটি stream, যার data কয়েকটি system পড়ে

কাজ শেষে queue message মুছে ফেলে। **Kinesis data stream** প্রতিটি record রেখে দেয়, default-এ 24 ঘণ্টা, তাই অনেক system একই data পড়তে পারে, আবারও পড়তে পারে। একটি তৈরি করুন, তিনটি click লিখুন, দুবার পড়ুন, আর মুছে ফেলুন:

```bash
aws kinesis create-stream --stream-name dva-lab-clicks --shard-count 1 \
  --stream-mode-details StreamMode=PROVISIONED
aws kinesis wait stream-exists --stream-name dva-lab-clicks
for page in home mug cart; do
  aws kinesis put-record --stream-name dva-lab-clicks --partition-key ana \
    --data "$page" --cli-binary-format raw-in-base64-out --query ShardId
done
sleep 3
for reader in one two; do
  ITERATOR=$(aws kinesis get-shard-iterator --stream-name dva-lab-clicks \
    --shard-id shardId-000000000000 --shard-iterator-type TRIM_HORIZON \
    --query ShardIterator --output text)
  echo "Reader $reader:"
  aws kinesis get-records --shard-iterator "$ITERATOR" \
    --query "Records[].[PartitionKey, Data]" --output text
done
aws kinesis delete-stream --stream-name dva-lab-clicks
```

দুজন পাঠকই তিনটি click একই ক্রমে দেখে। পড়লে কিছুই মোছে না। Data অদ্ভুত দেখায়, কারণ CLI তা Base64-এ দেখায়।

- একটি stream তৈরি হয় **shard** দিয়ে। প্রতিটি shard সেকেন্ডে সর্বোচ্চ 1 MB বা 1,000 record নেয়, আর সর্বোচ্চ 2 MB দেয়।
- **Partition key** ঠিক করে কোন shard। একই key-র record ক্রম মেনে থাকে। একটি key খুব ব্যস্ত হলে অন্যগুলো বসে থাকলেও তার shard throttle হয়।
- সব পাঠক ওই 2 MB ভাগ করে নেয়। **Enhanced fan-out** দিলে প্রতিটি পাঠক প্রতি shard-এ নিজের আলাদা 2 MB পায়।

| আপনার দরকার | বেছে নিন |
| --- | --- |
| প্রতিটি কাজ একবার, যেকোনো worker করবে | SQS |
| একই message একসঙ্গে কয়েকটি system-এর জন্য | SNS |
| ভেতরের তথ্য দেখে পাঠানো, বা AWS service-এর event | EventBridge |
| ক্রম মেনে অনেক data, কয়েকজন পাঠক, আবার পড়া | Kinesis Data Streams |
| Code ছাড়াই S3 বা data warehouse-এ data পৌঁছানো | Amazon Data Firehose |

- [ ] শুধু মিলে যাওয়া event পৌঁছেছে
- [ ] দুজন পাঠক stream-এ একই record দেখেছে
- [ ] 200 পাওয়ার পরেও `PutEvents` কেন যাচাই করতে হয়, জানেন

> **পরীক্ষার জন্য:** EventBridge একটি target-এ **24 ঘণ্টা** পর্যন্ত আবার চেষ্টা করে, তারপর target-এর dead-letter queue না থাকলে event ফেলে দেয়। Bug ঠিক করার পরে পুরোনো event আবার চালাতে **archive** ও **replay** ব্যবহার করুন।

## লেভেল 6: Retry-সহ একটি workflow

**লক্ষ্য:** কয়েক ধাপে card থেকে টাকা নেওয়া, retry-সহ, আর ব্যর্থ হলে গোছানোভাবে শেষ করা।

এটি একটি function-এও লেখা যেত, কিন্তু তখন code-কেই অপেক্ষা করতে, চেষ্টা গুনতে ও কতদূর এগিয়েছে মনে রাখতে হতো। **Step Functions** এই কাজগুলো আপনার হয়ে করে।

```flow
**ReadOrder:** order মনে রাখা
**IsLarge:** total কি 50,000 cent বা তার বেশি?
হ্যাঁ: **AskForApproval**, একজন মানুষের জন্য অপেক্ষা | না: এগিয়ে যাওয়া
**ChargeCard:** bank ব্যস্ত থাকলে আবার চেষ্টা
টাকা পাওয়া গেছে: SNS topic-এ **AnnouncePayment** | প্রত্যাখ্যাত: **Cancelled**
```

### ধাপ 6.1: Workflow-টির বর্ণনা দিন

এটি `order.asl.json` নামে সেভ করুন:

```json
{
  "Comment": "DVA lab - approve and charge an order",
  "QueryLanguage": "JSONata",
  "StartAt": "ReadOrder",
  "States": {
    "ReadOrder": {
      "Type": "Pass",
      "Assign": { "order": "{% $states.input.detail %}" },
      "Next": "IsLarge"
    },
    "IsLarge": {
      "Type": "Choice",
      "Choices": [
        { "Condition": "{% $order.totalCents >= 50000 %}", "Next": "AskForApproval" }
      ],
      "Default": "ChargeCard"
    },
    "AskForApproval": {
      "Type": "Task",
      "Resource": "arn:aws:states:::sqs:sendMessage.waitForTaskToken",
      "Arguments": {
        "QueueUrl": "${ApprovalQueueUrl}",
        "MessageBody": {
          "orderId": "{% $order.orderId %}",
          "totalCents": "{% $order.totalCents %}",
          "token": "{% $states.context.Task.Token %}"
        }
      },
      "TimeoutSeconds": 3600,
      "Catch": [
        {
          "ErrorEquals": ["States.ALL"],
          "Assign": { "reason": "{% $states.errorOutput.Error %}" },
          "Next": "Cancelled"
        }
      ],
      "Next": "ChargeCard"
    },
    "ChargeCard": {
      "Type": "Task",
      "Resource": "arn:aws:states:::lambda:invoke",
      "Arguments": {
        "FunctionName": "${ChargeFunctionArn}",
        "Payload": {
          "order": "{% $order %}",
          "attempt": "{% $states.context.State.RetryCount %}"
        }
      },
      "Assign": { "paymentId": "{% $states.result.Payload.paymentId %}" },
      "Retry": [
        {
          "ErrorEquals": [
            "BankBusy",
            "Lambda.ServiceException",
            "Lambda.AWSLambdaException",
            "Lambda.SdkClientException",
            "Lambda.TooManyRequestsException"
          ],
          "IntervalSeconds": 1,
          "BackoffRate": 2,
          "MaxAttempts": 3,
          "JitterStrategy": "FULL"
        }
      ],
      "Catch": [
        {
          "ErrorEquals": ["States.ALL"],
          "Assign": { "reason": "{% $states.errorOutput.Error %}" },
          "Next": "Cancelled"
        }
      ],
      "Next": "AnnouncePayment"
    },
    "AnnouncePayment": {
      "Type": "Task",
      "Resource": "arn:aws:states:::sns:publish",
      "Arguments": {
        "TopicArn": "${TopicArn}",
        "Message": "{% $string($order) %}",
        "MessageAttributes": {
          "shipping": { "DataType": "String", "StringValue": "{% $order.shipping %}" }
        }
      },
      "Output": { "orderId": "{% $order.orderId %}", "paymentId": "{% $paymentId %}" },
      "End": true
    },
    "Cancelled": {
      "Type": "Fail",
      "Error": "OrderCancelled",
      "Cause": "{% $reason %}"
    }
  }
}
```

- **`{% … %}`**-এর ভেতরে থাকে একটি **JSONata** expression। `$states.input` হলো state যা পেয়েছে, আর `$states.result` হলো task যা ফেরত দিয়েছে। পুরোনো workflow-এ এর বদলে JSONPath থাকে, `InputPath` ও `ResultPath`-এর মতো field-সহ।
- **`Assign`** একটি মান পরের সব state-এর জন্য রেখে দেয়।
- **`Retry`** আগে আসে। এখানে এটি বড়জোর প্রায় 1, 2 ও তারপর 4 সেকেন্ড অপেক্ষা করে। `JitterStrategy` সেই সীমার মধ্যে এলোমেলো একটি সময় বেছে নেয়, যাতে অনেক workflow একই মুহূর্তে আবার চেষ্টা না করে।
- **`Catch`** চলে যখন কোনো retry মেলে না, বা সব retry শেষ। `CardDeclined`-এ আমরা কখনো retry করি না, কারণ উত্তর বদলাবে না।
- **দুটি task-এ কোনো code লাগে না।** Step Functions নিজেই SQS-এ পাঠায় ও SNS-এ publish করে।
- `${…}` দিয়ে চিহ্নিত তিনটি মান আপনি এর পরেই বসাবেন। এগুলো ভাষাটির অংশ নয়।

### ধাপ 6.2: তৈরি করুন

অনুমোদনের জন্য একটি queue তৈরি করুন, আর এর address `lab.env`-এ রাখুন:

```bash
export APPROVAL_URL=$(aws sqs create-queue --queue-name dva-lab-approvals \
  --query QueueUrl --output text)
echo "export APPROVAL_URL=$APPROVAL_URL" >> lab.env
```

`charge` function-এর role তৈরি করুন:

```bash
./create-role.sh charge lambda
```

Workflow-র জন্য একটি policy লিখুন:

```bash
cat > workflow-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    { "Effect": "Allow", "Action": "lambda:InvokeFunction", "Resource": "arn:aws:lambda:${AWS_REGION}:${ACCOUNT_ID}:function:dva-lab-charge" },
    { "Effect": "Allow", "Action": "sqs:SendMessage", "Resource": "arn:aws:sqs:${AWS_REGION}:${ACCOUNT_ID}:dva-lab-approvals" },
    { "Effect": "Allow", "Action": "sns:Publish", "Resource": "${TOPIC_ARN}" }
  ]
}
EOF
```

Workflow-র role তৈরি করুন:

```bash
./create-role.sh workflow states workflow-policy.json
```

Role ready হওয়ার জন্য একটু অপেক্ষা করে `charge` function তৈরি করুন:

```bash
sleep 10
./create-fn.sh charge
```

Definition-এ তিনটি মান বসান:

```bash
sed -e "s|\${ApprovalQueueUrl}|$APPROVAL_URL|" -e "s|\${TopicArn}|$TOPIC_ARN|" \
  -e "s|\${ChargeFunctionArn}|arn:aws:lambda:${AWS_REGION}:${ACCOUNT_ID}:function:dva-lab-charge|" \
  order.asl.json > filled.asl.json
```

State machine তৈরি করুন, আর এর ARN `lab.env`-এ রাখুন:

```bash
export MACHINE_ARN=$(aws stepfunctions create-state-machine --name dva-lab-order \
  --type STANDARD --definition file://filled.asl.json \
  --role-arn "arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-workflow-role" \
  --query stateMachineArn --output text)
echo "export MACHINE_ARN=$MACHINE_ARN" >> lab.env
echo "$MACHINE_ARN"
```

State machine-এর type পরে বদলানো যায় না। এখানে **Standard** মানানসই, কারণ এটি card থেকে টাকা নেয় ও মানুষের জন্য অপেক্ষা করে।

| | Standard | Express |
| --- | --- | --- |
| সর্বোচ্চ সময় | 1 বছর | 5 মিনিট |
| প্রতিটি ধাপ চলে | ঠিক একবার, আপনার retry বাদে | Asynchronous হলে অন্তত একবার, synchronous হলে সর্বোচ্চ একবার |
| Callback-এর জন্য অপেক্ষা | পারে | পারে না |
| কীসের জন্য খরচ | State transition | Run, সময় ও memory |

### ধাপ 6.3: তিনটি order চালান

এটি `run.sh` নামে সেভ করুন:

```bash
#!/bin/bash
arn=$(aws stepfunctions start-execution --state-machine-arn "$MACHINE_ARN" \
  --input "{\"detail\": $1}" --query executionArn --output text)
echo "$arn" > last-run.txt
for _ in 1 2 3 4 5 6 7 8 9 10; do
  sleep 3
  status=$(aws stepfunctions describe-execution --execution-arn "$arn" --query status --output text)
  [ "$status" = RUNNING ] || break
done
aws stepfunctions describe-execution --execution-arn "$arn" \
  --query "[status, output, error, cause]"
```

একটি সাধারণ order:

```bash
chmod +x run.sh
./run.sh '{"orderId": "o-10", "totalCents": 4500, "shipping": "express"}'
```

এমন একটি order, যার card প্রত্যাখ্যাত হয়:

```bash
./run.sh '{"orderId": "o-11", "totalCents": 4500, "shipping": "standard", "card": "declined"}'
```

Card service ব্যস্ত থাকা অবস্থায় একটি order:

```bash
./run.sh '{"orderId": "o-12", "totalCents": 4500, "shipping": "standard", "card": "busy"}'
```

শেষ run-এর ভেতরে কী ঘটেছে, দেখুন:

```bash
aws stepfunctions get-execution-history --execution-arn "$(cat last-run.txt)" \
  --query "events[?ends_with(type, 'Failed') || ends_with(type, 'Succeeded')].type"
```

- `o-10` সফল হয় এবং payment ID ফেরত দেয়।
- `o-11` শেষ হয় `FAILED` হয়ে, কারণ `CardDeclined`। Workflow আপনার পরিকল্পনামতোই শেষ হয়েছে।
- `o-12`-ও সফল হয়। এর history-তে সফল task-এর আগে দুটি ব্যর্থ task দেখা যায়।

Console-এ state machine খুলে একটি run বেছে নিন। Graph-এ দেখা যায় কোন পথে গেছে, প্রতিটি ধাপের input ও output-সহ।

> **Retry দুবার টাকা কাটতে পারে।** Bank টাকা নিয়েছে কিন্তু উত্তর হারিয়ে গেছে, এমন হলে retry আবার চাইবে। আমাদের payment ID আসে order ID থেকে, তাই আসল provider এটিকে **idempotency key** হিসেবে ব্যবহার করে দ্বিতীয়বার টাকা কাটা ফিরিয়ে দিতে পারে।

- [ ] তিনটি run-ই বর্ণনামতো শেষ হয়েছে
- [ ] কখন `Retry` আর কখন `Catch`, বলতে পারেন

## লেভেল 7: মানুষের জন্য অপেক্ষা

**লক্ষ্য:** কেউ বড় order অনুমোদন না করা পর্যন্ত workflow থামিয়ে রাখা।

### ধাপ 7.1: একটি বড় order শুরু করুন

Workflow শুরু করুন:

```bash
aws stepfunctions start-execution --state-machine-arn "$MACHINE_ARN" \
  --input '{"detail": {"orderId": "o-13", "totalCents": 90000, "shipping": "express"}}' \
  --query executionArn --output text > last-run.txt
```

এর status দেখুন:

```bash
sleep 5
aws stepfunctions describe-execution --execution-arn "$(cat last-run.txt)" --query status
```

এটি `RUNNING`, অথচ কোনো computing time ব্যবহার করছে না। Workflow একটি **task token**-সহ message পাঠিয়েছে, আর এখন কেউ সেই token ফেরত দেবে বলে অপেক্ষা করছে, আমাদের ক্ষেত্রে এক ঘণ্টা।

### ধাপ 7.2: সিদ্ধান্ত নিন

এটি `decide.sh` নামে সেভ করুন:

```bash
#!/bin/bash
reply=$(aws sqs receive-message --queue-url "$APPROVAL_URL" --wait-time-seconds 10 \
  --query "Messages[0].[ReceiptHandle, Body]" --output text)
handle=$(echo "$reply" | cut -f1)
body=$(echo "$reply" | cut -f2)
token=$(echo "$body" | sed -E 's/.*"token": ?"([^"]+)".*/\1/')
echo "$body" | sed -E 's/"token": ?"[^"]+"/"token": "(hidden)"/'
if [ "$1" = approve ]; then
  aws stepfunctions send-task-success --task-token "$token" --task-output '{"approved": true}'
else
  aws stepfunctions send-task-failure --task-token "$token" --error Rejected --cause "Refused by a person"
fi
aws sqs delete-message --queue-url "$APPROVAL_URL" --receipt-handle "$handle"
```

Order-টি অনুমোদন করুন:

```bash
chmod +x decide.sh
./decide.sh approve
```

Run কীভাবে শেষ হলো, দেখুন:

```bash
sleep 5
aws stepfunctions describe-execution --execution-arn "$(cat last-run.txt)" --query "[status, output]"
```

আরেকটি বড় order শুরু করুন:

```bash
aws stepfunctions start-execution --state-machine-arn "$MACHINE_ARN" \
  --input '{"detail": {"orderId": "o-14", "totalCents": 90000, "shipping": "express"}}' \
  --query executionArn --output text > last-run.txt
```

এটি প্রত্যাখ্যান করুন:

```bash
./decide.sh reject
```

এটি কীভাবে শেষ হলো, দেখুন:

```bash
sleep 5
aws stepfunctions describe-execution --execution-arn "$(cat last-run.txt)" --query "[status, error, cause]"
```

প্রথম order-এর টাকা অনুমোদনের পরে কাটা হয়। দ্বিতীয়টি বাতিল হয়, কারণ `Rejected`। কেউ উত্তর না দিলে task শেষ হয় `States.Timeout` দিয়ে, আর একই `Catch` order বাতিল করে।

আসল system-এ message থেকে একটি email বা দুটি বোতামসহ একটি page তৈরি হতো। Token-কে password-এর মতো সামলান, কারণ যার কাছে এটি আছে এবং Step Functions call করার অনুমতি আছে, সে-ই উত্তর দিতে পারে।

- [ ] একটি order অনুমোদিত আর একটি প্রত্যাখ্যাত হয়েছে
- [ ] Task-এ timeout কেন আছে, জানেন

> **পরীক্ষার জন্য:** "wait for human approval" বা "wait for an external system" মানে **Standard** workflow-এ `.waitForTaskToken`। `.sync` একটি AWS job শেষ হওয়ার অপেক্ষা করে। কোনোটিই না থাকলে service request গ্রহণ করামাত্র Step Functions এগিয়ে যায়।

## লেভেল 8: সবকিছু যুক্ত করুন

**লক্ষ্য:** প্রতিটি event দিয়ে workflow শুরু করা, এবং message ব্যর্থ হলে খবর পাওয়া।

### ধাপ 8.1: Rule থেকে workflow শুরু করুন

আপনার state machine শুরু করতে EventBridge-এর একটি role লাগে:

শুধু এই workflow শুরু করার permission দিয়ে একটি policy লিখুন:

```bash
cat > start-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    { "Effect": "Allow", "Action": "states:StartExecution", "Resource": "${MACHINE_ARN}" }
  ]
}
EOF
```

Role তৈরি করুন:

```bash
./create-role.sh start events start-policy.json
```

Rule-এ target হিসেবে workflow-টি যোগ করুন:

```bash
sleep 10
aws events put-targets --rule dva-lab-orders --event-bus-name dva-lab-shop \
  --targets "Id=workflow,Arn=${MACHINE_ARN},RoleArn=arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-start-role" \
  --query FailedEntryCount
```

দুটি order দিন, যার একটির card প্রত্যাখ্যাত হয়:

```bash
./call.sh place-order '{"orders": [
  {"orderId": "o-20", "totalCents": 2500, "shipping": "express"},
  {"orderId": "o-21", "totalCents": 3500, "shipping": "standard", "card": "declined"}
]}'
```

30 সেকেন্ড অপেক্ষা করুন, তারপর run-গুলো কীভাবে শেষ হলো দেখুন:

```bash
sleep 30
aws stepfunctions list-executions --state-machine-arn "$MACHINE_ARN" \
  --max-items 2 --query "executions[].status"
```

কোন order প্যাক হয়েছে, দেখুন:

```bash
aws logs tail /aws/lambda/dva-lab-pack --since 5m --format short | grep -E "o-2[01]"
```

একটি run সফল ও একটি ব্যর্থ হয়েছে, আর প্যাক হয়েছে শুধু `o-20`। এটি EventBridge, Step Functions, SNS, SQS ও Lambda পার হয়েছে, অথচ আপনার কোনো function অন্যটির কথা জানে না।

### ধাপ 8.2: Dead-letter queue-তে একটি alarm দিন

কেউ না দেখলে dead-letter queue কোনো কাজে আসে না:

প্রথম message এলেই বাজবে, এমন একটি alarm তৈরি করুন:

```bash
aws cloudwatch put-metric-alarm --alarm-name dva-lab-packing-dlq \
  --namespace AWS/SQS --metric-name ApproximateNumberOfMessagesVisible \
  --dimensions Name=QueueName,Value=dva-lab-packing-dlq \
  --statistic Maximum --period 60 --evaluation-periods 1 \
  --threshold 0 --comparison-operator GreaterThanThreshold --treat-missing-data notBreaching
```

এর settings দেখে নিন:

```bash
aws cloudwatch describe-alarms --alarm-names dva-lab-packing-dlq \
  --query "MetricAlarms[].[MetricName, Threshold]"
```

Email পেতে একটি SNS topic দিয়ে `--alarm-actions` যোগ করুন। আরও দুটি metric নজরে রাখুন:

- Worker-রা তাল মেলাতে না পারলে **`ApproximateAgeOfOldestMessage`** বাড়ে। Message-এর সংখ্যার চেয়ে এটি প্রায়ই বেশি কিছু বলে।
- State machine-এর **`ExecutionsFailed`**। মনে রাখুন, এখানে প্রত্যাখ্যাত card-ও ব্যর্থতা হিসেবে গোনা হয়।

| বেছে নিন | কখন |
| --- | --- |
| SQS | একটি worker তৈরি না হওয়া পর্যন্ত কাজ নিরাপদে অপেক্ষা করবে |
| SNS | একই message একসঙ্গে অনেকের দরকার |
| EventBridge | নিয়ম বিষয়বস্তুর ওপর নির্ভর করে, বা event আসে AWS service বা partner থেকে |
| Step Functions | একাধিক ধাপে ক্রম, retry, choice বা অপেক্ষা লাগে |

- [ ] একটি event পুরো system পার হয়েছে
- [ ] Table-টি নিজের ভাষায় ব্যাখ্যা করতে পারেন

## লেভেল 9: AWS SAM দিয়ে আবার তৈরি করুন

**লক্ষ্য:** একটি file-এ পুরো system-এর বর্ণনা দেওয়া।

আপনার কাছে আগে থেকেই থাকা zip file ও `order.asl.json` file এটি ব্যবহার করে। এটি `template.yaml` নামে সেভ করুন:

```yaml
AWSTemplateFormatVersion: "2010-09-09"
Transform: AWS::Serverless-2016-10-31
Description: DVA lab - the back office of an online shop

Parameters:
  Runtime:
    Type: String

Globals:
  Function:
    Runtime: !Ref Runtime
    Architectures: [arm64]
    Timeout: 10
    MemorySize: 256

Resources:
  Bus:
    Type: AWS::Events::EventBus
    Properties:
      Name: !Sub "${AWS::StackName}-shop"

  PaidOrders:
    Type: AWS::SNS::Topic

  Approvals:
    Type: AWS::SQS::Queue

  PackingFailures:
    Type: AWS::SQS::Queue
    Properties:
      MessageRetentionPeriod: 1209600

  Packing:
    Type: AWS::SQS::Queue
    Properties:
      VisibilityTimeout: 60
      RedrivePolicy:
        deadLetterTargetArn: !GetAtt PackingFailures.Arn
        maxReceiveCount: 5

  PackingPolicy:
    Type: AWS::SQS::QueuePolicy
    Properties:
      Queues: [!Ref Packing]
      PolicyDocument:
        Version: "2012-10-17"
        Statement:
          - Effect: Allow
            Principal: { Service: sns.amazonaws.com }
            Action: sqs:SendMessage
            Resource: !GetAtt Packing.Arn
            Condition:
              ArnEquals:
                aws:SourceArn: !Ref PaidOrders

  PackingSubscription:
    Type: AWS::SNS::Subscription
    Properties:
      TopicArn: !Ref PaidOrders
      Protocol: sqs
      Endpoint: !GetAtt Packing.Arn
      RawMessageDelivery: true

  Pack:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri: dist/pack.zip
      Handler: pack.handler
      Events:
        PaidOrder:
          Type: SQS
          Properties:
            Queue: !GetAtt Packing.Arn
            BatchSize: 10
            FunctionResponseTypes: [ReportBatchItemFailures]
            ScalingConfig:
              MaximumConcurrency: 2

  Charge:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri: dist/charge.zip
      Handler: charge.handler

  PlaceOrder:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri: dist/place_order.zip
      Handler: place_order.handler
      Environment:
        Variables:
          BUS: !Ref Bus
      Policies:
        - EventBridgePutEventsPolicy:
            EventBusName: !Ref Bus

  OrderWorkflow:
    Type: AWS::Serverless::StateMachine
    Properties:
      Type: STANDARD
      DefinitionUri: order.asl.json
      DefinitionSubstitutions:
        ApprovalQueueUrl: !Ref Approvals
        ChargeFunctionArn: !GetAtt Charge.Arn
        TopicArn: !Ref PaidOrders
      Policies:
        - LambdaInvokePolicy:
            FunctionName: !Ref Charge
        - SQSSendMessagePolicy:
            QueueName: !GetAtt Approvals.QueueName
        - SNSPublishMessagePolicy:
            TopicName: !GetAtt PaidOrders.TopicName
      Events:
        OrderPlaced:
          Type: EventBridgeRule
          Properties:
            EventBusName: !Ref Bus
            Pattern:
              source: [dva.shop]
              detail-type: [OrderPlaced]

Outputs:
  PlaceOrder:
    Value: !Ref PlaceOrder
```

Settings load করুন, আর template-এ ভুল আছে কি না দেখুন:

```bash
source lab.env
sam validate --lint --region "$AWS_REGION"
```

Stack deploy করুন:

```bash
sam deploy --stack-name dva-lab-back-office --region "$AWS_REGION" --resolve-s3 \
  --capabilities CAPABILITY_IAM --no-confirm-changeset \
  --parameter-overrides "Runtime=$RUNTIME"
```

- `sed` দিয়ে যে `${…}` চিহ্নগুলো বদলেছিলেন, `DefinitionSubstitutions` সেগুলোই পূরণ করে।
- `SQS` event event source mapping **এবং** queue-র permission যোগ করে। `EventBridgeRule` event rule **এবং** workflow শুরু করার role যোগ করে।
- এখানে SNS-এর জন্য queue policy SAM লেখে না, কারণ subscription আলাদা একটি resource। ভুলে গেলে লেভেল 3-এর সেই নীরব ব্যর্থতা পাবেন।

- [ ] Template যাচাইয়ে পাস করেছে, আর stack তৈরি হয়েছে
- [ ] প্রতিটি event-এর জন্য SAM যে দুটি জিনিস যোগ করেছে, দেখাতে পারেন

## কোনো সমস্যা হলে

| যা দেখছেন | সম্ভাব্য কারণ | যা করবেন |
| --- | --- | --- |
| Subscribe করা queue খালি থাকে | Queue policy topic-কে অনুমতি দেয় না, বা filter মেলে না | আগে policy, তারপর message attribute দেখুন |
| একই message বারবার process হয় | মোছা হয়নি, বা visibility timeout কম | Timeout বাড়ান, আর শুধু আসল ব্যর্থতা ফেরত দিন |
| একটি খারাপ message-এর সঙ্গে ভালোগুলোও আবার আসে | Mapping-এ `ReportBatchItemFailures` নেই | এটি চালু করে `batchItemFailures` ফেরত দিন |
| ব্যর্থ message হারিয়ে যায় | Function error লুকিয়েছে | `batchItemFailures`-এ তার ID ফেরত দিন |
| `The provided execution role does not have permissions to call ReceiveMessage on SQS` | Function-এর role queue পড়তে পারে না | ধাপ 4.2-এর তিনটি SQS action যোগ করুন |
| `Queue visibility timeout … is less than Function timeout` | Queue-র timeout কম | Function timeout-এর অন্তত ছয় গুণ দিন |
| Event কারও কাছে পৌঁছায় না | কোনো rule মেলে না, বা default bus-এ গেছে | `test-event-pattern` ব্যবহার করুন, আর `EventBusName` দেখুন |
| Rule মেলে, কিন্তু target চলে না | Target-এর policy বা role নেই | Rule-এর `FailedInvocations` metric দেখুন |
| `AccessDenied`-সহ `States.TaskFailed` | Workflow-র role-এ একটি permission নেই | শুধু সেই resource-এর জন্য action-টি যোগ করুন |
| `Catch` আপনার error ধরে না | Error-এর নাম অন্য | Run-এর history-তে `Error` দেখুন |
| Workflow `RUNNING`-ই থাকে | কেউ task token ফেরত দেয়নি | ফেরত দিন, আর সবসময় timeout রাখুন |
| `PurgeQueueInProgress` | একটি queue প্রতি 60 সেকেন্ডে একবারই purge করা যায় | এক মিনিট অপেক্ষা করুন |

## Clean up

`~/dva-messaging-lab` folder থেকে এটি চালান। এতে শুধু ল্যাবে তৈরি জিনিসই মুছবে। কোনো লেভেল বাদ দিয়ে থাকলে সেটির "not found" message উপেক্ষা করুন।

### ধাপ 1: SAM system মুছুন

```bash
source lab.env
sam delete --stack-name dva-lab-back-office --region "$AWS_REGION" --no-prompts
```

### ধাপ 2: আগে সংযোগগুলো মুছুন

```bash
aws events remove-targets --rule dva-lab-orders --event-bus-name dva-lab-shop \
  --ids audit workflow --query FailedEntryCount
aws events delete-rule --name dva-lab-orders --event-bus-name dva-lab-shop
aws events delete-event-bus --name dva-lab-shop
for id in $(aws lambda list-event-source-mappings --function-name dva-lab-pack \
  --query "EventSourceMappings[].UUID" --output text); do
  aws lambda delete-event-source-mapping --uuid "$id" --query State
done
for arn in $(aws sns list-subscriptions-by-topic --topic-arn "$TOPIC_ARN" \
  --query "Subscriptions[].SubscriptionArn" --output text); do
  aws sns unsubscribe --subscription-arn "$arn"
done
```

### ধাপ 3: Workflow, topic, queue ও alarm মুছুন

```bash
aws stepfunctions delete-state-machine --state-machine-arn "$MACHINE_ARN"
aws sns delete-topic --topic-arn "$TOPIC_ARN"
for url in "$PACKING_URL" "$DLQ_URL" "$EXPRESS_URL" "$AUDIT_URL" "$APPROVAL_URL"; do
  aws sqs delete-queue --queue-url "$url"
done
aws cloudwatch delete-alarms --alarm-names dva-lab-packing-dlq
```

### ধাপ 4: Function ও role মুছুন

```bash
for name in pack charge place-order; do
  aws lambda delete-function --function-name "dva-lab-$name"
  aws logs delete-log-group --log-group-name "/aws/lambda/dva-lab-$name"
  aws iam detach-role-policy --role-name "dva-lab-$name-role" \
    --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
done
for name in pack place-order workflow start; do
  aws iam delete-role-policy --role-name "dva-lab-$name-role" --policy-name lab
done
for name in pack charge place-order workflow start; do
  aws iam delete-role --role-name "dva-lab-$name-role"
done
```

### ধাপ 5: কিছু বাকি আছে কি না দেখুন

```bash
sleep 60
aws sqs list-queues --queue-name-prefix dva-lab --query QueueUrls
aws sns list-topics --query "Topics[?contains(TopicArn, 'dva-lab')].TopicArn"
aws stepfunctions list-state-machines \
  --query "stateMachines[?starts_with(name, 'dva-lab')].name"
aws lambda list-functions \
  --query "Functions[?starts_with(FunctionName, 'dva-lab')].FunctionName"
aws iam list-roles --query "Roles[?starts_with(RoleName, 'dva-lab')].RoleName"
```

পাঁচটিই খালি আসার কথা, যদি না অন্য ল্যাবের কিছু থেকে থাকে। মুছে ফেলা queue এক মিনিট পর্যন্ত তালিকায় থাকতে পারে। Deployment-এর জন্য SAM নিজের একটি bucket রাখে, নাম `aws-sam-cli-managed-default…`। অন্য কোথাও SAM ব্যবহার করলে সেটি রেখে দিন।

- [ ] ল্যাবের কোনো queue, topic, workflow, function বা role বাকি নেই
- [ ] একদিন পরে billing page দেখেছেন

## Flashcards

- SQS message নেওয়া হলো কিন্তু মোছা হলো না। কী হয়? :: Visibility timeout পর্যন্ত লুকানো থাকে, তারপর আবার দেখা দেয়।
- Long polling কী করে? :: Message-এর জন্য 20 সেকেন্ড পর্যন্ত অপেক্ষা করে, ফলে খালি উত্তর ও খরচ কমে।
- FIFO queue কীসের ক্রম ঠিক রাখে? :: একই message group-এর message-এর।
- FIFO queue কতক্ষণ duplicate বাদ দেয়? :: 5 মিনিট।
- SNS topic publish করে, কিন্তু subscribe করা queue খালি। সাধারণ দুটি কারণ কী? :: Queue-র access policy topic-কে অনুমতি দেয় না, বা filter policy মেলে না।
- খালি `batchItemFailures` তালিকার মানে কী? :: Batch-এর সব message সফল, তাই Lambda সবগুলো মুছে দেয়।
- Lambda function-এর জন্য queue-র visibility timeout কত হওয়া উচিত? :: Function-এর timeout-এর অন্তত ছয় গুণ।
- `PutEvents` 200 ফেরত দেওয়ার পরে কী দেখতে হবে? :: `FailedEntryCount`, বা প্রতিটি entry-র `ErrorCode`।
- `Retry` ও `Catch`-এর পার্থক্য কী? :: `Retry` একই ধাপ আবার চালায়। আবার চেষ্টায় লাভ না হলে `Catch` অন্য ধাপে যায়।
- Workflow কীভাবে একজন মানুষের জন্য অপেক্ষা করে? :: Standard workflow-এ `.waitForTaskToken` দিয়ে।
- কোন ধরনের workflow এক বছর পর্যন্ত চলতে পারে? :: Standard। Express চলে 5 মিনিট পর্যন্ত।
- Dead-letter queue থেকে message কীভাবে ফেরত পাঠাবেন? :: Redrive দিয়ে, `StartMessageMoveTask`।

## Sources

- [SQS visibility timeout](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-visibility-timeout.html)
- [SQS dead-letter queues](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-dead-letter-queues.html)
- [Exactly-once processing in FIFO queues](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/FIFO-queues-exactly-once-processing.html)
- [Configuring a queue for Lambda](https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-configure.html)
- [Partial batch responses](https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-errorhandling.html)
- [SNS message filtering](https://docs.aws.amazon.com/sns/latest/dg/sns-message-filtering.html)
- [SNS raw message delivery](https://docs.aws.amazon.com/sns/latest/dg/sns-large-payload-raw-message-delivery.html)
- [EventBridge event patterns](https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-event-patterns.html)
- [EventBridge retries](https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-rule-retry-policy.html)
- [Standard and Express workflows](https://docs.aws.amazon.com/step-functions/latest/dg/choosing-workflow-type.html)
- [Errors in Step Functions](https://docs.aws.amazon.com/step-functions/latest/dg/concepts-error-handling.html)
- [Service integration patterns](https://docs.aws.amazon.com/step-functions/latest/dg/connect-to-resource.html)
- [JSONata in Step Functions](https://docs.aws.amazon.com/step-functions/latest/dg/transforming-data.html)
- [Lambda tasks in Step Functions](https://docs.aws.amazon.com/step-functions/latest/dg/connect-lambda.html)

## Question 1

**Domain:** Troubleshooting and Optimization
**Topic:** SQS visibility timeout

একটি worker default visibility timeout-সহ একটি SQS standard queue থেকে message পড়ে। প্রতিটি message process করতে প্রায় 2 মিনিট লাগে, আর worker শেষে সেটি মুছে দেয়। অনেক message একাধিকবার process হয়।

সবচেয়ে সরাসরি সমাধান কী?

- A. Long polling চালু করা
- B. Message retention period কমানো
- C. `maxReceiveCount` 1-সহ একটি dead-letter queue যোগ করা
- D. Visibility timeout process করার সময়ের চেয়ে বেশি করা

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** 30 সেকেন্ড পরে প্রথম worker ব্যস্ত থাকতেই message আবার দেখা দেয়, তাই অন্য worker সেটি নিয়ে নেয়। বেশি timeout মোছা পর্যন্ত message লুকিয়ে রাখে। Long polling খালি উত্তর কমায়। Retention কমালে শুধু অপেক্ষায় থাকা message আগে মুছে যায়। `maxReceiveCount` 1 হলে process চলতে থাকা message-ও dead-letter queue-তে চলে যেত।

</details>

## Question 2

**Domain:** Development with AWS Services
**Topic:** Lambda and SQS

একটি Lambda function SQS queue থেকে 10টি message-এর batch পড়ে। একটি message process করা না গেলে function error দেয়, আর 10টি message-ই আবার process হয়।

কোন দুটি পরিবর্তনে Lambda শুধু ব্যর্থ message আবার চালাবে? (Select TWO.)

- A. Event source mapping-এ `ReportBatchItemFailures` যোগ করা
- B. Function-এর reserved concurrency 1 করা
- C. প্রতিটি error ধরে ব্যর্থ message-এর ID `batchItemFailures`-এ ফেরত দেওয়া
- D. Batch size 100 করা
- E. Function-কে একটি SNS topic-এও subscribe করানো

<details>
<summary>Answer</summary>

**Answer:** A, C

**Explanation:** কোন message ব্যর্থ হলো function-কে তা জানাতে হয়, আর সেই তালিকা পড়তে mapping-কে বলে দিতে হয়। শুধু একটি যথেষ্ট নয়। Concurrency ও batch size ব্যর্থ batch সামলানোর নিয়ম বদলায় না। SNS subscription message-এর আরও কপি যোগ করত।

</details>

## Question 3

**Domain:** Development with AWS Services
**Topic:** Fan-out

একটি order service-কে প্রতিটি order একটি billing system ও একটি shipping system-এ পাঠাতে হয়। প্রতিটি নিজের গতিতে কাজ করবে, আর এক ঘণ্টা বন্ধ থাকলেও কিছু হারাবে না। Shipping-এর শুধু বাস্তব পণ্যের order দরকার।

কোন design-এ সবচেয়ে কম code লাগে?

- A. একটি SQS queue, যা দুটি system-ই পড়ে
- B. একটি SNS topic, প্রতিটি system-এর জন্য একটি SQS queue, আর shipping subscription-এ একটি filter policy
- C. একটি Lambda function, যা দুটি system-কে একের পর এক call করে
- D. একটি SNS topic, প্রতিটি system-এর জন্য একটি HTTP subscription

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Topic প্রতিটি queue-কে নিজের কপি দেয়, system বন্ধ থাকলে queue message ধরে রাখে, আর shipping-এর যা দরকার নেই filter তা বাদ দেয়। এক queue-তে দুটি system থাকলে তারা message ভাগ করে নিত, তাই প্রত্যেকে কিছু হারাত। Function হলে retry ও filter-এর code লিখতে হতো। HTTP subscription-এ retry policy শেষ হলে SNS চেষ্টা থামায়, আর default-এ কিছুই message ধরে রাখে না।

</details>

## Question 4

**Domain:** Development with AWS Services
**Topic:** Step Functions

একটি claims process তিনটি service call করে, তারপর টাকা দেওয়ার আগে manager-এর সিদ্ধান্তের জন্য 5 দিন পর্যন্ত অপেক্ষা করে। Workflow-র type-এর কারণে কিছুতেই দুবার টাকা দেওয়া যাবে না।

কোন সমাধান মানানসই?

- A. 5 দিনের `Wait` state-সহ একটি Express workflow
- B. একটি Lambda function, যা loop-এ সিদ্ধান্ত এসেছে কি না দেখে
- C. `.waitForTaskToken` ব্যবহার করে এমন task-সহ একটি Standard workflow
- D. `.sync` ব্যবহার করে এমন task-সহ একটি Express workflow

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Standard workflow এক বছর পর্যন্ত চলে, exactly-once model মানে, আর token-এর জন্য অপেক্ষা করতে পারে। Express workflow 5 মিনিটে শেষ হয় এবং `.waitForTaskToken` বা `.sync` কোনোটিই সমর্থন করে না। Lambda function কয়েক দিন চলতে পারে না।

</details>

## Question 5

**Domain:** Troubleshooting and Optimization
**Topic:** EventBridge

একটি application একবারে 10টি entry দিয়ে `PutEvents` call করে। প্রতিটি call HTTP 200 ফেরত দেয়, কিন্তু কিছু event কখনো bus-এ পৌঁছায় না।

Developer-এর কী করা উচিত?

- A. `FailedEntryCount` দেখা, আর ব্যর্থ entry আবার পাঠানো
- B. Event bus-এ একটি archive যোগ করা
- C. Rule-এর target-এ একটি dead-letter queue যোগ করা
- D. সব event মেলে এমনভাবে rule-এর pattern বদলানো

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** `PutEvents` সফল হলেও এক-একটি entry ব্যর্থ হতে পারে, যেমন throttling-এর কারণে। উত্তরে প্রতিটি entry-র ফল ক্রম অনুযায়ী থাকে। Archive শুধু bus-এ পৌঁছানো event রাখে। Target-এর dead-letter queue সেই event-এর জন্য, যা rule-এ মিলেছে কিন্তু পৌঁছানো যায়নি। যে event আসেইনি, pattern বড় করলে তার লাভ নেই।

</details>
