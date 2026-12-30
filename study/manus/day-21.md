# Day 21: Week 3 deployment review

**Domain:** Testing and Deployment (22%)

No new services today. You answer 50 deployment questions, sit your first full timed test, and rebuild a deployment from an empty file. The timed test matters most, because it shows how you work under pressure as well as what you know.

## Objectives

- [ ] Complete 50 testing and deployment questions and score at least 70%
- [ ] Finish a 65-question mixed test in 130 minutes, and score at least 70%
- [ ] Give every miss one of four causes
- [ ] Rebuild an infrastructure-as-code deployment without a tutorial
- [ ] Choose a deployment strategy from one sentence of a scenario

## Plan for the day

```flow
**50 questions** on testing and deployment, without notes
**A real break**, away from the screen
**65 mixed questions** in one sitting, with a 130-minute timer
**Sort every miss** into one of four causes
**Rebuild** the deployment from an empty folder
```

If that is too much for one day, move the rebuild to tomorrow morning. Don't split the timed test. Two halves don't train your concentration.

### Pace for the timed test

| Time used | Question you should have reached |
| --- | --- |
| 30 minutes | 17 |
| 60 minutes | 34 |
| 90 minutes | 51 |
| 110 minutes | 65, the end of the first pass |
| 130 minutes | All marked questions checked |

This pace is about 1 minute 45 seconds a question. It leaves 20 minutes for the questions you marked. If a question takes more than two and a half minutes, choose your best answer, mark it and move on. A blank answer is always wrong, and a guess costs nothing.

### Four causes of a miss

| Cause | How you recognise it | What to do |
| --- | --- | --- |
| **Knowledge** | You didn't know the fact, or mixed up two services | Make a flashcard, and repeat the lab for that topic |
| **Wording** | You knew the topic, but missed a word such as LEAST, FIRST or "without changing code" | Write down the word. Say the requirement in your own words before you read the options |
| **Calculation** | The method was right and the number was wrong | Do five more of the same kind on paper |
| **Time management** | You rushed, or never came back to it | Practise the first pass, and mark questions earlier |

Mark correct guesses too. A lucky answer is a knowledge gap that hasn't cost you a point yet.

## Week 3 in short

### Which deployment strategy?

| The scenario says | Choose |
| --- | --- |
| "Test with 10% of users first, then the rest" | Canary |
| "Shift traffic in equal steps" | Linear |
| "Two full environments, and switch back at once" | Blue/green |
| "Replace a few tasks at a time, without extra infrastructure" | Rolling |
| "Fastest, and a short outage is fine" | All at once |
| "Release the code now, turn the feature on later" | Feature flag in AWS AppConfig |

### Which tool?

| Need | Choose |
| --- | --- |
| Build, test and package code | CodeBuild, with `buildspec.yml` |
| Shift traffic and roll back | CodeDeploy, with an AppSpec file |
| Connect source, build and deployment | CodePipeline |
| Keep private packages | CodeArtifact |
| Keep container images | Amazon ECR |
| Define serverless resources in few lines | AWS SAM |
| Define infrastructure in a programming language | AWS CDK |

### What happens when it fails?

| Failure | What AWS does | What you check first |
| --- | --- | --- |
| A stack creation fails | Rolls back, and deletes what it created | The **first** failed event, not the last |
| A stack update fails | Returns to the last working state | The first failed event |
| The rollback fails too | `UPDATE_ROLLBACK_FAILED` | Correct the cause, then continue the rollback |
| A CodeDeploy alarm goes off | Deploys the last good revision again, as a **new** deployment | The alarm's metric |
| An ECS deployment never becomes healthy | Goes on trying, unless the **circuit breaker** is on | Stopped tasks and service events |
| A pipeline stage fails | Stops there. Later stages don't start | The log of the failed action |

### Numbers worth practising

| Question | Method |
| --- | --- |
| How many tasks run during a rolling update? | Desired count × minimum and maximum percent. With 4 tasks, 50% and 200%, that is between 2 and 8 |
| How long does a canary take? | `Canary10Percent5Minutes`: 10% at once, and the other 90% after 5 minutes |
| How long does a linear release take? | `Linear10PercentEvery1Minute`: ten steps of 10%, with 9 waits between them, so about 9 minutes |
| How much concurrency does a function need? | Requests per second × average duration in seconds. 200 × 0.3 = 60 |
| How many write units for a 2.5 KB item? | Round up to the next 1 KB: 3 units for each write |
| How many read units for a 6 KB item? | Round up to the next 4 KB: 2 units if strongly consistent, 1 if eventually consistent |

## Exam traps and keywords

Cover the right column and test yourself.

| If you see | Think |
| --- | --- |
| "Preview what an update will change" | Change set |
| "Someone changed the resource by hand" | Drift detection |
| "Keep the database when the stack is deleted" | `DeletionPolicy: Retain`, or `Snapshot` |
| "Validate the new version before it gets any traffic" | `BeforeAllowTraffic` hook |
| "Deploy the same image to test and production" | Build once, then promote the same artifact |
| "A person must confirm the release" | Manual approval action |
| "Tests without calling AWS" | Mock or stub the SDK |

- **Trap: `latest` as an image tag in production.** You can't tell what is running, or roll back reliably. Use a unique tag or a digest.
- **Trap: a second build for production.** It can contain different dependencies. Promote the tested artifact.
- **Trap: an approval step finds errors after the release.** It happens before. Only alarms see what happens afterwards.
- **Trap: a new Lambda version receives traffic by itself.** The alias must point to it.

## Hands-on lab

Rebuild your Day 16 deployment from an **empty folder**. Close every tutorial. The official resource reference is allowed, because you may use it at work too. Set a timer for 90 minutes.

> **Cost:** a small serverless stack costs almost nothing at this scale. Delete it at the end.

- [ ] Write a template with one function, one API, one table and a parameter for the environment name.
- [ ] Give the function access to that one table only.
- [ ] Add an alias with a gradual deployment and an error alarm.
- [ ] Validate the template, then create a **change set** and read it before you run it.
- [ ] Deploy the same template twice, as `test` and `prod`. Nothing in it may be fixed to one environment.
- [ ] Break an update on purpose, for example with an invalid memory size. Find the first failed event, and explain it aloud.
- [ ] Change one setting by hand in the console, then find it with drift detection.
- [ ] Release a version that fails, and watch the alarm bring back the old one.
- [ ] Write down every line that you had to look up. That list is tomorrow's warm-up.
- [ ] Delete both stacks. Check for anything kept by a `Retain` policy.

### Finish

- [ ] Run `/mock-exam 50 testing and deployment` in Claude Code.
- [ ] Run `/mock-exam full` for the 65-question test, and start your own 130-minute timer.
- [ ] Add every miss and every guess to your error log, with one of the four causes.
- [ ] Count the causes. The biggest group decides what you practise first this week.
- [ ] Under 70% on either test? Before Day 23, repeat the two weakest topics. Don't sit another full test yet.

## Flashcards

- How much time do you have for each question? :: Two minutes on average: 130 minutes for 65 questions.
- What are the four causes of a miss? :: Knowledge, wording, calculation and time management.
- What shows what an update will change? :: A change set.
- What finds changes made outside CloudFormation? :: Drift detection.
- Which event do you read first when a stack fails? :: The first failed event. Later ones are often only results of it.
- How does CodeDeploy roll back? :: It deploys the last good revision again, as a new deployment.
- What does `Canary10Percent5Minutes` do? :: It moves 10% of traffic at once, and the rest after 5 minutes.
- Which strategy moves traffic in equal steps? :: Linear.
- What stops an ECS deployment that never becomes healthy? :: The deployment circuit breaker, or an alarm.
- Why build once and deploy many times? :: Production then runs exactly what you tested.
- Which hook runs before a new version gets traffic? :: `BeforeAllowTraffic`
- How do you estimate Lambda concurrency? :: Requests per second × average duration in seconds.

## Sources

- [Exam guide for DVA-C03](https://docs.aws.amazon.com/aws-certification/latest/developer-associate-03/developer-associate-03.html)
- [Exam guide: testing and deployment domain](https://docs.aws.amazon.com/aws-certification/latest/developer-associate-03/developer-associate-03-domain3.html)
- [Redeploy and roll back with CodeDeploy](https://docs.aws.amazon.com/codedeploy/latest/userguide/deployments-rollback-and-redeploy.html)
- [Troubleshooting CloudFormation](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/troubleshooting.html)
- [Detecting drift](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/using-cfn-stack-drift.html)
- [Understanding Lambda concurrency](https://docs.aws.amazon.com/lambda/latest/dg/lambda-concurrency.html)
