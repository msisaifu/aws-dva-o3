# Day 20: EKS awareness and deployment troubleshooting

## Question 1

**Domain:** Testing and Deployment
**Topic:** ECS or EKS
**Day:** 20

A team of three developers has two container images that must run on AWS. The team has never used Kubernetes and has no plans to run the containers anywhere else. It wants the least effort, and no hourly charge for a control plane.

Which solution fits BEST?

- A. Amazon EKS with a Fargate profile for both applications
- B. Amazon ECS on AWS Fargate, with one service for each image
- C. Amazon EKS Auto Mode with one Deployment for each image
- D. Kubernetes on two Amazon EC2 instances that the team installs

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** ECS has no charge for its control plane, and with Fargate there are no servers to manage. Both EKS solutions reduce the work with nodes, but the cluster has an hourly charge and the team must learn Kubernetes. Installing Kubernetes on instances is the most work of all.

</details>

## Question 2

**Domain:** Testing and Deployment
**Topic:** ECS words in Kubernetes
**Day:** 20

A developer moves an application from Amazon ECS to Amazon EKS. The ECS service has a desired count of 4.

Where does this number belong in Kubernetes?

- A. In `maxSurge`, in the Deployment's update strategy
- B. In `port`, in the manifest of the Service
- C. In `resources.requests`, in the pod template
- D. In `replicas`, in the manifest of the Deployment

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** A Deployment keeps the number of pods in `replicas` running, as an ECS service does with its desired count. The surge says how many extra pods may exist during a rollout. A Service gives a stable address and doesn't create pods. Requests describe the CPU and memory of one pod.

</details>

## Question 3

**Domain:** Troubleshooting and Optimization
**Topic:** Jitter
**Day:** 2

After a short outage, 800 devices call an API at the same moment and are throttled. All of them use this code, and the throttling returns in waves after 1, 2 and 4 seconds:

```python
for attempt in range(5):
    if send(reading):
        break
    time.sleep(2 ** attempt)
```

Which change spreads the load MOST effectively?

- A. Make each wait a random time, up to the current value
- B. Repeat the loop 10 times instead of 5
- C. Replace the growing wait with a fixed wait of 2 seconds
- D. Create a new SDK client before each attempt

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** All devices wait for exactly the same time, so they return together, while jitter makes the waits random, and the retries are spread over the whole period. More attempts only add more waves, and a fixed wait keeps the devices in step and gives the API less time to recover. A new client costs time and doesn't change when the requests arrive.

</details>

## Question 4

**Domain:** Development with AWS Services
**Topic:** Containers in one pod
**Day:** 20

An application on Amazon EKS listens on port 8080. The team adds a second container to the same pod, which checks tokens and then forwards each request to the application.

Which address should the second container use to reach the application?

- A. The name of a Service of the type `LoadBalancer`
- B. The private IP address of the node, with port 8080
- C. `localhost:8080`, because both share one network address
- D. The full Amazon ECR address of the application's image

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** All containers of a pod share an IP address, so they reach each other through `localhost`. A load balancer would send the request out and perhaps to another pod. The node's address doesn't lead to the pod's port by itself. An ECR address says where the image comes from, and nothing listens there.

</details>

## Question 5

**Domain:** Troubleshooting and Optimization
**Topic:** CrashLoopBackOff
**Day:** 20

A new pod on Amazon EKS shows this status:

```text
NAME                      READY   STATUS             RESTARTS   AGE
invoice-6c9d7b5f4-x2kqp   0/1     CrashLoopBackOff   6          9m
```

The container in the pod has just been started again, and its current log is still empty. How can the developer see why the application ended?

- A. Run `kubectl get endpointslices` for the Service
- B. Run `kubectl logs` for the pod with `--previous`
- C. Run `kubectl rollout restart` for the Deployment
- D. Run `kubectl apply` with the same manifest again

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The status means that the application starts and ends again and again, and `--previous` shows the log of the container that crashed. The endpoint list helps when healthy pods get no traffic. A restart creates new pods with the same problem. Applying an unchanged manifest does nothing.

</details>

## Question 6

**Domain:** Testing and Deployment
**Topic:** Image digests
**Day:** 19

An auditor wants proof that production runs exactly the image that passed the tests. The Amazon ECR repository belongs to another team and has mutable tags, and this setting can't be changed.

How should the task definition refer to the image?

- A. By the tag `latest`, pushed again just before each release
- B. By a tag that contains the version number and the date
- C. By its digest, which starts with `sha256:`
- D. By the repository's address without any tag

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** A digest is calculated from the content, so it names exactly one image, whatever happens to the tags. In this repository, every tag can be moved to another image, even one with a version and a date. Without a tag, the image `latest` is used, which has the same weakness.

</details>

## Question 7

**Domain:** Testing and Deployment
**Topic:** Manual changes
**Day:** 20

During an incident, a developer changes the memory limit of a Deployment directly in the Amazon EKS cluster. The problem is solved. Two days later, the pipeline releases a new version from the Git repository, and the problem returns.

What should the developer do to keep the correction?

- A. Repeat the change in the cluster after each release
- B. Raise `replicas`, so that the pods share the load
- C. Delete the pods, so that Kubernetes learns the new limit
- D. Change the limit in the manifest that the pipeline applies

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** The manifest describes the wanted state, and applying it replaced the manual change. The correction must be in the repository to survive the next release. Repeating it by hand is easy to forget, and more pods with the old limit fail in the same way. Deleted pods come back with whatever the Deployment says.

</details>

## Question 8

**Domain:** Troubleshooting and Optimization
**Topic:** Pending pods
**Day:** 20

Two of six pods stay in the status `Pending` on an Amazon EKS cluster with EC2 nodes. The events of a pod show:

```text
Warning  FailedScheduling  0/3 nodes are available: 3 Insufficient cpu.
```

The CPU request of the pods is correct. What should the developer do?

- A. Add a node to the cluster, or use larger nodes
- B. Give the node role permission to pull the image
- C. Correct the path in the pods' readiness probe
- D. Restart the three nodes, one after another

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Kubernetes places a pod only where its requested CPU is free, and no node has enough. The cluster needs more capacity. Image pulls and probes come later, after a pod has been placed on a node. A restart doesn't add any CPU, and it disturbs the four pods that work.

</details>

## Question 9

**Domain:** Security
**Topic:** Build permissions
**Day:** 17

A developer deploys a stack with `sam deploy` from a laptop without problems. The same command in AWS CodeBuild stops with this message:

```text
AccessDenied: User: arn:aws:sts::111122223333:assumed-role/notes-build/AWSCodeBuild-7f2c
is not authorized to perform: cloudformation:CreateChangeSet
```

What should the developer do?

- A. Store the developer's access keys as variables of the build project
- B. Turn on privileged mode in the environment of the build project
- C. Add the permission to the role of the developer who starts the build
- D. Add the missing CloudFormation permissions to the role `notes-build`

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Commands in a build use the project's service role, and the message names it: `notes-build`. On the laptop, the developer's own permissions were used, which is why it worked there. Access keys in a project are long-term secrets that others can read. Privileged mode is for building container images, and the rights of the person who starts a build don't pass to its commands.

</details>

## Question 10

**Domain:** Troubleshooting and Optimization
**Topic:** Readiness probe
**Day:** 20

A new version of an API runs on Amazon EKS, but it gets no traffic. The developer finds this:

```text
NAME                 READY   STATUS    RESTARTS   AGE
api-7f5c9d8b-q4mzt   0/1     Running   0          6m

Warning  Unhealthy  Readiness probe failed: HTTP probe failed with statuscode: 404
```

What should the developer correct?

- A. The image tag in the pod template
- B. The memory limit of the container
- C. The path of the readiness probe
- D. The `replicas` value of the Deployment

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The application answers, but it doesn't know the requested path, so the pod never becomes ready and the Service leaves it out. A wrong tag would show `ImagePullBackOff`, and the container wouldn't run. Too little memory leads to restarts, and there are none. More replicas would have the same wrong path.

</details>

## Question 11

**Domain:** Testing and Deployment
**Topic:** ConfigMap changes
**Day:** 20

Pods on Amazon EKS read the variable `PAGE_SIZE` from a ConfigMap as an environment variable. A developer changes the ConfigMap from 20 to 50 and applies it. After an hour, all pods still use 20.

What should the developer do?

- A. Run `kubectl rollout restart` for the Deployment
- B. Run `kubectl rollout undo` for the Deployment
- C. Create a Kubernetes Secret with the same name and value
- D. Wait until the liveness probe has noticed the new value

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Environment variables are set when a container starts, so the running pods keep the old value until they are replaced. A restart replaces them step by step. An undo returns to an earlier version of the Deployment, and a Secret would be read at the same moment as a ConfigMap. A liveness probe checks the application and knows nothing about settings.

</details>

## Question 12

**Domain:** Troubleshooting and Optimization
**Topic:** Intrinsic functions
**Day:** 16

A CloudFormation template creates a DynamoDB table and a role for a function. The deployment fails, because the policy's resource isn't a valid ARN:

```yaml
Statement:
  - Effect: Allow
    Action: dynamodb:GetItem
    Resource: !Ref Orders
```

`Orders` is the table in the same template. What should the developer write for `Resource`?

- A. `!ImportValue Orders`
- B. `!GetAtt Orders.Arn`
- C. `!Sub "${Orders}"`
- D. `!FindInMap [Orders, Arn]`

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** For a table, `!Ref` returns the name, and a policy needs the ARN, which `!GetAtt` reads as an attribute. The `!Sub` expression fills in the same name again. An import reads an output that another stack exports. A mapping is a fixed table of values in the template and knows nothing about created resources.

</details>

## Question 13

**Domain:** Troubleshooting and Optimization
**Topic:** Service selector
**Day:** 20

All pods of a Deployment are ready, but requests to the Kubernetes Service fail. `kubectl get endpointslices` shows no addresses. These are parts of the manifests:

```yaml
# Deployment, pod template
metadata:
  labels: { app: orders-api }
---
# Service
spec:
  selector: { app: orders }
  ports:
    - { port: 80, targetPort: 8080 }
```

The application listens on port 8080. What should the developer change?

- A. The Service's `port`, from 80 to 8080
- B. The Service's `targetPort`, from 8080 to 80
- C. The liveness probe, so that it uses port 80
- D. The Service's `selector`, to `app: orders-api`

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** A Service finds its pods by their labels, and no pod has the label that this one looks for, so its list of addresses is empty. The ports are already right: clients use 80, and the application listens on 8080. With a wrong port, the list would still contain the pods. The pods are ready, so the probes aren't the cause.

</details>

## Question 14

**Domain:** Security
**Topic:** Secrets in Lambda variables
**Day:** 11

A Lambda function has an API key of a payment provider in the environment variable `PAYMENT_KEY`. About 50 people may read the function's configuration, and none of them should see the key.

Which TWO steps solve this with least privilege? (Select TWO.)

- A. Rename the variable, so that its name doesn't reveal the content
- B. Store the key in AWS Secrets Manager, and keep only the secret's name in the variable
- C. Allow the execution role `secretsmanager:GetSecretValue` on this secret
- D. Allow the execution role `secretsmanager:*` on all secrets in the account
- E. Write the key to the log at startup, and set a short log retention

<details>
<summary>Answer</summary>

**Answer:** B, C

**Explanation:** The variable then contains nothing secret, and the function reads the key at run time with a permission for exactly one secret. The old key should be replaced, because many people could see it. Another name still shows the value. A permission for all actions on all secrets is far too broad, and a key in a log creates one more leak.

</details>

## Question 15

**Domain:** Security
**Topic:** Kubernetes Secrets
**Day:** 20

An application on Amazon EKS reads from Amazon S3 with an IAM user's access key. The key is stored in a Kubernetes Secret, and a developer says that it is therefore encrypted and safe for years.

What should the reviewer recommend?

- A. Keep the Secret, because Base64 encryption can't be reversed
- B. Replace the key with an IAM role for the pod's service account
- C. Move the key to a ConfigMap, because fewer people can read it
- D. Copy the key into the container image and delete the Secret

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** A role gives the pod temporary credentials, so there is no long-term key to protect or replace. The value in a Secret is only Base64 text for everyone who may read the Secret, and encoding isn't encryption. A ConfigMap isn't made for secrets at all. In an image, everyone who can pull it can read the key.

</details>

## Question 16

**Domain:** Testing and Deployment
**Topic:** EKS Auto Mode
**Day:** 20

A company must keep its Kubernetes manifests and tools. It wants AWS to choose, scale and update the nodes of the cluster too, not only the control plane.

Which option meets these requirements?

- A. Amazon EKS with EKS Auto Mode turned on
- B. Amazon EKS with EC2 nodes that the company starts from its own AMI
- C. Amazon ECS on Fargate, with the manifests stored in Amazon ECR
- D. Kubernetes on Amazon EC2 instances in an Auto Scaling group

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** With EKS Auto Mode, AWS manages the nodes as well as the control plane, and the cluster is still standard Kubernetes. With its own AMI, the company remains responsible for the nodes and their updates. ECS doesn't read Kubernetes manifests. With Kubernetes on plain instances, the company runs everything itself.

</details>

## Question 17

**Domain:** Security
**Topic:** CloudFront signed URLs
**Day:** 9

A company sends partners links to single price lists in a private Amazon S3 bucket. A link must work only from the partner's own IP address range, and not before the first day of the next month.

What should the developer use?

- A. An S3 presigned URL with an expiry of 7 days
- B. An AWS WAF rate-based rule for each of the partners
- C. A Cognito identity pool with access for guests
- D. A CloudFront signed URL that contains both limits

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** A CloudFront signed URL can limit the start time, the expiry and the IP range of one file. An S3 presigned URL has only an expiry, and it works at once from everywhere. A rate-based rule limits the number of requests and not the moment when a file becomes available. Guest access would open the files to everyone who has the app.

</details>

## Question 18

**Domain:** Testing and Deployment
**Topic:** Stuck rollouts
**Day:** 20

A rollout on Amazon EKS stops with this message:

```text
error: deployment "checkout" exceeded its progress deadline
```

The new pods never became ready. The old pods still serve users. The team wants to return the Deployment to the earlier version right now, and look for the mistake later. What should the developer do?

- A. Wait, because Kubernetes rolls back after the deadline
- B. Raise `progressDeadlineSeconds` and apply the manifest
- C. Run `kubectl rollout undo` for the Deployment
- D. Delete the Service, so that new pods get no traffic

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The deadline only reports the problem, and Kubernetes doesn't roll back by itself, so somebody must start the undo. In Amazon ECS, the circuit breaker can do this automatically. More time doesn't help pods that never become ready. Without the Service, the old pods would lose their traffic too.

</details>

## Question 19

**Domain:** Troubleshooting and Optimization
**Topic:** Fargate profiles
**Day:** 20

An Amazon EKS cluster has no EC2 nodes. Its only Fargate profile has this selector:

```json
{ "selectors": [{ "namespace": "web" }] }
```

Pods in the namespace `web` run. A developer deploys a job in the namespace `reports`, and its pod stays `Pending`. What should the developer do?

- A. Raise the CPU request of the pod in `reports`
- B. Create a Fargate profile that selects `reports`
- C. Install the EKS Pod Identity Agent in `reports`
- D. Create a Kubernetes Service in `reports`

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** A Fargate profile decides which pods run on Fargate, and none matches the new namespace. There are no other nodes, so the pod has nowhere to go. A higher request doesn't create a place for it. The agent handles IAM permissions on nodes, and a Service gives pods an address without starting them.

</details>

## Question 20

**Domain:** Development with AWS Services
**Topic:** FIFO deduplication
**Day:** 6

A vending machine sends the message `{"item": "water"}` to an Amazon SQS FIFO queue for each sale. The queue uses content-based deduplication. Two customers buy water one minute apart, but only one message arrives.

What should the developer do?

- A. Send a unique sale ID as the `MessageDeduplicationId`
- B. Send a different `MessageGroupId` for each kind of item
- C. Raise the visibility timeout of the queue to 5 minutes
- D. Turn on long polling with a wait time of 20 seconds

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Content-based deduplication treats equal bodies within 5 minutes as one message, so the second sale is dropped. With an ID for each sale, only true repetitions are removed. A group controls the order, and both sales are the same kind of item anyway. The visibility timeout and long polling affect receiving, and the second message never entered the queue.

</details>

## Question 21

**Domain:** Testing and Deployment
**Topic:** Rollout calculation
**Day:** 20

A Deployment on Amazon EKS has this configuration:

```yaml
spec:
  replicas: 10
  strategy:
    rollingUpdate:
      maxSurge: 20%
      maxUnavailable: 10%
```

What is true during a rollout?

- A. At most 11 pods exist, and at least 8 are available
- B. At most 20 pods exist, and at least 10 are available
- C. At most 10 pods exist, and at least 9 are available
- D. At most 12 pods exist, and at least 9 are available

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** `maxSurge` allows 20% of 10 = 2 extra pods, so 12 at most. `maxUnavailable` allows 10% of 10 = 1 missing pod, so 9 at least. The result of 11 and 8 comes from mixing up the two values. A limit of 20 pods would need a surge of 100%, and a limit of 10 would need no surge at all.

</details>

## Question 22

**Domain:** Security
**Topic:** Reading data after key rotation
**Day:** 10

Automatic rotation of a customer managed AWS KMS key took place last night. An application stores files that were encrypted with this key during the past year. The developer worries that the old files can't be read any more.

What must the developer do so that the application can decrypt them?

- A. Change the key ARN in the application to the rotated key
- B. Restore the old key material from the key's waiting period
- C. Nothing, because KMS keeps the old material behind the same key
- D. Encrypt all files again before the old material expires

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Rotation adds new key material and keeps the old, and KMS chooses the right one for each ciphertext. The key ID and ARN stay the same, so the application needs no change. A waiting period exists only when a key is deleted. The old material doesn't expire, and rotation never requires that existing data is encrypted again.

</details>

## Question 23

**Domain:** Troubleshooting and Optimization
**Topic:** Startup probe
**Day:** 20

An application on Amazon EKS needs between 20 and 180 seconds to start. Its liveness probe restarts slow containers before they are finished. Once the application runs, a stuck container must be found within 30 seconds, even in the first minutes.

What should the developer do?

- A. Set `initialDelaySeconds` of the liveness probe to 180
- B. Add a startup probe that allows up to 180 seconds
- C. Remove the liveness probe and keep a readiness probe
- D. Set `periodSeconds` of the liveness probe to 180

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The other probes wait until the startup probe succeeds, so slow starts are tolerated, and the liveness probe begins as soon as the application is ready for it. A fixed delay of 180 seconds would leave a fast start unwatched for more than two minutes. A readiness probe never restarts a stuck container. A period of 180 seconds finds problems far too late.

</details>

## Question 24

**Domain:** Security
**Topic:** Image pull on EKS Fargate
**Day:** 20

An Amazon EKS cluster runs all of its pods on AWS Fargate. New pods show `ImagePullBackOff`, and the event contains `403 Forbidden` for a private Amazon ECR repository in the same account. The image address and tag are correct.

Which identity needs the permission to pull?

- A. The pod execution role in the Fargate profile
- B. The IAM role that is linked to the pod's service account
- C. The IAM role of the developer who runs `kubectl apply`
- D. The node role of an EC2 instance in the same subnet

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** On Fargate, the pod execution role pulls images, much like the task execution role in Amazon ECS. The role of the service account is for calls that the running application makes, and the container hasn't started. The developer only sends the manifest. A node role pulls images on EC2 nodes, and this cluster has none.

</details>

## Question 25

**Domain:** Security
**Topic:** AWS PrivateLink
**Day:** 12

Team A runs an internal service in its VPC. Applications in team B's VPC must call it without using the public internet. Both VPCs use the address range `10.0.0.0/16`, and neither can be changed. Team B may reach only this one service.

Which solution meets these requirements?

- A. VPC peering, with a route to the other VPC in both route tables
- B. A gateway endpoint for the service in the route table of team B
- C. A NAT gateway in team B's VPC, and a public address for the service
- D. A Network Load Balancer for the service, shared through AWS PrivateLink

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** With PrivateLink, team B gets an interface endpoint in its own VPC that leads to this one service, even if the address ranges overlap. Peering doesn't work with overlapping ranges, and it would connect the whole networks. Gateway endpoints exist only for S3 and DynamoDB. A NAT gateway and a public address use the public path.

</details>

## Question 26

**Domain:** Security
**Topic:** Pod permissions on Fargate
**Day:** 20

A pod on Amazon EKS must write to one Amazon S3 bucket. The cluster runs its pods on AWS Fargate only. Each application must have its own permissions, without long-term credentials.

Which solution works for this pod?

- A. EKS Pod Identity with an association for the service account
- B. The S3 permission in the node role of the cluster
- C. IAM roles for service accounts, with an OIDC provider
- D. An access key in a Kubernetes Secret for this namespace

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** IRSA works for pods on Fargate and gives each service account its own role with temporary credentials. EKS Pod Identity needs an agent on each node, so it doesn't support Fargate pods. This cluster has no EC2 nodes, and a node role would be shared by all pods anyway. An access key is a long-term credential.

</details>

## Question 27

**Domain:** Testing and Deployment
**Topic:** CodeDeploy hook functions
**Day:** 18

A Lambda deployment with AWS CodeDeploy uses a `BeforeAllowTraffic` hook. The hook function runs for two seconds, and its log shows that all checks passed. One hour later, the deployment fails. The hook ends like this:

```python
    print("all checks passed")
    return {"statusCode": 200}
```

What is missing?

- A. A longer timeout for the hook function, of at least one hour
- B. A call of `PutLifecycleEventHookExecutionStatus` with the result
- C. A second hook with the name `ValidateService` in the AppSpec file
- D. A resource-based policy that lets API Gateway invoke the hook

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** CodeDeploy doesn't read the function's return value. It waits for the status call, and without one within an hour the deployment fails. The function ended after two seconds, so its timeout isn't the problem. The hook `ValidateService` belongs to EC2 deployments, and API Gateway has no part in this.

</details>

## Question 28

**Domain:** Security
**Topic:** EKS Pod Identity
**Day:** 20

An Amazon EKS cluster runs on EC2 nodes, without EKS Auto Mode. A developer has created an IAM role that lets the pods of one application read a DynamoDB table, and wants to use EKS Pod Identity.

Which TWO steps connect the role to the pods? (Select TWO.)

- A. Run the EKS Pod Identity Agent on the cluster's nodes
- B. Create an OIDC provider in IAM for the cluster
- C. Attach the DynamoDB policy to the node role as well
- D. Store the role's temporary credentials in a ConfigMap
- E. Create an association of the role with the pods' service account

<details>
<summary>Answer</summary>

**Answer:** A, E

**Explanation:** The agent on each node hands out the credentials, and the association says which service account gets which role. An OIDC provider is needed for IRSA, the other method. A policy on the node role would give the access to all pods on the node. Temporary credentials in a ConfigMap expire soon and can be read by others.

</details>

## Question 29

**Domain:** Testing and Deployment
**Topic:** Safe rollouts
**Day:** 20

A Deployment on Amazon EKS has 4 replicas, and all of them are needed at every moment. During the last release, some users reached new pods that were still loading, and at times only 3 pods could answer.

Which TWO settings prevent both problems? (Select TWO.)

- A. A liveness probe with a very short period
- B. `maxUnavailable: 0` with a `maxSurge` of at least 1
- C. `maxSurge: 0` with a `maxUnavailable` of 1
- D. A readiness probe that succeeds only after loading
- E. A shorter `progressDeadlineSeconds` for the Deployment

<details>
<summary>Answer</summary>

**Answer:** B, D

**Explanation:** With no unavailable pods allowed, Kubernetes starts a new pod before it stops an old one, and the readiness probe keeps traffic away until loading has ended. An aggressive liveness probe would restart pods that are still loading. Without a surge, one of the 4 pods must stop first. The deadline only decides when a stuck rollout is reported.

</details>

## Question 30

**Domain:** Troubleshooting and Optimization
**Topic:** Choosing a probe
**Day:** 20

Once an hour, each pod of a search service on Amazon EKS reloads its index for about 40 seconds. During this time it can't answer searches. The pod must not be restarted, because the index would be lost. Other pods can take over the traffic.

What should the developer do?

- A. Let the liveness probe fail while the index is being reloaded
- B. Let the startup probe fail while the index is being reloaded
- C. Let the readiness probe fail while the index is being reloaded
- D. Let the container exit, so that Kubernetes starts another pod

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** A pod with a failed readiness probe is taken out of the Service and comes back when the probe succeeds, without a restart. A failed liveness probe restarts the container, and the index is gone. A startup probe runs only until the application has started once. Ending the container also loses the index.

</details>
