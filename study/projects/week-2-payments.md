# Week 2 project: a payment service that keeps its secrets

**Domains:** Security, Development with AWS Services, Troubleshooting and Optimization

Your company sends invoices, and a bank collects the money from the customers' cards. You write the service in between. It holds the things that thieves want most: a bank key, card numbers, and the power to say "this invoice is paid". The first version works, and gives away all three.

```flow
Night job: "collect these invoices"
`pay` function
**Secrets Manager**: the bank key | **KMS**: encrypts card numbers | **DynamoDB**: invoices
The bank: accepts or refuses the payment
`callback` function: the bank says "paid", and must prove that it is the bank
```

> **How to use a project:** every stage has the same four parts. **Build it simply**, **Watch it break**, **Fix it**, **Prove it**. All card numbers here are test numbers. Never use a real one.

## Objectives

- [ ] Move a secret out of code and settings, into AWS Secrets Manager
- [ ] Cache a secret without breaking when it changes
- [ ] Keep personal data out of logs
- [ ] Encrypt one field, so that read access to a table isn't enough
- [ ] Check the signature of a callback

## Stage 0: Get ready

### What you need

- An AWS account that you use for learning, never one that runs real systems
- An IAM identity that can manage Lambda, Secrets Manager, Systems Manager, KMS, DynamoDB, IAM and CloudWatch Logs. Don't use the root user.
- AWS CLI version 2, `zip`, `curl`, and a terminal running bash or zsh. On Windows, use WSL.

The code is in **Node.js** and runs on AWS, so you don't have to install it, unless a stage says so.

### Step 0.1: Make a folder

```bash
mkdir -p ~/dva-payments && cd ~/dva-payments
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

### Step 0.3: A bank to test with

No real bank wants your test payments, so this function plays one. It accepts a payment only with the right key, and looks up that key in Parameter Store.

Save this as `bank.mjs`:

```javascript
import { GetParameterCommand, SSMClient } from "@aws-sdk/client-ssm";

const ssm = new SSMClient({});

export const handler = async ({ key, invoice }) => {
  const { Parameter } = await ssm.send(new GetParameterCommand({ Name: "/dva-lab/bank-accepts" }));
  return key === Parameter.Value ? { paid: invoice } : { refused: "wrong key" };
};
```

Tell the bank which key it accepts:

```bash
aws ssm put-parameter --name /dva-lab/bank-accepts --type String --value key-2026 --query Version
```

Let the function read it:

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

Create it:

```bash
./deploy.sh bank
```

> **Cost:** a secret costs US$0.40 a month and a KMS key US$1 a month, both charged by the hour. For one afternoon, the project costs a few cents. The clean-up matters here: a forgotten key and secret cost money every month.

## Stage 1: The key that everybody can read

**Goal:** store a secret where only your function can read it.

### Build it simply

You have heard that secrets don't belong in code. So the bank key goes into an **environment variable**.

Save this as `pay.mjs`:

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

It may call the bank:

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

Create it with the key:

```bash
./deploy.sh pay BANK_KEY=key-2026
```

Collect an invoice:

```bash
./invoke.sh pay '{"invoice": "INV-1"}'
```

### Watch it break

Play a colleague who may **look at** functions, to help with support. That is an ordinary read-only permission:

```bash
aws lambda get-function-configuration --function-name dva-lab-pay --query Environment
```

There is the bank key, in plain text. Lambda encrypts environment variables where they are stored, but shows them to everybody with `lambda:GetFunctionConfiguration`. They also end up in deployment scripts, screenshots and support tickets. And nobody would ever know who read them.

### Fix it: AWS Secrets Manager

Store the key as a secret:

```bash
aws secretsmanager create-secret --name dva-lab/bank \
  --secret-string '{"key": "key-2026"}' --query Name
```

Keep its full ARN:

```bash
SECRET_ARN=$(aws secretsmanager describe-secret --secret-id dva-lab/bank --query ARN --output text)
echo "export SECRET_ARN=$SECRET_ARN" >> lab.env
source lab.env
```

The function gets only the **name** of the secret, and asks for the value when it runs.

Save this as `pay.mjs`. It can also collect many invoices in one run, and counts how often it reads the secret:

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

Allow it to read this one secret:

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

Deploy it. This also replaces the old variable:

```bash
./deploy.sh pay SECRET=dva-lab/bank
```

### Prove it

Look at the settings again:

```bash
aws lambda get-function-configuration --function-name dva-lab-pay --query Environment
```

Collect an invoice:

```bash
./invoke.sh pay '{"count": 1}'
```

Your colleague now sees only a name. Reading the value needs its own permission, and CloudTrail records each read. The old key has been seen, so in real life you would also **change** it at the bank.

- [ ] You can say why encrypted environment variables aren't enough

> **For the exam:** Secrets Manager can **rotate** secrets by itself and costs US$0.40 a month for each. A Parameter Store `SecureString` is free in the standard tier, but has no rotation of its own.

## Stage 2: A thousand invoices, a thousand questions

**Goal:** read a secret rarely, without storing it unsafely.

### Watch it break

The night job collects 25 invoices:

```bash
./invoke.sh pay '{"count": 25}'
```

`secretReads` is 25 as well. Every payment waits for one more network call, and each 10,000 calls cost US$0.05. The secret changes perhaps once a month, so nearly all of these questions are wasted. On a busy day, they can even reach the service's request limit.

### Fix it: keep it in memory for a few minutes

Memory is a bad place for **data**, but a good one for a **cache**: if it is lost, you simply ask again.

```bash
perl -0pi -e 's/const bankKey = async \(\) => \{\n/let cached = { until: 0 };\n\nconst bankKey = async () => {\n  if (cached.until > Date.now()) return cached.key;\n/; s/  return JSON.parse\(SecretString\).key;/  cached = { key: JSON.parse(SecretString).key, until: Date.now() + 5 * 60_000 };\n  return cached.key;/' pay.mjs
grep -A 9 "let cached" pay.mjs
```

Deploy it:

```bash
./deploy.sh pay
```

### Prove it

Collect 25 invoices again:

```bash
./invoke.sh pay '{"count": 25}'
```

One read instead of 25. `cached` is outside the handler, so the next calls in the same environment use it too.

- [ ] You can say why this cache may live in memory, although seats in the Week 1 project may not

> **For the exam:** AWS offers the same idea ready-made: the **AWS Parameters and Secrets Lambda Extension** keeps secrets in a local cache, and your code asks it over `localhost`.

## Stage 3: The bank changes the key at night

**Goal:** survive a rotation without a failed payment.

### Watch it break

Rotation is healthy: a stolen key soon becomes useless. But look at what your cache does with it. First give the function more time, because this job runs for some seconds:

```bash
aws lambda update-function-configuration --function-name dva-lab-pay --timeout 60 --query Timeout
aws lambda wait function-updated-v2 --function-name dva-lab-pay
```

Save this as `rotate.sh`. It starts a job with 15 invoices. While the job runs, the bank gets a new key, and so does your secret:

```bash
#!/bin/bash
./invoke.sh pay '{"count": 15, "pause": 1000}' &
sleep 5
aws secretsmanager put-secret-value --secret-id dva-lab/bank \
  --secret-string "{\"key\": \"$1\"}" --query VersionStages --output text
aws ssm put-parameter --name /dva-lab/bank-accepts --overwrite --value "$1" --query Version > /dev/null
wait
```

Run it:

```bash
chmod +x rotate.sh
./rotate.sh key-2027
```

The first payments work, and all later ones are `refused`, although the right key has been in Secrets Manager the whole time. Your function still believes its cache, for up to 5 minutes.

### Fix it: when the bank refuses, look again

The refusal itself is the sign that the key is old. So read the secret once more, then try once more:

```bash
perl -0pi -e 's/const collect = .*?;\n/const collect = async (invoice) => {\n  const answer = await askBank(await bankKey(), invoice);\n  if (!answer.refused) return answer;\n  cached.until = 0; \/\/ the key may have changed: read it again, but only once\n  return askBank(await bankKey(), invoice);\n};\n/s' pay.mjs
grep -A 6 "const collect" pay.mjs
```

Deploy it:

```bash
./deploy.sh pay
```

### Prove it

Rotate again, during a job:

```bash
./rotate.sh key-2028
```

All 15 are paid, with only 2 or 3 reads of the secret. "Only once" matters: with a really wrong key, an endless loop would call the bank for ever, and many banks then lock the account.

- [ ] You can say what would happen without the limit of one retry

> **For the exam:** each secret has version labels: `AWSCURRENT`, `AWSPREVIOUS` and, during a rotation, `AWSPENDING`. For databases, the **alternating users** strategy keeps the old password valid while the new one spreads.

## Stage 4: The card numbers in the log

**Goal:** write logs that help you, and not a thief.

### Build it simply

Some payments fail, and the team wants to know why. The quickest help is to log the whole request.

Save this as `card.mjs`. It registers a customer's card:

```javascript
export const handler = async (event) => {
  console.log("new card:", JSON.stringify(event));
  if (!/^\d{16}$/.test(event.card)) return { problem: "a card number has 16 digits" };
  return { customer: event.customer, ending: event.card.slice(-4) };
};
```

Create it:

```bash
./role.sh card
./deploy.sh card
```

Ana registers her card:

```bash
./invoke.sh card '{"customer": "ana", "email": "ana@example.com", "card": "4242424242424242"}'
```

### Watch it break

Everybody who helps with errors may read the logs. Search them:

```bash
sleep 5
aws logs filter-log-events --log-group-name /aws/lambda/dva-lab-card \
  --filter-pattern '"new card"' --query "events[].message" --output text
```

Ana's card number and email address are there, in plain text, and stay for ever: a Lambda log group has no end date by default. With that, the log falls under the strict rules for card data.

### Fix it: log a list of allowed fields

Don't remove what is secret. Somebody will add a new field and forget it. Write down only what you have **chosen**:

Save this as `card.mjs`:

```javascript
export const handler = async (event) => {
  const ok = /^\d{16}$/.test(event.card);
  console.log(JSON.stringify({ action: "new card", customer: event.customer, ending: event.card?.slice(-4), ok }));
  if (!ok) return { problem: "a card number has 16 digits" };
  return { customer: event.customer, ending: event.card.slice(-4) };
};
```

Deploy it:

```bash
./deploy.sh card
```

The old lines are still there, so delete the log group and create it again. Keep logs for 30 days:

```bash
aws logs delete-log-group --log-group-name /aws/lambda/dva-lab-card
aws logs create-log-group --log-group-name /aws/lambda/dva-lab-card
aws logs put-retention-policy --log-group-name /aws/lambda/dva-lab-card --retention-in-days 30
```

Add a safety net for the day when somebody logs the whole event again. A **data protection policy** hides card numbers and email addresses as the lines arrive:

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

### Prove it

Ben registers his card:

```bash
./invoke.sh card '{"customer": "ben", "email": "ben@example.com", "card": "5555555555554444"}'
```

A careless line gets into the log as well. Here you write it yourself:

```bash
aws logs create-log-stream --log-group-name /aws/lambda/dva-lab-card --log-stream-name careless
aws logs put-log-events --log-group-name /aws/lambda/dva-lab-card --log-stream-name careless \
  --log-events "timestamp=$(date +%s)000,message=debug: ben@example.com paid with credit card 5555555555554444" \
  --query rejectedLogEventsInfo
```

Read everything:

```bash
sleep 5
aws logs filter-log-events --log-group-name /aws/lambda/dva-lab-card \
  --query "events[].message" --output text | grep -E "card"
```

Your own line shows only the last four digits, which is enough to help Ben. In the careless line, the email address and the number are replaced by stars.

- [ ] You can explain why a list of allowed fields is safer than a list of forbidden ones

> **For the exam:** masking works only for lines that arrive **after** the policy. With the permission `logs:Unmask`, a person can still see the original.

## Stage 5: A copy of the table is enough

**Goal:** make stolen data useless.

### Build it simply

The night job needs the full card number, so `card` has to store it. Create the table:

```bash
aws dynamodb create-table --table-name dva-lab-cards \
  --attribute-definitions AttributeName=customer,AttributeType=S \
  --key-schema AttributeName=customer,KeyType=HASH \
  --billing-mode PAY_PER_REQUEST --query TableDescription.TableStatus
aws dynamodb wait table-exists --table-name dva-lab-cards
```

Ana's card is saved as it is:

```bash
aws dynamodb put-item --table-name dva-lab-cards \
  --item '{"customer": {"S": "ana"}, "card": {"S": "4242424242424242"}}'
```

### Watch it break

An analyst may read tables for reports. That is an ordinary permission too:

```bash
aws dynamodb scan --table-name dva-lab-cards --query "Items[].[customer.S, card.S]" --output text
```

"But DynamoDB encrypts everything!" It does, **at rest**: it protects you from somebody who steals a disk. For everybody with read permission, DynamoDB decrypts the data without a question. An export or a backup in the wrong hands has the same problem.

### Fix it: encrypt the field before you save it

Your function encrypts the number with a key in **AWS KMS**. Then a reader needs **two** permissions: the table's and the key's.

Create a key, and give it a name:

```bash
KMS_KEY_ID=$(aws kms create-key --description "DVA lab cards" --query KeyMetadata.KeyId --output text)
echo "export KMS_KEY_ID=$KMS_KEY_ID" >> lab.env
source lab.env
aws kms create-alias --alias-name alias/dva-lab-cards --target-key-id "$KMS_KEY_ID"
```

Save this as `card.mjs`:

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

**`EncryptionContext`** is like a label that is sealed in. Whoever decrypts must name the same customer. So nobody can copy Ana's encrypted number into Ben's item and let Ben's invoices be paid by Ana.

`card` may **encrypt**, but not decrypt. It never needs to read a number again:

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

Deploy it:

```bash
./deploy.sh card
```

### Prove it

Ana registers her card again:

```bash
./invoke.sh card '{"customer": "ana", "card": "4242424242424242"}'
```

The analyst looks at the table:

```bash
aws dynamodb scan --table-name dva-lab-cards --query "Items[].[customer.S, ending.S, card.S]" --output text
```

Save this as `open.sh`. It decrypts a card, in the name of one customer. You may do that as the administrator of the key:

```bash
#!/bin/bash
aws dynamodb get-item --table-name dva-lab-cards --key '{"customer": {"S": "ana"}}' \
  --query Item.card.S --output text | openssl base64 -d -A > card.bin
aws kms decrypt --ciphertext-blob fileb://card.bin --encryption-context "customer=$1" \
  --query Plaintext --output text | openssl base64 -d -A
echo
```

Open it as Ana's:

```bash
chmod +x open.sh
./open.sh ana
```

Try to use it as Ben's:

```bash
./open.sh ben
```

The analyst sees only the last four digits and unreadable text. With the wrong customer, KMS answers `InvalidCiphertextException`.

- [ ] You can name what encryption at rest protects from, and what it doesn't

> **For the exam:** `kms:Encrypt` takes at most **4 KB**. For more, use **envelope encryption**: `GenerateDataKey` gives you a data key, you encrypt the data with it yourself, and you store the encrypted data key beside it.

## Stage 6: "This invoice is paid", says a stranger

**Goal:** check who is really calling.

### Build it simply

Some payments take days, so the bank calls **you** when the money arrives. Such a callback is called a **webhook**, and its address is public.

Save this as `callback.mjs`. The event looks like the one from API Gateway:

```javascript
export const handler = async ({ body }) => {
  const { invoice, status } = JSON.parse(body);
  console.log(JSON.stringify({ invoice, status }));
  return { statusCode: 200, body: `${invoice} is ${status}` };
};
```

Create it:

```bash
./role.sh callback
./deploy.sh callback
```

### Watch it break

A customer doesn't want to pay an invoice of 9,000 dollars. They find the address and send this:

```bash
./invoke.sh callback '{"headers": {}, "body": "{\"invoice\": \"INV-9000\", \"status\": \"paid\"}"}'
```

Your system thanks them for the payment. The address of a webhook is no secret: it is in the documentation, in logs and in the browser of somebody at the bank.

### Fix it: a signature that only the bank can make

You and the bank share a second secret. The bank calculates an **HMAC** of the time and the body with it, and sends the result in a header. You calculate the same and compare.

Create that secret, with a random value:

```bash
aws secretsmanager create-secret --name dva-lab/webhook \
  --secret-string "$(openssl rand -hex 32)" --query Name
```

Save this as `callback.mjs`:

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

- **The time** is part of the signature. Otherwise, somebody could record a real message and send it again next month.
- **`timingSafeEqual`** always takes equally long. With `===`, the answer's speed would tell how many characters were right.
- **The body** must be checked exactly as it arrived, before `JSON.parse`. One changed space gives another HMAC.

Allow it to read its secret:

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

Deploy it:

```bash
./deploy.sh callback
```

### Prove it

The customer tries again:

```bash
./invoke.sh callback '{"headers": {}, "body": "{\"invoice\": \"INV-9000\", \"status\": \"paid\"}"}'
```

Save this as `bank-calls.sh`. It plays the bank. The first value is how many seconds ago the message was signed:

```bash
#!/bin/bash
secret=$(aws secretsmanager get-secret-value --secret-id dva-lab/webhook --query SecretString --output text)
time=$(($(date +%s) - $1))
body='{"invoice": "INV-1", "status": "paid"}'
signature=$(printf '%s.%s' "$time" "$body" | openssl dgst -sha256 -hmac "$secret" | sed 's/^.* //')
./invoke.sh callback "{\"headers\": {\"x-time\": \"$time\", \"x-signature\": \"$signature\"},
  \"body\": \"$(echo "$body" | sed 's/"/\\"/g')\"}"
```

The bank reports a payment:

```bash
chmod +x bank-calls.sh
./bank-calls.sh 0
```

Somebody sends a recorded message from an hour ago:

```bash
./bank-calls.sh 3600
```

Only the bank's fresh message gets `200`. The other two get `401`.

- [ ] You can say what an attacker could do if the time weren't signed

> **Still a limit:** within 5 minutes, a copy would be accepted. So saving the payment must also be **idempotent**, as in the Week 1 project.

## What you built

| It broke because | You added | Remember |
| --- | --- | --- |
| Settings show their values | Secrets Manager | The function knows the name, not the value |
| Each payment read the secret | A cache with an end | Cache what you can ask for again |
| The cached key became old | One more read after a refusal | Rotation must not hurt |
| The log held whole requests | Allowed fields and a masking policy | Log what you chose |
| Reading the table was enough | KMS with an encryption context | Two permissions instead of one |
| Anybody could call back | An HMAC with a time | An address isn't a proof |

### Go further

- [ ] Write a **rotation function** for `dva-lab/bank` with its four steps, and turn on automatic rotation.
- [ ] Write `charge.mjs`, which may decrypt a card, but only through its own role. Show that `card` can't.
- [ ] Put `callback` behind an HTTP API, and answer the bank from there.

## Clean up

Delete the secrets at once, without the usual waiting time:

```bash
source lab.env
for name in bank webhook; do
  aws secretsmanager delete-secret --secret-id "dva-lab/$name" \
    --force-delete-without-recovery --query Name
done
aws ssm delete-parameter --name /dva-lab/bank-accepts
```

Schedule the key for deletion. 7 days is the shortest time, and a key that is waiting costs nothing:

```bash
aws kms delete-alias --alias-name alias/dva-lab-cards
aws kms schedule-key-deletion --key-id "$KMS_KEY_ID" --pending-window-in-days 7 --query KeyState
```

Delete the table, the functions and the roles:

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

Check that nothing is left. All three lists should be empty:

```bash
aws lambda list-functions --query "Functions[?starts_with(FunctionName, 'dva-lab')].FunctionName"
aws secretsmanager list-secrets --query "SecretList[?starts_with(Name, 'dva-lab')].Name"
aws iam list-roles --query "Roles[?starts_with(RoleName, 'dva-lab')].RoleName"
```

- [ ] All three lists are empty

## Flashcards

- Who can read a Lambda environment variable? :: Everybody with `lambda:GetFunctionConfiguration`, unless you encrypt the value yourself.
- Why may a secret be cached in memory, but not an order? :: A lost cache only costs another read. A lost order is gone.
- What should code do when a cached key is refused? :: Read the secret again, and try once more.
- Which labels can a secret's versions have during a rotation? :: `AWSCURRENT`, `AWSPREVIOUS` and `AWSPENDING`.
- What does a CloudWatch Logs data protection policy mask? :: Matching data in lines that arrive after you created it.
- What does encryption at rest not protect from? :: From people and programs that are allowed to read the data.
- What is an encryption context? :: Extra, non-secret data that must be the same for encrypting and decrypting.
- How do you check that a webhook is genuine? :: Calculate an HMAC of the time and the raw body with a shared secret, and compare it with the header.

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

A Lambda function reads a database password from Secrets Manager at start-up and keeps it in memory. After each automatic rotation, some requests fail until the function is deployed again.

Which change fixes this with the LEAST effort?

- A. Turn off the rotation
- B. Store the password in an environment variable
- C. When the login fails, read the secret again and retry once
- D. Read the secret for every request

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** A failed login is the sign that the cached password is old. Turning off rotation (A) and environment variables (B) make the system less secure. Reading it each time (D) works, but adds time and cost to every request.

</details>

## Question 2

**Domain:** Security
**Topic:** AWS KMS

A table contains tax numbers. Analysts must be able to query the table, but never see the numbers. The table already uses encryption at rest.

What should the developer do?

- A. Change the table's key to a customer-managed KMS key
- B. Encrypt the attribute in the application with a KMS key that analysts can't use
- C. Use a VPC endpoint for DynamoDB
- D. Turn on point-in-time recovery

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** With client-side encryption, DynamoDB itself has only unreadable text. Another key for the table (A) would block the analysts from the **whole** table, or not at all. Network (C) and backups (D) don't change who may read.

</details>

## Question 3

**Domain:** Security
**Topic:** Sensitive data in logs

A security team finds customers' email addresses in a CloudWatch log group. The application can't be changed this week. New log lines must not show the addresses to support staff.

Which solution is the fastest?

- A. Encrypt the log group with a KMS key
- B. Shorten the retention to one day
- C. Add a data protection policy with the `EmailAddress` identifier to the log group
- D. Export the logs to S3 and delete the addresses there

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The policy masks matching data as new lines arrive, without a change to the application. Staff who can read an encrypted group (A) see everything, and one day (B) is still a day. An export (D) leaves the originals where they are.

</details>
