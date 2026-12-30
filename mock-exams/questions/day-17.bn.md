# Day 17: CodeCommit alternatives, CodeBuild and artifact management

Bangla explanations for `day-17.md`. The questions stay in English, like the real exam.

## Question 1

CodeBuild প্রতিটি build-এর জন্য নতুন container চালু করে এবং build-এর সময় অনুযায়ী খরচ নেয়। CodeArtifact package রাখে, CodeDeploy তৈরি package release করে, আর CodeConnections বাইরের Git provider-এর সঙ্গে pipeline যুক্ত করে। এই তিনটির কোনোটিই build command চালায় না।

## Question 2

অন্য code যেসব package-এর ওপর নির্ভর করে, যেমন Maven বা npm package, সেগুলোর জন্য CodeArtifact, আর container image-এর জন্য Amazon ECR। দুটির জায়গা অদলবদল করলে চলে না। CodeConnections কোনো file রাখে না, শুধু Git provider-এর সঙ্গে যুক্ত করে; package করা template থাকে Amazon S3-তে।

## Question 3

CodeCommit Git repository রাখে এবং access-এর জন্য IAM ব্যবহার করে, আর নভেম্বর 2025 থেকে নতুন customer-রা আবার এটি ব্যবহার করতে পারেন। CodeArtifact package রাখে, Git history নয়। CodeConnections বাইরের provider-এর সঙ্গে যুক্ত করে, যা company চায় না, আর versioning চালু bucket object-এর কপি রাখে, কিন্তু সেটি Git repository নয়।

## Question 4

CodeConnections-এ একজন মানুষ একবার GitHub-এর সংযোগ অনুমোদন করেন, আর pipeline-এ কোনো token জমা থাকে না। Secrets Manager-এ রাখলেও সেটি জমা রাখা personal token-ই। Repository-তে access key রাখা মানে দীর্ঘমেয়াদি credential, আর তাতে AWS GitHub-এ ঢুকতে পারে না; queue-ও pipeline-এর source নয়।

## Question 5

Pipeline-এর source bucket-এ versioning চালু থাকতে হয়, যাতে প্রতিটি execution object-এর একটি নির্দিষ্ট version ব্যবহার করে। Object Lock মুছে ফেলা ঠেকায়, website hosting browser-এ page দেয়, আর replication অন্য Region-এ object copy করে। Source-এর জন্য এগুলোর কোনোটিই বাধ্যতামূলক নয়।

## Question 6

একটি Region-এ account-এর সব function একই concurrency ভাগ করে নেয়, আর reserved concurrency একটি function সর্বোচ্চ কতটা নিতে পারবে তাও বেঁধে দেয়। Ephemeral storage-এ সাময়িক file থাকে, আর layer code ভাগ করে। Timeout বাড়ালে কোনো concurrency খালি হয় না।

## Question 7

Default হিসেবে CodeBuild source-এর root-এ `buildspec.yml` খোঁজে। অন্য জায়গায় রাখলে project-এ সেটি বলে দিতে হয়। `appspec.yml` CodeDeploy-এর file। যে file পাওয়াই যাচ্ছে না, `artifacts` section তো তারই ভেতরে, আর cache দিলে CodeBuild-এর খোঁজার জায়গা বদলায় না।

## Question 8

মানটির গঠন হলো secret-এর নাম, তারপর JSON key; তাই CodeBuild `test/db` secret থেকে `password` field-টি পড়ে। Version stage এই reference-এর আরও পরের অংশে বসে। Command-গুলোর জন্য variable হলো বাঁ দিকের `DB_PASSWORD`। KMS key secret-এর নিজের একটি setting।

## Question 9

`CODEBUILD_RESOLVED_SOURCE_VERSION`-এ commit ID থাকে। `CODEBUILD_BUILD_NUMBER` শুধু project-এর build গোনে, আর `CODEBUILD_BUILD_SUCCEEDING` জানায় build এখন পর্যন্ত সফল কি না। `AWS_DEFAULT_REGION`-এ থাকে Region।

## Question 10

`AllowedValues` থাকলে অন্য কোনো মান দিলে CloudFormation শুরুতেই তা ফিরিয়ে দেয়। `Default` কাজে লাগে শুধু মান না দিলে, তাই ভুল মান তখনও গৃহীত হতো। `NoEcho` console-এ মান লুকায়, আর `Description` শুধু লেখা, এটি কিছু বাধ্য করে না।

## Question 11

একবার build করলে artifact একটিই হয়, তাই যা পরীক্ষা করা হয়েছে production ঠিক তা-ই পায়, আর setting আসে বাইরে থেকে, যেমন Parameter Store। আবার test চালালেও পার্থক্যটি চোখ এড়াতে পারে, আর artifact দুটিই থেকে যায়। Cache গতির জন্য, একই version-এর নিশ্চয়তা দেয় না, আর উল্টো ক্রমেও সমস্যা একই।

## Question 12

Security group stateful: এক দিকে connection allow করা হলে তার reply-ও allow হয়, অন্য দিকের rule যা-ই হোক। Function connection খোলে, তাই `sg-function`-এর outbound rule আর `sg-database`-এর inbound rule-ই যথেষ্ট। সাময়িক port-এর rule লাগে custom network ACL-এ, যা stateless। Group-এ আরও rule দিলে শুধু এমন নতুন connection allow হতো, যা কারও দরকার নেই।

## Question 13

`finally`-এর command phase-এর শেষে চলে, phase সফল হোক বা না হোক। `artifacts` section শুধু file-এর তালিকা, কোনো command চালায় না। `install` phase-এ database তখনও তৈরি হয়নি, আর `pytest`-এর আগে মুছলে test-গুলো database-ই পেত না।

## Question 14

FIFO queue একই deduplication ID 5 মিনিট পর্যন্ত চিনতে পারে। এরপর message-টি নতুন বলে ধরা হয়, তাই consumer-কে idempotent হতে হবে। একই `MessageGroupId` ক্রম ঠিক রাখে, duplicate তৈরি করে না। Deduplication dead-letter queue-এর ওপর নির্ভর করে না, আর visibility timeout receive করা একটি message-এর বিষয়, দ্বিতীয় message-এর নয়।

## Question 15

`install` বা `pre_build` ব্যর্থ হলে build সেখানেই শেষ, তাই পরের কোনো phase চলে না। `build` phase ব্যর্থ হলে ব্যাপারটি আলাদা: তখনও `post_build` চলে। যে notification সবসময় পৌঁছাতে হবে, তার জন্য অন্য জায়গা লাগে, যেমন প্রতিটি phase-এ একটি `finally` block।

## Question 16

Image যিনি pull করতে পারেন, তিনি ভেতরের সবকিছু পড়তে পারেন; তাই password image থেকে সরিয়ে বদলে ফেলতে হবে। Registry encrypt করলেও যাঁর pull করার অনুমতি আছে তাঁর কাছে তা বাধা নয়। পরের layer-এ মুছলেও file আগের layer-এ থেকে যায়, আর `ENV`-এর মান image-এর configuration-এ দেখা যায়।

## Question 17

Message-এ CodeBuild service role-এর নাম আছে; build-এর জন্য secret পড়ে এই role-ই, তাই এই একটি secret-এর জন্য action-টি এই role-এরই লাগবে। সব secret-এর অনুমতি দরকারের চেয়ে বেশি। Build-এর ভেতরে developer-এর নিজের permission ব্যবহার হয় না, আর সাধারণ variable হিসেবে রাখলে source যিনি পড়েন তিনিই password দেখতেন।

## Question 18

Command-টি যে token নেয়, default হিসেবে তার মেয়াদ 12 ঘণ্টা, তাই পরদিন সকালে সেটি শেষ হয়ে গেছে। Repository ঠিকই আছে। External connection repository-কে public registry-র সঙ্গে যুক্ত করে, আর npmjs-এর token দিয়ে CodeArtifact-এ ঢোকা যায় না।

## Question 19

Mobile app-এর মতো public client কোনো secret গোপন রাখতে পারে না, আর PKCE secret ছাড়াই sign-in সুরক্ষিত রাখে। Base64 যে কেউ উল্টে পড়তে পারে। Token-এর মেয়াদ কমালে প্রকাশ হয়ে যাওয়া secret রক্ষা পায় না, আর identity pool AWS credential দেয়, user-কে sign in করায় না।

## Question 20

`build` phase ব্যর্থ হলেও CodeBuild artifact upload করার চেষ্টা করে, তাই test পাস করার আগে package তৈরি হওয়া চলবে না। `pre_build`-এ নিলে file আরও আগে তৈরি হতো। File-এ section-এর ক্রমের কোনো অর্থ নেই, আর `artifacts`-এ কোনো যাচাই লেখা যায় না।

## Question 21

Private test event শুধু যিনি তৈরি করেছেন তিনিই দেখেন, আর shareable হলে account-এ access আছে এমন সবাই দেখেন। Version-এ code আর configuration থাকে, test event নয়। Environment variable হলো code-এর setting, আর execution role function-এর জন্য, মানুষের জন্য নয়।

## Question 22

Test-গুলো `results`-এ লেখে, কিন্তু report section `reports`-এ খোঁজে। JUnit XML সমর্থিত format। `reports` সবচেয়ে উপরের স্তরের আলাদা একটি section, আর `artifacts`-এ না লিখলেও report সংগ্রহ হয়।

## Question 23

Termination protection চালু থাকলে stack মুছে ফেলার request ব্যর্থ হয়। `DeletionPolicy: Retain` resource-গুলো রেখে দেয়, কিন্তু stack ঠিকই মুছে যায়। Stack policy দেখা হয় update-এর সময়, মোছার সময় নয়, আর drift detection শুধু হাতে করা পরিবর্তন জানায়।

## Question 24

CodeArtifact আগে `web`-এ খোঁজে, তারপর তার upstream `company`-তে, আর শেষে external connection দিয়ে public registry-তে। External connection public registry-তে যায়, অন্য repository-তে নয়। npmjs-এর upstream হিসেবে private repository দেওয়া যায় না, আর package copy করা বাড়তি কাজ, যা দ্রুত পুরোনো হয়ে যায়।

## Question 25

প্রতিটি Query-তে partition key-র উপর equality condition লাগে, sort key-র condition শুধু তার সঙ্গে যোগ করা যায়। `orderDate`-কে `FilterExpression`-এ সরালে Query-তে কোনো key condition-ই থাকে না। `ScanIndexForward` ফলাফলের ক্রম বদলায়। `begins_with` sort key-তে কাজ করে, কিন্তু `customerId`-র মতো partition key-তে নয়।

## Question 26

Docker layer mode build machine-এ image layer রেখে দেয়, আর পরপর দ্রুত build হলে এটি কাজে লাগে। Source mode রাখে Git data। pip folder বা report-এর cache অন্য file রাখে, তাই image layer প্রতিবারই নতুন করে build হতো।

## Question 27

এই condition সব repository-ই মেনে নেয়, তাই এটি team-এর নিজের repository-তে সীমিত করতে হবে, যেমন `repo:example/orders:*`। OpenID Connect-এ কোনো access key জমা রাখতে হয় না। Web identity-র জন্য `sts:AssumeRoleWithWebIdentity`-ই সঠিক action, আর `StringLike`-এ wildcard চলে।

## Question 28

CodeBuild secret-এর শুধু হুবহু মানটিই লুকায়, তাই encode করা রূপ পড়া যায়। Command-টি সরাতে হবে, আর token বদলাতে হবে, কারণ অন্যরা হয়তো সেটি দেখেছেন। Parameter Store ব্যবহার করলেও log-এ একই সীমাবদ্ধতা। Privileged mode image build করার জন্য, আর timeout কিছু লুকায় না।

## Question 29

Build এই role দিয়েই log লেখে আর artifact upload করে, অথচ policy শুধু পড়ার অনুমতি দেয়। `iam:PassRole` লাগে তাঁর, যিনি project-এ role যুক্ত করেন, আর `codebuild:StartBuild` তাঁর, যিনি build শুরু করেন। Build শুধু parameter পড়ে, তাই `ssm:PutParameter` দরকারের চেয়ে বেশি হতো।

## Question 30

Buildspec যিনি বদলাতে পারেন, role-এর সব ক্ষমতা তিনি ব্যবহার করতে পারেন; তাই অবিশ্বস্ত code-এর জন্য ন্যূনতম permission-এর আলাদা role লাগে। Buildspec-এ নিয়ম লিখে লাভ নেই, কারণ pull request তা বদলে দিতে পারে। Role-টি Parameter Store-ও পড়তে পারত, আর timeout কমালেও অপব্যবহারের যথেষ্ট সময় থাকে।
