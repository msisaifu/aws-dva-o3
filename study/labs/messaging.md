# Messaging and workflows lab: from zero to advanced

**Domains:** Development with AWS Services, Security, Testing and Deployment, Troubleshooting and Optimization

In this lab you build the back office of an online shop. An order arrives as an event, a workflow charges the card and asks a person to approve large orders, and a warehouse function packs what was paid for. The parts never call each other directly, so one can fail or slow down without stopping the rest. The code comes in **Python, Node.js and Rust**: choose the one you like.

```flow
`place_order` function
**EventBridge** bus: which systems want this event?
**Step Functions** workflow: approve, charge, retry, cancel
**SNS** topic: the order is paid
**SQS** packing queue: every order | **SQS** express queue: express orders only
`pack` function, with a dead-letter queue for messages that keep failing
```

New to Lambda? Do the Lambda lab first. This one explains messaging in detail, and moves quickly through roles and functions.

## Objectives

- [ ] Send, receive, hide and delete SQS messages, and explain the visibility timeout
- [ ] Use a FIFO queue for order and deduplication
- [ ] Fan out from SNS to several queues, with a filter
- [ ] Process batches with Lambda, and isolate the messages that fail
- [ ] Route events with an EventBridge rule
- [ ] Build a workflow with choices, retries, error handling and human approval
- [ ] Choose between SQS, SNS, EventBridge and Step Functions

## Level 0: Get ready

### What you need

- An AWS account that you use for learning, never one that runs real systems
- An IAM identity that can manage SQS, SNS, EventBridge, Kinesis, Step Functions, Lambda, IAM, CloudWatch and CloudFormation. Don't use the root user.
- AWS CLI version 2, `zip`, and a terminal running bash or zsh. On Windows, use WSL.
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

> **Cost:** these services charge for requests, events and workflow steps, and this lab uses a few hundred at most, so it costs very little. An event source mapping keeps checking its queue even when nothing is happening, and those checks are requests too. Always finish with the clean-up, and set up an AWS Budgets alert first. Only the stream in Step 5.4 costs money by the hour, a few US cents, and you delete it in the same step.

### Step 0.1: Make a folder and a settings file

```bash
mkdir -p ~/dva-messaging-lab
cd ~/dva-messaging-lab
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

Load the settings:

```bash
source lab.env
```

Check which account and identity you are using:

```bash
aws sts get-caller-identity
```

If the ARN ends in `:root`, stop and switch to another identity.

> **Each time you open a new terminal**, run `cd ~/dva-messaging-lab` and then `source lab.env`.

- [ ] The command shows the account and identity you expected

## Level 1: A queue

**Goal:** put a message in a queue, and see why receiving it doesn't remove it.

### Step 1.1: Send and receive

Create a queue, and keep its address in `lab.env`:

```bash
export PACKING_URL=$(aws sqs create-queue --queue-name dva-lab-packing \
  --attributes ReceiveMessageWaitTimeSeconds=10 --query QueueUrl --output text)
echo "export PACKING_URL=$PACKING_URL" >> lab.env
```

Send a message:

```bash
aws sqs send-message --queue-url "$PACKING_URL" \
  --message-body '{"orderId": "o-1", "shipping": "standard"}' --query MessageId
```

Receive it:

```bash
aws sqs receive-message --queue-url "$PACKING_URL" --visibility-timeout 5 \
  --attribute-names ApproximateReceiveCount
```

The answer has the body and a long **receipt handle**, which stands for this one delivery. `ReceiveMessageWaitTimeSeconds` turns on **long polling**: a request waits up to 10 seconds for a message instead of returning empty at once. The most is 20 seconds. It means fewer requests and a lower bill.

### Step 1.2: Watch it hide and come back

Ask for the message again straight away:

```bash
aws sqs receive-message --queue-url "$PACKING_URL" --visibility-timeout 5 --wait-time-seconds 1 \
  --query "Messages[].Body"
```

Wait until it is visible again, then ask once more:

```bash
sleep 6
aws sqs receive-message --queue-url "$PACKING_URL" --visibility-timeout 5 \
  --attribute-names ApproximateReceiveCount \
  --query "Messages[].[Body, Attributes.ApproximateReceiveCount]"
```

The first request finds nothing. The message is still in the queue, but **hidden** for its visibility timeout, so that two workers don't take it at once. Nobody deleted it, so after 5 seconds it is back, with a receive count of 2.

If you took longer than 5 seconds, the message was already back: you see it at once, and the count is higher. To see the empty answer, run the first command twice, quickly.

### Step 1.3: Finish the work

Receive the message once more, and delete it:

```bash
sleep 6
HANDLE=$(aws sqs receive-message --queue-url "$PACKING_URL" \
  --query "Messages[0].ReceiptHandle" --output text)
aws sqs delete-message --queue-url "$PACKING_URL" --receipt-handle "$HANDLE"
```

Count what is left in the queue:

```bash
aws sqs get-queue-attributes --queue-url "$PACKING_URL" \
  --attribute-names ApproximateNumberOfMessages ApproximateNumberOfMessagesNotVisible
```

```flow
**Receive:** the message is hidden, and the worker gets a receipt handle
Worker finishes in time: it **deletes** the message | Worker crashes or is too slow: the message **appears again**
```

This is why a standard queue delivers **at least once**. Your code must cope with seeing the same message twice.

- [ ] You saw the message disappear and return
- [ ] You can explain why a worker has to delete a message

> **For the exam:** "messages are processed twice" usually means that the visibility timeout is shorter than the work. Raise it, or call `ChangeMessageVisibility` while working. The default is 30 seconds and the most is 12 hours.

## Level 2: When order matters

**Goal:** see a FIFO queue drop a duplicate and keep the order.

Create a FIFO queue:

```bash
FIFO_URL=$(aws sqs create-queue --queue-name dva-lab-steps.fifo \
  --attributes FifoQueue=true,ContentBasedDeduplication=true --query QueueUrl --output text)
```

Send four messages, two of them the same:

```bash
for step in paid paid packed shipped; do
  aws sqs send-message --queue-url "$FIFO_URL" --message-group-id order-1 \
    --message-body "order-1 $step" --query MessageId
done
```

Receive them:

```bash
aws sqs receive-message --queue-url "$FIFO_URL" --max-number-of-messages 10 \
  --query "Messages[].Body"
```

Delete the queue:

```bash
aws sqs delete-queue --queue-url "$FIFO_URL"
```

You sent four messages and received three: `paid`, `packed`, `shipped`, in that order. The queue recognised the repeated body, because `ContentBasedDeduplication` makes an ID from it. Duplicates are dropped for **5 minutes**. If two real messages can look the same, send your own `--message-deduplication-id` instead.

Order is kept **within a message group**. Groups are independent, so use the order's ID, not one group for everything, or all the work waits in a single line.

- [ ] The duplicate was dropped
- [ ] You know why the group ID matters for speed

## Level 3: One message, several readers

**Goal:** copy each paid order to two queues, with only express orders in one of them.

Two workers on one queue **share** its messages. To give each system its own copy, publish to an SNS topic and subscribe a queue for each system. This is called **fan-out**.

### Step 3.1: Create the topic and subscribe the queues

Create the topic, and keep its ARN in `lab.env`:

```bash
export TOPIC_ARN=$(aws sns create-topic --name dva-lab-paid-orders --query TopicArn --output text)
echo "export TOPIC_ARN=$TOPIC_ARN" >> lab.env
```

Create a second queue, for express orders:

```bash
export EXPRESS_URL=$(aws sqs create-queue --queue-name dva-lab-express \
  --query QueueUrl --output text)
echo "export EXPRESS_URL=$EXPRESS_URL" >> lab.env
```

Save this as `subscribe.sh`:

```bash
#!/bin/bash
aws sns subscribe --topic-arn "$TOPIC_ARN" --protocol sqs --return-subscription-arn \
  --notification-endpoint "arn:aws:sqs:${AWS_REGION}:${ACCOUNT_ID}:$1" \
  --attributes "file://$2" --query SubscriptionArn
```

Save this as `every-order.json`:

```json
{ "RawMessageDelivery": "true" }
```

Save this as `express-only.json`:

```json
{ "RawMessageDelivery": "true", "FilterPolicy": "{\"shipping\": [\"express\"]}" }
```

Save this as `publish.sh`:

```bash
#!/bin/bash
aws sns publish --topic-arn "$TOPIC_ARN" \
  --message "{\"orderId\": \"$1\", \"shipping\": \"$2\"}" \
  --message-attributes "{\"shipping\": {\"DataType\": \"String\", \"StringValue\": \"$2\"}}" \
  --query MessageId
```

Subscribe the packing queue to every order:

```bash
chmod +x subscribe.sh publish.sh
./subscribe.sh dva-lab-packing every-order.json
```

Subscribe the express queue to express orders only:

```bash
./subscribe.sh dva-lab-express express-only.json
```

Publish an order:

```bash
./publish.sh o-lost express
```

Look for it in the packing queue:

```bash
sleep 5
aws sqs receive-message --queue-url "$PACKING_URL" --wait-time-seconds 3 --query "Messages[].Body"
```

SNS accepted the message, but nothing arrived, and nobody showed you an error. A queue refuses messages from a topic until its **access policy** allows them.

### Step 3.2: Allow the topic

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

The `Condition` matters. Without it, a topic in anybody's account could send to your queue. The two `sed` lines are only packaging: the API wants the whole policy as one piece of text.

### Step 3.3: Publish again

Wait a few seconds, then publish an express order:

```bash
sleep 10
./publish.sh o-2 express
```

Publish a standard order:

```bash
./publish.sh o-3 standard
```

Count the messages in both queues:

```bash
sleep 5
for url in "$PACKING_URL" "$EXPRESS_URL"; do
  aws sqs get-queue-attributes --queue-url "$url" \
    --attribute-names ApproximateNumberOfMessages --query Attributes
done
```

Read the express queue:

```bash
aws sqs receive-message --queue-url "$EXPRESS_URL" --wait-time-seconds 3 --query "Messages[].Body"
```

The packing queue has 2 messages and the express queue has 1. The filter looks at the message **attributes** by default. Set `FilterPolicyScope` to `MessageBody` to filter on the body instead.

`RawMessageDelivery` puts only your message in the queue. Without it, the body is a larger JSON document from SNS, with your message as text inside it.

- [ ] Both queues got the express order
- [ ] You know the two reasons why a subscribed queue can stay empty: its policy and the filter

## Level 4: Workers that survive bad messages

**Goal:** process orders with Lambda, and stop one bad message from blocking the others.

### Step 4.1: Write the functions

The project has three functions. Write them all now, so that you build only once.

`pack` handles a batch of messages. `charge` stands in for a payment provider, and fails in two different ways on request. `place_order` publishes events, which you use in Level 5.

::: python
Save this as `pack.py`:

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

Save this as `charge.py`:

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

Step Functions uses the **name of the exception class** as the error name.

Save this as `place_order.py`:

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

Save this as `build.sh`:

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
Save this as `pack.mjs`:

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

Save this as `charge.mjs`:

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

Step Functions uses the error's `name`. A plain `Error` would always be called `Error`, so set the name yourself.

Save this as `place_order.mjs`:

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

Save this as `build.sh`:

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
Save this as `Cargo.toml`:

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

Save this as `src/bin/pack.rs`:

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

Save this as `src/bin/charge.rs`:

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

Step Functions uses the `error_type` of the `Diagnostic` as the error name.

Save this as `src/bin/place_order.rs`:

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

The first build takes a few minutes, and later ones are quick.
:::

### Step 4.2: Create the `pack` function

Save this as `create-role.sh`:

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

Save this as `create-fn.sh`:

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

Write a policy for the packing queue:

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

Package the code:

```bash
chmod +x build.sh create-role.sh create-fn.sh
./build.sh
```

Create the role:

```bash
./create-role.sh pack lambda pack-policy.json
```

Create the function, once the new role is ready:

```bash
sleep 10
./create-fn.sh pack
```

Lambda reads the queue **for** you, using the function's role. That is why the role needs permission to receive and delete, although your code never does either.

### Step 4.3: Add a dead-letter queue and connect the function

Create the dead-letter queue, and keep its address in `lab.env`:

```bash
export DLQ_URL=$(aws sqs create-queue --queue-name dva-lab-packing-dlq \
  --attributes MessageRetentionPeriod=1209600 --query QueueUrl --output text)
echo "export DLQ_URL=$DLQ_URL" >> lab.env
```

Write the new settings of the packing queue:

```bash
cat > redrive.json <<EOF
{
  "VisibilityTimeout": "60",
  "RedrivePolicy": "{\"deadLetterTargetArn\": \"arn:aws:sqs:${AWS_REGION}:${ACCOUNT_ID}:dva-lab-packing-dlq\", \"maxReceiveCount\": \"2\"}"
}
EOF
```

Apply them:

```bash
aws sqs set-queue-attributes --queue-url "$PACKING_URL" --attributes file://redrive.json
```

Connect the queue to the function:

```bash
aws lambda create-event-source-mapping --function-name dva-lab-pack \
  --event-source-arn "arn:aws:sqs:${AWS_REGION}:${ACCOUNT_ID}:dva-lab-packing" \
  --batch-size 10 --function-response-types ReportBatchItemFailures \
  --scaling-config MaximumConcurrency=2 --query UUID
```

- **Visibility timeout of 60 seconds:** AWS recommends at least **six times** the function's timeout, which is 10 seconds here.
- **`maxReceiveCount` of 2** lets you see the result quickly. For real systems AWS recommends at least 5.
- **14 days of retention** in the dead-letter queue. A message in a standard queue keeps its original date when it moves, so the dead-letter queue must keep messages longer than the first one.
- **`MaximumConcurrency`** limits how many copies of the function this queue can use. It protects a slow database, for example.

### Step 4.4: Send good and bad messages together

Save this as `batch.json`:

```json
[
  { "Id": "a", "MessageBody": "{\"orderId\": \"o-4\", \"shipping\": \"standard\"}" },
  { "Id": "b", "MessageBody": "{\"note\": \"this is not an order\"}" },
  { "Id": "c", "MessageBody": "{\"orderId\": \"o-5\", \"shipping\": \"express\"}" }
]
```

Give the connection half a minute to start, then send the batch:

```bash
sleep 30
aws sqs send-message-batch --queue-url "$PACKING_URL" --entries file://batch.json \
  --query "[length(Successful), Failed]"
```

Wait 3 minutes for the retry, then read the log:

```bash
sleep 180
aws logs tail /aws/lambda/dva-lab-pack --since 10m --format short | grep -E "packed|failed"
```

Look in the dead-letter queue:

```bash
aws sqs receive-message --queue-url "$DLQ_URL" --visibility-timeout 5 --wait-time-seconds 3 \
  --query "Messages[].Body"
```

Every good order was packed once, including `o-2` and `o-3`, which were still waiting from Level 3. The bad message failed **twice** and then moved to the dead-letter queue.

Now think about the version without `batchItemFailures`. If the function raised an error, the **whole batch** would come back, and good orders would be packed again. If it hid the error, Lambda would delete the bad message and you would never know.

### Step 4.5: Send it back after a fix

After you fix the cause of a failure, you can move the messages to the queue they came from. This is called **redrive**:

```bash
sleep 6
aws sqs start-message-move-task \
  --source-arn "arn:aws:sqs:${AWS_REGION}:${ACCOUNT_ID}:dva-lab-packing-dlq"
```

Wait 3 minutes, then count the failures in the log:

```bash
sleep 180
aws logs tail /aws/lambda/dva-lab-pack --since 20m --format short | grep -c "failed"
```

Empty the dead-letter queue:

```bash
aws sqs purge-queue --queue-url "$DLQ_URL"
```

We fixed nothing, so the message fails twice more, which makes 4 failures in the log, and returns to the dead-letter queue.

- [ ] The good orders were packed, and only the bad message was moved
- [ ] You can say what an empty `batchItemFailures` list means

> **For the exam:** an empty list means that **everything** worked. With a FIFO queue, stop at the first failure and return that message and all the later ones, or you lose the order.

## Level 5: Route events by content

**Goal:** announce that an order was placed, without knowing who is listening.

SNS sends to a list of subscribers. **EventBridge** looks inside each event and sends it to every rule that matches. It also receives events from AWS services and from partners.

> **Two kinds of bus:** since September 2026, EventBridge also has a new custom event bus, which has subscribers instead of rules. The `aws events` commands create the older kind, which the console now calls **classic**. It works as before, and it is the one with rules and targets.

### Step 5.1: Create a bus and a rule

Save this as `order-pattern.json`:

```json
{
  "source": ["dva.shop"],
  "detail-type": ["OrderPlaced"],
  "detail": { "totalCents": [{ "numeric": [">", 0] }] }
}
```

Save this as `sample-event.json`:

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

Create the bus:

```bash
aws events create-event-bus --name dva-lab-shop --query EventBusArn
```

Create the rule:

```bash
aws events put-rule --name dva-lab-orders --event-bus-name dva-lab-shop \
  --event-pattern file://order-pattern.json --query RuleArn
```

Test the pattern with the sample event:

```bash
aws events test-event-pattern --event-pattern file://order-pattern.json \
  --event file://sample-event.json
```

The test answers `false`, because the total is 0. Test patterns like this first: an event that matches no rule simply disappears.

A pattern lists only the fields you care about. Values are always in a list, which means "any of these", and different fields must **all** match.

### Step 5.2: Add a target

For now, a queue keeps a copy of each event, so that you can look at one:

Create the queue, and keep its address in `lab.env`:

```bash
export AUDIT_URL=$(aws sqs create-queue --queue-name dva-lab-audit --query QueueUrl --output text)
echo "export AUDIT_URL=$AUDIT_URL" >> lab.env
```

Write a policy that lets only this rule send to it:

```bash
cat > audit-attributes.json <<EOF
{
  "Policy": "{\"Version\": \"2012-10-17\", \"Statement\": [{\"Effect\": \"Allow\", \"Principal\": {\"Service\": \"events.amazonaws.com\"}, \"Action\": \"sqs:SendMessage\", \"Resource\": \"arn:aws:sqs:${AWS_REGION}:${ACCOUNT_ID}:dva-lab-audit\", \"Condition\": {\"ArnEquals\": {\"aws:SourceArn\": \"arn:aws:events:${AWS_REGION}:${ACCOUNT_ID}:rule/dva-lab-shop/dva-lab-orders\"}}}]}"
}
EOF
```

Apply it to the queue:

```bash
aws sqs set-queue-attributes --queue-url "$AUDIT_URL" --attributes file://audit-attributes.json
```

Add the queue to the rule as a target:

```bash
aws events put-targets --rule dva-lab-orders --event-bus-name dva-lab-shop \
  --targets "Id=audit,Arn=arn:aws:sqs:${AWS_REGION}:${ACCOUNT_ID}:dva-lab-audit" \
  --query FailedEntryCount
```

### Step 5.3: Publish from your code

Write a policy that allows sending events to this bus only:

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

Create the role:

```bash
./create-role.sh place-order lambda place-order-policy.json
```

Create the function, once the new role is ready:

```bash
sleep 10
./create-fn.sh place_order
```

Save this as `call.sh`:

```bash
#!/bin/bash
aws lambda invoke --function-name "dva-lab-$1" --payload "$2" \
  --cli-binary-format raw-in-base64-out reply.json > /dev/null && cat reply.json && echo
```

Place two orders, one of them with a total of 0:

```bash
chmod +x call.sh
./call.sh place-order '{"orders": [
  {"orderId": "o-7", "totalCents": 4500, "shipping": "standard"},
  {"orderId": "o-8", "totalCents": 0, "shipping": "standard"}
]}'
```

Look in the queue:

```bash
sleep 5
aws sqs receive-message --queue-url "$AUDIT_URL" --wait-time-seconds 3 \
  --max-number-of-messages 10 --query "Messages[].Body" --output text
```

Both events were sent, but only `o-7` reached the queue. EventBridge wrapped the order in an **envelope** with `source`, `detail-type`, `time` and more, and your data is in `detail`.

Look at the code again. `PutEvents` can return **200 even when some entries failed**, so the function checks every entry for an `ErrorCode`. The entries come back in the order you sent them. One request holds up to 10.

### Step 5.4: A stream, for data that several systems read

A queue deletes a message after the work. A **Kinesis data stream** keeps every record, by default for 24 hours, so many systems can read the same data, and read it again. Create one, write three clicks, read them twice, and delete it:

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

Both readers see all three clicks in the same order. Reading removes nothing. The data looks strange, because the CLI shows it in Base64.

- A stream is made of **shards**. Each takes up to 1 MB or 1,000 records a second, and gives out up to 2 MB a second.
- The **partition key** chooses the shard. Records with the same key stay in order. If one key is too busy, its shard is throttled although others are idle.
- All readers share the 2 MB. With **enhanced fan-out**, each reader gets its own 2 MB for each shard.

| You need | Choose |
| --- | --- |
| Each piece of work done once, by any worker | SQS |
| The same message for several systems, at once | SNS |
| Routing by content, or events from AWS services | EventBridge |
| Ordered data in large amounts, several readers, reading again | Kinesis Data Streams |
| Data delivered to S3 or a data warehouse, without code | Amazon Data Firehose |

- [ ] Only the matching event arrived
- [ ] Two readers saw the same records in the stream
- [ ] You know why `PutEvents` needs a check after a 200

> **For the exam:** EventBridge tries a target again for up to **24 hours**, and then drops the event unless the target has a dead-letter queue. To run old events again after a bug, use an **archive** and **replay**.

## Level 6: A workflow with retries

**Goal:** charge a card in several steps, with retries and a clean ending when it fails.

You could write this in one function, but then your code would have to wait, count attempts and remember how far it got. **Step Functions** does that for you.

```flow
**ReadOrder:** remember the order
**IsLarge:** is the total 50,000 cents or more?
Yes: **AskForApproval**, wait for a person | No: continue
**ChargeCard:** try again if the bank is busy
Paid: **AnnouncePayment** on the SNS topic | Declined or rejected: **Cancelled**
```

### Step 6.1: Describe the workflow

Save this as `order.asl.json`:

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

- **`{% … %}`** holds a **JSONata** expression. `$states.input` is what the state received, and `$states.result` is what the task returned. Older workflows use JSONPath instead, with fields such as `InputPath` and `ResultPath`.
- **`Assign`** keeps a value for all the later states.
- **`Retry`** comes first. Here it waits up to about 1, 2 and then 4 seconds. `JitterStrategy` picks a random time within that limit, so that many workflows don't all try again at the same moment.
- **`Catch`** runs when there is no matching retry, or when the retries are used up. We never retry `CardDeclined`, because the answer won't change.
- **Two tasks need no code.** Step Functions sends to SQS and publishes to SNS by itself.
- `${…}` marks the three values that you fill in next. They aren't part of the language.

### Step 6.2: Create it

Create a queue for the approvals, and keep its address in `lab.env`:

```bash
export APPROVAL_URL=$(aws sqs create-queue --queue-name dva-lab-approvals \
  --query QueueUrl --output text)
echo "export APPROVAL_URL=$APPROVAL_URL" >> lab.env
```

Create the role of the `charge` function:

```bash
./create-role.sh charge lambda
```

Write a policy for the workflow:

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

Create the role of the workflow:

```bash
./create-role.sh workflow states workflow-policy.json
```

Create the `charge` function, once its role is ready:

```bash
sleep 10
./create-fn.sh charge
```

Fill in the three values in the definition:

```bash
sed -e "s|\${ApprovalQueueUrl}|$APPROVAL_URL|" -e "s|\${TopicArn}|$TOPIC_ARN|" \
  -e "s|\${ChargeFunctionArn}|arn:aws:lambda:${AWS_REGION}:${ACCOUNT_ID}:function:dva-lab-charge|" \
  order.asl.json > filled.asl.json
```

Create the state machine, and keep its ARN in `lab.env`:

```bash
export MACHINE_ARN=$(aws stepfunctions create-state-machine --name dva-lab-order \
  --type STANDARD --definition file://filled.asl.json \
  --role-arn "arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-workflow-role" \
  --query stateMachineArn --output text)
echo "export MACHINE_ARN=$MACHINE_ARN" >> lab.env
echo "$MACHINE_ARN"
```

You can't change the type of a state machine later. **Standard** suits this one, because it charges cards and waits for people.

| | Standard | Express |
| --- | --- | --- |
| Longest run | 1 year | 5 minutes |
| Runs each step | Exactly once, apart from your retries | At least once if asynchronous, at most once if synchronous |
| Can wait for a callback | Yes | No |
| You pay for | State transitions | Runs, time and memory |

### Step 6.3: Run three orders

Save this as `run.sh`:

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

A normal order:

```bash
chmod +x run.sh
./run.sh '{"orderId": "o-10", "totalCents": 4500, "shipping": "express"}'
```

An order with a card that is declined:

```bash
./run.sh '{"orderId": "o-11", "totalCents": 4500, "shipping": "standard", "card": "declined"}'
```

An order while the card service is busy:

```bash
./run.sh '{"orderId": "o-12", "totalCents": 4500, "shipping": "standard", "card": "busy"}'
```

See what happened inside the last run:

```bash
aws stepfunctions get-execution-history --execution-arn "$(cat last-run.txt)" \
  --query "events[?ends_with(type, 'Failed') || ends_with(type, 'Succeeded')].type"
```

- `o-10` succeeds and returns its payment ID.
- `o-11` ends as `FAILED`, with the cause `CardDeclined`. The workflow ended the way you planned.
- `o-12` also succeeds. Its history shows two failed tasks before the one that worked.

Open the state machine in the console and choose a run. The graph shows the path it took, with the input and output of every step.

> **A retry can charge twice.** If the bank took the money but its answer was lost, the retry asks again. Our payment ID comes from the order ID, so a real provider could use it as an **idempotency key** and refuse the second charge.

- [ ] All three runs ended as described
- [ ] You can say when to use `Retry` and when to use `Catch`

## Level 7: Wait for a person

**Goal:** pause a workflow until somebody approves a large order.

### Step 7.1: Start a large order

Start the workflow:

```bash
aws stepfunctions start-execution --state-machine-arn "$MACHINE_ARN" \
  --input '{"detail": {"orderId": "o-13", "totalCents": 90000, "shipping": "express"}}' \
  --query executionArn --output text > last-run.txt
```

Check its status:

```bash
sleep 5
aws stepfunctions describe-execution --execution-arn "$(cat last-run.txt)" --query status
```

It is `RUNNING`, and it isn't using any computing time. The workflow sent a message with a **task token** and now waits for someone to return that token, for an hour in our case.

### Step 7.2: Decide

Save this as `decide.sh`:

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

Approve the order:

```bash
chmod +x decide.sh
./decide.sh approve
```

See how the run ended:

```bash
sleep 5
aws stepfunctions describe-execution --execution-arn "$(cat last-run.txt)" --query "[status, output]"
```

Start another large order:

```bash
aws stepfunctions start-execution --state-machine-arn "$MACHINE_ARN" \
  --input '{"detail": {"orderId": "o-14", "totalCents": 90000, "shipping": "express"}}' \
  --query executionArn --output text > last-run.txt
```

Reject this one:

```bash
./decide.sh reject
```

See how it ended:

```bash
sleep 5
aws stepfunctions describe-execution --execution-arn "$(cat last-run.txt)" --query "[status, error, cause]"
```

The first order is charged after the approval. The second is cancelled, with the cause `Rejected`. If nobody answers, the task ends with `States.Timeout`, and the same `Catch` cancels the order.

In a real system, the message would lead to an email or a page with two buttons. Treat the token like a password, because anyone who has it and may call Step Functions can answer.

- [ ] One order was approved and one was rejected
- [ ] You know why the task has a timeout

> **For the exam:** "wait for human approval" or "wait for an external system" means `.waitForTaskToken` in a **Standard** workflow. `.sync` waits for an AWS job to finish. With neither, Step Functions goes on as soon as the service has accepted the request.

## Level 8: Connect everything

**Goal:** let each event start the workflow, and be told when messages fail.

### Step 8.1: Start the workflow from the rule

EventBridge needs a role before it can start your state machine:

Write a policy that allows starting this workflow only:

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

Create the role:

```bash
./create-role.sh start events start-policy.json
```

Add the workflow to the rule as a target:

```bash
sleep 10
aws events put-targets --rule dva-lab-orders --event-bus-name dva-lab-shop \
  --targets "Id=workflow,Arn=${MACHINE_ARN},RoleArn=arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-start-role" \
  --query FailedEntryCount
```

Place two orders, one with a card that is declined:

```bash
./call.sh place-order '{"orders": [
  {"orderId": "o-20", "totalCents": 2500, "shipping": "express"},
  {"orderId": "o-21", "totalCents": 3500, "shipping": "standard", "card": "declined"}
]}'
```

Wait half a minute, then see how the runs ended:

```bash
sleep 30
aws stepfunctions list-executions --state-machine-arn "$MACHINE_ARN" \
  --max-items 2 --query "executions[].status"
```

See which order was packed:

```bash
aws logs tail /aws/lambda/dva-lab-pack --since 5m --format short | grep -E "o-2[01]"
```

One run succeeded and one failed, and only `o-20` was packed. It passed through EventBridge, Step Functions, SNS, SQS and Lambda, and none of your functions knows about another one.

### Step 8.2: Set an alarm on the dead-letter queue

A dead-letter queue is useful only if somebody looks at it:

Create an alarm that fires on the first message:

```bash
aws cloudwatch put-metric-alarm --alarm-name dva-lab-packing-dlq \
  --namespace AWS/SQS --metric-name ApproximateNumberOfMessagesVisible \
  --dimensions Name=QueueName,Value=dva-lab-packing-dlq \
  --statistic Maximum --period 60 --evaluation-periods 1 \
  --threshold 0 --comparison-operator GreaterThanThreshold --treat-missing-data notBreaching
```

Check its settings:

```bash
aws cloudwatch describe-alarms --alarm-names dva-lab-packing-dlq \
  --query "MetricAlarms[].[MetricName, Threshold]"
```

Add `--alarm-actions` with an SNS topic to get an email. Two more metrics to watch:

- **`ApproximateAgeOfOldestMessage`** rises when workers can't keep up. It often says more than the number of messages.
- **`ExecutionsFailed`** for the state machine. Remember that a declined card counts as a failure here too.

| Choose | When |
| --- | --- |
| SQS | Work must wait safely until one worker is ready |
| SNS | Many receivers need the same message at once |
| EventBridge | Rules depend on the content, or events come from AWS services or partners |
| Step Functions | Several steps need order, retries, choices or waiting |

- [ ] One event travelled through the whole system
- [ ] You can explain the table in your own words

## Level 9: Rebuild it with AWS SAM

**Goal:** describe the whole system in one file.

It uses the zip files and the `order.asl.json` file that you already have. Save this as `template.yaml`:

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

Load the settings, and check the template for mistakes:

```bash
source lab.env
sam validate --lint --region "$AWS_REGION"
```

Deploy the stack:

```bash
sam deploy --stack-name dva-lab-back-office --region "$AWS_REGION" --resolve-s3 \
  --capabilities CAPABILITY_IAM --no-confirm-changeset \
  --parameter-overrides "Runtime=$RUNTIME"
```

- `DefinitionSubstitutions` fills in the same `${…}` markers that you replaced with `sed`.
- The `SQS` event adds the event source mapping **and** the queue permissions. The `EventBridgeRule` event adds the rule **and** the role that starts the workflow.
- SAM doesn't write the queue policy for SNS here, because the subscription is a separate resource. Forgetting it gives you the silent failure from Level 3.

- [ ] The template passes validation, and the stack is created
- [ ] You can point to the two things that SAM added for each event

## When something goes wrong

| What you see | Likely cause | What to do |
| --- | --- | --- |
| A subscribed queue stays empty | The queue policy doesn't allow the topic, or the filter doesn't match | Check the policy, then the message attributes |
| The same message is processed again and again | It isn't deleted, or the visibility timeout is too short | Raise the timeout, and return only real failures |
| Good messages are repeated with a bad one | The mapping has no `ReportBatchItemFailures` | Turn it on and return `batchItemFailures` |
| A failed message disappears | The function hid the error | Return its ID in `batchItemFailures` |
| `The provided execution role does not have permissions to call ReceiveMessage on SQS` | The function's role can't read the queue | Add the three SQS actions from Step 4.2 |
| `Queue visibility timeout … is less than Function timeout` | The queue's timeout is too short | Use at least six times the function timeout |
| An event reaches nobody | No rule matches, or it went to the default bus | Use `test-event-pattern`, and check `EventBusName` |
| The rule matches, but the target doesn't run | The target's policy or role is missing | Look at the rule's `FailedInvocations` metric |
| `States.TaskFailed` with `AccessDenied` | The workflow's role lacks a permission | Add the action for that one resource |
| `Catch` doesn't see your error | The error has another name | Look at `Error` in the run's history |
| A workflow stays `RUNNING` | Nobody returned the task token | Return it, and always set a timeout |
| `PurgeQueueInProgress` | A queue can be purged once every 60 seconds | Wait a minute |

## Clean up

Run this from the `~/dva-messaging-lab` folder. It deletes only what the lab created. If you skipped a level, ignore the "not found" messages for it.

### Step 1: Delete the SAM system

```bash
source lab.env
sam delete --stack-name dva-lab-back-office --region "$AWS_REGION" --no-prompts
```

### Step 2: Delete the connections first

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

### Step 3: Delete the workflow, topic, queues and alarm

```bash
aws stepfunctions delete-state-machine --state-machine-arn "$MACHINE_ARN"
aws sns delete-topic --topic-arn "$TOPIC_ARN"
for url in "$PACKING_URL" "$DLQ_URL" "$EXPRESS_URL" "$AUDIT_URL" "$APPROVAL_URL"; do
  aws sqs delete-queue --queue-url "$url"
done
aws cloudwatch delete-alarms --alarm-names dva-lab-packing-dlq
```

### Step 4: Delete the functions and roles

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

### Step 5: Check that nothing is left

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

All five should come back empty, unless you still have resources from another lab. A deleted queue can stay in the list for up to a minute. SAM keeps its own bucket for deployments, called `aws-sam-cli-managed-default…`. Leave it if you use SAM elsewhere.

- [ ] No lab queues, topics, workflows, functions or roles are left
- [ ] You checked the billing page a day later

## Flashcards

- What happens when an SQS message is received but not deleted? :: It is hidden for the visibility timeout, and then it appears again.
- What does long polling do? :: It waits up to 20 seconds for a message, which means fewer empty responses and a lower cost.
- What does a FIFO queue keep in order? :: Messages in the same message group.
- How long does a FIFO queue drop duplicates? :: For 5 minutes.
- An SNS topic publishes, but the subscribed queue stays empty. What are the two usual reasons? :: The queue's access policy doesn't allow the topic, or the filter policy doesn't match.
- What does an empty `batchItemFailures` list mean? :: Every message in the batch worked, so Lambda deletes them all.
- How long should the queue's visibility timeout be for a Lambda function? :: At least six times the function's timeout.
- What must you check after `PutEvents` returns 200? :: `FailedEntryCount`, or the `ErrorCode` of each entry.
- What is the difference between `Retry` and `Catch`? :: `Retry` runs the same step again. `Catch` moves to another step when retrying doesn't help.
- How does a workflow wait for a person? :: With `.waitForTaskToken`, in a Standard workflow.
- Which workflow type can run for up to a year? :: Standard. Express runs for up to 5 minutes.
- How do you send messages back from a dead-letter queue? :: With a redrive, `StartMessageMoveTask`.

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

A worker reads messages from an SQS standard queue with the default visibility timeout. Each message takes about 2 minutes to process, and the worker deletes it at the end. Many messages are processed more than once.

What is the most direct fix?

- A. Turn on long polling
- B. Lower the message retention period
- C. Add a dead-letter queue with a `maxReceiveCount` of 1
- D. Raise the visibility timeout above the processing time

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** After 30 seconds the message becomes visible while the first worker is still busy, so another worker takes it. A longer timeout keeps it hidden until it is deleted. Long polling reduces empty responses. A shorter retention period only deletes waiting messages earlier. A `maxReceiveCount` of 1 would move messages that are still being processed to the dead-letter queue.

</details>

## Question 2

**Domain:** Development with AWS Services
**Topic:** Lambda and SQS

A Lambda function reads batches of 10 messages from an SQS queue. When one message can't be processed, the function throws an error, and all 10 messages are processed again.

Which TWO changes make Lambda repeat only the failed message? (Select TWO.)

- A. Add `ReportBatchItemFailures` to the event source mapping
- B. Set the function's reserved concurrency to 1
- C. Catch each error, and return the failed message IDs in `batchItemFailures`
- D. Raise the batch size to 100
- E. Subscribe the function to an SNS topic as well

<details>
<summary>Answer</summary>

**Answer:** A, C

**Explanation:** The function has to report which messages failed, and the mapping has to be told to read that report. Either one alone isn't enough. Concurrency and batch size don't change how a failed batch is handled. An SNS subscription would add more copies of the messages.

</details>

## Question 3

**Domain:** Development with AWS Services
**Topic:** Fan-out

An order service must send each order to a billing system and a shipping system. Each must work at its own pace and lose nothing if it is offline for an hour. Shipping needs only orders for physical goods.

Which design needs the least code?

- A. One SQS queue that both systems read
- B. An SNS topic with an SQS queue for each system, and a filter policy on the shipping subscription
- C. A Lambda function that calls both systems one after the other
- D. An SNS topic with an HTTP subscription for each system

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The topic gives each queue its own copy, the queues hold messages while a system is offline, and the filter drops what shipping doesn't need. Two systems on one queue would share the messages, so each would miss some. A function would need code for retries and filtering. With HTTP subscriptions, SNS stops trying after its retry policy ends, and nothing holds the messages by default.

</details>

## Question 4

**Domain:** Development with AWS Services
**Topic:** Step Functions

A claims process calls three services, and then waits up to 5 days for a manager's decision before it pays. Nothing may be paid twice because of the workflow type.

Which solution fits?

- A. An Express workflow with a `Wait` state of 5 days
- B. A Lambda function that checks for a decision in a loop
- C. A Standard workflow with a task that uses `.waitForTaskToken`
- D. An Express workflow with a task that uses `.sync`

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Standard workflows run for up to a year, follow an exactly-once model and can wait for a token. Express workflows end after 5 minutes and support neither `.waitForTaskToken` nor `.sync`. A Lambda function can't run for days.

</details>

## Question 5

**Domain:** Troubleshooting and Optimization
**Topic:** EventBridge

An application calls `PutEvents` with 10 entries at a time. Every call returns HTTP 200, but some events never reach the bus.

What should the developer do?

- A. Check `FailedEntryCount`, and send the failed entries again
- B. Add an archive to the event bus
- C. Add a dead-letter queue to the rule's target
- D. Change the rule's pattern to match every event

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** `PutEvents` can succeed while single entries fail, for example because of throttling. The response lists the result of each entry in order. An archive keeps only events that the bus received. A target's dead-letter queue is for events that matched a rule but couldn't be delivered. A wider pattern doesn't help events that never arrived.

</details>
