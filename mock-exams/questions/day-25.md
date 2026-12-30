# Day 25: Deployment and production incident scenarios

## Question 1

**Domain:** Troubleshooting and Optimization
**Topic:** CloudTrail
**Day:** 25

A Lambda function worked until yesterday evening. Since then it has used the wrong table, because the value of one of its environment variables is different. No pipeline has run this week. The team lead wants to know which identity made the change, and when.

Where should the developer look?

- A. In the function's log group in CloudWatch Logs, for the invocations of yesterday evening
- B. In the CloudTrail event history, for calls that updated the function's configuration
- C. In the CloudFormation drift results, for the properties that no longer match the template
- D. In the AWS X-Ray trace map, for the time at which the function's node changed its colour

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** CloudTrail records who called which AWS API and when, and a configuration change is a management event that it records by default. The function's log contains what the code wrote, not who edited the function. X-Ray follows requests through services. Drift detection can show that the value differs, but not who changed it.

</details>

## Question 2

**Domain:** Troubleshooting and Optimization
**Topic:** API Gateway 403
**Day:** 25

A REST API has served three clients for months. A fourth client starts to use it, and every request returns this response:

```text
HTTP/1.1 403 Forbidden
{"message": "Forbidden"}
```

The other clients call the same method on the same stage without problems. The function behind the method isn't invoked for the failed requests.

What is the MOST likely cause?

- A. The method was never deployed to the stage that the new client calls
- B. API Gateway has no permission to invoke the Lambda function
- C. The new client has used up the quota of its usage plan for this month
- D. The new client doesn't send a valid API key with its requests

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** A missing or wrong API key gives 403 with the message `Forbidden`, and the request never reaches the function. A method that doesn't exist on the stage answers `Missing Authentication Token`, and would fail for all clients. A used-up quota gives 429. Without permission to invoke the function, every client would get 500.

</details>

## Question 3

**Domain:** Testing and Deployment
**Topic:** After a rollback
**Day:** 25

CodeDeploy rolls back a release of a function, because a CloudWatch alarm with a limit that was far too low went off. The new code was fine. The team corrects the alarm and waits, but an hour later the old version is still in use, and the pipeline shows no activity.

What should the team do?

- A. Delete the deployment group, so that the pipeline creates it again
- B. Wait for the next evaluation of the alarm, which continues the deployment
- C. Continue the update rollback in CodeDeploy
- D. Release the change again through the pipeline

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** A rollback ends the release, and the pipeline doesn't try again by itself. After the cause is corrected, somebody has to release the change again. An alarm can stop a deployment, but its return to `OK` doesn't start one. Continuing an update rollback belongs to CloudFormation, and without its deployment group the deploy action would only fail.

</details>

## Question 4

**Domain:** Security
**Topic:** Explicit deny
**Day:** 25

A function's role has a policy that allows `sqs:SendMessage` on a queue. After the account was moved to another organisational unit, the function logs this message:

```text
User: arn:aws:sts::111122223333:assumed-role/billing-role/billing is not authorized to perform:
sqs:SendMessage on resource: arn:aws:sqs:us-east-1:111122223333:invoices
with an explicit deny in a service control policy
```

What is the correct next step?

- A. Add a queue policy that names the role as its principal and allows the action
- B. Add a second statement that allows `sqs:*` on this queue to the role
- C. Have the service control policy reviewed, and changed if the call is legitimate
- D. Remove the role's permissions boundary, so that the existing allow can take effect

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The message names the policy that forbids the call. An explicit deny always wins, so only a change to that service control policy, or a call that it doesn't cover, helps. More permissions in the role or in the queue policy can't override the deny. The message says nothing about a permissions boundary.

</details>

## Question 5

**Domain:** Troubleshooting and Optimization
**Topic:** API Gateway 429
**Day:** 25

A partner calls a REST API with its own API key, at about two requests per second. Every day in the afternoon, all of its requests start to return 429 with the message `Limit Exceeded`. At midnight UTC, the calls work again. Other partners aren't affected at any time.

What is the MOST likely cause?

- A. The partner's usage plan has a daily quota, and it is used up
- B. The function's reserved concurrency is too low for the afternoon's traffic
- C. The account's throttling limit for the Region is reached in the afternoon
- D. A rate-based rule in AWS WAF blocks the partner's IP address

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** A daily quota explains every detail: only one key is affected, the rate is low, and the calls work again when the new period begins. Limits of the account or of the function would hit all partners, and would not end exactly at midnight. AWS WAF answers with 403.

</details>

## Question 6

**Domain:** Troubleshooting and Optimization
**Topic:** Metric retention
**Day:** 22

A team publishes a custom metric with a resolution of one second. During an incident yesterday, a peak lasted for ten seconds. Today, the developer opens the graph with a period of one second to examine the peak, but finds only one value per minute.

What explains this?

- A. The application must publish each value twice to keep the resolution
- B. CloudWatch keeps data finer than one minute for only three hours
- C. The alarm on this metric was in the state `INSUFFICIENT_DATA` during the peak
- D. Custom metrics are deleted after 24 hours unless a dashboard uses them

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Data with a resolution below one minute is available for three hours. After that, CloudWatch offers it only in longer periods, so the details of yesterday's peak are gone. The metric itself is kept for up to 15 months, whether a dashboard uses it or not. The state of an alarm doesn't influence the data, and publishing twice would only falsify it.

</details>

## Question 7

**Domain:** Testing and Deployment
**Topic:** Source connection
**Day:** 25

A team creates a pipeline and its AWS CodeConnections connection to a Git provider with CloudFormation. The stack is created successfully, but the Source action fails in the first run. The repository name and the branch name are correct.

What should the developer do?

- A. Open the pending connection in the console, and complete the authorisation
- B. Turn on versioning for the pipeline's artifact bucket, and retry the stage
- C. Store a personal access token of the Git provider in the pipeline's variables
- D. Add permission to clone the repository to the CodeBuild service role

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** A connection that CloudFormation creates stays pending until a person approves it once at the Git provider. The CodeBuild role is used by the build, which hasn't started yet. With a connection, no token has to be stored in the pipeline. Versioning is a requirement when an S3 bucket is the source, which isn't the case here.

</details>

## Question 8

**Domain:** Security
**Topic:** S3 403 for missing objects
**Day:** 25

A function checks whether a customer has uploaded a logo. Its code calls `GetObject` and expects the error `NoSuchKey` if there is none. For customers with a logo, everything works. For all others, S3 returns `AccessDenied`. The role allows only `s3:GetObject` on `arn:aws:s3:::brand-assets/*`.

Which change lets the code see the expected error?

- A. Allow `s3:HeadObject` on `arn:aws:s3:::brand-assets/*`
- B. Allow `s3:ListBucket` on `arn:aws:s3:::brand-assets`
- C. Allow `s3:GetObject` on `arn:aws:s3:::brand-assets`
- D. Turn off Block Public Access for the bucket `brand-assets`

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** If the caller may not list the bucket, S3 hides whether an object exists and returns 403 instead of 404. `s3:ListBucket` on the bucket's own ARN changes that. `s3:HeadObject` isn't an IAM action, and `s3:GetObject` applies to objects, not to the bucket. Block Public Access has nothing to do with a signed request from a role.

</details>

## Question 9

**Domain:** Troubleshooting and Optimization
**Topic:** Partial batch writes
**Day:** 24

A nightly job writes 25 items at a time to a DynamoDB table. The job never reports an error, but on busy nights some items are missing in the table. This is the code:

```python
for chunk in chunks(items, 25):
    client.batch_write_item(RequestItems={"prices": chunk})
print("done")
```

What should the developer add?

- A. A `ConditionExpression` for each item, so that a failed write raises an error
- B. A smaller number of items for each call, such as 10
- C. A strongly consistent read of each item after the end of the job
- D. A loop that sends the returned `UnprocessedItems` again, with backoff

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** `BatchWriteItem` can succeed only in part. The items that DynamoDB didn't accept, for example because of throttling, come back in `UnprocessedItems`, and the code ignores them. `BatchWriteItem` doesn't support a `ConditionExpression`. Reading everything finds the gaps but doesn't fill them, and smaller batches can be throttled as well.

</details>

## Question 10

**Domain:** Troubleshooting and Optimization
**Topic:** API Gateway 502
**Day:** 25

A REST API with Lambda proxy integration has a method for product lists. The call `GET /products?page=2` works, but `GET /products` returns 502. The function contains this line:

```python
page = int(event["queryStringParameters"].get("page", "1"))
```

What is the cause?

- A. The function returns the status code as a number and not as text
- B. `queryStringParameters` is null without a query string, so the function crashes
- C. The method requires the query parameter `page`, so API Gateway rejects the request
- D. API Gateway serves an old, cached answer for the address without a parameter

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Without a query string, API Gateway passes null, which is `None` in Python, and calling `.get` on it raises an exception. An unhandled exception gives 502. A request that fails validation would get 400 and never reach the function. A number is correct for the status code, and the working call proves the response format. A cached answer would not be a 502.

</details>

## Question 11

**Domain:** Development with AWS Services
**Topic:** Cancelled transactions
**Day:** 24

A booking application writes with `TransactWriteItems`. Sometimes it receives a `TransactionCanceledException`. The developer wants to repeat the transaction only when a repeat can succeed. The error contains one reason for each action.

For which reason should the code repeat the same transaction?

- A. `ValidationError`, because the request may be read correctly the next time
- B. `ConditionalCheckFailed`, because the condition may be evaluated wrongly under load
- C. `TransactionConflict`, because another request was changing the same item
- D. For every reason, because a transaction can always be repeated without risk

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** A conflict with another request is temporary, so the same transaction can succeed a moment later. `ConditionalCheckFailed` means that the condition was false, for example because the seat is taken, and the application must read the data again and decide. `ValidationError` describes a wrong request that stays wrong. Repeating for every reason would only waste capacity and delay the answer.

</details>

## Question 12

**Domain:** Security
**Topic:** Bucket policy
**Day:** 25

Two applications write to a bucket with the same IAM role, which allows `s3:PutObject` on all objects. The bucket policy contains only this statement:

```json
{
  "Effect": "Deny",
  "Principal": "*",
  "Action": "s3:*",
  "Resource": ["arn:aws:s3:::ledger-data", "arn:aws:s3:::ledger-data/*"],
  "Condition": { "Bool": { "aws:SecureTransport": "false" } }
}
```

The newer application works. The older one, which has its own setting for the S3 endpoint, gets `AccessDenied` on each upload.

What is the BEST fix?

- A. Add a statement to the bucket policy that allows `s3:PutObject` for the role
- B. Give the older application its own role, with the same S3 permissions
- C. Change the endpoint of the older application so that it uses HTTPS
- D. Add an exception for the role to the condition of the `Deny` statement

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The statement denies every request without TLS. Both applications have the same role, so the difference must be the endpoint, which starts with `http://`. An additional allow can't override an explicit deny, and a second role would meet the same deny. An exception would make the upload work, but would send the data unencrypted.

</details>

## Question 13

**Domain:** Testing and Deployment
**Topic:** Evidence for a failed deployment
**Day:** 25

A CodeDeploy deployment of a Lambda function ends in the event `BeforeAllowTraffic` with the status `Failed`. No traffic has reached the new version, and CodeDeploy has rolled back. The event's details say only that the hook reported a failure.

Where does the developer find the reason?

- A. In the CodeBuild log of the last build
- B. In the CloudWatch metrics of the function's alias
- C. In the log group of the validation function
- D. In the log group of the new version of the function

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The validation function made the decision, so its log shows which check failed. The new version received no customer traffic, and its own log can't say how its answers were judged. The build was successful, or there would be no deployment. The alias's metrics show only traffic to the old version.

</details>

## Question 14

**Domain:** Development with AWS Services
**Topic:** Queue retention
**Day:** 6

A consumer of an SQS standard queue is broken from Friday evening until the following Thursday. The queue was created with the default settings and has no dead-letter queue. After the repair, the consumer finds messages from the last days, but those from the weekend are missing. No consumer has received them.

What explains this?

- A. The messages were older than the default retention period of four days
- B. The visibility timeout ended, and SQS then deleted the messages
- C. The queue reached its limit for the number of stored messages
- D. SQS moved the messages to a dead-letter queue that AWS manages

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** SQS deletes a message when its retention period ends, which is four days by default and can be raised to 14. After a visibility timeout, a message becomes visible again and isn't deleted. A standard queue has no limit for stored messages that would remove old ones. A dead-letter queue exists only if you create it and name it in a redrive policy.

</details>

## Question 15

**Domain:** Security
**Topic:** ECS secrets at start
**Day:** 25

Tasks of an ECS service on AWS Fargate stop before the container starts. The stopped reason is:

```text
ResourceInitializationError: unable to pull secrets or registry auth: ...
User: arn:aws:sts::111122223333:assumed-role/app-start-role/5f0c... is not authorized to perform:
secretsmanager:GetSecretValue on resource: arn:aws:secretsmanager:eu-west-1:111122223333:secret:app/db-...
```

In the task definition, `executionRoleArn` names `app-start-role`, and `taskRoleArn` names `app-role`.

Which change solves the problem with least privilege?

- A. Attach the managed policy `SecretsManagerReadWrite` to `app-start-role`
- B. Allow `secretsmanager:GetSecretValue` on this secret in `app-start-role`
- C. Use `app-role` as the execution role too, so that both have the same permissions
- D. Allow `secretsmanager:GetSecretValue` on this secret in `app-role`

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** ECS fetches the secrets in a task definition before the code runs, and uses the execution role for it. The message names this role, the action and the resource. The task role is used only by the application's own calls. `SecretsManagerReadWrite` covers all secrets, which is far too much, and one role for both purposes doesn't add the missing permission.

</details>

## Question 16

**Domain:** Troubleshooting and Optimization
**Topic:** Lambda throttling calculation
**Day:** 25

A function has a reserved concurrency of 10. At peak, a web application calls it synchronously 30 times per second. The average duration is 400 ms, and more memory doesn't make it shorter. Some callers get `TooManyRequestsException`. The account has plenty of unreserved concurrency.

Which change removes the throttling with the smallest effect on other functions?

- A. Raise the reserved concurrency to 500
- B. Raise the function's timeout to 60 seconds
- C. Add provisioned concurrency of 10 to the function's alias
- D. Raise the reserved concurrency to 15

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** The need is 30 × 0.4 = 12 environments at the same time, so 10 are too few and 15 leave a small reserve. A reservation of 500 also works, but takes that capacity away from all other functions. The timeout has nothing to do with throttling. Provisioned concurrency can't exceed the reservation, so the limit stays at 10.

</details>

## Question 17

**Domain:** Testing and Deployment
**Topic:** Weighted alias
**Day:** 25

At 14:00, a team shifted 10% of the traffic of the alias `live` to a new version of a function. Since 14:02, about one request in ten fails. All other requests succeed, and no other change was made today. Customers are affected.

What should the developer do FIRST?

- A. Send all traffic to the new version, so that every environment is the same
- B. Set the alias to send all traffic to the previous version
- C. Find the failing requests in X-Ray, and correct the error in the new version
- D. Raise the function's memory and timeout, and compare the error rate

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The share of failed requests and the time both point to the new version, so the traffic goes back to the old one at once. The cause can be examined afterwards, when no customer is waiting. Analysis first leaves the errors in place. More memory is a guess, and sending all traffic to the new version would make every request fail.

</details>

## Question 18

**Domain:** Security
**Topic:** Introducing WAF rules
**Day:** 9

A team wants to add a managed rule group of AWS WAF to a REST API that thousands of customers use. During a test in another project, the same rules blocked some legitimate requests. The team wants to know how many real requests would be affected, without blocking any customer.

What should the team do first?

- A. Turn on the rules at night, and read the 403 responses in the morning
- B. Attach the rules to a test stage, and send a few requests by hand
- C. Use a rate-based rule with a very high limit in place of the rule group
- D. Add the rules in Count mode, and examine the matching requests

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** In Count mode, AWS WAF counts and records matching requests but lets them pass, so real traffic shows the effect without any harm. A few requests on a test stage don't represent thousands of customers. Turning on the rules at night still blocks the customers who are active then. A rate-based rule limits the number of requests and says nothing about this rule group.

</details>

## Question 19

**Domain:** Troubleshooting and Optimization
**Topic:** ECS memory
**Day:** 25

Tasks of an ECS service stop about every six hours. The stopped reason is `OutOfMemoryError: Container killed due to memory usage`, with exit code 137. `MemoryUtilization` rises in a straight line from the start of each task, by day and by night, independent of the number of requests.

Which action removes the cause?

- A. Double the task memory in a new revision of the task definition
- B. Set a longer health check grace period for the ECS service
- C. Look for memory that the application never releases, and correct it
- D. Raise the desired count, so that each task handles fewer requests

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Memory that grows constantly and doesn't depend on the load is the typical sign of a leak in the application. More memory only delays the next stop, although it can win time. A grace period concerns load balancer checks during the start. More tasks don't help, because the growth doesn't come from the requests.

</details>

## Question 20

**Domain:** Troubleshooting and Optimization
**Topic:** Unhealthy targets
**Day:** 25

A developer changes the port of an application from 80 to 8080. The Dockerfile, the port mapping and the ECS service's load balancer settings all use 8080 now, and so does the health check. New Fargate tasks start, and the application answers a request on port 8080 from inside the container. The targets stay unhealthy with "Request timed out", and ECS replaces the tasks. The rest of the network is unchanged.

What should the developer do?

- A. Allow port 8080 from the load balancer's security group in the tasks' security group
- B. Add the permission `elasticloadbalancing:RegisterTargets` to the task role
- C. Replace the image tag with a digest, and force a new deployment of the service
- D. Change the target type of the target group from `ip` to `instance`

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** A timeout means that the request doesn't arrive, and the tasks' security group still allows only port 80. ECS registers the targets by itself, and they appear in the target group already. Fargate tasks use the network mode `awsvpc`, which needs the target type `ip`. The right image is running, so its tag doesn't matter.

</details>

## Question 21

**Domain:** Testing and Deployment
**Topic:** Unanswered approval
**Day:** 18

A pipeline waits for a manual approval before production. The release manager is on holiday and opens the approval link after nine days. The link no longer works, and nothing was deployed.

What happened?

- A. The approval was given automatically after seven days, but the deployment failed
- B. The approval action failed after seven days without an answer
- C. The pipeline deleted the artifact after seven days to save storage
- D. The execution still waits, and only the link in the message has expired

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** An approval action that gets no answer within seven days fails, and the execution stops there. CodePipeline never approves by itself. The artifact stays in the S3 bucket until something deletes it, for example a lifecycle rule. The execution doesn't wait any longer, so the team must release the change again or retry the stage.

</details>

## Question 22

**Domain:** Security
**Topic:** SSE-KMS and multipart uploads
**Day:** 25

An application uploads files with the AWS SDK's transfer manager to a bucket that uses SSE-KMS with a customer managed key. Small files work. Files of more than 100 MB, which the SDK sends in parts, fail with `AccessDenied`. This is the role's policy for the key:

```json
{ "Effect": "Allow", "Action": "kms:GenerateDataKey", "Resource": "KEY_ARN" }
```

Which permission is missing?

- A. `kms:CreateGrant` on the key
- B. `kms:Encrypt` on the key
- C. `s3:GetObject` on the bucket's objects
- D. `kms:Decrypt` on the key

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** A multipart upload needs both `kms:GenerateDataKey` and `kms:Decrypt`, because S3 must decrypt the encrypted parts before it can put them together. A single upload needs only the data key, which is why small files work. S3 doesn't call `kms:Encrypt` or create a grant for this. Reading the objects isn't part of an upload.

</details>

## Question 23

**Domain:** Troubleshooting and Optimization
**Topic:** Timeouts of a slow dependency
**Day:** 23

A function behind a REST API has a timeout of 60 seconds. It calls a partner's service, which normally answers in one second but sometimes hangs. Clients then get 504 after 29 seconds, and the log contains only `Task timed out after 60.00 seconds`. The team wants clients to get a clear error, and doesn't want to pay for the waiting time.

Which TWO changes should the developer make? (Select TWO.)

- A. Request a longer integration timeout of 60 seconds for the REST API
- B. Set the function's timeout to a value below the API's integration timeout
- C. Raise the memory of the function to 1,769 MB, so that the call has a full vCPU
- D. Set a timeout of a few seconds for the call to the partner, and handle the error in the code
- E. Turn on provisioned concurrency for the alias that the API calls

<details>
<summary>Answer</summary>

**Answer:** B, D

**Explanation:** A short timeout for the outgoing call lets the code log the problem and return a proper answer. A function timeout below 29 seconds makes sure that the function never runs on after API Gateway has given up. More memory doesn't speed up another company's service. A longer integration timeout makes clients wait longer, and provisioned concurrency only removes cold starts.

</details>

## Question 24

**Domain:** Testing and Deployment
**Topic:** Stack failure options
**Day:** 25

A developer creates a stack with 40 resources. After 25 minutes, resource number 38 fails, and CloudFormation removes everything. The developer wants to look at the resources that were created, correct the template, and continue without creating all of them again.

What should the developer do for the next attempt?

- A. Turn on termination protection for the stack before it is created
- B. Choose the option to preserve successfully provisioned resources
- C. Create the stack through a change set, and review it before it is executed
- D. Set `DeletionPolicy: Retain` for each resource in the template

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** With this stack failure option, CloudFormation keeps what worked, so the developer can examine it and continue with a corrected template. `DeletionPolicy: Retain` would leave resources behind outside a stack that no longer knows them. Termination protection concerns only the deletion of the stack by a user. A change set shows what is planned, but doesn't stop the rollback.

</details>

## Question 25

**Domain:** Security
**Topic:** Missing task role
**Day:** 25

An application runs in Amazon ECS on EC2 instances, in the network mode `bridge`. It should write to a DynamoDB table. The role `shop-task-role` with the right permission exists. The log shows:

```text
User: arn:aws:sts::111122223333:assumed-role/ecsInstanceRole/i-0abc... is not authorized to perform:
dynamodb:PutItem on resource: arn:aws:dynamodb:us-west-2:111122223333:table/shop
```

What is the BEST fix?

- A. Add `ecsInstanceRole` to the trust policy of `shop-task-role`
- B. Name `shop-task-role` as the execution role in the task definition
- C. Name `shop-task-role` as the task role in the task definition
- D. Add `dynamodb:PutItem` on the table to `ecsInstanceRole`

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The message shows who made the call: the role of the instance, not the task role. The SDK found no task credentials, because the task definition names no task role, and used the instance's role. Adding the permission to `ecsInstanceRole` works, but gives it to every container on the instance. The execution role serves ECS itself, and a changed trust policy has no effect while nothing assumes the role.

</details>

## Question 26

**Domain:** Security
**Topic:** Gateway endpoint without effect
**Day:** 12

A function in two private subnets must write to DynamoDB without using the internet. The VPC has no NAT gateway. The developer creates a gateway endpoint for DynamoDB, and the endpoint has the status `Available`. The role's policy is correct, but every call still times out.

What did the developer MOST likely forget?

- A. To select the route table of the function's subnets for the endpoint
- B. To attach a public IP address to the function's network interfaces
- C. To turn on private DNS names for the gateway endpoint
- D. To allow port 443 in the security group of the gateway endpoint

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** A gateway endpoint works through an entry in the route table. If it isn't associated with the route table that the function's subnets use, their traffic has no way to DynamoDB. Security groups and private DNS belong to interface endpoints. A function in a VPC never gets a public IP address, and the traffic must stay off the internet anyway.

</details>

## Question 27

**Domain:** Troubleshooting and Optimization
**Topic:** FIFO queue is blocked
**Day:** 24

Orders arrive in an SQS FIFO queue, with the customer ID as the message group ID. Since this morning, one customer's orders aren't processed. The log shows that the same message fails again and again because its JSON is broken. Other customers aren't affected. The team wants such a message to be set aside automatically, and kept for analysis.

Which TWO steps are needed? (Select TWO.)

- A. Create a standard queue as the dead-letter queue, because order no longer matters
- B. Set a redrive policy with a suitable `maxReceiveCount` on the source queue
- C. Shorten the visibility timeout of the source queue to a few seconds
- D. Create a FIFO queue in the same account and Region as the dead-letter queue
- E. Turn on content-based deduplication for the source queue

<details>
<summary>Answer</summary>

**Answer:** B, D

**Explanation:** A message that always fails blocks its message group until it is removed. The redrive policy moves it after `maxReceiveCount` attempts, and the dead-letter queue of a FIFO queue must itself be a FIFO queue. A standard queue isn't accepted. A shorter visibility timeout only repeats the failure faster, and deduplication removes repeated sends, not faulty messages.

</details>

## Question 28

**Domain:** Testing and Deployment
**Topic:** Failed update rollback
**Day:** 25

A pipeline updates a stack with a CloudFormation service role. During the update, an administrator removes `lambda:UpdateFunctionConfiguration` from that role. The update fails for another reason, and the stack ends in `UPDATE_ROLLBACK_FAILED`. All resources of the stack still exist and serve customers.

What should the developer do to get the stack working again?

- A. Restore the permission of the role, and deploy the corrected template at once
- B. Continue the update rollback, and skip all resources that couldn't be rolled back
- C. Restore the permission of the role, and continue the update rollback
- D. Delete the stack, restore the permission, and create the stack from the last good template

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The rollback failed because the role may not change the function back. Once this cause is removed, the rollback can finish, and the stack accepts updates again. Deleting the stack would interrupt a service that customers use. A stack in `UPDATE_ROLLBACK_FAILED` accepts no new update. Skipping resources is a last resort, because the stack's state then no longer matches reality.

</details>

## Question 29

**Domain:** Security
**Topic:** Old CloudTrail events
**Day:** 11

A security team asks in December who deleted an IAM role in the previous May. The account has never had a trail. The CloudTrail event history doesn't show the event.

What is the correct explanation, and what should the team do for the future?

- A. The event history covers only 90 days, so the team creates a trail to Amazon S3
- B. IAM isn't supported by CloudTrail, so the team uses drift detection each day
- C. Deleting a role is a data event, so the team turns on data events for IAM
- D. The event history shows only failed calls, so the team turns on access logs

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** CloudTrail's event history keeps management events for 90 days, and a deletion in May is older than that. A trail stores the events in an S3 bucket for as long as the company wants, starting from its creation. Deleting a role is a management event, not a data event. CloudTrail records successful and failed calls, and it does support IAM.

</details>

## Question 30

**Domain:** Security
**Topic:** Cross-account S3 and KMS
**Day:** 25

A partner's role in account B must download reports from a bucket in account A. The objects are encrypted with a customer managed key in account A. The bucket policy in account A and the IAM policy in account B both allow `s3:GetObject`. The downloads fail with an error that mentions `kms:Decrypt`.

Which TWO changes are needed? (Select TWO.)

- A. Allow the partner's role to use `kms:Decrypt` in the key policy in account A
- B. Create a copy of the key's alias in account B, and use it for the downloads
- C. Allow `kms:Decrypt` on the key's ARN in the IAM policy of the role in account B
- D. Turn off Block Public Access for the bucket in account A
- E. Encrypt the objects again with the AWS managed key `aws/s3` in account A

<details>
<summary>Answer</summary>

**Answer:** A, C

**Explanation:** Cross-account access to a key needs both sides, just as for the bucket: the key policy in the key's account and an IAM policy in the caller's account. The bucket isn't public, and it needn't be. The key `aws/s3` can't be used from another account. An alias is only a name, and gives no access to a key elsewhere.

</details>
