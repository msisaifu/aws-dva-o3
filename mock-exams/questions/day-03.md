# Day 3: AWS Lambda fundamentals

## Question 1

**Domain:** Troubleshooting and Optimization
**Topic:** Handler configuration
**Day:** 3

A Python Lambda function fails on every invocation:

```text
[ERROR] Runtime.HandlerNotFound: Handler 'handler' missing on module 'app'
```

The file `app.py` contains only one function, `def lambda_handler(event, context):`. What should the developer do without editing the code?

- A. Set the function's handler to `app.lambda_handler`
- B. Set the function's handler to `lambda_handler.app`
- C. Add the `app` module to the function as a layer
- D. Increase the timeout so that the module can load

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The handler setting has the form `file.function`, so it must name `lambda_handler` in the `app` file. Lambda found the module but not a function called `handler` inside it. Reversing the two parts makes Lambda look for a file called `lambda_handler`. The module loads already, so neither a layer nor a longer timeout is needed.

</details>

## Question 2

**Domain:** Development with AWS Services
**Topic:** Asynchronous invocation
**Day:** 3

A developer tests a function that should save a record:

```text
$ aws lambda invoke --function-name save-record \
    --invocation-type Event response.json
{ "StatusCode": 202 }
```

The record never appears, and `response.json` is empty. What does the 202 status show?

- A. The function ran to the end and returned an empty result to the caller
- B. The function was throttled and won't run
- C. The function saved the record in another Region
- D. Lambda accepted the event, but the function may still fail

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** With the `Event` type, Lambda queues the event and answers before the function runs, so 202 says nothing about the outcome. The developer should look in the function's logs for the error. An asynchronous call never returns the function's result, which is why the file is empty. Throttling a direct call gives a 429 error, and the function runs in the Region where it was called.

</details>

## Question 3

**Domain:** Testing and Deployment
**Topic:** Testing with the CLI
**Day:** 3

A developer tests a function with AWS CLI version 2:

```text
$ aws lambda invoke --function-name dva-notes \
    --payload '{"title": "Study Lambda"}' response.json
Invalid base64: "{"title": "Study Lambda"}"
```

Which change lets the developer keep the JSON payload as it is?

- A. Add `--invocation-type RequestResponse`
- B. Add `--cli-binary-format raw-in-base64-out`
- C. Add `lambda:InvokeFunction` to the execution role
- D. Add a step in the function that decodes Base64

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Version 2 of the CLI expects binary parameters such as the payload in Base64 by default, and this option tells it to accept raw text. `RequestResponse` is already the default invocation type. The CLI stopped before it sent a request, so neither permissions nor the function's code can change the result.

</details>

## Question 4

**Domain:** Development with AWS Services
**Topic:** SQS events
**Day:** 3

An application sends JSON such as `{"title": "Report"}` to an SQS queue, which triggers a Lambda function with a batch size of 10. The function uses `event["title"]` and fails with a `KeyError`.

How should the function read the titles?

- A. Use `event["detail"]["title"]`
- B. Use `json.loads(event["body"])["title"]`
- C. Loop over `event["Records"]` and parse each record's `body`
- D. Loop over `event["Records"]` and read each record's `Sns` message

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** An SQS event holds a list of up to 10 records here, and each message is a JSON string in the record's `body`. The `detail` object is used by EventBridge. A single `body` at the top level is how an API Gateway proxy event looks. The `Sns` key appears only when SNS invokes the function directly.

</details>

## Question 5

**Domain:** Security
**Topic:** Function permissions
**Day:** 3

A new object in an S3 bucket must start a Lambda function, and the function writes a row to a DynamoDB table. All resources are in the same account.

Which permissions are needed? (Select TWO.)

- A. An execution role that allows `lambda:InvokeFunction` on the function
- B. A resource-based policy on the function that allows S3 to invoke it
- C. A resource-based policy on the function that allows DynamoDB to invoke it
- D. A bucket policy that allows DynamoDB to read the new object
- E. An execution role that allows `dynamodb:PutItem` on the table

<details>
<summary>Answer</summary>

**Answer:** B, E

**Explanation:** S3 pushes the event, so the function's resource-based policy must let S3 invoke it. What the function does afterwards is controlled by its execution role, which needs `dynamodb:PutItem`. The execution role doesn't decide who may invoke the function. DynamoDB neither invokes the function nor reads the object in this design.

</details>

## Question 6

**Domain:** Testing and Deployment
**Topic:** Aliases
**Day:** 3

Clients invoke a function through its `prod` alias, which was moved from version 7 to version 8 an hour ago. Version 8 has a serious bug.

What is the FASTEST way to restore the previous behaviour for all clients?

- A. Point the `prod` alias back to version 7
- B. Edit the code of version 8 to remove the bug
- C. Ask every client to call version 7 directly
- D. Copy the code of version 7 into `$LATEST`

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** An alias is a pointer, so moving it back takes effect for every client without a new build. Published versions are frozen, so version 8 can't be edited. Asking clients to change is slow and defeats the purpose of the alias. Changing `$LATEST` has no effect on an alias that points to a published version.

</details>

## Question 7

**Domain:** Troubleshooting and Optimization
**Topic:** Cold starts
**Day:** 3

A developer compares two log lines from the same function:

```text
REPORT RequestId: 1a... Duration: 42.10 ms Billed Duration: 855 ms
       Memory Size: 256 MB Max Memory Used: 88 MB Init Duration: 812.44 ms
REPORT RequestId: 2b... Duration: 39.75 ms Billed Duration: 40 ms
       Memory Size: 256 MB Max Memory Used: 88 MB
```

Why does only the first line have an `Init Duration`?

- A. The first request ran out of memory and was restarted
- B. The second request was served from a response cache
- C. The second request was an asynchronous retry of the first
- D. The first request started a new execution environment

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** `Init Duration` appears when Lambda has to start an environment and run the code outside the handler, which is a cold start. The second request reused that environment, so it had no Init phase. Only 88 MB of 256 MB was used, so memory wasn't the problem. Lambda doesn't cache responses, and a retry would keep the same request ID.

</details>

## Question 8

**Domain:** Development with AWS Services
**Topic:** API Gateway events
**Day:** 3

A function behind an API Gateway proxy integration works for POST requests. GET requests, which have no body, fail on this line:

```python
data = json.loads(event["body"])
```

Which change fixes GET requests and keeps POST requests working?

- A. `data = event["body"]["data"]`
- B. `data = json.loads(event["body"] or "{}")`
- C. `data = json.dumps(event["body"])`
- D. `data = event["detail"]`

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** In a proxy event, `body` is a string or null, and `json.loads` fails on Python's `None`. Falling back to an empty JSON object handles requests without a body, while a real body is still parsed. Indexing the body fails because it is a string or `None`. `json.dumps` creates JSON text instead of parsing it, and `detail` belongs to EventBridge events.

</details>

## Question 9

**Domain:** Security
**Topic:** Execution role trust policy
**Day:** 2

Creating a Lambda function fails with this message: "The role defined for the function cannot be assumed by Lambda." The role's trust policy is:

```json
{
  "Effect": "Allow",
  "Principal": { "Service": "ec2.amazonaws.com" },
  "Action": "sts:AssumeRole"
}
```

What should the developer change?

- A. Change the action to `lambda:InvokeFunction`
- B. Attach `AWSLambdaBasicExecutionRole` to the role
- C. Change the principal to `lambda.amazonaws.com`
- D. Add the function's ARN as the statement's resource

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The trust policy decides who may assume the role, and this one names only Amazon EC2. Lambda needs to be the trusted service principal. The action must stay `sts:AssumeRole`, because that is what Lambda calls. A managed permissions policy controls what the role can do after it has been assumed. Role trust policies don't use a resource element.

</details>

## Question 10

**Domain:** Development with AWS Services
**Topic:** Concurrency
**Day:** 3

A function receives a steady 200 requests per second, and each request takes 250 milliseconds.

About how many concurrent executions does the function need?

- A. 50
- B. 80
- C. 200
- D. 800

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Concurrency is requests per second multiplied by the average duration in seconds, so 200 x 0.25 = 50. The figure of 200 would be right only if each request took a full second. Dividing 200 by 0.25 gives 800, and dividing 200 by 2.5 gives 80, but the two values must be multiplied.

</details>

## Question 11

**Domain:** Troubleshooting and Optimization
**Topic:** Asynchronous retries
**Day:** 3

An EventBridge rule invokes a function. For one event, the logs show three failed runs, all with the same request ID, spread over about three minutes. The rule matched only one event.

What explains the three runs?

- A. EventBridge created a new event after each failure
- B. The function's timeout is set to three minutes
- C. The function has a reserved concurrency of three
- D. Lambda retried the asynchronous event twice

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** EventBridge invokes Lambda asynchronously, and after a function error Lambda tries the same event two more times, waiting about one minute and then two. That makes three runs with one request ID. A new event would have a new request ID. A timeout limits one run and doesn't repeat it. Reserved concurrency limits how many requests run at the same time.

</details>

## Question 12

**Domain:** Development with AWS Services
**Topic:** Exam planning
**Day:** 1

A candidate's mock exam scores are 80% in Development with AWS Services, 55% in Security, 70% in Testing and Deployment, and 60% in Troubleshooting and Optimization. There is time to bring one domain up to 90%.

Weighted by the exam's domain percentages, which domain adds the MOST to the overall result?

- A. Development with AWS Services
- B. Security
- C. Testing and Deployment
- D. Troubleshooting and Optimization

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Multiply each gain by the domain's weight. Security gains 35 points at 26%, which adds 9.1. Troubleshooting and Optimization gains 30 points at 22%, which adds 6.6. Testing and Deployment adds 4.4, and Development adds only 3 although it has the largest weight, because its score is already high.

</details>

## Question 13

**Domain:** Troubleshooting and Optimization
**Topic:** Endpoint errors
**Day:** 2

A developer sets a Region in an environment variable for a function's SDK client. Every call then fails:

```text
botocore.exceptions.EndpointConnectionError: Could not connect to the
endpoint URL: "https://dynamodb.ap-southeast2.amazonaws.com/"
```

What should the developer do?

- A. Add DynamoDB permissions to the execution role
- B. Increase the number of SDK retry attempts
- C. Correct the Region name to `ap-southeast-2`
- D. Create the table in the `ap-southeast2` Region

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The SDK builds the endpoint from the Region, and the name in this URL is missing a hyphen, so the host doesn't exist. No request reached DynamoDB, so IAM never checked any permission. Each retry would go to the same wrong address. `ap-southeast2` isn't a real Region, so no table can be created there.

</details>

## Question 14

**Domain:** Testing and Deployment
**Topic:** Versions and aliases
**Day:** 3

A developer changes the `TABLE_NAME` environment variable of a function. Test invocations of `$LATEST` use the new table, but callers of the `prod` alias, which points to version 5, still use the old one.

Which steps bring the change to the alias's callers? (Select TWO.)

- A. Publish a new version from `$LATEST`
- B. Wait until the environments of version 5 are recycled
- C. Edit the environment variable directly on version 5
- D. Point the `prod` alias to the new version
- E. Delete the `prod` alias, so that callers use version 5

<details>
<summary>Answer</summary>

**Answer:** A, D

**Explanation:** A version freezes the configuration as well as the code, so version 5 keeps its old variable. Publishing captures the current settings of `$LATEST`, and moving the alias sends callers to them. New environments of version 5 start with the same frozen value, so waiting doesn't help. A published version can't be edited. Deleting the alias breaks its callers and doesn't change version 5.

</details>

## Question 15

**Domain:** Security
**Topic:** Permission to invoke
**Day:** 1

A developer tests a function from a laptop and sees this error:

```text
AccessDeniedException: User: arn:aws:iam::111122223333:user/dev is not
authorized to perform: lambda:InvokeFunction on resource:
arn:aws:lambda:ap-southeast-2:111122223333:function:orders
```

Which change fixes the error with least privilege?

- A. Allow `lambda:InvokeFunction` in the function's execution role
- B. Allow `lambda:Invoke` on the function in the user's policy
- C. Allow `lambda:*` on all functions in the user's policy
- D. Allow `lambda:InvokeFunction` on the function in the user's policy

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** The message names the caller, the missing permission and the resource, so the user's own policy needs `lambda:InvokeFunction` on that function. The execution role controls what the function may do, not who may call it. `Invoke` is the API operation's name, and `lambda:Invoke` isn't a permission. Allowing `lambda:*` on all functions would work, but it grants far more than one call needs.

</details>

## Question 16

**Domain:** Development with AWS Services
**Topic:** Context object
**Day:** 3

A function works through a list of items and is sometimes stopped by its timeout halfway through one. The developer wants the function to stop starting new items when little time is left, and to save its position.

What should the code check before each item?

- A. The `aws_request_id` property of the context object
- B. The `get_remaining_time_in_millis()` method of the context object
- C. The `memory_limit_in_mb` property of the context object
- D. The time value stored in a global variable at cold start

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The context object describes the current invocation, and `get_remaining_time_in_millis()` returns the time left before the timeout. The request ID identifies the invocation, and the memory limit is a fixed setting, so neither shows time. A global variable is set when the environment starts and isn't reset by later warm invocations, so it doesn't measure the current one.

</details>

## Question 17

**Domain:** Troubleshooting and Optimization
**Topic:** Reserved concurrency
**Day:** 3

A function has a reserved concurrency of 50. During a peak, it receives 120 requests per second through API Gateway, and each takes 0.5 seconds. The account still has plenty of unused concurrency.

What happens during the peak?

- A. The function borrows the extra 10 executions from the unused account limit
- B. The extra requests wait in a queue until the function is free
- C. Some requests are throttled, because the function needs about 60
- D. All requests succeed, because 50 is above the average load

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The function needs 120 x 0.5 = 60 concurrent executions but is capped at 50, so the excess is throttled. Reserved concurrency is a maximum as well as a guarantee, so the function can't use the account's spare capacity. API Gateway invokes Lambda synchronously, and Lambda doesn't queue synchronous requests.

</details>

## Question 18

**Domain:** Development with AWS Services
**Topic:** Parameter Store pagination
**Day:** 2

At cold start, a function loads its settings with one call:

```python
page = ssm.get_parameters_by_path(Path="/shop/prod/", WithDecryption=True)
```

There are 25 parameters directly under the path, but the function never sees more than 10. What should the developer do?

- A. Use the paginator for `get_parameters_by_path`
- B. Set `MaxResults` to 25 in the same call
- C. Set `Recursive` to true in the same call
- D. Increase the memory allocated to the function

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The operation returns at most 10 parameters in each response, with a `NextToken` for the rest, and a paginator follows the tokens. `MaxResults` can't be higher than 10. `Recursive` adds parameters from deeper levels, but these are all directly under the path. Memory has no effect on how many results an API call returns.

</details>

## Question 19

**Domain:** Testing and Deployment
**Topic:** Deployment package size
**Day:** 3

A function's unzipped package is 230 MB, and it needs a library of 60 MB. After the developer adds the library as a layer, the update fails because the unzipped size is too large.

Which solution fixes the problem?

- A. Split the library across three layers of 20 MB each
- B. Build the function as a container image
- C. Upload the same zip package through Amazon S3
- D. Raise the function's ephemeral storage to 1,024 MB

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The 250 MB unzipped limit includes all layers, and 230 + 60 is 290 MB. A container image can be up to 10 GB. Splitting the library over more layers gives the same total. Uploading through S3 avoids the 50 MB limit on direct uploads of zip files but not the unzipped limit. Ephemeral storage is the size of `/tmp` at run time and not of the package.

</details>

## Question 20

**Domain:** Development with AWS Services
**Topic:** Dead-letter queues
**Day:** 3

An SQS queue triggers a Lambda function. The developer set a dead-letter queue in the function's configuration, but messages that keep failing never arrive there. They return to the source queue again and again.

What should the developer do?

- A. Allow the function's execution role to call `sqs:SendMessage`
- B. Replace the function's dead-letter queue with an SNS topic
- C. Invoke the function from the queue with the `Event` type
- D. Configure a dead-letter queue on the source queue

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** A function's own dead-letter queue handles only asynchronous invocations, and an event source mapping isn't one. For SQS, the source queue's redrive policy moves a message to its dead-letter queue after too many receives. An extra permission or an SNS topic doesn't make the function's setting apply. You can't choose the invocation type of an event source mapping.

</details>

## Question 21

**Domain:** Security
**Topic:** Reused environments
**Day:** 3

Users of an application sometimes see another user's profile. The Lambda function contains:

```python
profile = {}

def handler(event, context):
    if not profile:
        profile.update(load_profile(event["userId"]))
    return profile
```

What is the cause?

- A. Two requests run in the same environment at the same time
- B. The execution role can read the profiles of all users
- C. The global variable keeps data between warm invocations
- D. The function is invoked twice for each user's request

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Code outside the handler runs once for each environment, so `profile` keeps the first user's data and returns it to whoever comes next. The profile should be created inside the handler. One environment handles one request at a time, so this isn't a clash between parallel requests. The role has to read any user's profile to do its job, and a repeated invocation would return the same user's data.

</details>

## Question 22

**Domain:** Troubleshooting and Optimization
**Topic:** SDK timeouts
**Day:** 2

A Python script uses boto3 with default settings to invoke a Lambda function synchronously. The function takes three minutes and finishes successfully. The script ends with a read timeout error, and the logs show that the function ran several times.

What should the developer change in the script?

- A. Set a `read_timeout` of more than three minutes on the client
- B. Set a `connect_timeout` of more than three minutes on the client
- C. Raise the number of retry attempts in the client's configuration
- D. Send the request with new credentials for each attempt

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** boto3 waits 60 seconds for a response by default, then treats the timeout as retryable and sends the request again, which starts the function again. A read timeout longer than the function's run time lets the first call finish. The connect timeout covers only opening the connection, which works. More retries would cause more duplicate runs. Credentials aren't related to a timeout.

</details>

## Question 23

**Domain:** Development with AWS Services
**Topic:** Nested events
**Day:** 3

An S3 bucket sends its event notifications to an SNS topic, and the topic invokes a Lambda function. The function needs the object key.

Which steps are needed to get a key that works with `GetObject`? (Select TWO.)

- A. Read `event["Records"][0]["s3"]` in the outer event
- B. Parse the string in the record's `Sns` `Message` as JSON
- C. Parse the string in the record's `body` as JSON
- D. Read the object from `event["detail"]` in the outer event
- E. URL-decode the key found in the inner S3 record

<details>
<summary>Answer</summary>

**Answer:** B, E

**Explanation:** SNS wraps the S3 notification, so the outer event is an SNS record and its `Message` is a string that contains the S3 event as JSON. The key inside is still URL-encoded. Reading `s3` from the outer record works only when S3 invokes the function directly. A record's `body` comes from SQS, and `detail` comes from EventBridge.

</details>

## Question 24

**Domain:** Security
**Topic:** Explicit deny
**Day:** 2

A function's execution role has a policy that allows `dynamodb:*` on all tables, and there is no permissions boundary. A call to `DeleteTable` fails:

```text
AccessDeniedException: ... is not authorized to perform: dynamodb:DeleteTable
... with an explicit deny in a service control policy
```

What would allow the call?

- A. Adding an explicit allow for `dynamodb:DeleteTable` to the execution role
- B. Adding a permissions boundary that allows `dynamodb:DeleteTable`
- C. Adding `dynamodb:DeleteTable` to the function's resource-based policy
- D. Changing the service control policy so that its deny doesn't match

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** An explicit deny in any applicable policy overrides every allow, so the call works only when the deny no longer applies. The role already allows the action, and a second allow changes nothing. A boundary sets a maximum and can't grant access or cancel a deny. A function's resource-based policy controls who may invoke the function.

</details>

## Question 25

**Domain:** Troubleshooting and Optimization
**Topic:** Memory and cost
**Day:** 3

A CPU-bound function takes 10 seconds with 512 MB of memory. With 1,024 MB it takes 4 seconds. Lambda charges for duration in GB-seconds, and the number of requests stays the same.

How does the duration charge change with 1,024 MB?

- A. It doubles, because the memory doubles
- B. It stays the same, because only requests are charged
- C. It falls from 5 to 4 GB-seconds per request
- D. It rises from 4 to 5 GB-seconds per request

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The first setting uses 0.5 GB x 10 seconds = 5 GB-seconds, and the second uses 1 GB x 4 seconds = 4 GB-seconds. The function gets more CPU with more memory and finishes in less than half the time, so it is faster and cheaper. The charge would double only if the duration stayed the same. Duration is charged as well as requests.

</details>

## Question 26

**Domain:** Security
**Topic:** Resource-based policy
**Day:** 3

A security review flags this statement in a Lambda function's resource-based policy. Only one bucket in the team's account should be able to trigger the function:

```json
{
  "Effect": "Allow",
  "Principal": { "Service": "s3.amazonaws.com" },
  "Action": "lambda:InvokeFunction",
  "Resource": "arn:aws:lambda:ap-southeast-2:111122223333:function:thumbs"
}
```

What should the developer add?

- A. A condition that matches the bucket's ARN and the account ID
- B. A second statement that denies `s3:GetObject` to other buckets
- C. The bucket's ARN as a second value in the `Resource` element
- D. The function's execution role as a second `Principal`

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The statement trusts the whole S3 service, so a condition on `aws:SourceArn` and `aws:SourceAccount` narrows it to one bucket in one account. `s3:GetObject` is about reading objects and doesn't control who triggers the function. The `Resource` in this policy is the function being invoked, not the caller. The execution role doesn't invoke the function, and adding a principal makes the policy wider.

</details>

## Question 27

**Domain:** Development with AWS Services
**Topic:** AWS AppConfig
**Day:** 2

A function polls AWS AppConfig directly. It works at first, but after the second poll the settings are blank:

```python
result = appconfig.get_latest_configuration(ConfigurationToken=token)
token = result["NextPollConfigurationToken"]
settings = result["Configuration"].read()
```

Nobody has changed the configuration. What should the developer do?

- A. Send the first token again on every poll
- B. Keep the previous settings when the returned configuration is empty
- C. Start the deployment again before each poll
- D. Give the execution role permission to update the configuration

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** `GetLatestConfiguration` can return empty data when the client already has the latest version, so an empty result means "no change" and the code should keep what it has. Each token is valid for only one call, so the code is right to replace it each time. The configuration is already deployed, and deploying it again isn't the client's job. Reading works, so no extra permission is needed.

</details>

## Question 28

**Domain:** Troubleshooting and Optimization
**Topic:** S3 permissions and errors
**Day:** 1

A function calls `HeadObject` to check whether a file exists. For existing files it works. For missing files, the developer expects a 404 error but receives 403. The execution role allows only `s3:GetObject` on the bucket's objects.

Which change makes S3 return 404 for missing files?

- A. Allow `s3:HeadObject` on the bucket's objects
- B. Allow `s3:PutObject` on the bucket's objects
- C. Replace `HeadObject` with `GetObject` in the code
- D. Allow `s3:ListBucket` on the bucket

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** S3 reveals that an object is missing only to callers who may list the bucket, so without `s3:ListBucket` it returns 403 instead of 404. There is no permission called `s3:HeadObject`, because the operation uses `s3:GetObject`. Permission to write doesn't affect the answer. `GetObject` follows the same rule for missing objects, so switching operations gives the same 403.

</details>

## Question 29

**Domain:** Development with AWS Services
**Topic:** Function limits
**Day:** 3

A function processes 9,000 independent records one after another, and most of the time it waits for an external service. The whole job takes about 45 minutes, so the function times out even with the longest timeout that Lambda allows.

Which change lets the job finish on Lambda?

- A. Set the function's timeout to 60 minutes
- B. Double the function's memory, so that the external service answers each call faster
- C. Divide the records into batches, each handled by its own invocation
- D. Configure provisioned concurrency for the function

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The records are independent, so several shorter invocations can share the work and each stays well inside the limit. AWS documents a maximum timeout of 30 minutes, so 60 can't be set. More memory brings more CPU, but this function spends its time waiting. Provisioned concurrency removes cold starts and doesn't extend the timeout.

</details>

## Question 30

**Domain:** Troubleshooting and Optimization
**Topic:** Expired credentials
**Day:** 2

A function assumes a role in another account outside its handler and builds an S3 client from the result. Cold starts work, but environments that stay warm for more than an hour begin to fail with `ExpiredToken`.

Which solution fixes the errors and avoids an STS call on every invocation?

- A. Call `AssumeRole` inside the handler for every request
- B. Store an IAM user's access keys in environment variables
- C. Set `DurationSeconds` to 12 hours in the `AssumeRole` call
- D. Keep the client, and assume the role again shortly before `Expiration`

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** The credentials last one hour by default, but a warm environment can live longer, so the code must refresh them before the `Expiration` time that STS returns. Assuming the role on every request works but breaks the requirement to avoid an STS call each time. Access keys are long-term credentials and less secure. The function already runs with a role, so this is role chaining, which limits the session to one hour.

</details>
