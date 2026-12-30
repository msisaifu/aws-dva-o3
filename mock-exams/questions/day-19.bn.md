# Day 19: Containers, ECR, ECS and Fargate

Bangla explanations for `day-19.md`. The questions stay in English, like the real exam.

## Question 1

Fargate-এ team শুধু task-এর দেখাশোনা করে, আর নিচের server চালায় AWS। EC2 capacity নিলে instance, তার update ও agent-এর দায়িত্ব team-এরই থাকে। একটি মাত্র instance-এ একই কাজ করতে হয়, আর সেটি নষ্ট হলে তার জায়গা নেওয়ার কিছু থাকে না। CodeBuild build চালায়, API চালাতে পারে না।

## Question 2

`aws ecr get-login-password` যে password দেয়, তা 12 ঘণ্টা চলে। তাই পুরোনো login-এর ওপর ভরসা না করে প্রতিটি build-এ নতুন password নেওয়া উচিত। Role-টি সোমবার push করতে পেরেছে, তাই সমস্যা permission-এ নয়। Tag-এর setting কাজে আসে login সফল হওয়ার পরে। Access key Docker-এর password নয়, আর এতে server-এ একটি দীর্ঘমেয়াদি secret যোগ হয়।

## Question 3

Contract test যাচাই করে producer ও consumer একই format মানে কি না, আর এটি প্রতিটি build-এ দ্রুত চলে। Load test দেখে বেশি traffic-এ আচরণ কেমন। End-to-end test ভুলটি ধরতে পারত, কিন্তু তার জন্য দুটি service-ই deploy করা থাকতে হয়। Coverage বাড়ালেও প্রতিটি service-এর test হয় event সম্পর্কে তার নিজের ধারণা দিয়েই।

## Question 4

Enhanced scanning Amazon Inspector ব্যবহার করে, language package-ও দেখে, আর নতুন দুর্বলতা জানা গেলে আবার scan করে। Basic scanning শুধু operating system package দেখে। Lifecycle policy image মোছে, কিছু জানায় না। Immutable tag নাম রক্ষা করে, আর repository policy access নিয়ন্ত্রণ করে।

## Question 5

Immutable tag থাকলে একটি tag সব সময় একটি image-ই বোঝায়, তাই সংশোধনের জন্য আলাদা tag লাগে। Mutable tag বা আবার ব্যবহার করা tag হলে `2.3.0`-এর দুটি অর্থ হতো, আর আগের অবস্থায় ফেরা হয়ে যেত অনুমানের খেলা। Login ঠিক আছে, কারণ ECR tag-টি ফিরিয়ে দিয়েছে, user-কে নয়।

## Question 6

Rule-টি সবচেয়ে নতুন 8টি image রাখে আর তার বেশি সব মুছে দেয়, তাই 12 - 8 = 4টি image যায়। সংখ্যাটি বলে কতটি থাকবে, কতটি মুছবে তা নয়। বয়স ধরে মুছতে অন্য count type লাগত। Tag status `any` tag দেওয়া image-ও ধরে, তাই কোনো service এখনো ব্যবহার করছে এমন পুরোনো image-ও মুছে যেতে পারে।

## Question 7

CodeBuild-এর test report-এর মেয়াদ 30 দিন, আর S3-তে export করলে bucket যতদিন রাখে, মূল ফলাফল ততদিন থাকে। দুটি cache-ই পরের build দ্রুত করার জন্য, আর তা বদলে যেতে বা খালি থাকতে পারে। Timeout ঠিক করে build কতক্ষণ চলবে, ফলাফল কতদিন থাকবে তা নয়।

## Question 8

Message-টির অর্থ, program অন্য processor-এর জন্য তৈরি, তাই image-কে task-এর x86 platform-এর সঙ্গে মিলতে হবে। ভুল ধরনের CPU বেশি দিলে লাভ নেই। Image pull হয়েছে, তাই execution role তার কাজ করেছে। Grace period ধীর application-কে সাহায্য করে, কিন্তু এটি তো শুরুই হতে পারে না।

## Question 9

Command-টি শুধু `$LATEST` বদলায়, আর version হলো code ও তার configuration-এর একটি স্থির snapshot, environment variable-সহ। নতুন version-এ নতুন মান থাকে, আর alias সেটি client-দের কাছে পৌঁছে দেয়। Restart বা অপেক্ষা করলে version 7 বদলায় না। Publish করা version কোনো command দিয়েও বদলানো যায় না।

## Question 10

চলমান task যে image দিয়ে শুরু হয়েছে সেটিই রাখে, তাই শুধু নতুন task নতুন image pull করে। Task definition না বদলালেও নতুন deployment task-গুলো বদলে দেয়। ECR কখনো task-এর ভেতরে image পাঠায় না। Scanning দুর্বলতা খোঁজে, আর grace period শুধু health check-এ প্রভাব ফেলে।

## Question 11

`secrets` ব্যবহার করলে task definition-এ শুধু একটি reference থাকে, আর task শুরু হওয়ার সময় ECS মানটি আনে। Base64 যে কেউ পড়ে উল্টে ফেলতে পারে। Dockerfile-এ রাখা মান image pull করতে পারে এমন সবাই পড়তে পারে। নতুন family-তেও password সাধারণ লেখা হিসেবেই দেখা যায়।

## Question 12

যে stack-এর প্রথম creation-ই ব্যর্থ, তার update করার মতো কোনো চালু অবস্থা নেই, তাই সেটি মুছে আবার তৈরি করতে হয়। Rollback চালিয়ে যাওয়ার কাজটি `UPDATE_ROLLBACK_FAILED`-এর জন্য। Drift detection resource-কে template-এর সঙ্গে মেলায়, কিছু ঠিক করে না। Deletion policy ঠিক করে পরে resource-এর কী হবে, stack update করা যাবে কি না তা নয়।

## Question 13

দুটি মানই desired count-এর শতাংশ: 6 × 0.5 = 3টি task সুস্থ থাকতে হবে, আর একসঙ্গে 6 × 1.5 = 9টি task থাকতে পারে। নিচের সীমা 6 হতে সর্বনিম্ন 100% লাগত। উপরের সীমা 12 হতে সর্বোচ্চ 200% লাগত। এই শতাংশগুলো একটি task কম-বেশি বোঝায় না।

## Question 14

`startPeriod` চলাকালে ব্যর্থ check গোনা হয় না, তাই worker লোড শেষ করতে পারে, আর পরে সত্যিকারের ব্যর্থতা ঠিকই ধরা পড়ে। Interval ছোট করলে তিনটি ব্যর্থতা আরও আগে হয়ে যায়। যে worker কোনো request নেয় না, target group তার ওপর আরেকটি check যোগ করে। যে command সব সময় সফল, তা কখনো নষ্ট worker ধরতে পারে না।

## Question 15

Filter policy default-এ message attribute দেখে। এই message-গুলোতে তা নেই, তাই scope body না করা পর্যন্ত কিছুই মেলে না। Raw delivery শুধু filter পার হওয়া message থেকে SNS-এর মোড়ক সরায়। Dead-letter queue ব্যর্থ delivery পায়, কিন্তু filter-এ বাদ পড়া message পাঠানোর চেষ্টাই হয়নি। Queue-এর ধরন filter বদলায় না।

## Question 16

Package-এর ফাইল আগে কপি করলে code বদলালে ধীর installation layer আর বাতিল হয় না। Multi-stage build-এ build tool ও source পেছনে থেকে যায়। Port-এর instruction শুধু একটি নোট। পরে মুছলে আগের layer ছোট হয় না। Tag image-এর নাম দেয়, কীভাবে তৈরি হয় তাতে প্রভাব ফেলে না।

## Question 17

প্রতিটি instruction একটি layer যোগ করে, আর পরে মুছলে ফাইলটি শুধু আড়ালে যায়, তাই image pull করতে পারে এমন যে কেউ token পড়তে পারে। Token-টি বদলাতে হবে এবং image-এর বাইরে রাখতে হবে। যাদের pull করার অনুমতি আছে, ECR-এর encryption at rest তাদের আটকায় না। Container-এর ভেতরে কোন user চলে, তাতে layer-এর বিষয়বস্তু বদলায় না।

## Question 18

সহজ `isAuthorized` উত্তরটি HTTP API-র সুবিধা, আর REST API তার authoriser থেকে একটি IAM policy আশা করে। Caching শুধু ফলাফল জমা রাখত, অথচ এখনো কোনো বৈধ ফলাফলই নেই। REST API `context` ঠিকই backend-এ পাঠায়। Token ফেরত পাঠালে API Gateway জানতে পারে না caller কী করতে পারবে।

## Question 19

Container শুরু হওয়ার আগে ECS তালিকার secret আনে, আর সে জন্য execution role ব্যবহার করে। Task role চলমান code-এর call-এর জন্য, অথচ এখনো কোনো code চলেনি। শুরু হতে থাকা task-এ developer-এর permission প্রযোজ্য নয়। Repository policy image-এর access নিয়ন্ত্রণ করে, secret-এর নয়।

## Question 20

Code 137-এর অর্থ container-কে জোর করে থামানো হয়েছে, আর memory-র রেখা দেখায় কেন। Team বৃদ্ধির কারণ খোঁজার সময় বেশি memory outage থামায়। ভুল processor-এর image কয়েক ঘণ্টা চলতই না। Log আসছে, তাই logging ঠিক আছে। Port বন্ধ থাকলে health check ব্যর্থ হতো, memory ভরে যেত না।

## Question 21

`TransactWriteItems` একাধিক table জুড়ে 100টি পর্যন্ত action একসঙ্গে নিতে পারে, কিন্তু সবগুলো একই account ও Region-এ থাকতে হবে। এই design-এর জন্য দুটি table-কে এক Region-এ থাকতে হতো। Transaction-এ condition দেওয়া যায়, যেমন stock শূন্যের নিচে নামা ঠেকাতে। Stream পরিবর্তন লিখে রাখে, transaction-এর জন্য তা লাগে না।

## Question 22

Fargate সব সময় `awsvpc` network mode ব্যবহার করে, যেখানে প্রতিটি task-এর নিজস্ব network interface থাকে, তাই load balancer-কে IP address-এ traffic পাঠাতে হয়। `bridge` mode Fargate-এ নেই। Public address target group-এর ধরন বদলায় না। Fargate এমন কোনো instance দেখায় না, যা register করা যায়।

## Question 23

ECS আগে `SIGTERM` পাঠায় আর default-এ 30 সেকেন্ড অপেক্ষা করে। Application সাড়া দিলে 10 সেকেন্ডের request-এর জন্য তা যথেষ্ট। সর্বনিম্ন 0% হলে release-এর সময় capacity আরও কমে। কোনো program `SIGKILL` ধরতে পারে না। Start period নতুন task-কে সাহায্য করে, থামতে থাকা task-এর জন্য কিছু করে না।

## Question 24

Interface endpoint-এর private IP address-এ VPN দিয়ে পৌঁছানো যায়, আর তার security group-কে port 443-এ server-গুলোকে ঢুকতে দিতে হবে। Route table-এ যা-ই থাকুক, gateway endpoint শুধু নিজের VPC-র ভেতরের resource-এর জন্য কাজ করে। NAT gateway traffic পাঠায় public address-এ। Public bucket শর্ত ভাঙে এবং data উন্মুক্ত করে।

## Question 25

`127.0.0.1` address-এ শুধু ভেতর থেকে পৌঁছানো যায়, তাই ভেতরের check কাজ করে আর load balancer কোনো উত্তর পায় না। `0.0.0.0`-এ শুনলে সমস্যা মেটে। Fargate port বদলায় না। `EXPOSE` instruction শুধু একটি নোট, কিছু খুলে দেয় না। Health check সাধারণ network request, এতে IAM permission লাগে না।

## Question 26

Queued mode-এ execution একে অন্যের জন্য অপেক্ষা করে একটি একটি করে চলে, আর কোনোটি বাদ পড়ে না। Default mode, superseded, এই overtaking হতে দেয়। বন্ধ transition বা approval execution-কে আরও বেশি অপেক্ষা করায়, তাই আরও বেশি execution বাদ পড়ে। Parallel mode-এ execution একই সময়ে চলে, তাই ক্রমের নিশ্চয়তা নেই।

## Question 27

Container শুরু হওয়ার আগেই log driver-কে CloudWatch Logs-এ পৌঁছাতে হয়, আর NAT gateway না থাকলে তার নিজস্ব interface endpoint লাগে। Gateway endpoint আছে শুধু S3 ও DynamoDB-র জন্য। বর্তমান S3 endpoint image layer-এর জন্য, log সেখানে যায় না। Driver ব্যবহার করে execution role, task role নয়।

## Question 28

Trust policy বলে কে role-টি assume করতে পারবে, আর task-এর ক্ষেত্রে সেটি ECS tasks service। এখনকার policy শুধু EC2-কে বিশ্বাস করে, যা instance profile-এর জন্য লাগে। `iam:PassRole` থাকে সেই ব্যক্তি বা pipeline-এর policy-তে, যে task চালু করে। Trust policy-তে application-এর permission লেখা হয় না, আর external ID third-party company-র জন্য।

## Question 29

দুটি মানই 100% হলে ECS 4টি task-এর একটিও থামাতে পারে না, পঞ্চমটিও চালু করতে পারে না, তাই কিছুই ঘটে না। সর্বোচ্চ 200% হলে আগে নতুন task চালু করে পুরো capacity ধরে রাখা যায়। সর্বনিম্ন 0% দিলেও আটকে থাকা কাটত, কিন্তু user-দের জন্য কোনো task না-ও থাকতে পারত। Circuit breaker ব্যর্থ task-এ সাড়া দেয়, আর এখানে কোনো task শুরুই হয়নি। 5টি task হলে দুটি সীমাই আবার 5।

## Question 30

দুই account-এর মধ্যে access-এ দুই পক্ষই লাগে: account A-তে repository policy, আর account B-তে যে role image pull করে, অর্থাৎ execution role। Task role ব্যবহার করে চলমান application, আর pull হয় তার আগে। Image-এর ভেতরের key দিয়ে সেই image pull করা যায় না, আর key-টি ফাঁস হতো। Tag-এর setting-এর সঙ্গে access-এর কোনো সম্পর্ক নেই।
