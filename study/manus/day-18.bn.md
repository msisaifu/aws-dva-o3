# দিন 18: CodePipeline ও CodeDeploy

**Domain:** Testing and Deployment (22%)

Build আপনাকে একটি package দেয়। এখন সেটি কারও চোখে না পড়ে user-দের কাছে পৌঁছাতে হবে, আর খারাপ হলে ঠিক ততটাই নীরবে সরে যেতে হবে। প্রতিটি ধাপ **কখন** হবে তা ঠিক করে CodePipeline, আর traffic **কীভাবে** সরবে তা ঠিক করে CodeDeploy।

## Objectives

- [ ] Pipeline-এর stage, action, artifact ও transition বর্ণনা করা
- [ ] Manual approval যোগ করা, আর কেউ উত্তর না দিলে কী হয় বলা
- [ ] All-at-once, rolling, blue/green, canary ও linear-এর মধ্যে বেছে নেওয়া
- [ ] EC2, Lambda ও Amazon ECS-এর AppSpec ফাইল পড়া
- [ ] Alarm দিয়ে নিজে থেকে rollback করা
- [ ] AWS SAM দিয়ে একটি Lambda function ধীরে ধীরে release করা

## Core concepts

### AWS CodePipeline

| শব্দ | অর্থ |
| --- | --- |
| **Stage** | Source, Build, Test বা Production-এর মতো একটি ধাপ। একবারে একটি execution নিয়ে কাজ করে। |
| **Action** | Stage-এর একটি কাজ: CodeBuild চালানো, stack deploy করা, approval-এর অপেক্ষা। Action একের পর এক বা সমান্তরালে চলতে পারে। |
| **Artifact** | এক action থেকে পরেরটিতে যাওয়া ফাইল, একটি **S3 bucket**-এ encrypted অবস্থায় থাকে |
| **Transition** | দুটি stage-এর মাঝের সংযোগ। Release আটকে রাখতে এটি বন্ধ করুন। |
| **Execution** | একটি পরিবর্তনের জন্য একবার চলা |

- Default mode **superseded**-এ নতুন execution অপেক্ষায় থাকা পুরোনোটিকে ছাড়িয়ে যেতে পারে। **Queued** ও **parallel**-এর জন্য V2 pipeline লাগে।
- **V2** pipeline-এ Git tag, branch ও pull request-এর trigger এবং pipeline variable-ও আছে।
- একটি action ব্যর্থ হলে stage ব্যর্থ হয় ও execution থামে। আপনি stage-টি **retry** করতে পারেন, বা শেষ সফল execution-এ **roll back** করতে পারেন। Stage-টিকে নিজে থেকে roll back করার জন্যও ঠিক করে রাখা যায়।
- History প্রতিটি execution, তার commit ও ফলাফল দেখায়।

### Manual approval

```flow
Pipeline approval action-এ পৌঁছে **অপেক্ষা করে**
Amazon SNS reviewer-দের জানাতে পারে
অনুমোদিত: পরের action শুরু হয় | প্রত্যাখ্যাত, বা **7 দিনে কোনো উত্তর নেই**: action **ব্যর্থ** হয়
```

Reviewer-এর `codepipeline:PutApprovalResult` permission লাগে। সেটি approval action-এর ARN-এ সীমিত রাখুন।

### Deployment strategy

| Strategy | যেভাবে কাজ করে | বাড়তি capacity | ফেরার পথ |
| --- | --- | --- | --- |
| **All at once** | সবকিছু একসঙ্গে বদলায় | নেই | পুরোনো version আবার deploy করা |
| **Rolling** | একবারে কয়েকটি server বা task | সামান্য বা নেই | ধীর: আবার একে একে বদলাতে হয় |
| **Blue/green** | নতুন version পুরোনোটির পাশে চালু হয়, তারপর traffic সরে | কিছুক্ষণের জন্য দ্বিগুণ | **দ্রুত**: আগেরটিতে ফেরা |
| **Canary** | আগে ছোট একটি অংশ, যেমন 10%, তারপর বাকি সব | Platform-এর ওপর নির্ভর করে | দ্রুত |
| **Linear** | সমান ধাপে, যেমন প্রতি মিনিটে 10% | Platform-এর ওপর নির্ভর করে | দ্রুত |

**Canary-তে দুটি ধাপ, linear-এ অনেকগুলো সমান ধাপ।** পার্থক্য এটুকুই।

### AWS CodeDeploy

| | EC2 বা on-premises | AWS Lambda | Amazon ECS |
| --- | --- | --- | --- |
| যা লাগে | প্রতিটি server-এ **CodeDeploy agent** | একটি function **alias** | দুটি target group-সহ একটি load balancer |
| Strategy | In place বা blue/green | Blue/green, alias-এর traffic সরিয়ে | Blue/green |
| Configuration | `AllAtOnce`, `HalfAtATime`, `OneAtATime` | Canary, linear, all at once | Canary, linear, all at once |
| AppSpec-এ যা থাকে | কপি করার ফাইল, ও script | Function, alias, version | Task definition, container, port |

`CodeDeployDefault.LambdaCanary10Percent5Minutes`-এর মতো নাম নিজেই নিজের ব্যাখ্যা: এখন 10%, বাকিটা 5 মিনিট পরে। EC2-র default হলো `OneAtATime`।

Amazon ECS এখন CodeDeploy ছাড়া **নিজেই** blue/green, canary ও linear deployment করতে পারে। Exam-এর জন্য দুটিই জানুন।

### AppSpec ফাইল ও তার hook

EC2-র জন্য AppSpec ফাইলের নাম হতে হবে **`appspec.yml`**, আর থাকতে হবে bundle-এর root-এ। Hook নির্দিষ্ট মুহূর্তে আপনার যাচাই চালায়:

| Platform | ক্রম অনুযায়ী hook |
| --- | --- |
| EC2, in place | `ApplicationStop`, `BeforeInstall`, `AfterInstall`, `ApplicationStart`, `ValidateService` |
| Lambda | `BeforeAllowTraffic`, `AfterAllowTraffic` |
| ECS | `BeforeInstall`, `AfterInstall`, `AfterAllowTestTraffic`, `BeforeAllowTraffic`, `AfterAllowTraffic` |

- EC2-তে hook হলো server-এর একটি **script**। Lambda ও ECS-এ এটি একটি **Lambda function**।
- Hook function-কে `PutLifecycleEventHookExecutionStatus` দিয়ে ফলাফল জানাতে হয়। এক ঘণ্টার মধ্যে উত্তর না এলে deployment ব্যর্থ হয়।
- একটি server-এ প্রথমবারের `ApplicationStop` চলে না, কারণ সেটি আসে **আগের** version-এর bundle থেকে।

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

### Alarm ও rollback

Deployment **ব্যর্থ** হলে বা একটি **CloudWatch alarm** বেজে উঠলে CodeDeploy rollback করতে পারে।

- Rollback হলো শেষ ভালো version-এর একটি **নতুন deployment**, নিজস্ব ID-সহ।
- User টের পাবে এমন alarm বেছে নিন: error, latency, ব্যর্থ order। যে alarm সব সময় বাজে, সেটি প্রতিটি release আটকায়।
- Rollback code ফেরায়, **ডেটা নয়**। Database এমন ধাপে বদলান, যা দুই version-ই বোঝে।

CloudFormation stack-এ **rollback trigger** একই কাজ করে: update-এর সময় alarm বাজলে stack আগের অবস্থায় ফেরে।

## Exam traps and keywords

| প্রশ্নে যা দেখবেন | যা ভাববেন |
| --- | --- |
| "10% of traffic, then the rest" | Canary |
| "10% more every 3 minutes" | Linear |
| "Fastest rollback, extra cost is fine" | Blue/green |
| "No additional servers" | In place বা rolling |
| "A person must agree before production" | Manual approval action |
| "Return automatically when errors rise" | Deployment group-এ CloudWatch alarm |
| "Run a check before users get the new function" | `BeforeAllowTraffic` hook |
| "CodeDeploy can't reach the EC2 instance" | Agent, বা instance profile |

- **ফাঁদ: deployment-এর ধাপের জন্য `buildspec.yml`।** CodeBuild ব্যবহার করে buildspec, আর CodeDeploy ব্যবহার করে AppSpec।
- **ফাঁদ: `$LATEST`-এ canary।** Traffic সরাতে একটি alias ও publish করা version লাগে।
- **ফাঁদ: উত্তর না পাওয়া approval চিরকাল অপেক্ষা করে।** 7 দিন পরে ব্যর্থ হয়।
- **ফাঁদ: rollback database-এর পরিবর্তনও ফিরিয়ে নেয়।** নেয় না।

## Hands-on lab

Deployment-গুলোর খরচ প্রায় শূন্য। Pipeline-এর মাসে বা মিনিটে সামান্য খরচ আছে, তাই শেষে মুছে ফেলুন।

### অংশ 1: ধীরে ধীরে release

- [ ] দিন 16-র template-এ `CreateNote`-এর properties-এ এটি যোগ করুন:

```yaml
      AutoPublishAlias: live
      DeploymentPreference:
        Type: Canary10Percent5Minutes
        Alarms:
          - !Ref ReleaseAlarm
```

- [ ] `Resources`-এ `live` alias-এর জন্য একটি alarm যোগ করুন:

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

- [ ] দুবার deploy করুন: একবার alias তৈরি করতে, তারপর `app.py`-তে নিরীহ একটি পরিবর্তন করে আবার। দ্বিতীয় deployment-এর সময় CodeDeploy খুলে দেখুন, 5 মিনিট পরে 10% কীভাবে 100% হয়।
- [ ] এবার একটি ভুল release করুন: handler-এর প্রথম লাইনে `raise RuntimeError("bad release")` যোগ করুন। Deployment চলার সময় প্রতি সেকেন্ডে একটি request পাঠান:

```bash
for i in $(seq 1 240); do
  curl -s -o /dev/null -w '%{http_code}\n' -X POST "YOUR_URL" -d '{"text": "test"}'
  sleep 1
done
```

- [ ] প্রায় দশটির মধ্যে একটি request ব্যর্থ হয়। তারপর alarm বাজে, CodeDeploy সব traffic ফিরিয়ে নেয়, আর stack দেখায় `UPDATE_ROLLBACK_COMPLETE`।

### অংশ 2: একটি pipeline

- [ ] Console-এ একটি pipeline তৈরি করুন: **source** হলো দিন 17-র versioned bucket বা একটি Git repository, আর **build** হলো আপনার CodeBuild project।
- [ ] CloudFormation দিয়ে একটি **deploy** action যোগ করুন। এটি `CAPABILITY_IAM` ও `CAPABILITY_AUTO_EXPAND`-সহ `packaged.yaml` থেকে একটি change set তৈরি বা replace করে।
- [ ] একটি **manual approval** যোগ করুন, তারপর change set execute করার একটি action। Reviewer এখন পরিবর্তনটি ঘটার আগেই পড়তে পারেন।
- [ ] একটি পরিবর্তন push করুন। একবার প্রত্যাখ্যান করুন, একবার অনুমোদন করুন, আর history-তে দুটি execution তুলনা করুন।
- [ ] পরিষ্কার করুন: pipeline, build project, stack, role, log group এবং source ও artifact-এর bucket মুছুন।

## Flashcards

- CodePipeline কোথায় artifact রাখে? :: একটি S3 bucket-এ।
- উত্তর না পেলে manual approval-এর কী হয়? :: 7 দিন পরে ব্যর্থ হয়।
- Canary ও linear-এর পার্থক্য কী? :: Canary-তে দুটি ধাপ। Linear-এ অনেকগুলো সমান ধাপ।
- কোন strategy-তে সবচেয়ে দ্রুত ফেরা যায়? :: Blue/green, কারণ পুরোনো version তখনো চলছে।
- EC2 instance-এ CodeDeploy-এর কী লাগে? :: CodeDeploy agent।
- Lambda function-এ CodeDeploy কী সরায়? :: একটি alias-এর traffic, দুটি version-এর মধ্যে।
- Lambda deployment-এ কোন hook আছে? :: `BeforeAllowTraffic` ও `AfterAllowTraffic`।
- EC2-তে কোন hook সবার শেষে চলে? :: `ValidateService`
- CodeDeploy-তে কী থেকে নিজে নিজে rollback শুরু হতে পারে? :: ব্যর্থ deployment বা একটি CloudWatch alarm।
- CodeDeploy-তে rollback আসলে কী? :: শেষ ভালো version-এর একটি নতুন deployment।
- কোন SAM property ধীরে ধীরে release দেয়? :: `AutoPublishAlias` ও `DeploymentPreference`।
- Production-এ release এক দিন আটকে রাখবেন কীভাবে? :: ওই stage-এ ঢোকার transition বন্ধ করে।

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

একটি Lambda function-এর নতুন version 10 মিনিট ধরে 10% traffic পাবে। কোনো alarm না বাজলে তারপর সব traffic পাবে।

Developer-এর কোন deployment configuration বেছে নেওয়া উচিত?

- A. `CodeDeployDefault.LambdaCanary10Percent10Minutes`
- B. `CodeDeployDefault.LambdaLinear10PercentEvery10Minutes`
- C. `CodeDeployDefault.LambdaAllAtOnce`
- D. `CodeDeployDefault.OneAtATime`

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Canary আগে ছোট একটি অংশ সরায়, আর অপেক্ষার সময়ের পরে বাকি সব। Linear configuration প্রতি 10 মিনিটে 10% যোগ করে, তাই অনেক বেশি সময় লাগে। All at once-এ পরীক্ষার সময় নেই। শেষ configuration-টি EC2 instance-এর জন্য।

</details>

## Question 2

**Domain:** Testing and Deployment
**Topic:** Automatic rollback

একটি release-এর পরে একটি function-এর error rate বাড়ে। Team তা টের পায় 40 মিনিট পরে। তারা AWS SAM ব্যবহার করে, আর চায় মানুষ ছাড়াই release ফিরে যাক।

Developer-এর কী যোগ করা উচিত?

- A. Function-এর জন্য বেশি memory
- B. Deployment-এর আগে একটি manual approval
- C. Error-এর ওপর CloudWatch alarm-সহ ধীরে চলা একটি `DeploymentPreference`
- D. Function-এর জন্য একটি dead-letter queue

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** CodeDeploy traffic সরানোর সময় alarm-টি দেখে, আর alarm বাজলে সব ফিরিয়ে নেয়। বেশি memory ভুল code ঠিক করে না। Approval হয় release-এর আগে, তাই তার error দেখতে পায় না। Dead-letter queue ব্যর্থ asynchronous event রাখে।

</details>

## Question 3

**Domain:** Testing and Deployment
**Topic:** Lifecycle hooks

User-রা একটি Lambda function-এর নতুন version পাওয়ার আগে একটি script-কে version-টি call করে উত্তর যাচাই করতে হবে। যাচাই ব্যর্থ হলে release থামতে হবে।

এই যাচাই কোথায় থাকা উচিত?

- A. Buildspec-এর `post_build` phase-এ
- B. `ApplicationStart` hook-এ
- C. `AfterAllowTraffic` hook-এ
- D. `BeforeAllowTraffic` hook-এ

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** এই hook চলে version publish হওয়ার পরে ও traffic পাওয়ার আগে, আর ব্যর্থ হলে deployment থামে। Build phase-এ version তখনো deploy হয়নি। দ্বিতীয় option-টি শুধু EC2 deployment-এ আছে। তৃতীয়টি চলে যখন user-রা নতুন version পেয়ে গেছে।

</details>

## Question 4

**Domain:** Testing and Deployment
**Topic:** Manual approvals

একটি pipeline আগে test environment-এ, তারপর production-এ deploy করে। প্রতিটি production release-এ test environment দেখে একজন manager-এর সম্মতি লাগবে।

সবচেয়ে সহজ (SIMPLEST) সমাধান কোনটি?

- A. দুটি pipeline, যেখানে manager একটি access key দিয়ে দ্বিতীয়টি শুরু করেন
- B. দুটি deployment-এর মাঝে একটি manual approval action, Amazon SNS notification-সহ
- C. একটি Lambda function, যা email পাঠিয়ে 15 মিনিট অপেক্ষা করে
- D. একটি বন্ধ transition, যা একজন developer ফোনে কথা বলে চালু করেন

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Approval action pipeline থামায়, manager-কে জানায়, আর কে সিদ্ধান্ত নিলেন তা রেকর্ড করে। Manager-এর জন্য access key ঝুঁকিপূর্ণ, আর দুটি pipeline অনুসরণ করা কঠিন। Function তার timeout-এর বেশি অপেক্ষা করতে পারে না। Transition কাজ করে, কিন্তু manager-এর সিদ্ধান্ত রেকর্ড করে না।

</details>

## Question 5

**Domain:** Troubleshooting and Optimization
**Topic:** CodeDeploy on EC2

CodeDeploy চারটি EC2 instance-এ একটি application in place deploy করে। Deployment অপেক্ষা করে, তারপর কোনো hook চলার আগেই নতুন একটি instance-এ ব্যর্থ হয়। অন্য instance-গুলো কাজ করে।

কোন দুটি কারণ সম্ভাব্য? (Select TWO.)

- A. Instance-এ CodeDeploy agent install করা নেই বা চলছে না
- B. Function alias নেই
- C. Instance profile instance-টিকে S3 থেকে bundle পড়তে দেয় না
- D. Buildspec-এ `post_build` phase নেই
- E. Task definition-এ ভুল port আছে

<details>
<summary>Answer</summary>

**Answer:** A, C

**Explanation:** Agent server-এ deployment চালায়, আর instance-এর role দিয়ে bundle download করে। দুটির একটি না থাকলে কোনো hook শুরু হতে পারে না। Alias Lambda deployment-এর, আর task definition Amazon ECS-এর। Buildspec আগেই, build-এর সময় ব্যবহার হয়েছে।

</details>
