# Messaging: SQS, SNS, EventBridge, Kinesis and Step Functions

**Sources:** labs/messaging.md, gemini/day-08-09.md, manus/day-06.md

## Which service fits?

1. Must the work **wait** until someone is ready?
2. Do **several** systems need the same message?
3. Must data be **replayed**, or steps **coordinated**?

### Narration

An online shop takes an order. Billing, shipping and analytics all need to know. If the shop calls each one directly, a single slow service holds up everything.
Messaging services break that link. AWS has several, and the exam loves asking which one fits. Three questions will usually get you there.
+ Must the work wait until someone is ready for it?
+ Do several systems need the same message?
+ And does the data need to be replayed, or do the steps need to be coordinated?

## SQS: work that can wait

```flow
A consumer receives a message, and it's **hidden** from others
The consumer does the work
Finished: it **deletes** the message
Failed or too slow: the message **appears again**
```

### Narration

SQS is a queue. Messages wait there until a consumer is ready, for up to fourteen days.
+ When a consumer receives a message, SQS hides it from everyone else for a while. That's the visibility timeout, and it's thirty seconds by default.
+ The consumer does its work.
+ When it finishes, it must delete the message. Receiving a message doesn't remove it.
+ If the consumer crashes, or takes too long, the message appears again and someone else picks it up.
So if messages are being processed twice, the visibility timeout is probably shorter than the work. Make it longer, and make sure that processing a message twice does no harm.

## Queue settings that matter

- **Long polling:** wait up to 20 seconds, for fewer empty replies
- **FIFO:** keeps order within each **message group**
- **Dead-letter queue:** holds messages that keep failing

### Narration

Three settings come up all the time.
+ Long polling waits up to twenty seconds for a message to arrive. If the question mentions a high cost from empty responses, this is the answer.
+ A FIFO queue keeps messages in order, and removes duplicates. Order is kept within a message group. So give each customer their own group, and different customers can be processed at the same time.
+ And a dead-letter queue catches messages that fail too many times. They stop blocking everyone else, and you can study what went wrong.

## When one message in a batch fails

- By default, the **whole batch** is retried
- Turn on **`ReportBatchItemFailures`**
- Return only the **IDs that failed**

### Narration

When Lambda reads from a queue, it takes messages in batches. That raises a good question. What if nine succeed, and one fails?
+ By default, if your function throws an error, all ten come back, including the nine that worked.
+ To fix that, turn on partial batch responses in the event source mapping.
+ Then return the IDs of the messages that failed. Lambda deletes the rest.
One warning. If you catch an error, log it and return normally, Lambda thinks that everything worked. The failed message is deleted, and it never reaches the dead-letter queue.

## Question 1

**Domain:** Troubleshooting and Optimization
**Topic:** Visibility timeout

A worker takes about three minutes to process each message from an SQS standard queue that uses the default settings. Many messages are processed more than once.

What should the developer change FIRST?

- A. Turn on long polling for the queue
- B. Set the visibility timeout to more than three minutes
- C. Shorten the message retention period
- D. Add more workers to read from the queue

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The default visibility timeout is 30 seconds, so each message reappears while it is still being processed. Long polling reduces empty responses. Shorter retention could lose messages. More workers would pick up the duplicates even sooner.

</details>

## SNS: tell everyone at once

```flow
Publish **one message** to a topic
SNS **pushes a copy** to every subscriber
Each service has **its own queue**, and works at its own pace
```

### Narration

A queue gives each message to one consumer. But our order has to reach three services. That's what SNS is for.
+ You publish the message once, to a topic.
+ SNS pushes a copy to every subscriber.
+ And here's the pattern to remember. Subscribe a separate queue for each service. This is called fan-out. If shipping is offline, its messages wait safely, and billing doesn't notice.
If a subscriber wants only some of the messages, add a filter policy to its subscription. The publisher doesn't have to change.

## EventBridge: route by content

- **Rules** match what's inside an event
- Receives events from **AWS services** and **SaaS partners**
- **Archive** events, then **replay** them later

### Narration

EventBridge also sends events to several places, but it's smarter about where they go.
+ You write rules that look inside the event. For example, send orders over five hundred dollars to the fraud team.
+ It receives events from AWS services, and from software partners. If you see either of those in a question, think of EventBridge.
+ It can also keep an archive, and replay past events. That's very useful after you've fixed a bug.

## Question 2

**Domain:** Development with AWS Services
**Topic:** Fan-out

A company publishes each new order once. Billing, shipping and analytics must each receive every order and process it at their own speed, even after being offline for an hour.

Which design should the developer use?

- A. One SQS queue that is shared by the three services
- B. A Lambda function that calls the three services in turn
- C. One FIFO queue with a message group for each service
- D. An SNS topic with a separate SQS queue for each service

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** SNS sends a copy to each queue, and each queue holds its messages until its service is ready. Services that share one queue, standard or FIFO, compete for messages, so each order normally reaches only one of them. Calling the services in turn ties them together, so one failure affects the others.

</details>

## Kinesis: streams of data

| Clue in the question | Choose |
| --- | --- |
| Several applications read, or you need replay | **Data Streams** |
| Load into S3 with the least code | **Data Firehose** |
| Readers compete for throughput | **Enhanced fan-out** |

### Narration

Now think bigger: clicks on a website, or readings from thousands of sensors, arriving all the time. That's streaming data, and it belongs in Kinesis.
+ Data Streams keeps records for a day by default, and for up to a year. Several applications can read the same data, each at its own position, and go back to replay it.
+ Data Firehose simply delivers the data somewhere, such as S3, with no consumer code to write.
+ In a data stream, the consumers normally share the read throughput of each shard. If they start falling behind, enhanced fan-out gives each one its own.
Each shard accepts one megabyte, or one thousand records, every second. A partition key picks the shard, so choose one with plenty of different values.

## Step Functions: coordinate the steps

| | Standard | Express |
| --- | --- | --- |
| Runs for up to | **1 year** | **5 minutes** |
| Can wait for approval | Yes | No |
| Best for | Orders and approvals | High volume, short work |

### Narration

Sometimes you don't need to send a message. You need to run several steps in order, with retries, choices and error handling. Step Functions does that for you.
+ There are two types. A Standard workflow can run for up to a year. An Express workflow stops at five minutes.
+ Only a Standard workflow can pause and wait for something outside, such as a manager's approval.
+ So choose Standard for long processes that you need to track, and Express for large numbers of short tasks.
You can't switch type later, so decide before you create it.

## Question 3

**Domain:** Development with AWS Services
**Topic:** Choosing a service

A sports application receives a constant flow of player positions. Three applications read the same data, and a new one must be able to process yesterday's data again in order.

Which service should the developer use?

- A. Amazon Kinesis Data Streams
- B. Amazon SQS with a FIFO queue
- C. Amazon SNS with a filter policy
- D. AWS Step Functions with an Express workflow

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** A data stream keeps records for a set time, so several applications can read them independently, in order within each shard, and go back over older data. Consumers of a queue share its messages and can't replay them once deleted. A standard SNS topic doesn't store messages for later. Step Functions coordinates steps and doesn't store a stream.

</details>

## Recap

- **SQS** waits. **SNS** tells everyone
- **EventBridge** routes by content
- **Kinesis** streams and replays. **Step Functions** coordinates

### Narration

Here's the short version.
+ SQS holds work until someone is ready. SNS tells everyone at once. Put them together for fan-out.
+ EventBridge routes events by what's inside them.
+ Kinesis handles streams that you can replay, and Step Functions coordinates a process from start to finish.
Next time you read a scenario, look for those words before you look at the answers. Then try the fan-out lab in your study guide, and send one bad message to see where it ends up.
