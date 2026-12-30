# Day 23: Lambda and API performance

## Question 1

**Domain:** Troubleshooting and Optimization
**Topic:** Reading the REPORT line
**Day:** 23

A Lambda function parses large files and is slower than expected. Its log contains lines like this one:

```text
REPORT RequestId: 8f1c... Duration: 9120.33 ms Billed Duration: 9121 ms Memory Size: 512 MB Max Memory Used: 509 MB
```

What does this line suggest?

- A. The function had a cold start, so it needs provisioned concurrency
- B. The function was throttled, so it needs reserved concurrency
- C. The function has almost no memory left, so it needs more
- D. The function reached its timeout, so it needs a longer one

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** `Max Memory Used` is almost equal to `Memory Size`, so the function works at its memory limit. More memory also brings more CPU for the parsing. A cold start would show `Init Duration` in the line. A throttled request never runs, so it has no `REPORT` line. A timeout would be reported as one, and nothing here points to it.

</details>

## Question 2

**Domain:** Troubleshooting and Optimization
**Topic:** Concurrency calculation
**Day:** 23

A Lambda function receives a steady 320 requests per second. The average duration is 250 ms.

About how many execution environments does it need at the same time?

- A. 80
- B. 128
- C. 320
- D. 1,280

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Concurrency is requests per second multiplied by the average duration in seconds: 320 x 0.25 = 80. Dividing by the duration gives 1,280, which is the wrong direction. The value 320 would be right only for a duration of one second, and 128 would need an average of 400 ms.

</details>

## Question 3

**Domain:** Troubleshooting and Optimization
**Topic:** API throttling
**Day:** 23

A company has a test API and a production API in the same account and Region. During a load test of the test API, clients of the production API receive 429 responses. The backends of both APIs are healthy.

What should the team do to protect the production API?

- A. Raise the reserved concurrency of the production API's functions
- B. Turn on the API cache for the test stage, so that fewer requests are counted
- C. Raise the integration timeout of the production API, so that requests can wait
- D. Set lower throttling limits on the stage of the test API

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** All APIs of an account share one request limit in a Region, and the load test used it up. A stage limit stops the test before it takes the whole share. Reserved concurrency protects functions, but these requests are rejected before they reach a function. A cache answers requests without the backend, but they still count as requests to the API. Throttled requests are refused at once and never wait for an integration.

</details>

## Question 4

**Domain:** Troubleshooting and Optimization
**Topic:** Reserved concurrency
**Day:** 23

A new version of a Lambda function writes wrong values to a database. It is triggered by several event sources. The team needs a few hours to find the error, and wants to stop all executions immediately, without removing any trigger or configuration.

What should the team do?

- A. Set the function's timeout to 1 second
- B. Set the function's reserved concurrency to 0
- C. Set the function's provisioned concurrency to 0
- D. Set the function's memory to the smallest value of 128 MB

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** With reserved concurrency of 0, every invocation is throttled, so nothing runs until the setting is changed back. A short timeout still lets the function start, and it can write wrong values in that second. Without provisioned concurrency, normal environments handle the requests. A small memory size makes the function slower but doesn't stop it.

</details>

## Question 5

**Domain:** Troubleshooting and Optimization
**Topic:** Timeouts of SDK calls
**Day:** 23

A Lambda function has a timeout of 10 seconds and calls a partner's API. When the partner doesn't answer, the invocation ends with "Task timed out after 10.00 seconds". The function's own error message never appears in the log, and callers get no useful response.

What is the BEST change?

- A. Set the timeout of the partner call to about 4 seconds, and handle the error in the code
- B. Set the function's timeout to 30 minutes, so that the partner always has time to answer
- C. Set provisioned concurrency for the function, so that the partner call starts sooner
- D. Set the log group's retention period to a longer time, so that no message is lost

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** If the call gives up before the function's timeout, the code still has time to log the error and return a proper response. A very long function timeout hides the problem and costs money while it waits. Provisioned concurrency removes cold starts but doesn't make the partner answer. The message was never written, so retention can't keep it.

</details>

## Question 6

**Domain:** Troubleshooting and Optimization
**Topic:** Choosing memory
**Day:** 23

A team measures a Lambda function with different memory settings. Lambda charges for memory multiplied by time.

| Memory | Billed duration |
| --- | --- |
| 256 MB | 8.8 s |
| 512 MB | 4.2 s |
| 1,024 MB | 1.8 s |
| 2,048 MB | 1.2 s |

Which setting has the LOWEST compute cost for each invocation?

- A. 256 MB
- B. 512 MB
- C. 1,024 MB
- D. 2,048 MB

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The cost follows the GB-seconds: 0.25 x 8.8 = 2.2, 0.5 x 4.2 = 2.1, 1 x 1.8 = 1.8 and 2 x 1.2 = 2.4. So 1,024 MB is the cheapest. The smallest memory size runs so long that it costs more. The largest is the fastest, but the time no longer falls as quickly as the memory grows.

</details>

## Question 7

**Domain:** Troubleshooting and Optimization
**Topic:** Waiting for dependencies
**Day:** 23

A Lambda function calls three independent services one after the other. Each call takes about 600 ms. One of them returns exchange rates that change once a day. Raising the memory from 512 MB to 2,048 MB didn't change the duration.

Which TWO changes shorten the duration? (Select TWO.)

- A. Raise the memory to 10,240 MB
- B. Send the independent calls in parallel
- C. Set reserved concurrency for the function
- D. Keep the exchange rates in memory outside the handler for some hours
- E. Move the code that makes the calls to a Lambda layer

<details>
<summary>Answer</summary>

**Answer:** B, D

**Explanation:** The function waits, so it gets faster only when it waits less. Parallel calls take about as long as the slowest one, and a cached value removes a call for warm environments. More memory gives more CPU, which the measurement shows isn't the problem. Reserved concurrency sets a share of the capacity. A layer changes the packaging of the code, not its waiting time.

</details>

## Question 8

**Domain:** Troubleshooting and Optimization
**Topic:** Cold starts in metrics
**Day:** 23

Some users of an API wait about four seconds. The `Duration` metric of the Lambda function behind it never goes above 300 ms, even at `p100`. The API has no authoriser.

What is the MOST likely explanation?

- A. The `Duration` metric is sampled, so it leaves out most of the slow requests
- B. The function returns an error for these users, and errors have no duration
- C. The slow requests are throttled, and `Duration` shows their time in the queue
- D. These requests had a cold start, which the `Duration` metric doesn't include

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** `Duration` measures only the handler, while a user also waits for the new environment to start. The `Init Duration` in the `REPORT` lines would confirm this. The metric isn't sampled, unlike X-Ray traces. An invocation that ends with an error has a duration too. A throttled synchronous request is refused with 429 and doesn't wait in a queue.

</details>

## Question 9

**Domain:** Troubleshooting and Optimization
**Topic:** API Gateway cache
**Day:** 23

A developer turns on the cache for the method `GET /products` of a REST API. The method returns texts in the language of the query parameter `lang`. Since then, users who ask for `?lang=bn` sometimes get English texts.

What should the developer do?

- A. Add the query parameter `lang` to the cache key of the method
- B. Reduce the cache's time to live from 300 seconds to 60 seconds
- C. Choose a larger cache size, so that both languages fit into it
- D. Return the header `Content-Language` from the function for each language

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The cache key must contain everything that changes the answer. Without `lang`, the first stored answer is returned for every language. A shorter time to live only makes the mistake shorter. The size of the cache isn't the problem, because the languages share one entry. The cached answer is returned before the function runs, so the header `Content-Language` changes nothing.

</details>

## Question 10

**Domain:** Troubleshooting and Optimization
**Topic:** Skipping the cache
**Day:** 23

A REST API has a cache with a time to live of 10 minutes. During an incident, the team sees that one client sends each request with the header `Cache-Control: max-age=0`, and that all its requests reach the backend.

How can the team keep the cache effective for this client?

- A. Raise the time to live of the cache to its maximum of 3,600 seconds
- B. Require authorisation for cache invalidation in the stage's settings
- C. Add the `Cache-Control` header to the cache key of the method
- D. Change the endpoint type of the API from Regional to edge-optimised

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** `Cache-Control: max-age=0` asks API Gateway for a fresh answer, and by requiring permission the team decides who may do that. A longer time to live doesn't matter for a request that skips the cache. With `Cache-Control` in the cache key, answers are stored for each header value, but the client could still skip them. The endpoint type changes how requests reach the Region, not the rules of this cache.

</details>

## Question 11

**Domain:** Troubleshooting and Optimization
**Topic:** Payload limits
**Day:** 23

A client sends PDF files to a REST API with a Lambda proxy integration. Files of 2 MB work. A file of 8 MB fails before the function's code runs, although the documentation gives API Gateway's payload limit as 10 MB.

What is the cause, and what should the developer do?

- A. API Gateway's stage limit was exceeded; request a higher burst limit
- B. The function has too little `/tmp` storage; raise the ephemeral storage to 10,240 MB
- C. The function's timeout is too short for the upload; raise it above 29 seconds
- D. A synchronous Lambda request can hold 6 MB; upload through a presigned S3 URL

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** API Gateway accepts up to 10 MB, but the synchronous call to Lambda has its own, smaller limit of 6 MB. With a presigned URL, the file goes straight to S3 and passes neither limit. A burst limit concerns the number of requests and leads to 429. The code never ran, so neither its `/tmp` storage nor its timeout can be the cause.

</details>

## Question 12

**Domain:** Troubleshooting and Optimization
**Topic:** Asynchronous throttling
**Day:** 23

An Amazon S3 bucket invokes a Lambda function for each new file. During a large import, the function's `Throttles` metric rises for about 20 minutes. The team fears that files were lost.

What happens to the throttled events?

- A. S3 receives a 429 response, and the event for the file is lost
- B. Lambda keeps the events, and tries them again for up to 6 hours
- C. The events return to the bucket, and S3 sends them again after 24 hours
- D. Lambda sends the events to the `$LATEST` version, which has no limit

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** S3 invokes the function asynchronously, so Lambda has already accepted the event and holds it in its own queue. It retries throttled events for up to 6 hours, far longer than this peak. A 429 response goes to synchronous callers. A bucket doesn't store events. The version `$LATEST` shares the same concurrency limits as every other version.

</details>

## Question 13

**Domain:** Troubleshooting and Optimization
**Topic:** Provisioned concurrency
**Day:** 23

The alias `prod` of a Lambda function has provisioned concurrency of 50. On most days, latency is low. On some evenings, about 80 requests run at the same time, and a part of them takes three seconds longer. There are no throttled requests.

What is the cause?

- A. Provisioned concurrency is also an upper limit, so 30 requests wait for a free environment
- B. Provisioned concurrency works only for the version `$LATEST`, and not for an alias
- C. Requests above 50 use normal environments, and those start cold
- D. Reserved concurrency is missing, and without it provisioned environments are stopped in the evening

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Provisioned concurrency keeps 50 environments ready, and additional requests use normal ones with a cold start. It isn't a limit, so nothing waits. It can be set only on a version or an alias, not on `$LATEST`. Reserved concurrency isn't required for it. Application Auto Scaling can raise the number before the evening.

</details>

## Question 14

**Domain:** Troubleshooting and Optimization
**Topic:** SnapStart
**Day:** 23

A Java function has a cold start of six seconds. A developer turns on SnapStart for published versions and deploys the function. An API calls it through the function's ARN without a version or an alias. The cold starts are still six seconds long.

What should the developer do?

- A. Publish a version, and let the API call it through an alias
- B. Turn on provisioned concurrency for the same version as well
- C. Change the runtime to Node.js, because SnapStart doesn't support Java
- D. Raise the function's timeout, so that the snapshot can be completed

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** An ARN without a version or an alias means `$LATEST`, and SnapStart works only for published versions. SnapStart and provisioned concurrency can't be used together on the same version. Java 11 and later are supported, while Node.js isn't. The snapshot is created when a version is published, so the function's timeout for requests isn't the reason.

</details>

## Question 15

**Domain:** Troubleshooting and Optimization
**Topic:** SnapStart
**Day:** 23

A Python function creates a value for its cache files when it starts:

```python
import uuid

INSTANCE_ID = str(uuid.uuid4())


def handler(event, context):
    return save_report(event, prefix=INSTANCE_ID)
```

After SnapStart is turned on, different environments use the same `INSTANCE_ID` and overwrite each other's reports.

What should the developer do?

- A. Move `INSTANCE_ID` to an environment variable of the published version
- B. Set reserved concurrency to a value above the number of reports
- C. Put the `uuid` module in a Lambda layer, so that it loads later
- D. Create the value after the restore, for example in the handler

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** With SnapStart, the code outside the handler runs once, and many environments start from that snapshot with the same `INSTANCE_ID`. A value created after the restore is different each time. An environment variable is the same for every environment. More concurrency means more environments with the same value. A layer changes where the `uuid` module comes from, not when the value is created.

</details>

## Question 16

**Domain:** Troubleshooting and Optimization
**Topic:** Cold start without extra services
**Day:** 23

A Node.js Lambda function has an `Init Duration` of 1.8 seconds. Its package contains test tools, documentation and the complete source of several libraries. The team wants shorter cold starts without paying for environments that are kept ready.

Which TWO steps should the team take? (Select TWO.)

- A. Turn on SnapStart for a published version of the function
- B. Remove unused packages, and bundle only the code that runs
- C. Move all libraries from the package to three Lambda layers
- D. Import only the SDK clients that the function uses, not whole libraries
- E. Set reserved concurrency to the number of expected users

<details>
<summary>Answer</summary>

**Answer:** B, D

**Explanation:** Less code to load and fewer imports make the start itself shorter, and cost nothing. SnapStart supports Java, Python and .NET, but not Node.js. Code in layers must be loaded too, so the function doesn't become smaller. Reserved concurrency guarantees a share of the capacity, and its environments still start cold.

</details>

## Question 17

**Domain:** Troubleshooting and Optimization
**Topic:** Reserved concurrency
**Day:** 23

An account has a concurrency limit of 1,000 in a Region. Its functions already have a total of 750 reserved. A developer runs this command, and it is refused:

```bash
aws lambda put-function-concurrency --function-name orders \
  --reserved-concurrent-executions 200
```

What is the highest value that would be accepted without a higher account limit?

- A. 50
- B. 100
- C. 150
- D. 199

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** At least 100 of the account's concurrency must stay unreserved, so 900 can be reserved in total. With 750 already taken, 150 remain. The value 199 would leave only 51 unreserved. The values 100 and 50 would be accepted, but they aren't the highest possible.

</details>

## Question 18

**Domain:** Troubleshooting and Optimization
**Topic:** Connection pools
**Day:** 23

A Lambda function creates a connection pool outside its handler:

```python
pool = create_pool(host=DB_HOST, min_size=10, max_size=10)


def handler(event, context):
    with pool.connection() as connection:
        return load_order(connection, event["orderId"])
```

At peak time, 60 environments run, and the database reports almost 600 connections. The team wants a much lower number without adding a service.

What should the team change?

- A. Create the pool in the handler, and leave it open after each request
- B. Reduce the size of the pool to one connection
- C. Raise the function's memory, so that a pool can serve more requests at once
- D. Raise the size of the pool to 60, so that all environments can share it

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** An environment normally handles one request at a time, so it uses one connection, and the other nine are idle. With a pool size of one, 60 environments open about 60 connections. A new pool for each request opens even more. More memory doesn't let an environment handle several requests at once. Environments can't share a pool, so a larger one multiplies the connections.

</details>

## Question 19

**Domain:** Troubleshooting and Optimization
**Topic:** SQS and concurrency settings
**Day:** 23

A Lambda function reads from an SQS queue with these settings:

```yaml
ReservedConcurrentExecutions: 5
Events:
  Orders:
    Type: SQS
    Properties:
      Queue: !GetAtt OrdersQueue.Arn
      ScalingConfig:
        MaximumConcurrency: 40
```

Under load, `Throttles` rises, and good messages end up in the dead-letter queue without ever being processed. The database behind the function can handle 40 parallel calls.

What should the developer do?

- A. Set `MaximumConcurrency` to 100, so that messages leave the queue sooner
- B. Shorten the queue's visibility timeout, so that throttled messages return sooner
- C. Set `maxReceiveCount` to 1, so that a message isn't received many times
- D. Raise `ReservedConcurrentExecutions` to at least 40

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** The event source may start 40 parallel calls, but the function may run only 5, so the rest is throttled and each attempt counts as a receive. The reserved value must not be lower than `MaximumConcurrency`. A higher `MaximumConcurrency` causes even more throttling. A shorter visibility timeout and a `maxReceiveCount` of 1 both send good messages to the dead-letter queue sooner.

</details>

## Question 20

**Domain:** Troubleshooting and Optimization
**Topic:** Layers and package size
**Day:** 23

A Lambda function's .zip package has an unzipped size of 270 MB, and the deployment is refused. A developer moves libraries of 120 MB to a layer and attaches the layer to the function. The deployment is still refused. All the libraries are needed.

What should the developer do?

- A. Deploy the function as a container image
- B. Divide the libraries among five layers instead of one
- C. Raise the function's ephemeral storage to 1,024 MB
- D. Upload the .zip package from an S3 bucket in the same Region

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The function and all its layers together may have at most 250 MB unzipped, so moving code to layers doesn't change the total. A container image can be much larger. Five layers have the same total as one. Ephemeral storage is for temporary files at run time. An upload from S3 helps with large .zip files, but the unzipped limit stays.

</details>

## Question 21

**Domain:** Development with AWS Services
**Topic:** Lambda layers
**Day:** 3

A Lambda function uses five layers: logging, database driver, image tools, currency tables and an HTTP library. A developer wants to attach a sixth small layer with shared validation code, but Lambda refuses the change. The total size is far below the limit.

What should the developer do?

- A. Combine two of the existing layers into one, and then attach the new layer
- B. Raise the function's memory, because each layer needs its own share of it
- C. Publish a new version of the function, because `$LATEST` allows only five layers
- D. Attach the sixth layer to the function's alias instead of the function

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** A function can have up to 5 layers, so one place must be made free, for example by combining two of them. The number of layers doesn't depend on the memory. The same limit applies to `$LATEST` and to published versions. An alias only points to a version and has no layers of its own.

</details>

## Question 22

**Domain:** Development with AWS Services
**Topic:** Mapping templates
**Day:** 4

A company wants to offer a REST API with simple JSON requests. The HTTP backend behind it expects a different JSON structure and can't be changed. The team doesn't want to run any code of its own between the API and the backend.

What should the developer use?

- A. A request validator with a JSON schema that describes the backend's structure
- B. A non-proxy integration with a mapping template that reshapes the request
- C. A Lambda proxy integration with a function that calls the backend
- D. A stage variable that contains the structure for the backend

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** With a non-proxy integration, API Gateway itself can reshape requests and responses through mapping templates. A request validator only accepts or rejects a request, and doesn't change it. A Lambda function could translate the format, but it's code that the team would have to run. A stage variable holds a simple setting, such as an address or an alias name.

</details>

## Question 23

**Domain:** Development with AWS Services
**Topic:** S3 storage classes
**Day:** 6

An application stores design files in Amazon S3. Some files are opened every day for years, while others are never opened again. Nobody can predict which ones. The files must always be available immediately, and the team wants lower storage costs without analysing the access itself.

Which solution fits BEST?

- A. Move all files to S3 One Zone-IA after 30 days with a lifecycle rule
- B. Move all files to a Glacier class for archives after 90 days
- C. Keep all files in S3 Standard, and compress them with a Lambda function
- D. Store the files in S3 Intelligent-Tiering

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** S3 Intelligent-Tiering is made for unknown or changing access, and moves each object by its actual use. One Zone-IA is for infrequent access to data that can be created again, and neither is true here. Some archive classes need up to hours to return a file. S3 Standard keeps the full price for files that nobody opens, and compression is code to maintain.

</details>

## Question 24

**Domain:** Security
**Topic:** DDoS protection
**Day:** 9

A company runs a public website behind Amazon CloudFront. A manager asks what must be bought to get basic protection against common network-level denial-of-service (DDoS) attacks.

What is the correct answer?

- A. An AWS WAF rate-based rule must be attached to each server
- B. A security group must be attached to the distribution, with rules for known attackers
- C. Nothing, because AWS Shield Standard is active automatically at no charge
- D. An AWS KMS key must be created, so that attackers can't read the traffic

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** AWS Shield Standard protects against common denial-of-service attacks, is free and needs no setup. AWS WAF filters HTTP requests and is attached to resources such as a distribution, not to servers. Security groups belong to network interfaces, not to CloudFront. Encryption keeps data secret but doesn't stop a flood of traffic.

</details>

## Question 25

**Domain:** Security
**Topic:** Secrets in images
**Day:** 11

A company shared an Amazon Machine Image (AMI) with a partner last month. Now a developer finds that a configuration file in the image contains the API key of a payment service. New servers must continue to work with the payment service.

Which TWO steps solve the problem? (Select TWO.)

- A. Encrypt the configuration file in the next image with a password
- B. Replace the API key at the payment service, so that the old one is useless
- C. Rename the configuration file, and share a new image with the partner
- D. Let the application read the key from AWS Secrets Manager when it starts
- E. Move the API key from the file to an environment variable in the image

<details>
<summary>Answer</summary>

**Answer:** B, D

**Explanation:** The partner may already have the key, so it must be replaced first of all. Reading the secret at the start keeps it out of every future image. An encrypted file only moves the problem, because the application then needs the password in the image. A new file name or an environment variable leaves the key readable for everybody who can launch the image.

</details>

## Question 26

**Domain:** Security
**Topic:** Bedrock Guardrails
**Day:** 13

Several applications in an account call Amazon Bedrock models. A security team wants each request to use one certain guardrail. A request without it must fail, even if a developer forgets the parameter.

Which solution should the team use?

- A. Add a sentence to each system prompt that names the guardrail
- B. Turn on model invocation logging, and look for requests without the guardrail
- C. Deny `bedrock:InvokeModel` in IAM unless `bedrock:GuardrailIdentifier` matches the guardrail
- D. Attach an endpoint policy to the `bedrock` endpoint that names the guardrail in its description

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The condition key `bedrock:GuardrailIdentifier` lets IAM check the request itself, so a call without the right guardrail is denied. A system prompt is text for the model and doesn't enforce anything. Model invocation logging finds the problem only afterwards. A description in a policy has no effect, and models are called through `bedrock-runtime`, not through the `bedrock` endpoint.

</details>

## Question 27

**Domain:** Testing and Deployment
**Topic:** Local tests with AWS SAM
**Day:** 15

A developer tests a function with `sam local invoke`. The function deletes old items from a DynamoDB table. Afterwards, the items are missing in the real table in AWS.

Why did this happen?

- A. `sam local invoke` deploys the function to AWS before it runs
- B. DynamoDB Local copies its changes to the real table at the end of a test
- C. The function's execution role was used, and it allows access to the real table
- D. The function runs in a local container, but its SDK calls go to the real AWS services

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Only the function runs locally. Its SDK calls reach real services with the developer's own credentials, unless an endpoint points elsewhere. `sam local invoke` doesn't deploy anything. DynamoDB Local is a separate program that never copies data to AWS. A local run uses the developer's credentials, not the function's execution role.

</details>

## Question 28

**Domain:** Testing and Deployment
**Topic:** CodeBuild test reports
**Day:** 17

A build project publishes JUnit results in the `reports` section of its buildspec. An auditor asks for the results of a release from three months ago. The CodeBuild console no longer shows them, although the builds themselves worked.

What should the team do for future releases?

- A. Rename the report group for each release, so that older results aren't overwritten
- B. Export the test reports to an Amazon S3 bucket
- C. Turn on the S3 cache of the project, so that each result is reused by the next build
- D. Write the results in Cucumber JSON, which CodeBuild keeps without a time limit

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Test reports in CodeBuild expire after 30 days, and an export to S3 keeps the raw results for as long as the team wants. Reports don't overwrite each other, so a new name for the group changes nothing. A cache holds dependencies to speed up builds. The expiry is the same for every report format.

</details>

## Question 29

**Domain:** Testing and Deployment
**Topic:** Linear deployments
**Day:** 18

A Lambda function is deployed with the CodeDeploy configuration `CodeDeployDefault.LambdaLinear10PercentEvery3Minutes`. The first 10% of the traffic moves when the traffic shift starts.

After about how many minutes does the new version receive all traffic, if no alarm goes off?

- A. 3 minutes
- B. 10 minutes
- C. 27 minutes
- D. 100 minutes

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** A linear deployment uses equal steps of 10%. The first step happens at the start, and nine more follow at intervals of 3 minutes: 9 x 3 = 27. All traffic after a single wait of 3 minutes would be a canary deployment. The other two values mix up the percentage with the time.

</details>

## Question 30

**Domain:** Troubleshooting and Optimization
**Topic:** High-resolution metrics
**Day:** 22

A trading application publishes a custom metric with a resolution of 1 second. During an incident at 10:00, the team sees each second on the dashboard. In the review on the next day, the graph for 10:00 shows only one point for each minute.

What is the reason?

- A. The metric's alarm changed to `OK`, which removes the detailed data
- B. High-resolution data needs an annotation to be kept after the incident
- C. The log group of the application has a retention period of one day
- D. CloudWatch keeps data finer than one minute for only 3 hours

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Data points finer than one minute are available for 3 hours. After that, the same metric can be read only with a coarser resolution. The state of an alarm, such as `OK`, doesn't change stored data. Annotations belong to X-Ray traces. Log retention concerns log events, not metrics that were published separately.

</details>
