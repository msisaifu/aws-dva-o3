# Day 5: DynamoDB

Bangla explanations for `day-05.md`. The questions stay in English, like the real exam.

## Question 1

DynamoDB-র একটি item সর্বোচ্চ 400 KB হতে পারে, তাই বড় file S3-তে রেখে item-এ শুধু object key রাখতে হয়। এই সীমা পুরো item-এর জন্য, তাই attribute বাড়ালে লাভ নেই। Capacity mode throughput-এ প্রভাব ফেলে, item-এর আকারে নয়। Transaction-এও প্রতিটি item-এর সীমা একই।

## Question 2

পুরো primary key জানা থাকলে `GetItem` ঠিক একটি item পড়ে। `Scan` filter করার আগে পুরো table পড়ে ফেলে। শুধু `userId` দিয়ে `Query` করলে ওই ব্যবহারকারীর সব session পড়া হয় এবং সবগুলোর খরচ দিতে হয়, filter বেশির ভাগ লুকিয়ে ফেললেও। `BatchGetItem` অপ্রয়োজনীয় session-ও আনত।

## Question 3

TTL শুধু এমন Number attribute নিয়ে কাজ করে, যাতে সেকেন্ডে Unix time থাকে। তাই এই text মান সেটি উপেক্ষা করে। Attribute-টি key বা index-এর অংশ হওয়ার দরকার নেই। TTL-এর deletion table-এর write capacity ব্যবহার করে না, তাই capacity বাড়ালে কিছু বদলায় না।

## Question 4

SDK একটি key পেয়ে request sign করেছে, কিন্তু AWS key-টি চিনতে পারছে না। Key মুছে ফেলা বা নিষ্ক্রিয় করা হলে এমন হয়। কোনো credentials-ই না থাকলে SDK কিছু পাঠানোর আগেই ব্যর্থ হয়। `GetCallerIdentity`-র জন্য permission লাগে না, আর permission না থাকলে access denied error আসত। Network না থাকলে AWS থেকে কোনো response-ই আসত না।

## Question 5

Function-এর দরকার পরিবর্তনের আগের ও পরের দুটি item-ই, আর শুধু `NEW_AND_OLD_IMAGES`-এ দুটি থাকে। `NEW_IMAGE` ও `OLD_IMAGE` একটি করে দিক দেয়। `KEYS_ONLY` শুধু key attribute দেয়, আর পরে table পড়লে কেবল নতুন দামটিই পাওয়া যেত।

## Question 6

Environment variable প্রতিটি environment-এ আলাদা করে ঠিক করা যায়, তাই একই package দুই জায়গাতেই চলে। Error দেখে নাম অনুমান করা ধীর, আর production-এর code test table-এ লিখে ফেলতে পারে। Code-এর দুটি copy ধীরে ধীরে আলাদা হয়ে যায়। একই table ব্যবহার করলে test-এ production-এর data বদলে যেতে পারে।

## Question 7

`NSW#Sydney#` prefix দিলে `begins_with` partition-এর ভেতরে sort key-র শুধু ওই অংশটুকু পড়ে। Key condition-এ `contains` function ব্যবহার করা যায় না। Partition key `=` দিয়েই মেলাতে হয়, তাই `country`-তে `begins_with` চলে না। শুধু sort key-র condition দিলে request বাতিল হয়, কারণ প্রতিটি Query-তে partition key-র একটি মান লাগে।

## Question 8

যে method-এ API key বাধ্যতামূলক, সেখানে key না থাকলে বা ওই stage-এর জন্য বৈধ না হলে integration-এর আগেই 403 আসে। Log খালি থাকার সঙ্গে এটি মেলে। Function-এর response-এর format ভুল হলে 502, আর function ধীর হলে 504 আসে; দুটিতেই log-এ invocation থাকত। Body validation-এ ব্যর্থ হলে 400 আসে। Key সাধারণত `x-api-key` header-এ পাঠানো হয়।

## Question 9

1.5 KB-কে উপরের দিকে round করলে 2 unit হয়। সেটিকে 20 write দিয়ে গুণ করুন, আর transactional write বলে দ্বিগুণ করুন: 2 x 20 x 2 = 80। 40 হলো standard write-এর খরচ। 60 আসে আগে round না করে শুধু দ্বিগুণ করলে। 30 আসে round ও দ্বিগুণ কোনোটিই না করলে।

## Question 10

Index-এর নিজের ARN আছে, যা table-এর ARN-এর নিচে থাকে, আর index-এ Query করলে সেই ARN-ই যাচাই হয়। `dynamodb:QueryIndex` নামে কোনো action নেই। Table-এ `dynamodb:Scan`-এর allow দিলেও index তার আওতায় আসে না। Resource `*` দিলে কাজ হতো, কিন্তু তাতে account-এর অন্য সব table-ও খুলে যায়।

## Question 11

Boto3 request পাঠানোর আগে Python-এর মানকে DynamoDB-র type-এ রূপান্তর করে, আর সংখ্যার সূক্ষ্মতা যেন না হারায় সেজন্য `Decimal` ব্যবহার করে। `ConsistentRead` শুধু read-এর জন্য। Table-এর schema-তে শুধু key attribute নির্ধারিত থাকে, তাই এই attribute-এর কোনো type বদলানোর নেই। Error-টি প্রতিবার local-ভাবেই ঘটে, তাই retry করে লাভ নেই।

## Question 12

ভালো partition key-র অনেক ভিন্ন মান থাকে এবং traffic সমানভাবে ছড়ায়। অনন্য order ID আর সমানভাবে ব্যবহৃত device ID এই বর্ণনার সঙ্গে মেলে। Date দিলে আজকের সব write একটি মানেই যায়। `isActive` flag ও order status-এর মান খুব কম, তাই অল্প কয়েকটি partition-এ সব traffic জমত।

## Question 13

Version কখনো বদলায় না, তাই version 11 এখনো আছে, আর alias সরালে client-এ হাত না দিয়েই কাজ হয়। Version 12 স্থির, তাই সেটির code edit করা যায় না। ARN দিয়ে version 11 call করতে হলে প্রতিটি client বদলাতে হবে। যে alias একটি নম্বর দেওয়া version-কে নির্দেশ করে, `$LATEST` বদলালে তাতে কোনো প্রভাব পড়ে না।

## Question 14

`Limit` ঠিক করে কতগুলো item পড়া হবে, আর filter চলে তার পরে। তাই ওই 20টির মধ্যে যেগুলো open, শুধু সেগুলোই ফেরত আসে। যথেষ্ট item না পাওয়া পর্যন্ত code-কে `LastEvaluatedKey` থেকে এগিয়ে যেতে হবে। Eventual consistency শুধু একেবারে নতুন write-এ প্রভাব ফেলে। Filter কখনো read-এর আগে চলে না, আর key condition ব্যবহারকারীর সব task-এর সঙ্গেই মেলে।

## Question 15

শুধু LSI-তে strongly consistent read করা যায়, আর এখানে table-এর partition key-ই থাকছে, LSI-র যা দরকার। এটি table-এর সঙ্গেই তৈরি করতে হয়, তাই চালুর পরে যোগ করা যায় না। GSI সব সময় eventually consistent, key ও projection যা-ই হোক।

## Question 16

Preflight request-এ browser `Authorization` header পাঠায় না, তাই যে `OPTIONS` method-এ token লাগে সেটি সব সময় ব্যর্থ হয়। আসল `GET` নিজের authoriser দিয়ে সুরক্ষিতই থাকে। Token query string-এ নিলেও preflight ঠিক হয় না, উল্টো token log-এ ফাঁস হয়। `GET`-এর response পর্যন্ত এখনো পৌঁছানোই হয়নি, আর যে request-এ token নেই তার জন্য token-এর মেয়াদ অপ্রাসঙ্গিক।

## Question 17

Table-এর প্রতিটি write index-এও প্রয়োগ হয়। Index-এর write capacity ফুরিয়ে গেলে table-এর write-ও throttle হয়। Table-এর নিজের capacity বাড়তিই আছে, তাই সেটি বাড়ালে লাভ নেই। GSI strongly consistent read সমর্থন করে না, আর সমস্যাটি read-এর নয়। Table ছোট হলেও নতুন write-এর হার কমে না।

## Question 18

`INCLUDE` projection key-র সঙ্গে শুধু উল্লেখ করা attribute copy করে, তাই একটি Query-তেই page-এর দরকারি সব পাওয়া যায়। `ALL` দিলেও বাড়তি call থাকে না, কিন্তু তাতে বড় `content` attribute দ্বিতীয়বার সংরক্ষণ ও update করতে হয়। Scan পুরো table পড়ে। GSI-তে `ConsistentRead` চলে না, আর চললেও অনুপস্থিত attribute-টি তাতে আসত না।

## Question 19

`stock >= :q` condition write-এর অংশ হিসেবেই যাচাই হয়, তাই যথেষ্ট stock থাকলে তবেই কেনা সফল হয়। Stock শূন্য হলেও `attribute_exists(stock)` সত্য হয়। `stock <> :q` শুধু তখনই বাধা দেয়, যখন কেনার পরিমাণ বাকি stock-এর ঠিক সমান। যে product আছে, তার জন্য `attribute_not_exists(productId)` সব সময় ব্যর্থ হয়।

## Question 20

সাধারণ একটি message দিলে caller file ও table-এর নাম দেখতে পায় না, আর request ID দিয়ে support কর্মীরা log-এ পুরো বিবরণ খুঁজে পান। 200 status দিলেও বিবরণ ফাঁস হয়, আবার client-ও ভুল বোঝে। Base64 যে কেউ decode করতে পারে। Exception ধরা না হলে বিবরণ লুকানো থাকে, কিন্তু client body-তে কোনো নির্দিষ্ট ধরনের error বা request ID পায় না।

## Question 21

`BatchWriteItem`-ও item রাখে, তবু এটি আলাদা API operation এবং এর নিজস্ব permission আছে। `dynamodb:*` দিলে কাজ হতো, কিন্তু তাতে table মুছে ফেলার মতো action-ও থাকে। `dynamodb:PutItem`-এর resource বড় করলেও নতুন operation-টি তার আওতায় আসে না। `dynamodb:PutItems` নামে কোনো action নেই।

## Question 22

স্থির ও অনুমানযোগ্য traffic-এর জন্য provisioned mode উপযুক্ত, আর traffic বাড়লে auto scaling capacity সমন্বয় করে। স্থির 850 WCU দেখা সর্বোচ্চ 900-এর চেয়ে কম, তাই কিছু write throttle হতো। Item 1 KB unit-এ round হয়, তাই attribute-এর নাম ছোট করলে সামান্যই বাঁচে। GSI যোগ করলে write ও storage-এর খরচ বাড়ে।

## Question 23

শুধু `TransactWriteItems`-এই হয় সব পরিবর্তন হয়, নয়তো কোনোটিই নয়। Item আগে থেকে নেই এমন যাচাইয়ের মতো condition expression-ও শুধু এটিই নেয়। `BatchWriteItem`-ও এক request-এ একাধিক item, আর একাধিক table-এ লিখতে পারে। কম capacity খরচ করাই লক্ষ্য হলে batch ভালো, কারণ transaction-এ দ্বিগুণ খরচ হয়।

## Question 24

আরও page বাকি থাকতেও filter একটি page-এর সব item বাদ দিতে পারে, তাই খালি page মানে শেষ নয়। `LastEvaluatedKey` না থাকলে তবেই scan শেষ। `Limit` প্রতি page-এ কত item পড়া হবে তার সীমা দেয়, page তখনও খালি হতে পারে। `ConsistentRead` দিলেও filter page খালি করতে পারে। `ExclusiveStartKey` request-এ পাঠানো হয়, response-এ থাকে না।

## Question 25

Notification সংরক্ষণের সময় S3 দেখে নেয় function-টি invoke করার permission তার আছে কি না। এই permission থাকে function-এর resource-based policy-তে, যেখানে principal হলো `s3.amazonaws.com`। Execution role ঠিক করে function নিজে কী করতে পারবে, তাই সেখানে `s3:GetObject` বা `lambda:InvokeFunction` দিলেও S3 সেটিকে call করতে পারে না। Event source mapping queue ও stream-এর জন্য, bucket-এর জন্য নয়।

## Question 26

সংরক্ষিত version এগিয়ে গেছে, তাই পুরোনো version দিয়ে একই request বারবার পাঠালে প্রতিবারই ব্যর্থ হবে। Code-কে বর্তমান item আবার পড়তে হবে, আর পরিবর্তনগুলো কীভাবে মিলবে তা কাউকে ঠিক করতে হবে। Jitter, বেশি চেষ্টা ও লম্বা অপেক্ষা throttling-এর মতো সাময়িক error-এর জন্য। Condition বাদ দিলে অন্য editor-এর কাজ মুছে যেত।

## Question 27

Variable-টির কারণে client `us-east-1`-এ যাচ্ছে, যেখানে এই account-এর কোনো `orders` table নেই, কারণ একটি table একটি Region-এ থাকে। Exception-টি সাময়িক নয়, তাই retry করলেও একই ফল আসবে। Permission না থাকলে access denied error আসত। Table অন্য Region-এ আগে থেকেই আছে, তাই আবার তৈরি করার দরকার নেই।

## Question 28

Index-এর key attribute যে item-এ থাকে, শুধু সেটিই index-এ আসে। তাই এই sparse index-এ 40 million-এর বদলে প্রায় 2,000 item থাকে। Review শেষ হলে application `reviewQueue` সরিয়ে দেয়। `orderStatus`-এ GSI করলে প্রতিটি order-ই copy হতো। Filter যা-ই হোক, Scan পুরো table পড়ে। Table-এ Query করতে `orderId` লাগে, যা এই page-এর জানা নেই।

## Question 29

Query সব item-এর আকার যোগ করে একবারই round করে: 128 x 0.5 KB হলো 64 KB, অর্থাৎ 4 KB-র 16 unit। Default হলো eventually consistent read, যার খরচ অর্ধেক, তাই উত্তর 8। 16 হলো strongly consistent read-এর হিসাব। প্রতিটি item আলাদা করে 4 KB-তে round করলে strong ও eventual consistency-তে যথাক্রমে 128 ও 64 আসে।

## Question 30

TTL মেয়াদ শেষের কিছু সময় পরে item মোছে, সাধারণত কয়েক দিনের মধ্যে। তাই application-কে নিজেই সময় যাচাই করতে হবে। Item এখনো মোছা হয়নি, তাই strongly consistent read-ও সেটি ফেরত দেবে। TTL বন্ধ করে আবার চালু করলে মোছার সময় নিখুঁত হয় না। Stream শুধু ঘটে যাওয়া পরিবর্তন record করে, তাই মেয়াদ শেষের মুহূর্তে কিছু করতে পারে না।
