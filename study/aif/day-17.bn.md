# দিন 17: Customisation-এর লাভ-ক্ষতি ও ব্যবসায় AI agent

**Domain:** Applications of Foundation Models (28%)

Foundation model সব কাজ মোটামুটি পারে। এটিকে আপনার ব্যবসার উপযোগী করার পাঁচটি উপায় আছে, একটি ভালো prompt থেকে শুরু করে নিজের model পর্যন্ত। পরীক্ষায় একটি প্রয়োজন ও একটি বাজেট দেওয়া থাকে, আর সঠিক ধাপটি জানতে চাওয়া হয়। আজকের দ্বিতীয় বিষয় AI agent: এমন model, যা শুধু উত্তর দেয় না, কাজও করে।

## Objectives

- [ ] খরচ ও পরিশ্রমের ক্রমে customisation-এর পাঁচটি উপায় সাজানো
- [ ] কোন উপায় model বদলায় আর কোনটি বদলায় না তা বলা
- [ ] ব্যবসার প্রয়োজন অনুযায়ী উপায় বেছে নেওয়া
- [ ] AI agent কী তা তিনটি ব্যবসায়িক উদাহরণসহ ব্যাখ্যা করা
- [ ] কখন agent-এর চেয়ে সাধারণ workflow ভালো তা চেনা

## Core concepts

### পাঁচটি উপায়

একজন নতুন কর্মীর কথা ভাবুন।

- **In-context learning**: কাজের সঙ্গে কয়েকটি করা উদাহরণ টেবিলে রেখে দিলেন। Prompt-এ এগুলো হলো input ও output-এর উদাহরণ। কর্মী আজ সেই ধরন মেনে চলে, কাল ভুলে যায়।
- **RAG**: company-র file দেখার সুযোগ দিলেন। প্রতিটি উত্তরের আগে কর্মী ঠিক পৃষ্ঠাটি দেখে নেয়।
- **Fine-tuning**: কর্মীকে একটি course-এ পাঠালেন। আপনার কাজের অনেক উদাহরণ দিয়ে training model-কে বদলায়, আর যা শিখল তা থেকে যায়।
- **Distillation**: একজন বিশেষজ্ঞ একজন নবীনকে একটি কাজের জন্য তৈরি করেন। বড় **teacher** model উত্তর তৈরি করে, আর ছোট **student** model সেগুলো থেকে শেখে। Student দ্রুত, আর ব্যবহারে সস্তা।
- **Pre-training**: একজন মানুষকে জন্ম থেকে বড় করে শিক্ষিত করলেন। বিপুল ডেটা দিয়ে একটি model একেবারে শুরু থেকে train করেন।

### খরচ ও পরিশ্রম

| উপায় | Model বদলায়? | যা লাগে | খরচ ও পরিশ্রম | কখন বাছবেন |
| --- | --- | --- | --- | --- |
| **In-context learning** | না | Prompt-এ কয়েকটি উদাহরণ | সবচেয়ে কম | Model কাজটি পারে, তবে format বা ধরনটি দেখা দরকার |
| **RAG** | না | Document ও একটি vector store | কম থেকে মাঝারি | উত্তরে বর্তমান বা private **জ্ঞান** লাগে, উৎসসহ |
| **Fine-tuning** | হ্যাঁ | অনেক ভালো উদাহরণ, সাধারণত labelled | মাঝারি থেকে বেশি | স্থির **style, format বা বিশেষ কাজ** লাগে, আর prompt যথেষ্ট নয় |
| **Distillation** | হ্যাঁ, student-কে | ভালো একটি teacher model ও সাধারণ prompt | শুরুতে মাঝারি থেকে বেশি, ব্যবহারে কম | বড় model-এর মান ঠিক আছে, কিন্তু বেশি পরিমাণে ধীর বা ব্যয়বহুল |
| **Pre-training** | নতুন একটি তৈরি করে | বিপুল ডেটা, computing power, বিশেষজ্ঞ, কয়েক মাস | অনেক ব্যবধানে সবচেয়ে বেশি | কোনো তৈরি model মেলে না, আর পুরো নিয়ন্ত্রণ লাগে |

খরচ আসে আলাদা আলাদা জায়গা থেকে:

- **In-context learning**-এ training-এর খরচ নেই। তবে উদাহরণগুলো input token, আর **প্রতিটি request-এ** তার দাম দিতে হয়।
- **RAG**-এ যোগ হয় embedding, vector store ও লম্বা prompt-এর খরচ।
- **Fine-tuning ও distillation**-এ training ও আপনার model জমা রাখার খরচ আছে। ডেটা বা base model বদলালে আবার train করতে হতে পারে।
- **Pre-training**-এ এই সবই লাগে খুব বড় পরিসরে। খুব কম company এটি করে।

Amazon Bedrock নির্দিষ্ট কিছু model-এ fine-tuning ও distillation support করে, আর RAG-এর জন্য আছে Knowledge Bases। Pre-training-এর জন্য Amazon SageMaker AI ব্যবহার করুন। পুরোনো উপকরণ বলে Bedrock-এ customised model-এর জন্য সবসময় Provisioned Throughput লাগে। বর্তমান documentation-এ support করা model-এর জন্য on-demand inference-ও আছে, যেখানে ব্যবহার অনুযায়ী দাম দেন। Training কীভাবে হয় তা দিন 20-এ আছে।

### কীভাবে বাছাই করবেন

AWS-এর পরামর্শ: সবচেয়ে কম খরচের ধাপ দিয়ে শুরু করুন, যথেষ্ট না হলে তবেই এগোন।

```flow
**Prompt** ভালো করুন, উদাহরণ যোগ করুন
Model-এর **জ্ঞানের** অভাব? **RAG** যোগ করুন
**আচরণ, style বা কাজ** এখনো ঠিক নয়? **Fine-tune** করুন
ভালো, কিন্তু বেশি পরিমাণে ধীর বা ব্যয়বহুল? ছোট model-এ **distil** করুন
কোনো তৈরি model পারে না, আর বাজেট ও ডেটা বিপুল? **Pre-train** করুন
```

সবচেয়ে সাধারণ প্রশ্ন হলো RAG নাকি fine-tuning:

| | RAG | Fine-tuning |
| --- | --- | --- |
| যোগ করে | জ্ঞান | আচরণ, style, দক্ষতা |
| ঘন ঘন বদলানো ডেটা | ভালো মানায়: document বদলান | মানায় না: আবার train করতে হয় |
| উৎস বলতে পারে | হ্যাঁ | না |
| উদাহরণ | "আমাদের বর্তমান refund-এর নিয়ম কী?" | "সবসময় আমাদের brand-এর ভাষায় লেখো" |

দুটি একসঙ্গেও ব্যবহার করা যায়: fine-tuned model-ও RAG ব্যবহার করতে পারে।

### AI agent

Chat assistant উত্তর দেয়। **AI agent** একটি লক্ষ্যের দিকে কাজ করে। এটি ধাপ পরিকল্পনা করে, **tool** ব্যবহার করে (যেমন order system বা calendar), ফলাফল দেখে, আর এরপর কী করবে ঠিক করে।

ভ্রমণের বই ও travel agent-এর তুলনা করুন। বই আপনাকে flight সম্পর্কে জানায়। Agent আপনার calendar দেখে, flight তুলনা করে, আর একটি book করে।

ব্যবসায় ব্যবহার:

- **Customer service**: order দেখা, delivery-র ঠিকানা বদলানো ও confirmation পাঠানো।
- **Insurance claim**: বাকি document সংগ্রহ করা, policy দেখা ও একজন কর্মীর জন্য সিদ্ধান্ত প্রস্তুত করা।
- **IT support**: log দেখা, সম্ভাব্য কারণ খোঁজা ও ticket খোলা।
- **Research**: কয়েকটি উৎসে খোঁজা, তুলনা করা ও সারাংশ লেখা।

সুবিধা হলো একঘেয়ে কাজ কমে, যেকোনো সময় সাহায্য মেলে, আর কয়েকটি system জুড়ে কাজ করা যায়। এর দাম হলো বেশি model call, অর্থাৎ বেশি খরচ ও বেশি অপেক্ষা। পথও আগে থেকে কম বোঝা যায়, আর যে agent কাজ করে সে ক্ষতিও করতে পারে। তাকে অল্প permission দিন, সীমা ঠিক করুন, আর গুরুত্বপূর্ণ ধাপে একজন মানুষের অনুমোদন রাখুন।

AWS-এ agent বানানো ও চালানোর platform হলো **Amazon Bedrock AgentCore**। পুরোনো **Amazon Bedrock Agents**-এর নাম এখন Amazon Bedrock Agents Classic। 30 জুলাই 2026 থেকে এটি নতুন customer-দের জন্য বন্ধ, তবে পুরোনো course এখনো এটিই শেখায়। Agent কীভাবে কাজ করে তা দিন 10-এ, আর service-গুলো দিন 12-এ আছে।

### কখন সাধারণ workflow ভালো

**Workflow**-এ ধাপগুলো আপনার code ঠিক করে দেয়। Model তার একটি ধাপ করতে পারে, যেমন সারাংশ লেখা। **Agent**-এ ধাপ বাছে model নিজে।

| | Workflow | Agent |
| --- | --- | --- |
| পরের ধাপ কে ঠিক করে | আপনার code | Model |
| কোথায় মানায় | জানা, বারবার আসা ধাপ | খোলা কাজ, যেখানে প্রতিটি ঘটনা আলাদা |
| আগে থেকে বোঝা ও পরীক্ষা করা সহজ | বেশি | কম |
| প্রতি কাজে খরচ ও সময় | সাধারণত কম ও স্থির | সাধারণত বেশি, আর ওঠানামা করে |
| উদাহরণ | Invoice আসে, পড়ো, মোট মেলাও, জমা রাখো | "এই customer-এর delivery কেন দেরি হচ্ছে বের করো, ঠিক করো" |

একটি প্রশ্ন করুন: **কাজ শুরুর আগে আমি কি সব ধাপ আঁকতে পারি?** পারলে workflow নিন। পথে যা পাওয়া যায় তার ওপর ধাপ নির্ভর করলে agent-এর কথা ভাবুন। বাস্তবের অনেক system দুটিই মেশায়।

## Exam traps and keywords

| প্রশ্নে যা দেখবেন | যা ভাববেন |
| --- | --- |
| "Few examples", "no training", "lowest effort" | In-context learning |
| "Current information", "company documents", "cite sources" | RAG |
| "Consistent tone", "specialised task", "labelled examples" | Fine-tuning |
| "Smaller and cheaper model with similar quality" | Distillation |
| "Teacher" ও "student" | Distillation |
| "From scratch", "complete control", "huge data set" | Pre-training |
| "Plans steps and uses tools to reach a goal" | AI agent |
| "Fixed steps, same order every time" | Workflow |

- **ফাঁদ: বদলাতে থাকা তথ্যের জন্য fine-tuning।** প্রতিটি পরিবর্তনে নতুন training লাগত। RAG ব্যবহার করুন।
- **ফাঁদ: in-context learning model-কে train করে।** উদাহরণগুলো শুধু সেই request-এর ভেতরে কাজ করে।
- **ফাঁদ: pre-training সেরা মান দেয়, তাই এটিই বাছুন।** খরচ, সময় ও ডেটার কারণে প্রায় সব scenario-তেই এটি বাদ যায়।
- **ফাঁদ: distillation শুধু একটি file ছোট করে।** Student-কে teacher-এর উত্তর দিয়ে train করা হয়।
- **ফাঁদ: agent আধুনিক, তাই সবসময় ভালো।** নির্দিষ্ট ধাপের কাজে workflow সস্তা, পরীক্ষা করাও সহজ।

## Hands-on lab

এটি কাগজের অনুশীলন। প্রায় 30 মিনিট লাগবে, AWS account লাগবে না।

- [ ] পাঁচ ধাপের একটি মই আঁকুন: in-context learning, RAG, fine-tuning, distillation, pre-training।
- [ ] প্রতিটি scenario একটি ধাপে বসান, আর এক বাক্যে কারণ লিখুন। আগে নমুনা উত্তর ঢেকে রাখুন।

1. একটি model email ভালোই বাছাই করে, কিন্তু দলের নাম প্রতিবার ভিন্ন format-এ লেখে।
2. একটি assistant-কে এমন price list থেকে উত্তর দিতে হবে, যা প্রতি সপ্তাহে বদলায়।
3. একটি fashion brand নিজের ভাষায় হাজার হাজার লেখা চায়। উদাহরণসহ লম্বা prompt-এ স্থির ফল আসেনি। তাদের কাছে 5,000টি অনুমোদিত লেখা আছে।
4. একটি বড় model support-এর প্রশ্নের খুব ভালো উত্তর দেয়, কিন্তু মাসে 1 কোটি request-এ খরচ অনেক বেশি।
5. একটি গবেষণা প্রতিষ্ঠান বিরল এক ধরনের বৈজ্ঞানিক ডেটার জন্য model চায়। কোনো তৈরি model এটি পারে না, আর তাদের বিপুল ডেটা ও বড় বাজেট আছে।
6. আইনজীবীরা নিজেদের চুক্তি নিয়ে উত্তর চান, সঙ্গে সংশ্লিষ্ট ধারার link।
7. একটি start-up-কে কালই এমন prototype দেখাতে হবে, যা meeting-এর নোটকে কাজের তালিকা বানায়।
8. একটি hospital group কঠোর medical style-এ নোট চায়, সঙ্গে তাদের বর্তমান নির্দেশিকার তথ্যও।

- [ ] নমুনা উত্তরের সঙ্গে মেলান:

| Scenario | ধাপ | কারণ |
| --- | --- | --- |
| 1 | In-context learning | Model কাজটি পারে। দুই-তিনটি উদাহরণ format দেখিয়ে দেয়। |
| 2 | RAG | জ্ঞান ঘন ঘন বদলায়। |
| 3 | Fine-tuning | বিষয়টি style-এর, prompt যথেষ্ট হয়নি, আর উদাহরণ আছে। |
| 4 | Distillation | মান ঠিক আছে, কিন্তু বেশি পরিমাণে খরচ ঠিক নেই। |
| 5 | Pre-training | কোনো model মেলে না, আর ডেটা ও বাজেট আছে। |
| 6 | RAG | Private document ও উৎস লাগে। |
| 7 | In-context learning | সবচেয়ে দ্রুত, training লাগে না। |
| 8 | Fine-tuning ও RAG | Style আসে training থেকে, বর্তমান তথ্য document থেকে। |

- [ ] এই দুটির জন্য workflow নাকি agent ঠিক করুন: (a) প্রতিটি নতুন product-এর লেখা অনুবাদ করে জমা রাখা, (b) email-এ আসা অনুরোধ থেকে বাজেটের মধ্যে একটি business trip পরিকল্পনা করা। নমুনা উত্তর: (a) workflow, কারণ ধাপ সবসময় একই। (b) agent হতে পারে, কারণ ধাপ নির্ভর করে flight, দাম ও calendar-এর ওপর। Booking একজন মানুষ অনুমোদন করেন।
- [ ] যে scenario-গুলো ভুল হয়েছে সেগুলো আপনার error log-এ লিখুন।

## Flashcards

- কোন customisation উপায়ে খরচ সবচেয়ে কম? :: In-context learning: prompt-এ উদাহরণ, training নেই।
- কোন উপায়গুলো model বদলায় না? :: In-context learning ও RAG।
- প্রতি সপ্তাহে বদলানো তথ্যের জন্য RAG নাকি fine-tuning? :: RAG।
- স্থির brand voice-এর জন্য RAG নাকি fine-tuning? :: Fine-tuning, যদি ভালো prompt-ও যথেষ্ট না হয়।
- Distillation কী? :: ছোট student model বড় teacher model-এর উত্তর থেকে শেখে।
- Distillation-এ কখন লাভ হয়? :: বড় model ভালো, কিন্তু বেশি পরিমাণে ধীর বা ব্যয়বহুল হলে।
- Pre-training কখন যুক্তিসঙ্গত? :: কোনো তৈরি model না মিললে, আর বিপুল ডেটা, বাজেট ও পুরো নিয়ন্ত্রণের প্রয়োজন থাকলে।
- In-context learning-এর লুকানো খরচ কী? :: উদাহরণগুলো প্রতিটি request-এ input token।
- AI agent আর chat assistant-এর পার্থক্য কী? :: Agent লক্ষ্যে পৌঁছাতে ধাপ পরিকল্পনা করে ও tool ব্যবহার করে।
- কখন agent-এর চেয়ে workflow ভালো? :: সব ধাপ আগে থেকে জানা থাকলে।
- Agent বানানো ও চালানোর বর্তমান AWS platform কোনটি? :: Amazon Bedrock AgentCore।

## Sources

- [Exam guide: domain 3](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/ai-practitioner-01-domain3.html)
- [Generative AI Lens: when to customise models](https://docs.aws.amazon.com/wellarchitected/latest/generative-ai-lens/genops05-bp01.html)
- [Generative AI Lens: agentic AI](https://docs.aws.amazon.com/wellarchitected/latest/generative-ai-lens/agentic-ai.html)
- [Comparing RAG and fine-tuning](https://docs.aws.amazon.com/prescriptive-guidance/latest/retrieval-augmented-generation-options/rag-vs-fine-tuning.html)
- [Model customisation in Bedrock](https://docs.aws.amazon.com/bedrock/latest/userguide/custom-models.html)
- [Model distillation](https://docs.aws.amazon.com/bedrock/latest/userguide/model-distillation.html)
- [Inference for a custom model](https://docs.aws.amazon.com/bedrock/latest/userguide/model-customization-use.html)
- [What are AI agents?](https://aws.amazon.com/what-is/ai-agents/)
- [Amazon Bedrock AgentCore](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/what-is-bedrock-agentcore.html)
- [Bedrock Agents Classic maintenance mode](https://docs.aws.amazon.com/bedrock/latest/userguide/agents-classic-maintenance-mode.html)

## Question 1

**Domain:** Applications of Foundation Models
**Topic:** Fine-tuning

একটি bank চায় foundation model তার নিজস্ব কঠোর style-এ চিঠি লিখুক। কয়েকটি উদাহরণসহ বিস্তারিত prompt-এও ফল একরকম হয় না। Bank-এর কাছে 8,000টি অনুমোদিত চিঠি আছে, প্রতিটির সঙ্গে আছে যে অনুরোধ থেকে সেটি লেখা হয়েছিল। Style খুব কমই বদলায়।

Bank-এর কোন উপায় বেছে নেওয়া উচিত?

- A. নতুন একটি model pre-train করা
- B. বিদ্যমান একটি model fine-tune করা
- C. Temperature বাড়ানো
- D. একটি knowledge graph বানানো

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Bank-এর স্থির আচরণ দরকার, prompt যথেষ্ট হয়নি, আর অনেক labelled উদাহরণ আছে, তাই fine-tuning মানায়। Pre-training-এ খরচ অনেক বেশি হতো, অথচ বিদ্যমান model আগে থেকেই চিঠি লিখতে পারে। বেশি temperature-এ ফল আরও অসমান হয়। Knowledge graph তথ্য ও সম্পর্ক রাখে, লেখার style নয়।

</details>

## Question 2

**Domain:** Applications of Foundation Models
**Topic:** Cost trade-offs

একটি team চায় foundation model ঠিকানাগুলো একটি নির্দিষ্ট format-এ ফেরত দিক। Model আগে থেকেই ঠিকানা ঠিকমতো চিনতে পারে। Team-এর কাছে পাঁচটি ভালো উদাহরণ আছে, আর তারা সবচেয়ে কম (LOWEST) খরচ ও পরিশ্রম চায়।

Team-এর আগে কোন উপায়টি চেষ্টা করা উচিত?

- A. In-context learning
- B. Fine-tuning
- C. Model distillation
- D. Pre-training

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Model কাজটি পারে, শুধু format দেখা দরকার। তাই prompt-এ কয়েকটি উদাহরণই যথেষ্ট, training লাগে না। বাকি তিনটি উপায়ই model train করে, যাতে টাকা ও সময় বেশি লাগে, আর সাধারণত পাঁচটির চেয়ে অনেক বেশি উদাহরণ দরকার হয়।

</details>

## Question 3

**Domain:** Applications of Foundation Models
**Topic:** Distillation

একটি company একটি বড় foundation model দিয়ে মাসে 2 কোটি সহজ support প্রশ্নের উত্তর দেয়। মান চমৎকার, কিন্তু উত্তর ধীর ও ব্যয়বহুল। Company এই একটি কাজের জন্য কাছাকাছি মানের আরও দ্রুত ও সস্তা model চায়।

কোন উপায়টি এই প্রয়োজনের জন্যই তৈরি?

- A. Retrieval Augmented Generation
- B. Pre-training
- C. Model distillation
- D. In-context learning

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Distillation একটি নির্দিষ্ট কাজে বড় model-এর দক্ষতা ছোট model-এ নিয়ে যায়, যা দ্রুত ও সস্তায় চলে। RAG জ্ঞান যোগ করে, কিন্তু উত্তর তখনও বড় model-ই দিত। Pre-training সবচেয়ে বেশি খরচে একেবারে শূন্য থেকে শুরু হয়। In-context learning prompt লম্বা করে, তাই প্রতি request-এ খরচ আরও বাড়ত।

</details>

## Question 4

**Domain:** Applications of Foundation Models
**Topic:** AI agents

নির্দিষ্ট workflow-এর বদলে AI agent-এর জন্য কোন কাজটি সবচেয়ে উপযুক্ত (BEST)?

- A. প্রতিটি নতুন article ফরাসিতে অনুবাদ করে জমা রাখা
- B. মাসের প্রথম দিনে সব customer-কে একই reminder পাঠানো
- C. প্রতি রাতে একটি table-এর টাকার অঙ্ক যোগ করা
- D. কয়েকটি system দেখে order কেন দেরি হচ্ছে বের করা, আর সমাধানের ব্যবস্থা করা

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** কারণ একেক ঘটনায় একেক রকম, তাই পরের ধাপ নির্ভর করে কী পাওয়া গেল তার ওপর, আর কয়েকটি tool লাগে। এখানেই agent সাহায্য করে। অনুবাদ করে জমা রাখা, মাসিক reminder ও রাতের যোগফল সবসময় একই ধাপে চলে, তাই নির্দিষ্ট code সস্তা ও বেশি নির্ভরযোগ্য।

</details>

## Question 5

**Domain:** Applications of Foundation Models
**Topic:** Customisation approaches

একটি company foundation model-এর উত্তর নিজের মতো করতে চায়, কিন্তু model-টি নিজে না বদলে।

কোন দুটি উপায় এই শর্ত পূরণ করে? (Select TWO.)

- A. Fine-tuning
- B. Retrieval Augmented Generation
- C. Pre-training
- D. Model distillation
- E. In-context learning

<details>
<summary>Answer</summary>

**Answer:** B, E

**Explanation:** দুটি উপায়ই শুধু prompt-এ কী আছে তা বদলায়: খুঁজে পাওয়া অংশ বা উদাহরণ। Fine-tuning model-কেই বদলায়। Pre-training নতুন model তৈরি করে, আর distillation একটি ছোট model train করে।

</details>
