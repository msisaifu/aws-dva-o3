# Day 14: Week 2 review: Domains 1 and 2

**Domain:** Fundamentals of GenAI (24%)

Nothing new today. Domains 1 and 2 together make up 44% of the scored exam. You rebuild both recall sheets from memory, separate the terms that look alike, and find out which topics still need work before Week 3.

## Objectives

- [ ] Rebuild the recall sheets for Domains 1 and 2 without notes
- [ ] Separate the services and terms that are easy to mix up
- [ ] Answer the practice questions of Days 1–13 again, and reach at least 70%
- [ ] Write down the reason for every miss
- [ ] Choose at most three topics to repeat

## Core concepts

### Plan for the day

```flow
**Recall**: fill two blank pages from memory, 10 minutes each
**Check**: compare them with the sheets below, and mark the gaps
**Compare**: cover one column of each table and explain the difference
**Repeat**: answer the practice questions again
**Decide**: 70% or more, go to Week 3 | Below 70%, repeat your three weakest topics first
```

Recalling is harder than reading, and that is why it works. A gap that you find today is a question that you can win in the exam.

### Recall sheet: Domain 1, AI and ML (20%)

| Topic | Remember | Day |
| --- | --- | ---: |
| How the terms nest | AI contains ML, and ML contains deep learning. GenAI is built on deep learning and creates content. Agentic AI plans and acts. | 2 |
| Training and inferencing | Training learns the pattern. Inferencing uses it on new data. | 2 |
| Data | Labelled or unlabelled, structured or unstructured, tabular, time-series, image, text | 3 |
| Learning types | Supervised: labels. Unsupervised: finds groups. Reinforcement: rewards. | 3 |
| Inference types | Real-time, serverless, asynchronous and batch | 3 |
| Techniques | Regression: a number. Classification: a known category. Clustering: unknown groups. | 4 |
| Don't use AI when | An exact result is required, a simple rule is enough, or the cost is higher than the benefit | 4 |
| Ready-made AI services | Transcribe, Polly, Translate, Comprehend, Lex, Rekognition, Textract, Personalize | 5 |
| Lifecycle | Goal, data, features, training, tuning, evaluation, deployment, monitoring, re-training | 6 |
| MLOps | Repeatable, tracked and monitored ML in production | 6 |
| Fit | Overfitting: good on training data, poor on new data. Underfitting: poor on both. | 7 |
| Metrics | A missed case is expensive: recall. A false alarm is expensive: precision. Both matter: F1. | 7 |

### Recall sheet: Domain 2, GenAI (24%)

| Topic | Remember | Day |
| --- | --- | ---: |
| Building blocks | A token is a piece of text, a chunk is a section of a document, and an embedding is a vector that stands for meaning | 8 |
| Models | LLM: text. Multi-modal: several content types. Diffusion: creates images or video. | 8 |
| Lifecycle | Data selection, model selection, pre-training, fine-tuning, evaluation, deployment, feedback | 9 |
| Token pricing | You pay for input and output. Long answers cost more and take longer. | 9 |
| Context engineering | Choose what the model sees: instructions, history, documents, tools, memory | 10 |
| Agents | Goal, tools, memory, orchestration. MCP is the open standard that connects them to external systems. | 10 |
| Strengths | Adaptable, responsive, conversational, creates content | 11 |
| Limits | Hallucination, limited interpretability, inaccuracy, nondeterminism | 11 |
| Business value | ROI, efficiency, conversion rate, average revenue per user, customer lifetime value | 11 |
| AWS services | Use: Quick, Kiro, Transform. Build: Bedrock, AgentCore, Strands. Control: SageMaker AI, JumpStart. | 12 |
| Cost and location | On-demand, batch or Provisioned Throughput. In-Region, geographic or global. | 13 |

### Terms that are easy to mix up

| Pair | The difference |
| --- | --- |
| Classification and clustering | Classification uses categories that you know. Clustering discovers groups. |
| Precision and recall | Precision asks how many alarms were right. Recall asks how many real cases were found. |
| Asynchronous and batch inference | Asynchronous: single large requests wait in a queue. Batch: one job for a whole data set. |
| Real-time and serverless inference | Real-time: always on, for steady traffic. Serverless: for irregular traffic that can accept a slow first answer. |
| Chunking and tokenisation | Chunking cuts a document into sections. Tokenisation cuts text into pieces for the model. |
| Pre-training and fine-tuning | Pre-training builds general knowledge from huge data. Fine-tuning adapts a model with a smaller data set. |
| Hallucination and nondeterminism | The first is false. The second only varies, and each answer may be right. |
| Generative AI and agentic AI | One creates content. The other takes steps towards a goal, with tools. |
| Model metrics and business metrics | Model metrics measure the output. Business metrics measure what the company gains. |

### Services that are easy to mix up

| Pair | The difference |
| --- | --- |
| Transcribe and Polly | Speech to text, and text to speech |
| Textract and Rekognition | Documents and forms, and scenes, objects and faces |
| Lex and Comprehend | Lex holds a conversation. Comprehend analyses existing text. |
| Bedrock and SageMaker AI | Ready foundation models without servers, and full control over your own models |
| Bedrock and Nova | Bedrock is the service. Nova is a family of models in it. |
| Bedrock and JumpStart | Bedrock usually charges by the token. A JumpStart model runs on an endpoint in your account. |
| Strands Agents and AgentCore | A library to write an agent, and a platform to run it |
| Kiro and AWS Transform | Everyday development, and moving or modernising large old systems |
| Quick and Kiro | Business users, and developers |

### Which kind of solution?

```flow
Is there an exact rule, or must the result always be the same?
**Yes**: ordinary code | **No**: the next question
Does a ready-made AI service do the task?
**Yes**: use it, such as Transcribe or Textract | **No**: the next question
Is the task to create, summarise or converse?
**Yes**: a foundation model in Amazon Bedrock | **No**: your own prediction with SageMaker AI
```

This is a guide for simple scenarios. A strict requirement, such as an explanation for every decision, can change the answer.

## Exam traps and keywords

Cover the right column and test yourself.

| If you see | Think |
| --- | --- |
| "Labelled historical data" | Supervised learning |
| "Must find every sick patient" | Recall |
| "Fixed formula, same result every time" | No AI |
| "Extract fields from scanned forms" | Amazon Textract |
| "Search by meaning, not by exact words" | Embeddings |
| "Connect agents to external systems in a standard way" | MCP |
| "Confident but false" | Hallucination |
| "Many foundation models, no servers" | Amazon Bedrock |
| "Not urgent, large volume, lowest cost" | Batch inference |
| "Processing must stay in the EU" | Geographic cross-Region inference |

- **Trap: two options would both work.** Look for the deciding word: LEAST effort, LOWEST cost, "no ML skills", "explain each decision".
- **Trap: the most powerful option.** The exam usually prefers the simplest option that meets every requirement.
- **Trap: an old name.** Amazon Q, Agents for Amazon Bedrock and QuickSight appear in older courses. Day 12 lists what replaced them.

## Hands-on lab

There is no new lab today. Plan about 90 minutes.

- [ ] Take two blank pages. Write "Domain 1" and "Domain 2" at the top, and fill each one from memory in 10 minutes.
- [ ] Compare them with the recall sheets above. Add what was missing in another colour.
- [ ] Cover the right column of both comparison tables. Say each difference aloud in one sentence.
- [ ] Answer two practice questions from each of Days 1–13 again, without notes. Start with the ones you missed the first time. That makes 26 questions, so 70% means at least 19 correct answers. Keep the others for a free half hour.
- [ ] Write every miss in your error log, with one reason:

| Reason | Example | What to do |
| --- | --- | --- |
| Didn't know | You never learned what a diffusion model is | Read that part again and make a flashcard |
| Mixed up | You chose Lex and needed Comprehend | Write one sentence that separates the two |
| Missed a word | You overlooked "without managing servers" | Mark the requirements before you read the options |
| Right by luck | You guessed | Treat it as a miss |

- [ ] Rate yourself again from 1 to 5 on task statements 1.1 to 2.3 of Day 1, and compare.
- [ ] Choose at most three weak topics. Repeat the lesson of each, and then explain it to somebody else or to an empty chair.
- [ ] Solve the small mixed case below, and then check the answer.

**Mixed case.** A model checks 1,000 parts. 100 parts are really faulty. The model reports 50 parts as faulty, and 40 of these really are. The company also wants spoken warnings for its staff, and a chat assistant that explains the repair manual. What are the precision and the recall? Is the model good enough if a faulty part is dangerous? Which AWS services fit the two wishes?

**Model answer.** Precision is 40 ÷ 50 = **80%**. Recall is 40 ÷ 100 = **40%**. The model misses 60 of 100 faulty parts, so it isn't good enough where a miss is dangerous. Amazon Polly turns the warning text into speech. Amazon Bedrock with a knowledge base answers questions from the manual.

> **Checkpoint:** With 70% or more, start Week 3. With less, spend one more day on your three topics. The later domains build on these two.

## Flashcards

- What is the difference between classification and clustering? :: Classification uses known categories and labelled data. Clustering finds unknown groups in unlabelled data.
- When is recall more important than precision? :: When a missed case is worse than a false alarm.
- Which inference type suits large requests that can wait in a queue? :: Asynchronous inference.
- What is overfitting? :: The model is good on training data and poor on new data.
- When should you not use AI? :: When you need an exact result from a known rule, or when the cost is higher than the benefit.
- What is an embedding? :: A vector that represents the meaning of text or other content.
- What does MCP do? :: It connects agents to external tools and data in a standard way.
- Which stage of the foundation model lifecycle uses the most general data? :: Pre-training.
- Amazon Comprehend or Amazon Lex for the mood of reviews? :: Comprehend, because it analyses existing text.
- Strands Agents or AgentCore to run an agent for many users? :: AgentCore.
- Which AWS service offers foundation models from several companies without servers? :: Amazon Bedrock.
- Which pricing suits irregular traffic? :: On-demand, token-based pricing.

## Sources

- [Exam guide: Fundamentals of AI and ML](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/ai-practitioner-01-domain1.html)
- [Exam guide: Fundamentals of GenAI](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/ai-practitioner-01-domain2.html)
- [Exam guide: in-scope services](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/aif-01-in-scope-services.html)
- [SageMaker AI inference options](https://docs.aws.amazon.com/sagemaker/latest/dg/deploy-model-options.html)
- [Choosing a generative AI service](https://docs.aws.amazon.com/decision-guides/latest/generative-ai-on-aws-how-to-choose/guide.html)
- [Cross-Region inference](https://docs.aws.amazon.com/bedrock/latest/userguide/cross-region-inference.html)

## Question 1

**Domain:** Fundamentals of AI and ML
**Topic:** Learning types

A robot in a warehouse tries different routes to the shelves. It receives points for a fast delivery and loses points for a collision. After many attempts, it chooses better routes.

Which type of learning is this?

- A. Supervised learning
- B. Unsupervised learning
- C. Reinforcement learning
- D. Self-supervised learning

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Reinforcement learning improves actions through rewards and penalties. Supervised learning needs examples with the correct answer, and nobody gave the robot correct routes. Unsupervised learning finds patterns or groups in data without labels. Self-supervised learning hides part of the data and predicts it, as in the pre-training of language models.

</details>

## Question 2

**Domain:** Fundamentals of AI and ML
**Topic:** Combining AI services

A museum has thousands of printed letters in Italian, stored as scanned images. It wants the text of each letter in English. The team wants ready-made AWS services and no model training.

Which combination of services meets this need?

- A. Amazon Polly, then Amazon Lex
- B. Amazon Textract, then Amazon Translate
- C. Amazon Transcribe, then Amazon Comprehend
- D. Amazon Rekognition, then Amazon Personalize

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Textract reads the text from the scanned letters, and Translate turns it into English. Polly turns text into speech, and Lex holds conversations. Transcribe needs speech as input, and Comprehend analyses text without translating it. Rekognition analyses images and video, and Personalize recommends items.

</details>

## Question 3

**Domain:** Fundamentals of GenAI
**Topic:** Model types

A small game studio wants to create background pictures. An artist types a short description, such as "a foggy harbour at night", and the model should create a new picture from it.

Which type of model fits this need?

- A. A diffusion model
- B. An embedding model
- C. A regression model
- D. A text-only language model

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Diffusion models create new images or video, often from a text description. An embedding model turns content into vectors that stand for its meaning. A regression model predicts a number. A text-only language model could improve the description, but it can't create the picture.

</details>

## Question 4

**Domain:** Fundamentals of AI and ML
**Topic:** Evaluation metrics

A company's email filter uses a model to move spam to a separate folder. Staff complain that important messages from customers often land there. A little spam in the normal inbox wouldn't bother them.

Which metric should the company improve first?

- A. Recall
- B. Conversion rate
- C. Cost per user
- D. Precision

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Precision shows how many of the messages marked as spam really are spam, so a higher precision means fewer false alarms. Recall shows how much of all the spam the filter finds, and missed spam is a small problem here. Conversion rate and cost per user are business metrics, and they don't show wrongly marked messages.

</details>

## Question 5

**Domain:** Fundamentals of GenAI
**Topic:** Agents on AWS

A travel company wants an AI agent that searches for flights, checks the travel policy and prepares a booking. A developer wants to write the agent with an open-source SDK from AWS. The company then needs a managed platform to run the agent securely for many users.

Which TWO should the company use? (Select TWO.)

- A. AWS Transform
- B. Strands Agents
- C. Amazon Quick
- D. Amazon Polly
- E. Amazon Bedrock AgentCore

<details>
<summary>Answer</summary>

**Answer:** B, E

**Explanation:** Strands Agents is the open-source SDK for writing the agent, and AgentCore is the managed platform that runs it. AWS Transform migrates and modernises existing systems. Quick is a finished assistant for business users, not an SDK or a platform for a company's own agent code. Polly only turns text into speech.

</details>
