# Day 4: API Gateway and serverless APIs

**Domain:** Development with AWS Services (30%)

Today you put an API in front of Lambda and DynamoDB. The exam angle is practical: which API type to choose, how requests reach your code, and what each error code tells you.

## Objectives

- [ ] Choose between a REST API and an HTTP API
- [ ] Follow a request from the client to Lambda and back
- [ ] Tell a client error from a backend error by its status code
- [ ] Add validation, consistent errors and a protected route to an API

## Core concepts

### REST API or HTTP API?

| Choose an HTTP API when | Choose a REST API when |
| --- | --- |
| You want a simple, lower-cost proxy to Lambda or HTTP | You need API keys, usage plans or per-client limits |
| JWT authorisation is enough | You need request validation or caching |
| You want automatic deployments | You need WAF, resource policies or a private endpoint |
| CORS should be a simple setting | You need mapping templates, mock integrations or canary releases |

### The path of a request

```flow
Client sends `POST /notes`
**Throttling and authorisation:** can this caller use this route right now?
No: 401, 403 or 429 | Yes: keep going
**Validation**, if configured: are the parameters and body acceptable?
No: 400 | Yes: keep going
**Integration:** API Gateway calls Lambda
Lambda's response goes back to the client
```

Everything above the integration step happens **before your code runs**. If the function's logs are empty, look there first.

### Stages, deployments and stage variables

- A **deployment** is a snapshot of a REST API. Changes aren't live until you deploy them to a stage.
- A **stage** is a named environment such as `dev` or `prod`, with its own URL, logging and throttling settings.
- A **stage variable** is a setting for one stage. A common use is choosing a different Lambda alias for each stage.

### Lambda proxy integration

API Gateway passes the whole request to the function and returns the function's response unchanged.

| In the event | Contains |
| --- | --- |
| `pathParameters` | Values from the path, such as `{id}` |
| `queryStringParameters` | Query string values, or null if there are none |
| `headers` | Request headers |
| `body` | The raw body as a string, or null |
| `requestContext` | Request ID, stage and caller identity |

The function must return `statusCode` and a **string** `body`. With a REST API, a wrong format gives a **502**.

A non-proxy integration can use **mapping templates** to reshape requests and responses. This lets you adapt to a fixed backend without changing its code, but it is more work to maintain.

### Authorisers

| Method | Use when |
| --- | --- |
| IAM | Callers have AWS credentials and sign requests |
| Cognito (REST) or JWT (HTTP) | Users sign in and send a token |
| Lambda authoriser | You need custom logic |

API keys are for tracking and limiting clients. They don't prove who someone is.

### Throttling

By default, an account can handle 10,000 requests per second per Region in most Regions, across all its APIs. You can set lower limits for a stage or method, and for individual clients with a REST API usage plan. Clients over a limit get **429** and should retry with exponential backoff and jitter.

### 4xx or 5xx?

| Code | Meaning | First thing to check |
| --- | --- | --- |
| 400 | Bad request | Body or parameters against the validation model |
| 401 | Not authenticated | Is the token present, current and in the expected header? |
| 403 | Not allowed | Authoriser policy, API key, WAF, or a wrong path or stage |
| 404 | Not found | Usually returned by your own code |
| 429 | Too many requests | Throttling limits and usage plan quotas |
| 500 | Internal error | Permission for API Gateway to invoke the function |
| 502 | Bad response from the backend | Function's response format, or an unhandled exception |
| 504 | Timeout | Function duration against the integration timeout |

> A `403` with "Missing Authentication Token" often means that the **path or method doesn't exist** on that stage, not that a token is missing.

The integration timeout is 29 seconds for a REST API, although Regional and private APIs can request more. It is at most 30 seconds for an HTTP API. A longer Lambda timeout doesn't change it.

### CORS

Browsers check CORS when a page calls an API on a different origin.

- **HTTP API:** configure CORS on the API, and API Gateway adds the headers.
- **REST API with proxy integration:** handle the `OPTIONS` preflight request, **and** return `Access-Control-Allow-Origin` from the function, including on errors.

If the call works from `curl` but not the browser, suspect CORS.

### Custom domains, certificates and caching

You need only the main ideas for these:

- A **custom domain** maps a name such as `api.example.com` to a stage. It needs an ACM certificate.
- For an **edge-optimised** endpoint, the certificate must be in `us-east-1`. For a **Regional** endpoint, it must be in the API's own Region.
- **Caching** is a REST API feature set on a stage. The default time to live is 300 seconds, the maximum is 3,600, and only `GET` methods are cached by default. It is charged by the hour.

## Exam traps and keywords

| If you see | Think |
| --- | --- |
| "Least cost, simple Lambda proxy" | HTTP API |
| "Reject invalid requests before Lambda runs" | REST API request validation |
| "Works in the console test, fails on the URL" | REST API not deployed |
| "Function succeeds, client gets 502" | Wrong response format |
| "Function takes longer than 30 seconds" | Asynchronous pattern with a 202 response |
| "Reduce repeated backend calls for the same data" | API caching |

- **Trap: returning an object as the body.** It must be a string.
- **Trap: using an API key for security.** Use an authoriser.
- **Trap: leaking internal errors.** Return a consistent message to the client, and log the detail.

## Hands-on lab

Build a CRUD API for notes using API Gateway, Lambda and DynamoDB. Use a **REST API**, because you need request validation. The cost should be very low. Don't turn on API caching, which is charged by the hour.

| Method and path | DynamoDB operation |
| --- | --- |
| `POST /notes` | `PutItem` |
| `GET /notes/{id}` | `GetItem` |
| `PUT /notes/{id}` | `UpdateItem` |
| `DELETE /notes/{id}` | `DeleteItem` |

Use one error format everywhere:

```python
import json
import logging

logger = logging.getLogger()
logger.setLevel("INFO")

def error(status, code, message, request_id):
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json", "Access-Control-Allow-Origin": "*"},
        "body": json.dumps({"error": {"code": code, "message": message}, "requestId": request_id}),
    }

def handler(event, context):
    request_id = event["requestContext"]["requestId"]
    try:
        return route(event)          # your own function
    except KeyError:
        return error(404, "NOT_FOUND", "Note not found", request_id)
    except Exception:
        logger.exception("Unhandled error %s", request_id)
        return error(500, "INTERNAL", "Something went wrong", request_id)
```

The `*` origin is only for the lab. Name your real origin in production.

- [ ] Create an on-demand table called `notes` with a partition key called `id`.
- [ ] Give the function's role only the four DynamoDB actions above, on that table's ARN.
- [ ] Create the REST API with a Lambda proxy integration on each method, then deploy it to `dev`.
- [ ] Test every method with `curl`, including a note that doesn't exist.
- [ ] Add a JSON schema model that requires `title`, and turn on body validation for `POST`. Confirm that invalid requests never reach the function.
- [ ] Set `DELETE` to use IAM authorisation and redeploy. Confirm that an unsigned request gets 403.
- [ ] Return a dictionary as the body to cause a 502, find the cause in the logs, then fix it.
- [ ] Set a very low throttling limit on the stage, and send requests in a loop until you get 429.
- [ ] Keep the API and table for Day 5. If you stop here, delete the API, function, role, table and log group.

## Flashcards

- Which API type supports request validation? :: REST API.
- What must a proxy function return? :: A `statusCode` and a string `body`, usually with headers.
- What causes a 502 with Lambda proxy? :: A badly formatted response or an unhandled exception.
- What causes a 504? :: The integration didn't respond in time.
- What does 429 mean? :: The request was throttled, or a usage plan quota was exceeded.
- What might "Missing Authentication Token" really mean? :: The path or method doesn't exist on that stage.
- When do REST API changes go live? :: After you create a deployment to the stage.
- What is a stage variable used for? :: Settings for one stage, such as which Lambda alias to call.
- Where does the certificate go for a Regional custom domain? :: In ACM in the same Region as the API.
- Which methods does API caching cover by default? :: `GET` only.

## Sources

- [Choosing between REST and HTTP APIs](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-vs-rest.html)
- [Lambda proxy integrations](https://docs.aws.amazon.com/apigateway/latest/developerguide/set-up-lambda-proxy-integrations.html)
- [Request validation](https://docs.aws.amazon.com/apigateway/latest/developerguide/api-gateway-method-request-validation.html)
- [Gateway response types](https://docs.aws.amazon.com/apigateway/latest/developerguide/supported-gateway-response-types.html)
- [REST API quotas](https://docs.aws.amazon.com/apigateway/latest/developerguide/api-gateway-execution-service-limits-table.html)
- [HTTP API quotas](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-quotas.html)
- [API caching](https://docs.aws.amazon.com/apigateway/latest/developerguide/api-gateway-caching.html)
- [Edge-optimised custom domains](https://docs.aws.amazon.com/apigateway/latest/developerguide/how-to-edge-optimized-custom-domain-name.html)

## Question 1

**Domain:** Development with AWS Services
**Topic:** Request validation

A REST API passes many malformed `POST` requests to a Lambda function, which rejects them. The team wants to stop paying for these invocations with the LEAST effort.

What should the developer do?

- A. Add a second Lambda function that checks each request first
- B. Turn on caching for the `POST` method
- C. Set the function's reserved concurrency to a lower value
- D. Add a JSON schema model and turn on request validation

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** API Gateway can check the body against a model and return a 400 before calling the function. Another function would still be invoked and charged for each request. Caching suits repeated reads, not varied `POST` bodies. Lower concurrency would throttle valid requests as well.

</details>

## Question 2

**Domain:** Troubleshooting and Optimization
**Topic:** Status codes

A client calls `GET /prod/orders` and receives a 403 response with the message "Missing Authentication Token". The method has no authorisation configured and works in the console's test feature.

What is the MOST likely cause?

- A. The client must send an API key with the request
- B. The method has not been deployed to the `prod` stage
- C. The Lambda function returned an invalid response
- D. The Lambda function exceeded its timeout setting

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** API Gateway returns this message when the path or method doesn't exist on the stage, which is what happens before a new method is deployed. No API key requirement is mentioned, and a missing key gives a different message. An invalid function response gives a 502, and a timeout gives a 504 or another server error.

</details>

## Question 3

**Domain:** Testing and Deployment
**Topic:** Stage variables

A team has one REST API with `dev` and `prod` stages. Each stage must call a different version of the same Lambda function, without duplicating the API.

What should the developer use?

- A. A stage variable that holds the Lambda alias name
- B. A separate API key for each of the two stages
- C. A mapping template that rewrites the function's code
- D. A usage plan that is linked to each function version

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The integration can refer to a stage variable in the function's ARN, so each stage calls its own alias. API keys and usage plans identify and limit clients, and don't choose a backend. A mapping template changes requests or responses, not which code runs.

</details>

## Question 4

**Domain:** Development with AWS Services
**Topic:** CORS

A single-page application calls an HTTP API from another domain, and the browser reports a CORS error. The Lambda function already returns CORS headers.

What should the developer do?

- A. Add more CORS headers to the function's response
- B. Convert the function to asynchronous invocation
- C. Configure CORS on the HTTP API itself
- D. Request an ACM certificate in `us-east-1`

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** With CORS configured on an HTTP API, API Gateway answers the preflight request and adds the headers. The function's headers don't answer the preflight, and are ignored once CORS is configured on the API. Asynchronous invocation doesn't affect browser checks. A certificate is for custom domains.

</details>

## Question 5

**Domain:** Development with AWS Services
**Topic:** Choosing an API type

A startup needs an API that forwards requests to Lambda and checks JWTs from an OpenID Connect provider. It doesn't need API keys, caching or WAF, and cost is the main concern.

Which option is the BEST fit?

- A. A REST API with a Lambda authoriser
- B. An HTTP API with a JWT authoriser
- C. A private REST API with a resource policy
- D. A WebSocket API with a custom `$connect` route

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** HTTP APIs cost less than REST APIs and include a JWT authoriser that works with OpenID Connect providers. A REST API with a custom authoriser would work, but costs more and needs extra code. A private API can't be reached from the public internet. A WebSocket API is for two-way, persistent connections.

</details>
