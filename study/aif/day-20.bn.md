# দিন 20: Foundation model train ও fine-tune করা

**Domain:** Applications of Foundation Models (28%)

এই পরীক্ষায় আপনাকে কোনো model train করতে হবে না। জানতে হবে কোন ধরনের training কী করে, কেমন ডেটা লাগে, আর ডেটা ভালো বা খারাপ হয় কীসে। দিন 17-এ RAG ও prompting-এর সঙ্গে এই পদ্ধতিগুলোর খরচের তুলনা আছে।

## Objectives

- [ ] Pre-training, fine-tuning, continuous pre-training ও distillation-এর কোনটি কোথায় লাগে তা বলা
- [ ] Labelled ও unlabelled ডেটার সঙ্গে training পদ্ধতি মেলানো
- [ ] Instruction tuning, domain adaptation ও transfer learning ব্যাখ্যা করা
- [ ] ভালো training data set-এর গুণগুলো বলা
- [ ] চার ধাপে RLHF বর্ণনা করা

## Core concepts

### Train করার চারটি উপায়

একজন নতুন ডাক্তারের কথা ভাবুন। School থেকে তিনি বিস্তৃত জ্ঞান পান। Medical journal একটি ক্ষেত্রের নতুন জ্ঞান যোগ করে। অভিজ্ঞ সহকর্মীর সঙ্গে অনুশীলন শেখায় একটি নির্দিষ্ট কাজ কীভাবে করতে হয়।

| পদ্ধতি | কী ঘটে | ডেটা | ফল |
| --- | --- | --- | --- |
| **Pre-training** | Model শূন্য থেকে ভাষা ও সাধারণ pattern শেখে | বিপুল পরিমাণ **unlabelled** ডেটা | একটি নতুন foundation model |
| **Continuous pre-training** | আগের একটি model সাধারণ লেখা থেকে আরও শেখে | একটি ক্ষেত্রের অনেক **unlabelled** লেখা | Model ক্ষেত্রটি ও তার শব্দ আরও ভালো জানে |
| **Fine-tuning** | আগের একটি model একটি কাজ করতে শেখে | অল্প কিছু **labelled** উদাহরণ: prompt ও আদর্শ উত্তর | Model এই কাজটি আরও ভালো করে |
| **Distillation** | ছোট model বড় model-এর উত্তর থেকে শেখে | **Prompt**; উত্তর লেখে বড় model | এই use case-এর জন্য ছোট, দ্রুত ও সস্তা model |

- Pre-training-এর খরচ অন্যগুলোর চেয়ে অনেক বেশি। অল্প কিছু company এটি করে। বেশির ভাগই অন্যের pre-train করা model দিয়ে শুরু করে।
- Distillation-এ বড় model হলো **teacher**, ছোটটি **student**। Student আপনার use case-এ ভালো হয়, সবকিছুতে নয়।
- চারটিই model-এর **weights** বদলায়। Weights হলো ভেতরের সংখ্যা, যা শেখা জিনিস ধরে রাখে। Prompting ও RAG তা বদলায় না।

**Continuous** pre-training-কে **continued** pre-training-ও বলা হয়। এখানে "continuous" মানে "আরও চালিয়ে যাওয়া"। Model প্রতিটি chat থেকে নিজে নিজে শেখে না।

### Model কীভাবে দক্ষতা পায়

```flow
**Pre-training:** unlabelled ডেটা থেকে বিস্তৃত জ্ঞান
ঐচ্ছিক: আপনার ক্ষেত্রের লেখা দিয়ে **continuous pre-training**
আপনার কাজের labelled উদাহরণ দিয়ে **fine-tuning**
ঐচ্ছিক: মানুষের feedback (**RLHF**), যাতে উত্তর মানুষের পছন্দের সঙ্গে মেলে
কেউ ব্যবহার করার আগে **evaluation**
```

### Fine-tuning-এর পদ্ধতি

Exam guide এই শব্দগুলো একসঙ্গে লেখে, আর এগুলোর অর্থ কিছুটা মিলে যায়। **Transfer learning** হলো মূল ধারণা। অন্যগুলো তা কাজে লাগানোর উপায়।

| শব্দ | অর্থ | উদাহরণ |
| --- | --- | --- |
| **Transfer learning** | এক কাজের জন্য শেখা জ্ঞান দিয়ে কাছাকাছি আরেকটি কাজ শুরু করা | কুকুর চেনে এমন model অল্প কিছু ছবি থেকে বিড়াল চিনতে শেখে |
| **Instruction tuning** | নির্দেশ ও ভালো উত্তরের labelled জোড়া দিয়ে train করা | "Summarise this claim in two sentences", সঙ্গে একটি আদর্শ সারাংশ |
| **Domain adaptation** | Model-কে একটি ক্ষেত্রের ভাষার সঙ্গে মানিয়ে নেওয়া | আইনের model চুক্তির শব্দ শেখে |
| **Continuous pre-training** | নতুন unlabelled লেখা দিয়ে pre-training চালিয়ে যাওয়া | Model হাজার হাজার technical manual পড়ে |

দ্রুত যাচাই: Model-কে কি **একটি কাজ মেনে চলতে** আরও ভালো হতে হবে? তাহলে instruction tuning ভাবুন। তাকে কি **একটি ক্ষেত্রের ভাষা বুঝতে** আরও ভালো হতে হবে? তাহলে domain adaptation বা continuous pre-training ভাবুন। Continuous pre-training-এর পরে কাজের উপযোগী হতে model-এর সাধারণত instruction tuning-ও লাগে।

### AWS কী দেয়

- **Amazon Bedrock**-এ server না সামলেই model customise করা যায়। এর বর্তমান পদ্ধতি হলো **supervised fine-tuning** (labelled জোড়া), **reinforcement fine-tuning** (একটি reward function উত্তরে score দেয়, তাই labelled জোড়া লাগে না) ও **distillation**।
- **Amazon SageMaker AI**-তে model, পদ্ধতি ও infrastructure বাছাইয়ের সুযোগ বেশি। SageMaker HyperPod-এ Amazon Nova model-এর continued pre-training AWS documentation-এ আছে।

পুরোনো course-এ continued pre-training-কে Bedrock-এর feature বলা হয়। Bedrock user guide-এর customisation পদ্ধতির বর্তমান তালিকায় এটি নেই। তবে exam guide এখনো এই **পদ্ধতির** নাম নেয়, তাই এটি কী তা শিখুন।

### ডেটা প্রস্তুত করা

Model তার উদাহরণ নকল করে, ভালো হোক বা খারাপ। বেশি ডেটা ভুল ডেটা ঠিক করে না।

| গুণ | যে প্রশ্ন করবেন | উপেক্ষা করলে |
| --- | --- | --- |
| **Curation** | প্রাসঙ্গিক উদাহরণ বেছেছি? ভুল ও duplicate সরিয়েছি? | Model ভুল শেখে |
| **Governance** | এই ডেটা ব্যবহার করতে পারি? কে অনুমোদন দিল, উৎস কী, ব্যক্তিগত ডেটা সরানো হয়েছে? | গোপনীয়তা, copyright ও compliance-এর সমস্যা |
| **Size** | এই পদ্ধতির জন্য যথেষ্ট উদাহরণ আছে? | Model খুব কম শেখে, বা অল্প উদাহরণগুলো মুখস্থ করে |
| **Labelling** | প্রতিটি উত্তর কি সঠিক? সব labeller কি একই নিয়ম মানেন? | Model অসংগত উত্তর দেয় |
| **Representativeness** | ডেটা কি বাস্তব ব্যবহারের মতো, সব দল, ভাষা ও বিরল ঘটনাসহ? | যারা বাদ পড়েছে, তাদের জন্য model খারাপ কাজ করে |

কিছু উদাহরণ training-এর বাইরে রাখুন, আর শুধু model পরীক্ষা করতে ব্যবহার করুন। না হলে আপনি তার স্মৃতি মাপবেন, দক্ষতা নয়।

### Reinforcement learning from human feedback (RLHF)

"সহায়ক", "ভদ্র" বা "নিরাপদ"-এর মতো গুণকে একটি সঠিক উত্তর হিসেবে লেখা কঠিন। কিন্তু দুটি উত্তরের কোনটি ভালো, মানুষ তা সহজেই বলতে পারে। **RLHF** এই পছন্দগুলো কাজে লাগায়।

```flow
মানুষ prompt ও ভালো উত্তর লেখেন, আর তা দিয়ে model **fine-tune** করা হয়
Model একটি prompt-এর কয়েকটি উত্তর লেখে, আর **মানুষ সেগুলো ক্রমে সাজান**
এই ক্রম দিয়ে একটি **reward model** train হয়, যা বলে মানুষ কোনটি পছন্দ করবে
Language model-কে **বেশি reward** পাওয়ার জন্য train করা হয়
```

RLHF model-কে আরও সহায়ক, সৎ ও নিরাপদ করে। এতে সময় লাগে, কারণ মানুষকে অনেক উত্তর বিচার করতে হয়। সেই মানুষদের মধ্যেও বৈচিত্র্য থাকা উচিত, কারণ model **তাঁদের** পছন্দ শেখে।

**Amazon SageMaker Ground Truth** দিয়ে মানুষ ডেটা label করতে ও উত্তর ক্রমে সাজাতে পারেন। AWS এটি নতুন customer-দের জন্য বন্ধ করেছে। পুরোনো customer-রা এখনো ব্যবহার করতে পারেন।

## Exam traps and keywords

| প্রশ্নে যা দেখবেন | যা ভাববেন |
| --- | --- |
| "Unlabelled data", "from scratch" | Pre-training |
| "Unlabelled documents from our industry", "keep teaching the model" | Continuous pre-training |
| "Labelled prompt and response pairs" | Fine-tuning, instruction tuning |
| "Smaller, cheaper model with similar quality for one use case" | Distillation |
| "Knowledge from one task helps with a related task" | Transfer learning |
| "Human preferences", "rank the answers", "reward model" | RLHF |
| "Works badly for one group of users" | ডেটা representative নয় |

- **ফাঁদ: fine-tuning-এ pre-training-এর সমান ডেটা লাগে।** অনেক কম লাগে, তবে উদাহরণগুলো labelled হতে হবে।
- **ফাঁদ: আজকের দাম শেখাতে model fine-tune করুন।** যে তথ্য ঘন ঘন বদলায়, তার জায়গা RAG।
- **ফাঁদ: distillation বড় model-কে সংকুচিত করে।** এটি প্রথম model-এর উত্তর দিয়ে দ্বিতীয় একটি ছোট model train করে।
- **ফাঁদ: বড় data set সব সময় ভালো।** সঠিক, বৈচিত্র্যময় ও অনুমোদিত উদাহরণ আগে।

## Hands-on lab

এটি কাগজে করার অনুশীলন। কাজটি হলো: model একটি parcel company-কে লেখা customer-এর message পড়ে, আর একটি category (`late`, `damaged`, `address` বা `other`) ও একটি ভদ্র বাক্য ফেরত দেয়।

- [ ] ছয়টি training উদাহরণ লিখুন। প্রতিটিতে একটি message ও একই format-এ একটি আদর্শ উত্তর থাকবে।
- [ ] যাচাই করুন: সব category আছে? ছোট message, বানান ভুল ও নানা ধরনের customer আছে?
- [ ] যা এই set-কে অন্যায্য বা অব্যবহারযোগ্য করে, তা চিহ্নিত করুন।
- [ ] কে ডেটা অনুমোদন করবেন, আর ব্যক্তিগত ডেটা কীভাবে সরাবেন, তা ঠিক করুন।
- [ ] নমুনা উত্তরের সঙ্গে মিলিয়ে দেখুন।

**নমুনা উত্তর: ছয়টি উদাহরণ**

| Message | আদর্শ উত্তর |
| --- | --- |
| "My parcel should have come on Monday." | `late`: I'm sorry about the delay, and I'll check where your parcel is. |
| "box broken, cup in pieces" | `damaged`: I'm sorry that your item arrived broken. Please send us a photo. |
| "I moved. Can you send it to my new home?" | `address`: Of course. Please tell us the new address before delivery. |
| "Do you deliver on public holidays?" | `other`: Thank you for asking. I'll check the holiday times for you. |
| "3rd time late!!! I want my money back" | `late`: I'm sorry that this happened again. I'll pass your refund request to our team. |
| "Hello, the parcel is wet and the book inside is ruined." | `damaged`: I'm sorry about your book. Please send us a photo of it. |

**নমুনা উত্তর: যেসব সমস্যা খুঁজবেন**

| সমস্যা | কেন গুরুত্বপূর্ণ | সমাধান |
| --- | --- | --- |
| আসল নাম, phone নম্বর বা ঠিকানা | গোপনীয়তা; model এগুলো আবার বলে ফেলতে পারে | সরান বা বদলে দিন |
| সব message নিখুঁত ইংরেজিতে | অন্য customer-দের জন্য খারাপ কাজ করে | অনুমতি নিয়ে বাস্তব ধরনের লেখা যোগ করুন |
| 90% উদাহরণ `late` | Model বড় বেশি `late` বাছে | Category-গুলোর ভারসাম্য আনুন |
| দুজন একই message-এ আলাদা label দেন | Model কোনো নিয়ম শিখতে পারে না | Label করার নিয়ম লিখুন, আর নমুনা যাচাই করুন |
| প্রতিযোগীর website থেকে নেওয়া message | ব্যবহারের অধিকার না-ও থাকতে পারে | নিজের অনুমোদিত ডেটা ব্যবহার করুন |

ছয়টি উদাহরণ শুধু format দেখায়। Model fine-tune করতে এগুলো যথেষ্ট নয়। Amazon Nova 2 model-এর জন্য AWS 2,000 থেকে 10,000 নমুনার পরামর্শ দেয়, আর বলে যে পরিমাণের আগে মান।

## Flashcards

- Pre-training-এ কোন ডেটা লাগে? :: বিপুল পরিমাণ unlabelled ডেটা।
- Fine-tuning-এ কোন ডেটা লাগে? :: তুলনায় ছোট একটি labelled set, যেমন prompt ও response-এর জোড়া।
- Continuous pre-training কী করে? :: আগের একটি model-কে unlabelled লেখা দিয়ে আরও train করে, প্রায়ই একটি ক্ষেত্রের লেখা দিয়ে।
- Distillation কী? :: ছোট student model বড় teacher model-এর উত্তর থেকে শেখে।
- Transfer learning কী? :: এক কাজের জ্ঞান দিয়ে কাছাকাছি আরেকটি কাজ শুরু করা।
- Instruction tuning কী? :: নির্দেশ ও ভালো উত্তরের জোড়া দিয়ে fine-tuning।
- Domain adaptation কী? :: Model-কে একটি ক্ষেত্রের ভাষা ও জ্ঞানের সঙ্গে মানিয়ে নেওয়া।
- Representative ডেটা মানে কী? :: ডেটা বাস্তব ব্যবহারের মতো, সব দল ও বিরল ঘটনাসহ।
- RLHF-এ reward model কী করে? :: একটি উত্তর মানুষের কতটা পছন্দ হবে, তা অনুমান করে।
- Amazon Bedrock কোন তিনটি customisation পদ্ধতির কথা বলে? :: Supervised fine-tuning, reinforcement fine-tuning ও distillation।
- Prompting ও RAG কি model-এর weights বদলায়? :: না। Training ও fine-tuning বদলায়।

## Sources

- [Exam guide: Domain 3](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/ai-practitioner-01-domain3.html)
- [Bedrock model customization](https://docs.aws.amazon.com/bedrock/latest/userguide/custom-models.html)
- [Bedrock model distillation](https://docs.aws.amazon.com/bedrock/latest/userguide/model-distillation.html)
- [Bedrock reinforcement fine-tuning](https://docs.aws.amazon.com/bedrock/latest/userguide/reinforcement-fine-tuning.html)
- [Prepare data to fine-tune Amazon Nova 2](https://docs.aws.amazon.com/bedrock/latest/userguide/nova-2-sft-data-prep.html)
- [Continued pre-training for Amazon Nova](https://docs.aws.amazon.com/nova/latest/nova2-userguide/nova-cpt.html)
- [SageMaker AI model customization](https://docs.aws.amazon.com/sagemaker/latest/dg/customizing-models.html)
- [Instruction-based fine-tuning](https://docs.aws.amazon.com/sagemaker/latest/dg/jumpstart-foundation-models-fine-tuning-instruction-based.html)
- [Domain adaptation fine-tuning](https://docs.aws.amazon.com/sagemaker/latest/dg/jumpstart-foundation-models-fine-tuning-domain-adaptation.html)
- [What is transfer learning?](https://aws.amazon.com/what-is/transfer-learning/)
- [What is RLHF?](https://aws.amazon.com/what-is/reinforcement-learning-from-human-feedback/)
- [SageMaker Ground Truth](https://docs.aws.amazon.com/sagemaker/latest/dg/sms.html)

## Question 1

**Domain:** Applications of Foundation Models
**Topic:** Training methods

একটি energy company-র কাছে unlabelled technical report-এর খুব বড় সংগ্রহ আছে। তারা চায় আগের একটি foundation model শিল্পটির ভাষা আরও ভালো বুঝুক। কেউ উদাহরণ হিসেবে প্রশ্ন ও উত্তর লেখেনি।

এই ডেটার সঙ্গে কোন পদ্ধতি মানায়?

- A. Instruction tuning
- B. Continuous pre-training
- C. Few-shot prompting
- D. শূন্য থেকে pre-training

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Continuous pre-training একটি ক্ষেত্রের unlabelled লেখা দিয়ে আগের model-কে আরও শেখায়। Instruction tuning-এ labelled জোড়া লাগে, যা এখানে নেই। Few-shot prompting prompt-এ অল্প কিছু উদাহরণ দেয়, বড় সংগ্রহ থেকে model-কে শেখাতে পারে না। শূন্য থেকে train করলে অনেক বেশি খরচে নতুন model তৈরি হতো, অথচ চাওয়া হয়েছে আগের একটি model।

</details>

## Question 2

**Domain:** Applications of Foundation Models
**Topic:** Transfer learning

একটি team-এর কাছে এমন একটি model আছে, যা ছবিতে truck চেনে। এখন তাদের বাস চেনার model দরকার, আর বাসের label করা ছবি আছে মাত্র 400টি। Team truck-এর model-টিকে শুরু হিসেবে নিয়ে নতুন ছবি দিয়ে সেটিকে আরও train করে।

Team কোন ধারণা ব্যবহার করছে?

- A. Reinforcement learning from human feedback
- B. শূন্য থেকে pre-training
- C. Transfer learning
- D. Model distillation

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Transfer learning একটি কাজে model যা শিখেছে, তা কাছাকাছি আরেকটি কাজের শুরু হিসেবে ব্যবহার করে। তাই নতুন উদাহরণ কম লাগে। Reinforcement learning from human feedback ব্যবহার করে উত্তর নিয়ে মানুষের সাজানো ক্রম। শূন্য থেকে pre-training করলে আগের model কাজে লাগত না, আর অনেক বেশি ডেটা লাগত। Distillation বড় model-এর উত্তর দিয়ে একটি ছোট model train করে।

</details>

## Question 3

**Domain:** Applications of Foundation Models
**Topic:** Data preparation

একটি bank 5,000টি chat দিয়ে একটি model fine-tune করে। সবগুলোই একটি শহরের 25 থেকে 35 বছর বয়সী customer-দের। চালুর পরে বয়স্ক customer-রা খারাপ উত্তর পান।

Training data-র কোন গুণটি ছিল না?

- A. Encryption
- B. Versioning
- C. Compression
- D. Representativeness

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** যেসব customer model-টি ব্যবহার করেন, ডেটা তাঁদের সবাইকে তুলে ধরেনি। Encryption ডেটা রক্ষা করে, কিন্তু তার ভেতরে কী আছে তা বদলায় না। Versioning ডেটার পরিবর্তন লিখে রাখে। Compression storage-এর জায়গা বাঁচায়। কোনোটিই বাদ পড়া দলকে যোগ করে না।

</details>

## Question 4

**Domain:** Applications of Foundation Models
**Topic:** RLHF

একটি company চায় তার assistant এমন উত্তর দিক, যা মানুষের কাছে সহায়ক ও ভদ্র মনে হয়। কর্মীরা একই prompt-এর কয়েকটি উত্তর তুলনা করে ক্রমে সাজান। এই ক্রম model train করতে ব্যবহার হয়।

এটি কোন technique?

- A. Reinforcement learning from human feedback
- B. Unsupervised clustering
- C. Domain adaptation
- D. Prompt caching

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** RLHF মানুষের পছন্দকে reward-এ পরিণত করে, যা model-কে পথ দেখায়। Clustering কোনো feedback ছাড়াই একই রকম ডেটা দলে ভাগ করে। Domain adaptation একটি ক্ষেত্রের ভাষা শেখায়। Prompt caching সময় ও খরচ বাঁচাতে prompt-এর অংশ আবার ব্যবহার করে, কিছু train করে না।

</details>

## Question 5

**Domain:** Applications of Foundation Models
**Topic:** Fine-tuning data

একটি company নির্দিষ্ট format-এ পণ্যের বর্ণনা লেখার জন্য একটি model fine-tune করতে চায়। তারা কয়েকটি team থেকে উদাহরণ সংগ্রহ করেছে।

কোন দুটি পদক্ষেপ training data উন্নত করে? (Select TWO.)

- A. ভুল ও duplicate উদাহরণ সরানো
- B. যাচাই না করে যত বেশি সম্ভব উদাহরণ যোগ করা
- C. ডেটা unlabelled করতে আদর্শ উত্তরগুলো মুছে ফেলা
- D. Training ও চূড়ান্ত পরীক্ষায় একই উদাহরণ ব্যবহার করা
- E. সব labeller-কে একই লিখিত নিয়ম দেওয়া

<details>
<summary>Answer</summary>

**Answer:** A, E

**Explanation:** Curation এমন ভুল সরায়, যা model নকল করত। একই নিয়ম label-গুলোকে সংগত রাখে। যাচাই না করা উদাহরণ ভুল যোগ করতে পারে। কোনো কাজের জন্য fine-tuning-এ আদর্শ উত্তর লাগে। Training-এর উদাহরণ দিয়ে পরীক্ষা করলে model কী মনে রেখেছে তা দেখা যায়, নতুন পণ্য কীভাবে সামলায় তা নয়।

</details>
