# Day 23: Lambda and API performance

**Domain:** Troubleshooting and Optimization (22%)

"The function is slow" isn't a diagnosis. A slow function may be waiting for a processor, for a database, for a new environment or for its turn. Each cause has a different fix, and the exam likes to offer you all of them at once. Today you learn to find the cause first.

## Objectives

- [ ] Explain what a cold start contains, and three ways to shorten it
- [ ] Choose memory and timeout from measurements
- [ ] Calculate concurrency, and tell reserved from provisioned concurrency
- [ ] Reuse connections, and protect a database from too many of them
- [ ] Use throttling, caching and timeouts in API Gateway
- [ ] Name the correct fix for a measured bottleneck

## Core concepts

### Where does the time go?

```flow
**Wait for an environment:** none is free, so Lambda starts one
**Init (cold start):** load the code, start the runtime, run the code outside the handler
**Handler:** your calculation, and waiting for other services
**After it:** API Gateway returns the answer
```

The function's `REPORT` log line tells you most of it:

```text
REPORT RequestId: ... Duration: 812.40 ms Billed Duration: 1105 ms Memory Size: 512 MB Max Memory Used: 96 MB Init Duration: 291.77 ms
```

- `Init Duration` appears only after a **cold start**. It counts towards the billed duration.
- `Max Memory Used` close to `Memory Size` means that the function needs more memory.
- The `Duration` metric **doesn't include** the cold start. A user feels both.

### Shorten the cold start

| Method | Good for | Remember |
| --- | --- | --- |
| Smaller package, fewer imports | Every function | Free, so do it first |
| Create SDK clients **outside the handler** | Every function | It also makes warm calls faster |
| More memory | Heavy start-up code | More CPU during the start as well |
| **SnapStart** | Java 11+, Python 3.12+ and .NET 8+ | Works on published versions, not `$LATEST`. Not with provisioned concurrency. No extra charge for Java, but Python and .NET pay for the snapshot |
| **Provisioned concurrency** | Strict latency goals, known peaks | You pay for it while it is on, even without requests |

A **layer** shares code between functions. It doesn't make the function smaller: layers count towards the 250 MB unzipped limit, and must be loaded too.

With SnapStart, many environments start from one snapshot. Create unique values, such as random IDs, and network connections **after** the restore.

### Memory is also CPU

You choose 128 MB to 10,240 MB, and CPU grows with it. At **1,769 MB** a function has one full vCPU.

| The function mostly | More memory |
| --- | --- |
| **Calculates** (images, encryption, parsing) | Makes it faster, often at a similar price |
| **Waits** (database, other API) | Doesn't help, and costs more |
| Runs on a single thread, above 1,769 MB | Helps little, because it can't use a second CPU |

Lambda charges for GB-seconds: memory in GB × billed seconds. An example with invented times:

| Memory | Time | GB-seconds |
| --- | --- | --- |
| 128 MB (0.125 GB) | 8 s | 1.0 |
| 512 MB (0.5 GB) | 2 s | 1.0 |
| 1,024 MB (1 GB) | 1 s | 1.0 |

The price is the same, and the last one is eight times faster. **AWS Lambda Power Tuning** measures this for your own function. **AWS Compute Optimizer** gives recommendations from past use.

### Timeouts

- Lambda: 3 seconds by default, **30 minutes** at most. (Older courses say 15.)
- REST API integration: 29 seconds by default. Regional and private APIs can request more. HTTP API: 30 seconds at most.
- Set the function's timeout **a little above** its slowest normal run. A very long timeout hides problems, and costs money when something hangs.
- Give your SDK calls a **shorter** timeout than the function. Then your code can still log the error and answer properly.
- Work that takes longer than the API may wait belongs in a **queue**. Answer 202 at once, and let the client ask for the result later.

### Concurrency

**Concurrency = requests per second × average duration in seconds.** With 100 requests per second and 500 ms each, you need 50 environments. If you halve the duration, you halve the concurrency.

| | Reserved concurrency | Provisioned concurrency |
| --- | --- | --- |
| Does | **Guarantees and limits** a function's share | Keeps environments **started and ready** |
| Solves | One function takes all the capacity, or floods a database | Cold starts |
| Costs extra | No | Yes |
| Set on | The function | A version or an alias, not `$LATEST` |
| Above the limit | Throttled, 429 | Uses normal environments, with cold starts |

- The account's default limit is **1,000 per Region**, shared by all functions. At least 100 must stay unreserved.
- A function can grow by **1,000 environments every 10 seconds**.
- Reserved concurrency of **0** stops a function completely. That is a useful emergency switch.
- For an SQS source, **maximum concurrency** on the event source mapping limits that queue alone. Don't set it higher than the reserved concurrency.
- Use **Application Auto Scaling** to change provisioned concurrency by schedule or by use.

What happens to throttled requests depends on the caller: a synchronous caller gets 429, an asynchronous event is retried for up to 6 hours, and an SQS message returns to the queue.

### Connections

A new TCP and TLS connection takes time in every call. Create the client once, outside the handler, and the next call in the same environment reuses it.

Relational databases have another problem: 500 environments open 500 connections. **Amazon RDS Proxy** keeps a shared pool between Lambda and the database. A pool inside your function doesn't help much, because an environment normally handles only one request at a time.

### API Gateway

| Tool | Does | Remember |
| --- | --- | --- |
| **Throttling** | Limits requests per second (rate) and peaks (burst). Clients get **429** | The account default is 10,000 per second in most Regions |
| **Usage plan** | A limit and a quota for each API key | REST API only |
| **Cache** | Answers `GET` requests without calling the backend | REST API only. 300 seconds by default, 3,600 at most. **Charged per hour** |
| **Payload limit** | 10 MB for each request | For larger files, use an S3 presigned URL |

- A cached answer may be old. A **cache key** must contain everything that changes the answer, such as a query parameter. Otherwise users can see each other's data.
- A client can skip the cache with `Cache-Control: max-age=0`. Require permission for that.
- A synchronous Lambda call has its own payload limit of **6 MB**, which is smaller than API Gateway's.

### Choose the fix from the measurement

| You measure | Cause | Fix |
| --- | --- | --- |
| High `Duration`, and faster with more memory | Too little CPU | **More memory**, or better code |
| High `Duration`, and unchanged with more memory | Waiting for something else | Improve the query, call in parallel, cache |
| Only the first calls are slow, `Init Duration` is high | Cold start | Smaller package, SnapStart, provisioned concurrency |
| `Throttles` above 0 | Concurrency limit | Shorter duration, higher limit, or a queue |
| `Latency` much higher than `IntegrationLatency` | API Gateway or the authoriser | Cache the authoriser's result |
| The same answers again and again | Repeated work | **Cache** |
| Peaks overload the backend | Load arrives too fast | **Queue**, and limited concurrency |
| 504, but the function works | Longer than the integration timeout | Work asynchronously |

## Exam traps and keywords

| If you see | Think |
| --- | --- |
| "Eliminate cold starts for a Node.js function" | Provisioned concurrency |
| "Reduce start time of a Java function without extra running cost" | SnapStart |
| "Guarantee capacity for a critical function" | Reserved concurrency |
| "Too many database connections from Lambda" | RDS Proxy |
| "CPU-heavy function is slow" | More memory |
| "Same GET request thousands of times per minute" | API Gateway cache or CloudFront |
| "Requests take two minutes, API returns 504" | SQS or Step Functions, with 202 |
| "Protect a slow legacy system from peaks" | SQS and maximum concurrency |

- **Trap: reserved concurrency reduces cold starts.** It only sets a share. Provisioned concurrency keeps environments warm.
- **Trap: a longer Lambda timeout solves a 504.** API Gateway stops waiting first.
- **Trap: a CPU setting for Lambda.** You choose memory, and CPU follows.
- **Trap: provisioned concurrency on `$LATEST`.** It needs a version or an alias.
- **Trap: more memory for every slow function.** It doesn't make a database answer faster.

## Hands-on lab

You measure two kinds of slowness with one function. Then you create a throttle on purpose.

> **Cost:** a few dozen short invocations cost almost nothing. This lab doesn't use provisioned concurrency or an API cache, because both are charged by time.

- [ ] Save this as `app.py`:

```python
import hashlib
import time

calls = 0                  # Code out here runs once per environment, in the cold start.


def handler(event, context):
    global calls
    calls += 1
    begin = time.perf_counter()
    if event.get("mode") == "wait":
        time.sleep(1)      # Stands in for a slow API or database.
    else:
        hashlib.pbkdf2_hmac("sha256", b"secret", b"dva-lab", 1_000_000)
    return {
        "mode": event.get("mode", "cpu"),
        "ms": round((time.perf_counter() - begin) * 1000),
        "callsInThisEnvironment": calls,
    }
```

- [ ] Create a role that can only write logs, and the function:

```bash
aws iam create-role --role-name dva-bench --assume-role-policy-document \
  '{"Version":"2012-10-17","Statement":[{"Effect":"Allow","Principal":{"Service":"lambda.amazonaws.com"},"Action":"sts:AssumeRole"}]}'
aws iam attach-role-policy --role-name dva-bench \
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
sleep 10
zip app.zip app.py
ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
aws lambda create-function --function-name dva-bench --runtime python3.13 \
  --handler app.handler --timeout 60 --zip-file fileb://app.zip \
  --role arn:aws:iam::${ACCOUNT}:role/dva-bench
aws lambda wait function-active-v2 --function-name dva-bench
```

- [ ] Before you run the test, **write down your guess**: how much faster is each mode with 14 times the memory?
- [ ] Save this as `bench.sh` and run `bash bench.sh`. The first call of each pair is a cold start, and the second is warm:

```bash
for MEMORY in 128 512 1769 3008; do
  aws lambda update-function-configuration --function-name dva-bench \
    --memory-size ${MEMORY} --query MemorySize --output text
  aws lambda wait function-updated-v2 --function-name dva-bench
  for MODE in cpu cpu wait wait; do
    aws lambda invoke --function-name dva-bench --cli-binary-format raw-in-base64-out \
      --payload "{\"mode\": \"${MODE}\"}" --log-type Tail \
      --query LogResult --output text out.json | base64 --decode | grep REPORT
    cat out.json; echo
  done
done
```

- [ ] Fill in a table: memory, mode, warm duration, GB-seconds. Which setting is cheapest for `cpu`, and which for `wait`?
- [ ] Compare 1,769 MB with 3,008 MB in `cpu` mode. The gain is small. Why? (One thread uses at most one vCPU.)
- [ ] Find `Init Duration`. Which lines have it, and what is `callsInThisEnvironment` there?
- [ ] Now limit the function to one environment, and send five requests at once. The variable turns off the CLI's own retries:

```bash
aws lambda put-function-concurrency --function-name dva-bench --reserved-concurrent-executions 1
for i in 1 2 3 4 5; do
  AWS_MAX_ATTEMPTS=1 aws lambda invoke --function-name dva-bench --cli-binary-format raw-in-base64-out \
    --payload '{"mode": "wait"}' out-${i}.json --query StatusCode &
done
wait
```

- [ ] You should see one or two successes, and `TooManyRequestsException` for the others. A new account can have a small concurrency limit. Then the first command is refused, because 100 must stay unreserved. Read the message and go on.
- [ ] Explain in one sentence each why the right fix for `cpu` is memory, why the fix for `wait` is a faster dependency or a cache, and why the fix for the five requests is a higher limit or a queue.
- [ ] Clean up:

```bash
aws lambda delete-function --function-name dva-bench
aws logs delete-log-group --log-group-name /aws/lambda/dva-bench
aws iam detach-role-policy --role-name dva-bench \
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
aws iam delete-role --role-name dva-bench
```

## Flashcards

- What happens during a cold start? :: Lambda loads the code, starts the runtime and runs the code outside the handler.
- At what memory does a function have one vCPU? :: 1,769 MB.
- How do you calculate concurrency? :: Requests per second × average duration in seconds.
- What does reserved concurrency do? :: It guarantees and limits one function's share. It costs nothing extra.
- What does provisioned concurrency do? :: It keeps environments ready, and is charged while it is on.
- Which runtimes support SnapStart? :: Java 11+, Python 3.12+ and .NET 8+.
- Can SnapStart and provisioned concurrency work together? :: Not on the same version.
- What does RDS Proxy solve? :: Too many database connections from many Lambda environments.
- What is the default lifetime of an API Gateway cache entry? :: 300 seconds. The maximum is 3,600.
- What is the synchronous payload limit in Lambda? :: 6 MB each for request and response.
- Which status code does a throttled client receive? :: 429
- How fast can one function scale? :: By 1,000 environments every 10 seconds.

## Sources

- [Lambda quotas](https://docs.aws.amazon.com/lambda/latest/dg/gettingstarted-limits.html)
- [Lambda memory](https://docs.aws.amazon.com/lambda/latest/dg/configuration-memory.html)
- [Execution environment lifecycle](https://docs.aws.amazon.com/lambda/latest/dg/lambda-runtime-environment.html)
- [Understanding Lambda concurrency](https://docs.aws.amazon.com/lambda/latest/dg/lambda-concurrency.html)
- [Lambda scaling behaviour](https://docs.aws.amazon.com/lambda/latest/dg/scaling-behavior.html)
- [Lambda SnapStart](https://docs.aws.amazon.com/lambda/latest/dg/snapstart.html)
- [Scaling for SQS event sources](https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-scaling.html)
- [Amazon RDS Proxy](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/rds-proxy.html)
- [API Gateway caching](https://docs.aws.amazon.com/apigateway/latest/developerguide/api-gateway-caching.html)
- [API Gateway throttling](https://docs.aws.amazon.com/apigateway/latest/developerguide/api-gateway-request-throttling.html)
- [REST API quotas](https://docs.aws.amazon.com/apigateway/latest/developerguide/api-gateway-execution-service-limits-table.html)

## Question 1

**Domain:** Troubleshooting and Optimization
**Topic:** Memory and CPU

A Lambda function with 256 MB of memory creates thumbnails. It takes 6 seconds, uses at most 110 MB and calls no other service while it calculates.

Which change will MOST likely make it faster?

- A. Set reserved concurrency to 100
- B. Raise the timeout to 30 seconds
- C. Move the code to a Lambda layer
- D. Raise the memory to 1,769 MB

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** The function calculates, so it needs CPU, and Lambda gives CPU in proportion to memory. The low memory use doesn't matter here. Reserved concurrency sets how many copies can run. A longer timeout only allows it to be slow. A layer changes how the code is packaged.

</details>

## Question 2

**Domain:** Troubleshooting and Optimization
**Topic:** Cold starts

A Node.js Lambda function answers requests at an online checkout. Each morning at 9:00, traffic rises steeply, and the first customers wait several seconds. The latency goal is strict.

What should the developer do?

- A. Set provisioned concurrency on an alias, and schedule it to rise before 9:00
- B. Set reserved concurrency on the function
- C. Turn on SnapStart
- D. Raise the function's timeout

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Provisioned concurrency keeps started environments ready, and a schedule limits the cost to the peak. Reserved concurrency guarantees a share, but its environments still start cold. SnapStart doesn't support Node.js runtimes. A timeout doesn't shorten anything.

</details>

## Question 3

**Domain:** Troubleshooting and Optimization
**Topic:** Database connections

During peaks, a Lambda function that uses Amazon RDS for PostgreSQL fails with "too many connections". The queries themselves are fast.

What is the BEST solution?

- A. Raise the function's memory
- B. Open a new connection in the handler for each request, and close it at the end
- C. Connect through Amazon RDS Proxy
- D. Raise the function's reserved concurrency

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** RDS Proxy shares a small pool of database connections among many environments. More memory changes nothing about their number. Opening a connection for each request still needs one for each running environment, and is slower. Higher concurrency makes the problem worse.

</details>

## Question 4

**Domain:** Troubleshooting and Optimization
**Topic:** Long requests

A client calls a REST API that creates a report through a Lambda function. For large reports, the client receives 504 after 29 seconds, although the function finishes successfully after 90 seconds.

Which solution fits BEST?

- A. Raise the function's timeout to 5 minutes
- B. Put the request in an SQS queue, return 202 with an ID, and let the client fetch the report later
- C. Turn on the API Gateway cache
- D. Set provisioned concurrency for the function

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** API Gateway stops waiting at its integration timeout, so long work should run asynchronously. The function already finishes, so its timeout isn't the limit. A cache can't store an answer that never arrives in time. Provisioned concurrency saves only the cold start.

</details>

## Question 5

**Domain:** Troubleshooting and Optimization
**Topic:** Protecting a backend

A Lambda function reads from an SQS queue and calls a partner's API. The partner allows only 20 requests at the same time. Other functions in the account mustn't be affected.

Which TWO settings can limit the number of parallel calls? (Select TWO.)

- A. Maximum concurrency of 20 on the event source mapping, with one call at a time in the function
- B. Provisioned concurrency of 20
- C. A shorter visibility timeout for the queue
- D. Reserved concurrency of 20 on the function, with one call at a time in the function
- E. A larger batch size

<details>
<summary>Answer</summary>

**Answer:** A, D

**Explanation:** Both settings allow at most 20 environments at once. Maximum concurrency applies to this queue, and reserved concurrency to the whole function. Provisioned concurrency isn't a limit, because more requests use normal environments. A shorter visibility timeout can cause duplicates. A larger batch puts more messages into each call, but doesn't limit the environments.

</details>
