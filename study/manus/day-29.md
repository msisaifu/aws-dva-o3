# Day 29: Final simulation and exam strategy

**Domain:** All domains

This is the last full test. It answers one question: are you ready? The knowledge is there by now. What you practise today is **how** you use it: calmly, in the right order, and with an eye for the one word that decides.

## Objectives

- [ ] Sit a last full test with exact timing
- [ ] Reach at least 80% in two different, reputable practice tests
- [ ] Reach at least 70% in every domain
- [ ] Use a fixed method for each question
- [ ] Review only your own notes, and nothing new

## Plan for the day

```flow
**Morning:** 65 questions in 130 minutes, at the time of your real exam
**Break:** at least one hour, away from the screen
**Afternoon:** review the misses and the guesses
**Then:** error log, comparison sheet, command notes. Nothing else
**Evening:** free
```

### Are you ready?

| Result | Decision |
| --- | --- |
| Two tests at 80% or more, each domain at 70% or more | Take the exam as planned |
| 80% overall, but one domain under 70% | Repair this domain tomorrow morning, with a light programme |
| 75% to 79% | A close decision. Were the misses careless, or real gaps? With real gaps, move the date |
| Under 75% | Move the date by one or two weeks, and repeat Days 27 and 28 |

Moving the exam isn't a failure. It is free up to **24 hours** before the appointment, and possible twice. After a failed attempt you wait **14 days** and pay again.

> A reputable test has explanations with links to the documentation, and questions written for **DVA-C03**. Collections of "real exam questions" break the exam rules, can cost you the certification, and are often wrong.

## A method for each question

```flow
Read the **last sentence:** what is asked?
Read the scenario, and find the **deciding words**
Think of **your own answer** before you read the options
**Cross out** what breaks a requirement
Compare the last two, and choose the one that meets **every** requirement
```

### The deciding words

| Words in the question | They exclude |
| --- | --- |
| "Least operational overhead" | Servers of your own, self-written tools, manual steps |
| "Most secure" | Long-term keys, wildcards, secrets in code |
| "Most cost-effective" | Capacity that runs all the time for a load that comes rarely |
| "Near real time" | Batch jobs once an hour |
| "Without changing application code" | A new SDK, new logic, another database |
| "Must not lose messages" | Direct calls without a queue |
| "Exactly once", "no duplicates" | Consumers without idempotency |
| "Immediately after the write" | Eventually consistent reads, GSIs, DAX |
| "Highly available" | One instance, one Availability Zone |

### Cross out first

These options are wrong more often than not:

- An access key in the code, in an environment variable or on an instance.
- `"Action": "*"` or `"Resource": "*"`, although the task is a small one.
- A `Scan` with a filter, where a key or an index is possible.
- Polling, where an event is available.
- A cron job on EC2, where EventBridge Scheduler does the same.
- "Increase the timeout", although the cause is somewhere else.
- A public bucket or public database, "so that access works".
- A feature that **doesn't exist**, such as a resource policy on a service without one.

### When two options remain

1. Read the question again, not the options. Which word have you not used yet?
2. Does one option meet the requirement **only partly**? Then the other.
3. Do both work? Then the one with less to operate, unless the question asks for something else.
4. Still unsure? Choose one, mark it, and go on. **An empty answer is always wrong, and a guess isn't penalised.**

## Time

You have **2 minutes** for each question. That is enough, if no single question takes ten.

| Question reached | Time used, at most |
| --- | --- |
| 16 | 25 minutes |
| 32 | 50 minutes |
| 48 | 75 minutes |
| 65 | 100 minutes |
| Marked questions and final check | 130 minutes |

If you are more than ten minutes behind, answer the next long questions with your best guess and mark them.

### In the exam room

- 15 of the 65 questions **don't count**. Nobody knows which. A very strange question may be one of them, so don't let it disturb you.
- You may do badly in one domain and still pass. Only the total counts.
- A hard question says nothing about the next one. Breathe, and go on.

## The comparison sheet

Can you name the difference in one sentence? Cover the right column:

| Pair | Difference |
| --- | --- |
| SQS and SNS | One consumer group takes the work, or all subscribers get a copy |
| SNS and EventBridge | Very many subscribers, or routing by content and AWS events |
| SQS and Kinesis | A message is deleted after the work, or the stream stays and can be read again |
| Reserved and provisioned concurrency | A limit and guarantee, or warm environments |
| Task role and task execution role | Your code, or the start of the container |
| Secrets Manager and Parameter Store | Rotation built in, or simple configuration |
| User pool and identity pool | Who are you, or temporary AWS credentials |
| GSI and LSI | Any time and eventually consistent, or only at creation and strong reads possible |
| CloudTrail and CloudWatch | Who called the API, or how the system behaves |
| Annotation and metadata | Searchable, or only visible |
| 502 and 504 from API Gateway | Bad answer, or no answer in time |
| Canary and linear | Two steps, or equal steps |

## Exam traps and keywords

- **Trap: choose the first option that works.** Several work. The question wants the best for its condition.
- **Trap: add something to the question.** "But what if…" isn't there. Use only the text.
- **Trap: choose the most complicated answer because it sounds professional.** A managed service in one step is usually better.
- **Trap: change answers in the last minutes.** Only with a reason.
- **Trap: count "Select TWO" as half right.** Both answers must be right.

## Hands-on lab

- [ ] Prepare the room as for the exam: no notes, no phone, no second screen.
- [ ] Take a second test from **another** source than on Day 27, such as the official practice exam on AWS Skill Builder. Alternatively, run `/mock-exam full` in Exam mode.
- [ ] Note the time at questions 16, 32, 48 and 65.
- [ ] Record the result for each domain, and compare it with the table above.
- [ ] Review misses and guesses. For each one, write only the **deciding word** and the reason.
- [ ] Go through your error log. Explain every item aloud. Mark those where you hesitate.
- [ ] Cover the right column of the comparison sheet, and say each difference.
- [ ] Open the **AWS Exam Demo** on Pearson's website. Learn how to mark a question and how to go back.
- [ ] Decide now: keep the date, or move it.
- [ ] Close the books for today.

## Flashcards

- What do you read first in a long question? :: The last sentence, which says what is asked.
- What do you do before you read the options? :: Think of your own answer.
- What does "least operational overhead" exclude? :: Your own servers, self-written tools and manual steps.
- What does "immediately after the write" exclude? :: Eventually consistent reads, GSIs and DAX.
- How much time do you have for each question? :: 2 minutes on average.
- How many questions don't count? :: 15 of 65, and you can't tell which.
- What happens with an empty answer? :: It counts as wrong. A guess can only help.
- How late can you move the exam? :: Up to 24 hours before the appointment.
- How long do you wait after a failed attempt? :: 14 calendar days.
- Do you need to pass each domain? :: No, only the total counts. The 70% is your own safety margin.

## Sources

- [Exam guide for DVA-C03](https://docs.aws.amazon.com/aws-certification/latest/developer-associate-03/developer-associate-03.html)
- [AWS Certification: before testing](https://aws.amazon.com/certification/policies/before-testing/)
- [AWS Certification: during testing](https://aws.amazon.com/certification/policies/during-testing/)
- [AWS Certification: after testing](https://aws.amazon.com/certification/policies/after-testing/)
