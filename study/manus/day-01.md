# Day 1: Baseline and exam setup

**Domain:** All domains

Today is about finding out where you stand and preparing your tools. Take the diagnostic test before studying anything, because an honest low score is more useful than a flattering one.

## Objectives

- [ ] Describe the exam's format and what each domain covers
- [ ] Record a baseline score for each domain
- [ ] Have a working toolchain and a safe training account
- [ ] Explain the difference between a service feature, an API operation, an SDK call and an IAM permission

## The exam at a glance

| Item | Detail |
| --- | --- |
| Questions | 65: 50 scored and 15 unscored, which aren't identified |
| Time | 130 minutes, or about two minutes a question |
| Pass mark | 720 on a scale of 100 to 1,000 |
| Question types | Multiple choice, and multiple response |
| Unanswered questions | Marked incorrect, so answer everything |
| Scoring | Compensatory: you need to pass overall, not in each domain |

### Domains and task statements

| Domain | Weight | Tasks |
| --- | --- | --- |
| Development with AWS Services | 30% | Code for applications on AWS; code for Lambda; data stores |
| Security | 26% | Authentication and authorisation; encryption and sensitive data; AI service risks |
| Testing and Deployment | 22% | Prepare artefacts; automate testing; deploy with CI/CD services |
| Troubleshooting and Optimization | 22% | Root cause analysis; observability; optimisation |

### What is out of scope

The exam guide says you aren't expected to:

- Design architectures, or design and create CI/CD pipelines
- Administer IAM users and groups, servers or operating systems
- Select foundation models, engineer prompts or design RAG architectures
- Design AI safety frameworks or implement AI governance
- Design AWS networking infrastructure

You still need to **use** these things. For example, you should be able to work with an existing pipeline, or call Amazon Bedrock from code.

## Core concepts

### Four ideas that are easy to mix up

Take one everyday action, saving an item to a DynamoDB table:

| Term | What it is | In this example |
| --- | --- | --- |
| Service feature | Something the service can do | Conditional writes |
| API operation | A request that the service accepts | `PutItem` |
| SDK call | Code that builds, signs and sends that request | `client.put_item(...)` in boto3 |
| IAM permission | The action a policy must allow | `dynamodb:PutItem` |

They fit together like this:

```flow
Your code makes an **SDK call**: `client.put_item(...)`
The SDK signs and sends an **API operation**: `PutItem`
IAM checks the **permission**: `dynamodb:PutItem`
Not allowed: `AccessDeniedException` | Allowed: the service runs the request
The **service feature** applies: a condition expression accepts or rejects the write
```

This tells you where to look when something fails. An `AccessDeniedException` is a permissions problem. A `ConditionalCheckFailedException` means that the request was authorised and the feature did its job.

### Names don't always match

Permissions often share the API operation's name, but not always. These are worth remembering:

| API operation | Permission needed |
| --- | --- |
| S3 `ListObjectsV2` | `s3:ListBucket` |
| S3 `HeadObject` | `s3:GetObject` |
| Lambda `Invoke` | `lambda:InvokeFunction` |

### Your error log

Create `error-log.md` in your study repository with these columns:

```markdown
| Topic | Question | Your answer | Correct answer | Reason | Follow-up lab |
| --- | --- | --- | --- | --- | --- |
| IAM | Sample question | Edit the role policy | Edit the bucket policy | Forgot that cross-account access needs both sides | Day 8 lab |
```

The **Reason** column matters most. "Forgot that cross-account access needs both sides" is something you can fix; "got it wrong" isn't. Log lucky guesses too.

## Exam traps and keywords

| Wording | What it is asking for |
| --- | --- |
| "Least operational overhead" | The most managed option that meets every requirement |
| "Most secure" | Least privilege, temporary credentials and encryption |
| "Most cost-effective" | The cheapest option that still meets every requirement |
| "Without changing application code" | A configuration or infrastructure change |
| "Near real time" | Streams or events, not a scheduled batch |
| "Select TWO" | Both must be right |

- **Trap: studying from DVA-C02 material alone.** DVA-C03 adds AI-assisted development, managed AI services and AI security.
- **Trap: choosing an option that works but breaks a constraint.** Several options may work. Find the deciding constraint before you read them.
- **Trap: leaving a question blank.** There is no penalty for guessing.

## Hands-on lab

Nothing here should cost money, apart from any resources you choose to create later.

- [ ] Read the official exam guide and its four domain pages.
- [ ] Take the diagnostic: run `/mock-exam full`, and choose Exam mode.
- [ ] Record your score for each domain, and log every missed or guessed question.
- [ ] Set up a separate training account, turn on MFA for the root user, and don't create root access keys.
- [ ] Create an AWS Budgets alert with a low monthly limit, such as US$10. AWS billing is in US dollars by default.
- [ ] Check your tools with the commands below, and install anything missing.
- [ ] Run `aws sts get-caller-identity` and confirm that it shows the training account and not the root user.
- [ ] Create a study repository with a `.gitignore` that excludes `.env` files and credentials.

```bash
aws --version
python3 -c "import boto3; print(boto3.__version__)"
docker --version
sam --version
git --version
aws sts get-caller-identity
```

There are no AWS resources to clean up today. Keep the budget alert running all month.

> **Checkpoint:** without notes, explain what happens between calling `client.put_item(...)` and the item being stored. Name the SDK call, the API operation, the IAM permission and one service feature.

## Flashcards

- How many questions, and how many are scored? :: 65 questions, of which 50 are scored.
- How long is the exam, and what is the pass mark? :: 130 minutes, and 720 on a scale of 100 to 1,000.
- Which domain has the largest weighting? :: Development with AWS Services, at 30%. Security is next, at 26%.
- Must you pass every domain? :: No. Scoring is compensatory, so only the overall result counts.
- API operation or permission: `dynamodb:PutItem`? :: A permission. The API operation is `PutItem`.
- Which permission does `ListObjectsV2` need? :: `s3:ListBucket`, on the bucket ARN.
- Which permission does Lambda `Invoke` need? :: `lambda:InvokeFunction`.
- What does "least operational overhead" point to? :: The most managed option that meets every requirement.
- Which command shows the identity you are using? :: `aws sts get-caller-identity`

## Sources

- [DVA-C03 exam guide](https://docs.aws.amazon.com/aws-certification/latest/developer-associate-03/developer-associate-03.html)
- [AWS Certified Developer – Associate](https://aws.amazon.com/certification/certified-developer-associate/)

## Question 1

**Domain:** Security
**Topic:** API operations and permissions

A developer's code calls the S3 `ListObjectsV2` operation and receives an `AccessDenied` error. The role's policy allows `s3:GetObject` on `arn:aws:s3:::amzn-s3-demo-bucket/*`.

What should the developer add to the policy?

- A. `s3:ListObjectsV2` on the object ARN
- B. `s3:ListBucket` on the bucket ARN
- C. `s3:ListBucket` on the object ARN
- D. `s3:HeadObject` on the bucket ARN

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** `ListObjectsV2` is authorised by `s3:ListBucket`, which applies to the bucket itself. There are no IAM actions called `s3:ListObjectsV2` or `s3:HeadObject`. Using the object ARN with `s3:ListBucket` doesn't match, because listing is a bucket-level action.

</details>

## Question 2

**Domain:** Troubleshooting and Optimization
**Topic:** Reading errors

An application's call to `PutItem` in DynamoDB returns `ConditionalCheckFailedException`.

What does this tell the developer?

- A. The role is missing the `dynamodb:PutItem` permission
- B. The table has run out of write capacity for the partition
- C. The SDK could not find any credentials to sign the request
- D. The request was authorised, but its condition was not met

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** The condition is evaluated only after the request has been authenticated and authorised. A missing permission returns `AccessDeniedException`, and a capacity problem returns a throttling error. Without credentials, the SDK fails before it sends a request.

</details>

## Question 3

**Domain:** Development with AWS Services
**Topic:** SDK fundamentals

What does an AWS SDK do when an application calls a service operation?

- A. It builds and signs an HTTPS request to the service's API
- B. It opens a direct database connection to the service
- C. It grants the application any permission that it is missing
- D. It deploys the resource that the operation refers to

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** An SDK turns a method call into a signed API request, and also handles retries and response parsing. It communicates through the service's API and not a database connection. IAM policies decide permissions, and an SDK can't add them. Operations act on resources, but calling one doesn't deploy whatever it refers to.

</details>

## Question 4

**Domain:** Security
**Topic:** Secure account setup

A developer is setting up a new training account and needs programmatic access from a laptop.

Which approach is MOST secure?

- A. Create access keys for the root user and store them in the CLI config
- B. Create an IAM user with administrator access and share its keys by email
- C. Sign in through IAM Identity Center and use temporary credentials
- D. Commit an IAM user's access keys to a private Git repository

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** IAM Identity Center gives the CLI short-lived credentials, so no long-term key sits on the laptop. Root access keys give unrestricted access and should be avoided. Emailing keys or committing them to a repository exposes long-term credentials, even if the repository is private.

</details>

## Question 5

**Domain:** Development with AWS Services
**Topic:** Reading requirements

A team must run a short piece of code whenever a file arrives in an S3 bucket. The solution must have the LEAST operational overhead.

Which option should the team choose?

- A. An EC2 instance that polls the bucket every minute
- B. An S3 event notification that invokes a Lambda function
- C. A container on Amazon ECS that lists the bucket on a schedule
- D. A cron job on a laptop that runs the AWS CLI

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** An event notification with Lambda needs no servers and no polling, and it runs only when a file arrives. The EC2 and ECS options can work, but they add infrastructure or scheduling to look after and check the bucket when nothing has changed. A laptop is not a dependable place to run production work.

</details>
