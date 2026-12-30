# Day 16: AWS SAM, CloudFormation and CDK

Bangla explanations for `day-16.md`. The questions stay in English, like the real exam.

## Question 1

প্রতিটি template-এ একমাত্র `Resources` section-টিই বাধ্যতামূলক, কারণ কী তৈরি হবে তা এখানেই লেখা থাকে। `Mappings`-এ মান খোঁজার টেবিল থাকে, `Transform` AWS SAM-এর মতো macro চালায়, আর `Conditions` ঠিক করে কিছু তৈরি হবে কি না। এই তিনটিই ঐচ্ছিক।

## Question 2

`cdk synth` CloudFormation template লিখে দেয়, আর `cdk diff` code-এর সঙ্গে deploy করা stack-এর তুলনা করে। কোনোটিই application-এর stack বদলায় না। `cdk deploy` পরিবর্তনগুলো কার্যকর করে, `cdk bootstrap` CDK-র দরকারি resource তৈরি করে, আর `cdk destroy` stack মুছে ফেলে।

## Question 3

`!FindInMap`-কে mapping-এর নাম, প্রথম key আর দ্বিতীয় key দিতে হয়; এখানে প্রথম key আসে parameter থেকে। `!GetAtt` resource-এর attribute পড়ে, mapping-এর নয়। `!If`-এর জন্য একটি condition-এর নাম লাগে, আর `!ImportValue` অন্য stack-এর export করা output পড়ে।

## Question 4

SDK প্রথম যে credential পায় সেখানেই থেমে যায়, আর environment variable বা credentials file-এর key instance-এর role-এর আগে আসে। User-কে আরও permission দিলে server-এ দীর্ঘমেয়াদি key থেকেই যেত। Restart করলে এই ক্রম বদলায় না, আর `GetCallerIdentity`-র জন্য কোনো permission লাগে না।

## Question 5

Resource-এর `Condition` attribute-এ একটি condition-এর নাম থাকে, আর সেটি সত্য হলেই CloudFormation resource-টি তৈরি করে। `DependsOn` শুধু resource-এর নাম নেয় এবং ক্রম ঠিক করে। `!Ref` দিয়ে condition পড়া যায় না, আর deletion policy ঠিক করে সরানোর সময় কী হবে, alarm তৈরি হবে কি না তা নয়।

## Question 6

`Snapshot` দিলে CloudFormation শেষ একটি snapshot নেয়, তারপর database মুছে ফেলে। `Retain` database-টি চালু রেখে দেয়, তাই খরচ চলতেই থাকবে। `UpdateReplacePolicy` update-এর সময় replacement-এর জন্য, stack মুছে ফেলার জন্য নয়।

## Question 7

`${Stage}`-এর জায়গায় মান বসায় কেবল `!Sub`। এটি না থাকলে CloudFormation `$`, `{` আর `}` অক্ষরগুলোই Amazon S3-তে পাঠায়, আর নামের মধ্যে এগুলো চলে না। Parameter পড়তে mapping লাগে না, `DependsOn` শুধু resource নেয়, আর `Properties`-এ parameter ব্যবহার করা যায়।

## Question 8

Lambda function-এর execution role দিয়ে log লেখে, আর log group তৈরি ও তাতে লেখার permission `AWSLambdaBasicExecutionRole`-এ আছে। এগুলো না থাকলেও function চলে, কিন্তু log হারিয়ে যায়। এখানে CloudWatch Logs function invoke করে না, তাই function-এ তার কোনো permission লাগে না। Run-গুলো স্বাভাবিকভাবে শেষ হচ্ছে, তাই timeout কারণ নয়। `LOG_LEVEL` কাজ করে শুধু code সেটি পড়লে, আর `DEBUG`-ও permission-এর বিকল্প নয়।

## Question 9

এই transform CloudFormation-কে বলে SAM-এর resource type-গুলোকে সাধারণ type-এ রূপান্তর করতে। `Globals` function-গুলোর মধ্যে setting ভাগ করে, কিন্তু এটি নিজেই SAM-এর অংশ, তাই এরও transform লাগে। `DependsOn` template-এর resource-এর নাম নেয়, আর `Metadata` শুধু তথ্য রাখে।

## Question 10

Template-টি IAM role তৈরি করে, তাই CloudFormation স্পষ্ট সম্মতি চায়, আর এই option-ই সেই সম্মতি। এটি permission না থাকার সমস্যা নয়, তাই আরও বড় policy বা function-এ `iam:PassRole` দিলে কিছু বদলাবে না। `--confirm-changeset` change set নিয়ে জিজ্ঞেস করে, কিন্তু IAM resource-এর সম্মতি দেয় না।

## Question 11

Function invoke করার জন্য API Gateway-এর permission লাগে, আর সেটি থাকে function-এর resource-based policy-তে। আগে SAM এটি নিজে থেকেই তৈরি করত। Function নিজে কী করতে পারবে, execution role শুধু তা-ই ঠিক করে। Response-এর format ভুল হলে 502 আসে আর timeout হলে 504; দুটোতেই invocation-এর চিহ্ন থাকত।

## Question 12

CloudFormation `!Ref`-এর মতো reference দেখে ক্রম বোঝে, কিন্তু এখানে instance আর attachment-এর মধ্যে এমন কিছু নেই, তাই `DependsOn` দিয়ে বলে দিতে হবে। `UpdateReplacePolicy` replace হওয়া resource-কে রক্ষা করে। Output থাকলেও instance অপেক্ষা করে না, আর file-এর ভেতরে অবস্থান ক্রমে কোনো প্রভাব ফেলে না।

## Question 13

Stack বা resource মুছলে `DeletionPolicy` কাজ করে, আর update-এ resource replace হলে `UpdateReplacePolicy`; তাই দুটোই লাগবে। CloudFormation-এ যেসব resource snapshot সমর্থন করে, `Snapshot` শুধু সেগুলোতে চলে, আর DynamoDB table তার মধ্যে নেই। `DependsOn` ক্রম ঠিক করে, আর `Condition` ঠিক করে resource তৈরি হবে কি না।

## Question 14

Transform একটি ছোট resource থেকে function, তার execution role, API আর function invoke করার permission তৈরি করে। Dead-letter queue, KMS key বা VPC endpoint SAM নিজে থেকে যোগ করে না; template-এ চাইতে বা লিখে দিতে হয়।

## Question 15

GSI asynchronous-ভাবে update হয়, তাই এতে শুধু eventually consistent read করা যায়। Table বা LSI-তে query করলে এই parameter বৈধ। Key condition-এ শুধু partition key থাকলেই চলে, আর capacity mode consistency-তে কোনো প্রভাব ফেলে না।

## Question 16

L3 construct, যাকে pattern-ও বলে, একটি কাজের জন্য দরকারি সব resource একসঙ্গে তৈরি করে, যেমন load balancer-সহ এই service। L2 construct দিয়ে করলে team-কে প্রতিটি অংশ আলাদা করে তৈরি ও যুক্ত করতে হতো। L1 construct-এ প্রতিটি খুঁটিনাটি হাতে লিখতে হয়, আর template যোগ করতে চাইলে আগে সেটি লিখতে হবে।

## Question 17

Update ব্যর্থ হলে CloudFormation পুরো stack-কে শেষ চালু অবস্থায় ফিরিয়ে নেয়, যেসব resource ঠিকঠাক update হয়েছিল সেগুলোও। কিছুই মুছে যায়নি, আর stack নতুন update নিতে পারে। Continue update rollback শুধু `UPDATE_ROLLBACK_FAILED` অবস্থার stack-এর জন্য।

## Question 18

`--env-vars` local run-এর জন্য environment variable-এর মান বদলে দেয়। `--debug-port` দিয়ে debugger যুক্ত হয়। তৈরি করা event হলো function-এর input, এতে environment variable বসে না। `sam local start-lambda` একটি local endpoint দেয়, আর একই template ব্যবহার করে।

## Question 19

`grant_read_data` helper-টি function-এর role-এ এমন policy যোগ করে, যাতে শুধু এই table পড়ার action থাকে। অন্য দুটি grant লেখার অনুমতিও দেয়। Environment variable code-কে একটি মান দেয়, কখনও permission দেয় না।

## Question 20

Raw message delivery চালু করলে SNS-এর মোড়ক ছাড়া মূল message-টিই যায়। Filter policy ঠিক করে কোন message পৌঁছাবে, তার format নয়। Attribute হিসেবে পাঠালেও consumer যা পায় তা বদলে যেত, আর long polling শুধু খালি response কমায়।

## Question 21

অন্য কোনো stack একটি output import করে রাখলে CloudFormation সেটি বদলাতে বা মুছতে দেয় না, তাই আগে import সরাতে হবে। Drift detection হাতে করা পরিবর্তন জানায়। Deletion policy resource-এর জন্য, output-এর জন্য নয়, আর termination protection শুধু stack মুছে ফেলা ঠেকায়।

## Question 22

Trust policy বলে কে role-টি assume করতে পারবে, আর এখানে শুধু Lambda-ই পারে। Instance-এর জন্য সেটি হবে EC2 service, সঙ্গে একটি instance profile। `iam:PassRole` লাগে তার, যিনি role-টি যুক্ত করেন। Instance-এর ARN বৈধ principal নয়, আর application-এর action থাকে permissions policy-তে।

## Question 23

`sam deploy` CloudFormation change set-এর মাধ্যমে পরিবর্তন করে। `sam sync` development stack দ্রুত update করার জন্য, আর `--watch` থাকুক বা না থাকুক, code বদলালে এটি change set এড়িয়ে যায়। `sam validate` শুধু template যাচাই করে, আর `sam local start-api` নিজের computer-এ API চালায়।

## Question 24

`{{resolve:secretsmanager:dva/db:SecretString:password}}`-এর মতো dynamic reference দিলে template আর script-এ শুধু secret-এর নাম থাকে। Mapping-এ encode করা মান যে কেউ template পড়ে decode করতে পারে। Default মান দিলে password template-এই থেকে যায়, আর export করা output সাধারণ text হিসেবেই দেখা যায়।

## Question 25

Template-ই আসল উৎস, তাই কাঙ্ক্ষিত মানটি সেখানেই লিখতে হবে। Drift detection শুধু জানায়, পরিবর্তন মেনে নেওয়ার কোনো ব্যবস্থা এতে নেই। Stack policy function-এর সব update আটকে দিত, আর stack console থেকে মান শেখে না, তাই function-এর পরের কোনো update-এ আবার 10 ফিরে আসতে পারে।

## Question 26

AWS managed key অন্য account থেকে ব্যবহার করা যায় না, তাই secret-এর এমন একটি customer managed key লাগবে, যার key policy role-টিকে অনুমতি দেয়। `aws/secretsmanager`-এর policy বদলানো যায় না। Rotation মান বদলায়, access নয়, আর standard parameter অন্য account-এর সঙ্গে share করা যায় না।

## Question 27

Replacement মানে নতুন একটি resource, আর CloudFormation তাতে কোনো data সরায় না। DynamoDB table-এর key চালু table-এ বদলানো যায় না, তাই আগের item-গুলো নতুন করে লেখা হয় না। CDK CloudFormation দিয়েই deploy করে, এতে copy করার ধাপ নেই, আর bootstrapping শুধু account ও Region প্রস্তুত করে।

## Question 28

VPC-তে থাকা function কখনও public IP address পায় না, তাই internet gateway তার কাজে আসে না। Traffic-কে NAT gateway দিয়ে বেরোতে হবে। বাইরে করা call-এর reply-এর জন্য inbound rule লাগে না, interface endpoint AWS service-এ যায়, বাইরের API-তে নয়, আর function-এ Elastic IP address দেওয়ার কোনো setting নেই।

## Question 29

নতুন key schema মানে table replace হবে, আর policy ঠিক সেটিই deny করে। নতুন tag যোগ করলে replacement হয় না, তাই প্রথম statement সেটির অনুমতি দেয়। Stack policy শুধু stack update-এর সময় কাজ করে: মুছে ফেলা ঠেকায় termination protection, আর সরাসরি call নিয়ন্ত্রণ করে IAM।

## Question 30

এই অবস্থায় আগে কারণটি ঠিক করতে হয়, তারপর CloudFormation-কে rollback চালিয়ে যেতে দিতে হয়। Stack মুছলে বাকি সব resource-ও চলে যেত। Drift detection কিছুই ফিরিয়ে আনে না, আর `UPDATE_ROLLBACK_FAILED` অবস্থায় stack সাধারণ update বা change set নেয় না।
