# Day 29: Final simulation and exam strategy

Bangla explanations for `day-29.md`. The questions stay in English, like the real exam.

## Question 1

Index একটি game-এর সব score একসঙ্গে, সাজানো অবস্থায় রাখে, তাই query মাত্র দশটি item পড়ে; GSI-র সামান্য দেরিও এখানে গ্রহণযোগ্য। LSI-র partition key `playerId`-ই থাকে, তাই সব খেলোয়াড়ের মধ্যে ক্রম করা যায় না, আর চালু table-এ LSI যোগও করা যায় না। Scan প্রতিবার পুরো table পড়ে, filter যা বাদ দেয় তার খরচও দিতে হয়। Table-এ query করতে একটি `playerId` লাগে, তাই অন্য খেলোয়াড়দের দেখা যায় না।

## Question 2

একই জমা রাখা artifact এগিয়ে নিলে production ঠিক সেই file আর library-র সেই version-ই পায়, যা পরীক্ষা করা হয়েছে। দ্বিতীয় build-এর পরে আবার test চালালে কিছু পার্থক্য ধরা পড়তে পারে, কিন্তু release হয় অন্য কিছু। Cache download দ্রুত করে, দুটি build একই version নেবে তার নিশ্চয়তা দেয় না। Log মেলাতে গিয়ে মানুষের চোখ এড়িয়ে যেতে পারে, আর দ্বিতীয় build-ও থেকেই যায়।

## Question 3

Concurrency হলো প্রতি সেকেন্ডের request গুণ সেকেন্ডে গড় duration, তাই 1,200 x 0.4 = 480। 720 আসে পুরোনো 600 ms ধরে। গুণের বদলে duration দিয়ে ভাগ করলে 3,000 আসে। 300 ধরে নেয় প্রতি request-এ 250 ms, তাতে function throttle হতো।

## Question 4

`aws:PrincipalOrgID` condition শুধু সেই caller-দের গ্রহণ করে যাদের account ওই organisation-এর, আর নতুন account নিজে থেকেই অন্তর্ভুক্ত হয়। `aws:SecureTransport` শুধু HTTPS আছে কি না দেখে, তাই internet-এর যে কেউ file পড়তে পারত। Account ID-র তালিকা প্রতিটি নতুন account-এর জন্য বদলাতে হয়। Organisation কোনো policy-তে principal হতে পারে না, শুধু condition-এ যাচাই করা যায়।

## Question 5

Archive একটি bus-এর event জমা রাখে, আর replay নির্দিষ্ট সময়ের event আবার bus-এ পাঠায়, শুধু বেছে নেওয়া rule-এর জন্য। SQS message রাখে সর্বোচ্চ 14 দিন, আর কাজ শেষে consumer তা মুছে ফেলে। Table আর scan নিলে event জমা রাখা, পড়া ও রূপান্তরের code লাগে। Target-এর event age ব্যর্থতার পরে retry নিয়ন্ত্রণ করে, আর তার সর্বোচ্চ সীমা 24 ঘণ্টা।

## Question 6

V2 pipeline Git tag-এর filter-সহ trigger সমর্থন করে, তাই শুধু মিলে যাওয়া tag-ই execution শুরু করে। Approval action দিলেও প্রতিটি commit-এ pipeline শুরু হয়ে উত্তরের অপেক্ষায় থাকে। Transition বন্ধ রাখলেও execution শুরু হয়, আর কাউকে হাতে করে সেটি খুলতে ও বন্ধ করতে হয়। Build action-এ থামাতে script লাগে, আর প্রতিটি সাধারণ commit ব্যর্থ execution হিসেবে দেখা যায়।

## Question 7

`${cognito-identity.amazonaws.com:sub}` variable-টি যে খেলোয়াড় ডাকছে তার identity ID হয়ে যায়, তাই একই policy প্রত্যেককে আলাদা prefix দেয়। `${aws:username}` কাজ করে IAM user-এর জন্য, আর খেলোয়াড়েরা ব্যবহার করে role। Metadata object-এর বর্ণনা দেয়, কিন্তু এই policy তা যাচাই করে না, আর app যেকোনো মান লিখতে পারে। Versioning ক্ষতি মেরামতে সাহায্য করে, কিন্তু overwrite তখনও সম্ভব।

## Question 8

একটি PUT-এ সর্বোচ্চ 5 GB যায়; multipart upload আরও বড় file সামলায়, শুধু ব্যর্থ part আবার পাঠায়, আর প্রতিটি part-এর নিজস্ব presigned URL থাকতে পারে। মেয়াদ বাড়ালে আকারের সীমা বা গোড়া থেকে শুরু হওয়া, কোনোটিই বদলায় না। Transfer Acceleration পথ দ্রুত করতে পারে, কিন্তু একক PUT-এর সীমা একই থাকে। API Gateway প্রতি request-এ সর্বোচ্চ 10 MB নেয়, তাই এমন file বহন করতে পারে না।

## Question 9

চার গুণ memory-তেও কিছু বদলায়নি, অর্থাৎ function হিসাব করছে না, অপেক্ষা করছে; দুটি call-এর কোনটিতে সময় যাচ্ছে তা trace দেখাবে। আরও memory দিলে শুধু খরচ বাড়ে। Provisioned concurrency cold start দূর করে, কিন্তু এই লাইনগুলো warm invocation-এর। Layer শুধু packaging বদলায়, warm function-এ তার প্রভাব নেই।

## Question 10

Condition-সহ একটি `update_item` একই atomic ধাপে balance যাচাই করে ও বদলায়, তাই দুটি কেনাকাটা একই পুরোনো মান থেকে শুরু হতে পারে না। `ConsistentRead=True` দিয়ে strongly consistent read করলেও পড়া আর লেখার মাঝে ফাঁক থাকে। `batch_write_item`-ও `put_item`-এর মতো item প্রতিস্থাপন করে, আর condition সমর্থন করে না। আবার পড়লে ভুল হয়তো ধরা পড়ে, কিন্তু ঘটে যাওয়ার পরে।

## Question 11

পুরোনো application থামানোর সময় নতুন revision তখনও install হয়নি, তাই `ApplicationStop`-এ agent শেষ deploy করা revision-এর script চালায়। `ValidateService` deployment-এর শেষ hook, প্রথমটির শর্ত নয়। `AfterInstall`-এর আগেও agent script চালাতে পারে, আর error message-ই দেখায় যে চালিয়েছে। Lambda function hook হিসেবে চলে Lambda আর Amazon ECS deployment-এ; EC2-র hook হলো script।

## Question 12

HTTP API-তে web ACL যুক্ত করা যায় না, কিন্তু যে CloudFront distribution API-তে request পাঠায় তাকে সেটি রক্ষা করতে পারে। Lambda function-ও web ACL-এর সুরক্ষাযোগ্য resource নয়। HTTP API-র কোনো security group নেই, আর security group request-এর ভেতরের লেখা দেখতে পারে না। JWT authoriser token যাচাই করে, parameter দেখে না।

## Question 13

Worker যদি timeout বাড়াতে থাকে, তাহলে যতক্ষণ সে সচল ততক্ষণ message তার হাতে থাকে, আর crash করলে স্বাভাবিক 10 মিনিটের মধ্যেই message আবার দৃশ্যমান হয়। 4 ঘণ্টার timeout duplicate থামায়, কিন্তু crash করা worker-এর কাজ ঘণ্টার পর ঘণ্টা পড়ে থাকে। সঙ্গে সঙ্গে message মুছে ফেললে crash হলে কাজটিই হারায়। Long polling বা বেশি worker দিলে message আবার কখন দৃশ্যমান হবে তা বদলায় না।

## Question 14

DAX strongly consistent read সরাসরি DynamoDB-তে পাঠায় এবং ফল cache করে না, তাই প্রতিটি call তখনও table-এর capacity খরচ করে। `ConsistentRead=True` না থাকলে বারবার করা read-এর উত্তর item cache-ই দেয়। Cache-এ কিছু জমা না হলে TTL বাড়িয়ে লাভ নেই, আর পরে score বেশি পুরোনো হয়ে যেত। Node বাড়ালে এমন cache-এর ক্ষমতা বাড়ে যা ব্যবহারই হচ্ছে না। একই setting-সহ `query` করলে সেটিও table-এ চলে যেত।

## Question 15

যে buildspec বদলাতে পারে, সে service role-এর সব permission ব্যবহার করতে পারে; তাই অবিশ্বস্ত code-এর জন্য এমন project দরকার যার role প্রায় কিছুই করতে পারে না। সাধারণ environment variable পড়া build-এর জন্য আরও সহজ। Privileged mode build-কে আরও ক্ষমতা দেয়, কারণ সেটি Docker চালানোর জন্য। Metric filter log-এর লাইন গোনে, কিছু লুকায় না; আর script চাইলে key অন্য কোথাও পাঠিয়ে দিতে পারে।

## Question 16

`GenerateDataKeyWithoutPlaintext` শুধু encrypted data key ফেরত দেয়, আর film এলে encoding service তাতে `Decrypt` ডাকতে পারে। `GenerateDataKey` plaintext key-ও ফেরত দেয়, যা এই service-এর দেখা নিষেধ। `Encrypt` ব্যবহার করলে service-কে নিজেই data key বানাতে হতো, ফলে সে তা জেনে যেত। `ReEncrypt` আগে থেকে থাকা ciphertext অন্য KMS key-তে নেয়, নতুন data key বানায় না।

## Question 17

`ConverseStream` একই উত্তর টুকরো টুকরো করে ফেরত দেয়, তাই শেষ শব্দের অনেক আগেই প্রথম শব্দ দেখা যায়। `maxTokens` কমালে উত্তর মাঝপথে কেটে যায়, অথচ দৈর্ঘ্য ঠিকই ছিল। `StartAsyncInvoke` video-র মতো দীর্ঘ কাজের জন্য, আর লেখকদের তখনও পুরো ফলের জন্য অপেক্ষা করতে হতো। Inference profile একাধিক Region-এ বেশি capacity দেয়, আংশিক উত্তর দেখায় না।

## Question 18

Pod environment variable পড়ে শুধু শুরু হওয়ার সময়। `kubectl rollout restart` ধাপে ধাপে pod বদলায়, তাই বাকিগুলো দর্শকদের সেবা দিতে থাকে। `kubectl rollout undo` deployment-এর আগের revision-এ ফেরে, ConfigMap নিয়ে কিছু করে না। সব pod একসঙ্গে মুছলে নতুন মান আসত, কিন্তু সেবা বন্ধ হতো। Liveness probe শুধু ব্যর্থ container restart করে, আর এগুলো সুস্থ।

## Question 19

FIFO queue একটি message group কড়া ক্রমে দেয়, তাই একটিমাত্র group থাকলে একবারে একটিই invocation চলে। Match ID দিলে আলাদা match একসঙ্গে চলে, আর প্রতিটি match-এর ক্রমও থাকে। Function throttle হচ্ছে না, তাই reserved concurrency এখানে সীমা নয়। Standard queue দ্রুত হতো, কিন্তু ক্রমের নিশ্চয়তা দেয় না। Deduplication পুনরাবৃত্ত message সরায়, সমান্তরালে কাজ বাড়ায় না।

## Question 20

প্রতিটি GitHub Actions workflow একই provider থেকে token পায় এবং এই audience চাইতে পারে, তাই শুধু `sub`-এর condition-ই role-টিকে studio-র নিজের repository-তে সীমিত রাখে। `sts:ExternalId` সেই তৃতীয় পক্ষের জন্য যারা `sts:AssumeRole` ডাকে, OIDC token-এ তা থাকে না। Principal হিসেবে IAM user দিলে আবার দীর্ঘমেয়াদি key ফিরে আসে। Statement-এর action-টিই web identity-র জন্য সঠিক।

## Question 21

একটি shard প্রতি সেকেন্ডে 1 MB আর 1,000 record নেয়, যে সীমা আগে আসে সেটিই খাটে। পরিমাণ প্রায় 3 MB প্রতি সেকেন্ড, তাতে 3টি shard লাগে; কিন্তু প্রতি সেকেন্ডে 6,000 record-এর জন্য লাগে 6টি, তাই record-এর সংখ্যাই ঠিক করে। 2 আসে প্রতি সেকেন্ডে 2 MB পড়ার সীমা থেকে। দ্বিগুণ record হলে 12টি লাগত।

## Question 22

PrivateLink-এ প্রতিটি partner নিজের VPC-তেই একটি private address পায়, যা শুধু এই service-এ নিয়ে যায়; address range একই হলেও সমস্যা নেই। Address range মিলে গেলে VPC peering কাজ করে না, আর এটি পুরো network জুড়ে দেয়। Gateway endpoint আছে শুধু Amazon S3 আর DynamoDB-র জন্য। Internet-facing load balancer-এ পৌঁছাতে হয় public address দিয়ে, যা শর্তে নিষেধ।

## Question 23

Rollback trigger থাকলে CloudFormation update চলার সময় এবং তার পরের monitoring time জুড়ে alarm-এ নজর রাখে, আর alarm বাজলে আগের অবস্থায় ফেরে। Drift detection হাতে করা পরিবর্তন খোঁজে, কিন্তু এই পরিবর্তন এসেছে template থেকেই। Change set দেখায় কোন resource বদলাবে, API কত দ্রুত হবে তা নয়। Stack policy নির্দিষ্ট resource-কে update থেকে রক্ষা করে, `ALARM` অবস্থার মতো কিছুতে সাড়া দিতে পারে না।

## Question 24

FIFO topic message group-এর ভেতরে ক্রম রাখে এবং প্রতিটি queue-কে নিজস্ব copy দেয়; service offline থাকলে queue ফল জমা রাখে। Standard topic কোন ক্রমে ফল পাঠাবে তার নিশ্চয়তা দেয় না। একটি queue ভাগ করলে service-গুলো ফল নিজেদের মধ্যে ভাগ করে নিত। EventBridge event-এর ক্রমের নিশ্চয়তা দেয় না।

## Question 25

Model-এর উত্তর অবিশ্বস্ত input, তাই সীমা model-এর বাইরে কার্যকর করতে হবে: দুটি table-এ শুধু পড়ার অধিকার থাকলে model যা-ই লিখুক, `DELETE` ব্যর্থ হয়। `SELECT` লিখতে বলা system prompt কথা দিয়ে এড়ানো যায়, tester সেটিই দেখিয়েছে। Temperature 0 হলে উত্তরের বৈচিত্র্য কমে, নিরাপদ হয় না। Logging তদন্তে সাহায্য করে, কিন্তু row মুছে যাওয়ার পরে।

## Question 26

Express workflow সর্বোচ্চ 5 মিনিটের ছোট, বিপুল সংখ্যক কাজের জন্য তৈরি; খরচ হয় সংখ্যা, duration ও memory অনুযায়ী, আর idempotent ধাপে at-least-once execution-এ সমস্যা নেই। Standard workflow-এ প্রতিটি state transition-এর দাম দিতে হয়, প্রতি সেকেন্ডে 3,000 run-এ যা অনেক। Function একে অন্যকে ডাকলে retry আর error handling-এর code নিজেকেই লিখতে হয়। EventBridge Scheduler নির্দিষ্ট সময়ে একটি target চালু করে, একাধিক ধাপের সমন্বয় করে না।

## Question 27

Composite alarm অন্য alarm-এর অবস্থা একসঙ্গে মেলায়, তাই যথেষ্ট traffic থাকলেই কেবল উচ্চ error rate-এর জন্য engineer খবর পান। একটির বেশি ব্যর্থতায় alarm দিলে সেটি আরও ঘন ঘন বাজত। এক ঘণ্টার evaluation period দিনের গুরুতর সমস্যার alarm দেরি করিয়ে দেয়। Dashboard কাউকে জানায় না।

## Question 28

CloudFront signed URL-এ শুরুর সময় আর IP range বেঁধে দেওয়া যায়, আর origin access control bucket-এ সরাসরি যাওয়ার পথ বন্ধ করে। S3 presigned URL CloudFront-কে এড়িয়ে যায়, আর তাতে শুরুর সময় দেওয়া যায় না। Signed cookies-এর সীমাগুলো signed URL-এর মতোই, কিন্তু player-গুলো cookie সমর্থন করে না। Rate-based rule একটি address কত request পাঠাতে পারবে তা সীমিত করে, নির্দিষ্ট সময়ের জন্য access দেয় না।

## Question 29

Agent ভুল code-এর সঙ্গে মিলিয়ে test বদলেছে; তাই এমন পরিবর্তন একজন মানুষকে দেখতেই হবে, আর নিয়ম থেকে তৈরি test বলে দেয় কোনটি ঠিক। Coverage শুধু কোন লাইন চলেছে তা গোনে, আর বদলানো test-টিও চলেছিল। একই agent আবার চালানো স্বাধীন যাচাই নয়। Deploy করার permission দিলে পরের ভুল খেলোয়াড়দের কাছে আরও দ্রুত পৌঁছাত।

## Question 30

Stream-এর batch ব্যর্থ হলে Lambda সেটি বারবার চালায়, আর batch সফল না হওয়া বা record-এর মেয়াদ শেষ না হওয়া পর্যন্ত shard আটকে থাকে। Batch ভাগ করলে খারাপ record-টি আলাদা হয়, আর retry সীমিত থাকলে Lambda সেটি ছেড়ে দিয়ে তার বিবরণ destination-এ পাঠায়। বড় batch নিলে খারাপটির পেছনে আরও ভালো record আটকায়। `TRIM_HORIZON` শুধু ঠিক করে নতুন mapping কোথা থেকে পড়া শুরু করবে। Provisioned concurrency cold start ঠেকায়, shard খোলে না।
