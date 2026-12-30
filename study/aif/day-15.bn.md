# দিন 15: Foundation model বাছাই ও inference parameter

**Domain:** Applications of Foundation Models (28%)

আজ সবচেয়ে বড় domain শুরু হচ্ছে। **Foundation model** (FM) হলো একটি বড় model, যা আগে থেকেই নানা ধরনের বিপুল ডেটায় train করা, আর অনেক রকম কাজ পারে। Amazon Bedrock-এ অনেক company-র model আছে। তাই প্রতিটি project-এ দুটি প্রশ্ন আসে: কোন model, আর কোন setting?

## Objectives

- [ ] Foundation model বাছাইয়ের মানদণ্ডগুলো বলা, আর প্রতিটির পেছনের প্রশ্নটি জানা
- [ ] কাজ চলে এমন সবচেয়ে ছোট model বেছে নেওয়া
- [ ] Prompt caching কখন টাকা ও সময় বাঁচায় তা ব্যাখ্যা করা
- [ ] Temperature, top P, top K, maximum length ও stop sequence ব্যাখ্যা করা
- [ ] তথ্যভিত্তিক কাজ ও সৃজনশীল কাজের জন্য setting বেছে নেওয়া

## Core concepts

### বাছাইয়ের মানদণ্ড

চাকরিতে লোক নেওয়ার কথা ভাবুন। চিঠি বাছাইয়ের জন্য কেউ professor নেয় না, আবার চিঠি বাছাইয়ের কর্মীকে সেতুর নকশা করতেও বলে না। Model বাছাইও একই রকম: আগে কাজটি দেখুন।

| মানদণ্ড | যে প্রশ্ন করবেন | উদাহরণ |
| --- | --- | --- |
| **Modality** | কোন ধরনের ডেটা ঢুকবে ও বের হবে: text, image, audio, video? | ছবি নিয়ে প্রশ্ন করতে হলে image নেয় এমন model লাগে |
| **Cost** | আপনার পরিমাণে input ও output token-এর খরচ কত? | লাখ লাখ ছোট message: ছোট, সস্তা model |
| **Latency** | User উত্তরের জন্য কতক্ষণ অপেক্ষা করতে পারে? | Live chat-এ দ্রুত model লাগে |
| **Multilingual support** | আপনার user-দের ভাষায় এটি ভালো কাজ করে? | শুধু ইংরেজিতে নয়, বাংলাতেও পরীক্ষা করুন |
| **Model size ও complexity** | যুক্তি কতটা কঠিন? | Email বাছাই সহজ, চুক্তি তুলনা করা কঠিন |
| **Customisation** | দরকার হলে এই model কি fine-tune করা যায়? | শুধু কিছু model-এ এটি করা যায় |
| **Input ও output length** | সবচেয়ে লম্বা document কি আঁটে, আর উত্তর কি যথেষ্ট লম্বা হয়? | 300 পৃষ্ঠার report-এ বড় context window লাগে |
| **Prompt caching** | অনেক request-এ কি একই লম্বা লেখা থাকে, আর model কি caching support করে? | একটি manual নিয়ে অনেক প্রশ্ন |

- **Context window** হলো একটি model একবারে সর্বোচ্চ যতটা লেখা নিয়ে কাজ করতে পারে, token-এ মাপা। **Maximum output** আলাদা একটি সীমা, সাধারণত আরও ছোট।
- **বড় model** সাধারণত ভালো যুক্তি দেয়, তবে সাধারণত খরচ বেশি আর উত্তরও আসে ধীরে।
- কিছু মানদণ্ড **অবশ্যই পূরণ করতে হয়**। কাজে image লাগলে শুধু-text model বাদ, যত সস্তাই হোক। আগে এগুলো দেখুন, তারপর বাকিগুলো তুলনা করুন।

Amazon Bedrock-এর documentation-এ প্রতিটি model-এর একটি **model card** আছে। সেখানে modality, context window, maximum output, Region ও কোন feature চলে তা লেখা থাকে।

### কীভাবে বাছাই করবেন

```flow
**কাজটি** আর ন্যূনতম কতটা মান দরকার তা লিখুন
যে model কোনো **অবশ্য-প্রয়োজন** পূরণ করে না তা বাদ দিন: modality, ভাষা, length, Region
নিজের উদাহরণ দিয়ে আগে একটি **ছোট** model পরীক্ষা করুন
যথেষ্ট ভালো: এটিই ব্যবহার করুন | যথেষ্ট ভালো নয়: পরের বড় model দেখুন
নতুন model এলে বা প্রয়োজন বদলালে আবার যাচাই করুন
```

AWS এই ক্রমটিই পরামর্শ দেয়: সবচেয়ে ছোট model দিয়ে শুরু করুন, মান যথেষ্ট না হলে তবেই ওপরে যান। প্রকাশ্য ranking বলে একটি model সাধারণভাবে কেমন। আপনার নিজের উদাহরণ বলে এটি আপনার কাজ কেমন করে। দিন 21-এ evaluation আছে।

একটি application দুটি model-ও ব্যবহার করতে পারে: সহজ request-এর জন্য ছোটটি, কঠিনের জন্য বড়টি। Amazon Bedrock-এর **Intelligent prompt routing** একই পরিবারের model-গুলোর মধ্যে এই কাজ করে।

### Prompt caching

ধরুন 500 জন কর্মী একই লম্বা manual নিয়ে প্রশ্ন করছেন। Caching ছাড়া model পুরো manual 500 বার process করে। **Prompt caching** থাকলে Bedrock prompt-এর process করা শুরুর অংশটি অল্প সময় রেখে দেয় এবং আবার ব্যবহার করে।

- এতে **latency** ও **input token-এর খরচ** কমে। Output সস্তা হয় না।
- এটি বারবার আসা **শুরুর অংশে** কাজ করে। স্থির লেখা আগে দিন (নির্দেশ, manual), বদলানো প্রশ্নটি শেষে।
- Cache-এর মেয়াদ আছে। অনেক model-এ 5 মিনিট ব্যবহার না হলে এটি মুছে যায়, আর প্রতিবার ব্যবহারে সময় নতুন করে শুরু হয়।
- Cache-এ লেখার খরচ সাধারণ input-এর চেয়ে বেশি হতে পারে। তাই একই লেখা বারবার এলে লাভ হয়, প্রতিটি prompt আলাদা হলে নয়।
- শুধু কিছু model এটি support করে, আর পুনরায় ব্যবহার হবেই এমন নিশ্চয়তা নেই।

Caching তৈরি উত্তর জমা রাখে না। Model প্রতিবার নতুন উত্তরই লেখে।

### Inference parameter

**Inference** মানে train করা model ব্যবহার করা। **Inference parameter** হলো একটি setting, যা আপনি request-এর সঙ্গে পাঠান। এটি শুধু এই একটি উত্তর বদলায়। এটি model-কে train করে না, বদলায়ও না।

Model একবারে একটি token লেখে। প্রতিটি token-এর জন্য তার কাছে সম্ভাব্য শব্দের একটি তালিকা থাকে, সঙ্গে প্রতিটির সম্ভাবনা। উদাহরণটি আপনি দিন 8-এ দেখেছেন। এই বাক্যটি নিন: "I hear the hoof beats of…":

| সম্ভাব্য শব্দ | সম্ভাবনা |
| --- | ---: |
| horses | 70% |
| zebras | 20% |
| unicorns | 10% |

নিচের প্রথম তিনটি parameter ঠিক করে model এই তালিকা থেকে কীভাবে বাছবে। শেষ দুটি ঠিক করে কখন থামবে।

| Parameter | কী করে | কম মান | বেশি মান |
| --- | --- | --- | --- |
| **Temperature** | কম সম্ভাবনার token-এর সুযোগ কমায় বা বাড়ায় | স্থির, প্রায় একই উত্তর: প্রায় সবসময় "horses" | বৈচিত্র্যময়, সৃজনশীল: "unicorns"-ও সত্যিকারের সুযোগ পায় |
| **Top K** | শুধু সবচেয়ে সম্ভাব্য K-টি শব্দ রাখে | K = 2 হলে থাকে "horses" ও "zebras" | আরও বেশি শব্দ থাকে |
| **Top P** | সবচেয়ে সম্ভাব্য শব্দগুলো রাখে, যেগুলো মিলে P-তে পৌঁছায় | P = 0.7 হলে থাকে শুধু "horses" | P = 0.9 হলে থাকে "horses" ও "zebras" |
| **Maximum output length** | উত্তরের token সীমিত করে | ছোট ও সস্তা, তবে উত্তর কেটে যেতে পারে | লম্বা উত্তরের জায়গা থাকে |
| **Stop sequences** | Model নির্দিষ্ট একটি লেখা লিখলে উত্তর শেষ করে | — | — |

- Top K গোনে **কয়টি শব্দ**। Top P যোগ করে **সম্ভাবনা**।
- Maximum length একটি **সীমা, লক্ষ্য নয়**। Model এটি মাথায় রেখে লেখে না, তাই উত্তর বাক্যের মাঝখানে শেষ হতে পারে। ছোট উত্তর চাইলে সেটিও বলুন: "Answer in two sentences."
- Output token-এর দাম সাধারণত input token-এর চেয়ে বেশি, তাই length-এর সীমা আপনার বাজেট রক্ষা করে।
- নির্দিষ্ট format-এ stop sequence কাজে লাগে। যেমন `END` বা পরের `Question:`-এ থামা।

### কোন কাজে কোন setting

| কাজ | Temperature ও top P | Length |
| --- | --- | --- |
| ডেটা বের করা, classify করা, document থেকে উত্তর দেওয়া | কম | ছোট |
| বিজ্ঞাপনের আইডিয়া, গল্প, নাম লেখা | বেশি | যতটা দরকার |
| Report-এর সারাংশ করা | কম | মাঝারি, আর কত লম্বা হবে তা prompt-এ বলুন |

কম temperature উত্তরকে বেশি **একরকম** করে, বেশি **সত্য** করে না। Model ভুল কিছু শিখে থাকলে শান্তভাবে সেটিই বারবার বলে। আপনার নিজের ডেটা নিয়ে সত্য উত্তর চাইলে model-কে সেই ডেটা দিন। দিন 16-এ এটি আছে।

Temperature বা top P-র একটি বদলান, দুটি একসঙ্গে নয়। নইলে কোনটির প্রভাব পড়ল তা বোঝা যাবে না।

> সব model সব parameter নেয় না। সাম্প্রতিক কিছু model-এর ক্ষেত্রে Bedrock documentation বলে temperature ও top P default-এ রাখতে, আর top K সেখানে চলে না। পরীক্ষার জন্য table-এর প্রভাবগুলো শিখুন। বাস্তব project-এ model card পড়ুন।

## Exam traps and keywords

| প্রশ্নে যা দেখবেন | যা ভাববেন |
| --- | --- |
| "Consistent", "repeatable", "less random" | Temperature কমান |
| "More creative", "more varied ideas" | Temperature বা top P বাড়ান |
| "Answers are cut off" | Maximum output length বাড়ান |
| "Answers are too long and too expensive" | Output length সীমিত করুন, আর ছোট উত্তর চান |
| "Consider only the 10 most likely tokens" | Top K |
| "Stop when the model writes a certain word" | Stop sequence |
| "The same long document in every request" | Prompt caching |
| "Images and text in one request" | Multi-modal model |
| "Simple task, high volume, lowest cost" | ছোট model |
| "Doesn't fit into the prompt" | আরও বড় context window |

- **ফাঁদ: সবচেয়ে বড় model-ই সেরা পছন্দ।** সেরা model হলো প্রয়োজন মেটায় এমন সবচেয়ে ছোটটি।
- **ফাঁদ: temperature 0 দিলে hallucination বন্ধ হয়।** এটি এলোমেলো ভাব কমায়, ভুল কমায় না।
- **ফাঁদ: inference parameter model-কে train করে।** এগুলো শুধু বর্তমান request-এ প্রভাব ফেলে।
- **ফাঁদ: maximum length input নিয়ন্ত্রণ করে।** এটি উত্তর সীমিত করে। কতটা ঢুকবে তা সীমিত করে context window।

## Hands-on lab

`aif-prompts` lab ব্যবহার করুন। Level 2 করুন, **inference parameter** নিয়ে। Level 3 ও 4 আসবে দিন 18-এ, আর Level 5 ও 6 দিন 19-এ।

- [ ] শুরু করার আগে লিখুন, কম ও বেশি temperature-এ কী হবে বলে মনে করেন।
- [ ] Level 2 একটি ভাষায় করুন: Python বা Node.js।
- [ ] একবারে একটি parameter বদলান, আর একই prompt কয়েকবার চালান। উত্তর ভালো কি না শুধু তা নয়, উত্তরগুলো কতটা আলাদা তা দেখুন।
- [ ] খুব ছোট output limit দিন। আগেভাগে শেষ হওয়া উত্তর আর response-এর stop reason খুঁজুন।
- [ ] একটি stop sequence যোগ করুন, আর উত্তর কোথায় শেষ হয় দেখুন।
- [ ] ফলাফল আপনার ধারণার সঙ্গে মিলিয়ে দেখুন। Simulator ব্যবহার করলে লেখাগুলো বানানো, তাই request ও response-এর field দেখুন।
- [ ] কাগজে এই তিনটি কাজের জন্য model-এর ধরন ও setting বেছে নিন, তারপর নমুনা উত্তরের সঙ্গে মেলান।

| কাজ | নমুনা উত্তর |
| --- | --- |
| মাসে 20 লাখ support email পাঁচটি দলে ভাগ করা | ছোট text model, কম temperature, খুব ছোট output |
| নতুন café-র জন্য 20টি নাম প্রস্তাব করা | ছোট বা মাঝারি text model, বেশি temperature |
| ক্ষতিগ্রস্ত parcel-এর ছবি নিয়ে প্রশ্নের উত্তর দেওয়া | Image input নেয় এমন multi-modal model, কম temperature |

- [ ] Lab-এর শেষের clean-up করুন।

## Flashcards

- কম temperature কী করে? :: Model সবচেয়ে সম্ভাব্য token বেছে নেয়, তাই উত্তর বেশি একরকম হয়।
- Top K ও top P-র পার্থক্য কী? :: Top K নির্দিষ্ট সংখ্যক শব্দ রাখে। Top P সেই শব্দগুলো রাখে, যেগুলো মিলে সম্ভাবনার একটি অংশে পৌঁছায়।
- উত্তর maximum output length-এ পৌঁছালে কী হয়? :: উত্তর কেটে যায়, এমনকি বাক্যের মাঝখানেও।
- Stop sequence কী? :: একটি লেখা, model যেটি লিখলেই উত্তর শেষ হয়।
- Inference parameter কি model বদলায়? :: না। শুধু বর্তমান request-এ প্রভাব ফেলে।
- Prompt caching কী কমায়? :: Latency আর বারবার আসা input token-এর খরচ।
- Prompt caching-এর জন্য স্থির লেখা কোথায় থাকে? :: Prompt-এর শুরুতে, আর বদলানো অংশ শেষে।
- Context window কী? :: Model একবারে সর্বোচ্চ যতটা লেখা নিয়ে কাজ করতে পারে, token-এ মাপা।
- কোন আকারের model আগে পরীক্ষা করবেন? :: প্রয়োজন মেটাতে পারে এমন সবচেয়ে ছোটটি।
- Modality মানে কী? :: Model যে ধরনের ডেটা নেয় বা দেয়, যেমন text, image, audio বা video।
- Temperature 0 কি hallucination ঠেকায়? :: না। উত্তর বেশি একরকম হয়, বেশি সঠিক হয় না।

## Sources

- [Exam guide: domain 3](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/ai-practitioner-01-domain3.html)
- [Inference parameters](https://docs.aws.amazon.com/bedrock/latest/userguide/inference-parameters.html)
- [InferenceConfiguration](https://docs.aws.amazon.com/bedrock/latest/APIReference/API_runtime_InferenceConfiguration.html)
- [Prompt caching](https://docs.aws.amazon.com/bedrock/latest/userguide/prompt-caching.html)
- [Models at a glance](https://docs.aws.amazon.com/bedrock/latest/userguide/model-cards.html)
- [Model card with limited sampling parameters](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-anthropic-claude-opus-5-6.html)
- [Supported models for fine-tuning](https://docs.aws.amazon.com/bedrock/latest/userguide/custom-model-supported.html)
- [Intelligent prompt routing](https://docs.aws.amazon.com/bedrock/latest/userguide/prompt-routing.html)
- [Generative AI Lens: right-size the model](https://docs.aws.amazon.com/wellarchitected/latest/generative-ai-lens/gencost01-bp01.html)
- [Amazon Bedrock pricing](https://aws.amazon.com/bedrock/pricing/)

## Question 1

**Domain:** Applications of Foundation Models
**Topic:** Temperature

একটি insurance company চিঠি থেকে claim number ও তারিখ বের করতে একটি foundation model ব্যবহার করে। একই চিঠিতে কখনো কখনো ভিন্ন ভাষায় লেখা ফলাফল আসে। Company চায় ফলাফল যতটা সম্ভব একরকম হোক।

Company-র কোন পরিবর্তনটি করা উচিত?

- A. Top K-র মান বাড়ানো
- B. Maximum output length বাড়ানো
- C. Temperature কমানো
- D. Prompt caching চালু করা

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** কম temperature-এ model সবচেয়ে সম্ভাব্য token বেছে নেয়, তাই বারবার request করলেও ফলাফল কাছাকাছি থাকে। Top K বাড়ালে আরও কম সম্ভাব্য token ঢোকে, ফলে বৈচিত্র্য বাড়ে। বড় output limit শুধু লম্বা উত্তরের জায়গা দেয়। Prompt caching সময় ও input-এর খরচ বাঁচায়, কিন্তু model প্রতিটি উত্তর নতুন করেই লেখে।

</details>

## Question 2

**Domain:** Applications of Foundation Models
**Topic:** Stop sequences

একটি foundation model একটি training company-র জন্য quiz-এর প্রশ্ন লেখে। প্রতিটি প্রশ্নের পরে এটি `END` লেখে, তারপর এমন কিছু নোট যোগ করে যা কারও দরকার নেই। Application-এর শুধু `END`-এর আগের লেখাটুকু পাওয়া উচিত।

Company-র কোন setting বদলানো উচিত?

- A. Stop sequence হিসেবে `END` যোগ করা
- B. Temperature বাড়ানো
- C. Top K-এর মান কমানো
- D. Maximum output length বাড়ানো

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Model নির্দিষ্ট লেখাটি লিখলেই stop sequence উত্তর শেষ করে দেয়। বেশি temperature লেখায় বৈচিত্র্য আনে। কম top K-তে প্রতিটি token-এর জন্য কম সম্ভাব্য শব্দ থাকে, কিন্তু নির্দিষ্ট শব্দে উত্তর শেষ হয় না। Maximum length বাড়ালে নোট লেখার জায়গা আরও বাড়ে।

</details>

## Question 3

**Domain:** Applications of Foundation Models
**Topic:** Prompt caching

Amazon Bedrock-এ একটি assistant 200 পৃষ্ঠার একটি safety manual নিয়ে প্রশ্নের উত্তর দেয়। প্রতিটি প্রশ্নের সঙ্গে পুরো manual পাঠানো হয়, আর ঘণ্টায় শত শত প্রশ্ন আসে। Company model বা prompt-এর বিষয়বস্তু না বদলে input-এর খরচ ও অপেক্ষার সময় কমাতে চায়।

Company-র কী ব্যবহার করা উচিত?

- A. বেশি temperature
- B. একটি stop sequence
- C. Top P-র কম মান
- D. Prompt caching

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** প্রতিটি request একই লম্বা লেখা দিয়ে শুরু হয়, তাই তার process করা রূপ আবার ব্যবহার করা যায়। এতে latency ও input token-এর খরচ কমে। Temperature ও top P পরের token বাছাই বদলায়, কতটা input process হয় তা নয়। Stop sequence output ছোট করতে পারে, কিন্তু manual প্রতিবার পুরোটাই process হতো।

</details>

## Question 4

**Domain:** Applications of Foundation Models
**Topic:** Maximum output length

একটি travel company ভ্রমণের বর্ণনা লিখতে একটি foundation model ব্যবহার করে। অনেক বর্ণনা বাক্যের মাঝখানে শেষ হয়ে যায়। লেখার ধরন ও তথ্য ঠিক আছে।

সবচেয়ে সম্ভাব্য (MOST likely) কারণ কোনটি?

- A. Temperature খুব কম
- B. Maximum output length খুব ছোট
- C. Model image support করে না
- D. Top K-র মান খুব বেশি

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** উত্তর output token-এর সর্বোচ্চ সংখ্যায় পৌঁছালে লেখা সঙ্গে সঙ্গে থেমে যায়, এমনকি বাক্যের ভেতরেও। Temperature ও top K কোন শব্দ আসবে তাতে প্রভাব ফেলে, লেখা কোথায় কাটবে তাতে নয়। শুধু text-এর কাজে image support-এর কোনো ভূমিকা নেই।

</details>

## Question 5

**Domain:** Applications of Foundation Models
**Topic:** Selection criteria

একটি company জাপান, ব্রাজিল ও জার্মানির customer-দের জন্য live chat চালু করতে চায়। Customer-রা নিজের ভাষায় ছোট text প্রশ্ন লেখেন, আর দুই সেকেন্ডের মধ্যে উত্তর আশা করেন।

Model বাছাইয়ের জন্য কোন দুটি মানদণ্ড সবচেয়ে গুরুত্বপূর্ণ (MOST)? (Select TWO.)

- A. Video output-এর support
- B. Multilingual support
- C. খুব লম্বা document-এর support
- D. কম latency
- E. Image style-এর সংখ্যা

<details>
<summary>Answer</summary>

**Answer:** B, D

**Explanation:** Customer-রা তিনটি ভাষায় লেখেন এবং দ্রুত উত্তর চান, তাই ভাষার support ও latency-ই আসল। Text chat-এ video output ও image style-এর কোনো ভূমিকা নেই। প্রশ্নগুলো ছোট, তাই খুব লম্বা document-এর support বাড়তি কিছু দেয় না।

</details>
