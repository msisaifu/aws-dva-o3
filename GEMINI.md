# DVA-C03 Study Guide PDF Series

## Master prompt

Act as an AWS Certified Solutions Architect and Developer instructor. Create a clean, comprehensive, print-ready study guide PDF for the AWS Certified Developer - Associate (DVA-C03) exam covering only the topic below. Include:

1. core concepts with clear explanations
2. comparison tables for commonly confused services
3. exam traps & scenario keywords to watch for
4. 5 realistic DVA-C03-style multiple-choice practice questions with detailed answer explanations at the end.

## PDF 1: IAM, STS & AWS CLI/SDK Fundamentals

- **Domain:** Security (26%) & Development with AWS Services (30%)
- **Roadmap:** Days 1–2

**Topics to cover:**

- IAM Users, Groups, Roles, and Policies (Identity-based vs. Resource-based)
- Policy evaluation logic (Explicit Deny > Allow > Implicit Deny)
- AWS STS (`AssumeRole`, temporary credentials, cross-account access)
- AWS SDK credential provider chain & CLI profiles
- Handling SDK pagination, exponential backoff, jitter, and retries

**Include in PDF:** A decision table for policy types, common IAM JSON policy snippets, and exam traps.

## PDF 2: AWS Lambda (Deep Dive)

- **Domain:** Development with AWS Services (30%)
- **Roadmap:** Day 3

**Topics to cover:**

- Execution environment lifecycle (Init, Invoke, Shutdown) & `/tmp` storage
- Memory, CPU scaling, timeout, environment variables, and layers/extensions
- **Invocation models:** Synchronous, Asynchronous (retries, Destinations, DLQs), and Event Source Mapping
- Versioning, aliases, traffic shifting, and concurrency (Reserved vs. Provisioned)
- Cold start mitigation (Provisioned Concurrency, SnapStart)

**Include in PDF:** Invocation type comparison table and error-handling flowcharts.

## PDF 3: Amazon API Gateway

- **Domain:** Development with AWS Services (30%)
- **Roadmap:** Day 4

**Topics to cover:**

- REST API vs. HTTP API vs. WebSocket API
- Endpoint types (Edge-optimized, Regional, Private)
- Stages, stage variables, deployments, and canary releases
- Integration types (Lambda Proxy, AWS Service, HTTP, Mock)
- Authorization (IAM, Lambda Authorizers, Cognito User Pools) & request validation/throttling

**Include in PDF:** REST vs. HTTP comparison table and caching/CORS troubleshooting tips.

## PDF 4: DynamoDB & Amazon S3 for Developers

- **Domain:** Development with AWS Services (30%)
- **Roadmap:** Days 5–6

**Topics to cover:**

- **DynamoDB:** Partition/Sort keys, LSI vs. GSI, strongly vs. eventually consistent reads, RCUs/WCUs calculation formulas, On-Demand vs. Provisioned capacity
- Query vs. Scan, `BatchGetItem`/`BatchWriteItem`, Conditional Writes, Optimistic Locking, TTL, and DynamoDB Streams
- **S3:** Lifecycle rules, versioning, event notifications, CORS configuration, multipart upload, and S3 Select/Transfer Acceleration

**Include in PDF:** Worked RCU/WCU math examples and LSI vs. GSI comparison table.

## PDF 5: Decoupling, Messaging & Orchestration

- **Domain:** Development with AWS Services (30%)
- **Roadmap:** Days 8–9

**Topics to cover:**

- **SQS:** Standard vs. FIFO, visibility timeout, long vs. short polling, DLQs, `ReportBatchItemFailures`
- **SNS:** Topic types, fan-out pattern (SNS → SQS), message filtering
- **EventBridge:** Event buses, rules, schemas, content-based filtering, archives/replays
- **Kinesis & Step Functions:** Data Streams vs. Data Firehose (shards, enhanced fan-out), Standard vs. Express workflows

**Include in PDF:** Side-by-side comparison table (SQS vs. SNS vs. EventBridge vs. Kinesis).

## PDF 6: Containers for Developers (Docker & ECR/ECS)

- **Domain:** Testing and Deployment (22%)
- **Roadmap:** Days 10–11

**Topics to cover:**

- Dockerfile best practices, multi-stage builds, building and tagging images
- **Amazon ECR:** Private vs. public repos, authentication, image scanning, and lifecycle policies
- **ECS & Fargate:** Task definitions, task roles vs. task execution roles, services, and basic deployment strategies

**Include in PDF:** Key CLI commands for ECR login/push and Task Role vs. Execution Role distinction.

## PDF 7: AI-Assisted Development & Managed AI APIs (New in DVA-C03)

- **Domain:** Development with AWS Services (30%)
- **Roadmap:** Days 12–13

**Topics to cover:**

- Using AI-assisted coding tools (e.g., Kiro, Amazon Q) for spec-driven code generation, refactoring, and automated code reviews
- Integrating managed AWS AI services (e.g., Amazon Bedrock APIs) into applications via SDK
- **Scope boundary:** Focus on developer integration patterns (not RAG architecture or advanced prompt engineering)

**Include in PDF:** Practical developer workflows and exam-style scenario cues.

## PDF 8: App Security, Authentication & Encryption

- **Domain:** Security (26%)
- **Roadmap:** Days 15–16

**Topics to cover:**

- **Amazon Cognito:** User Pools (AuthN, JWTs) vs. Identity Pools (AuthZ, temporary AWS credentials)
- **AWS KMS:** Symmetric vs. asymmetric keys, key policies vs. IAM policies, envelope encryption (`GenerateDataKey`), rotation
- Secrets Manager vs. SSM Parameter Store: Rotation, cost, encryption, and dynamic references
- **Presigned URLs & Edge Security:** S3 presigned URLs vs. CloudFront signed URLs/cookies, ACM, and VPC PrivateLink

**Include in PDF:** Secrets Manager vs. Parameter Store table and Cognito flow diagram description.

## PDF 9: Securing AI Services & Agents (New in DVA-C03)

- **Domain:** Security (26%)
- **Roadmap:** Day 17

**Topics to cover:**

- Private connectivity to AI services using VPC endpoints (PrivateLink)
- **Data privacy guarantees:** preventing inputs/outputs from being used for model training
- **Agent & tool-use security:** least-privilege tool authorization, session isolation, human-in-the-loop approvals
- **Monitoring hygiene:** stripping/masking sensitive PII from AI prompt/response logs

**Include in PDF:** Checklist of AI security controls mapped to exam scenarios.

## PDF 10: CI/CD & Infrastructure as Code (IaC)

- **Domain:** Testing and Deployment (22%)
- **Roadmap:** Days 18–19

**Topics to cover:**

- **CodeBuild:** `buildspec.yml` phases, artifacts, caching, environment variables
- **CodeDeploy:** `appspec.yml` (EC2 vs. Lambda/ECS), lifecycle hooks, deployment strategies (AllAtOnce, Rolling, Blue/Green, Canary, Linear), automatic rollbacks
- **CodePipeline:** Stages, actions, artifact stores
- **IaC:** AWS SAM (`template.yaml`, sam build/deploy/local), CloudFormation basics (intrinsic functions, change sets), and AWS CDK concepts

**Include in PDF:** Minimal `buildspec.yml`, `appspec.yml`, and `template.yaml` snippets.

## PDF 11: Testing Strategies & AI-Generated Tests

- **Domain:** Testing and Deployment (22%)
- **Roadmap:** Day 20

**Topics to cover:**

- Unit testing, integration testing, and contract testing for serverless apps
- **Mocking dependencies:** API Gateway Mock Integrations, local testing with AWS SAM CLI
- Using AWS AI tools to generate unit/integration tests and automate regression testing

**Include in PDF:** Testing pyramid for AWS serverless apps and CLI cheat sheet.

## PDF 12: Observability, Tracing & Performance Optimization

- **Domain:** Troubleshooting and Optimization (22%)
- **Roadmap:** Days 22–24

**Topics to cover:**

- **CloudWatch:** Logs, metric filters, custom metrics, alarms, Logs Insights queries
- **AWS X-Ray:** Daemon/SDK, segments vs. subsegments, annotations (indexed) vs. metadata (not indexed), sampling rules
- **Caching & Performance:** DynamoDB Accelerator (DAX), ElastiCache (Redis vs. Memcached), API Gateway caching, connection pooling, and using AI tools to spot bottlenecks

**Include in PDF:** Annotations vs. Metadata table, Redis vs. Memcached comparison, and CloudWatch Insights query examples.
