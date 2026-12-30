# Day 10: Encryption and key management

## Question 1

**Domain:** Security
**Topic:** Encryption in transit
**Day:** 10

A developer adds this statement to an Amazon S3 bucket policy:

```json
{
  "Effect": "Deny",
  "Principal": "*",
  "Action": "s3:*",
  "Resource": [
    "arn:aws:s3:::amzn-s3-demo-bucket",
    "arn:aws:s3:::amzn-s3-demo-bucket/*"
  ],
  "Condition": { "Bool": { "aws:SecureTransport": "false" } }
}
```

What is the effect of the statement?

- A. Uploads are rejected unless they ask for SSE-KMS encryption
- B. Requests that arrive over plain HTTP are rejected
- C. All requests from outside the account are rejected
- D. Objects stored without encryption can no longer be read

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The condition key is false when a request doesn't use TLS, so the statement denies plain HTTP and leaves HTTPS requests to the other policies. It says nothing about encryption at rest, so neither the SSE-KMS setting of an upload nor the way an object is stored matters. The principal covers everybody, but the condition looks at the connection and not at the caller's account.

</details>

## Question 2

**Domain:** Security
**Topic:** Client-side encryption
**Day:** 10

A health company stores patient files in Amazon S3. A contract says that S3 may receive only ciphertext, so the plaintext must never leave the company's application.

Which approaches meet this requirement? (Select TWO.)

- A. Encrypt each file with the AWS Encryption SDK before the upload
- B. Upload over HTTPS to a bucket that uses SSE-KMS with a customer managed key
- C. Upload over HTTPS to a bucket that uses SSE-S3 default encryption
- D. Encrypt each file locally with a data key from KMS before the upload
- E. Turn on DSSE-KMS so that S3 applies two layers of encryption

<details>
<summary>Answer</summary>

**Answer:** A, D

**Explanation:** Both approaches are client-side encryption: the application encrypts the data first, so S3 receives and stores only ciphertext. The AWS Encryption SDK does the envelope encryption for you, and with a data key you do the same work yourself. SSE-KMS, SSE-S3 and DSSE-KMS are all server-side: S3 receives the plaintext and encrypts it afterwards. HTTPS protects the data only while it travels.

</details>

## Question 3

**Domain:** Security
**Topic:** Types of KMS key
**Day:** 10

Objects in a bucket are encrypted with SSE-KMS and the AWS managed key `aws/s3`. A role in a partner account must now read them. The bucket policy and the partner's IAM policy already allow `s3:GetObject`.

What should the developer do about the encryption?

- A. Add the partner's role to the key policy of the AWS managed key
- B. Create a grant on the AWS managed key for the partner's role
- C. Turn on S3 Bucket Keys so that the partner doesn't need KMS
- D. Encrypt the objects with a customer managed key that the partner may use

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Only a customer managed key allows use from another account, because you can edit its key policy. The policy of an AWS managed key can't be changed, and such a key can't be shared through a grant of your own. S3 Bucket Keys reduce the number of KMS requests but don't remove the need for permission on the key.

</details>

## Question 4

**Domain:** Development with AWS Services
**Topic:** API operations and permissions
**Day:** 1

An application checks the size of an object with the S3 `HeadObject` operation before it downloads the file. The role follows least privilege.

Which permission does the `HeadObject` call need?

- A. `s3:HeadObject` on the object
- B. `s3:ListBucket` on the object
- C. `s3:GetObject` on the object
- D. `s3:GetBucketLocation` on the bucket

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The names of API operations and permissions don't always match, and `HeadObject` is authorised through `s3:GetObject`. There is no IAM action called `s3:HeadObject`. `s3:ListBucket` applies to the bucket and allows listing, not reading an object's metadata. The bucket's location has nothing to do with this call.

</details>

## Question 5

**Domain:** Security
**Topic:** Deleting KMS keys
**Day:** 10

A developer finds a customer managed KMS key that seems to be unused. Nobody is sure whether old backups were encrypted with it. The key must not be usable from today, but the step must be easy to reverse at any time.

What should the developer do?

- A. Schedule the key for deletion with a 30-day waiting period
- B. Disable the key
- C. Rotate the key on demand, so that the old key material is no longer valid
- D. Delete the alias that points to the key

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** A disabled key can't be used, and it can be enabled again whenever somebody needs it. A scheduled deletion can be cancelled only during the waiting period, and afterwards everything encrypted with the key is lost. Rotation keeps the old key material, so the key continues to work. Without its alias, the key can still be used through its ID or ARN.

</details>

## Question 6

**Domain:** Security
**Topic:** Key rotation
**Day:** 10

A compliance rule says that the key material behind an application's encryption key must be rotated automatically every 90 days. The application uses the key's ARN in its configuration, which must not change.

Which solution meets these requirements?

- A. Use an AWS managed key and set its rotation period to 90 days
- B. Use a customer managed key and replace it with a new key every 90 days
- C. Use a symmetric customer managed key with a rotation period of 90 days
- D. Use an asymmetric customer managed key with automatic rotation every 90 days

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Automatic rotation of a symmetric customer managed key can be set from 90 to 2,560 days, and the key keeps its ID and ARN. AWS managed keys rotate every year, and you can't change that. A new key has a new ARN, and replacing it by hand isn't automatic. Automatic rotation isn't available for asymmetric keys.

</details>

## Question 7

**Domain:** Development with AWS Services
**Topic:** Incomplete CLI output
**Day:** 2

A bucket holds 42,000 objects. A script should save all of their keys, but the file always contains exactly 1,000:

```bash
aws s3api list-objects-v2 --bucket amzn-s3-demo-bucket \
  --no-paginate --query "Contents[].[Key]" --output text > keys.txt
```

What should the developer do?

- A. Remove `--no-paginate`
- B. Replace `--no-paginate` with `--max-items 1000`
- C. Replace `--output text` with `--output json`
- D. Add `s3:ListAllMyBuckets` to the permissions of the script

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The CLI follows all pages by default, but `--no-paginate` makes it stop after the first one, and one page of this operation holds up to 1,000 keys. `--max-items 1000` also limits the output to 1,000 keys. Changing `--output text` to `--output json` changes only the format. The permission `s3:ListAllMyBuckets` is for listing buckets, and a missing permission would cause an error instead of a short list.

</details>

## Question 8

**Domain:** Security
**Topic:** ACM certificates
**Day:** 10

A team runs its own web server on a virtual machine outside AWS. It wants to use a public TLS certificate from AWS Certificate Manager (ACM) on that server.

What should the team do?

- A. Request the certificate in `us-east-1`, then download its private key
- B. Request the certificate with email validation instead of DNS validation
- C. Encrypt the certificate with a customer managed KMS key
- D. Request a public certificate that is exportable

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** ACM lets you export the certificate and its private key only if you asked for an exportable public certificate. The Region `us-east-1` matters for CloudFront and doesn't make a private key available. The validation method proves control of the domain, and has no effect on exporting. Encrypting a file with KMS doesn't release a key that ACM keeps.

</details>

## Question 9

**Domain:** Troubleshooting and Optimization
**Topic:** ACM renewal
**Day:** 10

A public ACM certificate was issued with DNS validation and renewed without problems for two years. This time ACM reports that the renewal needs attention. Last month, an engineer tidied up the domain's DNS zone.

What is the MOST likely fix?

- A. Import the expired certificate into ACM again
- B. Restore the validation record in the DNS zone
- C. Move the certificate to the Region `us-east-1`
- D. Turn on automatic rotation for the certificate's KMS key

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** ACM renews a DNS-validated certificate only while its validation record exists, and the clean-up probably removed it. Importing the old certificate keeps the old expiry date and ends managed renewal. The Region `us-east-1` is needed for CloudFront, but it plays no part in renewal. Rotating a KMS key doesn't renew a TLS certificate.

</details>

## Question 10

**Domain:** Troubleshooting and Optimization
**Topic:** SQS events in Lambda
**Day:** 3

An SQS queue triggers a Lambda function. Producers send messages such as `{"orderId": "42"}`. The function fails with `TypeError: string indices must be integers`:

```python
def handler(event, context):
    for record in event["Records"]:
        order_id = record["body"]["orderId"]
        process(order_id)
```

What should the developer change?

- A. Read the value from `record["Sns"]["Message"]` instead
- B. Decode the value with `urllib.parse.unquote_plus` first
- C. Parse `record["body"]` with `json.loads` first
- D. Read the value from `event["detail"]["orderId"]` instead

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** SQS delivers the message body as a string, so the function must turn it into an object with `json.loads` before it can read a field. The `Sns` field exists only when SNS invokes the function directly. URL decoding is for S3 object keys. The `detail` field belongs to EventBridge events.

</details>

## Question 11

**Domain:** Troubleshooting and Optimization
**Topic:** Uploads with SSE-KMS
**Day:** 10

A Lambda function uploads small files to a bucket whose default encryption is SSE-KMS with a customer managed key. Its log shows:

```text
AccessDenied when calling the PutObject operation: User:
arn:aws:sts::111122223333:assumed-role/uploader/uploader is not authorized
to perform: kms:GenerateDataKey on resource: arn:aws:kms:...:key/1234abcd-...
```

The role already allows `s3:PutObject` on the bucket's objects, and the key policy lets the account use IAM policies.

What should the developer do?

- A. Allow `kms:GenerateDataKey` on the key in the role's policy
- B. Allow `kms:Encrypt` on all keys in the function's resource-based policy
- C. Call `GenerateDataKey` in the code before each upload
- D. Turn on S3 Bucket Keys, so that uploads don't need KMS permissions

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** S3 asks KMS for a data key for the caller when it encrypts a new object, so the role needs `kms:GenerateDataKey` on that key. A function's resource-based policy controls who may invoke the function, not what the function may do. The code doesn't have to call KMS, because S3 does that. Bucket Keys reduce the number of KMS requests, but the permission is still required.

</details>

## Question 12

**Domain:** Security
**Topic:** Envelope encryption
**Day:** 10

An application calls `GenerateDataKey` and encrypts a large report locally with the result. The report must stay readable later, and a stolen copy of the storage must be useless without access to KMS.

What should the application do after encrypting the report? (Select TWO.)

- A. Store the plaintext data key beside the encrypted report
- B. Store the encrypted data key with the encrypted report
- C. Send the encrypted report to the KMS `Encrypt` operation
- D. Remove the plaintext data key from memory
- E. Store the ID of the data key, so that KMS can return it later

<details>
<summary>Answer</summary>

**Answer:** B, D

**Explanation:** The encrypted data key is safe to store, and `Decrypt` turns it back into the plaintext key when the report is needed. The plaintext key should exist only in memory and only briefly. If it were stored beside the report, a thief could read everything. A large report is over the 4,096-byte limit of `Encrypt`. KMS doesn't keep data keys, so it can't return one by an ID.

</details>

## Question 13

**Domain:** Development with AWS Services
**Topic:** API Gateway mapping templates
**Day:** 4

A REST API must call an old HTTP backend that expects a field named `cust_no`. Clients already send `customerId`. Neither the backend nor the clients can be changed, and the team doesn't want to run any code of its own.

What should the developer use?

- A. A Lambda proxy integration that passes the request on
- B. A stage variable that maps one field name to the other
- C. A request validation model that contains the new field name
- D. A non-proxy integration with a mapping template

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** With a non-proxy integration, a mapping template can rewrite the request before it reaches the backend, without code to run. A Lambda function would be code that the team has to maintain. A stage variable holds one setting for a stage and doesn't transform a body. A validation model accepts or rejects a request but never changes it.

</details>

## Question 14

**Domain:** Troubleshooting and Optimization
**Topic:** Encryption context
**Day:** 10

This code encrypts a token and later tries to decrypt it with the same symmetric KMS key. The second call fails with `InvalidCiphertextException`.

```python
sealed = kms.encrypt(
    KeyId="alias/dva-app",
    Plaintext=token,
    EncryptionContext={"tenant": "t-17"},
)["CiphertextBlob"]

plain = kms.decrypt(CiphertextBlob=sealed)["Plaintext"]
```

What should the developer change?

- A. Pass the key's full ARN instead of the alias to `encrypt`
- B. Call `generate_data_key` before the call to `decrypt`
- C. Pass the same `EncryptionContext` to `decrypt`
- D. Add a grant token to both of the calls

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** An encryption context is bound to the ciphertext, so the same names and values must be given when decrypting. An alias is a valid way to name the key. A new data key has no connection with this ciphertext. A grant token helps only with permissions from a new grant, and a missing permission would give an access error instead.

</details>

## Question 15

**Domain:** Security
**Topic:** TLS termination
**Day:** 10

An application runs on EC2 instances behind an Application Load Balancer, which routes requests by path. Clients connect with HTTPS, and the load balancer forwards the requests over HTTP. A new policy says that traffic must be encrypted all the way to the instances. The path-based routing must stay.

What should the developer do?

- A. Move the ACM certificate from the load balancer to `us-east-1`
- B. Use HTTPS for the target group, with certificates on the instances
- C. Encrypt the volumes of the instances with a customer managed KMS key
- D. Add a rule to the load balancer that redirects HTTP requests to HTTPS

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The load balancer still ends the client's TLS connection to read the path, and an HTTPS target group encrypts the traffic again on its way to the instances. An Application Load Balancer needs its certificate in its own Region. Encrypted volumes protect data at rest. A redirect affects only the connection between the client and the load balancer, which is already encrypted.

</details>

## Question 16

**Domain:** Development with AWS Services
**Topic:** Query limits and filters
**Day:** 5

A page shows a user's 20 newest notes that aren't archived. For some users it shows only 6, although they have more than 100 such notes.

```python
response = table.query(
    KeyConditionExpression=Key("userId").eq(user_id),
    FilterExpression=Attr("archived").eq(False),
    ScanIndexForward=False,
    Limit=20,
)
```

What is the cause?

- A. The query is eventually consistent, so recent notes are missing
- B. A query returns results from only one partition at a time
- C. `ScanIndexForward` set to false reads the notes in random order
- D. `Limit` is applied before the filter removes archived notes

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** DynamoDB reads 20 items first and then drops the archived ones, so the code must continue with `LastEvaluatedKey` until it has enough notes. An eventually consistent read might miss a very recent write, but not dozens of notes. All of a user's notes share a partition key, so one query can reach them. `ScanIndexForward` set to false returns descending order, which is what the page needs.

</details>

## Question 17

**Domain:** Security
**Topic:** Encrypting an EBS volume
**Day:** 10

An EC2 instance uses an unencrypted Amazon EBS data volume. The data must be encrypted at rest with a customer managed KMS key.

Which sequence of steps is correct?

- A. Create a snapshot, create an encrypted volume from it, and attach that volume
- B. Stop the instance, turn on encryption for the volume, and start the instance again
- C. Turn on EBS encryption by default for the Region, and restart the instance
- D. Create a snapshot, delete it, and turn on encryption for the original volume

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** An existing volume can't be encrypted directly, but a volume created from its snapshot can be encrypted with the key of your choice. Stopping the instance doesn't make the setting changeable. Encryption by default applies to volumes created later, not to existing ones. Creating and deleting a snapshot changes nothing about the original volume.

</details>

## Question 18

**Domain:** Troubleshooting and Optimization
**Topic:** Encrypting log groups
**Day:** 10

A developer runs `aws logs associate-kms-key` to encrypt a log group with a new customer managed key. The command fails with a message that the key doesn't exist or isn't allowed to be used with this log group. The key exists in the same Region, is enabled, and has the default key policy.

What should the developer do?

- A. Delete the log group and create it again with the same name
- B. Give the Lambda function that writes the logs `kms:Encrypt`
- C. Allow the CloudWatch Logs service to use the key in the key policy
- D. Replace the key with the AWS managed key for CloudWatch Logs

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** CloudWatch Logs itself uses the key, so the key policy must allow the service's principal, which the default policy doesn't. A new log group would meet the same key policy. The function sends its logs to the service and never encrypts them itself. Changing the type of key doesn't meet the goal of using this customer managed key.

</details>

## Question 19

**Domain:** Security
**Topic:** Changing a table's key
**Day:** 10

An Amazon DynamoDB table in production uses the default encryption. An auditor now asks the company to control the key policy and to be able to disable the key. The table must stay available, with the LEAST effort.

What should the developer do?

- A. Export the table to Amazon S3, and import it into a new encrypted table
- B. Change the table's encryption setting to a customer managed key
- C. Change the table's encryption setting to the AWS managed key
- D. Encrypt each attribute in the application before it is written

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The type of key can be changed at any time on an existing table, and only a customer managed key gives control over the policy and the option to disable it. An export and import is far more work and needs a switch to a new table. The policy of the AWS managed key can't be edited. Encryption in the application means changing code and handling keys yourself.

</details>

## Question 20

**Domain:** Troubleshooting and Optimization
**Topic:** Object keys
**Day:** 6

A function should read a file from Amazon S3, but `GetObject` fails with `NoSuchKey`. A developer compares the function's log with the bucket's contents:

```text
Log:     Bucket=amzn-s3-demo-bucket  Key=Invoices/2026/december.pdf
Bucket:  invoices/2026/december.pdf  (uploaded 3 days ago, 84 KB)
```

What should the developer do?

- A. Create the folder `Invoices/` in the bucket before the function runs
- B. Wait and read the object again, until S3 has copied the new key to all servers
- C. Allow `s3:ListBucket` on the bucket in the role of the function
- D. Use the key in the request exactly as it is stored, with a lower-case `i`

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Object keys are case-sensitive, so `Invoices/` and `invoices/` are the beginnings of two different keys. S3 has no real folders, and creating `Invoices/` adds an empty object without moving the file. S3 is strongly consistent, so an object from three days ago needs no wait. A missing permission shows up as an access error, and `s3:ListBucket` doesn't change which key is requested.

</details>

## Question 21

**Domain:** Security
**Topic:** kms:ViaService
**Day:** 10

A role's only KMS permission is this statement:

```json
{
  "Effect": "Allow",
  "Action": "kms:Decrypt",
  "Resource": "arn:aws:kms:ap-southeast-2:111122223333:key/1234abcd-12ab-34cd-56ef-1234567890ab",
  "Condition": {
    "StringEquals": { "kms:ViaService": "secretsmanager.ap-southeast-2.amazonaws.com" }
  }
}
```

The role may also read a secret and an S3 object, which are both encrypted with this key. The key policy lets the account use IAM policies.

What can the role do?

- A. Read the secret, but not the S3 object
- B. Read the secret and the S3 object, but not call `Decrypt` directly
- C. Read the S3 object and call `Decrypt` directly, but not read the secret
- D. Call `Decrypt` directly, but read neither the secret nor the S3 object

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The condition is true only when Secrets Manager makes the KMS request for the role, so only the secret can be decrypted. When the role reads the object, the request comes through S3, which doesn't match. A direct call to `Decrypt` comes through no service at all, so it isn't allowed either.

</details>

## Question 22

**Domain:** Security
**Topic:** Role chaining
**Day:** 8

A pipeline runs with role A. Role A assumes role B in another account, and asks for a session of 4 hours:

```bash
aws sts assume-role --role-arn arn:aws:iam::444455556666:role/RoleB \
  --role-session-name deploy --duration-seconds 14400
```

The maximum session duration of role B is 12 hours, but the call fails with an error about the duration.

What is the reason?

- A. The trust policy of role B doesn't name an external ID
- B. The maximum session duration of role A is only 1 hour
- C. A role that assumes another role gets a session of 1 hour at most
- D. The session of role B can't last longer than 1 hour across accounts

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** This is role chaining, and AWS limits such a session to 1 hour whatever the maximum of the second role is. A missing external ID would cause an access error, not one about the duration. The maximum of role A applies to sessions of role A. An IAM user in another account could get a longer session, so crossing accounts isn't the cause.

</details>

## Question 23

**Domain:** Troubleshooting and Optimization
**Topic:** Cross-account key use
**Day:** 10

A Lambda function in account A calls `Decrypt` with a customer managed key in account B. The key policy in account B contains this statement:

```json
{
  "Effect": "Allow",
  "Principal": { "AWS": "arn:aws:iam::111122223333:root" },
  "Action": "kms:Decrypt",
  "Resource": "*"
}
```

Account A is 111122223333. The call fails with `AccessDeniedException`.

What is missing?

- A. The key policy must name the Lambda service as a principal
- B. The function's role needs an IAM policy that allows `kms:Decrypt` on the key's ARN
- C. The key must be copied to account A before the function can use it
- D. The statement's `Resource` must contain the ARN of the function

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Cross-account use of a key needs both sides: the key policy trusts account A, and an IAM policy in account A must then give the role the permission. The caller is the function's role, not the Lambda service. A key can be used from another account without a copy. In a key policy, the asterisk in `Resource` means this key, so it is correct.

</details>

## Question 24

**Domain:** Troubleshooting and Optimization
**Topic:** Grants
**Day:** 10

An application creates a grant that lets a worker role use a KMS key, and starts the worker immediately. The worker's first `Decrypt` calls fail with `AccessDeniedException`. A minute later the same calls succeed.

How should the developer fix this without a delay?

- A. Add the worker role to the key policy each time a worker starts
- B. Create the grant with `kms:ViaService` as a condition
- C. Turn on automatic rotation, so that the grant is active at once
- D. Pass the grant token from `CreateGrant` in the worker's `Decrypt` calls

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** A new grant can take a short time to work everywhere, and its grant token makes the permission usable at once. Changing the key policy for each worker is what grants are meant to avoid, and such a change can also take time. The condition `kms:ViaService` limits the use of a key and doesn't speed anything up. Rotation has no connection with grants.

</details>

## Question 25

**Domain:** Security
**Topic:** Cognito tokens in API Gateway
**Day:** 9

A REST API uses a Cognito user pool authoriser. The method has no OAuth scopes configured. The web application sends the user's valid access token, and API Gateway answers with 401.

Which changes would each fix the problem? (Select TWO.)

- A. Send the user's ID token instead of the access token
- B. Send the user's refresh token instead of the access token
- C. Set a scope on the method that the access token contains
- D. Exchange the access token at an identity pool first
- E. Add an API key to the method and to the request

<details>
<summary>Answer</summary>

**Answer:** A, C

**Explanation:** Without scopes, this type of authoriser expects an ID token. With a scope on the method, it accepts access tokens that contain the scope. A refresh token is only for getting new tokens. An identity pool returns AWS credentials, which this authoriser doesn't check. An API key identifies a client for usage limits and doesn't replace a token.

</details>

## Question 26

**Domain:** Security
**Topic:** Rotating asymmetric keys
**Day:** 10

An application signs documents with an asymmetric customer managed KMS key, which it calls through `alias/doc-signing`. The key must be replaced each year. New signatures must use the new key without a change to the application.

What should the developer do each year?

- A. Turn on automatic rotation with a period of 365 days
- B. Rotate the key on demand, which keeps the key ID
- C. Create a new key, and point the alias to it
- D. Call `ReEncrypt` to move the old signatures to a new key

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Asymmetric keys must be rotated manually, and an alias lets the application use the new key under the same name. The old key can stay available to verify older signatures. Neither automatic nor on-demand rotation supports asymmetric keys. `ReEncrypt` changes the key of a ciphertext and doesn't work on signatures.

</details>

## Question 27

**Domain:** Troubleshooting and Optimization
**Topic:** Authoriser caching
**Day:** 9

A REST API uses a Lambda token authoriser with a cache of 300 seconds. A user calls `GET /orders` successfully. A moment later, the same user calls `GET /invoices`, for which they have permission, and receives 403. The authoriser's log shows only the first call. It returned this policy:

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Action": "execute-api:Invoke",
    "Resource": "arn:aws:execute-api:ap-southeast-2:111122223333:a1b2c3/prod/GET/orders"
  }]
}
```

The authoriser must not run more often than now.

What should the developer do?

- A. Set the time to live of the authoriser's cache to 0 seconds
- B. Return a policy that covers all the paths that the user may call
- C. Replace the policy with a response that contains only `isAuthorized`
- D. Give the authoriser's execution role access to the second path

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The policy is cached for the token and used again for the next path, which it doesn't list. A policy with all of the user's paths makes the cached result correct. Without the cache, the error would disappear, but the authoriser would run for each request. The simple `isAuthorized` response is for HTTP APIs. The execution role controls what the function may do, not what the user may call.

</details>

## Question 28

**Domain:** Development with AWS Services
**Topic:** ReEncrypt
**Day:** 10

An application stores thousands of encrypted data keys in a table. They were encrypted with an old customer managed key and must now be protected by a new one. The plaintext of the data keys must not appear in the application at any time.

Which solution should the developer use?

- A. Call `ReEncrypt` for each encrypted data key
- B. Call `Decrypt` with the old key, then `Encrypt` with the new key, for each data key
- C. Turn on automatic rotation for the old key
- D. Call `GenerateDataKeyWithoutPlaintext` with the new key for each data key

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** `ReEncrypt` decrypts and encrypts again inside KMS, so the application only ever sees ciphertext. Calling `Decrypt` and then `Encrypt` brings each plaintext key into the application. Rotation doesn't re-encrypt existing data and doesn't move it to a different key. `GenerateDataKeyWithoutPlaintext` creates new data keys, which can't decrypt the existing data.

</details>

## Question 29

**Domain:** Development with AWS Services
**Topic:** Caching secrets
**Day:** 10

A busy Lambda function calls `GetSecretValue` on every invocation. The team wants fewer calls to AWS Secrets Manager and lower latency, but it doesn't want to write or maintain caching logic. The database password must continue to rotate automatically.

What should the developer do?

- A. Copy the password to an encrypted environment variable during each deployment
- B. Move the password to a Parameter Store `SecureString` parameter, which rotates automatically
- C. Replace the secret's KMS key with an AWS managed key
- D. Add the AWS Parameters and Secrets Lambda Extension, and read the secret through it

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** The extension keeps secrets in a local cache, and the function asks the extension instead of the service. A copy in an environment variable becomes wrong when the password rotates, and people who can read the configuration may see it. Parameter Store doesn't rotate values. The type of key has no effect on the number of calls to Secrets Manager.

</details>

## Question 30

**Domain:** Security
**Topic:** Policy variables
**Day:** 8

A company has 60 IAM users. Each user may read and write only objects under a prefix with their own user name, such as `home/maria/`. The solution must keep working when users join, without new policies.

Which `Resource` value should the developer use in one policy that is attached to a group?

- A. `arn:aws:s3:::amzn-s3-demo-bucket/home/*`
- B. `arn:aws:s3:::amzn-s3-demo-bucket/home/${aws:username}/*`
- C. `arn:aws:s3:::amzn-s3-demo-bucket/home/${aws:PrincipalOrgID}/*`
- D. `arn:aws:s3:::amzn-s3-demo-bucket/${aws:username}/home/*`

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** IAM replaces the variable `${aws:username}` with the name of the user who makes the request, so one policy gives each user their own prefix. A wildcard directly after `home/` would open every user's files. The organisation's ID is the same for all users and isn't a user name. With the user name before `home/`, the path doesn't match the prefixes in the bucket.

</details>
