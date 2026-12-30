# Day 15: Testing AWS applications

Bangla explanations for `day-15.md`. The questions stay in English, like the real exam.

## Question 1

Contract test যাচাই করে producer আর consumer format নিয়ে একমত কি না, তাই field-এর নাম বদলালে build-ই ব্যর্থ হয়। Load test বেশি traffic-এ আচরণ দেখে। হিসাবের unit test নিজের input ব্যবহার করে, যেখানে পুরোনো field-ই আছে। Coverage দেখায় কোন লাইনগুলো চলেছে, অন্য service সম্পর্কে কিছুই জানে না।

## Question 2

Private test event শুধু যিনি তৈরি করেছেন তিনিই দেখেন, আর shareable event account-এর যাদের access আছে তারাও পান। Version code আর configuration স্থির করে রাখে, কারও test event নয়। Layer-এর file বা environment variable-এর text console-এর test event-এর তালিকায় দেখা যায় না।

## Question 3

Sync command project-এর ওপর নজর রাখে এবং code-এর প্রতিটি পরিবর্তন কয়েক সেকেন্ডে development stack-এ পাঠায়। Local invocation দ্রুত, কিন্তু cloud-এ চলে না। Guided deployment প্রশ্ন করে, তারপরও পুরো stack update করে। Event তৈরি করলে শুধু নমুনা input পাওয়া যায়।

## Question 4

Remote invocation AWS-এ deploy করা function চালায়, তাই laptop-এ Docker লাগে না। তিনটি local command-ই laptop-এর container-এ function চালু করে। তাছাড়া সেগুলো laptop-এর code পরীক্ষা করত, deploy করা function নয়।

## Question 5

Local function computer-এর credentials দিয়ে AWS call করে, execution role দিয়ে নয়। Deploy করা function এখনও কাজ করছে, তাই তার role ঠিক আছে। DynamoDB permission যাচাই করে, caller deploy করা function কি না তা নয়। Network-এর পথ না থাকলে call timeout হতো, permission যাচাই পর্যন্ত পৌঁছাতই না।

## Question 6

Coverage দেখায় কোন লাইনগুলো চলেছে, আর এই test-এ কোনো assertion নেই, তাই যেকোনো ফলাফলেই তা pass করে। Coverage tool সঠিক আর ভুল code আলাদা করতে পারে না। AWS service ছাড়া একটি হিসাব computer আর cloud দুই জায়গাতেই একই ফল দেয়। সাধারণ একটি সংখ্যার জন্য mock লাগে না।

## Question 7

Stubber client থেকেই আগে তৈরি করা response আর error ফেরত দেয়, তাই test দ্রুত হয় এবং বারবার একই ফল দেয়। Local API দিয়ে AWS service-কে throttle করানো যায় না। Load test AWS call করে, ধীর, আর ঠিক সময়ে error আসবেই এমন নিশ্চয়তা দেয় না। Mock integration একটি API-র backend-এর জায়গা নেয়, function-এর SDK client-এ কোনো প্রভাব ফেলে না।

## Question 8

এই command Lambda API-র মতো আচরণ করা একটি local endpoint দেয়, তাই SDK ওই machine-এই function invoke করতে পারে। Remote invocation আর sync দুটিই AWS-এর stack নিয়ে কাজ করে। Event তৈরির command test-এর input বানায়, কোনো endpoint চালু করে না।

## Question 9

Library-টি memory-তে service-এর অনুকরণ করে, আর IAM যাচাই চালু না করলে সব call যেতে দেয়। শুধু deploy করা role দিয়ে করা test-ই নির্ভরযোগ্যভাবে permission-এর অভাব দেখায়। Item মোছা সমর্থিত, pass করা test-ই তার প্রমাণ। Library-টি function-এর role সম্পর্কে কিছুই জানে না, আর DynamoDB Local ছাড়াই কাজ করে।

## Question 10

সময় argument হিসেবে দিলে test একটি নির্দিষ্ট মান ব্যবহার করতে পারে এবং সব সময় একই ফল দেয়। বারবার চালালে কারণটি লুকিয়ে যায়, আর মানুষ ব্যর্থতা উপেক্ষা করতে শেখে। সময়সূচি কেবল ততদিনই সমস্যা এড়ায়, যতদিন না কেউ রাতে build করে। Assertion না থাকলে test আর তারিখ যাচাই করে না।

## Question 11

Proxy integration client-এর JSON-কে string হিসেবে body-তে রাখে, তাই code-কে তা parse করতে হবে। Generate করা event-এর গঠন আসলটির মতো, তাই deployment-এর আগেই ভুলটি ধরা পড়ত। Timeout বাড়ালে না থাকা key চলে আসে না; ভুল event ভাগ করলে সমস্যা আরও ছড়ায়। CORS browser-এর বিষয়, function কীভাবে input পড়ে তার সঙ্গে সম্পর্ক নেই।

## Question 12

File-টি variable-গুলোকে যে function-এর, তার logical ID-র নিচে সাজায়। Function-এর নাম ছাড়া সাধারণ object CLI-র প্রত্যাশিত JSON format নয়। Parameters-এর key মানটি সব function-এ প্রয়োগ করে, তাই অন্য function-ও তা পেত। Environment-এর ভেতরে ভেতরে সাজানো রূপটি template-এর জন্য, এই file-এর জন্য নয়।

## Question 13

সাধারণ argument নেওয়া একটি plain function AWS ছাড়াই কয়েক মিলিসেকেন্ডে test করা যায়, আর handler ছোট থাকে। Handler-এর বাইরে item পড়তেও table লাগে, আর সেখানে event জানা থাকে না। Memory আর timeout গঠন বদলায় না। দুটি function করলে test করার মতো একটি queue বাড়ে, আর নিয়মটি তখনও AWS call-এর পাশেই থাকত।

## Question 14

Test ব্যর্থ হলেও fixture-এর শেষ অংশ চলে, তাই item সব সময় মুছে যায়। Assertion-এর আগে মুছলে test যে item যাচাই করতে চায় সেটিই আর পড়তে পারে না। Test-এ কখনও production-এর ডেটা ব্যবহার করা যাবে না। শেষে দ্বিতীয়বার মোছার লাইনও প্রথমটির মতোই বাদ পড়ে, কারণ ব্যর্থ assertion test থামিয়ে দেয়।

## Question 15

এই API একটি মাত্র state চালায় এবং সেটি যে service call করে তার mock করা ফলাফল গ্রহণ করে। AWS Step Functions Local-কে unsupported বলে। পুরো workflow-এর test অন্য সব state-ও চালায় এবং function ছাড়া ব্যর্থ হয়। Test event একটি function invoke করে, অথচ এখানে function-ই নেই, আর পরিবর্তনটি workflow-তে।

## Question 16

হিসাব আর input-এর নিয়ম সাধারণ logic; unit test তা কয়েক মিলিসেকেন্ডে যাচাই করে এবং প্রতিটি ব্যর্থতার স্পষ্ট কারণ দেখায়। অল্প কয়েকটি end-to-end test তখনও সবচেয়ে গুরুত্বপূর্ণ যাত্রাগুলো যাচাই করে। Production test-এর জায়গা নয়; Load test traffic-এর চাপে আচরণ মাপে, সঠিক দাম নয়। ব্যর্থতা উপেক্ষা করলে pipeline-এর কোনো মূল্য থাকে না।

## Question 17

Debug port থাকলে local container-এ function চলার সময় debugger তাতে যুক্ত হতে পারে। Remote invocation AWS-এ চলে, যেখানে editor যুক্ত নেই। Sync command পরিবর্তন একটি stack-এ পাঠায়। Environment variable-এর option শুধু local run-এর মান ঠিক করে।

## Question 18

DynamoDB Local IAM permission আর capacity-র setting উপেক্ষা করে, তাই দুটি সমস্যাই শুধু AWS-এ দেখা দেয়। তবে এটি আসল expression আর query চালায়। তাই syntax error, না থাকা মান বা ভুল key condition local test-এই ধরা পড়ে।

## Question 19

Test শেষ না হলেও DynamoDB মেয়াদ শেষ হওয়া item নিজেই মুছে দেয়, আর চালানোর মতো কোনো code থাকে না। প্রতি রাতের function-ও কাজ করে, কিন্তু তা লিখতে, খরচ দিতে ও দেখাশোনা করতে হয়। মানুষের জন্য নিয়ম করলে machine নষ্ট হওয়া ঠেকানো যায় না। সময়সীমা বাড়ালে থেমে যাওয়া build-এর পরে পরিষ্কার হয় না।

## Question 20

Test stack আসল access policy ব্যবহার করে, আর ফলাফলের জন্য polling করলে দেখা যায় message পুরো পথ পেরিয়েছে কি না; সবকিছু mock করা থাকলে service-গুলোর মধ্যের সংযোগ কখনও ব্যবহারই হয় না। Policy-র mock শুধু developer-দের ধারণারই পুনরাবৃত্তি করে। Coverage code মাপে, আর ভুলটি configuration-এ। Generate করা event সরাসরি function চালু করে, topic আর queue বাদ পড়ে যায়।

## Question 21

Amazon Inspector পরিচিত দুর্বলতার জন্য Lambda function, ECR-এর container image আর EC2 instance scan করে। CloudTrail API call রেকর্ড করে। AWS WAF web request filter করে, package-এর ভেতরে দেখে না। AWS KMS encryption key পরিচালনা করে।

## Question 22

Cognito user তৈরি করার আগেই pre sign-up trigger চলে, আর সেটি request ফিরিয়ে দিতে পারে। Pre token generation trigger আগে থেকে থাকা user-দের claim বদলায়। Authoriser API-র call যাচাই করে, account তৈরি নয়। Identity pool AWS credentials দেয়, sign-up পরিচালনা করে না।

## Question 23

অন্য sort key দিয়ে strongly consistent read শুধু LSI-তেই সম্ভব, আর LSI table-এর সঙ্গেই তৈরি করতে হয়। তাই ডেটা নতুন table-এ নিতে হবে। GSI সব সময় eventually consistent, consistent read চাইলে তা ফিরিয়ে দেয়। Filter পড়ার পরে item বাদ দেয়, তাদের ক্রম বদলায় না।

## Question 24

Asymmetric key-র public অংশ ভাগ করা যায় এবং AWS-এর বাইরে ব্যবহার করা যায়, আর private অংশ application-এর জন্য KMS-এই থাকে। KMS-এর তৈরি symmetric key কখনও encrypt না করা অবস্থায় service-এর বাইরে যায় না। AWS managed key-র policy বদলানো যায় না, আর partner-এর কোনো AWS পরিচয়ও নেই। Plaintext data key একটি secret key, যা partner পেতে পারে না।

## Question 25

একই group-এর message একটির পর একটি process হয়; তাই প্রতি গ্রাহকের জন্য আলাদা group দিলে ক্রম ঠিক থাকে, আবার অনেক গ্রাহকের কাজ একসঙ্গে চলে। Deduplication ID একই হলে SQS আলাদা order-কেও duplicate ভেবে বাদ দিত। Visibility timeout বাড়ালে শুধু ব্যর্থতার পরের চেষ্টা দেরিতে হয়। এলোমেলো group দ্রুত, কিন্তু একই গ্রাহকের order একটি আরেকটির আগে চলে যেতে পারে।

## Question 26

Private DNS থাকলে service-এর সাধারণ নামটি endpoint-এর private address-এ নিয়ে যায়, তাই code বদলাতে হয় না। এর জন্য VPC-তে DNS resolution আর DNS hostnames চালু থাকতে হয়। Route table-এর entry হলো gateway endpoint-এর জন্য, যা শুধু S3 আর DynamoDB-র আছে। Function-এর security group-এর inbound rule কোনো নাম কোথায় নিয়ে যাবে তাতে প্রভাব ফেলে না।

## Question 27

API Gateway integration call করার আগেই body যাচাই করে, তাই বাতিল হওয়া request function-এ পৌঁছায় না এবং সেখানে কোনো log থাকে না। Execution role-এর সমস্যা শুধু function চলার সময় দেখা দেয়। Response-এর format ভুল হলে 502 আসে, আর timeout হলে 504। দুই ক্ষেত্রেই function invoke হয়ে যেত।

## Question 28

Role assume করলে caller-এর হাতে শুধু সেই role-এর permission থাকে, তাই প্রতিটি client-কে নিজের কাজের উপযোগী credentials ব্যবহার করতে হবে। External ID তৃতীয় পক্ষের অপব্যবহার থেকে role-কে রক্ষা করে, কোনো access দেয় না। Session এখনও বৈধ, write সফল হওয়াই তার প্রমাণ। Permissions boundary শুধু সীমিত করে, আর job-এর নিজের role-এর প্রয়োজনীয় access আগে থেকেই আছে।

## Question 29

Reserved concurrency একসঙ্গে কতগুলো copy চলবে তা সীমিত করে, আর asynchronous event অপেক্ষা করে এবং পরে আবার চেষ্টা হয়। Provisioned concurrency environment তৈরি রাখে, কিন্তু function তখনও সেই সংখ্যার বেশি scale করতে পারে। বেশি memory প্রতিটি run ছোট করতে পারে, কিন্তু সংযোগের কোনো সীমা ঠিক করে না। Timeout কমালে অপেক্ষায় থাকা কাজ থেমে যায়, একসঙ্গে চলা run-এর সংখ্যা কমে না।

## Question 30

Application ঠিক কী পাঠায় fake তা রেকর্ড করে, তাই test সঠিক জিনিসটি যাচাই করে, দ্রুত চলে এবং সব সময় একই ফল দেয়। Model-এর উত্তর কিছুই প্রমাণ করে না, কারণ model ঠিকানা পেয়েও তা উল্লেখ না করতে পারে; হুবহু বলতে বলার নির্দেশ নির্ভরযোগ্য নয়। Invocation log-এ input দেখা যেত, কিন্তু test তখনও model call করত, আর log-এ পুরো prompt জমা হয়। Token-এর সীমা উত্তর ছোট করে, input নয়।
