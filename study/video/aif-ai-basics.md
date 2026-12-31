# AI basics: terms, data, learning and inference

**Sources:** aif/day-02.md, aif/day-03.md

## Boxes inside boxes

```flow
**Artificial intelligence:** tasks that need human intelligence
**Machine learning:** learns patterns from data
**Deep learning:** neural networks with many layers
**Generative AI:** creates new content
```

### Narration

A thermostat turns on when a room gets cold. A phone unlocks when it sees your face. Both can be called AI, but they work in very different ways.
+ Artificial intelligence is the biggest box. It even includes systems with fixed rules, like that thermostat.
+ Machine learning is a smaller box inside it. Nobody writes the rules. You show the system thousands of emails marked as spam or not spam, and it finds the pattern.
+ Deep learning is a kind of machine learning. It uses a neural network, which is a set of connected nodes in many layers. That's what recognises your face.
+ And generative AI is built on deep learning. It doesn't only sort or predict. It makes something new, such as a picture or an email.
So all machine learning is AI, but not all AI is machine learning.

## Three more words you'll meet

- **Computer vision:** understands images and video
- **Natural language processing:** works with human language
- **Agentic AI:** plans steps and uses tools to reach a goal

### Narration

Some terms describe what the AI works with, or how a system is built.
+ Counting cars in a video is computer vision.
+ Finding out if a review is happy or angry is natural language processing. That's the name of the field. A large language model is one type of model used in that field.
+ Agentic AI isn't another box inside the others. It's a way to build a system. Ask generative AI about a trip to Melbourne, and it writes a plan. An agent checks your calendar, compares flights, asks for your approval, and books.

## Baking a model

| Term | In the kitchen |
| --- | --- |
| **Algorithm** | The baking method |
| **Training** | Baking |
| **Model** | The finished cake |
| **Inference** | Serving a slice |

### Narration

People often mix up the next four words. A cake will help.
+ The algorithm is the method. It says how to learn from data.
+ Training is the work of baking. It can take a lot of time and computing power, but you don't do it every day.
+ The model is what comes out of the oven.
+ And inference, also called inferencing, means using the finished model on new data. That happens every time somebody asks it something.
Here's a common mistake. People think that a model learns from each question they ask. In normal use, it doesn't. Eating a slice doesn't change how the cake was baked.

## Question 1

**Domain:** Fundamentals of AI and ML
**Topic:** Algorithm and model

A team chooses a learning method and runs it on 40,000 marked photos of tomatoes. The result is a file that can recognise ripe tomatoes. The team installs this file on the farm's cameras.

What is the file?

- A. An algorithm
- B. A label
- C. A model
- D. A data set

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The result of training is a model, and the cameras use it for inferencing. The algorithm is the learning method that the team chose at the start. A label is the correct answer attached to one example. The data set is the collection of photos.

</details>

## When learning goes wrong

| Problem | What you see |
| --- | --- |
| **Underfitting** | Poor on old data, poor on new data |
| **Overfitting** | Very good on old data, poor on new data |
| **Bias** | Wrong in one direction, again and again |

### Narration

Imagine two students before an exam.
+ The first one hardly studied, so every question is hard. A model like that is underfitted. It never learned the pattern.
+ The second one memorised the old exam papers, word for word. Old questions are easy, but a new question is a disaster. That's overfitting.
+ Bias is a different problem. Suppose a hiring model learned mostly from the records of men. It may rate women lower, every time. The usual cause is data that doesn't represent everybody.
Fairness is the goal here. The system shouldn't treat people worse because of a group they belong to.

## Two questions about your data

| | Meaning | Example |
| --- | --- | --- |
| **Labelled** | The right answer is attached | A photo marked "cat" |
| **Unlabelled** | No answers | A photo with no mark |
| **Structured** | Fits rows and columns | A sales table |
| **Unstructured** | No fixed table form | Emails, audio, photos |

### Narration

Before you choose how to teach a model, look at what you have. First, does the data contain the right answers?
+ If each example comes with its answer, the data is labelled.
+ If not, it's unlabelled. That's easier to find, because people often add labels by hand, and their time costs money.
+ Now the second question. Does it fit in a table? Then it's structured.
+ Photos, sound and ordinary writing don't, so they're unstructured.
These two questions are separate. A photo marked cat is unstructured, and it's labelled as well.
One more name to know is time series. Those are values where the order in time matters, such as sales for each day.

## Three ways to learn

- **Supervised:** learns from labelled examples
- **Unsupervised:** finds groups or odd patterns without labels
- **Reinforcement:** tries, and gets rewards or penalties

### Narration

Now the learning itself. What you have decides which type fits.
+ With labels, use supervised learning. It's like a student with an answer key. A shop that knows which old customers left can predict who will leave next.
+ Without labels, use unsupervised learning. Nobody tells it the groups. It discovers them. The word unsupervised doesn't mean that nobody checks the results.
+ Reinforcement learning is like training a dog. A robot tries an action, and earns points when it works. It doesn't need a labelled data set. It needs feedback from its environment.

## Question 2

**Domain:** Fundamentals of AI and ML
**Topic:** Learning types

A building's heating controller tries different settings by itself. It gains points when the rooms are comfortable, and loses points when it wastes energy. Over time, it learns which settings earn the most points.

Which type of learning does the controller use?

- A. Reinforcement learning
- B. Supervised learning
- C. Unsupervised learning
- D. Semi-supervised learning

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The controller tries actions and learns from rewards and penalties, which is reinforcement learning. Supervised learning needs examples with known answers. Unsupervised learning looks for patterns in data without labels. Semi-supervised learning combines a few labelled examples with many unlabelled ones.

</details>

## Four ways to get answers

| Type | Choose it when |
| --- | --- |
| **Real-time** | Users wait, and traffic is steady |
| **Serverless** | Traffic comes and goes |
| **Asynchronous** | Each request is large or slow |
| **Batch** | A whole data set is ready |

### Narration

The model is trained. How will people get answers from it? SageMaker AI, the AWS platform for building and running models, gives you four options.
+ Checking a card payment can't wait. Real-time inference keeps an endpoint on all day. An endpoint is the address that your application calls.
+ An internal tool may be used only a few times a day. Serverless inference starts when a request comes, so you don't pay for idle time. The first answer can be slow, and that's called a cold start.
+ A long video takes minutes to analyse. Asynchronous inference puts each request in a queue, and the result comes later.
+ And to score every customer at night, use batch. One job works through everything, and then stops.
Asynchronous and batch both answer later, so look at how the work arrives. One by one is asynchronous. All together is batch.

## Question 3

**Domain:** Fundamentals of AI and ML
**Topic:** Inference types

A small law firm has an internal tool that sorts short documents by type. Staff use it five or six times a day, at irregular times. They can accept a slow first answer, but the firm doesn't want to pay while the tool is idle.

Which Amazon SageMaker AI inference option fits BEST?

- A. Real-time inference
- B. Batch transform
- C. Asynchronous inference
- D. Serverless Inference

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Serverless Inference suits small requests at irregular times, and it has no idle charge without Provisioned Concurrency. A normal real-time endpoint costs money while it waits. Batch transform needs a whole data set that is ready before the job starts. Asynchronous inference is made for large files or requests that take minutes.

</details>

## Recap

- **AI** contains **ML**, and ML contains **deep learning**
- **Training** makes the model, **inference** uses it
- **Labels?** Supervised. **No labels?** Unsupervised
- **One by one:** asynchronous. **All together:** batch

### Narration

Try to say these four ideas aloud before I do.
+ The boxes go from AI, to machine learning, to deep learning.
+ You bake once, and you serve many slices.
+ Labels tell you which kind of learning fits. And if you see rewards, think of reinforcement learning.
+ For inference, ask who is waiting, and how the work arrives.
In the exercises, name the data, the learning type and the inference type for each story. Underline the words that decided it. That's exactly the skill that you need in the exam.
