# Day 12: AWS services for generative AI

**Domain:** Fundamentals of GenAI (24%)

AWS has many generative AI services, and their names change often. The exam asks a simple question: which one fits this need? Today you learn to sort them by one idea, which is how much you want to build and manage yourself.

## Objectives

- [ ] Say in one sentence what each generative AI service in the exam guide is for
- [ ] Choose between a ready-made assistant, Amazon Bedrock and Amazon SageMaker AI
- [ ] Tell Strands Agents and Amazon Bedrock AgentCore apart
- [ ] Recognise old and new service names
- [ ] Explain six advantages of AWS generative AI services

## Core concepts

### Three levels of control

Think of dinner. You can go to a restaurant, cook with a meal kit, or grow your own vegetables. Each step gives you more control and more work.

```flow
What do you need?
**Use** a finished assistant: Amazon Quick, Kiro, AWS Transform | **Build** an app or agent on ready models: Amazon Bedrock, AgentCore | **Control** the model and its hosting: Amazon SageMaker AI, JumpStart
Choose the most managed option that meets the need
```

### Finished assistants: use them, don't build them

| Service | Who uses it | What it does |
| --- | --- | --- |
| **Amazon Quick** | Business staff | Answers questions from company data, builds dashboards, researches, and automates routine tasks |
| **Kiro** | Software developers | Plans, writes, tests and reviews code with an AI agent |
| **AWS Transform** | Teams that modernise old systems | Helps to migrate and modernise mainframes, VMware and other servers, and .NET applications |

**Amazon Quick** grew out of Amazon QuickSight. The dashboard part is now called Quick Sight and is one feature inside Quick. Others are Quick Flows and Quick Automate for automation, Quick Index for company knowledge, and Quick Research for reports with sources.

**Kiro** works in an editor, on the command line and in the browser. A well-known feature is the **spec**: Kiro first writes down requirements, a design and a task list, and then writes the code.

**AWS Transform** uses AI agents for large projects: it studies the old system, plans the move and helps to carry it out. People approve the critical steps.

> **Names.** The exam guide says *Amazon Quick*. The current user guide says *AWS Quick*, and some AWS pages still say *Amazon Quick Suite*. They are the same service.

### Amazon Bedrock: build on ready models

**Amazon Bedrock** is a fully managed, serverless service. One service gives you foundation models from Amazon and other companies. You don't manage servers. With on-demand use, you pay for the tokens you use, and nothing while the application is idle.

| Bedrock feature | Purpose | More on |
| --- | --- | --- |
| **Knowledge Bases** | Answer from your own documents (RAG) | Day 16 |
| **Guardrails** | Filter harmful content, topics and personal data | Day 23 |
| **Model evaluation** | Compare models on your examples | Day 21 |
| **Prompt management** | Save, version and reuse prompts | Day 19 |
| **Model customisation** | Fine-tune a model with your data, or distil it: teach a smaller model to copy a larger one | Day 20 |
| **Flows** | Link prompts, models and services visually | |

**Amazon Nova** is Amazon's own family of foundation models, and Bedrock offers it. Different Nova models read text, images and video, hold spoken conversations, or create embeddings. The models that created images and video (Nova Canvas and Nova Reel) ended on 30 September 2026. Remember the difference: **Nova is a model family, and Bedrock is the service** through which you call it. In December 2026, Amazon added another model, Amazon Ergo, for coding and agents. The current exam guide doesn't name it.

### Agents: Strands Agents and AgentCore

Day 10 explained what an agent is. Two offerings help you to build one:

| | Strands Agents | Amazon Bedrock AgentCore |
| --- | --- | --- |
| What is it? | An **open-source SDK**, a code library | A **managed AWS platform** |
| What is it for? | Writing the agent's logic: model, prompt and tools | Running the agent securely at scale, and monitoring it |
| Where does it run? | Wherever your code runs | On AWS |
| Does it need the other? | No | No. It works with any framework and any model. |

They fit together well: you write the agent with Strands, and run it on AgentCore.

AgentCore has separate parts that you can use alone or together: **Runtime** runs the agent, **Memory** remembers, **Gateway** turns APIs into tools for agents, **Identity** controls access, **Policy** checks tool calls against rules, and **Observability** shows what the agent did.

> **Older courses** teach *Agents for Amazon Bedrock*. That feature is now called Amazon Bedrock Agents Classic, and it has been closed to new customers since 30 July 2026. For new agents, AWS recommends AgentCore.

### SageMaker AI and JumpStart: control the model

**Amazon SageMaker AI** is for teams that build, train, customise and host models themselves. You choose the instances and have much more control, with more work.

**SageMaker JumpStart** is a hub inside SageMaker AI. It holds pre-trained models that you can evaluate, fine-tune and deploy in a few steps. The model then runs on endpoints in your own account, so you usually pay for the instances while they run, even without requests.

### Bedrock or SageMaker AI?

| Question | Bedrock | SageMaker AI and JumpStart |
| --- | --- | --- |
| Who manages the infrastructure? | AWS | AWS runs the instances that you choose |
| Typical price unit | Tokens | Instance time |
| Control over hosting | Low | High |
| Best for | Adding generative AI to an application quickly | A model that Bedrock doesn't offer, or deep customisation |
| Skills in the team | Application development | Machine learning |

### Why use AWS services for this?

| Advantage | Meaning |
| --- | --- |
| **Accessibility** | Many models are available through an API, without a contract with each company |
| **Lower barrier to entry** | A team without machine learning experts can start |
| **Efficiency** | AWS runs the infrastructure, so your team works on the product |
| **Cost-effectiveness** | Pay for what you use, with no hardware to buy |
| **Speed to market** | A first version in days or weeks, because the model already exists |
| **Meeting business objectives** | Choose or change the model and features to suit the goal |

These advantages don't make every project cheap or good. You still need a clear goal, suitable data and a cost limit.

## Exam traps and keywords

| If you see | Think |
| --- | --- |
| "Several foundation models through an API, no servers" | Amazon Bedrock |
| "Pre-trained models in a hub, deploy to our own endpoint" | SageMaker JumpStart |
| "Train and host our own model with full control" | Amazon SageMaker AI |
| "Business users, dashboards, company data, no code" | Amazon Quick |
| "Developers, code, specs, IDE" | Kiro |
| "Modernise mainframe, VMware or .NET" | AWS Transform |
| "Open-source SDK for building agents" | Strands Agents |
| "Run agents securely at scale, any framework" | Amazon Bedrock AgentCore |
| "Amazon's own foundation models" | Amazon Nova |

- **Trap: Amazon Q in an answer.** Older material names Amazon Q Business and Amazon Q Developer. Q Business is closed to new customers, and AWS points to Quick. Q Developer closed to new sign-ups, its IDE plugins end on 30 April 2027, and AWS points to Kiro.
- **Trap: AgentCore only works with Strands or Bedrock models.** It works with any framework and any model.
- **Trap: Kiro and Transform are the same.** Kiro helps with everyday development. Transform moves and modernises large existing systems.
- **Trap: JumpStart is a separate model provider.** It is a feature of SageMaker AI.

## Hands-on lab

This is a paper exercise of about 25 minutes.

- [ ] Cover the model answer below.
- [ ] Write one service or feature beside each of these twelve needs:

| No. | Need |
| ---: | --- |
| 1 | A web app calls foundation models from several companies, and nobody wants to manage servers |
| 2 | A sales manager asks questions about company data and gets a dashboard |
| 3 | A developer wants an AI agent to turn requirements into a plan and code |
| 4 | A bank wants to modernise its mainframe applications |
| 5 | A developer wants an open-source library to write an agent in Python |
| 6 | An agent is ready, and must run securely for thousands of users, with memory and monitoring |
| 7 | Data scientists want to train their own model and control its hosting |
| 8 | A team wants to browse pre-trained models and deploy one to its own endpoint |
| 9 | An app needs Amazon's own multi-modal model |
| 10 | A chat assistant must answer from the company's own documents |
| 11 | A chat assistant must not discuss investment advice |
| 12 | A team wants to compare two models on its own examples before choosing |

- [ ] Compare your answers. Mark the ones you got wrong, and also the ones you hesitated over.
- [ ] For each marked one, write a sentence of this form: "It is ___ and not ___, because ___."
- [ ] Add the marked services to your error log.

**Model answer**

| No. | Service | Deciding words |
| ---: | --- | --- |
| 1 | Amazon Bedrock | Several companies' models, no servers |
| 2 | Amazon Quick | Business user, company data, dashboard |
| 3 | Kiro | Developer, plan and code |
| 4 | AWS Transform | Modernise, mainframe |
| 5 | Strands Agents | Open-source library |
| 6 | Amazon Bedrock AgentCore | Run, secure, scale, memory, monitoring |
| 7 | Amazon SageMaker AI | Train, control hosting |
| 8 | SageMaker JumpStart | Browse pre-trained models, own endpoint |
| 9 | Amazon Nova, through Bedrock | Amazon's own model |
| 10 | Bedrock Knowledge Bases | Own documents |
| 11 | Bedrock Guardrails | Must not discuss a topic |
| 12 | Bedrock model evaluation | Compare on own examples |

A good example of the sentence: "Number 6 is AgentCore and not Strands Agents, because the agent is already written and the need is to run it."

## Flashcards

- What is Amazon Bedrock? :: A fully managed, serverless service that offers foundation models from many companies, with tools to build on them.
- What is Amazon Nova? :: Amazon's own family of foundation models, available through Bedrock.
- What is SageMaker JumpStart? :: A hub in SageMaker AI with pre-trained models to evaluate, fine-tune and deploy.
- When do you choose SageMaker AI over Bedrock? :: When you need to train a model, or need deep control over the model and its hosting.
- What is Amazon Quick for? :: Business users: answers from company data, dashboards, research and automation.
- What is Kiro for? :: Developers: planning, writing, testing and reviewing code with an AI agent.
- What is AWS Transform for? :: Migrating and modernising old systems, such as mainframes, VMware and .NET.
- What is Strands Agents? :: An open-source SDK for writing agents.
- What is Amazon Bedrock AgentCore? :: A managed platform to deploy, run and monitor agents with any framework and model.
- What should a new customer use instead of Bedrock Agents Classic? :: Amazon Bedrock AgentCore.
- What does "lower barrier to entry" mean? :: A team can start without machine learning experts or its own hardware.
- Why does Bedrock help speed to market? :: The models already exist and are ready to call, so you don't train or host one first.

## Sources

- [Exam guide: Fundamentals of GenAI](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/ai-practitioner-01-domain2.html)
- [Exam guide: in-scope services](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/aif-01-in-scope-services.html)
- [Choosing a generative AI service](https://docs.aws.amazon.com/decision-guides/latest/generative-ai-on-aws-how-to-choose/guide.html)
- [What is Amazon Bedrock?](https://docs.aws.amazon.com/bedrock/latest/userguide/what-is-bedrock.html)
- [Amazon models in Bedrock](https://docs.aws.amazon.com/bedrock/latest/userguide/model-cards-amazon.html)
- [Bedrock Agents Classic maintenance mode](https://docs.aws.amazon.com/bedrock/latest/userguide/agents-classic-maintenance-mode.html)
- [What is Amazon Nova 2?](https://docs.aws.amazon.com/nova/latest/nova2-userguide/what-is-nova-2.html)
- [What is Amazon Bedrock AgentCore?](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/what-is-bedrock-agentcore.html)
- [Strands Agents documentation](https://strandsagents.com/docs/)
- [What is AWS Quick?](https://docs.aws.amazon.com/quick/latest/userguide/what-is.html)
- [Kiro documentation](https://kiro.dev/docs/)
- [What is AWS Transform?](https://docs.aws.amazon.com/transform/latest/userguide/what-is-service.html)
- [SageMaker JumpStart](https://docs.aws.amazon.com/sagemaker/latest/dg/studio-jumpstart.html)
- [Amazon Q Developer IDE plugins: end of support](https://docs.aws.amazon.com/amazonq/latest/qdeveloper-ug/q-developer-ide-end-of-support.html)

## Question 1

**Domain:** Fundamentals of GenAI
**Topic:** Amazon Bedrock

A small company wants to add text summaries to its web application. It wants to try foundation models from several companies. It has no machine learning engineers and doesn't want to manage servers.

Which AWS service meets these requirements?

- A. Amazon SageMaker AI
- B. Amazon EC2
- C. Amazon Bedrock
- D. AWS Transform

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Bedrock is serverless and offers foundation models from many companies. SageMaker AI gives more control, but the team would have to choose, deploy and run model endpoints. With EC2, the company would manage the servers and the model software. AWS Transform modernises existing systems, and doesn't give applications a choice of models.

</details>

## Question 2

**Domain:** Fundamentals of GenAI
**Topic:** Agents on AWS

A team has written an agent with an open-source framework. The team now needs a managed AWS service that runs the agent securely for thousands of users, keeps sessions apart and shows what the agent did.

Which service should the team use?

- A. Amazon Bedrock AgentCore
- B. Strands Agents
- C. Amazon Nova
- D. Kiro

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** AgentCore is the managed platform for running and monitoring agents, and it accepts any framework. Strands Agents is a library for writing an agent, and this agent is already written. Nova is a family of models. Kiro helps developers to write software, and doesn't host a company's agents for its users.

</details>

## Question 3

**Domain:** Fundamentals of GenAI
**Topic:** AI assistants

The staff of a finance department want to ask questions about company data in everyday language, see the results in dashboards, and automate a weekly report. They don't write code.

Which service fits BEST?

- A. Kiro
- B. Amazon SageMaker JumpStart
- C. Strands Agents
- D. Amazon Quick

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Quick is a finished assistant for business users, with dashboards, answers from company data and automation. Kiro is made for software developers. JumpStart offers models that somebody must deploy and build on. Strands Agents is a code library, and these users don't write code.

</details>

## Question 4

**Domain:** Fundamentals of GenAI
**Topic:** SageMaker JumpStart

A data science team wants to choose a pre-trained open-source model from a catalogue, fine-tune it, and deploy it to an endpoint on an instance type that the team selects.

Which AWS offering meets these requirements?

- A. Amazon Quick
- B. Amazon SageMaker JumpStart
- C. Amazon Bedrock Guardrails
- D. AWS Transform

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** JumpStart is the model hub in SageMaker AI, where a team can fine-tune a pre-trained model and deploy it to an endpoint that it controls. Quick is an assistant for business users. Guardrails filters prompts and answers. Transform is for migrating and modernising existing systems.

</details>

## Question 5

**Domain:** Fundamentals of GenAI
**Topic:** Advantages of AWS GenAI services

A start-up with four application developers wants to launch a writing assistant before its competitors. It has little money at the start and doesn't know how many users will come. The start-up chooses Amazon Bedrock with on-demand pricing.

Which TWO advantages does this choice give the start-up? (Select TWO.)

- A. Every answer from the model is guaranteed to be correct
- B. The start-up owns the training data of each model
- C. Ready models shorten the time to market
- D. The start-up gets full control over the servers that host the model
- E. It pays for what it uses, without buying hardware first

<details>
<summary>Answer</summary>

**Answer:** C, E

**Explanation:** The models are ready to call, so the team can launch sooner, and on-demand pricing follows the real use. No service guarantees correct answers. Using a model doesn't give anyone ownership of its training data. With Bedrock, AWS manages the hosting, so control over the servers is exactly what the start-up doesn't get.

</details>
