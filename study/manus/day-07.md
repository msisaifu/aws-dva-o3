# Day 7: Week 1 review and mini-project

**Domain:** Development with AWS Services (30%)

No new services today. You will join the week's pieces into one working application, then explain what happens to a request when it succeeds and when it fails. That explanation is the real test.

## Objectives

- [ ] Build a notes API with an asynchronous attachment step
- [ ] Give each function only the permissions it needs
- [ ] Explain the request path and the failure path without notes
- [ ] Complete 50 practice questions and review every miss
- [ ] Score at least 65% on development questions

## Project brief

Build **dva-notes**, a small notes application. Users can create and list notes, and upload an attachment to a note. Attachments are processed in the background.

### Request path

```flow
The client sends `POST /notes` to **API Gateway**
API Gateway invokes the **notes function**
The function saves the note in **DynamoDB**
The function returns 201 with the note ID and a **presigned upload URL**
The client uploads the file straight to **S3**
```

### Asynchronous path

```flow
S3 sends an object-created event to the **SQS queue**
Lambda polls the queue and invokes the **attachment function**
The function updates the note with the file's size and a status of `READY`
Success: Lambda deletes the message | Failure: the message returns, and once received more than 3 times, goes to the **dead-letter queue**
```

### Table design

One table, `dva-notes`, with on-demand capacity:

| Attribute | Role | Example |
| --- | --- | --- |
| `userId` | Partition key | `user-1` |
| `noteId` | Sort key | `2026-12-29T01:15:00Z#7f3a` |
| `text` | Data | `Revise DynamoDB` |
| `attachmentStatus` | Data | `PENDING` or `READY` |

Starting `noteId` with the time means that a `Query` on `userId` returns notes in date order, without a `Scan` or an index.

### Permissions

| Role | Allow | On |
| --- | --- | --- |
| Notes function | `dynamodb:PutItem`, `dynamodb:Query` | The `dva-notes` table |
| Notes function | `s3:PutObject` | `attachments/*` in the bucket, because the presigned URL uses this role |
| Attachment function | `dynamodb:UpdateItem` | The `dva-notes` table |
| Attachment function | `sqs:ReceiveMessage`, `sqs:DeleteMessage`, `sqs:GetQueueAttributes` | The `dva-attachments` queue |
| Both | `logs:CreateLogStream`, `logs:PutLogEvents` | Their own log group |

S3 also needs permission to send to the queue. That goes in the **queue's access policy**, limited to your bucket's ARN and your account.

### Starter code

The notes function:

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

The attachment function:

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

Running the update twice gives the same result, so the function is **idempotent**. That matters because a standard queue can deliver a message more than once.

## Hands-on lab

This project should cost close to nothing at this scale. If you kept your Days 3–6 resources, reuse them.

- [ ] Create the table, a private bucket, and the queues `dva-attachments` and `dva-attachments-dlq`. Set `maxReceiveCount` to 3.
- [ ] Create both functions with a 10-second timeout and the roles above. Set the queue's visibility timeout to 60 seconds.
- [ ] Create a REST API with `GET /notes` and `POST /notes`, using Lambda proxy integration. Deploy it to a `dev` stage.
- [ ] Add the bucket notification for the `attachments/` prefix, and the event source mapping with `ReportBatchItemFailures`.
- [ ] Create a note, then upload a file with `curl --upload-file photo.jpg "UPLOAD_URL"`. List your notes and check that the status is `READY`.
- [ ] Set a 7-day retention period on both log groups.

Anyone with the address can call this API, so keep the URL private and add authorisation on Day 9.

### Break it on purpose

For each failure, predict what you will see **before** you try it. Then undo the change.

| Break | What should happen | Where to look |
| --- | --- | --- |
| Send a body without `text` | 400 | The response |
| Return `body` as an object, not a string | 502 | API Gateway, because the function itself succeeds |
| Remove `dynamodb:PutItem` from the role | 502, because the function crashes | `AccessDeniedException` in the function's log |
| Upload a file named `attachments/user-1/missing` | Three attempts, then the DLQ | The attachment function's log and the DLQ |
| Add a new method without deploying | 403 with "Missing Authentication Token" | The stage's deployment |

### Finish

- [ ] Explain both paths aloud, from the client to the last service, including what happens at each failure.
- [ ] Run `/mock-exam 50 development` in Claude Code, and add every miss to your error log.
- [ ] Clean up, or keep the project for Days 8 to 10. If you delete it, remove the API, functions, event source mapping, queues, bucket, table, roles and log groups.

## Exam traps and keywords

This is your Week 1 recall sheet. Cover the right column and test yourself.

| If you see | Think |
| --- | --- |
| "Slow first request" | Cold start: provisioned concurrency |
| "Limit how much one function can scale" | Reserved concurrency |
| "Asynchronous invocation fails" | Two retries, then a destination or DLQ |
| "502 from API Gateway" | The function crashed or returned the wrong format |
| "504 from API Gateway" | The integration timed out |
| "Works in the console but not on the stage" | Deploy the API |
| "Read by a different attribute" | Global secondary index |
| "Prevent overwriting an item" | Condition expression |
| "Hot partition" | A partition key with more distinct values |
| "Upload without going through the API" | Presigned URL |
| "Processed twice" | Visibility timeout and idempotency |

- **Trap: the execution role allows S3 to invoke the function.** The function's resource-based policy does that. The role controls what the function can do.
- **Trap: a `FilterExpression` saves read capacity.** Items are read, and charged for, before they are filtered.
- **Trap: a longer Lambda timeout fixes a 504.** API Gateway has its own limit.

## Flashcards

- Why does the client upload directly to S3? :: It avoids API Gateway's payload limit and saves function time.
- Whose permissions does the presigned upload URL use? :: The notes function's role, which signed it.
- Why is there a queue between S3 and the attachment function? :: It absorbs spikes and keeps failed work for retries and the DLQ.
- Why must the attachment function be idempotent? :: A standard queue can deliver the same message more than once.
- What policy lets S3 send to the queue? :: The queue's access policy.
- What happens after a message fails for the third time? :: On the next receive attempt, it moves to the dead-letter queue.
- Why use `Query` and not `Scan` to list notes? :: `Query` reads only one user's items. `Scan` reads the whole table.
- Why does removing `dynamodb:PutItem` cause a 502? :: The function throws an unhandled error, so API Gateway gets no valid response.
- Where do you look first for a 502? :: The function's CloudWatch Logs, then the format of its response.

## Sources

- [Lambda proxy integrations](https://docs.aws.amazon.com/apigateway/latest/developerguide/set-up-lambda-proxy-integrations.html)
- [S3 event notifications](https://docs.aws.amazon.com/AmazonS3/latest/userguide/EventNotifications.html)
- [Lambda: handling SQS errors](https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-errorhandling.html)
- [S3 presigned URLs](https://docs.aws.amazon.com/AmazonS3/latest/userguide/using-presigned-url.html)
