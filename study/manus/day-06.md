# Day 6: S3 and event-driven integration

**Domain:** Development with AWS Services (30%)

Yesterday was about storing data. Today is about moving it: a file arrives, an event is sent, and separate components react without knowing about each other. The key exam skill is choosing between SQS, SNS and EventBridge.

## Objectives

- [ ] Explain the S3 features that developers configure
- [ ] Create a presigned URL and say when it stops working
- [ ] Set the visibility timeout, polling and a dead-letter queue for SQS
- [ ] Choose between SQS, SNS and EventBridge

## Core concepts: Amazon S3

### Objects, metadata and storage

| Concept | Key facts |
| --- | --- |
| Object key | The full name, including any prefix. Up to 1,024 bytes and case-sensitive. S3 has no real folders. |
| System metadata | Such as `Content-Type` |
| User metadata | Headers starting with `x-amz-meta-`, up to 2 KB. To change it, copy the object. |
| Consistency | Strong read-after-write for new objects, overwrites and deletes |
| Versioning | Off by default. Once on, it can be suspended but not removed. A simple delete adds a delete marker. |

| Storage class | Choose it for |
| --- | --- |
| Standard | Frequent access |
| Intelligent-Tiering | Unknown or changing access |
| Standard-IA, One Zone-IA | Infrequent access. One Zone is for data you can recreate. |
| Glacier classes | Archives, from milliseconds to hours to retrieve |

**Lifecycle rules** move objects to cheaper classes or expire them. Also use them to remove old versions and incomplete multipart uploads.

### Encryption

All new objects are encrypted with **SSE-S3** by default.

| Option | Who manages the key | Choose it when |
| --- | --- | --- |
| SSE-S3 | S3 | Default encryption is enough |
| SSE-KMS | AWS KMS | You need key policies, auditing or control over rotation |
| DSSE-KMS | AWS KMS, with two layers | Compliance requires dual-layer encryption |
| SSE-C | You send the key with each request | You must hold the keys yourself. It is now blocked by default on new buckets. |

With SSE-KMS, reading an object also needs **`kms:Decrypt`**. If `s3:GetObject` is allowed but the request is still denied, check the key.

### Multipart upload

Consider it from 100 MB. It is required above 5 GB, which is the largest single PUT. Parts upload in parallel, and only failed parts are retried.

### Presigned URLs

A presigned URL gives temporary access to one operation on one object, without the user needing AWS credentials. It uses the **permissions of whoever signed it**.

```python
import boto3

s3 = boto3.client("s3")
url = s3.generate_presigned_url(
    "get_object",
    Params={"Bucket": "amzn-s3-demo-bucket", "Key": "reports/december.pdf"},
    ExpiresIn=300,      # seconds
)
```

- The longest expiry is **7 days** with the CLI or an SDK.
- If a **role** signs the URL, it stops working when the role's session ends, even if the expiry is later.
- It can be used many times until it expires, by anyone who has it.
- For uploads, sign a `put_object` request. The file goes straight to S3 and doesn't pass through your API.

## Core concepts: messaging

### Which service?

| | SQS | SNS | EventBridge |
| --- | --- | --- | --- |
| Model | Queue: consumers pull | Publish and subscribe: pushes to subscribers | Event bus: routes by rules |
| Receivers of each message | One consumer | Every matching subscriber | Every target of each matching rule |
| Keeps messages | Up to 14 days | No, only while retrying delivery | No, unless you archive events |
| Filtering | No | Filter policy for each subscription | Rich event patterns |
| Strength | Buffering and steady processing | High-volume fan-out | Routing AWS, SaaS and custom events |

```flow
Do messages need to wait until a consumer is ready?
Yes: **SQS** | No: keep going
Do you need content-based routing, or events from AWS services or SaaS partners?
Yes: **EventBridge** | No: **SNS** for simple fan-out
```

They work well together. **SNS to several SQS queues** is the classic fan-out: each consumer gets its own copy, its own pace and its own DLQ.

### SQS essentials

| Setting | Value | Purpose |
| --- | --- | --- |
| Visibility timeout | 30 seconds by default, up to 12 hours | Hides a message while it is being processed |
| Long polling | Up to 20 seconds | Fewer empty responses and lower cost |
| Retention | 4 days by default, 1 minute to 14 days | How long unread messages are kept |
| Delay | Up to 15 minutes | Postpones the first delivery |
| Message size | Up to 1 MiB | Put larger payloads in S3 |
| Batch | Up to 10 messages | Fewer API calls |

> Older material gives 256 KB as the SQS message limit. AWS documentation now says 1 MiB.

```flow
A consumer receives a message, and the **visibility timeout** starts
The consumer processes the message
Finished in time: the consumer **deletes** the message | Failed or too slow: the message becomes visible again
Done | Received more than `maxReceiveCount` times: it moves to the **dead-letter queue**
```

SQS doesn't delete a message just because it was received. The consumer must delete it. With a Lambda event source mapping, Lambda does this for you after a successful run.

| | Standard queue | FIFO queue |
| --- | --- | --- |
| Order | Best effort | Strict within a message group |
| Delivery | At least once, so duplicates are possible | Duplicates removed within a 5-minute window |
| Throughput | Nearly unlimited | Limited, with a high-throughput mode |
| Required fields | None | `MessageGroupId`, plus a deduplication ID or content-based deduplication |

More message groups allow more parallel processing. A single group processes one message at a time.

**Dead-letter queues**

- Set a longer retention on the DLQ than on the source queue. In a standard queue, a message **keeps its original timestamp** when it moves, so its age carries over.
- After fixing the cause, use **redrive** to send the messages back.

### SNS essentials

- A **filter policy** on a subscription means that each subscriber gets only what it needs. It checks message attributes by default, or the message body if you change the scope.
- **Raw message delivery** sends your message without the SNS JSON wrapper.
- A DLQ for SNS is an SQS queue attached to the **subscription**.

### EventBridge essentials

| Item | Fact |
| --- | --- |
| Buses | The default bus receives AWS service events. Custom buses are for your applications, and partner buses for SaaS. |
| Rules | Match events to targets, with up to 5 targets per rule |
| Retries | Up to 24 hours and 185 attempts by default for rules, then a DLQ if one is set |
| DLQ | A standard SQS queue |
| Archive and replay | Store events and send them again later |

An event pattern matches only the fields you list:

```json
{
  "source": ["com.example.orders"],
  "detail-type": ["OrderPlaced"],
  "detail": { "total": [{ "numeric": [">", 100] }] }
}
```

### S3 events

S3 can notify SNS, SQS, Lambda or EventBridge. Delivery is at least once, and order isn't guaranteed. SNS and SQS destinations must be standard. Never write output to the same bucket and prefix that triggers the function, or it will loop.

## Exam traps and keywords

| If you see | Think |
| --- | --- |
| "Decouple" or "absorb a spike" | SQS |
| "Several services need the same event" | SNS fan-out or EventBridge |
| "Route events by content" or "SaaS" | EventBridge |
| "Must be processed in order" | FIFO queue |
| "Messages are processed twice" | Visibility timeout too short, and an idempotent consumer |
| "High cost from empty receives" | Long polling |
| "Let a user upload without AWS credentials" | Presigned URL |

- **Trap: two consumers on one queue each get every message.** They share the messages. Use fan-out instead.
- **Trap: a presigned URL set for 7 days by a Lambda function.** It fails when the role's credentials expire.
- **Trap: a FIFO queue as an S3 event destination.** It isn't supported directly.
- **Trap: increasing retention to fix duplicates.** Look at the visibility timeout.

## Hands-on lab

You will build: S3 upload, to Lambda, to SQS, with a dead-letter queue. The cost should be close to zero.

```flow
Upload a file to `incoming/` in S3
S3 invokes `dva-file-events`
The function sends a message to the `dva-files` queue
You receive the message with the CLI
Received 3 times without being deleted: on the next attempt, it moves to `dva-files-dlq`
```

```python
import json
import os
import urllib.parse
import boto3

sqs = boto3.client("sqs")

def handler(event, context):
    for record in event["Records"]:
        key = urllib.parse.unquote_plus(record["s3"]["object"]["key"])
        sqs.send_message(
            QueueUrl=os.environ["QUEUE_URL"],
            MessageBody=json.dumps({
                "bucket": record["s3"]["bucket"]["name"],
                "key": key,
                "size": record["s3"]["object"].get("size"),
            }),
        )
```

- [ ] Create the standard queues `dva-files` and `dva-files-dlq`. Set the DLQ's retention to 14 days.
- [ ] Add a redrive policy to `dva-files` with `maxReceiveCount` set to 3.
- [ ] Create the function. Allow it only `sqs:SendMessage` on `dva-files`, plus logging.
- [ ] Create a bucket and an object-created notification for the `incoming/` prefix that invokes the function.
- [ ] Upload a file with a space in its name. Receive the message using `--wait-time-seconds 20` and check the key.
- [ ] Set the queue's visibility timeout to 10 seconds. Receive the message repeatedly without deleting it until it moves to the DLQ.
- [ ] Start a redrive from the DLQ, then receive and delete the message properly.
- [ ] Create a presigned URL with `aws s3 presign` and `--expires-in 60`. Open it in a private browser window, wait a minute and try again.
- [ ] Clean up: empty and delete the bucket, then delete both queues, the function, its role and its log group. Keep them if you are starting the Day 7 project.

## Flashcards

- What does the visibility timeout do? :: It hides a received message from other consumers while it is being processed.
- What are the default and maximum visibility timeouts? :: 30 seconds and 12 hours.
- What is the longest message retention in SQS? :: 14 days. The default is 4 days.
- What does long polling reduce? :: Empty responses, and so API calls and cost.
- When does a message move to a DLQ? :: When it has been received more than `maxReceiveCount` times without being deleted.
- How do you give several consumers their own copy of a message? :: Publish to SNS with a separate SQS queue for each consumer.
- What keeps order in a FIFO queue? :: The `MessageGroupId`. Order is kept within each group.
- Whose permissions does a presigned URL use? :: Those of the identity that signed it.
- What is the maximum presigned URL expiry with the CLI or an SDK? :: 7 days, or sooner if the signing credentials expire.
- What extra permission is needed to read an SSE-KMS object? :: `kms:Decrypt` on the key.
- How many targets can an EventBridge rule have? :: Five.

## Sources

- [S3 presigned URLs](https://docs.aws.amazon.com/AmazonS3/latest/userguide/using-presigned-url.html)
- [S3 server-side encryption](https://docs.aws.amazon.com/AmazonS3/latest/userguide/UsingServerSideEncryption.html)
- [S3 storage classes](https://docs.aws.amazon.com/AmazonS3/latest/userguide/storage-class-intro.html)
- [S3 object metadata](https://docs.aws.amazon.com/AmazonS3/latest/userguide/UsingMetadata.html)
- [S3 event notifications](https://docs.aws.amazon.com/AmazonS3/latest/userguide/EventNotifications.html)
- [SQS message quotas](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/quotas-messages.html)
- [SQS visibility timeout](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-visibility-timeout.html)
- [SQS dead-letter queues](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-dead-letter-queues.html)
- [SNS message filtering](https://docs.aws.amazon.com/sns/latest/dg/sns-message-filtering.html)
- [EventBridge retry policy](https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-rule-retry-policy.html)
- [EventBridge quotas](https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-quota.html)

## Question 1

**Domain:** Development with AWS Services
**Topic:** Fan-out

When an order is placed, the billing, shipping and analytics services must each process it at their own pace. If one service is offline, it must not lose orders or affect the others.

Which design should the developer use?

- A. One SQS queue that all three services poll
- B. A Lambda function that calls each service in turn
- C. An SNS topic with one SQS queue for each service
- D. One SQS queue with a visibility timeout of 12 hours

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** SNS sends a copy to each queue, and each queue holds messages until its service is ready. With one shared queue, each message normally goes to only one of the services, and a longer visibility timeout doesn't change that. Calling the services in turn links them together, so one failure affects the rest.

</details>

## Question 2

**Domain:** Troubleshooting and Optimization
**Topic:** Presigned URLs

A Lambda function creates presigned S3 URLs that are set to expire in 7 days. Users report that the links stop working within hours.

What is the MOST likely cause?

- A. The function signed them with temporary credentials that expired
- B. The bucket has versioning enabled for its objects
- C. Each presigned URL can be used only one time
- D. The objects were moved to S3 Standard-IA too early

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** A presigned URL can't outlive the credentials that signed it, and a function's role uses temporary credentials. Versioning doesn't invalidate links to the current object. A URL can be used repeatedly until it expires. Objects in Standard-IA can still be read immediately.

</details>

## Question 3

**Domain:** Troubleshooting and Optimization
**Topic:** Visibility timeout

Workers on Amazon EC2 poll an SQS standard queue. Each job takes about two minutes, and the queue uses the default visibility timeout. Many jobs are processed more than once.

What should the developer do FIRST?

- A. Reduce the queue's message retention period
- B. Turn on long polling for the workers
- C. Add more workers to clear the queue faster
- D. Set the visibility timeout above two minutes

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** The default timeout is 30 seconds, so messages reappear while they are still being processed. It should be longer than the job takes. Shorter retention risks losing messages. Long polling reduces empty responses. More workers would pick up the duplicates sooner. The jobs should still be idempotent, because standard queues can deliver a message more than once.

</details>

## Question 4

**Domain:** Security
**Topic:** S3 encryption

An application's role allows `s3:GetObject` on a bucket. Reads succeed for older objects, but new objects encrypted with a customer managed KMS key return `AccessDenied`.

What should the developer do?

- A. Turn off versioning on the bucket
- B. Allow the role to use `kms:Decrypt` on the key
- C. Add `s3:ListBucket` permission to the role
- D. Create a presigned URL by using the same role

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Reading an SSE-KMS object needs permission to decrypt with its key as well as permission to read the object. Versioning doesn't affect decryption. Listing the bucket isn't needed to read a known key. A presigned URL uses the signer's permissions, so it would fail in the same way.

</details>

## Question 5

**Domain:** Development with AWS Services
**Topic:** SQS FIFO

A banking application must process each account's transactions in order. Transactions for different accounts can be processed at the same time.

Which solution meets these requirements?

- A. A standard queue with long polling enabled
- B. A FIFO queue with one message group ID for all messages
- C. A FIFO queue with the account ID as the message group ID
- D. A standard queue with a delay of 15 minutes

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** FIFO queues keep order within a message group, and different groups can be processed in parallel. One group for everything would keep order but force all accounts through one at a time. Standard queues offer only best-effort ordering, with or without long polling or a delay.

</details>
