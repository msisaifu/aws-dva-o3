# Day 8: IAM for developers

Bangla explanations for `day-08.md`. The questions stay in English, like the real exam.

## Question 1

`GetCallerIdentity`-র জন্য কোনো permission লাগে না, তাই বৈধ যেকোনো credentials দিয়েই এটি কাজ করে এবং assume করা role-এর ARN দেখায়। অন্য command-গুলো role, bucket ও যুক্ত policy-র তালিকা দেখায়। এগুলোর প্রতিটির জন্য কোনো policy-তে allow লাগে, আর তা না থাকলে request implicit deny হয়, role নিজের সম্পর্কে জানতে চাইলেও।

## Question 2

Context object চলমান invocation-এর তথ্য দেয়, timeout হতে কত সময় বাকি তা-ও, তাই যেকোনো setting-এ একই code কাজ করে। নির্দিষ্ট timer ব্যবহার করলে timeout বদলালেই তা-ও বদলাতে হয়। Request ID invocation চিহ্নিত করে, সময় সম্পর্কে কিছু বলে না। Lambda event-এ শুরুর সময় যোগ করে না; event-এর বিষয়বস্তু আসে caller থেকে।

## Question 3

Listing হলো bucket-এর উপর একটি action, তাই resource হিসেবে bucket-এর ARN-ই থাকে, আর কোন নামগুলো চাওয়া যাবে তা সীমিত করে condition key `s3:prefix`। Resource হিসেবে object-এর ARN দিলে statement-টি listing-এর সঙ্গে আর মেলে না, ফলে সব listing deny হয়। `s3:ListObjectsV2` নামে IAM-এ কোনো action নেই। `s3:GetObject` deny করলে download বন্ধ হয়, কিন্তু নামগুলো দেখা যায়।

## Question 4

Condition-টি যাচাই করে caller organisation-এর অংশ কি না, তাই policy না বদলেই নতুন account অন্তর্ভুক্ত হয়। Account বা role-এর তালিকা প্রতিবার নতুন কিছু যোগ হলে সম্পাদনা করতে হয়। IP range একটি network বোঝায়, account নয়; তাই ওই network-এর বাইরের লোক ঢুকতে পারে, আর AWS-এ চলা workload আটকে যেতে পারে।

## Question 5

Vendor যে customer-এর হয়ে কাজ করছে তার external ID পাঠায়, তাই অন্য কারও হয়ে করা request মেলে না এবং deny হয়। এভাবে confused deputy সমস্যা ঠেকানো যায়। IAM user দিলে vendor দীর্ঘমেয়াদি credentials পায়, আর সমস্যাটিও থেকে যায়। Boundary সীমিত করে role কী করতে পারবে, আর ছোট session সীমিত করে কতক্ষণ, কিন্তু vendor কার হয়ে কাজ করছে তা কোনোটিই যাচাই করে না।

## Question 6

নির্দিষ্ট profile না থাকলে SDK তার default provider chain ব্যবহার করে; তা laptop-এ developer-এর profile setting আর Lambda-তে execution role-এর temporary credentials খুঁজে পায়। Credentials file package করলে বা layer-এ key রাখলে function-এর ভেতরে দীর্ঘমেয়াদি credentials ঢুকে যায়। Variable-টি দিলেও তা এমন profile-এর দিকেই নির্দেশ করত যা সেখানে নেই।

## Question 7

Explicit deny সবসময় জেতে, তাই একমাত্র সমাধান হলো service control policy-র deny-টি বদলানো বা সরানো, যা AWS Organizations-এ পরিচালিত হয়। Role আগে থেকেই সব action allow করে, আর আরেকটি allow দিয়ে deny বাতিল করা যায় না। Boundary সীমা ঠিক করে, কখনো access দেয় না। নতুন session-এও একই policy প্রযোজ্য হয়।

## Question 8

Task execution role শুরুর প্রস্তুতির কাজ করে, যেমন Amazon ECR-এ sign in করা ও image pull করা, আর ঠিক সেই ধাপই ব্যর্থ হয়েছে। Task role ব্যবহার করে application-এর code, container শুরু হওয়ার পরে। Fargate task-এ কোনো EC2 instance নেই, তাই ব্যবহার করার মতো instance profile-ও নেই। Task শুরু হওয়ার সময় developer-এর identity ব্যবহার হয় না।

## Question 9

Amazon EC2 role পায় instance profile-এর মাধ্যমে। Console নিজে থেকেই একটি তৈরি করে, কিন্তু CLI-তে এটি আলাদা ধাপ। EC2 instance-এর resource-based policy থাকে না। Role-এর দীর্ঘমেয়াদি access key নেই, আর instance নিজেই temporary credentials পায়। External ID লাগে যখন তৃতীয় পক্ষ role assume করে।

## Question 10

শুধু title অন্তর্ভুক্ত করলে বড় attribute-টি copy না করেই query যা দরকার তা পায়। সবকিছু project করলেও বাড়তি read বন্ধ হয়, কিন্তু প্রতিটি item-এর জন্য আরও 50 KB জমা রাখতে হয়। GSI strongly consistent read সমর্থন করে না, আর consistency দিয়ে attribute যোগ হয় না। Filter শুধু index-এ থাকা attribute ব্যবহার করতে পারে, আর তা ফলাফল বাদ দেয়, নতুন data যোগ করে না।

## Question 11

Policy generation AWS CloudTrail থেকে role-এর আগের কার্যকলাপ পড়ে একটি খসড়া policy তৈরি করে। Simulator দেখায় policy কোনো action allow করে কি না, কিন্তু application কী ব্যবহার করেছে তা জানে না। Credential report-এ থাকে IAM user-দের তালিকা এবং তাদের password ও key-র অবস্থা। Validation policy-র ভুল আর অতিরিক্ত বিস্তৃত statement খোঁজে, কিন্তু কার্যকলাপ থেকে নতুন policy বানায় না।

## Question 12

Reserved concurrency একই সঙ্গে সর্বোচ্চ সীমাও, আর function তার সংরক্ষিত 5টি execution-ই ব্যবহার করছে, তাই বাড়তি request throttle হয়। Account 1,000-এর মধ্যে মাত্র 60 ব্যবহার করছে, তাই account-এর limit বাড়ালে কিছু বদলায় না। লম্বা timeout হলে প্রতিটি run আরও বেশি সময় জায়গা দখল করে রাখত। Lambda নিজেই function scale করে, কোনো permission তা নিয়ন্ত্রণ করে না।

## Question 13

Simulator একটি action আর একটি resource-এর জন্য role-এর policy মূল্যায়ন করে, আসল কোনো request পাঠায় না। STS command দেখায় কোন identity ব্যবহার হচ্ছে, সে কী করতে পারে তা নয়। Command সত্যিই চালালে, allow থাকলে table মুছে যেত। Last accessed information দেখায় কী ব্যবহার হয়েছে, তাই allow আছে কিন্তু ব্যবহার হয়নি এমন permission-এর স্পষ্ট উত্তর মেলে না।

## Question 14

Maximum session duration না বাড়ানো পর্যন্ত role সর্বোচ্চ 1 ঘণ্টার session দেয়; তা 12 ঘণ্টা পর্যন্ত বাড়ানো যায়। Error-টি সময়কাল নিয়ে, তাই role assume করার permission সমস্যা নয়। Session policy permission কমায়, সময়ের ওপর তার প্রভাব নেই। STS কখনো session বাড়ায় না, তাই 900 সেকেন্ডের credentials 15 মিনিট পরে শেষ হয়ে যায়।

## Question 15

Session policy session-কে সংকুচিত করে, তাই ফলাফল হলো দুই policy-র মিলে যাওয়া অংশ, অর্থাৎ পড়া। Object রাখা role allow করে, কিন্তু session policy-তে তা নেই। মুছে ফেলা session policy-তে আছে, কিন্তু role তা allow করে না, আর session policy নতুন কিছু দিতে পারে না।

## Question 16

5 মিনিটের মধ্যে একই deduplication ID আবার এলে FIFO queue message গ্রহণ করে, কিন্তু deliver করে না। প্রতিটি পরিবর্তনের জন্য আলাদা ID, যেমন পরিবর্তনের ক্রমিক নম্বর, দিলে message-গুলো আলাদা ধরা হয়। Message group ক্রম নিয়ন্ত্রণ করে, deduplication নয়। Message-টি queue-এ ঢোকেইনি, তাই retention বা visibility timeout কোনোটিই এখানে প্রাসঙ্গিক নয়।

## Question 17

Statement-টি পুরো S3 service-কে বিশ্বাস করে, তাই একটি account-এর একটি bucket-এ সীমিত করতে `aws:SourceArn` আর `aws:SourceAccount` condition দরকার। Execution role ঠিক করে function কী করবে, কে তাকে invoke করবে তা নয়। সবার জন্য deny দিলে সঠিক bucket-ও আটকে যেত, কারণ explicit deny সবসময় জেতে। এই policy-র resource হলো function, তাই সেখানে bucket-এর ARN বসে না।

## Question 18

একটি action-কে boundary-র ভেতরে থাকতে হয় এবং কোনো policy-কে তা দিতেও হয়, তাই দুই জায়গাতেই যোগ করতে হবে। শুধু boundary কিছুই দেয় না, আর শুধু identity-based policy boundary পেরোতে পারে না। Trust policy ঠিক করে কে role assume করতে পারবে। DynamoDB সরালে আগের access নষ্ট হতো। SQS-এর অন্য action আগে থেকেই deny, কারণ কিছুই সেগুলো allow করে না।

## Question 19

API-র stage-এর সঙ্গে যুক্ত কোনো usage plan-এ থাকলে তবেই API Gateway key গ্রহণ করে। Sign করা লাগে IAM authorisation-এর জন্য, যা এই method-এ আছে বলে উল্লেখ নেই। Key পাঠানোর স্বাভাবিক জায়গা `x-api-key` header। API Gateway function-কে call করার আগেই key যাচাই করে, তাই function-এর তা জানার দরকার নেই।

## Question 20

Subject claim workflow-র repository আর branch চিহ্নিত করে, আর এখনকার wildcard organisation-এর সব repository গ্রহণ করে। Boundary সীমিত করে role কী করতে পারবে, কোন workflow তা assume করতে পারবে তা নয়। Role-এর দীর্ঘমেয়াদি access key নেই, আর key জমা রাখা এড়াতেই OIDC ব্যবহার করা হয়। Audience claim জানায় token কার জন্য, যেমন AWS STS, তাই তা দিয়ে repository আলাদা করা যায় না।

## Question 21

Client-গুলো একসঙ্গে ব্যর্থ হয়েছিল, তাই সমান অপেক্ষার কারণে তারা একসঙ্গেই retry করে; jitter request-গুলোকে সময়ের মধ্যে ছড়িয়ে দেয়। নির্দিষ্ট অপেক্ষা তাদের একই তালে রাখে এবং API-কে সেরে ওঠার কম সময় দেয়। সীমাহীন retry আরও চাপ বাড়ায়। ছোট timeout হলে client সফল হতে পারত এমন request-ও ছেড়ে দেয় এবং আরও বেশি request পাঠায়।

## Question 22

একই account-এর মধ্যে কিছু deny না করলে identity-based policy অথবা resource-based policy-র যেকোনো একটির allow-ই যথেষ্ট। আলাদা account হলে দুই পক্ষকেই allow করতে হয়, তাই bucket policy কিছু না বললে request deny হয়। Permissions boundary সীমা ঠিক করে, নিজে থেকে কিছুই দেয় না। Explicit deny যেকোনো allow-এর ওপরে জেতে।

## Question 23

`iam:PermissionsBoundary`-র ওপর condition থাকলে নতুন role-এ boundary না দিলে তৈরি করাই ব্যর্থ হয়, তাই role-এর permission সীমা পেরোতে পারে না। Permissions policy শুধু access দেয়, আর developer তার পাশে আরও policy যোগ করতে পারতেন। Developer-দের ওপর boundary দিলে তা developer-দেরই সীমিত করে, তাদের তৈরি role-এ চলে যায় না। Trust policy ঠিক করে কে role assume করতে পারবে।

## Question 24

Token-টি call-কে 10 মিনিটের জন্য idempotent করে, তাই একই token আর একই বিষয়বস্তু নিয়ে আবার request এলে item আর বদলায় না। `BatchWriteItem`-এ এমন সুরক্ষা নেই, আর এটি সব-অথবা-কিছুই-না ধরনের নয়। Eventually consistent read এইমাত্র হওয়া write বাদ দিতে পারে। Stream দিয়ে duplicate ফিরিয়ে নিতে বাড়তি code লাগে, আর কিছু সময় ভুল balance দেখা যায়।

## Question 25

Assume করা role ব্যবহার করার সময় caller-এর শুধু ওই role-এর permission-ই থাকে। Code-এ account A-র জন্য function-এর নিজের credentials দিয়ে একটি client আর account B-র জন্য temporary credentials দিয়ে আরেকটি client রাখা উচিত। Execution role আগে থেকেই table পড়তে পারে, কিন্তু code তা ব্যবহার করছে না। Session token ছাড়া temporary credentials অবৈধ। Trust policy থাকে role-এর, table-এর নয়।

## Question 26

Key না থাকলে `UpdateItem` item তৈরি করে ফেলে, তাই শুধু key আর status-সহ একটি অসম্পূর্ণ note user-এর তালিকায় দেখা যেত। Condition থাকলে update ব্যর্থ হয়, আর code তখন note না থাকার বিষয়টি সামলাতে পারে। Request-টি বৈধ, তাই validation error হয় না। DynamoDB মুছে ফেলা item-এর attribute ফিরিয়ে আনে না।

## Question 27

Cross-account access-এ দুই পক্ষের allow লাগে: একটি account A-র caller-এর জন্য, আরেকটি account B-র resource-এর মালিকের কাছ থেকে। Role তার নিজের permission ধরে রাখে, তাই এক request-ই এক account থেকে পড়ে অন্যটিতে লিখতে পারে। Trust policy শুধু role-এর থাকে। Boundary কিছুই দেয় না। Source bucket-এর policy destination-এ লেখার ওপর কোনো প্রভাব ফেলে না।

## Question 28

Bucket-এর তালিকা দেখার অনুমতি আছে এমন caller-কেই কেবল S3 জানায় যে key-টি নেই। সেই permission না থাকলে এটি `AccessDenied` ফেরত দেয়, যাতে caller জানতে না পারে কোন key আছে। যে object নেই তার encryption key বা মালিক কোনোটিই নেই। `s3:HeadObject` নামে কোনো IAM action নেই।

## Question 29

যেকোনো role pass করার permission থাকলে, pipeline যার নিয়ন্ত্রণে সে পুরো access নিয়ে চলা একটি function তৈরি করতে পারে। Permission-টি একটি role-এর ARN-এ সীমিত করলে সেই পথ বন্ধ হয়, pipeline-ও চলতে থাকে। Role pass করা আর assume করা এক নয়, আর pipeline-এর function তৈরি করা দরকার। Statement-টি role-এর policy বদলাতে দেয় না। দেখানো দুটি action-ই function তৈরির জন্য যথেষ্ট, তাই role assume করার permission লাগে না।

## Question 30

S3-র permission দুই পক্ষেই ঠিক আছে, কিন্তু key-র ক্ষেত্রে শুধু account A request allow করছে। অন্য account থেকে KMS key ব্যবহার করতে key-র নিজের policy-তেও allow লাগে। Bucket policy কোনো key-র permission দিতে পারে না। Trust policy-তে থাকে কে role assume করতে পারবে, আর key কোনো caller নয়। Role-এর আগে থেকেই এই key ব্যবহারের allow আছে, তাই আরও বিস্তৃত statement শুধু ঝুঁকি বাড়ায়।
