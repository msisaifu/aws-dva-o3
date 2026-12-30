# Day 6: S3 and event-driven integration

## Question 1

**Domain:** Development with AWS Services
**Topic:** Storage classes
**Day:** 6

An application creates preview copies of films, about 200 MB each, and keeps them in Amazon S3 for a year. Each preview is read about once in two months, must be available immediately, and can be created again from the original if it is lost.

Which storage class has the LOWEST cost for the previews?

- A. S3 Standard
- B. S3 Standard-IA
- C. S3 Glacier Deep Archive
- D. S3 One Zone-IA

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** One Zone-IA costs less than Standard-IA because it keeps the data in one Availability Zone, which is acceptable for data that can be created again. S3 Standard is priced for frequent access. Standard-IA pays for extra resilience that isn't needed here. Deep Archive takes hours to retrieve an object.

</details>

## Question 2

**Domain:** Development with AWS Services
**Topic:** Object metadata
**Day:** 6

Thousands of objects in a bucket were uploaded with the user metadata `x-amz-meta-team: alpha`. The team has a new name, and the metadata must be updated. The content doesn't change.

What should the developer do for each object?

- A. Add a lifecycle rule that rewrites the metadata
- B. Copy the object over itself with the new metadata
- C. Enable versioning and edit the current version
- D. Rename the object so that the metadata is refreshed

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** User metadata is set when an object is written, so changing it means copying the object, which can be done in place with new metadata. Lifecycle rules move or expire objects and don't edit metadata. Versioning keeps older copies, but a stored version can't be edited. S3 has no rename that refreshes metadata.

</details>

## Question 3

**Domain:** Troubleshooting and Optimization
**Topic:** Cost alerts
**Day:** 1

A developer uses a personal training account for labs and wants an email when the month's charges pass a small limit. The solution must have the LEAST operational overhead.

What should the developer use?

- A. A Lambda function that reads the bill every day
- B. A daily reminder to open the billing console
- C. An AWS Budgets alert with a monthly limit
- D. An IAM policy that denies all paid services

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** AWS Budgets is a managed feature that compares spending with a limit and sends an alert by email. A Lambda function would do the same with code to write and look after. A reminder depends on someone checking. An IAM policy can block actions, but it doesn't track spending or send an email.

</details>

## Question 4

**Domain:** Troubleshooting and Optimization
**Topic:** Delete markers
**Day:** 6

In a bucket with versioning enabled, a user deleted `plans/2026.pdf` with a simple delete request. A `GET` for the object now returns a 404. The team wants the file back.

What should the developer do?

- A. Delete the delete marker for the object
- B. Suspend versioning so that the older version is shown
- C. Upload an empty object with the same key
- D. Restore the object from S3 Glacier storage

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** A simple delete adds a delete marker and keeps the older versions, so removing the marker makes the latest version current again. Suspending versioning affects later writes and leaves the marker in place. An empty upload would become the current version. The object was never moved to a Glacier storage class.

</details>

## Question 5

**Domain:** Development with AWS Services
**Topic:** Destinations
**Day:** 3

An application invokes a Lambda function with the `Event` invocation type. When the function succeeds, its result must go to an SQS queue. The function's code can't be changed.

What should the developer configure?

- A. An on-success destination on the function
- B. A dead-letter queue on the function
- C. An event source mapping from the queue
- D. The `RequestResponse` invocation type for the call

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** For asynchronous invocations, an on-success destination sends a record with the result to a target such as SQS, with no code. A dead-letter queue receives only events that failed. An event source mapping works in the other direction, from a queue to a function. With `RequestResponse`, the caller waits for the result and nothing goes to a queue.

</details>

## Question 6

**Domain:** Security
**Topic:** Choosing encryption
**Day:** 6

A company stores contracts in Amazon S3. Auditors need a record of each use of the encryption key, and the security team must control who can use the key with a key policy. The team doesn't want to handle key material.

Which encryption option should the developer choose?

- A. SSE-S3 with a bucket policy that limits access
- B. SSE-C with a key that the application sends
- C. SSE-KMS with a customer managed key
- D. SSE-S3 with versioning turned on for the bucket

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** With SSE-KMS and a customer managed key, the team controls the key policy, and AWS CloudTrail records the use of the key. SSE-S3 is managed entirely by S3, so it has no key policy to set, whatever the bucket policy or versioning says. With SSE-C, the application must hold the key and send it with each request.

</details>

## Question 7

**Domain:** Troubleshooting and Optimization
**Topic:** Stopping a function
**Day:** 3

A Lambda function has a bug that sends the same email to customers again and again. Several services invoke it, and a fix will take an hour. The developer must stop new runs immediately and keep the function's configuration.

What is the FASTEST action?

- A. Set the function's timeout to 1 second
- B. Set the function's reserved concurrency to 0
- C. Set the function's provisioned concurrency to 0
- D. Delete the function and create it again later

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Reserved concurrency caps how many copies of a function can run, so a value of 0 stops every new run and is easy to reverse. A 1-second timeout still lets the function start and possibly send emails. Provisioned concurrency only keeps environments ready, and without it the function still runs on demand. Deleting the function loses its configuration.

</details>

## Question 8

**Domain:** Development with AWS Services
**Topic:** Large messages
**Day:** 6

A service sends print jobs through Amazon SQS. Most messages are small, but new jobs include images of 5 MB, and the `SendMessage` calls for them fail.

What should the developer do?

- A. Send the image in several messages in one batch
- B. Set the queue's maximum message size to 10 MB
- C. Change the queue to FIFO so that parts stay in order
- D. Store the image in Amazon S3 and send its location

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** An SQS message can be up to 1 MiB, so the usual pattern is to keep the payload in S3 and send only a reference to it. A batch has a total size limit as well, and the consumer would have to rebuild the image. The queue's maximum size setting can't go above the service limit. FIFO queues have the same message size limit.

</details>

## Question 9

**Domain:** Troubleshooting and Optimization
**Topic:** Processed messages in the DLQ
**Day:** 6

A worker processes every message successfully, but the same messages come back and later appear in the dead-letter queue. The worker finishes each message in about 2 seconds, and the queue has the default visibility timeout:

```python
response = sqs.receive_message(QueueUrl=URL, MaxNumberOfMessages=10, WaitTimeSeconds=20)
for message in response.get("Messages", []):
    process(message["Body"])
```

What should the developer change?

- A. Set `WaitTimeSeconds` to 0 so that messages are received once
- B. Call `delete_message` after each message is processed
- C. Raise the queue's `maxReceiveCount` to a much larger value
- D. Raise the queue's visibility timeout to 12 hours

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** SQS doesn't remove a message when it is received, so the worker must call `delete_message`, or the message becomes visible again and its receive count grows. Setting `WaitTimeSeconds` to 0 only turns off long polling. A higher `maxReceiveCount` or a 12-hour timeout delays the move to the DLQ, but the messages still come back.

</details>

## Question 10

**Domain:** Development with AWS Services
**Topic:** EventBridge patterns
**Day:** 6

An EventBridge rule has this pattern:

```json
{
  "source": ["com.example.orders"],
  "detail-type": ["OrderPlaced", "OrderChanged"],
  "detail": { "country": ["AU", "NZ"] }
}
```

All of these events have the source `com.example.orders`. Which one matches the rule?

- A. `OrderPlaced`, with `country` set to `US` and `total` set to 90
- B. `OrderCancelled`, with `country` set to `AU` and no `total`
- C. `OrderPlaced`, with `total` set to 40 and no `country`
- D. `OrderChanged`, with `country` set to `NZ` and `total` set to 15

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Values in one list are alternatives, and every field in the pattern must match, so an `OrderChanged` event from `NZ` qualifies. Fields that the pattern doesn't mention, such as `total`, are ignored. An event from `US` fails on the country, and `OrderCancelled` isn't in the list of types. An event without `country` fails because the pattern requires it.

</details>

## Question 11

**Domain:** Troubleshooting and Optimization
**Topic:** Request body
**Day:** 4

This function handles `POST /notes` behind a REST API with a Lambda proxy integration. Clients send valid JSON, but every request ends with `TypeError: string indices must be integers`:

```python
def handler(event, context):
    title = event["body"]["title"]
    return respond(201, {"title": title})
```

What should the developer change?

- A. Parse the body with `json.loads(event["body"])` first
- B. Read the title from `event["queryStringParameters"]`
- C. Ask clients to send the title in a request header
- D. Add a mapping template to the proxy integration

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** With a proxy integration, the body arrives as a raw string, so it has to be parsed with `json.loads` before a field can be read. The title isn't in `queryStringParameters`, because the clients send it in the body. Moving it to a header changes every client for no benefit. A proxy integration doesn't use mapping templates to reshape the request.

</details>

## Question 12

**Domain:** Development with AWS Services
**Topic:** Raw message delivery
**Day:** 6

An SQS queue is subscribed to an SNS topic. The consumer expects the publisher's JSON, but it receives this in the message body:

```json
{
  "Type": "Notification",
  "TopicArn": "arn:aws:sns:ap-southeast-2:111122223333:orders",
  "Message": "{\"orderId\": 17}"
}
```

The consumer's code can't be changed. What should the developer do?

- A. Turn on content-based deduplication for the queue
- B. Set the filter policy scope to the message body
- C. Turn on raw message delivery for the subscription
- D. Replace the standard queue with a FIFO queue

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** By default, SNS wraps the message in its own JSON, and raw message delivery removes the wrapper, so the queue receives exactly what was published. Deduplication is for repeated messages in FIFO queues. A filter policy decides which messages are delivered and doesn't change their format. Another type of queue would still receive the wrapper.

</details>

## Question 13

**Domain:** Testing and Deployment
**Topic:** Archive and replay
**Day:** 6

A new consumer of a custom EventBridge bus had a bug for three days and handled the events wrongly. The bug is now fixed. The team wants a design that lets it send past events to the consumer again, without asking the publishers to resend them.

What should the team set up for the future?

- A. A dead-letter queue on the rule, with redrive when it is needed
- B. A longer retry period of 24 hours on the rule's target
- C. An archive on the event bus, with replay when it is needed
- D. A second rule with the same pattern and the same target

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** An archive stores events from the bus, and a replay sends them again for a chosen time range. A dead-letter queue holds only events that couldn't be delivered, and these were delivered and then handled wrongly. Retries also apply only to failed deliveries. A second rule would deliver each new event twice and store nothing.

</details>

## Question 14

**Domain:** Troubleshooting and Optimization
**Topic:** Presigned uploads
**Day:** 6

A web page must upload a file directly to Amazon S3 with an HTTP `PUT` request. The server creates the URL like this, and S3 rejects the upload with a 403 and `SignatureDoesNotMatch`:

```python
url = s3.generate_presigned_url(
    "get_object",
    Params={"Bucket": BUCKET, "Key": key},
    ExpiresIn=600,
)
```

What should the developer change?

- A. Increase `ExpiresIn` so that the upload has time to finish
- B. Create the URL with `"put_object"` in place of `"get_object"`
- C. Give the web page's users an IAM policy for the bucket
- D. Turn on multipart upload in the bucket's settings

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** A presigned URL is valid only for the operation that was signed, so a URL for `get_object` can't be used for an upload. Signing `put_object` allows it, if the signer has permission. An expired URL gives a different error, so changing `ExpiresIn` doesn't help. The users don't need AWS credentials, and multipart upload is chosen by the client, not set on the bucket.

</details>

## Question 15

**Domain:** Development with AWS Services
**Topic:** Atomic counters
**Day:** 5

A news site counts article views in a DynamoDB item. Thousands of readers can open the same article at once. An occasional double count after a retry is acceptable, and the solution must use as few requests as possible.

What should the developer do?

- A. Send an `UpdateItem` request with `ADD viewCount :one`
- B. Read the item, add one in the code, and save it with `PutItem`
- C. Use a `version` attribute and retry each failed condition
- D. Send a `TransactWriteItems` request for each view

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** An `ADD` in `UpdateItem` is atomic, so simultaneous views are all counted with one request each. Reading and then calling `PutItem` loses counts when two readers overlap. Checking a `version` is safe, but it adds reads and many retries on a busy item. `TransactWriteItems` costs twice as much write capacity and gives no benefit for a single change.

</details>

## Question 16

**Domain:** Troubleshooting and Optimization
**Topic:** Storage growth
**Day:** 6

A versioned bucket holds about 1 TB of current objects, but the bill shows 9 TB. A nightly job overwrites most objects with large multipart uploads, and some of its runs are interrupted. Old versions aren't needed after 7 days.

Which lifecycle rules should the developer add? (Select TWO.)

- A. Transition the current objects to S3 Glacier Deep Archive
- B. Expire noncurrent versions 7 days after they are replaced
- C. Expire the current versions of all objects after 7 days
- D. Abort incomplete multipart uploads after a few days
- E. Transition the current objects to S3 Intelligent-Tiering

<details>
<summary>Answer</summary>

**Answer:** B, D

**Explanation:** Each overwrite keeps the old copy as a noncurrent version, and interrupted uploads leave parts that are billed until they are removed. These two rules clean up both. Moving the current objects to Deep Archive or Intelligent-Tiering affects only the 1 TB that is in use. Expiring current versions would remove live data.

</details>

## Question 17

**Domain:** Security
**Topic:** Environment reuse
**Day:** 3

Customers of an online shop sometimes see items that another customer added. The Lambda function contains this code:

```python
basket = []

def handler(event, context):
    basket.append(event["item"])
    return {"customer": event["customerId"], "basket": basket}
```

What is the cause?

- A. The function's execution role can read every customer's data
- B. The function is invoked asynchronously, so its events are mixed
- C. The function's reserved concurrency is too low for the traffic
- D. Warm invocations share the list that was created outside the handler

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Code outside the handler runs once for each environment, so later requests in the same environment see what earlier ones added to `basket`. Customer data belongs inside the handler or in a data store such as DynamoDB. The execution role controls access to AWS services, not to variables. The invocation type and the concurrency limit don't mix data between requests.

</details>

## Question 18

**Domain:** Troubleshooting and Optimization
**Topic:** SNS filter policies
**Day:** 6

A subscription has this filter policy, but its queue receives no messages:

```json
{ "country": ["AU"] }
```

The publisher sends this message body, with no message attributes:

```json
{ "orderId": 17, "country": "AU" }
```

The publisher can't be changed. What should the developer do?

- A. Set the filter policy scope to the message body
- B. Turn on raw message delivery for the subscription
- C. Move the filter policy from the subscription to the topic
- D. Increase the queue's message retention to 14 days

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** A filter policy checks message attributes by default, and these messages have none, so nothing matches. Changing the scope to the message body makes SNS look at `country` in the JSON. Raw message delivery changes the format of delivered messages, not the filtering, and filter policies belong to subscriptions, not topics. Retention affects only messages that reach the queue.

</details>

## Question 19

**Domain:** Development with AWS Services
**Topic:** Serialisation
**Day:** 2

A developer sends an order to an SQS queue, and the call fails before it leaves the machine:

```text
sqs.send_message(QueueUrl=url, MessageBody={"orderId": 17})
ParamValidationError: Invalid type for parameter MessageBody,
value: {'orderId': 17}, type: <class 'dict'>, valid types: <class 'str'>
```

What should the developer change?

- A. Send the order with `send_message_batch` in place of `send_message`
- B. Allow `sqs:SendMessage` in the policy of the caller's identity
- C. Turn off parameter validation in the queue's settings
- D. Convert the order to text with `json.dumps` before sending it

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** A message body must be a string, so the code has to serialise the dictionary with `json.dumps`, and the consumer parses it again. The body in `send_message_batch` must be a string too. The check happens in the SDK before the request is sent, so `sqs:SendMessage` isn't involved yet. The queue has no such setting.

</details>

## Question 20

**Domain:** Development with AWS Services
**Topic:** FIFO deduplication
**Day:** 6

A producer sends a payment message to a FIFO queue with the deduplication ID `pay-88`. The response is lost, so 3 minutes later the producer sends the same message again with the same ID. By then, a consumer has already processed and deleted the first one.

What happens to the second message?

- A. It is delivered, because the first message was deleted
- B. It is accepted, but it isn't delivered to a consumer
- C. It is rejected with an error that the producer must handle
- D. It is moved to the dead-letter queue as a duplicate

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** A FIFO queue remembers each deduplication ID for 5 minutes, even if the message has been deleted. A repeat within that time is accepted successfully but isn't delivered. The producer therefore gets a normal response, not an error. A dead-letter queue receives messages that were received too many times, not duplicates.

</details>

## Question 21

**Domain:** Troubleshooting and Optimization
**Topic:** Bucket CORS
**Day:** 6

A page at `https://app.example.com` uploads files with a valid presigned `PUT` URL. The upload works with `curl`, but the browser blocks it. The bucket has this CORS configuration:

```json
[
  {
    "AllowedOrigins": ["https://app.example.com"],
    "AllowedMethods": ["GET"],
    "AllowedHeaders": ["*"]
  }
]
```

What should the developer change?

- A. Set `AllowedOrigins` to `*` so that all websites can upload
- B. Add a bucket policy that allows `s3:PutObject` to everyone
- C. Add `PUT` to `AllowedMethods` in the CORS configuration
- D. Sign the URL again with a longer expiry for browser users

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The browser asks S3 whether this origin may use `PUT`, and the configuration allows only `GET`. The origin is already listed correctly, so opening `AllowedOrigins` wouldn't help. The presigned URL already carries permission, as `curl` shows, so a public `s3:PutObject` policy would only be a risk. The URL is valid, so its expiry isn't the problem.

</details>

## Question 22

**Domain:** Development with AWS Services
**Topic:** S3 events to a FIFO queue
**Day:** 6

Uploads to an S3 bucket must be placed on an existing SQS FIFO queue. The S3 console doesn't accept the queue as an event notification destination. The solution must have the LEAST custom code.

What should the developer do?

- A. Send the bucket's events to a Lambda function that writes to the queue
- B. Send the bucket's events to a standard SNS topic and subscribe the queue
- C. Add a queue policy that allows S3 to send messages to the FIFO queue
- D. Send the bucket's events to EventBridge, and target the queue from a rule

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** S3 can't notify a FIFO queue directly, but EventBridge can receive the bucket's events and a rule can send them to the queue without code. A Lambda function would work, but it is code to write and look after. A standard SNS topic can't deliver to a FIFO queue. A queue policy grants permission, but it doesn't make FIFO queues a supported destination.

</details>

## Question 23

**Domain:** Testing and Deployment
**Topic:** Custom domains and Regions
**Day:** 4

A team tests a Regional REST API in `ap-southeast-2` with the custom domain `test.example.com`. It is now deploying the same API to `eu-west-1`, with the domain `eu.example.com`, and both endpoints stay Regional.

Where must the ACM certificate for `eu.example.com` be?

- A. In `us-east-1`, as for all API Gateway custom domains
- B. In `eu-west-1`, the same Region as the new API
- C. In `ap-southeast-2`, next to the first API's certificate
- D. In any Region, because ACM certificates are global

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** For a Regional endpoint, the certificate must be in the API's own Region, which is `eu-west-1` here. The `us-east-1` rule applies to edge-optimised endpoints. The certificate in `ap-southeast-2` serves the API in that Region only. ACM certificates belong to a Region and aren't global.

</details>

## Question 24

**Domain:** Development with AWS Services
**Topic:** Consuming S3 events
**Day:** 6

A Lambda function receives S3 event notifications and updates a balance in a database for each uploaded file.

Which behaviours must the function be able to handle? (Select TWO.)

- A. An event can arrive before the object can be read
- B. An event for one upload can arrive more than once
- C. An event is lost if the function is busy for a second
- D. Events can arrive in a different order from the uploads
- E. An event contains the full content of the object

<details>
<summary>Answer</summary>

**Answer:** B, D

**Explanation:** S3 delivers event notifications at least once and doesn't guarantee their order, so the function needs to be idempotent and can't rely on sequence. S3 has strong read-after-write consistency, so a new object can be read at once. The function is invoked asynchronously, and Lambda queues and retries events when it is busy. An event holds details such as the key and size, not the content.

</details>

## Question 25

**Domain:** Troubleshooting and Optimization
**Topic:** Retrying the right errors
**Day:** 2

A developer reviews this code, which makes failed calls slow:

```python
for attempt in range(6):
    try:
        return client.put_item(TableName="orders", Item=item)
    except ClientError:
        time.sleep(random.uniform(0, 2 ** attempt))
```

The logs show that most failures are a `ValidationException`.

What should the developer change?

- A. Remove the random part so that each wait is shorter
- B. Retry up to 20 times so that every call succeeds in the end
- C. Retry only throttling and server errors, and raise the rest
- D. Replace the exponential wait with a fixed wait of one second

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** A `ValidationException` means that the request itself is wrong, so sending it again fails in the same way, and the code should raise it at once. Backoff is for errors that may pass, such as throttling and 5xx errors. Removing the jitter makes clients retry together. More attempts only waste time, and a fixed wait still repeats a request that can't succeed.

</details>

## Question 26

**Domain:** Troubleshooting and Optimization
**Topic:** DLQ retention
**Day:** 6

A standard queue and its dead-letter queue both keep messages for 4 days. A message waits 3 days in the source queue, fails, and then moves to the DLQ.

How long can the team investigate the message before SQS deletes it?

- A. About 1 day
- B. About 3 days
- C. About 4 days
- D. About 7 days

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** In a standard queue, a message keeps its original timestamp when it moves to the DLQ, so 3 of its 4 days are already used. That is why the DLQ should have a longer retention, such as 14 days. A result of 4 days assumes that the clock starts again, and 7 days adds the waiting time to a fresh 4 days. The figure of 3 days is the time already spent.

</details>

## Question 27

**Domain:** Development with AWS Services
**Topic:** EventBridge rule targets
**Day:** 6

An EventBridge rule already sends `InvoiceCreated` events to five targets. A sixth team wants the same events in its own SQS queue. The publisher and the existing consumers must not change.

What should the developer do?

- A. Create a second rule with the same pattern for the new queue
- B. Add the sixth queue to the existing rule as another target
- C. Let the sixth team read messages from another team's queue
- D. Publish each event twice, with a different source each time

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** A rule can have up to 5 targets, but several rules can match the same event, so a second rule delivers a copy to the new queue. Adding a sixth target to the existing rule goes over the limit. Two teams reading one queue would share its messages, so each would miss some. Publishing twice changes the publisher.

</details>

## Question 28

**Domain:** Troubleshooting and Optimization
**Topic:** Streams and TTL
**Day:** 5

A stopped consumer of a DynamoDB stream is started again after 30 hours. The stream should have contained items that TTL deleted, so that they could be archived to Amazon S3. Part of the archive is missing.

What is the MOST likely cause?

- A. The stream keeps its records for no more than 24 hours
- B. Items that are deleted by TTL never appear in a stream
- C. The stream contains only items that were newly created
- D. The table had no spare read capacity for the stream

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** A stream keeps records for 24 hours, so changes from the first 6 hours of the outage were gone when the consumer restarted. TTL deletions do appear in the stream, which is why this archive pattern works. Streams record updates and deletions as well as new items. Reading a stream doesn't use the table's read capacity.

</details>

## Question 29

**Domain:** Security
**Topic:** Limiting a presigned URL
**Day:** 6

A Lambda function creates presigned download URLs and sends them by email. The security team wants to reduce the damage if an email is forwarded to the wrong person.

Which changes help? (Select TWO.)

- A. Shorten the expiry time of each URL to a few minutes
- B. Mark each URL as single use when it is created
- C. Encrypt the objects with SSE-S3 before they are shared
- D. Require the recipient to have an IAM user in the account
- E. Limit the signing role to `s3:GetObject` on the shared prefix

<details>
<summary>Answer</summary>

**Answer:** A, E

**Explanation:** Anyone who has a presigned URL can use it until it expires, so a short expiry limits the exposure. The URL has the signer's permissions, so a role with only `s3:GetObject` on one prefix can never create a link to anything else. A URL can be used many times and has no single-use setting, and it works without an IAM user, so neither can be required. S3 decrypts SSE-S3 objects for any authorised request, including this one.

</details>

## Question 30

**Domain:** Development with AWS Services
**Topic:** Variable processing times
**Day:** 6

A worker takes jobs from an SQS queue. Most jobs finish in 1 minute, but some take up to 2 hours. If a worker crashes, its job must be picked up again within about 5 minutes. A job that is still running must not be given to another worker.

What should the developer do?

- A. Set the queue's visibility timeout to 2 hours for all of the jobs
- B. Set the visibility timeout to 5 minutes, and delete each message on receipt
- C. Set the visibility timeout to 5 minutes, and extend it while a job runs
- D. Set the queue's delivery delay to 5 minutes, and keep the default timeout

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** A worker can call `ChangeMessageVisibility` regularly to keep its message hidden, and if it crashes the calls stop and the message returns within 5 minutes. A timeout of 2 hours protects long jobs, but a crashed job could wait for up to 2 hours. Deleting on receipt means that a crashed job is lost. A delivery delay only postpones the first delivery, and the default of 30 seconds is too short for these jobs.

</details>
