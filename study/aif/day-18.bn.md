# দিন 18: Prompt engineering-এর কৌশল

**Domain:** Applications of Foundation Models (28%)

উত্তর পাওয়ার জন্য model-কে আপনি যা কিছু পাঠান, তার সবটাই **prompt**। উত্তর যথেষ্ট ভালো না হওয়া পর্যন্ত prompt লেখা ও উন্নত করাই **prompt engineering**। ভালো ফল পাওয়ার এটিই সবচেয়ে সস্তা উপায়, কারণ model নিজে বদলায় না।

## Objectives

- [ ] Prompt-এর চারটি অংশের নাম বলা, আর উদাহরণে সেগুলো চেনা
- [ ] Negative prompt কী তা ব্যাখ্যা করা
- [ ] Zero-shot, single-shot, few-shot ও chain-of-thought prompting আলাদা করা
- [ ] Prompt template কেন লাগে তা ব্যাখ্যা করা
- [ ] Best practice-গুলো বলা, আর প্রতিটি কীভাবে উত্তর ভালো করে তা জানা

## Core concepts

### Prompt-এর অংশ

ধরুন এমন এক সহকর্মীকে নোট লিখছেন যিনি নতুন, আর আপনাকে কিছু জিজ্ঞেস করতে পারবেন না। "Report-টা করো" যথেষ্ট নয়। ভালো নোটে থাকে কী করতে হবে, কেন, কোন উপকরণ দিয়ে, আর ফল দেখতে কেমন হবে।

| অংশ | যে প্রশ্নের উত্তর দেয় | উদাহরণ |
| --- | --- | --- |
| **Instruction** | Model কী করবে? | "Summarise the review." |
| **Context** | পরিস্থিতি সম্পর্কে তার কী জানা দরকার? | "The reader is a hotel manager." |
| **Input data** | কোন উপকরণ নিয়ে কাজ করবে? | Review-এর লেখা |
| **Output format** | উত্তর দেখতে কেমন হবে? | "One sentence, then the mood: good or bad." |

চারটি একসঙ্গে:

```
You help the manager of a small hotel.
Summarise the guest review between the tags in one sentence.
Then write the mood on a new line: good or bad.

<review>
The room was clean and quiet, but breakfast ended too early.
</review>
```

Tag-গুলো বিশেষ কোনো command নয়। Input data কোথায় শুরু ও শেষ, এগুলো তা দেখায়, তাই model সেটিকে আপনার instruction-এর সঙ্গে গুলিয়ে ফেলে না। সব prompt-এ সব অংশ লাগে না। সহজ প্রশ্নে শুধু instruction-ই যথেষ্ট হতে পারে।

### Negative prompt

**Negative prompt** বলে আপনি কী **চান না**। এটি সবচেয়ে পরিচিত image generation-এ, যেখানে কিছু model-এ এর জন্য আলাদা field আছে। জাহাজে একজন নারীর ছবি চেয়ে negative field-এ "waves, clouds" লিখলে model সেগুলো বাদ দেওয়ার চেষ্টা করে।

Text prompt-এ এটি instruction-এর অংশ হিসেবে লেখেন: "Don't mention prices." তার বদলে কী করবে সেটিও বললে সাধারণত ভালো কাজ হয়: "Don't mention prices. Refer the customer to the price list."

Negative prompt একটি অনুরোধ, তালা নয়। যে content কখনোই আসা চলবে না, তার জন্য guardrail-ও ব্যবহার করুন।

### কৌশল

**Shot** হলো prompt-এ দেওয়া একটি করা উদাহরণ: একটি input ও তার সঠিক output।

| কৌশল | Prompt-এ কী থাকে | কখন বাছবেন |
| --- | --- | --- |
| **Zero-shot** | শুধু কাজ, কোনো উদাহরণ নেই | কাজটি প্রচলিত ও স্পষ্ট |
| **Single-shot** (one-shot) | কাজ ও একটি উদাহরণ | Format দেখাতে একটি উদাহরণই যথেষ্ট |
| **Few-shot** | কাজ ও কয়েকটি উদাহরণ | Category, ভঙ্গি বা format আপনার নিজস্ব |
| **Chain-of-thought** | ধাপে ধাপে কাজ করার অনুরোধ | কাজে কয়েক ধাপ যুক্তি লাগে, যেমন হিসাব |

একটি few-shot prompt দেখতে এমন:

```
Sort each message into one group: Billing, Technical or Other.

Message: I was charged twice this month.
Group: Billing

Message: The app closes when I open a photo.
Group: Technical

Message: Do you have an office in Sylhet?
Group:
```

- সহজ classification-এর জন্য AWS তিন থেকে পাঁচটি উদাহরণ দিতে বলে। আপনার আসল ডেটার মতো, নানা রকম উদাহরণ বাছুন। সব উদাহরণ এক দলের হলে উত্তরও সেদিকে ঝুঁকতে পারে।
- Prompt-এ উদাহরণ দেওয়াকে **in-context learning**-ও বলে। Model train হয় না, আর উদাহরণগুলো প্রতিটি request-এ input token খরচ করে।
- **Chain-of-thought** হতে পারে শুধু এটুকু: "Think step by step." Model মাঝের ধাপগুলো লেখে। এতে ফল প্রায়ই ভালো হয়, আর কোথায় ভুল হলো তা দেখা যায়। এর দাম হলো বেশি output token ও বেশি অপেক্ষা, তাই সহজ কাজে এটি ব্যবহার করবেন না।
- কৌশলগুলো মেশানো যায়। Few-shot prompt-এর উদাহরণে যুক্তির ধাপগুলোও লেখা থাকতে পারে।

> কিছু নতুন model একটি setting দিয়ে নিজে থেকেই ধাপে ধাপে যুক্তি করতে পারে। একে প্রায়ই **reasoning** বলা হয়। ধারণা ও দাম একই: কঠিন প্রশ্নে ভালো উত্তর, তবে বেশি token ও সময়।

### Prompt template

**Prompt template** হলো ফাঁকা জায়গা রাখা একটি prompt। স্থির লেখা একই থাকে, আর আপনার application variable-গুলো পূরণ করে:

```
Summarise the {{document_type}} below for {{audience}}.
Use at most {{number}} sentences.

{{text}}
```

এটি ছাপানো form-এর মতো। Company-র সবাই পরীক্ষিত লেখাটিই ব্যবহার করে, ফল বেশি একরকম হয়, আর পরিবর্তন এক জায়গাতেই করতে হয়। Template কীভাবে জমা রাখবেন ও version করবেন তা দিন 19-এ আছে।

### প্রথম খসড়া থেকে ভালো prompt

```flow
স্পষ্ট instruction দিয়ে একটি **প্রথম prompt** লিখুন
একটি নয়, **কয়েকটি আসল উদাহরণে** পরীক্ষা করুন
ভুলগুলোর মধ্যে মিল খুঁজুন, আর **একটি জিনিস** বদলান
উদাহরণগুলোতে যথেষ্ট ভালো? | এখনো নয়: বদলে আবার পরীক্ষা করুন
এখনো ব্যবহার করেননি এমন **নতুন উদাহরণে** যাচাই করুন
```

শেষ ধাপটি গুরুত্বপূর্ণ। একটি prompt আপনার পরীক্ষার উদাহরণে কাকতালীয়ভাবে মিলে গিয়ে অন্যগুলোতে ব্যর্থ হতে পারে।

### Best practice

| Exam guide-এর practice | এর মানে | কীভাবে মান বাড়ায় |
| --- | --- | --- |
| **Experimentation** | কয়েকটি version চেষ্টা করে তুলনা করা | যা শুনতে ভালো তা নয়, যা কাজ করে তা-ই রাখেন |
| **Guardrails** | বিষয় ও content-এর সীমা ঠিক করা, prompt-এ এবং Amazon Bedrock Guardrails দিয়ে | ক্ষতিকর বা অপ্রাসঙ্গিক উত্তর কমে |
| **Discovery** | বানানোর আগে model কী পারে তা ঘেঁটে দেখা | কাজের ক্ষমতা ও দুর্বলতা আগেই জানা যায় |
| **Specificity and concision** | ঠিক কী চান তা অল্প কথায় বলা | Model-কে কম আন্দাজ করতে হয় |
| **Using multiple comments** | একটি অনুরোধকে কয়েকটি ছোট নোট বা instruction-এ ভাগ করা | Model-এর কোনো অংশ বাদ দেওয়ার সম্ভাবনা কমে |

এই lesson-এ ব্যবহার করা AWS page-গুলোতে "using multiple comments"-এর সংজ্ঞা নেই। Table-এর অর্থটি প্রচলিত ব্যাখ্যা।

আরও কিছু অভ্যাস কাজে লাগে:

- **বেরোনোর পথ দিন**: "If the answer isn't in the text, say that you don't know." এতে বানানো উত্তর কমে।
- লম্বা লেখা থাকলে **প্রশ্ন বা instruction শেষে** দিন, লেখার পরে।
- নির্দিষ্ট মানে লম্বা নয়। "Write something about our product" ছোট, কিন্তু অস্পষ্ট। "Write three sentences about our water bottle for cyclists" ছোট এবং নির্দিষ্ট।

Prompt engineering-এর সীমা আছে। Model-এর যে জ্ঞান নেই, prompt তা দিতে পারে না। তার জন্য RAG ব্যবহার করুন (দিন 16)। একটি model-এ ভালো কাজ করা prompt অন্য model-এ বদলাতে হতে পারে।

## Exam traps and keywords

| প্রশ্নে যা দেখবেন | যা ভাববেন |
| --- | --- |
| "Without any examples" | Zero-shot |
| "One example in the prompt" | Single-shot |
| "A few labelled examples in the prompt" | Few-shot |
| "Step by step", "show the reasoning", "multi-step problem" | Chain-of-thought |
| "Leave out", "exclude from the image" | Negative prompt |
| "Reuse the same prompt with different inputs" | Prompt template |
| "Improve answers without training, at the lowest cost" | Prompt engineering |
| "Answers have the wrong format" | Output format বলে দিন, বা উদাহরণ যোগ করুন |

- **ফাঁদ: few-shot prompting মানেই fine-tuning।** Prompt-এর উদাহরণ model বদলায় না।
- **ফাঁদ: লম্বা prompt মানেই ভালো prompt।** বাড়তি লেখায় token খরচ হয়, আর instruction চাপা পড়তে পারে।
- **ফাঁদ: chain-of-thought সবসময় ভালো।** সহজ কাজে এটি শুধু খরচ ও সময় বাড়ায়।
- **ফাঁদ: negative prompt দিলে কিছু বাদ থাকবেই।** এটি সম্ভাবনা কমায়। Guardrail আলাদা একটি যাচাই যোগ করে।
- **ফাঁদ: "zero-shot" মানে কোনো instruction নেই।** এর মানে কোনো উদাহরণ নেই।

## Hands-on lab

`aif-prompts` lab ব্যবহার করুন। **Prompt technique** নিয়ে Level 3, আর **negative prompt ও template** নিয়ে Level 4 করুন। Inference parameter-এর level দিন 15-এ করেছেন, আর prompt version ও hijacking-এর level আসবে দিন 19-এ।

- [ ] শুরু করার আগে এই কাজের জন্য একটি prompt লিখুন: customer-এর message তিনটি দলে ভাগ করা। Instruction, context, input data ও output format চিহ্নিত করুন।
- [ ] Level 3-এ zero-shot prompt-টি দুবার পাঠান। উত্তরের format দেখুন: প্রতিবার কি একই থাকে?
- [ ] একটি ও কয়েকটি উদাহরণের prompt-গুলো পাঠান। উদাহরণ কী বদলায় আর input token কত হয় দেখুন।
- [ ] Chain-of-thought prompt-টি পাঠান। সরাসরি উত্তরের output token-এর সঙ্গে তুলনা করুন।
- [ ] Level 4-এ negative prompt কী বদলায় দেখুন। তারপর একই template দুটি আলাদা input দিয়ে পূরণ করুন।
- [ ] Simulator ব্যবহার করলে উত্তরগুলো বানানো। তখন মান নয়, prompt ও token-এর সংখ্যা তুলনা করুন।
- [ ] কাগজে এই দুর্বল prompt-টি ভালো করুন: "Tell me about this feedback." তারপর নমুনা উত্তরের সঙ্গে মেলান।

| অংশ | নমুনা উত্তর |
| --- | --- |
| Context | "You help the support team of an online shop." |
| Instruction | "Find the main complaint in the feedback below." |
| Output format | "Answer in one sentence of at most 20 words. If there is no complaint, write: none." |
| Input data | Feedback-টি, tag-এর ভেতরে |

- [ ] Lab-এর শেষের clean-up করুন।

## Flashcards

- Prompt-এর চারটি অংশ কী কী? :: Instruction, context, input data ও output format।
- Shot কী? :: Prompt-এ দেওয়া একটি করা উদাহরণ: একটি input ও তার সঠিক output।
- Zero-shot prompting কী? :: কোনো উদাহরণ ছাড়া কাজটি দেওয়া।
- Few-shot prompting কখন সবচেয়ে কাজে লাগে? :: যখন category, ভঙ্গি বা format আপনার নিজস্ব।
- Chain-of-thought prompting কী? :: উত্তর দেওয়ার আগে model-কে ধাপে ধাপে কাজ করতে বলা।
- Chain-of-thought-এর দাম কী? :: বেশি output token ও বেশি অপেক্ষা।
- Negative prompt কী? :: উত্তরে বা image-এ কী থাকবে না, তার বর্ণনা।
- Prompt template কী? :: Variable-সহ একটি পরীক্ষিত prompt, যেগুলো application পূরণ করে।
- Few-shot prompting কি model বদলায়? :: না। উদাহরণগুলো শুধু সেই request-এ কাজ করে।
- Prompt কীভাবে বানানো উত্তর কমাতে পারে? :: Model-কে "জানি না" বলার সুযোগ দিয়ে।
- Prompt-এ লম্বা লেখা থাকলে প্রশ্ন কোথায় দেবেন? :: শেষে, লেখার পরে।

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

একটি company message-গুলো নিজস্ব category-তে ভাগ করে, যেমন "Blue desk" ও "Green desk"। Foundation model প্রায়ই ভুল বাছে, কারণ নামগুলো তার কাছে অর্থহীন। Company সঠিক category-সহ চারটি নমুনা message prompt-এ যোগ করে।

এটি কোন কৌশল?

- A. Few-shot prompting
- B. Zero-shot prompting
- C. Fine-tuning
- D. Negative prompting

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Prompt-এর ভেতরে কয়েকটি করা উদাহরণ থাকাই few-shot prompting-এর চিহ্ন। Zero-shot prompting-এ কোনো উদাহরণ থাকে না। Fine-tuning-ও উদাহরণ ব্যবহার করে, তবে একটি training job-এ, যা model বদলায়। Negative prompt বলে কী বাদ দিতে হবে।

</details>

## Question 2

**Domain:** Applications of Foundation Models
**Topic:** Chain-of-thought

একটি foundation model discount, delivery খরচ ও tax-সহ order-এর মোট দাম হিসাব করে। এটি প্রায়ই শুধু একটি ভুল চূড়ান্ত সংখ্যা দেয়। Team কোনো model train না করে যুক্তি ভালো করতে চায়, আর কোথায় ভুল হয় তা দেখতে চায়।

Team-এর কোন কৌশল ব্যবহার করা উচিত?

- A. তৈরি মোট দাম দেখানো single-shot prompting
- B. একটি negative prompt
- C. Chain-of-thought prompting
- D. আরও ছোট output limit

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** কয়েক ধাপের সমস্যায় মাঝের ধাপগুলো লিখতে বললে সাহায্য হয়, আর কোন ধাপে ভুল হলো তা দেখা যায়। শুধু তৈরি মোট দামের একটি উদাহরণ format দেখায়, ফলে পৌঁছানোর পথ দেখায় না। Negative prompt বলে কী এড়াতে হবে। ছোট output limit-এ ধাপ লেখার জায়গা কমে।

</details>

## Question 3

**Domain:** Applications of Foundation Models
**Topic:** Negative prompts

একজন designer একটি image generation model দিয়ে ফাঁকা সমুদ্রসৈকতের ছবি বানান। ছবিতে বারবার মানুষ চলে আসে। Model-টিতে কী এড়াতে হবে তা লেখার আলাদা field আছে।

Designer-এর কী করা উচিত?

- A. Prompt-এ মানুষের আরও ছবি যোগ করা
- B. Negative prompt-এ "people" লেখা
- C. Model-কে ধাপে ধাপে ভাবতে বলা
- D. Prompt-টিকে template বানানো

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** ছবিতে কী থাকবে না, negative prompt তা বলে। মানুষের ছবি দিলে model উল্টো দিকে যেত। ধাপে ধাপে যুক্তি কয়েক ধাপের সমস্যায় সাহায্য করে, অবাঞ্ছিত বস্তুতে নয়। Template prompt-কে বারবার ব্যবহারের উপযোগী করে, কিন্তু ছবিতে কী আসবে তা বদলায় না।

</details>

## Question 4

**Domain:** Applications of Foundation Models
**Topic:** Prompt templates

বারোজন কর্মী চুক্তির সারাংশ করতে যে যার মতো prompt লেখেন। সারাংশগুলোর দৈর্ঘ্য ও গঠন আলাদা হয়। Company একরকম ফল চায়, আর শুধু চুক্তির লেখা ও পাঠক বদলানো উচিত।

Company-র কী চালু করা উচিত?

- A. বেশি temperature
- B. একটি vector store
- C. শূন্য থেকে train করা একটি model
- D. সবার জন্য একটি prompt template

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Template পরীক্ষিত instruction ও format স্থির রাখে, আর চুক্তি ও পাঠকের জন্য variable রাখে। বেশি temperature উত্তরে বৈচিত্র্য আনে। Vector store প্রাসঙ্গিক অংশ খুঁজতে সাহায্য করে, instruction এক করতে নয়। এই প্রয়োজনে শূন্য থেকে model train করা অতিরিক্ত ব্যয়বহুল।

</details>

## Question 5

**Domain:** Applications of Foundation Models
**Topic:** Best practices

একটি team এই prompt ব্যবহার করে: "Write something about our new bicycle." উত্তরগুলো অস্পষ্ট, আর প্রতিবার দৈর্ঘ্য আলাদা।

কোন দুটি পরিবর্তন prompt engineering-এর best practice মেনে চলে? (Select TWO.)

- A. পাঠক, মূল বিষয় ও বাক্যের সংখ্যা বলে দেওয়া
- B. একই বাক্য পাঁচবার লেখা
- C. Model-কে বেশি স্বাধীনতা দিতে "bicycle" শব্দটি বাদ দেওয়া
- D. Maximum output length বাড়ানো
- E. Prompt-এর কয়েকটি version পরীক্ষা করে উত্তর তুলনা করা

<details>
<summary>Answer</summary>

**Answer:** A, E

**Explanation:** নির্দিষ্ট instruction থাকলে model-কে কম আন্দাজ করতে হয়, আর version তুলনা করলে বোঝা যায় আসলে কী কাজ করে। অস্পষ্ট বাক্য বারবার লিখলে token বাড়ে, তথ্য বাড়ে না। বিষয়টি বাদ দিলে prompt আরও অস্পষ্ট হয়। বড় output limit লম্বা উত্তরের সুযোগ দেয়, কিন্তু উত্তরকে স্পষ্ট বা একরকম করে না।

</details>
