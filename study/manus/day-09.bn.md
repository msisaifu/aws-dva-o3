# দিন 9: Cognito, API authorisation ও নিরাপদ access

**Domain:** Security (26%)

গতকালের বিষয় ছিল AWS-এর ভেতরের identity। আজকের বিষয় আপনার অ্যাপ্লিকেশনের user: তারা কীভাবে sign in করে, API কীভাবে তাদের যাচাই করে, আর নিজেদের AWS account ছাড়াই তারা কীভাবে private ফাইল পায়।

## Objectives

- [ ] Cognito user pool ও identity pool-এর মধ্যে সঠিকটি বেছে নেওয়া
- [ ] একটি API-র জন্য সঠিক authoriser বেছে নেওয়া
- [ ] S3 presigned URL-এর সঙ্গে CloudFront signed URL ও signed cookies-এর তুলনা করা
- [ ] AWS WAF কী সুরক্ষিত করতে পারে আর কী পারে না, তা বলা
- [ ] একটি request-এর প্রতিটি ধাপে কোন identity-কে authorise করা হয়, তার নাম বলা

## Core concepts

### User pool, নাকি identity pool?

| | User pool | Identity pool |
| --- | --- | --- |
| যে প্রশ্নের উত্তর দেয় | **আপনি কে?** (authentication) | **আপনি কোন কোন AWS resource ব্যবহার করতে পারেন?** (authorisation) |
| অ্যাপকে যা দেয় | Token (JWT) | Temporary AWS credentials |
| Feature | Sign-up, sign-in, MFA, password reset, group, social ও SAML sign-in | sign in করা user ও guest-দের জন্য role |
| কখন বেছে নেবেন | user-রা আপনার অ্যাপ্লিকেশন বা API-তে sign in করে | অ্যাপ সরাসরি S3-র মতো AWS service-কে call করে |

এ দুটি প্রায়ই একসঙ্গে ব্যবহার করা হয়:

```flow
user **user pool**-এ sign in করে
অ্যাপ JWT পায়
নিজের API call করতে: **API Gateway**-তে একটি token পাঠান | সরাসরি AWS call করতে: **identity pool**-এ ID token জমা দিয়ে credentials নিন
authoriser token যাচাই করে | STS একটি IAM role-এর temporary credentials ফেরত দেয়
```

### User pool-এর token

| Token | কী থাকে | কোন কাজে ব্যবহার করবেন | মেয়াদ |
| --- | --- | --- | --- |
| ID token | user কে: নাম, email, group | আপনার অ্যাপ ও identity pool | default 1 ঘণ্টা |
| Access token | user কী করতে পারে: scope ও group | API call authorise করা | default 1 ঘণ্টা |
| Refresh token | আপনার অ্যাপের পড়ার মতো কিছু নেই | নতুন ID ও access token নেওয়া | default 30 দিন, 60 মিনিট থেকে 10 বছর পর্যন্ত |

- JWT **sign করা থাকে, encrypt করা নয়**। যার হাতে এটি আছে, সে-ই পড়তে পারে। তাই এতে secret রাখবেন না।
- নিজে token যাচাই করলে এর signature, মেয়াদ, issuer, audience বা client ID এবং `token_use` যাচাই করুন।
- **Lambda trigger** দিয়ে এই flow নিজের মতো করে সাজানো যায়। যেমন, user যাচাই করতে pre sign-up, আর claim বদলাতে pre token generation ব্যবহার করুন।
- web ও mobile অ্যাপের জন্য **PKCE-সহ authorisation code flow** ব্যবহার করুন। public client কোনো client secret গোপন রাখতে পারে না।

### API authoriser বেছে নেওয়া

| Authoriser | API-র ধরন | caller কীভাবে নিজের পরিচয় প্রমাণ করে | কখন বেছে নেবেন |
| --- | --- | --- | --- |
| IAM | REST, HTTP, WebSocket | SigV4 দিয়ে request sign করে | caller-দের AWS credentials আছে |
| Cognito user pool | REST | user pool-এর token পাঠায় | আপনার user-রা Cognito-তে আছে |
| JWT | HTTP | Cognito-সহ যেকোনো OIDC provider-এর JWT পাঠায় | HTTP API-তে সহজ token যাচাই চান |
| Lambda | REST, HTTP, WebSocket | আপনার code যাচাই করতে পারে এমন যেকোনো কিছু | custom logic বা অন্য কোনো token format দরকার |

**Lambda authoriser:**

- **Token** authoriser একটি header পায়। **Request** authoriser অন্যান্য header, query string এবং আরও কিছু তথ্যও ব্যবহার করতে পারে।
- REST API-র জন্য এটি একটি **IAM policy** ফেরত দেয়। HTTP API-র জন্য এর বদলে শুধু একটি `isAuthorized` মান ফেরত দিতে পারে।
- ফলাফল **cache** করা যায়: REST API-তে default 300 সেকেন্ড, সর্বোচ্চ 3,600 সেকেন্ড। policy-তে মাত্র একটি path থাকলে, cache করা ফলাফল পরের path-টিকে ভুলভাবে deny করতে পারে।
- ঐচ্ছিক **context** আপনার backend-এ বিভিন্ন মান পাঠায়, যেমন tenant ID।

> REST API-তে Cognito authoriser ব্যবহার করলে, **access** token গ্রহণ করতে method-এ scope সেট করুন। scope না থাকলে API Gateway **ID** token আশা করে।

| Response | সাধারণত যা বোঝায় |
| --- | --- |
| 401 | token নেই, মেয়াদ শেষ, অথবা অবৈধ |
| 403 | caller-এর পরিচয় জানা আছে, কিন্তু তার অনুমতি নেই |

caller API-টি ব্যবহার করতে পারে কি না, authoriser তা যাচাই করে। **কিন্তু ডেটা যে তারই, তা আপনার code-কেই যাচাই করতে হবে।** user ID নিন যাচাই করা claim থেকে, কখনোই request body থেকে নয়:

```python
def handler(event, context):
    claims = event["requestContext"]["authorizer"]["claims"]    # REST API with Cognito
    user_id = claims["sub"]
```

### Private ফাইল: S3, নাকি CloudFront?

| | S3 presigned URL | CloudFront signed URL | CloudFront signed cookies |
| --- | --- | --- | --- |
| কিসে access দেয় | একটি object ও একটি operation | একটি ফাইল, অথবা একটি path pattern | একসঙ্গে অনেক ফাইল |
| কী দিয়ে sign করা হয় | AWS credentials | trusted key group-এর একটি private key | trusted key group-এর একটি private key |
| যা সীমিত করা যায় | মেয়াদ | মেয়াদ, শুরুর সময় ও IP range | মেয়াদ, শুরুর সময় ও IP range |
| কিসের জন্য বেছে নেবেন | সাধারণ upload ও download | বিশ্বজুড়ে একক ফাইল দ্রুত পৌঁছে দেওয়া | video streaming বা শুধু সদস্যদের জন্য রাখা অংশ |

private ফাইলের জন্য CloudFront ব্যবহার করলে bucket-টি private রাখুন, আর **origin access control (OAC)** দিয়ে শুধু distribution-টিকে allow করুন। নইলে user-রা CloudFront এড়িয়ে সরাসরি ফাইল নিতে পারে। OAC পুরোনো origin access identity (OAI)-এর জায়গা নিয়েছে।

যে credentials দিয়ে presigned URL sign করা হয়েছে, তার মেয়াদ শেষ হলে URL-টিও কাজ করা বন্ধ করে। তাই Lambda function-এর sign করা URL আপনার সেট করা সময়ের আগেই শেষ হয়ে যেতে পারে।

### AWS WAF

AWS WAF আপনার অ্যাপ্লিকেশনে পৌঁছানোর আগেই **HTTP request** filter করে। এর জন্য আপনি rule-সহ একটি **web ACL** যুক্ত করেন, console-এ যার নাম এখন protection pack।

| Rule | কিসের বিরুদ্ধে সুরক্ষা দেয় |
| --- | --- |
| Managed rule group | প্রচলিত আক্রমণ, যার মধ্যে SQL injection ও cross-site scripting আছে |
| Rate-based rule | একই উৎস থেকে অতিরিক্ত request |
| IP set বা geographic match | অবাঞ্ছিত address বা দেশ |

- এটি CloudFront, Application Load Balancer, API Gateway **REST** API, AppSync ও Cognito user pool-সহ আরও কিছু resource সুরক্ষিত করে।
- এটি **HTTP API-তে যুক্ত করা যায় না**। সামনে CloudFront রাখুন, অথবা REST API ব্যবহার করুন।
- CloudFront-এর জন্য web ACL অবশ্যই `us-east-1`-এ তৈরি করতে হবে।
- নতুন rule প্রথমে **Count** mode-এ চালান, যাতে দেখা যায় সেগুলো কী কী block করত।

| Service | কিসের বিরুদ্ধে সুরক্ষা দেয় |
| --- | --- |
| AWS WAF | ক্ষতিকর web request |
| AWS Shield | Denial-of-service (DDoS) আক্রমণ। Standard level বিনামূল্যে এবং নিজে থেকেই চালু থাকে। |
| Security group | port ও উৎস অনুযায়ী অবাঞ্ছিত network connection। এটি request-এর ভেতরটা পড়তে পারে না। |

## Exam traps and keywords

| প্রশ্নে যা দেখবেন | যা ভাববেন |
| --- | --- |
| "Sign-up and sign-in" | User pool |
| "Temporary AWS credentials for app users" বা "guest access" | Identity pool |
| "Validate a token from a third party with custom rules" | Lambda authoriser |
| "Block SQL injection" বা "limit requests by IP address" | AWS WAF |
| "Give subscribers access to many files" | CloudFront signed cookies |
| "Users must not bypass CloudFront" | OAC ও একটি private bucket |
| "Reduce calls to the Lambda authoriser" | Authoriser caching |

- **ফাঁদ: user pool AWS credentials দেয়।** সেটি identity pool-এর কাজ।
- **ফাঁদ: API key একটি API-কে সুরক্ষিত করে।** এটি শুধু usage limit-এর জন্য client-কে চিহ্নিত করে।
- **ফাঁদ: token বৈধ হলেই ডেটা ওই user-এর।** মালিকানা আপনার code-এ যাচাই করুন।
- **ফাঁদ: WAF থাকলে authorisation লাগে না।** এটি traffic filter করে, আপনার user-দের চেনে না।

## Hands-on lab

আপনি Day 7-এর API সুরক্ষিত করবেন। সেটি না রেখে থাকলে Lambda function-সহ যেকোনো REST API ব্যবহার করুন। এত ছোট test user pool বিনামূল্যে হওয়ার কথা, তবে বর্তমান মূল্য দেখে নিন। এই lab-এ WAF web ACL তৈরি করা হয় না, কারণ তার মাসিক খরচ আছে।

- [ ] email sign-in-সহ একটি user pool তৈরি করুন। সঙ্গে secret **ছাড়া** একটি app client তৈরি করুন, যা `ALLOW_USER_PASSWORD_AUTH` allow করে। এই flow শুধু এই পরীক্ষার জন্য।
- [ ] একজন user তৈরি করুন এবং `aws cognito-idp admin-set-user-password --permanent` দিয়ে একটি স্থায়ী password সেট করুন।
- [ ] `POST /notes`-এ একটি Cognito authoriser যোগ করে API deploy করুন। `GET /notes` আপাতত খোলা রাখুন।
- [ ] token ছাড়া `POST /notes` call করুন। 401 পাওয়ার কথা।
- [ ] একটি ID token নিন, তারপর সেটি দিয়ে API call করুন:

```bash
TOKEN=$(aws cognito-idp initiate-auth --auth-flow USER_PASSWORD_AUTH \
  --client-id "$CLIENT_ID" \
  --auth-parameters USERNAME="$EMAIL",PASSWORD="$PASSWORD" \
  --query AuthenticationResult.IdToken --output text)

curl -i -X POST "$API_URL/notes" -H "Authorization: $TOKEN" -d '{"text": "Signed in"}'
```

- [ ] function-টি বদলে `userId` হিসেবে `sub` claim ব্যবহার করুন, তারপর `GET /notes`-ও সুরক্ষিত করুন।
- [ ] দ্বিতীয় একজন user তৈরি করুন। যাচাই করুন, প্রত্যেক user শুধু নিজের note-ই দেখতে পায়।
- [ ] `aws s3 presign --expires-in 60` দিয়ে একটি attachment-এর জন্য 60 সেকেন্ডের presigned URL তৈরি করুন। এটি খুলুন, অপেক্ষা করুন, তারপর আবার চেষ্টা করুন।
- [ ] এই table-টি আপনার note-এ copy করুন এবং নিজের project অনুযায়ী শেষ column পূরণ করুন:

| ধাপ | যে identity যাচাই করা হচ্ছে | কে যাচাই করে | আপনার resource |
| --- | --- | --- | --- |
| Sign in | user-এর email ও password | User pool | |
| API call করা | user-এর ID token | API Gateway authoriser | |
| Function invoke করা | API Gateway | function-এর resource-based policy | |
| DynamoDB-তে লেখা | function-এর execution role | IAM | |
| S3-তে upload করা | যে role URL-টি sign করেছে | S3 ও IAM | |

- [ ] পরিষ্কার করুন: user pool delete করুন। বাকিগুলো Day 10-এর জন্য রেখে দিন, অথবা Day 7-এর তালিকা ধরে delete করুন।

## Flashcards

- user pool আপনার অ্যাপকে কী দেয়? :: Token (JWT), যা প্রমাণ করে user কে।
- identity pool আপনার অ্যাপকে কী দেয়? :: Temporary AWS credentials।
- কোন token দিয়ে নতুন token নেওয়া যায়? :: Refresh token।
- JWT কি encrypt করা থাকে? :: না। এটি sign করা থাকে, তাই পড়া যায়, কিন্তু বদলালে তা ধরা পড়ে।
- কোন ধরনের API-তে built-in JWT authoriser আছে? :: HTTP API।
- REST API-র Lambda authoriser কী ফেরত দেয়? :: একটি IAM policy ও একটি principal ID, সঙ্গে ঐচ্ছিক context।
- আপনার code user-এর ID কোথা থেকে নেবে? :: যাচাই করা token claim থেকে, কখনোই request body থেকে নয়।
- signed URL-এর বদলে signed cookies কখন বেছে নেবেন? :: যখন user-দের অনেক ফাইলে access দরকার।
- OAC কী করে? :: শুধু আপনার CloudFront distribution-কে একটি private S3 bucket পড়তে দেয়।
- AWS WAF কি HTTP API-তে যুক্ত করা যায়? :: না। এটি REST API সমর্থন করে, অথবা আপনি সামনে CloudFront রাখতে পারেন।
- CloudFront-এর জন্য WAF web ACL কোথায় তৈরি করতে হবে? :: `us-east-1`-এ।

## Sources

- [Cognito user pool tokens](https://docs.aws.amazon.com/cognito/latest/developerguide/amazon-cognito-user-pools-using-tokens-with-identity-providers.html)
- [Cognito refresh tokens](https://docs.aws.amazon.com/cognito/latest/developerguide/amazon-cognito-user-pools-using-the-refresh-token.html)
- [Cognito identity pools](https://docs.aws.amazon.com/cognito/latest/developerguide/cognito-identity.html)
- [Cognito authorisers for REST APIs](https://docs.aws.amazon.com/apigateway/latest/developerguide/apigateway-integrate-with-cognito.html)
- [Lambda authorisers for REST APIs](https://docs.aws.amazon.com/apigateway/latest/developerguide/apigateway-use-lambda-authorizer.html)
- [JWT authorisers for HTTP APIs](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-jwt-authorizer.html)
- [CloudFront signed URLs or signed cookies](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/private-content-choosing-signed-urls-cookies.html)
- [Restricting access to an S3 origin](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/private-content-restricting-access-to-s3.html)
- [Resources that AWS WAF protects](https://docs.aws.amazon.com/waf/latest/developerguide/how-aws-waf-works-resources.html)

## Question 1

**Domain:** Security
**Topic:** API authorisation

একটি কোম্পানির partner-রা একটি API Gateway REST API-তে request পাঠায়, সঙ্গে থাকে partner-এর নিজস্ব format-এর একটি token। কোম্পানির একটি service-কে প্রতিটি token যাচাই করতে হবে, এবং যাচাইয়ের সংখ্যা কম রাখতে হবে।

developer-এর কোন সমাধান ব্যবহার করা উচিত?

- A. scope-সহ একটি Cognito user pool authoriser
- B. caching চালু করা একটি Lambda authoriser
- C. একটি shared access key দিয়ে IAM authorisation
- D. প্রতিটি partner-এর জন্য একটি API key ও usage plan

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** অপ্রচলিত token যাচাই করার custom logic শুধু Lambda authoriser-ই চালাতে পারে, আর caching পরের request-গুলোতে একই ফলাফল আবার ব্যবহার করে। Cognito authoriser তার নিজের user pool-এর token গ্রহণ করে। shared access key একটি দীর্ঘমেয়াদি credential, আর এটি token যাচাই করে না। API key usage limit-এর জন্য client-কে চিহ্নিত করে, পরিচয় প্রমাণ করে না।

</details>

## Question 2

**Domain:** Security
**Topic:** CloudFront signed cookies

একটি training site Amazon CloudFront-এর মাধ্যমে video stream করে। প্রতিটি video শত শত ছোট ফাইল দিয়ে তৈরি। শুধু sign in করা সদস্যরাই video দেখতে পারবেন, এবং ফাইলগুলোর address বদলানো চলবে না।

developer-এর কী ব্যবহার করা উচিত?

- A. প্রতিটি video ফাইলের জন্য একটি S3 presigned URL
- B. প্রতিটি video ফাইলের জন্য একটি CloudFront signed URL
- C. একটি public S3 bucket, যেখানে ফাইলের নাম অনুমান করা কঠিন
- D. CloudFront signed cookies

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** signed cookies ফাইলের address না বদলেই অনেক ফাইলে access দেয়। signed URL ও presigned URL প্রতিটি address-এ একটি signature যোগ করে, ফলে প্রতিটি ফাইলের address বদলে যাবে। তা ছাড়া S3 presigned URL CloudFront-কেও এড়িয়ে যাবে। লুকানো নাম কোনো access control নয়, কারণ যার কাছে link আছে সে-ই তা ব্যবহার করতে পারে।

</details>

## Question 3

**Domain:** Security
**Topic:** Data ownership

একটি API Cognito authoriser ব্যবহার করে। Lambda function request body থেকে `userId` পড়ে এবং সেই user-এর order-গুলো ফেরত দেয়। একজন tester sign in করে মানটি বদলে দিয়ে অন্য একজন customer-এর order দেখতে পান।

developer-এর কী বদলানো উচিত?

- A. authoriser যে token claim যাচাই করেছে, সেখান থেকে user ID পড়া
- B. user pool-এর access token-এর মেয়াদ কমানো
- C. API-র stage-এ একটি AWS WAF web ACL যুক্ত করা
- D. request body-র `userId` মানটি AWS KMS দিয়ে encrypt করা

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** token-টি বৈধ, তাই authoriser request-টি যেতে দেয়। ত্রুটি হলো এমন একটি ID-কে বিশ্বাস করা, যা caller-এর নিয়ন্ত্রণে। claim বদলালে signature আর মেলে না। token-এর মেয়াদ কমালেও এটি সম্ভব থাকবে। WAF ক্ষতিকর request-এর ধরন খোঁজে, আর এই request দেখতে স্বাভাবিক। কোন user মানটি পাঠিয়েছে, encryption তা প্রমাণ করে না।

</details>

## Question 4

**Domain:** Security
**Topic:** AWS WAF

একটি API Gateway REST API-তে অল্প কয়েকটি IP address থেকে মিনিটে হাজার হাজার request আসছে, সঙ্গে SQL injection-এর চেষ্টাও হচ্ছে।

কোন সমাধানে operational overhead সবচেয়ে কম (LEAST)?

- A. Lambda function-এর security group-এ rule যোগ করা
- B. প্রতিটি address থেকে আসা request গোনে এমন একটি Lambda authoriser লেখা
- C. একটি rate-based rule ও একটি managed rule group-সহ web ACL যুক্ত করা
- D. API-টিকে VPC-র ভেতরের একটি private endpoint-এ সরানো

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** AWS WAF কোনো code ছাড়াই rule দিয়ে দুটি সমস্যাই সামলায়: rate-based rule প্রতিটি address-কে সীমিত করে, আর managed rule group SQL injection শনাক্ত করে। API Gateway function-এর security group-এর ভেতর দিয়ে সংযোগ করে না, আর security group request পরীক্ষা করতে পারে না। authoriser-এ request গুনতে হলে গোনার ও সেই সংখ্যা সংরক্ষণের ব্যবস্থা আপনাকেই তৈরি করতে হবে। private endpoint API-র সব public user-কে block করবে।

</details>

## Question 5

**Domain:** Security
**Topic:** Identity pools

একটি photo অ্যাপে sign in করার আগেই লোকজন Amazon S3-তে থাকা public ছবি দেখতে পারে। sign in করার পর তারা নিজের folder-এ upload-ও করতে পারে। অ্যাপটি সরাসরি S3 call করে।

developer-এর কোন পদক্ষেপগুলো নেওয়া উচিত? (Select TWO.)

- A. অ্যাপের ভেতরে একজন IAM user-এর access key রাখা
- B. পুরো bucket-টি সবার পড়া ও লেখার জন্য public করা
- C. একটি identity pool সেট করা, যার guest role public ছবিগুলো পড়তে পারে
- D. sign in করা user-দের জন্য এমন একটি role ব্যবহার করা, যার policy variable upload-কে user-এর নিজের folder-এ সীমিত রাখে
- E. user pool-এর refresh token Amazon S3-তে পাঠানো

<details>
<summary>Answer</summary>

**Answer:** C, D

**Explanation:** identity pool আলাদা আলাদা role-এর মাধ্যমে guest ও sign in করা user-দের temporary credentials দেয়, আর policy variable প্রত্যেক user-কে তার নিজের folder-এ সীমিত রাখে। অ্যাপের ভেতরে রাখা key বের করে নেওয়া যায়। যে bucket-এ যে কেউ লিখতে পারে, তার অপব্যবহার হতে পারে। S3-তে AWS credentials দিয়ে sign করা request লাগে, এটি refresh token গ্রহণ করে না।

</details>
