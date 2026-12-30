# Day 17: CodeCommit alternatives, CodeBuild and artifact management

## Question 1

**Domain:** Testing and Deployment
**Topic:** Choosing a build service
**Day:** 17

A team runs its builds on a virtual machine that it must patch and that is idle at night. The team wants to pay only for the time when builds run, with no server to look after.

Which service should run the builds?

- A. AWS CodeBuild
- B. AWS CodeConnections
- C. AWS CodeArtifact
- D. AWS CodeDeploy

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** CodeBuild starts a fresh container for each build and charges for the build time. CodeArtifact stores packages, CodeDeploy releases a finished package, and CodeConnections links a pipeline to an external Git provider. None of these three runs build commands.

</details>

## Question 2

**Domain:** Testing and Deployment
**Topic:** Where artifacts belong
**Day:** 17

A team produces several kinds of build output and wants to store each one in the service that is made for it.

Which TWO choices are correct? (Select TWO.)

- A. A shared npm package in Amazon ECR
- B. A CloudFormation template in AWS CodeConnections
- C. A container image in Amazon ECR
- D. A container image in AWS CodeArtifact
- E. A shared Maven library in AWS CodeArtifact

<details>
<summary>Answer</summary>

**Answer:** C, E

**Explanation:** CodeArtifact is made for packages that other code depends on, such as Maven or npm packages, and Amazon ECR for container images. Swapping the two doesn't work. CodeConnections stores no files: it connects to a Git provider, and a packaged template belongs in Amazon S3.

</details>

## Question 3

**Domain:** Testing and Deployment
**Topic:** AWS CodeCommit
**Day:** 17

A company opens its first AWS account and needs private Git repositories. Developers must sign in with their IAM identities, and the company doesn't want an account with a provider outside AWS.

Which service fits?

- A. AWS CodeArtifact
- B. AWS CodeCommit
- C. AWS CodeConnections
- D. Amazon S3 with versioning

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** CodeCommit hosts Git repositories and uses IAM for access, and new customers can use it again since November 2025. CodeArtifact stores packages and not Git history. CodeConnections links to an external provider, which the company doesn't want, and a versioned bucket keeps copies of objects but isn't a Git repository.

</details>

## Question 4

**Domain:** Testing and Deployment
**Topic:** Connecting to GitHub
**Day:** 17

A pipeline must start on each commit to a GitHub repository. The security team doesn't allow a personal access token to be stored for this purpose.

What should the developer use?

- A. An IAM user whose access keys are stored in the GitHub repository
- B. An AWS CodeConnections connection, approved once in the console
- C. A personal access token in AWS Secrets Manager, rotated each month
- D. A webhook that sends the source code to an Amazon SQS queue

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** With CodeConnections, a person approves the link to GitHub once, and the pipeline stores no token. A token in Secrets Manager is still a stored personal token. Access keys in the repository are long-term credentials and don't give AWS access to GitHub, and a queue isn't a source for a pipeline.

</details>

## Question 5

**Domain:** Testing and Deployment
**Topic:** Amazon S3 as a source
**Day:** 17

A small team doesn't use Git. A developer uploads each release as `source.zip` to an Amazon S3 bucket, and a pipeline should use this object as its source.

Which setting does the bucket need?

- A. Object Lock
- B. Static website hosting
- C. Cross-Region replication
- D. Versioning

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** A source bucket for a pipeline must have versioning turned on, so that each execution uses an exact version of the object. Object Lock prevents deletion, website hosting serves pages to browsers, and replication copies objects to another Region. None of them is required for a source.

</details>

## Question 6

**Domain:** Troubleshooting and Optimization
**Topic:** Function concurrency
**Day:** 3

One Lambda function imports files. When thousands of files arrive at once, other functions in the same account and Region return 429 errors, although their own traffic is normal.

What should the developer do?

- A. Set reserved concurrency on the import function
- B. Give the import function more ephemeral storage
- C. Put a shared library of all functions in a layer
- D. Raise the timeout of each function that is throttled

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** All functions share the account's concurrency in a Region, and reserved concurrency also caps what one function may take. Ephemeral storage holds temporary files, and a layer shares code. A longer timeout doesn't free any concurrency.

</details>

## Question 7

**Domain:** Testing and Deployment
**Topic:** Location of the buildspec
**Day:** 17

A new CodeBuild project uses the default settings. The repository contains `ci/buildspec.yml`. Each build stops at once with this message:

```text
YAML_FILE_ERROR: stat /codebuild/output/src123/src/buildspec.yml: no such file or directory
```

What should the developer do?

- A. Turn on a source cache for the project
- B. Move the file to the root of the source
- C. Add the file to the `artifacts` section
- D. Rename the file to `appspec.yml`

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** By default, CodeBuild looks for `buildspec.yml` in the root of the source. Another location works only if the project names it. `appspec.yml` belongs to CodeDeploy. The `artifacts` section is inside the file that can't be found, and a cache doesn't change where CodeBuild looks.

</details>

## Question 8

**Domain:** Testing and Deployment
**Topic:** Buildspec secrets syntax
**Day:** 17

A buildspec contains this section:

```yaml
env:
  secrets-manager:
    DB_PASSWORD: test/db:password
```

What does `password` refer to?

- A. The KMS key alias that decrypts the secret `test/db`
- B. A key in the JSON value of the secret `test/db`
- C. A version stage of the secret `test/db`
- D. The environment variable that the build commands use

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The value has the form secret name, then JSON key, so CodeBuild reads the field `password` from the secret `test/db`. A version stage would be a later part of the reference. The variable for the commands is `DB_PASSWORD`, on the left. The KMS key is a setting of the secret itself.

</details>

## Question 9

**Domain:** Testing and Deployment
**Topic:** Naming releases
**Day:** 17

A build uploads its package to Amazon S3. The object's name must contain the ID of the Git commit that was built:

```yaml
post_build:
  commands:
    - aws s3 cp app.zip "s3://$RELEASE_BUCKET/app-$VERSION.zip"
```

Which CodeBuild variable should replace `VERSION`?

- A. `CODEBUILD_RESOLVED_SOURCE_VERSION`
- B. `CODEBUILD_BUILD_SUCCEEDING`
- C. `CODEBUILD_BUILD_NUMBER`
- D. `AWS_DEFAULT_REGION`

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** `CODEBUILD_RESOLVED_SOURCE_VERSION` contains the commit ID. `CODEBUILD_BUILD_NUMBER` only counts the builds of the project, and `CODEBUILD_BUILD_SUCCEEDING` says whether the build is working so far. `AWS_DEFAULT_REGION` contains the Region.

</details>

## Question 10

**Domain:** Testing and Deployment
**Topic:** Parameter validation
**Day:** 16

A template has the parameter `Stage`. Last week, somebody typed `production` instead of `prod`, and the stack created resources with wrong names. CloudFormation should refuse such a value before it creates anything.

What should the developer add to the parameter?

- A. `Description: "Use dev or prod"`
- B. `NoEcho: true`
- C. `Default: prod`
- D. `AllowedValues: [dev, prod]`

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** With `AllowedValues`, CloudFormation rejects any other value before it starts. `Default` is used only when no value is given, so a wrong value would still be accepted. `NoEcho` hides the value in the console, and `Description` is text that nothing enforces.

</details>

## Question 11

**Domain:** Testing and Deployment
**Topic:** Build once, deploy many times
**Day:** 17

A pipeline builds the code for the test environment and builds it again for production. A bug appears only in production. A library released a new version between the two builds.

What should the team change?

- A. Deploy the tested artifact to production with other configuration
- B. Build for production first, and deploy the same code to test afterwards
- C. Run the unit tests a second time during the build for production
- D. Turn on an Amazon S3 cache, so that both builds download packages faster

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** One build gives one artifact, so production gets exactly what was tested, and settings come from outside, such as Parameter Store. A second test run may still miss the difference and leaves two artifacts. A cache is made for speed and doesn't guarantee equal versions, and the reverse order has the same problem.

</details>

## Question 12

**Domain:** Security
**Topic:** Replies through a security group
**Day:** 12

A Lambda function in a VPC opens connections to a database on port 5432. The security groups have these rules, and the subnets use the default network ACL:

```text
sg-function   inbound: none                     outbound: TCP 5432 to sg-database
sg-database   inbound: TCP 5432 from sg-function   outbound: none
```

A reviewer says that the database's replies can't reach the function. Which rule must be added for the replies?

- A. Inbound on `sg-function`: TCP 5432 from `sg-database`
- B. Outbound on `sg-database`: TCP 1024 to 65535 to `sg-function`
- C. Both an inbound rule on `sg-function` and an outbound rule on `sg-database`
- D. None, because the replies are allowed automatically

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Security groups are stateful: when a connection is allowed in one direction, its replies are allowed too, whatever the rules for the other direction say. The function opens the connection, so the outbound rule of `sg-function` and the inbound rule of `sg-database` are enough. Rules for temporary ports are needed in a custom network ACL, which is stateless. More rules on the groups would only allow new connections that nobody needs.

</details>

## Question 13

**Domain:** Testing and Deployment
**Topic:** Cleanup in a phase
**Day:** 17

The `build` phase creates a test database, runs tests against it, and then deletes it. When a test fails, the phase stops and the database remains.

```yaml
build:
  commands:
    - ./create-db.sh
    - pytest
    - ./delete-db.sh
```

What should the developer do?

- A. Move `./delete-db.sh` to a `finally` block of the phase
- B. Move `./delete-db.sh` to the start of the `install` phase
- C. Move `./delete-db.sh` to the line before `pytest`
- D. Move `./delete-db.sh` to the `artifacts` section

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Commands under `finally` run at the end of a phase, whether it worked or not. The `artifacts` section lists files and runs no commands. In the `install` phase, the database doesn't exist yet, and before `pytest`, the tests would lose their database.

</details>

## Question 14

**Domain:** Development with AWS Services
**Topic:** FIFO deduplication
**Day:** 6

A service sends payments to an SQS FIFO queue. After an outage of 8 minutes, it sends a payment again with the same `MessageDeduplicationId`. The consumer receives both messages, although the first one was already processed.

What is the reason?

- A. The visibility timeout of 30 seconds ended before the second message
- B. The second message came after the 5-minute deduplication window
- C. FIFO queues remove duplicates only if a dead-letter queue is configured
- D. The two messages were sent with the same `MessageGroupId`

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** A FIFO queue recognises a repeated deduplication ID for 5 minutes. After that, the message counts as new, so the consumer must be idempotent. A shared `MessageGroupId` keeps the order and doesn't cause duplicates. Deduplication doesn't depend on a dead-letter queue, and the visibility timeout is about one message that was received, not about a second one.

</details>

## Question 15

**Domain:** Troubleshooting and Optimization
**Topic:** Failure before the build
**Day:** 17

A buildspec sends a chat message at the end:

```yaml
pre_build:
  commands:
    - sam validate --lint
build:
  commands:
    - pytest
post_build:
  commands:
    - ./notify.sh
```

The template contains an error, so `sam validate` fails. Which of the later commands run?

- A. Both `pytest` and `./notify.sh`
- B. Only `pytest`
- C. Only `./notify.sh`
- D. Neither `pytest` nor `./notify.sh`

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** A failure in `install` or `pre_build` ends the build, so no later phase runs. It is different when the `build` phase fails: then `post_build` still runs. A notification that must always arrive needs another place, such as a `finally` block in each phase.

</details>

## Question 16

**Domain:** Security
**Topic:** Secrets in images
**Day:** 11

A Dockerfile copies a `.env` file with a database password into the image. The image is stored in a private registry that 40 people can pull from. The application on the container needs the password.

What should the developer do?

- A. Move the password from the file to an `ENV` instruction in the Dockerfile
- B. Delete the file in a later layer of the Dockerfile and keep the same password
- C. Remove the file, rotate the password, and read it from Secrets Manager
- D. Keep the file in the image, and encrypt the registry with a customer managed KMS key

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Everybody who can pull the image can read what is in it, so the password must leave the image and be replaced. Encryption of the registry is transparent to anyone who may pull. A file deleted in a later layer remains in the earlier one, and an `ENV` value is visible in the image's configuration.

</details>

## Question 17

**Domain:** Troubleshooting and Optimization
**Topic:** Missing permission for a secret
**Day:** 17

A build stops before its first phase with this message:

```text
AccessDeniedException: User: arn:aws:sts::111122223333:assumed-role/orders-build/AWSCodeBuild-7f3a
is not authorized to perform: secretsmanager:GetSecretValue on resource: test/db
```

Which change is correct and follows least privilege?

- A. Allow the action on this secret in the policy of the role `orders-build`
- B. Allow the action on this secret for the developer who started the build
- C. Copy the secret's value into `env: variables` of the buildspec
- D. Allow the action on all secrets in the policy of the role `orders-build`

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The message names the CodeBuild service role, which reads the secrets for the build, so this role needs the action for this one secret. Access to all secrets is more than necessary. The developer's own permissions aren't used inside the build, and a plain variable would show the password to everybody who reads the source.

</details>

## Question 18

**Domain:** Troubleshooting and Optimization
**Topic:** CodeArtifact tokens
**Day:** 17

A developer runs this command on a laptop and installs private packages all day:

```bash
aws codeartifact login --tool npm --domain example --repository web
```

The next morning, `npm install` fails with an authentication error. Nothing else has changed. What should the developer do?

- A. Create the CodeArtifact repository again
- B. Store an npmjs access token in the project
- C. Add an external connection to the repository
- D. Run the same `login` command again

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** The command gets a token that lasts 12 hours by default, so it has expired by the next morning. The repository still exists. An external connection links a repository to a public registry, and a token for npmjs gives no access to CodeArtifact.

</details>

## Question 19

**Domain:** Security
**Topic:** Public clients
**Day:** 9

A mobile app signs users in with an Amazon Cognito user pool. A review finds the app client's secret inside the published app package.

What should the developer do?

- A. Keep the secret, and store it as a Base64 value in the app's settings file
- B. Use an app client without a secret, and the code flow with PKCE
- C. Replace the user pool with an identity pool that allows guest access
- D. Keep the secret, and shorten the lifetime of the ID and access tokens

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** A public client, such as a mobile app, can't keep a secret, and PKCE protects the sign-in without one. Base64 can be reversed by anyone. Shorter tokens don't protect a published secret, and an identity pool gives AWS credentials and doesn't sign users in.

</details>

## Question 20

**Domain:** Testing and Deployment
**Topic:** Package before tests
**Day:** 17

A test fails in the `build` phase, and the build is marked as failed. The artifact bucket still receives a new `app.zip`. There are no upload commands in the buildspec:

```yaml
build:
  commands:
    - zip -r app.zip src
    - pytest
artifacts:
  files: [app.zip]
```

What should the developer change?

- A. Check `CODEBUILD_BUILD_SUCCEEDING` in the `artifacts` section
- B. Move the `artifacts` section above the `build` phase
- C. Move the `zip` command to the `pre_build` phase
- D. Run `pytest` before the `zip` command

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** CodeBuild also tries to upload the artifacts after a failed `build` phase, so the package mustn't exist before the tests pass. In `pre_build`, the file would be created even earlier. The order of sections in the file has no meaning, and `artifacts` can't contain a check.

</details>

## Question 21

**Domain:** Testing and Deployment
**Topic:** Sharing test events
**Day:** 15

A developer has saved a good test event for a Lambda function in the Lambda console. Colleagues with access to the same account can open the function, but they don't see the event.

What is the SIMPLEST way to give it to them?

- A. Give the colleagues the function's execution role
- B. Add the event to the environment variables of the function
- C. Save the event as shareable instead of private
- D. Publish a new version of the function with the event

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** A private test event is visible only to its creator, and a shareable one to everybody in the account with access. A version contains code and configuration, not test events. Environment variables are settings for the code, and the execution role is for the function, not for people.

</details>

## Question 22

**Domain:** Troubleshooting and Optimization
**Topic:** Empty test reports
**Day:** 17

A build runs these commands. The tests run and pass, but CodeBuild finds no report files:

```yaml
phases:
  build:
    commands:
      - pytest --junitxml=results/tests.xml
reports:
  unit:
    files: [tests.xml]
    base-directory: reports
    file-format: JUNITXML
```

What is the cause?

- A. The file must also be listed in the `artifacts` section
- B. `JUNITXML` isn't a format that CodeBuild can read
- C. `base-directory` names the wrong folder
- D. The `reports` section must be inside the `build` phase

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The tests write to `results`, but the report section looks in `reports`. JUnit XML is a supported format. `reports` is a section of its own at the top level, and reports are collected without an entry in `artifacts`.

</details>

## Question 23

**Domain:** Testing and Deployment
**Topic:** Protecting a stack
**Day:** 16

A developer deleted a production stack by mistake in the CloudFormation console. The team wants CloudFormation to refuse such a request in future.

What should the team turn on?

- A. Termination protection for the stack
- B. Drift detection on a daily schedule
- C. A stack policy that denies all updates
- D. `DeletionPolicy: Retain` for each resource

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** With termination protection, a request to delete the stack fails. `DeletionPolicy: Retain` keeps the resources, but the stack itself is still deleted. A stack policy is checked during updates, not deletions, and drift detection only reports manual changes.

</details>

## Question 24

**Domain:** Testing and Deployment
**Topic:** Upstream repositories
**Day:** 17

A team uses internal packages from the CodeArtifact repository `company` and public packages from npmjs. The team's own packages are in the repository `web`. Developers should configure only one address in npm.

Which setup meets this requirement?

- A. Use `web`, and copy each package from `company` during the build
- B. Use `web`, with `company` as its upstream, which connects to npmjs
- C. Use npmjs, with `web` and `company` as its upstream repositories
- D. Use `company`, with an external connection to the repository `web`

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** CodeArtifact searches `web` first, then its upstream `company`, and finally the public registry through the external connection. An external connection leads to a public registry, not to another repository. npmjs can't have private repositories as upstreams, and copying packages is extra work that becomes outdated.

</details>

## Question 25

**Domain:** Development with AWS Services
**Topic:** Required key condition
**Day:** 5

A table has the partition key `customerId` and the sort key `orderDate`. A function must list the orders of one customer for December 2026, but this call fails:

```text
query(KeyConditionExpression=Key("orderDate").begins_with("2026-12"))
ValidationException: Query condition missed key schema element: customerId
```

What should the developer do?

- A. Move the condition on `orderDate` to a `FilterExpression`
- B. Set `ScanIndexForward` to false in the call
- C. Add an equality condition on `customerId` to the key condition
- D. Add a `begins_with` condition on `customerId` to the key condition

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Every Query needs an equality condition on the partition key, and a condition on the sort key can only be added to it. Moving `orderDate` to a `FilterExpression` leaves the Query without any key condition. `ScanIndexForward` changes the order of the results. The function `begins_with` works on a sort key, but not on a partition key such as `customerId`.

</details>

## Question 26

**Domain:** Testing and Deployment
**Topic:** Local cache modes
**Day:** 17

A CodeBuild project builds a container image every few minutes. Most of the time goes into image layers that haven't changed. The team accepts that the cache is sometimes empty.

Which cache should the developer choose?

- A. A local cache in custom mode for the test reports
- B. A local cache in source mode
- C. A local cache in Docker layer mode
- D. An Amazon S3 cache for the pip folder

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The Docker layer mode keeps image layers on the build machine, which helps when builds follow each other quickly. The source mode keeps Git data. A cache for the pip folder or the reports stores other files, so the image layers would still be built each time.

</details>

## Question 27

**Domain:** Security
**Topic:** OIDC trust conditions
**Day:** 8

A role lets GitHub Actions workflows deploy to AWS. This is its trust policy:

```json
{
  "Effect": "Allow",
  "Principal": { "Federated": "arn:aws:iam::111122223333:oidc-provider/token.actions.githubusercontent.com" },
  "Action": "sts:AssumeRoleWithWebIdentity",
  "Condition": {
    "StringLike": { "token.actions.githubusercontent.com:sub": "repo:*" }
  }
}
```

What is the problem?

- A. The action must be `sts:AssumeRole` for a federated principal
- B. The workflow must store an access key to call AWS STS
- C. Workflows in any GitHub repository can assume the role
- D. The role can't be assumed, because a condition can't contain `*`

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The condition accepts every repository, so it must be limited to the team's own one, such as `repo:example/orders:*`. With OpenID Connect, no access key is stored. `sts:AssumeRoleWithWebIdentity` is the right action for a web identity, and `StringLike` allows wildcards.

</details>

## Question 28

**Domain:** Security
**Topic:** Secrets in build logs
**Day:** 17

A script in a build prints a deployment token in Base64 form. The token comes from `env: secrets-manager`, and the encoded text is readable in the log, which many people can open.

Which TWO steps should the developer take? (Select TWO.)

- A. Turn on privileged mode for the project
- B. Rotate the token in AWS Secrets Manager
- C. Remove the command that prints the token
- D. Shorten the timeout of the CodeBuild project
- E. Move the token to `env: parameter-store`

<details>
<summary>Answer</summary>

**Answer:** B, C

**Explanation:** CodeBuild hides only the exact value of a secret, so an encoded form stays readable. The command must go, and the token must be replaced, because others may have seen it. Parameter Store has the same limit in the log. Privileged mode is for building images, and a timeout doesn't hide anything.

</details>

## Question 29

**Domain:** Security
**Topic:** Service role permissions
**Day:** 17

A CodeBuild service role has only this policy. A build must read parameters, write its log to CloudWatch Logs and store its artifact in Amazon S3:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    { "Effect": "Allow", "Action": "ssm:GetParameters",
      "Resource": "arn:aws:ssm:ap-southeast-2:111122223333:parameter/orders/*" },
    { "Effect": "Allow", "Action": "s3:GetObject",
      "Resource": "arn:aws:s3:::amzn-s3-demo-bucket/*" }
  ]
}
```

Which TWO permissions are missing? (Select TWO.)

- A. `ssm:PutParameter` on the parameters below `/orders/`
- B. `iam:PassRole` on the CodeBuild service role
- C. `codebuild:StartBuild` on the CodeBuild project
- D. `logs:CreateLogStream` and `logs:PutLogEvents` on the log group
- E. `s3:PutObject` on the artifact bucket's objects

<details>
<summary>Answer</summary>

**Answer:** D, E

**Explanation:** The build uses this role to write its log and to upload the artifact, and the policy allows only reading. `iam:PassRole` is needed by the person who assigns the role to the project, and `codebuild:StartBuild` by whoever starts a build. The build only reads parameters, so `ssm:PutParameter` would be too much.

</details>

## Question 30

**Domain:** Security
**Topic:** Builds of untrusted code
**Day:** 17

A public repository uses CodeBuild to test pull requests from people outside the company. The project's service role can deploy to production and read all secrets. A pull request can change the `buildspec.yml`.

What is the MOST secure solution?

- A. The same project, with a buildspec that never prints any environment variables
- B. The same project, with the secrets moved from Secrets Manager to Parameter Store
- C. A separate project for pull requests, with a role that allows almost nothing
- D. A separate project for pull requests, with the same role and a shorter timeout

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Whoever can change the buildspec can use everything that the role allows, so untrusted code needs its own role with minimal permissions. Rules in the buildspec don't help, because the pull request can replace them. The role could read Parameter Store as well, and a shorter timeout still leaves enough time for misuse.

</details>
