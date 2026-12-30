# দিন 30: হালকা review ও প্রস্তুতির সিদ্ধান্ত

**Domain:** All domains

আজ নতুন কিছু শিখবেন না। যা জানেন একবার দেখবেন, ব্যবহারিক বিষয়গুলো যাচাই করবেন, আর বিশ্রাম নেবেন। আরেকটি অধ্যায়ের চেয়ে সতেজ মাথা বেশি নম্বর আনে।

## Objectives

- [ ] সর্বোচ্চ দুই ঘণ্টায় সবচেয়ে জরুরি তথ্য ঝালিয়ে নেওয়া
- [ ] প্রস্তুত থাকার পাঁচটি লক্ষণ নিশ্চিত করা
- [ ] Appointment, ID ও জায়গা বা computer যাচাই করা
- [ ] Exam-এর অন্তত ছয় ঘণ্টা আগে ভারী পড়া থামানো

## আজকের পরিকল্পনা

```flow
**এক ঘণ্টা:** নিচের recall sheet, মুখে ও নোট ছাড়া
**30 মিনিট:** error log-এর বাকি বিষয়
**30 মিনিট:** ব্যবহারিক checklist
**Exam-এর ছয় ঘণ্টা আগে থেকে:** আর ভারী পড়া নয়
**আগের রাত:** ঘুম
```

## আপনি কি প্রস্তুত?

**পাঁচটিই** সত্য হলে exam দিন:

- [ ] সময় মেপে দেওয়া দুটি practice test-এ অন্তত 80% পেয়েছি।
- [ ] Error log-এর প্রতিটি বিষয় ব্যাখ্যা করতে পারি।
- [ ] Tutorial ছাড়া Lambda, API Gateway ও DynamoDB দিয়ে ছোট একটি application বানাতে ও deploy করতে পারি।
- [ ] IAM, Lambda, API Gateway, DynamoDB, SQS, S3, ECS ও CI/CD-তে error খুঁজে পাই।
- [ ] DVA-C02-এর উপকরণে ভরসা না করে AI development ও AI security নিয়ে DVA-C03-এর প্রশ্নের উত্তর দিতে পারি।

একটি বাদ আছে? তাহলে appointment 24 ঘণ্টার বেশি দূরে থাকলে তারিখ পেছানোই সস্তা।

## Recall sheet

ডান কলাম ঢেকে রাখুন। যা জানেন, ছেড়ে দিন। যেখানে থেমে যান, একবার পড়ুন।

### সীমা

| কী | মান |
| --- | --- |
| Lambda timeout | সর্বোচ্চ 30 মিনিট (1,800 s)। পুরোনো উপকরণে 15 লেখা |
| Lambda memory | 128 MB থেকে 10,240 MB। 1,769 MB মানে একটি vCPU |
| Lambda concurrency | প্রতি account ও Region-এ 1,000, বাড়ানো যায় |
| Lambda payload | Synchronous 6 MB, asynchronous 1 MB |
| API Gateway timeout | REST API-তে default 29 সেকেন্ড। HTTP API-তে 30 সেকেন্ড |
| API Gateway payload | 10 MB |
| DynamoDB item | 400 KB |
| DynamoDB query-র এক page | 1 MB |
| DynamoDB partition | সেকেন্ডে 3,000 read unit ও 1,000 write unit |
| SQS retention | Default 4 দিন, সর্বোচ্চ 14 |
| SQS visibility timeout | Default 30 সেকেন্ড, সর্বোচ্চ 12 ঘণ্টা |

> সীমা বদলায়। Exam-এর জন্য বুঝুন সেগুলো কী ঘটায়: API Gateway-র জন্য বেশি লম্বা কাজ asynchronous চলে, আর বড় ফাইল presigned URL দিয়ে S3-তে যায়।

### সাধারণ error

| Error | সাধারণ কারণ |
| --- | --- |
| `AccessDenied` | কোনো allow নেই, বা স্পষ্ট deny আছে। Message প্রায়ই policy-র ধরন বলে |
| `ExpiredToken` | অস্থায়ী credential-এর মেয়াদ শেষ |
| `ThrottlingException`, 429 | অতিরিক্ত call। Jitter-সহ backoff |
| `ProvisionedThroughputExceededException` | Capacity কম, বা hot partition |
| `ConditionalCheckFailedException` | শর্তটি মিথ্যা ছিল। শুধু আবার চেষ্টা করবেন না |
| API Gateway থেকে 502 | Function crash করেছে, বা উত্তরের format ভুল |
| API Gateway থেকে 504 | Integration বেশি ধীর ছিল |
| `CannotPullContainerError` | Execution role, ECR-এ network পথ, বা image-এর ভুল নাম |

### IAM

```flow
কোথাও **স্পষ্ট deny** আছে? তাহলে denied
**সীমাগুলো** কি allow করে: SCP, boundary, session policy? না হলে denied
**একই account:** সাধারণত একটি allow যথেষ্ট, identity বা resource policy-তে
**অন্য account:** দুই পক্ষকেই allow করতে হবে
কিছুই allow করে না? Denied
```

- **Trust policy:** role কে নিতে পারে। **Permissions policy:** role কী করতে পারে।
- একই account-এ দুটি ব্যতিক্রম: role-এর trust policy ও KMS key policy-কে সব সময় সম্মতি দিতে হয়।

### DynamoDB

| Operation | মনে রাখুন |
| --- | --- |
| `GetItem` | একটি item, পুরো key |
| `Query` | একটি partition key, sort key ঐচ্ছিক |
| `Scan` | সবকিছু পড়ে। Filter capacity বাঁচায় না |
| `PutItem` | পুরো item বদলে দেয়। `attribute_not_exists` থাকলে শুধু নতুন |
| `UpdateItem` | আলাদা attribute বদলায়, item না থাকলে তৈরি করে |
| `BatchWriteItem` | সর্বোচ্চ 25টি, atomic নয়। `UnprocessedItems` আবার পাঠান |
| `TransactWriteItems` | সর্বোচ্চ 100টি, সব বা কিছুই না, দ্বিগুণ capacity |

এক RCU মানে সেকেন্ডে 4 KB-র একটি strongly consistent read, বা দুটি eventually consistent। এক WCU মানে 1 KB-র একটি write।

### Lambda

- **Synchronous:** caller error পায়, আর তাকেই retry করতে হয়।
- **Asynchronous:** আরও দুবার চেষ্টা, তারপর একটি destination বা dead-letter queue।
- **SQS:** visibility timeout-এর পরে message ফিরে আসে। আলাদা ব্যর্থতা `batchItemFailures` দিয়ে জানান।
- **Stream:** batch সফল না হওয়া বা মেয়াদ শেষ না হওয়া পর্যন্ত shard অপেক্ষা করে।
- Handler-এর **বাইরের** code প্রতিটি environment-এ একবার চলে। Connection সেখানেই থাকবে।
- Reserved concurrency সীমা ও নিশ্চয়তা দেয়। Provisioned concurrency cold start ঠেকায়।

### Deployment

| শব্দ | কৌশল |
| --- | --- |
| "Small share first, then everything" | Canary |
| "Equal steps" | Linear |
| "Second environment, fast way back" | Blue/green |
| "No additional capacity" | Rolling |
| "Fastest, downtime is acceptable" | All at once |
| "Turn a feature on without a release" | AppConfig feature flag |

### AI ও AI security

- **Bedrock:** `InvokeModel`-এ `bedrock:InvokeModel` লাগে। `Converse`-এ সব model-এর জন্য এক format, আর একই permission লাগে।
- **Guardrail** input ও output filter করে। এগুলো IAM-এর বদলি নয়।
- **Agent:** সংকীর্ণ role, code-এ যাচাই, বিপজ্জনক কাজে মানুষের অনুমোদন, আলাদা session।
- **Prompt injection:** বাইরের লেখাকে ডেটা হিসেবে ধরুন। System prompt কোনো security নিয়ন্ত্রণ নয়।
- **AI-এর লেখা code:** আপনি review করেন, requirement ধরে test করেন, আর permission, secret ও dependency যাচাই করেন।

## ব্যবহারিক checklist

### দুই ক্ষেত্রেই

- [ ] Confirmation email-এ তারিখ, সময় ও **time zone** দেখুন।
- [ ] ID-র নামের প্রথম ও শেষ অংশ আর জন্মতারিখ AWS Certification account-এর সঙ্গে মেলান। একই হতে হবে।
- [ ] **আসল**, মেয়াদ থাকা ID হাতের কাছে রাখুন, নাম English অক্ষরে। ছবি, কপি বা কাগজের ID চলে না।
- [ ] ESL +30 চেয়ে থাকলে appointment-এ কি তা দেখা যাচ্ছে? তাহলে exam 160 মিনিটের হওয়ার কথা।

### Test centre-এ

- [ ] **দুটি** ID নিন, অন্তত একটি primary ID। AWS-এর page-এ তালিকা দেখুন।
- [ ] পথ ঠিক করুন। 15 থেকে 30 মিনিট আগে পৌঁছান।
- [ ] মাঝখানে বিরতি নেওয়া যায়, কিন্তু ঘড়ি চলতে থাকে।

### Online-এ

- [ ] Exam-এর একই computer ও একই network-এ **system test** চালান।
- [ ] পারলে নিজের computer ব্যবহার করুন। Company-র laptop প্রায়ই exam-এর software আটকায়।
- [ ] Desk ও ঘর খালি করুন। বাড়ির অন্যদের জানান।
- [ ] সর্বোচ্চ 30 মিনিট আগে check-in শুরু করুন। 15 মিনিটের বেশি দেরি হলে exam ও fee দুটিই যায়।
- [ ] **কোনো বিরতি নেই।** পুরো সময় camera-র সামনে থাকতে হবে।

## Exam traps and keywords

- **ফাঁদ: তাড়াহুড়া করে আরেকটি service শেখা।** যা জানেন, তা গুলিয়ে যায়।
- **ফাঁদ: আজ একটি পূর্ণ test।** খারাপ ফল আত্মবিশ্বাস কমায়, জ্ঞান বাড়ায় না।
- **ফাঁদ: পুরোনো সংখ্যায় আটকে থাকা।** DVA-C02-এর উপকরণ ও documentation আলাদা হলে documentation-ই ঠিক।
- **ফাঁদ: ID ও computer শেষ ঘণ্টার জন্য রাখা।** হারানো appointment-এর বেশির ভাগই আগের দিন এড়ানো যেত।

## Hands-on lab

আজ নতুন কোনো ল্যাব নেই। শুধু এটুকু:

- [ ] মুখে বলুন ছোট একটি order API কীভাবে বানাবেন: service, role, error সামলানো, deployment। পাঁচ মিনিট, নোট ছাড়া।
- [ ] Error log-এর বাকি বিষয়গুলো দেখুন।
- [ ] ঐচ্ছিক: ছন্দে আসতে `/mock-exam 10` দিয়ে দশটি সহজ প্রশ্ন।
- [ ] ব্যবহারিক checklist শেষ করুন।
- [ ] AWS account দেখুন: অনুশীলনের সব stack কি মোছা, আর budget alarm কি শান্ত?
- [ ] Exam-এর ছয় ঘণ্টা আগে: সব বন্ধ করুন। খান, হাঁটুন, ঘুমান।

### Exam-এর পরে

- ফল আসে **পাঁচ কর্মদিবসের** মধ্যে, AWS Certification account-এর Exam History-তে।
- **পাস করেছেন?** অভিনন্দন। Certification **তিন বছর** বৈধ।
- **পাস হয়নি?** Report আপনার দুর্বল domain দেখায়। যেসব বিষয় মনে আছে সেদিনই লিখে রাখুন, কিন্তু কোনো প্রশ্ন কাউকে জানাবেন না। 14 দিন পরে আবার চেষ্টা করতে পারেন, আর দিন 27 থেকে 29 আপনার পরিকল্পনা।

## Flashcards

- ভারী পড়া কখন থামাবেন? :: Exam-এর অন্তত ছয় ঘণ্টা আগে।
- Lambda timeout সর্বোচ্চ কত? :: 30 মিনিট, মানে 1,800 সেকেন্ড।
- IAM-এ সব সময় কী জেতে? :: স্পষ্ট deny।
- Cross-account request-এ কী লাগে? :: দুই পক্ষেই allow।
- `TransactWriteItems`-এর খরচ কত? :: দ্বিগুণ write capacity।
- Asynchronous event Lambda কতবার retry করে? :: আরও দুবার।
- API Gateway-র 504 মানে কী? :: Integration সময়মতো উত্তর দেয়নি।
- Test centre-এ কোন ID লাগে? :: দুটি, অন্তত একটি primary ID।
- Online exam-এ কি বিরতি আছে? :: না।
- ফল কখন আসে? :: পাঁচ কর্মদিবসের মধ্যে।
- Certification কত দিন বৈধ? :: তিন বছর।

## Sources

- [AWS Certification: before testing](https://aws.amazon.com/certification/policies/before-testing/)
- [AWS Certification: during testing](https://aws.amazon.com/certification/policies/during-testing/)
- [AWS Certification: after testing](https://aws.amazon.com/certification/policies/after-testing/)
- [Lambda quotas](https://docs.aws.amazon.com/lambda/latest/dg/gettingstarted-limits.html)
- [API Gateway quotas](https://docs.aws.amazon.com/apigateway/latest/developerguide/limits.html)
- [DynamoDB quotas](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/ServiceQuotas.html)
- [Policy evaluation logic](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_evaluation-logic.html)
