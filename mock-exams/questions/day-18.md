# Day 18: CodePipeline and CodeDeploy

## Question 1

**Domain:** Testing and Deployment
**Topic:** Linear traffic shifting
**Day:** 18

A new version of a Lambda function should take over in equal steps: 10% more of the traffic every 3 minutes, until it receives everything.

Which deployment configuration should the developer choose?

- A. `CodeDeployDefault.LambdaAllAtOnce`
- B. `CodeDeployDefault.LambdaLinear10PercentEvery3Minutes`
- C. `CodeDeployDefault.LambdaCanary10Percent5Minutes`
- D. `CodeDeployDefault.HalfAtATime`

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Linear means many equal steps, and the name gives the size and the interval. The canary configuration has only two steps: 10%, and later the other 90%. `LambdaAllAtOnce` moves all traffic immediately, and `HalfAtATime` is for EC2 or on-premises servers.

</details>

## Question 2

**Domain:** Testing and Deployment
**Topic:** Holding back releases
**Day:** 18

A shop allows no production releases during a week of sales. Developers continue to push code, and the pipeline must still build it and deploy it to the test environment.

What is the SIMPLEST solution?

- A. Disable the transition out of the source stage
- B. Remove the CodeBuild action from the build stage
- C. Delete the pipeline and create it again after the sale
- D. Disable the transition into the production stage

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** A disabled transition stops executions before that stage, while the earlier stages keep working. If it is disabled after the source stage, nothing is built or tested. The build action is needed for the test environment, and deleting the pipeline stops everything and loses its history.

</details>

## Question 3

**Domain:** Testing and Deployment
**Topic:** Choosing a strategy
**Day:** 18

A web application on Amazon EC2 instances gets a risky release. The team must be able to return to the old version within seconds, and accepts the cost of extra instances for a day.

Which deployment should the team use?

- A. An in-place deployment with `AllAtOnce`
- B. A blue/green deployment
- C. An in-place deployment with `HalfAtATime`
- D. An in-place deployment with `OneAtATime`

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** With blue/green, the old instances keep running beside the new ones, so going back only means switching the traffic. All three in-place configurations overwrite the old version on the servers. To go back, they must deploy it again, which takes longer.

</details>

## Question 4

**Domain:** Testing and Deployment
**Topic:** Starting releases from tags
**Day:** 18

A pipeline should start only when somebody pushes a Git tag such as `v2.4.0`. Normal commits to the main branch must not start it.

What should the developer use?

- A. A V1 pipeline with a disabled source transition
- B. A V1 pipeline with a manual approval in its first stage
- C. A V2 pipeline with a trigger for Git tags
- D. A V2 pipeline in the parallel execution mode

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** V2 pipelines have triggers that filter by tag, branch or pull request. An approval would still start an execution for each commit. The parallel mode decides how executions run beside each other, not what starts them, and a disabled transition holds every execution back.

</details>

## Question 5

**Domain:** Testing and Deployment
**Topic:** Servers in a rolling deployment
**Day:** 18

CodeDeploy deploys in place to 8 EC2 instances. During the deployment, at least 7 of them must continue to serve users. No extra instances are allowed.

Which deployment configuration meets this requirement?

- A. `CodeDeployDefault.HalfAtATime`
- B. `CodeDeployDefault.LambdaCanary10Percent5Minutes`
- C. `CodeDeployDefault.OneAtATime`
- D. `CodeDeployDefault.AllAtOnce`

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** `OneAtATime` updates a single instance and leaves the other 7 in service. `HalfAtATime` may take 4 instances out at once, and `AllAtOnce` all 8. The canary configuration shifts the traffic of a Lambda alias and doesn't apply to EC2 instances.

</details>

## Question 6

**Domain:** Testing and Deployment
**Topic:** Gradual releases with AWS SAM
**Day:** 18

A SAM template defines a Lambda function. The developer wants each deployment to shift the traffic gradually and to return to the old version when an alarm goes off.

Which TWO properties should the developer add to the function? (Select TWO.)

- A. `AutoPublishAlias`
- B. `Layers`
- C. `EventInvokeConfig`
- D. `ReservedConcurrentExecutions`
- E. `DeploymentPreference`

<details>
<summary>Answer</summary>

**Answer:** A, E

**Explanation:** `AutoPublishAlias` publishes a version and moves an alias to it, and `DeploymentPreference` sets the type of shifting and the alarms. `EventInvokeConfig` is about asynchronous invocations, `ReservedConcurrentExecutions` limits parallel requests, and `Layers` adds shared code.

</details>

## Question 7

**Domain:** Testing and Deployment
**Topic:** Simulating errors
**Day:** 15

A function must wait and try again when DynamoDB answers with `ThrottlingException`. The developer wants a unit test in Python that proves this in every build, without a call to AWS.

What should the developer use?

- A. `sam remote invoke`, with an event that contains the error
- B. `sam local generate-event`, with DynamoDB as the source
- C. A load test against a table with very little capacity
- D. Botocore Stubber, with the error as a prepared response

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** The Stubber returns prepared answers, including errors, so the test is fast and gives the same result each time. `sam remote invoke` runs the function in AWS. A generated event is input for the function and not an answer from DynamoDB. A load test needs real services and doesn't throttle reliably.

</details>

## Question 8

**Domain:** Testing and Deployment
**Topic:** Exposure during a canary
**Day:** 18

A Lambda function is deployed with `LambdaCanary10Percent5Minutes`. Automatic rollback is turned on for a CloudWatch alarm. Two minutes after the start of the deployment, the alarm goes off.

What happens?

- A. CodeDeploy waits for 5 minutes before it can start a rollback
- B. CodeDeploy deletes the alias and leaves `$LATEST` in service
- C. CodeDeploy sends the 10% of traffic back to the old version
- D. CodeDeploy sends the other 90% of traffic to the new version

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** After two minutes, only the first 10% has moved, and the alarm makes CodeDeploy shift it back at once. The 5 minutes are the time before the second step, not a delay for the rollback. The remaining 90% moves only if no alarm goes off, and the alias stays, because it is what directs the traffic.

</details>

## Question 9

**Domain:** Testing and Deployment
**Topic:** Approval before a stack update
**Day:** 18

A pipeline updates a production stack with CloudFormation. A manager must see which resources would be replaced, and then decide.

Which order of actions fits?

- A. Create a change set, execute the change set, manual approval
- B. Manual approval, create a change set, execute the change set
- C. Manual approval, run drift detection, update the stack directly
- D. Create a change set, manual approval, execute the change set

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** The change set must exist before the approval, so that the manager can read it, and it is executed only afterwards. With the approval first, there is nothing to review yet. An approval at the end comes too late, and drift detection shows manual changes, not the planned ones.

</details>

## Question 10

**Domain:** Troubleshooting and Optimization
**Topic:** Retrying a stage
**Day:** 18

A pipeline has the stages Source, Build, Test and Production. An integration test in the Test stage fails, because an external test service was down for ten minutes. The service works again. The team wants to continue with the same artifact, without a new build.

What should the team do?

- A. Push an empty commit to the repository
- B. Roll the stage back to the last successful execution
- C. Disable and enable the transition into the Test stage
- D. Retry the failed stage

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** A retry runs the failed stage again in the same execution, with the same artifact. An empty commit starts a new execution with a new build. A transition only holds executions back and doesn't repeat a failed action. A rollback would put an older version into the stage.

</details>

## Question 11

**Domain:** Development with AWS Services
**Topic:** Recursive S3 events
**Day:** 6

A function is invoked for each new object in a bucket. It writes a smaller copy of the image to the same bucket, under the same prefix. Within minutes, the number of invocations rises without end.

What should the developer change?

- A. Send the events through an SQS FIFO queue, which removes the duplicates
- B. Turn on versioning, so that each copy becomes a new version of the first image
- C. Write the copies to another bucket or a prefix that doesn't trigger the function
- D. Give each copy the user metadata `x-amz-meta-copy: true` during the upload

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Each copy is a new object, so it triggers the function again. Separating the output breaks the loop. With versioning, a new version is still a created object. S3 can't send events to a FIFO queue, and S3 event filters use the key's prefix and suffix, not metadata.

</details>

## Question 12

**Domain:** Testing and Deployment
**Topic:** Stage duration
**Day:** 18

A stage in CodePipeline contains these actions:

```text
Action             runOrder   Duration
DeployTest         1          4 minutes
IntegrationTests   2          6 minutes
SecurityScan       2          3 minutes
```

How long does the stage take, if no action has to wait?

- A. 13 minutes
- B. 6 minutes
- C. 10 minutes
- D. 7 minutes

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Actions with the same `runOrder` run in parallel, and a higher number starts when the lower one is finished. So the stage takes 4 minutes and then the longer of the two parallel actions, 6 minutes. The result 13 adds all actions, 7 uses the shorter parallel action, and 6 ignores the deployment.

</details>

## Question 13

**Domain:** Testing and Deployment
**Topic:** Blue/green on Amazon ECS
**Day:** 18

A team wants CodeDeploy to run blue/green deployments for an Amazon ECS service.

What does the setup need?

- A. A function alias with two published versions
- B. A load balancer with two target groups
- C. An AppSpec file with a list of files to copy
- D. The CodeDeploy agent in each container

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** CodeDeploy starts the new tasks in the second target group and then moves the load balancer's traffic to it. The agent is needed only on EC2 or on-premises servers. An alias belongs to Lambda deployments. The AppSpec file for ECS names the task definition, the container and the port, and doesn't copy files.

</details>

## Question 14

**Domain:** Troubleshooting and Optimization
**Topic:** Unanswered approvals
**Day:** 18

A pipeline waits at a manual approval action. The only reviewer returns after a holiday of ten days and wants to approve the release.

What does the reviewer find?

- A. The approval action failed after 7 days
- B. The approval action still waits for an answer
- C. The release was approved automatically after 7 days
- D. The execution returned to the source stage after 24 hours

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** An approval without an answer fails after 7 days, and the stage fails with it. The team can retry the stage and get a new approval request. CodePipeline doesn't wait longer, never approves on its own, and doesn't send an execution back to an earlier stage.

</details>

## Question 15

**Domain:** Security
**Topic:** AWS WAF and API types
**Day:** 9

A team runs an API Gateway HTTP API. A review asks for AWS WAF rules against SQL injection in front of it. The team wants to keep the HTTP API.

What should the developer do?

- A. Put Amazon CloudFront in front, and attach the web ACL to it
- B. Turn on AWS Shield Standard, and add the rules there
- C. Attach the web ACL to the Lambda function behind the API
- D. Attach the web ACL to the stage of the HTTP API

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** AWS WAF doesn't attach to an HTTP API, but it protects CloudFront, which can forward requests to the API. For CloudFront, the web ACL is created in `us-east-1`. A Lambda function isn't a resource that WAF protects. Shield Standard works against DDoS attacks and has no rules for SQL injection.

</details>

## Question 16

**Domain:** Troubleshooting and Optimization
**Topic:** First ApplicationStop
**Day:** 18

A developer deploys an application to a new EC2 instance with CodeDeploy for the first time. The bundle contains an `ApplicationStop` script, but its output never appears. All other hooks run, and the deployment succeeds. In the second deployment, the script runs.

What is the reason?

- A. The script runs only if `ValidateService` has failed before
- B. The script is taken from the bundle of the previous deployment
- C. The agent skips a script that has no `timeout` in the AppSpec file
- D. The first deployment to an instance is always blue/green

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** `ApplicationStop` runs before the new bundle is in place, so CodeDeploy uses the script from the version that is installed. On a new instance, there is none. The hook doesn't depend on `ValidateService`, a `timeout` is optional, and the type of deployment is a setting of the deployment group.

</details>

## Question 17

**Domain:** Troubleshooting and Optimization
**Topic:** Retained resources
**Day:** 16

A template contains a DynamoDB table with the fixed name `orders` and `DeletionPolicy: Retain`. A developer deleted the stack. When they create it again from the same template, the creation fails with a message that `orders` already exists.

What is the cause?

- A. Another stack in the Region still imports the name of the table
- B. The table was kept when the stack was deleted, and it still has this name
- C. The table was deleted, and its name is locked for the next 24 hours
- D. The change set of the deleted stack must be executed before a new one

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** `Retain` leaves the table in the account when its stack is deleted, and a table name must be unique in an account and Region. The developer can import the table into the new stack, or use another name. Table names aren't locked after a deletion, an import would have stopped the change to the export, and a deleted stack has no open change set.

</details>

## Question 18

**Domain:** Testing and Deployment
**Topic:** Checks on EC2
**Day:** 18

CodeDeploy reports success, but the application on the servers answers with errors. This is the hooks section of the AppSpec file:

```yaml
hooks:
  ApplicationStop:
    - location: scripts/stop.sh
  ApplicationStart:
    - location: scripts/start.sh
```

The deployment should fail if the started application doesn't answer correctly. What should the developer add?

- A. A `BeforeInstall` hook that runs a health check script
- B. A `ValidateService` hook that runs a health check script
- C. A `BeforeAllowTraffic` hook that names a Lambda function
- D. A `post_build` phase that runs a health check script

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** `ValidateService` is the last hook on EC2 and runs after the application has started, so a failing script makes the deployment fail. `BeforeAllowTraffic` with a Lambda function is for Lambda and ECS deployments. `BeforeInstall` runs before the new files are copied, and `post_build` belongs to CodeBuild.

</details>

## Question 19

**Domain:** Troubleshooting and Optimization
**Topic:** Throttling between stages
**Day:** 4

A load test against the `dev` stage of a REST API uses so many requests that clients of other APIs in the same account and Region receive 429 errors.

What should the developer do?

- A. Turn on caching for the `GET` methods of the `dev` stage
- B. Set a lower throttling limit on the `dev` stage
- C. Create a new deployment of the REST API for each stage
- D. Raise the reserved concurrency of the functions behind `prod`

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** All APIs share the account's limit in a Region, so a limit on this stage stops the test from using it up. Cached answers still count as requests to API Gateway. A deployment is a snapshot of the API and has no influence on limits, and reserved concurrency limits Lambda, not API Gateway.

</details>

## Question 20

**Domain:** Troubleshooting and Optimization
**Topic:** Callers and aliases
**Day:** 18

A team turned on canary deployments for a Lambda function with the alias `live`. After each release, all users get the new code at once. The API's integration uses this ARN:

```text
arn:aws:lambda:ap-southeast-2:111122223333:function:orders
```

What should the developer change?

- A. The integration, so that it uses the ARN that ends in `:orders:live`
- B. The integration, so that it uses the ARN that ends in `:orders:$LATEST`
- C. The deployment configuration, from canary to linear with smaller steps
- D. The alias, so that it points to `$LATEST` and not to a published version

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** CodeDeploy shifts the traffic of the alias, but an ARN without an alias leads to `$LATEST`, which has the new code immediately. Naming `$LATEST` explicitly means the same. Another configuration also works only through the alias, and an alias can shift traffic only between published versions.

</details>

## Question 21

**Domain:** Security
**Topic:** Reviewing AI prompts
**Day:** 13

A security team must be able to read the full prompts and answers of an application on Amazon Bedrock for the next two weeks. CloudTrail is on, but it shows only who called the API.

What should the developer do?

- A. Turn on CloudTrail for all Regions, and open the call's event history
- B. Add a guardrail with a sensitive information filter, and read its results
- C. Turn on model invocation logging, and restrict and encrypt its destination
- D. Add an interface endpoint for `bedrock-runtime`, and read its flow logs

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Model invocation logging can store full prompts and answers, and it is off by default. The destination then holds sensitive text, so it needs encryption, few readers and a short retention. CloudTrail never contains the prompt's text. A guardrail checks or masks content, and an endpoint is only a network path.

</details>

## Question 22

**Domain:** Testing and Deployment
**Topic:** Alarms during a stack update
**Day:** 18

A CloudFormation stack contains an API, functions and a queue. If an alarm for failed orders goes off during a stack update, the whole stack should return to its earlier state automatically.

What should the developer configure?

- A. A rollback trigger with the alarm for the stack
- B. Termination protection for the stack and its resources
- C. Drift detection that starts when the alarm goes off
- D. A stack policy that denies updates while the alarm is on

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** With a rollback trigger, CloudFormation watches the alarm during the update and rolls the stack back when it goes off. A stack policy has no link to alarms. Drift detection reports manual changes and restores nothing, and termination protection only prevents deletion.

</details>

## Question 23

**Domain:** Troubleshooting and Optimization
**Topic:** Choosing a rollback alarm
**Day:** 18

CodeDeploy is set to roll back when a CloudWatch alarm goes off. The alarm watches CPU use above 20%, which is normal for this application, so it is almost always on. Every release is now rolled back, although users see no errors.

What should the team do?

- A. Add a manual approval that ignores the state of the alarm
- B. Change the deployment from a canary to a linear configuration
- C. Use an alarm on errors or latency that users would notice
- D. Turn off automatic rollback and ask users to report errors

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** An alarm that is always on blocks every release, so it should watch something that shows real harm, such as errors, latency or failed orders. Without automatic rollback, bad releases would stay longer. A linear deployment reacts to the same alarm, and an approval doesn't change what CodeDeploy does with it.

</details>

## Question 24

**Domain:** Security
**Topic:** Invoking across accounts
**Day:** 3

An application in account A runs with the role `reports-app`. It must call a Lambda function in account B directly with the AWS SDK, without assuming another role.

Which TWO permissions are needed? (Select TWO.)

- A. The trust policy of the execution role in account B names `reports-app` as a principal
- B. The execution role in account B allows `lambda:InvokeFunction` on the function
- C. The resource-based policy of the function allows `reports-app` to invoke it
- D. The execution role in account B allows `sts:AssumeRole` on `reports-app`
- E. The policy of `reports-app` allows `lambda:InvokeFunction` on the function

<details>
<summary>Answer</summary>

**Answer:** C, E

**Explanation:** A call from another account must be allowed on both sides: by the caller's own policy, and by the resource-based policy of the function. The execution role says what the function may do after it has started, so `lambda:InvokeFunction` there doesn't help the caller. Its trust policy is for the Lambda service, which assumes that role. The function doesn't take over the role `reports-app`, so `sts:AssumeRole` isn't needed.

</details>

## Question 25

**Domain:** Troubleshooting and Optimization
**Topic:** Missing AppSpec file
**Day:** 17

A CodeBuild project produces the bundle for a CodeDeploy deployment to EC2 instances. The repository contains `appspec.yml` and the folders `app` and `scripts`. The deployment fails, because the agent finds no AppSpec file. The buildspec ends like this:

```yaml
artifacts:
  files:
    - app/**/*
```

What should the developer do?

- A. Add `appspec.yml` and `scripts/**/*` to the artifact's files
- B. Move the content of `appspec.yml` to the `post_build` phase
- C. Rename `appspec.yml` to `buildspec.yml` in the repository
- D. Copy `appspec.yml` to each instance before the deployment

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The bundle contains only what the `artifacts` section lists, and here that is the folder `app`. CodeDeploy needs `appspec.yml` in the root of the bundle, and the scripts that it names. `buildspec.yml` is for CodeBuild, whose `post_build` phase doesn't run on the servers. A file copied by hand isn't part of the bundle.

</details>

## Question 26

**Domain:** Security
**Topic:** Setting up an approval
**Day:** 18

A release manager should receive an email when a pipeline waits for approval, and should be able to approve only this one action.

Which TWO steps should the developer take? (Select TWO.)

- A. Allow `codepipeline:StartPipelineExecution` on the pipeline
- B. Allow `codepipeline:PutApprovalResult` on the approval action's ARN
- C. Set an Amazon SNS topic on the approval action
- D. Allow `codepipeline:PutApprovalResult` on all pipelines
- E. Set an Amazon SQS queue as the action's output artifact

<details>
<summary>Answer</summary>

**Answer:** B, C

**Explanation:** The approval action can send a message to an SNS topic, to which the manager subscribes by email. `codepipeline:PutApprovalResult` with the action's ARN is the narrow permission to answer. On all pipelines, it would allow other approvals too. `codepipeline:StartPipelineExecution` starts a pipeline and approves nothing, and artifacts are files in S3, not queues.

</details>

## Question 27

**Domain:** Troubleshooting and Optimization
**Topic:** Metric filters and older logs
**Day:** 11

At 10:00, a developer creates a metric filter for the word `PaymentTimeout` in a log group. The metric shows no data for the errors that happened between 08:00 and 09:00, although the log contains them.

How can the developer count these earlier errors?

- A. Raise the retention period of the log group and wait
- B. Create the metric filter again with an earlier start time
- C. Turn on CloudTrail data events for the log group
- D. Search the log group with CloudWatch Logs Insights

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** A metric filter counts only events that arrive after its creation, but Logs Insights can query the logs that already exist. A filter has no start time in the past. The retention period decides how long logs are kept, and CloudTrail records API calls, not the content of an application's log.

</details>

## Question 28

**Domain:** Security
**Topic:** Policies that only limit
**Day:** 8

A role in an AWS Organizations member account has a permissions boundary and one SCP that applies to it. Both contain this statement. The role has no other policies, and the table has no resource-based policy:

```json
{ "Effect": "Allow", "Action": "dynamodb:*", "Resource": "*" }
```

What happens when the role calls `GetItem` on a table in its own account?

- A. The call is denied, because neither policy grants access
- B. The call is allowed, because the SCP is above the boundary
- C. The call is denied, because a boundary can't contain DynamoDB
- D. The call is allowed, because both of the policies allow it

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** SCPs and permissions boundaries only set the most that is possible. The role still needs an allow in an identity-based or resource-based policy, and without one, the result is an implicit deny. Two limits together don't become a grant, whatever their level is, and a boundary may name any service.

</details>

## Question 29

**Domain:** Troubleshooting and Optimization
**Topic:** Hook functions
**Day:** 18

A Lambda function runs as the `BeforeAllowTraffic` hook of a deployment. Its log shows that all checks pass within 10 seconds, but the deployment waits for an hour and then fails:

```python
def handler(event, context):
    check_new_version()
    print("all checks passed")
    return {"status": "Succeeded"}
```

What is missing?

- A. A call to `PutLifecycleEventHookExecutionStatus` with the result
- B. A larger timeout for the hook function, of at least one hour
- C. A `ValidateService` entry in the AppSpec file of the deployment
- D. An `AfterAllowTraffic` hook that confirms the first hook's result

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** CodeDeploy doesn't read the function's return value. The hook must report its result through `PutLifecycleEventHookExecutionStatus`, or the deployment fails after an hour. The function already finishes in 10 seconds, so its timeout is fine. `AfterAllowTraffic` runs later and is optional, and `ValidateService` exists only for EC2 deployments.

</details>

## Question 30

**Domain:** Testing and Deployment
**Topic:** Rollbacks and data
**Day:** 18

A release removed a column from a database table in the same step as the code change. An alarm went off, and CodeDeploy rolled the code back. The old code now fails, because it needs the column.

How should the team plan such changes in future?

- A. Remove the column first, and deploy the code after the alarm has gone off
- B. Remove the column in a `BeforeAllowTraffic` hook, so that the rollback restores it
- C. Use a linear deployment, so that the column is removed in several equal steps
- D. First release code that works without the column, and remove the column later

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** A rollback restores code, not data, so each database change must fit both the old and the new version. When no running or earlier version needs the column, it can go. A hook's changes to a database aren't undone either, linear steps apply to traffic, and removing the column first breaks the running version.

</details>
