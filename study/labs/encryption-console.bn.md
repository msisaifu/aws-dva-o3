# AWS console-এ encryption ও secrets ল্যাব

**Domains:** Security, Development with AWS Services, Troubleshooting and Optimization

এটি encryption ল্যাবের console সংস্করণ। AWS KMS-এ আপনি একটি key তৈরি করবেন, কে সেটি ব্যবহার করতে পারবে তা ঠিক করবেন, আর তা দিয়ে file, একটি bucket ও একটি মাত্র field encrypt করবেন। তারপর এমন একটি password রাখবেন, যা নিজেই বদলায়। সবকিছু click করে বানাবেন, আর গুরুত্বপূর্ণ পর্দাগুলোর আসল screenshot দেওয়া আছে। **প্রতিটি লেভেল শুরু হয় তত্ত্ব দিয়ে, তারপর সেটি console-এ হাতে-কলমে করবেন।** সব code **Python ও Node.js**-এ আছে।

```flow
**লেভেল 1 থেকে 3:** একটি key, data-র জন্য একটি label, আর বড় file
**লেভেল 4 থেকে 6:** কে key ব্যবহার করতে পারে, encrypted bucket, আর rotation
**লেভেল 7 থেকে 8:** আপনার code-এ encryption, আর যে password নিজে বদলায়
**লেভেল 9:** একই system একটি template থেকে
```

লেভেলগুলোর নম্বর ও বিষয় [CLI সংস্করণের](encryption.bn.html) মতোই। দুটিই করলে ভালো অনুশীলন হয়, তবে একটি পরিষ্কার করে অন্যটি শুরু করুন, কারণ দুটিতে একই নাম ব্যবহার করা হয়েছে। প্রতিটি লেভেলের শেষে একটি checklist আছে, তাই সেখানে সহজেই থামতে পারেন।

## Objectives

- [ ] Customer managed key তৈরি করা, এবং তা দিয়ে encrypt ও decrypt করা
- [ ] Encryption context দিয়ে data সুরক্ষিত করা
- [ ] Envelope encryption দিয়ে বড় file encrypt করা
- [ ] Key policy, IAM policy ও grant দিয়ে key নিয়ন্ত্রণ করা
- [ ] SSE-KMS-এর সবচেয়ে সাধারণ error খুঁজে বের করে ঠিক করা
- [ ] নিরাপদে key rotate, disable ও delete করা
- [ ] Secret রাখা, function থেকে পড়া, এবং স্বয়ংক্রিয়ভাবে rotate করা

## লেভেল 0: প্রস্তুতি

### যা যা লাগবে

- শেখার জন্য আলাদা একটি AWS account। যে account-এ আসল system চলে, সেটি কখনো নয়।
- এমন একটি IAM identity, যা KMS, Secrets Manager, Systems Manager, Lambda, S3, IAM ও CloudFormation পরিচালনা করতে পারে। Root user ব্যবহার করবেন না।
- একটি web browser। Console-এ key তৈরি ও পরিচালনা করা যায়, কিন্তু encrypt বা decrypt করার কোনো বোতাম নেই। সেটি করবেন **AWS CloudShell**-এ, যা console-এর ভেতরের একটি terminal।
- লেভেল 9-এর জন্য zip file বানানোর একটি উপায়

Lambda বা S3 নতুন লাগছে? আগে [Lambda](lambda-console.bn.html) ও [S3](s3-console.bn.html) console ল্যাব দুটি করুন।

> যেকোনো code block-এর ওপরের ট্যাব থেকে **আপনার ভাষা বেছে নিন**: Python বা Node.js। শেষ পর্যন্ত সেটিই রাখুন।

> **খরচ:** একই দিনে পরিষ্কার করলে কয়েক সেন্ট। একটি key-র খরচ মাসে US$1, একটি secret-এর মাসে US$0.40, আর দুটিই ঘণ্টা হিসেবে ধরা হয়। একটি key-র প্রথম দুটি rotation-এর প্রতিটি মাসে আরও US$1 যোগ করে। যে key delete হওয়ার অপেক্ষায় আছে, তার কোনো খরচ নেই।

### ধাপ 0.1: Region বেছে নিয়ে CloudShell খুলুন

1. AWS console-এ sign in করুন, ওপরে ডান দিকের Region menu খুলে **Asia Pacific (Singapore)**, `ap-southeast-1` বেছে নিন।
2. ওপরের CloudShell icon চাপুন, আর prompt আসা পর্যন্ত অপেক্ষা করুন।
3. এটি paste করুন:

```bash
mkdir -p ~/dva-encryption && cd ~/dva-encryption
cat > lab.env <<EOF
export AWS_REGION=ap-southeast-1
export AWS_PAGER=""
export ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
export BUCKET=dva-lab-sealed-$(openssl rand -hex 5)
EOF
source lab.env
echo "$BUCKET"
```

মাঝখানে CloudShell বন্ধ হয়ে গেলে আগে `cd ~/dva-encryption && source lab.env` চালান।

Screenshot-গুলো 2026 সালের ডিসেম্বরে নেওয়া। AWS প্রায়ই console বদলায়, তাই কোনো বোতাম অন্য জায়গায় থাকতে পারে। ছবি ও লেখায় `111122223333` মানে আপনার account number। **এর জায়গায় নিজেরটি বসান।** ছবির অন্য ID-গুলোও আপনার থেকে আলাদা হবে।

- [ ] আপনি Singapore Region-এ আছেন, আর একটি bucket-এর নাম পেয়েছেন

## লেভেল 1: আপনার প্রথম key

**লক্ষ্য:** এমন একটি key দিয়ে phone number encrypt করা, যা আপনি কখনো দেখতে পাবেন না।

### তত্ত্ব: KMS key

**KMS key** কখনো AWS KMS-এর বাইরে যায় না। আপনি data-কে key-র কাছে পাঠান, key-কে data-র কাছে নয়।

| Key-র ধরন | কে নিয়ন্ত্রণ করে | মাসিক খরচ |
| --- | --- | --- |
| **Customer managed** | আপনি: policy, rotation, delete করা | US$1 |
| **AWS managed**, যেমন `aws/s3` | AWS। আপনি দেখতে পারেন, কিন্তু policy বদলাতে পারেন না। | নেই |
| **AWS owned** | AWS। আপনি দেখতেও পারেন না। | নেই |

**Alias** হলো সহজে মনে রাখার একটি নাম। এর পেছনে অন্য key বসালেও আপনার code একই নাম ব্যবহার করে যেতে পারে।

### ধাপ 1.1: Key তৈরি করুন

1. **Key Management Service** খুলে **Customer-managed keys**, তারপর **Create key** চাপুন।
2. **Symmetric** ও **Encrypt and decrypt** যেমন আছে রেখে **Next** চাপুন।

![Encrypt ও decrypt করার symmetric key আগে থেকেই বাছাই করা থাকে।](images/encryption/create-key.webp)

3. Alias দিন `dva-lab-key`, আর **Skip to Review** চাপুন। এতে administrator ও user-এর তালিকা দুটি বাদ যায়। কেন এতে সমস্যা নেই, তা লেভেল 4-এ আছে।
4. **Finish** চাপুন।
5. Key-টি খুলে তার **ARN** একটি text file-এ copy করে রাখুন। কয়েকটি policy-তে এটি লাগবে, সেখানে এর নাম `YOUR-KEY-ARN`।

### ধাপ 1.2: Encrypt ও decrypt করুন

CloudShell-এ:

```bash
echo "0491 570 006" > phone.txt
aws kms encrypt --key-id alias/dva-lab-key --plaintext fileb://phone.txt \
  --query CiphertextBlob --output text | openssl base64 -d -A > phone.sealed
```

Ciphertext-টি দেখুন:

```bash
openssl base64 -in phone.sealed
```

এটি decrypt করুন:

```bash
aws kms decrypt --ciphertext-blob fileb://phone.sealed \
  --query Plaintext --output text | openssl base64 -d -A
```

Decrypt করার সময় আপনি কোনো key-র নাম দেননি। Symmetric key-র ciphertext-এর ভেতরেই key-র ID থাকে।

### ধাপ 1.3: সীমাটি খুঁজে বের করুন

5,000 byte-এর একটি file তৈরি করুন:

```bash
head -c 5000 /dev/zero > big.txt
```

এটি encrypt করার চেষ্টা করুন:

```bash
aws kms encrypt --key-id alias/dva-lab-key --plaintext fileb://big.txt \
  --query KeyId
```

এটি ব্যর্থ হয়, কারণ `Encrypt` সর্বোচ্চ **4,096 byte** নেয়। এর সমাধান লেভেল 3-এ আছে।

- [ ] Phone number ফেরত পেয়েছেন
- [ ] `decrypt`-এ কেন key-র নাম লাগেনি, তা জানেন

> **পরীক্ষার সূত্র:** AWS managed key-র policy বদলানো যায় না, আর অন্য account থেকে সেটি ব্যবহারও করা যায় না। প্রশ্নে এর কোনোটি দরকার হলে customer managed key বেছে নিন।

## লেভেল 2: একটি label লাগান

**লক্ষ্য:** Ana-র data যেন Ben-এর বলে চালানো না যায়, তা নিশ্চিত করা।

### তত্ত্ব: Encryption context

**Encryption context** হলো কিছু নাম ও মান, যা আপনি encrypt করার সময় দেন। KMS এটিকে ciphertext-এর সঙ্গে বেঁধে দেয়, আর হুবহু একই context ছাড়া decrypt হয় না।

Context **গোপন নয়**। CloudTrail এটি সাধারণ লেখা হিসেবেই রাখে, তাই পরে দেখা যায় কোন customer-এর জন্য key ব্যবহার হয়েছে। এতে কখনো সংবেদনশীল data দেবেন না।

### ধাপ 2.1: দুটি label দিয়ে দেখুন

Number-টি একবার Ana-র জন্য, একবার Ben-এর জন্য encrypt করুন:

```bash
for name in ana ben; do
  aws kms encrypt --key-id alias/dva-lab-key --plaintext fileb://phone.txt \
    --encryption-context "customer=$name" \
    --query CiphertextBlob --output text | openssl base64 -d -A > "$name.sealed"
done
```

সঠিক নাম দিয়ে decrypt করে এমন একটি script তৈরি করুন:

```bash
cat > open.sh <<'EOF'
#!/bin/bash
aws kms decrypt --ciphertext-blob "fileb://$1.sealed" \
  --encryption-context "customer=$1" --query Plaintext --output text | openssl base64 -d -A
EOF
chmod +x open.sh
```

Ana-র data খুলুন:

```bash
./open.sh ana
```

Ben-এর নাম দিয়ে সেটি decrypt করার চেষ্টা করুন:

```bash
aws kms decrypt --ciphertext-blob fileb://ana.sealed \
  --encryption-context customer=ben --query Plaintext
```

শেষ command-টি `InvalidCiphertextException` দিয়ে ব্যর্থ হয়। কেউ Ana-র ciphertext Ben-এর record-এ copy করলে আপনার code তা ধরে ফেলবে।

- [ ] সঠিক context কাজ করে, ভুলটি করে না

## লেভেল 3: বড় file

**লক্ষ্য:** যেকোনো আকারের file encrypt করা।

### তত্ত্ব: Envelope encryption

KMS আপনার জন্য একটি **data key** বানায়, আর সেটি দুইভাবে ফেরত দেয়: সাধারণ লেখায় ও encrypted অবস্থায়।

```flow
`GenerateDataKey` data key ফেরত দেয় **সাধারণ লেখায় ও encrypted অবস্থায়**
File-টি নিজের computer-এ encrypt করুন, তারপর সাধারণ লেখার key ভুলে যান
Encrypted file-এর সঙ্গে **encrypted data key** রাখুন
পড়ার সময় শুধু encrypted data key-টি `Decrypt`-এ পাঠান
```

এটি দ্রুত, আর আকারের কোনো সীমা নেই, কারণ KMS শুধু ছোট key-টি দেখে। S3, EBS ও অন্য service একইভাবে কাজ করে।

### ধাপ 3.1: একটি file বন্ধ করুন ও খুলুন

File encrypt করে এমন একটি script তৈরি করুন:

```bash
cat > seal-file.sh <<'EOF'
#!/bin/bash
umask 077
keys=$(aws kms generate-data-key --key-id alias/dva-lab-key --key-spec AES_256 \
  --encryption-context "file=$1" --query "[Plaintext, CiphertextBlob]" --output text) || exit 1
read -r plain sealed <<< "$keys"
hex=$(echo "$plain" | openssl base64 -d -A | od -An -v -tx1 | tr -d ' \n')
openssl rand -hex 16 > "$1.iv"
openssl enc -aes-256-cbc -K "$hex" -iv "$(cat "$1.iv")" -in "$1" -out "$1.sealed"
echo "$sealed" | openssl base64 -d -A > "$1.key"
echo "sealed: $1"
EOF
```

File decrypt করে এমন আরেকটি তৈরি করুন:

```bash
cat > open-file.sh <<'EOF'
#!/bin/bash
plain=$(aws kms decrypt --ciphertext-blob "fileb://$1.key" \
  --encryption-context "file=$1" --query Plaintext --output text) || exit 1
hex=$(echo "$plain" | openssl base64 -d -A | od -An -v -tx1 | tr -d ' \n')
openssl enc -d -aes-256-cbc -K "$hex" -iv "$(cat "$1.iv")" -in "$1.sealed"
EOF
chmod +x seal-file.sh open-file.sh
```

একটি বড় file তৈরি করুন:

```bash
yes "customer record" | head -n 100000 > records.txt
```

এটি encrypt করুন:

```bash
./seal-file.sh records.txt
```

Size-গুলো তুলনা করুন:

```bash
ls -l records.txt records.txt.sealed records.txt.key
```

Decrypt করুন, আর ফলটি মূল file-এর সঙ্গে মিলিয়ে দেখুন:

```bash
./open-file.sh records.txt | cmp - records.txt && echo identical
```

File-টি 1.6 MB, অথচ encrypted data key মাত্র 184 byte।

> **আসল code-এ** **AWS Encryption SDK** ব্যবহার করুন। এটি এই ধাপগুলো নিজেই করে, key-টি encrypted file-এর ভেতরে রাখে, আর কেউ data বদলালে ধরে ফেলে। এই script তা ধরতে পারে না।

- [ ] খোলা file-টি হুবহু এক
- [ ] Encrypted data key কেন file-এর পাশে রাখা যায়, ব্যাখ্যা করতে পারেন

> **পরীক্ষার সূত্র:** "KMS দিয়ে বড় file encrypt করা" মানে `GenerateDataKey`, নিজের কাছে encrypt করা, আর encrypted data key রেখে দেওয়া। `GenerateDataKeyWithoutPlaintext` এমন key-র জন্য, যা পরে ব্যবহার করবেন।

## লেভেল 4: কে key ব্যবহার করতে পারে?

**লক্ষ্য:** একটি role-কে শুধু Ana-র data খুলতে দেওয়া।

### তত্ত্ব: Key policy, IAM policy ও grant

প্রতিটি key-র একটি **key policy** থাকে। Default policy-টি account-এর নাম (`:root`) দিয়ে `kms:*` অনুমতি দেয়। এর মানে সবাই ঢুকতে পারে, তা নয়। এর মানে **এই account-এর IAM policy সিদ্ধান্ত নিতে পারে**। এই statement না থাকলে কোনো IAM policy অনুমতি দিতে পারত না, administrator-এরটিও নয়।

**Grant** কোনো policy না বদলে একজন principal-কে কয়েকটি operation-এর অনুমতি দেয়, আর তা ফিরিয়ে নেওয়া যায়। কিছু সময়ের জন্য আপনার key দরকার হলে AWS service-গুলো grant ব্যবহার করে।

### ধাপ 4.1: Key policy পড়ুন

আপনার key খুলুন। **Key policy** tab-এ **Policy view (JSON)** চাপুন।

![একটিই statement: account সবকিছু করতে পারে, তাই IAM policy সিদ্ধান্ত নেয়।](images/encryption/key-policy.webp)

Wizard-এ administrator বা user বেছে নিলে এখানে আরও statement থাকত।

### ধাপ 4.2: অনুমতিহীন একটি role

1. **IAM**-এ **Roles**, তারপর **Create role** চাপুন।
2. **AWS account** ও **This account** বেছে নিন। কোনো policy যোগ করবেন না, আর role-এর নাম দিন `dva-lab-key-user`।
3. CloudShell-এ একটি script রাখুন, যা এই role হয়ে একটি command চালায়:

```bash
cat > as-user.sh <<'EOF'
#!/bin/bash
keys=$(aws sts assume-role --role-arn "arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-key-user" \
  --role-session-name lab --output text \
  --query "Credentials.[AccessKeyId, SecretAccessKey, SessionToken]") || exit 1
read -r AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY AWS_SESSION_TOKEN <<< "$keys"
export AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY AWS_SESSION_TOKEN
unset AWS_PROFILE
"$@"
EOF
chmod +x as-user.sh
```

Role হিসেবে Ana-র data খোলার চেষ্টা করুন:

```bash
./as-user.sh ./open.sh ana
```

উত্তর আসে `AccessDeniedException`, `because no identity-based policy allows the kms:Decrypt action`। নতুন message-গুলোতে বিস্তারিত তথ্যের একটি পাতার link-ও থাকে।

### ধাপ 4.3: Ana-র data-র অনুমতি দিন

Role-এ `open-ana` নামে এই inline policy যোগ করুন। নিজের key-র ARN বসান:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "kms:Decrypt",
      "Resource": "YOUR-KEY-ARN",
      "Condition": { "StringEquals": { "kms:EncryptionContext:customer": "ana" } }
    }
  ]
}
```

দশ সেকেন্ড অপেক্ষা করে দুটিই চালান:

```bash
./as-user.sh ./open.sh ana
```

এবার Ben-এরটি:

```bash
./as-user.sh ./open.sh ben
```

Role-টি Ana-র data খুলতে পারে, Ben-এরটি নয়, কারণ policy encryption context দেখে।

> **Policy-তে key-র ARN লাগে।** `Resource`-এ alias দিলে তার পেছনের key-তে অনুমতি মেলে না।

### ধাপ 4.4: Grant দিয়ে key ধার দিন

Console-এ grant তৈরি করা যায় না, তাই CloudShell ব্যবহার করুন:

Encrypt করার permission দিয়ে একটি grant তৈরি করুন, আর কয়েক সেকেন্ড সময় দিন:

```bash
KEY_ARN=$(aws kms describe-key --key-id alias/dva-lab-key \
  --query KeyMetadata.Arn --output text)
GRANT_ID=$(aws kms create-grant --key-id "$KEY_ARN" --operations Encrypt \
  --grantee-principal "arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-key-user" \
  --query GrantId --output text)
sleep 10
```

Role হিসেবে encrypt করুন:

```bash
./as-user.sh aws kms encrypt --key-id alias/dva-lab-key \
  --plaintext fileb://phone.txt --query KeyId
```

Grant-টি ফিরিয়ে নিন, আর আবার একটু অপেক্ষা করুন:

```bash
aws kms revoke-grant --key-id "$KEY_ARN" --grant-id "$GRANT_ID"
sleep 15
```

আবার encrypt করার চেষ্টা করুন:

```bash
./as-user.sh aws kms encrypt --key-id alias/dva-lab-key \
  --plaintext fileb://phone.txt --query KeyId
```

প্রথম `encrypt` কাজ করে। দ্বিতীয়টি ব্যর্থ হয়, কারণ আপনি grant ফিরিয়ে নিয়েছেন।

- [ ] Role-টি Ana-র data খোলে, Ben-এরটি নয়
- [ ] Key-র অনুমতি পাওয়ার তিনটি উপায় বলতে পারেন

> **পরীক্ষার সূত্র:** **অন্য account**-এর key ব্যবহার করতে দুটিই লাগে: key-র account-এ key policy, আর যে ডাকছে তার account-এ IAM policy।

## লেভেল 5: S3-তে encrypted file

**লক্ষ্য:** KMS-এর সবচেয়ে সাধারণ error-টি বোঝা।

### তত্ত্ব: SSE-KMS ও bucket key

S3 প্রতিটি নতুন object encrypt করে। **SSE-S3**-তে key-টি S3-র, তাই বাড়তি অনুমতি লাগে না। **SSE-KMS**-এ S3 আপনার KMS key ব্যবহার করে **যে ডাকছে তার হয়ে**, তাই তারও key-র অনুমতি লাগে।

- **Upload** করতে লাগে `kms:GenerateDataKey`। **Download** করতে `kms:Decrypt`। Multipart upload-এ দুটিই লাগে।
- **Bucket key** থাকলে S3 অনেক কমবার KMS-কে ডাকে। এতে KMS request-এর খরচ 99% পর্যন্ত কমতে পারে।

### ধাপ 5.1: আপনার key দিয়ে bucket encrypt করুন

1. **S3**-তে CloudShell-এর দেখানো নাম দিয়ে একটি bucket তৈরি করুন: `dva-lab-sealed-` ও দশটি অক্ষর। অন্য সব setting যেমন আছে রাখুন।
2. Bucket খুলে **Properties**-এ যান, আর **Default encryption** খুঁজে **Edit** চাপুন।
3. **SSE-KMS**, তারপর **Choose from your AWS KMS keys** বেছে `dva-lab-key` select করুন।

![SSE-KMS বেছে নিলেই console আপনার হয়ে bucket key চালু করে দেয়।](images/encryption/bucket-encryption.webp)

4. **Bucket Key** **Enable**-এ আছে কি না দেখে **Save changes** চাপুন।

**SSE-C**-তে প্রতিটি request-এর সঙ্গে key পাঠাতে হয়। নতুন bucket-এ এটি বন্ধ থাকে। তেমনই রাখুন।

CloudShell থেকে একটি file upload করুন:

```bash
aws s3api put-object --bucket "$BUCKET" --key report.txt --body phone.txt \
  --query "[ServerSideEncryption, BucketKeyEnabled]"
```

উত্তর আসে `aws:kms` ও `true`, যদিও upload-এ তা চাওয়া হয়নি।

### ধাপ 5.2: Role হয়ে পড়ুন

1. `dva-lab-key-user`-এ `read-files` নামে দ্বিতীয় একটি inline policy যোগ করুন। নিজের bucket-এর নাম বসান:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "s3:GetObject",
      "Resource": "arn:aws:s3:::YOUR-BUCKET/*"
    }
  ]
}
```

2. দশ সেকেন্ড অপেক্ষা করে চালান:

```bash
./as-user.sh aws s3api get-object --bucket "$BUCKET" --key report.txt copy.txt \
  --query ContentLength
```

Role-টির object পড়ার অনুমতি আছে, তবু `AccessDenied` আসে। Message-এর শেষটা পড়ুন: যে action নেই তা **`kms:Decrypt`**, `s3:GetObject` নয়।

3. `read-files` policy edit করে key-র অনুমতিও দিন, তবে শুধু S3-র মাধ্যমে:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "s3:GetObject",
      "Resource": "arn:aws:s3:::YOUR-BUCKET/*"
    },
    {
      "Effect": "Allow",
      "Action": "kms:Decrypt",
      "Resource": "YOUR-KEY-ARN",
      "Condition": {
        "StringEquals": { "kms:ViaService": "s3.ap-southeast-1.amazonaws.com" }
      }
    }
  ]
}
```

4. দশ সেকেন্ড অপেক্ষা করে আবার চালান:

```bash
./as-user.sh aws s3api get-object --bucket "$BUCKET" --key report.txt copy.txt \
  --query ContentLength
```

সরাসরি Ben-এর data খোলার চেষ্টা করুন:

```bash
./as-user.sh ./open.sh ben
```

এবার file পড়া যায়। Ben-এর ciphertext বন্ধই থাকে, কারণ সেই request S3 হয়ে নয়, সরাসরি KMS-এ যায়।

- [ ] Error message-এ `kms:Decrypt` খুঁজে পেয়েছেন
- [ ] `kms:ViaService` কী করে, বলতে পারেন

> **পরীক্ষার সূত্র:** `s3:GetObject` অনুমতি থাকা সত্ত্বেও object-এ `AccessDenied` এলে সাধারণত `kms:Decrypt` নেই।

## লেভেল 6: Rotate করুন ও বন্ধ করুন

**লক্ষ্য:** পুরোনো data নষ্ট না করে key নতুন করা, আর জরুরি অবস্থায় তা বন্ধ করা।

### তত্ত্ব: Rotate, disable, delete

- **Rotation** নতুন key material বানায়। ID, ARN ও alias একই থাকে, আর KMS পুরোনো material রেখে দেয়, তাই পুরোনো data খোলা যায়। এটি পুরোনো data আবার **encrypt করে না**।
- **Disable** করলে সব ব্যবহার বন্ধ হয়, আর তা ফিরিয়ে আনা যায়।
- **Delete** ফেরানো যায় না, তাই KMS আপনাকে 7 থেকে 30 দিন অপেক্ষা করায়। নিশ্চিত না হলে বরং key disable করুন।

| Key | স্বয়ংক্রিয় rotation |
| --- | --- |
| Customer managed, symmetric | ঐচ্ছিক, প্রতি 90 থেকে 2,560 দিনে |
| AWS managed | প্রতি বছর, সব সময় |
| Asymmetric বা HMAC | নেই। নতুন key বানিয়ে alias সরান। |

### ধাপ 6.1: Rotate করুন

1. আপনার key খুলে **Key material and rotations** tab-এ যান।
2. **Automatic key rotation**-এর পাশে **Edit** চাপুন। **Enable** বেছে 365 দিন রেখে **Save** চাপুন।
3. **On-demand key rotation**-এর পাশে **Rotate now**, তারপর **Rotate key** চাপুন। প্রতিটি key-তে এটি 25 বার করা যায়।
4. কয়েক মিনিট অপেক্ষা করে পাতাটি আবার load করুন।

![দুটি key material: নতুনটি চলতি, আর পুরোনোটি থাকে পুরোনো data খোলার জন্য।](images/encryption/key-rotated.webp)

Ana-র data rotation-এর আগে encrypt করা। সেটি খুলুন:

```bash
./open.sh ana
```

### ধাপ 6.2: বন্ধ করুন, আবার চালু করুন

1. **Key actions**, তারপর **Disable** চাপুন। বাক্সে টিক দিয়ে **Disable key** চাপুন।

![Key বন্ধ থাকলে তা দিয়ে encrypt করা কিছুই পড়া যায় না।](images/encryption/disable-key.webp)

2. আবার `./open.sh ana` চালান। এটি `DisabledException` দিয়ে ব্যর্থ হয়।
3. **Key actions**, তারপর **Enable** চাপুন, আর আবার কাজ করছে কি না দেখুন।

- [ ] Rotation-এর পরেও Ana-র data খোলা যায়
- [ ] Key বন্ধ থাকার সময় decrypt ব্যর্থ হয়েছে

> **পরীক্ষার সূত্র:** "application না বদলে key rotate করা" মানে customer managed key-র স্বয়ংক্রিয় rotation। ARN ও alias বদলায় না।

## লেভেল 7: আপনার code-এ encryption

**লক্ষ্য:** এমন একটি function, যা কোথাও রাখার আগেই একটি field encrypt করে।

### তত্ত্ব: Client-side encryption

Database-এর encryption disk-কে সুরক্ষা দেয়। যার table পড়ার অনুমতি আছে, সে মানগুলো দেখতেই পায়। শুধু কিছু code-এর phone number দেখার কথা থাকলে application-এই সেই **field** encrypt করুন।

প্রতিটি call একটি KMS request করে। সেকেন্ডে হাজার হাজার field encrypt করলে **data key caching** সহ Encryption SDK ব্যবহার করুন, নইলে KMS request quota-তে পৌঁছে যেতে পারেন।

### ধাপ 7.1: Role তৈরি করুন

1. **IAM**-এ **AWS service**, **Lambda**-র জন্য একটি role তৈরি করুন। `AWSLambdaBasicExecutionRole` যোগ করুন, আর নাম দিন `dva-lab-seal-role`।
2. `work` নামে এই inline policy যোগ করুন:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["kms:Encrypt", "kms:Decrypt"],
      "Resource": "YOUR-KEY-ARN"
    }
  ]
}
```

### ধাপ 7.2: Function তৈরি করুন

::: python
1. **Lambda**-য় `dva-lab-seal` function তৈরি করুন। Runtime **Python 3.13**, architecture **arm64**।
:::

::: node
1. **Lambda**-য় `dva-lab-seal` function তৈরি করুন। Runtime **Node.js 24.x**, architecture **arm64**।
:::

2. **Custom execution role** চালু করে আগের তৈরি role `dva-lab-seal-role` বেছে নিন।
3. Code-এর জায়গায় এটি বসিয়ে **Deploy** চাপুন:

::: python
```python
import base64
import os

import boto3

kms = boto3.client("kms")
KEY_ID = os.environ["KEY_ID"]


def lambda_handler(event, context):
    label = {"customer": event["customer"]}
    if "phone" in event:
        reply = kms.encrypt(KeyId=KEY_ID, Plaintext=event["phone"].encode(), EncryptionContext=label)
        return {"sealed": base64.b64encode(reply["CiphertextBlob"]).decode()}
    try:
        reply = kms.decrypt(
            KeyId=KEY_ID,
            CiphertextBlob=base64.b64decode(event["sealed"]),
            EncryptionContext=label,
        )
    except kms.exceptions.InvalidCiphertextException:
        return {"problem": "This doesn't belong to " + event["customer"]}
    return {"phone": reply["Plaintext"].decode()}
```
:::

::: node
```javascript
import { DecryptCommand, EncryptCommand, KMSClient } from "@aws-sdk/client-kms";

const kms = new KMSClient();
const KeyId = process.env.KEY_ID;

export const handler = async ({ customer, phone, sealed }) => {
  const EncryptionContext = { customer };
  if (phone) {
    const Plaintext = Buffer.from(phone);
    const reply = await kms.send(new EncryptCommand({ KeyId, Plaintext, EncryptionContext }));
    return { sealed: Buffer.from(reply.CiphertextBlob).toString("base64") };
  }
  try {
    const CiphertextBlob = Buffer.from(sealed, "base64");
    const reply = await kms.send(new DecryptCommand({ KeyId, CiphertextBlob, EncryptionContext }));
    return { phone: Buffer.from(reply.Plaintext).toString() };
  } catch (error) {
    if (error.name !== "InvalidCiphertextException") throw error;
    return { problem: `This doesn't belong to ${customer}` };
  }
};
```
:::

4. **Configuration**, **Environment variables**-এ `KEY_ID` যোগ করুন, মান `alias/dva-lab-key`। **General configuration**-এ memory 256 MB ও timeout 30 সেকেন্ড করুন।

### ধাপ 7.3: বন্ধ করুন ও খুলুন

1. **Test** tab-এ এই event পাঠান, আর উত্তরের লম্বা লেখাটি copy করুন:

```json
{ "customer": "ana", "phone": "0491 570 006" }
```

![Encrypt করা phone number, এমন লেখা যা যেকোনো জায়গায় রাখা যায়।](images/encryption/seal-test.webp)

2. লেখাটি ফেরত পাঠান। Phone number দেখা যাবে:

```json
{ "customer": "ana", "sealed": "THE-LONG-TEXT" }
```

3. `ana` বদলে `ben` করে আবার পাঠান। উত্তর আসে `This doesn't belong to ben`।

Encrypt করা লেখাটি যেকোনো table বা log-এ রাখা যায়। খুলতে লাগে function-এর role, key **এবং** সঠিক customer।

- [ ] Ana-র number ফেরত আসে, আর Ben-এর label ফিরিয়ে দেওয়া হয়
- [ ] Database-এর encryption থেকে এর পার্থক্য ব্যাখ্যা করতে পারেন

> **পরীক্ষার সূত্র:** "database administrator-ও যেন মানটি না দেখেন" মানে client-side encryption।

## লেভেল 8: যে password নিজে বদলায়

**লক্ষ্য:** code থেকে password দূরে রাখা, আর তা স্বয়ংক্রিয়ভাবে rotate করা।

### তত্ত্ব: Secrets Manager নাকি Parameter Store

| | Secrets Manager | Parameter Store |
| --- | --- | --- |
| স্বয়ংক্রিয় rotation | আছে | নেই |
| Encryption | সব সময় | `SecureString` ধরনে |
| খরচ | প্রতি secret মাসে US$0.40, সঙ্গে request | Standard parameter ফ্রি |
| কখন বেছে নেবেন | যে password ও API key rotate করতে হয় | Setting, আর যে secret rotate হয় না |

Secret rotate করতে Secrets Manager একটি function-কে **চারবার** ডাকে, প্রতিটি ধাপের জন্য একবার:

```flow
**createSecret:** নতুন password বানিয়ে `AWSPENDING` label দিয়ে রাখা
**setSecret:** database-এ password বদলানো
**testSecret:** নতুন password দিয়ে sign in করা
**finishSecret:** `AWSCURRENT` label নতুন version-এ সরানো
```

### ধাপ 8.1: একটি password রাখুন

Web form-এ লেখা password অন্যরা দেখে ফেলতে পারে। AWS-কে দিয়ে একটি বানিয়ে CloudShell থেকে সরাসরি রাখুন:

```bash
aws secretsmanager create-secret --name dva-lab/app-login \
  --kms-key-id alias/dva-lab-key --query ARN --secret-string "$(
    aws secretsmanager get-random-password --password-length 24 \
      --exclude-punctuation --query RandomPassword --output text |
      sed 's/.*/{"user": "app", "password": "&"}/')"
```

1. **Secrets Manager** খুলে `dva-lab/app-login`-এ যান। পাতায় মানটি ছাড়া সবকিছু দেখা যায়। **Retrieve secret value** সেটিও দেখাত, যদি আপনার secret **ও** key দুটিরই অনুমতি থাকে।
2. **Secret ARN** আপনার text file-এ copy করুন। নিচে এর নাম `YOUR-SECRET-ARN`।

এবার এর পাশে একটি parameter রাখুন:

1. **Systems Manager** খুলে **Parameter Store**, তারপর **Create parameter** চাপুন।
2. নাম দিন `/dva-lab/greeting`, আর **Standard** ও **SecureString** বেছে নিন। Key `alias/dva-lab-key` select করুন, আর মান দিন `Hello from Parameter Store`।
3. CloudShell-এ দুইবার পড়ুন:

যেমন আছে তেমন:

```bash
aws ssm get-parameter --name /dva-lab/greeting --query Parameter.Value
```

Decrypt করে:

```bash
aws ssm get-parameter --name /dva-lab/greeting --with-decryption --query Parameter.Value
```

`--with-decryption` ছাড়া Parameter Store ciphertext ফেরত দেয়। Secrets Manager সব সময় decrypt করে দেয়, যদি আপনার অনুমতি থাকে।

### ধাপ 8.2: যে function secret পড়ে

1. **Lambda**-র জন্য `AWSLambdaBasicExecutionRole` সহ `dva-lab-show-login-role` নামে একটি role তৈরি করুন। `work` নামে এই inline policy যোগ করুন:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    { "Effect": "Allow", "Action": "secretsmanager:GetSecretValue", "Resource": "YOUR-SECRET-ARN" },
    { "Effect": "Allow", "Action": "kms:Decrypt", "Resource": "YOUR-KEY-ARN" }
  ]
}
```

2. ধাপ 7.2-এর মতো করে এই role দিয়ে `dva-lab-show-login` function তৈরি করুন। Environment variable `SECRET_ID`, মান `dva-lab/app-login`। Timeout 30 সেকেন্ড করুন। Code এটি:

::: python
```python
import json
import os
import time

import boto3

secrets = boto3.client("secretsmanager")
cache = {"until": 0}


def lambda_handler(event, context):
    cached = time.monotonic() < cache["until"]
    if not cached:
        reply = secrets.get_secret_value(SecretId=os.environ["SECRET_ID"])
        cache.update(reply=reply, until=time.monotonic() + 60)
    login = json.loads(cache["reply"]["SecretString"])
    return {"user": login["user"], "version": cache["reply"]["VersionId"][:8], "cached": cached}
```
:::

::: node
```javascript
import { GetSecretValueCommand, SecretsManagerClient } from "@aws-sdk/client-secrets-manager";

const secrets = new SecretsManagerClient();
let reply;
let until = 0;

export const handler = async () => {
  const cached = Date.now() < until;
  if (!cached) {
    reply = await secrets.send(new GetSecretValueCommand({ SecretId: process.env.SECRET_ID }));
    until = Date.now() + 60_000;
  }
  const { user } = JSON.parse(reply.SecretString);
  return { user, version: reply.VersionId.slice(0, 8), cached };
};
```
:::

3. `{}` event দিয়ে দুইবার test করুন। দ্বিতীয় উত্তরে `"cached": true` থাকে: এটি কাউকে জিজ্ঞেস করেনি। Function এক মিনিট secret মনে রাখে, কারণ প্রতিটি request-এ টাকা ও সময় লাগে। এটি কখনো password ফেরত দেয় না।

### ধাপ 8.3: যে function তা rotate করে

1. **Lambda**-র জন্য `AWSLambdaBasicExecutionRole` সহ `dva-lab-rotate-role` নামে একটি role তৈরি করুন। `work` নামে এই inline policy যোগ করুন:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "secretsmanager:DescribeSecret",
        "secretsmanager:GetSecretValue",
        "secretsmanager:PutSecretValue",
        "secretsmanager:UpdateSecretVersionStage"
      ],
      "Resource": "YOUR-SECRET-ARN"
    },
    { "Effect": "Allow", "Action": "secretsmanager:GetRandomPassword", "Resource": "*" },
    {
      "Effect": "Allow",
      "Action": ["kms:Decrypt", "kms:GenerateDataKey"],
      "Resource": "YOUR-KEY-ARN"
    }
  ]
}
```

2. এই role, 30 সেকেন্ড timeout ও এই code দিয়ে `dva-lab-rotate` function তৈরি করুন। এতে কোনো environment variable লাগে না:

::: python
```python
import json

import boto3

secrets = boto3.client("secretsmanager")


def lambda_handler(event, context):
    secret, token, step = event["SecretId"], event["ClientRequestToken"], event["Step"]
    new = {"SecretId": secret, "VersionId": token, "VersionStage": "AWSPENDING"}

    if step == "createSecret":
        try:
            secrets.get_secret_value(**new)
        except secrets.exceptions.ResourceNotFoundException:
            login = json.loads(secrets.get_secret_value(SecretId=secret)["SecretString"])
            reply = secrets.get_random_password(PasswordLength=24, ExcludePunctuation=True)
            login["password"] = reply["RandomPassword"]
            secrets.put_secret_value(
                SecretId=secret,
                ClientRequestToken=token,
                SecretString=json.dumps(login),
                VersionStages=["AWSPENDING"],
            )
    elif step == "setSecret":
        print("A real function changes the password in the database here")
    elif step == "testSecret":
        login = json.loads(secrets.get_secret_value(**new)["SecretString"])
        if len(login["password"]) != 24:
            raise ValueError("The new password doesn't work")
    elif step == "finishSecret":
        versions = secrets.describe_secret(SecretId=secret)["VersionIdsToStages"]
        current = next(v for v, labels in versions.items() if "AWSCURRENT" in labels)
        if current != token:
            secrets.update_secret_version_stage(
                SecretId=secret,
                VersionStage="AWSCURRENT",
                MoveToVersionId=token,
                RemoveFromVersionId=current,
            )
    print(f"{step} done")
```
:::

::: node
```javascript
import {
  DescribeSecretCommand,
  GetRandomPasswordCommand,
  GetSecretValueCommand,
  PutSecretValueCommand,
  SecretsManagerClient,
  UpdateSecretVersionStageCommand,
} from "@aws-sdk/client-secrets-manager";

const secrets = new SecretsManagerClient();

const read = async (input) => {
  const { SecretString } = await secrets.send(new GetSecretValueCommand(input));
  return JSON.parse(SecretString);
};

export const handler = async ({ SecretId, ClientRequestToken, Step }) => {
  const pending = { SecretId, VersionId: ClientRequestToken, VersionStage: "AWSPENDING" };

  if (Step === "createSecret") {
    try {
      await read(pending);
    } catch (error) {
      if (error.name !== "ResourceNotFoundException") throw error;
      const login = await read({ SecretId });
      const options = { PasswordLength: 24, ExcludePunctuation: true };
      const { RandomPassword } = await secrets.send(new GetRandomPasswordCommand(options));
      const SecretString = JSON.stringify({ ...login, password: RandomPassword });
      const VersionStages = ["AWSPENDING"];
      await secrets.send(
        new PutSecretValueCommand({ SecretId, ClientRequestToken, SecretString, VersionStages }),
      );
    }
  } else if (Step === "setSecret") {
    console.log("A real function changes the password in the database here");
  } else if (Step === "testSecret") {
    const { password } = await read(pending);
    if (password.length !== 24) throw new Error("The new password doesn't work");
  } else if (Step === "finishSecret") {
    const { VersionIdsToStages } = await secrets.send(new DescribeSecretCommand({ SecretId }));
    const [current] = Object.entries(VersionIdsToStages).find(([, labels]) => labels.includes("AWSCURRENT"));
    if (current !== ClientRequestToken) {
      await secrets.send(
        new UpdateSecretVersionStageCommand({
          SecretId,
          VersionStage: "AWSCURRENT",
          MoveToVersionId: ClientRequestToken,
          RemoveFromVersionId: current,
        }),
      );
    }
  }
  console.log(`${Step} done`);
};
```
:::

`createSecret` আগে দেখে নতুন version আগেই আছে কি না। Secrets Manager একটি ধাপ আবার চালাতে পারে, আর তখন দ্বিতীয় একটি password তৈরি হলে rotation ভেঙে যেত।

### ধাপ 8.4: Rotation চালু করুন, আর error-টি পড়ুন

1. Secret খুলে **Rotation** tab-এ **Edit rotation** চাপুন।
2. **Automatic rotation** চালু করুন। **Days** বেছে 30 লিখুন। **Rotate immediately**-তে টিক রাখুন।
3. `dva-lab-rotate` function select করুন। **নামটি মিলিয়ে নিন**, কারণ console শুরুতে যেকোনো একটি function বেছে রাখে।

![প্রতি 30 দিনে, আর একবার এখনই।](images/encryption/rotation-setup.webp)

4. **Save** চাপুন। এটি ব্যর্থ হয়:

![Secrets Manager-এর এখনো function-টি ডাকার অনুমতি নেই।](images/encryption/rotation-refused.webp)

আপনার role function-কে secret ব্যবহার করতে দেয়। উল্টো দিকটি বাকি: function-কে ডাকতে Secrets Manager-এর অনুমতি লাগে।

5. `dva-lab-rotate` function খুলে **Configuration**, তারপর **Permissions**-এ যান। **Resource-based policy statements**-এ **Edit** চেপে এটি বসান, আর দুই জায়গায় নিজের account number দিন:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "allow-secrets-manager",
      "Effect": "Allow",
      "Principal": { "Service": "secretsmanager.amazonaws.com" },
      "Action": "lambda:InvokeFunction",
      "Resource": "arn:aws:lambda:ap-southeast-1:111122223333:function:dva-lab-rotate",
      "Condition": { "StringEquals": { "aws:SourceAccount": "111122223333" } }
    }
  ]
}
```

![Condition-টি শুধু আপনার নিজের account-এর secret-এর জন্য অনুমতি দেয়।](images/encryption/function-policy.webp)

6. **Save** চাপুন, আর 1 থেকে 4 আবার করুন। এবার message আসে **Rotating your secret**।

### ধাপ 8.5: নতুন version দেখুন

1. 20 সেকেন্ড অপেক্ষা করে secret-এর পাতা আবার load করুন, আর **Versions** tab খুলুন।

![নতুন version-টি চলতি। পুরোনোটি আগের version হিসেবে রাখা আছে।](images/encryption/secret-versions.webp)

2. আবার `dva-lab-show-login` test করুন। এক মিনিটের কম আগে test করে থাকলে cache-এর কারণে **পুরোনো** version-ই দেখবেন। এক মিনিট পরে নতুনটি আসে।
3. CloudWatch-এ function-এর log দেখুন। চারটি ধাপের প্রতিটির জন্য একটি করে `done` লাইন আছে।

যে function cache করে, তাকে এর জন্য প্রস্তুত থাকতে হয়। Database-এ sign in ব্যর্থ হলে secret আবার এনে আরেকবার চেষ্টা করুন।

> **আরও কম code:** Amazon RDS ও আরও কিছু database-এর জন্য Secrets Manager আপনার function ছাড়াই, বা তৈরি একটি function দিয়ে rotate করতে পারে। **AWS Parameters and Secrets Lambda Extension** যেকোনো function-কে একটি cache দেয়।

- [ ] Rotation-এর পরে version বদলেছে
- [ ] চারটি ধাপ ক্রম অনুযায়ী সাজাতে পারেন

> **পরীক্ষার সূত্র:** "database credentials স্বয়ংক্রিয়ভাবে rotate করা" মানে Secrets Manager। "Call ও খরচ কমানো" মানে caching, বা Lambda extension।

## লেভেল 9: Template থেকে আবার বানান

**লক্ষ্য:** key, secret, তার rotation ও function-গুলো এক file-এ লেখা।

### তত্ত্ব: Template-এ secret

- Template-এ **কোনো password নেই**। Stack তৈরির সময় `GenerateSecretString` একটি বানায়।
- Template-এ কোনো secret-এর মান লাগলে `{{resolve:secretsmanager:NAME:SecretString:password}}`-এর মতো **dynamic reference** ব্যবহার করুন, কখনো সাধারণ লেখার parameter নয়।
- আসল system-এ key-তে `DeletionPolicy: Retain` দেওয়া হয়, যাতে stack delete করলে data পড়ার অযোগ্য না হয়।

### ধাপ 9.1: File-গুলো তৈরি করুন

::: python
নিজের computer-এ ধাপ 7.2, 8.2 ও 8.3-এর code দিয়ে `seal.zip`, `show_login.zip` ও `rotate.zip` বানান। প্রতিটিতে `lambda_function.py` নামে একটি file থাকবে, কোনো folder-এ নয়, zip-এর একদম ওপরে।
:::

::: node
নিজের computer-এ ধাপ 7.2, 8.2 ও 8.3-এর code দিয়ে `seal.zip`, `show_login.zip` ও `rotate.zip` বানান। প্রতিটিতে `index.mjs` নামে একটি file থাকবে, কোনো folder-এ নয়, zip-এর একদম ওপরে।
:::

এটি `template.yaml` নামে save করুন:

```yaml
AWSTemplateFormatVersion: "2010-09-09"
Transform: AWS::Serverless-2016-10-31
Description: DVA lab - encryption and secrets

Parameters:
  Runtime:
    Type: String
    Default: python3.13
    AllowedValues: [python3.13, nodejs24.x]
  Handler:
    Type: String
    Default: lambda_function.lambda_handler
    AllowedValues: [lambda_function.lambda_handler, index.handler]
  CodeBucket:
    Type: String

Globals:
  Function:
    Runtime: !Ref Runtime
    Handler: !Ref Handler
    Architectures: [arm64]
    MemorySize: 256
    Timeout: 30

Resources:
  Key:
    Type: AWS::KMS::Key
    Properties:
      EnableKeyRotation: true
      PendingWindowInDays: 7
      Tags:
        - { Key: lab, Value: dva-lab-encryption }
      KeyPolicy:
        Version: "2012-10-17"
        Statement:
          - Effect: Allow
            Principal:
              AWS: !Sub "arn:aws:iam::${AWS::AccountId}:root"
            Action: kms:*
            Resource: "*"

  Login:
    Type: AWS::SecretsManager::Secret
    Properties:
      Name: !Sub "${AWS::StackName}-login"
      KmsKeyId: !GetAtt Key.Arn
      GenerateSecretString:
        SecretStringTemplate: '{"user": "app"}'
        GenerateStringKey: password
        PasswordLength: 24
        ExcludePunctuation: true

  Schedule:
    Type: AWS::SecretsManager::RotationSchedule
    DependsOn: AllowSecretsManager
    Properties:
      SecretId: !Ref Login
      RotationLambdaARN: !GetAtt Rotate.Arn
      RotationRules:
        AutomaticallyAfterDays: 30

  AllowSecretsManager:
    Type: AWS::Lambda::Permission
    Properties:
      FunctionName: !Ref Rotate
      Action: lambda:InvokeFunction
      Principal: secretsmanager.amazonaws.com
      SourceAccount: !Ref AWS::AccountId

  Seal:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri:
        Bucket: !Ref CodeBucket
        Key: seal.zip
      Environment:
        Variables:
          KEY_ID: !GetAtt Key.Arn
      Policies:
        - Version: "2012-10-17"
          Statement:
            - Effect: Allow
              Action: ["kms:Encrypt", "kms:Decrypt"]
              Resource: !GetAtt Key.Arn

  ShowLogin:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri:
        Bucket: !Ref CodeBucket
        Key: show_login.zip
      Environment:
        Variables:
          SECRET_ID: !Ref Login
      Policies:
        - Version: "2012-10-17"
          Statement:
            - Effect: Allow
              Action: secretsmanager:GetSecretValue
              Resource: !Ref Login
            - Effect: Allow
              Action: kms:Decrypt
              Resource: !GetAtt Key.Arn

  Rotate:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri:
        Bucket: !Ref CodeBucket
        Key: rotate.zip
      Policies:
        - Version: "2012-10-17"
          Statement:
            - Effect: Allow
              Action:
                - secretsmanager:DescribeSecret
                - secretsmanager:GetSecretValue
                - secretsmanager:PutSecretValue
                - secretsmanager:UpdateSecretVersionStage
              Resource: !Ref Login
            - Effect: Allow
              Action: secretsmanager:GetRandomPassword
              Resource: "*"
            - Effect: Allow
              Action: ["kms:Decrypt", "kms:GenerateDataKey"]
              Resource: !GetAtt Key.Arn

Outputs:
  Seal:
    Value: !Ref Seal
  ShowLogin:
    Value: !Ref ShowLogin
```

চারটি file-ই আপনার `dva-lab-sealed-` bucket-এর একদম ওপরে upload করুন।

### ধাপ 9.2: CloudFormation-এর জন্য role তৈরি করুন

নিজের role না থাকলে stack আপনার সব অনুমতি ব্যবহার করত। আগে সীমিত একটি role বানান।

1. IAM-এ একটি role তৈরি করুন। **AWS service** রেখে **CloudFormation** বেছে নিন, আর নিচে **CloudFormation** use case select করুন। নাম দিন `dva-lab-cfn-role`।
2. `build-encryption` নামে এই inline policy যোগ করুন:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "ReadTheCode",
      "Effect": "Allow",
      "Action": "s3:GetObject",
      "Resource": "arn:aws:s3:::dva-lab-sealed-*/*"
    },
    {
      "Sid": "OpenTheCodeWithYourKey",
      "Effect": "Allow",
      "Action": "kms:Decrypt",
      "Resource": "*",
      "Condition": {
        "StringEquals": { "kms:ViaService": "s3.ap-southeast-1.amazonaws.com" },
        "ForAnyValue:StringEquals": { "kms:ResourceAliases": "alias/dva-lab-key" }
      }
    },
    {
      "Sid": "UseTheSamTransform",
      "Effect": "Allow",
      "Action": "cloudformation:CreateChangeSet",
      "Resource": "arn:aws:cloudformation:ap-southeast-1:aws:transform/Serverless-2016-10-31"
    },
    {
      "Sid": "MakeAKey",
      "Effect": "Allow",
      "Action": [
        "kms:CreateKey", "kms:TagResource", "kms:DescribeKey",
        "kms:EnableKeyRotation", "kms:GetKeyRotationStatus",
        "kms:GetKeyPolicy", "kms:ListResourceTags"
      ],
      "Resource": "*"
    },
    {
      "Sid": "UseAndDeleteOnlyTheLabKey",
      "Effect": "Allow",
      "Action": [
        "kms:GenerateDataKey", "kms:Decrypt", "kms:PutKeyPolicy",
        "kms:UntagResource", "kms:ScheduleKeyDeletion"
      ],
      "Resource": "*",
      "Condition": { "StringEquals": { "aws:ResourceTag/lab": "dva-lab-encryption" } }
    },
    {
      "Sid": "ManageTheSecretAndFunctions",
      "Effect": "Allow",
      "Action": ["secretsmanager:*", "lambda:*"],
      "Resource": [
        "arn:aws:secretsmanager:ap-southeast-1:*:secret:dva-lab-encryption-*",
        "arn:aws:lambda:ap-southeast-1:*:function:dva-lab-encryption-*"
      ]
    },
    {
      "Sid": "MakeAPassword",
      "Effect": "Allow",
      "Action": "secretsmanager:GetRandomPassword",
      "Resource": "*"
    },
    {
      "Sid": "ManageTheRoles",
      "Effect": "Allow",
      "Action": [
        "iam:CreateRole", "iam:DeleteRole", "iam:GetRole", "iam:PassRole",
        "iam:AttachRolePolicy", "iam:DetachRolePolicy", "iam:GetRolePolicy",
        "iam:PutRolePolicy", "iam:DeleteRolePolicy", "iam:TagRole", "iam:UntagRole"
      ],
      "Resource": "arn:aws:iam::*:role/dva-lab-encryption-*"
    }
  ]
}
```

দুটি অংশ খেয়াল করার মতো:

- **OpenTheCodeWithYourKey:** bucket আপনার key দিয়ে zip file-গুলো encrypt করে, তাই role-এরও `kms:Decrypt` লাগে। না থাকলে stack লেভেল 5-এর error দিয়েই ব্যর্থ হয়। `kms:ResourceAliases` দিয়ে policy-তে alias ধরে key চেনানো যায়।
- **UseAndDeleteOnlyTheLabKey:** নতুন key-র ARN আগে থেকে জানা যায় না। Template key-তে একটি **tag** দেয়, আর role শুধু সেই tag-এর key ব্যবহার ও delete করতে পারে।

ল্যাব শেষ হলেই এই role delete করুন।

### ধাপ 9.3: Stack তৈরি করুন

1. এই **quick create** link খুলুন। দুই জায়গায় `YOUR-BUCKET` বদলান:

```text
https://ap-southeast-1.console.aws.amazon.com/cloudformation/home?region=ap-southeast-1#/stacks/create/review?templateURL=https://YOUR-BUCKET.s3.ap-southeast-1.amazonaws.com/template.yaml&stackName=dva-lab-encryption&param_CodeBucket=YOUR-BUCKET
```

::: python
2. Bucket আগেই বসানো আছে। `lambda_function.lambda_handler` ও `python3.13` রাখুন।
:::

::: node
2. Bucket আগেই বসানো আছে। `index.handler` ও `nodejs24.x` বেছে নিন।
:::

3. **Permissions**-এ `dva-lab-cfn-role` select করুন।
4. শেষের বাক্সগুলো পড়ে টিক দিন, আর **Create stack** চাপুন। প্রায় তিন মিনিট লাগে।

### ধাপ 9.4: চালিয়ে দেখুন

1. **Outputs** tab থেকে `ShowLogin` function-এর নাম copy করে Lambda-য় `{}` দিয়ে test করুন।
2. Secrets Manager-এ `dva-lab-encryption-login` খুলুন। এর password কেউ কখনো দেখেনি, আর rotation চালু আছে।

- [ ] Stack সম্পূর্ণ, আর function একটি version দেখায়
- [ ] Template-এ যে কোনো password নেই, তা দেখাতে পারেন

## কোনো সমস্যা হলে

| যা দেখছেন | সম্ভাব্য কারণ | যা করবেন |
| --- | --- | --- |
| S3 থেকে `AccessDenied`, যাতে `kms:Decrypt` লেখা | Object পড়ার অনুমতি আছে, key ব্যবহারের নেই | Key-র ARN-এ `kms:Decrypt` অনুমতি দিন |
| `because no resource-based policy allows the kms:… action` | Key policy যে ডাকছে তাকে বা account-কে, কাউকেই অনুমতি দেয় না | Key policy বদলান |
| `InvalidCiphertextException` | ভুল encryption context, বা নষ্ট data | Encrypt করার সময়ের context-ই দিন |
| Key চালু করতে গিয়ে `InvalidArnException` | Command-এ alias দেওয়া হয়েছে | Key-র ID বা ARN দিন |
| `DisabledException` | Key বন্ধ করা আছে | **Key actions**, তারপর **Enable** |
| `KMSInvalidStateException` | Key delete হওয়ার অপেক্ষায় | Delete বাতিল করে key চালু করুন |
| KMS থেকে `ThrottlingException` | অনেক বেশি request | S3 Bucket Key বা data key caching ব্যবহার করুন, আর backoff সহ আবার চেষ্টা করুন |
| `Secrets Manager can't invoke the specified Lambda function` | Function-এ Secrets Manager-এর অনুমতি নেই | ধাপ 8.4-এর policy যোগ করুন |
| Rotation শেষ হয় না | চারটি ধাপের একটি ব্যর্থ হয়েছে | Function-এর log পড়ে আবার rotate করুন |
| App পুরোনো password ব্যবহার করে | Cache-এ রাখা আছে | Sign in ব্যর্থ হলে secret আবার আনুন |

## Clean up

শুধু এই ল্যাবে যা তৈরি করেছেন তা-ই delete করুন। নিশ্চিত করার আগে প্রতিটি পাতায় নামটি পড়ে নিন। কোনো লেভেল বাদ দিয়ে থাকলে তার জিনিসগুলোও বাদ দিন।

1. **Stack:** CloudFormation-এ `dva-lab-encryption` stack delete করুন, আর পুরোপুরি চলে যাওয়া পর্যন্ত অপেক্ষা করুন। এর `dva-lab-cfn-role` ও আপনার প্রথম key লাগে, তাই ওগুলো আগে delete করবেন না।
2. **Secret:** console শুধু 7 থেকে 30 দিন পরের জন্য delete ঠিক করতে পারে। এখনই delete করতে CloudShell ব্যবহার করুন। এটি **ফেরানো যায় না**:

```bash
aws secretsmanager delete-secret --secret-id dva-lab/app-login \
  --force-delete-without-recovery --query Name
```

3. **Parameter:** Parameter Store-এ `/dva-lab/greeting` delete করুন।
4. **Function:** Lambda-য় `dva-lab-seal`, `dva-lab-show-login` ও `dva-lab-rotate` delete করুন।
5. **Bucket:** S3-তে আপনার `dva-lab-sealed-` bucket select করুন। **Empty**, তারপর **Delete** চাপুন।
6. **Role:** IAM-এ `dva-lab-key-user`, `dva-lab-seal-role`, `dva-lab-show-login-role`, `dva-lab-rotate-role` ও `dva-lab-cfn-role` delete করুন।
7. **Key:** KMS-এ `dva-lab-key` খুলুন। **Key actions**, তারপর **Schedule key deletion** চাপুন। 7 দিন লিখে নিশ্চিত করুন। এরপর এই key দিয়ে encrypt করা সবকিছু হারিয়ে যায়।
8. **Log:** CloudWatch-এ `/aws/lambda/dva-lab-` দিয়ে শুরু হওয়া log group-গুলো delete করুন, যদি সেগুলো এই ল্যাবের হয়।
9. **File:** CloudShell-এ `rm -r ~/dva-encryption` চালান।

7 দিন ধরে **Pending deletion** অবস্থার key দেখবেন, একটি ল্যাবের ও একটি stack-এর। এগুলোর কোনো খরচ নেই, আর তত দিন পর্যন্ত চাইলে বাঁচানো যায়।

- [ ] কোনো `dva-lab` secret, parameter, function, bucket, role বা stack বাকি নেই
- [ ] ল্যাবের key-গুলো **Pending deletion** অবস্থায়

## Flashcards

- `Encrypt` সর্বোচ্চ কতটুকু data নেয়? :: সর্বোচ্চ 4,096 byte।
- `GenerateDataKey` কী ফেরত দেয়? :: একই data key দুইভাবে: plain text হিসেবে ও encrypted অবস্থায়।
- Envelope encryption করা file-এর পাশে কী রাখেন? :: Encrypted data key।
- Encryption context কী করে? :: Decrypt করার সময় হুবহু একই হতে হয়। এটি গোপন নয়, CloudTrail-এ দেখা যায়।
- Key policy-তে `:root` কী অনুমোদন করে? :: সেই account-এর IAM policy key-তে access দিতে পারে।
- Grant কী? :: একটি key-র কয়েকটি operation-এর অনুমতি, যা policy না বদলেই ফিরিয়ে নেওয়া যায়।
- SSE-KMS bucket-এ upload করতে কোন KMS permission লাগে? :: `kms:GenerateDataKey`
- কোন condition key-কে শুধু একটি service-এর মাধ্যমে ব্যবহার করতে দেয়? :: `kms:ViaService`
- Key rotation কি পুরোনো data আবার encrypt করে? :: না। পড়ার জন্য পুরোনো key material রেখে দেওয়া হয়।
- Key মুছতে কত দিন অপেক্ষা করতে হয়? :: 7 থেকে 30 দিন।
- Rotation-এর চারটি ধাপ কী? :: `createSecret`, `setSecret`, `testSecret` ও `finishSecret`।
- কোন service নিজে নিজে secret rotate করে? :: AWS Secrets Manager। Parameter Store করে না।

## Sources

- [Data keys](https://docs.aws.amazon.com/kms/latest/developerguide/data-keys.html)
- [Encryption context](https://docs.aws.amazon.com/kms/latest/developerguide/encrypt_context.html)
- [Default key policy](https://docs.aws.amazon.com/kms/latest/developerguide/key-policy-default.html)
- [Grants in AWS KMS](https://docs.aws.amazon.com/kms/latest/developerguide/grants.html)
- [Rotating KMS keys](https://docs.aws.amazon.com/kms/latest/developerguide/rotate-keys.html)
- [Deleting KMS keys](https://docs.aws.amazon.com/kms/latest/developerguide/deleting-keys.html)
- [S3 Bucket Keys](https://docs.aws.amazon.com/AmazonS3/latest/userguide/bucket-key.html)
- [AWS Encryption SDK](https://docs.aws.amazon.com/encryption-sdk/latest/developer-guide/introduction.html)
- [Lambda rotation functions](https://docs.aws.amazon.com/secretsmanager/latest/userguide/rotate-secrets_lambda-functions.html)
- [Parameters and Secrets Lambda Extension](https://docs.aws.amazon.com/systems-manager/latest/userguide/ps-integration-lambda-extensions.html)
- [AWS KMS pricing](https://aws.amazon.com/kms/pricing/)
- [AWS Secrets Manager pricing](https://aws.amazon.com/secrets-manager/pricing/)

## Question 1

**Domain:** Security
**Topic:** Envelope encryption

একটি application-কে 200 MB পর্যন্ত আকারের document AWS-এর বাইরে রাখার আগে encrypt করতে হবে। Company চায় encryption key-গুলো AWS KMS সুরক্ষিত রাখুক।

Developer-এর কী করা উচিত?

- A. প্রতিটি document দিয়ে `Encrypt` call করা
- B. প্রতিটি document 4 KB-র অংশে ভাগ করে প্রতিটির জন্য `Encrypt` call করা
- C. `GenerateDataKey` call করে নিজের দিকে document encrypt করা, আর তার সঙ্গে encrypted data key রাখা
- D. `GenerateDataKey` call করে নিজের দিকে document encrypt করা, আর তার সঙ্গে plaintext data key রাখা

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** এটি envelope encryption। `Encrypt` মাত্র 4,096 byte নেয়, আর প্রতিটি document-এর জন্য হাজার হাজার call হবে ধীর, খরচসাপেক্ষ ও throttled। Document-এর সঙ্গে plaintext data key রাখলে যে কেউ সেটি পড়তে পারত।

</details>

## Question 2

**Domain:** Troubleshooting and Optimization
**Topic:** SSE-KMS permissions

একটি Lambda function-এর একটি bucket-এ `s3:GetObject` আছে। Team customer managed key দিয়ে default encryption চালু করার পরে function নতুন object-এ `AccessDenied` পায়, কিন্তু পুরোনোগুলো এখনো পড়তে পারে।

Developer-এর কী করা উচিত?

- A. Function-এর role-এ `s3:GetEncryptionConfiguration` যোগ করা
- B. Function-এর role-কে সেই key-তে `kms:Decrypt` অনুমোদন করা
- C. S3 Bucket Keys চালু করা
- D. প্রতিটি `GetObject` request-এ `x-amz-server-side-encryption` header যোগ করা

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** SSE-KMS object পড়তে object ও key, দুটিরই permission লাগে। পুরোনো object-এ আগের encryption-ই আছে, তাই সেগুলো কাজ করে। Bucket Keys KMS request কমায়, কিন্তু access দেয় না। Header-টি upload-এর জন্য।

</details>

## Question 3

**Domain:** Security
**Topic:** Secret rotation

একটি company-কে প্রতি 30 দিনে একটি Amazon RDS database-এর password বদলাতে হবে, প্রতিবার application-এর code বা configuration না বদলে।

কোন সমাধানে পরিশ্রম সবচেয়ে কম?

- A. Parameter Store-এ 30 দিনের expiration policy-সহ একটি `SecureString` parameter
- B. একটি encrypted environment variable, যা pipeline প্রতি মাসে update করে
- C. Encrypted S3 bucket-এ একটি file, সঙ্গে 30 দিনের lifecycle rule
- D. Automatic rotation-সহ AWS Secrets Manager, আর এমন application যা চলার সময় secret পড়ে

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Secrets Manager সময়সূচি মেনে database ও secret, দুই জায়গাতেই password বদলায়। Parameter policy একটি parameter মুছতে বা জানাতে পারে, কিন্তু password rotate করে না। Environment variable মানে প্রতি মাসে একটি deployment। Lifecycle rule শুধু object সরায় বা মোছে।

</details>

## Question 4

**Domain:** Security
**Topic:** Key policies

একজন administrator একটি KMS key-র policy বদলে এমন একটি policy দেন, যা শুধু `app` role-কে ব্যবহার করতে দেয়। একজন developer-এর IAM policy এই key-তে `kms:Decrypt` অনুমোদন করে, কিন্তু প্রতিটি request ফিরিয়ে দেওয়া হয়।

কেন?

- A. Key policy আর account-কে IAM policy দিয়ে access দিতে দেয় না
- B. IAM policy কখনোই KMS action অনুমোদন করতে পারে না
- C. Developer-কে key-র alias ব্যবহার করতে হবে
- D. Policy বদলানোর পরে key rotate করতে হয়

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Default key policy-তে account-এর `:root` principal-এর জন্য একটি statement থাকে, যার কারণে key-র ক্ষেত্রে IAM policy কাজ করে। সেটি না থাকলে শুধু key policy-র principal-রাই access পায়। থাকলে IAM policy KMS action অনুমোদন করতে পারে। Alias ও rotation permission-এ প্রভাব ফেলে না।

</details>

## Question 5

**Domain:** Troubleshooting and Optimization
**Topic:** KMS throttling and caching

একটি ব্যস্ত application প্রতি সেকেন্ডে হাজার হাজার ছোট SSE-KMS object পড়ে, আর প্রতিটি request-এ AWS Secrets Manager থেকে একই secret পড়ে। এটি AWS KMS থেকে `ThrottlingException` পায়, আর খরচও বাড়ছে।

কোন দুটি পরিবর্তনে কাজ হবে? (Select TWO.)

- A. নতুন object-এর জন্য S3 Bucket Keys চালু করা
- B. Key-র জন্য দ্বিতীয় একটি alias তৈরি করা
- C. Application-এ secret কয়েক মিনিট cache করা
- D. KMS key আরও ঘন ঘন rotate করা
- E. Secret-টি plain text environment variable-এ সরানো

<details>
<summary>Answer</summary>

**Answer:** A, C

**Explanation:** Bucket key থাকলে S3 অনেক কম KMS call করে। Cache করা secret Secrets Manager-এর বেশির ভাগ call এবং তার পেছনের KMS request বাঁচায়। Alias একই key ও একই quota-তেই যায়। Rotation request-এর সংখ্যা কমায় না। Plain text variable secret ফাঁস করে দিত।

</details>
