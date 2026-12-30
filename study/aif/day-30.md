# Day 30: Light review and readiness decision

**Domain:** All domains

Nothing new today. You look once at what you know, decide whether to sit the exam, and check the practical things. Then you rest. A rested head finds more points than another chapter does.

## Objectives

- [ ] Go through one short recall sheet for each domain, aloud
- [ ] Decide with a clear rule: sit the exam, or wait
- [ ] Check the appointment, your ID, and the place or computer
- [ ] Stop studying in time and sleep

## Core concepts

### Plan for today

```flow
**40 minutes:** the five recall sheets, aloud and without notes
**20 minutes:** the three topics on yesterday's list
**10 minutes:** the readiness decision
**15 minutes:** the practical checklist
**Then stop.** No heavy study on the evening before the exam
```

### Domain 1: AI and ML (20%)

- **How they nest:** AI contains ML, ML contains deep learning, and today's GenAI is built on deep learning. Agentic AI uses models to plan and act.
- **Learning:** supervised needs labels, unsupervised finds patterns, reinforcement learning uses rewards.
- **Techniques:** classification gives a category, regression a number, clustering groups.
- **Inference:** real-time, batch, asynchronous, serverless.
- **Not AI:** when a rule gives the exact result, or the benefit doesn't cover the cost.
- **Pipeline:** goal, data, preparation, training, evaluation, deployment, monitoring, re-training.
- **Metrics:** precision for costly false alarms, recall for costly misses, F1 for balance. Business: ROI, cost per user, customer feedback.

### Domain 2: GenAI (24%)

- **Token:** the unit that a model reads, writes and is billed by. **Embedding:** numbers that carry meaning. **Chunking:** cutting documents into pieces.
- **Models:** transformer-based LLMs for text, diffusion models for images, multi-modal models for several kinds of input or output.
- **Context engineering:** choosing what goes into the context window.
- **Agents:** a goal, tools, memory and orchestration. **MCP:** a standard way to connect agents to external systems.
- **Good at:** adapting, conversation, content. **Weak at:** truth, repeatability, explaining itself.
- **AWS:** Bedrock (models through an API), SageMaker AI (more control), JumpStart (ready models), Nova (Amazon models), Quick (business users), Kiro (developers), Strands Agents (build agents), AgentCore (run agents).
- **Cost:** pay per token, provisioned throughput, or batch for work that can wait.

### Domain 3: Applications of foundation models (28%)

- **Choose a model by:** cost, modality, latency, languages, size, customisation, input and output length.
- **Order of effort:** prompt, RAG, fine-tuning, pre-training. Distillation makes a smaller model from a larger one.
- **RAG:** chunk, embed, store, search, add to the prompt, answer. Vector stores: OpenSearch Service, Aurora, Neptune, RDS for PostgreSQL.
- **Prompts:** instruction, context, input, output format. Zero-shot, few-shot, chain-of-thought, templates.
- **Risks:** exposure, poisoning, hijacking, jailbreaking.
- **Fine-tuning data:** curated, labelled, representative. **RLHF** uses human ratings.
- **Evaluation:** people, benchmarks, Bedrock Model Evaluation. ROUGE for summaries, BLEU for translation, BERTScore for meaning.

### Domain 4: Responsible AI (14%)

- **Features:** fairness, inclusivity, robustness, safety, veracity (truthfulness).
- **Good data:** inclusive, diverse, balanced, from curated sources.
- **Bias** can treat groups unfairly. High bias often means underfitting, high variance overfitting.
- **Legal risks:** intellectual property claims, biased output, loss of trust, harm to users, hallucinations.
- **Find problems:** subgroup analysis, label quality, human audits.
- **Transparency:** SageMaker Model Cards. A simpler model is easier to explain, but may perform less well.
- **Sustainability:** the smallest model that does the job.

### Domain 5: Security and governance (14%)

- **Access:** IAM roles with least privilege. **Encryption:** AWS KMS. **Private path:** AWS PrivateLink. **Secrets:** AWS Secrets Manager. **Sensitive data in S3:** Amazon Macie.
- **Agents:** AgentCore Identity for identity and credentials, Policy in AgentCore for allowed tool calls.
- **Content:** Amazon Bedrock Guardrails.
- **Truth:** RAG grounding, output validation, confidence scores, source citation.
- **Proof:** CloudTrail (who), Config (settings), Inspector (vulnerabilities), Artifact (AWS reports), Trusted Advisor (recommendations), Well-Architected Tool (design review).
- **Scoping matrix:** 1 consumer app, 2 enterprise app, 3 pre-trained, 4 fine-tuned, 5 self-trained.

### Sit the exam or wait?

Check the five signs:

- [ ] I scored at least 80% on questions that I hadn't seen before, with a timer.
- [ ] I scored at least 70% in every domain.
- [ ] I can explain every term in the exam guide in one or two sentences.
- [ ] I can say why each wrong option in my error log is wrong.
- [ ] I finished the practice in time, without rushing at the end.

| Your result | Decision |
| --- | --- |
| **All five** are true | Sit the exam. Don't wait for a perfect feeling |
| **One or two** are missing | Wait 3 to 7 days. Work only on those gaps, then check again |
| **Three or more** are missing | Wait two weeks. Repeat the review days 14, 22 and 29 |

This is a rule for studying, not an AWS rule. For the exam itself, only the total counts: 700 of 1,000 points. You don't have to pass each domain, but a weak domain costs points that you need elsewhere.

What it costs to be wrong about the date:

- You can reschedule or cancel up to **24 hours** before the appointment, and reschedule each appointment **twice**.
- After a failed exam, you wait **14 days** and pay the full price again.

### Practical checklist

For both ways of sitting the exam:

- [ ] Check the date, time and **time zone** in the confirmation email.
- [ ] Compare the first name, last name and date of birth on your ID with your AWS Certification account. They must match.
- [ ] Put your **original**, unexpired ID ready. Photocopies and digital IDs aren't accepted.
- [ ] If you asked for ESL +30, check that the appointment shows it. The exam should then last 120 minutes.

At a test centre:

- [ ] Take **two** forms of ID, at least one of them a primary ID, such as a passport.
- [ ] Arrive 15 to 30 minutes early. Your belongings stay outside the testing room.
- [ ] You may take an unscheduled break, but the clock keeps running.

Online:

- [ ] Run the system test on the **same computer and network**, a day before and again on the day.
- [ ] Prepare a private room, a webcam and one primary ID.
- [ ] You can start the check-in up to 30 minutes early. More than 15 minutes late, and you lose the appointment and the fee.
- [ ] Go to the toilet first. You may not leave the view of the camera, and there are no breaks.

### In the exam, and after it

- You have 5 minutes to accept the code of conduct. Without it, the exam ends.
- Use yesterday's method: the need, the deciding word, the option that doesn't fit.
- Answer every question. Flag the doubtful ones, and use the review screen.
- The result is in your AWS Certification account within five business days. The certification is valid for three years.

## Exam traps and keywords

| If you see | Think |
| --- | --- |
| "Quickly, without ML skills" | A ready-made AI service, or Amazon Bedrock |
| "Missed cases are dangerous" | Recall |
| "Company documents that change" | RAG |
| "A few examples in the prompt" | Few-shot prompting |
| "Regulator wants to know why" | An explainable model |
| "Block harmful content" | Amazon Bedrock Guardrails |
| "Who called the API" | AWS CloudTrail |

- **Trap: learning new things today.** It pushes out what you know, and makes you nervous.
- **Trap: counting repeated questions.** 95% on questions that you remember says little. Only new questions count.
- **Trap: waiting for 100%.** You need 700 points, not all of them.

## Hands-on lab

A last round on paper, 20 minutes:

- [ ] Take a blank sheet, and write from memory the five domains with their weights.
- [ ] Write five terms or services under each domain, with half a sentence for each.
- [ ] Compare with the recall sheets, and add what is missing in another colour.
- [ ] Answer the five questions below, with a timer set to seven minutes.
- [ ] Make the decision with the table, and write it down with the date.

Model answer for the weights: 20% AI and ML, 24% GenAI, 28% applications of foundation models, 14% responsible AI, 14% security, compliance and governance.

## Flashcards

- How many questions, and how much time? :: 65 questions in 90 minutes. 50 of them count.
- What is the passing score? :: 700 on a scale of 100 to 1,000.
- Do you have to pass each domain? :: No, only the exam as a whole.
- Which domain has the most weight? :: Applications of Foundation Models, 28%.
- What is a token? :: The unit of text that a model reads, writes and is billed by.
- What is MCP for? :: It connects agents to external systems in a standard way.
- What is the order of effort for customising a model? :: Prompt, RAG, fine-tuning, pre-training.
- What does veracity mean? :: Truthfulness of what the model says.
- What does few-shot mean? :: The prompt contains several examples.
- How late can you reschedule the exam? :: Up to 24 hours before the appointment.
- How long do you wait after a failed exam? :: 14 days.
- What do you need for a test centre? :: Two forms of ID, at least one primary, with the name as in your AWS Certification account.

## Sources

- [AIF-C01 exam guide](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/ai-practitioner-01.html)
- [AWS Certified AI Practitioner: exam page](https://aws.amazon.com/certification/certified-ai-practitioner/)
- [Before testing: scheduling and rescheduling](https://aws.amazon.com/certification/policies/before-testing/)
- [During testing: ID, check-in and rules](https://aws.amazon.com/certification/policies/during-testing/)
- [After testing: results and retakes](https://aws.amazon.com/certification/policies/after-testing/)
- [Generative AI Security Scoping Matrix](https://aws.amazon.com/ai/generative-ai/security/scoping-matrix/)
- [Policy in AgentCore](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/policy.html)
- [AgentCore Identity](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/identity.html)
- [SageMaker Model Cards](https://docs.aws.amazon.com/sagemaker/latest/dg/model-cards.html)

## Question 1

**Domain:** Fundamentals of AI and ML
**Topic:** Inference types

A city library hosts its own small model, which suggests books on the library's web page. Requests come in short bursts, with many hours without any. Readers wait for the result on the page, but a slow first answer is acceptable. The library doesn't want to pay for idle time.

Which inference option fits BEST?

- A. Real-time inference
- B. Batch inference
- C. Serverless inference
- D. Asynchronous inference

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Serverless inference uses capacity only while requests come, and it suits irregular traffic that can accept a slow first answer. A real-time endpoint costs money while it waits. Batch inference processes a whole data set in one job, not single visitors. Asynchronous inference puts large or slow requests in a queue, while these are small and readers wait for them.

</details>

## Question 2

**Domain:** Fundamentals of GenAI
**Topic:** Token-based pricing

A company pays per token for a model in Amazon Bedrock. Each request contains ten pages of text, although only one page is needed. The company wants to lower the cost of each request.

Which action helps MOST directly?

- A. Send only the page that is needed
- B. Set a higher temperature
- C. Write the instruction in more detail
- D. Send the same request twice and compare

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Input tokens are billed, so less text means a lower cost for each request. Temperature changes how varied the answers are, not the price of a token. A longer instruction adds tokens. Sending the request twice doubles the cost.

</details>

## Question 3

**Domain:** Applications of Foundation Models
**Topic:** Prompt techniques

A team wants a model to sort emails into its own categories. The team writes four sample emails with their correct category into the prompt. It doesn't train the model.

Which technique does the team use?

- A. Zero-shot prompting
- B. Few-shot prompting
- C. Fine-tuning
- D. Continuous pre-training

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Few-shot prompting puts several examples in the prompt. Zero-shot prompting would give no example. Fine-tuning and continuous pre-training both change the model through training, which the team doesn't do.

</details>

## Question 4

**Domain:** Guidelines for Responsible AI
**Topic:** Data set characteristics

A team collects 10,000 photos to train a model that recognises plant diseases. The photos come from trusted institutes and show many regions, seasons and plant types. 9,800 photos show healthy plants, and 200 show sick ones.

Which characteristic of a good data set is missing?

- A. Curated sources
- B. Diversity
- C. Unlabelled data
- D. Balance

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** A balanced data set has enough examples of each class, and here the sick plants are only 2%. The sources are curated, because the photos come from trusted institutes. The data is diverse, because it covers many regions, seasons and plant types. Missing labels aren't a characteristic of a good data set, and the photos are already sorted into healthy and sick.

</details>

## Question 5

**Domain:** Security, Compliance, and Governance for AI Solutions
**Topic:** Governance services

A company keeps training data in several Amazon S3 buckets. It wants to see how the settings of each bucket changed over time. It also wants to check automatically whether each bucket follows a rule that blocks public access.

Which AWS service meets these requirements?

- A. AWS CloudTrail
- B. AWS Config
- C. AWS Artifact
- D. Amazon Macie

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** AWS Config records the settings of resources over time and checks them against rules. CloudTrail records who called an API and when, but it doesn't check settings against rules. Artifact offers compliance reports about AWS itself. Macie finds sensitive data in Amazon S3, and doesn't keep a history of all bucket settings.

</details>
