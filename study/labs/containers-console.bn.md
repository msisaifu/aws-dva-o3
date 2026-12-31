# AWS console-এ Container ল্যাব

**Domains:** Testing and Deployment, Development with AWS Services, Security, Troubleshooting and Optimization

এটি container ল্যাবের console সংস্করণ। আপনি একটি ছোট web app-কে container-এ ভরবেন, Amazon ECR-এ রাখবেন, আর সেটি চালাতে Amazon ECS-এর যা যা লাগে সব তৈরি করবেন: দুটি role, একটি secret, একটি task definition ও একটি service। আপনার লাগবে শুধু একটি browser, আর গুরুত্বপূর্ণ পর্দাগুলোর আসল screenshot দেওয়া আছে। **প্রতিটি লেভেল শুরু হয় তত্ত্ব দিয়ে, তারপর সেটি হাতে-কলমে করবেন।** সব code **Python ও Node.js**-এ আছে।

```flow
**লেভেল 1 থেকে 3:** একটি image বানানো, ভেতরে দেখা, আর রাখা
**লেভেল 4:** Amazon ECS-এ একটি রেসিপি ও একটি service
**লেভেল 5 থেকে 6:** দুটি role ও একটি secret, বিনামূল্যে পরীক্ষা করা
**লেভেল 7 থেকে 8:** release, rollback, scale, আর বাছাই
**লেভেল 9:** সবকিছু একটি template-এ
```

লেভেলগুলোর নম্বর ও বিষয় [CLI সংস্করণের](containers.bn.html) মতোই। দুটিই করলে ভালো অনুশীলন হয়, তবে একটি পরিষ্কার করে অন্যটি শুরু করুন, কারণ দুটিতে একই নাম ব্যবহার করা হয়েছে। প্রতিটি লেভেলের শেষে একটি checklist আছে, তাই সেখানে সহজেই থামতে পারেন।

## Objectives

- [ ] একাধিক stage-এর একটি Dockerfile লেখা, আর image চালানো
- [ ] Amazon ECR-এ image push করা, এমন tag দিয়ে যা বদলানো যায় না
- [ ] Task definition, task, service ও cluster ব্যাখ্যা করা
- [ ] Task role ও task execution role আলাদা করে চেনা
- [ ] Image-এ না লিখে container-কে একটি secret দেওয়া
- [ ] Rolling update ও circuit breaker কী করে, বলা
- [ ] একটি task কেন থেমেছে, খুঁজে বের করা

## লেভেল 0: প্রস্তুতি

### যা যা লাগবে

- শেখার জন্য আলাদা একটি AWS account। যে account-এ আসল system চলে, সেটি কখনো নয়।
- এমন একটি IAM identity, যা ECS, ECR, DynamoDB, Parameter Store, security group, IAM role, log ও CloudFormation পরিচালনা করতে পারে, আর CloudShell ব্যবহার করতে পারে। Root user ব্যবহার করবেন না।
- Singapore-এ একটি default VPC। নতুন account-এ এটি থাকে।
- একটি web browser। কিছু install করতে হয় না। Console-এর ভেতরের terminal, CloudShell-এ Docker আগে থেকেই আছে।

> যেকোনো code block-এর ওপরের ট্যাব থেকে **আপনার ভাষা বেছে নিন**: Python বা Node.js। শেষ পর্যন্ত সেটিই রাখুন।

> **খরচ:** প্রায় শূন্য। ECS নিজে বিনামূল্যে, আর **0টি task** সহ একটি service-ও তাই। দাম দিতে হয় চলমান task-এর জন্য, আর এই ল্যাবে একটিও চালু হয় না: আপনার container চলে CloudShell-এ। Image-গুলো এক দিন রাখার খরচ এক US cent-এরও কম। **ঐচ্ছিক** লেখা একটি ধাপে আসল একটি Fargate task চালু হয়, ঘণ্টায় প্রায় US$0.02।

### ধাপ 0.1: Region বেছে নিন

1. AWS console-এ sign in করুন, ওপরে ডান দিকের Region menu খুলে **Asia Pacific (Singapore)**, `ap-southeast-1` বেছে নিন।

Screenshot-গুলো 2026 সালের ডিসেম্বরে নেওয়া। AWS প্রায়ই console বদলায়, তাই কোনো বোতাম অন্য জায়গায় থাকতে পারে। ছবি ও লেখায় `111122223333` মানে আপনার account number। **এর জায়গায় নিজেরটি বসান।**

### ধাপ 0.2: CloudShell খুলুন

1. পাতার ওপরের CloudShell icon-এ চাপুন, আর prompt আসা পর্যন্ত অপেক্ষা করুন।
2. এই block-টি paste করুন। কয়েক লাইন paste করা নিয়ে CloudShell জিজ্ঞেস করলে **Paste** চাপুন:

```bash
mkdir -p ~/dva-cont-lab
cd ~/dva-cont-lab
cat > lab.env <<'EOF'
export AWS_REGION=ap-southeast-1 AWS_PAGER=""
export ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
export REGISTRY="$ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com"
EOF
source lab.env
```

Docker ও processor-এর ধরন দেখে নিন:

```bash
docker --version
uname -m
```

শেষ লাইনে আসে `x86_64`। এটি গুরুত্বপূর্ণ, কারণ একটি image **এক ধরনের processor**-এর জন্য বানানো হয়। পরে ECS-এও একই ধরনটি বেছে নেবেন।

> **বিরতির পরে** CloudShell নতুন করে শুরু হয়: আপনার file থাকে, কিন্তু image থাকে না। `cd ~/dva-cont-lab` ও `source lab.env` চালান, আর image আবার build করুন।

- [ ] Docker সাড়া দেয়

## লেভেল 1: আপনার প্রথম image

**লক্ষ্য:** app-টি একটি container-এ চালানো।

### তত্ত্ব: image, container ও Dockerfile

- **Image** হলো একটি প্যাকেট, যাতে আপনার app, তার ভাষা ও library থাকে। এটি কখনো বদলায় না।
- **Container** হলো image-এর একটি চলমান কপি। একই image থেকে একশটিও চালু করা যায়।
- **Dockerfile** হলো image-এর রেসিপি। প্রতিটি লাইন একটি **layer** বানায়, আর যে layer বদলায়নি, Docker সেটি রেখে দেয়।

যে Dockerfile-এ দুটি `FROM` লাইন আছে, তার দুটি **stage**। প্রথমটি install বা compile করে, দ্বিতীয়টি শুধু ফলটুকু নেয়। Installer ও compiler শেষ image-এ থাকে না, তাই সেটি ছোট হয়, আর তাতে দুর্বল জায়গাও কম থাকে।

### ধাপ 1.1: App লিখুন

এটি তিনটি request-এর উত্তর দেয়: `GET /`-এ একটি শুভেচ্ছা, যাচাইয়ের জন্য `GET /health`, আর `POST /visits`, যা DynamoDB-তে visit গোনে।

::: python
এই পুরো block-টি CloudShell-এ paste করুন:

```bash
cat > app.py <<'EOF'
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
printf '.git\nlab.env\n' > .dockerignore
```
:::

::: node
এই পুরো block-টি CloudShell-এ paste করুন:

```bash
cat > app.mjs <<'EOF'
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
EOF
cat > package.json <<'EOF'
{
  "name": "dva-container-lab",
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
printf '.git\nlab.env\nnode_modules\n' > .dockerignore
```
:::

- **Code-এর আগে dependency:** dependency-র তালিকা একই থাকলে Docker ধীর install layer-টি আবার ব্যবহার করে।
- **`USER`:** app root হিসেবে চলে না।
- **`.dockerignore`** আপনার setting ও local file image-এর বাইরে রাখে।

### ধাপ 1.2: Build করুন ও চালান

Image build করুন:

```bash
docker build --provenance=false --build-arg VERSION=1 -t dva-lab-web:1 .
```

সেটি থেকে একটি container চালু করুন:

```bash
docker run -d --name dva-lab-web -p 8080:8080 -e AWS_REGION dva-lab-web:1
```

একটু সময় দিন, তারপর app-টি call করুন:

```bash
sleep 5
curl -s http://localhost:8080/; echo
```

Health check call করুন:

```bash
curl -s http://localhost:8080/health; echo
```

Build-এ এক-দুই মিনিট লাগে। আপনি দেখবেন শুভেচ্ছা, version `1`, আর `"key": "missing"`, কারণ এখনো কোনো secret নেই। `-p 8080:8080` CloudShell-এর port 8080-কে container-এর port 8080-এর সঙ্গে যুক্ত করে।

- [ ] শুভেচ্ছা ও version 1 দেখতে পাচ্ছেন
- [ ] Dockerfile-এ দুটি `FROM` লাইন কেন, ব্যাখ্যা করতে পারেন

## লেভেল 2: ভেতরে দেখুন

**লক্ষ্য:** আসল image-এ যে তিনটি জিনিস প্রায়ই ভুল হয়, সেগুলো যাচাই করা।

### তত্ত্ব: অন্যরা কী দেখতে পারে, আর container কীভাবে থামে

যে কেউ একটি image pull করতে পারলে তার সব layer পড়তে পারে, আর প্রতিটি `ENV` ও `ARG`-ও। কোনো layer-এ password থাকলে তা সেখানেই থেকে যায়, পরের লাইনে মুছে ফেললেও। তাই secret কখনো image-এ রাখতে নেই।

Docker বা ECS একটি container থামানোর সময় প্রথমে `SIGTERM` signal পাঠায়: "দয়া করে শেষ করো"। কিছুক্ষণ অপেক্ষার পর container-টি জোর করে বন্ধ করে। Docker 10 সেকেন্ড অপেক্ষা করে, আর ECS default-এ 30 সেকেন্ড। ভালো app এই সময়ে তার চলমান request শেষ করে।

### ধাপ 2.1: তিনটি যাচাই

Container-এ কোন user চলে, দেখুন:

```bash
docker run --rm --entrypoint id dva-lab-web:1
```

যেসব command দিয়ে image তৈরি হয়েছে, সেগুলো দেখুন:

```bash
docker history --no-trunc --format '{{.CreatedBy}}' dva-lab-web:1 | cut -c1-90 | head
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
2. **অন্যরা কী পড়তে পারে?** `docker history` প্রতিটি ধাপ দেখায়।
3. **এটি কি ভদ্রভাবে থামে?** Log-এর শেষে আছে `stopping`।

- [ ] App root হিসেবে চলে না
- [ ] Log-এ `stopping` আছে

> **পরীক্ষার সূত্র:** bracket-সহ `CMD ["python", "app.py"]` লিখুন, `CMD python app.py` নয়। Bracket না থাকলে একটি shell আপনার app চালু করে, আর সেটি `SIGTERM` app-কে না-ও পৌঁছে দিতে পারে।

## লেভেল 3: Amazon ECR-এ রাখুন

**লক্ষ্য:** image একটি private repository-তে push করা।

### তত্ত্ব: repository, tag ও scan

Amazon **ECR** image রাখে। একটি **repository**-তে একটি image-এর সব version থাকে, আর `1`-এর মতো একটি **tag** হলো তার একটির নাম। Tag **mutable** হলে কেউ একই tag দিয়ে অন্য image push করতে পারে, আর "version 1" চুপচাপ অন্য কিছু হয়ে যায়। **Immutable** tag তা আটকায়।

ECR জানা দুর্বলতার জন্য image **scan**-ও করতে পারে। Basic scanning operating system-এর package যাচাই করে। Enhanced scanning Amazon Inspector ব্যবহার করে, আর আপনার ভাষার package-ও যাচাই করে।

### ধাপ 3.1: Repository তৈরি করুন

1. **Elastic Container Registry** খুলুন, **Private registry**-র নিচে **Repositories**, তারপর **Create repository** বেছে নিন।
2. **Repository name:** `dva-lab-web`।
3. **Image tag mutability:** **Immutable**।
4. Encryption যেমন আছে তেমনই রেখে **Create** চাপুন।

এই form-এর scan setting-টি deprecated বলে চিহ্নিত। এখন scan ঠিক করতে হয় পুরো registry-র জন্য, **Features & Settings**-এ। সেগুলো যেমন আছে থাকুক।

### ধাপ 3.2: Image push করুন

Repository-টি খুলে **View push commands** বেছে নিন। Console আপনার নিজের ঠিকানা সহ চারটি command দেখায়: sign in, build, tag, push। নিচেরগুলোও তাই, আমাদের version number সহ:

Registry-তে sign in করুন:

```bash
aws ecr get-login-password | docker login --username AWS --password-stdin "$REGISTRY"
```

Registry-র ঠিকানা দিয়ে image-এ tag দিন:

```bash
docker tag dva-lab-web:1 "$REGISTRY/dva-lab-web:1"
```

Push করুন:

```bash
docker push "$REGISTRY/dva-lab-web:1"
```

Username সবসময় `AWS`, আর password 12 ঘণ্টা কাজ করে। তারপর console-এ refresh বোতামটি চাপুন:

![Repository ও তার image। এখানে Python ও Node.js দুটি version-ই আছে, তাই দুটি tag। আপনারটিতে শুধু 1 tag থাকবে।](images/containers/images.webp)

`docker images`-এর তুলনায় এখানে image কম জায়গা নেয়, কারণ ECR এটি compress করে রাখে।

### ধাপ 3.3: একটি tag বদলানোর চেষ্টা করুন

একই tag দিয়ে আরেকটি image build করুন:

```bash
docker build -q --provenance=false --build-arg VERSION=other -t "$REGISTRY/dva-lab-web:1" .
```

সেটি push করার চেষ্টা করুন:

```bash
docker push "$REGISTRY/dva-lab-web:1"
```

Push ফিরিয়ে দেওয়া হয়:

```text
tag invalid: The image tag '1' already exists in the 'dva-lab-web' repository
and cannot be overwritten because the tag is immutable.
```

Version 1 হিসেবে যা test করেছেন, version 1 হিসেবে তা-ই চলে। `latest`-এর মতো tag সেই নিশ্চয়তা দিতে পারে না।

### ধাপ 3.4: পুরোনো image নিজে নিজে মুছতে দিন

1. Repository-তে **Lifecycle policy** tab খুলে **Create rule** বেছে নিন।
2. **Rule description:** `Keep the newest 5 images`।
3. **Image tag status:** **Any**। **Match criteria:** **Image count**। **Image count before action:** `5`।
4. **Rule action** **Expire**-ই রাখুন, **Save** চাপুন, JSON-টি দেখে নিন, তারপর **Confirm** চাপুন।

![Lifecycle rule: যেকোনো tag, পাঁচটির বেশি image।](images/containers/lifecycle.webp)

Rule-টি 24 ঘণ্টার মধ্যে চলে। আসল repository-তে আগে **Preview rules** বেছে নিন। কোন কোন image মুছে যাবে, এটি তা দেখায়।

- [ ] Image ECR-এ আছে, আর তার tag বদলানো যায় না
- [ ] Lifecycle rule-টি তালিকায় আছে

> **পরীক্ষার সূত্র:** `denied: Your authorization token has expired` মানে আবার `get-login-password` চালান।

## লেভেল 4: Amazon ECS-এ একটি রেসিপি ও একটি service

**লক্ষ্য:** AWS আপনার container কীভাবে চালাবে, তা বর্ণনা করা।

### তত্ত্ব: চারটি শব্দ, আর server কার

| শব্দ | অর্থ |
| --- | --- |
| Task definition | রেসিপি: image, CPU, memory, port, role ও setting। প্রতিটি বদলে একটি নতুন **revision** হয়। |
| Task | রেসিপির একটি চলমান কপি |
| Service | যতগুলো task চান, ততগুলো চালু রাখে |
| Cluster | কিছু service ও task-এর একটি দল |

**AWS Fargate**-এ server থাকে AWS-এর, আর আপনি দাম দেন প্রতিটি task-এর CPU ও memory-র জন্য। **EC2** launch type-এ server হলো আপনার account-এর instance, আর সেগুলোর দেখাশোনা আপনার।

Fargate সবসময় **`awsvpc`** network mode ব্যবহার করে: প্রতিটি task-এর নিজের network interface ও নিজের security group থাকে।

### ধাপ 4.1: দুটি role

ECS **দুটি** role নিয়ে কাজ করে। **Execution role** হলো ECS-এর জন্য: এটি image pull করে, log লেখে ও secret আনে। **Task role** হলো **আপনার code-এর** জন্য।

1. **IAM**-এ **Roles**, **Create role**, তারপর **Custom trust policy** বেছে নিন।
2. লেখাটির জায়গায় এটি বসান, নিজের account number সহ:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {
        "Service": "ecs-tasks.amazonaws.com",
        "AWS": "arn:aws:iam::111122223333:root"
      },
      "Action": "sts:AssumeRole"
    }
  ]
}
```

3. **Next** চাপুন। প্রথম role-এর জন্য কোনো permission বেছে নেবেন না। নাম দিন `dva-lab-web-task-role`, আর তৈরি করুন।
4. দ্বিতীয় role-এর জন্য আবার একই কাজ করুন। এবার `AmazonECSTaskExecutionRolePolicy` policy-তে টিক দিন, আর নাম দিন `dva-lab-web-execution-role`।

ECS-এর লাগে শুধু `Service` লাইনটি। `AWS` লাইনটি **আপনার নিজের account**-এর identity-কে role-টি ধার নিতে দেয়, যদি তাদের সেই permission থাকে। লেভেল 5-এ বিনামূল্যে role পরীক্ষা করতে এটি কাজে লাগবে। আসল project-এ লাইনটি বাদ দিন।

### ধাপ 4.2: একটি table, একটি log group ও একটি secret

Table তৈরি করুন:

```bash
aws dynamodb create-table --table-name dva-lab-visits \
  --attribute-definitions AttributeName=page,AttributeType=S \
  --key-schema AttributeName=page,KeyType=HASH \
  --billing-mode PAY_PER_REQUEST --query TableDescription.TableName
```

একটি log group তৈরি করুন:

```bash
aws logs create-log-group --log-group-name /ecs/dva-lab-web
```

Log এক দিন রাখতে বলুন:

```bash
aws logs put-retention-policy --log-group-name /ecs/dva-lab-web --retention-in-days 1
```

একটি random key encrypt করে রাখুন:

```bash
aws ssm put-parameter --name /dva-lab/web-key --type SecureString \
  --value "$(openssl rand -hex 16)" --query Version
```

### ধাপ 4.3: Task definition তৈরি করুন

1. **Elastic Container Service** খুলুন, **Task definitions**, তারপর **Create new task definition** বেছে নিন।
2. **Task definition family:** `dva-lab-web`। **AWS Fargate**-এর টিক রাখুন, আর operating system **Linux/X86_64**-ই রাখুন।
3. **CPU:** `.25 vCPU`। **Memory:** `.5 GB`। Form-টি এর চার গুণ বা তারও বেশি দিয়ে শুরু হয়, আর Fargate-এর দাম আকার অনুযায়ী।
4. আপনার দুটি role বেছে নিন। দুবার দেখুন, কারণ নাম দুটি কাছাকাছি।

![Task definition: সবচেয়ে ছোট আকার, আর দুটি role।](images/containers/roles.webp)

5. **Container – 1**-এ নাম `web`। Image হলো ECR-এর ঠিকানাটি: `111122223333.dkr.ecr.ap-southeast-1.amazonaws.com/dva-lab-web:1`। **Browse ECR images** এটি খুঁজে দেয়।
6. **Container port:** `8080`।
7. **Environment variables**-এ এই চারটি যোগ করুন:

| Key | Value type | Value |
| --- | --- | --- |
| `AWS_REGION` | Value | `ap-southeast-1` |
| `GREETING` | Value | `Hello from Fargate` |
| `TABLE_NAME` | Value | `dva-lab-visits` |
| `API_KEY` | **ValueFrom** | `arn:aws:ssm:ap-southeast-1:111122223333:parameter/dva-lab/web-key` |

![Secret-টি শুধু একটি নির্দেশনা: ValueFrom, সঙ্গে parameter-এর ARN।](images/containers/secret.webp)

8. **Logging**-এ **Use log collection** চালু রাখুন। Log group আগে থেকেই `/ecs/dva-lab-web`। `awslogs-create-group` সারিটি **Remove** করুন, কারণ group-টি আছে, আর execution role-এর নতুন group বানানোর permission নেই।
9. **Create** চাপুন।

![Revision 1। এতে কোনো খরচ নেই, কারণ এটি শুধু একটি রেসিপি।](images/containers/task-definition.webp)

### ধাপ 4.4: একটি cluster ও একটি service

আগে একটি security group বানান। **VPC**-তে **Security groups**, তারপর **Create security group** বেছে নিন: নাম `dva-lab-web`, description `DVA lab`, আপনার default VPC, আর একটি inbound rule: **Custom TCP**, port `8080`, source **My IP**।

1. **ECS**-এ **Clusters**, তারপর **Create cluster** বেছে নিন। নাম দিন `dva-lab`, **Fargate only** রাখুন, আর তৈরি করুন। খালি cluster বিনামূল্যে।
2. Cluster-টি খুলুন। **Services** tab-এ **Create** চাপুন।
3. **Task definition family:** `dva-lab-web`। **Service name:** `web`।
4. **Desired tasks:** `0`। **এটি যেন চোখ এড়িয়ে না যায়।** `1` থাকলে একটি task চালু হয়, আর আপনি না থামানো পর্যন্ত খরচ চলে।
5. **Networking** খুলুন: আপনার default VPC, তার subnet, default-টির বদলে `dva-lab-web` security group, আর **Public IP** চালু।
6. বাকি সব যেমন আছে রেখে **Create** চাপুন।

একটু পরে service-টি **Active** হয়, 0টি চলমান task সহ। একটি task চালু করতে যা লাগে, সবই তার আছে।

Public address শুধু আপনার দর্শকদের জন্য নয়। Image pull করতে task-এর ECR পর্যন্ত একটি পথ লাগে। আমাদের subnet-গুলোতে NAT gateway নেই, তাই task নিজের public address ব্যবহার করে। আসল system-এ task-গুলো load balancer-এর পেছনে private subnet-এ থাকে।

### ধাপ 4.5: সত্যি সত্যি চালান (ঐচ্ছিক, ঘণ্টায় প্রায় US$0.02)

এই পাতার জন্য ধাপটি চালানো হয়নি, কারণ শুধু এটিরই ঘণ্টা হিসেবে খরচ হয়। পরের লেভেলগুলোর জন্য এটি লাগে না।

1. আগে লেভেল 6 করুন, যাতে execution role secret-টি পড়তে পারে। নইলে task চালু হতে পারে না।
2. Service-টি খুলুন, **Update service** বেছে নিন, **Desired tasks** `1` করুন, আর **Update** চাপুন।
3. এক-দুই মিনিট পরে **Tasks** tab-এ task-টি খুলুন। তার **Public IP** কপি করে browser-এ `http://THE-ADDRESS:8080/` খুলুন।
4. **Logs** tab-এ নিজের request-টি পাবেন।
5. **Desired tasks আবার `0` করুন**, আর task-এর তালিকা খালি হওয়া পর্যন্ত অপেক্ষা করুন।

- [ ] সারণির চারটি শব্দ ব্যাখ্যা করতে পারেন
- [ ] Service-এ 0টি চলমান task দেখাচ্ছে

## লেভেল 5: আপনার code-এর permission

**লক্ষ্য:** দুটি role-এর পার্থক্য দেখা।

### তত্ত্ব: container তার permission কোথা থেকে পায়

আপনার image-এ কোনো access key নেই, আর কখনো থাকাও উচিত নয়। ECS-এ SDK task-এর ভেতরের একটি address-এর কাছে temporary credentials চায়, আর পায় **task role**-এর credentials। সেগুলো সে নিজেই নবায়ন করে। Code বদলায় না।

| যা ঘটে | যে role দেখবেন |
| --- | --- |
| Task কখনো শুরু হয় না: image pull করতে বা secret আনতে পারে না | Execution role |
| App চলে, কিন্তু তার AWS call `AccessDenied` পায় | Task role |

এই লেভেলে আপনার container CloudShell-এ চলে, task role-এর ধার করা credentials নিয়ে। Code-এর কাছে এটি ECS-এ চলার মতোই।

### ধাপ 5.1: Role ছাড়া

Table-এর নাম দিয়ে app চালু করুন:

```bash
docker run -d --name visits -p 8080:8080 -e AWS_REGION -e TABLE_NAME=dva-lab-visits \
  dva-lab-web:1
```

একটু সময় দিন, তারপর একটি visit গোনার চেষ্টা করুন:

```bash
sleep 5
curl -s -X POST http://localhost:8080/visits; echo
```

Log পড়ুন:

```bash
docker logs visits
```

Container-টি মুছুন:

```bash
docker rm -f visits
```

উত্তর আসে `can't count visits`, আর log বলে যে কোনো credentials নেই। এটি ভালো খবর: এই image থেকে কেউ key চুরি করতে পারবে না।

### ধাপ 5.2: Task role সহ

এই script একটি command-এর জন্য একটি role ধার নেয়। এটি paste করুন:

```bash
cat > as-role.sh <<'EOF'
#!/bin/bash
# as-role.sh task|execution COMMAND...   runs the command with the permissions of that role
keys=$(aws sts assume-role --role-session-name practice \
  --role-arn "arn:aws:iam::$ACCOUNT_ID:role/dva-lab-web-$1-role" \
  --query "Credentials.[AccessKeyId, SecretAccessKey, SessionToken]" --output text) || exit 1
read -r AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY AWS_SESSION_TOKEN <<< "$keys"
export AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY AWS_SESSION_TOKEN
shift
"$@"
EOF
cat > visit.sh <<'EOF'
#!/bin/bash
docker run -d --name visits -p 8080:8080 -e AWS_REGION -e TABLE_NAME=dva-lab-visits \
  -e AWS_ACCESS_KEY_ID -e AWS_SECRET_ACCESS_KEY -e AWS_SESSION_TOKEN dva-lab-web:1 > /dev/null
until curl -s http://localhost:8080/health > /dev/null; do sleep 1; done
curl -s -X POST http://localhost:8080/visits
echo
docker logs visits
docker rm -f visits > /dev/null
EOF
```

Task role দিয়ে একটি visit গোনার চেষ্টা করুন:

```bash
chmod +x as-role.sh visit.sh
./as-role.sh task ./visit.sh
```

আবার `can't count visits`, কিন্তু এবার কারণ আলাদা। Log-এ role-টির নাম আছে: `assumed-role/dva-lab-web-task-role/… is not authorized to perform: dynamodb:UpdateItem`। App-এর এখন পরিচয় আছে, কিন্তু permission নেই।

### ধাপ 5.3: ঠিক একটি action-এর অনুমতি দিন

1. **IAM**-এ `dva-lab-web-task-role` role-টি খুলুন।
2. **Add permissions**, **Create inline policy**, তারপর **JSON** বেছে নিন। নিজের account number সহ এটি paste করুন:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "dynamodb:UpdateItem",
      "Resource": "arn:aws:dynamodb:ap-southeast-1:111122223333:table/dva-lab-visits"
    }
  ]
}
```

3. নাম দিন `count-visits`, আর তৈরি করুন। প্রায় 20 সেকেন্ড অপেক্ষা করে দুবার চেষ্টা করুন:

```bash
./as-role.sh task ./visit.sh
```

আরও একবার:

```bash
./as-role.sh task ./visit.sh
```

এবার visit গোনা হয়: `1`, তারপর `2`। Image বা code, কোনোটিই বদলাননি।

- [ ] দুটি error-ই দেখেছেন: credentials নেই, আর permission নেই
- [ ] আপনার code কোন role ব্যবহার করে, বলতে পারেন

> **পরীক্ষার সূত্র:** "container-এর application DynamoDB থেকে `AccessDenied` পায়" মানে: **task role** বাড়ান, execution role নয়, আর image-এ কখনো key রাখবেন না।

## লেভেল 6: একটি secret দিন

**লক্ষ্য:** app-কে একটি secret দেওয়া, আর একটি task কেন শুরু হয় না তা জানা।

### তত্ত্ব: Value নাকি ValueFrom

**Value** দিলে লেখাটি task definition-এর ভেতরেই থাকে, আর যে কেউ task definition দেখতে পারে, সে তা পড়তে পারে। **ValueFrom** দিলে থাকে শুধু Parameter Store বা Secrets Manager-এর একটি secret-এর ঠিকানা। App শুরু হওয়ার **আগে** ECS মানটি আনে, আর environment variable হিসেবে দেয়। তাই এটি **execution role**-এর কাজ।

তা না পারলে task **`ResourceInitializationError`** দিয়ে থেমে যায়। কারণটি console-এ পাবেন: cluster, **Tasks** tab, থেমে যাওয়া task-এর filter, task-টি খুলে **Stopped reason** পড়ুন। ECS থেমে যাওয়া task মাত্র প্রায় এক ঘণ্টা রাখে।

### ধাপ 6.1: Execution role হয়ে secret আনুন

শুরুর আগে ECS যা করে, আপনিও তা-ই করছেন। Command-টি শুধু নাম দেখায়, মান কখনো নয়:

```bash
./as-role.sh execution aws ssm get-parameters --names /dva-lab/web-key \
  --with-decryption --query "Parameters[].Name"
```

`AccessDeniedException`: execution role-এর `ssm:GetParameters` call করার permission নেই। ঠিক এই ভুলে একটি task কখনোই চালু হতো না।

### ধাপ 6.2: ঠিক করুন

1. `dva-lab-web-execution-role` role-টি খুলে `read-key` নামে এই inline policy যোগ করুন:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "ssm:GetParameters",
      "Resource": "arn:aws:ssm:ap-southeast-1:111122223333:parameter/dva-lab/web-key"
    }
  ]
}
```

2. প্রায় 20 সেকেন্ড অপেক্ষা করে ধাপ 6.1-এর command-টি আবার চালান। এটি parameter-এর নাম দেখায়।

Parameter-টি নিজের KMS key দিয়ে encrypt করলে role-টির `kms:Decrypt`-ও লাগে।

### ধাপ 6.3: Secret-টি খুঁজুন

1. Task definition খুলে **JSON** tab বেছে নিন।
2. `secrets` খুঁজুন। সেখানে শুধু ARN আছে, কোনো মান নেই।

- [ ] একটি task কেন থেমেছে, কোথায় পড়তে হয় জানেন
- [ ] Secret-টি image বা task definition-এ নেই

> **পরীক্ষার সূত্র:** secret পড়া হয় **task শুরু হওয়ার সময়**। সেটি বদলালে নতুন task চালু করুন: **Update service**, সঙ্গে **Force new deployment**।

## লেভেল 7: Release ও rollback

**লক্ষ্য:** version 2 ছাড়া, আর ভাঙা version-এ কী ঘটে তা জানা।

### তত্ত্ব: release-এর চারটি উপায়

| কৌশল | কী করে | যখন বেছে নেবেন |
| --- | --- | --- |
| Rolling | ধাপে ধাপে task বদলায় | সহজ default |
| Blue/green | পুরোনোর পাশে নতুন version চালু করে, তারপর সব traffic সরায় | বদলের আগে পরীক্ষা, আর দ্রুত ফেরার পথ |
| Canary | আগে traffic-এর ছোট একটি অংশ পাঠায়, তারপর বাকিটা | আসল user নিয়ে কম ঝুঁকি |
| Linear | সমান সমান ধাপে traffic সরায় | ধীর, স্থির পরিবর্তন |

দুটি সংখ্যা rolling update নিয়ন্ত্রণ করে। **Min running tasks** 100% মানে: যতগুলো চেয়েছেন, তার কম কখনো নয়। **Max running tasks** 200% মানে: কিছুক্ষণের জন্য সর্বোচ্চ দ্বিগুণ। তাই ECS আগে নতুন task চালু করে, তারপর পুরোনোটি থামায়।

**Deployment circuit breaker** চালু হতে না পারা task গোনে। বেশি হলে deployment থামিয়ে দেয়। **Rollback on failures** থাকলে শেষ যে version কাজ করেছিল, তাতে ফিরেও যায়।

### ধাপ 7.1: দ্বিতীয় version

Version 2 build করুন:

```bash
docker build -q --provenance=false --build-arg VERSION=2 -t "$REGISTRY/dva-lab-web:2" .
```

Push করুন:

```bash
docker push -q "$REGISTRY/dva-lab-web:2"
```

1. `dva-lab-web` task definition খুলে **Create new revision** বেছে নিন।
2. Image-এর ঠিকানার শেষে `1` বদলে `2` করুন। **Create** চাপুন। একটি revision বদলানো যায় না, তাই এটি **revision 2**।

### ধাপ 7.2: Release করুন

1. `web` service খুলে **Update service** বেছে নিন।
2. Revision `2` বেছে নিন। **Desired tasks** `0`-ই রাখুন।
3. **Deployment options** ও **Deployment failure detection** খুলে তত্ত্বের setting-গুলো খুঁজুন:

![Default: 100% ও 200%, আর rollback সহ একটি circuit breaker।](images/containers/breaker.webp)

4. **Update** চাপুন, আর **Deployments** tab দেখুন। Revision 2-এর deployment অল্প সময়েই শেষ হয়।

![Service এখন revision 2 ব্যবহার করে। এটি 0টি task চায়, তাই কিছুই চলে না।](images/containers/service.webp)

0টি task-এ বদলানোর কিছু নেই, তাই এতে শুধু পথটি দেখা যায়, task-এর জায়গা বদল নয়।

### ধাপ 7.3: ভাঙা release দেখতে কেমন

এটি পড়ুন। [CLI সংস্করণে](containers.bn.html) চলমান একটি task নিয়ে তা দেখতে পারবেন।

ধরুন revision 3-এ আছে `3` tag, যা কখনো push করা হয়নি। নতুন task-গুলো **`CannotPullContainerError`** দিয়ে থেমে যায়। পুরো সময় পুরোনো task উত্তর দিতে থাকে, কারণ নতুন একটি ঠিকমতো না চলা পর্যন্ত ECS সেটি থামায় না। তিনটি task ব্যর্থ হলে circuit breaker হাল ছেড়ে দেয়, আর service revision 2-তে ফিরে যায়।

- [ ] Service revision 2 ব্যবহার করছে
- [ ] User কেন ভাঙা release টের পায় না, বলতে পারেন

> **পরীক্ষার সূত্র:** 4টি task, সর্বনিম্ন 50% ও সর্বোচ্চ 200% হলে update-এর সময় ECS অন্তত 2টি রাখে এবং সর্বোচ্চ 8টি চালায়।

## লেভেল 8: Scale, সেরে ওঠা ও বাছাই

**লক্ষ্য:** একটি service কীভাবে বাড়ে, আর কখন অন্য কিছু ব্যবহার করবেন তা জানা।

### তত্ত্ব: যা চান, আর যা চলছে

আপনি যতগুলো task **চান** আর যতগুলো **চলছে**, service সারাক্ষণ তা মিলিয়ে দেখে। একটি task শেষ হলে নতুন একটি শুরু হয়। তিনটি চাইলে আরও দুটি শুরু হয়।

**Service auto scaling** আপনার হয়ে এই চাওয়া সংখ্যাটি বদলায়। **Target tracking**-এ আপনি একটি মান বলে দেন, যেমন গড়ে 50% CPU। এর ওপরে গেলে ECS task বাড়ায়, আর ব্যবহার অনেকটা কমে গেলে কমায়।

### ধাপ 8.1: Setting-গুলো খুঁজুন

1. Service খুলে **Update service** বেছে নিন, আর **Service auto scaling** খুলুন।
2. এটি চালু করে field-গুলো দেখুন: একটি সর্বনিম্ন, একটি সর্বোচ্চ, আর একটি policy, যাতে metric ও target value থাকে।
3. **Cancel** চাপুন। **এটি save করবেন না।** সর্বনিম্ন 1 হলে auto scaling একটি task চালু করে দিত।

### ধাপ 8.2: Code-এর জন্য সঠিক জায়গা বেছে নিন

| আপনার আছে | বেছে নিন |
| --- | --- |
| কোনো event-এর পরে ছোট কাজ, সর্বোচ্চ 30 মিনিট | AWS Lambda। এটি 10 GB পর্যন্ত container image-ও চালায়। |
| Server ছাড়া container-এ একটি web service বা লম্বা কাজ | Fargate-এ ECS |
| বিশেষ instance type বা host-এর পুরো নিয়ন্ত্রণ লাগে এমন container | EC2-তে ECS |
| আগে থেকেই Kubernetes ব্যবহার করে এমন team | Amazon EKS |
| এমন container, যা অল্প সিদ্ধান্তে public website হবে | ECS Express Mode, যা service ও তার load balancer বানিয়ে দেয় |

AWS App Runner, যার কথা পুরোনো course-এ আছে, **নতুন গ্রাহকদের জন্য বন্ধ**।

- [ ] Target tracking এক বাক্যে বোঝাতে পারেন
- [ ] কখন Lambda বেশি ভালো, বলতে পারেন

## লেভেল 9: CloudFormation দিয়ে আবার তৈরি করুন

**লক্ষ্য:** একটি file-এ role, network, table, task ও service-এর বর্ণনা দেওয়া।

### তত্ত্ব: অংশগুলো একে অন্যের সঙ্গে যুক্ত

হাতে প্রায় দশটি জিনিস বানিয়েছেন, আর প্রতিটির অন্য একটির নাম লাগে। Template-এ `!Ref` ও `!GetAtt` এই সংযোগ তৈরি করে, আর CloudFormation সঠিক ক্রম খুঁজে নেয়। নতুন version-এর জন্য শুধু `Image` parameter বদলাবেন।

`Tasks` parameter-এর default `0`, তাই এই stack-ও কোনো task চালু করে না।

### ধাপ 9.1: Stack তৈরি করুন

এই block-টি paste করুন:

```bash
cat > template.yaml <<'EOF'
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
  Tasks:
    Type: Number
    Default: 0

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
      DesiredCount: !Ref Tasks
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
EOF
```

আপনার default VPC ও এর subnet-গুলো খুঁজে নিন:

```bash
VPC_ID=$(aws ec2 describe-vpcs --filters Name=is-default,Values=true \
  --query "Vpcs[0].VpcId" --output text)
SUBNETS=$(aws ec2 describe-subnets --filters "Name=vpc-id,Values=$VPC_ID" \
  --query "Subnets[].SubnetId" --output text | tr '\t' ',')
```

Stack deploy করুন:

```bash
aws cloudformation deploy --stack-name dva-lab-containers \
  --template-file template.yaml --capabilities CAPABILITY_IAM \
  --parameter-overrides "Image=$REGISTRY/dva-lab-web:2" Cpu=X86_64 \
  "Vpc=$VPC_ID" "Subnets=$SUBNETS" AllowedAddress=192.0.2.1/32
```

`192.0.2.1` উদাহরণের জন্য রাখা একটি address, তাই app-এ কেউ পৌঁছাতে পারে না। নিজের জন্য খুলতে চাইলে `/32` সহ নিজের address দিন।

### ধাপ 9.2: দেখে নিন

1. **CloudFormation**-এ `dva-lab-containers` stack খুলে **Resources** tab বেছে নিন। সেখানে আটটি resource আছে।
2. Service-এর link-এ যান। তার নিজের cluster আছে, আর 0টি চলমান task।

- [ ] Stack তৈরি হয়েছে
- [ ] নতুন version-এর জন্য কোন parameter বদলাতে হয়, জানেন

## কোনো সমস্যা হলে

| যা দেখছেন | সম্ভাব্য কারণ | যা করবেন |
| --- | --- | --- |
| `No such image: dva-lab-web:1` | CloudShell নতুন করে শুরু হয়েছে | Image আবার build করুন |
| `no space left on device` | পুরোনো image-এ CloudShell ভরে গেছে | `docker system prune` সেগুলো মোছে, যা কোনো container ব্যবহার করে না |
| `no basic auth credentials` বা `authorization token has expired` | ECR-এ sign in করা নেই | আবার `get-login-password` চালান |
| `tag … already exists … cannot be overwritten` | Tag immutable | নতুন একটি tag দিন |
| `as-role.sh`-এ `sts:AssumeRole`-এর `AccessDenied` | Trust policy-তে অন্য account number, বা আপনার role নেওয়ার permission নেই | Trust policy-র `AWS` লাইনটি দেখুন |
| Log-এ `exec format error` | Image অন্য processor-এর জন্য | Task definition-এ একই architecture বেছে নিন |
| `CannotPullContainerError` | ভুল tag, ECR-এ যাওয়ার পথ নেই, বা execution role | Image, public address বা NAT, তারপর role দেখুন |
| `ResourceInitializationError` | ECS secret আনতে বা service-এ পৌঁছাতে পারছে না | Execution role, তারপর network দেখুন |
| `OutOfMemoryError`, বা exit code 137 | Container অনুমতির চেয়ে বেশি memory নিয়েছে | Memory বাড়ান, বা leak ঠিক করুন |
| `Unable to assume the service linked role` | এই account-এ ECS নতুন | এক মিনিট অপেক্ষা করে আবার চেষ্টা করুন |

## Clean up

একই দিনে করুন। ঐচ্ছিক ধাপ 4.5 করে থাকলে service আগে মুছুন, কারণ চলমান task-এর খরচ হয়।

1. **CloudFormation:** `dva-lab-containers` stack মুছুন, আর সেটি চলে যাওয়া পর্যন্ত অপেক্ষা করুন।
2. **ECS:** `dva-lab` cluster খুলে `web` service বেছে নিন, আর **Force delete** সহ **Delete service** দিন। তারপর cluster মুছুন।
3. **ECS, Task definitions:** `dva-lab-web` খুলে সব revision বেছে **Actions**, **Deregister** দিন। `dva-lab-stack`-এর ক্ষেত্রেও তাই করুন।
4. **ECR:** `dva-lab-web` repository তার image সহ মুছুন।
5. **IAM:** `dva-lab-web-task-role` ও `dva-lab-web-execution-role` role মুছুন।
6. **VPC:** `dva-lab-web` security group মুছুন।
7. বাকিটা CloudShell-এ দ্রুত হয়:

```bash
aws logs delete-log-group --log-group-name /ecs/dva-lab-web
aws dynamodb delete-table --table-name dva-lab-visits --query TableDescription.TableName
aws ssm delete-parameter --name /dva-lab/web-key
docker system prune --all --force
rm -r ~/dva-cont-lab
```

8. কিছু বাকি আছে কি না যাচাই করুন। পাঁচটি তালিকাই খালি আসার কথা, যদি না অন্য ল্যাবের resource থেকে থাকে:

```bash
aws ecs list-clusters --query "clusterArns[?contains(@, 'dva-lab')]"
aws ecr describe-repositories \
  --query "repositories[?starts_with(repositoryName, 'dva-lab')].repositoryName"
aws dynamodb list-tables --query "TableNames[?starts_with(@, 'dva-lab')]"
aws iam list-roles --query "Roles[?starts_with(RoleName, 'dva-lab')].RoleName"
aws cloudformation describe-stacks \
  --query "Stacks[?contains(StackName, 'dva-lab')].StackName"
```

প্রথম cluster-এর সঙ্গে AWS `AWSServiceRoleForECS` role-ও তৈরি করেছে, যাতে ECS আপনার account-এ কাজ করতে পারে। এতে কোনো খরচ নেই, আর এটি রেখে দিতে পারেন।

- [ ] ল্যাবের কোনো cluster, repository, table, role বা stack বাকি নেই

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
