# Governance and compliance for AI

**Sources:** aif/day-28.md

## The auditor's question

- **Security:** is it **protected**?
- **Governance:** who **decided** this, by which rule?
- **Compliance:** can you **prove** that you follow the law?

### Narration

A clinic uses AI to summarise medical reports. One morning, an auditor sits down and asks, who allowed this? The room goes quiet.
+ The team can talk about security. The data is encrypted, and only doctors have access. Good, but that wasn't the question.
+ Governance is about decisions. Who made them, which rule did they follow, and who checks them again?
+ Compliance means meeting a law, a standard or a contract, and having evidence.
In this lesson, you'll help the clinic answer. Some of the answers come from AWS services. The rest come from people.

## AWS's proof, and yours

- AWS proves that **its** infrastructure is compliant
- You prove that **your application** is compliant
- **AWS Artifact:** download the reports **of AWS**

### Narration

The team has an idea. AWS has certificates, so we're fine, aren't we?
+ It's true that AWS is checked by outside auditors, and publishes the results.
+ But a safe kitchen doesn't make every meal safe. What you build on AWS is your part, and you document it yourself.
+ You still need those reports from AWS, for example a SOC report. You download them from AWS Artifact, at no charge.
So when a question mentions reports or agreements from AWS, think of Artifact. When it asks about your own application, Artifact can't help.

## Actions or states?

| Service | Question |
| --- | --- |
| **AWS CloudTrail** | **Who did** what, and when? |
| **AWS Config** | How **is** it set up, and how **was** it? |

### Narration

These two are easy to confuse, so picture a shop.
+ CloudTrail is the camera at the door. It shows who came in, and at what time. Which role deleted the guardrail on Tuesday? Ask CloudTrail.
+ Config is a photo of the shelves, with all the older photos beside it. How was this bucket set up last month? Does it follow our rule about encryption? Ask Config.
One records actions, and the other records states. CloudTrail keeps ninety days of management events without any setup. If you need them for longer, create a trail, which writes them to S3.

## Question 1

**Domain:** Security, Compliance, and Governance for AI Solutions
**Topic:** Configuration history

A company stores the documents for its AI assistant in S3 buckets. An internal rule says how every bucket must be encrypted. The company wants to see which buckets break this rule now, and how their settings changed over time.

Which AWS service should it use?

- A. AWS Artifact
- B. AWS CloudTrail
- C. Amazon Inspector
- D. AWS Config

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** AWS Config checks resources against rules and keeps the history of their configuration. Artifact offers compliance documents of AWS. CloudTrail records who made an API call, but doesn't judge whether a bucket follows a rule. Inspector looks for weaknesses in software, not for the encryption settings of a bucket.

</details>

## Three that give advice

| Service | It looks at |
| --- | --- |
| **Amazon Inspector** | Your **software**: known weaknesses |
| **AWS Trusted Advisor** | Your **account**: cost, limits, security |
| **AWS Well-Architected Tool** | Your **design**, by asking you questions |

### Narration

Three more services help you to find problems early. The difference is what they look at.
+ Inspector scans your software, again and again. Perhaps your assistant uses a library with a known security hole. Inspector tells you.
+ Trusted Advisor looks at your account, and makes suggestions. You could save money here. You're close to a limit there.
+ And the Well-Architected Tool doesn't scan anything. It interviews you about your design. For AI projects, AWS offers a special set of best practices, called the Generative AI Lens.
So it's software, account or design. Find that word in the question, and you have the service.

## The life of one chat

```flow
**Created:** a patient writes a message
**Stored:** in which **country**? That's **residency**
**Kept:** for **how long**? That's **retention**
**Deleted:** on time, by a rule
```

### Narration

Data has a life, and good governance covers all of it. Let's follow one message.
+ It begins when a patient asks something.
+ Now it's stored and processed somewhere. If the law says that it must stay in Australia, that's data residency. Here's a trap. With cross-Region inference, Bedrock may process a request in another Region. Check that before you make a promise.
+ Next, decide how long to keep it. That's retention.
+ And then it really must go. An S3 Lifecycle rule can delete it for you. S3 Object Lock does the opposite. It prevents deletion for a set time.
Keeping everything forever feels safe, but it isn't. Old personal data that nobody needs is only a risk.

## Watching the system

- **Logging:** a record of **what happened**
- **Monitoring:** an alarm that **you defined**
- **Observation:** finding out **why**

### Narration

Three words from the exam guide sound almost the same. A car makes them clear.
+ The logbook tells you where the car has been. That's logging. In Bedrock, a log of full prompts and answers is off until you turn it on, and it needs its own access rules.
+ The warning light comes on when the oil is low. Somebody decided earlier what low means. That's monitoring.
+ Then the mechanic opens the bonnet to find the cause. That's observation. For AI, it can mean tracing one strange answer back to its source.
Something happened, something is wrong, and here's why.

## Question 2

**Domain:** Security, Compliance, and Governance for AI Solutions
**Topic:** Data residency

A Canadian agency uses a model in Amazon Bedrock. A contract says that requests must be processed only in one chosen Region. A developer wants to turn on cross-Region inference to handle busy hours.

What should the agency consider first?

- A. It would delete all the stored prompts
- B. It may process requests outside the chosen Region
- C. It would turn off encryption in transit
- D. It may change how the model was trained

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Cross-Region inference may process a request in another Region, which would break the contract. It has nothing to do with deleting stored prompts, which is a matter of retention. Data is still protected while it moves. The way a request is routed doesn't change the training of a model.

</details>

## How much of it is yours?

| Scope | You use | Your job |
| --- | --- | --- |
| **1** | A **public** AI app | Read the terms |
| **2** | A **business** product with AI | Check the contract |
| **3** | An **existing** model, **unchanged** | Secure your app |
| **4** | A model **tuned** with your data | Protect that data too |
| **5** | Your **own** model | Nearly everything |

### Narration

How much must you protect? It depends on how much you own. AWS has a framework for this, the Generative AI Security Scoping Matrix. It has five scopes.
+ Someone in marketing uses a free chat site. You can only read the terms, and tell staff what not to enter.
+ Your HR software gets a new AI button. Now you have a contract, so check what it says about your data.
+ You build your own assistant on a model in Bedrock. You're responsible for access, data and attacks.
+ You fine-tune a model with your reports. Whatever it learned can't simply be deleted again, so remove personal data first.
+ And at the top, you train your own model, and nearly everything is your job.
Where does RAG belong? In scope three. It adds text to the prompt, but the model itself doesn't change.

## People and habits

- **Policy:** what's allowed, and **who decides**
- **Review:** how often, and by whom
- **Transparency:** tell users that it's AI
- **Training:** what each role must know

### Narration

No service can answer the auditor's first question, who allowed this? For that, you need a process.
+ Write a short policy. No customer data in public AI tools, for example. And name the person who decides.
+ Plan your reviews. A risky system might be checked every quarter, and a harmless one once a year. The exam calls that rhythm the review cadence.
+ Tell patients that AI helps with the text.
+ And train people for their role. All staff learn safe use. Developers learn about prompt injection.
Don't only wait for the calendar. Review again when you change the model, add new data, or have an incident.

## Question 3

**Domain:** Security, Compliance, and Governance for AI Solutions
**Topic:** Generative AI Security Scoping Matrix

An energy company takes an existing foundation model and fine-tunes it with thousands of its own inspection reports. It then uses the tuned model in an internal tool.

Which scope of the Generative AI Security Scoping Matrix fits?

- A. Scope 4: fine-tuned model
- B. Scope 1: consumer app
- C. Scope 3: pre-trained model
- D. Scope 5: self-trained model

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The company changes an existing model with its own data, which is scope 4. A consumer app would be a public service that somebody else built. In scope 3, the existing model stays unchanged. In scope 5, the company would train a model from scratch instead of starting from an existing one.

</details>

## Recap

- **Who did it:** CloudTrail. **How is it set up:** Config
- **Reports of AWS:** Artifact
- **Software, account, design:** Inspector, Trusted Advisor, Well-Architected Tool
- **RAG:** scope 3. **Fine-tuned:** scope 4

### Narration

The auditor comes back a month later, and this time the clinic is ready.
+ Who changed that setting? The team opens CloudTrail. Is it correct now? They open Config.
+ The reports about AWS are already downloaded.
+ The software is scanned, the account is checked, and the design was reviewed before launch.
+ They know their scope, and what it asks of them.
And who allowed this? There's a policy, with a name and a date on it, and the next review is in the calendar.
