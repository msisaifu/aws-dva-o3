# Day 18: Prompt engineering techniques

**Domain:** Applications of Foundation Models (28%)

A **prompt** is everything that you send to a model to get an answer. **Prompt engineering** means writing and improving prompts until the answers are good enough. It is the cheapest way to better results, because the model itself doesn't change.

## Objectives

- [ ] Name the four parts of a prompt and find them in an example
- [ ] Explain what a negative prompt is
- [ ] Tell zero-shot, single-shot, few-shot and chain-of-thought prompting apart
- [ ] Explain what a prompt template is for
- [ ] List the best practices and say how each improves the answers

## Core concepts

### The parts of a prompt

Think of a note for a colleague who is new and can't ask you anything. "Do the report" isn't enough. A good note says what to do, why, with which material, and what the result should look like.

| Part | Question that it answers | Example |
| --- | --- | --- |
| **Instruction** | What should the model do? | "Summarise the review." |
| **Context** | What does it need to know about the situation? | "The reader is a hotel manager." |
| **Input data** | Which material should it work on? | The text of the review |
| **Output format** | What should the answer look like? | "One sentence, then the mood: good or bad." |

Here are all four together:

```
You help the manager of a small hotel.
Summarise the guest review between the tags in one sentence.
Then write the mood on a new line: good or bad.

<review>
The room was clean and quiet, but breakfast ended too early.
</review>
```

The tags aren't special commands. They show where the input data begins and ends, so the model doesn't confuse it with your instruction. Not every prompt needs every part. A simple question may need only an instruction.

### Negative prompts

A **negative prompt** says what you **don't** want. It is best known from image generation, where some models have a separate field for it. If you ask for a woman on a ship and write "waves, clouds" in the negative field, the model tries to leave them out.

In a text prompt, you write it as part of the instruction: "Don't mention prices." It usually works better to add what the model should do instead: "Don't mention prices. Refer the customer to the price list."

A negative prompt is a request, not a lock. For content that must never appear, use a guardrail as well.

### Techniques

A **shot** is one worked example in the prompt: an input with the right output.

| Technique | What is in the prompt | Choose it when |
| --- | --- | --- |
| **Zero-shot** | The task, without an example | The task is common and clear |
| **Single-shot** (one-shot) | The task and one example | One example is enough to show the format |
| **Few-shot** | The task and several examples | The categories, tone or format are special to you |
| **Chain-of-thought** | A request to work step by step | The task needs several steps of reasoning, such as a calculation |

A few-shot prompt looks like this:

```
Sort each message into one group: Billing, Technical or Other.

Message: I was charged twice this month.
Group: Billing

Message: The app closes when I open a photo.
Group: Technical

Message: Do you have an office in Sylhet?
Group:
```

- For simple classification, AWS suggests three to five examples. Choose varied ones that look like your real data. If all examples come from one group, the answers may lean that way too.
- Giving examples in a prompt is also called **in-context learning**. The model isn't trained, and the examples cost input tokens in every request.
- **Chain-of-thought** can be as short as "Think step by step." The model writes the steps in between, which often improves the result and shows where it went wrong. The price is more output tokens and a longer wait, so don't use it for simple tasks.
- Techniques combine. A few-shot prompt can show examples with the reasoning steps written out.

> Some newer models can reason step by step by themselves, as a setting. This is often called **reasoning**. The idea and the price are the same: better answers to hard questions, but more tokens and time.

### Prompt templates

A **prompt template** is a prompt with gaps. The fixed text stays the same, and your application fills in the variables:

```
Summarise the {{document_type}} below for {{audience}}.
Use at most {{number}} sentences.

{{text}}
```

It works like a form letter. Everyone in the company uses the tested text, the results are more consistent, and a change is made in one place. Day 19 covers how to store and version templates.

### From first draft to good prompt

```flow
Write a **first prompt** with a clear instruction
Test it on **several real examples**, not only one
Find the pattern in the mistakes, and change **one thing**
Good enough on the examples? | Not yet: change and test again
Check it on **new examples** that you haven't used so far
```

The last step matters. A prompt can fit your test examples by chance and fail on others.

### Best practices

| Practice in the exam guide | What it means | How it improves quality |
| --- | --- | --- |
| **Experimentation** | Try versions and compare them | You keep what works, not what sounds good |
| **Guardrails** | Set limits for topics and content, in the prompt and with Amazon Bedrock Guardrails | Fewer harmful or off-topic answers |
| **Discovery** | Explore what the model can do before you build | You find useful abilities and weak points early |
| **Specificity and concision** | Say exactly what you want, in few words | Less guessing by the model |
| **Using multiple comments** | Split a request into several short notes or instructions | The model is less likely to miss a part |

The AWS pages used for this lesson don't define "using multiple comments". The meaning in the table is the common reading.

More habits that help:

- **Give a way out**: "If the answer isn't in the text, say that you don't know." This reduces invented answers.
- With a long text, put the **question or instruction at the end**, after the text.
- Specific doesn't mean long. "Write something about our product" is short but vague. "Write three sentences about our water bottle for cyclists" is short and specific.

Prompt engineering has limits. It can't give the model knowledge that it doesn't have. For that, use RAG (Day 16). A prompt that works well with one model may need changes for another.

## Exam traps and keywords

| If you see | Think |
| --- | --- |
| "Without any examples" | Zero-shot |
| "One example in the prompt" | Single-shot |
| "A few labelled examples in the prompt" | Few-shot |
| "Step by step", "show the reasoning", "multi-step problem" | Chain-of-thought |
| "Leave out", "exclude from the image" | Negative prompt |
| "Reuse the same prompt with different inputs" | Prompt template |
| "Improve answers without training, at the lowest cost" | Prompt engineering |
| "Answers have the wrong format" | State the output format, or add examples |

- **Trap: few-shot prompting is fine-tuning.** Examples in a prompt don't change the model.
- **Trap: a longer prompt is a better prompt.** Extra text costs tokens and can hide the instruction.
- **Trap: chain-of-thought is always better.** For a simple task, it only adds cost and time.
- **Trap: a negative prompt guarantees that something stays out.** It lowers the chance. A guardrail adds a separate check.
- **Trap: "zero-shot" means zero instructions.** It means zero examples.

## Hands-on lab

Use the lab `aif-prompts`. Do Level 3 on **prompt techniques** and Level 4 on **negative prompts and templates**. You did the levels on inference parameters on Day 15, and the levels on prompt versions and hijacking come on Day 19.

- [ ] Before you start, write a prompt for this task: sort customer messages into three groups. Mark the instruction, context, input data and output format.
- [ ] In Level 3, send the zero-shot prompt twice. Look at the format of the answers: is it the same each time?
- [ ] Send the prompts with one and with several examples. Look at what the examples change, and at the number of input tokens.
- [ ] Send the chain-of-thought prompt. Compare the output tokens with those of the direct answer.
- [ ] In Level 4, see what the negative prompt changes. Then fill the same template with two different inputs.
- [ ] If you use a simulator, the answers are made up. Then compare the prompts and the token counts, not the quality.
- [ ] Improve this weak prompt on paper: "Tell me about this feedback." Then compare with the model answer.

| Part | Model answer |
| --- | --- |
| Context | "You help the support team of an online shop." |
| Instruction | "Find the main complaint in the feedback below." |
| Output format | "Answer in one sentence of at most 20 words. If there is no complaint, write: none." |
| Input data | The feedback, between tags |

- [ ] Do the clean-up at the end of the lab.

## Flashcards

- What are the four parts of a prompt? :: Instruction, context, input data and output format.
- What is a shot? :: One worked example in the prompt: an input with the right output.
- What is zero-shot prompting? :: Giving the task without any example.
- When does few-shot prompting help most? :: When the categories, tone or format are special to you.
- What is chain-of-thought prompting? :: Asking the model to work step by step before it answers.
- What does chain-of-thought cost? :: More output tokens and a longer wait.
- What is a negative prompt? :: A statement of what the answer or image should not contain.
- What is a prompt template? :: A tested prompt with variables that the application fills in.
- Does few-shot prompting change the model? :: No. The examples work only in that request.
- How can a prompt reduce invented answers? :: Allow the model to say that it doesn't know.
- Where should the question go when the prompt has a long text? :: At the end, after the text.

## Sources

- [Exam guide: domain 3](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/ai-practitioner-01-domain3.html)
- [What is prompt engineering? (Bedrock)](https://docs.aws.amazon.com/bedrock/latest/userguide/what-is-prompt-engineering.html)
- [Prompt engineering concepts](https://docs.aws.amazon.com/bedrock/latest/userguide/prompt-engineering-guidelines.html)
- [Design a prompt](https://docs.aws.amazon.com/bedrock/latest/userguide/design-a-prompt.html)
- [What is prompt engineering? (AWS)](https://aws.amazon.com/what-is/prompt-engineering/)
- [Few-shot prompting with Amazon Nova](https://docs.aws.amazon.com/nova/latest/userguide/prompting-examples.html)
- [Chain-of-thought with Amazon Nova](https://docs.aws.amazon.com/nova/latest/userguide/prompting-chain-of-thought.html)
- [Negative prompts for images](https://docs.aws.amazon.com/nova/latest/userguide/prompting-image-negative.html)
- [Model reasoning](https://docs.aws.amazon.com/bedrock/latest/userguide/inference-reasoning.html)
- [Amazon Bedrock Guardrails](https://docs.aws.amazon.com/bedrock/latest/userguide/guardrails.html)

## Question 1

**Domain:** Applications of Foundation Models
**Topic:** Few-shot prompting

A company sorts messages into its own categories, such as "Blue desk" and "Green desk". A foundation model often chooses wrongly, because the names mean nothing to it. The company adds four sample messages with the correct category to the prompt.

Which technique is this?

- A. Few-shot prompting
- B. Zero-shot prompting
- C. Fine-tuning
- D. Negative prompting

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Several worked examples inside the prompt are the mark of few-shot prompting. Zero-shot prompting has no examples. Fine-tuning uses examples too, but in a training job that changes the model. A negative prompt says what to leave out.

</details>

## Question 2

**Domain:** Applications of Foundation Models
**Topic:** Chain-of-thought

A foundation model works out the total price of orders with discounts, delivery costs and tax. It often gives only a wrong final number. The team wants to improve the reasoning and see where mistakes happen, without training a model.

Which technique should the team use?

- A. Single-shot prompting with a finished total
- B. A negative prompt
- C. Chain-of-thought prompting
- D. A smaller output limit

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Asking for the steps in between helps with problems that have several stages, and it shows which step failed. One example with only a finished total shows the format, but not the way to the result. A negative prompt says what to avoid. A smaller output limit leaves less room for the steps.

</details>

## Question 3

**Domain:** Applications of Foundation Models
**Topic:** Negative prompts

A designer creates images of an empty beach with an image generation model. People keep appearing in the pictures. The model has a separate field for things to avoid.

What should the designer do?

- A. Add more pictures of people to the prompt
- B. Write "people" in the negative prompt
- C. Ask the model to think step by step
- D. Turn the prompt into a template

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** A negative prompt names what the image shouldn't contain. Pictures of people would push the model in the wrong direction. Step-by-step reasoning helps with problems that have several stages, not with unwanted objects. A template makes a prompt reusable, but it doesn't change what appears.

</details>

## Question 4

**Domain:** Applications of Foundation Models
**Topic:** Prompt templates

Twelve employees write their own prompts to summarise contracts. The summaries differ in length and structure. The company wants consistent results, and only the contract text and the reader should change.

What should the company introduce?

- A. A higher temperature
- B. A vector store
- C. A model trained from scratch
- D. A shared prompt template

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** A template keeps the tested instruction and format fixed, and has variables for the contract and the reader. A higher temperature makes answers more varied. A vector store helps to find passages, not to unify instructions. Training a model from scratch is far too expensive for this need.

</details>

## Question 5

**Domain:** Applications of Foundation Models
**Topic:** Best practices

A team uses the prompt "Write something about our new bicycle." The answers are vague and have a different length each time.

Which TWO changes follow prompt engineering best practices? (Select TWO.)

- A. State the reader, the main points and the number of sentences
- B. Repeat the same sentence five times
- C. Remove the word "bicycle" to give the model more freedom
- D. Raise the maximum output length
- E. Test several versions of the prompt and compare the answers

<details>
<summary>Answer</summary>

**Answer:** A, E

**Explanation:** Specific instructions leave less to guess, and comparing versions shows what really works. Repeating a vague sentence adds tokens, but no information. Removing the subject makes the prompt even vaguer. A larger output limit allows longer answers, but doesn't make them clearer or more even.

</details>
