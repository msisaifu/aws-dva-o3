# The machine learning lifecycle and model metrics

**Sources:** aif/day-06.md, aif/day-07.md

## A bakery with too much bread

```flow
**Business goal:** throw away 20% less bread
**Prepare the data:** collect, explore, clean
**Build the model:** train, tune, evaluate
**Deploy** it, and **monitor** it
Quality drops: **re-train**
```

### Narration

Every evening, a bakery throws away bread. The owner wants to know how much to bake tomorrow. Let's follow that project from start to finish.
+ It doesn't start with an algorithm. It starts with a goal that you can measure, such as twenty percent less waste.
+ Then you need data. Sales, weather, holidays.
+ Next, you build the model, and test it.
+ If it's good enough, it goes to work, and somebody keeps watching it.
+ And when its quality drops, you train it again with new data.
So this is a loop, not a straight line. A model is never really finished.

## Getting the data ready

- **Exploring:** charts show patterns and problems
- **Pre-processing:** clean it, in one format
- **Feature engineering:** create useful inputs

### Narration

Most mistakes begin here, long before the training.
+ First you look. A chart shows that Saturdays are busy, and that all of March is missing. This is called exploratory data analysis.
+ Then you clean. Fill the gaps, and remove the duplicates.
+ And then you help the model. A date alone doesn't say much. But if you add a column that says holiday, yes or no, the model has something useful to learn from. That column is a feature, which is one input of the model.
If the exam says that somebody creates a new column from existing data, it's feature engineering.

## Train, tune, evaluate

| Step | What changes or happens |
| --- | --- |
| **Training** | The model learns its own values |
| **Tuning** | People try other **hyperparameters** |
| **Evaluation** | A test with **unseen** data |

### Narration

Three steps, and they're easy to mix up.
+ In training, the algorithm finds patterns in two years of sales.
+ In tuning, you compare training runs with different settings. A setting that you choose before training is called a hyperparameter. It's like the temperature of an oven. You set it, and the bread doesn't.
+ In evaluation, you ask the model about a month that it has never seen. If you test it with the data it learned from, it may simply remember.
Evaluation comes before the release. Monitoring comes after it, with real customers.

## Question 1

**Domain:** Fundamentals of AI and ML
**Topic:** ML pipeline stages

A team predicts the arrival times of buses. It runs 30 training jobs on the same data. Each job uses different training settings, and the team keeps the settings that give the best result.

Which stage of the ML pipeline is this?

- A. Data collection
- B. Feature engineering
- C. Model monitoring
- D. Hyperparameter tuning

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** The team compares different training settings, which are hyperparameters. Data collection brings the data together, but here the data stays the same. Feature engineering changes the inputs of the model. Monitoring watches a model after its release.

</details>

## SageMaker AI helps at each step

| You need | Choose |
| --- | --- |
| To build **without code** | **Canvas** |
| A **pre-trained** model to start from | **JumpStart** |
| To **share features** between teams | **Feature Store** |
| **Versions** and approvals | **Model Registry** |
| To **automate** all the steps | **Pipelines** |

### Narration

Amazon SageMaker AI is the managed platform for this whole journey. You don't need every feature, but five names are worth knowing.
+ The baker can't program, but knows the business. Canvas lets that person build a model without code.
+ JumpStart gives you a model that somebody has already trained, so you can deploy it or adapt it.
+ Two teams both need the holiday column. Put it in Feature Store, and they use the same one.
+ Which version is live, and who approved it? Ask Model Registry.
+ And Pipelines runs the steps in order, the same way each time.
Older courses also teach Model Monitor and Clarify. Know what they do. Model Monitor finds drift, and Clarify finds bias. But both are now closed to new customers.

## When a good model gets worse

- **Data drift:** the **inputs** change
- **Concept drift:** the **meaning** changes
- **MLOps:** repeatable, tracked, monitored

### Narration

The bakery's model worked well for a year. Nobody touched it. Now it's wrong every week. What happened?
+ A school opened next door, and younger customers buy different things. The inputs have changed. That's data drift.
+ Sometimes the thing you predict changes instead. After a new law, fraud may look completely different. That's concept drift.
A bigger server won't fix either of them. It gives you the wrong answer faster. You need fresh data, and new training.
+ To do that calmly, you need MLOps. It takes the good habits of software teams, and applies them to code, data and models. An automated pipeline repeats the steps. Records show which data made which model. If only one person's laptop can do it, that isn't MLOps.

## Four kinds of answer

| 100 emails | Model says spam | Model says fine |
| --- | --- | --- |
| **Really spam: 10** | 8 **true positives** | 2 **false negatives** |
| **Really fine: 90** | 4 **false positives** | 86 **true negatives** |

### Narration

How do we know if a model is good? Let's test a spam filter with one hundred emails, and count. This table is called a confusion matrix, but it's not so confusing.
+ Ten emails really are spam. The model finds eight, and those are true positives. It misses two. A miss is called a false negative.
+ The other ninety are fine. The model gets eighty-six right, and those are true negatives. But it calls four good emails spam. Those false alarms are false positives.
Positive doesn't mean good. It means the thing that we're looking for. Even a disease can be positive.

## Three numbers from one table

- **Accuracy:** 94 of 100 right = **94%**
- **Precision:** 8 of 12 alarms right = **67%**
- **Recall:** 8 of 10 spam emails found = **80%**

### Narration

Now let's use those numbers.
+ Accuracy counts every correct answer. Eight plus eighty-six is ninety-four out of a hundred. It sounds excellent.
+ Precision asks a different question. When the model says spam, can I believe it? It raised twelve alarms, and eight were right. That's about sixty-seven percent.
+ Recall asks how much of the real spam we found. Eight out of ten, so eighty percent.
Now imagine a lazy model that always says fine. It's right for ninety emails, so its accuracy is ninety percent. But its recall is zero. That's why accuracy can fool you when the thing you're looking for is rare.

## Which mistake is worse?

| What costs more? | Choose |
| --- | --- |
| A **miss** | **Recall** |
| A **false alarm** | **Precision** |
| **Both** matter | **F1 score** |

### Narration

You don't choose a metric because it looks good. You choose it because of the harm that a mistake can do. So ask which mistake costs more.
+ In a first test for a serious disease, a miss sends a sick person home. Choose recall.
+ In a spam filter, a false alarm hides an important email. Choose precision.
+ If both matter, the F1 score combines them. It's high only when precision and recall are both high.
But don't forget the business. A model can be very accurate, and still annoy your customers. Return on investment compares what you gain with what you spend. No model metric can tell you that.

## Question 2

**Domain:** Fundamentals of AI and ML
**Topic:** Choosing a model metric

A music service uses a model that automatically deletes copied songs. When it deletes an original song by mistake, the artist often leaves the service. Copied songs that the model doesn't find are removed by staff the same day.

Which metric is MOST important for this model?

- A. Recall
- B. Precision
- C. Accuracy
- D. Return on investment

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The costly mistake is a false alarm, and precision shows how often the model is right when it marks a song as copied. Recall would reduce missed copies, but staff already catch those. Accuracy doesn't separate the two kinds of mistake. Return on investment describes money, not the quality of the decisions.

</details>

## Question 3

**Domain:** Fundamentals of AI and ML
**Topic:** Reading a confusion matrix

A model checks 200 bottles for cracks. It marks 20 bottles as cracked. Of these, 15 really are cracked and 5 are fine. It misses no cracked bottles.

What is the precision of the model?

- A. 75%
- B. 100%
- C. 25%
- D. 10%

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Precision is the share of the model's alarms that are right: 15 of 20, or 75%. The recall is 100%, because no cracked bottle was missed. False alarms are 25% of all alarms. The model marked 10% of all bottles, which says nothing about how often it was right.

</details>

## Recap

- **Goal first**, algorithm later
- **Drift:** fresh data, train again
- **Miss is worse:** recall
- **False alarm is worse:** precision

### Narration

Back to the bakery for a moment.
+ The owner began with less waste, not with a clever algorithm.
+ When the neighbourhood changed, the model needed new data, not a faster computer.
+ If you can't afford a miss, watch recall.
+ If you can't afford a false alarm, watch precision.
In the lab, count the four kinds of answer by hand before you run any code. After that, these words will stay with you.
