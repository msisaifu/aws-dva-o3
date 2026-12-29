# Day 11: Secrets, sensitive data and logging

**Domain:** Security (26%)

Secrets leak in ordinary ways: a password in a commit, a token in a log line, a key baked into an image. Today is about keeping them out of those places, and about logs that help you without giving anything away.

## Objectives

- [ ] Choose between Secrets Manager and Parameter Store
- [ ] Name the places where secrets leak, and a fix for each
- [ ] Tell CloudTrail and CloudWatch Logs apart
- [ ] Write structured logs with a request ID and no sensitive data
- [ ] Set log retention, and turn errors into a metric
- [ ] Explain input validation, output encoding and dependency scanning

## Core concepts

### Secrets Manager or Parameter Store?

| | Secrets Manager | Parameter Store |
| --- | --- | --- |
| Automatic rotation | **Yes** | No |
| Encryption | Always, with KMS | With the `SecureString` type |
| Largest value | 64 KB | 4 KB (standard), 8 KB (advanced) |
| Cost | For each secret and API call | Standard parameters: no additional charge |
| Copies in other Regions | Built in | You build it yourself |
| Resource policy, for other accounts | Yes | Advanced parameters can be shared through AWS RAM |
| Choose it for | Database passwords, API keys that change | Settings, feature values, secrets that rarely change |

Three details worth knowing:

- Parameter names form a **hierarchy**, such as `/dva/prod/db-url`. `GetParametersByPath` reads a whole branch, and IAM can limit a role to it.
- A `SecureString` comes back encrypted unless you ask with `WithDecryption`. The caller also needs `kms:Decrypt` if you use your own key.
- For many managed secrets, such as an Amazon RDS master password, **managed rotation** works without a Lambda function. For others, a Lambda function does the rotation.

### Where secrets leak

| Place | Why it is a problem | Better |
| --- | --- | --- |
| Source code | Git keeps every version. Deleting the line doesn't delete the secret. | Read it at run time. **Rotate anything that was committed.** |
| `.env` files | They get committed, copied and emailed | Add them to `.gitignore`, and use them only with test values |
| AMIs and container images | Everybody who can launch or pull the image can read it | Fetch the secret when the application starts |
| Lambda environment variables | Encrypted at rest, but visible to anyone who may read the configuration | Store only the secret's **name** there |
| Logs | Many people and tools can read them, often for years | Never log the value. Mask as a second line of defence. |
| CloudFormation templates | Parameters and templates can be read later | A **dynamic reference** such as `{{resolve:secretsmanager:dva/db:SecretString:password}}` |

If a secret has leaked, the order matters:

```flow
**Rotate or revoke** the secret, so that the leaked copy is useless
**Check CloudTrail** for use that you can't explain
**Remove** it from the code, and read it from Secrets Manager
**Prevent** the next one with secret scanning in the pipeline
```

### CloudTrail or CloudWatch Logs?

| | CloudTrail | CloudWatch Logs |
| --- | --- | --- |
| Answers | **Who** called which AWS API, when and from where? | What did my **application** do? |
| Written by | AWS, for each API call | Your code and AWS services |
| Example | Who deleted the table? | Why did order 42 fail? |
| Kept | Event history: 90 days. A trail keeps events in S3 for as long as you like. | Forever, unless you set a retention period |

- **Management events**, such as `CreateFunction`, are recorded by default.
- **Data events**, such as S3 `GetObject` or Lambda `Invoke`, are high in volume. They are **off by default** and cost extra.

### Logs that help

**Structured logs** are JSON, one object for each event. You can search them by field:

```json
{"level": "ERROR", "requestId": "8f1c2f5e", "action": "createOrder", "orderId": "42", "error": "PaymentTimeout"}
```

- Log the **request ID** every time. In Lambda it is `context.aws_request_id` in Python and `context.awsRequestId` in Node.js. It ties all lines of one invocation together.
- To follow a request through several services, create a **correlation ID** at the entrance and pass it on in headers and messages.
- Lambda can write logs as JSON by itself: choose the JSON log format, and set a log level for the application and for the system.
- Log identifiers, not contents: `customerId`, never a name, a card number, a token or a whole request body.

**CloudWatch Logs data protection** finds sensitive data, such as email addresses and credentials, and masks it. Only a principal with `logs:Unmask` sees the original. Treat it as a safety net, not as permission to log everything.

### Retention and metric filters

- Log groups keep data **indefinitely by default**. Set a retention period, or costs and risk grow each month.
- A **metric filter** turns matching log lines into a CloudWatch metric. An alarm can then watch the metric.
- Filters aren't retroactive. They count only events that arrive **after** you create the filter.

```flow
Log line with `"level": "ERROR"`
**Metric filter** `{ $.level = "ERROR" }` adds 1 to a metric
**Alarm** when the sum is above 0 for 5 minutes
**SNS** notifies the team
```

### Input, output and dependencies

| Risk | Defence |
| --- | --- |
| Bad or hostile input | **Validate on the server**: type, length, format, allowed values. API Gateway REST APIs can check a request against a JSON schema before your code runs. |
| Injection into a query | Pass values as parameters, such as `ExpressionAttributeValues`. Never build a query by joining strings. |
| Script in a web page (XSS) | **Encode output** for the place where it appears, such as HTML |
| Common web attacks | AWS WAF in front of API Gateway, CloudFront or a load balancer. It adds to validation and doesn't replace it. |
| Vulnerable libraries | Scan dependencies. **Amazon Inspector** scans Lambda functions, ECR images and EC2 instances. |

Send a short, general error to the client, with the request ID. Keep the details in the log.

## Exam traps and keywords

| If you see | Think |
| --- | --- |
| "Rotate credentials automatically" | Secrets Manager |
| "Store configuration at the lowest cost" | Parameter Store, standard tier |
| "Who changed" or "who deleted" | CloudTrail |
| "Which user downloaded the object" | CloudTrail **data events** |
| "Alarm on a word in the logs" | Metric filter and alarm |
| "Log storage costs keep growing" | A retention period on the log group |
| "Hide personal data in logs" | CloudWatch Logs data protection |

- **Trap: encrypted environment variables are enough for a password.** People who can read the function's configuration can still see it.
- **Trap: deleting a committed secret.** It stays in the history, so rotate it.
- **Trap: a metric filter shows last week's errors.** It starts counting when you create it. Search old logs with Logs Insights.
- **Trap: CloudTrail records everything by default.** Data events are off.

## Hands-on lab

Costs are tiny: a secret is about US$0.40 a month, charged only while it exists.

- [ ] Create a function called `dva-orders` with a made-up key in the code, `API_KEY = "example-123"`. This is the mistake that you will correct.
- [ ] Store the key in Secrets Manager:

```bash
aws secretsmanager create-secret --name dva/payment \
  --secret-string '{"apiKey": "example-456"}'
```

- [ ] Replace the code. The secret's name comes from an environment variable called `SECRET_ID`:

```python
import json
import os
import time

import boto3

secrets = boto3.client("secretsmanager")
cache = {"until": 0.0, "value": ""}


def api_key():
    if time.monotonic() >= cache["until"]:
        reply = secrets.get_secret_value(SecretId=os.environ["SECRET_ID"])
        cache["value"] = json.loads(reply["SecretString"])["apiKey"]
        cache["until"] = time.monotonic() + 300
    return cache["value"]


def log(level, context, **fields):
    print(json.dumps({"level": level, "requestId": context.aws_request_id, **fields}))


def handler(event, context):
    order_id = str(event.get("orderId", ""))
    if not order_id.isdigit() or len(order_id) > 10:
        log("ERROR", context, action="createOrder", error="InvalidOrderId")
        return {"statusCode": 400, "body": json.dumps({"requestId": context.aws_request_id})}
    api_key()
    log("INFO", context, action="createOrder", orderId=order_id)
    return {"statusCode": 200, "body": json.dumps({"orderId": order_id})}
```

- [ ] Allow the role `secretsmanager:GetSecretValue` on this one secret. The lab's text log format works, because the code prints JSON itself.
- [ ] Set retention, and create the metric filter:

```bash
aws logs put-retention-policy --log-group-name /aws/lambda/dva-orders \
  --retention-in-days 7
aws logs put-metric-filter --log-group-name /aws/lambda/dva-orders \
  --filter-name dva-errors --filter-pattern '{ $.level = "ERROR" }' \
  --metric-transformations \
  metricName=OrderErrors,metricNamespace=DVA,metricValue=1,defaultValue=0
```

- [ ] Invoke the function with `{"orderId": "42"}` and with `{"orderId": "abc"}`. Find both request IDs in the log, and the metric `OrderErrors` in the `DVA` namespace a few minutes later.
- [ ] Search the log for `example-456`. You should find nothing.
- [ ] Clean up: delete the function, its role, the log group and the secret. The metric filter goes with the log group.

## Flashcards

- Which service rotates secrets automatically? :: AWS Secrets Manager.
- What is the largest standard parameter in Parameter Store? :: 4 KB. Advanced parameters can have 8 KB.
- What do you do first when a secret was committed to Git? :: Rotate or revoke it.
- Which service answers "who called this API"? :: AWS CloudTrail.
- How long does CloudTrail event history go back? :: 90 days, for management events.
- Are CloudTrail data events recorded by default? :: No. You turn them on, and they cost extra.
- How long does a log group keep data by default? :: Indefinitely.
- What does a metric filter do? :: It turns matching log events into a CloudWatch metric.
- Does a metric filter count old log events? :: No, only events that arrive after you create it.
- Which permission shows masked log data? :: `logs:Unmask`
- Which service scans Lambda functions and ECR images for vulnerable packages? :: Amazon Inspector.
- How do you use a secret in a CloudFormation template? :: With a dynamic reference, such as `{{resolve:secretsmanager:…}}`.

## Sources

- [Rotating secrets](https://docs.aws.amazon.com/secretsmanager/latest/userguide/rotating-secrets.html)
- [Parameter Store tiers](https://docs.aws.amazon.com/systems-manager/latest/userguide/parameter-store-advanced-parameters.html)
- [Dynamic references](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/dynamic-references.html)
- [CloudTrail events](https://docs.aws.amazon.com/awscloudtrail/latest/userguide/cloudtrail-events.html)
- [CloudTrail event history](https://docs.aws.amazon.com/awscloudtrail/latest/userguide/view-cloudtrail-events.html)
- [Log groups and retention](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/Working-with-log-groups-and-streams.html)
- [Metric filters](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/MonitoringLogData.html)
- [Masking sensitive log data](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/mask-sensitive-log-data.html)
- [Lambda log formats](https://docs.aws.amazon.com/lambda/latest/dg/monitoring-cloudwatchlogs-logformat.html)
- [Amazon Inspector for Lambda](https://docs.aws.amazon.com/inspector/latest/user/scanning-lambda.html)

## Question 1

**Domain:** Security
**Topic:** Leaked secrets

A developer finds that a third-party API key was committed to a Git repository two weeks ago. Several people have cloned the repository.

What should the developer do FIRST?

- A. Delete the line and push a new commit
- B. Revoke the key and issue a new one
- C. Make the repository private
- D. Encrypt the file with AWS KMS

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The key must be treated as known to others, so it has to stop working. Deleting the line leaves it in the history and in every clone. Making the repository private or encrypting the file now doesn't take back the copies. After that, the new key belongs in Secrets Manager.

</details>

## Question 2

**Domain:** Security
**Topic:** CloudTrail data events

An auditor asks which IAM role downloaded a certain object from an Amazon S3 bucket last night. CloudTrail event history shows changes to the bucket, but no downloads.

What should the developer do so that this question can be answered in future?

- A. Turn on S3 data events for the bucket in a CloudTrail trail
- B. Set a longer retention period for the event history
- C. Create a CloudWatch Logs metric filter for `GetObject`
- D. Turn on default encryption with a customer managed key

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Object downloads are data events, which aren't recorded by default. The event history holds management events for 90 days, and that period can't be extended. A metric filter needs log events that don't exist yet. Encryption with a customer managed key protects the data but isn't a reliable list of downloads.

</details>

## Question 3

**Domain:** Troubleshooting and Optimization
**Topic:** Metric filters

A Lambda function writes JSON logs. The team must be notified when lines with `"level": "ERROR"` appear, with the LEAST operational effort.

Which solution should the developer choose?

- A. A scheduled Lambda function that reads the logs every minute
- B. A subscription filter that sends all logs to Amazon Kinesis Data Streams
- C. An export of the log group to Amazon S3 with Amazon Athena queries
- D. A metric filter with a CloudWatch alarm that notifies an Amazon SNS topic

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** A metric filter and an alarm are only configuration, and they react within minutes. A scheduled function is code to maintain. A stream needs a consumer and costs more. Exports are for later analysis, not for alerts.

</details>

## Question 4

**Domain:** Security
**Topic:** Choosing a secret store

A company runs an application with about 200 settings, such as URLs and page sizes. It also has one database password that must change every 30 days without code. The company wants the lowest cost.

Which solution fits BEST?

- A. All values in Secrets Manager
- B. All values in Parameter Store as `SecureString` parameters
- C. Settings in Parameter Store standard parameters, and the password in Secrets Manager
- D. Settings in Lambda environment variables, and the password in an encrypted S3 object

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Standard parameters have no additional charge, and Secrets Manager rotates the password. Putting 200 settings in Secrets Manager means a monthly charge for each. Parameter Store doesn't rotate values. An S3 object would need rotation code of your own.

</details>

## Question 5

**Domain:** Security
**Topic:** Sensitive data in logs

Support staff read an application's log group in Amazon CloudWatch Logs. The logs sometimes contain customers' email addresses. Two security engineers must still be able to see the original text.

Which TWO steps meet these requirements? (Select TWO.)

- A. Create a data protection policy that masks email addresses
- B. Encrypt the log group with a customer managed KMS key
- C. Set the log group's retention period to 1 day
- D. Give only the two engineers `logs:Unmask`
- E. Create a metric filter that matches email addresses

<details>
<summary>Answer</summary>

**Answer:** A, D

**Explanation:** The policy masks the addresses for everybody, and only principals with the unmask permission see the original. Encryption protects stored data, but readers of the log group still see plain text. A short retention period hides nothing on that day. A metric filter counts lines and doesn't change them.

</details>
