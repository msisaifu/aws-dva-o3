# Day 25: Transparent and explainable models

**Domain:** Guidelines for Responsible AI (14%)

A customer asks, "Why was my loan refused?" If nobody in the bank can answer, there is a problem, even if the decision was right. Today you learn how open a model can be, which tools document and test it, and what you give up to get a clearer explanation.

## Objectives

- [ ] Tell transparency, interpretability and explainability apart
- [ ] Compare an explainable model with an opaque one
- [ ] Choose between SageMaker Model Cards, AWS AI Service Cards and Amazon Bedrock Model Evaluation
- [ ] Explain the trade-offs with performance and with safety
- [ ] Apply human-centred design to an AI decision

## Core concepts

### Three words that sound alike

| Term | Question it answers | Example |
| --- | --- | --- |
| **Transparency** | What is this system, and how was it made? | A bank says that it uses AI, on which data, and with which limits |
| **Interpretability** | Can a person follow how the model works inside? | A short decision tree on one page |
| **Explainability** | Why did it give this result, in words that people understand? | "Refused mainly because of two missed payments" |

An interpretable model explains itself. For a complex model, you add an explanation from outside, after the decision. A common method is **feature attribution**: it estimates how much each input pushed the result up or down. **SHAP** is a well-known tool for this. Amazon SageMaker Clarify uses it too, but Clarify is closed to new customers (Day 24).

### Explainable and opaque models

An **opaque** model is often called a black box: you see the input and output, but not a reason that you can follow.

| | Transparent and explainable | Opaque |
| --- | --- | --- |
| Typical examples | Linear regression, small decision tree | Deep neural network, large language model |
| How it decides | A person can follow the steps | Millions or billions of values work together |
| Strength | Easy to check, correct and defend | Handles images, language and complex patterns |
| Weakness | May miss complex patterns | Hard to find the reason for a mistake |
| Good fit | Loans, insurance, medicine, regulated decisions | Translation, image search, drafting text |

When a decision strongly affects a person, or a regulator asks for reasons, prefer the simplest model that meets the goal.

Be careful with an LLM that explains itself. Its explanation is also generated text. It sounds reasonable, but it isn't proof of how the answer came about.

### Tools for transparency

| Tool or source | What it tells you |
| --- | --- |
| **Amazon SageMaker Model Cards** | Your own record of a model: intended use, risk rating, training details, evaluation results and considerations |
| **AWS AI Service Cards** | AWS's documents about its own AI services: intended use, limitations and design choices |
| **Amazon Bedrock Model Evaluation** | How a model performs on your task, measured with metrics, a judge model or people |
| **Open-source models** | The model can be inspected and tested. How much is published differs. |
| **Data information** | Where the training data came from, and what is missing |
| **Licence** | What you may do with the model: commercial use, changes, sharing |

Details worth remembering about **SageMaker Model Cards**:

- You can rate the risk as unknown, low, medium or high.
- Each edit creates a new version, except a change of the approval status. So there is a history for auditors.
- You can export a card as a PDF.
- A model card **documents**. It doesn't test the model, remove bias or block anything.

**Open source doesn't mean fully transparent.** Some models publish only their weights, not the training data. Even with everything published, a huge model stays hard to interpret. And "open" doesn't mean "free for any use": read the licence.

### Trade-offs

**Interpretability and performance.** Simple models are easier to follow, but complex ones often achieve better results on complex problems. This isn't a law. On a simple problem with table data, a simple model may be just as good. So start simple, measure, and accept more complexity only if the gain is worth it:

```flow
Test a **simple, interpretable** model first
Does it meet the goal?
Yes: use it | No: test a more complex model
For the complex model: add explanations, more testing and human review
**Document** the choice and its limits in a model card
```

**Safety and transparency.** Openness builds trust, and outside experts can find faults. But too much detail helps attackers: exact filter rules show how to get around them, and details of the training data may expose private information. A good middle way is to publish the purpose, limits, test results and a contact, while keeping security details and personal data private.

You can measure both sides. Measure performance with metrics such as accuracy. For interpretability, test whether people can predict or correctly retell what the model does.

### Human-centred design for explainable AI

Human-centred design starts with the person who receives the decision, not with the model.

- **Say that AI is involved**, and show when content is generated.
- **Explain the decision for the reader.** A customer needs the main reasons and the next step. An auditor needs data, versions and metrics.
- **Show uncertainty.** "Low confidence, please check" is more honest than one firm answer.
- **Collect feedback.** A thumbs-up button, a correction or a complaint form shows where the system fails. Somebody must read it and act.
- **Offer a way out.** People can question a decision and reach a person who can change it.

Compare: "Application refused. Code 14." and "Refused by an automated check, mainly because two payments were late this year. You can ask for a review by a person."

## Exam traps and keywords

| If you see | Think |
| --- | --- |
| "Document the intended use and risk rating" | SageMaker Model Cards |
| "Limits of an AWS AI service, described by AWS" | AWS AI Service Cards |
| "Compare models before choosing" | Amazon Bedrock Model Evaluation |
| "A regulator wants the reason for each decision" | Explainable model |
| "Black box" | Opaque model, such as a deep neural network |
| "Which inputs influenced the prediction" | Feature attribution, SHAP |
| "Users can report wrong answers" | User-feedback mechanism, human-centred design |
| "May we use this model commercially?" | Licence |

- **Trap: a model card makes a model explainable.** It makes the project transparent. The model stays as opaque as before.
- **Trap: Model Cards and AI Service Cards are the same.** You write the first about your models. AWS writes the second about its services.
- **Trap: the most accurate model is always best.** In a regulated decision, the need for an explanation can decide.
- **Trap: more transparency is always safer.** Some details help attackers.

## Hands-on lab

This is an exercise on paper. An imaginary bank, Riverbank, has a model that recommends whether to approve personal loans up to AU$20,000. A bank employee makes the final decision. In tests, the model was 91% accurate for applicants over 25, and 78% accurate for applicants under 25.

- [ ] Copy this model card and fill it in before you read the model answer: purpose, not intended for, risk rating, data, results, known limits, human control, feedback and next review.
- [ ] Decide which model type you would choose for this bank, and write the reason in one sentence.
- [ ] Write a refusal message for a customer in no more than three sentences.
- [ ] Mark which parts of the card you would publish, and which you would keep internal.
- [ ] Compare your card with this model answer:

| Field | Model answer |
| --- | --- |
| Purpose | Recommend approval or refusal of personal loans up to AU$20,000 |
| Not intended for | Business loans, home loans, or decisions without an employee |
| Risk rating | High, because the decision strongly affects people |
| Data | The bank's own past loans. Few applicants under 25. |
| Results | Accuracy of 91% over 25, and 78% under 25 |
| Known limits | Less reliable for young applicants. An employee must check all of these cases. |
| Human control | An employee decides, sees the main reasons and can overrule the model |
| Feedback | Customers can request a review. The team reads the results each month. |
| Next review | In three months, or earlier if the results change |

- [ ] Check your other answers. A simple, interpretable model fits, because customers and regulators will ask for reasons. Purpose, limits and the right to a review can be published. Customer data and fraud rules stay internal.

## Flashcards

- What is transparency? :: Openness about what a system is, how it was made, and its limits.
- What is explainability? :: Being able to give an understandable reason for a result.
- Name a model type that is easy to interpret. :: Linear regression or a small decision tree.
- Name a model type that is opaque. :: A deep neural network, such as a large language model.
- What does a SageMaker Model Card record? :: Intended use, risk rating, training details, evaluation results and considerations.
- Who writes AWS AI Service Cards, and about what? :: AWS, about its own AI services.
- Which tool compares foundation models on your task? :: Amazon Bedrock Model Evaluation.
- What is the trade-off between interpretability and performance? :: Simple models are easier to follow, but complex ones often do better on complex problems.
- Why can too much transparency reduce safety? :: Details of filters or data can help attackers or expose private information.
- Name three principles of human-centred design for AI. :: Say that AI is involved, explain decisions for the reader, and collect feedback.
- Does open source mean that a model is easy to interpret? :: No. A large open model is still hard to follow, and its data may be unpublished.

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

A company builds its own models with Amazon SageMaker AI. Auditors ask for one place that records the intended use, risk rating and evaluation results of each model.

Which feature meets this requirement?

- A. AWS AI Service Cards
- B. Amazon Bedrock Guardrails
- C. Amazon SageMaker JumpStart
- D. Amazon SageMaker Model Cards

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** SageMaker Model Cards record intended use, risk rating and evaluation results, and keep versions for audits. AI Service Cards are written by AWS about AWS services, not about the company's models. Guardrails filter content at runtime. JumpStart offers existing models to deploy.

</details>

## Question 2

**Domain:** Guidelines for Responsible AI
**Topic:** Explainable models

A lender must tell each applicant the exact factors behind a decision. Tests show that a small decision tree and a deep neural network both meet the accuracy target.

Which model should the lender choose?

- A. The neural network, because it has more parameters
- B. The decision tree, because a person can follow its steps
- C. The neural network, because its decisions can't be questioned
- D. Either one, because a model card explains each decision

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Both models are accurate enough, so the need for a clear reason decides, and a small decision tree can be read step by step. More parameters make a model harder to follow. A decision that can't be questioned is the opposite of what is required. A model card describes a model as a whole, not each decision.

</details>

## Question 3

**Domain:** Guidelines for Responsible AI
**Topic:** Safety and transparency

A company wants to be open about its public chatbot. It plans a web page about the system.

Which information should the company keep internal to protect safety?

- A. The exact filter rules and the phrases that get past them
- B. The purpose of the chatbot
- C. The fact that answers are generated by AI
- D. The known limits of the chatbot

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Exact filter rules and their gaps would show attackers how to get around the protection. The purpose, the use of AI and the known limits help users to decide how far to trust the chatbot, and they give an attacker little help.

</details>

## Question 4

**Domain:** Guidelines for Responsible AI
**Topic:** Human-centred design

An employee portal uses AI to suggest training courses. Staff say that they don't know why a course is suggested, and that they can't tell anyone when a suggestion is wrong.

Which change follows human-centred design for explainable AI?

- A. Replace the model with a larger one
- B. Hide suggestions that have low confidence, without a notice
- C. Show a short reason beside each suggestion and add a feedback button
- D. Publish the source code of the portal to all staff

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** A short reason makes the decision understandable, and a feedback button lets users report mistakes. Those are the two missing parts. A larger model gives neither. Hiding suggestions silently makes the system less transparent. Source code doesn't explain a suggestion to most employees.

</details>

## Question 5

**Domain:** Guidelines for Responsible AI
**Topic:** Transparency of open models

A team wants to use an open-source language model in a commercial product. It wants to understand the model's origin and its suitability.

Which TWO steps help the team? (Select TWO.)

- A. Assume that open source permits any use
- B. Read the licence and the published information about the training data
- C. Ask the model whether it is safe
- D. Evaluate the model on examples from the team's own task
- E. Choose the model with the most downloads

<details>
<summary>Answer</summary>

**Answer:** B, D

**Explanation:** The licence says whether commercial use is allowed, and the data information shows the model's origin. An evaluation on the team's own examples shows suitability. Open licences can restrict use. A model's statement about itself is only generated text. The number of downloads says little about origin or fit.

</details>
