# AWS Certified AI Practitioner (AIF-C01)

**30-day preparation roadmap**

- **Duration:** 30 days
- **Recommended effort:** 60–90 minutes a day, a little more on lab days
- **Target:** Sit the exam after Day 30, or use Day 30 as the final readiness checkpoint
- **Assumption:** You know basic AWS concepts. No machine learning experience is needed.

## Exam target

This roadmap follows version 1.2 of the official AIF-C01 exam guide, published on 29 October 2026. The exam is foundational: it tests whether you can explain AI ideas, choose a suitable AWS service or technique, and use AI responsibly and securely. It doesn't test whether you can build models.

The exam has 65 questions: 50 scored and 15 unscored. The time limit is 90 minutes. The passing score is 700 on a scale of 100–1,000. Questions are multiple choice or multiple response. There is no penalty for guessing, so answer every question. The price is USD 100, before tax and currency conversion.

| Domain | Weight | Days |
| --- | ---: | --- |
| 1. Fundamentals of AI and ML | 20% | 2–7 |
| 2. Fundamentals of GenAI | 24% | 8–13 |
| 3. Applications of Foundation Models | 28% | 15–21 |
| 4. Guidelines for Responsible AI | 14% | 23–25 |
| 5. Security, Compliance, and Governance for AI Solutions | 14% | 26–28 |

**Out of scope for the exam:** writing models or algorithms, data and feature engineering, hyperparameter tuning, building ML pipelines, mathematical analysis of models, and implementing security or governance programs. Learn what these are and when they are used, not how to do them.

## What you can reuse from DVA-C03

IAM, encryption, VPC endpoints, CloudTrail and Bedrock basics come up in both exams. DVA-C03 asks how to build and debug. AIF-C01 asks what a service or technique is for, and which one fits a business need.

## How to study each day

1. Learn for 30–45 minutes: read the lesson.
2. Practise for 20–40 minutes: do the exercise or the CLI lab.
3. Recall for 10 minutes: explain the day's terms aloud, without notes.
4. Answer the practice questions, and write down why each wrong option is wrong.

Use a learning account with a budget alert. The labs use pay-per-use services only. Each lab ends with a clean-up.

## CLI labs

The code is in AWS CLI commands, Python and Node.js.

| Lab | What you do | Days |
| --- | --- | --- |
| `aif-ai-services` | Call the ready-made AI services on one customer message | 5 |
| `aif-evaluation` | Work out model metrics by hand and in code, compare groups, and score text | 7, 21, 24 |
| `aif-prompts` | Tokens, inference parameters, prompt techniques and prompt versions | 9, 15, 18, 19 |
| `aif-rag` | Chunks, embeddings, similarity search and grounded answers | 8, 16 |
| `aif-guardrails` | Guardrails, grounding checks, least privilege and audit logs | 23, 26, 27 |

The existing DVA-C03 lab `bedrock` builds a small agent with tools. Use it as an extra for Day 10.

## Week 1 — Fundamentals of AI and ML

> **Goal:** Use the vocabulary correctly, recognise when AI fits a problem, and name the right ready-made service.

### Day 1 — The exam, your plan and the AWS basics behind AI

**Study:**

- The exam format, the five domains, question types, scoring and what is out of scope.
- The AWS basics that the exam expects: Regions and Availability Zones, the shared responsibility model, IAM users, roles and policies, and the pricing models (pay per use, commitments).
- The core services that AI solutions use: Amazon EC2, Amazon S3, AWS Lambda, Amazon Bedrock and Amazon SageMaker AI, and what each is for.
- AWS Budgets and AWS Cost Explorer.

**Exercise:**

- Make an error log and a glossary page. Set a budget alert. Rate yourself from 1 to 5 on each task statement of the exam guide.

> **Checkpoint:** You can say in one sentence what each of the five domains is about.

### Day 2 — AI terms and how they fit together

**Study:**

- AI, machine learning, deep learning, neural networks, generative AI and agentic AI: definitions, how they nest, and how they differ.
- Computer vision, natural language processing (NLP), large language models (LLMs).
- Model, algorithm, training and inferencing; bias, fairness and fit.

**Exercise:**

- Sort ten everyday products into AI, ML, deep learning, GenAI or agentic AI, and give a reason for each.

### Day 3 — Data, learning types and inference types

**Study:**

- Data types: labelled and unlabelled, structured and unstructured, tabular, time-series, image and text.
- Supervised, unsupervised and reinforcement learning, and which data each needs.
- Inference types: batch, real-time, asynchronous and serverless, and when to choose each.

**Exercise:**

- For eight scenarios, name the data type, the learning type and the inference type.

### Day 4 — When to use AI, and when not to

**Study:**

- Where AI adds value: decision support, scalability and automation.
- When AI is the wrong choice: cost against benefit, or a need for an exact, deterministic result.
- Techniques: regression, classification and clustering.
- Real applications: computer vision, NLP, speech recognition, recommendations, fraud detection, forecasting, knowledge bases and agentic AI.
- Traditional ML or a foundation model: regulation, explainability and operational constraints.

**Exercise:**

- Write a one-page decision guide: rule, traditional ML or foundation model?

### Day 5 — Ready-made AI services on AWS

**Study:**

- Amazon Comprehend, Amazon Translate, Amazon Transcribe, Amazon Polly, Amazon Lex, Amazon Rekognition, Amazon Textract and Amazon Personalize: input, output and typical use.
- Pairs that the exam mixes up: Transcribe and Polly, Textract and Rekognition, Lex and Comprehend.
- A ready-made service, Amazon SageMaker AI or Amazon Bedrock: which level of control do you need?

**Lab:**

- `aif-ai-services`

### Day 6 — The ML lifecycle, SageMaker AI and MLOps

**Study:**

- The parts of an ML pipeline: business goal, data collection, exploratory analysis, pre-processing, feature engineering, training, tuning, evaluation, deployment and monitoring.
- Where models come from: open-source pre-trained models and custom models. How they run in production: a managed API service or a self-hosted API.
- The AWS service for each stage: Amazon SageMaker AI and its features, Amazon Bedrock, Amazon Quick and Kiro. Data services at recognition level: AWS Glue, AWS Glue DataBrew, Amazon EMR, AWS Lake Formation, Amazon Redshift and AWS Data Exchange.
- MLOps: experimentation, repeatable processes, scalable systems, technical debt, production readiness, model monitoring and re-training.

**Exercise:**

- Draw the pipeline for a demand forecast, and write one AWS service beside each stage.

### Day 7 — Model metrics, business metrics and week 1 review

**Study:**

- The confusion matrix, accuracy, precision, recall and F1 score, and which one matters when.
- Overfitting and underfitting, as seen in the metrics.
- Business metrics: cost per user, development cost, customer feedback and return on investment (ROI).
- A recall sheet for Domain 1.

**Lab:**

- `aif-evaluation`, Levels 1 to 3: classification metrics

> **Week 1 target:** You can choose between a rule, a ready-made AI service, SageMaker AI and Bedrock for any simple scenario.

## Week 2 — Fundamentals of GenAI

> **Goal:** Explain how generative AI works, what it is good and bad at, and what AWS offers to build with it.

### Day 8 — How generative AI works

**Study:**

- Tokens, chunking, embeddings and vectors.
- Transformer-based LLMs, foundation models, multi-modal models and diffusion models.
- Why the same prompt can give different answers.

**Lab:**

- `aif-rag`, Levels 1 to 3: tokens, embeddings and similarity

### Day 9 — GenAI use cases, the foundation model lifecycle and token pricing

**Study:**

- Use cases: image, video and audio generation, summarisation, AI assistants, translation, code generation, customer service agents, search and recommendations.
- The foundation model lifecycle: data selection, model selection, pre-training, fine-tuning, evaluation, deployment and feedback.
- Token-based pricing, and how tokens affect cost and response time.

**Lab:**

- `aif-prompts`, Level 1: tokens and cost

### Day 10 — Context engineering and agentic AI

**Study:**

- Context engineering: what goes into the context window, and why it matters.
- Agentic AI: what an agent is, tool use, memory management and workflow orchestration.
- Multi-agent patterns and communication between agents.
- Model Context Protocol (MCP) for connecting agents to external systems.

**Exercise:**

- Design an agent for a travel desk on paper: its goal, tools, memory, limits and the step that needs a human. Optional extra: the `bedrock` lab.

### Day 11 — Strengths, limits, model choice and business value

**Study:**

- Advantages: adaptability, responsiveness, conversational ability and content generation.
- Disadvantages: hallucinations, limited interpretability, inaccuracy and non-determinism.
- Model selection factors: model type, performance, capabilities, constraints, compliance, cost, latency and complexity.
- Business value: cross-domain performance, ROI, efficiency, conversion rate, average revenue per user, accuracy and customer lifetime value.

**Exercise:**

- Score three model types for one use case in a table, and choose one with a reason.

### Day 12 — AWS services for generative AI

**Study:**

- Amazon Bedrock and its main features, Amazon Nova models, Amazon SageMaker AI and SageMaker JumpStart.
- Amazon Quick, Kiro, AWS Transform, Strands Agents and Amazon Bedrock AgentCore.
- The advantages of AWS GenAI services: accessibility, a lower barrier to entry, efficiency, cost-effectiveness, speed to market and meeting business objectives.

**Exercise:**

- Match twelve needs to a service, then explain the ones you hesitated over.

### Day 13 — Infrastructure and cost trade-offs

**Study:**

- What AWS infrastructure adds: security, compliance, responsibility and safety.
- Cost trade-offs: responsiveness, availability, redundancy, performance, regional coverage, token-based pricing, provisioned throughput, batch and custom models.
- Cross-Region inference and where data is processed.

**Exercise:**

- Estimate the monthly cost of a chat assistant on paper, then change one factor at a time.

### Day 14 — Week 2 review: Domains 1 and 2

- Rebuild the recall sheets for Domains 1 and 2 from memory.
- Compare the services and terms that are easy to mix up.
- Repeat every practice question you missed, and explain the reason for each miss.

> **Week 2 target:** At least 70% on a sample of the practice questions of Days 1–13, answered again without notes.

## Week 3 — Applications of Foundation Models

> **Goal:** Choose a model, a prompt technique, a customisation method and an evaluation method for a business need. This is the largest domain.

### Day 15 — Choosing a foundation model and inference parameters

**Study:**

- Selection criteria: cost, modality, latency, multilingual support, model size, complexity, customisation, input and output length, and prompt caching.
- Inference parameters: temperature, top P, top K, maximum output length and stop sequences, and their effect.

**Lab:**

- `aif-prompts`, Level 2: inference parameters

### Day 16 — Retrieval Augmented Generation (RAG) and vector stores

**Study:**

- What RAG is, the steps from document to answer, and its business uses.
- Amazon Bedrock Knowledge Bases.
- Where vectors can be stored: Amazon OpenSearch Service, Amazon Aurora, Amazon Neptune and Amazon RDS for PostgreSQL.

**Lab:**

- `aif-rag`, Levels 4 to 7: chunks, search and grounded answers

### Day 17 — Customisation trade-offs and AI agents in business

**Study:**

- The cost and effort of in-context learning, RAG, fine-tuning, distillation and pre-training, and when to choose each.
- AI agents: what they are, business applications, and when a simple workflow is better.

**Exercise:**

- Place eight scenarios on the ladder from prompt to pre-training.

### Day 18 — Prompt engineering techniques

**Study:**

- The parts of a prompt: instruction, context, input data and output format. Negative prompts.
- Zero-shot, single-shot, few-shot and chain-of-thought prompting, and prompt templates.
- Best practices: experimentation, guardrails, discovery, being specific and concise, using multiple comments, and how they improve quality.

**Lab:**

- `aif-prompts`, Levels 3 and 4: techniques, negative prompts and templates

### Day 19 — Prompt risks and prompt management

**Study:**

- Exposure, poisoning, hijacking and jailbreaking: what each is, with one example and one defence.
- Prompt versions and management with Amazon Bedrock Prompt Management.

**Lab:**

- `aif-prompts`, Levels 5 and 6: prompt versions and hijacking

### Day 20 — Training and fine-tuning foundation models

**Study:**

- Pre-training, fine-tuning, continuous pre-training and distillation.
- Fine-tuning methods: instruction tuning, domain adaptation, transfer learning and continuous pre-training.
- Preparing data: curation, governance, size, labelling, representativeness and reinforcement learning from human feedback (RLHF).

**Exercise:**

- Write six good training examples for one task, and mark what could make the data set unfair or unusable.

### Day 21 — Evaluating foundation models and their applications

**Study:**

- Approaches: human-in-the-loop, benchmark data sets and Amazon Bedrock Model Evaluation.
- Metrics: ROUGE, BLEU, BERTScore and LLM-as-a-judge.
- Evaluating applications: RAG, agents and workflows.
- Does the model meet the business goal? Productivity, user engagement, task engineering, task completion rate, user satisfaction and cost per interaction.

**Lab:**

- `aif-evaluation`, Levels 5 to 8: text metrics, judging and business value

### Day 22 — Week 3 review: Domain 3

- Rebuild the Domain 3 recall sheet from memory: model choice, RAG, prompts, customisation and evaluation.
- Work through mixed scenarios that combine two topics.
- Repeat the missed practice questions of Days 15–21.

> **Week 3 target:** At least 75% on the practice questions of Domain 3, answered again without notes.

## Week 4 — Responsible AI, security and governance

> **Goal:** Recognise the risk in a scenario and choose the tool or practice that reduces it.

### Day 23 — Responsible AI: features, data sets, bias and variance

**Study:**

- Features of responsible AI: fairness and bias, inclusivity, robustness, safety and veracity.
- Good data sets: inclusivity, diversity, curated sources and balance.
- Bias and variance: effects on groups of people, inaccuracy, overfitting and underfitting.
- Amazon Bedrock Guardrails as a responsible AI tool.

**Lab:**

- `aif-guardrails`, Levels 1 and 2: content and topics

### Day 24 — Responsible AI: risks, model choice and detection tools

**Study:**

- Legal risks of GenAI: intellectual property claims, biased outputs, loss of customer trust, end-user risk and hallucinations.
- Responsible model selection: environmental considerations and sustainability.
- Detecting and monitoring bias, trustworthiness and truthfulness: label quality analysis, human audits and subgroup analysis. The AWS tools for this, and their current status.

**Lab:**

- `aif-evaluation`, Level 4: comparing groups

### Day 25 — Transparent and explainable models

**Study:**

- Transparent and explainable models compared with opaque ones.
- Tools: SageMaker Model Cards, Amazon Bedrock Model Evaluation, open-source models, and data and licence information.
- Trade-offs between safety and transparency, and between interpretability and performance.
- Human-centred design for explainable AI: user feedback and transparent decisions.

**Exercise:**

- Fill in a one-page model card for an imaginary loan model.

### Day 26 — Securing AI systems on AWS

**Study:**

- IAM roles, policies and permissions, encryption with AWS KMS, Amazon Macie, AWS PrivateLink, AWS Secrets Manager and the shared responsibility model for AI.
- Amazon Bedrock AgentCore Identity and Policy in AgentCore, and Amazon Bedrock Guardrails.
- Encryption at rest and in transit, infrastructure protection, and audit trails and logs for AI interactions.

**Lab:**

- `aif-guardrails`, Levels 3, 5 and 6: personal data, permissions and logs

### Day 27 — AI threats, trustworthy data and grounded answers

**Study:**

- Application security, threat detection, vulnerability management, prompt injection, data leakage prevention, toxicity, and output filtering and validation.
- Secure data engineering: data quality, privacy-enhancing technologies, access control and integrity.
- Source citation and data origins: lineage, cataloguing and SageMaker Model Cards.
- Detecting hallucinations: grounding with RAG, output validation and confidence scores.

**Lab:**

- `aif-guardrails`, Level 4: grounding, with another look at Level 3

### Day 28 — Governance and compliance

**Study:**

- AWS Config, Amazon Inspector, AWS Artifact, AWS CloudTrail, AWS Trusted Advisor and the AWS Well-Architected Tool: which question each answers.
- Data governance: lifecycles, logging, residency, monitoring, observation and retention.
- Governance processes: policies, review cadence and strategies, the Generative AI Security Scoping Matrix, transparency standards and team training.

**Exercise:**

- Place five applications in the Generative AI Security Scoping Matrix, and write what you must secure in each.

### Day 29 — Full review and exam strategy

- One comparison sheet for all five domains: services, techniques and metrics that are easy to mix up.
- A method for each question: find the need, the deciding word and the option that doesn't fit.
- A time plan for 65 questions in 90 minutes.
- The official AWS practice question set for AIF-C01, under exam conditions.

### Day 30 — Light review and readiness decision

- A one-page recall sheet for each domain.
- A readiness checklist, with a clear rule for booking or waiting.
- What to prepare for a test centre or an online exam.

> **Ready:** You can explain every term in the exam guide in one or two sentences, and you score at least 80% on questions that you haven't seen before.
