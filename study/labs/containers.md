# Containers lab: from zero to advanced

**Domains:** Testing and Deployment, Development with AWS Services, Security, Troubleshooting and Optimization

In this lab you put a small web app in a container, store it in Amazon ECR, and run it on Amazon ECS with AWS Fargate, without managing a server. Then you give it permissions and a secret, release a new version, break a release on purpose, and watch ECS go back by itself. The app comes in **Python, Node.js and Rust**: choose the one you like.

```flow
**Levels 1 to 3:** build an image, look inside it, and store it
**Levels 4 to 6:** run it on Fargate, with a role and a secret
**Levels 7 to 8:** release, roll back, scale and replace
**Level 9:** all of it in one template
```

## Objectives

- [ ] Write a Dockerfile with more than one stage, and run the image
- [ ] Push an image to Amazon ECR, with tags that can't change
- [ ] Explain task definition, task, service and cluster
- [ ] Tell the task role and the task execution role apart
- [ ] Give a container a secret without writing it into the image
- [ ] Release a new version, and let the circuit breaker roll back a bad one
- [ ] Find out why a task stopped

## Level 0: Get ready

### What you need

- An AWS account that you use for learning, never one that runs real systems
- An IAM identity that may manage ECS, ECR, DynamoDB, Parameter Store, EC2 security groups, IAM roles and logs. Don't use the root user.
- A default VPC in your Region. New accounts have one.
- [Docker Desktop](https://docs.docker.com/get-started/get-docker/) or another Docker engine, and it must be running
- AWS CLI version 2, `curl`, and a terminal running bash or zsh. On Windows, use WSL.

> **Choose your language** with the tabs on any code block: Python, Node.js or Rust. The code changes, and the commands stay the same. You don't need to install the language, because it is inside the image.

> **Cost:** one small Fargate task with a public address costs about US$0.02 an hour in Singapore. The lab runs one task most of the time, and three for a few minutes. **Tasks cost money until you delete the service**, so do the clean-up on the same day. There is no load balancer and no NAT gateway, because both are charged by the hour.

### Step 0.1: Make a folder and a settings file

```bash
mkdir -p ~/dva-container-lab
cd ~/dva-container-lab
docker --version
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

Load the settings:

```bash
source lab.env
```

Check which account and identity you are using:

```bash
aws sts get-caller-identity
```

Show the kind of processor:

```bash
echo "$CPU"
```

If the ARN ends in `:root`, stop and switch to another identity. The last line matters: an image is built for **one kind of processor**. The lab uses your computer's kind everywhere.

> **Each time you open a new terminal**, run `cd ~/dva-container-lab` and then `source lab.env`.

- [ ] Docker answers, and the command shows the account you expected

## Level 1: Your first image

**Goal:** run the app in a container on your own computer.

### Step 1.1: Write the app

It answers three requests: `GET /` with a greeting, `GET /health` for checks, and `POST /visits`, which counts visits in DynamoDB.

::: python
Save this as `app.py`:

```python
import functools
import json
import os
import signal
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import boto3
from botocore.exceptions import BotoCoreError, ClientError


@functools.cache
def table():
    database = boto3.resource("dynamodb", region_name=os.environ.get("AWS_REGION"))
    return database.Table(os.environ["TABLE_NAME"])


def count_visit():
    reply = table().update_item(
        Key={"page": "home"},
        UpdateExpression="ADD visits :one",
        ExpressionAttributeValues={":one": 1},
        ReturnValues="UPDATED_NEW",
    )
    return int(reply["Attributes"]["visits"])


class Handler(BaseHTTPRequestHandler):
    def reply(self, status, body):
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        if self.path != "/health":
            print(self.command, self.path, args[2], flush=True)

    def do_GET(self):
        if self.path == "/health":
            return self.reply(200, {"status": "ok"})
        if self.path != "/":
            return self.reply(404, {"problem": "not found"})
        self.reply(200, {
            "greeting": os.environ.get("GREETING", "Hello"),
            "version": os.environ.get("VERSION"),
            "key": "set" if os.environ.get("API_KEY") else "missing",
        })

    def do_POST(self):
        try:
            self.reply(200, {"visits": count_visit()})
        except (BotoCoreError, ClientError) as error:
            print(error, flush=True)
            self.reply(500, {"problem": "can't count visits"})


server = ThreadingHTTPServer(("", int(os.environ.get("PORT", 8080))), Handler)


def stop(*_):
    print("stopping", flush=True)
    threading.Thread(target=server.shutdown).start()


signal.signal(signal.SIGTERM, stop)
print("started", flush=True)
server.serve_forever()
```

Save this as `requirements.txt`:

```text
boto3>=1.40,<2
```

Save this as `Dockerfile`:

```dockerfile
FROM public.ecr.aws/docker/library/python:3.13-slim AS build
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir --target=/packages -r requirements.txt

FROM public.ecr.aws/docker/library/python:3.13-slim
WORKDIR /app
COPY --from=build /packages /packages
COPY app.py .
RUN useradd --no-create-home app
USER app
ARG VERSION=dev
ENV VERSION=$VERSION
ENV PYTHONPATH=/packages
EXPOSE 8080
CMD ["python", "app.py"]
```
:::

::: node
Save this as `app.mjs`:

```javascript
import { createServer } from "node:http";
import { DynamoDBClient, UpdateItemCommand } from "@aws-sdk/client-dynamodb";

const { API_KEY, GREETING = "Hello", PORT = 8080, TABLE_NAME, VERSION } = process.env;
const database = new DynamoDBClient();

const countVisit = async () => {
  const reply = await database.send(
    new UpdateItemCommand({
      TableName: TABLE_NAME,
      Key: { page: { S: "home" } },
      UpdateExpression: "ADD visits :one",
      ExpressionAttributeValues: { ":one": { N: "1" } },
      ReturnValues: "UPDATED_NEW",
    }),
  );
  return Number(reply.Attributes.visits.N);
};

const answer = async (route) => {
  if (route === "GET /health") return [200, { status: "ok" }];
  if (route === "GET /") {
    return [200, { greeting: GREETING, version: VERSION, key: API_KEY ? "set" : "missing" }];
  }
  if (route !== "POST /visits") return [404, { problem: "not found" }];
  try {
    return [200, { visits: await countVisit() }];
  } catch (error) {
    console.log(error.message);
    return [500, { problem: "can't count visits" }];
  }
};

const server = createServer(async (request, response) => {
  const route = `${request.method} ${request.url}`;
  const [status, body] = await answer(route);
  if (request.url !== "/health") console.log(route, status);
  response.writeHead(status, { "content-type": "application/json" }).end(JSON.stringify(body));
});

process.on("SIGTERM", () => {
  console.log("stopping");
  server.close();
});
server.listen(PORT, () => console.log("started"));
```

Save this as `package.json`:

```json
{
  "name": "dva-container-lab",
  "private": true,
  "type": "module",
  "dependencies": { "@aws-sdk/client-dynamodb": "^3.900.0" }
}
```

Save this as `Dockerfile`:

```dockerfile
FROM public.ecr.aws/docker/library/node:24-slim AS build
WORKDIR /app
COPY package.json .
RUN npm install --omit=dev --no-audit --no-fund

FROM public.ecr.aws/docker/library/node:24-slim
WORKDIR /app
COPY --from=build /app/node_modules ./node_modules
COPY package.json app.mjs ./
USER node
ARG VERSION=dev
ENV VERSION=$VERSION
EXPOSE 8080
CMD ["node", "app.mjs"]
```

In a real project, also copy `package-lock.json` and use `npm ci`, so that every build installs the same versions.
:::

::: rust
Save this as `Cargo.toml`:

```toml
[package]
name = "server"
version = "0.1.0"
edition = "2024"

[dependencies]
aws-config = "1"
aws-sdk-dynamodb = "1"
axum = "0.8"
serde_json = "1"
tokio = { version = "1", features = ["macros", "net", "rt-multi-thread", "signal"] }
```

Save this as `src/main.rs`:

```rust
use std::env;

use aws_config::BehaviorVersion;
use aws_sdk_dynamodb::error::DisplayErrorContext;
use aws_sdk_dynamodb::types::{AttributeValue, ReturnValue};
use axum::extract::State;
use axum::http::StatusCode;
use axum::routing::{get, post};
use axum::{Json, Router};
use serde_json::{Value, json};
use tokio::signal::unix::{SignalKind, signal};

type Failure = Box<dyn std::error::Error>;

async fn hello() -> Json<Value> {
    println!("GET / 200");
    Json(json!({
        "greeting": env::var("GREETING").unwrap_or("Hello".into()),
        "version": env::var("VERSION").ok(),
        "key": if env::var("API_KEY").is_ok() { "set" } else { "missing" },
    }))
}

async fn count_visit(database: &aws_sdk_dynamodb::Client) -> Result<u64, Failure> {
    let reply = database
        .update_item()
        .table_name(env::var("TABLE_NAME")?)
        .key("page", AttributeValue::S("home".into()))
        .update_expression("ADD visits :one")
        .expression_attribute_values(":one", AttributeValue::N("1".into()))
        .return_values(ReturnValue::UpdatedNew)
        .send()
        .await
        .map_err(|error| DisplayErrorContext(error).to_string())?;
    let visits = reply.attributes().and_then(|item| item.get("visits")).ok_or("no count")?;
    Ok(visits.as_n().map_err(|_| "not a number")?.parse()?)
}

async fn visits(State(database): State<aws_sdk_dynamodb::Client>) -> (StatusCode, Json<Value>) {
    let (status, body) = match count_visit(&database).await {
        Ok(visits) => (StatusCode::OK, json!({ "visits": visits })),
        Err(error) => {
            println!("{error}");
            (StatusCode::INTERNAL_SERVER_ERROR, json!({ "problem": "can't count visits" }))
        }
    };
    println!("POST /visits {}", status.as_u16());
    (status, Json(body))
}

#[tokio::main]
async fn main() -> Result<(), Failure> {
    let config = aws_config::load_defaults(BehaviorVersion::latest()).await;
    let app = Router::new()
        .route("/", get(hello))
        .route("/health", get(async || Json(json!({ "status": "ok" }))))
        .route("/visits", post(visits))
        .with_state(aws_sdk_dynamodb::Client::new(&config));
    let port = env::var("PORT").unwrap_or("8080".into());
    let listener = tokio::net::TcpListener::bind(format!("0.0.0.0:{port}")).await?;
    let mut terminate = signal(SignalKind::terminate())?;
    println!("started");
    axum::serve(listener, app)
        .with_graceful_shutdown(async move {
            terminate.recv().await;
            println!("stopping");
        })
        .await?;
    Ok(())
}
```

Save this as `Dockerfile`:

```dockerfile
FROM public.ecr.aws/docker/library/rust:1-trixie AS build
WORKDIR /app
COPY Cargo.toml .
COPY src ./src
RUN cargo build --release

FROM public.ecr.aws/docker/library/debian:trixie-slim
RUN apt-get update \
  && apt-get install --yes --no-install-recommends ca-certificates \
  && rm -rf /var/lib/apt/lists/*
COPY --from=build /app/target/release/server /server
RUN useradd --no-create-home app
USER app
ARG VERSION=dev
ENV VERSION=$VERSION
EXPOSE 8080
CMD ["/server"]
```

The first build takes several minutes, because Docker compiles every dependency. In a real project, also copy `Cargo.lock` and build with `--locked`, so that every build uses the same versions.
:::

Save this as `.dockerignore`:

```text
.git
lab.env
node_modules
target
```

- **Two stages:** the first installs or compiles, and the second takes only the result. Compilers and download tools stay out of the final image.
- **Dependencies before code:** where the language allows it, Docker reuses the slow install layer as long as the dependency file is the same.
- **`USER`:** the app doesn't run as root.
- **`.dockerignore`** keeps your settings and local files out of the image.

### Step 1.2: Build and run it

Build the image:

```bash
docker build --platform "$PLATFORM" --provenance=false \
  --build-arg VERSION=1 -t dva-lab-web:1 .
```

Start a container from it:

```bash
docker run -d --name dva-lab-web -p 8080:8080 -e AWS_REGION dva-lab-web:1
```

Give it a moment, then call the app:

```bash
sleep 3
curl -s http://localhost:8080/
echo
```

Call the health check:

```bash
curl -s http://localhost:8080/health
echo
```

Read the container's log:

```bash
docker logs dva-lab-web
```

`-p 8080:8080` connects port 8080 of your computer to port 8080 of the container, and `-e AWS_REGION` passes on your Region. `--provenance=false` keeps the pushed image simple: one image, without an extra record that some AWS features can't read.

- [ ] You see the greeting and version 1
- [ ] You can explain why the Dockerfile has two `FROM` lines

## Level 2: Look inside

**Goal:** check three things that go wrong in real images.

Ask which user runs in the container:

```bash
docker run --rm --entrypoint id dva-lab-web:1
```

List the commands that made the image:

```bash
docker history --no-trunc --format '{{.CreatedBy}}' dva-lab-web:1
```

Stop the container, then read its log:

```bash
docker stop dva-lab-web
docker logs dva-lab-web
```

Remove the container:

```bash
docker rm dva-lab-web
```

1. **Who runs the app?** `id` shows a normal user, not `root`.
2. **What can others read?** `docker history` shows every step and every `ENV` and `ARG`. A password there can be read by everybody who can pull the image, even if a later step deletes it.
3. **Does it stop politely?** The log ends with `stopping`. `docker stop` sends `SIGTERM` and waits 10 seconds before it kills the container. ECS does the same, and waits 30 seconds by default. Use that time to finish open requests.

- [ ] The app doesn't run as root
- [ ] The log says `stopping`

> **For the exam:** write `CMD ["python", "app.py"]` with brackets, not `CMD python app.py`. Without brackets, a shell starts your app and may not pass on `SIGTERM`.

## Level 3: Store it in Amazon ECR

**Goal:** push the image to a private repository.

### Step 3.1: Create the repository and push

Create the repository:

```bash
aws ecr create-repository --repository-name dva-lab-web \
  --image-tag-mutability IMMUTABLE \
  --image-scanning-configuration scanOnPush=true --query repository.repositoryUri
```

Sign in to the registry:

```bash
aws ecr get-login-password | docker login --username AWS --password-stdin "$REGISTRY"
```

Tag the image with the registry's address:

```bash
docker tag dva-lab-web:1 "$REGISTRY/dva-lab-web:1"
```

Push it:

```bash
docker push "$REGISTRY/dva-lab-web:1"
```

Look at the image in ECR:

```bash
aws ecr describe-images --repository-name dva-lab-web \
  --query "imageDetails[].[imageTags[0], imageDigest]" --output text
```

The order is worth learning: create the repository, sign in, tag with the registry's address, push. The username is always `AWS`, and the password works for 12 hours. The console marks the scan setting of a single repository as deprecated: in new projects, set scans for the whole registry instead.

### Step 3.2: Try to change a tag

Build another image with the same tag:

```bash
docker build --platform "$PLATFORM" --provenance=false \
  --build-arg VERSION=other -t "$REGISTRY/dva-lab-web:1" .
```

Try to push it:

```bash
docker push "$REGISTRY/dva-lab-web:1"
```

The push is refused, because the tag `1` already exists and tags are **immutable**. What you tested as version 1 is what runs as version 1. A tag such as `latest` can't promise that.

### Step 3.3: Clean up old images automatically

Save this as `lifecycle.json`:

```json
{
  "rules": [
    {
      "rulePriority": 1,
      "description": "Keep the newest 5 images",
      "selection": {
        "tagStatus": "any",
        "countType": "imageCountMoreThan",
        "countNumber": 5
      },
      "action": { "type": "expire" }
    }
  ]
}
```

```bash
aws ecr put-lifecycle-policy --repository-name dva-lab-web \
  --lifecycle-policy-text file://lifecycle.json --query repositoryName
```

- [ ] The image is in ECR, and its tag can't be overwritten

> **For the exam:** `denied: Your authorization token has expired` means: run `get-login-password` again. Basic scanning checks operating system packages. Enhanced scanning uses Amazon Inspector, and also checks language packages.

## Level 4: Run it on Fargate

**Goal:** run the app on AWS, without a server of your own.

| Term | Meaning |
| --- | --- |
| Task definition | The recipe: image, CPU, memory, ports, roles and settings. Each change makes a new **revision**. |
| Task | One running copy of the recipe |
| Service | Keeps the number of tasks that you ask for running |
| Cluster | A group of services and tasks |

### Step 4.1: Two roles

Write a trust policy for ECS tasks:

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
```

Create both roles with it:

```bash
for name in task execution; do
  aws iam create-role --role-name "dva-lab-web-$name-role" \
    --assume-role-policy-document file://trust.json --query Role.Arn
done
```

Give the execution role its standard permissions:

```bash
aws iam attach-role-policy --role-name dva-lab-web-execution-role \
  --policy-arn arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy
```

- The **execution role** is for **ECS**: it pulls the image, writes logs and fetches secrets.
- The **task role** is for **your code**. It has no permissions yet.

### Step 4.2: The network, a table and a log group

Find your default VPC:

```bash
VPC_ID=$(aws ec2 describe-vpcs --filters Name=is-default,Values=true \
  --query "Vpcs[0].VpcId" --output text)
```

Find its subnets:

```bash
SUBNETS=$(aws ec2 describe-subnets --filters "Name=vpc-id,Values=$VPC_ID" \
  --query "Subnets[].SubnetId" --output text | tr -s '[:space:]' ',' | sed 's/,$//')
```

Create a security group:

```bash
GROUP_ID=$(aws ec2 create-security-group --group-name dva-lab-web \
  --description "DVA lab" --vpc-id "$VPC_ID" --query GroupId --output text)
```

Look up your own internet address and save it. This prints nothing:

```bash
MY_IP=$(curl -s https://checkip.amazonaws.com)
```

Let only that address reach the app:

```bash
aws ec2 authorize-security-group-ingress --group-id "$GROUP_ID" \
  --protocol tcp --port 8080 --cidr "$MY_IP/32" --query Return
```

Keep the three values in `lab.env`:

```bash
echo "export VPC_ID=$VPC_ID SUBNETS=$SUBNETS GROUP_ID=$GROUP_ID" >> lab.env
```

Create a log group:

```bash
aws logs create-log-group --log-group-name /ecs/dva-lab-web
```

Keep its logs for one day:

```bash
aws logs put-retention-policy --log-group-name /ecs/dva-lab-web --retention-in-days 1
```

Create the table:

```bash
aws dynamodb create-table --table-name dva-lab-visits \
  --attribute-definitions AttributeName=page,AttributeType=S \
  --key-schema AttributeName=page,KeyType=HASH \
  --billing-mode PAY_PER_REQUEST --query TableDescription.TableName
```

### Step 4.3: Register the task definition

Save this as `register.sh`:

```bash
#!/bin/bash
cat > task.json <<EOF
{
  "family": "dva-lab-web",
  "requiresCompatibilities": ["FARGATE"],
  "networkMode": "awsvpc",
  "runtimePlatform": { "cpuArchitecture": "${CPU}", "operatingSystemFamily": "LINUX" },
  "cpu": "256",
  "memory": "512",
  "executionRoleArn": "arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-web-execution-role",
  "taskRoleArn": "arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-web-task-role",
  "containerDefinitions": [
    {
      "name": "web",
      "image": "${REGISTRY}/dva-lab-web:$1",
      "essential": true,
      "portMappings": [{ "containerPort": 8080 }],
      "environment": [
        { "name": "AWS_REGION", "value": "${AWS_REGION}" },
        { "name": "GREETING", "value": "Hello from Fargate" },
        { "name": "TABLE_NAME", "value": "dva-lab-visits" }
      ],
      "secrets": [${SECRETS}],
      "logConfiguration": {
        "logDriver": "awslogs",
        "options": {
          "awslogs-group": "/ecs/dva-lab-web",
          "awslogs-region": "${AWS_REGION}",
          "awslogs-stream-prefix": "web"
        }
      }
    }
  ]
}
EOF
aws ecs register-task-definition --cli-input-json file://task.json \
  --query "taskDefinition.[family, revision]" --output text
```

Load the settings, and allow the script to run:

```bash
source lab.env
chmod +x register.sh
```

Register the task definition for version 1:

```bash
./register.sh 1
```

`256` means a quarter of a processor. Fargate allows only certain combinations of CPU and memory. For 256 these are 512, 1,024 and 2,048 MiB.

### Step 4.4: Create the service

Create the cluster:

```bash
aws ecs create-cluster --cluster-name dva-lab --query cluster.status
```

Create the service, after a short wait for the new roles:

```bash
sleep 10
aws ecs create-service --cluster dva-lab --service-name web \
  --task-definition dva-lab-web --desired-count 1 --launch-type FARGATE \
  --network-configuration "awsvpcConfiguration={subnets=[$SUBNETS],securityGroups=[$GROUP_ID],assignPublicIp=ENABLED}" \
  --deployment-configuration "deploymentCircuitBreaker={enable=true,rollback=true},minimumHealthyPercent=100,maximumPercent=200" \
  --query service.status
```

Wait until the service is stable:

```bash
aws ecs wait services-stable --cluster dva-lab --services web
```

The task needs a public address to pull its image, because our subnets have no NAT gateway. In production, put tasks in private subnets behind a load balancer.

### Step 4.5: Call it

Save this as `call.sh`:

```bash
#!/bin/bash
tasks=$(aws ecs list-tasks --cluster dva-lab --service-name web \
  --query "taskArns[]" --output text)
running="tasks[?lastStatus=='RUNNING'] | [0]"
network=$(aws ecs describe-tasks --cluster dva-lab --tasks $tasks --output text \
  --query "$running.attachments[0].details[?name=='networkInterfaceId'].value | [0]")
address=$(aws ec2 describe-network-interfaces --network-interface-ids "$network" \
  --query "NetworkInterfaces[0].Association.PublicIp" --output text)
curl -s -w ' [%{http_code}]\n' -X "$1" "http://$address:8080$2"
```

Call the app:

```bash
chmod +x call.sh
./call.sh GET /
```

Read its log:

```bash
aws logs tail /ecs/dva-lab-web --since 10m --format short
```

- [ ] The app answers from AWS, and its log is in CloudWatch
- [ ] You can explain the four terms in the table

> **For the exam:** Fargate always uses the network mode `awsvpc`: each task has its own network interface and security group.

## Level 5: Permissions for your code

**Goal:** see the difference between the two roles.

Try to count a visit:

```bash
./call.sh POST /visits
```

Read the log:

```bash
aws logs tail /ecs/dva-lab-web --since 5m --format short
```

The app gets a `500`, and the log says who was refused: `assumed-role/dva-lab-web-task-role`. The container runs well, because the **execution** role did its work. The **task** role can't write to the table. Give it exactly that:

```bash
cat > task-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "dynamodb:UpdateItem",
      "Resource": "arn:aws:dynamodb:${AWS_REGION}:${ACCOUNT_ID}:table/dva-lab-visits"
    }
  ]
}
EOF
```

Attach it to the task role, and give IAM a few seconds to apply it:

```bash
aws iam put-role-policy --role-name dva-lab-web-task-role \
  --policy-name count-visits --policy-document file://task-policy.json
sleep 15
```

Count a visit:

```bash
./call.sh POST /visits
```

Count another one:

```bash
./call.sh POST /visits
```

You changed neither the image nor the task. The SDK gets temporary credentials for the task role from an address inside the task, and renews them by itself.

| What happens | Role to check |
| --- | --- |
| The task never starts: it can't pull the image or fetch a secret | Execution role |
| The app runs, but its AWS calls get `AccessDenied` | Task role |

- [ ] The visits are counted
- [ ] You can say which role your code uses

## Level 6: Give it a secret

**Goal:** pass a secret to the app, and find out why a task doesn't start.

### Step 6.1: Store it, and point to it

Store a random key, encrypted:

```bash
aws ssm put-parameter --name /dva-lab/web-key --type SecureString \
  --value "$(openssl rand -hex 16)" --query Version
```

Add the key's ARN to `lab.env`, and load it:

```bash
cat >> lab.env <<'EOF'
export SECRETS='{"name": "API_KEY", "valueFrom": "arn:aws:ssm:'$AWS_REGION':'$ACCOUNT_ID':parameter/dva-lab/web-key"}'
EOF
source lab.env
```

Register a new revision that points to it:

```bash
./register.sh 1
```

`secrets` contains only the **ARN**. The value isn't in the image, and not in the task definition, which many people can read. With `environment` it would be.

### Step 6.2: Test the revision with one task

Before you change the service, start a single task with the new revision:

```bash
TASK=$(aws ecs run-task --cluster dva-lab --task-definition dva-lab-web \
  --launch-type FARGATE --query "tasks[0].taskArn" --output text \
  --network-configuration "awsvpcConfiguration={subnets=[$SUBNETS],securityGroups=[$GROUP_ID],assignPublicIp=ENABLED}")
```

Wait until the task stops:

```bash
aws ecs wait tasks-stopped --cluster dva-lab --tasks "$TASK"
```

Ask why it stopped:

```bash
aws ecs describe-tasks --cluster dva-lab --tasks "$TASK" --query "tasks[0].stoppedReason"
```

The task stops with **`ResourceInitializationError`**. The reason names the missing permission: `ssm:GetParameters`. ECS fetches the secret **before** the app starts, so this is the execution role's job. `stoppedReason` is the first thing to read when a task doesn't start. ECS keeps it for about an hour.

### Step 6.3: Correct it, and update the service

Write a policy that allows reading this one parameter:

```bash
cat > execution-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "ssm:GetParameters",
      "Resource": "arn:aws:ssm:${AWS_REGION}:${ACCOUNT_ID}:parameter/dva-lab/web-key"
    }
  ]
}
EOF
```

Attach it to the execution role, and give IAM a few seconds to apply it:

```bash
aws iam put-role-policy --role-name dva-lab-web-execution-role \
  --policy-name read-key --policy-document file://execution-policy.json
sleep 15
```

Update the service to the new revision:

```bash
aws ecs update-service --cluster dva-lab --service web \
  --task-definition dva-lab-web --query service.status
```

Wait until the service is stable:

```bash
aws ecs wait services-stable --cluster dva-lab --services web
```

Call the app:

```bash
./call.sh GET /
```

The answer now says `"key": "set"`. The app reads it from an environment variable and knows nothing about Parameter Store. If you encrypt the parameter with your own KMS key, the execution role also needs `kms:Decrypt`.

- [ ] You found the reason why a task stopped
- [ ] The secret isn't in the image or the task definition

> **For the exam:** a secret is read **when the task starts**. After it changes, start new tasks with `aws ecs update-service --force-new-deployment`.

## Level 7: Release, and roll back

**Goal:** bring out version 2, and survive a broken version 3.

### Step 7.1: A good release

Build version 2:

```bash
docker build --platform "$PLATFORM" --provenance=false \
  --build-arg VERSION=2 -t "$REGISTRY/dva-lab-web:2" .
```

Push it:

```bash
docker push "$REGISTRY/dva-lab-web:2"
```

Register a revision for it:

```bash
./register.sh 2
```

Update the service:

```bash
aws ecs update-service --cluster dva-lab --service web \
  --task-definition dva-lab-web --query "service.deployments[].status"
```

Wait until the service is stable:

```bash
aws ecs wait services-stable --cluster dva-lab --services web
```

Call the app:

```bash
./call.sh GET /
```

This is a **rolling update**. For a moment there are two deployments. With a minimum of 100% and a maximum of 200%, ECS starts the new task first, and stops the old one when the new one runs.

### Step 7.2: A broken release

Version 3 was never pushed:

```bash
./register.sh 3
```

Update the service all the same:

```bash
aws ecs update-service --cluster dva-lab --service web \
  --task-definition dva-lab-web --query "service.deployments[].status"
```

Call the app after half a minute:

```bash
sleep 30
./call.sh GET /
```

Wait four more minutes, then read what the service reports:

```bash
sleep 240
aws ecs describe-services --cluster dva-lab --services web \
  --query "services[0].[taskDefinition, events[0:3].message]"
```

Ask why the tasks stopped:

```bash
aws ecs describe-tasks --cluster dva-lab --output text \
  --query "tasks[].[taskDefinitionArn, stoppedReason]" \
  --tasks $(aws ecs list-tasks --cluster dva-lab --service-name web \
  --desired-status STOPPED --query "taskArns[]" --output text)
```

Call the app again:

```bash
./call.sh GET /
```

The tasks of the newest revision fail with **`CannotPullContainerError`**. Version 2 keeps answering the whole time, because ECS doesn't stop the old task before a new one is healthy. After three failed tasks, the **deployment circuit breaker** gives up and goes back to the last revision that worked. If you still see the new revision, wait a few more minutes: ECS pauses longer after each failure.

| Strategy | What it does | Choose it for |
| --- | --- | --- |
| Rolling | Replaces tasks step by step | The simple default |
| Blue/green | Starts the new version beside the old one, then moves all traffic | Tests before the switch, and a fast way back |
| Canary | Sends a small part of the traffic first, then the rest | Little risk with real users |
| Linear | Moves the traffic in equal steps | A slow, steady change |

- [ ] The app answered while the release was failing
- [ ] The service went back to version 2 by itself

> **For the exam:** with 4 tasks, a minimum of 50% and a maximum of 200%, ECS keeps at least 2 and runs at most 8 during an update.

## Level 8: Scale, heal, and choose

**Goal:** run more copies, lose one, and know when to use something else.

### Step 8.1: Three tasks, and an accident

Ask for three tasks:

```bash
aws ecs update-service --cluster dva-lab --service web --desired-count 3 \
  --query service.desiredCount
```

Wait until they run:

```bash
aws ecs wait services-stable --cluster dva-lab --services web
```

Choose one task, and save its ARN. This prints nothing:

```bash
VICTIM=$(aws ecs list-tasks --cluster dva-lab --service-name web \
  --query "taskArns[0]" --output text)
```

Stop that task:

```bash
aws ecs stop-task --cluster dva-lab --task "$VICTIM" --query task.desiredStatus
```

Wait a minute, then count the tasks:

```bash
sleep 60
aws ecs describe-services --cluster dva-lab --services web \
  --query "services[0].[desiredCount, runningCount]" --output text
```

You stopped one task, and soon there are three again. The service compares what you **want** with what **runs**, all the time.

### Step 8.2: Scale automatically

Set the smallest and the largest number of tasks:

```bash
aws application-autoscaling register-scalable-target --service-namespace ecs \
  --resource-id service/dva-lab/web --scalable-dimension ecs:service:DesiredCount \
  --min-capacity 1 --max-capacity 3
```

Add the scaling policy:

```bash
aws application-autoscaling put-scaling-policy --service-namespace ecs \
  --resource-id service/dva-lab/web --scalable-dimension ecs:service:DesiredCount \
  --policy-name cpu --policy-type TargetTrackingScaling --query "Alarms[].AlarmName" \
  --target-tracking-scaling-policy-configuration \
  "TargetValue=50,PredefinedMetricSpecification={PredefinedMetricType=ECSServiceAverageCPUUtilization}"
```

Go back to one task:

```bash
aws ecs update-service --cluster dva-lab --service web --desired-count 1 \
  --query service.desiredCount
```

This is **target tracking**: ECS adds tasks when the average CPU use is above 50%, and removes them when it is well below. The limits are 1 and 3.

### Step 8.3: Choose the right place for your code

| You have | Choose |
| --- | --- |
| Short work after an event, up to 30 minutes | AWS Lambda. It also runs container images of up to 10 GB. |
| A web service or a long job in a container, without servers | ECS on Fargate |
| Containers that need a special instance type, or full control of the host | ECS on EC2 |
| A team that already uses Kubernetes | Amazon EKS |
| A container that should become a public website with few decisions | ECS Express Mode, which creates the service and its load balancer |

AWS App Runner, which older courses mention, is **closed to new customers**.

- [ ] ECS replaced the task that you stopped
- [ ] You can say when Lambda is the better choice

## Level 9: Rebuild it with CloudFormation

**Goal:** describe roles, network, table, task and service in one file.

Save this as `template.yaml`:

```yaml
AWSTemplateFormatVersion: "2010-09-09"
Description: DVA lab - a web app on Fargate

Parameters:
  Image:
    Type: String
  Cpu:
    Type: String
    AllowedValues: [ARM64, X86_64]
  Vpc:
    Type: AWS::EC2::VPC::Id
  Subnets:
    Type: List<AWS::EC2::Subnet::Id>
  AllowedAddress:
    Type: String

Resources:
  Cluster:
    Type: AWS::ECS::Cluster

  Visits:
    Type: AWS::DynamoDB::Table
    Properties:
      BillingMode: PAY_PER_REQUEST
      AttributeDefinitions:
        - { AttributeName: page, AttributeType: S }
      KeySchema:
        - { AttributeName: page, KeyType: HASH }

  Logs:
    Type: AWS::Logs::LogGroup
    Properties:
      RetentionInDays: 1

  Firewall:
    Type: AWS::EC2::SecurityGroup
    Properties:
      GroupDescription: DVA lab
      VpcId: !Ref Vpc
      SecurityGroupIngress:
        - { IpProtocol: tcp, FromPort: 8080, ToPort: 8080, CidrIp: !Ref AllowedAddress }

  ExecutionRole:
    Type: AWS::IAM::Role
    Properties:
      AssumeRolePolicyDocument:
        Version: "2012-10-17"
        Statement:
          - Effect: Allow
            Principal: { Service: ecs-tasks.amazonaws.com }
            Action: sts:AssumeRole
      ManagedPolicyArns:
        - arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy

  TaskRole:
    Type: AWS::IAM::Role
    Properties:
      AssumeRolePolicyDocument:
        Version: "2012-10-17"
        Statement:
          - Effect: Allow
            Principal: { Service: ecs-tasks.amazonaws.com }
            Action: sts:AssumeRole
      Policies:
        - PolicyName: count-visits
          PolicyDocument:
            Version: "2012-10-17"
            Statement:
              - Effect: Allow
                Action: dynamodb:UpdateItem
                Resource: !GetAtt Visits.Arn

  Task:
    Type: AWS::ECS::TaskDefinition
    Properties:
      Family: dva-lab-stack
      RequiresCompatibilities: [FARGATE]
      NetworkMode: awsvpc
      RuntimePlatform:
        CpuArchitecture: !Ref Cpu
        OperatingSystemFamily: LINUX
      Cpu: "256"
      Memory: "512"
      ExecutionRoleArn: !GetAtt ExecutionRole.Arn
      TaskRoleArn: !GetAtt TaskRole.Arn
      ContainerDefinitions:
        - Name: web
          Image: !Ref Image
          PortMappings:
            - ContainerPort: 8080
          Environment:
            - { Name: AWS_REGION, Value: !Ref AWS::Region }
            - { Name: TABLE_NAME, Value: !Ref Visits }
          LogConfiguration:
            LogDriver: awslogs
            Options:
              awslogs-group: !Ref Logs
              awslogs-region: !Ref AWS::Region
              awslogs-stream-prefix: web

  Service:
    Type: AWS::ECS::Service
    Properties:
      Cluster: !Ref Cluster
      TaskDefinition: !Ref Task
      DesiredCount: 1
      LaunchType: FARGATE
      DeploymentConfiguration:
        MinimumHealthyPercent: 100
        MaximumPercent: 200
        DeploymentCircuitBreaker: { Enable: true, Rollback: true }
      NetworkConfiguration:
        AwsvpcConfiguration:
          AssignPublicIp: ENABLED
          Subnets: !Ref Subnets
          SecurityGroups: [!GetAtt Firewall.GroupId]

Outputs:
  Cluster:
    Value: !Ref Cluster
```

Load the settings:

```bash
source lab.env
```

Check the template for mistakes:

```bash
aws cloudformation validate-template --template-body file://template.yaml \
  --query "Parameters[].ParameterKey"
```

Deploy the stack:

```bash
aws cloudformation deploy --stack-name dva-lab-containers \
  --template-file template.yaml --capabilities CAPABILITY_IAM \
  --parameter-overrides "Image=$REGISTRY/dva-lab-web:2" "Cpu=$CPU" "Vpc=$VPC_ID" \
  "Subnets=$SUBNETS" "AllowedAddress=$(curl -s https://checkip.amazonaws.com)/32"
```

List what it created:

```bash
aws cloudformation list-stack-resources --stack-name dva-lab-containers \
  --query "StackResourceSummaries[].ResourceType"
```

To release a new version, push an image with a new tag and deploy again with another `Image`. CloudFormation registers a new revision and updates the service. This second service also costs about US$0.02 an hour, until you clean up.

- [ ] The stack is created
- [ ] You know which parameter to change for a new version

## When something goes wrong

| What you see | Likely cause | What to do |
| --- | --- | --- |
| `Cannot connect to the Docker daemon` | Docker isn't running | Start Docker Desktop |
| `no basic auth credentials` or `authorization token has expired` | You aren't signed in to ECR | Run `get-login-password` again |
| `tag … already exists … cannot be overwritten` | Tags are immutable | Use a new tag |
| `exec format error` in the log | The image is for another processor | Build with the right `--platform`, and set `cpuArchitecture` |
| `CannotPullContainerError` | A wrong tag, no way to reach ECR, or the execution role | Check the image, the public address or NAT, then the role |
| `ResourceInitializationError` | ECS can't fetch a secret, or reach the service | Check the execution role, then the network |
| `AccessDeniedException` in the app's log | The task role lacks a permission | Extend the **task** role |
| `OutOfMemoryError`, or exit code 137 | The container used more memory than allowed | Raise `memory`, or fix the leak |
| The request hangs | The security group doesn't allow your address | Your address may have changed. Add the new one. |
| `Unable to assume the service linked role` | ECS is new in this account | Wait a minute, and run the command again |

## Clean up

Run this from the `~/dva-container-lab` folder. It deletes only what the lab created. If you skipped a level, ignore the "not found" messages for it.

### Step 1: Delete the stack and the service

```bash
source lab.env
aws cloudformation delete-stack --stack-name dva-lab-containers
aws cloudformation wait stack-delete-complete --stack-name dva-lab-containers
aws application-autoscaling deregister-scalable-target --service-namespace ecs \
  --resource-id service/dva-lab/web --scalable-dimension ecs:service:DesiredCount
aws ecs delete-service --cluster dva-lab --service web --force --query service.status
aws ecs wait services-inactive --cluster dva-lab --services web
sleep 60
aws ecs delete-cluster --cluster dva-lab --query cluster.status
```

### Step 2: Delete the rest

```bash
for family in dva-lab-web dva-lab-stack; do
  for definition in $(aws ecs list-task-definitions --family-prefix "$family" \
    --query "taskDefinitionArns[]" --output text); do
    aws ecs deregister-task-definition --task-definition "$definition" \
      --query taskDefinition.status --output text
  done
done
aws ecr delete-repository --repository-name dva-lab-web --force --query repository.repositoryName
aws logs delete-log-group --log-group-name /ecs/dva-lab-web
aws dynamodb delete-table --table-name dva-lab-visits --query TableDescription.TableName
aws ssm delete-parameter --name /dva-lab/web-key
aws ec2 delete-security-group --group-id "$GROUP_ID" --query Return
aws iam delete-role-policy --role-name dva-lab-web-task-role --policy-name count-visits
aws iam delete-role-policy --role-name dva-lab-web-execution-role --policy-name read-key
aws iam detach-role-policy --role-name dva-lab-web-execution-role \
  --policy-arn arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy
for name in task execution; do
  aws iam delete-role --role-name "dva-lab-web-$name-role"
done
docker rmi --force dva-lab-web:1 "$REGISTRY/dva-lab-web:1" "$REGISTRY/dva-lab-web:2"
```

### Step 3: Check that nothing is left

```bash
aws ecs describe-clusters --clusters dva-lab \
  --query "clusters[?status=='ACTIVE'].clusterName"
aws ecr describe-repositories \
  --query "repositories[?starts_with(repositoryName, 'dva-lab')].repositoryName"
aws dynamodb list-tables --query "TableNames[?starts_with(@, 'dva-lab')]"
aws iam list-roles --query "Roles[?starts_with(RoleName, 'dva-lab')].RoleName"
rm lab.env
```

All four should come back empty, unless you still have resources from another lab. The first one matters most, because running tasks cost money.

- [ ] No lab clusters, repositories, tables or roles are left

## Flashcards

- What is the task execution role for? :: ECS uses it to pull the image, write logs and fetch secrets.
- What is the task role for? :: Your code in the container uses it to call AWS.
- Why use two stages in a Dockerfile? :: Build tools stay out of the final image, so it is smaller and safer.
- What does an immutable tag prevent? :: Pushing another image with the same tag.
- How long does an ECR login last? :: 12 hours.
- Which network mode does Fargate use? :: `awsvpc`: each task has its own network interface.
- Where do you read why a task stopped? :: In `stoppedReason`, from `aws ecs describe-tasks`.
- When does a container get the value of a secret? :: When the task starts. After a change, start new tasks.
- What does the deployment circuit breaker do? :: It stops a deployment whose tasks keep failing, and can roll back.
- What does an ECS service do? :: It keeps the wanted number of tasks running, and replaces failed ones.
- Which signal does ECS send before it kills a container? :: `SIGTERM`, 30 seconds earlier by default.
- How do you change a task definition? :: You can't. You register a new revision and update the service.

## Sources

- [Task IAM role](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/task-iam-roles.html)
- [Task execution IAM role](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/task_execution_IAM_role.html)
- [Fargate CPU and memory](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/fargate-tasks-services.html)
- [Secrets in environment variables](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/specifying-sensitive-data.html)
- [Deployment circuit breaker](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/deployment-circuit-breaker.html)
- [Stopped task errors](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/stopped-task-error-codes.html)
- [Amazon ECS Express Mode](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/express-service-overview.html)
- [Immutable image tags](https://docs.aws.amazon.com/AmazonECR/latest/userguide/image-tag-mutability.html)
- [ECR lifecycle policies](https://docs.aws.amazon.com/AmazonECR/latest/userguide/LifecyclePolicies.html)
- [Lambda container images](https://docs.aws.amazon.com/lambda/latest/dg/images-create.html)
- [Dockerfile best practices](https://docs.docker.com/build/building/best-practices/)
- [AWS Fargate pricing](https://aws.amazon.com/fargate/pricing/)

## Question 1

**Domain:** Security
**Topic:** Task role and execution role

A containerised application on Amazon ECS with AWS Fargate starts normally. When it writes to an Amazon S3 bucket, it gets `AccessDenied`.

What should the developer do?

- A. Add `s3:PutObject` to the task execution role
- B. Add `s3:PutObject` to the role of the EC2 instances in the cluster
- C. Store an access key in the image as an environment variable
- D. Add `s3:PutObject` to the task role

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** The code in a container uses the task role. The execution role is for ECS, to pull images, write logs and fetch secrets. Fargate has no instances of yours. Keys in an image can be read by everybody who can pull it.

</details>

## Question 2

**Domain:** Testing and Deployment
**Topic:** Deployment circuit breaker

After each faulty release, an ECS service keeps starting tasks that fail, until somebody notices. The team uses rolling updates, and wants the service to return to the last working version by itself.

Which solution needs the least effort?

- A. Turn on the deployment circuit breaker with rollback
- B. Set `minimumHealthyPercent` to 0
- C. Write a Lambda function that checks the service each minute and updates it
- D. Use the image tag `latest` for every release

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The circuit breaker counts failed tasks, stops the deployment and goes back to the last completed one. A minimum of 0% allows ECS to stop all old tasks, which makes an outage more likely. A function of your own is more work. With `latest`, nobody knows which version is the last good one.

</details>

## Question 3

**Domain:** Troubleshooting and Optimization
**Topic:** Tasks that don't start

A new revision of a Fargate task definition takes a database password from AWS Secrets Manager through `secrets`. Its tasks stop with `ResourceInitializationError`, and the message contains `AccessDeniedException`. The application's log is empty.

What is the most likely cause?

- A. The application doesn't read the environment variable
- B. The execution role can't read the secret
- C. The task role can't read the secret
- D. The container has too little memory

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** ECS fetches the secret with the execution role before the container starts, so the log is empty. The task role would matter only if the code itself called Secrets Manager. An app that ignores the variable would still start. Too little memory gives `OutOfMemoryError` or exit code 137.

</details>

## Question 4

**Domain:** Testing and Deployment
**Topic:** Amazon ECR

A team wants to be sure that the image tested as `web:1.4` is exactly the image that runs in production. In the past, a developer pushed another image with the same tag.

What should the team do?

- A. Turn on scan on push for the repository
- B. Add a lifecycle policy that keeps the newest image
- C. Turn on tag immutability for the repository
- D. Give the production cluster its own execution role

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** With immutable tags, ECR refuses a second image with the same tag. Using the image's digest in the task definition would also work. Scanning looks for vulnerabilities, and a lifecycle policy removes old images. A separate role doesn't change what the tag points to.

</details>

## Question 5

**Domain:** Development with AWS Services
**Topic:** Dockerfiles

A developer's image for a Node.js service is 1.6 GB. It contains compilers and test tools, and the application runs as root.

Which TWO changes improve it? (Select TWO.)

- A. Delete the compilers in a last `RUN` step
- B. Use a multi-stage build, and copy only the result into a slim base image
- C. Store the image in a public repository
- D. Raise the memory in the task definition
- E. Add a `USER` instruction with a user other than root

<details>
<summary>Answer</summary>

**Answer:** B, E

**Explanation:** A multi-stage build leaves the tools behind in an earlier stage. A normal user limits the damage if the app is attacked. Files deleted in a later step still exist in the earlier layer, so the image doesn't get smaller. The type of repository and the task's memory change nothing about the image.

</details>
