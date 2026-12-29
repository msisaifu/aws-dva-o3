# দিন 3: AWS Lambda-র মূল বিষয়

**Domain:** Development with AWS Services (30%)

আজ আপনি একটি function লিখবেন, সেটিকে অন্য service-এর সঙ্গে যুক্ত করবেন এবং ব্যর্থ হলে কী ঘটে তা শিখবেন। দিন শেষে যেকোনো trigger দেখে আপনি বলতে পারবেন, function-টি কে invoke করে, কে অপেক্ষা করে আর কে retry করে।

## Objectives

- [ ] handler, runtime, layer, version ও alias ব্যাখ্যা করা
- [ ] কোনো trigger synchronous, asynchronous, নাকি event source mapping, তা চিহ্নিত করা
- [ ] যুক্তিসঙ্গত timeout, memory size ও execution role ঠিক করা
- [ ] S3, API Gateway, SQS, SNS ও EventBridge কীভাবে Lambda invoke করে, তা বর্ণনা করা

## Core concepts

### একটি function-এর গঠন

```python
import json
import logging
import os

logger = logging.getLogger()
logger.setLevel(os.environ.get("LOG_LEVEL", "INFO"))   # runs once per environment

def handler(event, context):                           # runs for every invocation
    logger.info(json.dumps({"requestId": context.aws_request_id}))
    return {"ok": True}
```

| অংশ | অর্থ |
| --- | --- |
| Handler | যে method Lambda call করে। লেখা হয় `file.function` আকারে, যেমন `app.handler` |
| `event` | Input। কোন service পাঠিয়েছে, তার ওপর এর গঠন নির্ভর করে। |
| `context` | এই invocation-এর তথ্য, যেমন request ID ও বাকি সময় |
| Runtime | ভাষার environment, যেমন Python বা Node.js |
| Layer | Shared library বা ফাইল, প্রতি function-এ সর্বোচ্চ 5টি |
| Environment variables | Configuration, সব মিলিয়ে সর্বোচ্চ 4 KB |

Handler-এর বাইরের কোড চলে শুধু নতুন execution environment চালু হওয়ার সময়। এটিই **cold start**। পরের request-গুলো একই environment আবার ব্যবহার করতে পারে, যাকে বলে **warm start**। তাই SDK client handler-এর বাইরে তৈরি করুন।

### সেটিং

| Setting | Default বা সীমা | পরামর্শ |
| --- | --- | --- |
| Timeout | Default 3 সেকেন্ড, সর্বোচ্চ 30 মিনিট | স্বাভাবিক অবস্থায় সবচেয়ে বেশি যত সময় লাগে, তার একটু ওপরে রাখুন |
| Memory | 128 MB থেকে 10,240 MB | Memory বাড়ালে CPU-ও বাড়ে |
| Ephemeral storage (`/tmp`) | 512 MB থেকে 10,240 MB | শুধু অস্থায়ী ফাইলের জন্য |

> পুরোনো কোর্সে সর্বোচ্চ timeout 15 মিনিট শেখানো হয়। AWS documentation-এ এখন 1,800 সেকেন্ড, অর্থাৎ 30 মিনিট দেওয়া আছে।

### দুই ধরনের permission

এ দুটি গুলিয়ে ফেলা খুব সাধারণ একটি ভুল:

| প্রশ্ন | কী দিয়ে নিয়ন্ত্রিত হয় |
| --- | --- |
| **Function কী করতে** পারে? | Execution role (identity-based policy) |
| **Function-টি কে invoke করতে** পারে? | Function-এর resource-based policy, অথবা caller-এর IAM permission |

```flow
S3 function-টি invoke করতে চায়
Function-এর **resource-based policy**-তে S3-এর অনুমতি থাকতে হবে
Function চলে এবং DynamoDB-তে লিখতে চায়
Function-এর **execution role**-এ `dynamodb:PutItem`-এর অনুমতি থাকতে হবে
```

SQS আলাদা। এখানে Lambda নিজেই queue **poll** করে। তাই message পড়ার permission execution role-এ দিতে হয়, resource-based policy-তে নয়।

### Invocation-এর ধরন

| Service | Invocation-এর ধরন | Error হলে কে retry করে |
| --- | --- | --- |
| API Gateway | Synchronous | Client |
| S3 | Asynchronous | Lambda, আরও 2 বার |
| SNS | Asynchronous | Lambda, আরও 2 বার |
| EventBridge | Asynchronous | Lambda, আরও 2 বার |
| SQS | Event source mapping | Visibility timeout শেষে message queue-এ ফিরে আসে |

**কোনটি হবে?** এই প্রশ্নগুলো ক্রমানুসারে করুন:

```flow
Caller-এর কি ফলাফল এখনই দরকার?
হ্যাঁ: **synchronous** | না: পরের ধাপে যান
Lambda কি কোনো queue বা stream থেকে পড়ে?
হ্যাঁ: **event source mapping** | না: **asynchronous**
```

### Dead-letter সামলানো

| Trigger | ব্যর্থ event কোথায় যায় |
| --- | --- |
| Asynchronous | **Function**-এ configure করা destination বা DLQ-তে |
| SQS | **Source queue**-তে configure করা DLQ-তে |
| Synchronous | কোথাও না। Caller error পায় এবং তাকেই তা সামলাতে হয়। |

প্রথম দুটির কোনোটি না থাকলে, শেষ চেষ্টার পর asynchronous event ফেলে দেওয়া হয়।

### প্রতিটি service থেকে আসা event

Source অনুযায়ী function-কে আলাদা আলাদা গঠন থেকে ডেটা বের করতে হয়:

| Source | ডেটা কোথায় থাকে |
| --- | --- |
| S3 | `event["Records"][0]["s3"]["object"]["key"]`, URL-encoded |
| SQS | `event["Records"][i]["body"]`, একটি string |
| SNS | `event["Records"][0]["Sns"]["Message"]`, একটি string |
| EventBridge | `event["detail"]`, আগে থেকেই object |
| API Gateway proxy | `event["body"]`, একটি string, যা null হতে পারে |

S3 object key URL-encoded হয়ে আসে। তাই `my photo.jpg` নামের ফাইল আসে `my+photo.jpg` হিসেবে। `urllib.parse.unquote_plus` দিয়ে decode করুন, নইলে `GetObject` ব্যর্থ হবে।

### Version, alias ও concurrency

- `$LATEST` হলো সম্পাদনাযোগ্য কপি। **Version** হলো অপরিবর্তনীয় একটি snapshot।
- **Alias**, যেমন `prod`, একটি version-কে নির্দেশ করে। Caller-কে alias ব্যবহার করতে দিন, আর release-এর সময় alias-টি নতুন version-এ সরিয়ে নিন।
- **Concurrency** হলো একই সময়ে যতগুলো request সামলানো হচ্ছে তার সংখ্যা। Account-এর default সীমা প্রতি Region-এ 1,000, তবে নতুন account-এ শুরুতে কম হতে পারে। সীমার বেশি request এলে 429 error দিয়ে throttle করা হয়।
- **Reserved concurrency** একটি function-এর ভাগ নিশ্চিত করে, আবার তার সর্বোচ্চ সীমাও বেঁধে দেয়। **Provisioned concurrency** cold start এড়াতে environment প্রস্তুত রাখে, তবে বাড়তি খরচ হয়। দিন 23-এ দুটিই বিস্তারিত আছে।

## Exam traps and keywords

| প্রশ্নে যা দেখবেন | যা ভাববেন |
| --- | --- |
| "Function times out after 3 seconds" | Default timeout কখনো বদলানো হয়নি |
| "`AccessDenied` when the function writes to a table" | Execution role |
| "S3 can't invoke the function" | Function-এর resource-based policy |
| "Share a library between functions" | Layer |
| "Callers shouldn't change when we deploy" | Alias |
| "Large package with custom system libraries" | Container image |

- **ফাঁদ: global variable-এ state রাখা।** অন্য environment-এ তা থাকবে না, আর এই environment-ও হারিয়ে যেতে পারে।
- **ফাঁদ: সাধারণ environment variable হিসেবে secret রাখা।** Secrets Manager বা Parameter Store ব্যবহার করুন।
- **ফাঁদ: প্রতিটি event একবারই আসবে ধরে নেওয়া।** Asynchronous ও SQS delivery-তে একই event আবার আসতে পারে, তাই function-টি idempotent করুন।

## Hands-on lab

এমন একটি function তৈরি করুন, যা input যাচাই করে, request ID log করে এবং একটি structured response ফেরত দেয়। এতে খরচ সামান্য হবে, বা একেবারেই হবে না।

এটি `app.py` নামে সেভ করুন:

```python
import json
import logging

logger = logging.getLogger()
logger.setLevel("INFO")

def respond(status, payload):
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(payload),
    }

def handler(event, context):
    request_id = context.aws_request_id
    title = event.get("title")
    if not isinstance(title, str) or not title.strip():
        logger.warning(json.dumps({"requestId": request_id, "error": "invalid title"}))
        return respond(400, {"error": "title is required", "requestId": request_id})
    logger.info(json.dumps({"requestId": request_id, "message": "note accepted"}))
    return respond(200, {"title": title.strip(), "requestId": request_id})
```

- [ ] এমন একটি execution role তৈরি করুন, যা Lambda assume করতে পারে। শুধু `AWSLambdaBasicExecutionRole` attach করুন।
- [ ] `zip function.zip app.py` দিয়ে function-টি package করুন।
- [ ] নিচের command দিয়ে, নিজের account ID বসিয়ে function-টি তৈরি করুন।
- [ ] প্রথমে একটি সঠিক title দিয়ে, তারপর খালি title দিয়ে invoke করুন। ফলাফল দুটি মিলিয়ে দেখুন।
- [ ] `--invocation-type Event` দিয়ে invoke করুন। লক্ষ করুন, 202 status পাবেন কিন্তু কোনো ফলাফল পাবেন না।
- [ ] `aws logs tail /aws/lambda/dva-notes --since 10m` দিয়ে আপনার request ID খুঁজে বের করুন।
- [ ] পাঁচ সেকেন্ডের একটি sleep যোগ করে invoke করুন। Timeout হওয়া দেখুন, তারপর timeout 10 সেকেন্ড করুন।
- [ ] Role না বদলে `list_buckets`-এর একটি call যোগ করুন। `AccessDenied` message-টি পড়ুন এবং কোন policy বদলালে এটি ঠিক হবে, তা চিহ্নিত করুন।
- [ ] একটি version publish করুন এবং সেটিকে নির্দেশ করে এমন একটি `prod` alias তৈরি করুন।
- [ ] দিন 4 করার পরিকল্পনা থাকলে function-টি রেখে দিন। নইলে function, এর role ও log group মুছে ফেলুন।

```bash
aws lambda create-function --function-name dva-notes \
  --runtime python3.13 --handler app.handler \
  --zip-file fileb://function.zip \
  --role arn:aws:iam::ACCOUNT_ID:role/dva-notes-role

aws lambda invoke --function-name dva-notes \
  --cli-binary-format raw-in-base64-out \
  --payload '{"title": "Study Lambda"}' response.json
```

## Flashcards

- Lambda-র default timeout কত? :: 3 সেকেন্ড।
- একটি function কী কী access করতে পারবে, তা কী নিয়ন্ত্রণ করে? :: এর execution role।
- S3-কে function invoke করার অনুমতি দেয় কোনটি? :: Function-এর একটি resource-based policy।
- S3 কীভাবে Lambda invoke করে? :: Asynchronously।
- API Gateway কীভাবে proxy function invoke করে? :: Synchronously।
- Lambda কীভাবে SQS message পায়? :: Event source mapping-এর মাধ্যমে queue poll করে।
- Lambda consumer-এর জন্য SQS permission কোথায় দিতে হয়? :: Function-এর execution role-এ।
- Handler-এর বাইরের কোড কী করে? :: প্রতিটি নতুন environment-এ একবার চলে, তাই warm invocation-গুলো এর ফলাফল আবার ব্যবহার করতে পারে।
- Alias কেন ব্যবহার করা হয়? :: এটি একটি স্থির নাম, যা কোনো version-কে নির্দেশ করে। তাই deploy করলে caller-কে কিছু বদলাতে হয় না।
- Event থেকে পাওয়া S3 key decode করতে হয় কেন? :: Key URL-encoded হয়ে আসে, তাই decode না করলে space ও বিশেষ চিহ্ন মেলে না।

## Sources

- [Lambda quotas](https://docs.aws.amazon.com/lambda/latest/dg/gettingstarted-limits.html)
- [Configuring the timeout](https://docs.aws.amazon.com/lambda/latest/dg/configuration-timeout.html)
- [Execution environment](https://docs.aws.amazon.com/lambda/latest/dg/lambda-runtime-environment.html)
- [Asynchronous error handling](https://docs.aws.amazon.com/lambda/latest/dg/invocation-async-error-handling.html)
- [Using Lambda with SQS](https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-configure.html)
- [Lambda concurrency](https://docs.aws.amazon.com/lambda/latest/dg/lambda-concurrency.html)

## Question 1

**Domain:** Security
**Topic:** Lambda permissions

একটি Lambda function event source mapping-এর মাধ্যমে SQS queue থেকে message পড়ে। প্রয়োজনীয় permission না থাকায় mapping-টি তৈরি করা যাচ্ছে না।

Developer-এর SQS permission কোথায় যোগ করা উচিত?

- A. Function-এর resource-based policy-তে
- B. Function-এর execution role-এ
- C. Queue-টির নাম উল্লেখ করা একটি bucket policy-তে
- D. Function-এর environment variables-এ

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Lambda function-এর execution role ব্যবহার করে queue poll করে, তাই message receive ও delete করার permission ওই role-এই থাকতে হবে। Resource-based policy সেসব service-এর জন্য, যারা function-এ event push করে। Bucket policy S3-এর জন্য প্রযোজ্য। Environment variables-এ configuration থাকে, এগুলো কোনো permission দেয় না।

</details>

## Question 2

**Domain:** Troubleshooting and Optimization
**Topic:** S3 events

S3 দিয়ে trigger হওয়া একটি function `report.csv`-এর জন্য কাজ করে, কিন্তু `sales report.csv`-এর জন্য "key does not exist" error দিয়ে ব্যর্থ হয়। Object-টি bucket-এ আছে।

Developer-এর কী করা উচিত?

- A. `GetObject` call করার আগে object key URL-decode করা
- B. বড় ফাইলের জন্য সময় দিতে function-এর timeout বাড়ানো
- C. Object-টি যাতে খুঁজে পাওয়া যায়, সেজন্য versioning চালু করা
- D. Function-এর role-কে সব bucket list করার permission দেওয়া

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** S3 event notification-এ key URL-encoded থাকে, তাই আসল key-র সঙ্গে মেলাতে space-টি decode করতে হবে। Timeout হলে অন্য error আসে। Versioning পুরোনো কপি রেখে দেয়, key-র নাম বদলায় না। যে object-এর key জানা, তা পড়তে bucket list করার দরকার নেই।

</details>

## Question 3

**Domain:** Development with AWS Services
**Topic:** Invocation types

একটি application AWS SDK দিয়ে Lambda function call করে। ফলাফলের জন্য অপেক্ষা না করে application-টিকে সঙ্গে সঙ্গে এগিয়ে যেতে হবে।

Developer-এর কী করা উচিত?

- A. Function-এর timeout এক সেকেন্ড করা
- B. `RequestResponse` invocation type ব্যবহার করা
- C. Function-এর reserved concurrency এক করা
- D. `Event` invocation type ব্যবহার করা

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** `Event` type function-কে asynchronously invoke করে, আর event-টি queue-তে জমা হলেই Lambda response দেয়। `RequestResponse` ফলাফলের জন্য অপেক্ষা করে। Timeout কম হলে function কাজ শেষ করার আগেই থেমে যাবে। Reserved concurrency একসঙ্গে কতগুলো execution চলবে তা সীমিত করে; caller অপেক্ষা করবে কি না, তা বদলায় না।

</details>

## Question 4

**Domain:** Development with AWS Services
**Topic:** Initialisation

একটি function প্রতিটি request-এ handler-এর ভেতরে নতুন database connection তৈরি করে, যাতে প্রতিবার 200 ms বাড়তি লাগে।

কোন পরিবর্তনে সবচেয়ে কম (LEAST) পরিশ্রমে performance ভালো হবে?

- A. খোলা connection-টি `/tmp`-এ একটি ফাইলে সেভ করা
- B. Connection-এর কোড একটি Lambda layer-এ সরিয়ে নেওয়া
- C. Handler-এর বাইরে connection তৈরি করা
- D. Client থেকে function-টি asynchronously invoke করা

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Handler-এর বাইরের কোড প্রতি environment-এ একবার চলে, তাই warm invocation-গুলো একই connection আবার ব্যবহার করে। খোলা connection ফাইলে সেভ করা যায় না। Layer কোড share করে, কিন্তু সেই কোড যেখানে call করা হয়, connection সেখানেই তৈরি হবে। Asynchronous invocation caller-এর কাছ থেকে দেরিটা আড়াল করে, দূর করে না।

</details>

## Question 5

**Domain:** Development with AWS Services
**Topic:** Dead-letter handling

একটি SNS topic একটি Lambda function invoke করে। Function-টি বারবার ব্যর্থ হলে event-গুলো হারিয়ে যায়। Team তদন্তের জন্য এগুলো রেখে দিতে চায়।

Developer-এর কী করা উচিত?

- A. Function-এ একটি on-failure destination configure করা
- B. Function-এর জন্য বরাদ্দ memory বাড়ানো
- C. SNS topic-এ আরও দীর্ঘ retention period দেওয়া
- D. Function-এর জন্য provisioned concurrency চালু করা

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** SNS function-কে asynchronously invoke করে, তাই সব retry শেষ হলে on-failure destination event-টি পায়। Memory ও provisioned concurrency performance-এ প্রভাব ফেলে, ব্যর্থ event জমা রাখে না। Standard SNS topic message পৌঁছে দেয়; পরে দেখার জন্য message রেখে দেওয়ার মতো কোনো retention setting এতে নেই।

</details>
