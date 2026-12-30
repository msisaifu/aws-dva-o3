# Amazon EKS and stuck deployments

**Sources:** manus/day-20.md, manus/day-19.md

## Recognise it, don't run it

- Read a **manifest**
- Match it to the **ECS** words that you know
- See **why** a rollout is stuck

### Narration

Kubernetes has a reputation for being complicated. Here's the good news. The exam doesn't ask you to run a cluster. It asks you to recognise one.
+ You should be able to read a simple manifest.
+ You should know which word means what, compared with Amazon ECS.
+ And when a new version doesn't come up, you should know where to look.

## Kubernetes in four words

| Word | Meaning |
| --- | --- |
| **Pod** | One or more containers together |
| **Deployment** | Keeps enough pods running |
| **Service** | One stable address for them |
| **Manifest** | YAML that says what you want |

### Narration

Kubernetes is an open system for running containers, and Amazon EKS runs its control plane for you. Four words are enough to begin.
+ A pod is the smallest unit. Usually it's one container.
+ A deployment keeps the right number of pods running, and replaces them when you release a new version.
+ Pods come and go, so a service gives them one stable name and address.
+ And you write all of that in a manifest.
You say what you want, and Kubernetes keeps working until that's what you have. So change the manifest, and never the running pod.

## You already know this

| Amazon ECS | Kubernetes |
| --- | --- |
| Task definition | Pod template |
| Task | Pod |
| Service | Deployment |
| Task role | **Pod Identity** or **IRSA** |

### Narration

If you know ECS, you know most of this already.
+ A task definition describes a container. In Kubernetes, that's the pod template, inside the deployment.
+ A running task is a pod.
+ An ECS service keeps the desired number of tasks. That's what a deployment does. Careful here, because a Kubernetes service is something else. It's the stable address.
+ And where ECS has a task role, EKS has Pod Identity, or IAM roles for service accounts, which people call IRSA.

## ECS or EKS?

- **Simplest way to run containers:** ECS
- **Existing Kubernetes** manifests or tools: EKS
- An EKS cluster has an **hourly charge**

### Narration

So which one should you choose?
+ If you just want to run containers on AWS with the least effort, choose ECS, probably with Fargate.
+ If a company already uses Kubernetes, or the same manifests must also run somewhere else, choose EKS.
+ And an EKS cluster costs money every hour, before you run anything. ECS has no charge like that.
Both can run on EC2 or on Fargate. So Fargate doesn't decide the question. Kubernetes does.

## Question 1

**Domain:** Development with AWS Services
**Topic:** ECS or EKS

A company runs containers in its own data centre with Kubernetes. It wants to move them to AWS and keep its manifests and tools.

Which service should the company choose?

- A. AWS Lambda
- B. Amazon ECS on Fargate
- C. Amazon EKS
- D. AWS App Runner

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** EKS is managed Kubernetes, so the manifests and tools stay useful. ECS has its own format for tasks and services. Lambda and App Runner don't read Kubernetes manifests.

</details>

## Images and permissions

- The **node role** pulls images from **ECR**
- **EKS Pod Identity:** a role for each application
- Pods on **Fargate:** use IRSA instead

### Narration

A pod needs two kinds of permission, and they're easy to confuse.
+ Pulling an image from ECR is the job of the node's role. You don't need a stored password.
+ Your code is a different matter. If it reads a table, connect an IAM role to the pod's service account. The easiest way is EKS Pod Identity.
+ Pod Identity doesn't work for pods on Fargate. Use IRSA there.
Without either, a pod might use the role of its node. Then every pod on that node has the same permissions, and that's not least privilege.

## Three probes

| Probe | If it fails |
| --- | --- |
| **Startup** | Restart. The others wait for it |
| **Readiness** | **No traffic**, but no restart |
| **Liveness** | **Restart** the container |

### Narration

Kubernetes asks each container how it's doing, with three different probes.
+ The startup probe asks, have you finished starting? The other two wait until it succeeds.
+ The readiness probe asks, can you take traffic right now? If not, the pod is taken out of the service. It isn't restarted.
+ The liveness probe asks, are you stuck? If so, the container is restarted.
Never check your database in the liveness probe. If the database has a slow minute, Kubernetes would restart every healthy pod you have.

## Question 2

**Domain:** Troubleshooting and Optimization
**Topic:** Probes

An application needs a minute to reload its data every hour. During that minute it can't answer requests, but it must not be restarted.

Which probe should report the problem?

- A. The readiness probe
- B. The liveness probe
- C. The startup probe
- D. No probe can do this

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** A pod that isn't ready gets no traffic and keeps running. A failed liveness or startup probe restarts the container, and the startup probe is finished after the first success.

</details>

## A rollout, step by step

```flow
You apply a manifest with a **new image**
Kubernetes starts a **few new pods**
**Ready?** The old ones stop, step by step
**Not ready?** It **waits**, and the old pods keep working
```

### Narration

What happens when you release a new version?
+ You change the image in the manifest, and apply it.
+ Kubernetes starts a few new pods beside the old ones.
+ As soon as they're ready, old ones stop, until all have been replaced.
+ But if the new pods never become ready, it stops right there. The old pods keep serving your users.
That's kind, but it doesn't go back by itself. You correct the manifest, or you run the command rollout undo.

## Read the symptom

| Status | Look at |
| --- | --- |
| **`ImagePullBackOff`** | Image name, tag, node role |
| **`CrashLoopBackOff`** | The application's **log** |
| **`Pending`** | CPU, memory, Fargate profile |
| **Running, not ready** | Readiness probe: path, port |
| **Ready, no answer** | The Service: selector, target port |

### Narration

When it gets stuck, the status tells you where to look.
+ Image pull back-off means that the image can't be fetched. Check the name, the tag, and the role of the node.
+ Crash loop back-off means that the application starts, and then ends again. Read its log.
+ Pending means that there's no room. Perhaps no node has enough memory.
+ If it's running but not ready, the readiness probe is asking the wrong path or the wrong port.
+ And if everything is ready, but nobody gets an answer, look at the service. Its selector or its target port is wrong.
The best first command is, describe pod. The events at the end usually give you the answer.

## Question 3

**Domain:** Troubleshooting and Optimization
**Topic:** Stuck rollout

After a new release, one new pod shows `ImagePullBackOff`. The old pods are still running, and users notice nothing.

What is the MOST likely cause?

- A. The liveness probe uses the wrong port
- B. The manifest names an image tag that doesn't exist
- C. The Service has the wrong selector
- D. The application ran out of memory

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The status means that the image couldn't be pulled, so a wrong name, tag or permission is the cause. The container hasn't started yet, so probes and memory play no part. A wrong selector would affect users, because the pods would get no traffic.

</details>

## Recap

- **Least effort:** ECS. **Existing Kubernetes:** EKS
- **Role for a pod:** Pod Identity or IRSA
- **No traffic:** readiness. **Restart:** liveness
- **Stuck:** `kubectl describe pod`

### Narration

Let's finish with four lines.
+ Choose ECS for the least effort, and EKS when Kubernetes is already there.
+ Give each application its own role, with Pod Identity or IRSA.
+ Readiness controls traffic. Liveness restarts.
+ And when a rollout is stuck, describe the pod, and read the events.
In the lab, you'll write a manifest, break it in several ways, and learn to name the mistake from its symptom.
