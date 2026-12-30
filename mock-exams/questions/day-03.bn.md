# Day 3: AWS Lambda fundamentals

Bangla explanations for `day-03.md`. The questions stay in English, like the real exam.

## Question 1

Handler setting লেখা হয় `file.function` আকারে, তাই সেখানে `app` file-এর `lambda_handler`-এর নাম থাকতে হবে। Lambda module-টি পেয়েছে, কিন্তু তার ভেতরে `handler` নামে কোনো function পায়নি। দুটি অংশ উল্টে দিলে Lambda `lambda_handler` নামের file খুঁজবে। Module আগে থেকেই load হচ্ছে, তাই layer বা বেশি timeout কোনোটিই লাগবে না।

## Question 2

`Event` type-এ Lambda event-টি queue-এ রেখে function চলার আগেই উত্তর দেয়, তাই 202 থেকে ফলাফল সম্পর্কে কিছু জানা যায় না। Error খুঁজতে developer-কে function-এর log দেখতে হবে। Asynchronous call কখনো function-এর ফলাফল ফেরত দেয় না, তাই file-টি খালি। সরাসরি call throttle হলে 429 error আসে, আর যে Region-এ call করা হয় function সেখানেই চলে।

## Question 3

CLI-র version 2 default-ভাবে payload-এর মতো binary parameter Base64-এ আশা করে, আর এই option তাকে সরাসরি text নিতে বলে। `RequestResponse` আগে থেকেই default invocation type। CLI কোনো request পাঠানোর আগেই থেমে গেছে, তাই permission বা function-এর code বদলালে ফলাফল বদলাবে না।

## Question 4

SQS event-এ record-এর একটি তালিকা থাকে, এখানে সর্বোচ্চ 10টি, আর প্রতিটি message থাকে record-এর `body`-তে JSON string হিসেবে। `detail` object ব্যবহার করে EventBridge। একেবারে উপরের স্তরে একটি `body` থাকে API Gateway proxy event-এ। `Sns` key থাকে শুধু তখন, যখন SNS সরাসরি function invoke করে।

## Question 5

S3 নিজে event পাঠায়, তাই function-এর resource-based policy-তে S3-কে invoke করার অনুমতি দিতে হবে। এরপর function কী করতে পারবে তা ঠিক করে execution role, যার `dynamodb:PutItem` লাগে। কে function invoke করতে পারবে, execution role তা ঠিক করে না। এই design-এ DynamoDB function invoke করে না, object-ও পড়ে না।

## Question 6

Alias হলো একটি pointer, তাই সেটি আগের জায়গায় ফেরালে নতুন build ছাড়াই সব client-এর জন্য তা কার্যকর হয়। Publish করা version স্থির, তাই version 8 edit করা যায় না। Client-দের বদলাতে বলা ধীর কাজ, আর তাতে alias রাখার উদ্দেশ্যই নষ্ট হয়। Alias যদি publish করা version-এ point করে, তাহলে `$LATEST` বদলালে তার ওপর কোনো প্রভাব পড়ে না।

## Question 7

Lambda-কে যখন নতুন environment চালু করে handler-এর বাইরের code চালাতে হয়, তখন `Init Duration` দেখা যায়; এটিই cold start। দ্বিতীয় request ওই environment-ই আবার ব্যবহার করেছে, তাই তার Init phase ছিল না। 256 MB-র মধ্যে মাত্র 88 MB ব্যবহার হয়েছে, তাই সমস্যা memory-র নয়। Lambda response cache করে না, আর retry হলে request ID একই থাকত।

## Question 8

Proxy event-এ `body` হয় string, নয়তো null, আর Python-এর `None` পেলে `json.loads` ব্যর্থ হয়। খালি JSON object-কে বিকল্প হিসেবে রাখলে body ছাড়া request-ও চলে, আবার সত্যিকারের body-ও আগের মতো parse হয়। Body string বা `None`, তাই তার ভেতরে key দিয়ে খুঁজলে ব্যর্থ হয়। `json.dumps` parse না করে উল্টো JSON text বানায়, আর `detail` থাকে EventBridge-এর event-এ।

## Question 9

Trust policy ঠিক করে কে role assume করতে পারবে, আর এখানে শুধু Amazon EC2-র নাম আছে। Trusted service principal হিসেবে Lambda থাকতে হবে। Action `sts:AssumeRole`-ই থাকবে, কারণ Lambda সেটিই call করে। Managed permissions policy ঠিক করে assume করার পরে role কী করতে পারবে। Role-এর trust policy-তে resource অংশ ব্যবহার হয় না।

## Question 10

Concurrency হলো প্রতি সেকেন্ডের request গুণ সেকেন্ডে গড় সময়, তাই 200 x 0.25 = 50। প্রতিটি request পুরো এক সেকেন্ড নিলে তবেই 200 ঠিক হতো। 200-কে 0.25 দিয়ে ভাগ করলে 800 আর 2.5 দিয়ে ভাগ করলে 80 আসে, কিন্তু দুটি মান গুণ করতে হয়।

## Question 11

EventBridge Lambda-কে asynchronous-ভাবে invoke করে, আর function error হলে Lambda একই event আরও দুবার চেষ্টা করে, প্রথমে প্রায় এক মিনিট ও পরে দুই মিনিট অপেক্ষা করে। তাই একই request ID-তে তিনবার চলে। নতুন event হলে request ID-ও নতুন হতো। Timeout একবারের চলার সময় সীমিত করে, আবার চালায় না। Reserved concurrency একসঙ্গে কতগুলো request চলবে তা সীমিত করে।

## Question 12

প্রতিটি domain-এ যতটা উন্নতি হবে, তাকে ওই domain-এর ওজন দিয়ে গুণ করুন। Security-তে 35 point বাড়ে, ওজন 26%, তাই যোগ হয় 9.1। Troubleshooting and Optimization-এ 30 point বাড়ে, ওজন 22%, তাই যোগ হয় 6.6। Testing and Deployment থেকে আসে 4.4। Development-এর ওজন সবচেয়ে বেশি হলেও আসে মাত্র 3, কারণ সেখানে score আগে থেকেই ভালো।

## Question 13

SDK Region থেকে endpoint তৈরি করে, আর এই URL-এর নামে একটি hyphen নেই, তাই এমন কোনো host-ই নেই। কোনো request DynamoDB পর্যন্ত পৌঁছায়নি, তাই IAM কোনো permission যাচাই করেনি। প্রতিটি retry একই ভুল ঠিকানায় যেত। `ap-southeast2` কোনো আসল Region নয়, তাই সেখানে table তৈরি করা যায় না।

## Question 14

Version code-এর সঙ্গে configuration-ও স্থির করে রাখে, তাই version 5-এ পুরোনো variable-ই থাকে। Publish করলে `$LATEST`-এর বর্তমান setting ধরে রাখা হয়, আর alias সরালে caller-রা সেখানে যায়। Version 5-এর নতুন environment-ও একই স্থির মান নিয়ে শুরু হয়, তাই অপেক্ষা করে লাভ নেই। Publish করা version edit করা যায় না। Alias মুছলে তার caller-দের call ব্যর্থ হবে, আর version 5-ও বদলাবে না।

## Question 15

বার্তায় caller, যে permission নেই এবং resource, তিনটিরই নাম আছে, তাই user-এর নিজের policy-তে ওই function-এর জন্য `lambda:InvokeFunction` লাগবে। Execution role ঠিক করে function কী করতে পারবে, কে তাকে call করতে পারবে তা নয়। `Invoke` হলো API operation-এর নাম, আর `lambda:Invoke` নামে কোনো permission নেই। সব function-এ `lambda:*` দিলে কাজ হতো, কিন্তু একটি call-এর জন্য তা অনেক বেশি permission।

## Question 16

Context object বর্তমান invocation-এর তথ্য দেয়, আর `get_remaining_time_in_millis()` জানায় timeout-এর আগে কত সময় বাকি। Request ID দিয়ে invocation চেনা যায়, আর memory limit একটি নির্দিষ্ট setting, তাই কোনোটি থেকেই সময় জানা যায় না। Global variable-এর মান বসে environment শুরু হওয়ার সময়, পরের warm invocation-এ তা নতুন করে বসে না, তাই তা দিয়ে বর্তমান invocation-এর সময় মাপা যায় না।

## Question 17

Function-এর লাগে 120 x 0.5 = 60টি concurrent execution, কিন্তু সীমা 50, তাই বাড়তি request throttle হয়। Reserved concurrency যেমন নিশ্চয়তা, তেমনি সর্বোচ্চ সীমাও, তাই function account-এর অব্যবহৃত অংশ নিতে পারে না। API Gateway Lambda-কে synchronous-ভাবে invoke করে, আর Lambda synchronous request queue-এ রাখে না।

## Question 18

এই operation প্রতিটি response-এ সর্বোচ্চ 10টি parameter দেয়, বাকিগুলোর জন্য দেয় `NextToken`, আর paginator সেই token ধরে এগোয়। `MaxResults` 10-এর বেশি হতে পারে না। `Recursive` আরও গভীর স্তরের parameter যোগ করে, কিন্তু এখানে সবগুলোই সরাসরি path-এর নিচে। একটি API call কতগুলো ফলাফল দেবে, তার ওপর memory-র কোনো প্রভাব নেই।

## Question 19

Unzip করা অবস্থার 250 MB সীমার মধ্যে সব layer-ও ধরা হয়, আর 230 + 60 হলো 290 MB। Container image সর্বোচ্চ 10 GB হতে পারে। Library-কে কয়েকটি layer-এ ভাগ করলেও মোট আকার একই থাকে। S3 দিয়ে upload করলে সরাসরি zip upload-এর 50 MB সীমা এড়ানো যায়, কিন্তু unzip করা আকারের সীমা নয়। Ephemeral storage হলো চলার সময় `/tmp`-র আকার, package-এর নয়।

## Question 20

Function-এর নিজের dead-letter queue শুধু asynchronous invocation-এর জন্য, আর event source mapping তেমন কিছু নয়। SQS-এর ক্ষেত্রে বেশিবার receive হওয়ার পর source queue-এর redrive policy message-টিকে তার dead-letter queue-এ সরায়। বাড়তি permission বা SNS topic দিলেও function-এর setting এখানে কাজ করবে না। Event source mapping-এর invocation type বেছে নেওয়া যায় না।

## Question 21

Handler-এর বাইরের code প্রতিটি environment-এ একবার চলে, তাই `profile`-এ প্রথম ব্যবহারকারীর data থেকে যায় এবং পরে যিনি আসেন তাঁকে সেটিই ফেরত দেওয়া হয়। Profile handler-এর ভেতরে তৈরি করা উচিত। একটি environment একবারে একটিই request সামলায়, তাই এটি সমান্তরাল request-এর সংঘর্ষ নয়। কাজ করতে হলে role-কে যেকোনো ব্যবহারকারীর profile পড়তে হয়, আর একই request দুবার চললে একই ব্যবহারকারীর data-ই ফেরত আসত।

## Question 22

boto3 default-ভাবে response-এর জন্য 60 সেকেন্ড অপেক্ষা করে, তারপর timeout-কে retry করার মতো error ধরে request আবার পাঠায়, আর তাতে function আবার চালু হয়। Read timeout function চলার সময়ের চেয়ে বেশি হলে প্রথম call-ই শেষ হতে পারে। Connect timeout শুধু connection খোলার জন্য, আর সেটি ঠিকই কাজ করছে। Retry বাড়ালে একই কাজ আরও বেশিবার চলত। Timeout-এর সঙ্গে credentials-এর সম্পর্ক নেই।

## Question 23

SNS S3-র notification-কে নিজের ভেতরে মুড়ে দেয়, তাই বাইরের event হলো SNS record, আর তার `Message` হলো এমন string, যার ভেতরে JSON হিসেবে S3 event আছে। ভেতরের key তখনও URL-encoded। বাইরের record থেকে `s3` পড়া যায় শুধু তখন, যখন S3 সরাসরি function invoke করে। Record-এর `body` আসে SQS থেকে, আর `detail` আসে EventBridge থেকে।

## Question 24

প্রযোজ্য যেকোনো policy-র explicit deny সব allow-কে override করে, তাই deny আর প্রযোজ্য না হলে তবেই call কাজ করবে। Role আগে থেকেই action-টি allow করে, তাই আরেকটি allow দিলে কিছু বদলায় না। Boundary সর্বোচ্চ সীমা ঠিক করে, access দিতে বা deny বাতিল করতে পারে না। Function-এর resource-based policy ঠিক করে কে function invoke করতে পারবে।

## Question 25

প্রথম setting-এ লাগে 0.5 GB x 10 সেকেন্ড = 5 GB-second, আর দ্বিতীয়টিতে 1 GB x 4 সেকেন্ড = 4 GB-second। বেশি memory-র সঙ্গে function বেশি CPU পায় এবং অর্ধেকেরও কম সময়ে শেষ হয়, তাই এটি দ্রুত আবার সস্তাও। চলার সময় একই থাকলে তবেই খরচ দ্বিগুণ হতো। Request-এর পাশাপাশি চলার সময়ের জন্যও টাকা লাগে।

## Question 26

Statement-টি পুরো S3 service-কে বিশ্বাস করে, তাই `aws:SourceArn` ও `aws:SourceAccount`-এর condition দিলে তা একটি account-এর একটি bucket-এ সীমিত হয়। `s3:GetObject` object পড়ার বিষয়, কে function চালু করবে তা ঠিক করে না। এই policy-তে `Resource` হলো যে function invoke করা হচ্ছে সেটি, caller নয়। Execution role function invoke করে না, আর আরেকটি principal যোগ করলে policy আরও খোলা হয়ে যায়।

## Question 27

Client-এর কাছে সর্বশেষ version থাকলে `GetLatestConfiguration` খালি data ফেরত দিতে পারে। তাই খালি ফলাফলের মানে "কোনো পরিবর্তন নেই", আর code-এর উচিত আগের মান রেখে দেওয়া। প্রতিটি token শুধু একটি call-এর জন্য বৈধ, তাই প্রতিবার token বদলানো ঠিকই আছে। Configuration আগে থেকেই deploy করা, আর আবার deploy করা client-এর কাজ নয়। পড়া কাজ করছে, তাই বাড়তি permission লাগবে না।

## Question 28

Object যে নেই, S3 তা জানায় শুধু সেই caller-কে, যার bucket-এর তালিকা দেখার অনুমতি আছে। তাই `s3:ListBucket` না থাকলে 404-এর বদলে 403 আসে। `s3:HeadObject` নামে কোনো permission নেই, কারণ operation-টি `s3:GetObject` ব্যবহার করে। লেখার permission দিলে উত্তর বদলায় না। না থাকা object-এর ক্ষেত্রে `GetObject`-ও একই নিয়ম মানে, তাই operation বদলালেও একই 403 আসবে।

## Question 29

Record-গুলো একে অন্যের ওপর নির্ভর করে না, তাই কয়েকটি ছোট invocation কাজ ভাগ করে নিতে পারে, আর প্রতিটি সীমার অনেক ভেতরে থাকে। AWS-এর documentation অনুযায়ী সর্বোচ্চ timeout 30 মিনিট, তাই 60 মিনিট দেওয়া যায় না। বেশি memory মানে বেশি CPU, কিন্তু এই function-এর সময় যায় অপেক্ষায়। Provisioned concurrency cold start দূর করে, timeout বাড়ায় না।

## Question 30

Credentials default-ভাবে এক ঘণ্টা চলে, কিন্তু warm environment তার চেয়ে বেশি সময় থাকতে পারে। তাই STS যে `Expiration` সময় দেয়, তার আগেই code-কে credentials নবায়ন করতে হবে। প্রতিটি request-এ role assume করলে কাজ হয়, কিন্তু প্রতিবার STS call এড়ানোর শর্ত ভাঙে। Access key দীর্ঘমেয়াদি credentials এবং কম নিরাপদ। Function আগে থেকেই একটি role নিয়ে চলে, তাই এটি role chaining, যেখানে session সর্বোচ্চ এক ঘণ্টার।
