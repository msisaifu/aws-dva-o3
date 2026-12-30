# Day 24: Responsible AI: risks, model choice and detection tools

**Domain:** Guidelines for Responsible AI (14%)

Yesterday was about what responsible AI is. Today is about what can go wrong for a business, how to choose a model with care for the environment, and how to find bias and false answers. Several AWS tools in this area no longer accept new customers, so you also learn their current status.

## Objectives

- [ ] Recognise the legal and business risks of generative AI, with one way to reduce each
- [ ] Choose a model with its environmental effect in mind
- [ ] Explain label quality analysis, human audits and subgroup analysis
- [ ] Say what SageMaker Clarify, SageMaker Model Monitor and Amazon A2I do, and who can still use them
- [ ] Name an alternative for a new customer

## Core concepts

### Legal and business risks of generative AI

| Risk | Example | Ways to reduce it |
| --- | --- | --- |
| **Intellectual property (IP) claims** | A generated image looks like a protected character | Check licences and terms, review before publishing, choose a service with indemnity |
| **Biased outputs** | Job adverts written by AI address only men | Test with different groups, human review |
| **Loss of customer trust** | A chatbot insults a customer, and the screenshot spreads | Guardrails, clear notice that it is AI, an easy way to reach a person |
| **End-user risk** | A user follows harmful medical advice | Limit the use case, block topics, add warnings and human help |
| **Hallucinations** | An assistant quotes a law that doesn't exist | Ground answers in sources, check outputs |

A **hallucination** is an answer that sounds convincing but is false. Day 27 covers how to detect them.

**Indemnity** is a promise to defend you against a claim. AWS offers it for IP claims about the output of certain AWS generative AI services, listed in its Service Terms. It has conditions: for example, it doesn't cover you if your own input infringes someone's rights, or if you don't use the available filters. It also doesn't cover trademark claims, or claims caused by your own fine-tuning of the model. It doesn't cover every model on Amazon Bedrock, so read the terms.

The company that uses AI stays responsible to its customers. "The model said so" is not a defence.

### Choosing a model responsibly

Training and running large models uses electricity, and cooling the data centres can use water. A model that is larger than the task needs wastes both, and money too.

- **Ask first whether you need generative AI.** A search or a simple rule may do the job with far fewer resources.
- **Choose the smallest model that meets the requirement.** Test a small one first.
- **Reuse before you train.** Prompting or fine-tuning an existing model needs far less computing than training a new one.
- **Use distillation where it fits.** A small model learns from a large one (Day 20).
- **Avoid idle resources.** Managed and serverless services, and automatic scaling, use capacity only when it is needed.

Sustainability is one criterion beside quality, fairness, cost and licence. The most accurate model isn't always the most responsible choice.

### Three ways to detect problems

- **Label quality analysis** checks whether the "correct answers" in the data are correct. Let several people label the same items and compare. Low agreement means unclear instructions or a subjective task. Wrong labels teach the model wrong lessons.
- **Human audits** are regular reviews by people of a sample of inputs and outputs. People notice tone, context and unfairness that a number misses. The auditors should have different backgrounds.
- **Subgroup analysis** calculates the same metric separately for each group. It finds what an average hides.

An example of subgroup analysis:

| Group | Cases | Correct | Accuracy |
| --- | ---: | ---: | ---: |
| A | 800 | 760 | 95% |
| B | 200 | 140 | 70% |
| **All** | 1,000 | 900 | **90%** |

90% sounds good. But the model is wrong for 5% of group A and 30% of group B, which is six times as often.

These checks aren't a single event. Data and users change after the launch, and results slowly get worse. This is called **drift**:

```flow
**Before training**: check labels and the balance of groups
**Before launch**: compare groups, test for truthfulness, let people review
**In production**: monitor for drift and audit samples
Results stay good: keep monitoring | Results get worse: investigate, correct the data, train again
```

### AWS tools and their status

Older courses teach the first four tools as the standard answer. **As of December 2026, all four are closed to new customers.** Existing customers can continue to use them. AWS maintains their security and availability, but plans no new features.

| Tool | What it does | Status |
| --- | --- | --- |
| **Amazon SageMaker Clarify** | Finds **bias** in data and models, and **explains** which features influenced a prediction | Closed to new customers |
| **Amazon SageMaker Model Monitor** | Watches models **in production** for drift in data quality, model quality, bias and feature influence | Closed to new customers |
| **Amazon Augmented AI (A2I)** | Sends uncertain predictions, or a random sample, to **people for review** | Closed to new customers |
| **Amazon SageMaker Ground Truth** | Organises people to **label** training data | Closed to new customers |
| **Amazon Bedrock Evaluations** | Tests models and RAG systems with metrics, a judge model or human reviewers | Available |
| **Amazon Bedrock Guardrails** | Filters harmful or unsupported content while the application runs | Available |

What a new customer can use instead:

- **Bias in a predictive model:** calculate the bias metrics in your own code. AWS points to common open-source libraries, and to **SHAP** for explanations. SHAP is the library that Clarify itself uses.
- **Drift in production:** the open-source monitoring solutions that AWS publishes for SageMaker AI, with **Amazon CloudWatch** for metrics and alarms.
- **Generative AI:** Amazon Bedrock Evaluations before the launch, and Amazon Bedrock Guardrails at runtime. They **don't replace** bias detection for a predictive model, such as a loan model.
- **Human review:** a review step in your own workflow. For example, AWS Step Functions can wait until a person approves.

**For the exam:** version 1.2 of the exam guide names the methods, but none of the four closed tools in its responsible AI objectives. Practice questions may still use them. So learn what each does, and choose by function: Clarify for bias and explanation, Model Monitor for drift, A2I for human review.

## Exam traps and keywords

| If you see | Think |
| --- | --- |
| "Output resembles protected work" | Intellectual property risk |
| "Convincing but false" | Hallucination |
| "Reduce the environmental effect" | Smallest suitable model, no training from scratch |
| "Good on average, poor for one group" | Subgroup analysis |
| "Annotators disagree" | Label quality analysis |
| "Detect bias and explain predictions" | SageMaker Clarify (existing customers) |
| "Quality falls after deployment" | Drift, SageMaker Model Monitor (existing customers) |
| "People review low-confidence predictions" | Human review, Amazon A2I (existing customers) |
| "New customer compares foundation models" | Amazon Bedrock Evaluations |

- **Trap: Clarify and Model Monitor are the same.** Clarify analyses bias and explains. Model Monitor watches over time in production, and it uses Clarify for the bias and feature influence parts.
- **Trap: closed to new customers means switched off.** Existing customers keep working with it.
- **Trap: Bedrock Evaluations replaces Clarify for everything.** It is for foundation models and RAG, not for a predictive model on table data.
- **Trap: a check before launch is enough.** Drift appears later.

## Hands-on lab

Do Level 4 of the lab `aif-evaluation`, on comparing groups. It needs no closed service, because subgroup analysis is simple counting.

- [ ] Look at the overall accuracy first, and write down whether you would release the model.
- [ ] Calculate the metric for each group. Find the group with the worst result.
- [ ] Look at the type of error too: is a group rejected wrongly, or accepted wrongly?
- [ ] Check the number of cases in each group. With very few cases, a difference may be chance.
- [ ] Write one possible cause in the data, and one action that you would take.
- [ ] Decide again about the release, and explain your decision in two sentences.

## Flashcards

- Name five risks of generative AI for a business. :: IP claims, biased outputs, loss of customer trust, end-user risk and hallucinations.
- What is a hallucination? :: An answer that sounds convincing but is false.
- What is the most sustainable model choice? :: The smallest existing model that meets the requirement, if generative AI is needed at all.
- What is subgroup analysis? :: Calculating the same metric for each group separately, to find differences that an average hides.
- What does label quality analysis check? :: Whether the labels in the data are correct and consistent, for example by comparing several annotators.
- What does SageMaker Clarify do? :: It detects bias in data and models, and explains predictions. It is closed to new customers.
- What does SageMaker Model Monitor do? :: It detects drift of models in production. It is closed to new customers.
- What does Amazon A2I do? :: It routes predictions to people for review. It is closed to new customers.
- Can existing customers still use Clarify, Model Monitor and A2I? :: Yes, but AWS plans no new features.
- Which managed service evaluates foundation models for a new customer? :: Amazon Bedrock Evaluations.
- What is drift? :: Results or data slowly change after deployment, so the model fits reality less well.

## Sources

- [Exam guide: domain 4](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/ai-practitioner-01-domain4.html)
- [SageMaker Clarify](https://docs.aws.amazon.com/sagemaker/latest/dg/clarify-configure-processing-jobs.html)
- [Clarify availability change](https://docs.aws.amazon.com/sagemaker/latest/dg/clarify-availability-change.html)
- [SageMaker Model Monitor](https://docs.aws.amazon.com/sagemaker/latest/dg/model-monitor.html)
- [Model Monitor availability change](https://docs.aws.amazon.com/sagemaker/latest/dg/model-monitor-availability-change.html)
- [Amazon Augmented AI](https://docs.aws.amazon.com/sagemaker/latest/dg/a2i-use-augmented-ai-a2i-human-review-loops.html)
- [SageMaker Ground Truth](https://docs.aws.amazon.com/sagemaker/latest/dg/sms.html)
- [Amazon Bedrock Evaluations](https://docs.aws.amazon.com/bedrock/latest/userguide/evaluation.html)
- [AWS Service Terms, section 50.10](https://aws.amazon.com/service-terms/)
- [Generative AI Lens: sustainability](https://docs.aws.amazon.com/wellarchitected/latest/generative-ai-lens/sustainability.html)
- [Generative AI Lens: smaller models](https://docs.aws.amazon.com/wellarchitected/latest/generative-ai-lens/gensus03-bp01.html)

## Question 1

**Domain:** Guidelines for Responsible AI
**Topic:** Legal risks

A marketing team uses generative AI to create a logo. After publication, another company says that the logo copies its registered design.

Which risk of generative AI does this describe?

- A. Hallucination
- B. Intellectual property infringement
- C. Data drift
- D. Underfitting

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The claim says that generated output copies protected work, which is an intellectual property risk. A hallucination is a false statement. Data drift is a change in data after deployment. Underfitting is a model that is too simple for its task.

</details>

## Question 2

**Domain:** Guidelines for Responsible AI
**Topic:** Subgroup analysis

An insurer's model approves claims with 93% overall accuracy. Older customers complain that their valid claims are often rejected. The insurer wants to find out whether the model treats age groups differently.

What should the insurer do first?

- A. Retrain the model on more claims from the same source
- B. Increase the number of claims processed each day
- C. Remove the age column and release the model again
- D. Calculate the rate of wrong rejections for each age group

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Subgroup analysis compares the same metric between groups and shows whether the complaint is justified. Training on more of the same data acts before the problem is understood, and may repeat it. Processing more claims doesn't measure anything. Removing the column can leave proxies for age, and doesn't show whether a difference exists.

</details>

## Question 3

**Domain:** Guidelines for Responsible AI
**Topic:** Label quality analysis

Before a company trains a model, three people mark the same 500 comments as "polite" or "rude". They disagree on a third of the comments. The company then rewrites the instructions for this work.

Which method did the company use to find the problem?

- A. Label quality analysis
- B. Subgroup analysis
- C. Drift monitoring
- D. Model distillation

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Label quality analysis checks whether the answers in the data are correct and consistent, for example by comparing several people's labels. Subgroup analysis compares a model's results for different groups. Drift monitoring looks for changes after a model is deployed, and this model isn't trained yet. Distillation creates a smaller model and checks nothing.

</details>

## Question 4

**Domain:** Guidelines for Responsible AI
**Topic:** Monitoring tools

A bank has used Amazon SageMaker AI and its monitoring features for several years. It wants to keep using a SageMaker feature that alerts the team when the quality of a deployed model's predictions falls.

Which feature provides this?

- A. Amazon SageMaker Ground Truth
- B. Amazon SageMaker Model Cards
- C. Amazon SageMaker Model Monitor
- D. Amazon SageMaker JumpStart

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Model Monitor watches models in production and alerts when quality drifts. It is closed to new customers, but this bank is an existing one and can continue. Ground Truth organises the labelling of training data. Model Cards document a model. JumpStart offers existing models to start from.

</details>

## Question 5

**Domain:** Guidelines for Responsible AI
**Topic:** Detection tools for new customers

A start-up opens its first AWS account in December 2026. It will build a text assistant on Amazon Bedrock. It wants to compare models for toxicity before the launch, and to filter harmful answers afterwards.

Which TWO features should it use? (Select TWO.)

- A. Amazon SageMaker Clarify
- B. Amazon Bedrock Guardrails
- C. Amazon Augmented AI
- D. Amazon SageMaker Model Monitor
- E. Amazon Bedrock Evaluations

<details>
<summary>Answer</summary>

**Answer:** B, E

**Explanation:** Bedrock Evaluations tests and compares foundation models before the launch, and Bedrock Guardrails filters inputs and outputs at runtime. Both are open to new customers. Clarify, Augmented AI and Model Monitor no longer accept new customers. Augmented AI and Model Monitor also have other purposes: human review and drift.

</details>
