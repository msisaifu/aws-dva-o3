# Day 4: API Gateway and serverless APIs

## Question 1

**Domain:** Development with AWS Services
**Topic:** API types
**Day:** 4

An auction site must show new bids to every connected browser as soon as they arrive, and browsers must send bids over the same connection. The backend is a set of Lambda functions.

Which type of API should the developer create?

- A. An HTTP API with automatic deployments turned on
- B. A WebSocket API with routes for connecting and bidding
- C. A REST API with a one-second cache on the stage
- D. A REST API with an edge-optimised endpoint and a usage plan

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** A WebSocket API keeps a two-way connection open, so the backend can push bids to browsers and browsers can send bids back. HTTP and REST APIs only answer requests, so browsers would have to keep polling. A cache, an edge-optimised endpoint or automatic deployments don't change that request and response model.

</details>

## Question 2

**Domain:** Development with AWS Services
**Topic:** Mock integration
**Day:** 4

A front-end team wants to start work against `GET /invoices` on a REST API. The backend won't exist for three weeks. The team needs a fixed sample response from the real API URL, with no backend to run.

What should the developer configure for the method?

- A. A Lambda proxy integration to an empty function
- B. An HTTP proxy integration to the future backend URL
- C. A stage variable that contains the sample response
- D. A mock integration that returns the sample response

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** With a mock integration, API Gateway returns a response itself, without calling any backend. A Lambda function would be a backend to write and run, and an empty one wouldn't return the sample. An HTTP proxy to a URL that doesn't exist yet would fail. A stage variable holds a setting for a stage and doesn't answer requests.

</details>

## Question 3

**Domain:** Security
**Topic:** Identity in use
**Day:** 1

A developer can't list Lambda functions from the CLI and checks which identity is in use:

```json
{
  "UserId": "AROAEXAMPLEID:sam",
  "Account": "111122223333",
  "Arn": "arn:aws:sts::111122223333:assumed-role/Developer/sam"
}
```

The denied action isn't explicitly denied anywhere. Where should an administrator allow it?

- A. In the permissions policy of the `Developer` role
- B. In the policy of an IAM user called `sam`
- C. In the trust policy of the `Developer` role
- D. In the resource-based policy of each function

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The ARN shows a session of the `Developer` role, so the role's permissions policy decides what the CLI can do. The last part, `sam`, is only a session name, and there may be no such IAM user. A trust policy controls who may assume the role, not what it can do. A resource-based policy belongs to one function, and listing functions isn't an action on a single function.

</details>

## Question 4

**Domain:** Troubleshooting and Optimization
**Topic:** Region settings
**Day:** 2

A script fails on a new server, although the same code and credentials work elsewhere:

```text
botocore.exceptions.EndpointConnectionError: Could not connect to the endpoint URL:
"https://dynamodb.ap-southeast-22.amazonaws.com/"
```

What should the developer check FIRST?

- A. The IAM policy for the script's identity
- B. The read capacity of the DynamoDB table
- C. The Region setting on the new server
- D. The expiry time of the credentials

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The SDK builds the endpoint from the configured Region, and `ap-southeast-22` isn't a Region, so the address doesn't exist. The request never reached AWS. A policy problem, expired credentials or a lack of capacity would each produce an error returned by the service itself.

</details>

## Question 5

**Domain:** Troubleshooting and Optimization
**Topic:** Caching
**Day:** 4

A REST API caches `GET /prices` with the default settings. Prices change often, and customers must never see one that is more than 60 seconds old. The team still wants to reduce the calls to the backend.

What should the developer do?

- A. Set the cache time to live to 0 seconds
- B. Turn on caching for `POST` methods as well
- C. Set the cache time to live to 60 seconds
- D. Increase the cache size for the stage

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The default time to live is 300 seconds, so a response can be five minutes old. A value of 60 meets the limit and still saves backend calls. A value of 0 turns caching off, so every request reaches the backend. Caching other methods or using a larger cache doesn't change how long a response is kept.

</details>

## Question 6

**Domain:** Troubleshooting and Optimization
**Topic:** SDK calls and permission names
**Day:** 1

A developer reads an IAM policy that allows `s3:ListBucket`, and then writes this code:

```python
s3 = boto3.client("s3")
s3.list_bucket(Bucket="amzn-s3-demo-bucket")
```

It fails with `AttributeError: 'S3' object has no attribute 'list_bucket'`.

What is the cause?

- A. The code uses a permission name, not an operation name
- B. The role needs a second permission before the method appears
- C. The bucket is in a different Region from the S3 client
- D. The policy lists the bucket ARN instead of the object ARN

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Boto3 methods follow API operation names, and the operation that lists objects is `ListObjectsV2`, called with `list_objects_v2`. The name `s3:ListBucket` is the permission that authorises it. The error comes from Python before any request is sent, so permissions, Regions and ARNs aren't involved yet.

</details>

## Question 7

**Domain:** Development with AWS Services
**Topic:** AWS service integration
**Day:** 4

A REST API receives order events that need no processing before they are placed on an Amazon SQS queue. At present, a Lambda function does nothing except copy each request body to the queue. The team wants to remove the function and keep the API.

What should the developer do?

- A. Configure an HTTP proxy integration to a second REST API
- B. Use a mock integration and read the orders from the logs
- C. Turn on API caching so that the queue reads from the cache
- D. Use an AWS service integration that sends to the queue

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** An AWS service integration lets API Gateway call the SQS `SendMessage` operation directly, so no function is needed. A second API would only move the problem. A mock integration returns a response without passing data on, and logs aren't a delivery mechanism. A cache stores responses for clients, and SQS can't read from it.

</details>

## Question 8

**Domain:** Security
**Topic:** IAM authorisation
**Day:** 4

A Lambda function in the same AWS account calls a REST API. Only this function's role may call the method. The team doesn't want to create, store or rotate any keys or tokens.

Which authorisation method should the developer use?

- A. An API key that is required on the method
- B. IAM authorisation with signed requests
- C. A Cognito user pool authoriser
- D. A Lambda authoriser that checks a shared token

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The function already has temporary credentials from its execution role, so it can sign its requests, and IAM decides whether that role may call the method. An API key identifies a client for usage plans, isn't authorisation, and would have to be stored. A Cognito authoriser needs a signed-in user's token. A shared token has to be created, stored and rotated.

</details>

## Question 9

**Domain:** Troubleshooting and Optimization
**Topic:** Proxy event
**Day:** 4

This function sits behind a REST API with a Lambda proxy integration:

```python
def handler(event, context):
    note_id = event["pathParameters"]["id"]
    verbose = event["queryStringParameters"].get("verbose", "no")
    return respond(200, load(note_id, verbose))
```

`GET /notes/7?verbose=yes` works, but `GET /notes/7` returns a 502.

What is the cause?

- A. The path parameter is missing when there is no query string
- B. The function's response has no `statusCode` for this request
- C. The method must be deployed again for each new query string
- D. The query string field is null when no parameters are sent

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** With no query string, `queryStringParameters` is null, so calling `.get` on it raises an unhandled exception, which API Gateway reports as a 502. The path parameter comes from the URL path and is present in both requests. The same `respond` helper works for the first request. Query strings don't affect deployments.

</details>

## Question 10

**Domain:** Development with AWS Services
**Topic:** Events from SNS
**Day:** 3

A Lambda function is subscribed to an SNS topic. It was copied from a function that processed SQS messages:

```python
def handler(event, context):
    for record in event["Records"]:
        order = json.loads(record["body"])
        save(order)
```

Every invocation fails with `KeyError: 'body'`.

What should the developer change?

- A. Read the message from `event["detail"]` and remove the loop
- B. Read the message from `record["Sns"]["Message"]`
- C. Give the execution role permission to read from the topic
- D. Decode the record with `urllib.parse.unquote_plus` first

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Each source sends its own event structure, and SNS puts the message text in `record["Sns"]["Message"]`. The field `event["detail"]` belongs to EventBridge events. SNS pushes to the function, so the role doesn't read from the topic, and a permission problem wouldn't raise a `KeyError`. URL decoding with `urllib.parse.unquote_plus` is for S3 object keys.

</details>

## Question 11

**Domain:** Testing and Deployment
**Topic:** Canary release
**Day:** 4

A team is about to change the integration settings of a busy REST API. It wants 5% of the `prod` stage's requests to use the new deployment for a day, with separate logs, while clients keep using the same URL.

What should the developer use?

- A. A canary release on the `prod` stage
- B. A usage plan that limits new clients to 5% of requests
- C. A second stage, with its URL given to 5% of the clients
- D. A stage variable with a value of 5 on the `prod` stage

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** A canary release sends a set percentage of a stage's traffic to a new deployment, keeps separate logs, and can be promoted or disabled later. A usage plan limits request rates for each client and doesn't choose a deployment. A second stage has its own URL, so clients would have to change. A stage variable is only a setting and doesn't split traffic.

</details>

## Question 12

**Domain:** Security
**Topic:** Shared credentials
**Day:** 1

Four developers share one IAM user and its access keys, which are stored on each laptop. After a table was deleted, nobody could tell who had done it.

Which change is the MOST secure?

- A. Create one IAM user for each developer, each with its own long-term keys
- B. Rotate the shared access keys every week and send them out again
- C. Have each developer sign in through IAM Identity Center
- D. Give each developer access keys that belong to the root user

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** With IAM Identity Center, each developer has a separate identity and uses temporary credentials, so actions can be traced and no long-term keys sit on laptops. Separate IAM users fix the tracing but keep long-term keys. Rotating a shared key still hides who used it. Root user access keys give unrestricted access and shouldn't exist.

</details>

## Question 13

**Domain:** Troubleshooting and Optimization
**Topic:** Integration timeout
**Day:** 4

A REST API with default settings invokes a Lambda function whose timeout is 60 seconds. Clients receive a 504, although the function's log shows no error:

```text
REPORT RequestId: 8f2c... Duration: 34120.55 ms  Billed Duration: 34121 ms
Memory Size: 1024 MB  Max Memory Used: 212 MB
```

What explains the 504?

- A. API Gateway stopped waiting before the function finished
- B. The function returned a body that wasn't a string
- C. The function ran out of memory before it could respond
- D. The client exceeded its usage plan's request quota

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** By default, a REST API waits up to 29 seconds for an integration, and this run took about 34 seconds. API Gateway returned the 504 while the function kept running, so the log looks healthy. A body in the wrong format gives a 502, and an exceeded quota gives a 429. Memory wasn't short, because the function used 212 MB of its 1,024 MB.

</details>

## Question 14

**Domain:** Security
**Topic:** Expired credentials
**Day:** 2

A migration script calls `AssumeRole` once when it starts, and builds all of its clients from the result. It runs for about three hours, but every AWS call fails with `ExpiredToken` after one hour. The role's maximum session duration is one hour and must not be raised.

What should the developer do?

- A. Retry each failed call with exponential backoff and jitter
- B. Pass a value of 10,800 seconds in `DurationSeconds`
- C. Remove the session token from the clients after one hour
- D. Use a profile with `role_arn`, so that the SDK renews the credentials

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** When a profile has `role_arn`, the SDK assumes the role itself and does so again before the credentials expire. Backoff can't help, because the same expired credentials are sent each time. `DurationSeconds` can't be longer than the role's own maximum. Temporary credentials without their session token are rejected.

</details>

## Question 15

**Domain:** Development with AWS Services
**Topic:** Custom domain certificates
**Day:** 4

A developer is adding the custom domain `api.example.com` to an edge-optimised REST API in `ap-southeast-2`. The ACM certificate for that name was issued in `ap-southeast-2`, but it can't be selected.

What should the developer do?

- A. Request a wildcard certificate in `ap-southeast-2`
- B. Deploy the API to a stage named after the domain
- C. Request a certificate for the name in `us-east-1`
- D. Move the REST API and its functions to `us-east-1`

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** A custom domain for an edge-optimised endpoint needs its ACM certificate in `us-east-1`, whichever Region the API is in. A wildcard certificate in `ap-southeast-2` is still in the wrong Region. A stage's name has nothing to do with certificates. Moving the whole API isn't necessary, because only the certificate has to be there.

</details>

## Question 16

**Domain:** Troubleshooting and Optimization
**Topic:** Causes of a 502
**Day:** 4

A REST API uses a Lambda proxy integration, and some requests return a 502.

Which conditions would cause this response? (Select TWO.)

- A. The function takes longer than the integration timeout
- B. The function raises an exception that it doesn't handle
- C. The request body fails validation against the API's model
- D. The function returns a dictionary as the value of `body`
- E. The stage's throttling limit is lower than the request rate

<details>
<summary>Answer</summary>

**Answer:** B, D

**Explanation:** A 502 means that the backend's response couldn't be used. An unhandled exception leaves no valid response, and a `body` that isn't a string breaks the required format. A slow function causes a 504. A failed validation returns a 400 before the function is called, and throttling returns a 429.

</details>

## Question 17

**Domain:** Development with AWS Services
**Topic:** Lambda layers
**Day:** 3

A Lambda function already uses five layers, each with a small shared library. The developer tries to add a sixth layer with a new library, and the update is rejected. The total unzipped size is only 60 MB.

What should the developer do?

- A. Raise the function's memory so that a sixth layer fits
- B. Combine the new library with one of the existing layers
- C. Move all of the libraries into environment variables
- D. Publish a new version, because each version can add five layers

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** A function can use up to 5 layers, whatever their size, so combining libraries keeps it within the limit. Memory has no effect on the number of layers. Environment variables hold up to 4 KB of configuration, not libraries. A version is a snapshot of the function and has the same limit.

</details>

## Question 18

**Domain:** Troubleshooting and Optimization
**Topic:** Cache keys
**Day:** 4

After caching was turned on for a REST API, users sometimes see other customers' results. The method is called as `GET /orders?customerId=123`, and the backend returns the right data for every request that it receives.

What should the developer do?

- A. Reduce the cache time to live to 10 seconds
- B. Add `customerId` to the method's cache key
- C. Flush the stage cache after each new order
- D. Require an API key for the `GET` method

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The parameter isn't part of the cache key, so requests for different customers share one cached response. Adding `customerId` gives each customer a separate entry. A shorter time to live or regular flushing makes the mix-up rarer, but it can still happen. An API key identifies the client and doesn't change how cached responses are matched.

</details>

## Question 19

**Domain:** Development with AWS Services
**Topic:** Mapping templates
**Day:** 4

An older HTTP service uses JSON with its own field names and nesting, and it can't be changed. New clients must send and receive a simpler JSON structure through API Gateway. The team doesn't want to write or run a Lambda function.

Which solution should the developer choose?

- A. An HTTP API with an HTTP proxy integration to the service
- B. A REST API with an HTTP proxy integration and a JSON schema model
- C. An HTTP API with a JWT authoriser and automatic deployments
- D. A REST API with an HTTP custom integration and mapping templates

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** A custom, non-proxy integration can use mapping templates to reshape the request and the response, so neither the service nor the clients need to change. A proxy integration passes both through unchanged, on either type of API. A schema model checks a request but doesn't convert it. An authoriser and automatic deployments don't affect the data format.

</details>

## Question 20

**Domain:** Troubleshooting and Optimization
**Topic:** Paginators
**Day:** 2

An account has 340 Lambda functions, but this report lists only 50:

```python
paginator = client.get_paginator("list_functions")
pages = paginator.paginate(PaginationConfig={"MaxItems": 50})
for page in pages:
    for fn in page["Functions"]:
        print(fn["FunctionName"])
```

What should the developer change?

- A. Remove `MaxItems`, which limits the total number of results
- B. Call `paginate` once more after the loop has finished
- C. Replace the paginator with one `list_functions` call
- D. Increase the number of retries in the client's configuration

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** `MaxItems` caps the total that the paginator returns, so it stops after 50 functions. Without it, the paginator follows every page. Calling `paginate` again starts from the beginning, and one `list_functions` call returns only the first page. No call is failing, so retries don't matter.

</details>

## Question 21

**Domain:** Troubleshooting and Optimization
**Topic:** Usage plan limits
**Day:** 4

A REST API serves 40 customers through usage plans. The access log shows this for one customer only, while total traffic is about 300 requests per second:

```text
apiKeyId=k-17 GET /search 200
apiKeyId=k-17 GET /search 429
apiKeyId=k-17 GET /search 429
apiKeyId=k-22 GET /search 200
```

Which is the MOST likely cause?

- A. The account reached its request limit for the Region
- B. The customer's API key was deleted or has expired
- C. The customer reached a limit in its own usage plan
- D. The Lambda function returned a badly formatted response

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** A 429 means that a request was throttled or went over a quota, and only one API key is affected, which points to that customer's usage plan. The default account limit is 10,000 requests per second in most Regions, and reaching it would affect all customers. A missing or invalid key gives a 403. A badly formatted response gives a 502.

</details>

## Question 22

**Domain:** Testing and Deployment
**Topic:** Rolling back a stage
**Day:** 4

A new deployment to a REST API's `prod` stage breaks two methods. The previous deployment worked. The developer has since made more edits to the API that aren't finished.

What is the FASTEST way to restore service?

- A. Undo the edits by hand and create a new deployment
- B. Point the `prod` stage at the previous deployment
- C. Create a new deployment from the current API settings
- D. Flush the cache of the `prod` stage and retry

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Each deployment is a snapshot, so the stage can be switched back to the earlier one at once. Undoing edits by hand is slower and easy to get wrong. A new deployment from the current settings would publish the unfinished edits as well. Flushing the cache removes stored responses but leaves the broken deployment in place.

</details>

## Question 23

**Domain:** Security
**Topic:** Lambda authoriser types
**Day:** 4

A REST API must allow a request only if a header contains a valid tenant ID and a query string parameter contains a matching signature. The check uses the company's own algorithm.

Which authoriser should the developer create?

- A. A Cognito user pool authoriser with a custom scope
- B. A Lambda authoriser of the TOKEN type
- C. IAM authorisation with a resource policy on the API
- D. A Lambda authoriser of the REQUEST type

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** A REQUEST authoriser receives headers, query strings and context, so custom code can check both values together. A TOKEN authoriser receives only a single bearer token. A Cognito authoriser validates tokens from a user pool and can't run the company's algorithm. IAM authorisation checks AWS signatures, not a custom one.

</details>

## Question 24

**Domain:** Development with AWS Services
**Topic:** What an SDK does
**Day:** 1

A developer plans to call the DynamoDB API with a plain HTTP library in place of an AWS SDK.

Which tasks would the developer's own code then have to do? (Select TWO.)

- A. Grant the role permission for each operation
- B. Sign each request with the caller's credentials
- C. Encrypt the items in the table at rest
- D. Retry requests that fail with a temporary error
- E. Store copies of each item for durability

<details>
<summary>Answer</summary>

**Answer:** B, D

**Explanation:** An SDK builds and signs each request, and it retries temporary failures, so code without an SDK has to do both. Permissions come from IAM policies, whichever way the call is made. DynamoDB itself encrypts data at rest and stores copies of it, and neither depends on the client.

</details>

## Question 25

**Domain:** Troubleshooting and Optimization
**Topic:** CORS on error responses
**Day:** 4

A browser application calls a REST API with a Lambda proxy integration. The function adds CORS headers to every response, and most calls work. When a user goes over the rate limit, the browser reports a CORS error, so the application can't show a "slow down" message.

What should the developer do?

- A. Add the CORS headers to the API's gateway responses
- B. Add the CORS headers to the function's 429 response
- C. Turn off authorisation for the `OPTIONS` method
- D. Raise the function's reserved concurrency so that it isn't throttled

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** API Gateway throttles the request before the function runs, so it creates the 429 itself, without the function's headers. Adding CORS headers to the gateway responses for 4XX errors lets the browser read the status. The function never sees these requests, so changing its response or its concurrency has no effect. The preflight already works, because other calls succeed.

</details>

## Question 26

**Domain:** Development with AWS Services
**Topic:** Moving to an HTTP API
**Day:** 4

A team wants to move a REST API to an HTTP API to reduce cost. The REST API uses all of the features below.

Which features would be lost and so prevent the move? (Select TWO.)

- A. JWTs from a Cognito user pool to authorise users
- B. Usage plans with a quota for each customer's API key
- C. A custom domain name with an ACM certificate
- D. Lambda proxy integrations for every route
- E. Validation of request bodies against a JSON schema model

<details>
<summary>Answer</summary>

**Answer:** B, E

**Explanation:** Usage plans with API keys and request validation are available only on REST APIs. An HTTP API can check Cognito tokens with a JWT authoriser. It also supports custom domain names and Lambda proxy integrations, so these three wouldn't stop the move.

</details>

## Question 27

**Domain:** Troubleshooting and Optimization
**Topic:** Reading errors
**Day:** 1

An application on AWS logs this error:

```text
botocore.exceptions.ClientError: An error occurred (AccessDeniedException) when calling
the PutItem operation: User: arn:aws:sts::111122223333:assumed-role/orders-app/i-0abc is
not authorized to perform: dynamodb:PutItem on resource: table/orders because no
identity-based policy allows the dynamodb:PutItem action
```

What does the message show?

- A. The SDK found no credentials, so the request wasn't signed
- B. The write was authorised, but its condition expression failed
- C. The call was signed, and the `orders-app` role lacks the action
- D. An explicit deny blocks the role, so adding an allow won't help

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The message names the role that signed the call, so credentials were found and the request reached the service. It also says that no identity-based policy allows the action, which is an implicit deny that an allow on `orders-app` would fix. A failed condition gives `ConditionalCheckFailedException`. An explicit deny would be named in the message as one.

</details>

## Question 28

**Domain:** Troubleshooting and Optimization
**Topic:** Stage variables and permissions
**Day:** 4

A REST API's integration uses this function ARN:

```text
arn:aws:lambda:ap-southeast-2:111122223333:function:orders:${stageVariables.alias}
```

The `prod` stage, with `alias` set to `prod`, works. A new `test` stage, with `alias` set to `test`, returns a 500. The `test` alias exists and works when it is invoked from the CLI.

What should the developer do?

- A. Allow the function's execution role to call the REST API's `test` stage
- B. Publish a new function version and point the `prod` alias at that version
- C. Allow API Gateway to invoke the `test` alias in its resource-based policy
- D. Replace the stage variable with an environment variable on the function

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Each alias needs its own resource-based permission for API Gateway, and when it is missing the API returns a 500 even though the function works. The execution role controls what the function may do, not who may invoke it. The `prod` alias isn't involved in this failure. API Gateway can't read a function's environment variables when it chooses which alias to call.

</details>

## Question 29

**Domain:** Development with AWS Services
**Topic:** Throttling limits
**Day:** 4

A REST API has these steady-state limits, in requests per second:

```text
Account limit for the Region    10,000
prod stage, GET /search            500
Usage plan for customer A           50
```

Customer A sends a steady 120 requests per second to `GET /search` on `prod`. All customers together send 300.

About how many of customer A's requests succeed each second?

- A. 120
- B. 500
- C. 50
- D. 70

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The usage plan limit applies to customer A's own requests, so about 50 a second succeed and the rest receive a 429. All 120 would succeed only without the usage plan, because the total of 300 is below the method's limit. The figure of 500 is the limit for everyone who calls the method. The figure of 70 is the number rejected, 120 minus 50.

</details>

## Question 30

**Domain:** Security
**Topic:** Cache invalidation
**Day:** 4

A REST API caches responses. The team notices that some clients send this header and reach the backend every time, which removes the benefit of the cache:

```text
Cache-Control: max-age=0
```

Only an internal admin role should be able to do this.

What should the developer do?

- A. Require authorisation for invalidation, and allow the role `execute-api:InvalidateCache`
- B. Set the cache time to live to 3,600 seconds and redeploy the stage
- C. Attach a usage plan so that these clients run out of requests sooner
- D. Turn on request validation and mark the header as a required parameter

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** When the stage requires authorisation for cache invalidation, only callers with the `execute-api:InvalidateCache` permission can force a fresh response. A longer time to live doesn't stop the header from working. A usage plan limits how often clients call, but each of those calls would still skip the cache. Request validation can insist that a header is present, which is the opposite of what is needed.

</details>
