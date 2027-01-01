# সপ্তাহ 3-এর প্রজেক্ট: যে container service নিজেকে নিজেই সারায়

**Domains:** Testing and Deployment, Security, Troubleshooting and Optimization

ছোট একটি দোকান container-এ চলা একটি Node.js server দিয়ে order নেয়। Laptop-এ `docker run`-ই যথেষ্ট। AWS-এ একই container-কে রাত 3টায়, আপনাকে ছাড়াই, হারিয়ে যাওয়া কম্পিউটার, অসাবধান সহকর্মী আর খারাপ release সামলে টিকে থাকতে হয়। আপনি শুরু করবেন **AWS Fargate**-এ চলে এমন সবচেয়ে সহজ জিনিসটি দিয়ে, আর সেটি ছয়বার ঠিক করবেন।

```flow
`push.sh`: image বানায়, আর তাকে এমন একটি tag দেয় যা কখনো বদলায় না
**Amazon ECR**: image রাখে
**Amazon ECS** service: **Fargate**-এ সব সময় দুটি সুস্থ task রাখে
Execution role: image, log, secret | Task role: আপনার code কী করতে পারে
**DynamoDB**: order গোনে
```

> **প্রজেক্ট যেভাবে করবেন:** প্রতিটি পর্বে একই চারটি অংশ আছে। **সহজভাবে বানান**, **কোথায় ভাঙে দেখুন**, **সমাধান**, **প্রমাণ দেখুন**। সমাধান পড়ার আগে মুখে বলুন, আপনি হলে কী করতেন।

## Objectives

- [ ] বদলানো যায় না এমন image tag দিয়ে ঠিক কোন code চলছে তা জানা
- [ ] হারানো task-এর জায়গায় service-কে নতুন task আনতে দেওয়া
- [ ] Code-কে task role দিয়ে permission দেওয়া, কখনো key দিয়ে নয়
- [ ] Task definition-এ না লিখে একটি secret পৌঁছে দেওয়া
- [ ] খারাপ release ECS-কে ফিরিয়ে নিতে দেওয়া
- [ ] ভাঙা app ধরতে পারে এমন একটি health check লেখা

## পর্ব 0: প্রস্তুতি

### যা যা লাগবে

- শেখার জন্য ব্যবহার করেন এমন একটি AWS account, আসল system চলে এমন account কখনো নয়
- এমন একটি IAM identity, যা Amazon ECS, ECR, EC2 security group, DynamoDB, Systems Manager, IAM ও CloudWatch Logs manage করতে পারে। Root user ব্যবহার করবেন না।
- আপনার Region-এ একটি **default VPC**। নতুন account-এ এটি থাকে।
- আপনার কম্পিউটারে চালু **Docker**, AWS CLI version 2, `curl`, আর bash বা zsh চলে এমন একটি terminal। Windows-এ WSL ব্যবহার করুন।

> **খরচ:** Lambda-র মতো নয়, Fargate-এ টাকা লাগে **যতক্ষণ চলে**, ব্যবহার হোক বা না হোক। আমাদের দুটি task-এর খরচ public address-সহ ঘণ্টায় প্রায় US$0.04। দুই ঘণ্টা সময় রাখুন, আর একই দিনে cleanup করুন। ভুলে যাওয়া task-এ মাসে প্রায় US$30 খরচ হতো।

### ধাপ 0.1: একটি folder তৈরি করুন

```bash
mkdir -p ~/dva-orders && cd ~/dva-orders
```

এটি `lab.env` নামে সেভ করুন:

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

এটি load করুন। প্রতিটি নতুন terminal-এ আবার করতে হবে:

```bash
source lab.env
```

### ধাপ 0.2: App

এটি `app.mjs` নামে সেভ করুন:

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

এটি `package.json` নামে সেভ করুন:

```json
{
  "name": "dva-orders",
  "private": true,
  "type": "module",
  "dependencies": { "@aws-sdk/client-dynamodb": "^3.900.0" }
}
```

এটি `Dockerfile` নামে সেভ করুন:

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

### ধাপ 0.3: চারপাশের জিনিস

Order-এর জন্য একটি table আর একটি log group তৈরি করুন:

```bash
aws dynamodb create-table --table-name dva-lab-orders \
  --attribute-definitions AttributeName=shop,AttributeType=S \
  --key-schema AttributeName=shop,KeyType=HASH \
  --billing-mode PAY_PER_REQUEST --query TableDescription.TableName
aws logs create-log-group --log-group-name /ecs/dva-lab-orders
aws logs put-retention-policy --log-group-name /ecs/dva-lab-orders --retention-in-days 1
```

আপনার default VPC ও তার subnet-গুলো খুঁজুন। এতে কিছু দেখা যায় না:

```bash
VPC_ID=$(aws ec2 describe-vpcs --filters Name=is-default,Values=true \
  --query "Vpcs[0].VpcId" --output text)
SUBNETS=$(aws ec2 describe-subnets --filters "Name=vpc-id,Values=$VPC_ID" \
  --query "Subnets[].SubnetId" --output text | tr -s '[:space:]' ',' | sed 's/,$//')
```

এমন একটি security group তৈরি করুন, যা শুধু আপনার নিজের internet address-কে ঢুকতে দেয়:

```bash
GROUP_ID=$(aws ec2 create-security-group --group-name dva-lab-orders \
  --description "DVA lab" --vpc-id "$VPC_ID" --query GroupId --output text)
aws ec2 authorize-security-group-ingress --group-id "$GROUP_ID" --protocol tcp --port 8080 \
  --cidr "$(curl -s https://checkip.amazonaws.com)/32" --query Return
```

মানগুলো রেখে দিন:

```bash
echo "export GROUP_ID=$GROUP_ID" >> lab.env
echo "export NETWORK='awsvpcConfiguration={subnets=[$SUBNETS],securityGroups=[$GROUP_ID],assignPublicIp=ENABLED}'" >> lab.env
source lab.env
```

দুটি role তৈরি করুন। **Execution role** ECS-এর নিজের জন্য। **Task role** আপনার code-এর জন্য, আর সেটি এখনো কিছুই করতে পারে না:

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

Cluster তৈরি করুন:

```bash
aws ecs create-cluster --cluster-name dva-lab --query cluster.status
```

## পর্ব 1: এটি কোন version?

**লক্ষ্য:** কোন code চলছে, সে ব্যাপারে নিশ্চিত থাকা।

### সহজভাবে বানান

Image-এর জন্য একটি repository তৈরি করুন:

```bash
aws ecr create-repository --repository-name dva-lab-orders --query repository.repositoryName
```

সেটিতে sign in করুন:

```bash
aws ecr get-login-password | docker login --username AWS --password-stdin "$REGISTRY"
```

প্রথম মানটি tag, আর দ্বিতীয়টি app যে version জানাবে সেটি। এটি `push.sh` নামে সেভ করুন:

```bash
#!/bin/bash
set -e
image="$REGISTRY/dva-lab-orders:$1"
docker build -q --platform "$PLATFORM" --provenance=false --build-arg "VERSION=${2:-$1}" -t "$image" . > /dev/null
docker push -q "$image"
```

Internet-এর বেশির ভাগ উদাহরণে `latest` tag ব্যবহার হয়, তাই আপনিও করেন:

```bash
chmod +x push.sh
./push.sh latest 1
```

এই script আপনার দেওয়া tag দিয়ে ECS-এর জন্য task-টি বর্ণনা করে। এটি `register.sh` নামে সেভ করুন:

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

Register করুন:

```bash
chmod +x register.sh
./register.sh latest
```

এই script একটি task চালু করে, আর সেটি চলা পর্যন্ত অপেক্ষা করে। এটি `start.sh` নামে সেভ করুন:

```bash
#!/bin/bash
task=$(aws ecs run-task --cluster dva-lab --task-definition "$1" --launch-type FARGATE \
  --network-configuration "$NETWORK" --query "tasks[0].taskArn" --output text)
aws ecs wait tasks-running --cluster dva-lab --tasks "$task"
echo "started ${task##*/}"
```

দোকান চালু করুন:

```bash
chmod +x start.sh
./start.sh dva-lab-orders:1
```

এই script চলমান **প্রতিটি** task-এ একটি request পাঠায়, আর তাদের উত্তর দেখায়। এটি `call.sh` নামে সেভ করুন:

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

দোকানের কাছে তার version জানতে চান:

```bash
chmod +x call.sh
sleep 5
./call.sh GET /
```

### কোথায় ভাঙে দেখুন

একজন সহকর্মী কিছু একটা পরীক্ষা করছেন, আর সেটি চেনা tag-টিতেই push করেন:

```bash
./push.sh latest 2-experiment
```

পরে customer বেড়ে যাওয়ায় আপনার দ্বিতীয় একটি task লাগে। আপনি **একই** task definition চালু করেন, কিছুই release করেন না:

```bash
./start.sh dva-lab-orders:1
sleep 5
./call.sh GET /
```

একই revision-এর দুটি task **আলাদা code** চালাচ্ছে। এখন প্রতি দ্বিতীয় customer পরীক্ষামূলক code-টি পাচ্ছেন। আর version 1? Repository-তে খুঁজে দেখুন:

```bash
aws ecr describe-images --repository-name dva-lab-orders \
  --query "imageDetails[].[imageTags[0], imageDigest]" --output text
```

সেটি নাম হারিয়েছে (`None`)। `latest` মানে "সবচেয়ে নতুন ভালো version" নয়। এটি শুধু সেই নাম, যা শেষবার ব্যবহার হয়েছে।

### সমাধান: এমন tag, যা বদলানো যায় না

একই tag দুবার ব্যবহার করা নিষেধ করুন:

```bash
aws ecr put-image-tag-mutability --repository-name dva-lab-orders \
  --image-tag-mutability IMMUTABLE --query imageTagMutability
```

এখন থেকে প্রতিটি image নিজের tag পায়। Team-গুলো প্রায়ই Git commit ব্যবহার করে, আপনি শুধু গুনে যাবেন:

```bash
./push.sh 1
```

### প্রমাণ দেখুন

একই tag-এ অন্য কিছু push করার চেষ্টা করুন:

```bash
./push.sh 1 2-experiment
```

ECR রাজি হয় না। তাই revision, tag আর code চিরকাল একসঙ্গে থাকে। Version 1 register করুন, আর পুরোনো দুটি task বন্ধ করুন:

```bash
./register.sh 1
for task in $(aws ecs list-tasks --cluster dva-lab --query "taskArns[]" --output text); do
  aws ecs stop-task --cluster dva-lab --task "$task" --query task.desiredStatus
done
```

- [ ] সমাধানের আগে ও পরে version 1-এ কীভাবে ফিরতেন, বলতে পারেন

> **পরীক্ষার জন্য:** একটি image-কে তার **digest** (`@sha256:…`) দিয়েও ডাকা যায়, আর সেটি কখনো বদলায় না। ECS **service** প্রতিটি deployment-এর digest মনে রাখে, তাই `latest` দিলেও তার task-গুলো এক রকম হয়। এখানকার মতো একক task প্রতিবার tag-টি নতুন করে খোঁজে।

## পর্ব 2: Task আর নেই

**লক্ষ্য:** একটি কম্পিউটার নষ্ট হলেও দোকান খোলা রাখা।

### সহজভাবে বানান

একটি task চলছে, আর আপনার customer-দের জন্য একটিই যথেষ্ট:

```bash
./start.sh dva-lab-orders:2
sleep 5
./call.sh GET /
```

### কোথায় ভাঙে দেখুন

Task শেষ হয়ে যায়: app crash করে, বা AWS-কে নিচের কম্পিউটারটির রক্ষণাবেক্ষণ করতে হয়। এমন একটি ঘটনা নিজে ঘটান:

```bash
aws ecs stop-task --cluster dva-lab --query task.desiredStatus \
  --task "$(aws ecs list-tasks --cluster dva-lab --query "taskArns[0]" --output text)"
```

আধা মিনিট অপেক্ষা করে দোকানে call করুন:

```bash
sleep 30
./call.sh GET /
```

কেউ উত্তর দেয় না, আর দেবেও না। `run-task` মানে "এটি **একবার** চালু করো"। রাতের একটি job-এর জন্য সেটি ঠিক, দোকানের জন্য ভুল।

### সমাধান: দুটি task-সহ একটি service

একটি **service**-এর একটি চাওয়া থাকে: "দুটি task চলবে"। সেটি সব সময় বাস্তবের সঙ্গে তা মেলায়, আর যা কম আছে তা চালু করে:

```bash
aws ecs create-service --cluster dva-lab --service-name orders \
  --task-definition dva-lab-orders:2 --desired-count 2 --launch-type FARGATE \
  --network-configuration "$NETWORK" --query service.status
aws ecs wait services-stable --cluster dva-lab --services orders
```

দুটি কেন? হারানো task-এর জায়গায় নতুনটি আসা পর্যন্ত অন্যটি customer-দের সেবা দেয়। আপনি কয়েকটি subnet দিয়েছেন, তাই ECS সেগুলোকে কয়েকটি Availability Zone-এ ছড়িয়েও দেয়।

### প্রমাণ দেখুন

দোকানে call করুন:

```bash
./call.sh GET /
```

দুটি task-এর একটি বন্ধ করুন:

```bash
aws ecs stop-task --cluster dva-lab --query task.desiredStatus \
  --task "$(aws ecs list-tasks --cluster dva-lab --query "taskArns[0]" --output text)"
```

সঙ্গে সঙ্গে দোকানে call করুন:

```bash
./call.sh GET /
```

এক মিনিট অপেক্ষা করে আবার call করুন:

```bash
sleep 60
./call.sh GET /
```

একটি task পুরো সময় উত্তর দেয়, আর একটু পরেই আবার দুটি হয়ে যায়।

> **এখনো একটি সীমা আছে:** আপনার `call.sh`-কে task-গুলোর address খুঁজে বের করতে হয়। Production-এ একটি **Application Load Balancer**-এর একটি স্থির address থাকে, আর সেটি প্রত্যেক customer-কে একটি সুস্থ task-এ পাঠায়।

- [ ] কখন `run-task` সঠিক পছন্দ, বলতে পারেন

> **পরীক্ষার জন্য:** **target tracking** চাওয়াটি নিজেই বদলায়, যেমন গড় CPU ব্যবহার 50%-এ রাখতে। Service তখন সেই অনুযায়ী task চালু ও বন্ধ করে।

## পর্ব 3: Image-এর ভেতরে একটি key

**লক্ষ্য:** code-কে এমন permission দেওয়া, যা কেউ copy করতে পারে না।

### কোথায় ভাঙে দেখুন

একটি order দিন:

```bash
./call.sh POST /orders
```

Log-এ কারণ খুঁজুন:

```bash
sleep 5
aws logs tail /ecs/dva-lab-orders --since 5m --format short | grep "POST /orders" | tail -n 1
```

Table-এ লেখার permission code-এর নেই। কেউ internet-এ চটজলদি একটি উত্তর পান: image-এর ভেতরে একটি access key রেখে দাও। AWS documentation-এর একটি উদাহরণ key দিয়ে চেষ্টা করুন, তবে push **না করে**:

```bash
mkdir -p bad
cp Dockerfile package.json app.mjs bad/
echo 'ENV AWS_ACCESS_KEY_ID=AKIAIOSFODNN7EXAMPLE' >> bad/Dockerfile
docker build -q --platform "$PLATFORM" -t dva-lab-bad bad
```

এতে কাজ হতো। এবার এমন কারও ভূমিকা নিন, যাঁর কাছে শুধু image-টি আছে:

```bash
docker history --no-trunc dva-lab-bad | grep -o "AWS_ACCESS_KEY_ID=[A-Z0-9]*" | head -n 1
```

একটি command, আর key বেরিয়ে গেল। যিনিই image-টি download করতে পারেন, key তাঁর কাছে আছে, প্রতিটি laptop-এ আর প্রতিটি build server-এ। পরে লাইনটি delete করলেও লাভ নেই, কারণ পুরোনো image-এ সেটি রয়েই যায়। আর key-টির মেয়াদও শেষ হয় না।

### সমাধান: task role

আপনার task-এর একটি role আগে থেকেই আছে। শুধু permission-টি নেই:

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

খারাপ উদাহরণটি delete করুন:

```bash
rm -rf bad
docker rmi --force dva-lab-bad
```

### প্রমাণ দেখুন

IAM-কে কয়েক সেকেন্ড সময় দিন, তারপর একটি order দিন:

```bash
sleep 15
./call.sh POST /orders
```

দুটি task-ই order নেয়, নতুন image ছাড়া, এমনকি নতুন করে চালু না করেও। SDK ECS থেকে **অস্থায়ী** credential নেয়, আর নিজেই সেগুলো নবায়ন করে। হারানোর মতো কোনো key-ই নেই।

- [ ] Task role আর execution role-এর পার্থক্য বোঝাতে পারেন

> **পরীক্ষার জন্য:** "the app gets AccessDenied for DynamoDB" মানে **task role**। "The task doesn't start, because the image or the secret can't be fetched" মানে **execution role**।

## পর্ব 4: সবার জন্য খোলা একটি secret

**লক্ষ্য:** এমনভাবে একটি secret দেওয়া, যা read access থাকা সহকর্মীও দেখতে পান না।

### সহজভাবে বানান

দোকানের তার bank-এর key লাগবে। Environment variable সহজ:

```bash
perl -pi -e 's/^( *)(\{ "name": "TABLE")/$1\{ "name": "BANK_KEY", "value": "key-2026" },\n$1$2/' register.sh
./register.sh 1
```

Service-কে নতুন revision-এ update করুন:

```bash
aws ecs update-service --cluster dva-lab --service orders \
  --task-definition dva-lab-orders:3 --query service.status
aws ecs wait services-stable --cluster dva-lab --services orders
./call.sh GET /
```

App জানায় যে তার key `set` হয়ে আছে।

### কোথায় ভাঙে দেখুন

ECS-এ read access আছে এমন একজন সহকর্মীর ভূমিকা নিন:

```bash
aws ecs describe-task-definition --task-definition dva-lab-orders:3 --output text \
  --query "taskDefinition.containerDefinitions[0].environment[].[name, value]"
```

Key-টি সাধারণ text হিসেবেই সেখানে লেখা। Revision কখনো বদলায় না, তাই পরেরটিতে key না থাকলেও এখানে সেটি থেকেই যায়।

### সমাধান: `environment`-এর বদলে `secrets`

পুরোনো key অন্যেরা দেখে ফেলেছে, তাই bank আপনাকে নতুন একটি দেয়। সেটি encrypt করে রাখুন:

```bash
aws ssm put-parameter --name /dva-lab/bank-key --type SecureString --value key-2027 --query Version
```

Task definition-এ শুধু তার **ঠিকানা** লিখুন:

```bash
perl -ni -e 'print unless /"BANK_KEY"/' register.sh
perl -pi -e 's|"secrets": \[\]|"secrets": [{ "name": "BANK_KEY", "valueFrom": "arn:aws:ssm:\${AWS_REGION}:\${ACCOUNT_ID}:parameter/dva-lab/bank-key" }]|' register.sh
./register.sh 1
```

আপনার app চালু হওয়ার **আগেই** ECS মানটি নিয়ে আসে। তাই permission লাগে **execution role**-এর:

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

Service update করুন:

```bash
aws ecs update-service --cluster dva-lab --service orders \
  --task-definition dva-lab-orders:4 --query service.status
aws ecs wait services-stable --cluster dva-lab --services orders
```

### প্রমাণ দেখুন

দোকানে call করুন:

```bash
./call.sh GET /
```

আপনার সহকর্মী এখন কী দেখেন, দেখুন:

```bash
aws ecs describe-task-definition --task-definition dva-lab-orders:4 --output text \
  --query "taskDefinition.containerDefinitions[0].[environment[].name, secrets[].valueFrom]"
```

App এখনো সাধারণ একটি environment variable-ই পায়, আর তার code বদলায়নি। আপনার সহকর্মী শুধু দেখেন secret-টি কোথায় রাখা আছে।

- [ ] Bank-কে কেন নতুন key দিতে হলো, বলতে পারেন

> **পরীক্ষার জন্য:** মানটি পড়া হয় **task চালু হওয়ার সময়**। পরিবর্তনের পরে `aws ecs update-service --force-new-deployment` চালান। `valueFrom` **Secrets Manager**-এর secret-এর ARN-ও নেয়। তখন role-এর `secretsmanager:GetSecretValue` লাগে।

## পর্ব 5: যে release কখনো শেষ হয় না

**লক্ষ্য:** যে release চালুই হতে পারে না, ECS-কে সেটি ফিরিয়ে নিতে দেওয়া।

### কোথায় ভাঙে দেখুন

Version 2 তৈরি:

```bash
./push.sh 2
```

রাত হয়েছে, আর কেউ `2`-এর বদলে `22` লিখে ফেলেন:

```bash
./register.sh 22
aws ecs update-service --cluster dva-lab --service orders \
  --task-definition dva-lab-orders:5 --query service.status
```

তিন মিনিট অপেক্ষা করে দুটি deployment দেখুন:

```bash
sleep 180
aws ecs describe-services --cluster dva-lab --services orders --output text \
  --query "services[0].deployments[].[status, rolloutState, runningCount, failedTasks]"
```

নতুন task-গুলো কেন fail করছে, জেনে নিন:

```bash
aws ecs describe-tasks --cluster dva-lab \
  --query "tasks[?ends_with(taskDefinitionArn, ':5')].stoppedReason | [0]" \
  --tasks $(aws ecs list-tasks --cluster dva-lab --service-name orders \
  --desired-status STOPPED --query "taskArns[]" --output text)
```

22 tag-এর কোনো image নেই, তাই প্রতিটি নতুন task শেষ হয় `CannotPullContainerError` দিয়ে। ভালো খবর: পুরোনো task-গুলো এখনো customer-দের সেবা দিচ্ছে, কারণ নতুনগুলো চলার পরেই ECS সেগুলো বন্ধ করে। খারাপ খবর: release `IN_PROGRESS`-এই থেকে যায়, আর ECS বারবার চেষ্টা করে। কেউ কোনো message পায় না, আর team ভাবে version 2 live।

### সমাধান: deployment circuit breaker

শেষবারের মতো হাতে ফিরে যান:

```bash
aws ecs update-service --cluster dva-lab --service orders \
  --task-definition dva-lab-orders:4 --query service.status
aws ecs wait services-stable --cluster dva-lab --services orders
```

**Circuit breaker** চালু করুন। কয়েকটি task fail করলে সেটি হাল ছেড়ে দেয়, আর শেষ ভালো revision-এ ফিরে যায়:

```bash
aws ecs update-service --cluster dva-lab --service orders --query service.status \
  --deployment-configuration "deploymentCircuitBreaker={enable=true,rollback=true},minimumHealthyPercent=100,maximumPercent=200"
```

### প্রমাণ দেখুন

একই ভুল আবার করুন:

```bash
aws ecs update-service --cluster dva-lab --service orders \
  --task-definition dva-lab-orders:5 --query service.status
```

Service শান্ত হওয়া পর্যন্ত অপেক্ষা করুন। AWS-এ এতে কয়েক মিনিট লাগে:

```bash
sleep 20
aws ecs wait services-stable --cluster dva-lab --services orders
```

এখন কোন revision চলছে, দেখুন:

```bash
aws ecs describe-services --cluster dva-lab --services orders --output text \
  --query "services[0].deployments[].[status, rolloutState, taskDefinition]"
```

ECS নিজেই revision 4-এ ফিরে গেছে। এবার আসল version 2 release করুন:

```bash
./register.sh 2
aws ecs update-service --cluster dva-lab --service orders \
  --task-definition dva-lab-orders:6 --query service.status
aws ecs wait services-stable --cluster dva-lab --services orders
./call.sh GET /
```

- [ ] খারাপ release-টি কেন কোনো customer টের পাননি, বলতে পারেন

> **পরীক্ষার জন্য:** minimum 100% ও maximum 200% হলে ECS পুরোনো task বন্ধ করার আগে নতুন task চালু করে। Failed deployment-এর খবর পেতে **EventBridge** থেকে `SERVICE_DEPLOYMENT_FAILED` event একটি SNS topic-এ পাঠান।

## পর্ব 6: চলছে, কিন্তু কাজ করছে না

**লক্ষ্য:** আপনার app-এর জন্য "সুস্থ" মানে কী, ECS-কে তা বলা।

### কোথায় ভাঙে দেখুন

Version 3-এ কেউ `TABLE` variable-টিকে আরও ভালো একটি নাম দেন, কিন্তু ভুলে যান যে task definition-এ পুরোনো নামটিই আছে:

```bash
perl -pi -e 's/\bTABLE\b/TABLE_NAME/g' app.mjs
./push.sh 3
./register.sh 3
```

Release করুন:

```bash
aws ecs update-service --cluster dva-lab --service orders \
  --task-definition dva-lab-orders:7 --query service.status
aws ecs wait services-stable --cluster dva-lab --services orders
```

ECS সন্তুষ্ট। একটি order দিন:

```bash
./call.sh POST /orders
```

**প্রতিটি** order fail করে, আর circuit breaker কিছুই করেনি। Image পাওয়া গেছে, program-ও চলছে। ECS এর বেশি জানতে পারে না, কারণ কাজ করছে এমন দোকান কীভাবে চিনতে হয়, তা আপনি তাকে বলেননি।

ফিরে যান:

```bash
aws ecs update-service --cluster dva-lab --service orders \
  --task-definition dva-lab-orders:6 --query service.status
aws ecs wait services-stable --cluster dva-lab --services orders
```

### সমাধান: সৎ একটি health check

প্রথমে app-কে সৎ হতে হবে। যা-ই ঘটুক, `/health` সব সময় `ok` বলে। যা ছাড়া app কাজ করতে পারে না, সেটি যেন সে যাচাই করে:

```bash
perl -pi -e 's/^  "GET \/health": .*/  "GET \/health": async () => {\n    if (!TABLE_NAME || !BANK_KEY) throw new Error("a setting is missing");\n    return { status: "ok" };\n  },/' app.mjs
./push.sh 4
```

তারপর ECS-কে বলুন জিজ্ঞেস করতে। Image-এ `curl` নেই, তবে Node.js আছে:

```bash
perl -pi -e 's|^( *)"essential": true,|$1"essential": true,\n$1"healthCheck": {\n$1  "command": ["CMD", "node", "-e", "fetch(\x27http://localhost:8080/health\x27).then((r) => process.exit(r.ok ? 0 : 1), () => process.exit(1))"],\n$1  "interval": 10,\n$1  "timeout": 5,\n$1  "retries": 3,\n$1  "startPeriod": 15\n$1},|' register.sh
./register.sh 4
```

প্রতি 10 সেকেন্ডে ECS command-টি container-এর **ভেতরে** চালায়। 3 বার fail করলে task-টি unhealthy হয়, আর তার জায়গায় নতুন একটি আসে। `startPeriod` ধীরে চালু হওয়া app-কে সময় দেয়।

### প্রমাণ দেখুন

Version 4-এ ভুল নামটি এখনো আছে। Release করুন:

```bash
aws ecs update-service --cluster dva-lab --service orders \
  --task-definition dva-lab-orders:8 --query service.status
```

ECS যখন চেষ্টা করছে, তখন order দিন:

```bash
sleep 20
./call.sh POST /orders
```

Service শান্ত হওয়া পর্যন্ত অপেক্ষা করুন:

```bash
aws ecs wait services-stable --cluster dva-lab --services orders
aws ecs describe-services --cluster dva-lab --services orders --output text \
  --query "services[0].deployments[].[status, rolloutState, taskDefinition]"
```

নতুন task-গুলো কখনোই healthy হয়নি, তাই ECS revision 6-এ ফিরে গেছে, আর পুরোনো task-গুলো পুরো সময় order নিয়েছে। (অল্প সময়ের জন্য কোনো নতুন task-ও আপনার `call.sh`-কে 500 দিতে পারে। Load balancer সেখানে কোনো customer পাঠাত না।)

নামটি ঠিক করে version 5 release করুন:

```bash
perl -pi -e 's/\bTABLE_NAME\b/TABLE/g' app.mjs
./push.sh 5
./register.sh 5
aws ecs update-service --cluster dva-lab --service orders \
  --task-definition dva-lab-orders:9 --query service.status
aws ecs wait services-stable --cluster dva-lab --services orders
```

দোকানে call করুন, আর একটি order দিন:

```bash
./call.sh GET /
./call.sh POST /orders
```

- [ ] **Database** সুস্থ কি না, `/health`-এর তা জিজ্ঞেস করা উচিত নয় কেন, বলতে পারেন

> **পরীক্ষার জন্য:** health check যদি সবার ব্যবহার করা একটি database-এর ওপর নির্ভর করে, তাহলে সেখানে অল্প সময়ের একটি সমস্যাই **সব** task-কে unhealthy করে দেয়, আর ECS সবগুলোই বন্ধ করে। শুধু এমন কিছু যাচাই করুন, যা নতুন একটি task এলে ঠিক হতে পারে।

## যা বানালেন

| যে কারণে ভেঙেছিল | যা যোগ করলেন | মনে রাখুন |
| --- | --- | --- |
| `latest`-এর অর্থ বদলে গেল | বদলানো যায় না এমন tag | এক tag, এক image, চিরকাল |
| একমাত্র task-টি শেষ হয়ে গেল | দুটি task-সহ একটি service | ধাপ নয়, চাওয়াটি বর্ণনা করুন |
| Code-এর permission ছিল না | একটি task role | Image-এ key-র জায়গা নেই |
| Task definition একটি secret দেখাল | `secrets` ও execution role | মান নয়, ঠিকানা রাখুন |
| একটি release চালুই হতে পারল না | Deployment circuit breaker | খারাপ release যেন নিজেই ফিরে যায় |
| ভাঙা app-কে সুস্থ দেখাল | একটি health check | "চলছে" মানে "কাজ করছে" নয় |

### আরও এগিয়ে যান

- [ ] Service-এর সামনে একটি Application Load Balancer বসান, আর task-গুলো private subnet-এ নিন। খরচ ঘণ্টায় প্রায় US$0.03।
- [ ] 2 থেকে 6টি task-সহ target tracking যোগ করুন।
- [ ] পুরো প্রজেক্টটি একটি CloudFormation template-এ লিখুন।

## Clean up

এটি আজই করুন: চলমান task-এ টাকা লাগে। Service ও cluster delete করুন:

```bash
source lab.env
aws ecs delete-service --cluster dva-lab --service orders --force --query service.status
aws ecs wait services-inactive --cluster dva-lab --services orders
sleep 60
aws ecs delete-cluster --cluster dva-lab --query cluster.status
```

Task definition-গুলো deregister করুন:

```bash
for definition in $(aws ecs list-task-definitions --family-prefix dva-lab-orders \
  --query "taskDefinitionArns[]" --output text); do
  aws ecs deregister-task-definition --task-definition "$definition" \
    --query taskDefinition.status --output text
done
```

Image, log group, table, parameter ও security group delete করুন:

```bash
aws ecr delete-repository --repository-name dva-lab-orders --force --query repository.repositoryName
aws logs delete-log-group --log-group-name /ecs/dva-lab-orders
aws dynamodb delete-table --table-name dva-lab-orders --query TableDescription.TableName
aws ssm delete-parameter --name /dva-lab/bank-key
aws ec2 delete-security-group --group-id "$GROUP_ID" --query Return
```

Role-গুলো delete করুন:

```bash
aws iam delete-role-policy --role-name dva-lab-orders-task-role --policy-name access
aws iam delete-role-policy --role-name dva-lab-orders-execution-role --policy-name read-key
aws iam detach-role-policy --role-name dva-lab-orders-execution-role \
  --policy-arn arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy
for name in task execution; do
  aws iam delete-role --role-name "dva-lab-orders-$name-role"
done
```

কিছু বাকি আছে কি না দেখুন। চারটি list-ই খালি থাকার কথা:

```bash
aws ecs describe-clusters --clusters dva-lab --query "clusters[?status=='ACTIVE'].clusterName"
aws ecr describe-repositories \
  --query "repositories[?starts_with(repositoryName, 'dva-lab')].repositoryName"
aws dynamodb list-tables --query "TableNames[?starts_with(@, 'dva-lab')]"
aws iam list-roles --query "Roles[?starts_with(RoleName, 'dva-lab')].RoleName"
```

- [ ] চারটি list-ই খালি। প্রথমটিই সবচেয়ে জরুরি।

## Flashcards

- Image tag `latest` মানে কী? :: শুধু এই যে কেউ শেষবার এই tag ব্যবহার করেছেন। মান বা ক্রম নিয়ে এটি কিছু বলে না।
- কোন ECR setting একটি tag আবার ব্যবহার করা ঠেকায়? :: Tag immutability (`IMMUTABLE`)।
- `run-task` নাকি service: হারানো task-এর জায়গায় নতুনটি আনে কোনটি? :: Service। `run-task` একটি task একবারই চালু করে।
- Container-এর code কোন role ব্যবহার করে? :: Task role।
- কোন role image আনে, log লেখে আর `secrets` পড়ে? :: Execution role।
- একটি task `secrets` থেকে মান কখন পড়ে? :: চালু হওয়ার সময়। পরিবর্তনের পরে নতুন deployment জোর করে চালান।
- ECS deployment circuit breaker কী করে? :: কয়েকটি task fail করলে deployment থামায়, আর আপনি চাইলে শেষ ভালোটিতে ফিরে যায়।
- Health check-এর জন্য "container চলছে" যথেষ্ট নয় কেন? :: Program চলতে চলতেও প্রতিটি request-এর উত্তরে error দিতে পারে।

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

Fargate-এ একটি application ঠিকমতো চালু হয়, কিন্তু DynamoDB table-এ লিখতে গেলে `AccessDeniedException` পায়।

Developer-এর কী করা উচিত?

- A. Task role-এ permission যোগ করা
- B. Task execution role-এ permission যোগ করা
- C. Container-এর environment variable-এ একটি access key রাখা
- D. Task-কে একটি public IP address দেওয়া

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Container-এর code task role ব্যবহার করে। Execution role (B) ECS-এর জন্য, যা দিয়ে সে image ও secret আনে। Access key (C) স্থায়ী, আর সহজেই ফাঁস হয়। Network (D) ঠিক আছে, কারণ DynamoDB উত্তর দিয়েছে।

</details>

## Question 2

**Domain:** Testing and Deployment
**Topic:** Amazon ECS

একটি ECS service-এ deployment-এর পরে নতুন task-গুলো বারবার fail করে। কেউ খেয়াল না করা পর্যন্ত deployment ঘণ্টার পর ঘণ্টা চলতেই থাকে। Team চায় service নিজেই আগের version-এ ফিরে যাক।

কোন সমাধানে সবচেয়ে কম (LEAST) পরিশ্রম লাগে?

- A. এমন একটি Lambda function, যা প্রতি মিনিটে service-এর event পড়ে
- B. Rollback-সহ deployment circuit breaker
- C. আরও বেশি desired count
- D. Minimum healthy percent 0 করা

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Circuit breaker service-এরই একটি setting, আর ঠিক এই কাজটিই করে। Lambda function (A) অনেক পরিশ্রমে একই জিনিস আবার বানাত। বেশি task (C) একইভাবে fail করে, আর 0% হলে (D) ECS আগে পুরোনো task-গুলোই বন্ধ করে দিতে পারত।

</details>

## Question 3

**Domain:** Troubleshooting and Optimization
**Topic:** Amazon ECS

একটি service-এর নতুন version release হলো। ECS জানায় deployment সম্পূর্ণ, কিন্তু একটি setting না থাকায় প্রতিটি request 500 error পায়। Deployment circuit breaker চালু আছে।

কী থাকলে release-টি ঠেকানো যেত?

- A. আরও বড় task size
- B. Amazon ECR-এ tag immutability
- C. এমন একটি container health check, যা app কাজ করতে না পারলে fail করে
- D. দ্বিতীয় একটি execution role

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Health check না থাকলে container চললেই ECS সন্তুষ্ট। থাকলে নতুন task-গুলো কখনোই healthy হতো না, আর circuit breaker ফিরে যেত। না থাকা একটি setting-এর সঙ্গে size (A), tag (B) ও execution role (D)-এর কোনো সম্পর্ক নেই।

</details>
