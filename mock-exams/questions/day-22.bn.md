# Day 22: Observability and distributed tracing

Bangla explanations for `day-22.md`. The questions stay in English, like the real exam.

## Question 1

Trace একটি request-কে সব service-এর ভেতর দিয়ে অনুসরণ করে এবং প্রতিটি অংশে কত সময় লেগেছে তা দেখায়। গড় মান অনেক request-কে একসঙ্গে বর্ণনা করে, তাই ধীর request-টি আড়ালে থেকে যায়। CloudTrail audit-এর জন্য AWS API call রেকর্ড করে, request-এর ভেতরে কোথায় সময় গেল তা নয়। Metric filter একটি সংখ্যা দেয়, যা বলে ঘটনাটি কতবার ঘটছে, কিন্তু কোথায় ঘটছে তা বলে না।

## Question 2

Dimension-এর প্রতিটি আলাদা সমন্বয় একটি আলাদা metric, এবং তার দামও আলাদা ধরা হয়; তাই user ID দিলে হাজার হাজার metric তৈরি হয়। Log-এর field হিসেবে রাখলে একজন user-এর মান তখনও খুঁজে পাওয়া যায়। আরও সূক্ষ্ম resolution দিলে metric-এর সংখ্যা একই থাকে। প্রতিটি user-এর জন্য আলাদা namespace করলেও ঠিক ততগুলো metric-ই হয়, আর log retention-এর সঙ্গে metric-এর দামের সম্পর্ক নেই।

## Question 3

`p99` হলো সেই মান, যার নিচে 99% request থাকে, আর service-টি ঠিক এই প্রতিশ্রুতিই দেয়। `Average` অল্প কিছু খুব ধীর request-কে আড়াল করে। `Sum` traffic-এর সঙ্গে বাড়ে, `Minimum` শুধু সবচেয়ে দ্রুত request দেখায়, আর `SampleCount` request গোনে, কিন্তু গতি সম্পর্কে কিছু বলে না।

## Question 4

JSON log format চালু করলে Lambda নিজেই log line-গুলোকে কাঠামোবদ্ধ করে, আর log level function-এর একটি setting হয়ে যায়। Metric filter line গোনে, কিন্তু সেগুলো বদলায় না বা সরায় না। Data protection সংবেদনশীল মান ঢেকে দেয়, এটি log level নয়। Active tracing আর sampling X-Ray-কে প্রভাবিত করে, log-কে নয়।

## Question 5

এটি embedded metric format: CloudWatch `_aws` অংশটি পড়ে এবং সেখানে যে metric আর dimension-এর তালিকা আছে, শুধু সেগুলোই তৈরি করে। `correlationId` সেখানে নেই, তাই এটি log-এর একটি field হিসেবে থাকে, যা খোঁজা যায়; এটি metric বা dimension কোনোটিই তৈরি করে না। এই format-এর উদ্দেশ্যই হলো যাতে `PutMetricData` call করতে না হয়।

## Question 6

`filter` ব্যর্থ request-গুলো রাখে, আর `by` সহ `stats count(*)` প্রতিটি path এবং প্রতি পাঁচ মিনিটের ধাপের জন্য সেগুলো গোনে। Limit দিয়ে sort করলে শুধু আলাদা আলাদা event-এর তালিকা পাওয়া যায়। Status code যোগ করলে অর্থহীন সংখ্যা আসে, আর সেখানে filter ভুল field পরীক্ষা করে। গড় duration মানে ব্যর্থতার সংখ্যা নয়।

## Question 7

`parse` সাধারণ text থেকে মান বের করে আনে, তারপর `stats` সেগুলো দিয়ে হিসাব করতে পারে। JSON হলে field নিজে থেকেই শনাক্ত হয়, কিন্তু এই text line-গুলোতে `took` কোনো field নয়। Metric filter তৈরি হওয়ার পরে আসা event-ই কেবল গোনে, তাই এটি গত এক ঘণ্টার হিসাব দিতে পারে না। Log line X-Ray annotation হয়ে যায় না।

## Question 8

HTTP API X-Ray সমর্থন করে না, কিন্তু REST API-তে stage-এর একটি setting দিয়েই trace করা যায়। যে service কোনো segment পাঠায় না, sampling rule দিয়ে তাকে রেকর্ড করা যায় না। Trace পাঠানোর permission role-এ থাকে, আর এখানে function-এর নিজের segment আগে থেকেই আসছে। Metric আর access log দরকারি, কিন্তু সেগুলো trace-এ segment যোগ করে না।

## Question 9

Policy-র দুটি action শুধু trace পড়তে দেয়। Trace পাঠাতে `xray:PutTraceSegments` ও `xray:PutTelemetryRecords` লাগে। Container-এর code task role ব্যবহার করে, আর execution role হলো image pull করার মতো কাজের জন্য। `Resource` আরও সীমিত করলে অনুপস্থিত action যোগ হয় না। UDP port 2000-এ daemon application-এর কাছ থেকে data শোনে; port বন্ধ থাকলে `AccessDeniedException` আসত না।

## Question 10

Stage-এ tracing চালু থাকলে API Gateway নিজের segment পাঠায়। আপনার code যে call করে, সেগুলো subsegment হিসেবে দেখা যায় শুধু AWS SDK instrument করা থাকলে। Memory সমস্যা নয়, কারণ function-এর segment ঠিকই আসছে। Metadata আগে থেকে থাকা segment-এ তথ্য যোগ করে, কিন্তু কোনো call-এর সময় মাপে না। Metric filter একটি metric তৈরি করে, trace-এর অংশ নয়।

## Question 11

Reservoir প্রতি সেকেন্ডে প্রথম 5টি request রেকর্ড করে। এরপর fixed rate বাকি 200-এর 10% নেয়, অর্থাৎ আরও 20টি; তাই মোট 25। উত্তর 5 হলে rate বাদ পড়ে যায়, আর 20 হলে reservoir বাদ পড়ে। উত্তর 21-এ নির্ধারিত মানের বদলে একটি request-এর default reservoir ধরা হয়েছে।

## Question 12

X-Ray সবচেয়ে ছোট priority number-এর rule আগে পরীক্ষা করে, আর `*` path প্রতিটি payment-এর সঙ্গেই মিলে যায়। তাই payment-এর rule-টি তার আগে আসতে হবে। Rule নতুন deployment ছাড়াই কার্যকর হয়। Rate 100%-এর বেশি হতে পারে না। পুরো trace-এর সিদ্ধান্ত প্রথম service একবারই নেয়, তাই পরের service-গুলোর জন্য rule দিয়ে লাভ নেই।

## Question 13

OpenTelemetry-র attribute X-Ray-তে metadata হয়ে যায়, যদি না সেগুলোকে annotation হিসেবে তালিকায় দেওয়া হয়; আর filter expression-এর জন্য শুধু annotation-ই index করা হয়। Span হলো segment-এর OpenTelemetry নাম, এবং এটি খোঁজা যায়। X-Ray 30 দিন trace রাখে। রেকর্ড হওয়া trace-এ attribute-টি দেখা যাচ্ছে, তাই sampling কারণ নয়।

## Question 14

পাঁচটি `EvaluationPeriods`-এর মধ্যে তিনটি `DatapointsToAlarm` মানে "M out of N" alarm, যা একটিমাত্র peak উপেক্ষা করে। এখানে data না থাকা মানে error নেই, তাই `notBreaching` রাতে alarm-কে `OK` অবস্থায় রাখে। `breaching` দিলে প্রতিটি শান্ত রাতেই alarm বাজত। আরও ছোট `Period` আরও ছোট peak-এও সাড়া দেয়। বেশি `Threshold` নিয়ে পরপর তিনটি period আর পাঁচটির মধ্যে তিনটি এক নিয়ম নয়।

## Question 15

Heartbeat-এর ক্ষেত্রে নীরবতাই ব্যর্থতা, তাই missing data-কে `breaching` ধরতে হবে। `notBreaching` দিলে বন্ধ হয়ে যাওয়া worker-কেও সুস্থ দেখায়। `ignore` দিলে alarm তার বর্তমান অবস্থাতেই থাকে। High resolution data-কে আরও সূক্ষ্ম করে, কিন্তু crash করা worker তখনও কিছুই পাঠায় না।

## Question 16

Anomaly detection আগের data থেকে স্বাভাবিক সীমা শেখে, দিনের ওঠানামাসহ, আর তার বাইরে গেলে alarm বাজে। সময় ধরে চালানো অনেকগুলো alarm বা নিজের function-এ তুলনা কাজ করতে পারে, কিন্তু সেগুলো কাউকে বানাতে ও দেখাশোনা করতে হয়। Composite alarm নির্দিষ্ট সীমার alarm-গুলোর অবস্থা একত্র করে, তাই দিনের সময় সম্পর্কে এটি কিছুই জানে না।

## Question 17

`IntegrationLatency` হলো backend-এর অংশ, মাত্র 210 ms; তাই প্রায় 1.7 সেকেন্ড API Gateway-র নিজের ধাপগুলোতে যায়, যার মধ্যে authoriser-ও আছে। Query ধীর হলে `IntegrationLatency` বাড়ত। API Gateway request পাওয়া থেকে response ফেরত দেওয়া পর্যন্ত সময়ই `Latency`, তাই client-এর network এতে ধরা থাকে না। Timeout হলে 504 response দেখা যেত।

## Question 18

Correlation ID তখনই কাজ করে, যখন সেটি কাজের সঙ্গে সঙ্গে যায়; event-এর `detail`-এর একটি field সেটিকে দ্বিতীয় function-এ পৌঁছে দেয়। `context.aws_request_id` প্রতিটি invocation-এ নতুন হয়, তাই দুটি মান আলাদা। Stage-এর নাম কোনো request-এর জন্য অনন্য নয়, তাই event-এর `id`-র সঙ্গে সেটিকে মেলানো যায় না। একই log group-এ একই সময়ে চলা অনেক request-এর line মিশে যায়।

## Question 19

`IteratorAge` দেখায় function-এর হাতে আসার সময় stream-এর record কতটা পুরোনো, আর `ApproximateAgeOfOldestMessage` দেখায় queue-এ কাজ কতক্ষণ ধরে অপেক্ষা করছে। এর যেকোনোটি বাড়তে থাকলে consumer পিছিয়ে পড়ছে। `Duration` আর `Invocations` সেই কাজের কথা বলে যা হয়ে গেছে, যা অপেক্ষায় আছে তার কথা নয়। `MemoryUtilization` ECS-এর metric, আর দেরি সম্পর্কে এটি কিছু বলে না।

## Question 20

Container Insights container-ভিত্তিক application-এর আরও বিস্তারিত metric সংগ্রহ করে, আর এটি application-এর বাইরের একটি setting। X-Ray request রেকর্ড করে, memory নয়। `PutMetricData` সহ নতুন thread কাজ করত, কিন্তু তাতে application বদলাতে হয়। অন্য statistic-ও পুরো service-এর কথাই বলে, তাই একটি আলাদা task আড়ালেই থেকে যায়।

## Question 21

Client service-এর API operation-গুলোর সঙ্গে প্রায় সরাসরি মেলে, তাই নতুন operation-টি সেখানে পাওয়া যায়। AWS resource interface-এ নতুন feature যোগ করার পরিকল্পনা রাখে না, তাই অপেক্ষা করে লাভ নেই। হাতে request sign করা মানে SDK-র কাজ আবার করা, আর দীর্ঘমেয়াদি key ঝুঁকি বাড়ায়। Resource-এর method তার Region-এর উপর নির্ভর করে না।

## Question 22

একটি function-এর সব environment variable মিলিয়ে সর্বোচ্চ 4 KB হতে পারে, তাই এই আকারের document অন্য কোথাও রাখতে হবে। Handler-এর বাইরে load করলে প্রতিটি environment-এ এটি একবারই পড়া হয়। ভাগ করে রাখলে লাভ নেই, কারণ সীমাটি মোট আকারের উপর। KMS key বা বেশি memory, কোনোটিই এই সীমা বদলায় না।

## Question 23

`TransactWriteItems` একসঙ্গে সর্বোচ্চ 100টি action নেয়, কিন্তু এই account-এর জন্য 141টি লাগে। একই account ও Region-এর একাধিক table একটি transaction-এ থাকতে পারে। Capacity কম হলে throttling হতো, যা আলাদা error এবং আবার চেষ্টা করা যায়। Transaction দুই capacity mode-এই কাজ করে।

## Question 24

DSSE-KMS প্রতিটি object দুই স্তরে encrypt করে এবং AWS KMS key ব্যবহার করে, কোনো code ছাড়াই। HTTPS চলাচলের সময় data রক্ষা করে, তাই SSE-S3-র সঙ্গে এটি থাকলেও at rest অবস্থায় একটিই স্তর থাকে। S3 Bucket Key KMS request-এর সংখ্যা কমায়, স্তর বাড়ায় না। SSE-C-তে application-কেই key দিতে ও রক্ষা করতে হয়, আর KMS সেখানে যুক্ত থাকে না।

## Question 25

`GetSessionToken` একটি MFA code নেয়, আর ফেরত দেওয়া temporary credential-এ MFA ব্যবহারের তথ্য থাকে। শুধু access key-তে এই তথ্য কখনো থাকে না, key যেভাবেই তৈরি হোক। Explicit deny-এর বিরুদ্ধে আরেকটি allow জিততে পারে না। `aws sts get-caller-identity` শুধু দেখায় কোন identity ব্যবহার হচ্ছে।

## Question 26

JWT sign করা থাকে, encrypt করা নয়। Signature প্রমাণ করে যে কেউ বিষয়বস্তু বদলায়নি, কিন্তু token যার হাতে আছে সে প্রতিটি claim পড়তে পারে। HTTPS পথে token-কে রক্ষা করে, কিন্তু customer-এর নিজের browser-ই তো সেটি পায়। User pool-এর access token-ও একটি sign করা JWT। Backend দরকারের সময় মানটি খুঁজে নিতে পারে।

## Question 27

শুধু নতুন data এই key ব্যবহার করে। পুরোনো event CloudWatch Logs-এর default encryption দিয়েই encrypted থাকে, নতুন করে encrypt হয় না। নতুন event-এ key কাজ করার জন্য export লাগে না। Data protection policy সংবেদনশীল data ঢেকে দেয়, কোন key ব্যবহার হবে তার সঙ্গে এর সম্পর্ক নেই।

## Question 28

Function-এর VPC লাগে শুধু private resource-এ পৌঁছাতে। VPC ছাড়া এটি DynamoDB আর internet সরাসরি call করতে পারে, আর IAM ও TLS সুরক্ষা দেয়। Public subnet-এ function কোনো public IP address পায় না, তাই call তখনও timeout হতো। Interface endpoint দিয়ে internet-এর public API-তে পৌঁছানো যায় না। NAT gateway কাজ করত, কিন্তু যে VPC function-এর দরকারই নেই তার জন্য প্রতি ঘণ্টায় খরচ হতো।

## Question 29

SAM policy template এক-দুই line-এই সীমিত permission দেয়, আর `DynamoDBReadPolicy` শুধু নির্দিষ্ট table থেকে পড়তে দেয়। Policy `Globals`-এ রাখলে তা একই রকম বিস্তৃত থাকত, আর আরও বেশি function-এ প্রযোজ্য হতো। Table-এর সব action অনুমোদন করা boundary-তে write ও delete তখনও চলে। `CAPABILITY_IAM` শুধু নিশ্চিত করে যে stack IAM resource তৈরি করতে পারে, কোনো policy বদলায় না।

## Question 30

GPU আর বিশেষ instance type-ই হলো Amazon ECS-এ EC2 capacity বেছে নেওয়ার কারণ, আর এতে team-এর task definition ও service আগের মতোই থাকে। Fargate সব সময় `awsvpc` ব্যবহার করে, আর এই setting শুধু network-এর বিষয়। CPU ও memory বাড়ালে GPU পাওয়া যায় না। Image-এর processor architecture বদলালেও GPU যোগ হয় না।
