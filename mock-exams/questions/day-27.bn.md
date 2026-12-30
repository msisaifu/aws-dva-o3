# Day 27: পূর্ণাঙ্গ practice exam 2, 30টি প্রশ্নে

Bangla explanations for `day-27.md`. The questions stay in English, like the real exam.

## Question 1

Archive event bus-এর event জমা রাখে, আর replay পরে সেগুলো আবার পাঠায়; order service বদলাতে হয় না। Dead-letter queue-তে যায় শুধু যেসব event পৌঁছানো যায়নি। 4 দিনের retention-সহ queue দুই সপ্তাহের বেশির ভাগ event হারাত। Retry চলে বিদ্যমান target-এ ব্যর্থ delivery-র জন্য, সর্বোচ্চ 24 ঘণ্টা।

## Question 2

CloudFront signed URL-এ শুরুর সময়, মেয়াদ আর IP range দেওয়া যায়। S3 presigned URL-এ শুধু মেয়াদ দেওয়া যায়, তাও সর্বোচ্চ সাত দিন। Function-এর role সেটি sign করলে role-এর session-এর সঙ্গে আরও আগেই তা শেষ হয়। Rate-based rule request গোনে, কোন investor কোন report পড়তে পারবেন তা জানে না।

## Question 3

Blue/green-এ নতুন version পুরোনোটির পাশে চালু হয়, আর পুরোনো instance তখনও চলে; তাই ফেরত যাওয়া মানে শুধু traffic ঘোরানো। বিনিময়ে কিছু সময় দ্বিগুণ capacity লাগে, যা এখানে গ্রহণযোগ্য। In-place আর rolling deployment একই server-এ পুরোনো version-এর জায়গা নেয়, তাই ফেরত যেতে আরেকটি deployment লাগে, সময়ও বেশি।

## Question 4

একই partition key-র item-গুলো sort key-র ক্রমে সাজানো থাকে, তাই উল্টো দিক থেকে 1টির সীমা দিয়ে পড়লে ঠিক একটি event-ই পড়া হয়। `Scan` পুরো table পড়ে। সব event-এর জন্য `Query` কাজ করে, কিন্তু parcel-এর প্রতিটি event পড়ে ও তার দাম নেয়। `GetItem`-এ `eventTime`-সহ পুরো primary key লাগে।

## Question 5

Dimension-এর প্রতিটি আলাদা সমন্বয় একটি আলাদা metric, তাই প্রতিটি order নতুন একটি metric তৈরি করে। Dimension থেকে `OrderId` সরালে একটিই metric থাকে, আর log line-এর field দিয়ে Logs Insights তখনও order খুঁজে পায়। একই dimension দিয়ে `PutMetricData` ব্যবহার করলেও খরচ একই। Log-এর retention বা metric-এর resolution metric-এর সংখ্যা বদলায় না।

## Question 6

DSSE-KMS server-এই প্রতিটি object দুই স্তরে encrypt করে, AWS KMS-এর key দিয়ে; এ ধরনের নিয়মের জন্যই এটি আছে। SSE-S3-তে এক স্তর, আর TLS রক্ষা করে চলমান data, জমা data নয়। SSE-KMS-এও এক স্তর, Bucket Key শুধু KMS request কমায়। SSE-C-তে application প্রতি request-এ একটি key দেয়, আর তা নিজেকেই সামলাতে হয়।

## Question 7

একবার build, বহুবার deploy: পরীক্ষিত artifact-ই production-এ গেলে কোনো পার্থক্য আসতে পারে না, শুধু configuration আলাদা হয়। Production-এ test চালালে সমস্যা ধরা পড়ত অনেক দেরিতে। Cache যেকোনো সময় খালি বা বদলে যেতে পারে, তাই কিছুর নিশ্চয়তা দেয় না। ব্যবধান কমালে দুই build-এর মাঝে নতুন release আসার সম্ভাবনা কমে, বন্ধ হয় না।

## Question 8

Filter policy default-ভাবে message attribute দেখে, আর এই message-গুলোতে কোনো attribute নেই। Scope `MessageBody` করলে SNS তার বদলে JSON text-এর field দেখে। Raw message delivery শুধু message-এর মোড়কটি সরায়। দ্বিতীয় topic করলে publisher বদলাতে হতো।

## Question 9

Network ACL-এর rule সবচেয়ে ছোট নম্বর থেকে দেখা হয়, আর প্রথম যেটি মেলে সেটিই সিদ্ধান্ত। Rule 200 পর্যন্ত পৌঁছানোর আগেই rule 100 আক্রমণকারীদের ঢুকতে দেয়। Security group-এ deny rule রাখা যায় না। Reply যায় ephemeral port-এ, port 443-এ নয়; তাই outbound rule-টি মিলত না, আর request তবু আসত। Network ACL খাটে subnet-এর ওপর, restart লাগে না।

## Question 10

99th percentile হলো সেই মান, যার নিচে 99% payment থাকে; আর `bin(5m)` ফলকে সময় ধরে ভাগ করে। Average ভালো দেখাতে পারে, যদিও অনেক customer দীর্ঘ সময় অপেক্ষা করছেন। `filter`-এর query আলাদা আলাদা ধীর payment দেখায়, তাদের অনুপাত নয়। `durationMs` ধরে group করলে প্রতিটি মানের একটি করে group হয়, সময় ধরে কিছু বোঝা যায় না।

## Question 11

Long polling-এ request message আসার জন্য 20 সেকেন্ড পর্যন্ত অপেক্ষা করে, আর এলেই সঙ্গে সঙ্গে ফেরত আসে। ফলে খালি উত্তর অনেক কমে, কাজও দেরি ছাড়াই শুরু হয়। 60 সেকেন্ডের বিরতিতেও request বাঁচে, কিন্তু কাজ অনেকক্ষণ আটকে থাকত। Visibility timeout 0 হলে একাধিক worker একই message পায়, আর প্রতি request-এ কম message নিলে request-এর সংখ্যা শুধু বাড়তেই পারে।

## Question 12

8-এর 75% হলো 6, তাই ECS অন্তত ছয়টি healthy task রাখে। 8-এর 125% হলো 10, তাই পুরোনো ও নতুন মিলিয়ে দশটি task চলতে পারে। Minimum 8 হতে হলে 100 percent লাগত, maximum 8 হতেও 100 percent। 2 থেকে 16 হতো 25 আর 200 percent দিলে।

## Question 13

PKCE প্রতিটি sign-in-এ নতুন random মান দিয়ে প্রমাণ করে যে একই application flow শুরু ও শেষ করছে, তাই কোনো secret জমা রাখতে হয় না। Mobile application-এর ভেতরের client secret পড়ে ফেলা যায়, review-ও তাই বলছে। Client credentials flow ব্যবহারকারী ছাড়া চলা service-এর জন্য। Implicit flow-এ token address-এ চলে আসে, সেখান থেকে ফাঁস হতে পারে।

## Question 14

এই key-তে item না থাকলে `UpdateItem` নতুন item তৈরি করে। `attribute_exists(invoiceId)` দিলে মুছে ফেলা invoice-এর update ব্যর্থ হয়, আর code তা সামলাতে পারে। `attribute_not_exists(invoiceId)` দিলে বিদ্যমান প্রতিটি invoice-এর update আটকে যেত। `put_item` পুরো invoice-এর জায়গায় দুটি attribute বসিয়ে দিত। Update-এর আগে পড়লে, `ConsistentRead` দিয়ে হলেও, মাঝে একটা ফাঁক থাকে, যখন invoice মোছা যেতে পারে।

## Question 15

`IntegrationLatency` কম, অর্থাৎ backend দ্রুত; প্রায় 830 ms যাচ্ছে API Gateway-তে, যেখানে প্রতিটি request-এ authoriser চলে। Token একই থাকলে cache করা ফল এসব call বাঁচায়। Backend function-এর memory বা provisioned concurrency বাড়ালে শুধু ওই 110 ms-এ উন্নতি হতে পারে। Timeout একটি সীমা, তা কিছুই দ্রুত করে না।

## Question 16

Bank KMS-এর ভেতরে থাকা private অংশ দিয়ে sign করে, আর public key যার কাছে আছে সে AWS-এর বাইরেই signature যাচাই করতে পারে। Symmetric key কখনো KMS ছাড়ে না, তাই প্রত্যেক partner-কে AWS call করতে হতো। ভাগ করা data key যার কাছে আছে, সে নিজেও file বানাতে বা বদলাতে পারে; তাই প্রেরক সম্পর্কে তা কিছু প্রমাণ করে না। Alias শুধু bank-এর account-এর ভেতরের একটি নাম।

## Question 17

5 KB-র item উপরের দিকে round হয়ে 8 KB, strongly consistent read-এ 2 RCU: 40 × 2 = 80। 3 KB-র item হয় 4 KB, আর eventually consistent read-এ লাগে অর্ধেক RCU: 60 × 0.5 = 30। মোট 110। সব read strongly consistent ধরলে 140 আসে, সব eventually consistent ধরলে 70, আর item-এর আকার ঠিকমতো round না করলে 100।

## Question 18

Stub ঠিক এই error-ই ঠিক সময়ে ফেরত দিতে পারে, তাই test দ্রুত হয় এবং ফল প্রতিবার একই আসে। আসল table throttle করাতে account লাগে, আর তা ভাগ্যের ওপর নির্ভর করে। DynamoDB Local capacity উপেক্ষা করে, তাই এভাবে কখনো throttle করে না। বড় sale-এর আগে load test মূল্যবান, কিন্তু প্রতিটি build-এর জন্য অনেক ধীর।

## Question 19

Decrypt করার সময় encryption context ঠিক তেমনই হতে হয়, যেমন encrypt করার সময় ছিল; তাই customer B-র ID দিয়ে customer A-র record খোলা যায় না। Rotation নির্দিষ্ট সময় পরপর নতুন key material বানায়, customer-এর সঙ্গে তার সম্পর্ক নেই। একই key-র একাধিক alias শুধু নাম। `ReEncrypt` ciphertext-কে অন্য key-তে নেয়, নিজে থেকে কোনো customer যাচাই করে না।

## Question 20

`PREFIX` তৈরি হয় initialisation-এর সময়, আর সেই snapshot-এর অংশ হয়ে যায় যেখান থেকে অনেক environment চালু হয়। তাই সবার prefix একই, আর সবাই শূন্য থেকে গোনে। যে মান অনন্য হতে হবে, তা restore-এর পরে তৈরি করতে হয়। SnapStart `$LATEST`-এ কাজ করে না, layer-ও একই snapshot-এর অংশ, আর concurrency বাড়ালে শুধু কপি বাড়ে।

## Question 21

Retry করলে আগেই তৈরি artifact দিয়ে শুধু ব্যর্থ stage-টি আবার চলে, তাই build-এর 20 মিনিট বাঁচে। নতুন execution-ও কাজ করত, কিন্তু একই commit আবার build করত। Stage rollback করলে এই পরিবর্তন নিয়ে এগোনো হয় না, পুরোনো একটিতে ফেরা হয়। হাতে deploy করলে সেই test-ই বাদ পড়ে, যা নিশ্চিত করতে pipeline রাখা।

## Question 22

API Gateway-তে একটি request সর্বোচ্চ 10 MB, আর synchronous Lambda call সর্বোচ্চ 6 MB। Presigned URL দিলে ছবি সরাসরি S3-তে যায়, driver-এর credentials লাগে না। Memory বা timeout বাড়ালে request-এর আকারের সীমা বদলায় না। Driver-দের IAM user দিলে শত শত phone-এ দীর্ঘমেয়াদি credentials থাকত।

## Question 23

Dynamic reference দিলে CloudFormation deployment-এর সময় Secrets Manager থেকে secret পড়ে, তাই মানটি template বা pipeline কোথাও থাকে না। `NoEcho` শুধু console-এ parameter লুকায়, আর parameter-এর type বদলালে তার উৎস বদলায় না। Output বা mapping-এ password থাকত পড়ার মতো text হিসেবে।

## Question 24

Version বা alias ছাড়া ARN সরাসরি `$LATEST`-এ যায়, যেখানে deploy হওয়ামাত্র নতুন code থাকে। Traffic ভাগ হয় শুধু তাদের জন্য, যারা alias call করে। Linear configuration-ও একই alias সরায়, তাই তাতেও লাভ হতো না। Reserved concurrency একসঙ্গে কতগুলো execution চলবে তা সীমিত করে, আর hook নতুন version যাচাই করে, কিন্তু API-র call কোথায় যাবে তা ঠিক করে না।

## Question 25

"এক-তৃতীয়াংশ" কথাটির সঙ্গে একটি ব্যাখ্যাই মেলে: তিন subnet-এর একটিতে চলা environment-গুলোর internet-এ যাওয়ার পথ নেই। Timeout বেশি ছোট হলে সব subnet-এর call একইভাবে আক্রান্ত হতো। Security group-এ port বন্ধ থাকলে প্রতিটি call থেমে যেত, কারণ সব network interface একই group ব্যবহার করে। Network interface-এর permission না থাকলে function VPC-তে চলতেই পারত না।

## Question 26

ক্রমশ বাড়তে থাকা random বিরতি অনেক client-এর call ছড়িয়ে দেয়, system সেরে ওঠার সময় পায়; আর একটি সীমা loop শেষ করে। নির্দিষ্ট এক সেকেন্ড বিরতিতে সব client একই মুহূর্তে ফিরে আসে, তাও অন্তহীনভাবে। Timeout বাড়ালে অন্তহীন loop শুধু আরও বেশিক্ষণ চলে। ভুল request-এর মতো প্রতিটি error আবার চেষ্টা করলে অবস্থা আরও খারাপ হয়।

## Question 27

Lifecycle policy বয়স বা সংখ্যা ধরে image মোছে, তাই rollback-এ লাগতে পারে এমন প্রতিটি image রাখার মতো করে policy লিখতে হয়। Login password লাগে নিজের computer-এর `docker`-এর জন্য, ECS ব্যবহার করে execution role। Immutable tag ওপরে লেখা ঠেকায়, pull নয়। Permission না থাকলে "not found" নয়, access error আসত, আর তা হতো execution role-এর বিষয়, task role-এর নয়।

## Question 28

`secrets` ব্যবহার করলে task definition-এ শুধু ARN থাকে, আর ECS চালুর সময় মানটি variable-এ বসায়। ECS তা আনে task execution role দিয়ে, তাই permission সেই role-এরই লাগে। Base64 লেখার একটি রূপ, encryption নয়। Task definition বদলানো application-এর কাজ নয়, আর image-এ রাখা password যে pull করতে পারে সে-ই পড়তে পারে।

## Question 29

একটি partition প্রতি সেকেন্ডে সর্বোচ্চ 3,000 read unit দিতে পারে, capacity mode যা-ই হোক; তাই বারবার একই read-এর উত্তর অন্য জায়গা থেকে আসতে হবে। API-র cache function call না করেই অনেক request-এর উত্তর দেয়, আর DAX item-টি memory-তে রাখে। Provisioned mode-এও প্রতি partition-এর সীমা একই। `ConsistentRead`-এ খরচ দ্বিগুণ, আর একই key-র index-এ hot key-ও একই থাকত।

## Question 30

Charge হয়েছিল কি না, function তা জানতে পারে না; তাই provider-কেই পুনরাবৃত্তি চিনতে হবে, আর তার জন্য প্রতিবার একই key লাগে। Order ID একই থাকে, কিন্তু random key হলে প্রতিটি চেষ্টা নতুন মনে হতো। Message মোছার আগে consumer ব্যর্থ হলে FIFO queue-ও তা আবার পাঠায়। `maxReceiveCount` বাড়ালে শুধু আরও বেশি বার পুনরাবৃত্তির সুযোগ হয়।
