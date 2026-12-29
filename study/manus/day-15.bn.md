# দিন 15: AWS application পরীক্ষা করা

**Domain:** Testing and Deployment (22%)

একটি Lambda function চালানো সহজ, কিন্তু ভালোভাবে test করা আশ্চর্যরকম কঠিন, কারণ তার অর্ধেক আচরণ cloud-এ। আসল দক্ষতা হলো কোন test নিজের computer-এ চলবে আর কোনটির আসল service লাগবে, তা জানা।

## Objectives

- [ ] Unit, integration, contract, end-to-end ও load test-এর মধ্যে বেছে নেওয়া
- [ ] শুধু নিজের mock পরীক্ষা না করে AWS service mock করা
- [ ] Function-এর জন্য test event তৈরি করা
- [ ] AWS SAM দিয়ে function ও API নিজের computer-এ চালানো
- [ ] এমন test লেখা, যা প্রতিবার একই ফল দেয় এবং নিজে পরিষ্কার করে
- [ ] Coverage মাপা, আর সেটি কী বলে না তা জানা

## Core concepts

### পাঁচ ধরনের test

| Test | যা যাচাই করে | যেখানে চলে | গতি |
| --- | --- | --- | --- |
| **Unit** | AWS ছাড়া একটি function-এর logic | আপনার computer-এ ও প্রতিটি build-এ | Millisecond |
| **Integration** | আসল service-এর সঙ্গে আপনার code, যেমন DynamoDB | AWS-এর একটি test environment-এ | সেকেন্ড |
| **Contract** | Request বা event-এর format নিয়ে producer ও consumer একমত কি না | প্রতিটি build-এ | দ্রুত |
| **End-to-end** | User-এর পুরো একটি যাত্রা, API থেকে ফলাফল পর্যন্ত | Deploy করা একটি environment-এ | ধীর |
| **Load** | বেশি traffic-এ আচরণ: throttling, latency, concurrency | Production-এর মতো একটি environment-এ | কয়েক মিনিট বা বেশি |

অনেক unit test, কম integration test, আর মাত্র কয়েকটি end-to-end test লিখুন। Unit test অনুপস্থিত IAM permission, ভুল queue policy বা service limit খুঁজে পায় না। এসবের জন্য **AWS cloud-এ test করতে বলে**, কারণ কোনো emulator হুবহু আসল service-এর মতো আচরণ করে না।

### যে code সহজে test করা যায়

Handler ছোট রাখুন। সেটি event বুঝে নেয়, আর কাজ করে সাধারণ একটি function:

```flow
**Handler:** event পড়া, logic call করা, response বানানো
**Logic:** সাধারণ argument-সহ সাধারণ function, AWS ছাড়াই test করা যায়
**Storage:** DynamoDB-র সঙ্গে কথা বলে এমন ছোট একটি object, unit test-এ বদলে দেওয়া হয়
```

### AWS mock করা

| উপায় | যার জন্য ভালো | দুর্বলতা |
| --- | --- | --- |
| একটি নকল object দেওয়া | নিজের logic-এর unit test | নকলটি যতটা সঠিক, ফলও ততটাই |
| **Botocore Stubber** (Python) বা `aws-sdk-client-mock` (JavaScript) | হুবহু request যাচাই, আর throttling-এর মতো error-এর অনুকরণ | আলাদা আলাদা call-এ বাঁধা |
| **moto** (Python), এমন library যা memory-তে অনেক service অনুকরণ করে | লেখে ও আবার পড়ে এমন test | Default-এ IAM যাচাই করে না |
| **DynamoDB Local** | Offline-এ আসল query ও expression | একটিই service। IAM permission ও capacity উপেক্ষা করে। |
| **API Gateway mock integration** | Backend তৈরির আগেই client developer-দের জন্য নির্দিষ্ট উত্তর | কোনো logic নেই |
| Step Functions-এর `TestState` API | Workflow-এর একটি state, mock করা service-ফলাফলসহ | পুরো workflow নয় |

Step Functions Local এখনো আছে, কিন্তু AWS বলে এটি **unsupported**। পুরোনো উপকরণে এটি ব্যবহার করতে বলা হয়।

### Test event

Test event হলো সেই JSON, যা function পায়। এর গঠন নির্ভর করে source-এর ওপর, তাই বানিয়ে লিখবেন না:

```bash
sam local generate-event sqs receive-message
sam local generate-event apigateway aws-proxy
sam local generate-event s3 put
```

Lambda console-এ test event **private** (শুধু আপনার জন্য) বা **shareable** (account-এ access আছে এমন সবার জন্য) হতে পারে। গুরুত্বপূর্ণ event আপনার test-এর পাশে রাখুন, নষ্টগুলোও।

### AWS SAM দিয়ে test করা

| Command | যা করে | Docker |
| --- | --- | --- |
| `sam local invoke` | একটি event দিয়ে function **একবার** চালায় | লাগে |
| `sam local start-api` | `http://127.0.0.1:3000`-এ আপনার API চালায় | লাগে |
| `sam local start-lambda` | CLI, SDK ও automated test-এর জন্য একটি local Lambda endpoint দেয় | লাগে |
| `sam remote invoke` | **AWS-এ** থাকা function invoke করে | লাগে না |
| `sam sync --watch` | প্রতিটি code পরিবর্তন কয়েক সেকেন্ডে development stack-এ পাঠায় | বেশির ভাগ function-এ লাগে না |

- `--env-vars file.json` local run-এর environment variable ঠিক করে। `--debug-port` দিয়ে debugger যুক্ত হতে পারে।
- Local function **আপনার** credentials দিয়ে **আসল** AWS service call করে, যদি না অন্য কোথাও পাঠান। তাই function-এর role-এ permission না থাকলেও তা ধরা পড়ে না।

### নির্ভরযোগ্য test

- **আলাদা:** প্রতিটি test নিজের ডেটা তৈরি করে। Random ID বা আলাদা stack ব্যবহার করুন, যাতে দুটি build একে অন্যকে বিরক্ত না করে।
- **Deterministic:** সময়, random মান ও ID বাইরে থেকে দিন। মাঝে মাঝে ব্যর্থ হয় এমন test মানুষ দ্রুত উপেক্ষা করতে শেখে।
- **Asynchronous কাজ:** একটি সময়সীমা রেখে ফলাফলের জন্য poll করুন। নির্দিষ্ট `sleep` হয় খুব কম, নয় খুব ধীর।
- **পরিষ্কার:** test ব্যর্থ হলেও ডেটা মুছুন, যেমন fixture-এর শেষ অংশে। Test item-এ TTL বাকিটা সামলায়।
- **পৃথক:** production ডেটার ওপর কখনো test চালাবেন না।

**Coverage** দেখায় কোন লাইন চলেছে, ফলাফল যাচাই হয়েছে কি না তা নয়। কম সংখ্যা একটি সতর্কবার্তা। বেশি সংখ্যা কোনো প্রমাণ নয়।

## Exam traps and keywords

| প্রশ্নে যা দেখবেন | যা ভাববেন |
| --- | --- |
| "Test a function locally before deploying" | `sam local invoke` |
| "Test an API on the developer's computer" | `sam local start-api` |
| "Create a sample S3 event" | `sam local generate-event` |
| "Frontend team needs responses before the backend is ready" | API Gateway mock integration |
| "Works locally, `AccessDenied` in AWS" | Local run আপনার credentials ব্যবহার করে, function-এর role নয় |
| "Find concurrency and throttling problems" | Load test |
| "Share test events with the team" | Shareable test event |

- **ফাঁদ: unit test অনুপস্থিত permission খুঁজে পায়।** শুধু deploy করা role দিয়ে চালানো test পারে।
- **ফাঁদ: integration test-এ সবকিছু mock করা।** তাহলে সেটি unit test।
- **ফাঁদ: production table দিয়ে test করা।** আলাদা environment ব্যবহার করুন।
- **ফাঁদ: 100% coverage মানে কোনো bug নেই।** এর মানে প্রতিটি লাইন একবার চলেছে।

## Hands-on lab

সবকিছু আপনার computer-এ চলে, AWS account লাগে না।

- [ ] একটি folder তৈরি করুন, তারপর virtual environment-এ tool-গুলো install করুন:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install boto3 "moto[dynamodb]" pytest pytest-cov
```

- [ ] এটি `app.py` নামে সেভ করুন:

```python
import json
import os

import boto3
from botocore.exceptions import ClientError


def new_note(user_id, text):
    text = (text or "").strip()
    if not 1 <= len(text) <= 200:
        raise ValueError("text must have 1 to 200 characters")
    return {"userId": user_id, "text": text}


def save(note, note_id):
    table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])
    table.put_item(Item={**note, "noteId": note_id}, ConditionExpression="attribute_not_exists(noteId)")


def reply(status, body):
    return {"statusCode": status, "body": json.dumps(body)}


def handler(event, context):
    try:
        note = new_note("user-1", json.loads(event["body"]).get("text"))
        save(note, context.aws_request_id)
    except ValueError as error:
        return reply(400, {"problem": str(error)})
    except ClientError as error:
        print(json.dumps({"requestId": context.aws_request_id, "error": error.response["Error"]["Code"]}))
        return reply(500, {"problem": "try again later"})
    return reply(201, {"noteId": context.aws_request_id})
```

- [ ] এটি `test_app.py` নামে সেভ করুন। প্রথম দুটি test হলো unit test। অন্যগুলো DynamoDB-র একটি অনুকরণ ব্যবহার করে:

```python
import json
from types import SimpleNamespace

import boto3
import pytest
from moto import mock_aws

import app

CONTEXT = SimpleNamespace(aws_request_id="note-1")


def test_trims_text():
    assert app.new_note("user-1", "  revise SAM ")["text"] == "revise SAM"


@pytest.mark.parametrize("text", ["", "   ", None, "x" * 201])
def test_refuses_bad_text(text):
    with pytest.raises(ValueError):
        app.new_note("user-1", text)


@pytest.fixture
def table(monkeypatch):
    monkeypatch.setenv("TABLE_NAME", "notes")
    monkeypatch.setenv("AWS_DEFAULT_REGION", "ap-southeast-2")
    with mock_aws():
        yield boto3.resource("dynamodb").create_table(
            TableName="notes",
            KeySchema=[{"AttributeName": "userId", "KeyType": "HASH"}, {"AttributeName": "noteId", "KeyType": "RANGE"}],
            AttributeDefinitions=[
                {"AttributeName": "userId", "AttributeType": "S"},
                {"AttributeName": "noteId", "AttributeType": "S"},
            ],
            BillingMode="PAY_PER_REQUEST",
        )


def test_saves_note(table):
    answer = app.handler({"body": json.dumps({"text": "revise SAM"})}, CONTEXT)
    assert answer["statusCode"] == 201
    assert table.get_item(Key={"userId": "user-1", "noteId": "note-1"})["Item"]["text"] == "revise SAM"


def test_never_overwrites(table):
    event = {"body": json.dumps({"text": "first"})}
    app.handler(event, CONTEXT)
    assert app.handler(event, CONTEXT)["statusCode"] == 500
```

- [ ] Test চালান, আর coverage লিখে রাখুন:

```bash
pytest --cov=app --cov-report=term-missing
```

- [ ] `app.py`-তে `<= 200` বদলে `<= 300` করুন। একটি test ব্যর্থ হওয়ার কথা। এমন পরিবর্তনের পরে কোনো test ব্যর্থ না হলে আপনার test খুব কম যাচাই করে। পরিবর্তনটি ফিরিয়ে নিন।
- [ ] ঐচ্ছিক, Docker ও SAM CLI থাকলে: আগের কোনো ল্যাবের function `sam local invoke` ও তৈরি করা একটি event দিয়ে চালান।
- [ ] এমন দুটি ভুল লিখুন যা এই test-গুলো খুঁজে পাবে না। (যেমন: অনুপস্থিত permission, আর template-এ ভুল table-এর নাম।)

## Flashcards

- কোন test অনুপস্থিত IAM permission খুঁজে পায়? :: Deploy করা role দিয়ে AWS-এ চালানো integration test।
- Contract test কী যাচাই করে? :: Producer ও consumer একটি format নিয়ে একমত কি না।
- কোন command আপনার computer-এ function একবার চালায়? :: `sam local invoke`
- কোন command নিজের computer-এ API চালায়? :: `sam local start-api`, port 3000-এ।
- কোন command নমুনা event তৈরি করে? :: `sam local generate-event`
- SAM দিয়ে deploy করা function invoke করে কোন command? :: `sam remote invoke`
- Local function কার credentials ব্যবহার করে? :: আপনার, function-এর role নয়।
- API Gateway mock integration কী দেয়? :: Backend ছাড়াই একটি নির্দিষ্ট response।
- কোন test throttling-এর সমস্যা খুঁজে পায়? :: Load test।
- একটি test কীসে deterministic হয়? :: সময়, random মান ও ID নিয়ন্ত্রণ করলে।
- Coverage কী মাপে? :: কোন লাইন চলেছে, ফলাফল ঠিক কি না তা নয়।
- Step Functions-এর `TestState` API কী করতে পারে? :: একটি state test করতে, mock করা service-ফলাফল দিয়েও।

## Sources

- [Testing serverless functions](https://docs.aws.amazon.com/lambda/latest/dg/testing-guide.html)
- [Test events in the Lambda console](https://docs.aws.amazon.com/lambda/latest/dg/testing-functions.html)
- [sam local invoke](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/using-sam-cli-local-invoke.html)
- [sam local start-api](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/using-sam-cli-local-start-api.html)
- [sam remote invoke](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/using-sam-cli-remote-invoke.html)
- [DynamoDB Local](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/DynamoDBLocal.html)
- [API Gateway mock integrations](https://docs.aws.amazon.com/apigateway/latest/developerguide/how-to-mock-integration.html)
- [Step Functions TestState](https://docs.aws.amazon.com/step-functions/latest/dg/test-state-isolation.html)
- [Step Functions Local](https://docs.aws.amazon.com/step-functions/latest/dg/sfn-local.html)

## Question 1

**Domain:** Testing and Deployment
**Topic:** Testing permissions

একটি Lambda function সব unit test পাস করে এবং `sam local invoke` দিয়ে ঠিকমতো চলে। Deploy করার পরে এটি Amazon DynamoDB থেকে `AccessDeniedException` পায়।

Test-গুলো কেন সমস্যাটি খুঁজে পায়নি?

- A. `sam local invoke` DynamoDB call করতে পারে না
- B. Unit test Lambda console-এ চালাতে হয়
- C. AWS-এ function-এর timeout কম
- D. Local run function-এর role-এর বদলে developer-এর credentials ব্যবহার করেছে

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Local function computer-এর credentials দিয়ে AWS call করে, তাই execution role কখনো পরীক্ষা হয় না। AWS-এ একটি integration test সমস্যাটি দেখাত। Local function DynamoDB call করতে পারে। Unit test-এর জন্য console লাগে না। কম timeout হলে timeout error আসে, request ফিরিয়ে দেওয়া নয়।

</details>

## Question 2

**Domain:** Testing and Deployment
**Topic:** Mock integrations

একটি mobile team-কে আজই নতুন একটি REST API call করতে হবে। এর পেছনের Lambda function তৈরি হবে দুই সপ্তাহ পরে, তবে response-এর format ঠিক হয়ে গেছে।

Mobile team-কে সাহায্য করার সবচেয়ে দ্রুত (FASTEST) উপায় কী?

- A. API Gateway-তে mock integration তৈরি করা, যা নমুনা response ফেরত দেয়
- B. Mobile team-কে production API-তে access দেওয়া
- C. Provisioned concurrency-সহ খালি Lambda function deploy করা
- D. Stage-এ API caching চালু করা

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Mock integration কোনো backend ছাড়াই ঠিক করা response ফেরত দেয়। Production API-তে নতুন method নেই, আর test-এর জন্য তা ব্যবহার করাও উচিত নয়। খালি function মানে code লেখা, deploy করা ও খরচ। Cache-এর জন্য আগে backend-এর response লাগে।

</details>

## Question 3

**Domain:** Testing and Deployment
**Topic:** Test events

Queue তৈরির আগেই একজন developer-এর নিজের computer-এ একটি function test করতে বাস্তবসম্মত একটি Amazon SQS event দরকার।

Developer-এর কোন command ব্যবহার করা উচিত?

- A. `sam deploy --guided`
- B. `aws sqs receive-message`
- C. `sam local generate-event sqs receive-message`
- D. `sam remote invoke`

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Service যে format-এ পাঠায়, SAM CLI সেই format-এ নমুনা event তৈরি করে। Deploy করলে event তৈরি হয় না। Message receive করতে আগে থেকে queue লাগে, আর তা Lambda-র নয়, SQS API-র format ফেরত দেয়। Remote invocation-এর জন্য deploy করা function লাগে।

</details>

## Question 4

**Domain:** Testing and Deployment
**Topic:** Reliable integration tests

একটি integration test queue-এ message পাঠায়, 5 সেকেন্ড অপেক্ষা করে, আর একটি DynamoDB table দেখে। Application ঠিক থাকলেও দশটি build-এর মধ্যে প্রায় একবার এটি ব্যর্থ হয়। মাঝে মাঝে দুটি build একসঙ্গে চলে এবং একই item ID ব্যবহার করে।

কোন দুটি পরিবর্তন test-টিকে নির্ভরযোগ্য করে? (Select TWO.)

- A. Pipeline থেকে test-টি সরানো
- B. প্রতিটি test run-এ আলাদা item ID ব্যবহার করা
- C. Production table-এর ওপর test চালানো
- D. Function-এর memory বাড়ানো
- E. Item না আসা বা সময়সীমা শেষ না হওয়া পর্যন্ত poll করা

<details>
<summary>Answer</summary>

**Answer:** B, E

**Explanation:** আলাদা ডেটা সমান্তরাল build-গুলোকে আলাদা রাখে, আর polling asynchronous কাজের সময়ের সঙ্গে মানিয়ে নেয়। Test না থাকলে আসল ভুল চোখে পড়ে না। Production ডেটা test-এ ব্যবহার করা যাবে না। বেশি memory function দ্রুত করতে পারে, কিন্তু দুটি কারণের কোনোটিই দূর হয় না।

</details>

## Question 5

**Domain:** Testing and Deployment
**Topic:** Kinds of test

একটি team একটি sale-এর সময় স্বাভাবিকের দশ গুণ traffic আশা করছে। সব unit ও integration test পাস করে। Team জানতে চায় function-গুলো throttled হবে কি না।

Team-এর কোন test চালানো উচিত?

- A. API-র জন্য একটি contract test
- B. Production-এর মতো configure করা environment-এ একটি load test
- C. বেশি coverage-এর লক্ষ্যে আরও unit test
- D. কয়েকটি browser window দিয়ে `sam local start-api`

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Throttling নির্ভর করে concurrency ও quota-র ওপর, যা শুধু AWS-এ বাস্তবসম্মত traffic-এ দেখা যায়। Contract test format যাচাই করে। Unit test কখনো AWS-এ পৌঁছায় না। Local API-তে service-এর কোনো limit নেই।

</details>
