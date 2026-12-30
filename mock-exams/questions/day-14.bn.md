# Day 14: Week 2 security review

Bangla explanations for `day-14.md`. The questions stay in English, like the real exam.

## Question 1

Object-এর header পড়ার অনুমোদন হয় object পড়ার একই action দিয়ে। Head operation-এর নামে আলাদা কোনো action নেই। List করার action bucket-এর ওপর কাজ করে এবং object-এর তালিকা দেখতে লাগে। Bucket-এর location একটি object সম্পর্কে কিছুই বলে না।

## Question 2

Security group তার source হিসেবে অন্য একটি security group-এর নাম দিতে পারে, আর address বদলালেও সেটি কাজ করতে থাকে। পুরো VPC-র range দিলে অন্য সব resource-ও সংযোগ করতে পারত। আলাদা আলাদা address দিলে বারবার বদলাতে হতো। Security group-এর rule network source নিয়ে কাজ করে, IAM role চেনে না।

## Question 3

Role session কমপক্ষে 15 মিনিট চলে, তাই `DurationSeconds`-এর সবচেয়ে ছোট বৈধ মান 900। Parameter-টি না দিলে session এক ঘণ্টা চলে, যা default, সর্বনিম্ন নয়। Role-এর maximum session duration এক ঘণ্টার নিচে দেওয়া যায় না। 3600 দিলে call সফল হয়, কিন্তু credentials দরকারের চেয়ে চার গুণ বেশি সময় বৈধ থাকত।

## Question 4

Output encoding বিশেষ character-গুলোকে নিরীহ text বানায়, তাই browser সেগুলো দেখায়, চালায় না। Encryption at rest সংরক্ষিত ডেটা রক্ষা করে, কিন্তু page তখনও আসল text-ই পায়। ছোট একটি script 200 character-এর মধ্যেই এঁটে যায়। HTTPS পথে ডেটা সুরক্ষিত রাখে, script-টিকেও নিরাপদে পৌঁছে দেয়।

## Question 5

আজকের সব order-এর partition key-র মান একই, তাই একটি partition সব traffic পায়, আর বাকি capacity পড়ে থাকে। Order ID-র মতো অনেক আলাদা মানের key write-গুলো ছড়িয়ে দেয়। শুধু sort key যোগ করলে তা ছড়ায় না। Data type এখানে সমস্যা নয়, আর item কোথায় থাকবে condition তা ঠিক করে না।

## Question 6

Raw message delivery SNS-এর যোগ করা JSON মোড়ক ছাড়া শুধু প্রকাশিত text পাঠায়। Filter policy ঠিক করে subscriber কোন message পাবে, message-এর ভেতরের কিছু বদলায় না। Long polling খালি response কমায়। Queue-এর ধরন ক্রম আর duplicate-এর ওপর প্রভাব ফেলে, body-র format-এর ওপর নয়।

## Question 7

Metric filter শুধু তৈরি হওয়ার পরে আসা event গোনে, তাই পুরোনো event-এর জন্য Logs Insights-এ query করতে হয়। Filter-এর এমন কোনো শুরুর তারিখ নেই যা দিয়ে সেটি পেছনে তাকাতে পারে। Retention period ঠিক করে event কতদিন থাকবে, আর এগুলো এখনও আছে। অপেক্ষা করে লাভ নেই, কারণ filter কখনও পুরোনো event পড়ে না।

## Question 8

AWS WAF HTTP API-তে যুক্ত হয় না, কিন্তু CloudFront-কে সুরক্ষা দেয়, আর CloudFront request API-তে পাঠাতে পারে। CloudFront-এর web ACL `us-east-1`-এ তৈরি করতে হয়, কিন্তু সেখানে তৈরি করলেই HTTP API বৈধ target হয়ে যায় না। Lambda function-এ web ACL দেওয়া যায় না। Security group সংযোগ filter করে, WAF-এর rule ব্যবহার করতে পারে না।

## Question 9

একটি role অন্য role assume করলে session সর্বোচ্চ এক ঘণ্টা থাকতে পারে, দ্বিতীয় role-এর নিজের সর্বোচ্চ সীমা যা-ই হোক। External ID তৃতীয় পক্ষের access সুরক্ষিত করে, সময়ের সঙ্গে এর সম্পর্ক নেই। সর্বোচ্চ সময় role-এর একটি setting, এর জন্য trust policy লাগে না। নাম থেকেই বোঝা যায়, parameter-টি সেকেন্ডে।

## Question 10

Disable করা key ব্যবহার করা যায় না, তাই এর ওপর নির্ভরশীল সবকিছু চোখে পড়ার মতো ব্যর্থ হয়, আর আপনি সঙ্গে সঙ্গে key আবার enable করতে পারেন। অপেক্ষার সময়ের মধ্যে কেউ সমস্যা লক্ষ না করলে নির্ধারিত deletion চূড়ান্ত হয়ে যায়। Rotation পুরোনো key material রেখে দেয়, কে ব্যবহার করছে তা দেখায় না। Alias ছাড়াও key আগের ডেটা decrypt করে।

## Question 11

EventBridge function-টিকে asynchronous-ভাবে invoke করে, তাই Lambda একবার চেষ্টা করে, তারপর আরও দুবার retry করে। Destination বা dead-letter queue না থাকলে এরপর event হারিয়ে যায়। Event bus-এ ফেরত যায় না, কারণ EventBridge আগেই তা পৌঁছে দিয়েছে। Lambda-র ভেতরের queue আপনি পড়তে পারেন না।

## Question 12

ID আর access token default হিসেবে এক ঘণ্টা থাকে, আর refresh token 30 দিন থাকে এবং password ছাড়াই নতুন token এনে দেয়। ID token-এর মেয়াদ access token-এর সঙ্গেই শেষ হয়। Identity pool মেয়াদ শেষ হওয়া token নেয় না, আর তার AWS credentials এই API চায়ও না। Phone-এ রাখা password চুরি হতে পারে।

## Question 13

Path ধরে পড়লে hierarchy-র পুরো একটি শাখা আসে, আর IAM policy role-টিকে ওই শাখাতেই সীমিত রাখতে পারে। Parameter describe করলে বিবরণ আসে, মান নয়; আর code-এ filter করলে access থামে না। Environment variable setting-গুলোর copy Parameter Store-এর বাইরে নিয়ে যেত এবং role-কে সীমিত করে না। Advanced tier-এ বড় মান রাখা যায়, environment আলাদা হয় না।

## Question 14

Private endpoint REST API-র একটি feature, আর resource policy বলে দেয় কোন VPC বা VPC endpoint API-টি call করতে পারবে। HTTP API সব সময় public address-এ পাওয়া যায়, authoriser শুধু token যাচাই করে। Edge-optimised endpoint-ও public, আর API key পরিচয় প্রমাণ করে না। CORS browser-এর জন্য নিয়ম, অন্য client-কে আটকায় না।

## Question 15

SCP একটি account-এর সর্বোচ্চ সীমা ঠিক করে এবং organisation থেকে পরিচালিত হয়, তাই account-এর নিজের policy-গুলোর মধ্যে তা দেখা যায় না; Administrator-ও এই সীমা পেরোতে পারেন না। Session-এর মেয়াদ শেষ হলে মেয়াদ শেষ হওয়া credentials-এর error আসে। Trust policy শুধু বলে কে role assume করতে পারবে। নতুন table-এর resource-based policy লাগে না।

## Question 16

KMS শুধু ছোট data key decrypt করে, আর application plaintext key দিয়ে file local-ভাবে decrypt করে। File নিজে কখনও KMS-এ যায় না, আর সাধারণত সেটি বেশি বড়ও হতো। নতুন তৈরি data key আলাদা, তাই তা দিয়ে পুরোনো file খোলে না। KMS decrypt না করা পর্যন্ত encrypted data key দিয়ে decrypt করা যায় না।

## Question 17

VPC-তে থাকা function-এর জন্য Lambda network interface তৈরি করে, আর function মুছে ফেলার কয়েক মিনিট পরে সেগুলো সরায়। ততক্ষণ সেগুলো security group-টি ব্যবহার করে। Group-এর নিজের rule তার মুছে ফেলা আটকায় না। Internet gateway আর log group এই security group ব্যবহার করে না, তাই এগুলো সেই নির্ভরশীল object নয়।

## Question 18

TTL মেয়াদ শেষ হওয়ার কিছু সময় পরে item মোছে, সাধারণত কয়েক দিনের মধ্যে; তাই মেয়াদ শেষ হওয়া item application-কেই বাদ দিতে হবে। TTL-এর জন্য সেকেন্ডে লেখা Number দরকার। String উপেক্ষা করা হয়, আর মিলিসেকেন্ডের মান অনেক দূর ভবিষ্যতের তারিখ বোঝায়। Strongly consistent read-ও item-টি ফেরত দেয়, কারণ সেটি এখনও মোছা হয়নি।

## Question 19

Origin access control থাকলে CloudFront bucket-এ পাঠানো request sign করে, তখন bucket policy শুধু ওই distribution-কেই গ্রহণ করতে পারে। Transfer Acceleration upload ও download-এর গতির বিষয়। Tester signed URL ব্যবহারই করছেন না, তাই তার মেয়াদে কিছু যায় আসে না। যে কেউ পড়ার অনুমতি পেলে S3 তার জন্য SSE-S3 object decrypt করে দেয়, তাই এই encryption public read থামায় না।

## Question 20

`kms:ViaService` শর্তটি কেবল তখনই সত্য, যখন request উল্লেখ করা service-এর মাধ্যমে KMS-এ পৌঁছায়। Secure transport শর্ত HTTPS যাচাই করে, যা সরাসরি call-ও ব্যবহার করে। Endpoint শর্তটি request-এর network পথ নিয়ে, কোন service তা পাঠাচ্ছে তা নিয়ে নয়। যেকোনো সরাসরি caller encryption context বসাতে পারে, আর S3 সেখানে role-এর নাম রাখে না।

## Question 21

`--profile` option একটি command-এর জন্য profile বেছে নেয়। `AWS_PROFILE` environment variable হিসেবে একই কাজ করে, আর command-এর ঠিক আগে লিখলে শুধু ওই command-এ চলে। `aws configure set` configuration file-এ লেখে, অথচ সেগুলো বদলানো যাবে না। `aws s3 ls`-এ `--role-arn` নামে কোনো option নেই। `AWS_ACCESS_KEY_ID`-তে access key দিতে হয়, profile-এর নাম নয়।

## Question 22

Method-এ scope না থাকলে API Gateway ID token আশা করে; Scope থাকলে সেগুলোর কোনো একটি আছে এমন access token গ্রহণ করে। Identity pool AWS credentials দেয়, এই authoriser-এ token দিয়ে অনুমোদন করে না। Token-এর মেয়াদ শেষ হয়নি, তাই মেয়াদ বাড়ালে কিছু বদলায় না। Refresh token শুধু নতুন token নেওয়ার জন্য।

## Question 23

Reserved concurrency একটি অংশ নিশ্চিত করে এবং function-কে তাতেই সীমিত রাখে, account-এ জায়গা থাকলেও। Feature-টি account-এর সাধারণ সীমার মধ্যেই কাজ করে। Provisioned concurrency cold start এড়াতে environment তৈরি রাখে, এটি কোনো শর্ত নয়। এই function-এর জন্য reserve করা execution অন্য function ব্যবহার করতে পারে না।

## Question 24

প্রথম লাইনটি পরিষ্কার করার আগেই আসল message লিখে ফেলে, আর log-এর লাইনগুলো মেলানোর জন্য request ID একাই যথেষ্ট। Token-এর সংখ্যায় ব্যক্তিগত ডেটা নেই, আর খরচ বোঝার জন্য তা কাজে লাগে। Model-কে ডেটা সরাতে বলার মানে ডেটা আগেই তার কাছে পৌঁছে গেছে, আর log-এর লাইনটিও থেকে যেত। পরে একই message log করলে একই ডেটা প্রকাশ পায়।

## Question 25

Asymmetric key হাতে rotate করতে হয়: code alias-ই ব্যবহার করতে থাকে, আর তার পেছনের key বদলায়; পুরোনো signature যাচাই করার জন্য পুরোনো key রেখে দেওয়া উচিত। KMS-এর তৈরি key-তে নতুন material বসানো যায় না। Re-encryption ciphertext এক key থেকে অন্য key-তে নেয়, signature-এর সঙ্গে এর সম্পর্ক নেই। তৈরি হওয়ার পরে key-এর ধরন বদলানো যায় না।

## Question 26

Account-এর request-এর সীমা একটি Region-এর সব API ভাগ করে নেয়, তাই test stage-এ সীমা দিলে production-এর জন্য জায়গা থাকে। Caching backend ছাড়াই কিছু request-এর উত্তর দেয়, কিন্তু সেগুলো তখনও API request হিসেবে গোনা হয়। Timeout বাড়ালে request-এর সংখ্যা বদলায় না। শুধু API key কোনো capacity reserve করে না, বাড়ায়ও না।

## Question 27

প্রতিটি copy একটি নতুন object এবং function-টিকে আবার চালু করে, তাই output এমন জায়গায় রাখতে হবে যেখান থেকে তার কাছে কোনো event আসে না। Versioning পুরোনো version রাখে, event থামায় না। FIFO queue S3 event-এর destination হিসেবে সমর্থিত নয়। Concurrency বাড়ালে loop আরও দ্রুত চলত।

## Question 28

Office থেকে console-এর request endpoint দিয়ে যায় না, তাই শর্তটি মিলে যায় এবং explicit deny সব allow-কে হারায়। আরও নির্দিষ্ট allow দিয়ে তা বদলানো যায় না। Principal এখানে সবাই, role আর user-এর মধ্যে কোনো পার্থক্য নেই। Endpoint-এর নিজের policy যাচাই-ই হয় না, কারণ request অন্য পথে যায়।

## Question 29

Callback থাকলে কেউ task token ফেরত না দেওয়া পর্যন্ত workflow থেমে থাকে, তাই কর্মী সিদ্ধান্ত নেওয়ার সময় কিছুই চলে না। প্রতি মিনিটে যাচাই করা function মানেই polling। দ্বিতীয় model কোনো মানুষ নয়, আর prompt তাকেও প্রভাবিত করতে পারে। নির্দিষ্ট সময় অপেক্ষার পরে কোনো অনুমোদন ছাড়াই account মুছে যেত।

## Question 30

Policy generation CloudTrail-এ থাকা role-এর আগের কার্যকলাপ থেকে একটি policy-র খসড়া বানায়, যা developer এরপর দেখে আরও সীমিত করতে পারেন। Validation ভুল আর বেশি বিস্তৃত statement দেখায়, কিন্তু application কী ব্যবহার করেছে তা জানে না। Simulator দেখায় কোনো action allow হবে কি না, আর এখানে সবই allow। যে boundary সবকিছু allow করে তা কিছুই সীমিত করে না।
