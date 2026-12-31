# Generative AI services on AWS, and what they cost

**Sources:** aif/day-12.md, aif/day-13.md

## Three ways to get dinner

| Dinner | On AWS |
| --- | --- |
| **Restaurant** | **Use** a finished assistant |
| **Meal kit** | **Build** on Amazon Bedrock |
| **Own garden** | **Control** the model with SageMaker AI |

### Narration

You're hungry. You can go to a restaurant, cook with a meal kit, or grow your own vegetables. Each step gives you more control, and more work.
+ The generative AI services on AWS sort themselves in the same way. At the restaurant, you use a finished assistant.
+ With the meal kit, you build your own application, but the models are ready. That's Amazon Bedrock.
+ In the garden, you control the model and the machines it runs on. That's SageMaker AI.
When a question asks for the least effort, choose the most finished option that still meets the need.

## Finished assistants

| Service | Made for |
| --- | --- |
| **Amazon Quick** | Business staff: answers, dashboards, automation |
| **Kiro** | Developers: plan, write and test code |
| **AWS Transform** | Moving and modernising old systems |

### Narration

First, the restaurants. There are three, and the person in the question tells you which one to enter.
+ A sales manager wants to ask about company data and see a dashboard. That's Amazon Quick. No code is needed.
+ A developer wants help with software. That's Kiro. It can write down the requirements and a plan first, and the code after that.
+ And a bank has a huge old mainframe that it wants to leave behind. That's AWS Transform.
Kiro and Transform both deal with code. But Kiro is for everyday development, and Transform is for one big move.

## Amazon Bedrock: the meal kit

- Many **foundation models**, one service
- **No servers** to manage
- Extras: **Knowledge Bases**, **Guardrails**, evaluation
- **Nova** is a model family, **Bedrock** is the service

### Narration

Most questions in this area lead to Bedrock, so let's look inside the box.
+ It offers foundation models from Amazon and from other companies. A foundation model is a large model that's already trained for many tasks.
+ You call a model, and AWS runs everything underneath.
+ Useful parts come with it. Knowledge Bases answer from your own documents. Guardrails filter harmful content. And model evaluation compares models on your examples.
+ One name causes trouble. Amazon Nova isn't another service. It's Amazon's own family of models, and you reach it through Bedrock.

## Bedrock or SageMaker AI?

| | Bedrock | SageMaker AI |
| --- | --- | --- |
| **You usually pay for** | Tokens | Instance time |
| **Control of hosting** | Low | **High** |
| **Your team knows** | Applications | Machine learning |

### Narration

What if both could do the job? Then ask three questions.
+ How do you want to pay? Bedrock usually counts tokens, which are small pieces of text. With SageMaker AI, you usually pay while the machines run, even if nobody asks anything.
+ How much control do you need? In SageMaker AI, you choose the machines, and you can train your own model.
+ And who's on your team? Bedrock suits application developers. SageMaker AI expects machine learning skills.
There's also a shortcut inside SageMaker AI, called JumpStart. It's a catalogue of ready models that you can adapt, and then deploy in your own account.

## Question 1

**Domain:** Fundamentals of GenAI
**Topic:** Choosing a service

A research institute has a team of machine learning engineers. It wants to train its own language model, and to decide which instances host it.

Which AWS service fits BEST?

- A. Amazon SageMaker AI
- B. Amazon Bedrock Guardrails
- C. Amazon Quick
- D. Kiro

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The institute wants to train a model and to control its hosting, and it has the skills, so SageMaker AI fits. Guardrails filters content and doesn't train models. Quick is a finished assistant for business staff. Kiro helps developers to write software.

</details>

## Agents: write one, run one

```flow
**Write** the agent: Strands Agents, an open-source library
**Run** it safely for many users: Amazon Bedrock AgentCore
```

- Old name: **Agents for Amazon Bedrock**, closed to new customers

### Narration

An agent is an AI application that plans steps and uses tools, instead of only answering. Two names come up here, and one verb separates them.
+ To write an agent, you can use Strands Agents. It's a library of code, and it runs wherever your code runs.
+ To run an agent for thousands of people, with security, memory and monitoring, you use AgentCore. It's a managed platform. It works with any framework and any model, so you don't need Strands to use it.
+ In older courses, you'll meet Agents for Amazon Bedrock. That feature is closed to new customers, and AWS now recommends AgentCore.

## Four ways to pay

| Traffic | Choose |
| --- | --- |
| Low, or **hard to predict** | **On-demand:** pay for each token |
| Many prompts that **can wait** | **Batch:** cheaper, but later |
| **High and steady** | **Provisioned Throughput:** by the hour |
| Critical, and capacity must be **reserved** | **Reserved tier:** a fixed price |

### Narration

Now, the bill. The exam rarely asks for a price. It describes the traffic, and you choose how to pay.
+ A new application with quiet nights? On-demand. No questions, no cost.
+ Ten thousand documents that somebody needs tomorrow morning? Batch. For selected models, it costs half as much. But a customer in a chat can't wait for a batch job.
+ The same heavy traffic, hour after hour? Provisioned Throughput gives you a fixed level, and you pay by the hour, used or not.
+ And the reserved tier keeps capacity for a critical application, for one month or three.

## The same assistant, three bills

| Monthly bill, with invented prices | |
| --- | --- |
| **On-demand** | AU$120 |
| **On-demand, answers twice as long** | AU$180 |
| **Provisioned Throughput** | AU$14,400 |

### Narration

How large can the difference be? Take an assistant with a thousand conversations a day. The prices are invented, to keep the sums easy.
+ On demand, it costs a hundred and twenty dollars a month.
+ Let the answers grow to twice the length, and it's a hundred and eighty. So shorter answers save money, and they arrive sooner.
+ Now pay twenty dollars an hour for Provisioned Throughput, day and night. That's more than fourteen thousand.
It isn't a bad product. It's just far too large for this traffic, like renting a bus to drive one child to school.

## Question 2

**Domain:** Fundamentals of GenAI
**Topic:** Pricing options

A publisher wants short descriptions for 80,000 old books. It is a single job, and the results are needed by the end of the week. The publisher wants the lowest cost, and the model supports all options.

Which option should the publisher choose?

- A. The Priority tier
- B. Provisioned Throughput
- C. Batch inference
- D. The Reserved tier

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Many prompts in one job, and nobody waiting for an immediate answer: that is what batch is for, at a lower price. The Priority tier charges more for speed that nobody needs here. Provisioned Throughput and the Reserved tier suit steady or critical traffic, not a single job.

</details>

## Where is the request processed?

| Option | Processed |
| --- | --- |
| **In-Region** | In one Region only |
| **Geographic** | Within one area, such as the EU |
| **Global** | Anywhere that's supported, about 10% cheaper |

### Narration

At busy times, one Region may be full. Then Bedrock can send your request to another one. It's called cross-Region inference, and the word inference simply means using a trained model.
+ If the data must stay in Sydney, keep the request in Sydney.
+ If any EU country is fine, choose the geographic option. You get more capacity, and the data stays in that area.
+ If the place doesn't matter, global gives you the most capacity at the lowest price.
So read the rule about location very slowly. "Only in Sydney" and "in the Asia Pacific area" are different answers, because the wider area includes other countries.

## Question 3

**Domain:** Fundamentals of GenAI
**Topic:** Cross-Region inference

A game studio creates names for fantasy characters with Amazon Bedrock. The prompts contain no personal data, and they may be processed in any country. The studio needs more capacity at the lowest price.

Which option should the studio use?

- A. In-Region inference in its home Region
- B. Geographic cross-Region inference
- C. Provisioned Throughput in two Regions
- D. Global cross-Region inference

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** No rule limits the location, so the studio can use the option with the most capacity, at about 10% less than geographic inference. One Region alone offers less capacity. Geographic inference is for data that must stay in one area. Provisioned Throughput costs money every hour, even without requests.

</details>

## Recap

- **Use:** Quick, Kiro, Transform
- **Build:** Bedrock. **Control:** SageMaker AI
- **Traffic** decides how you pay
- AWS is certified, but **you** still have duties

### Narration

Before you go, place each name in its kitchen.
+ Finished assistants are for people who want to use AI, not build it.
+ Bedrock gives you ready models. SageMaker AI gives you control.
+ Unpredictable means on-demand. Patient means batch. High and steady means provisioned.
+ And one last trap. AWS protects the infrastructure, and has it checked by independent auditors. That doesn't make your own application compliant. Your data, your permissions and the way you use the model stay your job.
