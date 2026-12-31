# Exam strategy: from first question to last day

**Sources:** aif/day-29.md, aif/day-01.md, aif/day-30.md

## What you're walking into

- **65** questions, **90** minutes
- **50** count, and nobody tells you which
- Pass: **700** on a scale of 100 to 1,000
- A wrong guess costs **nothing**

### Narration

You know the subject. You read the question twice. Two options look right, and the clock is running. That's where most points are lost, and it has little to do with knowledge. So this lesson is about the exam itself.
+ There are sixty-five questions in an hour and a half.
+ Fifteen of them don't count. If one seems really strange, answer it and let it go.
+ You need seven hundred points in total. You don't have to pass each domain.
+ And an empty answer is always wrong, while a guess may be right. So never leave a question empty.

## Where the points are

| Domain | Share |
| --- | --- |
| **Applications of Foundation Models** | 28% |
| **Fundamentals of GenAI** | 24% |
| **Fundamentals of AI and ML** | 20% |
| **Responsible AI** | 14% |
| **Security, compliance, governance** | 14% |

### Narration

Your study time is limited, so spend it where the points are.
+ The largest part is about using foundation models: choosing them, writing prompts, adding documents, and checking the results.
+ Next comes generative AI, with its strengths, its limits and the AWS services.
+ Together, those two are more than half of the exam. Then there are the basics of machine learning.
+ Responsible AI is smaller, but it's still about one question in seven.
+ And so is security.
You won't be asked to write code or build a model. If an option describes deep engineering for a simple need, it's often there to distract you.

## Read the last sentence first

```flow
**Need:** what must be chosen?
**Deciding word:** LEAST effort, daily, without training
**Remove** what doesn't fit, with a reason
**Choose**, and go on
```

### Narration

Now, a method. It works for every question, and it gets faster with practice.
+ Start at the end. The last sentence tells you what you're looking for, so you read the story with a purpose.
+ Then hunt for the deciding word. It's often small, and it's often the only thing that separates two good options.
+ Remove the options that fail, and give yourself a reason for each one. "I don't like it" isn't a reason.
+ Choose, and move on. If you have doubts, flag it for later.

## The method at work

> A shop wants its assistant to answer from price lists that change **daily**, with the **LEAST** effort.

- **Pre-training, fine-tuning:** train again and again
- **RAG:** only the document changes

### Narration

Let's try it on a real sentence.
+ What's the need? Answers from the shop's own lists. And the deciding words? Daily, and least effort.
+ Pre-training builds a new model, and fine-tuning trains an existing one further. Both could learn the prices. But tomorrow, the prices are different, and you'd have to train again. Out they go.
+ RAG looks up the current list for each question. You replace a file, and you're done.
Did you see how one small word did the work? Take away "daily", and the question becomes much harder.

## Question 1

**Domain:** Applications of Foundation Models
**Topic:** Reading a question

A museum wants a model to write every exhibit label in the same special style. It has thousands of good labels as training examples. The facts rarely change. Long prompts with many examples have become too expensive.

Which approach fits BEST?

- A. Pre-training a new foundation model
- B. Adding even more examples to each prompt
- C. Fine-tuning an existing model with the labels
- D. Raising the temperature of the model

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The deciding words are constant style, training examples and facts that rarely change, and they point to fine-tuning. Pre-training needs far more data, time and money. More examples make the expensive prompts even longer. A higher temperature makes the labels more varied, not more alike.

</details>

## Twins that aren't twins

| Pair | Tell them apart |
| --- | --- |
| **Transcribe**, **Polly** | Speech to text, text to speech |
| **Textract**, **Rekognition** | Reads documents, looks at pictures |
| **CloudTrail**, **Config** | Who did it, how it is set up |
| **Budgets**, **Cost Explorer** | Warns you, shows where money went |
| **Precision**, **Recall** | False alarms cost, misses cost |

### Narration

Many questions put two similar names side by side. For each pair, learn one short line that separates them.
+ Transcribe writes down what it hears. Polly is the parrot, so Polly talks.
+ Textract reads the form. Rekognition sees the dog in the photo.
+ CloudTrail records actions. Config records settings.
+ Budgets warns you before you spend too much. Cost Explorer explains it afterwards.
+ And if a missed case is dangerous, such as a serious disease, choose recall. If false alarms are expensive, choose precision.
Make your own list from the pairs that you get wrong. That list is worth more than any other.

## Three kinds of bait

- **The impressive one:** modern, but too much
- **The true one:** correct, but not asked
- **The absolute one:** "always", "never", "guarantees"

### Narration

Wrong options aren't silly. They're bait, and there are three common kinds.
+ One sounds impressive. But between two options that both work, the simpler and more managed one usually wins, unless the question asks for control.
+ One is perfectly true, and answers a different question. Read the need again, and it falls away.
+ And one promises too much. AI rarely guarantees anything. When you see a word like always, look twice.

## Question 2

**Domain:** Fundamentals of GenAI
**Topic:** Reading a question

A small charity wants to add text summaries to its website through an API. It has one web developer, no machine learning experience and no wish to manage servers.

Which option meets the need with the LEAST operational effort?

- A. Train a language model in Amazon SageMaker AI
- B. Host an open-source model on Amazon EC2
- C. Record all API calls with AWS CloudTrail
- D. Call a ready foundation model in Amazon Bedrock

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Bedrock offers ready models through an API, without servers or machine learning skills. Training a model or hosting one on EC2 could work, but both are far more effort than the charity can manage. CloudTrail does record API calls, which is a true statement, but it doesn't write summaries.

</details>

## Your clock

| Clock | You should be at |
| --- | --- |
| **20 min** | Question 20 |
| **40 min** | Question 40 |
| **65 min** | Question 65, all answered |
| **85 min** | Flagged questions checked |

### Narration

You have about eighty-three seconds for each question. Plan for one minute, and the clock becomes easy to read.
+ After twenty minutes, you're at question twenty.
+ After forty minutes, question forty. No calculation needed.
+ After sixty-five minutes, every question has an answer, even if some are guesses.
+ Then you have twenty minutes for the ones that you flagged, and a few minutes left for a last look.
If you're stuck for ninety seconds, guess, flag it, and go. And change an answer only for a reason that you can name.
Is English not your first language? You can ask for thirty extra minutes, but you must do it before you book.

## Learn from every mistake

| Cause | Cure |
| --- | --- |
| **Didn't know** | Read that lesson again |
| **Mixed up** | Write one line that separates the two |
| **Read too fast** | Practise the method |

### Narration

Practice questions only help if you look at the mistakes. So keep an error log, and give each mistake a cause.
+ Some things you just didn't know. Go back to the lesson.
+ Some you mixed up. Reading the whole lesson again won't help much. One clear line will.
+ And some you knew, but you missed a word. Then slow down, and use the method on five more questions.
Put your lucky guesses in the log too. They're mistakes that happened to look good.

## Question 3

**Domain:** Fundamentals of AI and ML
**Topic:** Services that look alike

A learner's error log says: "I confuse the service that turns recorded calls into text with the one that reads text aloud."

Which line separates the two services correctly?

- A. Amazon Transcribe writes speech down, and Amazon Polly speaks
- B. Amazon Polly writes speech down, and Amazon Transcribe speaks
- C. Amazon Textract writes speech down, and Amazon Polly speaks
- D. Amazon Transcribe writes speech down, and Amazon Rekognition speaks

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Transcribe turns speech into text, and Polly turns text into speech. The second line swaps them. Textract takes text and tables from documents, not from sound. Rekognition recognises what is in images and videos, and doesn't speak.

</details>

## Ready, or wait?

- **80%** on questions you **haven't seen before**
- **70%** in **every** domain
- **On time**, without rushing at the end
- **Terms**, and wrong options, explained in your own words

### Narration

How do you know that you're ready? Not by a feeling, because you'll never feel completely ready. Use a simple study rule.
+ You score at least eighty percent, with a timer, on new questions. Questions that you remember don't prove much.
+ No domain is below seventy percent.
+ You finish in time.
+ And you can explain the terms, and say why each wrong option is wrong.
If all of that is true, sit the exam. If one or two things are missing, wait three to seven days, and work only on those. If it is more than that, give yourself two weeks. You can move the appointment up to twenty-four hours before it starts.

## The last day

- **Check:** time zone, original ID, matching name
- **Online:** test the same computer and network
- **Then stop**, and sleep

### Narration

The day before isn't for new topics. Look at your notes once, and then take care of the practical things.
+ Check the time zone in your confirmation. The name on your ID must match your account, and a photocopy won't do. At a test centre, you need two forms of ID.
+ If you sit the exam at home, run the system test on the same computer and the same network. And there are no breaks, so go to the toilet first.
+ After that, close the books. A rested head finds more points than one more chapter.
When the first question appears, you'll know what to do. Find the need, find the deciding word, and remove what doesn't fit. Good luck.
