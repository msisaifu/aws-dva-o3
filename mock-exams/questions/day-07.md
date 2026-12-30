# Day 7: Week 1 review and mini-project

## Question 1

**Domain:** Security
**Topic:** API operations and permissions
**Day:** 1

An order function calls `TransactWriteItems` to put an item in the `orders` table and update an item in the `stock` table. The call is denied. The function's role has this policy:

```json
{
  "Effect": "Allow",
  "Action": "dynamodb:TransactWriteItems",
  "Resource": "arn:aws:dynamodb:ap-southeast-2:111122223333:table/*"
}
```

Which change fixes the problem with least privilege?

- A. Keep the action, and list the two table ARNs as the resource
- B. Allow `dynamodb:PutItem` on `orders` and `dynamodb:UpdateItem` on `stock`
- C. Allow `dynamodb:BatchWriteItem` on both of the tables in place of the action
- D. Allow `dynamodb:*` on the ARNs of the `orders` and `stock` tables only

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** A transaction is authorised by the permissions for the operations inside it, here a put and an update, and no IAM action has the name used in the policy. Listing the table ARNs keeps the same invalid action. `BatchWriteItem` is a separate operation with its own permission. Allowing every DynamoDB action would work, but would also permit deleting the tables.

</details>

## Question 2

**Domain:** Development with AWS Services
**Topic:** SDK data types
**Day:** 2

A developer's boto3 code fails before any request is sent:

```python
client = boto3.client("dynamodb")
client.put_item(TableName="notes", Item={"noteId": "n-1"})
```

```text
ParamValidationError: Invalid type for parameter Item.noteId,
value: n-1, type: <class 'str'>, valid types: <class 'dict'>
```

What should the developer do?

- A. Convert the whole item to a JSON string with `json.dumps`
- B. Encode the value in Base64 before the call
- C. Write the value with its type, as `{"S": "n-1"}`
- D. Allow `dynamodb:PutItem` in the role that runs the code

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The low-level client uses DynamoDB's own format, in which every attribute value names its type. The `Table` resource would do this conversion for you. The item must be a dictionary, so a JSON string fails the same check. Base64 is used for binary values and is still a plain string here. The SDK rejected the parameters itself, so no permission was checked.

</details>

## Question 3

**Domain:** Troubleshooting and Optimization
**Topic:** Lambda event formats
**Day:** 3

An Amazon EventBridge rule invokes a Lambda function. The function fails with `TypeError: the JSON object must be str, bytes or bytearray, not dict`:

```python
def handler(event, context):
    order = json.loads(event["detail"])
    save(order["orderId"])
```

What should the developer do?

- A. Use `event["detail"]` directly
- B. Decode `event["detail"]` from Base64 first
- C. Read `event["Records"][0]["body"]` instead
- D. Read `event["Records"][0]["Sns"]["Message"]` instead

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** EventBridge delivers the detail as an object that is already parsed, so parsing it again fails. It isn't Base64 encoded. A list of records with a body is the shape of an SQS event, and a record with an SNS message is the shape of an SNS event, so neither exists here.

</details>

## Question 4

**Domain:** Development with AWS Services
**Topic:** DynamoDB writes
**Day:** 5

A profile item has the attributes `userId`, `name`, `email` and `address`. After this code runs, the item has only `userId` and `email`:

```python
table.put_item(Item={"userId": "u-42", "email": "new@example.com"})
```

The developer wants to change the email and keep the other attributes, with the fewest requests.

What should the developer do?

- A. Add a condition of `attribute_exists(userId)` to the call
- B. Read the item with `GetItem`, then write it all back
- C. Use `BatchWriteItem` with a put request for the item
- D. Use `UpdateItem` with a `SET` expression for the email

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** `UpdateItem` changes only the attributes it names, in one request. A put replaces the whole item, and a condition that the item exists only decides whether the replacement happens. Reading and writing back needs two requests and can overwrite a change made in between. A batch of put requests also replaces whole items.

</details>

## Question 5

**Domain:** Development with AWS Services
**Topic:** S3 event notifications
**Day:** 6

A bucket already has an event notification that sends object-created events for the prefix `images/` to a thumbnail function. A developer adds a second notification for the same event type and prefix, with an audit function as the destination. S3 rejects it because the configurations overlap.

Both functions must run for every new image. What should the developer do?

- A. Turn on versioning, so that each function gets its own version
- B. Send the event to an SNS topic, and subscribe both functions
- C. Send the event to one SQS queue that both functions poll
- D. Give the audit function a longer prefix, such as `images/a`

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** S3 doesn't allow two notifications for the same event type with overlapping prefixes. One notification to SNS solves this, because the topic delivers a copy to each subscriber. Versioning keeps old copies of objects and doesn't affect notifications. Two consumers on one queue share the messages, so each image would reach only one function. A longer prefix still overlaps, and would miss most of the images.

</details>

## Question 6

**Domain:** Testing and Deployment
**Topic:** Lambda versions and aliases
**Day:** 3

Clients invoke a Lambda function through its `prod` alias, which points to version 5. A developer uploads new code and tests it successfully with `$LATEST`, but clients still get the old behaviour.

What should the developer do?

- A. Upload the new code directly to version 5
- B. Change every client to invoke `$LATEST`
- C. Publish a version and point the alias to it
- D. Delete version 5 so that the alias moves forward

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Uploading code changes only the editable copy. Publishing creates a new frozen version, and moving the alias releases it without changing any client. A published version can't be edited. Sending clients to `$LATEST` would expose them to every untested upload. An alias doesn't move by itself, and Lambda won't delete a version that an alias uses.

</details>

## Question 7

**Domain:** Troubleshooting and Optimization
**Topic:** Lambda proxy events
**Day:** 4

A function works behind a REST API with Lambda proxy integration. The team puts the same function behind a new HTTP API with default settings, and every request now fails. The log shows:

```text
KeyError: 'httpMethod'
  File "app.py", line 12, in handler
    if event["httpMethod"] == "GET":
```

What is the cause?

- A. The HTTP API sends the event in a different format
- B. The HTTP API has no method configured for its `$default` stage
- C. The HTTP API invokes the function asynchronously
- D. The HTTP API removes the method when CORS isn't configured

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** By default, an HTTP API uses payload format 2.0, where the method is under `requestContext` and not at the top level. The developer can read it from there, or choose format 1.0 for the integration. The request reached the function, so its route and stage work. HTTP APIs invoke Lambda synchronously. CORS settings add response headers and don't change the event.

</details>

## Question 8

**Domain:** Development with AWS Services
**Topic:** SDK retries
**Day:** 2

A developer is writing a wrapper that retries failed AWS calls with exponential backoff.

Which failures should the wrapper retry without changing the request? (Select TWO.)

- A. `AccessDenied`
- B. `ThrottlingException`
- C. `ValidationException`
- D. An HTTP 503 response
- E. An HTTP 404 response with `ResourceNotFoundException`

<details>
<summary>Answer</summary>

**Answer:** B, D

**Explanation:** Throttling and server errors are temporary, so the same request may succeed after a wait. A denied request stays denied until a policy changes. An invalid request fails the same way each time until its parameters are corrected. A missing resource normally won't appear because the caller waited.

</details>

## Question 9

**Domain:** Development with AWS Services
**Topic:** DynamoDB capacity
**Day:** 5

A table in provisioned mode serves 120 eventually consistent reads per second. Each item is 9 KB.

How many RCUs are needed?

- A. 135
- B. 180
- C. 360
- D. 540

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Each 9 KB item rounds up to 12 KB, which is 3 units of 4 KB. That gives 3 x 120 = 360 for strongly consistent reads, and half of that, 180, for eventually consistent reads. The figure of 135 comes from not rounding up the item size. The figure of 540 comes from using units of 1 KB, which is the size of a write unit.

</details>

## Question 10

**Domain:** Troubleshooting and Optimization
**Topic:** Lambda temporary storage
**Day:** 3

A Lambda function downloads a 20 MB file to `/tmp`, processes it and finishes. It has the default ephemeral storage. The first runs succeed, but after a period of steady traffic some runs fail with this error:

```text
OSError: [Errno 28] No space left on device
```

What should the developer do?

- A. Increase the function's memory to 1,024 MB
- B. Move the download code outside the handler
- C. Store the files in a Lambda layer in place of `/tmp`
- D. Delete each file before the handler returns

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Warm invocations reuse the same environment, and files in `/tmp` stay there, so the default 512 MB fills up after enough runs. Deleting each file keeps the space free. Memory and ephemeral storage are separate settings. Code outside the handler runs once per environment, before the event is known. A function can't write to a layer while it runs.

</details>

## Question 11

**Domain:** Troubleshooting and Optimization
**Topic:** S3 storage cost
**Day:** 6

A mobile app uploads videos to S3 with multipart upload. Many uploads are abandoned when users lose their connection. The storage bill is much higher than the total size of the visible objects suggests.

What fixes this with the LEAST operational overhead?

- A. A lifecycle rule that removes incomplete multipart uploads
- B. A lifecycle rule that moves objects to S3 Standard-IA
- C. A scheduled Lambda function that lists and aborts old uploads
- D. A single `PutObject` request for each video of any size

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Parts of an unfinished upload are stored and charged for, but don't appear as objects. A lifecycle rule can remove them after a set number of days, with no code. Moving finished objects to another class doesn't touch the leftover parts. A scheduled function would work, but it is code to maintain. A single PUT is limited to 5 GB and restarts completely after a failure.

</details>

## Question 12

**Domain:** Development with AWS Services
**Topic:** Choosing an API type
**Day:** 4

A team is choosing between an API Gateway HTTP API and a REST API.

Which requirements can only the REST API meet with its built-in features? (Select TWO.)

- A. Each partner has a request quota that is tied to its API key
- B. Signed-in users send a JWT from an OpenID Connect provider
- C. Requests are passed to a Lambda function with proxy integration
- D. Request bodies are checked against a schema before Lambda runs
- E. A web page on another domain can call the API through CORS

<details>
<summary>Answer</summary>

**Answer:** A, D

**Explanation:** Usage plans with API keys and request validation are REST API features. HTTP APIs have a built-in JWT authoriser, support Lambda proxy integration, and have a simple CORS setting, so those three requirements don't rule them out.

</details>

## Question 13

**Domain:** Development with AWS Services
**Topic:** SDK timeouts
**Day:** 2

An application uses boto3 to invoke a Lambda function synchronously and needs the result. The function takes about three minutes. The application logs `ReadTimeoutError`, and the function's log shows that it started several times for one call.

What should the developer change?

- A. The function's timeout, to a value above three minutes
- B. The function's reserved concurrency, to a value of 1
- C. The SDK client's read timeout, to above three minutes
- D. The SDK client's maximum attempts, to a higher number

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The SDK client stops waiting after its own read timeout, which is 60 seconds by default in boto3, and then retries, which starts the function again. A longer read timeout lets the first call finish. The function isn't timing out, so its own setting isn't the cause. Reserved concurrency of 1 would throttle the retries, but the application still wouldn't get its result. More attempts would start the function even more often.

</details>

## Question 14

**Domain:** Troubleshooting and Optimization
**Topic:** Lambda performance
**Day:** 3

A Lambda function resizes images, which is CPU-intensive. Every run, warm or cold, looks like this:

```text
REPORT Duration: 8420.11 ms  Billed Duration: 8421 ms
Memory Size: 512 MB  Max Memory Used: 141 MB
```

The developer must shorten the run time without changing the code.

What should the developer do?

- A. Reduce the memory to 192 MB to match what is used
- B. Raise the timeout so that the function has more time
- C. Turn on provisioned concurrency for the function
- D. Increase the memory setting

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Lambda gives a function more CPU as its memory setting rises, so CPU-intensive work finishes sooner even though the memory itself isn't full. Reducing the memory would also reduce the CPU and slow the function down. A longer timeout allows a slow run but doesn't speed it up. Provisioned concurrency removes cold starts, and warm runs are just as slow here.

</details>

## Question 15

**Domain:** Testing and Deployment
**Topic:** Custom domains
**Day:** 4

An API in `ap-southeast-2` uses an edge-optimised custom domain with an ACM certificate in `us-east-1`. The team is moving to a Regional custom domain with the same name, and the API stays in `ap-southeast-2`.

What must the developer do about the certificate?

- A. Keep using the certificate in `us-east-1`
- B. Provide an ACM certificate in `ap-southeast-2`
- C. Attach the certificate to the Lambda function
- D. Import the certificate into an S3 bucket in `ap-southeast-2`

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** A Regional custom domain needs a certificate in the API's own Region. Only edge-optimised domains use `us-east-1`, so the existing certificate can't be selected. TLS for the domain ends at API Gateway, and a Lambda function has no certificate setting. S3 can store a file, but API Gateway takes the certificate from ACM.

</details>

## Question 16

**Domain:** Troubleshooting and Optimization
**Topic:** DynamoDB index capacity
**Day:** 5

Writes to a DynamoDB table in provisioned mode are being throttled. The keys are evenly spread. The metrics show:

```text
Table  orders            provisioned 500 WCU   consumed 120 WCU
Index  status-date-gsi   provisioned  50 WCU   consumed  50 WCU
```

What should the developer do?

- A. Increase the write capacity of the table
- B. Use strongly consistent reads on the index
- C. Increase the write capacity of the index
- D. Replace each `PutItem` call with a `TransactWriteItems` call

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** A global secondary index has its own capacity, and each table write that affects it must also be written to the index. When the index can't keep up, writes to the table are throttled. The table itself has plenty of unused capacity. A global secondary index doesn't support strongly consistent reads, and reads aren't the problem. Transactional writes use twice as much write capacity.

</details>

## Question 17

**Domain:** Security
**Topic:** Presigned uploads
**Day:** 7

A notes function returns a presigned URL for `put_object`. The function finishes without errors, but every upload with the URL gets `AccessDenied` from S3, even seconds after the URL is created.

What should the developer do?

- A. Allow the function's role `s3:PutObject` on the upload prefix
- B. Give each user an IAM user with `s3:PutObject` permission
- C. Set a longer expiry time when the URL is generated
- D. Add `s3.amazonaws.com` to the function's resource-based policy

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** A presigned URL has the permissions of the identity that signed it, here the function's role. Creating the URL makes no call to S3, so the missing permission shows up only when the client uploads. Users don't need AWS identities, which is the point of the URL. The URL fails immediately, so expiry isn't the cause. The function's resource-based policy controls who can invoke it.

</details>

## Question 18

**Domain:** Development with AWS Services
**Topic:** S3 consistency
**Day:** 6

A function replaces a settings file in Amazon S3 and then reads it back to check it:

```python
s3.put_object(Bucket=BUCKET, Key="settings.json", Body=data)
time.sleep(5)      # wait until S3 shows the new version
saved = s3.get_object(Bucket=BUCKET, Key="settings.json")["Body"].read()
```

The wait makes each run slower. No other process writes this object. What should the developer do?

- A. Replace the wait with a loop that repeats the read with exponential backoff
- B. Turn on versioning for the bucket, and keep a shorter wait
- C. Remove the wait, and pass `ConsistentRead=True` to `get_object`
- D. Remove the wait, because the read already returns the new content

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** S3 has strong read-after-write consistency, for new objects and for overwrites, so a read after a successful write returns the new content. A loop with backoff solves a problem that doesn't exist. Versioning keeps older copies and doesn't affect how soon a write is visible. `ConsistentRead` is a parameter of DynamoDB reads, and `get_object` doesn't accept it.

</details>

## Question 19

**Domain:** Troubleshooting and Optimization
**Topic:** CORS
**Day:** 4

A web page on another domain calls a REST API that uses Lambda proxy integration. Successful calls work. When the input is invalid, the browser shows a CORS error instead of the 400 message:

```python
if not valid(event):
    return {"statusCode": 400, "body": json.dumps({"error": "bad input"})}
return {"statusCode": 200,
        "headers": {"Access-Control-Allow-Origin": "https://app.example.com"},
        "body": json.dumps(result)}
```

What should the developer do?

- A. Return a 200 status code for invalid input as well
- B. Add the CORS header to the 400 response
- C. Add an `OPTIONS` method, because preflight requests are failing
- D. Convert the error body from a string to a JSON object

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** With proxy integration, the function must return the CORS header on every response, and the error branch leaves it out, so the browser hides the response from the page. Returning 200 without the header would be blocked too, and would hide the failure. Successful calls show that preflight already works. The body must be a string, so an object would cause a 502.

</details>

## Question 20

**Domain:** Troubleshooting and Optimization
**Topic:** DynamoDB TTL
**Day:** 5

TTL is turned on for the `expiresAt` attribute of a sessions table. Weeks later, no expired session has been deleted. The code sets the attribute like this:

```python
expires_at = int(time.time() * 1000) + 3600 * 1000
table.put_item(Item={"sessionId": sid, "expiresAt": expires_at})
```

What is the cause?

- A. The value is in milliseconds, but TTL expects seconds
- B. The value is a number, but TTL expects an ISO 8601 string
- C. TTL deletes items only when the table has a stream
- D. TTL needs spare write capacity to delete the items

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** TTL reads the number as a Unix time in seconds, so a value in milliseconds is a date thousands of years away. The attribute must be a number, not a date string. Streams can record TTL deletions but aren't needed for them. TTL deletions don't use the table's write capacity.

</details>

## Question 21

**Domain:** Security
**Topic:** S3 event notifications
**Day:** 7

A developer adds an S3 event notification that sends object-created events to an SQS standard queue. S3 refuses to save it and reports that it can't validate the destination. The bucket and queue are in the same account and Region.

What should the developer do?

- A. Allow `sqs:SendMessage` in the role of the Lambda function that reads the queue
- B. Allow `sqs:ReceiveMessage` in the bucket policy for the queue's ARN
- C. Allow S3 to send messages in the queue's access policy
- D. Replace the queue with a FIFO queue that has the same name

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** S3 itself sends the message, so the queue's access policy must allow the S3 service to do so, ideally limited to the bucket's ARN and the account. The consumer's role covers reading from the queue, not what S3 may do. A bucket policy controls access to the bucket. S3 event notifications don't support FIFO queues as a direct destination.

</details>

## Question 22

**Domain:** Development with AWS Services
**Topic:** SQS visibility timeout
**Day:** 6

Workers take jobs from an SQS queue. A job can take from 1 minute to 3 hours, and nobody knows in advance. If a worker crashes, another worker must pick up its job within about 5 minutes. No job may be started twice while its worker is healthy.

What should the developer do?

- A. Set the queue's visibility timeout to 3 hours, and leave the workers unchanged
- B. Use a 5-minute visibility timeout, and have workers extend it while they work
- C. Use a 5-minute visibility timeout, and have workers delete each message on receipt
- D. Set the queue's delivery delay to 5 minutes, and use long polling in the workers

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** A healthy worker keeps calling `ChangeMessageVisibility` before the timeout ends, so its message stays hidden, and a crashed worker stops calling it, so the message returns within 5 minutes. A timeout of 3 hours would delay recovery after a crash by up to 3 hours. Deleting a message on receipt loses the job if the worker crashes. A delivery delay only postpones the first delivery.

</details>

## Question 23

**Domain:** Development with AWS Services
**Topic:** Long-running requests
**Day:** 4

A `POST /reports` method on a REST API invokes a Lambda function that takes about four minutes. Clients receive 504, although the function's logs show that each report is completed.

Which change should the developer make?

- A. Raise the function's timeout to ten minutes
- B. Turn on API caching for the `POST` method
- C. Replace the REST API with an HTTP API
- D. Return 202 with a job ID and create the report asynchronously

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** The integration times out long before the report is ready, so the API should accept the job, answer at once and let the client check the result later. The function already finishes, so a longer function timeout changes nothing. Caching can't help a response that never arrives. An HTTP API allows at most 30 seconds, which is still too short.

</details>

## Question 24

**Domain:** Development with AWS Services
**Topic:** DynamoDB key conditions
**Day:** 5

A table has the partition key `userId` and the sort key `noteId`, with values such as `2026-12-29T01:15:00Z#7f3a`. A page must show one user's notes from December 2026, newest first, using the least read capacity.

Which approach should the developer use?

- A. `Query` with `begins_with(noteId, "2026-12")` as a key condition and `ScanIndexForward` set to false
- B. `Query` on `userId` only, then discard other months and sort the notes in the application
- C. `Scan` with a filter expression on `userId` and `noteId`, and `ScanIndexForward` set to false
- D. `GetItem` with `userId` and a `noteId` of `2026-12`, repeated until no more items are returned

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The sort key starts with the date, so a key condition reads only that month's notes, and turning off forward order returns the newest first. Querying the user alone reads and charges for every month. A scan reads the whole table before filtering, and has no sort direction. `GetItem` needs the complete primary key and returns one item.

</details>

## Question 25

**Domain:** Troubleshooting and Optimization
**Topic:** EventBridge delivery
**Day:** 6

An EventBridge rule sends events to an API with default retry settings. The API was offline for two days. After it came back, the events from the first day never arrived. The team must be able to keep events that can't be delivered in future.

What should the developer do?

- A. Set the rule's retry period to 7 days, which covers longer outages
- B. Set the rule's retry attempts to 1,000, and keep the default retry period
- C. Add a standard SQS queue as a dead-letter queue for the target
- D. Add a FIFO queue as a dead-letter queue, so that the order is kept

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** By default, EventBridge retries for up to 24 hours and 185 attempts, and then drops the event unless the target has a dead-letter queue. The retry period can't be longer than 24 hours, so an outage of two days can't be covered by retries. More attempts would still end after 24 hours. The dead-letter queue must be a standard queue, so a FIFO queue isn't accepted.

</details>

## Question 26

**Domain:** Troubleshooting and Optimization
**Topic:** SQS error handling
**Day:** 7

A Lambda function reads from an SQS queue that has a dead-letter queue. The event source mapping has `ReportBatchItemFailures` turned on. The log shows errors, but the failed messages are never retried and never reach the dead-letter queue:

```python
def handler(event, context):
    for message in event["Records"]:
        try:
            process(message["body"])
        except Exception as error:
            print("ERROR", message["messageId"], error)
```

What is the cause?

- A. The queue's `maxReceiveCount` is higher than the batch size
- B. The function reports success, so Lambda deletes every message
- C. The function's role is missing the `sqs:DeleteMessage` permission
- D. The dead-letter queue must be attached to the function instead

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The code catches each error and returns nothing, which Lambda treats as complete success, so it deletes the whole batch. The function must return the IDs of the failed messages in `batchItemFailures`. The receive count matters only for messages that return to the queue, and these don't. A missing delete permission would make messages come back, not disappear. For SQS, the dead-letter queue belongs on the source queue.

</details>

## Question 27

**Domain:** Development with AWS Services
**Topic:** DynamoDB indexes
**Day:** 5

An existing table has the partition key `customerId` and the sort key `orderId`. A new feature must query one customer's orders by a range of `amount`. The results must include every write that has already succeeded.

What should the developer do?

- A. Add a local secondary index on `amount` to the existing table
- B. Add a global secondary index on `amount`, and set `ConsistentRead` to true
- C. Add a global secondary index that projects all of the table's attributes
- D. Create a new table with a local secondary index on `amount`, and move the data

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Only a local secondary index supports strongly consistent reads, and it can be created only together with its table, so the data has to move to a new table. That is also why the index can't be added to the existing one. A global secondary index is updated asynchronously and rejects a strongly consistent read. Projecting more attributes to it doesn't change its consistency.

</details>

## Question 28

**Domain:** Development with AWS Services
**Topic:** Lambda execution environments
**Day:** 3

A Lambda function counts requests in a global variable. Under load, callers see different totals, and the count sometimes returns to zero.

```python
count = 0

def handler(event, context):
    global count
    count += 1
    return {"total": count}
```

Which change gives a correct running total?

- A. Update a counter item in DynamoDB
- B. Save the count to a file in `/tmp`
- C. Save the count in a Lambda layer
- D. Set reserved concurrency to 1 for the function

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Each execution environment has its own copy of the variable, and environments are removed at any time, so shared state must live outside the function. An atomic update in DynamoDB is shared by all of them. Files in `/tmp` also belong to one environment. A layer is read-only at run time. A single environment at a time would stop the different totals, but the count would still be lost when that environment is replaced.

</details>

## Question 29

**Domain:** Development with AWS Services
**Topic:** Idempotent updates
**Day:** 5

A consumer reads page-view messages from an SQS standard queue and runs an `UpdateItem` with `ADD views :one`. Some views are counted twice. Each message has a unique `viewId`, and every view must be counted exactly once, even if its message is delivered again.

Which change meets the requirement?

- A. Use `SET views = views + :one` in place of the `ADD` expression
- B. Add the condition `attribute_exists(pageId)` to the update
- C. In one transaction, put the `viewId` if it doesn't exist and add to the count
- D. Set the queue's visibility timeout to 12 hours and keep the update as it is

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** If the view was already recorded, the condition fails and the whole transaction is cancelled, so the count doesn't change again. The `SET` form also adds one on every run. Checking that the page exists passes for every duplicate. A long visibility timeout prevents some repeats, but a standard queue can still deliver a message more than once.

</details>

## Question 30

**Domain:** Troubleshooting and Optimization
**Topic:** Failure recovery
**Day:** 7

In a notes application, S3 sends upload events to an SQS queue, and an attachment function sets each note's status to `READY`. Since yesterday, uploads succeed but notes stay at `PENDING`, and the dead-letter queue is filling. The function's log shows:

```text
AccessDeniedException: not authorized to perform: dynamodb:UpdateItem
on resource: table/dva-notes
```

Which steps fix the fault and complete the affected notes? (Select TWO.)

- A. Allow `dynamodb:UpdateItem` in the role of the function that creates upload URLs
- B. Allow `dynamodb:UpdateItem` on the table in the attachment function's role
- C. Increase `maxReceiveCount` on the source queue to 10
- D. Turn on strongly consistent reads for the notes table
- E. Start a redrive from the dead-letter queue to the source queue

<details>
<summary>Answer</summary>

**Answer:** B, E

**Explanation:** The attachment function makes the call, so its own role needs the permission. The failed messages are waiting in the dead-letter queue, and a redrive sends them back to be processed. The notes function has a separate role and doesn't make this update. More attempts would fail in the same way and wouldn't bring back messages that have already moved. Read consistency has nothing to do with a denied write.

</details>
