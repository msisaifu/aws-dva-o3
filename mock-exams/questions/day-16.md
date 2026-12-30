# Day 16: AWS SAM, CloudFormation and CDK

## Question 1

**Domain:** Testing and Deployment
**Topic:** CloudFormation template sections
**Day:** 16

A developer writes a CloudFormation template that contains `AWSTemplateFormatVersion`, `Description`, `Parameters` and `Outputs`. CloudFormation rejects it, because a required section is missing.

Which section must the developer add?

- A. `Transform`
- B. `Mappings`
- C. `Conditions`
- D. `Resources`

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** `Resources` is the only section that every template needs, because it says what to create. `Mappings` holds a lookup table, `Transform` runs macros such as AWS SAM, and `Conditions` decides whether something is created. All three are optional.

</details>

## Question 2

**Domain:** Testing and Deployment
**Topic:** CDK commands
**Day:** 16

A security reviewer must see what a CDK application would create and change. The application's stack and its resources must stay as they are during the review.

Which TWO commands help the reviewer? (Select TWO.)

- A. `cdk synth`
- B. `cdk diff`
- C. `cdk deploy`
- D. `cdk destroy`
- E. `cdk bootstrap`

<details>
<summary>Answer</summary>

**Answer:** A, B

**Explanation:** `cdk synth` writes the CloudFormation template, and `cdk diff` compares the code with the deployed stack. Neither changes the application's stack. `cdk deploy` applies the changes, `cdk bootstrap` creates resources that the CDK needs, and `cdk destroy` deletes the stack.

</details>

## Question 3

**Domain:** Testing and Deployment
**Topic:** Mappings
**Day:** 16

A template has a parameter named `Stage` and this mapping:

```yaml
Mappings:
  Sizes:
    dev: { Memory: 128 }
    prod: { Memory: 512 }
```

A Lambda function in the template must get the memory size that belongs to the chosen stage.

Which value should the developer use for `MemorySize`?

- A. `!ImportValue Sizes-Stage-Memory`
- B. `!If [Stage, !Ref Sizes, !Ref Memory]`
- C. `!GetAtt Sizes.Stage.Memory`
- D. `!FindInMap [Sizes, !Ref Stage, Memory]`

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** `!FindInMap` takes the mapping's name, the first key and the second key, and here the first key comes from the parameter. `!GetAtt` reads attributes of resources, not of mappings. `!If` needs the name of a condition, and `!ImportValue` reads an output that another stack exports.

</details>

## Question 4

**Domain:** Security
**Topic:** Credential provider chain
**Day:** 2

An application on Amazon EC2 uses the SDK without credentials in its code. The instance has a role named `OrdersRole`, but calls are denied. A developer runs a check on the instance:

```text
$ aws sts get-caller-identity --query Arn
"arn:aws:iam::111122223333:user/old-deploy"
```

What should the developer do?

- A. Attach the permissions of `OrdersRole` to the user `old-deploy`
- B. Remove the user's access keys, which the SDK finds first
- C. Add `sts:GetCallerIdentity` to the permissions of `OrdersRole`
- D. Restart the instance, so that the role's credentials are renewed

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The SDK stops at the first credentials that it finds, and keys in environment variables or a credentials file come before the instance's role. More permissions for the user would keep long-term keys on the server. A restart doesn't change the order, and `GetCallerIdentity` needs no permission.

</details>

## Question 5

**Domain:** Testing and Deployment
**Topic:** Conditions
**Day:** 16

A template defines the condition `IsProd: !Equals [!Ref Stage, prod]`. A CloudWatch alarm in the same template should exist only in production.

What should the developer add to the alarm resource?

- A. `DeletionPolicy: !If [IsProd, Retain, Delete]`, beside `Type`
- B. `Condition: IsProd`, at the same level as `Type`
- C. `DependsOn: IsProd`, at the same level as `Type`
- D. `Enabled: !Ref IsProd`, inside the alarm's `Properties`

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The `Condition` attribute of a resource names a condition, and CloudFormation creates the resource only when it is true. `DependsOn` accepts resources and controls the order. `!Ref` can't read a condition, and a deletion policy decides what happens on removal, not whether the alarm is created.

</details>

## Question 6

**Domain:** Testing and Deployment
**Topic:** DeletionPolicy for databases
**Day:** 16

A stack for a two-week test contains an Amazon RDS database. When the team deletes the stack, it must keep a backup of the data, but it must not pay for a running database.

Which setting on the database resource meets these requirements?

- A. `DeletionPolicy: Retain`
- B. `DeletionPolicy: Snapshot`
- C. `UpdateReplacePolicy: Retain`
- D. `UpdateReplacePolicy: Snapshot`

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** With `Snapshot`, CloudFormation takes a final snapshot and then deletes the database. `Retain` leaves the database running, so the team would continue to pay for it. `UpdateReplacePolicy` covers replacement during an update, not the deletion of the stack.

</details>

## Question 7

**Domain:** Troubleshooting and Optimization
**Topic:** Intrinsic functions
**Day:** 16

A stack creation fails with a message that the bucket name isn't valid. The template contains this resource, and `Stage` is a parameter with the value `dev`:

```yaml
Reports:
  Type: AWS::S3::Bucket
  Properties:
    BucketName: "${Stage}-example-reports"
```

What is the cause?

- A. Parameters can be used in `Outputs` but not in `Properties`
- B. The parameter must be passed through `Mappings` first
- C. The bucket needs `DependsOn: Stage` to see the value
- D. The `!Sub` function is missing in front of the text

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Only `!Sub` replaces `${Stage}`. Without it, CloudFormation sends the characters `$`, `{` and `}` to Amazon S3, which doesn't allow them in a name. A mapping isn't needed to read a parameter, `DependsOn` accepts only resources, and parameters are allowed in `Properties`.

</details>

## Question 8

**Domain:** Troubleshooting and Optimization
**Topic:** Missing function logs
**Day:** 3

A new Lambda function returns correct results and writes its items to DynamoDB. The code prints a message in each run, but Amazon CloudWatch Logs has no log group for the function. The execution role has one policy, which allows only `dynamodb:PutItem`.

What should the developer do?

- A. Allow CloudWatch Logs to invoke the function in its resource-based policy
- B. Increase the timeout, so that the function has time to send its logs
- C. Attach `AWSLambdaBasicExecutionRole` to the execution role
- D. Set the environment variable `LOG_LEVEL` to `DEBUG`

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Lambda writes logs with the function's execution role, and `AWSLambdaBasicExecutionRole` contains the permissions to create the log group and write to it. Without them, the function still runs, but its logs are lost. CloudWatch Logs doesn't invoke the function here, so it needs no permission on it. The runs finish normally, so the timeout isn't the cause. `LOG_LEVEL` has an effect only if the code reads it, and even `DEBUG` can't replace a permission.

</details>

## Question 9

**Domain:** Testing and Deployment
**Topic:** SAM transform
**Day:** 16

A developer validates this template with CloudFormation and gets the message `Unrecognized resource types: [AWS::Serverless::Function]`:

```yaml
AWSTemplateFormatVersion: "2010-09-09"
Resources:
  Orders:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri: src/
      Handler: app.handler
      Runtime: python3.13
```

What should the developer add?

- A. `Transform: AWS::Serverless-2016-10-31` at the top level
- B. `DependsOn: AWS::Serverless` in the function's definition
- C. `Globals` with a `Function` entry at the top level
- D. `Metadata: AWS::Serverless-2016-10-31` in the function's definition

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The transform tells CloudFormation to expand the SAM resource types into normal ones. `Globals` shares settings between functions, but it is itself part of SAM and needs the transform. `DependsOn` names resources in the template, and `Metadata` only stores information.

</details>

## Question 10

**Domain:** Testing and Deployment
**Topic:** SAM capabilities
**Day:** 16

The command `sam deploy` stops with this message:

```text
InsufficientCapabilitiesException: Requires capabilities : [CAPABILITY_IAM]
```

The developer has reviewed the template and agrees with its content. What should the developer do?

- A. Add `iam:PassRole` to the policies of each function
- B. Attach the `AdministratorAccess` policy to the function's role
- C. Run it again with `--capabilities CAPABILITY_IAM`
- D. Run it again with `--confirm-changeset` and answer yes

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The template creates IAM roles, so CloudFormation wants an explicit confirmation, which is this option. It isn't a missing permission, so a broader policy or `iam:PassRole` on the function changes nothing. `--confirm-changeset` asks about the change set, but doesn't acknowledge IAM resources.

</details>

## Question 11

**Domain:** Troubleshooting and Optimization
**Topic:** API Gateway permissions
**Day:** 4

A team replaces a SAM template with a plain CloudFormation template. It defines a REST API, its methods and an `AWS::Lambda::Function`. Every request now returns HTTP 500, and the function has no logs. The API's execution log contains:

```text
Execution failed due to configuration error: Invalid permissions on Lambda function
```

What should the developer add?

- A. A resource-based permission on the function for API Gateway
- B. A longer integration timeout on the methods of the API
- C. A mapping template that builds a valid proxy response
- D. `lambda:InvokeFunction` in the function's execution role

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** API Gateway needs permission to invoke the function, and that belongs in the function's resource-based policy. SAM created it automatically before. The execution role says what the function itself may do. A wrong response format gives a 502, and a timeout gives a 504, and both would leave traces of an invocation.

</details>

## Question 12

**Domain:** Testing and Deployment
**Topic:** Resource order
**Day:** 16

A template creates an internet gateway, its attachment to a VPC, and an Amazon EC2 instance. A startup script on the instance downloads software from the internet. In some deployments, the script fails, because the gateway isn't attached yet. No property of the instance refers to the attachment.

What should the developer do?

- A. Move the instance above the attachment in the template
- B. Add `DependsOn` with the attachment to the instance
- C. Add an output that contains `!Ref` to the attachment
- D. Add `UpdateReplacePolicy: Retain` to the attachment

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** CloudFormation finds the order from references such as `!Ref`, and here none exists between the instance and the attachment, so it must be stated with `DependsOn`. `UpdateReplacePolicy` protects a resource that is replaced. An output doesn't make the instance wait, and the position in the file has no influence on the order.

</details>

## Question 13

**Domain:** Testing and Deployment
**Topic:** Protecting a table
**Day:** 16

A DynamoDB table in a template must survive in two situations: somebody deletes the stack, or a change to the table's keys makes CloudFormation replace it.

Which TWO attributes should the developer set on the table? (Select TWO.)

- A. `DeletionPolicy: Retain`
- B. `DependsOn: Retain`
- C. `Condition: Retain`
- D. `DeletionPolicy: Snapshot`
- E. `UpdateReplacePolicy: Retain`

<details>
<summary>Answer</summary>

**Answer:** A, E

**Explanation:** `DeletionPolicy` applies when the stack or the resource is deleted, and `UpdateReplacePolicy` when an update replaces the resource, so both are needed. `Snapshot` works only for resources that support snapshots in CloudFormation, and a DynamoDB table isn't one of them. `DependsOn` controls the order, and `Condition` controls whether a resource is created.

</details>

## Question 14

**Domain:** Testing and Deployment
**Topic:** SAM generated resources
**Day:** 16

A SAM template contains a single `AWS::Serverless::Function` with an `HttpApi` event. It doesn't define a role or any permissions. After the deployment, the stack contains more resources than the function and the API.

Which TWO resources did SAM add for the function? (Select TWO.)

- A. A permission that lets API Gateway invoke the function
- B. An Amazon SQS dead-letter queue
- C. An IAM execution role
- D. An interface VPC endpoint for AWS Lambda
- E. A customer managed AWS KMS key

<details>
<summary>Answer</summary>

**Answer:** A, C

**Explanation:** The transform turns one short resource into the function, its execution role, the API and the permission to invoke the function. SAM adds a dead-letter queue, a KMS key or a VPC endpoint only if the template asks for or defines one.

</details>

## Question 15

**Domain:** Development with AWS Services
**Topic:** Index consistency
**Day:** 5

A developer adds one parameter to a working query on a GSI. Now it fails with a `ValidationException`:

```python
table.query(
    IndexName="userId-createdAt-index",
    KeyConditionExpression=Key("userId").eq("u-42"),
    ConsistentRead=True,
)
```

What is the cause?

- A. A GSI doesn't support strongly consistent reads
- B. `ConsistentRead` is a parameter of `GetItem` only
- C. The key condition must also contain the sort key
- D. Strongly consistent reads need provisioned capacity

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** A GSI is updated asynchronously, so it offers only eventually consistent reads. The parameter is valid for a query on the table or on an LSI. A key condition needs only the partition key, and the capacity mode has no influence on consistency.

</details>

## Question 16

**Domain:** Testing and Deployment
**Topic:** CDK constructs
**Day:** 16

A team wants to use the CDK to create an AWS Fargate service behind a load balancer. The team wants to write as little code as possible and accepts sensible defaults.

Which kind of construct should the team use?

- A. L1 constructs, such as `CfnService`, for each of the resources
- B. An L2 construct for each resource, joined with helper methods
- C. A `CfnInclude` construct that loads a hand-written template
- D. An L3 construct, which combines several resources

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** An L3 construct, also called a pattern, creates all the resources for one purpose, such as this service with its load balancer. With L2 constructs, the team would create and connect each part itself. L1 constructs need every detail by hand, and an included template must first be written.

</details>

## Question 17

**Domain:** Troubleshooting and Optimization
**Topic:** Update rollback
**Day:** 16

An update changes a Lambda function and an SQS queue in a stack. The function is updated, but the change to the queue fails. The stack ends in the state `UPDATE_ROLLBACK_COMPLETE`.

What is the state of the function now?

- A. It has the settings from before the update
- B. It has the new settings, because its own update worked
- C. It stays locked until continue update rollback has run
- D. It was deleted, and the stack must be created again

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** After a failed update, CloudFormation returns the whole stack to its last working state, including resources that were updated without an error. Nothing was deleted, and the stack accepts new updates. Continue update rollback is only for a stack in the state `UPDATE_ROLLBACK_FAILED`.

</details>

## Question 18

**Domain:** Testing and Deployment
**Topic:** Local configuration
**Day:** 15

A developer runs a function with `sam local invoke`. The function reads the table name from the environment variable `TABLE_NAME`, whose value in the template is the shared development table. For local runs, the function should use a personal test table, without a change to the template.

What should the developer do?

- A. Start `sam local start-lambda` first, because it ignores the template's variables
- B. Pass the table's name in a file created by `sam local generate-event`
- C. Pass a JSON file with the value through `--env-vars`
- D. Pass the table's name through `--debug-port`

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** `--env-vars` replaces values of environment variables for a local run. `--debug-port` lets a debugger connect. A generated event is the function's input and doesn't set environment variables. `sam local start-lambda` offers a local endpoint, and uses the same template.

</details>

## Question 19

**Domain:** Testing and Deployment
**Topic:** CDK permissions
**Day:** 16

A CDK stack in Python contains `table`, an L2 DynamoDB table, and `report_fn`, an L2 Lambda function. The function must be able to read the table and nothing more.

Which line should the developer add?

- A. `table.grant_read_write_data(report_fn)`
- B. `table.grant_read_data(report_fn)`
- C. `table.grant_full_access(report_fn)`
- D. `report_fn.add_environment("TABLE_ACCESS", "read")`

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The helper `grant_read_data` adds a policy with only the read actions for this table to the function's role. The two other grants also allow writes. An environment variable passes a value to the code, and never gives a permission.

</details>

## Question 20

**Domain:** Development with AWS Services
**Topic:** SNS message format
**Day:** 6

An application sends JSON orders directly to an SQS queue, and a consumer reads them. The team now puts an SNS topic in front of the queue. The consumer fails, because each message body is wrapped in another JSON object with fields such as `Type` and `TopicArn`. The consumer's code can't change.

What should the developer do?

- A. Turn on long polling for the queue behind the topic
- B. Add a filter policy that matches only the order's fields
- C. Turn on raw message delivery for the subscription
- D. Send the orders to the topic as message attributes

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Raw message delivery sends the original message without the SNS wrapper. A filter policy decides which messages arrive, not their format. Attributes would also change what the consumer receives, and long polling only reduces empty responses.

</details>

## Question 21

**Domain:** Troubleshooting and Optimization
**Topic:** Exports
**Day:** 16

A network stack exports a subnet ID. An application stack uses the value with `!ImportValue`. An update that changes this output in the network stack now fails, because the export is in use.

What must happen before the output can change?

- A. Termination protection must be turned off for the application stack
- B. Drift detection must run on both of the stacks
- C. The application stack must stop importing the value
- D. The export needs `DeletionPolicy: Retain` in the network stack

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** While another stack imports an output, CloudFormation doesn't allow a change or deletion of it, so the import must be removed first. Drift detection reports manual changes. A deletion policy belongs to resources, not outputs, and termination protection only prevents the deletion of a stack.

</details>

## Question 22

**Domain:** Security
**Topic:** Trust policies
**Day:** 8

A template creates a role for an application on Amazon EC2. The application gets no credentials from the role. This is part of the role's definition:

```yaml
AssumeRolePolicyDocument:
  Version: "2012-10-17"
  Statement:
    - Effect: Allow
      Principal: { Service: lambda.amazonaws.com }
      Action: sts:AssumeRole
```

What should the developer change?

- A. The principal, to `ec2.amazonaws.com`
- B. The principal, to the ARN of the EC2 instance
- C. The statement, to list the actions of the application
- D. The action, to `iam:PassRole` for the instance

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The trust policy says who may assume the role, and here only Lambda may do so. For an instance, that is the EC2 service, together with an instance profile. `iam:PassRole` is needed by the person who assigns the role. An instance's ARN isn't a valid principal, and the application's actions belong in the permissions policy.

</details>

## Question 23

**Domain:** Testing and Deployment
**Topic:** SAM deployment commands
**Day:** 16

A production pipeline runs `sam sync --stack-name orders-prod` after each merge. A reviewer complains that changes to function code go live without a change set that could be checked.

What should the team run instead?

- A. `sam build`, followed by `sam deploy`
- B. `sam sync --watch` on the build machine
- C. `sam build`, followed by `sam local start-api`
- D. `sam validate --lint`, followed by `sam sync`

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** `sam deploy` makes changes through a CloudFormation change set. `sam sync` is made for quick updates of a development stack, and skips the change set for code changes, with or without `--watch`. `sam validate` only checks the template, and `sam local start-api` serves the API on the local computer.

</details>

## Question 24

**Domain:** Security
**Topic:** Secrets in templates
**Day:** 11

A CloudFormation template creates an Amazon RDS database. The password is a parameter with `NoEcho: true`, and it is also stored in a file that the deployment script reads. The team wants no copy of the password outside AWS.

What is the MOST secure solution?

- A. A `Default` value for the parameter, still with `NoEcho: true`
- B. An output that another stack exports and this template imports
- C. A dynamic reference to a secret in AWS Secrets Manager
- D. A `Mappings` section with an encoded password for each stage

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** A dynamic reference such as `{{resolve:secretsmanager:dva/db:SecretString:password}}` leaves only the secret's name in the template and the script. An encoded value in a mapping can be decoded by anyone who reads the template. A default value puts the password in the template, and an exported output is visible in plain text.

</details>

## Question 25

**Domain:** Troubleshooting and Optimization
**Topic:** Correcting drift
**Day:** 16

Drift detection shows that somebody raised a function's timeout from 10 to 60 seconds in the console. The template still contains 10. The team agrees that 60 is the correct value and wants the next deployment to keep it.

What should the team do?

- A. Run drift detection again and accept the reported difference
- B. Set the timeout to 60 in the template and update the stack
- C. Protect the function with a stack policy that denies updates
- D. Leave the template as it is, because the stack now remembers 60

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The template is the source of truth, so the wanted value must be written there. Drift detection only reports, and it has no way to accept a change. A stack policy would block all updates of the function, and the stack doesn't learn values from the console, so a later update of the function could bring 10 back.

</details>

## Question 26

**Domain:** Security
**Topic:** Cross-account secrets
**Day:** 10

A secret in AWS Secrets Manager is encrypted with the default key `aws/secretsmanager`. Its resource policy allows a role in another account to read it, and the role's own policy allows it too. The call from the other account still fails.

What should the developer change?

- A. Add the other account to the key policy of `aws/secretsmanager`
- B. Encrypt the secret with a customer managed key that the role may use
- C. Turn on automatic rotation, so that both accounts receive the new value
- D. Store the secret as a `SecureString` parameter in the standard tier

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** An AWS managed key can't be used from another account, so the secret needs a customer managed key whose key policy allows the role. The policy of `aws/secretsmanager` can't be edited. Rotation changes the value, not the access, and a standard parameter can't be shared with other accounts.

</details>

## Question 27

**Domain:** Testing and Deployment
**Topic:** Reading a CDK diff
**Day:** 16

A developer renames a key attribute of a table in a CDK application. The command `cdk diff` prints:

```text
[~] AWS::DynamoDB::Table Orders OrdersA1B2C3 replace
 └─ [~] KeySchema (requires replacement)
```

What happens if the developer now runs `cdk deploy`?

- A. The deployment changes nothing until `cdk bootstrap` runs again
- B. The CDK copies the items to a new table with the new key
- C. The attribute is renamed in each item of the existing table
- D. CloudFormation creates a new, empty table with a new ID

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Replacement means a new resource, and CloudFormation doesn't move any data into it. Keys of a DynamoDB table can't be changed in place, so the existing items aren't rewritten. The CDK deploys through CloudFormation and has no copy step, and bootstrapping only prepares an account and Region.

</details>

## Question 28

**Domain:** Troubleshooting and Optimization
**Topic:** Lambda in a public subnet
**Day:** 12

A Lambda function is attached to a VPC to reach a database. To give it internet access as well, a developer moved it to a public subnet, whose route table points to an internet gateway. Calls to an external API still time out.

What should the developer do?

- A. Use private subnets with a route to a NAT gateway
- B. Assign an Elastic IP address in the function's settings
- C. Add an interface endpoint for AWS Lambda to the subnet
- D. Allow inbound HTTPS in the function's security group

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** A function in a VPC never gets a public IP address, so an internet gateway doesn't help it. Traffic must leave through a NAT gateway. Replies to outbound calls need no inbound rule, an interface endpoint reaches an AWS service and not an external API, and a function has no setting for an Elastic IP address.

</details>

## Question 29

**Domain:** Testing and Deployment
**Topic:** Stack policies
**Day:** 16

A production stack has this stack policy:

```json
{
  "Statement": [
    { "Effect": "Allow", "Action": "Update:*", "Principal": "*", "Resource": "*" },
    { "Effect": "Deny", "Action": "Update:Replace", "Principal": "*",
      "Resource": "LogicalResourceId/OrdersTable" }
  ]
}
```

Which action does this policy block?

- A. The deletion of the whole stack from the console
- B. A change to the table with `UpdateTable` in the CLI
- C. A stack update that adds a tag to the table
- D. A stack update that changes the table's key schema

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** A new key schema means that the table is replaced, and the policy denies exactly that. A new tag changes the table without replacement, so the first statement allows it. A stack policy works only during stack updates: termination protection prevents deletion, and IAM controls direct calls.

</details>

## Question 30

**Domain:** Troubleshooting and Optimization
**Topic:** Failed rollback
**Day:** 16

A stack update failed, and the rollback failed too. The stack is in the state `UPDATE_ROLLBACK_FAILED`. The events show that the rollback can't update an SQS queue, because somebody deleted the queue by hand.

Which steps bring the stack back to a working state with the LEAST disruption?

- A. Run drift detection to restore the queue, and then deploy the template again
- B. Delete the stack, and then create it from the last template that worked
- C. Create the queue again by hand, and then continue the update rollback
- D. Execute a new change set that removes the queue, and then add the queue again

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** In this state, you correct the cause and then let CloudFormation continue the rollback. Deleting the stack would remove all its other resources as well. Drift detection restores nothing, and a stack in `UPDATE_ROLLBACK_FAILED` doesn't accept a normal update or change set.

</details>
