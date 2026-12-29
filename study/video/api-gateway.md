# Amazon API Gateway: choose, secure, troubleshoot

**Sources:** labs/api-gateway.md, gemini/day-04.md, manus/day-04.md

## The front door to your application

1. Which **type** of API do you need?
2. What happens **before** your code runs?
3. What is each **error code** telling you?

### Narration

Your Lambda function works perfectly. But how does a browser or a mobile app actually reach it?
That's the job of API Gateway. It's the front door to most serverless applications, and it's in plenty of exam scenarios.
+ We'll start by choosing the right type of API.
+ Then we'll follow a request, and see everything that happens before your code runs.
+ And finally, we'll read the error codes, because each one points to a different place to look.

## REST API or HTTP API?

| Choose | When the scenario mentions |
| --- | --- |
| **HTTP API** | Low cost, a simple proxy, JWT sign-in |
| **REST API** | Usage plans, caching, request validation, WAF |
| **WebSocket API** | Real-time, two-way messages |

### Narration

There are three types of API. The names don't help much, so listen for the clues in the scenario.
+ Choose an HTTP API when the question stresses low cost and simplicity. It passes requests to Lambda, and it can check JWT tokens for you.
+ Choose a REST API when you need more control. Usage plans, API keys, caching, request validation and WAF are all REST features. If the scenario names one of those, the choice is made for you.
+ And choose a WebSocket API when messages must flow both ways in real time, like a chat application.

## Where are your clients?

- **Edge-optimised:** around the world. The default for REST APIs
- **Regional:** in one Region, or behind your own CloudFront
- **Private:** only inside your VPC

> Edge-optimised domain? Its certificate goes in `us-east-1`.

### Narration

A REST API also has an endpoint type, and it depends on where your clients are.
+ Edge-optimised suits clients spread around the world. It's the default for REST APIs.
+ Regional suits clients in one Region. It's also the only type that HTTP APIs offer.
+ Private means that only clients inside your VPC can reach it.
+ Here's a detail that catches people out. If an edge-optimised API has a custom domain, its certificate must be in the North Virginia Region, wherever your API lives.

## What happens before your code runs

```flow
**Authorise and throttle**, or return 401, 403 or 429
**Validate** the request, or return 400
**Integrate:** call Lambda
Return the response to the client
```

### Narration

Now let's follow a request through the front door.
+ First, API Gateway asks whether this caller is allowed in, and whether they're sending too many requests. If not, they're turned away.
+ Next, a REST API can validate the request. If a required field is missing, the client gets a 400 error, and you don't pay for a Lambda invocation.
+ Only then does it call your function.
+ And your function's response goes back to the client.
This gives you a useful habit. If a request fails and your function's logs are empty, the problem is in one of those first two steps.

## Question 1

**Domain:** Development with AWS Services
**Topic:** Choosing an API type

A company offers a public API. Each customer must have a monthly quota, and malformed requests must be rejected before they reach Lambda.

Which option meets these requirements with the LEAST custom code?

- A. An HTTP API with a JWT authoriser
- B. A WebSocket API with a `$connect` route
- C. An HTTP API with a Lambda function that counts requests
- D. A REST API with usage plans and request validation

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Usage plans and request validation are both built in to REST APIs. HTTP APIs offer neither, so you would have to write that logic yourself. A JWT authoriser checks identity but doesn't set quotas. WebSocket APIs are for two-way, real-time messages.

</details>

## The proxy integration contract

```python
import json

def handler(event, context):
    note_id = event["pathParameters"]["id"]
    return {
        "statusCode": 200,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps({"id": note_id}),
    }
```

> `body` must be a **string**. The wrong format returns a **502**.

### Narration

Most APIs use a Lambda proxy integration. API Gateway hands your function the whole request, and passes back whatever you return.
+ That means your function has to follow a contract. It returns a status code, optional headers and a body.
+ And the body must be a string, not an object. That's why the code converts it to JSON first. If you get the format wrong, the client sees a 502 error, even though your function ran without a problem.
There's also a non-proxy integration, which can reshape requests using mapping templates. That's handy when you can't change the backend.

## Who is allowed in?

| Method | Use it when |
| --- | --- |
| IAM | Callers have AWS credentials |
| Cognito or JWT | Your users sign in and send a token |
| Lambda authoriser | You need custom logic |

> API keys identify clients. They are **not** security.

### Narration

Next, security. How does API Gateway decide who's allowed in?
+ Use IAM when the caller already has AWS credentials, such as another AWS service.
+ Use Cognito, or a JWT authoriser on an HTTP API, when your users sign in and send a token.
+ Use a Lambda authoriser when you need your own logic, such as checking a partner's token with their service. The result can be cached, so it doesn't have to run for every request.
+ And watch out for this trap. An API key tells you which client is calling, so that you can apply a usage plan. It doesn't prove who they are. If the question asks how to secure an API, a key alone is the wrong answer.

## Stages, deployments and canaries

- Changes to a REST API go live only when you **deploy**
- A **stage** is an environment, such as `dev` or `prod`
- **Stage variables** can point each stage at its own Lambda alias
- A **canary** sends a small share of traffic to the new deployment

### Narration

Here's one of the most common mistakes, in the exam and in real life.
+ You change a REST API, you test it in the console, and it works. But your users don't see the change. Why? Because you haven't deployed it. HTTP APIs can deploy automatically. REST APIs don't.
+ You deploy to a stage, which is a named environment with its own address.
+ A stage variable holds a setting for that stage. The classic use is pointing development and production at different Lambda aliases.
+ And a canary release sends a small percentage of a stage's traffic to the new deployment, so you can watch it before you promote it.

## Question 2

**Domain:** Troubleshooting and Optimization
**Topic:** Deployments

A developer adds a new method to a REST API. It works in the console's test feature, but calling it on the `prod` stage returns a 403 error with the message "Missing Authentication Token". The method doesn't need authorisation.

What should the developer do?

- A. Add an API key to the client's request
- B. Deploy the API to the `prod` stage
- C. Increase the Lambda function's timeout
- D. Turn on caching for the `prod` stage

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** API Gateway returns this message when the path or method doesn't exist on the stage, which is the case until the change is deployed. The method doesn't ask for an API key. A timeout would cause a server error, not a 403. Caching doesn't publish new methods.

</details>

## Read the error code

| Code | Look at |
| --- | --- |
| 401 or 403 | Token, permissions, or a path that doesn't exist |
| 429 | Throttling or a usage plan quota |
| 502 | The function's response format, or a crash |
| 504 | The backend took too long |

### Narration

When something breaks, the status code tells you where to look first.
+ A 401 or 403 is about access. Check the token and the permissions. But remember that a 403 can also mean the path doesn't exist on that stage.
+ A 429 means too many requests. The client should wait and retry, with exponential backoff.
+ A 502 means your function crashed, or returned the wrong format.
+ And a 504 means the backend took too long.
In general, codes starting with four point to the request. Codes starting with five point to the backend.

## Beating the timeout

```flow
REST API waits up to **29 seconds** by default; HTTP API, **30** at most
A longer Lambda timeout **doesn't help**
Return **202 Accepted** at once, and send the work to SQS or Step Functions
The client **checks back** for the result
```

### Narration

That 504 deserves a closer look, because the obvious fix is wrong.
+ API Gateway only waits about thirty seconds for a response. You can ask for longer on Regional and private REST APIs, but not on an HTTP API.
+ So raising your function's timeout doesn't help. API Gateway has already given up.
+ The better design is to reply straight away with a 202, which means accepted, and let SQS or Step Functions handle the slow work in the background.
+ The client then checks back later for the result. If a scenario describes a long-running request, look for this pattern.

## Solving CORS

- Works in `curl`, fails in the **browser**? Suspect CORS
- **HTTP API:** configure CORS on the API
- **REST API with proxy:** your **function** returns the headers
- Return the headers on **errors** too

### Narration

Our last problem is CORS. It confuses almost everyone at first.
+ Browsers apply an extra check when a web page calls an API on a different domain. So if a request works from the command line but fails in the browser, suspect CORS.
+ With an HTTP API, you configure CORS on the API itself, and API Gateway adds the headers.
+ With a REST API and a proxy integration, API Gateway passes your response through unchanged. So your function has to return the headers.
+ Return them on errors as well. Otherwise, the browser reports a CORS problem, and hides the real error from you.

## Caching responses

- A **REST API** feature, set on a **stage**
- Caches **GET** requests for **300 seconds** by default
- The longest time is **3,600 seconds**, or one hour

### Narration

One quick way to take load off your backend is caching.
+ It's only available on REST APIs, and you turn it on for a stage. It's charged by the hour, so leave it off in your practice account.
+ By default, it stores the results of GET requests for 300 seconds, which is five minutes.
+ You can extend that to one hour at most. If users complain about old data, lower the time, or clear the cache.

## Question 3

**Domain:** Development with AWS Services
**Topic:** CORS

A web application calls a REST API that uses a Lambda proxy integration. The preflight request succeeds, but the browser blocks the response to the actual request because a CORS header is missing.

What should the developer change?

- A. The Lambda function, so that it returns the CORS header
- B. The usage plan, so that it allows the web application
- C. The endpoint type, so that it is edge-optimised
- D. The stage's cache, so that it stores the header

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** With a proxy integration, API Gateway returns the function's response unchanged, so the function must include `Access-Control-Allow-Origin`. A usage plan controls quotas and rates. The endpoint type and the cache don't add CORS headers.

</details>

## Recap

- **Choose:** HTTP for simple and cheap, REST for control, WebSocket for real time
- **Before your code:** authorise, throttle, validate
- **Errors:** 4xx points to the request, 5xx to the backend

### Narration

Let's go back to our three questions.
+ Which type of API? HTTP for simple and low cost. REST when you need more control. WebSocket for real time.
+ What happens before your code runs? API Gateway authorises, throttles and validates.
+ And what do the errors tell you? Codes in the four hundreds point to the request. Codes in the five hundreds point to the backend.
Now build it yourself. The lab in your study guide walks you through a notes API, and asks you to break it on purpose. Once you've caused a 502 and fixed it, you won't forget it. Good luck with your study.
