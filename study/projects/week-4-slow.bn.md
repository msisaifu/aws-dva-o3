# সপ্তাহ 4-এর প্রজেক্ট: checkout ধীর, কিন্তু কেন কেউ জানে না

**Domains:** Troubleshooting and Optimization, Development with AWS Services

একটি online দোকানের team-এ এটি আপনার প্রথম সপ্তাহ। Customer-রা লিখছেন: "Checkout শেষই হয় না", আর "Failed হয়েছে, টাকা কাটল কি না জানি না"। Code আছে, log-ও আছে, কিন্তু উত্তর নেই। এই প্রজেক্টে আপনি incident-এর সময় একজন engineer যেভাবে কাজ করেন, সেভাবে কাজ করবেন: প্রথমে সমস্যাটি **দেখা যায়** এমন করবেন, তারপর system যেন নিজেই তা **জানায়** সেই ব্যবস্থা করবেন, আর কেবল তার পরেই সেটিকে **দ্রুত** করবেন।

```flow
একজন customer: 25টি product-এর basket নিয়ে `checkout`
`checkout` function: তিনটি supplier-কে **একই সময়ে** জিজ্ঞেস করে, প্রতিটির সময়সীমা আছে
Stock | Tax | Delivery
**DynamoDB**: এক request-এ 25টি product
**CloudWatch**: প্রতিটি লাইনে একটি order ID, আর order fail করলে alarm
```

> **প্রজেক্ট যেভাবে করবেন:** প্রতিটি পর্বে একই চারটি অংশ আছে। **সহজভাবে বানান**, **কোথায় ভাঙে দেখুন**, **সমাধান**, **প্রমাণ দেখুন**। প্রতিটি সমাধানের আগে ও পরে মাপুন, আর সংখ্যাগুলো লিখে রাখুন।

## Objectives

- [ ] এমন log লেখা, যেখানে একজন customer-কে খুঁজে পাওয়া যায়
- [ ] একটি log লাইনকে metric ও alarm-এ পরিণত করা
- [ ] সংখ্যা দেখে ধীর ধাপটি খুঁজে বের করা, আর ধাপগুলো পাশাপাশি চালানো
- [ ] কোনো supplier আটকে গেলেও দোকান খোলা রাখা
- [ ] অনেকগুলো ছোট database call-এর বদলে একটি call করা

## পর্ব 0: প্রস্তুতি

### যা যা লাগবে

- শেখার জন্য ব্যবহার করেন এমন একটি AWS account, আসল system চলে এমন account কখনো নয়
- এমন একটি IAM identity, যা Lambda, DynamoDB, CloudWatch, IAM ও CloudWatch Logs manage করতে পারে। Root user ব্যবহার করবেন না।
- AWS CLI version 2, `zip`, `curl`, আর bash বা zsh চলে এমন একটি terminal। Windows-এ WSL ব্যবহার করুন।

Code **Node.js**-এ লেখা, আর সেটি AWS-এ চলে। তাই কোনো ধাপে না বললে আপনাকে Node.js install করতে হবে না।

### ধাপ 0.1: একটি folder তৈরি করুন

```bash
mkdir -p ~/dva-slow && cd ~/dva-slow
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

### ধাপ 0.3: পরীক্ষার জন্য তিনটি supplier

দোকানটি অন্য তিনটি কোম্পানিকে জিজ্ঞেস করে: stock-এ আছে কি, tax কত, আর কবে delivery দেওয়া যাবে? একটি function তিনটিরই ভূমিকা নেয়, আর প্রতিটি বাস্তবের মতোই ধীর।

এটি `supplier.mjs` নামে সেভ করুন:

```javascript
import { setTimeout as wait } from "node:timers/promises";

const suppliers = {
  stock: { ms: 600, answer: { inStock: true } },
  tax: { ms: 700, answer: { percent: 9 } },
  delivery: { ms: 900, answer: { days: 1 } },
};

export const handler = async ({ name, orderId, postcode }) => {
  const { ms, answer } = suppliers[name];
  await wait(process.env.SLOW === name ? 20_000 : ms);
  if (name === "tax" && postcode === "0000") throw new Error("unknown postcode");
  console.log(JSON.stringify({ level: "info", event: "answered", orderId, name }));
  return answer;
};
```

এটি তৈরি করুন, আর যেদিন এটি খুব ধীর হবে সেদিনের জন্য যথেষ্ট সময় দিন:

```bash
./role.sh supplier
./deploy.sh supplier
aws lambda update-function-configuration --function-name dva-lab-supplier --timeout 30 --query Timeout
aws lambda wait function-updated-v2 --function-name dva-lab-supplier
```

> **খরচ:** এখানকার সবকিছু কয়েক cent-এর মধ্যেই থাকে। একটি alarm-এর খরচ মাসে US$0.10, হিসাব হয় ঘণ্টা ধরে। শেষে cleanup করুন।

## পর্ব 1: এই error কার?

**লক্ষ্য:** log-এ অনেকের মধ্যে একজন customer-কে খুঁজে পাওয়া।

### সহজভাবে বানান

Checkout-টি আপনি যেমন পেয়েছেন, এটি ঠিক তেমন। এটি `checkout.mjs` নামে সেভ করুন:

```javascript
import { InvokeCommand, LambdaClient } from "@aws-sdk/client-lambda";

const lambda = new LambdaClient({});

const ask = async (name, details) => {
  const { FunctionError, Payload } = await lambda.send(new InvokeCommand({
    FunctionName: "dva-lab-supplier",
    Payload: JSON.stringify({ name, ...details }),
  }));
  const answer = JSON.parse(Buffer.from(Payload).toString());
  if (FunctionError) throw new Error(answer.errorMessage);
  return answer;
};

export const handler = async ({ orderId, postcode }) => {
  const start = Date.now();
  console.log("checkout started");
  try {
    const stock = await ask("stock", { orderId });
    console.log("stock ok");
    const tax = await ask("tax", { orderId, postcode });
    console.log("tax ok");
    const delivery = await ask("delivery", { orderId });
    console.log("delivery ok");
    return { statusCode: 200, orderId, ms: Date.now() - start, stock, tax, delivery };
  } catch (error) {
    console.log("something went wrong");
    return { statusCode: 500, problem: "please try again" };
  }
};
```

এটি supplier-দের call করতে পারবে:

```bash
cat > checkout-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "lambda:InvokeFunction",
      "Resource": "arn:aws:lambda:${AWS_REGION}:${ACCOUNT_ID}:function:dva-lab-supplier"
    }
  ]
}
EOF
./role.sh checkout
./deploy.sh checkout
```

কিছু একটা order করুন:

```bash
./invoke.sh checkout '{"orderId": "o-1", "postcode": "2000"}'
```

এটি কাজ করে, আর 2 সেকেন্ডের বেশি সময় নেয়। `ms`-এর মান মনে রাখুন।

### কোথায় ভাঙে দেখুন

এটি `rush.sh` নামে সেভ করুন। দশজন customer একই সময়ে order করেন, আর 7 নম্বরের postcode ভুল:

```bash
#!/bin/bash
order() {
  postcode=2000
  if [ "$2" = 7 ]; then postcode=0000; fi
  aws lambda invoke --function-name dva-lab-checkout --cli-binary-format raw-in-base64-out \
    --payload "{\"orderId\": \"$1-$2\", \"postcode\": \"$postcode\"}" "answer-$2.json" > /dev/null
}
export -f order
seq 10 | xargs -P 5 -I{} bash -c "order $1 {}"
cat answer-*.json | grep -oE '"statusCode": ?[0-9]+' | sort | uniq -c
rm -f answer-*.json
```

তাঁদের ঢুকতে দিন:

```bash
chmod +x rush.sh
./rush.sh mon
```

Customer `mon-7` ফোন করে অভিযোগ করছেন। Log দেখে তাঁকে সাহায্য করুন:

```bash
sleep 5
aws logs tail /aws/lambda/dva-lab-checkout --since 5m --format short \
  | grep -E "checkout|ok|wrong" | tail -n 30
```

**কারও একজনের** কিছু একটা ভুল হয়েছে, **কোনো একটা** কারণে। সব customer-এর লাইন মিশে আছে, কোনোটিতে order ID নেই, আর আসল error message ফেলে দেওয়া হয়েছে। আপনি শুধু অনুমান করতে পারেন।

### সমাধান: প্রতি লাইনে একটি JSON object, সবসময় order ID-সহ

এটি `checkout.mjs` নামে সেভ করুন:

```javascript
import { InvokeCommand, LambdaClient } from "@aws-sdk/client-lambda";

const lambda = new LambdaClient({});
const log = (level, event, details) => console.log(JSON.stringify({ level, event, ...details }));

const ask = async (name, details) => {
  const start = Date.now();
  const { FunctionError, Payload } = await lambda.send(new InvokeCommand({
    FunctionName: "dva-lab-supplier",
    Payload: JSON.stringify({ name, ...details }),
  }));
  const answer = JSON.parse(Buffer.from(Payload).toString());
  log("info", "asked", { orderId: details.orderId, name, ms: Date.now() - start });
  if (FunctionError) throw new Error(`${name}: ${answer.errorMessage}`);
  return answer;
};

export const handler = async ({ orderId, postcode }) => {
  const start = Date.now();
  try {
    const stock = await ask("stock", { orderId });
    const tax = await ask("tax", { orderId, postcode });
    const delivery = await ask("delivery", { orderId });
    const ms = Date.now() - start;
    log("info", "checkout", { orderId, ms });
    return { statusCode: 200, orderId, ms, stock, tax, delivery };
  } catch (error) {
    log("error", "checkout", { orderId, ms: Date.now() - start, problem: error.message });
    return { statusCode: 500, problem: "please try again", orderId };
  }
};
```

Deploy করুন:

```bash
./deploy.sh checkout
```

### প্রমাণ দেখুন

পরদিন একই customer-রা আবার আসেন:

```bash
./rush.sh tue
```

এটি `find.sh` নামে সেভ করুন। এটি **দুটি** function-এর log-এই একটি order খোঁজে:

```bash
#!/bin/bash
for name in checkout supplier; do
  echo "$name:"
  aws logs filter-log-events --log-group-name "/aws/lambda/dva-lab-$name" \
    --filter-pattern "{ \$.orderId = \"$1\" }" --query "events[].[message]" --output text
done
```

7 নম্বর customer ফোন করছেন:

```bash
chmod +x find.sh
sleep 5
./find.sh tue-7
```

এখন দশ সেকেন্ডেই তাঁকে বলতে পারবেন: tax office আপনার postcode চেনে না। আর order ID supplier পর্যন্ত সঙ্গে যায় বলে একটি order-কে কয়েকটি system জুড়ে অনুসরণ করা যায়। এমন ID-কে **correlation ID** বলে।

- [ ] প্রতিটি log লাইনের যে তিনটি প্রশ্নের উত্তর দেওয়া উচিত, সেগুলো বলতে পারেন: কে, কী, আর কতক্ষণ

> **পরীক্ষার জন্য:** **CloudWatch Logs Insights** দিয়ে JSON field নিয়ে প্রশ্ন করা যায়: `filter event = "asked" | stats avg(ms), pct(ms, 99) by name`। **AWS X-Ray** নিজেই একটি request-এর পথ সব service জুড়ে এঁকে দেখায়।

## পর্ব 2: Alarm-এর আগে customer-এর ফোন আসে

**লক্ষ্য:** customer অভিযোগ করার আগেই সমস্যার খবর পাওয়া।

### কোথায় ভাঙে দেখুন

7 নম্বর order fail করেছে। Lambda এ নিয়ে কী ভাবে, জিজ্ঞেস করুন:

```bash
aws lambda invoke --function-name dva-lab-checkout --cli-binary-format raw-in-base64-out \
  --payload '{"orderId": "wed-1", "postcode": "0000"}' \
  --query "[StatusCode, FunctionError]" --output text reply.json
```

`200`, কোনো error নেই। আপনার code error-টি **catch** করে ভদ্র একটি উত্তর দিয়েছে, তাই Lambda-র কাছে এই run সফল। `Errors` metric 0-তেই থাকে, আর এর ওপর বসানো alarm সারাদিন ঘুমিয়ে কাটাত।

### সমাধান: আপনার কাছে যা জরুরি, তা গুনুন

আপনার log সত্যিটা আগে থেকেই জানে। একটি **metric filter** মিলে যাওয়া লাইনকে সংখ্যায় পরিণত করে:

```bash
aws logs put-metric-filter --log-group-name /aws/lambda/dva-lab-checkout \
  --filter-name failed-checkouts --filter-pattern '{ $.level = "error" && $.event = "checkout" }' \
  --metric-transformations metricName=FailedCheckouts,metricNamespace=DvaLab,metricValue=1,defaultValue=0
```

এমন একটি alarm যোগ করুন, যা এক মিনিটে 2টির বেশি checkout fail করলে বেজে ওঠে:

```bash
aws cloudwatch put-metric-alarm --alarm-name dva-lab-failed-checkouts \
  --namespace DvaLab --metric-name FailedCheckouts --statistic Sum --period 60 \
  --evaluation-periods 1 --threshold 2 --comparison-operator GreaterThanThreshold \
  --treat-missing-data notBreaching
```

বাস্তবে `--alarm-actions`-এ একটি SNS topic দেওয়া থাকে, যা কাউকে ঘুম থেকে জাগায়।

### প্রমাণ দেখুন

এটি `alarm.sh` নামে সেভ করুন:

```bash
#!/bin/bash
aws cloudwatch describe-alarms --alarm-names dva-lab-failed-checkouts \
  --query "MetricAlarms[0].StateValue" --output text
```

পরপর ছয়টি order fail করে:

```bash
chmod +x alarm.sh
for n in 2 3 4 5 6 7; do
  ./invoke.sh checkout "{\"orderId\": \"wed-$n\", \"postcode\": \"0000\"}"
done
```

দুই মিনিট অপেক্ষা করে alarm-টি পড়ুন:

```bash
sleep 120
./alarm.sh
```

এটি `ALARM` দেখায়। (AWS-এ কয়েক মিনিট পরে এটি নিজেই `OK`-তে ফেরে, কারণ আর কোনো order fail করছে না।) একটি failed order কাউকে জাগায় না, কিন্তু এক মিনিটে কয়েকটি হলে জাগায়।

- [ ] বলতে পারেন, Lambda-র `Errors`-এর ওপর বসানো alarm কেন চুপ থাকত

> **পরীক্ষার জন্য:** metric filter শুধু সেই লাইনগুলোতে কাজ করে, যেগুলো filter তৈরির **পরে** আসে। **Embedded metric format** (EMF) দিয়ে আপনার function সরাসরি log লাইনেই metric লেখে, কোনো API call বা filter ছাড়াই।

## পর্ব 3: তিনটি supplier, একটির পর একটি

**লক্ষ্য:** দ্রুত করা, তবে সংখ্যা যেখানে দেখায় সেখানে।

### কোথায় ভাঙে দেখুন

এখন আপনার হাতে সংখ্যা আছে। সময়টা কোথায় যাচ্ছে?

```bash
./invoke.sh checkout '{"orderId": "thu-1", "postcode": "2000"}'
sleep 5
./find.sh thu-1
```

`asked`-এর তিনটি `ms` মান যোগ করুন। এই যোগফলই customer-এর পুরো অপেক্ষার সময়। প্রতিটি supplier আগেরটির জন্য অপেক্ষা করে, অথচ কারোরই অন্যের উত্তর দরকার নেই। বেশি memory এখানে কাজে আসবে না: function-টি হিসাব করছে না, **অপেক্ষা** করছে।

### সমাধান: সবাইকে একই সময়ে জিজ্ঞেস করুন

```bash
perl -0pi -e 's/    const stock = .*?delivery", \{ orderId \}\);\n/    const [stock, tax, delivery] = await Promise.all([\n      ask("stock", { orderId }),\n      ask("tax", { orderId, postcode }),\n      ask("delivery", { orderId }),\n    ]);\n/s' checkout.mjs
grep -A 4 "Promise.all" checkout.mjs
```

Deploy করুন:

```bash
./deploy.sh checkout
```

### প্রমাণ দেখুন

আবার order করুন:

```bash
./invoke.sh checkout '{"orderId": "thu-2", "postcode": "2000"}'
```

Customer এখন সবার জন্য নয়, শুধু **সবচেয়ে ধীর** supplier-এর জন্য অপেক্ষা করেন। আর Lambda সময় ধরে টাকা নেয় বলে checkout-এর খরচও অর্ধেকের কম হয়।

- [ ] বলতে পারেন, কখন দুটি ধাপ পাশাপাশি চালানো **যাবে না**

> **পরীক্ষার জন্য:** Lambda memory-র অনুপাতে processor-এর ক্ষমতা দেয়। 1,769 MB-তে একটি function পুরো একটি vCPU পায়। তাই বেশি memory **হিসাব** দ্রুত করে, অপেক্ষা নয়। **AWS Lambda Power Tuning** মেপে দেখে সবচেয়ে সস্তা setting খুঁজে দেয়।

## পর্ব 4: একটি supplier সবাইকে টেনে নামায়

**লক্ষ্য:** অন্যের সমস্যা আপনার কতটা ক্ষতি করতে পারবে, তার সীমা বেঁধে দেওয়া।

### কোথায় ভাঙে দেখুন

আজ delivery কোম্পানির একটি সমস্যা হয়েছে। এটি না করে দেয় না, শুধু উত্তরই দেয় না:

```bash
./deploy.sh supplier SLOW=delivery
```

একজন customer order করেন:

```bash
./invoke.sh checkout '{"orderId": "fri-1", "postcode": "2000"}'
```

10 সেকেন্ড পরে Lambda function-টি থামিয়ে দেয়: **`Task timed out`**। Stock ও tax অনেক আগেই উত্তর দিয়েছিল। Log-এ order-টি খুঁজুন:

```bash
sleep 5
./find.sh fri-1
```

`checkout` লাইনটি নেই, `info`-ও না, `error`-ও না। লেখার আগেই function-টি কেটে দেওয়া হয়েছে। তাই আপনার alarm-ও চুপ। এমন এক ঘণ্টায় প্রত্যেক customer পুরো 10 সেকেন্ড একটি function আটকে রাখেন, যতক্ষণ না আপনার account-এর concurrency ফুরিয়ে যায়। তখন যেসব page-এর delivery দরকারই নেই, সেগুলোও কাজ করা বন্ধ করে।

### সমাধান: প্রতিটি call-এর সময়সীমা, আর একটি plan B

অন্য system-এ প্রতিটি call-এর জন্য দুটি সিদ্ধান্ত লাগে: কতক্ষণ অপেক্ষা করব, আর তারপর কী করব?

- **Delivery** অপরিহার্য নয়। Supplier ফিরে না আসা পর্যন্ত "3 to 5 days" ভালো উত্তর।
- **Tax** সঠিক হতেই হবে। এটি ছাড়া order fail করতেই হবে, তবে **দ্রুত** এবং পরিষ্কার message-সহ।

এটি `checkout.mjs` নামে সেভ করুন:

```javascript
import { InvokeCommand, LambdaClient } from "@aws-sdk/client-lambda";

const lambda = new LambdaClient({});
const log = (level, event, details) => console.log(JSON.stringify({ level, event, ...details }));

const ask = async (name, details, planB) => {
  const start = Date.now();
  const note = (level, more) => log(level, "asked", { orderId: details.orderId, name, ms: Date.now() - start, ...more });
  try {
    const { FunctionError, Payload } = await lambda.send(
      new InvokeCommand({ FunctionName: "dva-lab-supplier", Payload: JSON.stringify({ name, ...details }) }),
      { abortSignal: AbortSignal.timeout(2500) },
    );
    const answer = JSON.parse(Buffer.from(Payload).toString());
    if (FunctionError) throw new Error(answer.errorMessage);
    note("info");
    return answer;
  } catch (error) {
    note("warning", { problem: error.message, planB: Boolean(planB) });
    if (planB) return planB;
    throw new Error(`${name}: ${error.message}`);
  }
};

export const handler = async ({ orderId, postcode }) => {
  const start = Date.now();
  try {
    const [stock, tax, delivery] = await Promise.all([
      ask("stock", { orderId }),
      ask("tax", { orderId, postcode }),
      ask("delivery", { orderId }, { days: "3 to 5" }),
    ]);
    const ms = Date.now() - start;
    log("info", "checkout", { orderId, ms });
    return { statusCode: 200, orderId, ms, stock, tax, delivery };
  } catch (error) {
    log("error", "checkout", { orderId, ms: Date.now() - start, problem: error.message });
    return { statusCode: 500, problem: "please try again", orderId };
  }
};
```

Deploy করুন:

```bash
./deploy.sh checkout
```

### প্রমাণ দেখুন

Delivery কোম্পানি এখনো আটকে আছে:

```bash
./invoke.sh checkout '{"orderId": "fri-2", "postcode": "2000"}'
```

Customer কিনতে পারেন, কখনোই না-র বদলে 2.5 সেকেন্ড পরে। এবার **tax** office আটকে যায়:

```bash
./deploy.sh supplier SLOW=tax
./invoke.sh checkout '{"orderId": "fri-3", "postcode": "2000"}'
```

দুটি order সম্পর্কে কী জানা যায়, পড়ুন:

```bash
sleep 5
./find.sh fri-2
./find.sh fri-3
```

`fri-3` fail করে, তবে 2.5 সেকেন্ডেই, কারণসহ এবং আপনার alarm-এর জন্য একটি `error` লাইনসহ। সব supplier ঠিক হয়ে যায়:

```bash
./deploy.sh supplier SLOW=nobody
```

- [ ] আপনার নিজের কাজের এমন একটি supplier-এর নাম বলতে পারেন, যার কোনো সময়সীমা নেই

> **পরীক্ষার জন্য:** সময়সীমাগুলো একটির ভেতরে আরেকটি আঁটতে হবে: call-এর সীমা সবচেয়ে ছোট, তারপর function-এর, তারপর caller-এর। API Gateway-র **REST** API default-এ 29 সেকেন্ড অপেক্ষা করে, আর **HTTP** API সর্বোচ্চ 30 সেকেন্ড। Failed call আবার করুন **exponential backoff ও jitter** দিয়ে, আর শুধু তখনই, যখন আবার করলে কোনো ক্ষতি নেই।

## পর্ব 5: এক page-এর জন্য 25টি প্রশ্ন

**লক্ষ্য:** database-এর সঙ্গে কম বার কথা বলা।

### সহজভাবে বানান

Checkout basket-টিও দেখায়, নাম ও দাম আসে একটি table থেকে। সেটি তৈরি করুন:

```bash
aws dynamodb create-table --table-name dva-lab-products \
  --attribute-definitions AttributeName=id,AttributeType=S \
  --key-schema AttributeName=id,KeyType=HASH \
  --billing-mode PAY_PER_REQUEST --query TableDescription.TableStatus
aws dynamodb wait table-exists --table-name dva-lab-products
```

এতে 25টি product রাখুন, একটি `BatchWriteItem` সর্বোচ্চ এতগুলোই নেয়:

```bash
for n in $(seq 25); do
  printf '{"PutRequest": {"Item": {"id": {"S": "p-%s"}, "name": {"S": "Product %s"}, "cents": {"N": "%s"}}}}\n' \
    "$n" "$n" "$((n * 100))"
done | paste -s -d ',' - | sed 's/^/{"dva-lab-products": [/; s/$/]}/' > products.json
aws dynamodb batch-write-item --request-items file://products.json --query "length(UnprocessedItems)"
```

এটি `basket.mjs` নামে সেভ করুন। বেশিরভাগ মানুষ প্রথমে এই code-ই লেখেন:

```javascript
import { DynamoDBClient } from "@aws-sdk/client-dynamodb";
import { DynamoDBDocumentClient, GetCommand } from "@aws-sdk/lib-dynamodb";

const db = DynamoDBDocumentClient.from(new DynamoDBClient({}));
const TableName = "dva-lab-products";

export const handler = async ({ ids }) => {
  const start = Date.now();
  let requests = 0;
  const products = [];
  for (const id of ids) {
    const { Item } = await db.send(new GetCommand({ TableName, Key: { id } }));
    requests += 1;
    products.push(Item);
  }
  const total = products.reduce((sum, { cents }) => sum + cents, 0);
  return { products: products.length, total, requests, ms: Date.now() - start };
};
```

এটি table পড়তে পারবে:

```bash
cat > basket-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["dynamodb:GetItem", "dynamodb:BatchGetItem"],
      "Resource": "arn:aws:dynamodb:${AWS_REGION}:${ACCOUNT_ID}:table/dva-lab-products"
    }
  ]
}
EOF
./role.sh basket
./deploy.sh basket
```

### কোথায় ভাঙে দেখুন

এটি `basket.sh` নামে সেভ করুন। এটি list-এর প্রথম কয়েকটি product চায়:

```bash
#!/bin/bash
ids=$(seq "$1" | sed 's/.*/"p-&"/' | paste -s -d ',' -)
./invoke.sh basket "{\"ids\": [$ids]}"
```

একটি ছোট basket দুবার দেখুন:

```bash
chmod +x basket.sh
./basket.sh 2
./basket.sh 2
```

একটি বড় basket দুবার দেখুন:

```bash
./basket.sh 25
./basket.sh 25
```

**দ্বিতীয়** উত্তরগুলো তুলনা করুন, কারণ প্রথমগুলোতে function চালু হওয়ার সময়ও ধরা আছে। Development-এ সবাই দুটি product দিয়ে test করে। প্রতিটি বাড়তি product database-এ একবার যাওয়া-আসা বাড়ায়, তাই সবচেয়ে ভালো customer-রা, যাঁদের basket ভরা, সবচেয়ে বেশি অপেক্ষা করেন। এটিই **N+1 problem**।

### সমাধান: সবগুলোর জন্য একটি request

`BatchGetItem` এক request-এ 100টি পর্যন্ত item পড়ে। এটি `basket.mjs` নামে সেভ করুন:

```javascript
import { setTimeout as wait } from "node:timers/promises";
import { DynamoDBClient } from "@aws-sdk/client-dynamodb";
import { BatchGetCommand, DynamoDBDocumentClient } from "@aws-sdk/lib-dynamodb";

const db = DynamoDBDocumentClient.from(new DynamoDBClient({}));
const TableName = "dva-lab-products";

export const handler = async ({ ids }) => {
  const start = Date.now();
  let requests = 0;
  const products = [];
  let open = { [TableName]: { Keys: ids.map((id) => ({ id })) } };
  while (open?.[TableName]) {
    if (requests > 0) await wait(50 * 2 ** requests * Math.random());
    const { Responses, UnprocessedKeys } = await db.send(new BatchGetCommand({ RequestItems: open }));
    requests += 1;
    products.push(...Responses[TableName]);
    open = UnprocessedKeys;
  }
  const total = products.reduce((sum, { cents }) => sum + cents, 0);
  return { products: products.length, total, requests, ms: Date.now() - start };
};
```

- **`UnprocessedKeys`**: table ব্যস্ত থাকলে DynamoDB শুধু একটি অংশ ফেরত দেয়, আর বাকিগুলোর নাম জানায়। Loop না থাকলে basket থেকে product হারিয়ে যেত, কোনো error ছাড়াই।
- **উত্তরের ক্রম** আপনার key-গুলোর ক্রম নয়।

Deploy করুন:

```bash
./deploy.sh basket
```

### প্রমাণ দেখুন

দুটি basket-ই আবার দেখুন:

```bash
./basket.sh 2
./basket.sh 25
```

বড়টি দ্বিতীয়বার দেখুন:

```bash
./basket.sh 25
```

25টির বদলে একটি request, আর মোট দাম একই। Basket কত বড়, তাতে এখন আর তেমন কিছু যায় আসে না।

- [ ] বলতে পারেন, `UnprocessedKeys`-এর loop না থাকলে কী হতো

> **পরীক্ষার জন্য:** batch **সময়** বাঁচায়, read capacity নয়: 25টি item-এর খরচ 25টি আলাদা read-এর সমান। একই product বারবার পড়া হলে সামনে একটি cache বসান: DynamoDB-র জন্য **DAX**, অথবা **ElastiCache**।

## যা বানালেন

| যে কারণে ভেঙেছিল | যা যোগ করলেন | মনে রাখুন |
| --- | --- | --- |
| Log-এ কেউ একটি order খুঁজে পেত না | Correlation ID-সহ JSON লাইন | কে, কী, কতক্ষণ |
| Catch করা error চোখে পড়ত না | একটি metric filter ও একটি alarm | Customer-এর যা ক্ষতি করে, তা গুনুন |
| প্রতিটি ধাপ আগেরটির জন্য অপেক্ষা করত | `Promise.all` | আগে মাপুন, তারপর ঠিক করুন |
| একটি supplier আটকে গিয়েছিল | একটি সময়সীমা ও একটি plan B | কতক্ষণ অপেক্ষা করবেন, ঠিক করুন |
| প্রতিটি product-এর জন্য আলাদা যাওয়া-আসা | Loop-সহ `BatchGetItem` | অনেক ছোট request-এর চেয়ে অল্প কয়েকটি বড় request ভালো |

### আরও এগিয়ে যান

- [ ] `--tracing-config Mode=Active` দিয়ে X-Ray চালু করুন, আর trace-এ ধীর supplier-টি খুঁজুন।
- [ ] Embedded metric format-এ সময়টি metric হিসেবে লিখুন, আর 99th percentile-এর ওপর একটি alarm বসান।
- [ ] একটি **circuit breaker** যোগ করুন: পরপর 5 বার fail করলে এক মিনিট supplier-টিকে আর জিজ্ঞেস করবেন না।

## Clean up

Alarm ও table delete করুন:

```bash
source lab.env
aws cloudwatch delete-alarms --alarm-names dva-lab-failed-checkouts
aws dynamodb delete-table --table-name dva-lab-products --query TableDescription.TableStatus
```

Function, সেগুলোর log ও role delete করুন। Metric filter তার log group-এর সঙ্গেই চলে যায়:

```bash
for name in supplier checkout basket; do
  aws lambda delete-function --function-name "dva-lab-$name"
  aws logs delete-log-group --log-group-name "/aws/lambda/dva-lab-$name"
  aws iam delete-role-policy --role-name "dva-lab-$name-role" --policy-name access
  aws iam detach-role-policy --role-name "dva-lab-$name-role" \
    --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
  aws iam delete-role --role-name "dva-lab-$name-role"
done
```

`supplier`-এর নিজের কোনো policy কখনো ছিল না, তাই একটি "not found" message উপেক্ষা করুন। কিছু বাকি আছে কি না দেখুন। তিনটি list-ই খালি থাকার কথা:

```bash
aws lambda list-functions --query "Functions[?starts_with(FunctionName, 'dva-lab')].FunctionName"
aws iam list-roles --query "Roles[?starts_with(RoleName, 'dva-lab')].RoleName"
aws cloudwatch describe-alarms --alarm-name-prefix dva-lab --query "MetricAlarms[].AlarmName"
```

- [ ] তিনটি list-ই খালি

## Flashcards

- Correlation ID কী? :: এমন একটি ID, যা একটি request-এর সঙ্গে সব system-এ যায়, আর প্রতিটি log লাইনে থাকে।
- আপনার code একটি error catch করে status 500 ফেরত দেয়। Lambda-র `Errors` metric কী দেখায়? :: কিছুই না। Lambda-র কাছে run-টি সফল।
- Log লাইনকে CloudWatch metric-এ পরিণত করে কী? :: একটি metric filter, অথবা embedded metric format।
- বেশি memory কখন function-কে দ্রুত করে? :: যখন সেটি হিসাব করে। অন্যের জন্য অপেক্ষা করলে নয়।
- তিনটি call-এর `Promise.all` কতক্ষণ নেয়? :: তিনটির মধ্যে সবচেয়ে ধীরটি যতক্ষণ নেয়।
- অন্য system-এ প্রতিটি call-এর সঙ্গে কোন দুটি সিদ্ধান্ত থাকে? :: কতক্ষণ অপেক্ষা করবেন, আর তারপর কী করবেন।
- `UnprocessedKeys` নিয়ে কী করতে হবে? :: Exponential backoff দিয়ে সেগুলো আবার চাইতে হবে।
- আলাদা read-এর চেয়ে `BatchGetItem`-এ কি কম read capacity লাগে? :: না। এটি শুধু যাওয়া-আসা বাঁচায়, আর তাই সময়।

## Sources

- [Log and monitor Node.js Lambda functions](https://docs.aws.amazon.com/lambda/latest/dg/nodejs-logging.html)
- [Creating metrics from log events using filters](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/MonitoringLogData.html)
- [Configure Lambda function memory](https://docs.aws.amazon.com/lambda/latest/dg/configuration-memory.html)
- [Timeouts, retries, and backoff with jitter](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/)
- [BatchGetItem](https://docs.aws.amazon.com/amazondynamodb/latest/APIReference/API_BatchGetItem.html)

## Question 1

**Domain:** Troubleshooting and Optimization
**Topic:** Amazon CloudWatch

একটি Lambda function সব exception catch করে, JSON হিসেবে log করে এবং HTTP 500 উত্তর দেয়। Team চায়, মিনিটে 5টির বেশি request fail করলে একটি alarm বাজুক। `Errors` metric-এর ওপর বসানো alarm কখনো বাজে না।

কোন সমাধানে সবচেয়ে কম (FEWEST) পরিবর্তন লাগে?

- A. Log group-এ একটি metric filter, আর তার metric-এর ওপর একটি alarm
- B. `Duration` metric-এর ওপর একটি alarm
- C. দ্বিতীয় একটি function, যা প্রতি মিনিটে log পড়ে
- D. Function-টির জন্য বেশি reserved concurrency

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Catch করা exception Lambda-র কাছে error হিসেবে গোনা হয় না। কিন্তু log লাইনটি আগে থেকেই আছে, আর metric filter code না বদলেই সেটি গোনে। Duration (B) failure সম্পর্কে কিছু বলে না, C আসলে metric filter-ই নতুন করে বানায়, আর D কিছুই মাপে না।

</details>

## Question 2

**Domain:** Troubleshooting and Optimization
**Topic:** AWS Lambda

একটি function চারটি স্বাধীন web service একটির পর একটি call করে। প্রতিটিতে প্রায় 500 ms লাগে। Function-টির memory 128 MB, আর এটি খুব কম CPU ব্যবহার করে।

কোনটি চলার সময় সবচেয়ে বেশি (MOST) কমায়?

- A. Memory বাড়িয়ে 1,024 MB করা
- B. চারটি service একই সময়ে call করা
- C. Provisioned concurrency ব্যবহার করা
- D. Function-এর timeout বাড়ানো

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Function-টি 2 সেকেন্ড অপেক্ষা করে, পাশাপাশি চালালে অপেক্ষা প্রায় 500 ms। বেশি memory (A) বেশি CPU আনে, যা এখানে দরকার নেই। Provisioned concurrency (C) শুধু শুরুর সময় কমায়, আর timeout (D) কেবল একটি সীমা।

</details>

## Question 3

**Domain:** Development with AWS Services
**Topic:** Amazon DynamoDB

একটি application `BatchGetItem` দিয়ে 80টি item পড়ে। বেশি চাপের সময় ফলাফলে মাঝে মাঝে কিছু item থাকে না, অথচ কোনো exception আসে না।

Developer-এর কী করা উচিত?

- A. DynamoDB Streams চালু করা
- B. Call-টির বদলে একটি `Scan` ব্যবহার করা
- C. Table-টি দুই ভাগ করা
- D. উত্তরের `UnprocessedKeys` exponential backoff দিয়ে আবার চাওয়া

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** সব item-এর জন্য capacity যথেষ্ট না হলে operation-টি একটি অংশ নিয়ে সফল হয়, আর বাকিগুলো `UnprocessedKeys`-এ জানায়। Streams (A) পরিবর্তনের খবর দেয়। Scan (B) পুরো table পড়ে ও আরও বেশি capacity নেয়, আর দুটি table (C) এই আচরণ বদলায় না।

</details>
