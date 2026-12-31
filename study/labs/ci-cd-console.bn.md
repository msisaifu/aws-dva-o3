# AWS console-এ CI/CD ল্যাব

**Domains:** Testing and Deployment, Development with AWS Services, Troubleshooting and Optimization

এটি CI/CD ল্যাবের console সংস্করণ। আপনি একটি pipeline বানাবেন, যা একটি function test করে, আপনার অনুমোদনের জন্য অপেক্ষা করে, আর নতুন version প্রথমে দেয় মাত্র কয়েকজন গ্রাহককে। তারপর এমন একটি ভুল release করবেন যা কোনো test ধরতে পারে না, আর দেখবেন একটি alarm কীভাবে পুরোনো version ফিরিয়ে আনে। আপনার লাগবে শুধু একটি browser, আর গুরুত্বপূর্ণ পর্দাগুলোর আসল screenshot দেওয়া আছে। **প্রতিটি লেভেল শুরু হয় তত্ত্ব দিয়ে, তারপর সেটি হাতে-কলমে করবেন।** সব code **Python ও Node.js**-এ আছে।

```flow
**লেভেল 1 থেকে 2:** version, একটি alias, আর হাতে করা একটি canary
**লেভেল 3:** CodeBuild আপনার test চালায়
**লেভেল 4:** অনুমোদন সহ একটি pipeline
**লেভেল 5 থেকে 6:** একটি ভালো release, আর একটি যাকে alarm থামায়
**লেভেল 7:** ফেরার পথ
```

লেভেলগুলোর নম্বর ও বিষয় [CLI সংস্করণের](ci-cd.bn.html) মতোই। দুটিই করলে ভালো অনুশীলন হয়, তবে একটি পরিষ্কার করে অন্যটি শুরু করুন, কারণ দুটিতে একই নাম ব্যবহার করা হয়েছে। প্রতিটি লেভেলের শেষে একটি checklist আছে, তাই সেখানে সহজেই থামতে পারেন।

## Objectives

- [ ] Alias থাকলে release ও rollback কেন দ্রুত হয়, বোঝানো
- [ ] একটি `buildspec.yml` লেখা, আর কোন phase ব্যর্থ হয়েছে খুঁজে বের করা
- [ ] CodePipeline-এ source, build, অনুমোদন ও deployment জোড়া দেওয়া
- [ ] Alarm-কে সুরক্ষা-জাল রেখে traffic-এর ছোট একটি অংশে release করা
- [ ] আগের একটি release ফিরিয়ে আনা
- [ ] All-at-once, canary, linear, rolling ও blue/green-এর মধ্যে বেছে নেওয়া

## লেভেল 0: প্রস্তুতি

### যা যা লাগবে

- শেখার জন্য আলাদা একটি AWS account। যে account-এ আসল system চলে, সেটি কখনো নয়।
- এমন একটি IAM identity, যা Lambda, IAM role, S3, CodeBuild, CodePipeline, CloudWatch ও log পরিচালনা করতে পারে, আর CloudShell ব্যবহার করতে পারে। Root user ব্যবহার করবেন না।
- একটি web browser। কিছু install করতে হয় না। Console-এর ভেতরের terminal, CloudShell-এ দরকারি tool আগে থেকেই আছে।

Lambda নতুন লাগছে? আগে [Lambda console ল্যাব](lambda-console.bn.html) করুন।

> যেকোনো code block-এর ওপরের ট্যাব থেকে **আপনার ভাষা বেছে নিন**: Python বা Node.js। শেষ পর্যন্ত সেটিই রাখুন।

> **খরচ:** প্রতি মাসে প্রথম 100 build minute আর pipeline action-এর প্রথম 100 minute বিনামূল্যে। এই ল্যাবে তার প্রায় অর্ধেক লাগে। এরপর এক minute-এর দাম এক US cent-এরও কম। অনুমোদনের জন্য অপেক্ষা বিনামূল্যে। Alarm-এর খরচ পুরো মাসে প্রায় US$0.10 হতো, আর সেটি আপনি আজই মুছে ফেলবেন।

### ধাপ 0.1: Region বেছে নিন

1. AWS console-এ sign in করুন, ওপরে ডান দিকের Region menu খুলে **Asia Pacific (Singapore)**, `ap-southeast-1` বেছে নিন।

Screenshot-গুলো 2026 সালের ডিসেম্বরে নেওয়া। AWS প্রায়ই console বদলায়, তাই কোনো বোতাম অন্য জায়গায় থাকতে পারে। ছবি ও লেখায় `111122223333` মানে আপনার account number। **এর জায়গায় নিজেরটি বসান।**

### ধাপ 0.2: Version সহ একটি bucket

কোম্পানিতে আপনার code থাকত GitHub বা GitLab-এ। এই ল্যাবে S3-এর একটি zip file সেই repository-র কাজ করে।

1. **S3**-এ Singapore-এ একটি bucket তৈরি করুন। নাম শুরু হবে `dva-lab-code-` দিয়ে, তারপর কয়েকটি এলোমেলো অক্ষর।
2. **Bucket Versioning**-এ **Enable** বেছে নিন। Pipeline-এর এটি লাগে, কারণ সে ঠিক কোন upload নিয়ে কাজ করছে তা জানা চাই।

### ধাপ 0.3: Function, তার test ও তার build

Function-টি একটি দাম হিসাব করে। AU$100 বা তার বেশি order-এ 10% ছাড়।

1. পাতার ওপরের icon দিয়ে **CloudShell** খুলুন। `YOUR-BUCKET`-এর জায়গায় নিজের নাম বসিয়ে এই block-টি paste করুন। কয়েক লাইন paste করা নিয়ে CloudShell জিজ্ঞেস করলে **Paste** চাপুন:

```bash
mkdir -p ~/dva-cicd-lab
cd ~/dva-cicd-lab
echo 'export BUCKET=YOUR-BUCKET' > lab.env
```

2. এই block-টি paste করুন। এটি code, তার test, আর দুটি ছোট script লেখে:

::: python
```bash
cd ~/dva-cicd-lab
cat > lambda_function.py <<'EOF'
import os

PERCENT = 10


def lambda_handler(event, context):
    cents = event["cents"]
    if cents >= 10000:
        cents -= cents * PERCENT // 100
    return {"version": os.environ.get("AWS_LAMBDA_FUNCTION_VERSION"), "cents": cents}
EOF
cat > test_price.py <<'EOF'
import unittest

from lambda_function import lambda_handler


class PriceTest(unittest.TestCase):
    def test_small_order(self):
        self.assertEqual(lambda_handler({"cents": 9999}, None)["cents"], 9999)

    def test_big_order(self):
        self.assertEqual(lambda_handler({"cents": 10000}, None)["cents"], 9000)
EOF
cat > test.sh <<'EOF'
#!/bin/bash
set -e
python3 -m unittest
EOF
cat > build.sh <<'EOF'
#!/bin/bash
set -e
rm -rf dist
mkdir dist
cp lambda_function.py dist/
EOF
chmod +x test.sh build.sh
```

Test ও build চালান:

```bash
./test.sh && ./build.sh && ls dist
```
:::

::: node
```bash
cd ~/dva-cicd-lab
cat > index.mjs <<'EOF'
const PERCENT = 10;

export const handler = async ({ cents }) => {
  const off = cents >= 10000 ? Math.floor((cents * PERCENT) / 100) : 0;
  return { version: process.env.AWS_LAMBDA_FUNCTION_VERSION, cents: cents - off };
};
EOF
cat > price.test.mjs <<'EOF'
import assert from "node:assert/strict";
import { test } from "node:test";
import { handler } from "./index.mjs";

test("a small order", async () => {
  assert.equal((await handler({ cents: 9999 })).cents, 9999);
});

test("a big order", async () => {
  assert.equal((await handler({ cents: 10000 })).cents, 9000);
});
EOF
cat > test.sh <<'EOF'
#!/bin/bash
set -e
node --test
EOF
cat > build.sh <<'EOF'
#!/bin/bash
set -e
rm -rf dist
mkdir dist
cp index.mjs dist/
EOF
chmod +x test.sh build.sh
```

Test ও build চালান:

```bash
./test.sh && ./build.sh && ls dist
```
:::

- [ ] Test পাস করে, আর `dist`-এ function আছে

## লেভেল 1: Version ও একটি alias

**লক্ষ্য:** যারা function call করে, তাদের এমন একটি ঠিকানা দেওয়া যা কখনো বদলায় না।

### তত্ত্ব: এক function-এর তিনটি নাম

- **Version** হলো code ও setting-এর একটি ছবি। এটি আর কখনো বদলায় না।
- **`$LATEST`** একমাত্র জায়গা, যেখানে আপনি বদলাতে পারেন।
- **Alias** হলো একটি নাম, যা একটি version-কে দেখায়। যারা call করে, তারা `dva-lab-price:live` ব্যবহার করে, আর পেছনে কোন version আছে তা টেরই পায় না।

তাই release মানে: একটি version publish করা, আর alias-কে সেদিকে ঘোরানো। Rollback মানে: alias-কে আবার আগের দিকে ঘোরানো।

### ধাপ 1.1: Function তৈরি করুন

1. **IAM**-এ **AWS service**, **Lambda**-র জন্য একটি role তৈরি করুন। `AWSLambdaBasicExecutionRole` যোগ করে নাম দিন `dva-lab-price-role`।

::: python
2. **Lambda**-য় `dva-lab-price` function তৈরি করুন। Runtime **Python 3.13**, architecture **arm64**। **Custom execution role** চালু করে `dva-lab-price-role` বেছে নিন।
3. `lambda_function.py`-এর code বদলে এটি বসান, তারপর **Deploy** চাপুন:

```python
import os

PERCENT = 10


def lambda_handler(event, context):
    cents = event["cents"]
    if cents >= 10000:
        cents -= cents * PERCENT // 100
    return {"version": os.environ.get("AWS_LAMBDA_FUNCTION_VERSION"), "cents": cents}
```
:::

::: node
2. **Lambda**-য় `dva-lab-price` function তৈরি করুন। Runtime **Node.js 24.x**, architecture **arm64**। **Custom execution role** চালু করে `dva-lab-price-role` বেছে নিন।
3. `index.mjs`-এর code বদলে এটি বসান, তারপর **Deploy** চাপুন:

```javascript
const PERCENT = 10;

export const handler = async ({ cents }) => {
  const off = cents >= 10000 ? Math.floor((cents * PERCENT) / 100) : 0;
  return { version: process.env.AWS_LAMBDA_FUNCTION_VERSION, cents: cents - off };
};
```
:::

### ধাপ 1.2: Publish করুন, আর একটি নাম দিন

1. **Versions** tab খুলুন। **Publish new version** চেপে publish করুন। আপনি version `1` পাবেন।
2. Function-এ ফিরে **Aliases** tab খুলুন। **Create alias** চাপুন। নাম দিন `live`, আর version `1` বেছে নিন।

- [ ] `live` alias version 1-কে দেখায়

> **পরীক্ষার সূত্র:** client-রা যেন একটি **alias**-এর ARN call করে। তাহলে নতুন version এলে কোনো client-এ কিছু বদলাতে হয় না।

## লেভেল 2: হাতে করা একটি canary

**লক্ষ্য:** নতুন version-কে traffic-এর শুধু ছোট একটি অংশ দেওয়া।

### তত্ত্ব: Weight

একটি alias সর্বোচ্চ **দুটি** version-এর মধ্যে traffic ভাগ করতে পারে। প্রতিটি শতাংশে একটি **weight** পায়। প্রতিটি request আলাদাভাবে দৈবক্রমে ঠিক হয়, তাই 40টি request-এর 25% মানে প্রায় 10টি, ঠিক 10টি নয়।

দুটি version-ই publish করা হতে হবে। `$LATEST` চলে না, কারণ সেটি যেকোনো মুহূর্তে বদলে যেতে পারে।

### ধাপ 2.1: কয়েকজন গ্রাহক

এই script আপনার গ্রাহকদের ভূমিকা নেয়, আর কে উত্তর দিয়েছে তা গোনে। CloudShell-এ paste করুন:

```bash
cd ~/dva-cicd-lab
cat > traffic.sh <<'EOF'
#!/bin/bash
seq "$1" | xargs -P 5 -I{} aws lambda invoke --function-name dva-lab-price:live \
  --payload '{"cents": 20000}' --cli-binary-format raw-in-base64-out \
  --query '[ExecutedVersion, FunctionError]' --output text /dev/null | sort | uniq -c
EOF
chmod +x traffic.sh
```

10টি request পাঠান:

```bash
./traffic.sh 10
```

Column-গুলো হলো উত্তরের সংখ্যা, version ও error। `None` মানে সুখবর।

### ধাপ 2.2: Traffic-এর চার ভাগের এক ভাগ

1. Function-এ **Configuration**, **General configuration** খুলে memory `512` MB করুন।
2. নতুন একটি version publish করুন। এর নম্বর `2`।
3. **Aliases** tab খুলুন, `live` বেছে নিয়ে **Edit** চাপুন। Version 1 রাখুন। **Weighted alias** খুলে বাড়তি version হিসেবে `2` বাছুন, weight `25` লিখুন, আর save করুন।
4. CloudShell-এ চালান:

```bash
cd ~/dva-cicd-lab && ./traffic.sh 40
```

আমরা চালানোর সময় version 1 উত্তর দিয়েছে 30 বার, আর version 2 দিয়েছে 10 বার।

### ধাপ 2.3: সব version 2-কে

1. Alias আবার edit করুন। মূল version হিসেবে `2` বাছুন, বাড়তি version সরিয়ে দিন, আর save করুন।
2. `./traffic.sh 10` চালান। শুধু version 2 উত্তর দেয়।

Rollback-ও হতো একই click, শুধু version 1 দিয়ে। কিছু build বা upload হয় না, তাই এক সেকেন্ডেই হয়ে যায়। এ কারণেই Lambda-র সব deployment tool alias দিয়ে কাজ করে।

- [ ] কিছু সময়ের জন্য দুটি version উত্তর দিয়েছে
- [ ] Rollback কী হতো, বলতে পারেন

> **পরীক্ষার সূত্র:** "সবচেয়ে কম পরিশ্রমে 10% request নতুন version-এ পাঠাতে হবে", এর মানে **weighted alias**।

## লেভেল 3: CodeBuild আপনার test চালায়

**লক্ষ্য:** আপনার code ভালো কি না, একটি পরিষ্কার computer-কে ঠিক করতে দেওয়া।

### তত্ত্ব: Phase ও artifact

**CodeBuild** প্রতিটি build-এর জন্য নতুন একটি container চালু করে, আপনার command চালায়, তারপর container ফেলে দেয়। Command-গুলো থাকে **`buildspec.yml`** file-এ, আপনার source-এর root-এ:

- `install`-এর **`runtime-versions`** ভাষার version ঠিক করে।
- এখানে test হয় **`pre_build`**-এ। এটি ব্যর্থ হলে `build` শুরুই হয় না।
- **`artifacts`** বলে শেষে কী থাকবে: `dist`-এর ভেতরের file-গুলো, folder-টি ছাড়া।

| এই phase ব্যর্থ হলে | এরপর কী হয় |
| --- | --- |
| `install` বা `pre_build` | Build শেষ হয়ে যায় |
| `build` | **`post_build` তবুও চলে** |

তাই `CODEBUILD_BUILD_SUCCEEDING` variable না দেখে `post_build`-এ কিছু publish করবেন না, বা `on-failure: ABORT` দিন।

### ধাপ 3.1: Recipe, আর একটি upload

এই block CloudShell-এ paste করুন। এটি recipe লেখে, আর source upload করার একটি script লেখে:

::: python
```bash
cd ~/dva-cicd-lab
cat > buildspec.yml <<'EOF'
version: 0.2
phases:
  install:
    runtime-versions:
      python: 3.13
  pre_build:
    commands:
      - ./test.sh
  build:
    commands:
      - ./build.sh
artifacts:
  base-directory: dist
  files:
    - "**/*"
EOF
cat > upload.sh <<'EOF'
#!/bin/bash
. ./lab.env
rm -f app.zip
zip -q app.zip buildspec.yml test.sh build.sh lambda_function.py test_price.py
aws s3 cp app.zip "s3://$BUCKET/app.zip"
EOF
chmod +x upload.sh
```

Source upload করুন:

```bash
./upload.sh
```
:::

::: node
```bash
cd ~/dva-cicd-lab
cat > buildspec.yml <<'EOF'
version: 0.2
phases:
  install:
    runtime-versions:
      nodejs: 24
  pre_build:
    commands:
      - ./test.sh
  build:
    commands:
      - ./build.sh
artifacts:
  base-directory: dist
  files:
    - "**/*"
EOF
cat > upload.sh <<'EOF'
#!/bin/bash
. ./lab.env
rm -f app.zip
zip -q app.zip buildspec.yml test.sh build.sh index.mjs price.test.mjs
aws s3 cp app.zip "s3://$BUCKET/app.zip"
EOF
chmod +x upload.sh
```

Source upload করুন:

```bash
./upload.sh
```
:::

### ধাপ 3.2: Build-এর জন্য একটি role

Build শুধু নিজের log লিখতে আর আপনার ল্যাবের bucket ব্যবহার করতে পারবে, আর কিছু নয়।

1. IAM-এ **AWS service**, **CodeBuild**-এর জন্য একটি role তৈরি করুন। কোনো policy যোগ করবেন না, নাম দিন `dva-lab-build-role`।
2. `build` নামে এই inline policy যোগ করুন। Account number বদলান:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "logs:CreateLogGroup",
        "logs:CreateLogStream",
        "logs:PutLogEvents"
      ],
      "Resource": "arn:aws:logs:ap-southeast-1:111122223333:log-group:/aws/codebuild/dva-lab-price*"
    },
    {
      "Effect": "Allow",
      "Action": [
        "s3:GetObject",
        "s3:GetObjectVersion",
        "s3:PutObject"
      ],
      "Resource": "arn:aws:s3:::dva-lab-code-*/*"
    },
    {
      "Effect": "Allow",
      "Action": [
        "s3:GetBucketAcl",
        "s3:GetBucketLocation"
      ],
      "Resource": "arn:aws:s3:::dva-lab-code-*"
    }
  ]
}
```

### ধাপ 3.3: Project

1. **CodeBuild** খুলে **Create build project** চাপুন। নাম দিন `dva-lab-price`।
2. **Source:** **Amazon S3**, আপনার bucket, আর object key `app.zip` বেছে নিন।
3. **Environment:** compute হিসেবে **EC2** বেছে নিন। প্রথম option, Lambda MicroVM, নতুন, কিন্তু পরীক্ষায় এটি নিয়েই প্রশ্ন আসে। **On-demand**, **Managed image**, **Container** ও **Amazon Linux** রাখুন।
4. Image হিসেবে `aws/codebuild/amazonlinux-aarch64-standard:4.0` বেছে নিন। এতে ARM processor আছে, আপনার function-এর মতোই।
5. **Service role:** **Existing service role**, তারপর `dva-lab-build-role` বেছে নিন। CodeBuild-কে এই role বদলাতে দেওয়ার কোনো ঘর থাকলে তার টিক তুলে দিন।
6. **Buildspec:** **Use a buildspec file** বেছে নিন। নামের ঘর খালি রাখুন।
7. **Artifacts:** আপাতত **No artifacts** রাখুন, আর project তৈরি করুন।

### ধাপ 3.4: প্রথম build

1. **Start build** চাপুন।
2. Status **Succeeded** হওয়া পর্যন্ত অপেক্ষা করুন, তারপর **Phase details** tab খুলুন।

![প্রতিটি phase-এর নিজের ফল আছে। Build ব্যর্থ হলে আগে এখানে দেখুন।](images/ci-cd/phases.webp)

3. **Build logs** tab খুলে আপনার test-এর ফল খুঁজুন।

আপনার জন্য নতুন একটি computer চালু হয়েছিল, আর সেটি এর মধ্যেই চলে গেছে।

- [ ] সব phase-এ **Succeeded** লেখা

> **পরীক্ষার সূত্র:** file-এর নাম **`buildspec.yml`**, আর এটি source-এর root-এ থাকে। Build অন্য কোনো AWS service-এ পৌঁছাতে না পারলে permission দিতে হয় **project**-এর service role-এ।

## লেভেল 4: অনুমোদন সহ একটি pipeline

**লক্ষ্য:** একটি upload, আর বাকি সব ক্রম মেনে নিজেই ঘটে।

### তত্ত্ব: Stage ও artifact

**CodePipeline** ধাপগুলোকে জোড়া দেয়। একটি pipeline-এ থাকে **stage**, আর একটি stage-এ থাকে **action**। Action-গুলো একে অন্যকে file দেয় **artifact** হিসেবে, একটি bucket-এর মাধ্যমে:

```flow
**Source:** `app.zip` নেয়, আর source এগিয়ে দেয়
**Build:** test করে, আর একটি package এগিয়ে দেয়
**Approve:** একজন মানুষের জন্য অপেক্ষা করে, সর্বোচ্চ 7 দিন
**Deploy:** ঠিক **এই package**-টিই ব্যবহার করে
```

কিছুই দুবার build হয় না। তাই যা test হয়েছে, ঠিক তা-ই deploy হয়।

Deployment-টি একটি **canary**: 5 মিনিট ধরে 20% request, তারপর বাকিটা। এর মধ্যে alarm বাজলে সবকিছু আগের জায়গায় ফিরে যায়।

### ধাপ 4.1: সুরক্ষা-জাল

1. **CloudWatch**-এ **All alarms** খুলুন, **Create alarm**, তারপর **Select metric** চাপুন।
2. **Lambda**, তারপর **By Resource** বেছে নিন। যে line-এ resource `dva-lab-price:live` আর metric **Errors**, সেটি খুঁজে বেছে নিন।
3. Statistic **Sum** আর period **1 minute** করুন। শর্ত: `1`-এর চেয়ে **Greater/Equal**।
4. **Additional configuration**-এ **Treat missing data as good** বেছে নিন।
5. Notification সরিয়ে দিন, alarm-এর নাম দিন `dva-lab-price-errors`, আর তৈরি করুন।

এটি শুধু alias দিয়ে আসা error গোনে, অর্থাৎ শুধু সেগুলো যা গ্রাহকরা দেখেন। এক মিনিটে একটি error-ই যথেষ্ট। ল্যাবের জন্য এটি ঠিক আছে, কিন্তু বড় system-এর জন্য বেশি স্পর্শকাতর।

### ধাপ 4.2: Pipeline-এর জন্য একটি role

1. IAM-এ একটি role তৈরি করুন। **Custom trust policy** বেছে নিয়ে এটি paste করুন:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": { "Service": "codepipeline.amazonaws.com" },
      "Action": "sts:AssumeRole"
    }
  ]
}
```

2. কোনো policy যোগ করবেন না, role-এর নাম দিন `dva-lab-pipeline-role`।
3. `pipeline` নামে এই inline policy যোগ করুন। সব জায়গায় account number বদলান:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "s3:GetObject",
        "s3:GetObjectVersion",
        "s3:GetObjectTagging",
        "s3:GetObjectVersionTagging",
        "s3:PutObject",
        "s3:PutObjectAcl"
      ],
      "Resource": "arn:aws:s3:::dva-lab-code-*/*"
    },
    {
      "Effect": "Allow",
      "Action": [
        "s3:GetBucketVersioning",
        "s3:GetBucketAcl",
        "s3:GetBucketLocation"
      ],
      "Resource": "arn:aws:s3:::dva-lab-code-*"
    },
    {
      "Effect": "Allow",
      "Action": [
        "codebuild:StartBuild",
        "codebuild:BatchGetBuilds"
      ],
      "Resource": "arn:aws:codebuild:ap-southeast-1:111122223333:project/dva-lab-price*"
    },
    {
      "Effect": "Allow",
      "Action": [
        "lambda:GetAlias",
        "lambda:GetFunctionConfiguration",
        "lambda:GetProvisionedConcurrencyConfig",
        "lambda:PublishVersion",
        "lambda:UpdateAlias",
        "lambda:UpdateFunctionCode"
      ],
      "Resource": "arn:aws:lambda:ap-southeast-1:111122223333:function:dva-lab-price*"
    },
    {
      "Effect": "Allow",
      "Action": "cloudwatch:DescribeAlarms",
      "Resource": "arn:aws:cloudwatch:ap-southeast-1:111122223333:alarm:*"
    },
    {
      "Effect": "Allow",
      "Action": [
        "logs:CreateLogGroup",
        "logs:CreateLogStream",
        "logs:PutLogEvents"
      ],
      "Resource": "arn:aws:logs:ap-southeast-1:111122223333:log-group:/*/codepipeline/dva-lab-price*"
    }
  ]
}
```

### ধাপ 4.3: Pipeline

1. **CodePipeline** খুলে **Create pipeline** চাপুন। **Build custom pipeline** বেছে নিন।
2. **Settings:** নাম দিন `dva-lab-price`। Mode **Queued** রাখুন। **Existing service role**, তারপর `dva-lab-pipeline-role` বেছে নিন।
3. **Advanced settings** খুলুন। **Custom location** বেছে নিয়ে আপনার ল্যাবের bucket দিন। নইলে CodePipeline আরও একটি bucket তৈরি করে।
4. **Source:** **Amazon S3**, আপনার bucket, আর key `app.zip` বেছে নিন। **Create EventBridge rule**-এর টিক তুলে দিন, কারণ প্রতিটি run আপনি নিজে শুরু করবেন। আসল system-এ এটি চালু রাখুন: তখন প্রতিটি upload-এ pipeline নিজেই শুরু হয়।
5. প্রতিটি পাতায় **automatic retry** ও **automatic rollback**-এর টিক তুলে দিন। ব্যর্থতাগুলো আপনি নিজে দেখতে চান।
6. **Build:** **Other build providers**, **AWS CodeBuild**, আর `dva-lab-price` project বেছে নিন। Test stage বাদ দিন।
7. **Deploy:** **AWS Lambda** বেছে নিন। Input artifact হিসেবে **BuildArtifact** দিন, আর **SourceArtifact** সরিয়ে দিন। `dva-lab-price` function ও `live` alias বেছে নিন।
8. Strategy হিসেবে **Canary deployment** বেছে নিন, `20` percent ও `5` minutes। `dva-lab-price-errors` alarm যোগ করুন।

![Canary: 5 মিনিট ধরে 20% traffic, আর alarm নজর রাখে।](images/ci-cd/strategy.webp)

9. সবকিছু মিলিয়ে দেখে pipeline তৈরি করুন। এটি সঙ্গে সঙ্গেই শুরু হয়।

### ধাপ 4.4: প্রথম run দেখুন

1. **Deploy** চলার সময় Lambda-য় function খুলে **Aliases** tab দেখুন:

![Canary চলার সময় alias traffic ভাগ করে। এই weight আপনি নয়, pipeline বসিয়েছে।](images/ci-cd/canary.webp)

2. 5 মিনিট পর run সফল হয়, আর সব request নতুন version-এ যায়।

ছবিটি পরের একটি run-এর, তাই আপনার version-এর নম্বর এর চেয়ে ছোট।

### ধাপ 4.5: অনুমোদন যোগ করুন

1. Pipeline-এ **Edit** চাপুন। **Build** ও **Deploy**-এর মাঝখানে **Add stage** চেপে নাম দিন `Approve`।
2. এই stage-এ **Add action group** চাপুন। Action-এর নাম দিন `Approve`, আর provider হিসেবে **Manual approval** বেছে নিন। দুবার **Done**, তারপর **Save** চাপুন।

- [ ] Pipeline-এ চারটি stage আছে, আর `Deploy`-এর আগে `Approve`

> **পরীক্ষার সূত্র:** "release-এর আগে একজন manager-এর সম্মতি লাগবে", এর মানে **manual approval action**। এটি SNS দিয়ে message পাঠাতে পারে। যিনি অনুমোদন দেন, তাঁর `codepipeline:PutApprovalResult` লাগে।

## লেভেল 5: দুটি release

**লক্ষ্য:** pipeline-কে মানা করতে দেখা, তারপর পৌঁছে দিতে দেখা।

### তত্ত্ব: Pipeline আপনাকে কী থেকে বাঁচায়

Test কাজে লাগে শুধু তখনই, যখন কেউ তাকে পাশ কাটাতে পারে না। এই pipeline-এ গ্রাহকের কাছে যাওয়ার একমাত্র পথ build-এর ভেতর দিয়ে। Test ব্যর্থ হলে run সেখানেই থামে। কারও কাছে অনুমোদন চাওয়া হয় না, আর গ্রাহকরা পুরোনো version-ই পান।

### ধাপ 5.1: একটি test মানা করে

ছাড় বেড়ে 20% হচ্ছে। আপনি code বদলালেন, আর test-এর কথা ভুলে গেলেন:

::: python
```bash
cd ~/dva-cicd-lab
sed -i 's/PERCENT = 10/PERCENT = 20/' lambda_function.py
```

Source upload করুন:

```bash
./upload.sh
```
:::

::: node
```bash
cd ~/dva-cicd-lab
sed -i 's/PERCENT = 10/PERCENT = 20/' index.mjs
```

Source upload করুন:

```bash
./upload.sh
```
:::

1. Pipeline-এ **Release change** চাপুন, আর নিশ্চিত করুন।
2. **Build** ব্যর্থ হয়। Build-এর link খুলে **Phase details** দেখুন: এটি `PRE_BUILD`-এ ব্যর্থ হয়েছে।
3. `./traffic.sh 5` চালান। গ্রাহকরা এখনো পুরোনো version পাচ্ছেন।

### ধাপ 5.2: Test ঠিক করুন

::: python
Test যে দাম আশা করে, তা বদলান:

```bash
cd ~/dva-cicd-lab
sed -i 's/9000/8000/' test_price.py
```

Source upload করুন:

```bash
./upload.sh
```
:::

::: node
Test যে দাম আশা করে, তা বদলান:

```bash
cd ~/dva-cicd-lab
sed -i 's/9000/8000/' price.test.mjs
```

Source upload করুন:

```bash
./upload.sh
```
:::

1. আবার **Release change** চাপুন। এবার pipeline থামে **Approve**-এ।

![Test হয়েছে, package-ও তৈরি। এখন pipeline একজন মানুষের জন্য অপেক্ষা করছে।](images/ci-cd/waiting.webp)

2. **Approve** action-টি চাপুন। জানালায় **Approve** বেছে নিন, একটি comment লিখুন, আর submit করুন। কোম্পানিতে কেউ আগে একটি test system দেখে নিতেন।
3. **Deploy** শুরু হলে প্রায় 20 সেকেন্ড অপেক্ষা করে গ্রাহক পাঠান:

```bash
cd ~/dva-cicd-lab && ./traffic.sh 40
```

প্রায় পাঁচ ভাগের এক ভাগ উত্তর আসে নতুন version থেকে।

4. 5 মিনিট পর `./traffic.sh 10` চালান। সবকিছু এখন নতুন version-এর হাতে।
5. Pipeline-এর **Executions** tab খুলে এই run-এর ID-র প্রথম কয়েকটি অক্ষর লিখে রাখুন। এটি আপনার শেষ ভালো release, লেভেল 7-এ লাগবে।

- [ ] একটি ভুল release অনুমোদনের আগেই থেমেছে
- [ ] Canary নিজের চোখে দেখেছেন

> **পরীক্ষার সূত্র:** network error-এর মতো দুর্ঘটনায় কোনো run ব্যর্থ হলে নতুন release লাগে না। **Retry stage** চাপুন।

## লেভেল 6: যে ভুল কোনো test ধরে না

**লক্ষ্য:** alarm-কে দিয়ে নিজেকে বাঁচানো।

### তত্ত্ব: শুধু test কেন যথেষ্ট নয়

Test শুধু সেই ভুলই ধরে, যার কথা কেউ আগে ভেবেছে। Canary অন্য ভুলও ধরে, কারণ আসল গ্রাহকরা নতুন version ব্যবহার করেন। তবে করেন মাত্র কয়েকজন, আর অল্প সময়ের জন্য।

Alarm-এর **traffic** লাগে। Request না এলে error-ও নেই, আর খারাপ version পার পেয়ে যায়। রাতে গ্রাহক কম থাকলে canary চলার সময় নিজের test request পাঠান।

### ধাপ 6.1: Coupon

Marketing একটি coupon চায়: `SUMMER` দিলে গ্রাহক AU$5 কম দেবেন। নতুন code ও তার test দ্রুত লেখা হলো। সব test-এই coupon পাঠানো হয়, কারণ পরিবর্তনটি তো coupon নিয়েই:

::: python
```bash
cd ~/dva-cicd-lab
cat > lambda_function.py <<'EOF'
import os

PERCENT = 20


def lambda_handler(event, context):
    cents = event["cents"]
    if cents >= 10000:
        cents -= cents * PERCENT // 100
    if event["coupon"].upper() == "SUMMER":
        cents -= 500
    return {"version": os.environ.get("AWS_LAMBDA_FUNCTION_VERSION"), "cents": cents}
EOF
cat > test_price.py <<'EOF'
import unittest

from lambda_function import lambda_handler


class PriceTest(unittest.TestCase):
    def test_coupon(self):
        order = {"cents": 9999, "coupon": "summer"}
        self.assertEqual(lambda_handler(order, None)["cents"], 9499)

    def test_other_coupon(self):
        order = {"cents": 10000, "coupon": "WINTER"}
        self.assertEqual(lambda_handler(order, None)["cents"], 8000)
EOF
```

Test চালান, আর পাস করলে source upload করুন:

```bash
./test.sh && ./upload.sh
```
:::

::: node
```bash
cd ~/dva-cicd-lab
cat > index.mjs <<'EOF'
const PERCENT = 20;

export const handler = async ({ cents, coupon }) => {
  const off = cents >= 10000 ? Math.floor((cents * PERCENT) / 100) : 0;
  const extra = coupon.toUpperCase() === "SUMMER" ? 500 : 0;
  return { version: process.env.AWS_LAMBDA_FUNCTION_VERSION, cents: cents - off - extra };
};
EOF
cat > price.test.mjs <<'EOF'
import assert from "node:assert/strict";
import { test } from "node:test";
import { handler } from "./index.mjs";

test("a coupon", async () => {
  assert.equal((await handler({ cents: 9999, coupon: "summer" })).cents, 9499);
});

test("another coupon", async () => {
  assert.equal((await handler({ cents: 10000, coupon: "WINTER" })).cents, 8000);
});
EOF
```

Test চালান, আর পাস করলে source upload করুন:

```bash
./test.sh && ./upload.sh
```
:::

ভুলটি দেখতে পাচ্ছেন? Test-গুলো পাচ্ছে না।

### ধাপ 6.2: Release করুন

1. **Release change** চাপুন, **Approve** পর্যন্ত অপেক্ষা করুন, আর অনুমোদন দিন।
2. **Deploy** শুরু হলে প্রায় 20 সেকেন্ড অপেক্ষা করে অনেক গ্রাহক পাঠান:

```bash
cd ~/dva-cicd-lab && ./traffic.sh 60
```

বেশির ভাগ গ্রাহকের coupon নেই, আর তাঁদের জন্য নতুন version crash করে। তার নম্বরের পাশে `Unhandled` দেখা যায়।

3. Pipeline-এ চোখ রাখুন। এক-দুই মিনিট পর **Deploy** ব্যর্থ হয়।

![Alarm deployment থামিয়ে দিয়েছে। সব request-এর উত্তর আবার পুরোনো version দেয়।](images/ci-cd/rolled-back.webp)

4. `./traffic.sh 20` চালান। আর কোনো error নেই, শুধু পুরোনো version উত্তর দেয়। Alias-ও দেখুন: তাতে কোনো weight নেই।

প্রায় পাঁচ ভাগের এক ভাগ গ্রাহক এক-দুই মিনিট সমস্যায় পড়েছেন। All-at-once release হলে কেউ খেয়াল না করা পর্যন্ত **সবাই** পড়তেন।

### ধাপ 6.3: ঠিক করুন

আগে বাদ পড়া test, তারপর code:

::: python
```bash
cd ~/dva-cicd-lab
cat >> test_price.py <<'EOF'

    def test_no_coupon(self):
        self.assertEqual(lambda_handler({"cents": 9999}, None)["cents"], 9999)
EOF
```

Test চালান:

```bash
./test.sh
```

Code ঠিক করুন:

```bash
sed -i 's/event\["coupon"\]/event.get("coupon", "")/' lambda_function.py
```

Test আবার চালান, আর পাস করলে source upload করুন:

```bash
./test.sh && ./upload.sh
```
:::

::: node
```bash
cd ~/dva-cicd-lab
cat >> price.test.mjs <<'EOF'

test("no coupon", async () => {
  assert.equal((await handler({ cents: 9999 })).cents, 9999);
});
EOF
```

Test চালান:

```bash
./test.sh
```

Code ঠিক করুন:

```bash
sed -i 's/cents, coupon }/cents, coupon = "" }/' index.mjs
```

Test আবার চালান, আর পাস করলে source upload করুন:

```bash
./test.sh && ./upload.sh
```
:::

প্রথমবার ব্যর্থ হয়: এখন একটি test ভুলটি চেনে। দ্বিতীয়বার পাস করে।

1. CloudWatch-এ alarm আবার **OK** হওয়া পর্যন্ত অপেক্ষা করুন। Alarm আগে থেকেই বাজতে থাকলে deployment সঙ্গে সঙ্গে ব্যর্থ হয়।
2. Release করুন, অনুমোদন দিন, আর canary চলার সময় 40 জন গ্রাহক পাঠান। এবার নতুন version টিকে যায়।

- [ ] আপনাকে ছাড়াই alarm পুরোনো version ফিরিয়ে এনেছে
- [ ] ভুলটির জন্য এখন একটি test আছে

> **পরীক্ষার সূত্র:** "error বাড়লে নিজে থেকেই rollback চাই", এর মানে **CloudWatch alarm** সহ একটি deployment।

## লেভেল 7: ফেরার পথ

**লক্ষ্য:** সুস্থ কিন্তু অনাকাঙ্ক্ষিত একটি release ফিরিয়ে নেওয়া।

### তত্ত্ব: ফেরার পথ ও strategy বেছে নিন

| পরিস্থিতি | ফেরার পথ |
| --- | --- |
| Canary চলার সময় error | Alarm নিজেই করে |
| সুস্থ, কিন্তু অনাকাঙ্ক্ষিত | Stage roll back করুন, বা alias-কে পুরোনো version-এ ঘোরান |
| Canary-র পরে নষ্ট হয়েছে | একই। নিজে থেকে চাইলে: একটি **On Success** condition, যা আরও কিছুক্ষণ একটি alarm দেখে |
| `Deploy` stage নিজেই ব্যর্থ হয় | নিজে থেকে: **Configure automatic rollback on stage failure** ঘরটি |
| Network error-এর মতো দুর্ঘটনায় একটি ধাপ ব্যর্থ | **Retry stage**, নতুন release ছাড়াই |

| Strategy | কী ঘটে | কোথায় |
| --- | --- | --- |
| **All at once** | সবকিছু এক মুহূর্তে বদলায় | Test system |
| **Canary** | ছোট একটি অংশ, অপেক্ষা, তারপর বাকিটা | Lambda, ECS |
| **Linear** | সমান ধাপ, যেমন প্রতি মিনিটে 10% | Lambda, ECS |
| **Rolling** | একবারে কয়েকটি server, জায়গায় রেখেই | EC2, ECS |
| **Blue/green** | পুরোনোটির পাশে নতুন version দাঁড়ায়, তারপর traffic ঘোরে | EC2, ECS। CodeDeploy তার Lambda deployment-কেও blue/green বলে |

### ধাপ 7.1: Roll back করুন

কোনো error নেই, কিন্তু coupon-এর ঘোষণা ছিল আগামী সপ্তাহে। কোনো alarm তা জানতে পারে না।

1. Pipeline-এ **Deploy** stage-এর ওপরে ডান দিকের তিরচিহ্ন চাপুন, যা rollback শুরু করে।
2. ধাপ 5.2-এর run বেছে নিয়ে rollback শুরু করুন।

![আপনি আগের একটি run বেছে নেন, আর stage তার package আবার deploy করে।](images/ci-cd/rollback.webp)

3. Canary শেষ হলে `./traffic.sh 10` চালান।

Pipeline **পুরোনো package** আবার deploy করেছে, নতুন build বা অনুমোদন ছাড়াই। Lambda-র version নম্বর শুধু বাড়ে, তাই পুরোনো code-এর নম্বর এখন নতুন।

### ধাপ 7.2: CodeDeploy কোথায় মানায়

**CodeDeploy** Lambda ও ECS-এ একইভাবে traffic সরায়। EC2-তে এটি server update করে: একটি একটি করে, অর্ধেক করে, বা সব একসঙ্গে। `DeploymentPreference` লিখলে SAM CodeDeploy ব্যবহার করে। Pipeline-এর setting-এর বদলে এর একটি file আছে। শুধু পড়ুন, চালাতে হবে না:

```yaml
version: 0.0
Resources:
  - price:
      Type: AWS::Lambda::Function
      Properties:
        Name: dva-lab-price
        Alias: live
        CurrentVersion: "4"
        TargetVersion: "5"
Hooks:
  - BeforeAllowTraffic: check-before
  - AfterAllowTraffic: check-after
```

- এটি AppSpec file। EC2-তে এর নাম অবশ্যই **`appspec.yml`**। একে `buildspec.yml`-এর সঙ্গে গুলিয়ে ফেলবেন না।
- **Hook** হলো এমন function, যা নতুন version test করে। `BeforeAllowTraffic` চলে গ্রাহক দেখার **আগে**, আর `AfterAllowTraffic` চলে traffic ঘোরার পরে। প্রথমটি থাকলে একজন গ্রাহককেও না ভুগিয়ে coupon-এর ভুল ধরা পড়ত।
- Strategy-র নাম হয় `CodeDeployDefault.LambdaCanary10Percent5Minutes`-এর মতো।
- EC2-তে hook হলো script, যেমন `ApplicationStop`, `BeforeInstall`, `ApplicationStart` ও `ValidateService`। `ApplicationStop` আসে **আগের** release থেকে।

- [ ] পুরোনো দাম ফিরে এসেছে, নতুন version নম্বর নিয়ে
- [ ] কোন file কোন service-এর, বলতে পারেন

> **পরীক্ষার সূত্র:** `buildspec.yml` CodeBuild-এর, `appspec.yml` CodeDeploy-এর।

## কোনো সমস্যা হলে

| যা দেখছেন | সম্ভাব্য কারণ | যা করবেন |
| --- | --- | --- |
| `YAML_FILE_ERROR` | `buildspec.yml` source-এর root-এ নেই | `unzip -l app.zip` দিয়ে `app.zip`-এর ভেতর দেখুন |
| `no matching artifact paths found` | `base-directory` বা `files` মেলে না | নিজে `./build.sh` চালিয়ে `dist`-এর ভেতর দেখুন |
| `./test.sh`-এর জন্য `Permission denied` | File-টি executable নয় | `chmod +x test.sh build.sh`, তারপর আবার upload করুন |
| Build-এ `AccessDenied` | **Build**-এর role-এ একটি permission নেই | Pipeline-এ নয়, `dva-lab-build-role`-এ যোগ করুন |
| `Deploy`-এ `AccessDenied` | **Pipeline**-এর role-এ permission নেই, বা account number ভুল | `dva-lab-pipeline-role`-এর policy দেখুন |
| Canary চলার সময় শুধু একটি version উত্তর দেয় | Canary এখনো শুরু হয়নি, বা শেষ হয়ে গেছে | **Aliases** tab-এ weight দেখুন |
| নতুন version উত্তর দেয় `Runtime.ImportModuleError` | `Deploy` package-এর বদলে source ব্যবহার করছে | Action edit করে **BuildArtifact** বেছে নিন |
| খারাপ version canary পার হয়ে গেছে | Traffic নেই, বা alarm ভুল metric দেখছে | Request পাঠান, আর alarm `dva-lab-price:live` দেখছে কি না মিলিয়ে নিন |
| Deployment সঙ্গে সঙ্গে ব্যর্থ হয় | Alarm আগে থেকেই `ALARM` অবস্থায় | `OK` হওয়া পর্যন্ত অপেক্ষা করুন |
| দুটি upload, কিন্তু release হলো একটি | **Superseded** mode অপেক্ষমাণ run-কে টপকে যায় | সব run পৌঁছানো দরকার হলে **Queued** ব্যবহার করুন |

## Clean up

শুধু এই ল্যাবের তৈরি জিনিস মুছুন। নিশ্চিত করার আগে প্রতিটি পাতায় নাম পড়ে নিন। কোনো লেভেল বাদ দিয়ে থাকলে এখানে তার জিনিসগুলোও বাদ দিন।

1. **Pipeline:** CodePipeline-এ `dva-lab-price` মুছুন।
2. **Build project:** CodeBuild-এ `dva-lab-price` মুছুন।
3. **Alarm:** CloudWatch-এ `dva-lab-price-errors` মুছুন।
4. **Function:** Lambda-য় `dva-lab-price` মুছুন। এর version ও alias সঙ্গেই চলে যায়।
5. **Log:** CloudWatch-এ `/aws/lambda/dva-lab-price` ও `/aws/codebuild/dva-lab-price` log group মুছুন। কোনোটির নাম `codepipeline/dva-lab-price` দিয়ে শেষ হলে সেটিও মুছুন।
6. **Bucket:** S3-তে আপনার `dva-lab-code-` bucket-এর জন্য **Empty**, তারপর **Delete** চাপুন। **Empty** পুরোনো version-গুলোও সরায়।
7. **Role:** IAM-এ `dva-lab-price-role`, `dva-lab-build-role` ও `dva-lab-pipeline-role` মুছুন।
8. **EventBridge rule:** ধাপ 4.3-এ rule চালু রেখে থাকলে EventBridge-এ সেটি মুছুন। এর নাম `codepipeline-` দিয়ে শুরু। IAM-এ তার role-ও মুছুন।
9. **File:** CloudShell-এ ল্যাবের folder মুছুন:

```bash
cd ~ && rm -rf ~/dva-cicd-lab
```

- [ ] ল্যাবের কোনো pipeline, project, function, alarm, role বা bucket আর নেই

## Flashcards

- Lambda alias কী? :: একটি নাম, যা একটি version-এর দিকে তাকিয়ে থাকে। Release বা rollback শুধু বদলায় এটি কোন দিকে তাকাবে।
- একটি alias কয়টি version-এর মধ্যে traffic ভাগ করতে পারে? :: দুটি, আর দুটিই publish করা হতে হবে।
- CodeBuild-এর phase-গুলো কোন ক্রমে চলে? :: `install`, `pre_build`, `build`, `post_build`
- `build` ব্যর্থ হলে `post_build` কি চলে? :: হ্যাঁ। `CODEBUILD_BUILD_SUCCEEDING` দেখুন, বা `on-failure: ABORT` দিন।
- Buildspec-এর `artifacts` কী বলে? :: Build কোন কোন file হস্তান্তর করবে
- Pipeline তার artifact কোথায় রাখে? :: একটি S3 bucket-এ, যার নাম artifact store
- Pipeline কীভাবে একজন মানুষের জন্য অপেক্ষা করে? :: Manual approval action দিয়ে, default-এ সর্বোচ্চ 7 দিন
- Canary deployment কী? :: আগে traffic-এর ছোট একটি অংশ, তারপর অপেক্ষা, তারপর বাকিটা একবারে
- Linear deployment কী? :: Traffic সমান বিরতিতে সমান ধাপে সরে।
- নতুন version খারাপ, deployment তা কীভাবে টের পায়? :: একটি CloudWatch alarm বাজে, আর traffic ফিরে যায়।
- `buildspec.yml` না `appspec.yml`? :: প্রথমটি CodeBuild-এর, দ্বিতীয়টি CodeDeploy-এর।
- `BeforeAllowTraffic` hook কীসের জন্য? :: গ্রাহকদের কাছে পৌঁছানোর আগেই নতুন version পরীক্ষা করতে
- একটি ধাপ দুর্ঘটনায় ব্যর্থ হয়েছে। এখন? :: `retry-stage-execution`, নতুন release ছাড়াই

## Sources

- [Lambda aliases with two versions](https://docs.aws.amazon.com/lambda/latest/dg/configuring-alias-routing.html)
- [buildspec reference](https://docs.aws.amazon.com/codebuild/latest/userguide/build-spec-ref.html)
- [How CodeBuild moves from phase to phase](https://docs.aws.amazon.com/codebuild/latest/userguide/view-build-details-phases.html)
- [Lambda deploy action](https://docs.aws.amazon.com/codepipeline/latest/userguide/action-reference-LambdaDeploy.html)
- [Approvals](https://docs.aws.amazon.com/codepipeline/latest/userguide/approvals-approve-or-reject.html)
- [Rolling back a stage](https://docs.aws.amazon.com/codepipeline/latest/userguide/stage-rollback.html)
- [Deployment configurations in CodeDeploy](https://docs.aws.amazon.com/codedeploy/latest/userguide/deployment-configurations.html)
- [AppSpec hooks](https://docs.aws.amazon.com/codedeploy/latest/userguide/reference-appspec-file-structure-hooks.html)

## Question 1

**Domain:** Testing and Deployment
**Topic:** Buildspec phases

একটি buildspec `build`-এ test চালায়, আর `post_build`-এ image-টি Amazon ECR-এ push করে। একদিন test ব্যর্থ হলো, তবু image push হয়ে গেল।

কারণ কী?

- A. Test ভুল Region-এ চলেছে
- B. ব্যর্থ `build`-এর পরেও `post_build` চলে
- C. Service role-এর permission বেশি
- D. Artifact store ভরে গিয়েছিল

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** `build` ব্যর্থ হলেও CodeBuild `post_build`-এ যায়। `CODEBUILD_BUILD_SUCCEEDING` দেখা, `on-failure: ABORT` দেওয়া, বা test `pre_build`-এ চালানো তা ঠেকায়। কোন phase চলবে, তা Region, permission বা artifact store ঠিক করে না।

</details>

## Question 2

**Domain:** Testing and Deployment
**Topic:** Canary

একটি team চায়, Lambda function-এর নতুন version 5 মিনিট ধরে 10% traffic পাক, তারপর সবটা। Error বাড়লে কারও কিছু না করেই পুরোনো version ফিরে আসতে হবে।

Team-টির কী ব্যবহার করা উচিত?

- A. All-at-once deployment ও একটি dashboard
- B. অন্য Region-এ দ্বিতীয় একটি function
- C. একটি CloudWatch alarm সহ canary deployment
- D. প্রতি মিনিটে 10% করে linear deployment

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Canary আগে ছোট একটি অংশ সরায়, অপেক্ষার পর বাকিটা, আর alarm rollback চালু করে। Linear deployment অনেকগুলো সমান ধাপে traffic সরায়। All at once সবাইকে একসঙ্গে প্রভাবিত করে, আর dashboard দেখার জন্য মানুষ লাগে। অন্য Region traffic ভাগ করে না।

</details>

## Question 3

**Domain:** Testing and Deployment
**Topic:** Aliases

Client-রা `live` alias দিয়ে একটি Lambda function call করে। একটি release-এর পর দেখা গেল version 8 ভুল। Version 7 ঠিক ছিল।

ফেরার সবচেয়ে দ্রুত (FASTEST) পথ কোনটি?

- A. `live` alias-কে version 7-এর দিকে ফেরানো
- B. পুরোনো code `$LATEST`-এ upload করা
- C. Version 8 মুছে ফেলা
- D. প্রতিটি client-কে version 7-এর ARN দেওয়া

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Alias-এর পরিবর্তন কয়েক মুহূর্তেই কাজ করে, আর কিছু build করতে হয় না। `$LATEST`-এ upload করলে alias কোন দিকে তাকায় তা বদলায় না। কোনো alias ব্যবহার করলে সেই version মোছা যায় না। সব client বদলানো ধীর, আর alias ঠিক এটিই এড়ায়।

</details>

## Question 4

**Domain:** Security
**Topic:** Roles in a pipeline

একটি pipeline-এর `Build` stage ব্যর্থ হলো। Build log-এ Parameter Store থেকে একটি parameter পড়ার জন্য `AccessDenied` লেখা। Developer নিজে parameter-টি পড়তে পারেন।

কোন identity-র permission দরকার?

- A. Developer-এর IAM user
- B. Pipeline-এর service role
- C. Lambda function-এর execution role
- D. CodeBuild project-এর service role

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Build-এর ভেতরের command চলে project-এর service role দিয়ে। Pipeline-এর role শুধু build শুরু করে। Execution role চলমান function-এর, আর build-এ developer-এর কোনো ভূমিকাই নেই।

</details>

## Question 5

**Domain:** Troubleshooting and Optimization
**Topic:** Canary without traffic

Function-এর error-এর ওপর alarm সহ একটি canary deployment রাত 3টায় চলল আর সফল হলো। সকাল 9টায় নতুন version-এর সব request ব্যর্থ হচ্ছে।

Alarm কাজে না আসার সবচেয়ে সম্ভাব্য (MOST likely) কারণ কী?

- A. Alarm রাতে কাজ করে না
- B. Canary চলার সময় প্রায় কোনো request ছিল না, তাই গোনার মতো error-ও ছিল না
- C. Canary সব সময় শুধু পুরোনো version-এ traffic পাঠায়
- D. Function-এর memory বেশি ছিল

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Request না থাকলে metric খালি থাকে, আর alarm চুপ থাকে। Canary চলার সময় test request, বা একটি `BeforeAllowTraffic` hook, ভুলটি ধরতে পারত। Canary নতুন version-এও traffic-এর একটি অংশ পাঠায়। Alarm-এর জন্য memory বা দিনের সময়ের কোনো গুরুত্ব নেই।

</details>
