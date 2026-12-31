# Exam strategy: questions, time and the last days

**Sources:** manus/day-29.md, manus/day-01.md, manus/day-30.md

## Several answers work

- **65** questions in **130** minutes
- Pass mark: **720**, on a scale of 100 to 1,000
- An empty answer is **wrong**, so always guess

### Narration

You read a question. Option A would work. So would option C. Now what?
That's the real difficulty of this exam. It rarely asks what's possible. It asks what's best, for one particular situation.
+ You have about two minutes for each question. That's comfortable, as long as no single question takes ten.
+ Only your total counts. You can be weak in one domain, and still pass.
+ And there's no penalty for guessing. So never leave a question empty.

## Five steps for every question

```flow
Read the **last sentence** first
Find the **deciding words** in the story
Think of **your own answer**
**Cross out** what breaks a requirement
Choose the one that meets **every** requirement
```

### Narration

Under pressure, people read from top to bottom, get lost in the story, and pick the first option that sounds right. Use a fixed method instead.
+ Start at the end. The last sentence tells you what they want. Now you know what to look for.
+ Then read the story, and mark the words that limit you.
+ Before you look at the options, answer it yourself. If your answer is in the list, that's a very good sign.
+ Cross out everything that breaks a rule in the text.
+ And if two are left, compare them against each requirement, one by one.

## The words that decide

| If you read | Cross out |
| --- | --- |
| **Least operational overhead** | Your own servers, manual steps |
| **Most secure** | Long-term keys, wildcards |
| **Without changing code** | A new SDK, another database |
| **Immediately after the write** | Eventually consistent reads |
| **Near real time** | A job that runs once an hour |

### Narration

Certain words aren't decoration. Each one removes answers.
+ Least operational overhead means that they want less for you to look after. Your own server is out, even if it would work perfectly.
+ Most secure removes access keys, and any policy with a star where a name would do.
+ Without changing application code means that you may only change settings or infrastructure.
+ Immediately after the write means that slightly old data isn't good enough. A global index in DynamoDB is out, too.
+ And near real time removes anything that waits for the next hour.

## Let's try one together

> A small team stores uploads in S3. Each file must be checked **soon after** it arrives. The team wants the **least operational overhead**.

- A server that looks for new files every minute
- A container that lists the bucket every hour
- An S3 event that starts a Lambda function

### Narration

Let's use the method on a short example.
+ What do they want? A check for each new file. And the deciding words are soon after, and least operational overhead. My own answer would be, let S3 tell us when a file arrives.
+ The first option works. But somebody has to look after that server, and it asks again and again, even when nothing is new. Cross it out.
+ The second is too slow, because the file could wait for an hour. Cross it out.
+ The third runs only when a file arrives, and there's no server.
Did you notice? We didn't need any secret knowledge. The text itself removed two of the options.

## Question 1

**Domain:** Development with AWS Services
**Topic:** Deciding words

An application writes a customer's new address to DynamoDB. The next page must show the new address immediately after the write. The solution must be simple.

Which option fits BEST?

- A. Read the address from a global secondary index
- B. Read the address with a strongly consistent `GetItem`
- C. Read the address through DAX with default settings
- D. Read the address with a `Scan` and a filter expression

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The deciding words are "immediately after the write", and a strongly consistent read of the table shows every earlier successful write. A global secondary index is always eventually consistent, and a cached read can be old. A scan reads the whole table to find one item, and is eventually consistent by default.

</details>

## Usual suspects

- A **key** in the code
- **`"Action": "*"`** for a small task
- **Polling**, where an event exists
- **A longer timeout**, when the cause is elsewhere

### Narration

Some options are wrong so often that they deserve extra suspicion.
+ An access key in the code, or on a server. There's nearly always a role that does it better.
+ A policy that allows everything, just to read one table.
+ A program that keeps asking, is there anything new? Usually, a service could tell you.
+ And a longer timeout. It makes the error come later, but it rarely removes the cause.
Watch out for the opposite as well. The most complicated answer isn't the most professional one. A managed service in one step often wins.

## Down to two

- Which **word** in the question haven't you used?
- Does one meet the requirement only **partly**?
- Both work? Take the one with **less to operate**
- Still unsure? **Choose, mark, move on**

### Narration

You've crossed out two options, and the other two both look good. Don't stare at them.
+ Go back to the question. There's often a word that you haven't used yet, and it's there for a reason.
+ Then check for half solutions. One option may solve the speed, but not the security.
+ If both really work, take the one with less to look after, unless the question asks for something else.
+ And if you still can't decide, choose one, mark it, and go on.
Be careful with, but what if. If it isn't in the text, it isn't part of the question. And when it says, select two, both must be right. There's no half point.

## Your clock

| At question | Time used, at most |
| --- | --- |
| **16** | 25 minutes |
| **32** | 50 minutes |
| **48** | 75 minutes |
| **65** | 100 minutes |

### Narration

You don't need to look at the clock after each question. Four checkpoints are enough.
+ After sixteen questions, about twenty-five minutes should be gone.
+ Halfway through, fifty.
+ When you reach question forty-eight, seventy-five minutes at most.
+ And you reach the end with half an hour left, for the questions that you marked.
If you're more than ten minutes behind, give the next long questions your best guess, and mark them. When you come back, change an answer only if you have a reason. And if a question seems very strange, stay calm. Fifteen of the sixty-five don't count, and nobody tells you which.

## Question 2

**Domain:** Security
**Topic:** Comparing two good answers

A Lambda function needs a database password that must be replaced automatically every month. The team wants the LEAST operational overhead.

Which option meets every requirement?

- A. Keep it in AWS Secrets Manager, and turn on rotation
- B. Keep it in Parameter Store, and rotate it with your own scheduled function
- C. Keep it in an environment variable, and change it by hand each month
- D. Keep it in the function's code, and release a new version each month

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Secrets Manager has rotation built in, so there is little to look after. Rotation with your own function can work, but you have to write and operate it, and that breaks "least operational overhead". Changing it by hand isn't automatic, and a password never belongs in code.

</details>

## Are you ready?

| Practice results | Decision |
| --- | --- |
| **80%** twice, every domain at least 70% | Take the exam |
| **80%**, but one domain is lower | Repair that domain |
| **75 to 79%** | Real gaps? Move the date |
| **Under 75%** | Move it by a week or two |

### Narration

How do you know that you're ready? Not by feeling. Take two different practice tests, with exact timing.
+ If you reach eighty percent in both, and no domain is far behind, go.
+ If just one domain is weak, spend a morning on that one.
+ In the grey area, look at your mistakes. Were they careless, or do you really have gaps?
+ And if you're lower than that, move the date. It's free until twenty-four hours before. After a failed attempt, you wait fourteen days, and pay again.
After each practice test, write down why you missed a question. I got it wrong teaches you nothing. I forgot that both accounts must allow it, does.

## The last day

- **Nothing new**, and no full practice test
- **ID and appointment:** same name, right time zone
- **Online:** system test, clear desk, no breaks
- Stop **six hours** before, then **sleep**

### Narration

And then it's the last day. The best thing you can do is less.
+ Go through your own notes and your error log, for two hours at most. One more service now only confuses what you already know. And a bad practice result costs you confidence.
+ Check that the name on your ID is the same as in your certification account. Many lost appointments could have been avoided the day before.
+ If you take the exam at home, run the system test on the same computer and the same network. Clear your desk, and remember that you can't take a break.
+ Six hours before the exam, close everything. Eat, take a walk, and sleep.

## Question 3

**Domain:** Troubleshooting and Optimization
**Topic:** Cause or symptom

A REST API returns 504 for a report that takes a Lambda function two minutes. Clients don't need the report at once, and the function itself finishes without errors.

Which option removes the cause?

- A. Raise the Lambda function's timeout to 10 minutes
- B. Ask the clients to send the request again after a 504
- C. Give the function's role more permissions in API Gateway
- D. Queue the work in SQS, and answer the client with 202

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** API Gateway stops waiting long before two minutes, so the work has to continue without the client's connection. The function already finishes, so its own timeout isn't the limit. Repeating the request starts the same slow work again, and permissions don't affect how long API Gateway waits.

</details>

## Recap

- **Last sentence** first, options last
- **Deciding words** remove answers
- Stuck? **Choose, mark, move on**
- The last day is for **rest**

### Narration

Here's your plan for exam day.
+ Find out what's asked, before you read the options.
+ Let the words in the text do the work.
+ Don't fight with one question while others are waiting. A hard one says nothing about the next.
+ And arrive rested.
You've built things, broken them, and repaired them. That's exactly what this exam is about. Trust it, take a breath, and read the last sentence first.
