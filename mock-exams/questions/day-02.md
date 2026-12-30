# Day 2: AWS SDKs, CLI, and application configuration

## Question 1

**Domain:** Development with AWS Services
**Topic:** boto3 clients and resources
**Day:** 2

A team is starting a new Python application and wants its code to be able to use new AWS features as they are released.

Which boto3 interface should the team use?

- A. Resources, because AWS adds new features to them first
- B. Resources, because clients can't return more than one page
- C. Clients, because resources need long-term access keys
- D. Clients, because they map closely to each service's API

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** A boto3 client follows the service's API operations, so new operations and parameters become available there. AWS doesn't intend to add features to the resource interface, so it isn't the place to look for new ones. Clients can handle several pages with a paginator. Both interfaces find credentials in the same way, so neither needs long-term keys.

</details>

## Question 2

**Domain:** Testing and Deployment
**Topic:** Exam strategy
**Day:** 1

During the DVA-C03 exam, a candidate meets a question on an unfamiliar deployment topic and suspects that it is one of the unscored questions.

What should the candidate do?

- A. Skip it, because unscored questions are marked on the screen
- B. Answer it, because unscored questions aren't identified
- C. Skip it, because only 15 questions count towards the score
- D. Answer it only if all of the 50 scored questions are finished

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The exam has 50 scored and 15 unscored questions, but it never shows which is which, so every question should be treated as scored. For the same reason, a candidate can't tell when the scored ones are finished. The 15 are the questions that don't count, not the ones that do.

</details>

## Question 3

**Domain:** Troubleshooting and Optimization
**Topic:** Region configuration
**Day:** 2

A script works on one developer's laptop but fails on another's, although both have valid credentials:

```text
client = boto3.client("dynamodb")
botocore.exceptions.NoRegionError: You must specify a region.
```

Which change fixes the error without editing the script?

- A. Set `AWS_DEFAULT_REGION` in the environment
- B. Add a DynamoDB permission to the developer's role
- C. Set `AWS_SESSION_TOKEN` in the environment
- D. Create the table again in the nearest Region

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** boto3 needs a Region to choose the service endpoint, and it can read one from `AWS_DEFAULT_REGION` or from the profile. The error is raised when the client is created, before any request, so permissions aren't involved. `AWS_SESSION_TOKEN` belongs to temporary credentials and says nothing about the Region. The location of the table doesn't matter until the client can be created.

</details>

## Question 4

**Domain:** Troubleshooting and Optimization
**Topic:** Retryable errors
**Day:** 2

A developer is writing a rule for which failed AWS requests a job should send again unchanged.

Which failures should the job retry? (Select TWO.)

- A. `AccessDeniedException`
- B. `ThrottlingException`
- C. `ValidationException`
- D. HTTP 503 from the service
- E. HTTP 403 from the service

<details>
<summary>Answer</summary>

**Answer:** B, D

**Explanation:** Throttling and server errors are temporary, so the same request may succeed after a wait. `AccessDeniedException` and HTTP 403 mean that the caller isn't allowed, and that stays true until a policy or the credentials change. `ValidationException` means that the request itself is wrong, so sending it again unchanged fails again.

</details>

## Question 5

**Domain:** Development with AWS Services
**Topic:** CLI precedence
**Day:** 2

A developer's `dev` profile sets `region = ap-southeast-2`. The developer then runs:

```bash
export AWS_DEFAULT_REGION=us-east-1
aws dynamodb list-tables --profile dev --region eu-west-1
```

Which Region does the command use?

- A. `ap-southeast-2`, because the profile is named in the command
- B. `us-east-1`, because environment variables always come first
- C. `eu-west-1`, because a command-line option comes first
- D. None, because three different Regions cause an error

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** For the same setting, a command-line option overrides the environment variable, and the environment variable overrides the profile. So `--region` wins here with `eu-west-1`. Without it, the command would use `us-east-1`, and only without both would it use the profile's Region. Setting a value in several places isn't an error.

</details>

## Question 6

**Domain:** Security
**Topic:** API operations and permissions
**Day:** 1

A role has only this S3 statement:

```json
{
  "Effect": "Allow",
  "Action": "s3:Get*",
  "Resource": "arn:aws:s3:::amzn-s3-demo-bucket/*"
}
```

Which operation on the bucket or its existing objects is denied?

- A. `GetObject`
- B. `ListObjectsV2`
- C. `HeadObject`
- D. `GetObjectTagging`

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** `ListObjectsV2` needs `s3:ListBucket` on the bucket ARN, and this statement covers neither that action nor that resource. `GetObject` and `HeadObject` are both authorised by `s3:GetObject`, which matches `s3:Get*`. `GetObjectTagging` needs `s3:GetObjectTagging` on the object, which matches as well.

</details>

## Question 7

**Domain:** Development with AWS Services
**Topic:** Deserialising a response
**Day:** 2

A Python application must load a small JSON settings file from Amazon S3 into a dictionary:

```python
response = s3.get_object(Bucket="amzn-s3-demo-bucket", Key="settings.json")
settings = ...
```

Which expression completes the code?

- A. `response["Body"]`
- B. `json.dumps(response["Body"])`
- C. `json.loads(response)`
- D. `json.loads(response["Body"].read())`

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** The SDK returns the object's content as a stream in `Body`, so the code has to read the stream and then parse the text with `json.loads`. Using `Body` alone gives a stream object and not a dictionary. `json.dumps` goes the other way, from Python data to text. The whole response is already a dictionary with metadata, so it can't be parsed as JSON text.

</details>

## Question 8

**Domain:** Testing and Deployment
**Topic:** Checking the target account
**Day:** 1

A deployment script must stop unless its credentials belong to the test account, whose ID the script already knows.

Which command should the script run to get the value that it compares?

- A. `aws sts get-caller-identity --query Account --output text`
- B. `aws configure get region --profile test`
- C. `aws s3api list-buckets --query Buckets --output text`
- D. `aws --version`

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** `get-caller-identity` returns the account and ARN behind the credentials in use, so the script can compare the account ID before it deploys. The configured Region says nothing about the account. A list of buckets shows what the account contains and not its ID, and it needs an extra permission. The version command describes only the tool.

</details>

## Question 9

**Domain:** Security
**Topic:** Temporary credentials
**Day:** 2

A script calls `AssumeRole` successfully and then creates a client with the result:

```python
creds = sts.assume_role(RoleArn=role_arn, RoleSessionName="report")["Credentials"]
s3 = boto3.client(
    "s3",
    aws_access_key_id=creds["AccessKeyId"],
    aws_secret_access_key=creds["SecretAccessKey"],
)
```

Every S3 call fails with an error that says the access key ID isn't valid. What should the developer do?

- A. Wait a few minutes until the new access key becomes active
- B. Add `s3:ListAllMyBuckets` to the role's permissions policy
- C. Pass `creds["SessionToken"]` as `aws_session_token`
- D. Create a permanent access key for the assumed role

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Temporary credentials have three parts, and a request signed without the session token is rejected as if the key didn't exist. The credentials work as soon as STS returns them, so waiting doesn't help. A missing permission would give an access denied error. Roles don't have permanent access keys.

</details>

## Question 10

**Domain:** Development with AWS Services
**Topic:** CLI pagination
**Day:** 2

A developer lists every object in a very large bucket with `aws s3api list-objects-v2`, and individual calls sometimes end with a "timed out" error. The developer still needs the full list.

Which option should the developer add?

- A. `--max-items` with a smaller number
- B. `--page-size` with a smaller number
- C. `--no-paginate`
- D. `--starting-token` with the bucket's name

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** A smaller `--page-size` makes each API call request fewer items, so each call finishes sooner, while the CLI still returns the full list. `--max-items` would cut the output short. `--no-paginate` returns only the first page. `--starting-token` continues from a token that an earlier command returned, and a bucket name isn't one.

</details>

## Question 11

**Domain:** Troubleshooting and Optimization
**Topic:** Credential provider chain
**Day:** 2

A developer puts new keys in `~/.aws/credentials`, but the CLI still reports expired credentials. The output of `aws configure list` includes:

```text
      Name                    Value             Type    Location
access_key     ****************ABCD              env
secret_key     ****************WXYZ              env
    region           ap-southeast-2      config-file    ~/.aws/config
```

What should the developer do?

- A. Move the new keys from the credentials file to the config file
- B. Attach a policy that allows the new keys to be used
- C. Set the Region in the credentials file as well
- D. Unset the old AWS credential variables in the shell

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** The type `env` shows that the keys come from environment variables, which are checked before the shared credentials file. Once the old variables are unset, the search continues and reaches the new keys. Moving the keys to the config file puts them even later in the order. The error is about expired credentials, so policies and the Region have nothing to do with it.

</details>

## Question 12

**Domain:** Development with AWS Services
**Topic:** Serialisation
**Day:** 2

A Python script prints the objects in a bucket as JSON and fails:

```text
print(json.dumps(s3.list_objects_v2(Bucket=bucket)))
TypeError: Object of type datetime is not JSON serializable
```

Which change fixes the script?

- A. Use `json.dumps(response, default=str)`
- B. Use `json.loads(response)`
- C. Add the `s3:GetObject` permission to the role
- D. Request fewer objects by setting `MaxKeys`

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** boto3 turns timestamps such as `LastModified` into Python datetime objects, and the `json` module can't write those unless it is told how. With `default=str`, it converts them to text. `json.loads` parses JSON text and doesn't produce it. The S3 call has already succeeded, so permissions aren't the problem, and a shorter list still contains timestamps.

</details>

## Question 13

**Domain:** Security
**Topic:** Principals
**Day:** 2

A developer adds this statement to an S3 bucket policy, but S3 rejects the policy as invalid:

```json
{
  "Effect": "Allow",
  "Principal": { "AWS": "arn:aws:iam::111122223333:group/analysts" },
  "Action": "s3:GetObject",
  "Resource": "arn:aws:s3:::amzn-s3-demo-bucket/*"
}
```

The bucket and the group are in the same account. How should the developer give the group's members this access?

- A. Remove the `Principal` element from the bucket policy
- B. Attach a trust policy that names the bucket to the group
- C. Attach an identity-based policy that allows the action to the group
- D. Change the action in the statement to `s3:ListBucket`

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** A group isn't a principal, so it can't appear in a resource-based policy. An identity-based policy attached to the group applies to all its members, and within one account that allow is enough. A bucket policy statement must have a principal, so removing the element leaves it invalid. Trust policies belong to roles and not groups. Changing the action doesn't fix the principal.

</details>

## Question 14

**Domain:** Troubleshooting and Optimization
**Topic:** Parameter validation
**Day:** 2

A script saves an item with a boto3 client and fails:

```text
client.put_item(TableName="files", Item={"name": "report.csv"})
botocore.exceptions.ParamValidationError: Parameter validation failed:
Invalid type for parameter Item.name, value: report.csv,
type: <class 'str'>, valid types: <class 'dict'>
```

How should the developer fix the call?

- A. Allow `dynamodb:PutItem` in the role's policy
- B. Write the value as `{"S": "report.csv"}`
- C. Convert the whole item to a string with `json.dumps`
- D. Retry the call with exponential backoff and jitter

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The low-level DynamoDB client expects each value to be a dictionary that names its type, such as `S` for a string. boto3 checks this before it sends anything, so a missing permission can't be the cause. The item must stay a dictionary, so turning all of it into a string fails too. The same invalid call fails on every retry.

</details>

## Question 15

**Domain:** Testing and Deployment
**Topic:** Configuration for each environment
**Day:** 2

A team builds one artefact and runs it unchanged in test and production. Each environment has about eight settings, stored in Parameter Store under `/shop/test/` and `/shop/prod/`. New settings must be picked up without changing the code.

Which design meets these requirements?

- A. Build a separate artefact for each environment with the settings inside it
- B. List the eight parameter names in the code and call `GetParameter` for each
- C. Keep both sets of settings in the code and choose one by account ID
- D. Pass the path as an environment variable and call `GetParametersByPath`

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Only the path differs between environments, and `GetParametersByPath` returns whatever is stored under it, including settings added later. Separate builds mean that production runs something other than what was tested. A fixed list of names has to be edited for every new setting. Keeping the settings in the code means a code change whenever a value changes.

</details>

## Question 16

**Domain:** Security
**Topic:** Same-account access
**Day:** 2

An IAM user has no identity-based policies and no permissions boundary. A bucket policy in the same account allows this user to call `s3:GetObject` on every object. No other policy applies.

What happens when the user downloads an object?

- A. The request is allowed, because one allow is enough within an account
- B. The request is denied, because both policy types must allow it
- C. The request is denied, because a user without policies can't sign requests
- D. The request is allowed, because S3 doesn't check identity-based policies

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Within one account, an allow from either the identity-based policy or the resource-based policy is enough, as long as nothing denies the request. An allow on both sides is needed only across accounts. Signing depends on credentials and not on policies. S3 does check identity-based policies, and a deny in one would have blocked this request.

</details>

## Question 17

**Domain:** Development with AWS Services
**Topic:** Pagination
**Day:** 2

A developer writes this loop to list a bucket with 2,500 objects. The program never ends and keeps printing the same keys:

```python
response = s3.list_objects_v2(Bucket=bucket)
print_keys(response)
while response["IsTruncated"]:
    response = s3.list_objects_v2(Bucket=bucket)
    print_keys(response)
```

What is missing from the call inside the loop?

- A. `MaxKeys=2500`
- B. `Prefix=response["Name"]`
- C. `ContinuationToken=response["NextContinuationToken"]`
- D. `FetchOwner=response["IsTruncated"]`

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Without the token from the previous response, every call asks for the first page again, and that page is always truncated. Passing `NextContinuationToken` moves to the next page until `IsTruncated` is false. A single response holds at most 1,000 keys, so a larger `MaxKeys` doesn't help. A prefix filters by key name, and `FetchOwner` only adds owner details.

</details>

## Question 18

**Domain:** Troubleshooting and Optimization
**Topic:** CLI profiles
**Day:** 2

A developer wants the CLI to assume a role from the `dev` profile, which works on its own. Commands that use `--profile audit` fail with a message about partial credentials:

```ini
[profile dev]
region = ap-southeast-2

[profile audit]
role_arn = arn:aws:iam::111122223333:role/Audit
region = ap-southeast-2
```

What should the developer add to the `audit` profile?

- A. `output = json`
- B. `source_profile = dev`
- C. `role_session_name = dev`
- D. `duration_seconds = 3600`

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The CLI needs credentials to call `AssumeRole`, and `source_profile` tells it which profile to take them from. The output format affects only how results are printed. A session name labels the session, and the duration sets how long it lasts, but neither supplies credentials for the call.

</details>

## Question 19

**Domain:** Security
**Topic:** Parameter Store
**Day:** 2

An application reads a password that is stored as a `SecureString` parameter:

```python
value = ssm.get_parameter(Name="/shop/prod/db-password")["Parameter"]["Value"]
```

The call succeeds, but the database rejects the value, which looks like a long random string. The role is allowed to use the KMS key. What should the developer change?

- A. Store the password again as a `String` parameter
- B. Decode the value with a Base64 library
- C. Call `GetParameterHistory` instead of `GetParameter`
- D. Add `WithDecryption=True` to the call

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Without `WithDecryption`, Parameter Store returns a `SecureString` value in its encrypted form. With the flag set, it uses the KMS key and returns the plaintext. A `String` parameter would work, but it stores the password unencrypted. Base64 decoding doesn't decrypt anything. `GetParameterHistory` lists older versions and has the same decryption flag.

</details>

## Question 20

**Domain:** Development with AWS Services
**Topic:** AWS AppConfig
**Day:** 2

A team changes a discount limit several times a week. Each change must be checked for valid values, reach the running application gradually, and roll back by itself if a CloudWatch alarm goes off. The team doesn't want to redeploy the application.

Which solution meets the requirements with the LEAST custom code?

- A. AWS AppConfig with a validator, a deployment strategy and an alarm
- B. A Parameter Store parameter that the application reads every minute
- C. An environment variable that the team updates on each server
- D. A JSON file in Amazon S3 with versioning turned on

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** AppConfig checks the configuration with validators, rolls it out over time with a deployment strategy, and rolls back when a linked alarm goes off. A plain parameter changes for every reader at once, so the team would have to build the rollout and rollback. Environment variables are usually read at start-up, so changing one means a restart or redeployment. S3 versioning keeps old copies but doesn't validate or roll back anything.

</details>

## Question 21

**Domain:** Troubleshooting and Optimization
**Topic:** SDK versions
**Day:** 1

AWS has released a new optional parameter for an existing API operation. The documentation shows it, but a developer's code fails:

```text
botocore.exceptions.ParamValidationError: Parameter validation failed:
Unknown parameter in input: "NewOption", must be one of: TableName, Item, ...
```

What is the MOST likely cause?

- A. The role isn't allowed to use the new parameter
- B. The service rejected the request because of its size
- C. The installed SDK version is older than the feature
- D. The operation was renamed when the feature was released

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The SDK checks parameters against the API description that it was shipped with, so an old version doesn't know about a new parameter. Updating boto3 and botocore fixes this. The error is raised locally, before IAM or the service sees a request, so neither permissions nor size limits apply. The message complains about a parameter, and the operation itself was found.

</details>

## Question 22

**Domain:** Testing and Deployment
**Topic:** Credentials in container images
**Day:** 2

A containerised application uses its own IAM user's keys during local tests. After it is deployed to Amazon ECS with a task role, AWS logs show that it still calls AWS as the IAM user. The Dockerfile contains:

```dockerfile
FROM python:3.13-slim
ENV AWS_ACCESS_KEY_ID=AKIAIOSFODNN7EXAMPLE
ENV AWS_SECRET_ACCESS_KEY=wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY
COPY app.py .
CMD ["python", "app.py"]
```

The application must use the task role, and the keys must no longer be a risk. What should the developer do? (Select TWO.)

- A. Add the task role's ARN to the image as another `ENV` line
- B. Remove both `ENV` lines and rebuild the image
- C. Give the IAM user the same permissions as the task role
- D. Move both `ENV` lines below the `COPY` line and rebuild the image
- E. Deactivate the IAM user's access keys

<details>
<summary>Answer</summary>

**Answer:** B, E

**Explanation:** The SDK stops at the first credentials it finds, and environment variables come before the container credentials that supply the task role. Without the variables, the application uses the role. The keys were stored in an image, so they should be treated as exposed. Adding a role ARN leaves the keys in first place. Matching the permissions keeps long-term keys in use, and the position of an `ENV` line doesn't change the final environment.

</details>

## Question 23

**Domain:** Development with AWS Services
**Topic:** SDK timeouts
**Day:** 2

A boto3 application calls an operation that can take up to 80 seconds to respond. If the network path to the service is broken, the application must find out within a few seconds.

Which client configuration meets both needs?

- A. `Config(connect_timeout=90, read_timeout=90)`
- B. `Config(connect_timeout=90, read_timeout=3)`
- C. `Config(connect_timeout=3, read_timeout=3)`
- D. `Config(connect_timeout=3, read_timeout=90)`

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** The connect timeout limits how long the client waits to open a connection, so a low value reveals a broken path quickly. The read timeout limits the wait for a response, so it must be longer than 80 seconds. Two high values make a broken path slow to notice. A read timeout of 3 seconds gives up on every slow but healthy call.

</details>

## Question 24

**Domain:** Security
**Topic:** Least privilege
**Day:** 1

A script runs this code and calls no other AWS operations:

```python
lam.invoke(FunctionName="price-check", Payload=payload)
ddb.put_item(
    TableName="orders",
    Item=item,
    ConditionExpression="attribute_not_exists(order_id)",
)
```

Which permissions does the script's role need? (Select TWO.)

- A. `lambda:InvokeFunction` on the `price-check` function
- B. `lambda:GetFunction` on the `price-check` function
- C. `dynamodb:GetItem` on the `orders` table
- D. `dynamodb:ConditionCheckItem` on the `orders` table
- E. `dynamodb:PutItem` on the `orders` table

<details>
<summary>Answer</summary>

**Answer:** A, E

**Explanation:** The `Invoke` operation is authorised by `lambda:InvokeFunction`, and `PutItem` by `dynamodb:PutItem`. The condition is part of the same put request, so it doesn't need `dynamodb:GetItem`. `dynamodb:ConditionCheckItem` is for condition checks inside transactions. `lambda:GetFunction` reads details about a function and isn't used here.

</details>

## Question 25

**Domain:** Troubleshooting and Optimization
**Topic:** Idempotency
**Day:** 2

A client calls an internal API to create an order, and the connection drops before the response arrives. The client's retry succeeds, but two orders now exist.

Which change prevents duplicates and still allows retries?

- A. Send the same unique request token on every attempt, and have the API check it
- B. Use a longer exponential backoff before the second attempt
- C. Turn off retries and report every dropped connection to the user
- D. Add jitter, so that the two attempts never happen at the same time

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** A lost response doesn't mean that the first request failed, so the API needs a way to recognise a repeat. With the same token on each attempt, it can return the first result and not create a second order. Backoff and jitter change only when the retry is sent. Turning off retries breaks the requirement to allow them, and the user might simply submit the order again.

</details>

## Question 26

**Domain:** Security
**Topic:** Cross-account access
**Day:** 2

A role in account 111122223333 must read objects in a bucket owned by account 444455556666. The bucket policy contains:

```json
{
  "Effect": "Allow",
  "Principal": { "AWS": "arn:aws:iam::111122223333:role/Reports" },
  "Action": "s3:GetObject",
  "Resource": "arn:aws:s3:::amzn-s3-demo-bucket/*"
}
```

The role has no S3 permissions of its own, and its requests are denied. What should be added?

- A. A second bucket policy statement that names the whole account 111122223333
- B. A trust policy on the role that names account 444455556666
- C. An identity-based policy on the role that allows `s3:GetObject` on the objects
- D. A permissions boundary on the role that allows `s3:GetObject` on the objects

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Across accounts, both sides must allow the request, and only the bucket's side does so now. An identity-based allow in the role's own account completes the pair. Naming the whole account in the bucket policy still leaves the role without an allow at home. A trust policy controls who may assume the role and not what it can read. A boundary sets a maximum and never grants access.

</details>

## Question 27

**Domain:** Testing and Deployment
**Topic:** STS operations
**Day:** 2

A CI system outside AWS runs deployments. It can give each job a signed token from its OpenID Connect provider. The team wants the jobs to deploy to AWS without storing any long-term AWS credentials.

Which STS operation should the jobs use to get credentials?

- A. `GetSessionToken`
- B. `AssumeRoleWithWebIdentity`
- C. `AssumeRoleWithSAML`
- D. `GetCallerIdentity`

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** `AssumeRoleWithWebIdentity` exchanges an OpenID Connect token for temporary role credentials, and the caller needs no AWS credentials to make the call. `GetSessionToken` must be called with an IAM user's long-term keys. `AssumeRoleWithSAML` expects a SAML assertion, which is a different format. `GetCallerIdentity` only reports the identity in use.

</details>

## Question 28

**Domain:** Development with AWS Services
**Topic:** Retry configuration
**Day:** 2

An application runs with these settings, and its own code makes the SDK call up to 3 times in total when the call raises an error:

```bash
export AWS_RETRY_MODE=standard
export AWS_MAX_ATTEMPTS=4
```

A service returns a retryable error for every request, and the SDK's retry quota isn't used up. What is the largest number of requests that one operation can cause?

- A. 4
- B. 7
- C. 15
- D. 12

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** `AWS_MAX_ATTEMPTS` counts every attempt, including the first, so each SDK call sends up to 4 requests. The application makes that call 3 times, which gives 3 x 4 = 12. Four counts only one SDK call, and 7 adds the two numbers instead of multiplying them. Fifteen treats the 4 as retries that come after a first request. This is why retry loops shouldn't be stacked without a reason.

</details>

## Question 29

**Domain:** Security
**Topic:** External ID
**Day:** 2

A monitoring vendor assumes a role in a customer's account. The customer's trust policy names the vendor's account and includes:

```json
"Condition": {
  "StringEquals": { "sts:ExternalId": "c-48213" }
}
```

The vendor's role is allowed to call `sts:AssumeRole` on the customer's role, but the call is denied. What should the vendor do?

- A. Pass `c-48213` as the `ExternalId` parameter of `AssumeRole`
- B. Use `c-48213` as the `RoleSessionName` parameter of `AssumeRole`
- C. Ask the customer to replace the role with an IAM user and access keys
- D. Ask the customer to remove the condition, so that the call succeeds

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The trust policy allows the call only when it carries the matching external ID, which is sent in the `ExternalId` parameter. The session name is only a label and isn't compared with `sts:ExternalId`. Access keys for an IAM user would be long-term credentials in a third party's hands. Removing the condition would let the call succeed, but it takes away the protection against the confused deputy problem.

</details>

## Question 30

**Domain:** Security
**Topic:** Role chaining
**Day:** 2

An application running with role A calls `AssumeRole` to get role B for a job that takes three hours. Role B's maximum session duration is 12 hours. The call fails when the application sets `DurationSeconds` to 14400.

Which change lets the job finish?

- A. Raise role B's maximum session duration above 12 hours
- B. Set `DurationSeconds` to 43200 to match role B's maximum
- C. Request one-hour sessions, and assume role B again before each one ends
- D. Call `GetSessionToken` with role A's credentials to extend the session

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** One role assuming another is role chaining, which limits each session to one hour whatever the role's own maximum is. The application must therefore ask for an hour or less and refresh the credentials while the job runs. Twelve hours is already the highest maximum a role can have, and asking for all of it breaks the same limit. `GetSessionToken` is for IAM users and can't extend a role session.

</details>
