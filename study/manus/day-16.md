# Day 16: AWS SAM, CloudFormation and CDK

**Domain:** Testing and Deployment (22%)

Infrastructure as code turns "I clicked it together last month" into a file that you can review, repeat and undo. AWS gives you three ways to write that file, and all three end up as a CloudFormation stack.

## Objectives

- [ ] Read a CloudFormation template and name its sections
- [ ] Use parameters, mappings, conditions, outputs and intrinsic functions
- [ ] Preview a change with a change set or `cdk diff`
- [ ] Say what happens in a rollback, and how to handle drift
- [ ] Deploy a serverless application with AWS SAM
- [ ] Explain CDK constructs, synthesis and bootstrapping

## Core concepts

### Three tools, one engine

| | CloudFormation | AWS SAM | AWS CDK |
| --- | --- | --- | --- |
| You write | YAML or JSON | Shorter YAML for serverless | Python, TypeScript, Java, C# or Go |
| Becomes | A stack | A CloudFormation template, through a **transform** | A CloudFormation template, through **synthesis** |
| Strong at | Full control, every resource | Functions, APIs, local testing | Loops, reuse and tests in a real language |
| Deploy with | `aws cloudformation deploy` | `sam deploy` | `cdk deploy` |

### Parts of a template

| Section | Purpose | Example |
| --- | --- | --- |
| `Parameters` | Values given at deployment | The stage name |
| `Mappings` | A fixed table for looking up values | Memory size for each stage |
| `Conditions` | Create something only when true | An alarm only in production |
| `Transform` | Macros, such as SAM | `AWS::Serverless-2016-10-31` |
| `Resources` | What to create. **The only required section.** | A table |
| `Outputs` | Values to show or share | The API's address |

The functions that you meet most often:

| Function | Returns |
| --- | --- |
| `!Ref` | A parameter's value, or a resource's main identifier |
| `!GetAtt Table.Arn` | An attribute of a resource |
| `!Sub "${Stage}-orders"` | Text with values filled in |
| `!FindInMap [Sizes, !Ref Stage, Memory]` | A value from a mapping |
| `!If [IsProd, 10, 1]` | One of two values |
| `!ImportValue` | An output that another stack **exports**, in the same account and Region |

CloudFormation finds the order of creation from `!Ref` and `!GetAtt`. Use **`DependsOn`** only when there is a dependency that it can't see. While another stack imports an output, you can't delete or change that output.

### Safe changes

A **change set** is a preview. It lists what would be added, changed, removed or **replaced**, and changes nothing until you execute it.

| Update | What happens |
| --- | --- |
| No interruption | The resource changes while it works |
| Some interruption | It may be unavailable for a short time |
| **Replacement** | CloudFormation creates a new resource with a new ID, then deletes the old one. **Data in the old one is lost**, unless you protect it. |

Changing a DynamoDB table's name or key schema means replacement. These settings protect you:

- **`DeletionPolicy: Retain`** keeps the resource when the stack is deleted, or when you remove the resource from the template. `Snapshot` works for resources that support snapshots, such as RDS.
- **`UpdateReplacePolicy: Retain`** does the same when a resource is replaced.
- A **stack policy** blocks updates to chosen resources.
- **Termination protection** prevents deleting the whole stack.

### Rollback and drift

```flow
An update starts
Does a resource fail?
No: `UPDATE_COMPLETE` | Yes: CloudFormation **rolls back** to the last working state
Does the rollback work?
Yes: `UPDATE_ROLLBACK_COMPLETE` | No: `UPDATE_ROLLBACK_FAILED`. Correct the cause, then run **continue update rollback**.
```

- A stack whose **first** creation failed ends as `ROLLBACK_COMPLETE`. You can only delete it, and create it again.
- **Drift** means that somebody changed a resource outside CloudFormation. **Drift detection** shows the differences. It doesn't correct them.
- To correct drift, change the resource back, or put the change in the template.

### AWS SAM

SAM adds short resource types, such as `AWS::Serverless::Function`, `AWS::Serverless::Api` and `AWS::Serverless::SimpleTable`. One function with an event becomes a function, a role, a permission and an API.

| Command | Does |
| --- | --- |
| `sam init` | Creates a project from an example |
| `sam validate --lint` | Checks the template |
| `sam build` | Installs dependencies and prepares packages |
| `sam deploy --guided` | Asks questions, uploads to S3, and deploys through a change set |
| `sam sync --watch` | Updates a **development** stack quickly |
| `sam logs --tail` | Follows a function's log |

- **`Globals`** holds settings that all functions share, such as runtime and timeout.
- **Policy templates**, such as `DynamoDBReadPolicy`, give narrow permissions in one line.
- `sam deploy` needs **`CAPABILITY_IAM`**, because the stack creates roles. It means: "I know that this template changes permissions."

### AWS CDK

| Word | Meaning |
| --- | --- |
| App, stack | Your program, and a unit that is deployed together |
| **Construct** | A building block |
| **L1** (`CfnBucket`) | Exactly one CloudFormation resource, every detail by hand |
| **L2** (`Bucket`) | One resource with sensible defaults and helpers, such as `table.grant_read_data(function)` |
| **L3** (pattern) | Several resources for one purpose, such as a Fargate service with a load balancer |
| `cdk synth` | Writes the CloudFormation template |
| `cdk diff` | Compares your code with the deployed stack |
| `cdk bootstrap` | Prepares an account and Region **once**: a bucket for files, an ECR repository and roles |

`cdk deploy` fails with a message about bootstrapping when an account or Region is new.

## Exam traps and keywords

| If you see | Think |
| --- | --- |
| "Preview changes before applying them" | Change set, or `cdk diff` |
| "Someone changed it in the console" | Drift detection |
| "Keep the database when the stack is deleted" | `DeletionPolicy: Retain` |
| "Different values for each environment" | Parameters and mappings |
| "Share a VPC ID with other stacks" | `Export` and `!ImportValue` |
| "`UPDATE_ROLLBACK_FAILED`" | Correct the cause, continue the rollback |
| "Infrastructure in a programming language" | CDK |
| "Simplest template for functions and an API" | SAM |

- **Trap: drift detection repairs resources.** It only reports.
- **Trap: `sam sync` for production.** It skips the change set for code changes. Use a pipeline with `sam deploy`.
- **Trap: a password in a parameter with `NoEcho`.** It is hidden in the console, but a dynamic reference to Secrets Manager is better.
- **Trap: `cdk deploy` bypasses CloudFormation.** It creates a stack like any other.

## Hands-on lab

You will turn the notes API from Week 1 into a template. At this scale it costs close to nothing.

- [ ] Save this as `template.yaml`:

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

- [ ] Put `app.py` from Day 15 in the folder `src`. Anyone with the address can call this API, so keep it private and delete it after the lab.
- [ ] Deploy it to development, and look at the change set before you confirm. `sam build` needs the same Python version as the template. If you have another one, add `--use-container`, which needs Docker.

```bash
sam validate --lint
sam build
sam deploy --stack-name dva-notes-dev --resolve-s3 \
  --capabilities CAPABILITY_IAM --confirm-changeset
```

- [ ] Send a note to the address in `Outputs`:

```bash
curl -s -X POST "YOUR_URL" -d '{"text": "revise SAM"}'
```

- [ ] Make a safe change: set the memory for `dev` to 256. Build, deploy, and read the change set. The function shows `Modify` with replacement `False`.
- [ ] Now plan a dangerous change: rename the key `noteId` in the table. Deploy, read `Conditional` under Replacement (it means "may be replaced", so treat it like `True`), and **answer no**.
- [ ] Change the function's timeout in the console. Then detect the drift:

```bash
aws cloudformation detect-stack-drift --stack-name dva-notes-dev
aws cloudformation describe-stack-resource-drifts --stack-name dva-notes-dev \
  --stack-resource-drift-status-filters MODIFIED \
  --query "StackResourceDrifts[].[LogicalResourceId, PropertyDifferences]"
```

- [ ] Clean up with `sam delete --stack-name dva-notes-dev`.

## Flashcards

- Which section of a template is required? :: `Resources`.
- What does a change set do? :: It previews a stack update, and changes nothing until you execute it.
- What does replacement mean? :: A new resource with a new ID is created, and the old one is deleted.
- Which attribute keeps a resource when its stack is deleted? :: `DeletionPolicy: Retain`
- What does drift detection find? :: Changes made outside CloudFormation. It doesn't correct them.
- What do you do with a stack in `ROLLBACK_COMPLETE` after a failed creation? :: Delete it, then create it again.
- How do stacks share values? :: One exports an output, and the other uses `Fn::ImportValue`.
- What turns a SAM template into CloudFormation? :: The transform `AWS::Serverless-2016-10-31`.
- What does `cdk synth` do? :: It writes the CloudFormation template.
- What does `cdk bootstrap` create? :: A bucket, an ECR repository and roles that the CDK needs.
- What is an L2 construct? :: One resource with sensible defaults and helper methods.
- Why does a deployment need `CAPABILITY_IAM`? :: To confirm that the template may create IAM resources.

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

A developer wants to change a DynamoDB table in a production CloudFormation stack. They must know beforehand whether the table would be replaced.

What should the developer do?

- A. Run drift detection on the stack
- B. Create a change set and review the replacement column
- C. Deploy the change, and roll back if data is missing
- D. Add an output with the table's name

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** A change set shows each action, including replacement, before anything changes. Drift detection compares the current resources with the current template, and knows nothing about the planned change. After a replacement, a rollback doesn't bring lost data back. An output only displays a value.

</details>

## Question 2

**Domain:** Testing and Deployment
**Topic:** Protecting data

A company deletes test stacks often. One stack was deleted by mistake together with its DynamoDB table. This table must survive in future, even when its stack is deleted.

What should the developer add to the table's definition?

- A. `DependsOn`
- B. A condition that is true only in production
- C. `UpdateReplacePolicy: Delete`
- D. `DeletionPolicy: Retain`

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** With this policy, CloudFormation leaves the table in the account when the stack is deleted. A dependency only affects the order. A condition decides whether a resource is created. The third option is about replacement during an update, and wouldn't keep the data.

</details>

## Question 3

**Domain:** Troubleshooting and Optimization
**Topic:** Drift

A stack update fails because a security group has rules that the template doesn't contain. The team suspects a manual change.

What is the BEST way to find all such differences in the stack?

- A. Run drift detection
- B. Delete the stack and create it again
- C. Turn on termination protection
- D. Compare two change sets

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Drift detection compares the real resources with the template and lists the differences. Deleting the stack causes an outage and loses the evidence. Termination protection prevents deletion only. Change sets compare templates and parameters, not manual changes.

</details>

## Question 4

**Domain:** Testing and Deployment
**Topic:** AWS CDK

A developer runs `cdk deploy` in an AWS Region for the first time. It fails with a message that the environment needs preparation. The same application deploys without problems in another Region.

What should the developer do?

- A. Run `cdk synth` with a different output folder
- B. Replace all L2 constructs with L1 constructs
- C. Run `cdk bootstrap` for the account and the new Region
- D. Create the stack in the CloudFormation console

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Bootstrapping creates the bucket, repository and roles that the CDK needs, once for each account and Region. Synthesis only writes the template. The level of the constructs makes no difference. Creating the stack in the console wouldn't provide the missing resources.

</details>

## Question 5

**Domain:** Testing and Deployment
**Topic:** AWS SAM

A developer must describe three Lambda functions, an HTTP API and a DynamoDB table in as few lines as possible. All functions use the same runtime and timeout, and each may only read the table.

Which TWO features of AWS SAM help? (Select TWO.)

- A. A stack policy
- B. The `Globals` section
- C. `sam sync`
- D. Nested stacks
- E. Policy templates, such as `DynamoDBReadPolicy`

<details>
<summary>Answer</summary>

**Answer:** B, E

**Explanation:** Shared settings go in one place, and a policy template gives narrow permissions in one line. A stack policy protects resources during updates. The sync command speeds up development and doesn't shorten the template. Nested stacks split a large template and add files.

</details>
