# AWS Lambda: how it runs, fails and scales

**Sources:** labs/lambda.md, gemini/day-03.md, manus/day-03.md

## Three questions that unlock Lambda

1. How was the function **invoked**?
2. What happens when it **fails**?
3. How does it **scale**?

### Narration

Lambda runs your code without you managing a server. That sounds simple, so why does it catch people out in the exam?
Because most Lambda questions aren't really about code. They come down to three things.
+ First, how was the function invoked?
+ Second, what happens when it fails, and who tries again?
+ And third, how does it scale when traffic grows?
Keep those three questions in mind. By the end of this lesson, you'll be able to answer each one for any scenario.

## The life of an execution environment

```flow
**Init:** start the runtime, run code outside the handler
**Invoke:** run the handler, once per request
New request: **warm start** | Idle: **Shutdown**
```

### Narration

Every function runs inside an execution environment. Let's follow one from start to finish.
+ It begins with the Init phase. Lambda starts the runtime, then runs any code you wrote outside the handler. This is the cold start.
+ Next comes Invoke. Lambda calls your handler with the event. One environment handles one request at a time.
+ If another request arrives, Lambda can reuse the same environment. That's a warm start, and it skips Init. If nothing arrives for a while, the environment shuts down.
Reuse is likely, but it's never guaranteed. So treat memory and temporary files as a cache, never as storage.

## Put slow setup outside the handler

```python
import os, boto3

table = boto3.client("dynamodb")      # once per environment
TABLE_NAME = os.environ["TABLE_NAME"]

def handler(event, context):          # every request
    return table.get_item(
        TableName=TABLE_NAME,
        Key={"pk": {"S": event["id"]}},
    )
```

> Create clients and connections **outside** the handler.

### Narration

Here's what that means for the code you write.
+ The database client is created at the top, outside the handler. It's built once, and every warm request reuses it.
If you moved that line inside the handler, you'd pay for the setup on every single request.
+ So remember the rule. Create clients and connections outside the handler.

## The settings that matter

| Setting | What to know |
| --- | --- |
| Timeout | 3 seconds by default, 30 minutes at most |
| Memory | 128 MB to 10,240 MB |
| CPU | Rises with memory: one vCPU at 1,769 MB |
| `/tmp` storage | 512 MB to 10,240 MB |

### Narration

You control a handful of settings, and a few of them come up again and again.
+ The default timeout is only three seconds. If a new function stops after three seconds, that's why. The maximum is now thirty minutes. Older courses still say fifteen.
+ You choose the memory, from 128 megabytes up to about ten gigabytes.
+ There's no separate setting for CPU. It rises with memory. So if a function is limited by the processor, give it more memory, even if it isn't using what it has.
+ And you get temporary storage, for files you only need while the function runs.

## Two permissions, two directions

| Question | Controlled by |
| --- | --- |
| What may the function **do**? | Execution role |
| Who may **invoke** the function? | Resource-based policy |

> SQS is different: Lambda **polls** the queue, so its permission goes on the execution role.

### Narration

Permissions are where many people slip up, because there are two kinds, and they point in opposite directions.
+ The execution role controls what your function can do, such as writing to a DynamoDB table.
+ A resource-based policy on the function controls who can invoke it, such as an S3 bucket.
So if S3 can't trigger your function, don't edit the execution role. Look at the function's own policy.
+ SQS is the exception. Lambda goes to the queue and collects the messages itself. That means the permission belongs on the execution role.

## Question 1

**Domain:** Security
**Topic:** Lambda permissions

A Lambda function is triggered by S3 uploads. It starts correctly, but it fails with `AccessDenied` when it writes to a DynamoDB table.

Where should the developer add the missing permission?

- A. In the function's resource-based policy
- B. In the S3 bucket policy
- C. In the function's execution role
- D. In the function's environment variables

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Writing to a table is something the function does, so the execution role controls it. The function already starts, so its resource-based policy is working. A bucket policy controls access to S3. Environment variables hold configuration and grant nothing.

</details>

## Three ways to invoke a function

| Type | Typical source | Who retries |
| --- | --- | --- |
| Synchronous | API Gateway | The caller |
| Asynchronous | S3, SNS, EventBridge | Lambda, twice more |
| Event source mapping | SQS, Kinesis, DynamoDB Streams | Depends on the source |

### Narration

Now for the first of our three questions. How was the function invoked?
+ With a synchronous invocation, the caller waits for the answer. API Gateway works this way. If something fails, the caller gets the error, and the caller decides whether to retry.
+ With an asynchronous invocation, Lambda puts the event in its own queue and replies straight away. S3, SNS and EventBridge all do this. If your code fails, Lambda tries twice more.
+ With an event source mapping, Lambda reads from a queue or a stream, and hands your function a batch. What happens after a failure depends on the source.
When you read a scenario, find the trigger first. It tells you who waits, and who retries.

## When an asynchronous event fails

```flow
First attempt fails
Wait 1 minute, then try again
Wait 2 minutes, then try once more
Destination or DLQ set: **event kept** | Neither set: **event lost**
```

### Narration

That brings us to the second question. What happens when it fails? Let's start with asynchronous events.
+ Your code raises an error on the first attempt.
+ Lambda waits one minute, then tries again.
+ If that fails, it waits two minutes, and tries one last time. That's three attempts in total.
+ Then it depends on you. With an on-failure destination or a dead-letter queue, the event is kept so you can investigate. Without one, it's gone.
Choose a destination for new work. It records more detail, and it can handle successes as well as failures.

## When a batch from SQS fails

- One bad message fails the **whole batch**
- Return `ReportBatchItemFailures` to retry only the bad ones
- Visibility timeout: at least **6 times** the function timeout
- The dead-letter queue belongs on the **source queue**

### Narration

Queues behave differently, and the exam loves this difference.
+ By default, one bad message fails the whole batch. All of the messages go back to the queue, including the ones you'd already processed.
+ The fix is to report batch item failures. Your function returns the IDs of the messages that failed, and only those are retried.
+ Next, set the queue's visibility timeout to at least six times the function's timeout. If it's too short, messages reappear while you're still working on them.
+ Finally, the dead-letter queue goes on the source queue, not on the function. The function's own setting only covers asynchronous events.

## Question 2

**Domain:** Development with AWS Services
**Topic:** Failure handling

A Lambda function processes messages from an SQS queue. Messages that keep failing must be set aside for investigation.

Where should the developer configure the dead-letter queue?

- A. On the source queue, in its redrive policy
- B. On the function, in its asynchronous settings
- C. On the function's `prod` alias
- D. On an EventBridge rule that watches the function

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** With an event source mapping, failed messages return to the queue, so the queue's redrive policy decides when they move to a dead-letter queue. The function's asynchronous settings don't apply, because SQS messages are polled. An alias or an EventBridge rule doesn't receive the queue's failed messages.

</details>

## Reserved or provisioned concurrency?

| | Reserved | Provisioned |
| --- | --- | --- |
| Purpose | Guarantees and **caps** | Keeps environments **ready** |
| Fixes cold starts | No | Yes |
| Extra charge | No | Yes |

### Narration

Our third question is about scale. Lambda adds environments as requests arrive, up to a default of one thousand at once in each Region. Two settings change that, and their names are easy to confuse.
+ Reserved concurrency guarantees capacity for a function, and also caps it. Use it to stop a function from overwhelming a database. Provisioned concurrency does something else. It keeps environments started and ready.
+ So only provisioned concurrency helps with cold starts. Reserved concurrency doesn't.
+ And only provisioned concurrency costs extra, because you pay to keep it ready.
There's another option for cold starts, called SnapStart. It restores your function from a snapshot, and it supports Java, Python and .NET. You can't combine it with provisioned concurrency.

## Release safely with versions and aliases

```flow
Publish a **version**: a frozen snapshot of code and settings
Callers use the **alias** `prod`, never a version number
**90%** of traffic: version 7 | **10%** of traffic: version 8
```

### Narration

One more skill to learn. How do you release new code without surprises?
+ First, publish a version. It's a frozen snapshot that can't change.
+ Then point your callers at an alias, such as prod. When you release, you move the alias, and nobody else has to change anything.
+ An alias can also split traffic between two published versions. Send ten percent to the new one, and watch your alarms. If something goes wrong, move everything back.

## Question 3

**Domain:** Troubleshooting and Optimization
**Topic:** Concurrency

A Lambda function opens database connections. During busy periods it scales so far that the database refuses new connections. The team wants to limit the function at no extra charge.

What should the developer configure?

- A. Provisioned concurrency on the alias
- B. Reserved concurrency on the function
- C. SnapStart on published versions
- D. A longer timeout on the function

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Reserved concurrency caps how many environments can run at once, and has no charge. Provisioned concurrency keeps environments ready and is charged. SnapStart shortens cold starts. A longer timeout could keep connections open for longer.

</details>

## Recap: ask these three questions

- **Invoked?** Synchronous, asynchronous or event source mapping
- **Failed?** Caller retries, Lambda retries, or back to the queue
- **Scaling?** Reserved caps it, provisioned warms it

### Narration

Let's bring it together with the three questions we started with.
+ How was it invoked? Synchronous, asynchronous, or through an event source mapping.
+ What happens when it fails? Either the caller retries, Lambda retries, or the message goes back to the queue.
+ And how does it scale? Reserved concurrency caps it. Provisioned concurrency keeps it warm.
Next, try the hands-on lab in your study guide. Break a function on purpose, then watch what Lambda does. You'll remember it far better than any slide. Good luck with your study.
