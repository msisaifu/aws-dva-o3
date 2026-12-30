# Day 13: AI-service security

Bangla explanations for `day-13.md`. The questions stay in English, like the real exam.

## Question 1

Bedrock-এর prompt বা answer দিয়ে AWS কিংবা model-এর provider কেউই base model train করে না, তাই বদলানোর মতো কোনো setting নেই। Opt-out-এর কোনো আবেদন নেই, দরকারও নেই। Guardrail content filter করে, আর KMS key ঠিক করে সংরক্ষিত ডেটা কে decrypt করতে পারবে। Training-এর সঙ্গে এগুলোর কোনো সম্পর্ক নেই।

## Question 2

Word filter হুবহু শব্দ মেলায়, আর তিনটি নির্দিষ্ট নামের জন্য এটুকুই যথেষ্ট। Denied topic হলো আপনার বর্ণনা করা একটি বিষয়ের জন্য, এতে বাজার নিয়ে নিরীহ প্রশ্নও আটকে যেতে পারে। Content filter ঘৃণা ও সহিংসতার মতো শ্রেণি দেখে। Grounding check উত্তরকে তার source-এর সঙ্গে মেলায়।

## Question 3

Streaming operation-গুলোর অনুমোদন হয় আলাদা action দিয়ে, `bedrock:InvokeModelWithResponseStream`। Converse-এর streaming operation-এর নামে আলাদা কোনো IAM action নেই। Function invoke করার permission তার caller-দের বিষয়, Bedrock-এর নয়। Model-এর তালিকা দেখার permission শুধু model সম্পর্কে তথ্য দেয়।

## Question 4

যে উত্তর source থেকে আসে না বা প্রশ্নের সঙ্গে মেলে না, contextual grounding check তা আটকায়। Sensitive information filter ব্যক্তিগত ডেটা খোঁজে। Prompt attack filter নির্দেশ বদলে দেওয়ার চেষ্টা খোঁজে, আর এখানে ব্যবহারকারীরা ভুল কিছু করছেন না। Denied topic দিলে assistant ভ্রমণ নিয়ে কথাই বলতে পারবে না।

## Question 5

`ApplyGuardrail` কোনো Bedrock model call না করেই যেকোনো text যাচাই করে, তাই অন্য কোথাও চলা model-এর সঙ্গেও কাজ করে। `guardrailConfig` parameter Bedrock-এর নিজের inference request-এর অংশ, container সেটি বুঝবে না। Role-এ permission থাকে, সেটি text filter করে না। AWS WAF ক্ষতিকর web request খোঁজে, guardrail-এর policy প্রয়োগ করে না।

## Question 6

`bedrock` endpoint model পরিচালনার জন্য, আর model call যায় `bedrock-runtime`-এ, যার এখানে কোনো private পথ নেই। Permission বা model access না থাকলে সঙ্গে সঙ্গে error আসে, timeout নয়। সঠিক endpoint থাকলে model call PrivateLink দিয়ে ঠিকই কাজ করে।

## Question 7

কে কখন Bedrock API call করেছে CloudTrail তা রেকর্ড করে, তবে prompt-এর text নয়। Amazon Inspector ঝুঁকিপূর্ণ package খোঁজে। Guardrail content সম্পর্কে জানায়, তাও শুধু যে request-এ সেটি ব্যবহার হয়েছে তার মধ্যে। Policy simulator দেখায় role কী করতে পারত, কী করেছে তা নয়।

## Question 8

Foundation model আপনার account-এর নয়, তাই এর ARN-এ account-এর ঘরটি খালি থাকে, আর এই statement কিছুর সঙ্গেই মেলে না। Action এই call-এর জন্য আগে থেকেই ঠিক আছে। Identity-based policy-তে principal থাকতে পারে না। Resource-এ যে model call হচ্ছে তার নাম থাকতে হয়, caller-এর নয়।

## Question 9

বিশ্বস্ত নির্দেশ থাকবে `system`-এ, আর অবিশ্বস্ত text থাকবে user message-এ, যাতে model সেটিকে ডেটা হিসেবে নিতে পারে। এরপর prompt attack filter নিয়ম বদলানোর অনেক চেষ্টা ধরে ফেলে। নিয়ম আবার লিখলেও দুই ধরনের text মিশেই থাকে; জায়গা অদলবদল করলে গ্রাহকের text বিশ্বস্ত জায়গাটি পায়। Encode করলে filter-এর কাছ থেকে text লুকানো পড়ে, অথচ model তা decode করে মেনে চলতে পারে।

## Question 10

Sensitive information filter-এ নিজের regex pattern দেওয়া যায়, আর mask করলে শুধু মিলে যাওয়া মানটি বদলায়। Block action দিলে ব্যবহারকারী পুরো উত্তরটাই হারাতেন। Word filter হুবহু শব্দ মেলায়, বদলাতে থাকা ছয়টি সংখ্যা নয়। Denied topic বিষয় নিয়ে কাজ করে, pattern চেনে না।

## Question 11

এটি indirect prompt injection। যে assistant email পাঠাতেই পারে না, তাকে কথা দিয়ে তা করানো যায় না, আর সারাংশের জন্য ওই tool লাগে না। System prompt-এর নির্দেশ কিছুটা সাহায্য করে, কিন্তু কোনো কিছুই তা মানতে বাধ্য করে না। Token-এর সীমা tool request থামায় না। বিশ্বস্ত site-এও ক্ষতিকর text থাকতে পারে, যেমন মন্তব্যে।

## Question 12

Cross-Region inference profile অন্য Region-এ request পাঠাতে পারে, কিন্তু সরাসরি model call করলে যে Region-এ call করা হয়েছে সেখানেই process হয়। Endpoint পথটিকে private করে, কিন্তু profile কোথায় request পাঠাবে তা বদলায় না। Retention হলো সংরক্ষণের বিষয়, কোথায় process হবে তার নয়। Mask করা prompt-ও Region-এর বাইরে যেত।

## Question 13

কিছু model অপব্যবহার ধরার জন্য সীমিত সময় ডেটা রাখে, আর mode `none` হলে Bedrock সেই model-গুলো block করে। Model invocation logging আপনার নিজের account-এর একটি ঐচ্ছিক feature, কোনো call-এর শর্ত নয়। এই mode policy বদলায় না, guardrail তৈরি বা প্রয়োগও করে না।

## Question 14

Model-এর output অবিশ্বস্ত, তাই code শুধু পরিচিত tool নেবে এবং প্রতিটি argument যাচাই করবে। এখন যেভাবে লেখা আছে, তাতে model ওই module-এর যেকোনো function-এর নাম দিতে পারে। Administrator-এর credentials ভুলের ক্ষতি আরও বাড়ায়; model-এর নিজের নিশ্চয়তাও একই prompt দিয়ে প্রভাবিত হতে পারে। Layer শুধু code কীভাবে package হবে তা বদলায়, কী গ্রহণ করবে তা নয়।

## Question 15

Sensitive information filter tool call যাচাই করে না, argument-ও নয়, ফলাফলও নয়; তাই application-কেই তা করতে হবে। Filter যে text দেখেই না, action বদলালে সেখানে কোনো প্রভাব পড়ে না। ঠিকানার তালিকা কখনও সম্পূর্ণ হয় না, আর সেটি অন্য ধরনের policy। নতুন version-ও একইভাবে কাজ করত।

## Question 16

AgentCore Runtime আলাদা microVM-এ session-গুলো আলাদা রাখে, কিন্তু কোন session ID আপনার কোন ব্যবহারকারীর তা জানতে পারে না, তাই backend-কেই যাচাই করতে হবে। বেশি memory দিলে access-এর কিছুই বদলায় না। Tester কোনো ক্ষতিকর prompt পাঠাননি যা filter ধরতে পারে। HTTPS আগে থেকেই পথে ID সুরক্ষিত রাখে, আর tester-এর হাতে মানটি এমনিতেই আছে।

## Question 17

Profile দিয়ে করা call-এর অনুমোদন যাচাই হয় profile-এর ওপর এবং যেসব Region-এ সেটি request পাঠাতে পারে তার প্রতিটির model-এর ওপর। Function এখানে caller, তাই এই action-এর resource নয়। VPC endpoint একটি network পথ, এই statement-এ লাগে না। Log group শুধু invocation logging-এর জন্য দরকার, যা অন্য role ব্যবহার করে।

## Question 18

Model আর ব্যবহারকারী কী দেখবে guardrail তা বদলায়, কিন্তু invocation log-এর input-এ আসল text থেকেই যায়। তাই যেখানে log জমা হয় সেখানে encryption, অল্প কয়েকজন পাঠক আর কম retention period দরকার। Guardrail উত্তরের পাশাপাশি prompt-ও যাচাই করে। Logging guardrail বন্ধ করে না, আর model যে মান পায়ইনি তা ফিরিয়ে আনতে পারে না।

## Question 19

বিস্তৃত allow-কে কেবল explicit deny-ই বাতিল করতে পারে, আর request-এ guardrail না থাকলে বা অন্যটি থাকলে সেটি প্রযোজ্য হতে হবে। শর্তযুক্ত allow কিছু যোগ করে না, কারণ অন্য policy তখনও সব call allow করে। শেষ দুটি guardrail ব্যবহারের permission নিয়ে। Guardrail বাদ দিয়ে করা model call তারা থামায় না।

## Question 20

AgentCore Policy agent-এর বাইরে, gateway-তে প্রতিটি tool call যাচাই করে; তাই একটি নিয়মেই সব team-এর কাজ হয়, আর ত্রুটিপূর্ণ agent তা এড়াতে পারে না। System prompt কথা দিয়ে এড়ানো যায়। প্রতিটি agent-এর code-এ যাচাই রাখলে সেই code-এর ওপরই নির্ভর করতে হয় যা ভুল হতে পারে, আর প্রতিটি team-কে তা আবার লিখতে হয়। Denied topic কথোপকথন filter করে, tool call-এর পরিমাণ কোনো সীমার সঙ্গে মেলায় না।

## Question 21

Handler setting-এর গঠন হলো file আর function, তাই নতুন file-এর নামের সঙ্গে সেটিও বদলাতে হবে। পুরোনো file দিয়ে layer বানালে ভুলটি চাপা পড়ে এবং code-এর দুটি copy থেকে যায়। Publish করা version একই ভুল setting স্থির করে রাখে। Lambda কীভাবে module খুঁজে পায়, timeout আর memory-র তাতে কোনো প্রভাব নেই।

## Question 22

সর্বোচ্চ item-এর option-টি output সীমিত করে, আর আরও item বাকি থাকলে একটি token দেয়। Page size শুধু প্রতিটি API call-এ কতগুলো item চাওয়া হবে তা বদলায়, তাই CLI তখনও সব কিছুই দেখাত। Pagination বন্ধ করলে প্রথম page আসে, যেখানে 20-এর অনেক বেশি object থাকতে পারে। Starting token আগের একটি তালিকা চালিয়ে যাওয়ার জন্য।

## Question 23

আগে থেকে থাকা object-এর metadata সম্পাদনা করা যায় না, তাই নতুন মান দিয়ে object-টি copy করতে হয়। Head request শুধু metadata পড়ে। Versioning পুরোনো copy রাখে, কিন্তু কোনো version-কে সম্পাদনাযোগ্য করে না। Lifecycle rule object সরায় বা মেয়াদ শেষ করে, metadata বদলাতে পারে না।

## Question 24

Item না থাকলে update সেটি তৈরি করে ফেলে, আর এই condition সেই ক্ষেত্রে write ফিরিয়ে দেয়। Put operation সব সময় পুরো item তৈরি বা প্রতিস্থাপন করে। Update-এর পরে পড়লে ভুল item দেখা যায়, কিন্তু তা ঠেকানো যায় না। উল্টো condition দিলে সব আসল order ফিরিয়ে দিত, শুধু না থাকাগুলোই গ্রহণ করত।

## Question 25

Encrypt করার সময় যে নাম ও মান দেওয়া হয়েছিল, decrypt করার সময় তা হুবহু মিলতে হয়, অথচ reader কিছুই পাঠাচ্ছে না। Permission না থাকলে বা grant এখনও সক্রিয় না হলে access error আসত। Encrypt করার permission reader-এর কাজে লাগে না। Rotation পুরোনো key material রেখে দেয় এবং context-এর ওপর কোনো প্রভাব ফেলে না।

## Question 26

JWT যার হাতে আছে সে-ই এর ভেতরের তথ্য decode করতে পারে, আর এটি browser-এর হাতেই থাকে। Pre token generation trigger দিয়ে claim যোগ করা যায়, তাই কারিগরি দিক থেকে পরিকল্পনাটি কাজ করত। Claim-এ কোনো পরিবর্তন হলে signature তা ধরিয়ে দেয়। ID token default হিসেবে এক ঘণ্টা থাকে, আর 30 দিন হলো refresh token-এর default।

## Question 27

Parameter দিলে service input-কে শুধু মান হিসেবেই ধরে, তাই তা statement-এর অংশ হতে পারে না। Encrypted input আর সংরক্ষিত tag-এর সঙ্গে মিলত না। Log আর alarm আক্রমণ ঘটে যাওয়ার পরে জানায়। সীমিত role কাজে লাগে, কিন্তু ব্যবহারকারী তখনও এই table-এ অন্যদের note পড়তে পারতেন।

## Question 28

HTTP API সর্বোচ্চ 30 সেকেন্ড অপেক্ষা করে, তাই লম্বা কাজ asynchronous-ভাবে চালাতে হবে, আর client আগেই একটি উত্তর পাবে। Function-এর নিজের timeout এখানে সীমা নয়, কারণ সেটি আগেই শেষ হচ্ছে। HTTP API-র integration timeout 30 সেকেন্ডের বেশি করা যায় না। Provisioned concurrency cold start দূর করে, কিন্তু 70 সেকেন্ডের কাজকে 30 সেকেন্ডের কম করে না।

## Question 29

Endpoint policy নির্দিষ্ট কিছু bucket-এ traffic সীমিত করতে পারে, আর সেটি IAM-এর সঙ্গে বাড়তি হিসেবে প্রযোজ্য। তাই শুধু VPC-র ভেতর দিয়ে যাওয়া request-ই deny হচ্ছে। Route না থাকলে বা security group বন্ধ থাকলে timeout দেখা যেত, আর একই পথে `reports` কাজ করছে। Gateway endpoint-এর NAT gateway লাগে না।

## Question 30

Temporary credentials-এর তিনটি অংশ থাকে, আর session token ছাড়া sign করা request বাতিল হয়। Trust policy ঠিক আছে, কারণ role-টি assume করা গেছে। Script যখন role ব্যবহার করে তখন caller-এর নিজের policy প্রযোজ্য হয় না। Session শেষ হয়নি, তাই আরও লম্বা session দিলে কিছু বদলাবে না।
