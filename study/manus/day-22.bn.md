# দিন 22: Observability ও distributed tracing

**Domain:** Troubleshooting and Optimization (22%)

Monitoring বলে **যে** কিছু একটা ভুল হচ্ছে। Observability বুঝতে সাহায্য করে **কেন**, এমনকি যে সমস্যার কথা কেউ ভাবেনি তার ক্ষেত্রেও। এটি তিনটি সংকেতের ওপর দাঁড়িয়ে: metric, log ও trace। আজ শিখবেন কোনটি কোন প্রশ্নের উত্তর দেয়।

## Objectives

- [ ] একটি প্রশ্নের জন্য metric, log ও trace-এর মধ্যে বেছে নেওয়া
- [ ] Correlation ID-সহ structured log লেখা
- [ ] তিনভাবে custom metric তৈরি করা, আর অকারণে বাজে না এমন alarm বসানো
- [ ] CloudWatch Logs Insights দিয়ে ব্যর্থ request খুঁজে পাওয়া
- [ ] AWS X-Ray-এর segment, subsegment, annotation, metadata ও sampling ব্যাখ্যা করা
- [ ] API Gateway, Lambda, Amazon ECS ও database-এর সবচেয়ে কাজের metric-গুলোর নাম বলা

## Core concepts

### তিনটি সংকেত

| সংকেত | যে প্রশ্নের উত্তর দেয় | AWS service |
| --- | --- | --- |
| **Metric** | কতটি? কত দ্রুত? কখন থেকে? | CloudWatch metrics ও alarms |
| **Log** | এই request-এ ঠিক কী ঘটেছে? | CloudWatch Logs, Logs Insights |
| **Trace** | শৃঙ্খলের কোথায় সময় গেছে, বা error হয়েছে? | AWS X-Ray |

কোনো incident-এ সাধারণত এই ক্রমে ব্যবহার করবেন:

```flow
Metric-এর ওপর একটি **alarm** জানায় যে কিছু ভুল হচ্ছে
একটি **dashboard** দেখায় কোন component, আর কখন থেকে
একটি **trace** দেখায় একটি request-এর ধীর বা ব্যর্থ call
ওই request-এর ID-সহ **log** কারণটি দেখায়
```

### Metric

একটি metric-এর থাকে **namespace** (`AWS/Lambda`), **নাম** (`Duration`) এবং সর্বোচ্চ 30টি **dimension** (`FunctionName=orders`)। Dimension-এর প্রতিটি আলাদা সমন্বয় একটি আলাদা metric, আর খরচও সেভাবেই। User ID বা order ID কখনো dimension হিসেবে ব্যবহার করবেন না।

| তথ্য | মান |
| --- | --- |
| Standard resolution | 1 মিনিট |
| High resolution (custom metric) | 1 সেকেন্ড পর্যন্ত। 1 মিনিটের চেয়ে সূক্ষ্ম ডেটা 3 ঘণ্টা থাকে |
| সবচেয়ে দীর্ঘ retention | 15 মাস, 1 ঘণ্টার resolution-এ |

**Latency-র জন্য percentile ব্যবহার করুন।** গড় 200 ms হলেও একশো জনে একজন 5 সেকেন্ড অপেক্ষা করতে পারে, গড় তা লুকিয়ে ফেলে। `p99` statistic সেটি দেখায়।

নিজের metric তৈরি করার তিনটি উপায়:

| উপায় | যখন বেছে নেবেন |
| --- | --- |
| `PutMetricData` | যেকোনো code একটি API call করতে পারে। প্রতি request-এ call-টির সময় লাগে |
| **Embedded metric format (EMF)** | Lambda ও অন্যান্য স্বল্পস্থায়ী code। আপনি একটি JSON log line লেখেন, আর CloudWatch তা থেকে metric বানায়। কোনো API call নেই |
| Log group-এ **metric filter** | Code বদলানো যাবে না। এটি তৈরি করার **পরে** আসা event-ই শুধু গোনে |

বেশির ভাগ নতুন workload-এর জন্য AWS এখন OpenTelemetry metric-এর পরামর্শ দেয়। Lambda-র জন্য EMF এখনো ভালো, আর exam-এ দুটির যেকোনোটি আসতে পারে।

### Alarm

একটি alarm-এর তিনটি অবস্থা: `OK`, `ALARM` ও `INSUFFICIENT_DATA`। অবস্থা **বদলালে** এটি কাজ করে, যেমন একটি SNS topic-এ message পাঠায়।

- **N-এর মধ্যে M** data point: "5 মিনিটের 3 মিনিট সীমার ওপরে" হলে একটিমাত্র চূড়া উপেক্ষা করা হয়।
- **Missing data:** default হলো `missing`, যাতে `INSUFFICIENT_DATA` হতে পারে। যে error count শুধু error হলেই থাকে, তার জন্য `notBreaching` নিন। যে heartbeat সব সময় আসার কথা, তার জন্য `breaching` নিন।
- **Composite alarm** অন্য alarm-গুলো একসঙ্গে করে, যেমন "error বেশি **এবং** traffic স্বাভাবিক"। ফলে রাতে অকারণ call কমে।
- **Anomaly detection** alarm স্বাভাবিক সীমা শিখে নেয়, যা দিনের সময়ের সঙ্গে traffic ওঠানামা করলে কাজে লাগে।

### Structured log ও correlation ID

Structured log line হলো JSON, তাই tool field ধরে filter করতে পারে:

```json
{"level": "INFO", "message": "order handled", "correlationId": "test-42", "status": 400, "durationMs": 3.1}
```

**Correlation ID** হলো একটি মান, যা একটি request-এর সঙ্গে প্রতিটি component-এ যায়। আসা header থেকে নিন, বা তৈরি করুন। তারপর প্রতিটি log line-এ লিখুন, আর সামনে পাঠান: header, SQS message attribute বা event-এর detail-এর field হিসেবে।

- Lambda-তে log format **JSON** করুন। তাহলে code না বদলে log level-ও ঠিক করতে পারবেন। Default format হলো plain text।
- **Powertools for AWS Lambda** অল্প code-এ logger, metric (EMF) ও tracing দেয়।
- Log group default-এ ডেটা **চিরকাল** রাখে। Retention period ঠিক করুন।
- Password, token বা ব্যক্তিগত ডেটা কখনো log করবেন না (দিন 11)।

### CloudWatch Logs Insights

Logs Insights ছোট একটি query language দিয়ে log group-এ খোঁজে। যত ডেটা scan করে তার জন্য খরচ হয়, তাই ছোট সময়সীমা বেছে নিন।

| Command | যা করে |
| --- | --- |
| `fields` | Field বেছে নেয় |
| `filter` | মিলে যাওয়া event রাখে |
| `parse` | Plain text থেকে একটি মান বের করে |
| `stats ... by` | দলে ভাগ করে গোনে বা হিসাব করে |
| `sort`, `limit` | ফল সাজায় ও ছোট করে |

ব্যর্থ request, status ও মিনিট অনুযায়ী ভাগ করা:

```text
filter status >= 400
| stats count(*) as failures by status, bin(1m)
| sort failures desc
```

### AWS X-Ray

X-Ray একটি request-কে কয়েকটি service জুড়ে অনুসরণ করে। সব অংশের **trace ID** এক, যা `X-Amzn-Trace-Id` header-এ যায়।

| শব্দ | অর্থ |
| --- | --- |
| **Trace** | একটি request-এর সবকিছু |
| **Segment** | একটি service-এর কাজ, যেমন function |
| **Subsegment** | সেই কাজের একটি অংশ, যেমন একটি DynamoDB call |
| **Annotation** | একটি key ও সরল মান, যা **indexed**। এটি দিয়ে খোঁজা যায় |
| **Metadata** | যেকোনো ডেটা, **indexed নয়**। শুধু পড়া যায় |
| **Sampling** | শুধু কিছু request রেকর্ড করে। Default-এ প্রতি সেকেন্ডের প্রথমটি, আর বাকিগুলোর 5% |
| **Trace map** | Service-গুলোর একটি ছবি, error ও latency-সহ |

- **চালু করুন:** Lambda function-এর জন্য `Tracing: Active`, আর **REST API**-র stage-এ tracing। HTTP API X-Ray সমর্থন করে না।
- **Permission:** role-এর `xray:PutTraceSegments` ও `xray:PutTelemetryRecords` লাগে।
- **আপনার নিজের call** শুধু তখনই দেখা যায়, যখন code-এ AWS SDK-কে instrument করেন।
- **ECS-এ** আপনার container-এর পাশে একটি collector **sidecar** হিসেবে চলে। পুরোনো X-Ray daemon UDP port 2000-এ শোনে।
- Trace 30 দিন থাকে।

> X-Ray SDK ও daemon ফেব্রুয়ারি 2026 থেকে maintenance mode-এ আছে। AWS **OpenTelemetry**-র পরামর্শ দেয়, যেমন AWS Distro for OpenTelemetry (ADOT) দিয়ে। X-Ray service নিজে থাকছে। OpenTelemetry-তে segment-কে span বলে, আর attribute-গুলো **metadata** হয়, যদি না আপনি সেগুলো annotation হিসেবে তালিকায় দেন।

### প্রতিটি service-এ কী দেখবেন

| Service | Metric | যা জানায় |
| --- | --- | --- |
| API Gateway | `Latency` ও `IntegrationLatency` | পার্থক্যটি হলো API Gateway-র নিজের লাগা সময় |
| API Gateway | `4XXError`, `5XXError` | Client-এর সমস্যা, বা server-এর সমস্যা |
| Lambda | `Errors`, `Throttles`, `Duration`, `ConcurrentExecutions` | ব্যর্থতা, concurrency-র অভাব, ধীরতা, চাপ |
| Stream-সহ Lambda | `IteratorAge` | Function কতটা পিছিয়ে আছে |
| SQS | `ApproximateAgeOfOldestMessage` | Consumer-রা তাল মেলাতে পারছে কি না |
| ECS | `CPUUtilization`, `MemoryUtilization` | Scale করা দরকার কি না। **Container Insights** আরও বিস্তারিত দেখায় |
| DynamoDB | Throttled request, consumed capacity | Capacity কম, বা একটি hot key |
| Amazon RDS | `DatabaseConnections`, CPU | অতিরিক্ত connection, ধীর query |

Lambda-তে throttled request invocation হিসেবেও গোনা হয় না, error হিসেবেও না। `Throttles` দেখুন।

## Exam traps and keywords

| প্রশ্নে যা দেখবেন | যা ভাববেন |
| --- | --- |
| "Filter traces by customer type" | Annotation |
| "Store the full response in the trace, no search needed" | Metadata |
| "Find the slowest service in a request" | X-Ray |
| "Count a word in existing application logs, without code changes" | Metric filter |
| "Custom metric from Lambda without added latency" | Embedded metric format |
| "Trace every payment, but few health checks" | Sampling rule |
| "Follow one request through all logs" | Correlation ID |
| "Too many alarms for one problem" | Composite alarm |

- **ফাঁদ: `Errors` শূন্য, তাই function সুস্থ।** আপনার code exception ধরে 500 ফেরত দিলে Lambda সেটিকে **সফল** গোনে। API Gateway-র `5XXError` বা নিজের metric-ও দেখুন।
- **ফাঁদ: metric filter গতকালের log গোনে।** এটি তৈরি করার সময় থেকে শুরু হয়। অতীতের জন্য Logs Insights ব্যবহার করুন।
- **ফাঁদ: X-Ray প্রতিটি request রেকর্ড করে।** এটি sample করে। সম্পূর্ণ রেকর্ডের জন্য log ব্যবহার করুন।
- **ফাঁদ: application-এর error-এর জন্য CloudTrail।** CloudTrail AWS API call রেকর্ড করে: কে কী করেছে। আপনার code-এর message থাকে CloudWatch Logs-এ।
- **ফাঁদ: latency-র লক্ষ্যের জন্য গড়।** Percentile ব্যবহার করুন।

## Hands-on lab

আপনি ছোট একটি API deploy করবেন, যা নিজের request log করে, গোনে ও trace করে। তারপর ব্যর্থগুলো খুঁজবেন।

> **খরচ:** কয়েকটি request-এর জন্য প্রায় শূন্য। Free সীমার বাইরে dashboard ও custom metric-এর মাসিক খরচ আছে, তাই শেষে stack মুছে ফেলুন।

- [ ] নতুন একটি folder-এ এটি `src/app.py` নামে save করুন:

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

- [ ] এটি `template.yaml` নামে save করুন। Resource policy শুধু আপনার নিজের address-কে ঢুকতে দেয়:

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

- [ ] আপনার address বের করুন, তারপর deploy করুন:

```bash
MY_IP=$(curl -s https://checkip.amazonaws.com)
sam build
sam deploy --stack-name dva-observe --resolve-s3 --capabilities CAPABILITY_IAM \
  --parameter-overrides MyIp=${MY_IP}/32
```

- [ ] ভালো, ভুল ও নষ্ট request পাঠান। Address-টির জায়গায় stack-এর output `Url` বসান:

```bash
URL=https://YOUR-API-ID.execute-api.YOUR-REGION.amazonaws.com/dev/orders
for i in 1 2 3 4 5; do curl -s -X POST "$URL" -d '{"quantity": 2}'; echo; done
for i in 1 2 3; do curl -s -X POST "$URL" -d '{"quantity": 0}'; echo; done
curl -i -X POST "$URL" -H "x-correlation-id: test-42" -d '{"quantity": "two"}'
```

- [ ] **Logs Insights**-এ log group `/dva/observe` ও শেষ 15 মিনিট বেছে নিন। ওপরের ব্যর্থ request-এর query-টি চালান।
- [ ] যে একটি request crash করেছে, সেটি অনুসরণ করুন। Stack trace-সহ error, সারাংশের line ও metric-এর line দেখা যাবে:

```text
filter correlationId = "test-42"
| sort @timestamp asc
```

- [ ] Dashboard `dva-observe` খুলুন। `FailedOrders` হলো 4। Lambda-র `Errors` তবু **0** কেন? (Code exception-টি ধরে ফেলেছে।)
- [ ] Alarm-টি দেখুন। একই মিনিটে অন্তত তিনটি ব্যর্থতা হলে এটি `ALARM`-এ যায়, তারপর আবার `OK`-তে ফেরে। `TreatMissingData: notBreaching` না থাকলে কী হতো?
- [ ] CloudWatch-এ **Traces** খুলুন। একটি request খুঁজে পড়ুন API Gateway, function চালু হওয়া ও আপনার handler-এ কত সময় লেগেছে। আপনার কিছু request নেই। কেন? (Sampling।)
- [ ] তিনটি বাক্য লিখুন: কোন সংকেত দেখিয়েছে **যে** কিছু ব্যর্থ হয়েছে, কোনটি দেখিয়েছে **কোথায়**, আর কোনটি **কেন**?
- [ ] পরিষ্কার করুন:

```bash
sam delete --stack-name dva-observe
```

## Flashcards

- Service-গুলোর মাঝে কোথায় সময় যায়, কোন সংকেত দেখায়? :: AWS X-Ray-এর trace।
- Annotation ও metadata-র পার্থক্য কী? :: Annotation indexed, তা দিয়ে খোঁজা যায়। Metadata দিয়ে যায় না।
- X-Ray-এর default sampling কী? :: প্রতি সেকেন্ডের প্রথম request, আর বাকিগুলোর 5%।
- Subsegment কী? :: একটি service-এর কাজের একটি অংশ, যেমন DynamoDB-তে একটি call।
- কোন ধরনের API Gateway X-Ray সমর্থন করে? :: REST API। HTTP API করে না।
- Embedded metric format কী? :: একটি JSON log line, যা থেকে CloudWatch metric তৈরি করে।
- Metric filter কি পুরোনো log event গোনে? :: না। শুধু এটি তৈরি হওয়ার পরে আসা event।
- `IntegrationLatency` কী মাপে? :: API Gateway-র দিক থেকে দেখা, backend-এর লাগা সময়।
- Throttled Lambda request কি error হিসেবে গোনা হয়? :: না। শুধু `Throttles`-এ গোনা হয়।
- Error count-এর missing data কীভাবে ধরবেন? :: `notBreaching` হিসেবে।
- Correlation ID কী করে? :: সব component-এ একটি request-এর log line-গুলো যুক্ত করে।
- নতুন log group event কত দিন রাখে? :: চিরকাল, যতক্ষণ না আপনি retention period ঠিক করেন।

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

একজন developer AWS X-Ray দিয়ে একটি application trace করেন। Support team একটি filter expression দিয়ে premium customer-দের সব trace খুঁজে পেতে চায়।

Developer-এর কী করা উচিত?

- A. প্রতিটি segment-এ customer-এর ধরন metadata হিসেবে যোগ করা
- B. Sampling rate 100% করা
- C. Customer-এর ধরন annotation হিসেবে যোগ করা
- D. Customer-এর ধরন CloudWatch Logs-এ লেখা

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Annotation indexed, তাই filter expression তা ব্যবহার করতে পারে। Metadata জমা থাকে কিন্তু indexed নয়। বেশি sampling বেশি trace রেকর্ড করে, কিন্তু customer-এর ধরন দিয়ে খোঁজা যায় না। Log entry trace filter-এ ব্যবহার করা যায় না।

</details>

## Question 2

**Domain:** Troubleshooting and Optimization
**Topic:** Hidden errors

একটি REST API-র পেছনের Lambda function সব exception ধরে এবং status code 500-সহ response ফেরত দেয়। Customer-রা ব্যর্থতার কথা জানান, কিন্তু function-এর `Errors` metric শূন্যই থাকে।

কোন metric ব্যর্থতাগুলো দেখায়?

- A. Function-এর `Throttles`
- B. API-র `5XXError`
- C. Function-এর `IteratorAge`
- D. API-র `IntegrationLatency`

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Lambda-র কাছে যে invocation একটি response ফেরত দেয় সেটি সফল, ভেতরের status code যা-ই বলুক। API Gateway 500 দেখে এবং `5XXError`-এ গোনে। Throttle হলো ফিরিয়ে দেওয়া request। `IteratorAge` stream-এর বিষয়। Latency সময় মাপে, ব্যর্থতা নয়।

</details>

## Question 3

**Domain:** Troubleshooting and Optimization
**Topic:** Custom metrics

একটি Lambda function-কে প্রতিটি order-এর মূল্য custom CloudWatch metric হিসেবে জানাতে হবে। `PutMetricData` call প্রতিটি invocation-কে চোখে পড়ার মতো ধীর করে।

কোন পরিবর্তন সবচেয়ে কম (LEAST) পরিশ্রমে এর সমাধান করে?

- A. Embedded metric format-এ metric-টি log-এ লেখা
- B. মানগুলো একটি SQS queue-এ পাঠানো, আর `PutMetricData` call করে এমন দ্বিতীয় একটি function যোগ করা
- C. Function-এর memory বাড়ানো
- D. মানগুলো DynamoDB-তে রাখা এবং প্রতি রাতে metric হিসাব করা

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Embedded metric format-এ function শুধু একটি log line লেখে, আর CloudWatch তা থেকে asynchronously metric তৈরি করে। Queue ও দ্বিতীয় function কাজ করে, কিন্তু বানানো ও চালানোর কাজ বেশি। বেশি memory API call-টি সরায় না। রাতের job monitoring-এর জন্য অনেক দেরি।

</details>

## Question 4

**Domain:** Troubleshooting and Optimization
**Topic:** Alarms

একটি alarm একটি application-এর error count দেখে। Error হলেই শুধু metric-টিতে ডেটা থাকে। Application ঠিকমতো চললেও alarm প্রায়ই `INSUFFICIENT_DATA` অবস্থায় থাকে।

Developer-এর কী বদলানো উচিত?

- A. Period এক সেকেন্ড করা
- B. Missing data-কে `breaching` হিসেবে ধরা
- C. Alarm-এর বদলে একটি dashboard ব্যবহার করা
- D. Missing data-কে `notBreaching` হিসেবে ধরা

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** এখানে ডেটা নেই মানে error নেই, তাই missing data-কে ভালো হিসেবে ধরা উচিত। `breaching` হলে সব ঠিক থাকলেই alarm বাজত। ছোট period-এ ফাঁক আরও বাড়ে। Dashboard কাউকে জানায় না।

</details>

## Question 5

**Domain:** Troubleshooting and Optimization
**Topic:** Log analysis

একজন developer একটি order-কে একটি API, একটি Lambda function এবং একটি SQS queue থেকে পড়া দ্বিতীয় function জুড়ে অনুসরণ করতে চান। সবগুলোই CloudWatch Logs-এ লেখে।

কোন দুটি ধাপ এটি সম্ভব করে? (Select TWO.)

- A. API-র জন্য detailed metrics চালু করা
- B. Request ও queue message-এর সঙ্গে একটি correlation ID পাঠানো
- C. Log group-গুলো একটি KMS key দিয়ে encrypt করা
- D. সব log group-এর retention একই মানে রাখা
- E. ID-কে একটি field হিসেবে রেখে JSON-এ log লেখা, আর Logs Insights দিয়ে query করা

<details>
<summary>Answer</summary>

**Answer:** B, E

**Explanation:** ID সব component-এর entry যুক্ত করে, আর JSON field কয়েকটি log group জুড়ে filter করা সহজ করে। Detailed metrics প্রতিটি method-এর সংখ্যা, একটি order-এর নয়। Encryption ও retention log entry যুক্ত করে না।

</details>
