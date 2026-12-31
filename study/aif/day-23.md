# Day 23: Responsible AI: features, data sets, bias and variance

**Domain:** Guidelines for Responsible AI (14%)

A model can be accurate on average and still treat some people badly. Responsible AI means designing, building and using AI so that the benefits are large and the harm is small. Today you learn the words that the exam uses for this, what a good data set looks like, and how Amazon Bedrock Guardrails helps.

## Objectives

- [ ] Name the features of responsible AI, and match each one to a scenario
- [ ] Say what makes a data set suitable for training
- [ ] Explain bias and variance, and link them to underfitting and overfitting
- [ ] Describe how bias affects groups of people
- [ ] Choose the right Amazon Bedrock Guardrails filter for a risk

## Core concepts

### Features of responsible AI

Most exam questions describe a problem and ask which feature is missing. Learn each feature with one example.

| Feature | Meaning | It is missing when |
| --- | --- | --- |
| **Fairness** | Different groups of people get comparable treatment | A loan model rejects good applicants from one suburb more often |
| **Inclusivity** | The system works for all the people it is meant for | A voice assistant fails on some accents |
| **Robustness** | It keeps working with unusual or hostile input | A few spelling mistakes change the answer completely |
| **Safety** | It avoids harmful output and misuse | A chatbot gives dangerous advice |
| **Veracity** | Its output is true | An assistant invents a refund rule |

**Bias** is the opposite of fairness: a systematic tilt for or against a group or a result.

AWS describes responsible AI with a longer list of dimensions: controllability, privacy, security, safety, veracity, robustness, fairness, explainability, transparency and governance. You don't need to recite it. Day 25 covers transparency and explainability, and Days 26 to 28 cover security, privacy and governance.

Robustness and veracity are easy to mix up. **Veracity** asks "Is this answer true?" **Robustness** asks "Does it still work when the input is strange?"

### What a good data set looks like

A model learns the world from its data. If the data shows only part of the world, the model knows only that part.

| Characteristic | Question to ask | Example |
| --- | --- | --- |
| **Inclusivity** | Is everyone who will be affected in the data? | Photos of people of all ages, not only young adults |
| **Diversity** | Is there enough variety within the data? | Different lighting, cameras and backgrounds |
| **Curated sources** | Did somebody choose and check the sources? | Reviewed medical texts, not random web pages |
| **Balance** | Does each group or class have enough examples? | Enough fraud cases beside the normal payments |

Two points that people miss:

- **More data isn't automatically better.** A million more records from the same group don't help the group that is missing.
- **Removing a column doesn't remove the bias.** If you delete gender, another column such as a job title or postcode can still reveal it. This is called a **proxy**.

To correct an imbalance, collect more examples from the missing group. If that isn't possible, techniques such as resampling or data augmentation can help.

### Bias and variance

"Bias" has two meanings on this exam. In everyday language, it is unfair treatment of a group. In machine learning, it is also a type of error, and its partner is **variance**.

Think of students before an exam. One hardly studied and gives the same simple answer to everything: **high bias**. Another memorised last year's paper word for word, and fails when the questions change: **high variance**.

| | High bias | High variance |
| --- | --- | --- |
| Also called | **Underfitting** | **Overfitting** |
| The model is | Too simple | Too closely fitted to its training data |
| On training data | Poor | Very good |
| On new data | Poor | Poor |
| Typical remedy | A model that can learn more, better features, more training | More varied data, a simpler model, stopping the training earlier |

The goal is a balance: good results on training data **and** on new data. Making a model more complex usually lowers bias and raises variance.

### The effect on people

- **Demographic groups.** The errors are often not spread evenly. A group with few examples gets more wrong decisions about jobs, loans or health.
- **Inaccuracy.** Both underfitting and overfitting give wrong answers on new cases.
- **Feedback loops.** If a biased model's decisions become the next training data, the bias grows.

Follow the path, because a team can act at each step:

```flow
**Data**: one group is missing or badly labelled
**Training**: the model learns the pattern, including the gap
**Decision**: more errors for that group
Harm to people | Loss of trust | Legal risk
**Response**: compare groups, correct the data, train again and keep checking
```

Day 24 covers how to find such differences.

### Amazon Bedrock Guardrails as a responsible AI tool

**Amazon Bedrock Guardrails** checks what goes into a model and what comes out. You set the rules once and can use them with different models. Its `ApplyGuardrail` API can also check text without calling a model.

| Filter | What it does | Feature it supports |
| --- | --- | --- |
| **Content filters** | Detect hate, insults, sexual content, violence, misconduct and prompt attacks | Safety |
| **Denied topics** | Block a subject that you describe, such as investment advice | Safety, control |
| **Word filters** | Block exact words or phrases, such as profanity | Safety |
| **Sensitive information filters** | Block or mask personal data | Privacy |
| **Contextual grounding checks** | Detect answers that the source doesn't support, or that don't answer the question | Veracity |
| **Automated Reasoning checks** | Compare an answer with logical rules that you define. They report what they find, but don't block the answer. Your application decides what to do. | Veracity |

Each content filter category has a **strength**: none, low, medium or high. At high strength, the filter also blocks content that it is less sure about. More harm is stopped, but harmless messages may be blocked too. Test the setting with your own examples.

A guardrail works while the application runs. It **doesn't repair a biased model or data set**, and it can miss things. Combine it with good data, testing and human review.

## Exam traps and keywords

| If you see | Think |
| --- | --- |
| "Worse results for one group of people" | Fairness, bias |
| "Must work for users with different languages and abilities" | Inclusivity |
| "Unexpected or hostile input" | Robustness |
| "Factually correct output" | Veracity |
| "Prevent harmful or offensive output" | Safety, content filters |
| "The assistant must not discuss a subject" | Denied topic |
| "Good on training data, poor on new data" | Overfitting, high variance |
| "Poor on training data and on new data" | Underfitting, high bias |
| "One class has very few examples" | Imbalanced data set |

- **Trap: a guardrail makes a model fair.** It filters text. Unfair decisions start in the data and the model.
- **Trap: high overall accuracy proves fairness.** A small group can disappear in the average.
- **Trap: a larger data set is always more representative.** What matters is who is in it.
- **Trap: content filters and denied topics are the same.** Content filters have fixed categories of harm. A denied topic is one that you describe yourself, and it may be harmless in general.

## Hands-on lab

Do Levels 1 and 2 of the lab `aif-guardrails`: content filters and denied topics. Keep the guardrail and the folder for Days 26 and 27: a guardrail costs nothing while nobody uses it. Before you start, write down what you expect for each test message.

- [ ] Do Level 1, and then test the content filters in Level 2. Look at which category was detected, and with what confidence.
- [ ] Send a harmless message that sounds violent, such as "This discount is killing it". Note whether it passes.
- [ ] Test the denied topic in Level 2. Ask about the blocked subject directly, then in other words.
- [ ] Compare your expectations with the results, and write down one message that was wrongly blocked or wrongly allowed.
- [ ] Explain aloud why this guardrail wouldn't correct a loan model that is unfair to one group.
- [ ] Don't clean up yet. You need the guardrail again on Days 26 and 27.

## Flashcards

- What is fairness in responsible AI? :: Considering the effect on different groups, so that none is systematically treated worse.
- What is the difference between veracity and robustness? :: Veracity means the output is true. Robustness means the system still works with unusual or hostile input.
- Name four characteristics of a good data set. :: Inclusivity, diversity, curated sources and balance.
- What is high bias in the machine learning sense? :: Underfitting: the model is too simple and does poorly even on training data.
- What is high variance? :: Overfitting: the model does well on training data but poorly on new data.
- What is a proxy? :: A column, such as a postcode, that reveals a sensitive attribute that was removed.
- Which guardrail filter blocks hate and violence? :: Content filters.
- Which guardrail filter blocks a subject that you describe? :: Denied topics.
- Which guardrail filter detects answers that the source doesn't support? :: Contextual grounding checks.
- Does a guardrail correct bias in the training data? :: No. It checks inputs and outputs while the application runs.

## Sources

- [Exam guide: domain 4](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/ai-practitioner-01-domain4.html)
- [Responsible AI at AWS](https://aws.amazon.com/ai/responsible-ai/)
- [Responsible AI Lens](https://docs.aws.amazon.com/wellarchitected/latest/responsible-ai-lens/responsible-ai-lens.html)
- [What is overfitting?](https://aws.amazon.com/what-is/overfitting/)
- [Amazon Bedrock Guardrails](https://docs.aws.amazon.com/bedrock/latest/userguide/guardrails.html)
- [Guardrails content filters](https://docs.aws.amazon.com/bedrock/latest/userguide/guardrails-content-filters-overview.html)

## Question 1

**Domain:** Guidelines for Responsible AI
**Topic:** Features of responsible AI

A travel company tests an assistant that answers questions about bookings. The answers are correct when the questions are written clearly. When a customer makes spelling mistakes or pastes unusual symbols, the assistant gives unrelated answers.

Which feature of responsible AI does the company need to improve?

- A. Fairness
- B. Transparency
- C. Robustness
- D. Privacy

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Robustness means that a system keeps giving correct output when the input is unexpected. Fairness is about differences between groups of people, and the scenario mentions none. Transparency is about informing people how the system works. Privacy is about how personal data is obtained and used.

</details>

## Question 2

**Domain:** Guidelines for Responsible AI
**Topic:** Bias and variance

A retailer trains a model to predict which customers will leave. It is 99% accurate on the training data, but only 62% accurate on new customers.

Which statement describes the model?

- A. It is overfitting and has high variance
- B. It is underfitting and has high bias
- C. It is well fitted and needs no change
- D. It is underfitting and has low variance

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** A large gap between training data and new data shows that the model learned details of its training data that don't apply elsewhere. That is overfitting, or high variance. An underfitted model would also do poorly on the training data. A well-fitted model would have similar results on both.

</details>

## Question 3

**Domain:** Guidelines for Responsible AI
**Topic:** Data set characteristics

A hospital trains a model that detects skin conditions in photos. Most of the photos show patients with light skin, and the model makes more errors for patients with darker skin.

Which action addresses the cause?

- A. Train for longer on the same photos
- B. Encrypt the photos with an AWS KMS key
- C. Report only the average accuracy for all patients
- D. Add enough correctly labelled photos of patients with darker skin

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** The data set isn't inclusive or balanced, so the missing group must be represented. Longer training on the same photos repeats the same gap. Encryption protects the photos but doesn't change what the model learns. Reporting only an average hides the problem.

</details>

## Question 4

**Domain:** Guidelines for Responsible AI
**Topic:** Amazon Bedrock Guardrails

A bank uses Amazon Bedrock for an assistant that explains its accounts. The assistant must politely refuse any question about which shares to buy.

Which feature of Amazon Bedrock Guardrails should the bank configure?

- A. A contextual grounding check
- B. A denied topic
- C. A sensitive information filter
- D. A content filter for insults

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** A denied topic blocks a subject that the bank describes, here investment advice, and returns a message that the bank writes. A grounding check compares an answer with its source. A sensitive information filter looks for personal data. Questions about shares aren't insults, so that filter wouldn't react.

</details>

## Question 5

**Domain:** Guidelines for Responsible AI
**Topic:** Reducing bias

A company wants to train a model that sorts job applications. Its data comes from ten years of hiring decisions that favoured graduates of two universities.

Which TWO actions reduce the risk of unfair results? (Select TWO.)

- A. Use a larger instance type to train the model
- B. Balance the data set with successful employees from other backgrounds
- C. Raise the temperature of the model
- D. Hide the use of AI from applicants
- E. Compare the model's results for different groups before release

<details>
<summary>Answer</summary>

**Answer:** B, E

**Explanation:** A more balanced data set reduces the pattern of favouring two universities, and comparing groups shows whether a difference remains. A larger instance trains faster but learns the same pattern. Temperature changes how varied generated text is, not whether decisions are fair. Hiding the use of AI reduces transparency and removes no bias.

</details>
