# How generative AI works, and what it costs

**Sources:** aif/day-08.md, aif/day-09.md

## It writes one piece at a time

```flow
Your prompt is split into **tokens**
The model works out **how they relate**
It gives each possible next token a **probability**
**One** is chosen, and added to the text
**Repeat**, until the answer is complete
```

### Narration

When a chat assistant answers you, it isn't looking up a sentence that somebody wrote. It's building one, a small piece at a time.
+ Your text, called the prompt, is cut into small pieces.
+ The model works out which pieces matter to each other.
+ Then it asks itself, what could come next? Every possible piece gets a probability.
+ One of them is chosen.
+ And then it starts again, with that piece added.
This explains a lot. The answer is likely text. Likely text is often right, but it can also be wrong.

## Tokens

- A **word**, **part of a word**, or punctuation
- Each model splits text **in its own way**
- **Context window:** the most tokens it can handle at once

### Narration

Those pieces are called tokens.
+ A short word may be one token. A long word, such as unbelievable, may be cut into three. So a token isn't always a word.
+ Two models can count the same sentence differently. And some languages need more tokens than English for the same meaning.
+ Every model also has a limit. The context window is the largest number of tokens that it can handle at one time. Think of a desk. When it's full, nothing more fits on it.
Remember tokens, because at the end of this lesson, you'll pay for them.

## Meaning becomes numbers

- **Vector:** a list of numbers
- **Embedding:** a vector that stands for **meaning**
- **Close together:** similar meaning

### Narration

A customer types, how do I get my money back? The page that helps is called refund policy. The two share no words. So how can a search find it?
+ A computer is good with numbers, and a vector is just a list of them.
+ An embedding is a vector that represents the meaning of a text or an image. A special model creates it. It doesn't write answers. It only returns numbers.
+ Now picture a city map. Two cafés in the same street have similar coordinates. In the same way, two texts with similar meanings are close together.
Searching by meaning like this is called semantic search.

## Cutting up long documents

| Chunks | Good | Bad |
| --- | --- | --- |
| **Small** | Precise matches | Can lose the context |
| **Large** | Keep the context | Less precise, more tokens |

### Narration

What about a manual with two hundred pages? If you give it one single embedding, that's like one pin on the map for a whole country. So you cut it into sections first. That's called chunking, and each chunk gets its own embedding.
+ Small chunks match precisely, but a sentence alone may not make sense.
+ Large chunks keep the story together, but they're less exact, and they use more tokens later.
Often, chunks overlap a little, so that an idea at the edge isn't cut in half.
Don't mix up the two kinds of cutting. Tokens are tiny pieces for the model to read. Chunks are sections for a search to find.

## Question 1

**Domain:** Fundamentals of GenAI
**Topic:** Embeddings

A developer sends the sentence "The bus is late" to a model. The model doesn't reply with a sentence. It returns a long list of numbers.

What is the MOST likely explanation?

- A. The model's temperature was set too low
- B. The sentence was split into too many tokens
- C. It is an embedding model, and the list represents meaning
- D. It is a diffusion model, and the list describes noise

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** An embedding model returns a vector, which is a list of numbers that represents meaning. A low temperature makes generated text more predictable, but the result is still text. All language models split text into tokens, and that doesn't change the type of result. A diffusion model usually returns an image or a video.

</details>

## The models behind it

| Model | What it does |
| --- | --- |
| **Large language model** | Text in, text out |
| **Multi-modal model** | Handles text **and** images, audio or video |
| **Diffusion model** | Turns **noise** into an image |

### Narration

A foundation model is a large model, trained on broad data, that can do many different tasks. It comes in several types.
+ A large language model works with text. Most are transformers, which is a kind of neural network. Its key idea is self-attention. Take this sentence. The trophy didn't fit in the bag because it was too big. What was too big? Self-attention helps the model connect the word it with the trophy.
+ A multi-modal model takes more than one kind of data. You can show it a photo of a broken part, and ask what's wrong.
+ A diffusion model makes images. It starts with random noise, and removes a little at each step, like a statue that slowly appears from a block of stone.

## Same question, different answer

- **Horses:** 70%
- **Zebras:** 20%
- **Unicorns:** 10%

### Narration

Ask the same thing twice, and you may get two answers. Is something broken? Let's finish this sentence. I hear the hoof beats of.
+ Horses is the most likely next word.
+ Zebras is possible.
+ And once in a while, you get unicorns.
The model picks from these choices, a bit like a weighted dice. One different token changes everything that follows. This is called nondeterminism.
A setting called temperature changes how adventurous the choice is. A low temperature makes the answer more predictable. But predictable isn't the same as true. A model can repeat the same mistake very reliably.

## Question 2

**Domain:** Fundamentals of GenAI
**Topic:** Nondeterminism

A company uses a text model to write product labels. The same prompt gives different wording each time, and the company wants the wording to vary less.

Which change is MOST likely to help?

- A. Lower the temperature
- B. Stream the answer
- C. Use larger chunks
- D. Use a larger context window

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** A lower temperature makes the model choose the most likely tokens more often, so the wording is more predictable. Streaming only shows the first words sooner. Chunks are sections of documents for a search. A larger context window lets the model accept more text, but doesn't change how it chooses the next token.

</details>

## The life of a foundation model

```flow
**Data selection**, then **model selection**
**Pre-training:** broad, general knowledge
**Fine-tuning:** one task or one field
**Evaluation**, then **deployment**
**Feedback**, and back again
```

### Narration

Where does such a model come from? Its life is like the career of a doctor.
+ First, somebody chooses good data, and the type and size of the model.
+ Pre-training is the broad education. The model learns general patterns from huge amounts of data, mostly without labels. It costs a fortune, so mainly model providers do it.
+ Fine-tuning is the speciality. You take an existing model, and train it further with a smaller set of examples.
+ Then come the exams, and only after that, real patients.
+ And feedback from users leads to the next improvement.
Most companies skip the expensive part. They choose an existing model, and often a better prompt is all they need.

## What you pay for

| One month, invented prices | Tokens | Cost |
| --- | --- | --- |
| **Input** | 200 million | USD 200 |
| **Output** | 50 million | USD 200 |

### Narration

Now the bill. With on-demand use of a text model in Amazon Bedrock, you pay for tokens, not for each request.
Here's an example with invented prices, for one hundred thousand requests in a month.
+ Input is everything that you send. The instructions, the documents, the earlier messages, and the new question.
+ Output is what the model writes. Look closely. It's a quarter of the input, but it costs the same, because an output token usually has a higher price.
A long chat has a hidden cost, too. The model doesn't remember your earlier messages. The application sends them again each time, so every new question carries the whole history with it.

## Cheaper, faster, or both?

| Action | Cost | Speed |
| --- | --- | --- |
| **Shorter answers** | Lower | Faster |
| **Smaller model** | Usually lower | Usually faster |
| **Batch inference** | Lower | Slower |
| **Streaming** | The same | **Feels** faster |

### Narration

What can you do when the bill is too high, or the answers are too slow?
+ Ask for shorter answers. The model writes one token at a time, so fewer tokens save money and time together.
+ Try a smaller model, if it's good enough for the job.
+ If nobody is waiting, use batch inference. For selected models, it's half the price, but the results come later.
+ Streaming shows the first words early. People feel better, but the bill doesn't change.
That last one is a favourite trap. Streaming helps the person who waits. It doesn't help the person who pays.

## Question 3

**Domain:** Fundamentals of GenAI
**Topic:** Token-based pricing

An assistant uses an on-demand text model on Amazon Bedrock. Each request includes the same 20 pages of old meeting notes, although no answer ever needs them. The answers are already short.

Which change lowers the cost MOST directly?

- A. Stream each answer to the user
- B. Pre-train a model on the notes
- C. Raise the temperature of the model
- D. Remove the notes from the prompt

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Everything in the prompt is charged as input tokens, so removing 20 unneeded pages from every request lowers the cost. Streaming doesn't change the number of tokens. Pre-training is extremely expensive, and nobody needs the notes. Temperature changes how varied the answers are, not how many input tokens are sent.

</details>

## Recap

- **Token:** a small piece of text
- **Embedding:** meaning as numbers
- **Pre-training:** general. **Fine-tuning:** special
- **The bill:** input plus output tokens

### Narration

If you remember only four things, make it these.
+ A model reads and writes tokens, one after another.
+ An embedding puts meaning on a map, so that similar ideas are neighbours.
+ Pre-training gives broad knowledge, and fine-tuning adds a speciality.
+ And you pay for what you send, as well as for what you receive.
In the lab, compare two sentences that share almost no words, and see how close they are. It's a small surprise the first time.
