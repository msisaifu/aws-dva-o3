# Day 20: Testing strategies and AI-generated tests

**Domain:** Testing and Deployment (22%)

An AI tool can write fifty tests in a minute. All fifty may pass, and still check nothing that matters. This day is about knowing what a good test is, so that you can let a tool write it and still trust it.

## Objectives

- [ ] Draw the testing pyramid for a serverless application
- [ ] Decide what to mock, and what to test in AWS
- [ ] Create a mock integration in API Gateway
- [ ] Use the SAM CLI for local and remote tests
- [ ] Let an AI tool write tests, and check their quality
- [ ] Automate regression tests in a pipeline

## Core concepts

### The pyramid for serverless applications

| Level | Number | Checks | Where |
| --- | --- | --- | --- |
| **End-to-end** (top) | Few | The path of a user through the whole system | Deployed test stack |
| **Integration** (middle) | More than usual | Permissions, events, queries, configuration | **Real AWS services** in a test stack |
| **Contract** (beside it) | One for each interface | The format of requests and events | In the build |
| **Unit** (base) | Many | Your own logic | On your computer |

In a serverless application, much of the logic is **configuration**: who may call whom, which event starts what. That's why the middle is wider than in a classic application. AWS recommends testing against real services in the cloud whenever that is practical.

### What do I mock?

```flow
What do you want to check?
**My logic:** mock AWS, run on the computer | **The connection between services:** don't mock, use a test stack
Is the other side **not ready**, or does it cost money for each call?
Yes: use a mock, and add a contract test | No: use the real one
```

| Tool | Replaces |
| --- | --- |
| Stubber, moto, `aws-sdk-client-mock` | The AWS SDK in unit tests |
| DynamoDB Local | DynamoDB, for queries |
| **API Gateway mock integration** | A backend that isn't ready |
| `sam local` | The Lambda runtime, inside Docker |
| Step Functions `TestState` | A whole workflow, when you want to check one state |

### API Gateway mock integrations

A **REST API** can answer without any backend. This is useful for client developers, for CORS preflight requests, and for a maintenance message.

```yaml
/orders/{id}:
  get:
    responses:
      "200":
        description: A sample order
        content: {}
    x-amazon-apigateway-integration:
      type: mock
      requestTemplates:
        application/json: '{"statusCode": 200}'
      responses:
        default:
          statusCode: "200"
          responseTemplates:
            application/json: '{"id": "$input.params(''id'')", "status": "SENT"}'
```

- The **request template** must return a `statusCode`. It chooses which response is sent.
- The **response template** holds the sample answer.
- HTTP APIs don't have mock integrations.

### Contract tests

The producer and the consumer share a description of the format, such as an OpenAPI file or a JSON Schema. Each side tests against it in its own build. So a renamed field fails in a build, not at a customer's.

For events, the **EventBridge schema registry** can store the schemas. Adding an optional field is safe. Removing or renaming a field needs a new version.

### Tests from an AI tool

| Task | How AI helps | Your check |
| --- | --- | --- |
| Unit tests | Writes cases, also for limits and errors | Does the test **fail** when the code is wrong? |
| Integration tests | Writes set-up, test and clean-up | Does it use a test stack, never production? |
| Coverage | Finds lines without a test | Do the new tests check results? |
| Failed builds | Summarises the log and suggests a cause | Is the cause right, or was only the test changed? |
| Regression | Writes a test for a corrected mistake | Did it fail **before** the correction? |

**Kiro** can derive tests from the acceptance criteria in a spec, and a **hook** can start the tests after each saved file. Older material uses **Amazon Q Developer** for the same purpose. AWS ends support for its IDE plugins on 30 April 2027.

Typical weaknesses of generated tests:

- They describe what the code **does**, including its mistakes, not what it **should do**. So give the tool the requirement, not only the code.
- They mock so much that only the mock is tested.
- They have no assertion that matters, for example only "is not empty".
- They contain realistic personal data. Use invented data.

### Regression tests in the pipeline

```flow
**Every commit:** unit and contract tests in CodeBuild, within minutes
**After the merge:** deploy a test stack, then run integration tests
**During the release:** a `BeforeAllowTraffic` hook checks the new version
**Every night:** end-to-end and load tests
Something breaks in production? First write a test that **shows the mistake**, then correct it
```

A test that sometimes fails must be repaired or removed. If people get used to red builds, the pipeline protects nobody.

### CLI cheat sheet

| Goal | Command |
| --- | --- |
| Create a sample event | `sam local generate-event s3 put > event.json` |
| Run a function once | `sam local invoke Orders -e event.json` |
| Serve the API | `sam local start-api` |
| Endpoint for automated tests | `sam local start-lambda` |
| Set variables | `sam local invoke Orders --env-vars env.json` |
| Attach a debugger | `sam local invoke Orders -d 5858` |
| Invoke in AWS | `sam remote invoke Orders --stack-name dev --event-file event.json` |
| Send changes quickly | `sam sync --watch --stack-name dev` |
| Follow the log | `sam logs --stack-name dev --tail` |
| Check a REST API method without deploying it | `aws apigateway test-invoke-method` |
| Test a workflow state | `aws stepfunctions test-state` |

## Exam traps and keywords

| If you see | Think |
| --- | --- |
| "Clients need the API before the backend exists" | Mock integration |
| "Verify that the function can write to the table" | Integration test in AWS |
| "Consumers broke after a field was renamed" | Contract test |
| "Generate unit tests quickly" | An AI coding tool, then a review |
| "Run tests automatically when a file is saved" | A Kiro hook |
| "Make sure that a mistake never returns" | Regression test in the pipeline |

- **Trap: `sam local` checks the function's IAM role.** It uses your credentials.
- **Trap: a mock integration in an HTTP API.** Only REST APIs have it.
- **Trap: AI-generated tests prove that the code is right.** They may repeat its mistakes.
- **Trap: test only with `sam local`, because the cloud costs money.** Permissions and events can't be checked that way.

## Hands-on lab

You will find out whether tests are any good, by breaking the code on purpose. This runs on your computer and costs nothing.

- [ ] Save this as `discount.py`. The **requirement** is: orders of AUD 100 or more get 10% off, prices never fall below zero, and negative totals are refused.

```python
def price(total):
    if total < 0:
        raise ValueError("total must not be negative")
    if total > 100:
        return round(total * 0.9, 2)
    return total
```

- [ ] A tool that only saw the code wrote these tests. Save them as `test_generated.py`, and run them with `pytest`. They all pass:

```python
from discount import price


def test_small_order():
    assert price(50) == 50


def test_boundary():
    assert price(100) == 100


def test_large_order():
    assert price(200) is not None
```

- [ ] Compare them with the requirement. One test **confirms a mistake**, and one checks almost nothing. Which are they?
- [ ] Save better tests as `test_requirement.py`. They come from the requirement:

```python
import pytest

from discount import price


@pytest.mark.parametrize("total, expected", [
    (0, 0),
    (99.99, 99.99),
    (100, 90),
    (200, 180),
])
def test_discount_from_100(total, expected):
    assert price(total) == expected


def test_refuses_negative_total():
    with pytest.raises(ValueError):
        price(-1)
```

- [ ] Run them. `test_discount_from_100` fails for 100. Correct the code with `>=`, and delete the wrong generated test.
- [ ] Save this as `mutate.py`. It breaks the code in small ways and checks that your tests notice:

```python
import pathlib
import subprocess
import sys

FILE = pathlib.Path("discount.py")
CHANGES = [(">= 100", "> 100"), ("0.9", "0.8"), ("total < 0", "total < -5")]
original = FILE.read_text()

try:
    for old, new in CHANGES:
        assert old in original, f"{old} not found"
        FILE.write_text(original.replace(old, new))
        run = subprocess.run([sys.executable, "-B", "-m", "pytest", "-q", *sys.argv[1:]], capture_output=True)
        print(f"{old} -> {new}:", "noticed" if run.returncode == 1 else "NOT NOTICED")
finally:
    FILE.write_text(original)
```

- [ ] Run `python mutate.py test_requirement.py`. All three changes are noticed. Then write a file with only the test for 200 that says `is not None`, and compare.
- [ ] Optional: ask an AI coding tool for tests of a function of your own. Give it the requirement, and then use the same check.
- [ ] Clean up: delete the folder.

## Flashcards

- Which level of the pyramid has the most tests? :: Unit tests.
- Why do serverless applications need many integration tests? :: Much of their logic is configuration, such as permissions and events.
- Which API type supports mock integrations? :: REST APIs.
- What must the request template of a mock integration return? :: A `statusCode`.
- What does a contract test prevent? :: That a changed format breaks a consumer.
- What does `sam local start-lambda` give? :: A local Lambda endpoint for automated tests.
- What does `sam remote invoke` test? :: The function that is deployed in AWS.
- What is the main risk of tests written from the code alone? :: They confirm the code's mistakes.
- How do you check the quality of a test? :: Break the code, and see whether the test fails.
- When do you write a regression test? :: Before you correct the mistake, so that you see it fail.
- What can start tests in Kiro after saving a file? :: A hook.
- Which hook checks a new Lambda version before users reach it? :: `BeforeAllowTraffic`

## Sources

- [Testing serverless functions](https://docs.aws.amazon.com/lambda/latest/dg/testing-guide.html)
- [Mock integrations](https://docs.aws.amazon.com/apigateway/latest/developerguide/how-to-mock-integration.html)
- [sam local invoke](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/using-sam-cli-local-invoke.html)
- [Automated tests with AWS SAM](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/serverless-sam-cli-using-automated-tests.html)
- [sam remote invoke](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/using-sam-cli-remote-invoke.html)
- [Step Functions TestState](https://docs.aws.amazon.com/step-functions/latest/dg/test-state-isolation.html)
- [EventBridge schemas](https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-schema.html)
- [Kiro hooks](https://kiro.dev/docs/hooks/)
- [Amazon Q Developer](https://docs.aws.amazon.com/amazonq/latest/qdeveloper-ug/what-is.html)
- [DVA-C03 Domain 3: testing and deployment](https://docs.aws.amazon.com/aws-certification/latest/developer-associate-03/developer-associate-03-domain3.html)

## Question 1

**Domain:** Testing and Deployment
**Topic:** Kinds of test

After each release, a Lambda function fails because its role lacks a permission or its event source is configured wrongly. All unit tests pass each time.

What should the team add to the pipeline?

- A. More unit tests with mocks
- B. A higher coverage target
- C. Integration tests against a deployed test stack
- D. Tests with `sam local invoke`

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Permissions and event sources exist only in AWS, so only a test there can check them. Mocks replace exactly the part that fails. Coverage measures executed lines, not configuration. A local run uses the developer's or the build's credentials, not the function's role.

</details>

## Question 2

**Domain:** Testing and Deployment
**Topic:** AI-generated tests

An AI tool writes tests for an existing function. All pass at once. Later, customers find a wrong calculation that one of the tests describes as correct.

What would have prevented this MOST effectively?

- A. Tests that are based on the requirements, and a review of the expected values
- B. A larger number of generated tests
- C. A faster build machine
- D. Running the same tests twice

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Tests derived from the code repeat its mistakes. Only the requirement says which result is right. More tests of the same kind repeat the same mistake. The speed and the number of runs don't change what a test expects.

</details>

## Question 3

**Domain:** Testing and Deployment
**Topic:** Mock integrations

A developer adds a mock integration to a REST API in API Gateway. Each call returns an internal server error, although the response template contains valid JSON.

What is the MOST likely cause?

- A. The Lambda function's timeout is too short
- B. The API needs a usage plan
- C. The mock integration must be deployed in a VPC
- D. The request template doesn't return a `statusCode`

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** A mock integration uses the status code from the request template to choose the response. Without it, API Gateway can't find one. No Lambda function is involved. A usage plan limits clients, and a missing key gives another error. A mock has no connection to a VPC.

</details>

## Question 4

**Domain:** Testing and Deployment
**Topic:** Contract tests

Two teams own an order service and a shipping service. The order team renames a field in its event, and shipping stops. Both teams' own tests passed.

Which measure finds this earliest?

- A. A load test each month
- B. A contract test in the order service's build against the shared schema
- C. An alarm on the shipping queue's length
- D. A manual check after each release

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The contract test fails in the build, before the change is released. A load test checks traffic, not formats. The alarm goes off only after customers are affected. A manual check comes late, and is easy to forget.

</details>

## Question 5

**Domain:** Testing and Deployment
**Topic:** Regression tests

A team has corrected a serious mistake. It wants to be sure that this mistake never reaches production again, without manual work.

Which TWO steps are needed? (Select TWO.)

- A. Write a test that fails with the old code and passes with the new code
- B. Write the mistake down in the wiki
- C. Increase the function's memory
- D. Run the test in CodeBuild on each commit, and stop the pipeline if it fails
- E. Turn off automatic deployments

<details>
<summary>Answer</summary>

**Answer:** A, D

**Explanation:** The test proves that it recognises the mistake, and the pipeline runs it without anybody remembering. A wiki page depends on people reading it. Memory has nothing to do with a mistake in the logic. Without automatic deployments, there is more manual work, not less.

</details>
