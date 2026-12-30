# Day 1: Baseline and exam setup

Bangla explanations for `day-01.md`. The questions stay in English, like the real exam.

## Question 1

উত্তর না দেওয়া প্রশ্ন ভুল হিসেবে ধরা হয়, আর অনুমান করে উত্তর দিলে কোনো নম্বর কাটা যায় না। তাই অনুমানে শুধু লাভই হতে পারে। ভুল উত্তরে নম্বর কমে না, তাই কিছু বা সব প্রশ্ন ফাঁকা রেখে কোনো সুবিধা নেই। Flag করা মানে শুধু পরে ফিরে আসার জন্য চিহ্ন দেওয়া; এতে প্রশ্নটি scoring থেকে বাদ যায় না।

## Question 2

Development with AWS Services-এর ওজন 30% আর Security-র 26%, দুটি মিলে 56%। Development-এর সঙ্গে Testing and Deployment মিলে হয় 52%। Security-র সঙ্গে Troubleshooting and Optimization মিলে 48%, আর 22%-এর দুটি domain মিলে মাত্র 44%।

## Question 3

`PutItem` হলো সেই request, যা DynamoDB service গ্রহণ করে, তাই এটি একটি API operation। সামনে service-এর নাম থাকা রূপটি, অর্থাৎ `dynamodb:PutItem`, হলো permission, যা policy-তে allow করতে হয়। `client.put_item(...)` হলো boto3-র code, যা request তৈরি করে পাঠায়। Service feature হলো এমন কিছু যা service করতে পারে, যেমন conditional write।

## Question 4

AWS CLI আর Python-এর SDK আলাদা tool, তাই CLI কাজ করলেই `python3` boto3 পেয়ে যায় না। এ কারণে CLI আবার install করলে কিছু বদলাবে না। Error-টি এসেছে Python থেকে, কোনো AWS request পাঠানোর আগেই, তাই এখানে credentials বা IAM policy-র কোনো ভূমিকা নেই।

## Question 5

Budget alert শুধু একটি notification, তাই resource খুঁজে বের করে বন্ধ করার কাজটা developer-কেই করতে হয়। Alert নিজে থেকে instance বন্ধ করে না, account-ও স্থগিত করে না। Budget খরচের সর্বোচ্চ সীমাও নয়, তাই ওই পরিমাণের বেশি ব্যবহারের জন্য স্বাভাবিক নিয়মেই টাকা দিতে হয়।

## Question 6

MFA থাকলে শুধু চুরি করা password দিয়ে sign in করা যায় না। আর root user-এর access key না থাকলে ফাঁস হওয়ার মতো দীর্ঘমেয়াদি key-ও থাকে না। Root key নিয়মিত বদলালেও যতদিন key থাকে, ততদিন তা দিয়ে সবকিছু করা যায়। Root user-এর সঙ্গে IAM policy যুক্ত করা যায় না। CLI থেকে root হিসেবে কাজ করতে পূর্ণ ক্ষমতার credentials লাগে, আর ঠিক সেটাই এড়ানো দরকার।

## Question 7

এই exam-এ compensatory scoring ব্যবহার হয়, তাই শক্তিশালী domain দুর্বল domain-এর ঘাটতি পুষিয়ে দিতে পারে। আর 735 হলো pass mark 720-এর বেশি। প্রতিটি domain-এ আলাদা কোনো ন্যূনতম নম্বর নেই। Pass mark 750 নয়, আর একটি domain আলাদা করে আবার দেওয়া যায় না।

## Question 8

এই domain-এ আছে artefact তৈরি, test স্বয়ংক্রিয় করা এবং CI/CD service দিয়ে deploy করা, তাই আগে থেকে থাকা pipeline ব্যবহার করা scope-এর মধ্যে পড়ে। Exam guide অনুযায়ী pipeline design বা তৈরি করা, network infrastructure design করা এবং operating system পরিচালনা করা scope-এর বাইরে।

## Question 9

Security domain-এ AI service-এর ঝুঁকি আছে, তবে তা এমন developer-এর দিক থেকে, যিনি code থেকে এসব service call করেন। AI safety framework design করা, governance বাস্তবায়ন করা এবং foundation model বাছাই করা, সবই এই exam-এর scope-এর বাইরে।

## Question 10

Version দেখা যাচ্ছে মানে CLI কাজ করছে, আর দ্বিতীয় বার্তার মানে request sign করার মতো কোনো credentials CLI পায়নি। Permission-এর সমস্যা হলে AWS থেকে access denied error আসত, কিন্তু তার জন্য আগে sign করা request লাগে। আবার install করলে credentials যোগ হয় না। কোনো request পাঠানোই হয়নি, তাই এই output থেকে account-এর অবস্থা সম্পর্কে কিছু জানা যায় না।

## Question 11

ARN-এর শেষে `:root` থাকার মানে CLI root user হিসেবে request sign করছে, যার ক্ষমতার কোনো সীমা নেই। Lab-এর কাজ root ছাড়া অন্য identity দিয়ে করা উচিত, আর root-এর access key থাকাই উচিত নয়। Assume করা role-এর ARN দেখতে অন্যরকম, তাই এটি administrator role নয়। IAM policy দিয়ে root-কে সীমিত করা যায় না, আর root user-এর ID ও account ID এক হওয়া স্বাভাবিক।

## Question 12

বাকি আছে 130 - 60 = 70 মিনিট আর 65 - 25 = 40টি প্রশ্ন। 70 / 40 = 1.75 মিনিট, অর্থাৎ 1 মিনিট 45 সেকেন্ড। পুরো exam-এর গড় হলো 2 মিনিট, কিন্তু এই পরীক্ষার্থী তার চেয়ে পিছিয়ে পড়েছেন। বাকি 70 মিনিটকে সব 65টি প্রশ্ন দিয়ে ভাগ করলে প্রায় 1 মিনিট 5 সেকেন্ড আসে। প্রতি প্রশ্নে 1 মিনিট 30 সেকেন্ড নিলে 70 মিনিটের মধ্যে মাত্র 60 মিনিট ব্যবহার হতো।

## Question 13

`docker --version` শুধু client পরীক্ষা করে, কিন্তু `docker ps`-কে পেছনে চলা service-এর সঙ্গে কথা বলতে হয়, আর সেটি চালু নেই। AWS SAM CLI Docker ব্যবহার করতে পারে, কিন্তু Docker তার অংশ নয়। Local Docker command চালাতে AWS credentials লাগে না। Client নিজের version দেখিয়েছে, তাই সেটি আবার install করার দরকার নেই।

## Question 14

`Invoke` operation-এর জন্য `lambda:InvokeFunction` permission লাগে, তাই এই policy-তে লেখা নামটি কোনো কিছুর সঙ্গেই মেলে না। Resource আগে থেকেই ঠিক আছে, কারণ যে function-কে call করা হচ্ছে সেখানে তারই নাম আছে। Action-এর নামে বড় হাতের বা ছোট হাতের অক্ষরে পার্থক্য হয় না, তাই ছোট হাতের অক্ষরে লিখলেও লাভ নেই। Effect-এর বৈধ মান শুধু `Allow` ও `Deny`।

## Question 15

boto3-তে method-এর নাম snake case-এ লেখা হয়, তাই সঠিক SDK call হলো `put_item`। Python error-টি local-ভাবেই দিয়েছে, কোনো API request তৈরি হওয়ার আগে। Permission না থাকলে service থেকে `AccessDeniedException` আসত। এখানে "attribute" শব্দটি Python object-এর কথা বলছে, table-এর নয়, আর DynamoDB item-টি দেখেইনি।

## Question 16

প্রতিটি ভাষার নিজস্ব SDK আছে, তাই request তৈরি করে পাঠানোর code আলাদা হয়। দুটি SDK-ই একই `PutItem` operation পাঠায়, তাই role-এর এখনও শুধু `dynamodb:PutItem` লাগে। Conditional write হলো DynamoDB-র নিজের feature, আর সব caller-এর জন্য এটি একইভাবে কাজ করে।

## Question 17

Repository যারা দেখেছেন, তাঁদের যে কারও কাছে key-গুলো থাকতে পারে। তাই নিশ্চিত সমাধান একটাই: key-গুলো অকেজো করে দেওয়া। যে file আগে থেকেই Git track করছে, `.gitignore`-এ নাম লিখলে তার ওপর কোনো প্রভাব পড়ে না। File মুছলে বা নাম বদলালেও পুরোনো version Git history-তে থেকে যায়। Repository private করলেও আগে নেওয়া copy-র ক্ষেত্রে কোনো লাভ হয় না।

## Question 18

DynamoDB পুরোপুরি managed database এবং key দিয়ে খোঁজার কাজে দ্রুত, তাই patch বা scale করার মতো কোনো server থাকে না। অন্য প্রতিটি পদ্ধতিতেও profile দ্রুত পাওয়া যেতে পারে, কিন্তু team-কে EC2 instance দেখাশোনা করতে হতো, সঙ্গে database software বা index-ও। "Least operational overhead" বলতে বোঝায় সবচেয়ে বেশি managed সেই option, যা সব শর্ত পূরণ করে।

## Question 19

CLI ও boto3 একই service API-র দুটি client, তাই দুটিই `PutItem` পাঠায় এবং দুটিরই `dynamodb:PutItem` লাগে। যে tool-ই পাঠাক, IAM প্রতিটি request যাচাই করে। Condition যাচাই করে DynamoDB, আর দুটি tool থেকেই তা ব্যবহার করা যায়। CLI-ও SDK-র মতোই request sign করে।

## Question 20

কাজের কারণ হলো সেটি, যেখানে ঠিক কোথায় ভুল বোঝা হয়েছে তা লেখা থাকে। Object ARN আর bucket ARN গুলিয়ে ফেলা এমন ভুল, যা শুধরে নিয়ে lab-এ যাচাই করা যায়। প্রশ্নের ভাষাকে দোষ দিলে AWS সম্পর্কে কিছু শেখা হয় না। পুরো দুটি service আবার পড়ার পরিকল্পনা থেকে বোঝা যায় না ভুলটা কোথায় ছিল। উত্তর কত নম্বরে ছিল তা মনে রেখেও লাভ নেই, কারণ পরের বার option-গুলো অন্য ক্রমে আসে।

## Question 21

`HeadObject` object-এর metadata ফেরত দেয়, আর এর জন্য object-এর ওপর `s3:GetObject` permission লাগে। `s3:HeadObject` নামে কোনো IAM action নেই। `s3:*` allow করলে কাজ হতো, কিন্তু তাতে object মুছে ফেলা ও configuration বদলানোর অনুমতিও চলে যায়। `s3:ListBucket` bucket-এর ওপর কাজ করে, তাই object ARN-এর সঙ্গে দিলে কিছুর সঙ্গেই মেলে না।

## Question 22

"Without changing application code" বলতে configuration বদলানো বোঝায়, আর application আগে থেকেই environment থেকে `LOG_LEVEL` পড়ে। Code-এ নির্দিষ্ট মান বসানো বা নতুন `if` statement যোগ করা, দুটিতেই code বদলাতে হয়। সব environment-এ variable বদলালে code লাগে না, কিন্তু production-এও বাড়তি log আসে, যা "test environment only" শর্ত ভাঙে।

## Question 23

Command-টি দেখায় বর্তমান credentials কোন account-এর, আর এখানে সেটি production। Deploy করলে সেখানেই হবে, তাই আগে credentials বদলে ফলাফল নিশ্চিত করতে হবে। Credentials বৈধ হওয়াই যথেষ্ট নয়, যদি তা ভুল account-এর হয়। বেশিরভাগ resource এক account থেকে অন্য account-এ সহজে সরানো যায় না। আর output শুধু একটি তথ্য, সেটি edit করলে কিছু বদলায় না।

## Question 24

"Near real time" বলতে stream বা event বোঝায়, যেখানে প্রতিটি পরিবর্তন হওয়ার কিছুক্ষণের মধ্যেই পাঠিয়ে দেওয়া হয়। রাতের export বা ঘণ্টায় একবার rebuild হলো নির্দিষ্ট সময়ের batch, তাই নতুন order এক ঘণ্টা বা এক দিন পর্যন্ত index-এ না-ও থাকতে পারে। হাতে refresh করা আরও ধীর, আর তা একজন মানুষের ওপর নির্ভর করে।

## Question 25

"Most secure" বলতে least privilege ও সাময়িক credentials বোঝায়, আর শুধু একটি bucket পড়ার role-এ দুটিই পাওয়া যায়। সব bucket-এ `s3:*` দেওয়া role সাময়িক credentials ব্যবহার করে ঠিকই, কিন্তু প্রয়োজনের চেয়ে অনেক বেশি permission দেয়। Access key হলো দীর্ঘমেয়াদি credentials, তাই file বা environment variable থেকে তা ফাঁস হতে পারে এবং কেউ বন্ধ না করা পর্যন্ত বৈধ থাকে।

## Question 26

Service request চালানোর আগে IAM permission যাচাই করে, তাই call-টি `AccessDeniedException` দিয়ে থেমে যায় এবং condition যাচাই করাই হয় না। Role-এর লেখার permission থাকলে তবেই `ConditionalCheckFailedException` আসত। Condition `PutItem`-এর সঙ্গেও কাজ করে। যাচাইগুলো একটির পর একটি হয়, তাই একটি request একটি error-ই ফেরত দেয়, দুটি নয়।

## Question 27

Conditional write হলো এমন feature, যা একই `PutItem` operation-এ একটি বাড়তি parameter দিয়ে ব্যবহার করা হয়। তাই developer শুধু SDK call-এর argument বদলান। Permission আগের মতোই `dynamodb:PutItem`, আর conditional put-এর জন্য আলাদা কোনো permission বা operation নেই। সব table-ই এই feature সমর্থন করে, তাই কিছু চালু করতে হয় না।

## Question 28

DVA-C03-এ যোগ হয়েছে AI-assisted development, managed AI service এবং AI security, যা পুরোনো course-এ নেই। Network infrastructure আর IAM user ও group পরিচালনা exam-এর scope-এর বাইরে। Exam আশা করে আপনি code থেকে তৈরি model call করতে পারবেন, model train বা বাছাই করা নয়।

## Question 29

দুটি permission-এর কোনোটিরই নাম operation-এর নামের সঙ্গে মেলে না: object-এর তালিকা দেখতে লাগে `s3:ListBucket`, আর function invoke করতে লাগে `lambda:InvokeFunction`। IAM-এ `s3:ListObjectsV2` বা `lambda:Invoke` নামে কোনো action নেই। `s3:GetObject` object পড়ে, তালিকা দেয় না। `lambda:GetFunction` function সম্পর্কে তথ্য দেয়, function চালায় না।

## Question 30

Schedule দিয়ে চালানো function-এর খরচ হয় শুধু যে দুই মিনিট চলে তার জন্য, আর কাউকে সেটি চালু করতে হয় না। সব সময় চালু থাকা instance-এর জন্য দুই মিনিটের কাজে পুরো মাসের টাকা দিতে হয়, আর দ্বিতীয় instance সেই খরচ দ্বিগুণ করে। হাতে script চালানো হয়তো সবচেয়ে সস্তা, কিন্তু কারও সাহায্য ছাড়া শেষ হওয়ার শর্ত তাতে পূরণ হয় না। সবচেয়ে সাশ্রয়ী option-কেও সব শর্ত পূরণ করতে হয়।
