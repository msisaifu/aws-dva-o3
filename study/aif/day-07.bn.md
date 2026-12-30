# দিন 7: Model metric, business metric ও প্রথম সপ্তাহের review

**Domain:** Fundamentals of AI and ML (20%)

"Model-টি 97% accurate" শুনতে দারুণ, তবু সেটি একেবারে অকেজো হতে পারে। আজ শিখবেন চারটি সংখ্যা যা model-কে বর্ণনা করে, আর চারটি যা ব্যবসার কাছে তার মূল্য বলে। তারপর পুরো Domain 1 এক পাতায় আনবেন।

## Objectives

- [ ] একটি confusion matrix পড়া
- [ ] তা থেকে accuracy, precision, recall ও F1 score বের করা
- [ ] কোন ভুলের দাম কত, তা দেখে metric বাছা
- [ ] দুটি সংখ্যা দেখে overfitting ও underfitting চেনা
- [ ] চারটি business metric, আর ভালো model-ও কেন ব্যর্থ হতে পারে, তা ব্যাখ্যা করা
- [ ] মন থেকে Domain 1-এর recall sheet লেখা

## Core concepts

### Confusion matrix

একটি bank-এর এমন একটি model আছে, যা payment-কে fraud হিসেবে চিহ্নিত করে। **Positive** মানে "আমরা যা খুঁজছি", এখানে fraud। এর মানে "ভালো" নয়। Bank 1,000টি payment পরীক্ষা করে, যার 50টি সত্যিই fraud:

| | Model বলে fraud | Model বলে স্বাভাবিক |
| --- | --- | --- |
| **সত্যিই fraud** (50) | 40 **true positive** (TP) | 10 **false negative** (FN) |
| **সত্যিই স্বাভাবিক** (950) | 20 **false positive** (FP) | 930 **true negative** (TN) |

দ্বিতীয় শব্দটি হলো model যা বলেছে। প্রথম শব্দটি বলে সেটি ঠিক ছিল কি না। তাই false positive মানে মিথ্যা সতর্কতা, আর false negative মানে ধরতে না পারা।

### চারটি metric

| Metric | প্রশ্ন | সূত্র | Bank-এর জন্য |
| --- | --- | --- | --- |
| **Accuracy** | সব উত্তরের মধ্যে কতগুলো ঠিক? | (TP + TN) / সব | 970 / 1,000 = 97% |
| **Precision** | Model যখন "fraud" বলে, কতবার ঠিক বলে? | TP / (TP + FP) | 40 / 60 = 67% |
| **Recall** | আসল fraud-এর কতটা খুঁজে পায়? | TP / (TP + FN) | 40 / 50 = 80% |
| **F1 score** | Precision ও recall মিলে কতটা ভালো? | 2 × precision × recall / (precision + recall) | 0.73 |

সূত্রের চেয়ে অর্থটাই বেশি দরকার। Precision **ও** recall দুটিই বেশি হলে তবেই F1 score বেশি হয়।

### Accuracy কেন ভুল ধারণা দিতে পারে

এমন একটি model ভাবুন, যা সব সময় বলে "স্বাভাবিক"। 1,000 payment-এর 950টিতে এটি ঠিক, তাই accuracy **95%**। এর recall **0%**, কারণ একটি fraud-ও খুঁজে পায় না।

এখানে ডেটা **imbalanced**: একটি class অন্যটির চেয়ে অনেক বিরল। Fraud, বিরল রোগ ও machine বিকল হওয়া এর সাধারণ উদাহরণ। এসব ক্ষেত্রে precision, recall ও F1 score দেখুন। Class-গুলোর আকার প্রায় সমান আর দুই ভুলের দাম এক হলে accuracy ঠিক আছে।

### কখন কোন metric

একটি প্রশ্ন করুন: **কোন ভুলটি বেশি খারাপ?**

```flow
কোন ভুলের দাম বেশি?
**ধরতে না পারা** (false negative): বাছুন **recall** | **মিথ্যা সতর্কতা** (false positive): বাছুন **precision** | দুটিই গুরুত্বপূর্ণ, আর ডেটা imbalanced: বাছুন **F1 score**
Business goal-এর সঙ্গে ফলাফল মিলিয়ে দেখুন
```

| পরিস্থিতি | বেশি খারাপ ভুল | Metric |
| --- | --- | --- |
| গুরুতর রোগের প্রথম পরীক্ষা | অসুস্থ মানুষকে বাড়ি পাঠানো | Recall |
| Spam filter | জরুরি একটি email হারিয়ে যাওয়া | Precision |
| গ্রাহকের account নিজে থেকে block করা | ভালো গ্রাহক আটকে যাওয়া | Precision |
| কারখানায় ত্রুটিপূর্ণ brake খোঁজা | ত্রুটিপূর্ণ অংশ গাড়িতে পৌঁছানো | Recall |

Precision ও recall সাধারণত একে অন্যকে উল্টো দিকে টানে। Model একটি score দেয়, আর মানুষ **threshold** ঠিক করে, যেখান থেকে উত্তর হয় "fraud"। Threshold কমালে বেশি fraud ধরা পড়ে, কিন্তু মিথ্যা সতর্কতাও বাড়ে। Threshold বাড়ালে হয় উল্টোটা।

এই metric-গুলো **classification**-এর জন্য। সংখ্যার ক্ষেত্রে, যেমন আগামীকালের বিক্রি, মাপা হয় prediction আসল মান থেকে কত দূরে। তৈরি করা text-এর metric আসবে দিন 21-এ।

### Overfitting ও underfitting

Training data-র ফলাফল নতুন ডেটার ফলাফলের সঙ্গে তুলনা করুন:

| Training data-তে accuracy | নতুন ডেটায় accuracy | অর্থ |
| --- | --- | --- |
| 99% | 71% | **Overfitting**: model উদাহরণ মুখস্থ করেছে |
| 62% | 60% | **Underfitting**: model pattern শেখেনি |
| 91% | 89% | ভালো fit |

Overfitted model এমন ছাত্রের মতো, যে পুরোনো পরীক্ষার উত্তর মুখস্থ করে। নতুন প্রশ্ন এলেই সমস্যা। আরও বেশি ও বৈচিত্র্যময় training data, বা সরল একটি model সাহায্য করতে পারে। Underfitted model বেশি সরল, বা তার input যথেষ্ট তথ্য দেয় না। ভালো feature বা আরও নমনীয় model সাহায্য করতে পারে।

এ জন্যই সব সময় এমন ডেটা দিয়ে evaluate করবেন, যা model আগে দেখেনি।

### Business metric

Model metric ডেটা team-কে বলে model ঠিক বলছে কি না। Business metric company-কে বলে টাকাটা সার্থক কি না।

| Metric | কী বলে | উদাহরণ |
| --- | --- | --- |
| **Cost per user** | একজন user-কে সেবা দিতে কত খরচ | 3,000 user-এর জন্য মাসে AU$6,000 মানে জনপ্রতি AU$2 |
| **Development cost** | তৈরি করতে কত খরচ: মানুষ, ডেটা, training | চার মাসের জন্য তিনজন মানুষ |
| **Customer feedback** | User-রা একে কাজের মনে করেন কি না | Rating, অভিযোগ, survey |
| **Return on investment (ROI)** | যা খরচ করলেন তার তুলনায় কী পেলেন | লাভ AU$80,000, খরচ AU$50,000: ROI 60% |

ROI হলো (লাভ − খরচ) / খরচ। উদাহরণে 30,000 / 50,000 = 60%।

দুই দলের metric-এ অমিল হতে পারে। একটি recommendation model খুব accurate হতে পারে, কিন্তু গ্রাহকেরা বিরক্ত হন আর বিক্রি বাড়ে না। তাহলে business goal-এর দিক থেকে সেটি ব্যর্থ। আরেকটি model পুরোনোটির চেয়ে সামান্য ভালো হতে পারে, কিন্তু চালাতে দশ গুণ খরচ।

### Domain 1-এর recall sheet

ডান দিকের column ঢেকে প্রতিটি লাইন মুখে ব্যাখ্যা করুন।

| বিষয় | মনে রাখুন |
| --- | --- |
| শব্দগুলো কোনটি কার ভেতরে | AI-এর ভেতরে ML, ML-এর ভেতরে deep learning, আর আজকের GenAI দাঁড়িয়ে আছে deep learning-এর ওপর। Agentic AI model দিয়ে পরিকল্পনা ও কাজ করে। |
| Supervised learning | Labelled ডেটা। Regression দেয় সংখ্যা, classification দেয় category। |
| Unsupervised learning | Unlabelled ডেটা। Clustering দল খুঁজে পায়। |
| Reinforcement learning | পুরস্কার থেকে শেখে |
| Batch inference | একসঙ্গে অনেক ডেটা, তাড়া নেই |
| Real-time inference | সঙ্গে সঙ্গে উত্তর, নিয়মিত traffic |
| Asynchronous inference | বড় request, যা queue-এ অপেক্ষা করে |
| Serverless inference | যে traffic আসে আর যায় |
| কখন AI নয় | নির্দিষ্ট নিয়ম আছে, উত্তর সব সময় একই হতে হবে, বা লাভের চেয়ে খরচ বেশি |
| Lifecycle | লক্ষ্য, ডেটা, feature, training, tuning, evaluation, deployment, monitoring, re-training |
| MLOps | Production-এ এমন ML, যা আবার চালানো যায়, যার হিসাব ও নজরদারি থাকে |
| Metric | ধরতে না পারা বেশি খারাপ: recall। মিথ্যা সতর্কতা বেশি খারাপ: precision। |

আর এই সপ্তাহের সিদ্ধান্ত:

| প্রয়োজন | বাছুন |
| --- | --- |
| স্পষ্ট নিয়ম, সব সময় একই ফল | সাধারণ code, AI নয় |
| সাধারণ কাজ: কথা, অনুবাদ, sentiment, form | তৈরি AI service |
| Content তৈরি বা সারাংশ, বা খোলা প্রশ্নের উত্তর | Amazon Bedrock |
| নিজের ডেটা থেকে নিজের prediction, নিয়ন্ত্রণসহ | Amazon SageMaker AI |

## Exam traps and keywords

| প্রশ্নে যা দেখবেন | যা ভাববেন |
| --- | --- |
| "Must not miss any case", "find as many as possible" | Recall |
| "Avoid false alarms", "minimise false positives" | Precision |
| "Balance precision and recall" | F1 score |
| "Only 1% of the records are fraud" | Imbalanced ডেটা: accuracy বিশ্বাস করবেন না |
| "Excellent in training, poor in production", একেবারে প্রথম দিন থেকে | Overfitting |
| "Poor on training data too" | Underfitting |
| "Is the project worth the money?" | ROI |

- **ফাঁদ: positive মানে ভালো।** Positive হলো আপনি যা খুঁজছেন, সেটি রোগ হলেও।
- **ফাঁদ: বেশি accuracy মানে ভালো model।** বিরল ঘটনায় কিছুই খুঁজে পায় না এমন model-ও 99% পেতে পারে।
- **ফাঁদ: overfitting ও drift একই।** Overfitted model শুরু থেকেই নতুন ডেটায় দুর্বল। Drift-এ ভালো একটি model সময়ের সঙ্গে খারাপ হয়।
- **ফাঁদ: F1 score একটি business metric।** Manager-রা জানতে চান খরচ, গ্রাহক ও ROI। F1 score শুধু model-কে বর্ণনা করে।

পুরোনো course-এ **AUC**-ও শেখানো হয়, অর্থাৎ ROC curve-এর নিচের ক্ষেত্রফল। এটি সব threshold মিলিয়ে model-কে নম্বর দেয়: 1 মানে নিখুঁত, আর 0.5 মানে আন্দাজের চেয়ে ভালো নয়। বর্তমান exam guide-এর উদাহরণে এর নাম নেই।

## Hands-on lab

**`aif-evaluation`** lab-এর Level 1 থেকে 3 করুন। এগুলো **classification metric** নিয়ে। আগে হাতে metric বের করবেন, তারপর code-এ। Level 4 দিন 24-এর, আর Level 5 থেকে 8 দিন 21-এর।

- [ ] কোনো code চালানোর আগে TP, FP, FN ও TN হাতে গুনুন।
- [ ] চারটি metric বের করুন, তারপর lab-এর ফলাফলের সঙ্গে মেলান।
- [ ] এমন ঘটনা খুঁজুন যেখানে accuracy বেশি কিন্তু recall কম। কারণটি এক বাক্যে বলুন।
- [ ] Step 2.3-এ আপনি threshold বদলাবেন। চালানোর আগে অনুমান করুন কোন metric বাড়বে।

তারপর সপ্তাহটি শেষ করুন:

- [ ] খালি পাতায় Domain 1-এর recall sheet লিখুন, আর ওপরের table দেখে ঠিক করুন।
- [ ] দিন 1–6-এর যে প্রশ্নগুলো ভুল হয়েছিল, সেগুলোর উত্তর আবার দিন। প্রতিটি ভুল option কেন ভুল, লিখুন।
- [ ] আপনি ব্যবহার করেন এমন তিনটি product-এর জন্য ঠিক করুন: নিয়ম, তৈরি service, Bedrock নাকি SageMaker AI?

## Flashcards

- False positive কী? :: Model বলে হ্যাঁ, কিন্তু সত্যি হলো না। মিথ্যা সতর্কতা।
- False negative কী? :: Model বলে না, কিন্তু সত্যি হলো হ্যাঁ। ধরতে না পারা।
- Precision কী বলে? :: Model-এর positive উত্তরের কতগুলো ঠিক।
- Recall কী বলে? :: আসল positive ঘটনার কতগুলো model খুঁজে পায়।
- কখন F1 score বাছবেন? :: যখন precision ও recall দুটিই গুরুত্বপূর্ণ, বিশেষ করে imbalanced ডেটায়।
- বিরল ঘটনায় accuracy কেন ভুল ধারণা দেয়? :: যে model সব সময় না বলে, সেটি প্রায় সব সময় ঠিক, কিন্তু কিছুই খুঁজে পায় না।
- গুরুতর রোগের প্রথম পরীক্ষায় কোন metric মানায়? :: Recall, কারণ ধরতে না পারা মিথ্যা সতর্কতার চেয়ে খারাপ।
- Threshold কমালে কী হয়? :: Recall বাড়ে বা একই থাকে, আর সাধারণত মিথ্যা সতর্কতা বাড়ে।
- Overfitting কীভাবে চিনবেন? :: Training data-তে খুব ভালো, নতুন ডেটায় অনেক খারাপ।
- Underfitting কীভাবে চিনবেন? :: Training data ও নতুন ডেটা দুটিতেই খারাপ।
- ROI কীভাবে বের করবেন? :: লাভ থেকে খরচ বাদ দিয়ে খরচ দিয়ে ভাগ।
- Exam guide-এর চারটি business metric বলুন। :: Cost per user, development costs, customer feedback ও ROI।

## Sources

- [Exam guide: domain 1](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/ai-practitioner-01-domain1.html)
- [SageMaker AI: classification metrics](https://docs.aws.amazon.com/sagemaker/latest/dg/autopilot-metrics-validation.html)
- [Binary classification](https://docs.aws.amazon.com/machine-learning/latest/dg/binary-classification.html)
- [Underfitting and overfitting](https://docs.aws.amazon.com/machine-learning/latest/dg/model-fit-underfitting-vs-overfitting.html)
- [SageMaker AI inference options](https://docs.aws.amazon.com/sagemaker/latest/dg/deploy-model-options.html)
- [Well-Architected ML lifecycle](https://docs.aws.amazon.com/wellarchitected/latest/machine-learning-lens/machine-learning-lifecycle.html)

## Question 1

**Domain:** Fundamentals of AI and ML
**Topic:** Choosing a model metric

একটি hospital একটি model দিয়ে ঠিক করে কোন X-ray-গুলো ডাক্তার গুরুতর ফুসফুসের রোগের জন্য দেখবেন। একটি রোগী ধরা না পড়লে প্রাণ যেতে পারে। অপ্রয়োজনীয় একটি পরীক্ষায় কয়েক মিনিট লাগে।

Hospital-এর আগে কোন metric উন্নত করা উচিত?

- A. Precision
- B. Recall
- C. Accuracy
- D. Cost per user

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Recall দেখায় আসল রোগীর কতজনকে model খুঁজে পায়, তাই এটি বাড়লে ধরা না পড়ার ঘটনা কমে। Precision অপ্রয়োজনীয় পরীক্ষা কমায়, যা এখানে ছোট সমস্যা। বিরল রোগ ধরা না পড়লেও accuracy ভালো দেখাতে পারে। Cost per user একটি business metric, ধরা না পড়া রোগী নিয়ে কিছুই বলে না।

</details>

## Question 2

**Domain:** Fundamentals of AI and ML
**Topic:** Imbalanced data

একটি কারখানা machine বিকল হওয়ার আগাম অনুমানের একটি model পরীক্ষা করে। 1% record-এ machine বিকল হয়। Model-এর accuracy 99%, কিন্তু বিকল হওয়ার একটি ঘটনাও এটি অনুমান করেনি।

এই ফলাফল কী দেখায়?

- A. Accuracy বেশি, তাই model production-এর জন্য প্রস্তুত
- B. Model-এর precision-ও 99% হতে হবে
- C. বিকল হওয়ার ঘটনায় recall 0%, তাই এখানে accuracy ভুল metric
- D. বিকল হওয়া অনুমান করতে model-এর একটি real-time endpoint লাগবে

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Model প্রতিবার বলে "বিকল হবে না" আর 99% record-এ ঠিক হয়, কিন্তু আসল একটি ঘটনাও খুঁজে পায় না। একটি class বিরল হলে বেশি accuracy এটি লুকিয়ে রাখে। Precision 99% নয়, কারণ model বিকল হওয়ার একটিও সঠিক prediction করেনি। Endpoint-এর ধরন বদলায় prediction কীভাবে পৌঁছায়, model কী শিখেছে তা নয়।

</details>

## Question 3

**Domain:** Fundamentals of AI and ML
**Topic:** Overfitting and underfitting

একটি team গাছের রোগ চেনার একটি model train করে। Training-এর 98% ছবিতে এটি ঠিক, কিন্তু একই সপ্তাহে তোলা নতুন ছবির মাত্র 65%-এ।

সবচেয়ে সম্ভাব্য (MOST likely) সমস্যা কী?

- A. Overfitting
- B. Underfitting
- C. Concept drift
- D. খুব কম একটি threshold

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Training data-তে খুব ভালো আর নতুন ডেটায় অনেক দুর্বল ফলাফল overfitting-এর লক্ষণ: model উদাহরণ মুখস্থ করেছে। Underfitted model training-এর ছবিতেও খারাপ করত। Drift দেখা দেয় সময়ের সঙ্গে, কিন্তু এই ছবিগুলো একই সপ্তাহের। Threshold-এর প্রভাব training-এর ছবিতেও পড়ত, তাই এটি ফারাকটির ব্যাখ্যা নয়।

</details>

## Question 4

**Domain:** Fundamentals of AI and ML
**Topic:** Business metrics

একটি company তার support team-এর AI assistant-এর পেছনে AU$200,000 খরচ করেছে। Director-রা জানতে চান, assistant যে টাকা বাঁচিয়েছে তা এই খরচের তুলনায় সার্থক কি না।

কোন metric এই প্রশ্নের উত্তর দেয়?

- A. F1 score
- B. Recall
- C. Customer feedback
- D. Return on investment (ROI)

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** ROI লাভের সঙ্গে খরচের তুলনা করে। F1 score ও recall বলে model কতটা ভালো classify করে, তার আর্থিক মূল্য নয়। Customer feedback কাজের একটি business metric, কিন্তু এটি সন্তুষ্টি দেখায়, খরচের তুলনায় কত টাকা বাঁচল তা নয়।

</details>

## Question 5

**Domain:** Fundamentals of AI and ML
**Topic:** Choosing between a rule and AI

একটি online দোকান AU$100-এর কম order-এ AU$10 delivery fee যোগ করে। AU$100 বা তার বেশি order-এ delivery বিনা মূল্যে। ফলাফল প্রতিবার সঠিক হতে হবে।

দোকানটির কোন সমাধান ব্যবহার করা উচিত?

- A. Amazon SageMaker AI দিয়ে train করা একটি classification model
- B. Application-এর code-এ একটি সহজ নিয়ম
- C. স্পষ্ট prompt-সহ Amazon Bedrock-এর একটি foundation model
- D. Order-এর ইতিহাসসহ Amazon Personalize

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** নিয়মটি নির্দিষ্ট আর ফলাফল হুবহু ঠিক হতে হবে, তাই সাধারণ code-ই সঠিক, সস্তা ও পরীক্ষা করা সহজ। Train করা model-এর prediction ভুল হতে পারে। Foundation model-ও ভুল করতে পারে, আর প্রতিটি request-এ টাকা লাগে। Amazon Personalize item recommend করে, fee হিসাব করে না।

</details>
