# Day 4: Amazon API Gateway

**Domain:** Development with AWS Services (30%)

API Gateway is the front door for most serverless applications on the exam. Questions usually ask you to choose an API type, choose an authoriser, or explain an error code.

## Objectives

- [ ] Choose between REST, HTTP and WebSocket APIs
- [ ] Match an endpoint type to where the clients are
- [ ] Explain deployments, stages, stage variables and canary releases
- [ ] Choose an integration type and an authorisation method
- [ ] Diagnose CORS, caching and status code problems

## Core concepts

### API types

| | REST API | HTTP API | WebSocket API |
| --- | --- | --- | --- |
| Best for | Full API management features | Simple, lower-cost proxies to Lambda or HTTP | Two-way, real-time messages |
| Communication | Request and response | Request and response | Persistent connection |
| Typical example | Public API with API keys and quotas | Backend for a web or mobile app | Chat or live dashboards |

**REST vs HTTP API features**

| Feature | REST API | HTTP API |
| --- | --- | --- |
| API keys and usage plans | Yes | No |
| Response caching | Yes | No |
| Request validation | Yes | No |
| Request body transformation | Yes | No |
| Mock integration | Yes | No |
| AWS WAF | Yes | No |
| Resource policies | Yes | No |
| Private and edge-optimised endpoints | Yes | No |
| Canary releases | Yes | No |
| X-Ray tracing | Yes | No |
| Automatic deployments | No | Yes |
| Lambda authoriser | Yes | Yes |
| Cognito user pools | Yes, with a Cognito authoriser | Yes, through a JWT authoriser |

A quick rule: choose an **HTTP API** when the scenario stresses low cost and simplicity, and a **REST API** when it names any feature in the "REST only" rows.

**WebSocket routes** use a route selection expression. Three routes are predefined: `$connect`, `$disconnect` and `$default`, which catches messages that match nothing else. A connection lasts up to 2 hours and closes after 10 idle minutes.

### Endpoint types

| Type | Use when | Note |
| --- | --- | --- |
| Edge-optimised | Clients are spread around the world | Default for REST APIs. A custom domain needs its ACM certificate in `us-east-1`. |
| Regional | Clients are in one Region, or you manage your own CloudFront distribution | The only type for HTTP APIs |
| Private | Only clients in your VPC should have access | Reached through an interface VPC endpoint; needs a resource policy |

### Deployments, stages and canaries

```flow
Change a REST API's resources or methods
Create a **deployment** (a snapshot of the API)
Associate it with a **stage**, such as `dev` or `prod`
Clients call the stage's URL
```

> **The most common trap in this topic:** changes to a REST API aren't live until you deploy them. If a new method returns an error but looks right in the console, check for a missing deployment.

**Stage variables** are key-value pairs that act like environment variables for a stage. A common pattern points each stage at a different Lambda alias:

```text
arn:aws:lambda:ap-southeast-2:111122223333:function:orders:${stageVariables.lambdaAlias}
```

Each alias also needs a resource-based policy that lets API Gateway invoke it. If this is missing, calls through the stage variable fail even though the function itself works.

A **canary release** sends a set percentage of a stage's traffic to a new deployment. It has separate logs and can override stage variables. **Promote** the canary to make it the main deployment, or disable it to roll back.

### Integration types

| Type | Code | API Gateway changes the request or response | Use for |
| --- | --- | --- | --- |
| Lambda proxy | `AWS_PROXY` | No | Most Lambda APIs |
| Lambda custom | `AWS` | Yes, with mapping templates | Reshaping data without changing code |
| AWS service | `AWS` | Yes | Calling SQS, DynamoDB or others without a function |
| HTTP proxy | `HTTP_PROXY` | No | Passing requests to an existing endpoint |
| HTTP custom | `HTTP` | Yes | Adapting an older backend |
| Mock | `MOCK` | Yes | Testing, and CORS preflight responses |

With a Lambda proxy integration on a REST API, the function must return this shape. The `body` must be a **string**:

```python
import json

def handler(event, context):
    order_id = event["pathParameters"]["id"]
    return {
        "statusCode": 200,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps({"id": order_id}),
    }
```

Returning any other format produces a **502 Bad Gateway**.

### Authorisation

| Method | Best for | How the caller proves identity |
| --- | --- | --- |
| IAM | AWS services, and callers with AWS credentials | Request signed with Signature Version 4 |
| Cognito user pool authoriser | Your own users, signed in with Cognito | JWT from the user pool |
| Lambda authoriser | Custom logic, or a third-party token | Token, headers or query strings |
| JWT authoriser (HTTP API) | Any OpenID Connect or OAuth 2.0 provider | JWT |

A Lambda authoriser returns an IAM policy, and API Gateway can cache the result to avoid calling it every time. There are two kinds:

- **TOKEN** receives a single bearer token.
- **REQUEST** receives headers, query strings, stage variables and context. AWS recommends this kind.

> **API keys identify clients for usage plans. They are not authorisation.** If a scenario asks how to secure an API, an API key alone is wrong.

### Request validation and throttling

A REST API can check that required parameters exist and that the body matches a JSON schema model. Invalid requests get a **400** response before your backend runs, which saves cost.

Throttling limits apply in this order:

1. Per-client or per-method limits in a usage plan
2. Per-method limits on the stage
3. The account limit for the Region, 10,000 requests per second by default in most Regions
4. The overall AWS Regional limit

### Limits and status codes

| Limit | Value |
| --- | --- |
| Payload | 10 MB |
| REST integration timeout | 29 seconds. It can be raised on request for Regional and private APIs. |
| HTTP API integration timeout | 30 seconds at most |

| Code | Likely cause |
| --- | --- |
| 400 | Request validation failed |
| 401 | Token missing or invalid |
| 403 | Access denied by a policy, authoriser or WAF; missing API key; or a path that doesn't exist |
| 429 | Throttled, or usage plan quota exceeded |
| 502 | Lambda proxy response in the wrong format |
| 504 | Integration timed out or failed to respond |

If a backend needs longer than the timeout, don't fight the limit. Return **202 Accepted** at once, process the work through SQS or Step Functions, and let the client check for the result.

### Caching

Caching is set on a REST API stage. It covers **GET** methods by default.

| Item | Value |
| --- | --- |
| Default time to live | 300 seconds |
| Maximum time to live | 3,600 seconds; 0 disables caching |
| Largest cached response | 1 MB |

| Symptom | Likely cause and fix |
| --- | --- |
| Clients see stale data | TTL too long. Lower it, or flush the stage cache. |
| Users see each other's results | Parameter or header missing from the cache key. Add it. |
| Any client can bypass the cache | Require authorisation for `Cache-Control: max-age=0`, which uses the `execute-api:InvalidateCache` permission |

### CORS

Browsers enforce CORS when a page calls an API on another domain. For some requests, the browser first sends an `OPTIONS` **preflight** request.

| Setup | Who returns the CORS headers |
| --- | --- |
| REST API with Lambda proxy | Your function, on the actual response. The `OPTIONS` method usually uses a mock integration. |
| REST API with a non-proxy integration | API Gateway, through method and integration responses |
| HTTP API | API Gateway, from the API's CORS settings. It ignores CORS headers from the backend. |

**Troubleshooting checklist**

- If it works in `curl` but fails in the browser, suspect CORS.
- If the preflight fails, check that `OPTIONS` exists and doesn't require authorisation.
- If the preflight passes but the call fails, check that the function returns `Access-Control-Allow-Origin`.
- If the CORS error appears only when something else fails, add the headers to **gateway responses** for 4XX and 5XX errors. The browser may be hiding a 403 or 504.
- If the settings look right but nothing changes, redeploy the REST API.

## Exam traps and keywords

| If you see | Think |
| --- | --- |
| "Lowest cost, simple proxy" | HTTP API |
| "Usage plans", "API keys", "caching" or "WAF" | REST API |
| "Real time", "two-way" | WebSocket API |
| "Third-party token" or "custom authorisation logic" | Lambda authoriser |
| "Different Lambda version for each stage" | Stage variables with aliases |
| "Test before the backend exists" | Mock integration |
| "No Lambda function between the API and SQS" | AWS service integration |

- **Trap: using mapping templates with a proxy integration.** Proxy passes the request through unchanged.
- **Trap: raising the Lambda timeout to fix a 504.** The API's integration timeout still applies.
- **Trap: an ACM certificate in the local Region for an edge-optimised domain.** It must be in `us-east-1`.

## Hands-on lab

API Gateway charges per request, so this lab costs very little. **An API cache is charged by the hour**, so read about it but don't turn it on.

- [ ] Create a Regional REST API with `GET /orders/{id}` and a Lambda proxy integration. Deploy it to `dev`.
- [ ] Return a dictionary as the `body` instead of a string. Observe the 502, then fix it.
- [ ] Add a new method without deploying, and call it. Then deploy and call it again.
- [ ] Add a JSON schema model to `POST /orders`, turn on body validation, and send an invalid body. Confirm the 400 response and that the function did not run.
- [ ] Create `dev` and `prod` Lambda aliases, and use a stage variable to choose between them.
- [ ] Create a usage plan with an API key and a very low rate limit. Send requests in a loop until you see 429.
- [ ] Call the API from a small HTML page on another origin. Fix the CORS error using the checklist above.
- [ ] Clean up: delete the API, usage plan, API key, functions, roles and log groups.

## Flashcards

- Which API type supports usage plans and caching? :: REST API.
- Which API type deploys automatically? :: HTTP API. A REST API needs a deployment for changes to go live.
- What is the default endpoint type for a REST API? :: Edge-optimised.
- Where must the certificate be for an edge-optimised custom domain? :: In ACM in `us-east-1`.
- What does a 502 suggest with a Lambda proxy integration? :: The function returned the wrong response format.
- What does a 504 suggest? :: The integration timed out or failed to respond.
- Which status code means throttled? :: 429, which is also used when a usage plan quota is exceeded.
- What is the default cache TTL? :: 300 seconds, with a maximum of 3,600.
- Who adds CORS headers for a REST API with Lambda proxy? :: The Lambda function.
- Are API keys a security control? :: No. They identify clients for usage plans.
- Name the three predefined WebSocket routes. :: `$connect`, `$disconnect` and `$default`.

## Sources

- [Choosing between REST and HTTP APIs](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-vs-rest.html)
- [API endpoint types](https://docs.aws.amazon.com/apigateway/latest/developerguide/api-gateway-api-endpoint-types.html)
- [REST API quotas](https://docs.aws.amazon.com/apigateway/latest/developerguide/api-gateway-execution-service-limits-table.html)
- [HTTP API quotas](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-quotas.html)
- [Lambda proxy integrations](https://docs.aws.amazon.com/apigateway/latest/developerguide/set-up-lambda-proxy-integrations.html)
- [Lambda authorisers](https://docs.aws.amazon.com/apigateway/latest/developerguide/apigateway-use-lambda-authorizer.html)
- [API caching](https://docs.aws.amazon.com/apigateway/latest/developerguide/api-gateway-caching.html)
- [Request throttling](https://docs.aws.amazon.com/apigateway/latest/developerguide/api-gateway-request-throttling.html)
- [Canary releases](https://docs.aws.amazon.com/apigateway/latest/developerguide/canary-release.html)
- [Gateway response types](https://docs.aws.amazon.com/apigateway/latest/developerguide/supported-gateway-response-types.html)
- [CORS for REST APIs](https://docs.aws.amazon.com/apigateway/latest/developerguide/how-to-cors.html)
- [CORS for HTTP APIs](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-cors.html)
- [WebSocket APIs](https://docs.aws.amazon.com/apigateway/latest/developerguide/apigateway-websocket-api-overview.html)

## Question 1

**Domain:** Development with AWS Services
**Topic:** API types

A company will sell access to an API. Each customer needs a monthly request quota and an individual rate limit.

Which solution has the LEAST custom code?

- A. An HTTP API with a Lambda authoriser that counts requests
- B. A REST API with usage plans and API keys
- C. A WebSocket API with one connection for each customer
- D. An HTTP API with a JWT authoriser for each customer

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Usage plans provide quotas and per-client throttling through API keys, and HTTP APIs don't support them. Counting requests in an authoriser means building and storing the counts yourself. A WebSocket API is for two-way, real-time messages, which this scenario doesn't need. A JWT authoriser checks identity but doesn't limit usage.

</details>

## Question 2

**Domain:** Troubleshooting and Optimization
**Topic:** CORS

A web page calls a REST API that uses a Lambda proxy integration. The `OPTIONS` preflight succeeds, but the browser blocks the `GET` response with a CORS error. The same `GET` request works with `curl`.

What should the developer do?

- A. Turn on AWS WAF for the API's stage
- B. Change the API's endpoint type to Regional
- C. Add an API key to the browser's request
- D. Return `Access-Control-Allow-Origin` from the function

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** With a proxy integration, API Gateway passes the function's response through unchanged, so the function must add the CORS header to the actual response. WAF filters requests and doesn't add this header. The endpoint type doesn't affect CORS. An API key identifies a client, and the request already works outside the browser.

</details>

## Question 3

**Domain:** Development with AWS Services
**Topic:** Long-running requests

A REST API invokes a Lambda function that generates a report. The function now takes about four minutes, and clients receive a 504 error. Clients can check back later for the report.

What is the BEST solution?

- A. Return 202 at once and process the report asynchronously
- B. Increase the Lambda function's timeout to five minutes
- C. Turn on API caching with a TTL of 3,600 seconds
- D. Move the API to an HTTP API with a longer timeout

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The integration timeout is far shorter than four minutes, so the work should be separated from the request, for example with SQS or Step Functions. A longer function timeout doesn't change the API's timeout. Caching can't help until a response has succeeded. HTTP APIs have a maximum integration timeout of 30 seconds.

</details>

## Question 4

**Domain:** Security
**Topic:** Authorisation

A REST API must accept opaque tokens issued by a partner. Each token has to be checked by calling the partner's validation service.

Which authorisation method should the developer use?

- A. IAM authorisation with Signature Version 4
- B. A Cognito user pool authoriser
- C. A Lambda authoriser with result caching
- D. An API key for each token that is issued

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Only a Lambda authoriser can run custom logic, such as calling an external validation service, and caching reduces repeat calls. IAM authorisation needs AWS credentials. A Cognito authoriser accepts tokens issued by its user pool. API keys identify clients for usage plans and don't validate tokens.

</details>

## Question 5

**Domain:** Testing and Deployment
**Topic:** Deployments

A developer adds a `DELETE` method to a REST API and tests it successfully in the console. Calls to the `prod` stage URL with the new method fail, while existing methods still work.

What is the MOST likely cause?

- A. The `prod` stage has reached its throttling limit
- B. The API has not been deployed to the `prod` stage
- C. The stage's cache is returning an older response
- D. The function's reserved concurrency is set to zero

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** REST API changes take effect on a stage only after a deployment, although the console's test feature uses the current configuration. Throttling would affect existing methods as well. Caching applies to `GET` methods by default. With no available concurrency, the console test would have failed too.

</details>
