# Day 12: VPC and private connectivity for developers

Bangla explanations for `day-12.md`. The questions stay in English, like the real exam.

## Question 1

Route table-এ internet gateway-র route থাকলে subnet public হয়, আর সেটি শুধু `subnet-web`-এর আছে। নামের কোনো প্রভাব নেই: `subnet-public` তার traffic NAT gateway-তে পাঠায়, তাই এটি বাইরে যাওয়ার পথসহ একটি private subnet। Internet থেকে কোনো resource-এ পৌঁছাতে public IP address-ও লাগে, কিন্তু subnet-এর ধরন ঠিক করে route।

## Question 2

Lambda execution role-এর permission দিয়ে বেছে নেওয়া subnet-এ network interface তৈরি করে, আর managed policy-টিতে ঠিক সেই action-গুলোই আছে। Security group traffic নিয়ন্ত্রণ করে, EC2 API call নয়। NAT gateway internet-এ যাওয়ার route দেয়, permission নয়। এখানে Amazon EC2 function invoke করছে না, তাই resource-based policy-র ভূমিকা নেই।

## Question 3

Security group তার source হিসেবে আরেকটি security group-এর নাম দিতে পারে, তাই address বদলালেও rule কাজ করে। VPC-র পুরো range দিলে ভেতরের সব resource যুক্ত হতে পারত। `0.0.0.0/0` আরও বড় range, আর private subnet VPC-র ভেতরের caller-দের সীমিত করে না। Lambda নতুন network interface তৈরি করলে বর্তমান address আর ঠিক থাকে না, আর সব port খোলা function-এর প্রয়োজনের চেয়ে বেশি।

## Question 4

`PutItem` পুরো item বদলে দেয়, আর `UpdateItem` শুধু আপনার বলা attribute বদলায়। Consistent read পড়ার বিষয়, write-এর option নয়। Condition দেখে item আছে কি না, কিন্তু call-টি তখনও পুরো item বদলে দিত। `BatchWriteItem`-ও পুরো item লেখে, তাই অন্য attribute-গুলো আবার হারিয়ে যেত।

## Question 5

শুধু private resource-এ পৌঁছানোর জন্যই function-এর VPC লাগে; না হলে IAM ও TLS যথেষ্ট। Public subnet-এ function public IP address পায় না, তাই weather API-তে আর পৌঁছানো যেত না। Gateway endpoint DynamoDB-র কাজ সারে, weather API-র নয়। NAT gateway কাজ করত, কিন্তু কোনো requirement পূরণ না করেই খরচ ও দেখাশোনার অংশ বাড়ায়।

## Question 6

Default time to live 300 সেকেন্ড, পাঁচ মিনিটের কারণ এটাই; আর requirement মেনে সবচেয়ে বড় মান হলো 60 সেকেন্ড। Cache না থাকলে প্রতিটি request backend-এ পৌঁছাত। বড় cache-এ বেশি response থাকে, কিন্তু একই সময় ধরেই থাকে। নতুন deployment API-র পরিবর্তন প্রকাশ করে, দাম হালনাগাদ করার উপায় নয়।

## Question 7

Public subnet-এ থাকা load balancer internet থেকে request নেয় এবং container-এর private address-এ পাঠায়। NAT gateway দিয়ে private resource বাইরে connection খুলতে পারে, কিন্তু বাইরে থেকে নতুন connection কখনো ঢোকে না; তাই rule বা তার address কোনোটিই কাজে আসে না। Interface endpoint VPC থেকে কোনো service-কে call করার জন্য, অর্থাৎ দিকটাই উল্টো।

## Question 8

Synchronous call-এ `StatusCode` 200 মানে Lambda request গ্রহণ করে function চালিয়েছে। Code-এর exception জানানো হয় `FunctionError`-এ, তাই script-কে ওই field-ও দেখতে হবে। `Event` দিলে function শেষ হওয়ার আগেই Lambda 202 উত্তর দেয়, তাই script আরও কম জানতে পারত। Read timeout গুরুত্বপূর্ণ যখন কোনো response আসে না, আর এখানে response এসেছে।

## Question 9

S3 দ্রুত উত্তর দিয়েছে, অর্থাৎ network path ঠিক আছে; `AccessDenied` মানে permission নেই বা deny করা আছে। Route ভুল বা security group বন্ধ থাকলে call timeout পর্যন্ত আটকে থাকত। Default endpoint policy সবকিছুর অনুমতি দেয়, কিন্তু endpoint কখনো role-এর IAM policy-র বিকল্প নয়। Timeout বা memory কম হলে অন্য error আসত।

## Question 10

Gateway endpoint route table-এর একটি entry দিয়ে কাজ করে, তাই যে subnet-এর নিজের table-এ সেই entry আছে শুধু সেটিই উপকার পায়। Gateway endpoint-এর security group নেই। Private DNS interface endpoint-এর setting। Availability Zone-এ কিছু যায় আসে না, কারণ সমস্যা হলো route না থাকা।

## Question 11

Queue-এর delivery delay প্রতিটি নতুন message-কে প্রথম delivery-র আগে সর্বোচ্চ 15 মিনিট লুকিয়ে রাখে, আর কোনো code বদলাতে হয় না। Receive wait time long polling-এর জন্য: এটি সর্বোচ্চ 20 সেকেন্ড, আর message এলে সঙ্গে সঙ্গেই দেওয়া হয়। Retention 10 মিনিট হলে সময়মতো process না হওয়া order মুছে যেত। `maxReceiveCount` ব্যর্থ চেষ্টা গোনে, কিছু পিছিয়ে দেয় না।

## Question 12

Interface endpoint-এর VPC-তে private IP address থাকে, যেখানে server-গুলো Direct Connect দিয়ে পৌঁছাতে পারে। Gateway endpoint শুধু VPC-র subnet-এর জন্য route table-এর একটি entry, তাই policy বা দ্বিতীয় একটি endpoint দিয়েও বাইরে থেকে সেখানে পৌঁছানো যায় না। NAT gateway S3-র public address-এ নিয়ে যায়, তাই private address-এর requirement পূরণ হয় না।

## Question 13

CloudFront signed URL একটি file-এর জন্য মেয়াদ, শুরুর সময় ও IP range সীমিত করতে পারে। S3 presigned URL-এ শুধু মেয়াদ থাকে, আর সেটি CloudFront-কে পাশ কাটায়। WAF rule পুরো distribution-এ প্রযোজ্য, তাই একটি link-কে একজন customer ও একটি সময়ের সঙ্গে বাঁধতে পারে না। Identity pool app-কে AWS credentials দেয়, সীমিত link তৈরি করে না।

## Question 14

Function-এর traffic NAT gateway পর্যন্ত পৌঁছায়, কিন্তু `subnet-app2` থেকে আর এগোতে পারে না। NAT gateway-র জায়গা `subnet-web`-এর মতো public subnet। Function-এর subnet থেকে internet gateway-তে সরাসরি route দিলেও কাজ হতো না, কারণ function public IP address পায় না। NAT gateway অন্য subnet-কে সেবা দেওয়ার জন্যই, আর এর কোনো resource policy নেই।

## Question 15

Versioning চালু bucket-এ সাধারণ delete শুধু একটি delete marker যোগ করে, আর lifecycle rule না সরানো পর্যন্ত data noncurrent version হিসেবে থেকে যায়। Versioning suspend করলে আগের version মোছে না। Delete marker সরালে object ফিরে আসে। Current version সরালে মুছে ফেলা object-গুলোর কিছু হয় না, অথচ জায়গা নিচ্ছে সেগুলোই।

## Question 16

Private DNS না থাকলে service-এর সাধারণ নাম public address-এ নিয়ে যায়, যেখানে function পৌঁছাতে পারে না। Private DNS থাকলে একই নাম endpoint-এ নিয়ে যায়। Interface endpoint-এর address VPC-র ভেতরেই, তাই local route যথেষ্ট। Gateway endpoint শুধু S3 ও DynamoDB-র জন্য আছে। Security group-এ port ও source থাকে, IAM action নয়।

## Question 17

AWS AppConfig configuration যাচাই করে, ধীরে ধীরে ছড়ায়, আর CloudWatch alarm বাজলে আগের অবস্থায় ফিরিয়ে নিতে পারে। Secrets Manager secret রাখে ও rotate করে, setting ধীরে ছড়ানোর ব্যবস্থা এতে নেই। Environment variable বদলাতে function update করতে হয়। Standard parameter মান রাখে, কিন্তু যাচাই, rollout ও rollback-এর জন্য নিজের code লাগত।

## Question 18

শুধু S3 traffic gateway endpoint-এ যায়, যার বাড়তি খরচ নেই; তাই বাঁচে 4,200 x 0.06 = AUD 252। AUD 48 হলো partner API-র জন্য থেকে যাওয়া খরচ। AUD 300 আজকের পুরো খরচ, কিন্তু partner-এর traffic-এর জন্য NAT gateway তখনও লাগে। AUD 126 ধরে নেয় gateway endpoint-এ প্রতি GB-তে অর্ধেক খরচ হয়।

## Question 19

Request আসে port 443-এ, আর reply ফিরে যায় client-এর বেছে নেওয়া অস্থায়ী port-এ, যা সাধারণত 1024 থেকে 65535-এর মধ্যে। Network ACL stateless, তাই reply-এর জন্য আলাদা rule লাগে। অন্য দুটি port rule লাগত server নিজে connection খুললে। Network ACL address range নিয়ে কাজ করে, security group-এর নাম দিতে পারে না।

## Question 20

একটি subnet একটি মাত্র Availability Zone-এ থাকে, তাই এক subnet-এর function ওই zone-এর উপর নির্ভরশীল। অন্য zone-এ subnet থাকলে Lambda সেখানে function চালিয়ে যেতে পারে। Security group traffic নিয়ন্ত্রণ করে, zone-এর উপর এর প্রভাব নেই। একই zone-এর public subnet-ও ব্যর্থ হতো। Reserved concurrency ঠিক করে কতগুলো execution চলবে, কোথায় চলবে তা নয়।

## Question 21

`aws:PrincipalOrgID`-এর condition শুধু organisation-এর caller-দের গ্রহণ করে, পরে যোগ হওয়া account-সহ। Account ID-র তালিকা প্রতিটি নতুন account-এর জন্য বদলাতে হয়। `aws:SecureTransport`-এর condition শুধু HTTPS চায়, আর তাতে bucket সব AWS customer-এর জন্য খুলে যেত। Group কোনো policy-তে principal হতে পারে না।

## Question 22

Request-এর জন্য role ও endpoint policy দুটিরই অনুমতি লাগে, আর দুটিতেই অনুমতি আছে শুধু `app-data` থেকে পড়ার। `app-archive`-এর জন্য role-এর permission কাজে আসে না, কারণ endpoint policy সেই request যেতে দেয় না। Principal `*`-এর মধ্যে function-এর role-ও পড়ে। Endpoint policy নিজে কোনো permission দেয় না, তাই `s3:*` role-এ লেখা বা মোছার অনুমতি যোগ করে না।

## Question 23

Function-এর database-এর পাশাপাশি Secrets Manager-এও পৌঁছানোর network path লাগে, আর interface endpoint সেই private পথ দেয়। Permission না থাকলে দ্রুত access error আসত, timeout হতো না। Database-এর connection সমস্যা নয়, কারণ function সে পর্যন্ত পৌঁছায়ই না। Rotation কম ঘন ঘন করলে ব্যর্থ call-টির কিছুই বদলায় না।

## Question 24

On-demand rotation সঙ্গে সঙ্গে নতুন key material তৈরি করে, আর key-র ID ও ARN একই রাখে। নতুন key-র ARN আলাদা, আর পুরোনোটি মুছলে আগের data আর পড়া যেত না। Automatic rotation বন্ধ করে আবার চালু করলে rotation শুরু হয় না; শুধু সময়সূচিতে প্রভাব পড়ে। Alias key-র আরেকটি নাম, এতে material বদলায় না।

## Question 25

Internet থেকে আসা request নির্দিষ্ট endpoint দিয়ে আসে না, তাই condition সত্য হয় এবং explicit deny কার্যকর হয়। Explicit deny সব allow-কে হারায়, administrator-এর allow-কেও। Request যেখান থেকেই আসুক, condition সবগুলোর জন্যই যাচাই হয়। Principal `*`-এর মধ্যে administrator-ও পড়েন, আর deny statement access থাকা মানুষের তালিকা নয়।

## Question 26

Model call যায় `bedrock-runtime` endpoint-এ, আর বর্তমান endpoint শুধু model ও setting পরিচালনার জন্য। Gateway endpoint শুধু S3 ও DynamoDB-র জন্য আছে। Endpoint policy-তে principal, action ও resource থাকে, port নয়। `bedrock:InvokeModel` permission না থাকলে access error আসত, timeout নয়।

## Question 27

AWS PrivateLink-এ team তার service Network Load Balancer-এর পেছনে রেখে দেয়, আর প্রতিটি consumer নিজের VPC-র address থাকা interface endpoint দিয়ে সেখানে পৌঁছায়। Address range মিলে গেলেও সমস্যা নেই, কারণ network-গুলো জোড়া লাগে না। Address range মিলে গেলে VPC peering কাজ করে না। Gateway endpoint শুধু S3 ও DynamoDB-র জন্য। NAT gateway বাইরে যাওয়া connection-এর জন্য, call গ্রহণ করতে পারে না।

## Question 28

Secrets Manager অন্য Region-এ secret replicate করতে পারে, আর rotation-এর পর copy-গুলো হালনাগাদ রাখে। দুটি আলাদা secret আলাদাভাবে rotate হয়ে ভিন্ন মান পেত। Parameter Store-এ অন্য Region-এ copy রাখার নিজস্ব ব্যবস্থা নেই, আর সেটি মান rotate করে না। Interface endpoint একটি private network path, কিছু copy করে না।

## Question 29

Function একটি মাত্র request পাঠায়, Secrets Manager-এ; সেই service role-এর permission দিয়ে নিজেই KMS call করে। তাই function-এর `kms:Decrypt` permission লাগে, কিন্তু KMS পর্যন্ত নিজের network path লাগে না। Code সরাসরি KMS call করলে তবেই KMS-এর endpoint লাগত। Secrets Manager-এর gateway endpoint নেই, কারণ সেটি আছে শুধু S3 ও DynamoDB-র।

## Question 30

DynamoDB-তে পৌঁছানো যায় বাড়তি খরচ ছাড়া gateway endpoint দিয়ে, Secrets Manager-এ interface endpoint দিয়ে, আর payment API-তে NAT gateway দিয়ে। Database-এর জন্য local route-ই যথেষ্ট। DynamoDB-র interface endpoint-ও private হতো, কিন্তু প্রতি ঘণ্টা ও প্রতি gigabyte-এ খরচ লাগে। Payment API internet-এর একটি সাধারণ service, তাই তার জন্য endpoint নেই। Internet gateway-র route function-এর কাজে আসে না, কারণ function public IP address পায় না।
