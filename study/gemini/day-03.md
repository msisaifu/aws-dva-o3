# Day 3: AWS Lambda deep dive

**Domain:** Development with AWS Services (30%)

Lambda appears across every exam domain. Most questions come down to three things: how the function was invoked, what happens when it fails, and how it scales. Get those right and the rest is detail.

## Objectives

- [ ] Describe what happens in the Init, Invoke and Shutdown phases
- [ ] Choose memory, timeout and storage settings for a workload
- [ ] Say who retries a failure for each invocation type
- [ ] Choose between a dead-letter queue, a destination and partial batch responses
- [ ] Separate reserved from provisioned concurrency, and know when SnapStart fits

## Core concepts

### Execution environment lifecycle

```flow
**Init:** start extensions and the runtime, then run code outside the handler
**Invoke:** run the handler, once for each request
Another request arrives: **reuse** the environment (warm start) | No requests for a while: **Shutdown**
```

| Phase | What to know |
| --- | --- |
| Init | Limited to 10 seconds for standard on-demand functions. A cold start includes this phase, and you are charged for the time. |
| Invoke | Limited by the function timeout. One environment handles one request at a time. |
| Shutdown | Up to 2 seconds if external extensions are registered, and none if there are no extensions |

Put SDK clients and database connections **outside the handler**, so warm invocations reuse them:

```python
import os
import boto3

table = boto3.client("dynamodb")          # Init: runs once per environment
TABLE_NAME = os.environ["TABLE_NAME"]

def handler(event, context):              # Invoke: runs for every request
    return table.get_item(TableName=TABLE_NAME, Key={"pk": {"S": event["id"]}})
```

> Reuse is likely but never guaranteed. Treat global variables and `/tmp` as a cache, not as storage, and never keep one user's data where the next request could read it.

### Memory, CPU, timeout and storage

| Setting | Value |
| --- | --- |
| Memory | 128 MB to 10,240 MB |
| CPU | Rises with memory; 1,769 MB gives the equivalent of one vCPU |
| Timeout | 3 seconds by default, 1,800 seconds (30 minutes) at most |
| `/tmp` storage | 512 MB to 10,240 MB |
| Environment variables | 4 KB in total |
| Layers | 5 per function |
| Zip package | 50 MB zipped for direct upload; 250 MB unzipped, including layers |
| Container image | 10 GB |
| Synchronous payload | 6 MB each for request and response |
| Asynchronous payload | 1 MB |

> **Older material differs.** Many DVA-C02 resources give a 15-minute timeout and a 256 KB asynchronous payload. The table shows the AWS documentation as of December 2026. If an exam question seems to rely on an older figure, choose the option that best fits the rest of the scenario.

There is no separate CPU setting. If a function is slow because it is **CPU-bound**, add memory. This can even cost less, because the function finishes sooner.

### Environment variables, layers and extensions

- **Environment variables** hold configuration that changes between environments. They are encrypted at rest, but use Secrets Manager or Parameter Store for secrets.
- **Layers** share libraries between functions. They count towards the 250 MB unzipped limit, so they don't help a package that is too big. Use a container image for that.
- **Extensions** run alongside the function for monitoring, security or configuration tools. External extensions run as separate processes.

### Invocation models

| | Synchronous | Asynchronous | Event source mapping |
| --- | --- | --- | --- |
| How it works | Caller waits for the result | Lambda queues the event and returns HTTP 202 | Lambda polls the source and invokes with a batch |
| Typical sources | API Gateway, Application Load Balancer, SDK `RequestResponse` | S3, SNS, EventBridge, SDK `Event` | SQS, Kinesis, DynamoDB Streams |
| Who retries | The caller | Lambda: 2 more attempts by default | Depends on the source |
| Failed events go to | The caller, as an error | Destination or dead-letter queue | The SQS queue's own DLQ, or an on-failure destination for streams |

### Asynchronous error handling

```flow
Event arrives and Lambda queues it
Function runs
Success: send to the **on-success destination**, if set | Function error: wait 1 minute, then retry
Second failure: wait 2 minutes, then retry once more
Third failure: send to the **on-failure destination** or **DLQ**, or discard the event if neither is set
```

Throttling (429) and system errors (5xx) follow a different path. Lambda returns the event to its internal queue and keeps trying for up to 6 hours by default.

| | Destination | Dead-letter queue |
| --- | --- | --- |
| Triggered by | Success or failure | Failure only |
| Targets | SQS, SNS, Lambda, EventBridge, and S3 for failures | SQS or SNS |
| Record contains | Request and response details | The original event, with error attributes |
| Set on | Function, version or alias | Function configuration |

Both need **standard** queues and topics, not FIFO. Prefer destinations for new work, because they carry more detail.

### Event source mapping error handling

```flow
Lambda polls a batch from the source and invokes the function
The function fails
**SQS:** messages reappear after the visibility timeout | **Streams:** the batch is retried and the shard is blocked
**SQS:** after `maxReceiveCount`, the message moves to the queue's DLQ | **Streams:** split the batch, limit retries or age, then use an on-failure destination
```

| Problem | Fix |
| --- | --- |
| One bad SQS message makes the whole batch retry | `ReportBatchItemFailures` |
| SQS messages are processed again while still in progress | Queue visibility timeout of at least 6 times the function timeout |
| One bad stream record blocks a shard | `BisectBatchOnFunctionError`, with limits on retries or record age |

For SQS, the DLQ belongs on the **queue**, not on the function. A function's DLQ handles asynchronous invocations only.

### Versions, aliases and traffic shifting

- A **version** is an immutable snapshot of the code and configuration. `$LATEST` is the only one you can change.
- An **alias** is a named pointer to a version, such as `prod`. Callers use the alias ARN, so they don't change when you release.
- An alias can split traffic between **two published versions** by weight. It can't include `$LATEST`, and both versions need the same execution role and DLQ settings.

```bash
aws lambda publish-version --function-name orders
aws lambda update-alias --function-name orders --name prod \
  --function-version 7 --routing-config 'AdditionalVersionWeights={"8"=0.1}'
```

This keeps 90% of requests on version 7 and sends 10% to version 8. CodeDeploy automates the same approach.

### Concurrency

Concurrency is the number of requests in progress at once:

```text
concurrency = requests per second x average duration in seconds
100 requests per second x 0.5 seconds = 50
```

| | Reserved concurrency | Provisioned concurrency |
| --- | --- | --- |
| Purpose | Guarantees capacity and also caps it | Keeps environments initialised |
| Reduces cold starts | No | Yes |
| Extra charge | No | Yes |
| Applies to | The whole function | A version or alias, not `$LATEST` |
| Typical use | Protecting a database, or protecting other functions | Latency-sensitive APIs with predictable load |

The default account limit is 1,000 concurrent executions per Region, although new accounts may start lower. Lambda keeps at least 100 unreserved. Setting reserved concurrency to 0 stops a function from running, which is a quick emergency brake.

### Reducing cold starts

| Option | How it helps | Limits |
| --- | --- | --- |
| Provisioned concurrency | Environments are ready before requests arrive | Costs money while configured |
| SnapStart | Restores from a snapshot taken after Init | Java 11+, Python 3.12+ and .NET 8+; published versions only |
| Smaller package, less Init work | Shorter Init phase | Needs code changes |
| More memory | More CPU during Init | Raises the price per millisecond |

SnapStart **can't be combined** with provisioned concurrency, Amazon EFS or more than 512 MB of `/tmp`. Because many environments start from one snapshot, generate unique values and open connections after the restore, not during Init.

## Exam traps and keywords

| If you see | Think |
| --- | --- |
| "Double-digit millisecond latency" with "predictable traffic" | Provisioned concurrency |
| "Java function, slow start, no extra cost" | SnapStart |
| "Too many database connections" | Reserved concurrency or RDS Proxy |
| "Route results to another service without code" | Destinations |
| "Only the failed messages" | `ReportBatchItemFailures` |
| "Function is CPU-bound" | More memory |
| "Send 10% of traffic to the new version" | Weighted alias |

- **Trap: reserved concurrency fixes cold starts.** It only sets aside and limits capacity.
- **Trap: putting a DLQ on a function that SQS invokes.** Put it on the source queue.
- **Trap: adding retry code for S3 events.** S3 invokes asynchronously, so Lambda already retries twice.
- **Trap: more layers for an oversized package.** Layers share the same 250 MB limit.

## Hands-on lab

This fits within normal low-cost usage, but **provisioned concurrency is charged while it is configured**, so remove it straight after the test.

- [ ] Create a function that logs a message outside the handler and another inside it. Invoke it several times and find which message appears only once.
- [ ] Compare the `Init Duration` value in the `REPORT` log line for the first and second invocations.
- [ ] Invoke it synchronously, then with `--invocation-type Event`. Note the different status codes.
- [ ] Add an SQS on-failure destination, make the function raise an error, and invoke it asynchronously. Watch both retries, then read the record in the queue.
- [ ] Publish two versions, create a `prod` alias, and split traffic 90/10. Invoke the alias 30 times and count the versions.
- [ ] Set reserved concurrency to 0, invoke the function and note the throttling error. Then remove the setting.
- [ ] Set provisioned concurrency to 1 on the alias, compare the first response time, then remove it immediately.
- [ ] Clean up: delete the function, its queue, its role and its log group.

## Flashcards

- What runs during the Init phase? :: Extensions, the runtime, and code outside the handler.
- How do you give a function more CPU? :: Increase its memory. One vCPU is reached at 1,769 MB.
- How many times does Lambda try an asynchronous event that keeps causing function errors? :: Three times: the first attempt and 2 retries.
- Who retries a synchronous invocation? :: The caller.
- Destination or DLQ: which can also handle success? :: A destination.
- Where does the DLQ go when SQS triggers a function? :: On the source queue, through its redrive policy.
- What does reserved concurrency do? :: It guarantees and caps a function's concurrency. It doesn't reduce cold starts.
- Can provisioned concurrency be set on `$LATEST`? :: No. Use a published version or an alias.
- How many versions can one alias route to? :: Two, and both must be published.
- What can't be combined with SnapStart? :: Provisioned concurrency, Amazon EFS, or more than 512 MB of `/tmp`.
- How do you calculate concurrency? :: Requests per second multiplied by average duration in seconds.

## Sources

- [Lambda quotas](https://docs.aws.amazon.com/lambda/latest/dg/gettingstarted-limits.html)
- [Lambda execution environment](https://docs.aws.amazon.com/lambda/latest/dg/lambda-runtime-environment.html)
- [Asynchronous error handling](https://docs.aws.amazon.com/lambda/latest/dg/invocation-async-error-handling.html)
- [Destinations and dead-letter queues](https://docs.aws.amazon.com/lambda/latest/dg/invocation-async-retain-records.html)
- [SQS error handling](https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-errorhandling.html)
- [Lambda concurrency](https://docs.aws.amazon.com/lambda/latest/dg/lambda-concurrency.html)
- [Provisioned concurrency](https://docs.aws.amazon.com/lambda/latest/dg/provisioned-concurrency.html)
- [SnapStart](https://docs.aws.amazon.com/lambda/latest/dg/snapstart.html)
- [Alias routing](https://docs.aws.amazon.com/lambda/latest/dg/configuring-alias-routing.html)

## Question 1

**Domain:** Development with AWS Services
**Topic:** Asynchronous invocation

An S3 event notification invokes a Lambda function to create thumbnails. Some images are corrupt and always cause an error. The team wants details of each failed event, including the error response, sent to an SQS queue without changing the function's code.

What should the developer configure?

- A. A redrive policy on the S3 bucket that points to the queue
- B. Reserved concurrency, so that failed events wait in the queue
- C. An on-failure destination on the function that targets the queue
- D. An event source mapping between the queue and the function

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** S3 invokes the function asynchronously. After the retries, an on-failure destination sends a record with request and response details, and needs no code. S3 buckets don't have redrive policies. Reserved concurrency controls scaling, not failed events. An event source mapping would make the function read from the queue, which is the opposite direction.

</details>

## Question 2

**Domain:** Development with AWS Services
**Topic:** Concurrency

A Lambda function writes to a relational database that supports a limited number of connections. During traffic peaks, the database rejects connections. The team must cap the number of simultaneous function instances at no extra charge.

Which setting should the developer use?

- A. Reserved concurrency
- B. Provisioned concurrency
- C. A longer function timeout
- D. A larger `/tmp` allocation

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Reserved concurrency sets a maximum for the function and has no charge. Provisioned concurrency prepares environments and is charged, but its purpose is lower latency. A longer timeout could hold connections open for longer. Temporary storage has no effect on connections.

</details>

## Question 3

**Domain:** Troubleshooting and Optimization
**Topic:** Performance tuning

A function that compresses images takes 40 seconds with 512 MB of memory. Its logs show that it uses only 180 MB, and it makes no network calls while compressing.

Which change is MOST likely to reduce the run time?

- A. Reduce memory to 256 MB to match the actual usage
- B. Move the compression library from the package to a layer
- C. Increase the function's timeout to two minutes
- D. Increase memory to about 1,769 MB

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Compression is CPU-bound, and CPU is allocated in proportion to memory, so more memory brings more CPU even though the extra memory isn't needed. Reducing memory would slow the function down. A layer changes how a library is packaged, not how fast it runs. A longer timeout allows a slow run to finish but doesn't speed it up.

</details>

## Question 4

**Domain:** Testing and Deployment
**Topic:** Aliases

A developer wants to send 5% of production traffic to new function code and roll back quickly if errors rise. Clients call the function through the `prod` alias.

What should the developer do?

- A. Update `$LATEST` and add it to the alias with a weight of 5%
- B. Publish a new version and give it a 5% weight on the alias
- C. Create a second alias and ask 5% of the clients to use it
- D. Publish a new version and set its reserved concurrency to 5%

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** A weighted alias splits traffic between two published versions, and removing the weight rolls back at once. `$LATEST` can't be used in weighted routing. A second alias requires clients to change. Reserved concurrency applies to a whole function and is a number of executions, not a share of traffic.

</details>

## Question 5

**Domain:** Troubleshooting and Optimization
**Topic:** Cold starts

A Java 21 function has long cold starts caused by framework initialisation. Traffic is irregular, and the team doesn't want to pay for idle capacity.

Which solution is the BEST fit?

- A. Provisioned concurrency with a high fixed value
- B. A scheduled rule that invokes the function every hour
- C. SnapStart on published versions of the function
- D. Reserved concurrency equal to the expected peak

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** SnapStart restores environments from a snapshot taken after initialisation, supports Java, and suits irregular traffic without keeping environments running. Provisioned concurrency would work, but it is charged while idle. An hourly call keeps few environments warm, if any. Reserved concurrency doesn't initialise anything in advance.

</details>
