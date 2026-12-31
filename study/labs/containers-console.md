# Containers lab in the AWS console

**Domains:** Testing and Deployment, Development with AWS Services, Security, Troubleshooting and Optimization

This is the console version of the containers lab. You put a small web app in a container, store it in Amazon ECR, and prepare everything that Amazon ECS needs to run it: two roles, a secret, a task definition and a service. You need nothing but a browser, and the important screens are shown in real screenshots. **Every level starts with the theory, then you do it.** All the code is in **Python and Node.js**.

```flow
**Levels 1 to 3:** build an image, look inside it, and store it
**Level 4:** a recipe and a service in Amazon ECS
**Levels 5 to 6:** two roles and a secret, tested for free
**Levels 7 to 8:** release, roll back, scale, and choose
**Level 9:** all of it in one template
```

The levels have the same numbers and topics as in the [CLI version](containers.html). Doing both is good practice, but clean up one before you start the other, because they use the same names. Every level ends with a checklist, which is a good place to stop.

## Objectives

- [ ] Write a Dockerfile with more than one stage, and run the image
- [ ] Push an image to Amazon ECR, with tags that can't change
- [ ] Explain task definition, task, service and cluster
- [ ] Tell the task role and the task execution role apart
- [ ] Give a container a secret without writing it into the image
- [ ] Say what a rolling update and the circuit breaker do
- [ ] Find out why a task stopped

## Level 0: Get ready

### What you need

- An AWS account that you use for learning, never one that runs real systems
- An IAM identity that can manage ECS, ECR, DynamoDB, Parameter Store, security groups, IAM roles, logs and CloudFormation, and use CloudShell. Don't use the root user.
- A default VPC in Singapore. New accounts have one.
- A web browser. Nothing has to be installed. CloudShell, a terminal in the console, already has Docker.

> **Choose your language** with the tabs on any code block: Python or Node.js. Stay with it until the end.

> **Cost:** close to nothing. ECS itself is free, and so is a service with **0 tasks**. You pay for running tasks, and this lab starts none: your container runs in CloudShell instead. Storing the images for a day costs less than one US cent. One step, marked **optional**, starts a real Fargate task for about US$0.02 an hour.

### Step 0.1: Choose your Region

1. Sign in to the AWS console, open the Region menu at the top right, and choose **Asia Pacific (Singapore)**, `ap-southeast-1`.

The screenshots were taken in December 2026. AWS changes the console often, so a button may have moved. In the pictures and the text, `111122223333` stands for your account number. **Replace it with your own.**

### Step 0.2: Open CloudShell

1. Choose the CloudShell icon at the top of the page, and wait for the prompt.
2. Paste this block. When CloudShell asks about pasting several lines, choose **Paste**:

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

Check Docker and the kind of processor:

```bash
docker --version
uname -m
```

The last line says `x86_64`. That matters, because an image is built for **one kind of processor**. You choose the same kind in ECS later.

> **After a break,** CloudShell starts again: your files are still there, but the images are gone. Run `cd ~/dva-cont-lab` and `source lab.env`, and build the image again.

- [ ] Docker answers

## Level 1: Your first image

**Goal:** run the app in a container.

### Theory: image, container and Dockerfile

- An **image** is a package with your app, its language and its libraries. It never changes.
- A **container** is a running copy of an image. You can start a hundred from the same image.
- A **Dockerfile** is the recipe for the image. Each line makes a **layer**, and Docker keeps the layers that didn't change.

A Dockerfile with two `FROM` lines has two **stages**. The first installs or compiles, and the second takes only the result. Installers and compilers stay out of the final image, so it's smaller and has fewer weak points.

### Step 1.1: Write the app

It answers three requests: `GET /` with a greeting, `GET /health` for checks, and `POST /visits`, which counts visits in DynamoDB.

::: python
Paste this whole block into CloudShell:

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
Paste this whole block into CloudShell:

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

- **Dependencies before code:** Docker reuses the slow install layer as long as the list of dependencies is the same.
- **`USER`:** the app doesn't run as root.
- **`.dockerignore`** keeps your settings and local files out of the image.

### Step 1.2: Build and run it

Build the image:

```bash
docker build --provenance=false --build-arg VERSION=1 -t dva-lab-web:1 .
```

Start a container from it:

```bash
docker run -d --name dva-lab-web -p 8080:8080 -e AWS_REGION dva-lab-web:1
```

Give it a moment, then call the app:

```bash
sleep 5
curl -s http://localhost:8080/; echo
```

Call the health check:

```bash
curl -s http://localhost:8080/health; echo
```

The build takes one or two minutes. You see the greeting, version `1`, and `"key": "missing"`, because there is no secret yet. `-p 8080:8080` connects port 8080 of CloudShell to port 8080 of the container.

- [ ] You see the greeting and version 1
- [ ] You can explain why the Dockerfile has two `FROM` lines

## Level 2: Look inside

**Goal:** check three things that go wrong in real images.

### Theory: what others can see, and how a container stops

Everybody who can pull an image can read all its layers, and also every `ENV` and `ARG`. A password in a layer stays there, even if a later line deletes it. That's why secrets never belong in an image.

When Docker or ECS stops a container, it first sends the signal `SIGTERM`: "please finish". After a waiting time, it ends the container by force. Docker waits 10 seconds, and ECS 30 seconds by default. A good app uses that time to finish its open requests.

### Step 2.1: Three checks

Ask which user runs in the container:

```bash
docker run --rm --entrypoint id dva-lab-web:1
```

List the commands that made the image:

```bash
docker history --no-trunc --format '{{.CreatedBy}}' dva-lab-web:1 | cut -c1-90 | head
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
2. **What can others read?** `docker history` shows every step.
3. **Does it stop politely?** The log ends with `stopping`.

- [ ] The app doesn't run as root
- [ ] The log says `stopping`

> **Exam link:** write `CMD ["python", "app.py"]` with brackets, not `CMD python app.py`. Without brackets, a shell starts your app and may not pass on `SIGTERM`.

## Level 3: Store it in Amazon ECR

**Goal:** push the image to a private repository.

### Theory: repositories, tags and scans

Amazon **ECR** stores images. A **repository** holds the versions of one image, and a **tag** such as `1` is a name for one of them. If tags are **mutable**, somebody can push another image with the same tag, and "version 1" silently becomes something else. **Immutable** tags prevent that.

ECR can also **scan** images for known weaknesses. Basic scanning checks operating system packages. Enhanced scanning uses Amazon Inspector, and also checks the packages of your language.

### Step 3.1: Create the repository

1. Open **Elastic Container Registry**, choose **Repositories** under **Private registry**, then **Create repository**.
2. **Repository name:** `dva-lab-web`.
3. **Image tag mutability:** **Immutable**.
4. Leave the encryption as it is, and choose **Create**.

The scan setting in this form is marked as deprecated. Today you set scans for the whole registry, under **Features & Settings**. Leave them as they are.

### Step 3.2: Push the image

Open the repository, and choose **View push commands**. The console shows four commands with your own addresses: sign in, build, tag, push. These are the same, with our version number:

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

The username is always `AWS`, and the password works for 12 hours. Then choose the refresh button in the console:

![The repository with its images. This one holds the Python and the Node.js version, so there are two tags. Yours has only the tag 1.](images/containers/images.webp)

The image takes less space here than in `docker images`, because ECR stores it compressed.

### Step 3.3: Try to change a tag

Build another image with the same tag:

```bash
docker build -q --provenance=false --build-arg VERSION=other -t "$REGISTRY/dva-lab-web:1" .
```

Try to push it:

```bash
docker push "$REGISTRY/dva-lab-web:1"
```

The push is refused:

```text
tag invalid: The image tag '1' already exists in the 'dva-lab-web' repository
and cannot be overwritten because the tag is immutable.
```

What you tested as version 1 is what runs as version 1. A tag such as `latest` can't promise that.

### Step 3.4: Delete old images automatically

1. In the repository, open the **Lifecycle policy** tab, and choose **Create rule**.
2. **Rule description:** `Keep the newest 5 images`.
3. **Image tag status:** **Any**. **Match criteria:** **Image count**. **Image count before action:** `5`.
4. Leave **Rule action** at **Expire**, choose **Save**, check the JSON, and choose **Confirm**.

![The lifecycle rule: any tag, more than five images.](images/containers/lifecycle.webp)

The rule runs within 24 hours. In a real repository, choose **Preview rules** first. It shows which images would be deleted.

- [ ] The image is in ECR, and its tag can't be overwritten
- [ ] The lifecycle rule is in the list

> **Exam link:** `denied: Your authorization token has expired` means: run `get-login-password` again.

## Level 4: A recipe and a service in Amazon ECS

**Goal:** describe how AWS should run your container.

### Theory: four words, and who owns the server

| Term | Meaning |
| --- | --- |
| Task definition | The recipe: image, CPU, memory, ports, roles and settings. Each change makes a new **revision**. |
| Task | One running copy of the recipe |
| Service | Keeps the number of tasks that you ask for running |
| Cluster | A group of services and tasks |

With **AWS Fargate**, AWS owns the servers and you pay for the CPU and memory of each task. With the **EC2** launch type, the servers are instances in your account, and you look after them.

Fargate always uses the network mode **`awsvpc`**: each task has its own network interface and its own security group.

### Step 4.1: Two roles

ECS works with **two** roles. The **execution role** is for ECS: it pulls the image, writes logs and fetches secrets. The **task role** is for **your code**.

1. In **IAM**, choose **Roles**, **Create role**, then **Custom trust policy**.
2. Replace the text with this, with your own account number:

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

3. Choose **Next**. For the first role, choose no permission. Name it `dva-lab-web-task-role`, and create it.
4. Repeat this for the second role. This time, tick the policy `AmazonECSTaskExecutionRolePolicy`, and name the role `dva-lab-web-execution-role`.

ECS needs only the `Service` line. The `AWS` line lets identities of **your own account** borrow the role, if they have the permission to do so. You use that in Level 5 to test the roles for free. Leave it out in a real project.

### Step 4.2: A table, a log group and a secret

Create the table:

```bash
aws dynamodb create-table --table-name dva-lab-visits \
  --attribute-definitions AttributeName=page,AttributeType=S \
  --key-schema AttributeName=page,KeyType=HASH \
  --billing-mode PAY_PER_REQUEST --query TableDescription.TableName
```

Create a log group:

```bash
aws logs create-log-group --log-group-name /ecs/dva-lab-web
```

Keep its logs for one day:

```bash
aws logs put-retention-policy --log-group-name /ecs/dva-lab-web --retention-in-days 1
```

Store a random key, encrypted:

```bash
aws ssm put-parameter --name /dva-lab/web-key --type SecureString \
  --value "$(openssl rand -hex 16)" --query Version
```

### Step 4.3: Create the task definition

1. Open **Elastic Container Service**, choose **Task definitions**, then **Create new task definition**.
2. **Task definition family:** `dva-lab-web`. Leave **AWS Fargate** ticked, and the operating system at **Linux/X86_64**.
3. **CPU:** `.25 vCPU`. **Memory:** `.5 GB`. The form starts with at least four times as much, and Fargate charges by size.
4. Choose your two roles. Look twice, because their names are similar.

![The task definition: the smallest size, and both roles.](images/containers/roles.webp)

5. Under **Container – 1**, the name is `web`. The image is the address from ECR: `111122223333.dkr.ecr.ap-southeast-1.amazonaws.com/dva-lab-web:1`. **Browse ECR images** finds it for you.
6. **Container port:** `8080`.
7. Under **Environment variables**, add these four:

| Key | Value type | Value |
| --- | --- | --- |
| `AWS_REGION` | Value | `ap-southeast-1` |
| `GREETING` | Value | `Hello from Fargate` |
| `TABLE_NAME` | Value | `dva-lab-visits` |
| `API_KEY` | **ValueFrom** | `arn:aws:ssm:ap-southeast-1:111122223333:parameter/dva-lab/web-key` |

![The secret is a reference: ValueFrom with the parameter's ARN.](images/containers/secret.webp)

8. Under **Logging**, leave **Use log collection** on. The log group is already `/ecs/dva-lab-web`. **Remove** the row `awslogs-create-group`, because the group exists, and the execution role isn't allowed to create one.
9. Choose **Create**.

![Revision 1. It costs nothing, because it's only a recipe.](images/containers/task-definition.webp)

### Step 4.4: A cluster and a service

First, make a security group. In **VPC**, choose **Security groups**, then **Create security group**: name `dva-lab-web`, description `DVA lab`, your default VPC, and one inbound rule: **Custom TCP**, port `8080`, source **My IP**.

1. In **ECS**, choose **Clusters**, then **Create cluster**. Name it `dva-lab`, leave **Fargate only**, and create it. An empty cluster is free.
2. Open the cluster. On the **Services** tab, choose **Create**.
3. **Task definition family:** `dva-lab-web`. **Service name:** `web`.
4. **Desired tasks:** `0`. **Don't overlook this one.** With `1`, a task starts and costs money until you stop it.
5. Open **Networking**: your default VPC, its subnets, the security group `dva-lab-web` instead of the default one, and **Public IP** turned on.
6. Leave the rest, and choose **Create**.

After a moment, the service is **Active** with 0 running tasks. It has everything it needs to start one.

The public address isn't for your visitors only. A task needs a way to ECR to pull its image. Our subnets have no NAT gateway, so the task uses its own public address. In production, tasks stay in private subnets behind a load balancer.

### Step 4.5: Run it for real (optional, about US$0.02 an hour)

This step wasn't run for this page, because it's the only one that is charged by the hour. You don't need it for the next levels.

1. Do Level 6 first, so that the execution role may read the secret. Otherwise the task can't start.
2. Open the service, choose **Update service**, set **Desired tasks** to `1`, and choose **Update**.
3. After a minute or two, open the task on the **Tasks** tab. Copy its **Public IP**, and open `http://THE-ADDRESS:8080/` in your browser.
4. On the **Logs** tab, you find your own request.
5. **Set Desired tasks back to `0`**, and wait until the list of tasks is empty.

- [ ] You can explain the four terms in the table
- [ ] The service shows 0 running tasks

## Level 5: Permissions for your code

**Goal:** see the difference between the two roles.

### Theory: where a container gets its permissions

Your image contains no access keys, and it never should. In ECS, the SDK asks an address inside the task for temporary credentials, and gets those of the **task role**. It renews them by itself. The code doesn't change.

| What happens | Role to check |
| --- | --- |
| The task never starts: it can't pull the image or fetch a secret | Execution role |
| The app runs, but its AWS calls get `AccessDenied` | Task role |

In this level, your container runs in CloudShell with borrowed credentials of the task role. For the code, that's the same as running in ECS.

### Step 5.1: Without a role

Start the app with the name of the table:

```bash
docker run -d --name visits -p 8080:8080 -e AWS_REGION -e TABLE_NAME=dva-lab-visits \
  dva-lab-web:1
```

Give it a moment, then try to count a visit:

```bash
sleep 5
curl -s -X POST http://localhost:8080/visits; echo
```

Read the log:

```bash
docker logs visits
```

Remove the container:

```bash
docker rm -f visits
```

The answer is `can't count visits`, and the log says that there are no credentials. That's good news: nobody can steal keys from this image.

### Step 5.2: With the task role

This script borrows a role for one command. Paste it:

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

Try to count a visit with the task role:

```bash
chmod +x as-role.sh visit.sh
./as-role.sh task ./visit.sh
```

Again `can't count visits`, but the reason is another one now. The log names the role: `assumed-role/dva-lab-web-task-role/… is not authorized to perform: dynamodb:UpdateItem`. The app has an identity, but no permission.

### Step 5.3: Allow exactly one action

1. In **IAM**, open the role `dva-lab-web-task-role`.
2. Choose **Add permissions**, **Create inline policy**, then **JSON**. Paste this with your account number:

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

3. Name it `count-visits`, and create it. Wait about 20 seconds, then try again twice:

```bash
./as-role.sh task ./visit.sh
```

And once more:

```bash
./as-role.sh task ./visit.sh
```

Now the visits are counted: `1`, then `2`. You changed neither the image nor the code.

- [ ] You saw both errors: no credentials, and no permission
- [ ] You can say which role your code uses

> **Exam link:** "the application in the container gets `AccessDenied` from DynamoDB" means: extend the **task role**, not the execution role, and never put keys into the image.

## Level 6: Give it a secret

**Goal:** pass a secret to the app, and know why a task doesn't start.

### Theory: Value or ValueFrom

With **Value**, the text itself is in the task definition, and everybody who may look at task definitions can read it. With **ValueFrom**, there is only the address of a secret in Parameter Store or Secrets Manager. ECS fetches the value **before** the app starts, and passes it on as an environment variable. So this is the job of the **execution role**.

If that fails, the task stops with **`ResourceInitializationError`**. You find the reason in the console: cluster, **Tasks** tab, filter for stopped tasks, open the task, and read **Stopped reason**. ECS keeps stopped tasks for only about an hour.

### Step 6.1: Fetch the secret as the execution role

You do the same as ECS before the start. The command shows only the name, never the value:

```bash
./as-role.sh execution aws ssm get-parameters --names /dva-lab/web-key \
  --with-decryption --query "Parameters[].Name"
```

`AccessDeniedException`: the execution role isn't allowed to call `ssm:GetParameters`. With exactly this mistake, a task would never start.

### Step 6.2: Correct it

1. Open the role `dva-lab-web-execution-role`, and add this inline policy with the name `read-key`:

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

2. Wait about 20 seconds, and run the command from Step 6.1 again. It shows the name of the parameter.

If you encrypt the parameter with your own KMS key, the role also needs `kms:Decrypt`.

### Step 6.3: Look for the secret

1. Open the task definition, and choose the **JSON** tab.
2. Find `secrets`. There is only the ARN, and no value.

- [ ] You know where to read why a task stopped
- [ ] The secret isn't in the image or the task definition

> **Exam link:** a secret is read **when the task starts**. After it changes, start new tasks: **Update service** with **Force new deployment**.

## Level 7: Release, and roll back

**Goal:** bring out version 2, and know what happens with a broken version.

### Theory: four ways to release

| Strategy | What it does | Choose it for |
| --- | --- | --- |
| Rolling | Replaces tasks step by step | The simple default |
| Blue/green | Starts the new version beside the old one, then moves all traffic | Tests before the switch, and a fast way back |
| Canary | Sends a small part of the traffic first, then the rest | Little risk with real users |
| Linear | Moves the traffic in equal steps | A slow, steady change |

Two numbers control a rolling update. **Min running tasks** of 100% means: never fewer than you asked for. **Max running tasks** of 200% means: up to twice as many for a moment. So ECS starts the new task first, and then stops the old one.

The **deployment circuit breaker** counts tasks that fail to start. After too many, it stops the deployment. With **Rollback on failures**, it also goes back to the last version that worked.

### Step 7.1: A second version

Build version 2:

```bash
docker build -q --provenance=false --build-arg VERSION=2 -t "$REGISTRY/dva-lab-web:2" .
```

Push it:

```bash
docker push -q "$REGISTRY/dva-lab-web:2"
```

1. Open the task definition `dva-lab-web`, and choose **Create new revision**.
2. In the image address, change the `1` at the end to `2`. Choose **Create**. You can't change a revision, so this is **revision 2**.

### Step 7.2: Release it

1. Open the service `web`, and choose **Update service**.
2. Choose revision `2`. Leave **Desired tasks** at `0`.
3. Open **Deployment options** and **Deployment failure detection**, and find the settings from the theory:

![The default: 100% and 200%, and a circuit breaker with rollback.](images/containers/breaker.webp)

4. Choose **Update**, and look at the **Deployments** tab. The deployment to revision 2 is completed after a short time.

![The service now uses revision 2. It wants 0 tasks, so nothing runs.](images/containers/service.webp)

With 0 tasks there is nothing to replace, so this shows only the way, not the tasks that change places.

### Step 7.3: What a broken release looks like

Read this one. In the [CLI version](containers.html), you can watch it with a running task.

Imagine revision 3 with the tag `3`, which was never pushed. The new tasks stop with **`CannotPullContainerError`**. The old task keeps answering the whole time, because ECS doesn't stop it before a new one is healthy. After three failed tasks, the circuit breaker gives up, and the service goes back to revision 2.

- [ ] The service uses revision 2
- [ ] You can say why users don't notice a broken release

> **Exam link:** with 4 tasks, a minimum of 50% and a maximum of 200%, ECS keeps at least 2 and runs at most 8 during an update.

## Level 8: Scale, heal, and choose

**Goal:** know how a service grows, and when to use something else.

### Theory: wanted and running

A service compares the number of tasks you **want** with the number that **runs**, all the time. If a task ends, a new one starts. If you want three, two more start.

**Service auto scaling** changes the wanted number for you. With **target tracking**, you name a value, for example 50% CPU on average. ECS adds tasks above it, and removes them when the use is well below.

### Step 8.1: Find the settings

1. Open the service, choose **Update service**, and open **Service auto scaling**.
2. Turn it on, and look at the fields: a minimum, a maximum, and a policy with a metric and a target value.
3. Choose **Cancel**. **Don't save it.** With a minimum of 1, auto scaling would start a task.

### Step 8.2: Choose the right place for your code

| You have | Choose |
| --- | --- |
| Short work after an event, up to 30 minutes | AWS Lambda. It also runs container images of up to 10 GB. |
| A web service or a long job in a container, without servers | ECS on Fargate |
| Containers that need a special instance type, or full control of the host | ECS on EC2 |
| A team that already uses Kubernetes | Amazon EKS |
| A container that should become a public website with few decisions | ECS Express Mode, which creates the service and its load balancer |

AWS App Runner, which older courses mention, is **closed to new customers**.

- [ ] You can explain target tracking in one sentence
- [ ] You can say when Lambda is the better choice

## Level 9: Rebuild it with CloudFormation

**Goal:** describe roles, network, table, task and service in one file.

### Theory: the parts belong together

You have made about ten things by hand, and each one needs the name of another. In a template, `!Ref` and `!GetAtt` make these connections, and CloudFormation finds the right order. For a new version, you change only the parameter `Image`.

The parameter `Tasks` has the default `0`, so this stack doesn't start a task either.

### Step 9.1: Create the stack

Paste this block:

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

Find your default VPC and its subnets:

```bash
VPC_ID=$(aws ec2 describe-vpcs --filters Name=is-default,Values=true \
  --query "Vpcs[0].VpcId" --output text)
SUBNETS=$(aws ec2 describe-subnets --filters "Name=vpc-id,Values=$VPC_ID" \
  --query "Subnets[].SubnetId" --output text | tr '\t' ',')
```

Deploy the stack:

```bash
aws cloudformation deploy --stack-name dva-lab-containers \
  --template-file template.yaml --capabilities CAPABILITY_IAM \
  --parameter-overrides "Image=$REGISTRY/dva-lab-web:2" Cpu=X86_64 \
  "Vpc=$VPC_ID" "Subnets=$SUBNETS" AllowedAddress=192.0.2.1/32
```

`192.0.2.1` is an address for examples, so nobody can reach the app. To open it for yourself, use your own address with `/32`.

### Step 9.2: Look at it

1. In **CloudFormation**, open the stack `dva-lab-containers`, and choose the **Resources** tab. There are eight resources.
2. Follow the link of the service. It has its own cluster, and 0 running tasks.

- [ ] The stack is created
- [ ] You know which parameter to change for a new version

## When something goes wrong

| What you see | Likely cause | What to do |
| --- | --- | --- |
| `No such image: dva-lab-web:1` | CloudShell started again | Build the image again |
| `no space left on device` | Old images fill CloudShell | `docker system prune` deletes what no container uses |
| `no basic auth credentials` or `authorization token has expired` | You aren't signed in to ECR | Run `get-login-password` again |
| `tag … already exists … cannot be overwritten` | Tags are immutable | Use a new tag |
| `AccessDenied` for `sts:AssumeRole` in `as-role.sh` | The trust policy has another account number, or you may not assume roles | Check the `AWS` line of the trust policy |
| `exec format error` in the log | The image is for another processor | Choose the same architecture in the task definition |
| `CannotPullContainerError` | A wrong tag, no way to reach ECR, or the execution role | Check the image, the public address or NAT, then the role |
| `ResourceInitializationError` | ECS can't fetch a secret, or reach the service | Check the execution role, then the network |
| `OutOfMemoryError`, or exit code 137 | The container used more memory than allowed | Raise the memory, or fix the leak |
| `Unable to assume the service linked role` | ECS is new in this account | Wait a minute, and try again |

## Clean up

Do this on the same day. If you did the optional Step 4.5, the service comes first, because a running task costs money.

1. **CloudFormation:** delete the stack `dva-lab-containers`, and wait until it's gone.
2. **ECS:** open the cluster `dva-lab`, select the service `web`, and choose **Delete service** with **Force delete**. Then delete the cluster.
3. **ECS, Task definitions:** open `dva-lab-web`, select all revisions, and choose **Actions**, **Deregister**. Do the same with `dva-lab-stack`.
4. **ECR:** delete the repository `dva-lab-web` with its images.
5. **IAM:** delete the roles `dva-lab-web-task-role` and `dva-lab-web-execution-role`.
6. **VPC:** delete the security group `dva-lab-web`.
7. The rest is quick in CloudShell:

```bash
aws logs delete-log-group --log-group-name /ecs/dva-lab-web
aws dynamodb delete-table --table-name dva-lab-visits --query TableDescription.TableName
aws ssm delete-parameter --name /dva-lab/web-key
docker system prune --all --force
rm -r ~/dva-cont-lab
```

8. Check that nothing is left. All five lists should be empty, unless you still have resources from another lab:

```bash
aws ecs list-clusters --query "clusterArns[?contains(@, 'dva-lab')]"
aws ecr describe-repositories \
  --query "repositories[?starts_with(repositoryName, 'dva-lab')].repositoryName"
aws dynamodb list-tables --query "TableNames[?starts_with(@, 'dva-lab')]"
aws iam list-roles --query "Roles[?starts_with(RoleName, 'dva-lab')].RoleName"
aws cloudformation describe-stacks \
  --query "Stacks[?contains(StackName, 'dva-lab')].StackName"
```

With your first cluster, AWS also created the role `AWSServiceRoleForECS`, so that ECS can work in your account. It costs nothing, and you can leave it.

- [ ] No lab clusters, repositories, tables, roles or stacks are left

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
