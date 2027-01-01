# Encryption ও secret ল্যাব: শূন্য থেকে অ্যাডভান্সড

**Domains:** Security, Development with AWS Services, Troubleshooting and Optimization

এই ল্যাবে গ্রাহকের data এমন একটি key দিয়ে সুরক্ষিত করবেন, যা কখনো AWS-এর বাইরে যায় না। প্রথমে একটি phone number, তারপর একটি বড় file encrypt করবেন, আর ঠিক করবেন কে সেগুলো খুলতে পারবে। এরপর আপনার নিজের code আলাদা আলাদা field encrypt করবে, আর একটি password প্রতি মাসে নিজে নিজেই বদলাবে, কেউ সেটি না দেখেই। Code আছে **Python, Node.js ও Rust**-এ, আপনার পছন্দেরটি বেছে নিন।

```flow
**লেভেল 1 থেকে 3:** একটি key, প্রতিটি গোপন তথ্যের label, আর বড় file
**লেভেল 4 থেকে 6:** কে key ব্যবহার করতে পারে, S3, rotation ও বন্ধ করা
**লেভেল 7 থেকে 8:** আপনার code-এ encryption, আর নিজে বদলায় এমন password
**লেভেল 9:** সবকিছু একটি template-এ
```

## Objectives

- [ ] Customer managed key তৈরি করা, এবং ছোট data encrypt ও decrypt করা
- [ ] Encryption context ব্যবহার করা
- [ ] Envelope encryption ব্যাখ্যা করা, এবং একবার নিজের হাতে করা
- [ ] Key policy, IAM policy ও grant একসঙ্গে ব্যবহার করা
- [ ] S3 থেকে নয়, KMS থেকে আসা `AccessDenied` চিনতে পারা
- [ ] Code-এ একটি field encrypt করা
- [ ] একটি secret cache করা, এবং Lambda function দিয়ে rotate করা
- [ ] Secrets Manager ও Parameter Store-এর মধ্যে বেছে নেওয়া

## লেভেল 0: প্রস্তুতি

### যা যা লাগবে

- শেখার জন্য আলাদা একটি AWS account। যে account-এ আসল system চলে, সেটি কখনো নয়।
- এমন একটি IAM identity, যা KMS, S3, Lambda, Secrets Manager, Parameter Store, IAM role ও log পরিচালনা করতে পারে। Root user ব্যবহার করবেন না।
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

> **খরচ:** একটি customer managed key-র খরচ মাসে US$1, আর একটি secret-এর মাসে US$0.40। দুটিরই খরচ হয় শুধু যতক্ষণ সেগুলো থাকে। একই দিনে পরিষ্কার করলে কয়েক cent মাত্র। মুছে যাওয়ার অপেক্ষায় থাকা key-র কোনো খরচ নেই। এই ল্যাবের request-গুলো free tier-এ পড়ে, বা এক cent-এরও কম।

### ধাপ 0.1: একটি folder ও একটি settings file তৈরি করুন

```bash
mkdir -p ~/dva-encryption-lab
cd ~/dva-encryption-lab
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
echo "export BUCKET=dva-lab-sealed-$(openssl rand -hex 5)" >> lab.env
source lab.env
```

কোন identity ব্যবহার করছেন, দেখে নিন:

```bash
aws sts get-caller-identity
```

ARN-এর শেষে `:root` থাকলে থামুন এবং অন্য identity ব্যবহার করুন।

> **প্রতিবার নতুন terminal খুললে** `cd ~/dva-encryption-lab`, তারপর `source lab.env` চালান।

- [ ] Command-টি প্রত্যাশিত account ও identity দেখাচ্ছে

## লেভেল 1: আপনার প্রথম key

**লক্ষ্য:** এমন একটি key দিয়ে phone number encrypt করা, যা আপনি কখনো দেখতে পারবেন না।

### ধাপ 1.1: Key ও তার alias তৈরি করুন

Key তৈরি করুন, আর এর ARN `lab.env`-এ রাখুন:

```bash
KEY_ARN=$(aws kms create-key --description "DVA lab key" \
  --query KeyMetadata.Arn --output text)
echo "export KEY_ARN=$KEY_ARN" >> lab.env
```

এর একটি alias দিন:

```bash
aws kms create-alias --alias-name alias/dva-lab-key --target-key-id "$KEY_ARN"
```

Key-র settings দেখুন:

```bash
source lab.env
aws kms describe-key --key-id alias/dva-lab-key \
  --query "KeyMetadata.[KeyManager, KeySpec, KeyUsage, KeyState]" --output text
```

এটি একটি **customer managed key**: এর policy, rotation ও শেষ, সবই আপনি ঠিক করেন। **Alias** একটি সহজ নাম। এর পেছনে অন্য key বসালেও আপনার code একই নাম ব্যবহার করতে পারে।

### ধাপ 1.2: Encrypt ও decrypt করুন

একটি phone number encrypt করুন:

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

Decrypt করার সময় কোনো key-র নাম দেননি। Symmetric key-র ciphertext-এর ভেতরেই key-র ID থাকে। Key নিজে কখনো KMS ছেড়ে যায়নি: আপনি data-কে key-র কাছে পাঠিয়েছেন, key-কে data-র কাছে নয়।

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

এটি ব্যর্থ হয়, কারণ `Encrypt` সর্বোচ্চ **4,096 byte** নেয়। এর উপায় আছে লেভেল 3-এ।

- [ ] Phone number ফেরত পেয়েছেন
- [ ] `decrypt`-এর কেন key-র নাম লাগেনি, জানেন

> **পরীক্ষার জন্য:** `aws/s3`-এর মতো AWS **managed** key-র মাসিক খরচ নেই, কিন্তু তার policy বদলানো যায় না, অন্য account থেকেও ব্যবহার করা যায় না। প্রশ্নে এর কোনোটি লাগলে customer managed key বেছে নিন।

## লেভেল 2: Label লাগান

**লক্ষ্য:** Ana-র data-কে যেন Ben-এর বলে চালানো না যায়, তা নিশ্চিত করা।

**Encryption context** হলো কিছু নাম ও মান, যা encrypt করার সময় দেন। KMS এটি ciphertext-এর সঙ্গে বেঁধে দেয়, আর decrypt করতে হুবহু একই context লাগে।

Ana-র জন্য number-টি encrypt করুন:

```bash
aws kms encrypt --key-id alias/dva-lab-key --plaintext fileb://phone.txt \
  --encryption-context customer=ana \
  --query CiphertextBlob --output text | openssl base64 -d -A > ana.sealed
```

Ben-এর জন্য encrypt করুন:

```bash
aws kms encrypt --key-id alias/dva-lab-key --plaintext fileb://phone.txt \
  --encryption-context customer=ben \
  --query CiphertextBlob --output text | openssl base64 -d -A > ben.sealed
```

Ana-র নাম দিয়ে Ana-র data decrypt করুন:

```bash
aws kms decrypt --ciphertext-blob fileb://ana.sealed \
  --encryption-context customer=ana --query Plaintext --output text | openssl base64 -d -A
```

Ben-এর নাম দিয়ে সেটি decrypt করার চেষ্টা করুন:

```bash
aws kms decrypt --ciphertext-blob fileb://ana.sealed \
  --encryption-context customer=ben --query Plaintext
```

শেষ command `InvalidCiphertextException` দিয়ে ব্যর্থ হয়। কেউ Ana-র ciphertext কপি করে Ben-এর record-এ বসালে আপনার code তা ধরতে পারে।

Context **গোপন নয়**। এটি CloudTrail-এ সাধারণ text হিসেবে লেখা হয়, আর তাতেই log কাজের হয়: কোন গ্রাহকের জন্য key ব্যবহার হয়েছে, দেখতে পান। এতে কখনো স্পর্শকাতর data রাখবেন না।

- [ ] সঠিক context-এ কাজ হয়, ভুলটিতে হয় না

## লেভেল 3: বড় file

**লক্ষ্য:** envelope encryption দিয়ে যেকোনো আকারের file encrypt করা।

KMS আপনার জন্য একটি **data key** বানায়, আর দুইভাবে ফেরত দেয়: plain text হিসেবে ও encrypted অবস্থায়। প্রথমটি দিয়ে নিজের computer-এ file encrypt করেন, তারপর সেটি ফেলে দেন, আর দ্বিতীয়টি file-এর পাশে রাখেন।

```flow
`GenerateDataKey` data key ফেরত দেয় **plain text ও encrypted অবস্থায়**
নিজের computer-এ file encrypt করুন, তারপর plain text key ভুলে যান
Encrypted file রাখুন **encrypted data key-র সঙ্গে**
পড়তে হলে শুধু encrypted data key-টি `Decrypt`-এ পাঠান
```

এটি `seal-file.sh` নামে সেভ করুন:

```bash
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
```

এটি `open-file.sh` নামে সেভ করুন:

```bash
#!/bin/bash
plain=$(aws kms decrypt --ciphertext-blob "fileb://$1.key" \
  --encryption-context "file=$1" --query Plaintext --output text) || exit 1
hex=$(echo "$plain" | openssl base64 -d -A | od -An -v -tx1 | tr -d ' \n')
openssl enc -d -aes-256-cbc -K "$hex" -iv "$(cat "$1.iv")" -in "$1.sealed"
```

Script দুটি চালানোর permission দিন, আর একটি বড় file তৈরি করুন:

```bash
chmod +x seal-file.sh open-file.sh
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

File-টি 1 MB-র বেশি, কিন্তু KMS দেখেছে শুধু ছোট key-টি। এটি দ্রুততর, আর আকারের সীমা নেই। S3, EBS ও অন্যান্য service একইভাবে কাজ করে।

> **আসল code-এ** ব্যবহার করুন **AWS Encryption SDK**। এটি এই ধাপগুলো নিজেই করে, key-টি encrypted file-এর ভেতরে রাখে, আর কেউ data বদলালে ধরতে পারে। আমাদের script তা ধরতে পারে না, আর command-এ দেওয়া key computer-এর অন্য program দেখতে পারে।

- [ ] খোলা file-টি হুবহু এক
- [ ] Encrypted data key কেন file-এর পাশেই থাকতে পারে, ব্যাখ্যা করতে পারেন

> **পরীক্ষার জন্য:** "encrypt a large file with KMS" মানে `GenerateDataKey`, নিজের দিকে encrypt করা, আর encrypted data key রেখে দেওয়া। যে key পরে লাগবে, তার জন্য `GenerateDataKeyWithoutPlaintext`।

## লেভেল 4: কে key ব্যবহার করতে পারে?

**লক্ষ্য:** একটি role-কে শুধু Ana-র data খুলতে দেওয়া।

### ধাপ 4.1: কোনো permission ছাড়া একটি role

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
aws iam create-role --role-name dva-lab-key-user \
  --assume-role-policy-document file://trust.json --query Role.Arn
```

Key-র নিজের policy পড়ুন:

```bash
aws kms get-key-policy --key-id "$KEY_ARN" --policy-name default \
  --query Policy --output text
```

প্রতিটি key-র একটি **key policy** থাকে। এটি default policy। এতে account-এর (`:root`) নাম আছে এবং `kms:*` অনুমোদন করা আছে। তাতে সবাই ঢুকতে পারে না: এর মানে **এই account-এর IAM policy সিদ্ধান্ত নিতে পারে**। এই statement না থাকলে কোনো IAM policy-ই access দিতে পারত না, administrator-এরটিও নয়।

### ধাপ 4.2: চেষ্টা করুন, তারপর অনুমতি দিন

এটি `as-user.sh` নামে সেভ করুন। এটি role-এর temporary credentials দিয়ে একটি command চালায়:

```bash
#!/bin/bash
keys=$(aws sts assume-role --role-arn "arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-key-user" \
  --role-session-name lab --output text \
  --query "Credentials.[AccessKeyId, SecretAccessKey, SessionToken]") || exit 1
read -r AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY AWS_SESSION_TOKEN <<< "$keys"
export AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY AWS_SESSION_TOKEN
unset AWS_PROFILE
"$@"
```

এটি `open.sh` নামে সেভ করুন:

```bash
#!/bin/bash
aws kms decrypt --ciphertext-blob "fileb://$1.sealed" \
  --encryption-context "customer=$1" --query Plaintext --output text | openssl base64 -d -A
```

Role হিসেবে Ana-র data খোলার চেষ্টা করুন:

```bash
chmod +x as-user.sh open.sh
sleep 10
./as-user.sh ./open.sh ana
```

শুধু Ana-র data decrypt করার permission দিয়ে একটি policy লিখুন:

```bash
cat > user-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "kms:Decrypt",
      "Resource": "${KEY_ARN}",
      "Condition": { "StringEquals": { "kms:EncryptionContext:customer": "ana" } }
    }
  ]
}
EOF
```

Policy-টি role-এ যোগ করুন, আর IAM-এ কার্যকর হতে কয়েক সেকেন্ড সময় দিন:

```bash
aws iam put-role-policy --role-name dva-lab-key-user \
  --policy-name open-ana --policy-document file://user-policy.json
sleep 10
```

Ana-র data খুলুন:

```bash
./as-user.sh ./open.sh ana
```

Ben-এর data খোলার চেষ্টা করুন:

```bash
./as-user.sh ./open.sh ben
```

প্রথমে কিছুই কাজ করে না। তারপর role Ana-র data খুলতে পারে, Ben-এরটি নয়, কারণ policy encryption context দেখে।

> **Policy-তে key-র ARN লাগে।** `Resource`-এ alias দিলে তার পেছনের key-তে access পাওয়া যায় না।

### ধাপ 4.3: Grant দিয়ে key ধার দিন

Encrypt করার permission দিয়ে একটি grant তৈরি করুন, আর কয়েক সেকেন্ড সময় দিন:

```bash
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
sleep 10
```

আবার encrypt করার চেষ্টা করুন:

```bash
./as-user.sh aws kms encrypt --key-id alias/dva-lab-key \
  --plaintext fileb://phone.txt --query KeyId
```

**Grant** কোনো policy না ছুঁয়েই একটি principal-কে কয়েকটি operation-এর অনুমতি দেয়, আর তা ফিরিয়েও নেওয়া যায়। কিছু সময়ের জন্য আপনার key লাগলে AWS service grant ব্যবহার করে, যেমন যুক্ত করা volume-এর জন্য EBS।

- [ ] Role Ana-র data খোলে, Ben-এরটি নয়
- [ ] Key-তে access পাওয়ার তিনটি উপায় বলতে পারেন

> **পরীক্ষার জন্য:** **অন্য account** থেকে key ব্যবহার করতে key-র account-এর key policy ও caller-এর account-এর IAM policy, দুটিই লাগে।

## লেভেল 5: S3-তে encrypted file

**লক্ষ্য:** KMS-এর সবচেয়ে সাধারণ error-টি বোঝা।

### ধাপ 5.1: নিজের key দিয়ে একটি bucket encrypt করুন

Bucket তৈরি করুন:

```bash
aws s3api create-bucket --bucket "$BUCKET" \
  --create-bucket-configuration "LocationConstraint=$AWS_REGION" --query Location
```

Encryption-এর settings লিখুন:

```bash
cat > bucket-encryption.json <<EOF
{
  "Rules": [
    {
      "ApplyServerSideEncryptionByDefault": {
        "SSEAlgorithm": "aws:kms",
        "KMSMasterKeyID": "${KEY_ARN}"
      },
      "BucketKeyEnabled": true
    }
  ]
}
EOF
```

Settings-গুলো bucket-এ বসান:

```bash
aws s3api put-bucket-encryption --bucket "$BUCKET" \
  --server-side-encryption-configuration file://bucket-encryption.json
```

একটি file upload করুন:

```bash
aws s3api put-object --bucket "$BUCKET" --key report.txt --body phone.txt \
  --query "[ServerSideEncryption, BucketKeyEnabled]"
```

Upload-এ কিছু না চাইলেও নতুন object এখন আপনার key দিয়ে encrypt হয়। **Bucket key**-র কারণে S3 অনেক কম KMS call করে, যা KMS request-এর খরচ 99% পর্যন্ত কমাতে পারে।

### ধাপ 5.2: Role হিসেবে পড়ুন

File পড়ার permission দিয়ে একটি policy লিখুন:

```bash
cat > files-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "s3:GetObject",
      "Resource": "arn:aws:s3:::${BUCKET}/*"
    }
  ]
}
EOF
```

Policy-টি role-এ যোগ করুন, আর IAM-এ কার্যকর হতে কয়েক সেকেন্ড সময় দিন:

```bash
aws iam put-role-policy --role-name dva-lab-key-user \
  --policy-name read-files --policy-document file://files-policy.json
sleep 10
```

Role হিসেবে file-টি পড়ার চেষ্টা করুন:

```bash
./as-user.sh aws s3api get-object --bucket "$BUCKET" --key report.txt copy.txt \
  --query ContentLength
```

Role object পড়তে পারে, তবু `AccessDenied` পায়। Message-এর শেষটা পড়ুন: যে action নেই তা হলো **`kms:Decrypt`**, `s3:GetObject` নয়। অনুমতি দিন, কিন্তু শুধু S3-এর মাধ্যমে:

```bash
cat > files-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "s3:GetObject",
      "Resource": "arn:aws:s3:::${BUCKET}/*"
    },
    {
      "Effect": "Allow",
      "Action": "kms:Decrypt",
      "Resource": "${KEY_ARN}",
      "Condition": {
        "StringEquals": { "kms:ViaService": "s3.${AWS_REGION}.amazonaws.com" }
      }
    }
  ]
}
EOF
```

পুরোনো policy-র জায়গায় এটি বসান, আর IAM-এ কার্যকর হতে কয়েক সেকেন্ড সময় দিন:

```bash
aws iam put-role-policy --role-name dva-lab-key-user \
  --policy-name read-files --policy-document file://files-policy.json
sleep 10
```

File-টি আবার পড়ুন:

```bash
./as-user.sh aws s3api get-object --bucket "$BUCKET" --key report.txt copy.txt \
  --query ContentLength
```

সরাসরি Ben-এর data খোলার চেষ্টা করুন:

```bash
./as-user.sh ./open.sh ben
```

File পড়া যায়। Ben-এর ciphertext বন্ধই থাকে, কারণ সেই request S3 হয়ে নয়, সরাসরি KMS-এ যায়।

- [ ] Error message-এ `kms:Decrypt` খুঁজে পেয়েছেন
- [ ] `kms:ViaService` কী করে, বলতে পারেন

> **পরীক্ষার জন্য:** SSE-KMS bucket-এ **upload** করতে caller-এর লাগে `kms:GenerateDataKey`। **Download** করতে `kms:Decrypt`। Multipart upload-এ দুটিই লাগে।

## লেভেল 6: Rotate ও বন্ধ করুন

**লক্ষ্য:** পুরোনো data নষ্ট না করে key নবায়ন করা, আর জরুরি অবস্থায় তা থামানো।

Rotation চালু করুন:

```bash
aws kms enable-key-rotation --key-id "$KEY_ARN"
```

চালু হয়েছে কি না দেখুন:

```bash
aws kms get-key-rotation-status --key-id "$KEY_ARN" --query KeyRotationEnabled
```

এবার key-টি বন্ধ করুন:

```bash
aws kms disable-key --key-id "$KEY_ARN"
sleep 5
```

Ana-র data খোলার চেষ্টা করুন:

```bash
./open.sh ana
```

Key-টি আবার চালু করুন:

```bash
aws kms enable-key --key-id "$KEY_ARN"
sleep 5
```

Data আবার খুলুন:

```bash
./open.sh ana
```

- **Rotation** default-এ বছরে একবার নতুন key material বানায়। ID, ARN ও alias একই থাকে, আর KMS পুরোনো material রেখে দেয়, তাই পুরোনো data খোলা যায়। এটি পুরোনো data আবার **encrypt করে না**। এক বছর অপেক্ষা করতে না পারলে `aws kms rotate-key-on-demand` একটি symmetric key এখনই rotate করে, প্রতিটি key-তে সর্বোচ্চ 25 বার।
- **বন্ধ করলে** সব ব্যবহার সঙ্গে সঙ্গে থামে, আর তা ফেরানো যায়। Key বন্ধ থাকলে তা দিয়ে encrypt করা কিছুই পড়া যায় না।
- **মুছলে** ফেরানো যায় না, তাই KMS আপনাকে 7 থেকে 30 দিন অপেক্ষা করায়। নিশ্চিত না হলে key-টি বন্ধ করে রাখুন।

| Key | Automatic rotation |
| --- | --- |
| Customer managed, symmetric | ঐচ্ছিক, 90 থেকে 2,560 দিনে একবার |
| AWS managed | প্রতি বছর, সবসময় |
| Asymmetric বা HMAC | নেই। নতুন key বানিয়ে alias সরান। |

- [ ] Key বন্ধ থাকার সময় decrypt ব্যর্থ হয়েছে
- [ ] Rotation কী করে না, জানেন

## লেভেল 7: নিজের code-এ encrypt করুন

**লক্ষ্য:** কোথাও রাখার আগেই একটি field encrypt করে এমন একটি function।

Database-এর encryption disk-কে সুরক্ষা দেয়। Table পড়ার অনুমতি যার আছে, সে মানগুলো দেখতেই পায়। Phone number যদি শুধু নির্দিষ্ট কিছু code-এর দেখার কথা হয়, তাহলে application-এই সেই **field** encrypt করুন। এটি client-side encryption।

### ধাপ 7.1: Function লিখুন

::: python
এটি `seal.py` নামে সেভ করুন:

```python
import base64
import os

import boto3

kms = boto3.client("kms")
KEY_ID = os.environ["KEY_ID"]


def handler(event, context):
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

এটি `build.sh` নামে সেভ করুন:

```bash
#!/bin/bash
set -e
rm -rf dist
mkdir dist
for file in *.py; do zip -q "dist/${file%.py}.zip" "$file"; done
```
:::

::: node
এটি `seal.mjs` নামে সেভ করুন:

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

এটি `build.sh` নামে সেভ করুন:

```bash
#!/bin/bash
set -e
rm -rf dist
mkdir dist
for file in *.mjs; do zip -q "dist/${file%.mjs}.zip" "$file"; done
```
:::

::: rust
এটি `Cargo.toml` নামে সেভ করুন:

```toml
[package]
name = "dva-encryption-lab"
version = "0.1.0"
edition = "2024"

[dependencies]
aws-config = "1"
aws-sdk-kms = "1"
aws-sdk-secretsmanager = "1"
base64 = "0.22"
lambda_runtime = "1"
serde = { version = "1", features = ["derive"] }
serde_json = "1"
tokio = { version = "1", features = ["macros", "sync"] }
```

এটি `src/bin/seal.rs` নামে সেভ করুন:

```rust
use aws_config::BehaviorVersion;
use aws_sdk_kms::{Client, primitives::Blob};
use base64::{Engine, prelude::BASE64_STANDARD};
use lambda_runtime::{Error, LambdaEvent, run, service_fn};
use serde::Deserialize;
use serde_json::{Value, json};

#[derive(Deserialize)]
struct Request {
    customer: String,
    phone: Option<String>,
    sealed: Option<String>,
}

async fn handler(kms: &Client, key: &str, event: LambdaEvent<Request>) -> Result<Value, Error> {
    let Request { customer, phone, sealed } = event.payload;
    if let Some(phone) = phone {
        let reply = kms
            .encrypt()
            .key_id(key)
            .plaintext(Blob::new(phone))
            .encryption_context("customer", &customer)
            .send()
            .await?;
        let blob = reply.ciphertext_blob.ok_or("KMS sent no ciphertext")?;
        return Ok(json!({ "sealed": BASE64_STANDARD.encode(blob) }));
    }
    let sealed = BASE64_STANDARD.decode(sealed.ok_or("send phone or sealed")?)?;
    let reply = kms
        .decrypt()
        .key_id(key)
        .ciphertext_blob(Blob::new(sealed))
        .encryption_context("customer", &customer)
        .send()
        .await;
    match reply.map_err(|error| error.into_service_error()) {
        Ok(reply) => {
            let blob = reply.plaintext.ok_or("KMS sent no plaintext")?;
            Ok(json!({ "phone": String::from_utf8(blob.into_inner())? }))
        }
        Err(error) if error.is_invalid_ciphertext_exception() => {
            Ok(json!({ "problem": format!("This doesn't belong to {customer}") }))
        }
        Err(error) => Err(error.into()),
    }
}

#[tokio::main]
async fn main() -> Result<(), Error> {
    let kms = Client::new(&aws_config::load_defaults(BehaviorVersion::latest()).await);
    let key = std::env::var("KEY_ID")?;
    run(service_fn(|event| handler(&kms, &key, event))).await
}
```

এটি `build.sh` নামে সেভ করুন:

```bash
#!/bin/bash
set -e
cargo lambda build --release --arm64 --output-format zip
rm -rf dist
mkdir dist
for file in src/bin/*.rs; do
  name=$(basename "$file" .rs)
  cp "target/lambda/$name/bootstrap.zip" "dist/$name.zip"
done
```

প্রথম build-এ কয়েক মিনিট লাগে, পরেরগুলো দ্রুত হয়।
:::

### ধাপ 7.2: তৈরি করুন

এই ল্যাবে তিনটি function বানাবেন, তাই ধাপগুলো একটি script-এ রাখুন। এটি `create-function.sh` নামে সেভ করুন:

```bash
#!/bin/bash
file=${1//-/_}
aws iam create-role --role-name "dva-lab-$1-role" --query Role.Arn \
  --assume-role-policy-document file://lambda-trust.json
aws iam attach-role-policy --role-name "dva-lab-$1-role" \
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
aws iam put-role-policy --role-name "dva-lab-$1-role" \
  --policy-name work --policy-document "file://$1-policy.json"
sleep 10
aws lambda create-function --function-name "dva-lab-$1" --query FunctionName \
  --runtime "$RUNTIME" --architectures arm64 --handler "$file.handler" \
  --role "arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-$1-role" \
  --zip-file "fileb://dist/$file.zip" --timeout 30 --memory-size 256 \
  --environment "Variables={$2}"
aws lambda wait function-active-v2 --function-name "dva-lab-$1"
```

এটি `call.sh` নামে সেভ করুন:

```bash
#!/bin/bash
aws lambda invoke --function-name "dva-lab-$1" --payload "$2" \
  --cli-binary-format raw-in-base64-out reply.json > /dev/null && cat reply.json && echo
```

Script-গুলো চালানোর permission দিন:

```bash
chmod +x build.sh create-function.sh call.sh
```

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

আপনার key দিয়ে encrypt ও decrypt করার permission দিয়ে একটি policy লিখুন:

```bash
cat > seal-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    { "Effect": "Allow", "Action": ["kms:Encrypt", "kms:Decrypt"], "Resource": "${KEY_ARN}" }
  ]
}
EOF
```

Code package করুন:

```bash
./build.sh
```

Function তৈরি করুন:

```bash
./create-function.sh seal "KEY_ID=alias/dva-lab-key"
```

### ধাপ 7.3: Encrypt করুন ও খুলুন

Ana-র number seal করুন:

```bash
./call.sh seal '{"customer": "ana", "phone": "0491 570 006"}'
```

উত্তর থেকে seal করা text সেভ করুন। এটি কিছু দেখাবে না:

```bash
SEALED=$(cut -d'"' -f4 reply.json)
```

Ana-র নামে এটি খুলুন:

```bash
./call.sh seal "{\"customer\": \"ana\", \"sealed\": \"$SEALED\"}"
```

Ben-এর নামে এটি খোলার চেষ্টা করুন:

```bash
./call.sh seal "{\"customer\": \"ben\", \"sealed\": \"$SEALED\"}"
```

Encrypted text যেকোনো table বা log-এ রাখা যায়। খুলতে লাগে function-এর role, key **এবং** সঠিক গ্রাহক।

প্রতিটি call-এ একটি KMS request হয়। সেকেন্ডে হাজার হাজার field encrypt করলে **data key caching**-সহ Encryption SDK ব্যবহার করুন, নইলে KMS-এর request quota-য় আটকে যেতে পারেন।

- [ ] Ana-র number ফেরত আসে, Ben-এর label ফিরিয়ে দেওয়া হয়
- [ ] Database-এর encryption থেকে এটি কীভাবে আলাদা, ব্যাখ্যা করতে পারেন

## লেভেল 8: নিজে বদলায় এমন password

**লক্ষ্য:** password-কে code-এর বাইরে রাখা, আর নিজে নিজে rotate করানো।

### ধাপ 8.1: সেভ করুন

একটি random password তৈরি করুন:

```bash
PASSWORD=$(aws secretsmanager get-random-password --password-length 24 \
  --exclude-punctuation --query RandomPassword --output text)
```

Secrets Manager-এ এটি রাখুন, আর secret-এর ARN `lab.env`-এ রাখুন:

```bash
SECRET_ARN=$(aws secretsmanager create-secret --name dva-lab/app-login \
  --kms-key-id alias/dva-lab-key \
  --secret-string "{\"user\": \"app\", \"password\": \"$PASSWORD\"}" --query ARN --output text)
echo "export SECRET_ARN=$SECRET_ARN" >> lab.env
source lab.env
```

Parameter Store-এ একটি text রাখুন:

```bash
aws ssm put-parameter --name /dva-lab/greeting --type SecureString \
  --key-id alias/dva-lab-key --value "Hello from Parameter Store" --query Version
```

যেমন আছে তেমনই পড়ুন:

```bash
aws ssm get-parameter --name /dva-lab/greeting --query Parameter.Value
```

Decrypt করে পড়ুন:

```bash
aws ssm get-parameter --name /dva-lab/greeting --with-decryption --query Parameter.Value
```

`--with-decryption` ছাড়া Parameter Store ciphertext ফেরত দেয়। আপনার অনুমতি থাকলে Secrets Manager সবসময় decrypt করে দেয়।

| | Secrets Manager | Parameter Store |
| --- | --- | --- |
| Automatic rotation | আছে | নেই |
| Encryption | সবসময় | `SecureString` type হলে |
| খরচ | প্রতিটি secret মাসে US$0.40, সঙ্গে request-এর খরচ | Standard parameter ফ্রি |
| যখন বেছে নেবেন | Rotate করতে হয় এমন password ও API key | Setting, আর rotate হয় না এমন secret |

### ধাপ 8.2: পড়ুন ও rotate করুন

আরও দুটি function। প্রথমটি password ব্যবহার করে ও এক মিনিট মনে রাখে, কারণ Secrets Manager-এ প্রতিটি request-এ খরচ ও সময় লাগে। দ্বিতীয়টি password বদলায়। Secrets Manager এটিকে **চারবার** call করে, প্রতিটি ধাপের জন্য একবার:

```flow
**createSecret:** নতুন password বানিয়ে `AWSPENDING` label দিয়ে রাখা
**setSecret:** database-এ password বদলানো
**testSecret:** নতুন password দিয়ে sign-in করে দেখা
**finishSecret:** `AWSCURRENT` label নতুন version-এ সরানো
```

::: python
এটি `show_login.py` নামে সেভ করুন:

```python
import json
import os
import time

import boto3

secrets = boto3.client("secretsmanager")
cache = {"until": 0}


def handler(event, context):
    cached = time.monotonic() < cache["until"]
    if not cached:
        reply = secrets.get_secret_value(SecretId=os.environ["SECRET_ID"])
        cache.update(reply=reply, until=time.monotonic() + 60)
    login = json.loads(cache["reply"]["SecretString"])
    return {"user": login["user"], "version": cache["reply"]["VersionId"][:8], "cached": cached}
```

এটি `rotate.py` নামে সেভ করুন:

```python
import json

import boto3

secrets = boto3.client("secretsmanager")


def handler(event, context):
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
এটি `show_login.mjs` নামে সেভ করুন:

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

এটি `rotate.mjs` নামে সেভ করুন:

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

::: rust
এটি `src/bin/show_login.rs` নামে সেভ করুন:

```rust
use std::time::{Duration, Instant};

use aws_config::BehaviorVersion;
use aws_sdk_secretsmanager::Client;
use lambda_runtime::{Error, LambdaEvent, run, service_fn};
use serde_json::{Value, json};
use tokio::sync::Mutex;

/// When the values stop being fresh, the user, and the version.
type Cache = Mutex<Option<(Instant, String, String)>>;

async fn handler(secrets: &Client, cache: &Cache, _: LambdaEvent<Value>) -> Result<Value, Error> {
    let mut cache = cache.lock().await;
    if let Some((until, user, version)) = cache.as_ref() {
        if Instant::now() < *until {
            return Ok(json!({ "user": user, "version": version, "cached": true }));
        }
    }
    let id = std::env::var("SECRET_ID")?;
    let reply = secrets.get_secret_value().secret_id(id).send().await?;
    let login: Value = serde_json::from_str(reply.secret_string().ok_or("no secret")?)?;
    let user = login["user"].as_str().ok_or("no user")?.to_string();
    let version: String = reply.version_id().ok_or("no version")?.chars().take(8).collect();
    let answer = json!({ "user": user, "version": version, "cached": false });
    *cache = Some((Instant::now() + Duration::from_secs(60), user, version));
    Ok(answer)
}

#[tokio::main]
async fn main() -> Result<(), Error> {
    let secrets = Client::new(&aws_config::load_defaults(BehaviorVersion::latest()).await);
    let cache = Cache::default();
    run(service_fn(|event| handler(&secrets, &cache, event))).await
}
```

এটি `src/bin/rotate.rs` নামে সেভ করুন:

```rust
use aws_config::BehaviorVersion;
use aws_sdk_secretsmanager::Client;
use lambda_runtime::{Error, LambdaEvent, run, service_fn};
use serde::Deserialize;
use serde_json::Value;

#[derive(Deserialize)]
#[serde(rename_all = "PascalCase")]
struct Request {
    secret_id: String,
    client_request_token: String,
    step: String,
}

async fn handler(secrets: &Client, event: LambdaEvent<Request>) -> Result<(), Error> {
    let Request { secret_id, client_request_token: token, step } = event.payload;
    let current = secrets.get_secret_value().secret_id(&secret_id);
    let pending = current.clone().version_id(&token).version_stage("AWSPENDING");

    match step.as_str() {
        "createSecret" => {
            let found = pending.send().await.map_err(|error| error.into_service_error());
            match found {
                Ok(_) => {}
                Err(error) if error.is_resource_not_found_exception() => {
                    let reply = current.send().await?;
                    let mut login: Value = serde_json::from_str(reply.secret_string().ok_or("no secret")?)?;
                    let random = secrets.get_random_password().password_length(24).exclude_punctuation(true);
                    login["password"] = random.send().await?.random_password().ok_or("no password")?.into();
                    secrets
                        .put_secret_value()
                        .secret_id(&secret_id)
                        .client_request_token(&token)
                        .secret_string(login.to_string())
                        .version_stages("AWSPENDING")
                        .send()
                        .await?;
                }
                Err(error) => return Err(error.into()),
            }
        }
        "setSecret" => println!("A real function changes the password in the database here"),
        "testSecret" => {
            let reply = pending.send().await?;
            let login: Value = serde_json::from_str(reply.secret_string().ok_or("no secret")?)?;
            if login["password"].as_str().map(str::len) != Some(24) {
                return Err("The new password doesn't work".into());
            }
        }
        "finishSecret" => {
            let reply = secrets.describe_secret().secret_id(&secret_id).send().await?;
            let versions = reply.version_ids_to_stages().ok_or("no versions")?;
            let mut versions = versions.iter();
            let old = versions.find(|(_, labels)| labels.iter().any(|label| label == "AWSCURRENT"));
            let (old, _) = old.ok_or("no current version")?;
            if *old != token {
                secrets
                    .update_secret_version_stage()
                    .secret_id(&secret_id)
                    .version_stage("AWSCURRENT")
                    .move_to_version_id(&token)
                    .remove_from_version_id(old)
                    .send()
                    .await?;
            }
        }
        _ => return Err("unknown step".into()),
    }
    println!("{step} done");
    Ok(())
}

#[tokio::main]
async fn main() -> Result<(), Error> {
    let secrets = Client::new(&aws_config::load_defaults(BehaviorVersion::latest()).await);
    run(service_fn(|event| handler(&secrets, event))).await
}
```
:::

`createSecret` আগে দেখে নেয় নতুন version আগে থেকেই আছে কি না। Secrets Manager একটি ধাপ আবার চালাতে পারে, আর তখন দ্বিতীয় একটি password তৈরি হলে rotation ভেঙে যেত।

### ধাপ 8.3: দুটি function-ই তৈরি করুন

যে function secret পড়ে, তার জন্য একটি policy লিখুন:

```bash
cat > show-login-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    { "Effect": "Allow", "Action": "secretsmanager:GetSecretValue", "Resource": "${SECRET_ARN}" },
    { "Effect": "Allow", "Action": "kms:Decrypt", "Resource": "${KEY_ARN}" }
  ]
}
EOF
```

যে function secret rotate করে, তার জন্য একটি policy লিখুন:

```bash
cat > rotate-policy.json <<EOF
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
      "Resource": "${SECRET_ARN}"
    },
    { "Effect": "Allow", "Action": "secretsmanager:GetRandomPassword", "Resource": "*" },
    { "Effect": "Allow", "Action": ["kms:Decrypt", "kms:GenerateDataKey"], "Resource": "${KEY_ARN}" }
  ]
}
EOF
```

Code package করুন:

```bash
./build.sh
```

Secret পড়ার function তৈরি করুন:

```bash
./create-function.sh show-login "SECRET_ID=$SECRET_ARN"
```

Rotation function তৈরি করুন:

```bash
./create-function.sh rotate "NOTE=none"
```

Secrets Manager-কে এটি call করার permission দিন:

```bash
aws lambda add-permission --function-name dva-lab-rotate \
  --statement-id allow-secrets-manager --action lambda:InvokeFunction \
  --principal secretsmanager.amazonaws.com --source-account "$ACCOUNT_ID" \
  --query Statement > /dev/null
```

দুটি role-এরই secret-এর সঙ্গে **key**-তেও access লাগে, কারণ secret-টি আপনার নিজের key ব্যবহার করে।

### ধাপ 8.4: Rotate করুন

Login পড়ুন:

```bash
./call.sh show-login '{}'
```

আবার পড়ুন:

```bash
./call.sh show-login '{}'
```

Secret-টি এখনই rotate করুন, এরপর প্রতি 30 দিনে, আর শেষ হওয়া পর্যন্ত অপেক্ষা করুন:

```bash
aws secretsmanager rotate-secret --secret-id "$SECRET_ARN" \
  --rotation-lambda-arn "arn:aws:lambda:${AWS_REGION}:${ACCOUNT_ID}:function:dva-lab-rotate" \
  --rotation-rules AutomaticallyAfterDays=30 --query Name
sleep 20
```

Version-গুলো দেখুন:

```bash
aws secretsmanager describe-secret --secret-id "$SECRET_ARN" --query VersionIdsToStages
```

সঙ্গে সঙ্গে login পড়ুন:

```bash
./call.sh show-login '{}'
```

1 মিনিট অপেক্ষা করুন, তারপর আবার পড়ুন:

```bash
sleep 60
./call.sh show-login '{}'
```

Rotation function-এর log পড়ুন:

```bash
aws logs filter-log-events --log-group-name /aws/lambda/dva-lab-rotate \
  --filter-pattern done --query "events[].message" --output text
```

- দ্বিতীয় call-এ আসে `"cached": true`: এটি কাউকে জিজ্ঞেস করেনি।
- Rotation-এর পরে দুটি version থাকে। পুরোনোটির label `AWSPREVIOUS`, তাই চাইলে ফিরে যেতে পারেন।
- Cache-এর কারণে তৃতীয় call তখনো **পুরোনো** version দেখাতে পারে। এক মিনিট পরে নতুনটি আসে।

যে function cache করে, তাকে এর জন্য তৈরি থাকতে হয়। Database-এ sign-in ব্যর্থ হলে secret আবার আনুন এবং আরেকবার চেষ্টা করুন।

> **কম code:** Amazon RDS ও আরও কিছু database-এর জন্য Secrets Manager আপনার function ছাড়াই, বা তৈরি একটি function দিয়ে rotate করতে পারে। **AWS Parameters and Secrets Lambda Extension** যেকোনো function-কে cache দেয়।

- [ ] Rotation-এর পরে version বদলেছে
- [ ] চারটি ধাপ ক্রমানুসারে বলতে পারেন

> **পরীক্ষার জন্য:** "rotate database credentials automatically" মানে Secrets Manager। "Reduce calls and cost" মানে caching, বা Lambda extension।

## লেভেল 9: AWS SAM দিয়ে আবার তৈরি করুন

**লক্ষ্য:** একটি file-এ key, secret, তার rotation ও function-গুলোর বর্ণনা দেওয়া।

এটি `template.yaml` নামে সেভ করুন:

```yaml
AWSTemplateFormatVersion: "2010-09-09"
Transform: AWS::Serverless-2016-10-31
Description: DVA lab - encryption and secrets

Parameters:
  Runtime:
    Type: String

Globals:
  Function:
    Runtime: !Ref Runtime
    Architectures: [arm64]
    MemorySize: 256
    Timeout: 30

Resources:
  Key:
    Type: AWS::KMS::Key
    Properties:
      EnableKeyRotation: true
      PendingWindowInDays: 7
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
      CodeUri: dist/seal.zip
      Handler: seal.handler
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
      CodeUri: dist/show_login.zip
      Handler: show_login.handler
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
      CodeUri: dist/rotate.zip
      Handler: rotate.handler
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
  ShowLogin:
    Value: !Ref ShowLogin
```

Template-এ ভুল আছে কি না দেখুন:

```bash
source lab.env
sam validate --lint --region "$AWS_REGION"
```

Stack deploy করুন:

```bash
sam deploy --stack-name dva-lab-encryption --region "$AWS_REGION" --resolve-s3 \
  --capabilities CAPABILITY_IAM --no-confirm-changeset \
  --parameter-overrides "Runtime=$RUNTIME"
```

- Template-এ **কোনো password নেই**। Stack তৈরির সময় Secrets Manager একটি বানিয়ে নেয়।
- Template-এ কোনো secret-এর মান লাগলে `{{resolve:secretsmanager:NAME:SecretString:password}}`-এর মতো **dynamic reference** ব্যবহার করুন, কখনো plain text parameter নয়।
- আসল system-এ key-র সঙ্গে `DeletionPolicy: Retain` দেওয়া হয়, যাতে stack মুছলে data অপাঠ্য হয়ে না যায়।

- [ ] Template যাচাইয়ে পাস করেছে, আর stack তৈরি হয়েছে
- [ ] Template-এ যে কোনো password নেই, দেখাতে পারেন

## কোনো সমস্যা হলে

| যা দেখছেন | সম্ভাব্য কারণ | যা করবেন |
| --- | --- | --- |
| S3 থেকে `AccessDenied`, যাতে `kms:Decrypt` লেখা | Caller object পড়তে পারে, কিন্তু key ব্যবহার করতে পারে না | Key-র ARN-এ `kms:Decrypt` অনুমোদন করুন |
| `because no resource-based policy allows the kms:… action` | Key policy caller বা account কাউকেই অনুমোদন করে না | Key policy বদলান |
| `InvalidCiphertextException` | ভুল encryption context, বা নষ্ট data | Encrypt করার সময়ের একই context দিন |
| `IncorrectKeyException` | Data অন্য key দিয়ে encrypt করা | Request-এর `KeyId` দেখুন |
| `DisabledException` | Key বন্ধ করা আছে | `aws kms enable-key` |
| `KMSInvalidStateException` | Key মুছে যাওয়ার অপেক্ষায় | `aws kms cancel-key-deletion`, তারপর চালু করুন |
| KMS থেকে `ThrottlingException` | খুব বেশি request | S3 Bucket Keys বা data key caching ব্যবহার করুন, আর backoff দিয়ে আবার চেষ্টা করুন |
| অন্য account থেকে secret পড়া যায় না | এটি `aws/secretsmanager` key ব্যবহার করে | Customer managed key নিন, আর দুটি policy-তেই account-কে অনুমোদন করুন |
| Rotation শেষ হয় না | চার ধাপের একটি ব্যর্থ হয়েছে | Function-এর log পড়ুন, তারপর আবার rotate করুন |
| App পুরোনো password ব্যবহার করে | এটি cache-এ আছে | Sign-in ব্যর্থ হলে secret আবার আনুন |

## Clean up

`~/dva-encryption-lab` folder থেকে এটি চালান। এতে শুধু ল্যাবে তৈরি জিনিসই মুছবে। কোনো লেভেল বাদ দিয়ে থাকলে সেটির "not found" message উপেক্ষা করুন।

### ধাপ 1: SAM system, secret ও function মুছুন

```bash
source lab.env
sam delete --stack-name dva-lab-encryption --region "$AWS_REGION" --no-prompts
aws secretsmanager delete-secret --secret-id "$SECRET_ARN" \
  --force-delete-without-recovery --query Name
aws ssm delete-parameter --name /dva-lab/greeting
for name in seal show-login rotate; do
  aws lambda delete-function --function-name "dva-lab-$name"
  aws logs delete-log-group --log-group-name "/aws/lambda/dva-lab-$name"
  aws iam delete-role-policy --role-name "dva-lab-$name-role" --policy-name work
  aws iam detach-role-policy --role-name "dva-lab-$name-role" \
    --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
  aws iam delete-role --role-name "dva-lab-$name-role"
done
```

`--force-delete-without-recovery` না দিলে 30 দিন পর্যন্ত secret ফিরিয়ে আনা যায়।

### ধাপ 2: Bucket, role ও key মুছুন

```bash
aws s3 rm "s3://$BUCKET" --recursive --quiet
aws s3api delete-bucket --bucket "$BUCKET"
for policy in open-ana read-files; do
  aws iam delete-role-policy --role-name dva-lab-key-user --policy-name "$policy"
done
aws iam delete-role --role-name dva-lab-key-user
aws kms delete-alias --alias-name alias/dva-lab-key
aws kms schedule-key-deletion --key-id "$KEY_ARN" --pending-window-in-days 7 --query KeyState
```

Key-টি 7 দিন পরে মুছে যায়। ততদিন এর কোনো খরচ নেই, আর `aws kms cancel-key-deletion` দিয়ে এখনো বাঁচানো যায়।

### ধাপ 3: কিছু বাকি আছে কি না দেখুন

```bash
aws kms list-aliases --query "Aliases[?starts_with(AliasName, 'alias/dva-lab')].AliasName"
aws secretsmanager list-secrets --query "SecretList[?starts_with(Name, 'dva-lab')].Name"
aws lambda list-functions \
  --query "Functions[?starts_with(FunctionName, 'dva-lab')].FunctionName"
aws iam list-roles --query "Roles[?starts_with(RoleName, 'dva-lab')].RoleName"
rm -f lab.env phone.txt copy.txt reply.json records.txt records.txt.key
```

চারটিই খালি আসার কথা, যদি না অন্য ল্যাবের কিছু থেকে থাকে। Deployment-এর জন্য SAM নিজের একটি bucket রাখে, নাম `aws-sam-cli-managed-default…`। অন্য কোথাও SAM ব্যবহার করলে সেটি রেখে দিন।

- [ ] ল্যাবের কোনো alias, secret, function বা role বাকি নেই
- [ ] Key-টি `PendingDeletion` অবস্থায় আছে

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
