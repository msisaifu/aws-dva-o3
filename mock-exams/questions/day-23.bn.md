# Day 23: Lambda and API performance

Bangla explanations for `day-23.md`. The questions stay in English, like the real exam.

## Question 1

`Max Memory Used` প্রায় `Memory Size`-এর সমান, অর্থাৎ function তার memory সীমার কাছে কাজ করছে। Memory বাড়ালে parsing-এর জন্য CPU-ও বাড়ে। Cold start হলে line-টিতে `Init Duration` থাকত। Throttle হওয়া request কখনো চলেই না, তাই তার `REPORT` line থাকে না। Timeout হলে সেটি timeout হিসেবেই জানানো হতো, আর এখানে তেমন কোনো ইঙ্গিত নেই।

## Question 2

Concurrency হলো প্রতি সেকেন্ডের request গুণ সেকেন্ডে গড় duration: 320 x 0.25 = 80। Duration দিয়ে ভাগ করলে 1,280 আসে, যা উল্টো হিসাব। Duration এক সেকেন্ড হলে তবেই 320 ঠিক হতো, আর 128-এর জন্য গড় 400 ms হতে হতো।

## Question 3

একটি Region-এ account-এর সব API একটিই request limit ভাগ করে নেয়, আর load test সেটি শেষ করে ফেলেছে। Stage-এ limit দিলে test পুরো অংশ নেওয়ার আগেই থামে। Reserved concurrency function-কে রক্ষা করে, কিন্তু এই request-গুলো function-এ পৌঁছানোর আগেই প্রত্যাখ্যাত হয়। Cache backend ছাড়াই উত্তর দেয়, কিন্তু সেগুলোও API-র request হিসেবে গোনা হয়। Throttle হওয়া request সঙ্গে সঙ্গে ফিরিয়ে দেওয়া হয়, integration-এর জন্য অপেক্ষা করে না।

## Question 4

Reserved concurrency 0 হলে প্রতিটি invocation throttle হয়, তাই setting আবার না বদলানো পর্যন্ত কিছুই চলে না। ছোট timeout দিলেও function চালু হয়, আর ওই এক সেকেন্ডেই ভুল মান লিখতে পারে। Provisioned concurrency না থাকলে সাধারণ environment request সামলায়। কম memory function-কে ধীর করে, কিন্তু থামায় না।

## Question 5

Function-এর timeout-এর আগেই call হাল ছেড়ে দিলে error log করার এবং ঠিকমতো response দেওয়ার সময় code-এর হাতে থাকে। Function-এর timeout খুব লম্বা হলে সমস্যা আড়ালে থাকে, আর অপেক্ষার সময়ও টাকা লাগে। Provisioned concurrency cold start দূর করে, কিন্তু partner-কে উত্তর দেওয়াতে পারে না। Message-টি কখনো লেখাই হয়নি, তাই retention দিয়ে সেটি রাখা যাবে না।

## Question 6

খরচ GB-second অনুযায়ী হয়: 0.25 x 8.8 = 2.2, 0.5 x 4.2 = 2.1, 1 x 1.8 = 1.8 এবং 2 x 1.2 = 2.4। তাই 1,024 MB সবচেয়ে সস্তা। সবচেয়ে কম memory-তে function এত বেশি সময় চলে যে খরচ বেশি হয়। সবচেয়ে বেশি memory-তে গতি সবচেয়ে বেশি, কিন্তু memory যত বাড়ে সময় আর তত দ্রুত কমে না।

## Question 7

Function-টি অপেক্ষা করে, তাই অপেক্ষা কমলে তবেই এটি দ্রুত হয়। Parallel call-এ মোটামুটি সবচেয়ে ধীর call-টির সমান সময় লাগে, আর cache করা মান warm environment-এ একটি call বাঁচায়। বেশি memory মানে বেশি CPU, কিন্তু মাপ থেকেই দেখা যাচ্ছে সেটি সমস্যা নয়। Reserved concurrency capacity-র একটি অংশ ঠিক করে দেয়। Layer code-এর packaging বদলায়, অপেক্ষার সময় নয়।

## Question 8

`Duration` শুধু handler-এর সময় মাপে, অথচ user নতুন environment চালু হওয়ার জন্যও অপেক্ষা করে। `REPORT` line-এর `Init Duration` দেখলে এটি নিশ্চিত হওয়া যায়। X-Ray trace-এর মতো এই metric sample করা হয় না। Error দিয়ে শেষ হওয়া invocation-এরও duration থাকে। Throttle হওয়া synchronous request 429 দিয়ে ফিরিয়ে দেওয়া হয়, queue-এ অপেক্ষা করে না।

## Question 9

যা কিছু উত্তর বদলায়, তার সবই cache key-তে থাকতে হবে। `lang` না থাকলে প্রথম যে উত্তর জমা হয়, সব ভাষার জন্য সেটিই ফেরত যায়। Time to live কমালে ভুলটি শুধু কম সময় থাকে। Cache-এর আকার সমস্যা নয়, কারণ সব ভাষা একই entry ভাগ করছে। Cache-এর উত্তর function চলার আগেই ফেরত যায়, তাই `Content-Language` header কিছু বদলায় না।

## Question 10

`Cache-Control: max-age=0` API Gateway-র কাছে নতুন উত্তর চায়; permission বাধ্যতামূলক করলে কে তা পারবে, team সেটি ঠিক করে। যে request cache এড়িয়ে যায়, তার জন্য লম্বা time to live-এর কোনো মানে নেই। Cache key-তে `Cache-Control` রাখলে প্রতিটি header মানের জন্য আলাদা উত্তর জমা হয়, কিন্তু client তখনও সেগুলো এড়াতে পারে। Endpoint type বদলালে request কীভাবে Region-এ পৌঁছায় তা বদলায়, এই cache-এর নিয়ম নয়।

## Question 11

API Gateway 10 MB পর্যন্ত নেয়, কিন্তু Lambda-র synchronous call-এর নিজস্ব সীমা আরও ছোট, 6 MB। Presigned URL দিলে file সরাসরি S3-তে যায়, কোনো সীমার ভেতর দিয়েই যেতে হয় না। Burst limit request-এর সংখ্যার বিষয়, আর তাতে 429 আসে। Code কখনো চলেইনি, তাই তার `/tmp` storage বা timeout কারণ হতে পারে না।

## Question 12

S3 function-টিকে asynchronous-ভাবে invoke করে, তাই Lambda event-টি আগেই গ্রহণ করেছে এবং নিজের queue-এ রেখেছে। Throttle হওয়া event Lambda 6 ঘণ্টা পর্যন্ত আবার চেষ্টা করে, যা এই peak-এর চেয়ে অনেক বেশি। 429 response পায় synchronous caller। Bucket event জমা রাখে না। `$LATEST` version অন্য সব version-এর মতো একই concurrency limit ভাগ করে।

## Question 13

Provisioned concurrency 50টি environment প্রস্তুত রাখে, আর বাড়তি request সাধারণ environment-এ যায়, যেখানে cold start হয়। এটি কোনো সীমা নয়, তাই কিছুই অপেক্ষা করে না। এটি শুধু version বা alias-এ দেওয়া যায়, `$LATEST`-এ নয়। এর জন্য reserved concurrency লাগে না। Application Auto Scaling সন্ধ্যার আগেই সংখ্যাটি বাড়াতে পারে।

## Question 14

Version বা alias ছাড়া ARN মানে `$LATEST`, আর SnapStart শুধু publish করা version-এ কাজ করে। একই version-এ SnapStart আর provisioned concurrency একসঙ্গে ব্যবহার করা যায় না। Java 11 ও তার পরের version সমর্থিত, Node.js নয়। Version publish করার সময় snapshot তৈরি হয়, তাই request-এর জন্য function-এর timeout এর কারণ নয়।

## Question 15

SnapStart-এ handler-এর বাইরের code একবারই চলে, আর অনেক environment একই `INSTANCE_ID` নিয়ে সেই snapshot থেকে শুরু হয়। Restore-এর পরে তৈরি করা মান প্রতিবার আলাদা হয়। Environment variable সব environment-এ একই থাকে। Concurrency বাড়ালে একই মানের environment আরও বাড়ে। Layer `uuid` module কোথা থেকে আসবে তা বদলায়, মান কখন তৈরি হবে তা নয়।

## Question 16

কম code load করতে হলে আর import কম হলে start নিজেই ছোট হয়, আর তাতে কোনো খরচ নেই। SnapStart Java, Python ও .NET সমর্থন করে, Node.js নয়। Layer-এর code-ও load করতে হয়, তাই function ছোট হয় না। Reserved concurrency capacity-র একটি অংশ নিশ্চিত করে, কিন্তু তার environment-গুলোও cold অবস্থা থেকেই শুরু হয়।

## Question 17

Account-এর concurrency-র অন্তত 100 unreserved থাকতে হবে, তাই মোট 900 reserve করা যায়। 750 আগেই নেওয়া, তাই 150 বাকি থাকে। 199 দিলে মাত্র 51 unreserved থাকত। 100 আর 50 গ্রহণ করা হতো, কিন্তু সেগুলো সর্বোচ্চ সম্ভব মান নয়।

## Question 18

একটি environment সাধারণত একবারে একটি request সামলায়, তাই এটি একটি connection ব্যবহার করে, বাকি নয়টি অলস থাকে। Pool-এর আকার এক হলে 60টি environment প্রায় 60টি connection খোলে। প্রতিটি request-এ নতুন pool বানালে connection আরও বাড়ে। বেশি memory দিলেও একটি environment একসঙ্গে একাধিক request সামলায় না। Environment-গুলো pool ভাগ করতে পারে না, তাই বড় pool connection-এর সংখ্যা বহুগুণ বাড়ায়।

## Question 19

Event source একসঙ্গে 40টি call চালু করতে পারে, কিন্তু function মাত্র 5টি চালাতে পারে; তাই বাকিগুলো throttle হয়, আর প্রতিটি চেষ্টা একটি receive হিসেবে গোনা হয়। Reserved মান `MaximumConcurrency`-এর চেয়ে কম হওয়া চলবে না। `MaximumConcurrency` আরও বাড়ালে throttling আরও বাড়ে। ছোট visibility timeout আর `maxReceiveCount` 1, দুটিই ভালো message-কে আরও তাড়াতাড়ি dead-letter queue-এ পাঠায়।

## Question 20

Function আর তার সব layer মিলিয়ে unzipped অবস্থায় সর্বোচ্চ 250 MB হতে পারে, তাই code layer-এ সরালে মোট আকার বদলায় না। Container image অনেক বড় হতে পারে। পাঁচটি layer-এর মোট আকার একটির সমানই থাকে। Ephemeral storage হলো চলার সময়ের অস্থায়ী file-এর জন্য। S3 থেকে upload বড় .zip file-এর ক্ষেত্রে সাহায্য করে, কিন্তু unzipped সীমা থেকেই যায়।

## Question 21

একটি function-এ সর্বোচ্চ 5টি layer থাকতে পারে, তাই একটি জায়গা খালি করতে হবে, যেমন দুটি layer এক করে। Layer-এর সংখ্যা memory-র উপর নির্ভর করে না। `$LATEST` আর publish করা version, দুটিতেই একই সীমা। Alias শুধু একটি version-কে নির্দেশ করে, তার নিজের কোনো layer নেই।

## Question 22

Non-proxy integration-এ API Gateway নিজেই mapping template দিয়ে request ও response-এর গঠন বদলাতে পারে। Request validator শুধু request গ্রহণ বা প্রত্যাখ্যান করে, বদলায় না। Lambda function format বদলাতে পারত, কিন্তু সেটি এমন code যা team-কে চালাতে হতো। Stage variable-এ সহজ setting থাকে, যেমন একটি address বা alias-এর নাম।

## Question 23

S3 Intelligent-Tiering অজানা বা বদলাতে থাকা access-এর জন্য তৈরি, আর প্রতিটি object-কে তার আসল ব্যবহার অনুযায়ী সরায়। One Zone-IA এমন data-র জন্য যা কম ব্যবহার হয় এবং আবার তৈরি করা যায়; এখানে দুটির কোনোটিই সত্য নয়। কিছু archive class-এ file ফেরত পেতে কয়েক ঘণ্টা পর্যন্ত লাগে। S3 Standard-এ কেউ না খোলা file-এরও পুরো দাম লাগে, আর compression মানে দেখাশোনার জন্য বাড়তি code।

## Question 24

AWS Shield Standard সাধারণ denial-of-service আক্রমণ থেকে রক্ষা করে, এটি বিনামূল্যে এবং কোনো setup লাগে না। AWS WAF HTTP request filter করে এবং distribution-এর মতো resource-এ যুক্ত হয়, server-এ নয়। Security group network interface-এর জন্য, CloudFront-এর জন্য নয়। Encryption data গোপন রাখে, কিন্তু traffic-এর ঢল থামায় না।

## Question 25

Partner-এর হাতে key-টি হয়তো আগেই চলে গেছে, তাই সবার আগে সেটি বদলাতে হবে। Application চালু হওয়ার সময় secret পড়লে ভবিষ্যতের কোনো image-এ সেটি থাকে না। File encrypt করলে সমস্যা শুধু জায়গা বদলায়, কারণ তখন application-এর জন্য password image-এ রাখতে হয়। File-এর নাম বদলালে বা environment variable-এ রাখলেও, যে image চালাতে পারে সে-ই key পড়তে পারে।

## Question 26

`bedrock:GuardrailIdentifier` condition key দিয়ে IAM request-টিই পরীক্ষা করতে পারে, তাই সঠিক guardrail ছাড়া call প্রত্যাখ্যাত হয়। System prompt হলো model-এর জন্য লেখা, এটি কিছু বাধ্য করে না। Model invocation logging সমস্যাটি ধরে ঘটনা ঘটার পরে। Policy-র description-এর কোনো প্রভাব নেই, আর model call করা হয় `bedrock-runtime` দিয়ে, `bedrock` endpoint দিয়ে নয়।

## Question 27

শুধু function-টি local-এ চলে। অন্য endpoint না দিলে তার SDK call developer-এর নিজের credential নিয়ে আসল service-এ পৌঁছায়। `sam local invoke` কিছু deploy করে না। DynamoDB Local আলাদা একটি program, এটি কখনো AWS-এ data copy করে না। Local run developer-এর credential ব্যবহার করে, function-এর execution role নয়।

## Question 28

CodeBuild-এর test report 30 দিন পরে মেয়াদ হারায়, আর S3-তে export করলে মূল ফলাফল team যতদিন চায় ততদিন থাকে। Report একটি আরেকটিকে মুছে দেয় না, তাই group-এর নতুন নাম দিয়ে কিছু বদলায় না। Cache build দ্রুত করার জন্য dependency রাখে। সব report format-এর মেয়াদ একই।

## Question 29

Linear deployment-এ 10%-এর সমান ধাপ থাকে। প্রথম ধাপটি শুরুতেই হয়, আর 3 মিনিট পরপর আরও নয়টি আসে: 9 x 3 = 27। একবার 3 মিনিট অপেক্ষা করে সব traffic সরালে সেটি হতো canary deployment। বাকি দুটি মান শতাংশ আর সময়কে গুলিয়ে ফেলে।

## Question 30

এক মিনিটের চেয়ে সূক্ষ্ম data point 3 ঘণ্টা পাওয়া যায়। এরপর একই metric শুধু আরও মোটা resolution-এ পড়া যায়। Alarm-এর অবস্থা, যেমন `OK`, জমা data বদলায় না। Annotation X-Ray trace-এর বিষয়। Log retention log event-এর জন্য, আলাদাভাবে publish করা metric-এর জন্য নয়।
