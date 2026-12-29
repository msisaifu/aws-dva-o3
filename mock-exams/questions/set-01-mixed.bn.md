# Mock Exam 01: Mixed Domains

Bangla explanations for `set-01-mixed.md`. The questions stay in English, like the real exam.

## Question 1

Event source mapping-এ `ReportBatchItemFailures` চালু থাকলে function `batchItemFailures` ফেরত দেয়, আর শুধু সেই message-গুলোই আবার queue-এ দৃশ্যমান হয়। Reserved concurrency একসঙ্গে কতগুলো execution চলবে তা সীমিত করে, কিন্তু batch ব্যর্থ হওয়ার ধরন বদলায় না। Asynchronous destination এখানে প্রযোজ্য নয়, কারণ event source mapping function-টিকে synchronous-ভাবে invoke করে। Visibility timeout বাড়ালে সময়ের আগে আবার delivery হওয়া ঠেকানো যায়, কিন্তু পুরো batch তখনও একসঙ্গেই ব্যর্থ হয়।

## Question 2

এটি optimistic locking: পড়ার সময় যে version ছিল, সংরক্ষিত version তার সঙ্গে মিললেই কেবল update সফল হয়; না মিললে DynamoDB `ConditionalCheckFailedException` ফেরত দেয়। Strongly consistent read করলেও read আর write-এর মাঝে একটা ফাঁক থেকে যায়। Stream দিয়ে পরিবর্তন ফিরিয়ে নেওয়ার কাজটা হয় overwrite গৃহীত হয়ে যাওয়ার পরে। `BatchWriteItem` condition expression সমর্থন করে না।

## Question 3

এক RCU দিয়ে সর্বোচ্চ 4 KB আকারের একটি item প্রতি সেকেন্ডে একবার strongly consistent read করা যায়। 6 KB-র item-কে 8 KB ধরা হয়, অর্থাৎ 2 RCU; তাই 80 x 2 = 160। একই item eventually consistent read করলে লাগত 80। 6-কে 4 দিয়ে ভাগ করে উপরের দিকে round না করলে 120 আসে। 320 হলো transactional read-এর হিসাব।

## Question 4

EventBridge-এর event pattern event-এর ভেতরের সংখ্যাও মেলাতে পারে, তাই আলাদা code ছাড়াই rule নিজে filter করে। Queue আর Lambda-র পদ্ধতি দুটিও কাজ করে, কিন্তু তাতে বাড়তি code লাগে এবং অপ্রয়োজনীয় event-ও process করতে হয়। নতুন SNS topic-এ publish করতে হলে order service বদলাতে হবে।

## Question 5

Lambda proxy integration-কে নির্দিষ্ট কাঠামোয় response ফেরত দিতে হয়, যার মধ্যে `statusCode` এবং string আকারের `body` থাকে। Function কোনো error ছাড়াই শেষ হলেও response-এর format ভুল হলে 502 আসে। Quota বা throttling limit পেরোলে 429 আসে, আর resource policy বাধা দিলে 403 আসে।

## Question 6

`Converse` API সমর্থন করে এমন সব Bedrock model-এর জন্য request ও response-এর format একই থাকে, তাই model বদলাতে মূলত model ID বদলালেই চলে। Layer-এ model ভরা বা EC2-তে host করা managed model নয়, আর দুটিতেই পরিচালনার কাজ বাড়ে। `ListFoundationModels` শুধু model-গুলোর তথ্য দেয়, inference চালায় না।

## Question 7

প্রযোজ্য যেকোনো policy-তে explicit deny থাকলে সেটিই সব সময় জেতে। Policy মূল্যায়নের ক্রমের কারণে identity-based allow সেটিকে বাতিল করতে পারে না। একই account-এ থাকলে যেকোনো একটি policy-র allow যথেষ্ট হতে পারে, তবে শুধু তখনই, যখন কোনো কিছু request-টিকে deny করছে না। S3 identity-based policy আর bucket policy একসঙ্গে মূল্যায়ন করে, কোনোটিই উপেক্ষা করে না।

## Question 8

User pool ব্যবহারকারীর পরিচয় যাচাই করে JWT দেয়। Identity pool সেই token-এর বদলে সাময়িক AWS credentials দেয়। দুটিকে উল্টে দিলে একটির কাজ অন্যটির ঘাড়ে পড়ে। IAM user-এর key ফেরত দিলে দীর্ঘমেয়াদি credentials ফাঁস হয়। S3-র request AWS credentials দিয়ে sign করতে হয়, তাই S3 সরাসরি ID token গ্রহণ করে না।

## Question 9

এটি envelope encryption: plaintext data key দিয়ে local-ভাবে encrypt করুন, তারপর সেটি মুছে ফেলুন, আর file-এর সঙ্গে শুধু encrypted copy রাখুন। Symmetric key-র ক্ষেত্রে `Encrypt` API সর্বোচ্চ 4,096 byte নেয়। File-এর পাশে plaintext data key রাখলে encryption-এর কোনো মানে থাকে না। Symmetric KMS key-র key material KMS থেকে export করা যায় না।

## Question 10

Amazon RDS-এর credentials rotate করার সুবিধা Secrets Manager-এ তৈরিই থাকে। Parameter Store `SecureString`-এর মান encrypt করে, কিন্তু নিজে থেকে rotate করতে পারে না। AppConfig তৈরি হয়েছে application configuration আর feature flag deploy করার জন্য। Encrypted environment variable ব্যবহার করলে মান rotate করা ও function update করার জন্য আলাদা ব্যবস্থা বানাতে হবে।

## Question 11

Tool ব্যবহারে least privilege মানলে কেউ agent-কে বিভ্রান্ত করলেও সেটি বেশি দূর পৌঁছাতে পারে না, আর মানুষের অনুমোদন লাগলে সংবেদনশীল কাজ নিজে থেকে সম্পন্ন হয় না। Temperature শুধু output কতটা বৈচিত্র্যময় হবে তা ঠিক করে; এটি নিরাপত্তার ব্যবস্থা নয়। সবার ব্যবহারের জায়গায় পুরো prompt log করলে নতুন করে data ফাঁসের ঝুঁকি তৈরি হয়। Injection দিয়ে system prompt-এর নির্দেশও এড়ানো যায়, তাই সীমা আরোপের জন্য এর ওপর ভরসা করা যায় না।

## Question 12

Canary deployment দুই ধাপে traffic সরায়: এখানে প্রথমে 10%, আর পাঁচ মিনিট পরে বাকি 90%। Linear configuration প্রতিটি বিরতিতে 10% করে বাড়াতে থাকে। All-at-once সব traffic সঙ্গে সঙ্গে সরিয়ে দেয়।

## Question 13

`pre_build`-এর কোনো command ব্যর্থ হলে CodeBuild `build` phase চালায় না। `post_build` আসে `build`-এর পরে, তাই ততক্ষণে packaging-এর চেষ্টা হয়ে গেছে। `artifacts` ও `cache` section-এ কোন file upload বা পুনর্ব্যবহার হবে তা লেখা থাকে; এগুলো test command চালায় না।

## Question 14

Container-এর ভেতরের application code task role ব্যবহার করে। Task execution role ব্যবহার করে ECS agent, image pull করা ও log পাঠানোর মতো কাজে, আর সেগুলো এখানে ঠিকমতোই চলছে। Service-linked role দিয়ে ECS আপনার হয়ে resource পরিচালনা করে। Security group-এর সমস্যা হলে সাধারণত timeout হতো, `AccessDenied` নয়।

## Question 15

Change set প্রস্তাবিত পরিবর্তনগুলোর তালিকা দেয় এবং কিছু প্রয়োগ করার আগেই দেখায় প্রতিটি resource replace হবে কি না। Drift detection চালু resource-গুলোকে বর্তমান template-এর সঙ্গে তুলনা করে। `validate-template` শুধু template-এর syntax পরীক্ষা করে। Termination protection stack মুছে ফেলা ঠেকায়, কিন্তু update সম্পর্কে কিছু জানায় না।

## Question 16

`sam local start-api` একটি local HTTP server চালায়, যা API-র route-গুলোকে function-এর সঙ্গে যুক্ত করে। `sam local invoke` একটি event দিয়ে function একবার চালায়, কোনো HTTP endpoint দেয় না। `sam validate` template পরীক্ষা করে। `sam deploy --guided` application-টি AWS-এ deploy করে।

## Question 17

Annotation হলো key-value pair, যা X-Ray index করে রাখে, তাই filter expression দিয়ে খোঁজা যায়। Metadata trace-এর সঙ্গে সংরক্ষিত থাকে, কিন্তু index হয় না। Sampling rule ঠিক করে কোন request record হবে। Segment-এর নাম service-কে চিহ্নিত করে, তাই সেখানে customer tier বসালে service map বিকৃত হবে।

## Question 18

Provisioned concurrency execution environment আগে থেকেই প্রস্তুত রাখে, আর জানা ব্যস্ত সময়ের জন্য Application Auto Scaling দিয়ে সেটির সময়সূচি ঠিক করা যায়। Reserved concurrency কিছু capacity আলাদা রাখে এবং তার সর্বোচ্চ সীমা বেঁধে দেয়, কিন্তু আগে থেকে কিছু চালু রাখে না। Timeout বাড়ালে চালু হওয়ার সময় কমে না। Asynchronous invocation দেরিটা শুধু আড়াল করে, কারণ তখন function-এর ফল আর ব্যবহারকারীর কাছে ফেরত যায় না।

## Question 19

এক দিনের সব write একই partition key value-তে যায়, ফলে hot partition তৈরি হয়। অনেক ভিন্ন মানের (high-cardinality) key চাপটা ছড়িয়ে দেয়। Consistent read শুধু read-এ প্রভাব ফেলে, write-এ নয়। DAX read দ্রুত করে, কিন্তু write তখনও একই partition-এ যায়। Scan করলে আরও বেশি read capacity খরচ হবে, আর write-এর ধরন একই থাকবে।

## Question 20

Standard queue প্রতিটি message অন্তত একবার deliver করে, তাই consumer-কে idempotent হতে হবে; conditional write দিয়ে বোঝা যায় কোনো order আগেই process হয়েছে কি না। Process করতে যত সময় লাগে, visibility timeout তার চেয়ে বেশি হলে কাজ চলার মাঝে message আবার দৃশ্যমান হয় না। Long polling খালি response কমায়। Retention period কমালে order হারানোর ঝুঁকি থাকে। Maximum receive count বাড়ালে retry কমে না, বরং বাড়ে।
