# দিন 4: Amazon API Gateway

**Domain:** Development with AWS Services (30%)

পরীক্ষার বেশিরভাগ serverless application-এর প্রবেশপথ হলো API Gateway। প্রশ্নে সাধারণত API-র ধরন বেছে নিতে, authoriser বেছে নিতে, অথবা কোনো error code ব্যাখ্যা করতে বলা হয়।

## Objectives

- [ ] REST, HTTP ও WebSocket API-র মধ্যে সঠিকটি বেছে নেওয়া
- [ ] Client কোথায় আছে, তা দেখে endpoint type ঠিক করা
- [ ] Deployment, stage, stage variable ও canary release ব্যাখ্যা করা
- [ ] Integration type ও authorisation-এর পদ্ধতি বেছে নেওয়া
- [ ] CORS, caching ও status code-এর সমস্যা নির্ণয় করা

## Core concepts

### API-র ধরন

| | REST API | HTTP API | WebSocket API |
| --- | --- | --- | --- |
| কীসের জন্য সেরা | API management-এর সব feature | Lambda বা HTTP-র জন্য সহজ, কম খরচের proxy | দ্বিমুখী, real-time message |
| যোগাযোগের ধরন | Request ও response | Request ও response | স্থায়ী connection |
| সাধারণ উদাহরণ | API key ও quota-সহ public API | Web বা mobile app-এর backend | Chat বা live dashboard |

**REST ও HTTP API-র feature-এর তুলনা**

| Feature | REST API | HTTP API |
| --- | --- | --- |
| API key ও usage plan | হ্যাঁ | না |
| Response caching | হ্যাঁ | না |
| Request validation | হ্যাঁ | না |
| Request body-র রূপান্তর (transformation) | হ্যাঁ | না |
| Mock integration | হ্যাঁ | না |
| AWS WAF | হ্যাঁ | না |
| Resource policy | হ্যাঁ | না |
| Private ও edge-optimised endpoint | হ্যাঁ | না |
| Canary release | হ্যাঁ | না |
| X-Ray tracing | হ্যাঁ | না |
| স্বয়ংক্রিয় deployment | না | হ্যাঁ |
| Lambda authoriser | হ্যাঁ | হ্যাঁ |
| Cognito user pool | হ্যাঁ, Cognito authoriser দিয়ে | হ্যাঁ, JWT authoriser-এর মাধ্যমে |

সহজ নিয়ম: প্রশ্নে কম খরচ ও সরলতার ওপর জোর থাকলে **HTTP API** বেছে নিন। আর যেসব feature শুধু REST-এ আছে, তার কোনোটির উল্লেখ থাকলে **REST API** বেছে নিন।

**WebSocket route** ঠিক হয় একটি route selection expression দিয়ে। তিনটি route আগে থেকেই নির্ধারিত: `$connect`, `$disconnect` ও `$default`। যে message আর কোনো route-এর সঙ্গে মেলে না, সেটি `$default`-এ যায়। একটি connection সর্বোচ্চ 2 ঘণ্টা টেকে, আর 10 মিনিট নিষ্ক্রিয় থাকলে বন্ধ হয়ে যায়।

### Endpoint type

| ধরন | কখন ব্যবহার করবেন | মনে রাখুন |
| --- | --- | --- |
| Edge-optimised | Client সারা বিশ্বে ছড়িয়ে আছে | REST API-র default। Custom domain-এর ACM certificate `us-east-1`-এ থাকতে হয়। |
| Regional | Client একটি Region-এ আছে, অথবা আপনি নিজের CloudFront distribution পরিচালনা করেন | HTTP API-তে শুধু এই ধরনটিই আছে |
| Private | শুধু আপনার VPC-র ভেতরের client access পাবে | Interface VPC endpoint দিয়ে পৌঁছাতে হয়; একটি resource policy লাগে |

### Deployment, stage ও canary

```flow
REST API-র resource বা method পরিবর্তন করুন
একটি **deployment** তৈরি করুন (API-র একটি snapshot)
সেটিকে একটি **stage**-এর সঙ্গে যুক্ত করুন, যেমন `dev` বা `prod`
Client সেই stage-এর URL-এ call করে
```

> **এই বিষয়ের সবচেয়ে সাধারণ ফাঁদ:** deploy না করা পর্যন্ত REST API-র পরিবর্তন live হয় না। নতুন কোনো method error দিচ্ছে, অথচ console-এ সব ঠিক দেখাচ্ছে? তাহলে দেখুন deployment বাদ পড়েছে কি না।

**Stage variable** হলো key-value pair, যা একটি stage-এর জন্য environment variable-এর মতো কাজ করে। একটি প্রচলিত ব্যবহার হলো প্রতিটি stage-কে আলাদা Lambda alias-এর দিকে নির্দেশ করা:

```text
arn:aws:lambda:ap-southeast-2:111122223333:function:orders:${stageVariables.lambdaAlias}
```

প্রতিটি alias-এ একটি resource-based policy-ও লাগে, যা API Gateway-কে সেটি invoke করতে দেয়। এটি না থাকলে function নিজে ঠিকঠাক কাজ করলেও stage variable-এর মাধ্যমে করা call ব্যর্থ হয়।

**Canary release** একটি stage-এর traffic-এর নির্দিষ্ট শতাংশ নতুন deployment-এ পাঠায়। এর log আলাদা থাকে, এবং এটি stage variable override করতে পারে। Canary-কে মূল deployment করতে **promote** করুন, আর roll back করতে সেটি disable করুন।

### Integration type

| ধরন | Code | API Gateway কি request বা response বদলায় | কীসের জন্য |
| --- | --- | --- | --- |
| Lambda proxy | `AWS_PROXY` | না | বেশিরভাগ Lambda API |
| Lambda custom | `AWS` | হ্যাঁ, mapping template দিয়ে | Code না বদলে data-র গঠন বদলানো |
| AWS service | `AWS` | হ্যাঁ | Function ছাড়াই SQS, DynamoDB বা অন্য service call করা |
| HTTP proxy | `HTTP_PROXY` | না | বিদ্যমান endpoint-এ request পাঠিয়ে দেওয়া |
| HTTP custom | `HTTP` | হ্যাঁ | পুরোনো backend-কে মানিয়ে নেওয়া |
| Mock | `MOCK` | হ্যাঁ | Testing ও CORS preflight response |

REST API-তে Lambda proxy integration ব্যবহার করলে function-কে নিচের গঠনেই response ফেরত দিতে হবে। `body` অবশ্যই একটি **string** হতে হবে:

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

অন্য কোনো format ফেরত দিলে **502 Bad Gateway** আসে।

### Authorisation

| পদ্ধতি | কীসের জন্য সেরা | Caller কীভাবে নিজের পরিচয় প্রমাণ করে |
| --- | --- | --- |
| IAM | AWS service, এবং যেসব caller-এর AWS credential আছে | Signature Version 4 দিয়ে sign করা request |
| Cognito user pool authoriser | আপনার নিজের user, যারা Cognito দিয়ে sign in করে | User pool থেকে পাওয়া JWT |
| Lambda authoriser | Custom logic, অথবা third-party token | Token, header বা query string |
| JWT authoriser (HTTP API) | যেকোনো OpenID Connect বা OAuth 2.0 provider | JWT |

Lambda authoriser একটি IAM policy ফেরত দেয়। প্রতিবার authoriser call করা এড়াতে API Gateway এই ফলাফল cache করতে পারে। এটি দুই ধরনের:

- **TOKEN** একটিমাত্র bearer token পায়।
- **REQUEST** header, query string, stage variable ও context পায়। AWS এই ধরনটি ব্যবহারের পরামর্শ দেয়।

> **API key usage plan-এর জন্য client শনাক্ত করে। এটি authorisation নয়।** API কীভাবে সুরক্ষিত করা যায়, প্রশ্নে তা জানতে চাইলে শুধু API key ব্যবহারের উত্তরটি ভুল।

### Request validation ও throttling

REST API যাচাই করতে পারে যে প্রয়োজনীয় parameter আছে কি না এবং body একটি JSON schema model-এর সঙ্গে মেলে কি না। Request সঠিক না হলে backend চলার আগেই **400** response যায়, ফলে খরচ বাঁচে।

Throttling limit এই ক্রমে প্রযোজ্য হয়:

1. Usage plan-এ প্রতি client বা প্রতি method-এর limit
2. Stage-এ প্রতি method-এর limit
3. ওই Region-এ account-এর limit; বেশিরভাগ Region-এ default হলো প্রতি সেকেন্ডে 10,000 request
4. AWS-এর সামগ্রিক Regional limit

### Limit ও status code

| Limit | মান |
| --- | --- |
| Payload | 10 MB |
| REST integration timeout | 29 সেকেন্ড। Regional ও private API-র ক্ষেত্রে অনুরোধ করে বাড়ানো যায়। |
| HTTP API integration timeout | সর্বোচ্চ 30 সেকেন্ড |

| Code | সম্ভাব্য কারণ |
| --- | --- |
| 400 | Request validation ব্যর্থ হয়েছে |
| 401 | Token নেই বা সঠিক নয় |
| 403 | Policy, authoriser বা WAF access আটকে দিয়েছে; API key নেই; অথবা path-টির অস্তিত্ব নেই |
| 429 | Throttled হয়েছে, অথবা usage plan-এর quota পার হয়েছে |
| 502 | Lambda proxy response-এর format ভুল |
| 504 | Integration-এর timeout হয়েছে, অথবা সেটি সাড়া দেয়নি |

কোনো backend-এর কাজে timeout-এর চেয়ে বেশি সময় লাগলে limit-এর সঙ্গে লড়াই করবেন না। সঙ্গে সঙ্গে **202 Accepted** ফেরত দিন, কাজটি SQS বা Step Functions দিয়ে করান, আর client-কে পরে ফলাফল দেখে নিতে দিন।

### Caching

Caching চালু করা হয় REST API-র stage-এ। Default হিসেবে এটি **GET** method-এ কাজ করে।

| বিষয় | মান |
| --- | --- |
| Default time to live | 300 সেকেন্ড |
| সর্বোচ্চ time to live | 3,600 সেকেন্ড; 0 দিলে caching বন্ধ হয় |
| সবচেয়ে বড় যে response cache করা যায় | 1 MB |

| লক্ষণ | সম্ভাব্য কারণ ও সমাধান |
| --- | --- |
| Client পুরোনো data দেখছে | TTL বেশি লম্বা। কমিয়ে দিন, অথবা stage cache flush করুন। |
| এক user অন্য user-এর ফলাফল দেখছে | Cache key-তে কোনো parameter বা header বাদ পড়েছে। সেটি যোগ করুন। |
| যেকোনো client cache এড়িয়ে যেতে পারছে | `Cache-Control: max-age=0`-এর জন্য authorisation বাধ্যতামূলক করুন; এতে `execute-api:InvalidateCache` permission ব্যবহৃত হয় |

### CORS

কোনো page অন্য domain-এর API call করলে browser CORS-এর নিয়ম প্রয়োগ করে। কিছু request-এর ক্ষেত্রে browser আগে একটি `OPTIONS` **preflight** request পাঠায়।

| Setup | CORS header কে ফেরত দেয় |
| --- | --- |
| Lambda proxy-সহ REST API | আপনার function, আসল response-এ। `OPTIONS` method-এ সাধারণত mock integration ব্যবহার করা হয়। |
| Non-proxy integration-সহ REST API | API Gateway, method response ও integration response-এর মাধ্যমে |
| HTTP API | API Gateway, API-র CORS setting থেকে। Backend থেকে আসা CORS header এটি উপেক্ষা করে। |

**সমস্যা খোঁজার checklist**

- `curl`-এ কাজ করে কিন্তু browser-এ ব্যর্থ হয়, এমন হলে CORS-কে সন্দেহ করুন।
- Preflight ব্যর্থ হলে দেখুন `OPTIONS` আছে কি না, এবং তাতে authorisation চাওয়া হচ্ছে না তো।
- Preflight সফল কিন্তু মূল call ব্যর্থ হলে দেখুন function `Access-Control-Allow-Origin` ফেরত দিচ্ছে কি না।
- অন্য কিছু ব্যর্থ হলেই শুধু CORS error দেখা গেলে 4XX ও 5XX error-এর **gateway response**-এ header যোগ করুন। Browser হয়তো একটি 403 বা 504 আড়াল করছে।
- Setting ঠিক দেখাচ্ছে কিন্তু কিছুই বদলাচ্ছে না, এমন হলে REST API আবার deploy করুন।

## Exam traps and keywords

| প্রশ্নে যা দেখবেন | যা ভাববেন |
| --- | --- |
| "Lowest cost, simple proxy" | HTTP API |
| "Usage plans", "API keys", "caching" বা "WAF" | REST API |
| "Real time", "two-way" | WebSocket API |
| "Third-party token" বা "custom authorisation logic" | Lambda authoriser |
| "Different Lambda version for each stage" | Alias-সহ stage variable |
| "Test before the backend exists" | Mock integration |
| "No Lambda function between the API and SQS" | AWS service integration |

- **ফাঁদ: proxy integration-এর সঙ্গে mapping template ব্যবহার করা।** Proxy request-কে অপরিবর্তিত অবস্থায় পাঠিয়ে দেয়।
- **ফাঁদ: 504 ঠিক করতে Lambda timeout বাড়ানো।** API-র integration timeout তখনও প্রযোজ্য থাকে।
- **ফাঁদ: edge-optimised domain-এর জন্য স্থানীয় Region-এ ACM certificate রাখা।** এটি `us-east-1`-এ থাকতেই হবে।

## Hands-on lab

API Gateway প্রতি request-এ খরচ ধরে, তাই এই lab-এর খরচ খুবই কম। **API cache-এর খরচ ঘণ্টা হিসেবে ধরা হয়**, তাই এটি সম্পর্কে পড়ুন, কিন্তু চালু করবেন না।

- [ ] `GET /orders/{id}` ও Lambda proxy integration দিয়ে একটি Regional REST API তৈরি করুন। এটি `dev`-এ deploy করুন।
- [ ] `body` হিসেবে string-এর বদলে একটি dictionary ফেরত দিন। 502 দেখুন, তারপর ঠিক করুন।
- [ ] একটি নতুন method যোগ করে deploy না করেই call করুন। তারপর deploy করে আবার call করুন।
- [ ] `POST /orders`-এ একটি JSON schema model যোগ করুন, body validation চালু করুন, এবং একটি ভুল body পাঠান। নিশ্চিত হোন যে 400 response এসেছে এবং function চলেনি।
- [ ] `dev` ও `prod` নামে Lambda alias তৈরি করুন, এবং stage variable দিয়ে কোনটি ব্যবহার হবে তা ঠিক করুন।
- [ ] একটি API key ও খুব কম rate limit দিয়ে usage plan তৈরি করুন। 429 না আসা পর্যন্ত loop-এ request পাঠান।
- [ ] অন্য origin-এর একটি ছোট HTML page থেকে API call করুন। ওপরের checklist ব্যবহার করে CORS error ঠিক করুন।
- [ ] পরিষ্কার করুন: API, usage plan, API key, function, role ও log group মুছে ফেলুন।

## Flashcards

- কোন ধরনের API-তে usage plan ও caching আছে? :: REST API।
- কোন ধরনের API নিজে থেকেই deploy হয়? :: HTTP API। REST API-তে পরিবর্তন live করতে deployment লাগে।
- REST API-র default endpoint type কী? :: Edge-optimised।
- Edge-optimised custom domain-এর certificate কোথায় থাকতে হবে? :: `us-east-1`-এর ACM-এ।
- Lambda proxy integration-এ 502 কীসের ইঙ্গিত দেয়? :: Function ভুল format-এ response ফেরত দিয়েছে।
- 504 কীসের ইঙ্গিত দেয়? :: Integration-এর timeout হয়েছে, অথবা সেটি সাড়া দেয়নি।
- কোন status code মানে throttled? :: 429। Usage plan-এর quota পার হলেও এটিই আসে।
- Default cache TTL কত? :: 300 সেকেন্ড, সর্বোচ্চ 3,600।
- Lambda proxy-সহ REST API-তে CORS header কে যোগ করে? :: Lambda function।
- API key কি নিরাপত্তার ব্যবস্থা (security control)? :: না। এটি usage plan-এর জন্য client শনাক্ত করে।
- আগে থেকে নির্ধারিত তিনটি WebSocket route-এর নাম বলুন। :: `$connect`, `$disconnect` ও `$default`।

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

একটি কোম্পানি একটি API-র access বিক্রি করবে। প্রত্যেক customer-এর জন্য মাসিক request quota ও আলাদা rate limit দরকার।

কোন সমাধানে custom code সবচেয়ে কম (LEAST) লাগবে?

- A. একটি HTTP API, যার Lambda authoriser request গণনা করে
- B. Usage plan ও API key-সহ একটি REST API
- C. একটি WebSocket API, যেখানে প্রতি customer-এর জন্য একটি connection
- D. একটি HTTP API, যেখানে প্রতি customer-এর জন্য একটি JWT authoriser

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Usage plan API key-র মাধ্যমে quota ও প্রতি client-এর throttling দেয়, আর HTTP API-তে এই সুবিধা নেই। Authoriser-এ request গণনা করতে হলে গণনার ব্যবস্থা ও হিসাব সংরক্ষণ আপনাকেই তৈরি করতে হবে। WebSocket API দ্বিমুখী, real-time message-এর জন্য, যা এখানে দরকার নেই। JWT authoriser পরিচয় যাচাই করে, কিন্তু ব্যবহার সীমিত করে না।

</details>

## Question 2

**Domain:** Troubleshooting and Optimization
**Topic:** CORS

একটি web page এমন একটি REST API call করে, যেটি Lambda proxy integration ব্যবহার করে। `OPTIONS` preflight সফল হয়, কিন্তু browser CORS error দেখিয়ে `GET` response আটকে দেয়। একই `GET` request `curl`-এ কাজ করে।

Developer-এর কী করা উচিত?

- A. API-র stage-এ AWS WAF চালু করা
- B. API-র endpoint type বদলে Regional করা
- C. Browser-এর request-এ একটি API key যোগ করা
- D. Function থেকে `Access-Control-Allow-Origin` ফেরত দেওয়া

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Proxy integration-এ API Gateway function-এর response অপরিবর্তিত অবস্থায় পাঠিয়ে দেয়, তাই আসল response-এ CORS header function-কেই যোগ করতে হবে। WAF request filter করে, এই header যোগ করে না। Endpoint type CORS-এ কোনো প্রভাব ফেলে না। API key একটি client শনাক্ত করে, আর request-টি browser-এর বাইরে এমনিতেই কাজ করছে।

</details>

## Question 3

**Domain:** Development with AWS Services
**Topic:** Long-running requests

একটি REST API একটি Lambda function invoke করে, যা একটি report তৈরি করে। Function-টির এখন প্রায় চার মিনিট লাগে, আর client-রা 504 error পায়। Client-রা পরে এসে report দেখে নিতে পারে।

সবচেয়ে ভালো (BEST) সমাধান কোনটি?

- A. সঙ্গে সঙ্গে 202 ফেরত দিয়ে report-টি asynchronous-ভাবে তৈরি করা
- B. Lambda function-এর timeout বাড়িয়ে পাঁচ মিনিট করা
- C. 3,600 সেকেন্ড TTL দিয়ে API caching চালু করা
- D. API-টিকে আরও লম্বা timeout-সহ HTTP API-তে সরিয়ে নেওয়া

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Integration timeout চার মিনিটের চেয়ে অনেক কম, তাই কাজটিকে request থেকে আলাদা করা উচিত, যেমন SQS বা Step Functions দিয়ে। Function-এর timeout বাড়ালে API-র timeout বদলায় না। কোনো response সফল না হওয়া পর্যন্ত caching কাজে আসে না। HTTP API-র integration timeout সর্বোচ্চ 30 সেকেন্ড।

</details>

## Question 4

**Domain:** Security
**Topic:** Authorisation

একটি REST API-কে partner-এর দেওয়া opaque token গ্রহণ করতে হবে। Partner-এর validation service call করে প্রতিটি token যাচাই করতে হয়।

Developer-এর কোন authorisation পদ্ধতি ব্যবহার করা উচিত?

- A. Signature Version 4-সহ IAM authorisation
- B. একটি Cognito user pool authoriser
- C. ফলাফল cache করে এমন একটি Lambda authoriser
- D. ইস্যু করা প্রতিটি token-এর জন্য একটি API key

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** বাইরের validation service call করার মতো custom logic শুধু Lambda authoriser-ই চালাতে পারে, আর caching বারবার call করা কমায়। IAM authorisation-এর জন্য AWS credential লাগে। Cognito authoriser নিজের user pool-এর ইস্যু করা token গ্রহণ করে। API key usage plan-এর জন্য client শনাক্ত করে, token যাচাই করে না।

</details>

## Question 5

**Domain:** Testing and Deployment
**Topic:** Deployments

একজন developer একটি REST API-তে `DELETE` method যোগ করে console-এ সফলভাবে test করেন। কিন্তু `prod` stage URL-এ নতুন method দিয়ে করা call ব্যর্থ হয়, যদিও আগের method-গুলো এখনো কাজ করছে।

সবচেয়ে সম্ভাব্য (MOST likely) কারণ কোনটি?

- A. `prod` stage তার throttling limit-এ পৌঁছে গেছে
- B. API-টি `prod` stage-এ deploy করা হয়নি
- C. Stage-এর cache একটি পুরোনো response ফেরত দিচ্ছে
- D. Function-এর reserved concurrency শূন্য করা আছে

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** REST API-র পরিবর্তন কোনো stage-এ কার্যকর হয় শুধু deployment-এর পর, যদিও console-এর test feature বর্তমান configuration ব্যবহার করে। Throttling হলে আগের method-গুলোতেও প্রভাব পড়ত। Caching default হিসেবে `GET` method-এ প্রযোজ্য। Concurrency একেবারে না থাকলে console-এর test-ও ব্যর্থ হতো।

</details>
