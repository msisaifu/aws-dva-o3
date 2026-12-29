# Day 3: AWS Lambda fundamentals

**Domain:** Development with AWS Services (30%)

Today you write a function, connect it to other services, and learn what happens when it fails. By the end you should be able to look at any trigger and say who invokes the function, who waits and who retries.

## Objectives

- [ ] Explain the handler, runtime, layers, versions and aliases
- [ ] Classify a trigger as synchronous, asynchronous or event source mapping
- [ ] Set a sensible timeout, memory size and execution role
- [ ] Describe how S3, API Gateway, SQS, SNS and EventBridge invoke Lambda

## Core concepts

### Anatomy of a function

```python
import json
import logging
import os

logger = logging.getLogger()
logger.setLevel(os.environ.get("LOG_LEVEL", "INFO"))   # runs once per environment

def handler(event, context):                           # runs for every invocation
    logger.info(json.dumps({"requestId": context.aws_request_id}))
    return {"ok": True}
```

| Part | Meaning |
| --- | --- |
| Handler | The method Lambda calls, written as `file.function`, such as `app.handler` |
| `event` | The input. Its shape depends on the service that sent it. |
| `context` | Details of this invocation, such as the request ID and the time remaining |
| Runtime | The language environment, such as Python or Node.js |
| Layer | Shared libraries or files, up to 5 per function |
| Environment variables | Configuration, up to 4 KB in total |

Code outside the handler runs only when a new execution environment starts. That is a **cold start**. Later requests may reuse the environment, which is a **warm start**, so create SDK clients outside the handler.

### Settings

| Setting | Default or range | Guidance |
| --- | --- | --- |
| Timeout | 3 seconds by default, 30 minutes at most | Set it a little above the normal longest run |
| Memory | 128 MB to 10,240 MB | More memory also gives more CPU |
| Ephemeral storage (`/tmp`) | 512 MB to 10,240 MB | Temporary files only |

> Older courses teach a 15-minute maximum timeout. The AWS documentation now gives 1,800 seconds, or 30 minutes.

### Two kinds of permission

Mixing these up is a very common mistake:

| Question | Controlled by |
| --- | --- |
| What may the **function do**? | Execution role (identity-based policies) |
| Who may **invoke the function**? | The function's resource-based policy, or the caller's IAM permissions |

```flow
S3 wants to invoke the function
The function's **resource-based policy** must allow S3
The function runs and wants to write to DynamoDB
The function's **execution role** must allow `dynamodb:PutItem`
```

SQS is different. Lambda **polls** the queue, so the permission to read messages goes on the execution role, not on a resource-based policy.

### Invocation types

| Service | Invocation type | Who retries after an error |
| --- | --- | --- |
| API Gateway | Synchronous | The client |
| S3 | Asynchronous | Lambda, 2 more times |
| SNS | Asynchronous | Lambda, 2 more times |
| EventBridge | Asynchronous | Lambda, 2 more times |
| SQS | Event source mapping | The message returns to the queue after the visibility timeout |

**Which one is it?** Ask these questions in order:

```flow
Does the caller need the result now?
Yes: **synchronous** | No: keep going
Does Lambda read from a queue or stream?
Yes: **event source mapping** | No: **asynchronous**
```

### Dead-letter handling

| Trigger | Where failed events go |
| --- | --- |
| Asynchronous | A destination or DLQ configured on the **function** |
| SQS | A DLQ configured on the **source queue** |
| Synchronous | Nowhere. The caller receives the error and must deal with it. |

Without either of the first two, an asynchronous event is discarded after its final attempt.

### Events from each service

The function has to unpack a different structure for each source:

| Source | Where the data is |
| --- | --- |
| S3 | `event["Records"][0]["s3"]["object"]["key"]`, URL-encoded |
| SQS | `event["Records"][i]["body"]`, a string |
| SNS | `event["Records"][0]["Sns"]["Message"]`, a string |
| EventBridge | `event["detail"]`, already an object |
| API Gateway proxy | `event["body"]`, a string that may be null |

S3 object keys arrive URL-encoded, so a file called `my photo.jpg` arrives as `my+photo.jpg`. Decode it with `urllib.parse.unquote_plus`, or `GetObject` will fail.

### Versions, aliases and concurrency

- `$LATEST` is the editable copy. A **version** is a frozen snapshot.
- An **alias**, such as `prod`, points to a version. Point callers at the alias, then move it when you release.
- **Concurrency** is the number of requests being handled at the same time. The default account limit is 1,000 per Region, although new accounts may start lower. Requests above the limit are throttled with a 429 error.
- **Reserved concurrency** guarantees and caps one function's share. **Provisioned concurrency** keeps environments ready to avoid cold starts, at extra cost. Day 23 covers both in depth.

## Exam traps and keywords

| If you see | Think |
| --- | --- |
| "Function times out after 3 seconds" | The default timeout was never changed |
| "`AccessDenied` when the function writes to a table" | Execution role |
| "S3 can't invoke the function" | Resource-based policy on the function |
| "Share a library between functions" | Layer |
| "Callers shouldn't change when we deploy" | Alias |
| "Large package with custom system libraries" | Container image |

- **Trap: storing state in global variables.** Another environment won't have it, and this one may disappear.
- **Trap: storing secrets as plain environment variables.** Use Secrets Manager or Parameter Store.
- **Trap: assuming that each event arrives once.** Asynchronous and SQS delivery can repeat, so make the function idempotent.

## Hands-on lab

Create a function that validates input, logs a request ID and returns a structured response. This should cost little or nothing.

Save this as `app.py`:

```python
import json
import logging

logger = logging.getLogger()
logger.setLevel("INFO")

def respond(status, payload):
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(payload),
    }

def handler(event, context):
    request_id = context.aws_request_id
    title = event.get("title")
    if not isinstance(title, str) or not title.strip():
        logger.warning(json.dumps({"requestId": request_id, "error": "invalid title"}))
        return respond(400, {"error": "title is required", "requestId": request_id})
    logger.info(json.dumps({"requestId": request_id, "message": "note accepted"}))
    return respond(200, {"title": title.strip(), "requestId": request_id})
```

- [ ] Create an execution role that Lambda can assume. Attach only `AWSLambdaBasicExecutionRole`.
- [ ] Package the function with `zip function.zip app.py`.
- [ ] Create it with the command below, using your own account ID.
- [ ] Invoke it with a valid title, then with an empty one. Compare the results.
- [ ] Invoke it with `--invocation-type Event`. Note that you get a 202 status and no result.
- [ ] Find your request ID with `aws logs tail /aws/lambda/dva-notes --since 10m`.
- [ ] Add a five-second sleep and invoke it. Observe the timeout, then set the timeout to 10 seconds.
- [ ] Add a call to `list_buckets` without changing the role. Read the `AccessDenied` message and identify which policy would fix it.
- [ ] Publish a version and create a `prod` alias that points to it.
- [ ] Keep this function if you plan to do Day 4. Otherwise delete the function, its role and its log group.

```bash
aws lambda create-function --function-name dva-notes \
  --runtime python3.13 --handler app.handler \
  --zip-file fileb://function.zip \
  --role arn:aws:iam::ACCOUNT_ID:role/dva-notes-role

aws lambda invoke --function-name dva-notes \
  --cli-binary-format raw-in-base64-out \
  --payload '{"title": "Study Lambda"}' response.json
```

## Flashcards

- What is the default Lambda timeout? :: 3 seconds.
- What controls what a function can access? :: Its execution role.
- What lets S3 invoke a function? :: A resource-based policy on the function.
- How does S3 invoke Lambda? :: Asynchronously.
- How does API Gateway invoke a proxy function? :: Synchronously.
- How does Lambda receive SQS messages? :: It polls the queue through an event source mapping.
- Where do SQS permissions go for a Lambda consumer? :: On the function's execution role.
- What does code outside the handler do? :: It runs once for each new environment, so warm invocations can reuse its results.
- What is an alias for? :: A stable name that points to a version, so callers don't change when you deploy.
- Why decode an S3 key from an event? :: Keys arrive URL-encoded, so spaces and special characters won't match otherwise.

## Sources

- [Lambda quotas](https://docs.aws.amazon.com/lambda/latest/dg/gettingstarted-limits.html)
- [Configuring the timeout](https://docs.aws.amazon.com/lambda/latest/dg/configuration-timeout.html)
- [Execution environment](https://docs.aws.amazon.com/lambda/latest/dg/lambda-runtime-environment.html)
- [Asynchronous error handling](https://docs.aws.amazon.com/lambda/latest/dg/invocation-async-error-handling.html)
- [Using Lambda with SQS](https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-configure.html)
- [Lambda concurrency](https://docs.aws.amazon.com/lambda/latest/dg/lambda-concurrency.html)

## Question 1

**Domain:** Security
**Topic:** Lambda permissions

A Lambda function reads messages from an SQS queue through an event source mapping. The mapping can't be created because of missing permissions.

Where should the developer add the SQS permissions?

- A. In the function's resource-based policy
- B. In the function's execution role
- C. In a bucket policy that names the queue
- D. In the environment variables of the function

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Lambda polls the queue using the function's execution role, so that role needs permission to receive and delete messages. A resource-based policy is for services that push events to the function. A bucket policy applies to S3. Environment variables hold configuration and grant nothing.

</details>

## Question 2

**Domain:** Troubleshooting and Optimization
**Topic:** S3 events

A function triggered by S3 works for `report.csv` but fails with a "key does not exist" error for `sales report.csv`. The object is in the bucket.

What should the developer do?

- A. URL-decode the object key before calling `GetObject`
- B. Increase the function's timeout to allow for larger files
- C. Turn on versioning so that the object can be found
- D. Give the function's role permission to list all buckets

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Keys in S3 event notifications are URL-encoded, so the space must be decoded to match the real key. A timeout produces a different error. Versioning keeps older copies and doesn't change key names. Listing buckets isn't needed to read an object whose key is known.

</details>

## Question 3

**Domain:** Development with AWS Services
**Topic:** Invocation types

An application calls a Lambda function through the AWS SDK and must continue immediately without waiting for the result.

What should the developer do?

- A. Set the function's timeout to one second
- B. Use the `RequestResponse` invocation type
- C. Set the function's reserved concurrency to one
- D. Use the `Event` invocation type

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** The `Event` type invokes the function asynchronously, and Lambda returns once the event is queued. `RequestResponse` waits for the result. A short timeout would stop the function from finishing its work. Reserved concurrency limits parallel executions and doesn't change whether the caller waits.

</details>

## Question 4

**Domain:** Development with AWS Services
**Topic:** Initialisation

A function creates a new database connection inside its handler on every request, which adds 200 ms each time.

Which change improves performance with the LEAST effort?

- A. Save the open connection to a file in `/tmp`
- B. Move the connection code to a Lambda layer
- C. Create the connection outside the handler
- D. Invoke the function asynchronously from the client

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Code outside the handler runs once per environment, so warm invocations reuse the connection. An open connection can't be saved to a file. A layer shares code, but the connection would still be made wherever that code is called. Asynchronous invocation hides the delay from the caller without removing it.

</details>

## Question 5

**Domain:** Development with AWS Services
**Topic:** Dead-letter handling

An SNS topic invokes a Lambda function. When the function fails repeatedly, the events are lost. The team wants to keep them for investigation.

What should the developer do?

- A. Configure an on-failure destination on the function
- B. Increase the memory allocated to the function
- C. Set a longer retention period on the SNS topic
- D. Turn on provisioned concurrency for the function

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** SNS invokes the function asynchronously, so once the retries are used up, an on-failure destination receives the event. Memory and provisioned concurrency affect performance and don't store failed events. A standard SNS topic delivers messages and doesn't have a retention setting that would keep them for later inspection.

</details>
