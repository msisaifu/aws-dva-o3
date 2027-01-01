# Week 3 project: a container service that heals itself

**Domains:** Testing and Deployment, Security, Troubleshooting and Optimization

A small shop takes orders with a Node.js server in a container. On a laptop, `docker run` is enough. On AWS, the same container has to survive lost computers, careless colleagues and bad releases, at 3 am, without you. You start with the simplest thing that runs on **AWS Fargate**, and repair it six times.

```flow
`push.sh`: builds an image and gives it a tag that never changes
**Amazon ECR**: stores the images
**Amazon ECS** service: always keeps two healthy tasks on **Fargate**
Execution role: image, logs, secret | Task role: what your code may do
**DynamoDB**: counts the orders
```

> **How to use a project:** every stage has the same four parts. **Build it simply**, **Watch it break**, **Fix it**, **Prove it**. Before you read the fix, say aloud what you would do.

## Objectives

- [ ] Know exactly which code runs, with image tags that can't change
- [ ] Let a service replace lost tasks
- [ ] Give code its permissions with a task role, never with keys
- [ ] Pass a secret without writing it into the task definition
- [ ] Let ECS take back a bad release
- [ ] Write a health check that finds a broken app

## Stage 0: Get ready

### What you need

- An AWS account that you use for learning, never one that runs real systems
- An IAM identity that can manage Amazon ECS, ECR, EC2 security groups, DynamoDB, Systems Manager, IAM and CloudWatch Logs. Don't use the root user.
- A **default VPC** in your Region. New accounts have one.
- **Docker** running on your computer, AWS CLI version 2, `curl`, and a terminal running bash or zsh. On Windows, use WSL.

> **Cost:** unlike Lambda, Fargate costs money **while it runs**, used or not. Two of our tasks cost about US$0.04 an hour, with their public addresses. Plan two hours, and do the clean-up on the same day. Forgotten tasks would cost some US$30 a month.

### Step 0.1: Make a folder

```bash
mkdir -p ~/dva-orders && cd ~/dva-orders
```

Save this as `lab.env`:

```bash
export AWS_REGION=ap-southeast-1
export AWS_PAGER=""
export ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
export REGISTRY="${ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com"
case "$(uname -m)" in
  arm64 | aarch64) export CPU=ARM64 PLATFORM=linux/arm64 ;;
  *) export CPU=X86_64 PLATFORM=linux/amd64 ;;
esac
```

Load it. Do this again in every new terminal:

```bash
source lab.env
```

### Step 0.2: The app

Save this as `app.mjs`:

```javascript
import { createServer } from "node:http";
import { DynamoDBClient, UpdateItemCommand } from "@aws-sdk/client-dynamodb";

const { BANK_KEY, PORT = 8080, TABLE, VERSION } = process.env;
const db = new DynamoDBClient({});

const takeOrder = async () => {
  const { Attributes } = await db.send(new UpdateItemCommand({
    TableName: TABLE,
    Key: { shop: { S: "main" } },
    UpdateExpression: "ADD orders :one",
    ExpressionAttributeValues: { ":one": { N: "1" } },
    ReturnValues: "UPDATED_NEW",
  }));
  return Number(Attributes.orders.N);
};

const routes = {
  "GET /": async () => ({ version: VERSION, bankKey: BANK_KEY ? "set" : "missing" }),
  "GET /health": async () => ({ status: "ok" }),
  "POST /orders": async () => ({ order: await takeOrder() }),
};

const server = createServer(async (request, response) => {
  const route = `${request.method} ${request.url}`;
  let [status, body] = [404, { problem: "not found" }];
  try {
    if (routes[route]) [status, body] = [200, await routes[route]()];
  } catch (error) {
    console.log(`${route}: ${error.message}`);
    [status, body] = [500, { problem: "sorry, something is broken" }];
  }
  response.writeHead(status, { "content-type": "application/json" }).end(JSON.stringify(body));
});

process.on("SIGTERM", () => server.close());
server.listen(PORT, () => console.log(`version ${VERSION} started`));
```

Save this as `package.json`:

```json
{
  "name": "dva-orders",
  "private": true,
  "type": "module",
  "dependencies": { "@aws-sdk/client-dynamodb": "^3.900.0" }
}
```

Save this as `Dockerfile`:

```dockerfile
FROM public.ecr.aws/docker/library/node:24-slim
WORKDIR /app
COPY package.json .
RUN npm install --omit=dev --no-audit --no-fund
COPY app.mjs .
USER node
ARG VERSION=dev
ENV VERSION=$VERSION
EXPOSE 8080
CMD ["node", "app.mjs"]
```

### Step 0.3: The surroundings

Create a table for the orders, and a log group:

```bash
aws dynamodb create-table --table-name dva-lab-orders \
  --attribute-definitions AttributeName=shop,AttributeType=S \
  --key-schema AttributeName=shop,KeyType=HASH \
  --billing-mode PAY_PER_REQUEST --query TableDescription.TableName
aws logs create-log-group --log-group-name /ecs/dva-lab-orders
aws logs put-retention-policy --log-group-name /ecs/dva-lab-orders --retention-in-days 1
```

Find your default VPC and its subnets. This prints nothing:

```bash
VPC_ID=$(aws ec2 describe-vpcs --filters Name=is-default,Values=true \
  --query "Vpcs[0].VpcId" --output text)
SUBNETS=$(aws ec2 describe-subnets --filters "Name=vpc-id,Values=$VPC_ID" \
  --query "Subnets[].SubnetId" --output text | tr -s '[:space:]' ',' | sed 's/,$//')
```

Create a security group that lets only your own internet address in:

```bash
GROUP_ID=$(aws ec2 create-security-group --group-name dva-lab-orders \
  --description "DVA lab" --vpc-id "$VPC_ID" --query GroupId --output text)
aws ec2 authorize-security-group-ingress --group-id "$GROUP_ID" --protocol tcp --port 8080 \
  --cidr "$(curl -s https://checkip.amazonaws.com)/32" --query Return
```

Keep the values:

```bash
echo "export GROUP_ID=$GROUP_ID" >> lab.env
echo "export NETWORK='awsvpcConfiguration={subnets=[$SUBNETS],securityGroups=[$GROUP_ID],assignPublicIp=ENABLED}'" >> lab.env
source lab.env
```

Create the two roles. The **execution role** is for ECS itself. The **task role** is for your code, and may do nothing yet:

```bash
cat > trust.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": { "Service": "ecs-tasks.amazonaws.com" },
      "Action": "sts:AssumeRole"
    }
  ]
}
EOF
for name in execution task; do
  aws iam create-role --role-name "dva-lab-orders-$name-role" \
    --assume-role-policy-document file://trust.json --query Role.RoleName
done
aws iam attach-role-policy --role-name dva-lab-orders-execution-role \
  --policy-arn arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy
```

Create the cluster:

```bash
aws ecs create-cluster --cluster-name dva-lab --query cluster.status
```

## Stage 1: Which version is this?

**Goal:** be sure which code runs.

### Build it simply

Create a repository for the images:

```bash
aws ecr create-repository --repository-name dva-lab-orders --query repository.repositoryName
```

Sign in to it:

```bash
aws ecr get-login-password | docker login --username AWS --password-stdin "$REGISTRY"
```

Save this as `push.sh`. The first value is the tag, and the second is the version that the app reports:

```bash
#!/bin/bash
set -e
image="$REGISTRY/dva-lab-orders:$1"
docker build -q --platform "$PLATFORM" --provenance=false --build-arg "VERSION=${2:-$1}" -t "$image" . > /dev/null
docker push -q "$image"
```

Most examples on the internet use the tag `latest`, and so do you:

```bash
chmod +x push.sh
./push.sh latest 1
```

Save this as `register.sh`. It describes the task for ECS, with the tag that you name:

```bash
#!/bin/bash
cat > task.json <<EOF
{
  "family": "dva-lab-orders",
  "requiresCompatibilities": ["FARGATE"],
  "networkMode": "awsvpc",
  "runtimePlatform": { "cpuArchitecture": "${CPU}", "operatingSystemFamily": "LINUX" },
  "cpu": "256",
  "memory": "512",
  "executionRoleArn": "arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-orders-execution-role",
  "taskRoleArn": "arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-orders-task-role",
  "containerDefinitions": [
    {
      "name": "orders",
      "image": "${REGISTRY}/dva-lab-orders:$1",
      "essential": true,
      "portMappings": [{ "containerPort": 8080 }],
      "environment": [
        { "name": "AWS_REGION", "value": "${AWS_REGION}" },
        { "name": "TABLE", "value": "dva-lab-orders" }
      ],
      "secrets": [],
      "logConfiguration": {
        "logDriver": "awslogs",
        "options": {
          "awslogs-group": "/ecs/dva-lab-orders",
          "awslogs-region": "${AWS_REGION}",
          "awslogs-stream-prefix": "orders"
        }
      }
    }
  ]
}
EOF
aws ecs register-task-definition --cli-input-json file://task.json \
  --query "join(':', [taskDefinition.family, to_string(taskDefinition.revision)])" --output text
```

Register it:

```bash
chmod +x register.sh
./register.sh latest
```

Save this as `start.sh`. It starts one task, and waits until it runs:

```bash
#!/bin/bash
task=$(aws ecs run-task --cluster dva-lab --task-definition "$1" --launch-type FARGATE \
  --network-configuration "$NETWORK" --query "tasks[0].taskArn" --output text)
aws ecs wait tasks-running --cluster dva-lab --tasks "$task"
echo "started ${task##*/}"
```

Start the shop:

```bash
chmod +x start.sh
./start.sh dva-lab-orders:1
```

Save this as `call.sh`. It sends a request to **every** running task, and prints their answers:

```bash
#!/bin/bash
tasks=$(aws ecs list-tasks --cluster dva-lab --query "taskArns[]" --output text)
if [ -z "$tasks" ]; then echo "nobody answers"; exit; fi
for network in $(aws ecs describe-tasks --cluster dva-lab --tasks $tasks --output text \
  --query "tasks[?lastStatus=='RUNNING'].attachments[0].details[] | [?name=='networkInterfaceId'].value"); do
  address=$(aws ec2 describe-network-interfaces --network-interface-ids "$network" \
    --query "NetworkInterfaces[0].Association.PublicIp" --output text)
  curl -s -m 5 -w ' [%{http_code}]\n' -X "$1" "http://$address:8080$2"
done
```

Ask the shop for its version:

```bash
chmod +x call.sh
sleep 5
./call.sh GET /
```

### Watch it break

A colleague tries something out, and pushes it under the usual tag:

```bash
./push.sh latest 2-experiment
```

Later, you need a second task because there are many customers. You start **the same** task definition, and release nothing:

```bash
./start.sh dva-lab-orders:1
sleep 5
./call.sh GET /
```

Two tasks of the same revision run **different code**. Every second customer now tests the experiment. And version 1? Look for it in the repository:

```bash
aws ecr describe-images --repository-name dva-lab-orders \
  --query "imageDetails[].[imageTags[0], imageDigest]" --output text
```

It has lost its name (`None`). `latest` doesn't mean "the newest good version". It is only the word that was used last.

### Fix it: tags that can't change

Forbid that a tag is ever used twice:

```bash
aws ecr put-image-tag-mutability --repository-name dva-lab-orders \
  --image-tag-mutability IMMUTABLE --query imageTagMutability
```

From now on, each image gets its own tag. Teams often use the Git commit, and you simply count:

```bash
./push.sh 1
```

### Prove it

Try to push something else under the same tag:

```bash
./push.sh 1 2-experiment
```

ECR refuses. So revision, tag and code belong together for ever. Register version 1, and stop the two old tasks:

```bash
./register.sh 1
for task in $(aws ecs list-tasks --cluster dva-lab --query "taskArns[]" --output text); do
  aws ecs stop-task --cluster dva-lab --task "$task" --query task.desiredStatus
done
```

- [ ] You can say how you would return to version 1 before and after the fix

> **For the exam:** an image can also be named by its **digest** (`@sha256:…`), which never changes. An ECS **service** remembers the digest for each deployment, so its tasks are equal even with `latest`. Single tasks, as here, look up the tag each time.

## Stage 2: The task is gone

**Goal:** keep the shop open when a computer fails.

### Build it simply

One task runs, and one is enough for your customers:

```bash
./start.sh dva-lab-orders:2
sleep 5
./call.sh GET /
```

### Watch it break

Tasks end: the app crashes, or AWS has to service the computer underneath. Play such a loss:

```bash
aws ecs stop-task --cluster dva-lab --query task.desiredStatus \
  --task "$(aws ecs list-tasks --cluster dva-lab --query "taskArns[0]" --output text)"
```

Wait for half a minute, and call the shop:

```bash
sleep 30
./call.sh GET /
```

Nobody answers, and nobody will. `run-task` means "start this **once**". That is right for a nightly job and wrong for a shop.

### Fix it: a service with two tasks

A **service** has a wish: "two tasks should run". It compares that with reality all the time, and starts what is missing:

```bash
aws ecs create-service --cluster dva-lab --service-name orders \
  --task-definition dva-lab-orders:2 --desired-count 2 --launch-type FARGATE \
  --network-configuration "$NETWORK" --query service.status
aws ecs wait services-stable --cluster dva-lab --services orders
```

Why two? While a lost task is being replaced, the other one serves the customers. ECS also spreads them over several Availability Zones, because you gave it several subnets.

### Prove it

Call the shop:

```bash
./call.sh GET /
```

Stop one of the two tasks:

```bash
aws ecs stop-task --cluster dva-lab --query task.desiredStatus \
  --task "$(aws ecs list-tasks --cluster dva-lab --query "taskArns[0]" --output text)"
```

Call the shop at once:

```bash
./call.sh GET /
```

Wait a minute, and call it again:

```bash
sleep 60
./call.sh GET /
```

One task answers all the time, and soon there are two again.

> **Still a limit:** your `call.sh` has to find out the tasks' addresses. In production, an **Application Load Balancer** has one fixed address, and sends each customer to a healthy task.

- [ ] You can say when `run-task` is the right choice

> **For the exam:** **target tracking** changes the wish by itself, for example to keep the average CPU use at 50%. The service then starts and stops tasks accordingly.

## Stage 3: A key inside the image

**Goal:** give your code permissions that nobody can copy.

### Watch it break

Place an order:

```bash
./call.sh POST /orders
```

Look for the reason in the log:

```bash
sleep 5
aws logs tail /ecs/dva-lab-orders --since 5m --format short | grep "POST /orders" | tail -n 1
```

The code isn't allowed to write to the table. Somebody finds a quick answer on the internet: put an access key into the image. Try it, with an example key from the AWS documentation, and **without** pushing it:

```bash
mkdir -p bad
cp Dockerfile package.json app.mjs bad/
echo 'ENV AWS_ACCESS_KEY_ID=AKIAIOSFODNN7EXAMPLE' >> bad/Dockerfile
docker build -q --platform "$PLATFORM" -t dva-lab-bad bad
```

It would work. Now play somebody who only has the image:

```bash
docker history --no-trunc dva-lab-bad | grep -o "AWS_ACCESS_KEY_ID=[A-Z0-9]*" | head -n 1
```

One command, and the key is out. Everybody who can download the image has it, on every laptop and every build server. Deleting the line later doesn't help, because the old image still contains it. And the key doesn't expire.

### Fix it: the task role

Your task already has a role. It only lacks the permission:

```bash
cat > task-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "dynamodb:UpdateItem",
      "Resource": "arn:aws:dynamodb:${AWS_REGION}:${ACCOUNT_ID}:table/dva-lab-orders"
    }
  ]
}
EOF
aws iam put-role-policy --role-name dva-lab-orders-task-role --policy-name access \
  --policy-document file://task-policy.json
```

Remove the bad example:

```bash
rm -rf bad
docker rmi --force dva-lab-bad
```

### Prove it

Give IAM a few seconds, then place an order:

```bash
sleep 15
./call.sh POST /orders
```

Both tasks take an order, without a new image and even without a new start. The SDK fetches **temporary** credentials from ECS and renews them by itself. There is no key that somebody could lose.

- [ ] You can explain the difference between the task role and the execution role

> **For the exam:** "the app gets AccessDenied for DynamoDB" means the **task role**. "The task doesn't start, because the image or the secret can't be fetched" means the **execution role**.

## Stage 4: A secret for everybody

**Goal:** pass a secret that even a colleague with read access can't see.

### Build it simply

The shop needs the key of its bank. Environment variables are easy:

```bash
perl -pi -e 's/^( *)(\{ "name": "TABLE")/$1\{ "name": "BANK_KEY", "value": "key-2026" },\n$1$2/' register.sh
./register.sh 1
```

Update the service to the new revision:

```bash
aws ecs update-service --cluster dva-lab --service orders \
  --task-definition dva-lab-orders:3 --query service.status
aws ecs wait services-stable --cluster dva-lab --services orders
./call.sh GET /
```

The app says that its key is `set`.

### Watch it break

Play a colleague with read access to ECS:

```bash
aws ecs describe-task-definition --task-definition dva-lab-orders:3 --output text \
  --query "taskDefinition.containerDefinitions[0].environment[].[name, value]"
```

The key stands there in plain text. Revisions never change, so it stays there, even if the next one no longer has it.

### Fix it: `secrets` instead of `environment`

The old key has been seen, so the bank gives you a new one. Store it encrypted:

```bash
aws ssm put-parameter --name /dva-lab/bank-key --type SecureString --value key-2027 --query Version
```

Write only its **address** into the task definition:

```bash
perl -ni -e 'print unless /"BANK_KEY"/' register.sh
perl -pi -e 's|"secrets": \[\]|"secrets": [{ "name": "BANK_KEY", "valueFrom": "arn:aws:ssm:\${AWS_REGION}:\${ACCOUNT_ID}:parameter/dva-lab/bank-key" }]|' register.sh
./register.sh 1
```

ECS fetches the value **before** your app starts. So the **execution role** needs the permission:

```bash
cat > execution-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "ssm:GetParameters",
      "Resource": "arn:aws:ssm:${AWS_REGION}:${ACCOUNT_ID}:parameter/dva-lab/bank-key"
    }
  ]
}
EOF
aws iam put-role-policy --role-name dva-lab-orders-execution-role --policy-name read-key \
  --policy-document file://execution-policy.json
sleep 15
```

Update the service:

```bash
aws ecs update-service --cluster dva-lab --service orders \
  --task-definition dva-lab-orders:4 --query service.status
aws ecs wait services-stable --cluster dva-lab --services orders
```

### Prove it

Call the shop:

```bash
./call.sh GET /
```

Look at what your colleague sees now:

```bash
aws ecs describe-task-definition --task-definition dva-lab-orders:4 --output text \
  --query "taskDefinition.containerDefinitions[0].[environment[].name, secrets[].valueFrom]"
```

The app still gets an ordinary environment variable, and its code didn't change. Your colleague sees only where the secret is kept.

- [ ] You can say why the bank had to give you a new key

> **For the exam:** the value is read **when a task starts**. After a change, run `aws ecs update-service --force-new-deployment`. `valueFrom` also takes the ARN of a secret in **Secrets Manager**. Then the role needs `secretsmanager:GetSecretValue`.

## Stage 5: A release that never ends

**Goal:** let ECS take back a release that can't start.

### Watch it break

Version 2 is ready:

```bash
./push.sh 2
```

It is late, and somebody types `22` instead of `2`:

```bash
./register.sh 22
aws ecs update-service --cluster dva-lab --service orders \
  --task-definition dva-lab-orders:5 --query service.status
```

Wait three minutes, and look at the two deployments:

```bash
sleep 180
aws ecs describe-services --cluster dva-lab --services orders --output text \
  --query "services[0].deployments[].[status, rolloutState, runningCount, failedTasks]"
```

Ask why the new tasks fail:

```bash
aws ecs describe-tasks --cluster dva-lab \
  --query "tasks[?ends_with(taskDefinitionArn, ':5')].stoppedReason | [0]" \
  --tasks $(aws ecs list-tasks --cluster dva-lab --service-name orders \
  --desired-status STOPPED --query "taskArns[]" --output text)
```

There is no image with the tag 22, so each new task ends with `CannotPullContainerError`. The good news: the old tasks still serve your customers, because ECS stops them only when new ones run. The bad news: the release stays `IN_PROGRESS`, and ECS tries again and again. Nobody gets a message, and the team believes that version 2 is live.

### Fix it: the deployment circuit breaker

Go back by hand, one last time:

```bash
aws ecs update-service --cluster dva-lab --service orders \
  --task-definition dva-lab-orders:4 --query service.status
aws ecs wait services-stable --cluster dva-lab --services orders
```

Turn on the **circuit breaker**. After a few failed tasks, it gives up and returns to the last good revision:

```bash
aws ecs update-service --cluster dva-lab --service orders --query service.status \
  --deployment-configuration "deploymentCircuitBreaker={enable=true,rollback=true},minimumHealthyPercent=100,maximumPercent=200"
```

### Prove it

Make the same mistake again:

```bash
aws ecs update-service --cluster dva-lab --service orders \
  --task-definition dva-lab-orders:5 --query service.status
```

Wait until the service is calm. On AWS, this takes some minutes:

```bash
sleep 20
aws ecs wait services-stable --cluster dva-lab --services orders
```

Look at which revision runs now:

```bash
aws ecs describe-services --cluster dva-lab --services orders --output text \
  --query "services[0].deployments[].[status, rolloutState, taskDefinition]"
```

ECS went back to revision 4 by itself. Now release the real version 2:

```bash
./register.sh 2
aws ecs update-service --cluster dva-lab --service orders \
  --task-definition dva-lab-orders:6 --query service.status
aws ecs wait services-stable --cluster dva-lab --services orders
./call.sh GET /
```

- [ ] You can say why no customer noticed the bad release

> **For the exam:** with a minimum of 100% and a maximum of 200%, ECS starts new tasks before it stops old ones. To be told about a failed deployment, send the event `SERVICE_DEPLOYMENT_FAILED` from **EventBridge** to an SNS topic.

## Stage 6: It runs, but it doesn't work

**Goal:** tell ECS what "healthy" means for your app.

### Watch it break

In version 3, somebody gives the variable `TABLE` a better name, and forgets that the task definition uses the old one:

```bash
perl -pi -e 's/\bTABLE\b/TABLE_NAME/g' app.mjs
./push.sh 3
./register.sh 3
```

Release it:

```bash
aws ecs update-service --cluster dva-lab --service orders \
  --task-definition dva-lab-orders:7 --query service.status
aws ecs wait services-stable --cluster dva-lab --services orders
```

ECS is content. Place an order:

```bash
./call.sh POST /orders
```

**Every** order fails, and the circuit breaker did nothing. The image was found and the program runs. ECS can't know more, because you haven't told it how to recognise a working shop.

Go back:

```bash
aws ecs update-service --cluster dva-lab --service orders \
  --task-definition dva-lab-orders:6 --query service.status
aws ecs wait services-stable --cluster dva-lab --services orders
```

### Fix it: an honest health check

First, the app has to be honest. `/health` always says `ok`, whatever happens. Let it check what the app can't work without:

```bash
perl -pi -e 's/^  "GET \/health": .*/  "GET \/health": async () => {\n    if (!TABLE_NAME || !BANK_KEY) throw new Error("a setting is missing");\n    return { status: "ok" };\n  },/' app.mjs
./push.sh 4
```

Then tell ECS to ask. The image has no `curl`, but it has Node.js:

```bash
perl -pi -e 's|^( *)"essential": true,|$1"essential": true,\n$1"healthCheck": {\n$1  "command": ["CMD", "node", "-e", "fetch(\x27http://localhost:8080/health\x27).then((r) => process.exit(r.ok ? 0 : 1), () => process.exit(1))"],\n$1  "interval": 10,\n$1  "timeout": 5,\n$1  "retries": 3,\n$1  "startPeriod": 15\n$1},|' register.sh
./register.sh 4
```

Every 10 seconds, ECS runs the command **inside** the container. After 3 failures, the task is unhealthy and gets replaced. `startPeriod` gives a slow app time to start.

### Prove it

Version 4 still has the wrong name. Release it:

```bash
aws ecs update-service --cluster dva-lab --service orders \
  --task-definition dva-lab-orders:8 --query service.status
```

Place orders while ECS is trying:

```bash
sleep 20
./call.sh POST /orders
```

Wait until the service is calm:

```bash
aws ecs wait services-stable --cluster dva-lab --services orders
aws ecs describe-services --cluster dva-lab --services orders --output text \
  --query "services[0].deployments[].[status, rolloutState, taskDefinition]"
```

The new tasks never became healthy, so ECS returned to revision 6, and the old tasks took orders all the time. (A new task may also answer your `call.sh` with 500 for a short time. A load balancer would send no customer there.)

Correct the name and release version 5:

```bash
perl -pi -e 's/\bTABLE_NAME\b/TABLE/g' app.mjs
./push.sh 5
./register.sh 5
aws ecs update-service --cluster dva-lab --service orders \
  --task-definition dva-lab-orders:9 --query service.status
aws ecs wait services-stable --cluster dva-lab --services orders
```

Call the shop, and place an order:

```bash
./call.sh GET /
./call.sh POST /orders
```

- [ ] You can say why `/health` shouldn't ask the **database** whether it is well

> **For the exam:** if the health check depends on a shared database, one short problem there makes **all** tasks unhealthy, and ECS stops every one of them. Check only what a new task could repair.

## What you built

| It broke because | You added | Remember |
| --- | --- | --- |
| `latest` changed its meaning | Immutable tags | One tag, one image, for ever |
| A single task ended | A service with two tasks | Describe the wish, not the step |
| The code had no permission | A task role | Keys don't belong in images |
| The task definition showed a secret | `secrets` and the execution role | Store the address, not the value |
| A release couldn't start | The deployment circuit breaker | A bad release should undo itself |
| A broken app looked healthy | A health check | "It runs" doesn't mean "it works" |

### Go further

- [ ] Put an Application Load Balancer in front of the service, and move the tasks to private subnets. It costs about US$0.03 an hour.
- [ ] Add target tracking with 2 to 6 tasks.
- [ ] Describe the whole project in a CloudFormation template.

## Clean up

Do this today: running tasks cost money. Delete the service and the cluster:

```bash
source lab.env
aws ecs delete-service --cluster dva-lab --service orders --force --query service.status
aws ecs wait services-inactive --cluster dva-lab --services orders
sleep 60
aws ecs delete-cluster --cluster dva-lab --query cluster.status
```

Deregister the task definitions:

```bash
for definition in $(aws ecs list-task-definitions --family-prefix dva-lab-orders \
  --query "taskDefinitionArns[]" --output text); do
  aws ecs deregister-task-definition --task-definition "$definition" \
    --query taskDefinition.status --output text
done
```

Delete the images, the log group, the table, the parameter and the security group:

```bash
aws ecr delete-repository --repository-name dva-lab-orders --force --query repository.repositoryName
aws logs delete-log-group --log-group-name /ecs/dva-lab-orders
aws dynamodb delete-table --table-name dva-lab-orders --query TableDescription.TableName
aws ssm delete-parameter --name /dva-lab/bank-key
aws ec2 delete-security-group --group-id "$GROUP_ID" --query Return
```

Delete the roles:

```bash
aws iam delete-role-policy --role-name dva-lab-orders-task-role --policy-name access
aws iam delete-role-policy --role-name dva-lab-orders-execution-role --policy-name read-key
aws iam detach-role-policy --role-name dva-lab-orders-execution-role \
  --policy-arn arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy
for name in task execution; do
  aws iam delete-role --role-name "dva-lab-orders-$name-role"
done
```

Check that nothing is left. All four lists should be empty:

```bash
aws ecs describe-clusters --clusters dva-lab --query "clusters[?status=='ACTIVE'].clusterName"
aws ecr describe-repositories \
  --query "repositories[?starts_with(repositoryName, 'dva-lab')].repositoryName"
aws dynamodb list-tables --query "TableNames[?starts_with(@, 'dva-lab')]"
aws iam list-roles --query "Roles[?starts_with(RoleName, 'dva-lab')].RoleName"
```

- [ ] All four lists are empty. The first one matters most.

## Flashcards

- What does the image tag `latest` mean? :: Only that somebody used this tag last. It says nothing about quality or order.
- Which ECR setting prevents a tag from being used again? :: Tag immutability (`IMMUTABLE`).
- `run-task` or a service: which one replaces a lost task? :: The service. `run-task` starts a task once.
- Which role does the code in a container use? :: The task role.
- Which role fetches the image, writes logs and reads `secrets`? :: The execution role.
- When does a task read a value from `secrets`? :: When it starts. After a change, force a new deployment.
- What does the ECS deployment circuit breaker do? :: After several failed tasks, it stops the deployment and, if you want, returns to the last good one.
- Why isn't "the container runs" enough for a health check? :: The program can run and still answer every request with an error.

## Sources

- [Preventing image tags from being overwritten in Amazon ECR](https://docs.aws.amazon.com/AmazonECR/latest/userguide/image-tag-mutability.html)
- [Amazon ECS task IAM role](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/task-iam-roles.html)
- [Pass sensitive data to an Amazon ECS container](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/specifying-sensitive-data.html)
- [How the Amazon ECS deployment circuit breaker detects failures](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/deployment-circuit-breaker.html)
- [Determine Amazon ECS task health using container health checks](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/healthcheck.html)
- [AWS Fargate pricing](https://aws.amazon.com/fargate/pricing/)

## Question 1

**Domain:** Security
**Topic:** Amazon ECS

An application on Fargate starts correctly, but gets `AccessDeniedException` when it writes to a DynamoDB table.

What should the developer do?

- A. Add the permission to the task role
- B. Add the permission to the task execution role
- C. Store an access key in the container's environment variables
- D. Assign a public IP address to the task

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The code in the container uses the task role. The execution role (B) is for ECS, which fetches images and secrets with it. Access keys (C) are permanent and easy to leak. The network (D) works, because DynamoDB gave an answer.

</details>

## Question 2

**Domain:** Testing and Deployment
**Topic:** Amazon ECS

After a deployment to an ECS service, new tasks fail again and again. The deployment stays in progress for hours until somebody notices. The team wants the service to return to the previous version by itself.

Which solution needs the LEAST effort?

- A. A Lambda function that reads the service's events every minute
- B. The deployment circuit breaker with rollback
- C. A higher desired count
- D. A minimum healthy percent of 0

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The circuit breaker is a setting of the service and does exactly this. A Lambda function (A) would rebuild it with a lot of work. More tasks (C) fail in the same way, and with 0% (D), ECS could even stop the old tasks first.

</details>

## Question 3

**Domain:** Troubleshooting and Optimization
**Topic:** Amazon ECS

A new version of a service is released. ECS reports a completed deployment, but every request gets a 500 error, because a setting is missing. The deployment circuit breaker is on.

What would have prevented the release?

- A. A larger task size
- B. Tag immutability in Amazon ECR
- C. A container health check that fails when the app can't work
- D. A second execution role

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Without a health check, ECS is content as soon as the container runs. With one, the new tasks never become healthy, and the circuit breaker goes back. Size (A), tags (B) and the execution role (D) have nothing to do with a missing setting.

</details>
