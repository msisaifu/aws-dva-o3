# Day 7: Model metrics, business metrics and week 1 review

**Domain:** Fundamentals of AI and ML (20%)

"The model is 97% accurate" sounds excellent, and it can still be useless. Today you learn four numbers that describe a model, and four that describe its value for the business. Then you put the whole of Domain 1 on one sheet.

## Objectives

- [ ] Read a confusion matrix
- [ ] Work out accuracy, precision, recall and F1 score from it
- [ ] Choose the metric that fits the cost of each mistake
- [ ] Recognise overfitting and underfitting from two numbers
- [ ] Explain four business metrics, and why a good model can still fail
- [ ] Write a recall sheet for Domain 1 from memory

## Core concepts

### The confusion matrix

A bank has a model that marks payments as fraud. **Positive** means "the thing we look for", here fraud. It doesn't mean "good". The bank tests 1,000 payments, and 50 of them really are fraud:

| | Model says fraud | Model says normal |
| --- | --- | --- |
| **Really fraud** (50) | 40 **true positives** (TP) | 10 **false negatives** (FN) |
| **Really normal** (950) | 20 **false positives** (FP) | 930 **true negatives** (TN) |

The second word is what the model said. The first word says if it was right. So a false positive is a false alarm, and a false negative is a miss.

### Four metrics

| Metric | Question | Formula | For the bank |
| --- | --- | --- | --- |
| **Accuracy** | How many of all answers are right? | (TP + TN) / all | 970 / 1,000 = 97% |
| **Precision** | When the model says "fraud", how often is it right? | TP / (TP + FP) | 40 / 60 = 67% |
| **Recall** | How much of the real fraud does it find? | TP / (TP + FN) | 40 / 50 = 80% |
| **F1 score** | How good are precision and recall together? | 2 × precision × recall / (precision + recall) | 0.73 |

You need the meaning more than the formula. The F1 score is high only when precision **and** recall are high.

### Why accuracy can mislead

Imagine a model that always says "normal". It is right for 950 of 1,000 payments, so its accuracy is **95%**. Its recall is **0%**, because it finds no fraud at all.

The data here is **imbalanced**: one class is much rarer than the other. Fraud, rare diseases and machine failures are typical examples. In these cases, look at precision, recall and F1 score. Accuracy is fine when the classes are about the same size and both mistakes cost the same.

### Which metric matters when

Ask one question: **which mistake is worse?**

```flow
Which mistake costs more?
A **miss** (false negative): choose **recall** | A **false alarm** (false positive): choose **precision** | Both matter, and the data is imbalanced: choose **F1 score**
Check the result against the business goal
```

| Situation | Worse mistake | Metric |
| --- | --- | --- |
| First screening for a serious disease | A sick person is sent home | Recall |
| Spam filter | An important email disappears | Precision |
| Automatic blocking of customers' accounts | A good customer is locked out | Precision |
| Finding faulty brakes in a factory | A faulty part reaches a car | Recall |

Precision and recall usually pull against each other. The model gives a score, and people set the **threshold** from which the answer is "fraud". A lower threshold finds more fraud, but raises more false alarms. A higher threshold does the opposite.

These metrics are for **classification**. For a number, such as tomorrow's sales, you measure how far the predictions are from the real values. Metrics for generated text come on Day 21.

### Overfitting and underfitting

Compare the result on the training data with the result on new data:

| Accuracy on training data | Accuracy on new data | Meaning |
| --- | --- | --- |
| 99% | 71% | **Overfitting**: the model memorised the examples |
| 62% | 60% | **Underfitting**: the model didn't learn the pattern |
| 91% | 89% | A good fit |

An overfitted model is like a student who learns the answers of old exams by heart. A new question is a problem. More and more varied training data, or a simpler model, can help. An underfitted model is too simple, or its inputs say too little. Better features or a more flexible model can help.

This is why you always evaluate with data that the model hasn't seen.

### Business metrics

Model metrics tell the data team if the model is right. Business metrics tell the company if it is worth the money.

| Metric | What it tells you | Example |
| --- | --- | --- |
| **Cost per user** | What it costs to serve one user | AU$6,000 a month for 3,000 users is AU$2 each |
| **Development cost** | What it costs to build: people, data, training | Three people for four months |
| **Customer feedback** | If users find it helpful | Ratings, complaints, surveys |
| **Return on investment (ROI)** | What you gain compared with what you spend | Benefit AU$80,000, cost AU$50,000: ROI is 60% |

ROI is (benefit − cost) / cost. In the example, 30,000 / 50,000 = 60%.

The two groups can disagree. A recommendation model may be very accurate, but customers find it annoying and sales don't move. Then it has failed the business goal. Another model may be only a little better than the old one, but cost ten times more to run.

### Recall sheet for Domain 1

Cover the right column and explain each line aloud.

| Topic | Remember |
| --- | --- |
| How the terms nest | AI contains ML, ML contains deep learning, and today's GenAI is built on deep learning. Agentic AI uses models to plan and act. |
| Supervised learning | Labelled data. Regression gives a number, classification gives a category. |
| Unsupervised learning | Unlabelled data. Clustering finds groups. |
| Reinforcement learning | Learns from rewards |
| Batch inference | Much data at once, no hurry |
| Real-time inference | An immediate answer, steady traffic |
| Asynchronous inference | Large requests that wait in a queue |
| Serverless inference | Traffic that comes and goes |
| When not to use AI | An exact rule exists, the answer must always be the same, or the cost is higher than the benefit |
| Lifecycle | Goal, data, features, training, tuning, evaluation, deployment, monitoring, re-training |
| MLOps | Repeatable, tracked and monitored ML in production |
| Metrics | Miss is worse: recall. False alarm is worse: precision. |

And the decision for this week:

| Need | Choose |
| --- | --- |
| A clear rule, always the same result | Normal code, no AI |
| A common task: speech, translation, sentiment, forms | A ready-made AI service |
| Create or summarise content, or answer open questions | Amazon Bedrock |
| Your own prediction from your own data, with control | Amazon SageMaker AI |

## Exam traps and keywords

| If you see | Think |
| --- | --- |
| "Must not miss any case", "find as many as possible" | Recall |
| "Avoid false alarms", "minimise false positives" | Precision |
| "Balance precision and recall" | F1 score |
| "Only 1% of the records are fraud" | Imbalanced data: don't trust accuracy |
| "Excellent in training, poor in production" from the first day | Overfitting |
| "Poor on training data too" | Underfitting |
| "Is the project worth the money?" | ROI |

- **Trap: positive means good.** Positive is what you look for, even if it is a disease.
- **Trap: high accuracy means a good model.** With rare events, a model that finds nothing can score 99%.
- **Trap: overfitting and drift are the same.** An overfitted model is weak on new data from the start. With drift, a good model gets worse over time.
- **Trap: F1 score as a business metric.** Managers ask about cost, customers and ROI. F1 score describes only the model.

Older courses also teach **AUC**, the area under the ROC curve. It rates a model across all thresholds: 1 is perfect, and 0.5 is no better than guessing. The current exam guide doesn't name it as an example.

## Hands-on lab

Do Levels 1 to 3 of the lab **`aif-evaluation`**, on **classification metrics**. You work out the metrics by hand first, and then in code. Level 4 belongs to Day 24, and Levels 5 to 8 belong to Day 21.

- [ ] Count TP, FP, FN and TN by hand before you run any code.
- [ ] Work out the four metrics, then compare them with the lab's result.
- [ ] Look for the case where accuracy is high and recall is low. Say why in one sentence.
- [ ] In Step 2.3 you move the threshold. Predict which metric rises before you run it.

Then finish the week:

- [ ] Write the recall sheet for Domain 1 on an empty page, and correct it with the table above.
- [ ] Answer the questions of Days 1–6 that you missed once more. Write down why each wrong option is wrong.
- [ ] For three products that you use, decide: rule, ready-made service, Bedrock or SageMaker AI?

## Flashcards

- What is a false positive? :: The model says yes, but the truth is no. A false alarm.
- What is a false negative? :: The model says no, but the truth is yes. A miss.
- What does precision tell you? :: How many of the model's positive answers are right.
- What does recall tell you? :: How many of the real positive cases the model finds.
- When do you choose the F1 score? :: When precision and recall both matter, especially with imbalanced data.
- Why is accuracy misleading for rare events? :: A model that always says no is almost always right, but finds nothing.
- Which metric fits a first screening for a serious disease? :: Recall, because a miss is worse than a false alarm.
- What happens if you lower the threshold? :: Recall rises or stays the same, and there are usually more false alarms.
- How do you recognise overfitting? :: Very good on training data, much worse on new data.
- How do you recognise underfitting? :: Poor on training data and on new data.
- How do you work out ROI? :: Benefit minus cost, divided by cost.
- Name four business metrics from the exam guide. :: Cost per user, development costs, customer feedback and ROI.

## Sources

- [Exam guide: domain 1](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/ai-practitioner-01-domain1.html)
- [SageMaker AI: classification metrics](https://docs.aws.amazon.com/sagemaker/latest/dg/autopilot-metrics-validation.html)
- [Binary classification](https://docs.aws.amazon.com/machine-learning/latest/dg/binary-classification.html)
- [Underfitting and overfitting](https://docs.aws.amazon.com/machine-learning/latest/dg/model-fit-underfitting-vs-overfitting.html)
- [SageMaker AI inference options](https://docs.aws.amazon.com/sagemaker/latest/dg/deploy-model-options.html)
- [Well-Architected ML lifecycle](https://docs.aws.amazon.com/wellarchitected/latest/machine-learning-lens/machine-learning-lifecycle.html)

## Question 1

**Domain:** Fundamentals of AI and ML
**Topic:** Choosing a model metric

A hospital uses a model to choose which X-rays a doctor must check for a serious lung disease. A missed case can cost a life. An unnecessary check costs a few minutes.

Which metric should the hospital improve first?

- A. Precision
- B. Recall
- C. Accuracy
- D. Cost per user

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Recall shows how many of the real cases the model finds, so improving it reduces misses. Precision reduces unnecessary checks, which are the smaller problem here. Accuracy can look good even when a rare disease is missed. Cost per user is a business metric and says nothing about missed cases.

</details>

## Question 2

**Domain:** Fundamentals of AI and ML
**Topic:** Imbalanced data

A factory tests a model that predicts machine failures. Failures happen in 1% of the records. The model has an accuracy of 99%, but it didn't predict any of the failures.

What does this result show?

- A. The model is ready for production because its accuracy is high
- B. The precision of the model must also be 99%
- C. The recall for failures is 0%, so accuracy is the wrong metric here
- D. The model needs a real-time endpoint to predict failures

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The model says "no failure" every time and is right in 99% of the records, but it finds none of the real failures. High accuracy hides this when one class is rare. Precision isn't 99%, because the model made no correct failure prediction. The type of endpoint changes how predictions are delivered, not what the model has learned.

</details>

## Question 3

**Domain:** Fundamentals of AI and ML
**Topic:** Overfitting and underfitting

A team trains a model to recognise plant diseases. It is right for 98% of the training photos, but for only 65% of new photos taken in the same week.

What is the MOST likely problem?

- A. Overfitting
- B. Underfitting
- C. Concept drift
- D. A threshold that is too low

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Very good results on training data and much weaker results on new data are the sign of overfitting: the model memorised its examples. An underfitted model would also be poor on the training photos. Drift appears over time, but these photos are from the same week. A threshold would affect the training photos too, so it doesn't explain the gap.

</details>

## Question 4

**Domain:** Fundamentals of AI and ML
**Topic:** Business metrics

A company spent AU$200,000 on an AI assistant for its support team. The directors want to know if the money saved by the assistant is worth this cost.

Which metric answers the question?

- A. F1 score
- B. Recall
- C. Customer feedback
- D. Return on investment (ROI)

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** ROI compares the benefit with the cost. F1 score and recall describe how well a model classifies, not its financial value. Customer feedback is a useful business metric, but it shows satisfaction rather than money saved against money spent.

</details>

## Question 5

**Domain:** Fundamentals of AI and ML
**Topic:** Choosing between a rule and AI

An online shop adds a delivery fee of AU$10 to orders under AU$100. Orders of AU$100 or more are delivered free. The result must be correct every time.

Which solution should the shop use?

- A. A classification model trained with Amazon SageMaker AI
- B. A simple rule in the application's code
- C. A foundation model in Amazon Bedrock with a clear prompt
- D. Amazon Personalize with the order history

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The rule is fixed and the result must be exact, so normal code is correct, cheap and easy to test. A trained model gives predictions that can be wrong. A foundation model can also make mistakes and costs money for each request. Amazon Personalize recommends items and doesn't calculate fees.

</details>
