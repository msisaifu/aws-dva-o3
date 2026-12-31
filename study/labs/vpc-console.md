# VPC lab in the AWS console

**Domains:** Security, Troubleshooting and Optimization, Development with AWS Services

This is the console version of the VPC lab. You lock a function in a private network, watch every call hang, and open one door at a time. The code never changes. Only routes, endpoints and security groups do, and that is exactly what the exam asks about. You build it by clicking, with real screenshots of the important screens. **Every level starts with the theory, then you do it in the console.** All the code is in **Python and Node.js**.

```flow
**Levels 1 to 3:** a function that tests its own network, a private network, and silence
**Levels 4 to 5:** a gateway endpoint and an interface endpoint
**Levels 6 to 7:** policies on the doors
**Level 8:** a NAT gateway for the internet
**Level 9:** the network from a template
```

The levels have the same numbers and topics as in the [CLI version](vpc.html). Doing both is good practice, but clean up one before you start the other, because they use the same names. Every level ends with a checklist, which is a good place to stop.

## Objectives

- [ ] Build a VPC with private subnets, route tables and security groups
- [ ] Attach a function to it, and explain what the function loses
- [ ] Reach DynamoDB through a gateway endpoint, and Secrets Manager through an interface endpoint
- [ ] Tell a blocked network from a missing permission
- [ ] Limit an endpoint with a policy, and a secret to one endpoint
- [ ] Say when only a NAT gateway helps, and what it costs

## Level 0: Get ready

### What you need

- An AWS account that you use for learning, never one that runs real systems
- An IAM identity that can manage VPCs, Lambda, IAM, DynamoDB, Secrets Manager, S3 and CloudFormation. Don't use the root user.
- A web browser. A few steps use **AWS CloudShell**, a terminal inside the console.
- For Level 9, a way to make a zip file

New to Lambda? Do the [Lambda console lab](lambda-console.html) first.

> **Choose your language** with the tabs on any code block: Python or Node.js. Stay with it until the end.

> **Cost:** VPCs, subnets, route tables, security groups and gateway endpoints are free. Two things **cost money every hour, even when nobody uses them**: an interface endpoint (Levels 5 and 7, a little more than one US cent an hour for each Availability Zone) and a NAT gateway (Level 8, about six US cents an hour, plus its public address and data).

> **You can do this lab for almost nothing.** Read Levels 5, 7 and 8 without building them, and do all the others. We tested those three levels only as far as the form in the picture, to avoid the hourly charges. Their results are described as in the CLI version. If you do build them, do it in one sitting, and delete them right after.

### Step 0.1: Choose your Region

1. Sign in to the AWS console, open the Region menu at the top right, and choose **Asia Pacific (Singapore)**, `ap-southeast-1`.

The screenshots were taken in December 2026. AWS changes the console often, so a button may have moved. In the pictures and the text, `111122223333` stands for your account number. **Replace it with your own.** The other IDs in the pictures will also differ from yours.

### Step 0.2: Create two things to reach

1. In **DynamoDB**, choose **Create table**. Enter the name `dva-lab-orders` and the partition key `id` of the type **String**. Keep the default settings, and create it.
2. Choose the CloudShell icon at the top, and create a secret with a made-up value:

```bash
aws secretsmanager create-secret --name dva-lab/vpc-demo \
  --secret-string '{"password": "example-only"}' --query ARN
```

3. Copy the ARN into a text file. Below, it is called `YOUR-SECRET-ARN`.

- [ ] You have a table and a secret

## Level 1: A function that tests its network

**Goal:** see what a function can reach when it isn't in a VPC.

### Theory: Where a function normally runs

By default, a function runs in a network that **AWS manages**. It reaches the internet and all public AWS endpoints. What it can't reach is a private resource in your VPC, such as a database.

A failed call tells you a lot:

- `AccessDeniedException` is good news about the **network**. The request arrived, and the service said no.
- Silence, then a timeout, means that the request never arrived.

### Step 1.1: Create the function

1. In **IAM**, create a role for **AWS service**, **Lambda**. Attach `AWSLambdaBasicExecutionRole`, and name it `dva-lab-probe-role`.

::: python
2. In **Lambda**, create the function `dva-lab-probe` with the runtime **Python 3.13** and the architecture **arm64**. Turn on **Custom execution role**, and choose `dva-lab-probe-role`.
:::

::: node
2. In **Lambda**, create the function `dva-lab-probe` with the runtime **Node.js 24.x** and the architecture **arm64**. Turn on **Custom execution role**, and choose `dva-lab-probe-role`.
:::

3. Replace the code with this, and choose **Deploy**:

::: python
```python
import os
import socket

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

quick = Config(connect_timeout=2, read_timeout=2, retries={"total_max_attempts": 1})
dynamodb = boto3.client("dynamodb", config=quick)
secrets = boto3.client("secretsmanager", config=quick)


def read_table():
    dynamodb.get_item(TableName=os.environ["TABLE"], Key={"id": {"S": "1"}})


def read_secret():
    secrets.get_secret_value(SecretId=os.environ["SECRET_ID"])


def reach_internet():
    host, port = os.environ["PUBLIC_HOST"].split(":")
    socket.create_connection((host, int(port)), timeout=2).close()


def attempt(action):
    try:
        action()
        return "ok"
    except ClientError as error:
        return error.response["Error"]["Code"]
    except (BotoCoreError, OSError):
        return "no answer"


def lambda_handler(event, context):
    return {
        "dynamodb": attempt(read_table),
        "secret": attempt(read_secret),
        "internet": attempt(reach_internet),
    }
```
:::

::: node
```javascript
import { connect } from "node:net";
import { DynamoDBClient, GetItemCommand } from "@aws-sdk/client-dynamodb";
import { GetSecretValueCommand, SecretsManagerClient } from "@aws-sdk/client-secrets-manager";

const { PUBLIC_HOST, SECRET_ID, TABLE } = process.env;
const quick = { maxAttempts: 1, requestHandler: { connectionTimeout: 2000, socketTimeout: 2000 } };
const dynamodb = new DynamoDBClient(quick);
const secrets = new SecretsManagerClient(quick);

const readTable = () => dynamodb.send(new GetItemCommand({ TableName: TABLE, Key: { id: { S: "1" } } }));
const readSecret = () => secrets.send(new GetSecretValueCommand({ SecretId: SECRET_ID }));
const reachInternet = () =>
  new Promise((resolve, reject) => {
    const [host, port] = PUBLIC_HOST.split(":");
    const socket = connect({ host, port: Number(port), timeout: 2000 });
    socket.once("connect", () => resolve(socket.destroy()));
    socket.once("error", reject);
    socket.once("timeout", () => reject(socket.destroy()));
  });

const attempt = async (action) => {
  try {
    await action();
    return "ok";
  } catch (error) {
    return error?.$metadata?.httpStatusCode ? error.name : "no answer";
  }
};

export const handler = async () => {
  const actions = [readTable, readSecret, reachInternet];
  const [table, secret, internet] = await Promise.all(actions.map(attempt));
  return { dynamodb: table, secret, internet };
};
```
:::

The function tries three things: DynamoDB, Secrets Manager, and a server on the internet. Each attempt gets about two seconds and no second try, so that you don't wait for minutes. It never returns the secret.

4. Under **Configuration**, **General configuration**, set the memory to 256 MB and the timeout to 30 seconds.
5. Under **Environment variables**, add these:

| Key | Value |
| --- | --- |
| `TABLE` | `dva-lab-orders` |
| `SECRET_ID` | `dva-lab/vpc-demo` |
| `PUBLIC_HOST` | `checkip.amazonaws.com:443` |

6. Test it with the event `{}`:

```text
{"dynamodb": "AccessDeniedException", "secret": "AccessDeniedException", "internet": "ok"}
```

### Step 1.2: Add the permissions

Add this inline policy with the name `read` to `dva-lab-probe-role`:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "dynamodb:GetItem",
      "Resource": "arn:aws:dynamodb:ap-southeast-1:111122223333:table/dva-lab-orders"
    },
    {
      "Effect": "Allow",
      "Action": "secretsmanager:GetSecretValue",
      "Resource": "YOUR-SECRET-ARN"
    }
  ]
}
```

Test again until all three say `ok`. **This can take several minutes.** In our test, the secret worked after 15 seconds, and DynamoDB still refused for a few minutes. Don't go on before it works, or you will mix up two problems.

- [ ] First two refusals, then three times `ok`

> **Exam link:** a function needs a VPC only to reach **private** resources. "Put it in a VPC to make it more secure" is usually a wrong answer.

## Level 2: Build a private network

**Goal:** two private subnets that lead nowhere.

### Theory: VPC, subnet, route table

- A **VPC** is your own range of private addresses, here `10.42.0.0/16`.
- A **subnet** is a part of that range in **one** Availability Zone. You use two zones, so that one can fail.
- A **route table** says where packets may go. A subnet is **private** when no route leads to an internet gateway. Its name doesn't matter.
- A **security group** is a firewall around a resource. A new one lets everything **out** and nothing **in**.

### Step 2.1: Create the VPC

1. Open **VPC**, and choose **Create VPC**, then **VPC and more**.
2. Enter `dva-lab` as the name, and `10.42.0.0/16` as the **IPv4 CIDR block**.
3. Choose **2** Availability Zones, **0** public subnets and **2** private subnets.
4. **NAT gateways:** choose **None**. It costs money by the hour.
5. **VPC endpoints:** choose **None**. You add them yourself in Level 4.

![The preview shows what you get: two private subnets, each with its own route table.](images/vpc/wizard.webp)

6. Leave both **DNS options** ticked. Level 5 needs them. Choose **Create VPC**.

### Step 2.2: Look at the routes

Choose **Route tables**, and open `dva-lab-rtb-private1-…`. It has one route: `10.42.0.0/16` to `local`. Packets can travel **inside** the VPC, and nowhere else.

### Step 2.3: Create two security groups

1. Choose **Security groups**, then **Create security group**. Enter the name `dva-lab-function` and any description. Choose your **dva-lab-vpc**, and not the default VPC.
2. Add no inbound rule, and keep the outbound rule that allows everything. Create it.
3. Create a second one, `dva-lab-endpoint`, in the same way. Level 5 uses it.

- [ ] The route tables have only the local route
- [ ] Both groups belong to `dva-lab-vpc`

> **Exam link:** a **public** subnet has a route to an internet gateway. That route is the only difference.

## Level 3: Attach the function, and hear nothing

**Goal:** see what a function loses when it joins a VPC.

### Theory: Network interfaces

To join a VPC, Lambda places **network interfaces** in your subnets. It uses the function's role for that, so the role needs permissions such as `ec2:CreateNetworkInterface`. AWS has a managed policy for this: `AWSLambdaVPCAccessExecutionRole`.

From then on, **all** traffic of the function follows your route table.

### Step 3.1: Give the permission, and attach

1. In IAM, attach `AWSLambdaVPCAccessExecutionRole` to `dva-lab-probe-role`. Without it, saving fails with `The provided execution role does not have permissions to call CreateNetworkInterface on EC2`.
2. In the function, choose **Configuration**, then **VPC**, then **Edit**.
3. Choose `dva-lab-vpc`, **both** private subnets, and the security group `dva-lab-function`. Save. This takes about three minutes the first time.

![The function is in two private subnets, and its group has no inbound rules.](images/vpc/function-vpc.webp)

### Step 3.2: Call it

Test the function again:

```text
{"dynamodb": "no answer", "secret": "no answer", "internet": "no answer"}
```

The same code, the same role, and nothing works. Notice the kind of failure: no error message from a service, only silence.

- [ ] The function is attached, and hears nothing
- [ ] You can say why the role isn't the problem now

> **Exam link:** the usual wrong answer is "move the function to a public subnet". It doesn't help, because Lambda never gives the function a **public IP address**, and an internet gateway needs one.

## Level 4: A gateway endpoint for DynamoDB

**Goal:** the first door, for free.

### Theory: Two kinds of endpoint

| | Gateway endpoint | Interface endpoint |
| --- | --- | --- |
| For | S3 and DynamoDB only | Most AWS services |
| Works through | A route | A network interface with a private address |
| Security group | None | Yes |
| Additional charge | None | For each hour and gigabyte |
| Usable from your office network | No | Yes |

### Step 4.1: Create it

1. In **VPC**, choose **Endpoints**, then **Create endpoint**. Enter the name `dva-lab-dynamodb`, and keep **AWS services**.
2. Search for `dynamodb`. There are several results. Select the one with the type **Gateway**. The others cost money.

![Look at the type, not only at the name. Only the gateway is free.](images/vpc/gateway-type.webp)

3. Choose `dva-lab-vpc`, and tick the route tables of **both private subnets**.

![The endpoint works only for the route tables that you tick here.](images/vpc/route-tables.webp)

4. Keep the policy **Full access**, and choose **Create endpoint**.

### Step 4.2: See what changed

1. Open the route table `dva-lab-rtb-private1-…` again. It has a new line:

![The new route leads DynamoDB's addresses to the endpoint.](images/vpc/route.webp)

The **prefix list** `pl-…` stands for DynamoDB's public addresses in this Region.

2. Test the function. `dynamodb` says `ok`, and the other two still give no answer.

- [ ] DynamoDB answers, and you didn't touch the function

> **Exam link:** "private access to S3 or DynamoDB at the lowest cost" means a gateway endpoint, and a route in the right route table.

## Level 5: An interface endpoint for Secrets Manager

**Goal:** the second door, and the mistake that nearly everybody makes.

### Theory: A network interface with a name

An **interface endpoint** puts a network interface with a private address into your subnet. With **private DNS**, the normal name of the service leads to that address. So you don't change your code.

It has a **security group**, and that must let the function **in** on port 443. You don't need a rule for the reply. Security groups are **stateful**: what was allowed in may answer. A **network ACL** is stateless, and there you'd need a rule in each direction.

### Step 5.1: Create it

> **This costs money for each hour.** Read the level first. Create the endpoint only if you will delete it today.

1. Create another endpoint with the name `dva-lab-secrets`. Search for `secretsmanager`, and select `com.amazonaws.ap-southeast-1.secretsmanager` with the type **Interface**.
2. Choose `dva-lab-vpc`. Keep **Enable private DNS name** ticked.

![Private DNS is on. Every zone that you tick is charged separately.](images/vpc/interface-form.webp)

3. Tick **one** Availability Zone, and select its private subnet. Real systems use one in each zone.
4. As the security group, choose **only** `dva-lab-endpoint`, and create the endpoint. Wait until its status is **Available**.
5. Test the function. The secret still gives `no answer`.

### Step 5.2: Find the reason

Work along the path, one question at a time:

```flow
Does the name lead to the endpoint? **Private DNS** is on
Is there a route? The endpoint is **inside** the VPC, so `local` is enough
May the function send? Its group lets everything **out**
May the endpoint receive? Its group lets nothing **in**: here it is
```

1. Open the security group `dva-lab-endpoint`, and choose **Edit inbound rules**.
2. Add a rule of the type **HTTPS**. As the source, choose the security group `dva-lab-function`. Save, and test again.

`secret` says `ok`. The rule names a **group** and not an address range. So it stays right when addresses change, and nobody else in the VPC gets in.

- [ ] You can name the four questions in order
- [ ] You can explain what private DNS saves you from changing

> **Exam link:** "an interface endpoint with private DNS exists, IAM is correct, and requests time out" means that the endpoint's security group doesn't allow port **443** from the caller.

## Level 6: A policy on the door

**Goal:** limit what may pass through an endpoint.

### Theory: A path with a guard

An endpoint is a path and not a permission. But a path can have a guard: the **endpoint policy**. **Both** the role's policy and the endpoint's policy must allow a request.

This helps against data leaving your company. A function in this VPC can't copy anything into a table of somebody else's account.

| What you see | Where to look |
| --- | --- |
| Silence, then a timeout | Route table, endpoint, security group, network ACL |
| `AccessDeniedException` at once | Role, endpoint policy, resource policy, KMS key policy |

### Step 6.1: Let only another table through

1. Select the endpoint `dva-lab-dynamodb`. Choose **Actions**, then **Manage policy**, then **Custom**. Enter this, and save:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": "*",
      "Action": "dynamodb:GetItem",
      "Resource": "arn:aws:dynamodb:ap-southeast-1:111122223333:table/another-table"
    }
  ]
}
```

2. Test the function. DynamoDB now says `AccessDeniedException`, and it says so at once. The network works, and a policy refuses.

A new policy can take some minutes to work everywhere. If the answer doesn't change, wait and test again.

### Step 6.2: Correct it

Change `another-table` to `dva-lab-orders`, save, and test until it says `ok`. In our test, this took five minutes.

- [ ] You saw both kinds of failure on the same call

> **Exam link:** "only our own buckets or tables may be reached from this VPC" means an endpoint policy.

## Level 7: A secret for one door only

**Goal:** make stolen credentials useless outside your network.

### Theory: aws:SourceVpce

The condition key `aws:SourceVpce` holds the ID of the endpoint that a request came through. A resource policy can refuse every request that came another way. The same condition in a **bucket policy** makes an S3 bucket readable only from your VPC.

### Step 7.1: Put the condition into the secret

This needs the endpoint from Level 5. **Without it, only read this level**, because nobody could read the secret any more.

1. Copy the ID of the endpoint `dva-lab-secrets`. It starts with `vpce-`.
2. In **Secrets Manager**, open `dva-lab/vpc-demo`. Under **Resource permissions**, choose **Edit permissions**, and enter this:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Deny",
      "Principal": "*",
      "Action": "secretsmanager:GetSecretValue",
      "Resource": "*",
      "Condition": { "StringNotEquals": { "aws:SourceVpce": "YOUR-ENDPOINT-ID" } }
    }
  ]
}
```

3. Choose **Retrieve secret value**. You are refused, even as an administrator, because your browser comes over the internet. The function still says `ok`.

Be careful with a `Deny` like this. It denies only `GetSecretValue`, so you can still change the policy and delete the secret. With `"Action": "secretsmanager:*"`, you would lock yourself out.

- [ ] You can explain why the function may read the secret and you may not

> **Exam link:** `aws:SourceVpce` names one endpoint, and `aws:SourceVpc` a whole VPC. `aws:SourceIp` doesn't help here, because requests through an endpoint have private addresses.

## Level 8: A NAT gateway for the internet

**Goal:** know what it takes to reach something that no endpoint leads to.

### Theory: Out, but not in

A payment provider on the internet has no VPC endpoint in your account. For that you need a **NAT gateway**. It has a public address, and opens connections for private resources. Nobody outside can use it to come in. For IPv6, an **egress-only internet gateway** does this job.

```flow
The function, in a **private** subnet
Route `0.0.0.0/0` to the **NAT gateway**, in a **public** subnet
Route `0.0.0.0/0` to the **internet gateway**
The internet
```

This is the classic, **zonal** NAT gateway. The console now also offers a **regional** one, which works across the Availability Zones of the VPC. The exam usually means the zonal kind, with one in each zone, so that a failed zone doesn't cut off the others.

The endpoints are still worth it, even with a NAT gateway:

- The traffic stays off the public path, and a policy can demand that.
- Data to DynamoDB and S3 through a gateway endpoint isn't charged by the NAT gateway. For large amounts, that is the biggest saving in this whole lab.

### Step 8.1: If you want to build it

**This is the most expensive part of the lab.** Most readers should continue with Level 9.

1. **Internet gateways:** create `dva-lab-internet`, and attach it to `dva-lab-vpc`.
2. **Subnets:** create `dva-lab-public` in `dva-lab-vpc` with the range `10.42.0.0/20`.
3. **Route tables:** create `dva-lab-rtb-public`. Add the route `0.0.0.0/0` to the internet gateway, and associate it with `dva-lab-public`.
4. **NAT gateways:** create `dva-lab-nat`. Choose the **Zonal** kind, the subnet `dva-lab-public`, and **Allocate Elastic IP**. Wait until it is **Available**.
5. In **both** private route tables, add the route `0.0.0.0/0` to the NAT gateway, and test the function. `internet` says `ok`.

Then delete it **now**, not later:

6. Remove the two routes to the NAT gateway. Delete the NAT gateway, and wait until its state is **Deleted**.
7. Under **Elastic IPs**, select the address of this lab, and choose **Release**. An address that nobody uses costs money too.

- [ ] You can draw the path from a private subnet to the internet
- [ ] If you built it: the NAT gateway is deleted, and its address is released

> **Exam link:** AWS services: endpoint. Any other address on the internet: NAT gateway. Neither, and no private resource needed: leave the function out of the VPC.

## Level 9: Rebuild it from a template

**Goal:** describe the private network and its doors in one file.

### Theory: Networks belong in templates

Clicking a network together takes many steps, and one wrong tick is hard to find later. A template always builds the same network, and deletes it completely.

- You don't write `AWSLambdaVPCAccessExecutionRole`. SAM adds it when a function has a `VpcConfig`.
- The interface endpoint has a **condition**. The parameter `PaidEndpoint` is `no`, so the stack has no hourly charges.
- The template has no NAT gateway, so the function reports `no answer` for the internet. That is the intention.

### Step 9.1: Prepare the files

::: python
On your computer, make `probe.zip` with the code from Step 1.1. It contains one file named `lambda_function.py`, at the top of the zip and not in a folder.
:::

::: node
On your computer, make `probe.zip` with the code from Step 1.1. It contains one file named `index.mjs`, at the top of the zip and not in a folder.
:::

Save this as `template.yaml`:

```yaml
AWSTemplateFormatVersion: "2010-09-09"
Transform: AWS::Serverless-2016-10-31
Description: DVA lab - a function in a private network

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
  PaidEndpoint:
    Description: An interface endpoint costs money for each hour
    Type: String
    Default: "no"
    AllowedValues: ["no", "yes"]

Conditions:
  WithPaidEndpoint: !Equals [!Ref PaidEndpoint, "yes"]

Resources:
  Network:
    Type: AWS::EC2::VPC
    Properties:
      CidrBlock: 10.43.0.0/16
      EnableDnsSupport: true
      EnableDnsHostnames: true

  SubnetA:
    Type: AWS::EC2::Subnet
    Properties:
      VpcId: !Ref Network
      CidrBlock: 10.43.1.0/24
      AvailabilityZone: !Select [0, !GetAZs ""]

  SubnetB:
    Type: AWS::EC2::Subnet
    Properties:
      VpcId: !Ref Network
      CidrBlock: 10.43.2.0/24
      AvailabilityZone: !Select [1, !GetAZs ""]

  PrivateRoutes:
    Type: AWS::EC2::RouteTable
    Properties:
      VpcId: !Ref Network

  RoutesA:
    Type: AWS::EC2::SubnetRouteTableAssociation
    Properties:
      SubnetId: !Ref SubnetA
      RouteTableId: !Ref PrivateRoutes

  RoutesB:
    Type: AWS::EC2::SubnetRouteTableAssociation
    Properties:
      SubnetId: !Ref SubnetB
      RouteTableId: !Ref PrivateRoutes

  FunctionGroup:
    Type: AWS::EC2::SecurityGroup
    Properties:
      GroupDescription: The function
      VpcId: !Ref Network

  EndpointGroup:
    Type: AWS::EC2::SecurityGroup
    Properties:
      GroupDescription: HTTPS from the function only
      VpcId: !Ref Network
      SecurityGroupIngress:
        - IpProtocol: tcp
          FromPort: 443
          ToPort: 443
          SourceSecurityGroupId: !Ref FunctionGroup

  DynamoDbEndpoint:
    Type: AWS::EC2::VPCEndpoint
    Properties:
      VpcEndpointType: Gateway
      VpcId: !Ref Network
      ServiceName: !Sub "com.amazonaws.${AWS::Region}.dynamodb"
      RouteTableIds: [!Ref PrivateRoutes]
      PolicyDocument:
        Version: "2012-10-17"
        Statement:
          - Effect: Allow
            Principal: "*"
            Action: dynamodb:GetItem
            Resource: !GetAtt Orders.Arn

  SecretsEndpoint:
    Type: AWS::EC2::VPCEndpoint
    Condition: WithPaidEndpoint
    Properties:
      VpcEndpointType: Interface
      VpcId: !Ref Network
      ServiceName: !Sub "com.amazonaws.${AWS::Region}.secretsmanager"
      SubnetIds: [!Ref SubnetA]
      SecurityGroupIds: [!Ref EndpointGroup]
      PrivateDnsEnabled: true

  Orders:
    Type: AWS::Serverless::SimpleTable

  Demo:
    Type: AWS::SecretsManager::Secret
    Properties:
      Name: !Sub "${AWS::StackName}-demo"
      GenerateSecretString: {}

  Probe:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri:
        Bucket: !Ref CodeBucket
        Key: probe.zip
      Handler: !Ref Handler
      Runtime: !Ref Runtime
      Architectures: [arm64]
      MemorySize: 256
      Timeout: 30
      VpcConfig:
        SubnetIds: [!Ref SubnetA, !Ref SubnetB]
        SecurityGroupIds: [!Ref FunctionGroup]
      Environment:
        Variables:
          TABLE: !Ref Orders
          SECRET_ID: !Ref Demo
          PUBLIC_HOST: checkip.amazonaws.com:443
      Policies:
        - Version: "2012-10-17"
          Statement:
            - Effect: Allow
              Action: dynamodb:GetItem
              Resource: !GetAtt Orders.Arn
            - Effect: Allow
              Action: secretsmanager:GetSecretValue
              Resource: !Ref Demo

Outputs:
  Function:
    Value: !Ref Probe
```

In **S3**, create a bucket in Singapore with a name that starts with `dva-lab-code-`, followed by a few random characters. Keep all the other settings. Upload both files to the top of it.

### Step 9.2: Create a role for CloudFormation

1. In IAM, create a role. Keep **AWS service**, choose **CloudFormation**, and select the use case **CloudFormation** below it. Name it `dva-lab-cfn-role`.
2. Add this inline policy with the name `build-vpc`:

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
        "dynamodb:*", "secretsmanager:*", "lambda:*"
      ],
      "Resource": [
        "arn:aws:dynamodb:ap-southeast-1:*:table/dva-lab-vpc-*",
        "arn:aws:secretsmanager:ap-southeast-1:*:secret:dva-lab-vpc-*",
        "arn:aws:lambda:ap-southeast-1:*:function:dva-lab-vpc-*"
      ]
    },
    {
      "Sid": "MakeAPassword",
      "Effect": "Allow",
      "Action": "secretsmanager:GetRandomPassword",
      "Resource": "*"
    },
    {
      "Sid": "BuildTheNetwork",
      "Effect": "Allow",
      "Action": [
        "ec2:Describe*", "ec2:CreateTags", "ec2:CreateVpc", "ec2:ModifyVpcAttribute",
        "ec2:CreateSubnet", "ec2:CreateRouteTable", "ec2:AssociateRouteTable",
        "ec2:CreateSecurityGroup", "ec2:AuthorizeSecurityGroupIngress",
        "ec2:AuthorizeSecurityGroupEgress", "ec2:CreateVpcEndpoint"
      ],
      "Resource": "*"
    },
    {
      "Sid": "ChangeOnlyTheLabNetwork",
      "Effect": "Allow",
      "Action": [
        "ec2:DeleteVpc", "ec2:DeleteSubnet", "ec2:DeleteRouteTable",
        "ec2:DisassociateRouteTable", "ec2:DeleteSecurityGroup",
        "ec2:RevokeSecurityGroupIngress", "ec2:RevokeSecurityGroupEgress",
        "ec2:ModifyVpcEndpoint", "ec2:DeleteVpcEndpoints"
      ],
      "Resource": "*",
      "Condition": {
        "StringLike": {
          "aws:ResourceTag/aws:cloudformation:stack-name": "dva-lab-vpc-*"
        }
      }
    },
    {
      "Sid": "ManageTheRole",
      "Effect": "Allow",
      "Action": [
        "iam:CreateRole", "iam:DeleteRole", "iam:GetRole", "iam:PassRole",
        "iam:AttachRolePolicy", "iam:DetachRolePolicy", "iam:GetRolePolicy", "iam:PutRolePolicy",
        "iam:DeleteRolePolicy", "iam:TagRole", "iam:UntagRole"
      ],
      "Resource": "arn:aws:iam::*:role/dva-lab-vpc-*"
    }
  ]
}
```

Look at **ChangeOnlyTheLabNetwork**. A new VPC has no name or ID yet, so the policy can't list it. But CloudFormation gives each resource a **tag** with the name of its stack. The role may change and delete only resources with that tag, and not your other networks.

Delete this role as soon as the lab is finished.

### Step 9.3: Create the stack

1. Open this **quick create** link. Replace `YOUR-BUCKET` twice:

```text
https://ap-southeast-1.console.aws.amazon.com/cloudformation/home?region=ap-southeast-1#/stacks/create/review?templateURL=https://YOUR-BUCKET.s3.ap-southeast-1.amazonaws.com/template.yaml&stackName=dva-lab-vpc-test&param_CodeBucket=YOUR-BUCKET
```

::: python
2. The bucket is already filled in. Keep `lambda_function.lambda_handler`, `python3.13` and **PaidEndpoint** `no`.
:::

::: node
2. The bucket is already filled in. Choose `index.handler` and `nodejs24.x`, and keep **PaidEndpoint** `no`.
:::

3. Under **Permissions**, select `dva-lab-cfn-role`.
4. Read the boxes at the end, tick them, and choose **Create stack**. It takes about five minutes, mostly for the function's network interfaces.

![VPC, subnets, routes and endpoint come from one file. Your stack has the name `dva-lab-vpc-test`.](images/vpc/stack.webp)

5. On the tab **Outputs**, copy the name of the function, and test it in Lambda with `{}`. DynamoDB says `ok`, and the other two give no answer.

- [ ] The stack is complete, and only DynamoDB answers
- [ ] You can say what would change with `PaidEndpoint` set to `yes`

## When something goes wrong

| What you see | Likely cause | What to do |
| --- | --- | --- |
| `Task timed out` after the function joined a VPC | There is no route to what it calls | Endpoint for AWS services, NAT gateway for the internet |
| The role may not call `CreateNetworkInterface` | The VPC permissions are missing | Attach `AWSLambdaVPCAccessExecutionRole` |
| `AccessDeniedException` although the policy is right | The new permission hasn't reached the service yet | Wait up to ten minutes, and test again |
| The gateway endpoint exists, and DynamoDB still times out | It is in another route table | Add the tables of the **function's** subnets |
| The interface endpoint exists, and calls time out | Its security group doesn't allow port 443 | Allow it from the function's security group |
| Interface endpoint: the name still leads to a public address | Private DNS is off, or the VPC's DNS settings are | Turn on all three |
| The function in a public subnet can't reach the internet | It has no public address | Private subnet and NAT gateway |
| A security group or subnet can't be deleted | Lambda's network interfaces still use it | Wait up to 20 minutes after deleting the function |
| The VPC can't be deleted | Something is still in it | Delete the function and the endpoints first |

## Clean up

Delete only what this lab created. Read the name on each page before you confirm. If you skipped a level, skip its items here. **Start with what costs money by the hour.**

1. **NAT gateway**, if you built Level 8: delete it, then release its Elastic IP address.
2. **Endpoints:** in VPC, delete `dva-lab-secrets` and `dva-lab-dynamodb`.
3. **Stack:** in CloudFormation, delete the stack `dva-lab-vpc-test`. It can take 20 minutes, because Lambda's network interfaces go slowly. It needs `dva-lab-cfn-role`, so don't delete that before it.
4. **Function:** in Lambda, delete `dva-lab-probe`.
5. **Table and bucket:** in DynamoDB, delete `dva-lab-orders`. In S3, choose **Empty** and then **Delete** for your `dva-lab-code-` bucket.
6. **Secret:** use CloudShell to delete it at once. This **can't be undone**:

```bash
aws secretsmanager delete-secret --secret-id dva-lab/vpc-demo \
  --force-delete-without-recovery --query Name
```

7. **Network interfaces:** wait until this shows nothing. It can take 20 minutes. Lambda may still need the role in the meantime, so keep it until then:

```bash
aws ec2 describe-network-interfaces --region ap-southeast-1 --output text \
  --filters "Name=group-name,Values=dva-lab-function" \
  --query "NetworkInterfaces[].Description"
```

8. **Security group:** delete `dva-lab-endpoint` first, because its rule names the other group.
9. **VPC:** under **Your VPCs**, select `dva-lab-vpc`, and choose **Actions**, then **Delete VPC**. Read the list. It should contain only the lab's subnets, route tables and security group.
10. **Roles:** in IAM, delete `dva-lab-probe-role` and `dva-lab-cfn-role`.
11. **Logs:** in CloudWatch, delete the log groups that start with `/aws/lambda/dva-lab-probe` or `/aws/lambda/dva-lab-vpc`.

- [ ] Under **Endpoints**, **NAT gateways** and **Elastic IPs**, nothing from the lab is left
- [ ] `dva-lab-vpc` is gone

## Flashcards

- What makes a subnet public? :: A route to an internet gateway in its route table.
- What does a function lose when it joins a VPC? :: Its internet access. All traffic follows your routes.
- Does a public subnet give a function internet access? :: No. It gets no public IP address. Use a private subnet and a NAT gateway.
- Which services have a gateway endpoint? :: S3 and DynamoDB only.
- What does an interface endpoint's security group need? :: Port 443 inbound from the caller.
- What does private DNS do? :: The service's normal name leads to the endpoint, so the code doesn't change.
- Timeout or `AccessDenied`: which one is the network? :: The timeout. `AccessDenied` means that the request arrived.
- Which permission does a function need to join a VPC? :: `ec2:CreateNetworkInterface` and related ones, in `AWSLambdaVPCAccessExecutionRole`.
- Security group or network ACL: which one is stateful? :: The security group. The network ACL needs a rule for each direction.
- How do you block one address range? :: With a deny rule in a network ACL.
- Which condition ties a request to one endpoint? :: `aws:SourceVpce`
- Where does a NAT gateway stand? :: In a public subnet. The private route table leads to it.

## Sources

- [Giving Lambda functions access to a VPC](https://docs.aws.amazon.com/lambda/latest/dg/configuration-vpc.html)
- [Internet access for functions in a VPC](https://docs.aws.amazon.com/lambda/latest/dg/configuration-vpc-internet.html)
- [Gateway endpoints](https://docs.aws.amazon.com/vpc/latest/privatelink/gateway-endpoints.html)
- [Gateway endpoints for DynamoDB](https://docs.aws.amazon.com/vpc/latest/privatelink/vpc-endpoints-ddb.html)
- [Interface endpoints](https://docs.aws.amazon.com/vpc/latest/privatelink/create-interface-endpoint.html)
- [Endpoint policies](https://docs.aws.amazon.com/vpc/latest/privatelink/vpc-endpoints-access.html)
- [Secrets Manager and VPC endpoints](https://docs.aws.amazon.com/secretsmanager/latest/userguide/vpc-endpoint-overview.html)
- [NAT gateways](https://docs.aws.amazon.com/vpc/latest/userguide/vpc-nat-gateway.html)
- [Security groups](https://docs.aws.amazon.com/vpc/latest/userguide/vpc-security-groups.html)

## Question 1

**Domain:** Troubleshooting and Optimization
**Topic:** Lambda in a VPC

A function works until a developer attaches it to two private subnets to reach a database. Now its writes to Amazon DynamoDB time out. The role hasn't changed.

Which solution restores access at the LOWEST cost?

- A. A NAT gateway in one of the private subnets
- B. A gateway endpoint for DynamoDB in the subnets' route table
- C. An interface endpoint for DynamoDB in each subnet
- D. `AmazonDynamoDBFullAccess` on the function's role

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The function follows the VPC's routes, and a gateway endpoint adds the missing one without an additional charge. A NAT gateway costs money and has to be in a public subnet. An interface endpoint works too, but is charged by the hour. A timeout isn't a missing permission.

</details>

## Question 2

**Domain:** Troubleshooting and Optimization
**Topic:** Endpoint security groups

A developer creates an interface endpoint with private DNS for AWS Secrets Manager. A function in the same VPC still times out. Both security groups were just created and have no inbound rules.

What should the developer do?

- A. Allow inbound port 443 on the function's security group from the endpoint
- B. Add a route to the endpoint in the route table
- C. Turn off private DNS
- D. Allow inbound port 443 on the endpoint's security group from the function's security group

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** The function opens the connection, so the endpoint must accept it. The reply is allowed automatically, because security groups are stateful, so the function's group needs no inbound rule. Interface endpoints are reached through the local route. Without private DNS, the service's name would lead to its public address.

</details>

## Question 3

**Domain:** Security
**Topic:** Endpoint policies

A function reaches Amazon S3 through a gateway endpoint. Security rules say that code in this VPC must not be able to copy data to buckets outside the company, whatever its role allows.

What should the developer do?

- A. Add an endpoint policy that allows only the company's buckets
- B. Encrypt the company's buckets with a customer managed key
- C. Add a deny rule for S3 to the network ACL
- D. Move the function out of the VPC

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Every request through the endpoint must be allowed by its policy as well as by the role. Encryption of the company's own buckets doesn't stop a copy to another one. A network ACL knows addresses, not buckets, so it would block S3 completely. Outside the VPC, the endpoint wouldn't be used at all.

</details>

## Question 4

**Domain:** Development with AWS Services
**Topic:** When to use a VPC

A new function reads from Amazon DynamoDB and calls a public weather API. It needs no private resources, and there is no rule about network paths.

Which network configuration is BEST?

- A. A public subnet with an internet gateway
- B. Private subnets with a NAT gateway and a gateway endpoint
- C. No VPC configuration
- D. Private subnets with an interface endpoint for the weather API

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Without a VPC, the function reaches both, at no additional cost, with TLS and IAM as protection. In a public subnet it has no public address and no way out. A NAT gateway works but costs money for nothing. The weather API isn't offered through an endpoint.

</details>

## Question 5

**Domain:** Security
**Topic:** Restricting access to an endpoint

An S3 bucket must be readable only by requests that come through one VPC endpoint. Credentials that leak must be useless from anywhere else.

What should the developer add to the bucket policy?

- A. An allow statement for the function's private IP address
- B. A deny statement for requests without TLS
- C. An allow statement with `aws:SourceIp` set to the VPC's address range
- D. A deny statement for `s3:GetObject` unless `aws:SourceVpce` matches the endpoint

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** The condition holds the endpoint's ID, and an explicit deny beats every allow. `aws:SourceIp` holds public addresses and isn't available for requests through a VPC endpoint, so private ranges don't work there. Requiring TLS is good practice but doesn't look at where a request comes from.

</details>
