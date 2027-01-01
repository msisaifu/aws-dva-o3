# সপ্তাহ 3-এর প্রজেক্ট: যে release রাতে আপনার ঘুম ভাঙায় না

**Domains:** Testing and Deployment, Troubleshooting and Optimization, Development with AWS Services

একটি দোকান ছোট একটি function-এর কাছে দাম জানতে চায়। Code মাত্র পাঁচ লাইনের, সমস্যা সেখানে নয়। সমস্যা প্রতিটি **পরিবর্তনে**: এই প্রজেক্টে নিরীহ চেহারার পাঁচটি পরিবর্তন customer-এর কাছে পৌঁছে ক্ষতি করে। প্রতিবারের পরে আপনি release process-এর সেই অংশটি বানাবেন, যা থাকলে ক্ষতিটি হতো না।

```flow
আপনি code বদলান
**CodeBuild**: পরিচ্ছন্ন একটি কম্পিউটারে test চালায়, আর একটি package রাখে
**SAM** ও **CloudFormation**: test ও production-এর জন্য একই template
**Version** ও **alias**: আগে canary, আর এক সেকেন্ডে ফেরার পথ
**Parameter Store**: একটি flag নতুন feature চালু করে, release ছাড়াই
```

> **প্রজেক্ট যেভাবে করবেন:** প্রতিটি পর্বে একই চারটি অংশ আছে। **সহজভাবে বানান**, **কোথায় ভাঙে দেখুন**, **সমাধান**, **প্রমাণ দেখুন**। সমাধান পড়ার আগে মুখে বলুন, আপনি হলে কী করতেন।

## Objectives

- [ ] খারাপ release এক সেকেন্ডে ফিরিয়ে নেওয়া
- [ ] নতুন version আগে অল্প কিছু customer-কে দেখানো, আর সিদ্ধান্ত একটি script-কে নিতে দেওয়া
- [ ] একটি template থেকে test ও production তৈরি করা
- [ ] কোনো release যেন test এড়াতে না পারে, তা নিশ্চিত করা
- [ ] Deployment ছাড়াই একটি feature চালু ও বন্ধ করা

## পর্ব 0: প্রস্তুতি

### যা যা লাগবে

- শেখার জন্য ব্যবহার করেন এমন একটি AWS account, আসল system চলে এমন account কখনো নয়
- এমন একটি IAM identity, যা Lambda, S3, CodeBuild, CloudFormation, Systems Manager, IAM ও CloudWatch Logs manage করতে পারে। Root user ব্যবহার করবেন না।
- AWS CLI version 2, `zip`, `curl`, আর bash বা zsh চলে এমন একটি terminal। Windows-এ WSL ব্যবহার করুন।

Code **Node.js**-এ লেখা, আর সেটি AWS-এ চলে। তাই কোনো ধাপে না বললে আপনাকে Node.js install করতে হবে না।

### ধাপ 0.1: একটি folder তৈরি করুন

```bash
mkdir -p ~/dva-releases && cd ~/dva-releases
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

পর্ব 3 থেকে 5-এর জন্য [AWS SAM CLI](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html)-ও লাগবে। সেটি আছে কি না দেখুন:

```bash
sam --version
```

> **খরচ:** কয়েক cent। CodeBuild মাসে 100 build মিনিট free দেয়, আর বাকিটা বেশির ভাগ account-এর free ব্যবহারের মধ্যেই থাকে। শেষে cleanup করুন।

## পর্ব 1: ফেরার পথ নেই

**লক্ষ্য:** customer অভিযোগ করার আগেই একটি release ফিরিয়ে নেওয়া।

### সহজভাবে বানান

100 dollar বা তার বেশি order-এ 10% ছাড়। টাকার অঙ্ক cent-এ।

এটি `price.mjs` নামে সেভ করুন:

```javascript
export const handler = async ({ cents }) => {
  const off = cents >= 10000 ? Math.floor(cents / 10) : 0;
  return { cents: cents - off, version: process.env.AWS_LAMBDA_FUNCTION_VERSION };
};
```

Function-টি তৈরি করুন:

```bash
./role.sh price
./deploy.sh price
```

একটি দাম জানতে চান:

```bash
./invoke.sh price '{"cents": 20000}'
```

200 dollar হয়ে যায় 180। দোকান সরাসরি `dva-lab-price` call করে, তাই প্রতিটি `./deploy.sh price` সঙ্গে সঙ্গে customer-দের কাছে পৌঁছে যায়।

### কোথায় ভাঙে দেখুন

কেউ একজন code গোছাতে গিয়ে একটি typing-এর ভুল করেন:

```bash
perl -pi -e 's/Math\.floor/Math.flor/' price.mjs
./deploy.sh price
```

পরের customer টাকা দিতে চান:

```bash
./invoke.sh price '{"cents": 20000}'
```

দোকান বন্ধ। এবার গুনে দেখুন ঠিক করতে কী কী লাগবে: হয় ভুলটি খুঁজে বের করা, নয়তো কারও laptop-এ পুরোনো code খোঁজা, package করা, upload করা, আর আশা করা যে সেটিই আসলে পুরোনো code। Lambda আগের অবস্থার **কিছুই** রাখেনি, কারণ প্রতিবার `$LATEST`-এর ওপরেই নতুনটি লেখা হয়।

### সমাধান: version ও alias

আগে code ঠিক করুন:

```bash
perl -pi -e 's/Math\.flor/Math.floor/' price.mjs
./deploy.sh price
```

এখন থেকে প্রতিটি release হবে একটি **version**: code ও settings-এর এমন একটি ছবি, যা আর কখনো বদলায় না।

এই script code upload করে নতুন version-এর নম্বর দেখায়। এটি `publish.sh` নামে সেভ করুন:

```bash
#!/bin/bash
set -e
./deploy.sh price > /dev/null
aws lambda publish-version --function-name dva-lab-price --query Version --output text
```

Version 1 publish করুন:

```bash
chmod +x publish.sh
./publish.sh
```

Customer-রা ব্যবহার করবেন একটি **alias**, অর্থাৎ এমন একটি নাম যা একটি version-কে দেখায়:

```bash
aws lambda create-alias --function-name dva-lab-price --name live \
  --function-version 1 --query AliasArn
```

এই script alias-কে অন্য version-এ নিয়ে যায়। এটি `switch.sh` নামে সেভ করুন:

```bash
#!/bin/bash
aws lambda update-alias --function-name dva-lab-price --name live \
  --function-version "$1" --routing-config 'AdditionalVersionWeights={}' --query FunctionVersion
```

### প্রমাণ দেখুন

একই ভুল আবার করুন, আর version 2 হিসেবে publish করুন:

```bash
chmod +x switch.sh
perl -pi -e 's/Math\.floor/Math.flor/' price.mjs
./publish.sh
```

Customer-রা এখনো কিছু টের পান না, কারণ `live` এখনো version 1-কেই দেখায়:

```bash
./invoke.sh price:live '{"cents": 20000}'
```

Version 2-এ যান, আর দোকান আবার বন্ধ:

```bash
./switch.sh 2
./invoke.sh price:live '{"cents": 20000}'
```

ফিরে যান:

```bash
./switch.sh 1
./invoke.sh price:live '{"cents": 20000}'
```

ফিরতে একটি command লাগল, কোনো upload লাগল না। ভুলটি আপনি **পরে**, শান্ত মাথায় খুঁজতে পারেন।

Code ঠিক করুন:

```bash
perl -pi -e 's/Math\.flor/Math.floor/' price.mjs
```

- [ ] Version upload করা আর release করা কেন দুটি আলাদা কাজ, বলতে পারেন

> **পরীক্ষার জন্য:** caller-দের alias-এর ARN ব্যবহার করতে হবে। Permission, event source mapping আর API integration-ও alias-এর সঙ্গেই যুক্ত হয়। Colon-এর পরে নাম না দিয়ে কেউ function call করলে তিনি এখনো `$LATEST` পান।

## পর্ব 2: আমি যখন দেখেছিলাম, তখন তো চলেছিল

**লক্ষ্য:** একটি ভুল যেন অল্প কজন customer-এর কাছে পৌঁছায়, আর একটি script যেন সেটি থামায়।

### সহজভাবে বানান

যাঁদের কাছে WELCOME coupon আছে, তাঁরা 5 dollar ছাড় পাবেন।

```bash
cat > price.mjs <<'EOF'
export const handler = async ({ cents, coupon }) => {
  const code = coupon.toUpperCase();
  const off = (cents >= 10000 ? Math.floor(cents / 10) : 0) + (code === "WELCOME" ? 500 : 0);
  return { cents: cents - off, version: process.env.AWS_LAMBDA_FUNCTION_VERSION };
};
EOF
./publish.sh
```

Release-এর আগে developer version 3 চালিয়ে দেখেন:

```bash
./invoke.sh price:3 '{"cents": 20000, "coupon": "welcome"}'
```

175 dollar। কাজ করছে।

### কোথায় ভাঙে দেখুন

এই script আপনার customer-দের ভূমিকা নেয়। প্রতি চারজনে মাত্র একজনের coupon আছে। এটি `traffic.sh` নামে সেভ করুন:

```bash
#!/bin/bash
customer() {
  payload='{"cents": 20000}'
  if [ $(($1 % 4)) = 0 ]; then payload='{"cents": 20000, "coupon": "welcome"}'; fi
  aws lambda invoke --function-name dva-lab-price:live --payload "$payload" \
    --cli-binary-format raw-in-base64-out \
    --query '[ExecutedVersion, FunctionError]' --output text /dev/null
}
export -f customer
seq "$1" | xargs -P 5 -I{} bash -c 'customer {}' | sort | uniq -c
```

সবার জন্য version 3 release করুন, আর 40 জন customer-কে ঢুকতে দিন:

```bash
chmod +x traffic.sh
./switch.sh 3
./traffic.sh 40
```

Column-গুলো হলো customer-এর সংখ্যা, version আর error। 40 জনের 30 জন error পান, কারণ coupon না থাকলে `coupon` হয় `undefined`। Developer শুধু coupon **সহ** পরীক্ষা করেছিলেন।

ফিরে যান:

```bash
./switch.sh 1
```

আপনি দ্রুত ছিলেন, তবু 30 জন customer ভুগলেন। আসল traffic-এ সব সময় এমন কিছু থাকে, যা কেউ ভাবেনি। তাই প্রশ্ন এটা নয় যে সব ভুল কীভাবে ঠেকাবেন। প্রশ্ন হলো, কতজন মানুষ সেই ভুলের মুখে পড়বেন।

### সমাধান: একটি canary

একটি alias দুটি version-এর মধ্যে traffic ভাগ করতে পারে। নতুনটি আগে ছোট একটি অংশ পায়, আর একটি script তার দিকে নজর রাখে।

এটি `canary.sh` নামে সেভ করুন:

```bash
#!/bin/bash
new=$1
aws lambda update-alias --function-name dva-lab-price --name live \
  --routing-config "AdditionalVersionWeights={$new=0.2}" --query RoutingConfig --output text > /dev/null
echo "version $new gets 20% of the customers"
./traffic.sh 60 | tee canary.txt
errors=$(awk -v new="$new" '$2 == new && $3 != "None" {sum += $1} END {print sum + 0}' canary.txt)
if [ "$errors" -gt 0 ]; then
  aws lambda update-alias --function-name dva-lab-price --name live \
    --routing-config 'AdditionalVersionWeights={}' --query FunctionVersion > /dev/null
  echo "version $new made $errors errors: everybody is back on the old version"
  exit 1
fi
./switch.sh "$new" > /dev/null
echo "version $new is live for everybody"
```

বাস্তবে traffic আসে আপনার customer-দের কাছ থেকে, আর script 5 বা 10 মিনিট ধরে নতুন version-এর `Errors` metric দেখে।

### প্রমাণ দেখুন

এবার canary দিয়ে version 3 আবার release করুন:

```bash
chmod +x canary.sh
./canary.sh 3
```

45 জনের বদলে প্রায় 9 জন customer ভুগলেন, আর কাউকে জেগে থাকতে হয়নি। ভুলটি ঠিক করুন, আর version 4 publish করুন:

```bash
perl -pi -e 's/coupon\.toUpperCase/coupon?.toUpperCase/' price.mjs
./publish.sh
```

একইভাবে release করুন:

```bash
./canary.sh 4
```

- [ ] একটি ভুল ধরতে canary-র কী লাগে, বলতে পারেন

> **পরীক্ষার জন্য:** Lambda-র জন্য এই কাজটি করে CodeDeploy। `Canary10Percent5Minutes` 5 মিনিট ধরে 10% দেয়, তারপর সবটা। `Linear10PercentEvery1Minute` ধাপে ধাপে বাড়ে। `AllAtOnce` সবচেয়ে দ্রুত। Rollback শুরু করে একটি CloudWatch **alarm**।

## পর্ব 3: কিন্তু test environment-এ তো চলে

**লক্ষ্য:** test ও production এক রকম করা, আর এক রকম রাখা।

### সহজভাবে বানান

ছাড়ের হার আর code-এ বাঁধা সংখ্যা থাকবে না। সেটি যাবে একটি environment variable-এ:

```bash
cat > price.mjs <<'EOF'
export const handler = async ({ cents, coupon }) => {
  const code = coupon?.toUpperCase();
  const percent = Number(process.env.PERCENT);
  const off = (cents >= 10000 ? Math.floor((cents * percent) / 100) : 0) + (code === "WELCOME" ? 500 : 0);
  return { cents: cents - off, version: process.env.AWS_LAMBDA_FUNCTION_VERSION };
};
EOF
```

আপনি শিক্ষা পেয়েছেন, তাই আগে test environment-এ চালিয়ে দেখেন। সেটি হাতে তৈরি করেন, আর variable-টি বসান:

```bash
cp price.mjs price-try.mjs
./role.sh price-try
./deploy.sh price-try PERCENT=10
```

কারও কাছে সেটি ধীর লাগে, তিনি memory বাড়িয়ে দেন:

```bash
aws lambda update-function-configuration --function-name dva-lab-price-try \
  --memory-size 1024 --query MemorySize
aws lambda wait function-updated-v2 --function-name dva-lab-price-try
```

চালিয়ে দেখুন:

```bash
./invoke.sh price-try '{"cents": 20000}'
```

ঠিক আছে: 180 dollar।

### কোথায় ভাঙে দেখুন

তাই আপনি production-এ release করেন, canary-সহই:

```bash
./publish.sh
./canary.sh 5
```

কোনো error নেই। Customer হিসেবে একটি দাম জানতে চান:

```bash
./invoke.sh price:live '{"cents": 20000}'
```

দাম **`null`**। Production-এ কেউ `PERCENT` বসায়নি। আর canary কিছুই ধরেনি, কারণ ভুল উত্তর মানে error নয়।

দুটি environment মিলিয়ে দেখুন:

```bash
for name in price price-try; do
  aws lambda get-function-configuration --function-name "dva-lab-$name" \
    --query "[FunctionName, MemorySize, Environment.Variables.PERCENT]" --output text
done
```

দুই জায়গায় তফাত, আর এটুকু শুধু আপনি যা **জানেন**। হাতে করা প্রতিটি পরিবর্তনে ফারাক আরও বাড়ে। আপনার test এমন কিছু পরীক্ষা করছে, যা production-এ নেই।

ফিরে যান:

```bash
./switch.sh 4
```

### সমাধান: একটি template, দুটি stage

Function-টি তার settings **সহ** একটি file-এ লিখুন, আর সেখান থেকেই দুটি environment তৈরি করুন।

এটি `template.yaml` নামে সেভ করুন:

```yaml
AWSTemplateFormatVersion: "2010-09-09"
Transform: AWS::Serverless-2016-10-31
Description: DVA lab - the price function of a shop

Parameters:
  Stage:
    Type: String
    AllowedValues: [test, prod]

Resources:
  Price:
    Type: AWS::Serverless::Function
    Properties:
      FunctionName: !Sub dva-lab-shop-${Stage}
      CodeUri: price.zip
      Handler: price.handler
      Runtime: nodejs24.x
      Architectures: [arm64]
      MemorySize: 256
      Timeout: 10
      AutoPublishAlias: live
      Environment:
        Variables:
          PERCENT: "10"
```

Code বদলালেই `AutoPublishAlias` একটি version publish করে, আর `live` alias সেখানে নিয়ে যায়। অর্থাৎ আপনার `publish.sh` ও `switch.sh` এক লাইনে।

Package রাখার জন্য একটি bucket তৈরি করুন:

```bash
echo 'export BUCKET=dva-lab-releases-${ACCOUNT_ID}' >> lab.env
source lab.env
aws s3api create-bucket --bucket "$BUCKET" --query Location \
  --create-bucket-configuration "LocationConstraint=$AWS_REGION"
```

এই script একটি environment তৈরি বা update করে। এটি `stack.sh` নামে সেভ করুন:

```bash
#!/bin/bash
if ! sam deploy --stack-name "dva-lab-shop-$1" --region "$AWS_REGION" --s3-bucket "$BUCKET" \
  --capabilities CAPABILITY_IAM --no-confirm-changeset --no-fail-on-empty-changeset \
  --parameter-overrides "Stage=$1" > "$1.log" 2>&1; then
  tail -n 15 "$1.log"
  exit 1
fi
aws cloudformation describe-stacks --stack-name "dva-lab-shop-$1" \
  --query "Stacks[0].[StackName, StackStatus]" --output text
```

Test environment তৈরি করুন:

```bash
chmod +x stack.sh
./stack.sh test
```

সেখানে চালিয়ে দেখুন:

```bash
./invoke.sh shop-test:live '{"cents": 20000}'
```

একই file থেকে production তৈরি করুন:

```bash
./stack.sh prod
```

### প্রমাণ দেখুন

Production-এর কাছে দাম জানতে চান:

```bash
./invoke.sh shop-prod:live '{"cents": 20000}'
```

দুটি মিলিয়ে দেখুন:

```bash
for stage in test prod; do
  aws lambda get-function-configuration --function-name "dva-lab-shop-$stage" \
    --query "[FunctionName, MemorySize, Environment.Variables.PERCENT]" --output text
done
```

শুধু নামটি আলাদা, আর সেটি template-এই লেখা আছে। এখন কোনো variable ভুলে গেলে সেটি **test**-এও থাকবে না, আর সেখানেই আপনার চোখে পড়বে। Settings-এর পুরো ইতিহাসও থাকে Git-এ, code-এর পাশে।

- [ ] এখন memory বদলাতে হলে কোথায় বদলাবেন, বলতে পারেন

> **পরীক্ষার জন্য:** যে তফাত আপনি **চান**, যেমন test-এ ছোট size, তার জায়গা `Parameters`, `Mappings` বা `Conditions`। কেউ হাতে কিছু বদলালে **drift detection** তা খুঁজে বের করে। `AutoPublishAliasAllProperties` না থাকলে SAM নতুন version publish করে শুধু **code** বদলালে, কেবল নতুন একটি variable-এর জন্য নয়।

## পর্ব 4: শুক্রবার বিকেল 5টা, test করার সময় নেই

**লক্ষ্য:** test ভুলে যাওয়া অসম্ভব করে দেওয়া।

### সহজভাবে বানান

Team test লেখে। এটি `price.test.mjs` নামে সেভ করুন:

```javascript
import assert from "node:assert/strict";
import { test } from "node:test";
import { handler } from "./price.mjs";

process.env.PERCENT = "10";

test("below 100 dollars, there is no discount", async () => {
  assert.equal((await handler({ cents: 9999 })).cents, 9999);
});

test("from exactly 100 dollars, 10% is off", async () => {
  assert.equal((await handler({ cents: 10000 })).cents, 9000);
});

test("the coupon takes off 5 dollars", async () => {
  assert.equal((await handler({ cents: 20000, coupon: "welcome" })).cents, 17500);
});
```

নিয়ম হলো: "প্রতিটি release-এর আগে অনুগ্রহ করে test চালান।"

### কোথায় ভাঙে দেখুন

শুক্রবার বিকেল 5টায় মিয়া একটি মাত্র অক্ষর বদলান। এত ছোট পরিবর্তনে কিছু ভাঙতে পারে না, তাই test সোমবার পর্যন্ত অপেক্ষা করতে পারে:

```bash
perl -pi -e 's/cents >= 10000/cents > 10000/' price.mjs
zip -q price.zip price.mjs
./stack.sh prod
```

একজন customer ঠিক 100 dollar-এর জিনিস কেনেন:

```bash
./invoke.sh shop-prod:live '{"cents": 10000}'
```

তিনি পুরো দাম দেন। এই ক্ষেত্রের জন্য একটি test **আছে**। সেটি শুধু চালানো হয়নি। যে নিয়ম মানুষ ভুলতে পারে, সেটি একদিন ভুলবেই, আর সাধারণত শুক্রবারেই।

### সমাধান: সিদ্ধান্ত নেয় CodeBuild

Test চলে পরিচ্ছন্ন একটি কম্পিউটারে। Test pass করলে তবেই সেটি একটি package রাখে, আর শুধু এমন package-ই release হয়।

এটি `buildspec.yml` নামে সেভ করুন:

```yaml
version: 0.2
phases:
  install:
    runtime-versions:
      nodejs: 24
  build:
    on-failure: ABORT
    commands:
      - node --test price.test.mjs
artifacts:
  files:
    - price.mjs
```

Build-এর trust policy আর permission লিখুন:

```bash
cat > build-trust.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": { "Service": "codebuild.amazonaws.com" },
      "Action": "sts:AssumeRole"
    }
  ]
}
EOF
cat > build-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["logs:CreateLogGroup", "logs:CreateLogStream", "logs:PutLogEvents"],
      "Resource": "arn:aws:logs:${AWS_REGION}:${ACCOUNT_ID}:log-group:/aws/codebuild/dva-lab-price*"
    },
    {
      "Effect": "Allow",
      "Action": ["s3:GetObject", "s3:GetObjectVersion", "s3:PutObject"],
      "Resource": "arn:aws:s3:::${BUCKET}/*"
    },
    {
      "Effect": "Allow",
      "Action": ["s3:GetBucketAcl", "s3:GetBucketLocation"],
      "Resource": "arn:aws:s3:::${BUCKET}"
    }
  ]
}
EOF
```

Role তৈরি করুন:

```bash
aws iam create-role --role-name dva-lab-build-role --query Role.RoleName \
  --assume-role-policy-document file://build-trust.json
aws iam put-role-policy --role-name dva-lab-build-role --policy-name access \
  --policy-document file://build-policy.json
sleep 10
```

Project তৈরি করুন। প্রতিটি build তার package নিজের ID-র নিচে রাখে:

```bash
cat > project.json <<EOF
{
  "name": "dva-lab-price",
  "source": { "type": "S3", "location": "${BUCKET}/source.zip" },
  "artifacts": {
    "type": "S3",
    "location": "${BUCKET}",
    "path": "builds",
    "namespaceType": "BUILD_ID",
    "name": "price.zip",
    "packaging": "ZIP"
  },
  "environment": {
    "type": "ARM_CONTAINER",
    "image": "aws/codebuild/amazonlinux-aarch64-standard:4.0",
    "computeType": "BUILD_GENERAL1_SMALL"
  },
  "serviceRole": "arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-build-role"
}
EOF
aws codebuild create-project --cli-input-json file://project.json --query project.name
```

Template আর laptop থেকে কোনো file নেয় না। সেটি নেয় একটি package-এর **ঠিকানা**:

```bash
perl -pi -e 's/^Resources:/  Bucket:\n    Type: String\n  Package:\n    Type: String\n\nResources:/; s/^( *)CodeUri: price.zip/$1CodeUri:\n$1  Bucket: !Ref Bucket\n$1  Key: !Ref Package/' template.yaml
```

দ্বিতীয় মানটি হলো package। এটি `stack.sh` নামে সেভ করুন:

```bash
#!/bin/bash
if ! sam deploy --stack-name "dva-lab-shop-$1" --region "$AWS_REGION" --s3-bucket "$BUCKET" \
  --capabilities CAPABILITY_IAM --no-confirm-changeset --no-fail-on-empty-changeset \
  --parameter-overrides "Stage=$1" "Bucket=$BUCKET" "Package=$2" > "$1.log" 2>&1; then
  tail -n 15 "$1.log"
  exit 1
fi
aws cloudformation describe-stacks --stack-name "dva-lab-shop-$1" \
  --query "Stacks[0].[StackName, StackStatus]" --output text
```

Production-এ যাওয়ার এটিই এখন **একমাত্র** পথ। এটি `ship.sh` নামে সেভ করুন:

```bash
#!/bin/bash
set -e
rm -f source.zip
zip -q source.zip buildspec.yml price.mjs price.test.mjs
aws s3 cp source.zip "s3://$BUCKET/source.zip" --quiet
id=$(aws codebuild start-build --project-name dva-lab-price --query build.id --output text)
status=IN_PROGRESS
while [ "$status" = IN_PROGRESS ]; do
  sleep 5
  status=$(aws codebuild batch-get-builds --ids "$id" --query "builds[0].buildStatus" --output text)
done
echo "build: $status"
if [ "$status" != SUCCEEDED ]; then
  aws logs get-log-events --log-group-name /aws/codebuild/dva-lab-price --log-stream-name "${id#*:}" \
    --query "events[].[message]" --output text | grep -E "^(not ok|✖)" | sort -u
  exit 1
fi
./stack.sh test "builds/${id#*:}/price.zip"
./stack.sh prod "builds/${id#*:}/price.zip"
```

### প্রমাণ দেখুন

মিয়া একই পরিবর্তন নতুন script দিয়ে পাঠান:

```bash
chmod +x ship.sh
./ship.sh
```

Build fail করে, আর কোন test সেটি আটকাল তার নামও বলে। কিছুই release হয়নি। অক্ষরটি ঠিক করে আবার পাঠান:

```bash
perl -pi -e 's/cents > 10000/cents >= 10000/' price.mjs
./ship.sh
```

100 dollar-এর customer আবার ছাড় পান:

```bash
./invoke.sh shop-prod:live '{"cents": 10000}'
```

Test ও production **একই package** পেয়েছে। সেটি একবারই build হয়েছে, আর আগে পরীক্ষা করা হয়েছে। Production-এর জন্য আবার build করলে এমন কিছু release হতো, যা কেউ পরীক্ষা করেনি।

- [ ] মিয়া এখনো কীভাবে `ship.sh` এড়াতে পারেন, আর কী সেটি ঠেকাবে, বলতে পারেন

> **পরীক্ষার জন্য:** team-এ প্রতিটি push-এর পরে `ship.sh`-এর কাজটি করে **CodePipeline**, আর production-এর আগে একটি **manual approval** রাখা যায়। তখন production-এ মানুষের কাছ থেকে `lambda:UpdateFunctionCode` permission তুলে নেওয়া হয়। সেটি থাকে শুধু pipeline-এর role-এর কাছে।

## পর্ব 5: এখনই বন্ধ করুন!

**লক্ষ্য:** "code সেখানে আছে" আর "customer সেটি দেখছেন", এই দুটিকে আলাদা করা।

### সহজভাবে বানান

Marketing সোমবার সকাল 9টা থেকে আরও 10% ছাড়ের একটি summer sale চায়। সবচেয়ে সহজ উপায় হলো সেটি code-এ লিখে ঠিক সময়ে release করা:

```bash
cp price.mjs price.before.mjs
perl -pi -e 's/Number\(process\.env\.PERCENT\)/Number(process.env.PERCENT) + 10/' price.mjs
perl -pi -e 's/, 9000\)/, 8000)/; s/, 17500\)/, 15500)/' price.test.mjs
time ./ship.sh
```

একটি দাম জানতে চান:

```bash
./invoke.sh shop-prod:live '{"cents": 20000}'
```

160 dollar। Sale চালু।

### কোথায় ভাঙে দেখুন

9টা 20 মিনিটে boss ফোন করেন: কথা ছিল sale শুধু member-দের জন্য, **এখনই** বন্ধ করুন। আপনাকে code **আর** test দুটিই আগের মতো করে আবার release করতে হবে:

```bash
mv price.before.mjs price.mjs
perl -pi -e 's/, 8000\)/, 9000)/; s/, 15500\)/, 17500)/' price.test.mjs
time ./ship.sh
```

AWS-এ এতে কয়েক মিনিট লাগে, আর ততক্ষণ sale চলতে থাকে। Alias ফিরিয়ে নিতে পারতেন, কিন্তু তাতে ওই release-এর বাকি সব পরিবর্তনও ফিরে যেত। তা ছাড়া sale শুধু কিছু customer-কে দেখানোরও উপায় নেই।

### সমাধান: একটি feature flag

নতুন code আগেভাগেই production-এ যায়, তবে **বন্ধ অবস্থায়**। কত শতাংশ customer সেটি দেখবেন, তা বলে একটি parameter।

```bash
for stage in test prod; do
  aws ssm put-parameter --name "/dva-lab/$stage/summer" --type String --value 0 --query Version
done
```

এটি `price.mjs` নামে সেভ করুন:

```javascript
import { createHash } from "node:crypto";

let flag = { until: 0 };

const summerShare = async () => {
  if (!process.env.FLAG) return 0;
  if (flag.until < Date.now()) {
    const { GetParameterCommand, SSMClient } = await import("@aws-sdk/client-ssm");
    const { Parameter } = await new SSMClient({}).send(new GetParameterCommand({ Name: process.env.FLAG }));
    flag = { share: Number(Parameter.Value), until: Date.now() + 30_000 };
  }
  return flag.share;
};

// The same customer always gets the same number from 0 to 99.
const numberOf = (customer) => createHash("sha256").update(customer).digest().readUInt32BE(0) % 100;

export const handler = async ({ cents, coupon, customer = "" }) => {
  const code = coupon?.toUpperCase();
  const summer = numberOf(customer) < (await summerShare());
  const percent = Number(process.env.PERCENT) + (summer ? 10 : 0);
  const off = (cents >= 10000 ? Math.floor((cents * percent) / 100) : 0) + (code === "WELCOME" ? 500 : 0);
  return { cents: cents - off, version: process.env.AWS_LAMBDA_FUNCTION_VERSION };
};
```

- **Flag 30 সেকেন্ড পরে আবার পড়া হয়।** তাই পরিবর্তন সবার কাছে দ্রুত পৌঁছায়, অথচ প্রতিটি request-এ আলাদা call লাগে না।
- **`numberOf`** নিশ্চিত করে যে আনা এক page-এ sale দেখে পরের page-এ সেটি হারিয়ে ফেলবেন না।
- **SDK load হয় শুধু দরকার হলে।** তাই test চলে SDK ছাড়া, AWS ছাড়াও।

Function-কে বলুন তার flag কোথায়, আর সেটি পড়ার permission দিন:

```bash
cat >> template.yaml <<'EOF'
          FLAG: !Sub /dva-lab/${Stage}/summer
      Policies:
        - Version: "2012-10-17"
          Statement:
            - Effect: Allow
              Action: ssm:GetParameter
              Resource: !Sub arn:aws:ssm:${AWS::Region}:${AWS::AccountId}:parameter/dva-lab/${Stage}/summer
EOF
```

সাধারণ একটি দিনের মাঝখানেই পাঠিয়ে দিন:

```bash
./ship.sh
```

### প্রমাণ দেখুন

দশজন customer একই 200 dollar-এর দাম জানতে চান। এটি `shop.sh` নামে সেভ করুন:

```bash
#!/bin/bash
for customer in ana ben carla dina emil farah gita hugo ida jon; do
  aws lambda invoke --function-name dva-lab-shop-prod:live --cli-binary-format raw-in-base64-out \
    --payload "{\"cents\": 20000, \"customer\": \"$customer\"}" reply.json > /dev/null
  echo "$customer $(sed -E 's/.*"cents": ?([0-9]+).*/\1/' reply.json)"
done | paste -s -d ',' -
```

এই script production-এর flag বদলায়, আর সবাই সেটি পড়া পর্যন্ত অপেক্ষা করে। এটি `flag.sh` নামে সেভ করুন:

```bash
#!/bin/bash
aws ssm put-parameter --name /dva-lab/prod/summer --overwrite --value "$1" --query Version > /dev/null
sleep 35
```

Code live, কিন্তু sale নয়:

```bash
chmod +x shop.sh flag.sh
./shop.sh
```

40% customer-কে দেখান:

```bash
./flag.sh 40
./shop.sh
```

আবার জিজ্ঞেস করুন। একই customer-রাই sale দেখেন:

```bash
./shop.sh
```

সবাইকে দেখান:

```bash
./flag.sh 100
./shop.sh
```

Boss ফোন করেন। বন্ধ করে দিন:

```bash
./flag.sh 0
./shop.sh
```

কোনো build নেই, কোনো release নেই, আর অন্য কিছুও ফিরিয়ে নিতে হয়নি।

- [ ] Sale একেবারে শেষ হয়ে গেলে flag-টির কী হওয়া উচিত, বলতে পারেন

> **পরীক্ষার জন্য:** feature flag-এর জন্য তৈরি service হলো **AWS AppConfig**। এটি নতুন মান live হওয়ার আগে যাচাই করে, ধাপে ধাপে ছড়ায়, আর alarm বাজলে rollback করে। সহজ ক্ষেত্রে Parameter Store-ই যথেষ্ট।

## যা বানালেন

| যে কারণে ভেঙেছিল | যা যোগ করলেন | মনে রাখুন |
| --- | --- | --- |
| পুরোনো code আর ছিল না | Version ও alias | আগে ফেরার পথ, তারপর release |
| সবাই একসঙ্গে নতুন version পেলেন | Script-সহ একটি canary | একটি ভুল যেন অল্প মানুষের কাছে পৌঁছায় |
| Test ও production হাতে তৈরি ছিল | একটি SAM template | যা template-এ নেই, তা নেই |
| কেউ test বাদ দিলেন | প্রতিটি release-এর আগে CodeBuild | একবার build করুন, সেই package-ই release করুন |
| একটি feature release-এর সঙ্গে বাঁধা ছিল | একটি feature flag | Release হওয়া মানেই চালু হওয়া নয় |

### আরও এগিয়ে যান

- [ ] Template-এ `Canary10Percent5Minutes` ও একটি alarm-সহ `DeploymentPreference` যোগ করুন। তখন `canary.sh`-এর কাজ CodeDeploy করবে।
- [ ] `ship.sh`-এর জায়গায় একটি CodePipeline বসান, যা production-এর আগে আপনার approval-এর জন্য অপেক্ষা করে।
- [ ] Flag-টি AWS AppConfig-এ সরিয়ে নিন।

## Clean up

দুটি stack-ই delete করুন:

```bash
source lab.env
for stage in test prod; do
  aws cloudformation delete-stack --stack-name "dva-lab-shop-$stage"
  aws cloudformation wait stack-delete-complete --stack-name "dva-lab-shop-$stage"
  aws ssm delete-parameter --name "/dva-lab/$stage/summer"
  aws logs delete-log-group --log-group-name "/aws/lambda/dva-lab-shop-$stage"
done
```

Build project ও তার role delete করুন:

```bash
aws codebuild delete-project --name dva-lab-price
aws logs delete-log-group --log-group-name /aws/codebuild/dva-lab-price
aws iam delete-role-policy --role-name dva-lab-build-role --policy-name access
aws iam delete-role --role-name dva-lab-build-role
```

হাতে তৈরি দুটি function delete করুন:

```bash
for name in price price-try; do
  aws lambda delete-function --function-name "dva-lab-$name"
  aws logs delete-log-group --log-group-name "/aws/lambda/dva-lab-$name"
  aws iam detach-role-policy --role-name "dva-lab-$name-role" \
    --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
  aws iam delete-role --role-name "dva-lab-$name-role"
done
```

Bucket খালি করে delete করুন:

```bash
aws s3 rm "s3://$BUCKET" --recursive --quiet
aws s3api delete-bucket --bucket "$BUCKET"
```

কিছু বাকি আছে কি না দেখুন। চারটি list-ই খালি থাকার কথা:

```bash
aws lambda list-functions --query "Functions[?starts_with(FunctionName, 'dva-lab')].FunctionName"
aws cloudformation list-stacks --stack-status-filter CREATE_COMPLETE UPDATE_COMPLETE \
  --query "StackSummaries[?starts_with(StackName, 'dva-lab')].StackName"
aws iam list-roles --query "Roles[?starts_with(RoleName, 'dva-lab')].RoleName"
aws s3api list-buckets --query "Buckets[?starts_with(Name, 'dva-lab')].Name"
```

- [ ] চারটি list-ই খালি

## Flashcards

- Lambda version কী? :: একটি function-এর code ও settings-এর স্থির একটি copy, যার একটি নম্বর আছে।
- Alias দিয়ে call করা function কীভাবে rollback করবেন? :: Alias-কে আগের version-এ নিয়ে যান।
- একটি alias কয়টি version-এর মধ্যে traffic ভাগ করতে পারে? :: দুটি, আর দুটিই publish করা হতে হবে।
- SAM template-এ `AutoPublishAlias` কী করে? :: Code বদলালে একটি version publish করে, আর alias সেখানে নিয়ে যায়।
- Test ও production-এ একই package ব্যবহার করা উচিত কেন? :: শুধু সেই package-টিই পরীক্ষা করা হয়েছে। দ্বিতীয় build আলাদা হতে পারে।
- Canary-তে কোনো error নেই, অথচ customer ভুল দাম পান। কেন? :: Canary শুধু error দেখছিল। ফল ঠিক আছে কি না, সেটিও মাপতে হয়।
- Feature flag কী? :: এমন একটি setting, যা deployment ছাড়াই চলমান code-এর কোনো অংশ চালু বা বন্ধ করে।
- কোন AWS service যাচাই ও rollback-সহ feature flag manage করে? :: AWS AppConfig।

## Sources

- [Lambda function versions](https://docs.aws.amazon.com/lambda/latest/dg/configuration-versions.html)
- [Implement Lambda canary deployments using a weighted alias](https://docs.aws.amazon.com/lambda/latest/dg/configuring-alias-routing.html)
- [Deploying serverless applications gradually with AWS SAM](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/automating-updates-to-serverless-apps.html)
- [Build specification reference for CodeBuild](https://docs.aws.amazon.com/codebuild/latest/userguide/build-spec-ref.html)
- [What is AWS AppConfig?](https://docs.aws.amazon.com/appconfig/latest/userguide/what-is-appconfig.html)

## Question 1

**Domain:** Testing and Deployment
**Topic:** AWS Lambda

একজন developer একটি Lambda function-এর নতুন version-এ 10% request পাঠাতে চান, আর বাকিগুলো বর্তমান version-এ। সঙ্গে সঙ্গে ফিরে যাওয়ার উপায়ও থাকতে হবে।

কোন সমাধানে সবচেয়ে কম (LEAST) পরিশ্রম লাগে?

- A. দ্বিতীয় একটি function তৈরি করা, আর client-কে এলোমেলোভাবে বেছে নিতে দেওয়া
- B. Weighted routing configuration-সহ একটি alias ব্যবহার করা
- C. দুটি function-এর সামনে একটি Application Load Balancer বসানো
- D. 10% সময়ের জন্য নতুন code `$LATEST`-এ deploy করা

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Alias দুটি publish করা version-এর মধ্যে traffic ভাগ করতে পারে, আর একটি command-এই ফিরিয়ে নেওয়া যায়। A আর C-ও traffic ভাগ করে, তবে তাতে আরও অংশ ও পরিবর্তন লাগে। D-তে নতুন code যতক্ষণ থাকে, ততক্ষণ সব customer সেটিই পান।

</details>

## Question 2

**Domain:** Testing and Deployment
**Topic:** AWS SAM

একটি function test environment-এ চলে, কিন্তু production-এ fail করে, কারণ সেখানে একটি environment variable নেই। দুটিই হাতে তৈরি করা হয়েছিল।

ভবিষ্যতে এ ধরনের ভুল কী ঠেকাবে?

- A. যিনি release করেন, তাঁর জন্য একটি checklist
- B. Production function-এর জন্য বেশি memory
- C. দুটি environment-এর জন্য একটি SAM template, যেখানে ইচ্ছাকৃত তফাতগুলো parameter
- D. মাসে একবার production function-টি test-এ copy করা

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** দুটি environment একই বর্ণনা থেকে তৈরি হয়, তাই কোনো variable না থাকলে test-এও থাকে না। মানুষ checklist ভুলে যায় (A), memory এখানে সমস্যা নয় (B), আর copy (D) শিগগিরই পুরোনো হয়ে যায়।

</details>

## Question 3

**Domain:** Testing and Deployment
**Topic:** AWS AppConfig

একটি team দিনের বেলায় নতুন code release করতে চায়, কিন্তু নতুন feature-টি customer-দের দেখাতে চায় পরের কোনো তারিখে, ধীরে ধীরে, আর error বাড়লে যেন নিজে থেকেই rollback হয়।

কোন service সবচেয়ে ভালো (BEST) মানায়?

- A. একটি feature flag ও একটি deployment strategy-সহ AWS AppConfig
- B. Function-এর একটি environment variable
- C. Schedule করা build-সহ AWS CodeBuild
- D. Version রাখা একটি settings file-সহ Amazon S3

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** AppConfig নতুন মান ধাপে ধাপে ছড়ায়, আর CloudWatch alarm বাজলে ফিরে যায়। Variable বদলানো (B) মানে সবার জন্য একসঙ্গে একটি deployment। C code release করে, feature নয়। D-তে ধীরে ধীরে বদলানো আর rollback আপনাকে নিজে লিখতে হতো।

</details>
