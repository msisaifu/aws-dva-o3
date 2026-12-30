# দিন 30: হালকা review ও প্রস্তুতির সিদ্ধান্ত

**Domain:** All domains

আজ নতুন কিছু নেই। যা জানেন একবার দেখবেন, exam দেবেন কি না ঠিক করবেন, আর ব্যবহারিক বিষয়গুলো যাচাই করবেন। তারপর বিশ্রাম। আরেকটি অধ্যায়ের চেয়ে সতেজ মাথা বেশি নম্বর আনে।

## Objectives

- [ ] প্রতিটি domain-এর একটি ছোট recall sheet মুখে মুখে দেখা
- [ ] স্পষ্ট নিয়ম দিয়ে ঠিক করা: exam দেব, নাকি অপেক্ষা করব
- [ ] Appointment, ID, আর জায়গা বা computer যাচাই করা
- [ ] সময়মতো পড়া থামিয়ে ঘুমানো

## Core concepts

### আজকের পরিকল্পনা

```flow
**40 মিনিট:** পাঁচটি recall sheet, মুখে ও নোট ছাড়া
**20 মিনিট:** গতকালের তালিকার তিনটি বিষয়
**10 মিনিট:** প্রস্তুতির সিদ্ধান্ত
**15 মিনিট:** ব্যবহারিক checklist
**তারপর থামুন।** Exam-এর আগের সন্ধ্যায় ভারী পড়া নয়
```

### Domain 1: AI ও ML (20%)

- **কোনটি কার ভেতরে:** AI-এর ভেতরে ML, ML-এর ভেতরে deep learning, আর আজকের GenAI deep learning-এর ওপর তৈরি। Agentic AI model দিয়ে পরিকল্পনা ও কাজ করে।
- **Learning:** supervised-এর label লাগে, unsupervised pattern খোঁজে, reinforcement learning পুরস্কার ব্যবহার করে।
- **Technique:** classification দেয় category, regression সংখ্যা, clustering দল।
- **Inference:** real-time, batch, asynchronous, serverless।
- **AI নয়:** যখন একটি নিয়মই নির্ভুল ফলাফল দেয়, বা লাভ খরচের চেয়ে কম।
- **Pipeline:** লক্ষ্য, ডেটা, প্রস্তুতি, training, evaluation, deployment, monitoring, re-training।
- **Metric:** ভুল সতর্কতা ব্যয়বহুল হলে precision, বাদ পড়া ব্যয়বহুল হলে recall, ভারসাম্যের জন্য F1। Business: ROI, cost per user, customer feedback।

### Domain 2: GenAI (24%)

- **Token:** যে এককে model পড়ে, লেখে ও bill হয়। **Embedding:** অর্থ বহন করে এমন সংখ্যা। **Chunking:** document টুকরা করা।
- **Model:** লেখার জন্য transformer-based LLM, ছবির জন্য diffusion model, কয়েক ধরনের input বা output-এর জন্য multi-modal model।
- **Context engineering:** context window-এ কী যাবে তা বেছে নেওয়া।
- **Agent:** একটি লক্ষ্য, tool, memory ও orchestration। **MCP:** agent-কে বাইরের system-এর সঙ্গে যুক্ত করার একটি standard উপায়।
- **যাতে ভালো:** মানিয়ে নেওয়া, কথোপকথন, content। **যাতে দুর্বল:** সত্যতা, একই ফল বারবার দেওয়া, নিজের ব্যাখ্যা।
- **AWS:** Bedrock (API দিয়ে model), SageMaker AI (বেশি নিয়ন্ত্রণ), JumpStart (তৈরি model), Nova (Amazon-এর model), Quick (business user), Kiro (developer), Strands Agents (agent বানানো), AgentCore (agent চালানো)।
- **খরচ:** token প্রতি দাম, provisioned throughput, বা অপেক্ষা করতে পারে এমন কাজের জন্য batch।

### Domain 3: Foundation model-এর প্রয়োগ (28%)

- **Model বাছুন এগুলো দেখে:** cost, modality, latency, ভাষা, আকার, customisation, input ও output-এর দৈর্ঘ্য।
- **পরিশ্রমের ক্রম:** prompt, RAG, fine-tuning, pre-training। Distillation বড় model থেকে ছোট model বানায়।
- **RAG:** chunk, embed, জমা রাখা, খোঁজা, prompt-এ যোগ করা, উত্তর। Vector store: OpenSearch Service, Aurora, Neptune, RDS for PostgreSQL।
- **Prompt:** instruction, context, input, output format। Zero-shot, few-shot, chain-of-thought, template।
- **ঝুঁকি:** exposure, poisoning, hijacking, jailbreaking।
- **Fine-tuning-এর ডেটা:** বাছাই করা, label করা, প্রতিনিধিত্বমূলক। **RLHF** মানুষের মূল্যায়ন ব্যবহার করে।
- **Evaluation:** মানুষ, benchmark, Bedrock Model Evaluation। সারাংশের জন্য ROUGE, অনুবাদের জন্য BLEU, অর্থের জন্য BERTScore।

### Domain 4: Responsible AI (14%)

- **বৈশিষ্ট্য:** fairness, inclusivity, robustness, safety, veracity (সত্যবাদিতা)।
- **ভালো ডেটা:** সবাইকে নিয়ে, বৈচিত্র্যময়, ভারসাম্যপূর্ণ, বাছাই করা উৎস থেকে।
- **Bias** কোনো দলের প্রতি অন্যায় করতে পারে। বেশি bias মানে প্রায়ই underfitting, বেশি variance মানে overfitting।
- **আইনি ঝুঁকি:** intellectual property-র দাবি, bias-যুক্ত output, আস্থা হারানো, user-এর ক্ষতি, hallucination।
- **সমস্যা খুঁজুন:** subgroup analysis, label quality, human audit।
- **Transparency:** SageMaker Model Cards। সহজ model ব্যাখ্যা করা সহজ, তবে ফল কিছুটা কম ভালো হতে পারে।
- **Sustainability:** কাজটি করতে পারে এমন সবচেয়ে ছোট model।

### Domain 5: Security ও governance (14%)

- **Access:** least privilege-সহ IAM role। **Encryption:** AWS KMS। **Private পথ:** AWS PrivateLink। **Secret:** AWS Secrets Manager। **S3-তে স্পর্শকাতর ডেটা:** Amazon Macie।
- **Agent:** পরিচয় ও credential-এর জন্য AgentCore Identity, অনুমোদিত tool call-এর জন্য Policy in AgentCore।
- **Content:** Amazon Bedrock Guardrails।
- **সত্যতা:** RAG grounding, output validation, confidence score, source citation।
- **প্রমাণ:** CloudTrail (কে), Config (setting), Inspector (vulnerability), Artifact (AWS-এর report), Trusted Advisor (সুপারিশ), Well-Architected Tool (design review)।
- **Scoping matrix:** 1 consumer app, 2 enterprise app, 3 pre-trained, 4 fine-tuned, 5 self-trained।

### Exam দেবেন, নাকি অপেক্ষা করবেন?

পাঁচটি লক্ষণ যাচাই করুন:

- [ ] আগে না দেখা প্রশ্নে, timer দিয়ে, অন্তত 80% পেয়েছি।
- [ ] প্রতিটি domain-এ অন্তত 70% পেয়েছি।
- [ ] Exam guide-এর প্রতিটি শব্দ এক-দুই বাক্যে ব্যাখ্যা করতে পারি।
- [ ] Error log-এর প্রতিটি ভুল option কেন ভুল, বলতে পারি।
- [ ] শেষে তাড়াহুড়ো না করে সময়মতো practice শেষ করেছি।

| আপনার ফলাফল | সিদ্ধান্ত |
| --- | --- |
| **পাঁচটিই** সত্য | Exam দিন। নিখুঁত অনুভূতির অপেক্ষা করবেন না |
| **একটি বা দুটি** বাদ আছে | 3 থেকে 7 দিন অপেক্ষা করুন। শুধু ওই ঘাটতি নিয়ে কাজ করুন, তারপর আবার যাচাই করুন |
| **তিনটি বা তার বেশি** বাদ আছে | দুই সপ্তাহ অপেক্ষা করুন। Review-এর দিন 14, 22 ও 29 আবার করুন |

এটি পড়াশোনার একটি নিয়ম, AWS-এর নিয়ম নয়। Exam-এ শুধু মোট নম্বর গোনা হয়: 1,000-এর মধ্যে 700। প্রতিটি domain-এ আলাদা করে পাস করতে হয় না, তবে দুর্বল domain এমন নম্বর হারায় যা অন্য কোথাও লাগত।

তারিখ ভুল হলে যা হারাবেন:

- Appointment-এর **24 ঘণ্টা** আগে পর্যন্ত তারিখ বদলাতে বা বাতিল করতে পারেন, আর প্রতিটি appointment **দুবার** বদলানো যায়।
- পাস না করলে **14 দিন** অপেক্ষা করতে হয়, আর আবার পুরো দাম দিতে হয়।

### ব্যবহারিক checklist

Exam দেওয়ার দুই উপায়ের জন্যই:

- [ ] Confirmation email-এ তারিখ, সময় ও **time zone** দেখুন।
- [ ] ID-র নামের প্রথম ও শেষ অংশ ও জন্মতারিখ AWS Certification account-এর সঙ্গে মেলান। এগুলো মিলতে হবে।
- [ ] **আসল**, মেয়াদ আছে এমন ID প্রস্তুত রাখুন। Photocopy ও digital ID চলে না।
- [ ] ESL +30 চেয়ে থাকলে appointment-এ তা দেখাচ্ছে কি না দেখুন। তখন exam হওয়ার কথা 120 মিনিটের।

Test centre-এ:

- [ ] **দুটি** ID নিন, অন্তত একটি primary ID, যেমন passport।
- [ ] 15 থেকে 30 মিনিট আগে পৌঁছান। আপনার জিনিসপত্র exam-এর ঘরের বাইরে থাকবে।
- [ ] অনির্ধারিত বিরতি নিতে পারেন, তবে ঘড়ি চলতেই থাকে।

Online-এ:

- [ ] **একই computer ও network**-এ system test চালান, এক দিন আগে ও exam-এর দিন আবার।
- [ ] একটি আলাদা ঘর, একটি webcam ও একটি primary ID প্রস্তুত রাখুন।
- [ ] 30 মিনিট আগে পর্যন্ত check-in শুরু করতে পারেন। 15 মিনিটের বেশি দেরি হলে appointment ও fee দুটিই হারাবেন।
- [ ] আগে toilet সেরে নিন। Camera-র সামনে থেকে সরা যাবে না, আর কোনো বিরতি নেই।

### Exam-এর সময়, আর তার পরে

- Code of conduct মেনে নিতে 5 মিনিট পান। না মানলে exam শেষ হয়ে যায়।
- গতকালের পদ্ধতি ব্যবহার করুন: চাহিদা, নির্ণায়ক শব্দ, যে option মেলে না।
- প্রতিটি প্রশ্নের উত্তর দিন। সন্দেহেরগুলো flag করুন, আর review screen ব্যবহার করুন।
- পাঁচ কার্যদিবসের মধ্যে ফলাফল আপনার AWS Certification account-এ আসে। Certification-এর মেয়াদ তিন বছর।

## Exam traps and keywords

| প্রশ্নে যা দেখবেন | যা ভাববেন |
| --- | --- |
| "Quickly, without ML skills" | তৈরি AI service, বা Amazon Bedrock |
| "Missed cases are dangerous" | Recall |
| "Company documents that change" | RAG |
| "A few examples in the prompt" | Few-shot prompting |
| "Regulator wants to know why" | ব্যাখ্যা করা যায় এমন model |
| "Block harmful content" | Amazon Bedrock Guardrails |
| "Who called the API" | AWS CloudTrail |

- **ফাঁদ: আজ নতুন কিছু শেখা।** এতে জানা জিনিস সরে যায়, আর আপনি ঘাবড়ে যান।
- **ফাঁদ: আগে দেখা প্রশ্ন গোনা।** মনে থাকা প্রশ্নে 95% তেমন কিছু বলে না। শুধু নতুন প্রশ্ন গোনা যায়।
- **ফাঁদ: 100%-এর অপেক্ষা।** আপনার লাগবে 700 নম্বর, সবগুলো নয়।

## Hands-on lab

কাগজে শেষ একবার, 20 মিনিট:

- [ ] একটি সাদা কাগজে পাঁচটি domain ও তাদের weight মন থেকে লিখুন।
- [ ] প্রতিটি domain-এর নিচে পাঁচটি শব্দ বা service লিখুন, প্রতিটির জন্য আধা বাক্য।
- [ ] Recall sheet-এর সঙ্গে মেলান, আর যা বাদ পড়েছে অন্য রঙে যোগ করুন।
- [ ] সাত মিনিটের timer দিয়ে নিচের পাঁচটি প্রশ্নের উত্তর দিন।
- [ ] Table দেখে সিদ্ধান্ত নিন, আর তারিখসহ লিখে রাখুন।

Weight-এর নমুনা উত্তর: 20% AI ও ML, 24% GenAI, 28% foundation model-এর প্রয়োগ, 14% responsible AI, 14% security, compliance ও governance।

## Flashcards

- কতটি প্রশ্ন, আর কত সময়? :: 90 মিনিটে 65টি প্রশ্ন। এর মধ্যে 50টির নম্বর গোনা হয়।
- পাস নম্বর কত? :: 100 থেকে 1,000-এর scale-এ 700।
- প্রতিটি domain-এ কি পাস করতে হয়? :: না, শুধু পুরো exam-এ।
- কোন domain-এর weight সবচেয়ে বেশি? :: Applications of Foundation Models, 28%।
- Token কী? :: লেখার যে এককে model পড়ে, লেখে ও bill হয়।
- MCP কীসের জন্য? :: এটি standard উপায়ে agent-কে বাইরের system-এর সঙ্গে যুক্ত করে।
- Model customise করার পরিশ্রমের ক্রম কী? :: Prompt, RAG, fine-tuning, pre-training।
- Veracity মানে কী? :: Model যা বলে তার সত্যতা।
- Few-shot মানে কী? :: Prompt-এ কয়েকটি উদাহরণ থাকে।
- কত দেরিতে exam-এর তারিখ বদলানো যায়? :: Appointment-এর 24 ঘণ্টা আগে পর্যন্ত।
- পাস না করলে কত দিন অপেক্ষা? :: 14 দিন।
- Test centre-এ কী লাগে? :: দুটি ID, অন্তত একটি primary, নাম AWS Certification account-এর মতো।

## Sources

- [AIF-C01 exam guide](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/ai-practitioner-01.html)
- [AWS Certified AI Practitioner: exam page](https://aws.amazon.com/certification/certified-ai-practitioner/)
- [Before testing: scheduling and rescheduling](https://aws.amazon.com/certification/policies/before-testing/)
- [During testing: ID, check-in and rules](https://aws.amazon.com/certification/policies/during-testing/)
- [After testing: results and retakes](https://aws.amazon.com/certification/policies/after-testing/)
- [Generative AI Security Scoping Matrix](https://aws.amazon.com/ai/generative-ai/security/scoping-matrix/)
- [Policy in AgentCore](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/policy.html)
- [AgentCore Identity](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/identity.html)
- [SageMaker Model Cards](https://docs.aws.amazon.com/sagemaker/latest/dg/model-cards.html)

## Question 1

**Domain:** Fundamentals of AI and ML
**Topic:** Inference types

একটি শহরের library নিজের একটি ছোট model host করে, যা library-র web page-এ বইয়ের পরামর্শ দেয়। Request আসে অল্প সময়ের জন্য একসঙ্গে, তারপর অনেক ঘণ্টা কিছুই আসে না। পাঠকেরা page-এ ফলের জন্য অপেক্ষা করেন, তবে প্রথম উত্তর ধীর হলেও চলে। Library অলস সময়ের জন্য টাকা দিতে চায় না।

কোন inference option সবচেয়ে ভালো (BEST) মানায়?

- A. Real-time inference
- B. Batch inference
- C. Serverless inference
- D. Asynchronous inference

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Serverless inference শুধু request আসার সময় capacity ব্যবহার করে, আর যে অনিয়মিত traffic-এ প্রথম উত্তর ধীর হলেও চলে, সেখানে মানায়। Real-time endpoint অপেক্ষার সময়েও টাকা নেয়। Batch inference এক job-এ পুরো data set process করে, একেকজন দর্শকের request নয়। Asynchronous inference বড় বা ধীর request-কে queue-এ রাখে, অথচ এগুলো ছোট, আর পাঠকেরা অপেক্ষা করেন।

</details>

## Question 2

**Domain:** Fundamentals of GenAI
**Topic:** Token-based pricing

একটি কোম্পানি Amazon Bedrock-এর একটি model-এর জন্য token হিসেবে দাম দেয়। প্রতিটি request-এ দশ page লেখা থাকে, যদিও দরকার মাত্র এক page। কোম্পানি প্রতিটি request-এর খরচ কমাতে চায়।

কোন কাজটি সবচেয়ে সরাসরি (MOST) সাহায্য করে?

- A. শুধু দরকারি page-টি পাঠানো
- B. Temperature বাড়ানো
- C. নির্দেশ আরও বিস্তারিত লেখা
- D. একই request দুবার পাঠিয়ে তুলনা করা

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Input token-এর দাম দিতে হয়, তাই কম লেখা মানে প্রতিটি request-এ কম খরচ। Temperature বদলায় উত্তর কতটা বিচিত্র হবে, token-এর দাম নয়। লম্বা নির্দেশ token বাড়ায়। Request দুবার পাঠালে খরচ দ্বিগুণ হয়।

</details>

## Question 3

**Domain:** Applications of Foundation Models
**Topic:** Prompt techniques

একটি team চায় model তাদের নিজেদের category-তে email ভাগ করুক। Team prompt-এ চারটি নমুনা email ও তাদের সঠিক category লেখে। তারা model train করে না।

Team কোন technique ব্যবহার করে?

- A. Zero-shot prompting
- B. Few-shot prompting
- C. Fine-tuning
- D. Continuous pre-training

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Few-shot prompting prompt-এ কয়েকটি উদাহরণ রাখে। Zero-shot prompting-এ কোনো উদাহরণ থাকত না। Fine-tuning ও continuous pre-training দুটিই training দিয়ে model বদলায়, যা এই team করে না।

</details>

## Question 4

**Domain:** Guidelines for Responsible AI
**Topic:** Data set characteristics

একটি team গাছের রোগ চেনার model train করতে 10,000টি ছবি সংগ্রহ করে। ছবিগুলো বিশ্বস্ত প্রতিষ্ঠান থেকে আসে, আর তাতে অনেক অঞ্চল, ঋতু ও গাছের ধরন আছে। 9,800টি ছবিতে সুস্থ গাছ, আর 200টিতে অসুস্থ গাছ।

ভালো data set-এর কোন বৈশিষ্ট্যটি এখানে নেই?

- A. Curated sources
- B. Diversity
- C. Unlabelled data
- D. Balance

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Balanced data set-এ প্রতিটি class-এর যথেষ্ট উদাহরণ থাকে, আর এখানে অসুস্থ গাছ মাত্র 2%। ছবিগুলো বিশ্বস্ত প্রতিষ্ঠান থেকে আসে, তাই উৎস বাছাই করা। অনেক অঞ্চল, ঋতু ও গাছের ধরন আছে, তাই ডেটা বৈচিত্র্যময়। Label না থাকা ভালো data set-এর বৈশিষ্ট্য নয়, আর ছবিগুলো আগেই সুস্থ ও অসুস্থ হিসেবে ভাগ করা।

</details>

## Question 5

**Domain:** Security, Compliance, and Governance for AI Solutions
**Topic:** Governance services

একটি company কয়েকটি Amazon S3 bucket-এ training data রাখে। প্রতিটি bucket-এর setting সময়ের সঙ্গে কীভাবে বদলেছে, তা সে দেখতে চায়। Public access বন্ধ রাখার একটি নিয়ম প্রতিটি bucket মানছে কি না, তা-ও নিজে থেকে যাচাই করতে চায়।

কোন AWS service এই চাহিদা মেটায়?

- A. AWS CloudTrail
- B. AWS Config
- C. AWS Artifact
- D. Amazon Macie

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** AWS Config সময়ের সঙ্গে resource-এর setting লিখে রাখে, আর সেগুলো নিয়মের সঙ্গে মেলায়। CloudTrail লিখে রাখে কে কখন API call করেছে, কিন্তু setting-কে নিয়মের সঙ্গে মেলায় না। Artifact AWS-এর নিজের compliance report দেয়। Macie Amazon S3-তে স্পর্শকাতর ডেটা খোঁজে, bucket-এর সব setting-এর ইতিহাস রাখে না।

</details>
