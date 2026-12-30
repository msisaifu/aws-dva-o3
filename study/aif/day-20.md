# Day 20: Training and fine-tuning foundation models

**Domain:** Applications of Foundation Models (28%)

You won't train a model in this exam. You must know what each kind of training does, what data it needs, and what makes that data good or bad. Day 17 compares the cost of these methods with RAG and prompting.

## Objectives

- [ ] Put pre-training, fine-tuning, continuous pre-training and distillation in their place
- [ ] Match labelled and unlabelled data with a training method
- [ ] Explain instruction tuning, domain adaptation and transfer learning
- [ ] Name the qualities of a good training data set
- [ ] Describe RLHF in four steps

## Core concepts

### Four ways to train

Think of a new doctor. School gives broad knowledge. Medical journals add new knowledge of one field. Practice with an experienced colleague teaches how to do a certain task.

| Method | What happens | Data | Result |
| --- | --- | --- | --- |
| **Pre-training** | A model learns language and general patterns from zero | A huge amount of **unlabelled** data | A new foundation model |
| **Continuous pre-training** | An existing model goes on learning from raw text | A large amount of **unlabelled** text from one field | The model knows the field and its words better |
| **Fine-tuning** | An existing model learns how to do a task | A small set of **labelled** examples: prompt and ideal answer | The model does this task better |
| **Distillation** | A small model learns from the answers of a large one | **Prompts**; the large model writes the answers | A smaller, faster and cheaper model for this use case |

- Pre-training is the most expensive by far. Few companies do it. Most start from a model that somebody else has pre-trained.
- In distillation, the large model is the **teacher** and the small one is the **student**. The student becomes good at your use case, not at everything.
- All four change the model's **weights**, the numbers inside it that hold what it has learned. Prompting and RAG don't.

**Continuous** pre-training is also called **continued** pre-training. "Continuous" means "carried on". The model doesn't learn by itself from every chat.

### How a model gets its skills

```flow
**Pre-training:** broad knowledge from unlabelled data
Optional: **continuous pre-training** with text from your field
**Fine-tuning** with labelled examples of your task
Optional: feedback from people (**RLHF**), so that answers match what people prefer
**Evaluation** before anyone uses it
```

### Methods for fine-tuning

The exam guide lists these terms together, and they overlap. **Transfer learning** is the general idea. The others are ways to use it.

| Term | Meaning | Example |
| --- | --- | --- |
| **Transfer learning** | Use what a model learned for one task as the start for a related task | A model that recognises dogs learns to recognise cats from a small set of pictures |
| **Instruction tuning** | Train with labelled pairs of an instruction and a good response | "Summarise this claim in two sentences" with an ideal summary |
| **Domain adaptation** | Adapt the model to the language of one field | A legal model learns contract terms |
| **Continuous pre-training** | Go on with pre-training on new, unlabelled text | A model reads thousands of technical manuals |

A quick test: does the model need to **follow a task** better? Think instruction tuning. Does it need to **understand a field's language** better? Think domain adaptation or continuous pre-training. After continuous pre-training, a model usually still needs instruction tuning to do useful tasks.

### What AWS offers

- **Amazon Bedrock** customises models without servers to manage. Its current methods are **supervised fine-tuning** (labelled pairs), **reinforcement fine-tuning** (a reward function scores the answers, so no labelled pairs are needed) and **distillation**.
- **Amazon SageMaker AI** gives more choice of models, methods and infrastructure. AWS documents continued pre-training for Amazon Nova models on SageMaker HyperPod.

Older courses list continued pre-training as a feature of Bedrock. The current list of customisation methods in the Bedrock user guide doesn't include it. The exam guide still names the **method**, so learn what it is.

### Preparing the data

A model copies its examples, good and bad. More data doesn't repair wrong data.

| Quality | Question to ask | If you ignore it |
| --- | --- | --- |
| **Curation** | Did we choose relevant examples, and remove errors and duplicates? | The model learns mistakes |
| **Governance** | May we use this data? Who approved it, where is it from, and is personal data removed? | Privacy, copyright and compliance problems |
| **Size** | Are there enough examples for this method? | The model learns too little, or memorises the few examples |
| **Labelling** | Is each answer correct, and do all labellers follow the same rules? | The model gives inconsistent answers |
| **Representativeness** | Does the data look like real use, with all groups, languages and rare cases? | The model works badly for those who are missing |

Keep some examples out of training, and use them only to test the model. Otherwise you measure its memory, not its skill.

### Reinforcement learning from human feedback (RLHF)

Some qualities are hard to write as one correct answer, such as "helpful", "polite" or "safe". But people can easily say which of two answers is better. **RLHF** uses these choices.

```flow
People write prompts and good answers, and the model is **fine-tuned** with them
The model writes several answers to a prompt, and **people rank them**
The rankings train a **reward model**, which predicts what people would prefer
The language model is trained to earn **higher rewards**
```

RLHF makes a model more helpful, honest and harmless. It costs time, because people must judge many answers. The people should be diverse too, because the model learns **their** preferences.

**Amazon SageMaker Ground Truth** lets people label data and rank answers. AWS has closed it to new customers. Existing customers can still use it.

## Exam traps and keywords

| If you see | Think |
| --- | --- |
| "Unlabelled data", "from scratch" | Pre-training |
| "Unlabelled documents from our industry", "keep teaching the model" | Continuous pre-training |
| "Labelled prompt and response pairs" | Fine-tuning, instruction tuning |
| "Smaller, cheaper model with similar quality for one use case" | Distillation |
| "Knowledge from one task helps with a related task" | Transfer learning |
| "Human preferences", "rank the answers", "reward model" | RLHF |
| "Works badly for one group of users" | Data that isn't representative |

- **Trap: fine-tuning needs as much data as pre-training.** It needs far less, but the examples must be labelled.
- **Trap: fine-tune to give the model today's prices.** Facts that change often belong in RAG.
- **Trap: distillation compresses the large model.** It trains a second, smaller model with the answers of the first.
- **Trap: a bigger data set is always better.** Correct, varied and permitted examples come first.

## Hands-on lab

This is a paper exercise. The task: a model reads a customer's message to a parcel company and returns a category (`late`, `damaged`, `address` or `other`) and one polite sentence.

- [ ] Write six training examples. Each has a message and an ideal answer in the same format.
- [ ] Check them: is every category there? Are there short messages, spelling mistakes and different kinds of customers?
- [ ] Mark anything that makes the set unfair or unusable.
- [ ] Decide who may approve the data, and how you remove personal data.
- [ ] Compare with the model answer.

**Model answer: six examples**

| Message | Ideal answer |
| --- | --- |
| "My parcel should have come on Monday." | `late`: I'm sorry about the delay, and I'll check where your parcel is. |
| "box broken, cup in pieces" | `damaged`: I'm sorry that your item arrived broken. Please send us a photo. |
| "I moved. Can you send it to my new home?" | `address`: Of course. Please tell us the new address before delivery. |
| "Do you deliver on public holidays?" | `other`: Thank you for asking. I'll check the holiday times for you. |
| "3rd time late!!! I want my money back" | `late`: I'm sorry that this happened again. I'll pass your refund request to our team. |
| "Hello, the parcel is wet and the book inside is ruined." | `damaged`: I'm sorry about your book. Please send us a photo of it. |

**Model answer: problems to look for**

| Problem | Why it matters | Repair |
| --- | --- | --- |
| Real names, phone numbers or addresses | Privacy; the model may repeat them | Remove or replace them |
| All messages in perfect English | Works badly for other customers | Add real styles, with permission |
| 90% of the examples are `late` | The model chooses `late` too often | Balance the categories |
| Two people label the same message differently | The model can't learn a rule | Write labelling rules, and review samples |
| Messages copied from a competitor's website | You may not have the right to use them | Use your own approved data |

Six examples show the format. They aren't enough to fine-tune a model. For Amazon Nova 2 models, AWS recommends 2,000 to 10,000 samples and says that quality comes before quantity.

## Flashcards

- What data does pre-training use? :: A huge amount of unlabelled data.
- What data does fine-tuning use? :: A smaller set of labelled examples, such as prompt and response pairs.
- What does continuous pre-training do? :: It trains an existing model further with unlabelled text, often from one field.
- What is distillation? :: A small student model learns from the answers of a large teacher model.
- What is transfer learning? :: Using knowledge from one task as the start for a related task.
- What is instruction tuning? :: Fine-tuning with pairs of an instruction and a good response.
- What is domain adaptation? :: Adapting a model to the language and knowledge of one field.
- What does representative data mean? :: It looks like real use, including all groups and rare cases.
- What does a reward model do in RLHF? :: It predicts how much people would like an answer.
- Which three customisation methods does Amazon Bedrock list? :: Supervised fine-tuning, reinforcement fine-tuning and distillation.
- Do prompting and RAG change a model's weights? :: No. Training and fine-tuning do.

## Sources

- [Exam guide: Domain 3](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/ai-practitioner-01-domain3.html)
- [Bedrock model customization](https://docs.aws.amazon.com/bedrock/latest/userguide/custom-models.html)
- [Bedrock model distillation](https://docs.aws.amazon.com/bedrock/latest/userguide/model-distillation.html)
- [Bedrock reinforcement fine-tuning](https://docs.aws.amazon.com/bedrock/latest/userguide/reinforcement-fine-tuning.html)
- [Prepare data to fine-tune Amazon Nova 2](https://docs.aws.amazon.com/bedrock/latest/userguide/nova-2-sft-data-prep.html)
- [Continued pre-training for Amazon Nova](https://docs.aws.amazon.com/nova/latest/nova2-userguide/nova-cpt.html)
- [SageMaker AI model customization](https://docs.aws.amazon.com/sagemaker/latest/dg/customizing-models.html)
- [Instruction-based fine-tuning](https://docs.aws.amazon.com/sagemaker/latest/dg/jumpstart-foundation-models-fine-tuning-instruction-based.html)
- [Domain adaptation fine-tuning](https://docs.aws.amazon.com/sagemaker/latest/dg/jumpstart-foundation-models-fine-tuning-domain-adaptation.html)
- [What is transfer learning?](https://aws.amazon.com/what-is/transfer-learning/)
- [What is RLHF?](https://aws.amazon.com/what-is/reinforcement-learning-from-human-feedback/)
- [SageMaker Ground Truth](https://docs.aws.amazon.com/sagemaker/latest/dg/sms.html)

## Question 1

**Domain:** Applications of Foundation Models
**Topic:** Training methods

An energy company has a very large collection of unlabelled technical reports. It wants an existing foundation model to understand the industry's language better. Nobody has written example questions and answers.

Which method fits this data?

- A. Instruction tuning
- B. Continuous pre-training
- C. Few-shot prompting
- D. Pre-training from scratch

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Continuous pre-training extends an existing model with unlabelled text from a field. Instruction tuning needs labelled pairs, which don't exist here. Few-shot prompting puts a few examples in a prompt and can't teach a model from a large collection. Training from scratch would create a new model at far higher cost, although an existing one is wanted.

</details>

## Question 2

**Domain:** Applications of Foundation Models
**Topic:** Transfer learning

A team has a model that recognises trucks in photos. It now needs a model that recognises buses, and it has only 400 labelled photos of buses. The team takes the truck model as the starting point and trains it further with the new photos.

Which idea does the team use?

- A. Reinforcement learning from human feedback
- B. Pre-training from zero
- C. Transfer learning
- D. Model distillation

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Transfer learning uses what a model learned for one task as the start for a related task, so fewer new examples are needed. Reinforcement learning from human feedback uses people's rankings of answers. Pre-training from zero would ignore the existing model and need far more data. Distillation trains a smaller model with the answers of a larger one.

</details>

## Question 3

**Domain:** Applications of Foundation Models
**Topic:** Data preparation

A bank fine-tunes a model with 5,000 chats. All of them come from customers in one city who are 25 to 35 years old. After launch, older customers get poor answers.

Which quality of the training data was missing?

- A. Encryption
- B. Versioning
- C. Compression
- D. Representativeness

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** The data didn't represent all the customers who use the model. Encryption protects data, but doesn't change what is in it. Versioning records changes to the data. Compression saves storage space. None of these adds the missing groups.

</details>

## Question 4

**Domain:** Applications of Foundation Models
**Topic:** RLHF

A company wants its assistant to give answers that people find helpful and polite. Employees compare several answers to the same prompt and rank them. The rankings are used to train the model.

Which technique is this?

- A. Reinforcement learning from human feedback
- B. Unsupervised clustering
- C. Domain adaptation
- D. Prompt caching

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** RLHF turns people's preferences into rewards that guide the model. Clustering groups similar data without any feedback. Domain adaptation teaches the language of a field. Prompt caching reuses parts of a prompt to save time and cost, and trains nothing.

</details>

## Question 5

**Domain:** Applications of Foundation Models
**Topic:** Fine-tuning data

A company wants to fine-tune a model to write product descriptions in a fixed format. It has collected examples from several teams.

Which TWO steps improve the training data? (Select TWO.)

- A. Remove wrong and duplicate examples
- B. Add as many examples as possible without checking them
- C. Delete the ideal answers so that the data is unlabelled
- D. Use the same examples for training and for the final test
- E. Give all labellers the same written rules

<details>
<summary>Answer</summary>

**Answer:** A, E

**Explanation:** Curation removes mistakes that the model would copy, and shared rules make the labels consistent. Unchecked examples can add errors. Fine-tuning for a task needs the ideal answers. Testing with the training examples shows what the model remembers, not how it handles new products.

</details>
