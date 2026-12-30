# দিন 25: Deployment ও production incident-এর scenario

**Domain:** Troubleshooting and Optimization (22%)

আজ সবচেয়ে কঠিন ধরনের exam প্রশ্নের অনুশীলন: কয়েকটি উত্তরই কিছু না কিছু কাজে আসে, কিন্তু মাত্র একটি কারণটি সরায়। প্রতিটি incident-এ একই পাঁচটি ধাপ ব্যবহার করবেন, যাতে শুধু লক্ষণ দেখে কখনো অনুমান না করেন।

## Objectives

- [ ] প্রতিটি incident-এ একই পাঁচটি ধাপ ব্যবহার করা
- [ ] Lambda, ECS, S3 ও KMS-এ `AccessDenied`-এর কারণ খুঁজে পাওয়া
- [ ] API Gateway-র 403, 429 ও 5xx response আলাদা করা
- [ ] একটি ECS task কেন থেমেছে বা unhealthy থাকে, ব্যাখ্যা করা
- [ ] ব্যর্থ deployment বা stack-এ প্রথম error খুঁজে পাওয়া
- [ ] সবচেয়ে ছোট নিরাপদ সমাধান বেছে নেওয়া, আর যাচাইয়ের উপায় বলা

## Core concepts

### পাঁচটি ধাপ

```flow
**1. Component:** কোন অংশ আগে ব্যর্থ হয়?
**2. প্রমাণ:** কোন metric, log, event বা policy তা দেখায়?
**3. কারণ:** সবচেয়ে সম্ভাব্য কারণ কী?
**4. সমাধান:** সবচেয়ে ছোট নিরাপদ পরিবর্তন কী?
**5. যাচাই:** কাজ করছে, কীভাবে দেখবেন?
```

Incident-এর ঠিক আগে কোনো release হলে **আগে roll back করুন**, কারণ পরে খুঁজুন। User-রা আপনার বিশ্লেষণের জন্য অপেক্ষা করেন না।

ছোট সমাধান একটি জিনিস বদলায়। `"Action": "*"`, public bucket বা 30 মিনিটের timeout হয়তো error থামায়, কিন্তু প্রতিটি নতুন সমস্যা খোলে। Exam-এ ওগুলোই ভুল উত্তর।

### প্রমাণ কোথায়?

| প্রশ্ন | কোথায় দেখবেন |
| --- | --- |
| আমার code কী বলেছে? | CloudWatch Logs |
| কখন থেকে, আর কতবার? | CloudWatch metrics |
| শৃঙ্খলের কোন call ধীর ছিল? | AWS X-Ray |
| কে কী বদলেছে বা call করেছে? | **CloudTrail** |
| Task কেন থেমেছে? | ECS: `stoppedReason`, আর service event |
| Stack কেন ব্যর্থ? | CloudFormation event: **প্রথম** ব্যর্থতা |
| Build বা deployment কেন ব্যর্থ? | CodeBuild log, বা CodeDeploy lifecycle event |

### AccessDenied message পড়ুন

```text
User: arn:aws:sts::111122223333:assumed-role/orders-role/orders is not authorized to perform:
dynamodb:PutItem on resource: arn:aws:dynamodb:ap-southeast-2:111122223333:table/orders
because no identity-based policy allows the dynamodb:PutItem action
```

এটি চারটি প্রশ্নের উত্তর দেয়: **কে** (আপনার প্রত্যাশিত role কি?), **কোন action**, **কোন resource**, আর প্রায়ই **কোন ধরনের policy**।

| Message যা বলে | অর্থ | সমাধান |
| --- | --- | --- |
| "no identity-based policy allows" | কিছুই permission দেয় না | Role-এ এই resource-এর ওপর এই action যোগ করুন |
| "with an explicit deny in ..." | একটি policy নিষেধ করে | ওই policy খুঁজুন। আরেকটি `Allow`-তে কাজ হয় না |
| "no permissions boundary allows" | Boundary role-এর চেয়ে সংকীর্ণ | ঠিক মনে হলে boundary বাড়ান |
| একটি `kms:` action | সমস্যা key-তে, bucket বা queue-এ নয় | Key policy বা key-র জন্য IAM permission |

## Incident playbook

### 1. Lambda বা ECS থেকে AccessDenied

| ধাপ | উত্তর |
| --- | --- |
| Component | অন্য service-এ code-এর call |
| প্রমাণ | Role-এর ARN-সহ log। ECS-এ: এটি task role, না execution role? |
| কারণ | Role-এ action বা resource নেই। DynamoDB-তে প্রায়ই **index**-এর ARN বাদ পড়ে: `table/orders/index/*` |
| সমাধান | একটি resource-এর ওপর একটি action। ECS-এ: আপনার code **task role** ব্যবহার করে। Image, শুরুর log ও task definition-এর secret **execution role** ব্যবহার করে |
| যাচাই | Call-টি আবার করুন। IAM policy simulator দিয়ে policy test করুন |

### 2. Lambda: timeout বা throttling

| | Timeout | Throttling |
| --- | --- | --- |
| প্রমাণ | `Task timed out after 3.00 seconds`, আর `Duration` সীমায় | `Throttles` 0-র বেশি, 429 বা `TooManyRequestsException`। **কোনো log নেই**, কারণ code চলেইনি |
| কারণ | ধীর dependency, কম memory, VPC থেকে পথ নেই | Reserved concurrency কম, বা account-এর সীমায় পৌঁছেছে |
| সমাধান | কিসের জন্য অপেক্ষা করে, খুঁজুন। VPC-তে: NAT gateway বা endpoint | Reservation বা quota বাড়ান, duration কমান, বা queue ব্যবহার করুন |
| যাচাই | `Duration` p99 timeout-এর অনেক নিচে | চাপের মধ্যেও `Throttles` 0 থাকে |

### 3. API Gateway: 403, 429 ও 5xx

| Code | Message বা লক্ষণ | কারণ |
| --- | --- | --- |
| 401 | `Unauthorized` | Token নেই বা সঠিক নয় |
| 403 | `Missing Authentication Token` | এই stage-এ path বা method **নেই**, বা request sign করা নয় |
| 403 | `Forbidden` | API key নেই বা ভুল, বা AWS WAF |
| 403 | `User is not authorized...` | Authoriser বা resource policy না বলে |
| 429 | `Too Many Requests`, `Limit Exceeded` | Throttling, বা usage plan-এর quota |
| 500 | `Internal server error` | প্রায়ই: API Gateway-র function invoke করার **অনুমতি নেই**, বা authoriser ব্যর্থ |
| 502 | `Internal server error` | Function crash করেছে, বা তার উত্তরের **format ভুল**: `statusCode` নেই, বা `body` text নয় |
| 503 | `Service Unavailable` | Backend পাওয়া যাচ্ছে না |
| 504 | `Endpoint request timed out` | Backend-এর integration timeout-এর চেয়ে বেশি সময় লাগে |

কোন ধাপ ব্যর্থ হয় দেখতে stage-এর **execution log** চালু করুন। Access log দেখায় কে call করেছে, আর কোন status পেয়েছে।

### 4. S3 ও KMS

```flow
**IAM policy**-তে কি action-টি সঠিক ARN-সহ আছে: object-এর জন্য `bucket/*`, তালিকার জন্য `bucket`?
**Bucket policy**-তে কি কোনো `Deny` আছে, যেমন TLS ছাড়া request-এর জন্য?
Bucket কি অন্য **account**-এ? তাহলে দুই পক্ষকেই allow করতে হবে
Object কি **SSE-KMS** দিয়ে encrypt করা? তাহলে caller-এর key-ও লাগে
**Block Public Access** কি কোনো public policy আটকাচ্ছে?
```

- SSE-KMS object পড়তে `kms:Decrypt` লাগে, আর লিখতে `kms:GenerateDataKey`। Multipart upload-এ দুটিই লাগে।
- AWS managed key `aws/s3` অন্য account-এর সঙ্গে share করা যায় না। Customer managed key ব্যবহার করুন।
- Caller-এর `s3:ListBucket` না থাকলে না থাকা object 404-এর বদলে **403** দেয়।

### 5. ECS: থেমে যাওয়া, image নেই, unhealthy

| লক্ষণ | কারণ | সমাধান |
| --- | --- | --- |
| `CannotPullContainerError`, "not found" | ভুল image নাম বা tag | Task definition ঠিক করুন |
| `CannotPullContainerError`, timeout | ECR-এর পথ নেই | NAT gateway, বা ECR **ও** S3-এর endpoint |
| `CannotPullContainerError`, 403 | Execution role-এর ECR permission নেই | `AmazonECSTaskExecutionRolePolicy` |
| `ResourceInitializationError`, secret | Execution role secret পড়তে পারে না, বা পথ নেই | Permission বা network |
| `OutOfMemoryError`, exit code 137 | Memory-র সীমায় পৌঁছেছে | বেশি memory, বা leak খুঁজুন |
| Essential container exited, code 1 | Application crash করেছে | Application-এর log |
| `failed ELB health checks` | ভুল port বা path, security group, বা ধীর শুরু | ঠিক করুন, বা **health check grace period** দিন |

### 6. CodePipeline ও CodeDeploy

| লক্ষণ | কারণ | সমাধান |
| --- | --- | --- |
| Source stage ব্যর্থ | Connection অনুমোদিত নয়, বা branch-এর নাম বদলেছে | Connection সম্পূর্ণ করুন |
| Build `AccessDenied` দিয়ে ব্যর্থ | **CodeBuild role**, আপনার নিজের user নয় | ওই role-এ action যোগ করুন |
| `BeforeAllowTraffic` ব্যর্থ | যাচাইয়ের function error পেয়েছে, বা কোনো ফল জানায়নি | তার log। তাকে `PutLifecycleEventHookExecutionStatus` call করতে হবে |
| EC2-তে: অনেক skipped event | CodeDeploy agent চলছে না, বা permission নেই | Agent, instance profile |
| Code ঠিক, তবু roll back | Release-এর আগেই একটি alarm বাজছিল | Alarm ঠিক করুন |

CodeDeploy rollback-এর পরে pipeline নিজে থেকে আবার চেষ্টা করে না। কারণ ঠিক করে পরিবর্তনটি আবার release করুন।

### 7. CloudFormation: rollback ও drift

| Status | অর্থ | পরের ধাপ |
| --- | --- | --- |
| `ROLLBACK_COMPLETE` | প্রথম তৈরি ব্যর্থ হয়েছে | Stack মুছুন। এটি **update করা যায় না** |
| `UPDATE_ROLLBACK_COMPLETE` | Update ব্যর্থ, আর পুরোনো অবস্থা ফিরেছে | প্রথম ব্যর্থ event পড়ুন, ঠিক করুন, আবার deploy করুন |
| `UPDATE_ROLLBACK_FAILED` | ফেরার পথও ব্যর্থ | কারণ সরান, তারপর **update rollback চালিয়ে যান**। শেষ উপায় হিসেবে একটি resource বাদ দিন |
| `DELETE_FAILED` | কিছু একটা মোছা যাচ্ছে না, প্রায়ই object-সহ bucket | খালি করুন বা রেখে দিন, আর আবার মুছুন |
| Drift `MODIFIED` | কেউ stack-এর বাইরে বদলেছে | পরিবর্তনটি template-এ আনুন, বা template-এর মান আবার deploy করুন |

`Resource creation cancelled` কখনো কারণ নয়। এর মানে শুধু অন্য একটি resource আগে ব্যর্থ হয়েছে।

ব্যর্থ তৈরি পরীক্ষা করতে **preserve successfully provisioned resources** option ব্যবহার করুন। Stack তখন যা কাজ করেছে তা রেখে দেয়।

## Exam traps and keywords

| প্রশ্নে যা দেখবেন | যা ভাববেন |
| --- | --- |
| "MOST likely cause" | কোন উত্তর scenario-র **প্রতিটি** তথ্য ব্যাখ্যা করে? |
| "What should the developer do FIRST?" | Service ফিরিয়ে আনা, বা প্রমাণ সংগ্রহ। নতুন করে বানানো নয় |
| "It worked until yesterday" | একটি পরিবর্তন: CloudTrail, শেষ deployment, drift |
| "Works in one account, not in the other" | Cross-account policy, KMS key |
| "No entries in the log" | Code চলেইনি: throttling, invoke করার permission, বা log-এর permission নেই |
| "Only some requests fail" | একটি খারাপ target, একটি Availability Zone, throttling, বা canary |

- **ফাঁদ: S3-এর `AccessDenied` সব সময় S3-এর বিষয়।** SSE-KMS হলে প্রায়ই সমস্যা key-তে।
- **ফাঁদ: ECS-এ application-এর call-এর জন্য execution role।** আপনার code task role ব্যবহার করে।
- **ফাঁদ: CloudFormation-এর শেষ event-ই কারণ।** প্রথম ব্যর্থতা খুঁজুন।
- **ফাঁদ: network পথ নেই এমন function-এর জন্য লম্বা timeout।** এটি শুধু দেরিতে ব্যর্থ হয়।

## Hands-on lab

কাগজে সাতটি incident। এতে কোনো খরচ নেই, আর exam ঠিক এটিই চায়।

- [ ] সমাধান পড়ার **আগে** প্রতিটি incident-এর পাঁচটি ধাপের জন্য একটি করে লাইন লিখুন। প্রতিটিতে তিন মিনিট নিন।

| | Incident |
| --- | --- |
| **A** | একটি release-এর পরে একটি function `table/orders/index/by-status`-এ `dynamodb:Query`-র জন্য `AccessDeniedException` পায়। Table-এ `GetItem` এখনো কাজ করে। |
| **B** | একটি function গতকাল একটি VPC-তে যোগ দিয়েছে। তারপর থেকে Secrets Manager-এ তার call `Task timed out after 10.00 seconds` দিয়ে শেষ হয়। |
| **C** | একটি REST API-র পেছনের নতুন function প্রতিটি client-কে 502 দেয়। তার নিজের log-এ একটি সফল run দেখা যায়, যা `{"orderId": "7"}` ফেরত দিয়েছে। |
| **D** | একটি partner account আপনার bucket-এর তালিকা দেখতে পারে, কিন্তু প্রতিটি download `AccessDenied` দিয়ে ব্যর্থ হয়। Object-গুলো `aws/s3` key দিয়ে SSE-KMS ব্যবহার করে। |
| **E** | Fargate-এ একটি ECS service প্রতি দুই মিনিটে নতুন task চালু করে। Application চালু হতে 90 সেকেন্ড লাগে। Event বলে `failed ELB health checks`। |
| **F** | একটি stack `UPDATE_ROLLBACK_FAILED`-এ আছে। কেউ এই stack-এর একটি queue হাতে মুছে দিয়েছিলেন। |
| **G** | একটি canary release প্রতিবার শুরু হওয়ার প্রায় সঙ্গে সঙ্গে roll back হয়। নতুন version-এর log-এ কোনো error নেই। Alarm-টি **পুরো** API-র error rate দেখে, আর গত সপ্তাহ থেকে বাজছে। |

- [ ] এই সমাধানগুলোর সঙ্গে মেলান:

| | কারণ | সবচেয়ে ছোট নিরাপদ সমাধান | যাচাই |
| --- | --- | --- | --- |
| **A** | Release একটি index-এ query যোগ করেছে, আর policy-তে শুধু table-এর নাম আছে | ওই index ARN-এ `dynamodb:Query` allow করুন | Query item ফেরত দেয় |
| **B** | VPC-তে থাকা function-এর নিজে থেকে internet access থাকে না | Secrets Manager-এর interface endpoint, port 443 allow করে এমন security group-সহ | `Duration` আবার স্বাভাবিক হয় |
| **C** | উত্তর proxy format-এ নেই | `statusCode` ও text হিসেবে `body` ফেরত দিন | Client 200 পায় |
| **D** | AWS managed key share করা যায় না | Customer managed key, যার policy partner-কে allow করে। Object-গুলো আবার encrypt করুন। Partner-এর role-এ `kms:Decrypt` লাগে | Partner একটি ফাইল download করে |
| **E** | Application তৈরি হওয়ার আগেই load balancer যাচাই করে | 90 সেকেন্ডের বেশি health check grace period | Deployment steady state-এ পৌঁছায় |
| **F** | Rollback এমন একটি queue বদলাতে চায় যা আর নেই | একই নামে queue আবার তৈরি করুন, বা সেটি বাদ দিন, আর rollback চালিয়ে যান | `UPDATE_ROLLBACK_COMPLETE`, তারপর drift detection |
| **G** | Alarm অন্য কিছু মাপে, আর আগেই বাজছিল | Function-এর **নতুন version**-এর ওপর একটি alarm | Release শেষ হয়, আর ইচ্ছা করে দেওয়া error-এ তবু roll back হয় |

- [ ] প্রতিটির জন্য এমন একটি উত্তর বলুন যা শুনতে ভালো, কিন্তু অতিরিক্ত ব্যাপক। (A-র ক্ষেত্রে: সব table-এ `dynamodb:*`।)
- [ ] নিজের error log থেকে দুটি incident নিন, আর একই পাঁচ ধাপে বর্ণনা করুন।
- [ ] ঐচ্ছিক: দিন 22 বা 24-এর stack-এ A বা C ঘটান, শুধু log দেখে খুঁজে বের করুন, আর পরে stack মুছে ফেলুন।

## Flashcards

- একটি incident-এর পাঁচটি ধাপ কী কী? :: Component, প্রমাণ, কারণ, সবচেয়ে ছোট নিরাপদ সমাধান, যাচাই।
- একটি release incident ঘটালে আগে কী করবেন? :: Roll back, তারপর কারণ খোঁজা।
- Throttled function কেন কোনো log লেখে না? :: Code চলেইনি।
- `Missing Authentication Token`-এর অর্থ প্রায়ই কী? :: Stage-এ path বা method নেই।
- Lambda-সহ API Gateway থেকে 502-এর দুটি কারণ কী? :: Function crash করেছে, বা তার উত্তরের format ভুল।
- ECS-এ কোন role image pull করে? :: Execution role। (EC2 instance হলে instance role-ও পারে।)
- Exit code 137 কী ইঙ্গিত করে? :: Container-কে থামিয়ে দেওয়া হয়েছে, প্রায়ই memory শেষ হওয়ায়।
- SSE-KMS-সহ upload-এ কোন permission লাগে? :: `kms:GenerateDataKey`
- `ROLLBACK_COMPLETE`-এ থাকা stack দিয়ে কী করা যায়? :: শুধু মুছে ফেলা যায়।
- `UPDATE_ROLLBACK_FAILED` থেকে কীভাবে বেরোবেন? :: কারণ সরিয়ে update rollback চালিয়ে যান।
- কে একটি resource মুছেছে, কী দেখায়? :: CloudTrail।
- ধীরে চালু হওয়া ECS task-কে কী সময় দেয়? :: Health check grace period।

## Sources

- [Troubleshooting Lambda invocations](https://docs.aws.amazon.com/lambda/latest/dg/troubleshooting-invocation.html)
- [API Gateway response types](https://docs.aws.amazon.com/apigateway/latest/developerguide/supported-gateway-response-types.html)
- [Access denied errors in S3](https://docs.aws.amazon.com/AmazonS3/latest/userguide/troubleshoot-403-errors.html)
- [ECS stopped task errors](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/stopped-task-error-codes.html)
- [ECS image pull errors](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/task_cannot_pull_image.html)
- [ECS services with load balancers](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/troubleshoot-service-load-balancers.html)
- [Troubleshooting CloudFormation](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/troubleshooting.html)
- [Stack failure options](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/stack-failure-options.html)
- [CodeDeploy rollbacks](https://docs.aws.amazon.com/codedeploy/latest/userguide/deployments-rollback-and-redeploy.html)

## Question 1

**Domain:** Security
**Topic:** KMS and S3

একটি Lambda function একটি S3 bucket-এ ফাইল upload করে। Bucket-এর default encryption একটি customer managed key-সহ SSE-KMS-এ বদলানোর পরে প্রতিটি upload `AccessDenied` দিয়ে ব্যর্থ হয়। Function-এর role `s3:PutObject` allow করে।

সবচেয়ে ছোট কোন পরিবর্তন এর সমাধান করে?

- A. Role-কে ওই key-তে `kms:GenerateDataKey` ব্যবহারের অনুমতি দেওয়া
- B. Role-কে bucket-এ `s3:*` ব্যবহারের অনুমতি দেওয়া
- C. Bucket-এর Block Public Access বন্ধ করা
- D. Account-এর সব key-তে `kms:*` allow করা

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** SSE-KMS object লিখতে caller-এর KMS থেকে একটি data key লাগে। S3 permission আগেই আছে, তাই আরও S3 action কাজে আসে না। Sign করা request-এর সঙ্গে public access-এর সম্পর্ক নেই। সব key-তে `kms:*` কাজ করত, কিন্তু তা প্রয়োজনের চেয়ে অনেক বেশি।

</details>

## Question 2

**Domain:** Troubleshooting and Optimization
**Topic:** API Gateway errors

একজন developer একটি REST API-তে নতুন একটি method যোগ করেন এবং console-এ সফলভাবে test করেন। Stage URL-এ call করা client-রা `Missing Authentication Token` message-সহ 403 পায়। Method-টিতে কোনো authorisation লাগে না।

সবচেয়ে সম্ভাব্য (MOST likely) কারণ কী?

- A. Client-দের একটি API key পাঠাতে হবে
- B. Lambda function-এর log লেখার permission নেই
- C. পরিবর্তনের পরে API-টি stage-এ deploy করা হয়নি
- D. Usage plan-এর quota শেষ

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Stage এখনো পুরোনো snapshot দেয়, যেখানে method-টি নেই, আর API Gateway এই message দিয়ে উত্তর দেয়। API key না থাকলে `Forbidden` আসে। Log permission না থাকলে response-এ প্রভাব পড়ে না। Quota শেষ হলে 429 আসে।

</details>

## Question 3

**Domain:** Troubleshooting and Optimization
**Topic:** ECS tasks

AWS Fargate-এ একটি Amazon ECS service-এর task NAT gateway ছাড়া private subnet-এ চলে। Cluster নতুন VPC-তে সরানোর পরে সব task `CannotPullContainerError` ও timeout দিয়ে থেমে যায়। Image আছে Amazon ECR-এ।

Developer-এর কী করা উচিত?

- A. Task role-এ ECR permission যোগ করা
- B. `latest` tag দিয়ে image আবার push করা
- C. Task-এর memory বাড়ানো
- D. Amazon ECR ও Amazon S3-এর জন্য VPC endpoint তৈরি করা

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Timeout network-এর দিকে ইঙ্গিত করে। ECR-এর জন্য তার interface endpoint লাগে, আর image layer-এর জন্য একটি S3 gateway endpoint। Permission না থাকলে access error আসত, আর তার দায়িত্ব execution role-এর। Timeout-এর সঙ্গে tag ও memory-র সম্পর্ক নেই।

</details>

## Question 4

**Domain:** Testing and Deployment
**Topic:** Stack failures

একটি CloudFormation stack update ব্যর্থ হয়। Event-এ কয়েকটি resource-এ `Resource creation cancelled` দেখা যায়, আর stack `UPDATE_ROLLBACK_COMPLETE`-এ ফেরে।

Developer কীভাবে কারণটি খুঁজে পাবেন?

- A. Stack-এ drift detection চালানো
- B. ব্যর্থ status-এর প্রথম event খুঁজে তার status reason পড়া
- C. তালিকার সবচেয়ে নতুন event পড়া
- D. Stack মুছে আবার তৈরি করা

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** বাতিল হওয়া resource-গুলো থেমেছে শুধু অন্য একটি আগে ব্যর্থ হয়েছে বলে। ওই প্রথম ব্যর্থ event-এ কারণ থাকে। Drift detection হাতে করা পরিবর্তন খুঁজে পায়, ব্যর্থ update নয়। সবচেয়ে নতুন event শুধু rollback শেষ হওয়ার কথা জানায়। Stack মুছলে ডেটা নষ্ট হতে পারে, আর কিছুই ব্যাখ্যা হয় না।

</details>

## Question 5

**Domain:** Troubleshooting and Optimization
**Topic:** Lambda without logs

একটি application-এর user-রা error পান। পেছনের Lambda function ব্যর্থ request-গুলোর জন্য তার log-এ কিছুই লেখে না, কিন্তু সফলগুলো স্বাভাবিকভাবে log করে।

কোন দুটি কারণ মেলে? (Select TWO.)

- A. Function throttled, কারণ তার reserved concurrency শেষ
- B. Function-এর role-এর log লেখার permission নেই
- C. API Gateway ব্যর্থ request-গুলো authoriser-এ ফিরিয়ে দেয়
- D. Function-এর timeout খুব ছোট
- E. Function তার handler-এ একটি exception দেয়

<details>
<summary>Answer</summary>

**Answer:** A, C

**Explanation:** দুটি ক্ষেত্রেই function-এর code চলেই না, তাই log করার কিছু নেই। Log permission না থাকলে সফল request-গুলোও থাকত না। Timeout ও exception দুটিই log-এ entry রাখে।

</details>
