# Container ল্যাব: শূন্য থেকে অ্যাডভান্সড

**Domains:** Testing and Deployment, Development with AWS Services, Security, Troubleshooting and Optimization

এই ল্যাবে একটি ছোট web app-কে container-এ ভরবেন, Amazon ECR-এ রাখবেন, আর AWS Fargate দিয়ে Amazon ECS-এ চালাবেন, কোনো server সামলানো ছাড়াই। এরপর তাকে permission ও একটি secret দেবেন, নতুন version ছাড়বেন, ইচ্ছে করে একটি release নষ্ট করবেন, আর দেখবেন ECS কীভাবে নিজেই আগের version-এ ফিরে যায়। App-টি আছে **Python, Node.js ও Rust**-এ, আপনার পছন্দেরটি বেছে নিন।

```flow
**লেভেল 1 থেকে 3:** image বানানো, ভেতরে দেখা ও জমা রাখা
**লেভেল 4 থেকে 6:** Fargate-এ চালানো, সঙ্গে role ও secret
**লেভেল 7 থেকে 8:** release, rollback, scale ও বদলি
**লেভেল 9:** সবকিছু একটি template-এ
```

## Objectives

- [ ] একাধিক stage-এর একটি Dockerfile লেখা, আর image চালানো
- [ ] Amazon ECR-এ image push করা, এমন tag দিয়ে যা বদলানো যায় না
- [ ] Task definition, task, service ও cluster ব্যাখ্যা করা
- [ ] Task role ও task execution role আলাদা করে চেনা
- [ ] Image-এ না লিখে container-কে একটি secret দেওয়া
- [ ] নতুন version ছাড়া, আর circuit breaker দিয়ে খারাপ version ফিরিয়ে নেওয়া
- [ ] একটি task কেন থেমেছে, খুঁজে বের করা

## লেভেল 0: প্রস্তুতি

### যা যা লাগবে

- শেখার জন্য আলাদা একটি AWS account। যে account-এ আসল system চলে, সেটি কখনো নয়।
- এমন একটি IAM identity, যা ECS, ECR, DynamoDB, Parameter Store, EC2 security group, IAM role ও log পরিচালনা করতে পারে। Root user ব্যবহার করবেন না।
- আপনার Region-এ একটি default VPC। নতুন account-এ এটি থাকে।
- [Docker Desktop](https://docs.docker.com/get-started/get-docker/) বা অন্য কোনো Docker engine, আর সেটি চালু থাকতে হবে
- AWS CLI version 2, `curl`, এবং bash বা zsh চলে এমন terminal। Windows-এ WSL ব্যবহার করুন।

> যেকোনো code block-এর ওপরের ট্যাব থেকে **আপনার ভাষা বেছে নিন**: Python, Node.js বা Rust। Code বদলায়, command একই থাকে। ভাষাটি আলাদা করে install করতে হবে না, কারণ সেটি image-এর ভেতরেই থাকে।

> **খরচ:** Singapore-তে public address-সহ একটি ছোট Fargate task-এর খরচ ঘণ্টায় প্রায় US$0.02। ল্যাবে বেশির ভাগ সময় একটি task চলে, আর কয়েক মিনিটের জন্য তিনটি। **Service না মোছা পর্যন্ত task-এর খরচ চলতেই থাকে**, তাই একই দিনে পরিষ্কার করুন। এখানে load balancer বা NAT gateway নেই, কারণ দুটিরই ঘণ্টা হিসেবে খরচ হয়।

### ধাপ 0.1: একটি folder ও একটি settings file তৈরি করুন

```bash
mkdir -p ~/dva-container-lab
cd ~/dva-container-lab
docker --version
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

Settings load করুন:

```bash
source lab.env
```

কোন account ও identity ব্যবহার করছেন, দেখে নিন:

```bash
aws sts get-caller-identity
```

Processor-এর ধরন দেখুন:

```bash
echo "$CPU"
```

ARN-এর শেষে `:root` থাকলে থামুন এবং অন্য identity ব্যবহার করুন। শেষ লাইনটি গুরুত্বপূর্ণ: একটি image **এক ধরনের processor**-এর জন্য বানানো হয়। এই ল্যাবে সব জায়গায় আপনার computer-এর ধরনটিই ব্যবহার হয়।

> **প্রতিবার নতুন terminal খুললে** `cd ~/dva-container-lab`, তারপর `source lab.env` চালান।

- [ ] Docker সাড়া দেয়, আর command-টি প্রত্যাশিত account দেখাচ্ছে

## লেভেল 1: আপনার প্রথম image

**লক্ষ্য:** নিজের computer-এ container-এর ভেতরে app চালানো।

### ধাপ 1.1: App লিখুন

এটি তিনটি request-এর উত্তর দেয়: `GET /`-এ একটি শুভেচ্ছা, যাচাইয়ের জন্য `GET /health`, আর `POST /visits`, যা DynamoDB-তে visit গোনে।

::: python
এটি `app.py` নামে সেভ করুন:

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

এটি `requirements.txt` নামে সেভ করুন:

```text
boto3>=1.40,<2
```

এটি `Dockerfile` নামে সেভ করুন:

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
এটি `app.mjs` নামে সেভ করুন:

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

এটি `package.json` নামে সেভ করুন:

```json
{
  "name": "dva-container-lab",
  "private": true,
  "type": "module",
  "dependencies": { "@aws-sdk/client-dynamodb": "^3.900.0" }
}
```

এটি `Dockerfile` নামে সেভ করুন:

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

আসল project-এ `package-lock.json`-ও কপি করুন এবং `npm ci` ব্যবহার করুন, যাতে প্রতিটি build-এ একই version install হয়।
:::

::: rust
এটি `Cargo.toml` নামে সেভ করুন:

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

এটি `src/main.rs` নামে সেভ করুন:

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

এটি `Dockerfile` নামে সেভ করুন:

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

প্রথম build-এ কয়েক মিনিট লাগে, কারণ Docker প্রতিটি dependency compile করে। আসল project-এ `Cargo.lock`-ও কপি করুন এবং `--locked` দিয়ে build করুন, যাতে প্রতিটি build-এ একই version ব্যবহার হয়।
:::

এটি `.dockerignore` নামে সেভ করুন:

```text
.git
lab.env
node_modules
target
```

- **দুটি stage:** প্রথমটি install বা compile করে, দ্বিতীয়টি শুধু ফলটুকু নেয়। Compiler ও download tool শেষ image-এ থাকে না।
- **Code-এর আগে dependency:** যে ভাষায় সম্ভব, সেখানে dependency file একই থাকলে Docker ধীর install layer-টি আবার ব্যবহার করে।
- **`USER`:** app root হিসেবে চলে না।
- **`.dockerignore`** আপনার setting ও local file image-এর বাইরে রাখে।

### ধাপ 1.2: Build করুন ও চালান

Image build করুন:

```bash
docker build --platform "$PLATFORM" --provenance=false \
  --build-arg VERSION=1 -t dva-lab-web:1 .
```

সেটি থেকে একটি container চালু করুন:

```bash
docker run -d --name dva-lab-web -p 8080:8080 -e AWS_REGION dva-lab-web:1
```

একটু সময় দিন, তারপর app-টি call করুন:

```bash
sleep 3
curl -s http://localhost:8080/
echo
```

Health check call করুন:

```bash
curl -s http://localhost:8080/health
echo
```

Container-এর log পড়ুন:

```bash
docker logs dva-lab-web
```

`-p 8080:8080` আপনার computer-এর port 8080-কে container-এর port 8080-এর সঙ্গে যুক্ত করে, আর `-e AWS_REGION` আপনার Region জানিয়ে দেয়। `--provenance=false` push করা image-কে সরল রাখে: একটি image, বাড়তি কোনো record ছাড়া, যা কিছু AWS feature পড়তে পারে না।

- [ ] শুভেচ্ছা ও version 1 দেখতে পাচ্ছেন
- [ ] Dockerfile-এ দুটি `FROM` লাইন কেন, ব্যাখ্যা করতে পারেন

## লেভেল 2: ভেতরে দেখুন

**লক্ষ্য:** আসল image-এ যে তিনটি জিনিস প্রায়ই ভুল হয়, সেগুলো যাচাই করা।

Container-এ কোন user চলে, দেখুন:

```bash
docker run --rm --entrypoint id dva-lab-web:1
```

যেসব command দিয়ে image তৈরি হয়েছে, সেগুলো দেখুন:

```bash
docker history --no-trunc --format '{{.CreatedBy}}' dva-lab-web:1
```

Container থামান, তারপর এর log পড়ুন:

```bash
docker stop dva-lab-web
docker logs dva-lab-web
```

Container-টি মুছুন:

```bash
docker rm dva-lab-web
```

1. **App কে চালায়?** `id` একজন সাধারণ user দেখায়, `root` নয়।
2. **অন্যরা কী পড়তে পারে?** `docker history` প্রতিটি ধাপ এবং প্রতিটি `ENV` ও `ARG` দেখায়। সেখানে password থাকলে image pull করতে পারে এমন যে কেউ তা পড়তে পারে, পরের কোনো ধাপে মুছে ফেললেও।
3. **এটি কি ভদ্রভাবে থামে?** Log-এর শেষে আছে `stopping`। `docker stop` `SIGTERM` পাঠায় এবং container বন্ধ করে দেওয়ার আগে 10 সেকেন্ড অপেক্ষা করে। ECS-ও তাই করে, default-এ 30 সেকেন্ড অপেক্ষা করে। চলমান request শেষ করতে এই সময়টুকু কাজে লাগান।

- [ ] App root হিসেবে চলে না
- [ ] Log-এ `stopping` আছে

> **পরীক্ষার জন্য:** bracket-সহ `CMD ["python", "app.py"]` লিখুন, `CMD python app.py` নয়। Bracket না থাকলে একটি shell আপনার app চালু করে, আর সেটি `SIGTERM` app-কে না-ও পৌঁছে দিতে পারে।

## লেভেল 3: Amazon ECR-এ রাখুন

**লক্ষ্য:** image একটি private repository-তে push করা।

### ধাপ 3.1: Repository তৈরি করে push করুন

Repository তৈরি করুন:

```bash
aws ecr create-repository --repository-name dva-lab-web \
  --image-tag-mutability IMMUTABLE \
  --image-scanning-configuration scanOnPush=true --query repository.repositoryUri
```

Registry-তে sign in করুন:

```bash
aws ecr get-login-password | docker login --username AWS --password-stdin "$REGISTRY"
```

Registry-র address দিয়ে image-এ tag দিন:

```bash
docker tag dva-lab-web:1 "$REGISTRY/dva-lab-web:1"
```

Push করুন:

```bash
docker push "$REGISTRY/dva-lab-web:1"
```

ECR-এ image-টি দেখুন:

```bash
aws ecr describe-images --repository-name dva-lab-web \
  --query "imageDetails[].[imageTags[0], imageDigest]" --output text
```

ক্রমটি মনে রাখার মতো: repository তৈরি, sign in, registry-র address দিয়ে tag, তারপর push। Username সবসময় `AWS`, আর password 12 ঘণ্টা কাজ করে। Console একটি repository-র নিজস্ব scan setting-কে deprecated বলে চিহ্নিত করে: নতুন project-এ বরং পুরো registry-র জন্য scan ঠিক করুন।

### ধাপ 3.2: একটি tag বদলানোর চেষ্টা করুন

একই tag দিয়ে আরেকটি image build করুন:

```bash
docker build --platform "$PLATFORM" --provenance=false \
  --build-arg VERSION=other -t "$REGISTRY/dva-lab-web:1" .
```

সেটি push করার চেষ্টা করুন:

```bash
docker push "$REGISTRY/dva-lab-web:1"
```

Push ফিরিয়ে দেওয়া হয়, কারণ `1` tag আগে থেকেই আছে, আর tag-গুলো **immutable**। Version 1 হিসেবে যা test করেছেন, version 1 হিসেবে তা-ই চলে। `latest`-এর মতো tag সেই নিশ্চয়তা দিতে পারে না।

### ধাপ 3.3: পুরোনো image নিজে নিজে মুছতে দিন

এটি `lifecycle.json` নামে সেভ করুন:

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

- [ ] Image ECR-এ আছে, আর তার tag বদলানো যায় না

> **পরীক্ষার জন্য:** `denied: Your authorization token has expired` মানে আবার `get-login-password` চালান। Basic scanning operating system-এর package যাচাই করে। Enhanced scanning Amazon Inspector ব্যবহার করে, আর ভাষার package-ও যাচাই করে।

## লেভেল 4: Fargate-এ চালান

**লক্ষ্য:** নিজের কোনো server ছাড়া app-টি AWS-এ চালানো।

| শব্দ | অর্থ |
| --- | --- |
| Task definition | রেসিপি: image, CPU, memory, port, role ও setting। প্রতিটি বদলে একটি নতুন **revision** হয়। |
| Task | রেসিপির একটি চলমান কপি |
| Service | যতগুলো task চান, ততগুলো চালু রাখে |
| Cluster | কিছু service ও task-এর একটি দল |

### ধাপ 4.1: দুটি role

ECS task-এর জন্য একটি trust policy লিখুন:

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

সেটি দিয়ে দুটি role-ই তৈরি করুন:

```bash
for name in task execution; do
  aws iam create-role --role-name "dva-lab-web-$name-role" \
    --assume-role-policy-document file://trust.json --query Role.Arn
done
```

Execution role-কে তার সাধারণ permission-গুলো দিন:

```bash
aws iam attach-role-policy --role-name dva-lab-web-execution-role \
  --policy-arn arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy
```

- **Execution role** হলো **ECS-এর** জন্য: এটি image pull করে, log লেখে ও secret আনে।
- **Task role** হলো **আপনার code-এর** জন্য। এর এখনো কোনো permission নেই।

### ধাপ 4.2: Network, একটি table ও একটি log group

আপনার default VPC খুঁজে নিন:

```bash
VPC_ID=$(aws ec2 describe-vpcs --filters Name=is-default,Values=true \
  --query "Vpcs[0].VpcId" --output text)
```

এর subnet-গুলো খুঁজে নিন:

```bash
SUBNETS=$(aws ec2 describe-subnets --filters "Name=vpc-id,Values=$VPC_ID" \
  --query "Subnets[].SubnetId" --output text | tr -s '[:space:]' ',' | sed 's/,$//')
```

একটি security group তৈরি করুন:

```bash
GROUP_ID=$(aws ec2 create-security-group --group-name dva-lab-web \
  --description "DVA lab" --vpc-id "$VPC_ID" --query GroupId --output text)
```

নিজের internet address বের করে সেভ করুন। এটি কিছু দেখাবে না:

```bash
MY_IP=$(curl -s https://checkip.amazonaws.com)
```

শুধু সেই address থেকেই app-এ পৌঁছাতে দিন:

```bash
aws ec2 authorize-security-group-ingress --group-id "$GROUP_ID" \
  --protocol tcp --port 8080 --cidr "$MY_IP/32" --query Return
```

মান তিনটি `lab.env`-এ রাখুন:

```bash
echo "export VPC_ID=$VPC_ID SUBNETS=$SUBNETS GROUP_ID=$GROUP_ID" >> lab.env
```

একটি log group তৈরি করুন:

```bash
aws logs create-log-group --log-group-name /ecs/dva-lab-web
```

Log এক দিন রাখতে বলুন:

```bash
aws logs put-retention-policy --log-group-name /ecs/dva-lab-web --retention-in-days 1
```

Table তৈরি করুন:

```bash
aws dynamodb create-table --table-name dva-lab-visits \
  --attribute-definitions AttributeName=page,AttributeType=S \
  --key-schema AttributeName=page,KeyType=HASH \
  --billing-mode PAY_PER_REQUEST --query TableDescription.TableName
```

### ধাপ 4.3: Task definition নিবন্ধন করুন

এটি `register.sh` নামে সেভ করুন:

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

Settings load করুন, আর script-টি চালানোর permission দিন:

```bash
source lab.env
chmod +x register.sh
```

Version 1-এর task definition register করুন:

```bash
./register.sh 1
```

`256` মানে একটি processor-এর চার ভাগের এক ভাগ। Fargate-এ CPU ও memory-র শুধু নির্দিষ্ট কিছু জোড়া চলে। 256-এর জন্য সেগুলো 512, 1,024 ও 2,048 MiB।

### ধাপ 4.4: Service তৈরি করুন

Cluster তৈরি করুন:

```bash
aws ecs create-cluster --cluster-name dva-lab --query cluster.status
```

নতুন role-গুলোর জন্য একটু অপেক্ষা করে service তৈরি করুন:

```bash
sleep 10
aws ecs create-service --cluster dva-lab --service-name web \
  --task-definition dva-lab-web --desired-count 1 --launch-type FARGATE \
  --network-configuration "awsvpcConfiguration={subnets=[$SUBNETS],securityGroups=[$GROUP_ID],assignPublicIp=ENABLED}" \
  --deployment-configuration "deploymentCircuitBreaker={enable=true,rollback=true},minimumHealthyPercent=100,maximumPercent=200" \
  --query service.status
```

Service স্থির হওয়া পর্যন্ত অপেক্ষা করুন:

```bash
aws ecs wait services-stable --cluster dva-lab --services web
```

Image pull করতে task-এর একটি public address লাগে, কারণ আমাদের subnet-গুলোতে NAT gateway নেই। আসল system-এ task-গুলো load balancer-এর পেছনে private subnet-এ রাখুন।

### ধাপ 4.5: Call করুন

এটি `call.sh` নামে সেভ করুন:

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

App-টি call করুন:

```bash
chmod +x call.sh
./call.sh GET /
```

এর log পড়ুন:

```bash
aws logs tail /ecs/dva-lab-web --since 10m --format short
```

- [ ] App AWS থেকে উত্তর দেয়, আর তার log CloudWatch-এ আছে
- [ ] Table-এর চারটি শব্দ ব্যাখ্যা করতে পারেন

> **পরীক্ষার জন্য:** Fargate সবসময় `awsvpc` network mode ব্যবহার করে: প্রতিটি task-এর নিজের network interface ও security group থাকে।

## লেভেল 5: আপনার code-এর permission

**লক্ষ্য:** দুটি role-এর পার্থক্য দেখা।

একটি visit গোনার চেষ্টা করুন:

```bash
./call.sh POST /visits
```

Log পড়ুন:

```bash
aws logs tail /ecs/dva-lab-web --since 5m --format short
```

App একটি `500` পায়, আর log বলে কাকে ফিরিয়ে দেওয়া হয়েছে: `assumed-role/dva-lab-web-task-role`। Container ঠিকই চলছে, কারণ **execution** role তার কাজ করেছে। **Task** role table-এ লিখতে পারে না। তাকে ঠিক এইটুকুই দিন:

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

Policy-টি task role-এ যোগ করুন, আর IAM-এ কার্যকর হতে কয়েক সেকেন্ড সময় দিন:

```bash
aws iam put-role-policy --role-name dva-lab-web-task-role \
  --policy-name count-visits --policy-document file://task-policy.json
sleep 15
```

একটি visit গুনুন:

```bash
./call.sh POST /visits
```

আরেকটি গুনুন:

```bash
./call.sh POST /visits
```

Image বা task, কোনোটিই বদলাননি। SDK task-এর ভেতরের একটি address থেকে task role-এর temporary credentials পায়, আর নিজেই সেগুলো নবায়ন করে।

| যা ঘটে | যে role দেখবেন |
| --- | --- |
| Task কখনো শুরু হয় না: image pull করতে বা secret আনতে পারে না | Execution role |
| App চলে, কিন্তু তার AWS call `AccessDenied` পায় | Task role |

- [ ] Visit গোনা হচ্ছে
- [ ] আপনার code কোন role ব্যবহার করে, বলতে পারেন

## লেভেল 6: একটি secret দিন

**লক্ষ্য:** app-কে একটি secret দেওয়া, আর একটি task কেন শুরু হয় না তা খুঁজে বের করা।

### ধাপ 6.1: সেভ করুন ও দেখিয়ে দিন

একটি random key encrypt করে রাখুন:

```bash
aws ssm put-parameter --name /dva-lab/web-key --type SecureString \
  --value "$(openssl rand -hex 16)" --query Version
```

Key-র ARN `lab.env`-এ যোগ করে load করুন:

```bash
cat >> lab.env <<'EOF'
export SECRETS='{"name": "API_KEY", "valueFrom": "arn:aws:ssm:'$AWS_REGION':'$ACCOUNT_ID':parameter/dva-lab/web-key"}'
EOF
source lab.env
```

সেটির দিকে point করে এমন নতুন revision register করুন:

```bash
./register.sh 1
```

`secrets`-এ শুধু **ARN** থাকে। মানটি image-এ নেই, task definition-এও নেই, যা অনেকেই পড়তে পারে। `environment` ব্যবহার করলে সেখানেই থাকত।

### ধাপ 6.2: একটি task দিয়ে revision পরীক্ষা করুন

Service বদলানোর আগে নতুন revision দিয়ে শুধু একটি task চালু করুন:

```bash
TASK=$(aws ecs run-task --cluster dva-lab --task-definition dva-lab-web \
  --launch-type FARGATE --query "tasks[0].taskArn" --output text \
  --network-configuration "awsvpcConfiguration={subnets=[$SUBNETS],securityGroups=[$GROUP_ID],assignPublicIp=ENABLED}")
```

Task থেমে যাওয়া পর্যন্ত অপেক্ষা করুন:

```bash
aws ecs wait tasks-stopped --cluster dva-lab --tasks "$TASK"
```

কেন থামল, দেখুন:

```bash
aws ecs describe-tasks --cluster dva-lab --tasks "$TASK" --query "tasks[0].stoppedReason"
```

Task-টি **`ResourceInitializationError`** দিয়ে থেমে যায়। কারণে সেই permission-এর নাম আছে যেটি নেই: `ssm:GetParameters`। App শুরু হওয়ার **আগেই** ECS secret আনে, তাই এটি execution role-এর কাজ। Task শুরু না হলে সবার আগে `stoppedReason` পড়ুন। ECS এটি প্রায় এক ঘণ্টা রাখে।

### ধাপ 6.3: ঠিক করুন ও service update করুন

শুধু এই parameter পড়ার permission দিয়ে একটি policy লিখুন:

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

Policy-টি execution role-এ যোগ করুন, আর IAM-এ কার্যকর হতে কয়েক সেকেন্ড সময় দিন:

```bash
aws iam put-role-policy --role-name dva-lab-web-execution-role \
  --policy-name read-key --policy-document file://execution-policy.json
sleep 15
```

Service-কে নতুন revision-এ update করুন:

```bash
aws ecs update-service --cluster dva-lab --service web \
  --task-definition dva-lab-web --query service.status
```

Service স্থির হওয়া পর্যন্ত অপেক্ষা করুন:

```bash
aws ecs wait services-stable --cluster dva-lab --services web
```

App-টি call করুন:

```bash
./call.sh GET /
```

এখন উত্তরে আসে `"key": "set"`। App এটি একটি environment variable থেকে পড়ে, Parameter Store সম্পর্কে কিছুই জানে না। Parameter-টি নিজের KMS key দিয়ে encrypt করলে execution role-এর `kms:Decrypt`-ও লাগে।

- [ ] একটি task কেন থেমেছে, তার কারণ খুঁজে পেয়েছেন
- [ ] Secret-টি image বা task definition-এ নেই

> **পরীক্ষার জন্য:** secret পড়া হয় **task শুরু হওয়ার সময়**। সেটি বদলালে `aws ecs update-service --force-new-deployment` দিয়ে নতুন task চালু করুন।

## লেভেল 7: Release ও rollback

**লক্ষ্য:** version 2 ছাড়া, আর ভাঙা version 3 সামলে নেওয়া।

### ধাপ 7.1: একটি ভালো release

Version 2 build করুন:

```bash
docker build --platform "$PLATFORM" --provenance=false \
  --build-arg VERSION=2 -t "$REGISTRY/dva-lab-web:2" .
```

Push করুন:

```bash
docker push "$REGISTRY/dva-lab-web:2"
```

এর জন্য একটি revision register করুন:

```bash
./register.sh 2
```

Service update করুন:

```bash
aws ecs update-service --cluster dva-lab --service web \
  --task-definition dva-lab-web --query "service.deployments[].status"
```

Service স্থির হওয়া পর্যন্ত অপেক্ষা করুন:

```bash
aws ecs wait services-stable --cluster dva-lab --services web
```

App-টি call করুন:

```bash
./call.sh GET /
```

এটি **rolling update**। কিছুক্ষণের জন্য দুটি deployment থাকে। সর্বনিম্ন 100% ও সর্বোচ্চ 200% থাকায় ECS আগে নতুন task চালু করে, আর সেটি চললে পুরোনোটি থামায়।

### ধাপ 7.2: একটি ভাঙা release

Version 3 কখনো push করা হয়নি:

```bash
./register.sh 3
```

তবু service update করুন:

```bash
aws ecs update-service --cluster dva-lab --service web \
  --task-definition dva-lab-web --query "service.deployments[].status"
```

30 সেকেন্ড পরে app-টি call করুন:

```bash
sleep 30
./call.sh GET /
```

আরও 4 মিনিট অপেক্ষা করুন, তারপর service কী জানায়, পড়ুন:

```bash
sleep 240
aws ecs describe-services --cluster dva-lab --services web \
  --query "services[0].[taskDefinition, events[0:3].message]"
```

Task-গুলো কেন থামল, দেখুন:

```bash
aws ecs describe-tasks --cluster dva-lab --output text \
  --query "tasks[].[taskDefinitionArn, stoppedReason]" \
  --tasks $(aws ecs list-tasks --cluster dva-lab --service-name web \
  --desired-status STOPPED --query "taskArns[]" --output text)
```

App-টি আবার call করুন:

```bash
./call.sh GET /
```

সবচেয়ে নতুন revision-এর task-গুলো **`CannotPullContainerError`** দিয়ে ব্যর্থ হয়। পুরো সময় version 2 উত্তর দিতে থাকে, কারণ নতুন task ঠিকমতো না চলা পর্যন্ত ECS পুরোনোটি থামায় না। তিনটি task ব্যর্থ হলে **deployment circuit breaker** হাল ছেড়ে দেয় এবং শেষ যে revision কাজ করেছিল তাতে ফিরে যায়। এখনো নতুন revision দেখলে আরও কয়েক মিনিট অপেক্ষা করুন: প্রতিবার ব্যর্থ হলে ECS আরও বেশি সময় বিরতি নেয়।

| কৌশল | কী করে | যখন বেছে নেবেন |
| --- | --- | --- |
| Rolling | ধাপে ধাপে task বদলায় | সহজ default |
| Blue/green | পুরোনোর পাশে নতুন version চালু করে, তারপর সব traffic সরায় | বদলের আগে পরীক্ষা, আর দ্রুত ফেরার পথ |
| Canary | আগে traffic-এর ছোট একটি অংশ পাঠায়, তারপর বাকিটা | আসল user নিয়ে কম ঝুঁকি |
| Linear | সমান সমান ধাপে traffic সরায় | ধীর, স্থির পরিবর্তন |

- [ ] Release ব্যর্থ হওয়ার সময়ও app উত্তর দিয়েছে
- [ ] Service নিজেই version 2-এ ফিরে গেছে

> **পরীক্ষার জন্য:** 4টি task, সর্বনিম্ন 50% ও সর্বোচ্চ 200% হলে update-এর সময় ECS অন্তত 2টি রাখে এবং সর্বোচ্চ 8টি চালায়।

## লেভেল 8: Scale, সেরে ওঠা ও বাছাই

**লক্ষ্য:** আরও কপি চালানো, একটি হারানো, আর কখন অন্য কিছু ব্যবহার করবেন তা জানা।

### ধাপ 8.1: তিনটি task, আর একটি দুর্ঘটনা

তিনটি task চান:

```bash
aws ecs update-service --cluster dva-lab --service web --desired-count 3 \
  --query service.desiredCount
```

সেগুলো চালু হওয়া পর্যন্ত অপেক্ষা করুন:

```bash
aws ecs wait services-stable --cluster dva-lab --services web
```

একটি task বেছে নিয়ে এর ARN সেভ করুন। এটি কিছু দেখাবে না:

```bash
VICTIM=$(aws ecs list-tasks --cluster dva-lab --service-name web \
  --query "taskArns[0]" --output text)
```

সেই task-টি থামান:

```bash
aws ecs stop-task --cluster dva-lab --task "$VICTIM" --query task.desiredStatus
```

1 মিনিট অপেক্ষা করুন, তারপর কয়টি task চলছে, দেখুন:

```bash
sleep 60
aws ecs describe-services --cluster dva-lab --services web \
  --query "services[0].[desiredCount, runningCount]" --output text
```

একটি task থামিয়েছেন, আর একটু পরেই আবার তিনটি। আপনি যা **চান** আর যা **চলছে**, service সারাক্ষণ তা মিলিয়ে দেখে।

### ধাপ 8.2: নিজে নিজে scale হতে দিন

সবচেয়ে কম ও সবচেয়ে বেশি কয়টি task চলবে, ঠিক করুন:

```bash
aws application-autoscaling register-scalable-target --service-namespace ecs \
  --resource-id service/dva-lab/web --scalable-dimension ecs:service:DesiredCount \
  --min-capacity 1 --max-capacity 3
```

Scaling policy যোগ করুন:

```bash
aws application-autoscaling put-scaling-policy --service-namespace ecs \
  --resource-id service/dva-lab/web --scalable-dimension ecs:service:DesiredCount \
  --policy-name cpu --policy-type TargetTrackingScaling --query "Alarms[].AlarmName" \
  --target-tracking-scaling-policy-configuration \
  "TargetValue=50,PredefinedMetricSpecification={PredefinedMetricType=ECSServiceAverageCPUUtilization}"
```

আবার একটি task-এ ফিরে যান:

```bash
aws ecs update-service --cluster dva-lab --service web --desired-count 1 \
  --query service.desiredCount
```

এটি **target tracking**: গড় CPU ব্যবহার 50%-এর বেশি হলে ECS task বাড়ায়, আর অনেকটা কমে গেলে কমায়। সীমা 1 ও 3।

### ধাপ 8.3: Code-এর জন্য সঠিক জায়গা বেছে নিন

| আপনার আছে | বেছে নিন |
| --- | --- |
| কোনো event-এর পরে ছোট কাজ, সর্বোচ্চ 30 মিনিট | AWS Lambda। এটি 10 GB পর্যন্ত container image-ও চালায়। |
| Server ছাড়া container-এ একটি web service বা লম্বা কাজ | Fargate-এ ECS |
| বিশেষ instance type বা host-এর পুরো নিয়ন্ত্রণ লাগে এমন container | EC2-তে ECS |
| আগে থেকেই Kubernetes ব্যবহার করে এমন team | Amazon EKS |
| এমন container, যা অল্প সিদ্ধান্তে public website হবে | ECS Express Mode, যা service ও তার load balancer বানিয়ে দেয় |

AWS App Runner, যার কথা পুরোনো course-এ আছে, **নতুন গ্রাহকদের জন্য বন্ধ**।

- [ ] যে task থামিয়েছেন, ECS তার বদলি দিয়েছে
- [ ] কখন Lambda বেশি ভালো, বলতে পারেন

## লেভেল 9: CloudFormation দিয়ে আবার তৈরি করুন

**লক্ষ্য:** একটি file-এ role, network, table, task ও service-এর বর্ণনা দেওয়া।

এটি `template.yaml` নামে সেভ করুন:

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

Settings load করুন:

```bash
source lab.env
```

Template-এ ভুল আছে কি না দেখুন:

```bash
aws cloudformation validate-template --template-body file://template.yaml \
  --query "Parameters[].ParameterKey"
```

Stack deploy করুন:

```bash
aws cloudformation deploy --stack-name dva-lab-containers \
  --template-file template.yaml --capabilities CAPABILITY_IAM \
  --parameter-overrides "Image=$REGISTRY/dva-lab-web:2" "Cpu=$CPU" "Vpc=$VPC_ID" \
  "Subnets=$SUBNETS" "AllowedAddress=$(curl -s https://checkip.amazonaws.com)/32"
```

এটি কী কী তৈরি করেছে, দেখুন:

```bash
aws cloudformation list-stack-resources --stack-name dva-lab-containers \
  --query "StackResourceSummaries[].ResourceType"
```

নতুন version ছাড়তে নতুন tag দিয়ে image push করুন, আর অন্য `Image` দিয়ে আবার deploy করুন। CloudFormation একটি নতুন revision নিবন্ধন করে service update করে। এই দ্বিতীয় service-এরও খরচ ঘণ্টায় প্রায় US$0.02, পরিষ্কার না করা পর্যন্ত।

- [ ] Stack তৈরি হয়েছে
- [ ] নতুন version-এর জন্য কোন parameter বদলাতে হয়, জানেন

## কোনো সমস্যা হলে

| যা দেখছেন | সম্ভাব্য কারণ | যা করবেন |
| --- | --- | --- |
| `Cannot connect to the Docker daemon` | Docker চালু নেই | Docker Desktop চালু করুন |
| `no basic auth credentials` বা `authorization token has expired` | ECR-এ sign in করা নেই | আবার `get-login-password` চালান |
| `tag … already exists … cannot be overwritten` | Tag immutable | নতুন tag ব্যবহার করুন |
| Log-এ `exec format error` | Image অন্য processor-এর জন্য | সঠিক `--platform` দিয়ে build করুন, আর `cpuArchitecture` ঠিক করুন |
| `CannotPullContainerError` | ভুল tag, ECR-এ পৌঁছানোর পথ নেই, বা execution role | Image, public address বা NAT, তারপর role দেখুন |
| `ResourceInitializationError` | ECS secret আনতে বা service-এ পৌঁছাতে পারে না | Execution role, তারপর network দেখুন |
| App-এর log-এ `AccessDeniedException` | Task role-এ একটি permission নেই | **Task** role-এ যোগ করুন |
| `OutOfMemoryError`, বা exit code 137 | Container অনুমোদিত সীমার বেশি memory ব্যবহার করেছে | `memory` বাড়ান, বা leak ঠিক করুন |
| Request ঝুলে থাকে | Security group আপনার address অনুমোদন করে না | আপনার address হয়তো বদলেছে। নতুনটি যোগ করুন। |
| `Unable to assume the service linked role` | এই account-এ ECS নতুন | এক মিনিট অপেক্ষা করে আবার command চালান |

## Clean up

`~/dva-container-lab` folder থেকে এটি চালান। এতে শুধু ল্যাবে তৈরি জিনিসই মুছবে। কোনো লেভেল বাদ দিয়ে থাকলে সেটির "not found" message উপেক্ষা করুন।

### ধাপ 1: Stack ও service মুছুন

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

### ধাপ 2: বাকিগুলো মুছুন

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

### ধাপ 3: কিছু বাকি আছে কি না দেখুন

```bash
aws ecs describe-clusters --clusters dva-lab \
  --query "clusters[?status=='ACTIVE'].clusterName"
aws ecr describe-repositories \
  --query "repositories[?starts_with(repositoryName, 'dva-lab')].repositoryName"
aws dynamodb list-tables --query "TableNames[?starts_with(@, 'dva-lab')]"
aws iam list-roles --query "Roles[?starts_with(RoleName, 'dva-lab')].RoleName"
rm lab.env
```

চারটিই খালি আসার কথা, যদি না অন্য ল্যাবের কিছু থেকে থাকে। প্রথমটি সবচেয়ে গুরুত্বপূর্ণ, কারণ চলমান task-এ খরচ হয়।

- [ ] ল্যাবের কোনো cluster, repository, table বা role বাকি নেই

## Flashcards

- Task execution role কীসের জন্য? :: ECS এটি দিয়ে image pull করে, log লেখে ও secret আনে।
- Task role কীসের জন্য? :: Container-এর ভেতরে আপনার code এটি দিয়ে AWS call করে।
- Dockerfile-এ দুটি stage কেন? :: Build tool শেষ image-এ থাকে না, তাই সেটি ছোট ও নিরাপদ হয়।
- Immutable tag কী ঠেকায়? :: একই tag দিয়ে অন্য image push করা।
- ECR login কতক্ষণ থাকে? :: 12 ঘণ্টা।
- Fargate কোন network mode ব্যবহার করে? :: `awsvpc`: প্রতিটি task-এর নিজের network interface থাকে।
- Task কেন থেমেছে, কোথায় পড়বেন? :: `aws ecs describe-tasks`-এর `stoppedReason`-এ।
- Container কখন secret-এর মান পায়? :: Task শুরু হওয়ার সময়। বদলালে নতুন task চালু করুন।
- Deployment circuit breaker কী করে? :: যে deployment-এর task বারবার ব্যর্থ হয় তা থামায়, আর rollback করতে পারে।
- ECS service কী করে? :: যত task চান তত চালু রাখে, আর ব্যর্থ হলে বদলি দেয়।
- Container বন্ধ করার আগে ECS কোন signal পাঠায়? :: `SIGTERM`, default-এ 30 সেকেন্ড আগে।
- Task definition কীভাবে বদলান? :: বদলানো যায় না। নতুন revision নিবন্ধন করে service update করেন।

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

AWS Fargate দিয়ে Amazon ECS-এ চলা একটি containerised application স্বাভাবিকভাবে শুরু হয়। কিন্তু Amazon S3 bucket-এ লিখতে গেলে `AccessDenied` পায়।

Developer-এর কী করা উচিত?

- A. Task execution role-এ `s3:PutObject` যোগ করা
- B. Cluster-এর EC2 instance-গুলোর role-এ `s3:PutObject` যোগ করা
- C. Image-এ environment variable হিসেবে একটি access key রাখা
- D. Task role-এ `s3:PutObject` যোগ করা

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Container-এর ভেতরের code task role ব্যবহার করে। Execution role হলো ECS-এর জন্য, image pull করতে, log লিখতে ও secret আনতে। Fargate-এ আপনার কোনো instance নেই। Image-এ key রাখলে image pull করতে পারে এমন যে কেউ তা পড়তে পারে।

</details>

## Question 2

**Domain:** Testing and Deployment
**Topic:** Deployment circuit breaker

প্রতিটি ত্রুটিপূর্ণ release-এর পরে একটি ECS service এমন task চালু করতেই থাকে যা ব্যর্থ হয়, যতক্ষণ না কেউ খেয়াল করে। Team rolling update ব্যবহার করে, আর চায় service নিজেই শেষ কার্যকর version-এ ফিরে যাক।

কোন সমাধানে পরিশ্রম সবচেয়ে কম?

- A. Rollback-সহ deployment circuit breaker চালু করা
- B. `minimumHealthyPercent` 0 করা
- C. এমন একটি Lambda function লেখা, যা প্রতি মিনিটে service দেখে ও update করে
- D. প্রতিটি release-এ `latest` image tag ব্যবহার করা

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Circuit breaker ব্যর্থ task গোনে, deployment থামায় এবং শেষ সম্পন্ন deployment-এ ফিরে যায়। সর্বনিম্ন 0% হলে ECS সব পুরোনো task থামাতে পারে, তাতে service বন্ধ হওয়ার সম্ভাবনা বাড়ে। নিজের function মানে বেশি কাজ। `latest` দিলে শেষ ভালো version কোনটি, কেউ জানে না।

</details>

## Question 3

**Domain:** Troubleshooting and Optimization
**Topic:** Tasks that don't start

একটি Fargate task definition-এর নতুন revision `secrets` দিয়ে AWS Secrets Manager থেকে একটি database password নেয়। তার task-গুলো `ResourceInitializationError` দিয়ে থেমে যায়, আর message-এ আছে `AccessDeniedException`। Application-এর log খালি।

সবচেয়ে সম্ভাব্য কারণ কী?

- A. Application environment variable-টি পড়ে না
- B. Execution role secret-টি পড়তে পারে না
- C. Task role secret-টি পড়তে পারে না
- D. Container-এর memory খুব কম

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Container শুরু হওয়ার আগে ECS execution role দিয়ে secret আনে, তাই log খালি। Code নিজে Secrets Manager call করলেই শুধু task role-এর প্রশ্ন আসত। Variable উপেক্ষা করে এমন app তবুও শুরু হতো। Memory কম হলে `OutOfMemoryError` বা exit code 137 আসে।

</details>

## Question 4

**Domain:** Testing and Deployment
**Topic:** Amazon ECR

একটি team নিশ্চিত হতে চায় যে `web:1.4` হিসেবে test করা image-টিই হুবহু production-এ চলছে। আগে একজন developer একই tag দিয়ে অন্য একটি image push করেছিলেন।

Team-এর কী করা উচিত?

- A. Repository-তে scan on push চালু করা
- B. সবচেয়ে নতুন image রাখে এমন একটি lifecycle policy যোগ করা
- C. Repository-তে tag immutability চালু করা
- D. Production cluster-কে নিজের execution role দেওয়া

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Tag immutable হলে ECR একই tag-এর দ্বিতীয় image ফিরিয়ে দেয়। Task definition-এ image-এর digest ব্যবহার করলেও কাজ হতো। Scanning দুর্বলতা খোঁজে, আর lifecycle policy পুরোনো image মোছে। আলাদা role দিলে tag কোন image দেখায় তা বদলায় না।

</details>

## Question 5

**Domain:** Development with AWS Services
**Topic:** Dockerfiles

একজন developer-এর Node.js service-এর image 1.6 GB। এতে compiler ও test tool আছে, আর application root হিসেবে চলে।

কোন দুটি পরিবর্তনে এটি ভালো হয়? (Select TWO.)

- A. শেষ একটি `RUN` ধাপে compiler মুছে ফেলা
- B. Multi-stage build ব্যবহার করা, আর slim base image-এ শুধু ফলটুকু কপি করা
- C. Image একটি public repository-তে রাখা
- D. Task definition-এ memory বাড়ানো
- E. Root নয় এমন user দিয়ে একটি `USER` instruction যোগ করা

<details>
<summary>Answer</summary>

**Answer:** B, E

**Explanation:** Multi-stage build tool-গুলো আগের stage-এই রেখে আসে। App আক্রান্ত হলে সাধারণ user ক্ষতি সীমিত রাখে। পরের ধাপে মোছা file আগের layer-এ থেকেই যায়, তাই image ছোট হয় না। Repository-র ধরন ও task-এর memory image-এ কিছুই বদলায় না।

</details>
