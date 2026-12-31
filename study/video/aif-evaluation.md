# Evaluating models and applications

**Sources:** aif/day-21.md

## It sounds good. Is it good?

- **Model:** are the answers good?
- **Application:** do all the parts work together?
- **Business:** does it help anyone?

### Narration

A hotel launches a chatbot. Its sentences are perfect. A month later, guests still phone the front desk to change a booking. So, was the chatbot good?
+ You can ask that about the model. Are its answers correct and clear?
+ You can ask it about the whole application. Does it find the right document, and use the right tool?
+ And you can ask it about the business. Do guests get what they came for?
A yes to one of these doesn't mean a yes to the next. The hotel checked only the first.

## Who should be the judge?

| Judge | Best for | Weak point |
| --- | --- | --- |
| **People** | Tone, expert knowledge | Slow and expensive |
| **Benchmark data set** | Fast, fair comparison | May not look like **your** work |
| **A second LLM** | Many open answers | Can be wrong or biased |

### Narration

Somebody, or something, has to give the marks. You have three choices.
+ People notice things that no formula can. Does this sound like our brand? Would a nurse agree with it? But people need time, and they don't always agree with each other.
+ A benchmark is like a school exam. Every model answers the same fixed questions, and a program counts the points. It's quick, and you can repeat it.
+ The third choice is called LLM as a judge. One large language model reads the answers of another, and scores them.
Use a public benchmark to make a short list. Then test with your own questions before you decide.

## Using a model as a judge

- Give it **clear criteria**
- **Compare** some scores with people's scores
- Pick a **different model family**
- Keep people for **critical** decisions

### Narration

Letting one model mark another sounds strange, so let's see how to do it well.
+ Tell the judge what good means, such as helpful, or complete. It returns a score, and the reason for it.
+ Then let a few people rate some of the same answers. If they mostly agree with the judge, you can trust it with more.
+ A model may prefer answers that sound like its own. A judge from another family lowers that risk.
+ And for something like medical advice, a person still looks.
The judge saves your reviewers a lot of work. It doesn't replace them.

## Question 1

**Domain:** Applications of Foundation Models
**Topic:** Evaluation approaches

A perfume brand has two models that write product stories. Only the brand's creative team knows how the brand should sound. There are 40 stories to compare.

Which evaluation fits BEST?

- A. A public benchmark of general knowledge
- B. A human evaluation by the creative team
- C. A count of the words in each story
- D. An automatic check for toxic language

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Brand voice is a matter of expert taste, and 40 stories are few enough for people to read. A public benchmark measures general ability, not this brand's style. The number of words says nothing about how a story sounds. A toxicity check finds offensive text, but a polite story can still miss the brand's voice.

</details>

## Three metrics for text

| Metric | Think of | It looks at |
| --- | --- | --- |
| **ROUGE** | **Summaries** | Shared words |
| **BLEU** | **Translations** | Shared words |
| **BERTScore** | Free wording | Shared **meaning** |

### Narration

Sometimes you have a good answer that a person wrote. We call it the reference. Now a program can compare the model's text with it, and there are three famous ways.
+ ROUGE is mainly for summaries. It asks how much of the reference made it into the model's text. Did the summary keep the important parts?
+ BLEU is mainly for translation. It asks the question the other way round. How much of the model's text can we find in the reference?
+ BERTScore compares meaning instead of words.
For the first two, picture a red pen that underlines matching words. That's nearly all they do.

## Where the metrics go wrong

- Reference: "The parcel arrives on **Monday**"
- "Your package will come **at the start of the week**"
- "The parcel arrives on **Sunday**"

> A high score doesn't mean that it's **true**.

### Narration

Let's test two answers, and see what the metrics say.
+ This is our reference. The parcel arrives on Monday.
+ The first one says it in other words. ROUGE and BLEU find almost nothing in common, so they give a low score. BERTScore sees that the meaning is close.
+ The second one shares nearly every word with the reference. It gets a good score from ROUGE and BLEU. But it names the wrong day, and someone will wait at home for nothing.
+ So none of these three checks facts. They only measure how similar two texts are.
That's why you never rely on one number alone.

## Question 2

**Domain:** Applications of Foundation Models
**Topic:** Text metrics

A news site compares short summaries from a model with summaries that its editors wrote. It wants a standard automatic metric that shows how much of the editors' text was kept.

Which metric fits this task?

- A. ROUGE
- B. Task completion rate
- C. Cost per interaction
- D. Mean squared error

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** ROUGE is the usual metric for summaries, and it measures how much of the reference appears in the model's text. The task completion rate shows whether users reach their goal. Cost per interaction is a business metric. Mean squared error compares predicted numbers, not texts.

</details>

## Testing an assistant with RAG

```flow
**Context relevance:** did we find the right text?
**Faithfulness:** does the answer follow that text?
**Correctness:** is the answer right?
```

### Narration

Many assistants use RAG. They first search your documents, and then write an answer from what they found. If the answer is bad, don't blame the model at once. Check the parts in order.
+ Start with the search. A guest asks about parking, and the search returns the page about the pool. No model can save that. Improve the documents, or the search.
+ Suppose the search found the parking page. The page says parking is free, but the assistant adds a time limit that isn't there. It wasn't faithful to its source.
+ And finally, is the answer right? If the page itself is old, a faithful answer can still be wrong.
Search first, answer second. That order finds most problems.

## Agents and workflows

- **Agent:** did it **reach the goal**, by a sensible path?
- **Workflow:** check **each step**, and the whole chain

### Narration

An agent doesn't only talk. It uses tools to reach a goal, so you have more to check.
+ Did it finish the job? Did it choose the right tool, or did it take twenty steps for something that needs three? Amazon Bedrock AgentCore Evaluations can score this for you.
+ A workflow is a fixed chain of steps, and here small errors add up. Say you have five steps, and each one works ninety-five times out of a hundred. All five together work only about seventy-seven times.
So a chain can disappoint you, although every single step looks fine.

## Amazon Bedrock Evaluations

| Job | When |
| --- | --- |
| **Automatic** | Calculated scores |
| **Human** | Style and brand voice |
| **Judge model** | Many answers, with reasons |
| **RAG** | Test the search and the answers |

### Narration

You don't have to build all this yourself. Amazon Bedrock Evaluations offers a job for each case.
+ An automatic job calculates accuracy, toxicity and robustness. Robust means that a typing mistake in the prompt doesn't ruin the answer.
+ For a human job, your own people give the ratings.
+ A judge model scores a large number of answers, and explains why.
+ And a RAG job tests a knowledge base, or another source.
You've met all of these ideas already. Now you know where to find them.

## Did it help the business?

- **Task completion rate:** did they finish?
- **User satisfaction:** were they happy?
- **Cost per interaction:** was it worth it?
- **Time saved:** is the work faster?

### Narration

Back to our hotel. What should it have measured?
+ How many guests changed a booking without help? That's the task completion rate, and it answers the hotel's question directly.
+ Were they happy with it? Ask for a rating.
+ What did each chat cost? Divide the total cost by the number of chats.
+ And how many minutes do the staff save?
Write down the old numbers before you launch. Without them, nobody can prove that anything got better.

## Question 3

**Domain:** Applications of Foundation Models
**Topic:** Evaluating RAG

A staff assistant uses RAG. For a question about parental leave, it keeps retrieving the travel policy. The company already tried a larger model, and the answers are still wrong.

What should the company look at first?

- A. The satisfaction rating of its staff
- B. The toxicity of the answers
- C. The size of the model
- D. The relevance of the retrieved text

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** The search returns the wrong document, so context relevance is low, and the search or the documents need work. A rating shows that staff are unhappy, but not why. Nothing suggests that the answers are offensive. A larger model was already tried, and it can't answer from a document that it never receives.

</details>

## Recap

- **Summary:** ROUGE. **Translation:** BLEU. **Meaning:** BERTScore
- **Many open answers:** a judge model
- **Invented details:** low faithfulness
- **Real success:** a business metric

### Narration

Next time someone shows you a chatbot and says it's great, you'll have some questions.
+ Which text metric did they use, and does it suit the task?
+ Who judged the open answers, and did people check the judge?
+ Do the answers stay with the source, or does the assistant add its own ideas?
+ And do the users finish what they came to do?
Now try the lab. Score two sentences yourself, one true and one false, and see which of them the metric prefers.
