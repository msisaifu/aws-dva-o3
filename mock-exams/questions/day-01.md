# Day 1: Baseline and exam setup

## Question 1

**Domain:** Development with AWS Services
**Topic:** Exam format
**Day:** 1

A candidate has two minutes left in the DVA-C03 exam and four questions still unanswered. They can't work out any of the four in time.

What should the candidate do?

- A. Leave all four blank, because wrong answers reduce the score
- B. Answer only the two that seem easiest and leave the others blank
- C. Pick an answer for all four questions before the time runs out
- D. Flag all four questions, so that they are left out of the scoring

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Unanswered questions are marked incorrect and there is no penalty for guessing, so a guess can only help. Wrong answers don't take marks away, so leaving some or all of the questions blank gains nothing. Flagging a question is only a reminder to return to it and doesn't remove it from scoring.

</details>

## Question 2

**Domain:** Development with AWS Services
**Topic:** Exam domains
**Day:** 1

A candidate has time to revise only two exam domains this week and wants them to cover the largest combined share of the scored content.

Which two domains should the candidate choose?

- A. Development with AWS Services, and Security
- B. Development with AWS Services, and Testing and Deployment
- C. Security, and Troubleshooting and Optimization
- D. Testing and Deployment, and Troubleshooting and Optimization

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Development with AWS Services is worth 30% and Security 26%, which makes 56% together. Development with Testing and Deployment comes to 52%. Security with Troubleshooting and Optimization comes to 48%, and the two 22% domains together make only 44%.

</details>

## Question 3

**Domain:** Development with AWS Services
**Topic:** SDK, API, permission and feature
**Day:** 1

A developer is labelling notes about saving an item to a DynamoDB table.

Which label is correct?

- A. `dynamodb:PutItem` is the SDK call
- B. `PutItem` is the API operation
- C. `client.put_item(...)` is the IAM permission
- D. `PutItem` is the service feature

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** `PutItem` is the request that the DynamoDB service accepts, which makes it an API operation. The form with a service prefix, `dynamodb:PutItem`, is the permission that a policy must allow. `client.put_item(...)` is the boto3 code that builds and sends the request. A service feature is something the service can do, such as conditional writes.

</details>

## Question 4

**Domain:** Testing and Deployment
**Topic:** Toolchain setup
**Day:** 1

A developer sets up a new laptop and runs two checks:

```text
$ aws --version
aws-cli/2.31.0 Python/3.13.7 Darwin/25.0.0 exe/arm64

$ python3 -c "import boto3; print(boto3.__version__)"
ModuleNotFoundError: No module named 'boto3'
```

What should the developer do?

- A. Reinstall the AWS CLI, because it includes boto3
- B. Configure AWS credentials so that boto3 can be found
- C. Attach a policy that allows the user to call boto3
- D. Install boto3 in the Python environment being used

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** The AWS CLI and the SDK for Python are separate tools, so a working CLI doesn't make boto3 available to `python3`. Reinstalling the CLI therefore changes nothing. The error comes from Python before any AWS request is made, so credentials and IAM policies aren't involved.

</details>

## Question 5

**Domain:** Troubleshooting and Optimization
**Topic:** AWS Budgets
**Day:** 1

A developer has set an AWS Budgets alert at US$10 a month in a training account. The alert email arrives while a forgotten EC2 instance is still running. No budget actions are configured.

What should the developer expect?

- A. The instance has been stopped, and it starts again next month
- B. The instance keeps running and adding cost until it is stopped
- C. The account is suspended until the budget amount is increased
- D. The instance keeps running, but usage above US$10 is free

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** A budget alert is a notification, so the developer still has to find and stop the resource. It doesn't stop instances or suspend the account by itself. A budget is also not a price cap, so usage above the amount is charged as normal.

</details>

## Question 6

**Domain:** Security
**Topic:** Root user protection
**Day:** 1

A developer has just created a separate AWS account for training.

Which actions protect the account's root user? (Select TWO.)

- A. Turn on multi-factor authentication for the root user
- B. Create root access keys and rotate them every month
- C. Attach a read-only IAM policy to the root user
- D. Avoid creating any access keys for the root user
- E. Use the root user only from the AWS CLI

<details>
<summary>Answer</summary>

**Answer:** A, D

**Explanation:** MFA means that a stolen password isn't enough to sign in, and a root user without access keys has no long-term key to leak. Rotated root keys still give unrestricted access for as long as they exist. You can't attach an IAM policy to the root user. Working as root from the CLI needs credentials with full power, which is what you want to avoid.

</details>

## Question 7

**Domain:** Troubleshooting and Optimization
**Topic:** Exam scoring
**Day:** 1

A candidate receives a scaled score of 735 on DVA-C03. The score report shows that Troubleshooting and Optimization needs improvement, while the other three domains are strong.

What is the result?

- A. A fail, because every domain must reach 720
- B. A fail, because the pass mark is 750
- C. A pass, but only after retaking the weak domain
- D. A pass, because only the overall score counts

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** The exam uses compensatory scoring, so strong domains can make up for a weak one, and 735 is above the pass mark of 720. There is no minimum for each domain. The pass mark isn't 750, and single domains can't be retaken.

</details>

## Question 8

**Domain:** Testing and Deployment
**Topic:** Exam scope
**Day:** 1

A candidate is deciding which Testing and Deployment skills to practise for DVA-C03.

Which skill is within the scope of the exam?

- A. Designing the network layout for a multi-Region deployment
- B. Designing and creating a new CI/CD pipeline for a company
- C. Preparing an artefact and releasing it through an existing pipeline
- D. Patching the operating system of the servers that run builds

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The domain covers preparing artefacts, automating tests and deploying with CI/CD services, so using an existing pipeline is in scope. The exam guide lists designing or creating pipelines, designing network infrastructure and administering operating systems as out of scope.

</details>

## Question 9

**Domain:** Security
**Topic:** Exam scope for AI
**Day:** 1

A developer with older DVA-C02 notes wants to add the AI security material that DVA-C03 expects.

Which topic should the developer add?

- A. Risks of using AI services from application code, such as exposing sensitive data
- B. Designing a safety framework for training new foundation models
- C. Writing the AI governance policy for an entire organisation
- D. Selecting the best foundation model for each business unit

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The Security domain includes the risks of AI services, seen from the side of a developer who calls them. Designing AI safety frameworks, implementing governance and selecting foundation models are all listed as out of scope for this exam.

</details>

## Question 10

**Domain:** Troubleshooting and Optimization
**Topic:** Missing credentials
**Day:** 1

A developer runs these commands on a new laptop:

```text
$ aws --version
aws-cli/2.31.0 Python/3.13.7 Darwin/25.0.0 exe/arm64

$ aws sts get-caller-identity
Unable to locate credentials.
```

What does the output show?

- A. The CLI is installed, but the user has no permission to call AWS STS
- B. The CLI is installed, but it has no credentials to sign requests with
- C. The CLI is not installed correctly and has to be reinstalled
- D. The AWS account has been closed or is not active yet

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The version check proves that the CLI works, and the second message means it found no credentials to sign a request with. A permissions problem would come back from AWS as an access denied error, and that needs a signed request first. Reinstalling doesn't add credentials. No request was sent, so the output says nothing about the state of the account.

</details>

## Question 11

**Domain:** Security
**Topic:** Checking the identity in use
**Day:** 1

Before starting a lab, a developer checks which identity the CLI is using:

```json
{
  "UserId": "111122223333",
  "Account": "111122223333",
  "Arn": "arn:aws:iam::111122223333:root"
}
```

What should the developer do before continuing?

- A. Continue, because the ARN shows an administrator role
- B. Attach a least-privilege policy to the identity shown
- C. Change the account ID so that it differs from the user ID
- D. Switch to a non-root identity and delete the root access keys

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** An ARN that ends in `:root` means that the CLI is signing requests as the root user, which has unrestricted access. Labs should use a non-root identity, and root shouldn't have access keys at all. The ARN of an assumed role looks different, so this isn't an administrator role. You can't limit root with an IAM policy, and it is normal for the root user's ID to match the account ID.

</details>

## Question 12

**Domain:** Development with AWS Services
**Topic:** Exam timing
**Day:** 1

A candidate has answered 25 of the 65 questions after 60 minutes of the 130-minute exam.

How much time is left, on average, for each remaining question?

- A. 1 minute 5 seconds
- B. 1 minute 30 seconds
- C. 1 minute 45 seconds
- D. 2 minutes

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** There are 130 - 60 = 70 minutes left for 65 - 25 = 40 questions, and 70 / 40 = 1.75 minutes, or 1 minute 45 seconds. Two minutes is the average for the whole exam, but this candidate has fallen behind it. Dividing the remaining 70 minutes by all 65 questions gives about 1 minute 5 seconds. A pace of 1 minute 30 seconds would use only 60 of the 70 minutes.

</details>

## Question 13

**Domain:** Testing and Deployment
**Topic:** Docker setup
**Day:** 1

A developer checks a new laptop before using container images:

```text
$ docker --version
Docker version 28.4.0, build d8eb465

$ docker ps
Cannot connect to the Docker daemon at unix:///var/run/docker.sock.
Is the docker daemon running?
```

What is the MOST likely fix?

- A. Start Docker, because only its client is responding
- B. Install the AWS SAM CLI, because it includes the daemon
- C. Sign in to AWS, because Docker needs AWS credentials
- D. Reinstall the client, because its version is missing

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** `docker --version` only checks the client, while `docker ps` has to talk to the background service, which isn't running. The AWS SAM CLI can use Docker but doesn't include it. Local Docker commands don't need AWS credentials. The client reported its version, so it doesn't need to be reinstalled.

</details>

## Question 14

**Domain:** Security
**Topic:** API operations and permissions
**Day:** 1

A service calls the Lambda `Invoke` operation through an SDK. Its role has this policy, and every call is denied:

```json
{
  "Effect": "Allow",
  "Action": "lambda:Invoke",
  "Resource": "arn:aws:lambda:ap-southeast-2:111122223333:function:orders"
}
```

What should the developer change?

- A. Change `Resource` to the ARN of the calling service
- B. Change `Action` to `lambda:InvokeFunction`
- C. Change `Action` to `lambda:invoke` in lower case
- D. Change `Effect` to `Permit` for this operation

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The `Invoke` operation is authorised by the permission `lambda:InvokeFunction`, so the name in this policy matches nothing. The resource is already right, because it names the function being called. Action names aren't case-sensitive, so lower case makes no difference. The only valid effects are `Allow` and `Deny`.

</details>

## Question 15

**Domain:** Troubleshooting and Optimization
**Topic:** Reading errors
**Day:** 1

A developer runs a Python script that uses a boto3 client named `client` for DynamoDB. The role has full access to the table.

```text
Traceback (most recent call last):
  File "save.py", line 7, in <module>
    client.putItem(TableName="notes", Item=item)
AttributeError: 'DynamoDB' object has no attribute 'putItem'
```

What is the cause?

- A. The role needs a permission called `dynamodb:putItem`
- B. The table doesn't have an attribute named `putItem`
- C. The SDK call is misnamed, so no request was sent
- D. DynamoDB rejected the request because the item is invalid

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** boto3 names its methods in snake case, so the SDK call is `put_item`. Python raised the error locally, before any API request existed. A missing permission would return `AccessDeniedException` from the service. The word "attribute" here refers to the Python object and not the table, and DynamoDB never saw the item.

</details>

## Question 16

**Domain:** Development with AWS Services
**Topic:** SDK, API, permission and feature
**Day:** 1

A team rewrites a small service from Python to Go. The new version must save the same items to the same DynamoDB table, with the same conditional write, and it runs under the same role.

Which part has to change?

- A. The SDK call that builds the request
- B. The IAM permission in the role's policy
- C. The API operation that DynamoDB receives
- D. The service feature that checks the condition

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Each language has its own SDK, so the code that builds and sends the request is different. Both SDKs send the same `PutItem` operation, so the role still needs only `dynamodb:PutItem`. Conditional writes are a feature of DynamoDB itself and work the same way for every caller.

</details>

## Question 17

**Domain:** Security
**Topic:** Exposed credentials
**Day:** 1

A developer pushed a `.env` file containing an IAM user's access keys to a shared Git repository. They have since added `.env` to `.gitignore` and pushed again.

What should the developer do FIRST to remove the risk?

- A. Delete the `.env` file in a new commit
- B. Change the repository from public to private
- C. Rename the file so that it is harder to find
- D. Deactivate the exposed keys and stop using them

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Anyone who has seen the repository may have the keys, so the only sure fix is to make the keys useless. A `.gitignore` entry doesn't affect files that are already tracked. Deleting or renaming the file leaves the old version in the Git history. Making the repository private doesn't help with copies that were already taken.

</details>

## Question 18

**Domain:** Development with AWS Services
**Topic:** Requirement wording
**Day:** 1

A company must store customer profiles and look them up by customer ID within milliseconds. The team doesn't want to patch or scale any servers. The solution must have the LEAST operational overhead.

Which option should the team choose?

- A. A database that the team installs on an EC2 instance
- B. An Amazon DynamoDB table keyed by customer ID
- C. A database container that the team runs on EC2 instances
- D. JSON files on the disk of an EC2 instance, with an index

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** DynamoDB is a fully managed database that is fast for lookups by key, so there are no servers to patch or scale. Each of the other options could return a profile quickly, but the team would have to look after EC2 instances, and also the database software or the index. "Least operational overhead" points to the most managed option that meets every requirement.

</details>

## Question 19

**Domain:** Testing and Deployment
**Topic:** AWS CLI and SDK
**Day:** 1

A developer tests with `aws dynamodb put-item` in a terminal. The application later uses `client.put_item(...)` in boto3 to do the same thing.

Which statements are correct? (Select TWO.)

- A. The CLI command needs no IAM permission, because it isn't code
- B. The two approaches send the same API operation to DynamoDB
- C. The CLI command skips the condition checks that boto3 uses
- D. The two approaches need the same IAM permission
- E. Only the boto3 call sends a signed request

<details>
<summary>Answer</summary>

**Answer:** B, D

**Explanation:** The CLI and boto3 are two clients for the same service API, so both send `PutItem` and both need `dynamodb:PutItem`. IAM checks every request, whichever tool sent it. Conditions are evaluated by DynamoDB and can be used from either tool. The CLI signs its requests in the same way as an SDK.

</details>

## Question 20

**Domain:** Troubleshooting and Optimization
**Topic:** Error log
**Day:** 1

A candidate keeps an error log of missed practice questions. One entry has the topic, both answers and this reason: "Got it wrong."

Which replacement reason would be MOST useful for later study?

- A. "Question was worded badly, and the options were too long"
- B. "Need to study IAM and S3 again before the next mock exam"
- C. "Used the object ARN for a permission that works on the bucket"
- D. "Correct answer was the second option, and I chose the third"

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** A useful reason names the exact misunderstanding, and confusing the object ARN with the bucket ARN is something you can fix and test in a lab. Blaming the wording teaches nothing about AWS. Planning to study two whole services doesn't say what went wrong. The position of the answer is no help, because the options appear in a different order next time.

</details>

## Question 21

**Domain:** Security
**Topic:** API operations and permissions
**Day:** 1

An application calls the S3 `HeadObject` operation to read the size of existing objects, but receives a 403 error. The role's only S3 permission is `s3:ListBucket` on the bucket.

Which change grants the needed access with least privilege?

- A. Allow `s3:HeadObject` on the objects
- B. Allow `s3:GetObject` on the objects
- C. Allow `s3:*` on the bucket and the objects
- D. Allow `s3:ListBucket` on the objects

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** `HeadObject` returns an object's metadata and is authorised by `s3:GetObject` on the object. There is no IAM action called `s3:HeadObject`. Allowing `s3:*` would work, but it also permits deletes and configuration changes. `s3:ListBucket` applies to buckets, so using it with an object ARN matches nothing.

</details>

## Question 22

**Domain:** Troubleshooting and Optimization
**Topic:** Requirement wording
**Day:** 1

An application reads its logging level from an environment variable called `LOG_LEVEL`, which is set to `ERROR`. The team needs more detail in the test environment only, without changing application code.

What should the team do?

- A. Set `LOG_LEVEL` to `DEBUG` in the test environment
- B. Replace the variable with a fixed `DEBUG` value in the code
- C. Add an `if` statement that checks for the test environment
- D. Set `LOG_LEVEL` to `DEBUG` in every environment

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** "Without changing application code" points to a configuration change, and the application already reads `LOG_LEVEL` from its environment. A fixed value or a new `if` statement both edit the code. Changing the variable everywhere needs no code, but it also adds detail in production, which breaks the "test environment only" requirement.

</details>

## Question 23

**Domain:** Testing and Deployment
**Topic:** Checking the target account
**Day:** 1

A developer has access to a training account, 111122223333, and a production account, 444455556666. Before running a deployment command for a lab, the developer sees this:

```text
$ aws sts get-caller-identity --query Account --output text
444455556666
```

What should the developer do?

- A. Deploy, because the command shows that the credentials are valid
- B. Deploy, and then move the resources to the training account
- C. Edit the account ID in the output and run the command again
- D. Switch to the training account's credentials and check again

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** The command shows which account the current credentials belong to, and here it is production. The deployment would go there, so the developer must switch credentials and confirm the result first. Valid credentials aren't enough when they belong to the wrong account. Most resources can't simply be moved between accounts, and the output is only a report, so editing it changes nothing.

</details>

## Question 24

**Domain:** Development with AWS Services
**Topic:** Requirement wording
**Day:** 1

Orders are saved in a DynamoDB table. A separate search index must show each new order in near real time.

Which approach fits the requirement?

- A. Export the whole table to the index every night
- B. Rebuild the index with a script that runs every hour
- C. Send each table change to the index through a stream
- D. Ask an operator to refresh the index after busy periods

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** "Near real time" points to streams or events, where each change is passed on within moments of being made. A nightly export or an hourly rebuild is a scheduled batch, so new orders could be missing for up to an hour or a day. A manual refresh is slower still and depends on a person.

</details>

## Question 25

**Domain:** Security
**Topic:** Requirement wording
**Day:** 1

An application on an EC2 instance reads files from one S3 bucket. The team wants the MOST secure way to give it access.

Which solution should the team use?

- A. An IAM role for the instance that allows `s3:*` on all buckets
- B. An IAM role for the instance that allows `s3:GetObject` on that bucket's objects
- C. An IAM user's access keys, limited to that bucket, in a configuration file
- D. An IAM user's access keys in environment variables, rotated every 90 days

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** "Most secure" points to least privilege and temporary credentials, and a role limited to reading one bucket gives both. A role with `s3:*` on all buckets uses temporary credentials but grants far too much. Access keys are long-term credentials, so they can leak from a file or an environment variable and stay valid until someone deactivates them.

</details>

## Question 26

**Domain:** Troubleshooting and Optimization
**Topic:** Order of checks
**Day:** 1

A role has no DynamoDB permissions. Code using that role calls `PutItem` with a condition that the item must not exist yet. An item with the same key is already in the table.

Which result does the code receive?

- A. `ConditionalCheckFailedException`, because the item exists
- B. Success, because conditions apply only to updates
- C. Both errors, because the two checks run side by side
- D. `AccessDeniedException`, because authorisation comes first

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** IAM checks the permission before the service runs the request, so the call stops with `AccessDeniedException` and the condition is never evaluated. `ConditionalCheckFailedException` would appear only after the role is allowed to write. Conditions do work with `PutItem`. The checks happen in order, so a request returns one error and not both.

</details>

## Question 27

**Domain:** Development with AWS Services
**Topic:** SDK, API, permission and feature
**Day:** 1

An application already saves items with this code, and its role allows `dynamodb:PutItem` on the table:

```python
client.put_item(TableName="notes", Item=item)
```

The developer now wants the write to fail if the item already exists.

What has to change?

- A. The call needs a condition expression, and the role stays the same
- B. The role needs a conditional write permission, and the code stays the same
- C. The code must call a different API operation made for conditional writes
- D. The table must be recreated with the conditional write feature turned on

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** A conditional write is a feature used through an extra parameter on the same `PutItem` operation, so the developer changes only the arguments of the SDK call. The permission is still `dynamodb:PutItem`, and there is no separate permission or operation for conditional puts. Every table supports the feature, so nothing has to be turned on.

</details>

## Question 28

**Domain:** Testing and Deployment
**Topic:** DVA-C03 changes
**Day:** 1

A candidate has completed a course written for DVA-C02 and wants to fill the gaps before taking DVA-C03.

Which topics should the candidate add? (Select TWO.)

- A. Setting up on-premises data centre networks
- B. Using AI-assisted tools for development and testing
- C. Administering IAM users and groups for a company
- D. Training foundation models from the beginning
- E. Calling managed AWS AI services from an application

<details>
<summary>Answer</summary>

**Answer:** B, E

**Explanation:** DVA-C03 adds AI-assisted development, managed AI services and AI security, which older courses don't cover. Networking infrastructure and the administration of IAM users and groups are outside the exam's scope. The exam expects you to call existing models from code and not to train or select them.

</details>

## Question 29

**Domain:** Security
**Topic:** API operations and permissions
**Day:** 1

A code review finds a script that makes these two calls, and nothing else, with a new role:

```python
s3.list_objects_v2(Bucket="amzn-s3-demo-bucket")
lam.invoke(FunctionName="reports")
```

Which pair of permissions does the role need?

- A. `s3:ListObjectsV2` and `lambda:Invoke`
- B. `s3:GetObject` and `lambda:InvokeFunction`
- C. `s3:ListBucket` and `lambda:InvokeFunction`
- D. `s3:ListBucket` and `lambda:GetFunction`

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Neither permission shares its operation's name: listing objects needs `s3:ListBucket`, and invoking a function needs `lambda:InvokeFunction`. IAM has no actions called `s3:ListObjectsV2` or `lambda:Invoke`. `s3:GetObject` reads objects and doesn't list them. `lambda:GetFunction` returns information about a function and doesn't run it.

</details>

## Question 30

**Domain:** Troubleshooting and Optimization
**Topic:** Requirement wording
**Day:** 1

A report must be created once a month. The job takes two minutes, must finish without anyone's help, and can run at any time that day. The team wants the MOST cost-effective solution that meets all of these requirements.

Which option should the team choose?

- A. A small EC2 instance that is always on and runs the job from cron
- B. A Lambda function that a monthly schedule invokes
- C. A script that a developer runs by hand from a laptop
- D. Two EC2 instances, so that one can take over from the other

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** A scheduled function is charged only for the two minutes it runs, and nobody has to start it. An instance that is always on is paid for all month to do two minutes of work, and a second instance doubles that. Running the script by hand may be the cheapest, but it breaks the requirement to finish without anyone's help. The most cost-effective option must still meet every requirement.

</details>
