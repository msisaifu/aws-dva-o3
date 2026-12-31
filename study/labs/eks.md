# EKS lab: from zero to advanced

**Domains:** Troubleshooting and Optimization, Testing and Deployment, Security

In this lab you write a Kubernetes manifest, run it on a small Amazon EKS cluster, and then break it in seven ways. Each time you see a different symptom, and you learn to name the mistake from it. That's how troubleshooting questions work, and it's also a big part of the daily work with Kubernetes. The app comes in **Python, Node.js and Rust**: choose the one you like.

```flow
**Levels 1 to 2:** an image, a manifest, a running app
**Level 3:** what Kubernetes does by itself
**Level 4:** seven mistakes, seven symptoms
**Level 5:** a new version, and the way back
**Levels 6 to 7:** permissions for your pods, and for your colleagues
```

## Objectives

- [ ] Read a manifest, and translate it into the words of Amazon ECS
- [ ] Tell a readiness probe from a liveness probe by what happens
- [ ] Name a mistake from the status of a pod
- [ ] Find the reason with `describe`, `logs --previous` and `get endpointslices`
- [ ] Roll a release back
- [ ] Give a pod its own IAM role with EKS Pod Identity

## Level 0: Get ready

### What you need

- An AWS account that you use for learning, never one that runs real systems
- An IAM identity that may manage EKS, EC2, CloudFormation, ECR, DynamoDB and IAM roles. Don't use the root user.
- [Docker Desktop](https://docs.docker.com/get-started/get-docker/) or another Docker engine, and it must be running
- [`kubectl`](https://kubernetes.io/docs/tasks/tools/) and [`eksctl`](https://docs.aws.amazon.com/eks/latest/eksctl/installation.html)
- AWS CLI version 2, `curl`, and a terminal running bash or zsh. On Windows, use WSL.

> **Choose your language** with the tabs on any code block: Python, Node.js or Rust. The code changes, and the commands stay the same. You don't need to install the language, because it is inside the image.

> **Cost: this is the most expensive lab of the course.** The cluster costs US$0.10 an hour in Singapore, and two small nodes with their disks and public addresses about US$0.06 more. Two hours are about US$0.35, but a forgotten cluster costs more than US$110 a month. **Do the clean-up on the same day.** There is no load balancer and no NAT gateway.

> **Without costs:** Levels 1 to 5 and 7 also work on your own computer with [kind](https://kind.sigs.k8s.io/). Skip Step 0.2, the two `aws ecr` commands, and Level 6. Write `export IMAGE=dva-lab-pod` at the end of `lab.env`, run `kind create cluster`, and in `push.sh` replace `docker push` with `kind load docker-image`. If that fails with `content digest … not found`, save the image with `docker image save` and load the file with `kind load image-archive`. At the end, `kind delete cluster` removes everything.

### Step 0.1: Make a folder and a settings file

```bash
mkdir -p ~/dva-eks-lab
cd ~/dva-eks-lab
```

Save this as `lab.env`:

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

Load the settings:

```bash
source lab.env
```

Check which account and identity you are using:

```bash
aws sts get-caller-identity
```

Show the kind of server for the nodes:

```bash
echo "$NODE"
```

If the ARN ends in `:root`, stop and switch to another identity. The nodes get the same kind of processor as your computer, so that your images fit.

> **Each time you open a new terminal**, run `cd ~/dva-eks-lab` and then `source lab.env`.

### Step 0.2: Create the cluster

Describe the cluster in a file:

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

Create the cluster:

```bash
eksctl create cluster -f cluster.yaml
```

This takes about 15 to 20 minutes. Continue with Level 1 in a second terminal meanwhile.

When it's ready, list the nodes:

```bash
kubectl get nodes
```

- **AWS** runs the control plane: the API server and the database behind it.
- The two **nodes** are EC2 instances in your account. Your pods run there.
- `eksctl` also wrote the address into `~/.kube/config`, so `kubectl` knows where to go.

- [ ] `kubectl get nodes` shows two nodes with the status `Ready`

## Level 1: The image

**Goal:** store an app in Amazon ECR.

The app greets, counts visits in DynamoDB, and has two addresses for health checks. Two settings are there for later: without `TABLE_NAME` it refuses to start, and `CACHE_MB` makes it use memory.

::: python
Save this as `app.py`:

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

Save this as `package.json`:

```json
{
  "name": "dva-eks-lab",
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

The first build takes several minutes, because Docker compiles every dependency.
:::

Save this as `push.sh`:

```bash
#!/bin/bash
docker build --platform "$PLATFORM" --provenance=false \
  --build-arg VERSION="$1" -t "$IMAGE:$1" . && docker push "$IMAGE:$1"
```

Allow the script to run, and create the repository:

```bash
chmod +x push.sh
aws ecr create-repository --repository-name dva-lab-pod \
  --image-tag-mutability IMMUTABLE --query repository.repositoryUri
```

Sign in to the registry:

```bash
aws ecr get-login-password | docker login --username AWS \
  --password-stdin "${IMAGE%/*}"
```

Build and push version 1:

```bash
./push.sh 1
```

- [ ] The image with the tag `1` is in ECR

## Level 2: The manifest

**Goal:** describe what you want, and let the cluster do it.

### Step 2.1: Write it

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

You know most of this from Amazon ECS:

| Kubernetes | Amazon ECS | Here |
| --- | --- | --- |
| **Pod** | Task | One copy of the app |
| **Deployment** | Service | "Always two copies, please" |
| `template` | Task definition | Image, settings, memory |
| **Service** | Target group, Service Connect | One address for all ready pods |
| **ConfigMap** | Parameter Store | Settings that aren't secret |
| **Namespace** | No exact match | A room for your things |
| **Service account** with Pod Identity | Task role | Permissions for your code |

Pay attention to the **labels**. The Service finds its pods only by `app: web`. Nothing else connects them.

### Step 2.2: Apply it

Create a namespace:

```bash
kubectl create namespace dva-lab
```

Use it for every command from now on:

```bash
kubectl config set-context --current --namespace dva-lab
```

Create a service account for the app:

```bash
kubectl create serviceaccount web
```

Check the file first:

```bash
kubectl apply -f app.yaml --dry-run=server
```

Apply it:

```bash
kubectl apply -f app.yaml
```

Wait for the pods:

```bash
kubectl rollout status deployment/web
```

List them:

```bash
kubectl get pods
```

`--dry-run=server` lets the cluster check the file without changing anything. `rollout status` waits until all copies are ready. In the list, `READY 1/1` means: one of one container is ready.

### Step 2.3: Call it

The Service has an address only inside the cluster. `port-forward` builds a tunnel from your computer, so you don't need a load balancer:

Save this as `call.sh`:

```bash
#!/bin/bash
kubectl port-forward service/web 8080:80 > /dev/null 2>&1 &
sleep 3
curl -s --max-time 5 -X "${2:-GET}" "http://localhost:8080$1"
echo
kill $! 2> /dev/null
```

Call the app:

```bash
chmod +x call.sh
./call.sh /
```

Look at the Service:

```bash
kubectl get service web
```

List the addresses behind it:

```bash
kubectl get endpointslices -l kubernetes.io/service-name=web
```

The last command shows the addresses of the pods behind the Service. Remember it: it will find a mistake that nothing else shows.

- [ ] The app greets you with the text from the ConfigMap
- [ ] You can name the ECS word for Pod, Deployment and Service

## Level 3: What Kubernetes does by itself

**Goal:** see the difference between a wish and a command.

Delete a pod, and look again:

```bash
kubectl get pods
```

Delete the first one:

```bash
kubectl delete "$(kubectl get pods -o name | head -n 1)"
```

Look again:

```bash
kubectl get pods
```

There are two again, one of them with a new name. You never said "start a pod". You said "there should be two", and the Deployment compares that with reality, all the time. An ECS service does the same.

Three copies are one line:

```bash
kubectl scale deployment/web --replicas 3
```

Wait for the new pod:

```bash
kubectl rollout status deployment/web
```

Count the copies:

```bash
kubectl get deployment web
```

Now apply your file again:

```bash
kubectl apply -f app.yaml
```

The last command brings back **two**, because that's what the file says. What you change by hand lasts until the next `apply`.

- [ ] The deleted pod was replaced
- [ ] You can say why the third copy disappeared

## Level 4: Seven mistakes, seven symptoms

**Goal:** name the mistake from its symptom.

Save this as `break.sh`:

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

Save this as `look.sh`:

```bash
#!/bin/bash
sleep 25
kubectl get pods
pod=$(kubectl get pods --sort-by .metadata.creationTimestamp -o name | tail -n 1)
echo "--- $pod"
kubectl get events --field-selector "type=Warning,involvedObject.name=${pod#*/}" \
  --output custom-columns=REASON:.reason,MESSAGE:.message
```

Save this as `repair.sh`:

```bash
#!/bin/bash
kubectl apply -f app.yaml > /dev/null
kubectl rollout status deployment/web
```

`repair.sh` only applies your file again. For each mistake: break it, look, and **decide for yourself** what's wrong before you read on.

### Step 4.1: Three pods that never start

Make mistake 1:

```bash
chmod +x break.sh look.sh repair.sh
./break.sh 1
```

Look at it, and decide what is wrong:

```bash
./look.sh
```

Repair it:

```bash
./repair.sh
```

Make mistake 2:

```bash
./break.sh 2
```

Look at it:

```bash
./look.sh
```

Repair it:

```bash
./repair.sh
```

Make mistake 4:

```bash
./break.sh 4
```

Look at it:

```bash
./look.sh
```

Repair it:

```bash
./repair.sh
```

1. **`ErrImagePull`, `ImagePullBackOff`:** the image can't be fetched. Here the tag `99` doesn't exist. Other causes: a typing error in the name, or a node without permission for the repository.
2. **`CreateContainerConfigError`:** a setting is missing. The event names the key: `greetings` instead of `greeting`.
3. **`Pending`, `FailedScheduling`:** no node has 100 free CPUs. The app isn't at fault at all. Ask for less, or add bigger nodes.

Did you notice? In all three cases, **both old pods kept running**. A rollout removes an old pod only when a new one is ready.

### Step 4.2: Two pods that start and die

Make mistake 6:

```bash
./break.sh 6
```

Look at it:

```bash
./look.sh
```

`CrashLoopBackOff` isn't a cause. It only says: "the app keeps ending, and I'm waiting longer and longer before I try again." The cause is in the log of the **previous** try:

Save this as `last-words.sh`:

```bash
#!/bin/bash
pod=$(kubectl get pods --sort-by .metadata.creationTimestamp -o name | tail -n 1)
kubectl logs "$pod" --previous
kubectl get "$pod" --output \
  jsonpath='{.status.containerStatuses[0].lastState.terminated.reason}{" "}'
kubectl get "$pod" --output \
  jsonpath='{.status.containerStatuses[0].lastState.terminated.exitCode}{"\n"}'
```

Read the last words of the app:

```bash
chmod +x last-words.sh
./last-words.sh
```

Repair it:

```bash
./repair.sh
```

The app says it itself: `TABLE_NAME is missing`, exit code 1. Now a second one, which looks the same at first:

```bash
./break.sh 5
```

Look at it:

```bash
./look.sh
```

Read its last words:

```bash
./last-words.sh
```

Repair it:

```bash
./repair.sh
```

This time the log says nothing useful, because the app had no time to complain. You only see that `RESTARTS` grows. But the reason is **`OOMKilled`** and the exit code **137**: it wanted more memory than its limit of 256 MiB. Raise the limit, or find out why it needs so much.

### Step 4.3: Two that look healthy

Make mistake 3:

```bash
./break.sh 3
```

Look at it:

```bash
./look.sh
```

Wait for the rollout:

```bash
kubectl rollout status deployment/web --timeout 90s
```

Repair it:

```bash
./repair.sh
```

`Running`, but `0/1`: the app works, and nobody asks it anything, because the readiness probe knocks on port 9090. After `progressDeadlineSeconds`, the rollout reports a failure. It doesn't go back by itself. Amazon ECS can do that, if you switch on the circuit breaker **with rollback**.

Now make mistake 7:

```bash
./break.sh 7
```

Look at it:

```bash
./look.sh
```

List the addresses behind the Service:

```bash
kubectl get endpointslices -l kubernetes.io/service-name=web
```

Call the app:

```bash
./call.sh /
```

Repair it:

```bash
./repair.sh
```

Call the app again:

```bash
./call.sh /
```

All pods are `1/1`, no warning explains it, and still no answer arrives. The list of addresses is **empty**: the Service looks for `app: wep`, and no pod has that label. Kubernetes doesn't see a mistake there. Perhaps those pods are still coming.

### The table to remember

| What you see | What it means | Look here |
| --- | --- | --- |
| `Pending` | No node has room | `kubectl describe pod` |
| `ImagePullBackOff` | Wrong image, wrong tag, or no permission | `kubectl describe pod` |
| `CreateContainerConfigError` | A ConfigMap, a Secret or a key is missing | `kubectl describe pod` |
| `CrashLoopBackOff` | The app starts and ends | `kubectl logs --previous` |
| `OOMKilled`, exit code 137 | Over the memory limit | `kubectl describe pod` |
| `Running`, but `0/1` | The readiness probe fails | `kubectl describe pod` |
| Everything healthy, no answer | The Service's selector matches no pod | `kubectl get endpointslices` |

### Step 4.4: The quiz

Now without help. This breaks something at random. You have one look:

```bash
./break.sh
```

Take your look:

```bash
./look.sh
```

Which of the seven is it? Check your answer by comparing the cluster with your file, then repair it:

```bash
kubectl diff -f app.yaml
```

Repair it:

```bash
./repair.sh
```

- [ ] You named the mistake before you ran `kubectl diff`
- [ ] You can say why `CrashLoopBackOff` is a symptom and not a cause

> **For the exam:** a failed **readiness** probe takes the pod out of the Service, and it keeps running. A failed **liveness** probe restarts the container.

## Level 5: A new version, and the way back

**Goal:** release, and undo.

Build and push version 2:

```bash
./push.sh 2
```

Tell the Deployment to use it:

```bash
kubectl set image deployment/web "web=$IMAGE:2"
```

Wait for the new pods:

```bash
kubectl rollout status deployment/web
```

Call the app:

```bash
./call.sh /
```

Look at the history:

```bash
kubectl rollout history deployment/web
```

Go back to version 1:

```bash
kubectl rollout undo deployment/web
```

Wait for the pods again:

```bash
kubectl rollout status deployment/web
```

Call the app again:

```bash
./call.sh /
```

With two copies, Kubernetes starts one new pod, waits until it's ready, and only then removes an old one. That's a **rolling update**, as in ECS. `undo` goes back to the revision before. `kubectl` warns you that your file doesn't know about it.

That's why, in a real project, you'd change the tag in `app.yaml`, commit it, and let a pipeline apply it. Otherwise the file and the cluster tell different stories.

- [ ] Version 2 answered, and then version 1 again

## Level 6: Permissions for your pods

**Goal:** give the app its own role, not the node's.

### Step 6.1: Without a role

Create a table:

```bash
aws dynamodb create-table --table-name dva-lab-visits \
  --attribute-definitions AttributeName=page,AttributeType=S \
  --key-schema AttributeName=page,KeyType=HASH --billing-mode PAY_PER_REQUEST \
  --query TableDescription.TableStatus
```

Wait until it is ready:

```bash
aws dynamodb wait table-exists --table-name dva-lab-visits
```

Try to count a visit:

```bash
./call.sh /visits POST
```

Read the app's log:

```bash
kubectl logs --selector app=web --tail 3
```

The app can't count. The log says that it isn't authorised, or that it has no credentials. The easy way out would be to give the permission to the **node's** role. Then every pod on that node would have it, also those of other teams.

### Step 6.2: A role for the service account

Write a trust policy for pods:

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

Write a policy that allows one action on one table:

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

Create the role:

```bash
aws iam create-role --role-name dva-lab-pod-role --query Role.Arn \
  --assume-role-policy-document file://pod-trust.json
```

Attach the policy to it:

```bash
aws iam put-role-policy --role-name dva-lab-pod-role --policy-name visits \
  --policy-document file://pod-policy.json
```

Connect the role to the service account:

```bash
aws eks create-pod-identity-association --cluster-name dva-lab \
  --namespace dva-lab --service-account web \
  --role-arn "arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-pod-role" \
  --query association.serviceAccount
```

Wait a few seconds, then restart the pods:

```bash
sleep 15
kubectl rollout restart deployment/web
```

Wait for the new pods:

```bash
kubectl rollout status deployment/web
```

Count a visit:

```bash
./call.sh /visits POST
```

Count another one:

```bash
./call.sh /visits POST
```

The association says: "pods in the namespace `dva-lab` with the service account `web` get this role." A pod learns about it only when it starts, so the restart is needed. You changed nothing in the app: the SDK finds the credentials by itself.

| | EKS Pod Identity | IRSA |
| --- | --- | --- |
| **Connection** | An association in EKS | An annotation at the service account: `eks.amazonaws.com/role-arn` |
| **Trust policy** | `pods.eks.amazonaws.com`, the same for every cluster | The OIDC provider of **one** cluster |
| **Needs** | The agent on each node | An OIDC provider in IAM |
| **Pods on Fargate** | No | Yes |

- [ ] The visits are counted, and the node's role can't do it

> **For the exam:** "one pod needs access to a table, and the others must not have it" means **Pod Identity** or **IRSA**, never the node's role.

## Level 7: Permissions for your colleagues

**Goal:** let somebody look, but not touch.

IAM decides **who you are**, and Kubernetes decides **what you may do** inside. An **access entry** connects the two: it gives an IAM role a group name in the cluster. The group `viewers` may only read here:

```bash
kubectl create rolebinding viewers --clusterrole view --group viewers
```

Ask what Dana, a member of the group, may do:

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

`--as` lets you ask in somebody else's name. Pods and logs: yes. Deleting: no. And Secrets: no either, because `view` leaves them out on purpose.

For a real colleague, this would connect their role to the group. Read it, you don't need to run it:

```text
aws eks create-access-entry --cluster-name dva-lab \
  --principal-arn arn:aws:iam::111122223333:role/dana --kubernetes-groups viewers
```

If `kubectl` says **`You must be logged in to the server (Unauthorized)`**, the cluster doesn't know your IAM identity: it has no access entry, or you're using another role than you think. `aws sts get-caller-identity` tells you who you are.

- [ ] You can say what IAM decides and what Kubernetes decides

## When something goes wrong

| What you see | Likely cause | What to do |
| --- | --- | --- |
| `Unauthorized` | Another IAM identity than the one that created the cluster | `aws sts get-caller-identity`, then an access entry |
| `connection refused` to `localhost:8080` from `kubectl` | `kubectl` has no cluster address | `aws eks update-kubeconfig --name dva-lab` |
| `exec format error` in the log | The image is for another processor | Build with `--platform "$PLATFORM"` |
| `No resources found in default namespace` | The wrong namespace | Repeat the `set-context` command |
| `error looking up service account` | The service account is missing | `kubectl create serviceaccount web` |
| `exceeded its progress deadline` | New pods don't get ready | The table in Level 4 |
| Still no permission after the association | The pod is older than the association | `kubectl rollout restart deployment/web` |
| `call.sh` prints an empty line | No pod is running, or port 8080 is busy | Run `kubectl port-forward service/web 8080:80` by itself and read the message |

## Clean up

Run this from the `~/dva-eks-lab` folder, **today**. It deletes only what the lab created.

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

Deleting the cluster takes about 10 to 15 minutes. **Wait for it**, and check that nothing is left:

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

All five should come back empty, unless you still have resources from another lab. If a stack is left, open it in the CloudFormation console and read why.

- [ ] The cluster and its instances are gone

## Flashcards

- What is a pod in the words of ECS? :: A task: one running copy with one or more containers
- What does a Deployment do? :: It keeps the wanted number of pods running and replaces them step by step in a release.
- How does a Service find its pods? :: Only by labels, with its selector
- What does `ImagePullBackOff` mean? :: The image can't be fetched: wrong name, wrong tag or no permission.
- What does `CrashLoopBackOff` mean? :: The app starts and ends again and again. The cause is in `kubectl logs --previous`.
- What does exit code 137 with `OOMKilled` mean? :: The container used more memory than its limit.
- What does `Pending` usually mean? :: No node has enough free CPU or memory for the request.
- `Running`, but `0/1`? :: The readiness probe fails, and the pod gets no traffic.
- What happens when a liveness probe fails? :: The container is restarted.
- All pods are healthy, but no answer? :: Look at the EndpointSlices. If they're empty, the selector doesn't match the labels.
- How do you undo a release? :: `kubectl rollout undo deployment/NAME`
- How does one pod get its own AWS permissions? :: With EKS Pod Identity or IRSA, through its service account
- What does `Unauthorized` from `kubectl` mean? :: The cluster doesn't know your IAM identity. It needs an access entry.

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

After a release, new pods show `ImagePullBackOff`. The old pods still answer.

What is the MOST likely cause?

- A. The application needs more memory than its limit
- B. The manifest names an image tag that doesn't exist in the repository
- C. The liveness probe fails
- D. The Service has the wrong selector

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The node can't fetch the image, so the application never started. Too much memory shows `OOMKilled`, and a failed liveness probe shows restarts of a running container. A wrong selector doesn't change the status of any pod.

</details>

## Question 2

**Domain:** Troubleshooting and Optimization
**Topic:** Crash loops

A pod is in `CrashLoopBackOff`. The developer wants to see the error message of the attempt that has just ended.

Which command should the developer use?

- A. `kubectl logs POD --previous`
- B. `kubectl rollout history deployment/NAME`
- C. `kubectl get endpointslices`
- D. `kubectl scale deployment/NAME --replicas 0`

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** `--previous` shows the log of the container before the last restart, and that's where the reason is. The rollout history lists releases, EndpointSlices show addresses behind a Service, and scaling to zero only removes the pods.

</details>

## Question 3

**Domain:** Troubleshooting and Optimization
**Topic:** Services

All pods of a Deployment are `Running` and `1/1`. Requests to the Service get no answer, and its EndpointSlices contain no addresses.

What should the developer check?

- A. The size of the nodes
- B. The image's tag
- C. The memory limit
- D. Whether the Service's selector matches the labels of the pods

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** A Service finds pods only by labels. Without a match, its list stays empty although all pods are healthy. Small nodes lead to `Pending`, a wrong tag to `ImagePullBackOff`, and a low limit to `OOMKilled`.

</details>

## Question 4

**Domain:** Security
**Topic:** Permissions for pods

Several teams share the nodes of an EKS cluster. One application needs to read an S3 bucket. The other applications must not have access.

What should the developer do?

- A. Add the permission to the role of the nodes
- B. Store access keys of an IAM user in a ConfigMap
- C. Create an IAM role, and connect it to the application's service account with EKS Pod Identity
- D. Make the bucket public, and block the other applications by IP address

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Pod Identity gives temporary credentials only to pods with that service account. The node's role would be available to other pods too. Long-lived keys in a ConfigMap can be read by many, and a public bucket is open to the whole world.

</details>

## Question 5

**Domain:** Testing and Deployment
**Topic:** Probes

An application needs 40 seconds after its start until it can answer. During releases, users see errors for a short time. The application itself never hangs.

Which change solves the problem?

- A. A liveness probe that restarts the container after 10 seconds
- B. A readiness probe that succeeds only when the application can answer
- C. A higher memory limit
- D. A second namespace

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Until the readiness probe succeeds, the pod gets no requests, and the rollout keeps an old pod. A liveness probe after 10 seconds would restart the application again and again before it's ready. Memory and namespaces don't influence when traffic arrives.

</details>
