# AWS Certified Developer – Associate (DVA-C03)

**One-month preparation roadmap**

- **Duration:** 30 days
- **Recommended effort:** 2–3 hours on weekdays and 3–4 hours on weekends
- **Target:** Sit the exam after Day 30, or use Day 30 as the final readiness checkpoint
- **Assumption:** You already know one programming language and basic AWS concepts

## Exam target

This roadmap is for DVA-C03, the current AWS Certified Developer – Associate exam in use from December 1, 2026. AWS describes the exam as testing development, testing, deployment, debugging, and AI-assisted development on AWS.

The exam contains 65 questions: 50 scored and 15 unscored. The time limit is 130 minutes. The passing score is 720 on a 100–1,000 scaled score. There is no penalty for guessing, so every question should be answered.

| Domain | Weight | Study priority |
| --- | ---: | --- |
| Development with AWS Services | 30% | Highest |
| Security | 26% | Highest |
| Testing and Deployment | 22% | High |
| Troubleshooting and Optimization | 22% | High |

DVA-C03 adds explicit coverage of AI-assisted development, managed AWS AI services, AI-service security, container images, container deployment, AI-supported testing, and AI-supported troubleshooting and optimization. Do not prepare only from older DVA-C02 material.

## How to study each day

Use the same four-step routine every study day:

1. Learn for 35–45 minutes. Read the AWS documentation or watch one focused lesson.
2. Build for 60–90 minutes. Complete a small lab with the AWS Console, CLI, SDK, SAM, CDK, or CloudFormation.
3. Recall for 15 minutes. Write five to ten notes from memory. Record incorrect assumptions.
4. Practice for 20–30 minutes. Answer domain-specific questions and explain why each option is correct or incorrect.

Use a separate AWS account or a dedicated training environment. Enable billing alerts. Delete or stop resources after every lab, especially NAT gateways, load balancers, EC2 instances, EKS clusters, and unused Elastic IP addresses.

## Week 1 — Application development with AWS services

> **Goal:** Build and explain a small serverless application using AWS SDKs, Lambda, API Gateway, DynamoDB, S3, and event-driven services.

### Day 1 — Baseline and exam setup

- Read the official DVA-C03 exam guide and task statements.
- Take a 40–65-question diagnostic test without studying first.
- **Create an error log with these columns:** topic, question, your answer, correct answer, reason, follow-up lab.
- Install or verify AWS CLI, one AWS SDK, Docker, AWS SAM CLI, and Git.
- Create a study repository for notes and lab code.

> **Checkpoint:** You can explain the difference between an AWS service feature, an API operation, an SDK call, and an IAM permission.

### Day 2 — AWS SDKs, CLI, and application configuration

**Study:**

- SDK client versus resource abstractions.
- Regions, credentials, profiles, environment variables, and default credential provider chains.
- Pagination, retries, exponential backoff, timeouts, and serialization/deserialization.
- Environment variables, AWS Systems Manager Parameter Store, and AWS AppConfig.

**Lab:**

- Write a small Python, JavaScript, or Java application that lists S3 objects and writes metadata to DynamoDB.
- Run it locally with an IAM role or least-privilege user permissions.

### Day 3 — AWS Lambda fundamentals

**Study:**

- Handler structure, runtime, layers, environment variables, versions, aliases, and concurrency.
- **Invocation types:** synchronous, asynchronous, and event source mapping.
- Timeouts, memory, ephemeral storage, execution role, and dead-letter handling.
- Lambda integration with S3, API Gateway, SQS, SNS, and EventBridge.

**Lab:**

- Create a Lambda function that receives an event, validates input, logs a request ID, and returns a structured response.
- Test it with the CLI and CloudWatch Logs.

### Day 4 — API Gateway and serverless APIs

**Study:**

- REST APIs, HTTP APIs, stages, stage variables, deployments, throttling, authorizers, CORS, mapping, and integration errors.
- Lambda proxy integration and common 4xx versus 5xx causes.
- Custom domains, certificates, and API caching at a conceptual level.

**Lab:**

- Build a CRUD API with API Gateway, Lambda, and DynamoDB.
- Add request validation, a consistent error response, and one protected route.

### Day 5 — DynamoDB

**Study:**

- Partition key and sort key design.
- Query versus Scan.
- Key condition expressions and filter expressions.
- GSIs and LSIs.
- Strongly consistent versus eventually consistent reads.
- Conditional writes, optimistic locking, TTL, pagination, transactions, streams, and capacity modes.

**Lab:**

- Add a GSI to your CRUD API.
- Implement a conditional update and handle `ConditionalCheckFailedException`.
- Test pagination and explain why a Scan is usually a poor replacement for a Query.

### Day 6 — S3 and event-driven integration

**Study:**

- Object keys, metadata, storage classes, versioning, lifecycle rules, encryption, multipart upload, and presigned URLs.
- SQS visibility timeout, long polling, dead-letter queues, message retention, and FIFO behavior.
- SNS fan-out, EventBridge event patterns, retries, and event buses.

**Lab:**

- Upload an object to S3.
- Trigger a Lambda function that sends a message to SQS.
- Add a dead-letter queue and generate a presigned URL with a short expiration.

### Day 7 — Week 1 review and mini-project

Build a small serverless task or notes application with:

- API Gateway
- Lambda
- DynamoDB
- S3 for attachments
- SQS for asynchronous processing
- CloudWatch Logs
- IAM roles with least privilege

Then complete 50 practice questions. Review every missed question. Do not move on until you can explain the request path and failure path for your application.

> **Week 1 target:** At least 65% on development questions and a working serverless mini-project.

## Week 2 — Security and secure application design

> **Goal:** Secure code, identities, data, APIs, secrets, and AI-service integrations.

### Day 8 — IAM for developers

**Study:**

- Users, groups, roles, policies, and trust policies.
- Identity-based versus resource-based policies.
- Explicit deny, permissions boundaries, and policy evaluation logic.
- STS, role assumption, temporary credentials, and cross-account access.
- IAM roles for Lambda, ECS tasks, and CI/CD services.

**Lab:**

- Replace broad permissions in Week 1 with least-privilege permissions.
- Use IAM Policy Simulator or policy validation to test access.
- Assume a role with the CLI and inspect the caller identity.

### Day 9 — Cognito, API authorization, and secure access

**Study:**

- Cognito user pools and identity pools.
- API Gateway IAM authorization, Cognito authorization, and Lambda authorizers.
- STS temporary credentials.
- Presigned S3 and CloudFront URLs.
- WAF concepts and common web request protections.

**Lab:**

- Protect one API route.
- Configure a time-limited S3 presigned URL.
- Document which identity is authorized at each step.

### Day 10 — Encryption and key management

**Study:**

- Encryption at rest versus encryption in transit.
- AWS KMS keys, key policies, grants, envelope encryption, and rotation.
- S3, DynamoDB, EBS, RDS, Secrets Manager, and CloudWatch encryption concepts.
- ACM certificates and TLS termination.

**Lab:**

- Encrypt an S3 bucket with a customer-managed KMS key.
- Store an application secret in Secrets Manager.
- Give Lambda permission to read only that secret and decrypt only the required key.

### Day 11 — Secrets, sensitive data, and logging

**Study:**

- Secrets Manager versus Parameter Store.
- Avoiding secrets in source code, environment files, AMIs, and logs.
- CloudTrail, CloudWatch Logs, log retention, metric filters, and sensitive-data exposure.
- Input validation, output encoding, and dependency scanning.

**Lab:**

- Remove a deliberately hard-coded secret from the application.
- Add structured logging with request IDs.
- Configure a retention period and a metric filter for application errors.

### Day 12 — VPC and private connectivity for developers

**Study:**

- Public and private subnets, route tables, security groups, and network ACLs.
- Lambda in a VPC and the effect on internet access.
- VPC endpoints and AWS PrivateLink.
- Connectivity patterns for S3, DynamoDB, Secrets Manager, and AI services.

**Lab:**

- Draw the network path for a Lambda function accessing DynamoDB, S3, and Secrets Manager.
- Explain when a VPC endpoint is preferable to routing traffic through a public endpoint.

### Day 13 — DVA-C03 AI-service security

**Study:**

- Requesting and managing access to AI services such as Amazon Bedrock.
- Private connectivity and data privacy controls.
- Protecting prompts and outputs from sensitive-data leakage.
- PII/PHI redaction, content filtering, denied topics, and prompt-injection protection.
- Tool-use authorization, session isolation, human approval for sensitive actions, and log protection.

**Lab:**

- Create a small application that calls an approved managed AI service or use a documented mock if the service is unavailable.
- Define what data may be sent, what must be redacted, which IAM role is used, and what should never be written to logs.
- **Write a threat table with columns:** threat, control, AWS service or implementation, residual risk.

### Day 14 — Week 2 security review

- Complete 50 security questions.
- Review all IAM, encryption, secrets, VPC, presigned URL, and AI-security mistakes.
- Rebuild one security lab from memory.
- Create a one-page comparison sheet for IAM roles, resource policies, KMS key policies, security groups, and WAF.

> **Week 2 target:** At least 70% on security questions and the ability to identify the least-privilege solution quickly.

## Week 3 — Testing, CI/CD, containers, and deployment

> **Goal:** Test and deploy applications with AWS-native tools, IaC, containers, and rollback strategies.

### Day 15 — Testing AWS applications

**Study:**

- Unit, integration, end-to-end, load, and contract testing.
- Mocking AWS services.
- Test events for Lambda.
- SAM local testing and local API invocation.
- Test isolation, deterministic tests, and test data cleanup.

**Lab:**

- Add unit tests for your Lambda handler.
- Add an integration test that exercises DynamoDB or a local mock.
- Run the tests locally and record coverage.

### Day 16 — AWS SAM, CloudFormation, and CDK

**Study:**

- Templates, parameters, mappings, outputs, conditions, dependencies, and change sets.
- SAM transforms and deployment commands.
- CDK stacks, constructs, synthesis, bootstrap, and diff.
- Drift, rollback, and safe update behavior.

**Lab:**

- Convert the Week 1 application into a SAM or CDK project.
- Deploy it to a development environment.
- Make a safe change and inspect the change set or CDK diff before deployment.

### Day 17 — CodeCommit alternatives, CodeBuild, and artifact management

**Study:**

- Source, build, artifact, and deployment stages.
- `buildspec.yml`, environment variables, build artifacts, caching, and test reports.
- CodeArtifact repositories and dependency management.
- Build permissions and secret injection.

**Lab:**

- Create a build specification that installs dependencies, runs tests, packages the application, and publishes an artifact.
- Add a failing test and verify the build stops.

### Day 18 — CodePipeline and CodeDeploy

**Study:**

- Pipeline stages, approvals, artifacts, execution history, and failure handling.
- Lambda deployment with canary or linear traffic shifting.
- Blue/green and rolling deployment concepts.
- AppSpec files, deployment hooks, alarms, and automatic rollback.

**Lab:**

- Build a pipeline for the SAM application.
- Add a manual approval or a simulated approval step.
- Configure a CloudWatch alarm as a rollback signal.

### Day 19 — Containers, ECR, ECS, and Fargate

**Study:**

- Dockerfile layers, image tags, registries, vulnerability scanning, and lifecycle policies.
- ECR authentication and image push/pull.
- ECS task definitions, task roles, execution roles, services, desired count, health checks, and rolling updates.
- Fargate launch type and common deployment failures.

**Lab:**

- Containerize a small API.
- Push the image to ECR with an immutable version tag.
- Deploy it to ECS Fargate or analyze a provided task definition if account limits prevent deployment.

### Day 20 — EKS awareness and deployment troubleshooting

**Study:**

- Pods, deployments, services, manifests, task-to-container concepts, and when EKS differs from ECS.
- ECR-to-ECS/EKS image access.
- Health checks, readiness, environment configuration, and rollout behavior.

**Lab:**

- Read and explain an ECS task definition and a basic EKS deployment manifest.
- Troubleshoot one deliberately broken image tag, port mapping, or health check.

### Day 21 — Week 3 deployment review

- Complete 50 testing and deployment questions.
- Run a timed 65-question mixed practice test in 130 minutes.
- Categorize every missed question as knowledge, wording, calculation, or time-management error.
- Rebuild your IaC deployment without following a tutorial.

> **Week 3 target:** At least 70% on testing and deployment questions and 70% or better on the first full timed test.

## Week 4 — Troubleshooting, optimization, and exam readiness

> **Goal:** Diagnose failures quickly, optimize applications, and reach stable practice scores.

### Day 22 — Observability and distributed tracing

**Study:**

- CloudWatch metrics, logs, alarms, dashboards, and Logs Insights.
- Structured logging and correlation IDs.
- AWS X-Ray traces, segments, subsegments, annotations, and sampling.
- API Gateway, Lambda, ECS, and database observability.

**Lab:**

- Add correlation IDs to the application.
- Create a dashboard with latency, error count, throttles, and invocation metrics.
- Query logs for failed requests and trace one request path.

### Day 23 — Lambda and API performance

**Study:**

- Cold starts, memory sizing, timeout selection, concurrency, reserved concurrency, and provisioned concurrency.
- Connection reuse, package size, layers, initialization code, and asynchronous processing.
- API Gateway throttling, caching, payload size, and integration timeout.

**Lab:**

- Benchmark a Lambda function with different memory settings.
- Identify one bottleneck using logs or metrics.
- Explain whether the correct fix is code optimization, memory adjustment, concurrency control, caching, or queueing.

### Day 24 — DynamoDB, SQS, and event-driven troubleshooting

**Study:**

- Hot partitions, throttling, inefficient scans, missing indexes, and conditional-write failures.
- SQS visibility timeout, duplicate delivery, idempotency, poison messages, and DLQs.
- SNS delivery failures and EventBridge retry behavior.

**Lab:**

- Create a duplicate message scenario and make the consumer idempotent.
- Inspect a failed message in a DLQ.
- Diagnose a DynamoDB query with a missing or incorrect key condition.

### Day 25 — Deployment and production incident scenarios

Practice diagnosing scenarios involving:

- `AccessDenied` from Lambda or ECS.
- Lambda timeout or throttling.
- API Gateway 403, 429, and 5xx responses.
- S3 `AccessDenied`, KMS denial, and incorrect bucket policy.
- ECS task stopped, image pull failure, or unhealthy target.
- CodePipeline or CodeDeploy rollback.
- CloudFormation stack rollback or drift.

For every scenario, use this sequence:

1. Identify the failing component.
2. Check the relevant metric, log, event, or policy.
3. State the most likely root cause.
4. Choose the smallest safe fix.
5. State how you would verify the fix.

### Day 26 — AI-assisted development and optimization

**Study:**

- AI code generation, code review, completion, refactoring, and security scanning.
- AI-generated tests and regression workflows.
- AI-supported deployment approvals and post-deployment validation.
- AI-assisted error analysis and optimization suggestions.
- The difference between using an AI tool effectively and designing an AI platform or RAG architecture, which is outside the stated target scope.

**Lab:**

- Use an approved coding assistant or a documented mock workflow to generate a test, review the output, and run the test.
- Record how you verified the generated code, handled secrets, checked dependencies, and avoided accepting unsafe changes automatically.

### Day 27 — Full practice exam 2

- Sit a full 65-question exam in 130 minutes.
- Aim for at least 75%.
- Review every incorrect answer and every guessed answer.
- Update a final weak-topic list with no more than ten items.

Do not spend the day watching unrelated courses. Review only the topics shown by your errors.

### Day 28 — Targeted repair day

Spend the day on your three weakest topics. Choose one lab and one question set for each topic.

**Examples:**

- **Weak DynamoDB:** rebuild indexes, conditional writes, queries, and capacity reasoning.
- **Weak IAM:** solve policy evaluation and role-trust scenarios.
- **Weak deployment:** deploy and roll back a Lambda or container release.
- **Weak troubleshooting:** use CloudWatch Logs Insights and X-Ray to find a failure.
- **Weak AI security:** create a control matrix for access, privacy, filtering, agent actions, and logs.

### Day 29 — Final simulation and exam strategy

- Sit a final full practice exam under exact timing.
- Target 80% or higher across two reputable practice exams.
- Confirm that no domain is below 70%.
- Review only your error log, service comparison sheet, and command/API notes.

**Exam strategy:**

- Use the first pass for direct questions.
- Mark questions that require lengthy comparison.
- Eliminate options that violate least privilege, durability, idempotency, or managed-service best practices.
- Leave time to answer every question.
- Read words such as least operational overhead, most secure, most cost-effective, near real time, and without changing application code carefully.

### Day 30 — Light review and readiness decision

- Review service limits, common error causes, IAM policy logic, DynamoDB operations, Lambda behavior, deployment strategies, and AI-service security.
- Do not attempt a new large course or difficult lab.
- Confirm exam ID, location or online-proctoring setup, identification, and appointment time.
- Stop heavy study at least six hours before the exam.

Take the exam when all of these are true:

- You score at least 80% on two timed practice exams.
- You can explain every item in your error log.
- You can build or deploy a small Lambda/API/DynamoDB application without a tutorial.
- You can troubleshoot IAM, Lambda, API Gateway, DynamoDB, SQS, S3, ECS, and CI/CD scenarios.
- You can answer DVA-C03 AI development and AI-security questions without relying on DVA-C02-only material.

## High-value service focus

Prioritize these services and concepts before spending time on less frequently used services:

- **Development:** Lambda, API Gateway, DynamoDB, S3, SQS, SNS, EventBridge, Step Functions, AWS SDKs, CLI
- **Security:** IAM, STS, KMS, Secrets Manager, Cognito, ACM, WAF, VPC endpoints, presigned URLs
- **Testing and deployment:** SAM, CloudFormation, CDK, CodeBuild, CodeDeploy, CodePipeline, ECR, ECS, Fargate
- **Troubleshooting:** CloudWatch, CloudWatch Logs, Logs Insights, X-Ray, Lambda performance, DynamoDB throttling, SQS DLQs
- **DVA-C03 additions:** Amazon Bedrock, Bedrock AgentCore, Kiro, AI-assisted coding and testing, AI-service data privacy, filtering, prompt-injection protection, agent authorization, and protected logs

## Recommended final study artifacts

Create these five artifacts during the month:

1. **Error log:** Every missed or guessed practice question with the reason.
2. **Service comparison sheet:** Similar services and when to choose each one.
3. **Architecture diagram:** Your serverless application, including identity, data flow, events, logs, and failure handling.
4. **Troubleshooting runbook:** Symptom, evidence to check, likely cause, fix, and verification.
5. **One-page DVA-C03 delta sheet:** AI development, AI security, containers, testing automation, and optimization additions.
