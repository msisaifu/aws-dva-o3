# দিন 24: DynamoDB, SQS ও event-driven সমস্যা খোঁজা

**Domain:** Troubleshooting and Optimization (22%)

Event-driven system খুব কমই জোরে শব্দ করে ব্যর্থ হয়। একটি message দুবার আসে, এমন queue-এ পড়ে থাকে যা কেউ দেখে না, বা শেষ retry-র পরে হারিয়ে যায়। আজ শিখবেন এই নীরব ব্যর্থতাগুলো পড়তে, আর এমন consumer বানাতে যা একই message আবার এলেও সঠিক ফল দেয়।

## Objectives

- [ ] Hot partition ও কম capacity আলাদা করা
- [ ] Key condition নেই বা ভুল এমন query ঠিক করা
- [ ] কোন DynamoDB error retry করবেন, ঠিক করা
- [ ] Message কেন দুবার আসে ব্যাখ্যা করা, আর consumer-কে idempotent করা
- [ ] একটি poison message-কে তার dead-letter queue পর্যন্ত অনুসরণ করা, আর ফেরত পাঠানো
- [ ] SQS, SNS, EventBridge ও Lambda-র retry তুলনা করা

## Core concepts

### DynamoDB throttling

| লক্ষণ | কারণ | সমাধান |
| --- | --- | --- |
| Table-এ অনেক capacity বাকি, তবু throttled | **Hot partition:** একটি key অতিরিক্ত traffic পায় | বেশি রকম মান আছে এমন key, বা **write sharding** |
| Provisioned সীমায় throttled | Capacity কম | Auto scaling, বা on-demand mode |
| Table-এ write throttled, আর শুধু একটি index তার সীমায় | **GSI back-pressure** | Index-এর জন্য বেশি write capacity, বা ভালো index key |
| একই কয়েকটি item বারবার পড়া হয় | Read-এর hot key | **DAX**, বা অন্য cache |
| শুধু ছোট ছোট চূড়া | Burst | Exponential backoff-সহ retry। SDK এটি করে |

একটি partition **সেকেন্ডে সর্বোচ্চ 3,000 read unit ও 1,000 write unit** দিতে পারে। On-demand mode-এও তাই। **Adaptive capacity** নিজে থেকেই ব্যস্ত partition-এ capacity সরায়, কিন্তু একটি key-র জন্য এই সীমা বাড়াতে পারে না।

**Write sharding** key-র শেষে একটি অংশ যোগ করে, যেমন `2026-12-30#7`, যাতে write কয়েকটি partition-এ ছড়ায়। এর দাম: পড়ার সময় প্রতিটি অংশ query করে ফল জোড়া দিতে হয়।

### যে query ধীর, খালি বা প্রত্যাখ্যাত

```flow
Query কি `=` দিয়ে **partition key** উল্লেখ করে?
না: `ValidationException` | হ্যাঁ: পরের ধাপে যান
অন্য শর্তটি কি **sort key**-র ওপর?
না: এটি **filter**-এ যাবে, বা একটি **index** লাগবে | হ্যাঁ: পরের ধাপে যান
উত্তরে কি `LastEvaluatedKey` আছে?
হ্যাঁ: আরও page আছে, এটি খালি হলেও | না: ফল সম্পূর্ণ
```

| সমস্যা | কেন | সমাধান |
| --- | --- | --- |
| `Query condition missed key schema element` | Partition key নেই, বা key condition-এ key নয় এমন attribute আছে | Table-এর key ব্যবহার করুন, বা সঠিক key-র একটি index |
| Filter-সহ `Scan` ধীর ও ব্যয়বহুল | **পুরো table** পড়ে, তারপর item ফেলে দেয়। যা পড়ে সবকিছুর খরচ হয় | একটি GSI, আর `Query` |
| Item আছে, তবু `Query` কিছু ফেরত দেয় না | 1 MB পড়ার **পরে** filter কাজ করে, তাই একটি page খালি হতে পারে | `LastEvaluatedKey` অনুসরণ করুন |
| Index পুরোনো ডেটা ফেরত দেয় | GSI সব সময় eventually consistent | হালনাগাদ ডেটা লাগলে table পড়ুন |
| Index-এ একটি item নেই | তাতে index key-র মান নেই | এটি **sparse index**। Attribute-টি যোগ করুন |
| Partition key-তে `begins_with` ব্যর্থ | Partition key শুধু `=` মানে | মানটি sort key-তে রাখুন |

### কোন error retry করবেন?

| Error | Retry? | অর্থ |
| --- | --- | --- |
| `ProvisionedThroughputExceededException`, `ThrottlingException` | হ্যাঁ, backoff-সহ | এই মুহূর্তে বেশি দ্রুত |
| `InternalServerError`, 5xx | হ্যাঁ | Write হয়তো তবু হয়ে গেছে, তাই আবার করা নিরাপদ হতে হবে |
| `ConditionalCheckFailedException` | **না** | আপনার শর্ত মিথ্যা ছিল। প্রায়ই এটি স্বাভাবিক ফল, যেমন "আগেই আছে" |
| `ValidationException` | **না** | Request ভুল, আর ভুলই থাকবে |
| `AccessDeniedException` | **না** | Policy ঠিক করুন |
| `TransactionCanceledException` | নির্ভর করে | কারণগুলো পড়ুন। Conflict retry করা যায়, মিথ্যা শর্ত যায় না |

`BatchWriteItem` আংশিক সফল হতে পারে। `UnprocessedItems` আবার পাঠান।

### SQS: message কেন দুবার আসে

```flow
একটি consumer message পায়। সেটি 30 সেকেন্ডের জন্য **অদৃশ্য** হয়
Consumer কি ওই সময়ে সেটি **delete** করে?
হ্যাঁ: শেষ | না: এটি **আবার দৃশ্যমান** হয়, আর অন্য consumer তা পায়
`maxReceiveCount`-এর চেয়ে বেশিবার পাওয়া গেছে?
না: পরের চেষ্টা | হ্যাঁ: SQS এটিকে **dead-letter queue**-এ সরায়
```

Duplicate-এর সাধারণ কারণ:

- **Visibility timeout কাজের চেয়ে ছোট।** Lambda-র ক্ষেত্রে function-এর timeout-এর অন্তত **ছয় গুণ** রাখুন। একটি লম্বা কাজের জন্য `ChangeMessageVisibility` দিয়ে বাড়ান।
- **Batch-এর একটি message ব্যর্থ।** Partial batch response না থাকলে **সবগুলো** ফিরে আসে। `ReportBatchItemFailures` চালু করুন, আর শুধু ব্যর্থ ID-গুলো ফেরত দিন।
- **At-least-once delivery।** আপনার কোনো ভুল ছাড়াই standard queue একটি message দুবার দিতে পারে। **FIFO** queue পাঠানোর সময় 5 মিনিটের মধ্যে duplicate সরায়, কিন্তু যে consumer কাজ করার পরে ব্যর্থ হয় সে message-টি আবার পায়।

### Idempotent consumer

একটি কাজ **idempotent**, যদি দুবার করলেও একবার করার মতো একই ফল হয়। এটি আপনার দায়িত্ব, queue-এর নয়।

| উপায় | যেভাবে |
| --- | --- |
| **Conditional write** | `attribute_not_exists(orderId)`: শুধু প্রথম write কাজ করে |
| **Idempotency record** | কাজের আগে status ও মেয়াদ-সহ ID-টি save করুন। **Powertools for AWS Lambda** এটি করে দেয় |
| **Key সামনে পাঠানো** | Payment provider-কে একটি idempotency key দিন, যাতে সে পুনরাবৃত্তি চিনতে পারে |

**ব্যবসার event** থেকে একটি ID নিন, যেমন order ID। প্রেরক একই order আবার পাঠালে SQS-এর `messageId` বদলে যায়।

> "আগে দেখো, তারপর লেখো" নিরাপদ নয়। দুটি consumer একই মুহূর্তে দেখে দুজনেই কিছু না পেতে পারে। **একটিমাত্র** conditional কাজে দেখা ও লেখা দুটিই করুন।

### Poison message ও dead-letter queue

**Poison message** প্রতিবার ব্যর্থ হয়, যেমন তার JSON নষ্ট বলে। Dead-letter queue (DLQ) না থাকলে retention period শেষ না হওয়া পর্যন্ত এটি ফিরে ফিরে আসে। FIFO queue-এ এটি নিজের message group-এর পেছনের সবকিছু আটকে দেয়।

1. DLQ-এর `ApproximateNumberOfMessagesVisible` 0-র বেশি হলে **alarm**।
2. একটি message **পড়ুন**, আর consumer-এর log-এর সঙ্গে মেলান।
3. Code বা ডেটা **ঠিক করুন**।
4. **Redrive:** message-গুলো মূল queue-এ ফেরত পাঠান।

- Lambda consumer-এর জন্য `maxReceiveCount` অন্তত 5 রাখুন, যাতে অল্প সময়ের সমস্যায় DLQ ভরে না যায়।
- DLQ-কে মূল queue-এর চেয়ে **লম্বা retention** দিন। Standard queue-এ সরানোর সময় message তার আসল বয়স ধরে রাখে। সর্বোচ্চ 14 দিন।
- FIFO queue-এর DLQ-ও একটি FIFO queue, একই account ও Region-এ।

### Retry-র তুলনা

| Service | Default-এ | তারপর |
| --- | --- | --- |
| Consumer-এর কাছে **SQS** | প্রতিটি visibility timeout-এর পরে আবার | `maxReceiveCount`-এর পরে DLQ, যদি থাকে। নইলে retention শেষ হওয়া পর্যন্ত (default-এ 4 দিন) |
| SQS বা Lambda-র কাছে **SNS** | 23 দিনে 100,000-এর বেশি চেষ্টা | ফেলে দেওয়া হয়, যদি **subscription**-এ DLQ না থাকে |
| HTTP-র কাছে **SNS** | Delivery policy ঠিক করে, মোট সর্বোচ্চ এক ঘণ্টা। শুধু HTTP-র ক্ষেত্রে এটি বদলানো যায় | একই |
| Target-এর কাছে **EventBridge** | 24 ঘণ্টায় সর্বোচ্চ 185 বার চেষ্টা | ফেলে দেওয়া হয়, যদি **target**-এ DLQ না থাকে |
| **Lambda, asynchronous** | Error-এর পরে আরও দুবার চেষ্টা | On-failure destination বা DLQ |

**Permission না থাকা সাময়িক error নয়।** EventBridge ও SNS এটি retry করে না: event সরাসরি DLQ-তে যায়, বা হারিয়ে যায়। তাই "rule মেলে, কিন্তু কিছু আসে না" হলে আগে এগুলো দেখুন:

- **EventBridge:** `FailedInvocations` metric, আর target-এর **resource-based policy**। SQS queue-কে `events.amazonaws.com`-কে অনুমতি দিতে হবে।
- **SNS:** delivery status log, subscription-এর **filter policy**, আর queue-এর policy। Encrypted queue-এর জন্য KMS key policy-ও।
- **কিছুই মেলে না:** event ও pattern field ধরে ধরে মেলান। Pattern-এ বড় হাতের ও ছোট হাতের অক্ষর আলাদা।

## Exam traps and keywords

| প্রশ্নে যা দেখবেন | যা ভাববেন |
| --- | --- |
| "Throttling, but consumed capacity is far below the limit" | Hot partition |
| "The same order is processed twice" | Idempotency, visibility timeout |
| "One bad message makes the whole batch repeat" | `ReportBatchItemFailures` |
| "Messages fail again and again" | `maxReceiveCount`-সহ DLQ |
| "Find items by another attribute" | GSI |
| "Consumer needs longer for some messages" | `ChangeMessageVisibility` |
| "Queue grows, consumers are healthy" | আরও consumer, বা বড় batch |
| "Events lost while the target was down" | Rule-এর target-এ DLQ |

- **ফাঁদ: FIFO হলে idempotency লাগে না।** Consumer কাজের পরে ও delete-এর আগে তবু ব্যর্থ হতে পারে।
- **ফাঁদ: filter expression read capacity বাঁচায়।** যা ফেরত আসে তার নয়, যা পড়া হয় তার খরচ হয়।
- **ফাঁদ: `ConditionalCheckFailedException` retry করা।** একই উত্তর আবার আসে।
- **ফাঁদ: on-demand mode hot partition ঠেকায়।** প্রতিটি partition-এর সীমা থেকেই যায়।
- **ফাঁদ: ছোট visibility timeout কাজ দ্রুত করে।** এতে duplicate তৈরি হয়।

## Hands-on lab

একটি idempotent consumer-এর কাছে আপনি একটি duplicate ও একটি নষ্ট message পাঠাবেন। তারপর দুটি ভুল query-র কারণ খুঁজবেন।

> **খরচ:** প্রায় শূন্য। এখানকার সবকিছুর খরচ ব্যবহার অনুযায়ী। শেষে stack মুছুন, কারণ event source mapping queue-টি poll করতেই থাকে।

- [ ] নতুন একটি folder-এ এটি `src/app.py` নামে save করুন:

```python
import json
import os

import boto3
from botocore.exceptions import ClientError

table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])


def save_once(order):
    """Return False if this order was already saved."""
    try:
        table.put_item(
            Item={"customerId": order["customerId"], "orderId": order["orderId"],
                  "amount": order["amount"]},
            ConditionExpression="attribute_not_exists(orderId)",
        )
        return True
    except ClientError as error:
        if error.response["Error"]["Code"] == "ConditionalCheckFailedException":
            return False
        raise


def handler(event, context):
    failures = []
    for record in event["Records"]:
        try:
            order = json.loads(record["body"])
            result = "saved" if save_once(order) else "duplicate, skipped"
            print(json.dumps({"orderId": order["orderId"], "result": result}))
        except Exception as error:
            print(json.dumps({"messageId": record["messageId"], "error": repr(error)}))
            failures.append({"itemIdentifier": record["messageId"]})
    return {"batchItemFailures": failures}
```

- [ ] এটি `template.yaml` নামে save করুন। কম `maxReceiveCount` অপেক্ষা ছোট করে। আসল system-এ 5 বা বেশি রাখা হয়:

```yaml
AWSTemplateFormatVersion: "2010-09-09"
Transform: AWS::Serverless-2016-10-31
Resources:
  Orders:
    Type: AWS::DynamoDB::Table
    Properties:
      BillingMode: PAY_PER_REQUEST
      AttributeDefinitions:
        - {AttributeName: customerId, AttributeType: S}
        - {AttributeName: orderId, AttributeType: S}
      KeySchema:
        - {AttributeName: customerId, KeyType: HASH}
        - {AttributeName: orderId, KeyType: RANGE}
  DeadLetters:
    Type: AWS::SQS::Queue
    Properties:
      MessageRetentionPeriod: 1209600
  Queue:
    Type: AWS::SQS::Queue
    Properties:
      VisibilityTimeout: 60
      RedrivePolicy:
        deadLetterTargetArn: !GetAtt DeadLetters.Arn
        maxReceiveCount: 2
  Consumer:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri: src/
      Handler: app.handler
      Runtime: python3.13
      Timeout: 10
      Environment:
        Variables:
          TABLE_NAME: !Ref Orders
      Policies:
        - Statement:
            - Effect: Allow
              Action: dynamodb:PutItem
              Resource: !GetAtt Orders.Arn
      Events:
        Messages:
          Type: SQS
          Properties:
            Queue: !GetAtt Queue.Arn
            BatchSize: 10
            FunctionResponseTypes: [ReportBatchItemFailures]
Outputs:
  QueueUrl:
    Value: !Ref Queue
  DeadLetterUrl:
    Value: !Ref DeadLetters
  TableName:
    Value: !Ref Orders
```

- [ ] Deploy করুন, আর তিনটি output variable-এ copy করুন:

```bash
sam build
sam deploy --stack-name dva-events --resolve-s3 --capabilities CAPABILITY_IAM
QUEUE=PASTE-QueueUrl
DLQ=PASTE-DeadLetterUrl
TABLE=PASTE-TableName
```

- [ ] একই order দুবার পাঠান, তারপর একটি নষ্ট message:

```bash
ORDER='{"customerId": "c-1", "orderId": "o-1", "amount": 25}'
aws sqs send-message --queue-url "$QUEUE" --message-body "$ORDER"
aws sqs send-message --queue-url "$QUEUE" --message-body "$ORDER"
aws sqs send-message --queue-url "$QUEUE" --message-body 'not json'
sam logs --stack-name dva-events --name Consumer --tail
```

- [ ] Log-এ `saved`, `duplicate, skipped` ও error-টি খুঁজুন। Ctrl+C দিয়ে log থামান। Table-এ order-টি **একবারই** আছে।
- [ ] নষ্টটির সঙ্গে একই batch-এ থাকলেও ভালো message-গুলো ফিরে এল না কেন? (Function শুধু ব্যর্থ ID ফেরত দিয়েছে।)
- [ ] প্রায় তিন মিনিট অপেক্ষা করুন। নষ্ট message-টি দুবার পাওয়া গেছে, তারপর সরানো হয়েছে। দেখুন:

```bash
aws sqs receive-message --queue-url "$DLQ" --message-system-attribute-names All
```

- [ ] `ApproximateReceiveCount` ও `SentTimestamp` পড়ুন। এই message redrive করার আগে কী বদলাতেন?
- [ ] এবার দুটি ভুল query। চালানোর আগে প্রতিটির error **অনুমান করুন**:

```bash
aws dynamodb query --table-name "$TABLE" \
  --key-condition-expression "orderId = :o" \
  --expression-attribute-values '{":o": {"S": "o-1"}}'
aws dynamodb query --table-name "$TABLE" \
  --key-condition-expression "customerId = :c AND amount > :a" \
  --expression-attribute-values '{":c": {"S": "c-1"}, ":a": {"N": "10"}}'
```

- [ ] প্রথম query-তে partition key নেই। দ্বিতীয়টি `amount` ব্যবহার করে, যা key নয়। একটি filter দিয়ে দ্বিতীয়টি ঠিক করুন:

```bash
aws dynamodb query --table-name "$TABLE" \
  --key-condition-expression "customerId = :c" \
  --filter-expression "amount > :a" \
  --expression-attribute-values '{":c": {"S": "c-1"}, ":a": {"N": "10"}}' \
  --return-consumed-capacity TOTAL
```

- [ ] প্রথম query-র জন্য কোন index লাগত? (একটি GSI, যার partition key `orderId`।)
- [ ] পরিষ্কার করুন:

```bash
sam delete --stack-name dva-events
```

## Flashcards

- Hot partition কী? :: এমন একটি partition, যা যতটা দিতে পারে তার চেয়ে বেশি traffic পায়, অথচ table-এ capacity বাকি।
- একটি DynamoDB partition-এর সীমা কত? :: সেকেন্ডে 3,000 read unit ও 1,000 write unit।
- GSI back-pressure কী? :: একটি index তাল মেলাতে না পারায় table-এ write throttled হয়।
- প্রতিটি `Query`-তে কী থাকতেই হবে? :: Partition key, equals শর্ত-সহ।
- Filter expression কখন কাজ করে? :: পড়ার পরে, তাই capacity বাঁচায় না।
- Lambda consumer-এর জন্য কোন visibility timeout মানানসই? :: Function-এর timeout-এর অন্তত ছয় গুণ।
- `ReportBatchItemFailures` কী করে? :: Batch-এর শুধু ব্যর্থ message-গুলো queue-এ ফেরে।
- Idempotency-র জন্য কোন ID ব্যবহার করবেন? :: ব্যবসার event-এর একটি, যেমন order ID।
- Poison message কী? :: যে message প্রতিটি চেষ্টায় ব্যর্থ হয়।
- DLQ-এর লম্বা retention কেন লাগে? :: Standard queue-এ message তার আসল বয়স ধরে রাখে।
- EventBridge default-এ কতক্ষণ retry করে? :: 24 ঘণ্টা, সর্বোচ্চ 185 বার।
- Permission না থাকলে EventBridge কি retry করে? :: না। Event DLQ-তে যায়, বা হারিয়ে যায়।

## Sources

- [DynamoDB throttling](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/TroubleshootingThrottling.html)
- [GSI back-pressure](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/gsi-throttling.html)
- [Partition key design](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/bp-partition-key-design.html)
- [Write sharding](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/bp-partition-key-sharding.html)
- [Key condition expressions](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/Query.KeyConditionExpressions.html)
- [DynamoDB errors](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/Programming.Errors.html)
- [Lambda and SQS error handling](https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-errorhandling.html)
- [Queue settings for Lambda](https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-configure.html)
- [SQS dead-letter queues](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-dead-letter-queues.html)
- [SNS delivery retries](https://docs.aws.amazon.com/sns/latest/dg/sns-message-delivery-retries.html)
- [EventBridge retries](https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-rule-retry-policy.html)
- [EventBridge dead-letter queues](https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-rule-dlq.html)
- [Powertools idempotency](https://docs.aws.amazon.com/powertools/python/latest/utilities/idempotency/)

## Question 1

**Domain:** Troubleshooting and Optimization
**Topic:** Hot partition

On-demand mode-এর একটি DynamoDB table ভোট রাখে। Partition key হলো TV show-এর নাম। Live final-এর সময় write throttled হয়, যদিও account-এর সীমায় পৌঁছায়নি।

সবচেয়ে ভালো (BEST) সমাধান কোনটি?

- A. উঁচু মানের provisioned capacity-তে যাওয়া
- B. Partition key-তে হিসাব করা একটি শেষাংশ যোগ করা, আর পড়ার সময় ফল যোগ করা
- C. DynamoDB Accelerator (DAX) চালু করা
- D. Show-এর নামের ওপর একটি global secondary index তৈরি করা

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** প্রায় সব write একটি key-তে যায়, আর একটি partition সেকেন্ডে সর্বোচ্চ 1,000 write unit নেয়। একটি শেষাংশ সেগুলোকে কয়েকটি partition-এ ছড়ায়। অন্য capacity mode ওই সীমা বদলায় না। DAX বারবার পড়ার ক্ষেত্রে সাহায্য করে। একই key-র index-এও একই hot partition হতো।

</details>

## Question 2

**Domain:** Troubleshooting and Optimization
**Topic:** Duplicate processing

60 সেকেন্ড timeout-এর একটি Lambda function একটি standard SQS queue থেকে পড়ে, যার visibility timeout-ও 60 সেকেন্ড। চাপের সময় কিছু order দুবার process হয়।

Developer-এর কী করা উচিত?

- A. Visibility timeout কমিয়ে 30 সেকেন্ড করা
- B. Batch size বাড়ানো
- C. Message retention period বাড়ানো
- D. Visibility timeout 360 সেকেন্ড করা, আর function-কে idempotent করা

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** AWS function-এর timeout-এর অন্তত ছয় গুণ visibility timeout-এর পরামর্শ দেয়। Standard queue তবু দুবার দিতে পারে, তাই function-কে পুনরাবৃত্তি সামলাতে হবে। ছোট timeout অবস্থা খারাপ করে। বড় batch-এ বেশি সময় লাগে। Retention ঠিক করে process না হওয়া message কতদিন থাকবে।

</details>

## Question 3

**Domain:** Troubleshooting and Optimization
**Topic:** Batch failures

একটি Lambda function 10টি SQS message-এর batch process করে। একটি message ভুল হলে function একটি exception দেয়, আর নয়টি ভালো message আবার process হয়।

কোন পরিবর্তন এর সমাধান করে?

- A. `ReportBatchItemFailures` চালু করা এবং ব্যর্থ message-এর ID ফেরত দেওয়া
- B. Function-এর memory বাড়ানো
- C. Long polling চালু করা
- D. `maxReceiveCount` 1 করা

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Partial batch response-এ শুধু তালিকার message-গুলো queue-এ ফেরে। Memory-র কোনো প্রভাব নেই। Long polling খালি উত্তর কমায়। Receive count 1 হলে একটি ভুল message তার batch-এর ভালো message-গুলোকেও dead-letter queue-এ পাঠাত।

</details>

## Question 4

**Domain:** Development with AWS Services
**Topic:** Queries

একটি table-এর partition key `customerId` ও sort key `orderDate`। একজন developer-এর সব customer-এর `OPEN` status-এর সব order দরকার। Filter-সহ `Scan` ধীর ও ব্যয়বহুল।

Developer-এর কী করা উচিত?

- A. Table-এর একটি `Query`-র key condition expression-এ `status = OPEN` যোগ করা
- B. Strongly consistent read ব্যবহার করা
- C. `status`-কে partition key করে একটি global secondary index তৈরি করা, আর সেটি query করা
- D. `status`-এর ওপর একটি local secondary index তৈরি করা

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** GSI দিয়ে table-এর key নয় এমন attribute ধরে query করা যায়। (খুব বেশি open order হলে ওই index key-তে sharding লাগতে পারে।) Key condition key নয় এমন attribute ব্যবহার করতে পারে না। Strong consistency-তে খরচ বেশি। Local secondary index-এর partition key `customerId`-ই থাকে, তাই সব customer-এর মধ্যে খুঁজতে পারে না।

</details>

## Question 5

**Domain:** Troubleshooting and Optimization
**Topic:** Lost events

একটি EventBridge rule একটি SQS queue-এ event পাঠায়। কেউ queue-এর access policy বদলে দেওয়ার পরে কোনো message আসে না, আর event-গুলো হারিয়ে যায়।

কোন দুটি ধাপ সমস্যার সমাধান করে এবং পরের বার হারানো ঠেকায়? (Select TWO.)

- A. Target-এর জন্য retry-র সর্বোচ্চ সংখ্যা বাড়ানো
- B. Queue-এর access policy-তে `events.amazonaws.com`-কে message পাঠানোর অনুমতি দেওয়া
- C. Rule-এর target-এ একটি dead-letter queue যোগ করা
- D. Rule-কে আরও সাধারণ একটি event pattern দেওয়া
- E. Queue-কে FIFO queue-এ বদলানো

<details>
<summary>Answer</summary>

**Answer:** B, C

**Explanation:** Queue-এর policy-তে EventBridge-এর permission লাগে। না থাকা permission retry হয় না, তাই শুধু একটি dead-letter queue ওই event-গুলো রাখে। ওই error-এ বেশি retry কাজে আসে না। Pattern আগেই মেলে। Queue-এর ধরন কারণ নয়।

</details>
