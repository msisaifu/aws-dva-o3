# দিন 19: Container, Amazon ECR, Amazon ECS ও AWS Fargate

**Domain:** Testing and Deployment (22%)

"আমার computer-এ তো চলে" আর অজুহাত থাকে না, যখন computer-টিই package-এর অংশ। Container image-এ থাকে code, runtime ও library। ECR সেটি রাখে, ECS ঠিক করে কোথায় চলবে, আর Fargate হলো সেই জায়গা, যেখানে কোনো server-এর দেখাশোনা লাগে না।

## Objectives

- [ ] Dockerfile এমন ক্রমে সাজানো, যাতে build দ্রুত ও image ছোট হয়
- [ ] বদলানো যায় না এমন tag দিয়ে ECR-এ image push করা
- [ ] Scanning ও lifecycle policy ঠিক করা
- [ ] Task definition পড়া, আর তার দুটি role আলাদা করা
- [ ] Service কীভাবে task চালু রাখে ও বদলায়, ব্যাখ্যা করা
- [ ] থেমে যাওয়া task-এর কারণ খুঁজে বের করা

## Core concepts

### Image ও layer

Dockerfile-এর প্রতিটি instruction একটি **layer** যোগ করতে পারে। কোনো layer বা তার আগের কিছু না বদলালে Docker সেটি আবার ব্যবহার করে। তাই যা কম বদলায়, তা আগে রাখুন:

```dockerfile
FROM public.ecr.aws/docker/library/python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py .
RUN useradd --uid 1000 web
USER 1000
EXPOSE 8080
CMD ["python", "app.py"]
```

- `app.py` বদলালে শুধু শেষের layer আবার তৈরি হয়। ধীর `pip install` cache-এ থেকে যায়।
- **Multi-stage build** এক image-এ compile করে, আর শুধু ফলাফল ছোট একটি image-এ কপি করে।
- Image-এ কখনো secret রাখবেন না। পরের instruction ফাইলটি মুছলেও তা একটি layer-এ থেকে যায়।
- Root হিসেবে চালাবেন না, আর `.git` ও `.env` লিখুন `.dockerignore`-এ।

### Amazon ECR

| Feature | ব্যবহার |
| --- | --- |
| **Login** | `aws ecr get-login-password` এমন password দেয়, যা **12 ঘণ্টা** চলে |
| **Immutable tag** | `1.4.2`-এর মতো tag আর বদলে লেখা যায় না |
| **Digest** | `sha256:…` ঠিক একটি image-কেই বোঝায়, tag-এর যা-ই হোক |
| **Basic scanning** | Operating system package-এ জানা দুর্বলতা খোঁজে |
| **Enhanced scanning** | Amazon Inspector language package-ও দেখে, আর নতুন দুর্বলতা প্রকাশ হলে আবার scan করে |
| **Lifecycle policy** | Storage বাঁচাতে বয়স বা সংখ্যা ধরে পুরোনো image মোছে |
| **Repository policy** | অন্য account-কে pull করতে দেয় |

Production-এ `latest` এড়িয়ে চলুন। এটি কোন code, কেউ বলতে পারে না, আর আগের অবস্থায় ফেরা হয়ে যায় অনুমানের খেলা।

### Amazon ECS-এর শব্দ

| শব্দ | অর্থ |
| --- | --- |
| **Cluster** | Task ও service-এর একটি যৌক্তিক group |
| **Task definition** | রেসিপি: image, CPU, memory, port, variable, role, log। প্রতিটি পরিবর্তন নতুন একটি **revision** তৈরি করে। |
| **Task** | রেসিপির একটি চলমান কপি |
| **Service** | **Desired count** সংখ্যক task চালু রাখে, আর সেগুলো load balancer-এর সঙ্গে যুক্ত করে |

| Capacity | আপনি যা দেখেন | যখন বেছে নেবেন |
| --- | --- | --- |
| **AWS Fargate** | শুধু task | বেশির ভাগ service, আর ওঠানামা করা traffic |
| **Amazon EC2** | Instance, তার update ও agent | GPU, বিশেষ instance type, বা স্থির ও ঘন ব্যবহার |

Fargate সব সময় **`awsvpc`** network mode ব্যবহার করে: প্রতিটি task-এর নিজস্ব network interface ও security group থাকে। তাই load balancer-এর পেছনে target type হতে হবে **`ip`**।

### দুটি role

| Role | কে ব্যবহার করে | কীসের জন্য |
| --- | --- | --- |
| **Task execution role** | ECS, আপনার code শুরু হওয়ার **আগে** | Image pull করা, log লেখা, task-এর secret আনা |
| **Task role** | **আপনার code** | DynamoDB, S3 ও অন্য service call করা |

Task শুরু হতে না পারলে execution role দেখুন। আপনার code `AccessDenied` পেলে task role দেখুন।

### Health check

| Check | কে জিজ্ঞেস করে | ব্যর্থ হলে |
| --- | --- | --- |
| **Container health check** | ECS container-এর **ভেতরে** একটি command চালায় | Service task-টি বদলে দেয় |
| **Load balancer health check** | Target group একটি path-এ request পাঠায় | Target traffic পায় না, আর service task-টি বদলে দেয় |

ধীর application-কে সময় দিন: container check-এর জন্য `startPeriod`, আর load balancer-এর জন্য service-এর **health check grace period**। এগুলো না থাকলে যে task তখনো চালু হচ্ছে, ECS সেটিকেও থামিয়ে দেয়।

### Rolling update

```flow
আপনি **নতুন revision** register করে service update করেন
ECS পুরোনো task-এর পাশে নতুন task চালু করে, `maximumPercent` পর্যন্ত
নতুন task কি সুস্থ?
হ্যাঁ: পুরোনো task তার connection শেষ করে থামে | না: **circuit breaker** থাকলে ECS deployment থামায় ও rollback করতে পারে
```

- **`minimumHealthyPercent`** হলো সর্বনিম্ন যতটা চালু থাকতেই হবে। এটি 100 ও সর্বোচ্চ 200 হলে ECS পুরোনো task থামানোর আগে নতুনটি চালু করে।
- Circuit breaker না থাকলে ECS ত্রুটিপূর্ণ version বারবার চালু করার চেষ্টা করতে থাকে।
- ECS task থামাতে `SIGTERM` পাঠায়, আর default-এ **30 সেকেন্ড** পরে `SIGKILL`। এই সময়ে চলমান request শেষ করুন।

### সাধারণ ব্যর্থতা

| Message বা লক্ষণ | সাধারণ কারণ |
| --- | --- |
| `CannotPullContainerError` | ভুল image-এর নাম বা tag, execution role-এ permission নেই, বা private subnet থেকে ECR-এ যাওয়ার পথ নেই |
| `ResourceInitializationError` | একটি secret বা log group-এ পৌঁছানো যায় না: permission বা network |
| `exec format error` | Image অন্য processor-এর জন্য বানানো, যেমন x86-এর বদলে ARM |
| Exit code 137 | Container জোর করে থামানো হয়েছে, প্রায়ই বেশি memory ব্যবহারের জন্য |
| `Essential container in task exited` | Application শেষ হয়ে গেছে। তার log পড়ুন। |
| Health check ব্যর্থ, application চলছে | ভুল port বা path, security group, বা application শুধু `127.0.0.1`-এ শোনে |

**Private subnet**-এর task ECR-এ পৌঁছায় NAT gateway দিয়ে, বা VPC endpoint দিয়ে: `ecr.api`, `ecr.dkr`, আর **S3-র একটি gateway endpoint**, কারণ layer-গুলো সেখানে থাকে। `awslogs` driver থাকলে `logs`-এর জন্যও একটি যোগ করুন।

## Exam traps and keywords

| প্রশ্নে যা দেখবেন | যা ভাববেন |
| --- | --- |
| "Containers without managing servers" | Fargate |
| "Image tags must never be overwritten" | Immutable tag |
| "Scan language packages continuously" | Enhanced scanning |
| "Remove old images automatically" | Lifecycle policy |
| "The application can't read the S3 bucket" | Task role |
| "The task can't fetch its secret at start" | Execution role |
| "Stop a bad deployment automatically" | Rollback-সহ deployment circuit breaker |
| "Tasks are replaced while still starting" | Grace period |

- **ফাঁদ: environment variable-এ access key।** Task role ব্যবহার করুন।
- **ফাঁদ: `environment`-এ secret।** Task definition পড়তে পারে এমন সবাই তা দেখে। Secret-এর ARN দিয়ে `secrets` ব্যবহার করুন।
- **ফাঁদ: একই tag-এ নতুন image দিলে চলমান task update হয়।** হয় না। নতুন একটি deployment শুরু করুন।
- **ফাঁদ: `EXPOSE` port খুলে দেয়।** এটি শুধু একটি নোট। ঠিক করে port mapping ও security group।

## Hands-on lab

0.25 vCPU-র একটি Fargate task-এর খরচ ঘণ্টায় কয়েক US cent, আর তার public IP address-এর প্রায় আধা cent। শেষে সব মুছে ফেলুন। Deploy করতে না পারলে push পর্যন্ত ধাপগুলো করুন, তারপর task definition লাইন ধরে ধরে ব্যাখ্যা করুন।

- [ ] এটি `app.py` নামে সেভ করুন। এটি শুধু standard library ব্যবহার করে, তাই একটি খালি `requirements.txt` তৈরি করুন:

```python
import json
import os
import signal
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

VERSION = os.environ.get("APP_VERSION", "dev")


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        status = {"/health": 200, "/": 200}.get(self.path, 404)
        body = json.dumps({"path": self.path, "version": VERSION}).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def stop(signum, frame):
    print("SIGTERM received, stopping", flush=True)
    sys.exit(0)


signal.signal(signal.SIGTERM, stop)
print(f"version {VERSION} listens on 8080", flush=True)
ThreadingHTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
```

- [ ] ওপরের Dockerfile সেভ করুন, image build করুন, আর test করুন:

```bash
docker build --platform linux/amd64 -t dva-api:1.0.0 .
docker run --rm -d -p 8080:8080 --name dva-api dva-api:1.0.0
curl -s http://localhost:8080/health
docker stop dva-api
```

- [ ] Immutable tag ও scanning-সহ একটি repository তৈরি করুন, তারপর push করুন:

```bash
export AWS_DEFAULT_REGION=ap-southeast-2
ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
REGISTRY=$ACCOUNT.dkr.ecr.$AWS_DEFAULT_REGION.amazonaws.com
aws ecr create-repository --repository-name dva-api \
  --image-tag-mutability IMMUTABLE \
  --image-scanning-configuration scanOnPush=true
aws ecr get-login-password | docker login --username AWS --password-stdin $REGISTRY
docker tag dva-api:1.0.0 $REGISTRY/dva-api:1.0.0
docker push $REGISTRY/dva-api:1.0.0
```

- [ ] Code বদলান, একই tag দিয়ে build করুন, আর আবার push করুন। ECR তা ফিরিয়ে দেয়। `1.0.1` ব্যবহার করুন।
- [ ] শেষ পাঁচটি image রাখে এমন একটি lifecycle policy যোগ করুন:

```bash
aws ecr put-lifecycle-policy --repository-name dva-api --lifecycle-policy-text '{
  "rules": [{
    "rulePriority": 1,
    "selection": {"tagStatus": "any", "countType": "imageCountMoreThan", "countNumber": 5},
    "action": {"type": "expire"}
  }]
}'
```

- [ ] এই task definition পড়ুন। প্রতিটি লাইনের জন্য বলুন, কে এটি ব্যবহার করে আর এটি না থাকলে কী ভাঙে:

```json
{
  "family": "dva-api",
  "requiresCompatibilities": ["FARGATE"],
  "networkMode": "awsvpc",
  "cpu": "256",
  "memory": "512",
  "runtimePlatform": {"cpuArchitecture": "X86_64", "operatingSystemFamily": "LINUX"},
  "executionRoleArn": "arn:aws:iam::111122223333:role/dva-api-execution",
  "taskRoleArn": "arn:aws:iam::111122223333:role/dva-api-task",
  "containerDefinitions": [{
    "name": "api",
    "image": "111122223333.dkr.ecr.ap-southeast-2.amazonaws.com/dva-api:1.0.0",
    "essential": true,
    "portMappings": [{"containerPort": 8080}],
    "environment": [{"name": "APP_VERSION", "value": "1.0.0"}],
    "healthCheck": {
      "command": ["CMD-SHELL", "python -c \"import urllib.request as u; u.urlopen('http://localhost:8080/health')\" || exit 1"],
      "interval": 30,
      "retries": 3,
      "startPeriod": 10
    },
    "logConfiguration": {
      "logDriver": "awslogs",
      "options": {
        "awslogs-group": "/ecs/dva-api",
        "awslogs-region": "ap-southeast-2",
        "awslogs-stream-prefix": "api"
      }
    }
  }]
}
```

- [ ] Deploy করতে container ল্যাবের Level 4 থেকে 9 অনুসরণ করুন। সেখানে role, network, service ও rollback ধাপে ধাপে তৈরি হয়।
- [ ] পরিষ্কার করুন: service, cluster, log group ও role মুছুন, তারপর `aws ecr delete-repository --repository-name dva-api --force` দিয়ে repository মুছুন।

## Flashcards

- Code-এর আগে `requirements.txt` কপি করা কেন? :: শুধু code বদলালে install করা dependency cache-এ থেকে যায়।
- ECR login কতক্ষণ চলে? :: 12 ঘণ্টা।
- Immutable tag কী ঠেকায়? :: আগের একটি tag অন্য image দিয়ে বদলে লেখা।
- Enhanced scanning কী ব্যবহার করে? :: Amazon Inspector।
- ECR-এর lifecycle policy কী করে? :: বয়স বা সংখ্যা ধরে পুরোনো image মোছে।
- কোন role image pull করে? :: Task execution role।
- আপনার code কোন role ব্যবহার করে? :: Task role।
- Service কী করে? :: কাঙ্ক্ষিত সংখ্যক task চালু রাখে।
- Fargate কোন network mode ব্যবহার করে? :: `awsvpc`, load balancer-এর পেছনে target type `ip`।
- Deployment circuit breaker কী করে? :: ব্যর্থ হতে থাকা deployment থামায় ও rollback করতে পারে।
- Exit code 137-এর মানে প্রায়ই কী? :: Container জোর করে থামানো হয়েছে, প্রায়ই memory-র অভাবে।
- ECR-এর জন্য private task-এর কোন endpoint লাগে? :: `ecr.api`, `ecr.dkr` ও S3-র একটি gateway endpoint।

## Sources

- [ECR authentication](https://docs.aws.amazon.com/AmazonECR/latest/userguide/registry_auth.html)
- [Immutable tags](https://docs.aws.amazon.com/AmazonECR/latest/userguide/image-tag-mutability.html)
- [Image scanning](https://docs.aws.amazon.com/AmazonECR/latest/userguide/image-scanning.html)
- [ECR interface endpoints](https://docs.aws.amazon.com/AmazonECR/latest/userguide/vpc-endpoints.html)
- [Task execution role](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/task_execution_IAM_role.html)
- [Task role](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/task-iam-roles.html)
- [Container health checks](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/healthcheck.html)
- [Rolling updates](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/deployment-type-ecs.html)
- [Stopped task errors](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/stopped-task-error-codes.html)

## Question 1

**Domain:** Security
**Topic:** ECS roles

AWS Fargate-এ একটি Amazon ECS task-এর application ঠিকমতো শুরু হয়, আর তার log CloudWatch-এ দেখা যায়। Amazon S3 থেকে একটি object পড়তে গেলে সেটি `AccessDenied` পায়।

Developer-এর কী করা উচিত?

- A. Task execution role-এ S3 permission যোগ করা
- B. Task role-এ S3 permission যোগ করা
- C. Task definition-এর environment-এ একটি access key রাখা
- D. Task-এর security group-এ ভেতরে আসা traffic-এর জন্য port 443 খোলা

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Application-এর নিজের call task role ব্যবহার করে। Execution role দিয়ে ECS task শুরু করে, আর তা আগেই কাজ করছে। Task definition-এর access key পড়া যায় এবং নিজে থেকে বদলায় না। ফিরিয়ে দিয়েছে IAM, অর্থাৎ request আগেই S3-তে পৌঁছেছে।

</details>

## Question 2

**Domain:** Troubleshooting and Optimization
**Topic:** Image pull

NAT gateway নেই এমন private subnet-এ Fargate task `CannotPullContainerError` দিয়ে ব্যর্থ হয়। VPC-তে `ecr.api` ও `ecr.dkr`-এর interface endpoint আছে, আর execution role ঠিক আছে।

কী নেই?

- A. Repository-র জন্য একটি public IP address
- B. অন্য একটি VPC-তে internet gateway
- C. Task definition-এ বেশি CPU
- D. Subnet-এর route table-এ Amazon S3-র একটি gateway endpoint

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** ECR image layer রাখে S3-তে, তাই task-এর সেখানেও যাওয়ার পথ লাগে। Repository-র নিজের এমন কোনো address নেই যা ঠিক করা যায়। অন্য VPC-র internet gateway এই subnet-কে সাহায্য করে না। বেশি CPU network-এর পথে প্রভাব ফেলে না।

</details>

## Question 3

**Domain:** Testing and Deployment
**Topic:** Rolling updates

একটি ECS service-এর নতুন version শুরুতেই crash করে। একজন মানুষ deployment থামানো পর্যন্ত ECS এক ঘণ্টা ধরে নতুন task চালু করতে থাকে।

Developer-এর কী চালু করা উচিত?

- A. Rollback-সহ deployment circuit breaker
- B. Repository-তে একটি lifecycle policy
- C. বেশি desired count
- D. Immutable tag

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Circuit breaker বারবার ব্যর্থতা ধরে ফেলে, deployment থামায় ও শেষ সম্পূর্ণ deployment-এ ফেরে। Lifecycle policy পুরোনো image মোছে। বেশি count আরও বেশি ব্যর্থ task চালু করে। Immutable tag ভালো অভ্যাস, কিন্তু ত্রুটিপূর্ণ version থামায় না।

</details>

## Question 4

**Domain:** Testing and Deployment
**Topic:** Image tags

একটি team প্রতিটি build `latest` নামে push করে। একবার scaling-এর পরে কিছু task অন্যগুলোর চেয়ে নতুন code চালায়, যদিও কেউ deploy করেনি।

কোন দুটি পরিবর্তন এটি ঠেকায়? (Select TWO.)

- A. বড় Fargate task size ব্যবহার করা
- B. প্রতিটি build আলাদা tag দিয়ে push করা, যেমন commit ID
- C. প্রতিটি deployment-এর পরে image মুছে ফেলা
- D. Container health check চালু করা
- E. নতুন task definition revision-এ সেই আলাদা tag ব্যবহার করা, আর tag immutable করা

<details>
<summary>Answer</summary>

**Answer:** B, E

**Explanation:** বদলানো যায় না এমন আলাদা tag থাকলে প্রতিটি revision সব সময় একই code বোঝায়। এখানে task-এর size-এ কিছু যায় আসে না। Image না থাকলে নতুন task শুরুই হতে পারে না। Health check বলে task কাজ করছে কি না, কোন version চলছে তা নয়।

</details>

## Question 5

**Domain:** Troubleshooting and Optimization
**Topic:** Health checks

একটি Java application চালু হতে 90 সেকেন্ড লাগে। তার ECS service একটি Application Load Balancer-এর পেছনে, আর প্রায় এক মিনিট পরে প্রতিটি task বদলে দেয়। Log-এ কোনো error নেই।

সবচেয়ে ভালো (BEST) সমাধান কোনটি?

- A. Load balancer সরিয়ে ফেলা
- B. Desired count শূন্য করা, তারপর আবার দুই করা
- C. চালু হওয়ার সময়ের চেয়ে বেশি health check grace period ঠিক করা
- D. Deployment বদলে all at once করা

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Grace period-এ ECS load balancer-এর ব্যর্থ check উপেক্ষা করে, তাই application চালু হওয়া শেষ করতে পারে। Load balancer সরালে user-রা আর service পায় না। আবার চালু করলে একই সমস্যা ফিরে আসে। Deploy করার ধরন health check বদলায় না।

</details>
