# Day 4: When to use AI, and when not to

**Domain:** Fundamentals of AI and ML (20%)

AI isn't the answer to every problem. The exam often describes a business need and asks what fits: a simple rule, a traditional ML model or a foundation model. Today you learn to decide.

## Objectives

- [ ] Name three ways in which AI adds value
- [ ] Recognise when AI is the wrong choice
- [ ] Choose between regression, classification and clustering
- [ ] Match business problems to real AI applications
- [ ] Choose between traditional ML and a foundation model

## Core concepts

### Where AI adds value

| Value | Meaning | Example |
| --- | --- | --- |
| **Decision support** | AI gives a person better information, and the person decides | A model marks X-rays that a doctor should check first |
| **Scalability** | The work grows, but the team doesn't have to | Sorting a million emails a day |
| **Automation** | A repeated task runs by itself | Reading invoices and filling in a form |

AI fits well when two things are true:

- **You can't write the rules.** Nobody can list every sign of a spam email, but thousands of examples show the pattern.
- **You can't scale by hand.** A person can check a hundred photos, but not ten million.

You also need enough good data, and a business that can live with some mistakes.

### When AI is the wrong choice

ML gives a **prediction**, and a prediction can be wrong. AI is a poor choice when:

- **An exact result is required.** Tax, interest and payroll follow fixed formulas. Use normal code. A **deterministic** system gives the same, correct result for the same input every time.
- **A simple rule is enough.** "Free delivery above AU$50" needs one line of code.
- **The cost is higher than the benefit.** Count data, development, running costs and maintenance, then compare them with what you save.
- **There isn't enough suitable data**, and no ready model fits.
- **A mistake would be too serious**, and nobody can check the result.
- **Every decision must be fully explained**, and the model can't do that.

**Example of cost against benefit:** a model would cost AU$60,000 a year and save 100 hours of work, worth AU$5,000. Don't build it, even if it would work perfectly.

### Three techniques

| Technique | Question it answers | Result | Learning type | Example |
| --- | --- | --- | --- | --- |
| **Regression** | How much? How many? | A number | Supervised | The price of a house |
| **Classification** | Which category? | A category from a known list | Supervised | Spam or not spam |
| **Clustering** | Which items belong together? | Groups that nobody defined before | Unsupervised | Groups of similar customers |

- **Binary** classification has two categories, such as fraud or not fraud. **Multiclass** classification has more, such as book, film or clothing.
- The result decides the technique, not the subject. "How many days until this machine fails?" is regression. "Will it fail this week?" is classification.
- Classification and clustering both put items in groups. In classification, **you know the categories first**. In clustering, the model discovers the groups.

### Real applications

| Application | What it does | Business example |
| --- | --- | --- |
| **Computer vision** | Understands images and video | Find damaged products on a line |
| **NLP** | Understands language | Find the mood of reviews |
| **Speech recognition** | Turns speech into text | Subtitles for a meeting |
| **Recommendations** | Suggests what a person may like | "Customers also bought" |
| **Fraud detection** | Finds suspicious activity | Stop a strange card payment |
| **Forecasting** | Predicts future values from past ones | Demand for next month |
| **Knowledge bases** | Let people ask questions about company documents | "What is our leave policy?" |
| **Agentic AI** | Completes several steps towards a goal | Handle a refund from start to finish |

Day 5 covers the ready-made AWS services for many of these. Older courses also teach two services that are **closed to new customers**: Amazon Forecast and Amazon Fraud Detector. Neither is in the exam guide's list of in-scope services. The use cases still are, so learn the problem type. Amazon SageMaker AI can handle both.

### Traditional ML or a foundation model?

A **traditional ML model** is trained for one task, usually on your own data. A **foundation model (FM)** is a very large model that was trained on wide, general data. It can do many tasks without new training.

| Question | Traditional ML | Foundation model |
| --- | --- | --- |
| Typical task | One narrow prediction | Many tasks: write, summarise, answer, chat |
| Typical data | Structured tables | Text, images and other unstructured data |
| Your own training data | Needed | Often not needed to start |
| Same input, same answer? | Usually | Not always |
| Explain a decision | Easier, above all with simple models | Hard |
| Cost of each prediction | Usually low | Usually higher for each request |
| Speed to a first version | Slower: collect data and train | Fast: write a prompt |

Three kinds of limits often decide the question:

- **Regulation.** A bank may have to give a reason for each refused loan.
- **Explainability.** This means that people can understand why a model gave a result. A simple model, such as a small decision tree, can show its steps. A decision tree is a chain of yes/no questions that ends in a result.
- **Operational constraints.** These include cost, response time, available skills and where the model must run. A small model can work on a device without a network.

### A way to decide

```flow
Can a fixed rule or formula solve it exactly?
**Yes**: write normal code | **No**: continue
Is the benefit greater than the cost, and are some mistakes acceptable?
**No**: don't use AI, or keep a person in charge | **Yes**: continue
What must the result be?
**A number, category or group from tables**: traditional ML | **New content, conversation or free text**: foundation model
```

This is a starting point, not a law. Combinations are common: a rule checks the limit, a model gives a score, and a person decides the difficult cases.

## Exam traps and keywords

| If you see | Think |
| --- | --- |
| "Exact", "deterministic", "fixed formula" | Rules in normal code, no AI |
| "Predict a price, amount or temperature" | Regression |
| "Assign to one of these categories" | Classification |
| "Discover customer segments, no labels" | Clustering |
| "Must explain each decision to a regulator" | A simple, explainable traditional model |
| "Summarise, draft, chat" | Foundation model |
| "Structured historical data, one prediction" | Traditional ML |
| "A person makes the final decision" | Decision support |

- **Trap: the newest technology is the best answer.** The exam rewards the simplest solution that meets the need.
- **Trap: a foundation model for exact calculations.** Its answer can be wrong and can change. Use code.
- **Trap: any number means regression.** A code such as "category 3" is a category, so that is classification.
- **Trap: clustering sorts items into your categories.** It finds its own groups.
- **Trap: a more accurate model always wins.** If the law requires an explanation, a model that nobody can explain may not be allowed.

## Hands-on lab

This is a paper exercise. Take about 35 minutes.

- [ ] Write a one-page decision guide with three columns: rule, traditional ML and foundation model. In each column, write when to use it, when not to, and two examples.
- [ ] Add five questions at the top that you would ask a manager before you start.
- [ ] Test your guide on the six cases below. Cover the model answer first.
- [ ] Change your guide where it gave a wrong answer or no answer.

The cases:

1. Calculate the sales tax on an invoice.
2. Estimate the sale price of a used car from its age, distance and brand.
3. Draft a polite reply to each customer email.
4. Decide on loans. The law requires a clear reason for each refusal.
5. Find natural groups among 80,000 members of a sports club.
6. Send a reminder three days before a bill is due.

| Case | Model answer | Reason |
| --- | --- | --- |
| 1 | Rule | An exact formula, and mistakes aren't acceptable |
| 2 | Traditional ML, regression | A number from structured data |
| 3 | Foundation model | New text for many different messages |
| 4 | Traditional ML, a simple explainable classifier, with a person for difficult cases | Two categories, and a reason is required |
| 5 | Traditional ML, clustering | Groups that nobody has defined |
| 6 | Rule | A simple date calculation |

**Model questions for the manager:** What decision or task will improve? What happens when the answer is wrong? Do we need to explain it? What data do we have? What is it worth in a year, and what may it cost?

## Flashcards

- Name three ways in which AI adds value. :: Decision support, scalability and automation.
- What does deterministic mean? :: The same input always gives the same result.
- What should you use for a payroll calculation? :: Fixed rules in normal code, not AI.
- What does regression predict? :: A number.
- What does classification predict? :: A category from a known list.
- What does clustering do? :: It finds groups in data without labels.
- "Will this customer leave: yes or no?" Which technique? :: Binary classification.
- What is a foundation model? :: A very large model trained on wide data, which can do many tasks.
- What does explainability mean? :: People can understand why a model gave a result.
- When is traditional ML often better than a foundation model? :: For one narrow prediction from structured data, or when decisions must be explained.
- Are Amazon Forecast and Amazon Fraud Detector open to new customers? :: No, both are closed to new customers.

## Sources

- [Exam guide: domain 1](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/ai-practitioner-01-domain1.html)
- [In-scope services](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/aif-01-in-scope-services.html)
- [When to use machine learning](https://docs.aws.amazon.com/machine-learning/latest/dg/when-to-use-machine-learning.html)
- [Types of ML models](https://docs.aws.amazon.com/machine-learning/latest/dg/types-of-ml-models.html)
- [Supervised and unsupervised learning compared](https://aws.amazon.com/compare/the-difference-between-machine-learning-supervised-and-unsupervised/)
- [What are foundation models?](https://aws.amazon.com/what-is/foundation-models/)
- [Data differences between generative AI and traditional ML](https://docs.aws.amazon.com/prescriptive-guidance/latest/strategy-data-considerations-gen-ai/differences.html)
- [Amazon Bedrock or Amazon SageMaker AI?](https://docs.aws.amazon.com/decision-guides/latest/decision-guides/bedrock-or-sagemaker.html)
- [Amazon Forecast availability](https://docs.aws.amazon.com/forecast/latest/dg/what-is-forecast.html)
- [Amazon Fraud Detector availability](https://docs.aws.amazon.com/frauddetector/latest/ug/what-is-frauddetector.html)

## Question 1

**Domain:** Fundamentals of AI and ML
**Topic:** When not to use AI

A company must calculate the interest on savings accounts with a formula that is fixed in the contract. The result must be exact and the same each time.

Which solution is MOST suitable?

- A. A program that applies the formula
- B. A foundation model with a detailed prompt
- C. A regression model trained on past interest
- D. A clustering model that groups the accounts

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** A known formula with an exact result needs normal code, not a prediction. A foundation model can make mistakes and vary its answers. A regression model only estimates the number. Clustering finds similar accounts and calculates no interest.

</details>

## Question 2

**Domain:** Fundamentals of AI and ML
**Topic:** ML techniques

An energy company wants to predict how many kilowatt-hours each home will use next month. It has five years of past usage.

Which ML technique should the company use?

- A. Clustering
- B. Binary classification
- C. Regression
- D. Multiclass classification

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The result is a number, so this is regression. Clustering finds groups in data without labels. Both kinds of classification choose a category from a known list, not an amount.

</details>

## Question 3

**Domain:** Fundamentals of AI and ML
**Topic:** Traditional ML or foundation model

A lender wants to predict from structured historical data whether an applicant will repay. A regulator requires a clear explanation of how each factor affected each decision.

Which approach meets these requirements BEST?

- A. A foundation model that writes a reason for each decision
- B. An image generation model based on diffusion
- C. A large neural network chosen only for its accuracy
- D. A simple traditional model, such as a small decision tree

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** A small decision tree suits structured data and shows the steps behind each result. A foundation model can write a convincing reason that isn't the real cause of its answer. Image generation has nothing to do with the task. A large neural network may be accurate, but its decisions are hard to explain.

</details>

## Question 4

**Domain:** Fundamentals of AI and ML
**Topic:** ML techniques

A streaming company has data about what its members watch. It wants to discover natural groups of members for its marketing. It has no list of groups and no labels.

Which technique fits this need?

- A. Regression
- B. Clustering
- C. Classification
- D. Speech recognition

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Clustering discovers groups in data without labels. Regression predicts a number. Classification needs categories that are known before training. Speech recognition turns speech into text.

</details>

## Question 5

**Domain:** Fundamentals of AI and ML
**Topic:** Where AI adds value

A manager lists five tasks and wants to use AI only where it adds value.

Which TWO tasks are good candidates for AI? (Select TWO.)

- A. Adding the lines of an invoice to get the exact total
- B. Finding damaged products in thousands of photos each hour
- C. Blocking a login after five wrong passwords
- D. Applying a fixed 10% discount to orders above AU$100
- E. Marking unusual insurance claims for an expert to check

<details>
<summary>Answer</summary>

**Answer:** B, E

**Explanation:** Damage in photos and unusual claims are patterns that are hard to describe with rules. AI brings scale to the first task and supports a person's decision in the second. An exact total, a limit on login attempts and a fixed discount are simple rules that normal code handles exactly.

</details>
