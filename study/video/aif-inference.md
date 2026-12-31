# Inference parameters: how a model answers

**Sources:** aif/day-15.md

## One model, two moods

- **Inference:** using a trained model
- **Inference parameter:** a setting for **one** request
- It **doesn't train** the model

### Narration

Two teams in the same company use the same model. The first team reads insurance claims, and complains that the answers keep changing. The second team invents slogans, and complains that they all sound alike. The same model, and opposite problems. How can that be?
+ Using a trained model is called inference.
+ With each request, you can send a few settings. They decide how the model chooses its words, and when it stops.
+ They don't teach it anything. The next request starts fresh, with its own settings.

## First, the right model

- **Hard requirements:** images? languages? length?
- **Context window:** the most text it can work with at once
- Start **small**, and move up only if you must

### Narration

Settings can't rescue the wrong model, so spend one minute on the choice.
+ Some needs aren't up for discussion. If customers send photos, a model that reads only text is out.
+ Length is another one. A long report must fit into the context window. That's the most text a model can work with at once, counted in tokens, which are small pieces of text.
+ From the models that remain, test a small one first, with your own examples. You wouldn't hire a professor to sort the post.

## How it picks the next word

| "I hear the hoof beats of…" | Chance |
| --- | --- |
| **horses** | 70% |
| **zebras** | 20% |
| **unicorns** | 10% |

### Narration

To understand the settings, you need to see what the model is doing. It writes one token at a time. Before each one, it makes a list of candidates, and every candidate has a chance. Here's the start of a sentence: I hear the hoof beats of.
+ Horses. That's the most likely ending.
+ Zebras. Possible, if you're in the right country.
+ And unicorns. Unlikely, but not impossible.
Then it picks one from the list. The next three settings all change that moment.

## Temperature: how daring?

- **Low:** nearly always "horses"
- **High:** "unicorns" gets a real chance
- **Zero** is not a truth setting

### Narration

Temperature is the famous one. Think of it as courage.
+ At a low temperature, the model plays safe. Ask ten times, and you'll hear about horses nearly every time. The claims team wants this.
+ At a high temperature, unlikely words get a better chance. The answers become more varied, and sometimes stranger. The slogan team will be happy.
+ But be careful with one popular idea. A temperature of zero doesn't stop wrong answers. If the model has learned something false, it will repeat it, calmly, every time.

## Top K and top P: a shorter list

| Setting | Keeps | Example |
| --- | --- | --- |
| **Top K** | A **number** of candidates | K = 2: horses, zebras |
| **Top P** | A **share** of the probability | P = 0.7: horses only |

### Narration

The other two settings don't change courage. They shorten the list before the model picks.
+ Top K counts heads. If K is two, the two most likely candidates stay, and the unicorns go home.
+ Top P adds up the chances, starting from the top. If P is seventy percent, horses reach it alone, so nothing else stays. Raise it to ninety percent, and the zebras are back.
K is a count. P is probability. That's an easy way to remember them. And when you experiment, change temperature or top P, not both. Otherwise, you won't know which one helped.

## Question 1

**Domain:** Applications of Foundation Models
**Topic:** Top K

For each new token, a developer wants a model to consider only the 20 most likely candidates, whatever their combined probability is.

Which setting should the developer use?

- A. Temperature
- B. Top K
- C. Top P
- D. A stop sequence

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Top K keeps a fixed number of candidates, here 20. Top P also shortens the list, but it adds up probability, so the number of candidates changes. Temperature makes unlikely tokens more or less likely without setting a number. A stop sequence decides where the answer ends.

</details>

## When does it stop?

| Setting | Ends the answer |
| --- | --- |
| **Maximum output length** | At a number of tokens |
| **Stop sequence** | When the model writes a certain text |

### Narration

So far, we've chosen words. Two more settings decide where the answer ends.
+ The maximum output length is a hard stop. The model doesn't plan for it. It's like a phone card that runs out of credit in the middle of a sentence. So if you want a short answer, ask for one in the prompt too.
+ A stop sequence is more elegant. You choose a word, such as "end", and the answer finishes when the model writes it. That's handy when each answer has a fixed form, and you don't want the chatter that follows.
Output usually costs more than input, so both of them protect your budget.

## Settings for the job

| Job | Temperature | Length |
| --- | --- | --- |
| **Take data out of a letter** | Low | Short |
| **Summarise a report** | Low | Medium |
| **Suggest café names** | Higher | As needed |

### Narration

Let's put it to work. For each job, ask yourself: is there one right answer, or many good ones?
+ A claim number is either right or wrong. Keep the temperature low, and the output short.
+ A summary should stay close to the report, so stay low again. And say in the prompt how long it should be.
+ But nobody wants the same café name twenty times. Raise the temperature, and enjoy the surprises.
In practice, some recent models ask you to leave temperature and top P alone. For a real project, read the model's documentation. For the exam, know the effects.

## Question 2

**Domain:** Applications of Foundation Models
**Topic:** Inference parameters

An advertising agency asks a model for ten ideas for a chocolate campaign. The ideas are complete and correct, but nearly identical.

Which change is MOST likely to help?

- A. Lower the top K value
- B. Reduce the maximum output length
- C. Lower the temperature
- D. Raise the temperature

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** A higher temperature gives less likely words a better chance, so the ideas become more varied. A lower temperature or a lower top K pushes the model towards the same likely words. The ideas are already complete, and a smaller output limit could only cut them off.

</details>

## Prompt caching: read it once

```flow
**Fixed text first:** instructions and the long manual
**Changing part last:** the new question
**Next request:** the start is reused, not processed again
```

### Narration

One more saving, and it has nothing to do with choosing words. Imagine five hundred employees with questions about the same thick manual. Without help, the model works through the whole manual five hundred times.
+ With prompt caching, Bedrock keeps the processed beginning for a short time. That's why the manual has to come first.
+ The question changes, so it goes at the end.
+ The next request then starts faster, and its input costs less.
Two warnings. It isn't a store of finished answers, because the model still writes a new one each time. And it pays off only when the same text comes back often, and soon.

## Question 3

**Domain:** Applications of Foundation Models
**Topic:** Prompt caching

A team turns on prompt caching for a model that supports it. Every prompt starts with the user's new question, followed by the same long price list. Costs don't fall.

What should the team change?

- A. Put the price list before the question
- B. Raise the temperature of each request
- C. Add a stop sequence after the price list
- D. Increase the maximum output length

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Caching reuses the beginning of a prompt, and here the beginning is different every time. With the price list first, that part can be reused. Temperature changes how words are chosen. A stop sequence and the output length affect where the answer ends, not how the input is processed.

</details>

## Recap

- **Consistent:** lower the temperature
- **Cut off:** raise the maximum length
- **Same long text:** prompt caching
- **Count or share:** top K or top P

### Narration

Exam questions usually describe a complaint. Can you name the cure?
+ "The answers change every time." Lower the temperature.
+ "It stops in the middle of a sentence." The output limit is too small.
+ "We send the same manual all day long." Use prompt caching.
+ "Consider only the ten most likely words." That's a count, so it's top K.
And if the complaint is "the answer isn't true"? None of these settings will fix that. The model needs better information, and that's a different lesson.
