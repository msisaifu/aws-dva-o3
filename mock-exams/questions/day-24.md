# Day 24: DynamoDB, SQS and event-driven troubleshooting

## Question 1

**Domain:** Troubleshooting and Optimization
**Topic:** Dead-letter queues
**Day:** 24

A Lambda function reads orders from an SQS queue and writes them to a database. The queue has a dead-letter queue with `maxReceiveCount` set to 1. During each short database failover of about 30 seconds, hundreds of good orders land in the dead-letter queue.

What should the developer change?

- A. Raise the retention period of the dead-letter queue to 14 days
- B. Raise `maxReceiveCount` to at least 5
- C. Remove the dead-letter queue, so that orders are retried until the retention period ends
- D. Lower the queue's visibility timeout below the function's timeout

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** With `maxReceiveCount` set to 1, a single failed attempt is enough to move a message, so a short outage fills the dead-letter queue. At least 5 attempts outlast such problems. A longer retention only keeps the misplaced orders for longer. Without a dead-letter queue, a message that can never work comes back for days. A visibility timeout below the function's timeout causes duplicates.

</details>

## Question 2

**Domain:** Troubleshooting and Optimization
**Topic:** SNS delivery to HTTPS endpoints
**Day:** 24

An SNS topic sends notifications to a partner's HTTPS endpoint. The endpoint restarts now and then, and is sometimes down for 20 minutes, sometimes for a whole night. The notifications of these times are lost, and none of them may be lost in future.

Which TWO changes should the developer make? (Select TWO.)

- A. Attach an SQS dead-letter queue to the subscription
- B. Set the topic's message retention for the endpoint to 14 days
- C. Raise the number of attempts to 100,000 over 23 days in the delivery policy
- D. Spread more retries over up to one hour with the subscription's delivery policy
- E. Add a filter policy that accepts only notifications from times when the endpoint works

<details>
<summary>Answer</summary>

**Answer:** A, D

**Explanation:** For HTTP and HTTPS endpoints, the delivery policy can be changed, but all retries together last one hour at most. That covers the short restarts. For a whole night, only a dead-letter queue on the subscription keeps the messages. The 100,000 attempts over 23 days apply to SQS and Lambda, not to HTTPS. A standard topic doesn't store messages for a subscriber that is down, and a filter policy only drops messages.

</details>

## Question 3

**Domain:** Troubleshooting and Optimization
**Topic:** Index throttling
**Day:** 24

Writes to a DynamoDB table in provisioned mode are throttled. The table uses 300 of its 1,000 write capacity units, and its partition key has many different values. CloudWatch shows that one global secondary index uses all of its 200 write capacity units.

What is the BEST solution?

- A. Raise the write capacity of the table to 2,000 units
- B. Use strongly consistent reads for the queries on the index
- C. Add a DynamoDB Accelerator (DAX) cluster in front of the table
- D. Raise the write capacity of the index

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Each write to the table is also written to the index. If the index can't keep up, DynamoDB throttles the writes to the table, which is called back-pressure. The table has enough capacity, so more of it changes nothing. A global secondary index doesn't support strongly consistent reads, and reads aren't the problem. DAX helps with repeated reads, not with writes.

</details>

## Question 4

**Domain:** Troubleshooting and Optimization
**Topic:** Partial batches
**Day:** 24

An import job writes 25 items in each call with `BatchWriteItem`. All calls return without an error, but after a busy hour some items are missing in the table. The job's code ignores the content of the responses.

What is the MOST likely cause?

- A. The response contained `UnprocessedItems`, which the job must send again
- B. `BatchWriteItem` is eventually consistent, so the items appear after 24 hours
- C. The whole batch was rolled back, because one of the items failed its condition
- D. The items were written to a global secondary index first, and not yet to the table

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** `BatchWriteItem` can succeed only in part, for example when capacity is short, and it returns the rest as `UnprocessedItems`. The job must send these again with backoff. Eventual consistency lasts for a very short time, not for hours. The operation isn't a transaction and doesn't support conditions, so nothing is rolled back. Writes always go to the table first, and the index follows.

</details>

## Question 5

**Domain:** Troubleshooting and Optimization
**Topic:** Reading all pages
**Day:** 24

A function collects a customer's cancelled orders:

```python
items, args = [], {
    "KeyConditionExpression": Key("customerId").eq(customer),
    "FilterExpression": Attr("status").eq("CANCELLED"),
}
while True:
    page = table.query(**args)
    if not page["Items"]:
        break
    items += page["Items"]
    if "LastEvaluatedKey" not in page:
        break
    args["ExclusiveStartKey"] = page["LastEvaluatedKey"]
```

For customers with a very long history, the function sometimes returns nothing, although cancelled orders exist. What should the developer change?

- A. Set `ConsistentRead=True`, so that all cancelled orders are visible
- B. Add `Limit=1000`, so that each page contains more items
- C. Remove the check for empty `Items`, and stop only without a `LastEvaluatedKey`
- D. Move `status` to the `KeyConditionExpression`, so that the filter isn't needed

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The filter works after up to 1 MB has been read, so a page can be empty while later pages still have matches. Only a missing `LastEvaluatedKey` means that the result is complete. A consistent read affects very recent writes, not old orders. A `Limit` can make pages smaller, never larger than 1 MB. `status` isn't a key attribute, so it isn't allowed in the `KeyConditionExpression`.

</details>

## Question 6

**Domain:** Troubleshooting and Optimization
**Topic:** Key conditions
**Day:** 24

A table has only a partition key, `deviceId`, with values such as `plant7#sensor42`. A developer wants all devices of one plant and runs this query:

```python
table.query(
    KeyConditionExpression=Key("deviceId").begins_with("plant7#")
)
```

DynamoDB returns a `ValidationException`. The new design must answer this question efficiently.

What should the developer do?

- A. Move the condition to a `FilterExpression`, and leave out the key condition
- B. Use an index with the plant as the partition key and the sensor as the sort key
- C. Repeat the query with exponential backoff until DynamoDB accepts it
- D. Create a local secondary index that has the sensor as its sort key

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** A partition key allows only an equals condition, so `begins_with` can't be used on it. With the plant as the partition key of an index, one `Query` returns all of its devices. A `Query` without a key condition isn't possible, and a filter would only discard items after reading. A `ValidationException` stays wrong however often it's repeated. A local secondary index keeps `deviceId` as its partition key.

</details>

## Question 7

**Domain:** Troubleshooting and Optimization
**Topic:** Sparse indexes
**Day:** 24

A table of support tickets has a global secondary index with the partition key `assignedTo`. A developer writes a ticket and reads it from the table without problems. Even an hour later, the ticket can't be found through the index. Other tickets are there.

What is the MOST likely reason?

- A. The ticket has no attribute `assignedTo`, so it isn't in the index
- B. The index is eventually consistent, and is updated once a day
- C. The projection of the index is `KEYS_ONLY`, so new tickets are left out
- D. The ticket was written with `PutItem`, and an index sees only `UpdateItem`

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** An index contains only items that have a value for its key attributes, which is called a sparse index. When the ticket gets an `assignedTo` value, it appears. Index updates normally take a fraction of a second, not a day. `KEYS_ONLY` decides which attributes are copied, not which items. An index follows every kind of write, including `PutItem` and `UpdateItem`.

</details>

## Question 8

**Domain:** Troubleshooting and Optimization
**Topic:** Hot keys for reads
**Day:** 24

A shop's table is in on-demand mode. During a promotion, the page of one single product is read 9,000 times per second with eventually consistent reads of a 4 KB item, and these reads are throttled. Other products are read without problems. The data may be a few seconds old.

What is the BEST solution?

- A. Switch the table to provisioned mode with 20,000 read capacity units
- B. Wait for adaptive capacity to move more capacity to this product
- C. Use strongly consistent reads, which take priority over other reads
- D. Read the product through DynamoDB Accelerator (DAX)

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** The reads need 4,500 read units per second for one key, and a partition delivers at most 3,000. A cache such as DAX answers the repeated reads, so they no longer reach the partition. The limit is the same in provisioned mode. Adaptive capacity can't lift it for a single key. Strongly consistent reads cost twice as much and have no priority.

</details>

## Question 9

**Domain:** Troubleshooting and Optimization
**Topic:** Write sharding
**Day:** 24

A developer solves a hot partition by adding a random suffix from 0 to 9 to the partition key, such as `2026-12-30#7`. The writes are no longer throttled. Since then, a report that queries the key `2026-12-30` finds no new items.

What should the developer do?

- A. Add a filter expression to the query that removes the suffix from the key
- B. Use a strongly consistent read for the key `2026-12-30`
- C. Query all ten keys with their suffixes, and join the results
- D. Use `begins_with` on the partition key with the value `2026-12-30`

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The items of one day are now spread over ten different partition keys, and a `Query` reads exactly one. The report must therefore read every suffix and join the results, which is the price of write sharding. A filter works on items that were already read and can't change the key. Consistency doesn't matter for a key that no new item uses. `begins_with` isn't allowed on a partition key.

</details>

## Question 10

**Domain:** Troubleshooting and Optimization
**Topic:** Partition limits
**Day:** 24

An application writes 800 items per second, each 2.5 KB in size, with standard writes. All items have the same partition key value, and the writes are throttled. The developer wants to add a suffix that spreads the writes evenly.

What is the smallest number of suffixes that keeps each key within the limit of one partition?

- A. 1
- B. 2
- C. 3
- D. 8

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** An item of 2.5 KB is rounded up to 3 KB and needs 3 write units, so the application needs 800 x 3 = 2,400 write units per second. A partition accepts at most 1,000, so 2,400 / 1,000 is rounded up to 3. With 2 suffixes, each key would still get 1,200. With 8 it also works, but it isn't the smallest number, and reads would become more expensive.

</details>

## Question 11

**Domain:** Troubleshooting and Optimization
**Topic:** Transactions
**Day:** 24

A checkout function calls `TransactWriteItems` with two actions: it creates an order, and it reduces the stock with the condition `stock >= :q`. The call fails:

```text
TransactionCanceledException: Transaction cancelled, please refer cancellation
reasons for specific reasons [None, ConditionalCheckFailed]
```

How should the function react?

- A. Repeat the transaction with exponential backoff until it succeeds
- B. Tell the customer that there isn't enough stock, and don't repeat it unchanged
- C. Delete the order that the first action created, and then repeat the second action
- D. Ask for more write capacity, because the second action was throttled

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The reasons are listed in the order of the actions, so the stock condition of the second action was false. That is a business result, and the same request would fail again. A transaction conflict could be repeated, but that isn't the reason here. A transaction works completely or not at all, so no order exists that must be deleted. Throttling would appear as its own reason.

</details>

## Question 12

**Domain:** Troubleshooting and Optimization
**Topic:** Idempotency keys
**Day:** 24

A consumer writes an idempotency record before it processes a message from a standard SQS queue:

```python
table.put_item(
    Item={"id": record["messageId"], "expiresAt": in_one_day()},
    ConditionExpression="attribute_not_exists(id)",
)
```

When the web shop has a network problem, it sends the same order to the queue a second time. Such orders are still processed twice.

What should the developer change?

- A. Use the order ID from the message body as `id`
- B. Use the message's `receiptHandle` as `id`
- C. Read the record with a strongly consistent `GetItem` before each `PutItem`
- D. Raise the visibility timeout of the queue to 12 hours

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** SQS gives each sent message its own `messageId`, so the second copy looks new. The order ID comes from the business event and is the same in both copies. A `receiptHandle` even changes with every receive. A `GetItem` before the `PutItem` compares the same wrong value. The visibility timeout concerns one message that is received again, not two separate messages.

</details>

## Question 13

**Domain:** Troubleshooting and Optimization
**Topic:** FIFO queues and side effects
**Day:** 24

A worker reads payments from an SQS FIFO queue, charges the card through a payment provider, and then deletes the message. Once, the worker crashed after the charge and before the delete. The customer was charged twice.

Which change prevents this?

- A. Turn on content-based deduplication for the queue
- B. Give each payment its own `MessageGroupId`
- C. Delete the message before the card is charged
- D. Send an idempotency key for the payment to the provider

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** The message came back because it was never deleted. With an idempotency key, the provider recognises the repeated payment and doesn't charge again. Deduplication in a FIFO queue removes copies that are sent within 5 minutes, but this message was sent only once. A different `MessageGroupId` changes the order of processing. Deleting first means that a crash before the charge loses the payment.

</details>

## Question 14

**Domain:** Troubleshooting and Optimization
**Topic:** EventBridge targets
**Day:** 24

A developer creates an EventBridge rule with a Lambda function as its target through the AWS CLI. The rule matches events, but the function never runs and its log group is empty. The metric `FailedInvocations` of the rule rises with each event.

What should the developer do?

- A. Write the event pattern in lower case, because patterns are case-sensitive
- B. Allow `events.amazonaws.com` to invoke the function in the function's resource-based policy
- C. Allow `events:PutEvents` in the function's execution role
- D. Raise the maximum number of retries for the target to 185

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** `FailedInvocations` shows that the rule matched but the target couldn't be called. EventBridge needs permission in the function's resource-based policy, which the CLI doesn't add by itself. A wrong pattern would mean no match and no failed call. The execution role decides what the function may do, and `events:PutEvents` is for sending events. A missing permission isn't retried, and 185 is already the default.

</details>

## Question 15

**Domain:** Troubleshooting and Optimization
**Topic:** Poison messages
**Day:** 24

An SQS FIFO queue uses the customer ID as `MessageGroupId`. It has no dead-letter queue. The orders of one customer haven't been processed since the morning, while the orders of all other customers work. The consumer's log shows the same JSON error for the same message again and again.

What is the BEST solution?

- A. Start more consumers, so that this customer's orders are processed in parallel
- B. Change `MessageGroupId` to one fixed value for all customers
- C. Add a FIFO dead-letter queue with a `maxReceiveCount`
- D. Add a standard dead-letter queue, because it accepts messages in any order

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** In a FIFO queue, a message that always fails blocks everything behind it in its message group. A dead-letter queue takes it out after `maxReceiveCount` attempts, and the group continues. More consumers can't pass a blocked group. One fixed `MessageGroupId` would block all customers. The dead-letter queue of a FIFO queue must be a FIFO queue too.

</details>

## Question 16

**Domain:** Troubleshooting and Optimization
**Topic:** SNS to an encrypted queue
**Day:** 24

An SNS topic should send messages to an SQS queue. The queue is encrypted with a customer managed KMS key. The subscription is confirmed and has no filter policy, but nothing arrives. The queue's access policy and the key policy contain only the default statements for the account.

Which TWO permissions are missing? (Select TWO.)

- A. The queue's access policy must allow `sns.amazonaws.com` to send messages
- B. The topic's access policy must allow `sqs.amazonaws.com` to receive messages
- C. The key policy must allow `sns.amazonaws.com` to use the key
- D. The key policy must allow the publisher of each message to decrypt with the key
- E. The queue's access policy must allow `kms.amazonaws.com` to encrypt messages

<details>
<summary>Answer</summary>

**Answer:** A, C

**Explanation:** SNS pushes the message, so the queue must allow `sns.amazonaws.com` to send. Because the queue is encrypted, SNS must also be allowed to use the key, and that belongs in the key policy. SQS doesn't fetch anything from the topic, so `sqs.amazonaws.com` needs no permission there. The publisher speaks only to the topic. KMS never sends messages to a queue, so `kms.amazonaws.com` isn't a principal there.

</details>

## Question 17

**Domain:** Troubleshooting and Optimization
**Topic:** Event patterns
**Day:** 24

An EventBridge rule should react to paid orders, but it never matches. This is the pattern:

```json
{
  "source": ["shop.orders"],
  "detail": { "status": ["PAID"] }
}
```

This is one of the events on the same bus:

```json
{
  "source": "shop.orders",
  "detail-type": "OrderChanged",
  "detail": { "orderId": "o-19", "status": "paid" }
}
```

What is the reason?

- A. The pattern must also contain the `detail-type`, because this field is required
- B. The pattern must list `orderId`, because all fields of `detail` must appear
- C. The rule's target has no permission, so the event isn't matched
- D. The value of `status` is written differently, and patterns are case-sensitive

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** A pattern compares values exactly, so `PAID` doesn't match `paid`. A pattern needs only the fields that matter, so neither `detail-type` nor `orderId` must be in it. A missing permission for the target would appear after a match, in the metric `FailedInvocations`.

</details>

## Question 18

**Domain:** Troubleshooting and Optimization
**Topic:** EventBridge retries
**Day:** 24

An EventBridge rule sends price updates to a Lambda function. After an outage of three hours, the function receives a flood of old updates that are no longer useful. An update is worthless after 15 minutes, but the team wants to be able to look at the missed ones.

What should the developer do?

- A. Turn off the rule during an outage, and turn it on again afterwards
- B. Limit the event's maximum age in the target's retry policy, and add a dead-letter queue
- C. Set the function's reserved concurrency to 1, so that old updates arrive slowly
- D. Add an archive to the event bus, and replay the last three hours after an outage

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** By default, EventBridge retries a target for up to 24 hours and 185 attempts. A shorter maximum age ends the retries after 15 minutes, and the dead-letter queue keeps the missed events for inspection. Turning the rule off needs a person, and the events are then lost. A lower concurrency delays new updates behind the old ones. A replay sends even more old events.

</details>

## Question 19

**Domain:** Troubleshooting and Optimization
**Topic:** Growing queues
**Day:** 24

A Lambda function processes messages from a standard SQS queue without errors. Each batch has one message, and the event source mapping has a maximum concurrency of 5. The `ApproximateAgeOfOldestMessage` of the queue grows all day. The database behind the function is almost idle.

Which TWO changes help the function to keep up? (Select TWO.)

- A. Raise the batch size
- B. Raise the queue's message retention period
- C. Shorten the queue's visibility timeout to a few seconds
- D. Raise the maximum concurrency of the event source mapping
- E. Add a dead-letter queue with a `maxReceiveCount` of 1

<details>
<summary>Answer</summary>

**Answer:** A, D

**Explanation:** The consumer is healthy but too small: larger batches do more in each invocation, and a higher maximum concurrency allows more of them in parallel. The idle database can take the load. A longer retention keeps waiting messages but doesn't process them. A visibility timeout of a few seconds creates duplicates, and so even more work. No message fails, so a dead-letter queue stays empty.

</details>

## Question 20

**Domain:** Troubleshooting and Optimization
**Topic:** Race conditions
**Day:** 24

Two consumers sometimes receive the same message at almost the same moment. The code should create an invoice only once:

```python
found = table.get_item(Key={"orderId": order_id}, ConsistentRead=True)
if "Item" not in found:
    table.put_item(Item={"orderId": order_id, "state": "INVOICED"})
    create_invoice(order_id)
```

Sometimes, two invoices are created for one order. What is the BEST fix?

- A. Remove `ConsistentRead=True`, so that both consumers read from the same cache
- B. Wait for a random time between `get_item` and `put_item`
- C. Drop `get_item`, and use one `put_item` with `attribute_not_exists(orderId)`
- D. Put `get_item` and `put_item` in a loop that retries three times with backoff

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Both consumers can run `get_item` before either of them writes, and both find nothing. A single `put_item` with `attribute_not_exists(orderId)` checks and writes in one step, so only one of them succeeds and creates the invoice. `ConsistentRead=True` is already the strictest read, and it can't close the gap between two calls. A random wait makes the error rarer but not impossible. A loop repeats the same gap.

</details>

## Question 21

**Domain:** Testing and Deployment
**Topic:** CDK constructs
**Day:** 16

A team writes the same twelve AWS CDK resources in each project: an ECS service on Fargate, a load balancer, its listener, security groups and more. It wants to describe this combination in a few lines, with sensible defaults.

What should the team use?

- A. L1 constructs such as `CfnService`, because they contain related resources
- B. An L3 construct (pattern) for a Fargate service with a load balancer
- C. The command `cdk bootstrap`, which creates the common resources in each account
- D. A change set that is copied from the first project to the others

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** An L3 construct, also called a pattern, creates several resources for one purpose. An L1 construct such as `CfnService` is exactly one CloudFormation resource, with every detail written by hand. `cdk bootstrap` prepares an account for deployments with a bucket, a repository and roles, and creates no application resources. A change set is a preview of one stack's changes and can't be used as a template.

</details>

## Question 22

**Domain:** Testing and Deployment
**Topic:** CodeDeploy configurations
**Day:** 18

CodeDeploy updates an application in place on eight Amazon EC2 instances. During the deployment, at least four instances must keep serving users. The deployment should be as fast as possible under this rule.

Which deployment configuration should the team choose?

- A. `CodeDeployDefault.HalfAtATime`
- B. `CodeDeployDefault.OneAtATime`
- C. `CodeDeployDefault.AllAtOnce`
- D. `CodeDeployDefault.LambdaCanary10Percent5Minutes`

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** `CodeDeployDefault.HalfAtATime` updates up to four of the eight instances together, so four keep working. `CodeDeployDefault.OneAtATime` also follows the rule, but it needs eight rounds. `CodeDeployDefault.AllAtOnce` is the fastest but takes all instances at the same time. The canary configuration moves the traffic of a Lambda alias and doesn't apply to EC2.

</details>

## Question 23

**Domain:** Security
**Topic:** Finding unused permissions
**Day:** 8

An application's role has collected permissions for 40 AWS services over three years. Before removing any, a developer wants to see which services the role hasn't used during the last six months. The developer doesn't want to set up any logging or write any code.

What should the developer use?

- A. The IAM policy simulator with the role as the source
- B. The policy validation of IAM Access Analyzer
- C. The event history in the AWS CloudTrail console
- D. The last accessed information of the role in IAM

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Last accessed information shows for each service when the role last used it, and IAM records it without any setup. The simulator says what the policies would allow, not what was used. Policy validation finds errors and overly broad statements in the text of a policy. CloudTrail's event history covers only the last 90 days, so it can't answer the question for six months.

</details>

## Question 24

**Domain:** Security
**Topic:** KMS key deletion
**Day:** 10

An administrator scheduled the deletion of a customer managed KMS key with the default waiting period. Five days later, an application can't decrypt its files any more, and the error says that the key is pending deletion.

What should the team do?

- A. Create a new key with the same alias, and decrypt the files with it
- B. Restore the key from the automatic backup that KMS keeps for 30 days
- C. Cancel the key deletion, and enable the key again
- D. Rotate the key on demand, which ends the waiting period

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The default waiting period is 30 days, so after five days the key still exists, and its deletion can be cancelled. Afterwards the key is disabled and must be enabled. A new key has different key material and can't open the old files, whatever its alias is. KMS offers no backup of a deleted key. Rotation doesn't end a waiting period, and isn't possible for a key in this state.

</details>

## Question 25

**Domain:** Security
**Topic:** Gateway endpoints
**Day:** 12

A function in private subnets reads from two Amazon S3 buckets. The VPC has a gateway endpoint for S3 and no other way out. Reading from the bucket in the VPC's own Region works. Requests to the second bucket, which is in another Region, time out. The IAM policy allows both buckets.

What is the reason?

- A. The gateway endpoint covers only buckets in its own Region
- B. The endpoint's security group doesn't allow port 443 to the second bucket
- C. A bucket policy with `aws:SourceVpce` is missing on the second bucket
- D. The function's role needs `s3:ListBucket` for buckets in other Regions

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The gateway endpoint adds a route for the S3 addresses of its own Region. Requests to another Region find no route and time out, so they need another path, such as a NAT gateway. A gateway endpoint has no security group. A policy with `aws:SourceVpce` only restricts access. A missing permission such as `s3:ListBucket` causes `AccessDenied`, not a timeout.

</details>

## Question 26

**Domain:** Security
**Topic:** Bedrock Guardrails
**Day:** 13

A shop's assistant uses an Amazon Bedrock guardrail. The company has a list of 15 product code names that must never appear in an answer. The names are fixed, and general conversation about products is allowed.

Which guardrail policy fits BEST?

- A. A contextual grounding check with the product catalogue as the source
- B. A denied topic that describes all of the company's products
- C. A content filter for misconduct with the highest strength
- D. A word filter with the 15 names

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Word filters stop exact words, which fits a short list of fixed names. A contextual grounding check finds answers that don't follow from a source. A denied topic about all products would also block the allowed conversation. Content filters look for harmful categories such as hate or violence, and a product name isn't one of them.

</details>

## Question 27

**Domain:** Development with AWS Services
**Topic:** API Gateway caching
**Day:** 4

A search method of a REST API uses `POST`, because the search terms are in the request body. The team turned on the cache of the stage. The metrics show that all `POST` requests still reach the backend, while the `GET` methods of the same stage are cached.

What is the reason?

- A. The cache needs a usage plan with an API key for each method
- B. The cache stores answers only when the client sends `Cache-Control: max-age=0`
- C. API Gateway caches only `GET` methods by default
- D. A stage cache works only for the first method that was created

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** When a cache is turned on for a stage, only its `GET` methods are cached by default. Usage plans set limits for clients and have no effect on caching. The header `Cache-Control: max-age=0` asks for a fresh answer, so it does the opposite. The cache belongs to the stage and works for several methods, as the `GET` methods show.

</details>

## Question 28

**Domain:** Security
**Topic:** Pod permissions on Fargate
**Day:** 20

A company runs all pods of an Amazon EKS cluster on AWS Fargate. One application must read from a DynamoDB table, and no other pod may have this permission. A developer sets up EKS Pod Identity, but the pod doesn't receive credentials.

What should the developer use instead?

- A. The node role of the cluster with a policy for the table
- B. IAM roles for service accounts (IRSA) for the application's service account
- C. A Kubernetes Secret with the access keys of an IAM user
- D. The Fargate pod execution role with a policy for the table

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** EKS Pod Identity needs an agent on each node and doesn't support Fargate pods, while IRSA works there through the cluster's OIDC provider. Pods on Fargate have no node role of yours, and such a role would be shared anyway. A Secret with access keys means long-term credentials that others may read. The pod execution role is for work such as pulling images, not for the application's own calls.

</details>

## Question 29

**Domain:** Troubleshooting and Optimization
**Topic:** Looking back in logs
**Day:** 22

After a complaint, a developer creates a metric filter for the text "card declined" in an existing log group. The metric shows no data for the past week, although the text appears in many old log events. The team needs the number for each day of the past week.

What should the developer do?

- A. Run a CloudWatch Logs Insights query over the past week, grouped by day
- B. Delete the metric filter, and create it again with an earlier start time
- C. Set the metric's resolution to one second, so that old events are included
- D. Search the CloudTrail event history of the past week for "card declined"

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** A metric filter counts only events that arrive after it's created, but Logs Insights can search and count the events that are already stored. A metric filter has no start time in the past. The resolution changes how fine new data is. CloudTrail records AWS API calls and doesn't contain the application's messages.

</details>

## Question 30

**Domain:** Troubleshooting and Optimization
**Topic:** Integration timeout
**Day:** 23

A Regional REST API calls a Lambda function that needs 40 seconds for a calculation. Clients get a 504 response after 29 seconds. The client software is old: it can wait for two minutes, but it can't be changed to ask for a result later.

What should the developer do?

- A. Replace the REST API with an HTTP API, and set its integration timeout to 60 seconds
- B. Raise the function's timeout from 60 seconds to 5 minutes
- C. Return 202 at once, and let the client fetch the result from a second path
- D. Request a higher integration timeout for the REST API, and set it above 40 seconds

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** The integration timeout of 29 seconds is a default, and for Regional and private REST APIs a higher value can be requested. That is the only change that leaves the client as it is. An HTTP API can wait at most 30 seconds. The function isn't stopped by its own timeout, so raising it changes nothing. Answering 202 is normally the better design, but this client can't ask again.

</details>
