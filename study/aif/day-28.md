# Day 28: Governance and compliance

**Domain:** Security, Compliance, and Governance for AI Solutions (14%)

Security asks "Is it protected?" Governance asks "Who decided this, by which rule, and can we prove it?" The exam tests two things here: which AWS service gives which proof, and which process keeps AI under control.

## Objectives

- [ ] Match six AWS services to the question that each one answers
- [ ] Explain data lifecycle, logging, residency, monitoring, observation and retention
- [ ] Place an application in the Generative AI Security Scoping Matrix
- [ ] Describe a simple governance process: policy, review, transparency and training

## Core concepts

### Governance and compliance

- **Governance** is how an organisation makes and enforces its decisions: rules, roles, reviews and records.
- **Compliance** means that you meet a law, a standard or a contract, and can show evidence.

AWS is responsible for the compliance of its own infrastructure, and publishes reports about it. You are responsible for what you build on it. An AWS certificate **doesn't make your application compliant**.

### Which service answers which question?

This table brings many of the points for this topic. Learn the question, not only the name.

| Service | The question it answers | Example |
| --- | --- | --- |
| **AWS CloudTrail** | **Who** did what, and when? | Which role deleted the guardrail? |
| **AWS Config** | **How** is a resource set up, how was it before, and does it follow our rules? | Which buckets aren't encrypted as our rule says? |
| **Amazon Inspector** | Does our software have known **vulnerabilities**, or is it exposed to the network by mistake? | Does the container image of the assistant contain a vulnerable library? |
| **AWS Artifact** | Where are the **compliance reports of AWS**, and our agreements with AWS? | An auditor asks for the SOC report |
| **AWS Trusted Advisor** | What does AWS **recommend** for this account? | Savings, security gaps, service limits |
| **AWS Well-Architected Tool** | How does our **workload design** compare with best practices? | A review with questions before the launch |

Details that help with a doubtful question:

- **CloudTrail** keeps 90 days of management events in its event history without any setup. For longer, create a trail that writes to Amazon S3. It records the API call, but not the text of the prompt.
- **AWS Config** checks resources against **rules**, and keeps their configuration history.
- **Inspector** scans Amazon EC2 instances, container images and AWS Lambda functions, and does so continually.
- **Artifact** is free. It holds documents about **AWS**, not about your application.
- **Trusted Advisor** covers cost, performance, security, fault tolerance, service limits and operational excellence. All checks need a paid support plan of a certain level. The Basic plan has only some.
- The **Well-Architected Tool** asks **you** questions, and applies sets of best practices called **lenses**. AWS has written a Generative AI Lens for these workloads.

> Older courses name **AWS Audit Manager** for collecting audit evidence. It is **closed to new customers**, and the current exam guide doesn't name it.

### Data governance

The exam guide lists six words. Follow one customer chat through them:

| Term | Meaning | In the chat example |
| --- | --- | --- |
| **Lifecycle** | The stages of data: create, use, store, archive, delete | The chat is stored, archived, then deleted |
| **Logging** | A record of what happened | Who called the model, and when |
| **Residency** | In which country or Region data is stored and processed | The chat must stay in Australia |
| **Monitoring** | Measures and alarms that you defined earlier | An alarm when many answers are blocked |
| **Observation** | Looking into the system to understand why something happens | Tracing one strange answer back to its source |
| **Retention** | How long you keep data, at least or at most | Delete chats after 90 days |

- **Residency:** choose the Region on purpose. With **cross-Region inference**, Amazon Bedrock may process a request in another Region. Check this before you promise that data stays in one place.
- **Retention:** an S3 Lifecycle rule can move old objects to cheaper storage, or delete them. S3 Object Lock does the opposite: it prevents deletion for a set time.
- **Logging:** model invocation logging in Amazon Bedrock can store full prompts and answers. It is **off by default**. If you turn it on, the log itself needs access rules and a retention period.

Keeping everything forever isn't safe governance. Personal data that you no longer need is only a risk.

### The Generative AI Security Scoping Matrix

This AWS framework sorts generative AI use into five **scopes**. The more you own of the model and its data, the more you must secure yourself.

| Scope | What you do | Example |
| --- | --- | --- |
| **1. Consumer app** | Use a public AI service | An employee uses a public chat site for ideas |
| **2. Enterprise app** | Use a business product with AI features inside, under a contract | A scheduling product drafts meeting agendas |
| **3. Pre-trained model** | Build your own application on an existing model, unchanged | A support assistant on Amazon Bedrock, with RAG |
| **4. Fine-tuned model** | Improve an existing model with your data | A model tuned to your medical reports |
| **5. Self-trained model** | Train a model from scratch | A media company trains its own video model |

```flow
Do you **build** the application yourself?
**No, public service:** scope 1 | **No, business product with a contract:** scope 2 | **Yes:** go to the next question
Which **model** do you use?
**Existing, unchanged:** scope 3 | **Existing, tuned with your data:** scope 4 | **Your own from scratch:** scope 5
```

RAG **doesn't change the model**, so an application with RAG stays in scope 3.

For each scope, the matrix looks at five disciplines: **governance and compliance**, **legal and privacy**, **risk management**, **controls** and **resilience**.

- **Scopes 1 and 2:** read the terms of service and the contract. Decide which data staff may enter.
- **Scopes 3 to 5:** you also design access, data protection and defences against prompt injection.
- **Scopes 4 and 5:** data that was trained into a model can't simply be deleted from it. Keep personal data out, or add it at request time with RAG.

### The governance process

Tools give evidence. People need a process:

| Part | What it settles | Example |
| --- | --- | --- |
| **Policies** | What is allowed, and who decides | "No customer data in public AI tools" |
| **Review cadence** | How often you look again | Low risk once a year, high risk every quarter |
| **Review strategy** | How you review, and who does it | A technical test, a legal check and a human audit of samples |
| **Transparency standards** | What you tell users and auditors | A notice that they talk to an AI, and a model card |
| **Team training** | What each role must know | All staff: safe use. Developers: prompt injection |

Also review when something changes: a new model version, a new data source, a new law or an incident.

## Exam traps and keywords

| If you see | Think |
| --- | --- |
| "Which user made the API call" | AWS CloudTrail |
| "Configuration history" or "resources follow our rules" | AWS Config |
| "ISO, PCI or SOC report of AWS" | AWS Artifact |
| "Known software vulnerabilities" | Amazon Inspector |
| "Recommendations for cost, limits and security" | AWS Trusted Advisor |
| "Review the design against best practices" | AWS Well-Architected Tool |
| "Data must stay in the country" | Data residency |
| "Delete after a set time" | Retention, S3 Lifecycle |
| "Which security duties for this kind of AI use" | Generative AI Security Scoping Matrix |

- **Trap: CloudTrail or Config.** CloudTrail records **actions**. Config records **states**.
- **Trap: Inspector or Macie.** Inspector looks for weak **software**. Macie looks for sensitive **data** in S3.
- **Trap: Artifact shows our compliance.** It shows the compliance of AWS. You document your own part.
- **Trap: RAG is fine-tuning.** RAG adds text to the prompt. It stays in scope 3.
- **Trap: governance happens once, before launch.** Reviews repeat, because models, data and laws change.

## Hands-on lab

A paper exercise of about 25 minutes. Cover the model answer first.

- [ ] Write the scope of each application below, and two things that you must secure or clarify.
- [ ] Compare with the model answer.
- [ ] For the application with the highest risk, write four lines of governance: one policy, a review cadence, what you tell the users, and who needs which training.

The five applications:

1. The marketing team writes slogans with a free public chat site.
2. The HR system of a supplier now has a button that summarises applications.
3. A shop builds an assistant on Amazon Bedrock that answers from its return policy.
4. A clinic fine-tunes a model with its own reports, so that summaries match its style.
5. A research company trains a language model from scratch on data that it owns.

Model answer:

| Application | Scope | Secure or clarify |
| --- | --- | --- |
| Slogans on a public site | 1 | Only public information. Read the terms: may the provider use what we enter? |
| HR system of a supplier | 2 | Does the contract stop the supplier from training with our data? Who may use the button? |
| Shop assistant | 3 | Which documents each user may see. A guardrail against prompt injection |
| Clinic model | 4 | Remove personal data before training. Limit who may use the tuned model |
| Own language model | 5 | Origin and rights of all training data. The company writes the terms of use itself |

A possible governance note for the clinic: "Doctors check every summary before it is used. We review the model every quarter and after each new version. Patients are told that AI helps with the text. All doctors get training on typical errors."

## Flashcards

- Who did what, and when? :: AWS CloudTrail.
- How was this resource configured last month, and does it follow our rules? :: AWS Config.
- Where do you download the SOC and ISO reports of AWS? :: AWS Artifact.
- Which service scans for known software vulnerabilities? :: Amazon Inspector.
- Which service recommends savings and shows service limits? :: AWS Trusted Advisor.
- Which tool compares a workload design with best practices? :: AWS Well-Architected Tool.
- What is data residency? :: The country or Region where data is stored and processed.
- What is data retention? :: How long data is kept before it is deleted.
- Name the five scopes of the Generative AI Security Scoping Matrix. :: Consumer app, enterprise app, pre-trained model, fine-tuned model, self-trained model.
- In which scope is a RAG application on an unchanged model? :: Scope 3.
- Name the five disciplines of the matrix. :: Governance and compliance, legal and privacy, risk management, controls, resilience.
- What is a review cadence? :: How often a model or policy is reviewed.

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

A company runs an AI application on AWS. An external auditor asks for the current SOC report of the AWS infrastructure.

Which AWS service should the company use to get this report?

- A. AWS CloudTrail
- B. AWS Artifact
- C. AWS Config
- D. AWS Trusted Advisor

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** AWS Artifact offers the security and compliance documents of AWS for download, SOC reports included. CloudTrail records actions in the company's own account. AWS Config records how the company's resources are configured. Trusted Advisor gives recommendations for the account, not reports from auditors.

</details>

## Question 2

**Domain:** Security, Compliance, and Governance for AI Solutions
**Topic:** Audit trail

A guardrail in Amazon Bedrock was deleted last week. The security team wants to know which IAM role sent the delete request, and at what time.

Which AWS service gives this information?

- A. Amazon Inspector
- B. AWS Artifact
- C. Amazon Macie
- D. AWS CloudTrail

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** CloudTrail records API calls, with the identity that made them and the time. Inspector looks for vulnerabilities in software. Artifact holds documents about the compliance of AWS. Macie finds sensitive data in Amazon S3.

</details>

## Question 3

**Domain:** Security, Compliance, and Governance for AI Solutions
**Topic:** Generative AI Security Scoping Matrix

A law firm builds its own research assistant. It calls an existing foundation model in Amazon Bedrock, and uses RAG to add passages from the firm's documents. The model itself isn't changed.

Which scope of the Generative AI Security Scoping Matrix fits this application?

- A. Scope 3: pre-trained model
- B. Scope 2: enterprise application
- C. Scope 4: fine-tuned model
- D. Scope 5: self-trained model

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The firm builds the application, and uses an existing model without changing it. An enterprise application would be a finished product from a supplier. Fine-tuning would create a changed model, but RAG only adds text to the prompt. The firm doesn't train a model from scratch.

</details>

## Question 4

**Domain:** Security, Compliance, and Governance for AI Solutions
**Topic:** Residency and retention

An Australian company calls a model in Amazon Bedrock and stores the prompts in Amazon S3. A new policy says that requests must be processed only in the Sydney Region, and that stored prompts must be deleted after 90 days.

Which TWO actions support this policy? (Select TWO.)

- A. Use a global inference profile for the model
- B. Turn on S3 Object Lock for seven years
- C. Add an S3 Lifecycle rule that expires prompts after 90 days
- D. Accept a new agreement in AWS Artifact
- E. Call the model in Sydney without cross-Region inference

<details>
<summary>Answer</summary>

**Answer:** C, E

**Explanation:** The Lifecycle rule deletes the prompts on time, and a call without cross-Region inference is processed in the chosen Region. A global inference profile may process requests in Regions around the world. Object Lock for seven years would prevent the deletion. An agreement in Artifact doesn't change where data is processed or how long it is kept.

</details>

## Question 5

**Domain:** Security, Compliance, and Governance for AI Solutions
**Topic:** Vulnerability management

A team runs its AI application in containers. It wants an AWS service that continually scans the container images for known software vulnerabilities.

Which service meets this requirement?

- A. Amazon Macie
- B. AWS Config
- C. Amazon Inspector
- D. AWS Well-Architected Tool

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Amazon Inspector continually scans container images, EC2 instances and Lambda functions for software vulnerabilities. Macie searches Amazon S3 for sensitive data. AWS Config compares the settings of resources with rules, but doesn't look for weak libraries inside an image. The Well-Architected Tool guides a review of the design with questions.

</details>
