# Day 4: API Gateway and serverless APIs

Bangla explanations for `day-04.md`. The questions stay in English, like the real exam.

## Question 1

WebSocket API দুই দিকের একটি connection খোলা রাখে, তাই backend browser-এ নতুন bid পাঠাতে পারে, আর browser-ও bid পাঠাতে পারে। HTTP ও REST API শুধু request-এর উত্তর দেয়, তাই browser-কে বারবার poll করতে হতো। Cache, edge-optimised endpoint বা automatic deployment এই request ও response-এর ধরন বদলায় না।

## Question 2

Mock integration-এ API Gateway কোনো backend call না করে নিজেই response দেয়। Lambda function মানে আরেকটি backend লেখা ও চালানো, আর খালি function নমুনা response-টি ফেরত দেবে না। যে URL এখনো নেই, সেখানে HTTP proxy করলে call ব্যর্থ হবে। Stage variable একটি stage-এর setting রাখে, request-এর উত্তর দেয় না।

## Question 3

ARN থেকে বোঝা যায় এটি `Developer` role-এর একটি session, তাই CLI কী করতে পারবে তা ঠিক করে role-এর permissions policy। শেষের `sam` শুধু session-এর নাম, ওই নামে IAM user না-ও থাকতে পারে। Trust policy ঠিক করে কে role assume করতে পারবে, role কী করতে পারবে তা নয়। Resource-based policy একটি function-এর সঙ্গে থাকে, আর function-এর তালিকা দেখা কোনো একটি function-এর ওপর action নয়।

## Question 4

SDK configure করা Region থেকে endpoint তৈরি করে, আর `ap-southeast-22` নামে কোনো Region নেই, তাই ঠিকানাটিরও অস্তিত্ব নেই। Request AWS পর্যন্ত পৌঁছায়ইনি। Policy-র সমস্যা, মেয়াদ শেষ হওয়া credentials বা capacity-র অভাব হলে service নিজেই error ফেরত দিত।

## Question 5

Default time to live 300 সেকেন্ড, তাই response পাঁচ মিনিট পর্যন্ত পুরোনো হতে পারে। মান 60 দিলে শর্ত পূরণ হয়, আবার backend-এর call-ও কমে। মান 0 দিলে caching বন্ধ হয়ে যায়, তখন প্রতিটি request backend-এ যায়। অন্য method cache করলে বা cache বড় করলে response কতক্ষণ থাকবে তা বদলায় না।

## Question 6

Boto3-র method-এর নাম API operation-এর নাম অনুসরণ করে। Object-এর তালিকা দেওয়ার operation হলো `ListObjectsV2`, যা `list_objects_v2` দিয়ে call করা হয়। `s3:ListBucket` হলো সেটির অনুমতি দেওয়া permission-এর নাম। কোনো request পাঠানোর আগেই Python এই error দিয়েছে, তাই permission, Region বা ARN এখানে এখনো আসেনি।

## Question 7

AWS service integration-এ API Gateway সরাসরি SQS-এর `SendMessage` operation call করতে পারে, তাই function লাগে না। দ্বিতীয় API বানালে সমস্যাটি শুধু অন্য জায়গায় সরে। Mock integration data সামনে না পাঠিয়েই response দেয়, আর log দিয়ে data পৌঁছানোর কাজ হয় না। Cache client-এর জন্য response রাখে, SQS সেখান থেকে পড়তে পারে না।

## Question 8

Execution role থেকে function-এর কাছে আগে থেকেই সাময়িক credentials থাকে। তা দিয়ে সে request sign করতে পারে, আর ওই role method-টি call করতে পারবে কি না তা IAM ঠিক করে। API key usage plan-এর জন্য client চিহ্নিত করে, এটি authorisation নয়, আর সেটি সংরক্ষণও করতে হতো। Cognito authoriser-এর জন্য sign in করা ব্যবহারকারীর token লাগে। Shared token তৈরি, সংরক্ষণ ও rotate করতে হয়।

## Question 9

Query string না থাকলে `queryStringParameters`-এর মান null হয়। তাই এর ওপর `.get` call করলে unhandled exception ঘটে, আর API Gateway সেটিকে 502 হিসেবে জানায়। Path parameter URL-এর path থেকে আসে, তাই দুটি request-এই থাকে। একই `respond` helper প্রথম request-এ ঠিকমতো কাজ করছে। Query string-এর সঙ্গে deployment-এর সম্পর্ক নেই।

## Question 10

প্রতিটি source-এর event-এর কাঠামো আলাদা, আর SNS message-এর লেখা রাখে `record["Sns"]["Message"]`-এ। `event["detail"]` থাকে EventBridge-এর event-এ। SNS নিজেই function-এ push করে, তাই role-কে topic থেকে পড়তে হয় না, আর permission-এর সমস্যায় `KeyError` হতো না। `urllib.parse.unquote_plus` দিয়ে URL decode করা লাগে S3 object key-র জন্য।

## Question 11

Canary release একটি stage-এর traffic-এর নির্দিষ্ট শতাংশ নতুন deployment-এ পাঠায় এবং আলাদা log রাখে। পরে সেটি promote বা disable করা যায়। Usage plan প্রতিটি client-এর request-এর হার সীমিত করে, deployment বেছে দেয় না। দ্বিতীয় stage-এর URL আলাদা, তাই client-দের বদলাতে হতো। Stage variable শুধু একটি setting, এটি traffic ভাগ করে না।

## Question 12

IAM Identity Center-এ প্রতিটি developer-এর আলাদা পরিচয় থাকে এবং তারা সাময়িক credentials ব্যবহার করে। তাই কে কী করেছে তা জানা যায়, আর laptop-এ দীর্ঘমেয়াদি key থাকে না। আলাদা IAM user দিলে কে করেছে জানা যায়, কিন্তু দীর্ঘমেয়াদি key থেকেই যায়। Shared key rotate করলেও কে ব্যবহার করেছে তা বোঝা যায় না। Root user-এর access key-তে সব ধরনের access থাকে, তাই এটি থাকাই উচিত নয়।

## Question 13

Default অবস্থায় REST API integration-এর জন্য সর্বোচ্চ 29 সেকেন্ড অপেক্ষা করে, আর এই run-এ লেগেছে প্রায় 34 সেকেন্ড। Function চলতে থাকা অবস্থাতেই API Gateway 504 ফেরত দিয়েছে, তাই log-এ সব ঠিক দেখায়। Body-র format ভুল হলে 502 আসে। Function 1,024 MB-র মধ্যে 212 MB ব্যবহার করেছে। Quota পেরোলে 429 আসে।

## Question 14

Profile-এ `role_arn` থাকলে SDK নিজেই role assume করে এবং credentials-এর মেয়াদ শেষ হওয়ার আগে আবার তা করে। Backoff-এ লাভ নেই, কারণ প্রতিবার একই মেয়াদোত্তীর্ণ credentials পাঠানো হয়। `DurationSeconds` role-এর নিজের সর্বোচ্চ সীমার বেশি হতে পারে না। Session token ছাড়া সাময়িক credentials গ্রহণ করা হয় না।

## Question 15

Edge-optimised endpoint-এর custom domain-এর জন্য ACM certificate `us-east-1`-এ থাকতে হয়, API যে Region-এই থাকুক। `ap-southeast-2`-তে wildcard certificate নিলেও Region ভুলই থাকে। Stage-এর নামের সঙ্গে certificate-এর সম্পর্ক নেই। পুরো API সরানোর দরকার নেই, কারণ শুধু certificate-টিই সেখানে থাকতে হয়।

## Question 16

502 মানে backend-এর response ব্যবহার করা যায়নি। Unhandled exception হলে বৈধ কোনো response থাকে না, আর `body` string না হলে প্রয়োজনীয় format ভেঙে যায়। Function ধীর হলে 504 আসে। Validation ব্যর্থ হলে function call হওয়ার আগেই 400 ফেরত যায়। Throttling হলে 429 আসে।

## Question 17

আকার যা-ই হোক, একটি function সর্বোচ্চ 5টি layer ব্যবহার করতে পারে। তাই library একসঙ্গে রাখলে সীমার মধ্যে থাকা যায়। Memory-র সঙ্গে layer-এর সংখ্যার সম্পর্ক নেই। Environment variable-এ সর্বোচ্চ 4 KB configuration রাখা যায়, library নয়। Version হলো function-এর snapshot, তার সীমাও একই।

## Question 18

Parameter-টি cache key-র অংশ নয়, তাই আলাদা customer-এর request একই cached response পাচ্ছে। `customerId` যোগ করলে প্রতিটি customer-এর জন্য আলাদা entry তৈরি হয়। Time to live কমালে বা নিয়মিত flush করলে ভুলটি কম হয়, কিন্তু তবু হতে পারে। API key client চিহ্নিত করে, cached response মেলানোর নিয়ম বদলায় না।

## Question 19

Custom বা non-proxy integration-এ mapping template দিয়ে request ও response-এর আকার বদলানো যায়, তাই service বা client কোনোটিই বদলাতে হয় না। Proxy integration দুই ধরনের API-তেই দুটিকে অপরিবর্তিত রেখে পাঠিয়ে দেয়। Schema model request যাচাই করে, কিন্তু রূপান্তর করে না। Authoriser ও automatic deployment data-র format-এ প্রভাব ফেলে না।

## Question 20

`MaxItems` paginator মোট কতগুলো ফল দেবে তার সীমা ঠিক করে, তাই 50টি function-এর পরে সেটি থেমে যায়। এটি না থাকলে paginator প্রতিটি page আনে। `paginate` আবার call করলে শুরু থেকে শুরু হয়। একটি `list_functions` call শুধু প্রথম page দেয়। কোনো call ব্যর্থ হচ্ছে না, তাই retry এখানে অপ্রাসঙ্গিক।

## Question 21

429 মানে request throttle হয়েছে বা quota পেরিয়েছে। এখানে শুধু একটি API key-তে সমস্যা, তাই ওই customer-এর usage plan-ই কারণ। বেশির ভাগ Region-এ account-এর default limit প্রতি সেকেন্ডে 10,000 request, আর সেটি পেরোলে সব customer-ই সমস্যায় পড়ত। Key না থাকলে বা ভুল হলে 403 আসে। Response-এর format ভুল হলে 502 আসে।

## Question 22

প্রতিটি deployment একটি snapshot, তাই stage-কে সঙ্গে সঙ্গে আগের deployment-এ ফেরানো যায়। হাতে edit ফেরানো ধীর, আর তাতে ভুলও সহজে হয়। বর্তমান setting থেকে নতুন deployment করলে অসমাপ্ত edit-ও প্রকাশ হয়ে যাবে। Cache flush করলে জমা response মুছে যায়, কিন্তু ত্রুটিপূর্ণ deployment-টিই চলতে থাকে।

## Question 23

REQUEST authoriser header, query string ও context পায়, তাই custom code দুটি মান একসঙ্গে যাচাই করতে পারে। TOKEN authoriser শুধু একটি bearer token পায়। Cognito authoriser user pool-এর token যাচাই করে, কোম্পানির নিজের algorithm চালাতে পারে না। IAM authorisation AWS signature যাচাই করে, নিজেদের বানানো signature নয়।

## Question 24

SDK প্রতিটি request তৈরি ও sign করে এবং সাময়িক ব্যর্থতায় আবার চেষ্টা করে। তাই SDK ছাড়া এই দুটি কাজ নিজের code-কে করতে হয়। Call যেভাবেই করা হোক, permission আসে IAM policy থেকে। Data at rest encrypt করা এবং তার একাধিক copy রাখা DynamoDB নিজেই করে, এর কোনোটিই client-এর ওপর নির্ভর করে না।

## Question 25

Function চলার আগেই API Gateway request throttle করে, তাই 429 সে নিজেই তৈরি করে, আর তাতে function-এর header থাকে না। 4XX error-এর gateway response-এ CORS header যোগ করলে browser status-টি পড়তে পারে। এই request-গুলো function-এ পৌঁছায়ই না, তাই তার response বা concurrency বদলে লাভ নেই। অন্য call সফল হচ্ছে, তাই preflight ঠিক আছে।

## Question 26

API key-সহ usage plan আর request validation শুধু REST API-তে পাওয়া যায়। HTTP API JWT authoriser দিয়ে Cognito-র token যাচাই করতে পারে। Custom domain name ও Lambda proxy integration-ও সেখানে চলে, তাই এই তিনটি বাধা নয়।

## Question 27

Message-এ call sign করা role-এর নাম আছে, অর্থাৎ credentials পাওয়া গেছে এবং request service-এ পৌঁছেছে। কোনো identity-based policy এই action-এর allow দেয় না, সেটিও লেখা আছে। এটি implicit deny, `orders-app`-এ একটি allow দিলেই ঠিক হবে। Condition ব্যর্থ হলে `ConditionalCheckFailedException` আসে। Explicit deny হলে message-এ তা-ই লেখা থাকত।

## Question 28

API Gateway-র জন্য প্রতিটি alias-এ আলাদা resource-based permission লাগে। সেটি না থাকলে function ঠিক থাকলেও API 500 ফেরত দেয়। Execution role ঠিক করে function কী করতে পারবে, কে তাকে invoke করবে তা নয়। এই ব্যর্থতার সঙ্গে `prod` alias-এর সম্পর্ক নেই। কোন alias call হবে তা ঠিক করার সময় API Gateway function-এর environment variable পড়তে পারে না।

## Question 29

Usage plan-এর limit customer A-র নিজের request-এ প্রযোজ্য, তাই প্রতি সেকেন্ডে প্রায় 50টি সফল হয়, বাকিগুলো 429 পায়। Usage plan না থাকলে তবেই 120টির সবগুলো সফল হতো, কারণ মোট 300 method-এর limit-এর নিচে। 500 হলো method-টি যারা call করে তাদের সবার মিলিত limit। 70 হলো বাতিল হওয়া request-এর সংখ্যা, 120 থেকে 50 বাদ দিয়ে।

## Question 30

Stage-এ cache invalidation-এর জন্য authorisation বাধ্যতামূলক করলে শুধু `execute-api:InvalidateCache` permission থাকা caller-ই নতুন response আনতে পারে। Time to live বাড়ালেও header-টি কাজ করতেই থাকে। Usage plan client কতবার call করবে তা সীমিত করে, কিন্তু সেই call-গুলো তখনও cache এড়িয়ে যায়। Request validation একটি header থাকা বাধ্যতামূলক করতে পারে, যা এখানকার প্রয়োজনের উল্টো।
