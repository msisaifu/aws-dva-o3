# Messaging lab in the AWS console

**Domains:** Development with AWS Services, Troubleshooting and Optimization

This is the console version of the messaging lab. You build the back office of an online shop with SQS, SNS, EventBridge and Step Functions. An order is announced, approved, charged and packed, and one bad order never stops the others. You build it by clicking, with real screenshots of the important screens. **Every level starts with the theory, then you do it in the console.** All the code is in **Python and Node.js**.

```flow
**place-order** announces an order on an **EventBridge** bus
A rule starts a **Step Functions** workflow: approve, charge, try again or cancel
**SNS** tells everyone about the paid order
**SQS** packing queue, read by the **pack** function | **SQS** express queue
Messages that keep failing wait in a **dead-letter queue**
```

The levels have the same numbers and topics as in the [CLI version](messaging.html). Doing both is good practice, but clean up one before you start the other, because they use the same names. Every level ends with a checklist, which is a good place to stop.

## Objectives

- [ ] Send, receive, hide and delete messages in a queue
- [ ] Choose between standard and FIFO queues
- [ ] Copy one message to several queues, and filter it
- [ ] Process batches with Lambda, and isolate bad messages
- [ ] Route events by their content
- [ ] Build a workflow with choices, retries and a human approval
- [ ] Choose the right service for a question in the exam

## Level 0: Get ready

### What you need

- An AWS account that you use for learning, never one that runs real systems
- An IAM identity that can manage SQS, SNS, EventBridge, Step Functions, Lambda, IAM, CloudWatch, S3 and CloudFormation. Don't use the root user.
- A web browser. One step needs a command, and you run it in **AWS CloudShell**, a terminal inside the console.
- For Level 9, a way to make a zip file

New to Lambda? Do the [Lambda console lab](lambda-console.html) first. This one explains messaging in full and moves quickly through roles and functions.

> **Choose your language** with the tabs on any code block: Python or Node.js. Stay with it until the end.

> **Cost:** these services charge for requests, events and workflow steps, and this lab uses a few hundred at most, so it costs very little. A Lambda trigger keeps checking its queue even when nothing is happening, and those checks are requests too. Always finish with the clean-up, and set up an AWS Budgets alert first.

### Step 0.1: Choose your Region

Sign in to the AWS console, open the Region menu at the top right, and choose **Asia Pacific (Singapore)**, `ap-southeast-1`.

The screenshots were taken in December 2026. AWS changes the console often, so a button may have moved. In the pictures and the text, `111122223333` stands for your account number. **Replace it with your own.**

- [ ] You are in the Singapore Region

## Level 1: A queue

**Goal:** put a message in a queue, and see why receiving it doesn't remove it.

### Theory: How a queue works

**Amazon SQS** keeps messages until a worker has finished with them. The sender and the worker don't have to run at the same time.

```flow
**Receive:** the message is hidden, and the worker gets a receipt handle
Worker finishes in time: it **deletes** the message | Worker crashes or is too slow: the message **appears again**
```

- The **visibility timeout** is how long a received message stays hidden. The default is 30 seconds and the most is 12 hours.
- The **receipt handle** stands for one delivery. A worker needs it to delete the message.
- **Long polling** lets a request wait up to 20 seconds for a message, instead of returning empty at once. It means fewer requests and a lower bill.

A standard queue delivers **at least once**. Your code must cope with seeing the same message twice.

### Step 1.1: Create the queue

1. In **SQS**, choose **Create queue**. Keep **Standard**, and enter the name `dva-lab-packing`.
2. Set **Receive message wait time** to 10. This turns on long polling.

![The settings of the queue. A wait time above 0 means long polling.](images/messaging/queue-settings.webp)

3. Leave everything else as it is, and choose **Create queue**.

> **Newer than many exam questions:** a message can now be 1 MiB (1,024 KiB). The limit used to be 256 KB. Larger data still belongs in S3, with only a link in the message.

### Step 1.2: Send and receive

1. Choose **Send and receive messages**. Enter this body, and choose **Send message**:

```json
{"orderId": "o-1", "shipping": "standard"}
```

2. Further down, choose **Poll for messages**. The message appears with a **Receive count** of 1.
3. Wait until the polling has finished, 30 seconds. Then choose **Poll for messages** again.

![The same message again, now with a receive count of 2.](images/messaging/receive-again.webp)

Nobody deleted the message, so it came back when its visibility timeout ended.

### Step 1.3: Finish the work

Tick the message, and choose **Delete** twice. Poll once more: the queue is empty.

- [ ] You saw the receive count go up
- [ ] You can explain why a worker has to delete a message

> **Exam link:** "messages are processed twice" usually means that the visibility timeout is shorter than the work. Raise it, or call `ChangeMessageVisibility` while working.

## Level 2: When order matters

**Goal:** see a FIFO queue drop a duplicate and keep the order.

### Theory: FIFO queues

| | Standard | FIFO |
| --- | --- | --- |
| Order | Best effort | Kept within a **message group** |
| Duplicates | Possible | Dropped for 5 minutes |
| Name | Anything | Ends in `.fifo` |

Groups are independent. Use the order's ID as the group, not one group for everything, or all the work waits in a single line.

The queue recognises a duplicate by its **deduplication ID**. With **content-based deduplication**, it makes that ID from the body. If two real messages can look the same, send your own ID instead.

### Step 2.1: Send four, receive three

1. Create another queue. Choose **FIFO**, enter the name `dva-lab-steps.fifo`, turn on **Content-based deduplication**, and choose **Create queue**.
2. Choose **Send and receive messages**. Send these four bodies one by one, each with the **Message group ID** `order-1`. If the console keeps the old text, replace it:

```text
order-1 paid
order-1 paid
order-1 packed
order-1 shipped
```

3. Choose **Poll for messages**. Only three arrive. SQS accepted the second `order-1 paid`, but didn't store it again.
4. Go back to the queue, and choose **Delete**.

- [ ] The duplicate was dropped
- [ ] You know why the group ID matters for speed

> **Exam link:** standard queues also accept a message group ID now. There it only shares the queue fairly between groups. It doesn't keep the order.

## Level 3: One message, several readers

**Goal:** copy each paid order to two queues, with only express orders in one of them.

### Theory: Fan-out

Two workers on one queue **share** its messages. To give each system its own copy, publish to an **SNS topic**, and subscribe a queue for each system. This is called **fan-out**.

- A **filter policy** decides which messages a subscriber gets. It looks at the message **attributes** by default, or at the body if you choose that.
- **Raw message delivery** puts only your message in the queue. Without it, the body is a larger JSON document from SNS, with your message as text inside it.
- A queue refuses messages from a topic until its **access policy** allows them.

### Step 3.1: Create the topic and the second queue

1. In **SQS**, create the standard queue `dva-lab-express` with the default settings.
2. In **SNS**, choose **Topics**, then **Create topic**. Choose **Standard**, enter the name `dva-lab-paid-orders`, and choose **Create topic**.

### Step 3.2: Subscribe both queues

1. On the topic's page, choose **Create subscription**. Choose the protocol **Amazon SQS** and the endpoint `dva-lab-packing`. Tick **Enable raw message delivery**, and choose **Create subscription**.
2. Create a second subscription for `dva-lab-express`, again with raw message delivery. Open **Subscription filter policy**, turn it on, keep **Message attributes**, and enter this:

```json
{
  "shipping": ["express"]
}
```

![The express queue gets only messages whose shipping attribute is express.](images/messaging/subscription-filter.webp)

3. Choose **Create subscription**. The status is **Confirmed** at once.

### Step 3.3: Find the permission that you didn't write

Open `dva-lab-express` in SQS, and look at **Access policy**. There is a statement that lets `sns.amazonaws.com` send messages, but only for your topic. **The SNS console wrote it for you.**

The CLI, an SDK and a template don't. Then the message is lost: SNS accepts it, the queue refuses it, and nobody shows you an error. Adding the policy later doesn't bring the message back.

### Step 3.4: Publish two orders

1. On the topic's page, choose **Publish message**. Enter this body:

```json
{"orderId": "o-2", "shipping": "express"}
```

2. Under **Message attributes**, add the type **String**, the name `shipping` and the value `express`. Choose **Publish message**.
3. Publish a second message, with `o-3` and `standard` in the body, and `standard` in the attribute.
4. Poll `dva-lab-express`. It has only `o-2`. Leave the packing queue alone for now. It has both orders.

- [ ] Only the express order is in the express queue
- [ ] You know the two reasons why a subscribed queue can stay empty: its policy and the filter

## Level 4: Workers that survive bad messages

**Goal:** process orders with Lambda, and stop one bad message from blocking the others.

### Theory: Batches, failures and the dead-letter queue

A Lambda **trigger** for SQS is an **event source mapping**. Lambda reads the queue **for** you, using the function's role, and passes the messages on in batches. If the function succeeds, Lambda deletes them.

| Your function | What happens |
| --- | --- |
| Raises an error | The **whole batch** comes back, and good orders are packed again |
| Hides the error | The bad message is deleted, and you never know |
| Returns the failed IDs in `batchItemFailures` | Only those messages come back |

A **dead-letter queue** collects messages that were received too often. `maxReceiveCount` sets the limit.

### Step 4.1: Create the dead-letter queue

1. In **SQS**, create the standard queue `dva-lab-packing-dlq`. Set its **Message retention period** to 14 days.
2. Open `dva-lab-packing`, and choose **Edit**. Set the **Visibility timeout** to 60 seconds.
3. Under **Dead-letter queue**, choose **Enabled**. Choose `dva-lab-packing-dlq`, and set **Maximum receives** to 2. Choose **Save**.

- AWS recommends a visibility timeout of at least **six times** the function's timeout, which will be 10 seconds.
- Two receives let you see the result quickly. For real systems AWS recommends at least 5.
- A message in a standard queue keeps its original date when it moves. The dead-letter queue must therefore keep messages longer than the first queue.

### Step 4.2: Create the role and the function

1. In **IAM**, create a role for the service **Lambda**. Add the policy `AWSLambdaBasicExecutionRole`, and name the role `dva-lab-pack-role`.
2. Open the role, choose **Add permissions**, then **Create inline policy**, then **JSON**. Enter this, and name it `read-queue`:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["sqs:ReceiveMessage", "sqs:DeleteMessage", "sqs:GetQueueAttributes"],
      "Resource": "arn:aws:sqs:ap-southeast-1:111122223333:dva-lab-packing"
    }
  ]
}
```

::: python
3. In **Lambda**, create the function `dva-lab-pack` with **Python 3.13**. Turn on **Custom execution role**, and choose `dva-lab-pack-role`.
4. Replace the code with this, and choose **Deploy**:

```python
import json


def pack(order):
    print(f"packed {order['orderId']} ({order['shipping']})")


def lambda_handler(event, context):
    failures = []
    for message in event["Records"]:
        try:
            pack(json.loads(message["body"]))
        except Exception as error:
            print(f"failed {message['messageId']}: {error!r}")
            failures.append({"itemIdentifier": message["messageId"]})
    return {"batchItemFailures": failures}
```
:::

::: node
3. In **Lambda**, create the function `dva-lab-pack` with **Node.js 24.x**. Turn on **Custom execution role**, and choose `dva-lab-pack-role`.
4. Replace the code with this, and choose **Deploy**:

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
:::

5. Under **Configuration**, **General configuration**, set the timeout to 10 seconds.

The role needs permission to receive and delete, although your code never does either. Lambda does it with that role.

### Step 4.3: Add the trigger

1. Open **Function overview** at the top of the function's page, and choose **Add trigger**. Choose **SQS** and the queue `dva-lab-packing`.
2. Leave **Provisioned mode** and **Enable EventCount metrics** off, because both cost extra.
3. Set **Maximum concurrency** to 2, and tick **Report batch item failures**. Choose **Add**.

![Maximum concurrency protects slow systems behind the function. The tick turns on partial failures.](images/messaging/trigger-settings.webp)

### Step 4.4: Send good and bad messages

1. Open `dva-lab-packing`, choose **Send and receive messages**, and send these three bodies one by one:

```text
{"orderId": "o-4", "shipping": "standard"}
{"note": "this is not an order"}
{"orderId": "o-5", "shipping": "express"}
```

2. Wait three minutes. On the function's page, choose **Monitor**, then **View CloudWatch logs**, and open the newest log stream.

The good orders are packed once each, with `o-2` and `o-3` from Level 3 among them. The bad message has failed **twice**. Then it moved to `dva-lab-packing-dlq`, where you can poll for it. Poll only once, or wait 30 seconds between polls.

### Step 4.5: Send it back after a fix

After you fix the cause of a failure, you can move the messages back. This is called **redrive**.

1. Open `dva-lab-packing-dlq`, and choose **Start DLQ redrive**. Keep **Redrive to source queue(s)**.

![SQS remembers where each message came from.](images/messaging/redrive.webp)

2. Choose **DLQ redrive**, and wait three minutes.

You fixed nothing, so the message fails twice more and returns to the dead-letter queue. In the log it has a new message ID. Choose **Purge** in the dead-letter queue to empty it.

- [ ] The good orders were packed, and only the bad message was moved
- [ ] You can say what an empty `batchItemFailures` list means

> **Exam link:** an empty list means that **everything** worked. With a FIFO queue, stop at the first failure and return that message and all the later ones, or you lose the order.

## Level 5: Route events by content

**Goal:** announce that an order was placed, without knowing who is listening.

### Theory: Buses, rules and patterns

SNS sends to a list of subscribers. **EventBridge** looks inside each event, and sends it to every **rule** that matches. It also receives events from AWS services and from partners.

An **event pattern** lists only the fields you care about. Values are always in a list, which means "any of these", and different fields must **all** match. An event that matches no rule simply disappears.

In September 2026, AWS added a second kind of event bus:

| Console name | How it works |
| --- | --- |
| **Custom event bus - classic** | Rules send events to targets. This is the bus in the exam guide, the CLI's `aws events` commands and `AWS::Events::EventBus`. |
| **Custom event bus (recommended)** | Has subscribers instead of rules. It can keep events, deliver them in order, and be shared in an organisation. |

This lab uses **classic**. It works exactly as before.

### Step 5.1: Create a classic bus

1. In **SQS**, create the standard queue `dva-lab-audit`. It will keep a copy of each event, so that you can look at one.
2. In **EventBridge**, choose **Event buses**, then **Create**.
3. Choose **Custom event bus - classic**. **The new type is selected at first**, so don't skip this. Enter the name `dva-lab-shop`, and choose **Create**.

![Choose classic. The new type has no rules.](images/messaging/bus-classic.webp)

### Step 5.2: Create a rule, and test it first

1. On the page of the bus, choose **Create rule**, then **Advanced builder**. Enter the name `dva-lab-orders`, and choose **Next**.
2. Under **Event source**, choose **Other**. Open **Sample event**, and choose **Enter my own**. The box already contains an example. **Delete it first**, then enter this:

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

3. Under **Event pattern**, keep **Custom pattern (JSON editor)**, and enter this:

```json
{
  "source": ["dva.shop"],
  "detail-type": ["OrderPlaced"],
  "detail": { "totalCents": [{ "numeric": [">", 0] }] }
}
```

4. Choose **Test pattern**. The sample doesn't match, because its total is 0.

![The right answer: an order of 0 cents isn't sent on.](images/messaging/pattern-test.webp)

5. Choose **Next**. Choose the target **SQS queue** and the queue `dva-lab-audit`. Untick **Use execution role**.

![The console also writes the queue's access policy, so that the rule may send to it.](images/messaging/rule-target.webp)

6. Choose **Skip to Review and create**, then **Create rule**.

> **Look in IAM afterwards.** In our test, the console created the role `EventBridge-Rules-PowerUser-ap-southeast-1` although the box wasn't ticked. It has `PowerUserAccess`, which is far more than one queue needs. The clean-up removes it. For real systems, create the rule with a template and a narrow permission.

### Step 5.3: Publish from your code

1. In IAM, create the role `dva-lab-place-order-role` for **Lambda**, with `AWSLambdaBasicExecutionRole` and this inline policy, named `put-events`:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "events:PutEvents",
      "Resource": "arn:aws:events:ap-southeast-1:111122223333:event-bus/dva-lab-shop"
    }
  ]
}
```

::: python
2. Create the function `dva-lab-place-order` with **Python 3.13** and that role. Enter this code, and choose **Deploy**:

```python
import json
import os

import boto3

events = boto3.client("events")


def lambda_handler(event, context):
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
:::

::: node
2. Create the function `dva-lab-place-order` with **Node.js 24.x** and that role. Enter this code, and choose **Deploy**:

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
:::

3. Under **Configuration**, **Environment variables**, add `BUS` with the value `dva-lab-shop`. Set the timeout to 10 seconds.
4. On the **Test** tab, run it with this event:

```json
{
  "orders": [
    {"orderId": "o-7", "totalCents": 4500, "shipping": "standard"},
    {"orderId": "o-8", "totalCents": 0, "shipping": "standard"}
  ]
}
```

5. Poll `dva-lab-audit`, and open the message.

Both events were sent, but only `o-7` reached the queue. EventBridge wrapped the order in an **envelope** with `source`, `detail-type`, `time` and more. Your data is in `detail`.

Look at the code again. `PutEvents` can return **200 even when some entries failed**, so the function checks every entry for an `ErrorCode`. One request holds up to 10 entries.

- [ ] Only the matching event arrived
- [ ] You know why `PutEvents` needs a check after a 200

> **Exam link:** EventBridge tries a target again for up to **24 hours**, and then drops the event unless the target has a dead-letter queue. To run old events again after a bug, use an **archive** and **replay**.

## Level 6: A workflow with retries

**Goal:** charge a card in several steps, with retries and a clean ending when it fails.

### Theory: State machines

You could write this in one function, but then your code would have to wait, count attempts and remember how far it got. **Step Functions** does that for you. The description of the steps is a **state machine**, and each run is an **execution**.

- **`Retry`** tries a failed step again, with longer and longer pauses.
- **`Catch`** takes another path when there is no matching retry, or when the retries are used up.
- **`{% … %}`** holds a **JSONata** expression. Older workflows use JSONPath instead, with fields such as `InputPath` and `ResultPath`.

| | Standard | Express |
| --- | --- | --- |
| Longest run | 1 year | 5 minutes |
| Runs each step | Exactly once, apart from your retries | At least once if asynchronous, at most once if synchronous |
| Can wait for a callback | Yes | No |
| You pay for | State transitions | Runs, time and memory |

You can't change the type later. **Standard** suits this workflow, because it charges cards and waits for people.

### Step 6.1: Create the charge function

It stands in for a payment provider, and fails in two different ways on request.

1. In IAM, create the role `dva-lab-charge-role` for **Lambda**, with only `AWSLambdaBasicExecutionRole`.

::: python
2. Create the function `dva-lab-charge` with **Python 3.13** and that role. Enter this code, and choose **Deploy**:

```python
class CardDeclined(Exception):
    pass


class BankBusy(Exception):
    pass


def lambda_handler(event, context):
    order, attempt = event["order"], event["attempt"]
    if order.get("card") == "declined":
        raise CardDeclined("the bank refused the card")
    if order.get("card") == "busy" and attempt < 2:
        raise BankBusy(f"no answer on attempt {attempt + 1}")
    print(f"charged {order['totalCents']} cents for {order['orderId']}")
    return {"paymentId": f"pay-{order['orderId']}"}
```

Step Functions uses the **name of the exception class** as the error name.
:::

::: node
2. Create the function `dva-lab-charge` with **Node.js 24.x** and that role. Enter this code, and choose **Deploy**:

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
:::

3. In **SQS**, create the standard queue `dva-lab-approvals`. Level 7 uses it.

### Step 6.2: Create a role for the workflow

In IAM, create a role for the service **Step Functions**, and name it `dva-lab-workflow-role`. If the console adds a managed policy for Lambda, remove it afterwards. Add this inline policy with the name `run-steps`:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    { "Effect": "Allow", "Action": "lambda:InvokeFunction", "Resource": "arn:aws:lambda:ap-southeast-1:111122223333:function:dva-lab-charge" },
    { "Effect": "Allow", "Action": "sqs:SendMessage", "Resource": "arn:aws:sqs:ap-southeast-1:111122223333:dva-lab-approvals" },
    { "Effect": "Allow", "Action": "sns:Publish", "Resource": "arn:aws:sns:ap-southeast-1:111122223333:dva-lab-paid-orders" }
  ]
}
```

### Step 6.3: Create the state machine

1. In **Step Functions**, choose **State machines**, then **Create state machine**. Keep **Create from blank** and **Standard**, enter the name `dva-lab-order`, and choose **Continue**.
2. Choose **Code** at the top. Replace everything with this, and put your account number in the three places with `111122223333`:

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
        "QueueUrl": "https://sqs.ap-southeast-1.amazonaws.com/111122223333/dva-lab-approvals",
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
        "FunctionName": "arn:aws:lambda:ap-southeast-1:111122223333:function:dva-lab-charge",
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
        "TopicArn": "arn:aws:sns:ap-southeast-1:111122223333:dva-lab-paid-orders",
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

3. Choose **Design** to see the same workflow as a drawing.

![Large orders wait for approval. A declined card ends in Cancelled.](images/messaging/workflow-graph.webp)

4. Choose **Config**. Under **Permissions**, choose **Customize**, then **Use existing role**, and select `dva-lab-workflow-role`. Choose **Save**.

![Automatic permissions would give the workflow access to most AWS services.](images/messaging/workflow-role.webp)

5. Choose **Create**.

- `$states.input` is what a state received, and `$states.result` is what a task returned. **`Assign`** keeps a value for all the later states.
- We never retry `CardDeclined`, because the answer won't change.
- `JitterStrategy` picks a random pause within the limit, so that many workflows don't all try again at the same moment.
- **Two tasks need no code.** Step Functions sends to SQS and publishes to SNS by itself.

### Step 6.4: Run three orders

Choose **Execute**, enter an input, and choose **Start execution**. Do this once for each line:

```text
{"detail": {"orderId": "o-10", "totalCents": 4500, "shipping": "express"}}
{"detail": {"orderId": "o-11", "totalCents": 4500, "shipping": "standard", "card": "declined"}}
{"detail": {"orderId": "o-12", "totalCents": 4500, "shipping": "standard", "card": "busy"}}
```

- `o-10` succeeds and returns its payment ID.
- `o-11` ends as **Failed**, with the cause `CardDeclined`. The workflow ended the way you planned.
- `o-12` also succeeds, after two failed attempts. Choose **ChargeCard** in its graph, and open **Retry**.

![Choose a step to see its input, output, retries and events.](images/messaging/run-step.webp)

> **A retry can charge twice.** If the bank took the money but its answer was lost, the retry asks again. Our payment ID comes from the order ID, so a real provider could use it as an **idempotency key** and refuse the second charge.

- [ ] All three runs ended as described
- [ ] You can say when to use `Retry` and when to use `Catch`

## Level 7: Wait for a person

**Goal:** pause a workflow until somebody approves a large order.

### Theory: Task tokens

A step whose resource ends in `.waitForTaskToken` sends out a **task token** and then waits. The workflow uses no computing time while it waits. It goes on when someone returns the token with `SendTaskSuccess` or `SendTaskFailure`.

| Ending | Step Functions goes on when |
| --- | --- |
| None | The service has accepted the request |
| `.sync` | An AWS job has finished |
| `.waitForTaskToken` | Someone returns the token |

### Step 7.1: Start a large order

Start an execution with this input:

```json
{"detail": {"orderId": "o-13", "totalCents": 90000, "shipping": "express"}}
```

![Blue means in progress. The run waits for up to an hour.](images/messaging/run-waiting.webp)

### Step 7.2: Approve it

1. Poll `dva-lab-approvals`, open the message, and copy the long value of `token`, without the quotation marks.
2. Open **CloudShell**, and run this. Paste the token when the command waits, and press Enter:

```bash
read -r TOKEN
```

Send your approval:

```bash
aws stepfunctions send-task-success --task-token "$TOKEN" --task-output '{"approved": true}'
```

3. Go back to the execution. The card is charged, and the run succeeds. Delete the message from the queue.

### Step 7.3: Refuse one

Start the same input again with `o-14`. Copy the new token, and run this:

```bash
read -r TOKEN
```

Send your refusal:

```bash
aws stepfunctions send-task-failure --task-token "$TOKEN" --error Rejected --cause "Refused by a person"
```

The run ends in **Cancelled**, with the cause `Rejected`. If nobody answers, the task ends with `States.Timeout`, and the same `Catch` cancels the order. Delete this message too.

In a real system, the message would lead to an email or a page with two buttons. Treat the token like a password, because anyone who has it and may call Step Functions can answer.

- [ ] One order was approved and one was refused
- [ ] You know why the task has a timeout

> **Exam link:** "wait for human approval" or "wait for an external system" means `.waitForTaskToken` in a **Standard** workflow.

## Level 8: Connect everything

**Goal:** let each event start the workflow, and be told when messages fail.

### Theory: Loose coupling

None of your functions knows about another one. Each only knows the bus, topic or queue next to it. You can add a reader without changing the sender.

| Choose | When |
| --- | --- |
| SQS | Work must wait safely until one worker is ready |
| SNS | Many receivers need the same message at once |
| EventBridge | Rules depend on the content, or events come from AWS services or partners |
| Step Functions | Several steps need order, retries, choices or waiting |

### Step 8.1: Start the workflow from the rule

1. In IAM, create a role with the trusted entity type **Custom trust policy**, and this policy. Name the role `dva-lab-start-role`:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": { "Service": "events.amazonaws.com" },
      "Action": "sts:AssumeRole"
    }
  ]
}
```

2. Add this inline policy with the name `start-workflow`:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "states:StartExecution",
      "Resource": "arn:aws:states:ap-southeast-1:111122223333:stateMachine:dva-lab-order"
    }
  ]
}
```

3. In EventBridge, open the bus `dva-lab-shop`, then the rule `dva-lab-orders`. On the **Targets** tab, choose **Edit**, then **Add another target**.
4. Choose **Step Functions state machine** and `dva-lab-order`. Under **Permissions**, choose **Customize** if you see it, and use the existing role `dva-lab-start-role`. Save the rule.
5. Test `dva-lab-place-order` with this event:

```json
{
  "orders": [
    {"orderId": "o-20", "totalCents": 2500, "shipping": "express"},
    {"orderId": "o-21", "totalCents": 3500, "shipping": "standard", "card": "declined"}
  ]
}
```

6. After half a minute, open the state machine. One run succeeded and one failed. The logs of `dva-lab-pack` show only `o-20`.

It passed through EventBridge, Step Functions, SNS, SQS and Lambda.

### Step 8.2: Set an alarm on the dead-letter queue

A dead-letter queue is useful only if somebody looks at it.

1. In **CloudWatch**, choose **Alarms**, then **Create alarm**, then **Select metric**. Choose **SQS**, then **Queue Metrics**, and tick `ApproximateNumberOfMessagesVisible` for `dva-lab-packing-dlq`.
2. Set the statistic to **Maximum** and the period to 1 minute. The alarm goes off when the value is **greater than** 0.
3. Remove the notification, enter the name `dva-lab-packing-dlq`, and create the alarm. For a real system, choose an SNS topic that sends an email.

Two more metrics to watch:

- **`ApproximateAgeOfOldestMessage`** rises when workers can't keep up. It often says more than the number of messages.
- **`ExecutionsFailed`** for the state machine. Remember that a declined card counts as a failure here too.

- [ ] One event travelled through the whole system
- [ ] You can explain the table in your own words

## Level 9: Rebuild it from a template

**Goal:** describe the whole system in one file.

### Theory: What SAM adds for you

**AWS SAM** is a shorter way to write CloudFormation templates for serverless systems. CloudFormation expands it when you create the stack.

- The `SQS` event adds the trigger **and** the queue permissions.
- The `EventBridgeRule` event adds the rule **and** the role that starts the workflow.
- SAM doesn't write the queue policy for SNS here, because the subscription is a separate resource. Forgetting it loses messages silently, as you read in Level 3.
- `DefinitionSubstitutions` fills in the `${…}` markers in the workflow file.

### Step 9.1: Prepare the files

::: python
On your computer, make `pack.zip`, `charge.zip` and `place_order.zip` with the code from Steps 4.2, 6.1 and 5.3. Each contains one file named `lambda_function.py`, at the top of the zip and not in a folder.
:::

::: node
On your computer, make `pack.zip`, `charge.zip` and `place_order.zip` with the code from Steps 4.2, 6.1 and 5.3. Each contains one file named `index.mjs`, at the top of the zip and not in a folder.
:::

Save the workflow from Step 6.3 as `order.asl.json`, and put markers in place of the three values:

| Field | New value |
| --- | --- |
| `QueueUrl` | `${ApprovalQueueUrl}` |
| `FunctionName` | `${ChargeFunctionArn}` |
| `TopicArn` | `${TopicArn}` |

Save this as `template.yaml`:

```yaml
AWSTemplateFormatVersion: "2010-09-09"
Transform: AWS::Serverless-2016-10-31
Description: DVA lab - the back office of an online shop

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
      CodeUri:
        Bucket: !Ref CodeBucket
        Key: pack.zip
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
      CodeUri:
        Bucket: !Ref CodeBucket
        Key: charge.zip

  PlaceOrder:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri:
        Bucket: !Ref CodeBucket
        Key: place_order.zip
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
      Name: !Sub "${AWS::StackName}-order"
      DefinitionUri:
        Bucket: !Ref CodeBucket
        Key: order.asl.json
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

In **S3**, create a bucket. Name it `dva-lab-back-office-code-` and some random letters and digits, and upload the five files into it. Below, `YOUR-CODE-BUCKET` stands for its name.

### Step 9.2: Create a role for CloudFormation

Without its own role, the stack would use all of your permissions. Make a narrow role first.

1. In IAM, create a role. Keep **AWS service**, choose **CloudFormation**, and select the use case **CloudFormation** below it. Name it `dva-lab-cfn-role`.
2. Add this inline policy with the name `build-back-office`:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "ReadTheCode",
      "Effect": "Allow",
      "Action": "s3:GetObject",
      "Resource": "arn:aws:s3:::dva-lab-back-office-code-*/*"
    },
    {
      "Sid": "UseTheSamTransform",
      "Effect": "Allow",
      "Action": "cloudformation:CreateChangeSet",
      "Resource": "arn:aws:cloudformation:ap-southeast-1:aws:transform/Serverless-2016-10-31"
    },
    {
      "Sid": "ManageTheMessaging",
      "Effect": "Allow",
      "Action": ["events:*", "sns:*", "sqs:*", "states:*", "lambda:*"],
      "Resource": [
        "arn:aws:events:ap-southeast-1:*:event-bus/dva-lab-back-office-*",
        "arn:aws:events:ap-southeast-1:*:rule/dva-lab-back-office-*",
        "arn:aws:sns:ap-southeast-1:*:dva-lab-back-office-*",
        "arn:aws:sqs:ap-southeast-1:*:dva-lab-back-office-*",
        "arn:aws:states:ap-southeast-1:*:stateMachine:dva-lab-back-office-*",
        "arn:aws:lambda:ap-southeast-1:*:function:dva-lab-back-office-*"
      ]
    },
    {
      "Sid": "ConnectTheQueue",
      "Effect": "Allow",
      "Action": [
        "lambda:CreateEventSourceMapping", "lambda:UpdateEventSourceMapping",
        "lambda:DeleteEventSourceMapping"
      ],
      "Resource": "*",
      "Condition": {
        "ArnLike": { "lambda:FunctionArn": "arn:aws:lambda:*:*:function:dva-lab-back-office-*" }
      }
    },
    {
      "Sid": "WatchTheConnection",
      "Effect": "Allow",
      "Action": ["lambda:GetEventSourceMapping", "lambda:ListTags", "lambda:TagResource"],
      "Resource": "*"
    },
    {
      "Sid": "ManageTheRoles",
      "Effect": "Allow",
      "Action": [
        "iam:CreateRole", "iam:DeleteRole", "iam:GetRole", "iam:PassRole",
        "iam:AttachRolePolicy", "iam:DetachRolePolicy", "iam:GetRolePolicy",
        "iam:PutRolePolicy", "iam:DeleteRolePolicy", "iam:TagRole", "iam:UntagRole"
      ],
      "Resource": "arn:aws:iam::*:role/dva-lab-back-office-*"
    }
  ]
}
```

It may change only things whose names start with `dva-lab-back-office-`, so everything else that you built is safe from it.

### Step 9.3: Create the stack

1. Open this **quick create** link. Replace `YOUR-CODE-BUCKET` twice:

```text
https://ap-southeast-1.console.aws.amazon.com/cloudformation/home?region=ap-southeast-1#/stacks/create/review?templateURL=https://YOUR-CODE-BUCKET.s3.ap-southeast-1.amazonaws.com/template.yaml&stackName=dva-lab-back-office&param_CodeBucket=YOUR-CODE-BUCKET
```

::: python
2. The bucket is already filled in. Keep `lambda_function.lambda_handler` and `python3.13`.
:::

::: node
2. The bucket is already filled in. Choose `index.handler` and `nodejs24.x`.
:::

3. Under **Permissions**, select `dva-lab-cfn-role`.
4. Read the boxes at the end, tick them, and choose **Create stack**. It takes about three minutes.

### Step 9.4: Try it

1. On the **Outputs** tab, find the name of the new `PlaceOrder` function. Open it in Lambda, and test it with one order:

```json
{"orders": [{"orderId": "s-1", "totalCents": 2500, "shipping": "express"}]}
```

2. The state machine `dva-lab-back-office-order` has one successful run, and the log of the new `Pack` function shows `packed s-1 (express)`.

- [ ] The stack is complete, and the order was packed
- [ ] You can point to the two things that SAM added for each event

## When something goes wrong

| What you see | Likely cause | What to do |
| --- | --- | --- |
| A subscribed queue stays empty | The queue policy doesn't allow the topic, or the filter doesn't match | Check the policy, then the message attributes |
| The same message is processed again and again | It isn't deleted, or the visibility timeout is too short | Raise the timeout, and return only real failures |
| Good messages are repeated with a bad one | **Report batch item failures** is off | Turn it on and return `batchItemFailures` |
| A failed message disappears | The function hid the error | Return its ID in `batchItemFailures` |
| `The provided execution role does not have permissions to call ReceiveMessage on SQS` | The function's role can't read the queue | Add the three SQS actions from Step 4.2 |
| `Queue visibility timeout … is less than Function timeout` | The queue's timeout is too short | Use at least six times the function timeout |
| The new bus has no **Create rule** button | It isn't a classic bus | Delete it, and choose **classic** in Step 5.1 |
| `The sample event is not valid. Reason: Invalid time` | The example is still in the box | Clear the box, and enter the event again |
| An event reaches nobody | No rule matches, or it went to the default bus | Use **Test pattern**, and check `BUS` |
| The rule matches, but the target doesn't run | The target's policy or role is missing | Look at the rule's `FailedInvocations` metric |
| `States.TaskFailed` with `AccessDenied` | The workflow's role lacks a permission | Add the action for that one resource |
| `Catch` doesn't see your error | The error has another name | Look at `Error` in the events of the run |
| A workflow stays **Running** | Nobody returned the task token | Return it, and always set a timeout |

## Clean up

Delete only what this lab created. Read the name on each page before you confirm, because a deletion can't be undone. If you skipped a level, skip its items here.

1. **Stack:** in CloudFormation, open `dva-lab-back-office`, and choose **Delete stack**. Wait until it has gone. It needs `dva-lab-cfn-role`, so don't delete that role first.
2. **Code bucket:** in S3, select your `dva-lab-back-office-code-` bucket. Choose **Empty**, then **Delete**.
3. **Rule and bus:** in EventBridge, open the bus `dva-lab-shop`, and delete the rule `dva-lab-orders`. Then delete the bus.
4. **Workflow:** in Step Functions, stop every run of `dva-lab-order` that is still **Running**. Then delete the state machine. A waiting run keeps it in the state **Deleting**.
5. **Functions:** in Lambda, delete the trigger of `dva-lab-pack` first. Then delete `dva-lab-pack`, `dva-lab-charge` and `dva-lab-place-order`.
6. **Topic:** in SNS, delete both subscriptions, then the topic `dva-lab-paid-orders`.
7. **Queues:** in SQS, delete `dva-lab-packing`, `dva-lab-packing-dlq`, `dva-lab-express`, `dva-lab-audit` and `dva-lab-approvals`, and `dva-lab-steps.fifo` if it is still there.
8. **Alarm and logs:** in CloudWatch, delete the alarm `dva-lab-packing-dlq`, and the log groups that start with `/aws/lambda/dva-lab-`, if they belong to this lab.
9. **Roles:** in IAM, delete `dva-lab-pack-role`, `dva-lab-place-order-role`, `dva-lab-charge-role`, `dva-lab-workflow-role`, `dva-lab-start-role` and `dva-lab-cfn-role`. Then look for `EventBridge-Rules-PowerUser-ap-southeast-1`. If it was created on the day of your lab, and you have no other EventBridge rules in this Region, delete it too.

- [ ] No `dva-lab` queue, topic, bus, workflow, function, role or stack is left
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

- [What is the EventBridge custom event bus?](https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-custom-bus-what-is.html)
- [Amazon EventBridge relaunches event buses](https://aws.amazon.com/about-aws/whats-new/2026/09/eventbridge-relaunches-custom-event-buses/)
- [AWS CloudShell](https://docs.aws.amazon.com/cloudshell/latest/userguide/welcome.html)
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
