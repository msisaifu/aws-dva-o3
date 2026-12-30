# Day 9: GenAI use cases, the foundation model lifecycle and token pricing

**Domain:** Fundamentals of GenAI (24%)

Yesterday you learned how generative AI works. Today answers three practical questions: what can you use it for, how does a foundation model come to life, and what do you pay for?

## Objectives

- [ ] Match a business need to a GenAI use case
- [ ] Put the stages of the foundation model lifecycle in order, and say what happens in each
- [ ] Explain token-based pricing, and work out a simple cost
- [ ] Explain how tokens affect response time

## Core concepts

### Use cases

GenAI fits when the result is **new content**, or when people want to use **ordinary language**.

| Use case | Example | What the model does |
| --- | --- | --- |
| **Summarisation** | A 40-page report becomes one page | Shortens text and keeps the main points |
| **AI assistant** | Staff ask questions about company policy | Answers in a conversation |
| **Customer service agent** | A customer changes a booking by chat | Understands the request and uses tools to act |
| **Translation** | A product page in five languages | Rewrites text, and can follow a tone |
| **Code generation** | A developer asks for a test or an explanation | Writes, explains and reviews code |
| **Image, video and audio generation** | Pictures for a campaign, or a spoken reply | Creates media from a prompt |
| **Search** | "Shoes for a wet hike" finds the right products | Compares meanings with embeddings |
| **Recommendations** | "You may also like…" with a reason | Finds similar items and explains the choice |

GenAI isn't the best answer to everything. To predict next month's sales as a number, traditional ML usually fits better. For a tax calculation, use normal code. A ready-made service, such as Amazon Translate, can also be simpler than a foundation model.

**Older material differs.** Many courses name Amazon Nova Canvas for images and Amazon Nova Reel for video. Both reached end of life on Amazon Bedrock on 30 September 2026, and requests to them fail. The use cases still exist, with models from other providers. Before you choose a model, check its status in its model card.

### The foundation model lifecycle

The exam guide names seven stages. Think of a new doctor: broad education, then a speciality, exams, work and feedback from patients.

```flow
**Data selection**: gather broad, good-quality data
**Model selection**: choose the type and size of model, or an existing model
**Pre-training**: learn general patterns from huge amounts of data
**Fine-tuning**: adjust the model for a task or a field, with a smaller data set
**Evaluation**: test quality, safety and fit for the business goal
**Deployment**: make the model available to applications
**Feedback**: collect ratings and problems, then improve
```

After feedback, you may return to an earlier stage. That is why it is called a cycle.

| | Pre-training | Fine-tuning |
| --- | --- | --- |
| Goal | General knowledge and language skills | Better results for one task or field |
| Data | Huge, mostly unlabelled | Smaller, often labelled examples |
| Cost and time | Very high | Much lower, but not free |
| Who does it | Mainly model providers | Companies with a special need |

- Most companies **don't pre-train**. They select an existing foundation model and may not fine-tune it either. A better prompt, or RAG (finding the right text in your documents and adding it to the prompt, Day 16), is often enough.
- **Pre-training** usually uses **self-supervised learning**: the model hides part of the data from itself and learns to predict it, so people don't label each example.
- **Evaluation comes before deployment**, and it continues afterwards, because users and data change.

Day 20 covers training and fine-tuning in more detail, and Day 21 covers evaluation.

### Token-based pricing

With on-demand use of a text model on Amazon Bedrock, you pay for the tokens you use:

- **Input tokens**: everything you send. That includes instructions, documents, examples, earlier messages and the new question.
- **Output tokens**: everything the model writes.

Each has its own price, and an **output token usually costs more** than an input token. Prices differ between models. Image and video models are priced differently, for example per image or per second of video.

Here is an example with **invented prices**: USD 1 for each million input tokens and USD 4 for each million output tokens. An assistant handles 100,000 requests a month. Each request has 2,000 input tokens and 500 output tokens.

| Item | Tokens in a month | Cost |
| --- | ---: | ---: |
| Input | 200 million | USD 200 |
| Output | 50 million | USD 200 |
| Total | 250 million | **USD 400** |

The output is only one fifth of the tokens, but half of the cost. If answers become half as long, the total falls to USD 300.

A chat also grows. A model doesn't remember earlier messages by itself, so the application sends the history again each time. The tenth question can cost much more than the first.

### How tokens affect response time

The model writes **one token at a time**, so a long answer takes longer. A long input also takes time to process, but the length of the output often matters more. A smaller model usually answers faster than a large one.

| Action | Cost | Response time |
| --- | --- | --- |
| Ask for a shorter answer, or limit the output tokens | Lower | Faster |
| Remove unneeded text from the prompt | Lower | Often faster |
| Choose a smaller model that is good enough | Usually lower | Usually faster |
| **Prompt caching**: Bedrock keeps a long, repeated beginning of the prompt for a short time and reuses it | Lower for the tokens that are read from the cache | Faster for that part |
| **Batch inference** for work that can wait | 50% lower for selected models | Slower: results arrive later |
| **Streaming** the answer | No change | Feels faster: the first words appear sooner |

The Amazon Bedrock **CountTokens** API tells you how many input tokens a request has, without running the model. The call is free, but not every model supports it. Remember that the count depends on the model.

Day 13 compares the other ways to pay, such as reserved capacity.

## Exam traps and keywords

| If you see | Think |
| --- | --- |
| "Shorten long documents" | Summarisation |
| "Create marketing pictures from a description" | Image generation |
| "Learn general patterns from massive unlabelled data" | Pre-training |
| "Adapt an existing model with labelled examples" | Fine-tuning |
| "Users rate the answers, and the team improves the model" | Feedback stage |
| "Reduce cost and response time of long answers" | Limit the output tokens |
| "Thousands of documents, results needed tomorrow" | Batch inference |
| "The same long document in every request" | Prompt caching |

- **Trap: you pay only for the answer.** Input tokens cost money too, including the chat history.
- **Trap: you pay per request or per word.** On-demand text models charge per token.
- **Trap: every company must pre-train a model.** Most start from an existing one.
- **Trap: streaming saves money.** The number of tokens is the same.
- **Trap: temperature changes the price.** It changes how varied the answer is. Only the number of tokens and the model change the token cost.

## Hands-on lab

Today's lab is `aif-prompts`. Do only Level 1, on tokens and cost. The other levels belong to Days 15, 18 and 19.

- [ ] Before you start, guess how many tokens this sentence has: "Please summarise this customer review in one sentence."
- [ ] Do Steps 1.1 and 1.2. Compare your guess with the count, and look at input and output tokens separately.
- [ ] Do Step 1.3. Ask for a long answer, then a short one. Notice which number falls: input, output or both.
- [ ] Watch the input tokens grow when the earlier messages of a chat are sent again.
- [ ] Use the invented prices from this lesson. What does the assistant cost if the input falls to 1,000 tokens and the output stays at 500? Then check: input USD 100, output USD 200, total USD 300.
- [ ] Follow the clean-up at the end of the lab if you stop here.

## Flashcards

- When does GenAI fit a problem? :: When the result is new content, or people want to use ordinary language.
- What are the seven stages of the foundation model lifecycle? :: Data selection, model selection, pre-training, fine-tuning, evaluation, deployment and feedback.
- What does pre-training give a model? :: General knowledge and language skills, from huge amounts of data.
- What does fine-tuning do? :: It adapts an existing model to a task or field with a smaller data set.
- Why does the lifecycle repeat? :: Feedback after deployment leads to new improvements.
- What do you pay for with on-demand text models? :: Input tokens and output tokens, each at its own price.
- Which tokens usually cost more? :: Output tokens.
- Why does a long chat cost more with each message? :: The application sends the history again as input tokens.
- Why does a long answer take longer? :: The model writes one token at a time.
- When is batch inference a good choice? :: When many requests can wait for their results and a lower price matters.
- What does streaming change? :: The first words appear sooner, but the number of tokens stays the same.
- What does the CountTokens API do? :: It counts the input tokens of a request without running the model.

## Sources

- [Exam guide: Fundamentals of GenAI](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/ai-practitioner-01-domain2.html)
- [Generative AI lifecycle](https://docs.aws.amazon.com/wellarchitected/latest/generative-ai-lens/generative-ai-lifecycle.html)
- [What is generative AI?](https://aws.amazon.com/what-is/generative-ai/)
- [What are foundation models?](https://aws.amazon.com/what-is/foundation-models/)
- [Model customisation in Amazon Bedrock](https://docs.aws.amazon.com/bedrock/latest/userguide/custom-models.html)
- [Amazon Bedrock pricing](https://aws.amazon.com/bedrock/pricing/)
- [Count tokens](https://docs.aws.amazon.com/bedrock/latest/userguide/count-tokens.html)
- [Prompt caching](https://docs.aws.amazon.com/bedrock/latest/userguide/prompt-caching.html)
- [Batch inference](https://docs.aws.amazon.com/bedrock/latest/userguide/batch-inference.html)
- [Model lifecycle, with the models that reached end of life](https://docs.aws.amazon.com/bedrock/latest/userguide/model-lifecycle-legacy.html)

## Question 1

**Domain:** Fundamentals of GenAI
**Topic:** Token-based pricing

A company uses an on-demand text model on Amazon Bedrock. Each request has a short question, but the model writes several pages. The company wants to lower the cost and get answers sooner. Short answers are enough for its users.

Which change helps with both goals?

- A. Limit the length of the model's answers
- B. Add more examples to each prompt
- C. Raise the temperature of the model
- D. Stream the answers to the users

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Fewer output tokens cost less and take less time to write, because the model produces one token at a time. More examples add input tokens. Temperature changes how varied the answers are, not their price. Streaming shows the first words sooner, but the same number of tokens is generated and paid for.

</details>

## Question 2

**Domain:** Fundamentals of GenAI
**Topic:** Foundation model lifecycle

A model provider trains a new model on a huge collection of general, mostly unlabelled text, so that it learns language patterns before it is adapted to any task.

Which stage of the foundation model lifecycle is this?

- A. Fine-tuning
- B. Evaluation
- C. Pre-training
- D. Deployment

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Pre-training gives a model its general abilities from massive, broad data. Fine-tuning comes later and uses a smaller data set for a task or field. Evaluation measures the quality of a model. Deployment makes a finished model available to applications.

</details>

## Question 3

**Domain:** Fundamentals of GenAI
**Topic:** Use cases

A company is comparing four projects. It wants to start with the one that suits generative AI best.

Which project should it choose?

- A. Calculate the exact sales tax for each invoice
- B. Turn long meeting transcripts into short summaries
- C. Predict next month's electricity use as a number
- D. Block a login after five wrong passwords

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Summarising creates new text from existing text, which is a typical GenAI use case. A tax calculation needs an exact result from fixed rules. Predicting a number from past values is a forecasting task for traditional ML. Blocking a login is a simple rule in normal code.

</details>

## Question 4

**Domain:** Fundamentals of GenAI
**Topic:** Batch inference

A publisher wants to create short descriptions for 200,000 old articles with a foundation model on Amazon Bedrock. The results are needed next week, and the price must be as low as possible. The chosen model supports every option below.

Which approach fits BEST?

- A. On-demand requests with streamed answers
- B. Pre-training a new model on the articles
- C. A chat session that keeps all articles in its history
- D. Batch inference with the results in Amazon S3

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Batch inference processes many prompts without an immediate answer and costs less than on-demand use for selected models. Streaming helps a person who is waiting, but doesn't lower the price. Pre-training a model is far too expensive for this task. A chat history with all articles would send enormous numbers of input tokens and wouldn't fit in the context window.

</details>

## Question 5

**Domain:** Fundamentals of GenAI
**Topic:** Input tokens

The cost of a chat assistant rises with each message in a conversation, although the questions and answers stay about the same length. The assistant uses an on-demand text model.

Which TWO facts explain this? (Select TWO.)

- A. The model is fine-tuned again after each message
- B. The earlier messages are sent again with each new request
- C. The price of each token rises during a conversation
- D. The model charges for each minute that the chat stays open
- E. Everything in the prompt is charged as input tokens

<details>
<summary>Answer</summary>

**Answer:** B, E

**Explanation:** The model doesn't remember the conversation by itself, so the application sends the history again, and all of that text is charged as input. Inference doesn't fine-tune a model. The price for each token doesn't rise because a chat is long. On-demand text models charge for tokens, not for the time that a chat is open.

</details>
