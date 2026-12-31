# Choosing AI, and the ready-made AWS services

**Sources:** aif/day-04.md, aif/day-05.md

## Does this need AI at all?

- You **can't write the rules**
- You **can't do it by hand** at this size
- Some **mistakes are acceptable**

### Narration

A manager wants AI to add the sales tax to every invoice. Should you build it? No. The tax is a fixed formula, and one line of normal code gets it right every time.
AI earns its place when three things are true.
+ First, nobody can write down the rules. Try to list every sign of a spam email. You can't, but thousands of examples show the pattern.
+ Second, there's too much work for people. Someone can check a hundred photos, but not ten million.
+ And third, the business can live with some mistakes. A model gives a prediction, and a prediction can be wrong.

## When to say no

- An **exact** result is required
- A **simple rule** is enough
- The **cost** is higher than the benefit
- There isn't enough **suitable data**

### Narration

The exam likes to offer you an impressive model for a job that doesn't need one.
+ Payroll and interest must be exact. The word to look for is deterministic. It means that the same input always gives the same result.
+ Free delivery above fifty dollars is a simple rule, so write the rule.
+ Now think about money. A model costs sixty thousand dollars a year, and it saves work worth five thousand. Even if it's perfect, don't build it.
+ And without good data, there's nothing to learn from, unless a ready model already fits.
The best answer is often the simplest one that meets the need.

## Number, category or group?

| Technique | The answer is |
| --- | --- |
| **Regression** | A **number** |
| **Classification** | A **category** you already know |
| **Clustering** | **Groups** that nobody defined |

### Narration

Let's say that machine learning does fit. Which technique do you need? Don't look at the subject. Look at the answer that you want back.
+ How many days until this machine fails? That's a number, so it's regression.
+ Will it fail this week, yes or no? It's the same machine, but the answer is now a category. That's classification.
+ And if you ask which machines behave alike, you don't know the groups yet. Clustering finds them for you.
Classification and clustering both make groups. The difference is who names them. In classification, you know the categories before you start.

## Question 1

**Domain:** Fundamentals of AI and ML
**Topic:** ML techniques

A bicycle hire company has five years of trip records. For each bicycle that is returned, it wants to predict whether the bicycle needs a repair: yes or no.

Which technique should the company use?

- A. Clustering
- B. Classification
- C. Regression
- D. Translation

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The answer is one of two known categories, so this is binary classification. Clustering finds groups that nobody has defined. Regression predicts a number, such as the cost of the repair. Translation changes the language of a text.

</details>

## Traditional model or foundation model?

| | Traditional ML | Foundation model |
| --- | --- | --- |
| **Job** | One narrow prediction | Many tasks |
| **Data** | Usually tables | Text, images |
| **To start** | Collect data and train | Write a prompt |
| **Explain it** | Easier | Hard |

### Narration

There's one more choice. A foundation model is a very large model, trained on wide, general data. A traditional model is trained for one task, usually with your own data.
+ The traditional model is a specialist. The foundation model can write, summarise and chat.
+ Rows of past loans suit the specialist. Free text suits the foundation model.
+ A foundation model gives you a first version quickly, because you don't have to train it.
+ But imagine a bank that must give a reason for every refused loan. A small decision tree can show its steps. A foundation model can write a convincing reason that isn't the real one.
So when a regulator needs an explanation, choose the simple model.

## Services for words and speech

| Service | What it does |
| --- | --- |
| **Transcribe** | Speech to text |
| **Polly** | Text to speech |
| **Translate** | One language to another |
| **Comprehend** | Finds meaning in text |
| **Lex** | Holds a conversation |

### Narration

Many common tasks are already solved. With a ready-made AI service, AWS has trained the model. You send your data, and you get a result.
+ Transcribe listens, and writes down what it hears.
+ Polly does the opposite. It reads your text aloud. Think of a parrot that talks.
+ Translate changes the language, and nothing else.
+ Comprehend reads text that already exists. It can tell you that a review is negative, or that Sydney is a location.
+ Lex talks with a user. A patient wants to book a visit, and that wish is called an intent. The date is a slot, which is a detail that Lex must ask for.
People confuse the last two. If somebody is having a conversation, it's Lex. If you're analysing what they wrote, it's Comprehend.

## Services for pictures and choices

- **Rekognition:** what is **in this picture**?
- **Textract:** what does **this document** say?
- **Personalize:** what might **this person** like?

### Narration

The other three are easier to remember as questions.
+ Rekognition looks at a scene. It finds objects, faces and unsafe content in images and video.
+ Textract reads a document. It knows that this amount belongs to that field, and that this cell belongs to that row.
Both can find words in an image, and that's the trap. For a scanned invoice, you want the fields and the table, so choose Textract.
+ Personalize makes recommendations. It learns from what your users click, watch and buy. So it needs your own data first, while Translate works at once.

## Question 2

**Domain:** Fundamentals of AI and ML
**Topic:** Choosing an AI service

A holiday website lets guests upload photos of their rooms. Before a photo is published, the website wants to detect unsafe content automatically, without training its own model.

Which AWS service meets this requirement?

- A. Amazon Textract
- B. Amazon Comprehend
- C. Amazon Personalize
- D. Amazon Rekognition

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Amazon Rekognition analyses images and can detect unsafe content. Amazon Textract reads text, forms and tables in documents. Amazon Comprehend finds meaning in text, not in photos. Amazon Personalize recommends items from users' behaviour.

</details>

## Joining services together

```flow
A recorded call in **Japanese**
**Transcribe:** Japanese text
**Translate:** English text
**Comprehend:** happy or unhappy?
```

### Narration

Real problems often need more than one service. Here's a call centre with Japanese callers, and its analysts read only English. Who is unhappy?
+ We start with sound, and Comprehend can't listen.
+ So Transcribe comes first, and turns the call into Japanese text.
+ Then Translate gives the analysts text that they can read.
+ And now Comprehend can find the feeling behind the words.
When you see a chain in an answer, check each step. What goes in, and what comes out? If one link is missing, the answer is wrong.

## How much control do you need?

| Choose | When you want |
| --- | --- |
| **Ready-made service** | A common task, with the least effort |
| **Amazon Bedrock** | To create content, or ask open questions |
| **Amazon SageMaker AI** | Your own model, with full control |

### Narration

It's a bit like dinner. You can order a meal, cook from a kit, or grow the vegetables yourself.
+ A ready-made service is the ordered meal. If one does exactly your task, take it.
+ Bedrock gives you foundation models through an API. You bring a prompt, and perhaps some documents.
+ SageMaker AI is for your own data and a special problem. You need the most skill and time here.
Start at the top, and move down only when you must. Words like no machine learning experience are a strong hint for the first row.

## Question 3

**Domain:** Fundamentals of AI and ML
**Topic:** Choosing the level of control

A travel agency has no ML experts. It wants a tool that drafts a different welcome letter for each group, from a few notes that staff type in.

Which option fits BEST?

- A. A foundation model in Amazon Bedrock
- B. A custom model trained in Amazon SageMaker AI
- C. Sentiment analysis with Amazon Comprehend
- D. Voice output with Amazon Polly

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Drafting new text from notes is a task for a foundation model, and Amazon Bedrock offers it through an API without training. A custom model needs data, time and ML skills that the agency doesn't have. Amazon Comprehend analyses existing text and doesn't write letters. Amazon Polly only reads text aloud.

</details>

## Recap

- **Exact rule?** Normal code
- **Number, category, group:** regression, classification, clustering
- **Input and output** show you the service
- **Least effort** first

### Narration

Keep these four habits for the exam.
+ Before you choose any AI, ask if a rule can do it.
+ Look at the answer that's needed, and the technique follows.
+ For services, write down what goes in and what comes out. A recording in and a transcript out? That's Transcribe.
+ And take the option with the least effort that still does the whole job.
In the lab, you'll send one customer message through several of these services. Watch the confidence score beside each result. It tells you how sure the model is, and that helps you decide when a person should check.
