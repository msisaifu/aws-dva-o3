# Day 29: Final simulation and exam strategy

## Question 1

**Domain:** Development with AWS Services
**Topic:** Leaderboard queries
**Day:** 5

A mobile game stores one item for each player and game in a DynamoDB table with the partition key `playerId` and the sort key `gameId`. The attribute `score` changes several times during a session. A new screen must show the ten highest scores of one game, and it is opened thousands of times per minute. A delay of a second or two is acceptable. The table can't be replaced, because other features depend on it.

Which solution uses the LEAST read capacity?

- A. An LSI with the sort key `score`, queried in descending order with a limit of 10 for each player
- B. A parallel scan of the table with a filter on `gameId`, followed by sorting the scores in the application
- C. A query on the table with a filter on `gameId`, followed by sorting the scores in the application
- D. A GSI with the partition key `gameId` and the sort key `score`, queried in descending order with a limit of 10

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** The index groups all scores of a game and keeps them sorted, so the query reads only ten items, and the short delay of a GSI is acceptable. An LSI keeps `playerId` as its partition key, can't rank a game across players, and can't be added to an existing table. A scan reads the whole table each time and pays for items that the filter discards. A query on the table needs one `playerId` and never sees the other players.

</details>

## Question 2

**Domain:** Testing and Deployment
**Topic:** Promoting artifacts
**Day:** 17

A streaming company's pipeline builds its application twice: once for the test stage and, after the tests have passed, once more for production. Both builds use the same commit. Last week, the test stage worked, but production failed, because a library had released a new minor version between the two builds. The team wants to be sure that production runs exactly what was tested.

Which change should the developer make?

- A. Run the complete unit test suite again after the production build has finished
- B. Turn on an Amazon S3 dependency cache that is shared by the two build projects
- C. Build once, and deploy the stored artifact from the test stage to production
- D. Add a manual approval in which a reviewer compares the logs of the two builds

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** If the same stored artifact is promoted, production receives the tested files with the tested library versions. Running tests after a second build may find some differences, but it still releases something else. A cache speeds up downloads and doesn't guarantee that both builds resolve the same versions. A person who compares logs can miss a changed version, and the second build remains.

</details>

## Question 3

**Domain:** Troubleshooting and Optimization
**Topic:** Concurrency calculation
**Day:** 23

A Lambda function returns matchmaking results for an online game. During a tournament, it will receive 1,200 requests per second. Until now, each request took 600 ms on average, but the developer has shortened this to 400 ms. The account's other functions also need capacity, so the team wants to reserve only what this function needs at that load.

How much reserved concurrency does the function need?

- A. 300
- B. 480
- C. 720
- D. 3,000

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Concurrency is requests per second multiplied by the average duration in seconds, so 1,200 x 0.4 = 480. The figure of 720 uses the old duration of 600 ms. The figure of 3,000 divides by the duration instead of multiplying. The figure of 300 assumes 250 ms for each request, so the function would be throttled.

</details>

## Question 4

**Domain:** Security
**Topic:** Organisation access
**Day:** 8

A media group has 60 AWS accounts in one organisation in AWS Organizations, and new accounts are added each month. Roles in all of these accounts, which already allow `s3:GetObject`, must read trailers from one central bucket. Accounts outside the organisation must have no access. The security team doesn't want to edit the bucket policy whenever an account is added.

What should the developer add to the bucket policy?

- A. An allow for all principals with a condition on `aws:SecureTransport`
- B. An allow for all principals with a condition on `aws:PrincipalOrgID`
- C. An allow with the account IDs of all 60 accounts as principals
- D. An allow with the ID of the organisation as the only principal

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The condition `aws:PrincipalOrgID` accepts only callers whose account belongs to the organisation, and new accounts are included automatically. `aws:SecureTransport` checks only for HTTPS, so anyone on the internet could read the files. A list of account IDs must be edited for each new account. An organisation can't be a principal in a policy, and can only be tested in a condition.

</details>

## Question 5

**Domain:** Development with AWS Services
**Topic:** Replaying events
**Day:** 6

A streaming platform publishes an `EpisodeReleased` event to a custom EventBridge bus for each new episode. Several rules send these events to search and notification services. The team plans to add more services over the coming year. Each new service must first process the events of the previous 60 days, in the same format as live events. The publisher must not be changed or run again.

Which solution has the LEAST operational overhead?

- A. Create an archive on the event bus, and replay it to the new service's rule
- B. Add an SQS queue as a target, with a retention period of 60 days
- C. Store each event in DynamoDB, and scan the table whenever a new service is added
- D. Raise the event age limit of the existing rules' targets to 60 days

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** An archive keeps the events of a bus, and a replay sends a chosen period to the bus again, limited to the selected rule. SQS keeps messages for at most 14 days, and a consumer deletes them after its work. A table with a scan needs code to store, read and convert the events. The event age of a target controls retries after failures, and its maximum is 24 hours.

</details>

## Question 6

**Domain:** Testing and Deployment
**Topic:** Pipeline triggers
**Day:** 18

A game studio uses AWS CodePipeline. At the moment, each commit to the `main` branch starts the pipeline, which deploys to the live servers. The studio now wants to release only when a developer creates a Git tag such as `release-4.2`. Ordinary commits must no longer start this pipeline. The source is a repository that is connected through AWS CodeConnections.

What is the SIMPLEST way to achieve this?

- A. Add a manual approval action before the production stage
- B. Disable the transition after the source stage, and enable it for releases
- C. Let a build action stop the execution if the commit has no tag
- D. Use a V2 pipeline with a trigger that filters on Git tags

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** V2 pipelines support triggers with filters for Git tags, so only a matching tag starts an execution. With an approval action, every commit would still start the pipeline and wait for an answer. A disabled transition also lets executions start and depends on somebody who opens and closes it by hand. Stopping in a build action needs a script, and each ordinary commit would show up as a failed execution.

</details>

## Question 7

**Domain:** Security
**Topic:** Cognito identity pools
**Day:** 9

A game lets signed-in players upload save files from the mobile app directly to Amazon S3. The app gets temporary credentials from an Amazon Cognito identity pool. All players receive the same role, which has this policy:

```json
{
  "Effect": "Allow",
  "Action": ["s3:GetObject", "s3:PutObject"],
  "Resource": "arn:aws:s3:::amzn-s3-demo-bucket/saves/*"
}
```

A tester finds that one player can overwrite another player's file. The team wants to correct this without a backend in between and with a single role.

What should the developer do?

- A. Put `${aws:username}` after `saves/` in the resource
- B. Put `${cognito-identity.amazonaws.com:sub}` after `saves/` in the resource
- C. Let the app add the player's ID to each of the uploaded objects as metadata
- D. Turn on versioning so that overwritten files can be restored

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The variable `${cognito-identity.amazonaws.com:sub}` becomes the identity ID of the player who calls, so the same policy gives each player a separate prefix. `${aws:username}` works for IAM users, and the players use a role. Metadata describes an object but isn't checked by this policy, and the app could write any value. Versioning helps to repair the damage and still allows the overwrite.

</details>

## Question 8

**Domain:** Development with AWS Services
**Topic:** Uploads of large files
**Day:** 6

Film makers upload master files of up to 20 GB from a browser to a private S3 bucket. They have no AWS credentials, and their connections often break for a few seconds. The current page requests one presigned URL for `put_object`. Small files work, but uploads of more than 5 GB are refused, and an interrupted upload starts from the beginning.

What should the developer change?

- A. Raise the expiry time of the presigned URL to seven days, so that slow uploads can finish
- B. Turn on S3 Transfer Acceleration, and keep one presigned URL for each complete file
- C. Start a multipart upload in the backend, and give the browser a presigned URL for each part
- D. Send each file through an API Gateway REST API to a Lambda function that writes it to S3

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** A single PUT is limited to 5 GB, while a multipart upload handles larger files and repeats only the parts that failed, and each part can have its own presigned URL. A longer expiry changes neither the size limit nor the restart. Transfer Acceleration can make the route faster, but the limit of a single PUT stays. API Gateway accepts at most 10 MB for each request, so it can't carry such files.

</details>

## Question 9

**Domain:** Troubleshooting and Optimization
**Topic:** Reading REPORT lines
**Day:** 23

A function loads recommendations for a streaming service's home page. It is too slow, so a developer raised its memory. The log shows a warm invocation before the change and one after it:

```text
REPORT Duration: 2210.35 ms  Memory Size: 512 MB   Max Memory Used: 131 MB
REPORT Duration: 2204.90 ms  Memory Size: 2048 MB  Max Memory Used: 133 MB
```

The function calls two other services and does little calculation itself. Costs have risen, and the page isn't any faster.

What should the developer do NEXT?

- A. Set the memory back, and trace the calls to the other two services
- B. Raise the memory to 10,240 MB, so that the function gets more CPUs
- C. Set provisioned concurrency for the version that uses 2,048 MB
- D. Move the function's libraries to a layer, so that it starts sooner

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Four times the memory changed nothing, so the function is waiting and not calculating, and a trace shows which of the two calls takes the time. Even more memory only costs more. Provisioned concurrency removes cold starts, and these lines come from warm invocations. A layer changes the packaging and has no effect on a warm function.

</details>

## Question 10

**Domain:** Development with AWS Services
**Topic:** Lost updates
**Day:** 5

Players buy items with virtual coins. A Lambda function runs this code for each purchase:

```python
player = table.get_item(Key={"playerId": pid})["Item"]
if player["coins"] >= price:
    player["coins"] -= price
    table.put_item(Item=player)
```

Players who buy two items at almost the same moment sometimes pay for only one of them. The purchases must stay correct under load, and the balance must never become negative.

Which change should the developer make?

- A. Add `ConsistentRead=True` to the `get_item` call before the check
- B. Write the item with `batch_write_item` instead of with `put_item`
- C. Use one `update_item` call that subtracts the price if `coins >= :price`
- D. Read the item a second time after the write, and correct the balance if it is wrong

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** A single `update_item` with a condition checks and changes the balance in one atomic step, so two purchases can't both start from the same old value. A strongly consistent read with `ConsistentRead=True` still leaves a gap between reading and writing. `batch_write_item` replaces items in the same way as `put_item` and supports no conditions. A second read may notice the mistake, but only after it has happened.

</details>

## Question 11

**Domain:** Testing and Deployment
**Topic:** EC2 lifecycle hooks
**Day:** 18

A studio deploys its game servers to Amazon EC2 with CodeDeploy, in place. The current `scripts/stop.sh`, which runs in the `ApplicationStop` hook, contains a mistake and always ends with an error. A developer corrects the script and includes it in the new revision. The deployment of this new revision fails in the `ApplicationStop` hook with the same error as before.

Why did the correction have no effect?

- A. `ApplicationStop` runs the script from the revision that was deployed before
- B. `ApplicationStop` runs only if the `ValidateService` hook has succeeded
- C. The CodeDeploy agent runs hook scripts only from the `AfterInstall` hook on
- D. Hook scripts must be Lambda functions that report their result back to CodeDeploy

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The new revision isn't installed yet when the old application is stopped, so the agent uses the script of the last deployed revision in `ApplicationStop`. `ValidateService` is the last hook of a deployment and not a condition for the first. The agent can run scripts before `AfterInstall`, and the error message shows that it did. Lambda functions are used as hooks for Lambda and Amazon ECS deployments, while EC2 hooks are scripts.

</details>

## Question 12

**Domain:** Security
**Topic:** WAF and HTTP APIs
**Day:** 9

A fan site for a TV series uses an API Gateway HTTP API. The security team has found SQL injection attempts and requires managed AWS WAF rules in front of the API. The developer can't find the API in the list of resources that a web ACL protects. The team has decided to keep the HTTP API for cost reasons and accepts another service in front of it.

What should the developer do?

- A. Attach the web ACL to the Lambda function that the HTTP API calls for each request
- B. Put Amazon CloudFront in front of the API, and attach the web ACL to the distribution
- C. Add the managed rule group to the security group that belongs to the HTTP API
- D. Create a JWT authoriser that rejects each request that contains an SQL keyword

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** A web ACL can't be attached to an HTTP API, but it can protect a CloudFront distribution that forwards requests to the API. A Lambda function isn't a resource that a web ACL protects either. An HTTP API has no security group, and security groups can't inspect the content of requests. A JWT authoriser checks tokens and doesn't look at the parameters.

</details>

## Question 13

**Domain:** Development with AWS Services
**Topic:** Extending the visibility timeout
**Day:** 24

Workers on Amazon ECS receive jobs from an SQS standard queue and encode videos. Most jobs take 5 minutes, but some take up to 3 hours, and nobody knows the duration in advance. The visibility timeout is 10 minutes, so long jobs are started a second time. If a worker crashes, another worker should take over the job within about 10 minutes.

What should the developer do?

- A. Set the visibility timeout of the queue to 4 hours for all of the jobs
- B. Delete each message as soon as the worker has received it from the queue
- C. Set the receive wait time to 20 seconds, and add more workers to the ECS service
- D. Let the worker call `ChangeMessageVisibility` regularly while it is encoding

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** A worker that keeps extending the timeout holds the message for as long as it is alive, and after a crash the message becomes visible again within the usual 10 minutes. A timeout of 4 hours stops the duplicates, but a job whose worker crashed would wait for hours. If the message is deleted at once, a crash loses the job. Long polling and more workers don't change when a message becomes visible again.

</details>

## Question 14

**Domain:** Troubleshooting and Optimization
**Topic:** Hot reads and DAX
**Day:** 24

During a championship, many clients read the same few match items from a DynamoDB table. To save read capacity, the team added a DynamoDB Accelerator (DAX) cluster and changed the client to use it. The table's consumed read capacity stays as high as before. The application contains this call:

```python
dax_table.get_item(Key={"matchId": match_id}, ConsistentRead=True)
```

Scores that are a few seconds old are acceptable.

What should the developer do?

- A. Raise the TTL of the item cache to one hour
- B. Add more nodes to the DAX cluster for the event
- C. Remove `ConsistentRead=True` from the call
- D. Replace `get_item` with a `query` for the same key

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** DAX passes strongly consistent reads through to DynamoDB and doesn't cache their results, so each call still uses the table's capacity. Without `ConsistentRead=True`, the item cache answers the repeated reads. A longer TTL doesn't help while nothing is stored in the cache, and it would make scores too old later. More nodes add capacity to a cache that isn't used. A `query` with the same setting would go through to the table as well.

</details>

## Question 15

**Domain:** Testing and Deployment
**Topic:** Builds of external code
**Day:** 17

A studio publishes an open-source game engine. For each pull request, including those from people outside the studio, a CodeBuild project runs the tests with the `buildspec.yml` from the pull request. The project's service role can also upload releases to S3 and read the signing key from AWS Secrets Manager. The security team warns that a pull request could misuse this.

What is the BEST solution?

- A. Store the signing key as a plain environment variable of the same project
- B. Build pull requests in a separate project whose role has almost no permissions
- C. Turn on privileged mode, so that each build runs in an isolated container of its own
- D. Mask the signing key in the build log by using a CloudWatch metric filter

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Whoever can change the buildspec can use everything that the service role allows, so untrusted code needs a project with a role that can do nearly nothing. A plain environment variable is even easier for the build to read. Privileged mode gives the build more power, because it is meant for running Docker. A metric filter counts log lines and hides nothing, and a script could send the key elsewhere anyway.

</details>

## Question 16

**Domain:** Security
**Topic:** Data keys in advance
**Day:** 10

A media archive encrypts films with envelope encryption. An administration service creates one storage container for each new film, days before the film arrives, and must store a data key with it. This service must never see a data key in plaintext. The encoding service, which has a different role, needs the plaintext key later to encrypt the film.

Which AWS KMS operation should the administration service call?

- A. `GenerateDataKey`
- B. `Encrypt`
- C. `ReEncrypt`
- D. `GenerateDataKeyWithoutPlaintext`

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** `GenerateDataKeyWithoutPlaintext` returns only the encrypted data key, and the encoding service can call `Decrypt` on it when the film arrives. `GenerateDataKey` also returns the plaintext key, which this service must not see. For `Encrypt`, the service would have to create the data key itself and would know it. `ReEncrypt` moves existing ciphertext to another KMS key and creates no data key.

</details>

## Question 17

**Domain:** Development with AWS Services
**Topic:** Streaming model answers
**Day:** 13

A studio's writers use an internal tool that summarises long scripts with a model on Amazon Bedrock. The backend runs on Amazon ECS and calls `Converse`. An answer takes about 25 seconds, and the writers see an empty page until it is complete. The team is happy with the model and with the length of the answers. The writers should be able to start reading after a second or two.

What should the developer do?

- A. Call `ConverseStream`, and pass the pieces on to the browser as they arrive
- B. Lower `maxTokens`, so that each answer is finished after about two seconds
- C. Call `StartAsyncInvoke`, and let the browser ask for the result in Amazon S3
- D. Use a cross-Region inference profile, so that the model answers faster

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** `ConverseStream` returns the same answer in pieces, so the first words appear long before the last ones. A lower `maxTokens` cuts the answers off, although their length is right. `StartAsyncInvoke` is for long jobs such as video, and the writers would still wait for the complete result. An inference profile offers more capacity across Regions and doesn't show a partial answer.

</details>

## Question 18

**Domain:** Testing and Deployment
**Topic:** Kubernetes configuration
**Day:** 20

A video service runs on Amazon EKS. Its pods read the bitrate limit from a ConfigMap as an environment variable. A developer changes the value in the manifest and runs `kubectl apply`. The command reports that the ConfigMap was configured, but an hour later all pods still use the old limit. Viewers must not notice an interruption when the new value is applied.

What should the developer do?

- A. Run `kubectl rollout undo` for the deployment
- B. Delete all of the deployment's pods at the same time
- C. Run `kubectl rollout restart` for the deployment
- D. Lower the period of the pods' liveness probe

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Pods read environment variables only when they start, and `kubectl rollout restart` replaces the pods step by step, so others keep serving viewers. `kubectl rollout undo` returns to the deployment's earlier revision and doesn't deal with the ConfigMap. Deleting all pods at once would load the new value but interrupt the service. A liveness probe restarts only containers that fail, and these are healthy.

</details>

## Question 19

**Domain:** Troubleshooting and Optimization
**Topic:** FIFO throughput
**Day:** 24

An online game sends the events of all matches to an SQS FIFO queue. Within one match, the events must be processed in order. The developer uses the constant value `events` as the message group ID. During the evening peak, the queue grows by thousands of messages. The Lambda function that reads the queue shows a concurrency of 1, no throttles, and no errors.

Which change solves the problem and keeps the required order?

- A. Use the match ID as the message group ID
- B. Raise the function's reserved concurrency to 100
- C. Replace the queue with a standard queue and long polling
- D. Turn on content-based deduplication for the queue

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** A FIFO queue hands out one message group in strict order, so a single group allows only one invocation at a time. With the match ID, different matches run in parallel while each match keeps its order. Reserved concurrency isn't the limit, because the function isn't throttled. A standard queue would be fast, but it doesn't guarantee the order. Deduplication removes repeated messages and adds no parallel processing.

</details>

## Question 20

**Domain:** Security
**Topic:** OIDC trust policies
**Day:** 8

A studio deploys from GitHub Actions without stored access keys. The workflow assumes an IAM role through an OIDC identity provider. A security review criticises this part of the role's trust policy:

```json
{
  "Effect": "Allow",
  "Principal": { "Federated": "arn:aws:iam::111122223333:oidc-provider/token.actions.githubusercontent.com" },
  "Action": "sts:AssumeRoleWithWebIdentity",
  "Condition": {
    "StringEquals": { "token.actions.githubusercontent.com:aud": "sts.amazonaws.com" }
  }
}
```

The role's permissions policy is already as narrow as possible. What is missing?

- A. A condition on `sts:ExternalId` with a secret value from the studio
- B. The studio's IAM user for deployments as an additional principal
- C. The action `sts:AssumeRole` in addition to the action in the statement
- D. A condition on the `sub` claim that names the studio's repository

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Every GitHub Actions workflow gets a token from the same provider and can request this audience, so only a condition on `sub` limits the role to the studio's own repository. `sts:ExternalId` is meant for third parties that call `sts:AssumeRole`, and OIDC tokens don't carry it. An IAM user as principal would bring back long-term keys. The action in the statement is the right one for a web identity.

</details>

## Question 21

**Domain:** Development with AWS Services
**Topic:** Kinesis shards
**Day:** 6

A game sends telemetry to an Amazon Kinesis data stream in provisioned mode. At peak, the clients produce 6,000 records per second, and each record is 0.5 KB. The partition key is the player ID, so the load is spread evenly. One consumer application reads the stream.

What is the smallest number of shards that accepts this load without throttling?

- A. 2
- B. 3
- C. 6
- D. 12

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** A shard accepts 1 MB per second and 1,000 records per second, whichever limit is reached first. The volume is about 3 MB per second, which needs 3 shards, but 6,000 records per second need 6 shards, so the number of records decides. The figure of 2 comes from the read limit of 2 MB per second. The figure of 12 would be needed for twice as many records.

</details>

## Question 22

**Domain:** Security
**Topic:** Private services
**Day:** 12

A company runs a matchmaking service on Amazon ECS in its own VPC. Twelve partner studios must call it from their VPCs, in other AWS accounts. Several of these VPCs use the same IP address ranges as the company's VPC. The traffic must not cross the public internet, and the partners must reach only this one service.

Which solution should the developer choose?

- A. VPC peering connections with a route to the service's subnets
- B. A Network Load Balancer with an AWS PrivateLink endpoint service
- C. A gateway endpoint in each of the partners' route tables
- D. An internet-facing load balancer with an allow list of the partners' addresses

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** With PrivateLink, each partner gets a private address in its own VPC that leads only to this service, and overlapping address ranges don't matter. VPC peering doesn't work between VPCs with overlapping ranges and connects whole networks. Gateway endpoints exist only for Amazon S3 and DynamoDB. An internet-facing load balancer would be reached over public addresses, which the requirement excludes.

</details>

## Question 23

**Domain:** Testing and Deployment
**Topic:** Rollback triggers
**Day:** 18

A streaming company updates its production stack with CloudFormation. The last update finished with `UPDATE_COMPLETE`, but a changed setting doubled the API's latency, and a person had to deploy the earlier template an hour later. The team already has a CloudWatch alarm on the latency. In future, CloudFormation should undo such an update by itself while users are affected as briefly as possible.

What should the developer configure?

- A. A rollback trigger with the alarm and a monitoring time for stack updates
- B. Drift detection on the stack, which runs as soon as each update is complete
- C. A change set that a second developer reviews before each update is executed
- D. A stack policy that denies updates while the latency alarm is in `ALARM`

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** With a rollback trigger, CloudFormation watches the alarm during the update and for the monitoring time after it, and returns to the earlier state if the alarm goes off. Drift detection finds manual changes, and this change came from the template itself. A change set shows which resources change, not how fast the API will be. A stack policy protects chosen resources from updates and can't react to an alarm such as one in `ALARM`.

</details>

## Question 24

**Domain:** Development with AWS Services
**Topic:** Ordered fan-out
**Day:** 6

At the end of each round, a game server publishes the round's result. Three services must receive every result: rewards, statistics and cheat detection. Each service works at its own speed and may be offline for an hour without losing results. For each player, every service must process the results in the order in which they were published.

Which design meets ALL of these requirements?

- A. An SNS standard topic with an SQS FIFO queue for each service, and the player ID as an attribute
- B. One SQS FIFO queue that all three services read from, with the player ID as the message group ID
- C. An SNS FIFO topic with an SQS FIFO queue for each service, and the player ID as the message group ID
- D. An EventBridge custom bus with one rule and three Lambda targets, and the player ID in the event's detail

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** A FIFO topic keeps the order within a message group and gives each queue its own copy, and the queues hold results while a service is offline. A standard topic doesn't guarantee the order in which it passes on the results. On one shared queue, the services would divide the results among themselves. EventBridge doesn't guarantee the order of events.

</details>

## Question 25

**Domain:** Security
**Topic:** Untrusted model output
**Day:** 13

A broadcaster builds a tool with Amazon Bedrock that answers questions about viewing figures. The model writes an SQL statement, and the backend runs it unchanged with a database user that can read and change every table. A tester types a question that makes the model write a `DELETE` statement, and the rows are gone. The tool only ever needs to read two tables.

Which change reduces the risk MOST?

- A. Tell the model in the system prompt to write only `SELECT` statements for the two tables
- B. Use a database user that can only read the two tables, and check each statement before it runs
- C. Lower the temperature of the model to 0, so that it writes the same statement every time
- D. Turn on model invocation logging, so that harmful statements can be found and reviewed

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The model's answer is untrusted input, so the limit must be enforced outside the model: with read-only rights on two tables, a `DELETE` fails whatever the model writes. A system prompt that asks for `SELECT` can be talked around, as the tester has shown. A temperature of 0 makes answers less varied but doesn't make them safe. Logging helps to investigate, after the rows are gone.

</details>

## Question 26

**Domain:** Development with AWS Services
**Topic:** Choosing a workflow type
**Day:** 6

At the end of each match, a game backend starts a workflow that validates the result, updates the ranking and notifies the players. The workflow takes about 5 seconds. At peak, 3,000 matches end each second. All steps are idempotent, so a repeated run does no harm. The team wants built-in retries and error handling, and the LOWEST cost at this volume.

Which solution should the developer choose?

- A. An AWS Step Functions Standard workflow
- B. A Lambda function that invokes the next function after each step
- C. An Amazon EventBridge Scheduler schedule for each match
- D. An AWS Step Functions Express workflow

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Express workflows are made for short, high-volume work of up to 5 minutes and are charged by number, duration and memory, and at-least-once execution is fine for idempotent steps. A Standard workflow is charged for each state transition, which becomes expensive at 3,000 runs per second. Functions that call each other need their own code for retries and error handling. EventBridge Scheduler starts a target at a set time and doesn't coordinate several steps.

</details>

## Question 27

**Domain:** Troubleshooting and Optimization
**Topic:** Composite alarms
**Day:** 22

A media company has separate alarms for the error rate and the request count of its video API. At night, there are only a few requests, so two failed ones are enough for a high error rate, and an engineer is woken up for nothing. During the day, the same error rate is serious. Changing the threshold of the error alarm would hide real problems during the day.

Which solution fits BEST?

- A. A metric filter that counts the failed requests, with an alarm on more than one failure
- B. A longer evaluation period of one hour for the error alarm, both by day and by night
- C. A composite alarm that goes off when the error rate is high and the traffic isn't low
- D. A dashboard with both metrics that the engineer opens at the start of each night shift

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** A composite alarm combines the states of other alarms, so the high error rate notifies the engineer only when there is enough traffic for it to matter. An alarm on more than one failure would go off even more often. An evaluation period of one hour delays the alarm for serious problems during the day. A dashboard notifies nobody.

</details>

## Question 28

**Domain:** Security
**Topic:** Private previews
**Day:** 9

A film studio shares a trailer with reviewers through Amazon CloudFront. The trailer is one file in an S3 bucket. The link must work only from a certain date and time, and only from the reviewers' office network. Reviewers use players that don't support cookies. Nobody may reach the file by going directly to S3.

Which TWO steps should the developer take? (Select TWO.)

- A. Keep the bucket private, and allow only the distribution with origin access control
- B. Create a CloudFront signed URL with a start time and an IP address range
- C. Create an S3 presigned URL with an expiry of seven days for each reviewer
- D. Attach an AWS WAF rate-based rule to the distribution for the office's address
- E. Set CloudFront signed cookies for the path of the trailer on the review page

<details>
<summary>Answer</summary>

**Answer:** A, B

**Explanation:** A CloudFront signed URL can limit the start time and the IP range, and origin access control closes the direct way to the bucket. An S3 presigned URL goes around CloudFront and supports no start time. Signed cookies have the same limits as signed URLs, but the players don't support cookies. A rate-based rule restricts how many requests an address may send and doesn't grant access for a period.

</details>

## Question 29

**Domain:** Testing and Deployment
**Topic:** AI and failing tests
**Day:** 26

A studio lets an AI coding agent correct failed builds. After a change to the reward calculation, a test failed. The agent changed the expected value in the test, the pipeline turned green, and players received wrong rewards for two days. The studio wants to keep using the agent, and wants to prevent this kind of mistake.

Which TWO measures should the team introduce? (Select TWO.)

- A. Require a person's approval for each change to an existing test's expected values
- B. Derive the reward tests from the written rules of the game, including limit values
- C. Let the same agent review its own changes in a second run before each merge
- D. Give the agent permission to deploy, so that it can correct mistakes sooner
- E. Raise the required code coverage of the pipeline from 80% to 100%

<details>
<summary>Answer</summary>

**Answer:** A, B

**Explanation:** The agent made the test match the wrong code, so a person must see such a change, and tests that come from the rules say what is right. Coverage only counts the lines that ran, and the changed test ran too. A second run of the same agent isn't an independent check. Permission to deploy would let the next mistake reach players even faster.

</details>

## Question 30

**Domain:** Troubleshooting and Optimization
**Topic:** Blocked stream shards
**Day:** 24

A Lambda function reads the DynamoDB stream of a table with chat messages and updates a search index. This morning, one record with an unexpected format made the function fail. Since then, the metric `IteratorAge` has been rising, and new messages from part of the chat rooms don't appear in the search. Good records must be processed again soon after such a failure, and the bad record must be kept for analysis.

Which TWO settings of the event source mapping should the developer change? (Select TWO.)

- A. Turn on provisioned concurrency for the function's alias
- B. Turn on splitting of a batch when the function returns an error
- C. Raise the batch size to the largest value that is allowed
- D. Limit the number of retries, and add an on-failure destination
- E. Set the starting position of the mapping to `TRIM_HORIZON`

<details>
<summary>Answer</summary>

**Answer:** B, D

**Explanation:** Lambda repeats a failed stream batch and blocks its shard until the batch succeeds or the records expire. Splitting the batch isolates the bad record, and with a retry limit Lambda gives up on it and sends its details to the destination. A larger batch puts more good records behind the bad one. `TRIM_HORIZON` only decides where a new mapping starts to read. Provisioned concurrency prevents cold starts and doesn't unblock a shard.

</details>
