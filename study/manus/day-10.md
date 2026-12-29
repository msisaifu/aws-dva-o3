# Day 10: Encryption and key management

**Domain:** Security (26%)

Encryption questions are rarely about mathematics. They ask who controls the key, who may use it, and what happens when a permission is missing. AWS KMS is at the centre of almost all of them.

## Objectives

- [ ] Explain encryption at rest and in transit
- [ ] Choose between AWS owned, AWS managed and customer managed keys
- [ ] Describe envelope encryption step by step
- [ ] Control a key with a key policy, IAM and grants
- [ ] Say how each main service encrypts data
- [ ] Let a function read one secret and use one key, and nothing else

## Core concepts

### At rest and in transit

| | At rest | In transit |
| --- | --- | --- |
| Protects | Stored data | Data moving across a network |
| Main tools | AWS KMS, and encryption built in to each service | TLS (HTTPS), with certificates from ACM |
| Example | An S3 object encrypted with SSE-KMS | A browser calling API Gateway |

To force HTTPS on a bucket, deny any request where `aws:SecureTransport` is `false`.

With **client-side encryption**, your code encrypts the data before sending it, so AWS stores only ciphertext. With **server-side encryption**, the service does it after receiving the data.

### Types of KMS key

| | AWS owned key | AWS managed key | Customer managed key |
| --- | --- | --- | --- |
| Can you see it? | No | Yes, as `aws/service-name` | Yes |
| Can you change its policy? | No | No | **Yes** |
| Rotation | Decided by the service | Every year, automatic | Optional: every 365 days by default, or from 90 to 2,560 days |
| Cross-account use | No | No | **Yes** |
| Cost | None | No monthly fee, but requests can be charged | Monthly fee and request charges |

Choose a **customer managed key** when you need your own key policy, cross-account access, control over rotation, or the ability to disable the key.

- Most keys are **symmetric**: one key encrypts and decrypts, and it never leaves KMS unencrypted.
- **Asymmetric** keys have a public part that you can share, for signing or for encrypting outside AWS.
- An **alias**, such as `alias/dva-app`, is a friendly name. Your code can use it while you change the key behind it.

### Envelope encryption

`Encrypt` accepts at most **4,096 bytes**. For anything larger, encrypt the data with a **data key**, and encrypt the data key with KMS.

```flow
Your app calls **`GenerateDataKey`**
KMS returns the data key twice: **plaintext** and **encrypted**
Your app encrypts the data locally with the plaintext key, then removes that key from memory
Your app stores the encrypted data **with the encrypted data key**
```

To read the data again:

```flow
Your app sends the encrypted data key to **`Decrypt`**
KMS returns the plaintext data key
Your app decrypts the data locally
```

The large data never travels to KMS. The **AWS Encryption SDK** does all this for you.

| API | Use it to |
| --- | --- |
| `Encrypt` | Encrypt small data, such as a password |
| `Decrypt` | Decrypt data or a data key |
| `GenerateDataKey` | Get a data key to use now |
| `GenerateDataKeyWithoutPlaintext` | Get an encrypted data key to use later |
| `ReEncrypt` | Move ciphertext to another key without seeing the plaintext |

An **encryption context** is a set of names and values that must match when decrypting. It isn't secret, and it appears in CloudTrail, so never put sensitive data in it.

### Who can use a key?

```flow
Does the **key policy** allow the caller directly?
Yes: allowed, unless something denies it | No: keep going
Does the key policy let the account use **IAM policies**, and does the caller's IAM policy allow it?
Yes: allowed, unless something denies it | No: keep going
Is there a **grant** for the caller?
Yes: allowed, unless something denies it | No: **denied**
```

- Every KMS key has a **key policy**. IAM permissions work only if the key policy allows the account to use them. The default policy does, through the `:root` principal.
- **Grants** give temporary, specific permissions without editing a policy. AWS services often use them. A new grant can take a short time to work, so use its **grant token** to use it at once.
- **Cross-account use** needs both the key policy in the key's account and an IAM policy in the caller's account.
- The condition **`kms:ViaService`** allows a key to be used only through a named service, such as S3.

### Rotation and deletion

- Rotation creates new key material behind the **same key ID and ARN**. Old material is kept, so existing data can still be decrypted.
- It **doesn't re-encrypt** existing data.
- You can also rotate **on demand**, up to 25 times for each key.
- Automatic rotation doesn't support asymmetric keys, HMAC keys or keys in custom key stores. Rotate those manually: create a new key and point the alias to it.
- Deleting a key has a **waiting period of 7 to 30 days**, and 30 is the default. After that, everything encrypted with it is lost. If you're unsure, **disable** the key instead.

### How each service encrypts

| Service | At rest | Remember |
| --- | --- | --- |
| S3 | SSE-S3 by default. SSE-KMS and others are optional. | Reading SSE-KMS objects needs `kms:Decrypt`. **S3 Bucket Keys** can cut KMS request costs by up to 99%. |
| DynamoDB | Always on, with an AWS owned key by default | You can switch the type of key at any time |
| EBS | Optional, or on by default if you set that for the Region | You can't encrypt an existing volume directly. Create a snapshot, then an encrypted volume from it. |
| RDS | Chosen when you create the database | To encrypt an existing one, copy its snapshot with encryption and restore it |
| Secrets Manager | Always on, with `aws/secretsmanager` by default | Cross-account access to a secret needs a customer managed key |
| CloudWatch Logs | Always on. You can add a KMS key to a log group. | The key policy must allow the CloudWatch Logs service. Only new data uses the key. |
| Lambda | Environment variables are always encrypted | Anyone who can read the function's configuration may see them, so keep secrets in Secrets Manager |

### ACM and TLS

**AWS Certificate Manager (ACM)** provides TLS certificates and renews them for you.

- Public certificates used with services such as CloudFront, load balancers and API Gateway have no charge.
- With **DNS validation**, renewal is automatic while the DNS record stays in place. Email validation needs a person to act.
- Public certificates now last **198 days**. Older material says 13 months.
- A certificate belongs to one Region. **CloudFront needs it in `us-east-1`.** An Application Load Balancer needs it in its own Region.
- To use a public certificate on your own server, request an **exportable** one. Other public certificates can't be exported.

**TLS termination** is where HTTPS is decrypted:

| Where it ends | What happens next |
| --- | --- |
| At the load balancer or CloudFront | Traffic can continue as HTTP, or be encrypted again |
| At the application | Traffic stays encrypted the whole way, which "end-to-end encryption" questions want |

### Secrets Manager or Parameter Store?

| | Secrets Manager | Parameter Store |
| --- | --- | --- |
| Automatic rotation | Yes | No |
| Encryption | Always | With the `SecureString` type |
| Cost | Charged for each secret and API call | Standard parameters have no charge |
| Choose it for | Database passwords and API keys that must rotate | Configuration, and secrets that don't need rotation |

Cache secrets instead of fetching one on every call. For Lambda, the **AWS Parameters and Secrets Lambda Extension** does this for you.

## Exam traps and keywords

| If you see | Think |
| --- | --- |
| "Encrypt a large file locally" | `GenerateDataKey` |
| "`AccessDenied` on `GetObject`, but the S3 policy is correct" | `kms:Decrypt` on the key |
| "Too many KMS requests from S3" | S3 Bucket Keys |
| "Audit and control who uses the key" | Customer managed key and CloudTrail |
| "Rotate credentials automatically" | Secrets Manager |
| "Certificate for CloudFront" | ACM in `us-east-1` |
| "Encrypt an existing RDS database" | Snapshot, encrypted copy, restore |

- **Trap: sending a large file to `Encrypt`.** The limit is 4,096 bytes.
- **Trap: rotation re-encrypts old data.** It doesn't, and the old data stays readable.
- **Trap: an IAM policy is always enough for a KMS key.** The key policy must allow it too.
- **Trap: storing the plaintext data key beside the data.** Store only the encrypted one.

## Hands-on lab

**This lab costs a little.** A customer managed key is about US$1 a month and a secret about US$0.40 a month, charged for the time that they exist. There is no charge for a key while it waits to be deleted. Check current prices for your Region.

- [ ] Create a symmetric customer managed key with the alias `alias/dva-app`. Turn on automatic rotation.
- [ ] Create a bucket whose default encryption is SSE-KMS with that key, and turn on S3 Bucket Keys.
- [ ] Upload a file, then run `aws s3api head-object` and find the encryption type and key ARN.
- [ ] Store a made-up secret, encrypted with your key. Don't use a real password:

```bash
aws secretsmanager create-secret --name dva/app-secret \
  --kms-key-id alias/dva-app \
  --secret-string '{"apiKey": "example-only"}'
```

- [ ] Create a function called `dva-secret-reader`. It should read the secret and return only its length:

```python
import json
import os

import boto3

client = boto3.client("secretsmanager")

def handler(event, context):
    value = client.get_secret_value(SecretId=os.environ["SECRET_ARN"])["SecretString"]
    return {"secretLength": len(json.loads(value)["apiKey"])}    # Never log the secret itself.
```

- [ ] Give its role basic logging and **only** `secretsmanager:GetSecretValue` on the secret. Invoke it and read the error, which mentions KMS.
- [ ] Add the second statement below, using your own ARNs. Invoke it again.

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "secretsmanager:GetSecretValue",
      "Resource": "arn:aws:secretsmanager:ap-southeast-2:111122223333:secret:dva/app-secret-AbCdEf"
    },
    {
      "Effect": "Allow",
      "Action": "kms:Decrypt",
      "Resource": "arn:aws:kms:ap-southeast-2:111122223333:key/1234abcd-12ab-34cd-56ef-1234567890ab",
      "Condition": {
        "StringEquals": { "kms:ViaService": "secretsmanager.ap-southeast-2.amazonaws.com" }
      }
    }
  ]
}
```

- [ ] Create a second secret and check that the function can't read it.
- [ ] Clean up: delete the function, its role and log group, both secrets, and the bucket with its files. Then schedule the key for deletion with a 7-day waiting period, **checking first that nothing else uses it**.

## Flashcards

- What is the largest plaintext that `Encrypt` accepts? :: 4,096 bytes with a symmetric key.
- What does `GenerateDataKey` return? :: A plaintext data key and an encrypted copy of it.
- What do you store with the data in envelope encryption? :: The encrypted data key.
- Does key rotation re-encrypt existing data? :: No. KMS keeps the old key material to decrypt it.
- What is the waiting period for deleting a KMS key? :: 7 to 30 days, and 30 by default.
- When do IAM policies work for a KMS key? :: When the key policy lets the account use them.
- What are grants for? :: Temporary, specific use of a key, often by AWS services.
- What do S3 Bucket Keys reduce? :: Requests to KMS, and so their cost.
- How do you encrypt an existing RDS database? :: Copy its snapshot with encryption, then restore it.
- Where must a CloudFront certificate be? :: In ACM in `us-east-1`.
- Is an encryption context secret? :: No. It appears in CloudTrail in plain text.
- Which key type allows cross-account use? :: A customer managed key.

## Sources

- [AWS KMS concepts](https://docs.aws.amazon.com/kms/latest/developerguide/concepts.html)
- [KMS Encrypt API](https://docs.aws.amazon.com/kms/latest/APIReference/API_Encrypt.html)
- [Rotating KMS keys](https://docs.aws.amazon.com/kms/latest/developerguide/rotate-keys.html)
- [Deleting KMS keys](https://docs.aws.amazon.com/kms/latest/developerguide/deleting-keys.html)
- [KMS grants](https://docs.aws.amazon.com/kms/latest/developerguide/grants.html)
- [S3 Bucket Keys](https://docs.aws.amazon.com/AmazonS3/latest/userguide/bucket-key.html)
- [DynamoDB encryption at rest](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/EncryptionAtRest.html)
- [EBS encryption](https://docs.aws.amazon.com/ebs/latest/userguide/ebs-encryption.html)
- [RDS encryption](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/Overview.Encryption.html)
- [Encrypting CloudWatch Logs](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/encrypt-log-data-kms.html)
- [Secrets Manager encryption](https://docs.aws.amazon.com/secretsmanager/latest/userguide/security-encryption.html)
- [ACM certificate characteristics](https://docs.aws.amazon.com/acm/latest/userguide/acm-certificate-characteristics.html)

## Question 1

**Domain:** Security
**Topic:** KMS key policies

A Lambda function's role has an IAM policy that allows `kms:Decrypt` on a customer managed key in the same account. The calls still fail with `AccessDeniedException`. An administrator recently replaced the default key policy.

What is the MOST likely cause?

- A. Lambda functions can't use customer managed keys
- B. The key policy no longer lets the account use IAM policies
- C. Automatic rotation changed the key's ARN
- D. The function needs a grant token on every request

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** IAM policies apply to a KMS key only if its key policy allows the account to use them, which the default policy does. Without that statement, the key policy must allow the role directly. Lambda can use customer managed keys. Rotation keeps the same ARN. Grant tokens are needed only to use a new grant before it takes effect everywhere.

</details>

## Question 2

**Domain:** Troubleshooting and Optimization
**Topic:** S3 Bucket Keys

An application reads millions of small S3 objects encrypted with SSE-KMS. KMS request charges are now higher than the storage cost. The company must keep using its customer managed key.

What should the developer do?

- A. Turn on S3 Bucket Keys for the bucket and re-encrypt the existing objects
- B. Change the bucket's default encryption to SSE-S3
- C. Turn on automatic rotation for the KMS key
- D. Create a separate KMS key for each object prefix

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** A bucket-level key means that S3 calls KMS far less often. The setting applies to new objects, so existing ones need to be copied over themselves to benefit. SSE-S3 doesn't use the company's key. Rotation has no effect on the number of requests. More keys would add monthly charges without reducing requests.

</details>

## Question 3

**Domain:** Security
**Topic:** RDS encryption

An existing Amazon RDS for PostgreSQL database isn't encrypted. A new policy requires encryption at rest with a KMS key.

What should the developer do?

- A. Turn on encryption by modifying the running database
- B. Attach a KMS key policy to the database's security group
- C. Require TLS for all connections to the database
- D. Copy a snapshot with encryption turned on, then restore from the copy

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Encryption is chosen when a database is created, so an existing one is encrypted by restoring an encrypted copy of its snapshot. The application then uses the new endpoint. Modifying the running database can't turn it on. Security groups control network access and have no key policy. TLS protects data in transit, not at rest.

</details>

## Question 4

**Domain:** Security
**Topic:** ACM

A developer requests an ACM certificate in `ap-southeast-2` for a custom domain. It doesn't appear in the list when they configure an Amazon CloudFront distribution.

What should the developer do?

- A. Export the certificate and upload it to the S3 origin
- B. Wait for the certificate's automatic renewal
- C. Request the certificate again in `us-east-1`
- D. Move the distribution to `ap-southeast-2`

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** CloudFront uses only ACM certificates from US East (N. Virginia). S3 buckets don't hold TLS certificates. Renewal doesn't change a certificate's Region. CloudFront is a global service, so a distribution can't be moved to a Region.

</details>

## Question 5

**Domain:** Security
**Topic:** Least privilege for secrets

A Lambda function must read one secret that is encrypted with a customer managed KMS key.

Which permissions should its execution role have? (Select TWO.)

- A. `secretsmanager:*` on all secrets
- B. `secretsmanager:GetSecretValue` on that secret's ARN
- C. `kms:CreateGrant` on all keys
- D. `kms:Encrypt` on that key's ARN
- E. `kms:Decrypt` on that key's ARN

<details>
<summary>Answer</summary>

**Answer:** B, E

**Explanation:** Reading the secret needs permission to get its value and to decrypt it with its key. All Secrets Manager actions on all secrets is far more than is needed. Creating grants would let the function pass on access to keys. `kms:Encrypt` doesn't help with reading.

</details>
