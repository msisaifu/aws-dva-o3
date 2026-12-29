# Day 19: Containers, Amazon ECR, Amazon ECS and AWS Fargate

**Domain:** Testing and Deployment (22%)

"It works on my computer" stops being an excuse once the computer is part of the package. A container image holds the code, the runtime and the libraries. ECR stores it, ECS decides where it runs, and Fargate is the place where no server needs your attention.

## Objectives

- [ ] Order a Dockerfile so that builds are fast and images are small
- [ ] Push an image to ECR, with tags that can't change
- [ ] Set up scanning and a lifecycle policy
- [ ] Read a task definition, and tell its two roles apart
- [ ] Explain how a service keeps tasks running and replaces them
- [ ] Find the reason for a stopped task

## Core concepts

### Image and layers

Each instruction in a Dockerfile can add a **layer**. Docker reuses a layer if nothing in it, or before it, has changed. So put what changes rarely first:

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

- A change in `app.py` only rebuilds the last layers. The slow `pip install` stays cached.
- A **multi-stage build** compiles in one image and copies only the result into a small one.
- Never put a secret in an image. It stays in a layer, even if a later instruction deletes the file.
- Don't run as root, and list `.git` and `.env` in `.dockerignore`.

### Amazon ECR

| Feature | Use |
| --- | --- |
| **Login** | `aws ecr get-login-password` gives a password that is valid for **12 hours** |
| **Immutable tags** | A tag such as `1.4.2` can't be overwritten |
| **Digest** | `sha256:…` names exactly one image, whatever its tags do |
| **Basic scanning** | Looks for known weaknesses in operating system packages |
| **Enhanced scanning** | Amazon Inspector also checks language packages, and scans again when new weaknesses are published |
| **Lifecycle policy** | Deletes old images by age or number, to save storage |
| **Repository policy** | Lets another account pull |

Avoid `latest` in production. Nobody can say which code it means, and going back is guesswork.

### Amazon ECS words

| Word | Meaning |
| --- | --- |
| **Cluster** | A logical group for tasks and services |
| **Task definition** | The recipe: images, CPU, memory, ports, variables, roles, logs. Each change creates a new **revision**. |
| **Task** | One running copy of the recipe |
| **Service** | Keeps the **desired count** of tasks running, and connects them to a load balancer |

| Capacity | You look after | Choose it for |
| --- | --- | --- |
| **AWS Fargate** | Only the task | Most services, and uneven traffic |
| **Amazon EC2** | The instances, their updates and their agent | GPUs, special instance types, or steady and dense use |

Fargate always uses the network mode **`awsvpc`**: each task has its own network interface and security group. Behind a load balancer, the target type must then be **`ip`**.

### Two roles

| Role | Used by | For |
| --- | --- | --- |
| **Task execution role** | ECS, **before** your code starts | Pull the image, write logs, fetch secrets for the task |
| **Task role** | **Your code** | Call DynamoDB, S3 and other services |

If the task can't start, look at the execution role. If your code gets `AccessDenied`, look at the task role.

### Health checks

| Check | Who asks | If it fails |
| --- | --- | --- |
| **Container health check** | ECS runs a command **inside** the container | The service replaces the task |
| **Load balancer health check** | The target group sends a request to a path | The target gets no traffic, and the service replaces the task |

Give slow applications time: `startPeriod` for the container check, and the service's **health check grace period** for the load balancer. Without them, ECS stops tasks that were only still starting.

### Rolling updates

```flow
You register a **new revision** and update the service
ECS starts new tasks beside the old ones, up to `maximumPercent`
Are the new tasks healthy?
Yes: old tasks finish their connections and stop | No: with the **circuit breaker**, ECS stops the deployment and can roll back
```

- **`minimumHealthyPercent`** is the least that must keep running. With 100 and a maximum of 200, ECS starts new tasks before it stops old ones.
- Without the circuit breaker, ECS keeps trying to start a faulty version.
- When ECS stops a task, it sends `SIGTERM`, and after **30 seconds** by default `SIGKILL`. Use the time to finish requests.

### Common failures

| Message or symptom | Usual cause |
| --- | --- |
| `CannotPullContainerError` | Wrong image name or tag, no permission in the execution role, or no way to ECR from a private subnet |
| `ResourceInitializationError` | A secret or log group can't be reached: permission or network |
| `exec format error` | The image was built for another processor, such as ARM instead of x86 |
| Exit code 137 | The container was killed, often because it used too much memory |
| `Essential container in task exited` | The application ended. Read its log. |
| Health checks fail, the application runs | Wrong port or path, security group, or the application listens only on `127.0.0.1` |

A task in a **private subnet** reaches ECR through a NAT gateway or through VPC endpoints: `ecr.api`, `ecr.dkr`, and a **gateway endpoint for S3**, because the layers are stored there. With the `awslogs` driver, add one for `logs`.

## Exam traps and keywords

| If you see | Think |
| --- | --- |
| "Containers without managing servers" | Fargate |
| "Image tags must never be overwritten" | Immutable tags |
| "Scan language packages continuously" | Enhanced scanning |
| "Remove old images automatically" | Lifecycle policy |
| "The application can't read the S3 bucket" | Task role |
| "The task can't fetch its secret at start" | Execution role |
| "Stop a bad deployment automatically" | Deployment circuit breaker with rollback |
| "Tasks are replaced while still starting" | Grace period |

- **Trap: access keys in environment variables.** Use the task role.
- **Trap: secrets in `environment`.** Everybody who can read the task definition sees them. Use `secrets` with the secret's ARN.
- **Trap: a new image under the same tag updates running tasks.** It doesn't. Start a new deployment.
- **Trap: `EXPOSE` opens a port.** It is only a note. The port mapping and security group decide.

## Hands-on lab

A Fargate task with 0.25 vCPU costs a few US cents for each hour, and its public IP address about half a cent. Remove everything afterwards. If you can't deploy, do the steps up to the push, then explain the task definition line by line.

- [ ] Save this as `app.py`. It uses only the standard library, so create an empty `requirements.txt`:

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

- [ ] Save the Dockerfile from above, build the image, and test it:

```bash
docker build --platform linux/amd64 -t dva-api:1.0.0 .
docker run --rm -d -p 8080:8080 --name dva-api dva-api:1.0.0
curl -s http://localhost:8080/health
docker stop dva-api
```

- [ ] Create a repository with immutable tags and scanning, then push:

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

- [ ] Change the code, build with the same tag, and push again. ECR refuses it. Use `1.0.1`.
- [ ] Add a lifecycle policy that keeps the last five images:

```bash
aws ecr put-lifecycle-policy --repository-name dva-api --lifecycle-policy-text '{
  "rules": [{
    "rulePriority": 1,
    "selection": {"tagStatus": "any", "countType": "imageCountMoreThan", "countNumber": 5},
    "action": {"type": "expire"}
  }]
}'
```

- [ ] Read this task definition. For each line, say who uses it and what breaks without it:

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

- [ ] To deploy it, follow Levels 4 to 9 of the containers lab. They create the roles, network, service and rollback step by step.
- [ ] Clean up: delete the service, cluster, log group and roles, then the repository with `aws ecr delete-repository --repository-name dva-api --force`.

## Flashcards

- Why copy `requirements.txt` before the code? :: The installed dependencies stay cached when only the code changes.
- How long is an ECR login valid? :: 12 hours.
- What do immutable tags prevent? :: Overwriting an existing tag with another image.
- What does enhanced scanning use? :: Amazon Inspector.
- What does a lifecycle policy in ECR do? :: It deletes old images by age or number.
- Which role pulls the image? :: The task execution role.
- Which role does your code use? :: The task role.
- What does a service do? :: It keeps the desired number of tasks running.
- Which network mode does Fargate use? :: `awsvpc`, with target type `ip` behind a load balancer.
- What does the deployment circuit breaker do? :: It stops a failing deployment and can roll it back.
- What does exit code 137 often mean? :: The container was killed, often for lack of memory.
- Which endpoints does a private task need for ECR? :: `ecr.api`, `ecr.dkr` and a gateway endpoint for S3.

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

An application in an Amazon ECS task on AWS Fargate starts correctly, and its logs appear in CloudWatch. When it reads an object from Amazon S3, it gets `AccessDenied`.

What should the developer do?

- A. Add the S3 permission to the task execution role
- B. Add the S3 permission to the task role
- C. Put an access key in the task definition's environment
- D. Open port 443 in the task's security group for incoming traffic

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The application's own calls use the task role. The execution role is used by ECS to start the task, which already works. Access keys in a task definition are readable and don't rotate. The refusal comes from IAM, so the request already reached S3.

</details>

## Question 2

**Domain:** Troubleshooting and Optimization
**Topic:** Image pull

Fargate tasks in a private subnet without a NAT gateway fail with `CannotPullContainerError`. The VPC has interface endpoints for `ecr.api` and `ecr.dkr`, and the execution role is correct.

What is missing?

- A. A public IP address for the repository
- B. An internet gateway in another VPC
- C. A larger CPU value in the task definition
- D. A gateway endpoint for Amazon S3 in the subnet's route table

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** ECR stores the image layers in S3, so the task needs a way there too. A repository has no address of its own to configure. An internet gateway in another VPC doesn't help this subnet. More CPU doesn't affect the network path.

</details>

## Question 3

**Domain:** Testing and Deployment
**Topic:** Rolling updates

A new version of an ECS service crashes at the start. ECS keeps starting new tasks for an hour, until a person stops the deployment.

What should the developer turn on?

- A. The deployment circuit breaker with rollback
- B. A lifecycle policy on the repository
- C. A higher desired count
- D. Immutable tags

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The circuit breaker notices repeated failures, stops the deployment and returns to the last completed one. A lifecycle policy deletes old images. A higher count starts even more failing tasks. Immutable tags are good practice, but don't stop a faulty version.

</details>

## Question 4

**Domain:** Testing and Deployment
**Topic:** Image tags

A team pushes every build as `latest`. After a scaling event, some tasks run newer code than others, although nobody has deployed.

Which TWO changes prevent this? (Select TWO.)

- A. Use a larger Fargate task size
- B. Push each build with a unique tag, such as the commit ID
- C. Delete the image after each deployment
- D. Turn on container health checks
- E. Refer to that unique tag in a new task definition revision, and make tags immutable

<details>
<summary>Answer</summary>

**Answer:** B, E

**Explanation:** With unique tags that can't change, each revision always means the same code. The size of a task doesn't matter here. Without the image, new tasks can't start at all. A health check says whether a task works, not which version it runs.

</details>

## Question 5

**Domain:** Troubleshooting and Optimization
**Topic:** Health checks

A Java application needs 90 seconds to start. Its ECS service stands behind an Application Load Balancer, and it replaces every task after about a minute. The log shows no errors.

What is the BEST solution?

- A. Remove the load balancer
- B. Set the desired count to zero, and then back to two
- C. Set a health check grace period that is longer than the start time
- D. Change the deployment to all at once

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** During the grace period, ECS ignores failed load balancer checks, so the application can finish starting. Removing the load balancer takes the service offline for its users. A restart repeats the same problem. The way of deploying doesn't change the health check.

</details>
