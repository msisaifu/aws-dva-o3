# Generative AI: strengths, limits and value

**Sources:** aif/day-11.md

## A very polite mistake

- It **writes well**
- It can be **wrong with confidence**
- So ask: is it **worth it**?

### Narration

Picture a small travel company with a new chat assistant. A customer asks about refunds. The assistant answers in seconds, in perfect English, and describes a refund rule that doesn't exist.
+ That's generative AI in one story. The writing was excellent.
+ The content was invented, and nothing in the tone gave it away.
+ Does that mean the company should switch it off? Not necessarily. It should know what the tool is good at, where it needs help, and how to tell whether it pays for itself.

## What it does well

| Strength | At the travel company |
| --- | --- |
| **Adaptability** | One model, many tasks |
| **Responsiveness** | A first reply at 2 am |
| **Conversation** | "And what about the cheaper one?" |
| **Content generation** | A first draft of a newsletter |

### Narration

So why did they want it in the first place?
+ In the morning, the model writes a tour description. In the afternoon, it sorts complaints. Nobody trained it again in between. Older machine learning usually needs a separate model for each task.
+ It answers in moments, even when the office is dark.
+ It follows a conversation. A customer can say "and the cheaper one?", and the model understands that they still mean the tour.
+ And it creates something new: text, images, audio, video or code.
The word that people forget is adaptability. In a question, look for one model that does several different jobs.

## Where it needs help

| Weak point | What helps |
| --- | --- |
| **Hallucination** | Your own documents, and a person who checks |
| **Inaccuracy** | Current data, and tests on your examples |
| **Nondeterminism** | Lower temperature, or ordinary code |
| **Limited interpretability** | A simpler model that can be explained |

### Narration

Each weak point has its own name, and its own remedy.
+ A hallucination is an invented answer that sounds sure. The refund rule was one. Give the model your real documents, and let a person check what matters.
+ Inaccuracy is wider. The answer may be incomplete, or simply out of date.
+ Nondeterminism means that the same prompt can give different answers. A setting called temperature can reduce that. But if you need exactly the same result every time, use ordinary code.
+ And limited interpretability means that nobody can fully explain why the model said what it said. If the law asks for reasons, that's a serious problem.

## False, or just different?

- **Different** wording, both correct: **nondeterminism**
- **Invented** and presented as fact: **hallucination**
- Low temperature: more **consistent**, not more **true**

### Narration

Two of those names get mixed up all the time, so let's separate them.
+ Ask the assistant twice about breakfast at a hotel. Once it says "from seven o'clock". Then it says "breakfast starts at seven". Different words, both true. That's nondeterminism, and it's often harmless.
+ Now it says that breakfast includes a free boat trip. There's no boat. That's a hallucination.
+ Will a lower temperature remove the boat? No. The answers will vary less, but the model may now mention the boat every single time.

## Question 1

**Domain:** Fundamentals of GenAI
**Topic:** Limits of GenAI

A museum's assistant is set to a low temperature. Every visitor who asks about the founder gets the same answer, with a birth year that the assistant made up.

Which limitation does this show?

- A. Nondeterminism
- B. Limited interpretability
- C. Slow responsiveness
- D. Hallucination

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** The model invented a fact and presented it as true. The answer is always the same, so nondeterminism isn't the problem: a consistent answer can be consistently wrong. Limited interpretability means that nobody can explain how an answer came about. Nothing in the story is about waiting time.

</details>

## Choosing a model

```flow
Describe the **task**, the users and the data
Remove every model that fails a **must-have**
**Compare** quality, speed and cost on your own examples
Choose the **simplest** one that is good enough
```

### Narration

Suppose the company goes ahead. Which model should it take? The order of the steps matters more than any ranking.
+ Start with the job, not with the model.
+ Next come the must-haves. Which languages? Text only, or photos too? Where may the data be processed? A model that fails one of these is out, however cheap it is. You can't trade a legal rule for a discount.
+ Only then compare the rest, with your own examples. A public ranking can help you make a short list. It doesn't know your customers.
+ And stop at the simplest model that does the job well.

## Big model or small model?

| 50,000 chat summaries a day | Large | Small |
| --- | --- | --- |
| **Quality** | Best | Good |
| **Speed** | Slow | **Fast** |
| **Cost** | High | **Low** |

### Narration

Here's a case where this pays off. A telephone company wants a short summary of every support chat. That's fifty thousand chats a day, and the staff can wait about two seconds.
+ The large model writes slightly better summaries.
+ But it takes longer, and people are waiting.
+ And every small difference in price is multiplied by fifty thousand, every day.
Summarising a short chat is simple work, so the small model wins. Change the case to fifty difficult legal documents a day, and the large model could win. The need decides, not the size.

## Question 2

**Domain:** Fundamentals of GenAI
**Topic:** Model selection

A hospital compares three models for writing appointment letters. By law, patient data must stay in its country. Model one is the cheapest, but it can't meet this rule. Models two and three can.

What should the hospital do FIRST?

- A. Choose model one, and save money
- B. Remove model one from the list
- C. Give cost and law equal weight in a score
- D. Follow the order of a public ranking

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** A legal rule is a must-have, so a model that breaks it is out before any comparison starts. A low price can't make up for it, and a score with weights would treat the law as a preference. A public ranking doesn't show whether a model meets the hospital's rules.

</details>

## Measure what the business wants

| Goal | Metric |
| --- | --- |
| Same work, less time | **Efficiency** |
| More visitors buy | **Conversion rate** |
| Each user brings in more | **Average revenue per user** |
| Customers stay longer | **Customer lifetime value** |
| Good in every department | **Cross-domain performance** |

### Narration

A model can pass every test and still bring in nothing. That's why the metric has to come from the goal.
+ If staff should finish sooner, measure the minutes for each case. That's efficiency.
+ If a shop wants more of its visitors to buy, look at the conversion rate. Thirty buyers from a thousand visitors is three percent.
+ Average revenue per user is different. It can rise because a few people spend more, while fewer people buy.
+ Customer lifetime value looks at the whole relationship, not at one month.
+ And cross-domain performance asks whether a tool that helps the sales team is just as good for HR.

## Was it worth the money?

```flow
**Benefit:** AU$50,000 of work saved
**Cost:** AU$20,000
**Gain:** AU$30,000
**ROI:** 30,000 ÷ 20,000 = **150%**
```

### Narration

And then your manager asks the only question that really counts. Did we get back more than we spent? That's return on investment, and the sum is short.
+ In one year, the assistant saves work worth fifty thousand dollars.
+ It costs twenty thousand in total.
+ Take the cost away, and thirty thousand is left.
+ Now divide by the cost. The result is one and a half, or a hundred and fifty percent.
The common mistake is to forget the subtraction. One more tip: measure before you launch, or you'll have nothing to compare with.

## Question 3

**Domain:** Fundamentals of GenAI
**Topic:** Business metrics

A gym adds an assistant that sends members a personal training plan. The number of new members doesn't matter for this project. The gym hopes that people will stay for years instead of months.

Which metric fits this goal BEST?

- A. Customer lifetime value
- B. Conversion rate
- C. Accuracy of the plans
- D. Cross-domain performance

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Lifetime value measures what a customer is worth over the whole relationship, so it rises when members stay longer. The conversion rate would show how many visitors join. Accuracy describes the output, not the result for the business. Cross-domain performance compares different subjects or departments.

</details>

## Recap

- **Invented:** hallucination. **Varied:** nondeterminism
- **Must-haves** first, then the **simplest** good model
- **Goal** first, then the metric
- **ROI:** benefit minus cost, divided by cost

### Narration

Back to our travel company, with four things to take along.
+ A false answer and a different answer aren't the same problem.
+ Must-haves remove models. After that, simple beats impressive.
+ A good test score isn't business value, so choose the metric from the goal.
+ And return on investment starts with a subtraction.
They kept the assistant, by the way. Now it answers from the real refund policy, and a person checks the difficult cases.
