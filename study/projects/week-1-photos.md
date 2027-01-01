# Week 1 project: a photo service for real users

**Domains:** Development with AWS Services, Security, Troubleshooting and Optimization

A small company wants an app where people upload holiday photos. The first version takes an afternoon to write. Then real users arrive, with large files, equal file names, closed apps and curious neighbours. You meet each problem in turn, and solve it with the feature that AWS made for it.

```flow
App: asks for an upload link
`link` function: signs a link for one new key
**S3**: receives the photo directly from the app
**SNS** topic: "a photo arrived"
`measure` function: size in pixels | `label` function: what is in the picture
**DynamoDB**: who owns which photo
```

> **How to use a project:** every stage has the same four parts. **Build it simply**, **Watch it break**, **Fix it**, **Prove it**. Before you read the fix, say aloud what you would do.

## Objectives

- [ ] Let apps upload large files directly to S3, with a presigned link
- [ ] Choose object keys that can't collide
- [ ] Start work from an S3 event, not from the app
- [ ] Separate independent work with an SNS topic
- [ ] Check who owns a file before you sign a download link
- [ ] Control storage costs with lifecycle rules

## Stage 0: Get ready

### What you need

- An AWS account that you use for learning, never one that runs real systems
- An IAM identity that can manage Lambda, S3, SNS, DynamoDB, IAM and CloudWatch Logs. Don't use the root user.
- AWS CLI version 2, `zip`, `curl`, and a terminal running bash or zsh. On Windows, use WSL.

The code is in **Node.js** and runs on AWS, so you don't have to install it, unless a stage says so.

### Step 0.1: Make a folder

```bash
mkdir -p ~/dva-photos && cd ~/dva-photos
```

Save this as `lab.env`:

```bash
export AWS_REGION=ap-southeast-1
export AWS_PAGER=""
export ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
```

Load it. Do this again in every new terminal:

```bash
source lab.env
```

### Step 0.2: Three small helpers

Real teams don't type long commands again and again, and you won't either. These three scripts do the repeated work.

Save this as `role.sh`. It creates a role for a function if there is none, and gives it the permissions in `NAME-policy.json`:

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

Save this as `deploy.sh`. It sends `NAME.mjs` to Lambda, with environment variables if you give any:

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

Save this as `invoke.sh`. It calls a function and shows its answer:

```bash
#!/bin/bash
rm -f reply.json
aws lambda invoke --function-name "dva-lab-$1" --payload "$2" \
  --cli-binary-format raw-in-base64-out reply.json > /dev/null || exit 1
cat reply.json
echo
```

Allow them to run:

```bash
chmod +x *.sh
```

### Step 0.3: A bucket and some photos

Keep the bucket's name in `lab.env`. Bucket names are shared by all AWS customers, so yours contains your account number:

```bash
echo 'export BUCKET=dva-lab-photos-${ACCOUNT_ID}' >> lab.env
source lab.env
```

Create the bucket. New buckets are private:

```bash
aws s3api create-bucket --bucket "$BUCKET" --query Location \
  --create-bucket-configuration "LocationConstraint=$AWS_REGION"
```

Save this as `photo.sh`. It makes a file that begins like a real PNG picture, with a width, a height and a size in MB:

```bash
#!/bin/bash
perl -e 'print "\x89PNG\r\n\x1a\n", pack("N", 13), "IHDR", pack("NN", @ARGV[0, 1])' "$2" "$3" > "$1"
head -c "$(($4 * 1000000))" /dev/urandom >> "$1"
```

Make a small photo and a large one:

```bash
chmod +x photo.sh
./photo.sh small.png 640 480 1
./photo.sh large.png 6000 4000 8
```

> **Cost:** you store a few dozen megabytes for an hour and make a few hundred requests. Expect less than US$0.02. Finish with the clean-up.

## Stage 1: The photo is too large

**Goal:** get large files into S3 without sending them through your code.

### Build it simply

The app sends the photo to a function, and the function saves it.

Save this as `upload.mjs`:

```javascript
import { PutObjectCommand, S3Client } from "@aws-sdk/client-s3";

const s3 = new S3Client({});

export const handler = async ({ name, data }) => {
  const Body = Buffer.from(data, "base64");
  await s3.send(new PutObjectCommand({ Bucket: process.env.BUCKET, Key: `photos/${name}`, Body }));
  return { saved: `photos/${name}`, bytes: Body.length };
};
```

It may write photos, and nothing else:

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

Create the function:

```bash
./deploy.sh upload "BUCKET=$BUCKET"
```

Save this as `send.sh`. JSON can't hold a picture, so it turns the file into Base64 text first:

```bash
#!/bin/bash
printf '{"name": "%s", "data": "%s"}' "$1" "$(base64 < "$1" | tr -d '\n')" > request.json
ls -l request.json | awk '{print "request:", $5, "bytes"}'
./invoke.sh upload file://request.json
```

Send the small photo:

```bash
chmod +x send.sh
./send.sh small.png
```

It is saved. Notice the size of the request: Base64 makes the 1 MB file about a third larger.

### Watch it break

Send a photo from a modern phone:

```bash
./send.sh large.png
```

AWS refuses it with **`RequestEntityTooLargeException`**. A synchronous Lambda call may carry at most **6 MB**, in and out. API Gateway has a limit too: 10 MB. More memory or a longer timeout doesn't change that.

Even below the limit, this design is poor. You pay for a function that only waits for somebody's slow mobile connection.

### Fix it: a presigned link

S3 is made for receiving large files. So the function no longer touches the photo. It only **signs a link** that allows one upload to one key for a few minutes, and the app sends the file straight to S3.

Save this as `link.mjs`:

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

`WHEN_REQUIRED` matters: otherwise, the SDK signs the checksum of a file that it doesn't have yet.

A link can never do more than the role that signed it, so this function needs the same permission:

```bash
cp upload-policy.json link-policy.json
./role.sh link
```

Create it:

```bash
./deploy.sh link "BUCKET=$BUCKET"
```

Save this as `app.sh`. It plays the phone app: it asks for a link, then uploads the file:

```bash
#!/bin/bash
./invoke.sh link "{\"user\": \"$1\", \"name\": \"$2\"}" > /dev/null
url=$(sed -E 's/.*"url": ?"([^"]+)".*/\1/' reply.json)
curl -s -o /dev/null -w "$1 uploads $2: HTTP %{http_code}\n" -T "$2" -H "Content-Type: image/png" "$url"
sed -E 's/.*"key": ?"([^"]+)".*/\1/' reply.json > last-key.txt
```

### Prove it

Upload the large photo as Ana:

```bash
chmod +x app.sh
./app.sh ana large.png
```

Look into the bucket:

```bash
aws s3 ls "s3://$BUCKET/photos/"
```

`HTTP 200`, and all 8 MB are there. Your function ran for a few milliseconds and never saw the photo.

- [ ] You can say who pays for the waiting time in both designs

> **For the exam:** one `PUT` can send up to 5 GB. Above 100 MB, AWS recommends **multipart upload**. A presigned `PUT` can't limit the file size, but a presigned **POST** can, with `content-length-range`.

## Stage 2: Two people, one `holiday.png`

**Goal:** choose keys that never collide.

### Watch it break

Ana uploads her holiday photo:

```bash
./photo.sh holiday.png 800 600 1
./app.sh ana holiday.png
```

Ben has one too, with the same name but a different size:

```bash
./photo.sh holiday.png 1024 768 2
./app.sh ben holiday.png
```

List the photos:

```bash
aws s3 ls "s3://$BUCKET/photos/"
```

There is only **one** `holiday.png`, with Ben's 2 MB. Ana's photo is gone, and nobody saw an error. In S3, a `PUT` to an existing key replaces the object.

### Fix it: your system chooses the key

Never build a key from what a user typed alone. Put the user in the prefix, add a random ID, and keep the original name as **data** in a table.

Create the table. The partition key is the user, so "all photos of Ana" is one Query:

```bash
aws dynamodb create-table --table-name dva-lab-photos \
  --attribute-definitions AttributeName=user,AttributeType=S AttributeName=id,AttributeType=S \
  --key-schema AttributeName=user,KeyType=HASH AttributeName=id,KeyType=RANGE \
  --billing-mode PAY_PER_REQUEST --query TableDescription.TableStatus
```

Wait until it is ready:

```bash
aws dynamodb wait table-exists --table-name dva-lab-photos
```

Save this as `link.mjs`:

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

Allow it to write to the table:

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

Deploy it:

```bash
./deploy.sh link "BUCKET=$BUCKET,TABLE=dva-lab-photos"
```

### Prove it

Ana uploads again:

```bash
./app.sh ana holiday.png
```

So does Ben:

```bash
./app.sh ben holiday.png
```

List the photos of both:

```bash
aws s3 ls "s3://$BUCKET/photos/" --recursive
```

Each person has their own folder, and no file can replace another one.

- [ ] You can say why the original name belongs in the table and not in the key

> **For the exam:** **versioning** would also have saved Ana's photo, as an older version. Use it against accidental overwrites and deletions. It doesn't help two users who both want to **see** their own file.

## Stage 3: The app closed too early

**Goal:** react to what really happened, and not to what the app says.

### Build it simply

After an upload, the service reads the picture's width and height. In the simple version, the app calls `measure` when it has finished.

Save this as `measure.mjs`. A PNG keeps its size in the first 24 bytes, so it downloads only those:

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

It may read photos and update the table:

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

Create it:

```bash
./deploy.sh measure "BUCKET=$BUCKET,TABLE=dva-lab-photos"
```

Save this as `list.sh`. It shows one user's photos:

```bash
#!/bin/bash
aws dynamodb query --table-name dva-lab-photos --consistent-read --output text \
  --key-condition-expression "#user = :user" --expression-attribute-names '{"#user": "user"}' \
  --expression-attribute-values "{\":user\": {\"S\": \"$1\"}}" \
  --query "Items[].[name.S, status.S, pixels.S, labels.S]"
```

Upload a photo as Carla:

```bash
chmod +x list.sh
./app.sh carla small.png
```

Her app reports that it is done:

```bash
./invoke.sh measure "{\"key\": \"$(cat last-key.txt)\"}"
```

Look at her photos:

```bash
./list.sh carla
```

The photo is `ready`, and its size is known.

### Watch it break

Dina uploads a photo. Her battery dies one second later, so the app never makes the second call:

```bash
./app.sh dina small.png
```

Look at her photos:

```bash
./list.sh dina
```

The photo stays `waiting` for ever, although the file is in S3. Your system depends on a phone that you don't control.

### Fix it: let S3 say it

S3 knows best when an object has arrived. It can call the function itself. First allow it to:

```bash
aws lambda add-permission --function-name dva-lab-measure \
  --statement-id allow-bucket --action lambda:InvokeFunction \
  --principal s3.amazonaws.com --source-arn "arn:aws:s3:::${BUCKET}" \
  --source-account "$ACCOUNT_ID" --query Statement > /dev/null
```

Say which objects should start it:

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

### Prove it

Emil uploads a photo, and his app closes at once:

```bash
./app.sh emil small.png
```

Look at his photos after a few seconds:

```bash
sleep 5
./list.sh emil
```

`ready`, without a second call. The app may now close at any time.

- [ ] You can name the two things that S3 needs: a notification and a permission

> **For the exam:** S3 delivers each event **at least once**, usually within seconds. The key in the event is URL-encoded: a space arrives as `+`. A function that writes to the same prefix that starts it creates an endless, expensive loop.

## Stage 4: One broken helper stops everything

**Goal:** let independent tasks fail independently.

### Build it simply

The photos should also get labels, such as "beach". The quickest way is one more step inside `measure`, **before** it saves the result.

```bash
cat >> measure.mjs <<'EOF'

const findLabels = async () => {
  if (process.env.LABELS === "down") throw new Error("the label service doesn't answer");
  return "beach, sea"; // stands in for Amazon Rekognition
};
EOF
perl -pi -e 's/^(  const pixels = .*)$/$1\n  const labels = await findLabels();/; s/pixels = :pixels"/pixels = :pixels, labels = :labels"/; s/":pixels": pixels \}/":pixels": pixels, ":labels": labels }/' measure.mjs
```

Deploy it on a day when the label service has a problem:

```bash
./deploy.sh measure "BUCKET=$BUCKET,TABLE=dva-lab-photos,LABELS=down"
```

### Watch it break

Farah uploads a photo:

```bash
./app.sh farah small.png
```

Look at her photos:

```bash
sleep 5
./list.sh farah
```

It is `waiting` again. Measuring works perfectly, but the **other** task failed first. And when Lambda tries the event again, it repeats all of it, including the work that had succeeded.

### Fix it: one event, several listeners

Each task gets its own function. But S3 can't send the same event type for the same prefix to two functions. So S3 tells an **SNS topic**, and the topic tells everybody who has subscribed. This is the **fan-out** pattern.

Create the topic:

```bash
TOPIC_ARN=$(aws sns create-topic --name dva-lab-photo-added --query TopicArn --output text)
echo "export TOPIC_ARN=$TOPIC_ARN" >> lab.env
source lab.env
```

Allow your bucket, and no other, to publish to it:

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

Take the labels out of `measure`, and let it open the SNS envelope. The S3 event is now text **inside** the SNS message:

```bash
perl -0pi -e 's/\nconst findLabels = .*//s; s/  const labels = await findLabels\(\);\n//; s/, labels = :labels//; s/, ":labels": labels//; s/  for \(const \{ s3.*\n.*\n  \}/  for (const { Sns } of event.Records) {\n    for (const { s3: { object } } of JSON.parse(Sns.Message).Records ?? []) {\n      await measure(decodeURIComponent(object.key.replaceAll("+", " ")));\n    }\n  }/' measure.mjs
```

Save this as `label.mjs`:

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

S3 also sends a test message without `Records` to the topic. That is what `?? []` is for.

Give `label` its own, smaller role:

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

Create it while the label service is still down:

```bash
./deploy.sh label TABLE=dva-lab-photos,LABELS=down
```

Deploy the smaller `measure`:

```bash
./deploy.sh measure "BUCKET=$BUCKET,TABLE=dva-lab-photos"
```

Subscribe both functions, and allow the topic to call them:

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

Let the bucket tell the topic, and no longer the function:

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

### Prove it

Gita uploads a photo:

```bash
./app.sh gita small.png
```

Look at her photos:

```bash
sleep 5
./list.sh gita
```

The photo is `ready`, with its size. Only the labels are missing. The label service recovers:

```bash
./deploy.sh label TABLE=dva-lab-photos,LABELS=up
```

Hugo uploads a photo:

```bash
./app.sh hugo small.png
```

Look at his photos:

```bash
sleep 5
./list.sh hugo
```

Now both tasks have done their part. On AWS, Gita's labels appear too: Lambda tries a failed asynchronous event **twice more**, after one minute and after two more minutes.

- [ ] You can add a third task without changing the first two

> **For the exam:** SNS to Lambda is fine for short outages. If a listener may be down for hours, put an **SQS queue** between the topic and the function. "Several systems need the same event" means SNS or EventBridge, never one queue for all.

## Stage 5: Ben looks at Ana's photos

**Goal:** sign a link only after you have checked who is asking.

### Build it simply

Users want to see their photos. `show` signs a download link for the key that the app asks for.

Save this as `show.mjs`:

```javascript
import { GetObjectCommand, S3Client } from "@aws-sdk/client-s3";
import { getSignedUrl } from "@aws-sdk/s3-request-presigner";

const s3 = new S3Client({});

export const handler = async ({ user, key }) => {
  const command = new GetObjectCommand({ Bucket: process.env.BUCKET, Key: key });
  return { url: await getSignedUrl(s3, command, { expiresIn: 86400 }) };
};
```

It may read photos:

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

Create it:

```bash
./deploy.sh show "BUCKET=$BUCKET"
```

### Watch it break

Ana's newest photo has a key. Anybody who ever saw a link knows it, because the key is part of the address:

```bash
./app.sh ana small.png
KEY=$(cat last-key.txt)
```

Ben asks for that key:

```bash
./invoke.sh show "{\"user\": \"ben\", \"key\": \"$KEY\"}" > /dev/null
```

He opens the link:

```bash
curl -s -o stolen.png -w 'HTTP %{http_code}, %{size_download} bytes\n' \
  "$(sed -E 's/.*"url": ?"([^"]+)".*/\1/' reply.json)"
```

Ben has Ana's photo. The bucket is private and the link is signed, but your **function** vouched for him without asking who he is.

There is a second problem. The link claims to work for 24 hours. But it is signed with the function's temporary credentials, so it dies when they do, whatever `expiresIn` says.

### Fix it: look up the owner

The app sends only a photo ID. The function looks it up **under the signed-in user**, and builds the key itself.

Save this as `show.mjs`:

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

Allow it to read the table:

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

Deploy it:

```bash
./deploy.sh show "BUCKET=$BUCKET,TABLE=dva-lab-photos"
```

### Prove it

Take the ID out of Ana's key:

```bash
PHOTO_ID=$(basename "$KEY" .png)
```

Ben tries again:

```bash
./invoke.sh show "{\"user\": \"ben\", \"id\": \"$PHOTO_ID\"}"
```

Ana asks for her own photo:

```bash
./invoke.sh show "{\"user\": \"ana\", \"id\": \"$PHOTO_ID\"}" > /dev/null
curl -s -o mine.png -w 'HTTP %{http_code}, %{size_download} bytes\n' \
  "$(sed -E 's/.*"url": ?"([^"]+)".*/\1/' reply.json)"
```

Ben gets `photo not found`, and Ana gets her photo. The answer doesn't even tell Ben that the photo exists.

> **Still a limit:** here, the caller simply says who they are. In a real system the user must come from a **verified token**. That is the first stage of the Week 2 project.

- [ ] You can explain why a signed link proves nothing about the person who opens it

> **For the exam:** a presigned link lasts up to 7 days if an IAM user's keys signed it. Signed with a role, it ends at the latest when the role's temporary credentials expire.

## Stage 6: The bill grows every month

**Goal:** let the bucket clean up after itself.

### Watch it break

Look at what you store:

```bash
aws s3 ls "s3://$BUCKET" --recursive --summarize | tail -n 2
```

Nothing ever leaves this bucket. Photos in the old place, `photos/large.png` and `photos/holiday.png`, belong to nobody. Most photos are viewed in their first weeks and hardly ever again, but they always cost the same.

If 10,000 users store 1 GB each, that is 10 TB. At about US$0.025 per GB and month, you pay some US$250 **every** month, and more each month. Nobody will delete files by hand.

### Fix it: lifecycle rules

Move the old, ownerless files to their own prefix first:

```bash
aws s3 mv "s3://$BUCKET/photos/" "s3://$BUCKET/old/" --recursive \
  --exclude "*/*" --quiet
```

Then say what should happen to objects as they get older:

Save this as `lifecycle.json`:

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

Give the rules to the bucket:

```bash
aws s3api put-bucket-lifecycle-configuration --bucket "$BUCKET" \
  --lifecycle-configuration file://lifecycle.json
```

### Prove it

You can't wait 90 days, but you can read the rules back:

```bash
aws s3api get-bucket-lifecycle-configuration --bucket "$BUCKET" \
  --query "Rules[].[ID, Status]" --output text
```

- **Glacier Instant Retrieval** still answers in milliseconds, so the app doesn't change. Storing costs much less, and reading costs more. That fits photos that are rarely opened.
- **Incomplete multipart uploads** are parts of files that never finished. You pay for them, but `aws s3 ls` doesn't show them.

- [ ] You can say why Glacier **Deep Archive** would be wrong for an app that shows photos

> **For the exam:** lifecycle rules run about once a day, and cost nothing to have. "Access patterns are unknown" points to **S3 Intelligent-Tiering** instead.

## What you built

| It broke because | You added | Remember |
| --- | --- | --- |
| Files went through the function | A presigned upload link | 6 MB is the limit for a synchronous call |
| Users chose the keys | A prefix per user and a random ID | S3 overwrites without a warning |
| The app had to report the upload | An S3 event | Trust what happened, not what you are told |
| One function did every task | SNS fan-out | Independent tasks fail independently |
| Any key was signed | A check of the owner | A signature is your promise |
| Nothing was ever removed | Lifecycle rules | Storage costs come back every month |

### Go further

- [ ] Limit uploads to 10 MB with a presigned **POST**.
- [ ] Show the photos through CloudFront, and explain when a signed cookie is better than a signed URL.
- [ ] Replace the stand-in with a real call to Amazon Rekognition `DetectLabels`, with a real picture.

## Clean up

Empty and delete the bucket:

```bash
source lab.env
aws s3 rm "s3://$BUCKET" --recursive --quiet
aws s3api delete-bucket --bucket "$BUCKET"
```

Delete the topic's subscriptions, the topic and the table:

```bash
for arn in $(aws sns list-subscriptions-by-topic --topic-arn "$TOPIC_ARN" \
  --query "Subscriptions[].SubscriptionArn" --output text); do
  aws sns unsubscribe --subscription-arn "$arn"
done
aws sns delete-topic --topic-arn "$TOPIC_ARN"
aws dynamodb delete-table --table-name dva-lab-photos --query TableDescription.TableStatus
```

Delete the functions and their roles:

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

Check that nothing is left. All three lists should be empty:

```bash
aws lambda list-functions --query "Functions[?starts_with(FunctionName, 'dva-lab')].FunctionName"
aws iam list-roles --query "Roles[?starts_with(RoleName, 'dva-lab')].RoleName"
aws s3api list-buckets --query "Buckets[?starts_with(Name, 'dva-lab')].Name"
```

- [ ] All three lists are empty

## Flashcards

- Largest request for a synchronous Lambda call? :: 6 MB, and the same for the answer.
- How do apps send large files to S3 safely? :: With a presigned link, directly to S3.
- What happens if you `PUT` to an existing S3 key? :: The object is replaced without an error. With versioning, the old one stays as an older version.
- Which two settings let S3 start a function? :: A bucket notification, and a resource-based permission on the function.
- Two functions need the same S3 event. What do you use? :: SNS or EventBridge between the bucket and the functions.
- Why can a link with `expiresIn: 86400` stop working earlier? :: It was signed with temporary credentials, and ends with them.
- Which storage class is cheap and still answers in milliseconds? :: S3 Glacier Instant Retrieval.
- Which rule removes parts of uploads that never finished? :: `AbortIncompleteMultipartUpload`.

## Sources

- [Lambda quotas](https://docs.aws.amazon.com/lambda/latest/dg/gettingstarted-limits.html)
- [Download and upload objects with presigned URLs](https://docs.aws.amazon.com/AmazonS3/latest/userguide/using-presigned-url.html)
- [Amazon S3 Event Notifications](https://docs.aws.amazon.com/AmazonS3/latest/userguide/EventNotifications.html)
- [Fanout to Lambda functions](https://docs.aws.amazon.com/sns/latest/dg/sns-lambda-as-subscriber.html)
- [Managing the lifecycle of objects](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lifecycle-mgmt.html)

## Question 1

**Domain:** Development with AWS Services
**Topic:** Amazon S3

Users upload videos of up to 200 MB through API Gateway and a Lambda function that writes them to S3. Uploads of small files work, and large ones fail.

Which solution needs the LEAST operational overhead?

- A. Raise the function's memory to 10,240 MB
- B. Compress the videos in the app before the upload
- C. Return a presigned URL from the function, and upload from the app to S3
- D. Run an upload server on Amazon ECS

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The request passes API Gateway (10 MB) and Lambda (6 MB), and these limits don't depend on memory (A). With a presigned URL, the file goes directly to S3. Videos are already compressed (B). A server (D) works, but you have to run it.

</details>

## Question 2

**Domain:** Development with AWS Services
**Topic:** Event-driven design

After each upload to a bucket, one function must create a preview and another must update a search index. Saving the notification for the second function fails with a message about overlapping configurations.

What should the developer do?

- A. Send the event to an SNS topic, and subscribe both functions
- B. Call the second function at the end of the first one
- C. Copy each object to a second bucket
- D. Let the app call the second function

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** S3 doesn't allow two notifications for the same event type and an overlapping prefix. A topic delivers one event to many listeners, and each can fail without the other. Calling one from the other (B) couples them, copies (C) double the storage, and the app (D) may close too early.

</details>

## Question 3

**Domain:** Security
**Topic:** Presigned URLs

An application returns presigned URLs for any object key in the request. A security review finds that customers can download other customers' invoices. The bucket blocks all public access.

What is the cause?

- A. Block Public Access must also be turned on for the account
- B. The function signs without checking that the object belongs to the caller
- C. The bucket needs a CORS configuration
- D. Presigned URLs can't be used with private buckets

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** A presigned URL carries the rights of whoever signed it. So the function has to check the owner first. The bucket isn't public (A), CORS (C) only affects browsers, and private buckets are exactly what presigned URLs are for (D).

</details>
