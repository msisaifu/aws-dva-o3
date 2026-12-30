# Day 24: DynamoDB, SQS and event-driven troubleshooting

Bangla explanations for `day-24.md`. The questions stay in English, like the real exam.

## Question 1

`maxReceiveCount` 1 হলে একবার ব্যর্থ হলেই message সরে যায়, তাই অল্প সময়ের সমস্যাতেও dead-letter queue ভরে যায়। অন্তত 5 বার চেষ্টা থাকলে এমন সমস্যা পার হয়ে যায়। Retention বাড়ালে ভুল জায়গায় যাওয়া order শুধু আরও বেশি দিন থাকে। Dead-letter queue না থাকলে যে message কখনোই সফল হবে না, সেটি দিনের পর দিন ফিরে আসে। Visibility timeout function-এর timeout-এর চেয়ে কম হলে duplicate তৈরি হয়।

## Question 2

HTTP ও HTTPS endpoint-এর জন্য delivery policy বদলানো যায়, কিন্তু সব retry মিলিয়ে সর্বোচ্চ এক ঘণ্টা চলে। ছোট restart-এর জন্য সেটিই যথেষ্ট। পুরো রাতের জন্য শুধু subscription-এর dead-letter queue-ই message রেখে দেয়। 23 দিনে 100,000 বার চেষ্টা SQS ও Lambda-র জন্য, HTTPS-এর জন্য নয়। বন্ধ থাকা subscriber-এর জন্য standard topic message জমা রাখে না, আর filter policy শুধু message বাদ দেয়।

## Question 3

Table-এর প্রতিটি write index-এও লেখা হয়। Index তাল মেলাতে না পারলে DynamoDB table-এর write throttle করে, একে back-pressure বলে। Table-এর যথেষ্ট capacity আছে, তাই সেটি বাড়িয়ে কিছু বদলায় না। Global secondary index strongly consistent read সমর্থন করে না, আর read এখানে সমস্যাও নয়। DAX বারবার একই read-এর ক্ষেত্রে সাহায্য করে, write-এর ক্ষেত্রে নয়।

## Question 4

`BatchWriteItem` আংশিকভাবেও সফল হতে পারে, যেমন capacity কম থাকলে, আর বাকিগুলো `UnprocessedItems` হিসেবে ফেরত দেয়। Job-টিকে সেগুলো backoff দিয়ে আবার পাঠাতে হবে। Eventual consistency খুব অল্প সময় থাকে, ঘণ্টার পর ঘণ্টা নয়। এই operation কোনো transaction নয় এবং condition সমর্থন করে না, তাই কিছুই rollback হয় না। Write সব সময় আগে table-এ যায়, index তার পরে আসে।

## Question 5

Filter কাজ করে সর্বোচ্চ 1 MB পড়ার পরে, তাই একটি page খালি হলেও পরের page-এ মিল থাকতে পারে। `LastEvaluatedKey` না থাকলে তবেই ফল সম্পূর্ণ। Consistent read একেবারে সাম্প্রতিক write-এর ক্ষেত্রে কাজে লাগে, পুরোনো order-এর ক্ষেত্রে নয়। `Limit` page ছোট করতে পারে, কখনো 1 MB-র চেয়ে বড় নয়। `status` key attribute নয়, তাই `KeyConditionExpression`-এ এটি দেওয়া যায় না।

## Question 6

Partition key-তে শুধু সমান (equals) condition চলে, তাই `begins_with` ব্যবহার করা যায় না। Index-এর partition key হিসেবে plant থাকলে একটি `Query`-ই তার সব device ফেরত দেয়। Key condition ছাড়া `Query` সম্ভব নয়, আর filter পড়ার পরে শুধু item বাদ দেয়। যতবারই আবার চেষ্টা করা হোক, `ValidationException` ভুলই থাকে। Local secondary index-এর partition key `deviceId`-ই থাকে।

## Question 7

যেসব item-এ index-এর key attribute-এর মান আছে, index-এ শুধু সেগুলোই থাকে; একে sparse index বলে। Ticket-টি `assignedTo` মান পেলেই index-এ দেখা যাবে। Index সাধারণত এক সেকেন্ডেরও কম সময়ে update হয়, এক দিনে নয়। `KEYS_ONLY` ঠিক করে কোন attribute copy হবে, কোন item নয়। Index সব ধরনের write অনুসরণ করে, `PutItem` ও `UpdateItem`-সহ।

## Question 8

একটি key-র জন্যই এই read-এ প্রতি সেকেন্ডে 4,500 read unit লাগে, অথচ একটি partition সর্বোচ্চ 3,000 দেয়। DAX-এর মতো cache বারবার আসা read-এর উত্তর দেয়, তাই সেগুলো আর partition পর্যন্ত যায় না। Provisioned mode-এও সীমা একই। একটিমাত্র key-র জন্য adaptive capacity এই সীমা তুলতে পারে না। Strongly consistent read-এর খরচ দ্বিগুণ, আর তার কোনো অগ্রাধিকার নেই।

## Question 9

এক দিনের item এখন দশটি আলাদা partition key-তে ছড়িয়ে আছে, আর একটি `Query` ঠিক একটি key পড়ে। তাই report-কে প্রতিটি suffix পড়ে ফলগুলো একত্র করতে হবে; এটিই write sharding-এর মূল্য। Filter আগে পড়া item-এর উপর কাজ করে, key বদলাতে পারে না। যে key নতুন কোনো item ব্যবহার করে না, তার ক্ষেত্রে consistency-র কোনো ভূমিকা নেই। Partition key-তে `begins_with` চলে না।

## Question 10

2.5 KB-র item-কে 3 KB ধরা হয় এবং তাতে 3 write unit লাগে; তাই application-এর প্রতি সেকেন্ডে 800 x 3 = 2,400 write unit দরকার। একটি partition সর্বোচ্চ 1,000 নেয়, তাই 2,400 / 1,000 উপরের দিকে round করলে 3 হয়। 2টি suffix হলে প্রতিটি key-তে তখনও 1,200 আসত। 8টি দিলেও কাজ হয়, কিন্তু সেটি সবচেয়ে ছোট সংখ্যা নয়, আর read-এর খরচ বাড়ত।

## Question 11

কারণগুলো action-এর ক্রম অনুযায়ী দেওয়া থাকে, তাই দ্বিতীয় action-এর stock condition মিথ্যা ছিল। এটি একটি business ফলাফল, আর একই request আবার ব্যর্থ হবে। Transaction conflict হলে আবার চেষ্টা করা যেত, কিন্তু এখানে কারণ সেটি নয়। Transaction হয় পুরোটা সফল হয়, নয়তো কিছুই হয় না, তাই delete করার মতো কোনো order নেই। Throttling হলে সেটি আলাদা কারণ হিসেবে দেখা যেত।

## Question 12

SQS পাঠানো প্রতিটি message-কে নিজস্ব `messageId` দেয়, তাই দ্বিতীয় copy-টি নতুন মনে হয়। Order ID আসে business event থেকে এবং দুই copy-তেই একই থাকে। `receiptHandle` তো প্রতিবার receive করলেই বদলায়। `PutItem`-এর আগে `GetItem` করলেও সেই একই ভুল মানের তুলনা হয়। Visibility timeout একই message আবার receive হওয়ার বিষয়, দুটি আলাদা message-এর নয়।

## Question 13

Message-টি ফিরে এসেছে, কারণ সেটি কখনো delete হয়নি। Idempotency key থাকলে provider আবার আসা payment চিনতে পারে এবং দ্বিতীয়বার টাকা কাটে না। FIFO queue-এর deduplication 5 মিনিটের মধ্যে পাঠানো copy সরায়, কিন্তু এই message একবারই পাঠানো হয়েছিল। আলাদা `MessageGroupId` দিলে process হওয়ার ক্রম বদলায়। আগে delete করলে, টাকা কাটার আগে crash হলে payment-টি হারিয়ে যায়।

## Question 14

`FailedInvocations` দেখায় যে rule মিলেছে, কিন্তু target call করা যায়নি। EventBridge-এর permission লাগে function-এর resource-based policy-তে, আর CLI সেটি নিজে থেকে যোগ করে না। Pattern ভুল হলে মিলতই না, ব্যর্থ call-ও থাকত না। Function কী করতে পারবে তা execution role ঠিক করে, আর `events:PutEvents` হলো event পাঠানোর জন্য। Permission না থাকলে আবার চেষ্টা করা হয় না, আর 185 এমনিতেই default মান।

## Question 15

FIFO queue-এ যে message সব সময় ব্যর্থ হয়, সেটি তার message group-এ পেছনের সবকিছু আটকে রাখে। `maxReceiveCount` বার চেষ্টার পর dead-letter queue সেটিকে সরিয়ে নেয়, আর group আবার চলে। আরও consumer দিলেও আটকে থাকা group পার হওয়া যায় না। একটি নির্দিষ্ট `MessageGroupId` দিলে সব customer আটকে যেত। FIFO queue-এর dead-letter queue-ও FIFO হতে হবে।

## Question 16

SNS message ঠেলে পাঠায়, তাই queue-কে `sns.amazonaws.com`-কে পাঠানোর অনুমতি দিতে হবে। Queue encrypted, তাই SNS-এর key ব্যবহারের অনুমতিও লাগে, আর সেটি key policy-তে থাকে। SQS topic থেকে কিছু আনে না, তাই সেখানে `sqs.amazonaws.com`-এর permission লাগে না। Publisher শুধু topic-এর সঙ্গে কথা বলে। KMS কখনো queue-এ message পাঠায় না, তাই সেখানে `kms.amazonaws.com` principal হয় না।

## Question 17

Pattern হুবহু মান মেলায়, তাই `PAID` আর `paid` মেলে না। Pattern-এ শুধু দরকারি field থাকলেই চলে, তাই `detail-type` বা `orderId` কোনোটিই থাকা বাধ্যতামূলক নয়। Target-এর permission না থাকলে তা বোঝা যেত মেলার পরে, `FailedInvocations` metric-এ।

## Question 18

Default অবস্থায় EventBridge একটি target-এ 24 ঘণ্টা পর্যন্ত, সর্বোচ্চ 185 বার আবার চেষ্টা করে। সর্বোচ্চ বয়স কমালে 15 মিনিট পরে চেষ্টা থামে, আর dead-letter queue বাদ পড়া event-গুলো দেখার জন্য রেখে দেয়। Rule বন্ধ করতে একজন মানুষ লাগে, আর তখন event হারিয়ে যায়। Concurrency কমালে নতুন update পুরোনোগুলোর পেছনে আটকে থাকে। Replay আরও বেশি পুরোনো event পাঠায়।

## Question 19

Consumer সুস্থ, কিন্তু ছোট: বড় batch প্রতিটি invocation-এ বেশি কাজ করে, আর maximum concurrency বাড়ালে একসঙ্গে আরও বেশি invocation চলে। Database প্রায় অলস, তাই এই চাপ নিতে পারবে। Retention বাড়ালে অপেক্ষায় থাকা message থেকে যায়, কিন্তু process হয় না। কয়েক সেকেন্ডের visibility timeout duplicate তৈরি করে, অর্থাৎ কাজ আরও বাড়ে। কোনো message ব্যর্থ হচ্ছে না, তাই dead-letter queue খালিই থাকে।

## Question 20

কেউ লেখার আগেই দুই consumer `get_item` চালাতে পারে, আর দুজনেই কিছু পায় না। `attribute_not_exists(orderId)` সহ একটি `put_item` এক ধাপেই পরীক্ষা ও write করে, তাই একজনই সফল হয় এবং invoice বানায়। `ConsistentRead=True` আগে থেকেই সবচেয়ে কড়া read, কিন্তু দুটি call-এর মাঝের ফাঁক বন্ধ করতে পারে না। এলোমেলো অপেক্ষা error কমায়, কিন্তু অসম্ভব করে না। Loop সেই একই ফাঁক আবার তৈরি করে।

## Question 21

L3 construct, যাকে pattern-ও বলে, একটি উদ্দেশ্যের জন্য কয়েকটি resource একসঙ্গে তৈরি করে। `CfnService`-এর মতো L1 construct ঠিক একটি CloudFormation resource, যার প্রতিটি বিষয় হাতে লিখতে হয়। `cdk bootstrap` একটি bucket, repository ও role দিয়ে account-কে deployment-এর জন্য প্রস্তুত করে, application-এর resource বানায় না। Change set একটি stack-এর পরিবর্তনের preview, এটি template হিসেবে ব্যবহার করা যায় না।

## Question 22

`CodeDeployDefault.HalfAtATime` আটটির মধ্যে সর্বোচ্চ চারটি instance একসঙ্গে update করে, তাই চারটি কাজ চালিয়ে যায়। `CodeDeployDefault.OneAtATime`-ও নিয়মটি মানে, কিন্তু আটটি ধাপ লাগে। `CodeDeployDefault.AllAtOnce` সবচেয়ে দ্রুত, কিন্তু সব instance একই সময়ে বন্ধ করে। Canary configuration একটি Lambda alias-এর traffic সরায়, EC2-তে প্রযোজ্য নয়।

## Question 23

Last accessed information প্রতিটি service-এর জন্য দেখায় role শেষ কবে সেটি ব্যবহার করেছে, আর IAM কোনো setup ছাড়াই এটি রাখে। Simulator বলে policy কী allow করত, কী ব্যবহার হয়েছে তা নয়। Policy validation policy-র লেখায় error ও বেশি বিস্তৃত statement খুঁজে বের করে। CloudTrail-এর event history-তে শুধু শেষ 90 দিন থাকে, তাই ছয় মাসের উত্তর এতে মেলে না।

## Question 24

Default অপেক্ষার সময় 30 দিন, তাই পাঁচ দিন পরে key-টি তখনও আছে এবং deletion বাতিল করা যায়। এরপর key-টি disabled থাকে, তাই সেটি enable করতে হয়। নতুন key-র key material আলাদা, তাই alias যা-ই হোক, পুরোনো file খুলতে পারে না। মুছে ফেলা key-র কোনো backup KMS দেয় না। Rotation অপেক্ষার সময় শেষ করে না, আর এই অবস্থার key-তে তা করাও যায় না।

## Question 25

Gateway endpoint নিজের Region-এর S3 address-এর জন্য একটি route যোগ করে। অন্য Region-এর request কোনো route পায় না এবং timeout হয়, তাই NAT gateway-এর মতো আরেকটি পথ লাগে। Gateway endpoint-এর কোনো security group নেই। `aws:SourceVpce` সহ policy শুধু access সীমিত করে। `s3:ListBucket`-এর মতো permission না থাকলে `AccessDenied` আসে, timeout নয়।

## Question 26

Word filter হুবহু শব্দ আটকায়, যা নির্দিষ্ট নামের ছোট তালিকার জন্য উপযুক্ত। Contextual grounding check এমন উত্তর ধরে যা উৎস থেকে আসে না। সব product নিয়ে denied topic দিলে অনুমোদিত আলোচনাও আটকে যেত। Content filter ঘৃণা বা সহিংসতার মতো ক্ষতিকর বিষয় খোঁজে, আর product-এর নাম তার মধ্যে পড়ে না।

## Question 27

Stage-এ cache চালু করলে default অবস্থায় শুধু তার `GET` method-গুলো cache হয়। Usage plan client-এর জন্য limit ঠিক করে, caching-এ এর প্রভাব নেই। `Cache-Control: max-age=0` header নতুন উত্তর চায়, অর্থাৎ উল্টো কাজ করে। Cache পুরো stage-এর এবং একাধিক method-এর জন্য কাজ করে, `GET` method-গুলো থেকেই তা বোঝা যায়।

## Question 28

EKS Pod Identity-র জন্য প্রতিটি node-এ একটি agent লাগে, আর এটি Fargate pod সমর্থন করে না; IRSA সেখানে cluster-এর OIDC provider দিয়ে কাজ করে। Fargate-এর pod-এ আপনার কোনো node role থাকে না, আর এমন role সবার মধ্যে ভাগ হয়ে যেত। Access key সহ Secret মানে দীর্ঘমেয়াদি credential, যা অন্যরাও পড়তে পারে। Pod execution role image pull করার মতো কাজের জন্য, application-এর নিজের call-এর জন্য নয়।

## Question 29

Metric filter তৈরি হওয়ার পরে আসা event-ই কেবল গোনে, কিন্তু Logs Insights আগে থেকে জমা থাকা event খুঁজতে ও গুনতে পারে। Metric filter-এ অতীতের কোনো শুরুর সময় দেওয়া যায় না। Resolution ঠিক করে নতুন data কতটা সূক্ষ্ম হবে। CloudTrail AWS API call রেকর্ড করে, তাতে application-এর message থাকে না।

## Question 30

29 সেকেন্ডের integration timeout একটি default মান, আর Regional ও private REST API-র জন্য আরও বেশি চাওয়া যায়। শুধু এই পরিবর্তনেই client যেমন আছে তেমন থাকে। HTTP API সর্বোচ্চ 30 সেকেন্ড অপেক্ষা করতে পারে। Function তার নিজের timeout-এ থামছে না, তাই সেটি বাড়িয়ে কিছু বদলায় না। 202 ফেরত দেওয়া সাধারণত ভালো design, কিন্তু এই client পরে আবার জিজ্ঞাসা করতে পারে না।
