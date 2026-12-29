# দিন 7: প্রথম সপ্তাহের পুনরালোচনা ও ছোট project

**Domain:** Development with AWS Services (30%)

আজ কোনো নতুন service নেই। এই সপ্তাহের অংশগুলো জুড়ে আপনি একটি চালু অ্যাপ্লিকেশন বানাবেন, তারপর ব্যাখ্যা করবেন একটি request সফল হলে কী হয় আর ব্যর্থ হলে কী হয়। এই ব্যাখ্যা দিতে পারাটাই আসল পরীক্ষা।

## Objectives

- [ ] asynchronous attachment ধাপসহ একটি notes API তৈরি করা
- [ ] প্রতিটি function-কে শুধু তার দরকারি permission দেওয়া
- [ ] নোট না দেখে request-এর পথ ও ব্যর্থতার পথ ব্যাখ্যা করা
- [ ] 50টি practice question শেষ করা এবং প্রতিটি ভুল পর্যালোচনা করা
- [ ] development-এর প্রশ্নে অন্তত 65% স্কোর করা

## Project-এর বিবরণ

**dva-notes** নামে নোট রাখার একটি ছোট অ্যাপ্লিকেশন তৈরি করুন। user-রা note তৈরি করতে, note-এর তালিকা দেখতে এবং কোনো note-এ attachment upload করতে পারবেন। attachment process হবে background-এ।

### Request-এর পথ

```flow
client **API Gateway**-তে `POST /notes` পাঠায়
API Gateway **notes function** invoke করে
function note-টি **DynamoDB**-তে save করে
function 201 ফেরত দেয়, সঙ্গে note ID ও একটি **presigned upload URL**
client ফাইলটি সরাসরি **S3**-তে upload করে
```

### Asynchronous পথ

```flow
S3 **SQS queue**-এ একটি object-created event পাঠায়
Lambda queue-টি poll করে এবং **attachment function** invoke করে
function ফাইলের size ও `READY` status দিয়ে note-টি update করে
সফল: Lambda message-টি delete করে | ব্যর্থ: message ফিরে আসে, আর 3 বারের বেশি receive হলে **dead-letter queue**-এ যায়
```

### Table-এর design

একটিই table, `dva-notes`, on-demand capacity-সহ:

| Attribute | ভূমিকা | উদাহরণ |
| --- | --- | --- |
| `userId` | Partition key | `user-1` |
| `noteId` | Sort key | `2026-12-29T01:15:00Z#7f3a` |
| `text` | ডেটা | `Revise DynamoDB` |
| `attachmentStatus` | ডেটা | `PENDING` অথবা `READY` |

`noteId` সময় দিয়ে শুরু হয় বলে `userId`-র ওপর একটি `Query` note-গুলো তারিখের ক্রমে ফেরত দেয়। এর জন্য `Scan` বা index লাগে না।

### Permission

| Role | যা allow করবেন | কিসের ওপর |
| --- | --- | --- |
| Notes function | `dynamodb:PutItem`, `dynamodb:Query` | `dva-notes` table |
| Notes function | `s3:PutObject` | bucket-এর `attachments/*`, কারণ presigned URL এই role ব্যবহার করে |
| Attachment function | `dynamodb:UpdateItem` | `dva-notes` table |
| Attachment function | `sqs:ReceiveMessage`, `sqs:DeleteMessage`, `sqs:GetQueueAttributes` | `dva-attachments` queue |
| দুটিই | `logs:CreateLogStream`, `logs:PutLogEvents` | নিজ নিজ log group |

queue-এ message পাঠাতে S3-রও permission লাগে। সেটি থাকে **queue-র access policy**-তে, আর তা শুধু আপনার bucket-এর ARN ও আপনার account-এর মধ্যে সীমিত থাকে।

### শুরুর code

notes function:

```python
import json
import os
import uuid
from datetime import datetime, timezone

import boto3
from boto3.dynamodb.conditions import Key
from botocore.config import Config

table = boto3.resource("dynamodb").Table(os.environ["TABLE"])
# The regional address avoids redirects, which would break uploads to a new bucket.
s3 = boto3.client("s3", endpoint_url=f"https://s3.{os.environ['AWS_REGION']}.amazonaws.com",
                  config=Config(signature_version="s3v4"))

def reply(status, body):
    return {"statusCode": status, "body": json.dumps(body)}

def handler(event, context):
    user_id = "user-1"      # Day 9 replaces this with the signed-in user.
    if event["httpMethod"] == "GET":
        page = table.query(KeyConditionExpression=Key("userId").eq(user_id), Limit=20)
        return reply(200, page["Items"])

    try:
        text = json.loads(event["body"] or "{}")["text"]
    except (KeyError, ValueError):
        return reply(400, {"message": "text is required"})

    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    note_id = f"{now}#{uuid.uuid4().hex[:8]}"
    table.put_item(Item={"userId": user_id, "noteId": note_id,
                         "text": text, "attachmentStatus": "PENDING"})
    url = s3.generate_presigned_url(
        "put_object",
        Params={"Bucket": os.environ["BUCKET"], "Key": f"attachments/{user_id}/{note_id}"},
        ExpiresIn=300,
    )
    return reply(201, {"noteId": note_id, "uploadUrl": url})
```

attachment function:

```python
import json
import os
import urllib.parse

import boto3

table = boto3.resource("dynamodb").Table(os.environ["TABLE"])

def handler(event, context):
    failures = []
    for message in event["Records"]:
        try:
            for record in json.loads(message["body"]).get("Records", []):
                s3_object = record["s3"]["object"]
                key = urllib.parse.unquote_plus(s3_object["key"])
                _, user_id, note_id = key.split("/", 2)
                table.update_item(
                    Key={"userId": user_id, "noteId": note_id},
                    UpdateExpression="SET attachmentStatus = :s, attachmentSize = :n",
                    ConditionExpression="attribute_exists(noteId)",
                    ExpressionAttributeValues={":s": "READY", ":n": s3_object["size"]},
                )
        except Exception as error:
            print(json.dumps({"level": "ERROR", "messageId": message["messageId"], "error": str(error)}))
            failures.append({"itemIdentifier": message["messageId"]})
    return {"batchItemFailures": failures}
```

update দুবার চালালেও ফল একই থাকে, তাই function-টি **idempotent**। এটি গুরুত্বপূর্ণ, কারণ standard queue একটি message একাধিকবার deliver করতে পারে।

## Hands-on lab

এই মাত্রার ব্যবহারে project-টির খরচ শূন্যের কাছাকাছি হওয়ার কথা। Day 3–6-এর resource রেখে দিয়ে থাকলে সেগুলোই আবার ব্যবহার করুন।

- [ ] table, একটি private bucket, এবং `dva-attachments` ও `dva-attachments-dlq` queue তৈরি করুন। `maxReceiveCount` দিন 3।
- [ ] 10 সেকেন্ডের timeout ও ওপরের role দিয়ে দুটি function তৈরি করুন। queue-র visibility timeout 60 সেকেন্ড করুন।
- [ ] Lambda proxy integration ব্যবহার করে `GET /notes` ও `POST /notes`-সহ একটি REST API তৈরি করুন। এটি একটি `dev` stage-এ deploy করুন।
- [ ] `attachments/` prefix-এর জন্য bucket notification এবং `ReportBatchItemFailures`-সহ event source mapping যোগ করুন।
- [ ] একটি note তৈরি করুন, তারপর `curl --upload-file photo.jpg "UPLOAD_URL"` দিয়ে একটি ফাইল upload করুন। note-গুলোর তালিকা এনে দেখুন status `READY` হয়েছে কি না।
- [ ] দুটি log group-এই 7 দিনের retention period সেট করুন।

ঠিকানা জানা থাকলে যে কেউ এই API call করতে পারে। তাই URL-টি গোপন রাখুন, আর Day 9-এ authorisation যোগ করুন।

### ইচ্ছা করে নষ্ট করুন

প্রতিটি ব্যর্থতার ক্ষেত্রে চেষ্টা করার **আগেই** অনুমান করুন কী দেখবেন। তারপর পরিবর্তনটি আগের অবস্থায় ফিরিয়ে নিন।

| যা নষ্ট করবেন | যা হওয়ার কথা | কোথায় দেখবেন |
| --- | --- | --- |
| `text` ছাড়া একটি body পাঠান | 400 | response |
| `body` string হিসেবে না দিয়ে object হিসেবে ফেরত দিন | 502 | API Gateway, কারণ function নিজে সফল হয় |
| role থেকে `dynamodb:PutItem` সরিয়ে দিন | 502, কারণ function crash করে | function-এর log-এ `AccessDeniedException` |
| `attachments/user-1/missing` নামে একটি ফাইল upload করুন | তিনবার চেষ্টা, তারপর DLQ | attachment function-এর log ও DLQ |
| deploy না করে একটি নতুন method যোগ করুন | 403, সঙ্গে "Missing Authentication Token" | stage-এর deployment |

### শেষ ধাপ

- [ ] client থেকে শেষ service পর্যন্ত দুটি পথই মুখে বলে ব্যাখ্যা করুন, প্রতিটি ব্যর্থতায় কী হয় তা-সহ।
- [ ] Claude Code-এ `/mock-exam 50 development` চালান, আর প্রতিটি ভুল আপনার error log-এ যোগ করুন।
- [ ] পরিষ্কার করুন, অথবা Day 8 থেকে 10-এর জন্য project-টি রেখে দিন। delete করলে API, function, event source mapping, queue, bucket, table, role ও log group সবই সরিয়ে ফেলুন।

## Exam traps and keywords

এটি আপনার প্রথম সপ্তাহের মনে করার তালিকা। ডান দিকের column ঢেকে নিজেকে যাচাই করুন।

| প্রশ্নে যা দেখবেন | যা ভাববেন |
| --- | --- |
| "Slow first request" | Cold start: provisioned concurrency |
| "Limit how much one function can scale" | Reserved concurrency |
| "Asynchronous invocation fails" | দুবার retry, তারপর destination বা DLQ |
| "502 from API Gateway" | function crash করেছে অথবা ভুল format ফেরত দিয়েছে |
| "504 from API Gateway" | integration timeout হয়েছে |
| "Works in the console but not on the stage" | API deploy করুন |
| "Read by a different attribute" | Global secondary index |
| "Prevent overwriting an item" | Condition expression |
| "Hot partition" | এমন partition key, যার আলাদা আলাদা মান আরও বেশি |
| "Upload without going through the API" | Presigned URL |
| "Processed twice" | Visibility timeout ও idempotency |

- **ফাঁদ: execution role S3-কে function invoke করতে দেয়।** সেটি করে function-এর resource-based policy। function নিজে কী করতে পারবে, তা ঠিক করে role।
- **ফাঁদ: `FilterExpression` read capacity বাঁচায়।** filter করার আগেই item পড়া হয়, আর তার খরচও ধরা হয়।
- **ফাঁদ: Lambda-র timeout বাড়ালে 504 ঠিক হয়ে যায়।** API Gateway-র নিজস্ব সীমা আছে।

## Flashcards

- client কেন সরাসরি S3-তে upload করে? :: এতে API Gateway-র payload সীমা এড়ানো যায় এবং function-এর সময় বাঁচে।
- presigned upload URL কার permission ব্যবহার করে? :: notes function-এর role-এর, কারণ সেটিই URL-টি sign করেছে।
- S3 ও attachment function-এর মাঝখানে queue কেন? :: এটি হঠাৎ বেড়ে যাওয়া চাপ সামলায়, আর ব্যর্থ কাজ retry ও DLQ-র জন্য রেখে দেয়।
- attachment function কেন idempotent হতেই হবে? :: standard queue একই message একাধিকবার deliver করতে পারে।
- কোন policy S3-কে queue-এ message পাঠাতে দেয়? :: queue-র access policy।
- একটি message তৃতীয়বার ব্যর্থ হলে কী হয়? :: পরের বার receive করার চেষ্টায় এটি dead-letter queue-এ চলে যায়।
- note-এর তালিকা আনতে `Scan` না করে `Query` কেন? :: `Query` শুধু একজন user-এর item পড়ে। `Scan` পুরো table পড়ে।
- `dynamodb:PutItem` সরালে 502 আসে কেন? :: function এমন error দেয়, যা handle করা হয়নি, তাই API Gateway কোনো বৈধ response পায় না।
- 502 হলে প্রথমে কোথায় দেখবেন? :: function-এর CloudWatch Logs, তারপর তার response-এর format।

## Sources

- [Lambda proxy integrations](https://docs.aws.amazon.com/apigateway/latest/developerguide/set-up-lambda-proxy-integrations.html)
- [S3 event notifications](https://docs.aws.amazon.com/AmazonS3/latest/userguide/EventNotifications.html)
- [Lambda: handling SQS errors](https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-errorhandling.html)
- [S3 presigned URLs](https://docs.aws.amazon.com/AmazonS3/latest/userguide/using-presigned-url.html)
