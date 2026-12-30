# দিন 13: Infrastructure ও খরচের ভারসাম্য

**Domain:** Fundamentals of GenAI (24%)

গতকাল আপনি service বেছেছেন। আজ তার নিচের স্তর দেখবেন: AWS infrastructure কী দেয়, আর গতি, capacity ও অবস্থানের জন্য কত দাম দিতে হয়। পরীক্ষায় দাম প্রায় জিজ্ঞেস করা হয় না। জিজ্ঞেস করা হয়, নির্দিষ্ট পরিস্থিতিতে কোনটির খরচ কম, বা কোনটি দ্রুত উত্তর দেয়।

## Objectives

- [ ] নিরাপত্তা, compliance, responsibility ও safety-তে AWS infrastructure কী যোগ করে তা ব্যাখ্যা করা
- [ ] Traffic-এর ধরনের সঙ্গে on-demand, service tier, batch বা Provisioned Throughput মেলানো
- [ ] Custom model খরচ কীভাবে বদলায় তা ব্যাখ্যা করা
- [ ] In-Region, geographic ও global inference-এর মধ্যে বেছে নেওয়া
- [ ] মাসিক token-এর বিল অনুমান করা

## Core concepts

### AWS infrastructure যা যোগ করে

| সুবিধা | AWS যা দেয় | আপনাকে যা করতে হয় |
| --- | --- | --- |
| **Security** | সুরক্ষিত data centre, encryption, আর IAM দিয়ে access নিয়ন্ত্রণ | প্রতিটি user ও application-কে শুধু প্রয়োজনীয় permission দিন |
| **Compliance** | ISO ও SOC-এর মতো মানের audit, আর HIPAA eligible service | *আপনার* application নিয়ম মানছে কি না নিশ্চিত করুন |
| **Responsibility** | AI Service Cards-এর মতো document, যাতে উদ্দিষ্ট ব্যবহার ও সীমাবদ্ধতা লেখা থাকে | উপযুক্ত কাজে model ব্যবহার করুন, আর fairness পরীক্ষা করুন |
| **Safety** | Amazon Bedrock Guardrails-এর মতো tool, যা ক্ষতিকর content filter করে | সেগুলো চালু করুন ও configure করুন |

ISO আন্তর্জাতিক মান প্রকাশ করে। SOC report হলো একটি company-র নিয়ন্ত্রণব্যবস্থা নিয়ে স্বাধীন auditor-এর report। HIPAA হলো স্বাস্থ্যের ডেটা রক্ষার একটি মার্কিন আইন।

এটি **shared responsibility model** মেনে চলে। AWS infrastructure রক্ষা করে, আর তার ওপর আপনি যা রাখেন তা রক্ষা করেন আপনি। Service-এর certificate থাকলেই আপনার application আপনাআপনি compliant হয় না।

Bedrock নিয়ে দুটি তথ্য প্রায়ই আসে:

- AWS ও model company-গুলো আপনার prompt ও উত্তর দিয়ে base model **train করে না**।
- Bedrock যেসব model চালায়, সেগুলোর ক্ষেত্রে **model company** আপনার prompt ও উত্তর **দেখে না**।

নিরাপত্তার service-গুলো আছে দিন 26-এ।

### Model-এর দাম দেওয়ার উপায়

Token-এর কথা দিন 9-এ এসেছে। On-demand হলো প্রতিটি input ও output token-এর স্বাভাবিক দাম। অন্য option-গুলোতে কিছু একটা ছেড়ে কম দাম বা আরও পাকা প্রতিশ্রুতি পাওয়া যায়।

| Option | যার দাম দেন | যা পান | যা ছাড়েন |
| --- | --- | --- | --- |
| **On-demand** (Standard tier) | প্রতিটি token | নমনীয়তা, আর বসে থাকলে খরচ নেই | Capacity সবার সঙ্গে ভাগ করা, আর quota আছে |
| **Priority tier** | প্রতি token-এ বেশি দাম | সবচেয়ে দ্রুত উত্তর, reservation ছাড়াই | টাকা |
| **Flex tier** | প্রতি token-এ কম দাম | সাশ্রয় | গতি: request-এ বেশি সময় লাগতে পারে |
| **Reserved tier** | 1 বা 3 মাসের জন্য reserve করা tokens per minute-এর নির্দিষ্ট দাম | গুরুত্বপূর্ণ application-এর জন্য অগ্রাধিকার পাওয়া capacity | নমনীয়তা |
| **Batch** | কম দাম, নির্বাচিত model-এ 50% কম | এক job-এ অনেক prompt, ফল Amazon S3-তে | সঙ্গে সঙ্গে উত্তর |
| **Provisioned Throughput** | ঘণ্টা হিসাবে, ব্যবহার হোক বা না হোক | নির্দিষ্ট মাত্রার throughput | Traffic কম হলে টাকা |

সব model সব option support করে না। Exam guide-এ **token-based pricing**, **provisioned throughput** ও **custom models**-এর নাম আছে, তাই আগে এগুলো শিখুন।

```flow
ফলের জন্য user কি কয়েক ঘণ্টা অপেক্ষা করতে পারেন?
**হ্যাঁ**: batch | **না**: পরের প্রশ্ন
Traffic কি বেশি, স্থির ও অনুমানযোগ্য?
**হ্যাঁ**: Provisioned Throughput বা Reserved tier তুলনা করুন | **না**: on-demand
```

### Custom model-এর খরচ শুধু training নয়

Custom model মানে এমন model, যা আপনি নিজের ডেটা দিয়ে মানিয়ে নিয়েছেন। চারটি খরচ ধরুন: ডেটা প্রস্তুত করা, training, model জমা রাখা, আর model চালানো।

Bedrock-এ custom model সাধারণত **Provisioned Throughput**-এ চলে এসেছে, তাই কেউ প্রশ্ন না করলেও ঘণ্টা হিসাবে দাম দিতে হয়। অনেক course এটিকে বাঁধা নিয়ম হিসেবে শেখায়। এখন কিছু custom model **on demand**-ও চলতে পারে, তবে শুধু নির্দিষ্ট base model, training পদ্ধতি ও Region-এ।

আগে আরও ভালো prompt বা RAG চেষ্টা করুন। এগুলোতে কোনো model train করতেই হয় না। দিন 17-তে এই পছন্দগুলোর তুলনা আছে।

### অন্য ভারসাম্যগুলো

| আপনি যা চান | সাধারণত তার মানে | তার দাম |
| --- | --- | --- |
| **Responsiveness** | ছোট model, Priority tier, বা user-দের কাছের Region | কিছুটা মান, বা বেশি দাম |
| **Availability ও redundancy** | একাধিক Region, বা backup হিসেবে দ্বিতীয় model | বেশি কাজ, বেশি test, কখনো দ্বিগুণ resource |
| **Performance** (মান) | বড় model বা লম্বা prompt | বেশি টাকা ও বেশি অপেক্ষা |
| **Regional coverage** | আপনার দরকারি জায়গায় পাওয়া যায় এমন model | বাছার মতো model কম |

সব একসঙ্গে প্রায় কখনোই পাওয়া যায় না। প্রশ্নের পরিস্থিতিতে কোনটি সবার আগে, তা দেখুন।

দুটি সহজ সাশ্রয়ে তেমন কিছু হারাতে হয় না: উত্তরের দৈর্ঘ্য সীমিত করুন, আর prompt-এর লম্বা একটি অংশ বারবার এলে **prompt caching** ব্যবহার করুন। Cache করা text-এর খরচ কম, আর উত্তরও দ্রুত আসে।

### Cross-Region inference

ব্যস্ত সময়ে একটি Region-এ আপনার request-এর জন্য যথেষ্ট capacity না-ও থাকতে পারে। **Cross-Region inference** দিয়ে Bedrock একটি request অন্য Region-এ process করতে পাঠাতে পারে। এতে *inference profile* ব্যবহার হয়, যাতে একটি model আর request যেসব Region-এ যেতে পারে তা লেখা থাকে।

| | In-Region | Geographic | Global |
| --- | --- | --- | --- |
| Request কোথায় process হয়? | শুধু আপনার Region-এ | একটি ভৌগোলিক এলাকার Region-গুলোতে, যেমন US, EU বা APAC | বিশ্বের যেকোনো supported commercial Region-এ |
| Capacity | এক Region-এর | বেশি | সবচেয়ে বেশি |
| দাম | স্বাভাবিক | স্বাভাবিক | Geographic-এর চেয়ে প্রায় 10% কম |
| কখন বাছবেন | ডেটা এক Region-এ থাকতে হবে | ডেটা এক ভৌগোলিক এলাকায় থাকতে হবে | অবস্থান গুরুত্বপূর্ণ নয়, খরচ গুরুত্বপূর্ণ |

- Routing-এর জন্য বাড়তি খরচ নেই। আপনি যে Region **থেকে** call করেন, দাম তার ওপর নির্ভর করে।
- ডেটা encrypted হয়ে AWS network দিয়ে যায়, public internet দিয়ে নয়।
- প্রতিটি request কোথায় process হয়েছে, AWS CloudTrail তা আপনার source Region-এ লিখে রাখে।
- সব model সব উপায়ে পাওয়া যায় না। আগে model-টি দেখে নিন।
- এই inference profile-গুলো দিয়ে Provisioned Throughput কাজ করে না।

> **Data residency** মানে ডেটা নির্দিষ্ট জায়গায় থাকতে হবে। আইনে "শুধু Sydney-তে" লেখা থাকলে geographic profile যথেষ্ট নয়, কারণ Asia Pacific এলাকায় অন্য দেশও আছে।

## Exam traps and keywords

| প্রশ্নে যা দেখবেন | যা ভাববেন |
| --- | --- |
| "Unpredictable traffic, pay only for use" | On-demand |
| "Overnight", "not urgent", "thousands of documents" | Batch inference |
| "Steady, high volume, guaranteed throughput" | Provisioned Throughput |
| "Data must stay in the EU" | Geographic cross-Region inference |
| "Data must stay in one Region" | In-Region inference |
| "More capacity at the lowest cost, any location" | Global cross-Region inference |
| "Reduce the cost of a long, repeated prompt" | Prompt caching |
| "AWS is certified, so are we compliant?" | না: shared responsibility |

- **ফাঁদ: Provisioned Throughput সব সময় টাকা বাঁচায়।** এতে প্রতি ঘণ্টায় খরচ হয়। স্থির ও বেশি ব্যবহারে এটি মানায়।
- **ফাঁদ: batch দিয়ে chat assistant সস্তা হয়।** Job শেষ হওয়া পর্যন্ত user-কে অপেক্ষা করতে হতো।
- **ফাঁদ: cross-Region inference পুরো application-এর backup পরিকল্পনা।** এটি শুধু model-এর request পাঠায়। আপনার database ও code তবু এক Region-এই চলে।
- **ফাঁদ: খরচ মানে শুধু token।** Storage, search, log ও মানুষের সময়ও বিলের অংশ।

## Hands-on lab

এটি প্রায় 30 মিনিটের কাগজ-কলমের অনুশীলন। **সব দাম বানানো**, হিসাব সহজ করার জন্য। আসল অনুমানের জন্য Bedrock-এর pricing page দেখুন।

**ঘটনা।** একটি chat assistant-এ দিনে 1,000টি কথোপকথন হয়। একটি কথোপকথনে মোট 2,000 input token ও 500 output token লাগে। মাসে 30 দিন। Model-এর দাম প্রতি 10 লাখ input token-এ AU$1, আর প্রতি 10 লাখ output token-এ AU$4।

- [ ] এক মাসের input token ও output token হিসাব করুন।
- [ ] মাসিক খরচ ও একটি কথোপকথনের খরচ হিসাব করুন।
- [ ] প্রতিবার মূল অবস্থা থেকে শুরু করে শুধু একটি বিষয় বদলান:

| পরিবর্তন | কী বদলায় |
| --- | --- |
| A | উত্তর দ্বিগুণ লম্বা: 1,000 output token |
| B | প্রতিটি কথোপকথনে একটি লম্বা document থাকে: 6,000 input token |
| C | একটি ছোট model-এর দাম দশ ভাগের এক ভাগ |
| D | Global inference দুটি token-এর দামই 10% কমায় |
| E | Batch দুটি token-এর দামই 50% কমায় |
| F | Provisioned Throughput-এর খরচ ঘণ্টায় AU$20, সারা দিন, প্রতিদিন |

- [ ] প্রতিটি পরিবর্তনে company কী পায় আর কী ছাড়ে, তা লিখুন।
- [ ] এই হিসাবে বাদ পড়েছে এমন দুটি খরচের নাম লিখুন।
- [ ] আপনার ফল নমুনা উত্তরের সঙ্গে মিলিয়ে দেখুন।

**নমুনা উত্তর।** মাসে 30,000টি কথোপকথন। তাতে 6 কোটি input token (AU$60) ও 1.5 কোটি output token (AU$60)। মোট **মাসে AU$120**, অর্থাৎ প্রতি কথোপকথনে AU$0.004।

| পরিবর্তন | মাসিক খরচ | যা শেখায় |
| --- | ---: | --- |
| A | AU$180 | Output token প্রায়ই input token-এর চেয়ে দামি, তাই লম্বা উত্তরে খরচ জমে |
| B | AU$240 | Prompt-এ যা দেন, প্রতিবার তার দাম দিতে হয় |
| C | AU$12 | প্রায়ই model-এর পছন্দই সবচেয়ে বড় প্রভাব ফেলে। আগে মান পরীক্ষা করুন। |
| D | AU$108 | সামান্য সাশ্রয়, তবে শুধু যদি ডেটা যেকোনো জায়গায় process করা যায় |
| E | AU$60 | সস্তা, কিন্তু chat-এর user অপেক্ষা করতে পারেন না। রাতের report-এ মানাত। |
| F | AU$14,400 | এই traffic-এ মূল খরচের 120 গুণ। এর জন্য অনেক বেশি ও স্থির ব্যবহার দরকার। |

যেসব খরচ বাদ পড়েছে: web application, vector store, log, monitoring, আর যাঁরা উত্তর যাচাই করেন তাঁদের সময়।

## Flashcards

- On-demand-এ কীসের দাম দিতে হয়? :: প্রতিটি input ও output token-এর, বসে থাকলে খরচ নেই।
- Batch inference কখন মানায়? :: অপেক্ষা করতে পারে এমন অনেক prompt-এ, যেমন রাতের job।
- Provisioned Throughput-এর বিল কীভাবে হয়? :: ঘণ্টা হিসাবে, ব্যবহার হোক বা না হোক।
- Provisioned Throughput কোন traffic-এ মানায়? :: বেশি, স্থির ও অনুমানযোগ্য traffic-এ।
- বেশি দামে সবচেয়ে দ্রুত উত্তর দেয় কোন Bedrock tier? :: Priority।
- Request-এ বেশি সময় লাগলেও চললে কোন Bedrock tier দাম কমায়? :: Flex।
- Cross-Region inference কী? :: বেশি capacity দিতে Bedrock অন্য Region-এ request process করে।
- ডেটা EU-তে থাকতে হলে geographic নাকি global inference? :: Geographic।
- Global inference-এ কী লাভ? :: সবচেয়ে বেশি capacity, geographic inference-এর চেয়ে প্রায় 10% কম দামে।
- Bedrock কি আপনার prompt দিয়ে base model train করে? :: না।
- Compliant AWS service কি আপনার application-কে compliant করে? :: না। তার ওপর যা বানান, তার দায়িত্ব আপনার।
- Prompt caching কীভাবে টাকা বাঁচায়? :: Prompt-এর বারবার আসা অংশ প্রতিবার পুরোটা process করতে হয় না।

## Sources

- [Exam guide: Fundamentals of GenAI](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/ai-practitioner-01-domain2.html)
- [Amazon Bedrock pricing](https://aws.amazon.com/bedrock/pricing/)
- [Bedrock service tiers](https://docs.aws.amazon.com/bedrock/latest/userguide/service-tiers-inference.html)
- [Batch inference](https://docs.aws.amazon.com/bedrock/latest/userguide/batch-inference.html)
- [Provisioned Throughput](https://docs.aws.amazon.com/bedrock/latest/userguide/prov-throughput.html)
- [Custom models on demand](https://docs.aws.amazon.com/bedrock/latest/userguide/deploy-custom-model-on-demand.html)
- [Cross-Region inference](https://docs.aws.amazon.com/bedrock/latest/userguide/cross-region-inference.html)
- [Global cross-Region inference](https://docs.aws.amazon.com/bedrock/latest/userguide/global-cross-region-inference.html)
- [Prompt caching](https://docs.aws.amazon.com/bedrock/latest/userguide/prompt-caching.html)
- [Bedrock data protection](https://docs.aws.amazon.com/bedrock/latest/userguide/data-protection.html)
- [Bedrock FAQs](https://aws.amazon.com/bedrock/faqs/)
- [Shared responsibility model](https://aws.amazon.com/compliance/shared-responsibility-model/)

## Question 1

**Domain:** Fundamentals of GenAI
**Topic:** Provisioned Throughput

Amazon Bedrock-এ একটি ব্যাংকের assistant দিনরাত প্রতি ঘণ্টায় প্রায় একই রকম বেশি request পায়। ব্যাংকের এমন একটি নির্দিষ্ট মাত্রার throughput দরকার, যা তার জন্যই রাখা থাকবে, আর সে ছয় মাসের commitment দিতে পারে। Model-টি নিচের সব option support করে।

কোন option এই প্রয়োজন মেটায়?

- A. Standard tier-এ on-demand inference
- B. Provisioned Throughput
- C. Flex tier-এ on-demand inference
- D. Batch inference

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Provisioned Throughput ঘণ্টা হিসাবে দামে নির্দিষ্ট মাত্রার throughput দেয়, যা বেশি ও স্থির ব্যবহারে মানায়। Standard tier-এ on-demand capacity সবার সঙ্গে ভাগ করা, আর তাতে quota আছে। Flex tier-এ দাম কমে, কিন্তু request-এ বেশি সময় লাগতে পারে। Batch-এর ফল পরে আসে, তাই অপেক্ষায় থাকা user-কে উত্তর দিতে assistant এটি ব্যবহার করতে পারে না।

</details>

## Question 2

**Domain:** Fundamentals of GenAI
**Topic:** Cross-Region inference

জার্মানির একটি company Amazon Bedrock ব্যবহার করে। তার গ্রাহকের ডেটা EU-র যেকোনো দেশে process করা যায়, কিন্তু EU-র বাইরে যেতে পারবে না। ব্যস্ত সময়ে Region-এর সীমা পূর্ণ হয়ে যাওয়ায় request ফিরিয়ে দেওয়া হয়।

কোন সমাধান capacity বাড়ায় এবং শর্তটি পূরণ করে?

- A. Global cross-Region inference
- B. আরও লম্বা prompt-সহ in-Region inference
- C. United States-এর একটি Region-এ batch inference
- D. EU profile-সহ geographic cross-Region inference

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** EU profile request-গুলো কয়েকটি Region-এ ছড়িয়ে দেয়, আর process করা ওই ভৌগোলিক এলাকার মধ্যেই থাকে। Global inference বিশ্বের যেকোনো জায়গায় request process করতে পারে। লম্বা prompt quota-র আরও বেশি খরচ করে সমস্যা বাড়ায়। United States-এর Region অবস্থানের নিয়ম ভাঙে।

</details>

## Question 3

**Domain:** Fundamentals of GenAI
**Topic:** Pricing models

একটি start-up একটি base model দিয়ে Amazon Bedrock-এ chat assistant চালু করে। Traffic কম ও অনিশ্চিত, আর রাতে প্রায়ই কোনো user থাকেন না। কেউ ব্যবহার না করলে start-up দাম দিতে চায় না।

Start-up-এর কোন pricing option বাছা উচিত?

- A. On-demand, token-based pricing
- B. Commitment ছাড়া Provisioned Throughput
- C. এক মাসের commitment-সহ Provisioned Throughput
- D. তিন মাসের জন্য Reserved tier

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** On-demand-এ শুধু ব্যবহার করা token-এর দাম লাগে, তাই নীরব রাতে কোনো খরচ নেই। Commitment ছাড়াও Provisioned Throughput-এর বিল হয় ঘণ্টা হিসাবে। Reserved tier-এ পুরো সময়ের capacity-র নির্দিষ্ট দাম লাগে, ব্যবহার হোক বা না হোক।

</details>

## Question 4

**Domain:** Fundamentals of GenAI
**Topic:** Shared responsibility

একটি clinic Amazon Bedrock-এ একটি assistant বানানোর পরিকল্পনা করছে। একজন manager বলেন: "Service-টির জন্য AWS-এর compliance certificate আছে, তাই আমাদের assistant-ও compliant।"

কোন উত্তরটি সঠিক?

- A. ঠিক, কারণ AI application-এর সব দায়িত্ব AWS নিয়ে নেয়
- B. ঠিক, যদি clinic Amazon-এর তৈরি model ব্যবহার করে
- C. ভুল, কারণ নিজের ডেটা, access ও ব্যবহারের দায়িত্ব এখনো clinic-এর
- D. ভুল, কারণ স্বাস্থ্যের ডেটার জন্য AWS service ব্যবহার করা যায় না

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Compliance-এর দায়িত্ব ভাগ করা: infrastructure-এর দায়িত্ব AWS-এর, আর যা বানানো হয় ও ডেটা যেভাবে ব্যবহার হয় তার দায়িত্ব গ্রাহকের। Model যে company-রই হোক, AWS গ্রাহকের দায়িত্ব নিয়ে নেয় না। Bedrock HIPAA eligible, তাই স্বাস্থ্যের ডেটা সাধারণভাবে নিষিদ্ধ নয়, কিন্তু clinic-কে service-টি সঠিকভাবে সাজাতে ও ব্যবহার করতে হবে।

</details>

## Question 5

**Domain:** Fundamentals of GenAI
**Topic:** Cost trade-offs

একটি company তার Amazon Bedrock assistant-এর জন্য token হিসাবে দাম দেয়। প্রতিটি request-এ একই 5,000 token-এর product manual থাকে, আর model লম্বা উত্তর লেখে। User-রা ধীর উত্তর নিয়ে অভিযোগ করেন, আর বিলও বেশি।

কোন দুটি (TWO) পরিবর্তন খরচ ও অপেক্ষার সময় দুটিই কমায়? (Select TWO.)

- A. প্রতিটি request-এ দ্বিতীয় একটি product manual যোগ করা
- B. বারবার আসা manual-টির জন্য prompt caching ব্যবহার করা
- C. সব request Priority tier-এ নেওয়া
- D. ছোট উত্তর চাওয়া ও output-এর দৈর্ঘ্য সীমিত করা
- E. সবচেয়ে বড় model-এ যাওয়া

<details>
<summary>Answer</summary>

**Answer:** B, D

**Explanation:** Caching থাকলে বারবার আসা manual প্রতিবার পুরোটা process করতে হয় না, আর ছোট উত্তরে output token কম লাগে ও তাড়াতাড়ি শেষ হয়। দ্বিতীয় manual প্রতিটি request-এ input token বাড়ায়। Priority tier দ্রুত, কিন্তু খরচ বেশি। সবচেয়ে বড় model-এ সাধারণত খরচ বেশি, উত্তরও ধীর।

</details>
