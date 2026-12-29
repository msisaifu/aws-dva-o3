# দিন 10: Encryption ও key management

**Domain:** Security (26%)

encryption-এর প্রশ্নে গণিত প্রায় থাকেই না। সেখানে জানতে চাওয়া হয় key কার নিয়ন্ত্রণে, কে এটি ব্যবহার করতে পারে, আর কোনো permission না থাকলে কী ঘটে। প্রায় সব প্রশ্নের কেন্দ্রেই থাকে AWS KMS।

## Objectives

- [ ] encryption at rest ও encryption in transit ব্যাখ্যা করা
- [ ] AWS owned, AWS managed ও customer managed key-র মধ্যে সঠিকটি বেছে নেওয়া
- [ ] envelope encryption ধাপে ধাপে বর্ণনা করা
- [ ] key policy, IAM ও grant দিয়ে একটি key নিয়ন্ত্রণ করা
- [ ] প্রধান service-গুলোর প্রতিটি কীভাবে ডেটা encrypt করে তা বলা
- [ ] একটি function-কে শুধু একটি secret পড়তে ও একটি key ব্যবহার করতে দেওয়া, এর বাইরে কিছুই নয়

## Core concepts

### At rest ও in transit

| | At rest | In transit |
| --- | --- | --- |
| কী সুরক্ষিত রাখে | সংরক্ষিত ডেটা | network দিয়ে চলাচল করা ডেটা |
| প্রধান tool | AWS KMS, এবং প্রতিটি service-এর নিজস্ব built-in encryption | TLS (HTTPS), সঙ্গে ACM-এর certificate |
| উদাহরণ | SSE-KMS দিয়ে encrypt করা একটি S3 object | browser থেকে API Gateway-তে call |

কোনো bucket-এ HTTPS বাধ্যতামূলক করতে, যেসব request-এ `aws:SecureTransport`-এর মান `false`, সেগুলো deny করুন।

**Client-side encryption**-এ আপনার code ডেটা পাঠানোর আগেই encrypt করে, তাই AWS শুধু ciphertext সংরক্ষণ করে। **Server-side encryption**-এ service ডেটা পাওয়ার পর কাজটি করে।

### KMS key-র ধরন

| | AWS owned key | AWS managed key | Customer managed key |
| --- | --- | --- | --- |
| আপনি কি এটি দেখতে পান? | না | হ্যাঁ, `aws/service-name` নামে | হ্যাঁ |
| এর policy কি বদলাতে পারেন? | না | না | **হ্যাঁ** |
| Rotation | service ঠিক করে | প্রতি বছর, স্বয়ংক্রিয়ভাবে | ঐচ্ছিক: default হিসেবে প্রতি 365 দিনে, অথবা 90 থেকে 2,560 দিনের মধ্যে |
| Cross-account ব্যবহার | না | না | **হ্যাঁ** |
| খরচ | নেই | মাসিক ফি নেই, তবে request-এর জন্য charge হতে পারে | মাসিক ফি ও request-এর charge |

নিজের key policy, cross-account access, rotation-এর নিয়ন্ত্রণ অথবা key disable করার সুযোগ দরকার হলে **customer managed key** বেছে নিন।

- বেশির ভাগ key **symmetric**: একই key দিয়ে encrypt ও decrypt হয়, আর এটি কখনো unencrypted অবস্থায় KMS-এর বাইরে যায় না।
- **Asymmetric** key-র একটি public অংশ থাকে, যা আপনি অন্যদের দিতে পারেন। এটি signing অথবা AWS-এর বাইরে encrypt করার কাজে লাগে।
- **Alias** হলো সহজে চেনা যায় এমন একটি নাম, যেমন `alias/dva-app`। আপনার code এই নাম ব্যবহার করে যেতে পারে, আর আপনি পেছনের key বদলে দিতে পারেন।

### Envelope encryption

`Encrypt` সর্বোচ্চ **4,096 byte** নেয়। এর চেয়ে বড় কিছু হলে ডেটা encrypt করুন একটি **data key** দিয়ে, আর সেই data key encrypt করুন KMS দিয়ে।

```flow
আপনার app **`GenerateDataKey`** call করে
KMS data key-টি দুই রূপে ফেরত দেয়: **plaintext** ও **encrypted**
আপনার app plaintext key দিয়ে নিজের কাছেই ডেটা encrypt করে, তারপর key-টি memory থেকে মুছে ফেলে
আপনার app encrypted ডেটার **সঙ্গে encrypted data key** সংরক্ষণ করে
```

ডেটা আবার পড়তে হলে:

```flow
আপনার app encrypted data key-টি **`Decrypt`**-এ পাঠায়
KMS plaintext data key ফেরত দেয়
আপনার app নিজের কাছেই ডেটা decrypt করে
```

বড় ডেটা কখনোই KMS-এ যায় না। **AWS Encryption SDK** এই পুরো কাজ আপনার হয়ে করে দেয়।

| API | কী কাজে ব্যবহার করবেন |
| --- | --- |
| `Encrypt` | ছোট ডেটা encrypt করতে, যেমন password |
| `Decrypt` | ডেটা অথবা data key decrypt করতে |
| `GenerateDataKey` | এখনই ব্যবহারের জন্য data key নিতে |
| `GenerateDataKeyWithoutPlaintext` | পরে ব্যবহারের জন্য encrypted data key নিতে |
| `ReEncrypt` | plaintext না দেখেই ciphertext-কে অন্য key-তে নিতে |

**Encryption context** হলো কিছু নাম ও মানের একটি সেট, যা decrypt করার সময় হুবহু মিলতে হয়। এটি গোপন নয় এবং CloudTrail-এ দেখা যায়, তাই এতে কখনো সংবেদনশীল তথ্য রাখবেন না।

### কে একটি key ব্যবহার করতে পারে?

```flow
**key policy** কি caller-কে সরাসরি allow করে?
হ্যাঁ: allowed, যদি না অন্য কিছু deny করে | না: পরের ধাপে যান
key policy কি account-কে **IAM policy** ব্যবহার করতে দেয়, এবং caller-এর IAM policy কি এটি allow করে?
হ্যাঁ: allowed, যদি না অন্য কিছু deny করে | না: পরের ধাপে যান
caller-এর জন্য কি কোনো **grant** আছে?
হ্যাঁ: allowed, যদি না অন্য কিছু deny করে | না: **denied**
```

- প্রতিটি KMS key-র একটি **key policy** থাকে। key policy account-কে IAM permission ব্যবহার করতে দিলে তবেই সেই permission কাজ করে। default policy `:root` principal-এর মাধ্যমে এই অনুমতি দেয়।
- **Grant** কোনো policy edit না করেই সাময়িক ও নির্দিষ্ট permission দেয়। AWS service-গুলো প্রায়ই এটি ব্যবহার করে। নতুন grant কার্যকর হতে অল্প সময় লাগতে পারে, তাই সঙ্গে সঙ্গে ব্যবহার করতে চাইলে এর **grant token** ব্যবহার করুন।
- **Cross-account ব্যবহারে** দুটিই লাগে: key যে account-এ আছে সেখানকার key policy, আর caller-এর account-এ একটি IAM policy।
- **`kms:ViaService`** condition একটি key-কে শুধু উল্লেখ করা service-এর মাধ্যমে ব্যবহার করতে দেয়, যেমন S3।

### Rotation ও deletion

- rotation **একই key ID ও ARN**-এর পেছনে নতুন key material তৈরি করে। পুরোনো material রেখে দেওয়া হয়, তাই আগের ডেটা তখনও decrypt করা যায়।
- এটি আগের ডেটা **আবার encrypt করে না**।
- আপনি **on demand** rotation-ও করতে পারেন, প্রতিটি key-র জন্য সর্বোচ্চ 25 বার।
- automatic rotation asymmetric key, HMAC key বা custom key store-এর key সমর্থন করে না। এগুলো নিজে rotate করুন: একটি নতুন key তৈরি করে alias-টি সেদিকে ঘুরিয়ে দিন।
- key delete করার আগে **7 থেকে 30 দিনের waiting period** থাকে, default 30 দিন। এরপর ওই key দিয়ে encrypt করা সবকিছু চিরতরে হারিয়ে যায়। নিশ্চিত না হলে delete না করে key-টি **disable** করুন।

### কোন service কীভাবে encrypt করে

| Service | At rest | মনে রাখুন |
| --- | --- | --- |
| S3 | default হিসেবে SSE-S3। SSE-KMS ও অন্যগুলো ঐচ্ছিক। | SSE-KMS object পড়তে `kms:Decrypt` লাগে। **S3 Bucket Keys** KMS request-এর খরচ সর্বোচ্চ 99% পর্যন্ত কমাতে পারে। |
| DynamoDB | সব সময় চালু, default হিসেবে AWS owned key দিয়ে | key-র ধরন যেকোনো সময় বদলানো যায় |
| EBS | ঐচ্ছিক, অথবা Region-এর জন্য সেট করে রাখলে default হিসেবে চালু | বিদ্যমান volume সরাসরি encrypt করা যায় না। একটি snapshot তৈরি করুন, তারপর সেটি থেকে একটি encrypted volume বানান। |
| RDS | database তৈরির সময় বেছে নিতে হয় | বিদ্যমান database encrypt করতে তার snapshot encryption-সহ copy করে restore করুন |
| Secrets Manager | সব সময় চালু, default হিসেবে `aws/secretsmanager` দিয়ে | অন্য account থেকে secret access করতে customer managed key লাগে |
| CloudWatch Logs | সব সময় চালু। log group-এ একটি KMS key যোগ করা যায়। | key policy-তে CloudWatch Logs service-কে allow করতে হবে। শুধু নতুন ডেটায় key-টি ব্যবহৃত হয়। |
| Lambda | environment variable সব সময় encrypted থাকে | function-এর configuration যে পড়তে পারে, সে হয়তো এগুলো দেখতেও পারবে। তাই secret রাখুন Secrets Manager-এ। |

### ACM ও TLS

**AWS Certificate Manager (ACM)** TLS certificate দেয় এবং আপনার হয়ে সেগুলো renew করে।

- CloudFront, load balancer ও API Gateway-এর মতো service-এ ব্যবহৃত public certificate-এর জন্য কোনো charge নেই।
- **DNS validation**-এ DNS record যত দিন থাকে, তত দিন renewal স্বয়ংক্রিয়ভাবে হয়। email validation-এ একজন মানুষকে পদক্ষেপ নিতে হয়।
- public certificate-এর মেয়াদ এখন **198 দিন**। পুরোনো উপকরণে 13 মাস বলা হয়।
- একটি certificate একটি Region-এর জন্যই। **CloudFront-এর জন্য এটি `us-east-1`-এ থাকতে হবে।** Application Load Balancer-এর ক্ষেত্রে certificate থাকতে হবে load balancer-এর নিজের Region-এ।
- নিজের server-এ public certificate ব্যবহার করতে চাইলে একটি **exportable** certificate request করুন। অন্য public certificate export করা যায় না।

**TLS termination** হলো সেই জায়গা, যেখানে HTTPS decrypt হয়:

| কোথায় শেষ হয় | এরপর কী হয় |
| --- | --- |
| load balancer বা CloudFront-এ | traffic HTTP হিসেবে এগোতে পারে, অথবা আবার encrypt হতে পারে |
| অ্যাপ্লিকেশনে | পুরো পথেই traffic encrypted থাকে। "end-to-end encryption" প্রশ্নে এটিই চাওয়া হয়। |

### Secrets Manager নাকি Parameter Store?

| | Secrets Manager | Parameter Store |
| --- | --- | --- |
| Automatic rotation | হ্যাঁ | না |
| Encryption | সব সময় | `SecureString` type ব্যবহার করলে |
| খরচ | প্রতিটি secret ও API call-এর জন্য charge হয় | standard parameter-এর কোনো charge নেই |
| কিসের জন্য বেছে নেবেন | যেসব database password ও API key rotate করতেই হবে | configuration, এবং যেসব secret-এর rotation দরকার নেই |

প্রতিটি call-এ নতুন করে না এনে secret cache করুন। Lambda-র ক্ষেত্রে **AWS Parameters and Secrets Lambda Extension** আপনার হয়ে কাজটি করে।

## Exam traps and keywords

| প্রশ্নে যা দেখবেন | যা ভাববেন |
| --- | --- |
| "Encrypt a large file locally" | `GenerateDataKey` |
| "`AccessDenied` on `GetObject`, but the S3 policy is correct" | key-র ওপর `kms:Decrypt` |
| "Too many KMS requests from S3" | S3 Bucket Keys |
| "Audit and control who uses the key" | Customer managed key ও CloudTrail |
| "Rotate credentials automatically" | Secrets Manager |
| "Certificate for CloudFront" | `us-east-1`-এ ACM |
| "Encrypt an existing RDS database" | Snapshot, encrypted copy, restore |

- **ফাঁদ: বড় ফাইল `Encrypt`-এ পাঠানো।** সীমা 4,096 byte।
- **ফাঁদ: rotation পুরোনো ডেটা আবার encrypt করে।** তা করে না, আর পুরোনো ডেটা পড়াও যায়।
- **ফাঁদ: KMS key-র জন্য IAM policy সব সময়ই যথেষ্ট।** key policy-তেও অনুমতি থাকতে হবে।
- **ফাঁদ: plaintext data key ডেটার পাশে রেখে দেওয়া।** শুধু encrypted key-টি সংরক্ষণ করুন।

## Hands-on lab

**এই lab-এ সামান্য খরচ আছে।** একটি customer managed key-র খরচ মাসে প্রায় US$1, আর একটি secret-এর মাসে প্রায় US$0.40। যতক্ষণ এগুলো থাকে, ততক্ষণের জন্যই charge হয়। delete হওয়ার অপেক্ষায় থাকা key-র জন্য কোনো charge নেই। আপনার Region-এর বর্তমান দাম দেখে নিন।

- [ ] `alias/dva-app` alias দিয়ে একটি symmetric customer managed key তৈরি করুন। automatic rotation চালু করুন।
- [ ] একটি bucket তৈরি করুন, যার default encryption হবে ওই key দিয়ে SSE-KMS। S3 Bucket Keys চালু করুন।
- [ ] একটি ফাইল upload করুন, তারপর `aws s3api head-object` চালিয়ে encryption-এর ধরন ও key ARN খুঁজে বের করুন।
- [ ] আপনার key দিয়ে encrypt করে একটি বানানো secret সংরক্ষণ করুন। আসল password ব্যবহার করবেন না:

```bash
aws secretsmanager create-secret --name dva/app-secret \
  --kms-key-id alias/dva-app \
  --secret-string '{"apiKey": "example-only"}'
```

- [ ] `dva-secret-reader` নামে একটি function তৈরি করুন। এটি secret পড়বে, কিন্তু ফেরত দেবে শুধু তার দৈর্ঘ্য:

```python
import json
import os

import boto3

client = boto3.client("secretsmanager")

def handler(event, context):
    value = client.get_secret_value(SecretId=os.environ["SECRET_ARN"])["SecretString"]
    return {"secretLength": len(json.loads(value)["apiKey"])}    # Never log the secret itself.
```

- [ ] এর role-কে basic logging এবং ওই secret-এর ওপর **শুধু** `secretsmanager:GetSecretValue` দিন। function-টি invoke করে error পড়ুন, সেখানে KMS-এর উল্লেখ থাকবে।
- [ ] নিজের ARN বসিয়ে নিচের দ্বিতীয় statement-টি যোগ করুন। আবার invoke করুন।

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

- [ ] দ্বিতীয় একটি secret তৈরি করুন এবং function যে সেটি পড়তে পারে না, তা যাচাই করুন।
- [ ] পরিষ্কার করুন: function, তার role ও log group, দুটি secret, এবং ফাইলসহ bucket delete করুন। এরপর 7 দিনের waiting period দিয়ে key-টি delete হওয়ার জন্য schedule করুন, তবে **আগে দেখে নিন অন্য কিছু এটি ব্যবহার করছে কি না**।

## Flashcards

- `Encrypt` সর্বোচ্চ কত বড় plaintext নেয়? :: symmetric key দিয়ে 4,096 byte।
- `GenerateDataKey` কী ফেরত দেয়? :: একটি plaintext data key এবং তার একটি encrypted কপি।
- envelope encryption-এ ডেটার সঙ্গে কী সংরক্ষণ করেন? :: encrypted data key।
- key rotation কি আগের ডেটা আবার encrypt করে? :: না। সেই ডেটা decrypt করার জন্য KMS পুরোনো key material রেখে দেয়।
- KMS key delete করার waiting period কত? :: 7 থেকে 30 দিন, default 30 দিন।
- KMS key-র ক্ষেত্রে IAM policy কখন কাজ করে? :: যখন key policy account-কে IAM policy ব্যবহার করতে দেয়।
- grant কিসের জন্য? :: একটি key সাময়িক ও নির্দিষ্টভাবে ব্যবহারের জন্য, প্রায়ই AWS service-এর মাধ্যমে।
- S3 Bucket Keys কী কমায়? :: KMS-এ যাওয়া request, আর তাতে তার খরচও।
- বিদ্যমান RDS database কীভাবে encrypt করবেন? :: তার snapshot encryption-সহ copy করুন, তারপর restore করুন।
- CloudFront-এর certificate কোথায় থাকতে হবে? :: `us-east-1`-এর ACM-এ।
- encryption context কি গোপন? :: না। এটি CloudTrail-এ plain text হিসেবে দেখা যায়।
- কোন ধরনের key cross-account ব্যবহার করা যায়? :: customer managed key।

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

একটি Lambda function-এর role-এ একটি IAM policy আছে, যা একই account-এর একটি customer managed key-র ওপর `kms:Decrypt` allow করে। তবুও call-গুলো `AccessDeniedException` দিয়ে ব্যর্থ হচ্ছে। একজন administrator সম্প্রতি default key policy-টি বদলে অন্য policy বসিয়েছেন।

সবচেয়ে সম্ভাব্য (MOST likely) কারণ কোনটি?

- A. Lambda function customer managed key ব্যবহার করতে পারে না
- B. key policy এখন আর account-কে IAM policy ব্যবহার করতে দেয় না
- C. automatic rotation key-টির ARN বদলে দিয়েছে
- D. প্রতিটি request-এ function-এর একটি grant token দরকার

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** key policy account-কে IAM policy ব্যবহার করতে দিলে তবেই KMS key-র ক্ষেত্রে IAM policy কার্যকর হয়, আর default policy সেই অনুমতি দেয়। ওই statement না থাকলে key policy-তে role-টিকে সরাসরি allow করতে হবে। Lambda customer managed key ব্যবহার করতে পারে। rotation-এ ARN একই থাকে। grant token লাগে শুধু তখনই, যখন নতুন grant সব জায়গায় কার্যকর হওয়ার আগেই সেটি ব্যবহার করতে হয়।

</details>

## Question 2

**Domain:** Troubleshooting and Optimization
**Topic:** S3 Bucket Keys

একটি অ্যাপ্লিকেশন SSE-KMS দিয়ে encrypt করা লাখ লাখ ছোট S3 object পড়ে। KMS request-এর charge এখন storage-এর খরচের চেয়ে বেশি। কোম্পানিকে তার customer managed key ব্যবহার করে যেতেই হবে।

developer-এর কী করা উচিত?

- A. bucket-এর জন্য S3 Bucket Keys চালু করা এবং আগের object-গুলো আবার encrypt করা
- B. bucket-এর default encryption বদলে SSE-S3 করা
- C. KMS key-র জন্য automatic rotation চালু করা
- D. প্রতিটি object prefix-এর জন্য আলাদা KMS key তৈরি করা

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** bucket-level key থাকলে S3 অনেক কম বার KMS-কে call করে। setting-টি নতুন object-এর জন্য প্রযোজ্য, তাই আগের object-গুলোকে এই সুবিধা পেতে হলে সেগুলো নিজেদের ওপরই copy করতে হবে। SSE-S3 কোম্পানির key ব্যবহার করে না। request-এর সংখ্যার ওপর rotation-এর কোনো প্রভাব নেই। key বাড়ালে request কমবে না, উল্টো মাসিক charge বাড়বে।

</details>

## Question 3

**Domain:** Security
**Topic:** RDS encryption

বিদ্যমান একটি Amazon RDS for PostgreSQL database encrypted নয়। নতুন একটি নীতিমালা অনুযায়ী KMS key দিয়ে encryption at rest বাধ্যতামূলক।

developer-এর কী করা উচিত?

- A. চলমান database-টি modify করে encryption চালু করা
- B. database-এর security group-এ একটি KMS key policy যুক্ত করা
- C. database-এর সব connection-এ TLS বাধ্যতামূলক করা
- D. encryption চালু করে একটি snapshot copy করা, তারপর সেই copy থেকে restore করা

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** encryption বেছে নেওয়া হয় database তৈরির সময়। তাই বিদ্যমান database encrypt করতে হলে তার snapshot-এর একটি encrypted copy থেকে restore করতে হয়। এরপর অ্যাপ্লিকেশন নতুন endpoint ব্যবহার করে। চলমান database modify করে encryption চালু করা যায় না। security group network access নিয়ন্ত্রণ করে, এর কোনো key policy নেই। TLS ডেটাকে in transit সুরক্ষা দেয়, at rest নয়।

</details>

## Question 4

**Domain:** Security
**Topic:** ACM

একজন developer একটি custom domain-এর জন্য `ap-southeast-2`-এ একটি ACM certificate request করেন। Amazon CloudFront distribution configure করার সময় তালিকায় certificate-টি দেখা যায় না।

developer-এর কী করা উচিত?

- A. certificate-টি export করে S3 origin-এ upload করা
- B. certificate-টির automatic renewal-এর জন্য অপেক্ষা করা
- C. `us-east-1`-এ আবার certificate-টি request করা
- D. distribution-টি `ap-southeast-2`-তে সরিয়ে নেওয়া

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** CloudFront শুধু US East (N. Virginia)-এর ACM certificate ব্যবহার করে। S3 bucket TLS certificate রাখে না। renewal-এ certificate-এর Region বদলায় না। CloudFront একটি global service, তাই distribution-কে কোনো Region-এ সরানো যায় না।

</details>

## Question 5

**Domain:** Security
**Topic:** Least privilege for secrets

একটি Lambda function-কে একটি secret পড়তে হবে, যা একটি customer managed KMS key দিয়ে encrypt করা।

এর execution role-এ কোন permission-গুলো থাকা উচিত? (Select TWO.)

- A. সব secret-এর ওপর `secretsmanager:*`
- B. ওই secret-এর ARN-এর ওপর `secretsmanager:GetSecretValue`
- C. সব key-র ওপর `kms:CreateGrant`
- D. ওই key-র ARN-এর ওপর `kms:Encrypt`
- E. ওই key-র ARN-এর ওপর `kms:Decrypt`

<details>
<summary>Answer</summary>

**Answer:** B, E

**Explanation:** secret পড়তে দুটি permission লাগে: এর value নেওয়ার এবং এর key দিয়ে সেটি decrypt করার। সব secret-এর ওপর Secrets Manager-এর সব action দেওয়া প্রয়োজনের চেয়ে অনেক বেশি। grant তৈরি করতে দিলে function অন্যদেরও key-র access দিতে পারত। পড়ার কাজে `kms:Encrypt` কোনো সাহায্য করে না।

</details>
