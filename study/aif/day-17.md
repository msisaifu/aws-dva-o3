# Day 17: Customisation trade-offs and AI agents in business

**Domain:** Applications of Foundation Models (28%)

A foundation model is a generalist. There are five ways to make it fit your business, from a better prompt to a model of your own. The exam gives you a need and a budget, and asks for the right step. The second topic today is the AI agent: a model that doesn't only answer, but also acts.

## Objectives

- [ ] Put the five customisation approaches in order of cost and effort
- [ ] Say which approaches change the model and which don't
- [ ] Choose an approach for a business need
- [ ] Explain what an AI agent is, with three business examples
- [ ] Recognise when a simple workflow is better than an agent

## Core concepts

### Five approaches

Imagine a new employee.

- **In-context learning**: you put a few worked examples on the desk with the task. In a prompt, these are example inputs and outputs. The employee follows the pattern today, and has forgotten it tomorrow.
- **RAG**: you give access to the company's files. Before each answer, the employee looks up the right page.
- **Fine-tuning**: you send the employee on a course. Training on many examples of your task changes the model, and it keeps what it learned.
- **Distillation**: an expert trains a junior for one job. A large **teacher** model produces answers, and a small **student** model learns from them. The student is faster and cheaper to use.
- **Pre-training**: you raise and educate a person from birth. You train a model from the beginning on a huge amount of data.

### Cost and effort

| Approach | Changes the model? | You need | Cost and effort | Choose it when |
| --- | --- | --- | --- | --- |
| **In-context learning** | No | A few examples in the prompt | Lowest | The model can do the task, but needs to see the format or pattern |
| **RAG** | No | Documents and a vector store | Low to medium | Answers need current or private **knowledge**, with sources |
| **Fine-tuning** | Yes | Many good examples, usually labelled | Medium to high | You need a steady **style, format or special task**, and prompts aren't enough |
| **Distillation** | Yes, the student | A good teacher model and typical prompts | Medium to high at first, lower in use | A large model is good enough but too slow or expensive at high volume |
| **Pre-training** | Creates a new one | Huge data, computing power, experts, months | Highest by far | No existing model fits, and you need full control |

Costs come from different places:

- **In-context learning** has no training cost. But the examples are input tokens, and you pay for them in **every request**.
- **RAG** adds the cost of the embeddings, the vector store and longer prompts.
- **Fine-tuning and distillation** cost money for training and for storing your model. When the data or the base model changes, you may have to train again.
- **Pre-training** needs all of this at a very large scale. Very few companies do it.

Amazon Bedrock supports fine-tuning and distillation for certain models, and Knowledge Bases for RAG. For pre-training, use Amazon SageMaker AI. Older material says that a customised model in Bedrock always needs Provisioned Throughput. The current documentation also describes on-demand inference, where you pay per use, for supported models. Day 20 covers how training works.

### How to choose

AWS advises you to start with the least expensive step, and to go further only if it isn't enough.

```flow
Improve the **prompt** and add examples
Does the model lack **knowledge**? Add **RAG**
Is the **behaviour, style or task** still wrong? **Fine-tune**
Good, but too slow or expensive at high volume? **Distil** into a smaller model
No existing model can do it, and budget and data are huge? **Pre-train**
```

The most common question is RAG or fine-tuning:

| | RAG | Fine-tuning |
| --- | --- | --- |
| Adds | Knowledge | Behaviour, style, a skill |
| Data that changes often | Fits well: update the document | Fits badly: train again |
| Can name its sources | Yes | No |
| Example | "What is our current refund rule?" | "Always write in our brand's voice" |

You can combine them: a fine-tuned model can also use RAG.

### AI agents

A chat assistant answers. An **AI agent** works towards a goal. It plans the steps, uses **tools** such as an order system or a calendar, looks at the result, and decides what to do next.

Compare a travel guide book with a travel agent. The book tells you about flights. The agent checks your calendar, compares flights and books one.

Business applications:

- **Customer service**: check an order, change the delivery address and send a confirmation.
- **Insurance claims**: collect missing documents, check the policy and prepare a decision for an employee.
- **IT support**: look at the logs, find the likely cause and open a ticket.
- **Research**: search several sources, compare them and write a summary.

The benefits are less routine work, help at any hour, and tasks that cross several systems. The price is more model calls, so higher cost and longer waiting times. The path is also less predictable, and an agent that acts can do damage. Give it few permissions, set limits, and let a person approve important steps.

On AWS, **Amazon Bedrock AgentCore** is the platform for building and running agents. The older **Amazon Bedrock Agents** is now called Amazon Bedrock Agents Classic. It has been closed to new customers since 30 July 2026, but older courses still teach it. Day 10 covers how agents work, and Day 12 covers the services.

### When a simple workflow is better

In a **workflow**, your code fixes the steps. A model may do one of them, such as summarising. In an **agent**, the model chooses the steps.

| | Workflow | Agent |
| --- | --- | --- |
| Who decides the next step | Your code | The model |
| Fits | Known, repeated steps | Open tasks, where each case is different |
| Predictable and easy to test | More | Less |
| Cost and time per task | Usually lower and steadier | Usually higher, and they vary |
| Example | Invoice arrives, read it, check the total, save it | "Find out why this customer's deliveries are late, and fix it" |

Ask one question: **can I draw all the steps before the work starts?** If yes, use a workflow. If the steps depend on what turns up on the way, consider an agent. Many real systems mix both.

## Exam traps and keywords

| If you see | Think |
| --- | --- |
| "Few examples", "no training", "lowest effort" | In-context learning |
| "Current information", "company documents", "cite sources" | RAG |
| "Consistent tone", "specialised task", "labelled examples" | Fine-tuning |
| "Smaller and cheaper model with similar quality" | Distillation |
| "Teacher" and "student" | Distillation |
| "From scratch", "complete control", "huge data set" | Pre-training |
| "Plans steps and uses tools to reach a goal" | AI agent |
| "Fixed steps, same order every time" | Workflow |

- **Trap: fine-tuning for facts that change.** Each change would need new training. Use RAG.
- **Trap: in-context learning trains the model.** The examples only work inside that request.
- **Trap: pre-training gives the best quality, so choose it.** Cost, time and data rule it out in nearly every scenario.
- **Trap: distillation only compresses a file.** The student is trained on the teacher's answers.
- **Trap: an agent is always more modern, so better.** For fixed steps, a workflow is cheaper and easier to test.

## Hands-on lab

This is a paper exercise. You need about 30 minutes and no AWS account.

- [ ] Draw a ladder with five steps: in-context learning, RAG, fine-tuning, distillation, pre-training.
- [ ] Place each scenario on one step, and write one sentence with your reason. Cover the model answers first.

1. A model sorts emails well, but writes the group names in a different format each time.
2. An assistant must answer from price lists that change every week.
3. A fashion brand wants thousands of texts in its own voice. Long prompts with examples didn't give steady results. It has 5,000 approved texts.
4. A large model answers support questions very well, but costs too much at 10 million requests a month.
5. A research institute wants a model for a rare scientific data type. No existing model handles it, and it has huge data and a large budget.
6. Lawyers want answers about their own contracts, with a link to the clause.
7. A start-up must show a prototype tomorrow that turns meeting notes into a list of tasks.
8. A hospital group needs notes in a strict medical style, and also facts from its current guidelines.

- [ ] Compare with the model answers:

| Scenario | Step | Reason |
| --- | --- | --- |
| 1 | In-context learning | The model can do the task. Two or three examples show the format. |
| 2 | RAG | The knowledge changes often. |
| 3 | Fine-tuning | It is about style, prompts weren't enough, and examples exist. |
| 4 | Distillation | The quality is right, but the cost at high volume isn't. |
| 5 | Pre-training | No model fits, and data and budget are there. |
| 6 | RAG | Private documents and sources are needed. |
| 7 | In-context learning | It is the fastest, with no training. |
| 8 | Fine-tuning and RAG | Style from training, current facts from documents. |

- [ ] For each of these, decide between workflow and agent: (a) translate every new product text and save it, (b) plan a business trip within a budget, from an email request. Model answer: (a) is a workflow, because the steps are always the same. (b) can be an agent, because the steps depend on flights, prices and the calendar. A person approves the booking.
- [ ] Write the scenarios that you got wrong into your error log.

## Flashcards

- Which customisation approach costs the least? :: In-context learning: examples in the prompt, no training.
- Which approaches don't change the model? :: In-context learning and RAG.
- RAG or fine-tuning for facts that change every week? :: RAG.
- RAG or fine-tuning for a steady brand voice? :: Fine-tuning, if better prompts aren't enough.
- What is distillation? :: A small student model learns from the answers of a large teacher model.
- When does distillation pay off? :: When a large model is good but too slow or expensive at high volume.
- When is pre-training justified? :: When no existing model fits, and there is huge data, budget and a need for full control.
- What is the hidden cost of in-context learning? :: The examples are input tokens in every request.
- What makes an AI agent different from a chat assistant? :: It plans steps and uses tools to reach a goal.
- When is a workflow better than an agent? :: When all steps are known in advance.
- Which AWS platform is current for building and running agents? :: Amazon Bedrock AgentCore.

## Sources

- [Exam guide: domain 3](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/ai-practitioner-01-domain3.html)
- [Generative AI Lens: when to customise models](https://docs.aws.amazon.com/wellarchitected/latest/generative-ai-lens/genops05-bp01.html)
- [Generative AI Lens: agentic AI](https://docs.aws.amazon.com/wellarchitected/latest/generative-ai-lens/agentic-ai.html)
- [Comparing RAG and fine-tuning](https://docs.aws.amazon.com/prescriptive-guidance/latest/retrieval-augmented-generation-options/rag-vs-fine-tuning.html)
- [Model customisation in Bedrock](https://docs.aws.amazon.com/bedrock/latest/userguide/custom-models.html)
- [Model distillation](https://docs.aws.amazon.com/bedrock/latest/userguide/model-distillation.html)
- [Inference for a custom model](https://docs.aws.amazon.com/bedrock/latest/userguide/model-customization-use.html)
- [What are AI agents?](https://aws.amazon.com/what-is/ai-agents/)
- [Amazon Bedrock AgentCore](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/what-is-bedrock-agentcore.html)
- [Bedrock Agents Classic maintenance mode](https://docs.aws.amazon.com/bedrock/latest/userguide/agents-classic-maintenance-mode.html)

## Question 1

**Domain:** Applications of Foundation Models
**Topic:** Fine-tuning

A bank wants a foundation model to write letters in its own strict style. Detailed prompts with several examples still give uneven results. The bank has 8,000 approved letters with the request that led to each one. The style rarely changes.

Which approach should the bank choose?

- A. Pre-training a new model
- B. Fine-tuning an existing model
- C. Raising the temperature
- D. Building a knowledge graph

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The bank needs steady behaviour, prompts weren't enough, and it has many labelled examples, so fine-tuning fits. Pre-training would cost far more, although existing models can already write letters. A higher temperature makes results less even. A knowledge graph stores facts and relationships, not a writing style.

</details>

## Question 2

**Domain:** Applications of Foundation Models
**Topic:** Cost trade-offs

A team wants a foundation model to return addresses in one fixed format. The model already recognises addresses correctly. The team has five good examples and wants the LOWEST cost and effort.

Which approach should the team try first?

- A. In-context learning
- B. Fine-tuning
- C. Model distillation
- D. Pre-training

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The model can do the task and only needs to see the format, so a few examples in the prompt are enough and need no training. The other three approaches all train a model, which costs more money and time and usually needs far more than five examples.

</details>

## Question 3

**Domain:** Applications of Foundation Models
**Topic:** Distillation

A company answers 20 million simple support questions a month with a large foundation model. The quality is excellent, but the answers are slow and expensive. The company wants a faster, cheaper model with similar quality for this one task.

Which approach is designed for this need?

- A. Retrieval Augmented Generation
- B. Pre-training
- C. Model distillation
- D. In-context learning

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Distillation transfers the large model's ability for a specific task to a smaller model, which is faster and cheaper to run. RAG adds knowledge, but the large model would still answer. Pre-training starts from nothing at the highest cost. In-context learning makes the prompts longer, so each request would cost more.

</details>

## Question 4

**Domain:** Applications of Foundation Models
**Topic:** AI agents

Which task is the BEST fit for an AI agent instead of a fixed workflow?

- A. Translate each new article into French and save it
- B. Send the same reminder to all customers on the first day of the month
- C. Add up the amounts in a table every night
- D. Find out why an order is late, using several systems, and arrange a solution

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** The cause differs from case to case, so the next step depends on what has been found, and several tools are needed. That is where an agent helps. Translation and saving, the monthly reminder and the nightly sum always follow the same steps, so fixed code is cheaper and more predictable.

</details>

## Question 5

**Domain:** Applications of Foundation Models
**Topic:** Customisation approaches

A company wants to adapt the answers of a foundation model without changing the model itself.

Which TWO approaches meet this requirement? (Select TWO.)

- A. Fine-tuning
- B. Retrieval Augmented Generation
- C. Pre-training
- D. Model distillation
- E. In-context learning

<details>
<summary>Answer</summary>

**Answer:** B, E

**Explanation:** Both approaches only change what is in the prompt: retrieved passages or examples. Fine-tuning adjusts the model itself. Pre-training creates a new model, and distillation trains a smaller one.

</details>
