# AWS console-এ IAM ও STS ল্যাব

**Domains:** Security, Development with AWS Services, Troubleshooting and Optimization

এটি IAM ল্যাবের console সংস্করণ। Red ও blue নামের দুটি team একই S3 bucket ব্যবহার করে, কিন্তু কেউ অন্য team-এর file দেখতে পারবে না। Role-গুলো click করে বানাবেন। প্রতিটি গুরুত্বপূর্ণ পর্দার আসল screenshot দেওয়া আছে। **প্রতিটি লেভেল শুরু হয় তত্ত্ব দিয়ে, তারপর সেটি console-এ হাতে-কলমে করবেন।** সব code **Python ও Node.js**-এ আছে।

```flow
**লেভেল 1 থেকে 3:** role, least privilege ও explicit deny
**লেভেল 4 থেকে 6:** একটি session সীমিত করা, tag ব্যবহার, আর সর্বোচ্চ সীমা বসানো
**লেভেল 7:** একটি function, যা প্রতিটি team-এর জন্য role বদলায়
**লেভেল 8 থেকে 9:** বাইরের কোম্পানি, অন্য account ও একটি template
```

লেভেলগুলোর নম্বর ও বিষয় [CLI সংস্করণের](iam.bn.html) মতোই। দুটিই করলে ভালো অনুশীলন হয়, তবে একটি পরিষ্কার করে অন্যটি শুরু করুন, কারণ দুটিতে একই নাম ব্যবহার করা হয়েছে। প্রতিটি লেভেলের শেষে একটি checklist আছে, তাই সেখানে সহজেই থামতে পারেন।

## Objectives

- [ ] একটি role-এর দুই দিক ব্যাখ্যা করা, আর সেই role-এ switch করা
- [ ] Least-privilege policy লেখা, আর সঠিক resource ARN বেছে নেওয়া
- [ ] `AccessDenied` message পড়ে কোন policy-র জন্য এটি হয়েছে, খুঁজে বের করা
- [ ] আসল request না পাঠিয়েই policy পরীক্ষা করা
- [ ] Session policy, session tag ও permissions boundary ব্যবহার করা
- [ ] Code থেকে role assume করা
- [ ] External ID দিয়ে role সুরক্ষিত করা

## লেভেল 0: প্রস্তুতি

### যা যা লাগবে

- শেখার জন্য আলাদা একটি AWS account। যে account-এ আসল system চলে, সেটি কখনো নয়।
- সেই account-এ administrator access আছে এমন একটি IAM identity, কারণ এই ল্যাবে role ও policy বানাতে হয়। Root user ব্যবহার করবেন না। Root user role switch করতে পারে না।
- একটি web browser। কয়েকটি পরীক্ষায় command লাগে। সেগুলো চালাবেন **AWS CloudShell**-এ, যা console-এর ভেতরের একটি terminal। কিছু install করতে হবে না।
- শুধু লেভেল 9-এর জন্য, আপনার computer-এ zip file বানানোর একটি উপায়

> যেকোনো code block-এর ওপরের ট্যাব থেকে **আপনার ভাষা বেছে নিন**: Python বা Node.js। শুধু লেভেল 7 ও 9-এ code আছে।

> **খরচ:** IAM, STS ও CloudShell-এর জন্য টাকা লাগে না। এই ল্যাব S3-তে কয়েকটি ছোট file রাখে, আর একটি function কয়েকবার চালায়। তাই খরচ প্রায় শূন্য।

### ধাপ 0.1: Region বেছে নিন

1. AWS console-এ sign in করুন।
2. ওপরে ডান দিকের Region menu খুলে **Asia Pacific (Singapore)**, `ap-southeast-1` বেছে নিন। IAM নিজে global, তাই এর পাতায় সেখানে **Global** দেখায়।

Screenshot-গুলো 2026 সালের ডিসেম্বরে নেওয়া। AWS প্রায়ই console বদলায়, তাই কোনো বোতাম অন্য জায়গায় থাকতে পারে। ছবি ও লেখায় `111122223333` মানে আপনার account number, আর `YOUR-BUCKET` মানে আপনার bucket-এর নাম। **দুটির জায়গাতেই নিজেরটি বসান।**

### ধাপ 0.2: Bucket ও তিনটি file তৈরি করুন

1. আপনার computer-এ তিনটি ছোট text file বানান: `red/plan.txt`-এ লিখুন `red plan`, `red/budget.txt`-এ `red budget`, আর `blue/plan.txt`-এ `blue plan`। `red` ও `blue` নামের দুটি folder ব্যবহার করুন।
2. **S3**-তে **Create bucket** চাপুন। নামটি সারা পৃথিবীতে একটিই হতে হবে, তাই `dva-lab-teams-`-এর পরে এলোমেলো কিছু অক্ষর ও সংখ্যা দিন। বাকি সব setting যেমন আছে রেখে bucket-টি তৈরি করুন।

![শুধু নামটিই গুরুত্বপূর্ণ। আপনারটির শেষে অন্য অক্ষর থাকবে।](images/iam/bucket.webp)

3. Bucket খুলে **Upload**, তারপর **Add folder** চাপুন। `red`, তারপর `blue` যোগ করে upload করুন।

![দুটি red file, upload-এর জন্য তৈরি।](images/iam/upload.webp)

- [ ] Bucket-এর `red/` folder-এ দুটি file, আর `blue/` folder-এ একটি file আছে

## লেভেল 1: এমন একটি role, যা কিছুই করতে পারে না

**লক্ষ্য:** একটি role ব্যবহার করা, আর দেখা যে trust পাওয়া আর অনুমতি পাওয়া এক কথা নয়।

### তত্ত্ব: একটি role-এর দুই দিক

IAM **user**-এর দীর্ঘমেয়াদি credentials থাকে। **Role**-এর কিছুই থাকে না। কেউ role-টি **assume** করে, আর AWS Security Token Service (STS) তাকে temporary credentials দেয়: একটি access key ID, একটি secret access key ও একটি session token।

| Role-এর দিক | যে প্রশ্নের উত্তর দেয় |
| --- | --- |
| **Trust policy** | কে এই role assume করতে পারবে? |
| **Permissions policies** | Role-টি কী করতে পারবে? |

Role ব্যবহারের সময় আপনার কাছে **শুধু** তার permission থাকে, নিজেরগুলো নয়। কোনো policy অনুমোদন না করা পর্যন্ত কিছুই করা যায় না। একে বলে **implicit deny**।

### ধাপ 1.1: Role তৈরি করুন

1. **IAM**-এ **Roles** খুলে **Create role** চাপুন।
2. **AWS account** বেছে নিন, আর **This account** রেখে দিন। **Next** চাপুন।

![Trusted entity প্রথম প্রশ্নের উত্তর দেয়: কে role-টি assume করতে পারবে?](images/iam/trust-account.webp)

3. কোনো policy বাছবেন না। **Next** চাপুন।
4. Role-এর নাম দিন `dva-lab-reader`, আর পাতার trust policy-টি পড়ুন। তারপর **Create role** চাপুন।

![Trust policy-তে আপনার account আছে। নিচে লেখা আছে, কোনো permission যোগ করা হয়নি।](images/iam/role-review.webp)

Principal হিসেবে account number মানে **পুরো account**: সেখানকার যেকোনো identity, যার নিজের policy এই role-এ `sts:AssumeRole` অনুমোদন করে। আপনারটি করে, কারণ আপনি administrator। অন্য policy-তে একই জিনিস `arn:aws:iam::111122223333:root` হিসেবে দেখবেন। সেটির মানেও root user নয়।

![Trust আছে, কিন্তু কোনো permissions policy নেই, এমন role।](images/iam/role-empty.webp)

### ধাপ 1.2: Role-এ switch করুন

1. Role-এর পাতায় **Link to switch roles in console** খুলুন। ওপরে ডান দিকের account menu থেকেও **Switch role** বেছে নিতে পারেন।
2. আপনার account number ও `dva-lab-reader` লিখে **Switch Role** চাপুন।

![Console আপনার হয়ে AssumeRole call করে।](images/iam/switch-role.webp)

3. এখন ওপরে ডান দিকে role-এর নাম দেখাবে। **S3** খুলে আপনার bucket-এর এই address-এ যান: `https://ap-southeast-1.console.aws.amazon.com/s3/buckets/YOUR-BUCKET?prefix=red/`।

![এই session-এর পেছনে একজন administrator আছেন, তবু role-টি কোনো তালিকা দেখতে পারে না।](images/iam/list-refused.webp)

4. আবার account menu খুলে **Switch back** চাপুন।

![Switch back আপনাকে নিজের permission-এ ফিরিয়ে নেয়।](images/iam/switch-back.webp)

> কিছু বদলানোর আগে **সব সময় ওপরে ডান দিকের নামটি দেখুন**। পরের ধাপগুলোতে role সম্পাদনা করতে আপনার নিজের identity লাগবে।

- [ ] Role-এ switch করেছেন, আর সেটি কিছুই করতে পারেনি
- [ ] Role-এর দুই দিকের নাম বলতে পারেন

> **পরীক্ষার সূত্র:** role temporary credentials দেয়, আর একটি session default-ভাবে 1 ঘণ্টা থাকে। 15 মিনিট থেকে role-এর সর্বোচ্চ সময় পর্যন্ত চাইতে পারেন, যা সর্বাধিক 12 ঘণ্টা।

## লেভেল 2: ঠিক যতটুকু দরকার

**লক্ষ্য:** role-কে red file-এর তালিকা দেখতে ও সেগুলো পড়তে দেওয়া, আর কিছু নয়।

### তত্ত্ব: Action-এর জন্য সঠিক resource লাগে

Permissions policy হলো কয়েকটি **statement**-এর তালিকা। প্রতিটিতে একটি **effect**, কিছু **action**, কিছু **resource** আর চাইলে **condition** থাকে। একটি action শুধু তার নিজের ধরনের resource-এই কাজ করে:

| Action | যার ওপর কাজ করে | ARN |
| --- | --- | --- |
| `s3:ListBucket` | Bucket | `arn:aws:s3:::YOUR-BUCKET` |
| `s3:GetObject` | একটি object | `arn:aws:s3:::YOUR-BUCKET/red/*` |

ARN-এর ধরন ভুল হলে statement-টি বৈধ থাকে, কিন্তু কখনো মেলে না। এটি IAM-এর সবচেয়ে সাধারণ ভুলগুলোর একটি, তাই এটি ইচ্ছা করেই করবেন।

### ধাপ 2.1: সাধারণ একটি ভুলসহ policy

1. `dva-lab-reader` role খুলুন। **Add permissions**, তারপর **Create inline policy** চাপুন।
2. **JSON** বেছে নিয়ে সবকিছু মুছে এটি বসান:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["s3:ListBucket", "s3:GetObject"],
      "Resource": "arn:aws:s3:::YOUR-BUCKET/red/*"
    }
  ]
}
```

![দুটি action-এর জন্য একটিই statement। দেখতে ঠিকই লাগে।](images/iam/policy-wrong.webp)

3. **Next** চেপে policy-র নাম দিন `read-red`। এগোনোর আগে নীল message-টি পড়ুন।

![Policy-র একটি অংশ যে কিছুই করে না, console সেটি আগেই জানে।](images/iam/policy-warning.webp)

4. তবু **Create policy** চাপুন।

### ধাপ 2.2: পরীক্ষার ব্যবস্থা তৈরি করুন

Console-এর S3 পাতাগুলো একসঙ্গে কয়েকটি request পাঠায়, তাই **একটি** action কী করে তা সেখানে দেখা যায় না। নিখুঁত পরীক্ষার জন্য ওপরের terminal icon দিয়ে **CloudShell** খুলুন। এতে AWS CLI আছে, আর এটি আপনার নিজের identity ব্যবহার করে।

এই অংশটি paste করুন। দ্বিতীয় লাইনে আপনার bucket-এর নাম দিন:

```bash
mkdir -p ~/dva-iam && cd ~/dva-iam
export AWS_PAGER="" BUCKET=YOUR-BUCKET
export ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
cat > session.sh <<'END'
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
END
cat > as.sh <<'END'
#!/bin/bash
unset AWS_PROFILE
source session.env
"$@"
END
cat > read.sh <<'END'
#!/bin/bash
aws s3api get-object --bucket "$BUCKET" --key "$1" file.txt > /dev/null && cat file.txt
END
cat > list.sh <<'END'
#!/bin/bash
aws s3api list-objects-v2 --bucket "$BUCKET" --prefix "$1" --query "Contents[].Key" --output text
END
chmod +x *.sh
```

**Switch role** যা করে, `session.sh`-ও তা-ই করে: একটি role assume করে তিনটি মান রেখে দেয়। `as.sh` সেগুলো দিয়ে একটি command চালায়। পরে CloudShell বন্ধ হয়ে গেলে প্রথম তিনটি লাইন আবার চালান।

Role-টি assume করুন:

```bash
./session.sh reader
```

এখন আপনি কে, দেখুন:

```bash
./as.sh aws sts get-caller-identity
```

একটি red file পড়ুন:

```bash
./as.sh ./read.sh red/plan.txt
```

Red file-গুলোর list দেখার চেষ্টা করুন:

```bash
./as.sh ./list.sh red/
```

Identity এখন `assumed-role/dva-lab-reader/lab`: role-এর নাম ও session-এর নাম। File পড়া যায়। কিন্তু policy-তে `s3:ListBucket` থাকলেও তালিকা দেখা যায় না:

```text
User: arn:aws:sts::111122223333:assumed-role/dva-lab-reader/lab is not authorized to perform:
s3:ListBucket on resource: "arn:aws:s3:::YOUR-BUCKET"
because no identity-based policy allows the s3:ListBucket action
```

Message-টি বলে দেয় **কে**, **কোন action**, **কোন resource** আর **কোন ধরনের policy**। Resource এখানে bucket নিজেই, আর আমাদের policy-তে সেটির কথা কোথাও নেই। Console-ও এমন message দেখায়। Role-টি IAM খুলতে গেলে এটি এসেছিল:

![Console-এর message-এ একই চারটি তথ্য।](images/iam/denied-message.webp)

### ধাপ 2.3: ঠিক করুন

Role-এর পাতায় `read-red` খুলে **Edit** চাপুন, আর সবকিছু মুছে এটি বসান। তারপর **Next** ও **Save changes** চাপুন।

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "s3:ListBucket",
      "Resource": "arn:aws:s3:::YOUR-BUCKET",
      "Condition": { "StringLike": { "s3:prefix": "red/*" } }
    },
    {
      "Effect": "Allow",
      "Action": "s3:GetObject",
      "Resource": "arn:aws:s3:::YOUR-BUCKET/red/*"
    }
  ]
}
```

![দুটি statement: একটি bucket-এর জন্য, একটি object-এর জন্য।](images/iam/policy-right.webp)

সতর্কবার্তাটি আর নেই। CloudShell-এ আবার পরীক্ষা করুন:

```bash
./as.sh ./list.sh red/
```

Blue file-গুলোর list দেখার চেষ্টা করুন:

```bash
./as.sh ./list.sh blue/
```

একটি blue file পড়ার চেষ্টা করুন:

```bash
./as.sh ./read.sh blue/plan.txt
```

Red file-গুলোর তালিকা আসে, আর blue-র দুটি request-ই ফিরিয়ে দেওয়া হয়। নতুন session লাগেনি, কারণ AWS **প্রতিটি request-এ** role-এর policy যাচাই করে। কোন prefix-এর তালিকা দেখা যাবে, **condition** সেটি সীমিত করে, কারণ শুধু bucket-এর ARN দিয়ে তা বলা যায় না।

- [ ] Red কাজ করে, blue করে না
- [ ] `ListBucket`-এর কোন ARN লাগে আর `GetObject`-এর কোনটি, জানেন

> **পরীক্ষার সূত্র:** "can download, but listing returns `AccessDenied`" মানে **bucket-এর** ARN-এ `s3:ListBucket` নেই, অর্থাৎ `/*` ছাড়া ARN-টিতে।

## লেভেল 3: Deny করুন, আর না চালিয়েই পরীক্ষা করুন

**লক্ষ্য:** একটি file আটকে দেওয়া, আর সিদ্ধান্ত কী হবে তা আগেই বলা।

### তত্ত্ব: AWS কীভাবে সিদ্ধান্ত নেয়

```flow
প্রযোজ্য কোনো policy কি **Deny** বলছে?
হ্যাঁ: denied, আর যা-ই অনুমোদিত থাকুক | না: পরের ধাপে যান
Boundary ও session policy থাকলে, সেগুলো কি অনুমোদন করে?
না: denied | হ্যাঁ: পরের ধাপে যান
কোনো policy কি এটি **allow** করে?
হ্যাঁ: **allowed** | না: denied
```

**Explicit deny** সব সময় জেতে। আরেকটি allow যোগ করে এটি ঠিক করা যায় না: deny-টিই বদলাতে বা সরাতে হয়। কিছু ঘটার আগেই দুটি tool সাহায্য করে:

- **Policy simulator** বলে দেয়, আপনার policy-গুলো কী **করবে**।
- **IAM Access Analyzer** policy-র ভুল খুঁজে দেয়। এটি CloudTrail-এর activity থেকে policy লিখতেও পারে, আর account-এর বাইরে share করা resource খুঁজে বের করতে পারে।

### ধাপ 3.1: AWS-কে একটি ঝুঁকিপূর্ণ policy যাচাই করতে দিন

1. Role-এর পাতায় **Add permissions**, তারপর **Create inline policy**, তারপর **JSON** চাপুন।
2. এটি লিখুন, কিন্তু **সেভ করবেন না**:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    { "Effect": "Allow", "Action": "iam:PassRole", "Resource": "*" }
  ]
}
```

3. Editor-এর নিচে **Security** খুলুন।

![আপনি লেখার সময়েই Access Analyzer policy-টি যাচাই করে।](images/iam/passrole.webp)

যার `*`-এ **`iam:PassRole`** আছে, সে একটি শক্তিশালী role দিয়ে function বানিয়ে সেটির মাধ্যমে কাজ করতে পারে। কোন কোন role দেওয়া যাবে, সব সময় নাম দিয়ে বলে দিন।

### ধাপ 3.2: একটি explicit deny যোগ করুন

লেখাটি মুছে এই policy বসান, **Next** চাপুন, নাম দিন `protect-budget`, আর তৈরি করুন:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Deny",
      "Action": "s3:*",
      "Resource": "arn:aws:s3:::YOUR-BUCKET/red/budget.txt"
    }
  ]
}
```

### ধাপ 3.3: Simulator-কে জিজ্ঞেস করুন

1. Role-এর পাতায় **Simulate** চাপুন। এই role ও তার policy-গুলো নিয়ে policy simulator খুলবে।
2. **Add actions** চেপে **S3** service বেছে নিন। `GetObject` খুঁজে টিক দিন, আর **Add actions** চাপুন।
3. Table-এ **Resource**-এর নিচের মানটিতে চাপুন। **Specific**, তারপর **object** ধরনটি বেছে নিয়ে লিখুন `arn:aws:s3:::YOUR-BUCKET/red/budget.txt`। সেভ করুন।
4. পাতায় **Service control policies**-এর switch থাকলে সেটি বন্ধ করুন, যাতে শুধু নিজের policy-গুলোর ফল দেখেন।
5. **Simulate** চাপুন।

![S3-তে একটি request-ও না পাঠিয়ে explicit deny দেখা গেল।](images/iam/explicit-deny.webp)

6. Resource বদলে `red/plan.txt`, তারপর `blue/plan.txt` দিয়ে প্রতিটি simulate করুন। প্রথমটি allowed। দ্বিতীয়টিও denied, তবে শুধু এই কারণে যে কিছুই সেটি অনুমোদন করে না।

> Simulator আগে আলাদা একটি website ছিল, `policysim.aws.amazon.com`। AWS এটি 31 মার্চ 2027-এ বন্ধ করবে, তাই পুরোনো guide-এ সেটি দেখতে পারেন।

এবার আসল request-এর সঙ্গে মেলান:

```bash
./as.sh ./read.sh red/budget.txt
```

Message-টি শেষ হয় `with an explicit deny in an identity-based policy` দিয়ে।

- [ ] দুই ধরনের deny-র পার্থক্য ব্যাখ্যা করতে পারেন
- [ ] Request না পাঠিয়েই একটি সিদ্ধান্ত পরীক্ষা করেছেন

> **পরীক্ষার সূত্র:** "test a policy without affecting anything" মানে policy simulator। "Find resources shared with other accounts" বা "generate a policy from activity" মানে IAM Access Analyzer।

## লেভেল 4: একটি session সীমিত করুন

**লক্ষ্য:** role যতটা অনুমোদন করে তার চেয়ে কম, অল্প সময়ের জন্য দেওয়া।

### তত্ত্ব: Session policy

কখনো কখনো একটি কাজের জন্য যা দরকার, role তার চেয়ে বেশি অনুমোদন করে। `AssumeRole`-এর সঙ্গে একটি **session policy** পাঠাতে পারেন। তখন session শুধু তা-ই পায়, যা role **এবং** session policy দুটিই অনুমোদন করে।

| | Role-এর policy | Session policy | Session |
| --- | --- | --- | --- |
| Red plan পড়া | Allow | Allow | **Allowed** |
| Red file-এর তালিকা | Allow | কিছু নেই | Denied |
| Blue plan পড়া | কিছু নেই | Allow | Denied |

Session policy **কখনো** permission যোগ করে না। Console-এর **Switch role** পাতা দিয়ে এটি পাঠানো যায় না, তাই এই লেভেল CloudShell-এ চলে।

### ধাপ 4.1: একটি session policy পাঠান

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
./as.sh ./list.sh red/
```

Blue plan পড়ার চেষ্টা করুন:

```bash
./as.sh ./read.sh blue/plan.txt
```

2 ঘণ্টার একটি session চান:

```bash
./session.sh reader --duration-seconds 7200
```

- Red plan পড়া যায়।
- তালিকা দেখা যায় না, message বলে `because no session policy allows the s3:ListBucket action`। এবার policy-র ধরনটি আলাদা।
- Blue plan-ও পড়া যায় না, কারণ role সেটি অনুমোদন করে না।
- শেষ command-টি ফিরিয়ে দেওয়া হয়: `The requested DurationSeconds exceeds the MaxSessionDuration set for this role`।

এই সীমাটি role-এর পাতায় **Maximum session duration**-এর নিচে দেখতে পাবেন। **Summary**-র পাশের **Edit** দিয়ে এটি সর্বাধিক 12 ঘণ্টা করা যায়। এখানে 1 ঘণ্টাই রাখুন।

- [ ] Blue file কেন পড়া গেল না, ব্যাখ্যা করতে পারেন
- [ ] Role-এর maximum session duration খুঁজে পেয়েছেন

> **পরীক্ষার সূত্র:** "give each caller less than the role allows, without creating more roles" মানে session policy।

## লেভেল 5: সব team-এর জন্য একটিই role

**লক্ষ্য:** প্রতিটি team-এর আলাদা role-এর বদলে tag ব্যবহার করে এমন একটি role রাখা।

### তত্ত্ব: Attribute-based access control

50টি team হলে প্রায় একই রকম 50টি role আপনি চাইবেন না। Team-এর নাম tag হিসেবে **session**-এ দিন, আর একটি policy-কে মেলাতে দিন। একে বলে **attribute-based access control** (ABAC)।

`${aws:PrincipalTag/team}` একটি **policy variable**। AWS প্রতিটি request-এ এর জায়গায় session-এর tag বসায়। **Trust policy**-তে দুটি জিনিস থাকতে হবে:

- `sts:TagSession`, কারণ tag পাঠানো আলাদা একটি action
- `aws:RequestTag/team`-এর ওপর একটি condition। এটি না থাকলে caller যেকোনো মান দিতে পারত, আর পুরো ধারণাটিই অনিরাপদ হতো।

### ধাপ 5.1: Role তৈরি করুন

1. IAM-এ **Create role**, তারপর **Custom trust policy** চাপুন। সবকিছু মুছে এটি বসান:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": { "AWS": "arn:aws:iam::111122223333:root" },
      "Action": ["sts:AssumeRole", "sts:TagSession"],
      "Condition": { "StringEquals": { "aws:RequestTag/team": ["red", "blue"] } }
    }
  ]
}
```

![শুধু red বা blue tag থাকলেই session শুরু হতে পারে।](images/iam/trust-tags.webp)

2. **Next**, তারপর **Create inline policy** চাপুন, আর সবকিছু মুছে এটি বসান:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "s3:ListBucket",
      "Resource": "arn:aws:s3:::YOUR-BUCKET",
      "Condition": { "StringLike": { "s3:prefix": "${aws:PrincipalTag/team}/*" } }
    },
    {
      "Effect": "Allow",
      "Action": "s3:GetObject",
      "Resource": "arn:aws:s3:::YOUR-BUCKET/${aws:PrincipalTag/team}/*"
    }
  ]
}
```

![এখনকার ও ভবিষ্যতের সব team-এর জন্য একই policy।](images/iam/team-policy.webp)

3. **Next** চাপুন। Role-এর নাম দিন `dva-lab-team`, আর inline policy-র নাম বদলে `own-files` করুন। Role-টি তৈরি করুন।

### ধাপ 5.2: দুটি session, দুই রকম দৃশ্য

**Switch role** দিয়ে tag পাঠানো যায় না, তাই CloudShell ব্যবহার করুন:

Red team-এর একটি session শুরু করুন:

```bash
./session.sh team --tags Key=team,Value=red
```

Red file-গুলোর list দেখুন:

```bash
./as.sh ./list.sh red/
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

একই role এক session-কে red file আর অন্যটিকে blue file দেখায়। শেষ দুটি command ব্যর্থ হয়। `admin`-সহ command-টির `sts:TagSession`-এর অনুমতি নেই, আর tag ছাড়া command-টির `sts:AssumeRole`-এর অনুমতি নেই।

- [ ] একটি policy-তেই দুই team-এর কাজ হয়েছে
- [ ] Trust policy-কে কেন tag যাচাই করতে হয়, জানেন

> **পরীক্ষার সূত্র:** "many teams or projects, and new ones shouldn't need new policies" মানে ABAC, যেখানে `aws:PrincipalTag` একটি path বা `aws:ResourceTag`-এর সঙ্গে মেলানো হয়।

## লেভেল 6: সর্বোচ্চ সীমা বসান

**লক্ষ্য:** কেউ যে policy-ই যোগ করুক, একটি role সর্বোচ্চ কী করতে পারবে তা বেঁধে দেওয়া।

### তত্ত্ব: Permissions boundary

**Permissions boundary** হলো একটি managed policy, যা একটি role বা user-এর সর্বোচ্চ সীমা ঠিক করে। এটি নিজে কোনো অনুমতি দেয় না। Role শুধু তা-ই পায়, যা তার নিজের policy **এবং** boundary দুটিই অনুমোদন করে।

| Request | Role-এর policy | Boundary | ফল |
| --- | --- | --- | --- |
| Bucket-এর তালিকা | অনুমোদন করে | অনুমোদন করে | অনুমোদিত |
| Queue-র তালিকা | অনুমোদন করে | করে না | Denied: `because no permissions boundary allows` |
| একটি file পড়া | করে না | অনুমোদন করে | Denied: `because no identity-based policy allows` |

### ধাপ 6.1: Boundary তৈরি করুন

1. IAM-এ **Policies** খুলে **Create policy**, তারপর **JSON** চাপুন। এটি ব্যবহার করুন:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    { "Effect": "Allow", "Action": ["s3:*", "logs:*"], "Resource": "*" }
  ]
}
```

2. **Next** চাপুন, নাম দিন `dva-lab-boundary`, আর তৈরি করুন।

![Boundary একটি সাধারণ managed policy-ই। কীভাবে যুক্ত করছেন, পার্থক্য সেখানেই।](images/iam/boundary-policy.webp)

### ধাপ 6.2: Boundary-সহ একটি role তৈরি করুন

1. একটি role তৈরি করুন। **AWS account** ও **This account** বেছে নিয়ে **Next** চাপুন।
2. **Create inline policy** চেপে এটি ব্যবহার করুন:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    { "Effect": "Allow", "Action": ["s3:ListAllMyBuckets", "sqs:ListQueues"], "Resource": "*" }
  ]
}
```

3. Editor-এর নিচে **Set permissions boundary** খুলুন। **Use a permissions boundary to control the maximum role permissions** বেছে নিন, `dva-lab-boundary` খুঁজে সেটি select করুন।

![Boundary আলাদাভাবে বাছতে হয়, role-এর নিজের policy-র সঙ্গে নয়।](images/iam/boundary-choice.webp)

4. **Next** চাপুন। Role-এর নাম দিন `dva-lab-limited`, আর inline policy-র নাম `generous`। Role-টি তৈরি করুন।

![Role-এর পাতায় policy ও boundary দুটি আলাদা জায়গায় দেখানো হয়।](images/iam/boundary-role.webp)

### ধাপ 6.3: Table-টি মিলিয়ে দেখুন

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

ফলগুলো ওপরের table-এর তিনটি সারির সঙ্গে মেলে।

Boundary দিয়ে নিরাপদে দায়িত্ব ভাগ করা যায়। Developer role তৈরি করতে পারবেন, কিন্তু শুধু সেই role, যাতে আপনার boundary আছে। সেই developer-এর policy এমন হবে। এটি আপনাকে তৈরি করতে হবে না:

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

পূর্ণাঙ্গ policy developer-কে boundary সরানো বা তার policy বদলানো থেকেও আটকায়।

- [ ] Table-এর প্রতিটি সারির ফল অনুমান করতে পারেন
- [ ] Boundary সাধারণ policy থেকে কীভাবে আলাদা, বলতে পারেন

> **পরীক্ষার সূত্র:** "developers must create roles, but never exceed certain permissions" মানে permissions boundary। পুরো account-এর জন্য একই ধরনের সীমা হলো AWS Organizations-এর **service control policy**।

## লেভেল 7: Code-কে role বদলাতে দিন

**লক্ষ্য:** এমন একটি function, যা দুই team-এর কাজই করে, কিন্তু কখনো গুলিয়ে ফেলতে পারে না।

### তত্ত্ব: Code-এ role

Lambda function তার **execution role** থেকে credentials পায়। এই function-এর নিজের role কোনো file পড়তে পারে না। প্রতিটি request-এ এটি সঠিক tag দিয়ে `dva-lab-team` assume করে। Code-এ bug থাকলে আর ভুল file চাইলেও IAM ফিরিয়ে দেয়।

```flow
Red team-এর একটি request
Function `team=red` tag দিয়ে `AssumeRole` call করে
নতুন একটি S3 client সেই **temporary credentials** ব্যবহার করে
Red file: allowed | Blue file: **AccessDenied**
```

একটি role অন্য role assume করলে তাকে বলে **role chaining**, আর এমন session **সর্বোচ্চ 1 ঘণ্টা** থাকে।

### ধাপ 7.1: Function-এর role তৈরি করুন

1. IAM-এ একটি role তৈরি করুন। **AWS service** রেখে use case হিসেবে **Lambda** বেছে নিন।

![এবার একটি service-কে trust করা হচ্ছে, account-কে নয়।](images/iam/lambda-trust.webp)

2. **Next** চেপে `AWSLambdaBasicExecutionRole` খুঁজে টিক দিন। এটি শুধু log লেখার অনুমতি দেয়, আর কিছু নয়।
3. Role-এর নাম দিন `dva-lab-team-files-role`, আর তৈরি করুন।

### ধাপ 7.2: Function তৈরি করুন

1. **Lambda**-তে **Create function** চেপে নাম দিন `dva-lab-team-files`।

::: python
2. Runtime হিসেবে **Python 3.13** বেছে নিন।
:::

::: node
2. Runtime হিসেবে **Node.js 24.x** বেছে নিন।
:::

3. **Additional settings** খুলুন। **ARM64 architecture** চালু করুন।
4. **Custom execution role** চালু করুন। Panel-এ **Use existing role** বেছে নিয়ে `dva-lab-team-files-role` select করুন, আর সেভ করুন। **এটি বাদ দেবেন না**, নইলে console এমন একটি role বানাতে পারে, যা বেশির ভাগ AWS service ব্যবহার করতে পারে।

![Automatic role-এর বদলে আমাদের সীমিত role বাছা হয়েছে।](images/iam/function-role.webp)

5. Function-টি তৈরি করুন। এইমাত্র আপনি একটি service-কে একটি role দিলেন। এর জন্য `lambda:CreateFunction`-এর সঙ্গে `iam:PassRole`-ও লাগে। Administrator-এর দুটিই থাকে, কিন্তু developer বা pipeline-এর প্রায়ই দ্বিতীয়টি থাকে না।

### ধাপ 7.3: Code যোগ করুন

::: python
**Code** tab-এ `lambda_function.py`-এর সবকিছু মুছে এটি বসান, আর **Deploy** চাপুন:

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


def lambda_handler(event, context):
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
:::

::: node
**Code** tab-এ `index.mjs`-এর সবকিছু মুছে এটি বসান, আর **Deploy** চাপুন:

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
:::

তারপর **Configuration** খুলুন:

1. **General configuration**-এ memory 256 MB আর timeout 30 সেকেন্ড করুন।
2. **Environment variables**-এ এই দুটি যোগ করুন:

| Key | মান |
| --- | --- |
| `BUCKET` | আপনার bucket-এর নাম |
| `ROLE_ARN` | `arn:aws:iam::111122223333:role/dva-lab-team` |

ল্যাব ছোট রাখতে function-টি request থেকে team-এর নাম নেয়। আসল system-এ এটি **যাচাই করা token** থেকে নিন, caller নিজে লিখতে পারে এমন কিছু থেকে কখনো নয়।

### ধাপ 7.4: Role বদলানোর অনুমতি দিন

1. **Test** tab-এ event হিসেবে `{"team": "red"}` লিখে **Test** চাপুন। উত্তর আসবে `{"problem": "access denied"}`।

Team role পুরো account-কে trust করে, কিন্তু function-এর role-এর সেটি assume করার permission নেই। পুরো account-কে trust করলে **দুই পক্ষকেই** হ্যাঁ বলতে হয়।

2. IAM-এ `dva-lab-team-files-role` খুলে এই inline policy যোগ করুন। নাম দিন `switch`:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["sts:AssumeRole", "sts:TagSession"],
      "Resource": "arn:aws:iam::111122223333:role/dva-lab-team"
    }
  ]
}
```

3. প্রায় দশ সেকেন্ড অপেক্ষা করে এই event-গুলো পরীক্ষা করুন:

| Event | যা দেখবেন |
| --- | --- |
| `{"team": "red"}` | দুটি red file |
| `{"team": "blue", "key": "blue/plan.txt"}` | `blue plan` |
| `{"team": "blue", "key": "red/plan.txt"}` | `access denied` |
| `{"team": "green"}` | `access denied` |

![Blue team একটি red file চাইছে। Code এটি যাচাই করে না, IAM ফিরিয়ে দেয়।](images/iam/test-denied.webp)

`green`-কে trust policy ফিরিয়ে দেয়। আমাদের code প্রতিটি call-এ STS-এর কাছে যায়। ব্যস্ত function হলে প্রতিটি team-এর credentials মেয়াদ শেষ হওয়ার একটু আগ পর্যন্ত রেখে দিত।

- [ ] Function এমন file পড়েছে, যা তার নিজের role পড়তে পারে না
- [ ] Role বদলাতে যে দুটি permission লেগেছে, বলতে পারেন

> **পরীক্ষার সূত্র:** SDK নির্দিষ্ট ক্রমে credentials খোঁজে, আর প্রথম যেটি পায় সেখানেই থামে: code, environment variable, তারপর profile ও role। তাই environment variable-এ থাকা পুরোনো key EC2-র role-এর চেয়ে আগে ধরা হয়। Code-এ কখনো key লিখবেন না। SDK-কে role খুঁজে নিতে দিন।

## লেভেল 8: বাইরের মানুষ ও অন্য account

**লক্ষ্য:** অন্য কোম্পানিকে একটি role ব্যবহার করতে দেওয়া, কিন্তু কেউ যেন তাকে ঠকাতে না পারে।

### তত্ত্ব: Confused deputy

একটি monitoring কোম্পানির অনেক customer। প্রতিটি customer এমন একটি role বানায়, যা কোম্পানিটিকে trust করে। অন্য কোনো customer কোম্পানিটিকে **আপনার** role-এর ARN দিয়ে আপনার data দেখে ফেলতে পারে। এটিই **confused deputy** সমস্যা। তাই কোম্পানিটি প্রতিটি customer-কে আলাদা **external ID** দেয়, আর আপনি trust policy-তে আপনারটি চান।

External ID password নয়, আর AWS এটিকে গোপন কিছু হিসেবে দেখে না।

### ধাপ 8.1: External ID বাধ্যতামূলক করুন

1. একটি role তৈরি করুন। **AWS account** বেছে নিন। এখানে দুই কোম্পানির ভূমিকাতেই আমরা, তাই **This account** রাখুন। বাস্তবে **Another AWS account** বেছে নিয়ে কোম্পানিটির number দিন।
2. **Require external ID**-তে টিক দিয়ে লিখুন `customer-4711`।

![Console সতর্ক করে যে Switch Role দিয়ে external ID পাঠানো যায় না।](images/iam/external-id.webp)

3. কোনো policy যোগ না করে দুবার **Next** চাপুন। Role-এর নাম দিন `dva-lab-partner`, আর তৈরি করুন। Trust policy-তে এখন `sts:ExternalId`-এর ওপর একটি condition আছে।

CloudShell-এ পরীক্ষা করুন:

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

শুধু শেষেরটি কাজ করে।

### ধাপ 8.2: Console-এ প্রত্যাখ্যানের কারণ পড়ুন

প্রথম দুটি command-এর message-এর শেষে একটি address থাকে। একই browser-এ সেগুলোর একটি খুলুন।

![AWS একটি ফিরিয়ে দেওয়া request ব্যাখ্যা করছে: কে চেয়েছে, কী চেয়েছে, আর কোন মানগুলো মেলানো হয়েছে।](images/iam/authorization-details.webp)

ফল হলো **implicit deny**, কারণ কোনো statement মেলেনি। **Evaluation details**-এ এই request-এর সেই মানগুলো পাবেন, যেগুলো condition-এ ব্যবহার করা যায়।

### ধাপ 8.3: Share করার উপায়গুলো তুলনা করুন

| যা চান | যা ব্যবহার করবেন | কাকে অনুমোদন করতে হবে |
| --- | --- | --- |
| অন্য account আপনারটিতে কাজ করবে | সেই account-কে trust করে এমন role | আপনার trust policy **এবং** caller-এর নিজের policy |
| অন্য account একটি bucket, queue বা key পড়বে | সেই account-এর নামসহ resource-based policy | সেই policy **এবং** caller-এর নিজের policy |
| একটি AWS service আপনার resource ব্যবহার করবে | `Service` principal-সহ resource-based policy | সেই policy, `aws:SourceArn` বা `aws:SourceAccount`-সহ |
| AWS key ছাড়া GitHub বা অন্য system | OpenID Connect provider-সহ role | Trust policy, শুধু আপনার repository-তে সীমিত |

**একই** account-এ সাধারণত একটি allow-ই যথেষ্ট: identity-র policy থেকে, বা resource-এর policy থেকে। **ভিন্ন** account হলে দুটিই লাগে। KMS key ও role-এর trust policy-র মত সব সময় লাগে।

- [ ] Confused deputy নিজের ভাষায় ব্যাখ্যা করতে পারেন
- [ ] কখন দুই পক্ষকেই অনুমোদন করতে হয়, জানেন

> **পরীক্ষার সূত্র:** "a third party needs access to our account" মানে external ID-সহ একটি role, key-সহ IAM user কখনো নয়।

## লেভেল 9: Template থেকে আবার তৈরি করুন

**লক্ষ্য:** team role, সীমা ও function একটি file-এ বর্ণনা করা।

### তত্ত্ব: Template-এ IAM

Click যাচাই করা যায় না, হুবহু আবার করাও যায় না। **AWS SAM** একটি template-এ system-টি বর্ণনা করে, আর **AWS CloudFormation** সেটি একটি **stack** হিসেবে তৈরি করে। IAM-এর ক্ষেত্রে তিনটি বিষয় বিশেষ:

- SAM নিজেই function-এর role বানায়, আর নাম দেয় `TeamFilesRole`: function-এর নামের সঙ্গে `Role`।
- `${!aws:PrincipalTag/team}`-এ বিস্ময়চিহ্ন আছে, কারণ এটি `!Sub`-এর ভেতরে। এটি CloudFormation-কে বলে variable-টি IAM-এর জন্য রেখে দিতে।
- Template যে role বানাতে পারবে, তা আপনাকে নিশ্চিত করতে হয়। CLI-তে এর নাম `CAPABILITY_IAM`, আর role-এর নাম নির্দিষ্ট করা থাকলে `CAPABILITY_NAMED_IAM`।

### ধাপ 9.1: File-গুলো তৈরি করুন

::: python
আপনার computer-এ ধাপ 7.3-এর code `lambda_function.py` নামে সেভ করুন, আর `team_files.zip` নামের একটি zip file-এ রাখুন। File-টি zip-এর একদম ওপরে থাকতে হবে, কোনো folder-এর ভেতরে নয়।
:::

::: node
আপনার computer-এ ধাপ 7.3-এর code `index.mjs` নামে সেভ করুন, আর `team_files.zip` নামের একটি zip file-এ রাখুন। File-টি zip-এর একদম ওপরে থাকতে হবে, কোনো folder-এর ভেতরে নয়।
:::

এটি `template.yaml` নামে সেভ করুন:

```yaml
AWSTemplateFormatVersion: "2010-09-09"
Transform: AWS::Serverless-2016-10-31
Description: DVA lab - one role for every team

Parameters:
  Runtime:
    Type: String
    Default: python3.13
    AllowedValues:
      - python3.13
      - nodejs24.x
  Handler:
    Type: String
    Default: lambda_function.lambda_handler
    AllowedValues:
      - lambda_function.lambda_handler
      - index.handler
  CodeBucket:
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
      CodeUri:
        Bucket: !Ref CodeBucket
        Key: code/team_files.zip
      Handler: !Ref Handler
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

S3-তে আপনার bucket খুলে `code` নামে একটি folder তৈরি করুন। দুটি file-ই সেখানে upload করুন।

![দুটি file-ই code folder-এ থাকবে।](images/iam/code-upload.webp)

### ধাপ 9.2: CloudFormation-এর জন্য একটি role তৈরি করুন

নিজের role না থাকলে stack আপনার সব permission ব্যবহার করত। তাই আগে একটি সীমিত role বানান।

1. IAM-এ একটি role তৈরি করুন। **AWS service** রেখে **CloudFormation** বেছে নিন, আর নিচে **CloudFormation** use case-টি select করুন।
2. **Create inline policy** চেপে এটি ব্যবহার করুন:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "ReadTheCode",
      "Effect": "Allow",
      "Action": "s3:GetObject",
      "Resource": "arn:aws:s3:::dva-lab-teams-*/code/*"
    },
    {
      "Sid": "UseTheSamTransform",
      "Effect": "Allow",
      "Action": "cloudformation:CreateChangeSet",
      "Resource": "arn:aws:cloudformation:ap-southeast-1:aws:transform/Serverless-2016-10-31"
    },
    {
      "Sid": "ManageTheBucketAndFunction",
      "Effect": "Allow",
      "Action": ["s3:CreateBucket", "s3:DeleteBucket", "lambda:*"],
      "Resource": [
        "arn:aws:s3:::dva-lab-teams-*",
        "arn:aws:lambda:ap-southeast-1:*:function:dva-lab-teams-*"
      ]
    },
    {
      "Sid": "ManageTheRolesAndTheLimit",
      "Effect": "Allow",
      "Action": [
        "iam:CreateRole", "iam:DeleteRole", "iam:GetRole", "iam:PassRole",
        "iam:AttachRolePolicy", "iam:DetachRolePolicy", "iam:GetRolePolicy",
        "iam:PutRolePolicy", "iam:DeleteRolePolicy", "iam:TagRole", "iam:UntagRole",
        "iam:PutRolePermissionsBoundary", "iam:CreatePolicy", "iam:DeletePolicy",
        "iam:GetPolicy", "iam:GetPolicyVersion", "iam:ListPolicyVersions"
      ],
      "Resource": [
        "arn:aws:iam::*:role/dva-lab-teams-*",
        "arn:aws:iam::*:policy/dva-lab-teams-*"
      ]
    }
  ]
}
```

3. Role-এর নাম দিন `dva-lab-cfn-role`, আর inline policy-র নাম `build-the-stack`।

প্রতিটি resource-এর নাম `dva-lab-teams-` দিয়ে শুরু, কারণ CloudFormation নিজের দেওয়া নাম stack-এর নাম দিয়ে শুরু করে। `iam:PassRole`-ও একইভাবে সীমিত।

### ধাপ 9.3: Stack তৈরি করুন

1. আপনার bucket-এর নাম বসিয়ে এই address খুলুন। এটি একটি **quick create** link, যা form-টি আপনার হয়ে পূরণ করে:

```text
https://ap-southeast-1.console.aws.amazon.com/cloudformation/home?region=ap-southeast-1#/stacks/create/review?templateURL=https://YOUR-BUCKET.s3.ap-southeast-1.amazonaws.com/code/template.yaml&stackName=dva-lab-teams
```

::: python
2. **CodeBucket**-এ আপনার bucket-এর নাম দিন। `lambda_function.lambda_handler` ও `python3.13` রেখে দিন।
:::

::: node
2. **CodeBucket**-এ আপনার bucket-এর নাম দিন। `index.handler` ও `nodejs24.x` বেছে নিন।
:::

3. **Permissions**-এ `dva-lab-cfn-role` select করুন।

![CloudFormation এই role দিয়ে কাজ করে, আপনার permission দিয়ে নয়।](images/iam/stack-role.webp)

4. শেষের তিনটি বাক্স পড়ুন, টিক দিন, আর **Create stack** চাপুন।

![Capability-গুলোর console রূপ। যে template পড়েননি, তার জন্য কখনো এগুলোতে টিক দেবেন না।](images/iam/stack-ack.webp)

5. **Resources** tab খুলে সবকিছু complete না হওয়া পর্যন্ত refresh করুন। প্রায় এক মিনিট লাগে।

![একটি file থেকে ছয়টি resource, যার চারটিই IAM-এর।](images/iam/stack-resources.webp)

6. Lambda-তে নতুন function-টি খুলে `{"team": "red"}` দিয়ে পরীক্ষা করুন। উত্তরে একটি খালি তালিকা আসবে, কারণ stack নিজের জন্য নতুন খালি bucket বানিয়েছে। খালি তালিকা মানেই সফল: role বদলানো কাজ করেছে।

- [ ] Stack complete, আর তার function উত্তর দেয়
- [ ] বিস্ময়চিহ্নটি কেন আছে, ব্যাখ্যা করতে পারেন

> **পরীক্ষার সূত্র:** deployment-এ `InsufficientCapabilities` মানে template IAM resource বানায়, কিন্তু কেউ তা নিশ্চিত করেনি। `CAPABILITY_IAM` বা `CAPABILITY_NAMED_IAM` যোগ করুন।

## কোনো সমস্যা হলে

| যা দেখছেন | সম্ভাব্য কারণ | যা করবেন |
| --- | --- | --- |
| IAM-এ কিছুই সম্পাদনা করা যাচ্ছে না | আপনি এখনো ল্যাবের role ব্যবহার করছেন | Account menu-তে **Switch back** চাপুন |
| `because no identity-based policy allows` | Action বা resource ARN নেই | Message-এর resource policy-র সঙ্গে মেলান |
| `with an explicit deny in` | একটি deny খাটছে | Deny বদলান। আরেকটি allow-তে কাজ হবে না। |
| `because no session policy allows` | Session সীমিত করা হয়েছে | `AssumeRole`-এ পাঠানো policy বদলান |
| `because no permissions boundary allows` | Boundary ছোট | অনুমতি থাকলে boundary বড় করুন |
| `not authorized to perform: sts:AssumeRole` | Trust policy, তার condition, বা caller-এর policy | তিনটিই দেখুন |
| `not authorized to perform: sts:TagSession` | Trust policy বা caller-এর এই action নেই, অথবা tag-এর মান অনুমোদিত নয় | Tag-টি trust policy-র সঙ্গে মেলান |
| Simulator বলছে `Denied by AWS Organizations` | এতে service control policy-ও ধরা হয়েছে | নিজের policy দেখতে switch-টি বন্ধ করুন |
| `Service or use case is required` | শুধু service বাছা হয়েছে, নিচের use case নয় | Use case-টি select করুন |
| CloudShell-এর script বলছে `Invalid bucket name` | CloudShell আবার শুরু হয়েছে, variable-গুলো নেই | ধাপ 2.2-এর প্রথম তিনটি লাইন চালান |
| `ExpiredToken` | Temporary credentials পুরোনো | আবার `./session.sh` চালান |
| পরিবর্তনের ফল এখনো নেই | IAM-এ ছড়াতে কয়েক সেকেন্ড লাগে | অপেক্ষা করে আবার চেষ্টা করুন |

## Clean up

শুধু এই ল্যাবে যা তৈরি হয়েছে, তা-ই মুছুন। নিশ্চিত করার আগে প্রতিটি বাক্সের নাম পড়ুন, কারণ মুছে ফেললে আর ফেরানো যায় না। আগে দেখে নিন, ওপরে ডান দিকে আপনার নিজের identity আছে, ল্যাবের কোনো role নয়।

1. **Stack:** CloudFormation-এ `dva-lab-teams` খুলে **Delete stack** চাপুন। এটি চলে যাওয়া পর্যন্ত অপেক্ষা করুন। এর জন্য `dva-lab-cfn-role` লাগে, তাই সেই role আগে মুছবেন না। Stack-এর নিজের bucket-এ file রেখে থাকলে আগে সেটি খালি করুন।
2. **Function:** Lambda-তে `dva-lab-team-files` মুছুন।
3. **Log:** CloudWatch-এ `/aws/lambda/dva-lab-team` দিয়ে শুরু log group-গুলো মুছুন।
4. **Bucket:** S3-তে আপনার `dva-lab-teams-` bucket খালি করে তারপর মুছুন।
5. **Role:** IAM-এ `dva-lab-reader`, `dva-lab-team`, `dva-lab-limited`, `dva-lab-partner`, `dva-lab-team-files-role` ও `dva-lab-cfn-role` মুছুন।
6. **Boundary:** IAM-এর **Policies**-এ `dva-lab-boundary` মুছুন। `dva-lab-limited` মোছার পরেই এটি করা যায়।
7. **CloudShell:** `rm -rf ~/dva-iam` চালান। এই folder-এ শেষ session-এর temporary credentials আছে।

- [ ] কোনো `dva-lab` role, policy, stack, function, log group বা bucket বাকি নেই
- [ ] Account menu-তে আপনার নিজের identity দেখাচ্ছে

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

- [Switch to a role in the console](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_use_switch-role-console.html)
- [Quick create links for stacks](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/cfn-console-create-stacks-quick-create-links.html)
- [AWS CloudShell](https://docs.aws.amazon.com/cloudshell/latest/userguide/welcome.html)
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
