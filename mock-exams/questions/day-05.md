# Day 5: DynamoDB

## Question 1

**Domain:** Development with AWS Services
**Topic:** Item size
**Day:** 5

An application saves a customer's profile and a scanned document in one DynamoDB item. Documents are between 1 MB and 3 MB, and the writes are rejected.

What should the developer do?

- A. Split the profile and the document into two attributes of the same item
- B. Change the table from provisioned to on-demand capacity mode
- C. Store the document in Amazon S3 and its object key in the item
- D. Write the item with `TransactWriteItems` instead of `PutItem`

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** A DynamoDB item can be at most 400 KB, so large files belong in S3, with the object key kept in the item. The limit covers the whole item, so using more attributes doesn't help. Capacity mode affects throughput, not item size. A transaction has the same limit for each item.

</details>

## Question 2

**Domain:** Development with AWS Services
**Topic:** Reading one item
**Day:** 5

A table called `sessions` has the partition key `userId` and the sort key `sessionId`. A function knows both values and needs that one session.

Which operation is the MOST efficient choice?

- A. `GetItem` with both key values
- B. `Scan` with a filter expression on both attributes
- C. `Query` on `userId` with a filter on an attribute
- D. `BatchGetItem` for all of the user's sessions

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** When the full primary key is known, `GetItem` reads exactly one item. A `Scan` reads the whole table before it filters. A `Query` on `userId` alone reads all of that user's sessions and pays for them, even if a filter hides most of them. `BatchGetItem` would also fetch sessions that aren't needed.

</details>

## Question 3

**Domain:** Troubleshooting and Optimization
**Topic:** TTL format
**Day:** 5

TTL is turned on for the `expiresAt` attribute, but no item has been deleted in three weeks. A typical item looks like this:

```json
{
  "sessionId": { "S": "a81f" },
  "expiresAt": { "S": "2026-12-01T09:00:00Z" }
}
```

What should the developer change?

- A. Make `expiresAt` the sort key of the table
- B. Add a GSI that uses `expiresAt` as its partition key
- C. Add write capacity so that the deletions can run
- D. Store `expiresAt` as a Number in Unix epoch seconds

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** TTL works only with a Number attribute that holds a Unix time in seconds, so it ignores this text value. The attribute doesn't need to be part of a key or an index. TTL deletions don't use the table's write capacity, so adding more has no effect.

</details>

## Question 4

**Domain:** Troubleshooting and Optimization
**Topic:** Invalid credentials
**Day:** 1

A script that worked last week now fails on its first call:

```text
An error occurred (InvalidClientTokenId) when calling the GetCallerIdentity operation:
The security token included in the request is invalid.
```

What is the MOST likely cause?

- A. The SDK found no credentials anywhere on the machine
- B. The access key that the SDK found has been deleted
- C. The identity has no policy that allows the operation
- D. The machine has no network connection to AWS

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The SDK found a key and signed the request, but AWS doesn't recognise the key, which happens after it has been deleted or deactivated. With no credentials at all, the SDK fails before it sends anything. `GetCallerIdentity` needs no permission, and a missing permission would give an access denied error. Without a network connection, there would be no response from AWS.

</details>

## Question 5

**Domain:** Development with AWS Services
**Topic:** DynamoDB Streams
**Day:** 5

Whenever a product's price changes, a Lambda function must compare the old price with the new one. The function is triggered by a DynamoDB stream.

Which stream view type should the developer choose?

- A. `KEYS_ONLY`
- B. `NEW_AND_OLD_IMAGES`
- C. `NEW_IMAGE`
- D. `OLD_IMAGE`

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The function needs the item as it was before and after the change, and only `NEW_AND_OLD_IMAGES` includes both. `NEW_IMAGE` and `OLD_IMAGE` each give one side. `KEYS_ONLY` gives only the key attributes, and reading the table afterwards would return the new price alone.

</details>

## Question 6

**Domain:** Development with AWS Services
**Topic:** Environment variables
**Day:** 2

A team builds one package and deploys it to test and then to production. This line has to be edited by hand before each production release, and it was once forgotten:

```python
table = boto3.resource("dynamodb").Table("orders-test")
```

What is the SIMPLEST way to remove the manual step?

- A. Catch the error in production and then try the other table name
- B. Keep two copies of the code, one for each of the environments
- C. Read the table name from an environment variable
- D. Use the same DynamoDB table in test and production

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** An environment variable is set separately in each environment, so the same package works in both. Guessing the name from an error is slow, and production code could write to the test table. Two copies of the code will drift apart. Sharing one table lets tests change production data.

</details>

## Question 7

**Domain:** Development with AWS Services
**Topic:** Hierarchical sort keys
**Day:** 5

A table stores shops with this key design:

```text
Partition key  country    "AU"
Sort key       location   "NSW#Sydney#Newtown"
```

The application must list all the shops in Sydney in one efficient request.

Which key condition should the developer use?

- A. `country = :c AND contains(location, :city)`
- B. `begins_with(country, :c) AND location = :city`
- C. `begins_with(location, :prefix)`
- D. `country = :c AND begins_with(location, :prefix)`

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** With the prefix `NSW#Sydney#`, `begins_with` reads only that range of sort key values within the partition. The `contains` function isn't allowed in a key condition. The partition key must be tested with `=`, so `begins_with` can't be used on `country`. A condition on the sort key alone is rejected, because every Query needs a partition key value.

</details>

## Question 8

**Domain:** Security
**Topic:** API keys
**Day:** 4

A REST API method requires an API key. A new client sends a correct request body and gets this response, and the Lambda function's log shows no invocation:

```text
HTTP/1.1 403 Forbidden
{"message":"Forbidden"}
```

Other clients can call the method. What should the developer check FIRST?

- A. Whether the client sends a valid key in `x-api-key`
- B. Whether the function returns its body as a string
- C. Whether the function's timeout is under 29 seconds
- D. Whether the body matches the API's JSON schema model

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** A method that requires an API key returns a 403 before the integration when the key is missing or isn't valid for the stage, which matches the empty log. A badly formatted function response gives a 502, and a slow function gives a 504, and both would leave an invocation in the log. A body that fails validation gives a 400. The `x-api-key` header is the usual place for the key.

</details>

## Question 9

**Domain:** Development with AWS Services
**Topic:** Transactional capacity
**Day:** 5

An application makes 20 transactional writes per second to a table in provisioned mode. Each write affects one item of 1.5 KB.

How many WCUs are needed?

- A. 30
- B. 40
- C. 60
- D. 80

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Round 1.5 KB up to 2 units, multiply by 20 writes, and double the result because the writes are transactional: 2 x 20 x 2 = 80. The figure of 40 is the cost of standard writes. The figure of 60 doubles the cost without rounding up first. The figure of 30 leaves out both the rounding and the doubling.

</details>

## Question 10

**Domain:** Security
**Topic:** Permissions for an index
**Day:** 5

A Lambda function's role has this statement. `GetItem` on the table works, but a Query on the index `userId-createdAt-index` fails with an `AccessDeniedException`:

```json
{
  "Effect": "Allow",
  "Action": ["dynamodb:GetItem", "dynamodb:Query"],
  "Resource": "arn:aws:dynamodb:ap-southeast-2:111122223333:table/notes"
}
```

Which change follows least privilege?

- A. Add the action `dynamodb:QueryIndex` to the statement
- B. Add the action `dynamodb:Scan` for the same table ARN
- C. Replace the resource with `*` so that all indexes are covered
- D. Add a resource ARN ending in `/index/userId-createdAt-index`

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** An index has its own ARN below the table's ARN, and a Query on the index is checked against that ARN. There is no action called `dynamodb:QueryIndex`. Allowing `dynamodb:Scan` on the table doesn't cover the index either. A resource of `*` would work, but it also opens every other table in the account.

</details>

## Question 11

**Domain:** Development with AWS Services
**Topic:** Serialisation
**Day:** 2

A function saves a sensor reading with the boto3 DynamoDB table resource:

```python
table.put_item(Item={"sensorId": "s-9", "temperature": 21.7})
```

It fails with `TypeError: Float types are not supported. Use Decimal types instead.`

What should the developer do?

- A. Set `ConsistentRead` to true for the write request
- B. Convert the value with `Decimal("21.7")` before saving it
- C. Change the attribute's type to a float in the table's schema
- D. Raise the number of retry attempts in the client's config

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Boto3 converts Python values to DynamoDB types before sending the request, and it uses `Decimal` for numbers so that no precision is lost. `ConsistentRead` applies only to reads. A table's schema defines only key attributes, so there is no type to change for this one. The error is raised locally every time, so retries can't help.

</details>

## Question 12

**Domain:** Development with AWS Services
**Topic:** Partition key choice
**Day:** 5

A team is choosing a partition key for a table that will receive thousands of writes per second.

Which attributes would spread the writes well? (Select TWO.)

- A. The date of the write, such as `2026-12-31`
- B. A unique order ID that is generated for each order
- C. An `isActive` flag with the value true or false
- D. The ID of the device, where 50,000 devices write evenly
- E. An order status with one of five possible values

<details>
<summary>Answer</summary>

**Answer:** B, D

**Explanation:** A good partition key has many different values with evenly spread traffic, which describes a unique order ID and an evenly used device ID. A date sends all of today's writes to one value. The `isActive` flag and the order status have too few values, so a few partitions would receive all of the traffic.

</details>

## Question 13

**Domain:** Testing and Deployment
**Topic:** Aliases
**Day:** 3

Clients call a Lambda function through its `live` alias. Yesterday the alias was moved from version 11 to version 12, and errors have now increased. Version 11 had no problems.

What is the FASTEST way to recover without changing the clients?

- A. Edit the code of version 12 and publish it again
- B. Ask the clients to call version 11 by its ARN
- C. Point the `live` alias back at version 11
- D. Copy version 11's code to `$LATEST` and wait

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** A version never changes, so version 11 is still there, and moving the alias takes effect without touching the clients. Version 12 is frozen, so its code can't be edited. Calling version 11 by ARN means changing every client. Updating `$LATEST` has no effect on an alias that points to a numbered version.

</details>

## Question 14

**Domain:** Troubleshooting and Optimization
**Topic:** Limit and filters
**Day:** 5

A function runs this query to show 20 open tasks. The user has 300 open tasks, but the page often shows only four or five:

```python
table.query(
    KeyConditionExpression=Key("userId").eq("u-42"),
    FilterExpression=Attr("status").eq("OPEN"),
    Limit=20,
)
```

What is the cause?

- A. DynamoDB reads 20 items first, and then the filter removes some
- B. The query reads eventually consistent data, so tasks are missing
- C. The filter runs first, and then the 1 MB page limit is reached
- D. The key condition matches only the user's five newest tasks

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** `Limit` sets how many items are read, and the filter runs afterwards, so only the open tasks among those 20 are returned. The code should continue from `LastEvaluatedKey` until it has enough. Eventual consistency affects only very recent writes. The filter never runs before the read, and the key condition matches all of the user's tasks.

</details>

## Question 15

**Domain:** Development with AWS Services
**Topic:** Local secondary index
**Day:** 5

A team is designing a new table with the partition key `accountId` and the sort key `transactionId`. It must also list an account's transactions by `amount`, and those reads must include every earlier successful write.

What should the developer create?

- A. An LSI with the sort key `amount`, created with the table
- B. A GSI with the partition key `accountId` and sort key `amount`
- C. An LSI with the sort key `amount`, added after launch
- D. A GSI with the partition key `amount` and all attributes

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Only an LSI supports strongly consistent reads, and this one keeps the table's partition key, as an LSI must. It has to be created together with the table, so it can't be added after launch. A GSI is always eventually consistent, whichever keys and projection it uses.

</details>

## Question 16

**Domain:** Troubleshooting and Optimization
**Topic:** Preflight failures
**Day:** 4

A REST API uses a Cognito authoriser on every method, including `OPTIONS`. A browser application on another domain sends an `Authorization` header with each `GET`, and the browser reports that the preflight request failed with a 401. The same `GET` works with `curl`.

What should the developer do?

- A. Add the token to the query string of the `GET` request
- B. Return CORS headers from the function's `GET` response
- C. Remove the authorisation requirement from `OPTIONS`
- D. Increase the lifetime of the tokens in the user pool

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Browsers don't send the `Authorization` header with a preflight request, so an `OPTIONS` method that requires a token always fails. The real `GET` stays protected by its own authoriser. Moving the token to the query string leaves the preflight broken and exposes the token in logs. The `GET` response isn't reached yet, and the token's lifetime doesn't matter to a request that has no token.

</details>

## Question 17

**Domain:** Troubleshooting and Optimization
**Topic:** GSI throttling
**Day:** 5

Writes to a provisioned table are throttled. CloudWatch shows that the table uses 40% of its write capacity, and the partition keys are well spread. The table has one GSI that was created with 5 WCUs, and every write changes an attribute that is copied to it.

What should the developer do?

- A. Increase the write capacity of the table
- B. Increase the write capacity of the GSI
- C. Use strongly consistent reads on the GSI
- D. Turn on TTL so that the table gets smaller

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Each write to the table is also applied to the index, and when the index runs out of write capacity, writes to the table are throttled too. The table itself has capacity to spare, so adding more doesn't help. A GSI doesn't support strongly consistent reads, and reads aren't the problem. A smaller table doesn't reduce the rate of new writes.

</details>

## Question 18

**Domain:** Troubleshooting and Optimization
**Topic:** Index projection
**Day:** 5

A page lists a user's notes by querying a GSI with a `KEYS_ONLY` projection. It then calls `GetItem` once for every note, only to read the `title`. The items also contain a large `content` attribute that the page doesn't use.

What is the MOST cost-effective way to remove the extra calls?

- A. Recreate the GSI with a projection of `ALL` attributes
- B. Replace the `GetItem` calls with one Scan of the table
- C. Run the Query on the GSI with `ConsistentRead` set to true
- D. Recreate the GSI and project `title` with `INCLUDE`

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** An `INCLUDE` projection copies only the named attributes besides the keys, so one Query returns everything that the page needs. A projection of `ALL` also removes the calls, but it stores and updates the large `content` attribute a second time. A Scan reads the whole table. A GSI doesn't support `ConsistentRead`, which wouldn't add the missing attribute anyway.

</details>

## Question 19

**Domain:** Development with AWS Services
**Topic:** Conditional stock update
**Day:** 5

Many customers can buy the last items of a product at the same moment. The `stock` attribute must never go below zero, and the developer wants a single request for each purchase:

```python
table.update_item(
    Key={"productId": pid},
    UpdateExpression="SET stock = stock - :q",
    ConditionExpression=CONDITION,
    ExpressionAttributeValues={":q": quantity},
)
```

What should `CONDITION` be?

- A. `"attribute_exists(stock)"`
- B. `"stock <> :q"`
- C. `"attribute_not_exists(productId)"`
- D. `"stock >= :q"`

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** The condition `stock >= :q` is checked as part of the write, so a purchase succeeds only if enough stock remains. Checking `attribute_exists(stock)` passes even when the stock is zero. The test `stock <> :q` only rejects a purchase of exactly the remaining amount. Checking `attribute_not_exists(productId)` fails for every product that exists.

</details>

## Question 20

**Domain:** Security
**Topic:** Error responses
**Day:** 4

A security review of a REST API finds that failed requests return this body from the Lambda function:

```json
{"error": "KeyError: 'cardToken' at /var/task/billing.py line 88, table prod-cards"}
```

Support staff must still be able to investigate each failure.

Which actions should the developer take? (Select TWO.)

- A. Return the same details with a 200 status so that scanners ignore them
- B. Return a general message together with the request ID
- C. Encode the details in base64 before they are added to the body
- D. Log the full details together with the same request ID
- E. Remove the exception handling so that API Gateway returns a 502

<details>
<summary>Answer</summary>

**Answer:** B, D

**Explanation:** A general message hides the file names and table name from callers, and the request ID lets support staff find the full details in the logs. A 200 status still exposes the details and misleads clients. Base64 can be decoded by anyone. Letting the exception escape hides the details but gives the client no consistent error or request ID in the body.

</details>

## Question 21

**Domain:** Security
**Topic:** Permissions for batch writes
**Day:** 1

A function saves items with `PutItem`, and its role allows only `dynamodb:PutItem` on the table. To save time, a developer changes the code to send 25 items at once with `BatchWriteItem`. Every call now fails with an `AccessDeniedException`.

Which change follows least privilege?

- A. Allow `dynamodb:BatchWriteItem` on the table
- B. Allow `dynamodb:*` on the table
- C. Allow `dynamodb:PutItem` on all tables
- D. Allow `dynamodb:PutItems` on the table

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** `BatchWriteItem` is a separate API operation with a permission of its own, even though it also puts items. Allowing `dynamodb:*` would work, but it includes actions such as deleting the table. A wider resource for `dynamodb:PutItem` still doesn't cover the new operation. There is no action called `dynamodb:PutItems`.

</details>

## Question 22

**Domain:** Troubleshooting and Optimization
**Topic:** Capacity modes
**Day:** 5

A payroll application has used a steady 800 to 900 WCUs, day and night, for the past year. The table is in on-demand mode, and the team wants to lower its cost without risking throttling if traffic grows slowly.

What should the developer do?

- A. Keep on-demand mode and shorten the attribute names
- B. Use provisioned mode with a fixed 850 WCUs
- C. Use provisioned mode with auto scaling
- D. Keep on-demand mode and add a GSI

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Provisioned mode suits steady, predictable traffic, and auto scaling adjusts the capacity as traffic grows. A fixed 850 WCUs is below the observed peak of 900, so some writes would be throttled. Shorter attribute names save little when items are rounded up to 1 KB units. A GSI adds write and storage costs.

</details>

## Question 23

**Domain:** Development with AWS Services
**Topic:** Batch or transaction
**Day:** 5

A developer is choosing between `BatchWriteItem` and `TransactWriteItems` for a group of related changes.

Which requirements can be met only by `TransactWriteItems`? (Select TWO.)

- A. Several items must be written in a single request
- B. Either every change is applied or none of them is
- C. The changes must be spread across two tables
- D. The request must use the least possible write capacity
- E. One item must be written only if it doesn't already exist

<details>
<summary>Answer</summary>

**Answer:** B, E

**Explanation:** Only `TransactWriteItems` is all-or-nothing, and only it accepts condition expressions, such as one that checks that an item doesn't exist. `BatchWriteItem` can also write several items in one request, and to more than one table. If low capacity use is the aim, the batch is the better choice, because a transaction costs twice as much.

</details>

## Question 24

**Domain:** Troubleshooting and Optimization
**Topic:** Pagination loop
**Day:** 5

A nightly job must process every matching item, but it sometimes stops early. No error is logged:

```python
kwargs = {"FilterExpression": Attr("state").eq("FAILED")}
while True:
    page = table.scan(**kwargs)
    if not page["Items"]:
        break
    process(page["Items"])
    if "LastEvaluatedKey" not in page:
        break
    kwargs["ExclusiveStartKey"] = page["LastEvaluatedKey"]
```

What should the developer change?

- A. Set `Limit` to 1,000 so that each page contains more items
- B. Remove the check that stops the loop on an empty page
- C. Set `ConsistentRead` to true so that no page can be empty
- D. Stop the loop when `ExclusiveStartKey` is returned

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The filter can remove every item on a page while more pages remain, so an empty page isn't the end. Only a missing `LastEvaluatedKey` means that the scan has finished. Setting `Limit` caps the items read for each page, but neither that nor `ConsistentRead` stops the filter from emptying a page. `ExclusiveStartKey` is sent in a request and isn't in the response.

</details>

## Question 25

**Domain:** Security
**Topic:** Resource-based policies
**Day:** 3

A developer adds an event notification to an S3 bucket through the API, so that uploads invoke a Lambda function. The request is rejected with the message "Unable to validate the following destination configurations". The function's ARN is correct, and the function runs when it is tested in the console.

What should the developer do?

- A. Allow `s3:GetObject` in the function's execution role
- B. Allow `lambda:InvokeFunction` in the execution role
- C. Allow S3 to invoke the function in the function's resource-based policy
- D. Create an event source mapping that polls the bucket for new objects

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** S3 checks that it may invoke the function when the notification is saved, and that permission belongs in the function's resource-based policy, with `s3.amazonaws.com` as the principal. The execution role controls what the function itself may do, so neither `s3:GetObject` nor `lambda:InvokeFunction` there lets S3 call it. Event source mappings are for queues and streams, not buckets.

</details>

## Question 26

**Domain:** Troubleshooting and Optimization
**Topic:** Handling a failed condition
**Day:** 5

Two editors work on the same article, which has a `version` attribute. One save fails, and this code never succeeds:

```python
item = read(article_id)
for attempt in range(5):
    try:
        save(article_id, text, expected_version=item["version"])
        break
    except ConditionalCheckFailed:
        time.sleep(2 ** attempt)
```

What should the developer change?

- A. Read the article again and let the editor review the change
- B. Add jitter to the wait so that the editors don't collide
- C. Raise the number of attempts to 10 with a longer wait
- D. Remove the condition on the last attempt so that it succeeds

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The stored version has moved on, so repeating the same request with the old version fails every time. The code must read the current item, and someone must decide how to combine the changes. Jitter, more attempts and longer waits suit temporary errors such as throttling. Dropping the condition would overwrite the other editor's work.

</details>

## Question 27

**Domain:** Troubleshooting and Optimization
**Topic:** Resource not found
**Day:** 2

A developer sees a table called `orders` in the console in `ap-southeast-2`. A script in the same account fails:

```text
$ echo $AWS_DEFAULT_REGION
us-east-1
$ python report.py
ResourceNotFoundException: ... Requested resource not found
```

The code creates its client with `boto3.client("dynamodb")`. What should the developer do?

- A. Add a retry with exponential backoff for this exception
- B. Allow `dynamodb:DescribeTable` for the script's identity
- C. Create the table again with on-demand capacity mode
- D. Set the Region of the script to `ap-southeast-2`

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** The variable sends the client to `us-east-1`, where this account has no `orders` table, because a table belongs to one Region. The exception isn't temporary, so retrying gives the same result. A missing permission would give an access denied error. The table already exists in the other Region, so creating it again isn't needed.

</details>

## Question 28

**Domain:** Development with AWS Services
**Topic:** Sparse index
**Day:** 5

A table holds 40 million orders, and about 2,000 of them are waiting for review. The review page must list only those orders, at the LOWEST read and storage cost. The table's partition key is `orderId`.

What should the developer do?

- A. Create a GSI on `orderStatus`, which every order has
- B. Set `reviewQueue` only on waiting orders and create a GSI on it
- C. Run a parallel Scan with a filter on `orderStatus`
- D. Query the table with a filter on `orderStatus`

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** An item appears in an index only if it has the index's key attributes, so this sparse index holds about 2,000 items instead of 40 million. The application removes `reviewQueue` after the review. A GSI on `orderStatus` would copy every order, and a Scan reads the whole table, whatever the filter says. A Query on the table needs an `orderId`, which the page doesn't have.

</details>

## Question 29

**Domain:** Development with AWS Services
**Topic:** Query capacity
**Day:** 5

A single Query with default settings returns 128 items from one partition. Each item is 0.5 KB, there is no filter, and the result fits in one page.

How many read capacity units does the Query use?

- A. 128
- B. 64
- C. 16
- D. 8

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** A Query adds up the sizes of the items and rounds once: 128 x 0.5 KB is 64 KB, which is 16 units of 4 KB. The default is an eventually consistent read, which costs half, so the answer is 8. The figure of 16 is for a strongly consistent read. The figures of 128 and 64 come from rounding each item up to 4 KB separately, with strong and eventual consistency.

</details>

## Question 30

**Domain:** Security
**Topic:** Expired sessions
**Day:** 5

A table stores login sessions and uses TTL to remove them. A security test shows that a session is still accepted a day after its `expiresAt` time.

What should the developer do?

- A. Use strongly consistent reads when the session is loaded
- B. Reject any session whose `expiresAt` has passed when reading it
- C. Turn TTL off and on again so that the deletions restart
- D. Delete the session with a stream when its time is reached

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** TTL deletes items some time after they expire, typically within a few days, so the application must check the time itself. A strongly consistent read would still return the item, because it hasn't been deleted yet. Turning TTL off and on doesn't make deletion exact. A stream records changes that have already happened, so it can't act at the moment of expiry.

</details>
