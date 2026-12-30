# Day 24: DynamoDB, SQS and event-driven troubleshooting

**Domain:** Troubleshooting and Optimization (22%)

Event-driven systems rarely fail loudly. A message arrives twice, waits in a queue nobody watches, or disappears after the last retry. Today you learn to read these quiet failures, and to build a consumer that gives the right result even when the same message comes again.

## Objectives

- [ ] Tell a hot partition from too little capacity
- [ ] Correct a query with a missing or wrong key condition
- [ ] Decide which DynamoDB errors to retry
- [ ] Explain why messages arrive twice, and make a consumer idempotent
- [ ] Follow a poison message to its dead-letter queue, and send it back
- [ ] Compare the retries of SQS, SNS, EventBridge and Lambda

## Core concepts

### DynamoDB throttling

| Symptom | Cause | Fix |
| --- | --- | --- |
| Throttled, although the table has plenty of capacity left | **Hot partition:** one key gets too much traffic | A key with more different values, or **write sharding** |
| Throttled at the provisioned limit | Too little capacity | Auto scaling, or on-demand mode |
| Writes to the table are throttled, and only an index is at its limit | **GSI back-pressure** | More write capacity for the index, or a better index key |
| The same few items are read constantly | Hot key for reads | **DAX**, or another cache |
| Short peaks only | Burst | Retries with exponential backoff. The SDK does this |

One partition can deliver at most **3,000 read units and 1,000 write units per second**. That applies in on-demand mode too. **Adaptive capacity** moves capacity to busy partitions automatically, but it can't lift this limit for a single key.

**Write sharding** adds a suffix to the key, for example `2026-12-30#7`, so that writes spread over several partitions. The price: a read must query every suffix and join the results.

### Queries that are slow, empty or refused

```flow
Does the query name the **partition key** with `=`?
No: `ValidationException` | Yes: keep going
Is the other condition on the **sort key**?
No: it belongs in a **filter**, or you need an **index** | Yes: keep going
Is there a `LastEvaluatedKey` in the answer?
Yes: there are more pages, even if this one is empty | No: the result is complete
```

| Problem | Why | Fix |
| --- | --- | --- |
| `Query condition missed key schema element` | The partition key is missing, or a non-key attribute is in the key condition | Use the table's keys, or an index with the right keys |
| `Scan` with a filter is slow and expensive | It reads the **whole table**, then throws items away. You pay for everything it reads | A GSI, and `Query` |
| `Query` returns nothing, although the item exists | The filter works **after** 1 MB is read, so a page can be empty | Follow `LastEvaluatedKey` |
| An index returns old data | A GSI is always eventually consistent | Read the table if it must be current |
| An item is missing from an index | It has no value for the index key | That is a **sparse index**. Add the attribute |
| `begins_with` on the partition key fails | The partition key allows only `=` | Put that value in the sort key |

### Which errors do you retry?

| Error | Retry? | Meaning |
| --- | --- | --- |
| `ProvisionedThroughputExceededException`, `ThrottlingException` | Yes, with backoff | Too fast at the moment |
| `InternalServerError`, 5xx | Yes | A write may have worked anyway, so it must be safe to repeat |
| `ConditionalCheckFailedException` | **No** | Your condition was false. Often that is a normal result, such as "already exists" |
| `ValidationException` | **No** | The request is wrong, and will stay wrong |
| `AccessDeniedException` | **No** | Correct the policy |
| `TransactionCanceledException` | It depends | Read the reasons. A conflict can be retried, a false condition can't |

`BatchWriteItem` can succeed only in part. Send the `UnprocessedItems` again.

### SQS: why messages arrive twice

```flow
A consumer receives the message. It becomes **invisible** for 30 seconds
Does the consumer **delete** it in that time?
Yes: finished | No: it becomes **visible again**, and another consumer receives it
Received more often than `maxReceiveCount`?
No: next attempt | Yes: SQS moves it to the **dead-letter queue**
```

Common causes of duplicates:

- **The visibility timeout is shorter than the work.** With Lambda, set it to at least **six times** the function's timeout. For a single long job, extend it with `ChangeMessageVisibility`.
- **One message in a batch fails.** Without partial batch responses, **all** of them come back. Turn on `ReportBatchItemFailures`, and return only the failed IDs.
- **At-least-once delivery.** A standard queue may deliver a message twice without any mistake of yours. A **FIFO** queue removes duplicates when sending, within 5 minutes, but a consumer that fails after doing the work still sees the message again.

### Idempotent consumers

An operation is **idempotent** if doing it twice has the same effect as doing it once. That is your responsibility, not the queue's.

| Method | How |
| --- | --- |
| **Conditional write** | `attribute_not_exists(orderId)`: only the first write works |
| **Idempotency record** | Save the ID with a status and an expiry time before the work. **Powertools for AWS Lambda** does this for you |
| **Pass the key on** | Give the payment provider an idempotency key, so that it recognises the repeat |

Use an ID from the **business event**, such as the order ID. The SQS `messageId` changes when the sender sends the same order again.

> "Check first, then write" isn't safe. Two consumers can check at the same moment, and both find nothing. Check and write in **one** conditional operation.

### Poison messages and dead-letter queues

A **poison message** fails every time, for example because its JSON is broken. Without a dead-letter queue (DLQ), it comes back until its retention period ends. In a FIFO queue it blocks everything behind it in its message group.

1. **Alarm** on `ApproximateNumberOfMessagesVisible` of the DLQ, above 0.
2. **Read** a message and compare it with the consumer's log.
3. **Correct** the code or the data.
4. **Redrive:** send the messages back to the source queue.

- Set `maxReceiveCount` to at least 5 for a Lambda consumer, so that short problems don't fill the DLQ.
- Give the DLQ a **longer retention** than the source queue. In a standard queue, a message keeps its original age when it moves. The maximum is 14 days.
- The DLQ of a FIFO queue is a FIFO queue too, in the same account and Region.

### Retries compared

| Service | By default | Then |
| --- | --- | --- |
| **SQS** to a consumer | Again after each visibility timeout | DLQ after `maxReceiveCount`, if there is one. Otherwise until the retention ends (4 days by default) |
| **SNS** to SQS or Lambda | More than 100,000 attempts over 23 days | Discarded, unless the **subscription** has a DLQ |
| **SNS** to HTTP | The delivery policy decides, for at most one hour in total. You can change it, only for HTTP | The same |
| **EventBridge** to a target | Up to 185 attempts in 24 hours | Dropped, unless the **target** has a DLQ |
| **Lambda, asynchronous** | Two more attempts after an error | On-failure destination or DLQ |

**Missing permission is not a temporary error.** EventBridge and SNS don't retry it: the event goes straight to the DLQ, or is lost. So if "the rule matches, but nothing arrives", look at these first:

- **EventBridge:** the metric `FailedInvocations`, and the target's **resource-based policy**. An SQS queue must allow `events.amazonaws.com`.
- **SNS:** delivery status logs, the subscription's **filter policy**, and the queue's policy. For an encrypted queue, also the KMS key policy.
- **Nothing matches at all:** compare the event with the pattern, field by field. Patterns are case-sensitive.

## Exam traps and keywords

| If you see | Think |
| --- | --- |
| "Throttling, but consumed capacity is far below the limit" | Hot partition |
| "The same order is processed twice" | Idempotency, visibility timeout |
| "One bad message makes the whole batch repeat" | `ReportBatchItemFailures` |
| "Messages fail again and again" | DLQ with `maxReceiveCount` |
| "Find items by another attribute" | GSI |
| "Consumer needs longer for some messages" | `ChangeMessageVisibility` |
| "Queue grows, consumers are healthy" | More consumers, or a larger batch |
| "Events lost while the target was down" | DLQ on the rule's target |

- **Trap: FIFO makes idempotency unnecessary.** The consumer can still fail after the work and before the delete.
- **Trap: a filter expression saves read capacity.** You pay for what is read, not for what is returned.
- **Trap: retry a `ConditionalCheckFailedException`.** It gives the same answer again.
- **Trap: on-demand mode prevents a hot partition.** The limit for each partition stays.
- **Trap: a shorter visibility timeout speeds up processing.** It creates duplicates.

## Hands-on lab

You send a duplicate and a broken message to an idempotent consumer. Then you diagnose two wrong queries.

> **Cost:** almost nothing. Everything here is charged by use. Delete the stack at the end, because the event source mapping keeps polling the queue.

- [ ] In a new folder, save this as `src/app.py`:

```python
import json
import os

import boto3
from botocore.exceptions import ClientError

table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])


def save_once(order):
    """Return False if this order was already saved."""
    try:
        table.put_item(
            Item={"customerId": order["customerId"], "orderId": order["orderId"],
                  "amount": order["amount"]},
            ConditionExpression="attribute_not_exists(orderId)",
        )
        return True
    except ClientError as error:
        if error.response["Error"]["Code"] == "ConditionalCheckFailedException":
            return False
        raise


def handler(event, context):
    failures = []
    for record in event["Records"]:
        try:
            order = json.loads(record["body"])
            result = "saved" if save_once(order) else "duplicate, skipped"
            print(json.dumps({"orderId": order["orderId"], "result": result}))
        except Exception as error:
            print(json.dumps({"messageId": record["messageId"], "error": repr(error)}))
            failures.append({"itemIdentifier": record["messageId"]})
    return {"batchItemFailures": failures}
```

- [ ] Save this as `template.yaml`. The low `maxReceiveCount` shortens the wait. Real systems use 5 or more:

```yaml
AWSTemplateFormatVersion: "2010-09-09"
Transform: AWS::Serverless-2016-10-31
Resources:
  Orders:
    Type: AWS::DynamoDB::Table
    Properties:
      BillingMode: PAY_PER_REQUEST
      AttributeDefinitions:
        - {AttributeName: customerId, AttributeType: S}
        - {AttributeName: orderId, AttributeType: S}
      KeySchema:
        - {AttributeName: customerId, KeyType: HASH}
        - {AttributeName: orderId, KeyType: RANGE}
  DeadLetters:
    Type: AWS::SQS::Queue
    Properties:
      MessageRetentionPeriod: 1209600
  Queue:
    Type: AWS::SQS::Queue
    Properties:
      VisibilityTimeout: 60
      RedrivePolicy:
        deadLetterTargetArn: !GetAtt DeadLetters.Arn
        maxReceiveCount: 2
  Consumer:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri: src/
      Handler: app.handler
      Runtime: python3.13
      Timeout: 10
      Environment:
        Variables:
          TABLE_NAME: !Ref Orders
      Policies:
        - Statement:
            - Effect: Allow
              Action: dynamodb:PutItem
              Resource: !GetAtt Orders.Arn
      Events:
        Messages:
          Type: SQS
          Properties:
            Queue: !GetAtt Queue.Arn
            BatchSize: 10
            FunctionResponseTypes: [ReportBatchItemFailures]
Outputs:
  QueueUrl:
    Value: !Ref Queue
  DeadLetterUrl:
    Value: !Ref DeadLetters
  TableName:
    Value: !Ref Orders
```

- [ ] Deploy, and copy the three outputs into variables:

```bash
sam build
sam deploy --stack-name dva-events --resolve-s3 --capabilities CAPABILITY_IAM
QUEUE=PASTE-QueueUrl
DLQ=PASTE-DeadLetterUrl
TABLE=PASTE-TableName
```

- [ ] Send the same order twice, then a broken message:

```bash
ORDER='{"customerId": "c-1", "orderId": "o-1", "amount": 25}'
aws sqs send-message --queue-url "$QUEUE" --message-body "$ORDER"
aws sqs send-message --queue-url "$QUEUE" --message-body "$ORDER"
aws sqs send-message --queue-url "$QUEUE" --message-body 'not json'
sam logs --stack-name dva-events --name Consumer --tail
```

- [ ] In the log, find `saved`, `duplicate, skipped` and the error. Stop the log with Ctrl+C. The table contains the order **once**.
- [ ] Why did the good messages not come back, even if they were in the same batch as the broken one? (The function returned only the failed ID.)
- [ ] Wait about three minutes. The broken message was received twice, then moved. Look at it:

```bash
aws sqs receive-message --queue-url "$DLQ" --message-system-attribute-names All
```

- [ ] Read `ApproximateReceiveCount` and `SentTimestamp`. What would you change before you redrive this message?
- [ ] Now two wrong queries. **Predict** the error for each one before you run it:

```bash
aws dynamodb query --table-name "$TABLE" \
  --key-condition-expression "orderId = :o" \
  --expression-attribute-values '{":o": {"S": "o-1"}}'
aws dynamodb query --table-name "$TABLE" \
  --key-condition-expression "customerId = :c AND amount > :a" \
  --expression-attribute-values '{":c": {"S": "c-1"}, ":a": {"N": "10"}}'
```

- [ ] The first query has no partition key. The second uses `amount`, which isn't a key. Correct the second one with a filter:

```bash
aws dynamodb query --table-name "$TABLE" \
  --key-condition-expression "customerId = :c" \
  --filter-expression "amount > :a" \
  --expression-attribute-values '{":c": {"S": "c-1"}, ":a": {"N": "10"}}' \
  --return-consumed-capacity TOTAL
```

- [ ] Which index would the first query need? (A GSI with `orderId` as its partition key.)
- [ ] Clean up:

```bash
sam delete --stack-name dva-events
```

## Flashcards

- What is a hot partition? :: One partition that gets more traffic than it can deliver, while the table has capacity left.
- What are the limits of one DynamoDB partition? :: 3,000 read units and 1,000 write units per second.
- What is GSI back-pressure? :: Writes to the table are throttled because an index can't keep up.
- What must every `Query` contain? :: The partition key, with an equals condition.
- When does a filter expression work? :: After the read, so it doesn't save capacity.
- What visibility timeout fits a Lambda consumer? :: At least six times the function's timeout.
- What does `ReportBatchItemFailures` do? :: Only the failed messages of a batch return to the queue.
- Which ID do you use for idempotency? :: One from the business event, such as the order ID.
- What is a poison message? :: A message that fails at every attempt.
- Why does a DLQ need a longer retention? :: In a standard queue, the message keeps its original age.
- How long does EventBridge retry by default? :: 24 hours, up to 185 times.
- Does EventBridge retry when permission is missing? :: No. The event goes to the DLQ, or is lost.

## Sources

- [DynamoDB throttling](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/TroubleshootingThrottling.html)
- [GSI back-pressure](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/gsi-throttling.html)
- [Partition key design](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/bp-partition-key-design.html)
- [Write sharding](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/bp-partition-key-sharding.html)
- [Key condition expressions](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/Query.KeyConditionExpressions.html)
- [DynamoDB errors](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/Programming.Errors.html)
- [Lambda and SQS error handling](https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-errorhandling.html)
- [Queue settings for Lambda](https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-configure.html)
- [SQS dead-letter queues](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-dead-letter-queues.html)
- [SNS delivery retries](https://docs.aws.amazon.com/sns/latest/dg/sns-message-delivery-retries.html)
- [EventBridge retries](https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-rule-retry-policy.html)
- [EventBridge dead-letter queues](https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-rule-dlq.html)
- [Powertools idempotency](https://docs.aws.amazon.com/powertools/python/latest/utilities/idempotency/)

## Question 1

**Domain:** Troubleshooting and Optimization
**Topic:** Hot partition

A DynamoDB table in on-demand mode stores votes. The partition key is the name of the TV show. During a live final, writes are throttled, although the account's limits aren't reached.

What is the BEST solution?

- A. Switch to provisioned capacity with a high value
- B. Add a calculated suffix to the partition key, and add up the results when reading
- C. Turn on DynamoDB Accelerator (DAX)
- D. Create a global secondary index on the show's name

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Nearly all writes go to one key, and a partition accepts at most 1,000 write units per second. A suffix spreads them over several partitions. Another capacity mode doesn't change that limit. DAX helps with repeated reads. An index with the same key would get the same hot partition.

</details>

## Question 2

**Domain:** Troubleshooting and Optimization
**Topic:** Duplicate processing

A Lambda function with a timeout of 60 seconds reads from a standard SQS queue whose visibility timeout is also 60 seconds. Under load, some orders are processed twice.

What should the developer do?

- A. Lower the visibility timeout to 30 seconds
- B. Raise the batch size
- C. Raise the message retention period
- D. Raise the visibility timeout to 360 seconds, and make the function idempotent

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** AWS recommends a visibility timeout of at least six times the function's timeout. A standard queue can still deliver twice, so the function must handle repeats. A shorter timeout makes it worse. A larger batch takes longer. Retention sets how long unprocessed messages are kept.

</details>

## Question 3

**Domain:** Troubleshooting and Optimization
**Topic:** Batch failures

A Lambda function processes batches of 10 SQS messages. If one message is invalid, the function throws an exception, and the nine good messages are processed again.

Which change solves this?

- A. Turn on `ReportBatchItemFailures` and return the IDs of the failed messages
- B. Raise the function's memory
- C. Turn on long polling
- D. Set `maxReceiveCount` to 1

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** With a partial batch response, only the listed messages return to the queue. Memory has no effect. Long polling reduces empty answers. With a receive count of 1, one invalid message would send the good messages of its batch to the dead-letter queue as well.

</details>

## Question 4

**Domain:** Development with AWS Services
**Topic:** Queries

A table has the partition key `customerId` and the sort key `orderDate`. A developer needs all orders with the status `OPEN`, for all customers. A `Scan` with a filter is slow and expensive.

What should the developer do?

- A. Add `status = OPEN` to the key condition expression of a `Query` on the table
- B. Use strongly consistent reads
- C. Create a global secondary index with `status` as its partition key, and query it
- D. Create a local secondary index on `status`

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** A GSI allows a query by an attribute that isn't the table's key. (With very many open orders, that index key may need sharding.) A key condition can't use a non-key attribute. Strong consistency costs more. A local secondary index keeps `customerId` as its partition key, so it can't search all customers.

</details>

## Question 5

**Domain:** Troubleshooting and Optimization
**Topic:** Lost events

An EventBridge rule sends events to an SQS queue. After someone replaced the queue's access policy, no messages arrive, and the events are lost.

Which TWO steps solve the problem and prevent the loss next time? (Select TWO.)

- A. Raise the maximum number of retries for the target
- B. Allow `events.amazonaws.com` to send messages in the queue's access policy
- C. Add a dead-letter queue to the rule's target
- D. Give the rule a more general event pattern
- E. Change the queue to a FIFO queue

<details>
<summary>Answer</summary>

**Answer:** B, C

**Explanation:** EventBridge needs permission in the queue's policy. A missing permission isn't retried, so only a dead-letter queue keeps those events. More retries don't help with that error. The pattern already matches. The type of queue isn't the cause.

</details>
