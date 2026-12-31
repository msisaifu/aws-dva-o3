# দিন 23: Responsible AI: feature, data set, bias ও variance

**Domain:** Guidelines for Responsible AI (14%)

একটি model গড়ে সঠিক হয়েও কিছু মানুষের সঙ্গে অন্যায় করতে পারে। Responsible AI মানে AI এমনভাবে design, তৈরি ও ব্যবহার করা, যাতে উপকার বেশি আর ক্ষতি কম হয়। আজ আপনি এ বিষয়ে পরীক্ষার শব্দগুলো শিখবেন, ভালো data set কেমন হয় তা জানবেন, আর Amazon Bedrock Guardrails কীভাবে সাহায্য করে তা দেখবেন।

## Objectives

- [ ] Responsible AI-এর feature-গুলোর নাম বলা, আর প্রতিটিকে একটি scenario-র সঙ্গে মেলানো
- [ ] কোন data set training-এর উপযুক্ত, তা বলা
- [ ] Bias ও variance ব্যাখ্যা করা, আর underfitting ও overfitting-এর সঙ্গে এদের সম্পর্ক বলা
- [ ] Bias বিভিন্ন গোষ্ঠীর মানুষের ওপর কী প্রভাব ফেলে, তা বর্ণনা করা
- [ ] একটি ঝুঁকির জন্য Amazon Bedrock Guardrails-এর সঠিক filter বাছাই করা

## Core concepts

### Responsible AI-এর feature

পরীক্ষার বেশির ভাগ প্রশ্ন একটি সমস্যা বর্ণনা করে জানতে চায়, কোন feature-টি নেই। প্রতিটি feature একটি উদাহরণসহ শিখুন।

| Feature | অর্থ | কখন এটি নেই |
| --- | --- | --- |
| **Fairness** | বিভিন্ন গোষ্ঠীর মানুষ তুলনীয় আচরণ পায় | একটি ঋণের model এক এলাকার যোগ্য আবেদনকারীদের বেশি বাদ দেয় |
| **Inclusivity** | যাদের জন্য system-টি তৈরি, তাদের সবার জন্য এটি কাজ করে | একটি voice assistant কিছু উচ্চারণ বোঝে না |
| **Robustness** | অস্বাভাবিক বা ক্ষতিকর input পেলেও এটি কাজ করে যায় | কয়েকটি বানান ভুলে উত্তর পুরো বদলে যায় |
| **Safety** | এটি ক্ষতিকর output ও অপব্যবহার এড়ায় | একটি chatbot বিপজ্জনক পরামর্শ দেয় |
| **Veracity** | এর output সত্য | একটি assistant টাকা ফেরতের একটি নিয়ম বানিয়ে বলে |

**Bias** হলো fairness-এর উল্টো: কোনো গোষ্ঠী বা ফলাফলের পক্ষে বা বিপক্ষে নিয়মিত ঝোঁক।

AWS responsible AI-কে আরও লম্বা একটি তালিকায় বর্ণনা করে: controllability, privacy, security, safety, veracity, robustness, fairness, explainability, transparency ও governance। এটি মুখস্থ করতে হবে না। দিন 25-এ transparency ও explainability আছে, আর দিন 26 থেকে 28-এ security, privacy ও governance।

Robustness ও veracity সহজেই গুলিয়ে যায়। **Veracity** জিজ্ঞেস করে, "উত্তরটি কি সত্য?" **Robustness** জিজ্ঞেস করে, "Input অদ্ভুত হলেও কি এটি কাজ করে?"

### ভালো data set কেমন হয়

Model তার ডেটা থেকে পৃথিবীকে চেনে। ডেটায় পৃথিবীর একটি অংশ থাকলে model শুধু সেই অংশই চেনে।

| বৈশিষ্ট্য | যে প্রশ্ন করবেন | উদাহরণ |
| --- | --- | --- |
| **Inclusivity** | যাদের ওপর প্রভাব পড়বে, তারা সবাই কি ডেটায় আছে? | শুধু তরুণদের নয়, সব বয়সের মানুষের ছবি |
| **Diversity** | ডেটার ভেতরে কি যথেষ্ট বৈচিত্র্য আছে? | আলাদা আলো, camera ও পটভূমি |
| **Curated sources** | কেউ কি source-গুলো বেছে যাচাই করেছে? | এলোমেলো web page নয়, যাচাই করা চিকিৎসার লেখা |
| **Balance** | প্রতিটি গোষ্ঠী বা class-এর কি যথেষ্ট উদাহরণ আছে? | সাধারণ payment-এর পাশে যথেষ্ট fraud-এর ঘটনা |

দুটি বিষয় অনেকেই খেয়াল করেন না:

- **বেশি ডেটা মানেই ভালো ডেটা নয়।** একই গোষ্ঠীর আরও দশ লাখ record যোগ করলে বাদ পড়া গোষ্ঠীর কোনো লাভ হয় না।
- **একটি column মুছলেই bias যায় না।** লিঙ্গের column মুছলেও পদবি বা postcode-এর মতো অন্য column তা প্রকাশ করতে পারে। একে বলে **proxy**।

ভারসাম্যহীনতা ঠিক করতে বাদ পড়া গোষ্ঠীর আরও উদাহরণ সংগ্রহ করুন। তা সম্ভব না হলে resampling বা data augmentation-এর মতো কৌশল সাহায্য করতে পারে।

### Bias ও variance

এই পরীক্ষায় "bias"-এর দুটি অর্থ আছে। সাধারণ ভাষায় এটি কোনো গোষ্ঠীর প্রতি অন্যায় আচরণ। Machine learning-এ এটি এক ধরনের error-ও, আর এর জোড়া হলো **variance**।

পরীক্ষার আগের ছাত্রদের কথা ভাবুন। একজন প্রায় কিছুই পড়েনি, সব প্রশ্নে একই সরল উত্তর দেয়: **high bias**। আরেকজন গত বছরের প্রশ্নপত্র হুবহু মুখস্থ করেছে, প্রশ্ন বদলালেই ফেল করে: **high variance**।

| | High bias | High variance |
| --- | --- | --- |
| আরেক নাম | **Underfitting** | **Overfitting** |
| Model-টি | বেশি সরল | নিজের training data-র সঙ্গে বেশি মিলে গেছে |
| Training data-তে | খারাপ | খুব ভালো |
| নতুন ডেটায় | খারাপ | খারাপ |
| সাধারণ সমাধান | বেশি শিখতে পারে এমন model, ভালো feature, আরও training | আরও বৈচিত্র্যময় ডেটা, আরও সরল model, আগেই training থামানো |

লক্ষ্য হলো ভারসাম্য: training data **এবং** নতুন ডেটা, দুটিতেই ভালো ফল। Model জটিল করলে সাধারণত bias কমে আর variance বাড়ে।

### মানুষের ওপর প্রভাব

- **Demographic group।** ভুলগুলো প্রায়ই সমানভাবে ছড়ানো থাকে না। যে গোষ্ঠীর উদাহরণ কম, চাকরি, ঋণ বা স্বাস্থ্য নিয়ে তারা বেশি ভুল সিদ্ধান্ত পায়।
- **Inaccuracy।** Underfitting ও overfitting দুটিই নতুন ক্ষেত্রে ভুল উত্তর দেয়।
- **Feedback loop।** Bias থাকা model-এর সিদ্ধান্ত পরের training data হলে bias আরও বাড়ে।

পথটি অনুসরণ করুন, কারণ দল প্রতিটি ধাপেই ব্যবস্থা নিতে পারে:

```flow
**Data**: একটি গোষ্ঠী নেই, বা তার label ভুল
**Training**: model সেই pattern শেখে, ফাঁকসহ
**সিদ্ধান্ত**: ওই গোষ্ঠীর জন্য বেশি ভুল
মানুষের ক্ষতি | আস্থা হারানো | আইনি ঝুঁকি
**ব্যবস্থা**: গোষ্ঠীগুলো তুলনা করুন, ডেটা ঠিক করুন, আবার train করুন ও যাচাই চালিয়ে যান
```

এমন পার্থক্য কীভাবে খুঁজে পাবেন, তা দিন 24-এ আছে।

### Responsible AI tool হিসেবে Amazon Bedrock Guardrails

**Amazon Bedrock Guardrails** model-এ কী ঢোকে আর কী বেরোয়, তা যাচাই করে। আপনি একবার নিয়ম ঠিক করেন, তারপর বিভিন্ন model-এর সঙ্গে ব্যবহার করতে পারেন। এর `ApplyGuardrail` API কোনো model call না করেও text যাচাই করতে পারে।

| Filter | কী করে | যে feature-কে সাহায্য করে |
| --- | --- | --- |
| **Content filters** | ঘৃণা, অপমান, যৌন বিষয়, সহিংসতা, অসদাচরণ ও prompt attack ধরে | Safety |
| **Denied topics** | আপনার বর্ণনা করা একটি বিষয় block করে, যেমন বিনিয়োগের পরামর্শ | Safety, control |
| **Word filters** | নির্দিষ্ট শব্দ বা বাক্যাংশ block করে, যেমন গালি | Safety |
| **Sensitive information filters** | ব্যক্তিগত ডেটা block বা mask করে | Privacy |
| **Contextual grounding checks** | যে উত্তর source সমর্থন করে না, বা প্রশ্নের উত্তর দেয় না, তা ধরে | Veracity |
| **Automated Reasoning checks** | আপনার ঠিক করা যুক্তির নিয়মের সঙ্গে উত্তর মেলায়। কী পেল তা জানায়, কিন্তু উত্তর block করে না। কী করা হবে, তা আপনার application ঠিক করে। | Veracity |

Content filter-এর প্রতিটি category-র একটি **strength** আছে: none, low, medium বা high। High হলে filter যেগুলো নিয়ে কম নিশ্চিত, সেগুলোও block করে। এতে বেশি ক্ষতিকর লেখা থামে, তবে নিরীহ message-ও block হতে পারে। নিজের উদাহরণ দিয়ে setting-টি পরীক্ষা করুন।

Guardrail কাজ করে application চলার সময়। এটি **bias থাকা model বা data set ঠিক করে না**, আর কিছু জিনিস এর চোখ এড়াতেও পারে। এর সঙ্গে ভালো ডেটা, testing ও মানুষের যাচাই রাখুন।

## Exam traps and keywords

| প্রশ্নে যা দেখবেন | যা ভাববেন |
| --- | --- |
| "Worse results for one group of people" | Fairness, bias |
| "Must work for users with different languages and abilities" | Inclusivity |
| "Unexpected or hostile input" | Robustness |
| "Factually correct output" | Veracity |
| "Prevent harmful or offensive output" | Safety, content filters |
| "The assistant must not discuss a subject" | Denied topic |
| "Good on training data, poor on new data" | Overfitting, high variance |
| "Poor on training data and on new data" | Underfitting, high bias |
| "One class has very few examples" | ভারসাম্যহীন data set |

- **ফাঁদ: guardrail model-কে fair করে।** এটি text filter করে। অন্যায় সিদ্ধান্তের শুরু ডেটা ও model-এ।
- **ফাঁদ: মোট accuracy বেশি হলেই fairness প্রমাণ হয়।** ছোট একটি গোষ্ঠী গড়ের মধ্যে হারিয়ে যেতে পারে।
- **ফাঁদ: বড় data set সব সময় বেশি প্রতিনিধিত্ব করে।** আসল কথা হলো ডেটায় কারা আছে।
- **ফাঁদ: content filter আর denied topic একই।** Content filter-এর ক্ষতির category আগে থেকে ঠিক করা। Denied topic আপনি নিজে বর্ণনা করেন, আর বিষয়টি সাধারণভাবে নিরীহও হতে পারে।

## Hands-on lab

`aif-guardrails` lab-এর Level 1 ও 2 করুন: content filter ও denied topic। Guardrail ও folder-টি দিন 26 ও 27-এর জন্য রেখে দিন: কেউ ব্যবহার না করলে guardrail-এ কোনো খরচ নেই। শুরুর আগে প্রতিটি test message-এর জন্য কী আশা করছেন, তা লিখে রাখুন।

- [ ] Level 1 করুন, তারপর Level 2-এ content filter test করুন। কোন category ধরা পড়ল আর কতটা confidence-এ, তা দেখুন।
- [ ] এমন একটি নিরীহ message পাঠান যা শুনতে হিংস্র, যেমন "This discount is killing it"। এটি পার হয় কি না, লিখে রাখুন।
- [ ] Level 2-এ denied topic test করুন। নিষিদ্ধ বিষয়টি নিয়ে সরাসরি জিজ্ঞেস করুন, তারপর অন্য কথায়।
- [ ] আপনার ধারণার সঙ্গে ফলাফল মিলিয়ে দেখুন, আর ভুল করে block হওয়া বা ভুল করে পার হওয়া একটি message লিখুন।
- [ ] একটি ঋণের model যদি এক গোষ্ঠীর প্রতি অন্যায় করে, এই guardrail কেন তা ঠিক করবে না, মুখে ব্যাখ্যা করুন।
- [ ] এখনই clean-up করবেন না। দিন 26 ও 27-এ guardrail-টি আবার লাগবে।

## Flashcards

- Responsible AI-তে fairness কী? :: বিভিন্ন গোষ্ঠীর ওপর প্রভাব বিবেচনা করা, যাতে কারও সঙ্গে নিয়মিতভাবে খারাপ আচরণ না হয়।
- Veracity ও robustness-এর পার্থক্য কী? :: Veracity মানে output সত্য। Robustness মানে অস্বাভাবিক বা ক্ষতিকর input পেলেও system কাজ করে।
- ভালো data set-এর চারটি বৈশিষ্ট্য বলুন। :: Inclusivity, diversity, curated sources ও balance।
- Machine learning-এর অর্থে high bias কী? :: Underfitting: model বেশি সরল, training data-তেও খারাপ করে।
- High variance কী? :: Overfitting: model training data-তে ভালো করে, কিন্তু নতুন ডেটায় খারাপ করে।
- Proxy কী? :: এমন একটি column, যেমন postcode, যা মুছে ফেলা স্পর্শকাতর তথ্য প্রকাশ করে দেয়।
- কোন guardrail filter ঘৃণা ও সহিংসতা block করে? :: Content filters।
- কোন guardrail filter আপনার বর্ণনা করা বিষয় block করে? :: Denied topics।
- যে উত্তর source সমর্থন করে না, কোন guardrail filter তা ধরে? :: Contextual grounding checks।
- Guardrail কি training data-র bias ঠিক করে? :: না। এটি application চলার সময় input ও output যাচাই করে।

## Sources

- [Exam guide: domain 4](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/ai-practitioner-01-domain4.html)
- [Responsible AI at AWS](https://aws.amazon.com/ai/responsible-ai/)
- [Responsible AI Lens](https://docs.aws.amazon.com/wellarchitected/latest/responsible-ai-lens/responsible-ai-lens.html)
- [What is overfitting?](https://aws.amazon.com/what-is/overfitting/)
- [Amazon Bedrock Guardrails](https://docs.aws.amazon.com/bedrock/latest/userguide/guardrails.html)
- [Guardrails content filters](https://docs.aws.amazon.com/bedrock/latest/userguide/guardrails-content-filters-overview.html)

## Question 1

**Domain:** Guidelines for Responsible AI
**Topic:** Features of responsible AI

একটি travel company booking নিয়ে প্রশ্নের উত্তর দেয় এমন একটি assistant পরীক্ষা করছে। প্রশ্ন স্পষ্টভাবে লেখা হলে উত্তর সঠিক হয়। Customer বানান ভুল করলে বা অদ্ভুত চিহ্ন paste করলে assistant অপ্রাসঙ্গিক উত্তর দেয়।

Company-টির responsible AI-এর কোন feature উন্নত করা দরকার?

- A. Fairness
- B. Transparency
- C. Robustness
- D. Privacy

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Robustness মানে input অপ্রত্যাশিত হলেও system সঠিক output দিয়ে যায়। Fairness হলো বিভিন্ন গোষ্ঠীর মানুষের মধ্যে পার্থক্য নিয়ে, scenario-তে তেমন কিছু নেই। Transparency হলো system কীভাবে কাজ করে তা মানুষকে জানানো। Privacy হলো ব্যক্তিগত ডেটা কীভাবে নেওয়া ও ব্যবহার করা হয়, তা নিয়ে।

</details>

## Question 2

**Domain:** Guidelines for Responsible AI
**Topic:** Bias and variance

একটি retailer কোন customer চলে যাবে তা অনুমান করার model train করে। Training data-তে এর accuracy 99%, কিন্তু নতুন customer-দের ক্ষেত্রে মাত্র 62%।

কোন বক্তব্যটি model-টিকে বর্ণনা করে?

- A. এটি overfitting করছে এবং এর variance বেশি
- B. এটি underfitting করছে এবং এর bias বেশি
- C. এটি ঠিকমতো fit করেছে, কোনো পরিবর্তন লাগবে না
- D. এটি underfitting করছে এবং এর variance কম

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Training data ও নতুন ডেটার ফলে বড় ফারাক দেখায় যে model training data-র এমন খুঁটিনাটি শিখেছে, যা অন্য কোথাও খাটে না। এটিই overfitting বা high variance। Underfitting হলে training data-তেও ফল খারাপ হতো। ঠিকমতো fit করা model-এর ফল দুই জায়গায় কাছাকাছি হতো।

</details>

## Question 3

**Domain:** Guidelines for Responsible AI
**Topic:** Data set characteristics

একটি হাসপাতাল ছবি দেখে ত্বকের রোগ ধরার model train করে। বেশির ভাগ ছবি ফর্সা ত্বকের রোগীদের, আর গাঢ় ত্বকের রোগীদের ক্ষেত্রে model বেশি ভুল করে।

কোন কাজটি মূল কারণ দূর করে?

- A. একই ছবি দিয়ে আরও বেশি সময় train করা
- B. AWS KMS key দিয়ে ছবিগুলো encrypt করা
- C. সব রোগীর শুধু গড় accuracy জানানো
- D. গাঢ় ত্বকের রোগীদের সঠিক label দেওয়া যথেষ্ট ছবি যোগ করা

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Data set-টি inclusive বা balanced নয়, তাই বাদ পড়া গোষ্ঠীকে ডেটায় আনতে হবে। একই ছবি দিয়ে বেশি সময় train করলে একই ফাঁক থেকে যায়। Encryption ছবি রক্ষা করে, কিন্তু model কী শেখে তা বদলায় না। শুধু গড় জানালে সমস্যাটি আড়ালে থাকে।

</details>

## Question 4

**Domain:** Guidelines for Responsible AI
**Topic:** Amazon Bedrock Guardrails

একটি bank তার account-গুলো ব্যাখ্যা করে এমন assistant-এর জন্য Amazon Bedrock ব্যবহার করে। কোন share কিনতে হবে, এমন যেকোনো প্রশ্ন assistant-কে ভদ্রভাবে ফিরিয়ে দিতে হবে।

Bank-টির Amazon Bedrock Guardrails-এর কোন feature configure করা উচিত?

- A. একটি contextual grounding check
- B. একটি denied topic
- C. একটি sensitive information filter
- D. অপমানের জন্য একটি content filter

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Denied topic bank-এর বর্ণনা করা একটি বিষয় block করে, এখানে বিনিয়োগের পরামর্শ, আর bank-এর লেখা একটি message ফেরত দেয়। Grounding check উত্তরকে source-এর সঙ্গে মেলায়। Sensitive information filter ব্যক্তিগত ডেটা খোঁজে। Share নিয়ে প্রশ্ন অপমান নয়, তাই সেই filter সাড়া দেবে না।

</details>

## Question 5

**Domain:** Guidelines for Responsible AI
**Topic:** Reducing bias

একটি company চাকরির আবেদন বাছাই করার model train করতে চায়। এর ডেটা দশ বছরের নিয়োগের সিদ্ধান্ত থেকে আসে, যেখানে দুটি বিশ্ববিদ্যালয়ের graduate-রা বেশি সুবিধা পেয়েছে।

কোন দুটি (TWO) কাজ অন্যায় ফলাফলের ঝুঁকি কমায়? (Select TWO.)

- A. Model train করতে আরও বড় instance type ব্যবহার করা
- B. অন্য পটভূমির সফল কর্মীদের দিয়ে data set-এ ভারসাম্য আনা
- C. Model-এর temperature বাড়ানো
- D. AI ব্যবহারের কথা আবেদনকারীদের কাছে গোপন রাখা
- E. Release-এর আগে বিভিন্ন গোষ্ঠীর জন্য model-এর ফলাফল তুলনা করা

<details>
<summary>Answer</summary>

**Answer:** B, E

**Explanation:** Data set-এ ভারসাম্য থাকলে দুটি বিশ্ববিদ্যালয়কে সুবিধা দেওয়ার pattern কমে, আর গোষ্ঠীগুলো তুলনা করলে বোঝা যায় পার্থক্য রয়ে গেছে কি না। বড় instance দ্রুত train করে, কিন্তু একই pattern শেখে। Temperature তৈরি করা text কতটা বৈচিত্র্যময় হবে তা বদলায়, সিদ্ধান্ত fair কি না তা নয়। AI ব্যবহার গোপন করলে transparency কমে, কোনো bias দূর হয় না।

</details>
