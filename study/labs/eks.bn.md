# EKS ল্যাব: শূন্য থেকে অ্যাডভান্সড

**Domains:** Troubleshooting and Optimization, Testing and Deployment, Security

এই ল্যাবে একটি Kubernetes manifest লিখবেন, ছোট একটি Amazon EKS cluster-এ চালাবেন, তারপর সাতভাবে ভাঙবেন। প্রতিবার আলাদা একটি লক্ষণ দেখবেন, আর লক্ষণ দেখে ভুলের নাম বলতে শিখবেন। Troubleshooting-এর প্রশ্ন এভাবেই কাজ করে, আর Kubernetes নিয়ে প্রতিদিনের কাজের বড় একটি অংশও এটিই। App আছে **Python, Node.js ও Rust**-এ, আপনার পছন্দেরটি বেছে নিন।

```flow
**লেভেল 1 থেকে 2:** একটি image, একটি manifest, একটি চালু app
**লেভেল 3:** Kubernetes নিজে থেকে যা করে
**লেভেল 4:** সাতটি ভুল, সাতটি লক্ষণ
**লেভেল 5:** একটি নতুন version, আর ফেরার পথ
**লেভেল 6 থেকে 7:** আপনার pod-এর permission, আর সহকর্মীদের permission
```

## Objectives

- [ ] একটি manifest পড়া, আর Amazon ECS-এর ভাষায় অনুবাদ করা
- [ ] কী ঘটে তা দেখে readiness probe আর liveness probe আলাদা করা
- [ ] Pod-এর status দেখে ভুলের নাম বলা
- [ ] `describe`, `logs --previous` ও `get endpointslices` দিয়ে কারণ খোঁজা
- [ ] একটি release ফিরিয়ে নেওয়া
- [ ] EKS Pod Identity দিয়ে একটি pod-কে তার নিজের IAM role দেওয়া

## লেভেল 0: প্রস্তুতি

### যা যা লাগবে

- শেখার জন্য আলাদা একটি AWS account। যে account-এ আসল system চলে, সেটি কখনো নয়।
- এমন একটি IAM identity, যা EKS, EC2, CloudFormation, ECR, DynamoDB ও IAM role পরিচালনা করতে পারে। Root user ব্যবহার করবেন না।
- [Docker Desktop](https://docs.docker.com/get-started/get-docker/) বা অন্য কোনো Docker engine, আর সেটি চালু থাকতে হবে
- [`kubectl`](https://kubernetes.io/docs/tasks/tools/) ও [`eksctl`](https://docs.aws.amazon.com/eks/latest/eksctl/installation.html)
- AWS CLI version 2, `curl`, এবং bash বা zsh চলে এমন terminal। Windows-এ WSL ব্যবহার করুন।

> যেকোনো code block-এর ওপরের ট্যাব থেকে **আপনার ভাষা বেছে নিন**: Python, Node.js বা Rust। Code বদলাবে, কিন্তু command একই থাকবে। ভাষাটি install করতে হবে না, কারণ সেটি image-এর ভেতরেই আছে।

> **খরচ: এই course-এর সবচেয়ে দামি ল্যাব এটি।** Singapore-তে cluster-এর খরচ ঘণ্টায় US$0.10, আর disk ও public address সহ দুটি ছোট node-এর প্রায় US$0.06। দুই ঘণ্টায় প্রায় US$0.35, কিন্তু ভুলে যাওয়া cluster-এর খরচ মাসে US$110-এর বেশি। **একই দিনে পরিষ্কার করুন।** এখানে কোনো load balancer বা NAT gateway নেই।

> **খরচ ছাড়া:** [kind](https://kind.sigs.k8s.io/) দিয়ে লেভেল 1 থেকে 5 ও 7 আপনার নিজের computer-এও চলে। ধাপ 0.2, দুটি `aws ecr` command ও লেভেল 6 বাদ দিন। `lab.env`-এর শেষে `export IMAGE=dva-lab-pod` লিখুন, `kind create cluster` চালান, আর `push.sh`-এ `docker push`-এর জায়গায় `kind load docker-image` লিখুন। `content digest … not found` দেখিয়ে ব্যর্থ হলে `docker image save` দিয়ে image-টি save করে `kind load image-archive` দিয়ে file-টি load করুন। শেষে `kind delete cluster` সব মুছে দেয়।

### ধাপ 0.1: একটি folder ও একটি settings file তৈরি করুন

```bash
mkdir -p ~/dva-eks-lab
cd ~/dva-eks-lab
```

এটি `lab.env` নামে সেভ করুন:

```bash
export AWS_REGION=ap-southeast-1
export AWS_PAGER=""
export ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
export IMAGE="${ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com/dva-lab-pod"
case "$(uname -m)" in
  arm64 | aarch64) export NODE=t4g.small PLATFORM=linux/arm64 ;;
  *) export NODE=t3.small PLATFORM=linux/amd64 ;;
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

Node-এর জন্য কোন ধরনের server বেছে নেওয়া হয়েছে, দেখুন:

```bash
echo "$NODE"
```

ARN-এর শেষে `:root` থাকলে থামুন, আর অন্য identity ব্যবহার করুন। Node-গুলোর processor আপনার computer-এর মতোই হয়, যাতে আপনার image সেখানে চলে।

> **প্রতিবার নতুন terminal খুললে** `cd ~/dva-eks-lab`, তারপর `source lab.env` চালান।

### ধাপ 0.2: Cluster তৈরি করুন

একটি file-এ cluster-এর বর্ণনা লিখুন:

```bash
cat > cluster.yaml <<EOF
apiVersion: eksctl.io/v1alpha5
kind: ClusterConfig
metadata:
  name: dva-lab
  region: ${AWS_REGION}
  version: "1.37"
autoModeConfig:
  enabled: false
vpc:
  nat:
    gateway: Disable
addons:
  - name: eks-pod-identity-agent
managedNodeGroups:
  - name: small
    instanceType: ${NODE}
    desiredCapacity: 2
    minSize: 1
    maxSize: 2
    volumeSize: 20
EOF
```

Cluster তৈরি করুন:

```bash
eksctl create cluster -f cluster.yaml
```

এতে প্রায় 15 থেকে 20 মিনিট লাগে। এর মধ্যে দ্বিতীয় একটি terminal-এ লেভেল 1 চালিয়ে যান।

প্রস্তুত হলে node-গুলোর তালিকা দেখুন:

```bash
kubectl get nodes
```

- **AWS** control plane চালায়: API server ও তার পেছনের database।
- দুটি **node** হলো আপনার account-এর EC2 instance। আপনার pod সেখানেই চলে।
- `eksctl` ঠিকানাটি `~/.kube/config`-এও লিখে দিয়েছে, তাই `kubectl` জানে কোথায় যেতে হবে।

- [ ] `kubectl get nodes` `Ready` status সহ দুটি node দেখায়

## লেভেল 1: Image

**লক্ষ্য:** Amazon ECR-এ একটি app রাখা।

App-টি শুভেচ্ছা জানায়, DynamoDB-তে দর্শন গোনে, আর health check-এর জন্য দুটি ঠিকানা রাখে। দুটি setting পরে কাজে লাগবে: `TABLE_NAME` ছাড়া এটি চালু হতে রাজি নয়, আর `CACHE_MB` একে দিয়ে memory খরচ করায়।

::: python
এটি `app.py` নামে সেভ করুন:

```python
import functools
import json
import os
import signal
import sys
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
        if self.path not in ("/health", "/ready"):
            print(self.command, self.path, args[2], flush=True)

    def do_GET(self):
        if self.path in ("/health", "/ready"):
            return self.reply(200, {"status": "ok"})
        if self.path != "/":
            return self.reply(404, {"problem": "not found"})
        self.reply(200, {
            "greeting": os.environ.get("GREETING", "Hello"),
            "version": os.environ.get("VERSION"),
        })

    def do_POST(self):
        try:
            self.reply(200, {"visits": count_visit()})
        except (BotoCoreError, ClientError) as error:
            print(error, flush=True)
            self.reply(500, {"problem": "can't count visits"})


if "TABLE_NAME" not in os.environ:
    sys.exit("TABLE_NAME is missing")
cache = b"x" * (int(os.environ.get("CACHE_MB", 0)) * 1024 * 1024)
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

const { CACHE_MB = 0, GREETING = "Hello", PORT = 8080, TABLE_NAME, VERSION } = process.env;
if (!TABLE_NAME) {
  console.log("TABLE_NAME is missing");
  process.exit(1);
}
const cache = Buffer.alloc(Number(CACHE_MB) * 1024 * 1024, "x");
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
  if (route === "GET /health" || route === "GET /ready") return [200, { status: "ok" }];
  if (route === "GET /") {
    return [200, { greeting: GREETING, version: VERSION }];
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
  if (!["/health", "/ready"].includes(request.url)) console.log(route, status);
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
  "name": "dva-eks-lab",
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
    }))
}

async fn healthy() -> Json<Value> {
    Json(json!({ "status": "ok" }))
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
    if env::var("TABLE_NAME").is_err() {
        println!("TABLE_NAME is missing");
        std::process::exit(1);
    }
    let megabytes: usize = env::var("CACHE_MB").unwrap_or("0".into()).parse()?;
    let cache = std::hint::black_box(vec![1_u8; megabytes * 1024 * 1024]);
    let config = aws_config::load_defaults(BehaviorVersion::latest()).await;
    let app = Router::new()
        .route("/", get(hello))
        .route("/health", get(healthy))
        .route("/ready", get(healthy))
        .route("/visits", post(visits))
        .with_state(aws_sdk_dynamodb::Client::new(&config));
    let port = env::var("PORT").unwrap_or("8080".into());
    let listener = tokio::net::TcpListener::bind(format!("0.0.0.0:{port}")).await?;
    let mut terminate = signal(SignalKind::terminate())?;
    println!("started with a cache of {} bytes", cache.len());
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

প্রথম build-এ কয়েক মিনিট লাগে, কারণ Docker প্রতিটি dependency compile করে।
:::

এটি `push.sh` নামে সেভ করুন:

```bash
#!/bin/bash
docker build --platform "$PLATFORM" --provenance=false \
  --build-arg VERSION="$1" -t "$IMAGE:$1" . && docker push "$IMAGE:$1"
```

Script-টি চালানোর permission দিন, আর repository তৈরি করুন:

```bash
chmod +x push.sh
aws ecr create-repository --repository-name dva-lab-pod \
  --image-tag-mutability IMMUTABLE --query repository.repositoryUri
```

Registry-তে sign in করুন:

```bash
aws ecr get-login-password | docker login --username AWS \
  --password-stdin "${IMAGE%/*}"
```

Version 1 build করে push করুন:

```bash
./push.sh 1
```

- [ ] `1` tag সহ image-টি ECR-এ আছে

## লেভেল 2: Manifest

**লক্ষ্য:** কী চান তা বর্ণনা করা, আর কাজটি cluster-কে করতে দেওয়া।

### ধাপ 2.1: লিখুন

```bash
cat > app.yaml <<EOF
apiVersion: v1
kind: ConfigMap
metadata:
  name: settings
data:
  greeting: Hello from Kubernetes
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: web
spec:
  replicas: 2
  progressDeadlineSeconds: 60
  selector:
    matchLabels:
      app: web
  template:
    metadata:
      labels:
        app: web
    spec:
      serviceAccountName: web
      containers:
        - name: web
          image: ${IMAGE}:1
          ports:
            - containerPort: 8080
          env:
            - name: GREETING
              valueFrom:
                configMapKeyRef:
                  name: settings
                  key: greeting
            - name: TABLE_NAME
              value: dva-lab-visits
            - name: AWS_REGION
              value: ${AWS_REGION}
            - name: CACHE_MB
              value: "0"
          resources:
            requests:
              cpu: 100m
              memory: 128Mi
            limits:
              memory: 256Mi
          readinessProbe:
            httpGet:
              path: /ready
              port: 8080
            periodSeconds: 5
          livenessProbe:
            httpGet:
              path: /health
              port: 8080
            initialDelaySeconds: 10
---
apiVersion: v1
kind: Service
metadata:
  name: web
spec:
  selector:
    app: web
  ports:
    - port: 80
      targetPort: 8080
EOF
```

এর বেশির ভাগ আপনি Amazon ECS থেকে চেনেন:

| Kubernetes | Amazon ECS | এখানে |
| --- | --- | --- |
| **Pod** | Task | App-এর একটি কপি |
| **Deployment** | Service | "সব সময় দুটি কপি চাই" |
| `template` | Task definition | Image, setting, memory |
| **Service** | Target group, Service Connect | সব প্রস্তুত pod-এর জন্য একটি ঠিকানা |
| **ConfigMap** | Parameter Store | যেসব setting গোপন নয় |
| **Namespace** | হুবহু কিছু নেই | আপনার জিনিসের জন্য একটি ঘর |
| Pod Identity সহ **Service account** | Task role | আপনার code-এর permission |

**Label**-গুলোর দিকে খেয়াল রাখুন। Service তার pod খুঁজে পায় শুধু `app: web` দিয়ে। আর কিছুই এদের জোড়া দেয় না।

### ধাপ 2.2: Apply করুন

একটি namespace তৈরি করুন:

```bash
kubectl create namespace dva-lab
```

এখন থেকে সব command-এ এটিই ব্যবহার করতে বলুন:

```bash
kubectl config set-context --current --namespace dva-lab
```

App-এর জন্য একটি service account তৈরি করুন:

```bash
kubectl create serviceaccount web
```

আগে file-টি পরীক্ষা করুন:

```bash
kubectl apply -f app.yaml --dry-run=server
```

Apply করুন:

```bash
kubectl apply -f app.yaml
```

Pod-গুলোর জন্য অপেক্ষা করুন:

```bash
kubectl rollout status deployment/web
```

তালিকা দেখুন:

```bash
kubectl get pods
```

`--dry-run=server` দিলে cluster কিছু না বদলেই file-টি পরীক্ষা করে। `rollout status` সব কপি প্রস্তুত হওয়া পর্যন্ত অপেক্ষা করে। তালিকায় `READY 1/1` মানে: একটির মধ্যে একটি container প্রস্তুত।

### ধাপ 2.3: Call করুন

Service-এর ঠিকানা শুধু cluster-এর ভেতরে কাজ করে। `port-forward` আপনার computer থেকে একটি সুড়ঙ্গ বানায়, তাই load balancer লাগে না:

এটি `call.sh` নামে সেভ করুন:

```bash
#!/bin/bash
kubectl port-forward service/web 8080:80 > /dev/null 2>&1 &
sleep 3
curl -s --max-time 5 -X "${2:-GET}" "http://localhost:8080$1"
echo
kill $! 2> /dev/null
```

App-টি call করুন:

```bash
chmod +x call.sh
./call.sh /
```

Service-টি দেখুন:

```bash
kubectl get service web
```

এর পেছনের ঠিকানাগুলো দেখুন:

```bash
kubectl get endpointslices -l kubernetes.io/service-name=web
```

শেষ command-টি Service-এর পেছনের pod-গুলোর ঠিকানা দেখায়। মনে রাখুন: এটি এমন একটি ভুল ধরবে, যা আর কিছুই দেখায় না।

- [ ] App-টি ConfigMap-এর লেখা দিয়ে শুভেচ্ছা জানায়
- [ ] Pod, Deployment ও Service-কে ECS-এ কী বলে, বলতে পারেন

## লেভেল 3: Kubernetes নিজে থেকে যা করে

**লক্ষ্য:** চাওয়া আর আদেশের তফাত দেখা।

একটি pod মুছে আবার দেখুন:

```bash
kubectl get pods
```

প্রথমটি মুছুন:

```bash
kubectl delete "$(kubectl get pods -o name | head -n 1)"
```

আবার দেখুন:

```bash
kubectl get pods
```

আবার দুটি আছে, তার একটির নাম নতুন। আপনি কখনো বলেননি "একটি pod চালু করো"। বলেছেন "দুটি থাকতে হবে", আর Deployment সব সময় তা বাস্তবের সঙ্গে মিলিয়ে দেখে। ECS service-ও একই কাজ করে।

তিনটি কপি এক line-এর কাজ:

```bash
kubectl scale deployment/web --replicas 3
```

নতুন pod-এর জন্য অপেক্ষা করুন:

```bash
kubectl rollout status deployment/web
```

কয়টি কপি আছে, দেখুন:

```bash
kubectl get deployment web
```

এবার আপনার file-টি আবার apply করুন:

```bash
kubectl apply -f app.yaml
```

শেষ command-টি আবার **দুটি** ফিরিয়ে আনে, কারণ file-এ তা-ই লেখা। হাতে যা বদলান, তা পরের `apply` পর্যন্তই থাকে।

- [ ] মুছে ফেলা pod-এর জায়গায় নতুন একটি এসেছে
- [ ] তৃতীয় কপিটি কেন উধাও হলো, বলতে পারেন

## লেভেল 4: সাতটি ভুল, সাতটি লক্ষণ

**লক্ষ্য:** লক্ষণ দেখে ভুলের নাম বলা।

এটি `break.sh` নামে সেভ করুন:

```bash
#!/bin/bash
deployment() {
  kubectl patch deployment web --patch \
    "{\"spec\": {\"template\": {\"spec\": {\"containers\": [{\"name\": \"web\", $1}]}}}}"
}
case "${1:-$((RANDOM % 7 + 1))}" in
  1) deployment "\"image\": \"$IMAGE:99\"" ;;
  2) deployment '"env": [{"name": "GREETING", "valueFrom":
       {"configMapKeyRef": {"name": "settings", "key": "greetings"}}}]' ;;
  3) deployment '"readinessProbe": {"httpGet": {"port": 9090}}' ;;
  4) deployment '"resources": {"requests": {"cpu": "100"}}' ;;
  5) deployment '"env": [{"name": "CACHE_MB", "value": "400"}]' ;;
  6) deployment '"env": [{"name": "TABLE_NAME", "$patch": "delete"}]' ;;
  7) kubectl patch service web --patch '{"spec": {"selector": {"app": "wep"}}}' ;;
esac > /dev/null
```

এটি `look.sh` নামে সেভ করুন:

```bash
#!/bin/bash
sleep 25
kubectl get pods
pod=$(kubectl get pods --sort-by .metadata.creationTimestamp -o name | tail -n 1)
echo "--- $pod"
kubectl get events --field-selector "type=Warning,involvedObject.name=${pod#*/}" \
  --output custom-columns=REASON:.reason,MESSAGE:.message
```

এটি `repair.sh` নামে সেভ করুন:

```bash
#!/bin/bash
kubectl apply -f app.yaml > /dev/null
kubectl rollout status deployment/web
```

`repair.sh` শুধু আপনার file-টি আবার apply করে। প্রতিটি ভুলের ক্ষেত্রে: ভাঙুন, দেখুন, আর পড়ে যাওয়ার আগে **নিজে ঠিক করুন** কোথায় ভুল।

### ধাপ 4.1: তিনটি pod, যা চালুই হয় না

1 নম্বর ভুলটি করুন:

```bash
chmod +x break.sh look.sh repair.sh
./break.sh 1
```

দেখুন, আর ভুলটি কী, নিজে ভেবে বের করুন:

```bash
./look.sh
```

ঠিক করে দিন:

```bash
./repair.sh
```

2 নম্বর ভুলটি করুন:

```bash
./break.sh 2
```

দেখুন:

```bash
./look.sh
```

ঠিক করে দিন:

```bash
./repair.sh
```

4 নম্বর ভুলটি করুন:

```bash
./break.sh 4
```

দেখুন:

```bash
./look.sh
```

ঠিক করে দিন:

```bash
./repair.sh
```

1. **`ErrImagePull`, `ImagePullBackOff`:** image আনা যাচ্ছে না। এখানে `99` tag-টি নেই। অন্য কারণও হতে পারে: নামে বানান ভুল, বা repository-তে node-এর permission নেই।
2. **`CreateContainerConfigError`:** একটি setting নেই। Event-এ key-টির নাম আছে: `greeting`-এর জায়গায় `greetings`।
3. **`Pending`, `FailedScheduling`:** কোনো node-এ 100টি CPU খালি নেই। এতে app-এর কোনো দোষই নেই। কম চান, বা বড় node যোগ করুন।

খেয়াল করেছেন? তিন ক্ষেত্রেই **পুরোনো দুটি pod চলতে থেকেছে**। নতুন একটি প্রস্তুত হলে তবেই rollout পুরোনো একটি pod সরায়।

### ধাপ 4.2: দুটি pod, যা চালু হয়ে মারা যায়

6 নম্বর ভুলটি করুন:

```bash
./break.sh 6
```

দেখুন:

```bash
./look.sh
```

`CrashLoopBackOff` কোনো কারণ নয়। এটি শুধু বলে: "app বারবার শেষ হয়ে যাচ্ছে, আর আবার চেষ্টা করার আগে আমি প্রতিবার বেশি সময় অপেক্ষা করছি।" কারণটি থাকে **আগের** চেষ্টার log-এ:

এটি `last-words.sh` নামে সেভ করুন:

```bash
#!/bin/bash
pod=$(kubectl get pods --sort-by .metadata.creationTimestamp -o name | tail -n 1)
kubectl logs "$pod" --previous
kubectl get "$pod" --output \
  jsonpath='{.status.containerStatuses[0].lastState.terminated.reason}{" "}'
kubectl get "$pod" --output \
  jsonpath='{.status.containerStatuses[0].lastState.terminated.exitCode}{"\n"}'
```

App-এর শেষ কথা পড়ুন:

```bash
chmod +x last-words.sh
./last-words.sh
```

ঠিক করে দিন:

```bash
./repair.sh
```

App নিজেই বলে দেয়: `TABLE_NAME is missing`, exit code 1। এবার দ্বিতীয়টি, যা প্রথমে একই রকম দেখায়:

```bash
./break.sh 5
```

দেখুন:

```bash
./look.sh
```

এর শেষ কথা পড়ুন:

```bash
./last-words.sh
```

ঠিক করে দিন:

```bash
./repair.sh
```

এবার log-এ কাজের কিছু নেই, কারণ app অভিযোগ করার সময়ই পায়নি। শুধু দেখা যায় `RESTARTS` বাড়ছে। কিন্তু কারণ হলো **`OOMKilled`**, আর exit code **137**: এটি তার 256 MiB সীমার চেয়ে বেশি memory চেয়েছিল। সীমা বাড়ান, বা এত memory কেন লাগে খুঁজে বের করুন।

### ধাপ 4.3: দুটি, যা সুস্থ দেখায়

3 নম্বর ভুলটি করুন:

```bash
./break.sh 3
```

দেখুন:

```bash
./look.sh
```

Rollout-এর জন্য অপেক্ষা করুন:

```bash
kubectl rollout status deployment/web --timeout 90s
```

ঠিক করে দিন:

```bash
./repair.sh
```

`Running`, কিন্তু `0/1`: app চলছে, কিন্তু কেউ তাকে কিছু জিজ্ঞেস করছে না, কারণ readiness probe কড়া নাড়ছে 9090 port-এ। `progressDeadlineSeconds` পার হলে rollout ব্যর্থতার কথা জানায়। এটি নিজে থেকে ফিরে যায় না। Amazon ECS তা পারে, যদি **rollback সহ** circuit breaker চালু রাখেন।

এবার 7 নম্বর ভুলটি করুন:

```bash
./break.sh 7
```

দেখুন:

```bash
./look.sh
```

Service-এর পেছনের ঠিকানাগুলো দেখুন:

```bash
kubectl get endpointslices -l kubernetes.io/service-name=web
```

App-টি call করুন:

```bash
./call.sh /
```

ঠিক করে দিন:

```bash
./repair.sh
```

App-টি আবার call করুন:

```bash
./call.sh /
```

সব pod `1/1`, কোনো সতর্কবার্তা কারণটি বলে না, তবু কোনো উত্তর আসে না। ঠিকানার তালিকাটি **খালি**: Service খুঁজছে `app: wep`, আর কোনো pod-এ সেই label নেই। Kubernetes একে ভুল মনে করে না। হয়তো সেসব pod এখনো আসবে।

### যে সারণি মনে রাখবেন

| যা দেখছেন | মানে | কোথায় দেখবেন |
| --- | --- | --- |
| `Pending` | কোনো node-এ জায়গা নেই | `kubectl describe pod` |
| `ImagePullBackOff` | ভুল image, ভুল tag, বা permission নেই | `kubectl describe pod` |
| `CreateContainerConfigError` | একটি ConfigMap, Secret বা key নেই | `kubectl describe pod` |
| `CrashLoopBackOff` | App চালু হয়, আবার শেষ হয়ে যায় | `kubectl logs --previous` |
| `OOMKilled`, exit code 137 | Memory-র সীমা পার হয়েছে | `kubectl describe pod` |
| `Running`, কিন্তু `0/1` | Readiness probe ব্যর্থ | `kubectl describe pod` |
| সব সুস্থ, তবু উত্তর নেই | Service-এর selector কোনো pod-এর সঙ্গে মেলে না | `kubectl get endpointslices` |

### ধাপ 4.4: Quiz

এবার সাহায্য ছাড়া। এটি যেকোনো একটি জিনিস ভাঙে। আপনি একবারই দেখতে পাবেন:

```bash
./break.sh
```

একবার দেখে নিন:

```bash
./look.sh
```

সাতটির মধ্যে কোনটি? Cluster-কে আপনার file-এর সঙ্গে মিলিয়ে উত্তর যাচাই করুন, তারপর ঠিক করুন:

```bash
kubectl diff -f app.yaml
```

ঠিক করে দিন:

```bash
./repair.sh
```

- [ ] `kubectl diff` চালানোর আগেই ভুলের নাম বলেছেন
- [ ] `CrashLoopBackOff` কেন লক্ষণ, কারণ নয়, বলতে পারেন

> **পরীক্ষার জন্য:** **Readiness** probe ব্যর্থ হলে pod-টি Service থেকে বাদ পড়ে, কিন্তু চলতে থাকে। **Liveness** probe ব্যর্থ হলে container আবার চালু করা হয়।

## লেভেল 5: নতুন version, আর ফেরার পথ

**লক্ষ্য:** release করা, আর ফিরিয়ে নেওয়া।

Version 2 build করে push করুন:

```bash
./push.sh 2
```

Deployment-কে এটি ব্যবহার করতে বলুন:

```bash
kubectl set image deployment/web "web=$IMAGE:2"
```

নতুন pod-গুলোর জন্য অপেক্ষা করুন:

```bash
kubectl rollout status deployment/web
```

App-টি call করুন:

```bash
./call.sh /
```

History দেখুন:

```bash
kubectl rollout history deployment/web
```

Version 1-এ ফিরে যান:

```bash
kubectl rollout undo deployment/web
```

আবার pod-গুলোর জন্য অপেক্ষা করুন:

```bash
kubectl rollout status deployment/web
```

App-টি আবার call করুন:

```bash
./call.sh /
```

দুটি কপি থাকলে Kubernetes একটি নতুন pod চালু করে, সেটি প্রস্তুত হওয়া পর্যন্ত অপেক্ষা করে, তারপরই পুরোনো একটি সরায়। ECS-এর মতোই এটি **rolling update**। `undo` আগের revision-এ ফিরে যায়। `kubectl` সতর্ক করে যে আপনার file এ কথা জানে না।

তাই আসল project-এ `app.yaml`-এ tag বদলাবেন, commit করবেন, আর একটি pipeline-কে তা apply করতে দেবেন। নইলে file আর cluster আলাদা গল্প বলে।

- [ ] Version 2 উত্তর দিয়েছে, তারপর আবার version 1

## লেভেল 6: আপনার pod-এর permission

**লক্ষ্য:** app-কে তার নিজের role দেওয়া, node-এর নয়।

### ধাপ 6.1: Role ছাড়া

একটি table তৈরি করুন:

```bash
aws dynamodb create-table --table-name dva-lab-visits \
  --attribute-definitions AttributeName=page,AttributeType=S \
  --key-schema AttributeName=page,KeyType=HASH --billing-mode PAY_PER_REQUEST \
  --query TableDescription.TableStatus
```

Table প্রস্তুত হওয়া পর্যন্ত অপেক্ষা করুন:

```bash
aws dynamodb wait table-exists --table-name dva-lab-visits
```

একটি visit গোনার চেষ্টা করুন:

```bash
./call.sh /visits POST
```

App-এর log পড়ুন:

```bash
kubectl logs --selector app=web --tail 3
```

App গুনতে পারছে না। Log বলছে, এর অনুমতি নেই, বা এর কোনো credential নেই। সহজ পথ হতো **node**-এর role-এ permission দেওয়া। তাহলে সেই node-এর সব pod তা পেয়ে যেত, অন্য team-এর গুলোও।

### ধাপ 6.2: Service account-এর জন্য একটি role

Pod-এর জন্য একটি trust policy লিখুন:

```bash
cat > pod-trust.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": { "Service": "pods.eks.amazonaws.com" },
      "Action": ["sts:AssumeRole", "sts:TagSession"]
    }
  ]
}
EOF
```

শুধু একটি table-এ একটি কাজের permission দিয়ে একটি policy লিখুন:

```bash
cat > pod-policy.json <<EOF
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

Role তৈরি করুন:

```bash
aws iam create-role --role-name dva-lab-pod-role --query Role.Arn \
  --assume-role-policy-document file://pod-trust.json
```

Policy-টি এতে যোগ করুন:

```bash
aws iam put-role-policy --role-name dva-lab-pod-role --policy-name visits \
  --policy-document file://pod-policy.json
```

Role-টিকে service account-এর সঙ্গে যুক্ত করুন:

```bash
aws eks create-pod-identity-association --cluster-name dva-lab \
  --namespace dva-lab --service-account web \
  --role-arn "arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-pod-role" \
  --query association.serviceAccount
```

কয়েক সেকেন্ড অপেক্ষা করুন, তারপর pod-গুলো restart করুন:

```bash
sleep 15
kubectl rollout restart deployment/web
```

নতুন pod-গুলোর জন্য অপেক্ষা করুন:

```bash
kubectl rollout status deployment/web
```

একটি visit গুনুন:

```bash
./call.sh /visits POST
```

আরেকটি গুনুন:

```bash
./call.sh /visits POST
```

Association-টি বলে: "`dva-lab` namespace-এ `web` service account সহ যেসব pod আছে, তারা এই role পাবে।" Pod তা জানতে পারে শুধু চালু হওয়ার সময়, তাই restart লাগে। App-এ কিছুই বদলাতে হয়নি: SDK নিজেই credential খুঁজে নেয়।

| | EKS Pod Identity | IRSA |
| --- | --- | --- |
| **সংযোগ** | EKS-এ একটি association | Service account-এ একটি annotation: `eks.amazonaws.com/role-arn` |
| **Trust policy** | `pods.eks.amazonaws.com`, সব cluster-এর জন্য একই | **একটি** cluster-এর OIDC provider |
| **যা লাগে** | প্রতিটি node-এ agent | IAM-এ একটি OIDC provider |
| **Fargate-এর pod** | না | হ্যাঁ |

- [ ] দর্শন গোনা হচ্ছে, অথচ node-এর role তা পারে না

> **পরীক্ষার জন্য:** "একটি pod-এর একটি table দরকার, আর অন্যদের তা পাওয়া চলবে না", এর মানে **Pod Identity** বা **IRSA**, কখনো node-এর role নয়।

## লেভেল 7: সহকর্মীদের permission

**লক্ষ্য:** কাউকে দেখতে দেওয়া, কিন্তু ছুঁতে নয়।

IAM ঠিক করে **আপনি কে**, আর Kubernetes ঠিক করে ভেতরে **আপনি কী করতে পারবেন**। **Access entry** এই দুটিকে জোড়া দেয়: এটি একটি IAM role-কে cluster-এ একটি group-এর নাম দেয়। এখানে `viewers` group শুধু পড়তে পারে:

```bash
kubectl create rolebinding viewers --clusterrole view --group viewers
```

Group-এর সদস্য Dana কী কী করতে পারে, দেখুন:

```bash
while read -r verb thing; do
  echo "$verb $thing: $(kubectl auth can-i "$verb" "$thing" --as dana --as-group viewers)"
done <<EOF
get pods
get pods/log
delete pods
get secrets
EOF
```

`--as` দিয়ে অন্য কারও নামে প্রশ্ন করা যায়। Pod ও log: হ্যাঁ। মোছা: না। আর Secret-ও না, কারণ `view` ইচ্ছা করেই সেগুলো বাদ রাখে।

আসল একজন সহকর্মীর ক্ষেত্রে এটি তাঁর role-কে group-এর সঙ্গে জোড়া দিত। পড়ুন, চালাতে হবে না:

```text
aws eks create-access-entry --cluster-name dva-lab \
  --principal-arn arn:aws:iam::111122223333:role/dana --kubernetes-groups viewers
```

`kubectl` যদি বলে **`You must be logged in to the server (Unauthorized)`**, তাহলে cluster আপনার IAM identity চেনে না: এর কোনো access entry নেই, বা আপনি যা ভাবছেন তার বদলে অন্য role ব্যবহার করছেন। আপনি কে, তা বলে দেয় `aws sts get-caller-identity`।

- [ ] IAM কী ঠিক করে আর Kubernetes কী ঠিক করে, বলতে পারেন

## কিছু ভুল হলে

| যা দেখছেন | সম্ভাব্য কারণ | যা করবেন |
| --- | --- | --- |
| `Unauthorized` | যে IAM identity cluster তৈরি করেছে, এটি সেটি নয় | `aws sts get-caller-identity`, তারপর একটি access entry |
| `kubectl` থেকে `localhost:8080`-তে `connection refused` | `kubectl`-এর কাছে cluster-এর ঠিকানা নেই | `aws eks update-kubeconfig --name dva-lab` |
| Log-এ `exec format error` | Image-টি অন্য processor-এর জন্য | `--platform "$PLATFORM"` দিয়ে build করুন |
| `No resources found in default namespace` | ভুল namespace | `set-context` command-টি আবার চালান |
| `error looking up service account` | Service account নেই | `kubectl create serviceaccount web` |
| `exceeded its progress deadline` | নতুন pod প্রস্তুত হচ্ছে না | লেভেল 4-এর সারণি |
| Association-এর পরেও permission নেই | Pod-টি association-এর চেয়ে পুরোনো | `kubectl rollout restart deployment/web` |
| `call.sh` খালি line দেখায় | কোনো pod চলছে না, বা 8080 port ব্যস্ত | শুধু `kubectl port-forward service/web 8080:80` চালিয়ে message পড়ুন |

## Clean up

`~/dva-eks-lab` folder থেকে এটি চালান, **আজই**। শুধু ল্যাবের তৈরি জিনিসই মুছবে।

```bash
source lab.env
kubectl delete namespace dva-lab
aws eks list-pod-identity-associations --cluster-name dva-lab \
  --query "associations[].[associationId]" --output text > associations.txt
while read -r id; do
  aws eks delete-pod-identity-association --cluster-name dva-lab \
    --association-id "$id" --query association.associationId
done < associations.txt
eksctl delete cluster --name dva-lab --region "$AWS_REGION" --wait
aws iam delete-role-policy --role-name dva-lab-pod-role --policy-name visits
aws iam delete-role --role-name dva-lab-pod-role
aws dynamodb delete-table --table-name dva-lab-visits --query TableDescription.TableName
aws ecr delete-repository --repository-name dva-lab-pod --force --query repository.repositoryName
```

Cluster মুছতে প্রায় 10 থেকে 15 মিনিট লাগে। **অপেক্ষা করুন**, আর যাচাই করুন যে কিছু বাকি নেই:

```bash
aws eks list-clusters --query "clusters[?starts_with(@, 'dva-lab')]"
aws ec2 describe-instances --filters Name=instance-state-name,Values=running \
  "Name=tag:aws:eks:cluster-name,Values=dva-lab" --query "Reservations[].Instances[].InstanceId"
aws cloudformation describe-stacks \
  --query "Stacks[?starts_with(StackName, 'eksctl-dva-lab')].StackName"
aws dynamodb list-tables --query "TableNames[?starts_with(@, 'dva-lab')]"
aws ecr describe-repositories \
  --query "repositories[?starts_with(repositoryName, 'dva-lab')].repositoryName"
rm -f lab.env associations.txt
```

পাঁচটিই খালি আসার কথা, যদি না অন্য ল্যাবের resource থেকে থাকে। কোনো stack থেকে গেলে CloudFormation console-এ খুলে কারণ পড়ুন।

- [ ] Cluster ও তার instance-গুলো আর নেই

## Flashcards

- ECS-এর ভাষায় pod কী? :: একটি task: এক বা একাধিক container সহ একটি চালু কপি
- Deployment কী করে? :: যতগুলো pod চাওয়া হয়েছে ততগুলো চালু রাখে, আর release-এর সময় ধাপে ধাপে বদলায়।
- Service কীভাবে তার pod খুঁজে পায়? :: শুধু label দিয়ে, তার selector ব্যবহার করে
- `ImagePullBackOff` মানে কী? :: Image আনা যাচ্ছে না: ভুল নাম, ভুল tag, বা permission নেই।
- `CrashLoopBackOff` মানে কী? :: App বারবার চালু হয়ে শেষ হয়ে যাচ্ছে। কারণ আছে `kubectl logs --previous`-এ।
- `OOMKilled` সহ exit code 137 মানে কী? :: Container তার সীমার চেয়ে বেশি memory ব্যবহার করেছে।
- `Pending` সাধারণত কী বোঝায়? :: কোনো node-এ চাওয়া CPU বা memory খালি নেই।
- `Running`, কিন্তু `0/1`? :: Readiness probe ব্যর্থ, আর pod কোনো traffic পাচ্ছে না।
- Liveness probe ব্যর্থ হলে কী হয়? :: Container আবার চালু করা হয়।
- সব pod সুস্থ, কিন্তু উত্তর নেই? :: EndpointSlice দেখুন। খালি হলে selector আর label মিলছে না।
- Release কীভাবে ফিরিয়ে নেবেন? :: `kubectl rollout undo deployment/NAME`
- একটি pod কীভাবে নিজের AWS permission পায়? :: EKS Pod Identity বা IRSA দিয়ে, তার service account-এর মাধ্যমে
- `kubectl` থেকে `Unauthorized` মানে কী? :: Cluster আপনার IAM identity চেনে না। একটি access entry লাগবে।

## Sources

- [Pod lifecycle](https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/)
- [Deployments](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/)
- [Debug Services](https://kubernetes.io/docs/tasks/debug/debug-application/debug-service/)
- [Requests and limits](https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/)
- [EKS Pod Identity](https://docs.aws.amazon.com/eks/latest/userguide/pod-identities.html)
- [Access entries](https://docs.aws.amazon.com/eks/latest/userguide/access-entries.html)
- [Troubleshooting Amazon EKS](https://docs.aws.amazon.com/eks/latest/userguide/troubleshooting.html)
- [Amazon EKS pricing](https://aws.amazon.com/eks/pricing/)

## Question 1

**Domain:** Troubleshooting and Optimization
**Topic:** Pod status

একটি release-এর পর নতুন pod-গুলো `ImagePullBackOff` দেখাচ্ছে। পুরোনো pod-গুলো এখনো উত্তর দিচ্ছে।

সবচেয়ে সম্ভাব্য (MOST likely) কারণ কী?

- A. Application-এর তার সীমার চেয়ে বেশি memory লাগে
- B. Manifest-এ এমন একটি image tag আছে, যা repository-তে নেই
- C. Liveness probe ব্যর্থ হচ্ছে
- D. Service-এর selector ভুল

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Node image আনতে পারছে না, তাই application চালুই হয়নি। বেশি memory লাগলে `OOMKilled` দেখায়, আর liveness probe ব্যর্থ হলে চালু container বারবার restart হয়। ভুল selector কোনো pod-এর status বদলায় না।

</details>

## Question 2

**Domain:** Troubleshooting and Optimization
**Topic:** Crash loops

একটি pod `CrashLoopBackOff` অবস্থায় আছে। এইমাত্র যে চেষ্টাটি শেষ হলো, developer তার error message দেখতে চান।

Developer কোন command ব্যবহার করবেন?

- A. `kubectl logs POD --previous`
- B. `kubectl rollout history deployment/NAME`
- C. `kubectl get endpointslices`
- D. `kubectl scale deployment/NAME --replicas 0`

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** `--previous` শেষ restart-এর আগের container-এর log দেখায়, আর কারণ সেখানেই থাকে। Rollout history release-এর তালিকা দেয়, EndpointSlice দেখায় Service-এর পেছনের ঠিকানা, আর শূন্যে scale করলে শুধু pod সরে যায়।

</details>

## Question 3

**Domain:** Troubleshooting and Optimization
**Topic:** Services

একটি Deployment-এর সব pod `Running` ও `1/1`। Service-এ পাঠানো request-এর উত্তর আসে না, আর এর EndpointSlice-এ কোনো ঠিকানা নেই।

Developer-এর কী যাচাই করা উচিত?

- A. Node-এর আকার
- B. Image-এর tag
- C. Memory-র সীমা
- D. Service-এর selector pod-এর label-এর সঙ্গে মেলে কি না

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Service শুধু label দিয়ে pod খুঁজে পায়। না মিললে সব pod সুস্থ থাকলেও তার তালিকা খালি থাকে। ছোট node-এর ফল `Pending`, ভুল tag-এর ফল `ImagePullBackOff`, আর কম সীমার ফল `OOMKilled`।

</details>

## Question 4

**Domain:** Security
**Topic:** Permissions for pods

কয়েকটি team একটি EKS cluster-এর node ভাগ করে ব্যবহার করে। একটি application-এর একটি S3 bucket পড়া দরকার। অন্য application-গুলোর access থাকা চলবে না।

Developer-এর কী করা উচিত?

- A. Node-এর role-এ permission যোগ করা
- B. একজন IAM user-এর access key একটি ConfigMap-এ রাখা
- C. একটি IAM role তৈরি করে EKS Pod Identity দিয়ে application-টির service account-এর সঙ্গে জোড়া দেওয়া
- D. Bucket-টি public করে অন্য application-গুলোকে IP address দিয়ে আটকানো

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Pod Identity অস্থায়ী credential দেয় শুধু সেই service account-এর pod-গুলোকে। Node-এর role অন্য pod-ও ব্যবহার করতে পারত। ConfigMap-এ রাখা দীর্ঘমেয়াদি key অনেকে পড়তে পারে, আর public bucket সারা দুনিয়ার জন্য খোলা।

</details>

## Question 5

**Domain:** Testing and Deployment
**Topic:** Probes

একটি application চালু হওয়ার পর উত্তর দিতে 40 সেকেন্ড সময় নেয়। Release-এর সময় ব্যবহারকারীরা কিছুক্ষণ error দেখেন। Application নিজে কখনো আটকে যায় না।

কোন পরিবর্তন সমস্যাটির সমাধান করে?

- A. এমন liveness probe, যা 10 সেকেন্ড পর container restart করে
- B. এমন readiness probe, যা application উত্তর দিতে পারলে তবেই সফল হয়
- C. Memory-র সীমা বাড়ানো
- D. দ্বিতীয় একটি namespace

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Readiness probe সফল না হওয়া পর্যন্ত pod কোনো request পায় না, আর rollout পুরোনো একটি pod রেখে দেয়। 10 সেকেন্ডের liveness probe application প্রস্তুত হওয়ার আগেই বারবার restart করত। Traffic কখন আসবে, তার ওপর memory বা namespace-এর প্রভাব নেই।

</details>
