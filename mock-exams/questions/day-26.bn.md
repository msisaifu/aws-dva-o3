# Day 26: AI-সহায়তায় development ও optimization

Bangla explanations for `day-26.md`. The questions stay in English, like the real exam.

## Question 1

CloudWatch Logs Insights একটি বাক্য থেকেই query বানাতে পারে; ফলের ওপর ভরসা করার আগে developer সেটি যাচাই করে নেন। Metric filter শুধু তৈরি হওয়ার পরে আসা event গোনে। CodeGuru Profiler খোঁজে Java বা Python code-এর ব্যয়বহুল লাইন, log-এর request নয়। Steering হলো coding tool-এর জন্য নিয়ম।

## Question 2

Spec আগে বলে কী সত্যি হতে হবে, acceptance criteria-সহ। সেখান থেকে আসে design, যেখানে component, data আর error থাকে; আর task হলো ছোট ছোট ধাপ, যেগুলো requirement-এর সঙ্গে যুক্ত। Design বা task আগে এলে মিলিয়ে দেখার মতো কিছু থাকে না। Design-এর আগে task লিখলে এমন সমাধানের ধাপ লেখা হতো, যাতে কেউ এখনো একমত হয়নি।

## Question 3

কোনো ঘটনা ঘটলে, যেমন file বদলালে, hook নিজে থেকেই একটি কাজ শুরু করে। Steering tool-কে স্থায়ী নিয়ম দেয়, কিন্তু ঘটনার প্রতিক্রিয়ায় কিছু চালায় না। Spec একটি feature-এর requirement আর task বর্ণনা করে। MCP tool-টিকে অন্য data source ও tool-এর সঙ্গে যুক্ত করে।

## Question 4

Model Context Protocol (MCP) AI tool-কে অন্য tool ও data source-এর সঙ্গে যুক্ত করে, আর এখানে শুধু পড়ার অনুমতিই যথেষ্ট। Steering file স্থায়ী নিয়মের জন্য; তাতে ticket কপি করলে দ্রুত পুরোনো হয়ে যেত। Hook-টি data পাঠাত উল্টো দিকে। Model train করা ব্যয়বহুল, আর সে আগামীকালের ticket জানত না।

## Question 5

AWS Compute Optimizer আগের ব্যবহার বিশ্লেষণ করে function ও instance-এর জন্য সুপারিশ দেয়, প্রতিটির আলাদা test লাগে না। AWS Lambda Power Tuning নিখুঁতভাবে মাপে, কিন্তু প্রতিটি function-এর জন্য উপযুক্ত event দিয়ে কাউকে তা চালাতে হয়। Source code দেখে production-এ কত memory লাগে বোঝা যায় না। 200টি function-এর load test-এ পরিশ্রম সবচেয়ে বেশি।

## Question 6

SNS-এ প্রতিটি subscription-এর delivery আলাদা, dead-letter queue-ও আলাদা, আর সেটি একটি SQS queue। Topic-এ এমন কোনো setting নেই। ঠিকঠাক চলা তিন queue-এর dead-letter queue ধরত সেই message, যা তাদের consumer process করতে পারে না; partner-এর ব্যর্থ delivery নয়। SNS message গ্রহণ করার সঙ্গে সঙ্গেই publisher-এর কাজ সফলভাবে শেষ।

## Question 7

বানানো মান দিয়ে তৈরি event assistant-কে গঠন আর error দুটিই দেখায়, ব্যক্তিগত তথ্য ছাড়াই। ভুলে যেতে বলা কোনো নিয়ন্ত্রণ নয়, কারণ data ততক্ষণে অনুমোদিত জায়গার বাইরে চলে গেছে। Log group encrypt করলে জমা থাকা log সুরক্ষিত হয়, chat-এ paste করা লেখা নয়। সহকর্মীর tool-ও অনুমোদিত নয়, আর বেশি দিন data রাখলে সমস্যা বাড়ে।

## Question 8

Assistant কখনো কখনো package-এর নাম বানিয়ে ফেলে, আর আক্রমণকারীরা সেই নামে ক্ষতিকর code register করে রাখে। তাই আগে দেখতে হবে উৎস, প্রকাশক আর জানা দুর্বলতা। Build container-এর role ও secret থাকে, যা install-এর সময়েই package-টি চুরি করতে পারে। Assistant নিজের বানানো তথ্য নির্ভরযোগ্যভাবে যাচাই করতে পারে না, আর ক্ষতিকর version pin করলে তা শুধু স্থায়ী হয়।

## Question 9

Requirement-এ সীমার মানটিও ধরা আছে, কিন্তু code-এ `>=`-এর বদলে `>` লেখা। পার্থক্যটা ধরা পড়ে শুধু ঠিক সীমার মানে: 5,000-এর জন্য code 700 দেয়। 4,999, 5,001 আর 0-এর জন্য ভুল code-ও ঠিক উত্তর দেয়, তাই এসব test pass করে, সীমা সম্পর্কে কিছুই প্রমাণ করে না।

## Question 10

Function শুধু অপেক্ষা করছে, তাই অপেক্ষাগুলো একসঙ্গে হওয়া দরকার: তিনটি parallel call-এ সময় লাগে প্রায় সবচেয়ে ধীরটির সমান। Handler-এর ভেতরে client তৈরি করলে প্রতিবার নতুন connection লাগে, call আরও ধীর হয়। Provisioned concurrency cold start দূর করে, সমস্যা এখানে সেটি নয়। Layer শুধু বদলায় code কোথায় থাকে, কীভাবে চলে তা নয়।

## Question 11

খালি `except` প্রতিটি error লুকিয়ে ফেলে; function স্বাভাবিকভাবে শেষ হয়, আর Lambda পুরো batch queue থেকে মুছে দেয়। ব্যর্থ order-গুলো হারিয়ে যায়, log বা retry ছাড়াই। Function কোনো ব্যর্থতা জানায় না, তাই dead-letter queue-তেও কিছু যায় না। Batch একে একে process করা স্বাভাবিক, আর database connection সম্পর্কে code-এ কিছু দেখা যায় না।

## Question 12

GSI সব সময় eventually consistent, আর DynamoDB তার জন্য `ConsistentRead` মেনে নেয় না, `ValidationException` দেয়। এমন code দেখতে বিশ্বাসযোগ্য, তাই AWS-সংক্রান্ত তথ্য যাচাই review checklist-এ থাকা দরকার। দ্বিগুণ খরচ আর একদম নতুন data, এগুলো সত্যি হতো table-এর query-র ক্ষেত্রে। Key condition-এ শুধু partition key লাগে, sort key ঐচ্ছিক।

## Question 13

Pattern-এ বড় হাতের ও ছোট হাতের অক্ষর আলাদা, তাই `com.example.orders` আর `com.example.Orders` মেলে না, আর rule কখনো সক্রিয় হয় না। Permission না থাকলে `FailedInvocations`-এ তা দেখা যেত, কারণ তখন rule মিলত কিন্তু delivery ব্যর্থ হতো। Pattern শুধু নিজের তালিকার field দেখে, তাই `detail` বাদ দেওয়া যায়। Dead-letter queue-এর কথা আসে match হওয়ার পরে।

## Question 14

Function-এর দরকার একটি resource-এ একটি action, আর index-এর নিজস্ব ARN আছে, table-এর ARN-এর নিচে। শুধু table-এর ARN দিলে index-এর query deny হয়। `dynamodb:Scan` আর বাকি index-গুলো অপ্রয়োজনীয়। `dynamodb:Get*`-এর মধ্যে `dynamodb:Query` পড়ে না, তাই call ব্যর্থ হতো।

## Question 15

`patch` `price_with_tax`-এর জায়গায় একটি mock বসায়, তারপর test সেই mock-এর নির্দিষ্ট মানকে তার নিজের সঙ্গেই তুলনা করে। আসল হিসাব মুছে দিলেও test সবুজই থাকত। Mock বসে dependency-র জায়গায়, যেমন AWS-এর কোনো call। `patch` আসল function call করে না, আর boundary তো unit test-এর জন্যই ভালো বিষয়।

## Question 16

Export একটি account ও একটি Region-এর মধ্যেই সীমিত, তাই `eu-west-1`-এর stack তা দেখতে পায় না। মানটি এর বদলে parameter হিসেবে দেওয়া যায়। `DependsOn` কাজ করে শুধু একই template-এর resource-এর মধ্যে। Export করা stack আবার deploy করলে কিছু বদলায় না, আর output-এ যেকোনো text থাকতে পারে, নামও।

## Question 17

Regression test এমন ফল রক্ষা করে যা আগে ঠিক ছিল; তাই এর ব্যর্থতা একটি আবিষ্কার, ঝামেলা নয়। কোন মান ঠিক, তা কেবল requirement-ই বলতে পারে। প্রত্যাশিত মান বদলালে বা test বাদ দিলে customer-এর টাকার হিসাবে সম্ভাব্য ভুল ঢাকা পড়ে। Requirement না জানা দ্বিতীয় agent আরেকটি মত দেয়, প্রমাণ নয়।

## Question 18

User pool ব্যবহারকারীর group token-এর ভেতরে লিখে দেয়, আর authoriser তার signature যাচাই করেছে, তাই কেউ তা বদলাতে পারে না। Web page থেকে আসা header caller ইচ্ছেমতো বসাতে পারে। API key ব্যবহারের সীমার জন্য client চেনায়, কেউ আসলে কে তা প্রমাণ করে না। Identity pool প্রতিটি signed-in ব্যবহারকারীকেই credentials দিতে পারে, তাই editor-দের আলাদা করে না।

## Question 19

Rollback code ফেরায়, data নয়; তাই পরিবর্তনের পরেও পুরোনো version-কে কাজ করতে পারতে হবে। যেমন প্রথম release নতুন column যোগ করে, আর অনেক পরের একটি release পুরোনোটি সরায়। Blue/green শুধু application-এর দুই version-এর মধ্যে traffic বদলায়। সীমা বাড়ালে customer-রা ত্রুটিপূর্ণ version-এ আটকে থাকেন, আর traffic সরানোর পরে database বদলালেও পুরোনো version একইভাবে ভাঙত।

## Question 20

নিজস্ব সীমিত role থাকলে agent-কে যা-ই বলা হোক বা সে যা-ই ঠিক করুক, production ছুঁতে পারে না। Steering file একটি লেখা মাত্র, agent তা ভুল বুঝতে পারে; এটি কোনো সীমা নয়। Confirmation কাজে লাগে, কিন্তু administrator rights থাকলে অসতর্ক একটি click-ই ক্ষতির জন্য যথেষ্ট। একই policy-সহ IAM user দিলে অধিকার একই থাকে, সঙ্গে যোগ হয় একটি দীর্ঘমেয়াদি key।

## Question 21

Rule-based scanner access key-র মতো জানা ধরন প্রতিবার নির্ভরযোগ্যভাবে খুঁজে পায়, আর তার ফল দেখে build থামতে পারে। যেসব সমস্যা কোনো নিয়মে পড়ে না, সেখানে AI reviewer কাজে লাগে। একাধিক AI run ভুলের সম্ভাবনা কমায়, দূর করে না। Steering প্রভাব ফেলে tool কী লেখে তাতে, মানুষ কী commit করে তাতে নয়; আর deployment-এর পরের scan pipeline থামানোর পক্ষে অনেক দেরি।

## Question 22

সময় প্রায় বদলায়নি, অর্থাৎ function-এর বাড়তি CPU দরকার নেই: সে অপেক্ষা করছে, যেমন database-এর জন্য। Memory তিন গুণের বেশি হওয়ায় প্রতিটি call-এর খরচও প্রায় তিন গুণ, কারণ Lambda GB-second ধরে দাম নেয়। আরও memory দিলে অবস্থা আরও খারাপ হতো। Provisioned concurrency cold start কমায়, প্রতি call-এর অপেক্ষা নয়।

## Question 23

`sam remote invoke` function-টি AWS-এ চালায়, যেখানে সে নিজের execution role ব্যবহার করে; তাই permission বাদ পড়লে ধরা পড়ে। `sam local invoke` আর `sam local start-lambda` code চালায় নিজের computer-এর container-এ, developer-এর credentials দিয়ে। `sam validate --lint` শুধু template যাচাই করে, code চালায় না।

## Question 24

Agent না জিজ্ঞেস করে কী করতে পারবে, তা ঠিক করে permissions। অনুমোদিত command-এর ছোট তালিকা দরকারি কাজ দ্রুত রাখে, আর অজানা সবকিছুতে মানুষের সম্মতি লাগে। সব command বন্ধ করলে সমস্যা মেটে, কিন্তু test-ও থেমে যায়। Prompt-এ লেখা নোট কোনো নিয়ন্ত্রণ নয়, আর নিষিদ্ধ command-এর তালিকায় পরের ক্ষতিকর command বাদ পড়ে যায়।

## Question 25

Transition বন্ধ রাখলে পরের stage-এর আগে সব আটকে থাকে, আগের stage-গুলো চলতে থাকে, আর এক click-এই তা আবার খোলে। Stage সরিয়ে পরে আবার বানানো বেশি কাজ, ভুলও হতে পারে। উত্তর না দেওয়া approval সাত দিন পরে ব্যর্থ হয়। Permission না থাকলে প্রতিটি production deployment চলে ব্যর্থ হতো, দেখে মনে হতো error।

## Question 26

কারণ কখনো ফলের পরে আসতে পারে না: 09:10-এ error থাকলে 09:40-এর deployment তা আনেনি। Alarm প্রায়ই সমস্যা শুরুর পরে বাজে, তাই metric বেশি নির্ভরযোগ্য সাক্ষী। Unit test pass করলেও production-এ error হতে পারে। একই settings থাকা code সম্পর্কে কিছু বলে না, আর confidence-এর মান system সম্পর্কে কোনো প্রমাণ নয়।

## Question 27

SAST দলের নিজের code-এর দুর্বল জায়গা খোঁজে, যেমন SQL injection-এর সুযোগ থাকা query। SCA library-গুলোকে জানা দুর্বলতার তালিকার সঙ্গে মেলায়। IaC scan দেখে template, যেমন খোলা bucket। Secret scan খোঁজে key আর password; আর load test মাপে চাপের মধ্যে আচরণ, code-এর নিরাপত্তা সমস্যা নয়।

## Question 28

কেউ লেখার আগেই দুটি consumer পড়ে ফেলতে পারে, তখন দুটিই দেখে কিছু নেই। শর্তযুক্ত `put_item` এক ধাপেই যাচাই করে ও লেখে, আর শুধু প্রথম call সফল হয়। অপেক্ষা করলে বা আবার পড়লে ফাঁকটা ছোট হয়, বন্ধ হয় না। Sender একই order আবার পাঠালে `messageId` বদলে যায়।

## Question 29

Sensitive information filter tool call পরীক্ষা করে না, argument-ও নয়, result-ও নয়। Tool চালায় application, তাই দুই দিকই তার code-এ যাচাই করতে হবে। Content filter খোঁজে ঘৃণা বা সহিংসতা, phone number নয়। Guardrail তো চালু আছেই, তাই `bedrock:InvokeModel` দিয়ে তা বাধ্যতামূলক করলে কিছু বদলায় না; আর logging করলে number আরও এক জায়গায় জমা হতো।

## Question 30

Issue-টি বাইরের লেখা, যার মধ্যে agent-এর জন্য নির্দেশ লুকানো; এটাই prompt injection। Agent আর তার build যা নাগালে পায় না, তা ফাঁসও হতে পারে না; আর অদ্ভুত পরিবর্তন চলার আগেই একজন মানুষের চোখে পড়ে। Prompt-এ একটি বাক্য বা বড় model ঝুঁকি কমায়, কিন্তু কিছু নিশ্চিত করে না। Encrypt করা variable চলমান build-এর ভেতরে আবার পড়া যায়।
