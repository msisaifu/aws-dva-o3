# Day 11: Strengths, limits, model choice and business value

**Domain:** Fundamentals of GenAI (24%)

Generative AI can draft, summarise and chat about almost anything. It can also be wrong with complete confidence. Today you learn to name its strengths and limits, choose a type of model for a need, and say in business terms whether it was worth the money.

## Objectives

- [ ] Name four advantages and four disadvantages of generative AI
- [ ] Tell a hallucination, an inaccuracy and nondeterminism apart
- [ ] List the factors for choosing a model, and separate the must-haves from the preferences
- [ ] Match a business goal to the metric that measures it
- [ ] Calculate a simple return on investment

## Core concepts

### What generative AI does well

| Advantage | Meaning | Everyday example |
| --- | --- | --- |
| **Adaptability** | One model handles many tasks and subjects without new training | The same model writes a product description in the morning and sorts complaints in the afternoon |
| **Responsiveness** | It answers in moments, at any hour | A customer gets a first reply at 2 am |
| **Conversational ability** | It understands everyday language and follow-up questions | "And what about the blue one?" |
| **Content generation** | It creates new text, images, audio, video or code | A first draft of a newsletter |

Traditional machine learning usually needs a separate model for each task. A foundation model starts out general, and you steer it with a prompt.

### What it does badly

| Disadvantage | Meaning | What helps |
| --- | --- | --- |
| **Hallucination** | A false or invented answer that sounds sure, such as a law that doesn't exist | Ground the answer in your own documents, ask for sources, and let a person check |
| **Limited interpretability** | Nobody can fully explain why the model gave this answer | A simpler, explainable model where the law needs reasons |
| **Inaccuracy** | The answer is wrong, incomplete or out of date | Test on your own examples, and give the model current data |
| **Nondeterminism** | The same prompt can give different answers | A lower temperature reduces variation. For an exact result every time, use a rule or ordinary code. |

A hallucination is one kind of inaccuracy: the model makes something up. A model can also be inaccurate because its training data is old. Neither is the same as **nondeterminism**. Two different answers can both be correct.

> A confident tone says nothing about whether the answer is true. The model predicts likely words. It doesn't look facts up unless you connect it to a source.

Day 15 covers temperature, Day 16 covers grounding with RAG, and Day 25 covers explainable models.

### Choosing a model

Start with what you can't give up. Then compare the rest.

```flow
Describe the task, the users and the data
**Must-haves**: input and output type, language, compliance, Region
Remove every model that fails a must-have
**Compare** quality, latency and cost on your own examples
Choose the simplest model that is good enough
Check again when models, prices or needs change
```

| Factor | Ask |
| --- | --- |
| **Model type** | Text, image, speech, embeddings or multi-modal? |
| **Performance requirements** | How good must the answers be on *our* examples? |
| **Capabilities** | Does it know our language, use tools, or reason through several steps? |
| **Constraints** | How much text fits in one request? What can our team operate? |
| **Compliance** | Where may data be processed? Does the licence allow our use? |
| **Cost** | What does each request cost, multiplied by all requests? |
| **Latency** | How long may a user wait? |
| **Model complexity** | Do we need a large model, or will a small one do? |

Larger models are often more capable, but they usually cost more and answer more slowly. A small model that sorts messages correctly is the better choice for sorting messages. A public ranking can help you make a short list. It doesn't show how a model does on your task.

### Measuring business value

A model can score well in a test and still bring the business nothing. Choose the metric from the goal:

| Metric | It answers | Example |
| --- | --- | --- |
| **Return on investment (ROI)** | Did we get back more than we spent? | (benefit − cost) ÷ cost |
| **Efficiency** | Is the same work done with less time or money? | Minutes for each support case |
| **Conversion rate** | How many visitors do what we want? | 30 buyers from 1,000 visitors = 3% |
| **Average revenue per user (ARPU)** | How much does each user bring in over a period? | AU$50,000 ÷ 2,000 users = AU$25 |
| **Customer lifetime value (CLV)** | How much is a customer worth over the whole relationship? | Customers stay for three years instead of two |
| **Accuracy** | How often is the output correct? | 94 of 100 checked answers are right |
| **Cross-domain performance** | Does it work well across different subjects or departments? | Good for sales questions, and for HR and legal too |

**A worked example.** An assistant costs AU$20,000 a year in total. It saves work worth AU$50,000. The ROI is (50,000 − 20,000) ÷ 20,000 = 1.5, or **150%**.

Measure before you launch, or you will have nothing to compare with. A test with two groups, one with the assistant and one without, shows whether the assistant caused the change.

## Exam traps and keywords

| If you see | Think |
| --- | --- |
| "Invents a source", "confident but false" | Hallucination |
| "Different answers to the same prompt" | Nondeterminism |
| "Can't explain how the model decided" | Limited interpretability |
| "One model for many tasks" | Adaptability |
| "More visitors complete a purchase" | Conversion rate |
| "Revenue for each user this month" | Average revenue per user |
| "Value over the whole relationship" | Customer lifetime value |
| "Data must stay in a certain country" | Compliance: remove unsuitable models first |

- **Trap: the largest model is the best choice.** The best choice is the simplest one that meets the need.
- **Trap: low temperature stops hallucinations.** It makes answers more consistent. A consistent answer can be consistently wrong.
- **Trap: a technical metric proves business value.** Accuracy measures the output. ROI and conversion rate measure the result for the business.
- **Trap: weigh compliance against price.** A legal requirement is a must-have. A cheap model that breaks it is out.

## Hands-on lab

This is a paper exercise of about 30 minutes. The scores are invented, to practise the method.

**The case.** A telephone company wants a two-sentence summary of each support chat. There are 50,000 chats a day, in English and Bangla. The agent sees the summary within about two seconds. The data must stay in one approved geography. The team has no machine learning engineers.

- [ ] Write down the must-haves. Any model that fails one is out.
- [ ] Give each of these model types 1 to 5 points for each factor, where 5 is best for you: a large reasoning model, a small text model, and an open-weight model that you fine-tune and host yourself.
- [ ] Multiply each score by the weight, and add up the rows.
- [ ] Write one sentence that gives your choice and the reason.
- [ ] Choose one business metric for the project, and say how you would measure it before and after launch.
- [ ] Compare your table with the model answer.

**Model answer.** The must-haves are text input and output, English and Bangla, and processing in the approved geography. Suppose that all three types pass.

| Factor (weight) | Large reasoning model | Small text model | Self-hosted, fine-tuned model |
| --- | ---: | ---: | ---: |
| Quality of summaries (×3) | 5 | 4 | 4 |
| Latency (×2) | 2 | 5 | 4 |
| Cost at 50,000 a day (×2) | 1 | 5 | 3 |
| Little work for the team (×1) | 5 | 5 | 1 |
| **Total** | **26** | **37** | **27** |

**Choice:** the small text model. Summaries of short chats are a simple task, and speed and cost matter at this volume. Before launch, test it on a few hundred real chats in both languages, because an average can hide weak Bangla results. A suitable metric is **efficiency**: the average handling time of a case, before and after.

Did you give other scores? That is fine if you can defend them. Notice what would change the choice. For complex legal analysis at 50 documents a day, quality would weigh more and cost less, and the large model could win.

## Flashcards

- What is a hallucination? :: A false or invented answer that the model presents as fact.
- What is nondeterminism? :: The same prompt can give different answers.
- What is limited interpretability? :: You can't fully explain why the model gave an answer.
- Which advantage describes one model doing many tasks? :: Adaptability.
- Does a low temperature stop hallucinations? :: No. It makes answers more consistent, not more true.
- What do you check first when you choose a model? :: The must-haves, such as modality, language, compliance and Region.
- Which model size should you prefer? :: The smallest or simplest one that is good enough for the task.
- How do you calculate ROI? :: (Benefit − cost) ÷ cost.
- What is the conversion rate? :: The share of visitors who take the action you want, such as buying.
- What is average revenue per user? :: Revenue in a period divided by the number of users.
- What is customer lifetime value? :: What a customer is worth over the whole relationship.
- What is cross-domain performance? :: How well a solution works across different subjects or departments.

## Sources

- [Exam guide: Fundamentals of GenAI](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/ai-practitioner-01-domain2.html)
- [What is generative AI?](https://aws.amazon.com/what-is/generative-ai/)
- [What are AI hallucinations?](https://aws.amazon.com/what-is/ai-hallucinations/)
- [Choosing a generative AI service](https://docs.aws.amazon.com/decision-guides/latest/generative-ai-on-aws-how-to-choose/guide.html)
- [Generative AI Lens](https://docs.aws.amazon.com/wellarchitected/latest/generative-ai-lens/generative-ai-lens.html)

## Question 1

**Domain:** Fundamentals of GenAI
**Topic:** Limits of GenAI

A lawyer asks a generative AI assistant for court cases that support an argument. The assistant lists three cases with names, dates and judges. The lawyer finds that one of the cases never existed.

Which limitation of generative AI does this describe?

- A. Nondeterminism
- B. Hallucination
- C. Limited interpretability
- D. High latency

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The model invented a case and presented it as a fact, which is a hallucination. Nondeterminism means that answers vary between requests. Limited interpretability means that nobody can explain how the answer came about. Latency is about waiting time, not about truth.

</details>

## Question 2

**Domain:** Fundamentals of GenAI
**Topic:** Business metrics

An online shop adds a generative AI assistant that helps visitors to find a product. The shop wants to know whether a larger share of its visitors now completes a purchase.

Which metric should the shop compare before and after the launch?

- A. Customer lifetime value
- B. Average revenue per user
- C. Cross-domain performance
- D. Conversion rate

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** The conversion rate is the share of visitors who complete the wanted action, here a purchase. Lifetime value looks at the whole relationship with a customer. Average revenue per user can rise because a few people spend more, even if fewer people buy. Cross-domain performance describes how well a solution works across subjects.

</details>

## Question 3

**Domain:** Fundamentals of GenAI
**Topic:** Model selection

A company must sort 2 million short customer messages a day into five categories. In a test on the company's own messages, a small text model and a large reasoning model both reached the required accuracy. The company wants low cost and fast answers.

Which model should the company choose?

- A. The small text model, because it meets the need at lower cost and latency
- B. The large reasoning model, because larger models are always more accurate
- C. The large reasoning model, because sorting messages needs several reasoning steps
- D. An image generation model, because it was built for large volumes of content

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Both models are good enough, so cost and speed decide, and small models usually win there. Size doesn't guarantee better results on every task, and the test showed no useful difference. Sorting short messages is a simple task. An image generation model produces pictures, not categories for text.

</details>

## Question 4

**Domain:** Fundamentals of GenAI
**Topic:** Cross-domain performance

A bank's generative AI assistant answers questions from the finance team very well. The bank now wants to offer the same assistant to the legal and HR teams. First, it wants to know whether the answers are equally good for their subjects.

Which metric should the bank look at?

- A. Conversion rate
- B. Customer lifetime value
- C. Cross-domain performance
- D. Average revenue per user

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Cross-domain performance shows how well a solution works across different subjects or departments. Conversion rate is the share of visitors who take a wanted action, such as buying. Customer lifetime value is what a customer is worth over the whole relationship. Average revenue per user divides the revenue of a period by the number of users.

</details>

## Question 5

**Domain:** Fundamentals of GenAI
**Topic:** Advantages of GenAI

A company replaces several single-purpose language tools with one foundation model. The marketing team uses it to draft new campaign texts. The HR team uses the same model, without extra training, to summarise policies.

Which TWO advantages of generative AI does this show? (Select TWO.)

- A. Adaptability
- B. Interpretability
- C. Determinism
- D. Content generation
- E. Guaranteed accuracy

<details>
<summary>Answer</summary>

**Answer:** A, D

**Explanation:** One model serves different tasks without new training, which is adaptability, and it creates new campaign texts, which is content generation. Interpretability and determinism are weak points of generative AI, not advantages. No generative model guarantees accurate answers.

</details>
