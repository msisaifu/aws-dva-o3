# Day 2: AWS SDKs, CLI, and application configuration

Bangla explanations for `day-02.md`. The questions stay in English, like the real exam.

## Question 1

boto3 client service-এর API operation অনুসরণ করে, তাই নতুন operation ও parameter সেখানেই পাওয়া যায়। Resource interface-এ নতুন feature যোগ করার পরিকল্পনা AWS-এর নেই, তাই নতুন কিছুর জন্য সেটি ঠিক জায়গা নয়। Paginator দিয়ে client একাধিক page সামলাতে পারে। দুটি interface একইভাবে credentials খুঁজে নেয়, তাই কোনোটিরই দীর্ঘমেয়াদি key লাগে না।

## Question 2

Exam-এ 50টি scored আর 15টি unscored প্রশ্ন থাকে, কিন্তু কোনটি কী তা কখনো দেখানো হয় না। তাই প্রতিটি প্রশ্নকেই scored ধরে নিতে হবে। একই কারণে scored প্রশ্নগুলো কখন শেষ হলো, তা-ও বোঝার উপায় নেই। ওই 15টি প্রশ্নই গোনা হয় না, এমন নয় যে শুধু সেগুলোই গোনা হয়।

## Question 3

Service-এর endpoint ঠিক করতে boto3-র একটি Region লাগে, আর তা `AWS_DEFAULT_REGION` বা profile থেকে নেওয়া যায়। Error-টি আসে client তৈরির সময়, কোনো request পাঠানোর আগে, তাই permission-এর কোনো ভূমিকা নেই। `AWS_SESSION_TOKEN` সাময়িক credentials-এর অংশ, Region সম্পর্কে কিছু বলে না। Client তৈরি না হওয়া পর্যন্ত table কোথায় আছে তাতে কিছু যায় আসে না।

## Question 4

Throttling আর server error সাময়িক, তাই কিছুক্ষণ অপেক্ষার পর একই request সফল হতে পারে। `AccessDeniedException` ও HTTP 403 মানে caller-এর অনুমতি নেই, আর policy বা credentials না বদলানো পর্যন্ত তা-ই থাকবে। `ValidationException` মানে request-টিই ভুল, তাই না বদলে আবার পাঠালে আবারও ব্যর্থ হবে।

## Question 5

একই setting-এর ক্ষেত্রে command-line option environment variable-কে override করে, আর environment variable profile-কে override করে। তাই এখানে `--region` জেতে এবং `eu-west-1` ব্যবহার হয়। এটি না থাকলে `us-east-1` ব্যবহার হতো, আর দুটির কোনোটিই না থাকলে তবেই profile-এর Region। একই মান একাধিক জায়গায় দেওয়া কোনো error নয়।

## Question 6

`ListObjectsV2`-এর জন্য bucket ARN-এ `s3:ListBucket` লাগে, আর এই statement-এ ওই action বা resource কোনোটিই নেই। `GetObject` ও `HeadObject` দুটিরই `s3:GetObject` লাগে, যা `s3:Get*`-এর সঙ্গে মেলে। `GetObjectTagging`-এর জন্য object-এ `s3:GetObjectTagging` লাগে, সেটিও মেলে।

## Question 7

SDK object-এর content `Body`-তে stream হিসেবে ফেরত দেয়, তাই আগে stream পড়তে হয়, তারপর `json.loads` দিয়ে text parse করতে হয়। শুধু `Body` নিলে stream object পাওয়া যায়, dictionary নয়। `json.dumps` উল্টো কাজ করে, Python data থেকে text বানায়। পুরো response আগে থেকেই metadata-সহ একটি dictionary, তাই তাকে JSON text হিসেবে parse করা যায় না।

## Question 8

`get-caller-identity` দেখায় ব্যবহৃত credentials কোন account ও ARN-এর, তাই deploy করার আগে script account ID মিলিয়ে নিতে পারে। Configure করা Region থেকে account বোঝা যায় না। Bucket-এর তালিকা দেখায় account-এ কী আছে, account ID নয়, আর তার জন্য বাড়তি permission লাগে। Version command শুধু tool-টির তথ্য দেয়।

## Question 9

সাময়িক credentials-এর তিনটি অংশ থাকে, আর session token ছাড়া sign করা request এমনভাবে প্রত্যাখ্যাত হয় যেন key-টিই নেই। STS ফেরত দেওয়ার সঙ্গে সঙ্গেই credentials কাজ করে, তাই অপেক্ষা করে লাভ নেই। Permission না থাকলে access denied error আসত। Role-এর স্থায়ী access key থাকে না।

## Question 10

`--page-size` ছোট করলে প্রতিটি API call কম item চায়, তাই প্রতিটি call দ্রুত শেষ হয়, অথচ CLI পুরো তালিকাই ফেরত দেয়। `--max-items` দিলে output মাঝপথে কেটে যেত। `--no-paginate` শুধু প্রথম page ফেরত দেয়। `--starting-token` আগের command থেকে পাওয়া token থেকে শুরু করে, আর bucket-এর নাম কোনো token নয়।

## Question 11

Type-এর ঘরে `env` দেখাচ্ছে মানে key-গুলো environment variable থেকে আসছে, যা shared credentials file-এর আগে দেখা হয়। পুরোনো variable unset করলে খোঁজা এগিয়ে গিয়ে নতুন key পর্যন্ত পৌঁছায়। Key-গুলো config file-এ সরালে সেগুলো ক্রমে আরও পিছিয়ে যায়। Error-টি মেয়াদ শেষ হওয়া credentials নিয়ে, তাই policy বা Region-এর সঙ্গে এর সম্পর্ক নেই।

## Question 12

boto3 `LastModified`-এর মতো সময়ের মানকে Python datetime object বানায়, আর কীভাবে লিখতে হবে তা না বললে `json` module সেটি লিখতে পারে না। `default=str` দিলে সেগুলো text হয়ে যায়। `json.loads` JSON text parse করে, তৈরি করে না। S3 call আগেই সফল হয়েছে, তাই সমস্যা permission-এ নয়, আর তালিকা ছোট হলেও তাতে সময়ের মান থাকবে।

## Question 13

Group কোনো principal নয়, তাই resource-based policy-তে তার নাম দেওয়া যায় না। Group-এর সঙ্গে identity-based policy যুক্ত করলে তা সব সদস্যের জন্য কাজ করে, আর একই account-এ ওই allow-ই যথেষ্ট। Bucket policy-র statement-এ principal থাকতেই হয়, তাই অংশটি বাদ দিলেও policy অবৈধ থাকে। Trust policy role-এর জিনিস, group-এর নয়। Action বদলালে principal-এর সমস্যা ঠিক হয় না।

## Question 14

DynamoDB-র low-level client চায় প্রতিটি মান এমন dictionary হোক, যাতে type-এর নাম আছে, যেমন string-এর জন্য `S`। কিছু পাঠানোর আগেই boto3 এটি যাচাই করে, তাই permission না থাকা এর কারণ হতে পারে না। Item-কে dictionary-ই থাকতে হবে, তাই পুরোটাকে string বানালেও ব্যর্থ হবে। একই ভুল call প্রতিবার retry-তেও ব্যর্থ হয়।

## Question 15

দুই environment-এ শুধু path আলাদা, আর `GetParametersByPath` তার নিচে যা আছে সবই ফেরত দেয়, পরে যোগ করা setting-ও। আলাদা build করলে production-এ এমন কিছু চলে, যা test করা হয়নি। নামের নির্দিষ্ট তালিকা রাখলে প্রতিটি নতুন setting-এর জন্য তা বদলাতে হয়। Setting code-এ রাখলে মান বদলালেই code বদলাতে হয়।

## Question 16

একই account-এ identity-based policy বা resource-based policy, যেকোনো একটির allow যথেষ্ট, যদি কোনো কিছু request-টিকে deny না করে। দুই দিকেই allow লাগে শুধু ভিন্ন account-এর ক্ষেত্রে। Request sign করা credentials-এর ওপর নির্ভর করে, policy-র ওপর নয়। S3 identity-based policy-ও যাচাই করে, আর সেখানে deny থাকলে এই request আটকে যেত।

## Question 17

আগের response-এর token না দিলে প্রতিটি call আবার প্রথম page-ই চায়, আর সেই page সব সময়ই truncated। `NextContinuationToken` দিলে পরের page-এ যাওয়া যায়, যতক্ষণ না `IsTruncated` false হয়। একটি response-এ সর্বোচ্চ 1,000টি key থাকে, তাই বড় `MaxKeys` দিয়ে লাভ নেই। Prefix key-র নাম দিয়ে filter করে, আর `FetchOwner` শুধু owner-এর তথ্য যোগ করে।

## Question 18

`AssumeRole` call করতে CLI-র credentials লাগে, আর কোন profile থেকে তা নিতে হবে সেটি `source_profile` বলে দেয়। Output format শুধু ফলাফল কীভাবে দেখানো হবে তা ঠিক করে। Session name session-এর একটি label, আর duration ঠিক করে তা কতক্ষণ চলবে; কোনোটিই call-এর জন্য credentials দেয় না।

## Question 19

`WithDecryption` না দিলে Parameter Store `SecureString`-এর মান encrypted অবস্থায় ফেরত দেয়। Flag-টি দিলে KMS key ব্যবহার করে plaintext ফেরত দেয়। `String` parameter দিয়ে কাজ হতো, কিন্তু তাতে password encrypt না করেই রাখা হয়। Base64 decode করলে কিছু decrypt হয় না। `GetParameterHistory` পুরোনো version-এর তালিকা দেয়, আর তাতেও একই decryption flag আছে।

## Question 20

AppConfig validator দিয়ে configuration যাচাই করে, deployment strategy দিয়ে ধীরে ধীরে ছড়ায়, আর যুক্ত করা alarm বাজলে আগের অবস্থায় ফিরিয়ে নেয়। সাধারণ parameter বদলালে সব reader-এর জন্য একসঙ্গে বদলে যায়, তাই ধীরে ছড়ানো ও ফেরানোর ব্যবস্থা team-কে বানাতে হতো। Environment variable সাধারণত শুরুতেই পড়া হয়, তাই বদলালে restart বা আবার deploy লাগে। S3 versioning পুরোনো copy রাখে, কিন্তু কিছু যাচাই করে না বা ফিরিয়ে নেয় না।

## Question 21

SDK নিজের সঙ্গে আসা API বিবরণের সঙ্গে parameter মিলিয়ে দেখে, তাই পুরোনো version নতুন parameter চেনে না। boto3 ও botocore update করলে সমস্যা মেটে। Error-টি local-ভাবে আসে, IAM বা service কোনো request দেখার আগেই, তাই permission বা আকারের সীমার প্রশ্ন আসে না। বার্তায় আপত্তি parameter নিয়ে; operation-টি ঠিকই পাওয়া গেছে।

## Question 22

SDK প্রথম যে credentials পায় সেখানেই থামে, আর environment variable আসে container credentials-এর আগে, যেখান থেকে task role পাওয়া যায়। Variable-গুলো না থাকলে application role ব্যবহার করে। Key-গুলো image-এ রাখা ছিল, তাই ধরে নিতে হবে সেগুলো ফাঁস হয়েছে। Role ARN যোগ করলেও key-গুলোই প্রথমে থাকে। Permission সমান করলে দীর্ঘমেয়াদি key-র ব্যবহার চলতেই থাকে, আর `ENV` line কোথায় আছে তাতে চূড়ান্ত environment বদলায় না।

## Question 23

Connect timeout ঠিক করে connection খুলতে client কতক্ষণ অপেক্ষা করবে, তাই কম মান দিলে network path নষ্ট থাকলে দ্রুত ধরা পড়ে। Read timeout হলো response-এর জন্য অপেক্ষার সীমা, তাই তা 80 সেকেন্ডের বেশি হতে হবে। দুটিই বেশি হলে নষ্ট path ধরতে দেরি হয়। Read timeout 3 সেকেন্ড হলে ধীর কিন্তু ঠিকঠাক চলা প্রতিটি call-ও বাতিল হয়ে যায়।

## Question 24

`Invoke` operation-এর জন্য `lambda:InvokeFunction` লাগে, আর `PutItem`-এর জন্য `dynamodb:PutItem`। Condition একই put request-এর অংশ, তাই `dynamodb:GetItem` লাগে না। `dynamodb:ConditionCheckItem` হলো transaction-এর ভেতরের condition check-এর জন্য। `lambda:GetFunction` function সম্পর্কে তথ্য পড়ে, আর এখানে তার ব্যবহার নেই।

## Question 25

Response হারিয়ে গেলেই প্রথম request ব্যর্থ হয়েছে, এমন নয়। তাই একই request আবার এলে তা চেনার উপায় API-র থাকতে হবে। প্রতিবার একই token পাঠালে API প্রথম ফলাফলটিই ফেরত দিতে পারে, দ্বিতীয় order তৈরি করে না। Backoff ও jitter শুধু retry কখন পাঠানো হবে তা বদলায়। Retry বন্ধ করলে retry চালু রাখার শর্ত ভাঙে, আর ব্যবহারকারী নিজেই আবার order দিতে পারেন।

## Question 26

ভিন্ন account-এর ক্ষেত্রে দুই দিকেই allow লাগে, আর এখন আছে শুধু bucket-এর দিকে। Role-এর নিজের account-এ identity-based allow যোগ করলে জোড়াটি পূর্ণ হয়। Bucket policy-তে পুরো account-এর নাম দিলেও role-এর নিজের দিকে কোনো allow থাকে না। Trust policy ঠিক করে কে role assume করতে পারবে, role কী পড়তে পারবে তা নয়। Boundary সর্বোচ্চ সীমা ঠিক করে, কখনো access দেয় না।

## Question 27

`AssumeRoleWithWebIdentity` OpenID Connect token-এর বদলে role-এর সাময়িক credentials দেয়, আর এটি call করতে কোনো AWS credentials লাগে না। `GetSessionToken` call করতে IAM user-এর দীর্ঘমেয়াদি key লাগে। `AssumeRoleWithSAML` SAML assertion চায়, যা অন্য format। `GetCallerIdentity` শুধু জানায় কোন identity ব্যবহার হচ্ছে।

## Question 28

`AWS_MAX_ATTEMPTS` প্রথমটিসহ প্রতিটি চেষ্টাই গোনে, তাই একটি SDK call সর্বোচ্চ 4টি request পাঠায়। Application সেই call 3 বার করে, তাই 3 x 4 = 12। 4 হলো শুধু একটি SDK call-এর হিসাব, আর 7 আসে গুণের বদলে যোগ করলে। 15 আসে 4-কে প্রথম request-এর পরের retry ধরে নিলে। এ কারণেই বিনা কারণে একটি retry loop-এর ভেতরে আরেকটি রাখা উচিত নয়।

## Question 29

Trust policy call-টি allow করে শুধু তখনই, যখন সঙ্গে মিলে যাওয়া external ID থাকে, আর তা পাঠাতে হয় `ExternalId` parameter-এ। Session name শুধু একটি label, `sts:ExternalId`-এর সঙ্গে তা মেলানো হয় না। IAM user-এর access key দিলে দীর্ঘমেয়াদি credentials তৃতীয় পক্ষের হাতে চলে যায়। Condition সরালে call সফল হতো, কিন্তু confused deputy সমস্যার বিরুদ্ধে সুরক্ষা চলে যেত।

## Question 30

একটি role দিয়ে আরেকটি role assume করাকে role chaining বলে, আর তাতে role-এর নিজের সর্বোচ্চ সীমা যা-ই হোক, প্রতিটি session সর্বোচ্চ এক ঘণ্টার হয়। তাই application-কে এক ঘণ্টা বা তার কম চাইতে হবে এবং job চলার সময় credentials নবায়ন করতে হবে। Role-এর সর্বোচ্চ সীমা 12 ঘণ্টার বেশি করা যায় না, আর পুরো 12 ঘণ্টা চাইলে একই সীমা ভাঙে। `GetSessionToken` IAM user-এর জন্য, এটি role session বাড়াতে পারে না।
