# Day 21: Week 3 deployment review

Bangla explanations for `day-21.md`. The questions stay in English, like the real exam.

## Question 1

EC2 capacity-তে team নিজেই instance type বেছে নেয়, তাই GPU পাওয়া যায়, আর স্থির ব্যবহারে instance ভালোভাবে কাজে লাগে। Fargate-এ CPU ও memory ঠিক করা যায়, কিন্তু GPU instance বেছে নেওয়া যায় না, task যত বড় বা যতগুলোই হোক। Lambda-তেও GPU নেই, আর তাতে বর্তমান task definition-ও বাদ দিতে হতো।

## Question 2

এই canary পাঁচ মিনিট 10% ধরে রাখে, তারপর সব সরিয়ে দেয়, তাই release-এ প্রায় 5 মিনিট লাগে। Linear configuration মাত্র এক মিনিট পরেই 20%-এ পৌঁছে যায়। লম্বা canary সীমা মানে, কিন্তু তিন গুণ সময় নেয়। All at once সব request সঙ্গে সঙ্গে নতুন version-এ পাঠায়।

## Question 3

`Globals`-এ থাকে SAM template-এর সব function-এর সাধারণ property, আর কোনো function চাইলে একটি মান আলাদা করতে পারে। Output deployment-এর পরে মান দেখায় বা export করে, আর একই stack তা import করতে পারে না। কুড়িটি stack কাজ বাড়ায়, আর stack policy শুধু update আটকায়। Condition ঠিক করে কিছু তৈরি হবে কি না, setting রাখে না।

## Question 4

Lambda 10 GB পর্যন্ত container image নেয়, আর image-এ যেকোনো system library রাখা যায়। .zip function-এর code ও সব layer মিলিয়ে unzip করা অবস্থায় সীমা 250 MB, তাই layer বা S3 দিয়ে upload কোনোটিই এই package-এর জায়গা করে দেয় না। Ephemeral storage চলার সময়ের অস্থায়ী ফাইলের জন্য, package-এর সীমা বাড়ায় না।

## Question 5

CodeDeploy ফাইল কপি করার ঠিক পরে এবং `ApplicationStart`-এর আগে এই hook চলে। `BeforeInstall`-এর সময় নতুন ফাইল তখনো আসেনি। `ApplicationStop` আসে আরও আগে, আর তা আগের version-এর। `ValidateService` সবশেষের hook, তখন application ভুল owner নিয়েই চলছে।

## Question 6

Policy validation একটি policy document যাচাই করে error, সতর্কতা ও বেশি বিস্তৃত statement-এর তালিকা দেয়, policy ব্যবহার হওয়ার আগেই। Last accessed information-এর জন্য এমন role লাগে, যা তার permission দিয়ে কাজ করেছে। CloudTrail করা call দেখায়, policy বিচার করে না। Policy generation বর্তমান ফাইল যাচাই না করে আগের কাজ থেকে নতুন policy লেখে।

## Question 7

`||`-এর পরে shell `echo` চালায়, আর তা সফল হয়, তাই CodeBuild একটি সফল command দেখে। এই অংশ না থাকলে `pytest`-এর error phase থামাত ও build শেষ করত। `pre_build`-এর ব্যর্থতা build ঠিকই থামায়, আর পরের phase তখন চলে না। Report ফলাফল দেখায়, build পাস হবে কি না তা ঠিক করে না।

## Question 8

Refresh token default-এ 30 দিন চলে, আর app user-কে কিছু না জিজ্ঞেস করেই তা দিয়ে নতুন ID ও access token নিতে পারে। ID token-এর মেয়াদও default-এ এক ঘণ্টা। Device হারালে তাতে রাখা password বড় ঝুঁকি। Guest access sign in না করা মানুষকেও AWS credentials দেয়, তাই API জানত না user কে।

## Question 9

যে pod-এর নিজের role নেই, সে node-এর role ব্যবহার করতে পারে, তাই node-এর সবকিছু একই access পায়। Team-এর উচিত application A-র service account-এর সঙ্গে একটি role যুক্ত করা, আর node role থেকে permission-টি সরানো। Deployment ও Service AWS credentials দেয় না। S3 দেখে কে call করছে, container image কোথা থেকে এসেছে তা জানে না।

## Question 10

প্রথম ব্যর্থ event আসল কারণটি বলে: একটি function-এর কমপক্ষে 128 MB memory লাগে। Function আগেই ব্যর্থ হওয়ায় table ও queue শুধু বাতিল হয়েছে, তাই তাদের permission বা ক্রমে কোনো ভুল নেই। Rollback স্বাভাবিকভাবে চলছে, আর হাতে তা চালিয়ে যাওয়ার কাজটি `UPDATE_ROLLBACK_FAILED`-এর জন্য।

## Question 11

Denied topic সাধারণ ভাষায় বর্ণনা করা হয়, তাই অন্য শব্দে করা request-ও এটি চিনতে পারে। Word filter শুধু হুবহু শব্দ খোঁজে, আর "Which shares should I buy?" ধরতে পারত না। টাকার অঙ্ক mask করলে data লুকায়, কিন্তু পরামর্শ তখনও দেওয়া যায়। Investment advice কোনো misconduct নয়, তাই content filter তা চিনতে পারে না।

## Question 12

Stack-এর নামই stack চেনায়, তাই দ্বিতীয় command test stack-টিকেই update করে production বানিয়ে দিয়েছে। দুটি নাম দিলে একই template দুটি আলাদা stack তৈরি করে। Template-এর দুটি কপি দ্রুত আলাদা হয়ে যায়, আর stack-এর নাম একই থাকলে সমস্যাও থেকে যায়। Bootstrapping CDK-র বিষয়। Termination protection stack মোছা ঠেকায়, update হতে দেয়।

## Question 13

Fake ততটাই সত্য, যতটা তার লেখক জানেন, আর এটির গঠন এমন, যা DynamoDB কখনো ফেরত দেয় না। আসল response-কে নমুনা ধরে integration test দিয়ে যাচাই করলে এই ফাঁক বন্ধ হয়। Test আগেই প্রতিটি লাইন চালায়, তাই বেশি coverage বা দ্বিতীয়বার চালানো একই ভুল ফল দেয়। Error ধরে ফেললে ভুলটি লুকিয়ে যায় আর ভুল দাম দেখায়।

## Question 14

অল্প কয়েকটি item লাগলে Scan অপচয়, কিন্তু এই কাজে সত্যিই সব item লাগে, আর তা খুব কম চলে। বছরে একবারের কাজের জন্য GSI রাখলে সারা বছর storage ও write capacity-র খরচ হয়, আর তার একই key hot partition তৈরি করে। সম্ভাব্য key হয়তো জানাই নেই। Limit যা-ই লেখা হোক, এক page-এ সর্বোচ্চ 1 MB থাকে, তাই export অসম্পূর্ণ হতো।

## Question 15

এই action সিদ্ধান্তটি লিখে রাখে, আর এর resource শুধু ওই একটি approval action-এর ARN-এ সীমিত করা যায়। Execution শুরু করাটাই তো manager-এর করা চলবে না, আর তাতে কিছু approve-ও হয় না। সব action দিলে pipeline বদলানো ও মোছার permission-ও থাকত। Topic শুধু জানায় যে একটি approval অপেক্ষা করছে, আর তাতে পাঠানো message কোনো উত্তর নয়।

## Question 16

API key ও WAF rule যাচাই হয় integration-এর আগে, তাই ফিরিয়ে দেওয়া request কখনো function-এ পৌঁছায় না, log-ও থাকে না। DynamoDB permission না থাকলে তা চলমান function-এর ভেতরে, তার log-এ দেখা যায়। Response-এর format ভুল হলে 502 আর function ধীর হলে 504 আসে, আর দুই ক্ষেত্রেই function চলেছে।

## Question 17

ECS default-এ `SIGTERM` ও `SIGKILL`-এর মাঝে 30 সেকেন্ড অপেক্ষা করে, আর container-এর `stopTimeout` এই সময় ঠিক করে। Health check-এর interval বলে চলমান container কত ঘন ঘন যাচাই হবে। Grace period শুরু হতে থাকা task-কে রক্ষা করে, থামতে থাকা task-কে নয়। Task বেশি হলেও প্রতিটি থামতে থাকা task মাত্র 30 সেকেন্ডই পায়।

## Question 18

Secrets Manager অন্য Region-এ secret-এর কপি রাখতে পারে, আর মান rotate হলে সেগুলোও update করে। দ্বিতীয় Region যখন দরকার, ঠিক তখনই প্রথম Region-এর call ব্যর্থ হয়। Parameter Store-এ Region জুড়ে কপি বা rotation-এর ব্যবস্থা নেই, তাই সেই code team-কে লিখতে হতো। Stack parameter পড়া যায়, আর পরের rotation-এর পরে তা পুরোনো হয়ে যায়।

## Question 19

CodeDeploy পায় build artifact, repository নয়, আর এই artifact-এ আছে শুধু `app` folder। AppSpec ফাইলটি bundle-এর root-এ থাকতে হবে, আর তাতে যে script-এর নাম আছে সেগুলোও সঙ্গে থাকতে হবে। Buildspec-এর format আলাদা, আর তা CodeBuild-এর। Agent কাজ করছে, কারণ সে bundle খুলেছে। `post_build`-এর command চলে build machine-এ, server-এ নয়।

## Question 20

একটি PUT-এ সর্বোচ্চ 5 GB পাঠানো যায়। এর চেয়ে বড় object-এর জন্য multipart upload লাগে, যাতে error হলে শুধু একটি অংশ আবার পাঠানো যায়। Versioning object-এর পুরোনো কপি রাখে, অংশ জোড়া দেয় না। Storage class খরচ ও access-এ প্রভাব ফেলে, request-এর আকারে নয়। একটি PUT-এর presigned URL-এও একই সীমা থাকে।

## Question 21

একটি account ও Region-এর সব function একই concurrency limit ভাগ করে, তাই test চললে production-এর জন্য মাত্র 100টি execution থাকত। আলাদা account-এর নিজস্ব limit থাকে, আর তা production-এর মতোই আচরণ করতে পারে। Local API-তে service-এর কোনো limit নেই। রাতে user কম থাকে, কিন্তু তাদের ঝুঁকি থেকেই যায়। Contract test format যাচাই করে, load সম্পর্কে কিছু বলে না।

## Question 22

Asymmetric key-র private অংশ KMS-এর ভেতরে sign করে, আর public অংশ যার কাছে আছে সে offline-এই signature যাচাই করতে পারে। Data key দিলে প্রতিটি partner নিজেই এমন মান তৈরি করতে পারত, তাই তাতে প্রেরক প্রমাণ হয় না। Grant কাজ করে শুধু KMS call করা AWS principal-এর জন্য। ARN কেবল একটি নাম, আর key ব্যবহার করতে AWS-এ call লাগত।

## Question 23

CloudFormation resource চেনে logical ID দিয়ে, তাই নতুন নাম মানে নতুন resource, আর পুরোনোটি template থেকে উধাও। `DeletionPolicy: Retain` না থাকলে পুরোনো table তার data-সহ মুছে যায়। Change set-এ একটি যোগ ও একটি বাদ দেখা যাচ্ছে, নাম বদল বা error নয়। Drift বোঝায় CloudFormation-এর বাইরে করা পরিবর্তন।

## Question 24

Rollback trigger থাকলে CloudFormation update-এর সময় alarm-টি দেখে, আর তা বেজে উঠলে stack আগের অবস্থায় ফেরায়। Stack policy বাছাই করা resource রক্ষা করে, metric-এ সাড়া দেয় না। Drift detection হাতে করা পরিবর্তন জানায়, কিছু ঠিক করে না। Approval-এ একজন মানুষ লাগে, আর update-এর পরে error ঠেকানোর সময় থাকে না।

## Question 25

Gateway endpoint কাজ করে route table-এর একটি entry দিয়ে, আর subnet B-র execution-এর জন্য এমন entry নেই, বাইরে যাওয়ার অন্য পথও নেই। Permission না থাকলে এক subnet-এ timeout নয়, দুটিতেই `AccessDenied` আসত। Timeout বাড়ালে function শুধু আরও বেশি অপেক্ষা করে। Connection function নিজেই খোলে, তাই ভেতরে আসার rule-এর কোনো ভূমিকা নেই।

## Question 26

একটি essential container শেষ হলে ECS task-এর সব container থামায়, তাই যে সহায়ক container না হলেও চলে, তা essential হওয়া উচিত নয়। API essential না হলে নষ্ট API নজর এড়িয়ে যেতে পারত, আর statistics container তখনও task-টি থামিয়ে দিত। Grace period শুরুর সময়ের load balancer check-এ প্রভাব ফেলে। Circuit breaker ব্যর্থ deployment-এ সাড়া দেয়, দৈনন্দিন crash-এ নয়।

## Question 27

Container শুরু হওয়ার আগে task-কে Secrets Manager থেকে secret আনতে হয় এবং log driver-কে CloudWatch Logs-এ যুক্ত করতে হয়, আর দুটির জন্যই private পথ লাগে। ARN-টি Secrets Manager-এর, তাই Parameter Store (`ssm`) এখানে আসে না। Task definition register করে developer বা pipeline। STS অস্থায়ী credentials দেয়, কখনো database password যাচাই করে না।

## Question 28

Circuit breaker শুধু সেই task দেখে, যা শুরু হয় না বা সুস্থ হয় না, আর এই task-গুলো দেখতে সুস্থ। Alarm দেখে user যা টের পায়, আর তা বেজে উঠলে ECS deployment-টি rollback করতে পারে। সর্বনিম্ন শতাংশ পরিবর্তনের সময় capacity রক্ষা করে। Lifecycle policy বয়স বা সংখ্যা ধরে image মোছে, আর লম্বা grace period check-কে আরও ধৈর্যশীল করে, কড়া নয়।

## Question 29

Rollback code ফিরিয়ে আনে, data নয়, তাই যতক্ষণ ফেরার সম্ভাবনা আছে, database-কে দুই version-এর সঙ্গেই মিলতে হবে। আগে যোগ করা আর অনেক পরে মোছা ঠিক সেটিই দেয়। CodeDeploy-এ database ফিরিয়ে আনার কোনো ব্যবস্থা নেই। একসঙ্গে সব release করলে একই ভুল সব user দেখে, আর alarm না থাকলে ত্রুটিপূর্ণ version থেকেই যায়।

## Question 30

Service-এর কোনো rollout নেই, তাই ভুল selector সঙ্গে সঙ্গে কার্যকর হয়, আর traffic পাঠানোর মতো কোনো pod থাকে না। বাকি তিনটি পরিবর্তন একটি rollout শুরু করে, আর প্রথম নতুন pod কখনো ready হয় না: সে image pull করতে পারে না, probe-এ ব্যর্থ হয় বা `Pending` থাকে। কোনো pod কম থাকা চলবে না বলে এসব ক্ষেত্রে পুরোনো 4টি pod user-দের সেবা দিতে থাকে।
