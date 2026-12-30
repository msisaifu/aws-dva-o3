# দিন 9: GenAI-এর ব্যবহার, foundation model-এর lifecycle ও token-এর দাম

**Domain:** Fundamentals of GenAI (24%)

Generative AI কীভাবে কাজ করে, গতকাল শিখেছেন। আজ তিনটি ব্যবহারিক প্রশ্নের উত্তর: এটি দিয়ে কী করা যায়, একটি foundation model কীভাবে তৈরি হয়ে কাজে নামে, আর আপনি কিসের দাম দেন?

## Objectives

- [ ] ব্যবসার প্রয়োজনের সঙ্গে GenAI-এর একটি use case মেলানো
- [ ] Foundation model lifecycle-এর ধাপগুলো ক্রমে সাজানো ও প্রতিটিতে কী হয় বলা
- [ ] Token-ভিত্তিক দাম ব্যাখ্যা করা ও একটি সহজ খরচ হিসাব করা
- [ ] Token কীভাবে response time-এ প্রভাব ফেলে তা ব্যাখ্যা করা

## Core concepts

### Use case

ফলাফল যখন **নতুন content**, বা মানুষ যখন **সাধারণ ভাষায়** কাজ করতে চায়, তখন GenAI মানায়।

| Use case | উদাহরণ | Model কী করে |
| --- | --- | --- |
| **Summarisation** | 40 পৃষ্ঠার report এক পৃষ্ঠা হয় | মূল কথা রেখে লেখা ছোট করে |
| **AI assistant** | কর্মীরা company-র নীতি নিয়ে প্রশ্ন করেন | কথোপকথনে উত্তর দেয় |
| **Customer service agent** | Customer chat-এ booking বদলান | অনুরোধ বোঝে ও tool দিয়ে কাজ করে |
| **Translation** | পাঁচ ভাষায় একটি product page | লেখা অনুবাদ করে, নির্দিষ্ট ভঙ্গিও মানতে পারে |
| **Code generation** | Developer একটি test বা ব্যাখ্যা চান | Code লেখে, ব্যাখ্যা করে ও review করে |
| **Image, video ও audio generation** | Campaign-এর ছবি, বা মুখে বলা উত্তর | Prompt থেকে media তৈরি করে |
| **Search** | "Shoes for a wet hike" সঠিক পণ্য খুঁজে পায় | Embedding দিয়ে অর্থ তুলনা করে |
| **Recommendation** | কারণসহ "You may also like…" | মিল আছে এমন জিনিস খোঁজে ও কারণ বলে |

GenAI সবকিছুর সেরা উত্তর নয়। আগামী মাসের বিক্রি সংখ্যায় অনুমান করতে সাধারণত প্রচলিত ML বেশি মানায়। কর হিসাব করতে সাধারণ code ব্যবহার করুন। Amazon Translate-এর মতো তৈরি service-ও foundation model-এর চেয়ে সহজ হতে পারে।

**পুরোনো উপকরণে ভিন্ন তথ্য আছে।** অনেক course ছবির জন্য Amazon Nova Canvas ও video-র জন্য Amazon Nova Reel-এর নাম বলে। Amazon Bedrock-এ দুটিরই end of life হয়েছে 30 সেপ্টেম্বর 2026-এ, এখন এগুলোতে request পাঠালে ব্যর্থ হয়। Use case-গুলো এখনো আছে, অন্য provider-এর model দিয়ে। Model বাছাইয়ের আগে তার model card-এ status দেখে নিন।

### Foundation model lifecycle

Exam guide সাতটি ধাপের নাম দেয়। একজন নতুন ডাক্তারের কথা ভাবুন: আগে বিস্তৃত শিক্ষা, তারপর বিশেষজ্ঞতা, পরীক্ষা, কাজ ও রোগীদের মতামত।

```flow
**Data selection**: বিস্তৃত ও ভালো মানের ডেটা জোগাড় করা
**Model selection**: model-এর ধরন ও আকার, বা তৈরি একটি model বাছাই করা
**Pre-training**: বিপুল ডেটা থেকে সাধারণ pattern শেখা
**Fine-tuning**: ছোট data set দিয়ে model-কে একটি কাজ বা ক্ষেত্রের জন্য মানিয়ে নেওয়া
**Evaluation**: মান, নিরাপত্তা ও ব্যবসার লক্ষ্যের সঙ্গে মিল যাচাই করা
**Deployment**: application-এর জন্য model চালু করা
**Feedback**: rating ও সমস্যা সংগ্রহ করে উন্নতি করা
```

Feedback-এর পর আপনি আগের কোনো ধাপে ফিরতে পারেন। তাই একে cycle বলা হয়।

| | Pre-training | Fine-tuning |
| --- | --- | --- |
| লক্ষ্য | সাধারণ জ্ঞান ও ভাষার দক্ষতা | একটি কাজ বা ক্ষেত্রে ভালো ফল |
| ডেটা | বিপুল, বেশির ভাগ unlabelled | তুলনায় ছোট, প্রায়ই labelled উদাহরণ |
| খরচ ও সময় | খুব বেশি | অনেক কম, তবে বিনামূল্যে নয় |
| কে করে | প্রধানত model provider | বিশেষ প্রয়োজন আছে এমন company |

- বেশির ভাগ company **pre-train করে না**। তারা তৈরি একটি foundation model বেছে নেয়, অনেক সময় fine-tune-ও করে না। আরও ভালো prompt, বা RAG (নিজের document থেকে সঠিক লেখা খুঁজে prompt-এ যোগ করা, দিন 16), প্রায়ই যথেষ্ট।
- **Pre-training**-এ সাধারণত **self-supervised learning** ব্যবহার হয়: model ডেটার একটি অংশ নিজের কাছ থেকে লুকিয়ে সেটি অনুমান করতে শেখে। তাই মানুষকে প্রতিটি উদাহরণে label দিতে হয় না।
- **Evaluation হয় deployment-এর আগে**, আর পরেও চলতে থাকে, কারণ user ও ডেটা বদলায়।

Training ও fine-tuning বিস্তারিত আছে দিন 20-এ, evaluation দিন 21-এ।

### Token-ভিত্তিক দাম

Amazon Bedrock-এ on-demand text model ব্যবহার করলে আপনি যত token ব্যবহার করেন তার দাম দেন:

- **Input token**: আপনি যা পাঠান তার সব। এতে আছে নির্দেশ, document, উদাহরণ, আগের message ও নতুন প্রশ্ন।
- **Output token**: model যা লেখে তার সব।

দুটির দাম আলাদা, আর **output token-এর দাম সাধারণত** input token-এর চেয়ে **বেশি**। Model ভেদে দাম বদলায়। Image ও video model-এর দাম অন্যভাবে হিসাব হয়, যেমন প্রতি ছবি বা প্রতি সেকেন্ড video ধরে।

**কাল্পনিক দাম** দিয়ে একটি উদাহরণ: প্রতি 10 লাখ (1 million) input token-এ USD 1 ও প্রতি 10 লাখ output token-এ USD 4। একটি assistant মাসে 100,000টি request সামলায়। প্রতিটি request-এ 2,000 input token ও 500 output token।

| বিষয় | মাসে token | খরচ |
| --- | ---: | ---: |
| Input | 200 million | USD 200 |
| Output | 50 million | USD 200 |
| মোট | 250 million | **USD 400** |

Output মোট token-এর মাত্র পাঁচ ভাগের এক ভাগ, কিন্তু খরচের অর্ধেক। উত্তর অর্ধেক লম্বা হলে মোট খরচ কমে USD 300 হয়।

Chat-ও বড় হতে থাকে। Model নিজে আগের message মনে রাখে না, তাই application প্রতিবার পুরো history আবার পাঠায়। দশম প্রশ্নের খরচ প্রথমটির চেয়ে অনেক বেশি হতে পারে।

### Token কীভাবে response time-এ প্রভাব ফেলে

Model **একবারে একটি token** লেখে, তাই লম্বা উত্তরে বেশি সময় লাগে। লম্বা input process করতেও সময় লাগে, তবে output-এর দৈর্ঘ্য প্রায়ই বেশি গুরুত্বপূর্ণ। ছোট model সাধারণত বড়টির চেয়ে দ্রুত উত্তর দেয়।

| পদক্ষেপ | খরচ | Response time |
| --- | --- | --- |
| ছোট উত্তর চাওয়া, বা output token সীমিত করা | কম | দ্রুত |
| Prompt থেকে অপ্রয়োজনীয় লেখা বাদ দেওয়া | কম | প্রায়ই দ্রুত |
| কাজ চলে এমন ছোট model বাছাই করা | সাধারণত কম | সাধারণত দ্রুত |
| **Prompt caching**: prompt-এর শুরুর যে লম্বা অংশ বারবার আসে, Bedrock তা অল্প সময় জমা রেখে আবার ব্যবহার করে | Cache থেকে পড়া token-এ কম | ওই অংশে দ্রুত |
| অপেক্ষা করা যায় এমন কাজে **batch inference** | নির্বাচিত model-এ 50% কম | ধীর: ফল পরে আসে |
| উত্তর **streaming** করা | একই থাকে | দ্রুত মনে হয়: প্রথম শব্দগুলো আগে আসে |

Amazon Bedrock-এর **CountTokens** API model না চালিয়েই বলে দেয় একটি request-এ কত input token আছে। এই call বিনামূল্যে, তবে সব model এটি সমর্থন করে না। মনে রাখুন, সংখ্যাটি model-এর ওপর নির্ভর করে।

দাম দেওয়ার অন্য উপায়, যেমন reserved capacity, দিন 13-তে তুলনা করা আছে।

## Exam traps and keywords

| প্রশ্নে যা দেখবেন | যা ভাববেন |
| --- | --- |
| "Shorten long documents" | Summarisation |
| "Create marketing pictures from a description" | Image generation |
| "Learn general patterns from massive unlabelled data" | Pre-training |
| "Adapt an existing model with labelled examples" | Fine-tuning |
| "Users rate the answers, and the team improves the model" | Feedback ধাপ |
| "Reduce cost and response time of long answers" | Output token সীমিত করা |
| "Thousands of documents, results needed tomorrow" | Batch inference |
| "The same long document in every request" | Prompt caching |

- **ফাঁদ: দাম শুধু উত্তরের জন্য।** Input token-এরও দাম আছে, chat history-সহ।
- **ফাঁদ: দাম প্রতি request বা প্রতি শব্দে।** On-demand text model দাম নেয় প্রতি token-এ।
- **ফাঁদ: সব company-কে model pre-train করতে হয়।** বেশির ভাগই তৈরি একটি model থেকে শুরু করে।
- **ফাঁদ: streaming টাকা বাঁচায়।** Token-এর সংখ্যা একই থাকে।
- **ফাঁদ: temperature দাম বদলায়।** এটি উত্তরের বৈচিত্র্য বদলায়। Token-এর খরচ বদলায় শুধু token-এর সংখ্যা ও model।

## Hands-on lab

আজকের lab `aif-prompts`। শুধু Level 1 করুন, token ও খরচ নিয়ে। বাকি level দিন 15, 18 ও 19-এর জন্য।

- [ ] শুরুর আগে অনুমান করুন, এই বাক্যে কত token আছে: "Please summarise this customer review in one sentence."
- [ ] Step 1.1 ও 1.2 করুন। আপনার অনুমান গণনার সঙ্গে মেলান, আর input ও output token আলাদা করে দেখুন।
- [ ] Step 1.3 করুন। আগে একটি লম্বা উত্তর চান, তারপর একটি ছোট। কোন সংখ্যাটি কমে লক্ষ করুন: input, output, নাকি দুটিই।
- [ ] Chat-এর আগের message আবার পাঠালে input token কীভাবে বাড়ে, দেখুন।
- [ ] এই lesson-এর কাল্পনিক দাম ব্যবহার করুন। Input কমে 1,000 token হলে আর output 500-ই থাকলে assistant-এর খরচ কত? তারপর মেলান: input USD 100, output USD 200, মোট USD 300।
- [ ] এখানেই থামলে lab-এর শেষের clean-up অনুসরণ করুন।

## Flashcards

- GenAI কখন একটি সমস্যায় মানায়? :: যখন ফলাফল নতুন content, বা মানুষ সাধারণ ভাষায় কাজ করতে চায়।
- Foundation model lifecycle-এর সাতটি ধাপ কী কী? :: Data selection, model selection, pre-training, fine-tuning, evaluation, deployment ও feedback।
- Pre-training model-কে কী দেয়? :: বিপুল ডেটা থেকে সাধারণ জ্ঞান ও ভাষার দক্ষতা।
- Fine-tuning কী করে? :: ছোট data set দিয়ে তৈরি একটি model-কে একটি কাজ বা ক্ষেত্রের জন্য মানিয়ে নেয়।
- Lifecycle আবার ঘুরে আসে কেন? :: Deployment-এর পরের feedback থেকে নতুন উন্নতি আসে।
- On-demand text model-এ কিসের দাম দেন? :: Input token ও output token-এর, প্রতিটির আলাদা দামে।
- কোন token-এর দাম সাধারণত বেশি? :: Output token-এর।
- লম্বা chat-এ প্রতিটি message-এ খরচ বাড়ে কেন? :: Application পুরো history আবার input token হিসেবে পাঠায়।
- লম্বা উত্তরে বেশি সময় লাগে কেন? :: Model একবারে একটি token লেখে।
- Batch inference কখন ভালো পছন্দ? :: যখন অনেক request-এর ফলের জন্য অপেক্ষা করা যায় আর কম দাম জরুরি।
- Streaming কী বদলায়? :: প্রথম শব্দগুলো আগে আসে, কিন্তু token-এর সংখ্যা একই থাকে।
- CountTokens API কী করে? :: Model না চালিয়েই একটি request-এর input token গোনে।

## Sources

- [Exam guide: Fundamentals of GenAI](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/ai-practitioner-01-domain2.html)
- [Generative AI lifecycle](https://docs.aws.amazon.com/wellarchitected/latest/generative-ai-lens/generative-ai-lifecycle.html)
- [What is generative AI?](https://aws.amazon.com/what-is/generative-ai/)
- [What are foundation models?](https://aws.amazon.com/what-is/foundation-models/)
- [Model customisation in Amazon Bedrock](https://docs.aws.amazon.com/bedrock/latest/userguide/custom-models.html)
- [Amazon Bedrock pricing](https://aws.amazon.com/bedrock/pricing/)
- [Count tokens](https://docs.aws.amazon.com/bedrock/latest/userguide/count-tokens.html)
- [Prompt caching](https://docs.aws.amazon.com/bedrock/latest/userguide/prompt-caching.html)
- [Batch inference](https://docs.aws.amazon.com/bedrock/latest/userguide/batch-inference.html)
- [Model lifecycle, with the models that reached end of life](https://docs.aws.amazon.com/bedrock/latest/userguide/model-lifecycle-legacy.html)

## Question 1

**Domain:** Fundamentals of GenAI
**Topic:** Token-based pricing

একটি company Amazon Bedrock-এ on-demand text model ব্যবহার করে। প্রতিটি request-এ একটি ছোট প্রশ্ন থাকে, কিন্তু model কয়েক পৃষ্ঠা লেখে। Company খরচ কমাতে ও উত্তর আগে পেতে চায়। User-দের জন্য ছোট উত্তরই যথেষ্ট।

কোন পরিবর্তন দুটি লক্ষ্যেই সাহায্য করে?

- A. Model-এর উত্তরের দৈর্ঘ্য সীমিত করা
- B. প্রতিটি prompt-এ আরও উদাহরণ যোগ করা
- C. Model-এর temperature বাড়ানো
- D. User-দের কাছে উত্তর stream করা

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Output token কম হলে খরচ কমে এবং লিখতেও কম সময় লাগে, কারণ model একবারে একটি token তৈরি করে। বেশি উদাহরণ input token বাড়ায়। Temperature উত্তরের বৈচিত্র্য বদলায়, দাম নয়। Streaming প্রথম শব্দগুলো আগে দেখায়, কিন্তু একই সংখ্যক token তৈরি হয় ও তার দাম দিতে হয়।

</details>

## Question 2

**Domain:** Fundamentals of GenAI
**Topic:** Foundation model lifecycle

একটি model provider বিপুল পরিমাণ সাধারণ, বেশির ভাগ unlabelled লেখা দিয়ে একটি নতুন model train করে, যাতে কোনো কাজের জন্য মানিয়ে নেওয়ার আগে model ভাষার pattern শেখে।

এটি foundation model lifecycle-এর কোন ধাপ?

- A. Fine-tuning
- B. Evaluation
- C. Pre-training
- D. Deployment

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Pre-training বিপুল ও বিস্তৃত ডেটা থেকে model-কে সাধারণ দক্ষতা দেয়। Fine-tuning পরে আসে এবং একটি কাজ বা ক্ষেত্রের জন্য ছোট data set ব্যবহার করে। Evaluation model-এর মান মাপে। Deployment তৈরি model-কে application-এর জন্য চালু করে।

</details>

## Question 3

**Domain:** Fundamentals of GenAI
**Topic:** Use cases

একটি company চারটি project তুলনা করছে। Generative AI-এর জন্য সবচেয়ে মানানসই project দিয়ে সে শুরু করতে চায়।

কোন project বেছে নেওয়া উচিত?

- A. প্রতিটি invoice-এর সঠিক বিক্রয় কর হিসাব করা
- B. লম্বা meeting-এর transcript থেকে ছোট সারাংশ তৈরি করা
- C. আগামী মাসের বিদ্যুৎ ব্যবহার সংখ্যায় অনুমান করা
- D. পাঁচবার ভুল password দিলে login আটকে দেওয়া

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** সারাংশ করা মানে আগের লেখা থেকে নতুন লেখা তৈরি করা, যা GenAI-এর একটি সাধারণ use case। কর হিসাবে নির্দিষ্ট নিয়ম থেকে একদম সঠিক ফল লাগে। আগের মান থেকে সংখ্যা অনুমান করা forecasting, যা প্রচলিত ML-এর কাজ। Login আটকানো সাধারণ code-এর একটি সহজ নিয়ম।

</details>

## Question 4

**Domain:** Fundamentals of GenAI
**Topic:** Batch inference

একটি প্রকাশনা প্রতিষ্ঠান Amazon Bedrock-এর একটি foundation model দিয়ে 200,000টি পুরোনো article-এর ছোট বর্ণনা তৈরি করতে চায়। ফল লাগবে আগামী সপ্তাহে, আর দাম যতটা সম্ভব কম হতে হবে। বাছাই করা model নিচের সব option সমর্থন করে।

কোন পদ্ধতি সবচেয়ে মানানসই (BEST)?

- A. On-demand request, সঙ্গে stream করা উত্তর
- B. Article-গুলো দিয়ে নতুন একটি model pre-train করা
- C. একটি chat session, যার history-তে সব article থাকে
- D. Batch inference, যার ফল Amazon S3-তে জমা হয়

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Batch inference তাৎক্ষণিক উত্তর ছাড়া অনেক prompt process করে, আর নির্বাচিত model-এ on-demand-এর চেয়ে কম খরচ হয়। Streaming অপেক্ষায় থাকা মানুষকে সাহায্য করে, কিন্তু দাম কমায় না। এই কাজের জন্য model pre-train করা অতিরিক্ত ব্যয়বহুল। সব article-সহ chat history বিপুল input token পাঠাত এবং context window-তে আঁটত না।

</details>

## Question 5

**Domain:** Fundamentals of GenAI
**Topic:** Input tokens

একটি chat assistant-এ কথোপকথনের প্রতিটি message-এ খরচ বাড়ে, যদিও প্রশ্ন ও উত্তরের দৈর্ঘ্য প্রায় একই থাকে। Assistant একটি on-demand text model ব্যবহার করে।

কোন দুটি তথ্য এর কারণ ব্যাখ্যা করে? (Select TWO.)

- A. প্রতিটি message-এর পর model আবার fine-tune হয়
- B. প্রতিটি নতুন request-এর সঙ্গে আগের message আবার পাঠানো হয়
- C. কথোপকথন চলতে থাকলে প্রতিটি token-এর দাম বাড়ে
- D. Chat যত মিনিট খোলা থাকে, model তত মিনিটের দাম নেয়
- E. Prompt-এর সবকিছুর দাম input token হিসেবে ধরা হয়

<details>
<summary>Answer</summary>

**Answer:** B, E

**Explanation:** Model নিজে কথোপকথন মনে রাখে না, তাই application history আবার পাঠায়, আর সেই সব লেখার দাম input হিসেবে ধরা হয়। Inference model-কে fine-tune করে না। Chat লম্বা হয়েছে বলে প্রতি token-এর দাম বাড়ে না। On-demand text model দাম নেয় token-এর জন্য, chat কতক্ষণ খোলা থাকে তার জন্য নয়।

</details>
