# Week 4 project: one order, two pizzas, three charges

**Domains:** Development with AWS Services, Troubleshooting and Optimization

A delivery service has grown quickly, and its queues work hard. But the complaints are strange: "I got two pizzas", "I was charged twice", "I cancelled, and it came anyway", "I paid, and nobody came". No line in the log says `error`. Each part does exactly what AWS promises. The system was just built on promises that AWS never made.

```flow
Order events: placed, cancelled
**SQS FIFO** queue: keeps the order of events **for each customer's order**
`kitchen` function: cooks, and skips what it has done before
**Step Functions**: charge, then find a courier, and refund if nobody comes
**DynamoDB**: remembers finished work for a day
```

> **How to use a project:** every stage has the same four parts. **Build it simply**, **Watch it break**, **Fix it**, **Prove it**. Before you read the fix, write down which promise you relied on.

## Objectives

- [ ] Choose a visibility timeout that fits the work
- [ ] Make a consumer idempotent, with a memory that cleans itself up
- [ ] Keep events in order, without one slow queue for everybody
- [ ] Undo finished steps when a later step fails

## Stage 0: Get ready

### What you need

- An AWS account that you use for learning, never one that runs real systems
- An IAM identity that can manage Lambda, SQS, Step Functions, DynamoDB, IAM and CloudWatch Logs. Don't use the root user.
- AWS CLI version 2, `zip`, `curl`, and a terminal running bash or zsh. On Windows, use WSL.

The code is in **Node.js** and runs on AWS, so you don't have to install it, unless a stage says so.

### Step 0.1: Make a folder

```bash
mkdir -p ~/dva-duplicates && cd ~/dva-duplicates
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

> **Cost:** a few hundred requests to services with a monthly free amount. Expect less than US$0.01. Finish with the clean-up.

## Stage 1: Two cooks, one pizza order

**Goal:** make sure that a message stays hidden as long as somebody is working on it.

### Build it simply

Create a queue for the orders. Somebody thought that 3 seconds of hiding would make the system quicker:

```bash
ORDERS_URL=$(aws sqs create-queue --queue-name dva-lab-orders \
  --attributes VisibilityTimeout=3 --query QueueUrl --output text)
echo "export ORDERS_URL=$ORDERS_URL" >> lab.env
source lab.env
```

Save this as `cook.sh`. A cook takes an order from the queue, needs 5 seconds for it, and then deletes the message:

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

Save this as `shift.sh`. Ana begins, and Ben joins her 4 seconds later:

```bash
#!/bin/bash
./cook.sh Ana &
sleep 4
./cook.sh Ben
wait
```

### Watch it break

One pizza is ordered, and both cooks are at work:

```bash
chmod +x cook.sh shift.sh
aws sqs send-message --queue-url "$ORDERS_URL" --message-body "one pizza for Gita" --query MessageId
./shift.sh
```

Both cook the **same** pizza. SQS doesn't know whether Ana is still working. It only knows that 3 seconds have passed without a deletion, so it assumes that she has dropped the order, and gives it to the next one. That is a good rule: otherwise, orders would be lost when a worker crashes. Only the time was wrong.

### Fix it: a visibility timeout that fits

The message must stay hidden longer than the work can take, with room to spare:

```bash
aws sqs set-queue-attributes --queue-url "$ORDERS_URL" --attributes VisibilityTimeout=60
```

### Prove it

Another order, and the same shift:

```bash
aws sqs send-message --queue-url "$ORDERS_URL" --message-body "one pizza for Hugo" --query MessageId
./shift.sh
```

Ana cooks, and Ben has nothing to do.

If you can't know how long the work takes, start with a short time and **extend** it while you are working, with `aws sqs change-message-visibility`. This is called a heartbeat.

- [ ] You can say what a much too **long** timeout would do after a crash

> **For the exam:** if Lambda reads the queue, set the visibility timeout to at least **6 times** the function's timeout. A message can be hidden for at most 12 hours.

## Stage 2: Charged twice

**Goal:** make a repeated message harmless.

### Build it simply

A function reads the same queue and charges the customers. Create the table of charges:

```bash
aws dynamodb create-table --table-name dva-lab-charges \
  --attribute-definitions AttributeName=orderId,AttributeType=S AttributeName=id,AttributeType=S \
  --key-schema AttributeName=orderId,KeyType=HASH AttributeName=id,KeyType=RANGE \
  --billing-mode PAY_PER_REQUEST --query TableDescription.TableStatus
aws dynamodb wait table-exists --table-name dva-lab-charges
```

Save this as `bill.mjs`:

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

It may read the queue and write to two tables. You need the second one later:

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

Connect the queue to the function:

```bash
aws lambda create-event-source-mapping --function-name dva-lab-bill --batch-size 5 \
  --event-source-arn "arn:aws:sqs:${AWS_REGION}:${ACCOUNT_ID}:dva-lab-orders" --query State
```

### Watch it break

Save this as `order.sh`:

```bash
#!/bin/bash
aws sqs send-message --queue-url "$ORDERS_URL" --query MessageId \
  --message-body "{\"orderId\": \"$1\", \"cents\": $2}" > /dev/null
echo "sent $1"
```

Save this as `charges.sh`. It lists what each customer paid:

```bash
#!/bin/bash
aws dynamodb scan --table-name dva-lab-charges --consistent-read \
  --query "Items[].[orderId.S, cents.N]" --output text | sort
```

Ida orders in a lift. The message arrives, but the answer gets lost, so her app sends it again:

```bash
chmod +x order.sh charges.sh
./order.sh ida-1 2500
./order.sh ida-1 2500
```

Look at the charges:

```bash
sleep 30
./charges.sh
```

Ida paid twice. The right visibility timeout doesn't help, because these are **two messages**. And even without the app's mistake, a standard queue promises **at least once**: on rare occasions, it delivers one message twice. So repeats are normal, and your code has to expect them.

### Fix it: remember what you have done

Before the function charges, it writes down the order's ID, but only if it isn't there yet. Both happen in **one transaction**: either the note and the charge exist, or neither does.

Create the memory. Entries disappear by themselves after a day, with **TTL**:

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

Save this as `bill.mjs`:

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

A repeat isn't an error. The function ends normally, so SQS deletes the message.

Deploy it:

```bash
./deploy.sh bill
```

### Prove it

Jon's app sends his order three times:

```bash
for n in 1 2 3; do ./order.sh jon-1 1800; done
```

Look at the charges, and at the log:

```bash
sleep 30
./charges.sh
aws logs tail /aws/lambda/dva-lab-bill --since 5m --format short | grep -o "jon-1.*" | sort | uniq -c
```

Three messages, and one charge. Doing something twice has the same effect as doing it once: that is **idempotent**.

> **Still a limit:** the transaction protects only data in DynamoDB. If a real bank takes the money, send the order's ID along as its **idempotency key**. Then the bank refuses the repeat.

- [ ] You can say what goes wrong if you write the note first and charge afterwards, without a transaction

> **For the exam:** "duplicates must not be processed twice" in a standard queue means an idempotent consumer with a **conditional write**. TTL deletes items within a few days after they expire, not to the second. **Powertools for AWS Lambda** has a ready-made idempotency tool.

## Stage 3: Cancelled, and cooked anyway

**Goal:** process the events of one order in the sequence in which they happened.

### Build it simply

The kitchen gets two kinds of events: `placed` and `cancelled`. Create a queue and a table for it:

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

Save this as `kitchen.mjs`. `ovenBusy` plays an ordinary small problem: the first attempt fails, and the second works:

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

It may read both queues of this stage, and use its table:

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

Connect the queue, and let the function report single failures:

```bash
MAPPING_ID=$(aws lambda create-event-source-mapping --function-name dva-lab-kitchen --batch-size 10 \
  --event-source-arn "arn:aws:sqs:${AWS_REGION}:${ACCOUNT_ID}:dva-lab-events" \
  --function-response-types ReportBatchItemFailures --query UUID --output text)
```

### Watch it break

Save this as `event.sh`:

```bash
#!/bin/bash
aws sqs send-message --queue-url "$EVENTS_URL" --query MessageId \
  --message-body "{\"orderId\": \"$1\", \"type\": \"$2\", \"ovenBusy\": ${3:-false}}" > /dev/null
echo "$1 $2"
```

Carla orders while the oven is busy, and cancels a moment later:

```bash
chmod +x event.sh
./event.sh carla-1 placed true
./event.sh carla-1 cancelled
```

Wait until the failed message has come back, then look at the log and the table:

```bash
sleep 90
aws logs tail /aws/lambda/dva-lab-kitchen --since 5m --format short | grep -o "carla-1.*"
aws dynamodb scan --table-name dva-lab-kitchen --query "Items[].[orderId.S, state.S]" --output text
```

The kitchen is **cooking** an order that was cancelled. `placed` failed and had to wait. Meanwhile, `cancelled` found nothing to cancel. Then `placed` came back, as if nothing had happened. A standard queue promises only its **best effort** for the order, and each retry mixes it up.

### Fix it: a FIFO queue, with one group for each order

A **FIFO** queue keeps the sequence within a **message group**. As long as a message of a group is open, the next one of this group has to wait. Other groups go on.

Create one, and disconnect the old queue:

```bash
aws lambda delete-event-source-mapping --uuid "$MAPPING_ID" --query State
FIFO_URL=$(aws sqs create-queue --queue-name dva-lab-events.fifo \
  --attributes FifoQueue=true,VisibilityTimeout=60 --query QueueUrl --output text)
echo "export FIFO_URL=$FIFO_URL" >> lab.env
source lab.env
```

There is a trap. One batch can hold `placed` **and** `cancelled`. If only the first is reported as failed, the second is done, and the order is lost again. So after a failure, the function must also give back everything that follows in the **same group**:

```bash
perl -0pi -e 's/  const batchItemFailures = \[\];\n/  const batchItemFailures = [];\n  const stopped = new Set();\n/; s/    try \{\n      const result/    if (stopped.has(event.orderId)) {\n      console.log(`\${event.orderId} \${event.type}: has to wait`);\n      batchItemFailures.push({ itemIdentifier: messageId });\n      continue;\n    }\n    try {\n      const result/; s/      batchItemFailures\.push\(\{ itemIdentifier: messageId \}\);\n    \}\n  \}/      batchItemFailures.push({ itemIdentifier: messageId });\n      stopped.add(event.orderId);\n    }\n  }/' kitchen.mjs
sed -n '/^export const handler/,$p' kitchen.mjs
```

Deploy it, and connect the new queue:

```bash
./deploy.sh kitchen
aws lambda create-event-source-mapping --function-name dva-lab-kitchen --batch-size 10 \
  --event-source-arn "arn:aws:sqs:${AWS_REGION}:${ACCOUNT_ID}:dva-lab-events.fifo" \
  --function-response-types ReportBatchItemFailures --query State
```

Save this as `event.sh`. The order is the group, and the same event sent twice counts once:

```bash
#!/bin/bash
aws sqs send-message --queue-url "$FIFO_URL" --query MessageId \
  --message-group-id "$1" --message-deduplication-id "$1-$2" \
  --message-body "{\"orderId\": \"$1\", \"type\": \"$2\", \"ovenBusy\": ${3:-false}}" > /dev/null
echo "$1 $2"
```

### Prove it

Dina does the same as Carla. Emil orders at the same time, without any trouble:

```bash
./event.sh dina-1 placed true
./event.sh dina-1 cancelled
./event.sh emil-1 placed
```

Look at the log and the table:

```bash
sleep 90
aws logs tail /aws/lambda/dva-lab-kitchen --since 3m --format short | grep -oE "(dina|emil)-1.*"
aws dynamodb scan --table-name dva-lab-kitchen --query "Items[].[orderId.S, state.S]" --output text | sort
```

Dina's order ends as `cancelled`. Her events waited for each other, and Emil didn't have to wait for Dina.

- [ ] You can say what would happen with one single group ID for all orders

> **For the exam:** a FIFO queue needs the ending `.fifo`. It drops messages with the same **deduplication ID** for **5 minutes**. Later repeats get through, so the consumer should be idempotent all the same. In each group, only one batch is processed at a time, so many groups mean much speed.

## Stage 4: Paid, and nobody came

**Goal:** undo the first step when the second one fails.

### Build it simply

Before the kitchen starts, two things must happen: the customer pays, and a courier is found. Two functions do that.

Save this as `pay.mjs`. The entry's ID is the action, so a repeated charge or refund changes nothing:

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

Save this as `courier.mjs`. Nobody drives to some addresses, and in some streets you have to ask several times:

```javascript
const problem = (name, message) => Object.assign(new Error(message), { name });

export const handler = async ({ address, attempt = 0 }) => {
  if (address === "far away") throw problem("NoCourier", "nobody drives there");
  if (address === "busy street" && attempt < 2) throw problem("CourierBusy", "all couriers are on the road");
  return { courier: "Farah", attempt };
};
```

Create both:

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

Save this as `accept.mjs`. It simply calls one after the other:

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

Create it:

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

### Watch it break

Ana lives far away:

```bash
./invoke.sh accept '{"orderId": "ana-1", "cents": 3200, "address": "far away"}'
```

Look at her charges:

```bash
./charges.sh | grep ana
```

Ana paid 32 dollars, and nobody will come. You could add `try` and `catch` with a refund. But what if the function runs into its timeout, or its environment dies, **between** the two calls? Then no `catch` runs, and nobody knows how far the order had got. A transaction, as in Stage 2, can't help either: a bank and a courier company don't share a database.

### Fix it: a saga in Step Functions

A **saga** has a counter-step for every step that can't be taken back: `charge` has `refund`. **Step Functions** remembers after each step where the order is, even if everything around it crashes.

Save this as `saga.json`:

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

- **`Retry`** is for problems that pass: the waiting time doubles each time, and **jitter** spreads the attempts, so that a thousand orders don't ask at the same moment.
- **`Catch`** is for problems that stay. `NoCourier` isn't in the retry list, so it goes to `Refund` at once.
- **`Refund`** tries much harder than the others. Giving up here would mean keeping somebody's money.

Create the role of the workflow:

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

Create the workflow:

```bash
MACHINE_ARN=$(aws stepfunctions create-state-machine --name dva-lab-accept --type STANDARD \
  --definition file://saga.json --role-arn "arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-saga-role" \
  --query stateMachineArn --output text)
echo "export MACHINE_ARN=$MACHINE_ARN" >> lab.env
source lab.env
```

### Prove it

Save this as `accept.sh`. It starts the workflow, waits for its end and shows the customer's charges:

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

Ben lives around the corner:

```bash
chmod +x accept.sh
./accept.sh ben-1 "main street"
```

Carla lives in a busy street:

```bash
./accept.sh carla-2 "busy street"
```

Ana tries again, and still lives far away:

```bash
./accept.sh ana-2 "far away"
```

Ben and Carla get their food. Carla's courier was found on the third attempt, and she was still charged only once. Ana's charge was followed by a refund, so she paid nothing in the end.

- [ ] You can name the counter-step for "send an email"

> **For the exam:** "several services, and all steps must succeed or be undone" means the **saga** pattern in Step Functions. **Standard** workflows run each step exactly once, unless you define a `Retry`, and may last a year. **Express** workflows are cheaper for short, frequent work, and run at least once.

## What you built

| It broke because | You added | Remember |
| --- | --- | --- |
| The message came back too early | A fitting visibility timeout | Longer than the work, always |
| A message was there twice | A conditional write with TTL | Expect every message twice |
| A retry changed the sequence | A FIFO queue with groups | Order within a group, speed between groups |
| The second step failed | A saga with a refund | Every step needs a way back |

### Go further

- [ ] Add a dead-letter queue to both queues, and an alarm when something lands there.
- [ ] Let the saga send the `placed` event to the FIFO queue as its last step, without a function.
- [ ] Replace your own memory in `bill.mjs` with the idempotency tool of Powertools for AWS Lambda.

## Clean up

Delete the connections first, so that no function starts any more:

```bash
source lab.env
for name in bill kitchen; do
  for id in $(aws lambda list-event-source-mappings --function-name "dva-lab-$name" \
    --query "EventSourceMappings[].UUID" --output text); do
    aws lambda delete-event-source-mapping --uuid "$id" --query State
  done
done
```

Delete the workflow, the queues and the tables:

```bash
aws stepfunctions delete-state-machine --state-machine-arn "$MACHINE_ARN"
for url in "$ORDERS_URL" "$EVENTS_URL" "$FIFO_URL"; do
  aws sqs delete-queue --queue-url "$url"
done
for table in charges done kitchen; do
  aws dynamodb delete-table --table-name "dva-lab-$table" --query TableDescription.TableStatus
done
```

Delete the functions and the roles:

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

`courier` never had a policy of its own, so ignore one "not found" message. Check that nothing is left. All four lists should be empty:

```bash
sleep 60
aws lambda list-functions --query "Functions[?starts_with(FunctionName, 'dva-lab')].FunctionName"
aws sqs list-queues --queue-name-prefix dva-lab --query QueueUrls
aws stepfunctions list-state-machines --query "stateMachines[?starts_with(name, 'dva-lab')].name"
aws iam list-roles --query "Roles[?starts_with(RoleName, 'dva-lab')].RoleName"
```

- [ ] All four lists are empty

## Flashcards

- What does the visibility timeout do? :: It hides a received message from others, until it is deleted or the time is over.
- Which visibility timeout fits a queue that Lambda reads? :: At least 6 times the function's timeout.
- What does a standard queue promise about delivery? :: At least once, in roughly the right order.
- What does idempotent mean? :: Doing something again has no further effect.
- How do you recognise a repeated message with DynamoDB? :: With a conditional write: `attribute_not_exists` on the ID.
- Within what does a FIFO queue keep the order? :: Within a message group.
- A message of a FIFO batch fails. What must the function report? :: This message and all later ones of the same group.
- What is a saga? :: A series of steps in which each has a counter-step that undoes it.

## Sources

- [Amazon SQS visibility timeout](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-visibility-timeout.html)
- [Using Lambda with Amazon SQS](https://docs.aws.amazon.com/lambda/latest/dg/with-sqs.html)
- [Handling errors for an SQS event source in Lambda](https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-errorhandling.html)
- [Using time to live (TTL) in DynamoDB](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/TTL.html)
- [Handling errors in Step Functions workflows](https://docs.aws.amazon.com/step-functions/latest/dg/concepts-error-handling.html)

## Question 1

**Domain:** Development with AWS Services
**Topic:** Amazon SQS

Workers read messages from a standard queue. A job takes up to 4 minutes. Some jobs are done twice by different workers, although no worker fails. The queue uses default settings.

What is the cause?

- A. The messages are too large
- B. The visibility timeout is shorter than the job
- C. The queue has no dead-letter queue
- D. The workers use long polling

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The default is 30 seconds. After that, the message becomes visible again, and another worker takes it. Size (A) and long polling (D) don't cause repeats. A dead-letter queue (C) collects messages that fail too often.

</details>

## Question 2

**Domain:** Development with AWS Services
**Topic:** Amazon SQS FIFO

An application must process the events of each account in order. There are 50,000 accounts, and the events of different accounts are independent. Throughput matters.

Which design fits BEST?

- A. A standard queue with a timestamp in each message
- B. A FIFO queue with the same message group ID for all messages
- C. A FIFO queue with the account ID as the message group ID
- D. One standard queue for each account

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The order is kept within each account, and different accounts run in parallel. With one group (B), everything waits in a single line. A standard queue (A) can deliver in any order, and 50,000 queues (D) are a lot of work and still don't promise an order.

</details>

## Question 3

**Domain:** Development with AWS Services
**Topic:** AWS Step Functions

A booking consists of three calls: charge a card, reserve a hotel, reserve a flight. If a later call fails for good, the earlier ones must be undone. Calls sometimes fail for a short time.

What should the developer use?

- A. A Step Functions workflow with `Retry`, and `Catch` that leads to compensating steps
- B. A DynamoDB transaction around the three calls
- C. A single Lambda function with a longer timeout
- D. An SNS topic with three subscribers

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** `Retry` handles short failures, and `Catch` starts the steps that undo what was done. A DynamoDB transaction (B) can't include other companies' systems. A function (C) can stop between two calls and forget its state, and with SNS (D), nobody knows whether all three succeeded.

</details>
