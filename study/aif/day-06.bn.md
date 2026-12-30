# দিন 6: ML lifecycle, SageMaker AI ও MLOps

**Domain:** Fundamentals of AI and ML (20%)

একটি model কখনো শেষ হয় না। কেউ লক্ষ্য ঠিক করে, ডেটা তৈরি করে, train করে, যাচাই করে ও deploy করে। তারপর model-টির ওপর নজর রাখে, কারণ পৃথিবী বদলায়। আজ শিখবেন ধাপগুলোর ক্রম, প্রতিটি ধাপের AWS service, আর MLOps, অর্থাৎ যে অভ্যাসগুলো সবকিছু চালু রাখে।

## Objectives

- [ ] ML pipeline-এর ধাপগুলো ক্রমে সাজানো, আর প্রতিটিতে কী হয় বলা
- [ ] Model-এর দুটি উৎস ও চালানোর দুটি উপায় বলা
- [ ] প্রতিটি ধাপের সঙ্গে একটি AWS service বা feature মেলানো
- [ ] ডেটার service চেনা: Glue, DataBrew, EMR, Lake Formation, Redshift ও Data Exchange
- [ ] MLOps, drift ও re-training সহজ কথায় ব্যাখ্যা করা
- [ ] SageMaker AI-এর কোন feature নতুন গ্রাহকের জন্য বন্ধ, তা বলা

## Core concepts

### ML pipeline-এর ধাপ

একটি bakery-র কথা ভাবুন, যে জানতে চায় আগামীকাল কতটা রুটি বানাবে।

| ধাপ | কী হয় | Bakery-তে |
| --- | --- | --- |
| **Business goal** | কী ভালো করবেন ও কীভাবে মাপবেন, তা ঠিক করা | 20% কম রুটি ফেলা |
| **Data collection** | ডেটা এক জায়গায় আনা | বিক্রি, আবহাওয়া, ছুটির দিন |
| **Exploratory data analysis (EDA)** | Chart দিয়ে ডেটা দেখে pattern ও সমস্যা খোঁজা | শনিবার ভিড় হয়, আর মার্চের ডেটা নেই |
| **Pre-processing** | ডেটা পরিষ্কার করে এক format-এ আনা | ফাঁক পূরণ, duplicate সরানো |
| **Feature engineering** | Model-কে সাহায্য করে এমন input বাছা বা তৈরি করা | তারিখ থেকে "আজ কি ছুটি?" |
| **Training** | Algorithm ডেটা থেকে pattern শেখে | দুই বছরের বিক্রি থেকে শেখা |
| **Tuning** | Training-এর নানা setting (**hyperparameter**) চেষ্টা করা | 20টি training run তুলনা |
| **Evaluation** | Model আগে দেখেনি এমন ডেটা দিয়ে পরীক্ষা | গত মাসের অনুমান করে মিলিয়ে দেখা |
| **Deployment** | Prediction-এর জন্য model চালু করা | প্রতি সন্ধ্যায় একটি forecast |
| **Monitoring** | ফলাফল ভালো থাকছে কি না দেখা | প্রতি সপ্তাহে forecast ও বিক্রি মেলানো |

**Feature** হলো model-এর একটি input, যেমন সপ্তাহের কোন দিন। Hyperparameter হলো training-এর আগে মানুষের ঠিক করা একটি setting। Model নিজের মানগুলো শেখে training-এর সময়।

ধাপগুলো সোজা রেখা নয়, একটি চক্র:

```flow
**Business goal**, তারপর model-কে যে প্রশ্নের উত্তর দিতে হবে
**ডেটা তৈরি**: জোগাড়, দেখা, পরিষ্কার, feature তৈরি
**Model তৈরি**: train, tune, evaluate
যথেষ্ট ভালো: **deploy** | যথেষ্ট ভালো নয়: ডেটা বা training-এ ফিরে যান
Production-এ model-এর ওপর **নজর রাখুন**
মান কমে গেলে: নতুন ডেটা দিয়ে **re-train** করুন
```

### Model কোথা থেকে আসে

| উৎস | মানে কী | কখন বাছবেন |
| --- | --- | --- |
| **Open-source pre-trained model** | কেউ train করে সবার জন্য দিয়েছে। আপনি যেমন আছে তেমনই ব্যবহার করেন, বা নিজের মতো বদলে নেন। | দ্রুত শুরু করতে চান, আর training-এ কম খরচ চান |
| **Custom model** | নিজের ডেটা দিয়ে আপনি train করেন। | আপনার সমস্যা বা ডেটা বিশেষ ধরনের, আর দক্ষতা ও বাজেট আছে |

Amazon Bedrock ও SageMaker JumpStart-এ অনেক pre-trained model পাওয়া যায়, open ও বাণিজ্যিক দুই রকমই। Product-এ open-source model ব্যবহারের আগে তার licence দেখে নিন।

### Production-এ model কীভাবে চলে

| | Managed API service | Self-hosted API |
| --- | --- | --- |
| Server কে চালায় | AWS | Hosting আপনি বাছেন ও সামলান |
| উদাহরণ | Amazon Bedrock, Amazon Comprehend | SageMaker AI endpoint-এ বা Amazon EC2-তে আপনার model |
| সুবিধা | Infrastructure-এর কাজ নেই, দ্রুত শুরু | Model, hardware ও setting-এর ওপর নিয়ন্ত্রণ |
| দাম | প্রায়ই ব্যবহার অনুযায়ী | প্রায়ই instance যত ঘণ্টা চলে সেই অনুযায়ী |

SageMaker AI মাঝামাঝি: model ও instance type আপনি বাছেন, আর machine চালায় AWS। Batch, real-time, asynchronous ও serverless inference আছে দিন 3-এ।

### ধাপ অনুযায়ী SageMaker AI ও অন্য service

**Amazon SageMaker AI** হলো ML model তৈরি, train ও deploy করার managed platform। ডিসেম্বর 2024 পর্যন্ত এর নাম ছিল Amazon SageMaker। সেই নামটি এখন ডেটা, analytics ও AI-এর একটি বড় platform-এর, আর SageMaker AI তার একটি অংশ।

| ধাপ | AWS service বা feature |
| --- | --- |
| দেখা ও তৈরি করা | **SageMaker Data Wrangler**, এখন SageMaker Canvas-এর অংশ: অল্প code-এ ডেটা তৈরি |
| Feature রাখা | **SageMaker Feature Store**: training ও inference-এর feature রাখা ও ভাগ করা |
| তৈরি model থেকে শুরু | **SageMaker JumpStart**: deploy করার বা বদলে নেওয়ার জন্য pre-trained model |
| Code ছাড়া তৈরি | **SageMaker Canvas**: যাঁরা program লেখেন না তাঁদের জন্য prediction |
| Train ও tune | SageMaker AI training job, আর **automatic model tuning** |
| Experiment-এর হিসাব রাখা | SageMaker AI-তে **managed MLflow** |
| Register ও অনুমোদন | **SageMaker Model Registry**: version ও অনুমোদনের অবস্থা |
| Deploy | SageMaker AI endpoint ও batch transform |
| সব ধাপ স্বয়ংক্রিয় করা | **SageMaker Pipelines** |
| নথি রাখা | **SageMaker Model Cards** (দিন 25) |

এই বিষয়ে exam guide-এ আরও তিনটি service আছে:

- **Amazon Bedrock**: API দিয়ে foundation model ব্যবহার করুন, তাই training-এর বেশির ভাগই লাগে না।
- **Amazon Quick**: নিজের ডেটা নিয়ে প্রশ্ন করুন, dashboard বানান, কাজ স্বয়ংক্রিয় করুন। এটি এসেছে Amazon QuickSight থেকে, আর documentation-এ এখন AWS Quick নামও আছে। ডেটা দেখতে ও ব্যবসায়িক ফলাফল দেখাতে এটি কাজে লাগে।
- **Kiro**: AI-চালিত একটি development environment। Model-এর চারপাশের code লিখতে এটি developer-কে সাহায্য করে।

### ডেটার service, চেনার মতো করে

| Service | যেভাবে মনে রাখবেন |
| --- | --- |
| **AWS Glue** | Serverless data integration: ডেটা খোঁজা, সরানো ও বদলানো (ETL), সঙ্গে একটি data catalogue |
| **AWS Glue DataBrew** | **Code ছাড়া, চোখে দেখে** ডেটা পরিষ্কার ও তৈরি করা |
| **Amazon EMR** | **Apache Spark** ও Hadoop-এর মতো open-source tool দিয়ে big data processing |
| **AWS Lake Formation** | Data lake-এর **permission**, column ও row পর্যন্ত |
| **Amazon Redshift** | SQL দিয়ে বিশ্লেষণের **data warehouse** |
| **AWS Data Exchange** | **অন্য company-র ডেটা** খোঁজা ও subscribe করা |

AWS ঘোষণা করেছে যে AWS Data Exchange বন্ধ হবে। 15 জানুয়ারি 2027-এর পর এটি নতুন subscriber নেবে না, আর support শেষ হবে 28 ফেব্রুয়ারি 2028-এ। Exam guide-এ এটি এখনো আছে, তাই এর কাজ কী তা শিখুন। নতুন project-এর জন্য AWS পরামর্শ দেয় AWS Marketplace-এর Data as a Service product।

### MLOps

**MLOps** মানে machine learning-এ DevOps-এর চর্চা। DevOps সামলায় code। MLOps সামলায় code, **ডেটা ও model**। Exam guide-এ এই ধারণাগুলো আছে:

| ধারণা | সহজ কথায় |
| --- | --- |
| **Experimentation** | অনেক version চেষ্টা করা, আর প্রতিটির ডেটা, setting ও ফল লিখে রাখা |
| **Repeatable processes** | স্বয়ংক্রিয় pipeline প্রতিবার একই ধাপ চালায়, তাই ফল আবার পাওয়া যায় |
| **Scalable systems** | ডেটা, model ও user বাড়লেও সমাধানটি কাজ করে |
| **Technical debt** | যে shortcut-এর দাম পরে দিতে হয়, যেমন হাতে করা ধাপ যা শুধু একজন জানে |
| **Production readiness** | ছাড়ার আগে: test, নিরাপত্তা, অনুমোদন, monitoring ও ফিরে যাওয়ার উপায় |
| **Model monitoring** | শুধু error ও গতি নয়, ডেটা ও prediction-এর মানও দেখা |
| **Re-training** | নতুন ডেটা দিয়ে আবার train করা, সময় ধরে বা মান কমলে |

কেউ না বদলালেও একটি model খারাপ হতে পারে। একে বলে **drift**:

- **Data drift**: input বদলে যায়। Bakery-টি একটি স্কুলের কাছে নতুন দোকান খোলে, আর কমবয়সী গ্রাহকেরা অন্য জিনিস কেনে।
- **Concept drift**: যা অনুমান করছেন তার অর্থ বা আচরণ বদলে যায়। নতুন আইনের পর "fraud" দেখতে অন্য রকম।

### নতুন গ্রাহকের জন্য যা বন্ধ

SageMaker AI-এর এই feature-গুলো 2026-এ নতুন গ্রাহক নেওয়া বন্ধ করেছে। পুরোনো গ্রাহকেরা ব্যবহার চালিয়ে যেতে পারেন। পুরোনো course-এ এগুলোই আদর্শ উত্তর হিসেবে শেখানো হয়, তাই এদের কাজ জেনে রাখুন:

| Feature | কী করে | AWS যা বলে বা আপনি যা ব্যবহার করতে পারেন |
| --- | --- | --- |
| **Model Monitor** | Production-এ drift ও মানের সমস্যা খুঁজে পায় | AWS-এর open-source monitoring solution, MLflow ও Amazon CloudWatch |
| **Clarify** | Bias খুঁজে পায় ও prediction ব্যাখ্যা করে | SHAP-এর মতো open-source tool। প্রতিটি input একটি prediction-কে কতটা প্রভাবিত করেছে, SHAP তা অনুমান করে। Foundation model-এর জন্য Amazon Bedrock Evaluations। |
| **Ground Truth** | মানুষ দিয়ে training data-তে label দেয় | আপনার পছন্দের labelling tool বা partner |
| **Augmented AI (A2I)** | অনিশ্চিত prediction একজন মানুষের কাছে পাঠায় | নিজের তৈরি review ধাপ |

Debugger ও Role Manager-ও নতুন গ্রাহকের জন্য বন্ধ। Exam guide-এর service তালিকায় SageMaker AI ও JumpStart আছে, এই feature-গুলোর একটিও নেই। Bias ও ব্যাখ্যাযোগ্যতা আবার আসবে দিন 24 ও 25-এ।

## Exam traps and keywords

| প্রশ্নে যা দেখবেন | যা ভাববেন |
| --- | --- |
| "Charts to understand the data before training" | Exploratory data analysis |
| "Create a new input from existing columns" | Feature engineering |
| "Find the best hyperparameters" | Tuning |
| "Quality fell months after the release" | Drift: monitor ও re-train করুন |
| "Business users build predictions without code" | SageMaker Canvas |
| "Clean data visually without code" | AWS Glue DataBrew |
| "Apache Spark" | Amazon EMR |
| "Share features between teams" | SageMaker Feature Store |
| "Track model versions and approvals" | SageMaker Model Registry |

- **ফাঁদ: algorithm দিয়ে শুরু।** প্রথম ধাপ business goal। সেটি ছাড়া কেউ বলতে পারে না model সফল কি না।
- **ফাঁদ: evaluation ও monitoring একই।** Evaluation হয় ছাড়ার আগে, test data দিয়ে। Monitoring হয় পরে, আসল ডেটা দিয়ে।
- **ফাঁদ: বড় server দিয়ে drift সারানো।** সমস্যা গতির নয়। Model-এর দরকার এখনকার ডেটা।
- **ফাঁদ: Lake Formation ডেটা process করে।** এটি ঠিক করে কে ডেটা দেখবে। Process করে Glue ও EMR।

## Hands-on lab

এটি কাগজে করার অনুশীলন। একটি supermarket chain প্রতি রাতে প্রতিটি দোকানে 500টি product-এর চাহিদার forecast চায়। Finance team-কে ফলাফল দেখতে হবে।

- [ ] Business goal থেকে monitoring পর্যন্ত ধাপগুলো box হিসেবে আঁকুন।
- [ ] প্রতিটি box-এর পাশে একটি AWS service বা feature লিখুন।
- [ ] Monitoring থেকে training-এ ফেরার একটি তীর আঁকুন, আর কী হলে সেটি শুরু হয় লিখুন।
- [ ] এমন একটি ধাপ চিহ্নিত করুন যা আজ হাতে করতেন, কিন্তু MLOps স্বয়ংক্রিয় করবে।
- [ ] এই নমুনা উত্তরের সঙ্গে আপনার ছবি মেলান:

| ধাপ | Service | কারণ |
| --- | --- | --- |
| Business goal | নেই | মানুষ ঠিক করে: খালি তাক 10% কম |
| Collection | AWS Glue ও Amazon S3 | সব দোকানের বিক্রি এক জায়গায় আনা |
| Exploration ও pre-processing | Canvas-এ SageMaker Data Wrangler, বা DataBrew | বেশি code ছাড়াই chart ও পরিষ্কার |
| Feature engineering | Feature Store | Training ও inference-এ একই "ছুটির দিন" feature |
| Training ও tuning | Automatic model tuning-সহ SageMaker AI | অনেক চেষ্টাসহ managed training |
| Evaluation | MLflow ও Model Registry | Run তুলনা, আর সেরা version অনুমোদন |
| Deployment | Batch transform | প্রতি রাতে একটি বড় job, তাই স্থায়ী endpoint লাগে না |
| Monitoring | Forecast ও বিক্রির নিয়মিত তুলনা, সঙ্গে Amazon CloudWatch-এ একটি alarm | ভুল একটি সীমা পেরোলে re-train |
| Business result | Amazon Quick | Finance team-এর জন্য একটি dashboard |

অন্য উত্তরও ঠিক হতে পারে। দেখুন প্রতিটি service-এর কারণ বলতে পারেন কি না।

## Flashcards

- ML project-এর প্রথম ধাপ কী? :: Business goal, সঙ্গে সাফল্য মাপার উপায়।
- Feature engineering কী? :: Model-কে শিখতে সাহায্য করে এমন input বাছা বা তৈরি করা।
- Hyperparameter কী? :: Training-এর আগে মানুষের ঠিক করা setting, model যে মান শেখে তা নয়।
- Evaluation ও monitoring-এর পার্থক্য কী? :: Evaluation ছাড়ার আগে model পরীক্ষা করে। Monitoring production-এ নজর রাখে।
- Data drift কী? :: Training data-র তুলনায় production-এর input ডেটা বদলে যাওয়া।
- Drift-এর সাধারণ সমাধান কী? :: সাম্প্রতিক ডেটা দিয়ে model re-train করা।
- কোন service দিয়ে business user code ছাড়া prediction বানাতে পারেন? :: Amazon SageMaker Canvas।
- কোন feature model-এর version ও অনুমোদনের অবস্থা রাখে? :: SageMaker Model Registry।
- কোন service code ছাড়া, চোখে দেখে ডেটা পরিষ্কার করে? :: AWS Glue DataBrew।
- কোন service data lake-এ column ও row-র permission দেয়? :: AWS Lake Formation।
- DevOps সাধারণত যা সামলায় না, MLOps এমন কী সামলায়? :: Code-এর সঙ্গে ডেটা ও model।
- Drift ধরার কোন SageMaker AI feature নতুন গ্রাহকের জন্য বন্ধ? :: SageMaker Model Monitor।

## Sources

- [Exam guide: domain 1](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/ai-practitioner-01-domain1.html)
- [Exam guide: in-scope services](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/aif-01-in-scope-services.html)
- [Well-Architected ML lifecycle](https://docs.aws.amazon.com/wellarchitected/latest/machine-learning-lens/machine-learning-lifecycle.html)
- [ML Lens: monitoring](https://docs.aws.amazon.com/wellarchitected/latest/machine-learning-lens/monitoring.html)
- [Amazon SageMaker AI](https://docs.aws.amazon.com/sagemaker/latest/dg/whatis.html)
- [SageMaker AI features](https://docs.aws.amazon.com/sagemaker/latest/dg/whatis-features.html)
- [SageMaker Canvas](https://docs.aws.amazon.com/sagemaker/latest/dg/canvas.html)
- [SageMaker Data Wrangler](https://docs.aws.amazon.com/sagemaker/latest/dg/data-wrangler.html)
- [Automatic model tuning](https://docs.aws.amazon.com/sagemaker/latest/dg/automatic-model-tuning.html)
- [SageMaker Model Registry](https://docs.aws.amazon.com/sagemaker/latest/dg/model-registry.html)
- [Managed MLflow](https://docs.aws.amazon.com/sagemaker/latest/dg/mlflow.html)
- [Why use MLOps](https://docs.aws.amazon.com/sagemaker/latest/dg/sagemaker-projects-why.html)
- [Model Monitor availability change](https://docs.aws.amazon.com/sagemaker/latest/dg/model-monitor-availability-change.html)
- [Clarify availability change](https://docs.aws.amazon.com/sagemaker/latest/dg/clarify-availability-change.html)
- [AWS services in maintenance](https://docs.aws.amazon.com/general/latest/gr/maintenance_services.html)
- [AWS Data Exchange end of support](https://docs.aws.amazon.com/data-exchange/latest/userguide/data-exchange-end-of-support.html)
- [AWS Quick](https://docs.aws.amazon.com/quick/latest/userguide/what-is.html)
- [Kiro documentation](https://kiro.dev/docs/)
- [AWS Glue](https://docs.aws.amazon.com/glue/latest/dg/what-is-glue.html)
- [AWS Glue DataBrew](https://docs.aws.amazon.com/databrew/latest/dg/what-is.html)
- [Amazon EMR](https://docs.aws.amazon.com/emr/latest/ManagementGuide/emr-what-is-emr.html)
- [AWS Lake Formation](https://docs.aws.amazon.com/lake-formation/latest/dg/what-is-lake-formation.html)
- [Amazon Redshift](https://docs.aws.amazon.com/redshift/latest/mgmt/welcome.html)

## Question 1

**Domain:** Fundamentals of AI and ML
**Topic:** ML pipeline stages

একটি team অনুমান করতে চায় কোন গ্রাহকেরা চলে যাবে। শেষ কেনাকাটার তারিখ থেকে একজন data scientist "days since last purchase" নামে একটি নতুন column তৈরি করেন, কারণ এতে model ভালো শেখে।

এটি ML pipeline-এর কোন ধাপ?

- A. Feature engineering
- B. Data collection
- C. Hyperparameter tuning
- D. Model evaluation

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Feature engineering থাকা ডেটা থেকে কাজের input তৈরি করে। Data collection কাঁচা ডেটা এক জায়গায় আনে, আর এখানে ডেটা আগে থেকেই আছে। Tuning training-এর setting বদলায়, column নয়। Evaluation আগেই train করা model মাপে।

</details>

## Question 2

**Domain:** Fundamentals of AI and ML
**Topic:** Model monitoring and re-training

Taxi-র চাহিদা অনুমানের একটি model এক বছর ভালো কাজ করেছে। তারপর নতুন একটি train line চালু হলো, আর prediction-এর নির্ভুলতা কমে গেল। Code ও server বদলায়নি, আর response time স্বাভাবিক।

Company-র কী করা উচিত?

- A. Model-টি আরও বড় instance type-এ নেওয়া
- B. একই model version দ্বিতীয় একটি Region-এ deploy করা
- C. সাম্প্রতিক ডেটা দিয়ে model-টি re-train করা
- D. Model-এর প্রথম version-এ ফিরে যাওয়া

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** পৃথিবী বদলেছে, তাই পুরোনো training data-র pattern আর মেলে না। এটি drift, আর সাম্প্রতিক ডেটা দিয়ে training এটি ঠিক করে। বড় instance prediction দ্রুত করে, ভালো করে না। দ্বিতীয় Region শুধু availability বাড়ায়। প্রথম version আরও পুরোনো ডেটা থেকে শিখেছে।

</details>

## Question 3

**Domain:** Fundamentals of AI and ML
**Topic:** SageMaker AI features

একটি retailer-এর business analyst-রা spreadsheet থেকে নিজেরাই বিক্রির prediction বানাতে চান। তাঁরা code লিখতে পারেন না, ML-এর অভিজ্ঞতাও নেই।

কোন AWS option এই প্রয়োজন মেটায়?

- A. SageMaker Model Registry
- B. SageMaker Canvas
- C. Amazon EMR
- D. SageMaker Feature Store

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** SageMaker Canvas দিয়ে code ছাড়াই model তৈরি ও prediction করা যায়। Model Registry আগে থেকে থাকা model-এর version রাখে। Amazon EMR Apache Spark-এর মতো tool দিয়ে big data process করে, আর তাতে technical দক্ষতা লাগে। Feature Store feature রাখে, কিন্তু model তৈরি করে না।

</details>

## Question 4

**Domain:** Fundamentals of AI and ML
**Topic:** Running a model in production

একটি start-up তার app-এ লেখার সারাংশ যোগ করতে চায়। Server সামলানোর কোনো team তার নেই, আর সে শুধু নিজের করা request-এর দাম দিতে চায়।

কোন পথ সবচেয়ে ভালো (BEST) মানায়?

- A. Amazon EC2 instance-এ একটি open-source model host করা
- B. একটি custom model train করে নিজের hardware-এ host করা
- C. সারা দিন চলে এমন real-time SageMaker AI endpoint-এ একটি model deploy করা
- D. Amazon Bedrock API দিয়ে একটি foundation model call করা

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Amazon Bedrock একটি managed API service, তাই কোনো server সামলাতে হয় না, আর on-demand ব্যবহারে দাম দিতে হয় request-এর আকার অনুযায়ী। Amazon EC2 instance start-up-কেই সামলাতে হবে। নিজের hardware ও custom training-এ সবচেয়ে বেশি টাকা ও দক্ষতা লাগে। Real-time endpoint যত ঘণ্টা চলে তত খরচ হয়, request না এলেও।

</details>

## Question 5

**Domain:** Fundamentals of AI and ML
**Topic:** MLOps

একজন data scientist laptop-এ হাতে হাতে প্রতিটি model train করেন। তিনি ছুটিতে গেলে কেউ ধাপগুলো আবার চালাতে পারে না, আর production-এর model-এ কোন ডেটা ব্যবহার হয়েছে তা-ও বলতে পারে না।

কোন দুটি (TWO) চর্চা এই সমস্যাগুলো মেটায়? (Select TWO.)

- A. ডেটা তৈরি থেকে evaluation পর্যন্ত ধাপগুলো একটি pipeline-এ স্বয়ংক্রিয় করা
- B. Model-এ আরও parameter দেওয়া
- C. প্রতিটি training run-এর ডেটার version, setting ও ফলাফল লিখে রাখা
- D. Model দ্রুত ছাড়তে evaluation ধাপটি বাদ দেওয়া
- E. Model-টি laptop-এই রাখা আর প্রতি সপ্তাহে একটি copy করা

<details>
<summary>Answer</summary>

**Answer:** A, C

**Explanation:** Pipeline থাকলে যে কেউ প্রক্রিয়াটি আবার চালাতে পারে, আর experiment-এর হিসাব দেখায় কোন ডেটা ও setting থেকে কোন model এসেছে। বেশি parameter model-কে বড় করে, আবার তৈরি করার যোগ্য করে না। Evaluation ছাড়া খারাপ model production-এ পৌঁছায়। Laptop-এর copy file বাঁচায়, কিন্তু প্রক্রিয়াটি নথিবদ্ধ বা স্বয়ংক্রিয় করে না।

</details>
