# Day 28: Targeted repair day

Bangla explanations for `day-28.md`. The questions stay in English, like the real exam.

## Question 1

Query sort key-র ক্রমে item ফেরত দেয়। `ScanIndexForward=False` সেই ক্রম উল্টে দেয়, তাই প্রথম item-টিই সবচেয়ে নতুন, আর `Limit=1` সেখানেই পড়া থামায়। শুধু limit আর strong consistency দিলে সবচেয়ে পুরোনো reading আসে, খরচও দ্বিগুণ হয়। Filter চলে item পড়ার পরে, তাই capacity বাঁচে না, আর আজ কোনো reading না থাকলে কিছুই পাওয়া যায় না। `Scan`-এর পুরো table জুড়ে কোনো ক্রম নেই, তাই অন্য রোগীর item-ও আসতে পারে।

## Question 2

Assume করা role ব্যবহারের সময় job-এর হাতে থাকে শুধু সেই role-এর permission, তাই লেখার জন্য job-এর মূল credentials-সহ আরেকটি client লাগে। Session লম্বা করলে credentials কতক্ষণ থাকবে তা বদলায়, কী করতে পারবে তা নয়। Trust policy ঠিক করে কে job-এর role assume করতে পারবে, আর হাসপাতালের account-এর কারও তা দরকার নেই। Permissions boundary কখনো access দেয় না।

## Question 3

Alarm বাজলে CodeDeploy deployment থামিয়ে alias-কে আগের সচল version-এ ফিরিয়ে নেয়, interval-এর বাকি সময়ের জন্য অপেক্ষা করে না। Alarm-এ automatic rollback চালু আছে, তাই কারও সিদ্ধান্তের দরকার নেই। আগের version এখনও আছে, তাই নতুন করে কিছু publish করতে হয় না, আর ত্রুটিপূর্ণ version-টিও মুছে ফেলা হয় না।

## Question 4

AWS AppConfig configuration-এর পরিবর্তন ধাপে ধাপে ছড়ায়, আর alarm বাজলে ফিরিয়ে নিতে পারে; application শুধু flag-টি পড়ে। Parameter-এ ধাপে ধাপে ছড়ানো বা alarm-এর সঙ্গে সংযোগ নেই, তাই scheduled function-টি বাড়তি code হয়ে দাঁড়ায়। Environment variable বদলালে function-এর configuration বদলায় এবং সব clinic-এ একসঙ্গে প্রভাব পড়ে। API Gateway-র canary release-এ API নতুন করে deploy করতে হয়, আর সেটি request বেছে নেয় এলোমেলোভাবে।

## Question 5

Lambda প্রতিটি invocation-এর জন্য একটি `REPORT` লাইন লেখে, আর তাতে `@initDuration` থাকে শুধু cold start হলে; তাই এই field গুনলেই cold start গোনা হয়। "Cold start" কথাটি log-এ নিজে থেকে আসে না। `@duration` ব্যবহার করলে সব invocation গোনা হয় এবং handler-এর সময় মাপা হয়। শেষ query-টি 20টি event দেখায়, কিছু হিসাব করে না।

## Question 6

এই API দুটি call-এর মাঝে কোনো history রাখে না, তাই application-কেই আগের কথাবার্তা জমা রেখে `messages`-এ আবার পাঠাতে হয়। `maxTokens` শুধু একটি উত্তরের দৈর্ঘ্য সীমিত করে। `bedrock-runtime` client পুনরায় ব্যবহার করলে connection-এর সময় বাঁচে, কথোপকথনের সঙ্গে এর সম্পর্ক নেই। Contextual grounding check উত্তরকে উৎসের লেখার সঙ্গে মিলিয়ে দেখে, স্মৃতি যোগ করে না।

## Question 7

Denied topic হলো একটি বিষয়ের বর্ণনা, তাই অন্য শব্দে করা অনুরোধও ধরা পড়ে। Word filter শুধু হুবহু শব্দ মেলায়, তাই বেশির ভাগ বাক্য এড়িয়ে যাবে। Sensitive information filter ব্যক্তিগত data খোঁজে, চিকিৎসার প্রশ্ন নয়। Contextual grounding check উত্তরকে উৎসের সঙ্গে মিলিয়ে দেখে, কোনো বিষয় বাদ দেয় না।

## Question 8

Maximum 100% হলে ECS কখনো 8টির বেশি task চালায় না, আর minimum 75% মানে 6টি সচল থাকে; তাই একবারে দুটি করে বদলায়। Minimum 100% আর maximum 200% হলে পুরোনো task থামার আগেই বাড়তি task-এর জায়গা লাগে। Maximum 200%-ও এমন capacity ধরে নেয় যা cluster-এ নেই। Minimum 60% মানে 4.8টি task, উপরের দিকে round করলে 5টি, যা প্রয়োজনীয় 6-এর কম।

## Question 9

TTL পেছনে পেছনে item মোছে, সাধারণত কয়েক দিনের মধ্যে; তাই `expiresAt`-কে বর্তমান সময়ের সঙ্গে মিলিয়ে দেখার কাজ application-কেই করতে হবে। DynamoDB মানটি সেকেন্ডে চায়; মিলিসেকেন্ড দিলে সেটি বহু দূর ভবিষ্যতের তারিখ হয়ে যায়। TTL-এর মোছায় write capacity লাগে না, তাই বাড়ালে কিছু বদলায় না। Strong consistency সর্বশেষ অবস্থা দেখায়, আর সেখানে item-টি তখনও আছে।

## Question 10

প্রতিটি query-র key condition expression-এ partition key সমান (equals) শর্তসহ থাকতেই হবে, অথচ এখানে `clinicId` আছে শুধু filter-এ। দুটি শর্তই filter-এ রাখলে কোনো key condition-ই থাকবে না। Sort key-তে `begins_with` আর `BETWEEN` দুটিই চলে, তাই একটির জায়গায় অন্যটি দিলে বাদ পড়া অংশটি যোগ হয় না। `ValidationException` মানে request-টিই ভুল, তাই retry করলেও একইভাবে ব্যর্থ হবে।

## Question 11

User pool যখন token দেয়, তখন pre token generation trigger চলে, তাই সেটি table পড়ে claim যোগ করতে পারে। Pre sign-up trigger একবারই চলে, নিবন্ধনের সময়; পরের পরিবর্তন ধরা পড়বে না। Identity pool token-এর বদলে AWS credentials দেয়, API-র জন্য claim যোগ করে না। Lambda authoriser API-তে request যাচাই করে, user pool-এর sign করা token বদলাতে পারে না।

## Question 12

Traffic সরানো যায় শুধু alias-এর পেছনে থাকা published version-গুলোর মধ্যে। `AutoPublishAlias` থাকলে SAM নিজেই version publish করে alias হালনাগাদ করে। SAM নিজেই CodeDeploy-এর resource তৈরি করে, তাই `appspec.yml` লাগে না। নতুন code একই function-এর নতুন version, দ্বিতীয় function নয়। Provisioned concurrency cold start ঠেকায়, আর `$LATEST`-এ সেটি বসানোই যায় না।

## Question 13

Page-টির partition key একই, শুধু অন্য ক্রমে strongly consistent read দরকার। এটি শুধু local secondary index-ই দেয়, আর table-এর সঙ্গে একসঙ্গে এখনও সেটি তৈরি করা যায়। Global secondary index-এর key যা-ই হোক, সেটি সব সময় eventually consistent। তাতে `ConsistentRead` দিয়ে query করলে request বাতিল হয়। Stream দ্বিতীয় table-টি দেরিতে হালনাগাদ করে, আর বাড়তি code-ও সামলাতে হয়।

## Question 14

Index-এর নিজস্ব ARN আছে, তাই table-এর permission `byWard`-এর query-তে খাটে না। `dynamodb:QueryIndex` নামে কোনো action নেই, কারণ `Query` দুটির জন্যই। Table-এর ARN-এ আরও action দিলেও index অন্তর্ভুক্ত হয় না, আর least privilege-ও ভাঙে। Function-এর resource-based policy ঠিক করে কে সেটি invoke করবে, function কী ডাকতে পারবে তা নয়।

## Question 15

`kms:ViaService` থাকলে key-টি শুধু নির্দিষ্ট service-এর মাধ্যমে আসা request-এ চলে, তাই role সরাসরি ডাকলে ব্যর্থ হয়। `aws:SecureTransport` শুধু TLS আছে কি না দেখে, যা সরাসরি KMS call-এও থাকে। Encryption context গোপন নয়, তাই role সরাসরি call-এও সেটি পাঠাতে পারে। `kms:Decrypt`-এর grant দিলে role ঠিক সেই সরাসরি access-ই পেয়ে যায়, যেটি দেওয়া যাবে না।

## Question 16

S3 function-টিকে asynchronous-ভাবে invoke করে, তাই code ছাড়াই Lambda ফলসহ একটি record on-success destination-এ পাঠাতে পারে। Dead-letter queue-তে যায় শুধু ব্যর্থ event। Event source mapping উল্টো দিকে কাজ করে, অর্থাৎ Lambda queue থেকে পড়ে। আরেকটি S3 notification যায় file আসার সময়, তখনও transcript তৈরিই হয়নি।

## Question 17

Mapping সর্বোচ্চ 50টি copy চালাতে চায়, অথচ function দেয় মাত্র 5টি; তাই অনেক batch throttle হয়ে queue-তে ফেরে, আর receive-এর সংখ্যা ফুরিয়ে যায়। দুটি মান সমান হলে function যতটা সামলাতে পারে Lambda তার বেশি message নেয় না। Visibility timeout কমালে message আরও তাড়াতাড়ি তৃতীয় receive-এ পৌঁছায়। Provisioned concurrency environment প্রস্তুত রাখে, 5-এর সীমা বাড়ায় না। Maximum concurrency বাড়ালে throttling আরও বাড়ে; `Errors` 0 থাকে কারণ throttle হওয়া batch-এ code চলেই না, সেগুলো গোনে `Throttles`।

## Question 18

Function-টি Lambda-র নিজস্ব network-এ চলে, তাই তার request `vpce-0a1b2c3d` হয়ে আসে না, আর explicit deny কার্যকর হয়। একই account-এ role-এর allow-ই যথেষ্ট, bucket policy-তে আলাদা `Allow` লাগে না। Endpoint ব্যবহার করা এমন কোনো permission নয় যা role-এর থাকে। Deny-টি সবার জন্য নয়, কারণ condition-এর জন্য endpoint হয়ে আসা request বাদ যায়।

## Question 19

`sam local start-lambda` Lambda API-র মতো আচরণ করা একটি local endpoint দেয়, তাই SDK client সেটিকে ডাকতে পারে। `sam local start-api` দেয় `/courses`-এর মতো HTTP route, যা Lambda-র SDK client ব্যবহার করতে পারে না। `sam local invoke` function একবার চালায়, কোনো endpoint দেয় না। `sam remote invoke` AWS-এ deploy করা function-কে ডাকে।

## Question 20

S3 notification শুধু standard queue আর topic সমর্থন করে, কিন্তু EventBridge rule message group ID-সহ FIFO queue-তে event পাঠাতে পারে। FIFO queue-এর নাম `.fifo` দিয়ে শেষ হতেই হয়, আর queue-এর ধরন পরে বদলানো যায় না। Access policy-তে permission দিলেও অসমর্থিত destination ব্যবহারযোগ্য হয় না। Versioning object-এর পুরোনো copy রাখে, event-এ এর প্রভাব নেই।

## Question 21

Table-এ প্রতিটি write-এর সঙ্গে global secondary index-ও হালনাগাদ হতে হয়। Index-এর write capacity কম হলে DynamoDB table-এর write-ও throttle করে। Local secondary index-এর নিজস্ব capacity নেই, তাই আলাদা করে 100% দেখাতে পারত না। Read খরচ করে read capacity, কখনো write capacity নয়। Adaptive capacity একই table বা index-এর ব্যস্ত partition-কে সাহায্য করে, একটির capacity নিয়ে অন্যটিকে দেয় না।

## Question 22

Assistant কখনো কখনো বানানো নাম প্রস্তাব করে, আর আক্রমণকারীরা এমন নামেই package নিবন্ধন করে; তাই developer-এর স্বাধীন প্রমাণ দরকার। Assistant-এর নিজের উত্তর স্বাধীন প্রমাণ নয়। Version pin করলে build একই রকম থাকে, কিন্তু ক্ষতিকর package-ও pin হয়ে যায়। Layer শুধু code-এর packaging বদলায়, সেটি তখনও function-এর permission নিয়েই চলে।

## Question 23

প্রতিটি tool-এর আলাদা, সীমিত role থাকলে code বা model যা-ই করুক, timetable function booking মুছতে পারে না। System prompt model-কে প্রভাবিত করে, function কী ডাকতে পারবে তা সীমিত করে না। TLS বাধ্যতামূলক করলে চলাচলের সময় data সুরক্ষিত থাকে, permission আগের মতোই থেকে যায়। Prompt attack filter লেখা যাচাই করে, tool-এর code-এর ভুল ঠেকাতে পারে না।

## Question 24

`AfterAllowTestTraffic` চলে তখন, যখন test listener নতুন task-গুলোতে request পাঠাচ্ছে, কিন্তু গ্রাহকেরা এখনও সেখানে পৌঁছায়নি। `BeforeInstall`-এর সময় নতুন task-ই থাকে না। `AfterAllowTraffic` চলে গ্রাহকদের নতুন version-এ সরানোর পরে। `ValidateService` হলো EC2 deployment-এর hook, Amazon ECS-এ নেই।

## Question 25

Active tracing চালু করলে Lambda function-এর segment রেকর্ড করে, আর AWS SDK instrument করলে প্রতিটি DynamoDB call-এর জন্য একটি subsegment যোগ হয়। Metadata আগে থেকে থাকা trace-এ তথ্য যোগ করে, কিছু মাপে না। DynamoDB Streams item-এর পরিবর্তন জানায়, call-এর সময় নয়। Active tracing চালু থাকলে Lambda নিজেই daemon চালায়।

## Question 26

5 KB-র item-কে 8 KB ধরা হয়, অর্থাৎ strongly consistent read-এ 2 unit। Transactional read-এ দ্বিগুণ লাগে, তাই প্রতি item-এ 4 unit, আর 4 x 40 = 160। 40 হলো eventually consistent read-এর হিসাব, 80 strongly consistent read-এর। উপরের দিকে round না করে 1.25 unit ধরলে 100 আসে।

## Question 27

Permissions boundary আর service control policy ঠিক করে role সর্বোচ্চ কতটা করতে পারে; তাই সেখানে যে action নেই, `Deny` না থাকলেও তা বাতিল হয়। একই account-এ role-এর নিজের policy-ই যথেষ্ট, queue-এর policy-তে নাম থাকার দরকার নেই। Trust policy বলে কে role assume করতে পারবে, `sqs:SendMessage` সেখানে থাকার কথা নয়। Role সব সময় temporary credentials দিয়েই কাজ করে।

## Question 28

Key schema বদলালে table-টি replace হয়, আর তখন পুরোনো resource-এর কী হবে তা ঠিক করে `UpdateReplacePolicy: Retain`। `DeletionPolicy`-র মান যা-ই হোক, সেটি খাটে stack মুছলে বা template থেকে resource সরালে। Termination protection শুধু পুরো stack মোছা ঠেকায়। `DependsOn` resource তৈরির ক্রম বদলায়।

## Question 29

দুটি নিয়ন্ত্রণই model-এর বাইরে কাজ করে: code যাচাই করা token থেকে পরিচয় নেয়, আর রোগী নিজে নিশ্চিত না করলে কিছুই বাতিল হয় না। Model যে ID দেয়, সেই একই injection-এর লেখা তা বদলে দিতে পারে। Injection তো system prompt-কেই অকার্যকর করার চেষ্টা করে। Temperature উত্তরের বৈচিত্র্য বদলায়, tool কী করতে পারবে তা নয়।

## Question 30

Encrypted queue-তে message রাখতে হলে SNS-কে KMS key ব্যবহার করতে পারতে হবে, তাই key policy-তে `sns.amazonaws.com` service principal-কে allow করতে হয়। SQS message গ্রহণ করে, topic-এ কিছু publish করে না, তাই সেখানে `sqs.amazonaws.com`-এর permission লাগে না। Permission না থাকা সাময়িক error নয়, তাই retry-তে লাভ নেই। Raw delivery শুধু message-এর format বদলায়।
