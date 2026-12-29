# দিন 14: দ্বিতীয় সপ্তাহের security পুনরালোচনা

**Domain:** Security (26%)

আজ কোনো নতুন service নেই। 50টি প্রশ্ন দিয়ে দুর্বল জায়গা খুঁজবেন, নোট ছাড়া একটি ল্যাব আবার বানাবেন, আর শেষে এক পাতার একটি sheet লিখবেন যা এই সপ্তাহের নিয়ন্ত্রণগুলো আলাদা করে দেখায়।

## Objectives

- [ ] 50টি security প্রশ্ন শেষ করা এবং অন্তত 70% স্কোর করা
- [ ] প্রতিটি ভুল কেন ভুল ছিল, তা লেখা
- [ ] মনে থেকে একটি security ল্যাব আবার বানানো
- [ ] এক পাতায় পাঁচ ধরনের access control ব্যাখ্যা করা
- [ ] এক মিনিটের কম সময়ে least-privilege উত্তরটি খুঁজে পাওয়া

## আজকের পরিকল্পনা

```flow
একবারে, নোট ছাড়া **50টি প্রশ্ন**
বিষয় ও কারণ অনুযায়ী **প্রতিটি ভুল সাজান**
নিচের recall sheet দিয়ে সবচেয়ে দুর্বল দুটি বিষয় **আবার পড়ুন**
মনে থেকে একটি ল্যাব **আবার বানান**
Comparison sheet হাতে **লিখুন**, তারপর মিলিয়ে দেখুন
```

### ভুলগুলো সাজান

বিষয়ের চেয়ে কারণ বেশি গুরুত্বপূর্ণ, কারণ সেটিই বলে এরপর কী করবেন।

| কারণ | উদাহরণ | যা করবেন |
| --- | --- | --- |
| তথ্যটি জানতেন না | KMS key মোছার আগে অপেক্ষার সময় | একটি flashcard বানান |
| দুটি service গুলিয়ে ফেলেছেন | User pool ও identity pool | পাশাপাশি প্রতিটির জন্য একটি করে বাক্য লিখুন |
| একটি শব্দ চোখ এড়িয়েছে | LEAST effort, MOST secure, cross-account | Option পড়ার আগে মূল শব্দগুলো দাগান |
| দুটি উত্তর ঠিক মনে হয়েছে | দুটিই কাজ করে, একটি বেশি access দেয় | অন্যটি কোন চাহিদা পূরণ করে না, তা বলুন |

## এক পাতার comparison sheet

| | Policy-সহ IAM role | Resource-based policy | KMS key policy | Security group | AWS WAF |
| --- | --- | --- | --- | --- | --- |
| যার সঙ্গে যুক্ত | একটি identity: function, task, user | একটি resource: bucket, queue, function, secret | একটি KMS key | একটি network interface | CloudFront, API Gateway REST API, load balancer |
| যে প্রশ্নের উত্তর দেয় | **এই caller** কী করতে পারে? | **এই resource** কে ব্যবহার করতে পারে? | **এই key** কে ব্যবহার করতে পারে? | কোন **network traffic** ঢুকতে বা বেরোতে পারে? | এই **web request** কি ক্ষতিকর মনে হয়? |
| `Principal` আছে | না, trust policy ছাড়া | হ্যাঁ | হ্যাঁ | না | না |
| Deny করতে পারে? | হ্যাঁ | হ্যাঁ | হ্যাঁ | না, শুধু allow | হ্যাঁ, এটি block বা count করে |
| Cross-account | দুই পক্ষকেই allow করতে হয় | অন্য account-এর নাম দেয় | অন্য account-এর নাম দেয়, আর সেই account-এ IAM policy-ও লাগে | না | না |
| ব্যর্থ হলে দেখা যায় | `AccessDenied` | `AccessDenied` | একটি `kms:` action-সহ `AccessDenied` | Timeout | 403 |

### AWS যেভাবে সিদ্ধান্ত নেয়

```flow
কোথাও কি স্পষ্ট **Deny** আছে?
হ্যাঁ: denied | না: পরের ধাপে যান
বাইরের সীমাগুলো (**SCP**, **permissions boundary**, **session policy**) কি অনুমতি দেয়?
না: denied | হ্যাঁ: পরের ধাপে যান
কোনো **identity-based** বা **resource-based** policy কি অনুমতি দেয়?
হ্যাঁ: allowed | না: default-এ denied
```

একই account-এ সাধারণত দুটির একটি policy-ই যথেষ্ট। Account ভিন্ন হলে **দুটিকেই** allow করতে হয়। KMS key-র ক্ষেত্রে সব সময়ই তার key policy লাগে।

## সংক্ষেপে দ্বিতীয় সপ্তাহ

### পরিচয়

| যা দরকার | যা বেছে নেবেন |
| --- | --- |
| User-দের sign up ও sign in | Cognito **user pool**, যা token দেয় |
| App-এর user-দের temporary AWS credentials দেওয়া | Cognito **identity pool** |
| User pool-এর token দিয়ে API সুরক্ষিত করা | Cognito authoriser (REST API) বা JWT authoriser |
| নিজের logic দিয়ে access যাচাই | Lambda authoriser |
| অন্য account-এ কাজ করা | `sts:AssumeRole`, তৃতীয় পক্ষের জন্য external ID-সহ |

### ডেটা

| যা দরকার | যা বেছে নেবেন |
| --- | --- |
| Key নিয়ন্ত্রণ, audit বা share করা | Customer managed key |
| বড় ফাইল encrypt করা | `GenerateDataKey` ও envelope encryption |
| Password rotate করা | Secrets Manager |
| সাধারণ setting রাখা | Parameter Store |
| অল্প সময়ের জন্য একটি ফাইল দেওয়া | S3 presigned URL |
| CDN দিয়ে অনেক ফাইল দেওয়া | CloudFront signed cookies |

### Network ও AI

| যা দরকার | যা বেছে নেবেন |
| --- | --- |
| S3 বা DynamoDB-তে private পথে পৌঁছানো | Gateway endpoint |
| অন্য AWS service-এ private পথে পৌঁছানো | Interface endpoint |
| Private subnet থেকে internet-এ পৌঁছানো | NAT gateway |
| Model দেখার আগে ব্যক্তিগত ডেটা mask করা | Bedrock guardrail |
| Agent-এর স্পর্শকাতর কাজ থামানো | Model-এর বাইরে মানুষের অনুমোদন |

## Exam traps and keywords

ডান দিকের কলাম ঢেকে নিজেকে যাচাই করুন।

| প্রশ্নে যা দেখবেন | যা ভাববেন |
| --- | --- |
| "Presigned URL stops working early" | যে credentials দিয়ে sign করা, তার মেয়াদ শেষ |
| "`GetObject` denied, but the S3 policy is right" | `kms:Decrypt` |
| "403 from API Gateway" | Authoriser, WAF, resource policy বা API key |
| "401 from API Gateway" | Token নেই বা সঠিক নয় |
| "Role can't be assumed" | Trust policy |
| "Role can create roles, but only limited ones" | Permissions boundary |
| "Third party needs access to your account" | External ID-সহ role |
| "Who deleted it?" | CloudTrail |
| "Function times out after joining the VPC" | Route বা endpoint নেই |

- **ফাঁদ: বেশি access দেয় এমন option-ও কাজ করে।** সাধারণত করে। তবু প্রশ্নে least privilege চাইলে সেটি ভুল উত্তর।
- **ফাঁদ: AWS-এ চলা application-এর জন্য access key।** সবসময় role ব্যবহার করুন।
- **ফাঁদ: permissions boundary access দেয়।** এটি শুধু সীমা টানে।
- **ফাঁদ: authorisation-এর জন্য ID token।** ID token বলে user কে। যে API scope যাচাই করে, সেখানে access token পাঠান।

## Hands-on lab

**একটি** ল্যাব বেছে নিন, নোট বন্ধ করুন, আর 60 মিনিটের timer দিন।

- [ ] Option 1: একটি Lambda function, যা আপনার নিজের KMS key দিয়ে encrypt করা একটি secret পড়ে (দিন 10)।
- [ ] Option 2: Cognito user pool ও একটি সুরক্ষিত route-সহ একটি API (দিন 9)।
- [ ] Option 3: External ID-সহ অন্য account-এর জন্য একটি role, আর একটি permissions boundary (দিন 8)।
- [ ] প্রতিটি ধাপের আগে বলুন কোন policy লাগবে, আর কোন পক্ষে।
- [ ] দুবার নষ্ট করুন: একটি IAM permission সরান, তারপর trust বা key policy-র একটি statement। আগে প্রতিটি error message অনুমান করুন।
- [ ] নোটের সঙ্গে মিলিয়ে দেখুন। যে যে ধাপ খুঁজে দেখতে হয়েছে, লিখে রাখুন।
- [ ] সবকিছু পরিষ্কার করুন, key-র scheduled deletion-সহ।

### শেষ করুন

- [ ] Claude Code-এ `/mock-exam 50 security` চালান, আর প্রতিটি ভুল আপনার error log-এ যোগ করুন।
- [ ] না দেখে comparison sheet হাতে লিখুন। তারপর ওপরেরটির সঙ্গে মিলিয়ে দেখুন।
- [ ] 70%-এর কম? দিন 15-এর আগে, আগামীকাল সবচেয়ে দুর্বল দুটি বিষয় আবার করুন।

## Flashcards

- একটি policy allow আর অন্যটি deny করলে কোনটি জেতে? :: স্পষ্ট deny।
- Trust policy কী বলে? :: কে role-টি assume করতে পারে।
- Cross-account request-এ কী লাগে? :: দুই পক্ষেই allow।
- Permissions boundary কী করে? :: সর্বোচ্চ সীমা ঠিক করে। কখনো access দেয় না।
- কোন Cognito pool AWS credentials দেয়? :: Identity pool।
- Scope যাচাই করে এমন API-তে কোন token পাঠাবেন? :: Access token।
- কোন ধরনের key অন্য account-এর সঙ্গে share করা যায়? :: Customer managed key।
- Presigned URL কেন আগেই মেয়াদ হারাতে পারে? :: যে temporary credentials দিয়ে sign করা, তার মেয়াদ শেষ হয়েছে।
- Security group কি traffic deny করতে পারে? :: না। Network ACL পারে।
- AWS WAF কী পরীক্ষা করে? :: Web request, যেমন তার address, header, path ও body।
- কে AWS API call করেছে, কোন log দেখায়? :: CloudTrail।
- Network-এর সমস্যা আর permission-এর সমস্যা কীভাবে আলাদা করবেন? :: Network-এর সমস্যায় সাধারণত timeout হয়, আর permission-এর সমস্যায় `AccessDenied`।

## Sources

- [Policy evaluation logic](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_evaluation-logic.html)
- [Exam guide: security domain](https://docs.aws.amazon.com/aws-certification/latest/developer-associate-03/developer-associate-03-domain2.html)
- [KMS key policies](https://docs.aws.amazon.com/kms/latest/developerguide/key-policies.html)
- [AWS WAF](https://docs.aws.amazon.com/waf/latest/developerguide/what-is-aws-waf.html)
- [S3 presigned URLs](https://docs.aws.amazon.com/AmazonS3/latest/userguide/using-presigned-url.html)
- [CloudFront signed URLs or cookies](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/private-content-choosing-signed-urls-cookies.html)
