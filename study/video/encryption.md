# Encryption: KMS, secrets and certificates

**Sources:** labs/encryption.md, manus/day-10.md, gemini/day-15-16.md

## It's all about the key

1. Who **controls** the key?
2. Who may **use** it?
3. What about **secrets** and **certificates**?

### Narration

Encryption sounds like mathematics, but the exam won't ask you for any. It asks about keys.
+ Who controls the key?
+ Who is allowed to use it, and why did that request just fail?
+ And how do you handle passwords and certificates, without leaving them lying around?
Get comfortable with those, and a whole group of security questions becomes much easier.

## At rest and in transit

- **At rest:** stored data, usually protected with **AWS KMS**
- **In transit:** data on the move, protected with **TLS**

### Narration

First, two terms that you'll see everywhere.
+ Encryption at rest protects data that's stored, such as a file in S3 or a row in a database. The keys usually live in AWS KMS, the Key Management Service.
+ Encryption in transit protects data as it travels across a network. That's TLS, the padlock in your browser.
Read the question carefully, because an answer that solves one often does nothing for the other.

## Three types of key

| Key | Your control |
| --- | --- |
| **AWS owned** | None. You never see it |
| **AWS managed** | You can see it, but not change its policy |
| **Customer managed** | **Full control:** policy, rotation, sharing |

### Narration

KMS has three types of key, and the difference is how much control you get.
+ An AWS owned key belongs to the service. DynamoDB uses one by default. You never see it, and you don't pay for it.
+ An AWS managed key is in your account, but AWS looks after it. You can't change its policy.
+ A customer managed key is yours. You write the policy, choose the rotation, and can share it with another account.
So if the scenario needs a custom policy, cross-account access, or the power to disable the key, it's a customer managed key.

## Question 1

**Domain:** Security
**Topic:** Types of KMS key

A company must share encrypted Amazon S3 objects with another AWS account and decide exactly who may use the encryption key.

Which key should the developer use?

- A. The AWS managed key for Amazon S3
- B. An AWS owned key for the bucket
- C. A customer managed key
- D. The default SSE-S3 key

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Only a customer managed key lets you edit the key policy, which is what allows another account to use it. You can't change the policy of an AWS managed key. AWS owned keys and SSE-S3 keys are controlled by the service, so you can't decide who uses them.

</details>

## Envelope encryption

```flow
Ask KMS for a **data key**
KMS returns it twice: **plaintext** and **encrypted**
Encrypt the file with the plaintext key, then **throw that key away**
Store the file with the **encrypted key**
```

### Narration

KMS can encrypt only small things directly, up to about four thousand bytes. So how do you encrypt a large file? You use a pattern called envelope encryption.
+ Your application asks KMS to generate a data key.
+ KMS sends back two copies. One is in plaintext, and one is encrypted.
+ Use the plaintext key to encrypt the file on your own machine. Then remove that key from memory.
+ Store the encrypted copy of the key next to the file.
When you need the file again, send the encrypted key to KMS. It gives you back the plaintext key, and you decrypt the file yourself. The file never travels to KMS.

## Who may use the key?

- The **key policy** always has a say
- **IAM policies** count only if the key policy lets them
- **Grants** give temporary access, often to AWS services

### Narration

Now, permissions. KMS works differently from most services.
+ Every key has a key policy, and it always has a say.
+ An IAM policy on its own isn't enough. It works only if the key policy lets the account use IAM policies. The default key policy does. If someone replaces it, and leaves that part out, access suddenly stops.
+ A grant gives temporary permission to use a key, without editing any policy. AWS services often use grants on your behalf.
And to use a key in another account, you need permission on both sides.

## Rotation and deletion

- **Rotation:** new key material, same key ID
- Old data is **not** encrypted again, and stays readable
- **Deletion:** a waiting period of **7 to 30 days**

### Narration

Keys have a life of their own.
+ When you turn on automatic rotation, KMS creates new key material every year by default. The key's ID stays the same, so your code doesn't change.
+ Rotation doesn't encrypt your old data again. KMS keeps the old material, so that data still opens.
+ Deleting a key is serious. Anything encrypted with it is lost for good. So KMS makes you wait, from seven to thirty days. If you aren't certain, disable the key instead. You can always turn it back on.

## Question 2

**Domain:** Security
**Topic:** Envelope encryption

An application must encrypt files of 500 MB on its own server before it stores them. It must use a key in AWS KMS.

What should the developer do?

- A. Send each file to the KMS `Encrypt` operation
- B. Use a data key from `GenerateDataKey` and store its encrypted copy with the file
- C. Use a data key from `GenerateDataKey` and store its plaintext copy with the file
- D. Download the KMS key and copy it to the application server

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The application encrypts the file locally with the data key and keeps only the encrypted copy of that key. `Encrypt` accepts just 4,096 bytes with a symmetric key. A plaintext key beside the file would let anyone who finds both open it. A symmetric KMS key can't be downloaded from KMS.

</details>

## What each service does

| Service | Remember |
| --- | --- |
| **S3** | Reading KMS objects needs permission to **decrypt** |
| **RDS** | Encrypt an existing database through a **snapshot copy** |
| **EBS** | Encrypt an existing volume through a **snapshot** |
| **DynamoDB** | **Always** encrypted |

### Narration

Each service has one detail that the exam likes.
+ With S3, reading an object that uses KMS needs two permissions: one for the object, and one to decrypt with the key. If KMS charges are high, turn on S3 Bucket Keys.
+ You can't switch on encryption for an RDS database that already exists. Copy its snapshot with encryption, then restore from the copy.
+ It's similar for an EBS volume. Take a snapshot, and create an encrypted volume from it.
+ DynamoDB is always encrypted. All you choose is the type of key.

## Keeping secrets

| | Secrets Manager | Parameter Store |
| --- | --- | --- |
| Rotates automatically | **Yes** | No |
| Cost | Charged for each secret | Standard is free |
| Choose it for | Passwords that must **rotate** | Settings and simple secrets |

### Narration

What about passwords? They don't belong in your code, or in plain environment variables.
+ Secrets Manager can rotate a password automatically. Parameter Store can't. That's usually what decides the question.
+ Secrets Manager charges for each secret. Standard parameters are free.
+ So use Secrets Manager for database passwords that must rotate, and Parameter Store for settings and simple secrets.
In a Lambda function, cache the secret. Don't fetch it on every request. And give the function access to that one secret, and that one key, and nothing more.

## Certificates and TLS

- **ACM** provides and **renews** certificates
- Use **DNS validation** for automatic renewal
- For **CloudFront**, the certificate must be in **North Virginia**

### Narration

Finally, certificates, for encryption in transit.
+ AWS Certificate Manager gives you TLS certificates, and renews them for you.
+ For that to happen without any work, validate with DNS, and leave the record in place. Email validation needs a person to respond.
+ And certificates belong to a Region. CloudFront looks only in North Virginia. If your certificate doesn't appear in the list, that's almost certainly why.
Also notice where TLS ends. If it ends at the load balancer, traffic behind it may not be encrypted. When a question asks for end-to-end encryption, it has to continue all the way to the application.

## Question 3

**Domain:** Security
**Topic:** Secrets Manager

A Lambda function connects to an Amazon RDS database. The password must change every 30 days without custom rotation code, and the function should need no update when it changes.

What should the developer do?

- A. Store the password in Secrets Manager with rotation turned on
- B. Store the password in an encrypted environment variable
- C. Store the password in Parameter Store as a `SecureString`
- D. Store the password in the function's deployment package

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Secrets Manager rotates RDS passwords for you, and the function reads the current value when it needs it. An environment variable has to be updated each time. Parameter Store encrypts the value but doesn't rotate it. A password in the deployment package is exposed and needs a new release for every change.

</details>

## Recap

- **Control:** choose a customer managed key
- **Use:** check the key policy, not just IAM
- **Large data:** envelope encryption
- **Secrets that rotate:** Secrets Manager

### Narration

Let's lock that in.
+ When you need control over a key, choose a customer managed key.
+ When access is denied, check the key policy as well as IAM.
+ For large data, use a data key, and store only the encrypted copy.
+ And for passwords that must rotate, use Secrets Manager.
The lab has you give a function permission to read a secret, but not the key. Watch it fail, then fix it. Once you've seen that error, you'll recognise it straight away in the exam.
