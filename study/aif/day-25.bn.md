# দিন 25: Transparent ও explainable model

**Domain:** Guidelines for Responsible AI (14%)

একজন customer জিজ্ঞেস করেন, "আমার ঋণ কেন বাতিল হলো?" Bank-এর কেউ উত্তর দিতে না পারলে সমস্যা আছে, সিদ্ধান্তটি সঠিক হলেও। আজ শিখবেন একটি model কতটা খোলামেলা হতে পারে, কোন tool তার তথ্য লিখে রাখে ও test করে, আর স্পষ্ট ব্যাখ্যা পেতে কী ছাড়তে হয়।

## Objectives

- [ ] Transparency, interpretability ও explainability আলাদা করা
- [ ] Explainable model-এর সঙ্গে opaque model তুলনা করা
- [ ] SageMaker Model Cards, AWS AI Service Cards ও Amazon Bedrock Model Evaluation-এর মধ্যে বাছাই করা
- [ ] Performance ও safety-র সঙ্গে trade-off ব্যাখ্যা করা
- [ ] AI-এর একটি সিদ্ধান্তে human-centred design প্রয়োগ করা

## Core concepts

### শুনতে একই রকম তিনটি শব্দ

| শব্দ | যে প্রশ্নের উত্তর দেয় | উদাহরণ |
| --- | --- | --- |
| **Transparency** | এই system-টি কী, আর কীভাবে তৈরি হয়েছে? | Bank জানায় যে সে AI ব্যবহার করে, কোন ডেটায়, আর সীমাবদ্ধতা কী |
| **Interpretability** | Model ভেতরে কীভাবে কাজ করে, মানুষ কি তা অনুসরণ করতে পারে? | এক পাতার ছোট একটি decision tree |
| **Explainability** | কেন এই ফলাফল দিল, মানুষ বোঝে এমন কথায়? | "মূলত দুটি কিস্তি বাদ পড়ায় বাতিল হয়েছে" |

Interpretable model নিজেই নিজের ব্যাখ্যা। জটিল model-এর ক্ষেত্রে সিদ্ধান্তের পর বাইরে থেকে ব্যাখ্যা যোগ করতে হয়। প্রচলিত একটি পদ্ধতি হলো **feature attribution**: প্রতিটি input ফলাফলকে কতটা ওপরে বা নিচে ঠেলেছে, এটি তা অনুমান করে। **SHAP** এর একটি পরিচিত tool। Amazon SageMaker Clarify-ও এটি ব্যবহার করে, তবে Clarify নতুন customer-দের জন্য বন্ধ (দিন 24)।

### Explainable ও opaque model

**Opaque** model-কে প্রায়ই black box বলা হয়: input ও output দেখা যায়, কিন্তু অনুসরণ করা যায় এমন কারণ দেখা যায় না।

| | Transparent ও explainable | Opaque |
| --- | --- | --- |
| সাধারণ উদাহরণ | Linear regression, ছোট decision tree | Deep neural network, large language model |
| কীভাবে সিদ্ধান্ত নেয় | মানুষ ধাপগুলো অনুসরণ করতে পারে | লাখ লাখ বা শত কোটি মান একসঙ্গে কাজ করে |
| শক্তি | যাচাই, সংশোধন ও যুক্তি দিয়ে সমর্থন করা সহজ | ছবি, ভাষা ও জটিল pattern সামলায় |
| দুর্বলতা | জটিল pattern ধরতে না-ও পারে | ভুলের কারণ খুঁজে পাওয়া কঠিন |
| যেখানে মানায় | ঋণ, বীমা, চিকিৎসা, নিয়ন্ত্রিত সিদ্ধান্ত | অনুবাদ, ছবি খোঁজা, লেখার খসড়া |

সিদ্ধান্ত যখন কোনো মানুষের ওপর বড় প্রভাব ফেলে, বা নিয়ন্ত্রক কারণ জানতে চায়, তখন লক্ষ্য পূরণ করে এমন সবচেয়ে সরল model বাছুন।

কোনো LLM নিজের ব্যাখ্যা দিলে সতর্ক থাকুন। সেই ব্যাখ্যাও তৈরি করা text। এটি শুনতে যুক্তিসঙ্গত, কিন্তু উত্তরটি কীভাবে এসেছে তার প্রমাণ নয়।

### Transparency-র tool

| Tool বা উৎস | যা জানায় |
| --- | --- |
| **Amazon SageMaker Model Cards** | একটি model নিয়ে আপনার নিজের নথি: intended use, risk rating, training-এর বিবরণ, evaluation-এর ফলাফল ও বিবেচ্য বিষয় |
| **AWS AI Service Cards** | AWS-এর নিজের AI service নিয়ে AWS-এর নথি: intended use, সীমাবদ্ধতা ও design-এর সিদ্ধান্ত |
| **Amazon Bedrock Model Evaluation** | আপনার কাজে একটি model কেমন করে, metric, judge model বা মানুষ দিয়ে মাপা |
| **Open-source model** | Model-টি খুঁটিয়ে দেখা ও test করা যায়। কতটা প্রকাশ করা হয়, তা আলাদা আলাদা। |
| **ডেটার তথ্য** | Training data কোথা থেকে এসেছে, আর কী নেই |
| **Licence** | Model দিয়ে আপনি কী করতে পারবেন: বাণিজ্যিক ব্যবহার, পরিবর্তন, share করা |

**SageMaker Model Cards** নিয়ে মনে রাখার মতো কিছু তথ্য:

- ঝুঁকিকে unknown, low, medium বা high হিসেবে চিহ্নিত করা যায়।
- প্রতিটি পরিবর্তনে নতুন version তৈরি হয়, শুধু approval status বদলালে নয়। তাই auditor-দের জন্য ইতিহাস থাকে।
- Card-টি PDF হিসেবে export করা যায়।
- Model card শুধু **তথ্য লিখে রাখে**। এটি model test করে না, bias দূর করে না, কিছু block-ও করে না।

**Open source মানে পুরো transparent নয়।** কিছু model শুধু weight প্রকাশ করে, training data নয়। সবকিছু প্রকাশ করা হলেও বিশাল একটি model interpret করা কঠিন থাকে। আবার "open" মানে "যেকোনো কাজে বিনা বাধায়" নয়: licence পড়ুন।

### Trade-off

**Interpretability ও performance।** সরল model অনুসরণ করা সহজ, কিন্তু জটিল সমস্যায় জটিল model প্রায়ই ভালো ফল দেয়। এটি কোনো অটল নিয়ম নয়। Table data-র সহজ সমস্যায় সরল model-ও সমান ভালো হতে পারে। তাই সরল দিয়ে শুরু করুন, মাপুন, আর লাভ যথেষ্ট হলে তবেই বাড়তি জটিলতা মেনে নিন:

```flow
আগে একটি **সরল, interpretable** model test করুন
এটি কি লক্ষ্য পূরণ করে?
হ্যাঁ: এটিই ব্যবহার করুন | না: আরও জটিল একটি model test করুন
জটিল model-এর জন্য: ব্যাখ্যা, বাড়তি testing ও মানুষের যাচাই যোগ করুন
পছন্দ ও তার সীমাবদ্ধতা একটি model card-এ **লিখে রাখুন**
```

**Safety ও transparency।** খোলামেলা থাকলে আস্থা বাড়ে, আর বাইরের বিশেষজ্ঞরা ত্রুটি খুঁজে পান। কিন্তু বেশি খুঁটিনাটি আক্রমণকারীকে সাহায্য করে: filter-এর হুবহু নিয়ম দেখলে তা এড়ানোর পথ বোঝা যায়, আর training data-র বিবরণে ব্যক্তিগত তথ্য প্রকাশ পেতে পারে। ভালো মাঝামাঝি পথ হলো উদ্দেশ্য, সীমাবদ্ধতা, test-এর ফলাফল ও যোগাযোগের উপায় প্রকাশ করা, আর security-র খুঁটিনাটি ও ব্যক্তিগত ডেটা গোপন রাখা।

দুই দিকই মাপা যায়। Accuracy-র মতো metric দিয়ে performance মাপুন। Interpretability-র জন্য দেখুন, model কী করে তা মানুষ আগে থেকে বলতে বা সঠিকভাবে বুঝিয়ে বলতে পারে কি না।

### Explainable AI-এর জন্য human-centred design

Human-centred design শুরু হয় যে মানুষ সিদ্ধান্তটি পান তাঁকে দিয়ে, model দিয়ে নয়।

- **AI জড়িত আছে, তা বলুন**, আর content তৈরি করা হলে তা দেখান।
- **পাঠকের জন্য সিদ্ধান্ত ব্যাখ্যা করুন।** Customer-এর দরকার মূল কারণ ও পরের ধাপ। Auditor-এর দরকার ডেটা, version ও metric।
- **অনিশ্চয়তা দেখান।** একটি জোরালো উত্তরের চেয়ে "Low confidence, please check" বেশি সৎ।
- **Feedback নিন।** একটি thumbs-up button, সংশোধন বা অভিযোগের form দেখায় system কোথায় ব্যর্থ হচ্ছে। কাউকে তা পড়ে ব্যবস্থা নিতে হবে।
- **বেরোনোর পথ রাখুন।** মানুষ যেন সিদ্ধান্ত নিয়ে প্রশ্ন তুলতে পারেন, আর তা বদলাতে পারেন এমন একজন মানুষের কাছে পৌঁছাতে পারেন।

তুলনা করুন: "আবেদন বাতিল। Code 14।" আর "একটি স্বয়ংক্রিয় যাচাইয়ে বাতিল হয়েছে, মূলত এ বছর দুটি payment দেরিতে হওয়ায়। আপনি একজন মানুষকে দিয়ে পুনর্বিবেচনা চাইতে পারেন।"

## Exam traps and keywords

| প্রশ্নে যা দেখবেন | যা ভাববেন |
| --- | --- |
| "Document the intended use and risk rating" | SageMaker Model Cards |
| "Limits of an AWS AI service, described by AWS" | AWS AI Service Cards |
| "Compare models before choosing" | Amazon Bedrock Model Evaluation |
| "A regulator wants the reason for each decision" | Explainable model |
| "Black box" | Opaque model, যেমন deep neural network |
| "Which inputs influenced the prediction" | Feature attribution, SHAP |
| "Users can report wrong answers" | User-feedback mechanism, human-centred design |
| "May we use this model commercially?" | Licence |

- **ফাঁদ: model card একটি model-কে explainable করে।** এটি project-কে transparent করে। Model আগের মতোই opaque থাকে।
- **ফাঁদ: Model Cards আর AI Service Cards একই।** প্রথমটি আপনি লেখেন, আপনার model নিয়ে। দ্বিতীয়টি AWS লেখে, নিজের service নিয়ে।
- **ফাঁদ: সবচেয়ে accurate model সব সময় সেরা।** নিয়ন্ত্রিত সিদ্ধান্তে ব্যাখ্যার প্রয়োজনই নির্ধারক হতে পারে।
- **ফাঁদ: বেশি transparency মানেই বেশি নিরাপদ।** কিছু খুঁটিনাটি আক্রমণকারীকে সাহায্য করে।

## Hands-on lab

এটি কাগজে করার অনুশীলন। Riverbank নামে একটি কাল্পনিক bank-এর একটি model আছে, যা AU$20,000 পর্যন্ত ব্যক্তিগত ঋণ অনুমোদন করা উচিত কি না তার সুপারিশ দেয়। চূড়ান্ত সিদ্ধান্ত নেন bank-এর একজন কর্মী। Test-এ 25 বছরের বেশি বয়সী আবেদনকারীদের ক্ষেত্রে model-এর accuracy ছিল 91%, আর 25 বছরের কম বয়সীদের ক্ষেত্রে 78%।

- [ ] নমুনা উত্তর পড়ার আগে এই model card-টি লিখে নিন ও পূরণ করুন: উদ্দেশ্য, যে কাজে নয়, risk rating, ডেটা, ফলাফল, জানা সীমাবদ্ধতা, মানুষের নিয়ন্ত্রণ, feedback ও পরের পর্যালোচনা।
- [ ] এই bank-এর জন্য কোন ধরনের model বাছতেন ঠিক করুন, আর কারণ এক বাক্যে লিখুন।
- [ ] একজন customer-এর জন্য সর্বোচ্চ তিন বাক্যে একটি বাতিলের message লিখুন।
- [ ] Card-এর কোন অংশ প্রকাশ করতেন আর কোন অংশ ভেতরে রাখতেন, চিহ্নিত করুন।
- [ ] এই নমুনা উত্তরের সঙ্গে আপনার card মেলান:

| ঘর | নমুনা উত্তর |
| --- | --- |
| উদ্দেশ্য | AU$20,000 পর্যন্ত ব্যক্তিগত ঋণ অনুমোদন বা বাতিলের সুপারিশ করা |
| যে কাজে নয় | ব্যবসার ঋণ, বাড়ির ঋণ, বা কর্মী ছাড়া সিদ্ধান্ত |
| Risk rating | High, কারণ সিদ্ধান্তটি মানুষের ওপর বড় প্রভাব ফেলে |
| ডেটা | Bank-এর নিজের আগের ঋণ। 25 বছরের কম বয়সী আবেদনকারী কম। |
| ফলাফল | Accuracy 25 বছরের বেশি হলে 91%, আর 25 বছরের কম হলে 78% |
| জানা সীমাবদ্ধতা | তরুণ আবেদনকারীদের ক্ষেত্রে কম নির্ভরযোগ্য। এসব ক্ষেত্রের প্রতিটি একজন কর্মীকে যাচাই করতে হবে। |
| মানুষের নিয়ন্ত্রণ | একজন কর্মী সিদ্ধান্ত নেন, মূল কারণ দেখেন, আর model-এর সুপারিশ বাতিল করতে পারেন |
| Feedback | Customer পুনর্বিবেচনা চাইতে পারেন। দল প্রতি মাসে ফলাফল পড়ে। |
| পরের পর্যালোচনা | তিন মাস পর, বা ফলাফল বদলালে আরও আগে |

- [ ] বাকি উত্তরগুলো মেলান। একটি সরল, interpretable model মানায়, কারণ customer ও নিয়ন্ত্রকরা কারণ জানতে চাইবেন। উদ্দেশ্য, সীমাবদ্ধতা ও পুনর্বিবেচনার অধিকার প্রকাশ করা যায়। Customer-এর ডেটা ও fraud ধরার নিয়ম ভেতরে থাকে।

## Flashcards

- Transparency কী? :: একটি system কী, কীভাবে তৈরি আর তার সীমাবদ্ধতা কী, তা নিয়ে খোলামেলা থাকা।
- Explainability কী? :: একটি ফলাফলের বোধগম্য কারণ দিতে পারা।
- সহজে interpret করা যায় এমন এক ধরনের model বলুন। :: Linear regression বা ছোট একটি decision tree।
- Opaque এমন এক ধরনের model বলুন। :: Deep neural network, যেমন large language model।
- SageMaker Model Card কী লিখে রাখে? :: Intended use, risk rating, training-এর বিবরণ, evaluation-এর ফলাফল ও বিবেচ্য বিষয়।
- AWS AI Service Cards কে লেখে, আর কী নিয়ে? :: AWS, নিজের AI service নিয়ে।
- কোন tool আপনার কাজে foundation model তুলনা করে? :: Amazon Bedrock Model Evaluation।
- Interpretability ও performance-এর trade-off কী? :: সরল model অনুসরণ করা সহজ, কিন্তু জটিল সমস্যায় জটিল model প্রায়ই ভালো করে।
- বেশি transparency কেন safety কমাতে পারে? :: Filter বা ডেটার খুঁটিনাটি আক্রমণকারীকে সাহায্য করতে পারে, বা ব্যক্তিগত তথ্য প্রকাশ করতে পারে।
- AI-এর জন্য human-centred design-এর তিনটি নীতি বলুন। :: AI জড়িত তা বলা, পাঠকের জন্য সিদ্ধান্ত ব্যাখ্যা করা, আর feedback নেওয়া।
- Open source মানে কি model সহজে interpret করা যায়? :: না। বড় একটি open model-ও অনুসরণ করা কঠিন, আর এর ডেটা অপ্রকাশিত থাকতে পারে।

## Sources

- [Exam guide: domain 4](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/ai-practitioner-01-domain4.html)
- [SageMaker Model Cards](https://docs.aws.amazon.com/sagemaker/latest/dg/model-cards.html)
- [Responsible AI at AWS, with AI Service Cards](https://aws.amazon.com/ai/responsible-ai/)
- [Example of an AI Service Card](https://docs.aws.amazon.com/ai/responsible-ai/bedrock-guardrails/overview.html)
- [Amazon Bedrock Evaluations](https://docs.aws.amazon.com/bedrock/latest/userguide/evaluation.html)
- [Model explainability](https://docs.aws.amazon.com/sagemaker/latest/dg/clarify-model-explainability.html)
- [Interpretability versus explainability (archived whitepaper)](https://docs.aws.amazon.com/whitepapers/latest/model-explainability-aws-ai-ml/interpretability-versus-explainability.html)
- [Responsible AI Lens](https://docs.aws.amazon.com/wellarchitected/latest/responsible-ai-lens/responsible-ai-lens.html)

## Question 1

**Domain:** Guidelines for Responsible AI
**Topic:** Model documentation

একটি company Amazon SageMaker AI দিয়ে নিজের model তৈরি করে। Auditor-রা এমন একটি জায়গা চান, যেখানে প্রতিটি model-এর intended use, risk rating ও evaluation-এর ফলাফল লেখা থাকে।

কোন feature এই প্রয়োজন মেটায়?

- A. AWS AI Service Cards
- B. Amazon Bedrock Guardrails
- C. Amazon SageMaker JumpStart
- D. Amazon SageMaker Model Cards

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** SageMaker Model Cards intended use, risk rating ও evaluation-এর ফলাফল লিখে রাখে, আর audit-এর জন্য version রাখে। AI Service Cards AWS লেখে AWS-এর service নিয়ে, company-র model নিয়ে নয়। Guardrails চলার সময় content filter করে। JumpStart deploy করার জন্য আছে এমন model দেয়।

</details>

## Question 2

**Domain:** Guidelines for Responsible AI
**Topic:** Explainable models

একটি ঋণদাতাকে প্রতিটি আবেদনকারীকে সিদ্ধান্তের পেছনের সুনির্দিষ্ট কারণগুলো জানাতে হয়। Test-এ দেখা যায়, ছোট একটি decision tree ও একটি deep neural network দুটিই accuracy-র লক্ষ্য পূরণ করে।

ঋণদাতার কোন model বাছা উচিত?

- A. Neural network, কারণ এর parameter বেশি
- B. Decision tree, কারণ মানুষ এর ধাপগুলো অনুসরণ করতে পারে
- C. Neural network, কারণ এর সিদ্ধান্ত নিয়ে প্রশ্ন তোলা যায় না
- D. যেকোনো একটি, কারণ model card প্রতিটি সিদ্ধান্ত ব্যাখ্যা করে

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** দুটি model-ই যথেষ্ট accurate, তাই স্পষ্ট কারণের প্রয়োজনই নির্ধারক, আর ছোট decision tree ধাপে ধাপে পড়া যায়। Parameter বেশি হলে model অনুসরণ করা কঠিন হয়। যে সিদ্ধান্ত নিয়ে প্রশ্ন তোলা যায় না, তা প্রয়োজনের ঠিক উল্টো। Model card পুরো model-কে বর্ণনা করে, প্রতিটি সিদ্ধান্তকে নয়।

</details>

## Question 3

**Domain:** Guidelines for Responsible AI
**Topic:** Safety and transparency

একটি company তার public chatbot নিয়ে খোলামেলা হতে চায়। সে system-টি নিয়ে একটি web page করার পরিকল্পনা করে।

Safety রক্ষা করতে company-র কোন তথ্যটি ভেতরে রাখা উচিত?

- A. Filter-এর হুবহু নিয়ম, আর যেসব বাক্যাংশ তা পার হয়ে যায়
- B. Chatbot-টির উদ্দেশ্য
- C. উত্তরগুলো যে AI তৈরি করে, সেই তথ্য
- D. Chatbot-টির জানা সীমাবদ্ধতা

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Filter-এর হুবহু নিয়ম ও তার ফাঁক আক্রমণকারীকে সুরক্ষা এড়ানোর পথ দেখাবে। উদ্দেশ্য, AI-এর ব্যবহার ও জানা সীমাবদ্ধতা user-কে ঠিক করতে সাহায্য করে chatbot-কে কতটা বিশ্বাস করবেন, আর এগুলো আক্রমণকারীর তেমন কাজে আসে না।

</details>

## Question 4

**Domain:** Guidelines for Responsible AI
**Topic:** Human-centred design

একটি কর্মী portal AI দিয়ে training course-এর পরামর্শ দেয়। কর্মীরা বলেন, কেন একটি course-এর পরামর্শ এল তা তাঁরা জানেন না, আর পরামর্শ ভুল হলে কাউকে জানাতেও পারেন না।

কোন পরিবর্তনটি explainable AI-এর human-centred design মেনে চলে?

- A. Model-টি বদলে আরও বড় একটি model নেওয়া
- B. কম confidence-এর পরামর্শ কোনো নোটিশ ছাড়া লুকিয়ে ফেলা
- C. প্রতিটি পরামর্শের পাশে ছোট একটি কারণ দেখানো ও feedback button যোগ করা
- D. Portal-এর source code সব কর্মীর কাছে প্রকাশ করা

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** ছোট একটি কারণ সিদ্ধান্তকে বোধগম্য করে, আর feedback button দিয়ে user ভুল জানাতে পারেন। ঠিক এই দুটি জিনিসেরই অভাব ছিল। বড় model এর কোনোটিই দেয় না। চুপচাপ পরামর্শ লুকালে system-এর transparency কমে। Source code বেশির ভাগ কর্মীর কাছে একটি পরামর্শ ব্যাখ্যা করে না।

</details>

## Question 5

**Domain:** Guidelines for Responsible AI
**Topic:** Transparency of open models

একটি দল বাণিজ্যিক product-এ একটি open-source language model ব্যবহার করতে চায়। সে model-টির উৎস ও উপযুক্ততা বুঝতে চায়।

কোন দুটি (TWO) পদক্ষেপ দলটিকে সাহায্য করে? (Select TWO.)

- A. ধরে নেওয়া যে open source মানে যেকোনো ব্যবহার করা যায়
- B. Licence ও training data নিয়ে প্রকাশিত তথ্য পড়া
- C. Model-টি নিরাপদ কি না, model-কেই জিজ্ঞেস করা
- D. দলের নিজের কাজের উদাহরণ দিয়ে model evaluate করা
- E. সবচেয়ে বেশি download হওয়া model বাছা

<details>
<summary>Answer</summary>

**Answer:** B, D

**Explanation:** Licence জানায় বাণিজ্যিক ব্যবহার করা যাবে কি না, আর ডেটার তথ্য model-এর উৎস দেখায়। দলের নিজের উদাহরণে evaluation করলে উপযুক্ততা বোঝা যায়। Open licence-ও ব্যবহার সীমিত করতে পারে। নিজেকে নিয়ে model-এর বক্তব্য শুধু তৈরি করা text। Download-এর সংখ্যা উৎস বা উপযুক্ততা নিয়ে তেমন কিছু বলে না।

</details>
