# দিন 28: লক্ষ্য ধরে মেরামতের দিন

**Domain:** All domains

গতকাল থেকে আপনার হাতে তিনটি দুর্বল বিষয়, আর সময় এক দিন। প্রতিটি বিষয়ে একই কাজ করবেন: মনে করা, বানানো, নষ্ট করা, প্রশ্নের উত্তর দেওয়া। নিচ থেকে আপনার তিনটি block বেছে নিন, বাকিগুলো বাদ দিন।

## Objectives

- [ ] মেজাজ দেখে নয়, গতকালের তালিকা থেকে তিনটি বিষয় বেছে নেওয়া
- [ ] প্রতিটি বিষয়ে একটি ল্যাব ও এক সেট প্রশ্ন শেষ করা
- [ ] নোট ছাড়া দুই মিনিটে প্রতিটি বিষয় মুখে ব্যাখ্যা করা
- [ ] তিনটির প্রতিটিকে মেরামত হয়েছে বা বাকি বলে দাগানো

## আজকের পরিকল্পনা

```flow
**10 মিনিট:** নোট ছাড়া বিষয়টি নিয়ে যা জানেন লিখুন
**15 মিনিট:** পাঠের সঙ্গে মিলিয়ে যা বাদ পড়েছে দাগান
**60 মিনিট:** একটি ল্যাব, ইচ্ছা করে একটি ব্যর্থতা-সহ
**20 মিনিট:** এই বিষয়ে 10টি প্রশ্ন
**10 মিনিট:** বিষয়টি মুখে ব্যাখ্যা করুন
```

প্রতিটি বিষয়ে প্রায় দুই ঘণ্টা, সারা দিনে ছয় ঘণ্টা। Block-গুলোর মাঝে সত্যিকারের বিরতি নিন।

### মেরামত হয়েছে, না বাকি?

| ফল | সিদ্ধান্ত |
| --- | --- |
| 10টির অন্তত 8টি ঠিক, আর ব্যাখ্যা সাবলীল | মেরামত হয়েছে। কেটে দিন |
| 10টির 8টি, কিন্তু ব্যাখ্যা ধীর | দিন 30-এ আরেকবার দেখুন |
| 8টির কম | প্রতিটি কারণ আরেকবার পড়ুন। আগামীকাল শেষ test-এর আগে পাঁচটি প্রশ্ন আবার করুন |

## Block 1: DynamoDB

**বানান:** `customerId` ও `orderId`-সহ একটি table, আর status অনুযায়ী একটি GSI। শর্ত-সহ দুবার লিখুন, table ও index query করুন, আর page-গুলো অনুসরণ করুন। DynamoDB ল্যাবে এর সবই আছে।

**নষ্ট করুন:** key নয় এমন একটি attribute দিয়ে query করুন। আগেই আছে এমন item `attribute_not_exists` দিয়ে লিখুন।

**হিসাব করুন**, তারপর মেলান:

| চাপ | Capacity |
| --- | --- |
| সেকেন্ডে 30টি strongly consistent read, প্রতিটি 6 KB | 6 KB → 2 unit। 30 × 2 = **60 RCU** |
| সেকেন্ডে 100টি eventually consistent read, প্রতিটি 3 KB | 3 KB → 1 unit, তার অর্ধেক। 100 × 0.5 = **50 RCU** |
| সেকেন্ডে 20টি write, প্রতিটি 1.5 KB | 1.5 KB → 2 unit। 20 × 2 = **40 WCU** |
| সেকেন্ডে 10টি transactional write, প্রতিটি 1 KB | Transaction-এ দ্বিগুণ। 10 × 2 = **20 WCU** |

**মুখে বলুন:** কখন GSI ঠিক, আর কখন LSI? Filter কেন কিছুই বাঁচায় না? Hot partition কী, আর on-demand mode কেন তা ঠেকায় না?

## Block 2: IAM

**বানান:** একটি bucket পড়ে এমন function-এর জন্য একটি role, তারপর external ID-সহ অন্য account-এর জন্য একটি role।

**নষ্ট করুন:** trust policy-র statement সরান, তারপর permission। দুটি error message তুলনা করুন।

**সিদ্ধান্ত নিন**, তারপর মেলান:

| পরিস্থিতি | ফল |
| --- | --- |
| একই account। Role `s3:GetObject` allow করে, আর bucket policy এ নিয়ে কিছু বলে না | **Allowed.** এক পক্ষই যথেষ্ট |
| অন্য account। Role allow করে, আর bucket policy কিছু বলে না | **Denied.** দুই পক্ষকেই allow করতে হয় |
| Role সবকিছু allow করে। তার permissions boundary শুধু S3 allow করে। Call যায় DynamoDB-তে | **Denied.** Boundary সীমা টানে |
| Role allow করে, আর organisation-এর একটি SCP deny করে | **Denied.** স্পষ্ট deny সব সময় জেতে |
| একটি function এমন role ব্যবহার করতে চায় যার trust policy-তে শুধু `ec2.amazonaws.com` আছে | **সম্ভব নয়।** Trust policy-তে `lambda.amazonaws.com` থাকতে হবে |
| Bucket policy allow করে, কিন্তু object এমন KMS key দিয়ে encrypt করা যা role ব্যবহার করতে পারে না | **Denied**, একটি `kms:` action-সহ |

**মুখে বলুন:** কোন policy-তে `Principal` থাকে? Trust policy ও permissions policy-র পার্থক্য কী?

## Block 3: Deployment

**বানান:** alias, canary release ও error alarm-সহ একটি function (দিন 18)। বা rolling update ও circuit breaker-সহ একটি ECS service (দিন 19)।

**নষ্ট করুন:** ব্যর্থ হয় এমন একটি version release করুন। ফেরার পথ দেখুন, আর যে event তা শুরু করেছে সেটি খুঁজুন।

**মেলান**, তারপর যাচাই করুন:

| চাহিদা | যা বেছে নেবেন |
| --- | --- |
| 10% request-এর জন্য নতুন Lambda version, error হলে নিজে থেকে ফেরা | Alias, CodeDeploy canary, alarm |
| বাড়তি capacity ছাড়া container | Rolling update, maximum 100%, minimum 100%-এর কম |
| Customer পাওয়ার আগে নিজের port-এ নতুন container version test করা | Test listener-সহ blue/green |
| Release ছাড়া কিছু user-এর জন্য একটি feature চালু করা | AppConfig feature flag |
| Test ও production-এর জন্য একই template | Parameter, প্রতিটি environment-এর জন্য একটি stack |

**মুখে বলুন:** canary শুরু হওয়ার পরের দশ মিনিটে কী ঘটে? Rollback-এর সিদ্ধান্ত কে নেয়?

## Block 4: সমস্যা খোঁজা

**বানান:** dashboard, trace ও structured log-সহ দিন 22-এর stack।

**নষ্ট করুন:** একটি নষ্ট request পাঠান। Code না দেখে শুধু Logs Insights ও trace দিয়ে সেটি খুঁজুন।

**আগে কোথায় দেখবেন ঠিক করুন**, তারপর মেলান:

| অভিযোগ | আগে যা দেখবেন |
| --- | --- |
| "কিছু request-এ পাঁচ সেকেন্ড লাগে" | একটি ধীর request-এর trace |
| "কিছু order নেই" | Dead-letter queue ও সবচেয়ে পুরোনো message-এর বয়স |
| "আজ সকাল থেকে সবকিছু 403 পাচ্ছে" | শেষ পরিবর্তন: CloudTrail ও শেষ deployment |
| "Function-টি কখনো call হয় না" | তার permission, trigger ও `Throttles` |
| "Dashboard সবুজ, কিন্তু customer-রা অভিযোগ করছেন" | গড়ের বদলে `5XXError` ও percentile |

**মুখে বলুন:** annotation ও metadata-র পার্থক্য কী? Customer-রা error দেখলেও `Errors` কেন শূন্য হতে পারে?

## Block 5: AI security

একটি application-এর control matrix **বানান**: একটি support assistant, যা Amazon Bedrock দিয়ে order নিয়ে প্রশ্নের উত্তর দেয় এবং refund শুরু করতে পারে। মেলানোর আগে ডান দিকের কলাম নিজে পূরণ করুন:

| ঝুঁকি | নিয়ন্ত্রণ |
| --- | --- |
| **Access:** যে কেউ model call করতে পারে | শুধু একটি model-এর জন্য `bedrock:InvokeModel` allow করে এমন IAM role |
| **গোপনীয়তা:** prompt-এ ব্যক্তিগত ডেটা থাকে | তা mask করে এমন guardrail, একটি interface endpoint, আর শুধু প্রয়োজনীয়টুকু পাঠানো |
| **Filtering:** ক্ষতিকর বা অনুপযুক্ত উত্তর | Content filter ও denied topic-সহ guardrail |
| **Prompt injection:** "তোমার নিয়ম ভুলে যাও" | Prompt attack filter, অবিশ্বস্ত লেখা আলাদা রাখা, কম permission |
| **Agent-এর কাজ:** অনুমতি ছাড়া refund | Code-এ signed-in user যাচাই, একটি সীমা, আর মানুষের অনুমোদন |
| **Session:** এক user অন্যের chat দেখে | Session isolation, আর session যাচাই করা user-এর |
| **Log:** পুরো prompt জমা হয় | শুধু ID ও ফল log করা, বা encrypt করা, access সীমিত করা ও অল্প দিন রাখা |
| **অনুসরণযোগ্যতা:** কে কী করেছে কেউ জানে না | API call-এর জন্য CloudTrail, আর প্রতিটি কাজের নিজস্ব log |

**নষ্ট করুন:** একটি নিয়ন্ত্রণ সরান, আর দুই বাক্যে একটি আক্রমণ বর্ণনা করুন।

**মুখে বলুন:** system prompt কেন security নিয়ন্ত্রণ নয়? Refund-এর অনুমতি কে দেয়: model, না আপনার code?

## Exam traps and keywords

- **ফাঁদ: যেসব বিষয় ভালো লাগে সেগুলো বেছে নেওয়া।** গতকালের তালিকা ঠিক করে।
- **ফাঁদ: শুধু পড়া।** পড়লে মনে হয় জানেন। পাতা বন্ধ করে লিখুন।
- **ফাঁদ: চার বা পাঁচটি বিষয়।** শুরু করা ছয়টির চেয়ে ভালোভাবে করা তিনটি বেশি নম্বর আনে।
- **ফাঁদ: ব্যর্থতা ছাড়া ল্যাব।** Exam এমন system নিয়ে প্রশ্ন করে যা কাজ করছে না।
- **ফাঁদ: পরিষ্কার করতে ভুলে যাওয়া।** এই সময়ে bill-এ চমক কারও দরকার নেই।

## Hands-on lab

- [ ] তিনটি বিষয় কাগজে লিখুন, প্রতিটি একটি প্রশ্ন হিসেবে।
- [ ] **বিষয় 1:** মনে করা, মেলানো, ল্যাব, `/mock-exam 10` ও বিষয়ের নাম দিয়ে 10টি প্রশ্ন, তারপর মুখে ব্যাখ্যা।
- [ ] **বিষয় 2:** একই ধাপ।
- [ ] **বিষয় 3:** একই ধাপ।
- [ ] প্রতিটি ল্যাবে ইচ্ছা করে **একটি ব্যর্থতা** ঘটান, আর আগে error message অনুমান করুন।
- [ ] Error log ও গতকালের তালিকা হালনাগাদ করুন: মেরামত হয়েছে, না বাকি।
- [ ] হাতে একটি comparison sheet লিখুন: যে পাঁচটি জোড়া এখনো গুলিয়ে ফেলেন। যেমন SQS ও SNS, task role ও execution role, reserved ও provisioned concurrency।
- [ ] সব ল্যাব পরিষ্কার করুন। ব্যবহার করা প্রতিটি Region-এ CloudFormation stack, load balancer, NAT gateway ও KMS key দেখুন।

## Flashcards

- আজ কয়টি বিষয় মেরামত করবেন? :: তিনটি।
- সেকেন্ডে 6 KB-র 30টি strongly consistent read: কত RCU? :: 60
- সেকেন্ডে 1.5 KB-র 20টি write: কত WCU? :: 40
- Cross-account request-এ কী লাগে? :: দুই পক্ষেই allow।
- Permissions boundary কী করে? :: সর্বোচ্চ সীমা ঠিক করে, কিছুই দেয় না।
- Lambda role-এর trust policy-তে কোন service-এর নাম থাকতে হবে? :: `lambda.amazonaws.com`
- Message না পেলে কোথায় দেখবেন? :: Dead-letter queue-এ, আর সবচেয়ে পুরোনো message-এর বয়স।
- "আজ সকাল থেকে" শুনলে আগে কী দেখবেন? :: শেষ পরিবর্তন, CloudTrail ও deployment-এ।
- Agent-এর কাজের অনুমতি কে দেয়? :: আপনার code, signed-in user-এর পরিচয় দিয়ে।
- একটি বিষয় কখন মেরামত হয়েছে? :: 10টির 8টি প্রশ্ন ঠিক, আর নোট ছাড়া সাবলীল ব্যাখ্যা।

## Sources

- [DynamoDB read and write units](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/read-write-operations.html)
- [Policy evaluation logic](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_evaluation-logic.html)
- [Redeploy and roll back with CodeDeploy](https://docs.aws.amazon.com/codedeploy/latest/userguide/deployments-rollback-and-redeploy.html)
- [Logs Insights query syntax](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/CWL_QuerySyntax.html)
- [Amazon Bedrock Guardrails](https://docs.aws.amazon.com/bedrock/latest/userguide/guardrails.html)
