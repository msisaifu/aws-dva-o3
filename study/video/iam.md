# IAM and STS: who can do what

**Sources:** labs/iam.md, gemini/day-01-02.md, manus/day-08.md

## Why was this request denied?

1. Which **identity** is making the request?
2. Which **policies** apply to it?
3. Where does the **temporary access** come from?

### Narration

Your code is perfect, but AWS says access denied. Every developer meets this message, and it's behind a large share of the exam's security questions.
The good news is that AWS follows clear rules, and you only need three questions to work through them.
+ First, which identity is really making the request?
+ Second, which policies apply to it?
+ And third, where does temporary access come from, and how does it cross accounts?

## Users, groups and roles

| Identity | Remember |
| --- | --- |
| **User** | Long-term credentials. Use rarely |
| **Group** | Holds users. Not a principal |
| **Role** | Temporary credentials. Your default |

### Narration

Let's start with identities.
+ A user has a password or access keys that last until someone changes them. That's a risk, so use them only when nothing else will work.
+ A group is just a way to give several users the same permissions. A group can't assume a role, and you can't name one as the principal in a policy.
+ A role is what you want most of the time. Nobody owns it. Someone or something assumes it, and gets credentials that expire.
In the exam, if an answer stores access keys in code or on a server, look for the answer that uses a role.

## A role has two sides

```flow
**Trust policy:** who may assume this role?
STS returns **temporary credentials**
**Permissions policy:** what may the role do?
```

### Narration

A role has two kinds of policy, and mixing them up is a classic mistake.
+ The trust policy says who may assume the role. That might be the Lambda service, or another AWS account.
+ If the caller is trusted, STS hands back temporary credentials. There are three parts: an access key, a secret key and a session token. Leave out the token, and every request fails.
+ The permissions policy says what the role can do once it's assumed.
So if assuming the role fails, look at the trust policy, and check that the caller is allowed to assume it. If the role works but an action is denied, look at the permissions.

## Question 1

**Domain:** Security
**Topic:** Roles

An application on Amazon EC2 reads from an Amazon S3 bucket by using access keys saved in a file on the server. A security review requires the removal of all long-term credentials.

What should the developer do?

- A. Move the access keys into environment variables
- B. Encrypt the file that holds the access keys
- C. Attach a role to the instance and delete the access keys
- D. Add the application's IAM user to a group

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** An instance role supplies temporary credentials that the SDK finds and refreshes automatically. Moving or encrypting the keys still leaves long-term credentials in use. A group changes how permissions are managed, not the type of credentials.

</details>

## Policies that grant, and policies that limit

| Policy | Effect |
| --- | --- |
| **Identity-based** | Grants access to a user or role |
| **Resource-based** | Grants access from the resource's side |
| **Permissions boundary** | Limits a user or role |
| **Service control policy** | Limits a whole account |

### Narration

Now the policies. Sort them into two groups: those that grant access, and those that only limit it.
+ An identity-based policy is attached to a user, group or role, and grants permissions.
+ A resource-based policy is attached to something like a bucket, a queue or a function. It names who is allowed in.
+ A permissions boundary sets the most that a user or role can ever have. It's the answer when developers must create roles, but not exceed a limit.
+ A service control policy does the same job for whole accounts in an organisation.
Remember that boundaries and service control policies never grant anything. If nothing else allows the action, it's still denied.

## How AWS decides

```flow
Any **explicit deny**? Denied
Outside a boundary or other **limit**? Denied
Does a policy **allow** it? Allowed
Otherwise: **denied** by default
```

### Narration

Here is how AWS puts them together.
+ It looks for an explicit deny first. If any policy that applies says deny, it's over. No allow can beat it.
+ Next, it checks the limits. If there's a boundary or a service control policy, it has to permit the action.
+ Then it looks for an allow, from the identity's policy or the resource's policy.
+ And if nothing says allow, the answer is no.
Let's try one. A role's policy allows S3 and DynamoDB. Its boundary allows S3 and SQS. What can the role use? Only S3, because that's the only service in both.

## Crossing accounts

- **Same account:** one side allowing it is enough
- **Different accounts:** **both** sides must allow it
- **Third party?** Add an **external ID**

### Narration

Things change when a request crosses from one account to another.
+ Inside one account, an allow on either side is usually enough. KMS keys are the main exception, because the key's own policy always matters.
+ Across accounts, both sides must agree. The caller's account must allow the request, and so must the account that owns the resource. If one side is missing, it's denied.
The usual design is a role in the other account. You assume it, and while you're using it, you have only that role's permissions.
+ If an outside company needs access to your account, add an external ID to the trust policy. It stops that company from being tricked into using your role for someone else.

## Question 2

**Domain:** Security
**Topic:** Policy evaluation

A role's identity-based policy allows `s3:GetObject` on a bucket in the same account. The bucket policy denies all requests that don't use HTTPS. The role sends a request over HTTP.

What is the result?

- A. Denied, because an explicit deny overrides the allow
- B. Allowed, because the role's own policy allows it
- C. Allowed, because both are in the same account
- D. Denied, because bucket policies replace IAM policies

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The request matches an explicit deny, and that wins over any allow. Being in the same account means that one allow can be enough, but only when nothing denies the request. S3 evaluates the bucket policy together with IAM policies, so it doesn't replace them.

</details>

## Which credentials is my code using?

```flow
Credentials written **in the code**
**Environment variables**
Files in your **AWS folder**
The **container or instance role**
```

### Narration

Sometimes the policy is right, but the identity is wrong. The SDK looks for credentials in several places, and stops at the first ones it finds.
+ For Python, it starts with anything passed in the code.
+ Then it checks environment variables.
+ Then the credentials and config files on your machine.
+ And near the end, the role attached to the container or the instance.
That explains a common puzzle. An application on EC2 ignores its role, because somebody left old keys in an environment variable. The keys are found first.
When you aren't sure, ask STS for the caller identity. It tells you exactly who you are.

## Session limits worth knowing

| Session | Longest time |
| --- | --- |
| Assumed role, by default | **1 hour** |
| Assumed role, if the role allows it | **12 hours** |
| One role assuming another | **1 hour** |

### Narration

A few numbers come up again and again.
+ When you assume a role, the session lasts one hour by default.
+ You can ask for up to twelve hours, but only if the role's own maximum allows it.
+ When one role assumes another, that's called role chaining, and it's limited to one hour, whatever the role's settings say.

## Least privilege in practice

- Name the exact **actions** and **ARNs**
- `ListBucket` uses the **bucket**; `GetObject` uses the **objects**
- Creating a function needs **`iam:PassRole`**
- Test with the **policy simulator** and **Access Analyzer**

### Narration

Least privilege means giving only what's needed. Here's what that looks like day to day.
+ Name the exact actions and the exact resources. Avoid wildcards.
+ Check which resource each action uses. Listing works on the bucket itself. Reading works on the objects inside it. Swap them, and both are denied.
+ To give a role to a service, such as a new Lambda function, you need permission to pass that role. Limit it to the roles you really use.
+ Then test. The policy simulator shows whether an action would be allowed, and Access Analyzer finds mistakes and statements that are too broad.

## Question 3

**Domain:** Security
**Topic:** Cross-account access

A Lambda function in account A must read a DynamoDB table in account B. The team wants to use a role in account B.

Which steps are needed? (Select TWO.)

- A. Create access keys in account B and store them in the function
- B. Create a role in account B that trusts the function's role
- C. Add a permissions boundary to the table in account B
- D. Allow the function's role to call `sts:AssumeRole` on the new role
- E. Move the function to the same Region as the root user

<details>
<summary>Answer</summary>

**Answer:** B, D

**Explanation:** Account B's role must trust the caller, and the caller must be allowed to assume it. The function then uses the temporary credentials that it receives. Access keys are long-term credentials. A boundary applies to users and roles, not tables, and grants nothing. The root user has no Region.

</details>

## Recap

- **Identity:** use roles, and check who you really are
- **Policies:** explicit deny, then limits, then allow
- **Across accounts:** both sides must say yes

### Narration

Let's return to our three questions.
+ Which identity is it? Use roles wherever you can, and check the caller identity when something looks odd.
+ Which policies apply? An explicit deny always wins. Then come the limits. Then you need an allow.
+ And for access across accounts, both sides must say yes.
For practice, open the IAM lab in your study guide. Assume a role from the command line, and read the error you get when you try something it can't do. The message tells you more than you might expect.
