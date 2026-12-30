# দিন 4: কখন AI ব্যবহার করবেন, আর কখন করবেন না

**Domain:** Fundamentals of AI and ML (20%)

সব সমস্যার সমাধান AI নয়। পরীক্ষায় প্রায়ই একটি ব্যবসায়িক প্রয়োজন দিয়ে জানতে চাওয়া হয় কোনটি মানায়: একটি সহজ নিয়ম, একটি traditional ML model, নাকি একটি foundation model। আজ শিখবেন কীভাবে সিদ্ধান্ত নেবেন।

## Objectives

- [ ] AI যে তিনভাবে মূল্য যোগ করে, তা বলা
- [ ] AI কখন ভুল পছন্দ, তা চেনা
- [ ] Regression, classification ও clustering-এর মধ্যে বেছে নেওয়া
- [ ] ব্যবসায়িক সমস্যাকে AI-এর বাস্তব ব্যবহারের সঙ্গে মেলানো
- [ ] Traditional ML ও foundation model-এর মধ্যে বেছে নেওয়া

## Core concepts

### AI কোথায় মূল্য যোগ করে

| মূল্য | অর্থ | উদাহরণ |
| --- | --- | --- |
| **Decision support** | AI একজন মানুষকে ভালো তথ্য দেয়, সিদ্ধান্ত নেন মানুষ | ডাক্তারের কোন X-ray আগে দেখা উচিত, model তা চিহ্নিত করে |
| **Scalability** | কাজ বাড়ে, কিন্তু team বড় করতে হয় না | দিনে দশ লাখ email বাছাই |
| **Automation** | বারবার করা কাজ নিজে নিজে চলে | Invoice পড়ে একটি form পূরণ করা |

দুটি শর্ত সত্য হলে AI ভালো মানায়:

- **আপনি নিয়ম লিখে শেষ করতে পারেন না।** Spam email-এর সব লক্ষণ কেউ লিখে দিতে পারে না, কিন্তু হাজার হাজার উদাহরণে pattern দেখা যায়।
- **হাতে কাজ বাড়ানো যায় না।** একজন মানুষ একশ ছবি দেখতে পারেন, এক কোটি নয়।

সঙ্গে লাগে যথেষ্ট ভালো ডেটা, আর এমন ব্যবসা যা কিছু ভুল মেনে নিতে পারে।

### কখন AI ভুল পছন্দ

ML একটি **অনুমান** দেয়, আর অনুমান ভুল হতে পারে। AI ভালো পছন্দ নয়, যখন:

- **একদম সঠিক ফল দরকার।** কর, সুদ ও বেতন স্থির formula মেনে হয়। সাধারণ code ব্যবহার করুন। **Deterministic** system একই input-এ প্রতিবার একই সঠিক ফল দেয়।
- **একটি সহজ নিয়মই যথেষ্ট।** "AU$50-এর বেশি হলে delivery বিনা মূল্যে" লিখতে এক লাইন code লাগে।
- **লাভের চেয়ে খরচ বেশি।** ডেটা, তৈরি, চালানো ও রক্ষণাবেক্ষণের খরচ যোগ করুন, তারপর যা বাঁচবে তার সঙ্গে মেলান।
- **যথেষ্ট উপযুক্ত ডেটা নেই**, আর কোনো তৈরি model-ও মানায় না।
- **ভুলের পরিণতি খুব গুরুতর হবে**, আর কেউ ফল যাচাই করতে পারবে না।
- **প্রতিটি সিদ্ধান্ত পুরোপুরি ব্যাখ্যা করতে হবে**, আর model তা পারে না।

**লাভ ও খরচের উদাহরণ:** একটি model-এর খরচ বছরে AU$60,000, আর এতে 100 ঘণ্টা কাজ বাঁচে, যার মূল্য AU$5,000। নিখুঁত কাজ করলেও এটি বানাবেন না।

### তিনটি technique

| Technique | যে প্রশ্নের উত্তর দেয় | ফল | শেখার ধরন | উদাহরণ |
| --- | --- | --- | --- | --- |
| **Regression** | কত? কয়টি? | একটি সংখ্যা | Supervised | একটি বাড়ির দাম |
| **Classification** | কোন category? | জানা তালিকার একটি category | Supervised | Spam নাকি spam নয় |
| **Clustering** | কোনগুলো একসঙ্গে যায়? | আগে কেউ ঠিক করেনি এমন দল | Unsupervised | একই রকম customer-দের দল |

- **Binary** classification-এ দুটি category থাকে, যেমন fraud বা fraud নয়। **Multiclass** classification-এ আরও বেশি থাকে, যেমন বই, film বা পোশাক।
- Technique ঠিক হয় ফল দেখে, বিষয় দেখে নয়। "এই machine কত দিন পরে নষ্ট হবে?" হলো regression। "এটি কি এই সপ্তাহে নষ্ট হবে?" হলো classification।
- Classification ও clustering দুটিই জিনিসকে দলে ভাগ করে। Classification-এ **category আগে থেকে জানা**। Clustering-এ model নিজে দল খুঁজে নেয়।

### বাস্তব ব্যবহার

| ব্যবহার | কী করে | ব্যবসার উদাহরণ |
| --- | --- | --- |
| **Computer vision** | ছবি ও video বোঝে | উৎপাদনের line-এ নষ্ট product খোঁজা |
| **NLP** | ভাষা বোঝে | Review-এর মেজাজ বোঝা |
| **Speech recognition** | কথাকে লেখায় বদলায় | Meeting-এর subtitle |
| **Recommendations** | একজনের কী ভালো লাগতে পারে, তা জানায় | "Customers also bought" |
| **Fraud detection** | সন্দেহজনক কাজ খোঁজে | অদ্ভুত একটি card payment থামানো |
| **Forecasting** | আগের মান থেকে ভবিষ্যতের মান অনুমান করে | আগামী মাসের চাহিদা |
| **Knowledge bases** | Company-র document নিয়ে প্রশ্ন করতে দেয় | "আমাদের ছুটির নিয়ম কী?" |
| **Agentic AI** | লক্ষ্যের দিকে কয়েকটি ধাপ শেষ করে | শুরু থেকে শেষ পর্যন্ত একটি refund সামলানো |

এর অনেকগুলোর জন্য AWS-এর তৈরি service দিন 5-এ আছে। পুরোনো course-এ এমন দুটি service-ও শেখানো হয়, যা **নতুন customer-দের জন্য বন্ধ**: Amazon Forecast ও Amazon Fraud Detector। Exam guide-এর in-scope service-এর তালিকায় কোনোটিই নেই। তবে এই ব্যবহারগুলো পরীক্ষায় আছে, তাই সমস্যার ধরন শিখুন। Amazon SageMaker AI দুটি কাজই করতে পারে।

### Traditional ML না foundation model?

**Traditional ML model** একটি কাজের জন্য train করা হয়, সাধারণত আপনার নিজের ডেটা দিয়ে। **Foundation model (FM)** খুব বড় একটি model, যা বিস্তৃত ও সাধারণ ডেটা দিয়ে train করা। নতুন training ছাড়াই এটি অনেক কাজ করতে পারে।

| প্রশ্ন | Traditional ML | Foundation model |
| --- | --- | --- |
| সাধারণ কাজ | ছোট পরিসরের একটি অনুমান | অনেক কাজ: লেখা, সারাংশ, উত্তর, chat |
| সাধারণ ডেটা | Structured table | লেখা, ছবি ও অন্য unstructured data |
| নিজের training data | লাগে | শুরু করতে প্রায়ই লাগে না |
| একই input-এ একই উত্তর? | সাধারণত | সব সময় নয় |
| সিদ্ধান্ত ব্যাখ্যা করা | সহজতর, বিশেষ করে সরল model-এ | কঠিন |
| প্রতিটি অনুমানের খরচ | সাধারণত কম | প্রতি request-এ সাধারণত বেশি |
| প্রথম version-এর গতি | ধীর: ডেটা জোগাড় ও train করতে হয় | দ্রুত: একটি prompt লিখুন |

তিন ধরনের সীমা প্রায়ই সিদ্ধান্ত ঠিক করে দেয়:

- **Regulation।** একটি bank-কে হয়তো প্রতিটি প্রত্যাখ্যাত ঋণের কারণ জানাতে হয়।
- **Explainability।** এর মানে model কেন একটি ফল দিল, তা মানুষ বুঝতে পারে। ছোট একটি decision tree-র মতো সরল model তার ধাপগুলো দেখাতে পারে। Decision tree হলো পরপর কয়েকটি হ্যাঁ/না প্রশ্ন, যার শেষে একটি ফল আসে।
- **Operational constraints।** এর মধ্যে আছে খরচ, উত্তরের সময়, হাতে থাকা দক্ষতা ও model কোথায় চলবে। ছোট model network ছাড়াই একটি device-এ চলতে পারে।

### সিদ্ধান্ত নেওয়ার একটি উপায়

```flow
একটি স্থির নিয়ম বা formula কি একদম সঠিক সমাধান দিতে পারে?
**হ্যাঁ**: সাধারণ code লিখুন | **না**: পরের ধাপে যান
লাভ কি খরচের চেয়ে বেশি, আর কিছু ভুল কি মেনে নেওয়া যায়?
**না**: AI ব্যবহার করবেন না, বা একজন মানুষকে দায়িত্বে রাখুন | **হ্যাঁ**: পরের ধাপে যান
ফলটি কী হতে হবে?
**Table থেকে একটি সংখ্যা, category বা দল**: traditional ML | **নতুন content, কথোপকথন বা মুক্ত লেখা**: foundation model
```

এটি শুরু করার একটি পথ, আইন নয়। মিশ্রণ খুব সাধারণ: একটি নিয়ম সীমা দেখে, একটি model score দেয়, আর কঠিন ক্ষেত্রে সিদ্ধান্ত নেন একজন মানুষ।

## Exam traps and keywords

| প্রশ্নে যা দেখবেন | যা ভাববেন |
| --- | --- |
| "Exact", "deterministic", "fixed formula" | সাধারণ code-এ নিয়ম, AI নয় |
| "Predict a price, amount or temperature" | Regression |
| "Assign to one of these categories" | Classification |
| "Discover customer segments, no labels" | Clustering |
| "Must explain each decision to a regulator" | সরল ও ব্যাখ্যাযোগ্য traditional model |
| "Summarise, draft, chat" | Foundation model |
| "Structured historical data, one prediction" | Traditional ML |
| "A person makes the final decision" | Decision support |

- **ফাঁদ: সবচেয়ে নতুন প্রযুক্তিই সেরা উত্তর।** প্রয়োজন মেটায় এমন সবচেয়ে সহজ সমাধানই পরীক্ষায় ঠিক।
- **ফাঁদ: সঠিক হিসাবের জন্য foundation model।** এর উত্তর ভুল হতে পারে, বদলাতেও পারে। Code ব্যবহার করুন।
- **ফাঁদ: সংখ্যা মানেই regression।** "category 3"-এর মতো code একটি category, তাই এটি classification।
- **ফাঁদ: clustering আপনার category-তে জিনিস ভাগ করে।** এটি নিজের মতো দল খুঁজে নেয়।
- **ফাঁদ: বেশি নির্ভুল model সব সময় জেতে।** আইন ব্যাখ্যা চাইলে, কেউ ব্যাখ্যা করতে পারে না এমন model হয়তো ব্যবহারই করা যাবে না।

## Hands-on lab

এটি কাগজে করার অনুশীলন। প্রায় 35 মিনিট নিন।

- [ ] তিন column-এর এক page-এর একটি decision guide লিখুন: নিয়ম, traditional ML ও foundation model। প্রতিটি column-এ লিখুন কখন ব্যবহার করবেন, কখন করবেন না, আর দুটি উদাহরণ।
- [ ] শুরুর আগে একজন manager-কে যে পাঁচটি প্রশ্ন করবেন, সেগুলো ওপরে যোগ করুন।
- [ ] নিচের ছয়টি case-এ আপনার guide যাচাই করুন। আগে নমুনা উত্তর ঢেকে রাখুন।
- [ ] Guide যেখানে ভুল উত্তর দিয়েছে বা উত্তর দেয়নি, সেখানে বদলান।

Case-গুলো:

1. একটি invoice-এর বিক্রয় কর হিসাব করা।
2. বয়স, চলা দূরত্ব ও brand থেকে একটি পুরোনো গাড়ির বিক্রয়মূল্য অনুমান করা।
3. প্রতিটি customer email-এর একটি ভদ্র উত্তরের খসড়া লেখা।
4. ঋণের সিদ্ধান্ত নেওয়া। আইন অনুযায়ী প্রতিটি প্রত্যাখ্যানের স্পষ্ট কারণ দিতে হয়।
5. একটি sports club-এর 80,000 সদস্যের মধ্যে স্বাভাবিক দল খুঁজে বের করা।
6. Bill-এর শেষ তারিখের তিন দিন আগে একটি reminder পাঠানো।

| Case | নমুনা উত্তর | কারণ |
| --- | --- | --- |
| 1 | নিয়ম | স্থির formula, আর ভুল মেনে নেওয়া যায় না |
| 2 | Traditional ML, regression | Structured data থেকে একটি সংখ্যা |
| 3 | Foundation model | অনেক রকম message-এর জন্য নতুন লেখা |
| 4 | Traditional ML, সরল ও ব্যাখ্যাযোগ্য classifier, কঠিন ক্ষেত্রে একজন মানুষ | দুটি category, আর কারণ দিতে হবে |
| 5 | Traditional ML, clustering | দলগুলো কেউ আগে ঠিক করেনি |
| 6 | নিয়ম | তারিখের একটি সহজ হিসাব |

**Manager-এর জন্য নমুনা প্রশ্ন:** কোন সিদ্ধান্ত বা কাজটি ভালো হবে? উত্তর ভুল হলে কী হবে? আমাদের কি এটি ব্যাখ্যা করতে হবে? আমাদের কী ডেটা আছে? বছরে এর মূল্য কত, আর কত খরচ করা যাবে?

## Flashcards

- AI যে তিনভাবে মূল্য যোগ করে, বলুন। :: Decision support, scalability ও automation।
- Deterministic মানে কী? :: একই input সব সময় একই ফল দেয়।
- বেতনের হিসাবে কী ব্যবহার করা উচিত? :: সাধারণ code-এ স্থির নিয়ম, AI নয়।
- Regression কী অনুমান করে? :: একটি সংখ্যা।
- Classification কী অনুমান করে? :: জানা তালিকার একটি category।
- Clustering কী করে? :: Label ছাড়া ডেটায় দল খুঁজে বের করে।
- "এই customer কি চলে যাবেন: হ্যাঁ না না?" কোন technique? :: Binary classification।
- Foundation model কী? :: বিস্তৃত ডেটা দিয়ে train করা খুব বড় একটি model, যা অনেক কাজ করতে পারে।
- Explainability মানে কী? :: Model কেন একটি ফল দিল, তা মানুষ বুঝতে পারে।
- Traditional ML প্রায়ই কখন foundation model-এর চেয়ে ভালো? :: Structured data থেকে ছোট পরিসরের একটি অনুমানে, বা যখন সিদ্ধান্ত ব্যাখ্যা করতে হয়।
- Amazon Forecast ও Amazon Fraud Detector কি নতুন customer-দের জন্য খোলা? :: না, দুটিই নতুন customer-দের জন্য বন্ধ।

## Sources

- [Exam guide: domain 1](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/ai-practitioner-01-domain1.html)
- [In-scope services](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/aif-01-in-scope-services.html)
- [When to use machine learning](https://docs.aws.amazon.com/machine-learning/latest/dg/when-to-use-machine-learning.html)
- [Types of ML models](https://docs.aws.amazon.com/machine-learning/latest/dg/types-of-ml-models.html)
- [Supervised and unsupervised learning compared](https://aws.amazon.com/compare/the-difference-between-machine-learning-supervised-and-unsupervised/)
- [What are foundation models?](https://aws.amazon.com/what-is/foundation-models/)
- [Data differences between generative AI and traditional ML](https://docs.aws.amazon.com/prescriptive-guidance/latest/strategy-data-considerations-gen-ai/differences.html)
- [Amazon Bedrock or Amazon SageMaker AI?](https://docs.aws.amazon.com/decision-guides/latest/decision-guides/bedrock-or-sagemaker.html)
- [Amazon Forecast availability](https://docs.aws.amazon.com/forecast/latest/dg/what-is-forecast.html)
- [Amazon Fraud Detector availability](https://docs.aws.amazon.com/frauddetector/latest/ug/what-is-frauddetector.html)

## Question 1

**Domain:** Fundamentals of AI and ML
**Topic:** When not to use AI

একটি company-কে চুক্তিতে স্থির করা formula দিয়ে সঞ্চয়ী হিসাবের সুদ বের করতে হবে। ফল একদম সঠিক এবং প্রতিবার একই হতে হবে।

কোন সমাধানটি সবচেয়ে (MOST) উপযুক্ত?

- A. Formula-টি প্রয়োগ করে এমন একটি program
- B. বিস্তারিত prompt সহ একটি foundation model
- C. আগের সুদ দিয়ে train করা একটি regression model
- D. হিসাবগুলো দলে ভাগ করে এমন একটি clustering model

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** জানা formula ও একদম সঠিক ফলের জন্য সাধারণ code লাগে, অনুমান নয়। Foundation model ভুল করতে পারে, আর উত্তর বদলাতেও পারে। Regression model সংখ্যাটি শুধু অনুমান করে। Clustering একই রকম হিসাব খুঁজে বের করে, কোনো সুদ হিসাব করে না।

</details>

## Question 2

**Domain:** Fundamentals of AI and ML
**Topic:** ML techniques

একটি energy company অনুমান করতে চায় আগামী মাসে প্রতিটি বাড়ি কত kilowatt-hour ব্যবহার করবে। তাদের কাছে পাঁচ বছরের আগের ব্যবহারের ডেটা আছে।

Company-র কোন ML technique ব্যবহার করা উচিত?

- A. Clustering
- B. Binary classification
- C. Regression
- D. Multiclass classification

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** ফলটি একটি সংখ্যা, তাই এটি regression। Clustering label ছাড়া ডেটায় দল খুঁজে বের করে। দুই ধরনের classification-ই জানা তালিকা থেকে একটি category বাছে, পরিমাণ নয়।

</details>

## Question 3

**Domain:** Fundamentals of AI and ML
**Topic:** Traditional ML or foundation model

একটি ঋণদাতা প্রতিষ্ঠান আগের structured data থেকে অনুমান করতে চায় একজন আবেদনকারী ঋণ শোধ করবেন কি না। একটি নিয়ন্ত্রক সংস্থা চায়, প্রতিটি বিষয় প্রতিটি সিদ্ধান্তে কীভাবে প্রভাব ফেলেছে তার স্পষ্ট ব্যাখ্যা থাকুক।

কোন পদ্ধতি এই চাহিদাগুলো সবচেয়ে ভালো (BEST) পূরণ করে?

- A. প্রতিটি সিদ্ধান্তের কারণ লিখে দেয় এমন একটি foundation model
- B. Diffusion-ভিত্তিক একটি ছবি তৈরির model
- C. শুধু নির্ভুলতার জন্য বাছা একটি বড় neural network
- D. একটি সরল traditional model, যেমন ছোট একটি decision tree

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** ছোট একটি decision tree structured data-র সঙ্গে মানায়, আর প্রতিটি ফলের পেছনের ধাপ দেখায়। Foundation model বিশ্বাসযোগ্য একটি কারণ লিখতে পারে, যা তার উত্তরের আসল কারণ নয়। ছবি তৈরির সঙ্গে এই কাজের কোনো সম্পর্ক নেই। বড় neural network নির্ভুল হতে পারে, কিন্তু তার সিদ্ধান্ত ব্যাখ্যা করা কঠিন।

</details>

## Question 4

**Domain:** Fundamentals of AI and ML
**Topic:** ML techniques

একটি streaming company-র কাছে সদস্যরা কী দেখেন তার ডেটা আছে। Marketing-এর জন্য তারা সদস্যদের স্বাভাবিক দল খুঁজে বের করতে চায়। তাদের কাছে দলের কোনো তালিকা বা label নেই।

কোন technique এই প্রয়োজনের সঙ্গে মানায়?

- A. Regression
- B. Clustering
- C. Classification
- D. Speech recognition

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Clustering label ছাড়া ডেটায় দল খুঁজে বের করে। Regression একটি সংখ্যা অনুমান করে। Classification-এ training-এর আগেই category জানা থাকতে হয়। Speech recognition কথাকে লেখায় বদলায়।

</details>

## Question 5

**Domain:** Fundamentals of AI and ML
**Topic:** Where AI adds value

একজন manager পাঁচটি কাজের তালিকা করেছেন, আর শুধু যেখানে মূল্য যোগ হয় সেখানেই AI ব্যবহার করতে চান।

কোন দুটি (TWO) কাজ AI-এর জন্য উপযুক্ত? (Select TWO.)

- A. সঠিক মোট পেতে একটি invoice-এর লাইনগুলো যোগ করা
- B. প্রতি ঘণ্টায় হাজার হাজার ছবিতে নষ্ট product খোঁজা
- C. পাঁচবার ভুল password দিলে login block করা
- D. AU$100-এর বেশি order-এ স্থির 10% ছাড় দেওয়া
- E. বিশেষজ্ঞের যাচাইয়ের জন্য অস্বাভাবিক insurance claim চিহ্নিত করা

<details>
<summary>Answer</summary>

**Answer:** B, E

**Explanation:** ছবিতে ক্ষতি ও অস্বাভাবিক claim এমন pattern, যা নিয়ম দিয়ে বর্ণনা করা কঠিন। প্রথম কাজে AI বড় পরিসর সামলায়, আর দ্বিতীয়টিতে একজন মানুষের সিদ্ধান্তে সহায়তা করে। সঠিক মোট, login-এর চেষ্টার সীমা ও স্থির ছাড় সহজ নিয়ম, যা সাধারণ code একদম ঠিকভাবে সামলায়।

</details>
