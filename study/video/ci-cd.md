# CI/CD: CodeBuild, CodePipeline and CodeDeploy

**Sources:** manus/day-17.md, manus/day-18.md, gemini/day-18-19.md

## Three services, three jobs

- **CodeBuild:** tests and packages
- **CodePipeline:** decides **when**
- **CodeDeploy:** decides **how** traffic moves

### Narration

You've finished a change, and it works on your computer. How does it reach a thousand users without any of them noticing?
+ CodeBuild takes your code to a clean machine. It runs the tests, and makes a package.
+ CodePipeline decides when each step happens.
+ And CodeDeploy decides how the traffic moves to the new version.
If you keep those three jobs apart, half of the questions answer themselves.

## The pipeline

```flow
**Source:** a commit
**Build:** CodeBuild tests and packages
**Test:** a test environment
**Approval:** a person agrees
**Production:** the **same** package
```

### Narration

A pipeline has stages, and each stage contains actions.
+ It starts with a commit, in GitHub, GitLab, Bitbucket or CodeCommit.
+ CodeBuild runs the tests, and makes the package. The result, called an artifact, goes to a bucket in S3.
+ Then it's deployed to a test environment.
+ A person can approve it. If nobody answers within seven days, the approval fails.
+ And then the same package goes to production.
The same package. Build once, and deploy many times. If you build again for production, you release something that nobody tested.

## Who reads which file?

| File | Read by |
| --- | --- |
| **`buildspec.yml`** | CodeBuild |
| **`appspec.yml`** | CodeDeploy |
| **`template.yaml`** | SAM and CloudFormation |

### Narration

Three files, and the exam loves to swap them.
+ The buildspec belongs to CodeBuild. It says how to test and package.
+ The appspec belongs to CodeDeploy. It says what to replace, and which checks to run.
+ And the template describes your resources.
If you use SAM for a Lambda function, you don't write an appspec at all. SAM takes care of it.

## Question 1

**Domain:** Testing and Deployment
**Topic:** Pipeline files

A developer wants a pipeline to run unit tests and create a .zip package on every commit.

Where should the developer write the commands?

- A. In `appspec.yml`
- B. In `buildspec.yml`
- C. In the approval action
- D. In the function's environment variables

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** CodeBuild reads `buildspec.yml` and runs its commands. `appspec.yml` tells CodeDeploy how to release a package that already exists. An approval waits for a person, and environment variables are settings for running code.

</details>

## Inside a buildspec

| Part | For |
| --- | --- |
| **`phases`** | Install, pre-build, build, post-build |
| **`env`** | Settings and **secrets** |
| **`artifacts`** | Files for the next stage |
| **`cache`** | Faster downloads next time |
| **`reports`** | Test results in the console |

### Narration

Let's open the buildspec.
+ Phases hold your commands, in a fixed order.
+ The environment part holds settings. A password belongs in Secrets Manager, and the buildspec only names it.
+ Artifacts are the files that you keep.
+ The cache saves folders, so that the next build doesn't download everything again.
+ And reports show test results, so you can see which one failed.
If a build stops with access denied, look at the CodeBuild service role, not at your own user. And if it builds container images, turn on privileged mode.

## Where packages live

- **CodeArtifact:** libraries, such as npm and PyPI
- **Amazon ECR:** container images
- **Amazon S3:** build output

### Narration

There are three places for things that you build or use.
+ CodeArtifact holds libraries that other code depends on. If it doesn't have one, it can ask an upstream repository, such as the public npm registry, and keep a copy.
+ Container images go to ECR.
+ And the output of a build goes to S3.
So when teams want to share a private library, that's CodeArtifact.

## Question 2

**Domain:** Security
**Topic:** Secrets in a build

A CodeBuild project needs a password for a test database. The password must not appear in the source code or in the project's settings.

What should the developer do?

- A. Add it under `env: variables` in the buildspec
- B. Write it into the build image
- C. Print it in the `install` phase
- D. Reference it under `env: secrets-manager` in the buildspec

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** The buildspec then contains only the secret's name, and CodeBuild fetches the value with its service role. Plain variables show the value to everyone who can read the source. An image or a log line would expose it too.

</details>

## Moving the traffic

| Strategy | How |
| --- | --- |
| **All at once** | Everything together. Fast, and risky |
| **Rolling** | A few servers at a time |
| **Blue/green** | New beside old, then **switch** |
| **Canary** | 10% first, then **all the rest** |
| **Linear** | 10% more, again and again |

### Narration

Now for the release itself. There are five strategies.
+ All at once is the quickest, and the riskiest. Fine for development.
+ Rolling replaces a few servers at a time. It needs little or no extra capacity.
+ Blue green starts the new version beside the old one, and then switches. It costs more for a while, but you can switch back at once.
+ Canary sends a small share first. If all is well, everyone else follows.
+ Linear moves in equal steps.
Canary has two steps. Linear has many. That's the whole difference.

## Releasing a Lambda function

```yaml
AutoPublishAlias: live
DeploymentPreference:
  Type: Canary10Percent5Minutes
  Alarms: [!Ref OrdersErrors]
```

- Traffic moves between **versions**, through an **alias**
- **`BeforeAllowTraffic`** checks it before users arrive
- An **alarm** sends everyone back

### Narration

With SAM, a safe release takes four lines.
+ Publish a new version on every deployment, and point an alias called live at it. Send ten percent of the traffic there, wait five minutes, then send the rest.
+ Traffic can only move between published versions, through an alias. It doesn't work with the latest, unpublished code.
+ You can run a check before the first user arrives. That's a hook called Before Allow Traffic.
+ And if the alarm goes off, CodeDeploy moves everyone back to the old version.
On EC2, hooks are scripts on the server. For Lambda and ECS, they are Lambda functions.

## Going back

- A rollback is a **new deployment** of the old version
- It restores **code**, not **data**
- Pick alarms that **users would feel**

### Narration

A rollback sounds simple, but there are three things to know.
+ CodeDeploy doesn't turn back time. It deploys the last good version again, as a new deployment.
+ That brings back your code, but not your data. So change a database in small steps that both versions understand.
+ And choose alarms that matter to users, such as errors or slow answers. If an alarm is always on, no release will ever get through.

## Question 3

**Domain:** Testing and Deployment
**Topic:** Deployment strategies

A new version of a Lambda function should receive 10% of the traffic for five minutes, and then all of it. If errors rise, traffic must return to the old version automatically.

Which solution meets the requirements?

- A. A canary deployment with a CloudWatch alarm
- B. A linear deployment without an alarm
- C. An all-at-once deployment with a manual approval
- D. A rolling deployment with `OneAtATime`

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** A canary has two steps, and the alarm starts the rollback. Linear moves in many equal steps, and without an alarm it wouldn't react to rising errors. All at once has no small first group. Rolling settings such as `OneAtATime` are for servers, not for Lambda.

</details>

## Recap

- **Tests and package:** CodeBuild, `buildspec.yml`
- **When:** CodePipeline
- **How:** CodeDeploy, `appspec.yml`
- **Two steps:** canary. **Many steps:** linear

### Narration

Here's what to keep.
+ CodeBuild tests and packages, and it reads the buildspec.
+ CodePipeline decides when, and waits for people if you ask it to.
+ CodeDeploy decides how, and it reads the appspec.
+ Two steps is canary. Many equal steps is linear.
In the lab, you'll build a pipeline, release a mistake on purpose, and watch the alarm bring the old version back before most users notice.
