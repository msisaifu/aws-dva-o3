# Day 1: The exam, your plan and the AWS basics behind AI

**Domain:** Fundamentals of AI and ML (20%)

AIF-C01 tests whether you can explain AI ideas, choose a suitable AWS service and use AI safely. You don't write code in it. Today you learn how the exam works, refresh the AWS basics that it takes for granted, and set up your plan.

## Objectives

- [ ] Describe the exam format, scoring and question types
- [ ] Say in one sentence what each of the five domains is about
- [ ] Explain Regions, Availability Zones, the shared responsibility model and IAM
- [ ] Choose between pay per use and a commitment
- [ ] Say what EC2, S3, Lambda, Bedrock and SageMaker AI are for
- [ ] Tell AWS Budgets from AWS Cost Explorer, and set a budget alert

## Core concepts

### The exam in numbers

| Item | AIF-C01 |
| --- | --- |
| Questions | 65: 50 count towards your score, and 15 don't |
| Time | 90 minutes, so about 83 seconds for each question |
| Passing score | 700 on a scale of 100–1,000 |
| Question types | Multiple choice (one right answer of four) and multiple response (two or more right answers of five or more) |
| Price | USD 100, before tax and currency conversion |

- The 15 unscored questions aren't marked, so treat every question as if it counts.
- An unanswered question is wrong, and a wrong guess costs nothing. **Answer everything.**
- Only the total counts. You don't need to pass each domain.
- Older material also describes ordering and matching questions. The current exam guide lists only the two types above.

### The five domains

| Domain | Weight | In one sentence |
| --- | ---: | --- |
| 1. Fundamentals of AI and ML | 20% | What AI is, when it fits, and how a model is built and measured |
| 2. Fundamentals of GenAI | 24% | How generative AI works, its strengths and limits, and what AWS offers |
| 3. Applications of Foundation Models | 28% | How to choose, prompt, customise and evaluate a foundation model |
| 4. Guidelines for Responsible AI | 14% | How to make AI fair, safe and explainable |
| 5. Security, Compliance, and Governance for AI Solutions | 14% | How to protect AI systems and prove that they follow the rules |

**Out of scope:** writing models or algorithms, data and feature engineering, hyperparameter tuning, building pipelines, mathematical analysis, and implementing security or governance programs. If an option asks you to do deep engineering for a simple need, it is often a distractor.

### Regions and Availability Zones

- A **Region** is a separate geographic area, such as Sydney. You choose the Region where your resources and data live. AWS doesn't copy your resources to another Region automatically.
- An **Availability Zone** (AZ) is one or more data centres inside a Region, with its own power and networking. If you use several AZs, one failure doesn't stop your application.

For AI, the Region matters for three reasons: rules about where data may be, distance to your users, and which models are offered there.

### The shared responsibility model

AWS is responsible for security **of** the cloud. You are responsible for security **in** the cloud. Think of a rented flat: the owner maintains the building, and you lock your door.

| | AWS | You |
| --- | --- | --- |
| Always | Buildings, hardware, network | Your data, who has access, your settings |
| Amazon EC2 | Host hardware and virtualisation | Also the guest operating system, its patches and your software |
| Managed services such as S3 or Bedrock | Also the operating system and platform | Your data, encryption choices and permissions |

The more managed the service, the less you have to look after. Your data and permissions always stay with you. Day 26 applies this model to AI.

### IAM: who may do what

**AWS Identity and Access Management (IAM)** controls who can sign in and what they can do.

| Term | Meaning | Example |
| --- | --- | --- |
| **User** | An identity for one person or application, with long-term credentials | A named account for a learner |
| **Role** | An identity that is taken on when needed, with **temporary** credentials | A Lambda function that reads a bucket |
| **Policy** | A document that lists what is allowed or denied | "May read this bucket" |

Follow **least privilege**: give only the permissions that the task needs. An application on AWS should use a role, not stored access keys. Don't use the root user for everyday work.

### Pricing models

| Model | You pay | Choose it when |
| --- | --- | --- |
| **Pay per use** (On-Demand) | For what you use, with no commitment | Usage is new, small or hard to predict |
| **Commitment** (such as Savings Plans) | A lower rate for a promised amount per hour, for one or three years | Usage is steady and long-term |

Savings Plans cover compute such as EC2 and Lambda, and there is a type for SageMaker AI. Amazon Bedrock usually charges for each **token**, a small piece of text, that goes in or comes out. It also offers reserved capacity for a fixed price. Day 13 compares these costs.

### The core services behind AI solutions

| Service | What it is for | In an AI solution |
| --- | --- | --- |
| **Amazon EC2** | Virtual servers that you manage | Run your own model with full control |
| **Amazon S3** | Object storage for any amount of data | Keep training data, documents and results |
| **AWS Lambda** | Run code without managing servers | Connect an event to a model, such as a new file |
| **Amazon Bedrock** | Managed access to many foundation models through an API | Add generative AI without running servers |
| **Amazon SageMaker AI** | Build, train and deploy ML models | Create or customise your own model |

Here is how they can work together:

```flow
A customer uploads a letter to **Amazon S3**
The upload starts an **AWS Lambda** function, which uses an **IAM role**
Use a ready model in **Amazon Bedrock** | Use your own model in **SageMaker AI**
The summary is saved in **Amazon S3**
```

Older material calls SageMaker AI "Amazon SageMaker". It was renamed in December 2024. The name Amazon SageMaker now means the wider platform for data, analytics and AI.

### AWS Budgets and AWS Cost Explorer

| | AWS Budgets | AWS Cost Explorer |
| --- | --- | --- |
| Question | "Warn me before I spend too much" | "Where did the money go?" |
| Does | Sends alerts for actual or forecast cost and usage | Shows charts of past costs, and a forecast |
| Example | An email at 80% of USD 10 | Cost of last month, grouped by service |

A normal budget is **not a hard limit**. Cost data arrives with a delay, so you can spend more before the alert comes. Budgets can also run actions, such as applying a policy that denies new resources. A newer type, the **AI cost budget**, updates within minutes for Amazon Bedrock, Kiro and Amazon Quick, and can block new Bedrock requests at the limit.

## Exam traps and keywords

| If you see | Think |
| --- | --- |
| "Alert when spending passes a threshold" | AWS Budgets |
| "Analyse past costs by service" | AWS Cost Explorer |
| "Temporary credentials for an application" | IAM role |
| "Steady usage for the next three years" | A commitment, such as Savings Plans |
| "Foundation models through an API, no servers" | Amazon Bedrock |
| "Build, train and deploy our own ML model" | Amazon SageMaker AI |
| "Data must stay in one country" | Choose the Region, and check where requests are processed |

- **Trap: a managed service makes AWS responsible for everything.** Your data and permissions are still yours.
- **Trap: a budget stops all spending.** By default it only warns you.
- **Trap: several Availability Zones are the same as several Regions.** AZs protect against a failure inside one Region.
- **Trap: leave hard questions blank.** There is no penalty for a guess.

## Hands-on lab

This is a setup exercise. A budget with alerts is free. Budget **actions** can cost money after the first two budgets that use them, so don't add any today.

- [ ] Make an **error log** with four columns: question, my answer, why it was wrong, rule to remember.
- [ ] Make a **glossary** page. Write today's terms in your own words: Region, Availability Zone, role, policy, token.
- [ ] In the Billing and Cost Management console, open **Budgets** and create a monthly cost budget with a small amount, such as USD 10.
- [ ] Add your email address for an alert at 80% of actual cost, and another at 100% of forecast cost.
- [ ] Rate yourself from 1 (new to me) to 5 (I can teach it) on each task statement:

| Task | About | My rating |
| --- | --- | --- |
| 1.1 | AI concepts and terms | |
| 1.2 | Practical use cases for AI | |
| 1.3 | The AI/ML development lifecycle | |
| 2.1 | Basic concepts of GenAI | |
| 2.2 | Capabilities and limits of GenAI | |
| 2.3 | AWS infrastructure and services for GenAI | |
| 3.1 | Design of applications that use foundation models | |
| 3.2 | Prompt engineering | |
| 3.3 | Training and fine-tuning | |
| 3.4 | Evaluating foundation models | |
| 4.1 | Responsible AI systems | |
| 4.2 | Transparent and explainable models | |
| 5.1 | Securing AI systems | |
| 5.2 | Governance and compliance | |

- [ ] Mark your three lowest ratings, and find their days in the roadmap. Rate yourself again on Days 14, 22 and 29.
- [ ] Clean up: keep the budget for the whole course. Delete it only when you close the learning account.

**Model answer for one line of the error log:** "Which tool warns about spending? I chose Cost Explorer. It shows past costs but isn't the alert tool. Rule: warn = Budgets, analyse = Cost Explorer."

## Flashcards

- How many questions does AIF-C01 have, and how many are scored? :: 65 questions, 50 of them scored.
- What is the passing score? :: 700 on a scale of 100–1,000.
- Is there a penalty for a wrong guess? :: No. Answer every question.
- Which domain has the largest weight? :: Applications of Foundation Models, 28%.
- What is an Availability Zone? :: One or more separate data centres inside a Region.
- In the shared responsibility model, who controls access to your data? :: You, the customer.
- What kind of credentials does an IAM role give? :: Temporary ones.
- When does a commitment such as a Savings Plan make sense? :: When usage is steady for one or three years.
- Which tool sends an alert about cost? :: AWS Budgets.
- Which tool shows where the money went? :: AWS Cost Explorer.
- Bedrock or SageMaker AI: which one do you use to train your own ML model? :: Amazon SageMaker AI.

## Sources

- [AIF-C01 exam guide](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/ai-practitioner-01.html)
- [Exam guide revisions](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/aif-01-revisions.html)
- [AWS Certified AI Practitioner](https://aws.amazon.com/certification/certified-ai-practitioner/)
- [Regions and Availability Zones](https://docs.aws.amazon.com/global-infrastructure/latest/regions/aws-regions-availability-zones.html)
- [Shared responsibility model](https://aws.amazon.com/compliance/shared-responsibility-model/)
- [What is IAM?](https://docs.aws.amazon.com/IAM/latest/UserGuide/introduction.html)
- [IAM roles](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles.html)
- [What are Savings Plans?](https://docs.aws.amazon.com/savingsplans/latest/userguide/what-is-savings-plans.html)
- [Bedrock service tiers](https://docs.aws.amazon.com/bedrock/latest/userguide/service-tiers-inference.html)
- [Amazon Bedrock or Amazon SageMaker AI?](https://docs.aws.amazon.com/decision-guides/latest/decision-guides/bedrock-or-sagemaker.html)
- [What is Amazon SageMaker AI?](https://docs.aws.amazon.com/sagemaker/latest/dg/whatis.html)
- [AWS Budgets](https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-managing-costs.html)
- [AWS Budgets pricing](https://aws.amazon.com/aws-cost-management/aws-budgets/pricing/)
- [AWS Cost Explorer](https://docs.aws.amazon.com/cost-management/latest/userguide/ce-what-is.html)

## Question 1

**Domain:** Fundamentals of AI and ML
**Topic:** Cost tools

A small team is starting its first AI project on AWS. The manager wants an email when the forecast cost for the month passes USD 200.

Which AWS service or tool meets this requirement?

- A. AWS Cost Explorer
- B. AWS CloudTrail
- C. AWS Budgets
- D. AWS Trusted Advisor

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** AWS Budgets compares actual or forecast cost with an amount that you set, and sends an alert. Cost Explorer is for viewing and analysing costs. CloudTrail records API activity, not budgets. Trusted Advisor gives recommendations about an account, but isn't the tool for a monthly spending threshold.

</details>

## Question 2

**Domain:** Security, Compliance, and Governance for AI Solutions
**Topic:** Shared responsibility model

A company uses Amazon Bedrock to summarise customer letters that are stored in Amazon S3.

Under the AWS shared responsibility model, which task belongs to the company?

- A. Deciding which employees and applications can read the letters
- B. Replacing failed disks in the servers that store the letters
- C. Patching the operating system of the servers that run the model
- D. Controlling who can enter the data centres of the Region

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Customers always control access to their own data, even with managed services. Hardware and the physical security of data centres are always the responsibility of AWS. Because Amazon Bedrock and Amazon S3 are managed services, AWS also patches the servers beneath them.

</details>

## Question 3

**Domain:** Fundamentals of GenAI
**Topic:** Core services

A retailer wants to add a text assistant to its website. It wants to choose between foundation models from several companies and call them through an API, without managing servers.

Which AWS service should the retailer use?

- A. Amazon EC2
- B. Amazon S3
- C. AWS Lambda
- D. Amazon Bedrock

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Amazon Bedrock is a managed service that offers foundation models from several providers through an API. With EC2, the retailer would manage servers and host a model itself. S3 stores objects. Lambda runs code without servers and could call a model, but it doesn't provide the foundation models.

</details>

## Question 4

**Domain:** Fundamentals of AI and ML
**Topic:** Pricing models

A company runs a model on compute that is busy every hour of the day. It expects the same usage for the next three years and wants to pay less than the On-Demand price.

Which pricing approach is the BEST fit?

- A. Stay with pay per use, because it needs no commitment
- B. Commit to a steady amount of usage with a Savings Plan
- C. Create a cost budget with an alert at 80% of the amount
- D. Copy the workload to a second Region to share the load

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** A Savings Plan gives a lower rate in return for a commitment of one or three years, which suits steady usage. Pay per use fits unpredictable usage and keeps the higher rate. A budget warns about cost but doesn't lower the price. A second Region adds resources and cost.

</details>

## Question 5

**Domain:** Security, Compliance, and Governance for AI Solutions
**Topic:** IAM

A Lambda function must read documents from one S3 bucket before it sends them to a model. The security team doesn't allow long-term credentials in applications.

Which TWO actions meet the requirement and follow least privilege? (Select TWO.)

- A. Store an IAM user's access keys in the function's code
- B. Give the function an IAM role that it uses when it runs
- C. Let the function sign in with the account's root user
- D. Attach a policy that allows full access to every bucket
- E. Attach a policy that allows reading only from that bucket

<details>
<summary>Answer</summary>

**Answer:** B, E

**Explanation:** A role gives the function temporary credentials, and a narrow policy allows only the access that the task needs. An IAM user's access keys are long-term credentials. The root user has complete access and isn't for applications or everyday tasks. Full access to every bucket is far more than the function needs.

</details>
