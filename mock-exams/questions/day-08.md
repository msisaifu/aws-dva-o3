# Day 8: IAM for developers

## Question 1

**Domain:** Security
**Topic:** Calls without permissions
**Day:** 8

A developer creates a role that has a trust policy but no permissions policies yet. The developer assumes the role in the AWS CLI and wants to confirm that the temporary credentials work. No policy anywhere denies any action.

Which command succeeds with these credentials?

- A. `aws sts get-caller-identity`
- B. `aws iam list-roles`
- C. `aws s3 ls`
- D. `aws iam list-attached-role-policies`

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** `GetCallerIdentity` needs no permissions, so it works with any valid credentials and returns the ARN of the assumed role. The other commands list roles, buckets and attached policies. Each of these needs an allow in a policy, and without one the request is implicitly denied, even when the role asks about itself.

</details>

## Question 2

**Domain:** Development with AWS Services
**Topic:** Lambda context
**Day:** 3

A Lambda function works through a list of files. It must stop cleanly and save its position when less than 10 seconds of its timeout remain. The timeout setting differs between environments.

What should the code use?

- A. A fixed timer that starts at the top of the handler
- B. The `aws_request_id` value of the context object
- C. The `get_remaining_time_in_millis()` method of the context object
- D. The start time that Lambda places in the event

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The context object describes the current invocation, including the time left before the timeout, so the same code works with any setting. A fixed timer has to be changed whenever the timeout is. The request ID identifies the invocation and says nothing about time. Lambda doesn't add a start time to the event, whose content comes from the caller.

</details>

## Question 3

**Domain:** Security
**Topic:** Limiting a listing to a prefix
**Day:** 8

A role may see only the object names that start with `reports/` in a bucket. It has this statement, and at the moment it can list every name in the bucket:

```json
{
  "Effect": "Allow",
  "Action": "s3:ListBucket",
  "Resource": "arn:aws:s3:::amzn-s3-demo-bucket"
}
```

What should the developer change?

- A. Change the resource to `arn:aws:s3:::amzn-s3-demo-bucket/reports/*`
- B. Add a `StringLike` condition that limits `s3:prefix` to `reports/*`
- C. Change the action to `s3:ListObjectsV2` with the same resource
- D. Add a statement that denies `s3:GetObject` outside `reports/`

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Listing is an action on the bucket, so the resource stays the bucket's ARN, and the condition key `s3:prefix` limits which names may be requested. With an object ARN as the resource, the statement no longer matches the listing, and every listing is denied. IAM has no action called `s3:ListObjectsV2`. Denying `s3:GetObject` stops downloads, but the names stay visible.

</details>

## Question 4

**Domain:** Security
**Topic:** Policy conditions
**Day:** 8

A company has 60 accounts in AWS Organizations and adds new ones every month. Roles in all of these accounts already have permission to read a shared bucket. The bucket policy must allow only the company's accounts.

Which bucket policy has the LEAST operational overhead?

- A. One that lists the ID of each account as a principal
- B. One that lists the public IP ranges of all of the offices
- C. One that has a statement for each role that needs the objects
- D. One that has an `aws:PrincipalOrgID` condition

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** The condition checks that the caller belongs to the organisation, so new accounts are covered without changing the policy. Lists of accounts or roles must be edited each time one is added. IP ranges describe a network and not an account, so they could allow outsiders on that network and block workloads that run in AWS.

</details>

## Question 5

**Domain:** Security
**Topic:** Third-party access
**Day:** 8

A monitoring vendor assumes a role in each of its customers' accounts. A company creates such a role, and wants to be sure that another customer of the vendor can't trick the vendor into using the company's role.

What should the company do?

- A. Give the vendor an IAM user, and rotate its access keys each week
- B. Require an external ID, unique to the company, in the role's trust policy
- C. Attach a permissions boundary to the role in the company's account
- D. Set the role's maximum session duration to the shortest value

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The vendor sends the external ID that belongs to the customer it is working for, so a request made on behalf of someone else doesn't match and is denied. This prevents the confused deputy problem. An IAM user gives the vendor long-term credentials and doesn't solve it. A boundary limits what the role can do, and a short session limits for how long, but neither checks for whom the vendor is acting.

</details>

## Question 6

**Domain:** Development with AWS Services
**Topic:** SDK credentials
**Day:** 2

This code works on a developer's laptop. In a Lambda function with a suitable execution role, it fails with `ProfileNotFound`:

```python
session = boto3.Session(profile_name="dev")
s3 = session.client("s3")
```

What should the developer do?

- A. Add the laptop's credentials file to the deployment package
- B. Set the environment variable `AWS_PROFILE` to `dev` on the function
- C. Create a layer that contains the `dev` profile and its access keys
- D. Remove the profile name, so that the SDK uses its default provider chain

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Without a fixed profile, the SDK uses its default provider chain, which finds the developer's profile settings on the laptop and the execution role's temporary credentials in Lambda. Packaging a credentials file, or placing keys in a layer, puts long-term credentials in the function. The variable would still point to a profile that doesn't exist there.

</details>

## Question 7

**Domain:** Security
**Topic:** Service control policies
**Day:** 8

A role with the `AdministratorAccess` policy gets this error in a development account:

```text
User: arn:aws:sts::111122223333:assumed-role/Admin/dev is not authorized
to perform: ec2:RunInstances with an explicit deny in a service control policy
```

What is needed to make this call succeed?

- A. An inline policy on the role that allows `ec2:RunInstances`
- B. A permissions boundary on the role that allows `ec2:RunInstances`
- C. A change to the service control policy in AWS Organizations
- D. A new session of the same role with a longer duration

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** An explicit deny always wins, so the only fix is to change or remove the deny in the service control policy, which is managed in AWS Organizations. The role already allows every action, and another allow can't override a deny. A boundary sets a limit and never grants access. A new session is subject to the same policies.

</details>

## Question 8

**Domain:** Security
**Topic:** ECS roles
**Day:** 8

An ECS task on AWS Fargate stops before its container starts:

```text
ResourceInitializationError: unable to pull secrets or registry auth:
AccessDeniedException: not authorized to perform: ecr:GetAuthorizationToken
```

Which role is missing the permission?

- A. The task execution role
- B. The task role
- C. The instance profile role of the cluster
- D. The role of the developer who created the task definition

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The task execution role covers the setup work, such as signing in to Amazon ECR and pulling the image, and that is the step that failed. The task role is used by the application's code after the container starts. A Fargate task has no EC2 instances, so there is no instance profile to use. The developer's identity isn't used when the task starts.

</details>

## Question 9

**Domain:** Security
**Topic:** Roles for Amazon EC2
**Day:** 8

A developer uses the AWS CLI to create a role that trusts `ec2.amazonaws.com`, and attaches a permissions policy to it. The developer then finds that the role can't be selected for an EC2 instance.

What is missing?

- A. A resource-based policy on the EC2 instance that names the role
- B. Access keys for the role in the instance's environment variables
- C. An external ID in the role's trust policy for the instance
- D. An instance profile that contains the role and can be attached

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Amazon EC2 receives a role through an instance profile. The console creates one automatically, but with the CLI it is a separate step. EC2 instances don't have resource-based policies. Roles have no long-term access keys, and the instance gets temporary credentials by itself. An external ID is for third parties that assume a role.

</details>

## Question 10

**Domain:** Troubleshooting and Optimization
**Topic:** DynamoDB index projection
**Day:** 5

A page queries a GSI by `status` and shows each order's `title`. The index has the `KEYS_ONLY` projection, so the application runs a `GetItem` call for every result. Each item also holds a 50 KB `history` attribute that the page doesn't use.

Which change removes the extra reads at the LOWEST storage cost?

- A. A new GSI that uses the `ALL` projection
- B. A new GSI that uses `INCLUDE` with `title`
- C. Strongly consistent reads on the current GSI
- D. A filter expression on `title` in the current query

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Including only the title gives the query what it needs without copying the large attribute. Projecting everything also removes the extra reads, but stores 50 KB more for each item. A GSI doesn't support strongly consistent reads, and consistency doesn't add attributes. A filter can only use attributes that are in the index, and it removes results without adding data to them.

</details>

## Question 11

**Domain:** Security
**Topic:** Least-privilege tools
**Day:** 8

An application has run for three months with a role that has `PowerUserAccess`. The team wants to replace this with a policy that contains only the actions the application has used. They want to write as little as possible by hand.

What should the team use?

- A. The IAM policy simulator, with the current policy as input
- B. An IAM credential report for the account
- C. IAM Access Analyzer policy generation, with the role's CloudTrail activity
- D. IAM Access Analyzer policy validation, with the current policy as input

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Policy generation reads the role's past activity in AWS CloudTrail and drafts a policy from it. The simulator shows whether a policy allows an action, but doesn't know what the application has used. A credential report lists IAM users and the state of their passwords and keys. Validation checks a policy for errors and broad statements, but doesn't produce a new one from activity.

</details>

## Question 12

**Domain:** Troubleshooting and Optimization
**Topic:** Lambda concurrency
**Day:** 3

Calls to one Lambda function return 429 errors. A developer collects these figures:

```text
Account concurrency limit:        1000
Account concurrent executions:      60
Function reserved concurrency:        5
Function concurrent executions:       5
```

What should the developer do?

- A. Raise or remove the function's reserved concurrency
- B. Request a higher concurrency limit for the account
- C. Raise the function's timeout above its longest run
- D. Give the function's role permission to scale

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Reserved concurrency is also a cap, and the function is using all 5 of its reserved executions, so further requests are throttled. The account uses only 60 of 1,000, so a higher account limit changes nothing. A longer timeout would let runs hold their place for longer. Lambda scales functions by itself, and no permission controls that.

</details>

## Question 13

**Domain:** Testing and Deployment
**Topic:** Testing policies
**Day:** 8

Before a release, a developer wants to know whether a role would be allowed to call `dynamodb:DeleteTable` on the production table. The check must not send a request to DynamoDB.

What should the developer use?

- A. `aws sts get-caller-identity` with the role's profile
- B. The IAM policy simulator with the role as the source
- C. `aws dynamodb delete-table` with the role's profile, then a restore
- D. The role's last accessed information for Amazon DynamoDB

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The simulator evaluates the role's policies for an action and a resource, and makes no real request. The STS command shows which identity is in use, not what it may do. Running the command for real would delete the table if it is allowed. Last accessed information shows what has been used, so a permission that is allowed but unused wouldn't be answered clearly.

</details>

## Question 14

**Domain:** Security
**Topic:** STS sessions
**Day:** 8

A script uses an IAM user's credentials to assume a role that has default settings. It needs the role's credentials for 3 hours:

```bash
aws sts assume-role --role-arn arn:aws:iam::111122223333:role/Export \
  --role-session-name export --duration-seconds 10800
```

The call fails because the requested duration exceeds the maximum set for the role. What should the developer do?

- A. Add `sts:AssumeRole` to the role's permissions policy
- B. Attach a session policy that allows a duration of 3 hours
- C. Request 900 seconds, which STS extends while the script runs
- D. Raise the maximum session duration in the settings of the role

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** A role allows sessions of 1 hour at most until its maximum session duration is raised, which can go up to 12 hours. The error is about the duration, so the permission to assume the role isn't the problem. A session policy narrows permissions and has no effect on time. STS never extends a session, so credentials for 900 seconds expire after 15 minutes.

</details>

## Question 15

**Domain:** Security
**Topic:** Session policies
**Day:** 8

A role's identity-based policy allows `s3:GetObject` and `s3:PutObject` on a bucket. An application assumes the role and passes a session policy that allows `s3:GetObject` and `s3:DeleteObject` on the same bucket. No other policies apply.

What can the application do with this session?

- A. Get objects only
- B. Get and put objects
- C. Get and delete objects
- D. Get, put and delete objects

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** A session policy narrows a session, so the result is the overlap of the two policies, which is reading. Putting objects is allowed by the role but missing from the session policy. Deleting is in the session policy, but the role doesn't allow it, and a session policy can't grant anything new.

</details>

## Question 16

**Domain:** Development with AWS Services
**Topic:** SQS FIFO queues
**Day:** 6

A producer sends price changes to a FIFO queue and uses the product ID as the `MessageDeduplicationId`. When a product's price changes twice within two minutes, the second `SendMessage` call succeeds, but consumers never receive that message.

What should the developer change?

- A. Use the product ID as the `MessageGroupId` as well
- B. Increase the queue's message retention period to 14 days
- C. Use a different deduplication ID for each price change
- D. Set the queue's visibility timeout to less than two minutes

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Within a 5-minute window, a FIFO queue accepts a message with a repeated deduplication ID but doesn't deliver it. An ID that is unique to each change, such as a change number, makes the messages distinct. The message group controls order and not deduplication. The message was never queued, so neither its retention nor the visibility timeout matters.

</details>

## Question 17

**Domain:** Security
**Topic:** Service access conditions
**Day:** 8

A Lambda function has this resource-based policy, so that one bucket can invoke it:

```json
{
  "Effect": "Allow",
  "Principal": { "Service": "s3.amazonaws.com" },
  "Action": "lambda:InvokeFunction",
  "Resource": "arn:aws:lambda:ap-southeast-2:111122223333:function:resize"
}
```

A security review says that buckets in other accounts could also cause S3 to invoke the function. What should the developer add?

- A. A permissions boundary on the function's execution role
- B. `aws:SourceArn` and `aws:SourceAccount` conditions for the bucket
- C. A second statement that denies the action to all principals
- D. The bucket's ARN in the `Resource` element of the statement

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The statement trusts the whole S3 service, so `aws:SourceArn` and `aws:SourceAccount` conditions are needed to limit it to one bucket in one account. The execution role controls what the function does, not who invokes it. A deny for everyone would also block the right bucket, because an explicit deny always wins. The resource of this policy is the function, so a bucket ARN doesn't belong there.

</details>

## Question 18

**Domain:** Security
**Topic:** Permissions boundaries
**Day:** 8

A role's identity-based policy and its permissions boundary both allow only Amazon S3 and Amazon DynamoDB. The role's application must now send messages to an SQS queue in the same account. The queue has no access policy.

Which changes are needed? (Select TWO.)

- A. Allow `sqs:SendMessage` in the role's identity-based policy
- B. Allow `sqs:SendMessage` in the role's trust policy
- C. Remove Amazon DynamoDB from the permissions boundary
- D. Allow `sqs:SendMessage` in the permissions boundary
- E. Add an explicit deny for every other SQS action

<details>
<summary>Answer</summary>

**Answer:** A, D

**Explanation:** An action must be inside the boundary and also be granted by a policy, so it has to be added in both places. The boundary alone grants nothing, and the identity-based policy alone can't go past the boundary. A trust policy controls who can assume the role. Removing DynamoDB would break existing access. Other SQS actions are already denied, because nothing allows them.

</details>

## Question 19

**Domain:** Troubleshooting and Optimization
**Topic:** API keys
**Day:** 4

A method on a REST API requires an API key. A developer creates and enables a key, and sends it in the `x-api-key` header, but the response is 403 with the message "Forbidden". The API is deployed, and calls worked before the key was required.

What is the MOST likely cause?

- A. The client must also sign each request with SigV4
- B. The key must be sent as a query string parameter
- C. The key must be stored in the Lambda function's environment
- D. The key isn't in a usage plan for this stage

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** API Gateway accepts a key only if it belongs to a usage plan that is linked to the API's stage. Signing is needed for IAM authorisation, which this method doesn't mention. The `x-api-key` header is the normal place for the key. API Gateway checks the key before it calls the function, so the function doesn't need to know it.

</details>

## Question 20

**Domain:** Security
**Topic:** OIDC for pipelines
**Day:** 8

A GitHub Actions workflow assumes a deployment role through OIDC. The role's trust policy contains this condition:

```json
"StringLike": {
  "token.actions.githubusercontent.com:sub": "repo:example-org/*"
}
```

Only the `main` branch of the `shop` repository may deploy. What should the developer do?

- A. Add a permissions boundary that names the `shop` repository
- B. Store the role's access keys as secrets of the `shop` repository
- C. Change the value to `repo:example-org/shop:ref:refs/heads/main`
- D. Change the key in the condition from `sub` to `aud`, and keep the value

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The subject claim identifies the repository and branch of the workflow, and the current wildcard accepts every repository in the organisation. A boundary limits what the role can do, not which workflow can assume it. Roles have no long-term access keys, and stored keys are what OIDC avoids. The audience claim names the intended recipient of the token, such as AWS STS, so it can't tell repositories apart.

</details>

## Question 21

**Domain:** Troubleshooting and Optimization
**Topic:** SDK retries
**Day:** 2

After a short outage, 2,000 clients retry calls to an API. Each client waits exactly 1, 2, 4 and then 8 seconds. The API's metrics show sharp spikes of requests at those moments, and most of the retries are throttled.

Which change BEST reduces the spikes?

- A. Add a random element to each client's waiting times
- B. Retry every 2 seconds in place of the growing waits
- C. Remove the limit on the number of retries for each client
- D. Shorten the request timeout, so that clients retry sooner

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The clients failed together, so equal waits make them retry together, and jitter spreads the requests over time. A fixed wait keeps them in step and gives the API less time to recover. Retries without a limit add more load. A shorter timeout makes clients give up on requests that might succeed, and send even more.

</details>

## Question 22

**Domain:** Security
**Topic:** Policy evaluation
**Day:** 8

A role calls `s3:GetObject` on an object in a bucket. "Silent" means that a policy says nothing about the request, and no other policies apply.

Which of these requests are allowed? (Select TWO.)

- A. Different accounts: the role's policy allows it, and the bucket policy is silent
- B. Same account: the role's policy allows it, and the bucket policy is silent
- C. Same account: the role's policy is silent, and its permissions boundary allows it
- D. Same account: the role's policy allows it, and the bucket policy denies it
- E. Same account: the role's policy is silent, and the bucket policy allows the role

<details>
<summary>Answer</summary>

**Answer:** B, E

**Explanation:** Within one account, an allow in either the identity-based policy or the resource-based policy is enough when nothing denies the request. Across accounts, both sides must allow it, so a silent bucket policy means that it is denied. A permissions boundary sets a limit and grants nothing by itself. An explicit deny wins over any allow.

</details>

## Question 23

**Domain:** Security
**Topic:** Delegating role creation
**Day:** 8

Developers must be able to create roles for their own functions. No role that they create may ever have more access than the managed policy `DevLimit` describes.

How should the administrator set this up?

- A. Allow `iam:CreateRole`, and ask developers to attach `DevLimit` to each role as its permissions policy
- B. Allow `iam:CreateRole` only when the request sets `DevLimit` as the permissions boundary
- C. Attach `DevLimit` to each developer as a boundary, and allow `iam:CreateRole` with no condition
- D. Allow `iam:CreateRole`, and name `DevLimit` in the trust policy of each new role

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** A condition on `iam:PermissionsBoundary` makes the creation fail unless the new role carries the boundary, so its permissions can't go past the limit. A permissions policy only grants access, and a developer could attach more policies next to it. A boundary on the developers limits the developers, and isn't passed on to the roles they create. A trust policy controls who can assume a role.

</details>

## Question 24

**Domain:** Development with AWS Services
**Topic:** DynamoDB transactions
**Day:** 5

A payment service calls `TransactWriteItems` to move credit between two accounts. After a network timeout, the service can't tell whether the transaction was applied. It must be able to send the same request again a few seconds later without moving the credit twice.

What should the developer do?

- A. Use `BatchWriteItem`, which ignores a repeated request
- B. Read both of the items with eventually consistent reads before each retry
- C. Turn on DynamoDB Streams, and undo any transaction that appears twice
- D. Send the same `ClientRequestToken` with each attempt

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** The token makes the call idempotent for 10 minutes, so a repeated request with the same token and content doesn't change the items again. `BatchWriteItem` has no such protection, and it isn't all or nothing. An eventually consistent read can miss the write that just happened. Undoing a duplicate through a stream takes extra code and leaves the wrong balance visible for a time.

</details>

## Question 25

**Domain:** Security
**Topic:** Cross-account roles
**Day:** 8

A Lambda function in account A reads an item from a table in account A, and then writes it to a table in account B by assuming a role there. The code creates every client with the assumed role's credentials. The write works, but the read is denied.

What is the BEST fix?

- A. Use a separate client with the execution role's credentials for the read
- B. Add the table in account A to the function's execution role again
- C. Use the assumed role's credentials without the session token
- D. Add a trust policy to the table in account A that names account B

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** While it uses the assumed role, the caller has only that role's permissions. The code should keep one client with the function's own credentials for account A, and another with the temporary credentials for account B. The execution role can already read the table, but the code isn't using it. Without the session token, temporary credentials are invalid. Trust policies belong to roles, not tables.

</details>

## Question 26

**Domain:** Development with AWS Services
**Topic:** Conditional updates
**Day:** 7

An attachment function runs this update. Someone uploads a file for a note that was deleted a minute earlier:

```python
table.update_item(
    Key={"userId": user_id, "noteId": note_id},
    UpdateExpression="SET attachmentStatus = :s",
    ExpressionAttributeValues={":s": "READY"},
)
```

What happens, and how can it be prevented?

- A. The call fails with a validation error, which a retry with backoff prevents
- B. A new item without text is created, which `attribute_exists(noteId)` prevents
- C. The deleted note is restored with its text, which a TTL attribute prevents
- D. Nothing is written, and no error is raised, so there is nothing to prevent

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** `UpdateItem` creates the item if the key doesn't exist, so an incomplete note with only its keys and status would appear in the user's list. The condition makes the update fail, and the code can then handle the missing note. The request is valid, so there is no validation error. DynamoDB doesn't bring back the attributes of a deleted item.

</details>

## Question 27

**Domain:** Security
**Topic:** Cross-account resource policies
**Day:** 8

A role in account A copies objects from a bucket in account A straight to a bucket in account B, with one `CopyObject` request for each object. The role can already read the source bucket. The team doesn't want to assume a role in account B.

Which permissions are needed for the destination? (Select TWO.)

- A. A trust policy on the bucket in account B that names account A
- B. An identity-based policy on the role that allows `s3:PutObject` on account B's bucket
- C. A permissions boundary on the role that allows `s3:PutObject` on account B's bucket
- D. A bucket policy in account A that allows account B to write objects
- E. A bucket policy in account B that allows the role to use `s3:PutObject`

<details>
<summary>Answer</summary>

**Answer:** B, E

**Explanation:** Cross-account access needs an allow on both sides: one for the caller in account A, and one from the resource's owner in account B. The role keeps its own permissions, so one request can read from one account and write to the other. Only roles have a trust policy. A boundary grants nothing. A policy on the source bucket has no effect on writing to the destination.

</details>

## Question 28

**Domain:** Troubleshooting and Optimization
**Topic:** S3 permissions and errors
**Day:** 1

A function checks for optional files with `GetObject`. Its role has only `s3:GetObject` on the bucket's objects. Files that exist are read correctly. For files that don't exist, the code expects `NoSuchKey`, but receives `AccessDenied`.

What is the reason?

- A. S3 checks the object's encryption key before it looks for the object
- B. S3 treats a key that doesn't exist as an object owned by another account
- C. The role doesn't have `s3:ListBucket` on the bucket
- D. The role needs `s3:HeadObject` on the bucket's objects

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** S3 reveals that a key is missing only to a caller that is allowed to list the bucket. Without that permission, it returns `AccessDenied`, so that the caller can't find out which keys exist. An object that doesn't exist has no encryption key and no owner. There is no IAM action called `s3:HeadObject`.

</details>

## Question 29

**Domain:** Security
**Topic:** Passing roles
**Day:** 8

A CI role creates Lambda functions, all of which use the execution role `app-fn`. The CI role's policy contains this statement. The account also has a role called `admin-fn`, which Lambda can assume and which has full access.

```json
{
  "Effect": "Allow",
  "Action": ["lambda:CreateFunction", "iam:PassRole"],
  "Resource": "*"
}
```

What is the MOST important risk to fix, and how?

- A. The CI role can assume `admin-fn` itself, so remove `lambda:CreateFunction`
- B. The CI role can edit the policies of `app-fn`, so add an explicit deny for `iam:GetRole`
- C. The CI role can't create any functions, so add `sts:AssumeRole` for both of the roles
- D. The CI role can give `admin-fn` to a function, so limit `iam:PassRole` to `app-fn`

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** With permission to pass any role, someone who controls the pipeline could create a function that runs with full access. Limiting the permission to one role's ARN removes that path and keeps the pipeline working. Passing a role isn't the same as assuming it, and the pipeline needs to create functions. The statement doesn't allow changes to a role's policies. The two actions shown are enough to create a function, so no permission to assume roles is needed.

</details>

## Question 30

**Domain:** Security
**Topic:** Cross-account access and KMS
**Day:** 8

A role in account A reads objects from a bucket in account B. The objects are encrypted with a customer managed KMS key in account B. The policies are:

```text
Role in account A:     allows s3:GetObject on the bucket's objects
                       allows kms:Decrypt on the key
Bucket policy in B:    allows s3:GetObject to the role
Key policy in B:       allows account B's root principal only
```

Requests fail with `AccessDenied`. What should be changed?

- A. The key policy, to allow the role to decrypt
- B. The bucket policy, to allow the role to use `kms:Decrypt`
- C. The role's trust policy, to name the KMS key in account B
- D. The role's policy, to allow `kms:Decrypt` on all keys

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Both S3 permissions are in place on each side, but for the key only account A allows the request. Cross-account use of a KMS key needs an allow in the key's own policy as well. A bucket policy can't grant permissions on a key. A trust policy lists who can assume the role, and a key isn't a caller. The role is already allowed to use this key, so a wider statement adds nothing but risk.

</details>
