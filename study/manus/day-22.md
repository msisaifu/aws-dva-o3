# Day 22: Observability and distributed tracing

**Domain:** Troubleshooting and Optimization (22%)

Monitoring tells you **that** something is wrong. Observability helps you find out **why**, even for a problem that nobody expected. It rests on three signals: metrics, logs and traces. Today you learn which one answers which question.

## Objectives

- [ ] Choose between a metric, a log and a trace for a question
- [ ] Write structured logs with a correlation ID
- [ ] Create a custom metric in three ways, and set an alarm that doesn't cry wolf
- [ ] Find failed requests with CloudWatch Logs Insights
- [ ] Explain segments, subsegments, annotations, metadata and sampling in AWS X-Ray
- [ ] Name the most useful metrics for API Gateway, Lambda, Amazon ECS and databases

## Core concepts

### Three signals

| Signal | Answers | AWS service |
| --- | --- | --- |
| **Metric** | How many? How fast? Since when? | CloudWatch metrics and alarms |
| **Log** | What exactly happened in this request? | CloudWatch Logs, Logs Insights |
| **Trace** | Where in the chain was the time lost, or the error made? | AWS X-Ray |

In an incident, you normally use them in this order:

```flow
An **alarm** on a metric tells you that something is wrong
A **dashboard** shows which component, and since when
A **trace** shows the slow or failing call in one request
The **logs** with that request's ID show the cause
```

### Metrics

A metric has a **namespace** (`AWS/Lambda`), a **name** (`Duration`) and up to 30 **dimensions** (`FunctionName=orders`). Each different combination of dimensions is a separate metric, and is charged as one. Never use a user ID or an order ID as a dimension.

| Fact | Value |
| --- | --- |
| Standard resolution | 1 minute |
| High resolution (custom metrics) | Down to 1 second. Data finer than 1 minute is kept for 3 hours |
| Longest retention | 15 months, with 1-hour resolution |

**Use percentiles for latency.** An average of 200 ms can hide that one user in a hundred waits 5 seconds. The statistic `p99` shows it.

There are three ways to create your own metric:

| Way | Choose it when |
| --- | --- |
| `PutMetricData` | Any code can call an API. The call takes time in each request |
| **Embedded metric format (EMF)** | Lambda and other short-lived code. You write a JSON log line, and CloudWatch makes the metric from it. No API call |
| **Metric filter** on a log group | You can't change the code. It counts only events that arrive **after** you create it |

For most new workloads, AWS now recommends OpenTelemetry metrics. EMF is still a good fit for Lambda, and exam questions may mention either.

### Alarms

An alarm has three states: `OK`, `ALARM` and `INSUFFICIENT_DATA`. It acts when the state **changes**, for example by sending a message to an SNS topic.

- **M out of N** data points: "3 of 5 minutes over the limit" ignores a single peak.
- **Missing data:** the default is `missing`, which can lead to `INSUFFICIENT_DATA`. For an error count that exists only when there are errors, choose `notBreaching`. For a heartbeat that must always arrive, choose `breaching`.
- A **composite alarm** combines others, such as "errors high **and** traffic normal". That means fewer false calls at night.
- An **anomaly detection** alarm learns the normal range, which helps when traffic follows the time of day.

### Structured logs and correlation IDs

A structured log line is JSON, so tools can filter by field:

```json
{"level": "INFO", "message": "order handled", "correlationId": "test-42", "status": 400, "durationMs": 3.1}
```

A **correlation ID** is one value that travels with a request through every component. Take it from the incoming header, or create it. Then write it in every log line, and pass it on: as a header, an SQS message attribute, or a field in the event's detail.

- In Lambda, set the log format to **JSON**. Then you can also set the log level without changing the code. The default format is plain text.
- **Powertools for AWS Lambda** gives you a logger, metrics (EMF) and tracing with little code.
- Log groups keep data **for ever** by default. Set a retention period.
- Never log passwords, tokens or personal data (Day 11).

### CloudWatch Logs Insights

Logs Insights searches log groups with a small query language. You pay for the data that it scans, so choose a short time range.

| Command | Does |
| --- | --- |
| `fields` | Chooses fields |
| `filter` | Keeps matching events |
| `parse` | Takes a value out of plain text |
| `stats ... by` | Counts or calculates, in groups |
| `sort`, `limit` | Orders and shortens the result |

Failed requests, grouped by status and minute:

```text
filter status >= 400
| stats count(*) as failures by status, bin(1m)
| sort failures desc
```

### AWS X-Ray

X-Ray follows one request through several services. All parts share a **trace ID**, which travels in the header `X-Amzn-Trace-Id`.

| Word | Meaning |
| --- | --- |
| **Trace** | Everything that belongs to one request |
| **Segment** | The work of one service, such as the function |
| **Subsegment** | A part of that work, such as one DynamoDB call |
| **Annotation** | A key and simple value that is **indexed**. You can search for it |
| **Metadata** | Any data, **not indexed**. You can only read it |
| **Sampling** | Records only some requests. By default the first one each second, and 5% of the rest |
| **Trace map** | A drawing of the services, with errors and latency |

- **Turn it on:** `Tracing: Active` for a Lambda function, and tracing on the stage of a **REST API**. HTTP APIs don't support X-Ray.
- **Permission:** the role needs `xray:PutTraceSegments` and `xray:PutTelemetryRecords`.
- **Your own calls** appear only when you instrument the AWS SDK in your code.
- **On ECS**, a collector runs beside your container as a **sidecar**. The older X-Ray daemon listens on UDP port 2000.
- Traces are kept for 30 days.

> The X-Ray SDKs and daemon have been in maintenance mode since February 2026. AWS recommends **OpenTelemetry**, for example with the AWS Distro for OpenTelemetry (ADOT). The X-Ray service itself stays. In OpenTelemetry, a segment is called a span, and attributes become **metadata** unless you list them as annotations.

### What to watch for each service

| Service | Metrics | They tell you |
| --- | --- | --- |
| API Gateway | `Latency` and `IntegrationLatency` | The difference is the time that API Gateway itself needs |
| API Gateway | `4XXError`, `5XXError` | A problem with the client, or with the server |
| Lambda | `Errors`, `Throttles`, `Duration`, `ConcurrentExecutions` | Failures, missing concurrency, slowness, load |
| Lambda with streams | `IteratorAge` | How far the function is behind |
| SQS | `ApproximateAgeOfOldestMessage` | Whether the consumers keep up |
| ECS | `CPUUtilization`, `MemoryUtilization` | Whether to scale. **Container Insights** shows more detail |
| DynamoDB | Throttled requests, consumed capacity | Too little capacity, or a hot key |
| Amazon RDS | `DatabaseConnections`, CPU | Too many connections, slow queries |

In Lambda, a throttled request counts neither as an invocation nor as an error. Look at `Throttles`.

## Exam traps and keywords

| If you see | Think |
| --- | --- |
| "Filter traces by customer type" | Annotation |
| "Store the full response in the trace, no search needed" | Metadata |
| "Find the slowest service in a request" | X-Ray |
| "Count a word in existing application logs, without code changes" | Metric filter |
| "Custom metric from Lambda without added latency" | Embedded metric format |
| "Trace every payment, but few health checks" | Sampling rules |
| "Follow one request through all logs" | Correlation ID |
| "Too many alarms for one problem" | Composite alarm |

- **Trap: `Errors` is zero, so the function is healthy.** If your code catches the exception and returns 500, Lambda counts a **success**. Watch `5XXError` in API Gateway or your own metric too.
- **Trap: a metric filter counts yesterday's logs.** It starts when you create it. For the past, use Logs Insights.
- **Trap: X-Ray records every request.** It samples. For complete records, use logs.
- **Trap: CloudTrail for application errors.** CloudTrail records AWS API calls: who did what. Your code's messages are in CloudWatch Logs.
- **Trap: an average for a latency target.** Use a percentile.

## Hands-on lab

You deploy a small API that logs, counts and traces its own requests, then you look for the failed ones.

> **Cost:** close to nothing for a few requests. A dashboard and a custom metric are billed per month beyond the free allowance, so delete the stack at the end.

- [ ] In a new folder, save this as `src/app.py`:

```python
import json
import logging
import time

logger = logging.getLogger()


def handler(event, context):
    headers = {k.lower(): v for k, v in (event.get("headers") or {}).items()}
    correlation_id = headers.get("x-correlation-id") or event["requestContext"]["requestId"]
    started = time.perf_counter()
    status = 500
    try:
        order = json.loads(event.get("body") or "{}")
        status = 201 if order.get("quantity", 0) > 0 else 400
    except Exception:
        logger.exception("order crashed", extra={"correlationId": correlation_id})
    logger.info("order handled", extra={
        "correlationId": correlation_id,
        "status": status,
        "durationMs": round((time.perf_counter() - started) * 1000, 1),
    })
    print(json.dumps({
        "_aws": {
            "Timestamp": int(time.time() * 1000),
            "CloudWatchMetrics": [{
                "Namespace": "DvaLab",
                "Dimensions": [["Service"]],
                "Metrics": [{"Name": "FailedOrders", "Unit": "Count"}],
            }],
        },
        "Service": "orders",
        "FailedOrders": int(status != 201),
        "correlationId": correlation_id,
    }))
    return {
        "statusCode": status,
        "headers": {"x-correlation-id": correlation_id},
        "body": json.dumps({"correlationId": correlation_id}),
    }
```

- [ ] Save this as `template.yaml`. The resource policy lets in only your own address:

```yaml
AWSTemplateFormatVersion: "2010-09-09"
Transform: AWS::Serverless-2016-10-31
Parameters:
  MyIp:
    Type: String
    Description: Your internet address with /32, for example 203.0.113.10/32
Resources:
  Api:
    Type: AWS::Serverless::Api
    Properties:
      StageName: dev
      TracingEnabled: true
      Auth:
        ResourcePolicy:
          IpRangeWhitelist: [!Ref MyIp]
  Orders:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri: src/
      Handler: app.handler
      Runtime: python3.13
      Tracing: Active
      LoggingConfig:
        LogGroup: !Ref Logs
        LogFormat: JSON
        ApplicationLogLevel: INFO
      Events:
        Create:
          Type: Api
          Properties:
            RestApiId: !Ref Api
            Path: /orders
            Method: post
  Logs:
    Type: AWS::Logs::LogGroup
    Properties:
      LogGroupName: /dva/observe
      RetentionInDays: 1
  FailedOrdersAlarm:
    Type: AWS::CloudWatch::Alarm
    Properties:
      Namespace: DvaLab
      MetricName: FailedOrders
      Dimensions: [{Name: Service, Value: orders}]
      Statistic: Sum
      Period: 60
      EvaluationPeriods: 1
      Threshold: 3
      ComparisonOperator: GreaterThanOrEqualToThreshold
      TreatMissingData: notBreaching
  Dashboard:
    Type: AWS::CloudWatch::Dashboard
    Properties:
      DashboardName: dva-observe
      DashboardBody: !Sub |
        {"widgets": [
          {"type": "metric", "width": 12, "properties": {
            "title": "Latency p50 and p99", "region": "${AWS::Region}", "period": 60,
            "metrics": [
              ["AWS/Lambda", "Duration", "FunctionName", "${Orders}", {"stat": "p50"}],
              ["AWS/Lambda", "Duration", "FunctionName", "${Orders}", {"stat": "p99"}]]}},
          {"type": "metric", "width": 12, "properties": {
            "title": "Invocations, errors, throttles", "region": "${AWS::Region}", "period": 60, "stat": "Sum",
            "metrics": [
              ["AWS/Lambda", "Invocations", "FunctionName", "${Orders}"],
              ["AWS/Lambda", "Errors", "FunctionName", "${Orders}"],
              ["AWS/Lambda", "Throttles", "FunctionName", "${Orders}"],
              ["DvaLab", "FailedOrders", "Service", "orders"]]}}]}
Outputs:
  Url:
    Value: !Sub "https://${Api}.execute-api.${AWS::Region}.amazonaws.com/dev/orders"
```

- [ ] Find your address, then deploy:

```bash
MY_IP=$(curl -s https://checkip.amazonaws.com)
sam build
sam deploy --stack-name dva-observe --resolve-s3 --capabilities CAPABILITY_IAM \
  --parameter-overrides MyIp=${MY_IP}/32
```

- [ ] Send good, wrong and broken requests. Replace the address with the stack's output `Url`:

```bash
URL=https://YOUR-API-ID.execute-api.YOUR-REGION.amazonaws.com/dev/orders
for i in 1 2 3 4 5; do curl -s -X POST "$URL" -d '{"quantity": 2}'; echo; done
for i in 1 2 3; do curl -s -X POST "$URL" -d '{"quantity": 0}'; echo; done
curl -i -X POST "$URL" -H "x-correlation-id: test-42" -d '{"quantity": "two"}'
```

- [ ] In **Logs Insights**, choose the log group `/dva/observe` and the last 15 minutes. Run the failed-request query from above.
- [ ] Follow the one request that crashed. You should see the error with its stack trace, the summary line and the metric line:

```text
filter correlationId = "test-42"
| sort @timestamp asc
```

- [ ] Open the dashboard `dva-observe`. `FailedOrders` is 4. Why is Lambda's `Errors` still **0**? (The code caught the exception.)
- [ ] Look at the alarm. It goes to `ALARM` if at least three failures fell in the same minute, then back to `OK`. What would happen without `TreatMissingData: notBreaching`?
- [ ] In CloudWatch, open **Traces**. Find a request, and read how long API Gateway, the function's start and your handler took. Some of your requests are missing. Why? (Sampling.)
- [ ] Write three sentences: which signal showed **that** something failed, which showed **where**, and which showed **why**?
- [ ] Clean up:

```bash
sam delete --stack-name dva-observe
```

## Flashcards

- Which signal shows where time is lost between services? :: A trace, in AWS X-Ray.
- What is the difference between an annotation and metadata? :: Annotations are indexed and can be searched. Metadata can't.
- What is X-Ray's default sampling? :: The first request each second, and 5% of any others.
- What is a subsegment? :: A part of a service's work, such as one call to DynamoDB.
- Which API Gateway type supports X-Ray? :: REST APIs. HTTP APIs don't.
- What is the embedded metric format? :: A JSON log line from which CloudWatch creates a metric.
- Does a metric filter count older log events? :: No. Only events that arrive after it was created.
- What does `IntegrationLatency` measure? :: The time that the backend needs, seen from API Gateway.
- Does a throttled Lambda request count as an error? :: No. It counts in `Throttles` only.
- How do you treat missing data for an error count? :: As `notBreaching`.
- What does a correlation ID do? :: It connects the log lines of one request in all components.
- How long does a new log group keep its events? :: For ever, until you set a retention period.

## Sources

- [CloudWatch concepts](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/cloudwatch_concepts.html)
- [CloudWatch alarms and missing data](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/alarms-and-missing-data.html)
- [Embedded metric format](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/CloudWatch_Embedded_Metric_Format.html)
- [Metric filters](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/MonitoringLogData.html)
- [Logs Insights query syntax](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/CWL_QuerySyntax.html)
- [X-Ray concepts](https://docs.aws.amazon.com/xray/latest/devguide/xray-concepts.html)
- [X-Ray SDK and daemon support timeline](https://docs.aws.amazon.com/xray/latest/devguide/xray-sdk-daemon-timeline.html)
- [Moving from X-Ray to OpenTelemetry](https://docs.aws.amazon.com/xray/latest/devguide/xray-sdk-migration.html)
- [Lambda metrics](https://docs.aws.amazon.com/lambda/latest/dg/monitoring-metrics-types.html)
- [Lambda log formats](https://docs.aws.amazon.com/lambda/latest/dg/monitoring-cloudwatchlogs-logformat.html)
- [API Gateway metrics](https://docs.aws.amazon.com/apigateway/latest/developerguide/api-gateway-metrics-and-dimensions.html)

## Question 1

**Domain:** Troubleshooting and Optimization
**Topic:** X-Ray annotations

A developer traces an application with AWS X-Ray. The support team wants to find all traces of premium customers with a filter expression.

What should the developer do?

- A. Add the customer type as metadata to each segment
- B. Raise the sampling rate to 100%
- C. Add the customer type as an annotation
- D. Write the customer type to CloudWatch Logs

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Annotations are indexed, so filter expressions can use them. Metadata is stored but not indexed. More sampling records more traces, but doesn't make them searchable by customer type. A log entry can't be used in a trace filter.

</details>

## Question 2

**Domain:** Troubleshooting and Optimization
**Topic:** Hidden errors

A Lambda function behind a REST API catches all exceptions and returns a response with status code 500. Customers report failures, but the function's `Errors` metric stays at zero.

Which metric shows the failures?

- A. `Throttles` of the function
- B. `5XXError` of the API
- C. `IteratorAge` of the function
- D. `IntegrationLatency` of the API

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** For Lambda, an invocation that returns a response is successful, whatever the status code in it says. API Gateway sees the 500 and counts it in `5XXError`. Throttles are rejected requests. `IteratorAge` belongs to streams. Latency measures time, not failures.

</details>

## Question 3

**Domain:** Troubleshooting and Optimization
**Topic:** Custom metrics

A Lambda function must report the value of each order as a custom CloudWatch metric. The calls to `PutMetricData` make each invocation noticeably slower.

Which change solves this with the LEAST effort?

- A. Write the metric to the log in the embedded metric format
- B. Send the values to an SQS queue, and add a second function that calls `PutMetricData`
- C. Raise the function's memory
- D. Store the values in DynamoDB and calculate the metric each night

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** With the embedded metric format, the function only writes a log line, and CloudWatch creates the metric from it asynchronously. A queue with a second function works, but there is more to build and run. More memory doesn't remove the API call. A nightly job is too late for monitoring.

</details>

## Question 4

**Domain:** Troubleshooting and Optimization
**Topic:** Alarms

An alarm watches an application's error count. The metric has data only when an error occurs. The alarm is often in the state `INSUFFICIENT_DATA`, although the application works.

What should the developer change?

- A. Set the period to one second
- B. Treat missing data as `breaching`
- C. Replace the alarm with a dashboard
- D. Treat missing data as `notBreaching`

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** No data means no errors here, so missing data should count as good. With `breaching`, the alarm would go off whenever everything is fine. A shorter period leaves even more gaps. A dashboard doesn't notify anyone.

</details>

## Question 5

**Domain:** Troubleshooting and Optimization
**Topic:** Log analysis

A developer wants to follow a single order through an API, a Lambda function and a second function that reads from an SQS queue. All of them write to CloudWatch Logs.

Which TWO steps make this possible? (Select TWO.)

- A. Turn on detailed metrics for the API
- B. Pass a correlation ID along with the request and the queue message
- C. Encrypt the log groups with one KMS key
- D. Set the retention of all log groups to the same value
- E. Write logs as JSON with the ID as a field, and query them with Logs Insights

<details>
<summary>Answer</summary>

**Answer:** B, E

**Explanation:** The ID connects the entries of all components, and a JSON field makes it easy to filter for across several log groups. Detailed metrics are numbers for each method, not for one order. Encryption and retention don't connect log entries.

</details>
