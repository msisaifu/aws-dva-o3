# দিন 16: AWS SAM, CloudFormation ও CDK

**Domain:** Testing and Deployment (22%)

Infrastructure as code "গত মাসে click করে বানিয়েছিলাম"-কে এমন একটি ফাইলে বদলে দেয়, যা পর্যালোচনা করা, আবার চালানো ও ফিরিয়ে নেওয়া যায়। AWS এই ফাইল লেখার তিনটি উপায় দেয়, আর তিনটিই শেষে একটি CloudFormation stack হয়।

## Objectives

- [ ] একটি CloudFormation template পড়া ও তার section-গুলোর নাম বলা
- [ ] Parameter, mapping, condition, output ও intrinsic function ব্যবহার করা
- [ ] Change set বা `cdk diff` দিয়ে পরিবর্তন আগে দেখে নেওয়া
- [ ] Rollback-এ কী হয় ও drift কীভাবে সামলাবেন, বলা
- [ ] AWS SAM দিয়ে একটি serverless application deploy করা
- [ ] CDK construct, synthesis ও bootstrapping ব্যাখ্যা করা

## Core concepts

### তিনটি tool, একটি engine

| | CloudFormation | AWS SAM | AWS CDK |
| --- | --- | --- | --- |
| যা লেখেন | YAML বা JSON | Serverless-এর জন্য ছোট YAML | Python, TypeScript, Java, C# বা Go |
| যা হয় | একটি stack | একটি **transform**-এর মাধ্যমে CloudFormation template | **Synthesis**-এর মাধ্যমে CloudFormation template |
| যেখানে শক্তিশালী | পুরো নিয়ন্ত্রণ, প্রতিটি resource | Function, API, local testing | আসল ভাষায় loop, পুনর্ব্যবহার ও test |
| যা দিয়ে deploy করেন | `aws cloudformation deploy` | `sam deploy` | `cdk deploy` |

### Template-এর অংশ

| Section | উদ্দেশ্য | উদাহরণ |
| --- | --- | --- |
| `Parameters` | Deploy করার সময় দেওয়া মান | Stage-এর নাম |
| `Mappings` | মান খোঁজার একটি নির্দিষ্ট table | প্রতিটি stage-এর memory size |
| `Conditions` | শুধু সত্যি হলে কিছু তৈরি করা | শুধু production-এ একটি alarm |
| `Transform` | Macro, যেমন SAM | `AWS::Serverless-2016-10-31` |
| `Resources` | কী তৈরি হবে। **একমাত্র বাধ্যতামূলক section।** | একটি table |
| `Outputs` | দেখানোর বা share করার মান | API-র address |

যে function-গুলো সবচেয়ে বেশি দেখবেন:

| Function | যা ফেরত দেয় |
| --- | --- |
| `!Ref` | একটি parameter-এর মান, বা resource-এর মূল identifier |
| `!GetAtt Table.Arn` | একটি resource-এর attribute |
| `!Sub "${Stage}-orders"` | মান বসানো text |
| `!FindInMap [Sizes, !Ref Stage, Memory]` | একটি mapping থেকে মান |
| `!If [IsProd, 10, 1]` | দুটি মানের একটি |
| `!ImportValue` | এমন output, যা অন্য একটি stack **export** করে, একই account ও Region-এ |

`!Ref` ও `!GetAtt` থেকে CloudFormation তৈরির ক্রম বুঝে নেয়। **`DependsOn`** ব্যবহার করুন শুধু যখন এমন নির্ভরতা আছে যা সে দেখতে পায় না। অন্য stack কোনো output import করলে, সেই output মোছা বা বদলানো যায় না।

### নিরাপদ পরিবর্তন

**Change set** হলো আগাম দৃশ্য। কী যোগ হবে, বদলাবে, সরবে বা **replace হবে**, তা দেখায়, আর execute না করা পর্যন্ত কিছুই বদলায় না।

| Update | যা ঘটে |
| --- | --- |
| No interruption | কাজ চলতে চলতেই resource বদলায় |
| Some interruption | অল্প সময় ব্যবহার করা না-ও যেতে পারে |
| **Replacement** | CloudFormation নতুন ID-সহ নতুন resource তৈরি করে, তারপর পুরোনোটি মোছে। সুরক্ষিত না রাখলে **পুরোনোটির ডেটা হারিয়ে যায়**। |

DynamoDB table-এর নাম বা key schema বদলানো মানে replacement। এই setting-গুলো রক্ষা করে:

- Stack মুছলে বা template থেকে resource সরালে **`DeletionPolicy: Retain`** resource-টি রেখে দেয়। RDS-এর মতো snapshot সমর্থন করে এমন resource-এ `Snapshot` চলে।
- Resource replace হলে **`UpdateReplacePolicy: Retain`** একই কাজ করে।
- **Stack policy** বেছে নেওয়া resource-এ update আটকায়।
- **Termination protection** পুরো stack মোছা ঠেকায়।

### Rollback ও drift

```flow
একটি update শুরু হয়
কোনো resource কি ব্যর্থ হয়?
না: `UPDATE_COMPLETE` | হ্যাঁ: CloudFormation শেষ কার্যকর অবস্থায় **rollback** করে
Rollback কি কাজ করে?
হ্যাঁ: `UPDATE_ROLLBACK_COMPLETE` | না: `UPDATE_ROLLBACK_FAILED`। কারণ ঠিক করুন, তারপর **continue update rollback** চালান।
```

- যে stack **প্রথমবার** তৈরিতেই ব্যর্থ, তার শেষ অবস্থা `ROLLBACK_COMPLETE`। সেটি শুধু মোছা যায়, তারপর আবার তৈরি করতে হয়।
- **Drift** মানে কেউ CloudFormation-এর বাইরে একটি resource বদলেছে। **Drift detection** পার্থক্য দেখায়। ঠিক করে না।
- Drift ঠিক করতে resource আগের অবস্থায় নিন, বা পরিবর্তনটি template-এ লিখুন।

### AWS SAM

SAM ছোট resource type যোগ করে, যেমন `AWS::Serverless::Function`, `AWS::Serverless::Api` ও `AWS::Serverless::SimpleTable`। Event-সহ একটি function থেকে তৈরি হয় একটি function, একটি role, একটি permission ও একটি API।

| Command | যা করে |
| --- | --- |
| `sam init` | একটি উদাহরণ থেকে project তৈরি করে |
| `sam validate --lint` | Template যাচাই করে |
| `sam build` | Dependency install করে ও package তৈরি করে |
| `sam deploy --guided` | প্রশ্ন করে, S3-তে upload করে, আর change set দিয়ে deploy করে |
| `sam sync --watch` | **Development** stack দ্রুত update করে |
| `sam logs --tail` | Function-এর log অনুসরণ করে |

- **`Globals`**-এ থাকে সব function-এর সাধারণ setting, যেমন runtime ও timeout।
- `DynamoDBReadPolicy`-র মতো **policy template** এক লাইনে সীমিত permission দেয়।
- `sam deploy`-এর **`CAPABILITY_IAM`** লাগে, কারণ stack role তৈরি করে। এর মানে: "আমি জানি এই template permission বদলায়।"

### AWS CDK

| শব্দ | অর্থ |
| --- | --- |
| App, stack | আপনার program, আর একসঙ্গে deploy হয় এমন একটি unit |
| **Construct** | একটি building block |
| **L1** (`CfnBucket`) | হুবহু একটি CloudFormation resource, প্রতিটি খুঁটিনাটি হাতে লেখা |
| **L2** (`Bucket`) | যুক্তিসঙ্গত default ও helper-সহ একটি resource, যেমন `table.grant_read_data(function)` |
| **L3** (pattern) | এক উদ্দেশ্যে কয়েকটি resource, যেমন load balancer-সহ একটি Fargate service |
| `cdk synth` | CloudFormation template লেখে |
| `cdk diff` | আপনার code-কে deploy করা stack-এর সঙ্গে তুলনা করে |
| `cdk bootstrap` | একটি account ও Region **একবার** প্রস্তুত করে: ফাইলের জন্য bucket, একটি ECR repository ও কিছু role |

Account বা Region নতুন হলে `cdk deploy` bootstrapping নিয়ে একটি message দিয়ে ব্যর্থ হয়।

## Exam traps and keywords

| প্রশ্নে যা দেখবেন | যা ভাববেন |
| --- | --- |
| "Preview changes before applying them" | Change set, বা `cdk diff` |
| "Someone changed it in the console" | Drift detection |
| "Keep the database when the stack is deleted" | `DeletionPolicy: Retain` |
| "Different values for each environment" | Parameter ও mapping |
| "Share a VPC ID with other stacks" | `Export` ও `!ImportValue` |
| "`UPDATE_ROLLBACK_FAILED`" | কারণ ঠিক করুন, rollback চালিয়ে যান |
| "Infrastructure in a programming language" | CDK |
| "Simplest template for functions and an API" | SAM |

- **ফাঁদ: drift detection resource ঠিক করে দেয়।** এটি শুধু জানায়।
- **ফাঁদ: production-এর জন্য `sam sync`।** Code পরিবর্তনে এটি change set বাদ দেয়। `sam deploy`-সহ একটি pipeline ব্যবহার করুন।
- **ফাঁদ: `NoEcho`-সহ parameter-এ password।** Console-এ লুকানো থাকে, কিন্তু Secrets Manager-এর dynamic reference বেশি ভালো।
- **ফাঁদ: `cdk deploy` CloudFormation এড়িয়ে যায়।** এটি অন্য সবার মতোই একটি stack তৈরি করে।

## Hands-on lab

প্রথম সপ্তাহের notes API-কে একটি template-এ বদলাবেন। এই মাত্রায় খরচ প্রায় শূন্য।

- [ ] এটি `template.yaml` নামে সেভ করুন:

```yaml
AWSTemplateFormatVersion: "2010-09-09"
Transform: AWS::Serverless-2016-10-31

Parameters:
  Stage:
    Type: String
    Default: dev
    AllowedValues: [dev, prod]

Mappings:
  Sizes:
    dev: { Memory: 128 }
    prod: { Memory: 256 }

Conditions:
  IsProd: !Equals [!Ref Stage, prod]

Resources:
  Notes:
    Type: AWS::DynamoDB::Table
    DeletionPolicy: Delete
    UpdateReplacePolicy: Retain
    Properties:
      BillingMode: PAY_PER_REQUEST
      AttributeDefinitions:
        - { AttributeName: userId, AttributeType: S }
        - { AttributeName: noteId, AttributeType: S }
      KeySchema:
        - { AttributeName: userId, KeyType: HASH }
        - { AttributeName: noteId, KeyType: RANGE }

  CreateNote:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri: src/
      Handler: app.handler
      Runtime: python3.13
      MemorySize: !FindInMap [Sizes, !Ref Stage, Memory]
      Environment:
        Variables:
          TABLE_NAME: !Ref Notes
      Policies:
        - DynamoDBWritePolicy:
            TableName: !Ref Notes
      Events:
        Post:
          Type: HttpApi
          Properties:
            Path: /notes
            Method: post

  ErrorAlarm:
    Type: AWS::CloudWatch::Alarm
    Condition: IsProd
    Properties:
      Namespace: AWS/Lambda
      MetricName: Errors
      Dimensions:
        - { Name: FunctionName, Value: !Ref CreateNote }
      Statistic: Sum
      Period: 60
      EvaluationPeriods: 1
      Threshold: 0
      ComparisonOperator: GreaterThanThreshold
      TreatMissingData: notBreaching

Outputs:
  Url:
    Value: !Sub "https://${ServerlessHttpApi}.execute-api.${AWS::Region}.amazonaws.com/notes"
```

- [ ] দিন 15-এর `app.py` রাখুন `src` folder-এ। Address জানে এমন যে কেউ এই API call করতে পারে, তাই গোপন রাখুন এবং ল্যাবের পরে মুছুন।
- [ ] Development-এ deploy করুন, আর নিশ্চিত করার আগে change set দেখুন। `sam build`-এর জন্য template-এর একই Python version লাগে। অন্য version থাকলে `--use-container` যোগ করুন, যার জন্য Docker লাগে।

```bash
sam validate --lint
sam build
sam deploy --stack-name dva-notes-dev --resolve-s3 \
  --capabilities CAPABILITY_IAM --confirm-changeset
```

- [ ] `Outputs`-এর address-এ একটি note পাঠান:

```bash
curl -s -X POST "YOUR_URL" -d '{"text": "revise SAM"}'
```

- [ ] একটি নিরাপদ পরিবর্তন করুন: `dev`-এর memory 256 করুন। Build ও deploy করে change set পড়ুন। Function-এ দেখা যাবে `Modify`, replacement `False`।
- [ ] এবার একটি বিপজ্জনক পরিবর্তন ভাবুন: table-এর `noteId` key-র নাম বদলান। Deploy করুন, Replacement-এর নিচে `Conditional` পড়ুন (মানে "replace হতে পারে", তাই একে `True` ধরে নিন), আর **উত্তর দিন no**।
- [ ] Console-এ function-এর timeout বদলান। তারপর drift খুঁজুন:

```bash
aws cloudformation detect-stack-drift --stack-name dva-notes-dev
aws cloudformation describe-stack-resource-drifts --stack-name dva-notes-dev \
  --stack-resource-drift-status-filters MODIFIED \
  --query "StackResourceDrifts[].[LogicalResourceId, PropertyDifferences]"
```

- [ ] `sam delete --stack-name dva-notes-dev` দিয়ে পরিষ্কার করুন।

## Flashcards

- Template-এর কোন section বাধ্যতামূলক? :: `Resources`।
- Change set কী করে? :: Stack update আগাম দেখায়, আর execute না করা পর্যন্ত কিছু বদলায় না।
- Replacement মানে কী? :: নতুন ID-সহ নতুন resource তৈরি হয়, আর পুরোনোটি মোছা হয়।
- Stack মুছলেও কোন attribute resource রেখে দেয়? :: `DeletionPolicy: Retain`
- Drift detection কী খুঁজে পায়? :: CloudFormation-এর বাইরে করা পরিবর্তন। ঠিক করে না।
- তৈরিতে ব্যর্থ হয়ে `ROLLBACK_COMPLETE`-এ থাকা stack নিয়ে কী করবেন? :: মুছবেন, তারপর আবার তৈরি করবেন।
- Stack-গুলো কীভাবে মান share করে? :: একটি output export করে, অন্যটি `Fn::ImportValue` ব্যবহার করে।
- কী SAM template-কে CloudFormation-এ বদলায়? :: `AWS::Serverless-2016-10-31` transform।
- `cdk synth` কী করে? :: CloudFormation template লেখে।
- `cdk bootstrap` কী তৈরি করে? :: একটি bucket, একটি ECR repository ও CDK-র দরকারি role।
- L2 construct কী? :: যুক্তিসঙ্গত default ও helper method-সহ একটি resource।
- Deployment-এ `CAPABILITY_IAM` কেন লাগে? :: Template IAM resource তৈরি করতে পারে, তা নিশ্চিত করতে।

## Sources

- [Change sets](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/using-cfn-updating-stacks-changesets.html)
- [Update behaviours](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/using-cfn-updating-stacks-update-behaviors.html)
- [DeletionPolicy](https://docs.aws.amazon.com/AWSCloudFormation/latest/TemplateReference/aws-attribute-deletionpolicy.html)
- [Drift detection](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/using-cfn-stack-drift.html)
- [Continue rolling back an update](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/using-cfn-updating-stacks-continueupdaterollback.html)
- [Stack exports](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/using-cfn-stack-exports.html)
- [SAM policy templates](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/serverless-policy-templates.html)
- [sam sync](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/using-sam-cli-sync.html)
- [CDK constructs](https://docs.aws.amazon.com/cdk/v2/guide/constructs.html)
- [CDK bootstrapping](https://docs.aws.amazon.com/cdk/v2/guide/bootstrapping.html)

## Question 1

**Domain:** Testing and Deployment
**Topic:** Change sets

একজন developer একটি production CloudFormation stack-এর DynamoDB table বদলাতে চান। Table-টি replace হবে কি না, তা আগে থেকেই জানতে হবে।

Developer-এর কী করা উচিত?

- A. Stack-এ drift detection চালানো
- B. একটি change set তৈরি করে replacement কলাম দেখা
- C. পরিবর্তনটি deploy করা, আর ডেটা না থাকলে rollback করা
- D. Table-এর নামসহ একটি output যোগ করা

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** কিছু বদলানোর আগেই change set প্রতিটি কাজ দেখায়, replacement-সহ। Drift detection এখনকার resource-কে এখনকার template-এর সঙ্গে তুলনা করে, পরিকল্পিত পরিবর্তনের কথা কিছুই জানে না। Replacement-এর পরে rollback হারানো ডেটা ফেরায় না। Output শুধু একটি মান দেখায়।

</details>

## Question 2

**Domain:** Testing and Deployment
**Topic:** Protecting data

একটি company প্রায়ই test stack মোছে। একটি stack ভুল করে তার DynamoDB table-সহ মোছা হয়েছে। ভবিষ্যতে stack মুছলেও এই table-টি টিকে থাকতে হবে।

Table-এর সংজ্ঞায় developer-এর কী যোগ করা উচিত?

- A. `DependsOn`
- B. এমন একটি condition, যা শুধু production-এ সত্যি
- C. `UpdateReplacePolicy: Delete`
- D. `DeletionPolicy: Retain`

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** এই policy থাকলে stack মুছলেও CloudFormation table-টি account-এ রেখে দেয়। Dependency শুধু ক্রমে প্রভাব ফেলে। Condition ঠিক করে একটি resource তৈরি হবে কি না। তৃতীয় option-টি update-এর সময় replacement নিয়ে, আর তা ডেটা রাখত না।

</details>

## Question 3

**Domain:** Troubleshooting and Optimization
**Topic:** Drift

একটি stack update ব্যর্থ হয়, কারণ একটি security group-এ এমন rule আছে যা template-এ নেই। Team সন্দেহ করছে, কেউ হাতে বদলেছে।

Stack-এর এমন সব পার্থক্য খুঁজে পাওয়ার সবচেয়ে ভালো (BEST) উপায় কী?

- A. Drift detection চালানো
- B. Stack মুছে আবার তৈরি করা
- C. Termination protection চালু করা
- D. দুটি change set তুলনা করা

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Drift detection আসল resource-গুলোকে template-এর সঙ্গে তুলনা করে পার্থক্যের তালিকা দেয়। Stack মুছলে service বন্ধ হয় ও প্রমাণ হারিয়ে যায়। Termination protection শুধু মোছা ঠেকায়। Change set template ও parameter তুলনা করে, হাতে করা পরিবর্তন নয়।

</details>

## Question 4

**Domain:** Testing and Deployment
**Topic:** AWS CDK

একজন developer একটি AWS Region-এ প্রথমবার `cdk deploy` চালান। এটি ব্যর্থ হয় ও জানায় যে environment প্রস্তুত করতে হবে। একই application অন্য Region-এ সমস্যা ছাড়াই deploy হয়।

Developer-এর কী করা উচিত?

- A. অন্য output folder দিয়ে `cdk synth` চালানো
- B. সব L2 construct-এর বদলে L1 construct বসানো
- C. Account ও নতুন Region-এর জন্য `cdk bootstrap` চালানো
- D. CloudFormation console-এ stack-টি তৈরি করা

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Bootstrapping প্রতিটি account ও Region-এ একবার করে CDK-র দরকারি bucket, repository ও role তৈরি করে। Synthesis শুধু template লেখে। Construct-এর level-এ কিছু যায় আসে না। Console-এ stack তৈরি করলে অনুপস্থিত resource-গুলো আসত না।

</details>

## Question 5

**Domain:** Testing and Deployment
**Topic:** AWS SAM

একজন developer-কে যতটা সম্ভব কম লাইনে তিনটি Lambda function, একটি HTTP API ও একটি DynamoDB table বর্ণনা করতে হবে। সব function একই runtime ও timeout ব্যবহার করে, আর প্রতিটি শুধু table পড়তে পারবে।

AWS SAM-এর কোন দুটি feature সাহায্য করে? (Select TWO.)

- A. একটি stack policy
- B. `Globals` section
- C. `sam sync`
- D. Nested stack
- E. Policy template, যেমন `DynamoDBReadPolicy`

<details>
<summary>Answer</summary>

**Answer:** B, E

**Explanation:** সাধারণ setting এক জায়গায় থাকে, আর policy template এক লাইনে সীমিত permission দেয়। Stack policy update-এর সময় resource রক্ষা করে। Sync command development দ্রুত করে, template ছোট করে না। Nested stack বড় template ভাগ করে ও ফাইল বাড়ায়।

</details>
