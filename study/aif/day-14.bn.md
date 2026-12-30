# দিন 14: সপ্তাহ 2-এর পুনরালোচনা: Domain 1 ও 2

**Domain:** Fundamentals of GenAI (24%)

আজ নতুন কিছু নেই। Domain 1 ও 2 মিলে পরীক্ষার নম্বরের 44%। আপনি স্মৃতি থেকে দুটি recall sheet আবার বানাবেন, একরকম দেখতে term-গুলো আলাদা করবেন, আর সপ্তাহ 3-এর আগে কোন বিষয়ে এখনো কাজ বাকি তা খুঁজে বের করবেন।

## Objectives

- [ ] Notes ছাড়াই Domain 1 ও 2-এর recall sheet আবার বানানো
- [ ] সহজে গুলিয়ে যায় এমন service ও term আলাদা করা
- [ ] দিন 1–13-এর practice question আবার করে অন্তত 70% পাওয়া
- [ ] প্রতিটি ভুলের কারণ লিখে রাখা
- [ ] আবার পড়ার জন্য সর্বোচ্চ তিনটি বিষয় বেছে নেওয়া

## Core concepts

### আজকের পরিকল্পনা

```flow
**মনে করুন**: স্মৃতি থেকে দুটি খালি পাতা ভরুন, প্রতিটিতে 10 মিনিট
**মেলান**: নিচের sheet-এর সঙ্গে তুলনা করে ফাঁকগুলো চিহ্নিত করুন
**তুলনা করুন**: প্রতিটি table-এর একটি column ঢেকে পার্থক্যটি বলুন
**আবার করুন**: practice question-গুলোর উত্তর আবার দিন
**সিদ্ধান্ত নিন**: 70% বা বেশি হলে সপ্তাহ 3-এ যান | 70%-এর কম হলে আগে সবচেয়ে দুর্বল তিনটি বিষয় আবার পড়ুন
```

মনে করা পড়ার চেয়ে কঠিন, আর সেজন্যই এটি কাজ করে। আজ যে ফাঁক খুঁজে পাবেন, পরীক্ষায় সেই প্রশ্নটিই আপনি জিততে পারেন।

### Recall sheet: Domain 1, AI ও ML (20%)

| বিষয় | যা মনে রাখবেন | দিন |
| --- | --- | ---: |
| কোনটি কার ভেতরে | AI-এর ভেতরে ML, ML-এর ভেতরে deep learning। GenAI deep learning-এর ওপর তৈরি, আর content বানায়। Agentic AI পরিকল্পনা করে ও কাজ করে। | 2 |
| Training ও inferencing | Training pattern শেখে। Inferencing নতুন ডেটায় তা ব্যবহার করে। | 2 |
| ডেটা | Labelled বা unlabelled, structured বা unstructured, tabular, time-series, image, text | 3 |
| Learning-এর ধরন | Supervised: label। Unsupervised: দল খুঁজে পায়। Reinforcement: পুরস্কার। | 3 |
| Inference-এর ধরন | Real-time, serverless, asynchronous ও batch | 3 |
| Technique | Regression: একটি সংখ্যা। Classification: জানা category। Clustering: অজানা দল। | 4 |
| কখন AI নয় | হুবহু সঠিক ফল দরকার, সহজ নিয়মই যথেষ্ট, বা লাভের চেয়ে খরচ বেশি | 4 |
| তৈরি AI service | Transcribe, Polly, Translate, Comprehend, Lex, Rekognition, Textract, Personalize | 5 |
| Lifecycle | লক্ষ্য, ডেটা, feature, training, tuning, evaluation, deployment, monitoring, re-training | 6 |
| MLOps | Production-এ পুনরাবৃত্তিযোগ্য, নথিবদ্ধ ও monitor করা ML | 6 |
| Fit | Overfitting: training data-তে ভালো, নতুন ডেটায় খারাপ। Underfitting: দুটিতেই খারাপ। | 7 |
| Metric | কিছু বাদ পড়া ক্ষতিকর: recall। ভুল সংকেত ক্ষতিকর: precision। দুটিই গুরুত্বপূর্ণ: F1। | 7 |

### Recall sheet: Domain 2, GenAI (24%)

| বিষয় | যা মনে রাখবেন | দিন |
| --- | --- | ---: |
| মূল উপাদান | Token হলো text-এর টুকরো, chunk হলো document-এর একটি অংশ, আর embedding হলো এমন vector যা অর্থ প্রকাশ করে | 8 |
| Model | LLM: text। Multi-modal: কয়েক ধরনের content। Diffusion: ছবি বা video বানায়। | 8 |
| Lifecycle | Data selection, model selection, pre-training, fine-tuning, evaluation, deployment, feedback | 9 |
| Token pricing | Input ও output দুটিরই দাম দিতে হয়। লম্বা উত্তরে খরচ ও সময় বেশি। | 9 |
| Context engineering | Model কী দেখবে তা বাছা: নির্দেশ, history, document, tool, memory | 10 |
| Agent | লক্ষ্য, tool, memory, orchestration। MCP হলো বাইরের system-এর সঙ্গে যুক্ত করার open standard। | 10 |
| শক্তি | মানিয়ে নেয়, দ্রুত সাড়া দেয়, কথা বলতে পারে, content বানায় | 11 |
| সীমাবদ্ধতা | Hallucination, limited interpretability, inaccuracy, nondeterminism | 11 |
| ব্যবসায়িক মূল্য | ROI, efficiency, conversion rate, average revenue per user, customer lifetime value | 11 |
| AWS service | ব্যবহার: Quick, Kiro, Transform। বানানো: Bedrock, AgentCore, Strands। নিয়ন্ত্রণ: SageMaker AI, JumpStart। | 12 |
| খরচ ও অবস্থান | On-demand, batch বা Provisioned Throughput। In-Region, geographic বা global। | 13 |

### যেসব term সহজে গুলিয়ে যায়

| জোড়া | পার্থক্য |
| --- | --- |
| Classification ও clustering | Classification জানা category ব্যবহার করে। Clustering নতুন দল আবিষ্কার করে। |
| Precision ও recall | Precision দেখে কয়টি সংকেত সঠিক ছিল। Recall দেখে আসল ঘটনার কয়টি ধরা পড়েছে। |
| Asynchronous ও batch inference | Asynchronous: একেকটি বড় request queue-এ অপেক্ষা করে। Batch: পুরো data set-এর জন্য একটি job। |
| Real-time ও serverless inference | Real-time: সব সময় চালু, স্থির traffic-এর জন্য। Serverless: অনিয়মিত traffic-এর জন্য, যেখানে প্রথম উত্তর ধীর হলেও চলে। |
| Chunking ও tokenisation | Chunking document-কে অংশে ভাগ করে। Tokenisation model-এর জন্য text-কে টুকরো করে। |
| Pre-training ও fine-tuning | Pre-training বিপুল ডেটা থেকে সাধারণ জ্ঞান গড়ে। Fine-tuning ছোট data set দিয়ে model মানিয়ে নেয়। |
| Hallucination ও nondeterminism | প্রথমটি মিথ্যা। দ্বিতীয়টি শুধু বদলায়, আর প্রতিটি উত্তরই সঠিক হতে পারে। |
| Generative AI ও agentic AI | একটি content বানায়। অন্যটি tool দিয়ে লক্ষ্যের দিকে ধাপে ধাপে এগোয়। |
| Model metric ও business metric | Model metric মাপে output। Business metric মাপে company-র লাভ। |

### যেসব service সহজে গুলিয়ে যায়

| জোড়া | পার্থক্য |
| --- | --- |
| Transcribe ও Polly | কথা থেকে text, আর text থেকে কথা |
| Textract ও Rekognition | Document ও form, আর দৃশ্য, বস্তু ও মুখ |
| Lex ও Comprehend | Lex কথোপকথন চালায়। Comprehend আগে থেকে থাকা text বিশ্লেষণ করে। |
| Bedrock ও SageMaker AI | Server ছাড়া তৈরি foundation model, আর নিজের model-এর ওপর পূর্ণ নিয়ন্ত্রণ |
| Bedrock ও Nova | Bedrock হলো service। Nova তার ভেতরের একটি model পরিবার। |
| Bedrock ও JumpStart | Bedrock সাধারণত token হিসাবে দাম নেয়। JumpStart-এর model আপনার account-এর endpoint-এ চলে। |
| Strands Agents ও AgentCore | Agent লেখার library, আর তা চালানোর platform |
| Kiro ও AWS Transform | দৈনন্দিন development, আর বড় পুরোনো system সরানো বা আধুনিক করা |
| Quick ও Kiro | ব্যবসার user, আর developer |

### কোন ধরনের সমাধান?

```flow
হুবহু কোনো নিয়ম আছে, বা ফল কি সব সময় একই হতে হবে?
**হ্যাঁ**: সাধারণ code | **না**: পরের প্রশ্ন
কোনো তৈরি AI service কি কাজটি করে?
**হ্যাঁ**: সেটিই ব্যবহার করুন, যেমন Transcribe বা Textract | **না**: পরের প্রশ্ন
কাজটি কি লেখা, সারাংশ করা বা কথা বলা?
**হ্যাঁ**: Amazon Bedrock-এ একটি foundation model | **না**: SageMaker AI দিয়ে নিজের prediction
```

এটি সহজ পরিস্থিতির জন্য একটি নির্দেশিকা। কোনো কঠোর শর্ত, যেমন প্রতিটি সিদ্ধান্তের ব্যাখ্যা, উত্তর বদলে দিতে পারে।

## Exam traps and keywords

ডান column ঢেকে নিজেকে পরীক্ষা করুন।

| প্রশ্নে যা দেখবেন | যা ভাববেন |
| --- | --- |
| "Labelled historical data" | Supervised learning |
| "Must find every sick patient" | Recall |
| "Fixed formula, same result every time" | AI নয় |
| "Extract fields from scanned forms" | Amazon Textract |
| "Search by meaning, not by exact words" | Embeddings |
| "Connect agents to external systems in a standard way" | MCP |
| "Confident but false" | Hallucination |
| "Many foundation models, no servers" | Amazon Bedrock |
| "Not urgent, large volume, lowest cost" | Batch inference |
| "Processing must stay in the EU" | Geographic cross-Region inference |

- **ফাঁদ: দুটি option-ই কাজ করবে।** যে শব্দে সিদ্ধান্ত হয় তা খুঁজুন: LEAST effort, LOWEST cost, "no ML skills", "explain each decision"।
- **ফাঁদ: সবচেয়ে শক্তিশালী option।** পরীক্ষায় সাধারণত সব শর্ত পূরণ করে এমন সবচেয়ে সরল option-টিই সঠিক।
- **ফাঁদ: পুরোনো নাম।** পুরোনো course-এ Amazon Q, Agents for Amazon Bedrock ও QuickSight আছে। এগুলোর জায়গায় কী এসেছে, তা দিন 12-তে আছে।

## Hands-on lab

আজ নতুন কোনো lab নেই। প্রায় 90 মিনিট সময় রাখুন।

- [ ] দুটি খালি পাতা নিন। ওপরে "Domain 1" ও "Domain 2" লিখুন, আর প্রতিটি 10 মিনিটে স্মৃতি থেকে ভরুন।
- [ ] ওপরের recall sheet-এর সঙ্গে মেলান। যা বাদ পড়েছে, অন্য রঙে যোগ করুন।
- [ ] দুটি তুলনার table-এর ডান column ঢেকে রাখুন। প্রতিটি পার্থক্য এক বাক্যে জোরে বলুন।
- [ ] Notes ছাড়া দিন 1–13-এর প্রতিটি থেকে দুটি practice question আবার করুন। প্রথমবার যেগুলো ভুল হয়েছিল, সেগুলো দিয়ে শুরু করুন। মোট 26টি প্রশ্ন, তাই 70% মানে অন্তত 19টি সঠিক উত্তর। বাকিগুলো অন্য কোনো ফাঁকা আধা ঘণ্টার জন্য রাখুন।
- [ ] প্রতিটি ভুল একটি কারণসহ error log-এ লিখুন:

| কারণ | উদাহরণ | কী করবেন |
| --- | --- | --- |
| জানতাম না | Diffusion model কী, তা কখনো শেখা হয়নি | ওই অংশ আবার পড়ুন ও একটি flashcard বানান |
| গুলিয়ে ফেলেছি | Lex বেছেছেন, দরকার ছিল Comprehend | দুটিকে আলাদা করে এমন একটি বাক্য লিখুন |
| একটি শব্দ চোখ এড়িয়েছে | "Without managing servers" খেয়াল করেননি | Option পড়ার আগে শর্তগুলো চিহ্নিত করুন |
| ভাগ্যে মিলেছে | আন্দাজে উত্তর দিয়েছেন | এটিকেও ভুল ধরুন |

- [ ] দিন 1-এর task statement 1.1 থেকে 2.3-এ নিজেকে আবার 1 থেকে 5 নম্বর দিন, আর আগের নম্বরের সঙ্গে মেলান।
- [ ] সর্বোচ্চ তিনটি দুর্বল বিষয় বাছুন। প্রতিটির lesson আবার পড়ুন, তারপর কাউকে, বা একটি খালি চেয়ারকে, বুঝিয়ে বলুন।
- [ ] নিচের ছোট মিশ্র সমস্যাটি সমাধান করুন, তারপর উত্তর মেলান।

**মিশ্র সমস্যা।** একটি model 1,000টি যন্ত্রাংশ পরীক্ষা করে। তার 100টি সত্যিই ত্রুটিপূর্ণ। Model 50টিকে ত্রুটিপূর্ণ বলে, যার 40টি সত্যিই তাই। Company কর্মীদের জন্য কথায় বলা সতর্কবার্তা চায়, আর এমন একটি chat assistant চায় যা মেরামতের manual বুঝিয়ে দেয়। Precision ও recall কত? ত্রুটিপূর্ণ যন্ত্রাংশ বিপজ্জনক হলে model-টি কি যথেষ্ট ভালো? দুটি চাওয়ার জন্য কোন AWS service মানায়?

**নমুনা উত্তর।** Precision হলো 40 ÷ 50 = **80%**। Recall হলো 40 ÷ 100 = **40%**। Model-টি 100টি ত্রুটিপূর্ণ যন্ত্রাংশের 60টিই ধরতে পারে না, তাই যেখানে বাদ পড়া বিপজ্জনক সেখানে এটি যথেষ্ট ভালো নয়। Amazon Polly সতর্কবার্তার text-কে কথায় রূপ দেয়। Knowledge base-সহ Amazon Bedrock manual থেকে প্রশ্নের উত্তর দেয়।

> **যাচাই:** 70% বা বেশি হলে সপ্তাহ 3 শুরু করুন। কম হলে আপনার তিনটি বিষয়ে আরও একদিন দিন। পরের domain-গুলো এই দুটির ওপর দাঁড়িয়ে।

## Flashcards

- Classification ও clustering-এর পার্থক্য কী? :: Classification জানা category ও labelled data ব্যবহার করে। Clustering unlabelled data-তে অজানা দল খুঁজে পায়।
- কখন precision-এর চেয়ে recall বেশি গুরুত্বপূর্ণ? :: যখন ভুল সংকেতের চেয়ে একটি ঘটনা বাদ পড়া বেশি খারাপ।
- Queue-এ অপেক্ষা করতে পারে এমন বড় request-এ কোন inference মানায়? :: Asynchronous inference।
- Overfitting কী? :: Model training data-তে ভালো, কিন্তু নতুন ডেটায় খারাপ।
- কখন AI ব্যবহার করবেন না? :: যখন জানা নিয়ম থেকে হুবহু সঠিক ফল দরকার, বা লাভের চেয়ে খরচ বেশি।
- Embedding কী? :: এমন vector, যা text বা অন্য content-এর অর্থ প্রকাশ করে।
- MCP কী করে? :: আদর্শ একটি উপায়ে agent-কে বাইরের tool ও ডেটার সঙ্গে যুক্ত করে।
- Foundation model lifecycle-এর কোন ধাপে সবচেয়ে সাধারণ ডেটা লাগে? :: Pre-training।
- Review-এর মনোভাব জানতে Amazon Comprehend নাকি Amazon Lex? :: Comprehend, কারণ এটি আগে থেকে থাকা text বিশ্লেষণ করে।
- অনেক user-এর জন্য agent চালাতে Strands Agents নাকি AgentCore? :: AgentCore।
- কোন AWS service server ছাড়াই কয়েকটি company-র foundation model দেয়? :: Amazon Bedrock।
- অনিয়মিত traffic-এ কোন pricing মানায়? :: On-demand, token-based pricing।

## Sources

- [Exam guide: Fundamentals of AI and ML](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/ai-practitioner-01-domain1.html)
- [Exam guide: Fundamentals of GenAI](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/ai-practitioner-01-domain2.html)
- [Exam guide: in-scope services](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/aif-01-in-scope-services.html)
- [SageMaker AI inference options](https://docs.aws.amazon.com/sagemaker/latest/dg/deploy-model-options.html)
- [Choosing a generative AI service](https://docs.aws.amazon.com/decision-guides/latest/generative-ai-on-aws-how-to-choose/guide.html)
- [Cross-Region inference](https://docs.aws.amazon.com/bedrock/latest/userguide/cross-region-inference.html)

## Question 1

**Domain:** Fundamentals of AI and ML
**Topic:** Learning types

একটি গুদামের robot তাকে পৌঁছানোর নানা পথ চেষ্টা করে। দ্রুত পৌঁছে দিলে সে point পায়, আর ধাক্কা লাগলে point হারায়। অনেকবার চেষ্টার পর সে আরও ভালো পথ বাছে।

এটি কোন ধরনের learning?

- A. Supervised learning
- B. Unsupervised learning
- C. Reinforcement learning
- D. Self-supervised learning

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Reinforcement learning পুরস্কার ও শাস্তির মাধ্যমে কাজ উন্নত করে। Supervised learning-এ সঠিক উত্তরসহ উদাহরণ লাগে, আর robot-কে কেউ সঠিক পথ দেয়নি। Unsupervised learning label ছাড়া ডেটায় pattern বা দল খোঁজে। Self-supervised learning ডেটার একটি অংশ লুকিয়ে সেটি অনুমান করে, যেমন language model-এর pre-training-এ।

</details>

## Question 2

**Domain:** Fundamentals of AI and ML
**Topic:** Combining AI services

একটি জাদুঘরে ইতালীয় ভাষায় ছাপা হাজার হাজার চিঠি scan করা ছবি হিসেবে আছে। তারা প্রতিটি চিঠির লেখা ইংরেজিতে চায়। Team তৈরি AWS service চায়, কোনো model train করতে চায় না।

কোন service-জোড়া এই প্রয়োজন মেটায়?

- A. Amazon Polly, তারপর Amazon Lex
- B. Amazon Textract, তারপর Amazon Translate
- C. Amazon Transcribe, তারপর Amazon Comprehend
- D. Amazon Rekognition, তারপর Amazon Personalize

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Textract scan করা চিঠি থেকে লেখা পড়ে, আর Translate তা ইংরেজিতে অনুবাদ করে। Polly text-কে কথায় রূপ দেয়, আর Lex কথোপকথন চালায়। Transcribe-এর input হিসেবে কথা লাগে, আর Comprehend text বিশ্লেষণ করে, অনুবাদ করে না। Rekognition ছবি ও video বিশ্লেষণ করে, আর Personalize পণ্যের সুপারিশ করে।

</details>

## Question 3

**Domain:** Fundamentals of GenAI
**Topic:** Model types

একটি ছোট game studio পটভূমির ছবি বানাতে চায়। একজন শিল্পী ছোট একটি বর্ণনা লেখেন, যেমন "a foggy harbour at night", আর model-এর তা থেকে নতুন একটি ছবি বানানোর কথা।

এই প্রয়োজনে কোন ধরনের model মানায়?

- A. একটি diffusion model
- B. একটি embedding model
- C. একটি regression model
- D. শুধু text-এর একটি language model

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Diffusion model নতুন ছবি বা video বানায়, প্রায়ই text বর্ণনা থেকে। Embedding model content-কে এমন vector বানায়, যা তার অর্থ প্রকাশ করে। Regression model একটি সংখ্যা অনুমান করে। শুধু text-এর language model বর্ণনাটি ভালো করতে পারে, কিন্তু ছবি বানাতে পারে না।

</details>

## Question 4

**Domain:** Fundamentals of AI and ML
**Topic:** Evaluation metrics

একটি company-র email filter একটি model দিয়ে spam আলাদা folder-এ সরায়। কর্মীদের অভিযোগ, গ্রাহকদের জরুরি message প্রায়ই সেখানে চলে যায়। সাধারণ inbox-এ সামান্য spam থাকলে তাঁদের অসুবিধা নেই।

Company-র আগে কোন metric উন্নত করা উচিত?

- A. Recall
- B. Conversion rate
- C. Cost per user
- D. Precision

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Spam হিসেবে চিহ্নিত message-গুলোর কতটি সত্যিই spam, precision তা দেখায়। তাই precision বাড়লে ভুল সংকেত কমে। সব spam-এর কত ভাগ filter খুঁজে পায়, recall তা দেখায়, আর এখানে spam বাদ পড়া ছোট সমস্যা। Conversion rate ও cost per user ব্যবসায়িক metric, আর সেগুলো ভুলভাবে চিহ্নিত message দেখায় না।

</details>

## Question 5

**Domain:** Fundamentals of GenAI
**Topic:** Agents on AWS

একটি travel company এমন একটি AI agent চায়, যা flight খোঁজে, travel policy মিলিয়ে দেখে ও একটি booking প্রস্তুত করে। একজন developer AWS-এর একটি open-source SDK দিয়ে agent-টি লিখতে চান। এরপর অনেক user-এর জন্য agent-টি নিরাপদে চালাতে company-র একটি managed platform দরকার।

Company-র কোন দুটি (TWO) ব্যবহার করা উচিত? (Select TWO.)

- A. AWS Transform
- B. Strands Agents
- C. Amazon Quick
- D. Amazon Polly
- E. Amazon Bedrock AgentCore

<details>
<summary>Answer</summary>

**Answer:** B, E

**Explanation:** Strands Agents হলো agent লেখার open-source SDK, আর AgentCore হলো তা চালানোর managed platform। AWS Transform পুরোনো system migrate ও আধুনিক করে। Quick ব্যবসার user-দের জন্য তৈরি assistant, company-র নিজের agent code-এর SDK বা platform নয়। Polly শুধু text-কে কথায় রূপ দেয়।

</details>
