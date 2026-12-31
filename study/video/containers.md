# Containers: Docker, ECR and ECS

**Sources:** labs/containers.md, gemini/day-10-11.md, manus/day-19.md

## From your laptop to AWS

1. How do I **build** a good image?
2. Where do I **store** it?
3. How do I **run** it, with the right permissions?

### Narration

It works on my machine. Every developer has said it, and containers are the answer. A container packages your code with everything it needs, so it runs the same way everywhere.
In this video, we'll follow one application from your laptop to AWS.
+ First, we'll build a small, safe image with Docker.
+ Then, we'll store it in Amazon ECR.
+ And then we'll run it on Amazon ECS, and give it the right permissions. That last part is where most of the exam questions are.

## The five words you need

```flow
**Dockerfile:** the recipe
**Image:** the packaged application
**Task definition:** which image to run, and how
**Task:** a running copy
**Service:** keeps the right number of tasks running
```

### Narration

Let's get the vocabulary straight, because the words build on each other.
+ A Dockerfile is the recipe.
+ Docker follows the recipe to make an image, and you store that image in ECR.
+ In ECS, a task definition says which image to run, with how much memory, and which roles.
+ A task is one running copy of that definition.
+ And a service keeps the number of tasks that you asked for. If one fails, the service replaces it.
You can't edit a task definition. You register a new revision, and update the service to use it.

## A better Dockerfile

```dockerfile
FROM python:3.13-slim AS build
COPY requirements.txt .
RUN pip install --target=/packages -r requirements.txt

FROM python:3.13-slim
COPY --from=build /packages /packages
COPY app.py .
ENV PYTHONPATH=/packages
RUN useradd appuser
USER appuser
CMD ["python", "app.py"]
```

### Narration

Here's a Dockerfile that follows good practice.
+ Notice that it has two stages. The first installs the packages. The second starts fresh, and copies in only what the application needs. The build tools stay behind, so the final image is smaller, and there's less to attack.
The list of packages is copied before the code. When only your code changes, Docker can reuse the packages that it already installed.
And the application doesn't run as the root user. If someone breaks in, they can do less damage.
One more rule. Never put a secret in an image. Deleting it in a later step doesn't remove it from the earlier layers.

## Question 1

**Domain:** Testing and Deployment
**Topic:** Multi-stage builds

A container image is very large because it contains the tools that were used to compile the application. The tools aren't needed when the application runs.

What should the developer do?

- A. Use a multi-stage build that copies only the compiled application
- B. Delete the tools in the last instruction of the Dockerfile
- C. Give the ECS task more memory and CPU
- D. Push the image to a public repository

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** A multi-stage build leaves the tools in an earlier stage, so they never reach the final image. Deleting them in a later instruction hides the files, but the earlier layer still contains them. Task size and the type of repository don't change the size of the image.

</details>

## Pushing to ECR

```flow
**Create** the repository
**Log in** with a token that lasts 12 hours
**Build** and **tag** the image with the registry's address
**Push** it
```

### Narration

Next, we store the image in Amazon ECR. The order of these steps is worth learning.
+ The repository normally has to exist before you push.
+ Then log in. You ask ECR for a password, and pass it to Docker. The user name is always AWS, and the token lasts for twelve hours. So if a push that worked yesterday is refused today, log in again.
+ Build the image, and tag it with the full address of your registry. The tag tells Docker where to send it.
+ Then push.

## Looking after your images

| You want to | Use |
| --- | --- |
| Remove old images automatically | **Lifecycle policy** |
| Stop a tag being overwritten | **Immutable tags** |
| Find weaknesses in the operating system | **Basic scanning** |
| Check language packages, continuously | **Enhanced scanning** |

### Narration

ECR can also look after your images, and each feature matches a phrase in the exam.
+ To remove old images automatically, add a lifecycle policy. No code needed.
+ To stop someone overwriting a tag, turn on immutable tags. Then version one is always version one.
+ Basic scanning checks the operating system packages for known problems.
+ Enhanced scanning uses Amazon Inspector. It checks your programming language packages too, and it can keep checking as new problems are discovered.

## Fargate or EC2?

- **Fargate:** no servers to manage. You pay for what each task requests
- **EC2:** you run the servers. Choose it for **special hardware or control**
- Fargate gives every task its **own network interface**

### Narration

Where do the containers actually run? You have two main choices.
+ With Fargate, AWS runs the servers. You say how much processor and memory each task needs, and that's what you pay for. If the question asks for the least operational overhead, choose Fargate.
+ With EC2, you manage the servers yourself. Choose it when you need a special type of machine, or full control of the host.
+ On Fargate, each task has its own network interface. So in a private subnet, it needs a route to ECR, through a NAT gateway or VPC endpoints. Without one, it can't download the image.

## Task role or execution role?

| | Task role | Execution role |
| --- | --- | --- |
| Who uses it? | **Your code** | **ECS itself** |
| For example | Read a table | Pull the image, send logs |
| If it's wrong | `AccessDenied` in your app | The task doesn't start |

### Narration

Now for the most important slide in this video. An ECS task can have two roles, and the exam loves to swap them.
+ The task role is used by your code. The execution role is used by ECS itself, to get your task running.
+ So if your code reads from DynamoDB, that permission belongs in the task role. Pulling the image from ECR, and sending logs to CloudWatch, belong in the execution role.
+ The symptoms are different too. If the application starts, and then gets access denied, fix the task role. If the task never starts, because it can't pull the image, look at the execution role, or the network.

## Question 2

**Domain:** Troubleshooting and Optimization
**Topic:** ECS roles

A task on AWS Fargate starts normally and sends logs to Amazon CloudWatch. When the application uploads a file to Amazon S3, the logs show `AccessDenied`.

What should the developer do?

- A. Add S3 permissions to the task execution role
- B. Attach a NAT gateway to the task's subnet
- C. Add S3 permissions to the task role
- D. Turn on enhanced scanning for the image

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Application code uses the task role, so the S3 permission belongs there. The execution role is already working, because the image was pulled and logs are arriving. A missing network route would usually cause a timeout and not an access error. Scanning looks for vulnerabilities.

</details>

## Passwords and rotation

- Use the **`secrets`** field, not plain environment variables
- ECS reads a secret **when the container starts**
- After rotation, **force a new deployment**

### Narration

Your application probably needs a password or two.
+ Refer to them in the secrets section of the task definition. ECS fetches them from Secrets Manager. A plain environment variable would show the value to anyone who can read the definition.
+ But the secret is read only once, when the container starts.
+ So after a password is rotated, the tasks that are running still have the old one. Force a new deployment, and ECS starts fresh tasks with the new value.

## Releasing a new version

| Strategy | What happens |
| --- | --- |
| **Rolling** | Replaces tasks a few at a time |
| **Blue/green** | Runs both versions, then moves the traffic |
| **Canary** | A small share of traffic first, then the rest |
| **Linear** | Moves traffic in equal steps |

### Narration

Finally, how do you release a new version without upsetting your users?
+ A rolling update is the simplest. ECS replaces the tasks a few at a time.
+ Blue green runs the new version beside the old one. You test it, move the traffic across, and can go back quickly.
+ A canary sends a small share of real traffic first. If all is well, the rest follows.
+ And linear moves the traffic in equal steps.
For a rolling update, the minimum healthy percent sets how many tasks must stay up. The deployment circuit breaker can spot a release that's failing, and roll it back for you.

## Question 3

**Domain:** Testing and Deployment
**Topic:** Rotated secrets

An ECS service gets its database password through the `secrets` field in its task definition. The password was rotated this morning, and the running tasks can no longer connect.

What should the developer do?

- A. Add the new password to the Dockerfile
- B. Force a new deployment of the service
- C. Increase the task's memory setting
- D. Turn on immutable tags for the repository

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The secret is read when a container starts, so new tasks are needed to pick up the new value. A password in a Dockerfile is exposed to anyone who can pull the image. Memory and tag settings have nothing to do with the value of the secret.

</details>

## Recap

- **Build:** two stages, no root user, no secrets
- **Store:** log in, tag, push, and let policies tidy up
- **Run:** task role for your code, execution role for ECS

### Narration

So, from your laptop to AWS.
+ Build in two stages, don't run as root, and keep secrets out of the image.
+ Store it in ECR. Log in, tag, push, and let a lifecycle policy tidy up.
+ Then run it on ECS. The task role is for your code. The execution role is for ECS.
If you remember only one thing, make it that last one. The lab in your study guide has you run a task that fails with access denied, and then fix the correct role. It's well worth the ten minutes.
