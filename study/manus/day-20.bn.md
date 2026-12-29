# দিন 20: Amazon EKS-এর ধারণা ও deployment-এর সমস্যা খোঁজা

**Domain:** Testing and Deployment (22%)

Exam আশা করে না যে আপনি একটি Kubernetes cluster চালাবেন। আশা করে আপনি সেটি চিনবেন: একটি manifest পড়বেন, তার শব্দগুলো চেনা ECS-এর শব্দের সঙ্গে মেলাবেন, আর rollout কেন আটকে আছে তা দেখবেন।

## Objectives

- [ ] Kubernetes ও Amazon ECS-এর শব্দ একটি থেকে অন্যটিতে বদলানো
- [ ] একটি Deployment ও একটি Service manifest পড়া
- [ ] Amazon ECS ও Amazon EKS-এর মধ্যে বেছে নেওয়া
- [ ] Pod কীভাবে ECR থেকে pull করে ও IAM permission পায়, ব্যাখ্যা করা
- [ ] Readiness, liveness ও startup probe আলাদা করা
- [ ] ভুল image tag, port বা health check খুঁজে বের করা

## Core concepts

### পাঁচটি শব্দে Kubernetes

**Kubernetes** হলো container চালানোর একটি উন্মুক্ত system। **Amazon EKS** আপনার হয়ে তার control plane চালায়।

| শব্দ | অর্থ |
| --- | --- |
| **Pod** | সবচেয়ে ছোট unit: একই IP address ভাগ করা এক বা একাধিক container |
| **Deployment** | নির্দিষ্ট সংখ্যক একই রকম pod চালু রাখে, আর ধাপে ধাপে বদলায় |
| **Service** | বদলাতে থাকা একদল pod-এর জন্য একটি স্থির নাম ও address |
| **ConfigMap, Secret** | Pod-এর setting, variable বা ফাইল হিসেবে |
| **Manifest** | আপনি যে অবস্থা চান, তা বর্ণনা করা একটি YAML ফাইল |

আপনি বলেন **কী** চান, আর বাস্তবতা না মেলা পর্যন্ত Kubernetes কাজ করে। চলমান pod নয়, manifest বদলান।

### ECS থেকে EKS

| Amazon ECS | Amazon EKS-এ Kubernetes |
| --- | --- |
| Task definition | Deployment-এর ভেতরের pod template |
| Task | Pod |
| Service, desired count | Deployment, `replicas` |
| Service-এর পেছনের target group | Service, বা load balancer-সহ একটি Ingress |
| Task role | **EKS Pod Identity**, বা IRSA |
| Execution role image pull করে | **Node-এর** role, বা Fargate-এ pod execution role |
| Container health check | Liveness probe |
| Load balancer health check | Readiness probe (একই রকম ধারণা) |
| `aws ecs update-service` | `kubectl apply` |

### ECS না EKS?

| Amazon ECS বেছে নিন | Amazon EKS বেছে নিন |
| --- | --- |
| AWS-এ container চালানোর সবচেয়ে সহজ উপায় চান | আগেই Kubernetes ব্যবহার করেন, বা তার tool দরকার |
| আপনার team Kubernetes জানে না | একই manifest অন্য জায়গাতেও চালাতে হবে |
| Control plane-এর কোনো খরচ নেই | Cluster-এর ঘণ্টা হিসেবে খরচ আছে |

দুটিই EC2 ও **Fargate**-এ চলে। EKS-এ কোন pod সেখানে যাবে, তা ঠিক করে একটি **Fargate profile**। **EKS Auto Mode** দিয়ে node-ও AWS-কে সামলাতে দেওয়া যায়।

### Image ও permission

- ECR-এর image-এর পুরো address লাগে: `account.dkr.ecr.region.amazonaws.com/name:tag`।
- Pull করতে **node role**-এর permission লাগে। `docker login` বা জমা রাখা password লাগে না।
- আপনার code-এর call-এর জন্য pod-এর **service account**-এর সঙ্গে একটি IAM role যুক্ত করুন:

| | EKS Pod Identity | IRSA (IAM roles for service accounts) |
| --- | --- | --- |
| যা দিয়ে কাজ করে | প্রতিটি node-এর একটি agent | Cluster-এর একটি OIDC provider |
| যেভাবে ঠিক করেন | EKS-এ একটি association | প্রতিটি cluster-এর জন্য trust policy |
| Fargate pod | না | হ্যাঁ |

দুটির কোনোটি না থাকলে pod node-এর role ব্যবহার করতে পারে। তখন node-এর সব pod একই permission পায়, যা least privilege ভাঙে।

### তিনটি probe

| Probe | প্রশ্ন | ব্যর্থ হলে |
| --- | --- | --- |
| **Startup** | Application কি চালু হওয়া শেষ করেছে? | Container আবার চালু হয়। এটি সফল না হওয়া পর্যন্ত অন্য probe অপেক্ষা করে। |
| **Readiness** | **এখন** কি traffic নিতে পারে? | Pod **Service থেকে সরানো হয়**। আবার চালু করা হয় না। |
| **Liveness** | এটি কি আটকে গেছে? | Container **আবার চালু করা হয়** |

Liveness probe-এ database যাচাই করবেন না। Database ধীর হলে Kubernetes প্রতিটি সুস্থ pod আবার চালু করে।

### Rollout কীভাবে চলে

```flow
আপনি নতুন image tag-সহ একটি manifest apply করেন
Kubernetes কয়েকটি নতুন pod চালু করে
সেগুলো কি **ready**?
হ্যাঁ: পুরোনো pod থামে, আর পরেরগুলো চালু হয় | না: rollout **সেখানেই থামে**, আর পুরোনো pod কাজ করতে থাকে
আপনি manifest ঠিক করেন, বা `kubectl rollout undo` চালান
```

- `maxUnavailable` ও `maxSurge` হলো ECS-এর minimum ও maximum percent-এর মতো।
- আটকে থাকা rollout `progressDeadlineSeconds` পরে সমস্যা জানায়, default-এ 10 মিনিট, কিন্তু **নিজে থেকে roll back করে না**। ECS-এ circuit breaker পারে।
- যে pod ConfigMap-কে environment variable হিসেবে পড়ে, ConfigMap বদলালে সেটি আবার চালু হয় না। `kubectl rollout restart` চালান।

### লক্ষণ ধরে সমস্যা খোঁজা

| Status | সাধারণ কারণ | কোথায় দেখবেন |
| --- | --- | --- |
| `ImagePullBackOff` | ভুল নাম বা tag, বা pull করার permission নেই | `kubectl describe pod` |
| `CrashLoopBackOff` | Application শুরু হয়ে আবার শেষ হয়ে যায় | `kubectl logs POD --previous` |
| `Pending` | কোনো node-এ যথেষ্ট CPU বা memory নেই, বা কোনো Fargate profile মেলে না | Pod-এর event |
| `Running`, কিন্তু ready নয় | Readiness probe: ভুল path বা port | Pod-এর event |
| সব ready, কিন্তু উত্তর নেই | Service-এর `selector` বা `targetPort` ভুল | `kubectl get endpointslices` |
| `OOMKilled` | Limit-এর চেয়ে বেশি memory ব্যবহার | Limit ও memory ব্যবহার |

প্রায় সবকিছুর প্রথম command হলো `kubectl describe pod`। উত্তর বেশির ভাগ সময় শেষের **event**-গুলোতে থাকে।

## Exam traps and keywords

| প্রশ্নে যা দেখবেন | যা ভাববেন |
| --- | --- |
| "Existing Kubernetes manifests" | Amazon EKS |
| "Least effort to run containers" | Fargate-এ Amazon ECS |
| "IAM permissions for a single pod" | EKS Pod Identity বা IRSA |
| "Pod runs, but gets no traffic" | Readiness probe, বা Service-এর selector |
| "`ImagePullBackOff`" | Image-এর address, tag, বা node role |
| "Container restarts again and again" | Application-এর log, liveness probe |

- **ফাঁদ: readiness probe ব্যর্থ হলে container আবার চালু হয়।** সেটি liveness probe।
- **ফাঁদ: Kubernetes Secret-এ access key।** IAM role ব্যবহার করুন। যারা পড়তে পারে, তাদের কাছে Secret শুধু Base64 text।
- **ফাঁদ: চলমান pod হাতে বদলানো।** পরের rollout সেই পরিবর্তন মুছে দেয়। Manifest বদলান।
- **ফাঁদ: "বেশি আধুনিক" বলে EKS।** Kubernetes-এর দরকার না থাকলে ECS-এ কাজ কম।

## Hands-on lab

Cluster লাগে না, তাই এই ল্যাবে কোনো খরচ নেই। `kubectl` ঐচ্ছিক।

- [ ] দিন 19-র task definition আর এই manifest নিন, যা একই application বর্ণনা করে। এটি `api.yaml` নামে সেভ করুন:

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

- [ ] অন্য ফাইলে মিল থাকা লাইন খুঁজুন: image, CPU, memory, port, variable, health check, কপির সংখ্যা ও IAM role। এর মধ্যে কোনগুলো task definition-এ নেই, কারণ সেগুলো থাকে ECS **service**-এ?
- [ ] Application শোনে **8080**-এ, আর উত্তর দেয় `/health`-এ। Repository-তে আছে শুধু `1.0.0` tag। নিচে তিনটি ভুল পরিবর্তন। প্রতিটির জন্য অনুমান করুন pod-এর status কী হবে, আর user-রা কী টের পাবে:

```yaml
# Change 1
image: 111122223333.dkr.ecr.ap-southeast-2.amazonaws.com/dva-api:1.0.O

# Change 2, in the Service
targetPort: 80

# Change 3
readinessProbe:
  httpGet: { path: /healthz, port: 8080 }
```

- [ ] আপনার উত্তর মিলিয়ে নিন:
  - **পরিবর্তন 1:** tag শেষ হয়েছে শূন্য নয়, ইংরেজি O অক্ষর দিয়ে। নতুন pod দেখায় `ImagePullBackOff`। User-রা কিছু টের পায় না, কারণ পুরোনো pod থেকে যায়।
  - **পরিবর্তন 2:** সব pod ready, কিন্তু port 80-তে কেউ শোনে না। **প্রতিটি** request ব্যর্থ হয়, আর কোনো rollout আপনাকে বাঁচায় না, কারণ Service সঙ্গে সঙ্গে বদলায়।
  - **পরিবর্তন 3:** নতুন pod চলে, কিন্তু কখনো ready হয় না, কারণ application উত্তর দেয় 404। Rollout অপেক্ষা করে, আর user-রা কিছু টের পায় না।
- [ ] প্রতিটি পরিবর্তনের জন্য বলুন, Amazon ECS-এ একই ভুলের লক্ষণ কী হতো। (যেমন: ভুল tag দেয় `CannotPullContainerError`।)
- [ ] ঐচ্ছিক, kind বা Docker Desktop-এর মতো **local** cluster থাকলে: নিজের local image ব্যবহার করুন, `serviceAccountName` ছাড়া manifest apply করুন, পরিবর্তনগুলো করুন, আর এই command দিয়ে দেখুন:

```bash
kubectl rollout status deployment/dva-api --timeout=60s
kubectl get pods
kubectl describe pod -l app=dva-api
kubectl rollout undo deployment/dva-api
```

- [ ] `kubectl delete -f api.yaml` দিয়ে পরিষ্কার করুন।

## Flashcards

- Pod কী? :: Kubernetes-এর সবচেয়ে ছোট unit: একই IP address ভাগ করা এক বা একাধিক container।
- ECS task definition-এর সমতুল্য কী? :: Deployment-এর pod template।
- Desired count-এর সমতুল্য কী? :: `replicas`
- Kubernetes Service কী দেয়? :: বদলাতে থাকা একদল pod-এর জন্য একটি স্থির address।
- Readiness probe ব্যর্থ হলে কী হয়? :: Pod traffic পায় না, কিন্তু আবার চালু করা হয় না।
- Liveness probe ব্যর্থ হলে কী হয়? :: Container আবার চালু করা হয়।
- EKS-এর EC2 node-এ কোন role ECR image pull করে? :: Node role।
- Pod নিজের IAM permission পায় কীভাবে? :: EKS Pod Identity বা IRSA দিয়ে।
- `ImagePullBackOff` মানে কী? :: Image pull করা যাচ্ছে না: ভুল address বা tag, বা permission নেই।
- Crash করা container কেন শেষ হলো, দেখবেন কীভাবে? :: `kubectl logs POD --previous`
- আটকে থাকা rollout কি Kubernetes নিজে roll back করে? :: না। `kubectl rollout undo` চালান।
- ECS-এর বদলে EKS কখন বেছে নেবেন? :: যখন Kubernetes, তার tool বা আগের manifest দরকার।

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

একটি company নিজের data centre-এ Kubernetes manifest দিয়ে application চালায়। তারা যতটা সম্ভব কম বদলে সেগুলো AWS-এ নিতে চায়, আর control plane সামলাতে চায় না।

Company-র কোন service বেছে নেওয়া উচিত?

- A. AWS Fargate-এ Amazon ECS
- B. Container image-সহ AWS Lambda
- C. Amazon EKS
- D. Amazon EC2 instance-এ install করা Kubernetes

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** EKS সাধারণ Kubernetes চালায়, তাই manifest-গুলো কাজ করে, আর control plane চালায় AWS। ECS-এর নিজস্ব task definition লাগে। Lambda-র programming model আলাদা। EC2-তে company-কে নিজেই control plane চালাতে হতো।

</details>

## Question 2

**Domain:** Troubleshooting and Optimization
**Topic:** Image pull

Amazon EKS-এ একটি deployment-এর পরে নতুন pod দেখায় `ImagePullBackOff`। পুরোনো pod এখনো কাজ করে, আর সেগুলো একই Amazon ECR repository-র অন্য একটি tag ব্যবহার করে।

সবচেয়ে সম্ভাব্য (MOST) কারণ কোনটি?

- A. নতুন image tag repository-তে নেই
- B. Node role-এর ECR থেকে pull করার permission নেই
- C. Liveness probe ভুল port ব্যবহার করে
- D. Service-এর selector ভুল

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** পুরোনো pod একই repository থেকে pull করতে পেরেছে, তাই access ঠিক আছে, আর আলাদা শুধু tag। Permission না থাকলে পুরোনো image-ও আসত না। Probe চলে container শুরু হওয়ার পরে। Selector traffic-এ প্রভাব ফেলে, pull-এ নয়।

</details>

## Question 3

**Domain:** Security
**Topic:** Pod permissions

একই EKS node-এ দুটি application চলে। তার মধ্যে শুধু একটি একটি DynamoDB table পড়তে পারবে।

সবচেয়ে নিরাপদ (MOST) সমাধান কোনটি?

- A. Node role-এ DynamoDB permission যোগ করা
- B. প্রথম application-এর জন্য একটি ConfigMap-এ access key রাখা
- C. দুটি application-কে একই service account দেওয়া
- D. EKS Pod Identity দিয়ে প্রথম application-এর service account-এর সঙ্গে একটি IAM role যুক্ত করা

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Role-টি শুধু ওই service account-এর pod-এ প্রযোজ্য, আর credentials অস্থায়ী। Node role-এ দিলে দুটি application-ই table পড়তে পারত। ConfigMap secret-এর জন্য তৈরি নয়, আর key-র মেয়াদ শেষ হয় না। একই service account দুটিকেই একই permission দেয়।

</details>

## Question 4

**Domain:** Troubleshooting and Optimization
**Topic:** Probes

একটি pod-এর database দুই মিনিট পাওয়া যায় না। Kubernetes বারবার সব pod আবার চালু করে, আর স্বাভাবিক হতে database-এর সমস্যার চেয়ে অনেক বেশি সময় লাগে। দুটি probe-ই এমন একটি path call করে, যা database-ও যাচাই করে।

Developer-এর কী বদলানো উচিত?

- A. Replica-র সংখ্যা বাড়ানো
- B. Liveness probe-এ শুধু process যাচাই করা, আর database-এর যাচাই readiness probe-এ রাখা
- C. Readiness probe সরিয়ে ফেলা
- D. Pod-গুলোকে বেশি memory দেওয়া

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** আবার চালু করলে database ঠিক হয় না, তাই liveness-এর শুধু আটকে যাওয়া process খোঁজা উচিত। Database না ফেরা পর্যন্ত readiness traffic দূরে রাখে। বেশি replica থাকলে সেগুলোও সব আবার চালু হতো। Readiness probe না থাকলে user-রা এমন pod-এ পৌঁছাত, যা উত্তর দিতে পারে না। কারণ memory নয়।

</details>

## Question 5

**Domain:** Troubleshooting and Optimization
**Topic:** Ports and health checks

একটি container port 8080-এ শোনে। Amazon ECS-এ target group-এর health check ব্যর্থ হয়, আর task-গুলো বারবার বদলে দেওয়া হয়। Container-এর log-এ কোনো error নেই।

কোন দুটি কারণ সম্ভব? (Select TWO.)

- A. Task-এর security group load balancer থেকে port 8080-এ ঢুকতে দেয় না
- B. Task role-এ Amazon S3-র একটি permission নেই
- C. Repository immutable tag ব্যবহার করে
- D. Service load balancer-কে container port 80-র সঙ্গে যুক্ত করে
- E. Task definition-এর revision খুব বেশি

<details>
<summary>Answer</summary>

**Answer:** A, D

**Explanation:** দুই ক্ষেত্রেই health check কখনো application-এ পৌঁছায় না, তাই তার log খালি থাকে। S3 permission না থাকলে application-এ error দেখা যেত। Immutable tag ও revision-এর সংখ্যা traffic-এ প্রভাব ফেলে না।

</details>
