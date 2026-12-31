# দিন 29: পুরো review ও exam-এর কৌশল

**Domain:** All domains

এই exam-এ বেশিরভাগ নম্বর অজানা বিষয়ের কারণে হারায় না। হারায় দেখতে একই রকম দুটি option-এর কারণে। আজ আপনি সেগুলো আলাদা করতে অনুশীলন করবেন, প্রশ্ন পড়ার একটি পদ্ধতি শিখবেন, আর exam-এর মতো পরিবেশে official practice question দেবেন।

## Objectives

- [ ] সহজে গুলিয়ে যায় এমন service, technique ও metric আলাদা করা
- [ ] প্রতিটি প্রশ্নে একই চারটি ধাপ ব্যবহার করা
- [ ] 90 মিনিটে 65টি প্রশ্নের একটি সময় পরিকল্পনা মেনে চলা
- [ ] Official practice question set দেওয়া, আর প্রতিটি ভুল থেকে শেখা

## Core concepts

### আজকের পরিকল্পনা

```flow
**30 মিনিট:** তুলনার table, ডান কলাম ঢেকে
**10 মিনিট:** প্রশ্নের পদ্ধতি ও সময় পরিকল্পনা
**Practice question set:** সময় মেপে, নোট বা বিরতি ছাড়া
**20 মিনিট:** error log
```

### Domain 1 ও 2: শব্দ ও তৈরি service

| সহজে গুলিয়ে যায় | যেভাবে আলাদা করবেন |
| --- | --- |
| Classification, regression, clustering | একটি category, একটি সংখ্যা, label ছাড়া দল |
| Supervised, unsupervised, reinforcement learning | Label করা উদাহরণ, label নেই, কাজের জন্য পুরস্কার |
| Training, inference | ডেটা থেকে শেখা, তৈরি model ব্যবহার করা |
| Overfitting, underfitting | শুধু training data-তে ভালো, সব ডেটায় খারাপ |
| Real-time, serverless, asynchronous, batch inference | সঙ্গে সঙ্গে ও নিয়মিত, সঙ্গে সঙ্গে কিন্তু অনিয়মিত, queue-এ বড় বা ধীর request, একসঙ্গে অনেক record |
| Token, embedding | লেখার একটি টুকরা, অর্থ বহন করে এমন সংখ্যার তালিকা |
| Hallucination, nondeterminism | মিথ্যা উত্তর, প্রতিবার ভিন্ন উত্তর |
| GenAI, agentic AI | Content তৈরি করে, পরিকল্পনা করে ও tool দিয়ে কাজ করে |

| চাহিদা | Service | যার সঙ্গে গুলাবেন না |
| --- | --- | --- |
| কথা থেকে লেখা | Amazon Transcribe | Amazon Polly: লেখা থেকে কথা |
| Scan করা form থেকে লেখা ও table | Amazon Textract | Amazon Rekognition: ছবি বা video-তে কী আছে |
| লেখায় মনোভাব, নাম ও key phrase | Amazon Comprehend | Amazon Lex: কথা বা লেখায় কথোপকথন |
| পণ্যের সুপারিশ | Amazon Personalize | Amazon Comprehend: লেখা বোঝে |
| Server ছাড়া, API দিয়ে model | Amazon Bedrock | Amazon SageMaker AI: বেশি নিয়ন্ত্রণে model তৈরি, train ও host করা |
| SageMaker AI-তে তৈরি model থেকে শুরু | SageMaker JumpStart | Amazon Nova: Amazon-এর model-এর একটি পরিবার |
| Business user-দের জন্য কোম্পানির ডেটা নিয়ে প্রশ্ন, dashboard ও automation | Amazon Quick | Kiro: developer-দের software লিখতে সাহায্য করে |
| Code-এ agent লেখা | Strands Agents | Amazon Bedrock AgentCore: agent চালানো ও সুরক্ষিত রাখা |
| পুরোনো application আধুনিক করা | AWS Transform | Kiro: নতুন ও বদলানো code লেখে |

### Domain 3: technique ও metric

| আপনার চাহিদা | বেছে নিন | পরের ধাপ কেন নয় |
| --- | --- | --- |
| এখনই ভালো format বা ধরন | Prompt engineering | Training data লাগে না, খরচ সবচেয়ে কম |
| Source-সহ কোম্পানির বর্তমান তথ্য | RAG | Fine-tuning কালই পুরোনো হয়ে যেত |
| বিশেষ কাজে একই রকম আচরণ | Fine-tuning | Pre-training-এর খরচ অনেক বেশি |
| বড় model-কে নকল করে এমন ছোট, সস্তা model | Distillation | শুধু fine-tuning model ছোট করে না |
| পুরোপুরি নতুন model | Pre-training | শেষ উপায়: সবচেয়ে বেশি ডেটা, সময় ও টাকা |

| Metric | যখন ব্যবহার করবেন |
| --- | --- |
| **Accuracy** | সব সঠিক ফলাফলের ভাগ, যদি class-গুলো সমান থাকে |
| **Precision** | ভুল সতর্কতা ব্যয়বহুল |
| **Recall** | বাদ পড়া ঘটনা ব্যয়বহুল |
| **F1 score** | Precision ও recall-এর ভারসাম্য |
| **ROUGE** | সারাংশ, একটি reference লেখার সঙ্গে তুলনা |
| **BLEU** | অনুবাদ, একটি reference লেখার সঙ্গে তুলনা |
| **BERTScore** | একই অর্থ, অন্য শব্দ হলেও |
| **LLM-as-a-judge** | আরেকটি model মান বিচার করে, যেমন উত্তর কতটা কাজে লাগে |

- **Temperature** কম: বেশি অনুমানযোগ্য। বেশি: আরও বিচিত্র। এটি কখনও উত্তরকে সত্য বানায় না।
- **Zero-shot, single-shot, few-shot:** কোনো উদাহরণ নেই, একটি, কয়েকটি। **Chain-of-thought:** ধাপে ধাপে যুক্তি।
- **Jailbreaking** নিরাপত্তার নিয়ম এড়ায়। **Hijacking** কাজটাই বদলে দেয়। **Exposure** ব্যক্তিগত ডেটা বা prompt ফাঁস করে। **Poisoning** খারাপ ডেটা ঢোকায়।

### Domain 4 ও 5: দায়িত্বশীল, নিরাপদ, নিয়ন্ত্রিত

| সহজে গুলিয়ে যায় | যেভাবে আলাদা করবেন |
| --- | --- |
| Bias, variance | একই দিকে ভুল, training data-র প্রতি অতি সংবেদনশীল |
| Transparency, explainability | System কীভাবে তৈরি আমরা জানি, কেন এই ফলাফল দিল বলতে পারি |
| Amazon Bedrock Guardrails, IAM | কোন content অনুমোদিত, কে call করতে পারে |
| AgentCore Identity, Policy in AgentCore | Agent কে ও তার credential, কোন tool call সে করতে পারে |
| AWS CloudTrail, AWS Config | কাজ, setting |
| Amazon Macie, Amazon Inspector | S3-তে স্পর্শকাতর ডেটা, দুর্বল software |
| AWS Artifact, SageMaker Model Cards | AWS-এর compliance report, আপনার model-এর নথি |
| AWS KMS, AWS PrivateLink | Encryption key, private network পথ |
| Data catalogue, data lineage | কোন ডেটা আছে, তা কোথা থেকে এসেছে |

> **পুরোনো course-এ ভিন্ন তথ্য আছে।** SageMaker Clarify, SageMaker Model Monitor, SageMaker Ground Truth, Amazon Augmented AI (A2I) ও Amazon Bedrock Agents (এখন "Agents Classic") **নতুন customer-দের জন্য বন্ধ**। বর্তমান exam guide-এ এদের নাম নেই। পুরোনো কোনো প্রশ্নে নাম এলে যেন বোঝেন, তাই এগুলো কী করত জেনে রাখুন। AWS documentation এখন "AWS Quick"-ও লেখে, আর exam guide বলে "Amazon Quick"।

### যেসব service নামে চিনলেই চলে

Exam guide-এর তালিকায় এই service-গুলো আছে, কিন্তু কোনো lesson-এ এগুলো পড়ানো হয়নি। প্রতিটির জন্য এক লাইনই যথেষ্ট।

| Service | এটি কী |
| --- | --- |
| Amazon ECS | AWS-এর নিজের পরিচালনার tool দিয়ে container চালায় |
| Amazon EKS | Managed Kubernetes দিয়ে container চালায় |
| Amazon DynamoDB | Serverless key-value ও document database |
| Amazon DocumentDB | JSON ডেটার document database, MongoDB-র সঙ্গে compatible |
| Amazon ElastiCache | Memory-তে রাখা cache, একই ডেটা বারবার খুব দ্রুত পড়ার জন্য |
| Amazon CloudFront | User-এর কাছের জায়গা থেকে web content পৌঁছে দেয় |
| Amazon S3 Glacier | কদাচিৎ পড়া হয় এমন archive-এর জন্য কম খরচের storage |

### প্রতিটি প্রশ্নের পদ্ধতি

```flow
**চাহিদা খুঁজুন।** আগে শেষ বাক্যটি পড়ুন। কী বেছে নিতে হবে?
**নির্ণায়ক শব্দ খুঁজুন।** LEAST effort, MOST cost-effective, without training, current data, explain
**যা মেলে না বাদ দিন।** বাদ দেওয়া প্রতিটি option-এর একটি কারণ বলুন
**বেছে নিন, এগিয়ে যান।** সন্দেহ থাকলে flag করুন
```

একটি উদাহরণ: "A shop wants its assistant to answer from price lists that change daily, with the LEAST effort."

- **চাহিদা:** কোম্পানির ডেটা থেকে উত্তর। **নির্ণায়ক শব্দ:** change daily, LEAST effort।
- Pre-training ও fine-tuning বাদ: model-কে বারবার নতুন করে train করতে হতো।
- থাকে RAG। শুধু document বদলায়, model নয়।

তিনটি অভ্যাস:

- দুটি ভালো option-এর মধ্যে **বেশি managed ও সহজটি** বেছে নিন, যদি না প্রশ্ন নিয়ন্ত্রণ চায়।
- Multiple response প্রশ্নে যতগুলো চাওয়া হয়েছে, ঠিক ততগুলোই বাছুন।
- উত্তর না দেওয়া প্রশ্ন ভুল ধরা হয়, আর অনুমানে কোনো ক্ষতি নেই। **সবগুলোর উত্তর দিন।**

### সময় পরিকল্পনা

65টি প্রশ্নের জন্য আছে 90 মিনিট: প্রতিটিতে প্রায় 83 সেকেন্ড। এক মিনিট ধরে পরিকল্পনা করুন, তাহলে হাতে সময় থাকবে।

| ঘড়ি | আপনার যেখানে থাকা উচিত |
| --- | --- |
| 20 মিনিট | প্রশ্ন 20 |
| 40 মিনিট | প্রশ্ন 40 |
| 65 মিনিট | প্রশ্ন 65, প্রতিটির উত্তর দেওয়া |
| 85 মিনিট | Flag করা প্রশ্ন আবার দেখা শেষ |
| 90 মিনিট | শেষ। শেষ পাঁচ মিনিট review screen দেখার জন্য |

- 90 সেকেন্ডেও উত্তর না পেলে সবচেয়ে ভালো অনুমানটি বাছুন, flag করুন, এগিয়ে যান।
- শুধু তখনই উত্তর বদলান, যখন কারণটি বলতে পারেন।
- 65টির মধ্যে 15টি প্রশ্নের নম্বর নেই, আর কোনগুলো তা কেউ বলে না। কোনো প্রশ্ন অদ্ভুত লাগলে ঘাবড়াবেন না।
- ইংরেজি আপনার মাতৃভাষা নয়? Booking-এর **আগে** **ESL +30** সুবিধা চেয়ে নিন। ইংরেজিতে দেওয়া exam-এ এটি 30 মিনিট যোগ করে।

## Exam traps and keywords

| প্রশ্নে যা দেখবেন | যা ভাববেন |
| --- | --- |
| "LEAST operational effort" | Managed service, বা তৈরি AI service |
| "No ML experience" | তৈরি AI service, বা Amazon Bedrock |
| "Full control of training" | Amazon SageMaker AI |
| "Exact, always the same result" | Code-এ একটি নিয়ম, AI নয় |
| "Must explain each decision" | সহজ, ব্যাখ্যা করা যায় এমন model |
| "Current or private documents" | RAG |
| "Private connection, no internet" | AWS PrivateLink |
| "Unwanted topics or personal data" | Amazon Bedrock Guardrails |

- **ফাঁদ: সবচেয়ে লম্বা বা আধুনিক option।** Exam প্রায়ই সহজটি চায়।
- **ফাঁদ: সত্য, কিন্তু যা চাওয়া হয়নি।** একটি option সঠিক কথা হয়েও চাহিদা না মেটাতে পারে।
- **ফাঁদ: "always", "never", "guarantees"।** AI খুব কমই কিছুর নিশ্চয়তা দেয়। দুবার দেখুন।

## Hands-on lab

AIF-C01-এর **AWS Certification Official Practice Question Set** দিন। এটি AWS Skill Builder-এ আছে, Sources-এর exam page থেকে যেতে পারবেন।

- [ ] প্রস্তুতি: শান্ত ঘর, phone দূরে, নোট নেই, একটি timer।
- [ ] প্রতিটি প্রশ্নের জন্য প্রায় 83 সেকেন্ড ধরে timer দিন। একবারে বসে সবগুলোর উত্তর দিন।
- [ ] ফলাফল দেখার আগে প্রতিটি উত্তরে চিহ্ন দিন: **নিশ্চিত**, **অনিশ্চিত** বা **অনুমান**।
- [ ] মোট ফলাফল ও প্রতিটি domain-এর ফলাফল বের করুন।
- [ ] প্রতিটি ভুল উত্তর ও ভাগ্যে মেলা অনুমান error log-এ লিখুন:

| প্রশ্নের বিষয় | আমার উত্তর, আর কেন | সঠিক উত্তর, আর কেন | নির্ণায়ক শব্দ | কারণ |
| --- | --- | --- | --- | --- |
| প্রতিদিনের দামসহ assistant | Fine-tuning, "এটি আমাদের ডেটা শেখে" | RAG, ডেটা বদলায় | "daily" | গুলিয়ে ফেলেছি |

- [ ] প্রতিটি ভুলের একটি কারণ দিন: **জানতাম না**, **গুলিয়ে ফেলেছি** বা **তাড়াহুড়ো করে পড়েছি**।
- [ ] জানতাম না: lesson-টি আবার পড়ুন। গুলিয়ে ফেলেছি: দুটিকে আলাদা করে এমন একটি লাইন লিখুন। তাড়াহুড়ো করে পড়েছি: পাঁচটি প্রশ্নে পদ্ধতিটি অনুশীলন করুন।
- [ ] দিন 1-এর 14টি task statement-এ নিজেকে আবার 1 থেকে 5 নম্বর দিন, আর আগের নম্বরের সঙ্গে মেলান।
- [ ] আগামীকালের তালিকা লিখুন: সর্বোচ্চ তিনটি বিষয়।

## Flashcards

- প্রতিটি প্রশ্নের চারটি ধাপ কী? :: চাহিদা খুঁজুন, নির্ণায়ক শব্দ খুঁজুন, যা মেলে না বাদ দিন, বেছে নিয়ে এগিয়ে যান।
- প্রতিটি প্রশ্নের জন্য কত সময়? :: প্রায় 83 সেকেন্ড। এক মিনিট ধরে পরিকল্পনা করুন।
- অনুমান করা কি উচিত? :: হ্যাঁ। ভুলের জন্য নম্বর কাটে না, আর উত্তর না দিলে তা ভুল ধরা হয়।
- Transcribe নাকি Polly? :: Transcribe কথাকে লেখা বানায়। Polly লেখাকে কথা বানায়।
- Textract নাকি Rekognition? :: Textract document পড়ে। Rekognition ছবি ও video-তে কী আছে চেনে।
- গুরুতর রোগের জন্য precision নাকি recall? :: Recall, কারণ একটি ঘটনা বাদ পড়া ব্যয়বহুল।
- ECS নাকি EKS? :: দুটিই container চালায়। ECS-এ আছে AWS-এর নিজের পরিচালনার tool, আর EKS-এ Kubernetes।
- প্রতিদিন বদলায় এমন তথ্যের জন্য RAG নাকি fine-tuning? :: RAG।
- CloudTrail নাকি Config? :: CloudTrail কাজ লিখে রাখে। Config setting লিখে রাখে।
- Macie নাকি Inspector? :: Macie S3-তে স্পর্শকাতর ডেটা খোঁজে। Inspector দুর্বল software খোঁজে।
- AgentCore Identity নাকি Policy in AgentCore? :: Identity দেখে agent কে ও তার credential। Policy ঠিক করে কোন tool call অনুমোদিত।
- কখন ML বা GenAI কোনোটিই বাছবেন না? :: যখন একটি সহজ নিয়মই দরকারি নির্ভুল ফলাফল দেয়।

## Sources

- [AIF-C01 exam guide](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/ai-practitioner-01.html)
- [In-scope services](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/aif-01-in-scope-services.html)
- [AWS Certified AI Practitioner: exam page and official practice](https://aws.amazon.com/certification/certified-ai-practitioner/)
- [Before testing: ESL +30](https://aws.amazon.com/certification/policies/before-testing/)
- [During testing](https://aws.amazon.com/certification/policies/during-testing/)
- [SageMaker Clarify](https://docs.aws.amazon.com/sagemaker/latest/dg/clarify-configure-processing-jobs.html)
- [SageMaker Model Monitor](https://docs.aws.amazon.com/sagemaker/latest/dg/model-monitor.html)
- [SageMaker Ground Truth](https://docs.aws.amazon.com/sagemaker/latest/dg/sms.html)
- [Amazon Augmented AI](https://docs.aws.amazon.com/sagemaker/latest/dg/a2i-use-augmented-ai-a2i-human-review-loops.html)
- [Amazon Bedrock Agents Classic](https://docs.aws.amazon.com/bedrock/latest/userguide/agents.html)
- [AWS Quick](https://docs.aws.amazon.com/quick/latest/userguide/what-is.html)
- [Policy in AgentCore](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/policy.html)

## Question 1

**Domain:** Fundamentals of AI and ML
**Topic:** ML techniques

একটি দোকানের কাছে customer-দের কেনাকাটার ডেটা আছে, কিন্তু কোনো label নেই। বিজ্ঞাপনের জন্য দোকানটি একই রকম আচরণের customer-দের দল খুঁজতে চায়।

কোন ML technique সবচেয়ে ভালো (BEST) মেলে?

- A. Binary classification
- B. Linear regression
- C. Forecasting
- D. Clustering

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Clustering label ছাড়া ডেটায় দল খুঁজে বের করে। Classification-এর এমন উদাহরণ লাগে যার category আগে থেকেই আছে। Regression একটি সংখ্যা অনুমান করে, যেমন দাম। Forecasting time series থেকে ভবিষ্যতের মান অনুমান করে।

</details>

## Question 2

**Domain:** Fundamentals of GenAI
**Topic:** Limits of GenAI

একজন tester একই prompt একটি foundation model-এ পাঁচবার পাঠান। পাঁচটি উত্তরই সঠিক, কিন্তু প্রতিটির ভাষা আলাদা।

এটি generative AI-এর কোন বৈশিষ্ট্য দেখায়?

- A. Hallucination
- B. Nondeterminism
- C. Limited interpretability
- D. Data leakage

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Nondeterminism মানে একই input থেকে ভিন্ন output আসতে পারে। Hallucination হলে উত্তর মিথ্যা বা বানানো হতো, কিন্তু এগুলো সঠিক। Limited interpretability মানে model কেন একটি উত্তর দিল তা বলা কঠিন। Data leakage মানে ব্যক্তিগত ডেটা বেরিয়ে আসা।

</details>

## Question 3

**Domain:** Applications of Foundation Models
**Topic:** Model customisation

একটি কোম্পানি এমন assistant চায়, যা ভেতরের policy থেকে উত্তর দেয়। Policy প্রতি সপ্তাহে বদলায়, আর প্রতিটি উত্তরে source document-এর নাম থাকতে হবে। কোম্পানি চায় update-এর পরিশ্রম সবচেয়ে কম (LEAST) হোক।

কোম্পানির কোন পদ্ধতি বেছে নেওয়া উচিত?

- A. Retrieval Augmented Generation
- B. প্রতি সপ্তাহে fine-tuning
- C. নতুন model-এর pre-training
- D. Model distillation

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** RAG-এ শুধু document update হয়, আর application কোন অংশ ব্যবহার করেছে তা দেখাতে পারে। প্রতি সপ্তাহে fine-tuning মানে বারবার training, আর model তবুও নির্ভরযোগ্যভাবে source-এর নাম বলতে পারে না। Pre-training-এ সবচেয়ে বেশি ডেটা, সময় ও টাকা লাগে। Distillation একটি ছোট model তৈরি করে, কিন্তু বর্তমান policy যোগ করে না।

</details>

## Question 4

**Domain:** Guidelines for Responsible AI
**Topic:** Detecting bias

চাকরির আবেদনের জন্য একটি model সব মিলিয়ে 93% ক্ষেত্রে সঠিক। চালুর পরে কোম্পানি জানতে পারে, 55 বছরের বেশি বয়সী আবেদনকারীদের ক্ষেত্রে এটি অনেক বেশি ভুল করে।

চালুর আগে কোন কাজে এটি ধরা পড়ার সম্ভাবনা সবচেয়ে বেশি (MOST) ছিল?

- A. সামগ্রিক accuracy আবার মাপা
- B. চাপের মধ্যে response time মাপা
- C. প্রতিটি বয়সের দলের ফলাফল তুলনা করা
- D. আবেদনকারীদের ডেটা encrypt করা

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Subgroup analysis প্রতিটি দলের ফলাফল তুলনা করে, তাই একটি দুর্বল দল ভালো গড়ের আড়ালে লুকাতে পারে না। সামগ্রিক accuracy আগে থেকেই ভালো ছিল, আর সমস্যাটি আড়াল করেছিল। Response time fairness নিয়ে কিছু বলে না। Encryption ডেটা রক্ষা করে, কিন্তু model মানুষের সঙ্গে কেমন আচরণ করে তা দেখায় না।

</details>

## Question 5

**Domain:** Security, Compliance, and Governance for AI Solutions
**Topic:** Protecting data

একটি support assistant একটি VPC-তে চলে ও Amazon Bedrock call করে। Call-গুলো public internet ব্যবহার করতে পারবে না। Model দেখার আগেই phone number mask করতে হবে।

কোন দুটি service বা feature এই চাহিদা মেটায়? (Select TWO.)

- A. AWS PrivateLink
- B. AWS Artifact
- C. Amazon SageMaker Model Cards
- D. Amazon Bedrock Guardrails
- E. AWS CloudTrail

<details>
<summary>Answer</summary>

**Answer:** A, D

**Explanation:** AWS PrivateLink VPC-কে Amazon Bedrock পর্যন্ত একটি private পথ দেয়, আর guardrail-এর sensitive information filter phone number mask করে। Artifact AWS-এর compliance নথি দেয়। Model Cards একটি model-এর নথি রাখে। CloudTrail লিখে রাখে কে API call করেছে, কিন্তু network-এর পথ বা content কোনোটিই বদলায় না।

</details>
