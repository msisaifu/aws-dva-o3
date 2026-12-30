# দিন 1: পরীক্ষা, আপনার পরিকল্পনা ও AI-এর পেছনের AWS-এর মূল বিষয়

**Domain:** Fundamentals of AI and ML (20%)

AIF-C01 দেখে আপনি AI-এর ধারণা বোঝাতে পারেন কি না, উপযুক্ত AWS service বাছতে পারেন কি না, আর নিরাপদে AI ব্যবহার করতে পারেন কি না। এতে code লিখতে হয় না। আজ জানবেন পরীক্ষা কীভাবে হয়, ঝালিয়ে নেবেন AWS-এর সেই মূল বিষয়গুলো যা পরীক্ষা ধরে নেয় আপনি জানেন, আর তৈরি করবেন নিজের পরিকল্পনা।

## Objectives

- [ ] পরীক্ষার ধরন, নম্বর দেওয়ার নিয়ম ও প্রশ্নের ধরন বর্ণনা করা
- [ ] পাঁচটি domain-এর প্রতিটি কী নিয়ে, তা এক বাক্যে বলা
- [ ] Region, Availability Zone, shared responsibility model ও IAM ব্যাখ্যা করা
- [ ] Pay per use আর commitment-এর মধ্যে বেছে নেওয়া
- [ ] EC2, S3, Lambda, Bedrock ও SageMaker AI কোনটি কী কাজের, তা বলা
- [ ] AWS Budgets ও AWS Cost Explorer আলাদা করা, আর একটি budget alert বসানো

## Core concepts

### সংখ্যায় পরীক্ষা

| বিষয় | AIF-C01 |
| --- | --- |
| প্রশ্ন | 65টি: 50টির নম্বর যোগ হয়, 15টির হয় না |
| সময় | 90 মিনিট, অর্থাৎ প্রতি প্রশ্নে প্রায় 83 সেকেন্ড |
| পাস নম্বর | 100–1,000 scale-এ 700 |
| প্রশ্নের ধরন | Multiple choice (চারটির মধ্যে একটি সঠিক উত্তর) ও multiple response (পাঁচ বা তার বেশি option-এর মধ্যে দুই বা তার বেশি সঠিক উত্তর) |
| মূল্য | USD 100, কর ও মুদ্রা বিনিময়ের আগে |

- নম্বরহীন 15টি প্রশ্ন আলাদা করে চিহ্নিত থাকে না। তাই প্রতিটি প্রশ্নকেই নম্বরের প্রশ্ন ধরে নিন।
- উত্তর না দিলে সেটি ভুল ধরা হয়, আর ভুল অনুমানে কোনো নম্বর কাটে না। **সব প্রশ্নের উত্তর দিন।**
- শুধু মোট নম্বর গোনা হয়। প্রতিটি domain-এ আলাদা করে পাস করতে হয় না।
- পুরোনো উপকরণে ordering ও matching প্রশ্নের কথাও আছে। বর্তমান exam guide-এ শুধু ওপরের দুটি ধরন আছে।

### পাঁচটি domain

| Domain | Weight | এক বাক্যে |
| --- | ---: | --- |
| 1. Fundamentals of AI and ML | 20% | AI কী, কখন মানায়, আর model কীভাবে তৈরি ও মাপা হয় |
| 2. Fundamentals of GenAI | 24% | Generative AI কীভাবে কাজ করে, এর শক্তি ও সীমা, আর AWS কী দেয় |
| 3. Applications of Foundation Models | 28% | Foundation model কীভাবে বাছবেন, prompt দেবেন, নিজের মতো করবেন ও মূল্যায়ন করবেন |
| 4. Guidelines for Responsible AI | 14% | AI-কে কীভাবে ন্যায্য, নিরাপদ ও ব্যাখ্যাযোগ্য করা যায় |
| 5. Security, Compliance, and Governance for AI Solutions | 14% | AI system কীভাবে রক্ষা করবেন, আর নিয়ম মানার প্রমাণ দেবেন |

**পরীক্ষার বাইরে:** model বা algorithm লেখা, data ও feature engineering, hyperparameter tuning, pipeline তৈরি, গাণিতিক বিশ্লেষণ, আর security বা governance program বাস্তবায়ন। সহজ একটি প্রয়োজনে কোনো option যদি গভীর engineering করতে বলে, সেটি প্রায়ই ভুল option।

### Region ও Availability Zone

- **Region** একটি আলাদা ভৌগোলিক এলাকা, যেমন Sydney। আপনার resource ও ডেটা কোন Region-এ থাকবে, তা আপনি বাছেন। AWS নিজে থেকে আপনার resource অন্য Region-এ copy করে না।
- **Availability Zone** (AZ) হলো একটি Region-এর ভেতরের এক বা একাধিক data centre, যার নিজের বিদ্যুৎ ও networking আছে। কয়েকটি AZ ব্যবহার করলে একটি নষ্ট হলেও application বন্ধ হয় না।

AI-এর জন্য Region তিন কারণে গুরুত্বপূর্ণ: ডেটা কোথায় থাকতে পারবে সেই নিয়ম, user-দের থেকে দূরত্ব, আর সেখানে কোন কোন model পাওয়া যায়।

### Shared responsibility model

Cloud**-এর** নিরাপত্তা (security **of** the cloud) AWS-এর দায়িত্ব। Cloud**-এর ভেতরের** নিরাপত্তা (security **in** the cloud) আপনার দায়িত্ব। একটি ভাড়া ফ্ল্যাটের কথা ভাবুন: মালিক ভবন দেখেন, আর নিজের দরজায় তালা দেন আপনি।

| | AWS | আপনি |
| --- | --- | --- |
| সব সময় | ভবন, hardware, network | আপনার ডেটা, কার access আছে, আপনার setting |
| Amazon EC2 | Host hardware ও virtualisation | এর সঙ্গে guest operating system, তার patch ও আপনার software |
| Managed service, যেমন S3 বা Bedrock | এর সঙ্গে operating system ও platform | আপনার ডেটা, encryption-এর পছন্দ ও permission |

Service যত বেশি managed, আপনার দেখার কাজ তত কম। তবে ডেটা ও permission সব সময় আপনার দায়িত্ব। দিন 26-এ এই model AI-এর ক্ষেত্রে দেখানো হবে।

### IAM: কে কী করতে পারে

**AWS Identity and Access Management (IAM)** ঠিক করে কে sign in করতে পারে, আর কী করতে পারে।

| শব্দ | অর্থ | উদাহরণ |
| --- | --- | --- |
| **User** | একজন মানুষ বা একটি application-এর পরিচয়, যার দীর্ঘমেয়াদি credential আছে | একজন শিক্ষার্থীর নামে account |
| **Role** | দরকারের সময় নেওয়া একটি পরিচয়, যার credential **অস্থায়ী** | একটি Lambda function, যা একটি bucket পড়ে |
| **Policy** | কী allow আর কী deny, তার তালিকা দেওয়া document | "এই bucket পড়তে পারবে" |

**Least privilege** মেনে চলুন: কাজের জন্য যতটুকু লাগে, শুধু ততটুকু permission দিন। AWS-এ চলা application role ব্যবহার করবে, জমা রাখা access key নয়। রোজকার কাজে root user ব্যবহার করবেন না।

### মূল্যের model

| Model | আপনি যার দাম দেন | কখন বাছবেন |
| --- | --- | --- |
| **Pay per use** (On-Demand) | যতটুকু ব্যবহার করেন, কোনো commitment নেই | ব্যবহার নতুন, কম বা অনুমান করা কঠিন |
| **Commitment** (যেমন Savings Plans) | এক বা তিন বছর ধরে প্রতি ঘণ্টায় একটি নির্দিষ্ট পরিমাণের প্রতিশ্রুতি দিয়ে কম দাম | ব্যবহার স্থির ও দীর্ঘমেয়াদি |

Savings Plans EC2 ও Lambda-র মতো compute-এ চলে, আর SageMaker AI-এর জন্যও একটি ধরন আছে। Amazon Bedrock সাধারণত প্রতিটি **token**-এর দাম নেয়, যা ভেতরে যায় বা বাইরে আসে। Token হলো লেখার ছোট একটি টুকরা। Bedrock নির্দিষ্ট দামে সংরক্ষিত capacity-ও দেয়। দিন 13-এ এসব খরচের তুলনা আছে।

### AI solution-এর পেছনের মূল service

| Service | কী কাজের | AI solution-এ |
| --- | --- | --- |
| **Amazon EC2** | Virtual server, যা আপনি সামলান | পুরো নিয়ন্ত্রণ রেখে নিজের model চালানো |
| **Amazon S3** | যেকোনো পরিমাণ ডেটার object storage | Training data, document ও ফলাফল রাখা |
| **AWS Lambda** | Server না সামলে code চালানো | নতুন file-এর মতো কোনো event-কে model-এর সঙ্গে জোড়া |
| **Amazon Bedrock** | API দিয়ে অনেক foundation model-এর managed access | Server না চালিয়ে generative AI যোগ করা |
| **Amazon SageMaker AI** | ML model তৈরি, train ও deploy করা | নিজের model তৈরি বা নিজের মতো করে নেওয়া |

এগুলো একসঙ্গে এভাবে কাজ করতে পারে:

```flow
একজন customer **Amazon S3**-এ একটি চিঠি upload করেন
Upload একটি **AWS Lambda** function চালু করে, যা একটি **IAM role** ব্যবহার করে
**Amazon Bedrock**-এর তৈরি model ব্যবহার করুন | **SageMaker AI**-তে নিজের model ব্যবহার করুন
সারাংশটি **Amazon S3**-তে জমা হয়
```

পুরোনো উপকরণে SageMaker AI-এর নাম "Amazon SageMaker"। ডিসেম্বর 2024-এ নাম বদলেছে। Amazon SageMaker নামটি এখন data, analytics ও AI-এর বড় platform-টি বোঝায়।

### AWS Budgets ও AWS Cost Explorer

| | AWS Budgets | AWS Cost Explorer |
| --- | --- | --- |
| প্রশ্ন | "বেশি খরচের আগে আমাকে সাবধান করো" | "টাকা কোথায় গেল?" |
| কাজ | প্রকৃত বা forecast খরচ ও ব্যবহারের alert পাঠায় | আগের খরচের chart ও একটি forecast দেখায় |
| উদাহরণ | USD 10-এর 80%-এ একটি email | গত মাসের খরচ, service অনুযায়ী ভাগ করা |

সাধারণ budget **কঠোর কোনো সীমা নয়**। খরচের ডেটা দেরিতে আসে, তাই alert আসার আগেই আরও খরচ হতে পারে। Budget action-ও চালাতে পারে, যেমন এমন policy বসানো যা নতুন resource deny করে। নতুন একটি ধরন, **AI cost budget**, Amazon Bedrock, Kiro ও Amazon Quick-এর খরচ কয়েক মিনিটের মধ্যে হালনাগাদ করে, আর সীমায় পৌঁছালে নতুন Bedrock request block করতে পারে।

## Exam traps and keywords

| প্রশ্নে যা দেখবেন | যা ভাববেন |
| --- | --- |
| "Alert when spending passes a threshold" | AWS Budgets |
| "Analyse past costs by service" | AWS Cost Explorer |
| "Temporary credentials for an application" | IAM role |
| "Steady usage for the next three years" | একটি commitment, যেমন Savings Plans |
| "Foundation models through an API, no servers" | Amazon Bedrock |
| "Build, train and deploy our own ML model" | Amazon SageMaker AI |
| "Data must stay in one country" | Region বাছুন, আর request কোথায় process হয় তা দেখুন |

- **ফাঁদ: managed service হলে সবকিছুর দায়িত্ব AWS-এর।** ডেটা ও permission তখনও আপনার দায়িত্ব।
- **ফাঁদ: budget সব খরচ থামিয়ে দেয়।** Default-এ এটি শুধু সাবধান করে।
- **ফাঁদ: কয়েকটি Availability Zone আর কয়েকটি Region একই কথা।** AZ একটি Region-এর ভেতরের সমস্যা থেকে রক্ষা করে।
- **ফাঁদ: কঠিন প্রশ্ন খালি রাখুন।** অনুমান করলে কোনো নম্বর কাটে না।

## Hands-on lab

এটি প্রস্তুতির অনুশীলন। Alert সহ budget বিনা খরচে পাওয়া যায়। Budget **action** ব্যবহার করে এমন প্রথম দুটি budget-এর পরে খরচ হতে পারে, তাই আজ কোনো action যোগ করবেন না।

- [ ] চার column-এর একটি **error log** বানান: প্রশ্ন, আমার উত্তর, কেন ভুল হলো, মনে রাখার নিয়ম।
- [ ] একটি **glossary** page বানান। আজকের শব্দগুলো নিজের ভাষায় লিখুন: Region, Availability Zone, role, policy, token।
- [ ] Billing and Cost Management console-এ **Budgets** খুলুন, আর ছোট অঙ্কের একটি মাসিক cost budget তৈরি করুন, যেমন USD 10।
- [ ] নিজের email address দিন: প্রকৃত খরচের 80%-এ একটি alert, আর forecast খরচের 100%-এ আরেকটি।
- [ ] প্রতিটি task statement-এ নিজেকে 1 (আমার কাছে নতুন) থেকে 5 (আমি শেখাতে পারি) পর্যন্ত নম্বর দিন:

| Task | বিষয় | আমার নম্বর |
| --- | --- | --- |
| 1.1 | AI-এর ধারণা ও শব্দ | |
| 1.2 | AI-এর বাস্তব ব্যবহার | |
| 1.3 | AI/ML development lifecycle | |
| 2.1 | GenAI-এর মূল ধারণা | |
| 2.2 | GenAI-এর ক্ষমতা ও সীমা | |
| 2.3 | GenAI-এর জন্য AWS infrastructure ও service | |
| 3.1 | Foundation model ব্যবহার করা application-এর design | |
| 3.2 | Prompt engineering | |
| 3.3 | Training ও fine-tuning | |
| 3.4 | Foundation model-এর মূল্যায়ন | |
| 4.1 | Responsible AI system | |
| 4.2 | Transparent ও explainable model | |
| 5.1 | AI system-এর নিরাপত্তা | |
| 5.2 | Governance ও compliance | |

- [ ] সবচেয়ে কম তিনটি নম্বর চিহ্নিত করুন, আর roadmap-এ সেগুলোর দিন খুঁজুন। দিন 14, 22 ও 29-এ আবার নম্বর দিন।
- [ ] পরিষ্কার করুন: পুরো course জুড়ে budget-টি রেখে দিন। শেখার account বন্ধ করার সময়ই শুধু মুছবেন।

**Error log-এর এক লাইনের নমুনা উত্তর:** "কোন tool খরচ নিয়ে সাবধান করে? আমি Cost Explorer বেছেছি। এটি আগের খরচ দেখায়, কিন্তু alert-এর tool নয়। নিয়ম: সাবধান করা = Budgets, বিশ্লেষণ = Cost Explorer।"

## Flashcards

- AIF-C01-এ কয়টি প্রশ্ন, আর কয়টির নম্বর যোগ হয়? :: 65টি প্রশ্ন, তার 50টির নম্বর যোগ হয়।
- পাস নম্বর কত? :: 100–1,000 scale-এ 700।
- ভুল অনুমানে কি নম্বর কাটে? :: না। সব প্রশ্নের উত্তর দিন।
- কোন domain-এর weight সবচেয়ে বেশি? :: Applications of Foundation Models, 28%।
- Availability Zone কী? :: একটি Region-এর ভেতরে এক বা একাধিক আলাদা data centre।
- Shared responsibility model-এ আপনার ডেটার access কে নিয়ন্ত্রণ করে? :: আপনি, অর্থাৎ customer।
- IAM role কী ধরনের credential দেয়? :: অস্থায়ী।
- Savings Plan-এর মতো commitment কখন যুক্তিসংগত? :: যখন এক বা তিন বছর ব্যবহার স্থির থাকবে।
- কোন tool খরচের alert পাঠায়? :: AWS Budgets।
- টাকা কোথায় গেল, কোন tool দেখায়? :: AWS Cost Explorer।
- Bedrock না SageMaker AI: নিজের ML model train করতে কোনটি? :: Amazon SageMaker AI।

## Sources

- [AIF-C01 exam guide](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/ai-practitioner-01.html)
- [Exam guide revisions](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/aif-01-revisions.html)
- [AWS Certified AI Practitioner](https://aws.amazon.com/certification/certified-ai-practitioner/)
- [Regions and Availability Zones](https://docs.aws.amazon.com/global-infrastructure/latest/regions/aws-regions-availability-zones.html)
- [Shared responsibility model](https://aws.amazon.com/compliance/shared-responsibility-model/)
- [What is IAM?](https://docs.aws.amazon.com/IAM/latest/UserGuide/introduction.html)
- [IAM roles](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles.html)
- [What are Savings Plans?](https://docs.aws.amazon.com/savingsplans/latest/userguide/what-is-savings-plans.html)
- [Bedrock service tiers](https://docs.aws.amazon.com/bedrock/latest/userguide/service-tiers-inference.html)
- [Amazon Bedrock or Amazon SageMaker AI?](https://docs.aws.amazon.com/decision-guides/latest/decision-guides/bedrock-or-sagemaker.html)
- [What is Amazon SageMaker AI?](https://docs.aws.amazon.com/sagemaker/latest/dg/whatis.html)
- [AWS Budgets](https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-managing-costs.html)
- [AWS Budgets pricing](https://aws.amazon.com/aws-cost-management/aws-budgets/pricing/)
- [AWS Cost Explorer](https://docs.aws.amazon.com/cost-management/latest/userguide/ce-what-is.html)

## Question 1

**Domain:** Fundamentals of AI and ML
**Topic:** Cost tools

একটি ছোট team AWS-এ তাদের প্রথম AI project শুরু করছে। Manager চান, মাসের forecast খরচ USD 200 ছাড়ালে একটি email আসুক।

কোন AWS service বা tool এই চাহিদা পূরণ করে?

- A. AWS Cost Explorer
- B. AWS CloudTrail
- C. AWS Budgets
- D. AWS Trusted Advisor

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** AWS Budgets প্রকৃত বা forecast খরচকে আপনার দেওয়া অঙ্কের সঙ্গে মেলায়, আর alert পাঠায়। Cost Explorer খরচ দেখা ও বিশ্লেষণের জন্য। CloudTrail API activity record করে, budget নয়। Trusted Advisor account নিয়ে পরামর্শ দেয়, কিন্তু মাসিক খরচের সীমার tool নয়।

</details>

## Question 2

**Domain:** Security, Compliance, and Governance for AI Solutions
**Topic:** Shared responsibility model

একটি company Amazon S3-এ রাখা customer-দের চিঠির সারাংশ তৈরি করতে Amazon Bedrock ব্যবহার করে।

AWS shared responsibility model অনুযায়ী কোন কাজটি company-র?

- A. কোন কর্মী ও application চিঠিগুলো পড়তে পারবে, তা ঠিক করা
- B. যে server-এ চিঠি থাকে, তার নষ্ট disk বদলানো
- C. যে server-এ model চলে, তার operating system patch করা
- D. Region-এর data centre-এ কে ঢুকতে পারবে, তা নিয়ন্ত্রণ করা

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Managed service হলেও নিজের ডেটার access সব সময় customer নিয়ন্ত্রণ করেন। Hardware ও data centre-এর ভৌত নিরাপত্তা সব সময় AWS-এর দায়িত্ব। Amazon Bedrock ও Amazon S3 managed service, তাই নিচের server-গুলো patch করার কাজও AWS-এর।

</details>

## Question 3

**Domain:** Fundamentals of GenAI
**Topic:** Core services

একটি retailer তাদের website-এ একটি text assistant যোগ করতে চায়। তারা কয়েকটি company-র foundation model থেকে বাছতে চায়, আর server না সামলে API দিয়ে call করতে চায়।

Retailer-এর কোন AWS service ব্যবহার করা উচিত?

- A. Amazon EC2
- B. Amazon S3
- C. AWS Lambda
- D. Amazon Bedrock

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Amazon Bedrock একটি managed service, যা API দিয়ে কয়েকটি provider-এর foundation model দেয়। EC2 হলে retailer-কে নিজে server সামলাতে ও model host করতে হতো। S3 object জমা রাখে। Lambda server ছাড়া code চালায় এবং model call করতে পারে, কিন্তু নিজে foundation model দেয় না।

</details>

## Question 4

**Domain:** Fundamentals of AI and ML
**Topic:** Pricing models

একটি company এমন compute-এ একটি model চালায়, যা দিনের প্রতি ঘণ্টাই ব্যস্ত। আগামী তিন বছর একই ব্যবহার হবে বলে তারা মনে করে, আর On-Demand দামের চেয়ে কম দিতে চায়।

কোন মূল্যপদ্ধতি সবচেয়ে উপযুক্ত (BEST)?

- A. Pay per use-এই থাকা, কারণ এতে commitment লাগে না
- B. Savings Plan দিয়ে স্থির পরিমাণ ব্যবহারের commitment করা
- C. অঙ্কের 80%-এ alert সহ একটি cost budget তৈরি করা
- D. Load ভাগ করতে workload-টি দ্বিতীয় Region-এ copy করা

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Savings Plan এক বা তিন বছরের commitment-এর বদলে কম দাম দেয়, যা স্থির ব্যবহারে মানায়। Pay per use অনিশ্চিত ব্যবহারের জন্য, আর এতে বেশি দামটিই থেকে যায়। Budget খরচ নিয়ে সাবধান করে, দাম কমায় না। দ্বিতীয় Region-এ resource ও খরচ দুটিই বাড়ে।

</details>

## Question 5

**Domain:** Security, Compliance, and Governance for AI Solutions
**Topic:** IAM

একটি Lambda function model-এ পাঠানোর আগে একটি S3 bucket থেকে document পড়ে। Security team application-এ দীর্ঘমেয়াদি credential রাখতে দেয় না।

কোন দুটি (TWO) কাজ এই চাহিদা পূরণ করে এবং least privilege মানে? (Select TWO.)

- A. Function-এর code-এ একজন IAM user-এর access key রাখা
- B. Function-কে একটি IAM role দেওয়া, যা এটি চলার সময় ব্যবহার করে
- C. Function-কে account-এর root user দিয়ে sign in করতে দেওয়া
- D. সব bucket-এ পুরো access দেয় এমন policy যোগ করা
- E. শুধু ওই bucket পড়তে দেয় এমন policy যোগ করা

<details>
<summary>Answer</summary>

**Answer:** B, E

**Explanation:** Role function-কে অস্থায়ী credential দেয়, আর ছোট একটি policy শুধু কাজের জন্য দরকারি access দেয়। IAM user-এর access key দীর্ঘমেয়াদি credential। Root user-এর সবকিছুতে access আছে, তাই এটি application বা রোজকার কাজের জন্য নয়। সব bucket-এ পুরো access এই function-এর প্রয়োজনের চেয়ে অনেক বেশি।

</details>
