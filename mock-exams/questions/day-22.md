# Day 22: Observability and distributed tracing

## Question 1

**Domain:** Troubleshooting and Optimization
**Topic:** Metrics, logs and traces
**Day:** 22

A checkout request passes through an API, two Lambda functions and a payment service. A dashboard shows that some requests take six seconds. The team wants to see which call used the time in one of these slow requests.

What should the team look at first?

- A. A CloudWatch dashboard with the average duration of each function
- B. The CloudTrail event history for the time of the slow request
- C. The trace of a slow request in AWS X-Ray
- D. A metric filter that counts slow requests in each log group

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** A trace follows one request through all services and shows how long each part took. Averages describe many requests together and hide the slow one. CloudTrail records AWS API calls for auditing, not the time spent inside a request. A metric filter gives a count, which says how often it happens but not where.

</details>

## Question 2

**Domain:** Troubleshooting and Optimization
**Topic:** Metric dimensions
**Day:** 22

A developer publishes a custom metric named `CheckoutTime` with the dimensions `Service` and `UserId`. The application has 60,000 users, and the CloudWatch bill rises sharply. The team still wants to be able to look up a single user's checkout time.

What should the developer do?

- A. Remove `UserId` from the dimensions, and write it as a field in the structured log
- B. Keep both dimensions, and publish the metric with a resolution of one second instead
- C. Move `UserId` into the metric's namespace, so that only one dimension remains
- D. Keep both dimensions, and shorten the retention period of the function's log group

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Each different combination of dimensions is a separate metric and is charged as one, so a user ID creates thousands of metrics. A log field keeps the value searchable for a single user. A finer resolution leaves the number of metrics unchanged. A namespace for each user creates just as many metrics, and log retention has no effect on the price of metrics.

</details>

## Question 3

**Domain:** Troubleshooting and Optimization
**Topic:** Percentiles
**Day:** 22

A service promises that 99 of 100 requests finish within one second. An alarm watches the `Average` statistic of the latency with a threshold of one second. Customers complain about slow requests, but the alarm stays in the state `OK`.

Which change makes the alarm match the promise?

- A. Use the `Sum` statistic, and multiply the threshold by the number of requests
- B. Use the `p99` statistic with the same threshold
- C. Use the `Minimum` statistic with a threshold of 100 milliseconds
- D. Use the `SampleCount` statistic, and alarm when it falls below 99

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** `p99` is the value that 99% of the requests stay below, which is exactly what the service promises. `Average` hides a small share of very slow requests. `Sum` grows with traffic, `Minimum` shows only the fastest request, and `SampleCount` counts requests without saying anything about their speed.

</details>

## Question 4

**Domain:** Troubleshooting and Optimization
**Topic:** Lambda log settings
**Day:** 22

A team runs 40 Python Lambda functions that use the standard `logging` module. The functions write plain text and many `DEBUG` lines. The team wants JSON logs, and wants to choose the log level for each function without changing the code.

What should the team do?

- A. Create a metric filter for each log group that ignores every `DEBUG` line
- B. Set a data protection policy on each log group that masks the `DEBUG` lines
- C. Turn on active tracing for each function, and set the sampling rate to 5%
- D. Set each function's log format to JSON, and choose an application log level

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** With the JSON log format, Lambda structures the log lines itself, and the log level becomes a setting of the function. A metric filter counts lines but doesn't change or remove them. Data protection masks sensitive values and isn't a log level. Active tracing and sampling affect X-Ray, not the log.

</details>

## Question 5

**Domain:** Troubleshooting and Optimization
**Topic:** Custom metrics
**Day:** 22

A Lambda function prints this line to its log:

```json
{
  "_aws": {
    "Timestamp": 1798700000000,
    "CloudWatchMetrics": [{
      "Namespace": "Shop",
      "Dimensions": [["Service"]],
      "Metrics": [{"Name": "FailedOrders", "Unit": "Count"}]
    }]
  },
  "Service": "orders",
  "FailedOrders": 1,
  "correlationId": "c-778"
}
```

What does CloudWatch create from it?

- A. Two metrics, `FailedOrders` and `correlationId`, both in the namespace `Shop`
- B. A metric `FailedOrders` with `Service` and `correlationId` as dimensions
- C. A metric `FailedOrders` with the dimension `Service`, while `correlationId` is only in the log
- D. Nothing, until the function also calls `PutMetricData` with the same values and timestamp

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** This is the embedded metric format: CloudWatch reads the `_aws` part and creates only the metrics and dimensions that it lists. `correlationId` isn't listed there, so it stays a searchable log field and creates neither a metric nor a dimension. The format exists so that no call to `PutMetricData` is needed.

</details>

## Question 6

**Domain:** Troubleshooting and Optimization
**Topic:** Logs Insights
**Day:** 22

An application writes JSON logs with the fields `status`, `path` and `durationMs`. A developer needs the number of failed requests with a status of 500 or higher, for each path, in steps of five minutes.

Which CloudWatch Logs Insights query gives this result?

- A. `fields path, status | sort status desc | limit 500`
- B. `filter status >= 500 | stats count(*) as failures by path, bin(5m)`
- C. `filter path >= 500 | stats sum(status) as failures by bin(5m), durationMs`
- D. `parse status "5*" as failures | stats avg(durationMs) by path, bin(5m)`

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** `filter` keeps the failed requests, and `stats count(*)` with `by` counts them for each path and each five-minute step. Sorting with a limit only lists single events. Adding up status codes gives a meaningless number, and the filter there tests the wrong field. An average duration isn't a count of failures.

</details>

## Question 7

**Domain:** Troubleshooting and Optimization
**Topic:** Logs Insights
**Day:** 22

An old application writes plain text lines to CloudWatch Logs:

```text
request finished user=ana took=182ms
request finished user=raj took=2410ms
```

A developer wants the average time for each user from the last hour. The application can't be changed.

What should the developer use?

- A. A Logs Insights query with `parse` to take out both values, and `stats avg` by user
- B. A Logs Insights query with `filter took > 0`, because fields are found automatically
- C. A new metric filter with the user as a dimension, and then its `Average` statistic
- D. An X-Ray filter expression that searches the annotation `took` for each user

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** `parse` takes values out of plain text, and `stats` can then calculate with them. Fields are discovered automatically for JSON, but `took` isn't a field in these text lines. A metric filter counts only events that arrive after it's created, so it can't describe the last hour. Log lines don't become X-Ray annotations.

</details>

## Question 8

**Domain:** Troubleshooting and Optimization
**Topic:** X-Ray on API Gateway
**Day:** 22

A team turns on active tracing for a Lambda function behind an API Gateway HTTP API. The traces contain the function, but never a segment for API Gateway. The team needs API Gateway in the trace, from the service itself.

What should the team do?

- A. Add the `xray:PutTraceSegments` permission to the function's resource-based policy
- B. Create a sampling rule that records 100% of the requests to the HTTP API
- C. Turn on detailed metrics and access logging for the stage of the HTTP API
- D. Use a REST API instead, and turn on tracing for its stage

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** HTTP APIs don't support X-Ray, while a REST API can be traced through a setting on its stage. A sampling rule can't record a service that sends no segments. Permissions to send traces belong in a role, and here the function's own segments already arrive. Metrics and access logs are useful, but they don't add a segment to a trace.

</details>

## Question 9

**Domain:** Troubleshooting and Optimization
**Topic:** X-Ray permissions
**Day:** 22

An Amazon ECS task runs an application with a collector sidecar that sends traces to AWS X-Ray. The collector's log shows `AccessDeniedException`. The task role has this statement:

```json
{
  "Effect": "Allow",
  "Action": ["xray:GetTraceSummaries", "xray:BatchGetTraces"],
  "Resource": "*"
}
```

What should the developer change?

- A. Move the same statement from the task role to the task execution role, which sidecars use
- B. Allow `xray:PutTraceSegments` and `xray:PutTelemetryRecords` in the task role
- C. Limit `Resource` to the ARN of the X-Ray group that receives the traces of this task
- D. Open UDP port 2000 in the task's security group for traffic from AWS X-Ray

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The two actions in the policy only read traces. Sending them needs `xray:PutTraceSegments` and `xray:PutTelemetryRecords`. Code in the containers uses the task role, while the execution role is for work such as pulling the image. A narrower `Resource` wouldn't add a missing action. UDP port 2000 is where a daemon listens for the application, and a closed port wouldn't cause `AccessDeniedException`.

</details>

## Question 10

**Domain:** Troubleshooting and Optimization
**Topic:** Complete traces
**Day:** 22

A Lambda function behind a REST API has active tracing. A trace shows one block of 900 ms for the function. There is no entry for API Gateway, and the function's calls to DynamoDB don't appear.

Which TWO changes complete the trace? (Select TWO.)

- A. Turn on tracing for the stage of the REST API
- B. Raise the function's memory, so that the daemon has enough CPU to send data
- C. Add the table name to the function's segment as metadata
- D. Instrument the AWS SDK in the function's code
- E. Create a metric filter that finds the DynamoDB calls in the function's log

<details>
<summary>Answer</summary>

**Answer:** A, D

**Explanation:** API Gateway sends its own segment when tracing is on for the stage. Calls that your code makes appear as subsegments only when the AWS SDK is instrumented. Memory isn't the problem, because the function's segment arrives. Metadata adds text to an existing segment but doesn't measure a call. A metric filter creates a metric, not a part of a trace.

</details>

## Question 11

**Domain:** Troubleshooting and Optimization
**Topic:** Sampling
**Day:** 22

A service receives a steady 205 requests per second. It is the first service in the trace, and only this X-Ray sampling rule applies:

```json
{
  "RuleName": "orders",
  "Priority": 10,
  "ReservoirSize": 5,
  "FixedRate": 0.1
}
```

About how many requests are traced each second?

- A. 5
- B. 20
- C. 21
- D. 25

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** The reservoir records the first 5 requests each second. The fixed rate then takes 10% of the other 200, which is 20 more, so the total is 25. The result 5 forgets the rate, and 20 forgets the reservoir. The result 21 uses the default reservoir of one request instead of the configured value.

</details>

## Question 12

**Domain:** Troubleshooting and Optimization
**Topic:** Sampling rules
**Day:** 22

A team wants to trace every payment and only a few other requests. It creates two X-Ray sampling rules for the first service in the chain:

| Rule | Priority | Path | Rate |
| --- | --- | --- | --- |
| `everything` | 10 | `*` | 5% |
| `payments` | 200 | `/payments*` | 100% |

Only a few payments are traced. What should the team change?

- A. Give the rule `payments` a lower priority number than the rule `everything`
- B. Deploy the application again, because rules are read only at deployment
- C. Raise the rate of `payments` above 100%, so that it outweighs the other rule
- D. Add the same `payments` rule for each service that is called later in the chain

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** X-Ray checks the rule with the lowest priority number first, and the path `*` already matches every payment. The rule for payments must therefore come before it. Rules apply without a new deployment. A rate can't be higher than 100%. The first service decides once for the whole trace, so rules for later services don't help.

</details>

## Question 13

**Domain:** Troubleshooting and Optimization
**Topic:** OpenTelemetry
**Day:** 22

A team moves an application from the X-Ray SDK to OpenTelemetry and still sends its traces to AWS X-Ray. The attribute `tenant_id` is visible when a trace is opened, but filter expressions on `tenant_id` no longer find any trace.

What is the cause?

- A. OpenTelemetry traces are stored for one hour only, and can't be searched after that time
- B. Filter expressions work only with segments, and OpenTelemetry creates spans
- C. The attribute was sent as metadata, because it wasn't listed as an annotation
- D. The sampling rate for the tenant is too low, so its traces weren't recorded

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** OpenTelemetry attributes become metadata in X-Ray unless they are listed as annotations, and only annotations are indexed for filter expressions. A span is simply OpenTelemetry's word for a segment, and it can be searched. X-Ray keeps traces for 30 days. The attribute is visible in recorded traces, so sampling isn't the reason.

</details>

## Question 14

**Domain:** Troubleshooting and Optimization
**Topic:** Alarms
**Day:** 22

An alarm on an application's error metric has these settings:

```yaml
Period: 60
EvaluationPeriods: 1
Threshold: 5
TreatMissingData: missing
```

It goes off for single short peaks, and it changes to `INSUFFICIENT_DATA` at night, when there are no errors and so no data. The team wants an alarm only when at least three of the last five minutes are bad.

Which TWO changes are needed? (Select TWO.)

- A. Set `Period` to 10, so that a peak is measured more exactly
- B. Set `EvaluationPeriods` to 5 and `DatapointsToAlarm` to 3
- C. Set `TreatMissingData` to `breaching`
- D. Set `EvaluationPeriods` to 3 and `Threshold` to 15
- E. Set `TreatMissingData` to `notBreaching`

<details>
<summary>Answer</summary>

**Answer:** B, E

**Explanation:** Three `DatapointsToAlarm` out of five `EvaluationPeriods` is an "M out of N" alarm, which ignores a single peak. No data means no errors here, so `notBreaching` keeps the alarm in `OK` at night. The value `breaching` would raise an alarm every quiet night. A shorter `Period` reacts to even smaller peaks. Three periods in a row with a higher `Threshold` is a different rule from three of five.

</details>

## Question 15

**Domain:** Troubleshooting and Optimization
**Topic:** Missing data
**Day:** 22

A worker on Amazon EC2 publishes the metric `Heartbeat` with the value 1 every minute. When the worker crashes, it publishes nothing. The team has an alarm for values below 1, but it didn't notify anyone after the last crash.

What should the team change?

- A. Treat missing data as `notBreaching`
- B. Treat missing data as `ignore`, and raise the number of evaluation periods
- C. Treat missing data as `breaching`
- D. Publish the metric with high resolution, and keep the way missing data is treated

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** For a heartbeat, silence is the failure, so missing data must count as `breaching`. With `notBreaching`, a dead worker looks healthy. With `ignore`, the alarm simply keeps its present state. High resolution makes the data finer, but a crashed worker still sends none.

</details>

## Question 16

**Domain:** Troubleshooting and Optimization
**Topic:** Anomaly detection
**Day:** 22

A shop receives about 40 orders per minute at night and 2,000 in the evening. The team wants to be told when the number of orders is unusual for the time of day. An alarm with a fixed limit is either silent or goes off every night.

Which solution has the LEAST operational overhead?

- A. Create 24 alarms with different limits, and turn them on and off with a scheduled function
- B. Create an alarm based on CloudWatch anomaly detection
- C. Create a composite alarm from one alarm with a low limit and one with a high limit
- D. Export the metric each hour, and compare it with last week's values in a Lambda function

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Anomaly detection learns the normal range from past data, including the daily pattern, and the alarm goes off outside it. Many scheduled alarms or a comparison in your own function could work, but someone must build and maintain them. A composite alarm combines the states of fixed limits, so it knows nothing about the time of day.

</details>

## Question 17

**Domain:** Troubleshooting and Optimization
**Topic:** API latency
**Day:** 22

A REST API uses a Lambda authoriser and a Lambda function. For one method, CloudWatch shows these values:

```text
Latency             p90 = 1,930 ms
IntegrationLatency  p90 =   210 ms
```

Where should the developer look first?

- A. At the function's database queries, because the backend uses most of the time
- B. At the client's network, because `Latency` includes the way to the user's device
- C. At the integration timeout, because the backend's answers are being cut off
- D. At the authoriser, because the time is lost before the backend is called

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** `IntegrationLatency` is the backend's part, only 210 ms, so about 1.7 seconds are spent in API Gateway's own steps, which include the authoriser. Slow queries would raise `IntegrationLatency`. `Latency` is measured from when API Gateway receives the request until it returns the response, so the client's network isn't in it. A timeout would show up as a 504 response.

</details>

## Question 18

**Domain:** Troubleshooting and Optimization
**Topic:** Correlation IDs
**Day:** 22

A Lambda function handles an API request and publishes an event to Amazon EventBridge. A second function processes the event later. Support staff want to find the log lines of both functions with one search value.

What should the developer do?

- A. Put the first function's correlation ID in the event's `detail`, and log it in both functions
- B. Log `context.aws_request_id` in both functions, because it stays the same along the chain
- C. Log the EventBridge event's `id` in the second function, and the API's stage name in the first
- D. Send the log lines of both functions to one log group, and sort them by timestamp

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** A correlation ID works only if it travels with the work, and a field in the event's `detail` carries it to the second function. `context.aws_request_id` is new for each invocation, so the two values differ. The stage name isn't unique to a request, so it can't be connected with the event's `id`. A shared log group mixes the lines of many requests that happen at the same time.

</details>

## Question 19

**Domain:** Troubleshooting and Optimization
**Topic:** Metrics for consumers
**Day:** 22

One Lambda function reads from a DynamoDB stream. Another function reads from an SQS queue. Neither reports errors, but users see old data. The team wants to know whether the functions keep up with the incoming work.

Which TWO metrics show this directly? (Select TWO.)

- A. `Duration` of both functions
- B. `IteratorAge` of the function that reads the stream
- C. `Invocations` of the function that reads the queue
- D. `ApproximateAgeOfOldestMessage` of the queue
- E. `MemoryUtilization` of the function that reads the stream

<details>
<summary>Answer</summary>

**Answer:** B, D

**Explanation:** `IteratorAge` shows how old the stream records are when the function gets them, and `ApproximateAgeOfOldestMessage` shows how long work has been waiting in the queue. If either one grows, the consumer is falling behind. `Duration` and `Invocations` describe the work that is done, not the work that is waiting. `MemoryUtilization` is an ECS metric and says nothing about a delay.

</details>

## Question 20

**Domain:** Troubleshooting and Optimization
**Topic:** Container metrics
**Day:** 22

An Amazon ECS service runs 12 tasks. The service's `MemoryUtilization` is about 50%, but single tasks are stopped again and again because they use too much memory. The team wants more detailed container metrics without changing the application.

What should the team do?

- A. Add an X-Ray sidecar to the task definition, and read the memory from its segments
- B. Publish the memory with `PutMetricData` from a new thread in the application
- C. Change the alarm's statistic for `MemoryUtilization` from average to sum
- D. Turn on CloudWatch Container Insights for the cluster

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Container Insights collects more detailed metrics for containerised applications, and it's a setting outside the application. X-Ray records requests, not memory. A new thread with `PutMetricData` would work, but it changes the application. Another statistic still describes the service as a whole, so a single task stays hidden.

</details>

## Question 21

**Domain:** Development with AWS Services
**Topic:** SDK clients and resources
**Day:** 2

A Python application uses `boto3.resource("dynamodb")`. A developer wants to call a new DynamoDB API operation. The installed boto3 version is current, but the resource object has no method for the operation.

What should the developer do?

- A. Wait for the next boto3 release, which adds each new operation to the resource interface
- B. Send the request with an HTTP library, and sign it with the access keys of an IAM user
- C. Call the operation through a boto3 client for DynamoDB
- D. Create the resource again in `us-east-1`, where new operations appear first

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** A client maps closely to the service's API operations, so it offers the new one. AWS doesn't intend to add features to the resource interface, so waiting doesn't help. Signing requests by hand repeats the SDK's work, and long-term keys add a risk. The methods of a resource don't depend on its Region.

</details>

## Question 22

**Domain:** Development with AWS Services
**Topic:** Lambda environment variables
**Day:** 3

A developer adds a JSON document of 7 KB with routing rules to a Lambda function as an environment variable. The update is rejected. The rules change about once a month, and aren't secret.

What should the developer do?

- A. Store the document in Amazon S3, and load it outside the handler
- B. Encrypt the variable with a customer managed KMS key, which raises the size limit
- C. Divide the document into three environment variables, and join them in the handler
- D. Raise the function's memory, because environment variables share it with the code

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** All environment variables of a function together can be at most 4 KB, so a document of this size must live elsewhere. Loading it outside the handler means that it's read once for each environment. Dividing it doesn't help, because the limit applies to the total. Neither a KMS key nor more memory changes the limit.

</details>

## Question 23

**Domain:** Development with AWS Services
**Topic:** DynamoDB transactions
**Day:** 5

A function closes an account with one `TransactWriteItems` call. It updates the account and every open invoice together. It works for most accounts, but for one account with 140 open invoices DynamoDB rejects the call with a validation error, even when there is no other traffic.

What is the cause?

- A. The invoices belong to a different table than the account, and a transaction covers one table
- B. The transaction has more actions than one call allows
- C. The table's write capacity is too low for the number of invoices
- D. The table is in on-demand mode, which supports transactions only for reads

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** `TransactWriteItems` groups up to 100 actions, and this account needs 141. A transaction can cover several tables in the same account and Region. Too little capacity would cause throttling, which is a different error and could be retried. Transactions work in both capacity modes.

</details>

## Question 24

**Domain:** Security
**Topic:** S3 encryption
**Day:** 6

A regulation asks for two independent layers of encryption at rest for documents in Amazon S3. The team wants to manage access to the keys with AWS KMS, and doesn't want to write encryption code.

Which option should the team choose?

- A. SSE-S3, together with a bucket policy that allows only HTTPS requests
- B. SSE-KMS with an S3 Bucket Key, which adds a second key for each bucket
- C. SSE-C, with a different key in each request
- D. DSSE-KMS as the default encryption of the bucket

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** DSSE-KMS encrypts each object with two layers and uses AWS KMS keys, without any code. HTTPS protects data in transit, so SSE-S3 with it is still one layer at rest. An S3 Bucket Key reduces the number of KMS requests and doesn't add a layer. With SSE-C, the application has to supply and protect the keys, and KMS isn't involved.

</details>

## Question 25

**Domain:** Security
**Topic:** STS and MFA
**Day:** 8

An IAM user has access keys for the AWS CLI. This statement was added to the user's policy, and since then `aws s3 rm` is denied in the CLI. The same user can delete objects in the console after signing in with MFA.

```json
{
  "Effect": "Deny",
  "Action": "s3:DeleteObject",
  "Resource": "*",
  "Condition": {
    "BoolIfExists": { "aws:MultiFactorAuthPresent": "false" }
  }
}
```

What should the user do to delete objects with the CLI?

- A. Get temporary credentials with `aws sts get-session-token` and an MFA code
- B. Create a second pair of access keys while signed in to the console with MFA
- C. Ask for an additional policy that allows `s3:DeleteObject` on the same bucket
- D. Run `aws sts get-caller-identity` before the command, so that the MFA sign-in is found

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** `GetSessionToken` accepts an MFA code, and the temporary credentials that it returns carry the information that MFA was used. Access keys alone never carry it, no matter how they were created. Another allow can't win against an explicit deny. `aws sts get-caller-identity` only shows which identity is in use.

</details>

## Question 26

**Domain:** Security
**Topic:** Tokens
**Day:** 9

A developer adds the claim `creditLimit` to the ID token of an Amazon Cognito user pool. The browser application receives the token. Customers must not learn this value. The developer argues that the token is signed, so the value is safe.

What should a reviewer answer?

- A. The value is safe, because only the user pool has the key that opens a signed token
- B. The value is safe as long as the token is sent only over HTTPS
- C. Anyone who holds the token can read it, so the value belongs in the backend
- D. The value should move to the access token, which is encrypted for the API

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** A JWT is signed, not encrypted. The signature shows that nobody changed the content, but the holder can read every claim. HTTPS protects the token on its way, and the customer's own browser still receives it. An access token from a user pool is a signed JWT as well. The backend can look up the value when it needs it.

</details>

## Question 27

**Domain:** Security
**Topic:** Encrypted log groups
**Day:** 10

A log group in Amazon CloudWatch Logs already contains two months of events. A developer associates a customer managed KMS key with it, and the key policy is correct. An auditor asks which events are now encrypted with this key.

What is the correct answer?

- A. All events, because CloudWatch Logs encrypts the stored ones again within 24 hours
- B. Only events that arrived after the key was associated
- C. No events, until the log group is exported to Amazon S3 and imported again
- D. Only events that contain sensitive data, as found by a data protection policy

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Only new data uses the key. The older events stay encrypted with the default encryption of CloudWatch Logs and aren't encrypted again. An export isn't needed for the key to work on new events. A data protection policy masks sensitive data and has nothing to do with the choice of the key.

</details>

## Question 28

**Domain:** Security
**Topic:** Lambda in a VPC
**Day:** 12

A Lambda function writes to Amazon DynamoDB and calls a public weather API. A developer attached it to private subnets "to make it more secure". Now the weather calls time out. The function uses no resource in the VPC, and no rule requires private traffic.

What is the BEST solution?

- A. Remove the function from the VPC
- B. Move the function to a public subnet with a route to the internet gateway
- C. Add an interface endpoint for the weather API, and a gateway endpoint for DynamoDB
- D. Add a NAT gateway in each Availability Zone that the function uses

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** A function needs a VPC only to reach private resources. Without one, it can call DynamoDB and the internet directly, protected by IAM and TLS. In a public subnet, the function gets no public IP address, so the calls would still time out. An interface endpoint can't reach a public API on the internet. NAT gateways would work, but they cost money each hour for a VPC that the function doesn't need.

</details>

## Question 29

**Domain:** Testing and Deployment
**Topic:** AWS SAM policies
**Day:** 16

A review finds this part of an AWS SAM template. The function only reads items from the table `Orders`, which is defined in the same template:

```yaml
Policies:
  - AmazonDynamoDBFullAccess
```

Which change gives least privilege with the LEAST effort?

- A. Move the policy to the `Globals` section, so that it's defined only once
- B. Add a permissions boundary that allows all actions on the table `Orders`
- C. Deploy with `CAPABILITY_IAM`, so that SAM reduces the policy to the used actions
- D. Use the policy template `DynamoDBReadPolicy` with the table's name

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** A SAM policy template gives narrow permissions in a line or two, and `DynamoDBReadPolicy` allows only reading from the named table. A policy in `Globals` would be just as broad, for more functions. A boundary with all actions on the table still permits writing and deleting. `CAPABILITY_IAM` only confirms that the stack may create IAM resources and changes no policy.

</details>

## Question 30

**Domain:** Testing and Deployment
**Topic:** ECS capacity
**Day:** 19

A team runs its web services on Amazon ECS with AWS Fargate. A new service needs containers with a GPU for video processing. The team wants to keep Amazon ECS and its deployment process.

What should the team do?

- A. Set the network mode of the new task definition to `awsvpc`
- B. Run the new service on Amazon EC2 instances with GPUs in the ECS cluster
- C. Choose the largest CPU and memory values that Fargate offers for the task
- D. Build the image for the ARM architecture, and keep the service on Fargate

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** GPUs and special instance types are the reason to choose EC2 capacity in Amazon ECS, and the team keeps task definitions and services. Fargate always uses `awsvpc`, and this setting concerns only the network. More CPU and memory don't provide a GPU. The processor architecture of the image doesn't add one either.

</details>
