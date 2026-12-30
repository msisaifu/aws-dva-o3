# Day 15: Testing AWS applications

## Question 1

**Domain:** Testing and Deployment
**Topic:** Contract tests
**Day:** 15

The order service publishes events that the invoice service reads. The order team renamed the field `total` to `amount`. All tests of both teams passed, but invoices failed in production.

Which kind of test would have found this in the build?

- A. A load test of the order service
- B. More unit tests for the invoice calculation
- C. A contract test for the event's format
- D. A coverage report for both of the services

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** A contract test checks that producer and consumer agree on the format, so a renamed field fails in the build. A load test looks at behaviour under heavy traffic. Unit tests of the calculation use their own input, which still has the old field. Coverage shows which lines ran and knows nothing about the other service.

</details>

## Question 2

**Domain:** Testing and Deployment
**Topic:** Shareable test events
**Day:** 15

A developer saved a useful test event for a function in the Lambda console. Colleagues with access to the same account can't see it. The team wants to use the event in the console without copying files.

What should the developer do?

- A. Save the event as a shareable test event
- B. Publish a new version of the function
- C. Add the event to a Lambda layer
- D. Store the event in an environment variable

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** A private test event is visible only to the person who created it, while a shareable one is available to others in the account who have access. A version freezes the code and configuration, not somebody's test events. Files in a layer or text in an environment variable don't appear in the console's list of test events.

</details>

## Question 3

**Domain:** Testing and Deployment
**Topic:** Quick feedback in AWS
**Day:** 15

A developer changes a function's code many times a day and tests each change in a development stack in AWS. A full `sam deploy` takes several minutes for each change.

Which command gives the FASTEST feedback in the cloud?

- A. `sam local invoke`
- B. `sam sync --watch`
- C. `sam deploy --guided`
- D. `sam local generate-event`

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The sync command watches the project and sends each code change to the development stack within seconds. A local invocation is quick but doesn't run in the cloud. A guided deployment asks questions and still updates the whole stack. Generating an event only creates sample input.

</details>

## Question 4

**Domain:** Testing and Deployment
**Topic:** Remote invocation
**Day:** 15

A developer's laptop isn't allowed to run Docker. The function `Orders` is already deployed in the stack `dev`. The developer wants to test it with the event in `event.json`, by using the AWS SAM CLI.

Which command should the developer use?

- A. `sam local invoke Orders -e event.json`
- B. `sam local start-lambda Orders --event-file event.json`
- C. `sam local start-api --stack-name dev`
- D. `sam remote invoke Orders --stack-name dev --event-file event.json`

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** A remote invocation runs the deployed function in AWS, so the laptop needs no Docker. The three local commands start the function in a container on the laptop. They would also test the code on the laptop and not the deployed function.

</details>

## Question 5

**Domain:** Testing and Deployment
**Topic:** Local AWS credentials
**Day:** 15

A deployed function reads a DynamoDB table without problems. When a new developer runs the same function with `sam local invoke`, the read fails with `AccessDeniedException`. The template and the code are unchanged.

What is the MOST likely cause?

- A. The function's execution role lost its permission
- B. The developer's own credentials can't read the table
- C. DynamoDB accepts requests only from deployed functions
- D. The local container has no route to the internet

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** A local function calls AWS with the credentials on the computer, not with the execution role. The deployed function still works, so its role is fine. DynamoDB checks permissions and not whether the caller is a deployed function. Without a network route, the call would time out and never reach a permission check.

</details>

## Question 6

**Domain:** Testing and Deployment
**Topic:** Coverage
**Day:** 15

A manager is pleased with 100% coverage. A developer looks at one of the tests:

```python
def test_discount():
    price_with_discount(200)
```

The function returns a wrong price, but the test passes. What is the BEST explanation?

- A. The test runs the lines but doesn't check the result
- B. Coverage tools count only lines that don't have mistakes
- C. The test must run in AWS to calculate the right price
- D. The function needs a mock for its numeric argument

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Coverage shows which lines ran, and this test has no assertion, so any result passes. Coverage tools can't tell right code from wrong code. A calculation without AWS services gives the same result on a computer and in the cloud. A plain number doesn't need a mock.

</details>

## Question 7

**Domain:** Testing and Deployment
**Topic:** Mocking errors
**Day:** 15

A Python function must handle `ThrottlingException` from an AWS service in a special way. A developer needs a unit test that makes the SDK client raise exactly this error, without calling AWS.

What should the developer use?

- A. `sam local start-api` with many requests at once
- B. A load test against a table with low capacity
- C. An API Gateway mock integration with status 429
- D. The Botocore Stubber with a client error response

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** The Stubber returns prepared responses and errors from the client itself, so the test is fast and repeatable. A local API doesn't make AWS services throttle. A load test calls AWS, is slow and can't promise the error at the right moment. A mock integration replaces a backend of an API and has no effect on the function's SDK client.

</details>

## Question 8

**Domain:** Testing and Deployment
**Topic:** Automated tests with AWS SAM
**Day:** 15

An automated test in Python must call a function on the build machine through the AWS SDK, before anything is deployed:

```python
client = boto3.client("lambda", endpoint_url="http://127.0.0.1:3001")
client.invoke(FunctionName="Orders", Payload=event)
```

Which command must be running first?

- A. `sam remote invoke`
- B. `sam sync --watch`
- C. `sam local start-lambda`
- D. `sam local generate-event`

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** This command offers a local endpoint that behaves like the Lambda API, so the SDK can invoke functions on the machine. A remote invocation and a sync both work with a stack in AWS. Generating an event creates input for a test and doesn't start an endpoint.

</details>

## Question 9

**Domain:** Testing and Deployment
**Topic:** Limits of moto
**Day:** 15

A team tests its functions with moto. All tests pass, including one that deletes an item. In the test stack, the delete fails because the role has only `dynamodb:PutItem`.

Why didn't the tests find this?

- A. moto can't imitate delete operations
- B. moto doesn't check IAM permissions by default
- C. moto runs all calls with the function's role
- D. moto needs DynamoDB Local to delete an item

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The library imitates the service in memory and lets every call through unless IAM checks are turned on. Only a test with the deployed role shows a missing permission reliably. Deleting items is supported, as the passing test shows. The library knows nothing about the function's role, and it works without DynamoDB Local.

</details>

## Question 10

**Domain:** Testing and Deployment
**Topic:** Deterministic tests
**Day:** 15

This test passes most of the time but fails in builds that run around midnight:

```python
def make_report():
    return {"date": datetime.now().strftime("%Y-%m-%d")}

def test_report():
    expected = datetime.now().strftime("%Y-%m-%d")
    assert make_report()["date"] == expected
```

What is the BEST correction?

- A. Pass the current time to `make_report` as an argument
- B. Repeat the test up to three times until it passes
- C. Schedule all builds for the middle of the day
- D. Remove the assertion, and check only that no error occurs

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** With the time as an argument, the test can use a fixed value and always gives the same result. Repeating hides the cause, and people learn to ignore failures. A schedule avoids the problem only until somebody builds at night. Without the assertion, the test no longer checks the date.

</details>

## Question 11

**Domain:** Testing and Deployment
**Topic:** Event formats
**Day:** 15

A developer tests a function with this handwritten event, and it works. Behind an API Gateway proxy integration, every request fails with `KeyError: 'text'`:

```python
# test event: {"text": "revise SAM"}
def handler(event, context):
    note = event["text"]
```

Which TWO steps should the developer take? (Select TWO.)

- A. Increase the timeout of the function
- B. Generate the test event with `sam local generate-event apigateway aws-proxy`
- C. Save the handwritten event as a shareable test event
- D. Add CORS headers to the function's response
- E. Read the text from the JSON string in `event["body"]`

<details>
<summary>Answer</summary>

**Answer:** B, E

**Explanation:** A proxy integration puts the client's JSON as a string in the body, so the code must parse it. A generated event has the real shape and would have shown the mistake before the deployment. A longer timeout doesn't add a missing key, and sharing the wrong event spreads the problem. CORS matters to browsers and has nothing to do with how the function reads its input.

</details>

## Question 12

**Domain:** Testing and Deployment
**Topic:** Overriding environment variables
**Day:** 15

A SAM template has the functions `Orders` and `Invoices`. Both read `TABLE_NAME`. For local runs, only `Orders` should use the table `orders-test`. The developer runs `sam local invoke Orders --env-vars env.json`.

What should `env.json` contain?

- A. `{"TABLE_NAME": "orders-test"}`
- B. `{"Orders": {"TABLE_NAME": "orders-test"}}`
- C. `{"Parameters": {"TABLE_NAME": "orders-test"}}`
- D. `{"Environment": {"Variables": {"TABLE_NAME": "orders-test"}}}`

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The file groups the variables under the logical ID of the function that they belong to. A plain object without a function name isn't the JSON format that the CLI expects. The key for parameters applies the value to every function, so the other one would get it as well. The nested environment form belongs in a template, not in this file.

</details>

## Question 13

**Domain:** Testing and Deployment
**Topic:** Testable code
**Day:** 15

A developer can't test the discount rule of this function without a DynamoDB table:

```python
def handler(event, context):
    item = table.get_item(Key={"id": event["id"]})["Item"]
    price = item["price"] * 0.9 if item["price"] >= 100 else item["price"]
    table.update_item(Key={"id": event["id"]}, UpdateExpression="SET total = :t",
                      ExpressionAttributeValues={":t": price})
```

Which change makes the rule easiest to test?

- A. Move the call to `get_item` outside the handler
- B. Give the function more memory and a longer timeout
- C. Split the handler into two Lambda functions with a queue between them
- D. Move the price rule into a plain function that takes a price

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** A plain function with normal arguments can be tested in milliseconds without AWS, and the handler stays thin. Reading the item outside the handler still needs the table, and the event isn't known there. Memory and timeout don't change the structure. Two functions add a queue to test, and the rule would still sit beside calls to AWS.

</details>

## Question 14

**Domain:** Testing and Deployment
**Topic:** Test data cleanup
**Day:** 15

An integration test leaves items in the test table whenever an assertion fails:

```python
def test_order(table):
    table.put_item(Item={"id": "t-1", "status": "NEW"})
    process("t-1")
    assert table.get_item(Key={"id": "t-1"})["Item"]["status"] == "DONE"
    table.delete_item(Key={"id": "t-1"})
```

What should the developer change?

- A. Move the deletion to the part of a fixture after `yield`
- B. Move the deletion to the line before the assertion
- C. Run the test against the production table instead
- D. Add a second deletion at the end of the test

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The last part of a fixture runs even if the test fails, so the item is always removed. If the deletion comes before the assertion, the test can't read the item that it wants to check. Tests must never use production data. A second deletion at the end is skipped in the same way as the first, because a failed assertion stops the test.

</details>

## Question 15

**Domain:** Testing and Deployment
**Topic:** Step Functions testing
**Day:** 15

A Step Functions workflow has 20 states. A developer changed the input processing of one state that calls a Lambda function. The function isn't deployed yet. The developer wants to test only this state, with a prepared result for the function.

What should the developer use?

- A. Step Functions Local, which AWS recommends for this
- B. An end-to-end test that starts the whole workflow
- C. The `TestState` API with a mocked service result
- D. A Lambda test event for the function's console page

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** This API runs a single state and accepts a mocked result for the service that it calls. AWS describes Step Functions Local as unsupported. A test of the whole workflow runs all the other states and fails without the function. A test event invokes a function, and here the function doesn't exist and the change is in the workflow.

</details>

## Question 16

**Domain:** Testing and Deployment
**Topic:** Choosing test levels
**Day:** 15

A pipeline runs 400 end-to-end tests for every commit. A build takes two hours, and tests often fail for unclear reasons. Most of these tests check price calculations and input rules.

What should the team do?

- A. Run all 400 tests in parallel against the production environment
- B. Turn most of them into unit tests, and keep a few complete journeys
- C. Replace all of them with one load test that runs each night
- D. Keep all 400 tests, and ignore the failures that disappear

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Calculations and input rules are plain logic, which unit tests check within milliseconds and with a clear cause for each failure. A few end-to-end tests still cover the most important journeys. Tests don't belong in production, and a load test measures behaviour under traffic, not correct prices. Ignored failures make the pipeline worthless.

</details>

## Question 17

**Domain:** Testing and Deployment
**Topic:** Debugging locally
**Day:** 15

A function gives a wrong result for one saved event. The developer wants to stop at a line of code on the laptop and inspect the variables with the debugger of the code editor.

How should the developer run the function?

- A. `sam remote invoke` with the option `--event-file`
- B. `sam sync` with the option `--watch`
- C. `sam local invoke` with the option `--env-vars`
- D. `sam local invoke` with the option `--debug-port`

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** The debug port lets a debugger connect to the function while it runs in the local container. A remote invocation runs in AWS, where the editor isn't attached. The sync command sends changes to a stack. The option for environment variables only sets values for the local run.

</details>

## Question 18

**Domain:** Testing and Deployment
**Topic:** DynamoDB Local
**Day:** 15

A team runs all its data tests with DynamoDB Local. The queries and expressions behave as expected.

Which TWO problems can these tests NOT find? (Select TWO.)

- A. A condition expression that has a syntax error
- B. An execution role that doesn't allow `dynamodb:Query`
- C. A key condition that returns the wrong items
- D. Throttling because the table's write capacity is too low
- E. A missing value in `ExpressionAttributeValues`

<details>
<summary>Answer</summary>

**Answer:** B, D

**Explanation:** DynamoDB Local ignores IAM permissions and capacity settings, so both problems appear only in AWS. It does evaluate real expressions and queries. Therefore a syntax error, a missing value or a wrong key condition shows up in a local test.

</details>

## Question 19

**Domain:** Testing and Deployment
**Topic:** Leftover test data
**Day:** 15

Integration tests delete their items in a fixture. Sometimes the build machine is stopped in the middle of a test, so the deletion never runs. Old items collect in the test table. The team wants a safety net with the LEAST effort.

What should the developer add?

- A. A nightly Lambda function that scans the table and deletes old items
- B. A rule that nobody may stop a build while the tests are running
- C. A TTL attribute on each test item, with an expiry time soon after the test
- D. A longer time limit for the tests in the build

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** DynamoDB deletes expired items by itself, even if the test never finished, and there is no code to run. A nightly function works too, but it must be written, paid for and maintained. A rule for people doesn't cover a machine that fails. A longer time limit doesn't clean up after a stopped build.

</details>

## Question 20

**Domain:** Testing and Deployment
**Topic:** Integration tests
**Day:** 15

A function is invoked by an SQS queue that receives messages from an SNS topic. The team's "integration test" replaces the topic, the queue and the table with mocks, and it passes. After the deployment, no message arrives in the queue, because the queue's access policy doesn't allow the topic.

Which TWO changes turn this into a useful integration test? (Select TWO.)

- A. Publish to a real topic in a deployed test stack
- B. Add another mock that imitates the access policy of the queue
- C. Raise the coverage target of the unit tests to 100%
- D. Start the function with `sam local invoke` and a generated SQS event
- E. Poll for the result in the real table, with a time limit

<details>
<summary>Answer</summary>

**Answer:** A, E

**Explanation:** A test stack uses the real access policy, and polling for the result shows whether the message arrives; with everything mocked, the connection between the services is never used. A mock of the policy repeats what the developers believe about it. Coverage measures code, and the mistake is in the configuration. A generated event starts the function directly and skips the topic and the queue.

</details>

## Question 21

**Domain:** Security
**Topic:** Vulnerable dependencies
**Day:** 11

A company has 80 Lambda functions with many open-source packages. The security team wants to be told when a package in a deployed function has a known vulnerability. The team doesn't want to build a scanner.

Which service should the company use?

- A. AWS CloudTrail
- B. Amazon Inspector
- C. AWS WAF
- D. AWS KMS

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Amazon Inspector scans Lambda functions, container images in ECR and EC2 instances for known vulnerabilities. CloudTrail records API calls. AWS WAF filters web requests and doesn't look into packages. AWS KMS manages encryption keys.

</details>

## Question 22

**Domain:** Security
**Topic:** Cognito Lambda triggers
**Day:** 9

A company uses a Cognito user pool. Only people with an email address from the company's own domain may create an account. The check should happen before the account exists.

What should the developer use?

- A. A pre token generation Lambda trigger
- B. A Lambda authoriser on the application's API
- C. An identity pool with a role for guests
- D. A pre sign-up Lambda trigger

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** The pre sign-up trigger runs before Cognito creates the user, and it can refuse the request. The pre token generation trigger changes claims for users who already exist. An authoriser checks calls to an API and not the creation of accounts. An identity pool gives AWS credentials and doesn't manage sign-up.

</details>

## Question 23

**Domain:** Development with AWS Services
**Topic:** DynamoDB indexes
**Day:** 5

A table has the partition key `customerId` and the sort key `orderId`, and it is in use. A new page must list a customer's orders by `orderDate`, and a new order must appear in the list at once, without any delay.

Which statement is correct?

- A. A new GSI supports this, if the query sets `ConsistentRead`
- B. A new LSI can be added to the existing table at any time
- C. It needs an LSI, which can be created only with a new table
- D. A filter expression on `orderDate` returns the orders in that sequence

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Only an LSI offers strongly consistent reads with another sort key, and it must be created together with the table. So the data has to move to a new table. A GSI is always eventually consistent and refuses consistent reads. A filter removes items after the read and doesn't change their order.

</details>

## Question 24

**Domain:** Security
**Topic:** Asymmetric keys
**Day:** 10

A partner company without any AWS account must encrypt passwords for an application on AWS. The partner may not receive AWS credentials or any secret key. Only the application may decrypt.

What should the developer use?

- A. An asymmetric KMS key, whose public key the partner gets
- B. A symmetric KMS key, whose key material the partner gets
- C. An AWS managed key, whose key policy names the partner
- D. A data key in plaintext, which is sent to the partner by email

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The public part of an asymmetric key can be shared and used outside AWS, while the private part stays in KMS for the application. A symmetric key that KMS generated never leaves the service unencrypted. The policy of an AWS managed key can't be changed, and the partner has no AWS identity. A plaintext data key is a secret key, which the partner may not get.

</details>

## Question 25

**Domain:** Troubleshooting and Optimization
**Topic:** FIFO throughput
**Day:** 6

An application sends orders of many customers to an SQS FIFO queue. The orders of each customer must stay in sequence. A Lambda function has plenty of free concurrency, but it processes only one batch at a time. Each message is sent like this:

```python
sqs.send_message(QueueUrl=URL, MessageBody=body, MessageGroupId="orders",
                 MessageDeduplicationId=order_id)
```

What should the developer change?

- A. Use the same deduplication ID for all orders of one customer
- B. Use the customer's ID as the message group ID
- C. Set the queue's visibility timeout to 12 hours
- D. Use a random value as the message group ID

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Messages in one group are processed one after the other, so a group for each customer keeps the order and allows many customers in parallel. A shared deduplication ID would make SQS drop different orders as duplicates. A longer visibility timeout only delays the next attempt after a failure. Random groups are fast, but a customer's orders could overtake each other.

</details>

## Question 26

**Domain:** Troubleshooting and Optimization
**Topic:** Private DNS for endpoints
**Day:** 12

A function in private subnets reads secrets through a NAT gateway. A developer adds an interface endpoint for AWS Secrets Manager. The code uses the normal service name. Afterwards, the traffic still goes through the NAT gateway, and no request reaches the endpoint.

What should the developer do?

- A. Add a route to the endpoint in the subnets' route table
- B. Replace it with a gateway endpoint for Secrets Manager
- C. Allow port 443 from the internet in the function's security group
- D. Turn on private DNS for the endpoint, and DNS support in the VPC

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** With private DNS, the normal service name leads to the private address of the endpoint, so the code stays unchanged. The VPC needs DNS resolution and DNS hostnames for that. Route table entries belong to gateway endpoints, which exist only for S3 and DynamoDB. An inbound rule on the function's security group doesn't influence where a name leads.

</details>

## Question 27

**Domain:** Troubleshooting and Optimization
**Topic:** Finding a 400 error
**Day:** 4

Clients of a REST API sometimes receive this response. The Lambda function never returns this text, and its log contains nothing for these requests:

```text
HTTP/1.1 400 Bad Request
{"message": "Invalid request body"}
```

Where should the developer look FIRST?

- A. At the method's request validator and its model
- B. At the function's execution role and its policies
- C. At the format of the function's proxy response
- D. At the integration timeout of the API's method

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** API Gateway validates the body before it calls the integration, so a refused request never reaches the function and leaves no log there. A problem with the execution role appears only while the function runs. A wrong response format gives a 502, and a timeout gives a 504. In both cases, the function would have been invoked.

</details>

## Question 28

**Domain:** Security
**Topic:** Permissions of an assumed role
**Day:** 8

A job in account A can read a bucket in its own account. It then assumes a role in account B to write to a table there. With the new credentials, writing works, but reading the bucket in account A is denied:

```python
b = boto3.Session(**credentials_from_account_b)
b.resource("dynamodb").Table("orders").put_item(Item=item)
b.client("s3").get_object(Bucket="account-a-data", Key="prices.json")
```

What is the simplest correction?

- A. Add an external ID to the trust policy of the role in account B
- B. Increase the maximum session duration of the role in account B
- C. Read the bucket with a client that uses the job's own credentials
- D. Attach a permissions boundary for Amazon S3 to the job's role

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** With an assumed role, the caller has only that role's permissions, so each client must use the credentials that fit its task. An external ID protects a role from misuse by third parties and gives no access. The session is still valid, as the write shows. A permissions boundary only limits, and the job's own role already has the access that it needs.

</details>

## Question 29

**Domain:** Development with AWS Services
**Topic:** Protecting a database from Lambda
**Day:** 3

An S3 upload of 5,000 files invokes a function once for each file. The function writes to a small relational database that accepts 40 connections. During uploads, the database refuses connections. The files may be processed later, and the code shouldn't change.

What should the developer do?

- A. Set provisioned concurrency to 40 for the function
- B. Set the function's reserved concurrency below 40
- C. Increase the function's memory to 10,240 MB
- D. Reduce the function's timeout to 3 seconds

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Reserved concurrency caps how many copies run at the same time, and asynchronous events wait and are tried again later. Provisioned concurrency prepares environments, but the function can still scale beyond that number. More memory may shorten each run, but it sets no limit on connections. A shorter timeout stops work that is waiting and doesn't reduce the number of parallel runs.

</details>

## Question 30

**Domain:** Security
**Topic:** Testing an AI application
**Day:** 13

A test calls the real model in Amazon Bedrock to check that `redact()` removes email addresses. The test is slow, costs money and sometimes fails because the model words its answer differently:

```python
def test_redaction():
    answer = ask_model(redact("I'm ana@example.com"))
    assert "ana@example.com" not in answer
```

Which change gives the MOST reliable proof that the address never reaches the model?

- A. Tell the model in the system prompt to repeat its input
- B. Turn on model invocation logging, and read the log after each test
- C. Set the maximum number of tokens in the request to 1
- D. Replace the model with a fake, and check the text that it receives

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** A fake records exactly what the application sends, so the test checks the right thing, is fast and always gives the same result. The model's answer proves nothing, because a model can receive an address without repeating it, and an instruction to repeat isn't reliable. Invocation logs would show the input, but the test would still call the model, and the log stores full prompts. A token limit shortens the answer and not the input.

</details>
