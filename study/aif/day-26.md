# Day 26: Securing AI systems on AWS

**Domain:** Security, Compliance, and Governance for AI Solutions (14%)

An AI application is still an application. Most of its security comes from the same AWS services that protect everything else: IAM, encryption, private networks and logs. Agents add a new question, because software now acts for a person. Today you learn which service answers which security need.

## Objectives

- [ ] Divide the security work between AWS and the customer
- [ ] Choose between IAM, AWS KMS, Amazon Macie, AWS PrivateLink and AWS Secrets Manager
- [ ] Explain what AgentCore Identity and Policy in AgentCore do for agents
- [ ] Say what a guardrail protects, and what it doesn't
- [ ] Choose the right log for an AI interaction

## Core concepts

### Who is responsible for what?

The **shared responsibility model** also applies to AI. AWS is responsible for security **of** the cloud, and you are responsible for security **in** the cloud.

| AWS | You |
| --- | --- |
| Data centres, hardware and network | Who may use a model, data or tool |
| Running and protecting the managed service | Which data you send, and whether you may use it |
| Keeping your Bedrock prompts away from model providers | Prompts, guardrails and how you use the answers |
| Offering encryption, logs and private connections | Setting these up to fit your needs |

The more a service manages, the less you do. With Amazon Bedrock, AWS runs the servers and the models. If you host a model yourself on Amazon EC2, you also patch the operating system and protect the model. But **your data and your access rules are always yours**.

Amazon Bedrock doesn't use your prompts and answers to improve the base models, and doesn't share them with model providers. Some models do require AWS to keep content for a limited time to detect abuse. You control this with the data retention setting.

### One service for each need

| Need | Service | Everyday picture |
| --- | --- | --- |
| Decide who may do what | **IAM** | A key card that opens only some doors |
| Manage the keys that encrypt data | **AWS KMS** | A safe for keys |
| Find personal data in Amazon S3 | **Amazon Macie** | An inspector who looks through the archive |
| Connect privately, without the internet | **AWS PrivateLink** | A private tunnel to the building |
| Store and rotate passwords and API keys | **AWS Secrets Manager** | A locked drawer, with a lock that changes |
| Check prompts and answers | **Amazon Bedrock Guardrails** | A person who checks what is said |

**IAM: users, roles and policies.** A **policy** lists permissions. A **role** is an identity that an application or person uses for a limited time, without a permanent password. Give an AI application its own role with **least privilege**: only the models and data that it needs. For example, a summary tool may call one model and read one S3 folder, and nothing else.

**Encryption at rest and in transit.** **At rest** means stored data, such as training files, documents and logs. **In transit** means data that moves over a network, protected with TLS. Amazon Bedrock encrypts data in both cases. With your own key in AWS KMS, you also control who may use the key, and you can see its use in the logs.

**Amazon Macie** finds sensitive data in **S3**. Use it before you train a model or fill a knowledge base, so that no customer data slips in. Macie doesn't check live chats.

**Infrastructure protection.** With PrivateLink, an application in your private network (VPC) reaches Amazon Bedrock without an internet gateway or public IP addresses.

**AWS Secrets Manager** keeps credentials, for example for an outside database, out of code and prompts. For access to AWS services, use a role instead.

### Agents: identity and policy

A chatbot answers. An **agent** acts: it reads calendars, opens tickets and pays invoices. So two more questions appear. Amazon Bedrock AgentCore has a feature for each.

- **Amazon Bedrock AgentCore Identity** answers: **"Who is this agent, and for whom is it acting?"** It gives agents their own identity, and stores the tokens and API keys that they need for AWS and outside services. An agent can act for a user without knowing the user's password.
- **Policy in AgentCore** answers: **"May it make this tool call now?"** It checks each tool call that passes through AgentCore Gateway against your rules, **before** the tool runs. The rules are outside the agent's code, so a clever prompt can't talk its way around them. You can write them in plain English, which is turned into Cedar, a policy language.

An example rule: "The agent may issue refunds only up to AU$100."

```flow
A user signs in and asks the agent for a refund
**AgentCore Identity**: which agent, acting for which user?
The agent decides to use the refund tool
**Policy in AgentCore**: is this call allowed?
Allowed: the tool runs | Denied: the tool doesn't run
The decision is logged
```

**Amazon Bedrock Guardrails** has a different job. It checks **content**: harmful text, blocked topics and personal data. Policy checks **actions**. IAM checks **access to AWS**. A secure agent uses all three.

### Audit trails and logs

| Question | Tool | Default |
| --- | --- | --- |
| Who called which API, when and from where? | **AWS CloudTrail** | Recent events are recorded in Event history. Create a trail to keep them. |
| What did the prompt and the answer say? | **Amazon Bedrock model invocation logging**, to CloudWatch Logs or S3 | **Off** |
| How many calls, errors and tokens? | **Amazon CloudWatch** metrics | On |

Invocation logs can contain personal data in plain text, **even text that a guardrail blocked**. Encrypt them, let few people read them, and delete them when you no longer need them. Day 28 covers retention and compliance services.

## Exam traps and keywords

| If you see | Think |
| --- | --- |
| "Only this application may call the model" | IAM role and policy, least privilege |
| "Find personal data in S3 before training" | Amazon Macie |
| "Without going over the public internet" | AWS PrivateLink |
| "Control the encryption keys" | AWS KMS |
| "Rotate a database password" | AWS Secrets Manager |
| "Agent acts for a user in outside services" | AgentCore Identity |
| "Limit what an agent's tool calls may do" | Policy in AgentCore |
| "Filter harmful content" | Amazon Bedrock Guardrails |
| "Who called the API?" | AWS CloudTrail |
| "Record full prompts and answers" | Model invocation logging |

- **Trap: Macie protects prompts.** It scans S3. A guardrail masks personal data in a conversation.
- **Trap: CloudTrail shows the text of a prompt.** It shows who called what, and when. The text is in the invocation logs, if you turn them on.
- **Trap: encryption decides who may use a model.** Encryption protects data. IAM controls access.
- **Trap: a managed service makes AWS responsible for everything.** Your data, permissions and settings stay your job.
- **Trap: a good system prompt is enough to limit an agent.** Only controls outside the model enforce a limit.

## Hands-on lab

Do Levels 3, 5 and 6 of the lab `aif-guardrails`: personal data, permissions and logs. You need the guardrail from Day 23. Level 5 uses **version 1** of it, which you create at the end of Level 3. Level 4 comes tomorrow, so don't clean up yet.

- [ ] Before you start, write in one sentence what the application must be able to do. That is your least privilege.
- [ ] Do Level 3, and check that version `1` exists.
- [ ] Do Level 5, on permissions. Read the policy, and find the action and the resource that it allows.
- [ ] Test something that the role must not do. Look for `AccessDenied` in the answer, and explain why it is a good result.
- [ ] Do Level 6, on logs. Find who made a call and when, and check whether the text of the prompt is there.
- [ ] Decide for a medical assistant: would you turn on model invocation logging, who may read the logs, and for how long do you keep them?
- [ ] Keep everything until tomorrow. You clean up on Day 27.

## Flashcards

- What is AWS responsible for in the shared responsibility model? :: Security of the cloud: data centres, hardware, network and running the managed service.
- What always stays the customer's responsibility? :: Your data, access rules and settings.
- Which service finds personal data in S3? :: Amazon Macie.
- Which service gives private access to Bedrock without the internet? :: AWS PrivateLink.
- What is the difference between AWS KMS and AWS Secrets Manager? :: KMS manages encryption keys. Secrets Manager stores and rotates passwords and API keys.
- What does AgentCore Identity do? :: It gives agents an identity and manages the credentials that they need to act for users.
- What does Policy in AgentCore do? :: It checks each tool call through AgentCore Gateway against rules before the tool runs.
- What does a guardrail check? :: The content of prompts and answers, not access or permissions.
- Which log shows who called the Bedrock API? :: AWS CloudTrail.
- Is model invocation logging on by default? :: No. When you turn it on, it can record full prompts and answers.
- What is the difference between encryption at rest and in transit? :: At rest protects stored data. In transit protects data that moves over a network.

## Sources

- [Exam guide: domain 5](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/ai-practitioner-01-domain5.html)
- [Shared responsibility model](https://aws.amazon.com/compliance/shared-responsibility-model/)
- [Amazon Bedrock data protection](https://docs.aws.amazon.com/bedrock/latest/userguide/data-protection.html)
- [Amazon Bedrock data retention](https://docs.aws.amazon.com/bedrock/latest/userguide/data-retention.html)
- [Amazon Bedrock data encryption](https://docs.aws.amazon.com/bedrock/latest/userguide/data-encryption.html)
- [Amazon Bedrock security and compliance](https://aws.amazon.com/bedrock/security-compliance/)
- [Amazon Bedrock and AWS PrivateLink](https://docs.aws.amazon.com/bedrock/latest/userguide/vpc-interface-endpoints.html)
- [Amazon Macie](https://docs.aws.amazon.com/macie/latest/user/what-is-macie.html)
- [AWS Secrets Manager](https://docs.aws.amazon.com/secretsmanager/latest/userguide/intro.html)
- [AgentCore Identity](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/identity.html)
- [Policy in AgentCore](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/policy.html)
- [Guardrail filters](https://docs.aws.amazon.com/bedrock/latest/userguide/guardrails-components.html)
- [Bedrock and CloudTrail](https://docs.aws.amazon.com/bedrock/latest/userguide/logging-using-cloudtrail.html)
- [Model invocation logging](https://docs.aws.amazon.com/bedrock/latest/userguide/model-invocation-logging.html)

## Question 1

**Domain:** Security, Compliance, and Governance for AI Solutions
**Topic:** Sensitive data in training data

A company wants to fine-tune a model with thousands of documents in Amazon S3. First, it must find out which documents contain personal data.

Which AWS service meets this requirement?

- A. AWS Secrets Manager
- B. AWS PrivateLink
- C. Amazon Macie
- D. AWS CloudTrail

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Macie uses machine learning and pattern matching to find sensitive data in S3. Secrets Manager stores credentials that you give it and doesn't search documents. PrivateLink provides a private network connection. CloudTrail records API activity, not the contents of documents.

</details>

## Question 2

**Domain:** Security, Compliance, and Governance for AI Solutions
**Topic:** Private access

An application in a VPC sends confidential contracts to Amazon Bedrock. The company's rules say that this traffic must not cross the public internet.

Which AWS service or feature should the company use?

- A. AWS PrivateLink
- B. AWS KMS
- C. Amazon Bedrock Guardrails
- D. AWS Budgets

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** PrivateLink creates a private connection between the VPC and Bedrock, so no internet gateway is needed. KMS manages encryption keys but doesn't change the network path. Guardrails check the content of prompts and answers. Budgets watch costs.

</details>

## Question 3

**Domain:** Security, Compliance, and Governance for AI Solutions
**Topic:** Agent permissions

A company builds an agent with Amazon Bedrock AgentCore. The agent calls a refund tool through AgentCore Gateway. Refunds above AU$100 must be blocked before the tool runs, whatever a user writes.

Which feature should enforce this rule?

- A. AgentCore Identity
- B. A longer system prompt
- C. Amazon Macie
- D. Policy in AgentCore

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Policy in AgentCore checks each tool call at the gateway, including its input values, and works outside the agent's code. AgentCore Identity establishes who the agent is and manages its credentials, but doesn't set a limit on an amount. A system prompt can be talked around. Macie looks for sensitive data in S3.

</details>

## Question 4

**Domain:** Security, Compliance, and Governance for AI Solutions
**Topic:** Shared responsibility

A company uses a foundation model through Amazon Bedrock.

Which task is the company's responsibility?

- A. Patching the servers that run the model
- B. Deciding which employees and applications may call the model
- C. Protecting the data centres where the model runs
- D. Replacing failed hardware under the service

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Access rules are security in the cloud, and the customer sets them with IAM. Bedrock is a managed service, so AWS patches the servers, protects the data centres and replaces the hardware. Those are security of the cloud.

</details>

## Question 5

**Domain:** Security, Compliance, and Governance for AI Solutions
**Topic:** Audit of AI interactions

An insurer uses the `Converse` API of Amazon Bedrock. An auditor must be able to see who called the model and when, and also read the full prompts and answers.

Which TWO features should the insurer use? (Select TWO.)

- A. AWS CloudTrail
- B. Amazon Bedrock model invocation logging
- C. AWS Secrets Manager
- D. Amazon Bedrock Evaluations
- E. AWS Cost Explorer

<details>
<summary>Answer</summary>

**Answer:** A, B

**Explanation:** CloudTrail records who made each API call and when. Model invocation logging stores the prompts and answers, once it is turned on. Secrets Manager stores credentials. Evaluations tests the quality of models. Cost Explorer shows spending.

</details>
