# Day 19: Containers, ECR, ECS and Fargate

## Question 1

**Domain:** Testing and Deployment
**Topic:** ECS capacity
**Day:** 19

A team packages a web API as a container image. Traffic is quiet at night and busy at lunchtime. Nobody in the team wants to update operating systems, replace servers or look after a container agent.

Where should the team run the API?

- A. Amazon ECS on Amazon EC2 instances in an Auto Scaling group
- B. Docker on one large Amazon EC2 instance with a public address
- C. Amazon ECS on AWS Fargate, as a service with several tasks
- D. An AWS CodeBuild project that starts the container for each request

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** On Fargate the team looks after the task only, and AWS runs the servers underneath. With EC2 capacity, the team still owns the instances, their updates and the agent. A single instance adds the same work and has no replacement when it fails. CodeBuild runs builds and can't serve an API.

</details>

## Question 2

**Domain:** Troubleshooting and Optimization
**Topic:** ECR authentication
**Day:** 19

A build server stays on all week. Someone ran the Amazon ECR login command on Monday morning, and pushes worked all day. On Tuesday, every `docker push` fails:

```text
denied: Your authorization token has expired. Reauthenticate and try again.
```

The server's IAM role hasn't changed. What should the developer do?

- A. Get a new ECR password and log in at the start of each build
- B. Add a repository policy that lets the server's role push images
- C. Turn off immutable tags so that the repository accepts new pushes
- D. Store an IAM user's access key on the server and use it for Docker

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The password from `aws ecr get-login-password` is valid for 12 hours, so a build should fetch a fresh one instead of relying on an old login. The role could push on Monday, so permissions aren't the problem. Tag settings only matter after a successful login. An access key isn't a Docker password, and it adds a long-term secret to the server.

</details>

## Question 3

**Domain:** Testing and Deployment
**Topic:** Contract tests
**Day:** 15

The order service publishes events that the shipping service reads. A developer renames the field `postcode` to `postalCode` in the order service. All unit tests of both services pass, but shipping fails in production.

Which kind of test would find this in each build, without deploying both services?

- A. A load test of the order service
- B. An end-to-end test of the whole order process
- C. A unit test with a higher coverage target
- D. A contract test of the event format

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** A contract test checks that producer and consumer agree on the format, and it runs quickly in every build. A load test looks at behaviour under traffic. An end-to-end test could find the mistake, but it needs both services deployed. More coverage still tests each service against its own idea of the event.

</details>

## Question 4

**Domain:** Security
**Topic:** Image scanning
**Day:** 19

A company stores Python images in Amazon ECR. The security team wants to know about weaknesses in operating system packages and in Python packages. It must also hear about weaknesses that are published months after an image was pushed.

What should the developer turn on?

- A. Basic scanning with scan on push for every repository
- B. Enhanced scanning
- C. A lifecycle policy that expires images after 30 days
- D. Immutable tags together with a repository policy for the security team

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Enhanced scanning uses Amazon Inspector, covers language packages, and scans again when new weaknesses become known. Basic scanning looks at operating system packages only. A lifecycle policy deletes images and reports nothing. Immutable tags protect names, and a repository policy controls access.

</details>

## Question 5

**Domain:** Testing and Deployment
**Topic:** Immutable tags
**Day:** 19

A pipeline pushes the image `shop-api:2.3.0` to an Amazon ECR repository with immutable tags. A developer corrects a mistake in the code and runs the pipeline again with the same version number. The push is refused because the tag already exists.

What is the BEST way to publish the corrected image?

- A. Change the repository to mutable tags and push the image again
- B. Delete image `2.3.0` from the repository and reuse its tag
- C. Push the corrected image with a new tag, such as `2.3.1`
- D. Log in to Amazon ECR again and repeat the push

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** With immutable tags, one tag always means one image, so a correction needs its own tag. Mutable tags or a reused tag would give `2.3.0` two meanings, and going back would become guesswork. The login works, because ECR refused the tag and not the user.

</details>

## Question 6

**Domain:** Testing and Deployment
**Topic:** Lifecycle policy
**Day:** 19

An Amazon ECR repository contains 12 images. A developer adds this lifecycle policy:

```json
{
  "rules": [{
    "rulePriority": 1,
    "selection": {
      "tagStatus": "any",
      "countType": "imageCountMoreThan",
      "countNumber": 8
    },
    "action": { "type": "expire" }
  }]
}
```

What happens to the images?

- A. The 4 oldest images are deleted
- B. The 8 oldest images are deleted
- C. All images that are older than 8 days are deleted
- D. Only untagged images are deleted, until 8 are left

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The rule keeps the 8 newest images and expires everything beyond that number, so 12 - 8 = 4 images go. The count is what stays, not what is deleted. A rule by age would use another count type. The tag status `any` includes tagged images too, so an old image that a service still uses can also disappear.

</details>

## Question 7

**Domain:** Testing and Deployment
**Topic:** CodeBuild test reports
**Day:** 17

A team shows JUnit results as test reports in AWS CodeBuild. An auditor asks for the results of a build from three months ago, but the report is gone. The team must keep all future results for one year.

What should the developer do?

- A. Add the test folder to the build's Amazon S3 cache
- B. Turn on the local cache in custom mode for the reports
- C. Set a longer build timeout for the project
- D. Export the test reports to an Amazon S3 bucket

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Test reports in CodeBuild expire after 30 days, and an export to S3 keeps the raw results for as long as the bucket does. Both caches exist to speed up later builds and may be overwritten or empty. A timeout limits how long a build runs, not how long its results are kept.

</details>

## Question 8

**Domain:** Troubleshooting and Optimization
**Topic:** Processor architecture
**Day:** 19

A developer builds an image on a laptop with an ARM processor. It works there. As a task on AWS Fargate, with `cpuArchitecture` set to `X86_64`, the container stops at once with this message:

```text
exec /usr/local/bin/python: exec format error
```

What should the developer do?

- A. Give the task definition more CPU and memory
- B. Rebuild the image for the platform `linux/amd64`
- C. Add the missing permission to the task execution role
- D. Set a longer health check grace period on the service

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The message means that the program was built for another processor, so the image must match the x86 platform of the task. More CPU of the wrong kind doesn't help. The image was pulled, so the execution role did its job. A grace period helps slow applications, but this one can't start at all.

</details>

## Question 9

**Domain:** Development with AWS Services
**Topic:** Lambda versions and configuration
**Day:** 3

Clients call a Lambda function through its alias `prod`, which points to version 7. A developer runs this command, and it succeeds:

```bash
aws lambda update-function-configuration --function-name orders \
  --environment 'Variables={PAGE_SIZE=50}'
```

Calls through the alias still use the old page size. What should the developer do?

- A. Restart the execution environments of version 7
- B. Publish a new version, and point the alias to it
- C. Run the command again with `--qualifier 7`, to change the version
- D. Wait until all warm execution environments have ended

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The command changes `$LATEST` only, and a version is a frozen snapshot of the code and its configuration, environment variables included. A new version contains the new value, and the alias brings it to the clients. No restart or waiting time changes version 7. A published version can't be edited by any command either.

</details>

## Question 10

**Domain:** Testing and Deployment
**Topic:** New image, same tag
**Day:** 19

A test environment runs an Amazon ECS service whose task definition uses the image tag `staging`. The pipeline overwrites this tag after each build. The new image is in Amazon ECR, but an hour later the tasks still run the old code.

What must the pipeline do after the push?

- A. Wait until Amazon ECR sends the new image to the running tasks
- B. Turn on enhanced scanning, so that ECS notices the new image
- C. Raise the health check grace period of the service
- D. Start a new deployment of the service, without other changes

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** A running task keeps the image that it started with, so only new tasks pull the new one. A new deployment replaces the tasks, even if the task definition is unchanged. ECR never pushes images into tasks. Scanning looks for weaknesses, and a grace period affects health checks only.

</details>

## Question 11

**Domain:** Security
**Topic:** Secrets in task definitions
**Day:** 19

A reviewer finds this part of an Amazon ECS task definition:

```json
"environment": [
  { "name": "LOG_LEVEL", "value": "info" },
  { "name": "DB_PASSWORD", "value": "Tr0pical-9" }
]
```

Many developers may read task definitions. Which change keeps the password away from them, and still gives it to the container as a variable?

- A. Store it in AWS Secrets Manager, and list the secret's ARN under `secrets`
- B. Encode the value with Base64, and decode it when the application starts
- C. Move the value into the Dockerfile as an `ENV` instruction, and rebuild the image
- D. Keep the value, and register a new revision with a different `family` name

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** With `secrets`, the task definition contains only a reference, and ECS fetches the value when the task starts. Base64 can be reversed by anyone who reads it. A value in the Dockerfile is readable by everyone who can pull the image. A new family still shows the password in plain text.

</details>

## Question 12

**Domain:** Troubleshooting and Optimization
**Topic:** Failed stack creation
**Day:** 16

A developer deploys a new CloudFormation stack for the first time. One resource fails, and the stack ends as `ROLLBACK_COMPLETE`. The developer corrects the template and deploys again under the same stack name, but the update is refused.

What should the developer do?

- A. Run "continue update rollback" on the stack
- B. Run drift detection, and then repeat the update
- C. Delete the stack, and create it again
- D. Add `DeletionPolicy: Retain` to the resource that failed

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** A stack whose first creation failed has no working state to update, so it can only be deleted and created again. Continuing a rollback is for `UPDATE_ROLLBACK_FAILED`. Drift detection compares resources with the template and repairs nothing. A deletion policy decides what happens to a resource later, not whether the stack can be updated.

</details>

## Question 13

**Domain:** Testing and Deployment
**Topic:** Rolling update calculation
**Day:** 19

An Amazon ECS service has a desired count of 6. Its deployment configuration is:

```json
{ "minimumHealthyPercent": 50, "maximumPercent": 150 }
```

How many tasks can run during a rolling update?

- A. Between 5 and 7
- B. Between 3 and 9
- C. Between 6 and 9
- D. Between 3 and 12

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Both values are percentages of the desired count: 6 × 0.5 = 3 tasks must stay healthy, and 6 × 1.5 = 9 tasks may exist at once. A lower limit of 6 would need a minimum of 100%. An upper limit of 12 would need a maximum of 200%. One task more or less isn't what these percentages describe.

</details>

## Question 14

**Domain:** Troubleshooting and Optimization
**Topic:** Container health check
**Day:** 19

A worker service on Amazon ECS has no load balancer. The worker loads a model for about 70 seconds before it is ready. ECS replaces each task before the loading ends:

```json
"healthCheck": {
  "command": ["CMD-SHELL", "test -f /tmp/ready || exit 1"],
  "interval": 10,
  "retries": 3
}
```

Which change solves the problem and keeps the check useful later?

- A. Set `interval` to 5, so that the check finds the file sooner
- B. Add a target group with the target type `ip` to the service
- C. Replace the command with one that always returns 0
- D. Add a `startPeriod` of 90 seconds to the health check

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** During `startPeriod`, failed checks don't count, so the worker can finish loading, and real failures are still noticed afterwards. A shorter interval reaches three failures even earlier. A target group adds another check to a worker that serves no requests. A command that always succeeds never finds a broken worker.

</details>

## Question 15

**Domain:** Development with AWS Services
**Topic:** SNS filter policy
**Day:** 6

A subscription to an Amazon SNS topic has the filter policy `{"status": ["paid"]}`. Publishers send this message, without message attributes:

```json
{ "orderId": "42", "status": "paid" }
```

The subscriber receives nothing. The publishers can't be changed. What should the developer do?

- A. Set the filter policy scope to the message body
- B. Turn on raw message delivery for the subscription
- C. Attach a dead-letter queue to the subscription
- D. Replace the subscriber's queue with a FIFO queue

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** A filter policy checks message attributes by default. These messages have none, so nothing matches until the scope is the body. Raw delivery only removes the SNS wrapper from messages that pass the filter. A dead-letter queue receives failed deliveries, and a filtered message was never tried, and the type of queue doesn't change the filter.

</details>

## Question 16

**Domain:** Troubleshooting and Optimization
**Topic:** Dockerfile
**Day:** 19

Each change in the source code leads to a six-minute image build, and the final image has a size of 1.4 GB:

```dockerfile
FROM public.ecr.aws/docker/library/node:22
WORKDIR /app
COPY . .
RUN npm ci
RUN npm run build
CMD ["node", "dist/server.js"]
```

Which TWO changes make the build faster and the image smaller? (Select TWO.)

- A. Add `EXPOSE 8080`, so that Docker can leave out unused files
- B. Copy only the package files before `npm ci`, and the rest afterwards
- C. Delete the source code with a `RUN rm` instruction at the end of the file
- D. Push the image with an immutable tag, so that the layers can be reused
- E. Use a multi-stage build, and copy only the result into a small base image

<details>
<summary>Answer</summary>

**Answer:** B, E

**Explanation:** When the package files are copied first, a code change no longer invalidates the slow installation layer. A multi-stage build leaves the build tools and sources behind. A port instruction is only a note, and a later deletion doesn't shrink the earlier layers. A tag names an image and has no effect on how it is built.

</details>

## Question 17

**Domain:** Security
**Topic:** Secrets in image layers
**Day:** 19

A Dockerfile uses a private registry token during the build:

```dockerfile
COPY .npmrc .
RUN npm ci
RUN rm .npmrc
```

The image is shared with several teams. A listing of the files in a running container doesn't show `.npmrc`. What is true about the token?

- A. It is safe, because the last instruction deletes the file from the image
- B. It is safe, because Amazon ECR encrypts all images that are stored in it
- C. It is exposed, because the layer of the `COPY` instruction still contains it
- D. It is exposed only while a container runs as the root user

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Each instruction adds a layer, and a later deletion only hides the file, so anyone who can pull the image can read the token. It should be replaced and kept out of the image. Encryption at rest in ECR doesn't stop people who are allowed to pull. The user inside the container makes no difference to the content of the layers.

</details>

## Question 18

**Domain:** Security
**Topic:** Lambda authoriser responses
**Day:** 9

A Lambda authoriser works with an HTTP API. A developer reuses the same function as the authoriser of a new REST API, and there every request fails, although the tokens are valid. The function returns:

```json
{ "isAuthorized": true, "context": { "tenant": "t-17" } }
```

What must the developer change?

- A. Turn on result caching for the authoriser of the REST API
- B. Return an IAM policy that allows calling the API's methods
- C. Remove the `context` field, because a REST API can't pass it on
- D. Return the original token in the field `principal` instead

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The simple `isAuthorized` answer is a feature of HTTP APIs, and a REST API expects an IAM policy from its authoriser. Caching would only store results, and there is no valid result yet. A REST API does pass the `context` on to the backend. Sending the token back doesn't tell API Gateway what the caller may do.

</details>

## Question 19

**Domain:** Security
**Topic:** ECS roles at startup
**Day:** 19

A new Amazon ECS task on AWS Fargate stops before the application writes its first log line. The stopped reason contains:

```text
ResourceInitializationError: unable to pull secrets or registry auth:
... AccessDeniedException: ... is not authorized to perform:
secretsmanager:GetSecretValue
```

The task definition lists the secret under `secrets`. Where does the permission belong?

- A. In the task role, because the application uses the password
- B. In the role of the developer who registers the task definition
- C. In a repository policy of the Amazon ECR repository
- D. In the task execution role

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** ECS fetches the listed secrets before the container starts, and it uses the execution role for that. The task role is for calls that the running code makes, and no code has run yet. The developer's permissions don't apply to a starting task. A repository policy controls access to images, not to secrets.

</details>

## Question 20

**Domain:** Troubleshooting and Optimization
**Topic:** Exit codes
**Day:** 19

Tasks of an Amazon ECS service stop several times a day with exit code 137. Nobody deploys at these times, and the application log ends without an error. Memory use climbs to the 512 MiB of the task just before each stop.

What should the developer do FIRST?

- A. Raise the memory of the task, and then look for a leak in the code
- B. Rebuild the image for the processor type of the task
- C. Add permissions for Amazon CloudWatch Logs to the task role
- D. Open the application's port in the security group of the task

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Code 137 means that the container was killed, and the memory curve shows why. More memory stops the outages while the team finds the cause of the growth. An image for the wrong processor would never have run for hours, and the arriving log shows that logging works. A closed port would fail health checks and wouldn't fill the memory.

</details>

## Question 21

**Domain:** Development with AWS Services
**Topic:** Limits of DynamoDB transactions
**Day:** 5

An order must be saved in a DynamoDB table in `ap-southeast-2`, and stock must be reduced in another table in `ap-southeast-1`. Neither change may happen without the other. The developer plans one `TransactWriteItems` call with both actions.

Why does this plan fail?

- A. A transaction can include only one table at a time
- B. A transaction can't contain a condition on the stock value
- C. A transaction works only within one account and Region
- D. A transaction needs a stream on each table that it changes

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** `TransactWriteItems` can group up to 100 actions across several tables, but all of them must be in the same account and Region. The two tables would have to be in one Region for this design. Conditions are allowed in a transaction, for example to keep stock from going below zero. Streams record changes and aren't needed for transactions.

</details>

## Question 22

**Domain:** Testing and Deployment
**Topic:** Target type for Fargate
**Day:** 19

A developer moves an Amazon ECS service from EC2 instances to AWS Fargate and wants to keep the Application Load Balancer. Creating the service fails, because the existing target group has the target type `instance`.

What should the developer do?

- A. Create a new target group with the target type `ip`
- B. Change the network mode in the task definition to `bridge`
- C. Assign a public IP address to each task of the service
- D. Register the Fargate tasks as instances by hand after each deployment

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Fargate always uses the network mode `awsvpc`, where each task has its own network interface, so the load balancer must send traffic to IP addresses. The mode `bridge` isn't available on Fargate. A public address doesn't change the type of the target group. Fargate shows no instances that anyone could register.

</details>

## Question 23

**Domain:** Development with AWS Services
**Topic:** Graceful shutdown
**Day:** 19

During each deployment of an Amazon ECS service, a few users lose their running request. Requests take up to 10 seconds. The container's log shows nothing special, and exactly 30 seconds after the stop begins, the old task is killed.

What should the developer change?

- A. Set `minimumHealthyPercent` to 0, so that old tasks stop sooner
- B. Handle `SIGTERM`: accept no new work, finish open requests, then exit
- C. Handle `SIGKILL` in the code, and finish the open requests there
- D. Add a longer `startPeriod` to the container health check

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** ECS sends `SIGTERM` first and waits 30 seconds by default, which is enough for requests of 10 seconds if the application reacts. A minimum of 0% removes even more capacity during the release. A program can't catch `SIGKILL`. The start period helps new tasks and does nothing for tasks that are stopping.

</details>

## Question 24

**Domain:** Security
**Topic:** Private access to S3 from on-premises
**Day:** 12

Servers in a company's data centre are connected to a VPC through a VPN. They must write files to an Amazon S3 bucket over this connection, without using public S3 addresses. The VPC already has a gateway endpoint for S3.

Which TWO steps are needed? (Select TWO.)

- A. Add the data centre's address range to the gateway endpoint's route table
- B. Create an interface endpoint for Amazon S3 in the VPC
- C. Place a NAT gateway in a public subnet, and send the servers' traffic to it
- D. Allow HTTPS from the data centre in the interface endpoint's security group
- E. Attach an internet gateway, and make the bucket public for the data centre

<details>
<summary>Answer</summary>

**Answer:** B, D

**Explanation:** An interface endpoint has private IP addresses that can be reached through the VPN, and its security group must let the servers in on port 443. A gateway endpoint works only for resources inside its VPC, whatever the route table contains. A NAT gateway sends traffic to public addresses. A public bucket breaks the requirement and exposes the data.

</details>

## Question 25

**Domain:** Troubleshooting and Optimization
**Topic:** Listening address
**Day:** 19

An Amazon ECS task on AWS Fargate passes its container health check, which calls `http://localhost:8080/health`. The load balancer's check of the same port and path fails. The security groups and the port mapping are correct. The application starts like this:

```python
ThreadingHTTPServer(("127.0.0.1", 8080), Handler).serve_forever()
```

What is the cause?

- A. The target group must check port 80, because Fargate changes the port
- B. The Dockerfile has no `EXPOSE 8080`, so the port stays closed
- C. The application accepts connections only from inside the task
- D. The task role lacks a permission for the load balancer's health check

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The address `127.0.0.1` is reachable only from within, which is why the internal check works and the load balancer gets no answer. Listening on `0.0.0.0` corrects it. Fargate doesn't change ports, and the `EXPOSE` instruction is a note that opens nothing. Health checks are plain network requests and need no IAM permission.

</details>

## Question 26

**Domain:** Testing and Deployment
**Topic:** Pipeline execution modes
**Day:** 18

Commits often arrive while AWS CodePipeline is still working on an earlier one. A newer execution then overtakes the waiting one, and the earlier commit never gets its own production release. Each commit must be released separately and in order.

What should the developer do?

- A. Disable the transition into the production stage during busy hours
- B. Use a V2 pipeline, and set its execution mode to queued
- C. Add a manual approval action before the production stage
- D. Use a V2 pipeline, and set its execution mode to parallel

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** In queued mode, executions wait for each other and run one by one, and none is replaced. The default mode, superseded, allows the overtaking. A disabled transition or an approval makes executions wait even longer, so more of them are overtaken. In parallel mode, executions run at the same time, so their order isn't guaranteed.

</details>

## Question 27

**Domain:** Troubleshooting and Optimization
**Topic:** Private subnets and logs
**Day:** 19

Fargate tasks run in private subnets without a NAT gateway. The VPC has interface endpoints for `ecr.api` and `ecr.dkr`, and a gateway endpoint for Amazon S3. The task definition contains:

```json
"logConfiguration": {
  "logDriver": "awslogs",
  "options": { "awslogs-group": "/ecs/shop", "awslogs-region": "ap-southeast-2",
               "awslogs-stream-prefix": "api" }
}
```

The log group exists and the execution role is correct, but the tasks stop with `ResourceInitializationError`. What is missing?

- A. An interface endpoint for Amazon CloudWatch Logs (`logs`)
- B. A gateway endpoint for Amazon CloudWatch Logs in the route table
- C. A second gateway endpoint for Amazon S3, used only by the log driver
- D. The permission `logs:PutLogEvents` in the task role

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The log driver must reach CloudWatch Logs before the container starts, and without a NAT gateway it needs its own interface endpoint. Gateway endpoints exist only for S3 and DynamoDB. The existing S3 endpoint is for image layers, and logs don't go there. The driver uses the execution role, not the task role.

</details>

## Question 28

**Domain:** Security
**Topic:** Trust policy for ECS tasks
**Day:** 8

A developer creates a role for the code in Amazon ECS tasks. Its permissions policy is correct, but the tasks can't be started, because ECS isn't able to assume the role. This is the role's trust policy:

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": { "Service": "ec2.amazonaws.com" },
    "Action": "sts:AssumeRole"
  }]
}
```

What should the developer change?

- A. Set `Action` to `iam:PassRole`, so that the role can be handed over
- B. Add the permissions of the application to the trust policy
- C. Set the `Service` principal to `ecs-tasks.amazonaws.com`
- D. Add an external ID as a condition for the ECS service

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** A trust policy says who may assume the role, and for tasks that is the ECS tasks service. The current policy trusts only EC2, which uses it for instance profiles. `iam:PassRole` belongs in the policy of the person or pipeline that starts the tasks. A trust policy doesn't list the application's permissions, and an external ID is meant for third-party companies.

</details>

## Question 29

**Domain:** Troubleshooting and Optimization
**Topic:** Blocked deployment
**Day:** 19

An Amazon ECS service has a desired count of 4, and 4 healthy tasks are running. A developer starts a deployment, but no new task starts and no old task stops. The deployment configuration is:

```json
{ "minimumHealthyPercent": 100, "maximumPercent": 100 }
```

The team wants full capacity during deployments. What should the developer change?

- A. Set `minimumHealthyPercent` to 0, and leave the maximum
- B. Turn on the deployment circuit breaker with rollback
- C. Set the desired count to 5, and start the same deployment again
- D. Set `maximumPercent` to 200, and leave the minimum

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** With both values at 100%, ECS may neither stop one of the 4 tasks nor start a fifth, so nothing can happen. A maximum of 200% lets it start new tasks first and keep full capacity. A minimum of 0% would also unblock it, but users could be left without any task. The circuit breaker reacts to failing tasks, and none was started; with 5 tasks, both limits are 5 again.

</details>

## Question 30

**Domain:** Security
**Topic:** Cross-account image pull
**Day:** 19

Images are stored in an Amazon ECR repository in account A. An Amazon ECS service in account B must run them on AWS Fargate. The tasks stop with `CannotPullContainerError` and a message about missing permissions. The network path works.

Which TWO steps give access with least privilege? (Select TWO.)

- A. In account A, add a repository policy that lets account B pull images
- B. In account A, create an IAM user, and store its access key in the image
- C. In account B, add the ECR pull permissions to the application's task role
- D. In account B, allow the task execution role to pull from the repository
- E. In account A, change the repository from immutable to mutable image tags

<details>
<summary>Answer</summary>

**Answer:** A, D

**Explanation:** Access between accounts needs both sides: the repository policy in account A, and the role that pulls the image in account B, which is the execution role. The task role is used by the running application, and the pull happens earlier. A key inside an image can't help to pull that image, and it would leak. Tag settings have nothing to do with access.

</details>
