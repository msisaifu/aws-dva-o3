# Day 11: Secrets, sensitive data and logging

## Question 1

**Domain:** Development with AWS Services
**Topic:** Parameter hierarchies
**Day:** 11

An application stores about 30 settings for each environment in Parameter Store, with names such as `/dva/prod/db-url` and `/dva/test/db-url`. At startup, it should load all the settings of one environment with as little code as possible.

Which operation should the application use?

- A. `GetParameter`, called once for each setting
- B. `GetParametersByPath` with the environment's path
- C. `DescribeParameters` with a filter on the parameter type
- D. `GetSecretValue` with the environment's path

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** `GetParametersByPath` reads a whole branch of the hierarchy, and an IAM policy can also limit a role to that branch. Calling `GetParameter` for each setting means about 30 calls and a list of names to maintain. `DescribeParameters` returns information about parameters but not their values. `GetSecretValue` belongs to Secrets Manager and reads one secret at a time.

</details>

## Question 2

**Domain:** Troubleshooting and Optimization
**Topic:** SecureString parameters
**Day:** 11

A function reads a `SecureString` parameter. The call succeeds, but the login to the partner's service fails, and the value looks like a long, random text.

```python
value = ssm.get_parameter(Name="/dva/prod/partner-key")["Parameter"]["Value"]
```

What should the developer do?

- A. Decode the value from Base64 before it is used
- B. Change the parameter to the advanced tier
- C. Add the `kms:Encrypt` permission to the function's role
- D. Add `WithDecryption=True` to the call

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Parameter Store returns the ciphertext of a `SecureString` unless the caller asks for decryption. Decoding Base64 only gives the encrypted bytes. The advanced tier allows larger values and doesn't change how they are returned. `kms:Encrypt` is for writing; reading with a key of your own needs `kms:Decrypt`.

</details>

## Question 3

**Domain:** Security
**Topic:** CloudTrail event history
**Day:** 11

A manager asks who deleted a DynamoDB table 120 days ago. The account has never had a CloudTrail trail, and the event history doesn't show the call. The company wants to be able to answer such questions for the past two years in future.

What should the developer do?

- A. Create a trail that delivers events to an S3 bucket, and keep them for two years
- B. Set the retention period of the CloudTrail event history to two years
- C. Set the retention period of the application's log groups to two years
- D. Turn on DynamoDB Streams, and keep the stream records for two years

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The event history covers only 90 days, and a trail keeps events in S3 for as long as the company wants. The period of the event history can't be changed. Application logs show what the application did, not who called an AWS API. A stream holds changes to items for 24 hours, and it doesn't record who deleted the table.

</details>

## Question 4

**Domain:** Development with AWS Services
**Topic:** CLI pagination
**Day:** 2

A script lists the objects of a very large bucket with the AWS CLI. The command sometimes fails because single API calls time out. The script still needs the complete list.

What should the developer add to the command?

- A. `--no-paginate`
- B. `--max-items` with a small value
- C. `--page-size` with a small value
- D. `--starting-token` with the last object's key

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** A smaller `--page-size` asks for fewer items in each API call, while the CLI still returns the whole list. `--no-paginate` returns only the first page. `--max-items` cuts the output, so the list is incomplete. `--starting-token` continues from a token of an earlier command, and an object key isn't such a token.

</details>

## Question 5

**Domain:** Security
**Topic:** Secrets in machine images
**Day:** 11

A team builds an AMI that contains a configuration file with a database password. The AMI is shared with several accounts. A security review asks for a design in which the image contains no secret, and in which a password change needs no new image.

What should the team do?

- A. Encrypt the AMI's snapshots with a customer managed KMS key
- B. Delete the file in the last step of the image build
- C. Set the file's permissions so that only the root user can read it
- D. Read the password from Secrets Manager when the application starts

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Fetching the password at startup keeps it out of the image, and a new password works without a new build. Encrypted snapshots still contain the file, and everybody who may launch the image gets it. If the file is deleted during the build, the application has no password at all. File permissions don't help, because whoever launches the instance can become root.

</details>

## Question 6

**Domain:** Development with AWS Services
**Topic:** Ephemeral storage
**Day:** 3

A Lambda function downloads a 2 GB video from Amazon S3 to `/tmp` before it processes it. It fails with `No space left on device`. The function uses the default settings for storage and has 4,096 MB of memory.

What should the developer do?

- A. Increase the function's memory to 10,240 MB
- B. Increase the function's ephemeral storage
- C. Add a layer to the function to hold the file
- D. Increase the function's timeout

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The directory `/tmp` has 512 MB by default, and ephemeral storage can be raised to 10,240 MB. Memory is a separate setting, and more of it doesn't enlarge the disk. A layer holds libraries and files that are fixed when it is published, not downloads. A longer timeout would only let the function wait longer before the same error.

</details>

## Question 7

**Domain:** Security
**Topic:** Dynamic references
**Day:** 11

A CloudFormation template creates an RDS database. The master password is stored in the Secrets Manager secret `dva/db`, under the key `password`. It must not appear in the template or in the stack's parameters.

Which value should the developer use for `MasterUserPassword`?

- A. `!Ref DbPassword`, with a parameter that has a default value
- B. `!GetAtt dva/db.password`
- C. `{{resolve:secretsmanager:dva/db:SecretString:password}}`
- D. `{{resolve:ssm:dva/db:password}}`

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** A dynamic reference makes CloudFormation read the value from Secrets Manager during the deployment, so the template holds only the secret's name. A parameter with a default value puts the password into the template. `!GetAtt` reads attributes of resources in the same template, not the content of a secret. The `ssm` reference reads plain parameters from Parameter Store, where this secret isn't stored.

</details>

## Question 8

**Domain:** Development with AWS Services
**Topic:** Correlation IDs
**Day:** 11

A request goes through API Gateway, a Lambda function, an SQS queue and a second Lambda function. Both functions log their own request ID. When an order fails in the second function, the team can't find the lines in the first function's log that belong to it.

What should the developer do?

- A. Create a correlation ID at the entrance, pass it on in the message, and log it everywhere
- B. Write the logs of both functions to the same log group, with the same retention period
- C. Log the complete event in both functions
- D. Use the AWS request ID of the second function in both logs

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** An AWS request ID covers a single invocation, so the workflow needs one ID of its own that travels with the message. A shared log group puts the lines in one place, but nothing connects them. Logging complete events can expose personal data and still gives no shared field to search for. The second function's request ID doesn't exist yet when the first function runs.

</details>

## Question 9

**Domain:** Troubleshooting and Optimization
**Topic:** Log retention
**Day:** 11

An application writes 3 GB of logs a day to a log group with the default settings. The log group has existed for 400 days. The developer now sets a retention period of 14 days.

About how much log data was stored before the change, and how much remains in the long run? Ignore compression.

- A. 270 GB before, and 42 GB in the long run
- B. 1,200 GB before, and 42 GB in the long run
- C. 1,200 GB before, and 1,158 GB in the long run
- D. 270 GB before, and 228 GB in the long run

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Log groups keep data indefinitely by default, so 400 days at 3 GB make 1,200 GB. With a retention period of 14 days, about 14 x 3 = 42 GB remain. The figure of 270 GB assumes a default of 90 days, which is the period of the CloudTrail event history. The figures of 1,158 GB and 228 GB subtract 14 days of logs instead of keeping them.

</details>

## Question 10

**Domain:** Troubleshooting and Optimization
**Topic:** API Gateway integration errors
**Day:** 4

A REST API returns 500 for each call to a new method. The function's log group shows no new entries. The execution log of the API contains:

```text
Execution failed due to configuration error:
Invalid permissions on Lambda function
```

What should the developer do?

- A. Add `lambda:InvokeFunction` to the function's execution role
- B. Return a string in the `body` field of the function's response
- C. Increase the integration timeout of the method
- D. Allow API Gateway to invoke the function in the function's resource-based policy

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** API Gateway needs permission to invoke the function, and that belongs in the function's resource-based policy. The execution role controls what the function may do after it has started. A wrong response format gives a 502, and the function would have written log entries. A timeout would give a 504, not a permissions message.

</details>

## Question 11

**Domain:** Security
**Topic:** Preventing leaked secrets
**Day:** 11

A developer committed a `.env` file with a test password. The password was already replaced. The team now wants to make it unlikely that somebody commits a secret again.

Which steps help to prevent this? (Select TWO.)

- A. Encrypt the repository with a customer managed KMS key
- B. Add `.env` to the `.gitignore` file
- C. Delete the file in a new commit after each mistake
- D. Turn on CloudTrail data events for the repository
- E. Add secret scanning to the pipeline

<details>
<summary>Answer</summary>

**Answer:** B, E

**Explanation:** With an entry in `.gitignore`, Git doesn't pick up the `.env` file, and secret scanning finds secrets that reach the code by another way. Encryption at rest doesn't stop a commit, and everybody with access to the repository still reads plain text. Deleting a file afterwards leaves it in the history. CloudTrail records AWS API calls and prevents nothing.

</details>

## Question 12

**Domain:** Development with AWS Services
**Topic:** DynamoDB TTL
**Day:** 5

A table stores sessions that should be deleted one hour after they are created. TTL is turned on for the attribute `expiresAt`, but no session has disappeared for two weeks. A typical item contains:

```json
{ "sessionId": "s-81", "userId": "u-42", "expiresAt": 1767229200000 }
```

What is the cause?

- A. TTL works only when `expiresAt` is the sort key of the table
- B. The value is a number, but TTL needs an ISO 8601 string
- C. The value is in milliseconds, but TTL expects seconds
- D. TTL deletes items only in tables with streams turned on

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** TTL reads the number as Unix time in seconds, so a value in milliseconds means a date tens of thousands of years from now. The TTL attribute can be any attribute of the item and doesn't have to be a key. It must be a Number, so a string wouldn't work. Streams can record the deletions, but TTL doesn't need them.

</details>

## Question 13

**Domain:** Security
**Topic:** Reading a CloudTrail record
**Day:** 11

A developer finds this shortened record in CloudTrail:

```json
{
  "eventTime": "2026-11-03T02:14:09Z",
  "eventSource": "dynamodb.amazonaws.com",
  "eventName": "DeleteTable",
  "userIdentity": {
    "type": "AssumedRole",
    "arn": "arn:aws:sts::111122223333:assumed-role/ReportReader/nightly-job"
  },
  "sourceIPAddress": "203.0.113.20",
  "errorCode": "AccessDenied"
}
```

What does the record show?

- A. A session of the role `ReportReader` tried to delete a table and was refused
- B. The IAM user `nightly-job` deleted a table with the role `ReportReader`
- C. A session of the role `ReportReader` deleted a table, and then lost its access
- D. The DynamoDB service refused to let anybody assume the role `ReportReader`

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The identity is a session of the role `ReportReader`, and the error code says that the `DeleteTable` call was denied, so the table still exists. The last part of the ARN, `nightly-job`, is the name of the session and not an IAM user. CloudTrail records failed calls too, so a record isn't proof that the action happened. Assuming the role worked, because the call was made with the role's credentials.

</details>

## Question 14

**Domain:** Troubleshooting and Optimization
**Topic:** Lambda log levels
**Day:** 11

A Python Lambda function uses the JSON log format and the standard `logging` module, and doesn't set a log level in its code. It writes many INFO lines, which make its logs expensive. In production, the team wants to keep only warnings and errors from the application. The code must not be changed.

What should the developer do?

- A. Create a metric filter that matches only warnings and errors
- B. Set the function's application log level to `WARN`
- C. Set the log group's retention period to 1 day
- D. Create a data protection policy that masks the INFO lines

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** With the JSON log format, Lambda filters application logs by level before they are sent to CloudWatch Logs, and the level is a setting of the function. A metric filter counts matching lines, but all lines are still stored. A shorter retention period deletes errors as well and doesn't reduce the lines that are ingested. A data protection policy hides sensitive values and doesn't remove lines.

</details>

## Question 15

**Domain:** Security
**Topic:** Output encoding
**Day:** 11

Users of a web shop can write product reviews. A tester saves a review that contains a `<script>` element. When other users open the product page, the script runs in their browsers. Reviews may contain characters such as `<` legitimately.

What is the BEST fix?

- A. Encrypt the reviews with AWS KMS before they are stored
- B. Require users to sign in before they read the reviews
- C. Limit the length of a review with a request model in API Gateway
- D. Encode the reviews for HTML when the page displays them

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Encoding for HTML makes the browser show the characters as text instead of running them, and the reviews keep their content. Encrypted text is decrypted again before it is displayed, so the script would still run. Signed-in readers would be attacked in the same way. A short script fits within a length limit.

</details>

## Question 16

**Domain:** Security
**Topic:** Encryption context
**Day:** 10

An application encrypts records with KMS and uses this encryption context:

```json
{ "table": "patients", "email": "patient@example.com" }
```

A reviewer says that personal data can be read by people who have no access to the key. Why is the reviewer right?

- A. The encryption context is stored unencrypted in the key policy
- B. KMS returns the encryption context to every caller of `DescribeKey`
- C. The encryption context appears in plain text in CloudTrail
- D. The encryption context is removed from the ciphertext when the key rotates

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** An encryption context isn't secret, and CloudTrail writes it to the log entries of the KMS calls, so it should contain only values such as a record ID. The key policy doesn't store the contexts that callers use. `DescribeKey` returns details of the key, not of earlier requests. Rotation changes the key material and has no effect on the context.

</details>

## Question 17

**Domain:** Security
**Topic:** Managed rotation
**Day:** 11

A team creates an Amazon RDS database. Its master password must rotate automatically, and nobody wants to write, deploy or maintain rotation code.

Which solution has the LEAST operational overhead?

- A. Let RDS manage the master password in Secrets Manager
- B. Store the password in Secrets Manager with a Lambda rotation function
- C. Store the password as a `SecureString` parameter in the advanced tier
- D. Store the password in Parameter Store, and change it with a scheduled Lambda function

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** With managed rotation, the service that owns the secret rotates it, so there is no Lambda function at all. A rotation function also works, but it has to be deployed and maintained. Parameter Store doesn't rotate values in any tier. A scheduled function is exactly the kind of code that the team wants to avoid.

</details>

## Question 18

**Domain:** Development with AWS Services
**Topic:** FIFO deduplication
**Day:** 6

A producer sends orders to an SQS FIFO queue and uses the order ID as the deduplication ID. After a network failure, the producer sends an order again 8 minutes after the first attempt. The order is processed twice.

What should the developer do?

- A. Use the same message group ID for all of the orders
- B. Make the consumer check whether the order ID was already processed
- C. Turn on content-based deduplication for the queue
- D. Replace the queue with a standard queue that has a dead-letter queue

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** A FIFO queue removes duplicates only within 5 minutes, so an idempotent consumer has to catch a later one. A single message group affects the order of messages, not duplicates. Content-based deduplication creates the ID from the body and has the same 5-minute window. A standard queue doesn't remove duplicates at all.

</details>

## Question 19

**Domain:** Development with AWS Services
**Topic:** Choosing a parameter tier
**Day:** 11

An application needs a JSON configuration document of 6 KB. It contains no secrets, changes about once a month, and must be stored as one value. The company wants the lowest cost and no custom code to split the value.

Where should the developer store the document?

- A. In a standard parameter in Parameter Store
- B. In a secret in Secrets Manager
- C. In an environment variable of the Lambda function
- D. In an advanced parameter in Parameter Store

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** An advanced parameter holds up to 8 KB and costs less than a secret. A standard parameter ends at 4 KB, so the document doesn't fit. Secrets Manager accepts up to 64 KB, but it charges more for each secret, and nothing here needs rotation. All environment variables of a function together may have only 4 KB.

</details>

## Question 20

**Domain:** Security
**Topic:** Injection
**Day:** 11

A function reads orders with PartiQL. A tester sends a customer ID that contains quotation marks and receives the orders of all customers.

```python
result = dynamodb.execute_statement(
    Statement=f"SELECT * FROM Orders WHERE customerId = '{customer_id}'"
)
```

What should the developer change?

- A. Encrypt the table with a customer managed KMS key
- B. Return a general error message when the query fails
- C. Use a `?` in the statement, and pass the ID in `Parameters`
- D. Move the statement to an environment variable of the function

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** When the ID is passed in `Parameters`, DynamoDB treats it only as a value, so it can't change the statement. Encryption at rest has no effect on a query that the function is allowed to run. A general error message is good practice, but this query succeeds. The place where the statement is stored doesn't matter as long as the ID is joined to the text.

</details>

## Question 21

**Domain:** Development with AWS Services
**Topic:** Capacity of a filtered Scan
**Day:** 5

A report scans a whole DynamoDB table of 40 MB with default settings. A filter expression removes most of the items, and only 2 MB of data is returned.

About how many read capacity units does the complete Scan consume? (1 MB = 1,024 KB)

- A. 256
- B. 512
- C. 10,240
- D. 5,120

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** A Scan is charged for all the data that it reads, before the filter. That is 40 x 1,024 / 4 = 10,240 units of 4 KB, and eventually consistent reads, the default, cost half: 5,120. The result 10,240 would be right for strongly consistent reads. The results 256 and 512 count only the 2 MB that remain after the filter.

</details>

## Question 22

**Domain:** Security
**Topic:** Sensitive data in logs
**Day:** 11

A payment function contains this line:

```python
print(f"Payment request: {json.dumps(event)}")
```

The event includes a card number, an access token and an order ID. Support staff search the logs by order ID. The logs must contain no sensitive data, and searching should become easier.

Which changes should the developer make? (Select TWO.)

- A. Log only chosen fields, such as the order ID and the request ID
- B. Encrypt the log group with a customer managed KMS key
- C. Encode the event with Base64 before it is logged
- D. Write each log entry as a JSON object with named fields
- E. Send the line to a second log group with a shorter retention period

<details>
<summary>Answer</summary>

**Answer:** A, D

**Explanation:** Logging identifiers instead of the whole event keeps the card number and the token out of the log, and JSON entries can be searched by field. A KMS key protects stored data, but everybody who may read the log group still sees plain text. Base64 isn't encryption, and anybody can decode it. A second log group is one more place that holds the sensitive data.

</details>

## Question 23

**Domain:** Security
**Topic:** Temporary credentials
**Day:** 8

A developer calls `AssumeRole` and copies the result into a terminal:

```bash
export AWS_ACCESS_KEY_ID=ASIAEXAMPLE
export AWS_SECRET_ACCESS_KEY=exampleSecret
aws s3 ls
```

The command fails with `InvalidAccessKeyId`, although the credentials were issued a minute ago.

What is the MOST likely cause?

- A. The session token wasn't set
- B. The role's trust policy doesn't name the developer
- C. The role lacks permission to list buckets
- D. The access key needs a few hours before it becomes active

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Temporary credentials have three parts, and requests without the session token are rejected, so `AWS_SESSION_TOKEN` must be set too. If the trust policy didn't allow the developer, `AssumeRole` itself would have failed. A missing permission would give an access denied error, not one about the key. Temporary credentials work as soon as they are issued.

</details>

## Question 24

**Domain:** Troubleshooting and Optimization
**Topic:** Metric filter patterns
**Day:** 11

A function writes JSON logs like this one:

```json
{"level": "ERROR", "requestId": "8f1c2f5e", "action": "createOrder", "error": "PaymentTimeout"}
```

A metric should count errors of the action `createOrder` only, and not errors of other actions.

Which filter pattern should the developer use?

- A. `{ $.level = "ERROR" }`
- B. `{ ($.level = "ERROR") && ($.action = "createOrder") }`
- C. `{ ($.level = "ERROR") || ($.action = "createOrder") }`
- D. `fields level, action | filter level = "ERROR"`

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Both conditions must be true, so the pattern joins them with `&&`. A pattern that checks only the level also counts errors of other actions. With `||`, each successful `createOrder` line would be counted as well. The text that begins with `fields` is a Logs Insights query, which a metric filter doesn't accept.

</details>

## Question 25

**Domain:** Security
**Topic:** Dependency scanning
**Day:** 11

A company has 80 Lambda functions with third-party packages. It wants to know when a function contains a package with a published vulnerability, including vulnerabilities that become known after the deployment. The functions' pipelines must not be changed.

Which service should the developer turn on?

- A. AWS WAF with managed rule groups
- B. AWS CloudTrail with Lambda data events
- C. Amazon Inspector with Lambda scanning
- D. CloudWatch Logs with a data protection policy

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Amazon Inspector scans the packages of Lambda functions and checks them again when new vulnerabilities are published, without a step in the pipeline. AWS WAF filters web requests and doesn't look into a function's code. CloudTrail data events record who invoked a function. A data protection policy finds sensitive data in logs, not weak packages.

</details>

## Question 26

**Domain:** Security
**Topic:** AWS WAF
**Day:** 9

A web ACL protects a busy REST API. A developer wants to add a managed rule group against SQL injection, but some valid requests contain text that looks like SQL. No customer may be blocked by mistake during the introduction.

What should the developer do FIRST?

- A. Add the rule group in Block mode with a rate-based rule
- B. Attach the rule group to the function's security group
- C. Create the rule group in `us-east-1` and wait for a day
- D. Add the rule group in Count mode and look at the matches

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** In Count mode, WAF only records which requests would match, so the developer can exclude false matches before anything is blocked. Block mode would refuse valid requests at once, and a rate-based rule doesn't change that. Security groups filter by port and source and can't hold WAF rules. The Region `us-east-1` is needed for CloudFront, and waiting there shows nothing about this API's requests.

</details>

## Question 27

**Domain:** Security
**Topic:** Generating data keys in advance
**Day:** 10

A setup service prepares 1,000 storage containers, each with its own data key. Another service encrypts the content weeks later. The setup service must never see a data key that could decrypt content.

Which KMS operation should the setup service call?

- A. `GenerateDataKeyWithoutPlaintext`
- B. `GenerateDataKey`
- C. `Encrypt` with a random value from the service
- D. `CreateKey` for each container

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** `GenerateDataKeyWithoutPlaintext` returns only the encrypted data key, and the second service calls `Decrypt` when it needs the key. `GenerateDataKey` also returns the plaintext key to the setup service. If the service creates a random value and passes it to `Encrypt`, it has seen that value. `CreateKey` creates KMS keys and not data keys, with a monthly fee for each of the 1,000.

</details>

## Question 28

**Domain:** Troubleshooting and Optimization
**Topic:** Data protection policies
**Day:** 11

A developer creates a CloudWatch Logs data protection policy that masks email addresses in a log group. Support staff, who don't have `logs:Unmask`, see masked addresses in today's log events, but they can still read addresses in events from last week.

What is the reason?

- A. The staff need an explicit deny for `logs:Unmask`
- B. The policy masks only data that arrives after it was created
- C. Masking works only in log groups that use a customer managed KMS key
- D. Older events are masked after the log group's retention period ends

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Sensitive data is detected when log events are ingested, so events from before the policy stay as they were. Without `logs:Unmask`, the staff already can't see the original of masked data, and today's events prove it. Masking doesn't depend on the log group's KMS key. At the end of the retention period, events are deleted, not masked.

</details>

## Question 29

**Domain:** Security
**Topic:** Cross-account secrets
**Day:** 11

A role in account A must read a secret in account B. The secret is encrypted with a customer managed key in account B. The role's IAM policy in account A already allows `secretsmanager:GetSecretValue` on the secret and `kms:Decrypt` on the key.

Which steps are still needed in account B? (Select TWO.)

- A. Copy the secret to another Region with replication
- B. Allow the role in the secret's resource policy
- C. Encrypt the secret with `aws/secretsmanager` instead
- D. Allow the role to use the key in the key policy
- E. Turn on automatic rotation for the secret

<details>
<summary>Answer</summary>

**Answer:** B, D

**Explanation:** Cross-account access needs an allow on both sides, so account B must open the secret through its resource policy and the key through its key policy. Replication copies a secret to other Regions in the same account. The AWS managed key `aws/secretsmanager` can't be used from another account. Rotation changes the value and doesn't give anybody access.

</details>

## Question 30

**Domain:** Troubleshooting and Optimization
**Topic:** Rotation and cached secrets
**Day:** 11

A Lambda function caches a database password outside the handler for one hour. Secrets Manager rotates the password every 30 days, and the old password stops working at once. After each rotation, some invocations fail to log in for up to an hour. The number of calls to Secrets Manager must stay low.

What should the developer do?

- A. Remove the cache, and read the secret in each invocation
- B. Increase the time between two rotations to 90 days
- C. Read the secret again when a login fails, and retry once
- D. Publish a new version of the function after each rotation

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** A failed login is a sign that the cached password is out of date, so refreshing it at that moment repairs the problem with a single extra call. Without a cache, each invocation would call Secrets Manager. Fewer rotations make the failures rarer but don't remove them. A new version after each rotation is extra work, and invocations would still fail until it is released.

</details>
