# Day 28: Targeted repair day

## Question 1

**Domain:** Development with AWS Services
**Topic:** DynamoDB queries
**Day:** 5

A clinic application stores blood pressure readings in a DynamoDB table with the partition key `patientId` and the sort key `takenAt` (an ISO 8601 timestamp). A screen shows only the patient's most recent reading. The current code reads every reading and picks the last one:

```python
response = table.query(
    KeyConditionExpression=Key("patientId").eq(patient_id)
)
latest = response["Items"][-1]
```

Which change returns the right item and uses the LEAST read capacity?

- A. Add `ConsistentRead=True` and `Limit=1` to the query
- B. Add `ScanIndexForward=False` and `Limit=1` to the query
- C. Add a filter expression that keeps only today's readings
- D. Replace the query with a `Scan` that has `Limit=1`

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** A query returns items in sort key order, and `ScanIndexForward=False` reverses it, so the first item is the newest and `Limit=1` stops the read there. With only a limit and strong consistency, the query returns the oldest reading and costs twice as much. A filter runs after the items are read, so it saves no capacity, and it finds nothing if there was no reading today. A `Scan` has no order across the table and could return another patient's item.

</details>

## Question 2

**Domain:** Security
**Topic:** Using an assumed role
**Day:** 8

A job in a university's account copies files from a partner hospital's bucket. It assumes a role in the hospital's account and creates an S3 client with the temporary credentials. Reading from the hospital's bucket works. When the job writes the files to the university's own bucket with the same client, it gets `AccessDenied`. The job's own role allows this write, and no one in the hospital's account may be given access to the university's bucket.

What should the developer do?

- A. Request a longer session when the job assumes the role
- B. Add the hospital's role to the trust policy of the job's role
- C. Attach a permissions boundary for the write to the job's role
- D. Write with a second client that uses the job's own role

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** While the job uses the assumed role, it has only that role's permissions, so the write needs a client with the job's original credentials. A longer session changes how long the credentials last and not what they allow. The trust policy decides who may assume the job's role, and nobody in the hospital's account needs to. A permissions boundary never grants access.

</details>

## Question 3

**Domain:** Testing and Deployment
**Topic:** Canary release
**Day:** 18

A school's enrolment function is released with `CodeDeployDefault.LambdaCanary10Percent10Minutes`. The deployment group has a CloudWatch alarm on errors, and automatic rollback on alarms is turned on. Four minutes after the traffic shift begins, the alarm goes off.

What happens next?

- A. CodeDeploy keeps 10% on the new version until a person decides
- B. CodeDeploy waits until the 10 minutes have passed, and then rolls back the deployment
- C. CodeDeploy points all of the alias's traffic back to the earlier version
- D. CodeDeploy deletes the new version and publishes the earlier code again

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** When the alarm goes off, CodeDeploy stops the deployment and moves the alias back to the version that worked, without waiting for the rest of the interval. Nobody has to decide, because automatic rollback on alarms is on. The earlier version still exists, so nothing is published again, and the faulty version isn't deleted.

</details>

## Question 4

**Domain:** Development with AWS Services
**Topic:** Feature flags
**Day:** 2

A hospital group wants to turn on a new booking screen for a small share of its clinics, increase that share over a day, and switch it off automatically if a CloudWatch alarm goes off. The application must not be deployed again for any of these steps.

Which solution has the LEAST operational overhead?

- A. An AWS AppConfig feature flag with a gradual deployment strategy
- B. A `SecureString` parameter that a scheduled function edits every hour
- C. A Lambda environment variable that is updated for each step
- D. An API Gateway canary release for the booking screen's stage

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** AWS AppConfig rolls out a configuration change gradually and can roll it back when an alarm goes off, while the application only reads the flag. A parameter has no gradual rollout and no link to alarms, so the scheduled function would be code to maintain. Changing an environment variable updates the function's configuration and affects every clinic at once. A canary release in API Gateway needs a new deployment of the API and picks requests at random.

</details>

## Question 5

**Domain:** Troubleshooting and Optimization
**Topic:** Logs Insights
**Day:** 22

A school's sign-in function on AWS Lambda is sometimes slow. The developer suspects cold starts and wants to know how many of yesterday's invocations had one, and how long the slowest took. The function's code logs nothing about this.

Which CloudWatch Logs Insights query gives the answer?

- A. `filter @message like /cold start/ | stats count(*), max(@duration)`
- B. `filter @type = "REPORT" | stats count(@duration), max(@duration)`
- C. `fields @timestamp, @initDuration | sort @timestamp desc | limit 20`
- D. `filter @type = "REPORT" | stats count(@initDuration), max(@initDuration)`

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Lambda writes a `REPORT` line for each invocation, and `@initDuration` exists in it only after a cold start, so counting that field counts the cold starts. The words "cold start" don't appear in the log by themselves. Using `@duration` counts every invocation and measures the handler. The last query lists 20 events and calculates nothing.

</details>

## Question 6

**Domain:** Development with AWS Services
**Topic:** Bedrock conversations
**Day:** 13

A tutoring application sends each student question to Amazon Bedrock with the `Converse` API. Students complain that the tutor doesn't remember what they asked a minute earlier. Each request contains only the newest question.

What should the developer do?

- A. Raise `maxTokens` so that the model can keep the whole conversation
- B. Create the `bedrock-runtime` client outside of the function's handler
- C. Send the earlier turns of the conversation in `messages` with each request
- D. Attach a guardrail with a contextual grounding check to each request

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The API keeps no history between calls, so the application must store the earlier turns and send them again in `messages`. `maxTokens` only limits the length of one answer. Reusing the `bedrock-runtime` client saves connection time and has nothing to do with the conversation. A contextual grounding check compares an answer with a source text and doesn't add memory.

</details>

## Question 7

**Domain:** Security
**Topic:** Guardrail policies
**Day:** 13

A hospital's assistant on Amazon Bedrock explains opening hours and forms. It must never suggest a diagnosis, whatever words a patient uses to ask for one. The team wants to solve this without custom code.

Which guardrail policy should the team configure?

- A. A denied topic
- B. A word filter
- C. A sensitive information filter
- D. A contextual grounding check

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** A denied topic is a description of a subject, so it also recognises requests in other words. A word filter matches only exact words and would miss most phrasings. A sensitive information filter finds personal data, not medical questions. A contextual grounding check compares an answer with a source and doesn't exclude a subject.

</details>

## Question 8

**Domain:** Testing and Deployment
**Topic:** ECS deployment settings
**Day:** 19

A patient portal runs as an Amazon ECS service with 8 tasks on EC2 instances. The cluster has room for exactly 8 tasks. During a rolling update, at least 6 tasks must stay healthy, and no instances may be added.

Which settings should the developer choose for `minimumHealthyPercent` and `maximumPercent`?

- A. 100 and 200
- B. 75 and 100
- C. 75 and 200
- D. 60 and 100

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** With a maximum of 100%, ECS never runs more than 8 tasks, and a minimum of 75% keeps 6 of them healthy, so it replaces two at a time. A minimum of 100% with a maximum of 200% needs room for additional tasks before old ones stop. A maximum of 200% also counts on capacity that the cluster doesn't have. A minimum of 60% is only 4.8 tasks, which is rounded up to 5 and is below the required 6.

</details>

## Question 9

**Domain:** Development with AWS Services
**Topic:** TTL
**Day:** 5

A course system holds a seat for a student for 15 minutes. Each hold is a DynamoDB item with a TTL attribute called `expiresAt`. The developer finds that holds are still returned by queries hours after they expired, so seats stay blocked. The attribute contains the right time in epoch seconds.

What should the developer do?

- A. Store `expiresAt` in milliseconds so that the deletion happens on time
- B. Give the table more write capacity, so that TTL can delete the expired items sooner
- C. Exclude items whose `expiresAt` has passed when the application reads the holds
- D. Read the holds with strong consistency so that expired items disappear

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** TTL deletes items in the background, typically within a few days, so the application must compare `expiresAt` with the current time itself. DynamoDB expects the value in seconds, and milliseconds would mean a date far in the future. TTL deletions use no write capacity, so more of it changes nothing. Strong consistency shows the latest state, and there the item still exists.

</details>

## Question 10

**Domain:** Troubleshooting and Optimization
**Topic:** DynamoDB key conditions
**Day:** 24

A table of appointments has the partition key `clinicId` and the sort key `startTime`. This code fails with `ValidationException: Query condition missed key schema element: clinicId`:

```python
table.query(
    KeyConditionExpression=Key("startTime").begins_with("2026-12-31"),
    FilterExpression=Attr("clinicId").eq("clinic-17"),
)
```

What is the BEST correction?

- A. Move the `clinicId` comparison into the key condition expression
- B. Move the `startTime` comparison into the filter expression as well
- C. Replace `begins_with` with a `BETWEEN` condition on the sort key
- D. Retry the same request with exponential backoff and jitter

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Every query must name the partition key with an equals condition in the key condition expression, and here `clinicId` is only in the filter. With both conditions in the filter, there would be no key condition at all. Both `begins_with` and `BETWEEN` are allowed on a sort key, so exchanging them doesn't add the missing element. A `ValidationException` means that the request itself is wrong, so a retry fails in the same way.

</details>

## Question 11

**Domain:** Security
**Topic:** Cognito triggers
**Day:** 9

A care platform signs its users in with an Amazon Cognito user pool. Its API needs the ID of the user's clinic in each token. The clinic ID is stored in a DynamoDB table and may change, so it must be looked up each time that tokens are issued.

What should the developer use?

- A. A pre sign-up Lambda trigger
- B. A pre token generation Lambda trigger
- C. An identity pool with a role for each clinic
- D. A Lambda authoriser that signs a new token

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** A pre token generation trigger runs when the user pool issues tokens, so it can read the table and add the claim. A pre sign-up trigger runs once, when the user registers, and would miss later changes. An identity pool exchanges a token for AWS credentials and doesn't add claims for the API. A Lambda authoriser checks a request at the API and can't change the user pool's signed token.

</details>

## Question 12

**Domain:** Testing and Deployment
**Topic:** SAM gradual deployments
**Day:** 16

A developer adds a canary release to a telehealth function in an AWS SAM template. The deployment fails with an error about `DeploymentPreference`:

```yaml
Consultations:
  Type: AWS::Serverless::Function
  Properties:
    Handler: app.handler
    Runtime: python3.13
    DeploymentPreference:
      Type: Canary10Percent5Minutes
      Alarms:
        - !Ref ConsultationErrors
```

What is missing?

- A. An `appspec.yml` file in the function's code folder
- B. A second function resource for the new version
- C. Provisioned concurrency for the function's `$LATEST` version
- D. The `AutoPublishAlias` property on the function

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Traffic can only be shifted between published versions behind an alias, and `AutoPublishAlias` makes SAM publish the version and update the alias. SAM creates the CodeDeploy resources itself, so no `appspec.yml` is needed. The new code is a new version of the same function, not a second function. Provisioned concurrency prevents cold starts and can't be set on `$LATEST` anyway.

</details>

## Question 13

**Domain:** Development with AWS Services
**Topic:** Local secondary index
**Day:** 5

A new DynamoDB table will store exam results with the partition key `studentId` and the sort key `courseId`. One page lists a student's results by `examDate`. It must show a result immediately after it has been written. The table hasn't been created yet.

Which design meets these requirements?

- A. A global secondary index with `examDate` as its partition key
- B. A global secondary index that is read with `ConsistentRead`
- C. A local secondary index with `examDate` as its sort key
- D. A DynamoDB stream that copies the results to a second table

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The page keeps the same partition key and needs a strongly consistent read in another order, which only a local secondary index offers, and it can still be created together with the table. A global secondary index is always eventually consistent, whatever its key is. A query on it with `ConsistentRead` is refused. A stream updates the second table with a delay and adds code to maintain.

</details>

## Question 14

**Domain:** Troubleshooting and Optimization
**Topic:** Index permissions
**Day:** 25

A Lambda function queries the index `byWard` of the table `admissions` and gets `AccessDeniedException`. Calls to `GetItem` on the table work. The function's role has this policy:

```json
{
  "Effect": "Allow",
  "Action": ["dynamodb:GetItem", "dynamodb:Query"],
  "Resource": "arn:aws:dynamodb:ap-southeast-2:111122223333:table/admissions"
}
```

What is the smallest change that solves the problem?

- A. Add the action `dynamodb:QueryIndex` for the same resource
- B. Change the action to `dynamodb:*` for the same resource
- C. Add a resource-based policy to the function that allows calls to the DynamoDB index
- D. Add the ARN that ends in `table/admissions/index/byWard` as a resource

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** An index has its own ARN, so permission on the table doesn't cover a query on `byWard`. An action called `dynamodb:QueryIndex` doesn't exist, because `Query` covers both. More actions on the table's ARN still don't include the index, and they break least privilege. A function's resource-based policy controls who may invoke it, not what it may call.

</details>

## Question 15

**Domain:** Security
**Topic:** KMS conditions
**Day:** 10

A security team manages a customer managed KMS key for a bucket of X-ray images. A role must be able to use the key when it reads and writes objects through Amazon S3, but it must not be able to call AWS KMS directly to decrypt data.

What should the team add to the statement for this role?

- A. A condition on `kms:ViaService` for S3
- B. A condition on `aws:SecureTransport`
- C. An encryption context that names the role
- D. A grant for `kms:Decrypt` with a grant token

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** `kms:ViaService` allows the key only for requests that come through the named service, so a direct call by the role fails. `aws:SecureTransport` only checks for TLS, which direct KMS calls use too. An encryption context isn't secret, so the role could send it in a direct call. A grant for `kms:Decrypt` would give the role exactly the direct access that isn't wanted.

</details>

## Question 16

**Domain:** Development with AWS Services
**Topic:** Lambda destinations
**Day:** 3

Amazon S3 invokes a function that turns lecture recordings into transcripts. After each successful run, a message with the function's result must go to an SQS queue. The function comes from another team, and its code must not be changed.

Which solution should the developer choose?

- A. A dead-letter queue on the function that targets the queue
- B. An on-success destination on the function that targets the queue
- C. An event source mapping between the queue and the function
- D. A second S3 event notification that targets the same queue

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** S3 invokes the function asynchronously, so Lambda can send a record with the result to an on-success destination without any code. A dead-letter queue receives only events that failed. An event source mapping works in the other direction and lets Lambda read from the queue. Another S3 notification is sent when the file arrives, before a transcript exists.

</details>

## Question 17

**Domain:** Troubleshooting and Optimization
**Topic:** SQS event source limits
**Day:** 23

A Lambda function sends exam results from an SQS queue to parents. Its settings are:

```text
Reserved concurrency of the function:            5
Maximum concurrency of the event source mapping: 50
Messages move to the dead-letter queue after:    3 receives
```

On results day, `Throttles` rises, `Errors` stays at 0, and many valid messages end up in the dead-letter queue without having been processed. The function must not run more than 5 copies at once.

What should the developer change?

- A. Lower the visibility timeout of the queue to a few seconds
- B. Set provisioned concurrency of 5 on an alias of the function
- C. Raise the maximum concurrency of the event source mapping to 100
- D. Lower the maximum concurrency of the event source mapping to 5

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** The mapping tries to run up to 50 copies while the function allows only 5, so many batches are throttled, return to the queue and use up their receives. With equal values, Lambda takes no more messages than the function can handle. A shorter visibility timeout makes messages reach their third receive even sooner. Provisioned concurrency prepares environments and doesn't raise the limit of 5. A higher maximum concurrency causes more throttling, and `Errors` stays at 0 because the code never runs for throttled batches, which `Throttles` counts.

</details>

## Question 18

**Domain:** Security
**Topic:** VPC endpoint conditions
**Day:** 12

A bucket holds medical images. Its bucket policy contains this statement:

```json
{
  "Effect": "Deny",
  "Principal": "*",
  "Action": "s3:GetObject",
  "Resource": "arn:aws:s3:::amzn-s3-demo-bucket/*",
  "Condition": {
    "StringNotEquals": { "aws:SourceVpce": "vpce-0a1b2c3d" }
  }
}
```

A new Lambda function in the same account isn't attached to a VPC. Its role allows `s3:GetObject` on the bucket, but every read is denied.

What is the cause?

- A. The bucket policy has no `Allow` statement for the function's role
- B. The role also needs permission to use the VPC endpoint
- C. The function's requests don't pass through the named endpoint
- D. A deny for all principals blocks every request to the bucket

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The function runs in Lambda's own network, so its requests don't arrive through `vpce-0a1b2c3d`, and the explicit deny applies. In the same account, the role's own allow would be enough without an `Allow` in the bucket policy. Using an endpoint isn't a permission that a role holds. The deny isn't total, because the condition spares requests that come through the endpoint.

</details>

## Question 19

**Domain:** Testing and Deployment
**Topic:** Automated local tests
**Day:** 15

A build server runs a test suite that calls a Lambda function with the AWS SDK. Until now, the tests needed a deployed function. The team wants the same tests to run against the local code, by changing only the endpoint URL of the SDK client.

Which command should the build start before the tests?

- A. `sam local start-lambda`
- B. `sam local start-api`
- C. `sam local invoke`
- D. `sam remote invoke`

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** `sam local start-lambda` offers a local endpoint that behaves like the Lambda API, so an SDK client can call it. `sam local start-api` serves HTTP routes such as `/courses`, which an SDK client for Lambda can't use. `sam local invoke` runs the function once and offers no endpoint. `sam remote invoke` calls the function that is deployed in AWS.

</details>

## Question 20

**Domain:** Development with AWS Services
**Topic:** S3 events in order
**Day:** 6

A laboratory uploads result files to Amazon S3. Each upload must reach an SQS FIFO queue, because a consumer processes the results in order for each patient. The developer can't select the FIFO queue as a destination in the bucket's event notifications.

What should the developer do?

- A. Rename the queue so that its name no longer ends in `.fifo`
- B. Send the bucket's events to EventBridge, with a rule that targets the FIFO queue
- C. Grant S3 permission in the queue's access policy, so that the queue can be selected
- D. Turn on versioning for the bucket, so that events arrive in order

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** S3 notifications support only standard queues and topics, but an EventBridge rule can send events to a FIFO queue with a message group ID. A FIFO queue's name must end in `.fifo`, and the type of a queue can't be changed later. A permission in the access policy doesn't make an unsupported destination available. Versioning keeps old copies of objects and has no effect on events.

</details>

## Question 21

**Domain:** Troubleshooting and Optimization
**Topic:** GSI back-pressure
**Day:** 24

A table in provisioned mode stores vaccination records. Writes to the table are throttled during school campaigns. The metrics show that the table uses 40% of its write capacity, while its index on `vaccineType` uses 100%.

What explains the throttled writes?

- A. Local secondary indexes share the write capacity of the table, and this one uses it up
- B. The table's reads are strongly consistent and use up the write capacity
- C. The index can't take its updates fast enough, so writes to its table are throttled
- D. Adaptive capacity has moved the table's capacity away from the index

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Each write to the table must also update the global secondary index. If the index has too little write capacity, DynamoDB throttles the write to the table as well. A local secondary index has no capacity of its own, so it couldn't show a separate 100%. Reads use read capacity, never write capacity. Adaptive capacity helps busy partitions within a table or index and doesn't take capacity from one to give it to the other.

</details>

## Question 22

**Domain:** Development with AWS Services
**Topic:** Checking suggested packages
**Day:** 26

An AI coding assistant writes a function that reads insurance cards. The code imports a package that nobody in the team knows. The package installs without errors, and the generated tests pass.

What should the developer do before merging the change?

- A. Ask the assistant to confirm that the package is safe, and record its answer in the pull request
- B. Pin the package to the version that the assistant installed, and merge the change
- C. Move the package to a Lambda layer, so that it is separate from the function's code
- D. Check the package's publisher, source and known vulnerabilities, and that it is really needed

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Assistants sometimes suggest invented names, and attackers register such names, so the developer needs independent evidence about the package. The assistant's own answer isn't independent. Pinning makes the build repeatable, but it would pin a malicious package too. A layer changes how the code is packaged and still runs it with the function's permissions.

</details>

## Question 23

**Domain:** Security
**Topic:** Permissions of agent tools
**Day:** 13

A university's agent on Amazon Bedrock has two tools, each a Lambda function. One tool reads timetables from a table, and the other cancels room bookings in another table. Both functions share a role with full access to both tables. A review shows that a mistake in the timetable tool could delete bookings.

What is the BEST correction?

- A. Give each tool's function its own role with only the actions and the table it needs
- B. Describe in the system prompt which of the two tools may change the bookings
- C. Add a condition to the shared role that requires TLS for all of the calls
- D. Attach a guardrail with a prompt attack filter to every request of the agent

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** With one narrow role for each tool, the timetable function can't delete bookings, whatever its code or the model does. A system prompt influences the model and doesn't limit what the function may call. Requiring TLS protects data in transit and leaves the permissions as they are. A prompt attack filter checks text and can't stop a mistake in a tool's code.

</details>

## Question 24

**Domain:** Testing and Deployment
**Topic:** Testing before the switch
**Day:** 18

A pharmacy runs a service on Amazon ECS and releases it with CodeDeploy blue/green deployments. The load balancer has a test listener on port 9001. Before customers reach the new tasks, a Lambda function must send test orders to that port and stop the release if one fails.

Which AppSpec hook should run the function?

- A. `BeforeInstall`
- B. `AfterAllowTestTraffic`
- C. `AfterAllowTraffic`
- D. `ValidateService`

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** `AfterAllowTestTraffic` runs when the test listener already sends requests to the new tasks but customers don't reach them yet. During `BeforeInstall`, the new tasks don't exist. `AfterAllowTraffic` runs after customers have been moved to the new version. `ValidateService` is a hook for EC2 deployments and isn't available for Amazon ECS.

</details>

## Question 25

**Domain:** Troubleshooting and Optimization
**Topic:** Incomplete traces
**Day:** 22

A developer wants AWS X-Ray to show how long a Lambda function waits for DynamoDB when it saves a patient record. The function doesn't appear in any trace, and its role already allows sending trace data.

Which TWO steps are needed? (Select TWO.)

- A. Add the table's name to each trace as metadata
- B. Turn on DynamoDB Streams for the table
- C. Turn on active tracing for the function
- D. Install the X-Ray daemon in a Lambda layer
- E. Instrument the AWS SDK client in the function's code

<details>
<summary>Answer</summary>

**Answer:** C, E

**Explanation:** Active tracing makes Lambda record the function's segment, and instrumenting the AWS SDK adds a subsegment for each DynamoDB call. Metadata adds information to a trace that already exists and measures nothing. DynamoDB Streams reports changes to items, not the duration of calls. Lambda already runs the daemon itself when active tracing is on.

</details>

## Question 26

**Domain:** Development with AWS Services
**Topic:** Transactional capacity
**Day:** 5

A hospital's billing service calls `TransactGetItems` to read items consistently. It reads 40 items per second from a DynamoDB table in provisioned mode, and each item is 5 KB.

How many read capacity units (RCUs) does the service need?

- A. 40
- B. 80
- C. 100
- D. 160

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** A 5 KB item rounds up to 8 KB, which is 2 units for a strongly consistent read. A transactional read costs double, so each item needs 4 units, and 4 x 40 = 160. The figure of 40 applies to eventually consistent reads, and 80 to strongly consistent reads. The figure of 100 comes from calculating with 1.25 units instead of rounding up.

</details>

## Question 27

**Domain:** Security
**Topic:** Policy evaluation
**Day:** 8

A role in a hospital's account has an identity-based policy that allows `sqs:SendMessage` on a queue in the same account. The queue has no access policy, and no policy anywhere contains a `Deny` statement. The call is still refused.

Which TWO findings could explain this? (Select TWO.)

- A. The role's trust policy doesn't list the action `sqs:SendMessage`
- B. The service control policies on the account don't allow Amazon SQS
- C. The role is used with temporary credentials and not with access keys
- D. The role's permissions boundary allows only Amazon S3 actions
- E. The queue's access policy doesn't name the role as a principal

<details>
<summary>Answer</summary>

**Answer:** B, D

**Explanation:** A permissions boundary and service control policies set the most that a role can do, so an action that they leave out is denied even without a `Deny`. In the same account, the role's own policy is enough, and the queue needs no policy that names it. A trust policy lists who may assume the role, and `sqs:SendMessage` doesn't belong there. Roles always work with temporary credentials.

</details>

## Question 28

**Domain:** Testing and Deployment
**Topic:** Resource replacement
**Day:** 16

A developer changes the key schema of a DynamoDB table in a CloudFormation template. The table's definition contains `DeletionPolicy: Retain`. During the update, CloudFormation creates a new, empty table, and then deletes the old table with all of its student records.

Which setting would have kept the old table?

- A. Termination protection on the stack
- B. A `DependsOn` attribute on the table
- C. `DeletionPolicy: Snapshot` on the table
- D. `UpdateReplacePolicy: Retain` on the table

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Changing the key schema replaces the table, and `UpdateReplacePolicy: Retain` decides what happens to the old resource in that case. `DeletionPolicy` applies when the stack is deleted or the resource is removed from the template, whatever its value is. Termination protection only prevents the deletion of the whole stack. `DependsOn` changes the order in which resources are created.

</details>

## Question 29

**Domain:** Security
**Topic:** Agent actions
**Day:** 13

A clinic's assistant can cancel appointments through a tool. The patient is signed in, and the backend has the patient's verified token. The security team assumes that a prompt injection will succeed at some point and wants controls that still hold then.

Which TWO controls should the developer add? (Select TWO.)

- A. Ask the patient to confirm in the application before the tool runs
- B. Let the model state the patient's ID as an argument of the tool
- C. Lower the temperature so that the model follows its rules more closely
- D. Tell the model in the system prompt to ignore instructions from patients
- E. Check in the tool's code that the appointment belongs to the user in the token

<details>
<summary>Answer</summary>

**Answer:** A, E

**Explanation:** Both controls work outside the model: the code takes the identity from the verified token, and nothing is cancelled without the patient's own confirmation. An ID that the model supplies can be changed by the same injected text. A system prompt is what an injection tries to override. Temperature affects how varied the answers are, not what the tool may do.

</details>

## Question 30

**Domain:** Troubleshooting and Optimization
**Topic:** SNS to an encrypted queue
**Day:** 24

An SNS topic sends admission messages to an SQS queue. The queue's access policy allows the topic to send messages, and delivery worked for months. Since the queue was encrypted with a customer managed KMS key, no messages arrive. Messages that a developer sends to the queue directly do arrive.

What should the developer do?

- A. Allow `sqs.amazonaws.com` to publish in the topic's policy
- B. Raise the maximum number of retries in the topic's delivery policy
- C. Allow `sns.amazonaws.com` to use the key in the key policy
- D. Turn on raw message delivery for the queue's subscription

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** To put a message in the encrypted queue, SNS must be able to use the KMS key, so the key policy has to allow the service principal `sns.amazonaws.com`. SQS receives the message and publishes nothing to the topic, so `sqs.amazonaws.com` needs no permission there. A missing permission isn't a temporary error, so retries don't help. Raw delivery changes only the format of the message.

</details>
