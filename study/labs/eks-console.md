# EKS lab in the AWS console

**Domains:** Troubleshooting and Optimization, Testing and Deployment, Security

This is the console version of the EKS lab, and it costs nothing. You look at the form that creates an Amazon EKS cluster, but you **don't create one**, because a cluster is charged by the hour. Instead, you start a small Kubernetes practice cluster in CloudShell, write a manifest for it, and break it in seven ways. Each time you see a different symptom, and you learn to name the mistake from it. **Every level starts with the theory, then you do it.** The app comes in **Python and Node.js**.

```flow
**Level 0:** the EKS form, and a free practice cluster
**Levels 1 to 2:** an app, a manifest, running pods
**Level 3:** what Kubernetes does by itself
**Level 4:** seven mistakes, seven symptoms
**Level 5:** a new version, and the way back
**Levels 6 to 7:** permissions for your pods, and for your colleagues
```

The levels have the same numbers and topics as in the [CLI version](eks.html), which uses a real cluster. Do this page first: afterwards, the paid hours of the CLI version are well spent.

## Objectives

- [ ] Read a manifest, and translate it into the words of Amazon ECS
- [ ] Tell a readiness probe from a liveness probe by what happens
- [ ] Name a mistake from the status of a pod
- [ ] Find the reason with events, the last state and `get endpointslices`
- [ ] Roll a release back
- [ ] Explain how a pod gets its own IAM role with EKS Pod Identity

## Level 0: Get ready

### What you need

- An AWS account that you use for learning, never one that runs real systems
- An IAM identity that can use CloudShell, open the EKS console, and create an IAM role. Don't use the root user.
- A web browser. Nothing has to be installed. CloudShell, a terminal in the console, already has Docker, Python and `kubectl`.

> **Choose your language** with the tabs on any code block: Python or Node.js. Stay with it until the end.

> **Cost:** nothing, as long as you **don't choose Create** in the EKS form. A real cluster costs US$0.10 an hour, plus its nodes. If you forget it, that's more than US$70 a month for the cluster alone.

### Theory: who runs what

A Kubernetes cluster has two parts:

- The **control plane** is the brain. It stores what you want, decides where each pod runs, and compares wish and reality all the time. In EKS, **AWS** runs it.
- The **nodes** are the servers where your containers run. In EKS, they're EC2 instances in your account, or AWS Fargate. With **EKS Auto Mode**, AWS also looks after the instances.

Your practice cluster has a **real control plane**: k3s, a small Kubernetes. CloudShell doesn't let it start containers, so a short script plays the node. It starts no containers, and reports to the control plane what a real node would report. Everything you see from `kubectl` comes from real Kubernetes.

### Step 0.1: Look at the EKS form

1. Sign in to the AWS console, open the Region menu at the top right, and choose **Asia Pacific (Singapore)**, `ap-southeast-1`.
2. Open **Elastic Kubernetes Service**, choose **Clusters**, then **Create cluster**.

![The form for a new cluster. Quick configuration uses EKS Auto Mode.](images/eks/create.webp)

3. Read the form from top to bottom. You find a name, a Kubernetes version, two IAM roles, and the network.
4. Open **View quick configuration defaults**, and look for three lines that the exam likes:

| Setting | What it means |
| --- | --- |
| Cluster endpoint access: public and private | Your computer can reach the API server over the internet, and nodes reach it inside the VPC |
| Authentication mode: EKS API | People get in with **access entries**, not with an old list in the cluster (`aws-auth`) |
| Cluster creator has admin access | Whoever creates the cluster may do everything in it, and nobody else gets in at first |

5. **Choose Cancel.**

The screenshots were taken in December 2026. AWS changes the console often, so a button may have moved. In the pictures and the text, `111122223333` stands for your account number.

### Step 0.2: Start the practice cluster

Open **CloudShell** with the icon at the top of the page. Paste this block. When CloudShell asks about pasting several lines, choose **Paste**:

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

Start the cluster, which takes about a minute:

```bash
bash start.sh
```

List the nodes:

```bash
kubectl get nodes
```

List the namespaces:

```bash
kubectl get namespaces
```

After about a minute, `kubectl` lists four namespaces and says `No resources found` for the nodes. That's right: there is a brain, but no server yet.

- **kubeconfig** is the file with the address and the credentials of the cluster. For a real cluster, `aws eks update-kubeconfig --name NAME` writes it.
- Every `kubectl` command is a request to the API server.

> **After a break,** CloudShell starts again and the practice cluster is gone. Your files are still there. Run `cd ~/dva-eks-lab`, `source lab.env` and `bash start.sh`, and continue at Step 2.2.

- [ ] You found the three settings in the EKS form, and chose Cancel
- [ ] `kubectl get namespaces` shows four namespaces

## Level 1: The app and its image

**Goal:** see the app start, answer, and refuse to start.

### Theory: health checks

Kubernetes asks your app two questions, again and again:

- **Readiness:** "Can you take requests?" If not, the pod gets none, and it **keeps running**.
- **Liveness:** "Are you still alive?" If not, the container is **restarted**.

The app has an address for each: `/ready` and `/health`. Two settings are there for later: without `TABLE_NAME` it refuses to start, and `CACHE_MB` makes it use memory.

### Step 1.1: Write it and build it

::: python
Paste this whole block into CloudShell:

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

Build the image:

```bash
docker build -q --provenance=false --build-arg VERSION=1 -t "$IMAGE:1" .
```
:::

::: node
Paste this whole block into CloudShell:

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

Build the image:

```bash
docker build -q --provenance=false --build-arg VERSION=1 -t "$IMAGE:1" .
```
:::

The build takes one or two minutes. For a real cluster, you would push the image to Amazon ECR now, as in the [containers lab](containers-console.html).

### Step 1.2: Start it in two ways

First with its setting, then without:

```bash
docker run -d --name pod -p 8090:8080 -e TABLE_NAME=dva-lab-visits -e AWS_REGION "$IMAGE:1"
```

Give it a moment, then call the app:

```bash
sleep 6
curl -s http://localhost:8090/; echo
```

Ask whether it's ready:

```bash
curl -s http://localhost:8090/ready; echo
```

Remove the container:

```bash
docker rm -f pod
```

Now start it without the setting:

```bash
docker run --name pod "$IMAGE:1"
```

Read its exit code:

```bash
docker inspect pod --format 'exit code {{.State.ExitCode}}'
```

Remove this container too:

```bash
docker rm pod
```

The first container answers. The second ends at once with `TABLE_NAME is missing` and **exit code 1**. Remember this message. You'll meet it again in Kubernetes.

- [ ] The app greets you
- [ ] You can say what a failed readiness probe does, and what a failed liveness probe does

## Level 2: The manifest

**Goal:** describe what you want, and let the cluster do it.

### Theory: Kubernetes in the words of ECS

You don't tell Kubernetes what to **do**. You write down what there **should be**, in a file called a manifest.

| Kubernetes | Amazon ECS | Here |
| --- | --- | --- |
| **Pod** | Task | One copy of the app |
| **Deployment** | Service | "Always two copies, please" |
| `template` | Task definition | Image, settings, memory |
| **Service** | Target group, Service Connect | One address for all ready pods |
| **ConfigMap** | Parameter Store | Settings that aren't secret |
| **Namespace** | No exact match | A room for your things |
| **Service account** with Pod Identity | Task role | Permissions for your code |

- **`requests`** is what the pod needs. The scheduler looks for a node with that much room.
- **`limits`** is what the container may use at most. Over the memory limit, it's ended by force.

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

Wait a moment, then list the pods:

```bash
sleep 10
kubectl get pods
```

`--dry-run=server` lets the cluster check the file without changing anything. Then there are two pods, and both are **`Pending`**. The control plane has accepted your wish, but there is no node to run them.

### Step 2.3: Add a node

This is the script that plays the node. You don't have to understand it. If you're curious, read the function `judge`: it contains the seven mistakes of Level 4.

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

Start it in the background:

```bash
nohup python3 node.py > node.log 2>&1 &
```

Wait for the pods:

```bash
kubectl rollout status deployment/web --timeout 90s
```

List the nodes:

```bash
kubectl get nodes
```

List the pods:

```bash
kubectl get pods -o wide
```

Look at the Service:

```bash
kubectl get service web
```

List the addresses behind it:

```bash
kubectl get endpointslices -l kubernetes.io/service-name=web
```

Now both pods are `Running` with `READY 1/1`: one of one container is ready. The last command shows the addresses of the pods behind the Service. Remember it: it will find a mistake that nothing else shows.

- [ ] You saw the pods change from `Pending` to `Running`
- [ ] You can name the ECS word for Pod, Deployment and Service

## Level 3: What Kubernetes does by itself

**Goal:** see the difference between a wish and a command.

### Theory: the endless comparison

A **controller** compares what you want with what there is, all the time, and corrects the difference. A Deployment does this for its pods, as an ECS service does for its tasks. You never say "start a pod". You say "there should be two".

### Step 3.1: Delete a pod

List the pods:

```bash
kubectl get pods
```

Delete the first one:

```bash
kubectl delete "$(kubectl get pods -o name | head -n 1)"
```

Wait a moment, then look again:

```bash
sleep 5
kubectl get pods
```

There are two again, and one of them has a new name.

### Step 3.2: Three copies, and back

Ask for three copies:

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

Count again:

```bash
kubectl get deployment web
```

The last lines bring back **two**, because that's what the file says. What you change by hand lasts until the next `apply`.

- [ ] The deleted pod was replaced
- [ ] You can say why the third copy disappeared

## Level 4: Seven mistakes, seven symptoms

**Goal:** name the mistake from its symptom.

### Theory: status, event, last words

You find almost every mistake in three places:

1. **The status** in `kubectl get pods` shows how far the pod got.
2. **The events** say why it stopped there. In daily work, you read them with `kubectl describe pod NAME`.
3. **The last words** of a container that ended: its log with `kubectl logs NAME --previous`, and its exit code.

### Step 4.1: Four small helpers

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

`break.sh` makes a mistake, `look.sh` shows the status and the events, and `repair.sh` only applies your file again. For each mistake: break it, look, and **decide for yourself** what's wrong before you read on.

### Step 4.2: Three pods that never start

```bash
./break.sh 1; ./look.sh; ./repair.sh
```

```bash
./break.sh 2; ./look.sh; ./repair.sh
```

```bash
./break.sh 4; ./look.sh; ./repair.sh
```

1. **`ImagePullBackOff`:** the image can't be fetched. Here the tag `99` doesn't exist. Other causes: a typing error in the name, or a node without permission for the repository.
2. **`CreateContainerConfigError`:** a setting is missing. The event names the key: `greetings` instead of `greeting`.
3. **`Pending`, `FailedScheduling`:** no node has 100 free CPUs. The app isn't at fault at all. Ask for less, or add bigger nodes.

Did you notice? In all three cases, **both old pods kept running**. A rollout removes an old pod only when a new one is ready.

### Step 4.3: Two pods that start and die

```bash
./break.sh 6; ./look.sh; ./last-words.sh; ./repair.sh
```

`CrashLoopBackOff` isn't a cause. It only says: "the app keeps ending, and I'm waiting longer and longer before I try again." The cause is in the last words: `TABLE_NAME is missing`, exit code 1. You know this message from Level 1. Now a second one, which looks the same at first:

```bash
./break.sh 5; ./look.sh; ./last-words.sh; ./repair.sh
```

This time the app says nothing, because it had no time to complain. But the reason is **`OOMKilled`** and the exit code **137**: it wanted more memory than its limit of 256 MiB. Raise the limit, or find out why it needs so much.

On a real cluster, you would use `kubectl logs NAME --previous`. The practice node has no logs, because it runs no containers, so the script reads the message from the pod's last state.

### Step 4.4: Two that look healthy

Make mistake 3, and look at it:

```bash
./break.sh 3; ./look.sh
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

Now make mistake 7, and look at it:

```bash
./break.sh 7; ./look.sh
```

List the addresses behind the Service:

```bash
kubectl get endpointslices -l kubernetes.io/service-name=web
```

Repair it:

```bash
./repair.sh
```

List the addresses again:

```bash
kubectl get endpointslices -l kubernetes.io/service-name=web
```

All pods are `1/1` and no event explains anything. But the list of addresses is **empty**: the Service looks for `app: wep`, and no pod has that label. Users would get no answer. Kubernetes doesn't see a mistake there. Perhaps those pods are still coming.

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

### Step 4.5: The quiz

Now without help. This breaks something at random:

```bash
./break.sh; ./look.sh; ./last-words.sh
```

List the addresses behind the Service:

```bash
kubectl get endpointslices -l kubernetes.io/service-name=web
```

Which of the seven is it? Check your answer by comparing the cluster with your file, then repair it:

```bash
kubectl diff -f app.yaml
```

Repair it:

```bash
./repair.sh
```

Repeat it until you're right three times in a row.

- [ ] You named the mistake before you ran `kubectl diff`
- [ ] You can say why `CrashLoopBackOff` is a symptom and not a cause

> **Exam link:** a failed **readiness** probe takes the pod out of the Service, and it keeps running. A failed **liveness** probe restarts the container.

## Level 5: A new version, and the way back

**Goal:** release, and undo.

### Theory: a rolling update

With two copies, Kubernetes starts one new pod, waits until it's ready, and only then removes an old one. That's a **rolling update**, as in ECS. Every change of the `template` makes a new **revision**, and Kubernetes remembers the last ten old ones.

### Step 5.1: Version 2

The practice node knows the tags `1` and `2`, so you don't have to build another image:

```bash
kubectl set image deployment/web "web=$IMAGE:2"
```

Wait for the new pods:

```bash
kubectl rollout status deployment/web
```

See which image runs:

```bash
kubectl get deployment web -o wide
```

Look at the history:

```bash
kubectl rollout history deployment/web
```

### Step 5.2: Back to version 1

Undo the release:

```bash
kubectl rollout undo deployment/web
```

Wait for the pods:

```bash
kubectl rollout status deployment/web
```

See which image runs now:

```bash
kubectl get deployment web -o wide
```

The column `IMAGES` shows the tag `2`, and then `1` again. `undo` also warns you: your file doesn't know about this change. That's why, in a real project, you'd change the tag in `app.yaml`, commit it, and let a pipeline apply it. Otherwise the file and the cluster tell different stories.

- [ ] You released version 2, and went back to version 1

## Level 6: Permissions for your pods

**Goal:** know how to give an app its own role, not the node's.

### Theory: the node's role is too wide

A pod can often use the role of its **node**. If you give the node access to a table, every pod on that node has it, also those of other teams. So a pod gets its **own** role, through its **service account**. There are two ways:

| | EKS Pod Identity | IRSA |
| --- | --- | --- |
| **Connection** | An association in EKS | An annotation at the service account: `eks.amazonaws.com/role-arn` |
| **Trust policy** | `pods.eks.amazonaws.com`, the same for every cluster | The OIDC provider of **one** cluster |
| **Needs** | The agent on each node | An OIDC provider in IAM |
| **Pods on Fargate** | No | Yes |

### Step 6.1: Look at the role in IAM

1. In **IAM**, choose **Roles**, then **Create role**.
2. Leave **AWS service**, and choose **EKS** as the use case. Then choose **EKS - Pod Identity**.

![IAM knows this use case, and writes the trust policy for you.](images/eks/pod-identity.webp)

3. Choose **Next** twice, and read the trust policy in the last step. It should look like this:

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

4. Choose **Cancel**. Without a cluster, you don't need the role.

### Step 6.2: How it would continue

Read this part, because it needs a real cluster. The [CLI version](eks.html) does it.

1. The role gets a policy with exactly one action: `dynamodb:UpdateItem` on one table.
2. In the EKS console, you open the cluster, and choose the **Access** tab. Under **Pod Identity associations**, you connect the role with the namespace `dva-lab` and the service account `web`.
3. You restart the pods, because a pod learns about its role only when it starts.

In the app, nothing changes. The SDK finds the credentials by itself.

- [ ] You can explain the way from a pod to its role: pod, service account, association, role

> **Exam link:** "one pod needs access to a table, and the others must not have it" means **Pod Identity** or **IRSA**, never the node's role.

## Level 7: Permissions for your colleagues

**Goal:** let somebody look, but not touch.

### Theory: two questions, two systems

**IAM** decides **who you are**. **Kubernetes** decides **what you may do** inside, with its own rules (RBAC). An **access entry** connects the two: it gives an IAM role a group name in the cluster, or one of the ready-made access policies.

If `kubectl` says **`You must be logged in to the server (Unauthorized)`**, the cluster doesn't know your IAM identity: it has no access entry, or you're using another role than you think. `aws sts get-caller-identity` tells you who you are.

### Step 7.1: A group that may only read

Let the group `viewers` read:

```bash
kubectl create rolebinding viewers --clusterrole view --group viewers
```

Ask what Dana, a member of the group, may do:

```bash
for question in "get pods" "get pods/log" "delete pods" "get secrets"; do
  echo "$question: $(kubectl auth can-i $question --as dana --as-group viewers)"
done
```

`--as` lets you ask in somebody else's name. Pods and logs: yes. Deleting: no. And Secrets: no either, because `view` leaves them out on purpose.

For a real colleague, you would open the cluster in the EKS console, choose the **Access** tab, then **Create access entry**, and enter the ARN of their IAM role and the group `viewers`.

- [ ] You can say what IAM decides and what Kubernetes decides

## When something goes wrong

| What you see | Likely cause | What to do |
| --- | --- | --- |
| `connection refused` from `kubectl` | The practice cluster isn't running, or `lab.env` isn't loaded | `source lab.env`, then `docker ps`. Start it again with `bash start.sh`. |
| `toomanyrequests` during the start | Docker Hub limits downloads | Wait some minutes, and try again |
| All pods stay `Pending` | The node script isn't running | Start it again: `nohup python3 node.py > node.log 2>&1 &` |
| A pod's status never changes | The node script stopped with an error | Read `node.log`, and start it again |
| `No resources found in default namespace` | The wrong namespace | Repeat the `set-context` command |
| `error looking up service account` | The service account is missing | `kubectl create serviceaccount web` |
| `exceeded its progress deadline` | New pods don't get ready | The table in Level 4 |
| `Unauthorized` on a real cluster | The cluster doesn't know your IAM identity | `aws sts get-caller-identity`, then an access entry |

## Clean up

1. In CloudShell, stop the node and the practice cluster, and delete the files:

```bash
pkill -f node.py
docker rm -f dva-lab-k8s
docker system prune --all --force
cd ~
rm -r ~/dva-eks-lab
```

2. Open **Elastic Kubernetes Service**, **Clusters**. The list should have no cluster with the name `dva-lab`. If you see one, you chose **Create** in Step 0.1. Delete it now, because it costs money every hour.
3. In **IAM**, **Roles**, search for `dva-lab`. The list should be empty, unless you still have resources from another lab.

- [ ] There is no cluster with the name `dva-lab`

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
