# Responsible AI

**Sources:** aif/day-23.md, aif/day-24.md, aif/day-25.md

## Ninety per cent correct

| Group | Cases | Accuracy |
| --- | ---: | ---: |
| **All** | 1,000 | **90%** |
| A | 800 | 95% |
| B | 200 | **70%** |

### Narration

Would you release this model?
+ It decides a thousand cases, and it's right nine times out of ten. That sounds good.
+ Now split the people into two groups. For group A, it's even better.
+ But for group B, it's wrong in thirty cases out of a hundred. That's six times as often as for group A.
The average hid it. Measuring each group separately is called subgroup analysis, and it's the first tool of this lesson. Responsible AI means building AI that helps a lot, and harms as little as possible.

## Five words for five problems

| Feature | Missing when |
| --- | --- |
| **Fairness** | One group gets **worse decisions** |
| **Inclusivity** | It fails for some **users** |
| **Robustness** | **Strange input** breaks it |
| **Safety** | It gives **dangerous** advice |
| **Veracity** | It says things that aren't **true** |

### Narration

The exam often tells you a small story, and asks which feature is missing. So let's learn each word by its problem.
+ A loan model refuses good customers from one suburb more often. That isn't fair.
+ A voice assistant doesn't understand some accents. It wasn't built for everyone who uses it.
+ A few spelling mistakes, and the answer is nonsense. It isn't robust.
+ A chatbot tells someone to do something harmful. That's a safety problem.
+ And an assistant invents a refund rule. Veracity means truth, and there isn't any here.
Two of these get mixed up. Veracity asks, is it true? Robustness asks, does it still work when the input is messy?

## The data comes first

- **Inclusive:** is everyone who is affected in it?
- **Diverse:** is there enough variety?
- **Curated:** did somebody check the sources?
- **Balanced:** enough examples of each group?

### Narration

Where does unfairness come from? Very often, from the data.
+ A model that has only seen photos of young adults doesn't know what an older face looks like.
+ It also needs variety. Different light, different cameras, different backgrounds.
+ Somebody should choose the sources, not just collect whatever is on the web.
+ And each group needs enough examples.
You might think, let's just delete the gender column. But a job title or a postcode can still reveal it. That's called a proxy. And a million more records of the same people don't help the people who are missing.

## Question 1

**Domain:** Guidelines for Responsible AI
**Topic:** Features of responsible AI

A museum guide app answers spoken questions. It works well for most visitors, but it can't understand people who speak with a stammer. The museum wants the app to work for all its visitors.

Which feature of responsible AI is missing?

- A. Veracity
- B. Transparency
- C. Inclusivity
- D. Governance

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Inclusivity means that a system works for all the people it is meant for. Veracity is about whether the answers are true, and nobody complains about that. Transparency means that people know what the system is and how it was made. Governance is about rules and responsibilities.

</details>

## Bias and variance

| | High bias | High variance |
| --- | --- | --- |
| Also called | **Underfitting** | **Overfitting** |
| On training data | Poor | **Very good** |
| On new data | Poor | Poor |

### Narration

Bias has a second meaning in machine learning. It's also a type of error, and its partner is variance. Think of two students before an exam.
+ One hardly studied. That's underfitting. The other learned last year's paper by heart. That's overfitting.
+ Give both of them last year's paper. The first one still fails. The second one gets full marks.
+ Now change the questions. Both of them fail.
So look at the training data. Bad there as well? The model is too simple. Excellent there, but bad on new data? It has memorised.
For the first student, use a model that can learn more. For the second, use more varied data, or a simpler model.

## What can go wrong for a business?

- **Intellectual property:** the output looks like protected work
- **Biased output:** adverts that speak only to men
- **Hallucination:** convincing, but **false**
- **Lost trust:** one rude answer, one screenshot

### Narration

Generative AI, which writes text and makes pictures, brings its own risks.
+ A new logo may look like someone else's design. That's an intellectual property risk. Check the licence, and look before you publish. For some of its services, AWS promises to defend you against such claims, but there are conditions.
+ Texts can favour one group, so test them with different people in mind.
+ An assistant may quote a law that doesn't exist. Tie its answers to real sources.
+ And one insulting reply can travel around the world. Say that it's an AI, and make it easy to reach a person.
The company stays responsible. The model said so isn't a defence.
There's also the environment. Large models use a lot of power, so choose the smallest one that does the job.

## Amazon Bedrock Guardrails

| Filter | Stops |
| --- | --- |
| **Content filters** | Hate, violence, insults |
| **Denied topics** | A subject that **you** describe |
| **Sensitive information** | Personal data |
| **Grounding check** | Answers that the source doesn't support |

### Narration

A guardrail stands between the user and the model. It checks what goes in, and what comes out.
+ Content filters look for harm, in fixed categories.
+ A denied topic is your own choice. A bank may not want its assistant to talk about which shares to buy. The subject isn't harmful. It just isn't allowed here.
+ Another filter blocks or hides personal data.
+ And the grounding check catches invented answers.
But know its limit. A guardrail filters text while the application runs. It can't make an unfair loan model fair. That problem starts in the data.

## Question 2

**Domain:** Guidelines for Responsible AI
**Topic:** Bias and variance

A model predicts which machines in a factory will break. It gives poor results on the data it was trained with, and equally poor results on new machines.

Which change is MOST likely to help?

- A. Use a model that can learn more complex patterns
- B. Use a simpler model than before
- C. Stop the training earlier
- D. Test it only with the training data

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Poor results on training data and on new data mean underfitting, or high bias, so the model must be able to learn more. A simpler model and a shorter training are remedies for overfitting, and would make this worse. Testing only with the training data improves nothing, and hides how the model does on new machines.

</details>

## Why was I refused?

- **Transparent:** what is it, and how was it **made**?
- **Interpretable:** can I follow how it **works**?
- **Explainable:** **why** this result?

### Narration

Someone asks the bank, why was my loan refused? If the answer is a code, nobody is helped. Three words describe how open a system is.
+ Transparent means that the bank tells you it uses AI, with which data, and where the limits are.
+ Interpretable means that you can follow every step, as in a small decision tree on one page.
+ Explainable means that you get a reason in plain words. Two payments were late this year.
A deep neural network is a black box. It may be stronger with images and language, but its reasons are hard to find. So when a decision really matters to a person, choose the simplest model that meets the goal.

## Who writes the card?

| Tool | Written by | About |
| --- | --- | --- |
| **SageMaker Model Cards** | **You** | Your models |
| **AWS AI Service Cards** | **AWS** | AWS's AI services |

> SageMaker **Clarify**, **Model Monitor** and Amazon **A2I**: closed to new customers.

### Narration

Good documentation is part of being open, and two tools have confusing names.
+ In a model card, you describe your own model. What is it for? How risky is it? How did it do in the tests?
+ In a service card, AWS describes one of its own services.
+ You may also meet three older tools. Clarify finds bias, and explains predictions. Model Monitor watches for drift, which means that results slowly get worse after launch. And A2I sends uncertain results to a person. New customers can't start with them today, but existing ones can carry on, and practice questions still mention them.
A new customer can use Bedrock Evaluations to test foundation models before launch.

## Question 3

**Domain:** Guidelines for Responsible AI
**Topic:** Explainable models

A health insurer must give every customer a clear reason when a claim is refused. A linear regression and a large neural network both reach the required accuracy.

What should the insurer do?

- A. Use the neural network and hide that AI is involved
- B. Use the neural network and write a model card for it
- C. Use both models and publish their source code
- D. Use the linear regression and state the main reasons

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Both models are accurate enough, so the one that people can follow is the better choice. Hiding the use of AI reduces trust and gives no reason. A model card documents a model as a whole, but doesn't explain a single refusal. Source code means little to most customers.

</details>

## Recap

- **Average looks good:** check each **group**
- **Memorised:** overfitting, high variance
- **Harmful text:** guardrail. **Unfair model:** better data
- **A decision about a person:** give a reason

### Narration

Remember the model from the start, with its ninety per cent.
+ Now you'd ask who is in the other ten.
+ You'd compare the training results with the results on new data.
+ You'd use a guardrail for bad text, but you'd go back to the data for unfair decisions.
+ And you'd make sure that every person gets a reason they understand, and a way to ask for a second look.
That's responsible AI. It isn't one tool that you switch on. It's a habit of asking who might be harmed, before launch and after it.
