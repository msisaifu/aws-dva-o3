# দিন 23: Lambda ও API-র performance

**Domain:** Troubleshooting and Optimization (22%)

"Function-টি ধীর" কোনো রোগনির্ণয় নয়। ধীর function হয়তো processor-এর জন্য, database-এর জন্য, নতুন environment-এর জন্য বা নিজের পালার জন্য অপেক্ষা করছে। প্রতিটি কারণের সমাধান আলাদা, আর exam সবগুলো একসঙ্গে option হিসেবে দিতে ভালোবাসে। আজ শিখবেন আগে কারণটি খুঁজে বের করতে।

## Objectives

- [ ] Cold start-এ কী কী থাকে, আর তা ছোট করার তিনটি উপায় ব্যাখ্যা করা
- [ ] মেপে দেখে memory ও timeout বেছে নেওয়া
- [ ] Concurrency হিসাব করা, আর reserved ও provisioned concurrency আলাদা করা
- [ ] Connection আবার ব্যবহার করা, আর database-কে অতিরিক্ত connection থেকে বাঁচানো
- [ ] API Gateway-তে throttling, caching ও timeout ব্যবহার করা
- [ ] মাপা bottleneck-এর সঠিক সমাধানটি বলা

## Core concepts

### সময় কোথায় যায়?

```flow
**Environment-এর জন্য অপেক্ষা:** একটিও খালি নেই, তাই Lambda একটি চালু করে
**Init (cold start):** code load করা, runtime চালু করা, handler-এর বাইরের code চালানো
**Handler:** আপনার হিসাব, আর অন্য service-এর জন্য অপেক্ষা
**এরপর:** API Gateway উত্তর ফেরত দেয়
```

Function-এর `REPORT` log line বেশির ভাগটাই বলে দেয়:

```text
REPORT RequestId: ... Duration: 812.40 ms Billed Duration: 1105 ms Memory Size: 512 MB Max Memory Used: 96 MB Init Duration: 291.77 ms
```

- `Init Duration` শুধু **cold start**-এর পরে দেখা যায়। এটি billed duration-এ গোনা হয়।
- `Max Memory Used` যদি `Memory Size`-এর কাছাকাছি হয়, function-এর আরও memory দরকার।
- `Duration` metric-এ cold start **থাকে না**। User দুটিই টের পায়।

### Cold start ছোট করুন

| উপায় | যার জন্য ভালো | মনে রাখুন |
| --- | --- | --- |
| ছোট package, কম import | প্রতিটি function | খরচ নেই, তাই আগে এটি করুন |
| **Handler-এর বাইরে** SDK client তৈরি | প্রতিটি function | এতে warm call-ও দ্রুত হয় |
| বেশি memory | ভারী start-up code | চালু হওয়ার সময়ও বেশি CPU |
| **SnapStart** | Java 11+, Python 3.12+ ও .NET 8+ | Published version-এ কাজ করে, `$LATEST`-এ নয়। Provisioned concurrency-র সঙ্গে চলে না। Java-র জন্য বাড়তি খরচ নেই, কিন্তু Python ও .NET-এ snapshot-এর খরচ আছে |
| **Provisioned concurrency** | কঠোর latency-র লক্ষ্য, জানা চূড়া | চালু থাকলে request না এলেও খরচ হয় |

**Layer** কয়েকটি function-এর মধ্যে code ভাগ করে। এতে function ছোট হয় না: layer 250 MB unzipped সীমায় গোনা হয়, আর সেগুলোও load করতে হয়।

SnapStart-এ অনেক environment একটি snapshot থেকে চালু হয়। Random ID-র মতো আলাদা হওয়া দরকার এমন মান ও network connection restore-এর **পরে** তৈরি করুন।

### Memory মানে CPU-ও

আপনি 128 MB থেকে 10,240 MB বেছে নেন, আর তার সঙ্গে CPU বাড়ে। **1,769 MB**-তে একটি function পুরো একটি vCPU পায়।

| Function বেশির ভাগ সময় | বেশি memory |
| --- | --- |
| **হিসাব করে** (ছবি, encryption, parsing) | দ্রুত করে, প্রায়ই কাছাকাছি খরচে |
| **অপেক্ষা করে** (database, অন্য API) | কাজে আসে না, খরচ বাড়ায় |
| এক thread-এ চলে, 1,769 MB-র ওপরে | সামান্য কাজে আসে, কারণ দ্বিতীয় CPU ব্যবহার করতে পারে না |

Lambda GB-second হিসেবে খরচ নেয়: GB-তে memory × billed সেকেন্ড। বানানো সময় দিয়ে একটি উদাহরণ:

| Memory | সময় | GB-second |
| --- | --- | --- |
| 128 MB (0.125 GB) | 8 s | 1.0 |
| 512 MB (0.5 GB) | 2 s | 1.0 |
| 1,024 MB (1 GB) | 1 s | 1.0 |

খরচ একই, আর শেষেরটি আট গুণ দ্রুত। **AWS Lambda Power Tuning** আপনার নিজের function-এর জন্য এটি মেপে দেয়। **AWS Compute Optimizer** আগের ব্যবহার দেখে পরামর্শ দেয়।

### Timeout

- Lambda: default-এ 3 সেকেন্ড, সর্বোচ্চ **30 মিনিট**। (পুরোনো course-এ 15 বলা হয়।)
- REST API integration: default-এ 29 সেকেন্ড। Regional ও private API বেশি চাইতে পারে। HTTP API: সর্বোচ্চ 30 সেকেন্ড।
- Function-এর timeout তার সবচেয়ে ধীর স্বাভাবিক run-এর **একটু ওপরে** রাখুন। খুব লম্বা timeout সমস্যা লুকায়, আর কিছু আটকে গেলে টাকা খরচ করে।
- SDK call-কে function-এর চেয়ে **ছোট** timeout দিন। তাহলে আপনার code error-টি log করে ঠিকমতো উত্তর দিতে পারে।
- API যতক্ষণ অপেক্ষা করতে পারে তার চেয়ে লম্বা কাজ **queue**-এ যাবে। সঙ্গে সঙ্গে 202 উত্তর দিন, আর client পরে ফল চাইবে।

### Concurrency

**Concurrency = সেকেন্ডে request × সেকেন্ডে গড় duration।** সেকেন্ডে 100 request ও প্রতিটি 500 ms হলে 50টি environment লাগে। Duration অর্ধেক করলে concurrency-ও অর্ধেক হয়।

| | Reserved concurrency | Provisioned concurrency |
| --- | --- | --- |
| যা করে | একটি function-এর ভাগ **নিশ্চিত ও সীমিত** করে | Environment **চালু ও তৈরি** রাখে |
| যার সমাধান | একটি function সব capacity নিয়ে নেয়, বা database ভাসিয়ে দেয় | Cold start |
| বাড়তি খরচ | না | হ্যাঁ |
| যেখানে বসে | Function-এ | একটি version বা alias-এ, `$LATEST`-এ নয় |
| সীমার ওপরে | Throttled, 429 | সাধারণ environment ব্যবহার করে, cold start-সহ |

- Account-এর default সীমা **প্রতি Region-এ 1,000**, সব function মিলে। অন্তত 100 unreserved থাকতে হয়।
- একটি function **প্রতি 10 সেকেন্ডে 1,000 environment** করে বাড়তে পারে।
- Reserved concurrency **0** হলে function পুরোপুরি থেমে যায়। জরুরি অবস্থায় এটি কাজের একটি সুইচ।
- SQS source-এর জন্য event source mapping-এর **maximum concurrency** শুধু ওই queue-কে সীমিত করে। এটি reserved concurrency-র চেয়ে বেশি রাখবেন না।
- সময়সূচি বা ব্যবহার অনুযায়ী provisioned concurrency বদলাতে **Application Auto Scaling** ব্যবহার করুন।

Throttled request-এর কী হয়, তা caller-এর ওপর নির্ভর করে: synchronous caller 429 পায়, asynchronous event 6 ঘণ্টা পর্যন্ত retry হয়, আর SQS message queue-এ ফিরে যায়।

### Connection

নতুন TCP ও TLS connection-এ প্রতিটি call-এ সময় লাগে। Client একবার তৈরি করুন, handler-এর বাইরে। তাহলে একই environment-এর পরের call সেটি আবার ব্যবহার করে।

Relational database-এর আরেকটি সমস্যা আছে: 500টি environment 500টি connection খোলে। **Amazon RDS Proxy** Lambda ও database-এর মাঝে একটি ভাগ করা pool রাখে। Function-এর ভেতরের pool তেমন কাজে আসে না, কারণ একটি environment সাধারণত একবারে একটি request-ই সামলায়।

### API Gateway

| উপায় | যা করে | মনে রাখুন |
| --- | --- | --- |
| **Throttling** | সেকেন্ডে request (rate) ও চূড়া (burst) সীমিত করে। Client **429** পায় | বেশির ভাগ Region-এ account-এর default সেকেন্ডে 10,000 |
| **Usage plan** | প্রতিটি API key-র জন্য একটি সীমা ও একটি quota | শুধু REST API |
| **Cache** | Backend-কে call না করে `GET` request-এর উত্তর দেয় | শুধু REST API। Default-এ 300 সেকেন্ড, সর্বোচ্চ 3,600। **ঘণ্টা হিসেবে খরচ** |
| **Payload-এর সীমা** | প্রতি request-এ 10 MB | বড় ফাইলের জন্য S3 presigned URL ব্যবহার করুন |

- Cache করা উত্তর পুরোনো হতে পারে। যা কিছু উত্তর বদলায়, যেমন query parameter, সব **cache key**-তে থাকতে হবে। নইলে user-রা একে অন্যের ডেটা দেখতে পারে।
- Client `Cache-Control: max-age=0` দিয়ে cache এড়াতে পারে। এর জন্য permission বাধ্যতামূলক করুন।
- Synchronous Lambda call-এর নিজের payload সীমা **6 MB**, যা API Gateway-র চেয়ে ছোট।

### মাপা ফল থেকে সমাধান বেছে নিন

| যা মাপলেন | কারণ | সমাধান |
| --- | --- | --- |
| `Duration` বেশি, আর memory বাড়ালে দ্রুত হয় | CPU কম | **বেশি memory**, বা ভালো code |
| `Duration` বেশি, আর memory বাড়ালেও একই | অন্য কিছুর জন্য অপেক্ষা | Query উন্নত করুন, parallel call করুন, cache করুন |
| শুধু প্রথম call-গুলো ধীর, `Init Duration` বেশি | Cold start | ছোট package, SnapStart, provisioned concurrency |
| `Throttles` 0-র বেশি | Concurrency-র সীমা | ছোট duration, উঁচু সীমা, বা একটি queue |
| `Latency` অনেক বেশি `IntegrationLatency`-র চেয়ে | API Gateway বা authoriser | Authoriser-এর ফল cache করুন |
| বারবার একই উত্তর | একই কাজ বারবার | **Cache** |
| চূড়ায় backend-এ অতিরিক্ত চাপ | কাজ খুব দ্রুত আসে | **Queue**, আর সীমিত concurrency |
| 504, কিন্তু function কাজ করে | Integration timeout-এর চেয়ে লম্বা | Asynchronously কাজ করুন |

## Exam traps and keywords

| প্রশ্নে যা দেখবেন | যা ভাববেন |
| --- | --- |
| "Eliminate cold starts for a Node.js function" | Provisioned concurrency |
| "Reduce start time of a Java function without extra running cost" | SnapStart |
| "Guarantee capacity for a critical function" | Reserved concurrency |
| "Too many database connections from Lambda" | RDS Proxy |
| "CPU-heavy function is slow" | বেশি memory |
| "Same GET request thousands of times per minute" | API Gateway cache বা CloudFront |
| "Requests take two minutes, API returns 504" | SQS বা Step Functions, 202-সহ |
| "Protect a slow legacy system from peaks" | SQS ও maximum concurrency |

- **ফাঁদ: reserved concurrency cold start কমায়।** এটি শুধু ভাগ ঠিক করে। Environment তৈরি রাখে provisioned concurrency।
- **ফাঁদ: লম্বা Lambda timeout 504-এর সমাধান।** API Gateway আগেই অপেক্ষা থামিয়ে দেয়।
- **ফাঁদ: Lambda-র CPU setting।** আপনি memory বেছে নেন, CPU তার সঙ্গে আসে।
- **ফাঁদ: `$LATEST`-এ provisioned concurrency।** এর জন্য version বা alias লাগে।
- **ফাঁদ: প্রতিটি ধীর function-এর জন্য বেশি memory।** তাতে database দ্রুত উত্তর দেয় না।

## Hands-on lab

একটি function দিয়ে আপনি দুই ধরনের ধীরতা মাপবেন। তারপর ইচ্ছা করে একটি throttle তৈরি করবেন।

> **খরচ:** কয়েক ডজন ছোট invocation-এর খরচ প্রায় শূন্য। এই ল্যাবে provisioned concurrency বা API cache নেই, কারণ দুটির খরচই সময় হিসেবে।

- [ ] এটি `app.py` নামে save করুন:

```python
import hashlib
import time

calls = 0                  # Code out here runs once per environment, in the cold start.


def handler(event, context):
    global calls
    calls += 1
    begin = time.perf_counter()
    if event.get("mode") == "wait":
        time.sleep(1)      # Stands in for a slow API or database.
    else:
        hashlib.pbkdf2_hmac("sha256", b"secret", b"dva-lab", 1_000_000)
    return {
        "mode": event.get("mode", "cpu"),
        "ms": round((time.perf_counter() - begin) * 1000),
        "callsInThisEnvironment": calls,
    }
```

- [ ] শুধু log লিখতে পারে এমন একটি role, আর function-টি তৈরি করুন:

```bash
aws iam create-role --role-name dva-bench --assume-role-policy-document \
  '{"Version":"2012-10-17","Statement":[{"Effect":"Allow","Principal":{"Service":"lambda.amazonaws.com"},"Action":"sts:AssumeRole"}]}'
aws iam attach-role-policy --role-name dva-bench \
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
sleep 10
zip app.zip app.py
ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
aws lambda create-function --function-name dva-bench --runtime python3.13 \
  --handler app.handler --timeout 60 --zip-file fileb://app.zip \
  --role arn:aws:iam::${ACCOUNT}:role/dva-bench
aws lambda wait function-active-v2 --function-name dva-bench
```

- [ ] Test চালানোর আগে **আপনার অনুমান লিখুন**: 14 গুণ memory-তে প্রতিটি mode কত গুণ দ্রুত হবে?
- [ ] এটি `bench.sh` নামে save করুন ও `bash bench.sh` চালান। প্রতি জোড়ার প্রথম call-টি cold start, দ্বিতীয়টি warm:

```bash
for MEMORY in 128 512 1769 3008; do
  aws lambda update-function-configuration --function-name dva-bench \
    --memory-size ${MEMORY} --query MemorySize --output text
  aws lambda wait function-updated-v2 --function-name dva-bench
  for MODE in cpu cpu wait wait; do
    aws lambda invoke --function-name dva-bench --cli-binary-format raw-in-base64-out \
      --payload "{\"mode\": \"${MODE}\"}" --log-type Tail \
      --query LogResult --output text out.json | base64 --decode | grep REPORT
    cat out.json; echo
  done
done
```

- [ ] একটি table পূরণ করুন: memory, mode, warm duration, GB-second। `cpu`-র জন্য কোনটি সবচেয়ে সস্তা, আর `wait`-এর জন্য কোনটি?
- [ ] `cpu` mode-এ 1,769 MB ও 3,008 MB তুলনা করুন। লাভ সামান্য। কেন? (একটি thread সর্বোচ্চ একটি vCPU ব্যবহার করে।)
- [ ] `Init Duration` খুঁজুন। কোন line-এ আছে, আর সেখানে `callsInThisEnvironment` কত?
- [ ] এবার function-কে একটি environment-এ সীমিত করুন, আর একসঙ্গে পাঁচটি request পাঠান। Variable-টি CLI-এর নিজের retry বন্ধ করে:

```bash
aws lambda put-function-concurrency --function-name dva-bench --reserved-concurrent-executions 1
for i in 1 2 3 4 5; do
  AWS_MAX_ATTEMPTS=1 aws lambda invoke --function-name dva-bench --cli-binary-format raw-in-base64-out \
    --payload '{"mode": "wait"}' out-${i}.json --query StatusCode &
done
wait
```

- [ ] একটি বা দুটি সফল হবে, আর বাকিগুলোতে `TooManyRequestsException` দেখবেন। নতুন account-এ concurrency-র সীমা ছোট হতে পারে। তখন প্রথম command-টি প্রত্যাখ্যাত হয়, কারণ 100 unreserved থাকতে হয়। Message-টি পড়ে এগিয়ে যান।
- [ ] একটি করে বাক্যে ব্যাখ্যা করুন: `cpu`-র সঠিক সমাধান কেন memory, `wait`-এর সমাধান কেন দ্রুত dependency বা cache, আর পাঁচটি request-এর সমাধান কেন উঁচু সীমা বা queue।
- [ ] পরিষ্কার করুন:

```bash
aws lambda delete-function --function-name dva-bench
aws logs delete-log-group --log-group-name /aws/lambda/dva-bench
aws iam detach-role-policy --role-name dva-bench \
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
aws iam delete-role --role-name dva-bench
```

## Flashcards

- Cold start-এ কী ঘটে? :: Lambda code load করে, runtime চালু করে এবং handler-এর বাইরের code চালায়।
- কত memory-তে একটি function একটি vCPU পায়? :: 1,769 MB।
- Concurrency কীভাবে হিসাব করবেন? :: সেকেন্ডে request × সেকেন্ডে গড় duration।
- Reserved concurrency কী করে? :: একটি function-এর ভাগ নিশ্চিত ও সীমিত করে। বাড়তি খরচ নেই।
- Provisioned concurrency কী করে? :: Environment তৈরি রাখে, আর চালু থাকলে খরচ হয়।
- কোন runtime SnapStart সমর্থন করে? :: Java 11+, Python 3.12+ ও .NET 8+।
- SnapStart ও provisioned concurrency কি একসঙ্গে চলে? :: একই version-এ নয়।
- RDS Proxy কিসের সমাধান? :: অনেক Lambda environment থেকে অতিরিক্ত database connection।
- API Gateway cache entry-র default মেয়াদ কত? :: 300 সেকেন্ড। সর্বোচ্চ 3,600।
- Lambda-র synchronous payload-এর সীমা কত? :: Request ও response প্রতিটির জন্য 6 MB।
- Throttled client কোন status code পায়? :: 429
- একটি function কত দ্রুত scale করতে পারে? :: প্রতি 10 সেকেন্ডে 1,000 environment করে।

## Sources

- [Lambda quotas](https://docs.aws.amazon.com/lambda/latest/dg/gettingstarted-limits.html)
- [Lambda memory](https://docs.aws.amazon.com/lambda/latest/dg/configuration-memory.html)
- [Execution environment lifecycle](https://docs.aws.amazon.com/lambda/latest/dg/lambda-runtime-environment.html)
- [Understanding Lambda concurrency](https://docs.aws.amazon.com/lambda/latest/dg/lambda-concurrency.html)
- [Lambda scaling behaviour](https://docs.aws.amazon.com/lambda/latest/dg/scaling-behavior.html)
- [Lambda SnapStart](https://docs.aws.amazon.com/lambda/latest/dg/snapstart.html)
- [Scaling for SQS event sources](https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-scaling.html)
- [Amazon RDS Proxy](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/rds-proxy.html)
- [API Gateway caching](https://docs.aws.amazon.com/apigateway/latest/developerguide/api-gateway-caching.html)
- [API Gateway throttling](https://docs.aws.amazon.com/apigateway/latest/developerguide/api-gateway-request-throttling.html)
- [REST API quotas](https://docs.aws.amazon.com/apigateway/latest/developerguide/api-gateway-execution-service-limits-table.html)

## Question 1

**Domain:** Troubleshooting and Optimization
**Topic:** Memory and CPU

256 MB memory-র একটি Lambda function thumbnail তৈরি করে। এতে 6 সেকেন্ড লাগে, সর্বোচ্চ 110 MB ব্যবহার হয়, আর হিসাবের সময় অন্য কোনো service-কে call করে না।

কোন পরিবর্তন সবচেয়ে সম্ভবত (MOST likely) এটিকে দ্রুত করবে?

- A. Reserved concurrency 100 করা
- B. Timeout 30 সেকেন্ড করা
- C. Code একটি Lambda layer-এ সরানো
- D. Memory 1,769 MB করা

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Function-টি হিসাব করে, তাই তার CPU দরকার, আর Lambda memory-র অনুপাতে CPU দেয়। কম memory ব্যবহার এখানে গুরুত্বপূর্ণ নয়। Reserved concurrency ঠিক করে কতগুলো copy চলতে পারে। লম্বা timeout শুধু ধীর থাকার সুযোগ দেয়। Layer বদলায় code কীভাবে package করা।

</details>

## Question 2

**Domain:** Troubleshooting and Optimization
**Topic:** Cold starts

একটি Node.js Lambda function একটি online checkout-এর request-এর উত্তর দেয়। প্রতিদিন সকাল 9:00-টায় traffic দ্রুত বাড়ে, আর প্রথম customer-রা কয়েক সেকেন্ড অপেক্ষা করেন। Latency-র লক্ষ্য কঠোর।

Developer-এর কী করা উচিত?

- A. একটি alias-এ provisioned concurrency বসানো, আর 9:00-টার আগে তা বাড়ার সময়সূচি দেওয়া
- B. Function-এ reserved concurrency বসানো
- C. SnapStart চালু করা
- D. Function-এর timeout বাড়ানো

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Provisioned concurrency চালু হওয়া environment তৈরি রাখে, আর সময়সূচি খরচকে চূড়ার সময়ে সীমিত রাখে। Reserved concurrency ভাগ নিশ্চিত করে, কিন্তু তার environment-ও cold start করে। SnapStart Node.js runtime সমর্থন করে না। Timeout কিছুই ছোট করে না।

</details>

## Question 3

**Domain:** Troubleshooting and Optimization
**Topic:** Database connections

চূড়ার সময় Amazon RDS for PostgreSQL ব্যবহার করা একটি Lambda function "too many connections" দিয়ে ব্যর্থ হয়। Query-গুলো নিজে দ্রুত।

সবচেয়ে ভালো (BEST) সমাধান কোনটি?

- A. Function-এর memory বাড়ানো
- B. প্রতি request-এ handler-এ নতুন connection খোলা, আর শেষে বন্ধ করা
- C. Amazon RDS Proxy-র মাধ্যমে connect করা
- D. Function-এর reserved concurrency বাড়ানো

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** RDS Proxy অনেক environment-এর মধ্যে database connection-এর ছোট একটি pool ভাগ করে। বেশি memory সংখ্যাটি বদলায় না। প্রতি request-এ connection খুললেও প্রতিটি চলমান environment-এর একটি করে লাগে, আর তা ধীর। বেশি concurrency সমস্যা বাড়ায়।

</details>

## Question 4

**Domain:** Troubleshooting and Optimization
**Topic:** Long requests

একটি client একটি REST API call করে, যা একটি Lambda function দিয়ে report তৈরি করে। বড় report-এর ক্ষেত্রে client 29 সেকেন্ড পরে 504 পায়, যদিও function 90 সেকেন্ড পরে সফলভাবে শেষ হয়।

কোন সমাধান সবচেয়ে মানানসই (BEST)?

- A. Function-এর timeout 5 মিনিট করা
- B. Request-টি একটি SQS queue-এ রাখা, একটি ID-সহ 202 ফেরত দেওয়া, আর client-কে পরে report নিতে দেওয়া
- C. API Gateway cache চালু করা
- D. Function-এর জন্য provisioned concurrency বসানো

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** API Gateway তার integration timeout-এ অপেক্ষা থামায়, তাই লম্বা কাজ asynchronously চলা উচিত। Function আগেই শেষ হয়, তাই তার timeout সীমা নয়। যে উত্তর সময়মতো আসেই না, cache তা রাখতে পারে না। Provisioned concurrency শুধু cold start বাঁচায়।

</details>

## Question 5

**Domain:** Troubleshooting and Optimization
**Topic:** Protecting a backend

একটি Lambda function একটি SQS queue থেকে পড়ে এবং একটি partner-এর API call করে। Partner একই সময়ে শুধু 20টি request-এর অনুমতি দেয়। Account-এর অন্য function-গুলোতে প্রভাব পড়া চলবে না।

কোন দুটি setting parallel call-এর সংখ্যা সীমিত করতে পারে? (Select TWO.)

- A. Event source mapping-এ maximum concurrency 20, আর function-এ একবারে একটি call
- B. Provisioned concurrency 20
- C. Queue-এর জন্য ছোট visibility timeout
- D. Function-এ reserved concurrency 20, আর function-এ একবারে একটি call
- E. বড় batch size

<details>
<summary>Answer</summary>

**Answer:** A, D

**Explanation:** দুটি setting-ই একসঙ্গে সর্বোচ্চ 20টি environment চলতে দেয়। Maximum concurrency এই queue-এর জন্য, আর reserved concurrency পুরো function-এর জন্য। Provisioned concurrency সীমা নয়, কারণ বেশি request সাধারণ environment ব্যবহার করে। ছোট visibility timeout duplicate ঘটাতে পারে। বড় batch প্রতি call-এ বেশি message দেয়, কিন্তু environment সীমিত করে না।

</details>
