# Day 6: S3 and event-driven integration

Bangla explanations for `day-06.md`. The questions stay in English, like the real exam.

## Question 1

One Zone-IA data একটি Availability Zone-এ রাখে বলে এর খরচ Standard-IA-র চেয়ে কম। আবার তৈরি করা যায় এমন data-র জন্য এটি গ্রহণযোগ্য। S3 Standard ঘন ঘন ব্যবহারের জন্য। Standard-IA-তে বাড়তি সহনশীলতার দাম দিতে হয়, যা এখানে দরকার নেই। Deep Archive থেকে object আনতে কয়েক ঘণ্টা লাগে।

## Question 2

Object লেখার সময়ই user metadata ঠিক হয়, তাই বদলাতে হলে object copy করতে হয়। নতুন metadata দিয়ে একই জায়গায় copy করা যায়। Lifecycle rule object সরায় বা মেয়াদ শেষ করে, metadata বদলায় না। Versioning পুরোনো copy রাখে, কিন্তু সংরক্ষিত version edit করা যায় না। Metadata নতুন করার মতো কোনো rename S3-তে নেই।

## Question 3

AWS Budgets একটি managed সুবিধা, যা খরচকে একটি সীমার সঙ্গে তুলনা করে email-এ সতর্কবার্তা পাঠায়। Lambda function দিয়েও একই কাজ হয়, কিন্তু code লিখতে ও দেখাশোনা করতে হয়। Reminder-এর ক্ষেত্রে কাউকে নিজে দেখতে হয়। IAM policy action আটকাতে পারে, কিন্তু খরচের হিসাব রাখে না বা email পাঠায় না।

## Question 4

সাধারণ delete করলে একটি delete marker যোগ হয়, আর পুরোনো version-গুলো থেকে যায়। তাই marker সরালে সর্বশেষ version আবার current হয়। Versioning suspend করলে শুধু পরের write-এ প্রভাব পড়ে, marker থেকেই যায়। খালি object upload করলে সেটিই current version হয়ে যেত। Object-টি কখনো Glacier storage class-এ নেওয়া হয়নি।

## Question 5

Asynchronous invocation-এ on-success destination কোনো code ছাড়াই ফলাফলসহ একটি record SQS-এর মতো target-এ পাঠায়। Dead-letter queue শুধু ব্যর্থ event পায়। Event source mapping উল্টো দিকে কাজ করে, queue থেকে function-এ। `RequestResponse` দিলে caller ফলের জন্য অপেক্ষা করে, queue-তে কিছু যায় না।

## Question 6

Customer managed key দিয়ে SSE-KMS ব্যবহার করলে key policy দলের নিয়ন্ত্রণে থাকে, আর key-র ব্যবহার AWS CloudTrail-এ record হয়। SSE-S3 পুরোটাই S3 পরিচালনা করে, তাই bucket policy বা versioning যা-ই হোক, ঠিক করার মতো কোনো key policy নেই। SSE-C-তে application-কে key রাখতে হয় এবং প্রতিটি request-এ পাঠাতে হয়।

## Question 7

Reserved concurrency একটি function-এর একসঙ্গে কতগুলো run চলবে তার সীমা দেয়। তাই মান 0 দিলে নতুন সব run থেমে যায়, আর পরে সহজেই ফেরানো যায়। Timeout 1 সেকেন্ড দিলেও function চালু হয় এবং email পাঠিয়ে ফেলতে পারে। Provisioned concurrency শুধু environment প্রস্তুত রাখে; সেটি না থাকলেও function চাহিদামতো চলে। Function মুছে ফেললে configuration হারিয়ে যায়।

## Question 8

SQS-এর একটি message সর্বোচ্চ 1 MiB হতে পারে। তাই প্রচলিত উপায় হলো payload S3-তে রেখে শুধু তার ঠিকানা পাঠানো। Batch-এরও মোট আকারের সীমা আছে, আর consumer-কে image আবার জোড়া লাগাতে হতো। Queue-এর maximum message size service-এর সীমার উপরে নেওয়া যায় না। FIFO queue-তেও message-এর আকারের সীমা একই।

## Question 9

Message receive করলেই SQS সেটি মুছে ফেলে না। তাই worker-কে `delete_message` call করতে হবে, নইলে message আবার দৃশ্যমান হয় এবং receive count বাড়ে। `WaitTimeSeconds` 0 করলে শুধু long polling বন্ধ হয়। `maxReceiveCount` বা timeout 12 ঘণ্টায় বাড়ালে DLQ-তে যেতে দেরি হয়, কিন্তু message ফিরে আসতেই থাকে।

## Question 10

একটি list-এর মানগুলো পরস্পরের বিকল্প, আর pattern-এর প্রতিটি field মিলতে হয়। তাই `NZ`-এর `OrderChanged` event মেলে। Pattern-এ যে field নেই, যেমন `total`, সেটি উপেক্ষা করা হয়। `US`-এর event দেশের জায়গায় মেলে না, আর `OrderCancelled` type-এর list-এ নেই। `country` ছাড়া event মেলে না, কারণ pattern-এ সেটি থাকতেই হবে।

## Question 11

Proxy integration-এ body একটি raw string হিসেবে আসে, তাই field পড়ার আগে `json.loads` দিয়ে parse করতে হয়। Client title পাঠায় body-তে, তাই সেটি `queryStringParameters`-এ নেই। Header-এ সরালে অকারণে প্রতিটি client বদলাতে হয়। Proxy integration request-এর আকার বদলাতে mapping template ব্যবহার করে না।

## Question 12

Default অবস্থায় SNS message-কে নিজের JSON-এর ভেতরে মুড়ে দেয়। Raw message delivery সেই মোড়ক সরিয়ে দেয়, তাই queue ঠিক publish করা message-টিই পায়। Deduplication হলো FIFO queue-তে একই message বারবার আসা ঠেকাতে। Filter policy ঠিক করে কোন message পৌঁছাবে, format বদলায় না। অন্য ধরনের queue নিলেও মোড়কটি থাকত।

## Question 13

Archive bus-এর event জমা রাখে, আর replay নির্দিষ্ট সময়ের event আবার পাঠায়। Dead-letter queue-তে শুধু সেই event থাকে যা পৌঁছানো যায়নি, অথচ এগুলো পৌঁছেছিল, পরে ভুলভাবে process হয়েছে। Retry-ও শুধু ব্যর্থ delivery-র জন্য। দ্বিতীয় rule দিলে প্রতিটি নতুন event দুবার পৌঁছাত, কিন্তু কিছুই জমা থাকত না।

## Question 14

Presigned URL শুধু sign করা operation-টির জন্যই বৈধ, তাই `get_object`-এর URL দিয়ে upload করা যায় না। `put_object` sign করলে upload করা যায়, যদি যে sign করছে তার permission থাকে। URL-এর মেয়াদ শেষ হলে অন্য error আসে, তাই `ExpiresIn` বদলে লাভ নেই। ব্যবহারকারীদের AWS credentials লাগে না। Multipart upload client বেছে নেয়, এটি bucket-এর setting নয়।

## Question 15

`UpdateItem`-এর `ADD` atomic, তাই একই সময়ের সব view একটি করে request-এই গোনা হয়। আগে পড়ে তারপর `PutItem` করলে দুজন পাঠক একসঙ্গে এলে কিছু গণনা হারায়। `version` যাচাই করা নিরাপদ, কিন্তু ব্যস্ত item-এ তাতে বাড়তি read ও অনেক retry লাগে। `TransactWriteItems`-এ দ্বিগুণ write capacity খরচ হয়, অথচ একটিমাত্র পরিবর্তনে কোনো সুবিধা নেই।

## Question 16

প্রতিটি overwrite পুরোনো copy-কে noncurrent version হিসেবে রেখে দেয়। বাধা পাওয়া upload-এর part-ও থেকে যায়, আর না সরানো পর্যন্ত তার বিল আসে। এই দুটি rule দুটিই পরিষ্কার করে। Current object Deep Archive বা Intelligent-Tiering-এ সরালে শুধু ব্যবহৃত 1 TB-তে প্রভাব পড়ে। Current version-এর মেয়াদ শেষ করালে চালু data-ই মুছে যেত।

## Question 17

Handler-এর বাইরের code প্রতিটি environment-এ একবারই চলে, তাই একই environment-এর পরের request আগের request-এর যোগ করা জিনিস `basket`-এ দেখতে পায়। Customer-এর data handler-এর ভেতরে বা DynamoDB-র মতো data store-এ রাখতে হবে। Execution role AWS service-এর access নিয়ন্ত্রণ করে, variable-এর নয়। Invocation type বা concurrency limit আলাদা request-এর data মেশায় না।

## Question 18

Filter policy default হিসেবে message attribute দেখে, আর এই message-গুলোতে কোনো attribute নেই, তাই কিছুই মেলে না। Scope বদলে message body করলে SNS JSON-এর `country` দেখে। Raw message delivery পৌঁছানো message-এর format বদলায়, filtering নয়। Filter policy subscription-এর সঙ্গে থাকে, topic-এর সঙ্গে নয়। Retention শুধু queue-তে পৌঁছানো message-এ প্রভাব ফেলে।

## Question 19

Message body string হতে হয়, তাই code-কে `json.dumps` দিয়ে dictionary-টি serialise করতে হবে, আর consumer সেটি আবার parse করবে। `send_message_batch`-এও body string হতে হয়। Request পাঠানোর আগেই SDK এই যাচাই করে, তাই `sqs:SendMessage` এখানে এখনো আসেনি। Queue-তে এমন কোনো setting নেই।

## Question 20

FIFO queue প্রতিটি deduplication ID 5 মিনিট মনে রাখে, message মুছে ফেলা হলেও। এই সময়ের মধ্যে একই ID আবার এলে সেটি সফলভাবে গ্রহণ করা হয়, কিন্তু deliver করা হয় না। তাই producer কোনো error নয়, স্বাভাবিক response পায়। Dead-letter queue-তে যায় বারবার receive হওয়া message, duplicate নয়।

## Question 21

Browser S3-কে জিজ্ঞেস করে এই origin `PUT` ব্যবহার করতে পারে কি না, আর configuration-এ শুধু `GET`-এর অনুমতি আছে। Origin ঠিকভাবেই দেওয়া আছে, তাই `AllowedOrigins` খুলে দিলে লাভ নেই। `curl`-এ কাজ হওয়া থেকে বোঝা যায় presigned URL-এই permission আছে, তাই সবার জন্য `s3:PutObject` policy দিলে শুধু ঝুঁকি বাড়ে। URL বৈধ, তাই মেয়াদ সমস্যা নয়।

## Question 22

S3 সরাসরি FIFO queue-কে notify করতে পারে না, কিন্তু EventBridge bucket-এর event নিতে পারে এবং একটি rule কোনো code ছাড়াই সেগুলো queue-তে পাঠাতে পারে। Lambda function দিয়েও হয়, কিন্তু তাতে code লিখতে ও দেখাশোনা করতে হয়। Standard SNS topic FIFO queue-তে পাঠাতে পারে না। Queue policy permission দেয়, কিন্তু তাতে FIFO queue সমর্থিত destination হয়ে যায় না।

## Question 23

Regional endpoint-এর certificate API-র নিজের Region-এ থাকতে হয়, এখানে `eu-west-1`-এ। `us-east-1`-এর নিয়ম edge-optimised endpoint-এর জন্য। `ap-southeast-2`-এর certificate শুধু ওই Region-এর API-র কাজে লাগে। ACM certificate একটি Region-এর সম্পদ, global নয়।

## Question 24

S3 event notification অন্তত একবার পৌঁছায়, আর ক্রমের নিশ্চয়তা নেই। তাই function-কে idempotent হতে হবে এবং ক্রমের ওপর নির্ভর করা যাবে না। S3-তে strong read-after-write consistency আছে, তাই নতুন object সঙ্গে সঙ্গে পড়া যায়। Function asynchronous-ভাবে invoke হয়, আর ব্যস্ত থাকলে Lambda event queue-তে রেখে আবার চেষ্টা করে। Event-এ key ও আকারের মতো তথ্য থাকে, object-এর content নয়।

## Question 25

`ValidationException` মানে request-টিই ভুল, তাই আবার পাঠালে একইভাবে ব্যর্থ হবে। Code-এর উচিত এটি সঙ্গে সঙ্গে raise করা। Backoff সাময়িক error-এর জন্য, যেমন throttling ও 5xx error। Jitter বাদ দিলে client-রা একসঙ্গে retry করে। বেশি চেষ্টা শুধু সময় নষ্ট করে, আর স্থির অপেক্ষাতেও এমন request-ই বারবার যায় যা সফল হতে পারে না।

## Question 26

Standard queue-তে message DLQ-তে গেলেও তার মূল timestamp থাকে, তাই 4 দিনের মধ্যে 3 দিন আগেই শেষ। এই কারণেই DLQ-র retention বেশি রাখা উচিত, যেমন 14 দিন। সময় নতুন করে গোনা শুরু হয় ধরলে 4 দিন আসে, আর নতুন 4 দিনের সঙ্গে অপেক্ষার সময় যোগ করলে 7 দিন। 3 দিন হলো ইতিমধ্যে কেটে যাওয়া সময়।

## Question 27

একটি rule-এ সর্বোচ্চ 5টি target থাকতে পারে, কিন্তু একই event-এর সঙ্গে একাধিক rule মিলতে পারে। তাই দ্বিতীয় rule নতুন queue-তে একটি copy পাঠায়। আগের rule-এ ষষ্ঠ target যোগ করলে সীমা পেরিয়ে যায়। দুই দল একটি queue পড়লে message ভাগ হয়ে যায়, তাই দুই দলই কিছু হারায়। দুবার publish করলে publisher বদলাতে হয়।

## Question 28

Stream record রাখে 24 ঘণ্টা। তাই consumer আবার চালু হওয়ার আগেই বন্ধ থাকার প্রথম 6 ঘণ্টার পরিবর্তনগুলো মুছে গেছে। TTL-এর deletion stream-এ আসে, আর সেজন্যই archive করার এই পদ্ধতি কাজ করে। Stream নতুন item-এর পাশাপাশি update ও deletion-ও record করে। Stream পড়তে table-এর read capacity খরচ হয় না।

## Question 29

Presigned URL যার কাছে থাকে, মেয়াদ শেষ না হওয়া পর্যন্ত সে-ই এটি ব্যবহার করতে পারে। তাই মেয়াদ কম হলে ঝুঁকিও কমে। URL-এ থাকে যে sign করেছে তার permission, তাই role-এ একটি prefix-এ শুধু `s3:GetObject` থাকলে অন্য কিছুর link তৈরিই করা যায় না। URL বারবার ব্যবহার করা যায়, একবার ব্যবহারের কোনো setting নেই। অনুমোদিত যেকোনো request-এর জন্য S3 SSE-S3 object decrypt করে দেয়, এই URL-এর ক্ষেত্রেও। URL ব্যবহার করতে IAM user লাগে না, তাই সেটি বাধ্যতামূলক করার উপায় নেই।

## Question 30

Worker নিয়মিত `ChangeMessageVisibility` call করে message লুকিয়ে রাখতে পারে। Worker crash করলে call থেমে যায়, আর message 5 মিনিটের মধ্যে ফিরে আসে। Timeout 2 ঘণ্টা দিলে লম্বা job সুরক্ষিত থাকে, কিন্তু crash করা job-কে 2 ঘণ্টা পর্যন্ত অপেক্ষা করতে হতে পারে। পাওয়ামাত্র delete করলে crash করা job হারিয়ে যায়। Delivery delay শুধু প্রথম delivery পিছিয়ে দেয়, আর default 30 সেকেন্ড এই job-গুলোর জন্য খুব কম।
