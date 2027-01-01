# VPC lab: from zero to advanced

**Domains:** Security, Troubleshooting and Optimization, Development with AWS Services

In this lab you lock a function in a private network, watch every call hang, and open one door at a time. The code never changes. Only routes, endpoints and security groups do, and that's exactly what the exam asks about. The code comes in **Python, Node.js and Rust**: choose the one you like.

```flow
**Levels 1 to 3:** a function that tests its own network, a private network, and silence
**Levels 4 to 5:** a gateway endpoint and an interface endpoint
**Levels 6 to 7:** policies on the doors
**Level 8:** a NAT gateway for the internet
**Level 9:** all of it in one template
```

## Objectives

- [ ] Build a VPC with private subnets, a route table and security groups
- [ ] Attach a function to it, and explain what the function loses
- [ ] Reach DynamoDB through a gateway endpoint, and Secrets Manager through an interface endpoint
- [ ] Tell a blocked network from a missing permission
- [ ] Limit an endpoint with a policy, and a secret to one endpoint
- [ ] Say when only a NAT gateway helps, and what it costs

## Level 0: Get ready

### What you need

- An AWS account that you use for learning, never one that runs real systems
- An IAM identity that may manage VPCs, Lambda, IAM roles, DynamoDB, Secrets Manager and logs. Don't use the root user.
- AWS CLI version 2, `zip`, and a terminal running bash or zsh. On Windows, use WSL.
- For Level 9 only, the [AWS SAM CLI](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html)

> **Choose your language** with the tabs on any code block: Python, Node.js or Rust. The code changes, and the AWS commands stay the same. Stay with one language until the end.

::: python
Nothing else to install. The Lambda runtime already includes `boto3`, the AWS SDK for Python.
:::

::: node
Nothing else to install. The Lambda runtime already includes version 3 of the AWS SDK for JavaScript.
:::

::: rust
Install [Rust](https://www.rust-lang.org/tools/install) and [Cargo Lambda](https://www.cargo-lambda.info/guide/installation.html). Check both with `cargo lambda --version`.
:::

> **Cost:** VPCs, subnets, route tables, security groups and gateway endpoints have no additional charge. Two things **cost money every hour, even when nobody uses them**: an interface endpoint from Level 5 on (a little more than one US cent for each Availability Zone), and a NAT gateway in Level 8 (about six US cents, plus its public address and data). Finish Levels 5 to 8 in one sitting, and clean up on the same day. Then the lab costs well under one US dollar.

### Step 0.1: Make a folder and a settings file

```bash
mkdir -p ~/dva-vpc-lab
cd ~/dva-vpc-lab
```

::: python
Save this as `lab.env`:

```bash
export AWS_REGION=ap-southeast-1
export AWS_PAGER=""
export ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
export RUNTIME=python3.13
```
:::

::: node
Save this as `lab.env`:

```bash
export AWS_REGION=ap-southeast-1
export AWS_PAGER=""
export ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
export RUNTIME=nodejs24.x
```
:::

::: rust
Save this as `lab.env`:

```bash
export AWS_REGION=ap-southeast-1
export AWS_PAGER=""
export ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
export RUNTIME=provided.al2023
```
:::

Load the settings:

```bash
source lab.env
```

Check which account and identity you are using:

```bash
aws sts get-caller-identity
```

If the ARN ends in `:root`, stop and switch to another identity.

> **Each time you open a new terminal**, run `cd ~/dva-vpc-lab` and then `source lab.env`.

### Step 0.2: Create two things to reach

Create a table:

```bash
aws dynamodb create-table --table-name dva-lab-orders \
  --attribute-definitions AttributeName=id,AttributeType=S \
  --key-schema AttributeName=id,KeyType=HASH \
  --billing-mode PAY_PER_REQUEST --query TableDescription.TableName
```

Wait until it is ready:

```bash
aws dynamodb wait table-exists --table-name dva-lab-orders
```

Create a secret, and keep its ARN in `lab.env`:

```bash
SECRET_ARN=$(aws secretsmanager create-secret --name dva-lab/vpc-demo \
  --secret-string '{"password": "example-only"}' --query ARN --output text)
echo "export SECRET_ARN=$SECRET_ARN" >> lab.env
source lab.env
```

- [ ] You have a table and a secret

## Level 1: A function that tests its network

**Goal:** see what a function can reach when it isn't in a VPC.

### Step 1.1: Write it

The function tries three things: read from **DynamoDB**, read a secret from **Secrets Manager**, and open a connection to a server on the **internet**. Each attempt gets about two seconds and no second try, so that you don't wait for minutes.

::: python
Save this as `probe.py`:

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


def handler(event, context):
    return {
        "dynamodb": attempt(read_table),
        "secret": attempt(read_secret),
        "internet": attempt(reach_internet),
    }
```

Save this as `build.sh`:

```bash
#!/bin/bash
set -e
rm -rf dist
mkdir dist
for file in *.py; do zip -q "dist/${file%.py}.zip" "$file"; done
```
:::

::: node
Save this as `probe.mjs`:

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

Save this as `build.sh`:

```bash
#!/bin/bash
set -e
rm -rf dist
mkdir dist
for file in *.mjs; do zip -q "dist/${file%.mjs}.zip" "$file"; done
```
:::

::: rust
Save this as `Cargo.toml`:

```toml
[package]
name = "dva-vpc-lab"
version = "0.1.0"
edition = "2024"

[dependencies]
aws-config = "1"
aws-sdk-dynamodb = "1"
aws-sdk-secretsmanager = "1"
lambda_runtime = "1"
serde_json = "1"
tokio = { version = "1", features = ["macros", "net", "time"] }
```

Save this as `src/bin/probe.rs`:

```rust
use std::env;
use std::time::Duration;

use aws_config::{BehaviorVersion, retry::RetryConfig, timeout::TimeoutConfig};
use aws_sdk_dynamodb::{error::ProvideErrorMetadata, types::AttributeValue};
use lambda_runtime::{Error, LambdaEvent, run, service_fn};
use serde_json::{Value, json};
use tokio::{net::TcpStream, time::timeout};

const LIMIT: Duration = Duration::from_secs(2);

/// An error with a code comes from the service. One without a code means that nobody answered.
fn outcome<T, E: ProvideErrorMetadata>(result: Result<T, E>) -> String {
    match result {
        Ok(_) => "ok".into(),
        Err(error) => error.code().unwrap_or("no answer").into(),
    }
}

struct App {
    dynamodb: aws_sdk_dynamodb::Client,
    secrets: aws_sdk_secretsmanager::Client,
}

impl App {
    async fn handler(&self, _: LambdaEvent<Value>) -> Result<Value, Error> {
        let id = AttributeValue::S("1".into());
        let table = self.dynamodb.get_item().table_name(env::var("TABLE")?).key("id", id);
        let secret = self.secrets.get_secret_value().secret_id(env::var("SECRET_ID")?);
        let internet = timeout(LIMIT, TcpStream::connect(env::var("PUBLIC_HOST")?));
        let (table, secret, internet) = tokio::join!(table.send(), secret.send(), internet);
        Ok(json!({
            "dynamodb": outcome(table),
            "secret": outcome(secret),
            "internet": if matches!(internet, Ok(Ok(_))) { "ok" } else { "no answer" },
        }))
    }
}

#[tokio::main]
async fn main() -> Result<(), Error> {
    let config = aws_config::defaults(BehaviorVersion::latest())
        .retry_config(RetryConfig::disabled())
        .timeout_config(TimeoutConfig::builder().operation_timeout(LIMIT).build())
        .load()
        .await;
    let app = App {
        dynamodb: aws_sdk_dynamodb::Client::new(&config),
        secrets: aws_sdk_secretsmanager::Client::new(&config),
    };
    run(service_fn(|event| app.handler(event))).await
}
```

Save this as `build.sh`:

```bash
#!/bin/bash
set -e
cargo lambda build --release --arm64 --output-format zip
rm -rf dist
mkdir dist
for file in src/bin/*.rs; do
  name=$(basename "$file" .rs)
  cp "target/lambda/$name/bootstrap.zip" "dist/$name.zip"
done
```

The first build takes a few minutes, and later ones are quick.
:::

The function never returns the secret. It only says whether it could read it.

### Step 1.2: Create it

Save this as `create-function.sh`:

```bash
#!/bin/bash
file=${1//-/_}
aws iam create-role --role-name "dva-lab-$1-role" --query Role.Arn \
  --assume-role-policy-document file://lambda-trust.json
aws iam attach-role-policy --role-name "dva-lab-$1-role" \
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
sleep 10
aws lambda create-function --function-name "dva-lab-$1" --query FunctionName \
  --runtime "$RUNTIME" --architectures arm64 --handler "$file.handler" \
  --role "arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-$1-role" \
  --zip-file "fileb://dist/$file.zip" --timeout 30 --memory-size 256 \
  --environment "Variables={$2}"
aws lambda wait function-active-v2 --function-name "dva-lab-$1"
```

Save this as `call.sh`:

```bash
#!/bin/bash
aws lambda invoke --function-name "dva-lab-$1" --payload "$2" \
  --cli-binary-format raw-in-base64-out reply.json > /dev/null && cat reply.json && echo
```

```bash
cat > lambda-trust.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": { "Service": "lambda.amazonaws.com" },
      "Action": "sts:AssumeRole"
    }
  ]
}
EOF
```

Package the code:

```bash
chmod +x build.sh create-function.sh call.sh
./build.sh
```

Create the function, with the three things to test:

```bash
./create-function.sh probe "TABLE=dva-lab-orders,SECRET_ID=dva-lab/vpc-demo,PUBLIC_HOST=checkip.amazonaws.com:443"
```

Call it:

```bash
./call.sh probe '{}'
```

```text
{"dynamodb": "AccessDeniedException", "secret": "AccessDeniedException", "internet": "ok"}
```

`AccessDeniedException` is good news about the **network**: the request arrived, and the service said no. Now add the permissions:

```bash
cat > probe-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "dynamodb:GetItem",
      "Resource": "arn:aws:dynamodb:${AWS_REGION}:${ACCOUNT_ID}:table/dva-lab-orders"
    },
    {
      "Effect": "Allow",
      "Action": "secretsmanager:GetSecretValue",
      "Resource": "${SECRET_ARN}"
    }
  ]
}
EOF
```

Attach them to the role, and give IAM a few seconds to apply them:

```bash
aws iam put-role-policy --role-name dva-lab-probe-role \
  --policy-name read --policy-document file://probe-policy.json
sleep 15
```

Call the function again:

```bash
./call.sh probe '{}'
```

All three say `ok`. By default, a function runs in a network that AWS manages. It reaches the internet and all public AWS endpoints. What it **can't** reach is a private resource in your VPC, such as a database.

- [ ] First two refusals, then three times `ok`

## Level 2: Build a private network

**Goal:** two private subnets that lead nowhere.

### Step 2.1: The VPC and its subnets

Create the VPC:

```bash
VPC_ID=$(aws ec2 create-vpc --cidr-block 10.42.0.0/16 --query Vpc.VpcId --output text \
  --tag-specifications 'ResourceType=vpc,Tags=[{Key=Name,Value=dva-lab-vpc}]')
```

Turn on its two DNS settings:

```bash
aws ec2 modify-vpc-attribute --vpc-id "$VPC_ID" --enable-dns-support '{"Value": true}'
aws ec2 modify-vpc-attribute --vpc-id "$VPC_ID" --enable-dns-hostnames '{"Value": true}'
```

Create a subnet in the first zone:

```bash
SUBNET_A=$(aws ec2 create-subnet --vpc-id "$VPC_ID" --cidr-block 10.42.1.0/24 \
  --availability-zone "${AWS_REGION}a" --query Subnet.SubnetId --output text)
```

Create one in the second zone:

```bash
SUBNET_B=$(aws ec2 create-subnet --vpc-id "$VPC_ID" --cidr-block 10.42.2.0/24 \
  --availability-zone "${AWS_REGION}b" --query Subnet.SubnetId --output text)
```

Keep the three IDs in `lab.env`:

```bash
cat >> lab.env <<EOF
export VPC_ID=$VPC_ID
export SUBNET_A=$SUBNET_A
export SUBNET_B=$SUBNET_B
EOF
```

- `10.42.0.0/16` is a range of private addresses. Each subnet gets a part of it, in **one** Availability Zone. Two zones, so that one can fail.
- The two DNS settings are needed later, for the private name of an endpoint.

### Step 2.2: The route table

Create the route table, and keep its ID in `lab.env`:

```bash
PRIVATE_ROUTES=$(aws ec2 create-route-table --vpc-id "$VPC_ID" \
  --query RouteTable.RouteTableId --output text)
echo "export PRIVATE_ROUTES=$PRIVATE_ROUTES" >> lab.env
source lab.env
```

Use it for both subnets:

```bash
for subnet in "$SUBNET_A" "$SUBNET_B"; do
  aws ec2 associate-route-table --route-table-id "$PRIVATE_ROUTES" \
    --subnet-id "$subnet" --query AssociationState.State
done
```

Look at its routes:

```bash
aws ec2 describe-route-tables --route-table-ids "$PRIVATE_ROUTES" --output text \
  --query "RouteTables[].Routes[].[DestinationCidrBlock, GatewayId]"
```

One line: `10.42.0.0/16  local`. Packets can travel **inside** the VPC, and nowhere else. That is what makes these subnets private. The name doesn't matter.

### Step 2.3: Two security groups

Create one for the function:

```bash
FUNCTION_SG=$(aws ec2 create-security-group --group-name dva-lab-function \
  --description "DVA lab function" --vpc-id "$VPC_ID" --query GroupId --output text)
```

Create one for the endpoint:

```bash
ENDPOINT_SG=$(aws ec2 create-security-group --group-name dva-lab-endpoint \
  --description "DVA lab endpoint" --vpc-id "$VPC_ID" --query GroupId --output text)
```

Keep both IDs in `lab.env`:

```bash
cat >> lab.env <<EOF
export FUNCTION_SG=$FUNCTION_SG
export ENDPOINT_SG=$ENDPOINT_SG
EOF
source lab.env
```

A new security group lets everything **out** and nothing **in**. That's enough for a function, because nobody connects to it from the network. The second group is for Level 5.

- [ ] The route table has only the local route

## Level 3: Attach the function, and hear nothing

**Goal:** see what a function loses when it joins a VPC.

### Step 3.1: Try without the permission

```bash
aws lambda update-function-configuration --function-name dva-lab-probe \
  --vpc-config "SubnetIds=$SUBNET_A,$SUBNET_B,SecurityGroupIds=$FUNCTION_SG" \
  --query VpcConfig.VpcId
```

Lambda refuses: the role may not call `CreateNetworkInterface`. To join a VPC, Lambda places **network interfaces** in your subnets, and it uses the function's role for that. AWS has a managed policy with these permissions:

```bash
aws iam attach-role-policy --role-name dva-lab-probe-role \
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaVPCAccessExecutionRole
sleep 15
```

Put the function in your two subnets:

```bash
aws lambda update-function-configuration --function-name dva-lab-probe \
  --vpc-config "SubnetIds=$SUBNET_A,$SUBNET_B,SecurityGroupIds=$FUNCTION_SG" \
  --query VpcConfig.VpcId
```

Wait for the update to finish:

```bash
aws lambda wait function-updated-v2 --function-name dva-lab-probe
```

The last command can take a minute or two, while the interfaces are created.

### Step 3.2: Call it

```bash
./call.sh probe '{}'
```

```text
{"dynamodb": "no answer", "secret": "no answer", "internet": "no answer"}
```

The same code, the same role, and nothing works. All of the function's traffic now follows **your** route table, and that has no way out. Notice the kind of failure: no error message from a service, only silence.

> **For the exam:** the usual wrong answer is "move the function to a public subnet". It doesn't help, because Lambda never gives the function a **public IP address**, and an internet gateway needs one.

- [ ] You saw the permission error, and then the silence
- [ ] You can say why the role isn't the problem now

## Level 4: A gateway endpoint for DynamoDB

**Goal:** the first door, at no additional charge.

Create the endpoint, and keep its ID in `lab.env`:

```bash
DYNAMODB_ENDPOINT=$(aws ec2 create-vpc-endpoint --vpc-id "$VPC_ID" \
  --vpc-endpoint-type Gateway --service-name "com.amazonaws.${AWS_REGION}.dynamodb" \
  --route-table-ids "$PRIVATE_ROUTES" --query VpcEndpoint.VpcEndpointId --output text)
echo "export DYNAMODB_ENDPOINT=$DYNAMODB_ENDPOINT" >> lab.env
source lab.env
```

Look at the routes again:

```bash
aws ec2 describe-route-tables --route-table-ids "$PRIVATE_ROUTES" --output text \
  --query "RouteTables[].Routes[].[DestinationCidrBlock, DestinationPrefixListId, GatewayId]"
```

Call the function:

```bash
./call.sh probe '{}'
```

`dynamodb` says `ok`. A new line in the route table did it: the **prefix list** `pl-…` stands for DynamoDB's public addresses in this Region, and the route leads them to the endpoint.

| | Gateway endpoint | Interface endpoint |
| --- | --- | --- |
| For | S3 and DynamoDB only | Most AWS services |
| Works through | A route | A network interface with a private address |
| Security group | None | Yes |
| Additional charge | None | For each hour and gigabyte |
| Usable from your office network | No | Yes |

- [ ] DynamoDB answers, and you didn't touch the function

## Level 5: An interface endpoint for Secrets Manager

**Goal:** the second door, and the mistake that nearly everybody makes.

**From here on, the lab costs money for each hour.** One subnet is enough here. Real systems use one in each Availability Zone.

### Step 5.1: Create it

Create the endpoint, and keep its ID in `lab.env`:

```bash
SECRETS_ENDPOINT=$(aws ec2 create-vpc-endpoint --vpc-id "$VPC_ID" \
  --vpc-endpoint-type Interface \
  --service-name "com.amazonaws.${AWS_REGION}.secretsmanager" \
  --subnet-ids "$SUBNET_A" --security-group-ids "$ENDPOINT_SG" \
  --private-dns-enabled --query VpcEndpoint.VpcEndpointId --output text)
echo "export SECRETS_ENDPOINT=$SECRETS_ENDPOINT" >> lab.env
source lab.env
```

Wait two minutes, then look at its state:

```bash
sleep 120
aws ec2 describe-vpc-endpoints --vpc-endpoint-ids "$SECRETS_ENDPOINT" \
  --query "VpcEndpoints[].State" --output text
```

Call the function:

```bash
./call.sh probe '{}'
```

If the state is still `pending`, wait and look again. When it is `available`, the secret still gives `no answer`.

### Step 5.2: Find the reason

Work along the path, one question at a time:

```flow
Does the name lead to the endpoint? **Private DNS** is on
Is there a route? The endpoint is **inside** the VPC, so `local` is enough
May the function send? Its group lets everything **out**
May the endpoint receive? Its group lets nothing **in**: here it is
```

Let the function's security group in:

```bash
aws ec2 authorize-security-group-ingress --group-id "$ENDPOINT_SG" \
  --protocol tcp --port 443 --source-group "$FUNCTION_SG" --query Return
sleep 5
```

Call the function again:

```bash
./call.sh probe '{}'
```

`secret` says `ok`. The rule names the function's **security group** and not an address range. So it stays right when addresses change, and nobody else in the VPC gets in.

You didn't add a rule for the reply. Security groups are **stateful**: what was allowed in may answer. A network ACL is **stateless**, and there you'd need a rule in each direction.

> **For the exam:** "an interface endpoint with private DNS exists, IAM is correct, and requests time out" means that the endpoint's security group doesn't allow port **443** from the caller.

- [ ] Two doors are open, and the internet is still closed
- [ ] You can explain what private DNS saves you from changing

## Level 6: A policy on the door

**Goal:** limit what may pass through an endpoint.

An endpoint is a path and not a permission. But a path can have a guard. Let only one other table through:

```bash
cat > endpoint-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": "*",
      "Action": "dynamodb:GetItem",
      "Resource": "arn:aws:dynamodb:${AWS_REGION}:${ACCOUNT_ID}:table/another-table"
    }
  ]
}
EOF
```

Attach the policy to the endpoint:

```bash
aws ec2 modify-vpc-endpoint --vpc-endpoint-id "$DYNAMODB_ENDPOINT" \
  --policy-document file://endpoint-policy.json --query Return
sleep 5
```

Call the function:

```bash
./call.sh probe '{}'
```

Now it says `AccessDeniedException`, and it says so at once. The network works, and a policy refuses. **Both** the role's policy and the endpoint's policy must allow a request. Correct the table, and try again:

```bash
perl -pi -e 's|table/another-table|table/dva-lab-orders|' endpoint-policy.json
```

Give the endpoint the corrected policy:

```bash
aws ec2 modify-vpc-endpoint --vpc-endpoint-id "$DYNAMODB_ENDPOINT" \
  --policy-document file://endpoint-policy.json --query Return
sleep 5
```

Call the function:

```bash
./call.sh probe '{}'
```

A new policy can take some minutes to work everywhere. If the answer doesn't change, wait and call again.

This is useful against data leaving your company: a function in this VPC can't copy anything into a table of somebody else's account.

| What you see | Where to look |
| --- | --- |
| Silence, then a timeout | Route table, endpoint, security group, network ACL |
| `AccessDeniedException` at once | Role, endpoint policy, resource policy, KMS key policy |

- [ ] You saw both kinds of failure on the same call

## Level 7: A secret for one door only

**Goal:** make stolen credentials useless outside your network.

The condition `aws:SourceVpce` holds the ID of the endpoint that a request came through. Put it in the secret's own policy:

```bash
cat > secret-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Deny",
      "Principal": "*",
      "Action": "secretsmanager:GetSecretValue",
      "Resource": "*",
      "Condition": { "StringNotEquals": { "aws:SourceVpce": "${SECRETS_ENDPOINT}" } }
    }
  ]
}
EOF
```

Attach it to the secret:

```bash
aws secretsmanager put-resource-policy --secret-id dva-lab/vpc-demo \
  --resource-policy file://secret-policy.json --query Name
sleep 5
```

Ask for the secret from your own terminal:

```bash
aws secretsmanager get-secret-value --secret-id dva-lab/vpc-demo --query Name
```

Call the function:

```bash
./call.sh probe '{}'
```

Your own terminal gets `AccessDeniedException`, even as an administrator, because it comes over the internet. The function still says `ok`.

Be careful with a `Deny` like this. It denies only `GetSecretValue`, so you can still change the policy and delete the secret. With `"Action": "secretsmanager:*"`, you would lock yourself out. The same condition in a **bucket policy** makes an S3 bucket readable only from your VPC.

- [ ] The terminal is refused, and the function isn't

## Level 8: A NAT gateway for the internet

**Goal:** reach something that no endpoint leads to, and see what it takes.

A payment provider on the internet has no VPC endpoint in your account. For that you need a **NAT gateway**: it stands in a public subnet, has a public address, and opens connections for private resources. Nobody outside can use it to come in. (For IPv6, an **egress-only internet gateway** does this job.)

```flow
The function, in a **private** subnet
Route `0.0.0.0/0` to the **NAT gateway**, in a **public** subnet
Route `0.0.0.0/0` to the **internet gateway**
The internet
```

**This is the most expensive part of the lab.** If you prefer, read it and continue with Level 9.

Create an internet gateway, and save its ID. This prints nothing:

```bash
INTERNET=$(aws ec2 create-internet-gateway \
  --query InternetGateway.InternetGatewayId --output text)
```

Attach it to the VPC:

```bash
aws ec2 attach-internet-gateway --internet-gateway-id "$INTERNET" --vpc-id "$VPC_ID"
```

Create a public subnet:

```bash
PUBLIC_SUBNET=$(aws ec2 create-subnet --vpc-id "$VPC_ID" --cidr-block 10.42.100.0/24 \
  --availability-zone "${AWS_REGION}a" --query Subnet.SubnetId --output text)
```

Create a route table for it, and save its ID. This prints nothing:

```bash
PUBLIC_ROUTES=$(aws ec2 create-route-table --vpc-id "$VPC_ID" \
  --query RouteTable.RouteTableId --output text)
```

Add a route that leads to the internet gateway:

```bash
aws ec2 create-route --route-table-id "$PUBLIC_ROUTES" \
  --destination-cidr-block 0.0.0.0/0 --gateway-id "$INTERNET" --query Return
```

Connect the route table to the public subnet:

```bash
aws ec2 associate-route-table --route-table-id "$PUBLIC_ROUTES" \
  --subnet-id "$PUBLIC_SUBNET" --query AssociationState.State
```

**From here it costs money.** Create the NAT gateway, send the private subnets' traffic to it, and call the function, all in one go:

```bash
ADDRESS=$(aws ec2 allocate-address --domain vpc --query AllocationId --output text)
NAT=$(aws ec2 create-nat-gateway --subnet-id "$PUBLIC_SUBNET" --allocation-id "$ADDRESS" \
  --query NatGateway.NatGatewayId --output text)
cat >> lab.env <<EOF
export INTERNET=$INTERNET
export PUBLIC_SUBNET=$PUBLIC_SUBNET
export PUBLIC_ROUTES=$PUBLIC_ROUTES
export ADDRESS=$ADDRESS
export NAT=$NAT
EOF
source lab.env
aws ec2 wait nat-gateway-available --nat-gateway-ids "$NAT"
aws ec2 create-route --route-table-id "$PRIVATE_ROUTES" \
  --destination-cidr-block 0.0.0.0/0 --nat-gateway-id "$NAT" --query Return
./call.sh probe '{}'
```

All three say `ok`. Look at the difference between the two route tables: `0.0.0.0/0` leads to the **internet gateway** in the public one, and to the **NAT gateway** in the private one.

With the NAT gateway, the function could reach DynamoDB and Secrets Manager without endpoints too. The endpoints are still worth it:

- The traffic stays off the public path, and a policy can demand that.
- Data to DynamoDB and S3 through a gateway endpoint isn't charged by the NAT gateway. For large amounts, that is the biggest saving in this whole lab.

Delete the NAT gateway **now**, not later:

```bash
aws ec2 delete-route --route-table-id "$PRIVATE_ROUTES" --destination-cidr-block 0.0.0.0/0
aws ec2 delete-nat-gateway --nat-gateway-id "$NAT" --query NatGatewayId
aws ec2 wait nat-gateway-deleted --nat-gateway-ids "$NAT"
aws ec2 release-address --allocation-id "$ADDRESS"
```

- [ ] The internet answered through the NAT gateway
- [ ] The NAT gateway is deleted and its address released

> **For the exam:** AWS services: endpoint. Any other address on the internet: NAT gateway. Neither, and no private resource needed: leave the function out of the VPC.

## Level 9: Rebuild it with AWS SAM

**Goal:** describe the private network and its doors in one file.

Save this as `template.yaml`:

```yaml
AWSTemplateFormatVersion: "2010-09-09"
Transform: AWS::Serverless-2016-10-31
Description: DVA lab - a function in a private network

Parameters:
  Runtime:
    Type: String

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
      GenerateSecretString: {}

  Probe:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri: dist/probe.zip
      Handler: probe.handler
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

Load the settings, and check the template for mistakes:

```bash
source lab.env
sam validate --lint --region "$AWS_REGION"
```

Deploy the stack:

```bash
sam deploy --stack-name dva-lab-vpc --region "$AWS_REGION" --resolve-s3 \
  --capabilities CAPABILITY_IAM --no-confirm-changeset \
  --parameter-overrides "Runtime=$RUNTIME"
```

- You don't write `AWSLambdaVPCAccessExecutionRole`. SAM adds it when a function has a `VpcConfig`.
- The template has no NAT gateway, so the function reports `no answer` for the internet. That's the intention.
- This stack has an interface endpoint too, and it **costs money for each hour**. Delete the stack when you have seen it.

- [ ] The template passes validation, and the stack is created

## When something goes wrong

| What you see | Likely cause | What to do |
| --- | --- | --- |
| `Task timed out` after the function joined a VPC | There is no route to what it calls | Endpoint for AWS services, NAT gateway for the internet |
| The role may not call `CreateNetworkInterface` | The VPC permissions are missing | Attach `AWSLambdaVPCAccessExecutionRole` |
| The gateway endpoint exists, and DynamoDB still times out | It is in another route table | Add the table of the **function's** subnets |
| The interface endpoint exists, and calls time out | Its security group doesn't allow port 443 | Allow it from the function's security group |
| Interface endpoint: the name still leads to a public address | Private DNS is off, or the VPC's DNS settings are | Turn on all three |
| `AccessDeniedException` through an endpoint | The endpoint policy, the role or a resource policy refuses | The message names the kind of policy |
| The function in a public subnet can't reach the internet | It has no public address | Private subnet and NAT gateway |
| A security group can't be deleted | Lambda's network interfaces still use it | Wait up to 20 minutes after deleting the function |
| The VPC can't be deleted | Something is still in it | Delete endpoints, subnets, groups and the internet gateway first |

## Clean up

Run this from the `~/dva-vpc-lab` folder. It deletes only what the lab created. If you skipped a level, ignore the "not found" messages for it.

### Step 1: Everything that costs money by the hour

```bash
source lab.env
sam delete --stack-name dva-lab-vpc --region "$AWS_REGION" --no-prompts
aws ec2 delete-vpc-endpoints --query Unsuccessful \
  --vpc-endpoint-ids "$DYNAMODB_ENDPOINT" "$SECRETS_ENDPOINT"
aws ec2 describe-nat-gateways --filter "Name=vpc-id,Values=$VPC_ID" \
  --query "NatGateways[].State" --output text
```

The last command should show nothing, or `deleted`. If it shows `available`, go back to the end of Level 8.

### Step 2: The function, its role, the table and the secret

```bash
aws lambda delete-function --function-name dva-lab-probe
aws logs delete-log-group --log-group-name /aws/lambda/dva-lab-probe
aws iam delete-role-policy --role-name dva-lab-probe-role --policy-name read
for policy in AWSLambdaBasicExecutionRole AWSLambdaVPCAccessExecutionRole; do
  aws iam detach-role-policy --role-name dva-lab-probe-role \
    --policy-arn "arn:aws:iam::aws:policy/service-role/$policy"
done
aws dynamodb delete-table --table-name dva-lab-orders --query TableDescription.TableName
aws secretsmanager delete-secret --secret-id dva-lab/vpc-demo \
  --force-delete-without-recovery --query Name
```

The role still exists. Lambda may need it for some minutes, to remove its network interfaces.

### Step 3: The network

Lambda can need about 20 minutes to remove its interfaces after the function is gone. Look now and then, until this shows nothing:

```bash
aws ec2 describe-network-interfaces --filters "Name=vpc-id,Values=$VPC_ID" \
  --query "NetworkInterfaces[].Description" --output text
```

Then delete the rest, from the inside to the outside:

```bash
aws iam delete-role --role-name dva-lab-probe-role
aws ec2 delete-security-group --group-id "$ENDPOINT_SG" --query Return
aws ec2 delete-security-group --group-id "$FUNCTION_SG" --query Return
for subnet in "$SUBNET_A" "$SUBNET_B" "$PUBLIC_SUBNET"; do
  aws ec2 delete-subnet --subnet-id "$subnet"
done
aws ec2 delete-route-table --route-table-id "$PRIVATE_ROUTES"
aws ec2 delete-route-table --route-table-id "$PUBLIC_ROUTES"
aws ec2 detach-internet-gateway --internet-gateway-id "$INTERNET" --vpc-id "$VPC_ID"
aws ec2 delete-internet-gateway --internet-gateway-id "$INTERNET"
aws ec2 delete-vpc --vpc-id "$VPC_ID"
```

The endpoint's group goes first, because its rule names the other one.

### Step 4: Check that nothing is left

```bash
aws ec2 describe-vpcs --filters "Name=tag:Name,Values=dva-lab-vpc" --query "Vpcs[].VpcId"
aws ec2 describe-addresses --query "Addresses[?AssociationId==null].PublicIp"
aws lambda list-functions \
  --query "Functions[?starts_with(FunctionName, 'dva-lab')].FunctionName"
aws iam list-roles --query "Roles[?starts_with(RoleName, 'dva-lab')].RoleName"
rm -f lab.env reply.json
```

All four should come back empty, unless you still have resources from another lab. The second one lists public addresses that you pay for and don't use. If it shows one that isn't from this lab, find out what it's for before you release it. SAM keeps its own bucket for deployments, called `aws-sam-cli-managed-default…`. Leave it if you use SAM elsewhere.

- [ ] No lab VPC, address, function or role is left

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
