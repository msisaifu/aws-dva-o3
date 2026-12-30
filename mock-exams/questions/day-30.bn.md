# Day 30: Light review and readiness decision

Bangla explanations for `day-30.md`. The questions stay in English, like the real exam.

## Question 1

Default timeout 3 সেকেন্ড, সর্বোচ্চ 1,800 সেকেন্ড; তাই 1,500 সেকেন্ড দিলে 22 মিনিটের run-এর জন্য যথেষ্ট সময় থাকে। Reserved concurrency ঠিক করে একসঙ্গে কতগুলো copy চলবে, কতক্ষণ চলবে তা নয়। Handler-এর বাইরের initialisation পর্বের সীমা অনেক কম। SnapStart cold start ছোট করে, handler-এর সময় বাড়ায় না।

## Question 2

উত্তর না পেলে approval action default হিসেবে 7 দিন পরে ব্যর্থ হয়, আর execution production-এর আগেই থেমে যায়। তাই নয় দিন পরে সেটি আর অপেক্ষায় থাকে না। নীরবতা কখনো অনুমোদন হিসেবে গণ্য হয় না। Action ব্যর্থ হলে pipeline নিজে থেকে আবার শুরু হয় না।

## Question 3

Standard parameter-এ সর্বোচ্চ 4 KB রাখা যায়, advanced parameter-এ 8 KB। `SecureString` মান encrypt করে, tier-এর সীমা বাড়ায় না। `StringList` কমা দিয়ে আলাদা করা মান রাখে, সীমাও একই। Path হলো শুধু parameter-এর নাম।

## Question 4

Reserved concurrency 0 হলে প্রতিটি নতুন invocation throttle হয়, আর message-গুলো queue-তেই থাকে। Timeout এক সেকেন্ড করলেও function শুরু হয় এবং থামার আগে message পাঠিয়ে ফেলতে পারে। Memory কমালে শুধু ধীর হয়। Delivery delay কিছু সময়ের জন্য নতুন message-এ খাটে, আগে থেকে অপেক্ষায় থাকা message-এ নয়।

## Question 5

`GetParametersByPath` একটি path-এর, যেমন `/booking/prod`, নিচের সব parameter ফেরত দেয়, তাই নতুন setting নিজে থেকেই আসে। `GetParameter` একটিমাত্র parameter দেয়। `GetParameters` একাধিক দেয়, কিন্তু request-এ প্রতিটি নাম লাগে। `GetParameterHistory` একটি parameter-এর আগের version-গুলো দেখায়।

## Question 6

Refresh token default-এ 30 দিন থাকে, সর্বোচ্চ 10 বছর হতে পারে; app এটি দিয়ে password ছাড়াই নতুন স্বল্পমেয়াদি token নেয়। ID আর access token-ই সেই স্বল্পমেয়াদি token, এগুলোর মেয়াদ কয়েক দিন হতে পারে না। Identity pool temporary AWS credentials দেয়, user pool-এ কখন আবার sign in করতে হবে তাতে এর প্রভাব নেই।

## Question 7

`CodeDeployDefault.HalfAtATime` 8টির মধ্যে সর্বোচ্চ 4টি instance একসঙ্গে হালনাগাদ করে, বাকি 4টি চালু থাকে। `CodeDeployDefault.OneAtATime` হলো EC2-র default, আর release এখন ধীর হওয়ার কারণও সেটিই। `CodeDeployDefault.AllAtOnce` সব instance একসঙ্গে সেবার বাইরে নিত। `CodeDeployDefault.LambdaCanary10Percent5Minutes` Lambda function-এর version-গুলোর মধ্যে traffic সরায়, EC2-তে খাটে না।

## Question 8

1 মিনিটের চেয়ে সূক্ষ্ম resolution-এর data point CloudWatch 3 ঘণ্টা রাখে, এরপর শুধু দীর্ঘতর সময়ের মান থাকে। Custom metric এক দিন পরে মুছে যায় না, প্রতি মিনিটের মান দেখা যাওয়াই তার প্রমাণ। Alarm metric পড়ে, কতদিন জমা থাকবে তাতে এর প্রভাব নেই। যতক্ষণ আছে, console-ও high-resolution data দেখাতে পারে।

## Question 9

EventBridge Scheduler নির্দিষ্ট সময়ে একবার একটি target চালু করতে পারে, আর schedule-গুলো নিজেই রাখে। SQS delay সর্বোচ্চ 15 মিনিট। TTL মেয়াদ শেষের পরে কোনো এক সময় item মোছে, সাধারণত কয়েক দিনের মধ্যে, তাই reminder দেরিতে আসতে পারে। Function সর্বোচ্চ 30 মিনিট চলতে পারে, আর অপেক্ষার সময়েরও দাম দিতে হয়।

## Question 10

AWS WAF Application Load Balancer-এ যুক্ত করা যায়, আর geographic match rule দেশ অনুযায়ী request অনুমোদন বা বাতিল করে। AWS Shield Standard নিজে থেকেই DDoS আক্রমণ থেকে রক্ষা করে, দেশের জন্য তার কোনো rule নেই। Security group চেনে port আর address range, দেশ নয়। Password policy বলে password কেমন হবে, অবস্থানের সঙ্গে তার সম্পর্ক নেই।

## Question 11

Synchronous Lambda invocation সর্বোচ্চ 6 MB ফেরত দিতে পারে, যা API Gateway-র সীমার চেয়ে কম; তাই client-এর সরাসরি S3 থেকে file নেওয়া উচিত। Memory বাড়ালে Lambda কত বড় payload নেয় তা বদলায় না। Request ব্যর্থ হচ্ছে আকারের জন্য, সময়ের জন্য নয়। Layer-এ থাকে function-এর code, response-এ তার প্রভাব নেই।

## Question 12

`sam remote invoke` deploy করা function-কে ডাকে, তাই তার নিজের execution role আর configuration পরীক্ষা হয়। `sam local start-lambda` একটি local endpoint দেয়, যেখানে code চলে developer-এর credentials দিয়ে। `sam sync --watch` development stack-এ code-এর পরিবর্তন পাঠায়, কিছু invoke করে না। `sam local generate-event` শুধু একটি নমুনা event লেখে।

## Question 13

CodeGuru Profiler চলমান application থেকে data নিয়ে দেখায় কোন method CPU ব্যবহার করছে, Java ও Python-এর জন্য। Compute Optimizer instance আর function-এর অন্য আকার সুপারিশ করে, code-এর ভেতরে দেখে না। X-Ray service-গুলোর মধ্যকার call-এর সময় দেখায়, এখানে তেমন call নেই। CloudTrail AWS API call রেকর্ড করে।

## Question 14

Secrets Manager একটি secret অন্য Region-এ replicate করতে পারে, আর মূলটি rotate হলে copy-গুলোও হালনাগাদ হয়। Parameter Store-এ rotation নেই, copy করার ব্যবস্থাও নেই, আর reminder মানে হাতের কাজ। Replication ছাড়া network path যা-ই হোক, Singapore-কে Sydney থেকেই secret পড়তে হতো। Lifecycle rule object সরায় বা মোছে, নতুন মান অন্য Region-এ copy করে না।

## Question 15

`BatchWriteItem` এক call-এ সর্বোচ্চ 25টি put বা delete request নেয়, তাই 60টি reading-এর জন্য তিনটি call লাগে। `ValidationException` মানে request-টি ভুল, আবার পাঠালেও ব্যর্থ হবে। বেশি write capacity throttling-এ কাজে লাগে, আর তার error আলাদা। `UnprocessedItems` response-এর অংশ, একটি বৈধ call যা লিখতে পারেনি তার তালিকা।

## Question 16

Default-এ EventBridge 24 ঘণ্টা ধরে সর্বোচ্চ 185 বার চেষ্টা করে, তারপর event বাদ দেয়, যদি না target-এর dead-letter queue সেটি রাখে। আরেকটি pattern দিলে বেশি event মিলত, কিন্তু একই event তখনও হারাত। Retry-র সীমা 24 ঘণ্টা আর 185 বার থেকে শুধু কমানো যায়, তাই 40 ঘণ্টা ঢাকা যায় না। Schema discovery event-এর গঠন রাখে, event নয়।

## Question 17

SQS default-এ message 4 দিন রাখে, সর্বোচ্চ 14 দিন, তাতে 10 দিন ঢেকে যায়। Visibility timeout খাটে consumer message নেওয়ার পরে, আর এখানে consumer-ই নেই। Dead-letter queue-তে যায় সেই message যা `maxReceiveCount`-এর বেশি বার নেওয়া হয়েছে, তাই না-পড়া message কখনো সেখানে যায় না। Long polling বদলায় consumer কীভাবে message-এর জন্য অপেক্ষা করে।

## Question 18

মান সরাসরি না দিলে SDK provider chain থেকে task role-এর credentials নেয় এবং মেয়াদ শেষের আগেই নবায়ন করে। Task execution role task চালু করতে লাগে, application-এর call-এ নয়। Access key-র মেয়াদ শেষ হয় না ঠিকই, কিন্তু সেগুলো দীর্ঘমেয়াদি credentials, আর অন্যরা task definition-এ তা পড়তে পারে। সময় গেলে `ExpiredToken` দূর হয় না, কারণ client একই পুরোনো মান পাঠাতে থাকে।

## Question 19

CodeArtifact token default-এ 12 ঘণ্টা থাকে; `aws codeartifact login --tool npm` নতুন token নিয়ে npm-এ বসিয়ে দেয়। `npm cache clean` দিয়ে cache মুছলেও মেয়াদোত্তীর্ণ token থেকেই যায়। Upstream অন্য repository-র package যোগ করে, developer-কে sign in করায় না। `aws ecr get-login-password` Amazon ECR-এর container image-এর জন্য password দেয়।

## Question 20

Throttling আর system error-এ Lambda asynchronous event নিজের internal queue-তে ফেরত রাখে এবং default-এ সর্বোচ্চ 6 ঘণ্টা চেষ্টা চালায়, তাই 20 মিনিটের চাপে কিছু হারায় না। আরও দুইবার চেষ্টার সীমা খাটে function-এর নিজের code-এর error-এ। S3 আগেই event হস্তান্তর করেছে, তাই `Throttles` বা 429 সে দেখে না। Bucket-এর কোনো dead-letter queue নেই।

## Question 21

EventBridge partner-এর event নেয় partner event bus-এ, আর আলাদা pattern-এর দুটি rule workflow বা queue বেছে নেয়। SNS topic নিজে থেকে partner-এর এই event নিতে পারে না, সরাসরি Step Functions workflow-ও চালু করতে পারে না। Default bus-এ আসে AWS service-এর event, আর একটি rule হলে প্রতিটি event দুই target-এই যেত। Stream নিলে consumer লেখা আর partner-কে যুক্ত করা, দুটিই trader-কে করতে হতো।

## Question 22

Method-এ scope থাকলে API Gateway access token চায় এবং তার scope method-এর scope-এর সঙ্গে মেলায়; ID token-এ `bookings/write` কখনো থাকে না। আলাদা header-এ দেওয়া scope sign করা নয়, যাচাইও হয় না। Refresh token শুধু user pool থেকে নতুন token নিতে লাগে। API key usage plan-এর জন্য client চেনায়, token-এর বিকল্প নয়।

## Question 23

Guided deployment উত্তরগুলো `samconfig.toml`-এ রাখতে পারে, আর `sam deploy` সেখান থেকেই পড়ে। `buildspec.yml`-এ থাকে CodeBuild project-এর command। `appspec.yml` একটি CodeDeploy deployment-এর বর্ণনা দেয়। `cdk.json` CDK CLI-কে জানায় CDK program কীভাবে চালু করতে হবে।

## Question 24

Key না থাকলে `UpdateItem` নতুন item তৈরি করে; `attribute_exists` condition থাকলে এমন call `ConditionalCheckFailedException` দিয়ে ব্যর্থ হয়। `attribute_not_exists` দিলে শুধু ভুল booking number-ই গৃহীত হতো। `ReturnValues` item দেখায়, কিন্তু ততক্ষণে সেটি তৈরি হয়ে গেছে। খরচ হওয়া capacity জানায় write-এর দাম কত, booking ছিল কি না তা নয়।

## Question 25

প্রতিটি read-এ 1 unit লাগে, তাই একটি key-র জন্য প্রতি সেকেন্ডে 5,000 unit দরকার; কিন্তু table-এর মোট যা-ই হোক, একটি partition দিতে পারে শুধু 3,000। 2 KB-র item 4 KB ধরা হয়, অর্থাৎ 1 unit, 2 নয়। অর্ধেক capacity অন্য ধরনের read-এর জন্য রেখে দেওয়ার কোনো নিয়ম নেই। অনেক key-তে ছড়ানো থাকলে provisioned table এর চেয়ে অনেক বেশি read দিতে পারে।

## Question 26

Application call-এর আগেই মানগুলো বদলে দেয়, তাই model সেগুলো কখনো পায় না, আর পরে application চিঠিটি সম্পূর্ণ করতে পারে। Guardrail mask করলে আসল মান আর ফিরিয়ে দেয় না, ফলে চিঠি অসম্পূর্ণ থাকে। Model AWS KMS ডাকতে বা কোনো মান decrypt করতে পারে না। Retention mode `none` নিয়ন্ত্রণ করে request-এর পরে কী জমা থাকবে, কিন্তু মানগুলো তবুও পাঠানো হতো।

## Question 27

Kubernetes deployment `ProgressDeadlineExceeded` জানায়, কিন্তু নিজে থেকে ফিরে যায় না; তাই developer-কে `kubectl rollout undo` চালাতে হয় বা আগের manifest apply করতে হয়। অপেক্ষা করলে কিছু বদলায় না। Replica শূন্য করলে পুরোনো pod-ও থেমে যেত, ব্যবহারকারীরা উত্তর পেত না। Readiness probe না থাকলে rollout এগিয়ে গিয়ে সচল pod-এর জায়গায় ত্রুটিপূর্ণ pod বসাত।

## Question 28

FIFO queue-এর `MessageGroupId` লাগে group-এর ভেতরে ক্রম রাখতে, আর content-based deduplication বন্ধ থাকলে পুনরাবৃত্তি চিনতে `MessageDeduplicationId`-ও লাগে। Standard queue-তে `DelaySeconds` ঐচ্ছিক, আর FIFO queue-তে delay পুরো queue-এর জন্য ঠিক করা হয়। `VisibilityTimeout` queue বা receive-এর বিষয়। `ReceiptHandle` পাওয়া যায় message নেওয়ার সময়, আর তা দিয়ে message মোছা হয়।

## Question 29

KMS key IAM policy দিয়ে ব্যবহার করা যায় শুধু key policy তা অনুমোদন করলে, আর role assume করা যায় শুধু trust policy caller-কে গ্রহণ করলে। একই account-এর queue, bucket বা function-এর ক্ষেত্রে resource-এর policy খালি থাকলেও চলে, identity-based allow-ই যথেষ্ট। অন্য account-এর caller থাকলে, বা explicit deny থাকলে, এদের policy গুরুত্বপূর্ণ হয়ে ওঠে।

## Question 30

Version publish হওয়ার সময় Lambda snapshot নেয়, তাই `$LATEST` দিয়ে পরীক্ষা করলে তখনও স্বাভাবিক cold start দেখা যায়; আর provisioned concurrency থাকা version SnapStart ব্যবহার করতে পারে না। 1,769 MB কোনো ন্যূনতম সীমা নয়, এই মাত্রায় function একটি পুরো vCPU পায় মাত্র। VPC-র দরকার নেই। Java-র জন্য SnapStart-এ বাড়তি খরচ নেই, Python আর .NET function-কে snapshot-এর দাম দিতে হয়।
