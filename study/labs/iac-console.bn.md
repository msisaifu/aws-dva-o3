# AWS console-এ Infrastructure as code ল্যাব

**Domains:** Testing and Deployment, Development with AWS Services, Security

এটি infrastructure as code ল্যাবের console সংস্করণ। একই ছোট application আপনি তিনবার deploy করবেন: CloudFormation দিয়ে, SAM দিয়ে, আর CDK দিয়ে। মাঝখানে একটি বিপজ্জনক পরিবর্তন ঘটার আগেই ধরবেন, ইচ্ছে করে একটি ব্যর্থতা ঘটিয়ে CloudFormation-এর গুছিয়ে নেওয়া দেখবেন, আর কারও হাতে করা একটি পরিবর্তন খুঁজে বের করবেন। আপনার লাগবে শুধু একটি browser, আর গুরুত্বপূর্ণ পর্দাগুলোর আসল screenshot দেওয়া আছে। **প্রতিটি লেভেল শুরু হয় তত্ত্ব দিয়ে, তারপর সেটি হাতে-কলমে করবেন।** সব code **Python ও Node.js**-এ আছে।

```flow
**লেভেল 1 থেকে 2:** একটি template, দুটি stage
**লেভেল 3 থেকে 4:** ঝাঁপ দেওয়ার আগে দেখা, আর নরমভাবে পড়া
**লেভেল 5 থেকে 6:** হাতে করা পরিবর্তন, আর যে stack-গুলো ভাগাভাগি করে
**লেভেল 7 থেকে 8:** একই application SAM ও CDK দিয়ে
```

লেভেলগুলোর নম্বর ও বিষয় [CLI সংস্করণের](iac.bn.html) মতোই। দুটিই করলে ভালো অনুশীলন হয়, তবে একটি পরিষ্কার করে অন্যটি শুরু করুন, কারণ দুটিতে একই নাম ব্যবহার করা হয়েছে। প্রতিটি লেভেলের শেষে একটি checklist আছে, তাই সেখানে সহজেই থামতে পারেন।

## Objectives

- [ ] Parameter, mapping ও condition সহ একটি CloudFormation template পড়া ও deploy করা
- [ ] Data হারানোর আগেই change set-এ replacement খুঁজে পাওয়া
- [ ] ব্যর্থ deployment-এর কারণ পড়া, আর rollback কী করে তা বোঝানো
- [ ] Drift খুঁজে বের করা ও ঠিক করা
- [ ] দুটি stack-এর মধ্যে একটি মান ভাগ করা
- [ ] একই application SAM ও CDK দিয়ে বর্ণনা করা

## লেভেল 0: প্রস্তুতি

### যা যা লাগবে

- শেখার জন্য আলাদা একটি AWS account। যে account-এ আসল system চলে, সেটি কখনো নয়।
- এমন একটি IAM identity, যা CloudFormation, S3, Lambda, IAM role, DynamoDB, CloudWatch ও log পরিচালনা করতে পারে, আর CloudShell ব্যবহার করতে পারে। Root user ব্যবহার করবেন না।
- একটি web browser। কিছু install করতে হয় না। Console-এর ভেতরের terminal, CloudShell-এ দরকারি tool আগে থেকেই আছে।

Lambda নতুন লাগছে? আগে [Lambda console ল্যাব](lambda-console.bn.html) করুন।

> যেকোনো code block-এর ওপরের ট্যাব থেকে **আপনার ভাষা বেছে নিন**: Python বা Node.js। শেষ পর্যন্ত সেটিই রাখুন।

> **খরচ:** এই ল্যাবের resource-এর জন্য CloudFormation, SAM ও CDK কোনো টাকা নেয় না। Function, table, log ও ছোট file-গুলো free tier-এ থাকে, বা এক cent-এর সামান্য অংশ লাগে। দুটি alarm-এর খরচ পুরো মাসে প্রায় US$0.20 হতো, আর সেগুলো আপনি আজই মুছে ফেলবেন।

### ধাপ 0.1: Region বেছে নিন

1. AWS console-এ sign in করুন, ওপরে ডান দিকের Region menu খুলে **Asia Pacific (Singapore)**, `ap-southeast-1` বেছে নিন।

Screenshot-গুলো 2026 সালের ডিসেম্বরে নেওয়া। AWS প্রায়ই console বদলায়, তাই কোনো বোতাম অন্য জায়গায় থাকতে পারে। ছবি ও লেখায় `111122223333` মানে আপনার account number।

### ধাপ 0.2: একটি bucket আর application

CloudFormation template ও code পড়ে S3 থেকে, তাই আগে একটি bucket লাগবে।

1. **S3**-এ Singapore-এ একটি bucket তৈরি করুন। নাম শুরু হবে `dva-lab-code-` দিয়ে, তারপর কয়েকটি এলোমেলো অক্ষর। বাকি সব setting যেমন আছে রাখুন।
2. পাতার ওপরের icon দিয়ে **CloudShell** খুলুন। `YOUR-BUCKET`-এর জায়গায় নিজের নাম বসিয়ে এই block-টি paste করুন। কয়েক লাইন paste করা নিয়ে CloudShell জিজ্ঞেস করলে **Paste** চাপুন:

```bash
mkdir -p ~/dva-iac-lab
cd ~/dva-iac-lab
echo 'export BUCKET=YOUR-BUCKET' > lab.env
echo 'export npm_config_cache=/tmp/npm JSII_RUNTIME_PACKAGE_CACHE=disabled' >> lab.env
```

Application-টি একটি table-এ দর্শনের সংখ্যা গোনে। এটি ইচ্ছে করেই ছোট, কারণ এই ল্যাবের বিষয় হলো তার চারপাশের সবকিছু।

3. এই block-টি paste করুন। এটি code লেখে, zip করে ও upload করে:

::: python
```bash
cd ~/dva-iac-lab && . ./lab.env
cat > lambda_function.py <<'EOF'
import os

import boto3

table = boto3.resource("dynamodb").Table(os.environ["TABLE"])


def lambda_handler(event, context):
    reply = table.update_item(
        Key={"id": event.get("page", "home")},
        UpdateExpression="ADD visits :one",
        ExpressionAttributeValues={":one": 1},
        ReturnValues="UPDATED_NEW",
    )
    return {"stage": os.environ["STAGE"], "visits": int(reply["Attributes"]["visits"])}
EOF
zip -q count.zip lambda_function.py
aws s3 cp count.zip "s3://$BUCKET/count.zip"
```
:::

::: node
```bash
cd ~/dva-iac-lab && . ./lab.env
cat > index.mjs <<'EOF'
import { DynamoDBClient, UpdateItemCommand } from "@aws-sdk/client-dynamodb";

const { STAGE, TABLE } = process.env;
const dynamodb = new DynamoDBClient({});

export const handler = async ({ page = "home" }) => {
  const { Attributes } = await dynamodb.send(new UpdateItemCommand({
    TableName: TABLE,
    Key: { id: { S: page } },
    UpdateExpression: "ADD visits :one",
    ExpressionAttributeValues: { ":one": { N: "1" } },
    ReturnValues: "UPDATED_NEW",
  }));
  return { stage: STAGE, visits: Number(Attributes.visits.N) };
};
EOF
zip -q count.zip index.mjs
aws s3 cp count.zip "s3://$BUCKET/count.zip"
```
:::

### ধাপ 0.3: CloudFormation-এর জন্য একটি role

Role না দিলে CloudFormation **আপনার** permission দিয়ে কাজ করে। **Service role** দিলে সে শুধু ততটুকুই পারে, যতটুকু role-এ allow করা আছে। তখন আপনার লাগে শুধু role-টি pass করার permission, প্রতিটি resource তৈরির permission নয়।

1. **IAM**-এ একটি role তৈরি করুন। **AWS service** রাখুন, **CloudFormation** বাছুন, আর তার নিচে **CloudFormation** use case বেছে নিন। নাম দিন `dva-lab-cfn-role`।
2. Role-টি খুলুন। **Add permissions**, **Create inline policy**, **JSON** চাপুন। এটি paste করে policy-র নাম দিন `build-count`:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "ReadTheCode",
      "Effect": "Allow",
      "Action": "s3:GetObject",
      "Resource": "arn:aws:s3:::dva-lab-code-*/*"
    },
    {
      "Sid": "UseTheSamTransform",
      "Effect": "Allow",
      "Action": "cloudformation:CreateChangeSet",
      "Resource": "arn:aws:cloudformation:ap-southeast-1:aws:transform/Serverless-2016-10-31"
    },
    {
      "Sid": "ManageTheResources",
      "Effect": "Allow",
      "Action": [
        "dynamodb:*",
        "lambda:*",
        "logs:*",
        "cloudwatch:*"
      ],
      "Resource": [
        "arn:aws:dynamodb:ap-southeast-1:*:table/dva-lab-*",
        "arn:aws:lambda:ap-southeast-1:*:function:dva-lab-*",
        "arn:aws:logs:ap-southeast-1:*:log-group:/aws/lambda/dva-lab-*",
        "arn:aws:cloudwatch:ap-southeast-1:*:alarm:dva-lab-*"
      ]
    },
    {
      "Sid": "FindLogGroups",
      "Effect": "Allow",
      "Action": "logs:DescribeLogGroups",
      "Resource": "*"
    },
    {
      "Sid": "DeleteTheTableOfTheCdk",
      "Effect": "Allow",
      "Action": "application-autoscaling:DeregisterScalableTarget",
      "Resource": "arn:aws:application-autoscaling:ap-southeast-1:*:scalable-target/*",
      "Condition": {
        "StringEquals": {
          "application-autoscaling:service-namespace": "dynamodb"
        }
      }
    },
    {
      "Sid": "ManageTheRole",
      "Effect": "Allow",
      "Action": [
        "iam:CreateRole",
        "iam:DeleteRole",
        "iam:GetRole",
        "iam:PassRole",
        "iam:AttachRolePolicy",
        "iam:DetachRolePolicy",
        "iam:GetRolePolicy",
        "iam:PutRolePolicy",
        "iam:DeleteRolePolicy",
        "iam:ListRolePolicies",
        "iam:ListAttachedRolePolicies",
        "iam:TagRole",
        "iam:UntagRole"
      ],
      "Resource": "arn:aws:iam::*:role/dva-lab-count*"
    }
  ]
}
```

Policy-টি শুধু `dva-lab-` দিয়ে শুরু হওয়া নাম allow করে। ল্যাব শেষ হলেই role-টি মুছে ফেলুন: এটি role তৈরি করতে পারে, আর সেটি শক্তিশালী একটি permission।

- [ ] Bucket-এ `count.zip` আছে
- [ ] `dva-lab-cfn-role` role আছে

## লেভেল 1: আপনার প্রথম stack

**লক্ষ্য:** একটি file-কে চলমান application বানানো।

### তত্ত্ব: Template, stack ও ক্রম

**Template** হলো একটি text file, যাতে resource-এর বর্ণনা থাকে। CloudFormation তা থেকে যা বানায়, সেটি **stack**। আপনি বদলাবেন template, কখনো resource নয়।

কোনটির পর কোনটি তৈরি হবে, তা আপনাকে বলতে হয় না। CloudFormation দেখে যে function-এ role ও table-এর উল্লেখ আছে, তাই আগে সেগুলো বানায়।

নামও আপনাকে দিতে হয় না। CloudFormation নিজেই নাম বানায়, আর সেটি ভালো: একই template থেকে দ্বিতীয় stack বানালে প্রথমটির সঙ্গে নাম মিলে যায় না।

Template-এ resource-গুলোকে জোড়া দেয় দুটি function:

| আপনি লেখেন | আপনি পান |
| --- | --- |
| `!Ref Visits` | Table-এর **নাম**। Parameter হলে তার মান |
| `!GetAtt Visits.Arn` | Table-এর **ARN** |

### ধাপ 1.1: Template upload করুন

আগে `Resources` অংশটি পড়ুন। বাকি section-গুলো একে নমনীয় করে। তারপর block-টি CloudShell-এ paste করুন:

```bash
cd ~/dva-iac-lab && . ./lab.env
cat > stack.yaml <<'EOF'
AWSTemplateFormatVersion: "2010-09-09"
Description: DVA lab - a visit counter

Parameters:
  Runtime:
    Type: String
    Default: python3.13
    AllowedValues: [python3.13, nodejs24.x]
  Handler:
    Type: String
    Default: lambda_function.lambda_handler
    AllowedValues: [lambda_function.lambda_handler, index.handler]
  CodeBucket:
    Type: String
  Stage:
    Type: String
    AllowedValues: [dev, prod]
    Default: dev
  Reserved:
    Type: Number
    Default: 0
    Description: Reserved concurrency, or 0 for none

Mappings:
  Size:
    dev:
      Memory: 128
    prod:
      Memory: 256

Conditions:
  IsProd: !Equals [!Ref Stage, prod]
  NoReserved: !Equals [!Ref Reserved, 0]

Resources:
  Visits:
    Type: AWS::DynamoDB::Table
    DeletionPolicy: RetainExceptOnCreate
    UpdateReplacePolicy: Retain
    Properties:
      BillingMode: PAY_PER_REQUEST
      AttributeDefinitions:
        - AttributeName: id
          AttributeType: S
      KeySchema:
        - AttributeName: id
          KeyType: HASH

  CountRole:
    Type: AWS::IAM::Role
    Properties:
      AssumeRolePolicyDocument:
        Version: "2012-10-17"
        Statement:
          - Effect: Allow
            Principal:
              Service: lambda.amazonaws.com
            Action: sts:AssumeRole
      ManagedPolicyArns:
        - !Sub "arn:${AWS::Partition}:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
      Policies:
        - PolicyName: count
          PolicyDocument:
            Version: "2012-10-17"
            Statement:
              - Effect: Allow
                Action: dynamodb:UpdateItem
                Resource: !GetAtt Visits.Arn

  Count:
    Type: AWS::Lambda::Function
    Properties:
      Code:
        S3Bucket: !Ref CodeBucket
        S3Key: count.zip
      Handler: !Ref Handler
      Runtime: !Ref Runtime
      Architectures: [arm64]
      Role: !GetAtt CountRole.Arn
      Timeout: 10
      MemorySize: !FindInMap [Size, !Ref Stage, Memory]
      ReservedConcurrentExecutions: !If [NoReserved, !Ref "AWS::NoValue", !Ref Reserved]
      Environment:
        Variables:
          STAGE: !Ref Stage
          TABLE: !Ref Visits

  CountLogs:
    Type: AWS::Logs::LogGroup
    Properties:
      LogGroupName: !Sub "/aws/lambda/${Count}"
      RetentionInDays: 7

  ErrorAlarm:
    Type: AWS::CloudWatch::Alarm
    Condition: IsProd
    Properties:
      Namespace: AWS/Lambda
      MetricName: Errors
      Dimensions:
        - Name: FunctionName
          Value: !Ref Count
      Statistic: Sum
      Period: 60
      EvaluationPeriods: 1
      Threshold: 1
      ComparisonOperator: GreaterThanOrEqualToThreshold
      TreatMissingData: notBreaching

Outputs:
  FunctionName:
    Value: !Ref Count
  TableName:
    Value: !Ref Visits
    Export:
      Name: !Sub "${AWS::StackName}-table"
EOF
```

এটি আপনার bucket-এ upload করুন:

```bash
aws s3 cp stack.yaml "s3://$BUCKET/stack.yaml"
```

### ধাপ 1.2: Stack তৈরি করুন

1. এই **quick create** link খুলুন। `YOUR-BUCKET` দুই জায়গাতেই বদলান:

```text
https://ap-southeast-1.console.aws.amazon.com/cloudformation/home?region=ap-southeast-1#/stacks/create/review?templateURL=https://YOUR-BUCKET.s3.ap-southeast-1.amazonaws.com/stack.yaml&stackName=dva-lab-count&param_CodeBucket=YOUR-BUCKET
```

::: python
2. Bucket আগে থেকেই লেখা আছে। Runtime `python3.13` আর handler `lambda_function.lambda_handler` রাখুন।
:::

::: node
2. Bucket আগে থেকেই লেখা আছে। Runtime `nodejs24.x` আর handler `index.handler` বেছে নিন।
:::

3. Stage `dev` আর reserved concurrency `0` রাখুন।
4. **Permissions**-এ `dva-lab-cfn-role` বেছে নিন।
5. CloudFormation IAM resource তৈরি করতে পারে, এমন লেখা ঘরে টিক দিন, তারপর **Create stack** চাপুন। টিক-টি আপনার স্বাক্ষর: আপনি জানেন যে এই template একটি role তৈরি করে।

> **"Upload a template file" কেন নয়?** সেটিও চলে, কিন্তু তখন CloudFormation নিজের একটি bucket তৈরি করে, যার নাম `cf-templates-` দিয়ে শুরু। Stack মুছলেও সেটি থেকে যায়।

### ধাপ 1.3: কী করেছে দেখুন, আর গুনুন

1. **Events** tab খুলুন। **Timeline view** বেছে নিন।

![কে কার জন্য অপেক্ষা করেছে, timeline তা দেখায়। Table ও role তৈরি হওয়ার পরই function শুরু হয়।](images/iac/timeline.webp)

2. **Outputs** tab খুলে `FunctionName`-এর মান copy করুন।
3. **Lambda**-য় এই function খুলুন। এই event দিয়ে দুবার test করুন:

```json
{ "page": "home" }
```

উত্তর আসে `"visits": 1`, তারপর `"visits": 2`।

- [ ] Counter গুনছে
- [ ] Timeline-এ function-এর আগে table খুঁজে পান

> **পরীক্ষার সূত্র:** `Ref` একটি resource-এর মূল পরিচয় দেয়: table ও function-এর ক্ষেত্রে সেটি **নাম**। ARN-এর জন্য `!GetAtt`। IAM resource সহ template-এর জন্য `CAPABILITY_IAM` লাগে, আর role-এর নাম নিজে দিলে `CAPABILITY_NAMED_IAM`।

## লেভেল 2: একটি template, দুটি stage

**লক্ষ্য:** development ও production-এর জন্য একই file।

### তত্ত্ব: Template-এর section

| Section | এই template-এ |
| --- | --- |
| **Parameters** | Deploy-এর সময়কার প্রশ্ন: `Stage`, `Runtime`, `Reserved` |
| **Mappings** | একটি নির্দিষ্ট সারণি: `dev`-এ 128 MB, `prod`-এ 256 MB |
| **Conditions** | Alarm থাকবে কি না, `IsProd` ঠিক করে |
| **Resources** | একমাত্র section, যা সব template-এ লাগে |
| **Outputs** | ফলাফল, আপনার বা অন্য stack-এর জন্য |

`!Ref "AWS::NoValue"` একটি কাজের কৌশল: এটি দিলে property-টি উধাও হয়ে যায়, যেন কখনো লেখাই হয়নি। এখানে parameter 0 হলে এটি reserved concurrency বাদ দেয়।

### ধাপ 2.1: Production

1. এই link খুলুন। `YOUR-BUCKET` দুই জায়গাতেই বদলান:

```text
https://ap-southeast-1.console.aws.amazon.com/cloudformation/home?region=ap-southeast-1#/stacks/create/review?templateURL=https://YOUR-BUCKET.s3.ap-southeast-1.amazonaws.com/stack.yaml&stackName=dva-lab-count-prod&param_CodeBucket=YOUR-BUCKET&param_Stage=prod
```

2. ধাপ 1.2-এর মতো আপনার runtime ও handler বাছুন, stage `prod` আছে কি না দেখুন, role বেছে নিন, টিক দিন, আর stack তৈরি করুন।
3. **Outputs** থেকে নাম নিয়ে নতুন function test করুন। Production আবার 1 থেকে শুরু করে, কারণ তার নিজের table আছে।
4. দুটি stack-এর **Resources** tab মিলিয়ে দেখুন। Production-এ একটি resource বেশি: `ErrorAlarm`।

- [ ] দুটি stack, একটি file, আর alarm মাত্র একটি

> **পরীক্ষার সূত্র:** "একই template, কিন্তু resource-টি শুধু production-এ চাই" মানে **condition**। "প্রতিটি stage বা Region-এ আলাদা মান" মানে **mapping**।

## লেভেল 3: ঝাঁপ দেওয়ার আগে দেখুন

**লক্ষ্য:** নিরীহ পরিবর্তন আর বিপজ্জনক পরিবর্তন আলাদা করতে পারা।

### তত্ত্ব: Update, replace, আর data-র কী হয়

কিছু property CloudFormation জায়গায় রেখেই বদলাতে পারে। অন্যগুলোর জন্য তাকে **নতুন** একটি resource তৈরি করে পুরোনোটি সরাতে হয়। একেই বলে **replacement**। Function-এর ক্ষেত্রে তা প্রায় টেরই পাওয়া যায় না। Table-এর ক্ষেত্রে নতুনটি **খালি**।

**Change set** কিছু ঘটার আগেই পরিকল্পনাটি দেখায়। **Replacement** column-এ যা দেখা যায়:

| মান | মানে |
| --- | --- |
| `False` | জায়গায় রেখেই বদলাবে |
| `True` | Replace হবে |
| `Conditional` | Replace হতে পারে। CloudFormation আগে থেকে নিশ্চিত বলতে পারে না। **একে `True` ধরে নিন** |

কেউ না দেখলেও দুটি setting data বাঁচায়:

- **`UpdateReplacePolicy: Retain`** replace হওয়ার সময় পুরোনো table রেখে দেয়।
- **`DeletionPolicy: RetainExceptOnCreate`** stack মুছলেও table রেখে দেয়, কিন্তু একেবারে প্রথমবার তৈরি করতে গিয়ে ব্যর্থ হলে রাখে না। সাধারণ `Retain` তখনও একটি খালি table ফেলে রাখত।

### ধাপ 3.1: একটি নিরীহ পরিবর্তন

1. Development stage-কে বেশি memory দিন। CloudShell-এ:

```bash
cd ~/dva-iac-lab && . ./lab.env
sed -i 's/Memory: 128/Memory: 192/' stack.yaml
```

বদলানো template-টি upload করুন:

```bash
aws s3 cp stack.yaml "s3://$BUCKET/stack.yaml"
```

2. CloudFormation-এ `dva-lab-count` stack খুলুন। **Stack actions**, **Create a change set** চাপুন।
3. **Standard change set** রাখুন। **Replace existing template** বাছুন, আর আপনার bucket-এর নাম বসিয়ে এই ঠিকানা দিন:

```text
https://YOUR-BUCKET.s3.ap-southeast-1.amazonaws.com/stack.yaml
```

![দ্বিতীয় ধরনটি drift-এর জন্য, সেটি লেভেল 5-এ আসবে।](images/iac/change-set-type.webp)

4. শেষ পাতা পর্যন্ত **Next** চাপুন। Change set-এর নাম দিন `memory`, parameter যেমন আছে রাখুন, IAM resource-এর ঘরে টিক দিন। তারপর change set তৈরি করুন।
5. Status `CREATE_COMPLETE` হওয়া পর্যন্ত অপেক্ষা করুন। একটি মাত্র line আছে: **Modify**, `Count`, replacement `False`।
6. **Execute changeset** চাপুন, আর নিশ্চিত করুন। Stack update হয়।

### ধাপ 3.2: একটি বিপজ্জনক পরিবর্তন

এক সহকর্মীর মনে হলো, table-এর key-র নাম `page` হওয়া উচিত।

1. CloudShell-এ:

```bash
cd ~/dva-iac-lab && . ./lab.env
sed 's/AttributeName: id/AttributeName: page/' stack.yaml > stack-key.yaml
```

বদলানো কপিটি upload করুন:

```bash
aws s3 cp stack-key.yaml "s3://$BUCKET/stack-key.yaml"
```

2. একইভাবে দ্বিতীয় একটি change set তৈরি করুন, নাম `key`, ঠিকানায় `stack-key.yaml`। **এটি execute করবেন না।**

![Table replace হতে পারে। এই ছোট শব্দটিই একমাত্র সতর্কতা।](images/iac/replacement.webp)

`Visits`-এর line-এ লেখা **Conditional**। কী ঘটে দেখতে আমরা stack-এর একটি কপিতে ঠিক এই পরিবর্তনটি execute করেছি। Table **সত্যিই** replace হয়েছে: function নতুন, খালি একটি table ব্যবহার করেছে, আর পুরোনোটি রয়ে গেছে শুধু `UpdateReplacePolicy`-র কারণে।

3. `Visits` বেছে নিয়ে পুরোনো ও নতুন property-র পার্থক্য দেখুন।
4. Stack-এর **Changesets** tab-এ ফিরে `key` change set মুছে ফেলুন।

- [ ] সম্ভাব্য replacement খুঁজে পেয়েছেন, আর সেটি execute করেননি

> **পরীক্ষার সূত্র:** "কিছু ঘটার আগেই দেখা দরকার, update কোনো resource replace করবে কি না", এর মানে **change set**।

## লেভেল 4: নরমভাবে পড়া

**লক্ষ্য:** একটি ব্যর্থতা ঘটানো, কারণ পড়া, আর কী বাকি থাকে দেখা।

### তত্ত্ব: Rollback কী করে

Default হিসেবে একটি update হয় পুরোটা হয়, নয়তো কিছুই হয় না। একটি resource ব্যর্থ হলে CloudFormation বাকি সবগুলোও ফিরিয়ে নেয়। নতুন stack-এর ফেরার মতো আগের কোনো অবস্থা নেই। তাই CloudFormation যা বানিয়েছিল তা মুছে ফেলে, আর খালি stack-টি আপনার পড়ার জন্য রেখে দেয়।

| Status | মানে | এখন কী? |
| --- | --- | --- |
| `UPDATE_ROLLBACK_COMPLETE` | শেষ ভালো অবস্থায় ফিরেছে। **সুস্থ** | Template ঠিক করে আবার deploy করুন |
| `ROLLBACK_COMPLETE` | প্রথমবার তৈরি করা ব্যর্থ হয়েছে | Stack মুছে আবার তৈরি করুন |
| `UPDATE_ROLLBACK_FAILED` | Rollback নিজেও আটকে গেছে | যা আটকাচ্ছে তা ঠিক করে **Continue update rollback** |
| `DELETE_FAILED` | কিছু একটা মোছা যাচ্ছে না, যেমন file সহ একটি bucket | খালি করুন বা রেখে দিন, তারপর আবার মুছুন |

### ধাপ 4.1: একটি ব্যর্থ update

Function-এর জন্য আপনি 5,000 concurrent execution reserve করবেন। Account-এ এত নেই। একই সঙ্গে একটি নিরীহ জিনিসও বদলাবেন, timeout।

1. CloudShell-এ:

```bash
cd ~/dva-iac-lab && . ./lab.env
sed 's/Timeout: 10/Timeout: 20/' stack.yaml > stack-20.yaml
```

বদলানো কপিটি upload করুন:

```bash
aws s3 cp stack-20.yaml "s3://$BUCKET/stack-20.yaml"
```

2. `dva-lab-count` stack খুলুন। **Update stack** চাপুন, আর change set ছাড়া **direct update** বেছে নিন।
3. Template-এর জায়গায় `stack-20.yaml`-এর ঠিকানা দিন। পরের পাতায় `Reserved` `5000` করুন। শেষ পর্যন্ত যান, টিক দিন, আর submit করুন।

### ধাপ 4.2: একটি ব্যর্থ creation

1. এই link খুলুন। `YOUR-BUCKET` দুই জায়গাতেই বদলান:

```text
https://ap-southeast-1.console.aws.amazon.com/cloudformation/home?region=ap-southeast-1#/stacks/create/review?templateURL=https://YOUR-BUCKET.s3.ap-southeast-1.amazonaws.com/stack.yaml&stackName=dva-lab-count-try&param_CodeBucket=YOUR-BUCKET&param_Reserved=5000
```

2. আগের মতো runtime, handler ও role বেছে নিয়ে stack তৈরি করুন।

### ধাপ 4.3: কারণ পড়ুন

দুটি stack থামা পর্যন্ত অপেক্ষা করুন। `dva-lab-count`-এর **Events** tab খুলুন, আর লাল message-টি খুলুন:

![বাঁ দিকে দুই ধরনের ব্যর্থতা। ডান দিকে সহজ ভাষায় কারণ।](images/iac/failure.webp)

- Event-এর লম্বা তালিকায় **সবার আগের** ব্যর্থতাটিই কারণ, বাকিগুলো তার ফল। **Table view**-তে নতুন event ওপরে থাকে, তাই কারণটি নিচের দিকে। **View root cause** বোতাম সেটি খুঁজে দেয়।
- Lambda-য় function-টি খুলুন। Timeout এখনো 10 সেকেন্ড, যদিও ওই পরিবর্তনে কোনো ভুল ছিল না। আর function এখনো গুনছে।

এবার `dva-lab-count-try` stack মুছে ফেলুন। এটি আর update করা যায় না।

- [ ] Event-এ কারণটি খুঁজে পেয়েছেন
- [ ] দুটি ব্যর্থতা কেন আলাদা অবস্থায় শেষ হলো, বলতে পারেন

> **পরীক্ষার সূত্র:** `ROLLBACK_COMPLETE` অবস্থার stack শুধু **মোছা** যায়। `UPDATE_ROLLBACK_COMPLETE` অবস্থার stack আবার update করা যায়।

## লেভেল 5: কেউ হাতে বদলে দিয়েছে

**লক্ষ্য:** template-এ নেই, এমন একটি পরিবর্তন খুঁজে বের করা।

### তত্ত্ব: Drift

**Drift** হলো template আর আসল resource-এর মধ্যে পার্থক্য। কেউ সরাসরি resource বদলালে এটি হয়।

একই template আবার deploy করলে এটি ঠিক হয় **না**। CloudFormation নতুন template মিলিয়ে দেখে **পুরোনো template**-এর সঙ্গে, আর সে দুটি সমান। তাই তার চোখে করার কিছু নেই।

**Drift-aware change set** আলাদা। এটি template মিলিয়ে দেখে **আসল** resource-এর সঙ্গে।

### ধাপ 5.1: রাতের পরিবর্তন

এক সহকর্মী সরাসরি function-এর memory বাড়িয়ে দিলেন:

1. Lambda-য় `dva-lab-count` stack-এর function খুলুন।
2. **Configuration**, **General configuration**-এ memory `1024` MB করে save করুন।

### ধাপ 5.2: খুঁজে বের করুন

1. CloudFormation-এ `dva-lab-count` খুলুন। **Stack actions**, **Detect drift** চাপুন।
2. প্রায় 15 সেকেন্ড পর **Stack actions**, **View drift results** চাপুন।

![Function-টি CloudFormation-এর বাইরে বদলানো হয়েছে। সঠিক মেরামতের উপায় console নিজেই দেখায়।](images/iac/drift.webp)

3. `Count` বেছে নিয়ে **View drift details** চাপুন। CloudFormation আশা করেছিল `192`, পেয়েছে `1024`।

ফল `IN_SYNC` হলে বুঝবেন, detection আপনার পরিবর্তনের আগেই হয়ে গেছে। আবার **Detect stack drift** চাপুন।

### ধাপ 5.3: মেরামত করুন

1. আগে সহজ উপায়টি চেষ্টা করুন। **Update stack** চেপে direct update নিন, আগের template ও আগের মান রাখুন। CloudFormation জানায়, **no updates are to be performed**।
2. Drift-এর ফল আবার খুলুন, আর নীল message-এর **Create a change set** চাপুন। **Drift-aware change set** আগে থেকেই বাছা আছে।
3. সবকিছু যেমন আছে রাখুন, শেষ পর্যন্ত **Next** চাপুন, টিক দিন, আর change set তৈরি করুন।
4. একটি line দেখা যায়: **Modify**, `Count`, drift status **Drifted**। এটি execute করুন।
5. আরেকবার drift detect করুন। Status এখন `IN_SYNC`, আর function-এর memory আবার 192 MB।

- [ ] Drift খুঁজে পেয়েছেন, আর দূর করেছেন
- [ ] সাধারণ deployment কেন পারেনি, বলতে পারেন

> **পরীক্ষার সূত্র:** "CloudFormation-এর বাইরে resource বদলানো হয়েছে কি না জানা দরকার", এর মানে **drift detection**। এটি শুধু জানায়, নিজে থেকে কিছু ঠিক করে না।

## লেভেল 6: যে stack-গুলো ভাগাভাগি করে

**লক্ষ্য:** অন্য stack-এর একটি মান ব্যবহার করা, আর সেটি কীভাবে সুরক্ষিত থাকে দেখা।

### তত্ত্ব: Export ও import

Counter-এর stack তার table-এর নাম **export** করে: template-এর শেষটা দেখুন। অন্য একটি stack, হয়তো অন্য কোনো team-এর, `!ImportValue` দিয়ে সেটি পড়ে।

যতক্ষণ কেউ মানটি import করছে, CloudFormation প্রথম stack মুছতে বা export বদলাতে দেয় না। এটিই সুরক্ষা, আবার এটিই দাম: stack দুটি এখন একে অন্যের সঙ্গে বাঁধা। আলগা সংযোগ চাইলে মানটি Parameter Store-এ রাখুন।

Export কাজ করে **একটি account ও একটি Region**-এর ভেতরে, আর সেখানে তার নাম অনন্য হতে হয়। নতুন একটি function, `Fn::GetStackOutput`, export ছাড়াই output পড়তে পারে, অন্য account বা Region থেকেও। কিন্তু এটি দুর্বল সংযোগ: প্রথম stack মোছা এটি আটকায় না।

### ধাপ 6.1: নামটি import করুন

1. CloudShell-এ:

```bash
cd ~/dva-iac-lab && . ./lab.env
cat > watch.yaml <<'EOF'
AWSTemplateFormatVersion: "2010-09-09"
Description: DVA lab - watches the counter's table

Resources:
  SlowDown:
    Type: AWS::CloudWatch::Alarm
    Properties:
      Namespace: AWS/DynamoDB
      MetricName: WriteThrottleEvents
      Dimensions:
        - Name: TableName
          Value: !ImportValue dva-lab-count-table
      Statistic: Sum
      Period: 60
      EvaluationPeriods: 1
      Threshold: 1
      ComparisonOperator: GreaterThanOrEqualToThreshold
      TreatMissingData: notBreaching
EOF
```

এটি আপনার bucket-এ upload করুন:

```bash
aws s3 cp watch.yaml "s3://$BUCKET/watch.yaml"
```

2. এই link খুলুন। `YOUR-BUCKET` বদলান, role বেছে নিন, আর stack তৈরি করুন:

```text
https://ap-southeast-1.console.aws.amazon.com/cloudformation/home?region=ap-southeast-1#/stacks/create/review?templateURL=https://YOUR-BUCKET.s3.ap-southeast-1.amazonaws.com/watch.yaml&stackName=dva-lab-watch
```

3. বাঁ দিকের menu থেকে **Exports** খুলুন। `dva-lab-count-table` খুলুন। কোন stack এটি import করে, পাতায় তা লেখা আছে।

### ধাপ 6.2: Counter মোছার চেষ্টা করুন

1. `dva-lab-count` stack খুলে **Delete stack** চাপুন। নিশ্চিত করতে তার নাম লিখুন।
2. কয়েক সেকেন্ড অপেক্ষা করে **Stack info** tab খুলুন। **Status reason** পড়ুন।

![CloudFormation মানা করে, আর কোন stack বাধা দিচ্ছে তা-ও বলে।](images/iac/refused.webp)

Stack-টি এখনো আছে, আর এখনো গুনছে।

- [ ] মোছার চেষ্টা আটকে গেছে, আর export-টি কে ব্যবহার করছে বলতে পারেন

> **পরীক্ষার সূত্র:** একই account ও Region-এ stack-এর মধ্যে মান ভাগ করা: `Export` ও `Fn::ImportValue`।

## লেভেল 7: একই application SAM দিয়ে

**লক্ষ্য:** SAM আপনার হয়ে কী লেখে, দেখা।

### তত্ত্ব: একটি transform

**SAM** হলো serverless template লেখার ছোট উপায়। `Transform: AWS::Serverless-2016-10-31` লাইনটির কারণে CloudFormation template-টিকে সাধারণ resource-এ বিস্তার করে। ফল একটি সাধারণ stack, যাতে event, change set ও drift সবই আছে।

সাধারণত মানুষ নিজের computer-এ SAM CLI দিয়ে কাজ করে:

| Command | কী করে |
| --- | --- |
| `sam build` | Dependency সহ code প্রস্তুত করে |
| `sam deploy --guided` | Code upload করে, আর stack তৈরি বা update করে |
| `sam local invoke` | আপনার computer-এ container-এর ভেতর function চালায় |

আপনার code আগে থেকেই S3-তে আছে, তাই এখানে console-ই যথেষ্ট।

### ধাপ 7.1: Deploy করুন

1. CloudShell-এ:

```bash
cd ~/dva-iac-lab && . ./lab.env
cat > sam.yaml <<'EOF'
AWSTemplateFormatVersion: "2010-09-09"
Transform: AWS::Serverless-2016-10-31
Description: DVA lab - the visit counter with SAM

Parameters:
  Runtime:
    Type: String
    Default: python3.13
    AllowedValues: [python3.13, nodejs24.x]
  Handler:
    Type: String
    Default: lambda_function.lambda_handler
    AllowedValues: [lambda_function.lambda_handler, index.handler]
  CodeBucket:
    Type: String

Resources:
  Visits:
    Type: AWS::Serverless::SimpleTable

  Count:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri:
        Bucket: !Ref CodeBucket
        Key: count.zip
      Handler: !Ref Handler
      Runtime: !Ref Runtime
      Architectures: [arm64]
      MemorySize: 128
      Timeout: 10
      Environment:
        Variables:
          STAGE: sam
          TABLE: !Ref Visits
      Policies:
        - Version: "2012-10-17"
          Statement:
            - Effect: Allow
              Action: dynamodb:UpdateItem
              Resource: !GetAtt Visits.Arn

Outputs:
  FunctionName:
    Value: !Ref Count
EOF
```

এটি আপনার bucket-এ upload করুন:

```bash
aws s3 cp sam.yaml "s3://$BUCKET/sam.yaml"
```

2. এই link খুলুন। `YOUR-BUCKET` দুই জায়গাতেই বদলান:

```text
https://ap-southeast-1.console.aws.amazon.com/cloudformation/home?region=ap-southeast-1#/stacks/create/review?templateURL=https://YOUR-BUCKET.s3.ap-southeast-1.amazonaws.com/sam.yaml&stackName=dva-lab-count-sam&param_CodeBucket=YOUR-BUCKET
```

3. আপনার runtime, handler ও role বেছে নিন। এবার আরেকটি ঘরে টিক দিতে হয়, **`CAPABILITY_AUTO_EXPAND`**: আপনি মেনে নিচ্ছেন যে একটি transform আপনার template বদলাবে। Stack তৈরি করুন।
4. **Outputs** থেকে নাম নিয়ে function test করুন। উত্তরে stage `sam` থাকে।

### ধাপ 7.2: যা আপনি লেখেননি, খুঁজুন

1. **Resources** tab খুলুন। আপনি দুটি resource লিখেছিলেন, পেয়েছেন **তিনটি**: `CountRole` role-টি SAM লিখেছে।
2. **Template** tab খুলুন, আর **View processed template** চালু করুন। CloudFormation আসলে এটিই deploy করেছে।

![Template-এ দুটি resource, stack-এ তিনটি।](images/iac/sam.webp)

- [ ] যে resource আপনি লেখেননি, তার নাম বলতে পারেন

> **পরীক্ষার সূত্র:** `Transform: AWS::Serverless-2016-10-31` মানে SAM template। Change set ছাড়া সরাসরি stack তৈরি করলে `CAPABILITY_AUTO_EXPAND` লাগে।

## লেভেল 8: একই application CDK দিয়ে

**লক্ষ্য:** এমন একটি program লেখা, যা template লেখে।

### তত্ত্ব: Construct, synthesis ও bootstrapping

**CDK** দিয়ে আপনি একটি programming language-এ resource বর্ণনা করেন। `TableV2` ও `Function` হলো **construct**: যুক্তিসংগত default সহ তৈরি অংশ। `grant` আপনার হয়ে policy লেখে, আর শুধু আপনার বলা action-এর জন্যই।

**Synthesis** আপনার program চালিয়ে একটি CloudFormation template লেখে। এর জন্য কোনো AWS call লাগে না।

সাধারণত এরপর `cdk deploy` আপনার code upload করে stack তৈরি করে। তার জন্য প্রতিটি Region-এ account-কে একবার `cdk bootstrap` দিয়ে **bootstrap** করতে হয়। এতে `CDKToolkit` নামে একটি stack তৈরি হয়, যাতে থাকে একটি bucket, image-এর জন্য একটি repository, আর কয়েকটি role। Default হিসেবে সেগুলোর একটির administrator অধিকার থাকে। **এই ল্যাবে তার দরকার নেই**, কারণ আপনার code আগে থেকেই S3-তে আছে। Program-এ সেটি বলা আছে `BootstraplessSynthesizer` দিয়ে।

| | CloudFormation | SAM | CDK |
| --- | --- | --- | --- |
| আপনি লেখেন | YAML বা JSON | আরও ছোট YAML | একটি program |
| যেখানে ভালো | সবকিছু, পূর্ণ নিয়ন্ত্রণ সহ | Serverless application | Loop, test ও ভাগ করা অংশ |
| আগাম দর্শন | Change set | Change set | `cdk diff` |
| প্রস্তুতি | `package` | `sam build` | `cdk synth` |
| শেষ পর্যন্ত | **একটি stack** | **একটি stack** | **একটি stack** |

### ধাপ 8.1: Program

এই block CloudShell-এ paste করুন। Install হতে কয়েক মিনিট লাগে। এটি `/tmp` folder-এ যায়, কারণ CDK বেশ বড়, আর CloudShell-এ আপনার home folder-এ মাত্র 1 GB জায়গা। Session শেষ হলে CloudShell `/tmp` খালি করে দেয়। তেমন হলে এই block আবার paste করুন।

::: python
```bash
mkdir -p /tmp/dva-iac-cdk && cd /tmp/dva-iac-cdk && . ~/dva-iac-lab/lab.env
python3 -m venv .venv
.venv/bin/pip install --quiet aws-cdk-lib constructs
echo '{ "app": ".venv/bin/python app.py" }' > cdk.json
cat > app.py <<'EOF'
import os

from aws_cdk import App, BootstraplessSynthesizer, CfnOutput, Duration, RemovalPolicy, Stack
from aws_cdk import aws_dynamodb as dynamodb
from aws_cdk import aws_lambda as lambda_
from aws_cdk import aws_s3 as s3


class CounterStack(Stack):
    def __init__(self, scope, name):
        super().__init__(scope, name, synthesizer=BootstraplessSynthesizer())
        bucket = s3.Bucket.from_bucket_name(self, "Code", os.environ["BUCKET"])
        visits = dynamodb.TableV2(
            self, "Visits",
            partition_key=dynamodb.Attribute(name="id", type=dynamodb.AttributeType.STRING),
            removal_policy=RemovalPolicy.DESTROY,
        )
        count = lambda_.Function(
            self, "Count",
            code=lambda_.Code.from_bucket(bucket, "count.zip"),
            handler="lambda_function.lambda_handler",
            runtime=lambda_.Runtime.PYTHON_3_13,
            architecture=lambda_.Architecture.ARM_64,
            timeout=Duration.seconds(10),
            environment={"STAGE": "cdk", "TABLE": visits.table_name},
        )
        visits.grant(count, "dynamodb:UpdateItem")
        CfnOutput(self, "FunctionName", value=count.function_name)


app = App()
CounterStack(app, "dva-lab-count-cdk")
app.synth()
EOF
```
:::

::: node
```bash
mkdir -p /tmp/dva-iac-cdk && cd /tmp/dva-iac-cdk && . ~/dva-iac-lab/lab.env
npm init -y > /dev/null
npm install --silent aws-cdk-lib constructs
echo '{ "app": "node app.mjs" }' > cdk.json
cat > app.mjs <<'EOF'
import {
  App, BootstraplessSynthesizer, CfnOutput, Duration, RemovalPolicy, Stack,
} from "aws-cdk-lib";
import * as dynamodb from "aws-cdk-lib/aws-dynamodb";
import * as lambda from "aws-cdk-lib/aws-lambda";
import * as s3 from "aws-cdk-lib/aws-s3";

class CounterStack extends Stack {
  constructor(scope, name) {
    super(scope, name, { synthesizer: new BootstraplessSynthesizer() });
    const bucket = s3.Bucket.fromBucketName(this, "Code", process.env.BUCKET);
    const visits = new dynamodb.TableV2(this, "Visits", {
      partitionKey: { name: "id", type: dynamodb.AttributeType.STRING },
      removalPolicy: RemovalPolicy.DESTROY,
    });
    const count = new lambda.Function(this, "Count", {
      code: lambda.Code.fromBucket(bucket, "count.zip"),
      handler: "index.handler",
      runtime: new lambda.Runtime("nodejs24.x"),
      architecture: lambda.Architecture.ARM_64,
      timeout: Duration.seconds(10),
      environment: { STAGE: "cdk", TABLE: visits.tableName },
    });
    visits.grant(count, "dynamodb:UpdateItem");
    new CfnOutput(this, "FunctionName", { value: count.functionName });
  }
}

new CounterStack(new App(), "dva-lab-count-cdk");
EOF
```
:::

### ধাপ 8.2: Template বানান

Program-টি চালান, এটিই template লেখে:

```bash
cd /tmp/dva-iac-cdk && . ~/dva-iac-lab/lab.env
npx --yes aws-cdk synth --quiet
```

Template-এর type-গুলো দেখুন:

```bash
grep '"Type": "AWS' cdk.out/dva-lab-count-cdk.template.json
```

Template-টি আপনার bucket-এ upload করুন:

```bash
aws s3 cp cdk.out/dva-lab-count-cdk.template.json "s3://$BUCKET/cdk.json"
```

বেশির ভাগ type আপনার চেনা। `TableV2` তৈরি করে `GlobalTable`: এমন একটি table, যার কপি অন্য Region-এও থাকতে পারে, এখানে আছে মাত্র একটি।

### ধাপ 8.3: Deploy করুন

1. এই link খুলুন। `YOUR-BUCKET` বদলান, role বেছে নিন, টিক দিন, আর stack তৈরি করুন:

```text
https://ap-southeast-1.console.aws.amazon.com/cloudformation/home?region=ap-southeast-1#/stacks/create/review?templateURL=https://YOUR-BUCKET.s3.ap-southeast-1.amazonaws.com/cdk.json&stackName=dva-lab-count-cdk
```

2. **Outputs** থেকে নাম নিয়ে function test করুন। উত্তরে stage `cdk` থাকে।
3. **Resources** tab দেখুন। নামগুলোর শেষে কয়েকটি বাড়তি অক্ষর আছে। নাম যাতে অনন্য থাকে, তাই CDK সেগুলো যোগ করে।

> **নতুন code দিলেন, অথচ কিছুই হলো না?** CloudFormation template মিলিয়ে দেখে, file-এর ভেতরের লেখা নয়। একই key `count.zip`-এ নতুন code upload করলে template একই থাকে, তাই function-এ পুরোনো code-ই থেকে যায়। `sam deploy` ও `cdk deploy`-এ এই সমস্যা হয় না: তারা ভেতরের লেখার একটি fingerprint file-এর নামে বসিয়ে দেয়।

- [ ] বানানো template-এ role-টি খুঁজে পেয়েছেন, অথচ আপনি তা লেখেননি
- [ ] `cdk bootstrap` কীসের জন্য, আর এই ল্যাবে কেন লাগেনি, বোঝাতে পারেন

> **পরীক্ষার সূত্র:** `cdk synth` template লেখে, `cdk diff` চলমান stack-এর সঙ্গে মিলিয়ে দেখে, `cdk deploy` deploy করে, আর `cdk bootstrap` একটি account ও Region-কে একবার প্রস্তুত করে।

## কোনো সমস্যা হলে

| যা দেখছেন | সম্ভাব্য কারণ | যা করবেন |
| --- | --- | --- |
| `Requires capabilities: [CAPABILITY_IAM]` | IAM resource-এর ঘরে টিক দেওয়া হয়নি | টিক দিয়ে আবার submit করুন |
| Template-এর জন্য `S3 error: Access Denied` | Link-এ bucket-এর নাম ভুল | সব জায়গায় `YOUR-BUCKET` বদলান |
| `ROLLBACK_COMPLETE`, আর stack update করা যায় না | প্রথমবার তৈরি করা ব্যর্থ হয়েছে | Event পড়ুন, stack মুছুন, আবার তৈরি করুন |
| `No updates are to be performed` | Template আগের মতোই আছে | নতুন file সত্যিই bucket-এ গেছে কি না দেখুন |
| Event-এ `is not authorized to perform` | Service role-এ একটি permission নেই, বা stack-এর নাম `dva-lab-count` দিয়ে শুরু নয় | নাম ও `build-count` policy দেখুন |
| Function উত্তর দেয় `Unable to import module` বা `Cannot find module` | Runtime ও handler আপনার code-এর সঙ্গে মেলে না | আপনার ভাষার সঠিক মান দিয়ে stack update করুন |
| `Cannot use the jsii package cache` (Python) | CloudShell-এ আপনার home folder-এ অন্যরাও লিখতে পারে, তাই CDK সেখানে নিজের cache রাখতে চায় না | ধাপ 0.2-এর `lab.env` load করুন। সেটি এই cache বন্ধ করে দেয় |
| Circular dependency | দুটি resource একে অন্যের উল্লেখ করে | আলাদা একটি resource দিয়ে চক্রটি ভাঙুন |
| `No export named … found` | ভুল নাম, account বা Region | **Exports** দেখুন |
| মুছতে গেলে `Role … is invalid or cannot be assumed` | Stack-এর আগেই service role মোছা হয়েছে | একই নাম ও policy দিয়ে role আবার তৈরি করুন, তারপর stack মুছুন |

## Clean up

শুধু এই ল্যাবের তৈরি জিনিস মুছুন। নিশ্চিত করার আগে প্রতিটি পাতায় নাম পড়ে নিন। কোনো লেভেল বাদ দিয়ে থাকলে এখানে তার জিনিসগুলোও বাদ দিন।

1. **আগে যে stack import করে:** CloudFormation-এ `dva-lab-watch` মুছুন, আর চলে যাওয়া পর্যন্ত অপেক্ষা করুন।
2. **বাকি stack:** `dva-lab-count`, `dva-lab-count-prod`, `dva-lab-count-sam` ও `dva-lab-count-cdk` মুছুন। `dva-lab-count-try` এখনো থাকলে সেটিও মুছুন। সবগুলো চলে যাওয়া পর্যন্ত অপেক্ষা করুন।
3. **Policy যা রেখে দিয়েছে:** DynamoDB-তে দুটি table রয়ে গেছে, প্রতিটি stage-এর একটি করে। নাম শুরু `dva-lab-count` দিয়ে। `DeletionPolicy` ঠিক এটিই চায়। এগুলো আর কোনো stack-এর নয়, আর কেউ আপনাকে মনে করিয়েও দেবে না। দুটিই মুছুন।
4. **Log:** CloudWatch-এ `/aws/lambda/dva-lab-count` দিয়ে শুরু হওয়া log group-গুলো মুছুন। SAM ও CDK-র function নিজেদের log group নিজেরাই বানিয়েছে, সেগুলো কোনো stack-এর নয়।
5. **Bucket:** S3-তে আপনার `dva-lab-code-` bucket-এর জন্য **Empty**, তারপর **Delete** চাপুন।
6. **Role:** IAM-এ `dva-lab-cfn-role` মুছুন। এটি সবার শেষে করুন, কারণ নিজেদের মুছতে stack-গুলোর এটি লাগে।
7. **File:** CloudShell-এ ল্যাবের folder মুছুন:

```bash
cd ~ && rm -rf ~/dva-iac-lab /tmp/dva-iac-cdk /tmp/npm
```

- [ ] ল্যাবের কোনো stack, table, function, alarm, role বা bucket আর নেই

## Flashcards

- কোন section সব template-এ থাকতেই হবে? :: `Resources`
- Table-এর জন্য `Ref` কী দেয়? :: তার নাম। ARN-এর জন্য `Fn::GetAtt`।
- Change set কী করে? :: Update কী কী করবে তা দেখায়। Execute না করা পর্যন্ত কিছুই বদলায় না।
- `Replacement: True` মানে কী? :: নতুন একটি resource তৈরি হয়, আর কোনো policy না রাখলে পুরোনোটি মুছে যায়।
- Stack মুছলেও table রাখে কোন setting? :: `DeletionPolicy: Retain`
- Replace হওয়ার সময় পুরোনো table রাখে কোন setting? :: `UpdateReplacePolicy: Retain`
- Update ব্যর্থ হলে কী হয়? :: সব শেষ ভালো অবস্থায় ফিরে যায়: `UPDATE_ROLLBACK_COMPLETE`।
- `ROLLBACK_COMPLETE` অবস্থার stack দিয়ে কী করা যায়? :: শুধু পড়া আর মোছা।
- Drift হওয়া resource কীভাবে আগের অবস্থায় আনবেন? :: Drift-aware change set দিয়ে: `--deployment-mode REVERT_DRIFT`। একই template দিয়ে সাধারণ update কিছুই বদলায় না।
- Drift কী? :: আসল resource template থেকে আলাদা, কারণ কেউ CloudFormation-এর বাইরে তা বদলেছে।
- একটি stack অন্যটির output কীভাবে ব্যবহার করে? :: প্রথমটি export করে, দ্বিতীয়টি `Fn::ImportValue` দিয়ে পড়ে। একই account ও Region-এ।
- `Transform: AWS::Serverless-2016-10-31` কী করে? :: এর কারণে CloudFormation SAM-এর ছোট resource-গুলোকে বিস্তৃত করে।
- `cdk synth` কী করে? :: আপনার program চালায়, আর একটি CloudFormation template লেখে।
- `cdk bootstrap` কীসের জন্য? :: প্রতিটি account ও Region-এ একবার একটি bucket ও কিছু role প্রস্তুত করতে।

## Sources

- [Change sets](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/using-cfn-updating-stacks-changesets.html)
- [DeletionPolicy](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/aws-attribute-deletionpolicy.html)
- [UpdateReplacePolicy](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/aws-attribute-updatereplacepolicy.html)
- [Drift](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/using-cfn-stack-drift.html)
- [Drift-aware change sets](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/drift-aware-change-sets.html)
- [Exports](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/using-cfn-stack-exports.html)
- [Troubleshooting CloudFormation](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/troubleshooting.html)
- [What SAM generates for a function](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/sam-specification-generated-resources-function.html)
- [CDK bootstrapping](https://docs.aws.amazon.com/cdk/v2/guide/bootstrapping.html)

## Question 1

**Domain:** Testing and Deployment
**Topic:** Change sets

একজন developer-কে এমন একটি stack update করতে হবে, যাতে গ্রাহকদের data সহ একটি DynamoDB table আছে। অপ্রত্যাশিত replacement-এর কারণে data হারানো চলবে না।

Developer-এর সবার আগে (FIRST) কী করা উচিত?

- A. রাতে deploy করা, যখন গ্রাহক কম
- B. একটি change set তৈরি করে `Replacement`-এর মান দেখা
- C. Drift detection চালানো
- D. Stack মুছে আবার তৈরি করা

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Change set প্রতিটি পরিবর্তন দেখায়, আর কিছু ঘটার আগেই বলে দেয় তা resource replace করবে কি না। দিনের কোন সময়, তা data বাঁচায় না। Drift detection বর্তমান অবস্থাকে template-এর সঙ্গে মেলায়, পরিকল্পিত update দেখে না। Stack মোছা তো সেই ঝুঁকিটাই, যা এড়ানো দরকার।

</details>

## Question 2

**Domain:** Testing and Deployment
**Topic:** Failed creation

একটি নতুন stack-এর প্রথম deployment ব্যর্থ হলো। Template ঠিক করে developer আবার deploy করলেন, আর দেখলেন stack-টি "is in ROLLBACK_COMPLETE state and can not be updated"।

Developer-এর কী করা উচিত?

- A. Stack মুছে আবার deploy করা
- B. `continue-update-rollback` call করা
- C. `UPDATE` ধরনের একটি change set তৈরি করা
- D. Rollback শেষ হওয়া পর্যন্ত অপেক্ষা করা

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** ব্যর্থ creation-এর পর আগের কোনো অবস্থা থাকে না, তাই stack-টি শুধু পড়া আর মোছা যায়। Rollback চালিয়ে যাওয়ার command হলো `UPDATE_ROLLBACK_FAILED`-এর জন্য। Change set-ও একটি update, তাই তা-ও ফিরিয়ে দেওয়া হয়। Rollback তো আগেই শেষ।

</details>

## Question 3

**Domain:** Troubleshooting and Optimization
**Topic:** Drift

একটি function-এর memory তার CloudFormation template-এ যা লেখা, তার চেয়ে বেশি। Developer অপরিবর্তিত template আবার deploy করলেন, কিন্তু memory একই রইল।

কারণ কী?

- A. Lambda memory কমাতে দেয় না
- B. Stack-এর `CAPABILITY_IAM` লাগবে
- C. CloudFormation নতুন template-কে আগেরটির সঙ্গে মেলায়, আর কোনো পরিবর্তন দেখে না
- D. Template-এ drift detection চালু করতে হবে

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** দুই template-এ তফাত না থাকলে কিছুই update হয় না। Drift detection আসল function-এর সঙ্গে তফাতটি দেখাত, কিন্তু এটি template-এর কোনো setting নয়। Memory যেকোনো সময় কমানো যায়, আর capability লাগে শুধু IAM resource-এর জন্য।

</details>

## Question 4

**Domain:** Development with AWS Services
**Topic:** Intrinsic functions

একটি template একটি DynamoDB table ও একটি role তৈরি করে। Role-এর policy-তে table-এর ARN দরকার।

`Resource`-এর জন্য developer কোন মান ব্যবহার করবেন?

- A. `!Ref Table`
- B. `!ImportValue Table`
- C. `!FindInMap [Table, Arn]`
- D. `!GetAtt Table.Arn`

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** `Fn::GetAtt` ARN-এর মতো attribute দেয়। `Ref` দেয় table-এর নাম। `Fn::ImportValue` অন্য stack-এর export পড়ে। `Fn::FindInMap` পড়ে `Mappings` section-এর নির্দিষ্ট মান।

</details>

## Question 5

**Domain:** Testing and Deployment
**Topic:** Choosing a tool

একটি team TypeScript ভালো জানে। তারা একটি loop-এ 12টি প্রায় একই রকম stack তৈরি করতে চায়, আর infrastructure পরীক্ষা করতে চায় তাদের চেনা test tool দিয়ে।

Team-টির কী ব্যবহার করা উচিত?

- A. AWS CDK
- B. প্রতিটি stack-এর জন্য একটি করে CloudFormation template
- C. একটি shell script-এ AWS CLI
- D. Drift detection

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** CDK-তে infrastructure একটি program, তাই loop, ভাগ করা construct ও unit test স্বাভাবিক ব্যাপার। 12টি template-এ একই লেখা বারবার থাকত। আলাদা আলাদা command-এর script-এ rollback নেই, আর তা বর্তমান অবস্থা জানে না। Drift detection শুধু তফাত জানায়।

</details>
