# Day 27: Full practice exam 2

**Domain:** All domains

Today you measure, and you don't study anything new. One full test under real conditions, then a careful review. The review is worth more than the test: it turns your mistakes into a list short enough to finish before the exam.

## Objectives

- [ ] Sit 65 questions in 130 minutes without a pause
- [ ] Score at least 75%, which means 49 correct answers
- [ ] Review every wrong answer **and** every guess
- [ ] Compare the result with your first full test
- [ ] Reduce your weak topics to a list of ten at most

## Plan for the day

```flow
**Prepare** the room, the timer and a sheet of paper
**65 questions** in 130 minutes, in one sitting
**Rest** for at least an hour. Don't look at the answers yet
**Review** each wrong answer and each guess
**Write** the list of weak topics: ten at most
```

### Before you start

- [ ] Phone away, notifications off, one browser window.
- [ ] No notes, no documentation, no AI assistant.
- [ ] Start at the same time of day as your real exam, if you can.
- [ ] Use questions that you haven't seen before. A repeated test measures your memory of the questions.
- [ ] Mark every guess while you answer. Afterwards you won't remember which ones they were.

### Three passes

| Pass | Time | What you do |
| --- | --- | --- |
| **First** | About 100 minutes | Answer everything. Direct questions at once, long ones with your best guess and a mark |
| **Second** | About 20 minutes | Only the marked questions |
| **Third** | About 10 minutes | Check that nothing is empty, and that "Select TWO" has two answers |

Change an answer only when you find a **reason**, for example a word that you had missed. A bad feeling isn't a reason.

## What your score means

| Correct of 65 | Percent | What to do |
| --- | --- | --- |
| 52 or more | 80% and above | You are on course. Repair small gaps tomorrow |
| 49 to 51 | 75% to 79% | Goal reached. Tomorrow's three topics decide the rest |
| 46 to 48 | 70% to 74% | Close. Look at the domains: is one of them pulling you down? |
| Under 46 | Under 70% | Consider a later exam date. You can move it up to 24 hours before |

> A percentage in a practice test **isn't** the exam's scaled score. The pass mark of 720 doesn't mean 72%. That is why the target is 80%, with some distance.

### By domain

Count each domain separately. With the usual weighting, a test of 65 has about this many questions:

| Domain | Questions | 70% means |
| --- | --- | --- |
| Development with AWS Services | 20 | 14 |
| Security | 17 | 12 |
| Testing and Deployment | 14 | 10 |
| Troubleshooting and Optimization | 14 | 10 |

A few questions make a large difference in a small domain. One bad result is a hint, and two are a pattern.

## Review that works

For each wrong answer and each guess, write four short answers:

1. What did the question **really ask**? One sentence, in your own words.
2. Which **word** decided it?
3. Why is the right answer right?
4. Why is **my** answer wrong? "Because the other one is right" doesn't count.

| Pattern in your mistakes | What helps |
| --- | --- |
| Always the same service | The lesson for that day, then its lab |
| Often between the last two options | Write the difference between the two as a table |
| Many near the end | Concentration: practise with a timer, eat and drink before |
| Many in long scenarios | Read the last sentence first, then the scenario |
| Many "Select TWO" | Judge each option by itself as true or false |

### The final list

Ten topics at most. Choose by how often they appeared, and by the weight of the domain. Write them as **questions** that you can answer aloud, not as headings:

```markdown
| # | Question I must be able to answer | Domain | Missed | Repaired |
| --- | --- | --- | --- | --- |
| 1 | When does a GSI throttle writes to its table? | Troubleshooting | 2 | |
| 2 | Which role pulls the image, and which one calls S3? | Security | 2 | |
| 3 | Why does an API return 502 when the function succeeded? | Troubleshooting | 1 | |
```

"DynamoDB" isn't a topic. "When does a GSI throttle writes to its table?" is one.

## Exam traps and keywords

- **Trap: watch a new course today.** It feels productive, but covers what you already know. Study only what your mistakes show.
- **Trap: another full test this evening.** You would measure tiredness.
- **Trap: remember the letter of the answer.** Remember the reason.
- **Trap: ignore the correct guesses.** Next time, luck may choose the other option.
- **Trap: a list of thirty topics.** A list that you can't finish helps nobody. Leave out what appeared once and carries little weight.

## Hands-on lab

- [ ] Run `/mock-exam full` in Claude Code, and choose Exam mode. For a second opinion, use the official practice material on AWS Skill Builder.
- [ ] Record the date, score, time used and the score for each domain beside your results from Days 1 and 21.
- [ ] Review all wrong answers and guesses with the four questions above.
- [ ] Check each reason in the AWS documentation, not only in the explanation.
- [ ] Give each miss one of the four causes from Day 21: knowledge, wording, calculation, time.
- [ ] Write the final list with ten topics at most.
- [ ] Mark the **three weakest**. They are tomorrow's programme.
- [ ] Is English not your first language? You can ask for **30 extra minutes** (ESL +30) in your AWS Certification account. You must do this **before you register** for the exam.
- [ ] Compare the name and date of birth on your ID with your AWS Certification account **today**. A correction can take two business days.

## Flashcards

- How many correct answers are 75% of 65? :: 49
- Is 72% in a practice test the same as 720 in the exam? :: No. The exam uses a scaled score.
- Which answers do you review? :: The wrong ones and all guesses.
- When do you change an answer? :: Only when you find a reason, such as a word that you had missed.
- How long is the list of weak topics? :: Ten at most.
- How do you write a weak topic? :: As a question that you can answer aloud.
- What does "Select TWO" require? :: Both right answers. There is no credit for one of them.
- When must you request ESL +30? :: Before you register for the exam.

## Sources

- [Exam guide for DVA-C03](https://docs.aws.amazon.com/aws-certification/latest/developer-associate-03/developer-associate-03.html)
- [AWS Certified Developer – Associate](https://aws.amazon.com/certification/certified-developer-associate/)
- [AWS Certification: before testing](https://aws.amazon.com/certification/policies/before-testing/)
