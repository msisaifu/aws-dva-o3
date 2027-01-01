# AWS console-এ Amazon S3 ল্যাব

**Domains:** Development with AWS Services, Security, Testing and Deployment, Troubleshooting and Optimization

এটি S3 ল্যাবের console সংস্করণ। আপনি খরচের file জমা দেওয়ার একটি inbox বানাবেন। মানুষ AWS account ছাড়াই সরাসরি একটি private bucket-এ spreadsheet upload করবে। একটি function প্রতিটি file-এর যোগফল বের করে একটি report রাখবে। সবকিছু click করে বানাবেন, আর গুরুত্বপূর্ণ পর্দাগুলোর আসল screenshot দেওয়া আছে। **প্রতিটি লেভেল শুরু হয় তত্ত্ব দিয়ে, তারপর সেটি console-এ হাতে-কলমে করবেন।** সব code **Python ও Node.js**-এ আছে।

```flow
**লেভেল 1 থেকে 3:** file রাখা, private রাখা, আর ভুল শুধরে নেওয়া
**লেভেল 4:** কয়েক মিনিটের জন্য যে কাউকে upload বা download করতে দেয় এমন link
**লেভেল 5:** file এলেই চলে এমন একটি function
**লেভেল 6 থেকে 7:** web page থেকে upload | বড় file ভাগে ভাগে
**লেভেল 8 থেকে 10:** নিজে থেকে পরিষ্কার হওয়া, access সমস্যা, আর একটি template
```

লেভেলগুলোর নম্বর ও বিষয় [CLI সংস্করণের](s3.bn.html) মতোই। দুটিই করলে ভালো অনুশীলন হয়, তবে একটি পরিষ্কার করে অন্যটি শুরু করুন, কারণ দুটিতে একই নাম ব্যবহার করা হয়েছে। প্রতিটি লেভেলের শেষে একটি checklist আছে, তাই সেখানে সহজেই থামতে পারেন।

## Objectives

- [ ] Object রাখা, এবং key, prefix ও metadata ব্যাখ্যা করা
- [ ] Bucket private রাখা এবং encrypted connection বাধ্যতামূলক করা
- [ ] Versioning দিয়ে overwrite হওয়া ও মুছে যাওয়া object ফিরিয়ে আনা
- [ ] Code দিয়ে presigned link বানানো, এবং কখন সেটি কাজ করা বন্ধ করে তা বলা
- [ ] Loop বা duplicate ছাড়া Lambda দিয়ে নতুন file process করা
- [ ] CORS, multipart upload ও lifecycle rule কনফিগার করা
- [ ] একটি 403-এর কারণ খুঁজে বের করা

## লেভেল 0: প্রস্তুতি

### যা যা লাগবে

- শেখার জন্য আলাদা একটি AWS account। যে account-এ আসল system চলে, সেটি কখনো নয়।
- এমন একটি IAM identity, যা S3, Lambda, IAM, CloudWatch Logs ও CloudFormation পরিচালনা করতে পারে। Root user ব্যবহার করবেন না।
- একটি web browser। কয়েকটি ধাপে command লাগে। সেগুলো চালাবেন **AWS CloudShell**-এ, যা console-এর ভেতরের একটি terminal।
- লেভেল 6-এর জন্য আপনার computer-এ যেকোনো ছোট web server। Python-এর সঙ্গে আসা server-ই যথেষ্ট।
- লেভেল 10-এর জন্য zip file বানানোর একটি উপায়

Lambda নতুন লাগছে? আগে [Lambda console ল্যাবটি](lambda-console.bn.html) করুন। এই ল্যাবে S3 বিস্তারিত বোঝানো হয়েছে, আর role ও function-এর অংশ দ্রুত এগিয়েছে।

> যেকোনো code block-এর ওপরের ট্যাব থেকে **আপনার ভাষা বেছে নিন**: Python বা Node.js। শেষ পর্যন্ত সেটিই রাখুন।

> **খরচ:** S3-তে storage, request ও download-এর জন্য টাকা লাগে। এই ল্যাবে প্রায় 20 MB রাখা হয় আর কয়েকশো request হয়, তাই খরচ খুবই কম। Bucket পুরোনো version-ও রেখে দেয়, আর সেগুলোর খরচও আপনার, তাই শেষে অবশ্যই পরিষ্কার করুন। আগে একটি AWS Budgets alert বানান।

### ধাপ 0.1: Region বেছে নিন ও দুটি file বানান

1. AWS console-এ sign in করুন, ওপরে ডান দিকের Region menu খুলে **Asia Pacific (Singapore)**, `ap-southeast-1` বেছে নিন।
2. আপনার computer-এ এটি `march.csv` নামে সেভ করুন:

```text
date,item,cents
2026-03-02,Train ticket,1250
2026-03-02,Lunch with client,3480
2026-03-05,Taxi,2215
```

3. এটি `broken.csv` নামে সেভ করুন:

```text
date,item,cents
2026-03-09,Parking,900
2026-03-09,Snacks,about ten dollars
```

Screenshot-গুলো 2026 সালের ডিসেম্বরে নেওয়া। AWS প্রায়ই console বদলায়, তাই কোনো বোতাম অন্য জায়গায় থাকতে পারে। ছবি ও লেখায় `111122223333` মানে আপনার account number, আর `YOUR-BUCKET` মানে আপনার bucket-এর নাম। **দুটির জায়গাতেই নিজেরটি বসান।**

- [ ] আপনি Singapore Region-এ আছেন
- [ ] দুটি file-ই সেভ করেছেন

## লেভেল 1: Bucket, object ও key

**লক্ষ্য:** file রাখা, এবং দেখা যে S3-তে folder বলে কিছু নেই।

### তত্ত্ব: S3 কী রাখে

একটি **bucket**-এ থাকে **object**। Object হলো একটি file, সঙ্গে তার **key** ও কিছু তথ্য।

- **Key** হলো object-এর পুরো নাম, যেমন `demo/2026/march.csv`। Slash এখানে সাধারণ অক্ষরমাত্র।
- `Content-Type`-এর মতো **system metadata** browser-কে বলে file-টি কী ধরনের।
- **User metadata** আপনি নিজে ঠিক করেন, আর এর নাম `x-amz-meta-` দিয়ে শুরু হয়। পরে এটি সম্পাদনা করা যায় না, বদলাতে হলে object কপি করতে হয়।

Console-এ folder দেখা যায়, কিন্তু তা শুধু **prefix** ও **delimiter** দিয়ে key-গুলো দলে ভাগ করে।

### ধাপ 1.1: Bucket তৈরি করুন

1. **S3**-তে **Create bucket** চাপুন। **General purpose** ও **Global namespace** রাখুন।
2. Global namespace-এ নাম **সব AWS account** মিলিয়ে একটিই হতে পারে, তাই শেষে এলোমেলো কিছু অক্ষর লাগবে। `dva-lab-files-` লিখে প্রায় দশটি এলোমেলো অক্ষর ও সংখ্যা দিন।

![ছবির নামটি নেওয়া হয়ে গেছে। শেষের অংশ নিজের মতো দিন।](images/s3/bucket-name.webp)

3. বাকি সব যেমন আছে রেখে **Create bucket** চাপুন।

> **AWS যেটি সুপারিশ করে:** **Account Regional namespace**-এ bucket-এর নাম শুধু আপনার account-ই ব্যবহার করতে পারে। AWS নামের সঙ্গে আপনার account number ও Region যোগ করে। এতে আপনার মুছে ফেলা নাম অন্য কেউ নিতে পারে না। এই ল্যাবে global namespace ব্যবহার করা হয়েছে, যাতে প্রতিটি link-এ আপনার account number দেখা না যায়।

### ধাপ 1.2: Metadata-সহ একটি file upload করুন

1. Bucket খুলে **Create folder** চাপুন। নাম দিন `demo`, সেটি খুলুন, আর ভেতরে `2026` folder তৈরি করুন।
2. `2026` খুলে **Upload**, তারপর **Add files** চাপুন, আর `march.csv` বেছে নিন।
3. নিচের দিকে **Properties** খুলুন। **Metadata**-তে **Add metadata** চাপুন, type হিসেবে **User defined** নিন। `x-amz-meta-`-এর পরে `owner` আর value হিসেবে `sam` লিখুন।

![x-amz-meta- অংশটি console নিজেই লেখে।](images/s3/metadata.webp)

4. **Upload**, তারপর **Close** চাপুন।
5. একইভাবে, তবে metadata ছাড়া, `demo` folder-এ `march.csv` upload করুন।

### ধাপ 1.3: Object-টি দেখুন

`demo/2026/march.csv` খুলে তার **Properties** ধরে নিচে নামুন।

![আপনি কোনো encryption বাছেননি, তবু object encrypted। S3 একটি checksum-ও রেখেছে।](images/s3/object-encryption.webp)

S3 default-এ প্রতিটি নতুন object নিজের key দিয়ে encrypt করে (**SSE-S3**)। তার নিচে `Content-Type` আর আপনার দেওয়া `x-amz-meta-owner` পাবেন।

- [ ] Prefix কী, বলতে পারেন
- [ ] Encryption ও metadata খুঁজে পেয়েছেন

> **পরীক্ষার সূত্র:** S3 **strongly consistent**। সফল write বা delete-এর পরের read বা list-এই সেটি দেখা যায়। অনেক পুরোনো প্রশ্নে অন্য কথা লেখা থাকে।

## লেভেল 2: Private রাখুন

**লক্ষ্য:** প্রমাণ করা যে অপরিচিত কেউ file পড়তে পারে না, এবং encrypted নয় এমন connection ফিরিয়ে দেওয়া।

### তত্ত্ব: দরজা কে খুলতে পারে

নতুন bucket private থাকে। **Block Public Access** হলো দ্বিতীয় তালা: কেউ ভুল করে public setting দিলেও এটি তা আটকে দেয়। চারটি switch-ই চালু রাখুন।

**Bucket policy** সরাসরি bucket-এর সঙ্গে যুক্ত থাকে। এতে দুটি resource থাকে: list করার মতো action-এর জন্য **bucket**, আর তার **object**-এর জন্য `/*`-সহ bucket। একটি বাদ পড়া খুব সাধারণ ভুল।

| Encryption | Key কে সামলায় | কখন বেছে নেবেন |
| --- | --- | --- |
| SSE-S3 | S3 | Default-ই যথেষ্ট |
| SSE-KMS | AWS KMS | Key-র নিয়ন্ত্রণ বা audit দরকার |
| DSSE-KMS | AWS KMS, দুই স্তর | নিয়মে দুই স্তর বাধ্যতামূলক |
| SSE-C | প্রতিবার আপনি key পাঠান | Key নিজের কাছেই রাখতে হবে; নতুন bucket-এ এখন default-এ বন্ধ |

### ধাপ 2.1: অপরিচিত হয়ে চেষ্টা করুন

1. Object-এর পাতা থেকে **Object URL** কপি করুন।
2. একটি private browser window-তে সেটি খুলুন। সেখানে আপনি AWS-এ sign in করা নেই, আর S3 উত্তর দেয়:

```text
<Error><Code>AccessDenied</Code><Message>Access Denied</Message>...</Error>
```

3. Bucket-এর **Permissions** tab খুলুন।

![Block all public access চালু আছে, আপনাকে কিছুই করতে হয়নি।](images/s3/block-public.webp)

Object-এর পাতার **Open** বোতাম কিন্তু কাজ করে, কারণ console link-এ একটি signature যোগ করে। কীভাবে, তা লেভেল 4-এ আছে।

### ধাপ 2.2: HTTPS ছাড়া connection ফিরিয়ে দিন

1. একই tab-এ **Bucket policy** খুঁজে **Edit** চাপুন।
2. দুই জায়গাতেই আপনার bucket-এর নাম বসিয়ে এই policy দিন, তারপর **Save changes** চাপুন:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "HttpsOnly",
      "Effect": "Deny",
      "Principal": "*",
      "Action": "s3:*",
      "Resource": ["arn:aws:s3:::YOUR-BUCKET", "arn:aws:s3:::YOUR-BUCKET/*"],
      "Condition": { "Bool": { "aws:SecureTransport": "false" } }
    }
  ]
}
```

![সবার জন্য deny, তবে শুধু connection encrypted না হলে।](images/s3/bucket-policy.webp)

এটি HTTPS ব্যবহার না করা request ফিরিয়ে দেয়, আপনার হলেও। Console নিজে সবসময় HTTPS ব্যবহার করে।

- [ ] অপরিচিত কেউ `AccessDenied` পায়
- [ ] Policy-তে দুটি resource কেন, জানেন

## লেভেল 3: ভুল শুধরে নিন

**লক্ষ্য:** overwrite হওয়া একটি file ও মুছে যাওয়া একটি file ফিরিয়ে আনা।

### তত্ত্ব: Version ও delete marker

**Versioning** চালু থাকলে overwrite করলে file বদলায় না, নতুন version যোগ হয়। পুরোনোটি রয়ে যায়, আর দুটি রাখার খরচই আপনার।

```flow
Version ID **ছাড়া** delete: S3 একটি delete marker যোগ করে | Version ID **দিয়ে** delete: সেই version চিরতরে চলে যায়
Marker সরালে object ফিরে আসে | সেই version আর কোনোভাবেই ফেরে না
```

### ধাপ 3.1: Versioning চালু করে একটি file overwrite করুন

1. Bucket-এর **Properties** tab-এ **Bucket Versioning** খুঁজে **Edit** চাপুন। **Enable** বেছে সেভ করুন।

![Versioning পরে suspend করা যায়, কিন্তু কখনো সরানো যায় না।](images/s3/versioning-on.webp)

2. আপনার computer-এ `first draft` লেখা একটি `note.txt` file বানান। `demo` folder-এ upload করুন।
3. লেখাটি বদলে `oops` করুন, আর একই জায়গায় আবার upload করুন।
4. `demo` folder-এ **Show versions** চালু করুন।

![একই key-র দুটি version। পুরোনোটি বর্তমানটির নিচে দেখানো হয়।](images/s3/versions.webp)

পুরোনো version-এ টিক দিয়ে **Download** চাপুন। তাতে এখনো `first draft` লেখা।

### ধাপ 3.2: মুছে ফেলুন

1. **Show versions** বন্ধ করুন। `note.txt`-এ টিক দিয়ে **Delete** চাপুন।

![নীল বাক্সটি জানায়, আসলে কিছুই মুছছে না।](images/s3/delete-page.webp)

2. `delete` লিখে **Delete objects** চাপুন। তালিকা থেকে file চলে গেছে।
3. আবার **Show versions** চালু করে নতুন সারিতে টিক দিন।

![Delete marker-এর নিজের version ID আছে, কিন্তু কোনো content নেই।](images/s3/delete-marker.webp)

### ধাপ 3.3: ফিরিয়ে আনুন

শুধু marker-এ টিক রেখে **Delete** চাপুন। এবার পাতাটি বেশি কিছু চায়:

![Version ID দিয়ে মুছলে আর ফেরানো যায় না, তাই console দুটি শব্দ লিখতে বলে।](images/s3/delete-permanent.webp)

Type যে **Delete marker**, তা দেখে নিন। `permanently delete` লিখে **Delete objects** চাপুন। **Show versions** বন্ধ করুন: note ফিরে এসেছে।

- [ ] একটি পুরোনো version পড়েছেন
- [ ] মুছে যাওয়া একটি file ফিরিয়ে এনেছেন

> **পরীক্ষার সূত্র:** versioning **suspend** করা যায়, কিন্তু কখনো সরানো যায় না। "Protect against accidental deletes and overwrites" মানে versioning।

## লেভেল 4: মেয়াদ শেষ হয় এমন link

**লক্ষ্য:** AWS access নেই এমন কাউকে একটি file upload ও একটি report download করতে দেওয়া।

### তত্ত্ব: Presigned URL

**Presigned URL**-এ আপনার credentials দিয়ে করা একটি signature থাকে। Link যার কাছে আছে, সে মেয়াদ শেষ হওয়া পর্যন্ত **একটি object-এ একটি action** করতে পারে। File আপনার function দিয়ে না গিয়ে সরাসরি S3-তে যায়, তাই Lambda-র 6 MB সীমায় আটকায় না।

Link কখনো তার signer-এর চেয়ে বেশি কিছু করতে পারে না। তাই function-এর role-এর permission-ই তার link-গুলোর সীমা।

| যা দিয়ে বানানো | সর্বোচ্চ মেয়াদ |
| --- | --- |
| S3 console | 12 ঘণ্টা |
| CLI বা SDK | 7 দিন |
| যেকোনো temporary credentials, যেমন role-এর | Credentials-এর মেয়াদ পর্যন্ত, সেটি আগে শেষ হলে |

### ধাপ 4.1: হাতে একটি link বানান

1. `demo/note.txt` খুলুন। **Object actions**, তারপর **Share with a presigned URL** চাপুন।

![Console শুধু download-এর link দেয়, সর্বোচ্চ 720 মিনিটের জন্য।](images/s3/share-link.webp)

2. 2 মিনিট লিখে **Create presigned URL** চাপুন। Link এখন আপনার clipboard-এ।
3. লেভেল 2-এর private window-তে সেটি খুলুন। এখন কাজ করে, দুই মিনিট পরে আর করে না।

Application click করতে পারে না, আর তার **upload**-এর link-ও লাগে। তাই link বানানোর কাজটি একটি function-কে দিন।

### ধাপ 4.2: একটি role তৈরি করুন

1. **IAM**-এ **Lambda** service-এর জন্য একটি role তৈরি করুন। `AWSLambdaBasicExecutionRole` policy যোগ করুন, আর নাম দিন `dva-lab-link-role`।
2. Role খুলে **Add permissions**, তারপর **Create inline policy**, তারপর **JSON** চাপুন। এটি দিন, আর নাম দিন `use-files`:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    { "Effect": "Allow", "Action": "s3:PutObject", "Resource": "arn:aws:s3:::YOUR-BUCKET/incoming/*" },
    { "Effect": "Allow", "Action": "s3:GetObject", "Resource": "arn:aws:s3:::YOUR-BUCKET/reports/*" }
  ]
}
```

### ধাপ 4.3: Function তৈরি করুন

::: python
1. **Lambda**-তে **Create function**, তারপর **Author from scratch** চাপুন। নাম দিন `dva-lab-make-link`, runtime **Python 3.13** আর architecture **arm64**।
:::

::: node
1. **Lambda**-তে **Create function**, তারপর **Author from scratch** চাপুন। নাম দিন `dva-lab-make-link`, runtime **Node.js 24.x** আর architecture **arm64**।
:::

2. **Custom execution role** চালু করে `dva-lab-link-role` বেছে নিন। তারপর function তৈরি করুন।
3. Code-এর জায়গায় এটি বসিয়ে **Deploy** চাপুন:

::: python
```python
import os
import re

import boto3
from botocore.config import Config

BUCKET = os.environ["BUCKET"]
s3 = boto3.client("s3", config=Config(signature_version="s3v4", s3={"addressing_style": "virtual"}))


def lambda_handler(event, context):
    if event["action"] == "upload":
        if not re.fullmatch(r"[A-Za-z0-9 _.-]+\.csv", event["name"]):
            return {"problem": "use a simple name that ends in .csv"}
        operation, key, extra = "put_object", f"incoming/{event['name']}", {"ContentType": "text/csv"}
    else:
        if not event["key"].startswith("reports/"):
            return {"problem": "only reports can be downloaded"}
        operation, key, extra = "get_object", event["key"], {}
    url = s3.generate_presigned_url(
        operation,
        Params={"Bucket": BUCKET, "Key": key, **extra},
        ExpiresIn=event.get("seconds", 300),
    )
    return {"key": key, "url": url}
```

`Config` লাইনটি গুরুত্বপূর্ণ। এটি না থাকলে `boto3` পুরোনো ধরনে sign করতে পারে এবং S3-এর global address ব্যবহার করতে পারে, যা নতুন bucket-এ upload redirect করে ব্যর্থ করে দিতে পারে।
:::

::: node
```javascript
import { GetObjectCommand, PutObjectCommand, S3Client } from "@aws-sdk/client-s3";
import { getSignedUrl } from "@aws-sdk/s3-request-presigner";

const Bucket = process.env.BUCKET;
const s3 = new S3Client({ requestChecksumCalculation: "WHEN_REQUIRED" });

export const handler = async ({ action, name, key, seconds = 300 }) => {
  if (action === "upload") {
    if (!/^[A-Za-z0-9 _.-]+\.csv$/.test(name)) return { problem: "use a simple name that ends in .csv" };
    const Key = `incoming/${name}`;
    const command = new PutObjectCommand({ Bucket, Key, ContentType: "text/csv" });
    const url = await getSignedUrl(s3, command, {
      expiresIn: seconds,
      signableHeaders: new Set(["content-type"]),
    });
    return { key: Key, url };
  }
  if (!key.startsWith("reports/")) return { problem: "only reports can be downloaded" };
  return { key, url: await getSignedUrl(s3, new GetObjectCommand({ Bucket, Key: key }), { expiresIn: seconds }) };
};
```

এখানে দুটি setting গুরুত্বপূর্ণ। Default-এ এই SDK request-এ file-এর checksum বসায়, কিন্তু sign করার সময় কোনো file থাকে না, তাই link-এ একটি **খালি** file-এর checksum চলে যেত। `WHEN_REQUIRED` সেটি বাদ দেয়। `signableHeaders` content type-কে signature-এর অংশ করে।
:::

4. **Configuration** tab-এ **Environment variables** খুলে `BUCKET` যোগ করুন, value আপনার bucket-এর নাম। **General configuration**-এ memory 256 MB আর timeout 30 সেকেন্ড দিন।

Prefix বেছে নেয় function নিজেই, আর নামও যাচাই করে, তাই caller অন্য কারও object-এর link চাইতে পারে না। আসল system-এ key-তে sign in করা user-এর ID-ও রাখতেন।

### ধাপ 4.4: Link দিয়ে upload করুন

1. **Test** tab-এ এই event দিয়ে **Test** চাপুন:

```json
{ "action": "upload", "name": "march trip.csv" }
```

2. Details খুলে `url`-এর মান কপি করুন, উদ্ধৃতি চিহ্ন ছাড়া।
3. ওপরের icon দিয়ে **CloudShell** খুলুন। সেখানে file-টি বানান:

```bash
mkdir -p ~/dva-s3 && cd ~/dva-s3
printf 'date,item,cents\n2026-03-02,Train ticket,1250\n2026-03-02,Lunch with client,3480\n2026-03-05,Taxi,2215\n' > march.csv
```

Single quote-এর মাঝখানে আপনার link বসিয়ে সেভ করুন। এটি কিছু দেখাবে না:

```bash
URL='PASTE-YOUR-LINK-HERE'
```

Link-টি দিয়ে file upload করুন:

```bash
curl -s -w 'HTTP %{http_code}\n' -T march.csv -H "Content-Type: text/csv" "$URL"
```

**200** পাবেন, আর `curl` কোনো AWS credentials ব্যবহার করেনি। File-টি নতুন `incoming` folder-এ আছে। Link-টি দেখুন: `X-Amz-Expires` হলো সেকেন্ডে এর মেয়াদ, `X-Amz-SignedHeaders` বলে কী কী sign করা হয়েছে, আর `X-Amz-Signature` সবকিছু সুরক্ষিত রাখে।

### ধাপ 4.5: Link-এর অপব্যবহার করে দেখুন

অন্য content type ব্যবহার করুন:

```bash
curl -s -w '\nHTTP %{http_code}\n' -T march.csv -H "Content-Type: text/html" "$URL"
```

অন্য file-এর নাম ব্যবহার করুন:

```bash
curl -s -w '\nHTTP %{http_code}\n' -T march.csv -H "Content-Type: text/csv" \
  "$(echo "$URL" | sed 's/march/other/')"
```

তারপর এই event-গুলোর প্রতিটি দিয়ে function পরীক্ষা করুন। প্রথমটির link দশ সেকেন্ড পরে ব্যবহার করুন:

```json
{ "action": "upload", "name": "late.csv", "seconds": 5 }
```

```json
{ "action": "upload", "name": "../secret.csv" }
```

```json
{ "action": "download", "key": "demo/note.txt" }
```

| যা চেষ্টা করলেন | উত্তর |
| --- | --- |
| অন্য content type বা অন্য নাম | 403, `SignatureDoesNotMatch` |
| মেয়াদ শেষের পরে link | 403, `Request has expired` |
| `../secret.csv` | `use a simple name that ends in .csv` |
| `reports/`-এর বাইরের file | `only reports can be downloaded` |

> **সাধারণ ফাঁদ:** এখানকার মতো **role** দিয়ে sign করা link role-এর temporary credentials শেষ হলেই অচল হয়, অনেক সময় কয়েক ঘণ্টাতেই। 7 দিন চাইলেও তা-ই হয়। ততক্ষণ link বারবার ব্যবহার করা যায়, তাই একে password-এর মতো সামলান।

- [ ] AWS credentials ছাড়াই upload করেছেন
- [ ] Link থেকে 403 আসার তিনটি কারণ বলতে পারেন

## লেভেল 5: নতুন file-এ সাড়া দিন

**লক্ষ্য:** প্রতিটি file এলেই তার যোগফল বের করা, ঠিক একবার।

### তত্ত্ব: Event বারবার আসতে পারে

```flow
কেউ `incoming/`-এ upload করে
S3 function-কে একটি **event** পাঠায়, অন্তত একবার
Function ঠিক সেই **version** পড়ে অঙ্কগুলো যোগ করে
`reports/`-এ লেখে, যদি report আগে থেকে না থাকে
```

তিনটি বিষয় আসল সমস্যা থেকে বাঁচায়:

- **Key আসে URL-encoded হয়ে।** `march trip.csv` আসে `march+trip.csv` হয়ে। Decode না করলে নামে space থাকা প্রতিটি file-এ "no such key" পাবেন।
- **Event বারবার আসতে পারে, ক্রম বদলেও আসতে পারে।** Report-এর নামে version ID থাকে, আর `IfNoneMatch: "*"` মানে "কিছু না থাকলে তবেই লেখো"। একই event আবার এলে **412** আসে, কিছুই বদলায় না।
- **খারাপ file কোনো exception নয়।** Exception হলে Lambda আবার চেষ্টা করত, আর একইভাবে ব্যর্থ হতো। সমস্যা বুঝিয়ে বলা একটি report বেশি কাজের।

### ধাপ 5.1: Function তৈরি করুন

1. ধাপ 4.2-এর মতো Lambda-র জন্য দ্বিতীয় একটি role তৈরি করুন। নাম দিন `dva-lab-add-up-role`, আর `use-files` নামে এই inline policy দিন:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    { "Effect": "Allow", "Action": "s3:GetObjectVersion", "Resource": "arn:aws:s3:::YOUR-BUCKET/incoming/*" },
    { "Effect": "Allow", "Action": "s3:PutObject", "Resource": "arn:aws:s3:::YOUR-BUCKET/reports/*" }
  ]
}
```

2. ধাপ 4.3-এর মতো এই role দিয়ে `dva-lab-add-up` function তৈরি করুন। এরও 256 MB ও 30 সেকেন্ড লাগে, তবে কোনো environment variable লাগে না। এর code:

::: python
```python
import csv
import io
import json
import logging
from urllib.parse import unquote_plus

import boto3
from botocore.exceptions import ClientError

log = logging.getLogger()
log.setLevel("INFO")
s3 = boto3.client("s3")


def add_up(text):
    total = rows = 0
    for number, row in enumerate(csv.DictReader(io.StringIO(text)), start=1):
        cents = row.get("cents") or ""
        if not cents.isdecimal():
            return {"problem": f"row {number}: cents must be a whole number"}
        total += int(cents)
        rows = number
    return {"rows": rows, "totalCents": total}


def report_on(bucket, key, version):
    file = s3.get_object(Bucket=bucket, Key=key, VersionId=version)
    report = {"file": key, **add_up(file["Body"].read().decode("utf-8-sig"))}
    name = key.removeprefix("incoming/")
    try:
        s3.put_object(
            Bucket=bucket,
            Key=f"reports/{name}/{version}.json",
            Body=json.dumps(report),
            ContentType="application/json",
            IfNoneMatch="*",
        )
    except ClientError as error:
        if error.response["Error"]["Code"] != "PreconditionFailed":
            raise
        return "already done"
    return "reported"


def lambda_handler(event, context):
    results = []
    for record in event["Records"]:
        file = record["s3"]["object"]
        key = unquote_plus(file["key"])
        result = report_on(record["s3"]["bucket"]["name"], key, file["versionId"])
        log.info("%s: %s", key, result)
        results.append({"key": key, "result": result})
    return results
```
:::

::: node
```javascript
import { GetObjectCommand, PutObjectCommand, S3Client } from "@aws-sdk/client-s3";

const s3 = new S3Client({});

function addUp(text) {
  const [header, ...rows] = text.trim().split(/\r?\n/).map((line) => line.split(","));
  const column = header.indexOf("cents");
  let totalCents = 0;
  for (const [index, row] of rows.entries()) {
    if (!/^\d+$/.test(row[column] ?? "")) {
      return { problem: `row ${index + 1}: cents must be a whole number` };
    }
    totalCents += Number(row[column]);
  }
  return { rows: rows.length, totalCents };
}

async function reportOn(Bucket, Key, VersionId) {
  const file = await s3.send(new GetObjectCommand({ Bucket, Key, VersionId }));
  const report = { file: Key, ...addUp(await file.Body.transformToString()) };
  try {
    await s3.send(new PutObjectCommand({
      Bucket,
      Key: `reports/${Key.replace(/^incoming\//, "")}/${VersionId}.json`,
      Body: JSON.stringify(report),
      ContentType: "application/json",
      IfNoneMatch: "*",
    }));
  } catch (error) {
    if (error.name !== "PreconditionFailed") throw error;
    return "already done";
  }
  return "reported";
}

export const handler = async ({ Records }) => {
  const results = [];
  for (const { s3: { bucket, object } } of Records) {
    const key = decodeURIComponent(object.key.replaceAll("+", " "));
    const result = await reportOn(bucket.name, key, object.versionId);
    console.log(`${key}: ${result}`);
    results.push({ key, result });
  }
  return results;
};
```

`decodeURIComponent` `+` বদলায় না, তাই code আগে সেটিকে space বানায়। এই সরল reader quote-এর ভেতরের comma বোঝে না। আসল spreadsheet-এর file-এর জন্য একটি CSV library ব্যবহার করুন।
:::

### ধাপ 5.2: S3-কে function-এর সঙ্গে যুক্ত করুন

1. Bucket-এর **Properties** tab-এ **Event notifications** খুঁজে **Create event notification** চাপুন।
2. নাম দিন `new-expense-file`। Prefix `incoming/` ও suffix `.csv` দিন, আর **All object create events**-এ টিক দিন।

![কোন file function-কে চালাবে, তা prefix ও suffix ঠিক করে।](images/s3/event-types.webp)

3. শেষে destination হিসেবে **Lambda function** রাখুন, আর `dva-lab-add-up` বেছে নিন।

![S3 একটি SNS topic বা SQS queue-কেও জানাতে পারে।](images/s3/event-destination.webp)

4. **Save changes** চাপুন।

![Notification সেভ হয়েছে। নিচে EventBridge-এর আলাদা switch আছে।](images/s3/event-added.webp)

নীল বাক্সে লেখা ছিল, function call করতে S3-এর permission লাগে। Console এইমাত্র সেটি দিয়ে দিয়েছে। Function-এর **Configuration**, **Permissions**-এ **resource-based policy** দেখুন। এতে আপনার bucket **ও** account দুটিরই নাম আছে, কারণ bucket-এর ARN-এ account number থাকে না। Code বা CLI দিয়ে করলে এই permission নিজে যোগ করতে হয়, আর তা notification-এর আগেই।

> **অন্তহীন loop এড়িয়ে চলুন।** যে bucket function-কে চালায়, function সেই bucket-এই লেখে। শুধু `incoming/` filter-ই তাকে নিজেকে বারবার চালানো থেকে আটকায়, নইলে খরচ আপনারই হতো। সম্ভব হলে দ্বিতীয় একটি bucket ব্যবহার করুন।

### ধাপ 5.3: Upload করে report পড়ুন

**আগে পাঁচ মিনিট অপেক্ষা করুন।** নতুন বা বদলানো notification সঙ্গে সঙ্গে কাজ করে না। আমাদের পরীক্ষায় সেভ করার এক-দুই মিনিট পরে upload করা file-এর report কখনোই আসেনি, আর target বদলালে প্রায় পাঁচ মিনিট লেগেছে। S3 সেই event-গুলো পরে আর পাঠায় না।

1. Bucket-এ `incoming` খুলে সেখানে `march.csv` ও `broken.csv` upload করুন।
2. ফিরে গিয়ে নতুন `reports` folder খুলুন। প্রতিটি file-এর একটি folder আছে, আর তাতে একটি report। দুটিই খুলুন:

```text
{"file": "incoming/march.csv", "rows": 3, "totalCents": 6945}
{"file": "incoming/broken.csv", "problem": "row 2: cents must be a whole number"}
```

Report নেই? আরেকটু অপেক্ষা করে file-গুলো আবার upload করুন।

### ধাপ 5.4: একই event দুবার পাঠান

1. `incoming`-এ **Show versions** চালু করে `march.csv`-এর version ID কপি করুন।
2. এই event দিয়ে function পরীক্ষা করুন। আপনার bucket-এর নাম ও version ID বসান:

```json
{ "Records": [{ "s3": {
  "bucket": { "name": "YOUR-BUCKET" },
  "object": { "key": "incoming/march.csv", "versionId": "YOUR-VERSION-ID" }
} }] }
```

উত্তর আসে `already done`। Report আবার লেখা হয়নি।

- [ ] দুটি file-এরই report আছে
- [ ] একই event আবার এলে কিছুই হয়নি

> **পরীক্ষার সূত্র:** S3 জানাতে পারে Lambda, SQS, SNS ও EventBridge-কে। SQS ও SNS অবশ্যই **standard** হতে হবে, FIFO নয়। একাধিক target, উন্নত filter বা archive লাগলে **EventBridge** বেছে নিন।

## লেভেল 6: Web page থেকে upload করুন

**লক্ষ্য:** page-এর origin-কে অনুমতি দিয়ে browser থেকে upload চালু করা।

### তত্ত্ব: CORS

**Origin** হলো একটি page-এর scheme, host ও port। এক origin-এর page ইচ্ছামতো অন্য origin-কে call করতে পারে না। Upload-এর আগে browser একটি **preflight** request দিয়ে S3-কে জিজ্ঞেস করে, এই origin অনুমোদিত কি না। **CORS** হলো S3-এর সেই উত্তর।

CORS কাউকে access দেয় না। এটি শুধু **browser**-কে request পাঠাতে দেয়, আর তার জন্য বৈধ link তবু লাগে।

### ধাপ 6.1: ব্যর্থ হতে দেখুন

1. আপনার computer-এ একটি খালি folder-এ এটি `page.html` নামে সেভ করুন:

```html
<!doctype html>
<meta charset="utf-8">
<title>Expense upload</title>
<p><label>Upload link <input id="link" size="60"></label></p>
<p><label>File <input id="file" type="file" accept=".csv"></label></p>
<button id="send">Upload</button>
<p id="result" role="status"></p>
<script>
  document.getElementById("send").onclick = async () => {
    const result = document.getElementById("result");
    const file = document.getElementById("file").files[0];
    try {
      const reply = await fetch(document.getElementById("link").value, {
        method: "PUT",
        headers: { "Content-Type": "text/csv" },
        body: file,
      });
      result.textContent = reply.ok ? "Uploaded" : `S3 refused it: ${reply.status}`;
    } catch (error) {
      result.textContent = `The browser blocked it: ${error.message}`;
    }
  };
</script>
```

2. সেই folder-এ একটি ছোট web server চালু করুন। যেমন `python3 -m http.server 8000 --bind 127.0.0.1`, বা `npx http-server -p 8000 -a 127.0.0.1`।
3. এই event দিয়ে `dva-lab-make-link` পরীক্ষা করুন, আর link কপি করুন:

```json
{ "action": "upload", "name": "from page.csv" }
```

4. `http://localhost:8000/page.html` খুলুন। Link বসান, `march.csv` বেছে নিন, আর **Upload** চাপুন।

![Link ঠিক আছে, কিন্তু browser file-টি পাঠায়ই না।](images/s3/page-blocked.webp)

### ধাপ 6.2: Origin-কে অনুমতি দিন

1. Bucket-এর **Permissions** tab-এর শেষে **Cross-origin resource sharing (CORS)** খুঁজে **Edit** চাপুন।
2. এই rule দিয়ে সেভ করুন:

```json
[
  {
    "AllowedOrigins": ["http://localhost:8000"],
    "AllowedMethods": ["PUT", "GET"],
    "AllowedHeaders": ["content-type"],
    "MaxAgeSeconds": 600
  }
]
```

![এখানে তারকা না দিয়ে নিজের site-এর নাম দিন।](images/s3/cors-rule.webp)

3. নতুন link বানিয়ে বসান, আর আবার **Upload** চাপুন।

![একই page এবার কাজ করে, আর নতুন একটি report আসে।](images/s3/page-uploaded.webp)

Ctrl+C দিয়ে web server থামান।

> **দুই ধরনের format:** console শুধু তালিকাটি চায়। CLI একই তালিকা চায় `{ "CORSRules": [ … ] }`-এর ভেতরে।

- [ ] Page থেকে file upload হয়

## লেভেল 7: বড় file ভাগে ভাগে

**লক্ষ্য:** একটি file ভাগে ভাগে upload করা, এবং মাঝপথে থেমে যাওয়া upload কী রেখে যায় তা খুঁজে বের করা।

### তত্ত্ব: Multipart upload

**Multipart upload** ভাগগুলো আলাদা করে পাঠায়, একই সময়েও পাঠাতে পারে, আর শুধু ব্যর্থ ভাগগুলোই আবার পাঠায়। AWS প্রায় 100 MB থেকে এটি ব্যবহারের পরামর্শ দেয়, আর **5 GB-র ওপরে এটি বাধ্যতামূলক**। Console ও `aws s3 cp` নিজেরাই এটি করে।

| সীমা | মান |
| --- | --- |
| একটি PUT-এ সর্বোচ্চ | 5 GB |
| ভাগ | সর্বোচ্চ 10,000টি, প্রতিটি 5 MiB থেকে 5 GiB; শেষটি ছোট হতে পারে |
| Console-এ সর্বোচ্চ upload | 160 GB |
| সবচেয়ে বড় object | প্রায় 50 TB (পুরোনো উপকরণে 5 TB) |

### ধাপ 7.1: 12 MB upload করুন

CloudShell-এ ল্যাবের folder-এ যান:

```bash
cd ~/dva-s3; export AWS_PAGER=""
```

`YOUR-BUCKET`-এর জায়গায় আপনার bucket-এর নাম বসিয়ে সেভ করুন। এটি কিছু দেখাবে না:

```bash
BUCKET=YOUR-BUCKET
```

12 MB-র একটি file তৈরি করুন:

```bash
head -c 12000000 /dev/urandom > video.bin
```

এটি upload করুন:

```bash
aws s3 cp video.bin "s3://$BUCKET/demo/video.bin"
```

এর ETag ও আকার দেখুন:

```bash
aws s3api head-object --bucket "$BUCKET" --key demo/video.bin --query '[ETag, ContentLength]'
```

ETag শেষ হয় `-2` দিয়ে, যা ভাগের সংখ্যা, তাই এটি file-এর **MD5 নয়**। File-এর বিষয়বস্তু যাচাই করতে SHA-256-এর মতো S3 checksum ব্যবহার করুন।

### ধাপ 7.2: একটি upload অসমাপ্ত রাখুন

6 MB-র একটি ভাগ বানান:

```bash
head -c 6000000 video.bin > part
```

একটি upload শুরু করুন:

```bash
UPLOAD=$(aws s3api create-multipart-upload --bucket "$BUCKET" --key demo/lost.bin \
  --query UploadId --output text)
```

ভাগটি পাঠান, আর কিছু নয়:

```bash
aws s3api upload-part --bucket "$BUCKET" --key demo/lost.bin --upload-id "$UPLOAD" \
  --part-number 1 --body part --query ETag
```

এবার console-এ `lost.bin` খুঁজুন।

![তালিকায় lost.bin নেই, কিন্তু তার 6 MB জমা আছে।](images/s3/no-lost-file.webp)

Upload abort না করা পর্যন্ত **তার খরচ আপনার**। শুধু এই command-ই সেটি দেখায়:

```bash
aws s3api list-multipart-uploads --bucket "$BUCKET" --query "Uploads[].[Key, Initiated]" --output text
```

পরের লেভেলে এমন upload নিজে থেকেই সরে যাবে।

- [ ] ETag শেষ হয়েছে `-2` দিয়ে
- [ ] অসমাপ্ত upload খুঁজে পেয়েছেন

## লেভেল 8: Bucket নিজেই গুছিয়ে নিক

**লক্ষ্য:** পুরোনো version, অসমাপ্ত upload ও পুরোনো file নিজে থেকেই সরানো।

### তত্ত্ব: Lifecycle rule ও storage class

**Lifecycle rule** নির্দিষ্ট কয়েক দিন পরে object সরায় বা মোছে। S3 দিনে একবার rule-গুলো চালায়। এটি না থাকলে versioning চালু bucket শুধু বড়ই হতে থাকে।

| Storage class | কখন বেছে নেবেন | ন্যূনতম চার্জের সময় |
| --- | --- | --- |
| Standard | ঘন ঘন ব্যবহার | নেই |
| Intelligent-Tiering | ব্যবহার অজানা বা বদলায় | নেই |
| Standard-IA, One Zone-IA | কম ব্যবহার, কিন্তু সঙ্গে সঙ্গে চাই; আবার তৈরি করা যায় এমন data-র জন্য One Zone | 30 দিন |
| Glacier Instant Retrieval | মিলিসেকেন্ডে চাই এমন archive | 90 দিন |
| Glacier Flexible Retrieval | কয়েক মিনিট থেকে কয়েক ঘণ্টা অপেক্ষা চলে এমন archive | 90 দিন |
| Glacier Deep Archive | কয়েক ঘণ্টা অপেক্ষা চলে এমন দীর্ঘমেয়াদি archive | 180 দিন |

### ধাপ 8.1: সবকিছু গুছিয়ে রাখুন

1. Bucket-এর **Management** tab-এ **Create lifecycle rule** চাপুন। নাম দিন `tidy-everything`।
2. **Apply to all objects in the bucket** বেছে নিন, আর নিশ্চিত করার বাক্সে টিক দিন।
3. **Permanently delete noncurrent versions of objects** আর **Delete expired object delete markers or incomplete multipart uploads**-এ টিক দিন।

![পাঁচটি action-এর দুটি। প্রতিটির setting নিচে খোলে।](images/s3/lifecycle-actions.webp)

4. Object noncurrent হওয়ার **30** দিন পরে দিন। **Delete incomplete multipart uploads**-এ টিক দিয়ে **7** দিন দিন।
5. **Create rule** চাপুন।

### ধাপ 8.2: পুরোনো upload সরান ও মেয়াদ শেষ করুন

1. `old-expenses` নামে দ্বিতীয় একটি rule তৈরি করুন। Filter রেখে prefix দিন `incoming/`।
2. **Transition current versions of objects between storage classes** আর **Expire current versions of objects**-এ টিক দিন। Object সরাতে টাকা লাগে, তা নিশ্চিত করুন।
3. **30** দিন পরে **Standard-IA**-তে সরান, আর **365** দিন পরে মেয়াদ শেষ করুন।

![সেভ করার আগে timeline পড়ুন। Rule যাচাইয়ের এটিই সেরা উপায়।](images/s3/lifecycle-review.webp)

4. **Create rule** চাপুন।

![দুটি rule-ই চালু। পাতাটিতে 128K সীমাও দেখা যায়।](images/s3/lifecycle-rules.webp)

- Versioning চালু bucket-এ মেয়াদ শেষ হলে একটি **delete marker** যোগ হয়। তারপর প্রথম rule পুরোনো version সরায়।
- Default-এ **128 KB-র ছোট object সরানো হয় না**, কারণ সরানোর খরচ সাশ্রয়ের চেয়ে বেশি হতো। আমাদের ছোট file-গুলো Standard-এই থাকে।

- [ ] দুটি rule-ই চালু আছে
- [ ] Versioning চালু bucket-এ lifecycle rule কেন লাগে, বলতে পারেন

## লেভেল 9: একটি 403-এর কারণ খুঁজুন

**লক্ষ্য:** S3-এর সবচেয়ে সাধারণ error-এর কারণ খোঁজার একটি পদ্ধতি জানা।

### তত্ত্ব: ঠিক ক্রমে প্রশ্ন

```flow
**Error message**-এ কি "expired" বা "signature" আছে? Link ঠিক করুন
কোনো **explicit deny** আছে কি? Bucket policy ও পুরো organisation-এর নিয়ম দেখুন
ঠিক এই ARN-এ এই action-এর **allow** আছে কি? Bucket আর `/*` আলাদা
Object কি **SSE-KMS** দিয়ে encrypted? Caller-এর `kms:Decrypt`-ও লাগে
Object কি **আছে**? `s3:ListBucket` ছাড়া না থাকা key-র উত্তরও 403
```

### ধাপ 9.1: নেই এমন একটি report চান

1. এই event দিয়ে `dva-lab-make-link` পরীক্ষা করুন:

```json
{ "action": "download", "key": "reports/nothing.json" }
```

2. Private window-তে link-টি খুলুন।

`AccessDenied` পাবেন, "not found" নয়। Role-এর `s3:ListBucket` নেই, তাই object-টি আছে কি না S3 সেটিও বলে না। এটি ইচ্ছা করেই করা, কিন্তু মানুষকে বিভ্রান্ত করে। Role-কে bucket-এর ওপর `s3:ListBucket` দিলে উত্তর 404 হতো।

- [ ] যে object নেই, তার জন্য কেন 403 আসে ব্যাখ্যা করতে পারেন

> **পরীক্ষার সূত্র:** "`s3:GetObject` is allowed but access is still denied" আর "encrypted with a customer managed key" একসঙ্গে থাকলে মানে `kms:Decrypt` নেই।

## লেভেল 10: Template থেকে আবার তৈরি করুন

**লক্ষ্য:** একটি file-এ bucket, দুটি function ও সব setting-এর বর্ণনা দেওয়া।

### তত্ত্ব: চক্র ভাঙুন

**AWS SAM** একটি template-এ system-এর বর্ণনা দেয়, আর **AWS CloudFormation** সেটি একটি **stack** হিসেবে তৈরি করে। `S3` event notification **এবং** permission, দুটিই যোগ করে।

Notification-এর জন্য bucket-এর function লাগে। Function-এর setting-এ `!Ref Files` থাকলে function-এরও bucket লাগত, আর CloudFormation **circular dependency** দেখিয়ে থেমে যেত। দুই জায়গায় নামটি parameter হিসেবে ব্যবহার করলে সেই চক্র ভাঙে।

`S3` event শুধু **একই template**-এর bucket-এর সঙ্গে কাজ করে। আগে থেকে থাকা bucket-এর জন্য EventBridge ব্যবহার করুন।

### ধাপ 10.1: File-গুলো প্রস্তুত করুন

::: python
আপনার computer-এ ধাপ 4.3-এর code দিয়ে `make_link.zip` আর ধাপ 5.1-এর code দিয়ে `add_up.zip` বানান। প্রতিটিতে `lambda_function.py` নামে একটি file থাকবে, zip-এর একেবারে ওপরে, কোনো folder-এর ভেতরে নয়।
:::

::: node
আপনার computer-এ ধাপ 4.3-এর code দিয়ে `make_link.zip` আর ধাপ 5.1-এর code দিয়ে `add_up.zip` বানান। প্রতিটিতে `index.mjs` নামে একটি file থাকবে, zip-এর একেবারে ওপরে, কোনো folder-এর ভেতরে নয়।
:::

এটি `template.yaml` নামে সেভ করুন:

```yaml
AWSTemplateFormatVersion: "2010-09-09"
Transform: AWS::Serverless-2016-10-31
Description: DVA lab - an inbox for expense files

Parameters:
  Runtime:
    Type: String
    Default: python3.13
    AllowedValues: [python3.13, nodejs24.x]
  Handler:
    Type: String
    Default: lambda_function.lambda_handler
    AllowedValues: [lambda_function.lambda_handler, index.handler]
  CodeBucket:
    Type: String
  BucketName:
    Type: String

Globals:
  Function:
    Runtime: !Ref Runtime
    Handler: !Ref Handler
    Architectures: [arm64]
    Timeout: 30
    MemorySize: 256
    Environment:
      Variables:
        BUCKET: !Ref BucketName

Resources:
  Files:
    Type: AWS::S3::Bucket
    Properties:
      BucketName: !Ref BucketName
      VersioningConfiguration:
        Status: Enabled
      CorsConfiguration:
        CorsRules:
          - AllowedOrigins: ["http://localhost:8000"]
            AllowedMethods: [PUT, GET]
            AllowedHeaders: [content-type]
            MaxAge: 600
      LifecycleConfiguration:
        Rules:
          - Id: tidy-everything
            Status: Enabled
            NoncurrentVersionExpiration:
              NoncurrentDays: 30
            AbortIncompleteMultipartUpload:
              DaysAfterInitiation: 7

  HttpsOnly:
    Type: AWS::S3::BucketPolicy
    Properties:
      Bucket: !Ref Files
      PolicyDocument:
        Version: "2012-10-17"
        Statement:
          - Effect: Deny
            Principal: "*"
            Action: s3:*
            Resource:
              - !GetAtt Files.Arn
              - !Sub "${Files.Arn}/*"
            Condition:
              Bool:
                aws:SecureTransport: false

  MakeLink:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri:
        Bucket: !Ref CodeBucket
        Key: make_link.zip
      Policies:
        - Version: "2012-10-17"
          Statement:
            - Effect: Allow
              Action: s3:PutObject
              Resource: !Sub "arn:aws:s3:::${BucketName}/incoming/*"
            - Effect: Allow
              Action: s3:GetObject
              Resource: !Sub "arn:aws:s3:::${BucketName}/reports/*"

  AddUp:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri:
        Bucket: !Ref CodeBucket
        Key: add_up.zip
      Policies:
        - Version: "2012-10-17"
          Statement:
            - Effect: Allow
              Action: s3:GetObjectVersion
              Resource: !Sub "arn:aws:s3:::${BucketName}/incoming/*"
            - Effect: Allow
              Action: s3:PutObject
              Resource: !Sub "arn:aws:s3:::${BucketName}/reports/*"
      Events:
        NewExpenses:
          Type: S3
          Properties:
            Bucket: !Ref Files
            Events: s3:ObjectCreated:*
            Filter:
              S3Key:
                Rules:
                  - { Name: prefix, Value: incoming/ }
                  - { Name: suffix, Value: .csv }

Outputs:
  MakeLink:
    Value: !Ref MakeLink
```

**S3**-তে আরেকটি bucket তৈরি করুন। নাম দিন `dva-lab-files-code-` আর এলোমেলো কিছু অক্ষর ও সংখ্যা, তারপর তিনটি file-ই এতে upload করুন। নিচে `YOUR-CODE-BUCKET` মানে এই bucket-এর নাম।

### ধাপ 10.2: CloudFormation-এর জন্য role তৈরি করুন

নিজের role না থাকলে stack আপনার সব permission ব্যবহার করত। আগে একটি সীমিত role বানান।

1. IAM-এ একটি role তৈরি করুন। **AWS service** রাখুন, **CloudFormation** বেছে নিন, আর এর নিচের **CloudFormation** use case select করুন। নাম দিন `dva-lab-cfn-role`।
2. `build-files-stack` নামে এই inline policy যোগ করুন:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "ReadTheCode",
      "Effect": "Allow",
      "Action": "s3:GetObject",
      "Resource": "arn:aws:s3:::dva-lab-files-code-*/*"
    },
    {
      "Sid": "UseTheSamTransform",
      "Effect": "Allow",
      "Action": "cloudformation:CreateChangeSet",
      "Resource": "arn:aws:cloudformation:ap-southeast-1:aws:transform/Serverless-2016-10-31"
    },
    {
      "Sid": "ManageTheBucket",
      "Effect": "Allow",
      "Action": [
        "s3:CreateBucket", "s3:DeleteBucket", "s3:ListBucket", "s3:GetBucket*", "s3:PutBucket*",
        "s3:DeleteBucketPolicy", "s3:GetLifecycleConfiguration", "s3:PutLifecycleConfiguration"
      ],
      "Resource": "arn:aws:s3:::dva-lab-files-*-stack"
    },
    {
      "Sid": "ManageTheFunctions",
      "Effect": "Allow",
      "Action": "lambda:*",
      "Resource": "arn:aws:lambda:ap-southeast-1:*:function:dva-lab-files-*"
    },
    {
      "Sid": "ManageTheFunctionRoles",
      "Effect": "Allow",
      "Action": [
        "iam:CreateRole", "iam:DeleteRole", "iam:GetRole", "iam:PassRole",
        "iam:AttachRolePolicy", "iam:DetachRolePolicy", "iam:GetRolePolicy",
        "iam:PutRolePolicy", "iam:DeleteRolePolicy", "iam:TagRole", "iam:UntagRole"
      ],
      "Resource": "arn:aws:iam::*:role/dva-lab-files-*"
    }
  ]
}
```

এটি শুধু `-stack` দিয়ে শেষ হওয়া bucket পরিচালনা করতে পারে, তাই আপনার প্রথম bucket এর হাত থেকে নিরাপদ।

### ধাপ 10.3: Stack তৈরি করুন

1. এই **quick create** link-টি খুলুন। `YOUR-CODE-BUCKET` দুইবার আর `YOUR-BUCKET` একবার বদলান। এর পরের `-stack` রেখে দিন:

```text
https://ap-southeast-1.console.aws.amazon.com/cloudformation/home?region=ap-southeast-1#/stacks/create/review?templateURL=https://YOUR-CODE-BUCKET.s3.ap-southeast-1.amazonaws.com/template.yaml&stackName=dva-lab-files&param_CodeBucket=YOUR-CODE-BUCKET&param_BucketName=YOUR-BUCKET-stack
```

::: python
2. দুটি bucket-ই আগে থেকে বসানো আছে। `lambda_function.lambda_handler` ও `python3.13` রাখুন।
:::

::: node
2. দুটি bucket-ই আগে থেকে বসানো আছে। `index.handler` ও `nodejs24.x` বেছে নিন।
:::

3. **Permissions**-এ `dva-lab-cfn-role` select করুন।
4. শেষের বাক্সগুলো পড়ে টিক দিন, আর **Create stack** চাপুন।
5. **Resources** tab খুলে সব complete না হওয়া পর্যন্ত refresh করুন। প্রায় দুই মিনিট লাগে।

![সাতটি resource। Role আর S3-এর permission যোগ করেছে SAM।](images/s3/stack-resources.webp)

### ধাপ 10.4: চালিয়ে দেখুন

ধাপ 5.3-এর মতো পাঁচ মিনিট অপেক্ষা করুন। তারপর নতুন bucket-এর `incoming` folder-এ `march.csv` upload করুন। `reports`-এ একটি report আসবে।

- [ ] Stack complete, আর একটি report লেখা হয়েছে
- [ ] Circular dependency ব্যাখ্যা করতে পারেন

## কোনো সমস্যা হলে

| যা দেখছেন | সম্ভাব্য কারণ | যা করবেন |
| --- | --- | --- |
| `BucketAlreadyExists` | নামটি অন্য কারও | শেষে অন্য এলোমেলো অক্ষর দিন |
| 403 `AccessDenied` | অনুমতি নেই, deny আছে, বা object নেই | লেভেল 9-এর প্রশ্নগুলো ধরে এগোন |
| 403 `SignatureDoesNotMatch` | Method, key বা sign করা header আলাদা | যে `Content-Type` sign করা হয়েছে ঠিক সেটিই পাঠান |
| 403 `Request has expired` | Link বা signer-এর credentials পুরোনো | নতুন link বানান |
| 412 `PreconditionFailed` | Object আগে থেকেই আছে | একই event আবার এলে এটিই প্রত্যাশিত |
| নামে space থাকলে function-এ `NoSuchKey` | Key decode করা হয়নি | Decode করুন, `+`-কে space ধরে |
| `Unable to validate the following destination configurations` | S3 function-কে call করতে পারে না | তালিকা থেকে function বেছে নিন, যাতে console permission যোগ করে |
| Function কখনো চলে না | Notification মাত্র কয়েক মিনিটের পুরোনো, বা filter মেলে না | পাঁচ মিনিট অপেক্ষা করে আবার upload করুন, আর key-র সঙ্গে filter মেলান |
| Browser-এ CORS error | Origin, method বা header অনুমোদিত নয় | ধাপ 6.2-এর rule-এর সঙ্গে মেলান |
| Console CORS rule নেয় না | সেটি `CORSRules`-এর ভেতরে আছে | শুধু তালিকাটি দিন |
| `BucketNotEmpty` | File, পুরোনো version বা delete marker রয়ে গেছে | আগে **Empty** চাপুন |

## Clean up

শুধু এই ল্যাবে যা তৈরি হয়েছে, তা-ই মুছুন। নিশ্চিত করার আগে প্রতিটি পাতার নাম পড়ুন, কারণ মুছে ফেললে আর ফেরানো যায় না। কোনো লেভেল বাদ দিয়ে থাকলে এখানেও সেটির জিনিস বাদ দিন।

1. **Bucket খালি করুন:** S3-তে আপনার `dva-lab-files-` bucket select করে **Empty** চাপুন। `-stack` দিয়ে শেষ হওয়া bucket ও `dva-lab-files-code-` bucket-এও একই কাজ করুন।

![Empty শুধু এই একটি bucket-এর সব object, পুরোনো version ও delete marker সরায়।](images/s3/empty-bucket.webp)

2. **Stack:** CloudFormation-এ `dva-lab-files` খুলে **Delete stack** চাপুন। এটি চলে যাওয়া পর্যন্ত অপেক্ষা করুন। এর জন্য `dva-lab-cfn-role` লাগে, তাই সেই role আগে মুছবেন না।
3. **Bucket:** আপনার প্রথম bucket ও code bucket মুছুন। অসমাপ্ত upload-ও bucket-এর সঙ্গে চলে যায়।
4. **Function:** Lambda-তে `dva-lab-make-link` ও `dva-lab-add-up` মুছুন।
5. **Log:** CloudWatch-এ `/aws/lambda/dva-lab-` দিয়ে শুরু log group-গুলো মুছুন, যদি সেগুলো এই ল্যাবের হয়।
6. **Role:** IAM-এ `dva-lab-link-role`, `dva-lab-add-up-role` ও `dva-lab-cfn-role` মুছুন।
7. **CloudShell:** `rm -rf ~/dva-s3` চালান।

- [ ] কোনো `dva-lab` bucket, function, role বা stack বাকি নেই
- [ ] একদিন পরে billing page দেখেছেন

## Flashcards

- S3-তে কি folder আছে? :: না। Slash হলো key-র অংশ, আর tool-গুলো prefix দিয়ে key দলে ভাগ করে।
- নতুন object default-এ কীভাবে encrypt হয়? :: SSE-S3 দিয়ে, যার key S3 নিজে সামলায়।
- Versioning চালু bucket-এ version ID ছাড়া object মুছলে কী হয়? :: একটি delete marker যোগ হয়। পুরোনো version থেকে যায়।
- Presigned URL কী করতে পারে? :: মেয়াদ শেষ হওয়া পর্যন্ত একটি object-এ একটি action, signer-এর permission দিয়ে।
- 7 দিনের জন্য বানানো link কয়েক ঘণ্টা পরেই ব্যর্থ হলো। কেন? :: Temporary credentials দিয়ে sign করা হয়েছিল, যার মেয়াদ শেষ হয়ে গেছে।
- S3 event-এর key কেন decode করতে হয়? :: এটি URL-encoded হয়ে আসে, space হয়ে যায় `+`।
- Object না থাকলে তবেই write সফল হবে, কীভাবে? :: `If-None-Match: *` পাঠান। নইলে S3 412 ফেরত দেয়।
- S3 দিয়ে function যেন নিজেকেই বারবার না চালায়, কীভাবে? :: Prefix filter দিন, বা অন্য bucket-এ লিখুন।
- Multipart upload কখন বাধ্যতামূলক? :: 5 GB-র বড় object-এ। প্রায় 100 MB থেকে পরামর্শ দেওয়া হয়।
- অসমাপ্ত upload-এর ভাগগুলো কীসে সরে? :: `AbortIncompleteMultipartUpload`-সহ একটি lifecycle rule।
- CORS কি bucket-এ access দেয়? :: না। এটি শুধু browser-কে request পাঠাতে দেয়, permission তবু লাগে।
- যে object নেই, সেটি কেন 403 দিতে পারে? :: Caller-এর `s3:ListBucket` নেই, তাই object না থাকার কথা S3 জানায় না।

## Sources

- [Creating a bucket](https://docs.aws.amazon.com/AmazonS3/latest/userguide/create-bucket-overview.html)
- [Emptying a bucket](https://docs.aws.amazon.com/AmazonS3/latest/userguide/empty-bucket.html)
- [AWS CloudShell](https://docs.aws.amazon.com/cloudshell/latest/userguide/welcome.html)
- [Presigned URLs](https://docs.aws.amazon.com/AmazonS3/latest/userguide/using-presigned-url.html)
- [Uploading with presigned URLs](https://docs.aws.amazon.com/AmazonS3/latest/userguide/PresignedUrlUploadObject.html)
- [Conditional writes](https://docs.aws.amazon.com/AmazonS3/latest/userguide/conditional-writes.html)
- [Delete markers](https://docs.aws.amazon.com/AmazonS3/latest/userguide/DeleteMarker.html)
- [Event notifications](https://docs.aws.amazon.com/AmazonS3/latest/userguide/EventNotifications.html)
- [Event message structure](https://docs.aws.amazon.com/AmazonS3/latest/userguide/notification-content-structure.html)
- [Using Lambda with S3](https://docs.aws.amazon.com/lambda/latest/dg/with-s3.html)
- [CORS](https://docs.aws.amazon.com/AmazonS3/latest/userguide/cors.html)
- [Multipart upload](https://docs.aws.amazon.com/AmazonS3/latest/userguide/mpuoverview.html)
- [Multipart upload limits](https://docs.aws.amazon.com/AmazonS3/latest/userguide/qfacts.html)
- [Lifecycle transitions](https://docs.aws.amazon.com/AmazonS3/latest/userguide/lifecycle-transition-general-considerations.html)
- [Encryption with customer-provided keys](https://docs.aws.amazon.com/AmazonS3/latest/userguide/ServerSideEncryptionCustomerKeys.html)
- [Bucket naming rules](https://docs.aws.amazon.com/AmazonS3/latest/userguide/bucketnamingrules.html)
- [GetObject permissions](https://docs.aws.amazon.com/AmazonS3/latest/API/API_GetObject.html)
- [SAM S3 event](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/sam-property-function-s3.html)

## Question 1

**Domain:** Security
**Topic:** Presigned URLs

একটি Lambda function এমন presigned download link বানায়, যা 3 দিন কাজ করার কথা। User-রা বলছেন link সেদিনই কাজ করা বন্ধ করে দেয়। Link-গুলোতে 259,200 সেকেন্ডের মেয়াদ দেওয়া আছে।

কারণ কী?

- A. Presigned URL 12 ঘণ্টার বেশি টিকতে পারে না
- B. Bucket-এর CORS configuration-এ `MaxAgeSeconds` কম
- C. Link-গুলো function role-এর temporary credentials দিয়ে sign করা, যার মেয়াদ আগেই শেষ হয়
- D. Presigned URL একবারই ব্যবহার করা যায়

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Link-এর নিজের মেয়াদ যা-ই হোক, যে credentials দিয়ে sign করা হয়েছে তার মেয়াদ শেষ হলে link-ও অচল হয়। SDK দিয়ে সীমা 7 দিন; 12 ঘণ্টা হলো console-এর সীমা। `MaxAgeSeconds` ঠিক করে browser preflight-এর উত্তর কতক্ষণ মনে রাখবে। মেয়াদ শেষ হওয়া পর্যন্ত link বারবার ব্যবহার করা যায়।

</details>

## Question 2

**Domain:** Troubleshooting and Optimization
**Topic:** S3 event notifications

একটি function bucket-এ upload হওয়া প্রতিটি ছবির thumbnail বানিয়ে একই bucket-এ সেভ করে। Release-এর কিছু পরেই invocation ও বিল হঠাৎ বেড়ে যায়, যদিও অল্প ছবি upload হয়।

Developer-এর কী করা উচিত?

- A. Function-এর timeout কমানো
- B. Notification শুধু `uploads/` prefix-এ সীমাবদ্ধ করা, আর thumbnail অন্য prefix-এ লেখা
- C. Bucket-এ versioning চালু করা
- D. Notification একটি SQS FIFO queue-তে পাঠানো

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** প্রতিটি thumbnail নতুন একটি object, তাই এটি function-কে আবার চালায়, অন্তহীন loop-এ। Prefix filter বা আলাদা bucket সেই loop ভাঙে। কম timeout-এ প্রতিবারের খরচ কমতে পারে, কিন্তু চলা থামে না। কোন event পাঠানো হবে, versioning তা বদলায় না। FIFO queue S3-এর destination হিসেবে সমর্থিত নয়, আর queue দিয়ে loop-ও থামত না।

</details>

## Question 3

**Domain:** Security
**Topic:** S3 encryption

একটি application-এর role `arn:aws:s3:::invoices/*`-এ `s3:GetObject` অনুমোদন করে। এটি কিছু object পড়তে পারে, কিন্তু customer managed KMS key দিয়ে encrypt করা object-এ `AccessDenied` পায়। কোনো bucket policy access আটকায় না।

কী নেই?

- A. Object-গুলোতে `s3:GetObjectAcl`
- B. Bucket-এ `s3:ListBucket`
- C. Key-তে `kms:Encrypt`
- D. Key-তে `kms:Decrypt`

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** SSE-KMS object ফেরত দিতে S3 caller-এর হয়ে KMS-কে তার data key decrypt করতে বলে, তাই caller-এর `kms:Decrypt` লাগে, আর key policy-তেও তার অনুমতি থাকতে হয়। `kms:Encrypt` পড়ার কাজে লাগে না। Object পড়তে তার ACL লাগে না। `s3:ListBucket` ঠিক করে না-থাকা object-এ 404 আসবে নাকি 403, কিন্তু এই object-গুলো আছে।

</details>

## Question 4

**Domain:** Development with AWS Services
**Topic:** Multipart upload

একটি mobile app অনির্ভরযোগ্য network-এ 8 GB video S3-তে upload করে। Upload প্রায়ই শেষের দিকে ব্যর্থ হয়ে আবার শুরু থেকে চলে। Storage-এর বিলও সম্পন্ন video-র সংখ্যার চেয়ে দ্রুত বাড়ছে।

Developer-এর কোন দুটি কাজ করা উচিত? (Select TWO.)

- A. Multipart upload ব্যবহার করা, আর শুধু ব্যর্থ ভাগ আবার পাঠানো
- B. বেশি timeout দিয়ে একটিমাত্র PUT request ব্যবহার করা
- C. অসমাপ্ত multipart upload abort করে এমন lifecycle rule যোগ করা
- D. Video-গুলো S3 Glacier Deep Archive-এ রাখা
- E. Block Public Access চালু করা

<details>
<summary>Answer</summary>

**Answer:** A, C

**Explanation:** 5 GB-র ওপরে multipart upload বাধ্যতামূলক, আর এতে শুধু ব্যর্থ অংশ আবার পাঠাতে হয়। পরিত্যক্ত upload-এর ভাগগুলো abort না করা পর্যন্ত জমা থাকে ও চার্জ হয়, lifecycle rule সেটি করতে পারে। একটি PUT-এর সীমা 5 GB। অন্য storage class upload-কে নির্ভরযোগ্য করে না, পরিত্যক্ত ভাগও সরায় না। Block Public Access হলো access-এর বিষয়।

</details>

## Question 5

**Domain:** Development with AWS Services
**Topic:** Idempotency

S3 কখনো কখনো একই event দুবার পাঠায়, আর তখন একটি function-এর দুটি copy একই file-এর জন্য ফলাফল তৈরি করে। Developer চান সবচেয়ে কম বাড়তি infrastructure দিয়ে দ্বিতীয় write ফিরিয়ে দেওয়া হোক।

Developer-এর কী করা উচিত?

- A. File ও তার version দিয়ে তৈরি key ব্যবহার করে `If-None-Match: *` header-সহ ফলাফল লেখা
- B. `HeadObject` দিয়ে ফলাফল নেই দেখে নিয়ে তারপর লেখা
- C. Function-এর reserved concurrency 1 করা
- D. প্রতিটি file-এর lock রাখে এমন একটি DynamoDB table যোগ করা

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Conditional write S3 নিজেই যাচাই করে, তাই একটি write-ই সফল হয়, অন্যটি error পায়। `HeadObject` দিয়ে দুটি copy-ই দেখতে পারে কিছু নেই, তারপর দুটিই লেখে। Concurrency 1 হলে একসঙ্গে চলা বন্ধ হয়, কিন্তু একই event আবার চলে ফলাফল overwrite করত। Lock table কাজ করতে পারে, কিন্তু তাতে infrastructure বাড়ে।

</details>
