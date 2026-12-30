# Day 15: Choosing a foundation model and inference parameters

**Domain:** Applications of Foundation Models (28%)

Today starts the largest domain. A **foundation model** (FM) is a large model, already trained on broad data, that can do many tasks. Amazon Bedrock offers models from many companies, so two questions come up in every project: which model, and with which settings?

## Objectives

- [ ] Name the criteria for choosing a foundation model, and the question behind each
- [ ] Choose the smallest model that is good enough
- [ ] Explain when prompt caching saves money and time
- [ ] Explain temperature, top P, top K, maximum length and stop sequences
- [ ] Choose settings for a factual task and for a creative task

## Core concepts

### Selection criteria

Think of hiring for a job. You don't hire a professor to sort the post, and you don't ask the mail clerk to design a bridge. A model is chosen in the same way: start from the job.

| Criterion | Question to ask | Example |
| --- | --- | --- |
| **Modality** | Which kinds of data go in and come out: text, image, audio, video? | Questions about photos need a model that accepts images |
| **Cost** | What do the input and output tokens cost at your volume? | Millions of short messages: a small, cheap model |
| **Latency** | How long may a user wait for the answer? | Live chat needs a fast model |
| **Multilingual support** | Does it work well in your users' languages? | Test it in Bangla, not only in English |
| **Model size and complexity** | How difficult is the reasoning? | Sorting emails is easy, comparing contracts is hard |
| **Customisation** | Can this model be fine-tuned, if you need that? | Only some models support it |
| **Input and output length** | Does the longest document fit, and is the answer long enough? | A 300-page report needs a large context window |
| **Prompt caching** | Do many requests repeat the same long text, and does the model support caching? | Many questions about one manual |

- The **context window** is the most text, in tokens, that a model can work with at once. The **maximum output** is a separate, usually smaller limit.
- **Larger models** usually reason better, but they usually cost more and answer more slowly.
- Some criteria are **hard requirements**. If the task needs images, a text-only model is out, however cheap it is. Check these first, then compare the rest.

In Amazon Bedrock, each model has a **model card** in the documentation. It lists the modalities, context window, maximum output, Regions and supported features.

### How to choose

```flow
Write down the **task** and the minimum quality that you need
Remove models that miss a **hard requirement**: modality, language, length, Region
Test a **small** model first, with your own examples
Good enough: use it | Not good enough: try the next larger model
Check again when new models appear or your needs change
```

AWS recommends this order: start with the smallest model, and move up only when the quality isn't sufficient. A public ranking tells you how a model does in general. Your own examples tell you how it does your job. Day 21 covers evaluation.

One application can also use two models: a small one for easy requests and a large one for hard ones. **Intelligent prompt routing** in Amazon Bedrock does this between models of the same family.

### Prompt caching

Imagine that 500 employees ask questions about the same long manual. Without caching, the model processes the whole manual 500 times. With **prompt caching**, Bedrock keeps the processed beginning of the prompt for a short time and reuses it.

- It lowers **latency** and the **cost of input tokens**. It doesn't make the output cheaper.
- It works on a repeated **beginning**. Put the fixed text first (instructions, manual) and the changing question last.
- The cache expires. For many models, this happens after 5 minutes without use, and each use restarts the clock.
- Writing to the cache can cost more than normal input. So it pays off when the same text comes back often, not when every prompt is different.
- Only some models support it, and a reuse isn't guaranteed.

Caching doesn't store finished answers. The model still writes a new answer each time.

### Inference parameters

**Inference** means using a trained model. An **inference parameter** is a setting that you send with a request. It changes this one answer. It doesn't train or change the model.

A model writes one token at a time. For each token, it has a list of candidates with probabilities. You saw this example on Day 8. Take the sentence "I hear the hoof beats of…":

| Candidate | Probability |
| --- | ---: |
| horses | 70% |
| zebras | 20% |
| unicorns | 10% |

The first three parameters below decide how it picks from this list. The last two decide when it stops.

| Parameter | What it does | Low value | High value |
| --- | --- | --- | --- |
| **Temperature** | Makes unlikely tokens less or more likely | Focused, repeatable: nearly always "horses" | Varied, creative: "unicorns" gets a real chance |
| **Top K** | Keeps only the K most likely candidates | K = 2 leaves "horses" and "zebras" | More candidates stay |
| **Top P** | Keeps the most likely candidates that together reach P | P = 0.7 leaves only "horses" | P = 0.9 leaves "horses" and "zebras" |
| **Maximum output length** | Limits the tokens in the answer | Short and cheap, but it may be cut off | Room for long answers |
| **Stop sequences** | Ends the answer when the model writes a certain text | — | — |

- Top K counts **candidates**. Top P adds up **probability**.
- The maximum length is a **limit, not a target**. The model doesn't plan for it, so an answer can end in the middle of a sentence. To get a short answer, also ask for one: "Answer in two sentences."
- Output tokens usually cost more than input tokens, so a length limit protects your budget.
- A stop sequence is useful in a fixed format. For example, stop at `END` or at the next `Question:`.

### Which settings for which task

| Task | Temperature and top P | Length |
| --- | --- | --- |
| Extract data, classify, answer from a document | Low | Short |
| Write advertising ideas, stories, names | Higher | As needed |
| Summarise a report | Low | Medium, and say how long in the prompt |

A low temperature makes answers more **consistent**, not more **true**. If the model has learned something wrong, it repeats it calmly. For true answers about your own data, give the model the data. Day 16 covers this.

Change temperature or top P, not both at once. Otherwise you can't tell which one had the effect.

> Not every model accepts every parameter. For some recent models, the Bedrock documentation says to leave temperature and top P at their defaults, and top K isn't supported. For the exam, learn the effects in the table. For a real project, read the model card.

## Exam traps and keywords

| If you see | Think |
| --- | --- |
| "Consistent", "repeatable", "less random" | Lower the temperature |
| "More creative", "more varied ideas" | Raise the temperature or top P |
| "Answers are cut off" | Raise the maximum output length |
| "Answers are too long and too expensive" | Limit the output length, and ask for a short answer |
| "Consider only the 10 most likely tokens" | Top K |
| "Stop when the model writes a certain word" | Stop sequence |
| "The same long document in every request" | Prompt caching |
| "Images and text in one request" | Multi-modal model |
| "Simple task, high volume, lowest cost" | Small model |
| "Doesn't fit into the prompt" | Larger context window |

- **Trap: the largest model is the best choice.** The best model is the smallest one that meets the need.
- **Trap: temperature 0 stops hallucinations.** It reduces randomness, not mistakes.
- **Trap: inference parameters train the model.** They only affect the current request.
- **Trap: maximum length controls the input.** It limits the answer. The context window limits what fits in.

## Hands-on lab

Use the lab `aif-prompts`. Do Level 2, on **inference parameters**. Levels 3 and 4 come on Day 18, and Levels 5 and 6 on Day 19.

- [ ] Before you start, write down what you expect to happen at a low and at a high temperature.
- [ ] Do Level 2 in one language: Python or Node.js.
- [ ] Change one parameter at a time, and repeat the same prompt several times. Look at how much the answers differ, not only at whether they are good.
- [ ] Set a very small output limit. Look for the answer that ends too early, and for the stop reason in the response.
- [ ] Add a stop sequence, and check where the answer ends.
- [ ] Compare the results with your expectation. If you use a simulator, the texts are made up, so look at the request and the response fields instead.
- [ ] On paper, choose a model type and settings for these three tasks, and then compare with the model answer.

| Task | Model answer |
| --- | --- |
| Sort 2 million support emails a month into five groups | Small text model, low temperature, very short output |
| Suggest 20 names for a new café | Small or medium text model, higher temperature |
| Answer questions about photos of damaged parcels | Multi-modal model with image input, low temperature |

- [ ] Do the clean-up at the end of the lab.

## Flashcards

- What does a low temperature do? :: It makes the model prefer the most likely tokens, so answers are more consistent.
- What is the difference between top K and top P? :: Top K keeps a fixed number of candidates. Top P keeps the candidates that together reach a share of the probability.
- What happens when the answer reaches the maximum output length? :: It is cut off, even in the middle of a sentence.
- What is a stop sequence? :: A text that ends the answer when the model writes it.
- Do inference parameters change the model? :: No. They affect only the current request.
- What does prompt caching reduce? :: Latency and the cost of repeated input tokens.
- Where does the fixed text go for prompt caching? :: At the beginning of the prompt, with the changing part at the end.
- What is a context window? :: The most text, in tokens, that a model can work with at once.
- Which model size should you test first? :: The smallest one that could meet the need.
- What does modality mean? :: The kind of data that a model takes in or gives back, such as text, image, audio or video.
- Does temperature 0 prevent hallucinations? :: No. It makes answers more consistent, not more correct.

## Sources

- [Exam guide: domain 3](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/ai-practitioner-01-domain3.html)
- [Inference parameters](https://docs.aws.amazon.com/bedrock/latest/userguide/inference-parameters.html)
- [InferenceConfiguration](https://docs.aws.amazon.com/bedrock/latest/APIReference/API_runtime_InferenceConfiguration.html)
- [Prompt caching](https://docs.aws.amazon.com/bedrock/latest/userguide/prompt-caching.html)
- [Models at a glance](https://docs.aws.amazon.com/bedrock/latest/userguide/model-cards.html)
- [Model card with limited sampling parameters](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-anthropic-claude-opus-5-6.html)
- [Supported models for fine-tuning](https://docs.aws.amazon.com/bedrock/latest/userguide/custom-model-supported.html)
- [Intelligent prompt routing](https://docs.aws.amazon.com/bedrock/latest/userguide/prompt-routing.html)
- [Generative AI Lens: right-size the model](https://docs.aws.amazon.com/wellarchitected/latest/generative-ai-lens/gencost01-bp01.html)
- [Amazon Bedrock pricing](https://aws.amazon.com/bedrock/pricing/)

## Question 1

**Domain:** Applications of Foundation Models
**Topic:** Temperature

An insurance company uses a foundation model to extract the claim number and date from letters. The same letter sometimes gives differently worded results. The company wants results that are as consistent as possible.

Which change should the company make?

- A. Raise the top K value
- B. Raise the maximum output length
- C. Lower the temperature
- D. Turn on prompt caching

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** A lower temperature makes the model prefer the most likely tokens, so repeated requests give more similar results. A higher top K lets in more unlikely tokens and adds variation. A larger output limit only gives room for longer answers. Prompt caching saves time and input cost, but the model still generates each answer anew.

</details>

## Question 2

**Domain:** Applications of Foundation Models
**Topic:** Stop sequences

A foundation model writes quiz questions for a training company. After each question it writes `END`, and then it adds notes that nobody needs. The application should receive only the text before `END`.

Which setting should the company change?

- A. Add `END` as a stop sequence
- B. Raise the temperature
- C. Lower the value of top K
- D. Raise the maximum output length

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** A stop sequence ends the answer when the model writes the chosen text. A higher temperature makes the text more varied. A lower top K leaves fewer candidates for each token, but doesn't end the answer at a certain word. A higher maximum length leaves even more room for the notes.

</details>

## Question 3

**Domain:** Applications of Foundation Models
**Topic:** Prompt caching

An assistant on Amazon Bedrock answers questions about one 200-page safety manual. The full manual is sent with every question, and hundreds of questions arrive each hour. The company wants to reduce the input cost and the waiting time without changing the model or the content of the prompt.

What should the company use?

- A. A higher temperature
- B. A stop sequence
- C. A lower top P value
- D. Prompt caching

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** The same long text starts every request, so its processed form can be reused, which lowers latency and the cost of input tokens. Temperature and top P change how the next token is chosen, not how much input is processed. A stop sequence can shorten the output, but the manual would still be processed in full each time.

</details>

## Question 4

**Domain:** Applications of Foundation Models
**Topic:** Maximum output length

A travel company uses a foundation model to write trip descriptions. Many descriptions end in the middle of a sentence. The style and the facts are fine.

What is the MOST likely cause?

- A. The temperature is too low
- B. The maximum output length is too small
- C. The model doesn't support images
- D. The top K value is too high

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** When an answer reaches the maximum number of output tokens, generation stops at once, even inside a sentence. Temperature and top K influence which words are chosen, not where the text is cut. Image support doesn't matter for a text-only task.

</details>

## Question 5

**Domain:** Applications of Foundation Models
**Topic:** Selection criteria

A company plans a live chat for customers in Japan, Brazil and Germany. Customers type short text questions in their own language and expect an answer within two seconds.

Which TWO criteria are the MOST important for choosing the model? (Select TWO.)

- A. Support for video output
- B. Multilingual support
- C. Support for very long documents
- D. Low latency
- E. Number of image styles

<details>
<summary>Answer</summary>

**Answer:** B, D

**Explanation:** The customers write in three languages and expect a quick reply, so language support and latency decide. Video output and image styles don't matter in a text chat. The questions are short, so support for very long documents adds nothing.

</details>
