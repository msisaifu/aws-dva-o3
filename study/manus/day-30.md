# Day 30: Light review and readiness decision

**Domain:** All domains

Today you don't learn anything new. You look once at what you know, check the practical things, and rest. A rested head finds more points than another chapter does.

## Objectives

- [ ] Refresh the most important facts, for two hours at most
- [ ] Confirm the five signs that you are ready
- [ ] Check the appointment, ID and place or computer
- [ ] Stop heavy study at least six hours before the exam

## Plan for the day

```flow
**One hour:** the recall sheet below, aloud and without notes
**30 minutes:** the open items in your error log
**30 minutes:** the practical checklist
**From six hours before the exam:** no more heavy study
**Night before:** sleep
```

## Are you ready?

Take the exam when **all five** are true:

- [ ] I reached at least 80% in two timed practice tests.
- [ ] I can explain every item in my error log.
- [ ] I can build and deploy a small application with Lambda, API Gateway and DynamoDB without a tutorial.
- [ ] I can find errors in IAM, Lambda, API Gateway, DynamoDB, SQS, S3, ECS and CI/CD.
- [ ] I can answer DVA-C03 questions on AI development and AI security, without relying on DVA-C02 material.

Is one missing? Then moving the date is the cheaper choice, as long as the appointment is more than 24 hours away.

## Recall sheet

Cover the right column. Whatever you know, skip. Whatever makes you hesitate, read once.

### Limits

| What | Value |
| --- | --- |
| Lambda timeout | 30 minutes (1,800 s) at most. Older material says 15 |
| Lambda memory | 128 MB to 10,240 MB. 1,769 MB is one vCPU |
| Lambda concurrency | 1,000 for each account and Region, can be raised |
| Lambda payload | 6 MB synchronous, 1 MB asynchronous |
| API Gateway timeout | 29 seconds by default for a REST API. 30 seconds for an HTTP API |
| API Gateway payload | 10 MB |
| DynamoDB item | 400 KB |
| DynamoDB page of a query | 1 MB |
| DynamoDB partition | 3,000 read units and 1,000 write units per second |
| SQS retention | 4 days by default, 14 at most |
| SQS visibility timeout | 30 seconds by default, 12 hours at most |

> Limits change. For the exam, understand what they lead to: work that takes too long for API Gateway runs asynchronously, and large files go to S3 with a presigned URL.

### Common errors

| Error | Usual cause |
| --- | --- |
| `AccessDenied` | No allow, or an explicit deny. The message often names the policy type |
| `ExpiredToken` | Temporary credentials have run out |
| `ThrottlingException`, 429 | Too many calls. Backoff with jitter |
| `ProvisionedThroughputExceededException` | Too little capacity, or a hot partition |
| `ConditionalCheckFailedException` | The condition was false. Don't simply repeat |
| 502 from API Gateway | The function crashed, or its answer has the wrong format |
| 504 from API Gateway | The integration was too slow |
| `CannotPullContainerError` | Execution role, network path to ECR, or a wrong image name |

### IAM

```flow
Is there an **explicit deny** anywhere? Then denied
Do the **limits** allow it: SCP, boundary, session policy? If not, denied
**Same account:** one allow is normally enough, in the identity or the resource policy
**Other account:** both sides must allow
Nothing allows it? Denied
```

- **Trust policy:** who may take on the role. **Permissions policy:** what the role may do.
- Two exceptions in the same account: a role's trust policy and a KMS key policy must always agree.

### DynamoDB

| Operation | Remember |
| --- | --- |
| `GetItem` | One item, full key |
| `Query` | One partition key, sort key optional |
| `Scan` | Reads everything. A filter saves no capacity |
| `PutItem` | Replaces the whole item. With `attribute_not_exists`, only new ones |
| `UpdateItem` | Changes single attributes, creates the item if it is missing |
| `BatchWriteItem` | Up to 25, not atomic. Retry `UnprocessedItems` |
| `TransactWriteItems` | Up to 100, all or nothing, double the capacity |

One RCU is one strongly consistent read of 4 KB per second, or two eventually consistent ones. One WCU is one write of 1 KB.

### Lambda

- **Synchronous:** the caller gets the error, and must retry.
- **Asynchronous:** two more attempts, then a destination or a dead-letter queue.
- **SQS:** the message comes back after the visibility timeout. Report single failures with `batchItemFailures`.
- **Streams:** the shard waits until the batch succeeds or expires.
- Code **outside** the handler runs once for each environment. Connections belong there.
- Reserved concurrency limits and guarantees. Provisioned concurrency prevents cold starts.

### Deployment

| Words | Strategy |
| --- | --- |
| "Small share first, then everything" | Canary |
| "Equal steps" | Linear |
| "Second environment, fast way back" | Blue/green |
| "No additional capacity" | Rolling |
| "Fastest, downtime is acceptable" | All at once |
| "Turn a feature on without a release" | AppConfig feature flag |

### AI and AI security

- **Bedrock:** `InvokeModel` needs `bedrock:InvokeModel`. `Converse` has one format for all models and needs the same permission.
- **Guardrails** filter input and output. They don't replace IAM.
- **Agents:** a narrow role, checks in code, human approval for dangerous actions, isolated sessions.
- **Prompt injection:** treat outside text as data. A system prompt is no security control.
- **AI-generated code:** you review it, test it against the requirement, and check permissions, secrets and dependencies.

## Practical checklist

### For both

- [ ] Check the date, time and **time zone** in the confirmation email.
- [ ] Compare the first name, last name and date of birth on your ID with your AWS Certification account. They must be the same.
- [ ] Put the **original**, unexpired ID ready, with your name in English letters. Photos, copies and paper IDs don't count.
- [ ] Is ESL +30 shown in your appointment, if you asked for it? The exam should then last 160 minutes.

### At a test centre

- [ ] Take **two** forms of ID, at least one of them a primary ID. Check the list on the AWS page.
- [ ] Plan the route. Be there 15 to 30 minutes early.
- [ ] An unscheduled break is possible, but the clock keeps running.

### Online

- [ ] Run the **system test** on the same computer and in the same network as for the exam.
- [ ] Use a private computer if you can. Company laptops often block the exam software.
- [ ] Clear the desk and the room. Tell the others at home.
- [ ] Start the check-in up to 30 minutes early. If you are more than 15 minutes late, the exam and the fee are lost.
- [ ] **No breaks.** You must stay in the view of the camera the whole time.

## Exam traps and keywords

- **Trap: learn one more service quickly.** It confuses what you already know.
- **Trap: a full test today.** A bad result costs confidence and brings no knowledge.
- **Trap: be exact about old numbers.** Where DVA-C02 material and the documentation differ, the documentation is right.
- **Trap: leave the ID and the computer for the last hour.** Most lost appointments could have been avoided the day before.

## Hands-on lab

No new lab today. Only this:

- [ ] Say aloud how you would build a small order API: the services, the roles, the error handling, the deployment. Five minutes, no notes.
- [ ] Go through the open items in your error log.
- [ ] Optional: ten easy questions with `/mock-exam 10`, to get into the rhythm.
- [ ] Complete the practical checklist.
- [ ] Look at your AWS account: are all practice stacks deleted, and is the budget alarm quiet?
- [ ] Six hours before the exam: close everything. Eat, walk, sleep.

### After the exam

- The result comes within **five business days**, in your AWS Certification account under Exam History.
- **Passed?** Congratulations. The certification is valid for **three years**.
- **Not passed?** The report shows your weaker domains. Write down the topics that you remember on the same day, but share no questions. After 14 days you can try again, and Days 27 to 29 are your plan.

## Flashcards

- When do you stop heavy study? :: At least six hours before the exam.
- What is the maximum Lambda timeout? :: 30 minutes, or 1,800 seconds.
- What always wins in IAM? :: An explicit deny.
- What do cross-account requests need? :: An allow on both sides.
- What does `TransactWriteItems` cost? :: Double the write capacity.
- How often does Lambda retry an asynchronous event? :: Two more times.
- What does a 504 from API Gateway mean? :: The integration didn't answer in time.
- Which IDs do you need at a test centre? :: Two, at least one of them a primary ID.
- Are breaks allowed in the online exam? :: No.
- When does the result come? :: Within five business days.
- How long is the certification valid? :: Three years.

## Sources

- [AWS Certification: before testing](https://aws.amazon.com/certification/policies/before-testing/)
- [AWS Certification: during testing](https://aws.amazon.com/certification/policies/during-testing/)
- [AWS Certification: after testing](https://aws.amazon.com/certification/policies/after-testing/)
- [Lambda quotas](https://docs.aws.amazon.com/lambda/latest/dg/gettingstarted-limits.html)
- [API Gateway quotas](https://docs.aws.amazon.com/apigateway/latest/developerguide/limits.html)
- [DynamoDB quotas](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/ServiceQuotas.html)
- [Policy evaluation logic](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_evaluation-logic.html)
