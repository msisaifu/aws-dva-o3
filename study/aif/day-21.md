# Day 21: Evaluating foundation models and their applications

**Domain:** Applications of Foundation Models (28%)

A chatbot can sound excellent and still be wrong, slow or useless for the business. Today you learn who or what can judge a model, which text metric fits which task, and how to check a whole application.

## Objectives

- [ ] Choose between people, benchmark data sets and a judge model
- [ ] Match ROUGE, BLEU and BERTScore with a task
- [ ] Explain LLM-as-a-judge and its limits
- [ ] Say what to measure in a RAG application, an agent and a workflow
- [ ] Choose a metric that shows whether a business goal is met

## Core concepts

### Three levels of evaluation

```flow
**Model:** are the answers good?
**Application:** do search, tools, steps and answers work together?
**Business:** does it help the customers and the company?
```

A good result at one level doesn't prove the next one. Check all three.

### Who judges?

| Approach | How it works | Strong at | Weak at |
| --- | --- | --- | --- |
| **Human-in-the-loop** | People read and rate the answers | Tone, usefulness, expert knowledge, sensitive topics | Slow and expensive; people disagree |
| **Benchmark data set** | The model answers a fixed set of questions, and a program calculates the score | Fast, repeatable comparison of models | May not look like your own use case |
| **LLM-as-a-judge** | A second LLM scores the answers by your criteria, and explains the score | Quality at scale, without a fixed correct answer | Can make mistakes and have biases |

A public benchmark helps you make a short list. A data set with **your own** questions helps you make the decision.

### Amazon Bedrock Model Evaluation

The feature is part of **Amazon Bedrock Evaluations**. It offers these types of job:

| Job | Choose it when |
| --- | --- |
| **Automatic** (programmatic) | You want calculated scores for accuracy, robustness or toxicity, with a built-in or your own data set |
| **Human workers** | Employees or experts must judge style, helpfulness or brand voice |
| **Judge model** | You want scores and explanations for many answers, without many reviewers |
| **RAG evaluation** | You want to test a knowledge base or another RAG source |

**Robustness** means that small changes, such as a typing mistake in the prompt, don't change the quality much. **Toxicity** means offensive or harmful content.

Jobs with a judge model can also score answers from models outside Amazon Bedrock, if you supply the answers.

### Text metrics

ROUGE, BLEU and BERTScore compare the model's text with a **reference**: a good answer that a person wrote. A higher score is better.

| Metric | Main use | What it compares |
| --- | --- | --- |
| **ROUGE** | **Summarisation** | Shared words and phrases. How much of the **reference** appears in the model's text? (recall) |
| **BLEU** | **Translation** | Shared words and phrases. How much of the **model's text** appears in the reference? (precision) It lowers the score of texts that are too short. |
| **BERTScore** | Summaries and other text where the wording can vary | **Meaning**, by comparing embeddings |

A small example with single words:

- Reference: "The parcel arrives on Monday" (5 words)
- Model: "The parcel arrives on Monday before noon" (7 words)
- ROUGE's question: 5 of the 5 reference words are there, so recall is 100%.
- BLEU's question: 5 of the 7 words from the model are in the reference, so precision is about 71%.

The real metrics also compare longer phrases. You don't have to calculate them in the exam.

Now the model writes "Your package will come at the start of the week". ROUGE and BLEU see almost no shared words. BERTScore notices that the meaning is close.

> None of these metrics checks facts. "The parcel arrives on **Sunday**" shares most words with the reference, but it is wrong.

### LLM-as-a-judge

Many questions have no single correct answer. A judge model gets the question, the answer and clear criteria, such as "helpful" or "complete". It returns a score and a reason.

Use it with care:

- Compare some of its scores with scores from people first.
- Choose a judge from a different model family. A model may prefer answers that resemble its own.
- Keep people in the loop for critical decisions, such as medical advice.

### Evaluating applications

An application can fail although the model is good. Find out **which part** fails.

| Application | What to check | Typical measures |
| --- | --- | --- |
| **RAG** | First the search, then the answer | **Context relevance**: did we find suitable text? **Faithfulness**: does the answer follow from that text? **Correctness**: is the answer right? |
| **Agent** | Did it reach the goal, and by a sensible path? | Goal success rate, right tool, right tool input, number of steps |
| **Workflow** | Each step, and the whole chain | Success rate of each step, total time, total cost |

- **RAG:** if the search finds the wrong text, improve the documents or the search. A better model won't help. If the text is right but the answer adds invented facts, the problem is faithfulness.
- **Agents:** **Amazon Bedrock AgentCore Evaluations** scores agents before and after deployment. Its built-in evaluators include goal success rate and tool selection accuracy.
- **Workflows:** small errors add up. If each of five steps works in 95% of cases and the steps are independent, all five work in only about 77%.

### Does it meet the business goal?

| Goal | Metric | Example |
| --- | --- | --- |
| Productivity | Time saved, tasks per person | Replies take 4 minutes instead of 10 |
| User engagement | Active users, return visits | 60% of users come back within a week |
| Finished work | **Task completion rate** | 82 of 100 customers change their booking without help |
| Happy users | **User satisfaction**, such as a rating | 4.4 of 5 stars |
| Reasonable cost | **Cost per interaction** | AU$0.03 for each chat |

The exam guide also names **task engineering**, without defining it. A sensible reading is: how the work is divided into clear tasks for the model, and whether the model does those tasks well.

Set the goal and measure the starting point **before** launch. Without the old number, nobody can prove an improvement. After launch, measure again, because users, data and models change.

## Exam traps and keywords

| If you see | Think |
| --- | --- |
| "Quality of a summary against a reference" | ROUGE |
| "Quality of a machine translation" | BLEU |
| "Same meaning, different words", "semantic similarity" | BERTScore |
| "Score thousands of open answers without many reviewers" | LLM-as-a-judge |
| "Brand voice", "expert opinion" | Human evaluation |
| "Compare models quickly on standard tasks" | Benchmark data sets, automatic evaluation |
| "The answer isn't supported by the retrieved documents" | Low faithfulness |
| "Do users finish what they came for?" | Task completion rate |

- **Trap: accuracy, F1 score and ROUGE are interchangeable.** Accuracy and F1 score suit classification. ROUGE and BLEU suit generated text.
- **Trap: a high benchmark score proves business value.** It shows ability on that benchmark only.
- **Trap: a judge model replaces all people.** It reduces their work. It can also be wrong or biased.
- **Trap: a bad RAG answer always means a bad model.** Check the search first.

## Hands-on lab

Do Levels 5 to 8 of the lab `aif-evaluation`: **text metrics**, **a model as a judge**, evaluations in Amazon Bedrock, and business value.

- [ ] Before you start, write a one-sentence reference summary of a short news story. Then write one version with the same words and a wrong fact, and one with different words and the right meaning.
- [ ] In Level 5, predict which version gets the higher score. Then compare.
- [ ] Look for a case where a high score hides a wrong fact.
- [ ] In Level 6, read the criteria that the judge gets. Rate a few answers yourself first, and compare your ratings with the judge's.
- [ ] Where you disagree, decide whether the judge is wrong or the criteria are unclear.
- [ ] Choose one metric for each level (model, application, business) for a hotel chatbot.

> Model answer: model: correctness, scored by a judge and checked by people. Application: faithfulness to the hotel's documents. Business: the share of guests who finish a booking change without help.

- [ ] Clean up as the lab describes.

## Flashcards

- What does ROUGE mainly evaluate? :: Summaries, by the words they share with a reference text.
- What does BLEU mainly evaluate? :: Machine translation, by the words it shares with a reference translation.
- What does BERTScore compare? :: Meaning, by comparing embeddings.
- What do ROUGE, BLEU and BERTScore all need? :: A reference text.
- What is LLM-as-a-judge? :: A second LLM scores a model's answers by set criteria and explains the scores.
- When is human evaluation the best choice? :: For tone, brand voice, expert knowledge and sensitive decisions.
- What is a benchmark data set? :: A fixed set of tasks for comparing models in the same way.
- What does faithfulness measure in RAG? :: Whether the answer is supported by the retrieved text.
- What does context relevance measure? :: Whether the retrieved text suits the question.
- What does robustness mean? :: Small changes in the input don't change the quality much.
- What is the task completion rate? :: The share of users or tasks that reach their goal.
- How do you calculate cost per interaction? :: Divide the total cost by the number of interactions.

## Sources

- [Exam guide: Domain 3](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/ai-practitioner-01-domain3.html)
- [Amazon Bedrock evaluations](https://docs.aws.amazon.com/bedrock/latest/userguide/evaluation.html)
- [Automatic evaluation: task types](https://docs.aws.amazon.com/bedrock/latest/userguide/model-evaluation-tasks.html)
- [Automatic evaluation: report metrics](https://docs.aws.amazon.com/bedrock/latest/userguide/model-evaluation-report-programmatic.html)
- [LLM as a judge](https://docs.aws.amazon.com/bedrock/latest/userguide/evaluation-judge.html)
- [RAG evaluation](https://docs.aws.amazon.com/bedrock/latest/userguide/evaluation-kb.html)
- [RAG evaluation metrics](https://docs.aws.amazon.com/bedrock/latest/userguide/knowledge-base-evaluation-metrics.html)
- [AgentCore Evaluations](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/evaluations.html)
- [AgentCore built-in evaluators](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/prompt-templates-builtin.html)
- [Accuracy metrics in SageMaker AI](https://docs.aws.amazon.com/sagemaker/latest/dg/clarify-accuracy-evaluation.html)
- [Evaluating quality in generated outputs](https://docs.aws.amazon.com/prescriptive-guidance/latest/gen-ai-lifecycle-operational-excellence/dev-experimenting-quality.html)

## Question 1

**Domain:** Applications of Foundation Models
**Topic:** Text metrics

A publisher uses a model to translate books. Editors have reference translations for 500 sentences. The publisher wants a standard automatic metric for translation quality.

Which metric should it choose?

- A. Recall of a classifier
- B. Mean squared error
- C. Cost per interaction
- D. BLEU

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** BLEU compares a machine translation with reference translations. The recall of a classifier counts how many positive cases were found. Mean squared error measures wrong numbers in a prediction. Cost per interaction is a business metric and says nothing about the quality of a translation.

</details>

## Question 2

**Domain:** Applications of Foundation Models
**Topic:** LLM-as-a-judge

A company must rate 20,000 open answers from its assistant for helpfulness. There is no single correct answer for each question, and only two reviewers are available. The company also wants a reason for each score.

Which approach fits BEST?

- A. Let the two reviewers read all the answers
- B. Use an LLM as a judge, and let the reviewers check a sample
- C. Calculate the BLEU score of each answer
- D. Count the number of tokens in each answer

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** A judge model scores many answers by set criteria and explains each score, and a human sample shows whether it can be trusted. Two people can't read 20,000 answers in a reasonable time. BLEU needs reference texts, which don't exist here. The number of tokens shows length, not helpfulness.

</details>

## Question 3

**Domain:** Applications of Foundation Models
**Topic:** Evaluating RAG

A RAG assistant finds the correct policy document for a question. Its answer still includes a rule that the document doesn't contain.

Which measure shows this problem?

- A. Faithfulness
- B. Context relevance
- C. Response latency
- D. User engagement

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Faithfulness measures whether the answer is supported by the retrieved text. Context relevance judges the search, which worked well here. Latency measures time. Engagement shows how often people use the assistant, not why an answer is wrong.

</details>

## Question 4

**Domain:** Applications of Foundation Models
**Topic:** Business metrics

A telephone company launches an assistant so that customers can change their plan without calling an employee. The model has excellent benchmark scores. Management asks whether the assistant reaches its goal.

Which metric answers this question MOST directly?

- A. The model's score on a public benchmark
- B. The number of parameters in the model
- C. The task completion rate for plan changes
- D. The average length of the answers

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The goal is that customers finish a plan change by themselves, and the task completion rate measures exactly that. A benchmark shows general ability. The number of parameters describes the model's size. The length of an answer doesn't show whether the customer succeeded.

</details>

## Question 5

**Domain:** Applications of Foundation Models
**Topic:** Evaluation approaches

A fashion company compares two models on Amazon Bedrock. It wants to know which one matches its brand voice, and which one keeps its quality when prompts contain typing mistakes.

Which TWO evaluations should it run? (Select TWO.)

- A. A human evaluation by its brand team
- B. An automatic evaluation of robustness
- C. A comparison of the models' training costs
- D. An evaluation of toxicity only
- E. A count of the languages that each model supports

<details>
<summary>Answer</summary>

**Answer:** A, B

**Explanation:** People who know the brand can judge its voice, and robustness shows how small changes such as typing mistakes affect quality. Training costs and supported languages say nothing about these two needs. Toxicity finds offensive content, not brand voice or sensitivity to mistakes.

</details>
