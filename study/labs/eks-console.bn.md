# AWS console-এ EKS ল্যাব

**Domains:** Troubleshooting and Optimization, Testing and Deployment, Security

এটি EKS ল্যাবের console সংস্করণ, আর এতে কোনো খরচ নেই। Amazon EKS cluster তৈরির form-টি আপনি দেখবেন, কিন্তু **cluster তৈরি করবেন না**, কারণ cluster-এর খরচ ঘণ্টা হিসেবে। তার বদলে CloudShell-এ ছোট একটি Kubernetes অনুশীলন-cluster চালু করবেন, তার জন্য একটি manifest লিখবেন, আর সাতভাবে ভাঙবেন। প্রতিবার আলাদা একটি লক্ষণ দেখবেন, আর লক্ষণ দেখে ভুলের নাম বলতে শিখবেন। **প্রতিটি লেভেল শুরু হয় তত্ত্ব দিয়ে, তারপর সেটি হাতে-কলমে করবেন।** App আছে **Python ও Node.js**-এ।

```flow
**লেভেল 0:** EKS-এর form, আর বিনামূল্যের একটি অনুশীলন-cluster
**লেভেল 1 থেকে 2:** একটি app, একটি manifest, চলমান pod
**লেভেল 3:** Kubernetes নিজে থেকে যা করে
**লেভেল 4:** সাতটি ভুল, সাতটি লক্ষণ
**লেভেল 5:** নতুন version, আর ফেরার পথ
**লেভেল 6 থেকে 7:** আপনার pod-এর ও সহকর্মীদের permission
```

লেভেলগুলোর নম্বর ও বিষয় [CLI সংস্করণের](eks.bn.html) মতোই, যেখানে আসল cluster ব্যবহার হয়। আগে এই পাতাটি করুন: তাহলে CLI সংস্করণের দামি ঘণ্টাগুলো ভালো কাজে লাগবে।

## Objectives

- [ ] একটি manifest পড়া, আর Amazon ECS-এর ভাষায় অনুবাদ করা
- [ ] কী ঘটে তা দেখে readiness probe আর liveness probe আলাদা করা
- [ ] Pod-এর status দেখে ভুলের নাম বলা
- [ ] Event, শেষ state ও `get endpointslices` দিয়ে কারণ খোঁজা
- [ ] একটি release ফিরিয়ে নেওয়া
- [ ] EKS Pod Identity দিয়ে একটি pod কীভাবে নিজের IAM role পায়, বোঝানো

## লেভেল 0: প্রস্তুতি

### যা যা লাগবে

- শেখার জন্য আলাদা একটি AWS account। যে account-এ আসল system চলে, সেটি কখনো নয়।
- এমন একটি IAM identity, যা CloudShell ব্যবহার করতে, EKS console খুলতে, আর একটি IAM role তৈরি করতে পারে। Root user ব্যবহার করবেন না।
- একটি web browser। কিছু install করতে হয় না। Console-এর ভেতরের terminal, CloudShell-এ Docker, Python ও `kubectl` আগে থেকেই আছে।

> যেকোনো code block-এর ওপরের ট্যাব থেকে **আপনার ভাষা বেছে নিন**: Python বা Node.js। শেষ পর্যন্ত সেটিই রাখুন।

> **খরচ:** শূন্য, যতক্ষণ আপনি EKS-এর form-এ **Create না চাপেন**। আসল cluster-এর খরচ ঘণ্টায় US$0.10, আর সঙ্গে তার node-এর খরচ। ভুলে গেলে শুধু cluster-এর জন্যই মাসে US$70-এর বেশি।

### তত্ত্ব: কে কী চালায়

একটি Kubernetes cluster-এর দুটি অংশ:

- **Control plane** হলো মস্তিষ্ক। আপনি কী চান তা এটি রাখে, প্রতিটি pod কোথায় চলবে ঠিক করে, আর চাওয়া ও বাস্তব সারাক্ষণ মিলিয়ে দেখে। EKS-এ এটি চালায় **AWS**।
- **Node** হলো সেই server, যেখানে আপনার container চলে। EKS-এ সেগুলো আপনার account-এর EC2 instance, বা AWS Fargate। **EKS Auto Mode**-এ instance-গুলোর দেখাশোনাও AWS করে।

আপনার অনুশীলন-cluster-এ **আসল control plane** আছে: k3s, ছোট একটি Kubernetes। CloudShell তাকে container চালু করতে দেয় না, তাই ছোট একটি script node-এর অভিনয় করে। এটি কোনো container চালু করে না, আর আসল node যা জানাত, control plane-কে তা-ই জানায়। `kubectl`-এ যা দেখবেন, সবই আসল Kubernetes থেকে আসে।

### ধাপ 0.1: EKS-এর form দেখুন

1. AWS console-এ sign in করুন, ওপরে ডান দিকের Region menu খুলে **Asia Pacific (Singapore)**, `ap-southeast-1` বেছে নিন।
2. **Elastic Kubernetes Service** খুলুন, **Clusters**, তারপর **Create cluster** বেছে নিন।

![নতুন cluster-এর form। Quick configuration EKS Auto Mode ব্যবহার করে।](images/eks/create.webp)

3. Form-টি ওপর থেকে নিচ পর্যন্ত পড়ুন। একটি নাম, একটি Kubernetes version, দুটি IAM role, আর network পাবেন।
4. **View quick configuration defaults** খুলে তিনটি লাইন খুঁজুন, যা পরীক্ষায় প্রায়ই আসে:

| Setting | এর মানে |
| --- | --- |
| Cluster endpoint access: public and private | আপনার computer internet দিয়ে API server-এ পৌঁছাতে পারে, আর node-গুলো পৌঁছায় VPC-র ভেতর দিয়ে |
| Authentication mode: EKS API | মানুষ ঢোকে **access entry** দিয়ে, cluster-এর ভেতরের পুরোনো তালিকা (`aws-auth`) দিয়ে নয় |
| Cluster creator has admin access | যে cluster তৈরি করে, সে ভেতরে সবকিছু করতে পারে, আর শুরুতে অন্য কেউ ঢুকতে পারে না |

5. **Cancel চাপুন।**

Screenshot-গুলো 2026 সালের ডিসেম্বরে নেওয়া। AWS প্রায়ই console বদলায়, তাই কোনো বোতাম অন্য জায়গায় থাকতে পারে। ছবি ও লেখায় `111122223333` মানে আপনার account number।

### ধাপ 0.2: অনুশীলন-cluster চালু করুন

পাতার ওপরের icon দিয়ে **CloudShell** খুলুন। এই block-টি paste করুন। কয়েক লাইন paste করা নিয়ে CloudShell জিজ্ঞেস করলে **Paste** চাপুন:

```bash
mkdir -p ~/dva-eks-lab
cd ~/dva-eks-lab
cat > lab.env <<'EOF'
export AWS_REGION=ap-southeast-1 AWS_PAGER=""
export IMAGE=dva-lab-pod KUBECONFIG=~/dva-eks-lab/kubeconfig
EOF
cat > start.sh <<'EOF'
#!/bin/bash
docker rm -f dva-lab-k8s > /dev/null 2>&1
docker run -d --name dva-lab-k8s --init --privileged -p 6443:6443 rancher/k3s:v1.34.1-k3s1 \
  server --disable-agent --disable-cloud-controller \
  --disable traefik,metrics-server,coredns,local-storage,servicelb
until docker exec dva-lab-k8s kubectl get namespace default > /dev/null 2>&1; do sleep 3; done
docker exec dva-lab-k8s cat /etc/rancher/k3s/k3s.yaml > "$KUBECONFIG"
chmod 600 "$KUBECONFIG"
echo "The practice cluster is ready."
EOF
source lab.env
```

Cluster চালু করুন, এতে প্রায় এক মিনিট লাগে:

```bash
bash start.sh
```

Node-গুলোর তালিকা দেখুন:

```bash
kubectl get nodes
```

Namespace-গুলোর তালিকা দেখুন:

```bash
kubectl get namespaces
```

প্রায় এক মিনিট পরে `kubectl` চারটি namespace দেখায়, আর node-এর বেলায় বলে `No resources found`। ঠিকই আছে: মস্তিষ্ক আছে, কিন্তু এখনো কোনো server নেই।

- **kubeconfig** হলো সেই file, যাতে cluster-এর ঠিকানা ও credentials থাকে। আসল cluster-এর জন্য `aws eks update-kubeconfig --name NAME` এটি লেখে।
- প্রতিটি `kubectl` command হলো API server-এর কাছে একটি request।

> **বিরতির পরে** CloudShell নতুন করে শুরু হয়, আর অনুশীলন-cluster থাকে না। আপনার file থেকে যায়। `cd ~/dva-eks-lab`, `source lab.env` ও `bash start.sh` চালান, আর ধাপ 2.2 থেকে এগিয়ে যান।

- [ ] EKS-এর form-এ তিনটি setting খুঁজে পেয়েছেন, আর Cancel চেপেছেন
- [ ] `kubectl get namespaces` চারটি namespace দেখায়

## লেভেল 1: App ও তার image

**লক্ষ্য:** app-কে চালু হতে, উত্তর দিতে, আর চালু হতে অস্বীকার করতে দেখা।

### তত্ত্ব: health check

Kubernetes আপনার app-কে বারবার দুটি প্রশ্ন করে:

- **Readiness:** "তুমি কি request নিতে পারবে?" না পারলে pod কোনো request পায় না, কিন্তু **চলতে থাকে**।
- **Liveness:** "তুমি কি এখনো বেঁচে আছ?" না হলে container-টি **আবার চালু করা হয়**।

App-এ দুটির জন্য দুটি ঠিকানা আছে: `/ready` ও `/health`। দুটি setting পরে কাজে লাগবে: `TABLE_NAME` ছাড়া এটি চালু হতে রাজি নয়, আর `CACHE_MB` একে দিয়ে memory খরচ করায়।

### ধাপ 1.1: লিখুন ও build করুন

::: python
এই পুরো block-টি CloudShell-এ paste করুন:

```bash
cat > app.py <<'EOF'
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
EOF
echo 'boto3>=1.40,<2' > requirements.txt
cat > Dockerfile <<'EOF'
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
EOF
```

Image build করুন:

```bash
docker build -q --provenance=false --build-arg VERSION=1 -t "$IMAGE:1" .
```
:::

::: node
এই পুরো block-টি CloudShell-এ paste করুন:

```bash
cat > app.mjs <<'EOF'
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
EOF
cat > package.json <<'EOF'
{
  "name": "dva-eks-lab",
  "private": true,
  "type": "module",
  "dependencies": { "@aws-sdk/client-dynamodb": "^3.900.0" }
}
EOF
cat > Dockerfile <<'EOF'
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
EOF
```

Image build করুন:

```bash
docker build -q --provenance=false --build-arg VERSION=1 -t "$IMAGE:1" .
```
:::

Build-এ এক-দুই মিনিট লাগে। আসল cluster হলে এখন image-টি Amazon ECR-এ push করতেন, যেমন [container ল্যাবে](containers-console.bn.html) আছে।

### ধাপ 1.2: দুভাবে চালু করুন

প্রথমে setting সহ, তারপর ছাড়া:

```bash
docker run -d --name pod -p 8090:8080 -e TABLE_NAME=dva-lab-visits -e AWS_REGION "$IMAGE:1"
```

একটু সময় দিন, তারপর app-টি call করুন:

```bash
sleep 6
curl -s http://localhost:8090/; echo
```

এটি প্রস্তুত কি না দেখুন:

```bash
curl -s http://localhost:8090/ready; echo
```

Container-টি মুছুন:

```bash
docker rm -f pod
```

এবার setting ছাড়া চালু করুন:

```bash
docker run --name pod "$IMAGE:1"
```

এর exit code দেখুন:

```bash
docker inspect pod --format 'exit code {{.State.ExitCode}}'
```

এই container-ও মুছুন:

```bash
docker rm pod
```

প্রথম container উত্তর দেয়। দ্বিতীয়টি সঙ্গে সঙ্গে শেষ হয়ে যায়: `TABLE_NAME is missing`, আর **exit code 1**। এই message মনে রাখুন। Kubernetes-এ আবার এর দেখা পাবেন।

- [ ] App শুভেচ্ছা জানায়
- [ ] Readiness probe ব্যর্থ হলে কী হয়, আর liveness probe ব্যর্থ হলে কী হয়, বলতে পারেন

## লেভেল 2: Manifest

**লক্ষ্য:** কী চান তা বর্ণনা করা, আর কাজটি cluster-কে করতে দেওয়া।

### তত্ত্ব: ECS-এর ভাষায় Kubernetes

Kubernetes-কে আপনি বলেন না কী **করতে** হবে। Manifest নামের একটি file-এ লিখে দেন কী **থাকতে** হবে।

| Kubernetes | Amazon ECS | এখানে |
| --- | --- | --- |
| **Pod** | Task | App-এর একটি কপি |
| **Deployment** | Service | "সব সময় দুটি কপি চাই" |
| `template` | Task definition | Image, setting, memory |
| **Service** | Target group, Service Connect | সব প্রস্তুত pod-এর জন্য একটি ঠিকানা |
| **ConfigMap** | Parameter Store | যেসব setting গোপন নয় |
| **Namespace** | হুবহু কিছু নেই | আপনার জিনিসের জন্য একটি ঘর |
| Pod Identity সহ **Service account** | Task role | আপনার code-এর permission |

- **`requests`** হলো pod-এর যতটুকু দরকার। Scheduler এমন একটি node খোঁজে, যেখানে ততটা জায়গা আছে।
- **`limits`** হলো container সর্বোচ্চ যতটুকু নিতে পারে। Memory-র সীমা পার হলে সেটি জোর করে বন্ধ করা হয়।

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

একটু অপেক্ষা করুন, তারপর pod-গুলোর তালিকা দেখুন:

```bash
sleep 10
kubectl get pods
```

`--dry-run=server` দিলে cluster কিছু না বদলেই file-টি পরীক্ষা করে। এরপর দুটি pod দেখা যায়, আর দুটিই **`Pending`**। Control plane আপনার চাওয়া মেনে নিয়েছে, কিন্তু চালানোর মতো কোনো node নেই।

### ধাপ 2.3: একটি node যোগ করুন

এই script-টিই node-এর অভিনয় করে। এটি বুঝতে হবে না। কৌতূহল হলে `judge` function-টি পড়ুন: লেভেল 4-এর সাতটি ভুল সেখানেই আছে।

```bash
cat > node.py <<'EOF'
"""A stand-in node: it starts no containers. It tells the control plane what a real node would report."""
import json
import subprocess
import time
from datetime import datetime, timezone

NODE, TAGS, APP_MB = "practice-node", {"1", "2"}, 40


def kubectl(*words, body=None):
    text = json.dumps(body) if body else None
    done = subprocess.run(["kubectl", *words], input=text, capture_output=True, text=True)
    return done.stdout


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def say_ready():
    size = {"cpu": "2", "memory": "2Gi", "pods": "20"}
    ready = {"type": "Ready", "status": "True", "reason": "KubeletReady", "lastHeartbeatTime": now()}
    status = {"status": {"capacity": size, "allocatable": size, "conditions": [ready]}}
    kubectl("patch", "node", NODE, "--subresource=status", "--patch", json.dumps(status))


def judge(pod, settings):
    """Return what happens to the container: (kind, reason, message)."""
    box = pod["spec"]["containers"][0]
    if box["image"].rsplit(":", 1)[-1] not in TAGS:
        return "waiting", "ImagePullBackOff", f'Failed to pull image "{box["image"]}": not found'
    env = {}
    for item in box.get("env", []):
        ref = item.get("valueFrom", {}).get("configMapKeyRef")
        if ref and ref["key"] not in settings.get(ref["name"], {}):
            message = f'couldn\'t find key {ref["key"]} in ConfigMap {pod["metadata"]["namespace"]}/{ref["name"]}'
            return "waiting", "CreateContainerConfigError", message
        env[item["name"]] = item.get("value", "")
    if "TABLE_NAME" not in env:
        return "crash", "Error", "TABLE_NAME is missing"
    limit = int(box["resources"]["limits"]["memory"].removesuffix("Mi"))
    if APP_MB + int(env.get("CACHE_MB") or 0) > limit:
        return "crash", "OOMKilled", ""
    port = box["readinessProbe"]["httpGet"]["port"]
    if port != box["ports"][0]["containerPort"]:
        return "unready", "Unhealthy", f"Readiness probe failed: dial tcp: connect to port {port}: connection refused"
    return "ready", "", ""


def warn(pod, reason, message):
    meta = pod["metadata"]
    about = {"kind": "Pod", "name": meta["name"], "namespace": meta["namespace"], "uid": meta["uid"]}
    kubectl("create", "-f", "-", body={
        "apiVersion": "v1", "kind": "Event", "type": "Warning", "reason": reason, "message": message,
        "metadata": {"generateName": "practice-", "namespace": meta["namespace"]}, "involvedObject": about,
        "firstTimestamp": now(), "lastTimestamp": now(), "count": 1, "source": {"component": "practice-node"}})


def report(pod, number, settings, tries):
    name, box = pod["metadata"]["name"], pod["spec"]["containers"][0]
    kind, reason, message = judge(pod, settings)
    ready, state, last = kind == "ready", {"running": {"startedAt": now()}}, {}
    if kind == "waiting":
        state = {"waiting": {"reason": reason, "message": message}}
    if kind == "crash":
        tries[name] = tries.get(name, 0) + 1
        code = 137 if reason == "OOMKilled" else 1
        state = {"waiting": {"reason": "CrashLoopBackOff", "message": "back-off restarting failed container"}}
        last = {"terminated": {"reason": reason, "exitCode": code, "message": message, "startedAt": now(), "finishedAt": now()}}
    if name not in seen and kind != "ready":
        event = {"waiting": "Failed", "crash": "BackOff", "unready": "Unhealthy"}[kind]
        warn(pod, event, message or "Back-off restarting failed container web")
    if seen.get(name) == kind and kind != "crash":
        return
    seen[name] = kind
    flag = "True" if ready else "False"
    kubectl("patch", "pod", name, "-n", pod["metadata"]["namespace"], "--subresource=status", "--patch", json.dumps({"status": {
        "phase": "Pending" if kind == "waiting" else "Running", "podIP": f"10.42.0.{number}", "podIPs": [{"ip": f"10.42.0.{number}"}],
        "startTime": now(), "conditions": [{"type": t, "status": flag, "lastTransitionTime": now()} for t in ("Ready", "ContainersReady")],
        "containerStatuses": [{"name": box["name"], "image": box["image"], "imageID": "", "ready": ready,
                               "restartCount": min(tries.get(name, 0), 9), "state": state, "lastState": last}]}}))


seen, tries, numbers = {}, {}, {}
kubectl("create", "-f", "-", body={"apiVersion": "v1", "kind": "Node", "metadata": {"name": NODE}})
print("The practice node is running.", flush=True)
while True:
    say_ready()
    maps = json.loads(kubectl("get", "configmaps", "-n", "dva-lab", "-o", "json") or '{"items": []}')["items"]
    settings = {m["metadata"]["name"]: m.get("data", {}) for m in maps}
    for pod in json.loads(kubectl("get", "pods", "-n", "dva-lab", "-o", "json") or '{"items": []}')["items"]:
        name = pod["metadata"]["name"]
        if pod["spec"].get("nodeName") != NODE:
            continue
        if "deletionTimestamp" in pod["metadata"]:
            kubectl("delete", "pod", name, "-n", "dva-lab", "--force", "--grace-period=0")
            continue
        report(pod, numbers.setdefault(name, len(numbers) + 10), settings, tries)
    time.sleep(2)
EOF
```

Script-টি background-এ চালু করুন:

```bash
nohup python3 node.py > node.log 2>&1 &
```

Pod-গুলোর জন্য অপেক্ষা করুন:

```bash
kubectl rollout status deployment/web --timeout 90s
```

Node-গুলোর তালিকা দেখুন:

```bash
kubectl get nodes
```

Pod-গুলোর তালিকা দেখুন:

```bash
kubectl get pods -o wide
```

Service-টি দেখুন:

```bash
kubectl get service web
```

এর পেছনের ঠিকানাগুলো দেখুন:

```bash
kubectl get endpointslices -l kubernetes.io/service-name=web
```

এখন দুটি pod-ই `Running`, আর `READY 1/1`: একটির মধ্যে একটি container প্রস্তুত। শেষ command-টি Service-এর পেছনের pod-গুলোর ঠিকানা দেখায়। মনে রাখুন: এটি এমন একটি ভুল ধরবে, যা আর কিছুই দেখায় না।

- [ ] Pod-গুলোকে `Pending` থেকে `Running` হতে দেখেছেন
- [ ] Pod, Deployment ও Service-কে ECS-এ কী বলে, বলতে পারেন

## লেভেল 3: Kubernetes নিজে থেকে যা করে

**লক্ষ্য:** চাওয়া আর আদেশের তফাত দেখা।

### তত্ত্ব: অন্তহীন মিলিয়ে দেখা

একটি **controller** সারাক্ষণ মিলিয়ে দেখে আপনি কী চান আর কী আছে, আর তফাতটুকু ঠিক করে। Deployment তার pod-এর জন্য এটি করে, যেমন ECS service করে তার task-এর জন্য। আপনি কখনো বলেন না "একটি pod চালু করো"। বলেন "দুটি থাকতে হবে"।

### ধাপ 3.1: একটি pod মুছুন

Pod-গুলোর তালিকা দেখুন:

```bash
kubectl get pods
```

প্রথমটি মুছুন:

```bash
kubectl delete "$(kubectl get pods -o name | head -n 1)"
```

একটু অপেক্ষা করে আবার দেখুন:

```bash
sleep 5
kubectl get pods
```

আবার দুটি আছে, তার একটির নাম নতুন।

### ধাপ 3.2: তিনটি কপি, আবার আগের মতো

তিনটি কপি চান:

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

আবার দেখুন কয়টি আছে:

```bash
kubectl get deployment web
```

শেষ লাইনগুলো আবার **দুটি** ফিরিয়ে আনে, কারণ file-এ তা-ই লেখা। হাতে যা বদলান, তা পরের `apply` পর্যন্তই থাকে।

- [ ] মুছে ফেলা pod-এর জায়গায় নতুন একটি এসেছে
- [ ] তৃতীয় কপিটি কেন উধাও হলো, বলতে পারেন

## লেভেল 4: সাতটি ভুল, সাতটি লক্ষণ

**লক্ষ্য:** লক্ষণ দেখে ভুলের নাম বলা।

### তত্ত্ব: status, event, শেষ কথা

প্রায় সব ভুল তিন জায়গায় ধরা পড়ে:

1. `kubectl get pods`-এর **status** দেখায় pod কতদূর গেছে।
2. **Event** বলে কেন সেখানে থেমেছে। প্রতিদিনের কাজে `kubectl describe pod NAME` দিয়ে এগুলো পড়া হয়।
3. যে container শেষ হয়ে গেছে, তার **শেষ কথা**: `kubectl logs NAME --previous` দিয়ে তার log, আর তার exit code।

### ধাপ 4.1: চারটি ছোট সহায়ক

```bash
cat > break.sh <<'EOF'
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
EOF
cat > look.sh <<'EOF'
#!/bin/bash
sleep 12
kubectl get pods
pod=$(kubectl get pods --sort-by .metadata.creationTimestamp -o name | tail -n 1)
echo "--- $pod"
kubectl get events --field-selector "type=Warning,involvedObject.name=${pod#*/}" \
  --output custom-columns=REASON:.reason,MESSAGE:.message
EOF
cat > last-words.sh <<'EOF'
#!/bin/bash
pod=$(kubectl get pods --sort-by .metadata.creationTimestamp -o name | tail -n 1)
last='{.status.containerStatuses[0].lastState.terminated'
kubectl get "$pod" --output \
  jsonpath="last words: $last.message} / reason: $last.reason} / exit code: $last.exitCode}{'\n'}"
EOF
cat > repair.sh <<'EOF'
#!/bin/bash
kubectl apply -f app.yaml > /dev/null
kubectl rollout status deployment/web
EOF
chmod +x *.sh
```

`break.sh` একটি ভুল করে, `look.sh` status ও event দেখায়, আর `repair.sh` শুধু আপনার file-টি আবার apply করে। প্রতিটি ভুলের ক্ষেত্রে: ভাঙুন, দেখুন, আর পড়ে যাওয়ার আগে **নিজে ঠিক করুন** কোথায় ভুল।

### ধাপ 4.2: তিনটি pod, যা চালুই হয় না

```bash
./break.sh 1; ./look.sh; ./repair.sh
```

```bash
./break.sh 2; ./look.sh; ./repair.sh
```

```bash
./break.sh 4; ./look.sh; ./repair.sh
```

1. **`ImagePullBackOff`:** image আনা যাচ্ছে না। এখানে `99` tag-টি নেই। অন্য কারণও হতে পারে: নামে বানান ভুল, বা repository-তে node-এর permission নেই।
2. **`CreateContainerConfigError`:** একটি setting নেই। Event-এ key-টির নাম আছে: `greeting`-এর জায়গায় `greetings`।
3. **`Pending`, `FailedScheduling`:** কোনো node-এ 100টি CPU খালি নেই। এতে app-এর কোনো দোষই নেই। কম চান, বা বড় node যোগ করুন।

খেয়াল করেছেন? তিন ক্ষেত্রেই **পুরোনো দুটি pod চলতে থেকেছে**। নতুন একটি প্রস্তুত হলে তবেই rollout পুরোনো একটি pod সরায়।

### ধাপ 4.3: দুটি pod, যা চালু হয়ে মারা যায়

```bash
./break.sh 6; ./look.sh; ./last-words.sh; ./repair.sh
```

`CrashLoopBackOff` কোনো কারণ নয়। এটি শুধু বলে: "app বারবার শেষ হয়ে যাচ্ছে, আর আবার চেষ্টা করার আগে আমি প্রতিবার বেশি সময় অপেক্ষা করছি।" কারণটি আছে শেষ কথায়: `TABLE_NAME is missing`, exit code 1। এই message লেভেল 1 থেকেই চেনেন। এবার দ্বিতীয়টি, যা প্রথমে একই রকম দেখায়:

```bash
./break.sh 5; ./look.sh; ./last-words.sh; ./repair.sh
```

এবার app কিছুই বলে না, কারণ অভিযোগ করার সময়ই পায়নি। কিন্তু কারণ হলো **`OOMKilled`**, আর exit code **137**: এটি তার 256 MiB সীমার চেয়ে বেশি memory চেয়েছিল। সীমা বাড়ান, বা এত memory কেন লাগে খুঁজে বের করুন।

আসল cluster-এ `kubectl logs NAME --previous` ব্যবহার করতেন। অনুশীলন-node-এর কোনো log নেই, কারণ সে কোনো container চালায় না। তাই script-টি message-টি পড়ে pod-এর শেষ state থেকে।

### ধাপ 4.4: দুটি, যা সুস্থ দেখায়

3 নম্বর ভুলটি করে দেখুন:

```bash
./break.sh 3; ./look.sh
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

এবার 7 নম্বর ভুলটি করে দেখুন:

```bash
./break.sh 7; ./look.sh
```

Service-এর পেছনের ঠিকানাগুলো দেখুন:

```bash
kubectl get endpointslices -l kubernetes.io/service-name=web
```

ঠিক করে দিন:

```bash
./repair.sh
```

ঠিকানাগুলো আবার দেখুন:

```bash
kubectl get endpointslices -l kubernetes.io/service-name=web
```

সব pod `1/1`, আর কোনো event কিছু বলে না। কিন্তু ঠিকানার তালিকাটি **খালি**: Service খুঁজছে `app: wep`, আর কোনো pod-এ সেই label নেই। User কোনো উত্তর পেত না। Kubernetes একে ভুল মনে করে না। হয়তো সেসব pod এখনো আসবে।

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

### ধাপ 4.5: Quiz

এবার সাহায্য ছাড়া। এটি যেকোনো একটি জিনিস ভাঙে:

```bash
./break.sh; ./look.sh; ./last-words.sh
```

Service-এর পেছনের ঠিকানাগুলো দেখুন:

```bash
kubectl get endpointslices -l kubernetes.io/service-name=web
```

সাতটির মধ্যে কোনটি? Cluster-কে আপনার file-এর সঙ্গে মিলিয়ে উত্তর যাচাই করুন, তারপর ঠিক করুন:

```bash
kubectl diff -f app.yaml
```

ঠিক করে দিন:

```bash
./repair.sh
```

পরপর তিনবার ঠিক না হওয়া পর্যন্ত আবার করুন।

- [ ] `kubectl diff` চালানোর আগেই ভুলের নাম বলেছেন
- [ ] `CrashLoopBackOff` কেন লক্ষণ, কারণ নয়, বলতে পারেন

> **পরীক্ষার সূত্র:** **Readiness** probe ব্যর্থ হলে pod-টি Service থেকে বাদ পড়ে, কিন্তু চলতে থাকে। **Liveness** probe ব্যর্থ হলে container আবার চালু করা হয়।

## লেভেল 5: নতুন version, আর ফেরার পথ

**লক্ষ্য:** release করা, আর ফিরিয়ে নেওয়া।

### তত্ত্ব: rolling update

দুটি কপি থাকলে Kubernetes একটি নতুন pod চালু করে, সেটি প্রস্তুত হওয়া পর্যন্ত অপেক্ষা করে, তারপরই পুরোনো একটি সরায়। ECS-এর মতোই এটি **rolling update**। `template`-এর প্রতিটি বদলে একটি নতুন **revision** হয়, আর Kubernetes শেষ দশটি পুরোনো revision মনে রাখে।

### ধাপ 5.1: Version 2

অনুশীলন-node `1` ও `2` tag চেনে, তাই আরেকটি image build করতে হবে না:

```bash
kubectl set image deployment/web "web=$IMAGE:2"
```

নতুন pod-গুলোর জন্য অপেক্ষা করুন:

```bash
kubectl rollout status deployment/web
```

কোন image চলছে, দেখুন:

```bash
kubectl get deployment web -o wide
```

History দেখুন:

```bash
kubectl rollout history deployment/web
```

### ধাপ 5.2: আবার version 1

Release-টি ফিরিয়ে নিন:

```bash
kubectl rollout undo deployment/web
```

Pod-গুলোর জন্য অপেক্ষা করুন:

```bash
kubectl rollout status deployment/web
```

এখন কোন image চলছে, দেখুন:

```bash
kubectl get deployment web -o wide
```

`IMAGES` কলামে দেখা যায় `2` tag, তারপর আবার `1`। `undo` সতর্কও করে: আপনার file এই বদলের কথা জানে না। তাই আসল project-এ `app.yaml`-এ tag বদলাবেন, commit করবেন, আর একটি pipeline-কে তা apply করতে দেবেন। নইলে file আর cluster আলাদা গল্প বলে।

- [ ] Version 2 release করেছেন, আর version 1-এ ফিরে গেছেন

## লেভেল 6: আপনার pod-এর permission

**লক্ষ্য:** app-কে node-এর নয়, তার নিজের role কীভাবে দিতে হয় তা জানা।

### তত্ত্ব: node-এর role বেশি চওড়া

একটি pod অনেক সময় তার **node**-এর role ব্যবহার করতে পারে। Node-কে একটি table-এর permission দিলে সেই node-এর সব pod তা পায়, অন্য team-এর গুলোও। তাই pod তার **নিজের** role পায়, তার **service account**-এর মাধ্যমে। দুটি উপায় আছে:

| | EKS Pod Identity | IRSA |
| --- | --- | --- |
| **সংযোগ** | EKS-এ একটি association | Service account-এ একটি annotation: `eks.amazonaws.com/role-arn` |
| **Trust policy** | `pods.eks.amazonaws.com`, সব cluster-এর জন্য একই | **একটি** cluster-এর OIDC provider |
| **যা লাগে** | প্রতিটি node-এ agent | IAM-এ একটি OIDC provider |
| **Fargate-এর pod** | না | হ্যাঁ |

### ধাপ 6.1: IAM-এ role-টি দেখুন

1. **IAM**-এ **Roles**, তারপর **Create role** বেছে নিন।
2. **AWS service** রাখুন, আর use case হিসেবে **EKS** বেছে নিন। তারপর **EKS - Pod Identity** বেছে নিন।

![IAM এই use case চেনে, আর trust policy আপনার হয়ে লিখে দেয়।](images/eks/pod-identity.webp)

3. দুবার **Next** চাপুন, আর শেষ ধাপে trust policy পড়ুন। সেটি এমন হওয়ার কথা:

```json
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
```

4. **Cancel** চাপুন। Cluster ছাড়া role-টি লাগে না।

### ধাপ 6.2: এরপর যা হতো

এই অংশটি পড়ুন, কারণ এতে আসল cluster লাগে। [CLI সংস্করণে](eks.bn.html) এটি করা হয়।

1. Role-টি পায় একটি policy, যাতে ঠিক একটি action: একটি table-এ `dynamodb:UpdateItem`।
2. EKS console-এ cluster খুলে **Access** tab বেছে নেন। **Pod Identity associations**-এ role-টিকে `dva-lab` namespace ও `web` service account-এর সঙ্গে জোড়া দেন।
3. Pod-গুলো restart করেন, কারণ pod তার role-এর কথা জানতে পারে শুধু চালু হওয়ার সময়।

App-এ কিছুই বদলায় না। SDK নিজেই credentials খুঁজে নেয়।

- [ ] একটি pod থেকে তার role পর্যন্ত পথটি বোঝাতে পারেন: pod, service account, association, role

> **পরীক্ষার সূত্র:** "একটি pod-এর একটি table দরকার, আর অন্যদের তা পাওয়া চলবে না", এর মানে **Pod Identity** বা **IRSA**, কখনো node-এর role নয়।

## লেভেল 7: সহকর্মীদের permission

**লক্ষ্য:** কাউকে দেখতে দেওয়া, কিন্তু ছুঁতে নয়।

### তত্ত্ব: দুটি প্রশ্ন, দুটি ব্যবস্থা

**IAM** ঠিক করে **আপনি কে**। **Kubernetes** ঠিক করে ভেতরে **আপনি কী করতে পারবেন**, তার নিজের নিয়ম (RBAC) দিয়ে। **Access entry** এই দুটিকে জোড়া দেয়: এটি একটি IAM role-কে cluster-এ একটি group-এর নাম দেয়, বা তৈরি access policy-গুলোর একটি দেয়।

`kubectl` যদি বলে **`You must be logged in to the server (Unauthorized)`**, তাহলে cluster আপনার IAM identity চেনে না: এর কোনো access entry নেই, বা আপনি যা ভাবছেন তার বদলে অন্য role ব্যবহার করছেন। আপনি কে, তা বলে দেয় `aws sts get-caller-identity`।

### ধাপ 7.1: একটি group, যা শুধু পড়তে পারে

`viewers` group-কে শুধু পড়ার permission দিন:

```bash
kubectl create rolebinding viewers --clusterrole view --group viewers
```

Group-এর সদস্য Dana কী কী করতে পারে, দেখুন:

```bash
for question in "get pods" "get pods/log" "delete pods" "get secrets"; do
  echo "$question: $(kubectl auth can-i $question --as dana --as-group viewers)"
done
```

`--as` দিয়ে অন্য কারও নামে প্রশ্ন করা যায়। Pod ও log: হ্যাঁ। মোছা: না। আর Secret-ও না, কারণ `view` ইচ্ছা করেই সেগুলো বাদ রাখে।

আসল একজন সহকর্মীর জন্য EKS console-এ cluster খুলে **Access** tab, তারপর **Create access entry** বেছে নিতেন, আর তাঁর IAM role-এর ARN ও `viewers` group লিখতেন।

- [ ] IAM কী ঠিক করে আর Kubernetes কী ঠিক করে, বলতে পারেন

## কোনো সমস্যা হলে

| যা দেখছেন | সম্ভাব্য কারণ | যা করবেন |
| --- | --- | --- |
| `kubectl` থেকে `connection refused` | অনুশীলন-cluster চলছে না, বা `lab.env` load করা হয়নি | `source lab.env`, তারপর `docker ps`। `bash start.sh` দিয়ে আবার চালু করুন। |
| শুরুর সময় `toomanyrequests` | Docker Hub download-এর সংখ্যা সীমিত রাখে | কয়েক মিনিট অপেক্ষা করে আবার চেষ্টা করুন |
| সব pod `Pending`-ই থাকে | Node-এর script চলছে না | আবার চালু করুন: `nohup python3 node.py > node.log 2>&1 &` |
| Pod-এর status কখনো বদলায় না | Node-এর script error দিয়ে থেমে গেছে | `node.log` পড়ুন, আর আবার চালু করুন |
| `No resources found in default namespace` | ভুল namespace | `set-context` command-টি আবার চালান |
| `error looking up service account` | Service account নেই | `kubectl create serviceaccount web` |
| `exceeded its progress deadline` | নতুন pod প্রস্তুত হচ্ছে না | লেভেল 4-এর সারণি |
| আসল cluster-এ `Unauthorized` | Cluster আপনার IAM identity চেনে না | `aws sts get-caller-identity`, তারপর একটি access entry |

## Clean up

1. CloudShell-এ node ও অনুশীলন-cluster থামান, আর file-গুলো মুছুন:

```bash
pkill -f node.py
docker rm -f dva-lab-k8s
docker system prune --all --force
cd ~
rm -r ~/dva-eks-lab
```

2. **Elastic Kubernetes Service**, **Clusters** খুলুন। তালিকায় `dva-lab` নামে কোনো cluster থাকার কথা নয়। থাকলে বুঝবেন ধাপ 0.1-এ **Create** চেপেছিলেন। এখনই মুছুন, কারণ প্রতি ঘণ্টায় এর খরচ হয়।
3. **IAM**, **Roles**-এ `dva-lab` খুঁজুন। তালিকা খালি আসার কথা, যদি না অন্য ল্যাবের resource থেকে থাকে।

- [ ] `dva-lab` নামে কোনো cluster নেই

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
