# Day 20: Amazon EKS awareness and deployment troubleshooting

**Domain:** Testing and Deployment (22%)

The exam doesn't expect you to run a Kubernetes cluster. It expects you to recognise one: read a manifest, match its words to the ECS words that you already know, and see why a rollout is stuck.

## Objectives

- [ ] Translate between Kubernetes and Amazon ECS words
- [ ] Read a Deployment and a Service manifest
- [ ] Choose between Amazon ECS and Amazon EKS
- [ ] Explain how pods pull from ECR and get IAM permissions
- [ ] Tell readiness, liveness and startup probes apart
- [ ] Find a broken image tag, port or health check

## Core concepts

### Kubernetes in five words

**Kubernetes** is an open system for running containers. **Amazon EKS** runs its control plane for you.

| Word | Meaning |
| --- | --- |
| **Pod** | The smallest unit: one or more containers with a shared IP address |
| **Deployment** | Keeps a number of equal pods running, and replaces them step by step |
| **Service** | One stable name and address for a changing group of pods |
| **ConfigMap, Secret** | Settings for pods, as variables or files |
| **Manifest** | A YAML file that describes the state that you want |

You say **what** you want, and Kubernetes works until reality matches. Change the manifest, not the running pod.

### From ECS to EKS

| Amazon ECS | Kubernetes on Amazon EKS |
| --- | --- |
| Task definition | The pod template inside a Deployment |
| Task | Pod |
| Service, desired count | Deployment, `replicas` |
| Target group behind the service | Service, or an Ingress with a load balancer |
| Task role | **EKS Pod Identity**, or IRSA |
| Execution role pulls images | The **node's** role, or the pod execution role on Fargate |
| Container health check | Liveness probe |
| Load balancer health check | Readiness probe (similar idea) |
| `aws ecs update-service` | `kubectl apply` |

### ECS or EKS?

| Choose Amazon ECS | Choose Amazon EKS |
| --- | --- |
| You want the simplest way to run containers on AWS | You already use Kubernetes, or need its tools |
| Your team doesn't know Kubernetes | The same manifests must run elsewhere too |
| No charge for the control plane | A cluster has an hourly charge |

Both run on EC2 and on **Fargate**. On EKS, a **Fargate profile** decides which pods go there. **EKS Auto Mode** lets AWS manage the nodes too.

### Images and permissions

- An image from ECR needs its full address: `account.dkr.ecr.region.amazonaws.com/name:tag`.
- The **node role** needs permission to pull. You don't need `docker login` or a stored password.
- For calls from your code, connect an IAM role to the pod's **service account**:

| | EKS Pod Identity | IRSA (IAM roles for service accounts) |
| --- | --- | --- |
| Works through | An agent on each node | An OIDC provider for the cluster |
| Set up | An association in EKS | A trust policy for each cluster |
| Fargate pods | No | Yes |

Without either, a pod might use the node's role. Then all pods on the node share the same permissions, which breaks least privilege.

### Three probes

| Probe | Question | If it fails |
| --- | --- | --- |
| **Startup** | Has the application finished starting? | The container restarts. The other probes wait until this one succeeds. |
| **Readiness** | Can it take traffic **now**? | The pod is **removed from the Service**. It isn't restarted. |
| **Liveness** | Is it stuck? | The container is **restarted** |

Don't check a database in the liveness probe. If the database is slow, Kubernetes restarts every healthy pod.

### How a rollout works

```flow
You apply a manifest with a new image tag
Kubernetes starts a few new pods
Are they **ready**?
Yes: old pods stop, and the next ones start | No: the rollout **stops there**, and the old pods keep working
You correct the manifest, or run `kubectl rollout undo`
```

- `maxUnavailable` and `maxSurge` correspond to the minimum and maximum percent in ECS.
- A stuck rollout reports a problem after `progressDeadlineSeconds`, 10 minutes by default, but it **doesn't roll back by itself**. In ECS, the circuit breaker can.
- A changed ConfigMap doesn't restart pods that read it as environment variables. Run `kubectl rollout restart`.

### Troubleshooting by symptom

| Status | Usual cause | Look at |
| --- | --- | --- |
| `ImagePullBackOff` | Wrong name or tag, or no permission to pull | `kubectl describe pod` |
| `CrashLoopBackOff` | The application starts and ends again | `kubectl logs POD --previous` |
| `Pending` | No node has enough CPU or memory, or no Fargate profile matches | Events of the pod |
| `Running`, but not ready | Readiness probe: wrong path or port | Events of the pod |
| All ready, but no answer | The Service's `selector` or `targetPort` is wrong | `kubectl get endpointslices` |
| `OOMKilled` | More memory used than the limit | Limit and memory use |

The first command for nearly everything is `kubectl describe pod`. The answer is mostly in the **events** at the end.

## Exam traps and keywords

| If you see | Think |
| --- | --- |
| "Existing Kubernetes manifests" | Amazon EKS |
| "Least effort to run containers" | Amazon ECS on Fargate |
| "IAM permissions for a single pod" | EKS Pod Identity or IRSA |
| "Pod runs, but gets no traffic" | Readiness probe, or the Service's selector |
| "`ImagePullBackOff`" | Image address, tag, or the node role |
| "Container restarts again and again" | Application log, liveness probe |

- **Trap: a failed readiness probe restarts the container.** That is the liveness probe.
- **Trap: access keys in a Kubernetes Secret.** Use an IAM role. A Secret is only Base64 text for those who may read it.
- **Trap: change a running pod by hand.** The next rollout removes the change. Change the manifest.
- **Trap: EKS because it is "more modern".** Without a need for Kubernetes, ECS is less work.

## Hands-on lab

A cluster isn't necessary, so this lab costs nothing. `kubectl` is optional.

- [ ] Take the task definition from Day 19 and this manifest, which describes the same application. Save it as `api.yaml`:

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: dva-api
spec:
  replicas: 2
  selector:
    matchLabels: { app: dva-api }
  strategy:
    rollingUpdate: { maxUnavailable: 0, maxSurge: 1 }
  template:
    metadata:
      labels: { app: dva-api }
    spec:
      serviceAccountName: dva-api
      containers:
        - name: api
          image: 111122223333.dkr.ecr.ap-southeast-2.amazonaws.com/dva-api:1.0.0
          ports:
            - containerPort: 8080
          env:
            - { name: APP_VERSION, value: "1.0.0" }
          resources:
            requests: { cpu: 250m, memory: 256Mi }
            limits: { memory: 512Mi }
          readinessProbe:
            httpGet: { path: /health, port: 8080 }
            periodSeconds: 10
          livenessProbe:
            httpGet: { path: /health, port: 8080 }
            initialDelaySeconds: 10
            periodSeconds: 30
---
apiVersion: v1
kind: Service
metadata:
  name: dva-api
spec:
  selector: { app: dva-api }
  ports:
    - port: 80
      targetPort: 8080
```

- [ ] Find the matching line in the other file for: the image, CPU, memory, the port, the variable, the health check, the number of copies and the IAM role. Which of them aren't in the task definition, because the ECS **service** holds them?
- [ ] The application listens on **8080** and answers on `/health`. The repository contains only the tag `1.0.0`. Here are three broken changes. For each one, predict the status of the pods and what users notice:

```yaml
# Change 1
image: 111122223333.dkr.ecr.ap-southeast-2.amazonaws.com/dva-api:1.0.O

# Change 2, in the Service
targetPort: 80

# Change 3
readinessProbe:
  httpGet: { path: /healthz, port: 8080 }
```

- [ ] Check your answers:
  - **Change 1:** the tag ends with the letter O, not a zero. The new pod shows `ImagePullBackOff`. Users notice nothing, because the old pods stay.
  - **Change 2:** all pods are ready, but nothing listens on port 80. **Every** request fails, and no rollout protects you, because a Service changes at once.
  - **Change 3:** the new pod runs, but never becomes ready, because the application answers 404. The rollout waits, and users notice nothing.
- [ ] For each change, name the symptom of the same mistake in Amazon ECS. (For example: a wrong tag gives `CannotPullContainerError`.)
- [ ] Optional, with a **local** cluster such as kind or Docker Desktop: use your own local image, apply the manifest without `serviceAccountName`, make the changes, and watch with these commands:

```bash
kubectl rollout status deployment/dva-api --timeout=60s
kubectl get pods
kubectl describe pod -l app=dva-api
kubectl rollout undo deployment/dva-api
```

- [ ] Clean up with `kubectl delete -f api.yaml`.

## Flashcards

- What is a pod? :: The smallest unit in Kubernetes: one or more containers with a shared IP address.
- What corresponds to an ECS task definition? :: The pod template in a Deployment.
- What corresponds to the desired count? :: `replicas`
- What does a Kubernetes Service give? :: A stable address for a changing group of pods.
- What happens when a readiness probe fails? :: The pod gets no traffic, but it isn't restarted.
- What happens when a liveness probe fails? :: The container is restarted.
- Which role pulls ECR images on EC2 nodes in EKS? :: The node role.
- How does a pod get its own IAM permissions? :: Through EKS Pod Identity or IRSA.
- What does `ImagePullBackOff` mean? :: The image can't be pulled: wrong address or tag, or no permission.
- How do you see why a crashed container ended? :: `kubectl logs POD --previous`
- Does Kubernetes roll back a stuck rollout by itself? :: No. Run `kubectl rollout undo`.
- When do you choose EKS instead of ECS? :: When you need Kubernetes, its tools or existing manifests.

## Sources

- [What is Amazon EKS?](https://docs.aws.amazon.com/eks/latest/userguide/what-is-eks.html)
- [Using ECR images with EKS](https://docs.aws.amazon.com/AmazonECR/latest/userguide/ECR_on_EKS.html)
- [EKS Pod Identity](https://docs.aws.amazon.com/eks/latest/userguide/pod-identities.html)
- [IAM roles for service accounts](https://docs.aws.amazon.com/eks/latest/userguide/iam-roles-for-service-accounts.html)
- [AWS Fargate with EKS](https://docs.aws.amazon.com/eks/latest/userguide/fargate.html)
- [EKS Auto Mode](https://docs.aws.amazon.com/eks/latest/userguide/automode.html)
- [Kubernetes Deployments](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/)
- [Kubernetes probes](https://kubernetes.io/docs/concepts/workloads/pods/probes/)
- [ECS stopped task errors](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/stopped-task-error-codes.html)

## Question 1

**Domain:** Testing and Deployment
**Topic:** ECS or EKS

A company runs its applications with Kubernetes manifests in its own data centre. It wants to move them to AWS with as few changes as possible, and doesn't want to manage a control plane.

Which service should the company choose?

- A. Amazon ECS on AWS Fargate
- B. AWS Lambda with container images
- C. Amazon EKS
- D. Kubernetes installed on Amazon EC2 instances

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** EKS runs standard Kubernetes, so the manifests keep working, and AWS runs the control plane. ECS needs its own task definitions. Lambda has another programming model. On EC2, the company would run the control plane itself.

</details>

## Question 2

**Domain:** Troubleshooting and Optimization
**Topic:** Image pull

After a deployment to Amazon EKS, the new pods show `ImagePullBackOff`. The old pods still work, and they use another tag of the same Amazon ECR repository.

What is the MOST likely cause?

- A. The new image tag doesn't exist in the repository
- B. The node role has no permission to pull from ECR
- C. The liveness probe uses the wrong port
- D. The Service has the wrong selector

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The old pods could pull from the same repository, so access works, and only the tag is different. Without the permission, the old image wouldn't have arrived either. Probes run after the container has started. A selector affects traffic, not the pull.

</details>

## Question 3

**Domain:** Security
**Topic:** Pod permissions

Two applications run on the same EKS nodes. Only one of them may read a DynamoDB table.

What is the MOST secure solution?

- A. Add the DynamoDB permission to the node role
- B. Store an access key in a ConfigMap for the first application
- C. Give both applications the same service account
- D. Use EKS Pod Identity to connect an IAM role to the first application's service account

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** The role applies only to pods with that service account, and the credentials are temporary. With the node role, both applications could read the table. A ConfigMap isn't made for secrets, and the key doesn't expire. A shared service account gives both the same permissions.

</details>

## Question 4

**Domain:** Troubleshooting and Optimization
**Topic:** Probes

A pod's database is unavailable for two minutes. Kubernetes restarts all pods again and again, and the recovery takes much longer than the database problem. Both probes call a path that also checks the database.

What should the developer change?

- A. Raise the number of replicas
- B. Let the liveness probe check only the process itself, and keep the database check in the readiness probe
- C. Remove the readiness probe
- D. Give the pods more memory

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** A restart doesn't repair a database, so liveness should only find a stuck process. Readiness keeps traffic away until the database is back. More replicas would all restart too. Without a readiness probe, users would reach pods that can't answer. Memory isn't the cause.

</details>

## Question 5

**Domain:** Troubleshooting and Optimization
**Topic:** Ports and health checks

A container listens on port 8080. In Amazon ECS, the target group's health checks fail, and the tasks are replaced again and again. The container's log shows no errors.

Which TWO causes are possible? (Select TWO.)

- A. The task's security group doesn't allow port 8080 from the load balancer
- B. The task role lacks a permission for Amazon S3
- C. The repository uses immutable tags
- D. The service maps the load balancer to container port 80
- E. The task definition has too many revisions

<details>
<summary>Answer</summary>

**Answer:** A, D

**Explanation:** In both cases, the health check never reaches the application, so its log stays empty. A missing S3 permission would show an error in the application. Immutable tags and the number of revisions have no effect on traffic.

</details>
