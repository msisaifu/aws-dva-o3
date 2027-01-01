# সপ্তাহ 2-এর প্রজেক্ট: এমন payment service, যা নিজের secret গোপন রাখে

**Domains:** Security, Development with AWS Services, Troubleshooting and Optimization

আপনার company invoice পাঠায়, আর একটি bank customer-দের card থেকে টাকা তোলে। মাঝখানের service-টি লেখেন আপনি। চোরেরা সবচেয়ে বেশি যা চায়, তা এতেই থাকে: bank-এর key, card number, আর "এই invoice-এর টাকা দেওয়া হয়েছে" বলার ক্ষমতা। প্রথম version কাজ করে, আর তিনটিই বিলিয়ে দেয়।

```flow
রাতের job: "এই invoice-গুলোর টাকা তোলো"
`pay` function
**Secrets Manager**: bank-এর key | **KMS**: card number encrypt করে | **DynamoDB**: invoice
Bank: payment গ্রহণ করে বা ফিরিয়ে দেয়
`callback` function: bank বলে "টাকা পেয়েছি", আর তাকে প্রমাণ করতে হয় যে সে-ই bank
```

> **প্রজেক্ট যেভাবে করবেন:** প্রতিটি পর্বে একই চারটি অংশ আছে। **সহজভাবে বানান**, **কোথায় ভাঙে দেখুন**, **সমাধান**, **প্রমাণ দেখুন**। এখানকার সব card number test number। আসল number কখনো ব্যবহার করবেন না।

## Objectives

- [ ] Code ও setting থেকে একটি secret সরিয়ে AWS Secrets Manager-এ রাখা
- [ ] Secret এমনভাবে cache করা, যাতে সেটি বদলালেও কিছু না ভাঙে
- [ ] ব্যক্তিগত data log-এর বাইরে রাখা
- [ ] একটি field encrypt করা, যাতে শুধু table পড়ার access যথেষ্ট না হয়
- [ ] একটি callback-এর signature যাচাই করা

## পর্ব 0: প্রস্তুতি

### যা যা লাগবে

- শেখার জন্য ব্যবহার করেন এমন একটি AWS account, আসল system চলে এমন account কখনো নয়
- এমন একটি IAM identity, যা Lambda, Secrets Manager, Systems Manager, KMS, DynamoDB, IAM ও CloudWatch Logs manage করতে পারে। Root user ব্যবহার করবেন না।
- AWS CLI version 2, `zip`, `curl`, আর bash বা zsh চলে এমন একটি terminal। Windows-এ WSL ব্যবহার করুন।

Code **Node.js**-এ লেখা, আর সেটি AWS-এ চলে। তাই কোনো ধাপে না বললে আপনাকে Node.js install করতে হবে না।

### ধাপ 0.1: একটি folder তৈরি করুন

```bash
mkdir -p ~/dva-payments && cd ~/dva-payments
```

এটি `lab.env` নামে সেভ করুন:

```bash
export AWS_REGION=ap-southeast-1
export AWS_PAGER=""
export ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
```

এটি load করুন। প্রতিটি নতুন terminal-এ আবার করতে হবে:

```bash
source lab.env
```

### ধাপ 0.2: তিনটি ছোট helper

আসল team-এ কেউ লম্বা command বারবার লেখে না, আপনিও লিখবেন না। এই তিনটি script বারবারের কাজগুলো করে।

এটি `role.sh` নামে সেভ করুন। Function-এর role না থাকলে এটি তৈরি করে, আর `NAME-policy.json`-এর permission দেয়:

```bash
#!/bin/bash
set -e
role="dva-lab-$1-role"
if ! aws iam get-role --role-name "$role" > /dev/null 2>&1; then
  cat > trust.json <<EOF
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
  aws iam create-role --role-name "$role" \
    --assume-role-policy-document file://trust.json --query Role.RoleName
  aws iam attach-role-policy --role-name "$role" \
    --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
fi
if [ -f "$1-policy.json" ]; then
  aws iam put-role-policy --role-name "$role" --policy-name access \
    --policy-document "file://$1-policy.json"
fi
sleep 10
```

এটি `deploy.sh` নামে সেভ করুন। এটি `NAME.mjs` Lambda-তে পাঠায়, আর environment variable দিলে সেগুলোও:

```bash
#!/bin/bash
set -e
name="dva-lab-$1"
rm -f "$1.zip"
zip -q "$1.zip" "$1.mjs"
if aws lambda get-function --function-name "$name" > /dev/null 2>&1; then
  aws lambda update-function-code --function-name "$name" \
    --zip-file "fileb://$1.zip" --query FunctionName
  aws lambda wait function-updated-v2 --function-name "$name"
  if [ -n "$2" ]; then
    aws lambda update-function-configuration --function-name "$name" \
      --environment "Variables={$2}" --query LastUpdateStatus > /dev/null
    aws lambda wait function-updated-v2 --function-name "$name"
  fi
else
  aws lambda create-function --function-name "$name" --runtime nodejs24.x \
    --architectures arm64 --handler "$1.handler" --timeout 10 --memory-size 256 \
    --role "arn:aws:iam::${ACCOUNT_ID}:role/$name-role" \
    --zip-file "fileb://$1.zip" --environment "Variables={$2}" --query FunctionName
  aws lambda wait function-active-v2 --function-name "$name"
fi
```

এটি `invoke.sh` নামে সেভ করুন। এটি একটি function call করে তার উত্তর দেখায়:

```bash
#!/bin/bash
rm -f reply.json
aws lambda invoke --function-name "dva-lab-$1" --payload "$2" \
  --cli-binary-format raw-in-base64-out reply.json > /dev/null || exit 1
cat reply.json
echo
```

এগুলো চালানোর অনুমতি দিন:

```bash
chmod +x *.sh
```

### ধাপ 0.3: পরীক্ষা করার জন্য একটি bank

কোনো আসল bank আপনার test payment চায় না, তাই এই function-টি bank-এর ভূমিকা নেয়। ঠিক key দিলেই শুধু এটি payment গ্রহণ করে, আর key-টি Parameter Store থেকে দেখে নেয়।

এটি `bank.mjs` নামে সেভ করুন:

```javascript
import { GetParameterCommand, SSMClient } from "@aws-sdk/client-ssm";

const ssm = new SSMClient({});

export const handler = async ({ key, invoice }) => {
  const { Parameter } = await ssm.send(new GetParameterCommand({ Name: "/dva-lab/bank-accepts" }));
  return key === Parameter.Value ? { paid: invoice } : { refused: "wrong key" };
};
```

Bank কোন key গ্রহণ করবে, তা বলে দিন:

```bash
aws ssm put-parameter --name /dva-lab/bank-accepts --type String --value key-2026 --query Version
```

Function-কে এটি পড়তে দিন:

```bash
cat > bank-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "ssm:GetParameter",
      "Resource": "arn:aws:ssm:${AWS_REGION}:${ACCOUNT_ID}:parameter/dva-lab/bank-accepts"
    }
  ]
}
EOF
./role.sh bank
```

এটি তৈরি করুন:

```bash
./deploy.sh bank
```

> **খরচ:** একটি secret-এর খরচ মাসে US$0.40 আর একটি KMS key-র মাসে US$1, দুটিরই চার্জ ঘণ্টা হিসেবে। এক বিকেলে প্রজেক্টটির খরচ কয়েক সেন্ট। এখানে cleanup গুরুত্বপূর্ণ: ভুলে যাওয়া key ও secret-এর জন্য প্রতি মাসে টাকা যায়।

## পর্ব 1: যে key সবাই পড়তে পারে

**লক্ষ্য:** Secret এমন জায়গায় রাখা, যেখানে শুধু আপনার function পড়তে পারে।

### সহজভাবে বানান

আপনি শুনেছেন, secret code-এ রাখতে নেই। তাই bank-এর key গেল একটি **environment variable**-এ।

এটি `pay.mjs` নামে সেভ করুন:

```javascript
import { InvokeCommand, LambdaClient } from "@aws-sdk/client-lambda";

const lambda = new LambdaClient({});

// In real life, this is an HTTPS request to the bank.
const askBank = async (key, invoice) => {
  const { Payload } = await lambda.send(new InvokeCommand({
    FunctionName: "dva-lab-bank",
    Payload: JSON.stringify({ key, invoice }),
  }));
  return JSON.parse(Buffer.from(Payload).toString());
};

export const handler = async ({ invoice }) => askBank(process.env.BANK_KEY, invoice);
```

এটি bank-কে call করতে পারবে:

```bash
cat > pay-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "lambda:InvokeFunction",
      "Resource": "arn:aws:lambda:${AWS_REGION}:${ACCOUNT_ID}:function:dva-lab-bank"
    }
  ]
}
EOF
./role.sh pay
```

Key-সহ এটি তৈরি করুন:

```bash
./deploy.sh pay BANK_KEY=key-2026
```

একটি invoice-এর টাকা তুলুন:

```bash
./invoke.sh pay '{"invoice": "INV-1"}'
```

### কোথায় ভাঙে দেখুন

এমন একজন সহকর্মীর ভূমিকা নিন, যিনি support-এর কাজে function **দেখতে** পারেন। এটি সাধারণ একটি read-only permission:

```bash
aws lambda get-function-configuration --function-name dva-lab-pay --query Environment
```

Bank-এর key সেখানেই, plain text-এ। Lambda environment variable যেখানে রাখে সেখানে encrypt করে, কিন্তু `lambda:GetFunctionConfiguration` থাকা সবাইকে সেগুলো দেখায়। এগুলো deployment script, screenshot আর support ticket-এও চলে যায়। আর কে পড়েছে, তা কেউ কোনোদিন জানবে না।

### সমাধান: AWS Secrets Manager

Key-টি secret হিসেবে রাখুন:

```bash
aws secretsmanager create-secret --name dva-lab/bank \
  --secret-string '{"key": "key-2026"}' --query Name
```

এর পুরো ARN রেখে দিন:

```bash
SECRET_ARN=$(aws secretsmanager describe-secret --secret-id dva-lab/bank --query ARN --output text)
echo "export SECRET_ARN=$SECRET_ARN" >> lab.env
source lab.env
```

Function শুধু secret-এর **নাম** পায়, আর চলার সময় value চেয়ে নেয়।

এটি এক run-এ অনেক invoice-এর টাকাও তুলতে পারে, আর secret কতবার পড়ল তা গোনে। এটি `pay.mjs` নামে সেভ করুন:

```javascript
import { setTimeout as wait } from "node:timers/promises";
import { InvokeCommand, LambdaClient } from "@aws-sdk/client-lambda";
import { GetSecretValueCommand, SecretsManagerClient } from "@aws-sdk/client-secrets-manager";

const lambda = new LambdaClient({});
const secrets = new SecretsManagerClient({});
let secretReads = 0;

const askBank = async (key, invoice) => {
  const { Payload } = await lambda.send(new InvokeCommand({
    FunctionName: "dva-lab-bank",
    Payload: JSON.stringify({ key, invoice }),
  }));
  return JSON.parse(Buffer.from(Payload).toString());
};

const bankKey = async () => {
  secretReads += 1;
  const { SecretString } = await secrets.send(new GetSecretValueCommand({ SecretId: process.env.SECRET }));
  return JSON.parse(SecretString).key;
};

const collect = async (invoice) => askBank(await bankKey(), invoice);

export const handler = async ({ count = 1, pause = 0 }) => {
  secretReads = 0;
  const result = { paid: 0, refused: 0 };
  for (let i = 1; i <= count; i += 1) {
    const answer = await collect(`INV-${i}`);
    result[answer.paid ? "paid" : "refused"] += 1;
    await wait(pause);
  }
  return { ...result, secretReads };
};
```

শুধু এই একটি secret পড়ার অনুমতি দিন:

```bash
cat > pay-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "lambda:InvokeFunction",
      "Resource": "arn:aws:lambda:${AWS_REGION}:${ACCOUNT_ID}:function:dva-lab-bank"
    },
    {
      "Effect": "Allow",
      "Action": "secretsmanager:GetSecretValue",
      "Resource": "${SECRET_ARN}"
    }
  ]
}
EOF
./role.sh pay
```

Deploy করুন। এতে পুরোনো variable-টিও বদলে যায়:

```bash
./deploy.sh pay SECRET=dva-lab/bank
```

### প্রমাণ দেখুন

Setting-গুলো আবার দেখুন:

```bash
aws lambda get-function-configuration --function-name dva-lab-pay --query Environment
```

একটি invoice-এর টাকা তুলুন:

```bash
./invoke.sh pay '{"count": 1}'
```

আপনার সহকর্মী এখন শুধু একটি নাম দেখেন। Value পড়তে আলাদা permission লাগে, আর প্রতিটি পড়া CloudTrail লিখে রাখে। পুরোনো key-টি একবার দেখা হয়ে গেছে, তাই বাস্তবে আপনি bank-এ সেটি **বদলাতেনও**।

- [ ] Encrypt করা environment variable কেন যথেষ্ট নয়, তা বলতে পারেন

> **পরীক্ষার জন্য:** Secrets Manager নিজে থেকেই secret **rotate** করতে পারে, আর প্রতিটির খরচ মাসে US$0.40। Parameter Store-এর `SecureString` standard tier-এ বিনা খরচের, কিন্তু এর নিজের কোনো rotation নেই।

## পর্ব 2: হাজার invoice, হাজার প্রশ্ন

**লক্ষ্য:** Secret কম পড়া, কিন্তু অনিরাপদ জায়গায় না রাখা।

### কোথায় ভাঙে দেখুন

রাতের job 25টি invoice-এর টাকা তোলে:

```bash
./invoke.sh pay '{"count": 25}'
```

`secretReads`-ও 25। প্রতিটি payment আরও একটি network call-এর জন্য অপেক্ষা করে, আর প্রতি 10,000 call-এর খরচ US$0.05। Secret বদলায় হয়তো মাসে একবার, তাই এসব প্রশ্নের প্রায় সবই অপচয়। ব্যস্ত দিনে এগুলো service-এর request limit-ও ছুঁয়ে ফেলতে পারে।

### সমাধান: কয়েক মিনিট memory-তে রাখুন

**Data** রাখার জন্য memory খারাপ জায়গা, কিন্তু **cache**-এর জন্য ভালো: হারিয়ে গেলে আবার চেয়ে নিলেই হয়।

```bash
perl -0pi -e 's/const bankKey = async \(\) => \{\n/let cached = { until: 0 };\n\nconst bankKey = async () => {\n  if (cached.until > Date.now()) return cached.key;\n/; s/  return JSON.parse\(SecretString\).key;/  cached = { key: JSON.parse(SecretString).key, until: Date.now() + 5 * 60_000 };\n  return cached.key;/' pay.mjs
grep -A 9 "let cached" pay.mjs
```

Deploy করুন:

```bash
./deploy.sh pay
```

### প্রমাণ দেখুন

আবার 25টি invoice-এর টাকা তুলুন:

```bash
./invoke.sh pay '{"count": 25}'
```

25 বারের বদলে একবার পড়া। `cached` handler-এর বাইরে আছে, তাই একই environment-এর পরের call-গুলোও এটি ব্যবহার করে।

- [ ] সপ্তাহ 1-এর প্রজেক্টে seat memory-তে রাখা যায় না, কিন্তু এই cache রাখা যায় কেন, তা বলতে পারেন

> **পরীক্ষার জন্য:** AWS একই ধারণা তৈরি অবস্থায় দেয়: **AWS Parameters and Secrets Lambda Extension** secret-গুলো একটি local cache-এ রাখে, আর আপনার code `localhost` দিয়ে সেটিকে জিজ্ঞেস করে।

## পর্ব 3: Bank রাতে key বদলায়

**লক্ষ্য:** একটি payment-ও failed না হয়ে rotation পার করা।

### কোথায় ভাঙে দেখুন

Rotation ভালো জিনিস: চুরি যাওয়া key অল্প সময়েই অকেজো হয়ে যায়। কিন্তু আপনার cache এতে কী করে দেখুন। আগে function-কে বেশি সময় দিন, কারণ এই job কয়েক সেকেন্ড চলে:

```bash
aws lambda update-function-configuration --function-name dva-lab-pay --timeout 60 --query Timeout
aws lambda wait function-updated-v2 --function-name dva-lab-pay
```

নিচের script 15টি invoice-এর একটি job চালু করে। Job চলার সময় bank নতুন key পায়, আপনার secret-ও। এটি `rotate.sh` নামে সেভ করুন:

```bash
#!/bin/bash
./invoke.sh pay '{"count": 15, "pause": 1000}' &
sleep 5
aws secretsmanager put-secret-value --secret-id dva-lab/bank \
  --secret-string "{\"key\": \"$1\"}" --query VersionStages --output text
aws ssm put-parameter --name /dva-lab/bank-accepts --overwrite --value "$1" --query Version > /dev/null
wait
```

এটি চালান:

```bash
chmod +x rotate.sh
./rotate.sh key-2027
```

প্রথম payment-গুলো কাজ করে, আর পরের সবগুলো `refused`। অথচ ঠিক key-টি পুরো সময় Secrets Manager-এই ছিল। আপনার function 5 মিনিট পর্যন্ত নিজের cache-কেই বিশ্বাস করে।

### সমাধান: Bank ফিরিয়ে দিলে আবার দেখুন

ফিরিয়ে দেওয়াটাই চিহ্ন যে key-টি পুরোনো। তাই secret আরেকবার পড়ুন, তারপর আরেকবার চেষ্টা করুন:

```bash
perl -0pi -e 's/const collect = .*?;\n/const collect = async (invoice) => {\n  const answer = await askBank(await bankKey(), invoice);\n  if (!answer.refused) return answer;\n  cached.until = 0; \/\/ the key may have changed: read it again, but only once\n  return askBank(await bankKey(), invoice);\n};\n/s' pay.mjs
grep -A 6 "const collect" pay.mjs
```

Deploy করুন:

```bash
./deploy.sh pay
```

### প্রমাণ দেখুন

একটি job চলার সময় আবার rotate করুন:

```bash
./rotate.sh key-2028
```

15টিরই টাকা পাওয়া গেছে, আর secret পড়া হয়েছে মাত্র 2 বা 3 বার। "শুধু একবার" কথাটি জরুরি: key সত্যিই ভুল হলে একটি অন্তহীন loop চিরকাল bank-কে call করত, আর অনেক bank তখন account lock করে দেয়।

- [ ] এক retry-র সীমা না থাকলে কী হতো, তা বলতে পারেন

> **পরীক্ষার জন্য:** প্রতিটি secret-এর version label আছে: `AWSCURRENT`, `AWSPREVIOUS`, আর rotation চলার সময় `AWSPENDING`। Database-এর জন্য **alternating users** কৌশলে নতুন password ছড়িয়ে পড়ার সময় পুরোনোটিও valid থাকে।

## পর্ব 4: Log-এ card number

**লক্ষ্য:** এমন log লেখা, যা চোরকে নয়, আপনাকে সাহায্য করে।

### সহজভাবে বানান

কিছু payment fail করে, আর team কারণ জানতে চায়। সবচেয়ে সহজ উপায় হলো পুরো request log করা।

এটি একজন customer-এর card register করে। এটি `card.mjs` নামে সেভ করুন:

```javascript
export const handler = async (event) => {
  console.log("new card:", JSON.stringify(event));
  if (!/^\d{16}$/.test(event.card)) return { problem: "a card number has 16 digits" };
  return { customer: event.customer, ending: event.card.slice(-4) };
};
```

এটি তৈরি করুন:

```bash
./role.sh card
./deploy.sh card
```

আনা তাঁর card register করেন:

```bash
./invoke.sh card '{"customer": "ana", "email": "ana@example.com", "card": "4242424242424242"}'
```

### কোথায় ভাঙে দেখুন

Error নিয়ে যাঁরা সাহায্য করেন, তাঁরা সবাই log পড়তে পারেন। Log-এ খুঁজুন:

```bash
sleep 5
aws logs filter-log-events --log-group-name /aws/lambda/dva-lab-card \
  --filter-pattern '"new card"' --query "events[].message" --output text
```

আনার card number ও email address সেখানে plain text-এ আছে, আর চিরকাল থাকবে: default-এ Lambda-র log group-এর কোনো শেষের তারিখ নেই। এর ফলে log-টি card data-র কড়া নিয়মের আওতায় পড়ে।

### সমাধান: অনুমোদিত field-এর তালিকা log করুন

যা গোপন, তা বাদ দেওয়ার পথে যাবেন না। কেউ একদিন নতুন field যোগ করে সেটির কথা ভুলে যাবে। শুধু সেটুকুই লিখুন, যা আপনি **বেছে নিয়েছেন**:

এটি `card.mjs` নামে সেভ করুন:

```javascript
export const handler = async (event) => {
  const ok = /^\d{16}$/.test(event.card);
  console.log(JSON.stringify({ action: "new card", customer: event.customer, ending: event.card?.slice(-4), ok }));
  if (!ok) return { problem: "a card number has 16 digits" };
  return { customer: event.customer, ending: event.card.slice(-4) };
};
```

Deploy করুন:

```bash
./deploy.sh card
```

পুরোনো লাইনগুলো এখনো আছে, তাই log group-টি delete করে আবার তৈরি করুন। Log 30 দিন রাখুন:

```bash
aws logs delete-log-group --log-group-name /aws/lambda/dva-lab-card
aws logs create-log-group --log-group-name /aws/lambda/dva-lab-card
aws logs put-retention-policy --log-group-name /aws/lambda/dva-lab-card --retention-in-days 30
```

কেউ যেদিন আবার পুরো event log করবে, সেদিনের জন্য একটি safety net যোগ করুন। লাইন আসার সঙ্গে সঙ্গে **data protection policy** card number ও email address ঢেকে দেয়:

```bash
cat > protect.json <<EOF
{
  "Name": "hide-personal-data",
  "Version": "2021-06-01",
  "Statement": [
    {
      "Sid": "audit",
      "DataIdentifier": [
        "arn:aws:dataprotection::aws:data-identifier/CreditCardNumber",
        "arn:aws:dataprotection::aws:data-identifier/EmailAddress"
      ],
      "Operation": { "Audit": { "FindingsDestination": {} } }
    },
    {
      "Sid": "hide",
      "DataIdentifier": [
        "arn:aws:dataprotection::aws:data-identifier/CreditCardNumber",
        "arn:aws:dataprotection::aws:data-identifier/EmailAddress"
      ],
      "Operation": { "Deidentify": { "MaskConfig": {} } }
    }
  ]
}
EOF
aws logs put-data-protection-policy --log-group-identifier /aws/lambda/dva-lab-card \
  --policy-document file://protect.json --query logGroupIdentifier
```

### প্রমাণ দেখুন

বেন তাঁর card register করেন:

```bash
./invoke.sh card '{"customer": "ben", "email": "ben@example.com", "card": "5555555555554444"}'
```

অসাবধানী একটি লাইনও log-এ ঢোকে। এখানে সেটি আপনি নিজেই লিখছেন:

```bash
aws logs create-log-stream --log-group-name /aws/lambda/dva-lab-card --log-stream-name careless
aws logs put-log-events --log-group-name /aws/lambda/dva-lab-card --log-stream-name careless \
  --log-events "timestamp=$(date +%s)000,message=debug: ben@example.com paid with credit card 5555555555554444" \
  --query rejectedLogEventsInfo
```

সবকিছু পড়ুন:

```bash
sleep 5
aws logs filter-log-events --log-group-name /aws/lambda/dva-lab-card \
  --query "events[].message" --output text | grep -E "card"
```

আপনার নিজের লাইনে শুধু শেষ চারটি digit আছে, বেনকে সাহায্য করতে এটুকুই যথেষ্ট। অসাবধানী লাইনটিতে email address ও number-এর জায়গায় star বসেছে।

- [ ] নিষিদ্ধ field-এর তালিকার চেয়ে অনুমোদিত field-এর তালিকা কেন নিরাপদ, তা ব্যাখ্যা করতে পারেন

> **পরীক্ষার জন্য:** Masking শুধু সেসব লাইনে কাজ করে, যা policy-র **পরে** আসে। `logs:Unmask` permission থাকলে একজন মানুষ তবু আসলটি দেখতে পারেন।

## পর্ব 5: Table-এর একটি copy-ই যথেষ্ট

**লক্ষ্য:** চুরি যাওয়া data অকেজো করে দেওয়া।

### সহজভাবে বানান

রাতের job-এর পুরো card number লাগে, তাই `card`-কে সেটি রাখতে হবে। Table তৈরি করুন:

```bash
aws dynamodb create-table --table-name dva-lab-cards \
  --attribute-definitions AttributeName=customer,AttributeType=S \
  --key-schema AttributeName=customer,KeyType=HASH \
  --billing-mode PAY_PER_REQUEST --query TableDescription.TableStatus
aws dynamodb wait table-exists --table-name dva-lab-cards
```

আনার card যেমন আছে তেমনই সেভ হয়:

```bash
aws dynamodb put-item --table-name dva-lab-cards \
  --item '{"customer": {"S": "ana"}, "card": {"S": "4242424242424242"}}'
```

### কোথায় ভাঙে দেখুন

একজন analyst report-এর জন্য table পড়তে পারেন। এটিও একটি সাধারণ permission:

```bash
aws dynamodb scan --table-name dva-lab-cards --query "Items[].[customer.S, card.S]" --output text
```

"কিন্তু DynamoDB তো সবকিছু encrypt করে!" করে, **at rest**: কেউ disk চুরি করলে এটি আপনাকে বাঁচায়। যাঁদের পড়ার permission আছে, তাঁদের সবার জন্য DynamoDB কোনো প্রশ্ন ছাড়াই data decrypt করে। ভুল হাতে পড়া export বা backup-এরও একই সমস্যা।

### সমাধান: সেভ করার আগে field-টি encrypt করুন

আপনার function **AWS KMS**-এর একটি key দিয়ে number-টি encrypt করে। তখন পড়তে **দুটি** permission লাগে: table-এর ও key-র।

একটি key তৈরি করে তার একটি নাম দিন:

```bash
KMS_KEY_ID=$(aws kms create-key --description "DVA lab cards" --query KeyMetadata.KeyId --output text)
echo "export KMS_KEY_ID=$KMS_KEY_ID" >> lab.env
source lab.env
aws kms create-alias --alias-name alias/dva-lab-cards --target-key-id "$KMS_KEY_ID"
```

এটি `card.mjs` নামে সেভ করুন:

```javascript
import { DynamoDBClient } from "@aws-sdk/client-dynamodb";
import { DynamoDBDocumentClient, PutCommand } from "@aws-sdk/lib-dynamodb";
import { EncryptCommand, KMSClient } from "@aws-sdk/client-kms";

const db = DynamoDBDocumentClient.from(new DynamoDBClient({}));
const kms = new KMSClient({});

export const handler = async ({ customer, card }) => {
  if (!/^\d{16}$/.test(card)) return { problem: "a card number has 16 digits" };
  const { CiphertextBlob } = await kms.send(new EncryptCommand({
    KeyId: "alias/dva-lab-cards",
    Plaintext: Buffer.from(card),
    EncryptionContext: { customer },
  }));
  const ending = card.slice(-4);
  await db.send(new PutCommand({
    TableName: "dva-lab-cards",
    Item: { customer, ending, card: Buffer.from(CiphertextBlob).toString("base64") },
  }));
  console.log(JSON.stringify({ action: "new card", customer, ending }));
  return { customer, ending };
};
```

**`EncryptionContext`** যেন ভেতরে সিল করা একটি label। যে decrypt করবে, তাকে একই customer-এর নাম বলতে হবে। তাই কেউ আনার encrypt করা number বেনের item-এ copy করে বেনের invoice-এর টাকা আনাকে দিয়ে দেওয়াতে পারে না।

`card` **encrypt** করতে পারে, decrypt নয়। কোনো number আবার পড়ার দরকার তার কখনো হয় না:

```bash
cat > card-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "dynamodb:PutItem",
      "Resource": "arn:aws:dynamodb:${AWS_REGION}:${ACCOUNT_ID}:table/dva-lab-cards"
    },
    {
      "Effect": "Allow",
      "Action": "kms:Encrypt",
      "Resource": "arn:aws:kms:${AWS_REGION}:${ACCOUNT_ID}:key/${KMS_KEY_ID}"
    }
  ]
}
EOF
./role.sh card
```

Deploy করুন:

```bash
./deploy.sh card
```

### প্রমাণ দেখুন

আনা আবার তাঁর card register করেন:

```bash
./invoke.sh card '{"customer": "ana", "card": "4242424242424242"}'
```

Analyst table-টি দেখেন:

```bash
aws dynamodb scan --table-name dva-lab-cards --query "Items[].[customer.S, ending.S, card.S]" --output text
```

নিচের script একজন customer-এর নামে একটি card decrypt করে। Key-র administrator হিসেবে আপনি এটি করতে পারেন। এটি `open.sh` নামে সেভ করুন:

```bash
#!/bin/bash
aws dynamodb get-item --table-name dva-lab-cards --key '{"customer": {"S": "ana"}}' \
  --query Item.card.S --output text | openssl base64 -d -A > card.bin
aws kms decrypt --ciphertext-blob fileb://card.bin --encryption-context "customer=$1" \
  --query Plaintext --output text | openssl base64 -d -A
echo
```

আনার নামে খুলুন:

```bash
chmod +x open.sh
./open.sh ana
```

বেনের নামে ব্যবহারের চেষ্টা করুন:

```bash
./open.sh ben
```

Analyst শুধু শেষ চারটি digit আর পড়া যায় না এমন text দেখেন। ভুল customer দিলে KMS উত্তর দেয় `InvalidCiphertextException`।

- [ ] Encryption at rest কী থেকে বাঁচায় আর কী থেকে বাঁচায় না, তা বলতে পারেন

> **পরীক্ষার জন্য:** `kms:Encrypt` বড়জোর **4 KB** নেয়। এর বেশি হলে **envelope encryption** ব্যবহার করুন: `GenerateDataKey` আপনাকে একটি data key দেয়, আপনি নিজে তা দিয়ে data encrypt করেন, আর encrypt করা data key-টি তার পাশেই রাখেন।

## পর্ব 6: এক অচেনা লোক বলে, "এই invoice-এর টাকা দেওয়া হয়েছে"

**লক্ষ্য:** আসলে কে call করছে, তা যাচাই করা।

### সহজভাবে বানান

কিছু payment-এ কয়েক দিন লাগে, তাই টাকা এলে bank-ই **আপনাকে** call করে। এমন callback-কে বলে **webhook**, আর এর address public।

Event-টি দেখতে API Gateway-র event-এর মতো। এটি `callback.mjs` নামে সেভ করুন:

```javascript
export const handler = async ({ body }) => {
  const { invoice, status } = JSON.parse(body);
  console.log(JSON.stringify({ invoice, status }));
  return { statusCode: 200, body: `${invoice} is ${status}` };
};
```

এটি তৈরি করুন:

```bash
./role.sh callback
./deploy.sh callback
```

### কোথায় ভাঙে দেখুন

একজন customer 9,000 ডলারের একটি invoice-এর টাকা দিতে চান না। তিনি address-টি খুঁজে বের করে এটি পাঠান:

```bash
./invoke.sh callback '{"headers": {}, "body": "{\"invoice\": \"INV-9000\", \"status\": \"paid\"}"}'
```

আপনার system payment-এর জন্য তাঁকে ধন্যবাদ জানায়। Webhook-এর address গোপন কিছু নয়: এটি documentation-এ, log-এ আর bank-এর কারও browser-এ থাকে।

### সমাধান: এমন signature, যা শুধু bank দিতে পারে

আপনি ও bank দ্বিতীয় একটি secret share করেন। Bank সেটি দিয়ে সময় ও body-র একটি **HMAC** হিসাব করে, আর ফলটি একটি header-এ পাঠায়। আপনি একই হিসাব করে মিলিয়ে দেখেন।

একটি random value দিয়ে ওই secret তৈরি করুন:

```bash
aws secretsmanager create-secret --name dva-lab/webhook \
  --secret-string "$(openssl rand -hex 32)" --query Name
```

এটি `callback.mjs` নামে সেভ করুন:

```javascript
import { createHmac, timingSafeEqual } from "node:crypto";
import { GetSecretValueCommand, SecretsManagerClient } from "@aws-sdk/client-secrets-manager";

const secrets = new SecretsManagerClient({});
let secret;

const isFromBank = async ({ "x-time": time = "", "x-signature": signature = "" }, body) => {
  if (Math.abs(Date.now() / 1000 - Number(time)) > 300) return false; // old messages may be copies
  secret ??= (await secrets.send(new GetSecretValueCommand({ SecretId: "dva-lab/webhook" }))).SecretString;
  const expected = createHmac("sha256", secret).update(`${time}.${body}`).digest();
  const given = Buffer.from(signature, "hex");
  return given.length === expected.length && timingSafeEqual(given, expected);
};

export const handler = async ({ headers, body }) => {
  if (!(await isFromBank(headers, body))) return { statusCode: 401, body: "unknown sender" };
  const { invoice, status } = JSON.parse(body);
  console.log(JSON.stringify({ invoice, status }));
  return { statusCode: 200, body: `${invoice} is ${status}` };
};
```

- **সময়** signature-এর অংশ। না হলে কেউ আসল একটি message রেখে দিয়ে পরের মাসে আবার পাঠাতে পারত।
- **`timingSafeEqual`** সব সময় সমান সময় নেয়। `===` ব্যবহার করলে উত্তরের গতি থেকেই বোঝা যেত কতগুলো অক্ষর ঠিক ছিল।
- **Body** ঠিক যেমন এসেছে, তেমন অবস্থায় যাচাই করতে হবে, `JSON.parse`-এর আগে। একটি space বদলালেও HMAC আলাদা হয়।

নিজের secret পড়ার অনুমতি দিন:

```bash
cat > callback-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "secretsmanager:GetSecretValue",
      "Resource": "arn:aws:secretsmanager:${AWS_REGION}:${ACCOUNT_ID}:secret:dva-lab/webhook-*"
    }
  ]
}
EOF
./role.sh callback
```

Deploy করুন:

```bash
./deploy.sh callback
```

### প্রমাণ দেখুন

Customer আবার চেষ্টা করেন:

```bash
./invoke.sh callback '{"headers": {}, "body": "{\"invoice\": \"INV-9000\", \"status\": \"paid\"}"}'
```

নিচের script bank-এর ভূমিকা নেয়। প্রথম value বলে, message কত সেকেন্ড আগে sign করা হয়েছে। এটি `bank-calls.sh` নামে সেভ করুন:

```bash
#!/bin/bash
secret=$(aws secretsmanager get-secret-value --secret-id dva-lab/webhook --query SecretString --output text)
time=$(($(date +%s) - $1))
body='{"invoice": "INV-1", "status": "paid"}'
signature=$(printf '%s.%s' "$time" "$body" | openssl dgst -sha256 -hmac "$secret" | sed 's/^.* //')
./invoke.sh callback "{\"headers\": {\"x-time\": \"$time\", \"x-signature\": \"$signature\"},
  \"body\": \"$(echo "$body" | sed 's/"/\\"/g')\"}"
```

Bank একটি payment-এর খবর দেয়:

```bash
chmod +x bank-calls.sh
./bank-calls.sh 0
```

কেউ এক ঘণ্টা আগের রেখে দেওয়া message পাঠায়:

```bash
./bank-calls.sh 3600
```

শুধু bank-এর নতুন message `200` পায়। বাকি দুটি পায় `401`।

- [ ] সময়টি sign করা না থাকলে attacker কী করতে পারত, তা বলতে পারেন

> **এখনো একটি সীমা আছে:** 5 মিনিটের মধ্যে পাঠানো একটি copy গ্রহণ করা হতো। তাই payment সেভ করার কাজটিও **idempotent** হতে হবে, সপ্তাহ 1-এর প্রজেক্টের মতো।

## যা বানালেন

| যে কারণে ভেঙেছিল | যা যোগ করলেন | মনে রাখুন |
| --- | --- | --- |
| Setting নিজের value দেখিয়ে দেয় | Secrets Manager | Function নাম জানে, value নয় |
| প্রতিটি payment secret পড়ত | মেয়াদসহ একটি cache | যা আবার চাওয়া যায়, তা-ই cache করুন |
| Cache করা key পুরোনো হয়ে গিয়েছিল | ফিরিয়ে দিলে আরেকবার পড়া | Rotation-এ যেন ক্ষতি না হয় |
| Log-এ পুরো request ছিল | অনুমোদিত field ও masking policy | যা বেছে নিয়েছেন, তা-ই log করুন |
| Table পড়তে পারাই যথেষ্ট ছিল | Encryption context-সহ KMS | একটির বদলে দুটি permission |
| যে কেউ callback পাঠাতে পারত | সময়-সহ HMAC | Address কোনো প্রমাণ নয় |

### আরও এগিয়ে যান

- [ ] `dva-lab/bank`-এর জন্য চারটি ধাপসহ একটি **rotation function** লিখুন, আর automatic rotation চালু করুন।
- [ ] `charge.mjs` লিখুন, যা একটি card decrypt করতে পারে, কিন্তু শুধু নিজের role দিয়ে। দেখান যে `card` তা পারে না।
- [ ] `callback`-কে একটি HTTP API-র পেছনে রাখুন, আর সেখান থেকেই bank-কে উত্তর দিন।

## Clean up

স্বাভাবিক অপেক্ষার সময় ছাড়াই secret-গুলো সঙ্গে সঙ্গে delete করুন:

```bash
source lab.env
for name in bank webhook; do
  aws secretsmanager delete-secret --secret-id "dva-lab/$name" \
    --force-delete-without-recovery --query Name
done
aws ssm delete-parameter --name /dva-lab/bank-accepts
```

Key delete হওয়ার সময় ঠিক করুন। সর্বনিম্ন সময় 7 দিন, আর অপেক্ষায় থাকা key-র কোনো খরচ নেই:

```bash
aws kms delete-alias --alias-name alias/dva-lab-cards
aws kms schedule-key-deletion --key-id "$KMS_KEY_ID" --pending-window-in-days 7 --query KeyState
```

Table, function ও role-গুলো delete করুন:

```bash
aws dynamodb delete-table --table-name dva-lab-cards --query TableDescription.TableStatus
for name in bank pay card callback; do
  aws lambda delete-function --function-name "dva-lab-$name"
  aws logs delete-log-group --log-group-name "/aws/lambda/dva-lab-$name"
  aws iam delete-role-policy --role-name "dva-lab-$name-role" --policy-name access
  aws iam detach-role-policy --role-name "dva-lab-$name-role" \
    --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
  aws iam delete-role --role-name "dva-lab-$name-role"
done
rm -f card.bin
```

কিছু বাকি আছে কি না দেখুন। তিনটি list-ই খালি হওয়ার কথা:

```bash
aws lambda list-functions --query "Functions[?starts_with(FunctionName, 'dva-lab')].FunctionName"
aws secretsmanager list-secrets --query "SecretList[?starts_with(Name, 'dva-lab')].Name"
aws iam list-roles --query "Roles[?starts_with(RoleName, 'dva-lab')].RoleName"
```

- [ ] তিনটি list-ই খালি

## Flashcards

- Lambda-র environment variable কে পড়তে পারে? :: `lambda:GetFunctionConfiguration` থাকা সবাই, যদি না আপনি নিজে value-টি encrypt করেন।
- Secret memory-তে cache করা যায়, কিন্তু order যায় না কেন? :: Cache হারালে শুধু আরেকবার পড়তে হয়। হারানো order আর ফেরে না।
- Cache করা key ফিরিয়ে দিলে code-এর কী করা উচিত? :: Secret আবার পড়ে আরেকবার চেষ্টা করা।
- Rotation চলার সময় secret-এর version-এ কোন কোন label থাকতে পারে? :: `AWSCURRENT`, `AWSPREVIOUS` ও `AWSPENDING`।
- CloudWatch Logs-এর data protection policy কী mask করে? :: Policy তৈরির পরে আসা লাইনে মিলে যাওয়া data।
- Encryption at rest কী থেকে বাঁচায় না? :: যেসব মানুষ ও program-এর data পড়ার অনুমতি আছে, তাদের থেকে।
- Encryption context কী? :: বাড়তি data, যা গোপন নয়, কিন্তু encrypt ও decrypt করার সময় একই হতে হয়।
- Webhook আসল কি না, কীভাবে যাচাই করবেন? :: Share করা secret দিয়ে সময় ও অপরিবর্তিত body-র HMAC হিসাব করে header-এর সঙ্গে মিলিয়ে।

## Sources

- [Securing Lambda environment variables](https://docs.aws.amazon.com/lambda/latest/dg/configuration-envvars-encryption.html)
- [Use Secrets Manager secrets in Lambda functions](https://docs.aws.amazon.com/secretsmanager/latest/userguide/retrieving-secrets_lambda.html)
- [Help protect sensitive log data with masking](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/mask-sensitive-log-data.html)
- [AWS KMS encryption context](https://docs.aws.amazon.com/kms/latest/developerguide/encrypt_context.html)
- [AWS Secrets Manager pricing](https://aws.amazon.com/secrets-manager/pricing/)
- [AWS KMS pricing](https://aws.amazon.com/kms/pricing/)

## Question 1

**Domain:** Security
**Topic:** AWS Secrets Manager

একটি Lambda function চালু হওয়ার সময় Secrets Manager থেকে database-এর password পড়ে memory-তে রাখে। প্রতিটি automatic rotation-এর পরে function আবার deploy না করা পর্যন্ত কিছু request fail করে।

সবচেয়ে কম (LEAST) পরিশ্রমে কোন পরিবর্তনটি এটি ঠিক করে?

- A. Rotation বন্ধ করা
- B. Password একটি environment variable-এ রাখা
- C. Login fail করলে secret আবার পড়ে একবার retry করা
- D. প্রতিটি request-এ secret পড়া

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Failed login-ই চিহ্ন যে cache করা password পুরোনো। Rotation বন্ধ করলে (A) বা environment variable ব্যবহার করলে (B) system-এর নিরাপত্তা কমে। প্রতিবার পড়া (D) কাজ করে, কিন্তু প্রতিটি request-এ সময় ও খরচ বাড়ায়।

</details>

## Question 2

**Domain:** Security
**Topic:** AWS KMS

একটি table-এ tax number আছে। Analyst-দের table-এ query করতে পারতে হবে, কিন্তু number-গুলো কখনো দেখা চলবে না। Table-টি আগে থেকেই encryption at rest ব্যবহার করে।

Developer-এর কী করা উচিত?

- A. Table-এর key বদলে একটি customer-managed KMS key দেওয়া
- B. Analyst-রা ব্যবহার করতে পারে না এমন KMS key দিয়ে application-এ attribute-টি encrypt করা
- C. DynamoDB-র জন্য একটি VPC endpoint ব্যবহার করা
- D. Point-in-time recovery চালু করা

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Client-side encryption-এ DynamoDB-র নিজের কাছেও শুধু পড়া যায় না এমন text থাকে। Table-এর জন্য অন্য key (A) দিলে analyst-রা হয় **পুরো** table থেকেই আটকে যেতেন, নয়তো একেবারেই আটকাতেন না। Network (C) ও backup (D) কে পড়তে পারবে তা বদলায় না।

</details>

## Question 3

**Domain:** Security
**Topic:** Sensitive data in logs

একটি security team একটি CloudWatch log group-এ customer-দের email address খুঁজে পায়। এই সপ্তাহে application বদলানো যাবে না। নতুন log লাইনে support staff যেন address দেখতে না পান।

কোন সমাধানটি সবচেয়ে দ্রুত?

- A. একটি KMS key দিয়ে log group encrypt করা
- B. Retention কমিয়ে একদিন করা
- C. Log group-এ `EmailAddress` identifier-সহ একটি data protection policy যোগ করা
- D. Log S3-তে export করে সেখানে address-গুলো delete করা

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Application না বদলেই policy নতুন লাইন আসার সময় মিলে যাওয়া data mask করে। যে staff encrypt করা group পড়তে পারেন (A), তিনি সবই দেখেন, আর একদিন (B) তবু একদিনই। Export করলে (D) আসলগুলো যেখানে ছিল সেখানেই থেকে যায়।

</details>
