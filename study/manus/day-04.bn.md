# দিন 4: API Gateway ও serverless API

**Domain:** Development with AWS Services (30%)

আজ আপনি Lambda ও DynamoDB-র সামনে একটি API বসাবেন। পরীক্ষায় বিষয়টি আসে ব্যবহারিক দিক থেকে: কোন ধরনের API বেছে নেবেন, request কীভাবে আপনার কোডে পৌঁছায় এবং প্রতিটি error code কী জানায়।

## Objectives

- [ ] REST API ও HTTP API-র মধ্যে কোনটি নেবেন তা ঠিক করা
- [ ] Client থেকে Lambda এবং Lambda থেকে client পর্যন্ত একটি request-এর পথ অনুসরণ করা
- [ ] Status code দেখে client error আর backend error আলাদা করা
- [ ] একটি API-তে validation, একই ধাঁচের error এবং সুরক্ষিত একটি route যোগ করা

## Core concepts

### REST API, নাকি HTTP API?

| HTTP API বেছে নিন যখন | REST API বেছে নিন যখন |
| --- | --- |
| Lambda বা HTTP-র জন্য সহজ, কম খরচের proxy চান | API key, usage plan বা client-ভিত্তিক সীমা দরকার |
| JWT authorisation-ই যথেষ্ট | Request validation বা caching দরকার |
| Automatic deployment চান | WAF, resource policy বা private endpoint দরকার |
| CORS সহজ একটি setting হলেই চলে | Mapping template, mock integration বা canary release দরকার |

### একটি request-এর পথ

```flow
Client `POST /notes` পাঠায়
**Throttling ও authorisation:** এই caller কি এখন এই route ব্যবহার করতে পারে?
না: 401, 403 বা 429 | হ্যাঁ: পরের ধাপে যান
**Validation**, configure করা থাকলে: parameter ও body কি গ্রহণযোগ্য?
না: 400 | হ্যাঁ: পরের ধাপে যান
**Integration:** API Gateway Lambda-কে call করে
Lambda-র response client-এর কাছে ফিরে যায়
```

Integration ধাপের ওপরের সবকিছু ঘটে **আপনার কোড চলার আগে**। Function-এর log খালি থাকলে আগে সেখানেই খুঁজুন।

### Stage, deployment ও stage variable

- **Deployment** হলো একটি REST API-র snapshot। কোনো stage-এ deploy না করা পর্যন্ত পরিবর্তন live হয় না।
- **Stage** হলো নাম দেওয়া একটি environment, যেমন `dev` বা `prod`। এর নিজস্ব URL, logging ও throttling setting থাকে।
- **Stage variable** হলো একটি stage-এর জন্য একটি setting। সাধারণত প্রতিটি stage-এর জন্য আলাদা Lambda alias বেছে নিতে এটি ব্যবহার করা হয়।

### Lambda proxy integration

API Gateway পুরো request-টি function-এ পাঠায় এবং function-এর response কোনো পরিবর্তন ছাড়াই ফেরত দেয়।

| Event-এর যে অংশ | যা থাকে |
| --- | --- |
| `pathParameters` | Path-এর মান, যেমন `{id}` |
| `queryStringParameters` | Query string-এর মান, কিছু না থাকলে null |
| `headers` | Request header |
| `body` | String হিসেবে মূল body, অথবা null |
| `requestContext` | Request ID, stage ও caller-এর identity |

Function-কে অবশ্যই `statusCode` এবং একটি **string** `body` ফেরত দিতে হবে। REST API-তে format ভুল হলে **502** আসে।

Non-proxy integration-এ **mapping template** দিয়ে request ও response-এর গঠন বদলানো যায়। কোনো backend বদলানোর সুযোগ না থাকলে, এভাবে তার কোড না ছুঁয়েই মানিয়ে নেওয়া যায়। তবে এর রক্ষণাবেক্ষণে কাজ বেশি।

### Authoriser

| পদ্ধতি | কখন ব্যবহার করবেন |
| --- | --- |
| IAM | Caller-এর AWS credentials আছে এবং তারা request sign করে |
| Cognito (REST) বা JWT (HTTP) | User sign in করে token পাঠায় |
| Lambda authoriser | আপনার custom logic দরকার |

API key-র কাজ হলো client-দের ব্যবহার track করা ও সীমিত করা। কে আসলে কে, তা API key প্রমাণ করে না।

### Throttling

Default হিসেবে একটি account বেশির ভাগ Region-এ, প্রতি Region-এ তার সব API মিলিয়ে সেকেন্ডে 10,000টি request সামলাতে পারে। কোনো stage বা method-এর জন্য, আর REST API usage plan দিয়ে আলাদা আলাদা client-এর জন্য আপনি আরও কম সীমা দিতে পারেন। সীমা পেরোলে client **429** পায়, আর তখন exponential backoff ও jitter-সহ retry করা উচিত।

### 4xx, নাকি 5xx?

| Code | অর্থ | প্রথমে যা দেখবেন |
| --- | --- | --- |
| 400 | Bad request | Validation model-এর সঙ্গে body বা parameter মেলে কি না |
| 401 | Authenticated নয় | Token কি আছে, মেয়াদ কি আছে, আর সঠিক header-এ কি আছে? |
| 403 | অনুমতি নেই | Authoriser policy, API key, WAF, অথবা ভুল path বা stage |
| 404 | পাওয়া যায়নি | সাধারণত আপনার নিজের কোডই এটি ফেরত দেয় |
| 429 | অতিরিক্ত request | Throttling limit ও usage plan quota |
| 500 | Internal error | Function invoke করার জন্য API Gateway-র permission |
| 502 | Backend থেকে ত্রুটিপূর্ণ response | Function-এর response format, অথবা unhandled exception |
| 504 | Timeout | Integration timeout-এর তুলনায় function-এর সময়কাল |

> "Missing Authentication Token" লেখা `403`-এর অর্থ প্রায়ই এই যে, ওই stage-এ **path বা method-টি নেই**; token নেই, তা নয়।

REST API-র integration timeout 29 সেকেন্ড, তবে Regional ও private API-র জন্য আরও বেশি চেয়ে আবেদন করা যায়। HTTP API-র ক্ষেত্রে এটি সর্বোচ্চ 30 সেকেন্ড। Lambda-র timeout বাড়ালে এটি বদলায় না।

### CORS

কোনো পেজ ভিন্ন origin-এর API call করলে browser CORS যাচাই করে।

- **HTTP API:** API-তে CORS configure করুন, API Gateway নিজেই header যোগ করবে।
- **Proxy integration-সহ REST API:** `OPTIONS` preflight request সামলান, **এবং** function থেকে `Access-Control-Allow-Origin` ফেরত দিন, error-এর ক্ষেত্রেও।

`curl` থেকে call কাজ করে কিন্তু browser থেকে করে না, এমন হলে CORS-কে সন্দেহ করুন।

### Custom domain, certificate ও caching

এগুলোর শুধু মূল ধারণা জানলেই চলবে:

- **Custom domain** `api.example.com`-এর মতো একটি নামকে কোনো stage-এর সঙ্গে যুক্ত করে। এর জন্য ACM certificate লাগে।
- **Edge-optimised** endpoint-এর certificate `us-east-1`-এ থাকতে হবে। **Regional** endpoint-এর certificate থাকতে হবে API-র নিজের Region-এ।
- **Caching** হলো REST API-র একটি feature, যা stage-এ চালু করা হয়। Default time to live 300 সেকেন্ড, সর্বোচ্চ 3,600, আর default হিসেবে শুধু `GET` method cache হয়। এর খরচ ঘণ্টা হিসেবে ধরা হয়।

## Exam traps and keywords

| প্রশ্নে যা দেখবেন | যা ভাববেন |
| --- | --- |
| "Least cost, simple Lambda proxy" | HTTP API |
| "Reject invalid requests before Lambda runs" | REST API-র request validation |
| "Works in the console test, fails on the URL" | REST API deploy করা হয়নি |
| "Function succeeds, client gets 502" | Response-এর format ভুল |
| "Function takes longer than 30 seconds" | 202 response-সহ asynchronous pattern |
| "Reduce repeated backend calls for the same data" | API caching |

- **ফাঁদ: body হিসেবে object ফেরত দেওয়া।** এটি অবশ্যই string হতে হবে।
- **ফাঁদ: নিরাপত্তার জন্য API key ব্যবহার করা।** Authoriser ব্যবহার করুন।
- **ফাঁদ: ভেতরের error ফাঁস করা।** Client-কে সব সময় একই ধাঁচের message দিন, আর বিস্তারিত তথ্য log-এ রাখুন।

## Hands-on lab

API Gateway, Lambda ও DynamoDB দিয়ে note-এর জন্য একটি CRUD API তৈরি করুন। **REST API** ব্যবহার করুন, কারণ আপনার request validation দরকার। খরচ খুব কম হওয়ার কথা। API caching চালু করবেন না, কারণ এর খরচ ঘণ্টা হিসেবে ধরা হয়।

| Method ও path | DynamoDB operation |
| --- | --- |
| `POST /notes` | `PutItem` |
| `GET /notes/{id}` | `GetItem` |
| `PUT /notes/{id}` | `UpdateItem` |
| `DELETE /notes/{id}` | `DeleteItem` |

সব জায়গায় একই error format ব্যবহার করুন:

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

`*` origin শুধু এই lab-এর জন্য। Production-এ আপনার আসল origin-এর নাম দিন।

- [ ] `notes` নামে একটি on-demand table তৈরি করুন, যার partition key-র নাম `id`।
- [ ] Function-এর role-কে শুধু ওপরের চারটি DynamoDB action-এর অনুমতি দিন, এবং তা ওই table-এর ARN-এর ওপর।
- [ ] প্রতিটি method-এ Lambda proxy integration-সহ REST API তৈরি করুন, তারপর `dev`-এ deploy করুন।
- [ ] `curl` দিয়ে প্রতিটি method test করুন, যে note নেই সেটি দিয়েও।
- [ ] এমন একটি JSON schema model যোগ করুন, যাতে `title` আবশ্যক, এবং `POST`-এর জন্য body validation চালু করুন। নিশ্চিত হোন যে ভুল request কখনো function-এ পৌঁছায় না।
- [ ] `DELETE`-এ IAM authorisation চালু করে আবার deploy করুন। নিশ্চিত হোন যে unsigned request 403 পায়।
- [ ] Body হিসেবে একটি dictionary ফেরত দিয়ে 502 ঘটান, log থেকে কারণ খুঁজে বের করুন, তারপর ঠিক করুন।
- [ ] Stage-এ খুব কম throttling limit দিন এবং 429 না পাওয়া পর্যন্ত loop-এ request পাঠান।
- [ ] দিন 5-এর জন্য API ও table রেখে দিন। এখানেই থামলে API, function, role, table ও log group মুছে ফেলুন।

## Flashcards

- কোন ধরনের API-তে request validation আছে? :: REST API।
- Proxy function-কে কী ফেরত দিতে হবে? :: `statusCode` ও একটি string `body`, সাধারণত header-সহ।
- Lambda proxy-তে 502 কেন হয়? :: Response-এর format ভুল হলে বা unhandled exception হলে।
- 504 কেন হয়? :: Integration সময়মতো response দেয়নি।
- 429 মানে কী? :: Request-টি throttle হয়েছে, অথবা usage plan quota পেরিয়ে গেছে।
- "Missing Authentication Token"-এর আসল অর্থ কী হতে পারে? :: ওই stage-এ path বা method-টি নেই।
- REST API-র পরিবর্তন কখন live হয়? :: Stage-এ একটি deployment তৈরি করার পর।
- Stage variable কী কাজে লাগে? :: একটি stage-এর setting রাখতে, যেমন কোন Lambda alias call করতে হবে।
- Regional custom domain-এর certificate কোথায় থাকে? :: API যে Region-এ, সেই একই Region-এর ACM-এ।
- Default হিসেবে API caching কোন method-এ কাজ করে? :: শুধু `GET`-এ।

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

একটি REST API অনেক ত্রুটিপূর্ণ `POST` request একটি Lambda function-এ পাঠায়, আর function সেগুলো প্রত্যাখ্যান করে। Team সবচেয়ে কম (LEAST) পরিশ্রমে এসব invocation-এর খরচ বন্ধ করতে চায়।

Developer-এর কী করা উচিত?

- A. দ্বিতীয় একটি Lambda function যোগ করা, যা আগে প্রতিটি request যাচাই করবে
- B. `POST` method-এর জন্য caching চালু করা
- C. Function-এর reserved concurrency কমিয়ে দেওয়া
- D. একটি JSON schema model যোগ করে request validation চালু করা

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** API Gateway function call করার আগেই body-কে একটি model-এর সঙ্গে মিলিয়ে দেখে 400 ফেরত দিতে পারে। আরেকটি function যোগ করলে সেটিও প্রতিটি request-এ invoke হবে এবং তার খরচ ধরা হবে। Caching একই ডেটা বারবার পড়ার জন্য উপযুক্ত, নানা রকম `POST` body-র জন্য নয়। Concurrency কমালে সঠিক request-ও throttle হবে।

</details>

## Question 2

**Domain:** Troubleshooting and Optimization
**Topic:** Status codes

একটি client `GET /prod/orders` call করে "Missing Authentication Token" message-সহ 403 response পায়। Method-টিতে কোনো authorisation configure করা নেই এবং console-এর test feature-এ এটি কাজ করে।

সবচেয়ে সম্ভাব্য (MOST likely) কারণ কোনটি?

- A. Client-কে request-এর সঙ্গে একটি API key পাঠাতে হবে
- B. Method-টি `prod` stage-এ deploy করা হয়নি
- C. Lambda function একটি ভুল format-এর response ফেরত দিয়েছে
- D. Lambda function তার timeout setting পেরিয়ে গেছে

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Stage-এ path বা method না থাকলে API Gateway এই message ফেরত দেয়। নতুন method deploy করার আগে ঠিক এটাই ঘটে। প্রশ্নে API key লাগার কোনো কথা নেই, আর key না থাকলে message ভিন্ন হয়। Function-এর response ভুল হলে 502 আসে, আর timeout হলে 504 বা অন্য কোনো server error আসে।

</details>

## Question 3

**Domain:** Testing and Deployment
**Topic:** Stage variables

একটি team-এর একটিই REST API আছে, যার `dev` ও `prod` stage রয়েছে। API-টির কপি না বানিয়ে প্রতিটি stage থেকে একই Lambda function-এর আলাদা version call করতে হবে।

Developer-এর কী ব্যবহার করা উচিত?

- A. একটি stage variable, যাতে Lambda alias-এর নাম থাকে
- B. দুটি stage-এর প্রতিটির জন্য আলাদা API key
- C. একটি mapping template, যা function-এর কোড নতুন করে লেখে
- D. একটি usage plan, যা প্রতিটি function version-এর সঙ্গে যুক্ত

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Integration-এ function-এর ARN-এর মধ্যে একটি stage variable ব্যবহার করা যায়, তাই প্রতিটি stage তার নিজের alias call করে। API key ও usage plan client চেনে ও সীমিত করে, backend বেছে নেয় না। Mapping template request বা response বদলায়, কোন কোড চলবে তা নয়।

</details>

## Question 4

**Domain:** Development with AWS Services
**Topic:** CORS

একটি single-page application অন্য domain থেকে একটি HTTP API call করে, আর browser CORS error দেখায়। Lambda function আগে থেকেই CORS header ফেরত দেয়।

Developer-এর কী করা উচিত?

- A. Function-এর response-এ আরও CORS header যোগ করা
- B. Function-টিকে asynchronous invocation-এ বদলে নেওয়া
- C. HTTP API-তেই CORS configure করা
- D. `us-east-1`-এ একটি ACM certificate-এর জন্য request করা

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** HTTP API-তে CORS configure করা থাকলে API Gateway নিজেই preflight request-এর উত্তর দেয় এবং header যোগ করে। Function-এর header preflight-এর উত্তর দেয় না, আর API-তে CORS configure করা হলে সেগুলো উপেক্ষা করা হয়। Asynchronous invocation browser-এর যাচাইয়ে কোনো প্রভাব ফেলে না। Certificate লাগে custom domain-এর জন্য।

</details>

## Question 5

**Domain:** Development with AWS Services
**Topic:** Choosing an API type

একটি startup-এর এমন একটি API দরকার, যা request Lambda-তে পাঠায় এবং একটি OpenID Connect provider-এর JWT যাচাই করে। তাদের API key, caching বা WAF দরকার নেই, আর খরচই প্রধান বিবেচ্য।

কোন option সবচেয়ে উপযুক্ত (BEST fit)?

- A. Lambda authoriser-সহ একটি REST API
- B. JWT authoriser-সহ একটি HTTP API
- C. Resource policy-সহ একটি private REST API
- D. Custom `$connect` route-সহ একটি WebSocket API

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** HTTP API-র খরচ REST API-র চেয়ে কম, আর এতে এমন একটি JWT authoriser আছে যা OpenID Connect provider-এর সঙ্গে কাজ করে। Custom authoriser-সহ REST API কাজ করবে, তবে খরচ বেশি এবং বাড়তি কোড লাগে। Private API-তে public internet থেকে পৌঁছানো যায় না। WebSocket API দ্বিমুখী, স্থায়ী connection-এর জন্য।

</details>
