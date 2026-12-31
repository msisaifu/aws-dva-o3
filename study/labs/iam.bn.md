# IAM ও STS ল্যাব: শূন্য থেকে অ্যাডভান্সড

**Domains:** Security, Development with AWS Services, Troubleshooting and Optimization

এই ল্যাবে দুটি team, red ও blue, একই S3 bucket ব্যবহার করে, কিন্তু কেউ অন্য team-এর file দেখতে পারবে না। আপনি শুরু করবেন এমন একটি role দিয়ে, যা কিছুই করতে পারে না, তারপর ঠিক যতটুকু দরকার ততটুকু দেবেন। এরপর deny করবেন, সীমিত করবেন, tag দেবেন ও সর্বোচ্চ সীমা বসাবেন, আর শেষে একটি Lambda function-কে যেকোনো team-এর হয়ে কাজ করতে দেবেন। বারবার `AccessDenied` পাবেন, আর সেটি কী বলছে পড়তে শিখবেন। Code আছে **Python, Node.js ও Rust**-এ, আপনার পছন্দেরটি বেছে নিন।

```flow
**লেভেল 1 থেকে 3:** role, least privilege, আর explicit deny
**লেভেল 4 থেকে 6:** একটি session সীমিত করা, tag ব্যবহার, আর সর্বোচ্চ সীমা
**লেভেল 7:** প্রতিটি team-এর জন্য role বদলায় এমন একটি function
**লেভেল 8 থেকে 9:** বাইরের company, অন্য account, আর AWS SAM
```

## Objectives

- [ ] Role-এর দুটি দিক ব্যাখ্যা করা, এবং একটি role assume করা
- [ ] Least-privilege policy লেখা, এবং সঠিক resource ARN বেছে নেওয়া
- [ ] `AccessDenied` message পড়ে কোন policy দায়ী তা খুঁজে বের করা
- [ ] আসল request না পাঠিয়েই policy পরীক্ষা করা
- [ ] Session policy, session tag ও permissions boundary ব্যবহার করা
- [ ] Code থেকে role assume করা
- [ ] External ID দিয়ে role সুরক্ষিত করা

## লেভেল 0: প্রস্তুতি

### যা যা লাগবে

- শেখার জন্য আলাদা একটি AWS account। যে account-এ আসল system চলে, সেটি কখনো নয়।
- সেই account-এ administrator access আছে এমন একটি IAM identity, কারণ এই ল্যাবে role ও policy তৈরি হয়। Root user ব্যবহার করবেন না।
- AWS CLI version 2, `zip`, `openssl`, এবং bash বা zsh চলে এমন terminal। Windows-এ WSL ব্যবহার করুন।
- শুধু লেভেল 9-এর জন্য [AWS SAM CLI](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html)

> যেকোনো code block-এর ওপরের ট্যাব থেকে **আপনার ভাষা বেছে নিন**: Python, Node.js বা Rust। Code বদলাবে, কিন্তু AWS command একই থাকবে। শেষ পর্যন্ত একটি ভাষাতেই থাকুন।

::: python
আর কিছু install করতে হবে না। Lambda runtime-এ Python-এর AWS SDK `boto3` আগে থেকেই আছে।
:::

::: node
আর কিছু install করতে হবে না। Lambda runtime-এ AWS SDK for JavaScript version 3 আগে থেকেই আছে।
:::

::: rust
[Rust](https://www.rust-lang.org/tools/install) এবং [Cargo Lambda](https://www.cargo-lambda.info/guide/installation.html) install করুন। `cargo lambda --version` চালিয়ে দুটিই যাচাই করুন।
:::

> **খরচ:** IAM ও STS ফ্রি। এই ল্যাব S3-তে তিনটি ছোট্ট file রাখে ও একটি function কয়েকবার চালায়, তাই খরচ প্রায় নেই।

### ধাপ 0.1: একটি folder ও একটি settings file তৈরি করুন

```bash
mkdir -p ~/dva-iam-lab
cd ~/dva-iam-lab
```

::: python
এটি `lab.env` নামে সেভ করুন:

```bash
export AWS_REGION=ap-southeast-1
export AWS_PAGER=""
export ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
export RUNTIME=python3.13
```
:::

::: node
এটি `lab.env` নামে সেভ করুন:

```bash
export AWS_REGION=ap-southeast-1
export AWS_PAGER=""
export ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
export RUNTIME=nodejs24.x
```
:::

::: rust
এটি `lab.env` নামে সেভ করুন:

```bash
export AWS_REGION=ap-southeast-1
export AWS_PAGER=""
export ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
export RUNTIME=provided.al2023
```
:::

Bucket-এর নাম ঠিক করুন, আর settings load করুন:

```bash
echo "export BUCKET=dva-lab-teams-$(openssl rand -hex 5)" >> lab.env
source lab.env
```

কোন identity ব্যবহার করছেন, দেখে নিন:

```bash
aws sts get-caller-identity
```

ARN-এর শেষে `:root` থাকলে থামুন এবং অন্য identity ব্যবহার করুন।

> **প্রতিবার নতুন terminal খুললে** `cd ~/dva-iam-lab`, তারপর `source lab.env` চালান।

### ধাপ 0.2: Bucket ও তিনটি file তৈরি করুন

Bucket তৈরি করুন:

```bash
aws s3api create-bucket --bucket "$BUCKET" \
  --create-bucket-configuration "LocationConstraint=$AWS_REGION" --query Location
```

তিনটি ছোট file তৈরি করুন:

```bash
echo "red plan" > red-plan.txt
echo "red budget" > red-budget.txt
echo "blue plan" > blue-plan.txt
```

দুটি red team-এর জন্য, একটি blue team-এর জন্য upload করুন:

```bash
aws s3 cp red-plan.txt "s3://$BUCKET/red/plan.txt" --quiet
aws s3 cp red-budget.txt "s3://$BUCKET/red/budget.txt" --quiet
aws s3 cp blue-plan.txt "s3://$BUCKET/blue/plan.txt" --quiet
```

File-গুলোর list দেখুন:

```bash
aws s3 ls "s3://$BUCKET" --recursive
```

- [ ] Command-টি প্রত্যাশিত account ও identity দেখাচ্ছে
- [ ] Bucket-এ তিনটি file আছে

## লেভেল 1: এমন একটি role, যা কিছুই করতে পারে না

**লক্ষ্য:** একটি role assume করা, এবং দেখা যে বিশ্বাস করা আর অনুমতি দেওয়া এক কথা নয়।

Role-এর দুটি দিক আছে। **Trust policy** বলে কে এটি ব্যবহার করতে পারবে। **Permissions policy** বলে এটি কী করতে পারবে। আপাতত শুধু প্রথমটি লিখব।

### ধাপ 1.1: Role তৈরি করুন

Trust policy লিখুন:

```bash
cat > trust.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": { "AWS": "arn:aws:iam::${ACCOUNT_ID}:root" },
      "Action": "sts:AssumeRole"
    }
  ]
}
EOF
```

Role তৈরি করুন:

```bash
aws iam create-role --role-name dva-lab-reader \
  --assume-role-policy-document file://trust.json --query Role.Arn
```

এখানে `:root` মানে root user নয়। এর মানে **পুরো account**: এই account-এর যে identity-র নিজের policy এই role-এ `sts:AssumeRole` অনুমোদন করে, সে-ই। আপনারটি করে, কারণ আপনি administrator।

### ধাপ 1.2: Role assume করুন

`AssumeRole` তিনটি মান ফেরত দেয়: একটি access key, একটি secret key ও একটি **session token**। প্রথম দুটি script সেগুলো একটি file-এ রাখে ও শুধু একটি command-এর জন্য ব্যবহার করে, তাই terminal-এ আপনি নিজের পরিচয়েই থাকেন। তৃতীয়টি bucket থেকে একটি file পড়ে।

এটি `session.sh` নামে সেভ করুন:

```bash
#!/bin/bash
umask 077
rm -f session.env
role="dva-lab-$1"
shift
keys=$(aws sts assume-role --role-arn "arn:aws:iam::${ACCOUNT_ID}:role/$role" \
  --role-session-name lab "$@" --output text \
  --query "Credentials.[AccessKeyId, SecretAccessKey, SessionToken]") || exit 1
read -r key secret token <<< "$keys"
cat > session.env <<EOF
export AWS_ACCESS_KEY_ID="$key"
export AWS_SECRET_ACCESS_KEY="$secret"
export AWS_SESSION_TOKEN="$token"
EOF
echo "session ready: $role"
```

এটি `as.sh` নামে সেভ করুন:

```bash
#!/bin/bash
unset AWS_PROFILE
source session.env
"$@"
```

এটি `read.sh` নামে সেভ করুন:

```bash
#!/bin/bash
aws s3api get-object --bucket "$BUCKET" --key "$1" file.txt > /dev/null && cat file.txt
```

Role ready হওয়ার জন্য একটু অপেক্ষা করে সেটি assume করুন:

```bash
chmod +x session.sh as.sh read.sh
sleep 10
./session.sh reader
```

এখন আপনি কে, দেখুন:

```bash
./as.sh aws sts get-caller-identity
```

একটি file পড়ার চেষ্টা করুন:

```bash
./as.sh ./read.sh red/plan.txt
```

ARN এখন `assumed-role/dva-lab-reader/lab`: role ও আপনার session-এর নাম। এই নাম CloudTrail-এ দেখা যায়, তাই আসল session-এর নামে যেন বোঝা যায় পেছনে কে আছে।

File পড়তে দেওয়া হয়নি। Role ব্যবহারের সময় আপনার থাকে **শুধু** তার permission, নিজেরগুলো নয়। কোনো policy অনুমতি না দেওয়া পর্যন্ত কিছুই করা যায় না। একে বলে **implicit deny**।

> **প্রতিদিনের কাজে** এটি CLI-কে করতে দিন। `~/.aws/config`-এ `role_arn` ও `source_profile`-সহ একটি profile যোগ করে `--profile` ব্যবহার করুন। তখন CLI নিজেই role assume করে ও session নবায়ন করে।

- [ ] `get-caller-identity` একটি assumed role দেখায়
- [ ] Role-এর দুটি দিক বলতে পারেন

> **পরীক্ষার জন্য:** "এটি আসলে কোন identity?" এর উত্তর দেয় `get-caller-identity`, আর এর জন্য কোনো permission লাগে না। Session default-এ 1 ঘণ্টা, সর্বনিম্ন 15 মিনিট, আর সর্বোচ্চ role-এর নিজের সীমা, যা 12 ঘণ্টা পর্যন্ত হতে পারে।

## লেভেল 2: ঠিক যতটুকু দরকার

**লক্ষ্য:** role-কে red file-গুলোর তালিকা দেখতে ও পড়তে দেওয়া, আর কিছুই নয়।

### ধাপ 2.1: সাধারণ একটি ভুলসহ policy

Policy লিখুন:

```bash
cat > reader-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["s3:ListBucket", "s3:GetObject"],
      "Resource": "arn:aws:s3:::${BUCKET}/red/*"
    }
  ]
}
EOF
```

Policy-টি role-এ যোগ করুন, আর IAM-এ কার্যকর হতে কয়েক সেকেন্ড সময় দিন:

```bash
aws iam put-role-policy --role-name dva-lab-reader \
  --policy-name read-red --policy-document file://reader-policy.json
sleep 10
```

একটি red file পড়ুন:

```bash
./as.sh ./read.sh red/plan.txt
```

Red file-গুলোর list দেখার চেষ্টা করুন:

```bash
./as.sh aws s3api list-objects-v2 --bucket "$BUCKET" --prefix red/ --query "Contents[].Key"
```

পড়া যায়, আর নতুন session-ও লাগেনি: AWS **প্রতিটি request-এ** role-এর policy দেখে। কিন্তু তালিকা দেখা ব্যর্থ হয়, যদিও policy-তে `s3:ListBucket` আছে। Message-টি পড়ুন:

```text
User: arn:aws:sts::…:assumed-role/dva-lab-reader/lab is not authorized to perform:
s3:ListBucket on resource: "arn:aws:s3:::dva-lab-teams-…"
because no identity-based policy allows the s3:ListBucket action
```

এতে আছে **কে**, **কোন action**, **কোন resource** ও **কোন ধরনের policy**। Resource হলো bucket নিজেই, `/red/*` ছাড়া। তালিকা দেখা bucket-এর ওপর একটি action, আর আমাদের policy-তে bucket-এর উল্লেখই নেই।

### ধাপ 2.2: ঠিক করুন

Policy-টি আবার লিখুন, প্রতিটি resource-এর ধরনের জন্য একটি করে statement দিয়ে:

```bash
cat > reader-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "s3:ListBucket",
      "Resource": "arn:aws:s3:::${BUCKET}",
      "Condition": { "StringLike": { "s3:prefix": "red/*" } }
    },
    {
      "Effect": "Allow",
      "Action": "s3:GetObject",
      "Resource": "arn:aws:s3:::${BUCKET}/red/*"
    }
  ]
}
EOF
```

পুরোনোটির জায়গায় এটি বসান, আর IAM-এ কার্যকর হতে কয়েক সেকেন্ড সময় দিন:

```bash
aws iam put-role-policy --role-name dva-lab-reader \
  --policy-name read-red --policy-document file://reader-policy.json
sleep 10
```

Red file-গুলোর list দেখুন:

```bash
./as.sh aws s3api list-objects-v2 --bucket "$BUCKET" --prefix red/ --query "Contents[].Key"
```

Blue file-গুলোর list দেখার চেষ্টা করুন:

```bash
./as.sh aws s3api list-objects-v2 --bucket "$BUCKET" --prefix blue/ --query "Contents[].Key"
```

একটি blue file পড়ার চেষ্টা করুন:

```bash
./as.sh ./read.sh blue/plan.txt
```

Red file-গুলোর তালিকা আসে। Blue-এর দুটি request-ই ফিরিয়ে দেওয়া হয়। কোন prefix-এর তালিকা দেখা যাবে, **condition** সেটি সীমিত করে, কারণ শুধু bucket-এর ARN দিয়ে তা বলা যায় না।

- [ ] Red কাজ করে, blue করে না
- [ ] `ListBucket`-এর কোন ARN আর `GetObject`-এর কোন ARN লাগে, জানেন

## লেভেল 3: Deny করুন, আর না চালিয়েই পরীক্ষা করুন

**লক্ষ্য:** একটি file আটকানো, এবং ঘটার আগেই সিদ্ধান্ত অনুমান করা।

### ধাপ 3.1: একটি explicit deny যোগ করুন

একটি file-এর ওপর সবকিছু deny করে এমন একটি policy লিখুন:

```bash
cat > secret-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Deny",
      "Action": "s3:*",
      "Resource": "arn:aws:s3:::${BUCKET}/red/budget.txt"
    }
  ]
}
EOF
```

Policy-টি role-এ যোগ করুন:

```bash
aws iam put-role-policy --role-name dva-lab-reader \
  --policy-name protect-budget --policy-document file://secret-policy.json
```

এবার নিজে চেষ্টা না করে IAM-কেই জিজ্ঞেস করুন কী হতো:

```bash
sleep 10
aws iam simulate-principal-policy \
  --policy-source-arn "arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-reader" \
  --action-names s3:GetObject \
  --resource-arns "arn:aws:s3:::${BUCKET}/red/plan.txt" \
    "arn:aws:s3:::${BUCKET}/red/budget.txt" "arn:aws:s3:::${BUCKET}/blue/plan.txt" \
  --query "EvaluationResults[].[EvalResourceName, EvalDecision]" --output text
```

এবার আসল একটি request-এর সঙ্গে মিলিয়ে দেখুন:

```bash
./as.sh ./read.sh red/budget.txt
```

তিনটি আলাদা সিদ্ধান্ত দেখবেন: `allowed`, `explicitDeny` ও `implicitDeny`। আসল request-ও একই কথা বলে, আর তার message শেষ হয় `with an explicit deny in an identity-based policy` দিয়ে।

```flow
প্রযোজ্য কোনো policy কি **Deny** বলে?
হ্যাঁ: আর যা-ই অনুমোদিত থাকুক, ফিরিয়ে দেওয়া হয় | না: এগিয়ে যান
Boundary ও session policy থাকলে, সেগুলো কি অনুমোদন করে?
না: ফিরিয়ে দেওয়া হয় | হ্যাঁ: এগিয়ে যান
কোনো policy কি **allow** করে?
হ্যাঁ: **অনুমোদিত** | না: ফিরিয়ে দেওয়া হয়
```

আরেকটি allow যোগ করে explicit deny কখনো কাটানো যায় না। Deny-টিই বদলাতে বা সরাতে হয়।

### ধাপ 3.2: AWS-কে একটি policy যাচাই করতে দিন

এটি `risky-policy.json` নামে সেভ করুন:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    { "Effect": "Allow", "Action": "iam:PassRole", "Resource": "*" }
  ]
}
```

```bash
aws accessanalyzer validate-policy --policy-type IDENTITY_POLICY \
  --policy-document file://risky-policy.json --query "findings[].[findingType, issueCode]"
```

যেকোনো role pass করা নিয়ে IAM Access Analyzer একটি security warning দেয়। যার `*`-এর ওপর **`iam:PassRole`** আছে, সে শক্তিশালী role দিয়ে একটি function বানিয়ে তার মাধ্যমে কাজ করতে পারে। কোন কোন role pass করা যাবে, সবসময় তার নাম লিখুন।

- [ ] দুই ধরনের deny-র পার্থক্য ব্যাখ্যা করতে পারেন
- [ ] Request না পাঠিয়েই একটি সিদ্ধান্ত পরীক্ষা করেছেন

> **পরীক্ষার জন্য:** policy simulator বলে একটি policy কী **করত**। Access Analyzer policy-র ভুল **যাচাই** করে, CloudTrail-এর কার্যকলাপ থেকে policy **লিখতে** পারে, আর account-এর বাইরে share করা resource খুঁজে বের করে।

## লেভেল 4: একটি session সীমিত করুন

**লক্ষ্য:** role যা অনুমোদন করে তার চেয়ে কম দেওয়া, অল্প সময়ের জন্য।

**Session policy** পাঠানো হয় `AssumeRole`-এর সঙ্গে। Session শুধু সেটুকুই পায়, যা role **এবং** session policy দুটিই অনুমোদন করে।

একটি red ও একটি blue file-এর জন্য session policy লিখুন:

```bash
cat > one-file.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "s3:GetObject",
      "Resource": [
        "arn:aws:s3:::${BUCKET}/red/plan.txt",
        "arn:aws:s3:::${BUCKET}/blue/plan.txt"
      ]
    }
  ]
}
EOF
```

এটি দিয়ে 15 মিনিটের একটি session শুরু করুন:

```bash
./session.sh reader --policy file://one-file.json --duration-seconds 900
```

Red plan পড়ুন:

```bash
./as.sh ./read.sh red/plan.txt
```

Red file-গুলোর list দেখার চেষ্টা করুন:

```bash
./as.sh aws s3api list-objects-v2 --bucket "$BUCKET" --prefix red/ --query "Contents[].Key"
```

Blue plan পড়ার চেষ্টা করুন:

```bash
./as.sh ./read.sh blue/plan.txt
```

2 ঘণ্টার একটি session চান:

```bash
./session.sh reader --duration-seconds 7200
```

- Red plan পড়া যায়, কারণ দুই দিকই অনুমোদন করে।
- তালিকা দেখা ব্যর্থ হয় `because no session policy allows the s3:ListBucket action` দিয়ে। Role অনুমোদন করে, কিন্তু session policy করে না।
- Blue plan-ও ব্যর্থ হয়। Session policy **কখনো** permission যোগ করে না।
- শেষ command ফিরিয়ে দেওয়া হয়, কারণ এই role-এর session সর্বোচ্চ 1 ঘণ্টা। `aws iam update-role --max-session-duration` দিয়ে এটি 12 ঘণ্টা পর্যন্ত বাড়ানো যায়।

- [ ] Blue file কেন ব্যর্থ হলো, ব্যাখ্যা করতে পারেন

## লেভেল 5: সব team-এর জন্য একটিই role

**লক্ষ্য:** প্রতিটি team-এর আলাদা role-এর বদলে tag ব্যবহার করে এমন একটি role রাখা।

50টি team হলে প্রায় একই রকম 50টি role আপনি চাইবেন না। Team-এর নাম tag হিসেবে **session**-এ দিন, আর policy-কে মেলাতে দিন। একে বলে **attribute-based access control** (ABAC)।

### ধাপ 5.1: Tag-সহ trust

Team tag বাধ্যতামূলক করে একটি trust policy লিখুন:

```bash
cat > team-trust.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": { "AWS": "arn:aws:iam::${ACCOUNT_ID}:root" },
      "Action": ["sts:AssumeRole", "sts:TagSession"],
      "Condition": { "StringEquals": { "aws:RequestTag/team": ["red", "blue"] } }
    }
  ]
}
EOF
```

Tag-টি ব্যবহার করে একটি policy লিখুন, আর variable-টি ঠিকমতো আছে কি না দেখুন:

```bash
cat > team-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "s3:ListBucket",
      "Resource": "arn:aws:s3:::${BUCKET}",
      "Condition": { "StringLike": { "s3:prefix": "\${aws:PrincipalTag/team}/*" } }
    },
    {
      "Effect": "Allow",
      "Action": "s3:GetObject",
      "Resource": "arn:aws:s3:::${BUCKET}/\${aws:PrincipalTag/team}/*"
    }
  ]
}
EOF
grep PrincipalTag team-policy.json
```

Role তৈরি করুন:

```bash
aws iam create-role --role-name dva-lab-team \
  --assume-role-policy-document file://team-trust.json --query Role.Arn
```

Policy-টি এতে যোগ করুন:

```bash
aws iam put-role-policy --role-name dva-lab-team \
  --policy-name own-files --policy-document file://team-policy.json
```

`${aws:PrincipalTag/team}` একটি **policy variable**। AWS প্রতিটি request-এর জন্য এটি পূরণ করে। Command-এর backslash শুধু আপনার shell-কে এটি বদলানো থেকে আটকায়, আর `grep` দেখায় যে এটি ঠিকই আছে।

### ধাপ 5.2: দুটি session, দুই রকম দৃশ্য

Red team-এর একটি session শুরু করুন:

```bash
sleep 10
./session.sh team --tags Key=team,Value=red
```

Red file-গুলোর list দেখুন:

```bash
./as.sh aws s3api list-objects-v2 --bucket "$BUCKET" --prefix red/ --query "Contents[].Key"
```

Blue plan পড়ার চেষ্টা করুন:

```bash
./as.sh ./read.sh blue/plan.txt
```

Blue team-এর একটি session শুরু করুন:

```bash
./session.sh team --tags Key=team,Value=blue
```

Blue plan আবার পড়ুন:

```bash
./as.sh ./read.sh blue/plan.txt
```

অনুমোদিত নয় এমন একটি team চান:

```bash
./session.sh team --tags Key=team,Value=admin
```

Tag ছাড়া একটি session চান:

```bash
./session.sh team
```

একই role এক session-কে red file আর অন্যটিকে blue file দেখায়। শেষ দুটি command ব্যর্থ হয়, কারণ trust policy `team` নামের একটি tag চায়, যার মান দুটির একটি হতে হবে। এই condition না থাকলে caller যেকোনো মান দিতে পারত, আর পুরো ধারণাটিই অনিরাপদ হতো।

- [ ] একটি policy-তেই দুই team-এর কাজ হয়েছে
- [ ] Trust policy-কে কেন tag যাচাই করতে হয়, জানেন

> **পরীক্ষার জন্য:** "many teams or projects, and new ones shouldn't need new policies" মানে ABAC, যেখানে `aws:PrincipalTag` একটি path বা `aws:ResourceTag`-এর সঙ্গে মেলানো হয়।

## লেভেল 6: সর্বোচ্চ সীমা বসান

**লক্ষ্য:** কেউ যে policy-ই যোগ করুক, একটি role সর্বোচ্চ কী করতে পারবে তা বেঁধে দেওয়া।

**Permissions boundary** হলো একটি managed policy, যা সর্বোচ্চ সীমা ঠিক করে। এটি নিজে কোনো অনুমতি দেয় না।

Boundary লিখুন:

```bash
cat > boundary.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    { "Effect": "Allow", "Action": ["s3:*", "logs:*"], "Resource": "*" }
  ]
}
EOF
```

Role-এর নিজের policy লিখুন:

```bash
cat > generous-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    { "Effect": "Allow", "Action": ["s3:ListAllMyBuckets", "sqs:ListQueues"], "Resource": "*" }
  ]
}
EOF
```

Boundary-টি managed policy হিসেবে তৈরি করুন:

```bash
aws iam create-policy --policy-name dva-lab-boundary \
  --policy-document file://boundary.json --query Policy.Arn
```

এই boundary দিয়ে একটি role তৈরি করুন:

```bash
aws iam create-role --role-name dva-lab-limited \
  --assume-role-policy-document file://trust.json \
  --permissions-boundary "arn:aws:iam::${ACCOUNT_ID}:policy/dva-lab-boundary" --query Role.Arn
```

Role-এর নিজের policy যোগ করুন, আর IAM-এ কার্যকর হতে কয়েক সেকেন্ড সময় দিন:

```bash
aws iam put-role-policy --role-name dva-lab-limited \
  --policy-name generous --policy-document file://generous-policy.json
sleep 10
```

একটি session শুরু করুন:

```bash
./session.sh limited
```

কয়টি bucket আছে, গুনুন:

```bash
./as.sh aws s3api list-buckets --query "length(Buckets)"
```

Queue-গুলোর list দেখার চেষ্টা করুন:

```bash
./as.sh aws sqs list-queues
```

একটি file পড়ার চেষ্টা করুন:

```bash
./as.sh ./read.sh red/plan.txt
```

| Request | Role-এর policy | Boundary | ফল |
| --- | --- | --- | --- |
| Bucket-এর তালিকা | অনুমোদন করে | অনুমোদন করে | অনুমোদিত |
| Queue-র তালিকা | অনুমোদন করে | করে না | Denied: `because no permissions boundary allows` |
| একটি file পড়া | করে না | অনুমোদন করে | Denied: `because no identity-based policy allows` |

Boundary দিয়ে নিরাপদে দায়িত্ব ভাগ করা যায়। Developer role তৈরি করতে পারবেন, কিন্তু শুধু সেই role, যাতে আপনার boundary আছে। এটি `delegate-policy.json` নামে সেভ করুন:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "iam:CreateRole",
      "Resource": "*",
      "Condition": {
        "ArnLike": { "iam:PermissionsBoundary": "arn:aws:iam::*:policy/dva-lab-boundary" }
      }
    }
  ]
}
```

Policy-টিকে একটিমাত্র text-এর list বানান, কারণ পরের command সেটিই চায়:

```bash
sed -e 's/"/\\"/g' delegate-policy.json | tr -d '\n' \
  | sed -e 's/^/["/' -e 's/$/"]/' > policy-list.json
```

আপনার boundary সহ একটি role, তারপর অন্য policy সহ একটি role নিয়ে IAM-কে জিজ্ঞেস করুন:

```bash
for boundary in dva-lab-boundary AdministratorAccess; do
  aws iam simulate-custom-policy --policy-input-list file://policy-list.json \
    --action-names iam:CreateRole --query "EvaluationResults[0].EvalDecision" --context-entries \
    "ContextKeyName=iam:PermissionsBoundary,ContextKeyType=string,ContextKeyValues=arn:aws:iam::${ACCOUNT_ID}:policy/$boundary"
done
```

প্রথমটি `allowed`, দ্বিতীয়টি `implicitDeny`। পূর্ণাঙ্গ policy developer-কে boundary সরানো বা তার policy বদলানো থেকেও আটকায়।

- [ ] Table-এর প্রতিটি সারির ফল অনুমান করতে পারেন
- [ ] Boundary সাধারণ policy থেকে কীভাবে আলাদা, বলতে পারেন

> **পরীক্ষার জন্য:** "developers must create roles, but never exceed certain permissions" মানে permissions boundary। পুরো account-এর জন্য একই ধরনের সীমা হলো AWS Organizations-এর **service control policy**।

## লেভেল 7: Code-কে role বদলাতে দিন

**লক্ষ্য:** দুই team-এর কাজ করে, কিন্তু কখনো গুলিয়ে ফেলতে পারে না এমন একটি function।

Function-এর নিজের role কোনো file পড়তে পারে না। প্রতিটি request-এ এটি সঠিক tag দিয়ে `dva-lab-team` assume করে। Code-এ bug থাকলে ও ভুল file চাইলে IAM তবু ফিরিয়ে দেয়।

```flow
Red team-এর request
Function `team=red` tag দিয়ে `AssumeRole` call করে
নতুন একটি S3 client সেই **temporary credentials** ব্যবহার করে
Red file: অনুমোদিত | Blue file: **AccessDenied**
```

### ধাপ 7.1: Function লিখুন

::: python
এটি `team_files.py` নামে সেভ করুন:

```python
import os

import boto3
from botocore.exceptions import ClientError

BUCKET, ROLE_ARN = os.environ["BUCKET"], os.environ["ROLE_ARN"]
sts = boto3.client("sts")


def s3_for(team):
    keys = sts.assume_role(
        RoleArn=ROLE_ARN,
        RoleSessionName=f"team-{team}",
        DurationSeconds=900,
        Tags=[{"Key": "team", "Value": team}],
    )["Credentials"]
    return boto3.client(
        "s3",
        aws_access_key_id=keys["AccessKeyId"],
        aws_secret_access_key=keys["SecretAccessKey"],
        aws_session_token=keys["SessionToken"],
    )


def handler(event, context):
    team, key = event["team"], event.get("key")
    try:
        s3 = s3_for(team)
        if key:
            file = s3.get_object(Bucket=BUCKET, Key=key)
            return {"key": key, "text": file["Body"].read().decode().strip()}
        page = s3.list_objects_v2(Bucket=BUCKET, Prefix=f"{team}/")
        return {"team": team, "files": [item["Key"] for item in page.get("Contents", [])]}
    except ClientError as error:
        if error.response["Error"]["Code"] != "AccessDenied":
            raise
        print(error)
        return {"problem": "access denied"}
```

এটি `build.sh` নামে সেভ করুন:

```bash
#!/bin/bash
set -e
rm -rf dist
mkdir dist
zip -q dist/team_files.zip *.py
```
:::

::: node
এটি `team_files.mjs` নামে সেভ করুন:

```javascript
import { GetObjectCommand, ListObjectsV2Command, S3Client } from "@aws-sdk/client-s3";
import { AssumeRoleCommand, STSClient } from "@aws-sdk/client-sts";

const { BUCKET: Bucket, ROLE_ARN: RoleArn } = process.env;
const sts = new STSClient();

const s3For = async (team) => {
  const { Credentials } = await sts.send(
    new AssumeRoleCommand({
      RoleArn,
      RoleSessionName: `team-${team}`,
      DurationSeconds: 900,
      Tags: [{ Key: "team", Value: team }],
    }),
  );
  return new S3Client({
    credentials: {
      accessKeyId: Credentials.AccessKeyId,
      secretAccessKey: Credentials.SecretAccessKey,
      sessionToken: Credentials.SessionToken,
    },
  });
};

export const handler = async ({ team, key }) => {
  try {
    const s3 = await s3For(team);
    if (key) {
      const { Body } = await s3.send(new GetObjectCommand({ Bucket, Key: key }));
      return { key, text: (await Body.transformToString()).trim() };
    }
    const { Contents = [] } = await s3.send(new ListObjectsV2Command({ Bucket, Prefix: `${team}/` }));
    return { team, files: Contents.map(({ Key }) => Key) };
  } catch (error) {
    if (error.name !== "AccessDenied") throw error;
    console.log(error.message);
    return { problem: "access denied" };
  }
};
```

এটি `build.sh` নামে সেভ করুন:

```bash
#!/bin/bash
set -e
rm -rf dist
mkdir dist
zip -q dist/team_files.zip *.mjs
```
:::

::: rust
এটি `Cargo.toml` নামে সেভ করুন:

```toml
[package]
name = "dva-iam-lab"
version = "0.1.0"
edition = "2024"

[dependencies]
aws-config = "1"
aws-sdk-s3 = "1"
aws-sdk-sts = "1"
lambda_runtime = "1"
serde = { version = "1", features = ["derive"] }
serde_json = "1"
tokio = { version = "1", features = ["macros"] }
```

এটি `src/bin/team_files.rs` নামে সেভ করুন:

```rust
use aws_config::{BehaviorVersion, SdkConfig};
use aws_sdk_s3::config::Credentials;
use aws_sdk_s3::error::{DisplayErrorContext, ProvideErrorMetadata};
use aws_sdk_sts::types::Tag;
use lambda_runtime::{Error, LambdaEvent, run, service_fn};
use serde::Deserialize;
use serde_json::{Value, json};

#[derive(Deserialize)]
struct Request {
    team: String,
    key: Option<String>,
}

/// Separates a refusal, which is an answer, from a failure.
enum Problem {
    Denied(String),
    Failed(Error),
}

fn sort<E: std::error::Error + ProvideErrorMetadata>(error: E) -> Problem {
    let text = DisplayErrorContext(&error).to_string();
    match error.code() {
        Some("AccessDenied") => Problem::Denied(text),
        _ => Problem::Failed(text.into()),
    }
}

async fn s3_for(config: &SdkConfig, team: &str) -> Result<aws_sdk_s3::Client, Problem> {
    let role = std::env::var("ROLE_ARN").map_err(|e| Problem::Failed(e.into()))?;
    let tag = Tag::builder().key("team").value(team).build().map_err(|e| Problem::Failed(e.into()))?;
    let reply = aws_sdk_sts::Client::new(config)
        .assume_role()
        .role_arn(role)
        .role_session_name(format!("team-{team}"))
        .duration_seconds(900)
        .tags(tag)
        .send()
        .await
        .map_err(sort)?;
    let keys = reply.credentials().ok_or_else(|| Problem::Failed("STS sent no credentials".into()))?;
    let credentials = Credentials::new(
        keys.access_key_id(),
        keys.secret_access_key(),
        Some(keys.session_token().into()),
        None,
        "team",
    );
    let settings = aws_sdk_s3::config::Builder::from(config).credentials_provider(credentials);
    Ok(aws_sdk_s3::Client::from_conf(settings.build()))
}

async fn answer(config: &SdkConfig, Request { team, key }: Request) -> Result<Value, Problem> {
    let bucket = std::env::var("BUCKET").map_err(|e| Problem::Failed(e.into()))?;
    let s3 = s3_for(config, &team).await?;
    if let Some(key) = key {
        let file = s3.get_object().bucket(bucket).key(&key).send().await.map_err(sort)?;
        let bytes = file.body.collect().await.map_err(|e| Problem::Failed(e.into()))?.into_bytes();
        return Ok(json!({ "key": key, "text": String::from_utf8_lossy(&bytes).trim() }));
    }
    let page = s3.list_objects_v2().bucket(bucket).prefix(format!("{team}/")).send().await.map_err(sort)?;
    let files: Vec<_> = page.contents().iter().filter_map(|item| item.key()).collect();
    Ok(json!({ "team": team, "files": files }))
}

async fn handler(config: &SdkConfig, event: LambdaEvent<Request>) -> Result<Value, Error> {
    match answer(config, event.payload).await {
        Ok(reply) => Ok(reply),
        Err(Problem::Denied(text)) => {
            println!("{text}");
            Ok(json!({ "problem": "access denied" }))
        }
        Err(Problem::Failed(error)) => Err(error),
    }
}

#[tokio::main]
async fn main() -> Result<(), Error> {
    let config = aws_config::load_defaults(BehaviorVersion::latest()).await;
    run(service_fn(|event| handler(&config, event))).await
}
```

এটি `build.sh` নামে সেভ করুন:

```bash
#!/bin/bash
set -e
cargo lambda build --release --arm64 --output-format zip
rm -rf dist
mkdir dist
cp target/lambda/team_files/bootstrap.zip dist/team_files.zip
```

প্রথম build-এ কয়েক মিনিট লাগে, পরেরগুলো দ্রুত হয়।
:::

ল্যাব ছোট রাখতে function team-এর নাম request থেকে নেয়। আসল system-এ এটি নিন **যাচাই করা token** থেকে, caller নিজে লিখতে পারে এমন কিছু থেকে কখনো নয়।

### ধাপ 7.2: তৈরি করুন

Trust policy লিখুন:

```bash
cat > lambda-trust.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": { "Service": "lambda.amazonaws.com" },
      "Action": "sts:AssumeRole"
    }
  ]
}
EOF
```

Role তৈরি করুন:

```bash
aws iam create-role --role-name dva-lab-team-files-role \
  --assume-role-policy-document file://lambda-trust.json --query Role.Arn
```

Role-কে log লেখার permission দিন:

```bash
aws iam attach-role-policy --role-name dva-lab-team-files-role \
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
```

Code package করুন:

```bash
chmod +x build.sh
./build.sh
```

নতুন role ready হওয়ার জন্য একটু অপেক্ষা করে function তৈরি করুন:

```bash
sleep 10
aws lambda create-function --function-name dva-lab-team-files \
  --runtime "$RUNTIME" --architectures arm64 --handler team_files.handler \
  --role "arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-team-files-role" \
  --zip-file fileb://dist/team_files.zip --timeout 30 --memory-size 256 \
  --environment "Variables={BUCKET=$BUCKET,ROLE_ARN=arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-team}" \
  --query FunctionName
```

Function active হওয়া পর্যন্ত অপেক্ষা করুন:

```bash
aws lambda wait function-active-v2 --function-name dva-lab-team-files
```

এইমাত্র আপনি একটি service-কে role দিলেন। এর জন্য `lambda:CreateFunction`-এর সঙ্গে `iam:PassRole`-ও লাগে। Administrator-এর দুটিই আছে, কিন্তু developer বা pipeline-এর প্রায়ই প্রথমটি থাকে না।

### ধাপ 7.3: Role বদলানোর অনুমতি দিন

এটি `call.sh` নামে সেভ করুন:

```bash
#!/bin/bash
aws lambda invoke --function-name "dva-lab-$1" --payload "$2" \
  --cli-binary-format raw-in-base64-out reply.json > /dev/null && cat reply.json && echo
```

Red team-এর জন্য function-টি call করুন:

```bash
chmod +x call.sh
./call.sh team-files '{"team": "red"}'
```

Role বদলানোর permission দিয়ে একটি policy লিখুন:

```bash
cat > switch-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["sts:AssumeRole", "sts:TagSession"],
      "Resource": "arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-team"
    }
  ]
}
EOF
```

Policy-টি function-এর role-এ যোগ করুন, আর IAM-এ কার্যকর হতে কয়েক সেকেন্ড সময় দিন:

```bash
aws iam put-role-policy --role-name dva-lab-team-files-role \
  --policy-name switch --policy-document file://switch-policy.json
sleep 10
```

একই call আবার করুন:

```bash
./call.sh team-files '{"team": "red"}'
```

Blue team-কে নিজের file পড়তে দিন:

```bash
./call.sh team-files '{"team": "blue", "key": "blue/plan.txt"}'
```

Blue team-কে দিয়ে একটি red file পড়ার চেষ্টা করুন:

```bash
./call.sh team-files '{"team": "blue", "key": "red/plan.txt"}'
```

এমন একটি team দিয়ে চেষ্টা করুন যা নেই:

```bash
./call.sh team-files '{"team": "green"}'
```

- প্রথম call ফিরিয়ে দেওয়া হয়। Team role পুরো account-কে বিশ্বাস করে, কিন্তু function-এর role-এর এটি assume করার permission ছিল না। পুরো account-কে trust করলে **দুই দিককেই** হ্যাঁ বলতে হয়।
- Policy যোগের পরে red-এর তালিকা ও blue file পাওয়া যায়।
- Blue team red file পড়তে পারে না, অথচ code সেটি কোথাও যাচাই করে না।
- `green`-কে trust policy ফিরিয়ে দেয়।

একটি role অন্য role assume করলে তাকে বলে **role chaining**, আর এমন session টেকে **সর্বোচ্চ 1 ঘণ্টা**। আমাদের code প্রতিটি call-এ STS-কে জিজ্ঞেস করে। ব্যস্ত function হলে প্রতিটি team-এর credentials মেয়াদ শেষের একটু আগে পর্যন্ত রেখে দিত।

### ধাপ 7.4: লম্বা তালিকা, আর ব্যস্ত service

AWS লম্বা তালিকা page-এ ভাগ করে দেয়, আর বেশি ব্যস্ত client-কে `Throttling` বলতে পারে। কীভাবে করতে হবে বলে দিলে CLI ও SDK দুটিই সামলায়:

শুধু 5টি item চান:

```bash
aws iam list-policies --scope AWS --max-items 5 \
  --query "[Policies[].PolicyName, NextToken]"
```

পুরো list নিন, প্রতি page-এ 50টি করে:

```bash
aws iam list-policies --scope AWS --page-size 50 --query "length(Policies)"
```

CLI কীভাবে retry করবে, ঠিক করে দিন:

```bash
AWS_RETRY_MODE=adaptive AWS_MAX_ATTEMPTS=5 aws sts get-caller-identity --query Account
```

- **`--max-items`** ঠিক করে **আপনি** কয়টি পাবেন। `NextToken` দিয়ে `--starting-token`-এর সাহায্যে তালিকা এগোয়।
- **`--page-size`** ঠিক করে **AWS-এ প্রতিটি call** কত বড় হবে। আপনি তবুও সবই পান, শুধু বেশি সংখ্যক ছোট call-এ। বড় call time out হলে এটি কাজে লাগে।
- Code-এ SDK-র **paginator** ব্যবহার করুন। শুধু প্রথম page নিলে test-এ ঠিক দেখায়, কিন্তু আসল data-তে ভুল হয়।
- Retry mode **`standard`** default-এ মোট 3 বার চেষ্টা করে, আর প্রতিবার একটু বেশি অপেক্ষা করে, যার একটি অংশ এলোমেলো (**exponential backoff with jitter**)। AWS throttle করলে **`adaptive`** client-কে ধীরও করে দেয়।

`AccessDenied` বা `ValidationException`-এর মতো error-এ আবার চেষ্টা করা হয় না, কারণ উত্তর একই থাকত।

- [ ] নিজের role পড়তে পারে না এমন file function পড়েছে
- [ ] `--max-items` আর `--page-size`-এর পার্থক্য বলতে পারেন
- [ ] Role বদলাতে যে দুটি permission লেগেছে, বলতে পারেন

> **পরীক্ষার জন্য:** SDK নির্দিষ্ট ক্রমে credentials খোঁজে, আর প্রথম যেটি পায় সেখানেই থামে: code, environment variable, তারপর profile ও role। তাই environment variable-এ থাকা পুরোনো key EC2-র role-এর আগে কাজে লাগে। Code-এ কখনো key লিখবেন না। SDK-কেই role খুঁজে নিতে দিন।

## লেভেল 8: বাইরের মানুষ ও অন্য account

**লক্ষ্য:** অন্য একটি company-কে role ব্যবহার করতে দেওয়া, কিন্তু তাকে যেন কেউ ঠকাতে না পারে।

### ধাপ 8.1: External ID বাধ্যতামূলক করুন

একটি monitoring company-র অনেক গ্রাহক। প্রত্যেক গ্রাহক এমন একটি role বানায়, যা company-কে trust করে। অন্য কোনো গ্রাহক company-কে **আপনার** role-এর ARN দিয়ে আপনার data দেখে ফেলতে পারত। এটিই **confused deputy** সমস্যা। তাই company প্রত্যেক গ্রাহককে আলাদা external ID দেয়, আর আপনি আপনারটি বাধ্যতামূলক করেন:

```bash
cat > partner-trust.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": { "AWS": "arn:aws:iam::${ACCOUNT_ID}:root" },
      "Action": "sts:AssumeRole",
      "Condition": { "StringEquals": { "sts:ExternalId": "customer-4711" } }
    }
  ]
}
EOF
```

এটি দিয়ে role তৈরি করুন, আর IAM-কে কয়েক সেকেন্ড সময় দিন:

```bash
aws iam create-role --role-name dva-lab-partner \
  --assume-role-policy-document file://partner-trust.json --query Role.Arn
sleep 10
```

External ID ছাড়া চেষ্টা করুন:

```bash
./session.sh partner
```

ভুল external ID দিয়ে চেষ্টা করুন:

```bash
./session.sh partner --external-id customer-9999
```

সঠিকটি ব্যবহার করুন:

```bash
./session.sh partner --external-id customer-4711
```

শুধু শেষেরটি কাজ করে। এখানে দুই company-র ভূমিকাতেই আমরা, তাই principal আপনার নিজের account। বাস্তবে সেখানে থাকবে company-র account ID। External ID কোনো password নয়, AWS-ও একে গোপন কিছু হিসেবে ধরে না।

### ধাপ 8.2: Share করার উপায়গুলো তুলনা করুন

| যা চান | যা ব্যবহার করবেন | কাকে অনুমোদন করতে হবে |
| --- | --- | --- |
| অন্য account আপনারটিতে কাজ করবে | সেই account-কে trust করে এমন role | আপনার trust policy **এবং** caller-এর নিজের policy |
| অন্য account একটি bucket, queue বা key পড়বে | সেই account-এর নামসহ resource-based policy | সেই policy **এবং** caller-এর নিজের policy |
| একটি AWS service আপনার resource ব্যবহার করবে | `Service` principal-সহ resource-based policy | সেই policy, `aws:SourceArn` বা `aws:SourceAccount`-সহ |
| AWS key ছাড়া GitHub বা অন্য system | OpenID Connect provider-সহ role | Trust policy, শুধু আপনার repository-তে সীমিত |

**একই** account-এ সাধারণত একটি allow-ই যথেষ্ট: identity-র policy থেকে বা resource-এর policy থেকে। **আলাদা** account হলে দুটিই লাগে। KMS key ও role-এর trust policy-র মত সবসময় লাগে।

- [ ] Confused deputy নিজের ভাষায় ব্যাখ্যা করতে পারেন
- [ ] কখন দুই দিককেই অনুমোদন করতে হয়, জানেন

## লেভেল 9: AWS SAM দিয়ে আবার তৈরি করুন

**লক্ষ্য:** একটি file-এ team role, সীমা ও function-এর বর্ণনা দেওয়া।

এটি `template.yaml` নামে সেভ করুন:

```yaml
AWSTemplateFormatVersion: "2010-09-09"
Transform: AWS::Serverless-2016-10-31
Description: DVA lab - one role for every team

Parameters:
  Runtime:
    Type: String

Resources:
  Files:
    Type: AWS::S3::Bucket

  Limit:
    Type: AWS::IAM::ManagedPolicy
    Properties:
      PolicyDocument:
        Version: "2012-10-17"
        Statement:
          - Effect: Allow
            Action: ["logs:*", "sts:AssumeRole", "sts:TagSession"]
            Resource: "*"

  TeamFiles:
    Type: AWS::Serverless::Function
    Properties:
      Runtime: !Ref Runtime
      Architectures: [arm64]
      CodeUri: dist/team_files.zip
      Handler: team_files.handler
      Timeout: 30
      MemorySize: 256
      PermissionsBoundary: !Ref Limit
      Environment:
        Variables:
          BUCKET: !Ref Files
          ROLE_ARN: !GetAtt TeamRole.Arn

  TeamRole:
    Type: AWS::IAM::Role
    Properties:
      AssumeRolePolicyDocument:
        Version: "2012-10-17"
        Statement:
          - Effect: Allow
            Principal:
              AWS: !Sub "arn:aws:iam::${AWS::AccountId}:root"
            Action: ["sts:AssumeRole", "sts:TagSession"]
            Condition:
              StringEquals:
                aws:RequestTag/team: [red, blue]
      Policies:
        - PolicyName: own-files
          PolicyDocument:
            Version: "2012-10-17"
            Statement:
              - Effect: Allow
                Action: s3:ListBucket
                Resource: !GetAtt Files.Arn
                Condition:
                  StringLike:
                    s3:prefix: "${aws:PrincipalTag/team}/*"
              - Effect: Allow
                Action: s3:GetObject
                Resource: !Sub "${Files.Arn}/${!aws:PrincipalTag/team}/*"

  Switch:
    Type: AWS::IAM::RolePolicy
    Properties:
      RoleName: !Ref TeamFilesRole
      PolicyName: switch
      PolicyDocument:
        Version: "2012-10-17"
        Statement:
          - Effect: Allow
            Action: ["sts:AssumeRole", "sts:TagSession"]
            Resource: !GetAtt TeamRole.Arn

Outputs:
  TeamFiles:
    Value: !Ref TeamFiles
```

Template-এ ভুল আছে কি না দেখুন:

```bash
source lab.env
sam validate --lint --region "$AWS_REGION"
```

Stack deploy করুন:

```bash
sam deploy --stack-name dva-lab-teams --region "$AWS_REGION" --resolve-s3 \
  --capabilities CAPABILITY_IAM --no-confirm-changeset \
  --parameter-overrides "Runtime=$RUNTIME"
```

- SAM নিজেই function-এর role বানায় এবং নাম দেয় `TeamFilesRole`: function-এর নামের সঙ্গে `Role`।
- `${!aws:PrincipalTag/team}`-এ বিস্ময়চিহ্ন আছে, কারণ এটি `!Sub`-এর ভেতরে। এটি CloudFormation-কে বলে variable-টি IAM-এর জন্য রেখে দিতে।
- `--capabilities CAPABILITY_IAM` দিয়ে আপনি নিশ্চিত করেন যে এই template role তৈরি করতে পারে। Template role-এর নির্দিষ্ট নাম দিলে `CAPABILITY_NAMED_IAM` লাগে।

- [ ] Template যাচাইয়ে পাস করেছে, আর stack তৈরি হয়েছে
- [ ] বিস্ময়চিহ্নটি কেন, ব্যাখ্যা করতে পারেন

## কোনো সমস্যা হলে

| যা দেখছেন | সম্ভাব্য কারণ | যা করবেন |
| --- | --- | --- |
| `because no identity-based policy allows` | Action বা resource ARN নেই | Message-এর resource policy-র সঙ্গে মেলান |
| `with an explicit deny in` | একটি deny খাটছে | Deny বদলান। আরেকটি allow-তে কাজ হবে না। |
| `because no session policy allows` | Session সীমিত করা হয়েছে | `AssumeRole`-এ পাঠানো policy বদলান |
| `because no permissions boundary allows` | Boundary ছোট | অনুমতি থাকলে boundary বড় করুন |
| `not authorized to perform: sts:AssumeRole` | Trust policy, তার condition, বা caller-এর policy | তিনটিই দেখুন |
| `not authorized to perform: sts:TagSession` | Trust policy বা caller-এর এই action নেই | `sts:AssumeRole`-এর পাশে যোগ করুন |
| `not authorized to perform: iam:PassRole` | Caller এই role কোনো service-কে দিতে পারে না | শুধু সেই একটি role-এর জন্য অনুমতি দিন |
| `DurationSeconds exceeds` | Role-এর সর্বোচ্চ সময়ের বেশি, বা role chain-এ 1 ঘণ্টার বেশি | কম সময় চান, বা সর্বোচ্চ সময় বাড়ান |
| `ExpiredToken` | Temporary credentials পুরোনো | আবার role assume করুন |
| Temporary key দিয়ে `InvalidClientTokenId` | Session token নেই | তিনটি মানই দিন |
| পরিবর্তনের ফল এখনো নেই | IAM-এ ছড়াতে কয়েক সেকেন্ড লাগে | অপেক্ষা করে আবার চেষ্টা করুন |

## Clean up

`~/dva-iam-lab` folder থেকে এটি চালান। এতে শুধু ল্যাবে তৈরি জিনিসই মুছবে। কোনো লেভেল বাদ দিয়ে থাকলে সেটির "not found" message উপেক্ষা করুন।

### ধাপ 1: SAM system, function ও bucket মুছুন

```bash
source lab.env
sam delete --stack-name dva-lab-teams --region "$AWS_REGION" --no-prompts
aws lambda delete-function --function-name dva-lab-team-files
aws logs delete-log-group --log-group-name /aws/lambda/dva-lab-team-files
aws s3 rm "s3://$BUCKET" --recursive --quiet
aws s3api delete-bucket --bucket "$BUCKET"
```

### ধাপ 2: Role, boundary ও session file মুছুন

```bash
aws iam detach-role-policy --role-name dva-lab-team-files-role \
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
for role in reader team limited partner team-files-role; do
  for policy in $(aws iam list-role-policies --role-name "dva-lab-$role" \
    --query "PolicyNames[]" --output text); do
    aws iam delete-role-policy --role-name "dva-lab-$role" --policy-name "$policy"
  done
  aws iam delete-role --role-name "dva-lab-$role"
done
aws iam delete-policy --policy-arn "arn:aws:iam::${ACCOUNT_ID}:policy/dva-lab-boundary"
rm -f session.env
```

### ধাপ 3: কিছু বাকি আছে কি না দেখুন

```bash
aws s3api list-buckets --query "Buckets[?starts_with(Name, 'dva-lab')].Name"
aws iam list-roles --query "Roles[?starts_with(RoleName, 'dva-lab')].RoleName"
aws iam list-policies --scope Local \
  --query "Policies[?starts_with(PolicyName, 'dva-lab')].PolicyName"
```

তিনটিই খালি আসার কথা, যদি না অন্য ল্যাবের কিছু থেকে থাকে। Deployment-এর জন্য SAM নিজের একটি bucket রাখে, নাম `aws-sam-cli-managed-default…`। অন্য কোথাও SAM ব্যবহার করলে সেটি রেখে দিন।

- [ ] ল্যাবের কোনো bucket, role বা policy বাকি নেই

## Flashcards

- Role-এর দুটি দিক কী? :: Trust policy বলে কে এটি assume করতে পারে। Permissions policy বলে এটি কী করতে পারে।
- Temporary credentials-এ কোন তিনটি মান থাকে? :: Access key ID, secret access key ও session token।
- `s3:ListBucket`-এর কোন ARN লাগে? :: Bucket-এর নিজের ARN, `/*` ছাড়া।
- Implicit deny কী? :: কিছুই request-টি অনুমোদন করে না, তাই ফিরিয়ে দেওয়া হয়।
- কোনটি সব allow-কে হারায়? :: Explicit deny।
- Session policy কি permission যোগ করতে পারে? :: না। Session শুধু তা-ই পায়, যা role ও session policy দুটিই অনুমোদন করে।
- Permissions boundary কী অনুমতি দেয়? :: কিছুই না। Identity-based policy সর্বোচ্চ কী অনুমোদন করতে পারে, এটি সেই সীমা।
- Session tag-এর জন্য বাড়তি কোন action লাগে? :: `sts:TagSession`, trust policy-তে এবং caller-এর জন্য।
- External ID কী ঠেকায়? :: Confused deputy সমস্যা, যেখানে তৃতীয় পক্ষকে ঠকিয়ে অন্যের জন্য আপনার role ব্যবহার করানো হয়।
- Role chaining-এর session কতক্ষণ টিকতে পারে? :: সর্বোচ্চ 1 ঘণ্টা।
- Service-কে role দিতে কোন permission লাগে? :: সেই role-এর ওপর `iam:PassRole`।
- Cross-account request কোন দিককে অনুমোদন করতে হয়? :: দুই দিককেই: caller-এর policy, এবং resource-এর policy বা trust policy।

## Sources

- [How IAM evaluates policies](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_evaluation-logic.html)
- [Explicit and implicit denies](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_evaluation-logic_policy-eval-denyallow.html)
- [Access denied messages](https://docs.aws.amazon.com/IAM/latest/UserGuide/troubleshoot_access-denied.html)
- [AssumeRole](https://docs.aws.amazon.com/STS/latest/APIReference/API_AssumeRole.html)
- [Session tags](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_session-tags.html)
- [ABAC tutorial](https://docs.aws.amazon.com/IAM/latest/UserGuide/tutorial_attribute-based-access-control.html)
- [Permissions boundaries](https://docs.aws.amazon.com/IAM/latest/UserGuide/access_policies_boundaries.html)
- [The policy simulator](https://docs.aws.amazon.com/IAM/latest/UserGuide/access_policies_testing-policies.html)
- [Access Analyzer policy validation](https://docs.aws.amazon.com/IAM/latest/UserGuide/access-analyzer-policy-validation.html)
- [External IDs](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_create_for-user_externalid.html)
- [The confused deputy problem](https://docs.aws.amazon.com/IAM/latest/UserGuide/confused-deputy.html)
- [Credential providers in the SDKs](https://docs.aws.amazon.com/sdkref/latest/guide/standardized-credentials.html)

## Question 1

**Domain:** Troubleshooting and Optimization
**Topic:** IAM policy resources

একটি function-এর role `arn:aws:s3:::app-data/*`-এ `s3:GetObject` ও `s3:ListBucket` অনুমোদন করে। Function object download করতে পারে, কিন্তু `ListObjectsV2` `AccessDenied` ফেরত দেয়।

Developer-এর কী বদলানো উচিত?

- A. Policy-তে `s3:ListObjectsV2` যোগ করা
- B. `arn:aws:s3:::app-data`-এ `s3:ListBucket` অনুমোদন করা
- C. Bucket-এর Block Public Access বন্ধ করা
- D. Role-এর trust policy-তে একটি explicit allow যোগ করা

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** তালিকা দেখা bucket-এর ওপর একটি action, তাই statement-এ `/*` ছাড়া bucket-এর ARN লাগে। `s3:ListObjectsV2` নামে কোনো IAM action নেই। Block Public Access হলো public access-এর বিষয়, account-এর role-এর নয়। Trust policy বলে কে role assume করতে পারে, role কী করতে পারে তা নয়।

</details>

## Question 2

**Domain:** Security
**Topic:** Permissions boundaries

একটি platform team চায় developer-রা নিজেদের function-এর জন্য role তৈরি করুক। কোনো developer `AdministratorAccess` যোগ করলেও এমন role যেন কখনো Amazon S3 ও Amazon CloudWatch Logs-এর বাইরে access না পায়।

কোনটি এই শর্ত পূরণ করে?

- A. নির্দিষ্ট একটি permissions boundary যুক্ত থাকলে তবেই `iam:CreateRole` অনুমোদন করা
- B. Developer-দের এমন session policy দেওয়া, যা S3 ও CloudWatch Logs অনুমোদন করে
- C. প্রতিটি release-এর আগে IAM Access Analyzer ব্যবহার করতে বলা
- D. Developer-দের IAM-এ read-only access আছে এমন group-এ রাখা

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** পরে যে policy-ই যোগ হোক, boundary তার সীমা বেঁধে দেয়, আর condition সেটি বাধ্যতামূলক করে। Session policy developer-এর একটি session সীমিত করে, তাদের তৈরি role নয়। Access Analyzer সমস্যা জানায়, কিন্তু থামায় না। IAM-এ read-only access থাকলে developer কোনো role-ই তৈরি করতে পারবেন না।

</details>

## Question 3

**Domain:** Security
**Topic:** Third-party access

একটি company বাইরের একটি খরচের report service-কে IAM role দিয়ে billing data পড়তে দেয়। Service-টি সব গ্রাহকের জন্য একই AWS account ব্যবহার করে। Company নিশ্চিত হতে চায় যে service-এর অন্য গ্রাহকরা এর মাধ্যমে company-র data-তে পৌঁছাতে পারবে না।

Developer-এর কী করা উচিত?

- A. Service-এর জন্য একটি IAM user বানিয়ে প্রতি মাসে key বদলানো
- B. Role-এর trust policy-তে MFA বাধ্যতামূলক করা
- C. Role-এর সর্বোচ্চ session সময় কমিয়ে 1 ঘণ্টা করা
- D. Role-এর trust policy-তে `sts:ExternalId`-এর ওপর একটি condition যোগ করা

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** প্রত্যেক গ্রাহকের আলাদা external ID থাকলে service-কে ঠকিয়ে অন্য কারও জন্য এই role ব্যবহার করানো যায় না। দীর্ঘমেয়াদি key role-এর চেয়ে কম নিরাপদ। Automated service MFA code দিতে পারে না। ছোট session সময় কমায়, কিন্তু কার জন্য কাজ হচ্ছে তা ঠিক করে না।

</details>

## Question 4

**Domain:** Troubleshooting and Optimization
**Topic:** Policy evaluation

একটি role-এর policy একটি table-এ `dynamodb:*` অনুমোদন করে। তার permissions boundary অনুমোদন করে `s3:*` ও `dynamodb:Query`। Role table-এ `PutItem` call করলে ফিরিয়ে দেওয়া হয়।

কোন দুটি কথা সঠিক? (Select TWO.)

- A. Role-এ `dynamodb:PutItem` অনুমোদন করে এমন দ্বিতীয় একটি policy দিলে সমস্যা মিটবে
- B. Role table-এ query করতে পারে
- C. Boundary অনুমোদন করে বলে role S3-এর সব action ব্যবহার করতে পারে
- D. Role `dynamodb:PutItem` ব্যবহার করার আগে boundary-কে সেটি অনুমোদন করতে হবে
- E. এটি একটি explicit deny

<details>
<summary>Answer</summary>

**Answer:** B, D

**Explanation:** Role পায় তার policy ও boundary-র সাধারণ অংশ, যা শুধু `dynamodb:Query`। Role-এর policy-তে আরও allow দিলেও boundary বদলায় না। Boundary নিজে কিছু দেয় না, তাই S3-ও পাওয়া যায় না। কোথাও `Deny` লেখা নেই, তাই এটি implicit deny।

</details>

## Question 5

**Domain:** Development with AWS Services
**Topic:** Attribute-based access control

একটি SaaS application প্রতিটি tenant-এর file তার ID-র prefix-এ রাখে। প্রতিদিন নতুন tenant যোগ হয়। একটি Lambda function সবার কাজ করে, আর IAM-কে নিশ্চিত করতে হবে যে এটি অন্য tenant-এর file পড়তে পারবে না।

কোন সমাধানে রক্ষণাবেক্ষণ সবচেয়ে কম?

- A. Tenant যোগ দিলে প্রত্যেকের জন্য একটি করে role তৈরি করা
- B. প্রতিটি request-এর আগে function-এর code-এ tenant-এর ID যাচাই করা
- C. Function-কে session tag-সহ একটি role assume করতে দেওয়া, আর role-এর policy-তে `${aws:PrincipalTag/tenant}` ব্যবহার করা
- D. প্রতিটি tenant-এর জন্য একটি bucket ও একটি function তৈরি করা

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Policy variable session-এর tag থেকে পূরণ হয়, তাই একটি role ও একটি policy-তেই সব tenant-এর কাজ চলে। প্রতিটি tenant-এর আলাদা role, bucket বা function মানে বারবার পরিবর্তন, আর একসময় quota-য় আটকে যাওয়া। Code-এ যাচাই কাজের, কিন্তু সেটি IAM নয়, আর একটি bug-এই সুরক্ষা চলে যেত।

</details>
