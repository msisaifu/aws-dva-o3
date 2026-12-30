# Day 14: Week 2 security review

## Question 1

**Domain:** Security
**Topic:** S3 permission names
**Day:** 1

A function calls the S3 `HeadObject` operation to read an object's size. It never downloads the content. The call fails with an access error.

Which action should the developer allow on the object?

- A. `s3:GetObject`
- B. `s3:HeadObject`
- C. `s3:ListBucket`
- D. `s3:GetBucketLocation`

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Reading an object's headers is authorised with the same action as reading the object. No separate action is named after the head operation. Listing works on the bucket and is used to list objects. The bucket's location says nothing about one object.

</details>

## Question 2

**Domain:** Security
**Topic:** Security group references
**Day:** 12

Functions in a VPC connect to a PostgreSQL database in the same VPC. The functions' private addresses change often. The database must accept connections only from these functions, and the rule should never need an update.

What should the developer allow on port 5432 in the database's security group?

- A. The address range of the whole VPC
- B. The security group of the functions
- C. The current address of each function
- D. The ARN of the functions' execution role

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** A security group can name another security group as its source, and that keeps working when addresses change. The range of the VPC would let every other resource connect. Single addresses would need constant updates. Security group rules work with network sources and don't know IAM roles.

</details>

## Question 3

**Domain:** Security
**Topic:** Shortest role session
**Day:** 8

A security rule says that a job must use role credentials with the shortest lifetime that AWS STS allows. The job makes this call, and STS rejects it with a validation error:

```python
sts.assume_role(
    RoleArn="arn:aws:iam::111122223333:role/export",
    RoleSessionName="job",
    DurationSeconds=300,
)
```

What should the developer do?

- A. Remove `DurationSeconds`, so that STS uses the shortest duration
- B. Lower the maximum session duration of the role to 300 seconds
- C. Set `DurationSeconds` to 900
- D. Set `DurationSeconds` to 3600

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** A role session lasts at least 15 minutes, so 900 is the lowest value that `DurationSeconds` accepts. Without the parameter, the session lasts one hour, which is the default and not the minimum. The maximum session duration of a role can't be set below one hour. A value of 3600 works, but the credentials would live four times longer than necessary.

</details>

## Question 4

**Domain:** Security
**Topic:** Output encoding
**Day:** 11

Users can write comments on a web page. One comment contains a `<script>` element, and the script runs in the browser of everybody who opens the page. Comments must be allowed to contain characters such as `<` and `>`.

What should the developer do?

- A. Store all comments with encryption at rest by a KMS key
- B. Limit each comment to a length of 200 characters
- C. Serve the page only through HTTPS with an ACM certificate
- D. Encode the comments for HTML when the page shows them

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Output encoding turns the special characters into harmless text, so the browser shows them and doesn't run them. Encryption at rest protects stored data, and the page still receives the original text. A short script fits into 200 characters. HTTPS protects the data on its way and delivers the script safely as well.

</details>

## Question 5

**Domain:** Troubleshooting and Optimization
**Topic:** Hot partitions
**Day:** 5

A table in provisioned mode has the partition key `orderDate`, such as `2026-12-31`. Writes are throttled during the day, although the table uses only a small part of its total capacity.

What is the cause?

- A. The table needs a sort key before it can use all of its capacity
- B. All writes of one day go to the same partition key value
- C. Dates must be stored as a Number in a partition key
- D. Writes with a condition expression always use one partition

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Every order of today has the same partition key value, so one partition gets all the traffic while the rest of the capacity isn't used. A key with many different values, such as the order ID, spreads the writes. A sort key alone doesn't spread them. The data type isn't the problem, and conditions don't decide where an item is stored.

</details>

## Question 6

**Domain:** Development with AWS Services
**Topic:** SNS message delivery
**Day:** 6

An Amazon SNS topic sends messages to an SQS queue. The consumer's code fails because each message body starts with fields such as `Type`, `MessageId` and `TopicArn`. The consumer expects only the published text, and its code can't be changed.

What should the developer do?

- A. Turn on raw message delivery for the subscription
- B. Add a filter policy that removes the extra fields
- C. Turn on long polling for the SQS queue
- D. Change the queue from standard to FIFO

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Raw message delivery sends the published text without the JSON wrapper that SNS adds. A filter policy decides which messages a subscriber gets and doesn't change their content. Long polling reduces empty responses. The type of queue affects order and duplicates, not the format of the body.

</details>

## Question 7

**Domain:** Troubleshooting and Optimization
**Topic:** Metric filters
**Day:** 11

A developer creates a CloudWatch Logs metric filter for the word `PaymentTimeout`. The metric stays at zero, although the log group contains many such lines from last week. The developer needs to count last week's errors now.

What should the developer do?

- A. Delete the filter and create it again with an earlier start date
- B. Raise the log group's retention period to one year
- C. Search last week's events with CloudWatch Logs Insights
- D. Wait 24 hours until the filter has read the old events

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** A metric filter counts only events that arrive after it was created, so old events need a query in Logs Insights. A filter has no start date that would make it look back. The retention period decides how long events are kept, and these are still there. Waiting doesn't help, because the filter never reads old events.

</details>

## Question 8

**Domain:** Security
**Topic:** AWS WAF and API types
**Day:** 9

A team must protect an API Gateway HTTP API with AWS WAF managed rules. The console doesn't offer the API when the developer attaches the web ACL. The team wants to keep the HTTP API.

What should the developer do?

- A. Attach the web ACL to the Lambda function behind the API
- B. Create the web ACL again in the Region `us-east-1`, then attach it to the API
- C. Add the managed rules to a security group for the API
- D. Put CloudFront in front of the API, and attach the web ACL to it

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** AWS WAF doesn't attach to HTTP APIs, but it protects CloudFront, which can pass requests on to the API. The web ACL for CloudFront is created in `us-east-1`, but creating it there doesn't make an HTTP API a valid target. Lambda functions can't have a web ACL. Security groups filter connections and can't use WAF rules.

</details>

## Question 9

**Domain:** Security
**Topic:** Session duration
**Day:** 8

A pipeline runs with role A and uses it to assume role B. Role B's maximum session duration is 12 hours. This call fails with a message about the requested duration:

```python
sts.assume_role(
    RoleArn="arn:aws:iam::111122223333:role/B",
    RoleSessionName="deploy",
    DurationSeconds=14400,
)
```

What is the reason?

- A. Role chaining limits the session to 1 hour
- B. Sessions longer than 1 hour need an external ID
- C. The trust policy of role B must contain the duration
- D. The duration has to be given in minutes and not in seconds

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** When a role assumes another role, the session can last at most one hour, whatever the second role's own maximum is. An external ID protects third-party access and has no link to duration. The maximum is a setting of the role, and a trust policy isn't needed for it. The parameter is in seconds, as its name says.

</details>

## Question 10

**Domain:** Security
**Topic:** Deleting KMS keys
**Day:** 10

A team wants to remove an old customer managed KMS key. Nobody is sure whether some archived files still depend on it. The team wants to find out without any risk of losing data.

What should the developer do FIRST?

- A. Schedule the key's deletion with a waiting period of 7 days
- B. Disable the key, and watch for failed requests
- C. Rotate the key, and delete the old key material
- D. Remove the alias that points to the key

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** A disabled key can't be used, so anything that depends on it fails visibly, and you can enable the key again at once. A scheduled deletion becomes final if nobody notices the problem within the waiting period. Rotation keeps old key material and doesn't show who uses it. Without the alias, the key still decrypts existing data.

</details>

## Question 11

**Domain:** Development with AWS Services
**Topic:** Asynchronous invocation
**Day:** 3

An Amazon EventBridge rule invokes a Lambda function, which raises an exception every time. The function's retry settings are the defaults, and no destination or dead-letter queue is configured.

What happens to one event?

- A. The function runs once, and the event is discarded
- B. The event returns to the bus until the function succeeds
- C. The function runs three times, and the event is discarded
- D. The function runs three times, and Lambda stores the event in a queue that you can read

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** EventBridge invokes the function asynchronously, so Lambda tries once and then retries two more times. Without a destination or a dead-letter queue, the event is lost after that. An event doesn't go back to the bus, because EventBridge has already delivered it. Lambda's internal queue isn't one that you can read.

</details>

## Question 12

**Domain:** Troubleshooting and Optimization
**Topic:** Refreshing tokens
**Day:** 9

A mobile app signs users in with a Cognito user pool. The settings are the defaults. One hour after signing in, all API calls return 401, and users have to enter their password again. The team wants users to stay signed in for weeks, without tokens that are valid for longer.

What should the app do?

- A. Send the ID token instead of the access token after one hour
- B. Exchange the expired token for credentials at an identity pool
- C. Store the password on the phone, and sign in again each hour
- D. Use the refresh token to get new ID and access tokens

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** ID and access tokens last one hour by default, while the refresh token lasts 30 days and gets new ones without a password. The ID token expires at the same time as the access token. An identity pool doesn't accept an expired token, and its AWS credentials aren't what this API expects. A stored password can be stolen from the phone.

</details>

## Question 13

**Domain:** Security
**Topic:** Hierarchical parameters
**Day:** 11

An application stores its settings in Parameter Store under `/dva/dev/` and `/dva/prod/`. The production function must load all production settings with few calls, and must not be able to read the development settings.

Which TWO steps should the developer take? (Select TWO.)

- A. Call `GetParametersByPath` with the path `/dva/prod`
- B. Call `DescribeParameters`, and filter the names in the code
- C. Store all settings in one environment variable of the function
- D. Limit the role's policy to the parameters under `/dva/prod`
- E. Move the production settings to the advanced tier

<details>
<summary>Answer</summary>

**Answer:** A, D

**Explanation:** Reading by path returns a whole branch of the hierarchy, and an IAM policy can limit the role to that branch. Describing parameters returns their details but not their values, and filtering in code doesn't stop access. An environment variable would copy the settings out of Parameter Store and doesn't limit the role. The advanced tier allows larger values and doesn't separate environments.

</details>

## Question 14

**Domain:** Development with AWS Services
**Topic:** Private APIs
**Day:** 4

A team builds an API that only applications inside its VPC may call. The API must not have an address that can be reached from the internet. The team wants to use Amazon API Gateway.

Which option should the team choose?

- A. An HTTP API with a JWT authoriser for all of the routes
- B. A REST API with a private endpoint and a resource policy
- C. A REST API with an edge-optimised endpoint and API keys
- D. An HTTP API with CORS limited to the applications' domain

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Private endpoints are a feature of REST APIs, and the resource policy says which VPC or VPC endpoint may call the API. An HTTP API is always reachable at a public address, and an authoriser only checks tokens. An edge-optimised endpoint is public too, and API keys don't prove identity. CORS is a rule for browsers and doesn't block other clients.

</details>

## Question 15

**Domain:** Security
**Topic:** Service control policies
**Day:** 8

A role in a member account of AWS Organizations has the `AdministratorAccess` policy and no permissions boundary. Calls to `dynamodb:CreateTable` are denied. The developer finds no deny in any policy of the account.

What is the MOST likely cause?

- A. The role's session has been open for more than 1 hour
- B. The role's trust policy doesn't mention DynamoDB
- C. An SCP doesn't allow the action for this account
- D. The table needs a resource-based policy before it is created

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** An SCP sets the maximum for an account, and it is managed in the organisation, so it isn't visible among the account's own policies, and even an administrator can't exceed it. An expired session gives an error about expired credentials. A trust policy only says who may assume the role. A new table needs no resource-based policy.

</details>

## Question 16

**Domain:** Security
**Topic:** Reading encrypted data
**Day:** 10

A file was encrypted with envelope encryption. The storage holds the encrypted file and an encrypted data key. An application must read the file.

In which order should it work?

- A. Send the encrypted file to KMS `Decrypt`, then store the result next to the data key
- B. Call `GenerateDataKey` again, then decrypt the file with the new plaintext key
- C. Decrypt the file locally with the encrypted data key, then send that key to KMS
- D. Send the encrypted data key to KMS `Decrypt`, then decrypt the file locally with the result

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** KMS decrypts only the small data key, and the application uses the plaintext key to decrypt the file locally. The file itself never goes to KMS and would usually be too large. A newly generated data key is different, so it can't open the old file. The encrypted data key is useless for decryption until KMS has decrypted it.

</details>

## Question 17

**Domain:** Troubleshooting and Optimization
**Topic:** Deleting a security group
**Day:** 12

A developer deletes a Lambda function that was attached to a VPC. A minute later, the developer tries to delete the security group that only this function used:

```text
An error occurred (DependencyViolation) when calling the DeleteSecurityGroup
operation: resource sg-0a1b2c3d has a dependent object
```

What should the developer do?

- A. Wait until Lambda has removed the function's network interfaces, and try again
- B. Delete all inbound and outbound rules of the security group, and try again
- C. Detach the internet gateway from the VPC, and try again
- D. Delete the log group of the function, and try again

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Lambda creates network interfaces for a function in a VPC, and removes them some minutes after the function has been deleted. Until then, they still use the security group. The group's own rules don't stop its deletion. An internet gateway and a log group don't use the security group, so they aren't the dependent object.

</details>

## Question 18

**Domain:** Development with AWS Services
**Topic:** DynamoDB TTL
**Day:** 5

A table stores sessions with a TTL attribute. The attribute is a Number with the correct Unix time in seconds. An application still finds sessions that expired two hours ago and accepts them.

What should the developer do?

- A. Store the expiry time as a String in ISO 8601 format
- B. Compare the expiry time with the current time when reading
- C. Use strongly consistent reads for all session lookups
- D. Store the expiry time in milliseconds instead of seconds

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** TTL deletes items some time after they expire, typically within a few days, so the application must ignore expired ones itself. TTL needs a Number in seconds. A String is ignored, and a value in milliseconds means a date in the far future. A strongly consistent read returns the item too, because it hasn't been deleted yet.

</details>

## Question 19

**Domain:** Security
**Topic:** Private S3 origins
**Day:** 9

An application delivers private reports through CloudFront signed URLs. A tester opens the same files directly at the bucket's S3 address, because an old statement in the bucket policy allows public reads.

Which TWO steps close this gap? (Select TWO.)

- A. Turn on S3 Transfer Acceleration for the bucket
- B. Shorten the expiry of the CloudFront signed URLs
- C. Set up origin access control for the distribution
- D. Turn on default encryption with SSE-S3
- E. Remove public access, and allow only the distribution in the bucket policy

<details>
<summary>Answer</summary>

**Answer:** C, E

**Explanation:** With origin access control, CloudFront signs its requests to the bucket, and the bucket policy can then accept that distribution only. Transfer Acceleration is about upload and download speed. The tester doesn't use a signed URL, so its expiry doesn't matter. S3 decrypts SSE-S3 objects for anyone who may read them, so this encryption doesn't stop public reads.

</details>

## Question 20

**Domain:** Security
**Topic:** KMS conditions
**Day:** 10

A role may use a customer managed key, but only for objects that it reads and writes in Amazon S3. Direct calls to KMS with the same role must be refused.

Which condition should the developer add to the role's permission for the key?

- A. `aws:SecureTransport` with the value `true`
- B. `aws:SourceVpce` with the ID of the S3 endpoint
- C. `kms:ViaService` with the S3 service name for the Region
- D. `kms:EncryptionContext` with the name of the role

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The `kms:ViaService` condition is true only if the request reaches KMS through the named service. The secure transport condition checks for HTTPS, which direct calls use as well. The endpoint condition is about the network path of a request, not about the service that sends it. An encryption context can be set by any direct caller, and S3 doesn't fill it with the role's name.

</details>

## Question 21

**Domain:** Development with AWS Services
**Topic:** Selecting a CLI profile
**Day:** 2

The file `~/.aws/config` contains a `default` profile and a profile called `audit`. A developer wants to run one command with the `audit` profile. The configuration files must stay unchanged, and later commands must use `default` again.

Which TWO commands meet these requirements? (Select TWO.)

- A. `aws configure set profile audit && aws s3 ls`
- B. `aws s3 ls --profile audit`
- C. `aws s3 ls --role-arn audit`
- D. `AWS_PROFILE=audit aws s3 ls`
- E. `AWS_ACCESS_KEY_ID=audit aws s3 ls`

<details>
<summary>Answer</summary>

**Answer:** B, D

**Explanation:** The option `--profile` selects a profile for one command. `AWS_PROFILE` does the same as an environment variable, and written in front of the command it applies to that command only. `aws configure set` writes to the configuration files, which must stay unchanged. `aws s3 ls` has no option called `--role-arn`. `AWS_ACCESS_KEY_ID` expects an access key and not the name of a profile.

</details>

## Question 22

**Domain:** Security
**Topic:** Scopes in Cognito authorisers
**Day:** 9

A REST API uses a Cognito user pool authoriser. The mobile app sends an access token, which is valid and hasn't expired, but API Gateway answers 401. With an ID token, the same request works. The team wants to use access tokens.

What should the developer change?

- A. Add OAuth scopes to the method's authorisation settings
- B. Replace the user pool with an identity pool
- C. Extend the lifetime of the access tokens to one day
- D. Send the refresh token together with the access token

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Without scopes on the method, API Gateway expects an ID token; with scopes, it accepts access tokens that contain one of them. An identity pool gives AWS credentials and doesn't authorise with tokens at this authoriser. The token hasn't expired, so a longer lifetime changes nothing. A refresh token is only for getting new tokens.

</details>

## Question 23

**Domain:** Troubleshooting and Optimization
**Topic:** Reserved concurrency
**Day:** 3

An account has a concurrency limit of 1,000. The function `import` has a reserved concurrency of 50. During a run, only 200 executions are active in the whole account, but calls to `import` fail with 429.

What is the reason?

- A. The account's limit must be higher than 1,000 to use reservations
- B. Provisioned concurrency has to be turned on for a reservation to work
- C. The other functions have taken over the 50 reserved executions
- D. The reservation is also a cap, and `import` has reached 50

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Reserved concurrency guarantees a share and limits the function to it, even if the account has room. The feature works within the account's normal limit. Provisioned concurrency prepares environments to avoid cold starts and isn't a requirement. Other functions can't use executions that are reserved for this one.

</details>

## Question 24

**Domain:** Security
**Topic:** Logging AI requests
**Day:** 13

A developer reviews this function, which sends customer messages to Amazon Bedrock:

```python
def ask(request_id, message):
    logger.info(json.dumps({"requestId": request_id, "message": message}))
    clean = redact(message)
    reply = converse(clean)
    logger.info(json.dumps({"requestId": request_id, "tokens": reply["usage"]}))
    return reply["output"]["message"]["content"][0]["text"]
```

Customers' personal data must not reach the logs. What should the developer change?

- A. Remove the second log line, because it contains token counts
- B. Remove the message from the first log line
- C. Move `redact` into the system prompt of the model
- D. Log the message only after `converse` has returned

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The first line writes the original message before it is cleaned, and the request ID alone is enough to connect the log lines. Token counts contain no personal data and are useful for cost. A model that is asked to remove data has already received it, and the log line would remain. A later log line with the same message exposes the same data.

</details>

## Question 25

**Domain:** Security
**Topic:** Rotating asymmetric keys
**Day:** 10

An application signs documents with an asymmetric KMS key and calls it by the alias `alias/sign`. The company's rules demand a new key every year. Automatic rotation isn't available for this key. The code must not change.

What should the developer do each year?

- A. Import new key material into the existing key
- B. Call `ReEncrypt` for all documents that were signed
- C. Create a new key, and point the alias to it
- D. Change the key's type from asymmetric to symmetric

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Asymmetric keys are rotated manually: the code keeps using the alias while the key behind it changes, and the old key should stay available to verify older signatures. New material can't be put into a key that KMS generated. Re-encryption moves ciphertext between keys and has nothing to do with signatures. A key's type can't be changed after it is created.

</details>

## Question 26

**Domain:** Troubleshooting and Optimization
**Topic:** Stage throttling
**Day:** 4

One account has two REST APIs in the same Region. A load test against the `test` stage of the first API makes production clients of the second API receive 429 responses. The second API's own traffic is normal.

What should the developer do to prevent this?

- A. Set a throttling limit on the `test` stage
- B. Turn on caching for the production API
- C. Raise the Lambda timeout of both of the APIs
- D. Give the production clients an API key without a usage plan

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The account's request limit is shared by all APIs in a Region, so a limit on the test stage leaves room for production. Caching answers some requests without the backend, but they still count as API requests. A longer timeout doesn't change the number of requests. An API key alone neither reserves nor raises capacity.

</details>

## Question 27

**Domain:** Troubleshooting and Optimization
**Topic:** Recursive S3 triggers
**Day:** 6

An S3 event invokes a function for every new object in a bucket. The function makes a smaller copy of the image and saves it in the same bucket. After one upload, the function runs thousands of times.

What should the developer do?

- A. Turn on versioning for the bucket, so that copies are separate
- B. Change the S3 event destination to an SQS FIFO queue
- C. Raise the function's reserved concurrency for the uploads
- D. Save the copies in another bucket that doesn't trigger the function

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Each copy is a new object and starts the function again, so the output must go to a place that sends no event to it. Versioning keeps old versions and doesn't stop events. A FIFO queue isn't supported as an S3 event destination. More concurrency would make the loop run faster.

</details>

## Question 28

**Domain:** Security
**Topic:** Bucket policies for endpoints
**Day:** 12

A bucket has this statement in its policy. An administrator with full S3 permissions tries to open an object in the AWS console from the office and is refused:

```json
{
  "Effect": "Deny",
  "Principal": "*",
  "Action": "s3:GetObject",
  "Resource": "arn:aws:s3:::amzn-s3-demo-bucket/*",
  "Condition": { "StringNotEquals": { "aws:SourceVpce": "vpce-0abc" } }
}
```

What explains the result?

- A. The administrator's policy must also name the bucket's ARN
- B. The request doesn't come through the endpoint, so the deny applies
- C. The statement gives access only to roles, not to administrators
- D. The endpoint policy of `vpce-0abc` refuses the administrator's request

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The console request from the office doesn't pass through the endpoint, so the condition is met and the explicit deny beats every allow. A more specific allow can't change that. The principal is everyone, without a difference between roles and users. The endpoint's own policy isn't even evaluated, because the request takes another path.

</details>

## Question 29

**Domain:** Security
**Topic:** Human approval for agents
**Day:** 13

An AWS Step Functions workflow runs an agent's tool calls. Before a customer account is deleted, an employee must approve. Approval may take two days, and the workflow must not poll or pay for waiting compute.

How should the developer build this step?

- A. A Lambda function that checks a table each minute until the answer arrives
- B. A second model that reviews the request and approves it
- C. A task with a callback token, which the approval page returns
- D. A fixed wait of two days, followed by the deletion

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** With a callback, the workflow pauses until something returns the task token, so nothing runs while the employee decides. A function that checks each minute is polling. A second model isn't a person, and a prompt can influence it too. After a fixed wait, the account would be deleted without any approval.

</details>

## Question 30

**Domain:** Security
**Topic:** Generating least-privilege policies
**Day:** 8

An application's role has used a policy with `"Action": "*"` for six months. Nobody remembers which permissions the application needs. CloudTrail has recorded its activity. The developer wants a first draft of a narrow policy with the LEAST effort.

What should the developer use?

- A. IAM Access Analyzer policy generation
- B. IAM Access Analyzer policy validation
- C. The IAM policy simulator with every action
- D. A permissions boundary with the same policy

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Policy generation drafts a policy from the role's past activity in CloudTrail, which the developer can then review and narrow. Validation points out errors and broad statements but doesn't know what the application used. The simulator shows whether an action would be allowed, and here every action is. A boundary that allows everything limits nothing.

</details>
