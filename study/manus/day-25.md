# Day 25: Deployment and production incident scenarios

**Domain:** Troubleshooting and Optimization (22%)

Today is practice for the hardest kind of exam question: several answers would do something useful, but only one removes the cause. You use the same five steps for every incident, so that you never guess from the symptom alone.

## Objectives

- [ ] Use the same five steps for every incident
- [ ] Find the cause of `AccessDenied` in Lambda, ECS, S3 and KMS
- [ ] Tell the 403, 429 and 5xx responses of API Gateway apart
- [ ] Explain why an ECS task stopped or stays unhealthy
- [ ] Find the first error in a failed deployment or stack
- [ ] Choose the smallest safe fix, and say how to verify it

## Core concepts

### Five steps

```flow
**1. Component:** which part fails first?
**2. Evidence:** which metric, log, event or policy shows it?
**3. Cause:** what is the most likely reason?
**4. Fix:** what is the smallest safe change?
**5. Proof:** how do you see that it works?
```

If a release came just before the incident, **roll back first** and look for the cause afterwards. Users don't wait for your analysis.

A small fix changes one thing. `"Action": "*"`, a public bucket or a timeout of 30 minutes may silence the error, but each opens a new problem. In the exam, those are the wrong answers.

### Where is the evidence?

| Question | Look at |
| --- | --- |
| What did my code say? | CloudWatch Logs |
| Since when, and how often? | CloudWatch metrics |
| Which call in the chain was slow? | AWS X-Ray |
| Who changed or called what? | **CloudTrail** |
| Why did the task stop? | ECS: `stoppedReason`, and the service events |
| Why did the stack fail? | CloudFormation events: the **first** failure |
| Why did the build or deployment fail? | CodeBuild log, or the CodeDeploy lifecycle events |

### Read an AccessDenied message

```text
User: arn:aws:sts::111122223333:assumed-role/orders-role/orders is not authorized to perform:
dynamodb:PutItem on resource: arn:aws:dynamodb:ap-southeast-2:111122223333:table/orders
because no identity-based policy allows the dynamodb:PutItem action
```

It answers four questions: **who** (is it the role that you expect?), **which action**, **which resource**, and often **which kind of policy**.

| The message says | Meaning | Fix |
| --- | --- | --- |
| "no identity-based policy allows" | Nothing gives permission | Add this action on this resource to the role |
| "with an explicit deny in ..." | A policy forbids it | Find that policy. Another `Allow` doesn't help |
| "no permissions boundary allows" | The boundary is narrower than the role | Extend the boundary, if that is right |
| A `kms:` action | The key is the problem, not the bucket or queue | Key policy or IAM permission for the key |

## Incident playbook

### 1. AccessDenied from Lambda or ECS

| Step | Answer |
| --- | --- |
| Component | The code's call to another service |
| Evidence | The log with the ARN of the role. In ECS: is it the task role, or the execution role? |
| Cause | The action or the resource is missing in the role. In DynamoDB, often the **index** ARN is missing: `table/orders/index/*` |
| Fix | One action on one resource. In ECS: your code uses the **task role**. Images, logs at start and secrets in the task definition use the **execution role** |
| Proof | Repeat the call. Test the policy with the IAM policy simulator |

### 2. Lambda: timeout or throttling

| | Timeout | Throttling |
| --- | --- | --- |
| Evidence | `Task timed out after 3.00 seconds`, and `Duration` at the limit | `Throttles` above 0, 429 or `TooManyRequestsException`. **No log**, because the code never ran |
| Causes | A slow dependency, too little memory, no route from the VPC | Reserved concurrency too low, or the account's limit reached |
| Fix | Find what it waits for. In a VPC: NAT gateway or endpoint | Raise the reservation or the quota, shorten the duration, or use a queue |
| Proof | `Duration` p99 is well below the timeout | `Throttles` stays at 0 under load |

### 3. API Gateway: 403, 429 and 5xx

| Code | Message or sign | Cause |
| --- | --- | --- |
| 401 | `Unauthorized` | Token missing or invalid |
| 403 | `Missing Authentication Token` | The path or method **doesn't exist** on this stage, or the request isn't signed |
| 403 | `Forbidden` | API key missing or wrong, or AWS WAF |
| 403 | `User is not authorized...` | The authoriser or the resource policy says no |
| 429 | `Too Many Requests`, `Limit Exceeded` | Throttling, or the usage plan's quota |
| 500 | `Internal server error` | Often: API Gateway **may not invoke** the function, or the authoriser fails |
| 502 | `Internal server error` | The function crashed, or its answer has the **wrong format**: no `statusCode`, or a `body` that isn't text |
| 503 | `Service Unavailable` | The backend isn't available |
| 504 | `Endpoint request timed out` | The backend needs longer than the integration timeout |

Turn on **execution logs** for the stage to see which step fails. The access log shows who called, and which status they got.

### 4. S3 and KMS

```flow
Is the action in the **IAM policy**, with the right ARN: `bucket/*` for objects, `bucket` for listing?
Does the **bucket policy** contain a `Deny`, for example for requests without TLS?
Is the bucket in another **account**? Then both sides must allow
Is the object encrypted with **SSE-KMS**? Then the caller needs the key too
Does **Block Public Access** stop a public policy?
```

- Reading an SSE-KMS object needs `kms:Decrypt`, and writing one needs `kms:GenerateDataKey`. A multipart upload needs both.
- The AWS managed key `aws/s3` can't be shared with another account. Use a customer managed key.
- A missing object gives **403** instead of 404 if the caller has no `s3:ListBucket`.

### 5. ECS: stopped, no image, unhealthy

| Sign | Cause | Fix |
| --- | --- | --- |
| `CannotPullContainerError`, "not found" | Wrong image name or tag | Correct the task definition |
| `CannotPullContainerError`, timeout | No way to ECR | NAT gateway, or endpoints for ECR **and** S3 |
| `CannotPullContainerError`, 403 | Execution role lacks ECR permission | `AmazonECSTaskExecutionRolePolicy` |
| `ResourceInitializationError`, secret | The execution role may not read the secret, or there is no route | Permission or network |
| `OutOfMemoryError`, exit code 137 | Memory limit reached | More memory, or find the leak |
| Essential container exited, code 1 | The application crashed | The application's log |
| `failed ELB health checks` | Wrong port or path, security group, or a slow start | Correct it, or set a **health check grace period** |

### 6. CodePipeline and CodeDeploy

| Sign | Cause | Fix |
| --- | --- | --- |
| Source stage fails | The connection isn't approved, or the branch was renamed | Complete the connection |
| Build fails with `AccessDenied` | The **CodeBuild role**, not your own user | Add the action to that role |
| `BeforeAllowTraffic` fails | The validation function found an error, or never reported a result | Its log. It must call `PutLifecycleEventHookExecutionStatus` |
| On EC2: many skipped events | The CodeDeploy agent doesn't run, or has no permission | Agent, instance profile |
| Rolled back, although the code is fine | An alarm was already on before the release | Correct the alarm |

After a CodeDeploy rollback, the pipeline doesn't try again by itself. Correct the cause and release the change again.

### 7. CloudFormation: rollback and drift

| Status | Meaning | Next step |
| --- | --- | --- |
| `ROLLBACK_COMPLETE` | The first creation failed | Delete the stack. It **can't be updated** |
| `UPDATE_ROLLBACK_COMPLETE` | The update failed, and the old state is back | Read the first failed event, correct it, deploy again |
| `UPDATE_ROLLBACK_FAILED` | The way back failed too | Remove the cause, then **continue the update rollback**. As a last resort, skip a resource |
| `DELETE_FAILED` | Something can't be deleted, often a bucket with objects | Empty it, or retain it, and delete again |
| Drift `MODIFIED` | Someone changed it outside the stack | Put the change in the template, or deploy the template's value again |

`Resource creation cancelled` is never the cause. It only means that another resource failed first.

To examine a failed creation, use the option to **preserve successfully provisioned resources**. The stack then keeps what worked.

## Exam traps and keywords

| If you see | Think |
| --- | --- |
| "MOST likely cause" | Which answer explains **every** detail in the scenario? |
| "What should the developer do FIRST?" | Restore service, or collect evidence. Not rebuild |
| "It worked until yesterday" | A change: CloudTrail, the last deployment, drift |
| "Works in one account, not in the other" | Cross-account policy, KMS key |
| "No entries in the log" | The code never ran: throttling, permission to invoke, or no permission for logs |
| "Only some requests fail" | One bad target, one Availability Zone, throttling, or a canary |

- **Trap: `AccessDenied` from S3 is always about S3.** With SSE-KMS, it is often the key.
- **Trap: the execution role for application calls in ECS.** Your code uses the task role.
- **Trap: the last CloudFormation event is the cause.** Look for the first failure.
- **Trap: a longer timeout for a function without a network route.** It only fails later.

## Hands-on lab

Seven incidents on paper. This costs nothing, and it is exactly what the exam asks for.

- [ ] For each incident, write one line for each of the five steps **before** you read the solution. Allow three minutes each.

| | Incident |
| --- | --- |
| **A** | After a release, a function gets `AccessDeniedException` for `dynamodb:Query` on `table/orders/index/by-status`. `GetItem` on the table still works. |
| **B** | A function joined a VPC yesterday. Since then, its calls to Secrets Manager end with `Task timed out after 10.00 seconds`. |
| **C** | A new function behind a REST API returns 502 to every client. Its own log shows a successful run that returned `{"orderId": "7"}`. |
| **D** | A partner account can list your bucket, but every download fails with `AccessDenied`. The objects use SSE-KMS with the key `aws/s3`. |
| **E** | An ECS service on Fargate starts new tasks every two minutes. The application needs 90 seconds to start. The events say `failed ELB health checks`. |
| **F** | A stack is in `UPDATE_ROLLBACK_FAILED`. Someone had deleted a queue of this stack by hand. |
| **G** | A canary release is rolled back each time, almost as soon as it starts. The new version's log shows no errors. The alarm watches the error rate of the **whole** API, and has been on since last week. |

- [ ] Compare with these solutions:

| | Cause | Smallest safe fix | Proof |
| --- | --- | --- | --- |
| **A** | The release added a query on an index, and the policy names only the table | Allow `dynamodb:Query` on that index ARN | The query returns items |
| **B** | A function in a VPC has no internet access by itself | Interface endpoint for Secrets Manager, with a security group that allows port 443 | `Duration` drops back to normal |
| **C** | The answer isn't in the proxy format | Return `statusCode` and a `body` as text | 200 from the client |
| **D** | The AWS managed key can't be shared | Customer managed key, whose policy allows the partner. Encrypt the objects again. The partner's role needs `kms:Decrypt` | The partner downloads one file |
| **E** | The load balancer checks before the application is ready | Health check grace period of more than 90 seconds | The deployment reaches a steady state |
| **F** | The rollback wants to change a queue that no longer exists | Create the queue again with the same name, or skip it, and continue the rollback | `UPDATE_ROLLBACK_COMPLETE`, then drift detection |
| **G** | The alarm measures something else and was already on | An alarm on the **new version** of the function | The release ends, and a deliberate error still rolls back |

- [ ] For each one, name an answer that sounds good but is too broad. (For A: `dynamodb:*` on all tables.)
- [ ] Take two incidents from your own error log, and describe them in the same five steps.
- [ ] Optional: cause A or C in your stack from Day 22 or 24, find it with the logs only, and delete the stack afterwards.

## Flashcards

- What are the five steps for an incident? :: Component, evidence, cause, smallest safe fix, proof.
- What do you do first when a release causes an incident? :: Roll back, then look for the cause.
- Why does a throttled function write no log? :: The code never ran.
- What does `Missing Authentication Token` often mean? :: The path or method doesn't exist on the stage.
- What are two causes of a 502 from API Gateway with Lambda? :: The function crashed, or its answer has the wrong format.
- Which role pulls the image in ECS? :: The execution role. (With EC2 instances, the instance role can do it too.)
- What does exit code 137 suggest? :: The container was killed, often because it ran out of memory.
- Which permission does an upload with SSE-KMS need? :: `kms:GenerateDataKey`
- What can you do with a stack in `ROLLBACK_COMPLETE`? :: Only delete it.
- How do you leave `UPDATE_ROLLBACK_FAILED`? :: Remove the cause, and continue the update rollback.
- What shows who deleted a resource? :: CloudTrail.
- What gives a slow-starting ECS task time? :: The health check grace period.

## Sources

- [Troubleshooting Lambda invocations](https://docs.aws.amazon.com/lambda/latest/dg/troubleshooting-invocation.html)
- [API Gateway response types](https://docs.aws.amazon.com/apigateway/latest/developerguide/supported-gateway-response-types.html)
- [Access denied errors in S3](https://docs.aws.amazon.com/AmazonS3/latest/userguide/troubleshoot-403-errors.html)
- [ECS stopped task errors](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/stopped-task-error-codes.html)
- [ECS image pull errors](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/task_cannot_pull_image.html)
- [ECS services with load balancers](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/troubleshoot-service-load-balancers.html)
- [Troubleshooting CloudFormation](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/troubleshooting.html)
- [Stack failure options](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/stack-failure-options.html)
- [CodeDeploy rollbacks](https://docs.aws.amazon.com/codedeploy/latest/userguide/deployments-rollback-and-redeploy.html)

## Question 1

**Domain:** Security
**Topic:** KMS and S3

A Lambda function uploads files to an S3 bucket. After the bucket's default encryption was changed to SSE-KMS with a customer managed key, every upload fails with `AccessDenied`. The function's role allows `s3:PutObject`.

What is the smallest change that solves this?

- A. Allow the role to use `kms:GenerateDataKey` on that key
- B. Allow the role to use `s3:*` on the bucket
- C. Turn off Block Public Access for the bucket
- D. Allow `kms:*` on all keys in the account

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** To write an SSE-KMS object, the caller needs a data key from KMS. The S3 permission already exists, so more S3 actions don't help. Public access has nothing to do with a signed request. `kms:*` on all keys would work, but is far more than necessary.

</details>

## Question 2

**Domain:** Troubleshooting and Optimization
**Topic:** API Gateway errors

A developer adds a new method to a REST API and tests it successfully in the console. Clients who call it on the stage URL receive 403 with the message `Missing Authentication Token`. The method needs no authorisation.

What is the MOST likely cause?

- A. The clients have to send an API key
- B. The Lambda function has no permission to write logs
- C. The API hasn't been deployed to the stage since the change
- D. The usage plan's quota is used up

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The stage still serves the older snapshot, in which the method doesn't exist, and API Gateway answers with this message. A missing API key gives `Forbidden`. Missing log permission doesn't affect the response. A used-up quota gives 429.

</details>

## Question 3

**Domain:** Troubleshooting and Optimization
**Topic:** ECS tasks

Tasks of an Amazon ECS service on AWS Fargate run in private subnets without a NAT gateway. After the cluster moved to a new VPC, all tasks stop with `CannotPullContainerError` and a timeout. The image is in Amazon ECR.

What should the developer do?

- A. Add ECR permissions to the task role
- B. Push the image again with the tag `latest`
- C. Raise the task's memory
- D. Create VPC endpoints for Amazon ECR and Amazon S3

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** A timeout points to the network. ECR needs its interface endpoints, and an S3 gateway endpoint for the image layers. Missing permission would give an access error, and the execution role would be responsible. The tag and the memory have nothing to do with a timeout.

</details>

## Question 4

**Domain:** Testing and Deployment
**Topic:** Stack failures

A CloudFormation stack update fails. The events show several resources with `Resource creation cancelled`, and the stack returns to `UPDATE_ROLLBACK_COMPLETE`.

How does the developer find the cause?

- A. Run drift detection on the stack
- B. Find the first event with a failed status, and read its status reason
- C. Read the most recent event in the list
- D. Delete the stack and create it again

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The cancelled resources only stopped because another one failed first. That first failed event contains the reason. Drift detection finds manual changes, not failed updates. The newest event only reports the end of the rollback. Deleting the stack could destroy data, and explains nothing.

</details>

## Question 5

**Domain:** Troubleshooting and Optimization
**Topic:** Lambda without logs

Users of an application get errors. The Lambda function behind it writes nothing to its log for the failed requests, but it logs the successful ones normally.

Which TWO causes fit? (Select TWO.)

- A. The function is throttled, because its reserved concurrency is used up
- B. The function's role has no permission to write logs
- C. API Gateway rejects the failed requests in the authoriser
- D. The function's timeout is too short
- E. The function throws an exception in its handler

<details>
<summary>Answer</summary>

**Answer:** A, C

**Explanation:** In both cases, the function's code never runs, so there is nothing to log. Without log permission, the successful requests would be missing as well. A timeout and an exception both leave entries in the log.

</details>
