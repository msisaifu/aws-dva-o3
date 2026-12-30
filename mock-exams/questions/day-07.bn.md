# Day 7: Week 1 review and mini-project

Bangla explanations for `day-07.md`. The questions stay in English, like the real exam.

## Question 1

Transaction-এর অনুমতি আসে তার ভেতরের operation-গুলোর permission থেকে, এখানে একটি put আর একটি update; policy-তে যে নাম লেখা আছে, সেই নামে কোনো IAM action নেই। Table-এর ARN লিখে দিলেও ভুল action-টিই থেকে যায়। `BatchWriteItem` আলাদা operation, তার নিজস্ব permission আছে। DynamoDB-র সব action allow করলে কাজ হতো, কিন্তু তাতে table মুছে ফেলার অনুমতিও দেওয়া হতো।

## Question 2

Low-level client DynamoDB-র নিজস্ব format ব্যবহার করে, যেখানে প্রতিটি attribute-এর মানের সঙ্গে তার type লিখতে হয়। `Table` resource এই রূপান্তর নিজেই করে দিত। Item অবশ্যই dictionary হতে হবে, তাই JSON string দিলেও একই যাচাইয়ে ব্যর্থ হয়। Base64 ব্যবহার হয় binary মানের জন্য, আর এখানে তা তখনও সাধারণ string-ই থাকে। SDK নিজেই parameter প্রত্যাখ্যান করেছে, তাই কোনো permission যাচাই হয়নি।

## Question 3

EventBridge detail অংশটি আগে থেকেই parse করা object হিসেবে পাঠায়, তাই আবার parse করতে গেলে ব্যর্থ হয়। এটি Base64-এ encode করা থাকে না। Record-এর তালিকায় body থাকা SQS event-এর গঠন, আর record-এ SNS message থাকা SNS event-এর গঠন, তাই এখানে দুটির কোনোটিই নেই।

## Question 4

`UpdateItem` এক request-এই শুধু উল্লেখ করা attribute-গুলো বদলায়। Put পুরো item বদলে দেয়, আর item আছে কি না সেই condition শুধু ঠিক করে বদলটি হবে কি না। পড়ে আবার লিখতে দুটি request লাগে, আর মাঝখানে হওয়া কোনো পরিবর্তন মুছে যেতে পারে। Put request-এর batch-ও পুরো item বদলে দেয়।

## Question 5

একই event type-এর জন্য prefix মিলে যায় এমন দুটি notification S3 গ্রহণ করে না। SNS-এ একটি notification পাঠালেই সমাধান হয়, কারণ topic প্রতিটি subscriber-কে একটি করে copy দেয়। Versioning object-এর পুরোনো copy রাখে, notification-এ তার প্রভাব নেই। এক queue-এ দুটি consumer থাকলে তারা message ভাগ করে নেয়, তাই প্রতিটি ছবি শুধু একটি function-এ যেত। লম্বা prefix দিলেও overlap থেকে যায়, আর বেশিরভাগ ছবি বাদ পড়ত।

## Question 6

Code upload করলে শুধু সম্পাদনাযোগ্য copy-টি বদলায়। Publish করলে নতুন একটি স্থির version তৈরি হয়, আর alias সরালে কোনো client না বদলেই তা release হয়। Publish করা version সম্পাদনা করা যায় না। Client-দের `$LATEST`-এ পাঠালে পরীক্ষা না করা প্রতিটি upload তাদের কাছে পৌঁছে যেত। Alias নিজে থেকে সরে না, আর কোনো alias যে version ব্যবহার করছে Lambda তা মুছতে দেয় না।

## Question 7

HTTP API default-এ payload format 2.0 ব্যবহার করে, যেখানে method থাকে `requestContext`-এর ভেতরে, উপরের স্তরে নয়। Developer সেখান থেকে পড়তে পারেন, অথবা integration-এর জন্য format 1.0 বেছে নিতে পারেন। Request function পর্যন্ত পৌঁছেছে, তাই route আর stage কাজ করছে। HTTP API Lambda-কে synchronous-ভাবে invoke করে। CORS setting response header যোগ করে, event বদলায় না।

## Question 8

Throttling আর server error সাময়িক, তাই একটু অপেক্ষার পর একই request সফল হতে পারে। Policy না বদলানো পর্যন্ত deny হওয়া request deny-ই হবে। Parameter ঠিক না করা পর্যন্ত ভুল request প্রতিবার একইভাবে ব্যর্থ হয়। Caller অপেক্ষা করেছে বলে অনুপস্থিত resource সাধারণত চলে আসে না।

## Question 9

9 KB-র প্রতিটি item উপরের দিকে round হয়ে 12 KB হয়, অর্থাৎ 4 KB-র 3 unit। Strongly consistent read-এর জন্য তা 3 x 120 = 360, আর eventually consistent read-এর জন্য তার অর্ধেক, 180। Item-এর আকার round না করলে 135 আসে। 540 আসে 1 KB-র unit ধরলে, কিন্তু সেটি write unit-এর আকার।

## Question 10

Warm invocation একই environment আবার ব্যবহার করে, আর `/tmp`-এর file সেখানে থেকে যায়, তাই অনেকবার চলার পর default 512 MB ভরে যায়। প্রতিটি file মুছে দিলে জায়গা খালি থাকে। Memory আর ephemeral storage আলাদা setting। Handler-এর বাইরের code প্রতি environment-এ একবার চলে, event জানার আগেই। চলার সময় function layer-এ লিখতে পারে না।

## Question 11

অসমাপ্ত upload-এর part-গুলো জমা থাকে এবং তার জন্য খরচ হয়, কিন্তু সেগুলো object হিসেবে দেখা যায় না। Lifecycle rule কোনো code ছাড়াই নির্দিষ্ট দিন পরে সেগুলো মুছে দিতে পারে। সম্পূর্ণ object অন্য class-এ সরালে পড়ে থাকা part-এ কোনো প্রভাব পড়ে না। Scheduled function কাজ করত, কিন্তু সেই code রক্ষণাবেক্ষণ করতে হয়। একটি PUT-এর সীমা 5 GB, আর ব্যর্থ হলে পুরোটা আবার শুরু করতে হয়।

## Question 12

API key-সহ usage plan আর request validation হলো REST API-র feature। HTTP API-তে built-in JWT authoriser আছে, Lambda proxy integration চলে, আর CORS-এর সহজ setting আছে; তাই ওই তিনটি শর্তের কারণে HTTP API বাদ পড়ে না।

## Question 13

SDK client তার নিজের read timeout শেষ হলে আর অপেক্ষা করে না, boto3-তে যা default-এ 60 সেকেন্ড; তারপর retry করে, ফলে function আবার শুরু হয়। Read timeout বাড়ালে প্রথম call-টিই শেষ হতে পারে। Function নিজে timeout হচ্ছে না, তাই তার setting কারণ নয়। Reserved concurrency 1 করলে retry-গুলো throttle হতো, কিন্তু application তবুও ফলাফল পেত না। চেষ্টার সংখ্যা বাড়ালে function আরও বেশিবার শুরু হতো।

## Question 14

Memory setting বাড়ালে Lambda function-কে বেশি CPU দেয়, তাই memory পুরো ব্যবহার না হলেও CPU-নির্ভর কাজ আগে শেষ হয়। Memory কমালে CPU-ও কমে, ফলে function আরও ধীর হয়। লম্বা timeout ধীর run-কে চলতে দেয়, দ্রুত করে না। Provisioned concurrency cold start দূর করে, কিন্তু এখানে warm run-ও সমান ধীর।

## Question 15

Regional custom domain-এর certificate API-র নিজের Region-এ থাকতে হয়। শুধু edge-optimised domain `us-east-1` ব্যবহার করে, তাই আগের certificate বেছে নেওয়া যাবে না। Domain-এর TLS API Gateway-তে শেষ হয়, আর Lambda function-এ certificate-এর কোনো setting নেই। S3-তে file রাখা যায়, কিন্তু API Gateway certificate নেয় ACM থেকে।

## Question 16

Global secondary index-এর নিজস্ব capacity আছে, আর table-এর যে write তাকে প্রভাবিত করে, তা index-এও লিখতে হয়। Index তাল মেলাতে না পারলে table-এর write throttle হয়। Table-এর নিজের অনেক capacity অব্যবহৃত আছে। Global secondary index strongly consistent read সমর্থন করে না, আর সমস্যাটি read-এরও নয়। Transactional write দ্বিগুণ write capacity ব্যবহার করে।

## Question 17

Presigned URL-এর permission হলো যে identity sign করেছে তার permission, এখানে function-এর role। URL তৈরি করতে S3-কে call করতে হয় না, তাই permission না থাকাটা ধরা পড়ে client upload করার সময়। User-দের AWS identity দরকার নেই, URL-এর উদ্দেশ্যই সেটি। URL সঙ্গে সঙ্গেই ব্যর্থ হচ্ছে, তাই মেয়াদ কারণ নয়। Function-এর resource-based policy ঠিক করে কে তাকে invoke করতে পারবে।

## Question 18

নতুন object হোক বা overwrite, S3-তে strong read-after-write consistency আছে, তাই সফল write-এর পরের read নতুন content-ই দেয়। Backoff-সহ loop এমন সমস্যার সমাধান, যা এখানে নেই। Versioning পুরোনো কপি রাখে, write কত তাড়াতাড়ি দেখা যাবে তাতে প্রভাব ফেলে না। `ConsistentRead` DynamoDB-র read-এর parameter, `get_object` এটি নেয় না।

## Question 19

Proxy integration-এ function-কে প্রতিটি response-এ CORS header দিতে হয়; error-এর অংশে তা নেই, তাই browser page-কে response দেখতে দেয় না। Header ছাড়া 200 ফেরত দিলেও আটকে যেত, আর ব্যর্থতাও আড়াল হতো। সফল call-গুলো প্রমাণ করে preflight আগে থেকেই কাজ করছে। Body অবশ্যই string হতে হবে, object দিলে 502 আসত।

## Question 20

TTL সংখ্যাটিকে সেকেন্ডের Unix time হিসেবে পড়ে, তাই মিলিসেকেন্ডের মান হাজার হাজার বছর পরের তারিখ হয়ে যায়। Attribute-টি সংখ্যা হতে হবে, তারিখের string নয়। Stream TTL-এর delete নথিভুক্ত করতে পারে, কিন্তু delete-এর জন্য stream দরকার নেই। TTL-এর delete table-এর write capacity ব্যবহার করে না।

## Question 21

Message পাঠায় S3 নিজে, তাই queue-এর access policy-তে S3 service-কে সেই অনুমতি দিতে হবে, সবচেয়ে ভালো হয় bucket-এর ARN আর account দিয়ে সীমিত করলে। Consumer-এর role queue থেকে পড়ার জন্য, S3 কী করতে পারবে তার জন্য নয়। Bucket policy নিয়ন্ত্রণ করে bucket-এ access। S3 event notification সরাসরি destination হিসেবে FIFO queue সমর্থন করে না।

## Question 22

সচল worker timeout শেষ হওয়ার আগেই বারবার `ChangeMessageVisibility` call করে, তাই তার message লুকানো থাকে; crash করা worker আর call করে না, তাই 5 মিনিটের মধ্যে message ফিরে আসে। Timeout 3 ঘণ্টা হলে crash-এর পর কাজ আবার শুরু হতে 3 ঘণ্টা পর্যন্ত দেরি হতো। পাওয়ামাত্র message মুছে দিলে worker crash করলে কাজটি হারিয়ে যায়। Delivery delay শুধু প্রথম delivery পিছিয়ে দেয়।

## Question 23

Report তৈরি হওয়ার অনেক আগেই integration timeout হয়, তাই API-র উচিত কাজটি গ্রহণ করে সঙ্গে সঙ্গে উত্তর দেওয়া এবং client-কে পরে ফলাফল দেখতে দেওয়া। Function আগে থেকেই শেষ হচ্ছে, তাই function-এর timeout বাড়ালে কিছু বদলায় না। যে response কখনো আসে না, caching তাতে সাহায্য করতে পারে না। HTTP API-তে সর্বোচ্চ 30 সেকেন্ড, যা এখানেও যথেষ্ট নয়।

## Question 24

Sort key তারিখ দিয়ে শুরু, তাই key condition শুধু ওই মাসের note পড়ে, আর forward order বন্ধ করলে নতুনগুলো আগে আসে। শুধু user দিয়ে query করলে সব মাস পড়া হয় এবং তার খরচ লাগে। Scan filter করার আগে পুরো table পড়ে, আর তাতে সাজানোর দিক ঠিক করা যায় না। `GetItem`-এর জন্য পুরো primary key লাগে এবং এটি একটি item ফেরত দেয়।

## Question 25

Default-এ EventBridge সর্বোচ্চ 24 ঘণ্টা ও 185 বার চেষ্টা করে, তারপর target-এ dead-letter queue না থাকলে event ফেলে দেয়। Retry-র সময় 24 ঘণ্টার বেশি করা যায় না, তাই দুই দিনের outage শুধু retry দিয়ে সামলানো যায় না। চেষ্টার সংখ্যা বাড়ালেও তা 24 ঘণ্টা পরেই শেষ হয়। Dead-letter queue অবশ্যই standard queue হতে হবে, তাই FIFO queue গ্রহণ করা হয় না।

## Question 26

Code প্রতিটি error ধরে ফেলে এবং কিছু ফেরত দেয় না; Lambda একে পুরো সফলতা ধরে, তাই গোটা batch মুছে দেয়। Function-কে ব্যর্থ message-গুলোর ID `batchItemFailures`-এ ফেরত দিতে হবে। যেসব message queue-এ ফিরে আসে, receive count শুধু তাদের জন্যই গুরুত্বপূর্ণ, আর এগুলো ফিরে আসে না। Delete permission না থাকলে message আবার ফিরে আসত, হারিয়ে যেত না। SQS-এর ক্ষেত্রে dead-letter queue থাকে source queue-এ।

## Question 27

শুধু local secondary index strongly consistent read সমর্থন করে, আর এটি কেবল table তৈরির সময়ই বানানো যায়, তাই data নতুন table-এ সরাতে হবে। একই কারণে index-টি আগের table-এ যোগ করা যায় না। Global secondary index asynchronous-ভাবে update হয় এবং strongly consistent read প্রত্যাখ্যান করে। তাতে বেশি attribute project করলেও consistency বদলায় না।

## Question 28

প্রতিটি execution environment-এ variable-টির নিজস্ব copy থাকে, আর environment যেকোনো সময় সরিয়ে ফেলা হয়, তাই ভাগ করা state function-এর বাইরে রাখতে হবে। DynamoDB-র atomic update সবাই ভাগ করে ব্যবহার করে। `/tmp`-এর file-ও একটি environment-এরই। Layer চলার সময় শুধু পড়া যায়। একবারে একটি environment থাকলে ভিন্ন ভিন্ন total দেখা বন্ধ হতো, কিন্তু সেই environment বদলালে গণনা তখনও হারিয়ে যেত।

## Question 29

View আগে থেকেই নথিভুক্ত থাকলে condition ব্যর্থ হয় এবং পুরো transaction বাতিল হয়, তাই count আবার বদলায় না। `SET` রূপটিও প্রতিবার চলার সময় এক যোগ করে। Page আছে কি না সেই যাচাই প্রতিটি duplicate-এর জন্যও সফল হয়। লম্বা visibility timeout কিছু পুনরাবৃত্তি ঠেকায়, কিন্তু standard queue তবুও একটি message একাধিকবার দিতে পারে।

## Question 30

Call-টি করে attachment function, তাই তার নিজের role-এই permission দরকার। ব্যর্থ message-গুলো dead-letter queue-এ অপেক্ষা করছে, আর redrive সেগুলো process হওয়ার জন্য ফেরত পাঠায়। Notes function-এর role আলাদা এবং এটি এই update করে না। আরও বেশি চেষ্টা একইভাবে ব্যর্থ হতো, আর আগেই সরে যাওয়া message ফিরিয়ে আনত না। Deny হওয়া write-এর সঙ্গে read consistency-র কোনো সম্পর্ক নেই।
