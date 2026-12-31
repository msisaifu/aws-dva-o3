# AWS console-এ Messaging ল্যাব

**Domains:** Development with AWS Services, Troubleshooting and Optimization

এটি messaging ল্যাবের console সংস্করণ। SQS, SNS, EventBridge ও Step Functions দিয়ে আপনি একটি online shop-এর back office বানাবেন। একটি order ঘোষণা হয়, অনুমোদন পায়, টাকা কাটা হয় ও প্যাক হয়, আর একটি খারাপ order কখনো বাকিগুলোকে আটকায় না। সবকিছু click করে বানাবেন, আর গুরুত্বপূর্ণ পর্দাগুলোর আসল screenshot দেওয়া আছে। **প্রতিটি লেভেল শুরু হয় তত্ত্ব দিয়ে, তারপর সেটি console-এ হাতে-কলমে করবেন।** সব code **Python ও Node.js**-এ আছে।

```flow
**place-order** একটি **EventBridge** bus-এ order-এর কথা জানায়
একটি rule একটি **Step Functions** workflow চালু করে: অনুমোদন, টাকা কাটা, আবার চেষ্টা বা বাতিল
**SNS** সবাইকে জানায় যে order-এর টাকা দেওয়া হয়েছে
**SQS** packing queue, এটি পড়ে **pack** function | **SQS** express queue
যে message বারবার ব্যর্থ হয়, তা **dead-letter queue**-তে অপেক্ষা করে
```

লেভেলগুলোর নম্বর ও বিষয় [CLI সংস্করণের](messaging.bn.html) মতোই। দুটিই করলে ভালো অনুশীলন হয়, তবে একটি পরিষ্কার করে অন্যটি শুরু করুন, কারণ দুটিতে একই নাম ব্যবহার করা হয়েছে। প্রতিটি লেভেলের শেষে একটি checklist আছে, তাই সেখানে সহজেই থামতে পারেন।

## Objectives

- [ ] Queue-তে message পাঠানো, নেওয়া, লুকানো ও মোছা
- [ ] Standard ও FIFO queue-এর মধ্যে বেছে নেওয়া
- [ ] একটি message কয়েকটি queue-তে কপি করা, এবং filter করা
- [ ] Lambda দিয়ে batch process করা, এবং খারাপ message আলাদা করা
- [ ] Event-এর ভেতরের তথ্য দেখে তা ঠিক জায়গায় পাঠানো
- [ ] Choice, retry ও মানুষের অনুমোদনসহ একটি workflow বানানো
- [ ] পরীক্ষার প্রশ্নের জন্য সঠিক service বেছে নেওয়া

## লেভেল 0: প্রস্তুতি

### যা যা লাগবে

- শেখার জন্য আলাদা একটি AWS account। যে account-এ আসল system চলে, সেটি কখনো নয়।
- এমন একটি IAM identity, যা SQS, SNS, EventBridge, Step Functions, Lambda, IAM, CloudWatch, S3 ও CloudFormation পরিচালনা করতে পারে। Root user ব্যবহার করবেন না।
- একটি web browser। একটি ধাপে command লাগে। সেটি চালাবেন **AWS CloudShell**-এ, যা console-এর ভেতরের একটি terminal।
- লেভেল 9-এর জন্য zip file বানানোর একটি উপায়

Lambda নতুন লাগছে? আগে [Lambda console ল্যাবটি](lambda-console.bn.html) করুন। এই ল্যাবে messaging বিস্তারিত বোঝানো হয়েছে, আর role ও function-এর অংশ দ্রুত এগিয়েছে।

> যেকোনো code block-এর ওপরের ট্যাব থেকে **আপনার ভাষা বেছে নিন**: Python বা Node.js। শেষ পর্যন্ত সেটিই রাখুন।

> **খরচ:** এই service-গুলোতে request, event ও workflow-এর ধাপের জন্য টাকা লাগে। এই ল্যাবে বড়জোর কয়েকশো লাগে, তাই খরচ খুবই কম। কিছু না ঘটলেও Lambda trigger তার queue দেখতে থাকে, আর সেই দেখাগুলোও request। শেষে অবশ্যই পরিষ্কার করুন, আর আগে একটি AWS Budgets alert বানান।

### ধাপ 0.1: Region বেছে নিন

AWS console-এ sign in করুন, ওপরে ডান দিকের Region menu খুলে **Asia Pacific (Singapore)**, `ap-southeast-1` বেছে নিন।

Screenshot-গুলো 2026 সালের ডিসেম্বরে নেওয়া। AWS প্রায়ই console বদলায়, তাই কোনো বোতাম অন্য জায়গায় থাকতে পারে। ছবি ও লেখায় `111122223333` মানে আপনার account number। **এর জায়গায় নিজেরটি বসান।**

- [ ] আপনি Singapore Region-এ আছেন

## লেভেল 1: একটি queue

**লক্ষ্য:** queue-তে একটি message রাখা, এবং দেখা কেন সেটি নিলেই তা মুছে যায় না।

### তত্ত্ব: Queue কীভাবে কাজ করে

Worker কাজ শেষ না করা পর্যন্ত **Amazon SQS** message রেখে দেয়। Sender ও worker-কে একই সময়ে চলতে হয় না।

```flow
**Receive:** message লুকিয়ে যায়, আর worker একটি receipt handle পায়
Worker সময়মতো শেষ করে: সে message **মুছে দেয়** | Worker crash করে বা বেশি দেরি করে: message **আবার দেখা দেয়**
```

- নেওয়ার পর message যতক্ষণ লুকানো থাকে, সেটি **visibility timeout**। Default 30 সেকেন্ড, সর্বোচ্চ 12 ঘণ্টা।
- **Receipt handle** একটি নির্দিষ্ট delivery-কে বোঝায়। Message মুছতে worker-এর এটি লাগে।
- **Long polling**-এ একটি request খালি হাতে সঙ্গে সঙ্গে না ফিরে 20 সেকেন্ড পর্যন্ত message-এর জন্য অপেক্ষা করতে পারে। এতে request কমে, bill-ও কমে।

Standard queue message পৌঁছে দেয় **অন্তত একবার**। তাই একই message দুইবার এলেও আপনার code-কে তা সামলাতে হবে।

### ধাপ 1.1: Queue তৈরি করুন

1. **SQS**-এ **Create queue** চাপুন। **Standard** রাখুন, আর নাম দিন `dva-lab-packing`।
2. **Receive message wait time**-এ 10 দিন। এতে long polling চালু হয়।

![Queue-এর setting। Wait time 0-এর বেশি মানেই long polling।](images/messaging/queue-settings.webp)

3. বাকি সব যেমন আছে রেখে **Create queue** চাপুন।

> **অনেক পরীক্ষার প্রশ্নের চেয়ে নতুন:** একটি message এখন 1 MiB (1,024 KiB) পর্যন্ত হতে পারে। আগে সীমা ছিল 256 KB। এর চেয়ে বড় data এখনও S3-তেই রাখুন, আর message-এ শুধু তার link দিন।

### ধাপ 1.2: পাঠান ও নিন

1. **Send and receive messages** চাপুন। এই body দিয়ে **Send message** চাপুন:

```json
{"orderId": "o-1", "shipping": "standard"}
```

2. একটু নিচে **Poll for messages** চাপুন। Message-টি আসে, **Receive count** 1।
3. Polling শেষ হওয়া পর্যন্ত 30 সেকেন্ড অপেক্ষা করুন। তারপর আবার **Poll for messages** চাপুন।

![একই message আবার, এবার receive count 2।](images/messaging/receive-again.webp)

কেউ message মোছেনি, তাই visibility timeout শেষ হতেই সেটি ফিরে এসেছে।

### ধাপ 1.3: কাজ শেষ করুন

Message-এ টিক দিয়ে দুইবার **Delete** চাপুন। আরেকবার poll করুন: queue খালি।

- [ ] Receive count বাড়তে দেখেছেন
- [ ] Worker-কে কেন message মুছতে হয় তা ব্যাখ্যা করতে পারেন

> **পরীক্ষার সূত্র:** "messages are processed twice" মানে সাধারণত কাজের চেয়ে visibility timeout ছোট। সেটি বাড়ান, বা কাজ চলার সময় `ChangeMessageVisibility` call করুন।

## লেভেল 2: যখন ক্রম জরুরি

**লক্ষ্য:** দেখা, FIFO queue কীভাবে duplicate বাদ দেয় ও ক্রম ঠিক রাখে।

### তত্ত্ব: FIFO queue

| | Standard | FIFO |
| --- | --- | --- |
| ক্রম | যতটা সম্ভব | একটি **message group**-এর ভেতরে ঠিক থাকে |
| Duplicate | আসতে পারে | 5 মিনিটের জন্য বাদ যায় |
| নাম | যেকোনো | শেষে `.fifo` |

Group-গুলো একে অন্যের ওপর নির্ভর করে না। সবকিছুর জন্য একটি group না রেখে order-এর ID-কে group করুন, নইলে সব কাজ এক লাইনে দাঁড়িয়ে থাকবে।

Queue duplicate চেনে তার **deduplication ID** দিয়ে। **Content-based deduplication** চালু থাকলে সেই ID body থেকে তৈরি হয়। দুটি আসল message দেখতে এক হতে পারলে নিজের ID পাঠান।

### ধাপ 2.1: চারটি পাঠান, তিনটি পান

1. আরেকটি queue তৈরি করুন। **FIFO** বেছে নিন, নাম দিন `dva-lab-steps.fifo`, **Content-based deduplication** চালু করুন, আর **Create queue** চাপুন।
2. **Send and receive messages** চাপুন। এই চারটি body একটি একটি করে পাঠান, প্রতিটির **Message group ID** হবে `order-1`। Console আগের লেখা রেখে দিলে তা বদলে দিন:

```text
order-1 paid
order-1 paid
order-1 packed
order-1 shipped
```

3. **Poll for messages** চাপুন। আসে মাত্র তিনটি। দ্বিতীয় `order-1 paid` SQS গ্রহণ করেছে, কিন্তু আবার জমা রাখেনি।
4. Queue-এর পাতায় ফিরে **Delete** চাপুন।

- [ ] Duplicate-টি বাদ গেছে
- [ ] গতির জন্য group ID কেন জরুরি তা জানেন

> **পরীক্ষার সূত্র:** standard queue-ও এখন message group ID নেয়। সেখানে এটি শুধু group-গুলোর মধ্যে queue ন্যায্যভাবে ভাগ করে। ক্রম ঠিক রাখে না।

## লেভেল 3: একটি message, কয়েকজন পাঠক

**লক্ষ্য:** টাকা দেওয়া প্রতিটি order দুটি queue-তে কপি করা, যার একটিতে যাবে শুধু express order।

### তত্ত্ব: Fan-out

একটি queue-তে দুটি worker থাকলে তারা message **ভাগ করে** নেয়। প্রতিটি system-কে নিজের কপি দিতে একটি **SNS topic**-এ publish করুন, আর প্রতিটি system-এর জন্য একটি queue subscribe করুন। একে বলে **fan-out**।

- **Filter policy** ঠিক করে একজন subscriber কোন message পাবে। Default-এ এটি message-এর **attribute** দেখে, চাইলে body-ও দেখানো যায়।
- **Raw message delivery** queue-তে শুধু আপনার message রাখে। এটি না থাকলে body হয় SNS-এর একটি বড় JSON document, যার ভেতরে আপনার message থাকে লেখা হিসেবে।
- Queue-এর **access policy** অনুমতি না দেওয়া পর্যন্ত সে topic-এর message নেয় না।

### ধাপ 3.1: Topic ও দ্বিতীয় queue তৈরি করুন

1. **SQS**-এ default setting দিয়ে `dva-lab-express` নামে standard queue তৈরি করুন।
2. **SNS**-এ **Topics**, তারপর **Create topic** চাপুন। **Standard** বেছে নিন, নাম দিন `dva-lab-paid-orders`, আর **Create topic** চাপুন।

### ধাপ 3.2: দুটি queue-ই subscribe করুন

1. Topic-এর পাতায় **Create subscription** চাপুন। Protocol **Amazon SQS** ও endpoint `dva-lab-packing` বেছে নিন। **Enable raw message delivery**-তে টিক দিয়ে **Create subscription** চাপুন।
2. `dva-lab-express`-এর জন্য দ্বিতীয় subscription তৈরি করুন, এবারও raw message delivery সহ। **Subscription filter policy** খুলে চালু করুন, **Message attributes** রাখুন, আর এটি দিন:

```json
{
  "shipping": ["express"]
}
```

![Express queue শুধু সেই message পায়, যার shipping attribute express।](images/messaging/subscription-filter.webp)

3. **Create subscription** চাপুন। Status সঙ্গে সঙ্গেই **Confirmed**।

### ধাপ 3.3: যে permission আপনি লেখেননি তা খুঁজুন

SQS-এ `dva-lab-express` খুলে **Access policy** দেখুন। সেখানে একটি statement আছে, যা `sns.amazonaws.com`-কে message পাঠাতে দেয়, তবে শুধু আপনার topic থেকে। **SNS console আপনার হয়ে এটি লিখে দিয়েছে।**

CLI, SDK বা template তা করে না। তখন message হারিয়ে যায়: SNS সেটি নেয়, queue ফিরিয়ে দেয়, আর কেউ আপনাকে error দেখায় না। পরে policy যোগ করলেও সেই message ফেরে না।

### ধাপ 3.4: দুটি order publish করুন

1. Topic-এর পাতায় **Publish message** চাপুন। এই body দিন:

```json
{"orderId": "o-2", "shipping": "express"}
```

2. **Message attributes**-এ type **String**, নাম `shipping` ও value `express` যোগ করুন। **Publish message** চাপুন।
3. দ্বিতীয় একটি message publish করুন। Body-তে থাকবে `o-3` ও `standard`, আর attribute-এ `standard`।
4. `dva-lab-express` poll করুন। সেখানে শুধু `o-2` আছে। Packing queue আপাতত ছোঁবেন না। সেখানে দুটি order-ই আছে।

- [ ] Express queue-তে শুধু express order আছে
- [ ] Subscribe করা queue খালি থাকার দুটি কারণ জানেন: তার policy ও filter

## লেভেল 4: খারাপ message সামলানো worker

**লক্ষ্য:** Lambda দিয়ে order process করা, এবং একটি খারাপ message যেন বাকিগুলোকে না আটকায় তা নিশ্চিত করা।

### তত্ত্ব: Batch, ব্যর্থতা ও dead-letter queue

SQS-এর জন্য Lambda **trigger** হলো একটি **event source mapping**। Lambda function-এর role ব্যবহার করে **আপনার হয়ে** queue পড়ে, আর message-গুলো batch ধরে function-কে দেয়। Function সফল হলে Lambda সেগুলো মুছে দেয়।

| আপনার function | যা ঘটে |
| --- | --- |
| Error তোলে | **পুরো batch** ফিরে আসে, ভালো order-ও আবার প্যাক হয় |
| Error লুকায় | খারাপ message মুছে যায়, আপনি জানতেও পারেন না |
| ব্যর্থ ID-গুলো `batchItemFailures`-এ ফেরত দেয় | শুধু সেই message-গুলো ফিরে আসে |

যে message বেশিবার নেওয়া হয়েছে, তা **dead-letter queue**-তে জমা হয়। সীমা ঠিক করে `maxReceiveCount`।

### ধাপ 4.1: Dead-letter queue তৈরি করুন

1. **SQS**-এ `dva-lab-packing-dlq` নামে standard queue তৈরি করুন। **Message retention period** দিন 14 দিন।
2. `dva-lab-packing` খুলে **Edit** চাপুন। **Visibility timeout** দিন 60 সেকেন্ড।
3. **Dead-letter queue**-এর নিচে **Enabled** বেছে নিন। `dva-lab-packing-dlq` বেছে নিন, আর **Maximum receives**-এ 2 দিন। **Save** চাপুন।

- AWS-এর পরামর্শ, visibility timeout function-এর timeout-এর অন্তত **ছয় গুণ** হোক। এখানে function-এর timeout হবে 10 সেকেন্ড।
- 2 দিলে ফল তাড়াতাড়ি দেখা যায়। আসল system-এর জন্য AWS অন্তত 5 দিতে বলে।
- Standard queue-এর message সরানো হলেও তার পুরোনো তারিখই থাকে। তাই dead-letter queue-কে প্রথম queue-এর চেয়ে বেশি দিন message রাখতে হবে।

### ধাপ 4.2: Role ও function তৈরি করুন

1. **IAM**-এ **Lambda** service-এর জন্য একটি role তৈরি করুন। `AWSLambdaBasicExecutionRole` policy যোগ করুন, আর নাম দিন `dva-lab-pack-role`।
2. Role খুলে **Add permissions**, তারপর **Create inline policy**, তারপর **JSON** চাপুন। এটি দিন, আর নাম দিন `read-queue`:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["sqs:ReceiveMessage", "sqs:DeleteMessage", "sqs:GetQueueAttributes"],
      "Resource": "arn:aws:sqs:ap-southeast-1:111122223333:dva-lab-packing"
    }
  ]
}
```

::: python
3. **Lambda**-তে **Python 3.13** দিয়ে `dva-lab-pack` function তৈরি করুন। **Custom execution role** চালু করে `dva-lab-pack-role` বেছে নিন।
4. Code-এর জায়গায় এটি দিন, আর **Deploy** চাপুন:

```python
import json


def pack(order):
    print(f"packed {order['orderId']} ({order['shipping']})")


def lambda_handler(event, context):
    failures = []
    for message in event["Records"]:
        try:
            pack(json.loads(message["body"]))
        except Exception as error:
            print(f"failed {message['messageId']}: {error!r}")
            failures.append({"itemIdentifier": message["messageId"]})
    return {"batchItemFailures": failures}
```
:::

::: node
3. **Lambda**-তে **Node.js 24.x** দিয়ে `dva-lab-pack` function তৈরি করুন। **Custom execution role** চালু করে `dva-lab-pack-role` বেছে নিন।
4. Code-এর জায়গায় এটি দিন, আর **Deploy** চাপুন:

```javascript
const pack = (order) => {
  if (!order.orderId) throw new Error("the order has no orderId");
  console.log(`packed ${order.orderId} (${order.shipping})`);
};

export const handler = async ({ Records }) => {
  const batchItemFailures = [];
  for (const { messageId, body } of Records) {
    try {
      pack(JSON.parse(body));
    } catch (error) {
      console.log(`failed ${messageId}: ${error.message}`);
      batchItemFailures.push({ itemIdentifier: messageId });
    }
  }
  return { batchItemFailures };
};
```
:::

5. **Configuration**-এর **General configuration**-এ timeout দিন 10 সেকেন্ড।

আপনার code নিজে কখনো message নেয় না বা মোছে না, তবু role-এর সেই permission লাগে। ওই role দিয়ে কাজটি করে Lambda।

### ধাপ 4.3: Trigger যোগ করুন

1. Function-এর পাতার ওপরে **Function overview** খুলে **Add trigger** চাপুন। **SQS** ও `dva-lab-packing` queue বেছে নিন।
2. **Provisioned mode** ও **Enable EventCount metrics** বন্ধ রাখুন, কারণ দুটিতেই বাড়তি খরচ।
3. **Maximum concurrency** দিন 2, আর **Report batch item failures**-এ টিক দিন। **Add** চাপুন।

![Maximum concurrency function-এর পেছনের ধীর system-কে রক্ষা করে। টিকটি আংশিক ব্যর্থতা চালু করে।](images/messaging/trigger-settings.webp)

### ধাপ 4.4: ভালো ও খারাপ message পাঠান

1. `dva-lab-packing` খুলে **Send and receive messages** চাপুন, আর এই তিনটি body একটি একটি করে পাঠান:

```text
{"orderId": "o-4", "shipping": "standard"}
{"note": "this is not an order"}
{"orderId": "o-5", "shipping": "express"}
```

2. তিন মিনিট অপেক্ষা করুন। Function-এর পাতায় **Monitor**, তারপর **View CloudWatch logs** চাপুন, আর সবচেয়ে নতুন log stream খুলুন।

ভালো order-গুলো একবার করে প্যাক হয়েছে, লেভেল 3-এর `o-2` ও `o-3`-ও তার মধ্যে আছে। খারাপ message **দুইবার** ব্যর্থ হয়েছে। তারপর সেটি `dva-lab-packing-dlq`-তে গেছে, সেখানে poll করে দেখতে পারেন। একবারই poll করুন, বা দুই poll-এর মাঝে 30 সেকেন্ড অপেক্ষা করুন।

### ধাপ 4.5: ঠিক করার পর ফেরত পাঠান

ব্যর্থতার কারণ ঠিক করার পর message-গুলো আগের queue-তে ফেরত পাঠানো যায়। একে বলে **redrive**।

1. `dva-lab-packing-dlq` খুলে **Start DLQ redrive** চাপুন। **Redrive to source queue(s)** রাখুন।

![কোন message কোথা থেকে এসেছে, SQS তা মনে রাখে।](images/messaging/redrive.webp)

2. **DLQ redrive** চাপুন, আর তিন মিনিট অপেক্ষা করুন।

আপনি কিছুই ঠিক করেননি, তাই message আরও দুইবার ব্যর্থ হয়ে dead-letter queue-তে ফিরে যায়। Log-এ তার message ID এবার নতুন। সেই queue খালি করতে সেখানে **Purge** চাপুন।

- [ ] ভালো order-গুলো প্যাক হয়েছে, সরানো হয়েছে শুধু খারাপ message
- [ ] খালি `batchItemFailures` list-এর মানে বলতে পারেন

> **পরীক্ষার সূত্র:** খালি list মানে **সবকিছু** সফল। FIFO queue-এর বেলায় প্রথম ব্যর্থতাতেই থামুন, আর সেই message ও তার পরের সবগুলো ফেরত দিন, নইলে ক্রম নষ্ট হবে।

## লেভেল 5: ভেতরের তথ্য দেখে event পাঠানো

**লক্ষ্য:** কে শুনছে তা না জেনেই জানিয়ে দেওয়া যে একটি order এসেছে।

### তত্ত্ব: Bus, rule ও pattern

SNS পাঠায় subscriber-এর একটি তালিকায়। **EventBridge** প্রতিটি event-এর ভেতরে দেখে, আর যে **rule** মেলে তার প্রতিটিতে পাঠায়। এটি AWS service ও partner-দের event-ও নেয়।

**Event pattern**-এ শুধু আপনার দরকারি field-গুলো থাকে। Value সবসময় একটি list-এ থাকে, যার মানে "এর যেকোনো একটি", আর আলাদা field-গুলোর **সবকটি** মিলতে হয়। কোনো rule-এর সঙ্গে না মিললে event-টি কোনো চিহ্ন না রেখেই হারিয়ে যায়।

2026 সালের সেপ্টেম্বরে AWS দ্বিতীয় এক ধরনের event bus এনেছে:

| Console-এর নাম | কীভাবে কাজ করে |
| --- | --- |
| **Custom event bus - classic** | Rule event-কে target-এ পাঠায়। পরীক্ষার guide, CLI-এর `aws events` command ও `AWS::Events::EventBus` এই bus-এর কথাই বলে। |
| **Custom event bus (recommended)** | Rule-এর বদলে subscriber থাকে। এটি event জমা রাখতে, ক্রম ঠিক রেখে পাঠাতে ও organisation-এর মধ্যে share করতে পারে। |

এই ল্যাবে **classic** ব্যবহার করা হয়েছে। এটি ঠিক আগের মতোই কাজ করে।

### ধাপ 5.1: একটি classic bus তৈরি করুন

1. **SQS**-এ `dva-lab-audit` নামে standard queue তৈরি করুন। এতে প্রতিটি event-এর একটি কপি থাকবে, যাতে একটি খুলে দেখতে পারেন।
2. **EventBridge**-এ **Event buses**, তারপর **Create** চাপুন।
3. **Custom event bus - classic** বেছে নিন। **শুরুতে নতুন ধরনটি select করা থাকে**, তাই এটি বাদ দেবেন না। নাম দিন `dva-lab-shop`, আর **Create** চাপুন।

![Classic বেছে নিন। নতুন ধরনে কোনো rule নেই।](images/messaging/bus-classic.webp)

### ধাপ 5.2: Rule তৈরি করুন, আগে পরীক্ষা করুন

1. Bus-এর পাতায় **Create rule**, তারপর **Advanced builder** চাপুন। নাম দিন `dva-lab-orders`, আর **Next** চাপুন।
2. **Event source**-এ **Other** বেছে নিন। **Sample event** খুলে **Enter my own** বেছে নিন। বাক্সে আগে থেকেই একটি উদাহরণ থাকে। **আগে সেটি মুছুন**, তারপর এটি দিন:

```json
{
  "id": "1",
  "account": "123456789012",
  "region": "ap-southeast-1",
  "time": "2026-01-01T00:00:00Z",
  "resources": [],
  "source": "dva.shop",
  "detail-type": "OrderPlaced",
  "detail": { "orderId": "o-6", "totalCents": 0 }
}
```

3. **Event pattern**-এ **Custom pattern (JSON editor)** রাখুন, আর এটি দিন:

```json
{
  "source": ["dva.shop"],
  "detail-type": ["OrderPlaced"],
  "detail": { "totalCents": [{ "numeric": [">", 0] }] }
}
```

4. **Test pattern** চাপুন। Sample মেলে না, কারণ এর total 0।

![ঠিক উত্তর: 0 cent-এর order সামনে পাঠানো হয় না।](images/messaging/pattern-test.webp)

5. **Next** চাপুন। Target হিসেবে **SQS queue** ও `dva-lab-audit` queue বেছে নিন। **Use execution role**-এর টিক তুলে দিন।

![Console queue-এর access policy-ও লিখে দেয়, যাতে rule সেখানে পাঠাতে পারে।](images/messaging/rule-target.webp)

6. **Skip to Review and create**, তারপর **Create rule** চাপুন।

> **এরপর IAM-এ একবার দেখুন।** আমাদের পরীক্ষায় টিক না থাকলেও console `EventBridge-Rules-PowerUser-ap-southeast-1` নামে একটি role তৈরি করেছিল। এতে `PowerUserAccess` আছে, যা একটি queue-এর জন্য দরকারের চেয়ে অনেক বেশি। Clean up-এ এটি মুছে ফেলা হয়। আসল system-এ template ও সীমিত permission দিয়ে rule তৈরি করুন।

### ধাপ 5.3: Code থেকে publish করুন

1. IAM-এ **Lambda**-র জন্য `dva-lab-place-order-role` নামে role তৈরি করুন। সঙ্গে দিন `AWSLambdaBasicExecutionRole` আর `put-events` নামে এই inline policy:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "events:PutEvents",
      "Resource": "arn:aws:events:ap-southeast-1:111122223333:event-bus/dva-lab-shop"
    }
  ]
}
```

::: python
2. **Python 3.13** ও ওই role দিয়ে `dva-lab-place-order` function তৈরি করুন। এই code দিয়ে **Deploy** চাপুন:

```python
import json
import os

import boto3

events = boto3.client("events")


def lambda_handler(event, context):
    orders = event["orders"]
    reply = events.put_events(
        Entries=[
            {
                "EventBusName": os.environ["BUS"],
                "Source": "dva.shop",
                "DetailType": "OrderPlaced",
                "Detail": json.dumps(order),
            }
            for order in orders
        ]
    )
    failed = [order["orderId"] for order, entry in zip(orders, reply["Entries"]) if "ErrorCode" in entry]
    return {"sent": len(orders) - len(failed), "failed": failed}
```
:::

::: node
2. **Node.js 24.x** ও ওই role দিয়ে `dva-lab-place-order` function তৈরি করুন। এই code দিয়ে **Deploy** চাপুন:

```javascript
import { EventBridgeClient, PutEventsCommand } from "@aws-sdk/client-eventbridge";

const events = new EventBridgeClient();

export const handler = async ({ orders }) => {
  const { Entries } = await events.send(
    new PutEventsCommand({
      Entries: orders.map((order) => ({
        EventBusName: process.env.BUS,
        Source: "dva.shop",
        DetailType: "OrderPlaced",
        Detail: JSON.stringify(order),
      })),
    }),
  );
  const failed = orders.filter((_, i) => Entries[i].ErrorCode).map(({ orderId }) => orderId);
  return { sent: orders.length - failed.length, failed };
};
```
:::

3. **Configuration**-এর **Environment variables**-এ `BUS` যোগ করুন, value `dva-lab-shop`। Timeout দিন 10 সেকেন্ড।
4. **Test** tab-এ এই event দিয়ে চালান:

```json
{
  "orders": [
    {"orderId": "o-7", "totalCents": 4500, "shipping": "standard"},
    {"orderId": "o-8", "totalCents": 0, "shipping": "standard"}
  ]
}
```

5. `dva-lab-audit` poll করে message-টি খুলুন।

দুটি event-ই পাঠানো হয়েছে, কিন্তু queue-তে পৌঁছেছে শুধু `o-7`। EventBridge order-টিকে একটি **envelope**-এ ভরেছে, যাতে `source`, `detail-type`, `time` ইত্যাদি আছে। আপনার data আছে `detail`-এ।

Code-টি আবার দেখুন। **কিছু entry ব্যর্থ হলেও** `PutEvents` **200 ফেরত দিতে পারে**, তাই function প্রতিটি entry-তে `ErrorCode` আছে কি না দেখে। একটি request-এ সর্বোচ্চ 10টি entry থাকে।

- [ ] শুধু মিলে যাওয়া event-টিই এসেছে
- [ ] 200 পাওয়ার পরও `PutEvents` কেন যাচাই করতে হয় তা জানেন

> **পরীক্ষার সূত্র:** EventBridge একটি target-এ **24 ঘণ্টা** পর্যন্ত আবার চেষ্টা করে, তারপর event ফেলে দেয়, যদি না target-এর dead-letter queue থাকে। Bug ঠিক করার পর পুরোনো event আবার চালাতে **archive** ও **replay** ব্যবহার করুন।

## লেভেল 6: Retry-সহ workflow

**লক্ষ্য:** কয়েক ধাপে card থেকে টাকা কাটা, retry রাখা, আর ব্যর্থ হলে সুন্দরভাবে শেষ করা।

### তত্ত্ব: State machine

এটি একটি function-এও লেখা যেত, কিন্তু তখন অপেক্ষা করা, চেষ্টার সংখ্যা গোনা আর কতদূর হয়েছে মনে রাখা, সবই আপনার code-কে করতে হতো। **Step Functions** সেটি আপনার হয়ে করে। ধাপগুলোর বর্ণনা হলো **state machine**, আর একবার চালানো হলো একটি **execution**।

- **`Retry`** ব্যর্থ ধাপ আবার চেষ্টা করে, প্রতিবার আরও বেশি বিরতি দিয়ে।
- মিলে যাওয়া retry না থাকলে বা retry শেষ হয়ে গেলে **`Catch`** অন্য পথে নিয়ে যায়।
- **`{% … %}`**-এর ভেতরে থাকে **JSONata** expression। পুরোনো workflow-তে এর বদলে JSONPath থাকে, `InputPath` ও `ResultPath`-এর মতো field-সহ।

| | Standard | Express |
| --- | --- | --- |
| সবচেয়ে লম্বা run | 1 বছর | 5 মিনিট |
| প্রতিটি ধাপ চলে | ঠিক একবার, আপনার retry বাদে | Asynchronous হলে অন্তত একবার, synchronous হলে বড়জোর একবার |
| Callback-এর জন্য অপেক্ষা করতে পারে | হ্যাঁ | না |
| যার জন্য টাকা দেন | State transition | Run, সময় ও memory |

পরে type বদলানো যায় না। এই workflow-এর জন্য **Standard** মানানসই, কারণ এটি card থেকে টাকা কাটে ও মানুষের জন্য অপেক্ষা করে।

### ধাপ 6.1: Charge function তৈরি করুন

এটি payment provider-এর জায়গায় কাজ করে, আর চাইলে দুইভাবে ব্যর্থ হয়।

1. IAM-এ **Lambda**-র জন্য `dva-lab-charge-role` নামে role তৈরি করুন, সঙ্গে শুধু `AWSLambdaBasicExecutionRole`।

::: python
2. **Python 3.13** ও ওই role দিয়ে `dva-lab-charge` function তৈরি করুন। এই code দিয়ে **Deploy** চাপুন:

```python
class CardDeclined(Exception):
    pass


class BankBusy(Exception):
    pass


def lambda_handler(event, context):
    order, attempt = event["order"], event["attempt"]
    if order.get("card") == "declined":
        raise CardDeclined("the bank refused the card")
    if order.get("card") == "busy" and attempt < 2:
        raise BankBusy(f"no answer on attempt {attempt + 1}")
    print(f"charged {order['totalCents']} cents for {order['orderId']}")
    return {"paymentId": f"pay-{order['orderId']}"}
```

Step Functions error-এর নাম হিসেবে **exception class-এর নাম** ব্যবহার করে।
:::

::: node
2. **Node.js 24.x** ও ওই role দিয়ে `dva-lab-charge` function তৈরি করুন। এই code দিয়ে **Deploy** চাপুন:

```javascript
class PaymentError extends Error {
  constructor(name, message) {
    super(message);
    this.name = name;
  }
}

export const handler = async ({ order, attempt }) => {
  if (order.card === "declined") throw new PaymentError("CardDeclined", "the bank refused the card");
  if (order.card === "busy" && attempt < 2) {
    throw new PaymentError("BankBusy", `no answer on attempt ${attempt + 1}`);
  }
  console.log(`charged ${order.totalCents} cents for ${order.orderId}`);
  return { paymentId: `pay-${order.orderId}` };
};
```

Step Functions error-এর `name` ব্যবহার করে। সাধারণ `Error`-এর নাম সবসময় `Error`-ই থাকত, তাই নামটি নিজে দিন।
:::

3. **SQS**-এ `dva-lab-approvals` নামে standard queue তৈরি করুন। লেভেল 7-এ এটি লাগবে।

### ধাপ 6.2: Workflow-এর জন্য role তৈরি করুন

IAM-এ **Step Functions** service-এর জন্য একটি role তৈরি করুন, নাম দিন `dva-lab-workflow-role`। Console যদি Lambda-র জন্য কোনো managed policy যোগ করে, পরে সেটি সরিয়ে দিন। `run-steps` নামে এই inline policy যোগ করুন:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    { "Effect": "Allow", "Action": "lambda:InvokeFunction", "Resource": "arn:aws:lambda:ap-southeast-1:111122223333:function:dva-lab-charge" },
    { "Effect": "Allow", "Action": "sqs:SendMessage", "Resource": "arn:aws:sqs:ap-southeast-1:111122223333:dva-lab-approvals" },
    { "Effect": "Allow", "Action": "sns:Publish", "Resource": "arn:aws:sns:ap-southeast-1:111122223333:dva-lab-paid-orders" }
  ]
}
```

### ধাপ 6.3: State machine তৈরি করুন

1. **Step Functions**-এ **State machines**, তারপর **Create state machine** চাপুন। **Create from blank** ও **Standard** রাখুন, নাম দিন `dva-lab-order`, আর **Continue** চাপুন।
2. ওপরে **Code** চাপুন। সবকিছু মুছে এটি দিন, আর `111122223333` লেখা তিন জায়গায় আপনার account number বসান:

```json
{
  "Comment": "DVA lab - approve and charge an order",
  "QueryLanguage": "JSONata",
  "StartAt": "ReadOrder",
  "States": {
    "ReadOrder": {
      "Type": "Pass",
      "Assign": { "order": "{% $states.input.detail %}" },
      "Next": "IsLarge"
    },
    "IsLarge": {
      "Type": "Choice",
      "Choices": [
        { "Condition": "{% $order.totalCents >= 50000 %}", "Next": "AskForApproval" }
      ],
      "Default": "ChargeCard"
    },
    "AskForApproval": {
      "Type": "Task",
      "Resource": "arn:aws:states:::sqs:sendMessage.waitForTaskToken",
      "Arguments": {
        "QueueUrl": "https://sqs.ap-southeast-1.amazonaws.com/111122223333/dva-lab-approvals",
        "MessageBody": {
          "orderId": "{% $order.orderId %}",
          "totalCents": "{% $order.totalCents %}",
          "token": "{% $states.context.Task.Token %}"
        }
      },
      "TimeoutSeconds": 3600,
      "Catch": [
        {
          "ErrorEquals": ["States.ALL"],
          "Assign": { "reason": "{% $states.errorOutput.Error %}" },
          "Next": "Cancelled"
        }
      ],
      "Next": "ChargeCard"
    },
    "ChargeCard": {
      "Type": "Task",
      "Resource": "arn:aws:states:::lambda:invoke",
      "Arguments": {
        "FunctionName": "arn:aws:lambda:ap-southeast-1:111122223333:function:dva-lab-charge",
        "Payload": {
          "order": "{% $order %}",
          "attempt": "{% $states.context.State.RetryCount %}"
        }
      },
      "Assign": { "paymentId": "{% $states.result.Payload.paymentId %}" },
      "Retry": [
        {
          "ErrorEquals": [
            "BankBusy",
            "Lambda.ServiceException",
            "Lambda.AWSLambdaException",
            "Lambda.SdkClientException",
            "Lambda.TooManyRequestsException"
          ],
          "IntervalSeconds": 1,
          "BackoffRate": 2,
          "MaxAttempts": 3,
          "JitterStrategy": "FULL"
        }
      ],
      "Catch": [
        {
          "ErrorEquals": ["States.ALL"],
          "Assign": { "reason": "{% $states.errorOutput.Error %}" },
          "Next": "Cancelled"
        }
      ],
      "Next": "AnnouncePayment"
    },
    "AnnouncePayment": {
      "Type": "Task",
      "Resource": "arn:aws:states:::sns:publish",
      "Arguments": {
        "TopicArn": "arn:aws:sns:ap-southeast-1:111122223333:dva-lab-paid-orders",
        "Message": "{% $string($order) %}",
        "MessageAttributes": {
          "shipping": { "DataType": "String", "StringValue": "{% $order.shipping %}" }
        }
      },
      "Output": { "orderId": "{% $order.orderId %}", "paymentId": "{% $paymentId %}" },
      "End": true
    },
    "Cancelled": {
      "Type": "Fail",
      "Error": "OrderCancelled",
      "Cause": "{% $reason %}"
    }
  }
}
```

3. একই workflow আঁকা অবস্থায় দেখতে **Design** চাপুন।

![বড় order অনুমোদনের জন্য অপেক্ষা করে। Card প্রত্যাখ্যাত হলে Cancelled-এ শেষ হয়।](images/messaging/workflow-graph.webp)

4. **Config** চাপুন। **Permissions**-এ **Customize**, তারপর **Use existing role** চাপুন, আর `dva-lab-workflow-role` select করুন। **Save** চাপুন।

![Automatic permissions দিলে workflow বেশিরভাগ AWS service-এ access পেত।](images/messaging/workflow-role.webp)

5. **Create** চাপুন।

- একটি state যা পেয়েছে তা `$states.input`, আর task যা ফেরত দিয়েছে তা `$states.result`। **`Assign`** একটি মান পরের সব state-এর জন্য রেখে দেয়।
- `CardDeclined` আমরা কখনো retry করি না, কারণ উত্তর বদলাবে না।
- `JitterStrategy` সীমার মধ্যে এলোমেলো একটি বিরতি বেছে নেয়, যাতে অনেক workflow একই মুহূর্তে আবার চেষ্টা না করে।
- **দুটি task-এ কোনো code লাগে না।** Step Functions নিজেই SQS-এ পাঠায় ও SNS-এ publish করে।

### ধাপ 6.4: তিনটি order চালান

**Execute** চাপুন, input দিন, আর **Start execution** চাপুন। প্রতিটি লাইনের জন্য একবার করে করুন:

```text
{"detail": {"orderId": "o-10", "totalCents": 4500, "shipping": "express"}}
{"detail": {"orderId": "o-11", "totalCents": 4500, "shipping": "standard", "card": "declined"}}
{"detail": {"orderId": "o-12", "totalCents": 4500, "shipping": "standard", "card": "busy"}}
```

- `o-10` সফল হয় ও payment ID ফেরত দেয়।
- `o-11` শেষ হয় **Failed** হয়ে, cause `CardDeclined`। Workflow আপনার পরিকল্পনামতোই শেষ হয়েছে।
- `o-12`-ও সফল হয়, দুইবার ব্যর্থ হওয়ার পর। এর graph-এ **ChargeCard** চেপে **Retry** খুলুন।

![একটি ধাপ বেছে নিলে তার input, output, retry ও event দেখা যায়।](images/messaging/run-step.webp)

> **Retry-তে দুইবার টাকা কাটা যেতে পারে।** ব্যাংক টাকা নিয়েছে কিন্তু উত্তর হারিয়ে গেছে, এমন হলে retry আবার চাইবে। আমাদের payment ID আসে order ID থেকে, তাই আসল provider এটিকে **idempotency key** হিসেবে ব্যবহার করে দ্বিতীয়বার টাকা কাটা আটকাতে পারত।

- [ ] তিনটি run-ই বর্ণনামতো শেষ হয়েছে
- [ ] কখন `Retry` আর কখন `Catch` ব্যবহার করতে হয় তা বলতে পারেন

## লেভেল 7: মানুষের জন্য অপেক্ষা

**লক্ষ্য:** কেউ বড় order অনুমোদন না করা পর্যন্ত workflow থামিয়ে রাখা।

### তত্ত্ব: Task token

যে ধাপের resource `.waitForTaskToken` দিয়ে শেষ হয়, সেটি একটি **task token** পাঠিয়ে অপেক্ষা করে। অপেক্ষার সময় workflow কোনো computing সময় খরচ করে না। কেউ `SendTaskSuccess` বা `SendTaskFailure` দিয়ে token ফেরত দিলে এটি এগোয়।

| শেষ অংশ | Step Functions কখন এগোয় |
| --- | --- |
| কিছু নেই | Service request গ্রহণ করলে |
| `.sync` | AWS-এর একটি job শেষ হলে |
| `.waitForTaskToken` | কেউ token ফেরত দিলে |

### ধাপ 7.1: একটি বড় order শুরু করুন

এই input দিয়ে একটি execution শুরু করুন:

```json
{"detail": {"orderId": "o-13", "totalCents": 90000, "shipping": "express"}}
```

![নীল মানে চলছে। Run-টি এক ঘণ্টা পর্যন্ত অপেক্ষা করে।](images/messaging/run-waiting.webp)

### ধাপ 7.2: অনুমোদন দিন

1. `dva-lab-approvals` poll করে message খুলুন, আর `token`-এর লম্বা value কপি করুন, উদ্ধৃতি চিহ্ন ছাড়া।
2. **CloudShell** খুলে এটি চালান। Command অপেক্ষা করলে token paste করে Enter চাপুন:

```bash
read -r TOKEN
```

আপনার অনুমোদন পাঠান:

```bash
aws stepfunctions send-task-success --task-token "$TOKEN" --task-output '{"approved": true}'
```

3. Execution-এ ফিরে যান। Card থেকে টাকা কাটা হয়, আর run সফল হয়। Queue থেকে message-টি মুছুন।

### ধাপ 7.3: একটি ফিরিয়ে দিন

একই input `o-14` দিয়ে আবার শুরু করুন। নতুন token কপি করে এটি চালান:

```bash
read -r TOKEN
```

আপনার প্রত্যাখ্যান পাঠান:

```bash
aws stepfunctions send-task-failure --task-token "$TOKEN" --error Rejected --cause "Refused by a person"
```

Run শেষ হয় **Cancelled**-এ, cause `Rejected`। কেউ উত্তর না দিলে task `States.Timeout` দিয়ে শেষ হয়, আর একই `Catch` order বাতিল করে। এই message-টিও মুছুন।

আসল system-এ message থেকে একটি email বা দুটি বোতামওয়ালা একটি পাতা তৈরি হতো। Token-কে password-এর মতো রাখুন, কারণ যার কাছে এটি আছে আর যে Step Functions call করতে পারে, সে-ই উত্তর দিতে পারে।

- [ ] একটি order অনুমোদন পেয়েছে আর একটি ফেরত গেছে
- [ ] Task-এর timeout কেন আছে তা জানেন

> **পরীক্ষার সূত্র:** "wait for human approval" বা "wait for an external system" মানে **Standard** workflow-তে `.waitForTaskToken`।

## লেভেল 8: সব জোড়া লাগান

**লক্ষ্য:** প্রতিটি event দিয়ে workflow চালু করা, আর message ব্যর্থ হলে জানতে পারা।

### তত্ত্ব: Loose coupling

আপনার কোনো function অন্যটির কথা জানে না। প্রত্যেকে শুধু তার পাশের bus, topic বা queue চেনে। Sender না বদলে নতুন পাঠক যোগ করা যায়।

| বেছে নিন | যখন |
| --- | --- |
| SQS | একটি worker প্রস্তুত না হওয়া পর্যন্ত কাজকে নিরাপদে অপেক্ষা করতে হবে |
| SNS | অনেকের একই message একসঙ্গে দরকার |
| EventBridge | নিয়ম নির্ভর করে ভেতরের তথ্যের ওপর, বা event আসে AWS service বা partner থেকে |
| Step Functions | কয়েকটি ধাপে ক্রম, retry, choice বা অপেক্ষা দরকার |

### ধাপ 8.1: Rule থেকে workflow চালু করুন

1. IAM-এ **Custom trust policy** ধরনের trusted entity ও এই policy দিয়ে একটি role তৈরি করুন। নাম দিন `dva-lab-start-role`:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": { "Service": "events.amazonaws.com" },
      "Action": "sts:AssumeRole"
    }
  ]
}
```

2. `start-workflow` নামে এই inline policy যোগ করুন:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "states:StartExecution",
      "Resource": "arn:aws:states:ap-southeast-1:111122223333:stateMachine:dva-lab-order"
    }
  ]
}
```

3. EventBridge-এ `dva-lab-shop` bus, তারপর `dva-lab-orders` rule খুলুন। **Targets** tab-এ **Edit**, তারপর **Add another target** চাপুন।
4. **Step Functions state machine** ও `dva-lab-order` বেছে নিন। **Permissions**-এ **Customize** থাকলে সেটি চাপুন, আর আগে বানানো `dva-lab-start-role` ব্যবহার করুন। Rule সেভ করুন।
5. এই event দিয়ে `dva-lab-place-order` test করুন:

```json
{
  "orders": [
    {"orderId": "o-20", "totalCents": 2500, "shipping": "express"},
    {"orderId": "o-21", "totalCents": 3500, "shipping": "standard", "card": "declined"}
  ]
}
```

6. আধ মিনিট পর state machine খুলুন। একটি run সফল, একটি ব্যর্থ। `dva-lab-pack`-এর log-এ আছে শুধু `o-20`।

এটি EventBridge, Step Functions, SNS, SQS ও Lambda পার হয়ে এসেছে।

### ধাপ 8.2: Dead-letter queue-তে alarm বসান

কেউ না দেখলে dead-letter queue কোনো কাজে আসে না।

1. **CloudWatch**-এ **Alarms**, তারপর **Create alarm**, তারপর **Select metric** চাপুন। **SQS**, তারপর **Queue Metrics** বেছে `dva-lab-packing-dlq`-এর `ApproximateNumberOfMessagesVisible`-এ টিক দিন।
2. Statistic দিন **Maximum**, period 1 মিনিট। মান 0-এর **চেয়ে বেশি** হলে alarm বাজবে।
3. Notification সরিয়ে দিন, নাম দিন `dva-lab-packing-dlq`, আর alarm তৈরি করুন। আসল system-এ এমন একটি SNS topic দিন, যা email পাঠায়।

আরও দুটি metric নজরে রাখুন:

- Worker কুলিয়ে উঠতে না পারলে **`ApproximateAgeOfOldestMessage`** বাড়ে। Message-এর সংখ্যার চেয়ে এটি প্রায়ই বেশি কিছু জানায়।
- State machine-এর **`ExecutionsFailed`**। মনে রাখুন, এখানে card প্রত্যাখ্যাত হওয়াও ব্যর্থতা হিসেবে গোনা হয়।

- [ ] একটি event পুরো system ঘুরে এসেছে
- [ ] টেবিলটি নিজের ভাষায় ব্যাখ্যা করতে পারেন

## লেভেল 9: একটি template থেকে আবার বানান

**লক্ষ্য:** পুরো system একটি file-এ লেখা।

### তত্ত্ব: SAM আপনার হয়ে যা যোগ করে

**AWS SAM** হলো serverless system-এর CloudFormation template ছোট করে লেখার উপায়। Stack তৈরির সময় CloudFormation একে পূর্ণ রূপ দেয়।

- `SQS` event যোগ করে trigger **ও** queue-এর permission।
- `EventBridgeRule` event যোগ করে rule **ও** workflow চালু করার role।
- SNS-এর জন্য queue policy SAM এখানে লেখে না, কারণ subscription একটি আলাদা resource। এটি ভুলে গেলে message চুপচাপ হারায়, লেভেল 3-এ যেমন পড়েছেন।
- `DefinitionSubstitutions` workflow file-এর `${…}` চিহ্নগুলোর জায়গায় মান বসায়।

### ধাপ 9.1: File-গুলো প্রস্তুত করুন

::: python
আপনার computer-এ ধাপ 4.2, 6.1 ও 5.3-এর code দিয়ে `pack.zip`, `charge.zip` ও `place_order.zip` বানান। প্রতিটিতে `lambda_function.py` নামে একটি file থাকবে, zip-এর একেবারে ওপরে, কোনো folder-এর ভেতরে নয়।
:::

::: node
আপনার computer-এ ধাপ 4.2, 6.1 ও 5.3-এর code দিয়ে `pack.zip`, `charge.zip` ও `place_order.zip` বানান। প্রতিটিতে `index.mjs` নামে একটি file থাকবে, zip-এর একেবারে ওপরে, কোনো folder-এর ভেতরে নয়।
:::

ধাপ 6.3-এর workflow-টি `order.asl.json` নামে সেভ করুন, আর তিনটি মানের জায়গায় এই চিহ্নগুলো বসান:

| Field | নতুন মান |
| --- | --- |
| `QueueUrl` | `${ApprovalQueueUrl}` |
| `FunctionName` | `${ChargeFunctionArn}` |
| `TopicArn` | `${TopicArn}` |

এটি `template.yaml` নামে সেভ করুন:

```yaml
AWSTemplateFormatVersion: "2010-09-09"
Transform: AWS::Serverless-2016-10-31
Description: DVA lab - the back office of an online shop

Parameters:
  Runtime:
    Type: String
    Default: python3.13
    AllowedValues: [python3.13, nodejs24.x]
  Handler:
    Type: String
    Default: lambda_function.lambda_handler
    AllowedValues: [lambda_function.lambda_handler, index.handler]
  CodeBucket:
    Type: String

Globals:
  Function:
    Runtime: !Ref Runtime
    Handler: !Ref Handler
    Architectures: [arm64]
    Timeout: 10
    MemorySize: 256

Resources:
  Bus:
    Type: AWS::Events::EventBus
    Properties:
      Name: !Sub "${AWS::StackName}-shop"

  PaidOrders:
    Type: AWS::SNS::Topic

  Approvals:
    Type: AWS::SQS::Queue

  PackingFailures:
    Type: AWS::SQS::Queue
    Properties:
      MessageRetentionPeriod: 1209600

  Packing:
    Type: AWS::SQS::Queue
    Properties:
      VisibilityTimeout: 60
      RedrivePolicy:
        deadLetterTargetArn: !GetAtt PackingFailures.Arn
        maxReceiveCount: 5

  PackingPolicy:
    Type: AWS::SQS::QueuePolicy
    Properties:
      Queues: [!Ref Packing]
      PolicyDocument:
        Version: "2012-10-17"
        Statement:
          - Effect: Allow
            Principal: { Service: sns.amazonaws.com }
            Action: sqs:SendMessage
            Resource: !GetAtt Packing.Arn
            Condition:
              ArnEquals:
                aws:SourceArn: !Ref PaidOrders

  PackingSubscription:
    Type: AWS::SNS::Subscription
    Properties:
      TopicArn: !Ref PaidOrders
      Protocol: sqs
      Endpoint: !GetAtt Packing.Arn
      RawMessageDelivery: true

  Pack:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri:
        Bucket: !Ref CodeBucket
        Key: pack.zip
      Events:
        PaidOrder:
          Type: SQS
          Properties:
            Queue: !GetAtt Packing.Arn
            BatchSize: 10
            FunctionResponseTypes: [ReportBatchItemFailures]
            ScalingConfig:
              MaximumConcurrency: 2

  Charge:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri:
        Bucket: !Ref CodeBucket
        Key: charge.zip

  PlaceOrder:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri:
        Bucket: !Ref CodeBucket
        Key: place_order.zip
      Environment:
        Variables:
          BUS: !Ref Bus
      Policies:
        - EventBridgePutEventsPolicy:
            EventBusName: !Ref Bus

  OrderWorkflow:
    Type: AWS::Serverless::StateMachine
    Properties:
      Type: STANDARD
      Name: !Sub "${AWS::StackName}-order"
      DefinitionUri:
        Bucket: !Ref CodeBucket
        Key: order.asl.json
      DefinitionSubstitutions:
        ApprovalQueueUrl: !Ref Approvals
        ChargeFunctionArn: !GetAtt Charge.Arn
        TopicArn: !Ref PaidOrders
      Policies:
        - LambdaInvokePolicy:
            FunctionName: !Ref Charge
        - SQSSendMessagePolicy:
            QueueName: !GetAtt Approvals.QueueName
        - SNSPublishMessagePolicy:
            TopicName: !GetAtt PaidOrders.TopicName
      Events:
        OrderPlaced:
          Type: EventBridgeRule
          Properties:
            EventBusName: !Ref Bus
            Pattern:
              source: [dva.shop]
              detail-type: [OrderPlaced]

Outputs:
  PlaceOrder:
    Value: !Ref PlaceOrder
```

**S3**-তে একটি bucket তৈরি করুন। নাম দিন `dva-lab-back-office-code-` আর এলোমেলো কিছু অক্ষর ও সংখ্যা, তারপর পাঁচটি file-ই এতে upload করুন। নিচে `YOUR-CODE-BUCKET` মানে এই bucket-এর নাম।

### ধাপ 9.2: CloudFormation-এর জন্য role তৈরি করুন

নিজের role না থাকলে stack আপনার সব permission ব্যবহার করত। আগে একটি সীমিত role বানান।

1. IAM-এ একটি role তৈরি করুন। **AWS service** রাখুন, **CloudFormation** বেছে নিন, আর এর নিচের **CloudFormation** use case select করুন। নাম দিন `dva-lab-cfn-role`।
2. `build-back-office` নামে এই inline policy যোগ করুন:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "ReadTheCode",
      "Effect": "Allow",
      "Action": "s3:GetObject",
      "Resource": "arn:aws:s3:::dva-lab-back-office-code-*/*"
    },
    {
      "Sid": "UseTheSamTransform",
      "Effect": "Allow",
      "Action": "cloudformation:CreateChangeSet",
      "Resource": "arn:aws:cloudformation:ap-southeast-1:aws:transform/Serverless-2016-10-31"
    },
    {
      "Sid": "ManageTheMessaging",
      "Effect": "Allow",
      "Action": ["events:*", "sns:*", "sqs:*", "states:*", "lambda:*"],
      "Resource": [
        "arn:aws:events:ap-southeast-1:*:event-bus/dva-lab-back-office-*",
        "arn:aws:events:ap-southeast-1:*:rule/dva-lab-back-office-*",
        "arn:aws:sns:ap-southeast-1:*:dva-lab-back-office-*",
        "arn:aws:sqs:ap-southeast-1:*:dva-lab-back-office-*",
        "arn:aws:states:ap-southeast-1:*:stateMachine:dva-lab-back-office-*",
        "arn:aws:lambda:ap-southeast-1:*:function:dva-lab-back-office-*"
      ]
    },
    {
      "Sid": "ConnectTheQueue",
      "Effect": "Allow",
      "Action": [
        "lambda:CreateEventSourceMapping", "lambda:UpdateEventSourceMapping",
        "lambda:DeleteEventSourceMapping"
      ],
      "Resource": "*",
      "Condition": {
        "ArnLike": { "lambda:FunctionArn": "arn:aws:lambda:*:*:function:dva-lab-back-office-*" }
      }
    },
    {
      "Sid": "WatchTheConnection",
      "Effect": "Allow",
      "Action": ["lambda:GetEventSourceMapping", "lambda:ListTags", "lambda:TagResource"],
      "Resource": "*"
    },
    {
      "Sid": "ManageTheRoles",
      "Effect": "Allow",
      "Action": [
        "iam:CreateRole", "iam:DeleteRole", "iam:GetRole", "iam:PassRole",
        "iam:AttachRolePolicy", "iam:DetachRolePolicy", "iam:GetRolePolicy",
        "iam:PutRolePolicy", "iam:DeleteRolePolicy", "iam:TagRole", "iam:UntagRole"
      ],
      "Resource": "arn:aws:iam::*:role/dva-lab-back-office-*"
    }
  ]
}
```

এটি শুধু `dva-lab-back-office-` দিয়ে শুরু হওয়া জিনিস বদলাতে পারে, তাই আপনার বানানো বাকি সব এর হাত থেকে নিরাপদ।

### ধাপ 9.3: Stack তৈরি করুন

1. এই **quick create** link-টি খুলুন। `YOUR-CODE-BUCKET` দুইবার বদলান:

```text
https://ap-southeast-1.console.aws.amazon.com/cloudformation/home?region=ap-southeast-1#/stacks/create/review?templateURL=https://YOUR-CODE-BUCKET.s3.ap-southeast-1.amazonaws.com/template.yaml&stackName=dva-lab-back-office&param_CodeBucket=YOUR-CODE-BUCKET
```

::: python
2. Bucket আগে থেকে বসানো আছে। `lambda_function.lambda_handler` ও `python3.13` রাখুন।
:::

::: node
2. Bucket আগে থেকে বসানো আছে। `index.handler` ও `nodejs24.x` বেছে নিন।
:::

3. **Permissions**-এ `dva-lab-cfn-role` select করুন।
4. শেষের বাক্সগুলো পড়ে টিক দিন, আর **Create stack** চাপুন। প্রায় তিন মিনিট লাগে।

### ধাপ 9.4: চালিয়ে দেখুন

1. **Outputs** tab-এ নতুন `PlaceOrder` function-এর নাম খুঁজুন। Lambda-তে সেটি খুলে একটি order দিয়ে test করুন:

```json
{"orders": [{"orderId": "s-1", "totalCents": 2500, "shipping": "express"}]}
```

2. `dva-lab-back-office-order` state machine-এ একটি সফল run আছে, আর নতুন `Pack` function-এর log-এ আছে `packed s-1 (express)`।

- [ ] Stack complete, আর order প্যাক হয়েছে
- [ ] প্রতিটি event-এর জন্য SAM কোন দুটি জিনিস যোগ করেছে তা দেখাতে পারেন

## কোনো সমস্যা হলে

| যা দেখছেন | সম্ভাব্য কারণ | যা করবেন |
| --- | --- | --- |
| Subscribe করা queue খালি থাকে | Queue policy topic-কে অনুমতি দেয় না, বা filter মেলে না | আগে policy, তারপর message attribute দেখুন |
| একই message বারবার process হয় | সেটি মোছা হয় না, বা visibility timeout খুব ছোট | Timeout বাড়ান, আর শুধু আসল ব্যর্থতা ফেরত দিন |
| খারাপটির সঙ্গে ভালো message-ও আবার আসে | **Report batch item failures** বন্ধ | চালু করুন ও `batchItemFailures` ফেরত দিন |
| ব্যর্থ message উধাও হয়ে যায় | Function error লুকিয়েছে | তার ID `batchItemFailures`-এ ফেরত দিন |
| `The provided execution role does not have permissions to call ReceiveMessage on SQS` | Function-এর role queue পড়তে পারে না | ধাপ 4.2-এর তিনটি SQS action যোগ করুন |
| `Queue visibility timeout … is less than Function timeout` | Queue-এর timeout খুব ছোট | Function-এর timeout-এর অন্তত ছয় গুণ দিন |
| নতুন bus-এ **Create rule** বোতাম নেই | এটি classic bus নয় | মুছে ফেলুন, আর ধাপ 5.1-এ **classic** বেছে নিন |
| `The sample event is not valid. Reason: Invalid time` | বাক্সে উদাহরণটি রয়ে গেছে | বাক্স খালি করে event আবার দিন |
| Event কারও কাছে পৌঁছায় না | কোনো rule মেলেনি, বা default bus-এ গেছে | **Test pattern** ব্যবহার করুন, আর `BUS` দেখুন |
| Rule মেলে, কিন্তু target চলে না | Target-এর policy বা role নেই | Rule-এর `FailedInvocations` metric দেখুন |
| `AccessDenied`-সহ `States.TaskFailed` | Workflow-এর role-এ একটি permission নেই | শুধু ওই resource-এর জন্য action-টি যোগ করুন |
| `Catch` আপনার error ধরে না | Error-এর নাম অন্য | Run-এর event-এ `Error` দেখুন |
| Workflow **Running** থেকেই যায় | কেউ task token ফেরত দেয়নি | ফেরত দিন, আর সবসময় timeout রাখুন |

## Clean up

শুধু এই ল্যাবে যা তৈরি হয়েছে, তা-ই মুছুন। নিশ্চিত করার আগে প্রতিটি পাতার নাম পড়ুন, কারণ মুছে ফেললে আর ফেরানো যায় না। কোনো লেভেল বাদ দিয়ে থাকলে এখানেও সেটির জিনিস বাদ দিন।

1. **Stack:** CloudFormation-এ `dva-lab-back-office` খুলে **Delete stack** চাপুন। এটি চলে যাওয়া পর্যন্ত অপেক্ষা করুন। এর জন্য `dva-lab-cfn-role` লাগে, তাই সেই role আগে মুছবেন না।
2. **Code bucket:** S3-তে আপনার `dva-lab-back-office-code-` bucket select করুন। **Empty**, তারপর **Delete** চাপুন।
3. **Rule ও bus:** EventBridge-এ `dva-lab-shop` bus খুলে `dva-lab-orders` rule মুছুন। তারপর bus মুছুন।
4. **Workflow:** Step Functions-এ `dva-lab-order`-এর যে run এখনও **Running**, সেগুলো থামান। তারপর state machine মুছুন। একটি run অপেক্ষায় থাকলে state machine **Deleting** অবস্থাতেই আটকে থাকে।
5. **Function:** Lambda-তে আগে `dva-lab-pack`-এর trigger মুছুন। তারপর `dva-lab-pack`, `dva-lab-charge` ও `dva-lab-place-order` মুছুন।
6. **Topic:** SNS-এ দুটি subscription, তারপর `dva-lab-paid-orders` topic মুছুন।
7. **Queue:** SQS-এ `dva-lab-packing`, `dva-lab-packing-dlq`, `dva-lab-express`, `dva-lab-audit` ও `dva-lab-approvals` মুছুন। `dva-lab-steps.fifo` রয়ে গেলে সেটিও মুছুন।
8. **Alarm ও log:** CloudWatch-এ `dva-lab-packing-dlq` alarm মুছুন। `/aws/lambda/dva-lab-` দিয়ে শুরু log group-গুলোও মুছুন, যদি সেগুলো এই ল্যাবের হয়।
9. **Role:** IAM-এ `dva-lab-pack-role`, `dva-lab-place-order-role`, `dva-lab-charge-role`, `dva-lab-workflow-role`, `dva-lab-start-role` ও `dva-lab-cfn-role` মুছুন। তারপর `EventBridge-Rules-PowerUser-ap-southeast-1` খুঁজুন। সেটি আপনার ল্যাবের দিনে তৈরি হয়ে থাকলে, আর এই Region-এ আপনার অন্য কোনো EventBridge rule না থাকলে, সেটিও মুছুন।

- [ ] কোনো `dva-lab` queue, topic, bus, workflow, function, role বা stack বাকি নেই
- [ ] একদিন পরে billing page দেখেছেন

## Flashcards

- SQS message নেওয়া হলো কিন্তু মোছা হলো না। কী হয়? :: Visibility timeout পর্যন্ত লুকানো থাকে, তারপর আবার দেখা দেয়।
- Long polling কী করে? :: Message-এর জন্য 20 সেকেন্ড পর্যন্ত অপেক্ষা করে, ফলে খালি উত্তর ও খরচ কমে।
- FIFO queue কীসের ক্রম ঠিক রাখে? :: একই message group-এর message-এর।
- FIFO queue কতক্ষণ duplicate বাদ দেয়? :: 5 মিনিট।
- SNS topic publish করে, কিন্তু subscribe করা queue খালি। সাধারণ দুটি কারণ কী? :: Queue-র access policy topic-কে অনুমতি দেয় না, বা filter policy মেলে না।
- খালি `batchItemFailures` তালিকার মানে কী? :: Batch-এর সব message সফল, তাই Lambda সবগুলো মুছে দেয়।
- Lambda function-এর জন্য queue-র visibility timeout কত হওয়া উচিত? :: Function-এর timeout-এর অন্তত ছয় গুণ।
- `PutEvents` 200 ফেরত দেওয়ার পরে কী দেখতে হবে? :: `FailedEntryCount`, বা প্রতিটি entry-র `ErrorCode`।
- `Retry` ও `Catch`-এর পার্থক্য কী? :: `Retry` একই ধাপ আবার চালায়। আবার চেষ্টায় লাভ না হলে `Catch` অন্য ধাপে যায়।
- Workflow কীভাবে একজন মানুষের জন্য অপেক্ষা করে? :: Standard workflow-এ `.waitForTaskToken` দিয়ে।
- কোন ধরনের workflow এক বছর পর্যন্ত চলতে পারে? :: Standard। Express চলে 5 মিনিট পর্যন্ত।
- Dead-letter queue থেকে message কীভাবে ফেরত পাঠাবেন? :: Redrive দিয়ে, `StartMessageMoveTask`।

## Sources

- [What is the EventBridge custom event bus?](https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-custom-bus-what-is.html)
- [Amazon EventBridge relaunches event buses](https://aws.amazon.com/about-aws/whats-new/2026/09/eventbridge-relaunches-custom-event-buses/)
- [AWS CloudShell](https://docs.aws.amazon.com/cloudshell/latest/userguide/welcome.html)
- [SQS visibility timeout](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-visibility-timeout.html)
- [SQS dead-letter queues](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-dead-letter-queues.html)
- [Exactly-once processing in FIFO queues](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/FIFO-queues-exactly-once-processing.html)
- [Configuring a queue for Lambda](https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-configure.html)
- [Partial batch responses](https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-errorhandling.html)
- [SNS message filtering](https://docs.aws.amazon.com/sns/latest/dg/sns-message-filtering.html)
- [SNS raw message delivery](https://docs.aws.amazon.com/sns/latest/dg/sns-large-payload-raw-message-delivery.html)
- [EventBridge event patterns](https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-event-patterns.html)
- [EventBridge retries](https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-rule-retry-policy.html)
- [Standard and Express workflows](https://docs.aws.amazon.com/step-functions/latest/dg/choosing-workflow-type.html)
- [Errors in Step Functions](https://docs.aws.amazon.com/step-functions/latest/dg/concepts-error-handling.html)
- [Service integration patterns](https://docs.aws.amazon.com/step-functions/latest/dg/connect-to-resource.html)
- [JSONata in Step Functions](https://docs.aws.amazon.com/step-functions/latest/dg/transforming-data.html)
- [Lambda tasks in Step Functions](https://docs.aws.amazon.com/step-functions/latest/dg/connect-lambda.html)

## Question 1

**Domain:** Troubleshooting and Optimization
**Topic:** SQS visibility timeout

একটি worker default visibility timeout-সহ একটি SQS standard queue থেকে message পড়ে। প্রতিটি message process করতে প্রায় 2 মিনিট লাগে, আর worker শেষে সেটি মুছে দেয়। অনেক message একাধিকবার process হয়।

সবচেয়ে সরাসরি সমাধান কী?

- A. Long polling চালু করা
- B. Message retention period কমানো
- C. `maxReceiveCount` 1-সহ একটি dead-letter queue যোগ করা
- D. Visibility timeout process করার সময়ের চেয়ে বেশি করা

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** 30 সেকেন্ড পরে প্রথম worker ব্যস্ত থাকতেই message আবার দেখা দেয়, তাই অন্য worker সেটি নিয়ে নেয়। বেশি timeout মোছা পর্যন্ত message লুকিয়ে রাখে। Long polling খালি উত্তর কমায়। Retention কমালে শুধু অপেক্ষায় থাকা message আগে মুছে যায়। `maxReceiveCount` 1 হলে process চলতে থাকা message-ও dead-letter queue-তে চলে যেত।

</details>

## Question 2

**Domain:** Development with AWS Services
**Topic:** Lambda and SQS

একটি Lambda function SQS queue থেকে 10টি message-এর batch পড়ে। একটি message process করা না গেলে function error দেয়, আর 10টি message-ই আবার process হয়।

কোন দুটি পরিবর্তনে Lambda শুধু ব্যর্থ message আবার চালাবে? (Select TWO.)

- A. Event source mapping-এ `ReportBatchItemFailures` যোগ করা
- B. Function-এর reserved concurrency 1 করা
- C. প্রতিটি error ধরে ব্যর্থ message-এর ID `batchItemFailures`-এ ফেরত দেওয়া
- D. Batch size 100 করা
- E. Function-কে একটি SNS topic-এও subscribe করানো

<details>
<summary>Answer</summary>

**Answer:** A, C

**Explanation:** কোন message ব্যর্থ হলো function-কে তা জানাতে হয়, আর সেই তালিকা পড়তে mapping-কে বলে দিতে হয়। শুধু একটি যথেষ্ট নয়। Concurrency ও batch size ব্যর্থ batch সামলানোর নিয়ম বদলায় না। SNS subscription message-এর আরও কপি যোগ করত।

</details>

## Question 3

**Domain:** Development with AWS Services
**Topic:** Fan-out

একটি order service-কে প্রতিটি order একটি billing system ও একটি shipping system-এ পাঠাতে হয়। প্রতিটি নিজের গতিতে কাজ করবে, আর এক ঘণ্টা বন্ধ থাকলেও কিছু হারাবে না। Shipping-এর শুধু বাস্তব পণ্যের order দরকার।

কোন design-এ সবচেয়ে কম code লাগে?

- A. একটি SQS queue, যা দুটি system-ই পড়ে
- B. একটি SNS topic, প্রতিটি system-এর জন্য একটি SQS queue, আর shipping subscription-এ একটি filter policy
- C. একটি Lambda function, যা দুটি system-কে একের পর এক call করে
- D. একটি SNS topic, প্রতিটি system-এর জন্য একটি HTTP subscription

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Topic প্রতিটি queue-কে নিজের কপি দেয়, system বন্ধ থাকলে queue message ধরে রাখে, আর shipping-এর যা দরকার নেই filter তা বাদ দেয়। এক queue-তে দুটি system থাকলে তারা message ভাগ করে নিত, তাই প্রত্যেকে কিছু হারাত। Function হলে retry ও filter-এর code লিখতে হতো। HTTP subscription-এ retry policy শেষ হলে SNS চেষ্টা থামায়, আর default-এ কিছুই message ধরে রাখে না।

</details>

## Question 4

**Domain:** Development with AWS Services
**Topic:** Step Functions

একটি claims process তিনটি service call করে, তারপর টাকা দেওয়ার আগে manager-এর সিদ্ধান্তের জন্য 5 দিন পর্যন্ত অপেক্ষা করে। Workflow-র type-এর কারণে কিছুতেই দুবার টাকা দেওয়া যাবে না।

কোন সমাধান মানানসই?

- A. 5 দিনের `Wait` state-সহ একটি Express workflow
- B. একটি Lambda function, যা loop-এ সিদ্ধান্ত এসেছে কি না দেখে
- C. `.waitForTaskToken` ব্যবহার করে এমন task-সহ একটি Standard workflow
- D. `.sync` ব্যবহার করে এমন task-সহ একটি Express workflow

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Standard workflow এক বছর পর্যন্ত চলে, exactly-once model মানে, আর token-এর জন্য অপেক্ষা করতে পারে। Express workflow 5 মিনিটে শেষ হয় এবং `.waitForTaskToken` বা `.sync` কোনোটিই সমর্থন করে না। Lambda function কয়েক দিন চলতে পারে না।

</details>

## Question 5

**Domain:** Troubleshooting and Optimization
**Topic:** EventBridge

একটি application একবারে 10টি entry দিয়ে `PutEvents` call করে। প্রতিটি call HTTP 200 ফেরত দেয়, কিন্তু কিছু event কখনো bus-এ পৌঁছায় না।

Developer-এর কী করা উচিত?

- A. `FailedEntryCount` দেখা, আর ব্যর্থ entry আবার পাঠানো
- B. Event bus-এ একটি archive যোগ করা
- C. Rule-এর target-এ একটি dead-letter queue যোগ করা
- D. সব event মেলে এমনভাবে rule-এর pattern বদলানো

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** `PutEvents` সফল হলেও এক-একটি entry ব্যর্থ হতে পারে, যেমন throttling-এর কারণে। উত্তরে প্রতিটি entry-র ফল ক্রম অনুযায়ী থাকে। Archive শুধু bus-এ পৌঁছানো event রাখে। Target-এর dead-letter queue সেই event-এর জন্য, যা rule-এ মিলেছে কিন্তু পৌঁছানো যায়নি। যে event আসেইনি, pattern বড় করলে তার লাভ নেই।

</details>
