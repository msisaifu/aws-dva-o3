# Infrastructure as code lab in the AWS console

**Domains:** Testing and Deployment, Development with AWS Services, Security

This is the console version of the infrastructure as code lab. You deploy the same small application three times: with CloudFormation, with SAM and with the CDK. In between, you find a dangerous change before it happens, cause a failure on purpose and watch CloudFormation clean up, and catch a change that somebody made by hand. You need nothing but a browser, and the important screens are shown in real screenshots. **Every level starts with the theory, then you do it.** All the code is in **Python and Node.js**.

```flow
**Levels 1 to 2:** one template, two stages
**Levels 3 to 4:** look before you leap, and fall softly
**Levels 5 to 6:** changes by hand, and stacks that share
**Levels 7 to 8:** the same application with SAM and with the CDK
```

The levels have the same numbers and topics as in the [CLI version](iac.html). Doing both is good practice, but clean up one before you start the other, because they use the same names. Every level ends with a checklist, which is a good place to stop.

## Objectives

- [ ] Read and deploy a CloudFormation template with parameters, a mapping and conditions
- [ ] Find a replacement in a change set before it costs you data
- [ ] Read the reason for a failed deployment, and explain what a rollback does
- [ ] Detect drift, and correct it
- [ ] Share a value between two stacks
- [ ] Describe the same application with SAM and with the CDK

## Level 0: Get ready

### What you need

- An AWS account that you use for learning, never one that runs real systems
- An IAM identity that can manage CloudFormation, S3, Lambda, IAM roles, DynamoDB, CloudWatch and logs, and use CloudShell. Don't use the root user.
- A web browser. Nothing has to be installed. CloudShell, a terminal in the console, already has the tools.

New to Lambda? Do the [Lambda console lab](lambda-console.html) first.

> **Choose your language** with the tabs on any code block: Python or Node.js. Stay with it until the end.

> **Cost:** CloudFormation, SAM and the CDK have no charge for the resources in this lab. The functions, tables, logs and small files stay in the free tier or cost a fraction of a cent. The two alarms would cost about US$0.20 for a whole month, and you delete them today.

### Step 0.1: Choose your Region

1. Sign in to the AWS console, open the Region menu at the top right, and choose **Asia Pacific (Singapore)**, `ap-southeast-1`.

The screenshots were taken in December 2026. AWS changes the console often, so a button may have moved. In the pictures and the text, `111122223333` stands for your account number.

### Step 0.2: A bucket and the application

CloudFormation reads templates and code from S3, so you need a bucket first.

1. In **S3**, create a bucket in Singapore with a name that starts with `dva-lab-code-`, followed by a few random characters. Keep all the other settings.
2. Open **CloudShell** with the icon at the top of the page. Paste this block, and replace `YOUR-BUCKET`. When CloudShell asks about pasting several lines, choose **Paste**:

```bash
mkdir -p ~/dva-iac-lab
cd ~/dva-iac-lab
echo 'export BUCKET=YOUR-BUCKET' > lab.env
echo 'export npm_config_cache=/tmp/npm JSII_RUNTIME_PACKAGE_CACHE=disabled' >> lab.env
```

The application counts visits in a table. It's small on purpose, because this lab is about everything around it.

3. Paste this block. It writes the code, packs it and uploads it:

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

### Step 0.3: A role for CloudFormation

Without a role, CloudFormation works with **your** permissions. With a **service role**, it can do only what the role allows. You then need permission to pass the role, and not to create every single resource.

1. In **IAM**, create a role. Keep **AWS service**, choose **CloudFormation**, and select the use case **CloudFormation** below it. Name it `dva-lab-cfn-role`.
2. Open the role. Choose **Add permissions**, **Create inline policy**, **JSON**. Paste this, and name the policy `build-count`:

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

The policy allows only names that start with `dva-lab-`. Delete the role as soon as the lab is finished: it can create roles, and that is a powerful permission.

- [ ] The bucket contains `count.zip`
- [ ] The role `dva-lab-cfn-role` exists

## Level 1: Your first stack

**Goal:** turn a file into a running application.

### Theory: Template, stack and order

A **template** is a text file that describes resources. A **stack** is what CloudFormation makes from it. You change the template, and never the resources.

You don't say in which order to create things. CloudFormation sees that the function mentions the role and the table, so it creates those first.

You don't have to choose names either. CloudFormation invents them, and that's a good thing: a second stack from the same template can't collide with the first.

Two functions connect the resources in the template:

| You write | You get |
| --- | --- |
| `!Ref Visits` | The table's **name**. For a parameter, its value |
| `!GetAtt Visits.Arn` | The table's **ARN** |

### Step 1.1: Upload the template

Read the `Resources` first. The other sections make them flexible. Then paste the block into CloudShell:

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

Upload it to your bucket:

```bash
aws s3 cp stack.yaml "s3://$BUCKET/stack.yaml"
```

### Step 1.2: Create the stack

1. Open this **quick create** link. Replace `YOUR-BUCKET` twice:

```text
https://ap-southeast-1.console.aws.amazon.com/cloudformation/home?region=ap-southeast-1#/stacks/create/review?templateURL=https://YOUR-BUCKET.s3.ap-southeast-1.amazonaws.com/stack.yaml&stackName=dva-lab-count&param_CodeBucket=YOUR-BUCKET
```

::: python
2. The bucket is already filled in. Keep the runtime `python3.13` and the handler `lambda_function.lambda_handler`.
:::

::: node
2. The bucket is already filled in. Choose the runtime `nodejs24.x` and the handler `index.handler`.
:::

3. Keep the stage `dev` and the reserved concurrency `0`.
4. Under **Permissions**, select `dva-lab-cfn-role`.
5. Tick the box that says that CloudFormation might create IAM resources, and choose **Create stack**. The tick is your signature: you know that this template creates a role.

> **Why not "Upload a template file"?** That works too, but CloudFormation then creates a bucket of its own, whose name starts with `cf-templates-`. It stays behind when you delete the stack.

### Step 1.3: See what it did, and count

1. Open the tab **Events**. Choose **Timeline view**.

![The timeline shows what waited for what. The function starts only when the table and the role are ready.](images/iac/timeline.webp)

2. Open the tab **Outputs**, and copy the value of `FunctionName`.
3. In **Lambda**, open this function. Test it twice with this event:

```json
{ "page": "home" }
```

The answers are `"visits": 1` and `"visits": 2`.

- [ ] The counter counts
- [ ] In the timeline, you can find the table before the function

> **Exam link:** `Ref` gives a resource's main identifier: for a table and a function, that's the **name**. For the ARN, use `!GetAtt`. A template with IAM resources needs `CAPABILITY_IAM`, or `CAPABILITY_NAMED_IAM` if the roles have names of your choice.

## Level 2: One template, two stages

**Goal:** the same file for development and production.

### Theory: The sections of a template

| Section | In this template |
| --- | --- |
| **Parameters** | Questions at deployment: `Stage`, `Runtime`, `Reserved` |
| **Mappings** | A fixed table: 128 MB for `dev`, 256 MB for `prod` |
| **Conditions** | `IsProd` decides whether the alarm exists |
| **Resources** | The only section that every template needs |
| **Outputs** | Results, for you or for other stacks |

`!Ref "AWS::NoValue"` is a useful trick: with it, a property disappears, as if you had never written it. Here it leaves out the reserved concurrency when the parameter is 0.

### Step 2.1: Production

1. Open this link. Replace `YOUR-BUCKET` twice:

```text
https://ap-southeast-1.console.aws.amazon.com/cloudformation/home?region=ap-southeast-1#/stacks/create/review?templateURL=https://YOUR-BUCKET.s3.ap-southeast-1.amazonaws.com/stack.yaml&stackName=dva-lab-count-prod&param_CodeBucket=YOUR-BUCKET&param_Stage=prod
```

2. Choose your runtime and handler as in Step 1.2, check that the stage is `prod`, select the role, tick the box, and create the stack.
3. Test the new function, with the name from **Outputs**. Production starts at 1 again, because it has its own table.
4. Compare the tab **Resources** of the two stacks. Production has one resource more: `ErrorAlarm`.

- [ ] Two stacks, one file, and only one alarm

> **Exam link:** "create a resource only in production, with one template" means a **condition**. "A different value for each stage or Region" means a **mapping**.

## Level 3: Look before you leap

**Goal:** tell a harmless change from a dangerous one.

### Theory: Update, replace, and what happens to the data

CloudFormation can change some properties in place. For others, it has to create a **new** resource and remove the old one. That is a **replacement**. For a function, you hardly notice it. For a table, the new one is **empty**.

A **change set** shows the plan before anything happens. In the column **Replacement** you can see:

| Value | Meaning |
| --- | --- |
| `False` | Changed in place |
| `True` | Will be replaced |
| `Conditional` | May be replaced. CloudFormation can't say for certain in advance. **Treat it like `True`** |

Two settings protect the data if somebody doesn't look:

- **`UpdateReplacePolicy: Retain`** keeps the old table when it's replaced.
- **`DeletionPolicy: RetainExceptOnCreate`** keeps the table when the stack is deleted, but not when its very first creation fails. Plain `Retain` would leave an empty table behind even then.

### Step 3.1: A harmless change

1. Give the development stage more memory. In CloudShell:

```bash
cd ~/dva-iac-lab && . ./lab.env
sed -i 's/Memory: 128/Memory: 192/' stack.yaml
```

Upload the changed template:

```bash
aws s3 cp stack.yaml "s3://$BUCKET/stack.yaml"
```

2. Open the stack `dva-lab-count` in CloudFormation. Choose **Stack actions**, **Create a change set**.
3. Keep **Standard change set**. Choose **Replace existing template**, and enter this address with your bucket:

```text
https://YOUR-BUCKET.s3.ap-southeast-1.amazonaws.com/stack.yaml
```

![The second type, for drift, comes in Level 5.](images/iac/change-set-type.webp)

4. Choose **Next** until the last page. Name the change set `memory`, keep the parameters, and tick the box about IAM resources. Then create the change set.
5. Wait until its status is `CREATE_COMPLETE`. There is one line: **Modify**, `Count`, replacement `False`.
6. Choose **Execute changeset**, and confirm. The stack is updated.

### Step 3.2: A dangerous change

A colleague finds that the table's key should be called `page`.

1. In CloudShell:

```bash
cd ~/dva-iac-lab && . ./lab.env
sed 's/AttributeName: id/AttributeName: page/' stack.yaml > stack-key.yaml
```

Upload the changed copy:

```bash
aws s3 cp stack-key.yaml "s3://$BUCKET/stack-key.yaml"
```

2. Create a second change set in the same way, with the name `key` and the address of `stack-key.yaml`. **Don't execute it.**

![The table may be replaced. This small word is the only warning.](images/iac/replacement.webp)

The line for `Visits` says **Conditional**. We executed exactly this change on a copy of the stack to see what would happen. The table **was** replaced: the function used a new, empty one, and the old one was left over only because of `UpdateReplacePolicy`.

3. Select `Visits` to see the difference between the old and the new properties.
4. Go back to the tab **Changesets** of the stack, and delete the change set `key`.

- [ ] You found the possible replacement, and you didn't execute it

> **Exam link:** "check whether an update will replace a resource, before anything happens" means a **change set**.

## Level 4: Fall softly

**Goal:** cause a failure, read the reason, and see what is left.

### Theory: What a rollback does

By default, an update works completely or not at all. If one resource fails, CloudFormation takes all the others back too. A new stack has no earlier state to go back to, so CloudFormation deletes what it had created and leaves the empty stack for you to read.

| Status | Meaning | What now? |
| --- | --- | --- |
| `UPDATE_ROLLBACK_COMPLETE` | Back to the last good state. **Healthy** | Correct the template, deploy again |
| `ROLLBACK_COMPLETE` | The first creation failed | Delete the stack, then create it again |
| `UPDATE_ROLLBACK_FAILED` | The rollback got stuck too | Correct what blocks it, then **Continue update rollback** |
| `DELETE_FAILED` | Something can't be deleted, such as a bucket with files | Empty it, or keep it, and delete again |

### Step 4.1: A failed update

You will reserve 5,000 concurrent executions for the function. That's more than the account has. At the same time, you change something harmless, the timeout.

1. In CloudShell:

```bash
cd ~/dva-iac-lab && . ./lab.env
sed 's/Timeout: 10/Timeout: 20/' stack.yaml > stack-20.yaml
```

Upload the changed copy:

```bash
aws s3 cp stack-20.yaml "s3://$BUCKET/stack-20.yaml"
```

2. Open the stack `dva-lab-count`. Choose **Update stack**, and make a **direct update**, without a change set.
3. Replace the template with the address of `stack-20.yaml`. On the next page, set `Reserved` to `5000`. Continue to the end, tick the box, and submit.

### Step 4.2: A failed creation

1. Open this link. Replace `YOUR-BUCKET` twice:

```text
https://ap-southeast-1.console.aws.amazon.com/cloudformation/home?region=ap-southeast-1#/stacks/create/review?templateURL=https://YOUR-BUCKET.s3.ap-southeast-1.amazonaws.com/stack.yaml&stackName=dva-lab-count-try&param_CodeBucket=YOUR-BUCKET&param_Reserved=5000
```

2. Choose your runtime, handler and role as before, and create the stack.

### Step 4.3: Read the reason

Wait until both stacks have stopped. Open the tab **Events** of `dva-lab-count`, and open the red message:

![On the left, the two kinds of failure. On the right, the reason in plain words.](images/iac/failure.webp)

- In a long list of events, the **earliest** failure is the cause, and the others are its results. In **Table view**, the newest event is on top, so the cause is further down. The button **View root cause** finds it for you.
- Open the function in Lambda. Its timeout is still 10 seconds, although nothing was wrong with that change. And it still counts.

Now delete the stack `dva-lab-count-try`. It can't be updated any more.

- [ ] You found the reason in the events
- [ ] You can say why the two failures ended in different states

> **Exam link:** a stack in `ROLLBACK_COMPLETE` can only be **deleted**. A stack in `UPDATE_ROLLBACK_COMPLETE` can be updated again.

## Level 5: Somebody changed it by hand

**Goal:** find a change that isn't in the template.

### Theory: Drift

**Drift** is a difference between the template and the real resource. It happens when somebody changes a resource directly.

Deploying the same template again does **not** correct it. CloudFormation compares the new template with the **old template**, and those are equal. So it sees nothing to do.

A **drift-aware change set** is different. It compares the template with the **real** resources.

### Step 5.1: The change at night

A colleague gives the function more memory directly:

1. In Lambda, open the function of the stack `dva-lab-count`.
2. Under **Configuration**, **General configuration**, set the memory to `1024` MB, and save.

### Step 5.2: Find it

1. In CloudFormation, open `dva-lab-count`. Choose **Stack actions**, **Detect drift**.
2. After about 15 seconds, choose **Stack actions**, **View drift results**.

![The function was changed outside CloudFormation. The console offers the right repair at once.](images/iac/drift.webp)

3. Select `Count`, and choose **View drift details**. CloudFormation expected `192` and found `1024`.

If the result is `IN_SYNC`, the detection was faster than your change. Choose **Detect stack drift** again.

### Step 5.3: Repair it

1. First try the obvious way. Choose **Update stack**, a direct update, with the existing template and the same values. CloudFormation answers that **no updates are to be performed**.
2. Open the drift results again, and choose **Create a change set** in the blue message. **Drift-aware change set** is already selected.
3. Keep everything, choose **Next** until the end, tick the box, and create the change set.
4. It shows one line: **Modify**, `Count`, with the drift status **Drifted**. Execute it.
5. Detect the drift once more. The status is now `IN_SYNC`, and the function has 192 MB again.

- [ ] You found the drift, and removed it
- [ ] You can say why a normal deployment didn't

> **Exam link:** "find out whether resources were changed outside CloudFormation" means **drift detection**. It reports, and by itself it corrects nothing.

## Level 6: Stacks that share

**Goal:** use a value from another stack, and see how it's protected.

### Theory: Export and import

The counter's stack **exports** the name of its table: look at the end of the template. Another stack, perhaps from another team, reads it with `!ImportValue`.

As long as someone imports the value, CloudFormation refuses to delete the first stack or to change the export. That's the protection, and also the price: the two stacks are now tied together. If you want a loose connection, put the value into Parameter Store.

An export works within **one account and one Region**, and its name must be unique there. A newer function, `Fn::GetStackOutput`, reads an output without an export, also from another account or Region. But it's a weak reference: it doesn't protect the first stack from being deleted.

### Step 6.1: Import the name

1. In CloudShell:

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

Upload it to your bucket:

```bash
aws s3 cp watch.yaml "s3://$BUCKET/watch.yaml"
```

2. Open this link. Replace `YOUR-BUCKET`, select the role, and create the stack:

```text
https://ap-southeast-1.console.aws.amazon.com/cloudformation/home?region=ap-southeast-1#/stacks/create/review?templateURL=https://YOUR-BUCKET.s3.ap-southeast-1.amazonaws.com/watch.yaml&stackName=dva-lab-watch
```

3. In the menu on the left, choose **Exports**. Open `dva-lab-count-table`. The page lists the stack that imports it.

### Step 6.2: Try to delete the counter

1. Open the stack `dva-lab-count` and choose **Delete stack**. Type its name to confirm.
2. Wait a few seconds, and open the tab **Stack info**. Read **Status reason**.

![CloudFormation refuses, and says which stack is in the way.](images/iac/refused.webp)

The stack is still there, and it still counts.

- [ ] The deletion was refused, and you can say by whom the export is used

> **Exam link:** share a value between stacks in the same account and Region: `Export` and `Fn::ImportValue`.

## Level 7: The same application with SAM

**Goal:** see what SAM writes for you.

### Theory: A transform

**SAM** is a shorter way to write serverless templates. The line `Transform: AWS::Serverless-2016-10-31` makes CloudFormation expand the template into ordinary resources. The result is an ordinary stack, with events, change sets and drift.

Usually, people work with the SAM CLI on their computer:

| Command | What it does |
| --- | --- |
| `sam build` | Prepares the code with its dependencies |
| `sam deploy --guided` | Uploads the code, and creates or updates the stack |
| `sam local invoke` | Runs the function in a container on your computer |

Your code is already in S3, so here the console is enough.

### Step 7.1: Deploy it

1. In CloudShell:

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

Upload it to your bucket:

```bash
aws s3 cp sam.yaml "s3://$BUCKET/sam.yaml"
```

2. Open this link. Replace `YOUR-BUCKET` twice:

```text
https://ap-southeast-1.console.aws.amazon.com/cloudformation/home?region=ap-southeast-1#/stacks/create/review?templateURL=https://YOUR-BUCKET.s3.ap-southeast-1.amazonaws.com/sam.yaml&stackName=dva-lab-count-sam&param_CodeBucket=YOUR-BUCKET
```

3. Choose your runtime, handler and role. This time there is one more box to tick, **`CAPABILITY_AUTO_EXPAND`**: you accept that a transform changes your template. Create the stack.
4. Test the function from **Outputs**. It answers with the stage `sam`.

### Step 7.2: Find what you didn't write

1. Open the tab **Resources**. You described two resources and got **three**: SAM wrote the role `CountRole`.
2. Open the tab **Template**, and turn on **View processed template**. This is what CloudFormation really deployed.

![Two resources in the template, three in the stack.](images/iac/sam.webp)

- [ ] You can name the resource that you didn't write

> **Exam link:** `Transform: AWS::Serverless-2016-10-31` marks a SAM template. It needs `CAPABILITY_AUTO_EXPAND` when you create the stack directly, without a change set.

## Level 8: The same application with the CDK

**Goal:** write a program that writes the template.

### Theory: Constructs, synthesis and bootstrapping

With the **CDK**, you describe resources in a programming language. `TableV2` and `Function` are **constructs**: building blocks with sensible defaults. `grant` writes the policy for you, and only for the action that you name.

**Synthesis** runs your program and writes a CloudFormation template. No AWS call is needed for that.

Usually, `cdk deploy` then uploads your code and creates the stack. For that, an account must be **bootstrapped** once in each Region with `cdk bootstrap`. This creates a stack called `CDKToolkit`, with a bucket, a repository for images and several roles. One of those roles has administrator rights by default. **This lab doesn't need it**, because your code is already in S3. The program says so with `BootstraplessSynthesizer`.

| | CloudFormation | SAM | CDK |
| --- | --- | --- | --- |
| You write | YAML or JSON | Shorter YAML | A program |
| Good for | Everything, with full control | Serverless applications | Loops, tests and shared building blocks |
| Preview | Change set | Change set | `cdk diff` |
| Prepare | `package` | `sam build` | `cdk synth` |
| In the end | **A stack** | **A stack** | **A stack** |

### Step 8.1: The program

Paste this block into CloudShell. The installation takes a few minutes. It goes into the folder `/tmp`, because the CDK is large and your home folder in CloudShell holds only 1 GB. CloudShell empties `/tmp` when the session ends. If that happens, paste this block again.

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

### Step 8.2: Make the template

Run the program, which writes the template:

```bash
cd /tmp/dva-iac-cdk && . ~/dva-iac-lab/lab.env
npx --yes aws-cdk synth --quiet
```

List the types in the template:

```bash
grep '"Type": "AWS' cdk.out/dva-lab-count-cdk.template.json
```

Upload the template to your bucket:

```bash
aws s3 cp cdk.out/dva-lab-count-cdk.template.json "s3://$BUCKET/cdk.json"
```

You'll recognise most of the types. `GlobalTable` is what `TableV2` creates: a table that can have copies in other Regions, here with only one.

### Step 8.3: Deploy it

1. Open this link. Replace `YOUR-BUCKET`, select the role, tick the box, and create the stack:

```text
https://ap-southeast-1.console.aws.amazon.com/cloudformation/home?region=ap-southeast-1#/stacks/create/review?templateURL=https://YOUR-BUCKET.s3.ap-southeast-1.amazonaws.com/cdk.json&stackName=dva-lab-count-cdk
```

2. Test the function from **Outputs**. It answers with the stage `cdk`.
3. Look at the tab **Resources**. The names end in a few extra characters, which the CDK adds so that they stay unique.

> **New code, but nothing happens?** CloudFormation compares templates, and not the content of files. If you upload new code under the same key `count.zip`, the template is unchanged, so the function keeps the old code. `sam deploy` and `cdk deploy` avoid this: they put a fingerprint of the content into the file's name.

- [ ] You found the role in the synthesized template, and you never wrote it
- [ ] You can explain what `cdk bootstrap` is for, and why this lab didn't need it

> **Exam link:** `cdk synth` writes the template, `cdk diff` compares it with the deployed stack, `cdk deploy` deploys it, and `cdk bootstrap` prepares an account and Region once.

## When something goes wrong

| What you see | Likely cause | What to do |
| --- | --- | --- |
| `Requires capabilities: [CAPABILITY_IAM]` | The box about IAM resources isn't ticked | Tick it, and submit again |
| `S3 error: Access Denied` for the template | The bucket's name in the link is wrong | Replace `YOUR-BUCKET` in every place |
| `ROLLBACK_COMPLETE`, and the stack can't be updated | The first creation failed | Read the events, delete the stack, create it again |
| `No updates are to be performed` | The template is the same as before | Check that the new file is really in the bucket |
| `is not authorized to perform` in the events | The service role lacks a permission, or the stack's name doesn't start with `dva-lab-count` | Check the name and the policy `build-count` |
| The function answers `Unable to import module` or `Cannot find module` | Runtime and handler don't match your code | Update the stack with the right values for your language |
| `Cannot use the jsii package cache` (Python) | In CloudShell, others may write to your home folder, so the CDK doesn't want to keep its cache there | Load `lab.env` from Step 0.2. It turns this cache off |
| Circular dependency | Two resources mention each other | Break the circle with a separate resource |
| `No export named … found` | Wrong name, account or Region | Look at **Exports** |
| The deletion fails with `Role … is invalid or cannot be assumed` | The service role was deleted before the stack | Create the role again with the same name and policy, then delete the stack |

## Clean up

Delete only what this lab created. Read the name on each page before you confirm. If you skipped a level, skip its items here.

1. **The importing stack first:** in CloudFormation, delete `dva-lab-watch`, and wait until it is gone.
2. **The other stacks:** delete `dva-lab-count`, `dva-lab-count-prod`, `dva-lab-count-sam` and `dva-lab-count-cdk`. If `dva-lab-count-try` still exists, delete it too. Wait until all of them are gone.
3. **What the policy kept:** in DynamoDB, two tables are left, one for each stage. Their names start with `dva-lab-count`. That is exactly what `DeletionPolicy` demands. They belong to no stack any more, and nobody would remind you of them. Delete both.
4. **Logs:** in CloudWatch, delete the log groups that start with `/aws/lambda/dva-lab-count`. The functions of SAM and the CDK wrote their own, which belong to no stack.
5. **Bucket:** in S3, choose **Empty** and then **Delete** for your `dva-lab-code-` bucket.
6. **Role:** in IAM, delete `dva-lab-cfn-role`. Do this last, because the stacks need it for their own deletion.
7. **Files:** in CloudShell, delete the lab's folder:

```bash
cd ~ && rm -rf ~/dva-iac-lab /tmp/dva-iac-cdk /tmp/npm
```

- [ ] No stack, table, function, alarm, role or bucket of the lab is left

## Flashcards

- Which section must every template have? :: `Resources`
- What does `Ref` return for a table? :: Its name. For the ARN, use `Fn::GetAtt`.
- What does a change set do? :: It shows what an update would do. Nothing changes until you execute it.
- What does `Replacement: True` mean? :: A new resource is created, and the old one is deleted unless a policy keeps it.
- Which setting keeps a table when the stack is deleted? :: `DeletionPolicy: Retain`
- Which setting keeps the old table when it's replaced? :: `UpdateReplacePolicy: Retain`
- What happens when an update fails? :: Everything goes back to the last good state: `UPDATE_ROLLBACK_COMPLETE`.
- What can you do with a stack in `ROLLBACK_COMPLETE`? :: Only read it and delete it.
- How do you put a drifted resource back? :: With a drift-aware change set: `--deployment-mode REVERT_DRIFT`. A normal update with the same template changes nothing.
- What is drift? :: The real resource differs from the template, because somebody changed it outside CloudFormation.
- How does one stack use another's output? :: The first exports it, and the second reads it with `Fn::ImportValue`. Same account and Region.
- What does `Transform: AWS::Serverless-2016-10-31` do? :: It makes CloudFormation expand SAM's short resources.
- What does `cdk synth` do? :: It runs your program and writes a CloudFormation template.
- What is `cdk bootstrap` for? :: It prepares a bucket and roles, once for each account and Region.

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

A developer has to update a stack that contains a DynamoDB table with customer data. Nobody may lose data because of an unexpected replacement.

What should the developer do FIRST?

- A. Deploy at night, when there are few customers
- B. Create a change set and check the `Replacement` values
- C. Run drift detection
- D. Delete the stack and create it again

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** A change set lists each change and says whether it replaces the resource, before anything happens. The time of day doesn't protect data. Drift detection compares the present state with the template and doesn't look at a planned update. Deleting the stack is the very risk that should be avoided.

</details>

## Question 2

**Domain:** Testing and Deployment
**Topic:** Failed creation

The first deployment of a new stack fails. After correcting the template, the developer deploys again and reads that the stack "is in ROLLBACK_COMPLETE state and can not be updated".

What should the developer do?

- A. Delete the stack and deploy it again
- B. Call `continue-update-rollback`
- C. Create a change set of the type `UPDATE`
- D. Wait until the rollback has finished

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** After a failed creation there is no earlier state, so the stack can only be read and deleted. Continuing a rollback is for `UPDATE_ROLLBACK_FAILED`. A change set is an update too, and is refused. The rollback has already finished.

</details>

## Question 3

**Domain:** Troubleshooting and Optimization
**Topic:** Drift

A function has more memory than its CloudFormation template says. The developer deploys the unchanged template again, but the memory stays the same.

What is the reason?

- A. Lambda doesn't allow less memory
- B. The stack needs `CAPABILITY_IAM`
- C. CloudFormation compares the new template with the previous one and sees no change
- D. Drift detection must be turned on in the template

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Without a difference between the templates, nothing is updated. Drift detection would show the difference to the real function, but it isn't a setting in the template. Memory can be lowered at any time, and the capability is only needed for IAM resources.

</details>

## Question 4

**Domain:** Development with AWS Services
**Topic:** Intrinsic functions

A template creates a DynamoDB table and a role. The role's policy needs the table's ARN.

Which value should the developer use for `Resource`?

- A. `!Ref Table`
- B. `!ImportValue Table`
- C. `!FindInMap [Table, Arn]`
- D. `!GetAtt Table.Arn`

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** `Fn::GetAtt` returns an attribute such as the ARN. `Ref` returns the table's name. `Fn::ImportValue` reads an export of another stack. `Fn::FindInMap` reads fixed values from the `Mappings` section.

</details>

## Question 5

**Domain:** Testing and Deployment
**Topic:** Choosing a tool

A team knows TypeScript well. It wants to create 12 similar stacks in a loop and test the infrastructure with its usual test tools.

What should the team use?

- A. The AWS CDK
- B. One CloudFormation template for each stack
- C. The AWS CLI in a shell script
- D. Drift detection

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** With the CDK, infrastructure is a program, so loops, shared constructs and unit tests are normal. Twelve templates would repeat the same text. A script with single commands has no rollback and doesn't know the present state. Drift detection only reports differences.

</details>
