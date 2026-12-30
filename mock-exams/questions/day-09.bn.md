# Day 9: Cognito, API authorisation and secure access

Bangla explanations for `day-09.md`. The questions stay in English, like the real exam.

## Question 1

User pool হলো managed user directory, যাতে sign-up, sign-in, MFA আর password reset আছে। IAM user হলো AWS নিয়ে কাজ করা মানুষ ও program-এর জন্য, application-এর customer-দের জন্য নয়। Identity pool temporary AWS credentials দেয়, যা এই application-এর দরকার নেই, আর এটি password পরিচালনা করে না। Secrets Manager application-এর secret রাখে, তাতে sign-in-এর কোনো feature নেই।

## Question 2

ID token আর access token default-এ 1 ঘণ্টা থাকে, আর refresh token default-এ 30 দিন থাকে এবং password ছাড়াই নতুন token এনে দেয়। Device-এ password রাখলে তা ঝুঁকিতে পড়ে। Token-এর মেয়াদ তার sign করা বিষয়বস্তুর অংশ, তাই তা বাড়ানো যায় না। Identity pool-এর AWS credentials user-কে application-এ sign in অবস্থায় রাখে না।

## Question 3

Path দিয়ে পড়লে ওই স্তরের নিচের সব parameter পাওয়া যায়, তাই code না বদলেই নতুন setting চলে আসে। ফলাফল page আকারে আসে, তাই code-কে `NextToken` অনুসরণ করতে হবে। নাম দিয়ে পড়ে এমন দুটি operation-এ প্রতিবার setting যোগ হলে code বদলাতে হয়। `PutParameter` parameter লেখে, কিছু পড়ে না।

## Question 4

Message-এর ARN-টি function-এর নিজের role, আর এই identity-ই DynamoDB-কে call করে। User authoriser পেরিয়ে গেছেন, তাই তাঁর group বা method-এর scope সমস্যা নয়। DynamoDB কখনো user-এর token দেখে না। Function-এর resource-based policy ঠিক করে কে function invoke করতে পারবে, আর invocation কাজ করেছে।

## Question 5

User-এর group-গুলো token-এর `cognito:groups` claim-এ থাকে, যা caller বদলালে signature আর মেলে না। Administrator তখন শুধু user pool থেকেই staff পরিচালনা করতে পারেন। Code-এ তালিকা রাখলে প্রতিটি পরিবর্তনে নতুন release লাগে। Request body-র সবকিছুই caller-এর নিয়ন্ত্রণে। API key ব্যবহারের সীমার জন্য client চিহ্নিত করে, মানুষটি কে তা দেখায় না।

## Question 6

Body না থাকলে তা null হিসেবে আসে, তাই code তার বদলে `{}` parse করে; এরপর key পড়তে গেলে `KeyError` হয়, যা ধরে 400 ফেরত দেওয়া হয়। Null মানটি parser পর্যন্ত পৌঁছায় না, তাই function crash করে না। Validation না থাকলে API Gateway body ছাড়া request-ও পাঠিয়ে দেয়। কিছু সংরক্ষণ করার আগেই code ফিরে যায়।

## Question 7

Browser-এর application একটি public client, যা secret গোপন রাখতে পারে না; PKCE secret ছাড়াই code বিনিময় সুরক্ষিত রাখে। Page-এর code বা storage-এ রাখা secret যে কেউ পড়তে পারে। Client credentials flow এক service থেকে আরেক service call করার জন্য, তাতে কোনো user থাকে না। Application-এর নিজের API দিয়ে password পাঠালে এমন code তা দেখতে পায় যার দেখার দরকার নেই।

## Question 8

WebSocket API IAM আর Lambda authoriser সমর্থন করে, আর Lambda authoriser নিজের code-এ JWT যাচাই করতে পারে। Cognito authoriser হলো REST API-র feature, আর JWT authoriser হলো HTTP API-র feature। IAM authorisation-এ AWS credentials দিয়ে sign করা request লাগে, যা এই user-দের নেই, আর JWT দিয়ে signature-এর কাজ চলে না।

## Question 9

Versioning চালু থাকা bucket-এ সাধারণ delete সব version রেখে দেয় এবং ওপরে একটি delete marker বসায়। Marker সরালে আগের version আবার বর্তমান হয়ে যায়। Versioning স্থগিত করলে শুধু পরের write-এ প্রভাব পড়ে, marker থেকেই যায়। Data এখনও bucket-এ আছে, তাই backup লাগে না। Lifecycle rule পুরোনো version সরাতে বা মেয়াদ শেষ করতে পারে, কিন্তু ফিরিয়ে আনে না।

## Question 10

Pre token generation trigger token দেওয়ার সময় চলে এবং claim যোগ করতে পারে, তাই প্রতিটি নতুন token-এ বর্তমান মান থাকে। Pre sign-up trigger চলে একবারই, user নিবন্ধনের সময়, তাই পরের পরিবর্তন বাদ পড়ে। Client token বদলালে তা আর signature-এর সঙ্গে মেলে না। Scope জানায় একটি app client কী চাইতে পারে, আর তা তার সব user-এর জন্য একই।

## Question 11

সহজ `isAuthorized` response শুধু HTTP API-তে কাজ করে। REST API-র দরকার একটি principal ID এবং `execute-api:Invoke` allow বা deny করা একটি IAM policy; format ভুল হলে এটি 500 দেয়। মানের type বদলালেও ভুল format-ই থেকে যায়। Backend-কে call করে API Gateway, authoriser নয়। REST API ঐচ্ছিক context সমর্থন করে।

## Question 12

Default-এ SNS message-কে নিজের JSON-এ মুড়ে দেয়, আসল লেখা থাকে `Message` field-এ, তাই order ID উপরের স্তরে থাকে না। Raw delivery আসল message-টিই body-তে রাখে। Filter policy ঠিক করে কোন message পৌঁছাবে, তার format নয়। Dead-letter queue শুধু পৌঁছানো যায়নি এমন message রাখে। HTTPS delivery হলে message আর queue-এ পৌঁছাত না।

## Question 13

API Gateway token খোঁজে `Authorization` header-এ। Header না থাকলে এটি authoriser-কে invoke না করেই 401 দেয়, তাই log খালি। Deny policy হলে 403 আসত, আর function-ও চলত। Token-এর মেয়াদ শেষ কি না জানতেও function-কে চলতে হতো। Cache করা ফলাফল token ধরে রাখা হয়, তাই অন্য partner-এর ফলাফল ব্যবহার হয় না।

## Question 14

Method-এ scope দেওয়া থাকলে API Gateway শুধু এমন access token গ্রহণ করে যাতে তার একটি আছে, তাই reporting app `POST`-এ প্রত্যাখ্যাত হয়। দ্বিতীয় user pool user-দের নকল তৈরি করে এবং নিজে থেকে method সীমিত করে না। ছোট মেয়াদ সময় সীমিত করে, কাজ নয়। API key ব্যবহার গণনা ও সীমিত করার জন্য, authorisation-এর জন্য নয়।

## Question 15

Signature প্রমাণ করে যে token-টি user pool দিয়েছে এবং কেউ তা বদলায়নি। Claim-গুলো দেখায় যে এটি এখনও বৈধ এবং এই application-এর access token। JWT sign করা থাকে, encrypt করা নয়, তাই decrypt করার কিছু নেই। প্রতিবার refresh করলে token বদলায়। Token-এ কখনো user-এর password থাকে না।

## Question 16

On-demand mode-এ প্রতিটি request-এর জন্য খরচ হয় এবং capacity-র পরিকল্পনা লাগে না, তাই নতুন ও অনিশ্চিত traffic-এর জন্য এটি মানানসই। স্থির capacity-র জন্য এমন অনুমান লাগে যা কারও কাছে নেই, আর ফাঁকা সময়েও তার খরচ চলে। Auto scaling কাজ করে load বাড়ার পরে, তাই কয়েক সেকেন্ডের লাফে আগে throttling হতে পারে। Schedule কাজে আসে শুধু যখন peak-এর সময় জানা থাকে।

## Question 17

Token দেওয়া হয়েছে `web-app`-এর জন্য, কিন্তু authoriser শুধু `mobile-app` গ্রহণ করে, তাই audience যাচাই ব্যর্থ হয়। একটি authoriser-এ একাধিক audience রাখা যায়। Issuer আগে থেকেই মেলে, আর তা identity provider-ই হতে হবে, API নয়। Token আরও 45 মিনিট বৈধ, তাই মেয়াদ কারণ নয়। HTTP API-তে Cognito user pool authoriser নেই, আর এই token অন্য provider-এর।

## Question 18

Count mode-এ AWS WAF মিলে যাওয়া request নথিভুক্ত করে কিন্তু যেতে দেয়, তাই কারও ক্ষতি না করেই team দেখতে পায় কী কী আটকাত। সঙ্গে সঙ্গে block করলে customer ফিরে যাওয়ার ঝুঁকি থাকে। Security group port আর source দেখে connection filter করে, WAF rule ব্যবহার করতে পারে না। পরীক্ষার request পাওয়া একটি copy থেকে বোঝা যায় না আসল customer-দের ক্ষেত্রে rule কী করবে।

## Question 19

Policy-টি TLS ব্যবহার করে না এমন প্রতিটি request deny করে, আর explicit deny যেকোনো allow-এর ওপরে জেতে, administrator-এর allow-এরও। HTTPS ব্যবহার করলে condition আর মেলে না, bucket-ও সুরক্ষিত থাকে। আরেকটি allow দিয়ে deny বাতিল করা যায় না। Role-এর identity-based policy-তে principal থাকতে পারে না। Bucket-এর ARN সরালে নিয়মটি দুর্বল হতো, আর object-এর request তখনও deny হতো।

## Question 20

CloudFront signed URL একটি file-এর জন্য শুরুর সময়, মেয়াদ আর IP range সীমিত করতে পারে। S3 presigned URL-এর নিজের শুধু মেয়াদ আছে, আর তা CloudFront দিয়ে না গিয়ে সরাসরি S3-তে যায়। পরে link তৈরি করলে শুরুর সময়ের শর্ত মিটত, IP range-এর নয়। Geographic restriction পুরো দেশের ওপর কাজ করে, একটি office-এর address-এর ওপর নয়।

## Question 21

Lambda layer-কে `/opt`-এ খোলে, আর Python library খোঁজে `/opt/python`-এ, তাই archive-এ ওই folder দরকার। Layer-এর version হয় সংখ্যায়, আর `$LATEST` function-এর জন্য। Layer আগে থেকেই যুক্ত আছে, আর যুক্ত layer-এর file পড়তে function-এর role-এ permission লাগে না। Import সরালে error কখন হবে তা বদলায়, library পাওয়া যাবে কি না তা নয়।

## Question 22

Default time to live 300 সেকেন্ড, তাই token বাতিল হওয়ার পরও 5 মিনিট পর্যন্ত আগের allow ব্যবহার হতে পারে। 30 সেকেন্ড দিলে শর্ত পূরণ হয়, আর বারবার আসা call তখনও cache ব্যবহার করে। Cache বন্ধ করলেও শর্ত মেটে, কিন্তু প্রতিটি request-এ authoriser চলে। সময় বাড়ালে সমস্যা আরও বাড়ে। Policy সংকুচিত করলেও তা একই সময় cache-এ থাকত।

## Question 23

Application প্রতিটি URL private key দিয়ে sign করে এবং key-টি গোপন রাখে; CloudFront distribution-এর trusted key group-এ থাকা public key দিয়ে signature যাচাই করে। CloudFront origin bucket থেকে key পড়ে না। Private key কখনো কারও সঙ্গে ভাগ করা যাবে না, আর user-দের দরকার শুধু তৈরি URL। IAM user-এর access key দিয়ে AWS API request আর S3 presigned URL sign হয়, CloudFront URL নয়।

## Question 24

Page পড়ার পরে filter চলে, তাই সামনে আরও data থাকলেও একটি page খালি হতে পারে। শুধু `LastEvaluatedKey` না থাকলেই বোঝা যায় query শেষ, তাই খালি item-এর যাচাইটি সরাতে হবে। Filter আর start key একসঙ্গে কাজ করে। Last evaluated key থেকেই চালিয়ে যাওয়া সঠিক। প্রতিটি page-এর সীমা 1 MB, কিন্তু সব page মিলিয়ে item-এর সংখ্যার কোনো সীমা নেই।

## Question 25

API Gateway authoriser-এর context backend-এ পাঠায়, event-এর `requestContext`-এর ভেতরে, তাই function এমন মান পায় যা caller স্পর্শ করতে পারেনি। Header caller-এর নিয়ন্ত্রণে থাকে। দুটি function আলাদা environment-এ চলে, তাই global variable ভাগ করতে পারে না। Stage variable পুরো stage-এর একটি setting, তাই সব caller-এর জন্য একই হতো।

## Question 26

OAC থাকলে CloudFront একটি service হিসেবে নিজের request sign করে, আর source ARN-এর condition access-কে এই distribution-এ সীমিত করে। যে কেউ মিথ্যা `Referer` header পাঠাতে পারে। CloudFront-এর IP address তার সব customer ভাগ করে ব্যবহার করে, তাই অন্য company-র distribution-ও ওই যাচাই পেরিয়ে যেত। AWS service কোনো organisation-এর সদস্য নয়, তাই `aws:PrincipalOrgID`-র condition distribution চিহ্নিত করে না।

## Question 27

একটি account ও Region-এর সব API একটিই request limit ভাগ করে, তাই test production-এর প্রয়োজনীয় অংশ ব্যবহার করে ফেলেছিল। Test stage-এ সীমা দিলে একটি অংশ খালি থাকে। Integration চলার আগেই production-এর request প্রত্যাখ্যাত হয়, তাই তার timeout-এর প্রভাব নেই। Caching backend-এ call কমায়, কিন্তু প্রতিটি request তবুও limit-এ গোনা হয়। শুধু API key কোনো capacity সংরক্ষণ করে না।

## Question 28

Identity pool-এর `sub` variable-এ user-এর নিজের identity ID থাকে, তাই একটি policy-ই প্রতিটি user-কে আলাদা folder দেয়। IAM user name শুধু IAM user-এর থাকে, আর এই caller-রা role ব্যবহার করেন। Account ID সব user-এর জন্য একই। `aud` variable-এ থাকে identity pool-এর ID, সেটিও সব user-এর জন্য এক।

## Question 29

Function-এর দরকার একটি resource-এ একটি action, আর index-এ query-র অনুমতি যাচাই হয় index-এর ARN ধরে। Scan permission যোগ করলে এমন কিছুর অনুমতি দেওয়া হয় যা function কখনো করে না। শুধু table-এর ARN-এ index পড়ে না, তাই query deny হতো। Identity-based policy-তে principal থাকে না, কারণ যে role-এ তা যুক্ত, সেটির ওপরই তা প্রযোজ্য।

## Question 30

AWS WAF HTTP API-তে যুক্ত করা যায় না, তাই সামনে CloudFront বসে এবং web ACL-টি তাতে থাকে। API যেখানেই চলুক, CloudFront-এর web ACL `us-east-1`-এ তৈরি করতে হয়। এ কারণেই API-র নিজের Region-এ তৈরি web ACL distribution-এ যুক্ত করা যায় না। Security group network connection filter করে, তাতে web ACL রাখা যায় না।
