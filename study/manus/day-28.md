# Day 28: Targeted repair day

**Domain:** All domains

You have three weak topics from yesterday, and one day. For each topic you do the same thing: recall, build, break, answer questions. Choose your three blocks below, and leave the others alone.

## Objectives

- [ ] Choose three topics from yesterday's list, not from your mood
- [ ] Complete one lab and one question set for each topic
- [ ] Explain each topic aloud in two minutes, without notes
- [ ] Mark each of the three as repaired, or as open

## Plan for the day

```flow
**10 minutes:** write what you know about the topic, without notes
**15 minutes:** compare with the lesson, and mark what was missing
**60 minutes:** one lab, with one deliberate failure
**20 minutes:** 10 questions on this topic
**10 minutes:** explain the topic aloud
```

That is about two hours for each topic, and six for the day. Take a real break between the blocks.

### Repaired or open?

| Result | Decision |
| --- | --- |
| At least 8 of 10 questions, and the explanation was fluent | Repaired. Cross it off |
| 8 of 10, but the explanation was slow | One more look on Day 30 |
| Under 8 | Read each reason once more. Repeat five questions tomorrow, before the final test |

## Block 1: DynamoDB

**Build:** a table with `customerId` and `orderId`, and a GSI by status. Write twice with a condition, query the table and the index, and follow the pages. The DynamoDB lab contains all of it.

**Break it:** query by an attribute that isn't a key. Write an item that already exists, with `attribute_not_exists`.

**Calculate**, then check:

| Load | Capacity |
| --- | --- |
| 30 strongly consistent reads per second, 6 KB each | 6 KB → 2 units. 30 × 2 = **60 RCU** |
| 100 eventually consistent reads per second, 3 KB each | 3 KB → 1 unit, half of it. 100 × 0.5 = **50 RCU** |
| 20 writes per second, 1.5 KB each | 1.5 KB → 2 units. 20 × 2 = **40 WCU** |
| 10 transactional writes per second, 1 KB each | Double for transactions. 10 × 2 = **20 WCU** |

**Say aloud:** when is a GSI right, and when an LSI? Why does a filter save nothing? What is a hot partition, and why doesn't on-demand mode prevent it?

## Block 2: IAM

**Build:** a role for a function that reads one bucket, then a role for another account with an external ID.

**Break it:** remove the statement in the trust policy, then the permission. Compare the two error messages.

**Decide**, then check:

| Situation | Result |
| --- | --- |
| Same account. The role allows `s3:GetObject`, and the bucket policy says nothing about it | **Allowed.** One side is enough |
| Other account. The role allows it, and the bucket policy says nothing | **Denied.** Both sides must allow |
| The role allows everything. Its permissions boundary allows only S3. The call goes to DynamoDB | **Denied.** The boundary limits |
| The role allows it, and an SCP of the organisation denies it | **Denied.** An explicit deny always wins |
| A function should use a role whose trust policy names only `ec2.amazonaws.com` | **Not possible.** The trust policy must name `lambda.amazonaws.com` |
| The bucket policy allows it, but the object is encrypted with a KMS key that the role may not use | **Denied**, with a `kms:` action |

**Say aloud:** which policy contains a `Principal`? What is the difference between a trust policy and a permissions policy?

## Block 3: Deployment

**Build:** a function with an alias, a canary release and an error alarm (Day 18). Or an ECS service with a rolling update and a circuit breaker (Day 19).

**Break it:** release a version that fails. Watch the way back, and find the event that started it.

**Match**, then check:

| Requirement | Choose |
| --- | --- |
| New Lambda version for 10% of requests, back automatically on errors | Alias, CodeDeploy canary, alarm |
| Containers without extra capacity | Rolling update, maximum 100%, minimum below 100% |
| Test the new container version on its own port before it gets customers | Blue/green with a test listener |
| Turn a feature on for some users without a release | AppConfig feature flag |
| The same template for test and production | Parameters, one stack for each environment |

**Say aloud:** what happens in the first ten minutes after your canary starts? Who decides about the rollback?

## Block 4: Troubleshooting

**Build:** the stack from Day 22, with a dashboard, traces and structured logs.

**Break it:** send a broken request. Find it only with Logs Insights and the trace, without looking at the code.

**Decide the first place to look**, then check:

| Report | Look first at |
| --- | --- |
| "Some requests take five seconds" | A trace of a slow request |
| "Orders are missing" | The dead-letter queue and the age of the oldest message |
| "Since this morning, everything gets 403" | The last change: CloudTrail and the last deployment |
| "The function is never called" | Its permission, its trigger, and `Throttles` |
| "The dashboard is green, but customers complain" | `5XXError` and percentiles instead of averages |

**Say aloud:** what is the difference between an annotation and metadata? Why can `Errors` be zero while customers see errors?

## Block 5: AI security

**Build** a control matrix for one application: a support assistant that answers questions about orders with Amazon Bedrock and may start a refund. Fill in the right column yourself before you compare:

| Risk | Control |
| --- | --- |
| **Access:** anybody can call the model | An IAM role that allows `bedrock:InvokeModel` for one model only |
| **Privacy:** prompts contain personal data | A guardrail that masks it, an interface endpoint, and send only what is necessary |
| **Filtering:** harmful or unsuitable answers | Guardrail with content filters and denied topics |
| **Prompt injection:** "Ignore your rules" | Prompt attack filter, separate untrusted text, few permissions |
| **Agent actions:** a refund without permission | Check the signed-in user in code, a limit, and human approval |
| **Sessions:** one user sees another user's chat | Session isolation, and the session belongs to the verified user |
| **Logs:** the full prompt is stored | Log IDs and results only, or encrypt, restrict access and keep briefly |
| **Traceability:** nobody knows who did what | CloudTrail for API calls, and your own log of each action |

**Break it:** remove one control, and describe an attack in two sentences.

**Say aloud:** why is a system prompt no security control? Who authorises the refund: the model, or your code?

## Exam traps and keywords

- **Trap: choose the topics that you enjoy.** Yesterday's list decides.
- **Trap: only read.** Reading feels like knowing. Close the page and write.
- **Trap: four or five topics.** Three topics done well bring more points than six begun.
- **Trap: a lab without a failure.** The exam asks about systems that don't work.
- **Trap: forget the clean-up.** At this point nobody needs a surprise on the bill.

## Hands-on lab

- [ ] Write your three topics on paper, each as a question.
- [ ] **Topic 1:** recall, compare, lab, 10 questions with `/mock-exam 10` and the topic, then explain it aloud.
- [ ] **Topic 2:** the same steps.
- [ ] **Topic 3:** the same steps.
- [ ] In each lab, cause **one failure** on purpose, and predict the error message first.
- [ ] Update your error log and yesterday's list: repaired or open.
- [ ] Write one comparison sheet by hand: the five pairs that you still mix up. For example SQS and SNS, task role and execution role, reserved and provisioned concurrency.
- [ ] Clean up all labs. Check the CloudFormation stacks, load balancers, NAT gateways and KMS keys in each Region that you used.

## Flashcards

- How many topics do you repair today? :: Three.
- 30 strongly consistent reads per second of 6 KB: how many RCU? :: 60
- 20 writes per second of 1.5 KB: how many WCU? :: 40
- What do cross-account requests need? :: An allow on both sides.
- What does a permissions boundary do? :: It sets the maximum, and gives nothing.
- Which service must a Lambda role's trust policy name? :: `lambda.amazonaws.com`
- Where do you look when messages are missing? :: In the dead-letter queue, and at the age of the oldest message.
- What do you look at first for "since this morning"? :: The last change, in CloudTrail and the deployments.
- Who authorises an agent's action? :: Your code, with the identity of the signed-in user.
- When is a topic repaired? :: 8 of 10 questions right, and a fluent explanation without notes.

## Sources

- [DynamoDB read and write units](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/read-write-operations.html)
- [Policy evaluation logic](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_evaluation-logic.html)
- [Redeploy and roll back with CodeDeploy](https://docs.aws.amazon.com/codedeploy/latest/userguide/deployments-rollback-and-redeploy.html)
- [Logs Insights query syntax](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/CWL_QuerySyntax.html)
- [Amazon Bedrock Guardrails](https://docs.aws.amazon.com/bedrock/latest/userguide/guardrails.html)
