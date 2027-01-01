# সপ্তাহ 1-এর প্রজেক্ট: আসল user-দের জন্য একটি photo service

**Domains:** Development with AWS Services, Security, Troubleshooting and Optimization

একটি ছোট company এমন একটি app চায়, যেখানে মানুষ ছুটির photo upload করবে। প্রথম version লিখতে এক বিকেল লাগে। তারপর আসল user আসে, সঙ্গে আসে বড় file, একই নামের file, বন্ধ হয়ে যাওয়া app আর কৌতূহলী প্রতিবেশী। আপনি একে একে প্রতিটি সমস্যার মুখে পড়বেন, আর AWS যে feature-টি ঠিক সেটির জন্য বানিয়েছে, তা দিয়ে সমাধান করবেন।

```flow
App: একটি upload link চায়
`link` function: একটি নতুন key-র জন্য link sign করে
**S3**: app থেকে সরাসরি photo নেয়
**SNS** topic: "একটি photo এসেছে"
`measure` function: pixel-এ মাপ | `label` function: ছবিতে কী আছে
**DynamoDB**: কোন photo কার
```

> **প্রজেক্ট যেভাবে করবেন:** প্রতিটি পর্বে একই চারটি অংশ আছে। **সহজভাবে বানান**, **কোথায় ভাঙে দেখুন**, **সমাধান**, **প্রমাণ দেখুন**। সমাধান পড়ার আগে মুখে বলুন, আপনি হলে কী করতেন।

## Objectives

- [ ] Presigned link দিয়ে app থেকে বড় file সরাসরি S3-তে upload করানো
- [ ] এমন object key বাছা, যা কখনো একটি আরেকটির সঙ্গে মিলে যায় না
- [ ] App নয়, S3 event থেকে কাজ শুরু করা
- [ ] SNS topic দিয়ে স্বাধীন কাজগুলো আলাদা করা
- [ ] Download link sign করার আগে file-টি কার, তা যাচাই করা
- [ ] Lifecycle rule দিয়ে storage-এর খরচ নিয়ন্ত্রণে রাখা

## পর্ব 0: প্রস্তুতি

### যা যা লাগবে

- শেখার জন্য ব্যবহার করেন এমন একটি AWS account, আসল system চলে এমন account কখনো নয়
- এমন একটি IAM identity, যা Lambda, S3, SNS, DynamoDB, IAM ও CloudWatch Logs manage করতে পারে। Root user ব্যবহার করবেন না।
- AWS CLI version 2, `zip`, `curl`, আর bash বা zsh চলে এমন একটি terminal। Windows-এ WSL ব্যবহার করুন।

Code **Node.js**-এ লেখা, আর সেটি AWS-এ চলে। তাই কোনো ধাপে না বললে আপনাকে Node.js install করতে হবে না।

### ধাপ 0.1: একটি folder তৈরি করুন

```bash
mkdir -p ~/dva-photos && cd ~/dva-photos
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

### ধাপ 0.3: একটি bucket ও কয়েকটি photo

Bucket-এর নাম `lab.env`-এ রাখুন। একই bucket-এর নাম দুজন AWS customer ব্যবহার করতে পারে না, তাই আপনারটিতে আপনার account number আছে:

```bash
echo 'export BUCKET=dva-lab-photos-${ACCOUNT_ID}' >> lab.env
source lab.env
```

Bucket তৈরি করুন। নতুন bucket private থাকে:

```bash
aws s3api create-bucket --bucket "$BUCKET" --query Location \
  --create-bucket-configuration "LocationConstraint=$AWS_REGION"
```

পরের script এমন একটি file বানায়, যার শুরুটা আসল PNG ছবির মতো। চওড়া, উচ্চতা আর MB-তে size আপনি বলে দেন। এটি `photo.sh` নামে সেভ করুন:

```bash
#!/bin/bash
perl -e 'print "\x89PNG\r\n\x1a\n", pack("N", 13), "IHDR", pack("NN", @ARGV[0, 1])' "$2" "$3" > "$1"
head -c "$(($4 * 1000000))" /dev/urandom >> "$1"
```

একটি ছোট আর একটি বড় photo বানান:

```bash
chmod +x photo.sh
./photo.sh small.png 640 480 1
./photo.sh large.png 6000 4000 8
```

> **খরচ:** আপনি এক ঘণ্টার জন্য কয়েক ডজন megabyte রাখবেন, আর কয়েকশো request পাঠাবেন। খরচ US$0.02-এর কম হওয়ার কথা। শেষে cleanup করুন।

## পর্ব 1: Photo-টি অনেক বড়

**লক্ষ্য:** নিজের code-এর ভেতর দিয়ে না পাঠিয়ে বড় file S3-তে রাখা।

### সহজভাবে বানান

App photo-টি একটি function-এ পাঠায়, আর function সেটি save করে।

এটি `upload.mjs` নামে সেভ করুন:

```javascript
import { PutObjectCommand, S3Client } from "@aws-sdk/client-s3";

const s3 = new S3Client({});

export const handler = async ({ name, data }) => {
  const Body = Buffer.from(data, "base64");
  await s3.send(new PutObjectCommand({ Bucket: process.env.BUCKET, Key: `photos/${name}`, Body }));
  return { saved: `photos/${name}`, bytes: Body.length };
};
```

এটি শুধু photo লিখতে পারবে, আর কিছু নয়:

```bash
cat > upload-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    { "Effect": "Allow", "Action": "s3:PutObject", "Resource": "arn:aws:s3:::${BUCKET}/photos/*" }
  ]
}
EOF
./role.sh upload
```

Function তৈরি করুন:

```bash
./deploy.sh upload "BUCKET=$BUCKET"
```

JSON-এ ছবি রাখা যায় না, তাই পরের script আগে file-টিকে Base64 text বানায়। এটি `send.sh` নামে সেভ করুন:

```bash
#!/bin/bash
printf '{"name": "%s", "data": "%s"}' "$1" "$(base64 < "$1" | tr -d '\n')" > request.json
ls -l request.json | awk '{print "request:", $5, "bytes"}'
./invoke.sh upload file://request.json
```

ছোট photo-টি পাঠান:

```bash
chmod +x send.sh
./send.sh small.png
```

এটি save হয়েছে। Request-এর size খেয়াল করুন: Base64-এর কারণে 1 MB file প্রায় এক-তৃতীয়াংশ বড় হয়ে যায়।

### কোথায় ভাঙে দেখুন

আধুনিক ফোনে তোলা একটি photo পাঠান:

```bash
./send.sh large.png
```

AWS এটি ফিরিয়ে দেয়, error **`RequestEntityTooLargeException`**। একটি synchronous Lambda call সর্বোচ্চ **6 MB** বহন করতে পারে, যাওয়া ও আসা দুদিকেই। API Gateway-রও সীমা আছে: 10 MB। Memory বা timeout বাড়ালে এটি বদলায় না।

সীমার নিচে থাকলেও এই design ভালো নয়। আপনি এমন function-এর টাকা দেন, যা শুধু কারও ধীর mobile connection-এর জন্য বসে থাকে।

### সমাধান: একটি presigned link

বড় file নেওয়ার জন্যই S3 তৈরি। তাই function এখন আর photo ছোঁয় না। সে শুধু **একটি link sign করে**, যা কয়েক মিনিটের জন্য একটি key-তে একটি upload-এর অনুমতি দেয়। App file-টি সোজা S3-তে পাঠায়।

এটি `link.mjs` নামে সেভ করুন:

```javascript
import { PutObjectCommand, S3Client } from "@aws-sdk/client-s3";
import { getSignedUrl } from "@aws-sdk/s3-request-presigner";

const s3 = new S3Client({ requestChecksumCalculation: "WHEN_REQUIRED" });

export const handler = async ({ user, name }) => {
  const Key = `photos/${name}`;
  const command = new PutObjectCommand({ Bucket: process.env.BUCKET, Key, ContentType: "image/png" });
  const url = await getSignedUrl(s3, command, { expiresIn: 300, signableHeaders: new Set(["content-type"]) });
  return { key: Key, url };
};
```

`WHEN_REQUIRED` জরুরি: না দিলে SDK এমন একটি file-এর checksum sign করে, যা তার কাছে এখনো নেই।

একটি link কখনো তার sign করা role-এর চেয়ে বেশি কিছু করতে পারে না, তাই এই function-এরও একই permission লাগে:

```bash
cp upload-policy.json link-policy.json
./role.sh link
```

এটি তৈরি করুন:

```bash
./deploy.sh link "BUCKET=$BUCKET"
```

পরের script ফোনের app-এর ভূমিকা নেয়: link চায়, তারপর file upload করে। এটি `app.sh` নামে সেভ করুন:

```bash
#!/bin/bash
./invoke.sh link "{\"user\": \"$1\", \"name\": \"$2\"}" > /dev/null
url=$(sed -E 's/.*"url": ?"([^"]+)".*/\1/' reply.json)
curl -s -o /dev/null -w "$1 uploads $2: HTTP %{http_code}\n" -T "$2" -H "Content-Type: image/png" "$url"
sed -E 's/.*"key": ?"([^"]+)".*/\1/' reply.json > last-key.txt
```

### প্রমাণ দেখুন

আনা হয়ে বড় photo-টি upload করুন:

```bash
chmod +x app.sh
./app.sh ana large.png
```

Bucket-এর ভেতরে দেখুন:

```bash
aws s3 ls "s3://$BUCKET/photos/"
```

`HTTP 200`, আর 8 MB-র পুরোটাই সেখানে আছে। আপনার function কয়েক মিলিসেকেন্ড চলেছে, photo-টি দেখেইনি।

- [ ] দুটি design-এ অপেক্ষার সময়ের টাকা কে দেয়, তা বলতে পারেন

> **পরীক্ষার জন্য:** একটি `PUT` দিয়ে 5 GB পর্যন্ত পাঠানো যায়। 100 MB-র ওপরে AWS **multipart upload**-এর পরামর্শ দেয়। Presigned `PUT` file-এর size সীমিত করতে পারে না, কিন্তু presigned **POST** পারে, `content-length-range` দিয়ে।

## পর্ব 2: দুজন মানুষ, একটি `holiday.png`

**লক্ষ্য:** এমন key বাছা, যা কখনো মিলে যায় না।

### কোথায় ভাঙে দেখুন

আনা তার ছুটির photo upload করে:

```bash
./photo.sh holiday.png 800 600 1
./app.sh ana holiday.png
```

বেনেরও একটি আছে, নাম একই কিন্তু size আলাদা:

```bash
./photo.sh holiday.png 1024 768 2
./app.sh ben holiday.png
```

Photo-গুলোর list দেখুন:

```bash
aws s3 ls "s3://$BUCKET/photos/"
```

`holiday.png` আছে মাত্র **একটি**, বেনের 2 MB-র। আনার photo আর নেই, আর কেউ কোনো error দেখেনি। S3-তে আগে থেকে থাকা key-তে `PUT` করলে object-টি বদলে যায়।

### সমাধান: key বাছবে আপনার system

শুধু user-এর লেখা কিছু দিয়ে কখনো key বানাবেন না। Prefix-এ user রাখুন, একটি random ID যোগ করুন, আর আসল নামটি **data** হিসেবে একটি table-এ রাখুন।

Table তৈরি করুন। Partition key হলো user, তাই "আনার সব photo" মানে একটি Query:

```bash
aws dynamodb create-table --table-name dva-lab-photos \
  --attribute-definitions AttributeName=user,AttributeType=S AttributeName=id,AttributeType=S \
  --key-schema AttributeName=user,KeyType=HASH AttributeName=id,KeyType=RANGE \
  --billing-mode PAY_PER_REQUEST --query TableDescription.TableStatus
```

Table ready হওয়া পর্যন্ত অপেক্ষা করুন:

```bash
aws dynamodb wait table-exists --table-name dva-lab-photos
```

এটি `link.mjs` নামে সেভ করুন:

```javascript
import { randomUUID } from "node:crypto";
import { DynamoDBClient } from "@aws-sdk/client-dynamodb";
import { DynamoDBDocumentClient, PutCommand } from "@aws-sdk/lib-dynamodb";
import { PutObjectCommand, S3Client } from "@aws-sdk/client-s3";
import { getSignedUrl } from "@aws-sdk/s3-request-presigner";

const s3 = new S3Client({ requestChecksumCalculation: "WHEN_REQUIRED" });
const db = DynamoDBDocumentClient.from(new DynamoDBClient({}));

export const handler = async ({ user, name }) => {
  const id = randomUUID();
  const Key = `photos/${user}/${id}.png`;
  await db.send(new PutCommand({ TableName: process.env.TABLE, Item: { user, id, name, status: "waiting" } }));
  const command = new PutObjectCommand({ Bucket: process.env.BUCKET, Key, ContentType: "image/png" });
  const url = await getSignedUrl(s3, command, { expiresIn: 300, signableHeaders: new Set(["content-type"]) });
  return { key: Key, url };
};
```

একে table-এ লেখার অনুমতি দিন:

```bash
cat > link-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    { "Effect": "Allow", "Action": "s3:PutObject", "Resource": "arn:aws:s3:::${BUCKET}/photos/*" },
    {
      "Effect": "Allow",
      "Action": "dynamodb:PutItem",
      "Resource": "arn:aws:dynamodb:${AWS_REGION}:${ACCOUNT_ID}:table/dva-lab-photos"
    }
  ]
}
EOF
./role.sh link
```

Deploy করুন:

```bash
./deploy.sh link "BUCKET=$BUCKET,TABLE=dva-lab-photos"
```

### প্রমাণ দেখুন

আনা আবার upload করে:

```bash
./app.sh ana holiday.png
```

বেনও করে:

```bash
./app.sh ben holiday.png
```

দুজনের photo-র list দেখুন:

```bash
aws s3 ls "s3://$BUCKET/photos/" --recursive
```

প্রত্যেকের নিজের folder আছে, আর কোনো file অন্যটির জায়গা নিতে পারে না।

- [ ] আসল নাম কেন key-তে নয়, table-এ থাকা উচিত, তা বলতে পারেন

> **পরীক্ষার জন্য:** **Versioning** থাকলেও আনার photo বাঁচত, পুরোনো version হিসেবে। ভুল করে overwrite বা delete হওয়া ঠেকাতে এটি ব্যবহার করুন। কিন্তু দুজন user যখন দুজনেই নিজের file **দেখতে** চায়, তখন এতে লাভ হয় না।

## পর্ব 3: App আগেই বন্ধ হয়ে গেছে

**লক্ষ্য:** App কী বলে তা নয়, সত্যিই যা ঘটেছে তার ভিত্তিতে কাজ করা।

### সহজভাবে বানান

Upload-এর পরে service ছবির চওড়া ও উচ্চতা পড়ে। সহজ version-এ app নিজের কাজ শেষ করে `measure` call করে।

PNG-র প্রথম 24 byte-এই তার মাপ থাকে, তাই function শুধু সেটুকুই download করে। এটি `measure.mjs` নামে সেভ করুন:

```javascript
import { DynamoDBClient } from "@aws-sdk/client-dynamodb";
import { DynamoDBDocumentClient, UpdateCommand } from "@aws-sdk/lib-dynamodb";
import { GetObjectCommand, S3Client } from "@aws-sdk/client-s3";

const s3 = new S3Client({});
const db = DynamoDBDocumentClient.from(new DynamoDBClient({}));

const measure = async (Key) => {
  const [, user, file] = Key.split("/");
  const { Body } = await s3.send(new GetObjectCommand({ Bucket: process.env.BUCKET, Key, Range: "bytes=0-23" }));
  const start = Buffer.from(await Body.transformToByteArray());
  const pixels = `${start.readUInt32BE(16)}x${start.readUInt32BE(20)}`;
  await db.send(new UpdateCommand({
    TableName: process.env.TABLE,
    Key: { user, id: file.replace(".png", "") },
    UpdateExpression: "SET #status = :ready, pixels = :pixels",
    ExpressionAttributeNames: { "#status": "status" },
    ExpressionAttributeValues: { ":ready": "ready", ":pixels": pixels },
  }));
  console.log(`measured ${Key}: ${pixels}`);
  return pixels;
};

export const handler = async (event) => {
  if (event.key) return { pixels: await measure(event.key) };
  for (const { s3: { object } } of event.Records) {
    await measure(decodeURIComponent(object.key.replaceAll("+", " ")));
  }
};
```

এটি photo পড়তে ও table update করতে পারবে:

```bash
cat > measure-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    { "Effect": "Allow", "Action": "s3:GetObject", "Resource": "arn:aws:s3:::${BUCKET}/photos/*" },
    {
      "Effect": "Allow",
      "Action": "dynamodb:UpdateItem",
      "Resource": "arn:aws:dynamodb:${AWS_REGION}:${ACCOUNT_ID}:table/dva-lab-photos"
    }
  ]
}
EOF
./role.sh measure
```

এটি তৈরি করুন:

```bash
./deploy.sh measure "BUCKET=$BUCKET,TABLE=dva-lab-photos"
```

পরের script একজন user-এর photo দেখায়। এটি `list.sh` নামে সেভ করুন:

```bash
#!/bin/bash
aws dynamodb query --table-name dva-lab-photos --consistent-read --output text \
  --key-condition-expression "#user = :user" --expression-attribute-names '{"#user": "user"}' \
  --expression-attribute-values "{\":user\": {\"S\": \"$1\"}}" \
  --query "Items[].[name.S, status.S, pixels.S, labels.S]"
```

কার্লা হয়ে একটি photo upload করুন:

```bash
chmod +x list.sh
./app.sh carla small.png
```

তার app জানায় যে কাজ শেষ:

```bash
./invoke.sh measure "{\"key\": \"$(cat last-key.txt)\"}"
```

তার photo-গুলো দেখুন:

```bash
./list.sh carla
```

Photo-টি `ready`, আর তার মাপ জানা গেছে।

### কোথায় ভাঙে দেখুন

দিনা একটি photo upload করে। এক সেকেন্ড পরেই তার ফোনের battery শেষ, তাই app দ্বিতীয় call-টি আর করতে পারে না:

```bash
./app.sh dina small.png
```

তার photo-গুলো দেখুন:

```bash
./list.sh dina
```

Photo-টি চিরকাল `waiting` থেকে যায়, যদিও file-টি S3-তে আছে। আপনার system এমন একটি ফোনের ওপর নির্ভর করছে, যা আপনার নিয়ন্ত্রণে নেই।

### সমাধান: S3-কেই বলতে দিন

Object কখন এসেছে, তা S3-ই সবচেয়ে ভালো জানে। সে নিজেই function call করতে পারে। আগে তাকে অনুমতি দিন:

```bash
aws lambda add-permission --function-name dva-lab-measure \
  --statement-id allow-bucket --action lambda:InvokeFunction \
  --principal s3.amazonaws.com --source-arn "arn:aws:s3:::${BUCKET}" \
  --source-account "$ACCOUNT_ID" --query Statement > /dev/null
```

কোন কোন object এলে function চালু হবে, তা বলুন:

```bash
cat > notify.json <<EOF
{
  "LambdaFunctionConfigurations": [
    {
      "LambdaFunctionArn": "arn:aws:lambda:${AWS_REGION}:${ACCOUNT_ID}:function:dva-lab-measure",
      "Events": ["s3:ObjectCreated:*"],
      "Filter": { "Key": { "FilterRules": [{ "Name": "prefix", "Value": "photos/" }] } }
    }
  ]
}
EOF
aws s3api put-bucket-notification-configuration --bucket "$BUCKET" \
  --notification-configuration file://notify.json
```

### প্রমাণ দেখুন

এমিল একটি photo upload করে, আর তার app সঙ্গে সঙ্গে বন্ধ হয়ে যায়:

```bash
./app.sh emil small.png
```

কয়েক সেকেন্ড পরে তার photo-গুলো দেখুন:

```bash
sleep 5
./list.sh emil
```

দ্বিতীয় call ছাড়াই `ready`। App এখন যেকোনো সময় বন্ধ হতে পারে।

- [ ] S3-র যে দুটি জিনিস লাগে, তা বলতে পারেন: একটি notification ও একটি permission

> **পরীক্ষার জন্য:** S3 প্রতিটি event **অন্তত একবার** পাঠায়, সাধারণত কয়েক সেকেন্ডের মধ্যে। Event-এর key URL-encoded থাকে: space আসে `+` হয়ে। যে prefix function-কে চালু করে, function সেই prefix-এই লিখলে একটি অন্তহীন, খরচের loop তৈরি হয়।

## পর্ব 4: একটি নষ্ট helper সব থামিয়ে দেয়

**লক্ষ্য:** স্বাধীন কাজগুলো যেন একটি আরেকটিকে না থামিয়ে আলাদাভাবে fail করতে পারে।

### সহজভাবে বানান

Photo-তে label-ও দরকার, যেমন "beach"। সবচেয়ে দ্রুত উপায় হলো `measure`-এর ভেতরে আরেকটি ধাপ যোগ করা, ফল save করার **আগে**।

```bash
cat >> measure.mjs <<'EOF'

const findLabels = async () => {
  if (process.env.LABELS === "down") throw new Error("the label service doesn't answer");
  return "beach, sea"; // stands in for Amazon Rekognition
};
EOF
perl -pi -e 's/^(  const pixels = .*)$/$1\n  const labels = await findLabels();/; s/pixels = :pixels"/pixels = :pixels, labels = :labels"/; s/":pixels": pixels \}/":pixels": pixels, ":labels": labels }/' measure.mjs
```

Label service-এ সমস্যা আছে, এমন একদিন এটি deploy করুন:

```bash
./deploy.sh measure "BUCKET=$BUCKET,TABLE=dva-lab-photos,LABELS=down"
```

### কোথায় ভাঙে দেখুন

ফারাহ একটি photo upload করে:

```bash
./app.sh farah small.png
```

তার photo-গুলো দেখুন:

```bash
sleep 5
./list.sh farah
```

আবার `waiting`। মাপার কাজ একদম ঠিক আছে, কিন্তু **অন্য** কাজটি আগেই failed হয়েছে। আর Lambda event-টি আবার চেষ্টা করলে সবকিছু আবার করে, যেটুকু সফল হয়েছিল সেটুকুও।

### সমাধান: একটি event, কয়েকজন শ্রোতা

প্রতিটি কাজ নিজের function পায়। কিন্তু S3 একই prefix-এর একই ধরনের event দুটি function-এ পাঠাতে পারে না। তাই S3 জানায় একটি **SNS topic**-কে, আর topic জানায় সব subscriber-কে। এটিই **fan-out** pattern।

Topic তৈরি করুন:

```bash
TOPIC_ARN=$(aws sns create-topic --name dva-lab-photo-added --query TopicArn --output text)
echo "export TOPIC_ARN=$TOPIC_ARN" >> lab.env
source lab.env
```

শুধু আপনার bucket-কে এতে publish করার অনুমতি দিন, অন্য কোনোটিকে নয়:

```bash
cat > topic-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": { "Service": "s3.amazonaws.com" },
      "Action": "sns:Publish",
      "Resource": "${TOPIC_ARN}",
      "Condition": {
        "ArnLike": { "aws:SourceArn": "arn:aws:s3:::${BUCKET}" },
        "StringEquals": { "aws:SourceAccount": "${ACCOUNT_ID}" }
      }
    }
  ]
}
EOF
aws sns set-topic-attributes --topic-arn "$TOPIC_ARN" \
  --attribute-name Policy --attribute-value file://topic-policy.json
```

`measure` থেকে label-এর অংশ সরান, আর তাকে SNS-এর খাম খুলতে দিন। S3 event এখন SNS message-এর **ভেতরে** text হয়ে আছে:

```bash
perl -0pi -e 's/\nconst findLabels = .*//s; s/  const labels = await findLabels\(\);\n//; s/, labels = :labels//; s/, ":labels": labels//; s/  for \(const \{ s3.*\n.*\n  \}/  for (const { Sns } of event.Records) {\n    for (const { s3: { object } } of JSON.parse(Sns.Message).Records ?? []) {\n      await measure(decodeURIComponent(object.key.replaceAll("+", " ")));\n    }\n  }/' measure.mjs
```

এটি `label.mjs` নামে সেভ করুন:

```javascript
import { DynamoDBClient } from "@aws-sdk/client-dynamodb";
import { DynamoDBDocumentClient, UpdateCommand } from "@aws-sdk/lib-dynamodb";

const db = DynamoDBDocumentClient.from(new DynamoDBClient({}));

const findLabels = async () => {
  if (process.env.LABELS === "down") throw new Error("the label service doesn't answer");
  return "beach, sea"; // stands in for Amazon Rekognition
};

export const handler = async ({ Records }) => {
  for (const { Sns } of Records) {
    for (const { s3: { object } } of JSON.parse(Sns.Message).Records ?? []) {
      const [, user, file] = decodeURIComponent(object.key.replaceAll("+", " ")).split("/");
      await db.send(new UpdateCommand({
        TableName: process.env.TABLE,
        Key: { user, id: file.replace(".png", "") },
        UpdateExpression: "SET labels = :labels",
        ExpressionAttributeValues: { ":labels": await findLabels() },
      }));
      console.log(`labelled ${object.key}`);
    }
  }
};
```

S3 topic-এ একটি test message-ও পাঠায়, যাতে `Records` থাকে না। `?? []` সেটির জন্যই।

`label`-কে নিজের, আরও ছোট একটি role দিন:

```bash
cat > label-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "dynamodb:UpdateItem",
      "Resource": "arn:aws:dynamodb:${AWS_REGION}:${ACCOUNT_ID}:table/dva-lab-photos"
    }
  ]
}
EOF
./role.sh label
```

Label service বন্ধ থাকতেই এটি তৈরি করুন:

```bash
./deploy.sh label TABLE=dva-lab-photos,LABELS=down
```

ছোট হওয়া `measure` deploy করুন:

```bash
./deploy.sh measure "BUCKET=$BUCKET,TABLE=dva-lab-photos"
```

দুটি function-কেই subscribe করান, আর topic-কে সেগুলো call করার অনুমতি দিন:

```bash
for name in measure label; do
  arn="arn:aws:lambda:${AWS_REGION}:${ACCOUNT_ID}:function:dva-lab-$name"
  aws lambda add-permission --function-name "$arn" --statement-id allow-topic \
    --action lambda:InvokeFunction --principal sns.amazonaws.com \
    --source-arn "$TOPIC_ARN" --query Statement > /dev/null
  aws sns subscribe --topic-arn "$TOPIC_ARN" --protocol lambda \
    --notification-endpoint "$arn" --query SubscriptionArn
done
```

এখন থেকে bucket function-কে নয়, topic-কে জানাবে:

```bash
cat > notify.json <<EOF
{
  "TopicConfigurations": [
    {
      "TopicArn": "${TOPIC_ARN}",
      "Events": ["s3:ObjectCreated:*"],
      "Filter": { "Key": { "FilterRules": [{ "Name": "prefix", "Value": "photos/" }] } }
    }
  ]
}
EOF
aws s3api put-bucket-notification-configuration --bucket "$BUCKET" \
  --notification-configuration file://notify.json
```

### প্রমাণ দেখুন

গীতা একটি photo upload করে:

```bash
./app.sh gita small.png
```

তার photo-গুলো দেখুন:

```bash
sleep 5
./list.sh gita
```

Photo-টি `ready`, মাপ-সহ। শুধু label নেই। Label service আবার ঠিক হলো:

```bash
./deploy.sh label TABLE=dva-lab-photos,LABELS=up
```

হুগো একটি photo upload করে:

```bash
./app.sh hugo small.png
```

তার photo-গুলো দেখুন:

```bash
sleep 5
./list.sh hugo
```

এবার দুটি কাজই হয়েছে। AWS-এ গীতার label-ও আসে: failed asynchronous event Lambda **আরও দুবার** চেষ্টা করে, এক মিনিট পরে এবং তার দুই মিনিট পরে।

- [ ] প্রথম দুটি কাজ না বদলে তৃতীয় একটি কাজ যোগ করতে পারেন

> **পরীক্ষার জন্য:** অল্প সময়ের সমস্যায় SNS থেকে সরাসরি Lambda ঠিক আছে। কোনো শ্রোতা কয়েক ঘণ্টা বন্ধ থাকতে পারলে topic ও function-এর মাঝে একটি **SQS queue** রাখুন। "Several systems need the same event" মানে SNS বা EventBridge, কখনোই সবার জন্য একটি queue নয়।

## পর্ব 5: বেন আনার photo দেখে

**লক্ষ্য:** কে চাইছে তা যাচাই করার পরেই link sign করা।

### সহজভাবে বানান

User-রা নিজের photo দেখতে চান। App যে key চায়, `show` সেটির জন্য download link sign করে।

এটি `show.mjs` নামে সেভ করুন:

```javascript
import { GetObjectCommand, S3Client } from "@aws-sdk/client-s3";
import { getSignedUrl } from "@aws-sdk/s3-request-presigner";

const s3 = new S3Client({});

export const handler = async ({ user, key }) => {
  const command = new GetObjectCommand({ Bucket: process.env.BUCKET, Key: key });
  return { url: await getSignedUrl(s3, command, { expiresIn: 86400 }) };
};
```

এটি photo পড়তে পারবে:

```bash
cat > show-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    { "Effect": "Allow", "Action": "s3:GetObject", "Resource": "arn:aws:s3:::${BUCKET}/photos/*" }
  ]
}
EOF
./role.sh show
```

এটি তৈরি করুন:

```bash
./deploy.sh show "BUCKET=$BUCKET"
```

### কোথায় ভাঙে দেখুন

আনার নতুন photo-র একটি key আছে। যে একবারও কোনো link দেখেছে, সে key-টি জানে, কারণ key ঠিকানারই অংশ:

```bash
./app.sh ana small.png
KEY=$(cat last-key.txt)
```

বেন সেই key চায়:

```bash
./invoke.sh show "{\"user\": \"ben\", \"key\": \"$KEY\"}" > /dev/null
```

সে link-টি খোলে:

```bash
curl -s -o stolen.png -w 'HTTP %{http_code}, %{size_download} bytes\n' \
  "$(sed -E 's/.*"url": ?"([^"]+)".*/\1/' reply.json)"
```

আনার photo এখন বেনের কাছে। Bucket private, link-ও signed, কিন্তু আপনার **function** বেনের পরিচয় না জেনেই তার হয়ে জামিন দিয়েছে।

আরেকটি সমস্যাও আছে। Link দাবি করে, এটি 24 ঘণ্টা চলবে। কিন্তু এটি function-এর temporary credentials দিয়ে sign করা, তাই `expiresIn` যা-ই বলুক, credentials শেষ হলে link-ও শেষ।

### সমাধান: মালিক কে, খুঁজে দেখুন

App শুধু একটি photo ID পাঠায়। Function সেটি খোঁজে **sign in করা user-এর নামে**, আর key বানায় নিজেই।

এটি `show.mjs` নামে সেভ করুন:

```javascript
import { DynamoDBClient } from "@aws-sdk/client-dynamodb";
import { DynamoDBDocumentClient, GetCommand } from "@aws-sdk/lib-dynamodb";
import { GetObjectCommand, S3Client } from "@aws-sdk/client-s3";
import { getSignedUrl } from "@aws-sdk/s3-request-presigner";

const s3 = new S3Client({});
const db = DynamoDBDocumentClient.from(new DynamoDBClient({}));

export const handler = async ({ user, id }) => {
  const { Item } = await db.send(new GetCommand({ TableName: process.env.TABLE, Key: { user, id } }));
  if (!Item) return { problem: "photo not found" };
  const command = new GetObjectCommand({ Bucket: process.env.BUCKET, Key: `photos/${user}/${id}.png` });
  return { url: await getSignedUrl(s3, command, { expiresIn: 60 }) };
};
```

একে table পড়ার অনুমতি দিন:

```bash
cat > show-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    { "Effect": "Allow", "Action": "s3:GetObject", "Resource": "arn:aws:s3:::${BUCKET}/photos/*" },
    {
      "Effect": "Allow",
      "Action": "dynamodb:GetItem",
      "Resource": "arn:aws:dynamodb:${AWS_REGION}:${ACCOUNT_ID}:table/dva-lab-photos"
    }
  ]
}
EOF
./role.sh show
```

Deploy করুন:

```bash
./deploy.sh show "BUCKET=$BUCKET,TABLE=dva-lab-photos"
```

### প্রমাণ দেখুন

আনার key থেকে ID-টি বের করুন:

```bash
PHOTO_ID=$(basename "$KEY" .png)
```

বেন আবার চেষ্টা করে:

```bash
./invoke.sh show "{\"user\": \"ben\", \"id\": \"$PHOTO_ID\"}"
```

আনা নিজের photo চায়:

```bash
./invoke.sh show "{\"user\": \"ana\", \"id\": \"$PHOTO_ID\"}" > /dev/null
curl -s -o mine.png -w 'HTTP %{http_code}, %{size_download} bytes\n' \
  "$(sed -E 's/.*"url": ?"([^"]+)".*/\1/' reply.json)"
```

বেন পায় `photo not found`, আর আনা পায় তার photo। Photo-টি যে আছে, উত্তর থেকে বেন সেটুকুও জানতে পারে না।

> **এখনো একটি সীমা আছে:** এখানে caller নিজেই বলে দেয় সে কে। আসল system-এ user আসতে হবে একটি **যাচাই করা token** থেকে। সপ্তাহ 2-এর প্রজেক্টের প্রথম পর্ব সেটি নিয়েই।

- [ ] যে link খোলে তার সম্পর্কে signed link কেন কিছুই প্রমাণ করে না, তা ব্যাখ্যা করতে পারেন

> **পরীক্ষার জন্য:** IAM user-এর key দিয়ে sign করা presigned link 7 দিন পর্যন্ত চলে। Role দিয়ে sign করলে সেটি বড়জোর role-এর temporary credentials শেষ হওয়া পর্যন্ত চলে।

## পর্ব 6: বিল প্রতি মাসে বাড়ে

**লক্ষ্য:** Bucket যেন নিজের cleanup নিজেই করে।

### কোথায় ভাঙে দেখুন

আপনি কী কী জমা রাখছেন দেখুন:

```bash
aws s3 ls "s3://$BUCKET" --recursive --summarize | tail -n 2
```

এই bucket থেকে কখনো কিছু যায় না। পুরোনো জায়গার photo, `photos/large.png` ও `photos/holiday.png`, কারও নয়। বেশির ভাগ photo প্রথম কয়েক সপ্তাহ দেখা হয়, পরে প্রায় কখনোই নয়, কিন্তু খরচ সব সময় একই।

10,000 user যদি 1 GB করে রাখেন, তাহলে হয় 10 TB। প্রতি GB-তে মাসে প্রায় US$0.025 হলে আপনি দেন প্রায় US$250, **প্রতি** মাসে, আর প্রতি মাসে তা বাড়ে। কেউ হাতে ধরে file delete করবে না।

### সমাধান: lifecycle rule

আগে পুরোনো, মালিকহীন file-গুলো আলাদা একটি prefix-এ সরান:

```bash
aws s3 mv "s3://$BUCKET/photos/" "s3://$BUCKET/old/" --recursive \
  --exclude "*/*" --quiet
```

তারপর বলে দিন, object পুরোনো হলে কী হবে:

এটি `lifecycle.json` নামে সেভ করুন:

```json
{
  "Rules": [
    {
      "ID": "delete-old-uploads",
      "Status": "Enabled",
      "Filter": { "Prefix": "old/" },
      "Expiration": { "Days": 1 }
    },
    {
      "ID": "cheaper-after-90-days",
      "Status": "Enabled",
      "Filter": { "Prefix": "photos/" },
      "Transitions": [{ "Days": 90, "StorageClass": "GLACIER_IR" }]
    },
    {
      "ID": "forget-broken-uploads",
      "Status": "Enabled",
      "Filter": { "Prefix": "" },
      "AbortIncompleteMultipartUpload": { "DaysAfterInitiation": 1 }
    }
  ]
}
```

Rule-গুলো bucket-কে দিন:

```bash
aws s3api put-bucket-lifecycle-configuration --bucket "$BUCKET" \
  --lifecycle-configuration file://lifecycle.json
```

### প্রমাণ দেখুন

90 দিন অপেক্ষা করা যাবে না, তবে rule-গুলো আবার পড়ে দেখা যায়:

```bash
aws s3api get-bucket-lifecycle-configuration --bucket "$BUCKET" \
  --query "Rules[].[ID, Status]" --output text
```

- **Glacier Instant Retrieval** এখনো কয়েক মিলিসেকেন্ডেই উত্তর দেয়, তাই app বদলাতে হয় না। রাখার খরচ অনেক কম, পড়ার খরচ বেশি। যেসব photo কমই খোলা হয়, সেগুলোর জন্য এটি মানানসই।
- **Incomplete multipart upload** হলো কখনো শেষ না হওয়া file-এর অংশ। এগুলোর জন্য টাকা দিতে হয়, কিন্তু `aws s3 ls` এগুলো দেখায় না।

- [ ] Photo দেখানোর app-এর জন্য Glacier **Deep Archive** কেন ভুল, তা বলতে পারেন

> **পরীক্ষার জন্য:** Lifecycle rule দিনে প্রায় একবার চলে, আর rule রাখার জন্য কোনো খরচ নেই। "Access patterns are unknown" দেখলে বরং **S3 Intelligent-Tiering** ভাবুন।

## যা বানালেন

| যে কারণে ভেঙেছিল | যা যোগ করলেন | মনে রাখুন |
| --- | --- | --- |
| File যাচ্ছিল function-এর ভেতর দিয়ে | একটি presigned upload link | Synchronous call-এর সীমা 6 MB |
| User-রা key বাছছিল | প্রতি user-এর prefix ও একটি random ID | S3 কোনো warning ছাড়াই overwrite করে |
| Upload-এর খবর app-কে দিতে হতো | একটি S3 event | যা বলা হয় তা নয়, যা ঘটেছে তা বিশ্বাস করুন |
| একটি function সব কাজ করছিল | SNS fan-out | স্বাধীন কাজ আলাদাভাবে fail করে |
| যেকোনো key sign হচ্ছিল | মালিক যাচাই | Signature মানে আপনার প্রতিশ্রুতি |
| কিছুই কখনো সরানো হতো না | Lifecycle rule | Storage-এর খরচ প্রতি মাসে ফিরে আসে |

### আরও এগিয়ে যান

- [ ] Presigned **POST** দিয়ে upload 10 MB-তে সীমিত করুন।
- [ ] CloudFront দিয়ে photo দেখান, আর ব্যাখ্যা করুন কখন signed URL-এর চেয়ে signed cookie ভালো।
- [ ] নকল label-এর জায়গায় Amazon Rekognition-এর `DetectLabels` সত্যিই call করুন, একটি আসল ছবি দিয়ে।

## Clean up

Bucket খালি করে delete করুন:

```bash
source lab.env
aws s3 rm "s3://$BUCKET" --recursive --quiet
aws s3api delete-bucket --bucket "$BUCKET"
```

Topic-এর subscription, topic ও table delete করুন:

```bash
for arn in $(aws sns list-subscriptions-by-topic --topic-arn "$TOPIC_ARN" \
  --query "Subscriptions[].SubscriptionArn" --output text); do
  aws sns unsubscribe --subscription-arn "$arn"
done
aws sns delete-topic --topic-arn "$TOPIC_ARN"
aws dynamodb delete-table --table-name dva-lab-photos --query TableDescription.TableStatus
```

Function ও তাদের role delete করুন:

```bash
for name in upload link measure label show; do
  aws lambda delete-function --function-name "dva-lab-$name"
  aws logs delete-log-group --log-group-name "/aws/lambda/dva-lab-$name"
  aws iam delete-role-policy --role-name "dva-lab-$name-role" --policy-name access
  aws iam detach-role-policy --role-name "dva-lab-$name-role" \
    --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
  aws iam delete-role --role-name "dva-lab-$name-role"
done
```

কিছু বাকি আছে কি না দেখুন। তিনটি list-ই খালি হওয়ার কথা:

```bash
aws lambda list-functions --query "Functions[?starts_with(FunctionName, 'dva-lab')].FunctionName"
aws iam list-roles --query "Roles[?starts_with(RoleName, 'dva-lab')].RoleName"
aws s3api list-buckets --query "Buckets[?starts_with(Name, 'dva-lab')].Name"
```

- [ ] তিনটি list-ই খালি

## Flashcards

- Synchronous Lambda call-এ সবচেয়ে বড় request কত? :: 6 MB, উত্তরের জন্যও একই।
- App কীভাবে নিরাপদে বড় file S3-তে পাঠায়? :: Presigned link দিয়ে, সরাসরি S3-তে।
- আগে থেকে থাকা S3 key-তে `PUT` করলে কী হয়? :: কোনো error ছাড়াই object-টি বদলে যায়। Versioning থাকলে আগেরটি পুরোনো version হিসেবে থাকে।
- কোন দুটি setting থাকলে S3 একটি function চালু করতে পারে? :: একটি bucket notification, আর function-এর ওপর একটি resource-based permission।
- দুটি function-এর একই S3 event দরকার। কী ব্যবহার করবেন? :: Bucket ও function-গুলোর মাঝে SNS বা EventBridge।
- `expiresIn: 86400` দেওয়া link কেন আগেই বন্ধ হতে পারে? :: সেটি temporary credentials দিয়ে sign করা, আর সেগুলোর সঙ্গেই শেষ হয়।
- কোন storage class সস্তা, আবার কয়েক মিলিসেকেন্ডেই উত্তর দেয়? :: S3 Glacier Instant Retrieval।
- কখনো শেষ না হওয়া upload-এর অংশ কোন rule সরায়? :: `AbortIncompleteMultipartUpload`।

## Sources

- [Lambda quotas](https://docs.aws.amazon.com/lambda/latest/dg/gettingstarted-limits.html)
- [Download and upload objects with presigned URLs](https://docs.aws.amazon.com/AmazonS3/latest/userguide/using-presigned-url.html)
- [Amazon S3 Event Notifications](https://docs.aws.amazon.com/AmazonS3/latest/userguide/EventNotifications.html)
- [Fanout to Lambda functions](https://docs.aws.amazon.com/sns/latest/dg/sns-lambda-as-subscriber.html)
- [Managing the lifecycle of objects](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lifecycle-mgmt.html)

## Question 1

**Domain:** Development with AWS Services
**Topic:** Amazon S3

User-রা API Gateway ও একটি Lambda function-এর মাধ্যমে 200 MB পর্যন্ত video upload করেন, function সেগুলো S3-তে লেখে। ছোট file-এর upload কাজ করে, বড়গুলো fail করে।

কোন সমাধানে operational overhead সবচেয়ে কম (LEAST)?

- A. Function-এর memory বাড়িয়ে 10,240 MB করা
- B. Upload-এর আগে app-এ video compress করা
- C. Function থেকে একটি presigned URL ফেরত দেওয়া, আর app থেকে সরাসরি S3-তে upload করা
- D. Amazon ECS-এ একটি upload server চালানো

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Request-টি API Gateway (10 MB) ও Lambda (6 MB) পার হয়, আর এই সীমা memory-র ওপর নির্ভর করে না (A)। Presigned URL দিলে file সরাসরি S3-তে যায়। Video আগে থেকেই compressed (B)। Server (D) কাজ করে, কিন্তু সেটি আপনাকেই চালাতে হয়।

</details>

## Question 2

**Domain:** Development with AWS Services
**Topic:** Event-driven design

একটি bucket-এ প্রতিটি upload-এর পরে একটি function-কে preview বানাতে হবে, আর আরেকটিকে search index update করতে হবে। দ্বিতীয় function-এর notification save করতে গেলে overlapping configuration-এর message দিয়ে fail করে।

Developer-এর কী করা উচিত?

- A. Event-টি একটি SNS topic-এ পাঠানো, আর দুটি function-কেই subscribe করানো
- B. প্রথম function-এর শেষে দ্বিতীয়টি call করা
- C. প্রতিটি object দ্বিতীয় একটি bucket-এ copy করা
- D. App-কে দ্বিতীয় function call করতে দেওয়া

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** একই event type ও overlapping prefix-এর জন্য S3 দুটি notification রাখতে দেয় না। একটি topic একই event অনেক শ্রোতাকে পৌঁছে দেয়, আর একটি fail করলেও অন্যটি চলে। একটি থেকে অন্যটি call করলে (B) দুটি জড়িয়ে যায়, copy (C) storage দ্বিগুণ করে, আর app (D) আগেই বন্ধ হয়ে যেতে পারে।

</details>

## Question 3

**Domain:** Security
**Topic:** Presigned URLs

একটি application request-এ থাকা যেকোনো object key-র জন্য presigned URL ফেরত দেয়। Security review-তে দেখা যায়, customer-রা অন্য customer-এর invoice download করতে পারেন। Bucket-এ সব public access বন্ধ।

কারণ কী?

- A. Account-এর জন্যও Block Public Access চালু করতে হবে
- B. Object-টি caller-এর কি না, তা যাচাই না করেই function sign করে
- C. Bucket-এ CORS configuration দরকার
- D. Private bucket-এর সঙ্গে presigned URL ব্যবহার করা যায় না

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** যে sign করেছে, presigned URL তার অধিকারই বহন করে। তাই function-কে আগে মালিক যাচাই করতে হবে। Bucket-টি public নয় (A), CORS (C) শুধু browser-এর ওপর প্রভাব ফেলে, আর private bucket-এর জন্যই presigned URL তৈরি (D)।

</details>
