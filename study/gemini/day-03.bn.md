# দিন 3: AWS Lambda-র গভীরে

**Domain:** Development with AWS Services (30%)

পরীক্ষার প্রতিটি domain-এই Lambda আসে। বেশির ভাগ প্রশ্ন তিনটি বিষয়ে এসে দাঁড়ায়: function কীভাবে invoke হলো, ব্যর্থ হলে কী হয়, এবং এটি কীভাবে scale করে। এগুলো ঠিকমতো বুঝলে বাকিটা খুঁটিনাটি।

## Objectives

- [ ] Init, Invoke ও Shutdown phase-এ কী ঘটে তা বর্ণনা করা
- [ ] Workload অনুযায়ী memory, timeout ও storage setting বেছে নেওয়া
- [ ] প্রতিটি invocation type-এ ব্যর্থ হলে কে retry করে তা বলা
- [ ] Dead-letter queue, destination ও partial batch response-এর মধ্যে সঠিকটি বেছে নেওয়া
- [ ] Reserved ও provisioned concurrency আলাদা করা, এবং SnapStart কখন মানানসই তা জানা

## Core concepts

### Execution environment-এর lifecycle

```flow
**Init:** extension ও runtime চালু হয়, তারপর handler-এর বাইরের code চলে
**Invoke:** প্রতিটি request-এর জন্য একবার handler চলে
আরেকটি request আসে: environment **আবার ব্যবহার** হয় (warm start) | কিছুক্ষণ কোনো request নেই: **Shutdown**
```

| Phase | যা জানা দরকার |
| --- | --- |
| Init | সাধারণ on-demand function-এ সর্বোচ্চ 10 সেকেন্ড। Cold start-এর মধ্যে এই phase থাকে, এবং এই সময়ের জন্য আপনাকে চার্জ দিতে হয়। |
| Invoke | Function timeout দিয়ে সীমিত। একটি environment একবারে একটি request সামলায়। |
| Shutdown | External extension register করা থাকলে সর্বোচ্চ 2 সেকেন্ড, আর কোনো extension না থাকলে কোনো সময় বরাদ্দ থাকে না |

SDK client ও database connection **handler-এর বাইরে** রাখুন, যাতে warm invocation-গুলো সেগুলো আবার ব্যবহার করতে পারে:

```python
import os
import boto3

table = boto3.client("dynamodb")          # Init: runs once per environment
TABLE_NAME = os.environ["TABLE_NAME"]

def handler(event, context):              # Invoke: runs for every request
    return table.get_item(TableName=TABLE_NAME, Key={"pk": {"S": event["id"]}})
```

> Environment আবার ব্যবহার হওয়ার সম্ভাবনা বেশি, কিন্তু এর কোনো নিশ্চয়তা নেই। Global variable ও `/tmp`-কে cache হিসেবে ধরুন, storage হিসেবে নয়। একজন user-এর data কখনো এমন জায়গায় রাখবেন না, যেখান থেকে পরের request তা পড়তে পারে।

### Memory, CPU, timeout ও storage

| Setting | মান |
| --- | --- |
| Memory | 128 MB থেকে 10,240 MB |
| CPU | Memory-র সঙ্গে বাড়ে; 1,769 MB-তে একটি vCPU-র সমান ক্ষমতা পাওয়া যায় |
| Timeout | Default 3 সেকেন্ড, সর্বোচ্চ 1,800 সেকেন্ড (30 মিনিট) |
| `/tmp` storage | 512 MB থেকে 10,240 MB |
| Environment variable | মোট 4 KB |
| Layer | প্রতি function-এ 5টি |
| Zip package | সরাসরি upload-এ zipped অবস্থায় 50 MB; layer-সহ unzipped অবস্থায় 250 MB |
| Container image | 10 GB |
| Synchronous payload | Request ও response প্রতিটির জন্য 6 MB |
| Asynchronous payload | 1 MB |

> **পুরোনো উপকরণে ভিন্ন তথ্য আছে।** DVA-C02-এর অনেক উপকরণে 15-minute timeout ও 256 KB asynchronous payload লেখা আছে। এই টেবিলে December 2026-এর AWS documentation অনুযায়ী মান দেওয়া হয়েছে। পরীক্ষার কোনো প্রশ্ন পুরোনো মানের ওপর নির্ভর করছে মনে হলে, scenario-র বাকি অংশের সঙ্গে যে option সবচেয়ে ভালো মেলে সেটি বেছে নিন।

CPU-র জন্য আলাদা কোনো setting নেই। Function যদি **CPU-bound** হওয়ার কারণে ধীর হয়, memory বাড়ান। এতে খরচ কমতেও পারে, কারণ function আগে শেষ হয়।

### Environment variable, layer ও extension

- **Environment variable**-এ এমন configuration থাকে, যা environment ভেদে বদলায়। এগুলো encrypted at rest থাকে, তবে secret-এর জন্য Secrets Manager বা Parameter Store ব্যবহার করুন।
- **Layer** দিয়ে একাধিক function-এর মধ্যে library ভাগ করা যায়। এগুলো 250 MB unzipped সীমার মধ্যেই গণনা হয়, তাই package বেশি বড় হলে layer কাজে আসে না। সে ক্ষেত্রে container image ব্যবহার করুন।
- **Extension** monitoring, security বা configuration tool-এর জন্য function-এর পাশাপাশি চলে। External extension আলাদা process হিসেবে চলে।

### Invocation model

| | Synchronous | Asynchronous | Event source mapping |
| --- | --- | --- | --- |
| কীভাবে কাজ করে | Caller ফলাফলের জন্য অপেক্ষা করে | Lambda event-টি queue-এ রাখে এবং HTTP 202 ফেরত দেয় | Lambda source-কে poll করে এবং একটি batch দিয়ে invoke করে |
| সাধারণ source | API Gateway, Application Load Balancer, SDK `RequestResponse` | S3, SNS, EventBridge, SDK `Event` | SQS, Kinesis, DynamoDB Streams |
| কে retry করে | Caller | Lambda: default হিসেবে আরও 2টি attempt | Source-এর ওপর নির্ভর করে |
| ব্যর্থ event কোথায় যায় | Caller-এর কাছে, error হিসেবে | Destination বা dead-letter queue | SQS queue-র নিজের DLQ, অথবা stream-এর ক্ষেত্রে on-failure destination |

### Asynchronous error handling

```flow
Event আসে এবং Lambda সেটি queue-এ রাখে
Function চলে
সফল: সেট করা থাকলে **on-success destination**-এ পাঠায় | Function error: 1 মিনিট অপেক্ষা করে retry করে
দ্বিতীয়বার ব্যর্থ: 2 মিনিট অপেক্ষা করে আরও একবার retry করে
তৃতীয়বার ব্যর্থ: **on-failure destination** বা **DLQ**-তে পাঠায়, কোনোটিই সেট না থাকলে event-টি বাদ দেয়
```

Throttling (429) ও system error (5xx)-এর পথ আলাদা। Lambda event-টি তার internal queue-এ ফিরিয়ে দেয় এবং default হিসেবে 6 ঘণ্টা পর্যন্ত চেষ্টা চালিয়ে যায়।

| | Destination | Dead-letter queue |
| --- | --- | --- |
| কখন কাজ করে | সফল বা ব্যর্থ হলে | শুধু ব্যর্থ হলে |
| Target | SQS, SNS, Lambda, EventBridge, এবং ব্যর্থতার ক্ষেত্রে S3 | SQS বা SNS |
| Record-এ যা থাকে | Request ও response-এর বিস্তারিত | মূল event, সঙ্গে error attribute |
| কোথায় সেট করা হয় | Function, version বা alias | Function configuration |

দুটির জন্যই **standard** queue ও topic লাগে, FIFO নয়। নতুন কাজে destination ব্যবহার করাই ভালো, কারণ এতে বেশি তথ্য থাকে।

### Event source mapping-এর error handling

```flow
Lambda source থেকে একটি batch poll করে এবং function-টি invoke করে
Function ব্যর্থ হয়
**SQS:** visibility timeout শেষে message আবার দেখা যায় | **Streams:** batch-টি retry হয় এবং shard আটকে থাকে
**SQS:** `maxReceiveCount`-এর পর message queue-র DLQ-তে যায় | **Streams:** batch ভাগ করুন, retry বা age সীমিত করুন, তারপর on-failure destination ব্যবহার করুন
```

| সমস্যা | সমাধান |
| --- | --- |
| একটি খারাপ SQS message-এর জন্য পুরো batch retry হয় | `ReportBatchItemFailures` |
| SQS message-এর কাজ চলার মধ্যেই সেটি আবার process হয় | Queue-র visibility timeout function timeout-এর অন্তত 6 গুণ রাখুন |
| একটি খারাপ stream record একটি shard আটকে দেয় | `BisectBatchOnFunctionError`, সঙ্গে retry বা record age-এর সীমা |

SQS-এর ক্ষেত্রে DLQ থাকবে **queue**-এ, function-এ নয়। Function-এর DLQ শুধু asynchronous invocation সামলায়।

### Version, alias ও traffic shifting

- **Version** হলো code ও configuration-এর একটি immutable snapshot। শুধু `$LATEST`-ই বদলানো যায়।
- **Alias** হলো কোনো version-এর দিকে নির্দেশ করা একটি নাম, যেমন `prod`। Caller alias ARN ব্যবহার করে, তাই নতুন release দিলেও caller-কে কিছু বদলাতে হয় না।
- একটি alias weight অনুযায়ী **দুটি published version**-এর মধ্যে traffic ভাগ করতে পারে। এতে `$LATEST` রাখা যায় না, এবং দুটি version-এরই execution role ও DLQ setting একই হতে হবে।

```bash
aws lambda publish-version --function-name orders
aws lambda update-alias --function-name orders --name prod \
  --function-version 7 --routing-config 'AdditionalVersionWeights={"8"=0.1}'
```

এতে 90% request version 7-এ থাকে এবং 10% version 8-এ যায়। CodeDeploy একই পদ্ধতি automate করে।

### Concurrency

একই সময়ে যতগুলো request-এর কাজ চলছে, সেই সংখ্যাই concurrency:

```text
concurrency = requests per second x average duration in seconds
100 requests per second x 0.5 seconds = 50
```

| | Reserved concurrency | Provisioned concurrency |
| --- | --- | --- |
| উদ্দেশ্য | Capacity নিশ্চিত করে, আবার তার সর্বোচ্চ সীমাও বেঁধে দেয় | Environment-গুলো initialised অবস্থায় রাখে |
| Cold start কমায় | না | হ্যাঁ |
| বাড়তি চার্জ | না | হ্যাঁ |
| কোথায় প্রযোজ্য | পুরো function | একটি version বা alias, `$LATEST` নয় |
| সাধারণ ব্যবহার | Database বা অন্য function-গুলোকে সুরক্ষিত রাখা | অনুমানযোগ্য load-এর latency-sensitive API |

Default account limit প্রতি Region-এ 1,000 concurrent execution, তবে নতুন account-এ শুরুতে কম হতে পারে। Lambda অন্তত 100 unreserved রেখে দেয়। Reserved concurrency 0 করলে function আর চলে না, তাই জরুরি অবস্থায় এটি দ্রুত থামানোর উপায়।

### Cold start কমানো

| উপায় | কীভাবে সাহায্য করে | সীমাবদ্ধতা |
| --- | --- | --- |
| Provisioned concurrency | Request আসার আগেই environment তৈরি থাকে | Configure করা থাকা পর্যন্ত খরচ হয় |
| SnapStart | Init-এর পর নেওয়া snapshot থেকে restore করে | Java 11+, Python 3.12+ ও .NET 8+; শুধু published version |
| ছোট package, Init-এ কম কাজ | Init phase ছোট হয় | Code বদলাতে হয় |
| বেশি memory | Init-এর সময় বেশি CPU | প্রতি millisecond-এর দাম বাড়ে |

SnapStart-এর সঙ্গে provisioned concurrency, Amazon EFS বা 512 MB-র বেশি `/tmp` **ব্যবহার করা যায় না**। একটি snapshot থেকে অনেক environment চালু হয়, তাই unique value তৈরি করা ও connection খোলার কাজ Init-এর সময় নয়, restore-এর পরে করুন।

## Exam traps and keywords

| প্রশ্নে যা দেখবেন | যা ভাববেন |
| --- | --- |
| "Double-digit millisecond latency" সঙ্গে "predictable traffic" | Provisioned concurrency |
| "Java function, slow start, no extra cost" | SnapStart |
| "Too many database connections" | Reserved concurrency বা RDS Proxy |
| "Route results to another service without code" | Destinations |
| "Only the failed messages" | `ReportBatchItemFailures` |
| "Function is CPU-bound" | Memory বাড়ানো |
| "Send 10% of traffic to the new version" | Weighted alias |

- **ফাঁদ: reserved concurrency cold start-এর সমাধান করে।** এটি শুধু capacity আলাদা করে রাখে এবং সীমিত করে।
- **ফাঁদ: SQS যে function invoke করে, তাতে DLQ বসানো।** DLQ বসান source queue-এ।
- **ফাঁদ: S3 event-এর জন্য retry code যোগ করা।** S3 asynchronous ভাবে invoke করে, তাই Lambda আগে থেকেই দুবার retry করে।
- **ফাঁদ: package বেশি বড় হলে আরও layer যোগ করা।** Layer-ও একই 250 MB সীমার মধ্যে পড়ে।

## Hands-on lab

এই lab স্বাভাবিক কম খরচের ব্যবহারের মধ্যেই থাকে। তবে **provisioned concurrency configure করা থাকা পর্যন্ত চার্জ হয়**, তাই test শেষ হওয়ামাত্র সেটি সরিয়ে ফেলুন।

- [ ] এমন একটি function তৈরি করুন, যা handler-এর বাইরে একটি এবং ভেতরে আরেকটি message log করে। কয়েকবার invoke করে দেখুন কোন message মাত্র একবার আসে।
- [ ] প্রথম ও দ্বিতীয় invocation-এর `REPORT` log line-এ `Init Duration`-এর মান তুলনা করুন।
- [ ] Function-টি synchronous ভাবে invoke করুন, তারপর `--invocation-type Event` দিয়ে করুন। Status code-এর পার্থক্য লক্ষ করুন।
- [ ] একটি SQS on-failure destination যোগ করুন, function থেকে একটি error raise করান এবং asynchronous ভাবে invoke করুন। দুটি retry-ই দেখুন, তারপর queue-এ আসা record পড়ুন।
- [ ] দুটি version publish করুন, একটি `prod` alias তৈরি করুন এবং traffic 90/10 অনুপাতে ভাগ করুন। Alias-টি 30 বার invoke করে কোন version কতবার চলল গুনুন।
- [ ] Reserved concurrency 0 করুন, function-টি invoke করুন এবং throttling error লক্ষ করুন। তারপর setting-টি সরিয়ে দিন।
- [ ] Alias-এ provisioned concurrency 1 সেট করুন, প্রথম response-এর সময় তুলনা করুন, তারপর সঙ্গে সঙ্গে সরিয়ে ফেলুন।
- [ ] পরিষ্কার করুন: function, তার queue, role ও log group মুছে ফেলুন।

## Flashcards

- Init phase-এ কী কী চলে? :: Extension, runtime এবং handler-এর বাইরের code।
- Function-কে বেশি CPU দেবেন কীভাবে? :: এর memory বাড়িয়ে। 1,769 MB-তে একটি vCPU পাওয়া যায়।
- যে asynchronous event বারবার function error ঘটায়, Lambda সেটি মোট কতবার চেষ্টা করে? :: তিনবার: প্রথম attempt ও 2টি retry।
- Synchronous invocation কে retry করে? :: Caller।
- Destination না DLQ: কোনটি সফল ফলাফলও সামলাতে পারে? :: Destination।
- SQS কোনো function trigger করলে DLQ কোথায় থাকে? :: Source queue-এ, তার redrive policy-র মাধ্যমে।
- Reserved concurrency কী করে? :: এটি function-এর concurrency নিশ্চিত করে এবং তার সর্বোচ্চ সীমা বেঁধে দেয়। Cold start কমায় না।
- `$LATEST`-এ কি provisioned concurrency সেট করা যায়? :: না। Published version বা alias ব্যবহার করুন।
- একটি alias কতটি version-এ route করতে পারে? :: দুটি, এবং দুটিই published হতে হবে।
- SnapStart-এর সঙ্গে কী কী ব্যবহার করা যায় না? :: Provisioned concurrency, Amazon EFS, বা 512 MB-র বেশি `/tmp`।
- Concurrency কীভাবে হিসাব করবেন? :: প্রতি সেকেন্ডের request সংখ্যাকে সেকেন্ডে গড় duration দিয়ে গুণ করে।

## Sources

- [Lambda quotas](https://docs.aws.amazon.com/lambda/latest/dg/gettingstarted-limits.html)
- [Lambda execution environment](https://docs.aws.amazon.com/lambda/latest/dg/lambda-runtime-environment.html)
- [Asynchronous error handling](https://docs.aws.amazon.com/lambda/latest/dg/invocation-async-error-handling.html)
- [Destinations and dead-letter queues](https://docs.aws.amazon.com/lambda/latest/dg/invocation-async-retain-records.html)
- [SQS error handling](https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-errorhandling.html)
- [Lambda concurrency](https://docs.aws.amazon.com/lambda/latest/dg/lambda-concurrency.html)
- [Provisioned concurrency](https://docs.aws.amazon.com/lambda/latest/dg/provisioned-concurrency.html)
- [SnapStart](https://docs.aws.amazon.com/lambda/latest/dg/snapstart.html)
- [Alias routing](https://docs.aws.amazon.com/lambda/latest/dg/configuring-alias-routing.html)

## Question 1

**Domain:** Development with AWS Services
**Topic:** Asynchronous invocation

একটি S3 event notification thumbnail তৈরির জন্য একটি Lambda function invoke করে। কিছু image corrupt, সেগুলোতে সব সময় error হয়। Team চায়, function-এর code না বদলে প্রতিটি ব্যর্থ event-এর বিস্তারিত, error response-সহ, একটি SQS queue-এ পাঠানো হোক।

Developer-এর কী configure করা উচিত?

- A. S3 bucket-এ একটি redrive policy, যা queue-টিকে নির্দেশ করে
- B. Reserved concurrency, যাতে ব্যর্থ event-গুলো queue-এ অপেক্ষা করে
- C. Function-এ একটি on-failure destination, যার target ওই queue
- D. Queue ও function-এর মধ্যে একটি event source mapping

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** S3 function-টিকে asynchronous ভাবে invoke করে। Retry-গুলো শেষ হলে on-failure destination request ও response-এর বিস্তারিতসহ একটি record পাঠায়, এর জন্য কোনো code লাগে না। S3 bucket-এ redrive policy বলে কিছু নেই। Reserved concurrency scaling নিয়ন্ত্রণ করে, ব্যর্থ event নয়। Event source mapping দিলে function উল্টো queue থেকে পড়ত, অর্থাৎ দিকটাই বিপরীত হতো।

</details>

## Question 2

**Domain:** Development with AWS Services
**Topic:** Concurrency

একটি Lambda function এমন একটি relational database-এ লেখে, যা সীমিত সংখ্যক connection সমর্থন করে। Traffic সবচেয়ে বেশি থাকার সময় database connection ফিরিয়ে দেয়। বাড়তি চার্জ ছাড়াই team-কে একসঙ্গে চলা function instance-এর সর্বোচ্চ সংখ্যা বেঁধে দিতে হবে।

Developer-এর কোন setting ব্যবহার করা উচিত?

- A. Reserved concurrency
- B. Provisioned concurrency
- C. আরও দীর্ঘ function timeout
- D. আরও বড় `/tmp` বরাদ্দ

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Reserved concurrency function-এর একটি সর্বোচ্চ সীমা ঠিক করে এবং এর জন্য কোনো চার্জ নেই। Provisioned concurrency আগে থেকে environment তৈরি রাখে এবং এর চার্জ আছে, তবে এর উদ্দেশ্য latency কমানো। Timeout বাড়ালে connection আরও বেশি সময় খোলা থাকতে পারে। Temporary storage-এর সঙ্গে connection-এর কোনো সম্পর্ক নেই।

</details>

## Question 3

**Domain:** Troubleshooting and Optimization
**Topic:** Performance tuning

Image compress করার একটি function 512 MB memory-তে 40 seconds সময় নেয়। Log-এ দেখা যায়, এটি মাত্র 180 MB ব্যবহার করে এবং compress করার সময় কোনো network call করে না।

কোন পরিবর্তনে run time কমার সম্ভাবনা সবচেয়ে বেশি (MOST likely)?

- A. প্রকৃত ব্যবহারের সঙ্গে মেলাতে memory কমিয়ে 256 MB করা
- B. Compression library-টি package থেকে একটি layer-এ সরানো
- C. Function-এর timeout বাড়িয়ে দুই মিনিট করা
- D. Memory বাড়িয়ে প্রায় 1,769 MB করা

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Compression হলো CPU-bound কাজ, আর CPU বরাদ্দ হয় memory-র অনুপাতে। তাই বাড়তি memory-র প্রয়োজন না থাকলেও memory বাড়ালে বেশি CPU পাওয়া যায়। Memory কমালে function আরও ধীর হতো। Layer বদলায় library কীভাবে package হয়, কত দ্রুত চলে তা নয়। Timeout বাড়ালে ধীর run শেষ হওয়ার সুযোগ পায়, কিন্তু তার গতি বাড়ে না।

</details>

## Question 4

**Domain:** Testing and Deployment
**Topic:** Aliases

একজন developer production traffic-এর 5% নতুন function code-এ পাঠাতে চান এবং error বাড়লে দ্রুত roll back করতে চান। Client-রা `prod` alias-এর মাধ্যমে function-টি call করে।

Developer-এর কী করা উচিত?

- A. `$LATEST` update করে 5% weight দিয়ে alias-এ যোগ করা
- B. নতুন একটি version publish করে alias-এ তাকে 5% weight দেওয়া
- C. দ্বিতীয় একটি alias তৈরি করে 5% client-কে সেটি ব্যবহার করতে বলা
- D. নতুন একটি version publish করে তার reserved concurrency 5% সেট করা

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Weighted alias দুটি published version-এর মধ্যে traffic ভাগ করে, আর weight সরিয়ে দিলেই সঙ্গে সঙ্গে roll back হয়। Weighted routing-এ `$LATEST` ব্যবহার করা যায় না। দ্বিতীয় alias দিলে client-দের নিজেদের পরিবর্তন করতে হয়। Reserved concurrency পুরো function-এ প্রযোজ্য, আর এটি execution-এর সংখ্যা, traffic-এর অংশ নয়।

</details>

## Question 5

**Domain:** Troubleshooting and Optimization
**Topic:** Cold starts

একটি Java 21 function-এ framework initialisation-এর কারণে cold start দীর্ঘ হয়। Traffic অনিয়মিত, এবং team অব্যবহৃত capacity-র জন্য টাকা দিতে চায় না।

কোন সমাধানটি সবচেয়ে উপযুক্ত (BEST)?

- A. বেশি ও নির্দিষ্ট মানের provisioned concurrency
- B. প্রতি ঘণ্টায় function-টি invoke করে এমন একটি scheduled rule
- C. Function-এর published version-এ SnapStart
- D. প্রত্যাশিত সর্বোচ্চ load-এর সমান reserved concurrency

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** SnapStart initialisation-এর পর নেওয়া snapshot থেকে environment restore করে, Java সমর্থন করে, এবং environment চালু না রেখেই অনিয়মিত traffic-এ ভালো মানায়। Provisioned concurrency-ও কাজ করত, কিন্তু অব্যবহৃত থাকলেও এর চার্জ হয়। ঘণ্টায় একবার call করলে বড়জোর অল্প কয়েকটি environment warm থাকে। Reserved concurrency আগে থেকে কিছুই initialise করে না।

</details>
