# Day 11: Secrets, sensitive data and logging

Bangla explanations for `day-11.md`. The questions stay in English, like the real exam.

## Question 1

`GetParametersByPath` hierarchy-র একটি পুরো শাখা পড়ে, আর IAM policy দিয়ে কোনো role-কে সেই শাখাতেই সীমিত রাখা যায়। প্রতিটি setting-এর জন্য `GetParameter` call করলে প্রায় 30টি call লাগে, নামের তালিকাও রাখতে হয়। `DescribeParameters` parameter-এর তথ্য দেয়, মান দেয় না। `GetSecretValue` Secrets Manager-এর operation, আর একবারে একটি secret পড়ে।

## Question 2

Caller decryption না চাইলে Parameter Store `SecureString`-এর ciphertext-ই ফেরত দেয়। Base64 decode করলে শুধু encrypted byte পাওয়া যায়। Advanced tier-এ বড় মান রাখা যায়, কিন্তু মান কীভাবে ফেরত আসে তা বদলায় না। `kms:Encrypt` লেখার জন্য; নিজের key দিয়ে পড়তে লাগে `kms:Decrypt`।

## Question 3

Event history-তে শুধু 90 দিনের তথ্য থাকে, আর trail কোম্পানির ইচ্ছামতো সময় পর্যন্ত event S3-তে রাখে। Event history-র মেয়াদ বদলানো যায় না। Application log দেখায় application কী করেছে, AWS API কে call করেছে তা নয়। Stream item-এর পরিবর্তন 24 ঘণ্টা রাখে, আর table কে মুছেছে তা লেখে না।

## Question 4

ছোট `--page-size` দিলে প্রতিটি API call-এ কম item চাওয়া হয়, তবু CLI পুরো তালিকাই দেয়। `--no-paginate` শুধু প্রথম page দেয়। `--max-items` output কেটে দেয়, তাই তালিকা অসম্পূর্ণ থাকে। `--starting-token` আগের কোনো command-এর token থেকে শুরু করে, আর object key তেমন token নয়।

## Question 5

Application চালু হওয়ার সময় password আনলে সেটি image-এ থাকে না, আর নতুন build ছাড়াই নতুন password কাজ করে। Encrypted snapshot-এও file-টি থেকেই যায়, আর যারা image চালু করতে পারে সবাই সেটি পায়। Build-এর সময় file মুছে ফেললে application-এর কাছে কোনো password-ই থাকে না। File permission-এ কাজ হয় না, কারণ যে instance চালু করে সে root হতে পারে।

## Question 6

`/tmp` directory-তে default হিসেবে 512 MB থাকে, আর ephemeral storage 10,240 MB পর্যন্ত বাড়ানো যায়। Memory আলাদা setting, সেটি বাড়ালে disk বড় হয় না। Layer-এ থাকে publish করার সময় ঠিক করা library ও file, download করা কিছু নয়। Timeout বাড়ালে function শুধু একই error-এর আগে বেশি অপেক্ষা করবে।

## Question 7

Dynamic reference থাকলে CloudFormation deployment-এর সময় Secrets Manager থেকে মানটি পড়ে, তাই template-এ শুধু secret-এর নাম থাকে। Default মানসহ parameter দিলে password template-এ চলে আসে। `!GetAtt` একই template-এর resource-এর attribute পড়ে, secret-এর ভেতরের মান নয়। `ssm` reference Parameter Store থেকে সাধারণ parameter পড়ে, এই secret সেখানে নেই।

## Question 8

AWS request ID একটি মাত্র invocation-এর জন্য, তাই পুরো workflow-র নিজস্ব একটি ID দরকার, যা message-এর সঙ্গে যায়। একই log group-এ রাখলে লাইনগুলো এক জায়গায় আসে, কিন্তু তাদের মধ্যে কোনো যোগসূত্র থাকে না। পুরো event log করলে ব্যক্তিগত তথ্য ফাঁস হতে পারে, আর খোঁজার মতো কোনো অভিন্ন field-ও পাওয়া যায় না। প্রথম function চলার সময় দ্বিতীয় function-এর request ID তৈরিই হয়নি।

## Question 9

Log group default হিসেবে অনির্দিষ্টকাল data রাখে, তাই প্রতিদিন 3 GB করে 400 দিনে 1,200 GB হয়। Retention 14 দিন হলে থাকে প্রায় 14 x 3 = 42 GB। 270 GB ধরে নেয় default 90 দিন, যা আসলে CloudTrail event history-র মেয়াদ। 1,158 GB ও 228 GB-তে 14 দিনের log রাখার বদলে বাদ দেওয়া হয়েছে।

## Question 10

Function invoke করতে API Gateway-র permission লাগে, আর সেটি থাকে function-এর resource-based policy-তে। Execution role ঠিক করে function চালু হওয়ার পর কী করতে পারবে। Response-এর format ভুল হলে 502 আসত, আর function log-ও লিখত। Timeout হলে 504 আসত, permission-এর বার্তা নয়।

## Question 11

`.gitignore`-এ নাম থাকলে Git `.env` file তুলে নেয় না, আর অন্য পথে code-এ ঢোকা secret ধরে secret scanning। Encryption at rest commit ঠেকায় না, আর repository-তে যাদের access আছে তারা plain text-ই পড়ে। পরে file মুছলেও history-তে থেকে যায়। CloudTrail AWS API call লিখে রাখে, কিছু ঠেকায় না।

## Question 12

TTL সংখ্যাটিকে সেকেন্ডে Unix time হিসেবে পড়ে, তাই মিলিসেকেন্ডের মান মানে আজ থেকে হাজার হাজার বছর পরের তারিখ। TTL attribute item-এর যেকোনো attribute হতে পারে, key হওয়া জরুরি নয়। এটি Number হতে হয়, তাই string দিলে কাজ হতো না। Stream মুছে ফেলার ঘটনা ধরে রাখতে পারে, কিন্তু TTL-এর জন্য stream লাগে না।

## Question 13

পরিচয়টি `ReportReader` role-এর একটি session, আর error code বলছে `DeleteTable` call deny হয়েছে; তাই table এখনো আছে। ARN-এর শেষ অংশ `nightly-job` হলো session-এর নাম, IAM user নয়। CloudTrail ব্যর্থ call-ও লেখে, তাই record থাকা মানেই কাজটি হয়েছে, তা নয়। Role assume করা সফল হয়েছিল, কারণ call-টি role-এর credentials দিয়েই করা।

## Question 14

JSON log format-এ Lambda application log CloudWatch Logs-এ পাঠানোর আগেই level অনুযায়ী filter করে, আর level-টি function-এর একটি setting। Metric filter মিলে যাওয়া লাইন গোনে, কিন্তু সব লাইনই জমা থাকে। Retention কমালে error-ও মুছে যায়, আর ingest হওয়া লাইন কমে না। Data protection policy সংবেদনশীল মান লুকায়, লাইন সরায় না।

## Question 15

HTML-এর জন্য encode করলে browser অক্ষরগুলো চালানোর বদলে লেখা হিসেবে দেখায়, আর review-এর বিষয়বস্তু ঠিক থাকে। Encrypted লেখা দেখানোর আগে আবার decrypt হয়, তাই script তখনও চলত। Sign in করা পাঠকেরাও একইভাবে আক্রান্ত হতেন। ছোট script দৈর্ঘ্যের সীমার মধ্যেই থাকতে পারে।

## Question 16

Encryption context গোপন নয়, আর CloudTrail KMS call-এর log-এ সেটি লেখে; তাই এতে শুধু record ID-র মতো মান থাকা উচিত। Caller-রা যে context দেয়, key policy তা জমা রাখে না। `DescribeKey` key-র বিবরণ দেয়, আগের request-এর নয়। Rotation key material বদলায়, context-এর উপর এর প্রভাব নেই।

## Question 17

Managed rotation-এ যে service secret-টির মালিক, সে-ই rotate করে, তাই কোনো Lambda function লাগে না। Rotation function-ও কাজ করে, কিন্তু সেটি deploy ও দেখাশোনা করতে হয়। Parameter Store কোনো tier-এই মান rotate করে না। Scheduled function ঠিক সেই ধরনের code, যা team এড়াতে চায়।

## Question 18

FIFO queue শুধু 5 মিনিটের মধ্যে duplicate সরায়, তাই পরের duplicate ধরতে idempotent consumer লাগে। একটি মাত্র message group message-এর ক্রমে প্রভাব ফেলে, duplicate-এ নয়। Content-based deduplication body থেকে ID তৈরি করে, আর তারও সীমা একই 5 মিনিট। Standard queue duplicate একদমই সরায় না।

## Question 19

Advanced parameter-এ 8 KB পর্যন্ত রাখা যায়, আর খরচ secret-এর চেয়ে কম। Standard parameter-এর সীমা 4 KB, তাই document-টি আঁটে না। Secrets Manager 64 KB পর্যন্ত নেয়, কিন্তু প্রতিটি secret-এর জন্য বেশি খরচ, আর এখানে rotation-এর দরকার নেই। একটি function-এর সব environment variable মিলিয়ে মাত্র 4 KB হতে পারে।

## Question 20

ID `Parameters`-এ দিলে DynamoDB সেটিকে শুধু মান হিসেবে দেখে, তাই সেটি statement বদলাতে পারে না। যে query চালানোর অনুমতি function-এর আছে, encryption at rest তাতে কোনো প্রভাব ফেলে না। সাধারণ error বার্তা দেওয়া ভালো অভ্যাস, কিন্তু এই query সফল হয়। ID লেখার সঙ্গে জোড়া হলে statement কোথায় রাখা আছে তাতে কিছু যায় আসে না।

## Question 21

Scan যত ডেটা পড়ে তার সবটার খরচ ধরা হয়, filter-এর আগে। অর্থাৎ 40 x 1,024 / 4 = 10,240টি 4 KB-র unit, আর default হিসেবে eventually consistent read-এ খরচ অর্ধেক: 5,120। Strongly consistent read হলে 10,240 ঠিক হতো। 256 আর 512 এলে শুধু filter-এর পরে থাকা 2 MB ধরা হয়েছে।

## Question 22

পুরো event-এর বদলে শুধু শনাক্তকারী মান log করলে card number ও token log-এ যায় না, আর JSON entry field ধরে খোঁজা যায়। KMS key জমা থাকা data-কে সুরক্ষা দেয়, কিন্তু log group পড়ার অনুমতি যাদের আছে তারা plain text-ই দেখে। Base64 encryption নয়, যে কেউ decode করতে পারে। দ্বিতীয় log group মানে সংবেদনশীল data থাকার আরও একটি জায়গা।

## Question 23

Temporary credentials-এর তিনটি অংশ, আর session token ছাড়া request বাতিল হয়; তাই `AWS_SESSION_TOKEN`-ও set করতে হবে। Trust policy developer-কে অনুমতি না দিলে `AssumeRole` নিজেই ব্যর্থ হতো। Permission না থাকলে access denied error আসত, key নিয়ে error নয়। Temporary credentials দেওয়ার সঙ্গে সঙ্গেই কাজ করে।

## Question 24

দুটি শর্তই সত্য হতে হবে, তাই pattern-এ `&&` দিয়ে জোড়া হয়। শুধু level দেখা pattern অন্য action-এর error-ও গোনে। `||` দিলে প্রতিটি সফল `createOrder` লাইনও গোনা হতো। `fields` দিয়ে শুরু হওয়া লেখাটি Logs Insights query, যা metric filter গ্রহণ করে না।

## Question 25

Amazon Inspector Lambda function-এর package scan করে, আর নতুন vulnerability প্রকাশ হলে আবার যাচাই করে; pipeline-এ কোনো ধাপ লাগে না। AWS WAF web request filter করে, function-এর code দেখে না। CloudTrail data event লেখে কে function invoke করেছে। Data protection policy log-এ সংবেদনশীল data খোঁজে, দুর্বল package নয়।

## Question 26

Count mode-এ WAF শুধু লিখে রাখে কোন request মিলত, তাই কিছু block হওয়ার আগেই developer ভুল মিলগুলো বাদ দিতে পারেন। Block mode সঙ্গে সঙ্গে বৈধ request আটকে দিত, আর rate-based rule তাতে কিছু বদলায় না। Security group port ও source দেখে filter করে, WAF rule রাখতে পারে না। `us-east-1` Region CloudFront-এর জন্য লাগে, আর সেখানে অপেক্ষা করলে এই API-র request সম্পর্কে কিছুই জানা যায় না।

## Question 27

`GenerateDataKeyWithoutPlaintext` শুধু encrypted data key ফেরত দেয়, আর দ্বিতীয় service দরকারের সময় `Decrypt` call করে। `GenerateDataKey` setup service-কে plaintext key-ও দেয়। Service নিজে random মান তৈরি করে `Encrypt`-এ দিলে সে মানটি আগেই দেখে ফেলেছে। `CreateKey` KMS key তৈরি করে, data key নয়, আর 1,000টির প্রতিটির জন্য মাসিক খরচ লাগে।

## Question 28

Log event ingest হওয়ার সময় সংবেদনশীল data শনাক্ত হয়, তাই policy-র আগের event যেমন ছিল তেমনই থাকে। `logs:Unmask` ছাড়া staff এমনিতেই mask করা data-র আসল রূপ দেখতে পারে না, আজকের event তার প্রমাণ। Masking log group-এর KMS key-র উপর নির্ভর করে না। Retention period শেষ হলে event মুছে যায়, mask হয় না।

## Question 29

অন্য account থেকে access-এর জন্য দুই পক্ষের অনুমতি লাগে, তাই account B-কে resource policy দিয়ে secret আর key policy দিয়ে key খুলে দিতে হবে। Replication একই account-এর অন্য Region-এ secret copy করে। AWS managed key `aws/secretsmanager` অন্য account থেকে ব্যবহার করা যায় না। Rotation মান বদলায়, কাউকে access দেয় না।

## Question 30

Login ব্যর্থ হওয়া মানে cache করা password পুরোনো হয়ে গেছে, তাই তখনই আবার পড়লে মাত্র একটি বাড়তি call-এ সমস্যা মেটে। Cache না থাকলে প্রতিটি invocation Secrets Manager-কে call করত। Rotation কমালে ব্যর্থতা কমে, কিন্তু দূর হয় না। প্রতিটি rotation-এর পর নতুন version বাড়তি কাজ, আর সেটি release হওয়া পর্যন্ত invocation ব্যর্থ হতেই থাকবে।
