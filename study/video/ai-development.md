# AI-assisted development and optimisation

**Sources:** manus/day-26.md

## A very confident colleague

- It **suggests**
- You **check**
- You stay **responsible**

### Narration

Imagine a new colleague. This person writes code in seconds, never gets tired, and is always sure of being right. Even when it's wrong.
That's what working with an AI tool is like.
+ It can write a function, a test or a policy, faster than you can type.
+ But it can't know whether that's what your customer needs. You have to check.
+ And if you accept it, it's your code. Nobody will ask the tool to explain the incident.
The exam asks about this in three of its four domains. And nearly every right answer has the same attitude. AI suggests, and a developer decides.

## Use it, or build it?

| In the exam | Not in the exam |
| --- | --- |
| **Review** and refactor generated code | Choose a foundation model |
| Generate **tests**, and analyse the results | Engineer prompts |
| Use AI in a **pipeline** | Design a RAG architecture |
| Let AI help you **find errors** | Train a model |

### Narration

Let's draw a line first, because it saves you work. Do you use the tool for your own job, or do you build an AI system for others? For this topic, only the first matters.
+ You should be able to judge code that a tool wrote. But you don't have to choose the model behind it.
+ You should know what generated tests are worth.
+ You should know where AI helps in a release, and where it mustn't decide.
+ And you should know how it helps you to find a fault.
So if one option designs a large AI platform for a small daily task, be suspicious. It's nearly always too much.

## Which tool for which job?

| Job | Tool |
| --- | --- |
| Write, explain and test code | **Kiro** |
| Find the cause of an **alarm** | **CloudWatch investigations**, AWS Ops Agent |
| Write a **log query** from a sentence | **CloudWatch Logs Insights** |
| Find the right **memory size** | **AWS Compute Optimizer** |
| Find slow **lines of code** | **Amazon CodeGuru Profiler** |

### Narration

AWS has several of these helpers. The names change often, so remember the job, and not just the name.
+ Kiro is where you write code. It can agree on the requirements with you first, before it writes a single line.
+ When an alarm goes off, an investigation collects metrics, logs and recent changes, and suggests a cause.
+ If you don't know the query language, describe what you want in a sentence.
+ Compute Optimizer looks at how you've used a function in the past, and recommends a size.
+ And the profiler goes deeper. It shows which lines in Java or Python cost the most time.
Older questions may say Amazon Q Developer. AWS is ending support for its editor plugins, and points to Kiro.

## Question 1

**Domain:** Troubleshooting and Optimization
**Topic:** Choosing a tool

A company has 80 Lambda functions that have been running for months. The team wants recommendations for their memory size, based on past use, with the LEAST effort.

Which service should the team use?

- A. Amazon CodeGuru Profiler
- B. AWS Compute Optimizer
- C. CloudWatch investigations
- D. AWS CodeBuild

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Compute Optimizer uses data from the past to recommend the size of functions and instances. The profiler finds expensive lines inside Java and Python code. Investigations help to find the cause of a problem, and CodeBuild builds and tests code.

</details>

## It runs, but is it right?

```python
# Requirement: free delivery for orders
# of 50 dollars or more

def delivery_fee(total):
    if total > 50:
        return 0
    return 8
```

- **Exactly 50** dollars: the customer pays, and shouldn't
- Nothing says what happens to a **negative** total

### Narration

Here's a suggestion from a tool. It's short, clean, and easy to read. Would you accept it?
+ Read the requirement again, slowly. Orders of fifty dollars or more. Now look at the comparison.
+ The code says more than fifty. So an order of exactly fifty dollars pays for delivery. It's one missing character, and a lot of annoyed customers.
+ And what about an impossible total, below zero? The code doesn't complain. It just charges eight dollars.
This is the most common kind of mistake. The code solves a problem that's almost yours. So compare it with the requirement, line by line. Limits, rounding and errors are the places to look first.

## The review checklist

| Check | Typical mistake |
| --- | --- |
| **Permissions** | `dynamodb:*` on every table |
| **Secrets** | A key in a test or an example file |
| **Packages** | Old, vulnerable, or **invented** |
| **AWS facts** | A parameter that doesn't exist |
| **Errors** | An empty `except`, or endless retries |

### Narration

After the requirement, go through the same short list each time.
+ Tools like broad permissions, because then everything works. If the function reads one table, allow it to read one table.
+ Look for keys, also in the tests. People forget those.
+ Packages are the strangest case. A tool can recommend a library that doesn't exist. Attackers know this. They publish harmful code under exactly that name, and wait for someone to install it. So check that it's real, who made it, and whether it has known weaknesses.
+ Tools also invent settings, or remember old limits. The documentation decides.
+ And look at what happens when something fails. Silence isn't error handling.

## Question 2

**Domain:** Security
**Topic:** Suggested packages

An AI assistant's code imports a library that nobody in the team knows. The assistant says that it is popular and safe.

What should the developer do BEFORE installing it?

- A. Install it on a test server, and see whether the code runs
- B. Ask the assistant for a second library with the same functions
- C. Copy the library's name into the approved list, and install it
- D. Check that it exists, who publishes it, and its known vulnerabilities

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Assistants can invent package names, and attackers publish harmful code under such names. Installing the package anywhere already runs that risk. A second suggestion has the same weakness, and an approved list is worth nothing if names are added without a check.

</details>

## What you give away

- No **secrets**, customer data or production logs
- Only tools that your **company allows**
- An agent gets its **own narrow role**

### Narration

Until now, we've checked what comes out. What goes in matters just as much.
+ It's late, something's broken, and it's tempting to paste the whole production log into a public chat. But there are customers in that log. That's a data leak, even with the best intentions.
+ Use approved tools, and find out whether your text may be used to improve them.
+ And if the tool can act, and not only talk, don't lend it your administrator rights. Give it a role of its own, with very little in it, and without write access to production.
Remember that an agent also reads things from outside, such as a web page. There may be instructions hidden in there. A narrow role limits the damage.

## The test turns red

```flow
A **regression test** fails after a change
The tool offers to change the **expected value**
**Stop:** what does the **requirement** say?
Correct the **code**, and keep the test
```

### Narration

A regression test makes sure that an old mistake doesn't come back. Now one of them fails, and you ask your tool for help.
+ The test expects a delivery fee of zero, and the code returns eight.
+ The tool has a quick idea. Let's expect eight. And the test is green again.
+ But nothing's been repaired. The alarm bell was taken off the wall.
+ Only the requirement can tell you which side is wrong. Here, it's the code.
Let AI group a hundred failures, and suggest what they have in common. It's very good at that. But the expected result belongs to people.

## AI in a release

```flow
**AI** reads the change, and sums up the risk
**Fixed checks** decide: tests, scans, policy rules
A **person** approves production
A **CloudWatch alarm** triggers the rollback
```

### Narration

So where does AI fit in your pipeline?
+ At the beginning, it's a fast reader. It can summarise a large change, and point at the risky parts.
+ But fixed checks decide. A security scanner finds a known pattern every time, and not just on good days. AI finds other things, so use both.
+ For production, a person says yes.
+ And the rollback needs a clear limit. If errors rise above a number, go back. Don't ask a model for its opinion while customers are waiting.
Afterwards, AI can compare the logs from before and after, and explain what happened.

## A suggestion is a hypothesis

```flow
AI says: the **memory** is too low
You ask: which **metric** shows that?
You change **one thing**, and measure again
**Better:** keep it | **No change:** take it back
```

### Narration

It's the same when AI looks for the cause of a problem. Treat its answer like the first idea of a colleague.
+ It says that your function needs more memory. Maybe.
+ Ask for the evidence. Which number, which log line, which change?
+ If that sounds reasonable, change one thing, in a test environment. Measure before, and measure after.
+ If it's faster, good. If it isn't, take it back.
Never change three things at once. You wouldn't know which one helped, or which one hurt.

## Question 3

**Domain:** Testing and Deployment
**Topic:** Failing regression tests

After a refactoring, a regression test fails. An AI tool proposes a change that makes the pipeline green by replacing the test's expected value. The requirement hasn't changed.

What should the developer do?

- A. Reject the proposal, and correct the code that was refactored
- B. Accept the proposal, because the pipeline is green again
- C. Delete the test, because the code has a new structure
- D. Accept the proposal, and raise the required coverage

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** A refactoring must not change behaviour, and the requirement is the same, so the expected value is still right and the code is wrong. Changing or deleting the test hides the error. Coverage counts the lines that ran, and doesn't show whether the result is correct.

</details>

## Recap

- Compare with the **requirement** first
- Then: **permissions, secrets, packages**
- **Fixed checks** and people release
- AI's answer needs **evidence**

### Narration

Back to your confident colleague. You can work together very well, if you keep four habits.
+ Ask what was really required.
+ Check the permissions, the secrets, and every new package.
+ Let rules and people decide about production.
+ And ask for evidence, before you change anything.
In the lab, you get a function with perfect test coverage, and four mistakes. See whether you can find them all before the tests do.
