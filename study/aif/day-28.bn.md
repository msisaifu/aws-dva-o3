# দিন 28: Governance ও compliance

**Domain:** Security, Compliance, and Governance for AI Solutions (14%)

Security জিজ্ঞেস করে, "এটি কি সুরক্ষিত?" Governance জিজ্ঞেস করে, "কে এই সিদ্ধান্ত নিয়েছে, কোন নিয়মে, আর আমরা কি তা প্রমাণ করতে পারি?" Exam এখানে দুটি জিনিস যাচাই করে: কোন AWS service কোন প্রমাণ দেয়, আর কোন process AI-কে নিয়ন্ত্রণে রাখে।

## Objectives

- [ ] ছয়টি AWS service-কে তাদের নিজ নিজ প্রশ্নের সঙ্গে মেলানো
- [ ] ডেটার lifecycle, logging, residency, monitoring, observation ও retention ব্যাখ্যা করা
- [ ] Generative AI Security Scoping Matrix-এ একটি application-এর জায়গা বের করা
- [ ] একটি সহজ governance process বর্ণনা করা: policy, review, transparency ও training

## Core concepts

### Governance ও compliance

- **Governance** হলো একটি প্রতিষ্ঠান কীভাবে সিদ্ধান্ত নেয় ও তা কার্যকর করে: নিয়ম, ভূমিকা, review ও নথি।
- **Compliance** মানে আপনি একটি আইন, standard বা চুক্তি মেনে চলেন, আর তার প্রমাণ দেখাতে পারেন।

AWS নিজের infrastructure-এর compliance-এর জন্য দায়ী, আর তা নিয়ে report প্রকাশ করে। তার ওপর আপনি যা বানান, তার দায় আপনার। AWS-এর সনদ **আপনার application-কে compliant বানায় না**।

### কোন service কোন প্রশ্নের উত্তর দেয়?

এই বিষয়ের অনেক নম্বর এই table থেকেই আসে। শুধু নাম নয়, প্রশ্নটি শিখুন।

| Service | যে প্রশ্নের উত্তর দেয় | উদাহরণ |
| --- | --- | --- |
| **AWS CloudTrail** | **কে** কী করেছে, আর কখন? | কোন role guardrail-টি মুছেছে? |
| **AWS Config** | একটি resource **কীভাবে** সাজানো, আগে কেমন ছিল, আর আমাদের নিয়ম মানে কি? | কোন bucket আমাদের নিয়মমতো encrypt করা নেই? |
| **Amazon Inspector** | আমাদের software-এ কি জানা **vulnerability** আছে, বা তা কি ভুলে network-এ খোলা? | Assistant-এর container image-এ কি দুর্বল library আছে? |
| **AWS Artifact** | **AWS-এর compliance report** ও AWS-এর সঙ্গে আমাদের চুক্তি কোথায়? | একজন auditor SOC report চান |
| **AWS Trusted Advisor** | এই account-এর জন্য AWS কী **সুপারিশ** করে? | সাশ্রয়, নিরাপত্তার ফাঁক, service limit |
| **AWS Well-Architected Tool** | আমাদের **workload-এর design** best practice-এর তুলনায় কেমন? | চালুর আগে প্রশ্ন দিয়ে একটি review |

সন্দেহ হলে এই তথ্যগুলো কাজে লাগে:

- **CloudTrail** কোনো setup ছাড়াই event history-তে 90 দিনের management event রাখে। বেশি দিনের জন্য এমন একটি trail বানান যা Amazon S3-তে লেখে। এটি API call লিখে রাখে, কিন্তু prompt-এর লেখা নয়।
- **AWS Config** resource-কে **rule**-এর সঙ্গে মেলায়, আর তাদের configuration history রাখে।
- **Inspector** Amazon EC2 instance, container image ও AWS Lambda function scan করে, আর তা একটানা করে।
- **Artifact** বিনামূল্যে। এতে থাকে **AWS** নিয়ে নথি, আপনার application নিয়ে নয়।
- **Trusted Advisor** cost, performance, security, fault tolerance, service limit ও operational excellence দেখে। সব check পেতে নির্দিষ্ট স্তরের paid support plan লাগে। Basic plan-এ কেবল কিছু আছে।
- **Well-Architected Tool** **আপনাকে** প্রশ্ন করে, আর **lens** নামের best practice-এর সেট প্রয়োগ করে। এমন workload-এর জন্য AWS একটি Generative AI Lens লিখেছে।

> পুরোনো course-এ audit-এর প্রমাণ সংগ্রহের জন্য **AWS Audit Manager**-এর নাম আছে। এটি **নতুন customer-দের জন্য বন্ধ**, আর বর্তমান exam guide-এ এর নাম নেই।

### Data governance

Exam guide ছয়টি শব্দ উল্লেখ করে। একজন customer-এর একটি chat দিয়ে সেগুলো অনুসরণ করুন:

| শব্দ | মানে | Chat-এর উদাহরণে |
| --- | --- | --- |
| **Lifecycle** | ডেটার ধাপ: তৈরি, ব্যবহার, জমা, archive, মুছে ফেলা | Chat জমা হয়, archive হয়, তারপর মুছে যায় |
| **Logging** | কী ঘটেছে তার নথি | কে model call করেছে, আর কখন |
| **Residency** | কোন দেশ বা Region-এ ডেটা জমা ও process হয় | Chat অস্ট্রেলিয়াতেই থাকতে হবে |
| **Monitoring** | আগে থেকে ঠিক করা পরিমাপ ও alarm | অনেক উত্তর block হলে একটি alarm |
| **Observation** | কিছু কেন ঘটছে বুঝতে system-এর ভেতরে তাকানো | একটি অদ্ভুত উত্তরের উৎস পর্যন্ত খুঁজে যাওয়া |
| **Retention** | কত দিন ডেটা রাখবেন, কমপক্ষে বা সর্বোচ্চ | 90 দিন পরে chat মুছে ফেলা |

- **Residency:** ভেবেচিন্তে Region বেছে নিন। **Cross-Region inference** হলে Amazon Bedrock অন্য Region-এ request process করতে পারে। ডেটা এক জায়গায় থাকবে এমন কথা দেওয়ার আগে এটি দেখে নিন।
- **Retention:** S3 Lifecycle rule পুরোনো object সস্তা storage-এ সরাতে পারে, বা মুছতে পারে। S3 Object Lock উল্টো কাজ করে: নির্দিষ্ট সময় পর্যন্ত মুছতে দেয় না।
- **Logging:** Amazon Bedrock-এর model invocation logging পুরো prompt ও উত্তর জমা রাখতে পারে। এটি **default-এ বন্ধ**। চালু করলে log-এরও access-এর নিয়ম ও retention-এর সময় লাগে।

সবকিছু চিরকাল রেখে দেওয়া নিরাপদ governance নয়। যে ব্যক্তিগত ডেটা আর দরকার নেই, তা শুধুই ঝুঁকি।

### Generative AI Security Scoping Matrix

AWS-এর এই framework generative AI-এর ব্যবহারকে পাঁচটি **scope**-এ ভাগ করে। Model ও তার ডেটার যত বেশি আপনার নিজের, তত বেশি আপনাকে নিজে সুরক্ষিত করতে হবে।

| Scope | আপনি যা করেন | উদাহরণ |
| --- | --- | --- |
| **1. Consumer app** | একটি public AI service ব্যবহার করেন | একজন কর্মী idea-র জন্য public chat site ব্যবহার করেন |
| **2. Enterprise app** | চুক্তির অধীনে এমন ব্যবসায়িক পণ্য ব্যবহার করেন যার ভেতরে AI feature আছে | একটি scheduling পণ্য meeting-এর agenda-র খসড়া করে |
| **3. Pre-trained model** | আগে থেকে থাকা model না বদলে তার ওপর নিজের application বানান | RAG-সহ Amazon Bedrock-এ একটি support assistant |
| **4. Fine-tuned model** | নিজের ডেটা দিয়ে আগে থেকে থাকা model উন্নত করেন | আপনার চিকিৎসা report দিয়ে tune করা model |
| **5. Self-trained model** | একদম শুরু থেকে model train করেন | একটি media কোম্পানি নিজের video model train করে |

```flow
Application-টি কি আপনি নিজে **বানান**?
**না, public service:** scope 1 | **না, চুক্তিসহ ব্যবসায়িক পণ্য:** scope 2 | **হ্যাঁ:** পরের প্রশ্নে যান
কোন **model** ব্যবহার করেন?
**আগে থেকে থাকা, না বদলে:** scope 3 | **আগে থেকে থাকা, নিজের ডেটায় tune করা:** scope 4 | **শুরু থেকে নিজের:** scope 5
```

RAG **model বদলায় না**, তাই RAG-সহ application scope 3-তেই থাকে।

প্রতিটি scope-এর জন্য matrix পাঁচটি দিক দেখে: **governance and compliance**, **legal and privacy**, **risk management**, **controls** ও **resilience**।

- **Scope 1 ও 2:** terms of service ও চুক্তি পড়ুন। কর্মীরা কোন ডেটা দিতে পারবেন তা ঠিক করুন।
- **Scope 3 থেকে 5:** access, ডেটার সুরক্ষা ও prompt injection-এর প্রতিরক্ষাও আপনি design করেন।
- **Scope 4 ও 5:** যে ডেটা দিয়ে model train হয়েছে, তা model থেকে সহজে মুছে ফেলা যায় না। ব্যক্তিগত ডেটা বাইরে রাখুন, অথবা request-এর সময় RAG দিয়ে যোগ করুন।

### Governance process

Tool প্রমাণ দেয়। মানুষের দরকার একটি process:

| অংশ | যা ঠিক করে | উদাহরণ |
| --- | --- | --- |
| **Policies** | কী করা যাবে, আর কে সিদ্ধান্ত নেয় | "Public AI tool-এ customer-এর ডেটা নয়" |
| **Review cadence** | কত দিন পরপর আবার দেখবেন | কম ঝুঁকি বছরে একবার, বেশি ঝুঁকি প্রতি তিন মাসে |
| **Review strategy** | কীভাবে review করবেন, আর কে করবেন | একটি technical test, একটি আইনি যাচাই ও নমুনার human audit |
| **Transparency standards** | User ও auditor-কে কী জানাবেন | তাঁরা AI-এর সঙ্গে কথা বলছেন এমন একটি নোটিশ, আর একটি model card |
| **Team training** | প্রতিটি ভূমিকার কী জানা দরকার | সব কর্মী: নিরাপদ ব্যবহার। Developer: prompt injection |

কিছু বদলালেও review করুন: নতুন model version, নতুন ডেটার উৎস, নতুন আইন বা কোনো দুর্ঘটনা।

## Exam traps and keywords

| প্রশ্নে যা দেখবেন | যা ভাববেন |
| --- | --- |
| "Which user made the API call" | AWS CloudTrail |
| "Configuration history" বা "resources follow our rules" | AWS Config |
| "ISO, PCI or SOC report of AWS" | AWS Artifact |
| "Known software vulnerabilities" | Amazon Inspector |
| "Recommendations for cost, limits and security" | AWS Trusted Advisor |
| "Review the design against best practices" | AWS Well-Architected Tool |
| "Data must stay in the country" | Data residency |
| "Delete after a set time" | Retention, S3 Lifecycle |
| "Which security duties for this kind of AI use" | Generative AI Security Scoping Matrix |

- **ফাঁদ: CloudTrail নাকি Config।** CloudTrail **কাজ** লিখে রাখে। Config **অবস্থা** লিখে রাখে।
- **ফাঁদ: Inspector নাকি Macie।** Inspector দুর্বল **software** খোঁজে। Macie S3-তে স্পর্শকাতর **ডেটা** খোঁজে।
- **ফাঁদ: Artifact আমাদের compliance দেখায়।** এটি AWS-এর compliance দেখায়। নিজের অংশের নথি আপনি রাখেন।
- **ফাঁদ: RAG মানে fine-tuning।** RAG prompt-এ লেখা যোগ করে। এটি scope 3-তেই থাকে।
- **ফাঁদ: governance একবারই হয়, চালুর আগে।** Review বারবার হয়, কারণ model, ডেটা ও আইন বদলায়।

## Hands-on lab

প্রায় 25 মিনিটের একটি কাগজের অনুশীলন। আগে নমুনা উত্তর ঢেকে রাখুন।

- [ ] নিচের প্রতিটি application-এর scope লিখুন, আর দুটি জিনিস যা সুরক্ষিত বা পরিষ্কার করতে হবে।
- [ ] নমুনা উত্তরের সঙ্গে মেলান।
- [ ] সবচেয়ে ঝুঁকির application-টির জন্য governance-এর চারটি লাইন লিখুন: একটি policy, একটি review cadence, user-দের কী বলবেন, আর কার কোন training লাগবে।

পাঁচটি application:

1. Marketing team একটি বিনামূল্যের public chat site দিয়ে slogan লেখে।
2. একজন supplier-এর HR system-এ এখন একটি button আছে, যা চাকরির আবেদনের সারাংশ করে।
3. একটি দোকান Amazon Bedrock-এ এমন assistant বানায়, যা তাদের return policy থেকে উত্তর দেয়।
4. একটি clinic নিজের report দিয়ে একটি model fine-tune করে, যাতে সারাংশ তাদের লেখার ধরনের সঙ্গে মেলে।
5. একটি গবেষণা কোম্পানি নিজের মালিকানার ডেটা দিয়ে শুরু থেকে একটি language model train করে।

নমুনা উত্তর:

| Application | Scope | যা সুরক্ষিত বা পরিষ্কার করতে হবে |
| --- | --- | --- |
| Public site-এ slogan | 1 | শুধু প্রকাশ্য তথ্য। শর্ত পড়ুন: আমরা যা লিখি, provider কি তা ব্যবহার করতে পারে? |
| Supplier-এর HR system | 2 | চুক্তি কি supplier-কে আমাদের ডেটা দিয়ে train করতে নিষেধ করে? Button-টি কে ব্যবহার করতে পারে? |
| দোকানের assistant | 3 | প্রতিটি user কোন document দেখতে পারে। Prompt injection-এর বিরুদ্ধে একটি guardrail |
| Clinic-এর model | 4 | Training-এর আগে ব্যক্তিগত ডেটা সরান। Tune করা model কে ব্যবহার করতে পারে তা সীমিত করুন |
| নিজের language model | 5 | সব training data-র উৎস ও অধিকার। ব্যবহারের শর্ত কোম্পানি নিজেই লেখে |

Clinic-এর জন্য একটি সম্ভাব্য governance নোট: "ব্যবহারের আগে ডাক্তাররা প্রতিটি সারাংশ যাচাই করেন। আমরা প্রতি তিন মাসে ও প্রতিটি নতুন version-এর পরে model review করি। রোগীদের জানানো হয় যে লেখায় AI সাহায্য করে। সব ডাক্তার সাধারণ ভুলগুলো নিয়ে training পান।"

## Flashcards

- কে কী করেছে, আর কখন? :: AWS CloudTrail।
- গত মাসে এই resource কীভাবে সাজানো ছিল, আর তা কি আমাদের নিয়ম মানে? :: AWS Config।
- AWS-এর SOC ও ISO report কোথা থেকে download করবেন? :: AWS Artifact।
- জানা software vulnerability কোন service scan করে? :: Amazon Inspector।
- কোন service সাশ্রয়ের সুপারিশ করে ও service limit দেখায়? :: AWS Trusted Advisor।
- কোন tool workload-এর design-কে best practice-এর সঙ্গে মেলায়? :: AWS Well-Architected Tool।
- Data residency কী? :: যে দেশ বা Region-এ ডেটা জমা ও process হয়।
- Data retention কী? :: মুছে ফেলার আগে ডেটা কত দিন রাখা হয়।
- Generative AI Security Scoping Matrix-এর পাঁচটি scope বলুন। :: Consumer app, enterprise app, pre-trained model, fine-tuned model, self-trained model।
- না বদলানো model-এর ওপর RAG application কোন scope-এ পড়ে? :: Scope 3।
- Matrix-এর পাঁচটি দিক বলুন। :: Governance and compliance, legal and privacy, risk management, controls, resilience।
- Review cadence কী? :: একটি model বা policy কত দিন পরপর review হয়।

## Sources

- [Exam guide: domain 5](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/ai-practitioner-01-domain5.html)
- [AWS CloudTrail](https://docs.aws.amazon.com/awscloudtrail/latest/userguide/cloudtrail-user-guide.html)
- [Bedrock API calls in CloudTrail](https://docs.aws.amazon.com/bedrock/latest/userguide/logging-using-cloudtrail.html)
- [AWS Config](https://docs.aws.amazon.com/config/latest/developerguide/WhatIsConfig.html)
- [Amazon Inspector](https://docs.aws.amazon.com/inspector/latest/user/what-is-inspector.html)
- [AWS Artifact](https://docs.aws.amazon.com/artifact/latest/ug/what-is-aws-artifact.html)
- [AWS Trusted Advisor](https://docs.aws.amazon.com/awssupport/latest/user/trusted-advisor.html)
- [Lenses in the AWS Well-Architected Tool](https://docs.aws.amazon.com/wellarchitected/latest/userguide/lenses.html)
- [Generative AI Lens](https://docs.aws.amazon.com/wellarchitected/latest/generative-ai-lens/generative-ai-lens.html)
- [AWS Audit Manager](https://docs.aws.amazon.com/audit-manager/latest/userguide/what-is.html)
- [Generative AI Security Scoping Matrix](https://aws.amazon.com/ai/generative-ai/security/scoping-matrix/)
- [Cross-Region inference](https://docs.aws.amazon.com/bedrock/latest/userguide/cross-region-inference.html)
- [Model invocation logging](https://docs.aws.amazon.com/bedrock/latest/userguide/model-invocation-logging.html)
- [S3 Lifecycle](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lifecycle-mgmt.html)
- [S3 Object Lock](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lock.html)

## Question 1

**Domain:** Security, Compliance, and Governance for AI Solutions
**Topic:** Compliance reports

একটি কোম্পানি AWS-এ একটি AI application চালায়। একজন বাইরের auditor AWS infrastructure-এর বর্তমান SOC report চান।

এই report পেতে কোম্পানির কোন AWS service ব্যবহার করা উচিত?

- A. AWS CloudTrail
- B. AWS Artifact
- C. AWS Config
- D. AWS Trusted Advisor

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** AWS Artifact থেকে AWS-এর security ও compliance নথি download করা যায়, SOC report-ও। CloudTrail কোম্পানির নিজের account-এর কাজ লিখে রাখে। AWS Config লিখে রাখে কোম্পানির resource কীভাবে সাজানো। Trusted Advisor account-এর জন্য সুপারিশ দেয়, auditor-দের report নয়।

</details>

## Question 2

**Domain:** Security, Compliance, and Governance for AI Solutions
**Topic:** Audit trail

গত সপ্তাহে Amazon Bedrock-এর একটি guardrail মুছে ফেলা হয়েছে। Security team জানতে চায় কোন IAM role মুছে ফেলার request পাঠিয়েছে, আর কখন।

কোন AWS service এই তথ্য দেয়?

- A. Amazon Inspector
- B. AWS Artifact
- C. Amazon Macie
- D. AWS CloudTrail

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** CloudTrail API call লিখে রাখে, সঙ্গে কোন পরিচয় তা করেছে ও কখন। Inspector software-এ vulnerability খোঁজে। Artifact-এ থাকে AWS-এর compliance নিয়ে নথি। Macie Amazon S3-তে স্পর্শকাতর ডেটা খুঁজে বের করে।

</details>

## Question 3

**Domain:** Security, Compliance, and Governance for AI Solutions
**Topic:** Generative AI Security Scoping Matrix

একটি আইন প্রতিষ্ঠান নিজের research assistant বানায়। এটি Amazon Bedrock-এ আগে থেকে থাকা একটি foundation model call করে, আর RAG দিয়ে প্রতিষ্ঠানের document থেকে অংশ যোগ করে। Model নিজে বদলানো হয় না।

Generative AI Security Scoping Matrix-এর কোন scope এই application-এর সঙ্গে মেলে?

- A. Scope 3: pre-trained model
- B. Scope 2: enterprise application
- C. Scope 4: fine-tuned model
- D. Scope 5: self-trained model

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** প্রতিষ্ঠানটি application নিজে বানায়, আর আগে থেকে থাকা model না বদলে ব্যবহার করে। Enterprise application হলে তা হতো supplier-এর তৈরি পণ্য। Fine-tuning একটি বদলানো model তৈরি করত, কিন্তু RAG শুধু prompt-এ লেখা যোগ করে। প্রতিষ্ঠানটি শুরু থেকে কোনো model train করে না।

</details>

## Question 4

**Domain:** Security, Compliance, and Governance for AI Solutions
**Topic:** Residency and retention

একটি অস্ট্রেলীয় কোম্পানি Amazon Bedrock-এ একটি model call করে, আর prompt-গুলো Amazon S3-তে রাখে। নতুন policy বলে, request শুধু Sydney Region-এ process হতে হবে, আর জমা রাখা prompt 90 দিন পরে মুছতে হবে।

কোন দুটি কাজ এই policy মানতে সাহায্য করে? (Select TWO.)

- A. Model-টির জন্য একটি global inference profile ব্যবহার করা
- B. সাত বছরের জন্য S3 Object Lock চালু করা
- C. এমন S3 Lifecycle rule যোগ করা, যা 90 দিন পরে prompt মুছে দেয়
- D. AWS Artifact-এ একটি নতুন চুক্তি গ্রহণ করা
- E. Cross-Region inference ছাড়া Sydney-তে model call করা

<details>
<summary>Answer</summary>

**Answer:** C, E

**Explanation:** Lifecycle rule সময়মতো prompt মুছে দেয়, আর cross-Region inference ছাড়া call বেছে নেওয়া Region-এই process হয়। Global inference profile সারা বিশ্বের Region-এ request process করতে পারে। সাত বছরের Object Lock মুছে ফেলাই আটকে দিত। Artifact-এর চুক্তি বদলায় না ডেটা কোথায় process হয় বা কত দিন রাখা হয়।

</details>

## Question 5

**Domain:** Security, Compliance, and Governance for AI Solutions
**Topic:** Vulnerability management

একটি team তার AI application container-এ চালায়। তারা এমন AWS service চায়, যা container image একটানা scan করে জানা software vulnerability খোঁজে।

কোন service এই চাহিদা মেটায়?

- A. Amazon Macie
- B. AWS Config
- C. Amazon Inspector
- D. AWS Well-Architected Tool

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Amazon Inspector container image, EC2 instance ও Lambda function একটানা scan করে software vulnerability খোঁজে। Macie Amazon S3-তে স্পর্শকাতর ডেটা খোঁজে। AWS Config resource-এর setting-কে rule-এর সঙ্গে মেলায়, কিন্তু image-এর ভেতরে দুর্বল library খোঁজে না। Well-Architected Tool প্রশ্ন দিয়ে design-এর review করায়।

</details>
