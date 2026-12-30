# Day 8: How generative AI works

**Domain:** Fundamentals of GenAI (24%)

Generative AI makes new content: text, images, audio, video or code. Today you learn the words that describe how it does this. The exam doesn't ask for the mathematics. It asks whether you know what each part is for.

## Objectives

- [ ] Explain tokens, chunking, embeddings and vectors with an everyday example
- [ ] Describe what a transformer does, and why it suits language
- [ ] Tell foundation models, LLMs, multi-modal models and diffusion models apart
- [ ] Explain why the same prompt can give different answers

## Core concepts

### Tokens: the pieces a model reads

A language model doesn't read whole sentences. Text is first split into **tokens**. A token can be a word, part of a word or a punctuation mark. "Unbelievable!" might become `un`, `believ`, `able` and `!`.

- Each model splits text in its own way, so the same text can have different token counts in two models.
- As a rough guide for English, AWS gives an average of 4.7 characters per token for the Amazon Titan Text Embeddings V2 model. Other languages can need more tokens for the same meaning.
- The **context window** is the largest number of tokens that a model can handle at one time.
- Models also charge by the token. Day 9 covers the cost.

### Embeddings and vectors: meaning as numbers

A computer can't compare meanings directly, so we turn meaning into numbers.

- A **vector** is a list of numbers, such as `[0.12, -0.48, 0.90]`.
- An **embedding** is a vector that represents the meaning of a piece of text, an image or another item. An **embedding model** creates it.

Think of a city map. Two cafés in the same street have similar coordinates. In the same way, items with similar meanings have embeddings that are close together. "How do I get my money back?" is close to "refund policy", although the two share no words. A search that uses this closeness is called **semantic search**.

Amazon Titan Text Embeddings V2 returns 1,024 numbers by default. You can also ask for 512 or 256. The model only makes the vector. A **vector store** keeps the vectors and finds the closest ones.

### Chunking: cutting documents into useful pieces

**Chunking** splits a long document into smaller parts before each part gets its own embedding. One vector for a 200-page manual would be too vague to find anything. A vector for each section can point to the right one.

| Chunk size | Good | Bad |
| --- | --- | --- |
| Small | Precise matches | Can lose the surrounding meaning |
| Large | Keeps more context | Less precise, and uses more tokens later |

Chunks often **overlap** a little, so that an idea at the border isn't cut in two. Chunking, embeddings and vector stores come together in Retrieval Augmented Generation (RAG), which Day 16 covers.

| Term | What it is | Easy way to remember it |
| --- | --- | --- |
| Token | A small unit of text that a model reads or writes | A piece of a word |
| Chunk | A section of a document, often hundreds of tokens | A paragraph cut from a book |
| Vector | A list of numbers | Coordinates |
| Embedding | A vector that stands for meaning | The place of an idea on a map |

### Transformers and LLMs

A **transformer** is a type of neural network. Its key idea is **self-attention**: for each token, the model works out which other tokens matter most.

Take the sentence "The trophy didn't fit in the bag because it was too big." What does "it" mean? Self-attention lets the model connect "it" with "trophy". Older networks read words one after another and could lose the link over a long text. A transformer processes a whole sequence in parallel, so it handles long text better and trains faster.

A **large language model (LLM)** is a very large model for language, trained on huge amounts of text. Most are transformers. An LLM writes by predicting **one token at a time**:

```flow
Your prompt is split into **tokens**
Each token becomes an **embedding**
**Self-attention** links the tokens to each other
The model gives each possible next token a **probability**
One token is chosen and added to the text
Repeat until the answer is complete
```

So an LLM doesn't look up a stored answer. It produces likely text, and likely text can be wrong. Day 11 covers this limit, which is called hallucination.

### Foundation models and their types

A **foundation model (FM)** is a large model, pre-trained on broad and varied data, that you can use for many tasks. A traditional ML model usually does one task. Building an FM from scratch is very expensive, so most companies start from an existing one.

| Type | Input and output | Example of use |
| --- | --- | --- |
| **LLM** | Text in, text out | Summarise a contract |
| **Multi-modal model** | More than one type of data, such as text with images, audio or video | Ask a question about a photo of a broken part |
| **Diffusion model** | Usually a text prompt in, an image or video out | Create a picture for an advertisement |
| **Embedding model** | Text or other content in, a vector out | Semantic search and recommendations |

These groups overlap. An LLM is a type of foundation model, and many current models that began as LLMs also accept images.

A **diffusion model** learns by adding random noise to images and then learning to remove it. To create a new image, it starts with noise and removes a little at each step, guided by your prompt. Picture a statue that slowly appears from a rough block of stone. Stable Diffusion is a well-known example.

### Why the same prompt gives different answers

At each step, the model has several possible next tokens with different probabilities. Suppose the text so far is "I hear the hoof beats of". The model might give *horses* 70%, *zebras* 20% and *unicorns* 10%. The model **samples** from these choices. It usually takes *horses*, but not always. One different token changes everything that follows.

This behaviour is called **nondeterminism**. It helps with creative work and is a problem when you need exactly the same result each time. Settings such as **temperature** change how adventurous the choice is: a lower value makes answers more predictable. Lower doesn't mean more truthful. Day 15 covers these settings.

## Exam traps and keywords

| If you see | Think |
| --- | --- |
| "Smallest unit of text that the model processes" | Token |
| "Numerical representation of meaning" | Embedding |
| "Find documents with similar meaning, not the same words" | Embeddings and semantic search |
| "Split long documents before indexing" | Chunking |
| "Weighs the importance of each word in a sequence" | Self-attention in a transformer |
| "Create an image by removing noise" | Diffusion model |
| "Accepts both images and text" | Multi-modal model |
| "Different answers to the same prompt" | Nondeterminism, from sampling |

- **Trap: a token is always a word.** It can be part of a word or a punctuation mark.
- **Trap: chunking and tokenisation are the same.** Tokenisation prepares text for a model. Chunking divides a document into sections for retrieval.
- **Trap: an embedding model writes answers.** It returns vectors. A text model writes the answer.
- **Trap: a low temperature makes an answer correct.** It makes it more predictable, but a wrong answer can be repeated reliably.
- **Trap: every foundation model is an LLM.** An image generation model can be a foundation model too.

## Hands-on lab

Today's lab is `aif-rag`. Do only Levels 1 to 3: tokens, embeddings and similarity. Levels 4 to 7 belong to Day 16.

- [ ] Before you start, write down your guess: which two of these are closest in meaning? "My parcel is late", "The delivery hasn't arrived", "I want to change my password".
- [ ] Do Level 1, on tokens. Compare a short English sentence with a Bangla sentence of the same meaning. Look at which one needs more tokens.
- [ ] Do Level 2, on embeddings. Check how many numbers one vector has, and notice that a longer sentence doesn't give a longer vector.
- [ ] Do Level 3, on similarity. Look for a high score between two sentences that share almost no words.
- [ ] Compare the result with your guess, and explain it aloud with the map example.
- [ ] Follow the clean-up at the end of the lab if you stop here.

## Flashcards

- What is a token? :: A small unit of text that a model reads or writes: a word, part of a word or a punctuation mark.
- What is an embedding? :: A vector that represents the meaning of text, an image or another item.
- What is a vector? :: A list of numbers.
- What does it mean when two embeddings are close together? :: The items have similar meanings.
- Why do we chunk documents? :: So that a search can find the right section, instead of comparing against one vague vector for the whole document.
- What does self-attention do? :: It works out which other tokens matter most for each token.
- How does an LLM write an answer? :: It predicts one token at a time, from probabilities.
- What is a foundation model? :: A large model, pre-trained on broad data, that can be used for many tasks.
- What is a multi-modal model? :: A model that works with more than one type of data, such as text and images.
- How does a diffusion model create an image? :: It starts with random noise and removes it step by step, guided by the prompt.
- Why can the same prompt give different answers? :: The model samples each next token from several likely choices.

## Sources

- [Exam guide: Fundamentals of GenAI](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/ai-practitioner-01-domain2.html)
- [Amazon Bedrock key terminology](https://docs.aws.amazon.com/bedrock/latest/userguide/key-definitions.html)
- [Amazon Titan Text Embeddings models](https://docs.aws.amazon.com/bedrock/latest/userguide/titan-embedding-models.html)
- [How content chunking works](https://docs.aws.amazon.com/bedrock/latest/userguide/kb-chunking.html)
- [Inference parameters](https://docs.aws.amazon.com/bedrock/latest/userguide/inference-parameters.html)
- [What are transformers?](https://aws.amazon.com/what-is/transformers-in-artificial-intelligence/)
- [What are embeddings?](https://aws.amazon.com/what-is/embeddings-in-machine-learning/)
- [What are foundation models?](https://aws.amazon.com/what-is/foundation-models/)
- [What is Stable Diffusion?](https://aws.amazon.com/what-is/stable-diffusion/)

## Question 1

**Domain:** Fundamentals of GenAI
**Topic:** Embeddings

An online shop wants its search to find "waterproof jacket" when a customer types "coat for rainy days". The current search only matches exact words.

Which GenAI concept makes the new search possible?

- A. Diffusion, which builds the result from noise
- B. Embeddings, which represent meaning as vectors
- C. Tokenisation, which splits text into small units
- D. Temperature, which changes how varied the output is

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Embeddings place texts with similar meanings close together, so the two phrases match although they share no important words. Diffusion is a way to generate images or video. Tokenisation only splits the text and doesn't compare meanings. Temperature affects how a model chooses its next token, not how search finds a product.

</details>

## Question 2

**Domain:** Fundamentals of GenAI
**Topic:** Nondeterminism

A marketing team sends the same prompt to an LLM three times and receives three different slogans. Nobody changed the prompt, the model or the settings.

What is the MOST likely reason?

- A. The model retrains itself after each request
- B. The prompt was longer than the context window
- C. The model returns a different stored answer each time
- D. The model samples each next token from several likely ones

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** An LLM gives each possible next token a probability and samples from them, so the wording can change between runs. Inference doesn't retrain the model. A prompt that is too long causes an error or lost text, not three valid slogans. LLMs generate text and don't pick from a list of stored answers.

</details>

## Question 3

**Domain:** Fundamentals of GenAI
**Topic:** Model types

An insurance company wants one model that reads a customer's written description together with photos of the damaged car, and then writes a short claim summary.

Which type of model fits this need?

- A. A multi-modal model
- B. A text embedding model
- C. A text-only language model
- D. A text-to-image diffusion model

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The input combines text and images, which a multi-modal model can process together before it writes the summary. A text embedding model returns vectors, not a summary. A text-only model can't read the photos. A text-to-image diffusion model creates pictures, but here the company needs to understand them.

</details>

## Question 4

**Domain:** Fundamentals of GenAI
**Topic:** Chunking

A team created one embedding for each of its 300-page manuals. Searches find the right manual, but never the section that answers the question.

What should the team do first?

- A. Raise the temperature of the text model
- B. Convert each page of the manuals into an image
- C. Split the manuals into chunks and embed each chunk
- D. Train a new foundation model on the manuals

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** With one embedding for each chunk, the search can point to the section that matches the question. Temperature changes how text is generated, not what is found. Images of the pages don't make the search more precise by themselves. Training a foundation model is very expensive and doesn't solve a retrieval problem.

</details>

## Question 5

**Domain:** Fundamentals of GenAI
**Topic:** Transformers

A manager asks why transformer-based models handle long text better than older neural networks that read one word after another.

Which explanation is correct?

- A. They store every training document and search it for each prompt
- B. They use self-attention to relate all parts of the text to each other
- C. They follow grammar rules that language experts wrote by hand
- D. They remove noise from the text in many small steps

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Self-attention lets the model weigh how much each token matters to the others, even when they are far apart. A transformer learns patterns and doesn't search its training documents. Its language skill comes from training, not from handwritten rules. Removing noise step by step describes a diffusion model.

</details>
