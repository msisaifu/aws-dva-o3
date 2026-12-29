# দিন 6: S3 ও event-driven integration

**Domain:** Development with AWS Services (30%)

গতকালের বিষয় ছিল ডেটা সংরক্ষণ। আজকের বিষয় ডেটা এক জায়গা থেকে আরেক জায়গায় পাঠানো: একটি ফাইল আসে, একটি event পাঠানো হয়, আর আলাদা আলাদা component একে অন্যের কথা না জেনেই সাড়া দেয়। পরীক্ষার জন্য মূল দক্ষতা হলো SQS, SNS ও EventBridge-এর মধ্যে সঠিকটি বেছে নেওয়া।

## Objectives

- [ ] developer-রা S3-র যেসব feature configure করেন, সেগুলো ব্যাখ্যা করা
- [ ] presigned URL তৈরি করা এবং সেটি কখন কাজ করা বন্ধ করে তা বলা
- [ ] SQS-এর জন্য visibility timeout, polling ও dead-letter queue সেট করা
- [ ] SQS, SNS ও EventBridge-এর মধ্যে সঠিকটি বেছে নেওয়া

## মূল ধারণা: Amazon S3

### Object, metadata ও storage

| ধারণা | মূল তথ্য |
| --- | --- |
| Object key | prefix-সহ পুরো নাম। সর্বোচ্চ 1,024 byte এবং case-sensitive। S3-তে সত্যিকারের কোনো folder নেই। |
| System metadata | যেমন `Content-Type` |
| User metadata | `x-amz-meta-` দিয়ে শুরু হওয়া header, সর্বোচ্চ 2 KB। এটি বদলাতে হলে object-টি copy করুন। |
| Consistency | নতুন object, overwrite ও delete-এর জন্য strong read-after-write |
| Versioning | default-এ বন্ধ থাকে। একবার চালু করলে suspend করা যায়, কিন্তু সরানো যায় না। সাধারণ delete একটি delete marker যোগ করে। |

| Storage class | কিসের জন্য বেছে নেবেন |
| --- | --- |
| Standard | ঘন ঘন access |
| Intelligent-Tiering | access-এর ধরন অজানা বা পরিবর্তনশীল |
| Standard-IA, One Zone-IA | কম access। One Zone এমন ডেটার জন্য, যা আপনি আবার তৈরি করতে পারবেন। |
| Glacier classes | archive, যা ফিরে পেতে millisecond থেকে কয়েক ঘণ্টা পর্যন্ত লাগে |

**Lifecycle rule** object-কে সস্তা class-এ সরায় অথবা expire করে। পুরোনো version ও অসম্পূর্ণ multipart upload মুছতেও এটি ব্যবহার করুন।

### Encryption

সব নতুন object default হিসেবে **SSE-S3** দিয়ে encrypt হয়।

| Option | key কে পরিচালনা করে | কখন বেছে নেবেন |
| --- | --- | --- |
| SSE-S3 | S3 | default encryption-ই যথেষ্ট |
| SSE-KMS | AWS KMS | key policy, auditing বা rotation-এর নিয়ন্ত্রণ দরকার |
| DSSE-KMS | AWS KMS, দুই স্তরে | compliance-এর জন্য dual-layer encryption বাধ্যতামূলক |
| SSE-C | প্রতিটি request-এর সঙ্গে আপনি key পাঠান | key আপনার নিজের কাছেই রাখতে হবে। নতুন bucket-এ এটি এখন default হিসেবে block করা থাকে। |

SSE-KMS থাকলে object পড়তে **`kms:Decrypt`**-ও লাগে। `s3:GetObject` allow করা থাকলেও request যদি denied হয়, তবে key যাচাই করুন।

### Multipart upload

100 MB থেকে এটি ব্যবহারের কথা ভাবুন। 5 GB-র বেশি হলে এটি বাধ্যতামূলক, কারণ একটি PUT-এ সর্বোচ্চ 5 GB পাঠানো যায়। part-গুলো parallel-এ upload হয়, আর শুধু ব্যর্থ part-গুলোই retry করা হয়।

### Presigned URL

presigned URL একটি object-এর ওপর একটি operation-এর জন্য সাময়িক access দেয়, user-এর AWS credentials ছাড়াই। এটি **যে sign করেছে তার permission** ব্যবহার করে।

```python
import boto3

s3 = boto3.client("s3")
url = s3.generate_presigned_url(
    "get_object",
    Params={"Bucket": "amzn-s3-demo-bucket", "Key": "reports/december.pdf"},
    ExpiresIn=300,      # seconds
)
```

- CLI বা SDK দিয়ে তৈরি করলে মেয়াদ সর্বোচ্চ **7 দিন**।
- কোনো **role** URL-টি sign করলে, role-এর session শেষ হলেই এটি কাজ করা বন্ধ করে, এমনকি URL-এর মেয়াদ আরও পরে শেষ হওয়ার কথা থাকলেও।
- মেয়াদ শেষ না হওয়া পর্যন্ত এটি বহুবার ব্যবহার করা যায়, এবং যার কাছে URL আছে সে-ই ব্যবহার করতে পারে।
- upload-এর জন্য একটি `put_object` request sign করুন। ফাইল সরাসরি S3-তে যায়, আপনার API-র ভেতর দিয়ে যায় না।

## মূল ধারণা: messaging

### কোন service?

| | SQS | SNS | EventBridge |
| --- | --- | --- | --- |
| Model | Queue: consumer নিজে message টেনে নেয় (pull) | Publish ও subscribe: subscriber-দের কাছে পাঠিয়ে দেয় (push) | Event bus: rule অনুযায়ী route করে |
| প্রতিটি message কে পায় | একজন consumer | filter-এ মেলে এমন প্রত্যেক subscriber | মেলে এমন প্রতিটি rule-এর প্রতিটি target |
| message জমা রাখে | সর্বোচ্চ 14 দিন | না, শুধু delivery retry করার সময়টুকু | না, যদি না আপনি event archive করেন |
| Filtering | না | প্রতিটি subscription-এর জন্য filter policy | সমৃদ্ধ event pattern |
| শক্তি | buffering ও স্থির গতিতে processing | বিপুল পরিমাণে fan-out | AWS, SaaS ও custom event routing |

```flow
consumer প্রস্তুত না হওয়া পর্যন্ত message-কে কি অপেক্ষা করতে হবে?
হ্যাঁ: **SQS** | না: পরের ধাপে যান
content অনুযায়ী routing, অথবা AWS service বা SaaS partner-এর event কি দরকার?
হ্যাঁ: **EventBridge** | না: সাধারণ fan-out-এর জন্য **SNS**
```

এগুলো একসঙ্গে ভালো কাজ করে। **SNS থেকে একাধিক SQS queue** হলো প্রচলিত fan-out: প্রতিটি consumer পায় নিজের কপি, নিজের গতি ও নিজের DLQ।

### SQS-এর মূল বিষয়

| Setting | মান | উদ্দেশ্য |
| --- | --- | --- |
| Visibility timeout | default 30 সেকেন্ড, সর্বোচ্চ 12 ঘণ্টা | process হওয়ার সময় message-কে লুকিয়ে রাখে |
| Long polling | সর্বোচ্চ 20 সেকেন্ড | খালি response ও খরচ কমায় |
| Retention | default 4 দিন, 1 মিনিট থেকে 14 দিন | না পড়া message কত দিন রাখা হবে |
| Delay | সর্বোচ্চ 15 মিনিট | প্রথম delivery পিছিয়ে দেয় |
| Message size | সর্বোচ্চ 1 MiB | এর চেয়ে বড় payload S3-তে রাখুন |
| Batch | সর্বোচ্চ 10টি message | API call কমায় |

> পুরোনো উপকরণে ভিন্ন তথ্য আছে: সেখানে SQS message-এর সীমা 256 KB বলা হয়। AWS documentation এখন বলে 1 MiB।

```flow
consumer একটি message receive করে, আর **visibility timeout** শুরু হয়
consumer message-টি process করে
সময়মতো শেষ: consumer message-টি **delete** করে | ব্যর্থ বা খুব ধীর: message আবার দৃশ্যমান হয়
সম্পন্ন | `maxReceiveCount`-এর চেয়ে বেশি বার receive হলে এটি **dead-letter queue**-এ চলে যায়
```

receive হয়েছে বলেই SQS কোনো message delete করে না। consumer-কেই তা delete করতে হয়। Lambda event source mapping ব্যবহার করলে সফলভাবে চলার পর Lambda আপনার হয়ে কাজটি করে দেয়।

| | Standard queue | FIFO queue |
| --- | --- | --- |
| ক্রম | Best effort | একটি message group-এর ভেতরে কঠোরভাবে বজায় থাকে |
| Delivery | At least once, তাই duplicate হতে পারে | 5 মিনিটের window-র মধ্যে duplicate বাদ দেওয়া হয় |
| Throughput | প্রায় সীমাহীন | সীমিত, তবে high-throughput mode আছে |
| আবশ্যক field | নেই | `MessageGroupId`, সঙ্গে deduplication ID অথবা content-based deduplication |

message group যত বেশি, তত বেশি parallel processing সম্ভব। একটি group একবারে একটি message process করে।

**Dead-letter queue**

- DLQ-র retention source queue-র চেয়ে বেশি রাখুন। standard queue-এ message সরানোর সময় তার **আসল timestamp বজায় থাকে**, তাই message-এর বয়স আগের জায়গা থেকেই গোনা হয়।
- কারণটি ঠিক করার পর message-গুলো ফেরত পাঠাতে **redrive** ব্যবহার করুন।

### SNS-এর মূল বিষয়

- subscription-এ **filter policy** থাকলে প্রতিটি subscriber শুধু তার দরকারি message-ই পায়। এটি default হিসেবে message attribute যাচাই করে, আর scope বদলালে message body যাচাই করে।
- **Raw message delivery** SNS-এর JSON wrapper ছাড়াই আপনার message পাঠায়।
- SNS-এর DLQ হলো **subscription**-এর সঙ্গে যুক্ত একটি SQS queue।

### EventBridge-এর মূল বিষয়

| বিষয় | তথ্য |
| --- | --- |
| Bus | default bus AWS service-এর event পায়। custom bus আপনার অ্যাপ্লিকেশনের জন্য, আর partner bus SaaS-এর জন্য। |
| Rule | event-কে target-এর সঙ্গে মেলায়, প্রতি rule-এ সর্বোচ্চ 5টি target |
| Retry | rule-এর জন্য default হিসেবে সর্বোচ্চ 24 ঘণ্টা ও 185 বার চেষ্টা, তারপর DLQ সেট করা থাকলে সেখানে যায় |
| DLQ | একটি standard SQS queue |
| Archive ও replay | event সংরক্ষণ করে পরে আবার পাঠানো যায় |

event pattern শুধু আপনার উল্লেখ করা field-গুলোই মেলায়:

```json
{
  "source": ["com.example.orders"],
  "detail-type": ["OrderPlaced"],
  "detail": { "total": [{ "numeric": [">", 100] }] }
}
```

### S3 event

S3 থেকে SNS, SQS, Lambda বা EventBridge-এ notification পাঠানো যায়। delivery হয় at least once, আর ক্রমের নিশ্চয়তা নেই। SNS ও SQS destination অবশ্যই standard হতে হবে। যে bucket ও prefix function-কে trigger করে, সেখানেই কখনো output লিখবেন না, নইলে loop তৈরি হবে।

## Exam traps and keywords

| প্রশ্নে যা দেখবেন | যা ভাববেন |
| --- | --- |
| "Decouple" বা "absorb a spike" | SQS |
| "Several services need the same event" | SNS fan-out অথবা EventBridge |
| "Route events by content" বা "SaaS" | EventBridge |
| "Must be processed in order" | FIFO queue |
| "Messages are processed twice" | visibility timeout খুব কম, আর consumer idempotent হওয়া দরকার |
| "High cost from empty receives" | Long polling |
| "Let a user upload without AWS credentials" | Presigned URL |

- **ফাঁদ: এক queue-এ দুটি consumer থাকলে দুটিই সব message পায়।** তারা আসলে message ভাগ করে নেয়। এর বদলে fan-out ব্যবহার করুন।
- **ফাঁদ: Lambda function-এর তৈরি 7 দিন মেয়াদের presigned URL।** role-এর credentials-এর মেয়াদ শেষ হলেই এটি ব্যর্থ হয়।
- **ফাঁদ: S3 event destination হিসেবে FIFO queue।** এটি সরাসরি সমর্থিত নয়।
- **ফাঁদ: duplicate ঠেকাতে retention বাড়ানো।** visibility timeout-এর দিকে নজর দিন।

## Hands-on lab

আপনি যা তৈরি করবেন: S3 upload থেকে Lambda, সেখান থেকে SQS, সঙ্গে একটি dead-letter queue। খরচ শূন্যের কাছাকাছি হওয়ার কথা।

```flow
S3-র `incoming/`-এ একটি ফাইল upload করুন
S3 `dva-file-events` invoke করে
function `dva-files` queue-এ একটি message পাঠায়
আপনি CLI দিয়ে message-টি receive করেন
delete না করে 3 বার receive হলে: পরের বার receive করার চেষ্টায় এটি `dva-files-dlq`-তে চলে যায়
```

```python
import json
import os
import urllib.parse
import boto3

sqs = boto3.client("sqs")

def handler(event, context):
    for record in event["Records"]:
        key = urllib.parse.unquote_plus(record["s3"]["object"]["key"])
        sqs.send_message(
            QueueUrl=os.environ["QUEUE_URL"],
            MessageBody=json.dumps({
                "bucket": record["s3"]["bucket"]["name"],
                "key": key,
                "size": record["s3"]["object"].get("size"),
            }),
        )
```

- [ ] `dva-files` ও `dva-files-dlq` নামে দুটি standard queue তৈরি করুন। DLQ-র retention 14 দিন দিন।
- [ ] `dva-files`-এ একটি redrive policy যোগ করুন, যেখানে `maxReceiveCount` হবে 3।
- [ ] function-টি তৈরি করুন। একে শুধু `dva-files`-এর ওপর `sqs:SendMessage` এবং logging-এর permission দিন।
- [ ] একটি bucket তৈরি করুন, আর `incoming/` prefix-এর জন্য একটি object-created notification দিন, যা function-টি invoke করবে।
- [ ] নামে space আছে এমন একটি ফাইল upload করুন। `--wait-time-seconds 20` দিয়ে message-টি receive করে key যাচাই করুন।
- [ ] queue-র visibility timeout 10 সেকেন্ড করুন। delete না করে message-টি বারবার receive করুন, যতক্ষণ না সেটি DLQ-তে চলে যায়।
- [ ] DLQ থেকে redrive শুরু করুন, তারপর message-টি receive করে ঠিকভাবে delete করুন।
- [ ] `aws s3 presign` ও `--expires-in 60` দিয়ে একটি presigned URL তৈরি করুন। browser-এর private window-তে এটি খুলুন, এক মিনিট অপেক্ষা করে আবার চেষ্টা করুন।
- [ ] পরিষ্কার করুন: bucket খালি করে delete করুন, তারপর দুটি queue, function, তার role ও log group delete করুন। Day 7-এর project শুরু করতে চাইলে এগুলো রেখে দিন।

## Flashcards

- visibility timeout কী করে? :: receive করা message process হওয়ার সময় সেটিকে অন্য consumer-দের কাছ থেকে লুকিয়ে রাখে।
- visibility timeout-এর default ও সর্বোচ্চ মান কত? :: 30 সেকেন্ড ও 12 ঘণ্টা।
- SQS-এ message সর্বোচ্চ কত দিন রাখা যায়? :: 14 দিন। default 4 দিন।
- long polling কী কমায়? :: খালি response, আর তাতে API call ও খরচও কমে।
- message কখন DLQ-তে যায়? :: যখন delete না হয়ে `maxReceiveCount`-এর চেয়ে বেশি বার receive হয়।
- একাধিক consumer-এর প্রত্যেককে message-এর নিজস্ব কপি কীভাবে দেবেন? :: SNS-এ publish করুন, আর প্রতিটি consumer-এর জন্য আলাদা SQS queue রাখুন।
- FIFO queue-এ ক্রম বজায় রাখে কী? :: `MessageGroupId`। প্রতিটি group-এর ভেতরে ক্রম বজায় থাকে।
- presigned URL কার permission ব্যবহার করে? :: যে identity এটি sign করেছে, তার।
- CLI বা SDK দিয়ে presigned URL-এর সর্বোচ্চ মেয়াদ কত? :: 7 দিন, তবে sign করা credentials-এর মেয়াদ আগে শেষ হলে তার আগেই।
- SSE-KMS object পড়তে বাড়তি কোন permission লাগে? :: key-র ওপর `kms:Decrypt`।
- একটি EventBridge rule-এ কয়টি target থাকতে পারে? :: পাঁচটি।

## Sources

- [S3 presigned URLs](https://docs.aws.amazon.com/AmazonS3/latest/userguide/using-presigned-url.html)
- [S3 server-side encryption](https://docs.aws.amazon.com/AmazonS3/latest/userguide/UsingServerSideEncryption.html)
- [S3 storage classes](https://docs.aws.amazon.com/AmazonS3/latest/userguide/storage-class-intro.html)
- [S3 object metadata](https://docs.aws.amazon.com/AmazonS3/latest/userguide/UsingMetadata.html)
- [S3 event notifications](https://docs.aws.amazon.com/AmazonS3/latest/userguide/EventNotifications.html)
- [SQS message quotas](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/quotas-messages.html)
- [SQS visibility timeout](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-visibility-timeout.html)
- [SQS dead-letter queues](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-dead-letter-queues.html)
- [SNS message filtering](https://docs.aws.amazon.com/sns/latest/dg/sns-message-filtering.html)
- [EventBridge retry policy](https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-rule-retry-policy.html)
- [EventBridge quotas](https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-quota.html)

## Question 1

**Domain:** Development with AWS Services
**Topic:** Fan-out

একটি order দেওয়া হলে billing, shipping ও analytics service-এর প্রতিটিকে নিজের গতিতে সেটি process করতে হবে। কোনো service offline থাকলে তার কোনো order হারানো চলবে না, এবং অন্য service-গুলোর ওপর প্রভাব পড়া চলবে না।

developer-এর কোন design ব্যবহার করা উচিত?

- A. একটি SQS queue, যা তিনটি service-ই poll করে
- B. একটি Lambda function, যা একে একে প্রতিটি service-কে call করে
- C. একটি SNS topic, সঙ্গে প্রতিটি service-এর জন্য একটি SQS queue
- D. একটি SQS queue, যার visibility timeout 12 ঘণ্টা

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** SNS প্রতিটি queue-এ একটি করে কপি পাঠায়, আর service প্রস্তুত না হওয়া পর্যন্ত তার queue message ধরে রাখে। একটি shared queue থাকলে প্রতিটি message সাধারণত service-গুলোর মধ্যে মাত্র একটির কাছে যায়, আর visibility timeout বাড়ালেও তা বদলায় না। একে একে service-গুলোকে call করলে সেগুলো পরস্পরের সঙ্গে জড়িয়ে যায়, তাই একটি ব্যর্থ হলে বাকিগুলোও ক্ষতিগ্রস্ত হয়।

</details>

## Question 2

**Domain:** Troubleshooting and Optimization
**Topic:** Presigned URLs

একটি Lambda function এমন presigned S3 URL তৈরি করে, যার মেয়াদ 7 দিন সেট করা। user-রা জানাচ্ছেন যে link-গুলো কয়েক ঘণ্টার মধ্যেই কাজ করা বন্ধ করে দেয়।

সবচেয়ে সম্ভাব্য (MOST likely) কারণ কী?

- A. function যে temporary credentials দিয়ে URL sign করেছে, তার মেয়াদ শেষ হয়ে গেছে
- B. bucket-এর object-গুলোর জন্য versioning চালু আছে
- C. প্রতিটি presigned URL মাত্র একবার ব্যবহার করা যায়
- D. object-গুলো খুব তাড়াতাড়ি S3 Standard-IA-তে সরানো হয়েছে

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** যে credentials দিয়ে presigned URL sign করা হয়েছে, তার মেয়াদের পরে URL-টি আর কাজ করে না, আর function-এর role temporary credentials ব্যবহার করে। versioning বর্তমান object-এর link অকার্যকর করে না। মেয়াদ শেষ না হওয়া পর্যন্ত URL বারবার ব্যবহার করা যায়। Standard-IA-তে থাকা object তখনও সঙ্গে সঙ্গেই পড়া যায়।

</details>

## Question 3

**Domain:** Troubleshooting and Optimization
**Topic:** Visibility timeout

Amazon EC2-তে চলা worker-রা একটি SQS standard queue poll করে। প্রতিটি job-এ প্রায় দুই মিনিট লাগে, আর queue-এ default visibility timeout ব্যবহার করা হচ্ছে। অনেক job একাধিকবার process হচ্ছে।

developer-এর সবার আগে (FIRST) কী করা উচিত?

- A. queue-র message retention period কমানো
- B. worker-দের জন্য long polling চালু করা
- C. queue দ্রুত খালি করতে আরও worker যোগ করা
- D. visibility timeout দুই মিনিটের বেশি করা

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** default timeout 30 সেকেন্ড, তাই process চলতে থাকা অবস্থাতেই message আবার দৃশ্যমান হয়। timeout job-এর সময়ের চেয়ে বেশি হওয়া উচিত। retention কমালে message হারানোর ঝুঁকি থাকে। long polling খালি response কমায়। আরও worker থাকলে তারা duplicate-গুলো আরও তাড়াতাড়ি তুলে নেবে। তবুও job-গুলো idempotent হওয়া উচিত, কারণ standard queue একটি message একাধিকবার deliver করতে পারে।

</details>

## Question 4

**Domain:** Security
**Topic:** S3 encryption

একটি অ্যাপ্লিকেশনের role একটি bucket-এ `s3:GetObject` allow করে। পুরোনো object পড়া যাচ্ছে, কিন্তু customer managed KMS key দিয়ে encrypt করা নতুন object `AccessDenied` ফেরত দিচ্ছে।

developer-এর কী করা উচিত?

- A. bucket-এ versioning বন্ধ করা
- B. role-কে key-র ওপর `kms:Decrypt` ব্যবহারের permission দেওয়া
- C. role-এ `s3:ListBucket` permission যোগ করা
- D. একই role ব্যবহার করে একটি presigned URL তৈরি করা

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** SSE-KMS object পড়তে হলে object পড়ার permission-এর পাশাপাশি তার key দিয়ে decrypt করার permission-ও লাগে। versioning decryption-এ প্রভাব ফেলে না। object key জানা থাকলে সেটি পড়তে bucket list করার দরকার নেই। presigned URL signer-এর permission ব্যবহার করে, তাই এটিও একইভাবে ব্যর্থ হবে।

</details>

## Question 5

**Domain:** Development with AWS Services
**Topic:** SQS FIFO

একটি banking অ্যাপ্লিকেশনকে প্রতিটি account-এর transaction ক্রমানুসারে process করতে হবে। ভিন্ন ভিন্ন account-এর transaction একই সময়ে process করা যেতে পারে।

কোন সমাধান এই শর্তগুলো পূরণ করে?

- A. long polling চালু করা একটি standard queue
- B. একটি FIFO queue, যেখানে সব message-এর জন্য একটিই message group ID
- C. একটি FIFO queue, যেখানে account ID-ই message group ID
- D. 15 মিনিটের delay-সহ একটি standard queue

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** FIFO queue একটি message group-এর ভেতরে ক্রম বজায় রাখে, আর ভিন্ন ভিন্ন group parallel-এ process হতে পারে। সবকিছুর জন্য একটি group রাখলে ক্রম বজায় থাকবে, কিন্তু সব account-এর message একটি একটি করে process হতে বাধ্য হবে। long polling বা delay থাকুক বা না থাকুক, standard queue শুধু best-effort ordering দেয়।

</details>
