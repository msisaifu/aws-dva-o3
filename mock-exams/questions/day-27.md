# Day 27: Full practice exam 2 in 30 questions

## Question 1

**Domain:** Development with AWS Services
**Topic:** EventBridge archive
**Day:** 6

An online shop publishes its order events to a custom event bus in Amazon EventBridge. Next month, a new fraud service will be connected. It must first process the events of the two weeks before its launch. The order service must not be changed.

What should the developer set up now?

- A. An SQS queue with a retention period of 4 days as an additional target
- B. A dead-letter queue for each existing rule of the event bus
- C. A longer retry period for the rules, with the maximum number of attempts
- D. An archive for the event bus, and replay the events at the launch

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** An archive stores the events of a bus, and a replay sends them again later, without a change in the order service. A dead-letter queue receives only events that couldn't be delivered. A queue with a retention of 4 days would lose most of the two weeks. Retries apply to failed deliveries to existing targets, for at most 24 hours.

</details>

## Question 2

**Domain:** Security
**Topic:** Limited download links
**Day:** 9

A finance company publishes annual reports for selected investors. Each link must start to work at a certain time, must end two weeks later, and must be usable only from the investor's own IP range. The link itself must carry these limits.

What should the developer use?

- A. A CloudFront signed URL with a custom time window and IP range
- B. An S3 presigned URL that a Lambda function creates at the start time
- C. An S3 presigned URL with an expiry of two weeks
- D. A CloudFront distribution with a rate-based AWS WAF rule

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** A CloudFront signed URL can contain a start time, an expiry and an IP range. An S3 presigned URL limits only the expiry, which can be seven days at most. If a function's role signs it, it ends even earlier, together with the role's session. A rate-based rule counts requests and doesn't know which investor may read which report.

</details>

## Question 3

**Domain:** Testing and Deployment
**Topic:** Choosing a strategy
**Day:** 18

A logistics company deploys a dispatch application to EC2 instances with CodeDeploy. If a release is faulty, all traffic must be back on the old version within a minute or two. Higher costs during the deployment are acceptable. The new version should be tested on its own servers first.

Which deployment strategy fits?

- A. Rolling, with a pause and a manual check after each instance
- B. In place, with the configuration `CodeDeployDefault.OneAtATime`
- C. Blue/green, with the old instances kept for a while
- D. In place, with the configuration `CodeDeployDefault.AllAtOnce`

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** With blue/green, the new version starts beside the old one, and going back only means switching the traffic, because the old instances still run. The price is double capacity for a while, which is acceptable here. In-place and rolling deployments replace the old version on the same servers, so the way back is another deployment, and it takes longer.

</details>

## Question 4

**Domain:** Development with AWS Services
**Topic:** DynamoDB queries
**Day:** 5

A parcel service stores tracking events in DynamoDB with the partition key `parcelId` and the sort key `eventTime` in the ISO 8601 format. The start page of a parcel shows only its latest event.

Which request is the MOST efficient?

- A. A `Query` on `parcelId` with `ScanIndexForward=False` and `Limit=1`
- B. A `Query` on `parcelId` that reads all events and takes the last one in the code
- C. A `Scan` with a filter on `parcelId`, sorted by `eventTime` in the code
- D. A `GetItem` with `parcelId` as the only key attribute

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Items with the same partition key are stored in the order of the sort key, so reading backwards with a limit of 1 reads exactly one event. A `Scan` reads the whole table. A `Query` for all events works, but reads and charges for every event of the parcel. `GetItem` needs the full primary key, including `eventTime`.

</details>

## Question 5

**Domain:** Troubleshooting and Optimization
**Topic:** Cost of custom metrics
**Day:** 22

A shop's function writes metrics in the embedded metric format (EMF). The bill for CloudWatch metrics rises with each order. This is part of a log line:

```json
{
  "_aws": { "CloudWatchMetrics": [{
    "Namespace": "Shop",
    "Dimensions": [["Service", "OrderId"]],
    "Metrics": [{ "Name": "OrderValue", "Unit": "None" }]
  }] },
  "Service": "checkout", "OrderId": "A-20931", "OrderValue": 89.5
}
```

The team must still be able to find the value of a single order.

What should the developer do?

- A. Remove `OrderId` from the dimensions, and keep it as a field of the log line
- B. Shorten the retention period of the log group to one day
- C. Call `PutMetricData` with the same dimensions in place of the log line
- D. Use high-resolution metrics with a period of one second

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Each different combination of dimensions is a separate metric, so every order creates a new one. Without `OrderId` in the dimensions, one metric remains, and Logs Insights still finds the order through the field in the log line. `PutMetricData` with the same dimensions costs the same. The retention of the log and the resolution of the metric don't change the number of metrics.

</details>

## Question 6

**Domain:** Security
**Topic:** Two layers of encryption
**Day:** 6

A regulation for a finance company says that stored documents must be protected with two independent layers of encryption at rest. The documents are in Amazon S3. The developer wants no encryption code in the application, and the keys must be controlled in AWS KMS.

Which option should the developer choose?

- A. SSE-KMS with an S3 Bucket Key turned on
- B. DSSE-KMS with a customer managed key
- C. SSE-S3, together with a bucket policy that requires TLS
- D. SSE-C with two different keys in each request

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** DSSE-KMS encrypts each object on the server in two layers, with keys from AWS KMS, and exists for exactly such rules. SSE-S3 has one layer, and TLS protects data in transit, not at rest. SSE-KMS has one layer too, and a Bucket Key only lowers the number of KMS requests. With SSE-C, the application supplies one key per request and must manage it itself.

</details>

## Question 7

**Domain:** Testing and Deployment
**Topic:** Artifacts
**Day:** 17

A finance application is tested in a staging environment. After approval, the pipeline runs a second build from the same commit and deploys the result to production. Once, the production version behaved differently, because a library had published a new release between the two builds.

Which change prevents this?

- A. Deploy the artifact that was tested in staging to production as well
- B. Start the second build within an hour of the first one
- C. Run the complete test suite again after the deployment to production
- D. Turn on an S3 cache for the dependencies of both builds

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Build once and deploy many times: if production receives the tested artifact, no difference can appear, and only the configuration varies. Tests in production would find the problem too late. A cache may be empty or replaced at any time, so it guarantees nothing. A shorter interval makes a new release between the builds less likely, but doesn't prevent it.

</details>

## Question 8

**Domain:** Development with AWS Services
**Topic:** SNS filter policies
**Day:** 6

A shop publishes all orders to one SNS topic. The message body is JSON and contains `"delivery": "express"` or `"delivery": "standard"`. No message attributes are sent, and the publisher can't be changed. The queue of the express warehouse should receive only express orders.

What should the developer do?

- A. Add a filter policy on `delivery`, and set its scope to the message body
- B. Create a second topic for express orders, and subscribe the warehouse to it
- C. Turn on raw message delivery for the subscription of the express warehouse
- D. Add a filter policy on `delivery` to the subscription, with the default scope

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** A filter policy checks message attributes by default, and these messages have none. With the scope `MessageBody`, SNS looks at the fields in the JSON text instead. Raw message delivery only removes the wrapper around the message. A second topic would need a change in the publisher.

</details>

## Question 9

**Domain:** Security
**Topic:** Order of network ACL rules
**Day:** 12

A shop's web servers are attacked from the address range `203.0.113.0/24`. A developer adds a rule to the network ACL of the public subnet, but the requests still arrive:

```text
Inbound  100  TCP  443  0.0.0.0/0        ALLOW
Inbound  200  TCP  443  203.0.113.0/24   DENY
Inbound  *    all  all  0.0.0.0/0        DENY
```

What should the developer do?

- A. Add an outbound rule that denies port 443 to this address range
- B. Give the deny rule a number below 100, so that it is checked first
- C. Add the same deny rule to the web servers' security group as well
- D. Restart the web servers, so that they load the new network ACL

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The rules of a network ACL are checked from the lowest number, and the first match decides. Rule 100 allows the attackers before rule 200 is reached. Security groups can't contain deny rules. The replies go to ephemeral ports and not to port 443, so the outbound rule wouldn't match, and the requests would still arrive. Network ACLs apply to the subnet and need no restart.

</details>

## Question 10

**Domain:** Troubleshooting and Optimization
**Topic:** Percentiles in Logs Insights
**Day:** 22

A bank's payment service writes JSON logs with the field `durationMs`. The service target says that 99% of all payments must take less than 800 ms. The developer wants to see for each five minutes whether the target was met.

Which CloudWatch Logs Insights query fits?

- A. `stats avg(durationMs) by bin(5m)`
- B. `stats pct(durationMs, 99) by bin(5m)`
- C. `filter durationMs > 800 | sort durationMs desc | limit 99`
- D. `stats max(durationMs) by durationMs`

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The 99th percentile is the value that 99% of the payments stay below, and `bin(5m)` groups the result by time. An average can look good although many customers wait for a long time. The query with `filter` lists single slow payments, but not their share. Grouping by `durationMs` creates one group for each value and shows nothing over time.

</details>

## Question 11

**Domain:** Development with AWS Services
**Topic:** Empty receives
**Day:** 6

Workers of a finance application on Amazon EC2 read jobs from an SQS queue. Jobs arrive only a few times per hour, but the bill shows millions of requests. This is the loop:

```python
while True:
    response = sqs.receive_message(QueueUrl=url, MaxNumberOfMessages=10)
    for message in response.get("Messages", []):
        process(message)
```

A job must still start within a second or two of its arrival. What should the developer change?

- A. Reduce `MaxNumberOfMessages` to 1 in each request
- B. Set `VisibilityTimeout` to 0 in each request
- C. Add `time.sleep(60)` at the end of each loop
- D. Set `WaitTimeSeconds` to 20 in each request

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** With long polling, the request waits for up to 20 seconds until a message arrives and returns immediately when it does. So there are far fewer empty answers, and jobs start without a delay. A pause of 60 seconds also saves requests, but jobs would wait too long. A visibility timeout of 0 lets several workers receive the same message, and fewer messages per request can only raise the number of requests.

</details>

## Question 12

**Domain:** Testing and Deployment
**Topic:** Rolling update
**Day:** 19

An ECS service of a logistics company has a desired count of 8 tasks. During a deployment, `minimumHealthyPercent` is 75 and `maximumPercent` is 125.

How many tasks can run during the deployment?

- A. At least 2 and at most 16
- B. At least 6 and at most 10
- C. At least 6 and at most 8
- D. At least 8 and at most 10

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** 75% of 8 is 6, so ECS keeps at least six healthy tasks. 125% of 8 is 10, so old and new tasks together may be ten. A minimum of 8 would need 100 percent, and a maximum of 8 would also be 100 percent. The range from 2 to 16 would correspond to 25 and 200 percent.

</details>

## Question 13

**Domain:** Security
**Topic:** Mobile sign-in
**Day:** 9

A bank develops a mobile application whose users sign in through an Amazon Cognito user pool. A security review says that anyone can take the application apart and read all values that are stored in it.

Which sign-in flow should the developer use?

- A. The authorisation code flow with a client secret in the application
- B. The implicit flow, with the tokens in the address of the redirect
- C. The client credentials flow with a client secret in the application
- D. The authorisation code flow with PKCE, without a client secret

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** PKCE proves with a new random value for each sign-in that the same application started and finishes the flow, so no stored secret is needed. A client secret inside a mobile application can be read, as the review says. The client credentials flow is meant for services without a user. In the implicit flow, the tokens appear in the address, where they can leak.

</details>

## Question 14

**Domain:** Development with AWS Services
**Topic:** Updates of deleted items
**Day:** 5

A finance application marks invoices as paid. Sometimes an invoice is deleted shortly before. Afterwards, the table contains items that have only the attributes `invoiceId` and `paid`. This is the code:

```python
table.update_item(
    Key={"invoiceId": invoice_id},
    UpdateExpression="SET paid = :p",
    ExpressionAttributeValues={":p": True},
)
```

What should the developer change?

- A. Read the invoice with `ConsistentRead` right before the update
- B. Add the condition `attribute_not_exists(invoiceId)` to the update
- C. Add the condition `attribute_exists(invoiceId)` to the update
- D. Use `put_item` with the same two attributes in place of `update_item`

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** `UpdateItem` creates an item if none exists with this key. With `attribute_exists(invoiceId)`, the update of a deleted invoice fails, and the code can handle it. `attribute_not_exists(invoiceId)` would refuse the update for every invoice that exists. `put_item` would replace whole invoices with two attributes. A read before the update leaves a gap in which the invoice can still be deleted, even with `ConsistentRead`.

</details>

## Question 15

**Domain:** Troubleshooting and Optimization
**Topic:** API latency
**Day:** 23

Customers of a shop say that its REST API is slow. The metrics of the last hour show:

```text
Latency             p50   940 ms
IntegrationLatency  p50   110 ms
Cache               not configured
Authorizer          Lambda, result caching disabled
```

Most customers send many requests within a few minutes, always with the same token. Which change helps MOST?

- A. Raise the memory of the function behind the integration
- B. Add provisioned concurrency to the function behind the integration
- C. Raise the integration timeout of the REST API's methods
- D. Cache the results of the Lambda authoriser

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** `IntegrationLatency` is small, so the backend is fast, and about 830 ms are lost in API Gateway, where the authoriser runs for every request. With the same token, a cached result saves these calls. More memory or provisioned concurrency for the backend function can improve only the 110 ms. A timeout is a limit and makes nothing faster.

</details>

## Question 16

**Domain:** Security
**Topic:** Digital signatures
**Day:** 10

A bank sends payment files to partners that don't use AWS. Each partner must be able to check, on its own systems and without calling the bank, that a file comes from the bank and wasn't changed. The private key must never leave AWS KMS.

What should the developer use?

- A. A customer managed key with automatic rotation, shared through an alias
- B. An asymmetric KMS key for signing, with its public key given to the partners
- C. A symmetric KMS key, with the partners allowed to call `Decrypt`
- D. A data key from `GenerateDataKey`, sent to the partners with each file

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The bank signs with the private part inside KMS, and anyone with the public key can verify the signature outside AWS. A symmetric key never leaves KMS, so each partner would have to call AWS. Whoever holds a shared data key could also create or change files, so it proves nothing about the sender. An alias is only a name within the bank's account.

</details>

## Question 17

**Domain:** Development with AWS Services
**Topic:** Mixed read capacity
**Day:** 5

A retailer's DynamoDB table in provisioned mode serves two kinds of read per second:

```text
Checkout:  40 strongly consistent reads of items of 5 KB
Search:    60 eventually consistent reads of items of 3 KB
```

How many read capacity units (RCUs) are needed for both together?

- A. 110
- B. 70
- C. 100
- D. 140

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** An item of 5 KB is rounded up to 8 KB, which is 2 RCUs for a strongly consistent read: 40 × 2 = 80. An item of 3 KB is rounded up to 4 KB, and an eventually consistent read needs half an RCU: 60 × 0.5 = 30. Together, that is 110. The value 140 treats all reads as strongly consistent, 70 treats all as eventually consistent, and 100 comes from item sizes that weren't rounded up correctly.

</details>

## Question 18

**Domain:** Testing and Deployment
**Topic:** Simulated errors
**Day:** 15

The SDK's own retries are switched off in a payment function. Instead, the function's code repeats the call when DynamoDB answers with `ThrottlingException`, and stops after three attempts. The developer wants to test this in each build, in a few milliseconds and without an AWS account.

What is the BEST way?

- A. Start a load test against the staging environment, and read the metrics
- B. Lower the capacity of a real table in the test, until it throttles the function
- C. Run the function with DynamoDB Local, and send many requests in parallel
- D. Use the Botocore Stubber to return the error, and check the number of calls

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** A stub can return exactly this error at exactly the right moment, so the test is fast and always gives the same result. Throttling a real table needs an account and depends on chance. DynamoDB Local ignores capacity and never throttles in this way. A load test is valuable before a sale, but far too slow for each build.

</details>

## Question 19

**Domain:** Security
**Topic:** Encryption context
**Day:** 10

A finance application encrypts small records of many customers with one KMS key and stores the ciphertext in a table. Because of an error, the record of customer A was once shown to customer B. The team wants the decryption itself to fail if a record is opened for the wrong customer, with one key for all.

What should the developer do?

- A. Turn on automatic rotation of the key, so that each record gets its own version
- B. Use the customer ID as the encryption context in `Encrypt` and `Decrypt`
- C. Create an alias for each customer that points to the same key
- D. Use `ReEncrypt` for each record before it is shown to a customer

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The encryption context must be the same for decrypting as it was for encrypting, so a record of customer A can't be decrypted with the ID of customer B. Rotation creates new key material at intervals and has nothing to do with customers. Aliases for the same key are only names. `ReEncrypt` moves a ciphertext to another key and checks no customer by itself.

</details>

## Question 20

**Domain:** Troubleshooting and Optimization
**Topic:** SnapStart
**Day:** 23

A Java function creates receipt numbers for a finance application. After the developer turns on Lambda SnapStart, some receipts have the same number. This is part of the code:

```java
public class Handler implements RequestHandler<Order, String> {
    private static final String PREFIX = UUID.randomUUID().toString();
    private int counter = 0;

    public String handleRequest(Order order, Context context) {
        return PREFIX + "-" + (++counter);
    }
}
```

What should the developer do?

- A. Publish a new version, and use SnapStart with `$LATEST`
- B. Set the reserved concurrency to the value of the account's limit
- C. Create the random value after the restore, for example in the handler
- D. Move the code that creates the random value to a Lambda layer

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** `PREFIX` is created during the initialisation, and becomes part of the snapshot from which many environments start. So they all have the same prefix and count from zero. A value that must be unique has to be created after the restore. SnapStart doesn't work with `$LATEST`, a layer is part of the same snapshot, and a higher concurrency only creates more copies.

</details>

## Question 21

**Domain:** Testing and Deployment
**Topic:** Failed stage
**Day:** 18

A retailer's pipeline builds an application for 20 minutes and then runs integration tests in the next stage. Today, the tests fail because the partner's test system is down. An hour later, the system is available again. The commit and the artifact are unchanged.

What is the FASTEST correct way to continue?

- A. Roll the test stage back to the last successful execution
- B. Retry the failed stage of the same execution
- C. Disable the transition before the tests, and deploy to production by hand
- D. Start a new execution of the pipeline from the source stage

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** A retry runs the failed stage again with the artifact that was already built, so the 20 minutes for the build are saved. A new execution would also work, but builds the same commit again. Rolling back the stage returns to an older change instead of continuing with this one. Deploying by hand skips the tests that the pipeline is there to enforce.

</details>

## Question 22

**Domain:** Development with AWS Services
**Topic:** Large uploads
**Day:** 23

Drivers of a parcel service photograph each delivery. The application sends the photos through a REST API to a Lambda function, which stores them in Amazon S3. With new phones, many photos are larger than 12 MB, and these uploads fail. Drivers have no AWS credentials.

What is the BEST solution?

- A. Request a longer integration timeout for the REST API's upload method
- B. Raise the memory and the ephemeral storage of the function to 10,240 MB
- C. Let the API return a presigned URL for a direct upload to S3
- D. Give each driver an IAM user that may only write to this bucket

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** A request to API Gateway may have at most 10 MB, and a synchronous Lambda call at most 6 MB. With a presigned URL, the photo goes straight to S3, and the driver needs no credentials. More memory or a longer timeout doesn't change the size limit of a request. IAM users for drivers would be long-term credentials on hundreds of phones.

</details>

## Question 23

**Domain:** Security
**Topic:** Secrets in templates
**Day:** 11

A shop's CloudFormation template creates a database and receives its password as a parameter:

```yaml
Parameters:
  DbPassword:
    Type: String
    NoEcho: true
```

The password is stored in the pipeline's configuration, where several people can read it. The company wants the password to be created and kept in AWS Secrets Manager, and the template should read it at deployment.

What should the developer use in the database's definition?

- A. `!FindInMap` with a mapping that holds a password for each stage
- B. `!ImportValue` with an output that contains the password
- C. `!Ref DbPassword` with the parameter type `CommaDelimitedList`
- D. A dynamic reference that starts with `{{resolve:secretsmanager:`

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** With a dynamic reference, CloudFormation reads the secret from Secrets Manager during the deployment, so the value isn't in the template or in the pipeline. `NoEcho` only hides a parameter in the console, and another parameter type changes nothing about its source. An output or a mapping would contain the password as readable text.

</details>

## Question 24

**Domain:** Testing and Deployment
**Topic:** Canary without effect
**Day:** 18

A logistics company uses AWS SAM with a canary deployment for a function. CodeDeploy shifts 10% of the traffic of the alias `live` for ten minutes. The team notices that all customers get the new code at once. The API's integration contains this function ARN:

```text
arn:aws:lambda:eu-central-1:111122223333:function:track-parcel
```

What should the developer change?

- A. Set reserved concurrency to 10% of the function's normal concurrency
- B. Use a linear configuration in place of the canary configuration
- C. Let the integration call the alias, with an ARN that ends in `:live`
- D. Add the hook `BeforeAllowTraffic` to the deployment preferences

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** An ARN without a version or an alias leads to `$LATEST`, which contains the new code as soon as it is deployed. Traffic shifting works only for callers of the alias. A linear configuration moves the same alias and would have as little effect. Reserved concurrency limits the number of parallel executions, and a hook checks the new version but doesn't direct the API's calls.

</details>

## Question 25

**Domain:** Troubleshooting and Optimization
**Topic:** Some calls time out
**Day:** 25

A function of a logistics company runs in three private subnets, one in each Availability Zone. It calls a carrier's API on the internet. After a change to the network, about one third of the calls time out, and all others are as fast as before. The carrier reports no problems.

What is the MOST likely cause?

- A. The function's role lacks a permission to create network interfaces
- B. The security group of the function blocks outbound traffic on port 443
- C. The route table of one subnet has no route to a NAT gateway
- D. The function's timeout is too short for the carrier's API

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Only one explanation fits "one third": environments in one of three subnets have no way to the internet. A timeout that is too short would affect calls from all subnets in the same way. A blocked port in the security group would stop every call, because all network interfaces use the same group. Without the permission for network interfaces, the function couldn't run in the VPC at all.

</details>

## Question 26

**Domain:** Development with AWS Services
**Topic:** Generated retry code
**Day:** 26

An AI tool wrote this function, which reports sales to a finance system with a rate limit. After an outage of that system, thousands of clients kept calling it, and it couldn't recover:

```python
def report(sale):
    while True:
        try:
            return client.send(sale)
        except ServiceUnavailable:
            continue
```

Which change should the reviewer ask for?

- A. A fixed waiting time of one second between two attempts
- B. A limited number of attempts, with exponential backoff and jitter
- C. A higher timeout for the function, so that the loop can finish
- D. An empty `except` block, so that other errors are repeated too

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Growing, random waits spread the calls of many clients and give the system time to recover, and a limit ends the loop. With a fixed second, all clients come back at the same moment, and still without an end. A higher timeout only makes the endless loop run longer. Repeating every error, such as an invalid request, makes things worse.

</details>

## Question 27

**Domain:** Testing and Deployment
**Topic:** Missing image after a rollback
**Day:** 19

A retailer finds an error in a new release of an ECS service and updates the service to the task definition revision from four months ago. The new tasks stop with `CannotPullContainerError`, and the message says that the image isn't found. The same revision ran without problems at that time, and its image name hasn't changed.

What is the MOST likely cause?

- A. An ECR lifecycle policy has deleted the older image
- B. The task role has no permission to read from the repository
- C. Immutable tags prevent an older image from being pulled again
- D. The password from `aws ecr get-login-password` expired after 12 hours

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Lifecycle policies remove images by age or number, so the policy must keep every image that a rollback may need. The login password is for `docker` on a computer, while ECS uses the execution role. Immutable tags prevent overwriting, not pulling. A missing permission would give an access error instead of "not found", and it would concern the execution role, not the task role.

</details>

## Question 28

**Domain:** Security
**Topic:** Secrets for containers
**Day:** 19

A finance application on Amazon ECS with AWS Fargate receives its database password like this:

```json
"environment": [
  { "name": "DB_PASSWORD", "value": "s3cret-Example" }
]
```

An auditor objects, because everybody who may read the task definition sees the password. The application should still receive it as an environment variable, without a change in its code.

Which TWO steps should the developer take? (Select TWO.)

- A. Allow the task execution role to read this secret
- B. Allow the task role to change the task definition
- C. Build the password into the image, and use a private repository in Amazon ECR
- D. Encode the password with Base64, and decode it when the container starts
- E. Store the password in Secrets Manager, and name its ARN under `secrets` in the task definition

<details>
<summary>Answer</summary>

**Answer:** A, E

**Explanation:** With `secrets`, the task definition contains only the ARN, and ECS puts the value into the variable at the start. ECS fetches it with the task execution role, which needs the permission. Base64 is a notation, not encryption. Changing task definitions isn't a task for the application, and a password in an image stays readable for everybody who can pull it.

</details>

## Question 29

**Domain:** Troubleshooting and Optimization
**Topic:** Hot product in a sale
**Day:** 24

During a sale, one product page of a shop gets 8,000 views per second. Each view calls a REST API, whose function reads the same DynamoDB item of 4 KB. The reads of this item are throttled, although the table is in on-demand mode. The page may show data that is a few seconds old.

Which TWO changes reduce the reads of this item in DynamoDB? (Select TWO.)

- A. Use `ConsistentRead` for the item, so that fewer repeats are needed
- B. Turn on caching for the `GET` method in the stage of the REST API
- C. Add a global secondary index with the same partition key as the table
- D. Read the item through a DynamoDB Accelerator (DAX) cluster
- E. Switch the table to provisioned mode with a high read capacity

<details>
<summary>Answer</summary>

**Answer:** B, D

**Explanation:** A single partition can deliver at most 3,000 read units per second, in every capacity mode, so the repeated reads must be answered elsewhere. The API's cache answers many requests without calling the function, and DAX keeps the item in memory. Provisioned mode has the same limit for each partition. `ConsistentRead` costs twice as much, and an index with the same key would have the same hot key.

</details>

## Question 30

**Domain:** Development with AWS Services
**Topic:** Idempotent payments
**Day:** 24

A function charges customers through a payment provider and then saves the result in DynamoDB. Sometimes the function stops after the charge, but before the result is saved. The SQS message comes back, and the customer is charged a second time. The provider accepts an optional idempotency key.

Which TWO measures make sure that a repeated message doesn't cause a second charge? (Select TWO.)

- A. Use a FIFO queue, so that each message is processed only once
- B. Raise `maxReceiveCount`, so that the function gets more attempts
- C. Create the key with a random function at the start of each attempt
- D. Send an idempotency key to the provider with each charge
- E. Derive the key from the order ID, so that it is the same in each attempt

<details>
<summary>Answer</summary>

**Answer:** D, E

**Explanation:** The function can't know whether the charge worked, so the provider must recognise the repeat, and that needs the same key each time. The order ID stays the same, while a random key would make each attempt look new. A FIFO queue also delivers a message again if the consumer fails before it is deleted. A higher `maxReceiveCount` only allows more repeats.

</details>
