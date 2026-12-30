# দিন 24: Responsible AI: ঝুঁকি, model বাছাই ও সমস্যা ধরার tool

**Domain:** Guidelines for Responsible AI (14%)

গতকাল ছিল responsible AI কী, তা নিয়ে। আজ দেখবেন ব্যবসার জন্য কী কী ভুল হতে পারে, পরিবেশের কথা ভেবে কীভাবে model বাছবেন, আর bias ও মিথ্যা উত্তর কীভাবে ধরবেন। এ ক্ষেত্রের কয়েকটি AWS tool আর নতুন customer নেয় না, তাই এগুলোর বর্তমান অবস্থাও শিখবেন।

## Objectives

- [ ] Generative AI-এর আইনি ও ব্যবসায়িক ঝুঁকি চেনা, আর প্রতিটি কমানোর একটি উপায় বলা
- [ ] পরিবেশের ওপর প্রভাব মাথায় রেখে model বাছাই করা
- [ ] Label quality analysis, human audit ও subgroup analysis ব্যাখ্যা করা
- [ ] SageMaker Clarify, SageMaker Model Monitor ও Amazon A2I কী করে, আর এখনো কারা এগুলো ব্যবহার করতে পারে, তা বলা
- [ ] নতুন customer-এর জন্য একটি বিকল্পের নাম বলা

## Core concepts

### Generative AI-এর আইনি ও ব্যবসায়িক ঝুঁকি

| ঝুঁকি | উদাহরণ | কমানোর উপায় |
| --- | --- | --- |
| **Intellectual property (IP) claims** | তৈরি করা একটি ছবি সুরক্ষিত একটি চরিত্রের মতো দেখায় | Licence ও শর্ত দেখুন, প্রকাশের আগে যাচাই করুন, indemnity আছে এমন service বাছুন |
| **Biased outputs** | AI-এর লেখা চাকরির বিজ্ঞাপন শুধু পুরুষদের উদ্দেশে | বিভিন্ন গোষ্ঠী দিয়ে test, মানুষের যাচাই |
| **Loss of customer trust** | একটি chatbot customer-কে অপমান করে, আর screenshot ছড়িয়ে পড়ে | Guardrail, এটি যে AI তা স্পষ্ট জানানো, মানুষের কাছে পৌঁছানোর সহজ উপায় |
| **End-user risk** | একজন user ক্ষতিকর চিকিৎসার পরামর্শ মেনে চলেন | ব্যবহারের ক্ষেত্র সীমিত করুন, কিছু বিষয় block করুন, সতর্কতা ও মানুষের সাহায্য রাখুন |
| **Hallucinations** | একটি assistant এমন আইনের কথা বলে যার অস্তিত্ব নেই | উত্তরকে source-এর ওপর দাঁড় করান, output যাচাই করুন |

**Hallucination** হলো এমন উত্তর, যা শুনতে বিশ্বাসযোগ্য কিন্তু মিথ্যা। এগুলো কীভাবে ধরবেন, তা দিন 27-এ আছে।

**Indemnity** হলো কোনো দাবির বিরুদ্ধে আপনাকে রক্ষা করার প্রতিশ্রুতি। কিছু AWS generative AI service-এর output নিয়ে IP দাবির ক্ষেত্রে AWS এটি দেয়। Service-গুলোর তালিকা AWS Service Terms-এ আছে। এর শর্ত আছে: যেমন, আপনার নিজের input কারও অধিকার লঙ্ঘন করলে, বা উপলব্ধ filter ব্যবহার না করলে, আপনি এই সুরক্ষা পাবেন না। Trademark নিয়ে দাবি, বা আপনার নিজের fine-tuning-এর কারণে হওয়া দাবিও এর আওতায় পড়ে না। Amazon Bedrock-এর সব model এর আওতায় পড়ে না, তাই শর্তগুলো পড়ুন।

যে company AI ব্যবহার করে, customer-এর কাছে সে-ই দায়ী থাকে। "Model বলেছে" কোনো অজুহাত নয়।

### দায়িত্বের সঙ্গে model বাছাই

বড় model train করতে ও চালাতে বিদ্যুৎ লাগে, আর data centre ঠান্ডা রাখতে পানি লাগতে পারে। কাজের প্রয়োজনের চেয়ে বড় model দুটিই নষ্ট করে, টাকাও।

- **আগে ভাবুন generative AI আদৌ লাগবে কি না।** একটি search বা সহজ নিয়মই হয়তো অনেক কম resource-এ কাজটি করে দেবে।
- **যে সবচেয়ে ছোট model প্রয়োজন মেটায়, সেটি বাছুন।** আগে ছোটটি test করুন।
- **Train করার আগে আছে এমন model ব্যবহার করুন।** নতুন model train করার চেয়ে আছে এমন model-এ prompt করা বা fine-tuning করায় অনেক কম computing লাগে।
- **যেখানে মানায়, distillation ব্যবহার করুন।** একটি ছোট model বড় model থেকে শেখে (দিন 20)।
- **অলস resource এড়ান।** Managed ও serverless service এবং automatic scaling শুধু দরকারের সময় capacity ব্যবহার করে।

Quality, fairness, খরচ ও licence-এর পাশে sustainability একটি মাপকাঠি। সবচেয়ে accurate model সব সময় সবচেয়ে দায়িত্বশীল পছন্দ নয়।

### সমস্যা ধরার তিনটি উপায়

- **Label quality analysis** দেখে ডেটার "সঠিক উত্তর"গুলো সত্যিই সঠিক কি না। কয়েকজনকে একই item-এ label দিতে বলুন, তারপর মিলিয়ে দেখুন। মিল কম হলে নির্দেশনা অস্পষ্ট, বা কাজটি মতামতনির্ভর। ভুল label model-কে ভুল শেখায়।
- **Human audit** হলো input ও output-এর একটি নমুনা মানুষ দিয়ে নিয়মিত যাচাই করা। মানুষ সুর, প্রসঙ্গ ও অন্যায় ধরতে পারে, যা সংখ্যায় ধরা পড়ে না। যাঁরা audit করেন, তাঁদের পটভূমি আলাদা আলাদা হওয়া উচিত।
- **Subgroup analysis** একই metric প্রতিটি গোষ্ঠীর জন্য আলাদা করে হিসাব করে। গড় যা আড়াল করে, এটি তা বের করে।

Subgroup analysis-এর একটি উদাহরণ:

| গোষ্ঠী | মোট ঘটনা | সঠিক | Accuracy |
| --- | ---: | ---: | ---: |
| A | 800 | 760 | 95% |
| B | 200 | 140 | 70% |
| **সব** | 1,000 | 900 | **90%** |

90% শুনতে ভালো। কিন্তু model গোষ্ঠী A-র 5% ক্ষেত্রে ভুল করে, আর গোষ্ঠী B-র 30% ক্ষেত্রে, অর্থাৎ ছয় গুণ বেশি।

এই যাচাইগুলো একবারের কাজ নয়। চালু হওয়ার পর ডেটা ও user বদলায়, আর ফলাফল ধীরে ধীরে খারাপ হয়। একে বলে **drift**:

```flow
**Training-এর আগে**: label ও গোষ্ঠীগুলোর ভারসাম্য দেখুন
**চালুর আগে**: গোষ্ঠীগুলো তুলনা করুন, উত্তর সত্য কি না test করুন, মানুষ দিয়ে যাচাই করান
**Production-এ**: drift monitor করুন ও নমুনা audit করুন
ফলাফল ভালো থাকে: monitor করতে থাকুন | ফলাফল খারাপ হয়: কারণ খুঁজুন, ডেটা ঠিক করুন, আবার train করুন
```

### AWS tool ও এগুলোর অবস্থা

পুরোনো course প্রথম চারটি tool-কে আদর্শ উত্তর হিসেবে শেখায়। **ডিসেম্বর 2026 অনুযায়ী চারটিই নতুন customer-দের জন্য বন্ধ।** পুরোনো customer-রা এগুলো ব্যবহার করে যেতে পারেন। AWS এগুলোর security ও availability ঠিক রাখে, কিন্তু নতুন feature-এর পরিকল্পনা নেই।

| Tool | কী করে | অবস্থা |
| --- | --- | --- |
| **Amazon SageMaker Clarify** | ডেটা ও model-এ **bias** খোঁজে, আর কোন feature prediction-এ প্রভাব ফেলেছে তা **ব্যাখ্যা করে** | নতুন customer-দের জন্য বন্ধ |
| **Amazon SageMaker Model Monitor** | **Production-এ** model-এর data quality, model quality, bias ও feature-এর প্রভাবে drift হয় কি না, দেখে | নতুন customer-দের জন্য বন্ধ |
| **Amazon Augmented AI (A2I)** | অনিশ্চিত prediction বা এলোমেলো নমুনা **মানুষের কাছে যাচাইয়ের জন্য** পাঠায় | নতুন customer-দের জন্য বন্ধ |
| **Amazon SageMaker Ground Truth** | মানুষ দিয়ে training data-তে **label** দেওয়ার কাজ গুছিয়ে দেয় | নতুন customer-দের জন্য বন্ধ |
| **Amazon Bedrock Evaluations** | Metric, judge model বা মানুষ দিয়ে model ও RAG system test করে | চালু আছে |
| **Amazon Bedrock Guardrails** | Application চলার সময় ক্ষতিকর বা ভিত্তিহীন content filter করে | চালু আছে |

নতুন customer এর বদলে যা ব্যবহার করতে পারেন:

- **Predictive model-এ bias:** নিজের code-এ bias metric হিসাব করুন। AWS প্রচলিত open-source library-র কথা বলে, আর ব্যাখ্যার জন্য **SHAP**-এর কথা। Clarify নিজেও SHAP library ব্যবহার করে।
- **Production-এ drift:** SageMaker AI-এর জন্য AWS-এর প্রকাশিত open-source monitoring solution, সঙ্গে metric ও alarm-এর জন্য **Amazon CloudWatch**।
- **Generative AI:** চালুর আগে Amazon Bedrock Evaluations, আর চলার সময় Amazon Bedrock Guardrails। ঋণের model-এর মতো predictive model-এ bias ধরার কাজে এগুলো **বিকল্প নয়**।
- **মানুষের যাচাই:** নিজের workflow-তে একটি যাচাইয়ের ধাপ। যেমন, একজন মানুষ অনুমোদন না দেওয়া পর্যন্ত AWS Step Functions অপেক্ষা করতে পারে।

**পরীক্ষার জন্য:** exam guide-এর version 1.2 পদ্ধতিগুলোর নাম বলে, কিন্তু responsible AI-এর objective-এ এই বন্ধ চারটি tool-এর কোনোটির নাম নেই। Practice question-এ এগুলো তবু আসতে পারে। তাই কোনটি কী করে শিখুন, আর কাজ দেখে বাছুন: bias ও ব্যাখ্যার জন্য Clarify, drift-এর জন্য Model Monitor, মানুষের যাচাইয়ের জন্য A2I।

## Exam traps and keywords

| প্রশ্নে যা দেখবেন | যা ভাববেন |
| --- | --- |
| "Output resembles protected work" | Intellectual property-র ঝুঁকি |
| "Convincing but false" | Hallucination |
| "Reduce the environmental effect" | উপযুক্ত সবচেয়ে ছোট model, শূন্য থেকে training নয় |
| "Good on average, poor for one group" | Subgroup analysis |
| "Annotators disagree" | Label quality analysis |
| "Detect bias and explain predictions" | SageMaker Clarify (পুরোনো customer) |
| "Quality falls after deployment" | Drift, SageMaker Model Monitor (পুরোনো customer) |
| "People review low-confidence predictions" | মানুষের যাচাই, Amazon A2I (পুরোনো customer) |
| "New customer compares foundation models" | Amazon Bedrock Evaluations |

- **ফাঁদ: Clarify আর Model Monitor একই।** Clarify bias বিশ্লেষণ করে ও ব্যাখ্যা দেয়। Model Monitor production-এ সময়ের সঙ্গে নজর রাখে, আর bias ও feature-এর প্রভাবের অংশে Clarify ব্যবহার করে।
- **ফাঁদ: নতুন customer-দের জন্য বন্ধ মানে পুরো বন্ধ।** পুরোনো customer-রা এটি দিয়ে কাজ করে যান।
- **ফাঁদ: Bedrock Evaluations সব ক্ষেত্রে Clarify-এর বিকল্প।** এটি foundation model ও RAG-এর জন্য, table data-র predictive model-এর জন্য নয়।
- **ফাঁদ: চালুর আগে একবার যাচাই করলেই যথেষ্ট।** Drift পরে দেখা দেয়।

## Hands-on lab

`aif-evaluation` lab-এর Level 4 করুন, গোষ্ঠী তুলনা নিয়ে। এতে কোনো বন্ধ service লাগে না, কারণ subgroup analysis আসলে সহজ গণনা।

- [ ] আগে মোট accuracy দেখুন, আর model-টি release করতেন কি না লিখুন।
- [ ] প্রতিটি গোষ্ঠীর জন্য metric হিসাব করুন। কোন গোষ্ঠীর ফল সবচেয়ে খারাপ, খুঁজে বের করুন।
- [ ] ভুলের ধরনও দেখুন: গোষ্ঠীটিকে ভুল করে বাদ দেওয়া হচ্ছে, নাকি ভুল করে গ্রহণ করা হচ্ছে?
- [ ] প্রতিটি গোষ্ঠীতে কয়টি ঘটনা আছে দেখুন। ঘটনা খুব কম হলে পার্থক্যটি কাকতালীয় হতে পারে।
- [ ] ডেটায় একটি সম্ভাব্য কারণ লিখুন, আর আপনি কী ব্যবস্থা নিতেন তা লিখুন।
- [ ] Release নিয়ে আবার সিদ্ধান্ত নিন, আর দুই বাক্যে ব্যাখ্যা করুন।

## Flashcards

- ব্যবসার জন্য generative AI-এর পাঁচটি ঝুঁকি বলুন। :: IP claims, biased outputs, loss of customer trust, end-user risk ও hallucinations।
- Hallucination কী? :: এমন উত্তর যা শুনতে বিশ্বাসযোগ্য কিন্তু মিথ্যা।
- Model বাছাইয়ে সবচেয়ে sustainable পছন্দ কোনটি? :: Generative AI আদৌ লাগলে, আছে এমন সবচেয়ে ছোট model যা প্রয়োজন মেটায়।
- Subgroup analysis কী? :: একই metric প্রতিটি গোষ্ঠীর জন্য আলাদা করে হিসাব করা, যাতে গড়ে আড়াল হওয়া পার্থক্য ধরা পড়ে।
- Label quality analysis কী যাচাই করে? :: ডেটার label সঠিক ও সামঞ্জস্যপূর্ণ কি না, যেমন কয়েকজন annotator-এর label মিলিয়ে।
- SageMaker Clarify কী করে? :: ডেটা ও model-এ bias ধরে, আর prediction ব্যাখ্যা করে। এটি নতুন customer-দের জন্য বন্ধ।
- SageMaker Model Monitor কী করে? :: Production-এ model-এর drift ধরে। এটি নতুন customer-দের জন্য বন্ধ।
- Amazon A2I কী করে? :: Prediction মানুষের কাছে যাচাইয়ের জন্য পাঠায়। এটি নতুন customer-দের জন্য বন্ধ।
- পুরোনো customer-রা কি এখনো Clarify, Model Monitor ও A2I ব্যবহার করতে পারেন? :: হ্যাঁ, তবে AWS নতুন feature-এর পরিকল্পনা করছে না।
- নতুন customer-এর জন্য কোন managed service foundation model evaluate করে? :: Amazon Bedrock Evaluations।
- Drift কী? :: Deployment-এর পর ফলাফল বা ডেটা ধীরে ধীরে বদলায়, তাই model বাস্তবের সঙ্গে কম মেলে।

## Sources

- [Exam guide: domain 4](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/ai-practitioner-01-domain4.html)
- [SageMaker Clarify](https://docs.aws.amazon.com/sagemaker/latest/dg/clarify-configure-processing-jobs.html)
- [Clarify availability change](https://docs.aws.amazon.com/sagemaker/latest/dg/clarify-availability-change.html)
- [SageMaker Model Monitor](https://docs.aws.amazon.com/sagemaker/latest/dg/model-monitor.html)
- [Model Monitor availability change](https://docs.aws.amazon.com/sagemaker/latest/dg/model-monitor-availability-change.html)
- [Amazon Augmented AI](https://docs.aws.amazon.com/sagemaker/latest/dg/a2i-use-augmented-ai-a2i-human-review-loops.html)
- [SageMaker Ground Truth](https://docs.aws.amazon.com/sagemaker/latest/dg/sms.html)
- [Amazon Bedrock Evaluations](https://docs.aws.amazon.com/bedrock/latest/userguide/evaluation.html)
- [AWS Service Terms, section 50.10](https://aws.amazon.com/service-terms/)
- [Generative AI Lens: sustainability](https://docs.aws.amazon.com/wellarchitected/latest/generative-ai-lens/sustainability.html)
- [Generative AI Lens: smaller models](https://docs.aws.amazon.com/wellarchitected/latest/generative-ai-lens/gensus03-bp01.html)

## Question 1

**Domain:** Guidelines for Responsible AI
**Topic:** Legal risks

একটি marketing দল generative AI দিয়ে logo তৈরি করে। প্রকাশের পর আরেকটি company বলে, logo-টি তাদের নিবন্ধিত design-এর নকল।

এটি generative AI-এর কোন ঝুঁকি?

- A. Hallucination
- B. Intellectual property লঙ্ঘন
- C. Data drift
- D. Underfitting

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** দাবিটি হলো, তৈরি করা output সুরক্ষিত কাজের নকল। এটি intellectual property-র ঝুঁকি। Hallucination হলো মিথ্যা বক্তব্য। Data drift হলো deployment-এর পর ডেটার পরিবর্তন। Underfitting মানে model তার কাজের তুলনায় বেশি সরল।

</details>

## Question 2

**Domain:** Guidelines for Responsible AI
**Topic:** Subgroup analysis

একটি বীমা company-র model মোট 93% accuracy-তে claim অনুমোদন করে। বয়স্ক customer-রা অভিযোগ করেন, তাঁদের বৈধ claim প্রায়ই বাতিল হয়। Model বিভিন্ন বয়সের গোষ্ঠীর সঙ্গে আলাদা আচরণ করে কি না, company তা জানতে চায়।

Company-র প্রথমে কী করা উচিত?

- A. একই source থেকে আরও claim নিয়ে model আবার train করা
- B. প্রতিদিন process করা claim-এর সংখ্যা বাড়ানো
- C. বয়সের column মুছে model আবার release করা
- D. প্রতিটি বয়সের গোষ্ঠীর জন্য ভুলভাবে বাতিলের হার হিসাব করা

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Subgroup analysis গোষ্ঠীগুলোর মধ্যে একই metric তুলনা করে, আর দেখায় অভিযোগটি ঠিক কি না। একই ধরনের আরও ডেটা দিয়ে train করা মানে সমস্যা না বুঝেই ব্যবস্থা নেওয়া, আর তাতে সমস্যাটি আবার ফিরতে পারে। বেশি claim process করলে কিছুই মাপা হয় না। Column মুছলেও বয়সের proxy থেকে যেতে পারে, আর পার্থক্য আছে কি না তা জানা যায় না।

</details>

## Question 3

**Domain:** Guidelines for Responsible AI
**Topic:** Label quality analysis

একটি company model train করার আগে তিনজন মানুষ একই 500টি comment-কে "polite" বা "rude" হিসেবে চিহ্নিত করেন। তিন ভাগের এক ভাগ comment-এ তাঁরা একমত হন না। এরপর company এই কাজের নির্দেশনা নতুন করে লেখে।

সমস্যাটি খুঁজে পেতে company কোন পদ্ধতি ব্যবহার করেছে?

- A. Label quality analysis
- B. Subgroup analysis
- C. Drift monitoring
- D. Model distillation

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** ডেটার উত্তরগুলো সঠিক ও একরকম কি না, label quality analysis তা যাচাই করে, যেমন কয়েকজনের দেওয়া label মিলিয়ে। Subgroup analysis ভিন্ন ভিন্ন দলের জন্য model-এর ফল তুলনা করে। Drift monitoring model deploy করার পরের পরিবর্তন খোঁজে, আর এই model এখনো train-ই হয়নি। Distillation একটি ছোট model বানায়, কিছু যাচাই করে না।

</details>

## Question 4

**Domain:** Guidelines for Responsible AI
**Topic:** Monitoring tools

একটি bank কয়েক বছর ধরে Amazon SageMaker AI ও এর monitoring feature ব্যবহার করছে। Deploy করা model-এর prediction-এর quality কমলে দলকে জানায়, এমন একটি SageMaker feature সে ব্যবহার করে যেতে চায়।

কোন feature এটি দেয়?

- A. Amazon SageMaker Ground Truth
- B. Amazon SageMaker Model Cards
- C. Amazon SageMaker Model Monitor
- D. Amazon SageMaker JumpStart

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Model Monitor production-এ model-এর ওপর নজর রাখে, আর quality-তে drift হলে জানায়। এটি নতুন customer-দের জন্য বন্ধ, কিন্তু এই bank পুরোনো customer, তাই চালিয়ে যেতে পারে। Ground Truth training data-তে label দেওয়ার কাজ গোছায়। Model Cards একটি model-এর তথ্য লিখে রাখে। JumpStart শুরু করার জন্য আছে এমন model দেয়।

</details>

## Question 5

**Domain:** Guidelines for Responsible AI
**Topic:** Detection tools for new customers

একটি start-up ডিসেম্বর 2026-এ তার প্রথম AWS account খোলে। সে Amazon Bedrock-এ একটি text assistant তৈরি করবে। চালুর আগে সে toxicity-র দিক থেকে model-গুলো তুলনা করতে চায়, আর পরে ক্ষতিকর উত্তর filter করতে চায়।

তার কোন দুটি (TWO) feature ব্যবহার করা উচিত? (Select TWO.)

- A. Amazon SageMaker Clarify
- B. Amazon Bedrock Guardrails
- C. Amazon Augmented AI
- D. Amazon SageMaker Model Monitor
- E. Amazon Bedrock Evaluations

<details>
<summary>Answer</summary>

**Answer:** B, E

**Explanation:** Bedrock Evaluations চালুর আগে foundation model test ও তুলনা করে, আর Bedrock Guardrails চলার সময় input ও output filter করে। দুটিই নতুন customer-দের জন্য খোলা। Clarify, Augmented AI ও Model Monitor আর নতুন customer নেয় না। Augmented AI ও Model Monitor-এর উদ্দেশ্যও আলাদা: মানুষের যাচাই ও drift।

</details>
