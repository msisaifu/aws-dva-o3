# Day 8: IAM for developers

**Domain:** Security (26%)

IAM decides who can do what, on which resource. Security is a quarter of the exam, and many questions come down to one skill: working out why a request was allowed or denied.

## Objectives

- [ ] Explain users, groups, roles and both kinds of role policy
- [ ] Work out the result of any combination of policies
- [ ] Set up cross-account access with a role
- [ ] Say which role Lambda, ECS and a CI/CD pipeline each use
- [ ] Replace broad permissions with least privilege

## Core concepts

### Identities

| Identity | What it is | Use it for |
| --- | --- | --- |
| Root user | The account owner, with full access | Almost nothing. Protect it with MFA. |
| User | A person or program with long-term credentials | Rare cases that can't use a role |
| Group | A set of users that share policies | Managing users. A group can't be a principal in a policy. |
| Role | Permissions that are assumed for a limited time | Applications, AWS services, other accounts and signed-in staff |

> If an answer stores access keys in code, on an EC2 instance or in a repository, look for the one that uses a **role**.

### A role has two sides

```flow
**Trust policy:** who may assume this role?
AWS STS returns **temporary credentials**
**Permissions policy:** what may the role do?
```

This trust policy lets Lambda assume a role:

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": { "Service": "lambda.amazonaws.com" },
    "Action": "sts:AssumeRole"
  }]
}
```

This permissions policy allows two actions on one table:

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Action": ["dynamodb:PutItem", "dynamodb:Query"],
    "Resource": "arn:aws:dynamodb:ap-southeast-2:111122223333:table/dva-notes"
  }]
}
```

### Policy types

| Policy | Attached to | Grants access? |
| --- | --- | --- |
| Identity-based | A user, group or role | Yes |
| Resource-based | A resource, such as a bucket, queue, key or function. It names a **principal**. | Yes |
| Permissions boundary | A user or role | No. It sets the most that identity-based policies can allow. |
| Session policy | One role session | No. It narrows that session. |
| Service control policy (SCP) | An AWS Organizations account or unit | No. It sets the most that the account can allow. |

### How AWS decides

```flow
Is there an **explicit deny** in any policy that applies?
Yes: **denied** | No: keep going
Do an SCP, boundary or session policy, if present, all permit it?
No: **denied** | Yes: keep going
Does an identity-based or resource-based policy **allow** it?
Yes: **allowed** | No: **denied** (implicit deny)
```

This is a simplified version. In the same account, some resource-based policies can grant access directly to a role session, whatever the boundary says. For the exam, remember three rules:

- An **explicit deny always wins**.
- Everything is denied unless something allows it.
- With a boundary, the result is the **overlap** of the boundary and the identity-based policy.

**Worked example:** a role's policy allows S3 and DynamoDB. Its boundary allows S3 and SQS. The role can use **S3 only**. DynamoDB is outside the boundary, and nothing grants SQS.

### Same account or cross-account?

| | Same account | Different accounts |
| --- | --- | --- |
| What must allow it | An identity-based **or** resource-based policy | **Both** sides |
| Exceptions | KMS keys and role trust policies always have a say | None |

**Cross-account access with a role:**

```flow
Account B creates a role that trusts account A
Account A lets its user or role call `sts:AssumeRole` on that role
The caller receives temporary credentials
The caller works in account B with **only** the role's permissions
```

While using the role, the caller gives up its original permissions. If it must read from one account and write to another in the same request, a resource-based policy can be simpler.

For access by an outside company, add an **external ID** to the trust policy. It prevents the confused deputy problem, where a third party is tricked into using your role for someone else.

### STS facts

| Fact | Value |
| --- | --- |
| `AssumeRole` session | 1 hour by default, from 15 minutes up to the role's maximum |
| Role's maximum session | 1 hour by default, and can be set up to 12 hours |
| Role chaining (a role assumes another role) | 1 hour at most |
| Check who you are | `aws sts get-caller-identity`, which needs no permissions |
| Temporary credentials | Access key, secret key **and session token** |

### Roles for compute and pipelines

| Workload | Role | Trusted principal |
| --- | --- | --- |
| Lambda | Execution role | `lambda.amazonaws.com` |
| ECS application code | Task role | `ecs-tasks.amazonaws.com` |
| ECS setup work | Task execution role | `ecs-tasks.amazonaws.com` |
| EC2 | Role in an instance profile | `ec2.amazonaws.com` |
| CodeBuild | Service role | `codebuild.amazonaws.com` |
| GitHub Actions and similar | Role assumed with OpenID Connect (OIDC) | The OIDC provider, limited to your repository |

Creating a function also needs **`iam:PassRole`** on its role. This stops people from giving a service more power than they have themselves.

### Writing least-privilege policies

- Name the actions and the ARNs. Avoid `"Action": "*"` and `"Resource": "*"`.
- Add **conditions**, such as `aws:SourceArn` for service access, or `aws:PrincipalOrgID` for your organisation.
- Check which resource an action uses. `s3:ListBucket` needs the **bucket** ARN. `s3:GetObject` needs the **object** ARN, ending in `/*`.
- A **policy variable** gives each user their own space, such as `home/${aws:username}/*`.

| Tool | What it does |
| --- | --- |
| IAM policy simulator | Shows whether a policy would allow an action, without making a real request |
| Access Analyzer policy validation | Finds errors, warnings and overly broad statements |
| Access Analyzer policy generation | Drafts a policy from past activity in CloudTrail |
| Last accessed information | Shows which permissions haven't been used |

## Exam traps and keywords

| If you see | Think |
| --- | --- |
| "Application on EC2 needs AWS access" | Instance role, never access keys |
| "Third-party company needs access" | Cross-account role with an external ID |
| "Developers can create roles but not exceed a limit" | Permissions boundary |
| "Not authorized to perform `iam:PassRole`" | Allow the caller to pass that role |
| "Allowed in the policy but still denied" | Explicit deny, SCP, boundary or key policy |
| "Which identity is this CLI using?" | `aws sts get-caller-identity` |

- **Trap: a boundary or SCP grants access.** They only set limits.
- **Trap: a trust policy lists what the role can do.** It lists who can assume it.
- **Trap: an allow in the caller's account is enough for cross-account access.** The other account must allow it too.
- **Trap: a more specific allow beats a general deny.** Any explicit deny wins.

## Hands-on lab

Use the Day 7 project if you kept it. If you didn't, any function with a role will do. IAM and STS have no charge.

- [ ] List the policies on your Week 1 roles. Note each `*` in an action or resource.
- [ ] Replace them with the exact actions and ARNs from the Day 7 permissions table. Test the application again.
- [ ] Run `aws accessanalyzer validate-policy --policy-type IDENTITY_POLICY --policy-document file://policy.json` and fix what it reports.
- [ ] Simulate one allowed and one denied action, replacing the ARN with your own:

```bash
aws iam simulate-principal-policy \
  --policy-source-arn arn:aws:iam::111122223333:role/dva-notes-role \
  --action-names dynamodb:PutItem dynamodb:DeleteTable \
  --resource-arns arn:aws:dynamodb:ap-southeast-2:111122223333:table/dva-notes \
  --query "EvaluationResults[].[EvalActionName,EvalDecision]" --output table
```

- [ ] Create a role called `dva-reader`. It should trust your own CLI identity and allow only `dynamodb:Query` on the table.
- [ ] Run `aws sts get-caller-identity`. Assume the role, then run it again and compare the ARNs:

```bash
aws configure set role_arn arn:aws:iam::111122223333:role/dva-reader --profile dva-reader
aws configure set source_profile default --profile dva-reader
aws sts get-caller-identity --profile dva-reader
```

- [ ] With `--profile dva-reader`, run a query, then try to delete an item. Read the error message: it names the action, the resource and the missing policy type.
- [ ] Clean up: delete the `dva-reader` role and its profile from `~/.aws/config`.

## Flashcards

- What always wins in policy evaluation? :: An explicit deny.
- What does a trust policy control? :: Who can assume the role.
- What does a permissions boundary do? :: It sets the most that identity-based policies can allow. It grants nothing.
- What is needed for cross-account access? :: An allow in both accounts.
- What does an external ID prevent? :: The confused deputy problem with third-party access.
- How long can a session last with role chaining? :: One hour at most.
- Which permission lets you give a role to a service? :: `iam:PassRole`.
- What are the three parts of temporary credentials? :: Access key ID, secret access key and session token.
- Which ARN does `s3:ListBucket` use? :: The bucket's ARN, without `/*`.
- How should GitHub Actions get AWS access? :: Assume a role through OIDC, with no stored keys.
- Does the policy simulator make real requests? :: No. Test in the live environment as well.

## Sources

- [IAM policy evaluation logic](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_evaluation-logic.html)
- [Cross-account policy evaluation](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_evaluation-logic-cross-account.html)
- [Permissions boundaries](https://docs.aws.amazon.com/IAM/latest/UserGuide/access_policies_boundaries.html)
- [Ways to assume a role](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_manage-assume.html)
- [AssumeRole API](https://docs.aws.amazon.com/STS/latest/APIReference/API_AssumeRole.html)
- [Passing a role to a service](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_use_passrole.html)
- [IAM policy simulator](https://docs.aws.amazon.com/IAM/latest/UserGuide/access_policies_testing-policies.html)
- [Access Analyzer policy validation](https://docs.aws.amazon.com/IAM/latest/UserGuide/access-analyzer-policy-validation.html)

## Question 1

**Domain:** Security
**Topic:** Permissions boundaries

A role has an identity-based policy that allows all Amazon S3 and Amazon SQS actions. Its permissions boundary allows all Amazon S3 and Amazon DynamoDB actions. No other policies apply.

Which services can the role use?

- A. Amazon S3, Amazon SQS and Amazon DynamoDB
- B. Amazon S3 and Amazon SQS
- C. Amazon S3 only
- D. Amazon S3 and Amazon DynamoDB

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The result is the overlap of the identity-based policy and the boundary, which is S3. The policy allows SQS, but the boundary doesn't. The boundary includes DynamoDB, but a boundary doesn't grant access and no policy allows it.

</details>

## Question 2

**Domain:** Security
**Topic:** Cross-account access

An application in account A must read objects from a bucket in account B. Account A's role already allows `s3:GetObject` on the bucket, but requests are denied.

What should be done?

- A. Add a statement to the bucket policy in account B that allows account A's role
- B. Add a permissions boundary for S3 to the role in account A
- C. Attach a second identity-based policy with the same permission in account A
- D. Copy the role's trust policy to the bucket in account B

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Cross-account access needs an allow on both sides, and account B hasn't granted it yet. A boundary only limits permissions. A second policy in account A repeats what is already allowed. A trust policy belongs to a role and controls who can assume it, so it doesn't work on a bucket.

</details>

## Question 3

**Domain:** Security
**Topic:** iam:PassRole

A developer can create Lambda functions, but creating one with an existing execution role fails with an error that mentions `iam:PassRole`.

What is the MOST secure fix?

- A. Give the developer full access to IAM
- B. Add the developer to the role's trust policy
- C. Create the function with the developer's access keys in its environment
- D. Allow the developer `iam:PassRole` on that role's ARN only

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Passing a role to a service needs `iam:PassRole`, and limiting it to one ARN keeps to least privilege. Full IAM access would allow far more than is needed. The trust policy controls who can assume the role, and Lambda is the one that assumes it. Access keys in a function are long-term credentials that can leak.

</details>

## Question 4

**Domain:** Security
**Topic:** CI/CD credentials

A GitHub Actions workflow deploys to AWS by using an IAM user's access keys, which are stored as repository secrets. The security team wants to remove all long-term credentials.

Which solution should the developer use?

- A. Rotate the access keys every day with a scheduled job
- B. Configure an OIDC identity provider and a role that trusts the repository
- C. Move the access keys to an encrypted file in the repository
- D. Use the root user's access keys with MFA turned on

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** With OIDC, each workflow run exchanges its token for temporary credentials, so no AWS keys are stored. The trust policy should limit access to the right repository and branch. Rotated keys and encrypted keys are still long-term credentials. Root user keys should never be used for automation.

</details>

## Question 5

**Domain:** Security
**Topic:** S3 permissions

A role must list the contents of the bucket `amzn-s3-demo-bucket` and download any object in it.

Which resources should the policy name for `s3:ListBucket` and `s3:GetObject`? (Select TWO.)

- A. For `s3:ListBucket`, `arn:aws:s3:::amzn-s3-demo-bucket/*`
- B. For `s3:ListBucket`, `arn:aws:s3:::amzn-s3-demo-bucket`
- C. For `s3:GetObject`, `arn:aws:s3:::amzn-s3-demo-bucket`
- D. For `s3:GetObject`, `arn:aws:s3:::*`
- E. For `s3:GetObject`, `arn:aws:s3:::amzn-s3-demo-bucket/*`

<details>
<summary>Answer</summary>

**Answer:** B, E

**Explanation:** Listing is an action on the bucket, so it uses the bucket's ARN. Reading is an action on objects, so it uses the ARN with `/*`. Swapping the two leaves both actions denied. A wildcard for every bucket would allow the download but breaks least privilege.

</details>
