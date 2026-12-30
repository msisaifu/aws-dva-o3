# Day 20: EKS awareness and deployment troubleshooting

Bangla explanations for `day-20.md`. The questions stay in English, like the real exam.

## Question 1

ECS-এর control plane-এর জন্য কোনো খরচ নেই, আর Fargate-এ কোনো server সামলাতে হয় না। দুটি EKS সমাধানই node-এর কাজ কমায়, কিন্তু cluster-এর ঘণ্টাপ্রতি খরচ আছে এবং team-কে Kubernetes শিখতে হয়। Instance-এ নিজে Kubernetes install করা সবচেয়ে বেশি কাজের।

## Question 2

ECS service যেমন desired count ধরে রাখে, Deployment তেমনি `replicas`-এ লেখা সংখ্যক pod চালু রাখে। Surge বলে rollout-এর সময় কতটি বাড়তি pod থাকতে পারে। Service একটি স্থির address দেয়, pod তৈরি করে না। Request একটি pod-এর CPU ও memory বোঝায়।

## Question 3

সব device ঠিক একই সময় অপেক্ষা করে, তাই সবাই একসঙ্গে ফিরে আসে। Jitter অপেক্ষার সময় এলোমেলো করে দেয়, আর retry-গুলো পুরো সময় জুড়ে ছড়িয়ে যায়। বেশিবার চেষ্টা করলে শুধু আরও ঢেউ যোগ হয়। স্থির অপেক্ষায় device-গুলো একই তালে থাকে, আর API সামলে ওঠার সময় কম পায়। নতুন client-এ সময় খরচ হয়, কিন্তু request কখন পৌঁছাবে তা বদলায় না।

## Question 4

একটি pod-এর সব container একই IP address ভাগ করে, তাই তারা একে অন্যকে `localhost` দিয়ে পায়। Load balancer request-টি বাইরে পাঠাত, হয়তো অন্য pod-এ। Node-এর address নিজে থেকে pod-এর port-এ নিয়ে যায় না। ECR address বলে image কোথা থেকে আসে, সেখানে কিছু শোনে না।

## Question 5

Status-টির অর্থ application বারবার শুরু হয়ে শেষ হয়ে যাচ্ছে, আর `--previous` দেখায় যে container crash করেছে তার log। সুস্থ pod traffic না পেলে endpoint-এর তালিকা কাজে লাগে। Restart করলে একই সমস্যাসহ নতুন pod তৈরি হয়। না বদলানো manifest apply করলে কিছুই হয় না।

## Question 6

Digest হিসাব করা হয় বিষয়বস্তু থেকে, তাই tag-এর যা-ই হোক, এটি ঠিক একটি image-কেই বোঝায়। এই repository-তে যেকোনো tag অন্য image-এ সরানো যায়, version ও তারিখ থাকলেও। Tag না দিলে `latest` image ব্যবহার হয়, যার দুর্বলতা একই।

## Question 7

Manifest বলে কোন অবস্থা চাই, আর সেটি apply করায় হাতে করা পরিবর্তন মুছে গেছে। পরের release-এ টিকতে হলে সংশোধনটি repository-তে থাকতে হবে। হাতে বারবার করলে ভুলে যাওয়া সহজ। পুরোনো limit-এর আরও pod একইভাবে ব্যর্থ হয়। মুছে ফেলা pod ফিরে আসে Deployment-এ যা লেখা তা নিয়েই।

## Question 8

Kubernetes একটি pod শুধু সেখানেই রাখে, যেখানে তার চাওয়া CPU খালি আছে, আর কোনো node-এ যথেষ্ট নেই। Cluster-এর আরও capacity দরকার। Image pull ও probe আসে পরে, pod কোনো node-এ বসার পর। Restart CPU বাড়ায় না, বরং কাজ করা চারটি pod-এ ব্যাঘাত ঘটায়।

## Question 9

Build-এর command project-এর service role ব্যবহার করে, আর message-এ তার নাম আছে: `notes-build`। Laptop-এ developer-এর নিজের permission ব্যবহার হয়েছিল, তাই সেখানে কাজ করেছে। Project-এ রাখা access key দীর্ঘমেয়াদি secret, যা অন্যরাও পড়তে পারে। Privileged mode container image তৈরির জন্য, আর যে build শুরু করে তার অধিকার build-এর command-এ যায় না।

## Question 10

Application উত্তর দেয়, কিন্তু চাওয়া path-টি চেনে না, তাই pod কখনো ready হয় না আর Service সেটিকে বাদ রাখে। Tag ভুল হলে `ImagePullBackOff` দেখা যেত, আর container চলত না। Memory কম হলে restart হয়, কিন্তু এখানে একটিও নেই। আরও replica দিলে সেগুলোর path-ও একই রকম ভুল হতো।

## Question 11

Environment variable ঠিক হয় container শুরু হওয়ার সময়, তাই বদলে না দেওয়া পর্যন্ত চলমান pod পুরোনো মানই রাখে। Restart সেগুলো ধাপে ধাপে বদলে দেয়। Undo Deployment-এর আগের একটি version-এ ফেরে। Secret-ও ConfigMap-এর মতো একই মুহূর্তে পড়া হতো। Liveness probe application যাচাই করে, setting সম্পর্কে কিছু জানে না।

## Question 12

Table-এর ক্ষেত্রে `!Ref` নাম ফেরত দেয়, আর policy-তে লাগে ARN, যা `!GetAtt` attribute হিসেবে পড়ে। `!Sub`-এর লেখাটি আবার সেই নামই বসায়। Import অন্য stack-এর export করা output পড়ে। Mapping হলো template-এর ভেতরে মানের একটি স্থির তালিকা, তৈরি হওয়া resource সম্পর্কে কিছু জানে না।

## Question 13

Service তার pod খুঁজে পায় label দিয়ে, আর এটি যে label খোঁজে তা কোনো pod-এ নেই, তাই address-এর তালিকা খালি। Port আগেই ঠিক আছে: client 80 ব্যবহার করে, আর application 8080-এ শোনে। Port ভুল হলেও তালিকায় pod-গুলো থাকত। Pod-গুলো ready, তাই কারণ probe নয়।

## Question 14

তখন variable-এ গোপন কিছু থাকে না, আর function চলার সময় ঠিক একটি secret-এর permission দিয়ে key পড়ে। পুরোনো key বদলে ফেলা উচিত, কারণ অনেকেই তা দেখতে পেত। নাম বদলালেও মান দেখা যায়। সব secret-এ সব action-এর permission অনেক বেশি বিস্তৃত, আর log-এ key লিখলে আরেকটি ফাঁস তৈরি হয়।

## Question 15

Role pod-কে অস্থায়ী credentials দেয়, তাই রক্ষা করার বা বদলানোর মতো কোনো দীর্ঘমেয়াদি key থাকে না। Secret পড়তে পারে এমন সবার কাছে তার মান শুধু Base64 লেখা, আর encoding মানে encryption নয়। ConfigMap তো secret-এর জন্য তৈরিই নয়। Image-এ রাখলে যে pull করতে পারে সে-ই key পড়তে পারে।

## Question 16

EKS Auto Mode-এ AWS control plane-এর সঙ্গে node-ও সামলায়, আর cluster-টি সাধারণ Kubernetes-ই থাকে। নিজের AMI ব্যবহার করলে node ও তার update-এর দায়িত্ব company-রই থাকে। ECS Kubernetes manifest পড়ে না। সাধারণ instance-এ Kubernetes চালালে company-কে সবকিছু নিজেই চালাতে হয়।

## Question 17

CloudFront signed URL একটি ফাইলের শুরুর সময়, মেয়াদ ও IP range সীমিত করতে পারে। S3 presigned URL-এ শুধু মেয়াদ থাকে, আর তা সঙ্গে সঙ্গে সব জায়গা থেকে কাজ করে। Rate-based rule request-এর সংখ্যা সীমিত করে, ফাইল কখন পাওয়া যাবে তা নয়। Guest access দিলে app আছে এমন সবার জন্য ফাইল খুলে যেত।

## Question 18

Deadline শুধু সমস্যাটি জানায়, Kubernetes নিজে থেকে rollback করে না, তাই কাউকে undo শুরু করতে হয়। Amazon ECS-এ circuit breaker এটি নিজে থেকে করতে পারে। যে pod কখনো ready হয় না, বেশি সময় দিলেও তার লাভ নেই। Service না থাকলে পুরোনো pod-ও traffic হারাত।

## Question 19

কোন pod Fargate-এ চলবে তা ঠিক করে Fargate profile, আর নতুন namespace-এর সঙ্গে কোনো profile মেলে না। অন্য কোনো node নেই, তাই pod-টির যাওয়ার জায়গা নেই। Request বাড়ালে তার জন্য জায়গা তৈরি হয় না। Agent-টি node-এ IAM permission-এর কাজ করে, আর Service pod-কে address দেয়, চালু করে না।

## Question 20

Content-based deduplication 5 মিনিটের মধ্যে একই body-কে একটি message ধরে, তাই দ্বিতীয় বিক্রিটি বাদ পড়ে। প্রতিটি বিক্রির আলাদা ID থাকলে শুধু সত্যিকারের পুনরাবৃত্তি বাদ যায়। Group ক্রম নিয়ন্ত্রণ করে, আর দুটি বিক্রিই তো একই ধরনের পণ্যের। Visibility timeout ও long polling message নেওয়ার সময় কাজ করে, অথচ দ্বিতীয় message queue-এ ঢোকেইনি।

## Question 21

`maxSurge` 10-এর 20% = 2টি বাড়তি pod দেয়, তাই সর্বোচ্চ 12টি। `maxUnavailable` 10-এর 10% = 1টি pod কম থাকতে দেয়, তাই সর্বনিম্ন 9টি। 11 ও 8 আসে মান দুটি গুলিয়ে ফেললে। সীমা 20টি pod হতে 100% surge লাগত, আর সীমা 10টি হতে কোনো surge থাকা চলত না।

## Question 22

Rotation নতুন key material যোগ করে ও পুরোনোটি রেখে দেয়, আর প্রতিটি ciphertext-এর জন্য KMS ঠিকটি বেছে নেয়। Key ID ও ARN একই থাকে, তাই application-এ কোনো পরিবর্তন লাগে না। Waiting period থাকে শুধু key মুছলে। পুরোনো material-এর মেয়াদ শেষ হয় না, আর rotation-এর জন্য কখনো পুরোনো data আবার encrypt করতে হয় না।

## Question 23

Startup probe সফল না হওয়া পর্যন্ত অন্য probe অপেক্ষা করে, তাই ধীর শুরু মেনে নেওয়া হয়, আর application প্রস্তুত হলেই liveness probe শুরু হয়। স্থির 180 সেকেন্ডের delay দিলে দ্রুত শুরু হওয়া application দুই মিনিটের বেশি নজরের বাইরে থাকত। Readiness probe কখনো আটকে যাওয়া container আবার চালু করে না। 180 সেকেন্ডের period সমস্যা ধরে অনেক দেরিতে।

## Question 24

Fargate-এ pod execution role image pull করে, অনেকটা Amazon ECS-এর task execution role-এর মতো। Service account-এর role চলমান application-এর call-এর জন্য, আর container এখনো শুরুই হয়নি। Developer শুধু manifest পাঠায়। Node role image pull করে EC2 node-এ, আর এই cluster-এ তা নেই।

## Question 25

PrivateLink-এ team B নিজের VPC-তে একটি interface endpoint পায়, যা শুধু এই একটি service-এ নিয়ে যায়, address range মিলে গেলেও। একই range হলে peering কাজ করে না, আর তা পুরো network যুক্ত করত। Gateway endpoint আছে শুধু S3 ও DynamoDB-র জন্য। NAT gateway ও public address public পথ ব্যবহার করে।

## Question 26

IRSA Fargate-এর pod-এ কাজ করে, আর প্রতিটি service account-কে অস্থায়ী credentials-সহ নিজের role দেয়। EKS Pod Identity-র প্রতিটি node-এ একটি agent লাগে, তাই এটি Fargate pod সমর্থন করে না। এই cluster-এ EC2 node নেই, আর node role হলে তা এমনিতেও সব pod ভাগ করত। Access key একটি দীর্ঘমেয়াদি credential।

## Question 27

CodeDeploy function-এর return value পড়ে না। এটি status-এর call-এর জন্য অপেক্ষা করে, আর এক ঘণ্টার মধ্যে তা না এলে deployment ব্যর্থ হয়। Function দুই সেকেন্ডেই শেষ হয়েছে, তাই সমস্যা তার timeout নয়। `ValidateService` hook EC2 deployment-এর, আর এখানে API Gateway-র কোনো ভূমিকা নেই।

## Question 28

প্রতিটি node-এর agent credentials দেয়, আর association বলে কোন service account কোন role পাবে। OIDC provider লাগে অন্য পদ্ধতি IRSA-র জন্য। Node role-এ policy দিলে node-এর সব pod access পেত। ConfigMap-এ রাখা অস্থায়ী credentials-এর মেয়াদ দ্রুত শেষ হয়, আর অন্যরাও তা পড়তে পারে।

## Question 29

কোনো pod কম থাকার অনুমতি না থাকলে Kubernetes পুরোনোটি থামানোর আগে নতুন pod চালু করে, আর load শেষ না হওয়া পর্যন্ত readiness probe traffic দূরে রাখে। খুব কড়া liveness probe এমন pod-ও আবার চালু করত, যা তখনো load হচ্ছে। Surge না থাকলে আগে 4টি pod-এর একটিকে থামতে হয়। Deadline শুধু ঠিক করে আটকে যাওয়া rollout কখন জানানো হবে।

## Question 30

Readiness probe ব্যর্থ হলে pod-কে Service থেকে সরিয়ে নেওয়া হয়, আর probe সফল হলে তা restart ছাড়াই ফিরে আসে। Liveness probe ব্যর্থ হলে container আবার চালু হয়, আর index হারিয়ে যায়। Startup probe চলে শুধু application প্রথমবার চালু হওয়া পর্যন্ত। Container শেষ করে দিলেও index হারায়।
