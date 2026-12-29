# Day 18: CodePipeline and CodeDeploy

**Domain:** Testing and Deployment (22%)

A build gives you a package. Now it has to reach users without anyone noticing, and to disappear just as quietly if it is bad. CodePipeline decides **when** each step happens, and CodeDeploy decides **how** the traffic moves.

## Objectives

- [ ] Describe stages, actions, artifacts and transitions in a pipeline
- [ ] Add a manual approval, and say what happens if nobody answers
- [ ] Choose between all-at-once, rolling, blue/green, canary and linear
- [ ] Read an AppSpec file for EC2, Lambda and Amazon ECS
- [ ] Roll back automatically with an alarm
- [ ] Release a Lambda function gradually with AWS SAM

## Core concepts

### AWS CodePipeline

| Word | Meaning |
| --- | --- |
| **Stage** | A step such as Source, Build, Test or Production. It works on one execution at a time. |
| **Action** | A task in a stage: run CodeBuild, deploy a stack, wait for approval. Actions can run in order or in parallel. |
| **Artifact** | Files that go from one action to the next, stored in an **S3 bucket** and encrypted |
| **Transition** | The link between two stages. Disable it to hold releases back. |
| **Execution** | One run, for one change |

- In the default mode, **superseded**, a newer execution may overtake one that is waiting. **Queued** and **parallel** need a V2 pipeline.
- **V2** pipelines also have triggers for Git tags, branches and pull requests, and pipeline variables.
- If an action fails, the stage fails and the execution stops. You can **retry** the stage, or **roll it back** to the last successful execution. You can also set the stage to roll back by itself.
- The history shows each execution, its commit and its result.

### Manual approval

```flow
The pipeline reaches the approval action and **waits**
Amazon SNS can tell the reviewers
Approved: the next action starts | Rejected, or **no answer within 7 days**: the action **fails**
```

A reviewer needs the permission `codepipeline:PutApprovalResult`. Limit it to the approval action's ARN.

### Deployment strategies

| Strategy | How it works | Extra capacity | Way back |
| --- | --- | --- | --- |
| **All at once** | Everything changes together | None | Deploy the old version again |
| **Rolling** | A few servers or tasks at a time | Little or none | Slow: roll through again |
| **Blue/green** | The new version starts beside the old one, then traffic switches | Double, for a while | **Fast**: switch back |
| **Canary** | A small share first, such as 10%, then all the rest | Depends on the platform | Fast |
| **Linear** | Equal steps, such as 10% each minute | Depends on the platform | Fast |

**Canary has two steps, linear has many equal ones.** That is the whole difference.

### AWS CodeDeploy

| | EC2 or on-premises | AWS Lambda | Amazon ECS |
| --- | --- | --- | --- |
| Needs | The **CodeDeploy agent** on each server | A function **alias** | A load balancer with two target groups |
| Strategies | In place or blue/green | Blue/green, by moving the alias's traffic | Blue/green |
| Configurations | `AllAtOnce`, `HalfAtATime`, `OneAtATime` | Canary, linear, all at once | Canary, linear, all at once |
| AppSpec names | Files to copy, and scripts | Function, alias, versions | Task definition, container, port |

A name such as `CodeDeployDefault.LambdaCanary10Percent5Minutes` explains itself: 10% now, and the rest after 5 minutes. The default for EC2 is `OneAtATime`.

Amazon ECS can now do blue/green, canary and linear deployments **by itself**, without CodeDeploy. For the exam, know both.

### The AppSpec file and its hooks

The AppSpec file must be called **`appspec.yml`** for EC2, and be in the root of the bundle. Hooks run your checks at fixed moments:

| Platform | Hooks in order |
| --- | --- |
| EC2, in place | `ApplicationStop`, `BeforeInstall`, `AfterInstall`, `ApplicationStart`, `ValidateService` |
| Lambda | `BeforeAllowTraffic`, `AfterAllowTraffic` |
| ECS | `BeforeInstall`, `AfterInstall`, `AfterAllowTestTraffic`, `BeforeAllowTraffic`, `AfterAllowTraffic` |

- On EC2, a hook is a **script** on the server. On Lambda and ECS, it is a **Lambda function**.
- A hook function must report back with `PutLifecycleEventHookExecutionStatus`. Without an answer within one hour, the deployment fails.
- The first `ApplicationStop` on a server doesn't run, because it comes from the **previous** version's bundle.

```yaml
version: 0.0
os: linux
files:
  - source: /app
    destination: /opt/orders
hooks:
  ApplicationStop:
    - location: scripts/stop.sh
      timeout: 30
  ApplicationStart:
    - location: scripts/start.sh
      timeout: 60
  ValidateService:
    - location: scripts/check_health.sh
      timeout: 60
```

### Alarms and rollback

CodeDeploy can roll back when a deployment **fails** or when a **CloudWatch alarm** goes off.

- A rollback is a **new deployment** of the last good version, with its own ID.
- Choose alarms that users would feel: errors, latency, failed orders. An alarm that is always on blocks every release.
- A rollback restores code, **not data**. Change the database in steps that both versions understand.

In a CloudFormation stack, **rollback triggers** do the same: if an alarm goes off during the update, the stack goes back.

## Exam traps and keywords

| If you see | Think |
| --- | --- |
| "10% of traffic, then the rest" | Canary |
| "10% more every 3 minutes" | Linear |
| "Fastest rollback, extra cost is fine" | Blue/green |
| "No additional servers" | In place or rolling |
| "A person must agree before production" | Manual approval action |
| "Return automatically when errors rise" | CloudWatch alarm in the deployment group |
| "Run a check before users get the new function" | `BeforeAllowTraffic` hook |
| "CodeDeploy can't reach the EC2 instance" | The agent, or the instance profile |

- **Trap: `buildspec.yml` for deployment steps.** CodeBuild uses the buildspec, and CodeDeploy uses the AppSpec.
- **Trap: canary on `$LATEST`.** Traffic shifting needs an alias and published versions.
- **Trap: an unanswered approval waits forever.** It fails after 7 days.
- **Trap: a rollback also undoes database changes.** It doesn't.

## Hands-on lab

The deployments cost close to nothing. A pipeline has a small monthly or per-minute charge, so delete it afterwards.

### Part 1: a gradual release

- [ ] In the template from Day 16, add this to the properties of `CreateNote`:

```yaml
      AutoPublishAlias: live
      DeploymentPreference:
        Type: Canary10Percent5Minutes
        Alarms:
          - !Ref ReleaseAlarm
```

- [ ] Add an alarm for the alias `live` to `Resources`:

```yaml
  ReleaseAlarm:
    Type: AWS::CloudWatch::Alarm
    Properties:
      Namespace: AWS/Lambda
      MetricName: Errors
      Dimensions:
        - { Name: FunctionName, Value: !Ref CreateNote }
        - { Name: Resource, Value: !Sub "${CreateNote}:live" }
      Statistic: Sum
      Period: 60
      EvaluationPeriods: 1
      Threshold: 0
      ComparisonOperator: GreaterThanThreshold
      TreatMissingData: notBreaching
```

- [ ] Deploy twice: once to create the alias, then again with a harmless change in `app.py`. During the second deployment, open CodeDeploy and watch 10% become 100% after 5 minutes.
- [ ] Now release a mistake: add `raise RuntimeError("bad release")` as the first line of the handler. During the deployment, send a request every second:

```bash
for i in $(seq 1 240); do
  curl -s -o /dev/null -w '%{http_code}\n' -X POST "YOUR_URL" -d '{"text": "test"}'
  sleep 1
done
```

- [ ] About one request in ten fails. Then the alarm goes off, CodeDeploy moves all traffic back, and the stack reports `UPDATE_ROLLBACK_COMPLETE`.

### Part 2: a pipeline

- [ ] Create a pipeline in the console: the **source** is the versioned bucket from Day 17 or a Git repository, and the **build** is your CodeBuild project.
- [ ] Add a **deploy** action with CloudFormation. It creates or replaces a change set from `packaged.yaml`, with `CAPABILITY_IAM` and `CAPABILITY_AUTO_EXPAND`.
- [ ] Add a **manual approval**, then an action that executes the change set. The reviewer can now read the change before it happens.
- [ ] Push a change. Reject it once, approve it once, and compare both executions in the history.
- [ ] Clean up: delete the pipeline, build project, stack, roles, log groups, and the buckets for source and artifacts.

## Flashcards

- What does CodePipeline store artifacts in? :: An S3 bucket.
- What happens to a manual approval without an answer? :: It fails after 7 days.
- What is the difference between canary and linear? :: Canary has two steps. Linear has many equal steps.
- Which strategy has the fastest way back? :: Blue/green, because the old version is still running.
- What does CodeDeploy need on an EC2 instance? :: The CodeDeploy agent.
- What does CodeDeploy shift for a Lambda function? :: The traffic of an alias, between two versions.
- Which hooks exist for Lambda deployments? :: `BeforeAllowTraffic` and `AfterAllowTraffic`.
- Which hook runs last on EC2? :: `ValidateService`
- What can start an automatic rollback in CodeDeploy? :: A failed deployment or a CloudWatch alarm.
- What is a rollback in CodeDeploy, technically? :: A new deployment of the last good version.
- Which SAM properties give gradual releases? :: `AutoPublishAlias` and `DeploymentPreference`.
- How do you hold back releases to production for a day? :: Disable the transition into that stage.

## Sources

- [CodePipeline concepts](https://docs.aws.amazon.com/codepipeline/latest/userguide/concepts.html)
- [Manual approvals](https://docs.aws.amazon.com/codepipeline/latest/userguide/approvals.html)
- [Execution modes](https://docs.aws.amazon.com/codepipeline/latest/userguide/concepts-how-it-works.html)
- [Stage rollback](https://docs.aws.amazon.com/codepipeline/latest/userguide/stage-rollback.html)
- [Deployment configurations](https://docs.aws.amazon.com/codedeploy/latest/userguide/deployment-configurations.html)
- [AppSpec hooks](https://docs.aws.amazon.com/codedeploy/latest/userguide/reference-appspec-file-structure-hooks.html)
- [CodeDeploy rollbacks](https://docs.aws.amazon.com/codedeploy/latest/userguide/deployments-rollback-and-redeploy.html)
- [Gradual deployments with AWS SAM](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/automating-updates-to-serverless-apps.html)
- [Blue/green deployments in Amazon ECS](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/deployment-type-blue-green.html)

## Question 1

**Domain:** Testing and Deployment
**Topic:** Deployment strategies

A new version of a Lambda function should receive 10% of the traffic for 10 minutes. If no alarm goes off, it should then receive all traffic.

Which deployment configuration should the developer choose?

- A. `CodeDeployDefault.LambdaCanary10Percent10Minutes`
- B. `CodeDeployDefault.LambdaLinear10PercentEvery10Minutes`
- C. `CodeDeployDefault.LambdaAllAtOnce`
- D. `CodeDeployDefault.OneAtATime`

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Canary moves a small share first, and then everything after the waiting time. The linear configuration adds 10% every 10 minutes, so it takes far longer. All at once has no trial period. The last configuration is for EC2 instances.

</details>

## Question 2

**Domain:** Testing and Deployment
**Topic:** Automatic rollback

After a release, a function's error rate rises. The team notices it 40 minutes later. It uses AWS SAM and wants releases to go back without a person.

What should the developer add?

- A. A larger memory size for the function
- B. A manual approval before the deployment
- C. A gradual `DeploymentPreference` with a CloudWatch alarm on errors
- D. A dead-letter queue for the function

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** CodeDeploy watches the alarm while it shifts traffic, and moves everything back when the alarm goes off. More memory doesn't correct faulty code. An approval happens before the release and can't see its errors. A dead-letter queue keeps failed asynchronous events.

</details>

## Question 3

**Domain:** Testing and Deployment
**Topic:** Lifecycle hooks

Before users reach a new version of a Lambda function, a script must call the version and check its answer. If the check fails, the release must stop.

Where does this check belong?

- A. In the `post_build` phase of the buildspec
- B. In the `ApplicationStart` hook
- C. In the `AfterAllowTraffic` hook
- D. In the `BeforeAllowTraffic` hook

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** This hook runs after the version is published and before it gets traffic, and a failure stops the deployment. In the build phase, the version isn't deployed yet. The second option exists for EC2 deployments only. The third runs when users already have the new version.

</details>

## Question 4

**Domain:** Testing and Deployment
**Topic:** Manual approvals

A pipeline deploys to a test environment and then to production. A manager must agree to each production release after looking at the test environment.

What is the SIMPLEST solution?

- A. Two pipelines, where the manager starts the second one with an access key
- B. A manual approval action between the two deployments, with an Amazon SNS notification
- C. A Lambda function that sends an email and waits for 15 minutes
- D. A disabled transition that a developer enables after a phone call

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The approval action pauses the pipeline, tells the manager, and records who decided. Access keys for a manager are a risk, and two pipelines are harder to follow. A function can't wait longer than its timeout. A transition works, but it doesn't record the manager's decision.

</details>

## Question 5

**Domain:** Troubleshooting and Optimization
**Topic:** CodeDeploy on EC2

CodeDeploy deploys an application in place to four EC2 instances. The deployment waits, then fails on a new instance before any hook has run. The other instances work.

Which TWO causes are likely? (Select TWO.)

- A. The CodeDeploy agent isn't installed or running on the instance
- B. The function alias is missing
- C. The instance profile doesn't allow the instance to read the bundle from S3
- D. The buildspec has no `post_build` phase
- E. The task definition has the wrong port

<details>
<summary>Answer</summary>

**Answer:** A, C

**Explanation:** The agent runs the deployment on the server, and it downloads the bundle with the instance's role. Without either, no hook can start. An alias belongs to Lambda deployments and a task definition to Amazon ECS. The buildspec was used earlier, in the build.

</details>
