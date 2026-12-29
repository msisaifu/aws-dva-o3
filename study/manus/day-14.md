# Day 14: Week 2 security review

**Domain:** Security (26%)

No new services today. You will find your weak spots with 50 questions, rebuild one lab without notes, and finish with a one-page sheet that tells the week's controls apart.

## Objectives

- [ ] Complete 50 security questions and score at least 70%
- [ ] Write down why each miss was wrong
- [ ] Rebuild one security lab from memory
- [ ] Explain five kinds of access control on one page
- [ ] Find the least-privilege answer in under a minute

## Plan for the day

```flow
**50 questions** in one sitting, without notes
**Sort every miss** by topic and by reason
**Repeat** the two weakest topics with the recall sheet below
**Rebuild** one lab from memory
**Write** the comparison sheet by hand, then check it
```

### Sort your misses

The reason matters more than the topic, because it tells you what to do next.

| Reason | Example | What to do |
| --- | --- | --- |
| Didn't know the fact | The waiting period for deleting a KMS key | Make a flashcard |
| Mixed up two services | User pool and identity pool | Write one sentence for each, side by side |
| Missed a word | LEAST effort, MOST secure, cross-account | Mark the key words before you read the options |
| Two answers seemed right | Both work, one gives too much access | Name the requirement that the other one fails |

## One-page comparison sheet

| | IAM role with its policies | Resource-based policy | KMS key policy | Security group | AWS WAF |
| --- | --- | --- | --- | --- | --- |
| Attached to | An identity: function, task, user | A resource: bucket, queue, function, secret | One KMS key | A network interface | CloudFront, API Gateway REST API, load balancer |
| Question it answers | What may **this caller** do? | Who may use **this resource**? | Who may use **this key**? | Which **network traffic** may enter or leave? | Does this **web request** look harmful? |
| Contains `Principal` | No, except in the trust policy | Yes | Yes | No | No |
| Can it deny? | Yes | Yes | Yes | No, only allow | Yes, it blocks or counts |
| Cross-account | Both sides must allow | Names the other account | Names the other account, and that account needs an IAM policy too | No | No |
| Failure looks like | `AccessDenied` | `AccessDenied` | `AccessDenied` with a `kms:` action | Timeout | 403 |

### How AWS decides

```flow
Is there an explicit **Deny** anywhere?
Yes: denied | No: keep going
Do the outer limits (**SCP**, **permissions boundary**, **session policy**) allow it?
No: denied | Yes: keep going
Does an **identity-based** or **resource-based** policy allow it?
Yes: allowed | No: denied by default
```

In one account, one of the two policies is normally enough. Across accounts, **both** must allow. A KMS key needs its key policy in every case.

## Week 2 in short

### Identity

| Need | Choose |
| --- | --- |
| Sign users up and in | Cognito **user pool**, which issues tokens |
| Give app users temporary AWS credentials | Cognito **identity pool** |
| Protect an API with a user pool's tokens | Cognito authoriser (REST API) or JWT authoriser |
| Check access with your own logic | Lambda authoriser |
| Work in another account | `sts:AssumeRole`, with an external ID for a third party |

### Data

| Need | Choose |
| --- | --- |
| Control, audit or share a key | Customer managed key |
| Encrypt a large file | `GenerateDataKey` and envelope encryption |
| Rotate a password | Secrets Manager |
| Store plain settings | Parameter Store |
| Give one file for a short time | S3 presigned URL |
| Give many files through a CDN | CloudFront signed cookies |

### Network and AI

| Need | Choose |
| --- | --- |
| Reach S3 or DynamoDB privately | Gateway endpoint |
| Reach another AWS service privately | Interface endpoint |
| Reach the internet from a private subnet | NAT gateway |
| Mask personal data before a model sees it | Bedrock guardrail |
| Stop an agent's sensitive action | Human approval, outside the model |

## Exam traps and keywords

Cover the right column and test yourself.

| If you see | Think |
| --- | --- |
| "Presigned URL stops working early" | The credentials that signed it expired |
| "`GetObject` denied, but the S3 policy is right" | `kms:Decrypt` |
| "403 from API Gateway" | Authoriser, WAF, resource policy or API key |
| "401 from API Gateway" | Missing or invalid token |
| "Role can't be assumed" | The trust policy |
| "Role can create roles, but only limited ones" | Permissions boundary |
| "Third party needs access to your account" | Role with an external ID |
| "Who deleted it?" | CloudTrail |
| "Function times out after joining the VPC" | Missing route or endpoint |

- **Trap: the option with more access also works.** Usually it does. It is still the wrong answer when the question asks for least privilege.
- **Trap: access keys for an application on AWS.** Use a role, always.
- **Trap: a permissions boundary gives access.** It only limits.
- **Trap: an ID token for authorisation.** The ID token says who the user is. Send the access token to APIs that check scopes.

## Hands-on lab

Choose **one** lab, close your notes, and set a timer for 60 minutes.

- [ ] Option 1: a Lambda function that reads one secret, encrypted with your own KMS key (Day 10).
- [ ] Option 2: an API with a Cognito user pool and a protected route (Day 9).
- [ ] Option 3: a role for another account with an external ID, and a permissions boundary (Day 8).
- [ ] Before each step, say which policy you expect to need, and on which side.
- [ ] Break it twice: remove one IAM permission, then one trust or key policy statement. Predict each error message first.
- [ ] Compare with your notes. Write down every step that you had to look up.
- [ ] Clean up everything, including the key's scheduled deletion.

### Finish

- [ ] Run `/mock-exam 50 security` in Claude Code, and add every miss to your error log.
- [ ] Write the comparison sheet by hand, without looking. Then check it against the one above.
- [ ] Below 70%? Repeat your two weakest topics tomorrow, before Day 15.

## Flashcards

- What wins when one policy allows and another denies? :: The explicit deny.
- What does a trust policy say? :: Who may assume the role.
- What do cross-account requests need? :: An allow on both sides.
- What does a permissions boundary do? :: It sets the maximum. It never gives access.
- Which Cognito pool gives AWS credentials? :: The identity pool.
- Which token do you send to an API that checks scopes? :: The access token.
- Which key type can you share with another account? :: A customer managed key.
- Why might a presigned URL expire early? :: The temporary credentials that signed it expired.
- Can a security group deny traffic? :: No. A network ACL can.
- What does AWS WAF inspect? :: Web requests, such as their address, headers, path and body.
- Which log shows who called an AWS API? :: CloudTrail.
- How do you tell a network problem from a permission problem? :: A network problem is usually a timeout, and a permission problem is `AccessDenied`.

## Sources

- [Policy evaluation logic](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_evaluation-logic.html)
- [Exam guide: security domain](https://docs.aws.amazon.com/aws-certification/latest/developer-associate-03/developer-associate-03-domain2.html)
- [KMS key policies](https://docs.aws.amazon.com/kms/latest/developerguide/key-policies.html)
- [AWS WAF](https://docs.aws.amazon.com/waf/latest/developerguide/what-is-aws-waf.html)
- [S3 presigned URLs](https://docs.aws.amazon.com/AmazonS3/latest/userguide/using-presigned-url.html)
- [CloudFront signed URLs or cookies](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/private-content-choosing-signed-urls-cookies.html)
