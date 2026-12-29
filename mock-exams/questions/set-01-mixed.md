# Mock Exam 01: Mixed Domains

## Question 1

**Domain:** Development with AWS Services
**Topic:** Lambda and SQS

A Lambda function processes messages from an Amazon SQS standard queue in batches of 10. When one message fails, the function throws an error and all 10 messages are processed again. The developer wants only the failed messages to be retried.

Which solution meets this requirement?

- A. Set the function's reserved concurrency to 1 so that messages are handled one at a time
- B. Enable `ReportBatchItemFailures` and return the IDs of the failed messages
- C. Add an on-failure destination to the function's asynchronous invocation configuration
- D. Increase the queue's visibility timeout to six times the function timeout

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** With `ReportBatchItemFailures` on the event source mapping, the function returns `batchItemFailures`, and only those messages become visible again. Reserved concurrency limits parallel executions but doesn't change how a batch fails. Asynchronous destinations don't apply, because the event source mapping invokes the function synchronously. A longer visibility timeout helps prevent early redelivery, but the whole batch still fails together.

</details>

## Question 2

**Domain:** Development with AWS Services
**Topic:** DynamoDB concurrency

Two users can edit the same product record in an Amazon DynamoDB table at the same time. The application must reject a save if the item has changed since that user read it, without locking the item while it is being edited.

What should the developer do?

- A. Read the item with `ConsistentRead` set to true immediately before every write operation
- B. Enable DynamoDB Streams and use a Lambda function to reverse conflicting updates
- C. Store a version number and use a `ConditionExpression` that checks it on update
- D. Write the item with `BatchWriteItem` so that both updates are applied in order

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** This is optimistic locking: the update succeeds only if the stored version matches the version that was read, otherwise DynamoDB returns `ConditionalCheckFailedException`. A strongly consistent read still leaves a gap between the read and the write. Reversing changes through a stream happens after the overwrite has been accepted. `BatchWriteItem` doesn't support condition expressions.

</details>

## Question 3

**Domain:** Development with AWS Services
**Topic:** DynamoDB capacity

An application performs 80 strongly consistent reads per second from a DynamoDB table in provisioned mode. Each item is 6 KB.

How many read capacity units (RCUs) are required?

- A. 80
- B. 120
- C. 160
- D. 320

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** One RCU supports one strongly consistent read per second for an item up to 4 KB. A 6 KB item rounds up to 8 KB, which is 2 RCUs, so 80 x 2 = 160. The figure of 80 would apply to eventually consistent reads of the same items. The figure of 120 comes from dividing 6 by 4 without rounding up. The figure of 320 matches transactional reads.

</details>

## Question 4

**Domain:** Development with AWS Services
**Topic:** Event-driven integration

An order service publishes events to Amazon EventBridge. A new analytics service must receive only events where the order total is greater than 500. The order service must not be changed.

Which solution has the LEAST operational overhead?

- A. Create an EventBridge rule with a numeric matching pattern that targets the analytics service
- B. Send every event to an SQS queue and have the analytics service delete the ones it doesn't need
- C. Invoke a Lambda function for every event and forward the matching events to the analytics service
- D. Create an SNS topic for large orders and publish to it from the order service

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** EventBridge event patterns support numeric matching on event content, so the rule does the filtering without custom code. The queue and Lambda approaches both work but add code and process events that aren't needed. Publishing to a new SNS topic requires a change to the order service.

</details>

## Question 5

**Domain:** Development with AWS Services
**Topic:** API Gateway

A developer uses an Amazon API Gateway REST API with a Lambda proxy integration. The function runs successfully, but clients receive a 502 Bad Gateway response.

What is the MOST likely cause?

- A. The client exceeded the usage plan's request quota
- B. The function returned an object in the wrong response format
- C. The API's resource policy denied the caller's request
- D. The stage's throttling limits were set too low

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** A Lambda proxy integration must return the expected structure, including `statusCode` and a string `body`. A malformed response produces a 502 even if the function finishes without an error. Exceeding a quota or a throttling limit returns 429, and a resource policy denial returns 403.

</details>

## Question 6

**Domain:** Development with AWS Services
**Topic:** Amazon Bedrock

A developer is adding text summarisation to a Python application that runs on Lambda. The solution must use a managed foundation model and make it easy to switch models with minimal code changes.

Which approach should the developer use?

- A. Package an open-source model in a Lambda layer and load it during initialisation
- B. Host a model on Amazon EC2 instances behind an Application Load Balancer
- C. Call the Amazon Bedrock Runtime `Converse` API by using the AWS SDK
- D. Call the Amazon Bedrock `ListFoundationModels` API with the source text

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The `Converse` API gives a consistent request and response format across the Bedrock models that support it, so switching is mostly a change of model ID. Packaging a model in a layer or hosting it on EC2 isn't a managed model, and both add operational work. `ListFoundationModels` returns information about models and doesn't run inference.

</details>

## Question 7

**Domain:** Security
**Topic:** IAM policy evaluation

An IAM role has an identity-based policy that allows `s3:GetObject` on every object in a bucket. The bucket policy, in the same account, contains an explicit deny for that role on the `finance/` prefix.

What happens when the role requests `finance/report.csv`?

- A. Access is allowed, because identity-based policies are evaluated first
- B. Access is allowed, because the role and the bucket are in the same account
- C. Access is denied, because S3 ignores identity-based policies when a bucket policy exists
- D. Access is denied, because an explicit deny overrides any allow

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** An explicit deny in any applicable policy always wins. The order of evaluation doesn't let an identity-based allow override it. Being in the same account means that an allow in either policy can be enough, but only when nothing denies the request. S3 evaluates identity-based and bucket policies together, so it doesn't ignore either one.

</details>

## Question 8

**Domain:** Security
**Topic:** Cognito

A mobile application lets users sign in with a username and password. After sign-in, each user must upload files directly to Amazon S3 by using temporary AWS credentials.

Which combination of Amazon Cognito features should the developer use?

- A. A user pool for sign-in and an identity pool for AWS credentials
- B. An identity pool for sign-in and a user pool for AWS credentials
- C. A user pool with a Lambda trigger that returns an IAM user's access keys
- D. A user pool only, with its ID token passed to S3 as the credential

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** User pools authenticate users and issue JWTs. Identity pools exchange those tokens for temporary AWS credentials. Reversing the two gives each the other's job. Returning IAM user keys exposes long-term credentials. S3 requests must be signed with AWS credentials, so S3 doesn't accept an ID token directly.

</details>

## Question 9

**Domain:** Security
**Topic:** KMS envelope encryption

An application must encrypt 200 MB files locally before storing them. The company requires the use of an AWS KMS key.

Which approach should the developer use?

- A. Call the KMS `Encrypt` API with the whole file as the plaintext
- B. Call `GenerateDataKey`, encrypt locally, and store the encrypted data key with the file
- C. Call `GenerateDataKey`, encrypt locally, and store the plaintext data key with the file
- D. Export the KMS key material and use it to encrypt the file on the application server

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** This is envelope encryption: use the plaintext data key locally, discard it, and keep only the encrypted copy with the file. The `Encrypt` API accepts at most 4,096 bytes for a symmetric key. Storing the plaintext data key beside the file defeats the encryption. Key material for a symmetric KMS key can't be exported from KMS.

</details>

## Question 10

**Domain:** Security
**Topic:** Secrets management

An application uses a database password for Amazon RDS. The password must be encrypted and rotated automatically every 30 days with the LEAST custom code.

Which service should the developer use?

- A. AWS Systems Manager Parameter Store with a `SecureString` parameter
- B. AWS AppConfig with a freeform configuration profile
- C. AWS Secrets Manager with rotation enabled
- D. Lambda environment variables encrypted with a KMS key

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Secrets Manager has built-in rotation support for Amazon RDS credentials. Parameter Store encrypts `SecureString` values but has no native rotation. AppConfig is designed for deploying application configuration and feature flags. Encrypted environment variables would need a custom process to rotate the value and update the function.

</details>

## Question 11

**Domain:** Security
**Topic:** AI service security

A company is building an agent that uses Amazon Bedrock and can call internal tools, including one that issues refunds. The security team wants to limit the damage that a prompt injection attack could cause.

Which actions should the developer take? (Select TWO.)

- A. Give the agent's execution role permissions only for the tools it needs
- B. Raise the model's temperature so that its responses are less predictable
- C. Log complete prompts, including customer details, to a shared log group
- D. Require a person to approve each refund before the tool runs
- E. Tell the model in the system prompt never to issue an incorrect refund

<details>
<summary>Answer</summary>

**Answer:** A, D

**Explanation:** Least-privilege tool access limits what a manipulated agent can reach, and human approval stops a sensitive action from completing automatically. Temperature affects how varied the output is and isn't a security control. Logging full prompts to a shared location creates a new data exposure. A system prompt instruction can itself be bypassed by injection, so it can't be relied on to enforce a limit.

</details>

## Question 12

**Domain:** Testing and Deployment
**Topic:** CodeDeploy for Lambda

A team wants to release a new Lambda function version by sending it 10% of traffic for five minutes, then all remaining traffic if no alarms are raised.

Which AWS CodeDeploy deployment configuration should the team use?

- A. `CodeDeployDefault.LambdaLinear10PercentEvery1Minute`
- B. `CodeDeployDefault.LambdaAllAtOnce`
- C. `CodeDeployDefault.LambdaLinear10PercentEvery10Minutes`
- D. `CodeDeployDefault.LambdaCanary10Percent5Minutes`

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** A canary deployment shifts traffic in two steps: here, 10% first and the other 90% five minutes later. The linear configurations keep adding 10% at each interval. All-at-once moves all the traffic immediately.

</details>

## Question 13

**Domain:** Testing and Deployment
**Topic:** CodeBuild

A CodeBuild project must run unit tests and stop before packaging if any test fails. The developer is writing the `buildspec.yml` file.

Where should the test command go so that a failure prevents the package command in the `build` phase from running?

- A. In the `post_build` phase
- B. In the `pre_build` phase
- C. In the `artifacts` section
- D. In the `cache` section

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** If a command in `pre_build` fails, CodeBuild doesn't run the `build` phase. The `post_build` phase comes after `build`, so packaging would already have been attempted. The `artifacts` and `cache` sections describe files to upload or reuse and don't run test commands.

</details>

## Question 14

**Domain:** Testing and Deployment
**Topic:** ECS IAM roles

An Amazon ECS task on AWS Fargate starts successfully and its image is pulled from Amazon ECR. The application code then receives an `AccessDenied` error when it reads from a DynamoDB table.

What should the developer change?

- A. Add DynamoDB permissions to the task role
- B. Add DynamoDB permissions to the task execution role
- C. Add DynamoDB permissions to the ECS service-linked role
- D. Add an inbound rule for DynamoDB to the task's security group

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Application code in the container uses the task role. The task execution role is used by the ECS agent for work such as pulling images and sending logs, which is already succeeding. The service-linked role lets ECS manage resources on your behalf. A security group problem would normally cause a timeout and not an `AccessDenied` response.

</details>

## Question 15

**Domain:** Testing and Deployment
**Topic:** CloudFormation

A developer needs to update a production CloudFormation stack and must know beforehand whether any resource will be replaced.

What should the developer do?

- A. Run drift detection on the stack
- B. Validate the template with `validate-template`
- C. Create and review a change set
- D. Enable termination protection on the stack

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** A change set lists the proposed changes and shows whether each resource would be replaced, before anything is applied. Drift detection compares the deployed resources with the current template. `validate-template` checks only the template's syntax. Termination protection stops the stack from being deleted and says nothing about an update.

</details>

## Question 16

**Domain:** Testing and Deployment
**Topic:** AWS SAM

A developer wants to test an API Gateway and Lambda application on a laptop by sending HTTP requests to it before deploying.

Which AWS SAM CLI command should the developer use?

- A. `sam local invoke`
- B. `sam local start-api`
- C. `sam validate`
- D. `sam deploy --guided`

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** `sam local start-api` runs a local HTTP server that maps the API routes to the functions. `sam local invoke` runs a function once with an event and provides no HTTP endpoint. `sam validate` checks the template. `sam deploy --guided` deploys the application to AWS.

</details>

## Question 17

**Domain:** Troubleshooting and Optimization
**Topic:** AWS X-Ray

A developer adds a customer tier to AWS X-Ray traces and must be able to search for traces by that value with a filter expression.

How should the developer record the value?

- A. As metadata on a subsegment
- B. As a sampling rule attribute
- C. As the name of the segment
- D. As an annotation on a subsegment

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Annotations are key-value pairs that X-Ray indexes for use with filter expressions. Metadata is stored with the trace but isn't indexed. Sampling rules decide which requests are recorded. A segment name identifies the service, so using it for customer tiers would distort the service map.

</details>

## Question 18

**Domain:** Troubleshooting and Optimization
**Topic:** Lambda cold starts

A Python Lambda function behind an API has a steady, predictable peak every weekday morning. Users report slow responses at the start of the peak because of cold starts. Latency must be consistently low during the peak.

What should the developer do?

- A. Schedule provisioned concurrency to scale up before the peak
- B. Set reserved concurrency to the expected number of peak requests
- C. Increase the function timeout to the maximum allowed value
- D. Invoke the function asynchronously from the API during the peak

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Provisioned concurrency keeps execution environments initialised, and Application Auto Scaling can schedule it for a known peak. Reserved concurrency sets aside and caps capacity but doesn't initialise anything in advance. A longer timeout doesn't affect startup time. Asynchronous invocation hides the delay by no longer returning the function's result to the user.

</details>

## Question 19

**Domain:** Troubleshooting and Optimization
**Topic:** DynamoDB performance

A DynamoDB table uses the order date as its partition key. On busy days, writes are throttled even though the table's total consumed capacity is well below its provisioned capacity.

What is the BEST long-term fix?

- A. Switch the application to strongly consistent reads
- B. Add a DynamoDB Accelerator (DAX) cluster for the table
- C. Use a partition key with many distinct, evenly used values
- D. Replace the application's `Query` operations with `Scan` operations

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** All of a day's writes go to the same partition key value, which creates a hot partition. A high-cardinality key spreads the load. Consistent reads affect reads and not writes. DAX speeds up reads, but writes still go through to the same partition. Scans would consume more read capacity and leave the write pattern unchanged.

</details>

## Question 20

**Domain:** Troubleshooting and Optimization
**Topic:** Idempotency

A payment function processes messages from an SQS standard queue. Occasionally a customer is charged twice for one order, although only one message was sent.

Which changes would help prevent this? (Select TWO.)

- A. Enable long polling by setting the receive wait time to 20 seconds
- B. Record processed order IDs with a DynamoDB conditional write
- C. Reduce the message retention period on the queue to one minute
- D. Increase the maximum receive count in the queue's redrive policy
- E. Set the visibility timeout longer than the time needed to process a message

<details>
<summary>Answer</summary>

**Answer:** B, E

**Explanation:** Standard queues deliver at least once, so the consumer must be idempotent, and a conditional write lets it detect an order it has already handled. A visibility timeout that outlasts processing prevents a message from reappearing while it is still being worked on. Long polling reduces empty responses. A shorter retention period risks losing orders. A higher receive count allows more retries, not fewer.

</details>

