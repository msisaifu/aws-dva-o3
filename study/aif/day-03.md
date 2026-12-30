# Day 3: Data, learning types and inference types

**Domain:** Fundamentals of AI and ML (20%)

Three questions describe almost any ML project. What data do we have? How does the model learn from it? How do we get answers from the model? Today you learn the words for each.

## Objectives

- [ ] Recognise labelled and unlabelled, structured and unstructured data
- [ ] Recognise tabular, time-series, image and text data
- [ ] Choose between supervised, unsupervised and reinforcement learning
- [ ] Choose between batch, real-time, asynchronous and serverless inference

## Core concepts

### Labelled and unlabelled data

A **label** is the correct answer that is attached to an example.

- **Labelled data**: 10,000 photos, each marked "cat" or "dog".
- **Unlabelled data**: 10,000 photos with no marks.

People often add the labels, which takes time and money. Unlabelled data is easier to find. The label is what the model must learn to predict.

### Structured and unstructured data

| Kind | Meaning | Examples |
| --- | --- | --- |
| **Structured** | Fits neatly into rows and columns | Sales table, customer list, sensor readings |
| **Unstructured** | Has no fixed table form | Photos, audio, video, emails, contracts |
| **Semi-structured** | Between the two: some tags or fields | A JSON file, or a video with date and place tags |

The exam also names data by its form:

| Form | What it looks like | Example question for a model |
| --- | --- | --- |
| **Tabular** | Rows and columns | Will this customer cancel? |
| **Time-series** | Values in order of time | How many units will we sell next week? |
| **Image** | Pixels | Is this part damaged? |
| **Text** | Words and sentences | Is this review positive? |

Time-series data is often stored in a table too. The difference is that **the order in time matters**.

One example can have two names. A table of past loans with a "repaid: yes/no" column is structured, tabular **and** labelled.

### Three ways to learn

```flow
What do you have?
**Labelled examples**: supervised learning | **Data without labels**: unsupervised learning | **Actions and rewards**: reinforcement learning
```

| Type | How it learns | Data it needs | Typical use |
| --- | --- | --- | --- |
| **Supervised** | From examples with the right answer, like a student with an answer key | Labelled | Spam filter, price prediction, image recognition |
| **Unsupervised** | Finds groups or unusual patterns by itself | Unlabelled | Customer groups, unusual network traffic |
| **Reinforcement** | Tries actions and gets rewards or penalties, like training a dog | An environment that gives feedback | Robots, games, route decisions |

- In reinforcement learning, an **agent** acts in an **environment**, and tries to collect the highest total reward over time.
- **Semi-supervised learning** uses a few labelled examples and many unlabelled ones. It helps when labels are expensive.
- Large language models start with huge amounts of text that nobody labelled by hand. People's feedback can improve them later. Day 20 covers this.

Day 4 connects these types to techniques: regression, classification and clustering.

### Four ways to get answers

**Inference** means using the trained model on new data. Amazon SageMaker AI offers four options. Two questions separate them: how soon do you need the answer, and does the traffic come all the time?

| Type | How it works | Choose it when | Everyday example |
| --- | --- | --- | --- |
| **Real-time** | An endpoint that is always on answers at once | Users wait, and traffic is steady | Checking a card payment |
| **Serverless** | Capacity starts when requests come, and stops when they end | Traffic is irregular with quiet periods, and a slow first answer is acceptable | An internal tool that is used a few times a day |
| **Asynchronous** | Each request waits in a queue, and the result arrives later | Files are large, or each request takes minutes | Analysing a long video that a user uploads |
| **Batch** | One job works through a whole data set | All data is ready, and nobody is waiting | Scoring all customers every night |

An **endpoint** is an address that your application calls to use the model.

- **Cold start**: when a serverless endpoint has been idle, the first request takes longer. Provisioned Concurrency can keep it warm, for an extra cost.
- **Idle time**: a normal real-time endpoint costs money while it waits. Serverless has no idle charge without Provisioned Concurrency. Asynchronous inference can scale to zero.
- **No permanent endpoint**: batch transform, the SageMaker AI name for batch inference, starts computers for the job and stops them afterwards.

These limits show what each type is made for. You don't need to memorise every number:

| Type | Largest request | Longest processing time |
| --- | --- | --- |
| Real-time | 25 MB | 60 seconds, or 8 minutes with streaming |
| Serverless | 4 MB | 60 seconds |
| Asynchronous | 1 GB | 1 hour |
| Batch | Data sets of many GB | Days |

Older material gives a smaller limit for real-time requests.

### Asynchronous or batch?

Both give the answer later, so the exam likes to compare them.

- **Asynchronous**: requests arrive **one by one**, and each is handled soon after it comes.
- **Batch**: the **whole data set** is ready before the job starts.

## Exam traps and keywords

| If you see | Think |
| --- | --- |
| "Historical data with known outcomes" | Labelled data, supervised learning |
| "Find groups, no labels" | Unsupervised learning |
| "Learns by trial and error, reward" | Reinforcement learning |
| "Sales per day for five years" | Time-series data |
| "Emails, images, audio" | Unstructured data |
| "Immediate response, steady traffic" | Real-time inference |
| "Intermittent traffic, can tolerate cold starts" | Serverless inference |
| "Large payload, long processing, queue" | Asynchronous inference |
| "Large data set overnight, no persistent endpoint" | Batch inference |

- **Trap: labelled means structured.** They are separate ideas. A photo with the mark "cat" is labelled and unstructured.
- **Trap: unsupervised means that nobody checks the results.** It means that the data has no labels.
- **Trap: reinforcement learning needs a labelled data set.** It needs rewards from an environment.
- **Trap: serverless is always the cheapest.** With heavy, steady traffic, a real-time endpoint can cost less.
- **Trap: asynchronous and batch are the same.** One handles requests as they arrive, the other a whole data set.

## Hands-on lab

This is a paper exercise. Take about 30 minutes.

- [ ] For each scenario, write the data type, the learning type and the inference type. Underline the words that decided it.
- [ ] Cover the model answer until you have finished all eight.
- [ ] For each mistake, add a line to your error log.

The scenarios:

1. A bank decides in under a second if a card payment is fraud. It has millions of past payments marked "fraud" or "normal". Payments arrive day and night.
2. A shop wants to divide its customers into groups by what they buy. Nobody has defined the groups. The job runs once a month.
3. A supermarket predicts tomorrow's sales for every product, each night, from five years of daily sales.
4. A small clinic's internal tool reads a photo of a form and names the form type. It learned from marked photos. Staff use it a few times a day, and a short wait is fine.
5. A media company finds scenes with sport in videos of up to 800 MB. It learned from marked scenes. Users upload a video now and then, and get a message when the result is ready.
6. A robot learns to pick up boxes. It earns points for each box that it lifts and loses points when it drops one. It must react at once.
7. A company sorts each support message by topic as the customer sends it. It has 50,000 old messages with a topic. Messages arrive all day.
8. A network team looks for unusual traffic in last week's records, which have no marks. It runs the analysis every Sunday.

| Scenario | Data | Learning | Inference |
| --- | --- | --- | --- |
| 1 | Structured, tabular, labelled | Supervised | Real-time |
| 2 | Structured, tabular, unlabelled | Unsupervised | Batch |
| 3 | Structured, time-series, past sales as labels | Supervised | Batch |
| 4 | Unstructured, image, labelled | Supervised | Serverless |
| 5 | Unstructured, video, labelled | Supervised | Asynchronous |
| 6 | Feedback from an environment | Reinforcement | Real-time |
| 7 | Unstructured, text, labelled | Supervised | Real-time |
| 8 | Structured records in order of time, unlabelled | Unsupervised | Batch |

In scenario 3, nobody added labels by hand. The sales that really happened are the right answers for the past, so the learning is supervised.

## Flashcards

- What is a label? :: The correct answer that is attached to a training example.
- Is a photo structured or unstructured data? :: Unstructured.
- What makes data time-series data? :: The values are in order of time, and that order matters.
- Which learning type needs labelled data? :: Supervised learning.
- Which learning type finds groups without labels? :: Unsupervised learning.
- How does reinforcement learning learn? :: By trial and error, with rewards and penalties.
- When do you use semi-supervised learning? :: When you have a few labelled examples and many unlabelled ones.
- Which inference type fits users who wait and steady traffic? :: Real-time inference.
- Which inference type fits irregular traffic that can accept a cold start? :: Serverless inference.
- Which inference type queues large requests that take minutes? :: Asynchronous inference.
- Which inference type needs no permanent endpoint and processes a whole data set? :: Batch inference.

## Sources

- [Exam guide: domain 1](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/ai-practitioner-01-domain1.html)
- [Structured and unstructured data compared](https://aws.amazon.com/compare/the-difference-between-structured-data-and-unstructured-data/)
- [What is data labelling?](https://aws.amazon.com/what-is/data-labeling/)
- [Supervised and unsupervised learning compared](https://aws.amazon.com/compare/the-difference-between-machine-learning-supervised-and-unsupervised/)
- [What is reinforcement learning?](https://aws.amazon.com/what-is/reinforcement-learning/)
- [SageMaker AI inference options](https://docs.aws.amazon.com/sagemaker/latest/dg/deploy-model-options.html)
- [Real-time inference](https://docs.aws.amazon.com/sagemaker/latest/dg/realtime-endpoints.html)
- [Serverless Inference](https://docs.aws.amazon.com/sagemaker/latest/dg/serverless-endpoints.html)
- [Asynchronous inference](https://docs.aws.amazon.com/sagemaker/latest/dg/async-inference.html)
- [Batch transform](https://docs.aws.amazon.com/sagemaker/latest/dg/batch-transform.html)

## Question 1

**Domain:** Fundamentals of AI and ML
**Topic:** Learning types

A telephone company has records of 200,000 past customers. Each record shows whether the customer cancelled. The company wants to predict which current customers will cancel.

Which type of learning fits this data?

- A. Unsupervised learning
- B. Reinforcement learning
- C. Rule-based processing
- D. Supervised learning

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Each past record includes the known outcome, which is a label, and supervised learning learns from labelled examples. Unsupervised learning is for data without labels. Reinforcement learning learns from rewards for actions. Rule-based processing isn't a type of learning.

</details>

## Question 2

**Domain:** Fundamentals of AI and ML
**Topic:** Inference types

An insurance company calculates a risk score for all 3 million customers once a month. All the data is in Amazon S3 before the job starts, and nobody waits for a single result.

Which type of inference should the company use?

- A. Batch
- B. Real-time
- C. Serverless
- D. Asynchronous

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Batch inference processes a complete data set in one job and needs no permanent endpoint. Real-time inference is for users who wait for an immediate answer. Serverless inference is for single requests that arrive irregularly. Asynchronous inference queues separate requests as they arrive, and here the whole data set is ready at once.

</details>

## Question 3

**Domain:** Fundamentals of AI and ML
**Topic:** Data types

A hospital has a collection of X-ray images. A doctor has marked each image as "fracture" or "no fracture".

Which description of this data is correct?

- A. Structured and labelled
- B. Unstructured and unlabelled
- C. Unstructured and labelled
- D. Structured and unlabelled

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Images don't fit into rows and columns, so they are unstructured. The doctor's marks are the correct answers, so the data is labelled. The other descriptions get at least one of these two separate properties wrong.

</details>

## Question 4

**Domain:** Fundamentals of AI and ML
**Topic:** Inference types

Architects upload 3D scans of up to 700 MB to a web application at different times of the day. A model needs about 20 minutes for each scan. The application sends a notification when the result is ready.

Which Amazon SageMaker AI inference option fits BEST?

- A. Real-time inference
- B. Asynchronous inference
- C. Serverless Inference
- D. Batch transform

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Asynchronous inference queues each request and supports large files and long processing. Real-time and serverless inference are made for much smaller requests that finish quickly. Batch transform is for a data set that is ready before the job starts, but these scans arrive one by one.

</details>

## Question 5

**Domain:** Fundamentals of AI and ML
**Topic:** Unsupervised learning

A museum has data about its visitors but no labels.

Which TWO tasks are typical of unsupervised learning? (Select TWO.)

- A. Grouping visitors who behave in similar ways
- B. Predicting ticket sales from past sales figures
- C. Detecting visits that differ from the usual pattern
- D. Rewarding a robot guide for each correct answer
- E. Sorting feedback into topics learned from marked examples

<details>
<summary>Answer</summary>

**Answer:** A, C

**Explanation:** Finding groups and finding unusual patterns both work without labels. Predicting sales uses past results as the known answers, so it is supervised. Rewards for actions belong to reinforcement learning. Learning topics from marked examples is supervised too.

</details>
