# Secrets and logging lab in the AWS console

**Domains:** Security, Troubleshooting and Optimization, Development with AWS Services

This is the console version of the secrets and logging lab. You inherit a small payment function with a key in its code. You move the key to safety one step at a time, and replace it as if it had leaked. Then you turn the function's logs into something that warns you, and that tells nobody a customer's email address. You build it by clicking, with real screenshots of the important screens. **Every level starts with the theory, then you do it in the console.** All the code is in **Python and Node.js**.

```flow
**Levels 1 to 2:** a key in the code, and why an environment variable isn't a safe
**Levels 3 to 5:** Parameter Store, Secrets Manager, and a leaked key
**Levels 6 to 8:** logs that you can search, an alarm, and masked personal data
**Level 9:** all of it from a template
```

The levels have the same numbers and topics as in the [CLI version](secrets.html). Doing both is good practice, but clean up one before you start the other, because they use the same names. Every level ends with a checklist, which is a good place to stop.

## Objectives

- [ ] Find a secret in Git history and in a function's configuration
- [ ] Keep settings in a Parameter Store hierarchy, and limit a role to one branch
- [ ] Read a key from Secrets Manager, and cache it
- [ ] React to a leaked key in the right order
- [ ] Write structured logs with a request ID, and search them by field
- [ ] Turn log lines into a metric and an alarm
- [ ] Mask personal data in CloudWatch Logs

## Level 0: Get ready

### What you need

- An AWS account that you use for learning, never one that runs real systems
- An IAM identity that can manage Lambda, IAM, Secrets Manager, Systems Manager, CloudWatch, S3 and CloudFormation, and read CloudTrail. Don't use the root user.
- A web browser. A few steps use **AWS CloudShell**, a terminal inside the console.
- For Level 9, a way to make a zip file

New to Lambda? Do the [Lambda console lab](lambda-console.html) first.

> **Choose your language** with the tabs on any code block: Python or Node.js. Stay with it until the end.

> **Cost:** a few cents at most, if you clean up on the same day. A secret costs US$0.40 a month and is charged only while it exists. Standard parameters are free. One alarm, one metric and a few log lines usually fall in the free tier.

### Step 0.1: Choose your Region and open CloudShell

1. Sign in to the AWS console, open the Region menu at the top right, and choose **Asia Pacific (Singapore)**, `ap-southeast-1`.
2. Choose the CloudShell icon at the top, and wait for the prompt.
3. Paste this:

```bash
mkdir -p ~/dva-secrets && cd ~/dva-secrets
aws sts get-caller-identity
```

If the ARN ends in `:root`, stop and switch to another identity. If CloudShell has closed in the meantime, run `cd ~/dva-secrets` first.

The screenshots were taken in December 2026. AWS changes the console often, so a button may have moved. In the pictures and the text, `111122223333` stands for your account number. **Replace it with your own.** The other IDs in the pictures will also differ from yours.

- [ ] You are in the Singapore Region, and you know who you are signed in as

## Level 1: The mistake

**Goal:** see how easily a key in the code gets out.

### Theory: A secret in the code has many readers

A payment provider gives you an API key. Each request must be signed with it, so that the provider knows who is asking. If the key is in the source, these people have it too:

- everyone who may open or download the function's code
- everyone who has cloned the Git repository, even years ago
- everyone who can read a build log or a backup

Deleting the line doesn't help, because Git keeps every earlier version.

### Step 1.1: Create the function

::: python
1. In **Lambda**, choose **Create function**. Enter the name `dva-lab-pay`, the runtime **Python 3.13** and the architecture **arm64**.
:::

::: node
1. In **Lambda**, choose **Create function**. Enter the name `dva-lab-pay`, the runtime **Node.js 24.x** and the architecture **arm64**.
:::

2. First, make a role in a second browser tab. In **IAM**, choose **Roles**, then **Create role**. Choose **AWS service** and **Lambda**, attach `AWSLambdaBasicExecutionRole`, and name it `dva-lab-pay-role`.
3. Back in Lambda, turn on **Custom execution role**, and choose the existing role `dva-lab-pay-role`. Reload the list if it is missing. Then create the function.
4. Replace the code with this, and choose **Deploy**:

::: python
```python
import hashlib
import hmac

API_KEY = "demo-key-1111-2222-3333"


def lambda_handler(event, context):
    text = f"{event['orderId']}:{event['amount']}"
    signature = hmac.new(API_KEY.encode(), text.encode(), hashlib.sha256).hexdigest()
    return {"orderId": event["orderId"], "signature": signature[:12]}
```
:::

::: node
```javascript
import { createHmac } from "node:crypto";

const API_KEY = "demo-key-1111-2222-3333";

export const handler = async ({ orderId, amount }) => {
  const signature = createHmac("sha256", API_KEY).update(`${orderId}:${amount}`).digest("hex");
  return { orderId, signature: signature.slice(0, 12) };
};
```
:::

5. Under **Configuration**, **General configuration**, set the memory to 256 MB and the timeout to 30 seconds.
6. On the tab **Test**, send this event:

```json
{ "orderId": "42", "amount": 40 }
```

The answer contains the signature `c45c75c2c721`. The function returns only its first 12 characters. That is enough to see whether the key has changed, and it gives nothing away.

### Step 1.2: Delete the key, and find it again

Do what most people do first: delete the line, and commit again. This happens in a small separate repository in CloudShell:

Make the repository, and commit the key:

```bash
git init -q leak-demo
echo 'API_KEY = "demo-key-1111-2222-3333"' > leak-demo/settings.txt
git -C leak-demo add settings.txt
git -C leak-demo -c user.name=lab -c user.email=lab@example.com commit -q -m "Add settings"
```

Remove the key, and commit again:

```bash
echo 'API_KEY = "see Secrets Manager"' > leak-demo/settings.txt
git -C leak-demo -c user.name=lab -c user.email=lab@example.com commit -q -a -m "Remove the key"
```

Search the history for it:

```bash
git -C leak-demo log -p -S demo-key --format="commit: %s" | grep -E "^commit|demo-key"
```

The key is gone from the file, and still in both commits.

- [ ] You got the signature, and found the key in the history
- [ ] You can say why "delete the line" isn't enough

> **Exam link:** a key that was committed counts as leaked. **Revoke or rotate it first**, and clean up the code afterwards.

## Level 2: An environment variable isn't a safe

**Goal:** see who can read a function's configuration.

### Theory: Encrypted at rest, readable for many

Lambda encrypts environment variables **at rest**, and decrypts them for everyone who may call `GetFunctionConfiguration`. Many read-only roles may do that. With a **customer managed key**, they would need access to that key too.

Environment variables are fine for names and addresses. For a secret, store only **where to find it**.

### Step 2.1: Move the key

1. Under **Configuration**, **Environment variables**, choose **Edit**, and add `API_KEY` with the value `demo-key-1111-2222-3333`. This is only a made-up key. Never do this with a real one.
2. Replace the code with this, and choose **Deploy**:

::: python
```python
import hashlib
import hmac
import os

API_KEY = os.environ["API_KEY"]


def lambda_handler(event, context):
    text = f"{event['orderId']}:{event['amount']}"
    signature = hmac.new(API_KEY.encode(), text.encode(), hashlib.sha256).hexdigest()
    return {"orderId": event["orderId"], "signature": signature[:12]}
```
:::

::: node
```javascript
import { createHmac } from "node:crypto";

const { API_KEY } = process.env;

export const handler = async ({ orderId, amount }) => {
  const signature = createHmac("sha256", API_KEY).update(`${orderId}:${amount}`).digest("hex");
  return { orderId, signature: signature.slice(0, 12) };
};
```
:::

3. Test it again with the same event. The signature is the same.
4. Look at **Environment variables** once more. The key is there in plain text. Now read it without opening the function, in CloudShell:

```bash
aws lambda get-function-configuration --function-name dva-lab-pay \
  --query Environment.Variables
```

- [ ] The signature is the same as before, because the key is the same
- [ ] You read the key without being the function

> **Exam link:** "the developers must not see the password" rules out environment variables. Choose Secrets Manager, or a `SecureString` in Parameter Store.

## Level 3: Settings in Parameter Store

**Goal:** keep settings outside the code, with one branch for each environment.

### Theory: A hierarchy of parameters

The names of parameters can form a **hierarchy**, such as `/dva-lab/pay/dev/currency`. One request, `GetParametersByPath`, reads a whole branch. It returns **at most 10** parameters at a time, and a `NextToken` if there are more. It reads one level, unless you ask for `Recursive`.

A `SecureString` is stored encrypted. It comes back encrypted too, unless you ask for decryption.

| | Parameter Store, standard | Parameter Store, advanced | Secrets Manager |
| --- | --- | --- | --- |
| Largest value | 4 KB | 8 KB | 64 KB |
| Additional charge | None | For each parameter | For each secret and request |
| Automatic rotation | No | No | Yes |
| Good for | Settings | Large settings, expiry dates | Passwords and keys that change |

### Step 3.1: Create the first parameter by hand

1. Open **Systems Manager**, choose **Parameter Store**, then **Create parameter**.
2. Enter the name `/dva-lab/pay/dev/currency`. Keep **Standard** and **String**, and the data type **text**. Enter the value `AUD`.
3. Choose **Create parameter**.

### Step 3.2: Create the others together

Seven more forms would teach you nothing new. Use CloudShell:

```bash
for stage in dev prod; do
  for pair in currency=AUD max-amount=500 debug=off; do
    aws ssm put-parameter --name "/dva-lab/pay/$stage/${pair%=*}" --type String \
      --value "${pair#*=}" --overwrite --query Version
  done
  aws ssm put-parameter --name "/dva-lab/pay/$stage/support-code" --type SecureString \
    --value "code-for-$stage" --query Version
done
```

Reload the list:

![Two branches with the same four names. Two values are encrypted.](images/secrets/parameters.webp)

### Step 3.3: Look at an encrypted value

1. Open `/dva-lab/pay/dev/support-code`. The value is hidden, and there is a switch to show the decrypted value.
2. Read the branch in CloudShell, first encrypted and then decrypted:

```bash
aws ssm get-parameters-by-path --path /dva-lab/pay/dev \
  --query "Parameters[].[Name, Type, Value]" --output text
```

Now decrypted:

```bash
aws ssm get-parameters-by-path --path /dva-lab/pay/dev --with-decryption \
  --query "Parameters[?Type=='SecureString'].Value" --output text
```

- [ ] The list shows eight parameters
- [ ] You saw the same parameter with and without decryption

> **Exam link:** "free, no rotation needed" means Parameter Store. "Rotate automatically" means Secrets Manager.

## Level 4: The key in Secrets Manager

**Goal:** the function reads its settings and its key at run time, and nothing else.

### Theory: Fetch, cache, and allow exactly that

The function gets only two **names** as settings: the path of the parameters, and the name of the secret. It fetches the values when it runs, and remembers them for a while. Without this cache, every request would cost time and money.

Its role allows one branch and one secret. If somebody enters the wrong path by mistake, the `dev` function can't reach the values of `prod`.

### Step 4.1: Store the key

Your real keys don't belong in a command, because the shell remembers it. This one is made up, so CloudShell is fine:

```bash
aws secretsmanager create-secret --name dva-lab/payment \
  --secret-string '{"apiKey": "demo-key-1111-2222-3333"}' --query ARN
```

Open **Secrets Manager**, and choose `dva-lab/payment`. Copy the **Secret ARN** into a text file. Below, it is called `YOUR-SECRET-ARN`.

![The page shows everything about the secret, except its value.](images/secrets/secret.webp)

### Step 4.2: Deploy the real function

This version reads both, remembers them for a while, checks its input and writes structured logs. Levels 5 to 8 use all of that. Replace the code, and choose **Deploy**:

::: python
```python
import hashlib
import hmac
import json
import os
import re
import time

import boto3

ssm = boto3.client("ssm")
secrets = boto3.client("secretsmanager")
cache = {"until": 0}


def load():
    if time.monotonic() >= cache["until"]:
        pages = ssm.get_paginator("get_parameters_by_path").paginate(
            Path=os.environ["SETTINGS_PATH"], WithDecryption=True)
        found = [parameter for page in pages for parameter in page["Parameters"]]
        secret = secrets.get_secret_value(SecretId=os.environ["SECRET_ID"])
        cache["settings"] = {p["Name"].rsplit("/", 1)[1]: p["Value"] for p in found}
        cache["key"] = json.loads(secret["SecretString"])["apiKey"]
        cache["until"] = time.monotonic() + int(os.environ["CACHE_SECONDS"])
    return cache["settings"], cache["key"]


def lambda_handler(event, context):
    def log(level, **fields):
        print(json.dumps({"level": level, "requestId": context.aws_request_id, **fields}))

    settings, key = load()
    if settings["debug"] == "on":
        log("DEBUG", event=event)
    order, amount = event.get("orderId"), event.get("amount")
    problem = None
    if not isinstance(order, str) or not re.fullmatch(r"[0-9]{1,10}", order):
        problem = "InvalidOrderId"
    elif type(amount) is not int or not 0 < amount <= int(settings["max-amount"]):
        problem = "InvalidAmount"
    if problem:
        log("ERROR", action="pay", error=problem)
        return {"problem": problem, "requestId": context.aws_request_id}
    signature = hmac.new(key.encode(), f"{order}:{amount}".encode(), hashlib.sha256).hexdigest()
    log("INFO", action="pay", orderId=order)
    return {"orderId": order, "currency": settings["currency"], "signature": signature[:12]}
```
:::

::: node
```javascript
import { createHmac } from "node:crypto";
import { GetSecretValueCommand, SecretsManagerClient } from "@aws-sdk/client-secrets-manager";
import { paginateGetParametersByPath, SSMClient } from "@aws-sdk/client-ssm";

const { CACHE_SECONDS, SECRET_ID, SETTINGS_PATH } = process.env;
const ssm = new SSMClient();
const secrets = new SecretsManagerClient();
let cache = { until: 0 };

const load = async () => {
  if (Date.now() >= cache.until) {
    const settings = {};
    const query = { Path: SETTINGS_PATH, WithDecryption: true };
    for await (const page of paginateGetParametersByPath({ client: ssm }, query)) {
      for (const { Name, Value } of page.Parameters) settings[Name.split("/").at(-1)] = Value;
    }
    const { SecretString } = await secrets.send(new GetSecretValueCommand({ SecretId: SECRET_ID }));
    cache = {
      settings,
      key: JSON.parse(SecretString).apiKey,
      until: Date.now() + Number(CACHE_SECONDS) * 1000,
    };
  }
  return cache;
};

export const handler = async (event, { awsRequestId: requestId }) => {
  const log = (level, fields) => process.stdout.write(`${JSON.stringify({ level, requestId, ...fields })}\n`);

  const { settings, key } = await load();
  if (settings.debug === "on") log("DEBUG", { event });
  const { orderId, amount } = event;
  let problem;
  if (typeof orderId !== "string" || !/^[0-9]{1,10}$/.test(orderId)) problem = "InvalidOrderId";
  else if (!Number.isInteger(amount) || amount <= 0 || amount > Number(settings["max-amount"])) problem = "InvalidAmount";
  if (problem) {
    log("ERROR", { action: "pay", error: problem });
    return { problem, requestId };
  }
  const signature = createHmac("sha256", key).update(`${orderId}:${amount}`).digest("hex");
  log("INFO", { action: "pay", orderId });
  return { orderId, currency: settings.currency, signature: signature.slice(0, 12) };
};
```

`console.log` puts the time and the request ID in front of each line, and then the line is no longer JSON. `process.stdout.write` leaves it alone.
:::

Now edit the environment variables. **Remove `API_KEY`**, and add these three:

| Key | Value |
| --- | --- |
| `SETTINGS_PATH` | `/dva-lab/pay/dev` |
| `SECRET_ID` | `dva-lab/payment` |
| `CACHE_SECONDS` | `5` |

![Only names are left. Nothing here is secret.](images/secrets/settings.webp)

### Step 4.3: Read the error, and allow exactly that

1. Test the function. It fails with `AccessDeniedException`, and the message names `ssm:GetParametersByPath`. The role may write logs, and nothing else. That is the best place to start.
2. In IAM, open `dva-lab-pay-role`. Choose **Add permissions**, then **Create inline policy**, then **JSON**. Enter this, and name it `read-settings`:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "ssm:GetParametersByPath",
      "Resource": [
        "arn:aws:ssm:ap-southeast-1:111122223333:parameter/dva-lab/pay/dev",
        "arn:aws:ssm:ap-southeast-1:111122223333:parameter/dva-lab/pay/dev/*"
      ]
    },
    {
      "Effect": "Allow",
      "Action": "secretsmanager:GetSecretValue",
      "Resource": "YOUR-SECRET-ARN"
    }
  ]
}
```

3. Wait 15 seconds, and test again. The answer has the same signature as in Level 1, and the currency `AUD`.

You didn't need `kms:Decrypt`, because both services use their AWS managed keys here. With a **customer managed key**, the role needs it too.

### Step 4.4: Try the other environment

1. Change `SETTINGS_PATH` to `/dva-lab/pay/prod`, and test. `AccessDeniedException` again: this role belongs to `dev`.
2. Change it **back** to `/dva-lab/pay/dev`, and test once more.

- [ ] The function works, and its environment variables show only names
- [ ] The `dev` role can't read the `prod` branch

> **Exam link:** "limit each environment to its own parameters" means a hierarchy, and an IAM policy with the path in `Resource`.

## Level 5: The key has leaked

**Goal:** replace the key without a new release, and look for misuse.

### Theory: The right order

```flow
**Replace** the key, so that the old one is useless
**Look** in CloudTrail for calls that you can't explain
**Clean up** the code and the history
**Prevent** the next one, with secret scanning before each commit
```

At a real provider, you create a new key first and store it. Then you revoke the old one. A running function may use the old key until its cache expires. So it helps if the provider accepts both keys for a few minutes. Five seconds is only for the lab, and five minutes is usual.

### Step 5.1: Replace the key

1. Store a new version in CloudShell:

```bash
aws secretsmanager put-secret-value --secret-id dva-lab/payment \
  --secret-string '{"apiKey": "demo-key-7777-8888-9999"}' --query VersionStages
```

2. Wait six seconds, and test the function with order 42 again. The signature has changed, without a deployment.
3. Open the secret and the tab **Versions**. The new version has the label `AWSCURRENT`, and the old one `AWSPREVIOUS`.

### Step 5.2: Who read the secret?

1. Open **CloudTrail**, and choose **Event history**.
2. Filter by **Event name**, and enter `GetSecretValue`.
3. Look at the column **User name**. The name of your function, `dva-lab-pay`, is the name of its session. New events take some minutes to appear.

`GetSecretValue` is a **management event**. CloudTrail records it without any set-up, and shows it for 90 days. Reading an object in S3 is a **data event**. Those are off until you turn them on in a trail.

- [ ] The signature changed after the new key
- [ ] You know where to look for calls that you can't explain

> **Exam link:** "who used this secret or key?" means CloudTrail. CloudWatch Logs shows only what your own code writes.

## Level 6: Logs that you can search

**Goal:** find one request among thousands.

### Theory: Structured logs and a request ID

Each line is **one JSON object** with a level, an action and a request ID. So you search by field, and not by words.

When a request fails, the caller learns that the amount was invalid, and gets a number to give to support. The caller doesn't learn your settings, a stack trace, or the name of a table.

### Step 6.1: Make some lines

Test the function with these three events, one after the other. Copy the `requestId` from the last answer:

```json
{ "orderId": "43", "amount": 25 }
```

```json
{ "orderId": "abc", "amount": 25 }
```

```json
{ "orderId": "44", "amount": 9000 }
```

### Step 6.2: Search by field

1. On the tab **Monitor**, choose **View CloudWatch logs**. Then choose **Search log group**.
2. Enter each of these in the filter bar, and press Enter:

```text
{ $.level = "ERROR" }
{ $.orderId = "43" }
"YOUR-REQUEST-ID"
"demo-key"
```

The first shows two errors, and the second one order. The third shows every line of one request. The last one finds **nothing**, and that is right: neither key is in the log.

### Step 6.3: Ask a question with Logs Insights

1. Go back to the log group, and choose **View in Logs Insights**.
2. If the editor starts with a line `SOURCE … |`, keep it, because it says which log group and time to read. Write this below it, and choose **Run**:

```text
fields @timestamp, error, requestId
| filter level = "ERROR"
| sort @timestamp desc
| limit 20
```

![The query finds the errors, and shows when they happened.](images/secrets/insights.webp)

3. Replace the last two lines with `| stats count() by error`. Now you see how often each error happened.

You pay for the data that a query **reads**, so choose a short time.

### Step 6.4: Decide how long to keep it

A log group keeps everything **forever**, unless you say otherwise. On the page of the log group, choose **Actions**, then **Edit retention setting**. Choose **1 week (7 days)**, and save.

- [ ] You found one request by its ID
- [ ] Neither key is in the log
- [ ] The log group keeps lines for 7 days

> **Exam link:** "search and count across many log groups" means CloudWatch Logs Insights. "Reduce the cost of logs" usually starts with the retention.

## Level 7: Let the log call you

**Goal:** an alarm when errors appear, without any code.

### Theory: Metric filter and alarm

```flow
A line with `"level": "ERROR"` arrives in the log group
The **metric filter** counts it in the metric `PayErrors`
The **alarm** sees more than 0 within a minute
The alarm changes to **In alarm**, and can send a message through SNS
```

Lambda's own `Errors` metric stays at 0 here. The function handled the bad input and returned normally. Only your log knows about it.

### Step 7.1: Create the metric filter

1. On the page of the log group, choose **Actions**, then **Create metric filter**.
2. Enter this pattern. In the list that opens, choose **Use:** with your pattern, then **Next**:

```text
{ $.level = "ERROR" }
```

3. Enter the filter name `dva-lab-pay-errors`, the namespace `DvaLab`, the metric name `PayErrors`, the value `1` and the default value `0`.

![Each matching line counts as 1. Without a match, the value is 0.](images/secrets/metric-filter.webp)

4. Choose **Next**, then **Create metric filter**.

### Step 7.2: Create the alarm

1. In CloudWatch, choose **Alarms**, then **Create alarm**. Keep **Metrics** and **Classic**, and choose **Select metric**.
2. Choose **DvaLab**, then the metrics without dimensions, and select `PayErrors`. If the metric isn't there yet, cause one more error as in Step 6.1, and wait two minutes.
3. Choose the statistic **Sum** and the period **1 minute**.
4. Under **Conditions**, choose **Static** and **Greater**, and enter `0`.
5. Open **Additional configuration**. Set **Missing data treatment** to **Treat missing data as good**. No requests at night are not a problem.

![More than 0 errors in one minute, and missing data counts as good.](images/secrets/alarm-condition.webp)

6. Choose **Next**. Remove the notification if there is one, choose **Next** again, and confirm **Proceed without actions**. In real life, you would choose an SNS topic here.
7. Name it `dva-lab-pay-errors`, choose **Next**, and create it.

### Step 7.3: Set it off

1. Test the function with an amount that can't be right:

```json
{ "orderId": "45", "amount": -1 }
```

2. Wait two minutes, and open the alarm:

![One error was enough. The red line is the limit.](images/secrets/alarm.webp)

A metric filter sees only lines that arrive **after** you created it. The errors from Level 6 don't count. A few minutes without errors bring the alarm back to **OK**.

- [ ] The alarm changed to **In alarm**

> **Exam link:** "alert on a pattern in the logs with the least effort" means a metric filter and an alarm. To **process** every matching line in near real time, use a subscription filter.

## Level 8: Personal data

**Goal:** a safety net for the day when somebody logs too much.

### Theory: Data protection policies

A **data protection policy** looks for patterns that AWS knows, such as email addresses and card numbers, and masks them. It works only on lines that arrive **after** it. It won't recognise your own customer numbers, unless you add a **custom data identifier**.

The original isn't deleted. Whoever has the permission **`logs:Unmask`** can still see it. Give it to very few people.

Masking is the net, not the plan. The plan is to log identifiers only.

### Step 8.1: Somebody turns on debug

1. In Parameter Store, open `/dva-lab/pay/dev/debug`, choose **Edit**, change the value to `on`, and save.
2. Wait six seconds, and test the function:

```json
{ "orderId": "46", "amount": 30, "email": "ana@example.com" }
```

3. Search the log group for `{ $.level = "DEBUG" }`, and open the line. Ana's address is there, for everybody who may read the log.

### Step 8.2: Add the mask

1. On the page of the log group, open the tab **Data protection**, and choose **Create policy**.
2. Under **Managed data identifiers**, search for `EmailAddress`, and tick it. Leave the audit destinations empty.

![One identifier is enough for this lab.](images/secrets/mask.webp)

3. Choose **Activate data protection**.
4. Test the function again, with Ben:

```json
{ "orderId": "47", "amount": 30, "email": "ben@example.com" }
```

5. Search for `{ $.level = "DEBUG" }` again, and open both lines:

![Ana's line is older than the policy. Ben's address is masked.](images/secrets/masked.webp)

### Step 8.3: See the original, and tidy up

1. In CloudShell, ask for the original:

```bash
aws logs filter-log-events --log-group-name /aws/lambda/dva-lab-pay --unmask \
  --filter-pattern '{ $.level = "DEBUG" }' --query "events[].message" --output text
```

2. Set the parameter `/dva-lab/pay/dev/debug` back to `off`.

- [ ] One address is masked, and you can say why the other isn't
- [ ] You know which permission shows the original

> **Exam link:** "hide personal data in CloudWatch Logs without changing the application" means a data protection policy. Finding personal data in **S3** is the job of Amazon Macie.

## Level 9: Rebuild it from a template

**Goal:** describe the settings, the secret, the log group and the alarm in one file.

### Theory: What a template should hold

- The template holds **no key**. It creates a secret with a random value, and you put the provider's key in afterwards.
- The log group is part of the stack. So its retention and its mask exist **before** the first line is written, and it disappears with the stack.
- If another resource needs the value of a secret, use a **dynamic reference**: `{{resolve:secretsmanager:NAME:SecretString:password}}`. Don't use one to fill a Lambda environment variable, because the value would be visible there, as in Level 2.

### Step 9.1: Prepare the files

::: python
On your computer, make `pay.zip` with the code from Step 4.2. It contains one file named `lambda_function.py`, at the top of the zip and not in a folder.
:::

::: node
On your computer, make `pay.zip` with the code from Step 4.2. It contains one file named `index.mjs`, at the top of the zip and not in a folder.
:::

Save this as `template.yaml`:

```yaml
AWSTemplateFormatVersion: "2010-09-09"
Transform: AWS::Serverless-2016-10-31
Description: DVA lab - secrets and logging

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
  Stage:
    Type: String
    Default: test
    AllowedValues: [test, prod]

Resources:
  Currency:
    Type: AWS::SSM::Parameter
    Properties:
      Name: !Sub "/dva-lab/sam/${Stage}/currency"
      Type: String
      Value: AUD

  MaxAmount:
    Type: AWS::SSM::Parameter
    Properties:
      Name: !Sub "/dva-lab/sam/${Stage}/max-amount"
      Type: String
      Value: "500"

  Debug:
    Type: AWS::SSM::Parameter
    Properties:
      Name: !Sub "/dva-lab/sam/${Stage}/debug"
      Type: String
      Value: "off"

  PaymentKey:
    Type: AWS::SecretsManager::Secret
    Properties:
      Name: !Sub "${AWS::StackName}-key"
      Description: Replace the generated value with the provider's key
      GenerateSecretString:
        SecretStringTemplate: "{}"
        GenerateStringKey: apiKey
        ExcludePunctuation: true

  PayLog:
    Type: AWS::Logs::LogGroup
    DeletionPolicy: Delete
    UpdateReplacePolicy: Delete
    Properties:
      RetentionInDays: 7
      DataProtectionPolicy:
        Name: mask
        Version: "2021-06-01"
        Statement:
          - Sid: audit
            DataIdentifier: ["arn:aws:dataprotection::aws:data-identifier/EmailAddress"]
            Operation: { Audit: { FindingsDestination: {} } }
          - Sid: mask
            DataIdentifier: ["arn:aws:dataprotection::aws:data-identifier/EmailAddress"]
            Operation: { Deidentify: { MaskConfig: {} } }

  Pay:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri:
        Bucket: !Ref CodeBucket
        Key: pay.zip
      Handler: !Ref Handler
      Runtime: !Ref Runtime
      Architectures: [arm64]
      MemorySize: 256
      Timeout: 30
      LoggingConfig:
        LogGroup: !Ref PayLog
      Environment:
        Variables:
          SETTINGS_PATH: !Sub "/dva-lab/sam/${Stage}"
          SECRET_ID: !Ref PaymentKey
          CACHE_SECONDS: "300"
      Policies:
        - Version: "2012-10-17"
          Statement:
            - Effect: Allow
              Action: ssm:GetParametersByPath
              Resource:
                - !Sub "arn:aws:ssm:${AWS::Region}:${AWS::AccountId}:parameter/dva-lab/sam/${Stage}"
                - !Sub "arn:aws:ssm:${AWS::Region}:${AWS::AccountId}:parameter/dva-lab/sam/${Stage}/*"
            - Effect: Allow
              Action: secretsmanager:GetSecretValue
              Resource: !Ref PaymentKey

  ErrorFilter:
    Type: AWS::Logs::MetricFilter
    Properties:
      LogGroupName: !Ref PayLog
      FilterPattern: '{ $.level = "ERROR" }'
      MetricTransformations:
        - MetricName: !Sub "PayErrors-${Stage}"
          MetricNamespace: DvaLab
          MetricValue: "1"
          DefaultValue: 0

  ErrorAlarm:
    Type: AWS::CloudWatch::Alarm
    Properties:
      Namespace: DvaLab
      MetricName: !Sub "PayErrors-${Stage}"
      Statistic: Sum
      Period: 60
      EvaluationPeriods: 1
      Threshold: 0
      ComparisonOperator: GreaterThanThreshold
      TreatMissingData: notBreaching

Outputs:
  Function:
    Value: !Ref Pay
```

In **S3**, create a bucket in Singapore with a name that starts with `dva-lab-code-`, followed by a few random characters. Keep all the other settings. Upload both files to the top of it.

### Step 9.2: Create a role for CloudFormation

Without its own role, the stack would use all of your permissions. Make a narrower role first.

1. In IAM, create a role. Keep **AWS service**, choose **CloudFormation**, and select the use case **CloudFormation** below it. Name it `dva-lab-cfn-role`.
2. Add this inline policy with the name `build-secrets`:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "ReadTheCode",
      "Effect": "Allow",
      "Action": "s3:GetObject",
      "Resource": "arn:aws:s3:::dva-lab-code-*/*"
    },
    {
      "Sid": "UseTheSamTransform",
      "Effect": "Allow",
      "Action": "cloudformation:CreateChangeSet",
      "Resource": "arn:aws:cloudformation:ap-southeast-1:aws:transform/Serverless-2016-10-31"
    },
    {
      "Sid": "ManageTheResources",
      "Effect": "Allow",
      "Action": [
        "ssm:*",
        "secretsmanager:*",
        "logs:*",
        "cloudwatch:*",
        "lambda:*"
      ],
      "Resource": [
        "arn:aws:ssm:ap-southeast-1:*:parameter/dva-lab/sam/*",
        "arn:aws:secretsmanager:ap-southeast-1:*:secret:dva-lab-secrets-*",
        "arn:aws:logs:ap-southeast-1:*:log-group:dva-lab-secrets-*",
        "arn:aws:cloudwatch:ap-southeast-1:*:alarm:dva-lab-secrets-*",
        "arn:aws:lambda:ap-southeast-1:*:function:dva-lab-secrets-*"
      ]
    },
    {
      "Sid": "LookAtLogGroupsAndMakeAPassword",
      "Effect": "Allow",
      "Action": [
        "logs:DescribeLogGroups", "secretsmanager:GetRandomPassword"
      ],
      "Resource": "*"
    },
    {
      "Sid": "ManageTheRole",
      "Effect": "Allow",
      "Action": [
        "iam:CreateRole", "iam:DeleteRole", "iam:GetRole", "iam:PassRole",
        "iam:AttachRolePolicy", "iam:DetachRolePolicy", "iam:GetRolePolicy",
        "iam:PutRolePolicy", "iam:DeleteRolePolicy", "iam:TagRole", "iam:UntagRole"
      ],
      "Resource": "arn:aws:iam::*:role/dva-lab-secrets-*"
    }
  ]
}
```

It may do a lot, but only with names that start with `dva-lab`. Delete this role as soon as the lab is finished.

### Step 9.3: Create the stack

1. Open this **quick create** link. Replace `YOUR-BUCKET` twice:

```text
https://ap-southeast-1.console.aws.amazon.com/cloudformation/home?region=ap-southeast-1#/stacks/create/review?templateURL=https://YOUR-BUCKET.s3.ap-southeast-1.amazonaws.com/template.yaml&stackName=dva-lab-secrets-test&param_CodeBucket=YOUR-BUCKET
```

::: python
2. The bucket is already filled in. Keep `lambda_function.lambda_handler`, `python3.13` and the stage `test`.
:::

::: node
2. The bucket is already filled in. Choose `index.handler` and `nodejs24.x`, and keep the stage `test`.
:::

3. Under **Permissions**, select `dva-lab-cfn-role`.
4. Read the boxes at the end, tick them, and choose **Create stack**. It takes about two minutes.

![Settings, secret, log group, filter and alarm come from one file. Your stack has the name `dva-lab-secrets-test`.](images/secrets/stack.webp)

5. On the tab **Outputs**, copy the name of the function, and test it in Lambda with order 42. The signature is different from before, because this stack has its own random key.

- [ ] The stack is complete, and the function answers
- [ ] You can show that no key is in the template

## When something goes wrong

| What you see | Likely cause | What to do |
| --- | --- | --- |
| `AccessDeniedException` for `ssm:GetParametersByPath` | The path in the policy doesn't match | Compare `SETTINGS_PATH` with the ARN in the policy |
| `AccessDeniedException` that names `kms:Decrypt` | The value uses a customer managed key | Allow `kms:Decrypt` on that key |
| A setting is missing, although it exists | More than 10 parameters, or a deeper level | Use a paginator, or ask for `Recursive` |
| A `SecureString` looks like random text | It wasn't decrypted | Ask with `WithDecryption` |
| The function uses the old key | It is cached | Wait for the cache to expire, or fetch again when the provider refuses the key |
| `{ $.level = "ERROR" }` finds nothing | The line isn't pure JSON, or it is only seconds old | Look for text in front of the object, or search again |
| The metric stays empty | The filter is newer than the lines | Cause a new error, and wait a few minutes |
| Lambda's `Errors` metric is 0, but requests fail | Your code handles the error and returns | Count them with a metric filter |
| An address isn't masked | The line is older than the policy, or the pattern is unknown | Add a custom identifier, and stop logging it |
| `ResourceExistsException` when you create the secret again | It is waiting for deletion | Restore it, or delete it with `--force-delete-without-recovery` |

## Clean up

Delete only what this lab created. Read the name on each page before you confirm. If you skipped a level, skip its items here.

1. **Stack:** in CloudFormation, delete the stack `dva-lab-secrets-test`, and wait until it has gone. It needs `dva-lab-cfn-role`, so don't delete that before it.
2. **Bucket:** in S3, select your `dva-lab-code-` bucket. Choose **Empty**, then **Delete**.
3. **Alarm:** in CloudWatch, delete the alarm `dva-lab-pay-errors`.
4. **Function:** in Lambda, delete `dva-lab-pay`.
5. **Logs:** in CloudWatch, delete the log group `/aws/lambda/dva-lab-pay`. The metric filter and the mask go with it. Old metric data disappears by itself, and costs nothing.
6. **Roles:** in IAM, delete `dva-lab-pay-role` and `dva-lab-cfn-role`.
7. **Parameters:** in Parameter Store, select the eight parameters that start with `/dva-lab/pay/`, and delete them.
8. **Secret:** the console can only schedule a deletion, 7 to 30 days ahead. To delete it at once, use CloudShell. This **can't be undone**:

```bash
aws secretsmanager delete-secret --secret-id dva-lab/payment \
  --force-delete-without-recovery --query Name
```

9. **Files:** in CloudShell, run `rm -rf ~/dva-secrets`. The folder contains the small Git repository from Level 1.

- [ ] No `dva-lab` function, parameter, secret, alarm, bucket, role or stack is left

## Flashcards

- A key was committed to Git. What do you do first? :: Revoke or rotate it. The history and every clone still contain it.
- Are Lambda environment variables encrypted? :: At rest, yes. But everyone who may read the configuration sees the values.
- Which operation reads a branch of parameters? :: `GetParametersByPath`, with at most 10 results at a time.
- How do you get the plain value of a `SecureString`? :: Ask with `WithDecryption`. With your own key, you also need `kms:Decrypt`.
- What does Secrets Manager have that Parameter Store doesn't? :: Automatic rotation.
- Why cache a secret? :: Fewer requests, lower cost and faster answers. The price is a short time with an old value.
- Who read the secret? Where do you look? :: In CloudTrail. `GetSecretValue` is a management event.
- Which CloudTrail events are off by default? :: Data events, such as S3 `GetObject` and Lambda `Invoke`.
- What turns log lines into a metric? :: A metric filter. It counts only new lines.
- How long does a log group keep its data by default? :: Forever. Set a retention period.
- What hides email addresses in CloudWatch Logs? :: A data protection policy, for lines that arrive after it.
- Who sees masked data? :: Principals with `logs:Unmask`.

## Sources

- [AWS Secrets Manager best practices](https://docs.aws.amazon.com/secretsmanager/latest/userguide/best-practices.html)
- [Parameter hierarchies](https://docs.aws.amazon.com/systems-manager/latest/userguide/sysman-paramstore-hierarchies.html)
- [`GetParametersByPath`](https://docs.aws.amazon.com/systems-manager/latest/APIReference/API_GetParametersByPath.html)
- [Lambda environment variables](https://docs.aws.amazon.com/lambda/latest/dg/configuration-envvars.html)
- [CloudTrail event history](https://docs.aws.amazon.com/awscloudtrail/latest/userguide/view-cloudtrail-events.html)
- [Secrets Manager events in CloudTrail](https://docs.aws.amazon.com/secretsmanager/latest/userguide/monitoring-cloudtrail.html)
- [Filter pattern syntax](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/FilterAndPatternSyntax.html)
- [Metric filters](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/MonitoringLogData.html)
- [Masking sensitive log data](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/mask-sensitive-log-data.html)
- [Dynamic references](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/dynamic-references-secretsmanager.html)

## Question 1

**Domain:** Security
**Topic:** Environment variables

A Lambda function has a third-party API key in an environment variable. An audit finds that several people with read-only access to Lambda can see the key.

What should the developer do?

- A. Turn on encryption at rest for the environment variables
- B. Move the key to the function's deployment package
- C. Rename the variable, so that its purpose isn't obvious
- D. Store the key in AWS Secrets Manager, and keep only its name in the variable

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** The function then reads the key at run time with its own role, and the configuration shows only a name. Environment variables are already encrypted at rest, but anyone who may read the configuration gets the decrypted value. The package can be downloaded, and a new name hides nothing.

</details>

## Question 2

**Domain:** Security
**Topic:** Parameter hierarchies

Functions for `dev` and `prod` read their settings from Parameter Store. A function in `dev` must never be able to read a setting of `prod`. New settings are added every week, and policies shouldn't change each time.

Which solution meets the requirements?

- A. Name the parameters `/app/dev/…` and `/app/prod/…`, and allow each role only its own path
- B. Use one path for all, and check the environment in the code
- C. Encrypt all parameters with the same KMS key
- D. List every parameter's ARN in each role's policy

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** A policy on a path also covers settings that are added later. A check in code can be wrong or left out. One key for all doesn't separate the environments, and a list of ARNs would have to change with every new setting.

</details>

## Question 3

**Domain:** Troubleshooting and Optimization
**Topic:** Metric filters

A function writes JSON logs and handles invalid input itself, so the Lambda `Errors` metric stays at 0. The developer creates a metric filter for `{ $.level = "ERROR" }`. The metric shows nothing, although yesterday's log contains many such lines.

What explains this?

- A. Metric filters work only with the Lambda JSON log format
- B. The function must have the permission `cloudwatch:PutMetricData`
- C. Metric filters count only log events that arrive after the filter is created
- D. The log group needs a retention period first

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The filter doesn't look back, so only new errors appear in the metric. For yesterday, use Logs Insights. Any line that is valid JSON can match, whichever way it was written. CloudWatch Logs creates the metric itself, so the function needs no permission, and retention has no effect on it.

</details>

## Question 4

**Domain:** Development with AWS Services
**Topic:** Caching secrets

A function reads a secret on every invocation. At busy times, latency and the cost of Secrets Manager both rise. The secret rotates once a month.

What should the developer do?

- A. Copy the secret into an environment variable at deployment
- B. Cache the secret in the execution environment for a few minutes
- C. Increase the function's timeout
- D. Write the secret to `/tmp` and never read it again

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Code outside the handler keeps the value between invocations, and the time limit makes sure that a rotated secret is picked up. A copy made at deployment is visible and gets out of date. A longer timeout changes neither cost nor latency. A copy that is never refreshed fails after the next rotation.

</details>

## Question 5

**Domain:** Security
**Topic:** Masking log data

A log group sometimes receives customers' email addresses. Developers must keep reading the logs. Only two people in the security team may see the original addresses.

Which TWO steps should be taken? (Select TWO.)

- A. Encrypt the log group with a customer managed key
- B. Add a data protection policy that masks email addresses
- C. Delete the log group each night
- D. Turn on CloudTrail data events
- E. Allow `logs:Unmask` only for the two people

<details>
<summary>Answer</summary>

**Answer:** B, E

**Explanation:** The policy masks addresses for everybody, and the permission shows the original to the few who need it. Encryption protects the stored data, but readers of the log group still see plain text. Deleting the log takes it away from the developers. CloudTrail records API calls and doesn't change logs.

</details>
