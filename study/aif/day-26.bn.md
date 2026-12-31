# দিন 26: AWS-এ AI system-এর নিরাপত্তা

**Domain:** Security, Compliance, and Governance for AI Solutions (14%)

AI application-ও একটি application। এর নিরাপত্তার বেশির ভাগ আসে সেই একই AWS service থেকে, যা বাকি সবকিছু রক্ষা করে: IAM, encryption, private network ও log। Agent একটি নতুন প্রশ্ন যোগ করে, কারণ এখন software একজন মানুষের হয়ে কাজ করে। আজ শিখবেন কোন service নিরাপত্তার কোন প্রয়োজন মেটায়।

## Objectives

- [ ] AWS ও customer-এর মধ্যে নিরাপত্তার কাজ ভাগ করা
- [ ] IAM, AWS KMS, Amazon Macie, AWS PrivateLink ও AWS Secrets Manager-এর মধ্যে বাছাই করা
- [ ] Agent-এর জন্য AgentCore Identity ও Policy in AgentCore কী করে, ব্যাখ্যা করা
- [ ] Guardrail কী রক্ষা করে আর কী করে না, বলা
- [ ] AI interaction-এর জন্য সঠিক log বাছাই করা

## Core concepts

### কার দায়িত্ব কোনটি?

**Shared responsibility model** AI-এর ক্ষেত্রেও খাটে। Cloud-এর নিরাপত্তা (security **of** the cloud) AWS-এর দায়িত্ব, আর cloud-এর ভেতরের নিরাপত্তা (security **in** the cloud) আপনার।

| AWS | আপনি |
| --- | --- |
| Data centre, hardware ও network | কে একটি model, ডেটা বা tool ব্যবহার করতে পারবে |
| Managed service চালানো ও রক্ষা করা | কোন ডেটা পাঠাবেন, আর তা ব্যবহারের অধিকার আছে কি না |
| আপনার Bedrock prompt model provider-দের থেকে দূরে রাখা | Prompt, guardrail ও উত্তর কীভাবে ব্যবহার করবেন |
| Encryption, log ও private connection-এর সুবিধা দেওয়া | নিজের প্রয়োজনমতো এগুলো সেট করা |

Service যত বেশি সামলায়, আপনার কাজ তত কম। Amazon Bedrock-এ server ও model AWS চালায়। নিজে Amazon EC2-তে model host করলে operating system patch করা ও model রক্ষা করাও আপনার কাজ। কিন্তু **আপনার ডেটা ও access-এর নিয়ম সব সময় আপনার**।

Amazon Bedrock আপনার prompt ও উত্তর দিয়ে base model উন্নত করে না, model provider-দের সঙ্গে share-ও করে না। তবে কিছু model-এর ক্ষেত্রে অপব্যবহার ধরতে AWS-কে সীমিত সময় content রাখতে হয়। Data retention setting দিয়ে আপনি এটি নিয়ন্ত্রণ করেন।

### প্রতিটি প্রয়োজনের জন্য একটি service

| প্রয়োজন | Service | দৈনন্দিন উপমা |
| --- | --- | --- |
| কে কী করতে পারবে, ঠিক করা | **IAM** | একটি key card, যা শুধু কিছু দরজা খোলে |
| ডেটা encrypt করার key সামলানো | **AWS KMS** | চাবি রাখার সিন্দুক |
| Amazon S3-তে ব্যক্তিগত ডেটা খোঁজা | **Amazon Macie** | একজন পরিদর্শক, যিনি archive ঘেঁটে দেখেন |
| Internet ছাড়া private-ভাবে যুক্ত হওয়া | **AWS PrivateLink** | ভবনে যাওয়ার নিজস্ব সুড়ঙ্গ |
| Password ও API key রাখা ও rotate করা | **AWS Secrets Manager** | তালা দেওয়া drawer, যার তালা বদলায় |
| Prompt ও উত্তর যাচাই করা | **Amazon Bedrock Guardrails** | একজন মানুষ, যিনি কী বলা হচ্ছে তা যাচাই করেন |

**IAM: user, role ও policy।** **Policy**-তে permission-এর তালিকা থাকে। **Role** হলো এমন একটি পরিচয়, যা application বা মানুষ সীমিত সময়ের জন্য ব্যবহার করে, কোনো স্থায়ী password ছাড়া। AI application-কে **least privilege** মেনে নিজের role দিন: শুধু যে model ও ডেটা তার দরকার। যেমন, সারাংশ তৈরির একটি tool একটি model call করতে ও একটি S3 folder পড়তে পারবে, আর কিছু নয়।

**Encryption at rest ও in transit।** **At rest** মানে জমা রাখা ডেটা, যেমন training file, document ও log। **In transit** মানে network দিয়ে চলা ডেটা, যা TLS দিয়ে সুরক্ষিত। Amazon Bedrock দুই ক্ষেত্রেই ডেটা encrypt করে। AWS KMS-এ নিজের key থাকলে কে key ব্যবহার করতে পারবে তা-ও আপনি নিয়ন্ত্রণ করেন, আর এর ব্যবহার log-এ দেখতে পান।

**Amazon Macie** **S3**-তে স্পর্শকাতর ডেটা খোঁজে। Model train করার বা knowledge base ভরার আগে এটি ব্যবহার করুন, যাতে customer-এর ডেটা ঢুকে না পড়ে। Macie চলমান chat যাচাই করে না।

**Infrastructure protection।** PrivateLink থাকলে আপনার private network-এর (VPC) application কোনো internet gateway বা public IP address ছাড়াই Amazon Bedrock-এ পৌঁছায়।

**AWS Secrets Manager** credential-কে code ও prompt-এর বাইরে রাখে, যেমন বাইরের একটি database-এর password। AWS service-এ access-এর জন্য বরং role ব্যবহার করুন।

### Agent: identity ও policy

Chatbot উত্তর দেয়। **Agent** কাজ করে: calendar পড়ে, ticket খোলে, invoice-এর টাকা দেয়। তাই আরও দুটি প্রশ্ন আসে। প্রতিটির জন্য Amazon Bedrock AgentCore-এ একটি feature আছে।

- **Amazon Bedrock AgentCore Identity** উত্তর দেয়: **"এই agent কে, আর কার হয়ে কাজ করছে?"** এটি agent-কে নিজের identity দেয়, আর AWS ও বাইরের service-এর জন্য তার যে token ও API key লাগে, তা রাখে। User-এর password না জেনেও agent তাঁর হয়ে কাজ করতে পারে।
- **Policy in AgentCore** উত্তর দেয়: **"এখন কি এটি এই tool call করতে পারে?"** AgentCore Gateway দিয়ে যাওয়া প্রতিটি tool call এটি আপনার নিয়মের সঙ্গে মেলায়, tool চলার **আগে**। নিয়মগুলো agent-এর code-এর বাইরে থাকে, তাই চালাক কোনো prompt এগুলো এড়াতে পারে না। আপনি সাধারণ ইংরেজিতে নিয়ম লিখতে পারেন, যা Cedar নামের policy language-এ রূপ নেয়।

একটি নিয়মের উদাহরণ: "Agent শুধু AU$100 পর্যন্ত refund দিতে পারবে।"

```flow
একজন user sign in করে agent-এর কাছে refund চান
**AgentCore Identity**: কোন agent, কোন user-এর হয়ে?
Agent refund tool ব্যবহারের সিদ্ধান্ত নেয়
**Policy in AgentCore**: এই call কি অনুমোদিত?
অনুমোদিত: tool চলে | নিষিদ্ধ: tool চলে না
সিদ্ধান্তটি log-এ লেখা হয়
```

**Amazon Bedrock Guardrails**-এর কাজ আলাদা। এটি **content** যাচাই করে: ক্ষতিকর লেখা, নিষিদ্ধ বিষয় ও ব্যক্তিগত ডেটা। Policy যাচাই করে **কাজ (action)**। IAM যাচাই করে **AWS-এ access**। নিরাপদ agent তিনটিই ব্যবহার করে।

### Audit trail ও log

| প্রশ্ন | Tool | Default |
| --- | --- | --- |
| কে, কখন, কোথা থেকে কোন API call করেছে? | **AWS CloudTrail** | সাম্প্রতিক event-গুলো Event history-তে থাকে। রেখে দিতে একটি trail তৈরি করুন। |
| Prompt ও উত্তরে কী লেখা ছিল? | **Amazon Bedrock model invocation logging**, CloudWatch Logs বা S3-তে | **বন্ধ** |
| কতগুলো call, error ও token? | **Amazon CloudWatch** metrics | চালু |

Invocation log-এ ব্যক্তিগত ডেটা সাধারণ text হিসেবে থাকতে পারে, **এমনকি guardrail যে text block করেছে তা-ও**। এগুলো encrypt করুন, অল্প মানুষকে পড়তে দিন, আর দরকার ফুরালে মুছে ফেলুন। Retention ও compliance-এর service নিয়ে দিন 28-এ আছে।

## Exam traps and keywords

| প্রশ্নে যা দেখবেন | যা ভাববেন |
| --- | --- |
| "Only this application may call the model" | IAM role ও policy, least privilege |
| "Find personal data in S3 before training" | Amazon Macie |
| "Without going over the public internet" | AWS PrivateLink |
| "Control the encryption keys" | AWS KMS |
| "Rotate a database password" | AWS Secrets Manager |
| "Agent acts for a user in outside services" | AgentCore Identity |
| "Limit what an agent's tool calls may do" | Policy in AgentCore |
| "Filter harmful content" | Amazon Bedrock Guardrails |
| "Who called the API?" | AWS CloudTrail |
| "Record full prompts and answers" | Model invocation logging |

- **ফাঁদ: Macie prompt রক্ষা করে।** এটি S3 scan করে। কথোপকথনে ব্যক্তিগত ডেটা mask করে guardrail।
- **ফাঁদ: CloudTrail prompt-এর লেখা দেখায়।** এটি দেখায় কে কী call করেছে, আর কখন। লেখাটি থাকে invocation log-এ, যদি আপনি তা চালু করেন।
- **ফাঁদ: encryption ঠিক করে কে model ব্যবহার করতে পারবে।** Encryption ডেটা রক্ষা করে। Access নিয়ন্ত্রণ করে IAM।
- **ফাঁদ: managed service হলে সব দায়িত্ব AWS-এর।** আপনার ডেটা, permission ও setting আপনারই কাজ থাকে।
- **ফাঁদ: agent-কে সীমিত রাখতে ভালো system prompt-ই যথেষ্ট।** শুধু model-এর বাইরের নিয়ন্ত্রণই সীমা কার্যকর করে।

## Hands-on lab

`aif-guardrails` lab-এর Level 3, 5 ও 6 করুন: ব্যক্তিগত ডেটা, permission ও log। দিন 23-এর guardrail-টি লাগবে। Level 5 তার **version 1** ব্যবহার করে, যা আপনি Level 3-এর শেষে তৈরি করেন। Level 4 আগামীকাল, তাই এখনই পরিষ্কার করবেন না।

- [ ] শুরুর আগে এক বাক্যে লিখুন application-টিকে কী করতে পারতে হবে। এটিই আপনার least privilege।
- [ ] Level 3 করুন, আর version `1` আছে কি না দেখুন।
- [ ] Level 5 করুন, permission নিয়ে। Policy-টি পড়ুন, আর এটি কোন action ও কোন resource অনুমোদন করে খুঁজে বের করুন।
- [ ] Role-টির যা করার কথা নয়, এমন কিছু test করুন। উত্তরে `AccessDenied` খুঁজুন, আর এটি কেন ভালো ফল তা ব্যাখ্যা করুন।
- [ ] Level 6 করুন, log নিয়ে। কে কখন call করেছে খুঁজে বের করুন, আর prompt-এর লেখা সেখানে আছে কি না দেখুন।
- [ ] চিকিৎসার একটি assistant-এর জন্য ঠিক করুন: model invocation logging চালু করতেন কি না, log কে পড়তে পারবে, আর কত দিন রাখবেন?
- [ ] সবকিছু আগামীকাল পর্যন্ত রেখে দিন। Clean-up হবে দিন 27-এ।

## Flashcards

- Shared responsibility model-এ AWS-এর দায়িত্ব কী? :: Cloud-এর নিরাপত্তা: data centre, hardware, network ও managed service চালানো।
- কোন জিনিস সব সময় customer-এর দায়িত্ব থাকে? :: আপনার ডেটা, access-এর নিয়ম ও setting।
- কোন service S3-তে ব্যক্তিগত ডেটা খোঁজে? :: Amazon Macie।
- কোন service internet ছাড়া Bedrock-এ private access দেয়? :: AWS PrivateLink।
- AWS KMS ও AWS Secrets Manager-এর পার্থক্য কী? :: KMS encryption key সামলায়। Secrets Manager password ও API key রাখে ও rotate করে।
- AgentCore Identity কী করে? :: Agent-কে একটি identity দেয়, আর user-এর হয়ে কাজ করতে যে credential লাগে তা সামলায়।
- Policy in AgentCore কী করে? :: Tool চলার আগে AgentCore Gateway দিয়ে যাওয়া প্রতিটি tool call নিয়মের সঙ্গে মেলায়।
- Guardrail কী যাচাই করে? :: Prompt ও উত্তরের content, access বা permission নয়।
- কোন log দেখায় কে Bedrock API call করেছে? :: AWS CloudTrail।
- Model invocation logging কি default-এ চালু? :: না। চালু করলে এটি পুরো prompt ও উত্তর লিখে রাখতে পারে।
- Encryption at rest ও in transit-এর পার্থক্য কী? :: At rest জমা রাখা ডেটা রক্ষা করে। In transit network দিয়ে চলা ডেটা রক্ষা করে।

## Sources

- [Exam guide: domain 5](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/ai-practitioner-01-domain5.html)
- [Shared responsibility model](https://aws.amazon.com/compliance/shared-responsibility-model/)
- [Amazon Bedrock data protection](https://docs.aws.amazon.com/bedrock/latest/userguide/data-protection.html)
- [Amazon Bedrock data retention](https://docs.aws.amazon.com/bedrock/latest/userguide/data-retention.html)
- [Amazon Bedrock data encryption](https://docs.aws.amazon.com/bedrock/latest/userguide/data-encryption.html)
- [Amazon Bedrock security and compliance](https://aws.amazon.com/bedrock/security-compliance/)
- [Amazon Bedrock and AWS PrivateLink](https://docs.aws.amazon.com/bedrock/latest/userguide/vpc-interface-endpoints.html)
- [Amazon Macie](https://docs.aws.amazon.com/macie/latest/user/what-is-macie.html)
- [AWS Secrets Manager](https://docs.aws.amazon.com/secretsmanager/latest/userguide/intro.html)
- [AgentCore Identity](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/identity.html)
- [Policy in AgentCore](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/policy.html)
- [Guardrail filters](https://docs.aws.amazon.com/bedrock/latest/userguide/guardrails-components.html)
- [Bedrock and CloudTrail](https://docs.aws.amazon.com/bedrock/latest/userguide/logging-using-cloudtrail.html)
- [Model invocation logging](https://docs.aws.amazon.com/bedrock/latest/userguide/model-invocation-logging.html)

## Question 1

**Domain:** Security, Compliance, and Governance for AI Solutions
**Topic:** Sensitive data in training data

একটি company Amazon S3-তে রাখা হাজার হাজার document দিয়ে একটি model fine-tune করতে চায়। আগে জানতে হবে কোন document-এ ব্যক্তিগত ডেটা আছে।

কোন AWS service এই প্রয়োজন মেটায়?

- A. AWS Secrets Manager
- B. AWS PrivateLink
- C. Amazon Macie
- D. AWS CloudTrail

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Macie machine learning ও pattern matching দিয়ে S3-তে স্পর্শকাতর ডেটা খোঁজে। Secrets Manager আপনার দেওয়া credential রাখে, document খোঁজে না। PrivateLink private network connection দেয়। CloudTrail API-র কার্যকলাপ লিখে রাখে, document-এর ভেতরের লেখা নয়।

</details>

## Question 2

**Domain:** Security, Compliance, and Governance for AI Solutions
**Topic:** Private access

একটি VPC-র application Amazon Bedrock-এ গোপনীয় চুক্তিপত্র পাঠায়। Company-র নিয়ম অনুযায়ী এই traffic public internet দিয়ে যেতে পারবে না।

Company-র কোন AWS service বা feature ব্যবহার করা উচিত?

- A. AWS PrivateLink
- B. AWS KMS
- C. Amazon Bedrock Guardrails
- D. AWS Budgets

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** PrivateLink VPC ও Bedrock-এর মধ্যে private connection তৈরি করে, তাই internet gateway লাগে না। KMS encryption key সামলায়, কিন্তু network-এর পথ বদলায় না। Guardrails prompt ও উত্তরের content যাচাই করে। Budgets খরচের ওপর নজর রাখে।

</details>

## Question 3

**Domain:** Security, Compliance, and Governance for AI Solutions
**Topic:** Agent permissions

একটি company Amazon Bedrock AgentCore দিয়ে একটি agent তৈরি করে। Agent-টি AgentCore Gateway দিয়ে একটি refund tool call করে। User যা-ই লিখুন না কেন, AU$100-এর বেশি refund tool চলার আগেই block হতে হবে।

কোন feature দিয়ে এই নিয়ম কার্যকর করা উচিত?

- A. AgentCore Identity
- B. আরও লম্বা একটি system prompt
- C. Amazon Macie
- D. Policy in AgentCore

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Policy in AgentCore gateway-তে প্রতিটি tool call যাচাই করে, input-এর মানসহ, আর agent-এর code-এর বাইরে কাজ করে। AgentCore Identity ঠিক করে agent কে, আর তার credential সামলায়, কিন্তু টাকার অঙ্কে সীমা বসায় না। System prompt কথার কৌশলে এড়ানো যায়। Macie S3-তে স্পর্শকাতর ডেটা খোঁজে।

</details>

## Question 4

**Domain:** Security, Compliance, and Governance for AI Solutions
**Topic:** Shared responsibility

একটি company Amazon Bedrock দিয়ে একটি foundation model ব্যবহার করে।

কোন কাজটি company-র দায়িত্ব?

- A. যে server-গুলো model চালায়, সেগুলো patch করা
- B. কোন কর্মী ও application model call করতে পারবে, তা ঠিক করা
- C. যে data centre-এ model চলে, তা রক্ষা করা
- D. Service-এর নিচের নষ্ট hardware বদলানো

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Access-এর নিয়ম হলো cloud-এর ভেতরের নিরাপত্তা, আর customer এগুলো IAM দিয়ে ঠিক করে। Bedrock একটি managed service, তাই server patch করা, data centre রক্ষা করা ও hardware বদলানো AWS-এর কাজ। এগুলো cloud-এর নিরাপত্তা।

</details>

## Question 5

**Domain:** Security, Compliance, and Governance for AI Solutions
**Topic:** Audit of AI interactions

একটি বীমা company Amazon Bedrock-এর `Converse` API ব্যবহার করে। একজন auditor-কে দেখতে পারতে হবে কে কখন model call করেছে, আর পুরো prompt ও উত্তরও পড়তে পারতে হবে।

Company-র কোন দুটি (TWO) feature ব্যবহার করা উচিত? (Select TWO.)

- A. AWS CloudTrail
- B. Amazon Bedrock model invocation logging
- C. AWS Secrets Manager
- D. Amazon Bedrock Evaluations
- E. AWS Cost Explorer

<details>
<summary>Answer</summary>

**Answer:** A, B

**Explanation:** CloudTrail লিখে রাখে কে কখন প্রতিটি API call করেছে। Model invocation logging চালু করলে prompt ও উত্তর জমা রাখে। Secrets Manager credential রাখে। Evaluations model-এর quality test করে। Cost Explorer খরচ দেখায়।

</details>
