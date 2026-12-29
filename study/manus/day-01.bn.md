# দিন 1: বেসলাইন ও পরীক্ষার প্রস্তুতি

**Domain:** সব ডোমেইন

আজকের কাজ হলো আপনি এখন কোথায় আছেন তা জানা এবং দরকারি tool গুছিয়ে নেওয়া। কিছু পড়ার আগেই diagnostic test দিন। মন ভালো করা বেশি স্কোরের চেয়ে সৎ কম স্কোর অনেক বেশি কাজে লাগে।

## Objectives

- [ ] পরীক্ষার ধরন এবং প্রতিটি ডোমেইনে কী আছে তা বলতে পারা
- [ ] প্রতিটি ডোমেইনের বেসলাইন স্কোর লিখে রাখা
- [ ] কাজের উপযোগী toolchain এবং একটি নিরাপদ training account তৈরি রাখা
- [ ] service feature, API operation, SDK call ও IAM permission-এর পার্থক্য ব্যাখ্যা করা

## এক নজরে পরীক্ষা

| বিষয় | বিবরণ |
| --- | --- |
| প্রশ্ন | 65টি: 50টিতে স্কোর আছে, 15টিতে নেই। কোনগুলোতে নেই তা জানানো হয় না |
| সময় | 130 মিনিট, অর্থাৎ প্রতি প্রশ্নে প্রায় দুই মিনিট |
| পাস মার্ক | 100 থেকে 1,000 স্কেলে 720 |
| প্রশ্নের ধরন | Multiple choice এবং multiple response |
| উত্তর না দেওয়া প্রশ্ন | ভুল ধরা হয়, তাই সব প্রশ্নের উত্তর দিন |
| স্কোরিং | Compensatory: সব মিলিয়ে পাস করলেই হয়, প্রতিটি ডোমেইনে আলাদা করে নয় |

### ডোমেইন ও task statement

| ডোমেইন | গুরুত্ব | কাজ |
| --- | --- | --- |
| Development with AWS Services | 30% | AWS-এ application-এর কোড লেখা; Lambda-র জন্য কোড লেখা; data store |
| Security | 26% | Authentication ও authorisation; encryption ও সংবেদনশীল ডেটা; AI service-এর ঝুঁকি |
| Testing and Deployment | 22% | Artefact তৈরি; test স্বয়ংক্রিয় করা; CI/CD service দিয়ে deploy করা |
| Troubleshooting and Optimization | 22% | Root cause analysis; observability; optimisation |

### যা সিলেবাসের বাইরে

exam guide অনুযায়ী আপনার কাছ থেকে এগুলো আশা করা হয় না:

- Architecture ডিজাইন করা, অথবা CI/CD pipeline ডিজাইন ও তৈরি করা
- IAM user ও group, server বা operating system পরিচালনা করা
- Foundation model বাছাই করা, prompt engineering করা বা RAG architecture ডিজাইন করা
- AI safety framework ডিজাইন করা বা AI governance বাস্তবায়ন করা
- AWS networking infrastructure ডিজাইন করা

তবে এগুলো **ব্যবহার** করতে আপনাকে জানতে হবে। যেমন, আগে থেকে থাকা কোনো pipeline নিয়ে কাজ করা, বা কোড থেকে Amazon Bedrock call করা।

## Core concepts

### যে চারটি ধারণা সহজেই গুলিয়ে যায়

রোজকার একটি কাজ ধরুন, DynamoDB table-এ একটি item সেভ করা:

| শব্দ | এটি কী | এই উদাহরণে |
| --- | --- | --- |
| Service feature | service যা করতে পারে | Conditional write |
| API operation | যে request service গ্রহণ করে | `PutItem` |
| SDK call | যে কোড সেই request তৈরি করে, sign করে ও পাঠায় | boto3-তে `client.put_item(...)` |
| IAM permission | policy-তে যে action-এর অনুমতি থাকতে হবে | `dynamodb:PutItem` |

এগুলো একসঙ্গে এভাবে কাজ করে:

```flow
আপনার কোড একটি **SDK call** করে: `client.put_item(...)`
SDK একটি **API operation** sign করে পাঠায়: `PutItem`
IAM **permission** যাচাই করে: `dynamodb:PutItem`
অনুমতি নেই: `AccessDeniedException` | অনুমতি আছে: service request-টি চালায়
**Service feature** কাজ করে: condition expression write-টি গ্রহণ বা প্রত্যাখ্যান করে
```

কিছু ব্যর্থ হলে কোথায় খুঁজবেন, তা এখান থেকেই বোঝা যায়। `AccessDeniedException` মানে permission-এর সমস্যা। `ConditionalCheckFailedException` মানে request-টি authorised ছিল এবং feature-টি তার কাজ ঠিকমতো করেছে।

### নাম সব সময় মেলে না

Permission-এর নাম প্রায়ই API operation-এর নামের মতো হয়, তবে সব সময় নয়। এগুলো মনে রাখুন:

| API operation | যে permission লাগে |
| --- | --- |
| S3 `ListObjectsV2` | `s3:ListBucket` |
| S3 `HeadObject` | `s3:GetObject` |
| Lambda `Invoke` | `lambda:InvokeFunction` |

### আপনার error log

আপনার study repository-তে এই কলামগুলো দিয়ে `error-log.md` তৈরি করুন:

```markdown
| Topic | Question | Your answer | Correct answer | Reason | Follow-up lab |
| --- | --- | --- | --- | --- | --- |
| IAM | Sample question | Edit the role policy | Edit the bucket policy | Forgot that cross-account access needs both sides | Day 8 lab |
```

সবচেয়ে গুরুত্বপূর্ণ হলো **Reason** কলাম। "Cross-account access-এ দুই পক্ষেরই অনুমতি লাগে, তা ভুলে গিয়েছিলাম" লিখলে আপনি ভুলটি শোধরাতে পারবেন; "ভুল হয়েছে" লিখলে পারবেন না। আন্দাজে মিলে যাওয়া উত্তরগুলোও লিখে রাখুন।

## Exam traps and keywords

| প্রশ্নের ভাষা | আসলে যা চাওয়া হচ্ছে |
| --- | --- |
| "Least operational overhead" | সব শর্ত পূরণ করে এমন সবচেয়ে managed option |
| "Most secure" | Least privilege, temporary credentials ও encryption |
| "Most cost-effective" | সব শর্ত পূরণ করার পরও সবচেয়ে সস্তা option |
| "Without changing application code" | Configuration বা infrastructure-এ পরিবর্তন |
| "Near real time" | Stream বা event, নির্ধারিত সময়ের batch নয় |
| "Select TWO" | দুটিই সঠিক হতে হবে |

- **ফাঁদ: শুধু DVA-C02-এর উপকরণ পড়া।** DVA-C03-এ AI-assisted development, managed AI service ও AI security যোগ হয়েছে।
- **ফাঁদ: এমন option বেছে নেওয়া যা কাজ করে কিন্তু কোনো শর্ত ভাঙে।** একাধিক option কাজ করতে পারে। Option পড়ার আগেই যে শর্তটি উত্তর ঠিক করে দেয়, সেটি খুঁজে নিন।
- **ফাঁদ: প্রশ্ন ফাঁকা রাখা।** আন্দাজে উত্তর দিলে নম্বর কাটা যায় না।

## Hands-on lab

এখানকার কোনো কাজে খরচ হওয়ার কথা নয়, যদি না পরে আপনি নিজে থেকে কোনো resource তৈরি করেন।

- [ ] অফিসিয়াল exam guide এবং এর চারটি ডোমেইনের পেজ পড়ুন।
- [ ] Diagnostic test দিন: `/mock-exam full` চালান এবং Exam mode বেছে নিন।
- [ ] প্রতিটি ডোমেইনের স্কোর লিখে রাখুন, আর ভুল হওয়া বা আন্দাজে দেওয়া প্রতিটি প্রশ্ন log-এ তুলুন।
- [ ] আলাদা একটি training account তৈরি করুন, root user-এর জন্য MFA চালু করুন এবং root access key তৈরি করবেন না।
- [ ] কম মাসিক সীমা দিয়ে একটি AWS Budgets alert তৈরি করুন, যেমন US$10। AWS-এর বিল default হিসেবে মার্কিন ডলারে হয়।
- [ ] নিচের command দিয়ে tool-গুলো যাচাই করুন এবং যা নেই তা install করুন।
- [ ] `aws sts get-caller-identity` চালান এবং নিশ্চিত হোন যে এটি training account দেখাচ্ছে, root user নয়।
- [ ] একটি study repository তৈরি করুন, যার `.gitignore`-এ `.env` ফাইল ও credentials বাদ দেওয়া আছে।

```bash
aws --version
python3 -c "import boto3; print(boto3.__version__)"
docker --version
sam --version
git --version
aws sts get-caller-identity
```

আজ পরিষ্কার করার মতো কোনো AWS resource নেই। Budget alert-টি সারা মাস চালু রাখুন।

> **যাচাই:** নোট না দেখে ব্যাখ্যা করুন, `client.put_item(...)` call করা থেকে item-টি জমা হওয়া পর্যন্ত কী কী ঘটে। SDK call, API operation, IAM permission এবং একটি service feature-এর নাম বলুন।

## Flashcards

- মোট কয়টি প্রশ্ন, আর কয়টিতে স্কোর আছে? :: 65টি প্রশ্ন, এর মধ্যে 50টিতে স্কোর আছে।
- পরীক্ষা কত সময়ের, আর পাস মার্ক কত? :: 130 মিনিট, আর 100 থেকে 1,000 স্কেলে 720।
- কোন ডোমেইনের গুরুত্ব সবচেয়ে বেশি? :: Development with AWS Services, 30%। এর পরে Security, 26%।
- প্রতিটি ডোমেইনে কি পাস করতে হবে? :: না। স্কোরিং compensatory, তাই শুধু মোট ফলাফলই গোনা হয়।
- `dynamodb:PutItem` কি API operation, নাকি permission? :: Permission। API operation হলো `PutItem`।
- `ListObjectsV2`-এর জন্য কোন permission লাগে? :: `s3:ListBucket`, bucket ARN-এর ওপর।
- Lambda `Invoke`-এর জন্য কোন permission লাগে? :: `lambda:InvokeFunction`।
- "Least operational overhead" কীসের ইঙ্গিত দেয়? :: সব শর্ত পূরণ করে এমন সবচেয়ে managed option-এর।
- আপনি কোন identity ব্যবহার করছেন, তা কোন command দেখায়? :: `aws sts get-caller-identity`

## Sources

- [DVA-C03 exam guide](https://docs.aws.amazon.com/aws-certification/latest/developer-associate-03/developer-associate-03.html)
- [AWS Certified Developer – Associate](https://aws.amazon.com/certification/certified-developer-associate/)

## Question 1

**Domain:** Security
**Topic:** API operations and permissions

একজন developer-এর কোড S3-এর `ListObjectsV2` operation call করে `AccessDenied` error পায়। Role-এর policy `arn:aws:s3:::amzn-s3-demo-bucket/*`-এর ওপর `s3:GetObject`-এর অনুমতি দেয়।

Developer-এর policy-তে কী যোগ করা উচিত?

- A. Object ARN-এর ওপর `s3:ListObjectsV2`
- B. Bucket ARN-এর ওপর `s3:ListBucket`
- C. Object ARN-এর ওপর `s3:ListBucket`
- D. Bucket ARN-এর ওপর `s3:HeadObject`

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** `ListObjectsV2`-এর অনুমতি আসে `s3:ListBucket` থেকে, যা bucket-টির ওপরই প্রযোজ্য। `s3:ListObjectsV2` বা `s3:HeadObject` নামে কোনো IAM action নেই। `s3:ListBucket`-এর সঙ্গে object ARN দিলে তা মেলে না, কারণ list করা একটি bucket-level action।

</details>

## Question 2

**Domain:** Troubleshooting and Optimization
**Topic:** Reading errors

একটি application DynamoDB-তে `PutItem` call করলে `ConditionalCheckFailedException` ফেরত আসে।

এ থেকে developer কী বুঝবেন?

- A. Role-এ `dynamodb:PutItem` permission নেই
- B. Partition-টির জন্য table-এর write capacity শেষ হয়ে গেছে
- C. Request sign করার জন্য SDK কোনো credentials খুঁজে পায়নি
- D. Request-টি authorised ছিল, কিন্তু এর condition পূরণ হয়নি

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Request authenticated ও authorised হওয়ার পরেই কেবল condition যাচাই করা হয়। Permission না থাকলে `AccessDeniedException` আসে, আর capacity-র সমস্যা হলে throttling error আসে। Credentials না থাকলে SDK request পাঠানোর আগেই ব্যর্থ হয়।

</details>

## Question 3

**Domain:** Development with AWS Services
**Topic:** SDK fundamentals

কোনো application একটি service operation call করলে AWS SDK কী করে?

- A. Service-এর API-র জন্য একটি HTTPS request তৈরি করে ও sign করে
- B. Service-এর সঙ্গে সরাসরি একটি database connection খোলে
- C. Application-এর যে permission নেই, তা দিয়ে দেয়
- D. Operation-টি যে resource-এর কথা বলে, তা deploy করে

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** SDK একটি method call-কে signed API request-এ রূপ দেয়, আর retry ও response parsing-ও সামলায়। এটি service-এর API-র মাধ্যমে যোগাযোগ করে, database connection দিয়ে নয়। Permission ঠিক হয় IAM policy দিয়ে, SDK তা যোগ করতে পারে না। Operation resource-এর ওপর কাজ করে, কিন্তু operation call করলেই সেই resource deploy হয়ে যায় না।

</details>

## Question 4

**Domain:** Security
**Topic:** Secure account setup

একজন developer নতুন একটি training account তৈরি করছেন এবং laptop থেকে তাঁর programmatic access দরকার।

কোন পদ্ধতি সবচেয়ে নিরাপদ (MOST secure)?

- A. Root user-এর access key তৈরি করে CLI config-এ রাখা
- B. Administrator access-সহ একটি IAM user তৈরি করে তার key ইমেইলে পাঠানো
- C. IAM Identity Center দিয়ে sign in করে temporary credentials ব্যবহার করা
- D. একটি IAM user-এর access key private Git repository-তে commit করা

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** IAM Identity Center CLI-কে স্বল্পমেয়াদি credentials দেয়, তাই laptop-এ কোনো দীর্ঘমেয়াদি key থাকে না। Root access key সীমাহীন access দেয়, তাই এটি এড়িয়ে চলা উচিত। Key ইমেইল করলে বা repository-তে commit করলে দীর্ঘমেয়াদি credentials ফাঁস হয়, repository private হলেও।

</details>

## Question 5

**Domain:** Development with AWS Services
**Topic:** Reading requirements

S3 bucket-এ কোনো ফাইল এলেই একটি team-কে ছোট একটি কোড চালাতে হবে। Solution-টির operational overhead সবচেয়ে কম (LEAST) হতে হবে।

Team-এর কোন option বেছে নেওয়া উচিত?

- A. একটি EC2 instance, যা প্রতি মিনিটে bucket-টি poll করে
- B. একটি S3 event notification, যা একটি Lambda function invoke করে
- C. Amazon ECS-এ একটি container, যা নির্ধারিত সময় পরপর bucket-টি list করে
- D. Laptop-এ একটি cron job, যা AWS CLI চালায়

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Lambda-সহ event notification-এ কোনো server বা polling লাগে না, আর এটি শুধু ফাইল এলেই চলে। EC2 ও ECS option কাজ করতে পারে, কিন্তু এতে দেখাশোনার জন্য বাড়তি infrastructure বা scheduling যোগ হয় এবং কিছু না বদলালেও bucket যাচাই চলতে থাকে। Production-এর কাজ চালানোর জন্য laptop নির্ভরযোগ্য জায়গা নয়।

</details>
