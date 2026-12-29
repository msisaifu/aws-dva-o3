# দিন 5: DynamoDB

**Domain:** Development with AWS Services (30%)

DynamoDB-তে আগে থেকে পরিকল্পনা করলে সুফল মেলে: প্রথমে ঠিক করুন ডেটা কীভাবে পড়বেন, তারপর key ডিজাইন করুন। আজ আপনি Day 4-এর notes API-তে একটি index, নিরাপদ update আর pagination যোগ করবেন।

## Objectives

- [ ] access pattern-এর তালিকা থেকে partition key ও sort key ডিজাইন করা
- [ ] Query কেন সাধারণত Scan-এর চেয়ে ভালো, তা ব্যাখ্যা করা
- [ ] GSI ও LSI-এর মধ্যে সঠিকটি বেছে নেওয়া
- [ ] conditional update লেখা এবং সেটি ব্যর্থ হলে সামলানো
- [ ] সঠিকভাবে page ধরে ধরে সব ফলাফল পড়া

## Core concepts

### access pattern থেকে key ডিজাইন করুন

আপনার অ্যাপ্লিকেশন ডেটার কাছে কী কী জানতে চায়, সেখান থেকে শুরু করুন। notes অ্যাপ্লিকেশনের জন্য:

| Access pattern | যে key ডিজাইন এর উত্তর দেয় |
| --- | --- |
| ID দিয়ে একটি note আনা | table-এ partition key `id` |
| একজন user-এর সব note দেখানো, নতুনটি আগে | GSI, যার partition key `userId` এবং sort key `createdAt` |

- একটি item কোথায় সংরক্ষিত হবে, তা ঠিক করে **partition key**। এমন key বেছে নিন যার অনেক ভিন্ন ভিন্ন value আছে এবং traffic সমানভাবে ছড়ানো থাকে।
- একই partition key-র item-গুলোকে ক্রমানুসারে সাজায় **sort key**। এটি দিয়ে range query-ও করা যায়।
- একটি item সর্বোচ্চ **400 KB** হতে পারে। বড় ফাইল S3-তে রাখুন, আর item-এ শুধু object key সংরক্ষণ করুন।

sort key-তে hierarchy রাখা যায়। `2026-12-29#note-17`-এর মতো value থাকলে `begins_with` দিয়ে পুরো একটি দিন বা মাসের item খুঁজে পাওয়া যায়।

### Query বনাম Scan

```flow
আপনি কি সম্পূর্ণ primary key জানেন?
হ্যাঁ: **GetItem** | না: পরের ধাপে যান
table বা কোনো index-এর partition key-র value কি জানেন?
হ্যাঁ: **Query** | না: পরের ধাপে যান
এই access pattern কি ঘন ঘন ব্যবহৃত হয়?
হ্যাঁ: একটি **GSI** যোগ করুন, তারপর Query | না: **Scan** গ্রহণযোগ্য হতে পারে
```

Scan প্রতিটি item পড়ে এবং সবগুলোর জন্যই খরচ ধরে, এমনকি filter বেশিরভাগ ফলাফল বাদ দিলেও। table যত বড় হয়, Scan-এর খরচ ও সময় তত বাড়ে। Query শুধু সেই item-গুলোই পড়ে, যেগুলো key condition-এর সঙ্গে মেলে।

ছোট table, একবারের export, অথবা যে কাজে সত্যিই প্রতিটি item দরকার, সেখানে Scan ব্যবহার করা যুক্তিসঙ্গত।

### Key condition ও filter

| | Key condition expression | Filter expression |
| --- | --- | --- |
| কখন চলে | পড়ার আগে | পড়ার পরে |
| capacity-র ব্যবহার কমায় | হ্যাঁ | **না** |
| কী ব্যবহার করা যায় | partition key-তে `=`, sort key-তে `=`, `<`, `>`, `BETWEEN` বা `begins_with` | Query-তে non-key attribute |

```python
from boto3.dynamodb.conditions import Attr, Key

response = table.query(
    IndexName="userId-createdAt-index",
    KeyConditionExpression=Key("userId").eq("u-42") & Key("createdAt").begins_with("2026-12"),
    FilterExpression=Attr("archived").eq(False),
    ScanIndexForward=False,      # newest first
    Limit=20,
)
```

`Limit` প্রয়োগ হয় filter-এর **আগে**। তাই মেলে এমন আরও item থাকলেও এই query 20টির কম item ফেরত দিতে পারে।

### GSI নাকি LSI?

| | GSI | LSI |
| --- | --- | --- |
| Partition key | উপযুক্ত যেকোনো attribute | table-এর partition key-ই |
| কখন তৈরি করা যায় | যেকোনো সময় | শুধু table তৈরির সময় |
| Strongly consistent read | না | হ্যাঁ |
| Capacity | নিজস্ব | table-এর সঙ্গে ভাগাভাগি করে |

GSI বেছে নিন। ব্যতিক্রম শুধু তখন, যখন আপনার strongly consistent read দরকার এবং partition key table-এর মতোই।

কোন কোন attribute index-এ কপি হবে, তা নিয়ন্ত্রণ করে **projection**: `KEYS_ONLY`, `INCLUDE` বা `ALL`। বেশি কপি করলে storage ও write capacity-র খরচ বাড়ে। কম কপি করলে table থেকে বাড়তি একবার পড়তে হতে পারে।

### Consistency

- **Eventually consistent** read হলো default, আর এর খরচ অর্ধেক। একেবারে সাম্প্রতিক কোনো write এতে বাদ পড়তে পারে।
- **Strongly consistent** read আগের সব সফল write দেখায়। এর জন্য `ConsistentRead=True` দিন। GSI-তে এটি পাওয়া যায় না।

"আমি একটি item লিখলাম, তারপর GSI-তে query করলাম, কিন্তু সেটি পেলাম না": এটি স্বাভাবিক আচরণ, কারণ GSI asynchronously আপডেট হয়।

### নিরাপদ write

`PutItem` কোনো সতর্কতা ছাড়াই পুরো item প্রতিস্থাপন করে। `UpdateItem` শুধু আপনার উল্লেখ করা attribute-গুলো বদলায়, আর item না থাকলে তৈরি করে। condition দিলে দুটোই আরও নিরাপদ হয়।

| লক্ষ্য | Condition |
| --- | --- |
| শুধু তৈরি করা, কখনো overwrite না করা | `attribute_not_exists(id)` |
| শুধু থাকলে তবেই update করা | `attribute_exists(id)` |
| lost update ঠেকানো (**optimistic locking**) | `version = :expected` |
| stock ঋণাত্মক হতে না দেওয়া | `stock >= :quantity` |

```flow
দুজন user একটি note পড়লেন, তখন version 3
User A `version = 3` condition দিয়ে save করলেন: সফল হলো, version এখন 4
User B `version = 3` condition দিয়ে save করলেন: **ConditionalCheckFailedException**
অ্যাপ্লিকেশন user B-কে জানায় যে note-টি বদলে গেছে, এবং সেটি আবার লোড করে
```

সাধারণ গণনার জন্য `ADD views :one`-এর মতো update atomic, এতে version লাগে না। তবে এটি idempotent নয়, তাই retry করলে দুবার গণনা হতে পারে।

### Transaction

`TransactWriteItems` সর্বোচ্চ 100টি action-কে একটি all-or-nothing পরিবর্তনে একত্র করে, একই account ও Region-এর একাধিক table জুড়েও। এতে standard write-এর দ্বিগুণ write capacity খরচ হয়। যেসব পরিবর্তন একসঙ্গে সফল হতেই হবে, যেমন order তৈরি করা ও stock কমানো, সেখানে এটি ব্যবহার করুন।

### Pagination, TTL ও stream

| Feature | মূল তথ্য |
| --- | --- |
| Pagination | প্রতিটি Query বা Scan call সর্বোচ্চ 1 MB পড়ে। `LastEvaluatedKey` ফেরত এলে সেটি `ExclusiveStartKey` হিসেবে পাঠান। |
| TTL | একটি Number attribute, যাতে সেকেন্ডে Unix time থাকে। item পরে মুছে যায়, সাধারণত কয়েক দিনের মধ্যে, কোনো write খরচ ছাড়াই। |
| Streams | item-এর পরিবর্তনের রেকর্ড, 24 ঘণ্টা রাখা হয়। প্রায়ই Lambda trigger করতে ব্যবহৃত হয়। |

### Capacity

| Mode | কখন বেছে নেবেন |
| --- | --- |
| On-demand | traffic নতুন, অনিশ্চিত বা হঠাৎ বেড়ে যায়। এটিই AWS-এর default সুপারিশ। |
| Provisioned, সঙ্গে auto scaling | traffic স্থির ও অনুমানযোগ্য, এবং খরচ গুরুত্বপূর্ণ |

**দ্রুত হিসাব:** এক RCU মানে প্রতি সেকেন্ডে সর্বোচ্চ 4 KB-র একটি strongly consistent read, অথবা দুটি eventually consistent read। এক WCU মানে প্রতি সেকেন্ডে সর্বোচ্চ 1 KB-র একটি write। আগে item-এর আকার উপরের দিকে round করুন।

```text
Items of 5 KB, 30 strongly consistent reads per second
5 / 4 rounds up to 2;   2 x 30 = 60 RCU
Eventually consistent:  60 / 2 = 30 RCU

Items of 2.5 KB, 10 writes per second
2.5 / 1 rounds up to 3;   3 x 10 = 30 WCU
```

## Exam traps and keywords

| প্রশ্নে যা দেখবেন | যা ভাববেন |
| --- | --- |
| "Find items by a different attribute" | GSI |
| "Prevent overwriting another user's change" | version-সহ conditional write |
| "`ProvisionedThroughputExceededException`" | Backoff, তারপর hot key ও capacity যাচাই করুন |
| "Read immediately after write must be current" | table-এ strongly consistent read |
| "React to changes in a table" | Lambda-সহ DynamoDB Streams |
| "Expire sessions automatically" | TTL |

- **ফাঁদ: খালি page মানে আর ফলাফল নেই।** শুধু `LastEvaluatedKey` না থাকলেই তা বোঝায়।
- **ফাঁদ: ব্যর্থ condition আবার retry করা।** ডেটা বদলে গেছে, তাই আগে item-টি আবার পড়ুন।
- **ফাঁদ: GSI-তে strongly consistent read।** এটি সমর্থিত নয়।
- **ফাঁদ: partition key হিসেবে Boolean বা তারিখ।** value খুব কম হলে, কিংবা সব traffic একটি value-তে গেলে hot partition তৈরি হয়।

## Hands-on lab

Day 4-এর notes table ও API-কে আরও এগিয়ে নিন। সেগুলো মুছে ফেলে থাকলে `notes` নামে একটি on-demand table তৈরি করুন, যার partition key `id`।

**অংশ 1: একটি index যোগ করুন**

- [ ] `userId-createdAt-index` নামে একটি GSI যোগ করুন, যার partition key `userId` এবং sort key `createdAt`। এটি active হওয়া পর্যন্ত অপেক্ষা করুন।
- [ ] দুজন user-এর জন্য 30টি note যোগ করুন। `createdAt` হবে ISO 8601 ফরম্যাটে, আর `version` হবে 1।
- [ ] API-তে `GET /users/{userId}/notes` যোগ করুন, যা GSI-তে Query চালাবে। **index ARN**-এর ওপর `dynamodb:Query` allow করুন। এই ARN-এর শেষে `/index/userId-createdAt-index` থাকে।

**অংশ 2: conditional update**

- [ ] `PUT /notes/{id}`-এর জন্য এই function ব্যবহার করুন, এবং এটি false ফেরত দিলে 409 Conflict পাঠান।
- [ ] সঠিক version দিয়ে একটি note update করুন, তারপর একই request আবার পাঠান। নিশ্চিত হোন যে দ্বিতীয়টি 409 পায়।

```python
from botocore.exceptions import ClientError

def update_title(table, note_id, title, expected_version):
    try:
        table.update_item(
            Key={"id": note_id},
            UpdateExpression="SET title = :t, version = :next",
            ConditionExpression="version = :expected",
            ExpressionAttributeValues={
                ":t": title, ":next": expected_version + 1, ":expected": expected_version,
            },
        )
        return True
    except ClientError as err:
        if err.response["Error"]["Code"] == "ConditionalCheckFailedException":
            return False
        raise
```

**অংশ 3: pagination ও Scan**

- [ ] `Limit=5` দিয়ে Query করুন এবং `LastEvaluatedKey` আসা বন্ধ না হওয়া পর্যন্ত loop চালান। কয়টি page হলো গুনুন।
- [ ] একই user-এর জন্য একটি Query ও একটি filter-সহ Scan চালান, দুটোতেই `ReturnConsumedCapacity="TOTAL"` দিন। পার্থক্যটি ব্যাখ্যা করে একটি বাক্য লিখুন।
- [ ] Day 7-এর project-এর জন্য table-টি রেখে দিন, অথবা মুছে ফেলুন।

## Flashcards

- একটি item সর্বোচ্চ কত বড় হতে পারে? :: 400 KB, attribute-এর নামসহ।
- Query-তে সব সময় কী থাকতে হবে? :: partition key-র ওপর একটি equality condition।
- filter expression কখন প্রয়োগ হয়? :: item পড়ার পরে, তাই এতে capacity বাঁচে না।
- আগে থেকে থাকা table-এ কি LSI যোগ করা যায়? :: না। এটি table-এর সঙ্গেই তৈরি করতে হয়।
- Query-র ফলাফল কীভাবে descending order-এ সাজাবেন? :: `ScanIndexForward` false করে দিন।
- কোন condition `PutItem`-কে item overwrite করা থেকে আটকায়? :: key-র ওপর `attribute_not_exists`।
- `ConditionalCheckFailedException` পেলে কী করা উচিত? :: item-টি আবার পড়ে সিদ্ধান্ত নিন। সরাসরি retry করবেন না।
- Query শেষ হয়েছে কীভাবে বুঝবেন? :: response-এ `LastEvaluatedKey` থাকে না।
- transactional write-এর খরচ কত? :: standard write-এর দ্বিগুণ capacity।
- GSI query-তে নতুন item কেন না-ও আসতে পারে? :: GSI asynchronously আপডেট হয় এবং eventually consistent।

## Sources

- [DynamoDB read and write operations](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/read-write-operations.html)
- [DynamoDB constraints](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/Constraints.html)
- [Partition key design](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/bp-partition-key-design.html)
- [Global secondary indexes](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/GSI.html)
- [Query filter expressions](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/Query.FilterExpression.html)
- [Query pagination](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/Query.Pagination.html)
- [Read consistency](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/HowItWorks.ReadConsistency.html)
- [TransactWriteItems](https://docs.aws.amazon.com/amazondynamodb/latest/APIReference/API_TransactWriteItems.html)
- [Time to Live](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/TTL.html)

## Question 1

**Domain:** Troubleshooting and Optimization
**Topic:** Query and Scan

একটি dashboard একজন customer-এর 15টি order দেখাতে 20 GB-র একটি table-এ filter expression-সহ Scan চালায়। page-টি ধীর এবং প্রচুর read capacity খরচ করে। table-এর partition key `orderId`।

সবচেয়ে ভালো (BEST) সমাধান কোনটি?

- A. filter expression-এ আরও condition যোগ করা
- B. strongly consistent read দিয়ে Scan চালানো
- C. `customerId`-র ওপর একটি GSI যোগ করে Query ব্যবহার করা
- D. আরও বেশি segment দিয়ে Scan-টি parallel-এ চালানো

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** customer ID-র ওপর GSI থাকলে Query শুধু ওই customer-এর order-গুলোই পড়তে পারে। filter চলে পড়ার পরে, তাই বাড়তি condition খরচ কমায় না। strong consistency read-এর খরচ দ্বিগুণ করে। parallel scan হয়তো আগে শেষ হবে, কিন্তু তবুও পুরো table পড়বে এবং আরও দ্রুত capacity খরচ করবে।

</details>

## Question 2

**Domain:** Development with AWS Services
**Topic:** Conditional writes

একটি registration function `PutItem` ব্যবহার করে, যেখানে partition key হলো `username`। আগেই নেওয়া হয়েছে এমন username দিয়ে কেউ register করলে বিদ্যমান account-টি overwrite হয়ে যায়।

developer-এর কী পরিবর্তন করা উচিত?

- A. `attribute_not_exists(username)` condition যোগ করা
- B. `BatchWriteItem` দিয়ে একবারে একটি করে item লেখা
- C. আগে eventually consistent read দিয়ে item-টি পড়া
- D. `username` attribute-এর জন্য TTL চালু করা

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** condition-টি write-এরই অংশ হিসেবে যাচাই হয়, তাই বিদ্যমান item প্রতিস্থাপিত হতে পারে না। `BatchWriteItem` condition সমর্থন করে না এবং এটিও overwrite করে। আগে পড়ে নিলে মাঝখানে একটি ফাঁক থাকে, যে সময়ে অন্য কেউ নামটি register করে ফেলতে পারে। TTL নির্ধারিত সময়ের পরে item মুছে দেয়।

</details>

## Question 3

**Domain:** Development with AWS Services
**Topic:** Pagination

একটি function একবার Query চালিয়ে তার ফলাফল ফেরত দেয়। দীর্ঘ history আছে এমন একজন customer তাঁর ডেটার শুধু একটি অংশ দেখতে পান, আর কোনো error log হয় না।

developer-এর কী করা উচিত?

- A. function-এর memory বরাদ্দ বাড়ানো
- B. query-তে একটি sort key condition যোগ করা
- C. Query-র বদলে `GetItem` call ব্যবহার করা
- D. যতক্ষণ `LastEvaluatedKey` ফেরত আসে, ততক্ষণ query চালিয়ে যাওয়া

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** একটি Query call সর্বোচ্চ 1 MB পড়ে, আর `LastEvaluatedKey` জানায় যে আরও ডেটা থাকতে পারে। কোডকে এটি পরের call-এ পাঠাতে হবে। memory page-এর আকারে প্রভাব ফেলে না। sort key condition ফলাফল আরও কমিয়ে দেবে। `GetItem` মাত্র একটি item ফেরত দেয়।

</details>

## Question 4

**Domain:** Development with AWS Services
**Topic:** Transactions

একটি order দেওয়া হলে অ্যাপ্লিকেশনকে order item তৈরি করতে হবে এবং আরেকটি table-এ stock-এর সংখ্যা কমাতে হবে। একটি পরিবর্তন ছাড়া অন্যটি ঘটতে পারবে না।

developer-এর কোন operation ব্যবহার করা উচিত?

- A. একটি request-এ দুটি পরিবর্তনসহ `BatchWriteItem`
- B. একটি request-এ দুটি পরিবর্তনসহ `TransactWriteItems`
- C. exponential backoff-সহ দুটি `UpdateItem` call
- D. `PutItem`, তারপর একটি stream যা stock আপডেট করে

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** `TransactWriteItems` তার সব action প্রয়োগ করে, নয়তো একটিও করে না, এবং একাধিক table জুড়ে কাজ করে। `BatchWriteItem` আংশিক সফল হতে পারে এবং কোনো সংখ্যা update করতে পারে না। আলাদা দুটি call-এ একটি পরিবর্তন হয়ে অন্যটি বাকি থেকে যেতে পারে। stream stock আপডেট করে পরে, তাই stock না কমেই order থেকে যেতে পারে।

</details>

## Question 5

**Domain:** Development with AWS Services
**Topic:** Capacity calculation

provisioned mode-এর একটি table প্রতি সেকেন্ডে 25টি write পায়। প্রতিটি item 3.2 KB, আর write-গুলো standard, transactional নয়।

কত WCU দরকার?

- A. 25
- B. 80
- C. 100
- D. 200

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** write-এর আকার উপরের দিকে পরের পূর্ণ 1 KB-তে round হয়, তাই 3.2 KB হয় 4 unit, আর 4 x 25 = 100। 25 আসে write-এর ক্ষেত্রে 4 KB-র read unit প্রয়োগ করলে। 80 আসে round না করলে। 200 হলো transactional write-এর খরচ।

</details>
