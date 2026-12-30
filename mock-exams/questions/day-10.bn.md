# Day 10: Encryption and key management

Bangla explanations for `day-10.md`. The questions stay in English, like the real exam.

## Question 1

Request-এ TLS ব্যবহার না হলে এই condition key-র মান false হয়। তাই statement-টি সাধারণ HTTP request deny করে, আর HTTPS request-এর সিদ্ধান্ত অন্য policy-গুলোর উপর ছেড়ে দেয়। Encryption at rest নিয়ে এতে কিছুই বলা নেই, তাই upload-এর SSE-KMS setting বা object কীভাবে রাখা আছে, তাতে কিছু যায় আসে না। Principal-এ সবাই পড়ে, কিন্তু condition দেখে connection-টি, caller-এর account নয়।

## Question 2

দুটি পদ্ধতিই client-side encryption: application আগে data encrypt করে, তাই S3 শুধু ciphertext পায় ও রাখে। AWS Encryption SDK আপনার হয়ে envelope encryption-এর কাজ করে, আর data key ব্যবহার করলে একই কাজ আপনি নিজে করেন। SSE-KMS, SSE-S3 ও DSSE-KMS সবই server-side: S3 plaintext পায়, তারপর encrypt করে। HTTPS শুধু চলাচলের সময় data-কে সুরক্ষা দেয়।

## Question 3

শুধু customer managed key অন্য account থেকে ব্যবহার করা যায়, কারণ এর key policy আপনি বদলাতে পারেন। AWS managed key-র policy বদলানো যায় না, আর নিজের তৈরি grant দিয়েও এমন key share করা যায় না। S3 Bucket Keys KMS request-এর সংখ্যা কমায়, কিন্তু key-র উপর permission-এর প্রয়োজন দূর করে না।

## Question 4

API operation আর permission-এর নাম সবসময় মেলে না; `HeadObject`-এর অনুমতি আসে `s3:GetObject` থেকে। `s3:HeadObject` নামে কোনো IAM action নেই। `s3:ListBucket` bucket-এর উপর কাজ করে এবং তালিকা দেখার অনুমতি দেয়, object-এর metadata পড়ার নয়। Bucket-এর location-এর সঙ্গে এই call-এর কোনো সম্পর্ক নেই।

## Question 5

Disable করা key ব্যবহার করা যায় না, আর দরকার হলে যেকোনো সময় আবার enable করা যায়। নির্ধারিত deletion শুধু waiting period-এর মধ্যে বাতিল করা যায়; তারপর ওই key দিয়ে encrypt করা সবকিছু হারিয়ে যায়। Rotation পুরোনো key material রেখে দেয়, তাই key আগের মতোই কাজ করে। Alias না থাকলেও ID বা ARN দিয়ে key ব্যবহার করা যায়।

## Question 6

Symmetric customer managed key-র automatic rotation 90 থেকে 2,560 দিনের মধ্যে ঠিক করা যায়, আর key-র ID ও ARN একই থাকে। AWS managed key প্রতি বছর rotate হয়, এটা আপনি বদলাতে পারেন না। নতুন key-র ARN নতুন হয়, আর হাতে বদলানো automatic নয়। Asymmetric key-তে automatic rotation নেই।

## Question 7

CLI সাধারণত নিজেই সব page পড়ে, কিন্তু `--no-paginate` দিলে প্রথম page-এর পর থেমে যায়, আর এই operation-এর এক page-এ সর্বোচ্চ 1,000 key থাকে। `--max-items 1000` দিলেও output 1,000 key-তে সীমিত থাকে। `--output text` বদলে `--output json` দিলে শুধু format বদলায়। `s3:ListAllMyBuckets` permission bucket-এর তালিকা দেখার জন্য, আর permission না থাকলে ছোট তালিকা নয়, error আসত।

## Question 8

Exportable public certificate চাইলে তবেই ACM certificate আর তার private key export করতে দেয়। `us-east-1` Region CloudFront-এর জন্য জরুরি, কিন্তু তাতে private key পাওয়া যায় না। Validation-এর পদ্ধতি domain-এর নিয়ন্ত্রণ প্রমাণ করে, export-এর উপর এর প্রভাব নেই। KMS দিয়ে file encrypt করলে ACM-এর কাছে থাকা key বেরিয়ে আসে না।

## Question 9

DNS দিয়ে validate করা certificate ACM ততদিনই renew করে, যতদিন তার validation record থাকে; গোছানোর সময় সম্ভবত সেটি মুছে গেছে। পুরোনো certificate import করলে মেয়াদ শেষের তারিখ একই থাকে, আর managed renewal-ও বন্ধ হয়ে যায়। `us-east-1` Region CloudFront-এর জন্য লাগে, renewal-এ এর ভূমিকা নেই। KMS key rotate করলে TLS certificate renew হয় না।

## Question 10

SQS message body string হিসেবে দেয়, তাই কোনো field পড়ার আগে function-কে `json.loads` দিয়ে সেটিকে object বানাতে হবে। SNS সরাসরি function invoke করলেই কেবল `Sns` field থাকে। URL decoding লাগে S3 object key-র জন্য। `detail` field EventBridge event-এর।

## Question 11

নতুন object encrypt করার সময় S3 caller-এর হয়ে KMS-এর কাছে data key চায়, তাই role-এর ওই key-তে `kms:GenerateDataKey` লাগে। Function-এর resource-based policy ঠিক করে কে function invoke করতে পারবে, function কী করতে পারবে তা নয়। Code থেকে KMS call করতে হয় না, কারণ কাজটি S3 করে। Bucket Keys KMS request-এর সংখ্যা কমায়, কিন্তু permission তখনও লাগে।

## Question 12

Encrypted data key জমা রাখা নিরাপদ, আর report দরকার হলে `Decrypt` সেটিকে আবার plaintext key বানিয়ে দেয়। Plaintext key শুধু memory-তে এবং অল্প সময়ের জন্য থাকা উচিত। Report-এর পাশে রাখলে চোর সবকিছু পড়তে পারত। বড় report `Encrypt`-এর 4,096 byte-এর সীমা ছাড়িয়ে যায়। KMS data key জমা রাখে না, তাই ID দিয়ে সেটি ফেরত দিতে পারে না।

## Question 13

Non-proxy integration-এ mapping template backend-এ পৌঁছানোর আগেই request বদলে দিতে পারে, কোনো code চালাতে হয় না। Lambda function মানে এমন code, যা team-কেই দেখাশোনা করতে হবে। Stage variable একটি stage-এর setting রাখে, body বদলায় না। Validation model request গ্রহণ বা বাতিল করে, কিন্তু কখনো বদলায় না।

## Question 14

Encryption context ciphertext-এর সঙ্গে বাঁধা থাকে, তাই decrypt করার সময় একই নাম ও মান দিতে হয়। Alias দিয়ে key-র নাম দেওয়া বৈধ। নতুন data key-র সঙ্গে এই ciphertext-এর কোনো সম্পর্ক নেই। Grant token শুধু নতুন grant-এর permission-এর ক্ষেত্রে কাজে লাগে; permission না থাকলে বরং access error আসত।

## Question 15

Path পড়ার জন্য load balancer তখনও client-এর TLS connection শেষ করে, আর HTTPS target group instance-এ যাওয়ার পথে traffic আবার encrypt করে। Application Load Balancer-এর certificate তার নিজের Region-এ থাকতে হয়। Encrypted volume data-কে at rest অবস্থায় সুরক্ষা দেয়। Redirect শুধু client আর load balancer-এর মধ্যকার connection-এ কাজ করে, যা আগে থেকেই encrypted।

## Question 16

DynamoDB আগে 20টি item পড়ে, তারপর archived note বাদ দেয়। তাই যথেষ্ট note না পাওয়া পর্যন্ত code-কে `LastEvaluatedKey` দিয়ে পড়া চালিয়ে যেতে হবে। Eventually consistent read একদম সাম্প্রতিক কোনো write বাদ দিতে পারে, কিন্তু কয়েক ডজন note নয়। একজন user-এর সব note-এর partition key একই, তাই একটি query-ই সেগুলোতে পৌঁছায়। `ScanIndexForward` false হলে ফল বড় থেকে ছোট ক্রমে আসে, page-টির ঠিক সেটাই দরকার।

## Question 17

বিদ্যমান volume সরাসরি encrypt করা যায় না, কিন্তু তার snapshot থেকে তৈরি volume আপনার পছন্দের key দিয়ে encrypt করা যায়। Instance বন্ধ করলেও setting-টি বদলানো যায় না। Default encryption পরে তৈরি হওয়া volume-এ প্রযোজ্য, আগেরগুলোতে নয়। Snapshot তৈরি করে মুছে ফেললে মূল volume-এর কিছুই বদলায় না।

## Question 18

CloudWatch Logs নিজেই key ব্যবহার করে, তাই key policy-তে ওই service-এর principal-কে অনুমতি দিতে হবে; default policy তা দেয় না। নতুন log group তৈরি করলেও একই key policy-র মুখে পড়তে হবে। Function তার log service-এ পাঠায়, নিজে কখনো encrypt করে না। Key-র ধরন বদলালে এই customer managed key ব্যবহারের লক্ষ্য পূরণ হয় না।

## Question 19

বিদ্যমান table-এ key-র ধরন যেকোনো সময় বদলানো যায়, আর শুধু customer managed key-তেই policy-র নিয়ন্ত্রণ ও key disable করার সুযোগ থাকে। Export ও import-এ কাজ অনেক বেশি, আর নতুন table-এ সরে যেতে হয়। AWS managed key-র policy বদলানো যায় না। Application-এ encrypt করলে code বদলাতে হয় এবং key নিজেকে সামলাতে হয়।

## Question 20

Object key-তে ছোট ও বড় হাতের অক্ষর আলাদা, তাই `Invoices/` আর `invoices/` দুটি ভিন্ন key-এর শুরু। S3-তে সত্যিকারের folder নেই, আর `Invoices/` তৈরি করলে একটি খালি object যোগ হয়, file সরে না। S3 strongly consistent, তাই তিন দিন আগের object-এর জন্য অপেক্ষার দরকার নেই। Permission না থাকলে access error দেখা যায়, আর `s3:ListBucket` দিলে কোন key চাওয়া হচ্ছে তা বদলায় না।

## Question 21

Secrets Manager যখন role-এর হয়ে KMS request করে, তখনই কেবল condition সত্য হয়; তাই শুধু secret decrypt করা যায়। Role object পড়লে request আসে S3-এর মাধ্যমে, যা মেলে না। সরাসরি `Decrypt` call কোনো service-এর মাধ্যমেই আসে না, তাই সেটিরও অনুমতি নেই।

## Question 22

এটি role chaining, আর দ্বিতীয় role-এর সর্বোচ্চ সীমা যা-ই হোক, AWS এমন session সর্বোচ্চ 1 ঘণ্টায় সীমিত রাখে। External ID না থাকলে access error আসত, duration-এর error নয়। Role A-র সর্বোচ্চ সীমা role A-র session-এর জন্য। অন্য account-এর একজন IAM user এর চেয়ে লম্বা session পেতে পারত, তাই account আলাদা হওয়া কারণ নয়।

## Question 23

অন্য account-এর key ব্যবহার করতে দুই পক্ষের অনুমতি লাগে: key policy account A-কে বিশ্বাস করে, তারপর account A-র IAM policy-কে role-টিকে permission দিতে হয়। Caller হলো function-এর role, Lambda service নয়। Copy না করেও অন্য account থেকে key ব্যবহার করা যায়। Key policy-তে `Resource`-এর তারকাচিহ্ন মানে এই key-টিই, তাই সেটি ঠিক আছে।

## Question 24

নতুন grant সব জায়গায় কার্যকর হতে অল্প সময় লাগতে পারে; grant token দিলে permission সঙ্গে সঙ্গে ব্যবহার করা যায়। প্রতিটি worker-এর জন্য key policy বদলানো এড়াতেই grant ব্যবহার করা হয়, আর সেই পরিবর্তনেও সময় লাগতে পারে। `kms:ViaService` condition key-র ব্যবহার সীমিত করে, কিছু দ্রুত করে না। Rotation-এর সঙ্গে grant-এর সম্পর্ক নেই।

## Question 25

Scope না থাকলে এই ধরনের authoriser ID token আশা করে। Method-এ scope থাকলে সে সেই scope থাকা access token গ্রহণ করে। Refresh token শুধু নতুন token পাওয়ার জন্য। Identity pool AWS credentials দেয়, যা এই authoriser যাচাই করে না। API key ব্যবহারের সীমার জন্য client-কে চেনায়, token-এর বিকল্প নয়।

## Question 26

Asymmetric key হাতে rotate করতে হয়, আর alias থাকলে application একই নামে নতুন key ব্যবহার করতে পারে। পুরোনো signature যাচাইয়ের জন্য পুরোনো key রেখে দেওয়া যায়। Automatic বা on-demand, কোনো rotation-ই asymmetric key সমর্থন করে না। `ReEncrypt` ciphertext-এর key বদলায়, signature-এ কাজ করে না।

## Question 27

Policy-টি token-এর জন্য cache হয় এবং পরের path-এও ব্যবহার হয়, অথচ সেই path তাতে নেই। User-এর সব path থাকা policy ফেরত দিলে cache করা ফল সঠিক হয়। Cache বন্ধ করলে error যেত, কিন্তু authoriser প্রতিটি request-এ চলত। সহজ `isAuthorized` response HTTP API-র জন্য। Execution role ঠিক করে function কী করতে পারবে, user কী call করতে পারবে তা নয়।

## Question 28

`ReEncrypt` KMS-এর ভেতরেই decrypt করে আবার encrypt করে, তাই application শুধু ciphertext দেখে। `Decrypt` আর তারপর `Encrypt` call করলে প্রতিটি plaintext key application-এ চলে আসে। Rotation বিদ্যমান data আবার encrypt করে না, অন্য key-তেও সরায় না। `GenerateDataKeyWithoutPlaintext` নতুন data key তৈরি করে, যা দিয়ে আগের data decrypt করা যায় না।

## Question 29

Extension-টি secret local cache-এ রাখে, আর function service-এর বদলে extension-এর কাছে চায়। Environment variable-এ রাখা copy password rotate হলেই ভুল হয়ে যায়, আর যারা configuration পড়তে পারে তারা সেটি দেখতে পারে। Parameter Store মান rotate করে না। Key-র ধরন বদলালে Secrets Manager-এ call-এর সংখ্যা বদলায় না।

## Question 30

IAM `${aws:username}` variable-এর জায়গায় request করা user-এর নাম বসায়, তাই একটি policy-ই প্রত্যেক user-কে তার নিজের prefix দেয়। `home/`-এর ঠিক পরে wildcard দিলে সবার file খুলে যেত। Organisation-এর ID সব user-এর জন্য একই, আর সেটি user-এর নাম নয়। User-এর নাম `home/`-এর আগে থাকলে path bucket-এর prefix-এর সঙ্গে মেলে না।
