# Day 25: Deployment ও production incident-এর পরিস্থিতি

Bangla explanations for `day-25.md`. The questions stay in English, like the real exam.

## Question 1

কে কোন AWS API কখন call করেছে, CloudTrail তা লিখে রাখে; আর configuration বদলানো একটি management event, যা default-ভাবেই রেকর্ড হয়। Function-এর log-এ থাকে code যা লিখেছে, কে function বদলেছে তা নয়। X-Ray শুধু request-কে service থেকে service-এ অনুসরণ করে। Drift detection দেখাতে পারে যে মান আলাদা, কিন্তু কে বদলেছে তা দেখায় না।

## Question 2

API key না থাকলে বা ভুল হলে 403 আসে, সঙ্গে `Forbidden` message, আর request function পর্যন্ত পৌঁছায় না। Stage-এ method না থাকলে উত্তর হতো `Missing Authentication Token`, এবং সব client-ই ব্যর্থ হতো। Quota শেষ হলে 429 আসে। Function invoke করার permission না থাকলে প্রত্যেক client 500 পেত।

## Question 3

Rollback হলে release সেখানেই শেষ, pipeline নিজে থেকে আবার চেষ্টা করে না। কারণ ঠিক করার পরে কাউকে পরিবর্তনটি আবার release করতে হয়। Alarm deployment থামাতে পারে, কিন্তু `OK` অবস্থায় ফিরলে নতুন deployment শুরু করে না। Update rollback চালিয়ে যাওয়া CloudFormation-এর বিষয়, আর deployment group না থাকলে deploy action শুধু ব্যর্থই হতো।

## Question 4

কোন policy call-টি নিষেধ করছে, message নিজেই তা বলে দেয়। Explicit deny সব সময় জেতে, তাই ওই service control policy বদলালে, বা তার আওতায় পড়ে না এমন call করলেই কেবল কাজ হবে। Role-এ বা queue policy-তে আরও permission দিলেও deny বাতিল হয় না। Permissions boundary-র কথা message-এ কোথাও নেই।

## Question 5

দৈনিক quota ধরলে সব তথ্য মিলে যায়: শুধু একটি key আক্রান্ত, request-এর হার কম, আর নতুন দিন শুরু হলেই call আবার কাজ করে। Account বা function-এর limit হলে সব partner সমস্যায় পড়ত, আর ঠিক মধ্যরাতে তা শেষ হতো না। AWS WAF আটকালে 403 আসে।

## Question 6

এক মিনিটের চেয়ে সূক্ষ্ম data তিন ঘণ্টা পাওয়া যায়। এরপর CloudWatch তা কেবল দীর্ঘতর period-এ দেয়, তাই গতকালের peak-এর খুঁটিনাটি আর নেই। Metric নিজে 15 মাস পর্যন্ত থাকে, dashboard-এ থাকুক বা না থাকুক। Alarm-এর অবস্থা data-তে প্রভাব ফেলে না, আর দুবার publish করলে data শুধু ভুল হতো।

## Question 7

CloudFormation দিয়ে তৈরি connection pending থাকে, যতক্ষণ না একজন মানুষ Git provider-এ গিয়ে একবার অনুমোদন দেন। CodeBuild role ব্যবহার হয় build-এ, যা এখনো শুরুই হয়নি। Connection থাকলে pipeline-এ কোনো token রাখতে হয় না। Versioning দরকার হয় যখন source নিজেই একটি S3 bucket, এখানে তা নয়।

## Question 8

Caller-এর bucket list করার permission না থাকলে object আছে কি না, S3 তা প্রকাশ করে না; 404-এর বদলে 403 দেয়। Bucket-এর নিজের ARN-এ `s3:ListBucket` দিলে তা বদলায়। `s3:HeadObject` নামে কোনো IAM action নেই, আর `s3:GetObject` খাটে object-এর ওপর, bucket-এর ওপর নয়। Role থেকে আসা signed request-এর সঙ্গে Block Public Access-এর সম্পর্ক নেই।

## Question 9

`BatchWriteItem` আংশিক সফল হতে পারে। যেসব item DynamoDB নেয়নি, যেমন throttling-এর কারণে, সেগুলো `UnprocessedItems`-এ ফেরত আসে, আর code তা উপেক্ষা করছে। `BatchWriteItem` `ConditionExpression` সমর্থন করে না। সব পড়ে দেখলে ফাঁক ধরা পড়ে, পূরণ হয় না; আর ছোট batch-ও throttle হতে পারে।

## Question 10

Query string না থাকলে API Gateway null পাঠায়, Python-এ যা `None`; তার ওপর `.get` call করলে exception হয়। Exception সামলানো না হলে 502 আসে। Validation-এ আটকালে 400 আসত, আর request function পর্যন্ত যেত না। Status code সংখ্যা হওয়াই সঠিক, আর যে call কাজ করছে তা প্রমাণ করে response-এর format ঠিক আছে। Cache করা উত্তর 502 হতো না।

## Question 11

অন্য request-এর সঙ্গে conflict সাময়িক, তাই একটু পরে একই transaction সফল হতে পারে। `ConditionalCheckFailed` মানে শর্তটি মিথ্যা ছিল, যেমন আসনটি আগেই নেওয়া; application-কে data আবার পড়ে সিদ্ধান্ত নিতে হবে। `ValidationError` বোঝায় request ভুল, আর তা ভুলই থাকবে। সব কারণে আবার চেষ্টা করলে শুধু capacity নষ্ট হয় আর উত্তর দেরিতে আসে।

## Question 12

Statement-টি TLS ছাড়া প্রতিটি request deny করে। দুই application-এর role একই, তাই পার্থক্যটা endpoint-এ, যা `http://` দিয়ে শুরু। বাড়তি allow দিয়ে explicit deny বাতিল করা যায় না, আর আলাদা role হলেও একই deny-তে আটকাবে। Exception রাখলে upload চলত, কিন্তু data encrypt ছাড়াই যেত।

## Question 13

সিদ্ধান্ত নিয়েছে validation function, তাই কোন check ব্যর্থ হয়েছে তা আছে তার log-এ। নতুন version কোনো customer traffic পায়নি, আর তার উত্তর কীভাবে বিচার করা হলো, তার নিজের log তা বলতে পারে না। Build সফল ছিল, নইলে deployment-ই হতো না। Alias-এর metrics শুধু পুরোনো version-এর traffic দেখায়।

## Question 14

Retention period শেষ হলে SQS message মুছে দেয়; default চার দিন, বাড়িয়ে 14 দিন করা যায়। Visibility timeout শেষ হলে message আবার দেখা যায়, মোছা হয় না। Standard queue-এ জমা message-এর এমন কোনো সীমা নেই, যাতে পুরোনোগুলো বাদ পড়ে। Dead-letter queue থাকে কেবল তখনই, যখন আপনি তা তৈরি করে redrive policy-তে উল্লেখ করেন।

## Question 15

Task definition-এর secret ECS আনে code চলার আগে, আর তাতে execution role ব্যবহার করে। Message-এ এই role, action আর resource তিনটিই আছে। Task role লাগে শুধু application-এর নিজের call-এ। `SecretsManagerReadWrite` সব secret-এ অধিকার দেয়, যা অনেক বেশি; আর দুই কাজে এক role দিলেও অনুপস্থিত permission যোগ হয় না।

## Question 16

একসঙ্গে দরকার 30 × 0.4 = 12টি environment, তাই 10 কম পড়ে, আর 15 দিলে সামান্য বাড়তি থাকে। 500 reserve করলেও চলে, কিন্তু সেই capacity অন্য সব function হারায়। Throttling-এর সঙ্গে timeout-এর সম্পর্ক নেই। Provisioned concurrency reservation-এর বেশি হতে পারে না, তাই সীমা 10-ই থাকে।

## Question 17

ব্যর্থ request-এর অনুপাত আর সময়, দুটিই নতুন version-এর দিকে ইঙ্গিত করে; তাই সঙ্গে সঙ্গে traffic পুরোনো version-এ ফেরাতে হবে। কারণ পরে খোঁজা যাবে, তখন কোনো customer অপেক্ষায় থাকবেন না। আগে বিশ্লেষণ করতে গেলে error চলতেই থাকে। Memory বাড়ানো নিছক অনুমান, আর সব traffic নতুন version-এ দিলে প্রতিটি request ব্যর্থ হবে।

## Question 18

Count mode-এ AWS WAF মিলে যাওয়া request গোনে ও লিখে রাখে, কিন্তু আটকায় না; তাই আসল traffic থেকেই প্রভাব বোঝা যায়, কারও ক্ষতি ছাড়া। Test stage-এ কয়েকটি request হাজার হাজার customer-এর প্রতিনিধিত্ব করে না। রাতে rule চালু করলেও তখনকার customer-রা আটকে যান। Rate-based rule request-এর সংখ্যা সীমিত করে, এই rule group সম্পর্কে কিছু জানায় না।

## Question 19

Load যা-ই হোক, memory একটানা বাড়তে থাকা application-এ memory leak-এর চেনা লক্ষণ। Memory বাড়ালে পরের বার থামাটা শুধু পিছিয়ে যায়, যদিও তাতে কিছু সময় মেলে। Grace period কেবল চালু হওয়ার সময়ের load balancer check-এর জন্য। Request থেকে memory বাড়ছে না, তাই task বাড়িয়েও লাভ নেই।

## Question 20

Timeout মানে request পৌঁছাচ্ছেই না; task-এর security group এখনও শুধু port 80 খোলা রেখেছে। ECS নিজেই target register করে, আর সেগুলো target group-এ দেখাও যাচ্ছে। Fargate task-এর network mode `awsvpc`, যার জন্য target type `ip` লাগে। সঠিক image-ই চলছে, তাই tag এখানে বিষয় নয়।

## Question 21

সাত দিনের মধ্যে উত্তর না এলে approval action ব্যর্থ হয়, আর execution সেখানেই থামে। CodePipeline নিজে থেকে কখনো অনুমোদন দেয় না। কিছু না মুছলে, যেমন lifecycle rule, artifact S3 bucket-এই থাকে। Execution আর অপেক্ষায় নেই, তাই দলকে পরিবর্তনটি আবার release করতে হবে বা stage-টি retry করতে হবে।

## Question 22

Multipart upload-এ `kms:GenerateDataKey` আর `kms:Decrypt` দুটিই লাগে, কারণ অংশগুলো জোড়া দেওয়ার আগে S3-কে সেগুলো decrypt করতে হয়। একবারে পাঠানো upload-এ শুধু data key লাগে, তাই ছোট file-এ সমস্যা নেই। এ কাজে S3 `kms:Encrypt` call করে না, grant-ও তৈরি করে না। Object পড়া upload-এর অংশ নয়।

## Question 23

বাইরের call-এ ছোট timeout দিলে code সমস্যাটি log করে client-কে ঠিকঠাক উত্তর দিতে পারে। Function-এর timeout 29 সেকেন্ডের কম হলে, API Gateway হাল ছাড়ার পরেও function চলতে থাকার সুযোগ থাকে না। Memory বাড়িয়ে অন্য কোম্পানির service দ্রুত করা যায় না। Integration timeout বাড়ালে client-এর অপেক্ষা আরও বাড়ে, আর provisioned concurrency শুধু cold start দূর করে।

## Question 24

এই stack failure option দিলে যা সফলভাবে তৈরি হয়েছে CloudFormation তা রেখে দেয়; developer সেগুলো দেখে সংশোধিত template দিয়ে এগোতে পারেন। `DeletionPolicy: Retain` দিলে resource পড়ে থাকত, কিন্তু stack আর সেগুলোকে চিনত না। Termination protection শুধু ব্যবহারকারীর হাতে stack মোছা ঠেকায়। Change set পরিকল্পনা দেখায়, rollback থামায় না।

## Question 25

Call কে করেছে, message-এই আছে: instance-এর role, task role নয়। Task definition-এ task role লেখা নেই, তাই SDK task-এর credentials না পেয়ে instance-এর role ব্যবহার করেছে। `ecsInstanceRole`-এ permission দিলে কাজ হয়, কিন্তু instance-এর সব container তা পেয়ে যায়। Execution role ECS-এর নিজের জন্য, আর role-টি কেউ assume না করলে trust policy বদলেও লাভ নেই।

## Question 26

Gateway endpoint কাজ করে route table-এর একটি entry দিয়ে। Function-এর subnet যে route table ব্যবহার করে, endpoint তার সঙ্গে যুক্ত না থাকলে DynamoDB-তে যাওয়ার পথ থাকে না। Security group আর private DNS হলো interface endpoint-এর বিষয়। VPC-র ভেতরের function কখনো public IP address পায় না, আর traffic তো internet-এ যাওয়াই নিষেধ।

## Question 27

যে message বারবার ব্যর্থ হয়, সরানো না পর্যন্ত সে তার message group আটকে রাখে। Redrive policy `maxReceiveCount` বার চেষ্টার পরে তাকে সরিয়ে দেয়, আর FIFO queue-এর dead-letter queue-কেও FIFO হতে হয়। Standard queue এখানে গ্রহণ করা হয় না। Visibility timeout কমালে একই ব্যর্থতা আরও ঘন ঘন ঘটে, আর deduplication বারবার পাঠানো message বাদ দেয়, ত্রুটিপূর্ণ message নয়।

## Question 28

Role-টির function আগের অবস্থায় ফেরানোর permission নেই বলেই rollback ব্যর্থ হয়েছে। কারণটি দূর হলে rollback শেষ হতে পারে, আর stack আবার update নেয়। Stack মুছলে customer-রা যে service ব্যবহার করছেন তা বন্ধ হয়ে যেত। `UPDATE_ROLLBACK_FAILED` অবস্থায় stack নতুন update নেয় না। Resource বাদ দেওয়া শেষ উপায়, কারণ তখন stack-এর হিসাব আর বাস্তব মেলে না।

## Question 29

CloudTrail-এর event history management event 90 দিন রাখে, মে মাসের মোছা তার চেয়ে পুরোনো। Trail তৈরি করলে তখন থেকে event S3 bucket-এ জমা হয়, কোম্পানি যত দিন চায়। Role মোছা একটি management event, data event নয়। CloudTrail সফল ও ব্যর্থ দুই ধরনের call-ই রেকর্ড করে, আর IAM-ও সমর্থন করে।

## Question 30

অন্য account থেকে key ব্যবহারে bucket-এর মতোই দুই পক্ষের অনুমতি লাগে: key-র account-এ key policy, আর caller-এর account-এ IAM policy। Bucket public নয়, হওয়ার দরকারও নেই। `aws/s3` key অন্য account থেকে ব্যবহার করা যায় না। Alias শুধু একটি নাম, অন্য জায়গার key-তে প্রবেশাধিকার দেয় না।
