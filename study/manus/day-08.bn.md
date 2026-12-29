# দিন 8: developer-দের জন্য IAM

**Domain:** Security (26%)

কে, কোন resource-এ, কী করতে পারবে তা ঠিক করে IAM। পরীক্ষার চার ভাগের এক ভাগ security, আর এর অনেক প্রশ্নে আসলে একটিই দক্ষতা লাগে: একটি request কেন allowed বা denied হলো তা বের করা।

## Objectives

- [ ] user, group, role এবং role-এর দুই ধরনের policy ব্যাখ্যা করা
- [ ] একাধিক policy একসঙ্গে থাকলে ফল কী হবে তা বের করা
- [ ] role দিয়ে cross-account access সেট করা
- [ ] Lambda, ECS ও CI/CD pipeline কোনটি কোন role ব্যবহার করে তা বলা
- [ ] অতিরিক্ত permission বদলে least privilege প্রয়োগ করা

## Core concepts

### Identity

| Identity | এটি কী | কোথায় ব্যবহার করবেন |
| --- | --- | --- |
| Root user | account-এর মালিক, যার সম্পূর্ণ access আছে | প্রায় কোথাও নয়। MFA দিয়ে সুরক্ষিত রাখুন। |
| User | long-term credentials-সহ একজন ব্যক্তি বা একটি program | বিরল ক্ষেত্রে, যেখানে role ব্যবহার করা যায় না |
| Group | একই policy ভাগ করে নেওয়া একদল user | user পরিচালনা করতে। policy-তে group কখনো principal হতে পারে না। |
| Role | সীমিত সময়ের জন্য assume করা permission | অ্যাপ্লিকেশন, AWS service, অন্য account এবং sign in করা কর্মী |

> কোনো উত্তরে access key যদি code-এ, EC2 instance-এ বা repository-তে রাখা হয়, তবে যে উত্তরে **role** ব্যবহার করা হয়েছে সেটি খুঁজুন।

### Role-এর দুটি দিক

```flow
**Trust policy:** কে এই role assume করতে পারবে?
AWS STS **temporary credentials** ফেরত দেয়
**Permissions policy:** role-টি কী করতে পারবে?
```

এই trust policy Lambda-কে একটি role assume করতে দেয়:

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": { "Service": "lambda.amazonaws.com" },
    "Action": "sts:AssumeRole"
  }]
}
```

এই permissions policy একটি table-এ দুটি action allow করে:

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Action": ["dynamodb:PutItem", "dynamodb:Query"],
    "Resource": "arn:aws:dynamodb:ap-southeast-2:111122223333:table/dva-notes"
  }]
}
```

### Policy-র ধরন

| Policy | কিসের সঙ্গে যুক্ত | access দেয়? |
| --- | --- | --- |
| Identity-based | user, group বা role | হ্যাঁ |
| Resource-based | কোনো resource, যেমন bucket, queue, key বা function। এতে একটি **principal**-এর নাম থাকে। | হ্যাঁ |
| Permissions boundary | user বা role | না। identity-based policy সর্বোচ্চ কতটুকু allow করতে পারবে, তা ঠিক করে। |
| Session policy | role-এর একটি session | না। ওই session-এর permission আরও সীমিত করে। |
| Service control policy (SCP) | AWS Organizations-এর account বা unit | না। account সর্বোচ্চ কতটুকু allow করতে পারবে, তা ঠিক করে। |

### AWS কীভাবে সিদ্ধান্ত নেয়

```flow
প্রযোজ্য কোনো policy-তে কি **explicit deny** আছে?
হ্যাঁ: **denied** | না: পরের ধাপে যান
SCP, boundary বা session policy থাকলে, সেগুলোর সবই কি এটি অনুমোদন করে?
না: **denied** | হ্যাঁ: পরের ধাপে যান
কোনো identity-based বা resource-based policy কি এটি **allow** করে?
হ্যাঁ: **allowed** | না: **denied** (implicit deny)
```

এটি সরল করা রূপ। একই account-এ কিছু resource-based policy সরাসরি একটি role session-কে access দিতে পারে, boundary-তে যা-ই থাকুক। পরীক্ষার জন্য তিনটি নিয়ম মনে রাখুন:

- **explicit deny সব সময় জেতে**।
- কোনো কিছু allow না করলে সবই denied।
- boundary থাকলে ফল হয় boundary ও identity-based policy-র **মিল থাকা অংশটুকু**।

**উদাহরণ:** একটি role-এর policy S3 ও DynamoDB allow করে। তার boundary allow করে S3 ও SQS। role-টি **শুধু S3** ব্যবহার করতে পারবে। DynamoDB boundary-র বাইরে, আর SQS-এর permission কোনো কিছুই দেয়নি।

### একই account, নাকি cross-account?

| | একই account | ভিন্ন account |
| --- | --- | --- |
| কোথায় allow থাকতে হবে | identity-based **অথবা** resource-based policy-তে | **দুই** দিকেই |
| ব্যতিক্রম | KMS key ও role trust policy-র অনুমতি সব সময়ই লাগে | নেই |

**role দিয়ে cross-account access:**

```flow
account B একটি role তৈরি করে, যা account A-কে trust করে
account A তার user বা role-কে ওই role-এর ওপর `sts:AssumeRole` call করতে দেয়
caller temporary credentials পায়
caller account B-তে **শুধু** ওই role-এর permission নিয়ে কাজ করে
```

role-টি ব্যবহার করার সময় caller তার আসল permission ছেড়ে দেয়। একই request-এ যদি এক account থেকে পড়ে অন্য account-এ লিখতে হয়, তবে resource-based policy বেশি সহজ হতে পারে।

বাইরের কোনো কোম্পানিকে access দিতে হলে trust policy-তে একটি **external ID** যোগ করুন। এটি confused deputy সমস্যা ঠেকায়, যেখানে কৌশলে কোনো third party-কে দিয়ে অন্য কারও হয়ে আপনার role ব্যবহার করানো হয়।

### STS-এর তথ্য

| বিষয় | মান |
| --- | --- |
| `AssumeRole` session | default 1 ঘণ্টা, 15 মিনিট থেকে role-এর সর্বোচ্চ সীমা পর্যন্ত |
| role-এর সর্বোচ্চ session | default 1 ঘণ্টা, 12 ঘণ্টা পর্যন্ত সেট করা যায় |
| Role chaining (একটি role আরেকটি role assume করে) | সর্বোচ্চ 1 ঘণ্টা |
| আপনি কোন identity তা দেখা | `aws sts get-caller-identity`, এতে কোনো permission লাগে না |
| Temporary credentials | access key, secret key **এবং session token** |

### Compute ও pipeline-এর role

| Workload | Role | Trusted principal |
| --- | --- | --- |
| Lambda | Execution role | `lambda.amazonaws.com` |
| ECS-এর অ্যাপ্লিকেশন code | Task role | `ecs-tasks.amazonaws.com` |
| ECS-এর setup-এর কাজ | Task execution role | `ecs-tasks.amazonaws.com` |
| EC2 | instance profile-এ থাকা role | `ec2.amazonaws.com` |
| CodeBuild | Service role | `codebuild.amazonaws.com` |
| GitHub Actions ও এ ধরনের tool | OpenID Connect (OIDC) দিয়ে assume করা role | OIDC provider, শুধু আপনার repository-র জন্য সীমিত |

function তৈরি করতে তার role-এর ওপর **`iam:PassRole`**-ও লাগে। এর ফলে কেউ নিজের যা ক্ষমতা আছে, তার চেয়ে বেশি ক্ষমতা কোনো service-কে দিতে পারে না।

### Least-privilege policy লেখা

- action ও ARN নির্দিষ্ট করে লিখুন। `"Action": "*"` ও `"Resource": "*"` এড়িয়ে চলুন।
- **condition** যোগ করুন, যেমন service access-এর জন্য `aws:SourceArn`, বা আপনার organisation-এর জন্য `aws:PrincipalOrgID`।
- কোন action কোন resource ব্যবহার করে তা যাচাই করুন। `s3:ListBucket`-এর জন্য **bucket** ARN লাগে। `s3:GetObject`-এর জন্য **object** ARN লাগে, যার শেষে `/*` থাকে।
- **policy variable** প্রত্যেক user-কে নিজের আলাদা জায়গা দেয়, যেমন `home/${aws:username}/*`।

| Tool | কী করে |
| --- | --- |
| IAM policy simulator | আসল request না পাঠিয়েই দেখায়, একটি policy কোনো action allow করত কি না |
| Access Analyzer policy validation | error, warning ও অতিরিক্ত broad statement খুঁজে বের করে |
| Access Analyzer policy generation | CloudTrail-এ থাকা আগের কার্যকলাপ থেকে policy-র খসড়া তৈরি করে |
| Last accessed information | কোন permission ব্যবহার হয়নি তা দেখায় |

## Exam traps and keywords

| প্রশ্নে যা দেখবেন | যা ভাববেন |
| --- | --- |
| "Application on EC2 needs AWS access" | Instance role, কখনো access key নয় |
| "Third-party company needs access" | external ID-সহ cross-account role |
| "Developers can create roles but not exceed a limit" | Permissions boundary |
| "Not authorized to perform `iam:PassRole`" | caller-কে ওই role pass করার permission দিন |
| "Allowed in the policy but still denied" | explicit deny, SCP, boundary বা key policy |
| "Which identity is this CLI using?" | `aws sts get-caller-identity` |

- **ফাঁদ: boundary বা SCP access দেয়।** এগুলো শুধু সীমা ঠিক করে।
- **ফাঁদ: role কী করতে পারবে, তার তালিকা থাকে trust policy-তে।** সেখানে থাকে কে role-টি assume করতে পারবে।
- **ফাঁদ: cross-account access-এর জন্য caller-এর account-এ allow থাকলেই যথেষ্ট।** অন্য account-কেও allow করতে হবে।
- **ফাঁদ: বেশি নির্দিষ্ট allow একটি সাধারণ deny-কে হারিয়ে দেয়।** যেকোনো explicit deny-ই জেতে।

## Hands-on lab

Day 7-এর project রেখে দিয়ে থাকলে সেটি ব্যবহার করুন। না রাখলে, role আছে এমন যেকোনো function দিয়েই চলবে। IAM ও STS-এর কোনো খরচ নেই।

- [ ] প্রথম সপ্তাহের role-গুলোর policy-র তালিকা দেখুন। action বা resource-এ থাকা প্রতিটি `*` লিখে রাখুন।
- [ ] সেগুলোর বদলে Day 7-এর permission table থেকে নির্দিষ্ট action ও ARN বসান। অ্যাপ্লিকেশনটি আবার test করুন।
- [ ] `aws accessanalyzer validate-policy --policy-type IDENTITY_POLICY --policy-document file://policy.json` চালান এবং এটি যেসব সমস্যা জানায় সেগুলো ঠিক করুন।
- [ ] ARN-এর জায়গায় নিজেরটি বসিয়ে একটি allowed ও একটি denied action simulate করুন:

```bash
aws iam simulate-principal-policy \
  --policy-source-arn arn:aws:iam::111122223333:role/dva-notes-role \
  --action-names dynamodb:PutItem dynamodb:DeleteTable \
  --resource-arns arn:aws:dynamodb:ap-southeast-2:111122223333:table/dva-notes \
  --query "EvaluationResults[].[EvalActionName,EvalDecision]" --output table
```

- [ ] `dva-reader` নামে একটি role তৈরি করুন। এটি আপনার নিজের CLI identity-কে trust করবে এবং table-টির ওপর শুধু `dynamodb:Query` allow করবে।
- [ ] `aws sts get-caller-identity` চালান। role-টি assume করে আবার চালান, আর ARN দুটি মিলিয়ে দেখুন:

```bash
aws configure set role_arn arn:aws:iam::111122223333:role/dva-reader --profile dva-reader
aws configure set source_profile default --profile dva-reader
aws sts get-caller-identity --profile dva-reader
```

- [ ] `--profile dva-reader` দিয়ে একটি query চালান, তারপর একটি item delete করার চেষ্টা করুন। error message-টি পড়ুন: এতে action, resource এবং কোন ধরনের policy নেই তা লেখা থাকে।
- [ ] পরিষ্কার করুন: `dva-reader` role এবং `~/.aws/config` থেকে তার profile delete করুন।

## Flashcards

- policy evaluation-এ সব সময় কী জেতে? :: explicit deny।
- trust policy কী নিয়ন্ত্রণ করে? :: কে role-টি assume করতে পারবে।
- permissions boundary কী করে? :: identity-based policy সর্বোচ্চ কতটুকু allow করতে পারবে তা ঠিক করে। এটি নিজে কোনো access দেয় না।
- cross-account access-এর জন্য কী দরকার? :: দুই account-এই allow।
- external ID কী ঠেকায়? :: third-party access-এর ক্ষেত্রে confused deputy সমস্যা।
- role chaining হলে একটি session কতক্ষণ চলতে পারে? :: সর্বোচ্চ এক ঘণ্টা।
- কোন permission থাকলে আপনি একটি service-কে role দিতে পারেন? :: `iam:PassRole`।
- temporary credentials-এর তিনটি অংশ কী কী? :: Access key ID, secret access key ও session token।
- `s3:ListBucket` কোন ARN ব্যবহার করে? :: bucket-এর ARN, `/*` ছাড়া।
- GitHub Actions-এর কীভাবে AWS access পাওয়া উচিত? :: কোনো key জমা না রেখে, OIDC-র মাধ্যমে একটি role assume করে।
- policy simulator কি আসল request পাঠায়? :: না। তাই live environment-এও test করুন।

## Sources

- [IAM policy evaluation logic](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_evaluation-logic.html)
- [Cross-account policy evaluation](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_evaluation-logic-cross-account.html)
- [Permissions boundaries](https://docs.aws.amazon.com/IAM/latest/UserGuide/access_policies_boundaries.html)
- [Ways to assume a role](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_manage-assume.html)
- [AssumeRole API](https://docs.aws.amazon.com/STS/latest/APIReference/API_AssumeRole.html)
- [Passing a role to a service](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_use_passrole.html)
- [IAM policy simulator](https://docs.aws.amazon.com/IAM/latest/UserGuide/access_policies_testing-policies.html)
- [Access Analyzer policy validation](https://docs.aws.amazon.com/IAM/latest/UserGuide/access-analyzer-policy-validation.html)

## Question 1

**Domain:** Security
**Topic:** Permissions boundaries

একটি role-এর identity-based policy Amazon S3 ও Amazon SQS-এর সব action allow করে। এর permissions boundary Amazon S3 ও Amazon DynamoDB-র সব action allow করে। আর কোনো policy প্রযোজ্য নয়।

role-টি কোন কোন service ব্যবহার করতে পারবে?

- A. Amazon S3, Amazon SQS ও Amazon DynamoDB
- B. Amazon S3 ও Amazon SQS
- C. শুধু Amazon S3
- D. Amazon S3 ও Amazon DynamoDB

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** ফল হলো identity-based policy ও boundary-র মিল থাকা অংশ, অর্থাৎ S3। policy SQS allow করে, কিন্তু boundary করে না। boundary-তে DynamoDB আছে, কিন্তু boundary নিজে access দেয় না, আর কোনো policy-ও এটি allow করে না।

</details>

## Question 2

**Domain:** Security
**Topic:** Cross-account access

account A-র একটি অ্যাপ্লিকেশনকে account B-র একটি bucket থেকে object পড়তে হবে। account A-র role-এ ওই bucket-এর জন্য `s3:GetObject` আগে থেকেই allow করা আছে, তবু request denied হচ্ছে।

কী করা উচিত?

- A. account B-র bucket policy-তে এমন একটি statement যোগ করা, যা account A-র role-কে allow করে
- B. account A-র role-এ S3-র জন্য একটি permissions boundary যোগ করা
- C. account A-তে একই permission-সহ দ্বিতীয় একটি identity-based policy যুক্ত করা
- D. role-এর trust policy account B-র bucket-এ copy করা

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** cross-account access-এর জন্য দুই দিকেই allow লাগে, আর account B এখনো তা দেয়নি। boundary শুধু permission সীমিত করে। account A-তে দ্বিতীয় policy দিলে আগে থেকেই যা allow করা আছে, তারই পুনরাবৃত্তি হয়। trust policy থাকে role-এর সঙ্গে এবং কে সেটি assume করতে পারবে তা নিয়ন্ত্রণ করে, তাই এটি bucket-এ কাজ করে না।

</details>

## Question 3

**Domain:** Security
**Topic:** iam:PassRole

একজন developer Lambda function তৈরি করতে পারেন। কিন্তু আগে থেকে থাকা একটি execution role দিয়ে function তৈরি করতে গেলে তা ব্যর্থ হয়, আর error-এ `iam:PassRole`-এর উল্লেখ থাকে।

সবচেয়ে নিরাপদ (MOST secure) সমাধান কোনটি?

- A. developer-কে IAM-এর সম্পূর্ণ access দেওয়া
- B. role-এর trust policy-তে developer-কে যোগ করা
- C. function-এর environment-এ developer-এর access key রেখে function-টি তৈরি করা
- D. developer-কে শুধু ওই role-এর ARN-এর ওপর `iam:PassRole` allow করা

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** কোনো service-কে role pass করতে `iam:PassRole` লাগে, আর একটি ARN-এ সীমিত রাখলে least privilege বজায় থাকে। IAM-এর সম্পূর্ণ access দিলে দরকারের চেয়ে অনেক বেশি কিছু allow হয়ে যেত। কে role assume করতে পারবে তা নিয়ন্ত্রণ করে trust policy, আর এখানে role-টি assume করে Lambda। function-এ রাখা access key হলো long-term credentials, যা ফাঁস হতে পারে।

</details>

## Question 4

**Domain:** Security
**Topic:** CI/CD credentials

একটি GitHub Actions workflow একজন IAM user-এর access key ব্যবহার করে AWS-এ deploy করে। key-গুলো repository secret হিসেবে রাখা আছে। security team সব long-term credentials সরিয়ে ফেলতে চায়।

developer-এর কোন সমাধান ব্যবহার করা উচিত?

- A. একটি scheduled job দিয়ে প্রতিদিন access key rotate করা
- B. একটি OIDC identity provider এবং repository-টিকে trust করে এমন একটি role configure করা
- C. access key-গুলো repository-র একটি encrypted ফাইলে সরিয়ে নেওয়া
- D. MFA চালু রেখে root user-এর access key ব্যবহার করা

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** OIDC থাকলে workflow প্রতিবার চলার সময় তার token-এর বদলে temporary credentials নেয়, তাই কোনো AWS key জমা থাকে না। trust policy-তে access শুধু সঠিক repository ও branch-এ সীমিত রাখা উচিত। rotate করা বা encrypt করা key-ও long-term credentials-ই থাকে। automation-এর জন্য root user-এর key কখনোই ব্যবহার করা উচিত নয়।

</details>

## Question 5

**Domain:** Security
**Topic:** S3 permissions

একটি role-কে `amzn-s3-demo-bucket` bucket-এর ভেতরের তালিকা দেখতে এবং এর যেকোনো object download করতে হবে।

`s3:ListBucket` ও `s3:GetObject`-এর জন্য policy-তে কোন কোন resource উল্লেখ করা উচিত? (Select TWO.)

- A. `s3:ListBucket`-এর জন্য `arn:aws:s3:::amzn-s3-demo-bucket/*`
- B. `s3:ListBucket`-এর জন্য `arn:aws:s3:::amzn-s3-demo-bucket`
- C. `s3:GetObject`-এর জন্য `arn:aws:s3:::amzn-s3-demo-bucket`
- D. `s3:GetObject`-এর জন্য `arn:aws:s3:::*`
- E. `s3:GetObject`-এর জন্য `arn:aws:s3:::amzn-s3-demo-bucket/*`

<details>
<summary>Answer</summary>

**Answer:** B, E

**Explanation:** তালিকা দেখা bucket-এর ওপর একটি action, তাই এতে bucket-এর ARN লাগে। পড়া object-এর ওপর একটি action, তাই এতে `/*`-সহ ARN লাগে। দুটি অদলবদল করলে দুই action-ই denied থাকে। সব bucket-এর জন্য wildcard দিলে download করা যেত, কিন্তু least privilege ভঙ্গ হতো।

</details>
