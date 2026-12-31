# Training and fine-tuning a model

**Sources:** aif/day-20.md, aif/day-17.md

## The generalist

- It knows a **little about everything**
- It doesn't know **your** way of working
- Teaching it costs **money** and needs **data**

### Narration

Imagine that a very well-read person joins your company today. They've read half a library. But they've never seen one of your letters.
+ A foundation model is like that. It's a large model with broad, general knowledge.
+ It has never seen your letter style, your forms, or the special words of your industry.
+ You can teach it. But teaching a model isn't free, so the real question is how much teaching you need.
We'll start with the cheapest help, and climb from there.

## Climb only as far as you need

```flow
Better **prompt**, with a few examples
Missing **knowledge**? Add **RAG**
Wrong **style or task**? **Fine-tune**
Too slow or expensive? **Distil**
No model fits? **Pre-train**
```

### Narration

Think of five steps on a ladder. Each one usually costs more than the step below.
+ First, improve the prompt, and show two or three examples. This is in-context learning. The model follows the examples now, and forgets them afterwards.
+ If it doesn't know your facts, let it look them up. That's RAG, short for retrieval augmented generation.
+ If it knows the facts, but still behaves in the wrong way, train it with your own examples.
+ If a large model is good, but too expensive for millions of requests, teach a smaller one.
+ And only if nothing fits, build a model from zero.
Notice the line between step two and step three. The first two steps leave the model as it is. From fine-tuning on, you're training.

## RAG or fine-tuning?

| | RAG | Fine-tuning |
| --- | --- | --- |
| Adds | **Knowledge** | **Behaviour** and style |
| When facts change | Update the document | Train again |
| Can name its source | **Yes** | No |

### Narration

This is the choice that you'll meet most often, so let's take a hotel.
+ Guests ask what breakfast costs. That's knowledge. But every reply should also sound warm and short, in the hotel's own style. That's behaviour.
+ Next month, breakfast costs more. With RAG, you change one document. A fine-tuned model would need new training, just for one price.
+ RAG can also show the guest where the answer came from.
So facts that change go into RAG, and a steady style comes from fine-tuning. The hotel can use both together.

## Question 1

**Domain:** Applications of Foundation Models
**Topic:** Customisation trade-offs

A museum's assistant must answer questions about opening hours and special exhibitions. This information changes every few days, and visitors should see which page each answer came from.

Which approach fits BEST?

- A. Fine-tune the model every few days
- B. Pre-train a model on museum texts
- C. Distil a large model into a small one
- D. Use RAG with the museum's own pages

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** RAG looks up the current page for each question and can name it as the source. Fine-tuning would need new training after every change, and it can't name sources. Pre-training costs far more and has the same problem with changing facts. Distillation makes a model faster and cheaper, but doesn't keep its facts current.

</details>

## Four ways to train

| Method | It learns from |
| --- | --- |
| **Pre-training** | A huge amount of **unlabelled** text |
| **Continuous pre-training** | **Unlabelled** text from one field |
| **Fine-tuning** | **Labelled** examples of a task |
| **Distillation** | Answers from a **larger model** |

### Narration

Now picture how a doctor learns.
+ School comes first, with broad knowledge about everything. For a model, that's pre-training. The text is unlabelled, which means that nobody has written the correct answers beside it.
+ Later, the doctor reads journals about one field, such as the heart. This is continuous pre-training. It's still raw text, but now from your industry.
+ Then an experienced colleague shows the doctor how to do one task well. That's fine-tuning. Each example has a question and an ideal answer, so we call it labelled.
+ And in distillation, a large teacher model writes the answers, and a small student model learns from them.
If a question describes the data, look for one word. Unlabelled or labelled? It often gives you the answer.

## Words that overlap

- **Transfer learning:** the general idea
- **Instruction tuning:** follow a **task** better
- **Domain adaptation:** understand a **field** better

### Narration

The exam uses three more terms, and they overlap. That confuses many people.
+ Transfer learning is the big idea behind the others. If you can ride a bicycle, you learn to ride a motorbike faster. A model that recognises dogs can learn cats from a small set of pictures.
+ Instruction tuning uses pairs. Here's an instruction, and here's a good response. The model gets better at doing what you ask.
+ Domain adaptation teaches the language of one field, such as law or medicine.
So ask yourself what is missing. Is it doing the task, or understanding the words?

## Question 2

**Domain:** Applications of Foundation Models
**Topic:** Training methods

A shipping company has 3,000 requests from customers, each with an ideal reply written by its best staff. An existing model should learn to answer such requests in the same way.

Which method uses this data directly?

- A. Instruction tuning
- B. Continuous pre-training
- C. Pre-training from scratch
- D. Raising the temperature

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Pairs of a request and an ideal reply are labelled examples, and instruction tuning learns from exactly these. Continuous pre-training reads raw text without ideal answers. Pre-training from scratch would build a new model from a huge amount of data. Temperature changes how varied the output is, and teaches the model nothing.

</details>

## Good examples, good model

- **Curation:** remove mistakes and copies
- **Governance:** are we **allowed** to use it?
- **Size:** enough for this method
- **Labelling:** everyone follows the **same rules**
- **Representative:** it looks like **real users**

### Narration

A model copies its examples, the good ones and the bad ones. So before you train, check five things.
+ Somebody chooses the examples, and takes out errors and duplicates.
+ Somebody approves the data, and removes personal details. A model may repeat a phone number that it has seen.
+ With too few examples, it learns too little, or just memorises them.
+ If two people label the same message in different ways, the model can't find the rule.
+ And the last one is easy to miss. If you train only with young customers from one city, older customers may get poor answers.
More data doesn't repair wrong data. And keep some examples aside for testing. Otherwise you test the model's memory, not its skill.

## When there's no single right answer

```flow
People write good answers, and the model is **fine-tuned**
The model writes several, and **people rank them**
The rankings train a **reward model**
The language model learns to earn **higher rewards**
```

### Narration

How do you teach politeness? It's hard to write down the one correct polite answer. But show people two answers, and they'll quickly say which is nicer. RLHF, or reinforcement learning from human feedback, uses that.
+ It starts with ordinary fine-tuning.
+ Then people compare several answers to the same prompt, and put them in order.
+ A second model studies these choices. It learns to predict what people would prefer.
+ And the main model practises, with those predictions as its score.
Remember whose taste it learns. It learns from the people who ranked the answers, so that group should be diverse.

## Which AWS service?

- **Amazon Bedrock:** fine-tuning, distillation, **no servers**
- **Amazon SageMaker AI:** more choice and **control**

### Narration

On AWS, two services do this work.
+ In Amazon Bedrock, you bring the data, and AWS looks after the servers. Besides normal fine-tuning and distillation, it offers reinforcement fine-tuning. There, a reward function scores the answers, so you don't need labelled pairs.
+ SageMaker AI gives you more models, more methods and more control over the machines. It's also the place for pre-training.
Older courses still list continuous pre-training as a feature of Bedrock. It isn't in the current list, but the exam still names the method.

## Question 3

**Domain:** Applications of Foundation Models
**Topic:** RLHF

A team wants its assistant to sound more caring. Nobody can write one perfect answer for each case, but staff can easily say which of two answers is better.

Which technique makes use of these judgements?

- A. Retrieval Augmented Generation
- B. Continuous pre-training
- C. Reinforcement learning from human feedback
- D. Model distillation

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** RLHF turns people's comparisons into rewards, and the model learns to earn higher ones. RAG adds documents to a prompt and trains nothing. Continuous pre-training learns from raw text, without anyone's opinion. Distillation copies the answers of a larger model, not the preferences of people.

</details>

## Recap

- **Facts that change:** RAG
- **Steady style or task:** fine-tuning
- **Unlabelled text from a field:** continuous pre-training
- **Similar quality, lower cost:** distillation
- **People's preferences:** RLHF

### Narration

Let's go back to our new colleague, and choose the right kind of help.
+ They need this week's prices? Give them the documents.
+ They should write in your style, every time? Send them on a course, with good examples.
+ They don't understand the industry's language? Let them read a lot of it.
+ A senior expert is too expensive for simple work? Let the expert train a junior.
+ And they should learn what people like? Let people choose between answers.
Start low on the ladder, and stop as soon as the result is good enough.
