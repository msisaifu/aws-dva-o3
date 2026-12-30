# Day 18: CodePipeline and CodeDeploy

Bangla explanations for `day-18.md`. The questions stay in English, like the real exam.

## Question 1

Linear মানে সমান মাপের অনেকগুলো ধাপ, আর নামেই ধাপের আকার ও বিরতি লেখা আছে। Canary configuration-এ ধাপ মাত্র দুটি: প্রথমে 10%, পরে বাকি 90%। `LambdaAllAtOnce` সব traffic সঙ্গে সঙ্গে সরায়, আর `HalfAtATime` EC2 বা on-premises server-এর জন্য।

## Question 2

Transition বন্ধ করলে execution সেই stage-এর আগে থেমে যায়, আর আগের stage-গুলো চলতে থাকে। Source stage-এর পরেই বন্ধ করলে কিছুই build বা test হবে না। Test environment-এর জন্য build action দরকার, আর pipeline মুছে ফেললে সব থেমে যায় এবং তার history হারিয়ে যায়।

## Question 3

Blue/green-এ পুরোনো instance-গুলো নতুনগুলোর পাশে চলতে থাকে, তাই ফিরে যাওয়া মানে শুধু traffic ঘুরিয়ে দেওয়া। In-place-এর তিনটি configuration-ই server-এর পুরোনো version মুছে তার জায়গায় নতুনটি বসায়। ফিরতে হলে আবার deploy করতে হয়, তাতে সময় বেশি লাগে।

## Question 4

V2 pipeline-এ এমন trigger আছে, যা tag, branch বা pull request দিয়ে filter করে। Approval দিলেও প্রতিটি commit-এ execution শুরু হতো। Parallel mode ঠিক করে execution-গুলো পাশাপাশি কীভাবে চলবে, কী দিয়ে শুরু হবে তা নয়, আর transition বন্ধ করলে সব execution-ই আটকে থাকে।

## Question 5

`OneAtATime` একবারে একটি instance update করে, বাকি 7টি চালু থাকে। `HalfAtATime` একসঙ্গে 4টি instance সরাতে পারে, আর `AllAtOnce` 8টিই। Canary configuration Lambda alias-এর traffic সরায়, EC2 instance-এ এটি চলে না।

## Question 6

`AutoPublishAlias` একটি version publish করে alias-কে তার দিকে নেয়, আর `DeploymentPreference` traffic সরানোর ধরন ও alarm ঠিক করে। `EventInvokeConfig` asynchronous invocation-এর জন্য, `ReservedConcurrentExecutions` একসঙ্গে চলা request সীমিত করে, আর `Layers` shared code যোগ করে।

## Question 7

Stubber আগে থেকে তৈরি উত্তর ফেরত দেয়, error-ও, তাই test দ্রুত হয় এবং প্রতিবার একই ফল দেয়। `sam remote invoke` function-টি AWS-এ চালায়। তৈরি করা event হলো function-এর input, DynamoDB-র উত্তর নয়। Load test-এ আসল service লাগে, আর throttling নিশ্চিতভাবে ঘটে না।

## Question 8

দুই মিনিট পর শুধু প্রথম 10% সরেছে, আর alarm বাজলে CodeDeploy সঙ্গে সঙ্গে তা ফিরিয়ে নেয়। 5 মিনিট হলো দ্বিতীয় ধাপের আগের সময়, rollback-এর বিলম্ব নয়। বাকি 90% সরে শুধু alarm না বাজলে, আর alias থেকে যায়, কারণ traffic কোথায় যাবে তা সে-ই ঠিক করে।

## Question 9

Approval-এর আগেই change set তৈরি থাকতে হবে, যাতে manager সেটি পড়তে পারেন, আর execute হবে শুধু তার পরে। Approval আগে রাখলে দেখার মতো কিছুই থাকে না। শেষে রাখলে দেরি হয়ে যায়, আর drift detection হাতে করা পরিবর্তন দেখায়, পরিকল্পিত পরিবর্তন নয়।

## Question 10

Retry করলে একই execution-এ একই artifact দিয়ে ব্যর্থ stage-টি আবার চলে। খালি commit দিলে নতুন build-সহ নতুন execution শুরু হয়। Transition শুধু execution আটকে রাখে, ব্যর্থ action আবার চালায় না। Rollback করলে stage-এ পুরোনো একটি version চলে যেত।

## Question 11

প্রতিটি copy একটি নতুন object, তাই সেটি আবার function চালু করে। Output আলাদা জায়গায় রাখলে এই চক্র ভাঙে। Versioning থাকলেও নতুন version মানে নতুন object তৈরির event-ই। S3 FIFO queue-তে event পাঠাতে পারে না, আর S3 event filter key-এর prefix ও suffix দেখে, metadata নয়।

## Question 12

একই `runOrder`-এর action পাশাপাশি চলে, আর বড় সংখ্যারটি শুরু হয় ছোটটি শেষ হলে। তাই stage-এ লাগে 4 মিনিট, তারপর পাশাপাশি চলা দুটির মধ্যে বেশি সময়েরটি, অর্থাৎ 6 মিনিট। 13 এলে সব যোগ করা হয়েছে, 7 এলে কম সময়েরটি ধরা হয়েছে, আর 6 এলে deployment বাদ পড়েছে।

## Question 13

CodeDeploy নতুন task-গুলো দ্বিতীয় target group-এ চালু করে, তারপর load balancer-এর traffic সেদিকে নেয়। Agent লাগে শুধু EC2 বা on-premises server-এ। Alias হলো Lambda deployment-এর জন্য। ECS-এর AppSpec file-এ task definition, container আর port-এর নাম থাকে, এটি file copy করে না।

## Question 14

উত্তর না পেলে approval 7 দিন পর ব্যর্থ হয়, সঙ্গে stage-ও ব্যর্থ হয়। Team stage-টি retry করে নতুন approval request পেতে পারে। CodePipeline এর বেশি অপেক্ষা করে না, নিজে থেকে কখনও approve করে না, আর execution-কে আগের stage-এ ফেরত পাঠায় না।

## Question 15

AWS WAF HTTP API-তে যুক্ত হয় না, কিন্তু CloudFront-কে রক্ষা করে, আর CloudFront request API-তে পাঠাতে পারে। CloudFront-এর জন্য web ACL `us-east-1`-এ তৈরি করতে হয়। WAF Lambda function-কে সরাসরি রক্ষা করে না। Shield Standard DDoS আক্রমণ ঠেকায়, SQL injection-এর rule এতে নেই।

## Question 16

নতুন bundle বসানোর আগেই `ApplicationStop` চলে, তাই CodeDeploy আগে থেকে থাকা version-এর script ব্যবহার করে। নতুন instance-এ তেমন কিছু নেই। এই hook `ValidateService`-এর ওপর নির্ভর করে না, `timeout` ঐচ্ছিক, আর deployment-এর ধরন হলো deployment group-এর একটি setting।

## Question 17

Stack মুছলেও `Retain` table-টি account-এ রেখে দেয়, আর একটি account ও Region-এ table-এর নাম একটিই হতে পারে। Developer table-টি নতুন stack-এ import করতে পারেন, অথবা অন্য নাম দিতে পারেন। মুছে ফেলার পর table-এর নাম আটকে থাকে না, import থাকলে export বদলানোই আটকে যেত, আর মুছে ফেলা stack-এর কোনো change set বাকি থাকে না।

## Question 18

`ValidateService` EC2-র শেষ hook এবং application চালু হওয়ার পরে চলে, তাই script ব্যর্থ হলে deployment-ও ব্যর্থ হয়। Lambda function-সহ `BeforeAllowTraffic` হলো Lambda ও ECS deployment-এর জন্য। `BeforeInstall` নতুন file copy হওয়ার আগে চলে, আর `post_build` CodeBuild-এর অংশ।

## Question 19

একটি Region-এ account-এর সব API একই সীমা ভাগ করে নেয়, তাই এই stage-এ সীমা বসালে test পুরোটা খরচ করতে পারবে না। Cache থেকে দেওয়া উত্তরও API Gateway-এর request হিসেবে গোনা হয়। Deployment হলো API-র একটি snapshot, সীমার ওপর এর প্রভাব নেই, আর reserved concurrency Lambda-কে সীমিত করে, API Gateway-কে নয়।

## Question 20

CodeDeploy alias-এর traffic সরায়, কিন্তু alias ছাড়া ARN `$LATEST`-এ যায়, যেখানে নতুন code সঙ্গে সঙ্গেই থাকে। `$LATEST` স্পষ্ট করে লিখলেও ফল একই। অন্য configuration-ও শুধু alias দিয়েই কাজ করে, আর alias শুধু publish করা version-এর মধ্যেই traffic ভাগ করতে পারে।

## Question 21

Model invocation logging পুরো prompt ও উত্তর জমা রাখতে পারে, আর default হিসেবে এটি বন্ধ থাকে। চালু করলে গন্তব্যে সংবেদনশীল লেখা জমা হয়, তাই encryption, অল্প কয়েকজন পাঠক আর অল্প সময়ের retention দরকার। CloudTrail-এ prompt-এর লেখা কখনও থাকে না। Guardrail content যাচাই বা mask করে, আর endpoint শুধু একটি network path।

## Question 22

Rollback trigger থাকলে CloudFormation update-এর সময় alarm-টি দেখে, আর alarm বাজলে stack আগের অবস্থায় ফিরিয়ে নেয়। Stack policy-র সঙ্গে alarm-এর কোনো সম্পর্ক নেই। Drift detection হাতে করা পরিবর্তন জানায়, কিছু ফিরিয়ে আনে না, আর termination protection শুধু মুছে ফেলা ঠেকায়।

## Question 23

যে alarm সবসময় বেজে থাকে তা প্রতিটি release আটকে দেয়, তাই এমন কিছু দেখা উচিত যা আসল ক্ষতি বোঝায়, যেমন error, latency বা ব্যর্থ order। Automatic rollback না থাকলে খারাপ release বেশি সময় থেকে যেত। Linear deployment-ও একই alarm-এ সাড়া দেয়, আর approval যোগ করলে CodeDeploy alarm নিয়ে যা করে তা বদলায় না।

## Question 24

অন্য account থেকে আসা call দুই দিকেই allow হতে হয়: caller-এর নিজের policy-তে, আর function-এর resource-based policy-তে। Function শুরু হওয়ার পর কী করতে পারবে তা বলে execution role, তাই সেখানে `lambda:InvokeFunction` দিলে caller-এর লাভ নেই। তার trust policy Lambda service-এর জন্য, যে ওই role assume করে। Function `reports-app` role নেয় না, তাই `sts:AssumeRole` লাগে না।

## Question 25

`artifacts` section-এ যা লেখা আছে bundle-এ শুধু তা-ই থাকে, আর এখানে সেটি `app` folder। CodeDeploy-এর জন্য bundle-এর root-এ `appspec.yml` আর তাতে উল্লেখ করা script-গুলো লাগে। `buildspec.yml` হলো CodeBuild-এর জন্য, যার `post_build` phase server-এ চলে না। হাতে copy করা file bundle-এর অংশ নয়।

## Question 26

Approval action একটি SNS topic-এ message পাঠাতে পারে, আর manager তাতে email দিয়ে subscribe করেন। উত্তর দেওয়ার সবচেয়ে সীমিত permission হলো action-এর ARN-সহ `codepipeline:PutApprovalResult`। সব pipeline-এ দিলে অন্য approval-ও দেওয়া যেত। `codepipeline:StartPipelineExecution` pipeline চালু করে, কিছু approve করে না, আর artifact হলো S3-র file, queue নয়।

## Question 27

Metric filter শুধু তৈরি হওয়ার পরে আসা event গোনে, কিন্তু Logs Insights আগে থেকে থাকা log-ও খুঁজতে পারে। Filter-এ অতীতের কোনো শুরুর সময় দেওয়া যায় না। Retention ঠিক করে log কতদিন থাকবে, আর CloudTrail API call লিখে রাখে, application-এর log-এর লেখা নয়।

## Question 28

SCP আর permissions boundary শুধু সর্বোচ্চ সীমা ঠিক করে। Role-এর তবু identity-based বা resource-based policy-তে একটি allow লাগবে, আর তা না থাকলে ফল হলো implicit deny। দুটি সীমা মিলে অনুমতি হয়ে যায় না, স্তর যা-ই হোক, আর boundary-তে যেকোনো service-এর নাম থাকতে পারে।

## Question 29

CodeDeploy function-এর return value পড়ে না। Hook-কে `PutLifecycleEventHookExecutionStatus` দিয়ে ফল জানাতে হয়, না জানালে এক ঘণ্টা পর deployment ব্যর্থ হয়। Function 10 সেকেন্ডেই শেষ হচ্ছে, তাই timeout ঠিক আছে। `AfterAllowTraffic` পরে চলে এবং ঐচ্ছিক, আর `ValidateService` শুধু EC2 deployment-এ আছে।

## Question 30

Rollback code ফেরায়, data নয়; তাই database-এর প্রতিটি পরিবর্তন পুরোনো ও নতুন দুই version-এর সঙ্গেই মানানসই হতে হবে। চালু বা আগের কোনো version-এর আর column-টি না লাগলে তখন সরানো যায়। Hook-এর করা database পরিবর্তনও ফিরে আসে না, linear ধাপ শুধু traffic-এর জন্য, আর আগে column সরালে চালু version-ই ভেঙে যায়।
