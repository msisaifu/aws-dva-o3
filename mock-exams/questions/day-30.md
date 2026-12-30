# Day 30: Light review and readiness decision

## Question 1

**Domain:** Development with AWS Services
**Topic:** Lambda timeout
**Day:** 3

A Lambda function calculates the monthly bills of an energy supplier. It has the default timeout and is started once a month by a schedule. The first run with real data needs about 22 minutes and is stopped after 3 seconds.

What is the SIMPLEST change that lets the run finish?

- A. Set the function's reserved concurrency to 22
- B. Set the function's timeout to 1,500 seconds
- C. Move the calculation outside the handler
- D. Publish a version, and turn on SnapStart for it

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The default timeout is 3 seconds, and the maximum is 1,800 seconds, so 1,500 seconds leaves room for a run of 22 minutes. Reserved concurrency sets how many copies can run at once, not for how long. The initialisation phase outside the handler has a much shorter limit. SnapStart shortens cold starts and doesn't extend the time for the handler.

</details>

## Question 2

**Domain:** Testing and Deployment
**Topic:** Manual approvals
**Day:** 18

A travel company's pipeline has a manual approval action with the default timeout before production. The only reviewer goes on holiday, and nobody approves or rejects the release for nine days.

What is the state of this execution when the reviewer comes back?

- A. The approval action has failed, and nothing was deployed to production
- B. The approval action is still waiting for the reviewer's answer
- C. The approval was given automatically, and production was updated
- D. The pipeline has gone back to the source stage, and has started again from there

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** An approval action without an answer fails after 7 days by default, which stops the execution before production. So it no longer waits after nine days. Silence never counts as an approval. A pipeline doesn't start again by itself after a failed action.

</details>

## Question 3

**Domain:** Security
**Topic:** Parameter Store tiers
**Day:** 11

An application for charging stations reads one JSON document with tariff settings. The document has a size of 6 KB and contains no secrets. Saving it in AWS Systems Manager Parameter Store fails, because the value is too large. The team wants to keep it as one parameter.

What should the developer do?

- A. Use a `SecureString` parameter
- B. Use a `StringList` parameter
- C. Use a parameter with a longer path
- D. Use an advanced parameter

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** A standard parameter holds up to 4 KB, and an advanced parameter holds up to 8 KB. `SecureString` encrypts a value and doesn't raise the limit of the tier. `StringList` stores values separated by commas and has the same limit. The path is only the parameter's name.

</details>

## Question 4

**Domain:** Troubleshooting and Optimization
**Topic:** Emergency stop
**Day:** 23

A Lambda function that reads from an SQS queue sends wrong flight changes to thousands of travellers. The developer must stop it within seconds. The function, its configuration and the waiting messages must be kept.

What is the FASTEST safe way?

- A. Set the function's timeout to 1 second
- B. Set the function's memory to 128 MB
- C. Set the function's reserved concurrency to 0
- D. Set the queue's delivery delay to 15 minutes

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** With a reserved concurrency of 0, every new invocation is throttled, and the messages stay in the queue. With a timeout of one second, the function still starts and may send messages before it is stopped. Less memory only makes it slower. A delivery delay affects new messages for a while and not those that are already waiting.

</details>

## Question 5

**Domain:** Development with AWS Services
**Topic:** Parameter hierarchies
**Day:** 2

A booking service has 14 settings in AWS Systems Manager Parameter Store, with names such as `/booking/prod/currency` and `/booking/prod/page-size`. At start-up, the service should read all settings of its own environment, including those that are added later, without a list of names in the code.

Which operation should the developer use?

- A. `GetParameter`
- B. `GetParameters`
- C. `GetParametersByPath`
- D. `GetParameterHistory`

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** `GetParametersByPath` returns the parameters below a path such as `/booking/prod`, so new settings are included automatically. `GetParameter` returns a single parameter. `GetParameters` returns several, but it needs each name in the request. `GetParameterHistory` lists earlier versions of one parameter.

</details>

## Question 6

**Domain:** Security
**Topic:** Token lifetimes
**Day:** 9

Travellers sign in to a mobile app with an Amazon Cognito user pool that has default token settings. They complain that they must enter their password again every month. The company wants them to stay signed in for 90 days, and API calls must still use short-lived tokens.

What should the developer change?

- A. Set the refresh token's lifetime to 90 days
- B. Set the ID token's lifetime to 90 days
- C. Set the access token's lifetime to 90 days
- D. Set the identity pool's session to 90 days

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The refresh token lasts 30 days by default and can last up to 10 years, and the app uses it to get new short-lived tokens without a password. ID and access tokens are the short-lived ones, and they can't last for days. An identity pool gives temporary AWS credentials and has no influence on when users must sign in to the user pool.

</details>

## Question 7

**Domain:** Testing and Deployment
**Topic:** CodeDeploy configurations
**Day:** 18

An energy company runs a monitoring application on 8 Amazon EC2 instances and deploys it in place with CodeDeploy. No deployment configuration was chosen, and each release takes very long. At least 4 instances must keep working during a release, and it should otherwise be as fast as possible.

Which configuration should the developer choose?

- A. `CodeDeployDefault.OneAtATime`
- B. `CodeDeployDefault.HalfAtATime`
- C. `CodeDeployDefault.AllAtOnce`
- D. `CodeDeployDefault.LambdaCanary10Percent5Minutes`

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** `CodeDeployDefault.HalfAtATime` updates up to 4 of the 8 instances together and leaves the other 4 working. `CodeDeployDefault.OneAtATime` is the default for EC2 and the reason why releases are slow now. `CodeDeployDefault.AllAtOnce` would take all instances out of service together. `CodeDeployDefault.LambdaCanary10Percent5Minutes` shifts traffic between versions of a Lambda function and doesn't apply to EC2.

</details>

## Question 8

**Domain:** Troubleshooting and Optimization
**Topic:** High-resolution metrics
**Day:** 22

A wind farm publishes a custom metric with a resolution of 1 second. On Friday, a developer opens the graph for Wednesday and can't display values for single seconds. Values for each minute are visible.

What is the reason?

- A. Custom metrics are deleted after 24 hours by default
- B. High resolution needs an alarm that reads the metric
- C. Data with 1-second resolution can be read only by the API
- D. Data finer than 1 minute is kept for only 3 hours

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** CloudWatch keeps data points with a resolution below 1 minute for 3 hours, and afterwards only the values for longer periods remain. Custom metrics aren't deleted after a day, and the values for each minute show that. An alarm reads a metric and has no influence on how long it is stored. The console can show high-resolution data as well while it exists.

</details>

## Question 9

**Domain:** Development with AWS Services
**Topic:** Reminders at an exact time
**Day:** 6

A travel application must send each traveller a reminder exactly 24 hours before departure. Bookings are made up to a year ahead, and departure times differ for every booking.

Which solution has the LEAST operational overhead?

- A. An SQS message for each booking with a delay until the reminder is due
- B. A one-time schedule in Amazon EventBridge Scheduler for each booking
- C. A DynamoDB item for each booking whose TTL triggers the reminder
- D. A Lambda function that waits in its handler until the reminder is due

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** EventBridge Scheduler can start a target once at a given time and keeps the schedules itself. An SQS delay is at most 15 minutes. TTL deletes items at some time after they expire, typically within a few days, so the reminder could come too late. A function can run for 30 minutes at most and would be paid for while it waits.

</details>

## Question 10

**Domain:** Security
**Topic:** Filtering by country
**Day:** 9

A regional energy supplier offers a customer portal behind an Application Load Balancer. By law, the portal may be used only from two countries. Requests from other countries must be rejected before they reach the application, without code changes.

Which service should the developer use?

- A. AWS Shield Standard with a custom rule
- B. A security group with a rule for each country
- C. AWS WAF with a geographic match rule
- D. Amazon Cognito with an advanced password policy

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** AWS WAF can be attached to an Application Load Balancer, and a geographic match rule allows or blocks requests by country. AWS Shield Standard protects against DDoS attacks automatically and has no rules for countries. A security group knows ports and address ranges, not countries. A password policy says how passwords must look and doesn't depend on the location.

</details>

## Question 11

**Domain:** Development with AWS Services
**Topic:** Response size
**Day:** 3

A REST API method with a Lambda proxy integration returns the complete timetable of a railway as one JSON document. With the new timetable, the document has grown to 8 MB, and each request fails, although the function itself runs without an exception. The payload limit of API Gateway is 10 MB.

What is the BEST solution?

- A. Store the document in S3, and return a presigned URL
- B. Raise the function's memory above the size of the document
- C. Raise the integration timeout of the method above 29 seconds
- D. Return the document from a function that uses a Lambda layer

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** A synchronous Lambda invocation can return at most 6 MB, which is less than API Gateway's own limit, so the client should fetch the file directly from S3. More memory doesn't change the size of the payload that Lambda accepts. The request fails because of its size and not because of its duration. A layer contains code for the function and has no influence on the response.

</details>

## Question 12

**Domain:** Testing and Deployment
**Topic:** Testing a deployed function
**Day:** 15

A function that reads smart meters passes with `sam local invoke`. The developer now wants to run it once from the terminal with the same event file, but in AWS, so that the function uses its real execution role. The stack is already deployed.

Which command should the developer use?

- A. `sam local start-lambda`
- B. `sam remote invoke`
- C. `sam sync --watch`
- D. `sam local generate-event`

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** `sam remote invoke` calls the deployed function, so its own execution role and configuration are tested. `sam local start-lambda` offers a local endpoint, where the code runs with the developer's credentials. `sam sync --watch` sends code changes to a development stack and doesn't invoke anything. `sam local generate-event` only writes a sample event.

</details>

## Question 13

**Domain:** Troubleshooting and Optimization
**Topic:** Profiling code
**Day:** 26

A Java service on Amazon EC2 forecasts the output of solar parks. Its CPU use is high the whole time, and no request waits for another service. The team wants to know which methods in the code use the most CPU time in production.

Which tool should the developer use?

- A. AWS Compute Optimizer
- B. AWS X-Ray
- C. AWS CloudTrail
- D. Amazon CodeGuru Profiler

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** CodeGuru Profiler collects data from the running application and shows which methods use the CPU, for Java and Python. Compute Optimizer recommends other sizes for instances and functions, but it doesn't look into the code. X-Ray shows time in calls between services, and there are none here. CloudTrail records AWS API calls.

</details>

## Question 14

**Domain:** Security
**Topic:** Secrets in two Regions
**Day:** 11

A travel booking application runs in Sydney and will also run in Singapore. Both Regions must read the same API key from their own Region, and the key is rotated every 60 days. The copy in Singapore must always follow the original without custom code.

Which solution should the developer choose?

- A. A `SecureString` parameter in each Region, with a monthly reminder
- B. A secret in AWS Secrets Manager that Singapore reads through a VPC endpoint
- C. A secret in AWS Secrets Manager that is replicated to Singapore
- D. An encrypted object in Amazon S3 with a lifecycle rule for each Region

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Secrets Manager can replicate a secret to other Regions, and a rotation of the original also updates the copies. Parameter Store has neither rotation nor built-in copies, and a reminder means manual work. Without replication, Singapore would have to read the secret from Sydney, whatever network path it uses. A lifecycle rule moves or deletes objects and doesn't copy new values to another Region.

</details>

## Question 15

**Domain:** Development with AWS Services
**Topic:** Batch writes
**Day:** 5

A Lambda function saves the readings of 60 smart meters in one call to DynamoDB. The call fails each time with this message:

```text
ValidationException: 1 validation error detected: Value at 'requestItems.readings.member'
failed to satisfy constraint: Member must have length less than or equal to 25
```

What should the developer do?

- A. Retry the same `BatchWriteItem` call with exponential backoff and jitter
- B. Raise the table's write capacity to at least 60 units for each second
- C. Send the same 60 readings as `UnprocessedItems` in a second call
- D. Split the readings into groups of at most 25 for each `BatchWriteItem` call

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** `BatchWriteItem` accepts at most 25 put or delete requests in one call, so 60 readings need three calls. A `ValidationException` says that the request is wrong, and a repeat fails again. More write capacity helps against throttling, which gives another error. `UnprocessedItems` is part of a response and lists what a valid call didn't write.

</details>

## Question 16

**Domain:** Troubleshooting and Optimization
**Topic:** EventBridge retries
**Day:** 24

An EventBridge rule sends grid alerts to an API destination with default retry settings. The target system was offline for 40 hours during a move. The alerts from the first hours of this period never arrived, not even after the system came back.

Which change keeps such events in future?

- A. Add a second event pattern to the same rule
- B. Add a dead-letter queue to the rule's target
- C. Raise the number of retry attempts from 185 to 500
- D. Turn on schema discovery for the event bus

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** By default, EventBridge retries for 24 hours and up to 185 times and then drops the event, unless the target has a dead-letter queue that keeps it. A second pattern would match more events, but the same ones would still be lost. The retry limits can only be lowered from 24 hours and 185 attempts, so they can't cover 40 hours. Schema discovery records the structure of events and not the events themselves.

</details>

## Question 17

**Domain:** Development with AWS Services
**Topic:** Message retention
**Day:** 6

A travel agency's consumer for invoices will be switched off for 10 days while it is moved. The producer keeps sending messages to an SQS standard queue that has default settings. No invoice may be lost.

What should the developer do before the move?

- A. Raise the queue's message retention period to 14 days
- B. Raise the queue's visibility timeout to 12 hours
- C. Add a dead-letter queue with a `maxReceiveCount` of 10
- D. Turn on long polling with a wait time of 20 seconds

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** SQS keeps messages for 4 days by default, and 14 days is the maximum, which covers the 10 days. The visibility timeout applies only after a consumer has received a message, and there is no consumer. A dead-letter queue takes messages that were received more often than `maxReceiveCount`, so unread messages never move there. Long polling changes how a consumer waits for messages.

</details>

## Question 18

**Domain:** Security
**Topic:** Expired credentials
**Day:** 8

An application in an Amazon ECS task creates its S3 client at start-up. It gets its permissions from the task role:

```python
creds = boto3.Session().get_credentials().get_frozen_credentials()
s3 = boto3.client(
    "s3",
    aws_access_key_id=creds.access_key,
    aws_secret_access_key=creds.secret_key,
    aws_session_token=creds.token,
)
```

After a few hours, every call fails with `ExpiredToken`. Restarting the task helps for a while.

What should the developer do?

- A. Raise the maximum session duration of the task execution role to 12 hours
- B. Replace the task role with access keys in the task definition's environment
- C. Retry the failed calls with exponential backoff until they are accepted
- D. Create the client without credentials, so that the SDK finds and refreshes them

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Without explicit values, the SDK gets the task role's credentials through its provider chain and renews them before they expire. The task execution role is used to start the task, not for the application's calls. Access keys don't expire, but they are long-term credentials that others can read in the task definition. `ExpiredToken` doesn't go away with time, because the client keeps sending the same old values.

</details>

## Question 19

**Domain:** Testing and Deployment
**Topic:** CodeArtifact tokens
**Day:** 17

A developer works on a tariff calculator that uses private npm packages from AWS CodeArtifact. Yesterday morning, `npm install` worked. Today, the same command on the same laptop fails with `401 Unauthorized`. Nobody has changed the repository or the developer's permissions.

What should the developer do?

- A. Run `npm cache clean`, and install the packages again
- B. Add an upstream repository that connects to npmjs
- C. Run `aws codeartifact login --tool npm` again
- D. Run `aws ecr get-login-password` for the same Region

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** A CodeArtifact token lasts 12 hours by default, and `aws codeartifact login --tool npm` gets a new one and configures npm with it. Clearing the cache with `npm cache clean` keeps the expired token. An upstream adds packages from another repository and doesn't sign the developer in. `aws ecr get-login-password` gives a password for container images in Amazon ECR.

</details>

## Question 20

**Domain:** Troubleshooting and Optimization
**Topic:** Throttled asynchronous events
**Day:** 23

Amazon S3 invokes a Lambda function for each uploaded boarding pass. During a peak, the function reaches its concurrency limit for about 20 minutes, and the metric `Throttles` rises. The function has default settings for asynchronous invocations and no dead-letter queue.

What happens to the events that arrive during the peak?

- A. Lambda keeps them in its internal queue and tries them again for up to 6 hours
- B. Lambda discards them after two more attempts, about three minutes later
- C. Amazon S3 receives a 429 error, and must send each of the events again
- D. Amazon S3 moves them to a dead-letter queue that is configured on the bucket itself

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** For throttling and system errors, Lambda returns an asynchronous event to its internal queue and keeps trying for up to 6 hours by default, so a peak of 20 minutes loses nothing. The limit of two more attempts applies to errors in the function's own code. S3 has already handed over the event, so it doesn't see the `Throttles` or a 429. A bucket has no dead-letter queue.

</details>

## Question 21

**Domain:** Development with AWS Services
**Topic:** Events from a SaaS partner
**Day:** 6

A power trader uses a weather service from a software company that is an Amazon EventBridge partner. Storm warnings must start a Step Functions workflow, and all other forecasts must go to an SQS queue. The trader doesn't want to run a public endpoint for the partner.

Which solution has the LEAST operational overhead?

- A. An SNS topic with two filter policies
- B. A partner event bus with two rules
- C. The default event bus with one rule and two targets
- D. A Kinesis data stream with two consumer applications

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** EventBridge receives a partner's events on a partner event bus, and two rules with different patterns choose the workflow or the queue. An SNS topic can't receive these events from the partner by itself and can't start a Step Functions workflow directly. The default bus gets events from AWS services, and one rule would send every event to both targets. With a stream, the trader would have to write the consumers and connect the partner.

</details>

## Question 22

**Domain:** Security
**Topic:** Scopes and token types
**Day:** 9

A REST API for hotel bookings has a Cognito user pool authoriser. A developer adds the OAuth scope `bookings/write` to the `POST` method and deploys the API. Since then, signed-in users get 401 from this method. The app sends this token, which has not expired:

```json
{
  "token_use": "id",
  "email": "guest@example.com",
  "iss": "https://cognito-idp.ap-southeast-2.amazonaws.com/ap-southeast-2_EXAMPLE"
}
```

What should the developer change in the app?

- A. Send the access token with the scope `bookings/write`
- B. Send the ID token with the scope in a separate header
- C. Send the refresh token that was issued with the ID token
- D. Send an API key together with the current ID token

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Once a method has scopes, API Gateway expects an access token and compares its scopes with those of the method, and `bookings/write` never appears in an ID token. A scope in a separate header isn't signed and isn't checked. A refresh token only serves to get new tokens from the user pool. An API key identifies a client for usage plans and doesn't replace the token.

</details>

## Question 23

**Domain:** Testing and Deployment
**Topic:** SAM CLI configuration
**Day:** 16

A developer deploys a fare calculator with `sam deploy --guided` and answers the questions about the stack name, the Region and the capabilities. A colleague clones the repository and wants to run `sam deploy` with the same options, without answering the questions again.

Which file must be in the repository?

- A. `buildspec.yml`
- B. `appspec.yml`
- C. `cdk.json`
- D. `samconfig.toml`

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** The guided deployment can save its answers in `samconfig.toml`, and `sam deploy` reads them from there. `buildspec.yml` contains the commands of a CodeBuild project. `appspec.yml` describes a CodeDeploy deployment. `cdk.json` tells the CDK CLI how to start a CDK program.

</details>

## Question 24

**Domain:** Development with AWS Services
**Topic:** Updating items
**Day:** 5

A support tool changes the seat of a booking with this code. When an employee types a wrong booking number, no error appears. Instead, the table later contains an item that has only a booking number and a seat:

```python
table.update_item(
    Key={"bookingId": booking_id},
    UpdateExpression="SET seat = :s",
    ExpressionAttributeValues={":s": seat},
)
```

What should the developer add?

- A. `ConditionExpression="attribute_not_exists(bookingId)"`
- B. `ReturnValues="ALL_NEW"`, to see the complete item
- C. `ConditionExpression="attribute_exists(bookingId)"`
- D. `ReturnConsumedCapacity="TOTAL"`, to detect new items

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** `UpdateItem` creates an item if the key doesn't exist, and the condition `attribute_exists` makes such a call fail with `ConditionalCheckFailedException`. With `attribute_not_exists`, only wrong booking numbers would be accepted. `ReturnValues` shows the item after it has already been created. The consumed capacity tells how much the write cost, not whether the booking existed.

</details>

## Question 25

**Domain:** Troubleshooting and Optimization
**Topic:** Partition limits
**Day:** 24

A table in provisioned mode has 12,000 RCUs and stores electricity prices. The partition key is the name of the market area. One area is read 5,000 times per second with strongly consistent reads, and its item is 2 KB. These reads are throttled, although the table uses less than half of its capacity. Prices that are two seconds old are acceptable.

What explains the throttling?

- A. A strongly consistent read of 2 KB uses 2 read units each time
- B. A single partition delivers at most 3,000 read units per second
- C. Strongly consistent reads are limited to half of a table's capacity
- D. A table in provisioned mode can't exceed 4,000 reads per second

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Each read uses 1 unit, so one key needs 5,000 units per second, but a partition can deliver only 3,000, whatever the table's total is. An item of 2 KB rounds up to 4 KB, which is 1 unit and not 2. There is no rule that reserves half of the capacity for another type of read. Provisioned tables can serve far more reads if they are spread over many keys.

</details>

## Question 26

**Domain:** Security
**Topic:** Placeholders for personal data
**Day:** 13

A travel insurer writes letters with a model on Amazon Bedrock. The claimant's name and policy number must appear in the finished letter, but they must never be sent to the model.

What should the developer do?

- A. Attach a guardrail that masks both values in the prompt and in the model's answer
- B. Replace both values with placeholders before the call, and insert them into the answer
- C. Encrypt both values with AWS KMS before the call, and let the model decrypt them
- D. Set the data retention mode to `none`, and send both values in the system prompt

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Because the application replaces the values before the call, the model never receives them, and the application can still complete the letter afterwards. A guardrail that masks them doesn't put the real values back, so the letter would be incomplete. A model can't call AWS KMS or decrypt a value. The retention mode `none` controls what is stored after a request, but the values would still be sent.

</details>

## Question 27

**Domain:** Testing and Deployment
**Topic:** Stuck rollouts
**Day:** 20

A team moves a flight search service from Amazon ECS to Amazon EKS. On ECS, a faulty release went back by itself, because the deployment circuit breaker was on. On EKS, a new release now hangs: the new pods never become ready, the old pods keep serving users, and the deployment's status says `ProgressDeadlineExceeded`.

What should the developer do to return to the earlier version?

- A. Run `kubectl rollout undo` for the deployment
- B. Wait until Kubernetes rolls the deployment back
- C. Lower the deployment's number of replicas to zero
- D. Delete the readiness probe from the manifest

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** A Kubernetes deployment reports `ProgressDeadlineExceeded` but doesn't roll back by itself, so the developer has to run `kubectl rollout undo` or apply the earlier manifest. Waiting changes nothing. With zero replicas, the old pods would stop too, and users would get no answers. Without the readiness probe, the rollout would continue and replace the working pods with faulty ones.

</details>

## Question 28

**Domain:** Development with AWS Services
**Topic:** FIFO parameters
**Day:** 6

A developer changes a ticket system from an SQS standard queue to a FIFO queue. Content-based deduplication is turned off. The code changes only the queue's URL, and `SendMessage` now fails, because required parameters are missing.

Which TWO parameters must each message have? (Select TWO.)

- A. `DelaySeconds`
- B. `MessageGroupId`
- C. `MessageDeduplicationId`
- D. `VisibilityTimeout`
- E. `ReceiptHandle`

<details>
<summary>Answer</summary>

**Answer:** B, C

**Explanation:** A FIFO queue needs `MessageGroupId` to keep the order within a group, and without content-based deduplication it also needs `MessageDeduplicationId` to recognise repeats. `DelaySeconds` is optional on a standard queue, and a FIFO queue sets the delay for the whole queue. `VisibilityTimeout` belongs to the queue or to receiving. `ReceiptHandle` is returned when a message is received and is used to delete it.

</details>

## Question 29

**Domain:** Security
**Topic:** Exceptions within one account
**Day:** 8

A developer knows that, within one AWS account, an allow in the caller's identity-based policy is normally enough. For two kinds of resource, the policy on the resource itself always has a say, so an identity-based allow has no effect unless that policy permits the access or the use of IAM policies.

Which TWO policies are these? (Select TWO.)

- A. The bucket policy of an Amazon S3 bucket
- B. The key policy of an AWS KMS key
- C. The trust policy of an IAM role
- D. The resource-based policy of a Lambda function
- E. The access policy of an Amazon SQS queue

<details>
<summary>Answer</summary>

**Answer:** B, C

**Explanation:** A KMS key can be used through IAM policies only if its key policy allows that, and a role can be assumed only if its trust policy accepts the caller. For a queue, a bucket or a function in the same account, the resource's policy can stay empty, and the identity-based allow is enough. Their policies become necessary for callers from other accounts, or if they contain an explicit deny.

</details>

## Question 30

**Domain:** Troubleshooting and Optimization
**Topic:** SnapStart limits
**Day:** 23

A Java function that quotes travel prices starts slowly, so a developer wants to use SnapStart. The function has provisioned concurrency on the alias `live`, and the alias points to version 12. The developer plans to turn on SnapStart and to test with `$LATEST`.

Which TWO facts must the developer consider? (Select TWO.)

- A. SnapStart works only for published versions, not for `$LATEST`
- B. SnapStart is available only for functions in a VPC
- C. SnapStart needs a memory size of at least 1,769 MB
- D. SnapStart charges Java functions for each snapshot
- E. SnapStart can't be combined with provisioned concurrency

<details>
<summary>Answer</summary>

**Answer:** A, E

**Explanation:** Lambda takes the snapshot when a version is published, so a test with `$LATEST` still shows normal cold starts, and a version with provisioned concurrency can't use SnapStart. There is no minimum of 1,769 MB, which is only the point where a function has one full vCPU. A VPC isn't required. For Java, SnapStart has no additional charge, while Python and .NET functions pay for the snapshot.

</details>
