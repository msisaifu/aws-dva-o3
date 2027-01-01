# AWS console-এ API Gateway ল্যাব

**Domains:** Development with AWS Services, Security, Testing and Deployment, Troubleshooting and Optimization

এটি API Gateway ল্যাবের console version। AWS command না লিখে click করে একই notes API বানাবেন। প্রতিটি গুরুত্বপূর্ণ screen-এর আসল screenshot দেওয়া আছে। **প্রতিটি লেভেলে আগে ছোট ব্যাখ্যা আছে, তারপর সেটি console-এ হাতে-কলমে করবেন।** সব code **Python ও Node.js**-এ আছে।

```flow
**লেভেল 1 থেকে 3:** প্রথম API, তারপর Lambda ও DynamoDB, তারপর ঠিকমতো error
**লেভেল 4 থেকে 5:** দরজাতেই request যাচাই, আর test ও live আলাদা করা
**লেভেল 6 থেকে 7:** কে call করতে পারবে | কত ঘন ঘন call করতে পারবে
**লেভেল 8 থেকে 9:** function ছাড়াই queue | অন্য origin-এর web page
**লেভেল 10 থেকে 12:** monitoring, HTTP API ও একটি template
```

লেভেলগুলোর নম্বর ও বিষয় [CLI version-এর](api-gateway.bn.html) মতোই। দুটিই করলে ভালো অনুশীলন হয়, তবে একটি cleanup করে অন্যটি শুরু করুন, কারণ দুটিতে একই নাম ব্যবহার করা হয়েছে। এক দিনে শেষ করতে হবে না: প্রতিটি লেভেলের শেষে একটি checklist আছে, তাই সেখানে সহজেই থামতে পারেন।

Lambda নতুন লাগছে? আগে [Lambda console ল্যাব](lambda-console.bn.html) করুন। এই ল্যাবে role ও function-এর অংশগুলো দ্রুত এগোয়।

## Objectives

- [ ] একটি REST API বানানো, আর resource, method, integration, deployment ও stage ব্যাখ্যা করা
- [ ] Status code দেখে বলা, request-টি API Gateway ফিরিয়েছে নাকি আপনার code
- [ ] Function পর্যন্ত পৌঁছানোর আগেই ভুল request ফিরিয়ে দেওয়া
- [ ] প্রতিটি stage-কে তার নিজের Lambda alias-এ পাঠানো, আর canary release পরীক্ষা করা
- [ ] Resource policy, Lambda authoriser ও IAM দিয়ে API সুরক্ষিত করা
- [ ] SQS দিয়ে ধীর কাজ গ্রহণ করা, আর CORS error ঠিক করা
- [ ] Access log ও alarm দিয়ে ধীর ও failed request খুঁজে বের করা
- [ ] REST API ও HTTP API-র মধ্যে সঠিকটি বেছে নেওয়া

## লেভেল 0: প্রস্তুতি

### যা যা লাগবে

- শেখার জন্য আলাদা একটি AWS account। যে account-এ আসল system চলে, সেটি কখনো নয়।
- এমন একটি IAM identity, যা API Gateway, Lambda, IAM, DynamoDB, SQS, S3, CloudWatch ও CloudFormation পরিচালনা করতে পারে। Root user ব্যবহার করবেন না।
- একটি web browser
- API call করার জন্য `curl` ও `openssl` আছে এমন একটি terminal। macOS ও Linux-এ দুটিই থাকে। Windows-এ WSL ব্যবহার করুন। AWS CLI লাগবে না।

> যেকোনো code block-এর ওপরের tab থেকে **আপনার ভাষা বেছে নিন**: Python বা Node.js। Screenshot-এ Python দেখানো হয়েছে, তবে API Gateway-র screen দুটির জন্যই এক।

> **খরচ:** API Gateway প্রতিটি request-এর জন্য টাকা নেয়, আর এই ল্যাবে প্রায় একশটি request যায়। বাকি সবকিছুর খরচও ব্যবহার অনুযায়ী, খুব সামান্য। **API cache আলাদা: যতক্ষণ এটি থাকে, প্রতি ঘণ্টার জন্য টাকা লাগে**। তাই এই ল্যাবে cache শুধু ব্যাখ্যা করা হয়েছে, চালু করা হয়নি। শেষে অবশ্যই সব cleanup করুন।

### ধাপ 0.1: Region বেছে নিন

1. AWS console-এ sign in করুন।
2. ওপরে ডান দিকের Region menu খুলে **Asia Pacific (Singapore)**, `ap-southeast-1` বেছে নিন। এই ল্যাবের address ও policy-গুলো এই Region ব্যবহার করে।

Screenshot-গুলো 2026 সালের ডিসেম্বরে নেওয়া। AWS প্রায়ই console বদলায়, তাই কোনো button অন্য জায়গায় থাকতে পারে। ছবি ও লেখায় `111122223333` মানে আপনার account number, আর `203.0.113.10` মানে আপনার internet address। **দুটির জায়গাতেই নিজেরটি বসান।**

- [ ] Region menu-তে Singapore দেখাচ্ছে

## লেভেল 1: Code ছাড়া একটি API

**লক্ষ্য:** function যোগ করার আগে REST API-র প্রতিটি অংশ দেখা।

### REST API-র অংশগুলো

Amazon API Gateway হলো সামনের দরজা। এটি HTTP request নেয়, যাচাই করে, যে কাজটি করবে তার কাছে পাঠায়, আর উত্তর ফেরত দেয়।

| অংশ | এটি কী |
| --- | --- |
| Resource | একটি path, যেমন `/health` |
| Method | ওই path-এ একটি HTTP verb, যেমন `GET` |
| Integration | কে request-এর উত্তর দেয়: একটি Lambda function, অন্য AWS service, একটি HTTP address বা একটি mock |
| Deployment | এই সবকিছুর একটি snapshot |
| Stage | একটি নাম, যেমন `dev`, যা একটি snapshot-কে address দেয় |

প্রতিটি request চারটি বাক্সের মধ্য দিয়ে যায়। Screen-এ এগুলো আঁকা দেখতে পাবেন:

```flow
**Method request:** কে call করছে ও কী পাঠিয়েছে, তা যাচাই করে
**Integration request:** backend যে রূপ চায়, request-কে সেই রূপ দেয়
**Integration response:** backend-এর উত্তর বদলায়
**Method response:** client কোন status ও header পেতে পারে, তা বলে
```

**Deploy না করা পর্যন্ত পরিবর্তন live হয় না।** আপনি একটি কাজের কপি বদলান, আর প্রতিটি stage তার শেষ snapshot-টিই চালাতে থাকে।

Endpoint তিন ধরনের। **Regional** আপনার Region-এর client-দের জন্য। **Edge-optimised** CloudFront-এর মধ্য দিয়ে যায়, সারা বিশ্বের client-দের জন্য। **Private**-এ শুধু একটি VPC-এর ভেতর থেকে পৌঁছানো যায়।

### ধাপ 1.1: API তৈরি করুন

1. ওপরের search box-এ `API Gateway` লিখে সেটি খুলুন। Region যে Singapore, তা দেখে নিন।
2. API তৈরির button বেছে নিন। **REST API** খুঁজুন, private-টি নয়, আর **Build** বেছে নিন।
3. **New API** রেখে দিন। নাম দিন `dva-lab-notes`, আর **Regional** রেখে দিন।

![Regional endpoint-সহ একটি নতুন REST API।](images/api-gateway/api-form.webp)

4. **Create API** বেছে নিন।

### ধাপ 1.2: শুধু আপনার address-কে ঢুকতে দিন

API-র address সবার জন্য খোলা, তাই address পাওয়ার আগেই ঠিক করুন কে এটি ব্যবহার করতে পারবে। **Resource policy** সরাসরি API-র সঙ্গে যুক্ত থাকে।

1. নতুন tab-এ `https://checkip.amazonaws.com` খুলুন। এটি আপনার internet address দেখায়।
2. বাঁ দিকে API-র menu থেকে **Resource policy**, তারপর **Create policy** বেছে নিন।
3. নিচেরটি paste করুন। `203.0.113.10`-এর জায়গায় নিজের address বসান, আর `/32` রেখে দিন। এর মানে "শুধু এই একটি"।

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": "*",
      "Action": "execute-api:Invoke",
      "Resource": "execute-api:/*"
    },
    {
      "Effect": "Deny",
      "Principal": "*",
      "Action": "execute-api:Invoke",
      "Resource": "execute-api:/*",
      "Condition": {
        "NotIpAddress": {
          "aws:SourceIp": "203.0.113.10/32"
        }
      }
    }
  ]
}
```

![Policy-টি সবাইকে allow করে, তারপর একটি ছাড়া সব address-কে deny করে।](images/api-gateway/resource-policy.webp)

4. সেভ করুন।

শুধু আপনার address-এর জন্য `Allow` না দিয়ে `Deny` কেন? পরে ভেতরে ঢোকার আরও উপায় যোগ করবেন। Explicit `Deny` প্রতিটি `Allow`-কে হারিয়ে দেয়, তাই address যাচাই সব সময় কার্যকর থাকে।

### ধাপ 1.3: GET /health যোগ করুন

1. Menu থেকে **Resources**, তারপর **Create resource** বেছে নিন। Path `/` রেখে দিন, নাম দিন `health`, আর তৈরি করুন।

![একটি resource হলো path-এর একটি অংশ। লেভেল 9-এর আগে CORS বন্ধ রাখুন।](images/api-gateway/resource-create.webp)

2. `/health` select করা অবস্থায় **Create method** বেছে নিন। Method type **GET** ও integration type **Mock** দিন, তারপর **Create method**।

![Mock integration থাকলে API Gateway নিজেই উত্তর দেয়, কোনো backend লাগে না।](images/api-gateway/method-mock.webp)

3. নতুন method-এ চারটি বাক্স দেখা যায়। **Integration response** tab খুলে default response-এ **Edit** বেছে নিন।

![ওপরের চারটি box, এবার GET /health-এর জন্য।](images/api-gateway/method-execution.webp)

4. **Mapping templates** খুলুন। কোনো template না থাকলে একটি যোগ করুন। Content type দিন `application/json`, template body-তে এটি লিখুন, আর সেভ করুন:

```json
{"status": "ok"}
```

![Template-ই পুরো উত্তর, কারণ mock-এর পেছনে কিছু নেই।](images/api-gateway/mapping-template.webp)

### ধাপ 1.4: Call করুন, তারপর deploy করুন

API ID page-এর ওপরে API-র নামের পাশে থাকে। Terminal-এ নিজের ID বসিয়ে API-র address সেভ করুন। এটি কিছু দেখাবে না:

```bash
API=https://YOUR-API-ID.execute-api.ap-southeast-1.amazonaws.com
```

এবার API-কে call করুন:

```bash
curl -i "$API/dev/health"
```

**403** ও `Forbidden` পাবেন, কারণ এখনো কোনো `dev` stage নেই। এবার deploy করুন:

1. **Deploy API** বেছে নিন। Stage হিসেবে **New stage** বেছে নিয়ে নাম হিসেবে `dev` দিন। তারপর **Deploy**।

![Deployment-এর জন্য একটি stage লাগে। এটি dev নামে নতুন stage তৈরি করে।](images/api-gateway/deploy.webp)

2. Console **Stages** খোলে। **Invoke URL** হলো এই stage-এর address।

![dev stage, তার address ও যে deployment এটি চালাচ্ছে।](images/api-gateway/stage-url.webp)

3. আবার call করুন, তারপর নেই এমন একটি path call করুন:

```bash
curl -i "$API/dev/health"
```

এবার যে path নেই, সেটি:

```bash
curl -i "$API/dev/nothing"
```

প্রথম call 200 ও `{"status": "ok"}` ফেরত দেয়। দ্বিতীয়টি দেয় 403 ও `Missing Authentication Token`। Message-টি বিভ্রান্ত করে: এর মানে প্রায়ই হলো **path বা method-টি সেখানে নেই**, আপনি token ভুলে গেছেন তা নয়।

এই terminal খোলা রাখুন। ল্যাবে একই window-তে `API`, আর পরে একটি token ব্যবহার হবে।

- [ ] `/health` 200 ফেরত দেয়
- [ ] দুটি 403-এর কারণই ব্যাখ্যা করতে পারেন

> **পরীক্ষার সূত্র:** REST API-র পরিবর্তন কোনো stage-এ **deploy** না করা পর্যন্ত live হয় না। সাধারণ ইঙ্গিত হলো "It works in the console test but not on the URL"।

## লেভেল 2: Lambda ও DynamoDB যোগ করুন

**লক্ষ্য:** একটি note সেভ করা ও আবার পড়া।

### Proxy ও non-proxy integration

| | Proxy integration | Non-proxy integration |
| --- | --- | --- |
| Backend কী পায় | পুরো request, একটি event হিসেবে | আপনার mapping template যা বানায়, শুধু সেটুকু |
| উত্তর কে বানায় | আপনার function: status, header ও body | API Gateway, আপনার setting অনুযায়ী |
| কোথায় ভালো | বেশির ভাগ Lambda function | কোনো AWS service-কে call করা, বা code ছাড়াই format বদলানো |

এই লেভেলে **Lambda proxy integration** ব্যবহার হবে। Event-এ `httpMethod`, `pathParameters` ও `body` request-টির বর্ণনা দেয়। Function-কে একটি `statusCode` ও **text** হিসেবে `body` ফেরত দিতে হয়। সেখানে object ফেরত দেওয়া 502-এর পরিচিত একটি কারণ।

**এখানে দুটি permission একসঙ্গে কাজ করে।** Function-এর **execution role** বলে function কী করতে পারবে, যেমন table-এ লেখা। এর **resource-based policy** বলে কে এটিকে call করতে পারবে, আর সেখানে API Gateway থাকতে হবে।

### ধাপ 2.1: Table তৈরি করুন

1. `DynamoDB` খুঁজে খুলুন, আর **Create table** বেছে নিন।
2. নাম দিন `dva-lab-notes`, আর partition key দিন **String** ধরনের `id`। Default setting রেখে দিন, যাতে প্রতিটি request অনুযায়ী খরচ হয়, তারপর তৈরি করুন।

### ধাপ 2.2: Role তৈরি করুন

1. **IAM**-এ **Roles**, তারপর **Create role** বেছে নিন। **AWS service** রেখে দিন, **Lambda** বেছে নিন, তারপর **Next**।
2. `AWSLambdaBasicExecutionRole`-এ টিক দিয়ে **Next** বেছে নিন। Role-এর নাম দিন `dva-lab-notes-role`, আর তৈরি করুন।
3. Role-টি খুলুন। **Add permissions**, তারপর **Create inline policy**, তারপর **JSON** বেছে নিন। নিজের account number দিয়ে এটি paste করুন:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["dynamodb:PutItem", "dynamodb:GetItem", "dynamodb:DeleteItem"],
      "Resource": "arn:aws:dynamodb:ap-southeast-1:111122223333:table/dva-lab-notes"
    }
  ]
}
```

4. **Next** বেছে নিন, policy-র নাম দিন `use-notes`, আর তৈরি করুন। Function-টি log লিখতে পারবে, আর শুধু এই একটি table-এ তিনটি action ব্যবহার করতে পারবে।

### ধাপ 2.3: Function তৈরি করুন

1. **Lambda**-তে একদম শুরু থেকে একটি event function তৈরি করুন। নাম দিন `dva-lab-notes`, আর নিচের runtime বেছে নিন।

::: python
**Python 3.13** বেছে নিন।
:::

::: node
**Node.js 24.x** বেছে নিন।
:::

2. **Additional settings** খুলুন। **ARM64 architecture** চালু করুন, আর **Custom execution role** চালু করুন। **Use existing role** বেছে নিয়ে `dva-lab-notes-role` select করুন ও সেভ করুন। তারপর function-টি তৈরি করুন।

> **Custom execution role ধাপটি বাদ দেবেন না।** কিছু account-এ default হলো এমন একটি নতুন role, যা প্রায় সব AWS service ব্যবহার করতে পারে।

3. **Code** tab-এ সবকিছু delete করে এটি বসান:

::: python
File-টি `lambda_function.py`:

```python
import json
import os

import boto3

table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])


def lambda_handler(event, context):
    if event["httpMethod"] == "POST":
        data = json.loads(event["body"])
        note = {"id": event["requestContext"]["requestId"], "title": data["title"]}
        table.put_item(Item=note)
    else:
        note = table.get_item(Key={"id": event["pathParameters"]["id"]}).get("Item")
    return {
        "statusCode": 200,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(note),
    }
```
:::

::: node
File-টি `index.mjs`:

```javascript
import { DynamoDBClient } from "@aws-sdk/client-dynamodb";
import { DynamoDBDocumentClient, GetCommand, PutCommand } from "@aws-sdk/lib-dynamodb";

const client = DynamoDBDocumentClient.from(new DynamoDBClient({}));
const TableName = process.env.TABLE_NAME;

export const handler = async (event) => {
  let note;
  if (event.httpMethod === "POST") {
    const { title } = JSON.parse(event.body);
    note = { id: event.requestContext.requestId, title };
    await client.send(new PutCommand({ TableName, Item: note }));
  } else {
    const { id } = event.pathParameters;
    ({ Item: note } = await client.send(new GetCommand({ TableName, Key: { id } })));
  }
  return {
    statusCode: 200,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(note ?? null),
  };
};
```
:::

4. **Deploy** বেছে নিন।
5. **Configuration** খুলুন। **Environment variables**-এ `TABLE_NAME` যোগ করুন, মান `dva-lab-notes`। **General configuration**-এ memory 256 MB ও timeout 10 সেকেন্ড করুন।

প্রতিটি request-এর `requestContext.requestId` আলাদা, তাই নতুন note-এর ID হিসেবে এটি সুবিধাজনক।

### ধাপ 2.4: API-র সঙ্গে যুক্ত করুন

1. API-র **Resources**-এ ফিরে যান। `/` select করে `notes` resource তৈরি করুন।
2. `/notes` select করে তার নিচে `{id}` নামে একটি resource তৈরি করুন। বন্ধনীর কারণে এটি একটি **path parameter**: client সেখানে যা দেয়, তা `pathParameters.id` হিসেবে আসে।
3. `/notes` select করে **Create method** বেছে নিন। **POST** ও **Lambda function** বেছে নিন, **Lambda proxy integration** চালু করুন, আর `dva-lab-notes` select করুন। তারপর method-টি তৈরি করুন।

![নীল বাক্সটি বলছে, console function-এর resource-based policy-তে API Gateway যোগ করে দেয়। তার নিচে integration timeout, 29 সেকেন্ড।](images/api-gateway/method-lambda.webp)

4. `/{id}` select করে একইভাবে একটি **GET** method তৈরি করুন।

![এ পর্যন্ত তৈরি resource-গুলো। Backend-এর বাক্সে এখন Lambda, proxy integration-সহ।](images/api-gateway/notes-tree.webp)

### ধাপ 2.5: Deploy করার আগে test করুন

1. `/notes`-এর নিচের **POST** method select করে **Test** tab খুলুন।
2. Request body-তে এটি লিখে **Test** বেছে নিন:

```json
{"title": "Buy milk"}
```

![Test tab কোনো stage নয়, কাজের কপিকে call করে। এটি API Gateway-র নিজের log-ও দেখায়।](images/api-gateway/test-tab.webp)

Console-এর test কাজ করে, কিন্তু client-রা এখনো route-টি ব্যবহার করতে পারে না। নিজে দেখতে প্রথমে `call` নামে একটি ছোট shortcut তৈরি করুন। এটি সঠিক content type দিয়ে `curl` চালায় ও header দেখায়। এই command শুধু shortcut-টি সেভ করে, তাই কিছু দেখাবে না:

```bash
call() { curl -i -H "Content-Type: application/json" "$@"; echo; }
```

এবার shortcut-টি দিয়ে একটি note সেভ করুন:

```bash
call "$API/dev/notes" -d '{"title": "Buy milk"}'
```

403 ও `Missing Authentication Token` পাবেন। **Deploy API** বেছে নিয়ে `dev` stage select করুন, আর একই command আবার চালান। এবার পাবেন 200 ও নতুন note।

উত্তর থেকে note-এর `id` copy করে সেভ করুন। এটি কিছু দেখাবে না:

```bash
ID=PASTE-THE-ID-HERE
```

Note-টি আবার পড়ুন:

```bash
call "$API/dev/notes/$ID"
```

- [ ] একটি note সেভ করে আবার পড়েছেন
- [ ] Test কাজ করার পরও প্রথম call কেন fail করল, তা বলতে পারেন

> **পরীক্ষার সূত্র:** **500** এলে আর function-এর log-এ কিছু না থাকলে, সাধারণত API Gateway-র function-টি invoke করার permission নেই। Console সেই permission নিজেই যোগ করে, কিন্তু CLI ও বেশির ভাগ template-এ তা লিখে দিতে হয়।

## লেভেল 3: ঠিকমতো error

**লক্ষ্য:** ভেতরের তথ্য না দেখিয়ে এমন error ফেরত দেওয়া, যা caller-কে সাহায্য করে।

### Status code-গুলোর মানে

| Status | কার কারণে | সাধারণ কারণ |
| --- | --- | --- |
| 400 | Caller | Request-টি ভুল |
| 401 বা 403 | Caller | Sign in করা নেই, বা permission নেই |
| 404 | Caller | Item-টি নেই |
| 429 | Caller | অনেক বেশি request |
| 500 | আপনার দিক | আপনার code একটি error ধরেছে, বা API Gateway function-টি invoke করতে পারেনি |
| 502 | আপনার দিক | Function fail করেছে, বা ভুল format ফেরত দিয়েছে |
| 504 | আপনার দিক | Backend integration timeout-এর চেয়ে ধীর ছিল |

Caller নিজে সমস্যাটি ঠিক করতে পারলে ভালো API পরিষ্কার message-সহ **4xx** ফেরত দেয়। আপনার দিকের error-এ এটি একটি request ID-সহ **5xx** ফেরত দেয়, আর বিস্তারিত log-এ রাখে।

Function-এর নিজের timeout যাই হোক, integration timeout default হিসেবে 29 সেকেন্ড।

### ধাপ 3.1: ভেঙে দেখুন

এমন text পাঠান যা JSON নয়:

```bash
call "$API/dev/notes" -d 'hello'
```

এমন একটি note চান যা নেই:

```bash
call "$API/dev/notes/no-such-note"
```

- প্রথম call **502** ও `Internal server error` ফেরত দেয়। কী ঠিক করতে হবে, caller তা বুঝতে পারে না। আপনার code যে error ধরে না, তা 502 হয়ে যায়।
- দ্বিতীয়টি 200 ও `null` ফেরত দেয়। এটিও ভুল: note না থাকলে 404 হওয়া উচিত।

502-এর আসল কারণ দেখতে function-এর **Monitor** tab খুলে **View CloudWatch logs** বেছে নিন।

### ধাপ 3.2: প্রতিটি পরিস্থিতি সামলান

Function-এর code বদলে এটি বসান, আর **Deploy** বেছে নিন:

::: python
File-টি `lambda_function.py`:

```python
import json
import logging
import os

import boto3

logger = logging.getLogger()
table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])
ORIGIN = os.environ.get("ALLOWED_ORIGIN")


class InvalidNote(Exception):
    pass


def save(note_id, data, replace=False):
    if not data.get("title"):
        raise InvalidNote("title is required")
    note = {"id": note_id, "title": data["title"], "content": data.get("content", "")}
    condition = {"ConditionExpression": "attribute_exists(id)"} if replace else {}
    try:
        table.put_item(Item=note, **condition)
    except table.meta.client.exceptions.ConditionalCheckFailedException:
        return None
    return note


def route(event):
    method = event["httpMethod"]
    request_id = event["requestContext"]["requestId"]
    note_id = (event["pathParameters"] or {}).get("id", request_id)
    if method == "GET":
        return 200, table.get_item(Key={"id": note_id}).get("Item")
    if method == "DELETE":
        reply = table.delete_item(Key={"id": note_id}, ReturnValues="ALL_OLD")
        return 200, reply.get("Attributes")
    data = json.loads(event["body"] or "{}")
    if method == "PUT":
        return 200, save(note_id, data, replace=True)
    return 201, save(note_id, data)


def lambda_handler(event, context):
    request_id = event["requestContext"]["requestId"]
    try:
        status, payload = route(event)
        if payload is None:
            status, payload = 404, {"message": "note not found"}
    except (InvalidNote, json.JSONDecodeError) as error:
        status, payload = 400, {"message": str(error)}
    except Exception:
        logger.exception("request %s failed", request_id)
        status, payload = 500, {"message": "something went wrong", "requestId": request_id}

    headers = {"Content-Type": "application/json", "X-Version": context.function_version}
    if ORIGIN:
        headers["Access-Control-Allow-Origin"] = ORIGIN
    return {"statusCode": status, "headers": headers, "body": json.dumps(payload)}
```
:::

::: node
File-টি `index.mjs`:

```javascript
import { DynamoDBClient } from "@aws-sdk/client-dynamodb";
import { DeleteCommand, DynamoDBDocumentClient, GetCommand, PutCommand } from "@aws-sdk/lib-dynamodb";

const client = DynamoDBDocumentClient.from(new DynamoDBClient({}));
const TableName = process.env.TABLE_NAME;
const ORIGIN = process.env.ALLOWED_ORIGIN;

class InvalidNote extends Error {}

async function save(id, { title, content = "" }, { replace = false } = {}) {
  if (!title) throw new InvalidNote("title is required");
  const note = { id, title, content };
  try {
    await client.send(new PutCommand({
      TableName,
      Item: note,
      ConditionExpression: replace ? "attribute_exists(id)" : undefined,
    }));
  } catch (error) {
    if (error.name === "ConditionalCheckFailedException") return undefined;
    throw error;
  }
  return note;
}

async function find(id) {
  const { Item } = await client.send(new GetCommand({ TableName, Key: { id } }));
  return Item;
}

async function remove(id) {
  const { Attributes } = await client.send(
    new DeleteCommand({ TableName, Key: { id }, ReturnValues: "ALL_OLD" }),
  );
  return Attributes;
}

async function route({ httpMethod, pathParameters, requestContext, body }) {
  const id = pathParameters?.id ?? requestContext.requestId;
  const data = () => JSON.parse(body || "{}");
  switch (httpMethod) {
    case "GET": return [200, await find(id)];
    case "DELETE": return [200, await remove(id)];
    case "PUT": return [200, await save(id, data(), { replace: true })];
    default: return [201, await save(id, data())];
  }
}

export const handler = async (event, context) => {
  const { requestId } = event.requestContext;
  let status, payload;
  try {
    [status, payload] = await route(event);
    if (!payload) [status, payload] = [404, { message: "note not found" }];
  } catch (error) {
    if (error instanceof InvalidNote || error instanceof SyntaxError) {
      [status, payload] = [400, { message: error.message }];
    } else {
      console.error(`request ${requestId} failed`, error);
      [status, payload] = [500, { message: "something went wrong", requestId }];
    }
  }
  const headers = { "Content-Type": "application/json", "X-Version": context.functionVersion };
  if (ORIGIN) headers["Access-Control-Allow-Origin"] = ORIGIN;
  return { statusCode: status, headers, body: JSON.stringify(payload) };
};
```
:::

- Caller-এর ভুলে **4xx** status ও একটি পরিষ্কার message যায়।
- আপনার দিকের error-এ **500** যায়। বিস্তারিত log-এ যায়, আর caller শুধু একটি request ID পায়, যা সাহায্য চাওয়ার সময় বলতে পারে।
- `X-Version` ও `ALLOWED_ORIGIN` লেভেল 5 ও 9-এর জন্য।

### ধাপ 3.3: PUT যোগ করে আবার চেষ্টা করুন

1. API-র **Resources**-এ `/{id}` select করে একই Lambda proxy integration দিয়ে একটি **PUT** method তৈরি করুন।
2. API-টি `dev`-এ deploy করুন, তারপর চালান:

```bash
call "$API/dev/notes" -d 'hello'
```

Title ছাড়া একটি note পাঠান:

```bash
call "$API/dev/notes" -d '{"content": "I forgot the title"}'
```

এমন একটি note চান যা নেই:

```bash
call "$API/dev/notes/no-such-note"
```

আপনার note-টি বদলান:

```bash
call "$API/dev/notes/$ID" -X PUT -d '{"title": "Buy oat milk"}'
```

400, 400, 404 ও 200 দেখার কথা। Lambda update হওয়ামাত্র function-এর নতুন code live হয়। শুধু নতুন `PUT` route-এর জন্য API deployment লেগেছে।

- [ ] প্রতিটি error-এ এখন মানানসই status ও message আছে

> **পরীক্ষার সূত্র:** Lambda proxy integration-এ **502** মানে function fail করেছে বা ভুল format ফেরত দিয়েছে। **504** মানে সময়মতো উত্তর দেয়নি।

## লেভেল 4: দরজাতেই ভুল request ফেরান

**লক্ষ্য:** function call-এর খরচ হওয়ার আগেই ভুল request থামানো।

### Model, validator ও gateway response

- **Model** হলো একটি JSON schema, যা API Gateway নাম দিয়ে চেনে। এটি সঠিক body কেমন, তা বলে।
- **Request validator** বলে কী যাচাই করতে হবে: body, parameter, নাকি দুটিই।
- API Gateway নিজে কোনো request ফেরালে, integration চলার আগেই, যা ফেরত দেয় সেটিই **gateway response**। এর status, header ও লেখা বদলানো যায়।

Content type দেখে model বেছে নেওয়া হয়। Client এমন content type পাঠালে যার কোনো model নেই, API Gateway body যাচাই বাদ দেয়। তাই code-এর ভেতরের যাচাইও রেখে দিন।

### ধাপ 4.1: সঠিক note-এর বর্ণনা দিন

1. API-র menu থেকে **Models**, তারপর **Create model** বেছে নিন। নাম দিন `Note`, content type `application/json`।
2. এই schema paste করে তৈরি করুন:

```json
{
  "$schema": "http://json-schema.org/draft-04/schema#",
  "title": "Note",
  "type": "object",
  "required": ["title"],
  "properties": {
    "title": { "type": "string", "minLength": 1, "maxLength": 100 },
    "content": { "type": "string", "maxLength": 5000 }
  }
}
```

![Model: title বাধ্যতামূলক, আর তাতে 1 থেকে 100টি অক্ষর থাকতে পারে।](images/api-gateway/model.webp)

### ধাপ 4.2: দুটি method-এ ব্যবহার করুন

1. **Resources**-এ `/notes`-এর নিচের **POST** select করুন। **Method request** tab-এ **Edit** বেছে নিন।
2. **Request validator**-এ **Validate body** বেছে নিন।
3. **Request body** খুলে **Add model** বেছে নিন, `application/json` লিখুন, আর `Note` select করুন। সেভ করুন।

![Validator বলে কী যাচাই করতে হবে, আর model বলে কোনটি সঠিক।](images/api-gateway/method-validate.webp)

4. `/{id}`-এর নিচের **PUT**-এর জন্যও একই কাজ করুন।

### ধাপ 4.3: আরও ভালো message দিন

Default হিসেবে API Gateway শুধু বলে `Invalid request body`।

1. Menu থেকে **Gateway responses** বেছে নিন, **Bad request body** select করুন, তারপর **Edit**।
2. `application/json`-এর template body বদলে এটি বসান ও সেভ করুন:

```json
{"message": $context.error.messageString, "hint": "Send JSON. Every note needs a title of 1 to 100 characters"}
```

![Body model-এর সঙ্গে না মিললে caller যে message পায়।](images/api-gateway/bad-body.webp)

3. API-টি `dev`-এ deploy করুন, তারপর চালান:

```bash
call "$API/dev/notes" -d '{"content": "I forgot the title"}'
```

Title হিসেবে একটি number পাঠান:

```bash
call "$API/dev/notes" -d '{"title": 42}'
```

একটি সঠিক note পাঠান:

```bash
call "$API/dev/notes" -d '{"title": "Second note"}'
```

Title ছাড়া note আবার পাঠান, তবে plain text হিসেবে:

```bash
curl -i -H "Content-Type: text/plain" "$API/dev/notes" -d '{"content": "No title"}'
```

প্রথম দুটি আপনার hint-সহ 400 ফেরত দেয়, আর function চলেইনি। তৃতীয়টি 201 দেয়। শেষেরটি `title is required`-সহ 400 দেয়: ওই content type-এর কোনো model ছিল না, তাই function-কেই ফেরাতে হয়েছে।

- [ ] Function না চালিয়েই একটি ভুল note ফেরানো হয়েছে

> **পরীক্ষার সূত্র:** "reject invalid requests **before** they reach the backend" মানে request validation, যা শুধু REST API-তে আছে।

## লেভেল 5: Test ও live আলাদা করুন

**লক্ষ্য:** `dev` ও `prod`-কে code-এর আলাদা version দেওয়া, তারপর live traffic-এর একটি অংশে পরিবর্তন পরীক্ষা করা।

### Stage variable, alias ও canary

**Stage variable** হলো এমন একটি setting, যা একটি stage-এর নিজস্ব। **Lambda alias** হলো একটি নাম, যা function-এর একটি version-কে দেখায়। Integration-এ variable-টি বসালে প্রতিটি stage তার নিজের alias-কে call করে:

```flow
Stage `dev`-এ `alias=dev` | Stage `prod`-এ `alias=prod`
Alias `dev` দেখায় `$LATEST`-কে | Alias `prod` দেখায় version 1-কে
```

**Canary** একটি stage-এর traffic-এর কিছু অংশ নতুন deployment বা অন্য stage variable-এ পাঠায়। ঠিকঠাক লাগলে **promote** করেন। খারাপ লাগলে delete করে দেন, আর সেটিই rollback।

প্রতিটি alias-এর **নিজের** resource-based policy আছে, তাই প্রতিটিকেই API Gateway-কে allow করতে হবে।

### ধাপ 5.1: একটি version publish করে দুটি alias বানান

1. Lambda-তে `dva-lab-notes` খুলে **Versions** tab থেকে নতুন version publish করুন। এটি version 1 হয়।
2. Function-এ ফিরে যান। **Aliases** tab-এ `dev` alias তৈরি করুন, যা `$LATEST`-কে দেখায়।
3. `prod` alias তৈরি করুন, যা version 1-কে দেখায়।

### ধাপ 5.2: API Gateway-কে প্রতিটি alias call করতে দিন

আগে `dev`, তারপর `prod`-এর জন্য এটি করুন:

1. Alias-টি খুলুন। **Configuration**, তারপর **Permissions** বেছে নিন। **Resource-based policy statements**-এ **Add permissions** বেছে নিন। Policy editor দেখলে **Add individual permissions** বেছে নিন।
2. **AWS service**, তারপর **API Gateway** বেছে নিন। এগুলো পূরণ করুন:

| ঘর | মান |
| --- | --- |
| Statement ID | `allow-notes-api` |
| Principal | `apigateway.amazonaws.com` |
| Source ARN | `arn:aws:execute-api:ap-southeast-1:111122223333:YOUR-API-ID/*/*/notes*` |
| Action | `lambda:InvokeFunction` |

![prod alias-এর permission। ওপরের path-এ alias-টি মিলিয়ে নিন।](images/api-gateway/alias-permission.webp)

Source ARN এই permission-কে এই API-র `/notes` route-গুলোতে সীমিত রাখে। এর অংশগুলো হলো API, stage, method ও path।

### ধাপ 5.3: Stage-কে alias বেছে নিতে দিন

1. API-র **Stages**-এ `dev` select করুন। **Stage variables** tab-এ `alias` variable যোগ করুন, মান `dev`।

![একটি stage variable। এটি শুধু এই stage-এর।](images/api-gateway/stage-variables.webp)

2. **Resources**-এ `/notes`-এর নিচের **POST** খুলুন। **Integration request** tab-এ **Edit** বেছে নিন।
3. Lambda function-এর জায়গায় এই লেখাটি বসিয়ে সেভ করুন:

```text
dva-lab-notes:${stageVariables.alias}
```

![এখানে console আপনার হয়ে permission যোগ করতে পারে না, তাই warning দেখায়। কাজটি আপনি ধাপ 5.2-এ করেছেন।](images/api-gateway/stage-variable-field.webp)

4. `/{id}`-এর নিচের **GET** ও **PUT**-এর জন্যও একই কাজ করুন। তারপর API-টি `dev`-এ deploy করুন।

### ধাপ 5.4: Live stage তৈরি করুন

1. **Stages**-এ **Create stage** বেছে নিন। নাম দিন `prod`, আর সবচেয়ে নতুন deployment select করুন।

![এখানে যে deployment বেছে নেবেন, নতুন stage সেটিই চালাবে। Cache বন্ধ রাখুন, কারণ এর খরচ ঘণ্টা হিসেবে।](images/api-gateway/stage-prod.webp)

2. `prod`-কে `alias` stage variable দিন, মান `prod`।
3. দুটি stage তুলনা করুন:

```bash
call "$API/dev/notes/$ID"
```

এবার `prod`:

```bash
call "$API/prod/notes/$ID"
```

`x-version` header দেখুন। `dev` উত্তর দেয় `$LATEST`, আর `prod` দেয় `1`। এখন থেকে নতুন code আগে `dev`-এ যায়। `prod` শুধু তখনই বদলায়, যখন আপনি তার alias সরান।

ল্যাব ছোট রাখতে এখানে দুটি stage একই table ব্যবহার করে। আসল system-এ test data ও live data আলাদা রাখা হয়, সাধারণত আলাদা account-এ।

### ধাপ 5.5: Canary release পরীক্ষা করুন

1. `prod` stage select করে **Canary** tab খুলুন, আর একটি canary তৈরি করুন। 50% দিন, আর `alias`-এর canary override দিন `dev`।

![Live traffic-এর অর্ধেক dev alias ব্যবহার করবে।](images/api-gateway/canary.webp)

![Canary চালু আছে। এটি শেষ করার দুটি উপায় Promote ও Delete।](images/api-gateway/canary-tab.webp)

2. `prod`-কে দশবার call করুন:

```bash
for i in 1 2 3 4 5 6 7 8 9 10; do
  curl -si "$API/prod/notes/$ID" | grep -i x-version
done
```

`1` ও `$LATEST`-এর মিশ্রণ দেখার কথা। ল্যাবটি পরীক্ষার সময় 20টির মধ্যে 13টি call version 1 পেয়েছিল, তাই ঠিক অর্ধেক আশা করবেন না।

3. **Canary** tab-এ **Delete** বেছে নিন। এটিই rollback।

- [ ] দুটি stage আলাদা version চালাচ্ছে
- [ ] Canary-কে traffic ভাগ করতে দেখেছেন, তারপর সেটি সরিয়েছেন

> **পরীক্ষার সূত্র:** **API stage**-এর canary request ভাগ করে API deployment-এর মধ্যে। Weight দেওয়া **Lambda alias** call ভাগ করে function version-এর মধ্যে। প্রশ্নটি কোনটি নিয়ে, তা পড়ে নিন।

## লেভেল 6: কে call করতে পারবে, ঠিক করুন

**লক্ষ্য:** token বাধ্যতামূলক করা, আর বিপজ্জনক route-টি IAM দিয়ে সুরক্ষিত করা।

### Route সুরক্ষিত করার চারটি উপায়

| পদ্ধতি | কখন ব্যবহার করবেন |
| --- | --- |
| IAM | Caller-এর AWS credentials আছে, যেমন অন্য AWS service |
| JWT authoriser | User-রা Cognito বা অন্য OpenID Connect provider দিয়ে sign in করে |
| Cognito user pool authoriser | User-রা Cognito দিয়ে sign in করে, REST API-তে |
| Lambda authoriser | নিজের logic লাগবে, বা token-টি JWT নয় |

**Lambda authoriser** এমন একটি function, যা একটি প্রশ্নের উত্তর দেয়: এই caller কি এগোতে পারবে? উত্তরে এটি একটি IAM policy দেয়। **Token** authoriser একটি header পায়। **Request** authoriser সব header ও parameter পায়।

API Gateway সেই policy **cache** করতে পারে, default হিসেবে 5 মিনিট। তখন caller-এর পরের request-এও একই policy ব্যবহার হয়, আর সেটি অন্য path-এ যেতে পারে। তাই caller যত path ব্যবহার করতে পারে, policy-তে সবগুলো থাকা উচিত।

> **পুরোনো উপকরণে ভিন্ন তথ্য আছে:** 2026 সালের নভেম্বর থেকে REST API-তে JWT authoriser ব্যবহার করা যায়। পুরোনো course ও প্রশ্নে বলা থাকে, শুধু HTTP API-তে এটি আছে।

### ধাপ 6.1: একটি token বানান

Terminal-এ একটি random token বানিয়ে তার hash দেখান:

```bash
TOKEN=$(openssl rand -hex 32)
```

এর hash দেখুন:

```bash
printf %s "$TOKEN" | openssl dgst -sha256 -r | cut -d ' ' -f 1
```

Hash-টি copy করুন। Function শুধু **hash** পায়। কেউ এর setting পড়লেও কাজে লাগানোর মতো কিছু পাবে না, কারণ hash থেকে token ফেরত পাওয়া যায় না। Token-টি শুধু এই terminal-এই আছে। এটি বন্ধ করলে নতুন একটি বানান, আর পরের ধাপের hash বদলে দিন।

### ধাপ 6.2: Authoriser function তৈরি করুন

1. IAM-এ Lambda-র জন্য আরেকটি role তৈরি করুন, শুধু `AWSLambdaBasicExecutionRole` দিয়ে। নাম হিসেবে `dva-lab-authorizer-role` দিন।
2. Lambda-তে একই runtime ও ARM64 দিয়ে `dva-lab-authorizer` function তৈরি করুন। **Custom execution role** চালু করে `dva-lab-authorizer-role` বেছে নিন।
3. এর code বদলে এটি বসান, আর **Deploy** বেছে নিন:

::: python
File-টি `lambda_function.py`:

```python
import hashlib
import os


def lambda_handler(event, context):
    headers = {name.lower(): value for name, value in event["headers"].items()}
    token = headers["authorization"].removeprefix("Bearer ")
    known = hashlib.sha256(token.encode()).hexdigest() == os.environ["TOKEN_HASH"]
    api_and_stage = "/".join(event["methodArn"].split("/")[:2])
    return {
        "principalId": "lab-client",
        "policyDocument": {
            "Version": "2012-10-17",
            "Statement": [{
                "Action": "execute-api:Invoke",
                "Effect": "Allow" if known else "Deny",
                "Resource": f"{api_and_stage}/*",
            }],
        },
    }
```
:::

::: node
File-টি `index.mjs`:

```javascript
import { createHash } from "node:crypto";

export const handler = async (event) => {
  const headers = new Headers(event.headers);
  const token = headers.get("authorization").replace(/^Bearer /, "");
  const known = createHash("sha256").update(token).digest("hex") === process.env.TOKEN_HASH;
  const apiAndStage = event.methodArn.split("/").slice(0, 2).join("/");
  return {
    principalId: "lab-client",
    policyDocument: {
      Version: "2012-10-17",
      Statement: [{
        Action: "execute-api:Invoke",
        Effect: known ? "Allow" : "Deny",
        Resource: `${apiAndStage}/*`,
      }],
    },
  };
};
```
:::

4. `TOKEN_HASH` environment variable যোগ করুন, মান হিসেবে hash-টি দিন।

Header-এর নাম বড় বা ছোট হাতের অক্ষরে আসতে পারে, তাই code সেই পার্থক্য ধরে না। Policy-তে **পুরো stage** আছে, তাই cache-এর সঙ্গে এটি ঠিকমতো কাজ করে।

### ধাপ 6.3: Route-গুলোতে যুক্ত করুন

1. API-র menu থেকে **Authorizers**, তারপর **Create authorizer** বেছে নিন। নাম দিন `check-token`, **Lambda** বেছে নিন, আর `dva-lab-authorizer` select করুন।

![API Gateway যাতে এই function-কে call করতে পারে, সেই permission console যোগ করে দেয়।](images/api-gateway/authorizer.webp)

2. Event payload হিসেবে **Request** বেছে নিন। Identity source হিসেবে **Header** বেছে নিয়ে `Authorization` লিখুন। Caching 300 সেকেন্ড রেখে তৈরি করুন।

![Identity source না থাকলে API Gateway function না চালিয়েই request ফিরিয়ে দেয়।](images/api-gateway/authorizer-payload.webp)

3. **Resources**-এ `/notes`-এর নিচের **POST**-এর **Method request** edit করুন। **Authorization** দিন `check-token`, আর সেভ করুন।

![Method-টিতে এখন সঠিক body-র সঙ্গে একটি token-ও লাগে।](images/api-gateway/method-authorizer.webp)

4. `/{id}`-এর নিচের **GET** ও **PUT**-এর জন্যও একই কাজ করুন। API-টি `dev`-এ deploy করুন।
5. `call` shortcut-টি বদলান, যাতে এটি আপনার token-ও পাঠায়। এটি কিছু দেখাবে না:

```bash
call() { curl -i -H "Content-Type: application/json" -H "Authorization: Bearer $TOKEN" "$@"; echo; }
```

এবার API-টি তিনভাবে call করুন। প্রথমে token ছাড়া, তাই `call` নয়, শুধু `curl` ব্যবহার করুন:

```bash
curl -i "$API/dev/notes/$ID"
```

তারপর ভুল token দিয়ে:

```bash
curl -i -H "Authorization: Bearer wrong" "$API/dev/notes/$ID"
```

তারপর সঠিক token দিয়ে, যা `call` নিজেই পাঠায়:

```bash
call "$API/dev/notes/$ID"
```

**401**, **403** ও **200** দেখার কথা:

- **401:** identity source হিসেবে যে header-এর নাম দেওয়া আছে, সেটি ছিল না। Authoriser না চালিয়েই API Gateway উত্তর দিয়েছে।
- **403:** authoriser চলেছে এবং `Deny` ফেরত দিয়েছে।

তিনটিই এখনো 200 দিলে এক মিনিট অপেক্ষা করুন। Deploy করার পর নিরাপত্তার পরিবর্তন stage-এ পৌঁছাতে একটু সময় লাগতে পারে।

### ধাপ 6.4: শুধু AWS identity-কে delete করতে দিন

1. `/{id}` select করে Lambda proxy integration দিয়ে একটি **DELETE** method তৈরি করুন। Function-এর ঘরে লিখুন `dva-lab-notes:${stageVariables.alias}`।
2. **Method request settings**-এ **Authorization** দিন **AWS IAM**। Method-টি তৈরি করে API-টি `dev`-এ deploy করুন।
3. Signature ছাড়া call করুন:

```bash
curl -i -X DELETE "$API/dev/notes/$ID"
```

403 ও `Missing Authentication Token` পাবেন, আর এবার message-টি সঠিক। এখন caller-কে AWS credentials দিয়ে request **sign** করতে হবে।

4. এবার console থেকে দরকার নেই এমন একটি note delete করুন। `call "$API/dev/notes" -d '{"title": "Delete me"}'` দিয়ে একটি তৈরি করে তার ID copy করুন। **DELETE** method-এর **Test** tab খুলে `id` পূরণ করুন। Stage variable `alias`-এ `dev` দিন, আর **Test** বেছে নিন।

![Test tab কোনো stage ব্যবহার করে না, তাই stage variable-এর মান দিতে হয়।](images/api-gateway/delete-test.webp)

**Test tab authorisation বাদ দেয়।** এটি প্রমাণ করে integration কাজ করে, route সুরক্ষিত তা নয়। আসল sign করা request পাঠাতে [CLI version-এর](api-gateway.bn.html) ধাপ 6.4 ব্যবহার করুন।

### ধাপ 6.5: Live stage ভুলবেন না

পরিবর্তনগুলো শুধু `dev`-এ deploy করেছেন। `prod` এখনো তার পুরোনো snapshot চালাচ্ছে, যেখানে token লাগে না:

```bash
curl -i "$API/prod/notes/$ID"
```

এটি 200 ফেরত দেয়। API-টি `prod`-এ deploy করুন, এক মিনিট অপেক্ষা করুন, আর আবার চালান। এবার 401 আসে। নিরাপত্তার পরিবর্তন কোনো stage-কে তখনই রক্ষা করে, যখন সেটি সেখানে deploy করেন।

- [ ] 401 ও 403 দেখেছেন, আর পার্থক্যটি ব্যাখ্যা করতে পারেন
- [ ] Test tab কেন route সুরক্ষিত থাকার প্রমাণ দিতে পারে না, তা জানেন

> **পরীক্ষার সূত্র:** একই account-এ IAM caller-এর `Allow` লাগে নিজের policy বা API-র resource policy, **যেকোনো একটি** থেকে। অন্য account থেকে হলে **দুটি** থেকেই লাগে।

## লেভেল 7: কত ঘন ঘন call করবে, সীমিত করুন

**লক্ষ্য:** একটি client-কে quota-সহ key দেওয়া, আর 429 দেখা।

### API key ও usage plan

**API key** বলে কোন client call করছে। **Usage plan** ঠিক করে সেই client কত দ্রুত ও কতবার call করতে পারবে।

| Setting | কী সীমিত করে |
| --- | --- |
| Rate | প্রতি সেকেন্ডে নিয়মিত request-এর সংখ্যা |
| Burst | একসঙ্গে কতগুলো request আসতে পারে |
| Quota | প্রতি দিন, সপ্তাহ বা মাসের মোট সংখ্যা |

পুরো stage, একটি method এবং একটি Region-এ পুরো account-এর জন্যও সীমা আছে। যেকোনোটির বেশি হলে request **429** পায়।

> API key নিরাপত্তার ব্যবস্থা **নয়**। এটি সীমা ও billing-এর জন্য client-কে চেনায়। তাই এই route-এ এখনো token লাগে।

### ধাপ 7.1: একটি key ও ছোট একটি quota তৈরি করুন

1. API Gateway-র মূল menu থেকে **API keys**, তারপর **Create API key** বেছে নিন। নাম দিন `dva-lab-client`, **Auto generate** রেখে সেভ করুন।

![API Gateway-কেই key বানাতে দিন।](images/api-gateway/api-key.webp)

2. **Usage plans**, তারপর **Create usage plan** বেছে নিন। নাম হিসেবে `dva-lab-free` দিন, আর সীমাগুলো এভাবে পূরণ করুন:

| ঘর | মান |
| --- | --- |
| Rate | 2 |
| Burst | 5 |
| Requests (Quota-র নিচে) | 5, **Per day** |

তারপর **Create usage plan** চাপুন।

![খুব ছোট একটি plan, যাতে শেষ করে দেখতে পারেন।](images/api-gateway/plan.webp)

3. Plan-টি খুলুন। **Associated stages**-এ `dva-lab-notes`-এর `dev` stage যোগ করুন। **Associated API keys**-এ `dva-lab-client` যোগ করুন।

![Plan-টি এখন একটি key-কে একটি stage-এর সঙ্গে যুক্ত করেছে, আজ আর 5টি request বাকি।](images/api-gateway/plan-key.webp)

4. API-র **Resources**-এ `/notes`-এর নিচের **POST**-এর **Method request** edit করুন। **API key required**-এ টিক দিয়ে সেভ করুন। API-টি `dev`-এ deploy করুন।

### ধাপ 7.2: Quota শেষ করুন

প্রথমে key ছাড়া API-টি call করুন:

```bash
call "$API/dev/notes" -d '{"title": "No key"}'
```

403 ও `Forbidden` পাবেন, কারণ এই route-এ এখন key লাগে।

এবার terminal-এ আপনার key সেভ করুন। **API keys** page থেকে key-এর মান copy করুন, তারপর এই command চালান। এটি কিছু না দেখিয়ে আপনার জন্য অপেক্ষা করবে:

```bash
read -rs KEY
```

Key-টি paste করে Enter চাপুন। Paste করার সময় key দেখা যাবে না, আর এটি আপনার command history-তেও থাকবে না।

এবার `call` shortcut-টি বদলান, যাতে এটি key-ও পাঠায়। এটি কিছু দেখাবে না:

```bash
call() { curl -i -H "Content-Type: application/json" -H "Authorization: Bearer $TOKEN" -H "x-api-key: $KEY" "$@"; echo; }
```

এটি দিয়ে 8টি note সেভ করুন:

```bash
for i in 1 2 3 4 5 6 7 8; do
  call -s "$API/dev/notes" -d "{\"title\": \"Note $i\"}" | grep HTTP
  sleep 1
done
```

প্রায় পাঁচটি call 201 দেয়, তারপর **429** দেখবেন। নতুন key 403 দিলে কয়েক মিনিট অপেক্ষা করুন। সীমাগুলো best-effort ভিত্তিতে কাজ করে, তাই দু-একটি বাড়তি call পার হয়ে যেতে পারে।

### ধাপ 7.3: Quota বাড়ান

Usage plan খুলে edit করুন, আর quota প্রতিদিন 1,000 request করুন।

**এটি সঙ্গে সঙ্গে কাজ করে না।** ল্যাবটি পরীক্ষার সময় console সঙ্গে সঙ্গেই 995টি request বাকি দেখিয়েছিল, কিন্তু call-গুলো আরও প্রায় দশ মিনিট 429 পেয়েছিল। লেভেল 8-এ চলে যান, সেখানে key লাগে না।

- [ ] Quota শেষ করেছেন, 429 দেখেছেন, আর সীমা বাড়িয়েছেন

> **পরীক্ষার সূত্র:** 429 পেলে client-এর উচিত **exponential backoff and jitter** দিয়ে অপেক্ষা করে আবার চেষ্টা করা। "Different limits for each customer" মানে API key ও usage plan, যা শুধু REST API-তে আছে।

## লেভেল 8: Function ছাড়াই ধীর কাজ গ্রহণ করুন

**লক্ষ্য:** request সরাসরি queue-তে রাখা, আর সঙ্গে সঙ্গে উত্তর দেওয়া।

### Asynchronous API ও mapping template

অনেক note import করতে 29 সেকেন্ডের integration timeout-এর চেয়ে বেশি সময় লাগতে পারে। তাই কাজটি গ্রহণ করুন, **202 Accepted** উত্তর দিন, আর কাজটি পরে করুন। API Gateway নিজেই SQS-কে call করতে পারে, মাঝে কোনো function লাগে না।

```flow
Client `POST /imports` পাঠায়
API Gateway যাচাই করে **queue**-তে রাখে
Client সঙ্গে সঙ্গে 202 পায়
**Importer** function queue পড়ে note-গুলো সেভ করে
```

এটি একটি **non-proxy** integration, তাই কী পাঠানো হবে আর কী ফেরত আসবে, দুটিই আপনি ঠিক করেন:

- **Mapping template** format বদলায়। এটি VTL-এ লেখা হয়। `$input.body` হলো client-এর body, আর `$util.urlEncode` সেটিকে form-এ রাখার উপযোগী করে।
- যে content type-এর template নেই, তার কী হবে তা বলে **passthrough**। **Never** সেটিকে **415** দিয়ে ফিরিয়ে দেয়।
- SQS-কে call করতে API Gateway এই **execution role** ব্যবহার করে।
- Integration response-এর **status pattern** backend-এর status-এর সঙ্গে মেলানো হয়। এটি না থাকলে failed call-কেও সফল মনে হতে পারে।

### ধাপ 8.1: দুটি queue তৈরি করুন

1. **SQS**-এ `dva-lab-imports-dlq` নামে একটি standard queue তৈরি করুন। Default setting রেখে দিন।
2. `dva-lab-imports` নামে আরেকটি standard queue তৈরি করুন। Visibility timeout 60 সেকেন্ড দিন। **Dead-letter queue** চালু করে `dva-lab-imports-dlq` বেছে নিন, আর maximum receives দিন 3।

![তিনবার fail করলে message-টি dead-letter queue-তে চলে যায়।](images/api-gateway/queue-dlq.webp)

### ধাপ 8.2: API Gateway-কে message পাঠাতে দিন

1. IAM-এ একটি role তৈরি করুন। **AWS service** রেখে use case হিসেবে **API Gateway** বেছে নিন। IAM এমন একটি policy যোগ করে, যা API Gateway-কে log লিখতে দেয়। লেভেল 10-এ এটি লাগবে। Role-এর নাম হিসেবে `dva-lab-gateway-role` দিন।
2. Role-টি খুলে নিজের account number দিয়ে এই inline policy যোগ করুন। নাম দিন `send-imports`:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "sqs:SendMessage",
      "Resource": "arn:aws:sqs:ap-southeast-1:111122223333:dva-lab-imports"
    }
  ]
}
```

![এক role-এর দুটি কাজ: log লেখা, আর একটি queue-তে message পাঠানো।](images/api-gateway/gateway-role.webp)

### ধাপ 8.3: Route যোগ করুন

1. API-র **Models**-এ `Import` নামে একটি model তৈরি করুন, content type `application/json`:

```json
{
  "$schema": "http://json-schema.org/draft-04/schema#",
  "title": "Import",
  "type": "object",
  "required": ["notes"],
  "properties": {
    "notes": {
      "type": "array",
      "minItems": 1,
      "maxItems": 25,
      "items": {
        "type": "object",
        "required": ["title"],
        "properties": {
          "title": { "type": "string", "minLength": 1, "maxLength": 100 },
          "content": { "type": "string", "maxLength": 5000 }
        }
      }
    }
  }
}
```

2. **Resources**-এ `/imports` resource তৈরি করুন, আর তাতে একটি **POST** method তৈরি করুন। **AWS service** বেছে নিয়ে এগুলো পূরণ করুন:

| ঘর | মান |
| --- | --- |
| AWS Region | `ap-southeast-1` |
| AWS service | **Simple Queue Service (SQS)** |
| AWS subdomain | খালি রাখুন |
| HTTP method | **POST** |
| Action type | **Use path override** |
| Path override | `111122223333/dva-lab-imports` |
| Execution role | `arn:aws:iam::111122223333:role/dva-lab-gateway-role` |

![SQS queue-এর path হলো account number ও queue-এর নাম।](images/api-gateway/sqs-integration.webp)

3. **Create method** চাপুন। পরের ধাপগুলোতে এই নতুন method-টিই edit করবেন।
4. **Method request** tab-এ **Edit** চাপুন। Queue-তে যাওয়ার আগে client-এর request ঠিক আছে কি না, তা এই setting-গুলো দেখে। এগুলো পূরণ করে সেভ করুন:

| ঘর | মান |
| --- | --- |
| Authorization | `check-token` |
| Request validator | **Validate body** |
| Request body: content type | `application/json` |
| Request body: model | `Import` |

5. **Integration request** tab-এ **Edit** চাপুন। API Gateway SQS-কে কী পাঠাবে, তা এখানে ঠিক হয়। **Request body passthrough**-এ **Never** বেছে নিন। তাহলে যে request-এর জন্য কোনো template মেলে না, তা ফিরিয়ে দেওয়া হবে।
6. একই page-এ **URL request headers parameters** খুলে **Add request header parameter** চাপুন। **Name** ঘরে `Content-Type` লিখুন। **Mapped from** ঘরে single quote-সহ এই মানটি লিখুন:

```text
'application/x-www-form-urlencoded'
```

Single quote দেখে API Gateway বোঝে যে এটি হুবহু এই লেখা, request-এর কোনো অংশের নাম নয়।

![SQS একটি form আশা করে, তাই API Gateway content type বদলে দেয়।](images/api-gateway/sqs-header.webp)

7. একই page-এ **Mapping templates** খুলুন। Content type হিসেবে `application/json` লিখুন, template body-তে এটি বসান, আর সেভ করুন:

```text
Action=SendMessage&MessageBody=$util.urlEncode($input.body)
```

![এই এক লাইন client-এর JSON-কে SQS request-এ বদলে দেয়।](images/api-gateway/sqs-template.webp)

### ধাপ 8.4: উত্তর ঠিক করুন

1. **Method response** tab-এ **202** status দিয়ে একটি response তৈরি করুন।
2. **Integration response** tab-এ default response delete করে নতুন একটি তৈরি করুন। HTTP status regex-এ লিখুন `2\d{2}`, আর method response status হিসেবে **202** বেছে নিন।

![SQS থেকে শুধু 2xx উত্তর এলেই তা 202 হয়।](images/api-gateway/integration-response.webp)

3. নতুন response-টি edit করুন। `application/json`-এর জন্য একটি mapping template যোগ করে সেভ করুন:

```json
{"status": "accepted", "importId": "$context.requestId"}
```

4. API-টি `dev`-এ deploy করুন।

### ধাপ 8.5: Importer তৈরি করুন

1. IAM-এ `AWSLambdaSQSQueueExecutionRole` দিয়ে Lambda-র জন্য একটি role তৈরি করুন। নাম হিসেবে `dva-lab-importer-role` দিন। নিজের account number দিয়ে এই inline policy যোগ করে নাম দিন `save-notes`:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "dynamodb:PutItem",
      "Resource": "arn:aws:dynamodb:ap-southeast-1:111122223333:table/dva-lab-notes"
    }
  ]
}
```

2. Lambda-তে একই runtime ও ARM64 দিয়ে `dva-lab-importer` function তৈরি করুন। **Custom execution role** চালু করে `dva-lab-importer-role` বেছে নিন।
3. এর code বদলে এটি বসান, আর **Deploy** বেছে নিন:

::: python
File-টি `lambda_function.py`:

```python
import json
import os

import boto3

table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])


def lambda_handler(event, context):
    for record in event["Records"]:
        for number, note in enumerate(json.loads(record["body"])["notes"]):
            note_id = f"{record['messageId']}-{number}"
            table.put_item(Item={"id": note_id, "title": note["title"], "content": note.get("content", "")})
            print("imported", note_id)
```
:::

::: node
File-টি `index.mjs`:

```javascript
import { DynamoDBClient } from "@aws-sdk/client-dynamodb";
import { DynamoDBDocumentClient, PutCommand } from "@aws-sdk/lib-dynamodb";

const client = DynamoDBDocumentClient.from(new DynamoDBClient({}));

export const handler = async (event) => {
  for (const { messageId, body } of event.Records) {
    for (const [number, { title, content = "" }] of JSON.parse(body).notes.entries()) {
      const id = `${messageId}-${number}`;
      await client.send(new PutCommand({
        TableName: process.env.TABLE_NAME,
        Item: { id, title, content },
      }));
      console.log("imported", id);
    }
  }
};
```
:::

4. `TABLE_NAME` environment variable যোগ করুন, মান `dva-lab-notes`, আর timeout 10 সেকেন্ড করুন।
5. **Add trigger**, তারপর **SQS** বেছে নিন। `dva-lab-imports` select করুন, batch size 1 দিন, আর যোগ করুন। Function একবারে একটি import পায়, তাই একটি খারাপ import অন্যটিকে আটকাতে পারে না।

SQS একটি message একাধিকবার দিতে পারে। প্রতিটি note-এর ID আসে message ID ও তার অবস্থান থেকে, তাই আবার এলে একই note-ই আবার লেখা হয়, নকল তৈরি হয় না।

### ধাপ 8.6: একটি import পাঠান

দুটি note সহ একটি import পাঠান:

```bash
call "$API/dev/imports" -d '{"notes": [{"title": "Imported one"}, {"title": "Imported two"}]}'
```

একটি খালি import পাঠান:

```bash
call "$API/dev/imports" -d '{"notes": []}'
```

JSON-এর বদলে plain text পাঠান:

```bash
curl -i -H "Authorization: Bearer $TOKEN" -H "Content-Type: text/plain" "$API/dev/imports" -d 'hello'
```

সঙ্গে সঙ্গে **202**, তারপর খালি import-এর জন্য **400**, তারপর **415** দেখার কথা। DynamoDB-তে **Explore items** খুলে `dva-lab-notes` বেছে নিন। কয়েক সেকেন্ড পরে দুটি note-ই চলে আসে।

![Imported one ও Imported two table-এ আছে। এগুলো গ্রহণ করতে কোনো function লাগেনি।](images/api-gateway/imported-notes.webp)

- [ ] Client 202 পেয়েছে, আর note-গুলো পরে এসেছে
- [ ] এই route-এ কেন কোনো function নেই, তা ব্যাখ্যা করতে পারেন

> **পরীক্ষার সূত্র:** কাজটি integration timeout-এর চেয়ে বেশি সময় নিলে Lambda timeout বাড়াবেন না। 202 ফেরত দিন, আর কাজটি SQS বা Step Functions দিয়ে করুন।

## লেভেল 9: Web page থেকে call করুন

**লক্ষ্য:** একটি CORS error তৈরি করা, আর পুরোটা ঠিক করা।

### CORS কী

Browser একটি page-কে তার নিজের site অবাধে call করতে দেয়। **ভিন্ন origin**-এ (অন্য domain, port বা protocol) call করতে হলে সেই server-এর permission লাগে, যা CORS header দিয়ে দেওয়া হয়। `curl`-এর মতো tool এটি যাচাই করে না, তাই একটি API terminal-এ কাজ করেও page-এ fail করতে পারে।

অনেক call-এর আগে browser `OPTIONS` method দিয়ে একটি **preflight** request পাঠায়। এটি জানতে চায় কোন method ও header চলবে। এতে কখনো token থাকে না, তাই এতে **কোনো authorisation** রাখা যাবে না।

REST API ও proxy integration-এ তিন পক্ষকে header-টি পাঠাতে হয়:

| উত্তর | কে `Access-Control-Allow-Origin` যোগ করে |
| --- | --- |
| Preflight | একটি `OPTIONS` method, সাধারণত mock |
| সাধারণ উত্তর | আপনার function |
| API Gateway-র নিজের error, যেমন 401 বা 429 | একটি gateway response |

শেষেরটি বাদ গেলে, আসল সমস্যা মেয়াদ শেষ হওয়া token হলেও page একটি CORS error দেখে।

### ধাপ 9.1: ছোট একটি page বানান

নতুন একটি খালি folder-এ এটি `page.html` নামে সেভ করুন:

```html
<!DOCTYPE html>
<html lang="en">
<meta charset="utf-8">
<title>Notes</title>
<h1>Add a note</h1>
<form>
  <p><label>Stage address <input name="url" size="70" required></label></p>
  <p><label>Token <input name="token" type="password" required></label></p>
  <p><label>API key <input name="key" type="password" required></label></p>
  <p><label>Title <input name="title"></label></p>
  <button>Save</button>
</form>
<pre></pre>
<script>
  const form = document.querySelector("form");
  const result = document.querySelector("pre");
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const { url, token, key, title } = Object.fromEntries(new FormData(form));
    try {
      const response = await fetch(`${url}/notes`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
          "x-api-key": key,
        },
        body: JSON.stringify({ title }),
      });
      result.textContent = `${response.status} ${await response.text()}`;
    } catch (error) {
      result.textContent = `The browser blocked the call: ${error.message}`;
    }
  });
</script>
</html>
```

Page-টি token কখনো জমা রাখে না। Page-এর code-এ কখনো token লিখবেন না: প্রত্যেক visitor তা পড়তে পারবে।

ওই folder-এ **দ্বিতীয় একটি terminal** খুলে port 8000-এ যেকোনো ছোট web server চালু করুন। যেমন `python3 -m http.server 8000 --bind 127.0.0.1`, বা `npx http-server -p 8000 -a 127.0.0.1`। তারপর `http://localhost:8000/page.html` খুলুন।

আপনার `dev` stage-এর address ও API key paste করুন। Token-এর জন্য প্রথম terminal-এ `echo "$TOKEN"` চালান। একটি title লিখে **Save** চাপুন। Page বলে browser call-টি আটকে দিয়েছে, আর developer tools (F12)-এ CORS-এর কথা থাকে।

### ধাপ 9.2: CORS চালু করুন

1. **Resources**-এ `/notes` select করে **Enable CORS** বেছে নিন।
2. তিনটি gateway response-এই টিক দিন, আর **POST**-এ টিক দিন। Header ও origin পূরণ করে সেভ করুন:

| ঘর | মান |
| --- | --- |
| Access-Control-Allow-Headers | `Content-Type,Authorization,X-Api-Key` |
| Access-Control-Allow-Origin | `http://localhost:8000` |

![একটি form-ই OPTIONS method বানায়, আর API Gateway-র নিজের error-এ header যোগ করে।](images/api-gateway/cors.webp)

3. `/{id}`-এর জন্যও একই কাজ করুন, আর **GET** ও **PUT**-এ টিক দিন।
4. API-টি `dev`-এ deploy করে নিজেই একটি preflight পাঠান:

```bash
curl -i -X OPTIONS "$API/dev/notes" \
  -H "Origin: http://localhost:8000" \
  -H "Access-Control-Request-Method: POST"
```

এটি তিনটি `access-control-allow` header-সহ 200 ফেরত দেয়। এই ধাপের আগে 403 দিত, কারণ কোনো `OPTIONS` method ছিল না।

Page-এ আবার **Save** চাপুন। এখনো আটকে আছে, কিন্তু table দেখুন: note-টি **সেভ হয়েছে**। Call-টি চলেছে, কিন্তু উত্তরে CORS header ছিল না, তাই browser সেটি page-এর কাছ থেকে লুকিয়ে রেখেছে।

### ধাপ 9.3: Function-এ header যোগ করুন

Proxy integration-এ console সাধারণ উত্তরে header-টি যোগ করতে পারে না। `ALLOWED_ORIGIN` দেওয়া থাকলে লেভেল 3-এর code সেটি যোগ করে।

1. Lambda-তে `dva-lab-notes` খুলুন। `ALLOWED_ORIGIN` environment variable যোগ করুন, মান `http://localhost:8000`।
2. Page-এ আরেকবার **Save** চাপুন, তারপর খালি title দিয়ে চেষ্টা করুন। প্রথমে 201, তারপর পড়া যায় এমন একটি 400 দেখবেন।
3. ফিরিয়ে দেওয়া request-এও header আছে কি না দেখুন:

```bash
curl -i "$API/dev/notes/$ID"
```

401-এ এখন `access-control-allow-origin` আছে। Ctrl+C দিয়ে web server বন্ধ করুন।

- [ ] Page থেকে note সেভ করা যায়
- [ ] Page error-এর message-ও পড়তে পারে

> **পরীক্ষার সূত্র:** "works in curl, fails in the browser" মানে CORS। REST API ও proxy integration-এ আসল উত্তরে header ফেরত দেয় **function**। HTTP API-তে একটি setting থেকে API Gateway-ই তা যোগ করে।

## লেভেল 10: কাজ করতে দেখুন

**লক্ষ্য:** কোন request fail করছে, আর API নাকি backend ধীর, তা খুঁজে বের করা।

### Log, metric ও caching

| Tool | এটি কী জানায় |
| --- | --- |
| Access log | প্রতিটি request-এর জন্য এক লাইন, আপনার বেছে নেওয়া field-সহ |
| Execution log | API Gateway-র ভেতরের প্রতিটি ধাপ, error খোঁজার জন্য |
| `Latency` metric | Request পাওয়া থেকে উত্তর দেওয়া পর্যন্ত সময় |
| `IntegrationLatency` metric | এর যে অংশ backend-এর অপেক্ষায় কেটেছে |
| `4XXError` ও `5XXError` metric | Caller-এর ভুল, আর আপনার দিকের error |
| X-Ray | একটি request কোন কোন service-এর মধ্য দিয়ে গেছে, তার মানচিত্র |

দুটি latency-ই বেশি হলে function দেখুন। শুধু `Latency` বেশি হলে API Gateway দেখুন, যেমন ধীর একটি authoriser।

**Caching।** REST API-র stage উত্তর জমা রেখে backend-কে call না করেই ফেরত দিতে পারে। Default হিসেবে এটি শুধু `GET` method cache করে, 300 সেকেন্ডের জন্য। সর্বোচ্চ 3,600 সেকেন্ড, আর 0 দিলে বন্ধ হয়। উত্তর কোনো header বা query string-এর ওপর নির্ভর করলে সেটি **cache key**-তে যোগ করুন, নইলে একজন user অন্যজনের উত্তর দেখতে পারে। Cache-এর খরচ ঘণ্টা হিসেবে, তাই এই ল্যাবে এটি চালু করা হয় না।

### ধাপ 10.1: API Gateway-কে log লিখতে দিন

একটি Region-এর সব API একটি role-ই ব্যবহার করে।

1. API Gateway-র মূল menu থেকে **Settings** বেছে নিয়ে CloudWatch log role দেখুন। **আগে থেকেই কোনো role থাকলে সেটি বদলাবেন না**, আর পরের ধাপ বাদ দিন।
2. Logging setting edit করে `arn:aws:iam::111122223333:role/dva-lab-gateway-role` লিখুন ও সেভ করুন।

![এই setting একটি API-র জন্য নয়, এই Region-এ পুরো account-এর জন্য।](images/api-gateway/log-role.webp)

### ধাপ 10.2: Access log চালু করুন

1. CloudWatch-এ `dva-lab-api-access` নামে একটি log group তৈরি করুন, retention 7 দিন।
2. API-র **Stages**-এ `dev` select করুন। **Logs and tracing** খুঁজে **Edit** বেছে নিন।
3. CloudWatch logs-এ **Errors only** বেছে নিন। **Access logging** চালু করে নিজের account number দিয়ে এই destination লিখুন:

```text
arn:aws:logs:ap-southeast-1:111122223333:log-group:dva-lab-api-access
```

4. এই log format এক লাইনে paste করে সেভ করুন:

```json
{"requestId":"$context.requestId","route":"$context.httpMethod $context.resourcePath","status":"$context.status","total":"$context.responseLatency","backend":"$context.integrationLatency","error":"$context.error.message"}
```

![প্রতিটি request log group-এ এক লাইন JSON লিখবে।](images/api-gateway/access-log.webp)

এখানে **X-Ray tracing** বন্ধ রাখুন, কারণ এর জন্য console আরেকটি IAM role তৈরি করবে। `Authorization` header বা পুরো request body কখনো log করবেন না, কারণ তাতে গোপন ও ব্যক্তিগত তথ্য থাকতে পারে।

### ধাপ 10.3: Log-কে প্রশ্ন করুন

এক মিনিট অপেক্ষা করে কিছু traffic তৈরি করুন:

```bash
for i in 1 2 3; do call "$API/dev/notes/$ID"; done
```

একটি note save করুন:

```bash
call "$API/dev/notes" -d '{"title": "For the log"}'
```

এমন একটি note চান যা নেই:

```bash
call "$API/dev/notes/no-such-note"
```

Token ছাড়া call করুন:

```bash
curl -i "$API/dev/notes/$ID"
```

CloudWatch-এ **Logs Insights** খুলুন, `dva-lab-api-access` select করুন, আর এটি চালান:

```sql
filter ispresent(route)
| stats count() as requests, avg(`total`) as totalMs, avg(backend) as backendMs by route, status
```

এই query-র ভাষায় `total` একটি সংরক্ষিত শব্দ, তাই এতে backtick লাগে। না দিলে গড়টি খালি আসে।

![চারটি দল। 401-এর কোনো backend সময় নেই, কারণ API Gateway একাই উত্তর দিয়েছে।](images/api-gateway/log-query.webp)

### ধাপ 10.4: Alarm তৈরি করুন

1. CloudWatch-এ **Alarms** খুলে একটি alarm তৈরি করুন। Metric হিসেবে **ApiGateway**, **By Stage**, তারপর `dva-lab-notes` ও `dev` stage-এর `5XXError` বেছে নিন।
2. Statistic দিন **Sum** ও period 1 মিনিট। শর্ত দিন 1-এর **Greater/Equal**।

![এক মিনিটে একটি error-ই যথেষ্ট। আসল system-এ কয়েকটি পর্যন্ত মেনে নেওয়া হয়।](images/api-gateway/alarm-condition.webp)

3. Notification সরিয়ে দিন, alarm-এর নাম দিন `dva-lab-api-errors`, আর তৈরি করুন।
4. ইচ্ছা করে একটি error ঘটান। Lambda-তে `dva-lab-notes` খুলে **Throttle**, তারপর **Confirm** বেছে নিন।

![Throttle function-এর reserved concurrency 0 করে দেয়, তাই প্রতিটি call fail করে।](images/api-gateway/throttle.webp)

5. API-কে তিনবার call করুন:

```bash
for i in 1 2 3; do call "$API/dev/notes/$ID"; done
```

প্রতিটি call 500 ফেরত দেয়। এক-দুই মিনিট অপেক্ষা করে alarm-টি refresh করুন।

![Alarm বেজেছে। এটি caller-এর ভুল নয়, আপনার দিকের error দেখে।](images/api-gateway/alarm-on.webp)

6. **Throttle তুলে নিন।** Function-এর **Configuration**-এ **Concurrency** খুলে **Edit**, তারপর **Use unreserved account concurrency** বেছে নিয়ে সেভ করুন। API আবার 200 দিচ্ছে কি না দেখুন।

4xx error-এর alarm অকারণে বারবার বাজে, কারণ caller-রাই এগুলো ঘটায়। আসল alarm একটি SNS topic দিয়ে কাউকে জানাতও।

- [ ] আপনার query সফল call, না থাকা note ও না থাকা token আলাদা করেছে
- [ ] Alarm বেজেছে, আর throttle তুলে নিয়েছেন

> **পরীক্ষার সূত্র:** API Gateway নাকি backend ধীর, তা বুঝতে `Latency` ও `IntegrationLatency` metric তুলনা করুন।

## লেভেল 11: একই function, এবার HTTP API-র পেছনে

**লক্ষ্য:** আরও সহজ ও কম খরচের ধরনের API বানানো, আর কখন এটি বেছে নেবেন তা জানা।

### REST API নাকি HTTP API

| আপনার যা দরকার | REST API | HTTP API |
| --- | --- | --- |
| সাধারণ proxy-র জন্য সবচেয়ে কম দাম | না | হ্যাঁ |
| নিজে থেকে deployment | না | হ্যাঁ |
| Lambda, IAM ও JWT authoriser | হ্যাঁ | হ্যাঁ |
| API key, usage plan ও প্রতি client-এর সীমা | হ্যাঁ | না |
| Request validation ও body mapping template | হ্যাঁ | না |
| Caching, canary release ও নিজের মতো gateway response | হ্যাঁ | না |
| Resource policy, AWS WAF ও private endpoint | হ্যাঁ | না |

- HTTP API-তে একটি **route** এক ধাপেই method ও path জুড়ে দেয়, আর CORS একটিমাত্র setting।
- Event-এর দুটি format আছে। `1.0`-এর গঠন REST API-র মতোই, তাই আপনার function কোনো বদল ছাড়াই চলে। নতুন project-এ সাধারণত `2.0` নেওয়া হয়। এটি সহজ, তবে নামগুলো আলাদা, যেমন `requestContext.http.method`।
- Chat বা live dashboard-এর মতো দুই দিকের message-এর জন্য তৃতীয় একটি ধরন আছে: **WebSocket API**।

### ধাপ 11.1: একটি খালি API তৈরি করুন

HTTP API-তে **resource policy নেই**, তাই আপনার address যাচাই এখানে কাজ করে না। নিরাপদ থাকতে function যুক্ত করার **আগেই** route-টি সুরক্ষিত করুন।

1. API Gateway-তে একটি API তৈরি করুন, আর **HTTP API**-এর নিচে **Build** বেছে নিন। নাম হিসেবে `dva-lab-http` দিন। কোনো integration বা route যোগ করবেন না। নিজে থেকে deploy হওয়া `$default` stage রেখে তৈরি করুন।
2. **Routes**, তারপর **Create** বেছে নিন। **GET** বেছে নিয়ে `/notes/{id}` লিখুন।
3. **Authorization** বেছে নিন, route-টি select করুন, আর **IAM (built-in)** যুক্ত করুন।

![Route-টি কোথাও যাওয়ার আগেই এতে AWS signature লাগে।](images/api-gateway/http-iam.webp)

### ধাপ 11.2: Function যুক্ত করুন

1. **Integrations** বেছে নিন, route-টি select করুন, আর একটি integration তৈরি করে যুক্ত করুন। **Lambda function** বেছে নিয়ে শেষে `:dev`-সহ function-এর ARN লিখুন:

```text
arn:aws:lambda:ap-southeast-1:111122223333:function:dva-lab-notes:dev
```

2. **Advanced settings** খুলে payload format version **1.0** করুন। Default হলো 2.0, যা এই function বোঝে না। API Gateway-কে function invoke করার permission দেওয়ার setting-টি রেখে দিন, আর তৈরি করুন।

![একই function ও alias, পুরোনো event format দিয়ে।](images/api-gateway/http-integration.webp)

![Route-টিতে এখন authoriser ও integration দুটিই আছে।](images/api-gateway/http-route.webp)

3. API-র মূল page থেকে address copy করে সেভ করুন। এটি কিছু দেখাবে না:

```bash
HTTP=https://YOUR-HTTP-API-ID.execute-api.ap-southeast-1.amazonaws.com
```

এবার call করুন। Address-এ stage-এর নাম নেই, আর আপনাকে deploy-ও করতে হয়নি।

```bash
curl -i "$HTTP/notes/$ID"
```

এমন একটি route call করুন যা নেই:

```bash
curl -i "$HTTP/nothing"
```

**403** ও `Forbidden`, তারপর **404** ও `Not Found` দেখার কথা। অজানা route-এ HTTP API 404 বলে, যা REST API-র 403-এর চেয়ে পরিষ্কার। Note-টি পেতে [CLI version-এর](api-gateway.bn.html) ধাপ 11.2-এর মতো একটি sign করা request পাঠান। এই console ল্যাবের জন্য সেই sign করা call চালানো হয়নি।

- [ ] Signature ছাড়া request route-টি ফিরিয়ে দেয়
- [ ] শুধু REST API-তে আছে, এমন তিনটি feature-এর নাম বলতে পারেন

> **পরীক্ষার সূত্র:** "lowest cost, simple proxy to Lambda" মানে HTTP API। প্রশ্নে এমন কোনো feature থাকলে যা শুধু REST কলামে আছে, REST API বেছে নিন।

## লেভেল 12: একটি template থেকে আবার তৈরি করুন

**লক্ষ্য:** একটি file-এ API-টির বর্ণনা দেওয়া, আর AWS-কে সেটি তৈরি করতে দেওয়া।

### AWS SAM-এ API

Click review করা যায় না, হুবহু আবার করা যায় না, সব ফিরিয়েও নেওয়া যায় না। **AWS SAM** ছোট একটি template-এ serverless system-এর বর্ণনা দেয়, আর **AWS CloudFormation** সেটি একটি **stack** হিসেবে তৈরি করে।

| SAM template-এ যা লেখেন | যা পান |
| --- | --- |
| `AWS::Serverless::Api` | একটি REST API, stage ও deployment-সহ |
| `AWS::Serverless::HttpApi` | একটি HTTP API |
| `Events`-এর একটি entry | একটি resource, একটি method, একটি integration **এবং** Lambda permission |
| `DefaultAuthorizer` | প্রতিটি route-এ একটি authoriser, যদি route-টিতে অন্য কিছু বলা না থাকে |
| `RequestModel` | একটি model ও একটি validator |
| `Cors` | `OPTIONS` method-গুলো। আসল উত্তরে header এখনো function-ই যোগ করে |

API-র সংজ্ঞা বদলালেই SAM সেটি deploy করে, তাই ভুলে যাওয়ার উপায় নেই। `/imports` route এই template-এ নেই, কারণ SAM event শুধু Lambda function-এর জন্য। এটি রাখতে হলে `DefinitionBody`-তে OpenAPI document হিসেবে API-টি লিখতে হতো।

### ধাপ 12.1: File-গুলো তৈরি করুন

একটি folder বানান, যার ভেতরে দুটি folder থাকবে:

```bash
mkdir -p ~/dva-api-console/notes ~/dva-api-console/authorizer
cd ~/dva-api-console
```

::: python
ধাপ 3.2 থেকে `dva-lab-notes`-এর code `notes/lambda_function.py`-তে, আর ধাপ 6.2 থেকে authoriser-এর code `authorizer/lambda_function.py`-তে copy করুন। তারপর zip file বানান:

```bash
zip -j notes.zip notes/lambda_function.py
zip -j authorizer.zip authorizer/lambda_function.py
```
:::

::: node
ধাপ 3.2 থেকে `dva-lab-notes`-এর code `notes/index.mjs`-এ, আর ধাপ 6.2 থেকে authoriser-এর code `authorizer/index.mjs`-এ copy করুন। তারপর zip file বানান:

```bash
zip -j notes.zip notes/index.mjs
zip -j authorizer.zip authorizer/index.mjs
```
:::

`-j` folder-এর নাম বাদ দেয়, কারণ Lambda file-টি zip-এর একদম ওপরে আশা করে।

এটি `template.yaml` নামে সেভ করুন:

```yaml
AWSTemplateFormatVersion: "2010-09-09"
Transform: AWS::Serverless-2016-10-31
Description: Notes API from the DVA-C03 API Gateway lab

Parameters:
  Runtime:
    Type: String
    Default: python3.13
    AllowedValues:
      - python3.13
      - nodejs24.x
  Handler:
    Type: String
    Default: lambda_function.lambda_handler
    AllowedValues:
      - lambda_function.lambda_handler
      - index.handler
  CodeBucket:
    Type: String
  AllowedIp:
    Type: String
  TokenHash:
    Type: String
    NoEcho: true

Globals:
  Function:
    Runtime: !Ref Runtime
    Handler: !Ref Handler
    Architectures:
      - arm64
    MemorySize: 256
    Timeout: 10

Resources:
  NotesApi:
    Type: AWS::Serverless::Api
    Properties:
      StageName: live
      EndpointConfiguration:
        Type: REGIONAL
      Cors:
        AllowOrigin: "'http://localhost:8000'"
        AllowMethods: "'GET,POST,PUT,OPTIONS'"
        AllowHeaders: "'Content-Type,Authorization'"
      Auth:
        DefaultAuthorizer: TokenAuthorizer
        AddDefaultAuthorizerToCorsPreflight: false
        Authorizers:
          TokenAuthorizer:
            FunctionPayloadType: REQUEST
            FunctionArn: !GetAtt AuthorizerFunction.Arn
            Identity:
              Headers:
                - Authorization
        ResourcePolicy:
          CustomStatements:
            - Effect: Allow
              Principal: "*"
              Action: execute-api:Invoke
              Resource: execute-api:/*
            - Effect: Deny
              Principal: "*"
              Action: execute-api:Invoke
              Resource: execute-api:/*
              Condition:
                NotIpAddress:
                  aws:SourceIp: !Ref AllowedIp
      Models:
        Note:
          type: object
          required:
            - title
          properties:
            title:
              type: string
              minLength: 1
              maxLength: 100
            content:
              type: string
              maxLength: 5000
      GatewayResponses:
        DEFAULT_4XX:
          ResponseParameters:
            Headers:
              Access-Control-Allow-Origin: "'http://localhost:8000'"
        DEFAULT_5XX:
          ResponseParameters:
            Headers:
              Access-Control-Allow-Origin: "'http://localhost:8000'"

  NotesTable:
    Type: AWS::Serverless::SimpleTable
    Properties:
      PrimaryKey:
        Name: id
        Type: String

  AuthorizerFunction:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri:
        Bucket: !Ref CodeBucket
        Key: authorizer.zip
      Environment:
        Variables:
          TOKEN_HASH: !Ref TokenHash

  NotesFunction:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri:
        Bucket: !Ref CodeBucket
        Key: notes.zip
      AutoPublishAlias: live
      Environment:
        Variables:
          TABLE_NAME: !Ref NotesTable
          ALLOWED_ORIGIN: http://localhost:8000
      Policies:
        - DynamoDBCrudPolicy:
            TableName: !Ref NotesTable
      Events:
        Create:
          Type: Api
          Properties:
            RestApiId: !Ref NotesApi
            Path: /notes
            Method: POST
            RequestModel:
              Model: Note
              ValidateBody: true
        Read:
          Type: Api
          Properties:
            RestApiId: !Ref NotesApi
            Path: /notes/{id}
            Method: GET
        Replace:
          Type: Api
          Properties:
            RestApiId: !Ref NotesApi
            Path: /notes/{id}
            Method: PUT
            RequestModel:
              Model: Note
              ValidateBody: true
        Delete:
          Type: Api
          Properties:
            RestApiId: !Ref NotesApi
            Path: /notes/{id}
            Method: DELETE
            Auth:
              Authorizer: AWS_IAM
              InvokeRole: NONE

Outputs:
  Url:
    Value: !Sub "https://${NotesApi}.execute-api.${AWS::Region}.amazonaws.com/live"
```

### ধাপ 12.2: Upload করুন

1. **S3**-তে Singapore-এ একটি bucket তৈরি করুন। নামটি সারা বিশ্বে আলাদা হতে হবে, তাই `dva-lab-code-` ও কিছু এলোমেলো অক্ষর ব্যবহার করুন। **Block all public access** চালু রাখুন।
2. `notes.zip`, `authorizer.zip` ও `template.yaml` upload করুন।

![Template, আর প্রতিটি function-এর জন্য একটি zip file।](images/api-gateway/bucket-upload.webp)

### ধাপ 12.3: CloudFormation-এর জন্য একটি role বানান

Default হিসেবে console stack-কে এমন একটি role দিতে পারে, যা আপনার account-এ প্রায় সবকিছু করতে পারে। আগে একটি সীমিত role বানান।

1. IAM-এ একটি role তৈরি করুন। **AWS service** রেখে use case হিসেবে **CloudFormation** বেছে নিন। কোনো policy যোগ করবেন না, নাম হিসেবে `dva-lab-cfn-role` দিন।
2. এটি খুলে এই inline policy যোগ করুন, নাম দিন `build-the-stack`:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "ReadTheCode",
      "Effect": "Allow",
      "Action": "s3:GetObject",
      "Resource": "arn:aws:s3:::dva-lab-code-*/*"
    },
    {
      "Sid": "UseTheSamTransform",
      "Effect": "Allow",
      "Action": "cloudformation:CreateChangeSet",
      "Resource": "arn:aws:cloudformation:ap-southeast-1:aws:transform/Serverless-2016-10-31"
    },
    {
      "Sid": "ManageTheApi",
      "Effect": "Allow",
      "Action": "apigateway:*",
      "Resource": [
        "arn:aws:apigateway:ap-southeast-1::/restapis",
        "arn:aws:apigateway:ap-southeast-1::/restapis/*",
        "arn:aws:apigateway:ap-southeast-1::/tags/*"
      ]
    },
    {
      "Sid": "ManageFunctionsAndTable",
      "Effect": "Allow",
      "Action": ["lambda:*", "dynamodb:*"],
      "Resource": [
        "arn:aws:lambda:ap-southeast-1:*:function:dva-lab-api-*",
        "arn:aws:dynamodb:ap-southeast-1:*:table/dva-lab-api-*"
      ]
    },
    {
      "Sid": "ManageTheRoles",
      "Effect": "Allow",
      "Action": [
        "iam:CreateRole", "iam:DeleteRole", "iam:GetRole", "iam:PassRole",
        "iam:AttachRolePolicy", "iam:DetachRolePolicy", "iam:GetRolePolicy",
        "iam:PutRolePolicy", "iam:DeleteRolePolicy", "iam:TagRole", "iam:UntagRole"
      ],
      "Resource": "arn:aws:iam::*:role/dva-lab-api-*"
    }
  ]
}
```

![প্রতিটি statement শুধু dva-lab দিয়ে শুরু নাম বা এই Region-এর API-তে সীমিত।](images/api-gateway/cfn-policy.webp)

### ধাপ 12.4: Stack তৈরি করুন

1. **CloudFormation**-এ **Create stack** বেছে নিন। Menu খুললে **With new resources** বেছে নিন।
2. **Amazon S3 URL** রেখে নিজের bucket-এর নাম দিয়ে template-এর address লিখুন। **Next** বেছে নিন।

```text
https://YOUR-BUCKET.s3.ap-southeast-1.amazonaws.com/template.yaml
```

![CloudFormation আপনার bucket থেকে template পড়ে।](images/api-gateway/stack-url.webp)

3. Stack-এর নাম দিন `dva-lab-api`, আর parameter-গুলো পূরণ করুন। Hash-এর জন্য ধাপ 6.1-এর দ্বিতীয় command আবার চালান।

::: python
| Parameter | মান |
| --- | --- |
| AllowedIp | আপনার internet address ও `/32` |
| CodeBucket | আপনার bucket-এর নাম |
| Handler | `lambda_function.lambda_handler` |
| Runtime | `python3.13` |
| TokenHash | Hash, token নয় |
:::

::: node
| Parameter | মান |
| --- | --- |
| AllowedIp | আপনার internet address ও `/32` |
| CodeBucket | আপনার bucket-এর নাম |
| Handler | `index.handler` |
| Runtime | `nodejs24.x` |
| TokenHash | Hash, token নয় |
:::

![Parameter থাকায় একটি template দুটি ভাষাতেই চলে। Template-এ NoEcho দেওয়া আছে বলে TokenHash লুকানো থাকে।](images/api-gateway/stack-params.webp)

4. পরের page-এ **Permissions** খুঁজুন। সেখানে stack নিজে থেকে permission পাবে লেখা থাকলে **Customize**, তারপর **Use existing role** বেছে নিন। `dva-lab-cfn-role` select করে সেভ করুন।

![Automatic permission-এর বদলে সীমিত role।](images/api-gateway/stack-role.webp)

5. শেষের তিনটি বাক্স পড়ুন। এগুলো বলে template-টি IAM role তৈরি করে ও একটি transform ব্যবহার করে। টিক দিন, তারপর **Next**, তারপর **Submit** বেছে নিন।

![না পড়া কোনো template-এর জন্য এগুলোতে কখনো টিক দেবেন না।](images/api-gateway/stack-ack.webp)

6. **Resources** tab খুলে সব শেষ না হওয়া পর্যন্ত refresh করুন। এক-দুই মিনিট লাগে।

![একটি file থেকে পনেরোটি resource।](images/api-gateway/stack-resources.webp)

> **শুধু options page-টি খুললেই** `CloudFormationRoleManager-ap-southeast-1-stack` নামে একটি admin role তৈরি হতে পারে, এমনকি নিজের role বেছে নিলেও। ল্যাবটি পরীক্ষার সময় তাই হয়েছিল। Cleanup অংশে এর জন্য একটি ধাপ আছে।

### ধাপ 12.5: নতুন API-কে call করুন

Stack-এর **Outputs** tab থেকে address copy করে সেভ করুন। এটি কিছু দেখাবে না:

```bash
SAM=PASTE-THE-URL-HERE
```

নতুন API-তে একটি note পাঠান:

```bash
call "$SAM/notes" -d '{"title": "From a template"}'
```

Title ছাড়া একটি note পাঠান:

```bash
call "$SAM/notes" -d '{}'
```

Token ছাড়া call করুন:

```bash
curl -i "$SAM/notes/no-such-note"
```

201, তারপর validator থেকে 400, তারপর 401 দেখার কথা। যা করতে এগারোটি লেভেল লেগেছে, এখন একটি file-ই তার বর্ণনা দেয়, আর কয়েক মিনিটে অন্য account-এ একই API বানাতে পারবেন।

- [ ] একটি stack API, তার function ও table তৈরি করেছে
- [ ] Template-এ validator, authoriser ও resource policy খুঁজে পান

> **পরীক্ষার সূত্র:** `AWS::Serverless::Api` একটি REST API, আর `AWS::Serverless::HttpApi` একটি HTTP API। Function-এর event-এ এদের সঙ্গে মেলে `Api` ও `HttpApi` type।

## কোনো সমস্যা হলে

| যা দেখছেন | সম্ভাব্য কারণ | যা করবেন |
| --- | --- | --- |
| API বা function উধাও | আপনি অন্য Region-এ আছেন | Region menu থেকে Singapore বেছে নিন |
| 403 `Missing Authentication Token` | Path বা method ওই stage-এ নেই, বা IAM route-এ signature ছাড়া request গেছে | Address মিলিয়ে নিন, তারপর API deploy করুন |
| 403 `Forbidden` | ওই নামে stage নেই, বা API key নেই বা ভুল | Stage-এর নাম দেখুন। নতুন key-র কয়েক মিনিট লাগতে পারে |
| 403, সঙ্গে `explicit deny` | আপনার internet address বদলেছে, বা authoriser token ফিরিয়ে দিয়েছে | এই table-এর নিচের নোট দেখুন |
| 401 `Unauthorized` | `Authorization` header নেই | `call` ব্যবহার করুন, আর `TOKEN` খালি কি না দেখুন |
| 400 `Invalid request body` | Body model-এর সঙ্গে মেলে না | ধাপ 4.1-এর model-এর সঙ্গে মেলান |
| 400, যাতে function-এর ARN-এর কথা আছে | Stage-এ `alias` variable নেই | ধাপ 5.3-এর stage variable যোগ করুন |
| Test tab-এ `Invalid stage variable value` | Test tab কোনো stage ব্যবহার করে না | Stage variable `alias`-এ `dev` লিখুন |
| Quota বাড়ানোর অনেক পরেও 429 | নতুন quota কার্যকর হতে সময় লাগে | দশ মিনিট অপেক্ষা করুন |
| Function চলার আগেই 500 | API Gateway-র alias invoke করার permission নেই, বা function throttle করা আছে | ধাপ 5.2 দেখুন, আর ধাপ 10.4-এর throttle তুলে নিন |
| 502 | Function fail করেছে বা ভুল format ফেরত দিয়েছে | Function-এর log পড়ুন। `body` অবশ্যই text হতে হবে |
| পরিবর্তনের কোনো প্রভাব নেই | REST API deploy করা হয়নি, বা অন্য stage-এ deploy হয়েছে | Deploy করে এক মিনিট অপেক্ষা করুন |
| `CloudWatch Logs role ARN must be set` | Account-এ logging role নেই | ধাপ 10.1 করুন, অপেক্ষা করুন, আবার চেষ্টা করুন |
| CloudFormation-এ `A role must be selected` | Role-এর ঘরটি খালি | `dva-lab-cfn-role` select করুন |

আপনার internet address বদলে গেলে API-র menu থেকে **Resource policy** খুলুন। পুরোনো address-এর জায়গায় `https://checkip.amazonaws.com` থেকে পাওয়া address বসান, সেভ করুন, আর API-টি দুটি stage-এই deploy করুন।

## Clean up

শুধু এই ল্যাবে তৈরি জিনিস delete করুন। নিশ্চিত করার আগে প্রতিটি বাক্সে নামটি পড়ুন, কারণ delete করে ফেললে আর ফেরানো যায় না। এই ক্রমে কাজ করুন।

1. **Stack:** CloudFormation-এ `dva-lab-api` খুলে **Delete stack** বেছে নিন। এটি চলে যাওয়া পর্যন্ত অপেক্ষা করুন। এতে `dva-lab-cfn-role` লাগে, তাই আগে ওই role delete করবেন না।
2. **Log setting:** ধাপ 10.1-এ log role পূরণ করে থাকলে API Gateway-র **Settings** খুলুন, logging setting edit করে ঘরটি খালি করুন, আর সেভ করুন। ল্যাবের আগে থেকেই কোনো role থাকলে সেটি রেখে দিন।
3. **Usage plan:** `dva-lab-free` খুলুন। **Associated stages**-এ `dev` select করে **Remove from usage plan** বেছে নিন। তারপর plan-টি delete করুন।
4. **API key:** `dva-lab-client` delete করুন।
5. **API:** `dva-lab-notes` ও `dva-lab-http` delete করুন। এদের stage, authoriser ও model সঙ্গে চলে যায়।
6. **Trigger ও function:** Lambda-তে `dva-lab-importer`-এর trigger delete করুন। তারপর `dva-lab-notes`, `dva-lab-authorizer` ও `dva-lab-importer` delete করুন।
7. **Queue:** SQS-এ `dva-lab-imports` ও `dva-lab-imports-dlq` delete করুন।
8. **Table:** DynamoDB-তে `dva-lab-notes` table delete করুন। Backup লাগবে না।
9. **Alarm:** CloudWatch-এ `dva-lab-api-errors` delete করুন।
10. **Log:** CloudWatch-এ যেসব log group-এর নামে `dva-lab` আছে, আর যেগুলো `API-Gateway-Execution-Logs_` ও আপনার API-র ID দিয়ে শুরু, সেগুলো delete করুন। `/aws/apigateway/welcome` ল্যাবের দিনেই তৈরি হয়ে থাকলে সেটিও delete করুন। Log role দিলে API Gateway এটি তৈরি করে।
11. **Bucket:** S3-তে আপনার `dva-lab-code-` bucket খালি করে delete করুন।
12. **Role:** IAM-এ `dva-lab-notes-role`, `dva-lab-authorizer-role`, `dva-lab-importer-role`, `dva-lab-gateway-role` ও `dva-lab-cfn-role` delete করুন। তারপর `CloudFormationRoleManager-ap-southeast-1-stack` খুঁজুন। এটি ল্যাবের দিনেই তৈরি হয়ে থাকলে, আর এই Region-এ আপনার অন্য কোনো stack না থাকলে, এটিও delete করুন।

`AWSServiceRoleForAPIGateway`-ও নতুন হতে পারে। প্রথম API তৈরির সময় AWS এটি বানায়, আর এতে কোনো ক্ষতি নেই। রেখে দিতে পারেন।

আপনার computer থেকে `dva-api-console` folder ও `page.html`-ও delete করতে পারেন। Token ও key ভুলে যেতে terminal বন্ধ করুন।

- [ ] কোনো `dva-lab` stack, API, key, plan, function, queue, table, alarm, log group, bucket বা role বাকি নেই
- [ ] এক দিন পরে billing page দেখেছেন

## Flashcards

- একটি method বদলেছেন। Test tab-এ কাজ করে, কিন্তু URL-এ করে না। কেন? :: Test tab কাজের কপি ব্যবহার করে। Stage-এর জন্য deployment লাগে।
- Test tab কি authoriser বা IAM যাচাই করে? :: না। এটি authorisation বাদ দেয়, তাই সুরক্ষা বাইরে থেকে পরীক্ষা করুন।
- API Gateway console-এ function বেছে নিলে Lambda permission কে যোগ করে? :: Console, তবে function-এর নামে stage variable থাকলে নয়।
- API Gateway থেকে function-এর alias 500 দেয়, কিন্তু function নিজে কাজ করে। কী নেই? :: Alias-এর নিজের resource-based policy statement।
- Validator থাকলেও API Gateway কখন body যাচাই বাদ দেয়? :: যখন request-এর content type-এর সঙ্গে কোনো model মেলে না।
- Identity source না থাকলে 401 কে ফেরত দেয়? :: API Gateway নিজে। Lambda authoriser চলে না।
- Authoriser-এর 5 মিনিটের cache তার policy-র জন্য কী বোঝায়? :: Caller যত path ব্যবহার করতে পারে, policy-তে সবগুলো থাকতে হবে।
- Mapping template নেই এমন content type-এ passthrough **Never** কী ফেরত দেয়? :: 415 Unsupported Media Type।
- Integration response-এ `2\d{2}`-এর মতো status pattern কেন দেবেন? :: যাতে failed backend call সফল হিসেবে না দেখায়।
- Console-এর Enable CORS form সেভ করা আছে, কিন্তু সাধারণ উত্তরে CORS header নেই। কেন? :: Proxy integration-এ function-কেই সেটি ফেরত দিতে হয়।
- কোন setting API Gateway-কে CloudWatch Logs-এ লিখতে দেয়? :: প্রতিটি Region-এ account-এর জন্য একটি role, API Gateway-র settings-এ।
- অজানা route-এ HTTP API কী ফেরত দেয়? :: 404। REST API দেয় 403, `Missing Authentication Token`।

## Sources

- [Choosing between REST and HTTP APIs](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-vs-rest.html)
- [Lambda proxy integrations](https://docs.aws.amazon.com/apigateway/latest/developerguide/set-up-lambda-proxy-integrations.html)
- [Mock integrations](https://docs.aws.amazon.com/apigateway/latest/developerguide/how-to-mock-integration.html)
- [Resource policies and authorisation](https://docs.aws.amazon.com/apigateway/latest/developerguide/apigateway-authorization-flow.html)
- [Request validation](https://docs.aws.amazon.com/apigateway/latest/developerguide/api-gateway-method-request-validation.html)
- [Gateway response types](https://docs.aws.amazon.com/apigateway/latest/developerguide/supported-gateway-response-types.html)
- [Stage variables](https://docs.aws.amazon.com/apigateway/latest/developerguide/stage-variables.html)
- [Canary releases](https://docs.aws.amazon.com/apigateway/latest/developerguide/create-canary-deployment.html)
- [Lambda authorisers](https://docs.aws.amazon.com/apigateway/latest/developerguide/apigateway-use-lambda-authorizer.html)
- [JWT authorisers for REST APIs](https://docs.aws.amazon.com/apigateway/latest/developerguide/rest-api-jwt-authorizer.html)
- [Usage plans and API keys](https://docs.aws.amazon.com/apigateway/latest/developerguide/api-gateway-api-usage-plans.html)
- [Mapping template reference](https://docs.aws.amazon.com/apigateway/latest/developerguide/api-gateway-mapping-template-reference.html)
- [CORS for REST APIs](https://docs.aws.amazon.com/apigateway/latest/developerguide/how-to-cors.html)
- [CloudWatch logs for REST APIs](https://docs.aws.amazon.com/apigateway/latest/developerguide/set-up-logging.html)
- [Lambda integrations for HTTP APIs](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-develop-integrations-lambda.html)
- [AWS::Serverless::Api](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/sam-resource-api.html)

## Question 1

**Domain:** Development with AWS Services
**Topic:** Service integration

একটি REST API ছোট ছোট JSON event পায়। প্রতিটি event-এর বিষয়বস্তু না বদলে একটি SQS queue-তে পাঠাতে হবে। Team যত কম সম্ভব code চালাতে ও দেখাশোনা করতে চায়।

কোন সমাধানটি এই শর্তগুলো পূরণ করে?

- A. `SendMessage` call করে এমন একটি function দিয়ে Lambda proxy integration
- B. Queue-এর address ও একটি API key দিয়ে HTTP integration
- C. Queue-এর address আছে এমন mapping template দিয়ে mock integration
- D. Mapping template ও execution role দিয়ে SQS-এর সঙ্গে AWS service integration

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** API Gateway সরাসরি SQS-কে call করতে পারে। Mapping template `SendMessage` request বানায়, আর execution role permission দেয়। Function-ও কাজ করত, কিন্তু সেটি দেখাশোনা করার মতো code। Mock কখনো backend-কে call করে না। SQS AWS signature ও permission যাচাই করে, API key গ্রহণ করে না।

</details>

## Question 2

**Domain:** Security
**Topic:** Resource policy

একটি REST API IAM authorisation ব্যবহার করে। একই account-এর caller-দের IAM policy `execute-api:Invoke` allow করে। API-টি শুধু অফিসের internet address range থেকে call নেবে, এমনকি যাদের নিজের policy allow করে তাদের কাছ থেকেও।

Developer-এর কী করা উচিত?

- A. অফিসের address range-সহ একটি usage plan তৈরি করা
- B. এমন resource policy যোগ করা, যা range-এর বাইরের address-এর request deny করে
- C. এমন resource policy যোগ করা, যা শুধু range থেকে আসা request allow করে
- D. CORS চালু করে শুধু অফিসের origin allow করা

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Explicit `Deny` প্রতিটি `Allow`-কে হারিয়ে দেয়, তাই range-এর বাইরের সব caller আটকে যায়। শুধু `Allow` থাকলে একই account-এর caller নিজের IAM policy দিয়ে তবু ঢুকতে পারে। Usage plan কতবার call হবে তা সীমিত করে, কোথা থেকে তা নয়। CORS browser-এর নিয়ম, অন্য client তা মানে না।

</details>

## Question 3

**Domain:** Testing and Deployment
**Topic:** Canary release

একটি team REST API-র `prod` stage-এ 10% traffic দিয়ে একটি canary শুরু করে। Error বাড়ে, তবে শুধু canary-র request-এ। Team যত দ্রুত সম্ভব সব traffic বর্তমান deployment-এ ফেরাতে চায়।

তাদের কী করা উচিত?

- A. Canary promote করা
- B. API-টি `dev` stage-এ deploy করা
- C. Stage থেকে canary delete করা
- D. Stage delete করে আবার তৈরি করা

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Canary না থাকলে প্রতিটি request stage-এর নিজের deployment-এ যায়, যা কখনো বদলায়নি। Promote করলে সব traffic ত্রুটিপূর্ণ deployment-এ যেত। `dev`-এ deploy করলে `prod`-এ কোনো প্রভাব পড়ে না। Stage delete করলে পুরো API বন্ধ হয়ে যেত।

</details>

## Question 4

**Domain:** Troubleshooting and Optimization
**Topic:** Latency

একটি REST API-র `Latency` metric প্রায় 900 ms, আর `IntegrationLatency` প্রায় 40 ms। API-টি caching বন্ধ রেখে একটি Lambda authoriser ব্যবহার করে। Client-রা একই token দিয়ে অনেক request পাঠায়।

কোন পরিবর্তন latency সবচেয়ে বেশি কমাবে?

- A. Authoriser-এর caching চালু করা
- B. Backend function-কে বেশি memory দেওয়া
- C. Integration timeout বাড়ানো
- D. Usage plan-এর burst limit বাড়ানো

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Backend মাত্র 40 ms নেয়, তাই সময় যাচ্ছে API Gateway-র অংশে, যার মধ্যে authoriser আছে। Caching থাকলে একই token-এর জন্য এটি আবার চলে না। দ্রুততর backend বড়জোর 40 ms বাঁচাতে পারে। বেশি timeout কিছু দ্রুত করে না, আর burst limit ঠিক করে কতগুলো request গ্রহণ করা হবে।

</details>

## Question 5

**Domain:** Development with AWS Services
**Topic:** Usage plan

একটি কোম্পানি একটি REST API ব্যবহারের সুযোগ বিক্রি করে। Basic গ্রাহক দিনে 1,000টি request পাঠাতে পারে, আর premium গ্রাহক 50,000টি। সীমার বেশি request ফিরিয়ে দিতে হবে।

Developer-এর কোন দুটি ধাপ নেওয়া উচিত? (Select TWO.)

- A. প্রতিটি স্তরের জন্য একটি usage plan তৈরি করা, আর প্রতিটি গ্রাহকের API key সঠিক plan-এ যোগ করা
- B. প্রতিটি গ্রাহকের জন্য একটি stage তৈরি করা, আর stage variable-এ সীমা দেওয়া
- C. API-র method-গুলোতে API key বাধ্যতামূলক করা
- D. প্রতিটি স্তরের জন্য আলাদা time to live দিয়ে caching চালু করা
- E. Backend function-এর reserved concurrency দৈনিক সীমার সমান করা

<details>
<summary>Answer</summary>

**Answer:** A, C

**Explanation:** Usage plan-এ quota থাকে, আর API key গ্রাহককে একটি plan-এর সঙ্গে যুক্ত করে। Method-এ key বাধ্যতামূলক না হলে key ছাড়া আসা request গোনা হয় না। Stage variable শুধু একটি মান, কিছুই সীমিত করে না। Caching backend call কমায়, client-এর request নয়। Reserved concurrency একসঙ্গে কতগুলো call চলবে তা সীমিত করে, সব গ্রাহকের জন্য মিলিয়ে।

</details>
