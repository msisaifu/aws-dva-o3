# Day 15: Testing AWS applications

**Domain:** Testing and Deployment (22%)

A Lambda function is easy to run and surprisingly hard to test well, because half of the behaviour is in the cloud. The skill is knowing which test belongs on your computer, and which one needs real services.

## Objectives

- [ ] Choose between unit, integration, contract, end-to-end and load tests
- [ ] Mock AWS services without testing only your mock
- [ ] Create test events for a function
- [ ] Run a function and an API locally with AWS SAM
- [ ] Write tests that give the same result each time, and clean up after themselves
- [ ] Measure coverage, and say what it doesn't tell you

## Core concepts

### Five kinds of test

| Test | Checks | Runs | Speed |
| --- | --- | --- | --- |
| **Unit** | One function's logic, without AWS | On your computer and in every build | Milliseconds |
| **Integration** | Your code together with real services, such as DynamoDB | In a test environment in AWS | Seconds |
| **Contract** | That producer and consumer agree on the format of a request or event | In every build | Fast |
| **End-to-end** | A whole user journey, from the API to the result | In a deployed environment | Slow |
| **Load** | Behaviour under heavy traffic: throttling, latency, concurrency | In an environment like production | Minutes or more |

Write many unit tests, fewer integration tests, and only a few end-to-end tests. A unit test can't find a missing IAM permission, a wrong queue policy or a service limit. **AWS recommends testing in the cloud** for those, because no emulator behaves exactly like the real service.

### Code that is easy to test

Keep the handler thin. It translates the event, and a normal function does the work:

```flow
**Handler:** read the event, call the logic, build the response
**Logic:** plain functions with normal arguments, tested without AWS
**Storage:** one small object that talks to DynamoDB, replaced in unit tests
```

### Mocking AWS

| Way | Good for | Weakness |
| --- | --- | --- |
| Pass in a fake object | Unit tests of your logic | Only as true as your fake |
| **Botocore Stubber** (Python) or `aws-sdk-client-mock` (JavaScript) | Checking the exact request, and simulating errors such as throttling | Tied to single calls |
| **moto** (Python), a library that imitates many services in memory | Tests that write and read again | It doesn't check IAM by default |
| **DynamoDB Local** | Real queries and expressions, offline | One service. It ignores IAM permissions and capacity. |
| **API Gateway mock integration** | A fixed answer for client developers, before the backend exists | No logic |
| `TestState` API of Step Functions | One state of a workflow, with mocked service results | Not the whole workflow |

Step Functions Local still exists, but AWS says that it's **unsupported**. Older material recommends it.

### Test events

A test event is the JSON that the function receives. Its shape depends on the source, so don't invent it:

```bash
sam local generate-event sqs receive-message
sam local generate-event apigateway aws-proxy
sam local generate-event s3 put
```

In the Lambda console, a test event can be **private** (only for you) or **shareable** (for everybody in the account with access). Save important events beside your tests, including broken ones.

### Testing with AWS SAM

| Command | What it does | Docker |
| --- | --- | --- |
| `sam local invoke` | Runs a function **once** with an event | Needed |
| `sam local start-api` | Serves your API at `http://127.0.0.1:3000` | Needed |
| `sam local start-lambda` | Offers a local Lambda endpoint, for the CLI, SDKs and automated tests | Needed |
| `sam remote invoke` | Invokes the function **in AWS** | Not needed |
| `sam sync --watch` | Sends each code change to a development stack within seconds | Not needed for most functions |

- `--env-vars file.json` sets environment variables for a local run. `--debug-port` lets a debugger connect.
- A local function calls **real** AWS services with **your** credentials, unless you point it elsewhere. So a missing permission in the function's role doesn't show up.

### Reliable tests

- **Isolated:** each test creates its own data. Use a random ID or a separate stack, so that two builds don't disturb each other.
- **Deterministic:** pass in the time, random values and IDs. A test that sometimes fails is soon ignored.
- **Asynchronous work:** poll for the result with a time limit. A fixed `sleep` is either too short or too slow.
- **Clean:** delete the data even if the test fails, for example in a fixture's last part. A TTL on test items catches the rest.
- **Separate:** never run tests against production data.

**Coverage** shows which lines ran, not whether the results were checked. A low number is a warning. A high one is no proof.

## Exam traps and keywords

| If you see | Think |
| --- | --- |
| "Test a function locally before deploying" | `sam local invoke` |
| "Test an API on the developer's computer" | `sam local start-api` |
| "Create a sample S3 event" | `sam local generate-event` |
| "Frontend team needs responses before the backend is ready" | API Gateway mock integration |
| "Works locally, `AccessDenied` in AWS" | Local runs use your credentials, not the function's role |
| "Find concurrency and throttling problems" | Load test |
| "Share test events with the team" | Shareable test events |

- **Trap: unit tests find missing permissions.** Only a test with the deployed role does.
- **Trap: mock everything in an integration test.** Then it's a unit test.
- **Trap: testing with production tables.** Use a separate environment.
- **Trap: 100% coverage means no bugs.** It means that every line ran once.

## Hands-on lab

Everything runs on your computer, without an AWS account.

- [ ] Create a folder, then install the tools in a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install boto3 "moto[dynamodb]" pytest pytest-cov
```

- [ ] Save this as `app.py`:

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

- [ ] Save this as `test_app.py`. The first two tests are unit tests. The others use an imitation of DynamoDB:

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

- [ ] Run the tests, and record the coverage:

```bash
pytest --cov=app --cov-report=term-missing
```

- [ ] Change `<= 200` to `<= 300` in `app.py`. One test must fail. If no test fails after a change like this, your tests check too little. Undo the change.
- [ ] Optional, with Docker and the SAM CLI: run the function of an earlier lab with `sam local invoke` and a generated event.
- [ ] Write down two mistakes that these tests can't find. (For example: a missing permission, and a wrong table name in the template.)

## Flashcards

- Which test finds a missing IAM permission? :: An integration test in AWS with the deployed role.
- What does a contract test check? :: That producer and consumer agree on a format.
- Which command runs a function once on your computer? :: `sam local invoke`
- Which command serves an API locally? :: `sam local start-api`, on port 3000.
- Which command creates a sample event? :: `sam local generate-event`
- Which command invokes a deployed function with SAM? :: `sam remote invoke`
- Whose credentials does a local function use? :: Yours, not the function's role.
- What does an API Gateway mock integration give? :: A fixed response without a backend.
- Which tests find throttling problems? :: Load tests.
- What makes a test deterministic? :: It controls time, random values and IDs.
- What does coverage measure? :: Which lines ran, not whether the results are right.
- What can Step Functions' `TestState` API do? :: Test one state, also with mocked service results.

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

A Lambda function passes all unit tests and runs correctly with `sam local invoke`. After deployment, it gets `AccessDeniedException` from Amazon DynamoDB.

Why did the tests not find the problem?

- A. `sam local invoke` can't call DynamoDB
- B. Unit tests must run in the Lambda console
- C. The function's timeout is shorter in AWS
- D. The local run used the developer's credentials instead of the function's role

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** A local function calls AWS with the credentials on the computer, so the execution role is never tested. An integration test in AWS would show the problem. Local functions can call DynamoDB. The console isn't needed for unit tests. A short timeout gives a timeout error, not a refused request.

</details>

## Question 2

**Domain:** Testing and Deployment
**Topic:** Mock integrations

A mobile team needs to call a new REST API today. The Lambda functions behind it will be ready in two weeks, but the response format is agreed.

What is the FASTEST way to help the mobile team?

- A. Create mock integrations in API Gateway that return sample responses
- B. Give the mobile team access to the production API
- C. Deploy empty Lambda functions with provisioned concurrency
- D. Turn on API caching for the stage

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** A mock integration returns the agreed response without any backend. The production API doesn't have the new methods, and shouldn't be used for tests. Empty functions are code to write, deploy and pay for. A cache needs a backend's response first.

</details>

## Question 3

**Domain:** Testing and Deployment
**Topic:** Test events

A developer needs a realistic Amazon SQS event to test a function on their own computer before the queue exists.

Which command should the developer use?

- A. `sam deploy --guided`
- B. `aws sqs receive-message`
- C. `sam local generate-event sqs receive-message`
- D. `sam remote invoke`

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The SAM CLI generates sample events in the format that the service sends. Deploying doesn't create an event. Receiving a message needs an existing queue, and returns the SQS API's format rather than Lambda's. Remote invocation needs a deployed function.

</details>

## Question 4

**Domain:** Testing and Deployment
**Topic:** Reliable integration tests

An integration test sends a message to a queue, waits 5 seconds, and checks a DynamoDB table. It fails about once in ten builds, although the application works. Two builds sometimes run at the same time and use the same item ID.

Which TWO changes make the test reliable? (Select TWO.)

- A. Remove the test from the pipeline
- B. Use a unique item ID for each test run
- C. Run the test against the production table
- D. Increase the function's memory
- E. Poll for the item until it appears or a time limit passes

<details>
<summary>Answer</summary>

**Answer:** B, E

**Explanation:** Unique data keeps parallel builds apart, and polling adapts to the time that asynchronous work takes. Without the test, real mistakes go unnoticed. Production data must not be used for tests. More memory might make the function faster, but neither cause goes away.

</details>

## Question 5

**Domain:** Testing and Deployment
**Topic:** Kinds of test

A team expects ten times the normal traffic during a sale. All unit and integration tests pass. The team wants to know whether the functions will be throttled.

Which test should the team run?

- A. A contract test for the API
- B. A load test in an environment that is configured like production
- C. More unit tests with a higher coverage target
- D. `sam local start-api` with several browser windows

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Throttling depends on concurrency and quotas, which only show under realistic traffic in AWS. A contract test checks formats. Unit tests never reach AWS. A local API has none of the service's limits.

</details>
