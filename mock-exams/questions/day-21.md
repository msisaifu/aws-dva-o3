# Day 21: Week 3 deployment review

## Question 1

**Domain:** Testing and Deployment
**Topic:** ECS capacity
**Day:** 19

A team runs a video model in a container. The container needs an instance type with a GPU and is busy all day. The team already uses Amazon ECS and wants to keep its task definitions and pipelines.

Which capacity should the team choose for this service?

- A. AWS Fargate, with the largest CPU and memory values
- B. AWS Lambda, with a container image and 10,240 MB of memory
- C. Amazon ECS on Amazon EC2 instances with a GPU
- D. AWS Fargate, with a larger number of small tasks

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** With EC2 capacity, the team chooses the instance type, so a GPU is available, and steady use makes good use of the instances. Fargate offers CPU and memory but no choice of a GPU instance, whatever the size or number of tasks. Lambda has no GPU either, and it would replace the existing task definitions.

</details>

## Question 2

**Domain:** Testing and Deployment
**Topic:** Deployment configurations
**Day:** 18

A team releases a new version of a Lambda function. During the first five minutes, no more than 10% of the requests may reach it. After that, the release should finish as early as possible.

Which AWS CodeDeploy configuration fits BEST?

- A. `CodeDeployDefault.LambdaCanary10Percent5Minutes`
- B. `CodeDeployDefault.LambdaLinear10PercentEvery1Minute`
- C. `CodeDeployDefault.LambdaCanary10Percent15Minutes`
- D. `CodeDeployDefault.LambdaAllAtOnce`

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** This canary keeps 10% for five minutes and then moves everything, so the release takes about 5 minutes. The linear configuration reaches 20% after only one minute. The longer canary respects the limit but takes three times as long. All at once sends every request to the new version immediately.

</details>

## Question 3

**Domain:** Testing and Deployment
**Topic:** AWS SAM Globals
**Day:** 16

An AWS SAM template contains 20 functions. Each one repeats the same runtime, timeout and tracing setting, and a runtime update means 20 changes.

How can the developer keep these values in one place, with the LEAST change to the deployment?

- A. Put the values in the `Outputs` section, and import them in each function
- B. Move the shared settings to the `Globals` section
- C. Put each function in its own stack with a stack policy
- D. Move the shared settings to the `Conditions` section

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** `Globals` holds properties that all functions of a SAM template share, and a function can still override one. Outputs show or export values after a deployment, and the same stack can't import them. Twenty stacks make the work larger, and a stack policy only blocks updates. Conditions decide whether something is created and hold no settings.

</details>

## Question 4

**Domain:** Development with AWS Services
**Topic:** Lambda package types
**Day:** 3

A Lambda function needs a machine learning library together with several system libraries that aren't part of the runtime. Everything together has a size of 1.8 GB. The team wants to keep using Lambda.

How should the developer package the function?

- A. As a .zip file, with ephemeral storage raised to 4 GB
- B. As a .zip file, with the libraries divided over five layers
- C. As a .zip file that is uploaded through Amazon S3
- D. As a container image that includes all the libraries

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Lambda accepts container images up to 10 GB, and the image can contain any system library. The code and all layers of a .zip function share a limit of 250 MB unzipped, so neither layers nor an upload through S3 make room for this package. Ephemeral storage is for temporary files at run time and doesn't raise the package limit.

</details>

## Question 5

**Domain:** Testing and Deployment
**Topic:** CodeDeploy hooks on EC2
**Day:** 18

AWS CodeDeploy copies an application to Amazon EC2 instances. A script must change the owner of the copied files. It has to run after the copy and before the application starts.

In which hook does the script belong?

- A. `BeforeInstall`
- B. `ApplicationStop`
- C. `AfterInstall`
- D. `ValidateService`

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** This hook runs directly after CodeDeploy has copied the files and before `ApplicationStart`. In `BeforeInstall`, the new files aren't there yet. `ApplicationStop` comes even earlier and belongs to the previous version. `ValidateService` is the last hook, when the application already runs with the wrong owner.

</details>

## Question 6

**Domain:** Security
**Topic:** Policy validation
**Day:** 8

A team keeps its IAM policies as JSON files in Git. Before a merge, the pipeline should report syntax errors, security warnings and statements that are too broad. The policies aren't attached to any role yet.

Which tool should the pipeline use?

- A. The last accessed information of the role
- B. IAM Access Analyzer policy validation
- C. AWS CloudTrail event history for the account
- D. IAM Access Analyzer policy generation

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Policy validation checks a policy document and lists errors, warnings and overly broad statements, even before the policy is used. Last accessed information needs a role that has worked with its permissions. CloudTrail shows calls that were made and doesn't judge policies. Policy generation writes a new policy from past activity instead of checking an existing file.

</details>

## Question 7

**Domain:** Troubleshooting and Optimization
**Topic:** Build that never fails
**Day:** 17

A CodeBuild log shows three failed tests, but the build succeeds and the package is deployed. The buildspec contains:

```yaml
phases:
  pre_build:
    commands:
      - pytest tests/ || echo "tests finished"
  build:
    commands:
      - sam build
```

What is the cause?

- A. The `echo` command hides the error code of the tests
- B. Tests in `pre_build` can never stop a build
- C. The buildspec has no `reports` section for the tests
- D. The `build` phase always runs after a failed `pre_build`

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** After `||`, the shell runs `echo`, which succeeds, so CodeBuild sees a successful command. Without this part, the error from `pytest` would stop the phase and end the build. A failure in `pre_build` does stop the build, and the next phase then doesn't run. A report shows results and doesn't decide whether the build passes.

</details>

## Question 8

**Domain:** Development with AWS Services
**Topic:** Cognito tokens
**Day:** 9

Users of a mobile app sign in with an Amazon Cognito user pool. After one hour, the API rejects their requests, and the app asks for the password again. Users should stay signed in for several weeks, and access tokens should stay short-lived.

What should the developer do?

- A. Send the ID token instead of the access token after one hour
- B. Store the user's password on the device, and sign in again each hour
- C. Replace the user pool with an identity pool that allows guest access
- D. Use the refresh token to get new tokens when the old ones expire

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** A refresh token lasts 30 days by default, and the app can exchange it for new ID and access tokens without asking the user. The ID token expires after one hour by default as well. A stored password is a serious risk on a lost device. Guest access gives AWS credentials to people who haven't signed in, so the API wouldn't know the user.

</details>

## Question 9

**Domain:** Security
**Topic:** Permissions of pods
**Day:** 20

Two applications run on the same Amazon EKS nodes. The team gave the node role access to an Amazon S3 bucket for application A. An auditor finds that application B can read the bucket too, although nobody gave it a role or a key.

What is the reason?

- A. Pods in one cluster always share the role of the first Deployment
- B. Pods without their own role can use the permissions of the node role
- C. The Kubernetes Service of application A forwards its credentials
- D. The bucket trusts all images that come from the same ECR registry

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** A pod that has no role of its own may fall back to the node's role, so everything on the node gets the same access. The team should link a role to application A's service account and remove the permission from the node role. A Deployment and a Service don't hand out AWS credentials. S3 checks who calls and knows nothing about the origin of a container image.

</details>

## Question 10

**Domain:** Troubleshooting and Optimization
**Topic:** CloudFormation events
**Day:** 21

A stack update fails. These are the events, with the newest first:

```text
10:04:12  shop-prod       UPDATE_ROLLBACK_IN_PROGRESS
10:04:11  ReportsTable    CREATE_FAILED  Resource creation cancelled
10:04:11  ReportsQueue    CREATE_FAILED  Resource creation cancelled
10:04:10  ReportsFunction CREATE_FAILED  Value '64' at 'memorySize' failed to
                                         satisfy constraint
10:04:02  ReportsFunction CREATE_IN_PROGRESS
```

What should the developer correct?

- A. The permissions for creating DynamoDB tables and SQS queues
- B. The state of the stack, with "continue update rollback"
- C. The memory size of the function `ReportsFunction`
- D. The order of the resources, with `DependsOn` on the queue

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The first failed event names the real cause: a function needs at least 128 MB of memory. The table and the queue were only cancelled because the function had already failed, so nothing is wrong with their permissions or their order. The rollback is running normally, and continuing it by hand is for `UPDATE_ROLLBACK_FAILED`.

</details>

## Question 11

**Domain:** Security
**Topic:** Denied topics
**Day:** 13

A bank's assistant uses Amazon Bedrock. It must refuse every request for investment advice, however the customer words it. Questions about accounts and cards must still be answered.

Which part of Amazon Bedrock Guardrails should the developer configure?

- A. A denied topic that describes investment advice
- B. A word filter with the word "investment"
- C. A sensitive information filter that masks amounts
- D. A content filter for misconduct at the highest strength

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** A denied topic is described in plain language, so it also recognises requests that use other words. A word filter finds exact words only and would miss "Which shares should I buy?". Masking amounts hides data but still allows the advice. Investment advice isn't misconduct, so a content filter doesn't recognise it.

</details>

## Question 12

**Domain:** Testing and Deployment
**Topic:** One template, two environments
**Day:** 16

A developer deploys a SAM template for testing and then for production, in the same account and Region:

```bash
sam deploy --stack-name notes --parameter-overrides Stage=test
sam deploy --stack-name notes --parameter-overrides Stage=prod
```

Afterwards, the test environment no longer exists. What should the developer do?

- A. Copy the template, and write the stage name into each copy
- B. Run `cdk bootstrap` once for each of the two stages
- C. Turn on termination protection before the second command
- D. Use a separate stack name for each of the two stages

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** The stack name identifies the stack, so the second command updated the test stack and turned it into production. With two names, the same template creates two independent stacks. Two copies of the template soon differ, and with one stack name the problem remains. Bootstrapping belongs to the CDK, and termination protection prevents the deletion of a stack and allows updates.

</details>

## Question 13

**Domain:** Testing and Deployment
**Topic:** Realistic fakes
**Day:** 15

This function passes its unit tests and fails in AWS with a `TypeError`:

```python
def double_price(client):
    item = client.get_item(TableName="shop", Key={"id": {"S": "p1"}})["Item"]
    return item["price"] * 2

# unit test: the fake client returns {"Item": {"id": "p1", "price": 250}}
```

The real client returns `{"price": {"N": "250"}}`. What is the BEST way to find such mistakes before a release?

- A. Raise the coverage target of the unit tests to 100%
- B. Model the fake on a real response, and add a test with a real table
- C. Run the unit tests twice, on the laptop and in AWS CodeBuild
- D. Catch the `TypeError` in the function, and return a price of 0

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** A fake is only as true as the person who wrote it, and this one has a shape that DynamoDB never returns. A real response as the model, checked by an integration test, closes the gap. The test already runs every line, so more coverage or a second run gives the same wrong result. Catching the error hides the mistake and shows wrong prices.

</details>

## Question 14

**Domain:** Development with AWS Services
**Topic:** When a Scan is right
**Day:** 5

Once a year, a company must export every item of a 2 GB DynamoDB table to a file for its archive. The export runs at night, when nobody uses the application. The developer looks for the simplest correct solution.

What should the developer do?

- A. Create a GSI with a constant partition key, and query it
- B. Run one `GetItem` call for each possible partition key
- C. Run a Scan that follows `LastEvaluatedKey` to the end
- D. Run a Scan with `Limit=1000000`, and save the first page

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** A Scan is wasteful when only a few items are needed, but this job really needs all of them, and it runs rarely. A GSI for one yearly job costs storage and write capacity all year, and its constant key creates a hot partition. The possible keys may not even be known. One page contains at most 1 MB, whatever the limit says, so the export would be incomplete.

</details>

## Question 15

**Domain:** Security
**Topic:** Permission to approve
**Day:** 18

A pipeline in AWS CodePipeline has a manual approval action before production. A release manager must be able to approve or reject there, and must not be able to change or start any pipeline.

Which permission should the release manager get, in addition to read access?

- A. `codepipeline:PutApprovalResult` on the approval action
- B. `codepipeline:StartPipelineExecution` on this pipeline
- C. `codepipeline:*` on this pipeline and all of its stages
- D. `sns:Publish` on the topic that announces the approval

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** This action records the decision, and its resource can be limited to the ARN of the one approval action. Starting an execution is exactly what the manager must not do, and it doesn't approve anything. All actions would include changing and deleting the pipeline. The topic only tells people that an approval is waiting, and a published message isn't an answer.

</details>

## Question 16

**Domain:** Troubleshooting and Optimization
**Topic:** 403 before the integration
**Day:** 4

Requests to a REST API method return 403. The Lambda function behind the method has no new entries in its log. The path and the stage are correct.

Which TWO causes are possible? (Select TWO.)

- A. The method requires an API key, and the client doesn't send one
- B. The function's execution role lacks a permission for DynamoDB
- C. The function returns its `body` as an object instead of a string
- D. An AWS WAF web ACL on the stage blocks the requests
- E. The function takes longer than the integration timeout

<details>
<summary>Answer</summary>

**Answer:** A, D

**Explanation:** API keys and WAF rules are checked before the integration, so a refused request never reaches the function and leaves no log entry. A missing DynamoDB permission shows up inside a running function, in its log. A wrong response format gives a 502 and a slow function a 504, and in both cases the function has run.

</details>

## Question 17

**Domain:** Troubleshooting and Optimization
**Topic:** Time to stop
**Day:** 19

A worker on Amazon ECS reacts correctly to `SIGTERM`: it takes no new job and finishes the current one. Jobs take up to 80 seconds. During deployments, some jobs still end halfway, always 30 seconds after the signal.

What should the developer change?

- A. The `interval` of the health check, to 80 seconds or more
- B. The health check grace period, to more than 80 seconds
- C. The desired count of the service, to twice the normal value
- D. The container's stop timeout, to more than 80 seconds

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** ECS waits 30 seconds by default between `SIGTERM` and `SIGKILL`, and the container's `stopTimeout` sets this time. The health check interval says how often a running container is checked. The grace period protects tasks that are starting, not those that stop. With more tasks, each stopping task still gets only 30 seconds.

</details>

## Question 18

**Domain:** Security
**Topic:** Secrets in a second Region
**Day:** 11

An application must keep working in a second Region if the first one is unavailable. It needs a database password from AWS Secrets Manager, which rotates every 30 days. The team doesn't want to write code that copies the password.

What should the developer do?

- A. Read the secret from the first Region with a longer SDK timeout
- B. Replicate the secret to the second Region in Secrets Manager
- C. Copy the password to a `SecureString` parameter in each Region
- D. Write the password into the stack parameters of the second Region

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Secrets Manager can keep copies of a secret in other Regions and updates them when the value rotates. A call to the first Region fails exactly when the second one is needed. Parameter Store has no built-in copies across Regions and no rotation, so the team would have to write that code. A stack parameter is readable and becomes outdated after the next rotation.

</details>

## Question 19

**Domain:** Troubleshooting and Optimization
**Topic:** From build to deployment
**Day:** 18

A pipeline builds an application with AWS CodeBuild and deploys it to Amazon EC2 with AWS CodeDeploy. The build succeeds, but the deployment fails, because the agent can't find `appspec.yml`. The file is in the root of the repository. The buildspec contains:

```yaml
artifacts:
  files:
    - app/**/*
```

What should the developer do?

- A. Rename `appspec.yml` to `buildspec.yml` in the repository
- B. Install the CodeDeploy agent again on all the EC2 instances
- C. Add `appspec.yml` and its scripts to the artifact files
- D. Move the hooks from `appspec.yml` to the `post_build` phase

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** CodeDeploy receives the build artifact and not the repository, and this artifact contains only the folder `app`. The AppSpec file must be in the root of the bundle, together with the scripts that it names. The agent works, because it opened the bundle; a buildspec has another format and belongs to CodeBuild, whose `post_build` commands run on the build machine and not on the servers.

</details>

## Question 20

**Domain:** Development with AWS Services
**Topic:** Large uploads
**Day:** 6

An application stores database exports in Amazon S3 with a single `PutObject` call. This worked for months. Since the exports have grown to 7 GB, every upload is rejected, although the role and the bucket haven't changed.

What should the developer do?

- A. Upload the file in parts with a multipart upload
- B. Turn on versioning, so that parts can be combined
- C. Change the storage class to S3 Intelligent-Tiering
- D. Send the file with a presigned URL for `put_object`

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** A single PUT can have at most 5 GB, and larger objects need a multipart upload, which can also repeat single parts after an error. Versioning keeps older copies of an object and doesn't join parts. The storage class affects cost and access, not the size of a request. A presigned URL for one PUT has the same limit.

</details>

## Question 21

**Domain:** Testing and Deployment
**Topic:** Where to run a load test
**Day:** 15

A team plans a load test with 900 concurrent executions of a new Lambda function. The test stack is in the same account and Region as production. The account has the default concurrency limit of 1,000.

What is the BEST way to get useful results without a risk for users?

- A. Run the test with `sam local start-api` on several laptops
- B. Run the test at night in the same account and Region
- C. Replace the load test with a contract test in each build
- D. Run the test in a separate account that is set up like production

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** All functions in an account and Region share the concurrency limit, so the test would leave only 100 executions for production. A separate account has its own limit and can still behave like production. A local API has none of the service's limits, and at night there are fewer users, but the risk for them stays. A contract test checks a format and says nothing about load.

</details>

## Question 22

**Domain:** Security
**Topic:** Asymmetric KMS keys
**Day:** 10

A company signs its invoices. Partners without an AWS account must check the signatures on their own servers, without any call to AWS. The key for signing must never leave AWS KMS.

What should the developer create?

- A. A symmetric KMS key, and send the partners a data key
- B. An asymmetric KMS key for signing, and share its public key
- C. An AWS managed key, and a grant for each of the partners
- D. A symmetric KMS key, and share its ARN and alias

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** With an asymmetric key, the private part signs inside KMS, and anyone who has the public part can check the signature offline. A data key would let every partner create such values, so it proves nothing about the sender. A grant works only for AWS principals that call KMS. An ARN is just a name, and using the key would need a call to AWS.

</details>

## Question 23

**Domain:** Testing and Deployment
**Topic:** Reading a change set
**Day:** 16

In a CloudFormation template, a developer renames the logical ID of a DynamoDB table from `Orders` to `OrdersTable`. Nothing else changes. The table has no `TableName` and no deletion policy. The change set shows:

```text
Action   Logical ID    Type                   Replacement
Add      OrdersTable   AWS::DynamoDB::Table   -
Remove   Orders        AWS::DynamoDB::Table   -
```

What happens if the developer executes the change set?

- A. The existing table gets the new logical ID and keeps its data
- B. The update fails, because a logical ID can't be changed
- C. A new, empty table is created, and the old table is deleted
- D. Both tables stay, and the old one is reported as drift

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** CloudFormation knows resources by their logical ID, so a new name means a new resource, and the old one has disappeared from the template. Without `DeletionPolicy: Retain`, the old table is deleted with its data. The change set lists an addition and a removal, not a rename or an error. Drift describes changes made outside CloudFormation.

</details>

## Question 24

**Domain:** Testing and Deployment
**Topic:** Rollback triggers
**Day:** 18

A team updates a CloudFormation stack that contains an API, its settings and several queues. If the API's error alarm goes off during the update, the whole stack should return to its last state without a person.

What should the team configure?

- A. A rollback trigger with the CloudWatch alarm for the stack
- B. A stack policy that denies updates while there are errors
- C. Drift detection that starts when the alarm goes off
- D. A manual approval action after the update of the stack

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** With a rollback trigger, CloudFormation watches the alarm during the update and rolls the stack back if it goes off. A stack policy protects chosen resources and doesn't react to metrics. Drift detection reports manual changes and corrects nothing. An approval needs a person, and after the update it's too late to prevent the errors.

</details>

## Question 25

**Domain:** Troubleshooting and Optimization
**Topic:** Gateway endpoint routes
**Day:** 12

A Lambda function is attached to two private subnets. About half of its calls to Amazon DynamoDB time out. The VPC has a gateway endpoint for DynamoDB and no NAT gateway. The subnets use different route tables:

```text
Subnet A:  10.0.0.0/16 -> local    DynamoDB prefix list -> vpce-0a1b
Subnet B:  10.0.0.0/16 -> local
```

What should the developer do?

- A. Add the permission `dynamodb:*` to the function's role
- B. Raise the timeout of the function to 5 minutes
- C. Open port 443 for incoming traffic in the function's security group
- D. Add the route table of subnet B to the gateway endpoint

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** A gateway endpoint works through an entry in the route table, and executions in subnet B have no such entry and no other way out. A missing permission would give `AccessDenied` in both subnets, not a timeout in one. A longer timeout only makes the function wait longer. The function opens the connection itself, so incoming rules don't matter.

</details>

## Question 26

**Domain:** Troubleshooting and Optimization
**Topic:** Essential containers
**Day:** 19

An Amazon ECS task has two containers. The second one only sends statistics. When it crashes, the whole task stops, and users lose the API:

```json
"containerDefinitions": [
  { "name": "api",   "essential": true,  "image": "..." },
  { "name": "stats", "essential": true,  "image": "..." }
]
```

The API must continue to run without the statistics. What should the developer change?

- A. Set a longer health check grace period for the service
- B. Set `essential` to `false` for the container `stats`
- C. Set `essential` to `false` for the container `api`
- D. Turn on the circuit breaker for the deployments of the service

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** When an essential container ends, ECS stops all containers of the task, so a helper that isn't needed shouldn't be essential. If the API weren't essential, a broken API could go unnoticed, and the statistics container would still take the task down. The grace period affects load balancer checks at the start. The circuit breaker reacts to failing deployments, not to a crash in daily use.

</details>

## Question 27

**Domain:** Troubleshooting and Optimization
**Topic:** Endpoints for a private task
**Day:** 19

A Fargate task runs in a private subnet without a NAT gateway. The VPC has interface endpoints for `ecr.api` and `ecr.dkr`, and a gateway endpoint for Amazon S3. The task definition contains:

```json
"secrets": [{
  "name": "DB_PASSWORD",
  "valueFrom": "arn:aws:secretsmanager:ap-southeast-2:111122223333:secret:shop/db-a1b2c3"
}],
"logConfiguration": {
  "logDriver": "awslogs",
  "options": { "awslogs-group": "/ecs/shop", "awslogs-region": "ap-southeast-2",
               "awslogs-stream-prefix": "api" }
}
```

Which TWO interface endpoints does the task still need to start? (Select TWO.)

- A. An endpoint for `ssm`, to read the list of secrets
- B. An endpoint for `secretsmanager`, to fetch the password
- C. An endpoint for `ecs`, to register the task definition
- D. An endpoint for `sts`, to check the application's password
- E. An endpoint for `logs`, to send the container's output

<details>
<summary>Answer</summary>

**Answer:** B, E

**Explanation:** Before the container starts, the task must fetch the secret from Secrets Manager and connect the log driver to CloudWatch Logs, and both need a private path. The ARN points to Secrets Manager, so Parameter Store (`ssm`) isn't involved. Registering a task definition is done by the developer or the pipeline. STS issues temporary credentials and never checks a database password.

</details>

## Question 28

**Domain:** Testing and Deployment
**Topic:** Alarms for ECS deployments
**Day:** 21

An Amazon ECS service has the deployment circuit breaker with rollback turned on. A new version starts normally and answers `/health` with 200, but 30% of the orders fail with status 500. The deployment completes, and nobody notices for an hour.

What should the team add, so that such a release is rolled back automatically?

- A. A higher `minimumHealthyPercent` for the ECS service
- B. A lifecycle policy that deletes the faulty image
- C. A CloudWatch alarm on order errors, linked to the deployment
- D. A longer health check grace period for new tasks

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The circuit breaker only sees tasks that don't start or don't become healthy, and these tasks look healthy. An alarm watches what users feel, and ECS can roll the deployment back when it goes off. The minimum percentage protects capacity during the change. A lifecycle policy deletes images by age or number, and a longer grace period makes the checks more patient, not stricter.

</details>

## Question 29

**Domain:** Testing and Deployment
**Topic:** Database changes and rollback
**Day:** 18

A release renames a database column from `phone` to `mobile` in one step and deploys the new code. An alarm goes off, and AWS CodeDeploy returns to the old code. Now the old code fails too, because the column `phone` no longer exists.

Which TWO steps make such a change safe in future? (Select TWO.)

- A. Add the new column first, and keep the old one in use beside it
- B. Let CodeDeploy restore the database during each rollback
- C. Delete the old column in a later release, when no code uses it
- D. Replace the canary deployment with an all-at-once deployment
- E. Remove the alarm from the deployment group during the release

<details>
<summary>Answer</summary>

**Answer:** A, C

**Explanation:** A rollback brings back code and not data, so the database must fit both versions while a return is possible. Adding first and deleting much later gives exactly that. CodeDeploy has no function that restores a database. Releasing all at once shows the same mistake to all users, and without the alarm a faulty version simply stays in place.

</details>

## Question 30

**Domain:** Troubleshooting and Optimization
**Topic:** Changes without protection
**Day:** 20

An application on Amazon EKS runs with 4 ready pods. Its Deployment has `maxUnavailable: 0`, a readiness probe and correct labels. A developer applies one faulty change.

Which change makes the application unreachable for ALL users at once?

- A. A new image tag in the Deployment that doesn't exist in Amazon ECR
- B. A readiness probe in the Deployment with a path that returns 404
- C. A CPU request in the Deployment that is larger than any node
- D. A selector in the Service that matches none of the pods' labels

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** A Service has no rollout, so a wrong selector takes effect at once and leaves it without any pod to send traffic to. The other three changes start a rollout, and the first new pod never becomes ready: it can't pull its image, fails its probe or stays `Pending`. Because no pod may be unavailable, the 4 old pods keep serving users in these cases.

</details>
