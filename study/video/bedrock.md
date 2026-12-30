# Amazon Bedrock and AI coding tools

**Sources:** gemini/day-12-13.md, manus/day-13.md

## Two kinds of AI

- AI that helps **you** write software: **Kiro**
- AI that **your software** calls: **Amazon Bedrock**

### Narration

Artificial intelligence is new in this version of the exam. And there are two halves that people mix up.
+ One half helps you write software. That's a coding tool, such as Kiro.
+ The other half is called by your software. That's Amazon Bedrock.
You won't be asked to train a model, or to choose one. You'll be asked to call it properly, handle its errors, and give it the right permissions. That's ordinary developer work.

## Start with a specification

```flow
**`requirements.md`:** what should it do?
**`design.md`:** how will it work?
**`tasks.md`:** small steps, with tests
You **review** the code, and the pipeline tests it
```

### Narration

First, the tool that helps you. Kiro can work from a specification, instead of jumping straight into code.
+ It turns your idea into requirements. You read them, and correct them.
+ Then it proposes a design.
+ Then it splits the design into small tasks, and works through them.
+ And you review the result, just like a colleague's work.
Why the extra steps? A misunderstanding in the requirements costs one sentence to correct. In finished code, it costs an afternoon.

## Kiro in four words

| Feature | Purpose |
| --- | --- |
| **Specs** | Requirements, design and tasks |
| **Steering files** | Lasting rules for the project |
| **Hooks** | Actions that start by themselves |
| **MCP servers** | Connections to tools and data |

### Narration

Four words cover most of the questions about Kiro.
+ Specs are the documents you just saw.
+ Steering files hold rules that always apply, such as which libraries you use.
+ Hooks start something automatically. For example, run the tests whenever a file is saved.
+ And MCP servers connect the tool to other tools and data, such as the AWS documentation.
You may also see the name Amazon Q Developer. Support for its editor plugins ends in April twenty twenty-seven, and AWS points to Kiro. Whichever tool you use, you stay responsible for the code.

## Question 1

**Domain:** Development with AWS Services
**Topic:** AI coding tools

A team uses Kiro. Every suggestion should follow the team's rules for libraries, code style and folder structure, without anyone repeating them.

Which feature should the team use?

- A. Hooks
- B. Steering files
- C. MCP servers
- D. Specs

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Steering files hold lasting rules for the whole project. Hooks start actions, MCP servers connect tools and data, and specs describe one feature.

</details>

## Calling a model

| Operation | Use it for |
| --- | --- |
| **`Converse`** | One format for every chat model |
| **`ConverseStream`** | The same, but words arrive as they're written |
| **`InvokeModel`** | Each model's own format, images, embeddings |

### Narration

Now, your own application. Amazon Bedrock offers models from several companies through one service, and there are no servers to run.
+ Your first choice is the Converse operation. The request looks the same for every chat model, so you can switch models without rewriting your code.
+ If users wait too long for the first word, stream the answer.
+ Invoke Model is the older way. Each model has its own format there. You still need it for things like images.
You pay for tokens, which are pieces of words, both in and out. And Bedrock doesn't remember a conversation. Your application sends the earlier messages again each time, and pays for them again.

## The permission has another name

```json
{ "Effect": "Allow",
  "Action": "bedrock:InvokeModel",
  "Resource": "arn:aws:bedrock:ap-southeast-2::foundation-model/MODEL_ID" }
```

- Client for calls: **`bedrock-runtime`**
- Client for settings: **`bedrock`**

### Narration

Here's a detail that catches nearly everyone.
+ To call Converse, you need permission for Invoke Model. There's no separate Converse permission. Notice that the resource is one model, and that the account number is empty, because the model isn't yours.
+ In your code, use the client called bedrock runtime.
+ The one that's just called bedrock manages models and settings.

## Question 2

**Domain:** Security
**Topic:** Bedrock permissions

A Lambda function calls one model with the `Converse` operation and receives `AccessDeniedException`. The account may use the model.

What should the developer add to the function's role?

- A. `bedrock:Converse` on all resources
- B. `AmazonBedrockFullAccess`
- C. `bedrock:InvokeModel` on the model's ARN
- D. An access key in an environment variable

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** `Converse` is authorised by the InvokeModel action, and the ARN limits the role to one model. The first option names an action that doesn't authorise the call. Full access is far too much, and access keys don't belong in a function.

</details>

## Why did it stop?

| `stopReason` | What you do |
| --- | --- |
| **`end_turn`** | Use the answer |
| **`max_tokens`** | It was cut off. Raise the limit |
| **`tool_use`** | Run the tool, and send the result |
| **`guardrail_intervened`** | Show a friendly message |

### Narration

Every answer tells you why the model stopped, and your code should look.
+ End turn means that it finished. That's what you want.
+ Max tokens means that it was cut off, perhaps in the middle of a sentence. Raise your limit, or ask for less.
+ Tool use means that the model would like your code to do something, such as looking up an order.
+ And sometimes a guardrail stepped in. Show the user something friendly.
Even a complete answer is untrusted input. Check it as you'd check a form that a stranger filled in. And never run it as code.

## When it fails

| Error | Reaction |
| --- | --- |
| **Throttling**, 429 | Retry with **backoff and jitter**, or use a queue |
| **Unavailable**, 503 | Retry with backoff |
| **Access denied**, 403 | Fix it. **Don't retry** |
| **Validation**, 400 | Fix it. **Don't retry** |

### Narration

Errors come in two groups. The first two are worth another try.
+ Throttling means that you're above your quota. Wait a little longer each time, with some randomness. If it happens a lot, put a queue in front, or ask for a higher quota.
+ If the service is short of capacity, retrying helps as well.
+ But access denied will be denied again.
+ And a request that's wrong stays wrong.
Think about time, too. An answer can take many seconds, and a REST API normally waits for only twenty-nine. For longer work, stream the answer, or use a queue.

## Question 3

**Domain:** Troubleshooting and Optimization
**Topic:** Incomplete answers

An application asks a model for a summary with `Converse`. Long summaries end in the middle of a sentence. No error is logged.

What should the developer check FIRST?

- A. Whether `stopReason` is `max_tokens`
- B. Whether the role allows streaming
- C. Whether the VPC endpoint has private DNS
- D. Whether the model must be trained again

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** That value means that the answer reached the limit set for the request. Raise `maxTokens` or ask for a shorter summary. A missing permission or network path would cause an error or a timeout, and training isn't needed.

</details>

## Recap

- **Project rules for the tool:** steering files
- **Any chat model:** `Converse`
- **Permission:** `bedrock:InvokeModel`
- **429 and 503:** retry. **400 and 403:** fix

### Narration

Four things to take with you.
+ Steering files hold the rules, and specs come before code.
+ Converse gives you one format for every chat model.
+ The permission is Invoke Model, for one model only.
+ Retry when the service is busy. Fix the request when it's wrong.
In the lab, you build a small service that sorts support messages. You'll test it against bad answers, cut-off answers, and an attempt to trick it.
