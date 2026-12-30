# দিন 3: ডেটা, শেখার ধরন ও inference-এর ধরন

**Domain:** Fundamentals of AI and ML (20%)

তিনটি প্রশ্ন দিয়ে প্রায় যেকোনো ML project বর্ণনা করা যায়। আমাদের কী ডেটা আছে? Model তা থেকে কীভাবে শেখে? Model থেকে আমরা কীভাবে উত্তর পাই? আজ প্রতিটির শব্দগুলো শিখবেন।

## Objectives

- [ ] Labelled ও unlabelled, structured ও unstructured data চেনা
- [ ] Tabular, time-series, image ও text data চেনা
- [ ] Supervised, unsupervised ও reinforcement learning-এর মধ্যে বেছে নেওয়া
- [ ] Batch, real-time, asynchronous ও serverless inference-এর মধ্যে বেছে নেওয়া

## Core concepts

### Labelled ও unlabelled data

**Label** হলো একটি উদাহরণের সঙ্গে জুড়ে দেওয়া সঠিক উত্তর।

- **Labelled data**: 10,000টি ছবি, প্রতিটিতে "cat" বা "dog" চিহ্ন দেওয়া।
- **Unlabelled data**: কোনো চিহ্ন ছাড়া 10,000টি ছবি।

Label প্রায়ই মানুষ যোগ করে, তাতে সময় ও টাকা লাগে। Unlabelled data পাওয়া সহজ। Label-টিই model-কে অনুমান করতে শিখতে হয়।

### Structured ও unstructured data

| ধরন | অর্থ | উদাহরণ |
| --- | --- | --- |
| **Structured** | Row ও column-এ সুন্দর বসে যায় | বিক্রির table, customer-এর তালিকা, sensor-এর মাপ |
| **Unstructured** | স্থির কোনো table-এর গঠন নেই | ছবি, audio, video, email, চুক্তি |
| **Semi-structured** | দুইয়ের মাঝামাঝি: কিছু tag বা field আছে | একটি JSON file, বা তারিখ ও স্থানের tag দেওয়া video |

পরীক্ষায় ডেটার রূপ ধরেও নাম দেওয়া হয়:

| রূপ | দেখতে কেমন | Model-এর জন্য উদাহরণ প্রশ্ন |
| --- | --- | --- |
| **Tabular** | Row ও column | এই customer কি চলে যাবেন? |
| **Time-series** | সময়ের ক্রমে সাজানো মান | আগামী সপ্তাহে কয়টি বিক্রি হবে? |
| **Image** | Pixel | এই যন্ত্রাংশটি কি নষ্ট? |
| **Text** | শব্দ ও বাক্য | এই review কি ইতিবাচক? |

Time-series data-ও প্রায়ই table-এ রাখা হয়। পার্থক্য হলো, এখানে **সময়ের ক্রম গুরুত্বপূর্ণ**।

একই ডেটার একাধিক নাম হতে পারে। "শোধ হয়েছে: হ্যাঁ/না" column সহ আগের ঋণের একটি table একই সঙ্গে structured, tabular **ও** labelled।

### শেখার তিনটি উপায়

```flow
আপনার কী আছে?
**Label দেওয়া উদাহরণ**: supervised learning | **Label ছাড়া ডেটা**: unsupervised learning | **কাজ ও পুরস্কার**: reinforcement learning
```

| ধরন | কীভাবে শেখে | কী ডেটা লাগে | সাধারণ ব্যবহার |
| --- | --- | --- | --- |
| **Supervised** | সঠিক উত্তর দেওয়া উদাহরণ থেকে, যেমন উত্তরপত্র হাতে ছাত্র | Labelled | Spam filter, দামের অনুমান, ছবি চেনা |
| **Unsupervised** | নিজে থেকে দল বা অস্বাভাবিক pattern খুঁজে নেয় | Unlabelled | Customer-দের দল, অস্বাভাবিক network traffic |
| **Reinforcement** | কাজ করে দেখে আর পুরস্কার বা শাস্তি পায়, যেমন কুকুরকে শেখানো | Feedback দেয় এমন একটি environment | Robot, game, পথ বাছাই |

- Reinforcement learning-এ একটি **agent** একটি **environment**-এ কাজ করে, আর সময়ের সঙ্গে সবচেয়ে বেশি মোট পুরস্কার পাওয়ার চেষ্টা করে।
- **Semi-supervised learning** অল্প কিছু label দেওয়া উদাহরণ ও অনেক label ছাড়া উদাহরণ ব্যবহার করে। Label দেওয়া ব্যয়বহুল হলে এটি কাজে লাগে।
- Large language model শুরু করে বিপুল পরিমাণ লেখা দিয়ে, যাতে কেউ হাতে label দেয়নি। পরে মানুষের feedback সেগুলোকে উন্নত করতে পারে। দিন 20-এ এটি আছে।

দিন 4-এ এই ধরনগুলোকে technique-এর সঙ্গে মেলানো হবে: regression, classification ও clustering।

### উত্তর পাওয়ার চারটি উপায়

**Inference** মানে নতুন ডেটায় train করা model ব্যবহার করা। Amazon SageMaker AI চারটি option দেয়। দুটি প্রশ্ন দিয়ে এদের আলাদা করা যায়: উত্তর কত তাড়াতাড়ি দরকার, আর traffic কি সব সময় আসে?

| ধরন | কীভাবে কাজ করে | কখন বাছবেন | রোজকার উদাহরণ |
| --- | --- | --- | --- |
| **Real-time** | সব সময় চালু একটি endpoint সঙ্গে সঙ্গে উত্তর দেয় | User অপেক্ষা করেন, আর traffic স্থির | একটি card payment যাচাই |
| **Serverless** | Request এলে capacity চালু হয়, শেষ হলে থামে | Traffic অনিয়মিত, মাঝে ফাঁকা সময় থাকে, আর প্রথম উত্তর ধীর হলেও চলে | দিনে কয়েকবার ব্যবহার হয় এমন অভ্যন্তরীণ tool |
| **Asynchronous** | প্রতিটি request একটি queue-তে অপেক্ষা করে, ফল আসে পরে | File বড়, বা প্রতিটি request-এ কয়েক মিনিট লাগে | User-এর upload করা লম্বা video বিশ্লেষণ |
| **Batch** | একটি job পুরো data set নিয়ে কাজ করে | সব ডেটা তৈরি, আর কেউ অপেক্ষা করছে না | প্রতি রাতে সব customer-কে score দেওয়া |

**Endpoint** হলো একটি ঠিকানা, যা call করে আপনার application model ব্যবহার করে।

- **Cold start**: serverless endpoint কিছুক্ষণ অলস থাকলে প্রথম request-এ বেশি সময় লাগে। বাড়তি খরচে Provisioned Concurrency একে তৈরি রাখতে পারে।
- **অলস সময়**: সাধারণ real-time endpoint অপেক্ষার সময়ও টাকা নেয়। Provisioned Concurrency না থাকলে serverless-এ অলস সময়ের খরচ নেই। Asynchronous inference শূন্য পর্যন্ত নামতে পারে।
- **স্থায়ী endpoint নেই**: batch transform হলো SageMaker AI-তে batch inference-এর নাম। এটি কাজের জন্য computer চালু করে, পরে বন্ধ করে।

কোন ধরনটি কী কাজের জন্য তৈরি, তা এই সীমাগুলো দেখায়। প্রতিটি সংখ্যা মুখস্থ করতে হবে না:

| ধরন | সবচেয়ে বড় request | সবচেয়ে লম্বা processing সময় |
| --- | --- | --- |
| Real-time | 25 MB | 60 সেকেন্ড, বা streaming হলে 8 মিনিট |
| Serverless | 4 MB | 60 সেকেন্ড |
| Asynchronous | 1 GB | 1 ঘণ্টা |
| Batch | অনেক GB-র data set | কয়েক দিন |

পুরোনো উপকরণে real-time request-এর জন্য আরও ছোট সীমা দেওয়া আছে।

### Asynchronous না batch?

দুটিই পরে উত্তর দেয়, তাই পরীক্ষায় এদের তুলনা প্রায়ই আসে।

- **Asynchronous**: request আসে **একটি একটি করে**, আর প্রতিটির কাজ আসার অল্প পরেই হয়।
- **Batch**: job শুরুর আগেই **পুরো data set** তৈরি থাকে।

## Exam traps and keywords

| প্রশ্নে যা দেখবেন | যা ভাববেন |
| --- | --- |
| "Historical data with known outcomes" | Labelled data, supervised learning |
| "Find groups, no labels" | Unsupervised learning |
| "Learns by trial and error, reward" | Reinforcement learning |
| "Sales per day for five years" | Time-series data |
| "Emails, images, audio" | Unstructured data |
| "Immediate response, steady traffic" | Real-time inference |
| "Intermittent traffic, can tolerate cold starts" | Serverless inference |
| "Large payload, long processing, queue" | Asynchronous inference |
| "Large data set overnight, no persistent endpoint" | Batch inference |

- **ফাঁদ: labelled মানেই structured।** দুটি আলাদা ধারণা। "cat" চিহ্ন দেওয়া ছবি labelled এবং unstructured।
- **ফাঁদ: unsupervised মানে কেউ ফল যাচাই করে না।** এর মানে ডেটায় label নেই।
- **ফাঁদ: reinforcement learning-এ labelled data set লাগে।** এতে লাগে একটি environment থেকে পাওয়া পুরস্কার।
- **ফাঁদ: serverless সব সময় সবচেয়ে সস্তা।** বেশি ও স্থির traffic-এ real-time endpoint-এর খরচ কম হতে পারে।
- **ফাঁদ: asynchronous ও batch একই।** একটি request আসার সঙ্গে সঙ্গে সেগুলো সামলায়, অন্যটি পুরো data set।

## Hands-on lab

এটি কাগজে করার অনুশীলন। প্রায় 30 মিনিট নিন।

- [ ] প্রতিটি scenario-র জন্য ডেটার ধরন, শেখার ধরন ও inference-এর ধরন লিখুন। যে শব্দগুলো দেখে ঠিক করেছেন, সেগুলোর নিচে দাগ দিন।
- [ ] আটটিই শেষ না হওয়া পর্যন্ত নমুনা উত্তর ঢেকে রাখুন।
- [ ] প্রতিটি ভুলের জন্য error log-এ একটি লাইন যোগ করুন।

Scenario-গুলো:

1. একটি bank এক সেকেন্ডের কম সময়ে ঠিক করে একটি card payment fraud কি না। তাদের কাছে "fraud" বা "normal" চিহ্ন দেওয়া লাখ লাখ আগের payment আছে। Payment দিনরাত আসে।
2. একটি দোকান customer-রা কী কেনেন তা দেখে তাঁদের দলে ভাগ করতে চায়। দলগুলো কেউ আগে ঠিক করেনি। Job মাসে একবার চলে।
3. একটি supermarket পাঁচ বছরের দৈনিক বিক্রি থেকে প্রতি রাতে প্রতিটি product-এর আগামীকালের বিক্রি অনুমান করে।
4. একটি ছোট clinic-এর অভ্যন্তরীণ tool একটি form-এর ছবি পড়ে form-এর ধরন জানায়। এটি চিহ্ন দেওয়া ছবি থেকে শিখেছে। কর্মীরা দিনে কয়েকবার ব্যবহার করেন, আর অল্প অপেক্ষা চলে।
5. একটি media company 800 MB পর্যন্ত video-তে খেলার দৃশ্য খোঁজে। Model চিহ্ন দেওয়া দৃশ্য থেকে শিখেছে। User-রা মাঝে মাঝে video upload করেন, আর ফল তৈরি হলে message পান।
6. একটি robot বাক্স তুলতে শেখে। প্রতিটি বাক্স তুললে point পায়, ফেলে দিলে point হারায়। তাকে সঙ্গে সঙ্গে সাড়া দিতে হবে।
7. একটি company customer পাঠানোর সঙ্গে সঙ্গে প্রতিটি support message বিষয় অনুযায়ী ভাগ করে। তাদের কাছে বিষয় লেখা 50,000 পুরোনো message আছে। সারা দিন message আসে।
8. একটি network team গত সপ্তাহের record-এ অস্বাভাবিক traffic খোঁজে, যাতে কোনো চিহ্ন নেই। বিশ্লেষণটি প্রতি রবিবার চলে।

| Scenario | ডেটা | শেখা | Inference |
| --- | --- | --- | --- |
| 1 | Structured, tabular, labelled | Supervised | Real-time |
| 2 | Structured, tabular, unlabelled | Unsupervised | Batch |
| 3 | Structured, time-series, আগের বিক্রিই label | Supervised | Batch |
| 4 | Unstructured, image, labelled | Supervised | Serverless |
| 5 | Unstructured, video, labelled | Supervised | Asynchronous |
| 6 | একটি environment থেকে feedback | Reinforcement | Real-time |
| 7 | Unstructured, text, labelled | Supervised | Real-time |
| 8 | সময়ের ক্রমে সাজানো structured record, unlabelled | Unsupervised | Batch |

Scenario 3-এ কেউ হাতে label যোগ করেনি। আগে সত্যিই যা বিক্রি হয়েছে, সেটিই অতীতের সঠিক উত্তর। তাই শেখাটি supervised।

## Flashcards

- Label কী? :: Training-এর একটি উদাহরণের সঙ্গে জুড়ে দেওয়া সঠিক উত্তর।
- ছবি structured না unstructured data? :: Unstructured।
- কোন কারণে ডেটা time-series data হয়? :: মানগুলো সময়ের ক্রমে থাকে, আর সেই ক্রম গুরুত্বপূর্ণ।
- কোন ধরনের শেখায় labelled data লাগে? :: Supervised learning।
- কোন ধরনের শেখা label ছাড়াই দল খুঁজে পায়? :: Unsupervised learning।
- Reinforcement learning কীভাবে শেখে? :: চেষ্টা ও ভুলের মাধ্যমে, পুরস্কার ও শাস্তি পেয়ে।
- Semi-supervised learning কখন ব্যবহার করবেন? :: যখন অল্প কিছু label দেওয়া ও অনেক label ছাড়া উদাহরণ আছে।
- User অপেক্ষা করেন আর traffic স্থির: কোন inference? :: Real-time inference।
- Traffic অনিয়মিত আর cold start চলে: কোন inference? :: Serverless inference।
- কোন inference কয়েক মিনিট লাগে এমন বড় request queue-তে রাখে? :: Asynchronous inference।
- কোন inference-এ স্থায়ী endpoint লাগে না, আর পুরো data set নিয়ে কাজ হয়? :: Batch inference।

## Sources

- [Exam guide: domain 1](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/ai-practitioner-01-domain1.html)
- [Structured and unstructured data compared](https://aws.amazon.com/compare/the-difference-between-structured-data-and-unstructured-data/)
- [What is data labelling?](https://aws.amazon.com/what-is/data-labeling/)
- [Supervised and unsupervised learning compared](https://aws.amazon.com/compare/the-difference-between-machine-learning-supervised-and-unsupervised/)
- [What is reinforcement learning?](https://aws.amazon.com/what-is/reinforcement-learning/)
- [SageMaker AI inference options](https://docs.aws.amazon.com/sagemaker/latest/dg/deploy-model-options.html)
- [Real-time inference](https://docs.aws.amazon.com/sagemaker/latest/dg/realtime-endpoints.html)
- [Serverless Inference](https://docs.aws.amazon.com/sagemaker/latest/dg/serverless-endpoints.html)
- [Asynchronous inference](https://docs.aws.amazon.com/sagemaker/latest/dg/async-inference.html)
- [Batch transform](https://docs.aws.amazon.com/sagemaker/latest/dg/batch-transform.html)

## Question 1

**Domain:** Fundamentals of AI and ML
**Topic:** Learning types

একটি telephone company-র কাছে আগের 200,000 customer-এর record আছে। প্রতিটি record-এ লেখা আছে customer সেবা বাতিল করেছিলেন কি না। Company অনুমান করতে চায় বর্তমান কোন customer-রা বাতিল করবেন।

কোন ধরনের শেখা এই ডেটার সঙ্গে মানায়?

- A. Unsupervised learning
- B. Reinforcement learning
- C. Rule-based processing
- D. Supervised learning

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** আগের প্রতিটি record-এ জানা ফলাফল আছে, সেটিই label, আর supervised learning label দেওয়া উদাহরণ থেকে শেখে। Unsupervised learning label ছাড়া ডেটার জন্য। Reinforcement learning কাজের পুরস্কার থেকে শেখে। Rule-based processing কোনো শেখার ধরন নয়।

</details>

## Question 2

**Domain:** Fundamentals of AI and ML
**Topic:** Inference types

একটি insurance company মাসে একবার তাদের 30 লাখ customer-এর সবার risk score হিসাব করে। Job শুরুর আগেই সব ডেটা Amazon S3-তে থাকে, আর কেউ কোনো একক ফলের জন্য অপেক্ষা করে না।

Company-র কোন ধরনের inference ব্যবহার করা উচিত?

- A. Batch
- B. Real-time
- C. Serverless
- D. Asynchronous

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Batch inference এক job-এ পুরো data set নিয়ে কাজ করে, আর স্থায়ী endpoint লাগে না। Real-time inference সেই user-দের জন্য, যাঁরা সঙ্গে সঙ্গে উত্তর চান। Serverless inference অনিয়মিতভাবে আসা একক request-এর জন্য। Asynchronous inference আলাদা আলাদা request আসার সঙ্গে সঙ্গে queue-তে রাখে, কিন্তু এখানে পুরো data set একবারেই তৈরি।

</details>

## Question 3

**Domain:** Fundamentals of AI and ML
**Topic:** Data types

একটি hospital-এর কাছে X-ray ছবির একটি সংগ্রহ আছে। একজন ডাক্তার প্রতিটি ছবিতে "fracture" বা "no fracture" চিহ্ন দিয়েছেন।

এই ডেটার কোন বর্ণনাটি সঠিক?

- A. Structured ও labelled
- B. Unstructured ও unlabelled
- C. Unstructured ও labelled
- D. Structured ও unlabelled

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** ছবি row ও column-এ বসে না, তাই এগুলো unstructured। ডাক্তারের চিহ্নগুলোই সঠিক উত্তর, তাই ডেটা labelled। অন্য বর্ণনাগুলোতে এই দুটি আলাদা বৈশিষ্ট্যের অন্তত একটি ভুল।

</details>

## Question 4

**Domain:** Fundamentals of AI and ML
**Topic:** Inference types

স্থপতিরা দিনের বিভিন্ন সময়ে একটি web application-এ 700 MB পর্যন্ত 3D scan upload করেন। প্রতিটি scan-এ model-এর প্রায় 20 মিনিট লাগে। ফল তৈরি হলে application একটি notification পাঠায়।

Amazon SageMaker AI-এর কোন inference option সবচেয়ে উপযুক্ত (BEST)?

- A. Real-time inference
- B. Asynchronous inference
- C. Serverless Inference
- D. Batch transform

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Asynchronous inference প্রতিটি request queue-তে রাখে, আর বড় file ও লম্বা processing সামলাতে পারে। Real-time ও serverless inference অনেক ছোট ও দ্রুত শেষ হয় এমন request-এর জন্য তৈরি। Batch transform এমন data set-এর জন্য, যা job শুরুর আগেই তৈরি, কিন্তু এই scan-গুলো একটি একটি করে আসে।

</details>

## Question 5

**Domain:** Fundamentals of AI and ML
**Topic:** Unsupervised learning

একটি museum-এর কাছে দর্শনার্থীদের ডেটা আছে, কিন্তু কোনো label নেই।

কোন দুটি (TWO) কাজ unsupervised learning-এর সাধারণ কাজ? (Select TWO.)

- A. একই রকম আচরণ করেন এমন দর্শনার্থীদের দলে ভাগ করা
- B. আগের বিক্রির সংখ্যা থেকে ticket বিক্রি অনুমান করা
- C. স্বাভাবিক pattern থেকে আলাদা visit খুঁজে বের করা
- D. প্রতিটি সঠিক উত্তরের জন্য একটি robot guide-কে পুরস্কার দেওয়া
- E. চিহ্ন দেওয়া উদাহরণ থেকে শেখা বিষয় অনুযায়ী মতামত ভাগ করা

<details>
<summary>Answer</summary>

**Answer:** A, C

**Explanation:** দল খোঁজা ও অস্বাভাবিক pattern খোঁজা, দুটিই label ছাড়া হয়। বিক্রির অনুমানে আগের ফলাফলই জানা উত্তর, তাই সেটি supervised। কাজের জন্য পুরস্কার reinforcement learning-এর অংশ। চিহ্ন দেওয়া উদাহরণ থেকে বিষয় শেখাও supervised।

</details>
