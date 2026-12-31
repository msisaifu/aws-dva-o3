# Day 29: Full review and exam strategy

**Domain:** All domains

Most lost points in this exam don't come from unknown topics. They come from two options that look alike. Today you practise telling them apart, you learn a method for reading questions, and you take the official practice questions under exam conditions.

## Objectives

- [ ] Tell apart the services, techniques and metrics that are easy to mix up
- [ ] Use the same four steps for every question
- [ ] Follow a time plan for 65 questions in 90 minutes
- [ ] Take the official practice question set, and learn from each mistake

## Core concepts

### Plan for today

```flow
**30 minutes:** the comparison sheet, right column covered
**10 minutes:** the question method and the time plan
**The practice question set:** timed, without notes or breaks
**20 minutes:** the error log
```

### Domains 1 and 2: terms and ready-made services

| Easy to mix up | How to tell them apart |
| --- | --- |
| Classification, regression, clustering | A category, a number, groups without labels |
| Supervised, unsupervised, reinforcement learning | Labelled examples, no labels, rewards for actions |
| Training, inference | Learning from data, using the finished model |
| Overfitting, underfitting | Good on training data only, bad on all data |
| Real-time, serverless, asynchronous, batch inference | At once and steady, at once but irregular, large or slow requests in a queue, many records together |
| Token, embedding | A piece of text, a list of numbers that carries meaning |
| Hallucination, nondeterminism | A false answer, a different answer each time |
| GenAI, agentic AI | Creates content, plans and acts with tools |

| Need | Service | Not to confuse with |
| --- | --- | --- |
| Speech to text | Amazon Transcribe | Amazon Polly: text to speech |
| Text and tables from a scanned form | Amazon Textract | Amazon Rekognition: what is in an image or video |
| Mood, names and key phrases in text | Amazon Comprehend | Amazon Lex: a conversation by voice or text |
| Product recommendations | Amazon Personalize | Amazon Comprehend: understands text |
| A model through an API, without servers | Amazon Bedrock | Amazon SageMaker AI: build, train and host models with more control |
| Start from a ready model in SageMaker AI | SageMaker JumpStart | Amazon Nova: a family of Amazon models |
| Questions about company data, dashboards and automation for business users | Amazon Quick | Kiro: helps developers write software |
| Write an agent in code | Strands Agents | Amazon Bedrock AgentCore: run and secure agents |
| Modernise old applications | AWS Transform | Kiro: writes new and changed code |

### Domain 3: techniques and metrics

| Your need | Choose | Why not the next step |
| --- | --- | --- |
| Better format or style, at once | Prompt engineering | No training data, lowest cost |
| Current company facts, with sources | RAG | Fine-tuning would be out of date tomorrow |
| Constant behaviour in a special task | Fine-tuning | Pre-training costs far more |
| A smaller, cheaper model that copies a large one | Distillation | Fine-tuning alone doesn't make a model smaller |
| A completely new model | Pre-training | Last choice: most data, time and money |

| Metric | Use it for |
| --- | --- |
| **Accuracy** | The share of all correct results, if classes are balanced |
| **Precision** | False alarms are expensive |
| **Recall** | Missed cases are expensive |
| **F1 score** | A balance of precision and recall |
| **ROUGE** | Summaries, compared with a reference text |
| **BLEU** | Translations, compared with a reference text |
| **BERTScore** | Same meaning, even with other words |
| **LLM-as-a-judge** | Another model rates quality, such as helpfulness |

- **Temperature** lower: more predictable. Higher: more varied. It never makes an answer true.
- **Zero-shot, single-shot, few-shot:** no example, one, several. **Chain-of-thought:** reason step by step.
- **Jailbreaking** gets around safety rules. **Hijacking** changes the task. **Exposure** reveals private data or the prompt. **Poisoning** plants bad data.

### Domains 4 and 5: responsible, secure, governed

| Easy to mix up | How to tell them apart |
| --- | --- |
| Bias, variance | Wrong in the same direction, too sensitive to the training data |
| Transparency, explainability | We know how the system was made, we can say why it gave this result |
| Amazon Bedrock Guardrails, IAM | Which content is allowed, who may call |
| AgentCore Identity, Policy in AgentCore | Who the agent is and its credentials, which tool calls it may make |
| AWS CloudTrail, AWS Config | Actions, settings |
| Amazon Macie, Amazon Inspector | Sensitive data in S3, vulnerable software |
| AWS Artifact, SageMaker Model Cards | Compliance reports of AWS, documentation of your model |
| AWS KMS, AWS PrivateLink | Encryption keys, a private network path |
| Data catalogue, data lineage | Which data exists, where it came from |

> **Older courses differ.** SageMaker Clarify, SageMaker Model Monitor, SageMaker Ground Truth, Amazon Augmented AI (A2I) and Amazon Bedrock Agents (now "Agents Classic") are **closed to new customers**. The current exam guide doesn't name them. Know what they did, in case an older question mentions them. The AWS documentation also now writes "AWS Quick", while the exam guide says "Amazon Quick".

### Services to recognise by name

The exam guide lists these services, but no lesson covers them. One line for each is enough.

| Service | What it is |
| --- | --- |
| Amazon ECS | Runs containers with AWS's own management tool |
| Amazon EKS | Runs containers with managed Kubernetes |
| Amazon DynamoDB | A serverless key-value and document database |
| Amazon DocumentDB | A document database for JSON data, compatible with MongoDB |
| Amazon ElastiCache | A cache in memory, for very fast repeated reads |
| Amazon CloudFront | Delivers web content from locations near the users |
| Amazon S3 Glacier | Low-cost storage for archives that you rarely read |

### A method for each question

```flow
**Find the need.** Read the last sentence first. What must be chosen?
**Find the deciding word.** LEAST effort, MOST cost-effective, without training, current data, explain
**Remove what doesn't fit.** Give one reason for each option you drop
**Choose, and go on.** Flag it if you doubt
```

An example: "A shop wants its assistant to answer from price lists that change daily, with the LEAST effort."

- **Need:** answers from company data. **Deciding words:** change daily, LEAST effort.
- Pre-training and fine-tuning drop out: a model would need new training again and again.
- RAG remains. Only the document changes, not the model.

Three habits:

- Between two good options, choose the **more managed and simpler** one, unless the question asks for control.
- In a multiple response question, choose exactly as many as asked.
- An unanswered question counts as wrong, and guessing costs nothing. **Answer everything.**

### Time plan

You have 90 minutes for 65 questions: about 83 seconds each. Plan for one minute, and you gain a reserve.

| Clock | You should be at |
| --- | --- |
| 20 minutes | Question 20 |
| 40 minutes | Question 40 |
| 65 minutes | Question 65, with every question answered |
| 85 minutes | Flagged questions checked |
| 90 minutes | End. The last five minutes are for a look at the review screen |

- After 90 seconds without an answer, choose the best guess, flag it and go on.
- Change an answer only for a reason that you can name.
- 15 of the 65 questions don't count, and nobody tells you which. If one seems strange, don't let it upset you.
- Is English not your first language? Ask for the **ESL +30** accommodation **before** you book. It adds 30 minutes to an exam in English.

## Exam traps and keywords

| If you see | Think |
| --- | --- |
| "LEAST operational effort" | A managed service, or a ready-made AI service |
| "No ML experience" | A ready-made AI service, or Amazon Bedrock |
| "Full control of training" | Amazon SageMaker AI |
| "Exact, always the same result" | A rule in code, not AI |
| "Must explain each decision" | A simple, interpretable model |
| "Current or private documents" | RAG |
| "Private connection, no internet" | AWS PrivateLink |
| "Unwanted topics or personal data" | Amazon Bedrock Guardrails |

- **Trap: the longest or most modern option.** The exam often wants the simple one.
- **Trap: true but not asked.** An option can be a correct statement and still not meet the need.
- **Trap: "always", "never", "guarantees".** AI rarely guarantees anything. Look twice.

## Hands-on lab

Take the **AWS Certification Official Practice Question Set** for AIF-C01. You find it on AWS Skill Builder, through the exam page in the sources.

- [ ] Prepare: a quiet room, phone away, no notes, a timer.
- [ ] Set the timer to about 83 seconds for each question. Answer all of them in one sitting.
- [ ] Mark each answer as **sure**, **unsure** or **guessed** before you see the result.
- [ ] Work out your result in total and for each domain.
- [ ] Put each wrong answer, and each lucky guess, in the error log:

| Question about | My answer, and why | Right answer, and why | Deciding word | Cause |
| --- | --- | --- | --- | --- |
| Assistant with daily prices | Fine-tuning, "it learns our data" | RAG, the data changes | "daily" | Mixed up |

- [ ] Give each error one cause: **didn't know**, **mixed up** or **read too fast**.
- [ ] Didn't know: read that lesson again. Mixed up: write one line that separates the two. Read too fast: practise the method with five questions.
- [ ] Rate yourself again from 1 to 5 on the 14 task statements of Day 1, and compare.
- [ ] Write tomorrow's list: three topics at most.

## Flashcards

- What are the four steps for each question? :: Find the need, find the deciding word, remove what doesn't fit, choose and go on.
- How much time is there for each question? :: About 83 seconds. Plan for one minute.
- Should you guess? :: Yes. There is no penalty, and an unanswered question counts as wrong.
- Transcribe or Polly? :: Transcribe turns speech into text. Polly turns text into speech.
- Textract or Rekognition? :: Textract reads documents. Rekognition recognises what is in images and videos.
- Precision or recall for a serious disease? :: Recall, because a missed case is expensive.
- ECS or EKS? :: Both run containers. ECS uses AWS's own management tool, and EKS uses Kubernetes.
- RAG or fine-tuning for facts that change daily? :: RAG.
- CloudTrail or Config? :: CloudTrail records actions. Config records settings.
- Macie or Inspector? :: Macie finds sensitive data in S3. Inspector finds vulnerable software.
- AgentCore Identity or Policy in AgentCore? :: Identity manages who the agent is and its credentials. Policy decides which tool calls are allowed.
- When do you choose neither ML nor GenAI? :: When a simple rule gives the exact result that is needed.

## Sources

- [AIF-C01 exam guide](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/ai-practitioner-01.html)
- [In-scope services](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/aif-01-in-scope-services.html)
- [AWS Certified AI Practitioner: exam page and official practice](https://aws.amazon.com/certification/certified-ai-practitioner/)
- [Before testing: ESL +30](https://aws.amazon.com/certification/policies/before-testing/)
- [During testing](https://aws.amazon.com/certification/policies/during-testing/)
- [SageMaker Clarify](https://docs.aws.amazon.com/sagemaker/latest/dg/clarify-configure-processing-jobs.html)
- [SageMaker Model Monitor](https://docs.aws.amazon.com/sagemaker/latest/dg/model-monitor.html)
- [SageMaker Ground Truth](https://docs.aws.amazon.com/sagemaker/latest/dg/sms.html)
- [Amazon Augmented AI](https://docs.aws.amazon.com/sagemaker/latest/dg/a2i-use-augmented-ai-a2i-human-review-loops.html)
- [Amazon Bedrock Agents Classic](https://docs.aws.amazon.com/bedrock/latest/userguide/agents.html)
- [AWS Quick](https://docs.aws.amazon.com/quick/latest/userguide/what-is.html)
- [Policy in AgentCore](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/policy.html)

## Question 1

**Domain:** Fundamentals of AI and ML
**Topic:** ML techniques

A shop has data about the purchases of its customers, but no labels. It wants to find groups of customers with similar behaviour for its advertising.

Which ML technique fits BEST?

- A. Binary classification
- B. Linear regression
- C. Forecasting
- D. Clustering

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Clustering finds groups in data without labels. Classification needs examples that already have a category. Regression predicts a number, such as a price. Forecasting predicts future values from a time series.

</details>

## Question 2

**Domain:** Fundamentals of GenAI
**Topic:** Limits of GenAI

A tester sends the same prompt to a foundation model five times. All five answers are correct, but each one is worded differently.

Which property of generative AI does this show?

- A. Hallucination
- B. Nondeterminism
- C. Limited interpretability
- D. Data leakage

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Nondeterminism means that the same input can lead to different outputs. A hallucination would be a false or invented answer, but these are correct. Limited interpretability means that it is hard to say why a model gave an answer. Data leakage means that private data comes out.

</details>

## Question 3

**Domain:** Applications of Foundation Models
**Topic:** Model customisation

A company wants an assistant that answers from internal policies. The policies change every week, and each answer must name its source document. The company wants the LEAST effort for updates.

Which approach should the company choose?

- A. Retrieval Augmented Generation
- B. Fine-tuning every week
- C. Pre-training a new model
- D. Model distillation

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** With RAG, only the documents are updated, and the application can show which passages it used. Weekly fine-tuning means repeated training, and the model still can't reliably name its source. Pre-training needs the most data, time and money. Distillation creates a smaller model, but doesn't bring in current policies.

</details>

## Question 4

**Domain:** Guidelines for Responsible AI
**Topic:** Detecting bias

A model for job applications is right in 93% of all cases. After the launch, the company learns that it is wrong much more often for applicants over 55.

Which activity would MOST likely have shown this before the launch?

- A. Measuring the overall accuracy again
- B. Measuring the response time under load
- C. Comparing the results for each age group
- D. Encrypting the applicants' data

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Subgroup analysis compares the results for each group, so a weak group can't hide in a good average. The overall accuracy was already good and hid the problem. Response time says nothing about fairness. Encryption protects the data, but doesn't show how the model treats people.

</details>

## Question 5

**Domain:** Security, Compliance, and Governance for AI Solutions
**Topic:** Protecting data

A support assistant runs in a VPC and calls Amazon Bedrock. The calls must not use the public internet. Phone numbers must be masked before the model sees them.

Which TWO services or features meet these requirements? (Select TWO.)

- A. AWS PrivateLink
- B. AWS Artifact
- C. Amazon SageMaker Model Cards
- D. Amazon Bedrock Guardrails
- E. AWS CloudTrail

<details>
<summary>Answer</summary>

**Answer:** A, D

**Explanation:** AWS PrivateLink gives the VPC a private path to Amazon Bedrock, and the sensitive information filter of a guardrail masks the phone numbers. Artifact offers compliance documents of AWS. Model Cards document a model. CloudTrail records who called an API, but changes neither the network path nor the content.

</details>
