# দিন 11: Secret, স্পর্শকাতর ডেটা ও logging

**Domain:** Security (26%)

Secret ফাঁস হয় খুব সাধারণ উপায়ে: commit-এ একটি password, log-এর লাইনে একটি token, image-এর ভেতরে একটি key। আজকের বিষয় হলো এসব জায়গা থেকে secret দূরে রাখা, আর এমন log লেখা যা কাজে লাগে কিন্তু কিছু ফাঁস করে না।

## Objectives

- [ ] Secrets Manager ও Parameter Store-এর মধ্যে বেছে নেওয়া
- [ ] Secret কোথায় কোথায় ফাঁস হয় এবং প্রতিটির সমাধান বলা
- [ ] CloudTrail ও CloudWatch Logs আলাদা করে চেনা
- [ ] Request ID-সহ, স্পর্শকাতর ডেটা ছাড়া structured log লেখা
- [ ] Log retention ঠিক করা, আর error-কে metric-এ পরিণত করা
- [ ] Input validation, output encoding ও dependency scanning ব্যাখ্যা করা

## Core concepts

### Secrets Manager নাকি Parameter Store?

| | Secrets Manager | Parameter Store |
| --- | --- | --- |
| Automatic rotation | **আছে** | নেই |
| Encryption | সবসময়, KMS দিয়ে | `SecureString` type হলে |
| সবচেয়ে বড় মান | 64 KB | 4 KB (standard), 8 KB (advanced) |
| খরচ | প্রতিটি secret ও API call-এর জন্য | Standard parameter: বাড়তি খরচ নেই |
| অন্য Region-এ কপি | আগে থেকেই আছে | নিজে বানাতে হয় |
| অন্য account-এর জন্য resource policy | আছে | Advanced parameter AWS RAM দিয়ে share করা যায় |
| যখন বেছে নেবেন | Database password, বদলায় এমন API key | Setting, feature value, কদাচিৎ বদলায় এমন secret |

তিনটি বিষয় জেনে রাখা ভালো:

- Parameter-এর নাম একটি **hierarchy** তৈরি করে, যেমন `/dva/prod/db-url`। `GetParametersByPath` পুরো একটি শাখা পড়ে, আর IAM একটি role-কে শুধু সেই শাখায় সীমিত রাখতে পারে।
- `WithDecryption` না চাইলে `SecureString` encrypted অবস্থায় ফেরত আসে। নিজের key ব্যবহার করলে caller-এর `kms:Decrypt`-ও লাগে।
- অনেক managed secret-এ, যেমন Amazon RDS-এর master password-এ, **managed rotation** Lambda function ছাড়াই কাজ করে। অন্যগুলোতে একটি Lambda function rotation করে।

### Secret কোথায় ফাঁস হয়

| জায়গা | কেন সমস্যা | যা ভালো |
| --- | --- | --- |
| Source code | Git প্রতিটি version রেখে দেয়। লাইন মুছলে secret মোছে না। | চলার সময় পড়ুন। **যা commit হয়েছে, তা rotate করুন।** |
| `.env` ফাইল | এগুলো commit, কপি ও email হয়ে যায় | `.gitignore`-এ যোগ করুন, আর শুধু পরীক্ষার মান রাখুন |
| AMI ও container image | Image চালু বা pull করতে পারে এমন যে কেউ পড়তে পারে | Application শুরু হওয়ার সময় secret আনুন |
| Lambda environment variable | At rest encrypted, কিন্তু configuration পড়তে পারে এমন যে কেউ দেখতে পায় | সেখানে শুধু secret-এর **নাম** রাখুন |
| Log | অনেক মানুষ ও tool পড়তে পারে, প্রায়ই বছরের পর বছর | মান কখনো log করবেন না। দ্বিতীয় স্তরের সুরক্ষা হিসেবে mask করুন। |
| CloudFormation template | Parameter ও template পরে পড়া যায় | `{{resolve:secretsmanager:dva/db:SecretString:password}}`-এর মতো **dynamic reference** |

Secret ফাঁস হয়ে গেলে ক্রমটি গুরুত্বপূর্ণ:

```flow
Secret-টি **rotate বা বাতিল** করুন, যাতে ফাঁস হওয়া কপি অকেজো হয়
ব্যাখ্যা করা যায় না এমন ব্যবহার আছে কি না **CloudTrail-এ দেখুন**
Code থেকে **সরান**, আর Secrets Manager থেকে পড়ুন
Pipeline-এ secret scanning দিয়ে পরেরটি **ঠেকান**
```

### CloudTrail নাকি CloudWatch Logs?

| | CloudTrail | CloudWatch Logs |
| --- | --- | --- |
| যে প্রশ্নের উত্তর দেয় | **কে**, কখন, কোথা থেকে কোন AWS API call করেছে? | আমার **application** কী করেছে? |
| কে লেখে | AWS, প্রতিটি API call-এর জন্য | আপনার code ও AWS service |
| উদাহরণ | Table-টি কে মুছেছে? | Order 42 কেন ব্যর্থ হলো? |
| কত দিন থাকে | Event history: 90 দিন। Trail যত দিন চান S3-তে event রাখে। | চিরকাল, যদি না retention period ঠিক করেন |

- `CreateFunction`-এর মতো **management event** default-এই রেকর্ড হয়।
- S3 `GetObject` বা Lambda `Invoke`-এর মতো **data event** সংখ্যায় অনেক। এগুলো **default-এ বন্ধ** এবং বাড়তি খরচ হয়।

### কাজের log

**Structured log** হলো JSON, প্রতিটি event-এর জন্য একটি object। Field ধরে খোঁজা যায়:

```json
{"level": "ERROR", "requestId": "8f1c2f5e", "action": "createOrder", "orderId": "42", "error": "PaymentTimeout"}
```

- প্রতিবার **request ID** log করুন। Lambda-য় এটি Python-এ `context.aws_request_id`, আর Node.js-এ `context.awsRequestId`। এটি একটি invocation-এর সব লাইনকে একসঙ্গে বাঁধে।
- একটি request-কে কয়েকটি service জুড়ে অনুসরণ করতে শুরুতেই একটি **correlation ID** তৈরি করুন, আর header ও message-এ তা এগিয়ে দিন।
- Lambda নিজেই JSON-এ log লিখতে পারে: JSON log format বেছে নিন, আর application ও system-এর জন্য log level ঠিক করুন।
- পরিচয় log করুন, বিষয়বস্তু নয়: `customerId` ঠিক আছে, কিন্তু নাম, card number, token বা পুরো request body কখনো নয়।

**CloudWatch Logs data protection** email address ও credentials-এর মতো স্পর্শকাতর ডেটা খুঁজে mask করে। শুধু `logs:Unmask` আছে এমন principal আসলটি দেখে। এটি একটি বাড়তি সুরক্ষা, সবকিছু log করার অনুমতি নয়।

### Retention ও metric filter

- Log group **default-এ ডেটা অনির্দিষ্টকাল** রাখে। Retention period ঠিক করুন, নইলে প্রতি মাসে খরচ ও ঝুঁকি বাড়ে।
- **Metric filter** মিলে যাওয়া log-এর লাইনকে CloudWatch metric-এ পরিণত করে। এরপর একটি alarm সেই metric-এ নজর রাখতে পারে।
- Filter পেছনের ডেটায় কাজ করে না। Filter তৈরির **পরে** আসা event-ই শুধু গোনে।

```flow
`"level": "ERROR"` আছে এমন log-এর লাইন
**Metric filter** `{ $.level = "ERROR" }` একটি metric-এ 1 যোগ করে
5 মিনিটে যোগফল 0-এর বেশি হলে **alarm**
**SNS** team-কে জানায়
```

### Input, output ও dependency

| ঝুঁকি | প্রতিরক্ষা |
| --- | --- |
| ভুল বা ক্ষতিকর input | **Server-এ যাচাই করুন**: type, দৈর্ঘ্য, format, অনুমোদিত মান। আপনার code চলার আগেই API Gateway REST API একটি JSON schema দিয়ে request যাচাই করতে পারে। |
| Query-তে injection | মান parameter হিসেবে দিন, যেমন `ExpressionAttributeValues`। String জোড়া দিয়ে কখনো query বানাবেন না। |
| Web page-এ script (XSS) | যেখানে দেখাবেন, যেমন HTML, তার উপযোগী করে **output encode করুন** |
| পরিচিত web attack | API Gateway, CloudFront বা load balancer-এর সামনে AWS WAF। এটি validation-এর সঙ্গে যোগ হয়, তার বদলি নয়। |
| দুর্বলতা আছে এমন library | Dependency scan করুন। **Amazon Inspector** Lambda function, ECR image ও EC2 instance scan করে। |

Client-কে ছোট, সাধারণ একটি error দিন, সঙ্গে request ID। বিস্তারিত log-এ রাখুন।

## Exam traps and keywords

| প্রশ্নে যা দেখবেন | যা ভাববেন |
| --- | --- |
| "Rotate credentials automatically" | Secrets Manager |
| "Store configuration at the lowest cost" | Parameter Store, standard tier |
| "Who changed" বা "who deleted" | CloudTrail |
| "Which user downloaded the object" | CloudTrail **data event** |
| "Alarm on a word in the logs" | Metric filter ও alarm |
| "Log storage costs keep growing" | Log group-এ retention period |
| "Hide personal data in logs" | CloudWatch Logs data protection |

- **ফাঁদ: password-এর জন্য encrypted environment variable যথেষ্ট।** Function-এর configuration পড়তে পারে এমন যে কেউ তা দেখতে পায়।
- **ফাঁদ: commit হওয়া secret মুছে ফেলা।** এটি history-তে থেকেই যায়, তাই rotate করুন।
- **ফাঁদ: metric filter গত সপ্তাহের error দেখায়।** এটি তৈরির সময় থেকে গোনা শুরু করে। পুরোনো log খুঁজুন Logs Insights দিয়ে।
- **ফাঁদ: CloudTrail default-এ সবকিছু রেকর্ড করে।** Data event বন্ধ থাকে।

## Hands-on lab

খরচ খুবই কম: একটি secret মাসে প্রায় US$0.40, শুধু যতক্ষণ সেটি থাকে।

- [ ] `dva-orders` নামে একটি function তৈরি করুন, যার code-এ একটি বানানো key আছে, `API_KEY = "example-123"`। এই ভুলটিই আপনি ঠিক করবেন।
- [ ] Key-টি Secrets Manager-এ রাখুন:

```bash
aws secretsmanager create-secret --name dva/payment \
  --secret-string '{"apiKey": "example-456"}'
```

- [ ] Code বদলান। Secret-এর নাম আসে `SECRET_ID` নামের environment variable থেকে:

```python
import json
import os
import time

import boto3

secrets = boto3.client("secretsmanager")
cache = {"until": 0.0, "value": ""}


def api_key():
    if time.monotonic() >= cache["until"]:
        reply = secrets.get_secret_value(SecretId=os.environ["SECRET_ID"])
        cache["value"] = json.loads(reply["SecretString"])["apiKey"]
        cache["until"] = time.monotonic() + 300
    return cache["value"]


def log(level, context, **fields):
    print(json.dumps({"level": level, "requestId": context.aws_request_id, **fields}))


def handler(event, context):
    order_id = str(event.get("orderId", ""))
    if not order_id.isdigit() or len(order_id) > 10:
        log("ERROR", context, action="createOrder", error="InvalidOrderId")
        return {"statusCode": 400, "body": json.dumps({"requestId": context.aws_request_id})}
    api_key()
    log("INFO", context, action="createOrder", orderId=order_id)
    return {"statusCode": 200, "body": json.dumps({"orderId": order_id})}
```

- [ ] Role-কে শুধু এই একটি secret-এ `secretsmanager:GetSecretValue` দিন। এই ল্যাবে text log format-ই চলবে, কারণ code নিজেই JSON লেখে।
- [ ] Retention ঠিক করুন, আর metric filter তৈরি করুন:

```bash
aws logs put-retention-policy --log-group-name /aws/lambda/dva-orders \
  --retention-in-days 7
aws logs put-metric-filter --log-group-name /aws/lambda/dva-orders \
  --filter-name dva-errors --filter-pattern '{ $.level = "ERROR" }' \
  --metric-transformations \
  metricName=OrderErrors,metricNamespace=DVA,metricValue=1,defaultValue=0
```

- [ ] `{"orderId": "42"}` ও `{"orderId": "abc"}` দিয়ে function invoke করুন। Log-এ দুটি request ID খুঁজে বের করুন, আর কয়েক মিনিট পরে `DVA` namespace-এ `OrderErrors` metric দেখুন।
- [ ] Log-এ `example-456` খুঁজুন। কিছুই পাওয়ার কথা নয়।
- [ ] পরিষ্কার করুন: function, তার role, log group ও secret মুছুন। Metric filter log group-এর সঙ্গেই চলে যায়।

## Flashcards

- কোন service নিজে নিজে secret rotate করে? :: AWS Secrets Manager।
- Parameter Store-এ standard parameter সর্বোচ্চ কত বড়? :: 4 KB। Advanced parameter 8 KB পর্যন্ত।
- Secret Git-এ commit হয়ে গেলে সবার আগে কী করবেন? :: Rotate বা বাতিল করবেন।
- "এই API কে call করেছে" প্রশ্নের উত্তর কোন service দেয়? :: AWS CloudTrail।
- CloudTrail event history কত দিন পেছনে যায়? :: 90 দিন, management event-এর জন্য।
- CloudTrail data event কি default-এ রেকর্ড হয়? :: না। চালু করতে হয়, আর বাড়তি খরচ হয়।
- Log group default-এ কত দিন ডেটা রাখে? :: অনির্দিষ্টকাল।
- Metric filter কী করে? :: মিলে যাওয়া log event-কে CloudWatch metric-এ পরিণত করে।
- Metric filter কি পুরোনো log event গোনে? :: না, শুধু তৈরির পরে আসা event।
- কোন permission mask করা log ডেটা দেখায়? :: `logs:Unmask`
- কোন service Lambda function ও ECR image-এ দুর্বল package খোঁজে? :: Amazon Inspector।
- CloudFormation template-এ secret কীভাবে ব্যবহার করবেন? :: Dynamic reference দিয়ে, যেমন `{{resolve:secretsmanager:…}}`।

## Sources

- [Rotating secrets](https://docs.aws.amazon.com/secretsmanager/latest/userguide/rotating-secrets.html)
- [Parameter Store tiers](https://docs.aws.amazon.com/systems-manager/latest/userguide/parameter-store-advanced-parameters.html)
- [Dynamic references](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/dynamic-references.html)
- [CloudTrail events](https://docs.aws.amazon.com/awscloudtrail/latest/userguide/cloudtrail-events.html)
- [CloudTrail event history](https://docs.aws.amazon.com/awscloudtrail/latest/userguide/view-cloudtrail-events.html)
- [Log groups and retention](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/Working-with-log-groups-and-streams.html)
- [Metric filters](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/MonitoringLogData.html)
- [Masking sensitive log data](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/mask-sensitive-log-data.html)
- [Lambda log formats](https://docs.aws.amazon.com/lambda/latest/dg/monitoring-cloudwatchlogs-logformat.html)
- [Amazon Inspector for Lambda](https://docs.aws.amazon.com/inspector/latest/user/scanning-lambda.html)

## Question 1

**Domain:** Security
**Topic:** Leaked secrets

একজন developer দেখলেন, দুই সপ্তাহ আগে তৃতীয় পক্ষের একটি API key Git repository-তে commit হয়েছে। কয়েকজন repository-টি clone করেছেন।

Developer-এর সবার আগে (FIRST) কী করা উচিত?

- A. লাইনটি মুছে নতুন commit push করা
- B. Key-টি বাতিল করে নতুন একটি নেওয়া
- C. Repository-টি private করা
- D. ফাইলটি AWS KMS দিয়ে encrypt করা

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** ধরে নিতে হবে key-টি অন্যরা জানে, তাই সেটি অকেজো করতে হবে। লাইন মুছলেও তা history ও প্রতিটি clone-এ থেকে যায়। এখন repository private করলে বা ফাইল encrypt করলে কপিগুলো ফেরত আসে না। এরপর নতুন key-র জায়গা Secrets Manager-এ।

</details>

## Question 2

**Domain:** Security
**Topic:** CloudTrail data events

একজন auditor জানতে চান, গত রাতে কোন IAM role একটি Amazon S3 bucket থেকে নির্দিষ্ট একটি object download করেছে। CloudTrail event history-তে bucket-এর পরিবর্তন দেখা যায়, কিন্তু কোনো download নেই।

ভবিষ্যতে যাতে এই প্রশ্নের উত্তর দেওয়া যায়, developer-এর কী করা উচিত?

- A. একটি CloudTrail trail-এ bucket-টির S3 data event চালু করা
- B. Event history-র retention period বাড়ানো
- C. `GetObject`-এর জন্য একটি CloudWatch Logs metric filter তৈরি করা
- D. Customer managed key দিয়ে default encryption চালু করা

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Object download হলো data event, যা default-এ রেকর্ড হয় না। Event history 90 দিনের management event রাখে, আর সেই সময় বাড়ানো যায় না। Metric filter-এর জন্য এমন log event লাগে যা এখনো নেই। Customer managed key দিয়ে encryption ডেটা সুরক্ষিত রাখে, কিন্তু তা download-এর নির্ভরযোগ্য তালিকা নয়।

</details>

## Question 3

**Domain:** Troubleshooting and Optimization
**Topic:** Metric filters

একটি Lambda function JSON log লেখে। `"level": "ERROR"` আছে এমন লাইন এলে team-কে জানাতে হবে, সবচেয়ে কম (LEAST) operational effort-এ।

Developer-এর কোন সমাধান বেছে নেওয়া উচিত?

- A. একটি scheduled Lambda function, যা প্রতি মিনিটে log পড়ে
- B. একটি subscription filter, যা সব log Amazon Kinesis Data Streams-এ পাঠায়
- C. Log group Amazon S3-তে export করে Amazon Athena query চালানো
- D. একটি metric filter ও CloudWatch alarm, যা একটি Amazon SNS topic-এ জানায়

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Metric filter ও alarm শুধু configuration, আর কয়েক মিনিটেই সাড়া দেয়। Scheduled function মানে দেখাশোনা করার মতো code। Stream-এর জন্য consumer লাগে এবং খরচ বেশি। Export পরে বিশ্লেষণের জন্য, সতর্কবার্তার জন্য নয়।

</details>

## Question 4

**Domain:** Security
**Topic:** Choosing a secret store

একটি company এমন একটি application চালায় যার প্রায় 200টি setting আছে, যেমন URL ও page size। সঙ্গে আছে একটি database password, যা code ছাড়াই প্রতি 30 দিনে বদলাতে হবে। Company সবচেয়ে কম খরচ চায়।

কোন সমাধান সবচেয়ে উপযুক্ত (BEST)?

- A. সব মান Secrets Manager-এ রাখা
- B. সব মান Parameter Store-এ `SecureString` parameter হিসেবে রাখা
- C. Setting-গুলো Parameter Store standard parameter-এ, আর password Secrets Manager-এ রাখা
- D. Setting-গুলো Lambda environment variable-এ, আর password একটি encrypted S3 object-এ রাখা

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Standard parameter-এর বাড়তি খরচ নেই, আর Secrets Manager password rotate করে। 200টি setting Secrets Manager-এ রাখলে প্রতিটির জন্য মাসিক খরচ হয়। Parameter Store মান rotate করে না। S3 object-এর জন্য নিজের rotation code লিখতে হতো।

</details>

## Question 5

**Domain:** Security
**Topic:** Sensitive data in logs

Support staff Amazon CloudWatch Logs-এ একটি application-এর log group পড়েন। Log-এ মাঝে মাঝে গ্রাহকদের email address থাকে। দুজন security engineer-কে তবুও আসল লেখা দেখতে পারতে হবে।

কোন দুটি ধাপ এই চাহিদা পূরণ করে? (Select TWO.)

- A. Email address mask করে এমন একটি data protection policy তৈরি করা
- B. Customer managed KMS key দিয়ে log group encrypt করা
- C. Log group-এর retention period 1 দিন করা
- D. শুধু ওই দুই engineer-কে `logs:Unmask` দেওয়া
- E. Email address-এর সঙ্গে মেলে এমন একটি metric filter তৈরি করা

<details>
<summary>Answer</summary>

**Answer:** A, D

**Explanation:** Policy সবার জন্য address mask করে, আর শুধু unmask permission আছে এমন principal আসলটি দেখে। Encryption জমা থাকা ডেটা সুরক্ষিত রাখে, কিন্তু log group-এর পাঠকেরা plain text-ই দেখে। কম retention period সেই দিনে কিছুই লুকায় না। Metric filter লাইন গোনে, বদলায় না।

</details>
