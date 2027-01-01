# Week 4 project: the checkout is slow, and nobody knows why

**Domains:** Troubleshooting and Optimization, Development with AWS Services

It is your first week in the team of an online shop. Customers write: "The checkout takes for ever", and "It failed, and I don't know if I paid". There is code, and there are logs, but no answers. In this project you work like an engineer during an incident: first you make the problem **visible**, then you let the system **report** it, and only then do you make it **faster**.

```flow
A customer: `checkout` with a basket of 25 products
`checkout` function: asks three suppliers **at the same time**, each with a time limit
Stock | Tax | Delivery
**DynamoDB**: 25 products in one request
**CloudWatch**: one order ID in every line, and an alarm when orders fail
```

> **How to use a project:** every stage has the same four parts. **Build it simply**, **Watch it break**, **Fix it**, **Prove it**. Measure before and after each fix, and write the numbers down.

## Objectives

- [ ] Write logs in which you can find one customer
- [ ] Turn a log line into a metric and an alarm
- [ ] Find the slow step with numbers, and run steps side by side
- [ ] Keep the shop open when a supplier hangs
- [ ] Replace many small database calls with one

## Stage 0: Get ready

### What you need

- An AWS account that you use for learning, never one that runs real systems
- An IAM identity that can manage Lambda, DynamoDB, CloudWatch, IAM and CloudWatch Logs. Don't use the root user.
- AWS CLI version 2, `zip`, `curl`, and a terminal running bash or zsh. On Windows, use WSL.

The code is in **Node.js** and runs on AWS, so you don't have to install it, unless a stage says so.

### Step 0.1: Make a folder

```bash
mkdir -p ~/dva-slow && cd ~/dva-slow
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

### Step 0.3: Three suppliers to test with

The shop asks three other companies: is it in stock, how much is the tax, and when can it be delivered? One function plays all three, each as slow as in real life.

Save this as `supplier.mjs`:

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

Create it, and give it enough time for the day when it is very slow:

```bash
./role.sh supplier
./deploy.sh supplier
aws lambda update-function-configuration --function-name dva-lab-supplier --timeout 30 --query Timeout
aws lambda wait function-updated-v2 --function-name dva-lab-supplier
```

> **Cost:** everything here stays within a few cents. An alarm costs US$0.10 a month, charged by the hour. Finish with the clean-up.

## Stage 1: Whose error is this?

**Goal:** find one customer among many in the log.

### Build it simply

This is the checkout as you found it. Save this as `checkout.mjs`:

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

It may call the suppliers:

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

Order something:

```bash
./invoke.sh checkout '{"orderId": "o-1", "postcode": "2000"}'
```

It works, and takes more than 2 seconds. Remember `ms`.

### Watch it break

Save this as `rush.sh`. Ten customers order at the same time, and the postcode of number 7 is wrong:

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

Let them in:

```bash
chmod +x rush.sh
./rush.sh mon
```

Customer `mon-7` calls and complains. Help them with the log:

```bash
sleep 5
aws logs tail /aws/lambda/dva-lab-checkout --since 5m --format short \
  | grep -E "checkout|ok|wrong" | tail -n 30
```

Something went wrong, for **somebody**, for **some** reason. The lines of all customers are mixed, none has an order ID, and the real error message was thrown away. You could only guess.

### Fix it: one JSON object per line, always with the order ID

Save this as `checkout.mjs`:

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

Deploy it:

```bash
./deploy.sh checkout
```

### Prove it

The next day, the same customers come back:

```bash
./rush.sh tue
```

Save this as `find.sh`. It searches the logs of **both** functions for one order:

```bash
#!/bin/bash
for name in checkout supplier; do
  echo "$name:"
  aws logs filter-log-events --log-group-name "/aws/lambda/dva-lab-$name" \
    --filter-pattern "{ \$.orderId = \"$1\" }" --query "events[].[message]" --output text
done
```

Customer number 7 calls:

```bash
chmod +x find.sh
sleep 5
./find.sh tue-7
```

Now you can tell them in ten seconds: the tax office doesn't know your postcode. And because the order ID travels along to the supplier, you follow one order through several systems. Such an ID is called a **correlation ID**.

- [ ] You can name the three things that every log line should answer: who, what, and how long

> **For the exam:** with **CloudWatch Logs Insights**, you ask questions about JSON fields: `filter event = "asked" | stats avg(ms), pct(ms, 99) by name`. **AWS X-Ray** draws the path of one request through the services by itself.

## Stage 2: The customer calls before the alarm

**Goal:** hear of a problem before the customers complain.

### Watch it break

Order number 7 failed. Ask Lambda what it thinks about it:

```bash
aws lambda invoke --function-name dva-lab-checkout --cli-binary-format raw-in-base64-out \
  --payload '{"orderId": "wed-1", "postcode": "0000"}' \
  --query "[StatusCode, FunctionError]" --output text reply.json
```

`200`, and no error. Your code **caught** the error and gave a polite answer, so for Lambda the run was a success. The metric `Errors` stays at 0, and an alarm on it would sleep through the whole day.

### Fix it: count what matters to you

Your log already knows the truth. A **metric filter** turns matching lines into a number:

```bash
aws logs put-metric-filter --log-group-name /aws/lambda/dva-lab-checkout \
  --filter-name failed-checkouts --filter-pattern '{ $.level = "error" && $.event = "checkout" }' \
  --metric-transformations metricName=FailedCheckouts,metricNamespace=DvaLab,metricValue=1,defaultValue=0
```

Add an alarm that goes off when more than 2 checkouts fail within a minute:

```bash
aws cloudwatch put-metric-alarm --alarm-name dva-lab-failed-checkouts \
  --namespace DvaLab --metric-name FailedCheckouts --statistic Sum --period 60 \
  --evaluation-periods 1 --threshold 2 --comparison-operator GreaterThanThreshold \
  --treat-missing-data notBreaching
```

In real life, `--alarm-actions` names an SNS topic that wakes somebody up.

### Prove it

Save this as `alarm.sh`:

```bash
#!/bin/bash
aws cloudwatch describe-alarms --alarm-names dva-lab-failed-checkouts \
  --query "MetricAlarms[0].StateValue" --output text
```

Six orders fail in a row:

```bash
chmod +x alarm.sh
for n in 2 3 4 5 6 7; do
  ./invoke.sh checkout "{\"orderId\": \"wed-$n\", \"postcode\": \"0000\"}"
done
```

Wait two minutes, then read the alarm:

```bash
sleep 120
./alarm.sh
```

It says `ALARM`. (On AWS, it returns to `OK` some minutes later by itself, because no more orders fail.) One failed order doesn't wake anybody, and several in a minute do.

- [ ] You can say why an alarm on Lambda's `Errors` would have been silent

> **For the exam:** metric filters work only for lines that arrive **after** you create them. With the **embedded metric format** (EMF), your function writes metrics directly into its log line, without an API call and without a filter.

## Stage 3: Three suppliers, one after another

**Goal:** make it faster, where the numbers say so.

### Watch it break

You have numbers now. Where does the time go?

```bash
./invoke.sh checkout '{"orderId": "thu-1", "postcode": "2000"}'
sleep 5
./find.sh thu-1
```

Add up the three `ms` values of `asked`. Their sum is the customer's whole waiting time. Each supplier waits for the one before, although none needs the other's answer. More memory wouldn't help here: the function isn't calculating, it is **waiting**.

### Fix it: ask all at the same time

```bash
perl -0pi -e 's/    const stock = .*?delivery", \{ orderId \}\);\n/    const [stock, tax, delivery] = await Promise.all([\n      ask("stock", { orderId }),\n      ask("tax", { orderId, postcode }),\n      ask("delivery", { orderId }),\n    ]);\n/s' checkout.mjs
grep -A 4 "Promise.all" checkout.mjs
```

Deploy it:

```bash
./deploy.sh checkout
```

### Prove it

Order again:

```bash
./invoke.sh checkout '{"orderId": "thu-2", "postcode": "2000"}'
```

The customer now waits only for the **slowest** supplier, and not for all of them. And because Lambda charges by time, the checkout also costs less than half.

- [ ] You can say when you may **not** run two steps side by side

> **For the exam:** Lambda gives you processor power in proportion to memory. At 1,769 MB, a function has one full vCPU. So more memory speeds up **calculating**, but not waiting. **AWS Lambda Power Tuning** finds the cheapest setting by measuring.

## Stage 4: One supplier pulls everybody down

**Goal:** limit the damage that somebody else's problem can do.

### Watch it break

Today the delivery company has a problem. It doesn't refuse, it just doesn't answer:

```bash
./deploy.sh supplier SLOW=delivery
```

A customer orders:

```bash
./invoke.sh checkout '{"orderId": "fri-1", "postcode": "2000"}'
```

After 10 seconds, Lambda stops the function: **`Task timed out`**. Stock and tax had answered long ago. Look for the order in the log:

```bash
sleep 5
./find.sh fri-1
```

There is no line `checkout`, neither `info` nor `error`. The function was cut off before it could write one. So your alarm is silent, too. During such an hour, every customer occupies a function for the full 10 seconds, until your account's concurrency is used up. Then even pages that need no delivery stop working.

### Fix it: a time limit for each call, and a plan B

Two decisions belong to every call to another system: how long do I wait, and what do I do then?

- **Delivery** isn't vital. "3 to 5 days" is a good answer, until the supplier is back.
- **Tax** has to be right. Without it, the order must fail, but **quickly** and with a clear message.

Save this as `checkout.mjs`:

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

Deploy it:

```bash
./deploy.sh checkout
```

### Prove it

The delivery company still hangs:

```bash
./invoke.sh checkout '{"orderId": "fri-2", "postcode": "2000"}'
```

The customer can buy, after 2.5 seconds instead of never. Now the **tax** office hangs:

```bash
./deploy.sh supplier SLOW=tax
./invoke.sh checkout '{"orderId": "fri-3", "postcode": "2000"}'
```

Read what you can know about both orders:

```bash
sleep 5
./find.sh fri-2
./find.sh fri-3
```

`fri-3` fails, but after 2.5 seconds, with a reason and an `error` line for your alarm. All suppliers recover:

```bash
./deploy.sh supplier SLOW=nobody
```

- [ ] You can name one supplier in your own work that has no time limit

> **For the exam:** the time limits must fit into each other: the call's limit is the shortest, then the function's, then the caller's. An API Gateway **REST** API waits 29 seconds by default, and an **HTTP** API 30 seconds at most. Repeat failed calls with **exponential backoff and jitter**, and only if a repeat can do no harm.

## Stage 5: 25 questions for one page

**Goal:** talk to the database less often.

### Build it simply

The checkout also shows the basket, with names and prices from a table. Create it:

```bash
aws dynamodb create-table --table-name dva-lab-products \
  --attribute-definitions AttributeName=id,AttributeType=S \
  --key-schema AttributeName=id,KeyType=HASH \
  --billing-mode PAY_PER_REQUEST --query TableDescription.TableStatus
aws dynamodb wait table-exists --table-name dva-lab-products
```

Fill it with 25 products, the largest number that one `BatchWriteItem` takes:

```bash
for n in $(seq 25); do
  printf '{"PutRequest": {"Item": {"id": {"S": "p-%s"}, "name": {"S": "Product %s"}, "cents": {"N": "%s"}}}}\n' \
    "$n" "$n" "$((n * 100))"
done | paste -s -d ',' - | sed 's/^/{"dva-lab-products": [/; s/$/]}/' > products.json
aws dynamodb batch-write-item --request-items file://products.json --query "length(UnprocessedItems)"
```

Save this as `basket.mjs`. It is the code that most people write first:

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

It may read the table:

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

### Watch it break

Save this as `basket.sh`. It asks for the first products of the list:

```bash
#!/bin/bash
ids=$(seq "$1" | sed 's/.*/"p-&"/' | paste -s -d ',' -)
./invoke.sh basket "{\"ids\": [$ids]}"
```

Look at a small basket, twice:

```bash
chmod +x basket.sh
./basket.sh 2
./basket.sh 2
```

Look at a large one, twice:

```bash
./basket.sh 25
./basket.sh 25
```

Compare the **second** answers, because the first ones also contain the start of the function. In development, everybody tests with two products. Each further product adds a trip to the database and back, so the best customers, those with the full baskets, wait longest. This is the **N+1 problem**.

### Fix it: one request for all

`BatchGetItem` reads up to 100 items in one request. Save this as `basket.mjs`:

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

- **`UnprocessedKeys`**: if the table is busy, DynamoDB returns only a part and names the rest. Without the loop, products would be missing from the basket, without any error.
- **The order** of the answers isn't the order of your keys.

Deploy it:

```bash
./deploy.sh basket
```

### Prove it

Look at both baskets again:

```bash
./basket.sh 2
./basket.sh 25
```

Look at the large one a second time:

```bash
./basket.sh 25
```

One request instead of 25, with the same total. The size of the basket hardly matters any more.

- [ ] You can say what would happen without the loop over `UnprocessedKeys`

> **For the exam:** a batch saves **time**, not read capacity: 25 items cost the same as 25 single reads. If the same products are read again and again, put a cache in front: **DAX** for DynamoDB, or **ElastiCache**.

## What you built

| It broke because | You added | Remember |
| --- | --- | --- |
| Nobody could find an order in the log | JSON lines with a correlation ID | Who, what, how long |
| Caught errors were invisible | A metric filter and an alarm | Count what hurts customers |
| Each step waited for the last | `Promise.all` | Measure first, then repair |
| A supplier hung | A time limit and a plan B | Decide how long you wait |
| One trip for each product | `BatchGetItem` with a loop | Few large requests beat many small ones |

### Go further

- [ ] Turn on X-Ray with `--tracing-config Mode=Active`, and find the slow supplier in the trace.
- [ ] Write the duration as a metric in the embedded metric format, and set an alarm on the 99th percentile.
- [ ] Add a **circuit breaker**: after 5 failures in a row, don't ask the supplier for a minute.

## Clean up

Delete the alarm and the table:

```bash
source lab.env
aws cloudwatch delete-alarms --alarm-names dva-lab-failed-checkouts
aws dynamodb delete-table --table-name dva-lab-products --query TableDescription.TableStatus
```

Delete the functions, their logs and roles. The metric filter goes away with its log group:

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

`supplier` never had a policy of its own, so ignore one "not found" message. Check that nothing is left. All three lists should be empty:

```bash
aws lambda list-functions --query "Functions[?starts_with(FunctionName, 'dva-lab')].FunctionName"
aws iam list-roles --query "Roles[?starts_with(RoleName, 'dva-lab')].RoleName"
aws cloudwatch describe-alarms --alarm-name-prefix dva-lab --query "MetricAlarms[].AlarmName"
```

- [ ] All three lists are empty

## Flashcards

- What is a correlation ID? :: An ID that travels with a request through all systems, and stands in every log line.
- Your code catches an error and returns status 500. What does Lambda's `Errors` metric show? :: Nothing. For Lambda, the run was a success.
- What turns log lines into a CloudWatch metric? :: A metric filter, or the embedded metric format.
- When does more memory make a function faster? :: When it calculates. Not when it waits for others.
- How long does `Promise.all` take for three calls? :: As long as the slowest of the three.
- Which two decisions belong to every call to another system? :: How long you wait, and what you do then.
- What must you do with `UnprocessedKeys`? :: Ask for them again, with exponential backoff.
- Does `BatchGetItem` cost less read capacity than single reads? :: No. It only saves trips, and so time.

## Sources

- [Log and monitor Node.js Lambda functions](https://docs.aws.amazon.com/lambda/latest/dg/nodejs-logging.html)
- [Creating metrics from log events using filters](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/MonitoringLogData.html)
- [Configure Lambda function memory](https://docs.aws.amazon.com/lambda/latest/dg/configuration-memory.html)
- [Timeouts, retries, and backoff with jitter](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/)
- [BatchGetItem](https://docs.aws.amazon.com/amazondynamodb/latest/APIReference/API_BatchGetItem.html)

## Question 1

**Domain:** Troubleshooting and Optimization
**Topic:** Amazon CloudWatch

A Lambda function catches all exceptions, logs them as JSON and returns an HTTP 500 answer. The team wants an alarm when more than 5 requests a minute fail. An alarm on the `Errors` metric never goes off.

Which solution needs the FEWEST changes?

- A. A metric filter on the log group, and an alarm on its metric
- B. An alarm on the `Duration` metric
- C. A second function that reads the log every minute
- D. A larger reserved concurrency for the function

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** A caught exception doesn't count as an error for Lambda. But the log line exists already, and a metric filter counts it, without a change to the code. Duration (B) says nothing about failures, C rebuilds the metric filter, and D doesn't measure anything.

</details>

## Question 2

**Domain:** Troubleshooting and Optimization
**Topic:** AWS Lambda

A function calls four independent web services, one after another. Each takes about 500 ms. The function has 128 MB of memory and uses little CPU.

What shortens the run time MOST?

- A. Raise the memory to 1,024 MB
- B. Call the four services at the same time
- C. Use provisioned concurrency
- D. Raise the function's timeout

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The function waits for 2 seconds, and side by side it waits for about 500 ms. More memory (A) brings more CPU, which isn't needed here. Provisioned concurrency (C) shortens only the start, and the timeout (D) is only a limit.

</details>

## Question 3

**Domain:** Development with AWS Services
**Topic:** Amazon DynamoDB

An application reads 80 items with `BatchGetItem`. Under heavy load, some items are sometimes missing from the result, and no exception is thrown.

What should the developer do?

- A. Turn on DynamoDB Streams
- B. Replace the call with a `Scan`
- C. Split the table into two
- D. Request the `UnprocessedKeys` from the answer again, with exponential backoff

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** When the capacity isn't enough for all items, the operation succeeds with a part and lists the rest in `UnprocessedKeys`. Streams (A) report changes. A scan (B) reads the whole table and needs more capacity, and two tables (C) don't change the behaviour.

</details>
