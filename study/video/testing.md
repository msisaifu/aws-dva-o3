# Testing AWS applications

**Sources:** manus/day-15.md, gemini/day-20.md

## What can a test tell you?

- Which test belongs on **your computer**?
- Which one needs **real AWS**?
- Can you trust tests that an **AI tool** wrote?

### Narration

A Lambda function is easy to run, and surprisingly hard to test well. Half of its behaviour isn't in your code. It's in the cloud.
+ So which tests belong on your own computer?
+ Which ones need real services?
+ And when a tool writes fifty tests in a minute, and all of them pass, what have you learned?
Those three questions cover this whole topic.

## Five kinds of test

| Test | Checks |
| --- | --- |
| **Unit** | Your logic, without AWS |
| **Integration** | Your code with **real services** |
| **Contract** | That two sides agree on a **format** |
| **End-to-end** | A whole user journey |
| **Load** | Throttling and concurrency |

### Narration

Five kinds of test appear in the exam.
+ A unit test checks your own logic. It takes milliseconds, so write many.
+ An integration test runs your code with real services, such as DynamoDB, in a test environment.
+ A contract test checks that a producer and a consumer agree on the format. If somebody renames a field, the build fails, and not a customer's order.
+ An end-to-end test follows a user through the whole system. It's slow, so keep only a few.
+ A load test shows what happens under heavy traffic.
In a serverless application, a lot of the logic is configuration. Who may call whom? What starts what? So you need more integration tests than usual.

## Thin handler, plain logic

```flow
**Handler:** read the event, build the response
**Logic:** plain functions, tested without AWS
**Storage:** one small part that talks to DynamoDB
```

### Narration

Good tests start with code that's easy to test.
+ Keep the handler thin. It reads the event, and builds the response.
+ Put the real work in plain functions with ordinary arguments. You can test those without any AWS at all.
+ And keep the code that talks to the database in one small place, so that a test can replace it.
Pass in the time and any random values, too. Then a test gives the same result today and tomorrow.

## Question 1

**Domain:** Testing and Deployment
**Topic:** Kinds of test

All unit tests of a function pass. In AWS, it fails with `AccessDeniedException` when it writes to a DynamoDB table.

Which test would have found this before the release?

- A. An integration test with the deployed function and its role
- B. A unit test with a mocked table
- C. A run with `sam local invoke` and the developer's credentials
- D. A test that raises coverage to 100%

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Only a test that uses the deployed role can find a missing permission. A mock doesn't check IAM, and `sam local` uses the developer's credentials. Coverage shows which lines ran, not whether the role is right.

</details>

## What stands in for AWS?

| Stand-in | Good for |
| --- | --- |
| **Stubber**, `aws-sdk-client-mock` | One call, and **simulated errors** |
| **moto** | Many services, in memory |
| **DynamoDB Local** | Real queries, offline |
| **API Gateway mock** | An API **before** the backend exists |

### Narration

For unit tests, something has to stand in for AWS.
+ A stub replaces a single call. It's ideal for errors that are hard to cause, such as throttling.
+ Moto is a Python library that imitates many services in memory. You can write something, and read it back.
+ DynamoDB Local runs real queries on your computer. It ignores permissions and capacity.
+ And a mock integration in API Gateway returns a fixed answer, so that client developers can start before your backend exists. That works only with a REST API, not with an HTTP API.
None of these tells you whether your permissions are right.

## The SAM commands

| Command | Does |
| --- | --- |
| **`sam local generate-event`** | Creates a sample event |
| **`sam local invoke`** | Runs a function once |
| **`sam local start-api`** | Serves your API on your computer |
| **`sam remote invoke`** | Runs the function **in AWS** |

### Narration

The SAM command line gives you a middle way.
+ Don't invent test events. Generate one with the right shape, for S3, for SQS, or for API Gateway.
+ Sam local invoke runs your function once, inside Docker.
+ Start API serves the whole API on your own machine.
+ And remote invoke runs the real function in AWS, with its real role.
Here's the trap. A local run uses your credentials, not the function's role. So something can work perfectly on your computer, and be denied in the cloud.

## Question 2

**Domain:** Testing and Deployment
**Topic:** Mock integrations

A frontend team needs sample responses from a REST API in Amazon API Gateway. The backend will be ready in three weeks. The team wants the LEAST effort.

What should the developer do?

- A. Write a temporary Lambda function for each route
- B. Start an EC2 instance with a test server
- C. Ask the frontend team to wait
- D. Configure mock integrations with sample responses

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** A mock integration returns a fixed answer from API Gateway itself, without a backend. Temporary functions or servers are extra code to write and remove, and waiting costs three weeks.

</details>

## Tests you can rely on

- **Isolated:** each test creates its own data
- **Patient:** poll with a time limit, don't `sleep`
- **Tidy:** clean up, even after a failure

### Narration

A test that fails now and then is worse than no test, because people stop looking. Three habits prevent that.
+ Each test creates its own data, with its own random identifier. Then two builds can't disturb each other.
+ When something happens later, such as a message in a queue, keep checking until it arrives, and set a limit. A fixed wait is either too short or too slow.
+ And clean up, even when the test fails.
Coverage is useful as well, but don't trust it too much. It tells you which lines ran, not whether anybody checked the result.

## Tests written by AI

- Do they fail when the code is **wrong**?
- Did the tool see the **requirement**, or only the code?
- Is there an assertion that **matters**?

### Narration

Now, back to those fifty generated tests. A tool can write them quickly. Whether they're any good is still your question to answer.
+ Break the code on purpose. Change a greater-than sign, or a number. If every test still passes, the tests check too little.
+ A tool that sees only the code describes what the code does, including its mistakes. So give it the requirement.
+ And look at the assertions. A test that only says, the result isn't empty, protects nobody.
In Kiro, a hook can also run the tests every time you save a file.

## Question 3

**Domain:** Testing and Deployment
**Topic:** AI-generated tests

An AI tool generated 40 unit tests from existing code. All of them pass, and coverage is 95%. The developer wants to know whether the tests would notice a mistake.

What should the developer do?

- A. Raise the coverage to 100%
- B. Change the code on purpose, and check that tests fail
- C. Run the tests again in another Region
- D. Ask the tool for 40 more tests

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** A useful test fails when the code is wrong, and a deliberate change shows that directly. Coverage only shows which lines ran. More tests of the same kind, or another Region, wouldn't answer the question.

</details>

## Tests in the pipeline

```flow
**Every commit:** unit and contract tests
**After the merge:** integration tests in a test stack
**During the release:** a `BeforeAllowTraffic` hook
**Every night:** end-to-end and load tests
```

### Narration

Finally, put each test where it helps the most.
+ On every commit, run the fast ones. They should finish within minutes.
+ After the merge, deploy a test stack, and run the integration tests there.
+ During the release, a hook can check the new version before users reach it.
+ And at night, there's time for the slow ones.
And when something breaks in production? First write a test that shows the mistake. Then correct it. That mistake won't come back.

## Recap

- **Permissions:** test in AWS
- **Before the backend exists:** mock integration
- **Sample event:** `sam local generate-event`
- **Good test:** it fails when the code is wrong

### Narration

Four things to remember.
+ Only a test in AWS can find a missing permission.
+ If clients need an API before it exists, use a mock integration.
+ Generate your events. Don't invent them.
+ And a good test fails when the code is wrong. If you've never seen it fail, you don't know what it does.
The lab lets you do exactly that. You'll break your own code, and see which tests notice.
