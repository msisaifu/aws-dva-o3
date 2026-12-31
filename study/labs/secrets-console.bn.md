# AWS console-এ secrets ও logging ল্যাব

**Domains:** Security, Troubleshooting and Optimization, Development with AWS Services

এটি secrets ও logging ল্যাবের console সংস্করণ। আপনি একটি ছোট payment function পাবেন, যার code-এর ভেতরে একটি key আছে। ধাপে ধাপে key-টি নিরাপদ জায়গায় সরাবেন, আর এমনভাবে বদলাবেন যেন সেটি ফাঁস হয়ে গেছে। তারপর function-এর log-কে এমন কিছুতে পরিণত করবেন, যা আপনাকে সতর্ক করে, আর কোনো customer-এর email address কাউকে দেখায় না। সবকিছু click করে বানাবেন, আর গুরুত্বপূর্ণ পর্দাগুলোর আসল screenshot দেওয়া আছে। **প্রতিটি লেভেল শুরু হয় তত্ত্ব দিয়ে, তারপর সেটি console-এ হাতে-কলমে করবেন।** সব code **Python ও Node.js**-এ আছে।

```flow
**লেভেল 1 থেকে 2:** code-এর ভেতরে একটি key, আর environment variable কেন সিন্দুক নয়
**লেভেল 3 থেকে 5:** Parameter Store, Secrets Manager, আর ফাঁস হওয়া একটি key
**লেভেল 6 থেকে 8:** যে log-এ খোঁজা যায়, একটি alarm, আর ঢেকে দেওয়া ব্যক্তিগত তথ্য
**লেভেল 9:** একটি template থেকে সবকিছু
```

লেভেলগুলোর নম্বর ও বিষয় [CLI সংস্করণের](secrets.bn.html) মতোই। দুটিই করলে ভালো অনুশীলন হয়, তবে একটি পরিষ্কার করে অন্যটি শুরু করুন, কারণ দুটিতে একই নাম ব্যবহার করা হয়েছে। প্রতিটি লেভেলের শেষে একটি checklist আছে, তাই সেখানে সহজেই থামতে পারেন।

## Objectives

- [ ] Git history ও function-এর configuration-এ secret খুঁজে বের করা
- [ ] Parameter Store-এর hierarchy-তে setting রাখা, আর একটি role-কে একটি শাখায় সীমিত করা
- [ ] Secrets Manager থেকে key পড়া ও cache করা
- [ ] Key ফাঁস হলে সঠিক ক্রমে ব্যবস্থা নেওয়া
- [ ] Request ID-সহ structured log লেখা, আর field ধরে খোঁজা
- [ ] Log-এর লাইন থেকে metric ও alarm বানানো
- [ ] CloudWatch Logs-এ ব্যক্তিগত তথ্য ঢেকে দেওয়া

## লেভেল 0: প্রস্তুতি

### যা যা লাগবে

- শেখার জন্য আলাদা একটি AWS account। যে account-এ আসল system চলে, সেটি কখনো নয়।
- এমন একটি IAM identity, যা Lambda, IAM, Secrets Manager, Systems Manager, CloudWatch, S3 ও CloudFormation পরিচালনা করতে পারে, আর CloudTrail পড়তে পারে। Root user ব্যবহার করবেন না।
- একটি web browser। কয়েকটি ধাপে **AWS CloudShell** লাগবে, যা console-এর ভেতরের একটি terminal।
- লেভেল 9-এর জন্য zip file বানানোর একটি উপায়

Lambda নতুন লাগছে? আগে [Lambda console ল্যাব](lambda-console.bn.html) করুন।

> যেকোনো code block-এর ওপরের ট্যাব থেকে **আপনার ভাষা বেছে নিন**: Python বা Node.js। শেষ পর্যন্ত সেটিই রাখুন।

> **খরচ:** একই দিনে পরিষ্কার করলে বড়জোর কয়েক সেন্ট। একটি secret-এর খরচ মাসে US$0.40, আর যতক্ষণ সেটি আছে শুধু ততক্ষণই ধরা হয়। Standard parameter বিনামূল্যে। একটি alarm, একটি metric আর কয়েকটি log লাইন সাধারণত free tier-এর মধ্যেই থাকে।

### ধাপ 0.1: Region বেছে নিয়ে CloudShell খুলুন

1. AWS console-এ sign in করুন, ওপরে ডান দিকের Region menu খুলে **Asia Pacific (Singapore)**, `ap-southeast-1` বেছে নিন।
2. ওপরের CloudShell icon চাপুন, আর prompt আসা পর্যন্ত অপেক্ষা করুন।
3. এটি paste করুন:

```bash
mkdir -p ~/dva-secrets && cd ~/dva-secrets
aws sts get-caller-identity
```

ARN-এর শেষে `:root` থাকলে থামুন, আর অন্য identity দিয়ে ঢুকুন। মাঝখানে CloudShell বন্ধ হয়ে গেলে আগে `cd ~/dva-secrets` চালান।

Screenshot-গুলো 2026 সালের ডিসেম্বরে নেওয়া। AWS প্রায়ই console বদলায়, তাই কোনো বোতাম অন্য জায়গায় থাকতে পারে। ছবি ও লেখায় `111122223333` মানে আপনার account number। **এর জায়গায় নিজেরটি বসান।** ছবির অন্য ID-গুলোও আপনার থেকে আলাদা হবে।

- [ ] আপনি Singapore Region-এ আছেন, আর জানেন কোন পরিচয়ে sign in করেছেন

## লেভেল 1: ভুলটি

**লক্ষ্য:** code-এর ভেতরের key কত সহজে বাইরে চলে যায়, তা দেখা।

### তত্ত্ব: Code-এর ভেতরের secret অনেকেই পড়তে পারে

একটি payment provider আপনাকে একটি API key দেয়। প্রতিটি request সেটি দিয়ে sign করতে হয়, যাতে provider বোঝে কে চাইছে। Key-টি source-এ থাকলে এদের কাছেও সেটি আছে:

- যারা function-এর code খুলতে বা download করতে পারে
- যারা Git repository clone করেছে, এমনকি বহু বছর আগে হলেও
- যারা কোনো build log বা backup পড়তে পারে

লাইনটি মুছে ফেললে লাভ হয় না, কারণ Git আগের প্রতিটি version রেখে দেয়।

### ধাপ 1.1: Function তৈরি করুন

::: python
1. **Lambda**-তে **Create function** চাপুন। নাম দিন `dva-lab-pay`, runtime **Python 3.13** আর architecture **arm64**।
:::

::: node
1. **Lambda**-তে **Create function** চাপুন। নাম দিন `dva-lab-pay`, runtime **Node.js 24.x** আর architecture **arm64**।
:::

2. আগে browser-এর আরেকটি tab-এ একটি role বানান। **IAM**-এ **Roles**, তারপর **Create role** চাপুন। **AWS service** ও **Lambda** বেছে নিন, `AWSLambdaBasicExecutionRole` যোগ করুন, আর নাম দিন `dva-lab-pay-role`।
3. Lambda-তে ফিরে **Custom execution role** চালু করুন, আর আগে থেকে থাকা role `dva-lab-pay-role` বেছে নিন। তালিকায় না থাকলে তালিকাটি reload করুন। তারপর function তৈরি করুন।
4. Code-এর জায়গায় এটি বসিয়ে **Deploy** চাপুন:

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

5. **Configuration**, **General configuration**-এ memory 256 MB আর timeout 30 সেকেন্ড করুন।
6. **Test** tab-এ এই event পাঠান:

```json
{ "orderId": "42", "amount": 40 }
```

উত্তরে signature `c45c75c2c721` থাকবে। Function শুধু প্রথম 12টি অক্ষর ফেরত দেয়। Key বদলেছে কি না বোঝার জন্য এটুকুই যথেষ্ট, আর এতে কিছু ফাঁস হয় না।

### ধাপ 1.2: Key-টি মুছুন, আবার খুঁজে বের করুন

বেশির ভাগ মানুষ প্রথমে যা করে, তা-ই করুন: লাইনটি মুছে আবার commit করুন। CloudShell-এ আলাদা একটি ছোট repository-তে এটি হবে:

Repository তৈরি করুন, আর key-টি commit করুন:

```bash
git init -q leak-demo
echo 'API_KEY = "demo-key-1111-2222-3333"' > leak-demo/settings.txt
git -C leak-demo add settings.txt
git -C leak-demo -c user.name=lab -c user.email=lab@example.com commit -q -m "Add settings"
```

Key-টি সরিয়ে আবার commit করুন:

```bash
echo 'API_KEY = "see Secrets Manager"' > leak-demo/settings.txt
git -C leak-demo -c user.name=lab -c user.email=lab@example.com commit -q -a -m "Remove the key"
```

History-তে key-টি খুঁজুন:

```bash
git -C leak-demo log -p -S demo-key --format="commit: %s" | grep -E "^commit|demo-key"
```

File থেকে key চলে গেছে, কিন্তু দুটি commit-এই রয়ে গেছে।

- [ ] আপনি signature পেয়েছেন, আর history-তে key-টি খুঁজে পেয়েছেন
- [ ] "লাইনটি মুছে ফেলা" কেন যথেষ্ট নয়, তা বলতে পারেন

> **পরীক্ষার সূত্র:** commit হওয়া key মানেই ফাঁস হওয়া key। **আগে সেটি বাতিল বা rotate করুন**, তারপর code পরিষ্কার করুন।

## লেভেল 2: Environment variable কোনো সিন্দুক নয়

**লক্ষ্য:** একটি function-এর configuration কে পড়তে পারে, তা দেখা।

### তত্ত্ব: রাখা থাকে encrypted, কিন্তু অনেকেই পড়তে পারে

Lambda environment variable **at rest** encrypt করে রাখে, আর যে-ই `GetFunctionConfiguration` ডাকতে পারে, তার জন্য decrypt করে দেয়। অনেক read-only role-ই তা পারে। **Customer managed key** ব্যবহার করলে তাদের সেই key-র অনুমতিও লাগত।

নাম ও ঠিকানার জন্য environment variable ভালো। Secret-এর বেলায় শুধু **সেটি কোথায় আছে** তা রাখুন।

### ধাপ 2.1: Key-টি সরান

1. **Configuration**, **Environment variables**-এ **Edit** চাপুন, আর `API_KEY` যোগ করুন, মান `demo-key-1111-2222-3333`। এটি বানানো একটি key। আসল key নিয়ে কখনো এমন করবেন না।
2. Code-এর জায়গায় এটি বসিয়ে **Deploy** চাপুন:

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

3. একই event দিয়ে আবার test করুন। Signature একই।
4. **Environment variables** আবার দেখুন। Key-টি সেখানে সাধারণ লেখা হিসেবে আছে। এবার function না খুলেই CloudShell থেকে সেটি পড়ুন:

```bash
aws lambda get-function-configuration --function-name dva-lab-pay \
  --query Environment.Variables
```

- [ ] Signature আগের মতোই, কারণ key একই
- [ ] আপনি function না হয়েও key-টি পড়তে পেরেছেন

> **পরীক্ষার সূত্র:** "developer-রা যেন password না দেখে" থাকলে environment variable বাদ। Secrets Manager, অথবা Parameter Store-এর `SecureString` বেছে নিন।

## লেভেল 3: Parameter Store-এ setting

**লক্ষ্য:** setting code-এর বাইরে রাখা, প্রতিটি environment-এর জন্য আলাদা একটি শাখা।

### তত্ত্ব: Parameter-এর hierarchy

Parameter-এর নাম দিয়ে একটি **hierarchy** বানানো যায়, যেমন `/dva-lab/pay/dev/currency`। একটি request, `GetParametersByPath`, পুরো একটি শাখা পড়ে ফেলে। এটি একবারে **সর্বোচ্চ 10টি** parameter দেয়, আরও থাকলে সঙ্গে একটি `NextToken`। `Recursive` না চাইলে শুধু একটি স্তর পড়ে।

`SecureString` encrypted অবস্থায় রাখা হয়। Decrypt করতে না বললে ফেরতও আসে encrypted অবস্থায়।

| | Parameter Store, standard | Parameter Store, advanced | Secrets Manager |
| --- | --- | --- | --- |
| সবচেয়ে বড় মান | 4 KB | 8 KB | 64 KB |
| বাড়তি খরচ | নেই | প্রতিটি parameter-এর জন্য | প্রতিটি secret ও request-এর জন্য |
| স্বয়ংক্রিয় rotation | না | না | হ্যাঁ |
| কিসের জন্য ভালো | Setting | বড় setting, মেয়াদ শেষের তারিখ | যেসব password ও key বদলায় |

### ধাপ 3.1: প্রথম parameter হাতে তৈরি করুন

1. **Systems Manager** খুলে **Parameter Store**, তারপর **Create parameter** চাপুন।
2. নাম দিন `/dva-lab/pay/dev/currency`। **Standard** ও **String**, আর data type **text** যেমন আছে রাখুন। মান দিন `AUD`।
3. **Create parameter** চাপুন।

### ধাপ 3.2: বাকিগুলো একসঙ্গে তৈরি করুন

আরও সাতটি form পূরণ করে নতুন কিছু শেখা যাবে না। CloudShell ব্যবহার করুন:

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

তালিকাটি reload করুন:

![একই চারটি নাম নিয়ে দুটি শাখা। দুটি মান encrypted।](images/secrets/parameters.webp)

### ধাপ 3.3: একটি encrypted মান দেখুন

1. `/dva-lab/pay/dev/support-code` খুলুন। মানটি লুকানো, আর decrypt করা মান দেখানোর একটি switch আছে।
2. CloudShell-এ শাখাটি পড়ুন, প্রথমে encrypted, তারপর decrypt করে:

```bash
aws ssm get-parameters-by-path --path /dva-lab/pay/dev \
  --query "Parameters[].[Name, Type, Value]" --output text
```

এবার decrypt করে:

```bash
aws ssm get-parameters-by-path --path /dva-lab/pay/dev --with-decryption \
  --query "Parameters[?Type=='SecureString'].Value" --output text
```

- [ ] তালিকায় আটটি parameter আছে
- [ ] একই parameter আপনি decrypt করে ও না করে দেখেছেন

> **পরীক্ষার সূত্র:** "বিনামূল্যে, rotation লাগবে না" মানে Parameter Store। "স্বয়ংক্রিয়ভাবে rotate" মানে Secrets Manager।

## লেভেল 4: Secrets Manager-এ key

**লক্ষ্য:** function চলার সময় তার setting ও key পড়বে, আর কিছু নয়।

### তত্ত্ব: আনুন, cache করুন, আর ঠিক সেটুকুরই অনুমতি দিন

Function setting হিসেবে পায় শুধু দুটি **নাম**: parameter-গুলোর path, আর secret-এর নাম। চলার সময় সে মানগুলো আনে, আর কিছুক্ষণ মনে রাখে। এই cache না থাকলে প্রতিটি request-এ সময় ও টাকা খরচ হতো।

তার role একটি শাখা ও একটি secret-এর অনুমতি দেয়। কেউ ভুল করে অন্য path দিলেও `dev` function `prod`-এর মান পর্যন্ত পৌঁছাতে পারে না।

### ধাপ 4.1: Key-টি রাখুন

আসল key কখনো command-এ লিখবেন না, কারণ shell সেটি মনে রাখে। এটি বানানো key, তাই CloudShell-এ সমস্যা নেই:

```bash
aws secretsmanager create-secret --name dva-lab/payment \
  --secret-string '{"apiKey": "demo-key-1111-2222-3333"}' --query ARN
```

**Secrets Manager** খুলে `dva-lab/payment` বেছে নিন। **Secret ARN** একটি text file-এ copy করে রাখুন। নিচে এর নাম `YOUR-SECRET-ARN`।

![পাতাটি secret-এর সবকিছু দেখায়, শুধু মানটি ছাড়া।](images/secrets/secret.webp)

### ধাপ 4.2: আসল function deploy করুন

এই version দুটিই পড়ে, কিছুক্ষণ মনে রাখে, input যাচাই করে আর structured log লেখে। লেভেল 5 থেকে 8-এ এসবই কাজে লাগবে। Code বদলে **Deploy** চাপুন:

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

`console.log` প্রতিটি লাইনের আগে সময় ও request ID বসায়, আর তখন লাইনটি আর JSON থাকে না। `process.stdout.write` লাইনটি যেমন আছে তেমনই রাখে।
:::

এবার environment variable বদলান। **`API_KEY` মুছে ফেলুন**, আর এই তিনটি যোগ করুন:

| Key | মান |
| --- | --- |
| `SETTINGS_PATH` | `/dva-lab/pay/dev` |
| `SECRET_ID` | `dva-lab/payment` |
| `CACHE_SECONDS` | `5` |

![শুধু নাম রয়ে গেছে। এখানে গোপন কিছু নেই।](images/secrets/settings.webp)

### ধাপ 4.3: Error পড়ুন, আর ঠিক সেটুকুরই অনুমতি দিন

1. Function test করুন। এটি `AccessDeniedException` দিয়ে ব্যর্থ হবে, আর message-এ `ssm:GetParametersByPath`-এর নাম থাকবে। Role শুধু log লিখতে পারে, আর কিছু নয়। শুরু করার জন্য এটিই সবচেয়ে ভালো অবস্থা।
2. IAM-এ `dva-lab-pay-role` খুলুন। **Add permissions**, তারপর **Create inline policy**, তারপর **JSON** চাপুন। এটি বসিয়ে নাম দিন `read-settings`:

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

3. 15 সেকেন্ড অপেক্ষা করে আবার test করুন। উত্তরে লেভেল 1-এর মতো একই signature, আর currency `AUD`।

`kms:Decrypt` লাগেনি, কারণ দুটি service-ই এখানে তাদের AWS managed key ব্যবহার করছে। **Customer managed key** হলে role-এর সেটিও লাগত।

### ধাপ 4.4: অন্য environment চেষ্টা করুন

1. `SETTINGS_PATH` বদলে `/dva-lab/pay/prod` করুন, আর test করুন। আবার `AccessDeniedException`: এই role `dev`-এর।
2. সেটি **আবার** `/dva-lab/pay/dev` করুন, আর আরেকবার test করুন।

- [ ] Function কাজ করে, আর তার environment variable-এ শুধু নাম আছে
- [ ] `dev` role `prod` শাখা পড়তে পারে না

> **পরীক্ষার সূত্র:** "প্রতিটি environment শুধু নিজের parameter পড়বে" মানে hierarchy, আর `Resource`-এ path দেওয়া IAM policy।

## লেভেল 5: Key ফাঁস হয়ে গেছে

**লক্ষ্য:** নতুন release ছাড়াই key বদলানো, আর অপব্যবহার খোঁজা।

### তত্ত্ব: সঠিক ক্রম

```flow
Key **বদলান**, যাতে পুরোনোটি অকেজো হয়
যেসব call-এর ব্যাখ্যা নেই, CloudTrail-এ সেগুলো **খুঁজুন**
Code ও history **পরিষ্কার করুন**
পরেরটি **ঠেকান**, প্রতিটি commit-এর আগে secret scanning দিয়ে
```

আসল provider-এর কাছে আগে নতুন key বানিয়ে জমা রাখবেন। তারপর পুরোনোটি বাতিল করবেন। চলমান function তার cache-এর মেয়াদ শেষ না হওয়া পর্যন্ত পুরোনো key ব্যবহার করতে পারে। তাই provider কয়েক মিনিট দুটি key-ই গ্রহণ করলে সুবিধা হয়। পাঁচ সেকেন্ড শুধু ল্যাবের জন্য, সাধারণত পাঁচ মিনিট রাখা হয়।

### ধাপ 5.1: Key বদলান

1. CloudShell-এ নতুন একটি version রাখুন:

```bash
aws secretsmanager put-secret-value --secret-id dva-lab/payment \
  --secret-string '{"apiKey": "demo-key-7777-8888-9999"}' --query VersionStages
```

2. ছয় সেকেন্ড অপেক্ষা করে order 42 দিয়ে আবার function test করুন। Deploy ছাড়াই signature বদলে গেছে।
3. Secret-টি খুলে **Versions** tab দেখুন। নতুন version-এর label `AWSCURRENT`, পুরোনোটির `AWSPREVIOUS`।

### ধাপ 5.2: Secret-টি কে পড়েছে?

1. **CloudTrail** খুলে **Event history** বেছে নিন।
2. **Event name** দিয়ে filter করুন, আর লিখুন `GetSecretValue`।
3. **User name** column দেখুন। আপনার function-এর নাম `dva-lab-pay`-ই তার session-এর নাম। নতুন event দেখা দিতে কয়েক মিনিট লাগে।

`GetSecretValue` একটি **management event**। কোনো প্রস্তুতি ছাড়াই CloudTrail এটি লিখে রাখে, আর 90 দিন দেখায়। S3-এর object পড়া একটি **data event**। একটি trail-এ চালু না করা পর্যন্ত সেগুলো বন্ধ থাকে।

- [ ] নতুন key-র পর signature বদলেছে
- [ ] যেসব call-এর ব্যাখ্যা নেই, সেগুলো কোথায় খুঁজতে হয় তা জানেন

> **পরীক্ষার সূত্র:** "এই secret বা key কে ব্যবহার করেছে?" মানে CloudTrail। CloudWatch Logs-এ থাকে শুধু আপনার নিজের code যা লেখে।

## লেভেল 6: যে log-এ খোঁজা যায়

**লক্ষ্য:** হাজারো request-এর মধ্যে একটি খুঁজে বের করা।

### তত্ত্ব: Structured log ও request ID

প্রতিটি লাইন **একটি JSON object**, যাতে থাকে level, action আর request ID। তাই শব্দ নয়, field ধরে খোঁজেন।

কোনো request ব্যর্থ হলে যে ডেকেছে সে জানে amount-টি ঠিক নয়, আর support-কে দেওয়ার মতো একটি নম্বর পায়। আপনার setting, stack trace বা কোনো table-এর নাম সে জানতে পারে না।

### ধাপ 6.1: কয়েকটি লাইন তৈরি করুন

এই তিনটি event দিয়ে একের পর এক function test করুন। শেষ উত্তরের `requestId` copy করে রাখুন:

```json
{ "orderId": "43", "amount": 25 }
```

```json
{ "orderId": "abc", "amount": 25 }
```

```json
{ "orderId": "44", "amount": 9000 }
```

### ধাপ 6.2: Field ধরে খুঁজুন

1. **Monitor** tab-এ **View CloudWatch logs** চাপুন। তারপর **Search log group** চাপুন।
2. Filter bar-এ এগুলো একটি একটি করে লিখে Enter চাপুন:

```text
{ $.level = "ERROR" }
{ $.orderId = "43" }
"YOUR-REQUEST-ID"
"demo-key"
```

প্রথমটি দুটি error দেখায়, দ্বিতীয়টি একটি order। তৃতীয়টি একটি request-এর সব লাইন দেখায়। শেষেরটি **কিছুই** পায় না, আর সেটিই ঠিক: কোনো key-ই log-এ নেই।

### ধাপ 6.3: Logs Insights-এ একটি প্রশ্ন করুন

1. Log group-এ ফিরে **View in Logs Insights** চাপুন।
2. Editor যদি `SOURCE … |` লাইন দিয়ে শুরু হয়, সেটি রেখে দিন, কারণ কোন log group ও কোন সময় পড়তে হবে তা সেখানে লেখা আছে। তার নিচে এটি লিখে **Run** চাপুন:

```text
fields @timestamp, error, requestId
| filter level = "ERROR"
| sort @timestamp desc
| limit 20
```

![Query-টি error-গুলো খুঁজে পায়, আর কখন ঘটেছে তা দেখায়।](images/secrets/insights.webp)

3. শেষ দুটি লাইনের জায়গায় `| stats count() by error` লিখুন। এবার দেখবেন কোন error কতবার ঘটেছে।

একটি query যত data **পড়ে**, তার জন্যই টাকা দেন। তাই অল্প সময় বেছে নিন।

### ধাপ 6.4: কত দিন রাখবেন ঠিক করুন

অন্য কিছু না বললে log group সবকিছু **চিরকাল** রেখে দেয়। Log group-এর পাতায় **Actions**, তারপর **Edit retention setting** চাপুন। **1 week (7 days)** বেছে নিয়ে save করুন।

- [ ] ID দিয়ে একটি request খুঁজে পেয়েছেন
- [ ] কোনো key-ই log-এ নেই
- [ ] Log group লাইনগুলো 7 দিন রাখে

> **পরীক্ষার সূত্র:** "অনেক log group-এ খোঁজা ও গোনা" মানে CloudWatch Logs Insights। "Log-এর খরচ কমানো" সাধারণত retention দিয়ে শুরু হয়।

## লেভেল 7: Log-ই আপনাকে ডাকুক

**লক্ষ্য:** error দেখা দিলে একটি alarm, কোনো code ছাড়াই।

### তত্ত্ব: Metric filter ও alarm

```flow
`"level": "ERROR"`-সহ একটি লাইন log group-এ আসে
**Metric filter** সেটি `PayErrors` metric-এ গোনে
**Alarm** এক মিনিটের মধ্যে 0-এর বেশি দেখে
Alarm বদলে **In alarm** হয়, আর SNS দিয়ে বার্তা পাঠাতে পারে
```

এখানে Lambda-র নিজের `Errors` metric 0-ই থাকে। Function খারাপ input সামলে স্বাভাবিকভাবেই উত্তর দিয়েছে। শুধু আপনার log-ই এর কথা জানে।

### ধাপ 7.1: Metric filter তৈরি করুন

1. Log group-এর পাতায় **Actions**, তারপর **Create metric filter** চাপুন।
2. এই pattern লিখুন। যে তালিকা খোলে, সেখানে আপনার pattern-সহ **Use:** বেছে নিন, তারপর **Next** চাপুন:

```text
{ $.level = "ERROR" }
```

3. Filter-এর নাম দিন `dva-lab-pay-errors`, namespace `DvaLab`, metric-এর নাম `PayErrors`, মান `1` আর default মান `0`।

![মিলে যাওয়া প্রতিটি লাইন 1 হিসেবে গোনা হয়। না মিললে মান 0।](images/secrets/metric-filter.webp)

4. **Next**, তারপর **Create metric filter** চাপুন।

### ধাপ 7.2: Alarm তৈরি করুন

1. CloudWatch-এ **Alarms**, তারপর **Create alarm** চাপুন। **Metrics** ও **Classic** যেমন আছে রেখে **Select metric** চাপুন।
2. **DvaLab** বেছে নিন, তারপর dimension ছাড়া metric-গুলো, আর `PayErrors` বাছুন। Metric-টি এখনো না থাকলে ধাপ 6.1-এর মতো আরেকটি error ঘটান, আর দুই মিনিট অপেক্ষা করুন।
3. Statistic **Sum** আর period **1 minute** বেছে নিন।
4. **Conditions**-এ **Static** ও **Greater** বেছে নিয়ে লিখুন `0`।
5. **Additional configuration** খুলুন। **Missing data treatment**-এ **Treat missing data as good** দিন। রাতে কোনো request না এলে সেটি সমস্যা নয়।

![এক মিনিটে 0-এর বেশি error, আর data না থাকলে সেটি ভালো ধরা হয়।](images/secrets/alarm-condition.webp)

6. **Next** চাপুন। কোনো notification থাকলে সরিয়ে দিন, আবার **Next** চাপুন, আর **Proceed without actions** নিশ্চিত করুন। বাস্তবে এখানে একটি SNS topic বেছে নিতেন।
7. নাম দিন `dva-lab-pay-errors`, **Next** চাপুন, আর তৈরি করুন।

### ধাপ 7.3: Alarm বাজান

1. যে amount কখনো ঠিক হতে পারে না, তা দিয়ে function test করুন:

```json
{ "orderId": "45", "amount": -1 }
```

2. দুই মিনিট অপেক্ষা করে alarm-টি খুলুন:

![একটি error-ই যথেষ্ট ছিল। লাল রেখাটি সীমা।](images/secrets/alarm.webp)

Metric filter শুধু সেই লাইনগুলো দেখে, যেগুলো সেটি তৈরি করার **পরে** এসেছে। লেভেল 6-এর error-গুলো গোনা হয় না। কয়েক মিনিট error না হলে alarm আবার **OK** হয়ে যায়।

- [ ] Alarm বদলে **In alarm** হয়েছে

> **পরীক্ষার সূত্র:** "সবচেয়ে কম পরিশ্রমে log-এর একটি pattern দেখে সতর্ক করা" মানে metric filter ও alarm। মিলে যাওয়া প্রতিটি লাইন প্রায় সঙ্গে সঙ্গে **process** করতে হলে subscription filter।

## লেভেল 8: ব্যক্তিগত তথ্য

**লক্ষ্য:** যেদিন কেউ বেশি কিছু log করে ফেলবে, সেদিনের জন্য একটি নিরাপত্তা জাল।

### তত্ত্ব: Data protection policy

**Data protection policy** AWS-এর চেনা pattern খোঁজে, যেমন email address ও card number, আর সেগুলো ঢেকে দেয়। এটি শুধু সেই লাইনে কাজ করে, যা policy-র **পরে** আসে। আপনার নিজের customer number এটি চিনবে না, যদি না একটি **custom data identifier** যোগ করেন।

আসল লেখা মুছে যায় না। যার **`logs:Unmask`** অনুমতি আছে, সে এখনো দেখতে পারে। খুব কম মানুষকে এটি দিন।

ঢেকে দেওয়াটা জাল, পরিকল্পনা নয়। পরিকল্পনা হলো শুধু identifier log করা।

### ধাপ 8.1: কেউ একজন debug চালু করল

1. Parameter Store-এ `/dva-lab/pay/dev/debug` খুলে **Edit** চাপুন, মান বদলে `on` করুন, আর save করুন।
2. ছয় সেকেন্ড অপেক্ষা করে function test করুন:

```json
{ "orderId": "46", "amount": 30, "email": "ana@example.com" }
```

3. Log group-এ `{ $.level = "DEBUG" }` খুঁজুন, আর লাইনটি খুলুন। Ana-র address সেখানে আছে, আর যে-ই log পড়তে পারে সে-ই দেখতে পায়।

### ধাপ 8.2: ঢাকনা যোগ করুন

1. Log group-এর পাতায় **Data protection** tab খুলে **Create policy** চাপুন।
2. **Managed data identifiers**-এ `EmailAddress` খুঁজে টিক দিন। Audit destination-গুলো খালি রাখুন।

![এই ল্যাবের জন্য একটি identifier-ই যথেষ্ট।](images/secrets/mask.webp)

3. **Activate data protection** চাপুন।
4. এবার Ben-কে দিয়ে আবার function test করুন:

```json
{ "orderId": "47", "amount": 30, "email": "ben@example.com" }
```

5. আবার `{ $.level = "DEBUG" }` খুঁজুন, আর দুটি লাইনই খুলুন:

![Ana-র লাইনটি policy-র চেয়ে পুরোনো। Ben-এর address ঢাকা।](images/secrets/masked.webp)

### ধাপ 8.3: আসলটি দেখুন, আর গুছিয়ে ফেলুন

1. CloudShell-এ আসল লেখাটি চান:

```bash
aws logs filter-log-events --log-group-name /aws/lambda/dva-lab-pay --unmask \
  --filter-pattern '{ $.level = "DEBUG" }' --query "events[].message" --output text
```

2. `/dva-lab/pay/dev/debug` parameter আবার `off` করুন।

- [ ] একটি address ঢাকা, আর অন্যটি কেন নয় তা বলতে পারেন
- [ ] কোন অনুমতি আসলটি দেখায়, তা জানেন

> **পরীক্ষার সূত্র:** "application না বদলে CloudWatch Logs-এ ব্যক্তিগত তথ্য লুকানো" মানে data protection policy। **S3**-এ ব্যক্তিগত তথ্য খোঁজা Amazon Macie-র কাজ।

## লেভেল 9: একটি template থেকে আবার তৈরি করুন

**লক্ষ্য:** setting, secret, log group ও alarm একটি file-এ বর্ণনা করা।

### তত্ত্ব: একটি template-এ কী থাকা উচিত

- Template-এ **কোনো key নেই**। এটি এলোমেলো একটি মান দিয়ে secret তৈরি করে, আর provider-এর key আপনি পরে বসান।
- Log group-টি stack-এর অংশ। তাই প্রথম লাইন লেখার **আগেই** তার retention ও ঢাকনা থাকে, আর stack-এর সঙ্গেই সেটি মুছে যায়।
- অন্য কোনো resource-এর যদি একটি secret-এর মান লাগে, **dynamic reference** ব্যবহার করুন: `{{resolve:secretsmanager:NAME:SecretString:password}}`। এটি দিয়ে Lambda-র environment variable পূরণ করবেন না, কারণ লেভেল 2-এর মতো মানটি সেখানে দেখা যাবে।

### ধাপ 9.1: File-গুলো প্রস্তুত করুন

::: python
নিজের computer-এ ধাপ 4.2-এর code দিয়ে `pay.zip` বানান। এতে `lambda_function.py` নামে একটি file থাকবে, zip-এর একেবারে ওপরে, কোনো folder-এর ভেতরে নয়।
:::

::: node
নিজের computer-এ ধাপ 4.2-এর code দিয়ে `pay.zip` বানান। এতে `index.mjs` নামে একটি file থাকবে, zip-এর একেবারে ওপরে, কোনো folder-এর ভেতরে নয়।
:::

এটি `template.yaml` নামে save করুন:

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

**S3**-তে Singapore-এ একটি bucket তৈরি করুন, যার নাম `dva-lab-code-` দিয়ে শুরু, আর তারপরে কয়েকটি এলোমেলো অক্ষর। বাকি সব setting যেমন আছে রাখুন। দুটি file-ই bucket-এর একেবারে ওপরের স্তরে upload করুন।

### ধাপ 9.2: CloudFormation-এর জন্য একটি role তৈরি করুন

নিজের role না থাকলে stack আপনার সব অনুমতি ব্যবহার করত। আগে একটি সীমিত role বানান।

1. IAM-এ একটি role তৈরি করুন। **AWS service** রেখে **CloudFormation** বাছুন, আর তার নিচে use case **CloudFormation** বেছে নিন। নাম দিন `dva-lab-cfn-role`।
2. `build-secrets` নামে এই inline policy যোগ করুন:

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

এটি অনেক কিছু করতে পারে, তবে শুধু `dva-lab` দিয়ে শুরু হওয়া নামের ওপর। ল্যাব শেষ হওয়ামাত্র এই role মুছে ফেলুন।

### ধাপ 9.3: Stack তৈরি করুন

1. এই **quick create** link খুলুন। দুই জায়গায় `YOUR-BUCKET` বদলান:

```text
https://ap-southeast-1.console.aws.amazon.com/cloudformation/home?region=ap-southeast-1#/stacks/create/review?templateURL=https://YOUR-BUCKET.s3.ap-southeast-1.amazonaws.com/template.yaml&stackName=dva-lab-secrets-test&param_CodeBucket=YOUR-BUCKET
```

::: python
2. Bucket আগে থেকেই বসানো আছে। `lambda_function.lambda_handler`, `python3.13` আর stage `test` যেমন আছে রাখুন।
:::

::: node
2. Bucket আগে থেকেই বসানো আছে। `index.handler` ও `nodejs24.x` বেছে নিন, আর stage `test` রাখুন।
:::

3. **Permissions**-এ `dva-lab-cfn-role` বাছুন।
4. শেষের box-গুলো পড়ুন, টিক দিন, আর **Create stack** চাপুন। প্রায় দুই মিনিট লাগে।

![Setting, secret, log group, filter ও alarm একটি file থেকেই আসে। আপনার stack-এর নাম `dva-lab-secrets-test`।](images/secrets/stack.webp)

5. **Outputs** tab-এ function-এর নাম copy করুন, আর Lambda-য় order 42 দিয়ে test করুন। Signature আগের থেকে আলাদা, কারণ এই stack-এর নিজের এলোমেলো একটি key আছে।

- [ ] Stack সম্পূর্ণ হয়েছে, আর function উত্তর দেয়
- [ ] Template-এ যে কোনো key নেই, তা দেখাতে পারেন

## কোনো সমস্যা হলে

| যা দেখছেন | সম্ভাব্য কারণ | কী করবেন |
| --- | --- | --- |
| `ssm:GetParametersByPath`-এর জন্য `AccessDeniedException` | Policy-র path মেলে না | Policy-র ARN-এর সঙ্গে `SETTINGS_PATH` মিলিয়ে দেখুন |
| `AccessDeniedException`, যাতে `kms:Decrypt`-এর নাম আছে | মানটি একটি customer managed key ব্যবহার করে | সেই key-তে `kms:Decrypt`-এর অনুমতি দিন |
| একটি setting আছে, অথচ পাওয়া যাচ্ছে না | 10টির বেশি parameter, অথবা আরও নিচের স্তর | Paginator ব্যবহার করুন, অথবা `Recursive` চান |
| `SecureString` দেখতে এলোমেলো লেখার মতো | Decrypt করা হয়নি | `WithDecryption` দিয়ে চান |
| Function পুরোনো key ব্যবহার করছে | সেটি cache-এ আছে | Cache-এর মেয়াদ শেষ হতে দিন, অথবা provider key না মানলে আবার আনুন |
| `{ $.level = "ERROR" }` কিছু পায় না | লাইনটি খাঁটি JSON নয়, অথবা মাত্র কয়েক সেকেন্ড আগের | Object-এর আগে কোনো লেখা আছে কি না দেখুন, অথবা আবার খুঁজুন |
| Metric খালি থাকে | Filter-টি লাইনগুলোর চেয়ে নতুন | নতুন একটি error ঘটান, আর কয়েক মিনিট অপেক্ষা করুন |
| Lambda-র `Errors` metric 0, অথচ request ব্যর্থ হচ্ছে | আপনার code error সামলে উত্তর দেয় | Metric filter দিয়ে গুনুন |
| একটি address ঢাকা নয় | লাইনটি policy-র চেয়ে পুরোনো, অথবা pattern অচেনা | Custom identifier যোগ করুন, আর সেটি log করা বন্ধ করুন |
| আবার secret তৈরি করলে `ResourceExistsException` | সেটি মুছে যাওয়ার অপেক্ষায় আছে | ফিরিয়ে আনুন, অথবা `--force-delete-without-recovery` দিয়ে মুছুন |

## Clean up

শুধু এই ল্যাবে তৈরি জিনিস মুছবেন। নিশ্চিত করার আগে প্রতিটি পাতায় নাম পড়ে নিন। কোনো লেভেল বাদ দিয়ে থাকলে এখানে তার জিনিসও বাদ দিন।

1. **Stack:** CloudFormation-এ `dva-lab-secrets-test` stack মুছুন, আর সেটি চলে যাওয়া পর্যন্ত অপেক্ষা করুন। এর জন্য `dva-lab-cfn-role` লাগে, তাই সেটি আগে মুছবেন না।
2. **Bucket:** S3-তে আপনার `dva-lab-code-` bucket বাছুন। **Empty**, তারপর **Delete** চাপুন।
3. **Alarm:** CloudWatch-এ `dva-lab-pay-errors` alarm মুছুন।
4. **Function:** Lambda-য় `dva-lab-pay` মুছুন।
5. **Log:** CloudWatch-এ `/aws/lambda/dva-lab-pay` log group মুছুন। Metric filter ও ঢাকনা তার সঙ্গেই চলে যায়। পুরোনো metric data নিজে থেকেই মিলিয়ে যায়, আর কোনো খরচ নেই।
6. **Role:** IAM-এ `dva-lab-pay-role` ও `dva-lab-cfn-role` মুছুন।
7. **Parameter:** Parameter Store-এ `/dva-lab/pay/` দিয়ে শুরু হওয়া আটটি parameter বেছে নিয়ে মুছুন।
8. **Secret:** console শুধু 7 থেকে 30 দিন পরে মোছার সময় ঠিক করতে পারে। এখনই মুছতে CloudShell ব্যবহার করুন। এটি **আর ফেরানো যায় না**:

```bash
aws secretsmanager delete-secret --secret-id dva-lab/payment \
  --force-delete-without-recovery --query Name
```

9. **File:** CloudShell-এ `rm -rf ~/dva-secrets` চালান। এই folder-এ লেভেল 1-এর ছোট Git repository-টি আছে।

- [ ] `dva-lab` নামের কোনো function, parameter, secret, alarm, bucket, role বা stack আর নেই

## Flashcards

- একটি key Git-এ commit হয়েছে। প্রথমে কী করবেন? :: Revoke বা rotate। History ও প্রতিটি clone-এ সেটি এখনো আছে।
- Lambda environment variable কি encrypted? :: At rest, হ্যাঁ। কিন্তু যে কেউ configuration পড়তে পারলে মানগুলো দেখে।
- কোন operation parameter-এর একটি শাখা পড়ে? :: `GetParametersByPath`, একবারে সর্বোচ্চ 10টি ফল।
- `SecureString`-এর সাধারণ মান কীভাবে পাবেন? :: `WithDecryption` দিয়ে চেয়ে। নিজের key হলে `kms:Decrypt`-ও লাগে।
- Secrets Manager-এ কী আছে, যা Parameter Store-এ নেই? :: Automatic rotation।
- Secret কেন cache করবেন? :: Request কম, খরচ কম, উত্তর দ্রুত। বিনিময়ে অল্প সময় পুরোনো মান থাকতে পারে।
- Secret-টি কে পড়েছে? কোথায় দেখবেন? :: CloudTrail-এ। `GetSecretValue` একটি management event।
- কোন CloudTrail event default-এ বন্ধ? :: Data event, যেমন S3 `GetObject` ও Lambda `Invoke`।
- Log line থেকে metric বানায় কী? :: Metric filter। এটি শুধু নতুন line গোনে।
- Log group default-এ কতদিন data রাখে? :: চিরকাল। Retention period ঠিক করে দিন।
- CloudWatch Logs-এ email address ঢাকে কী? :: Data protection policy, তবে শুধু এর পরে আসা line-এ।
- ঢাকা data কে দেখতে পারে? :: যাদের `logs:Unmask` আছে।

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

একটি Lambda function-এর environment variable-এ তৃতীয় পক্ষের একটি API key আছে। Audit-এ দেখা গেল, Lambda-তে শুধু read-only access আছে এমন কয়েকজনও key-টি দেখতে পারেন।

Developer-এর কী করা উচিত?

- A. Environment variable-এর জন্য encryption at rest চালু করা
- B. Key-টি function-এর deployment package-এ সরানো
- C. Variable-এর নাম বদলানো, যাতে উদ্দেশ্য বোঝা না যায়
- D. Key-টি AWS Secrets Manager-এ রাখা, আর variable-এ শুধু তার নাম রাখা

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Function তখন চলার সময় নিজের role দিয়ে key পড়ে, আর configuration-এ শুধু নাম দেখা যায়। Environment variable আগে থেকেই at rest encrypted, কিন্তু যে কেউ configuration পড়তে পারলে decrypt করা মান পায়। Package নামিয়ে নেওয়া যায়, আর নতুন নাম কিছুই লুকায় না।

</details>

## Question 2

**Domain:** Security
**Topic:** Parameter hierarchies

`dev` ও `prod`-এর function-গুলো Parameter Store থেকে setting পড়ে। `dev`-এর function যেন কখনো `prod`-এর setting পড়তে না পারে। প্রতি সপ্তাহে নতুন setting যোগ হয়, আর প্রতিবার policy বদলানো চলবে না।

কোন সমাধানটি শর্তগুলো পূরণ করে?

- A. Parameter-এর নাম `/app/dev/…` ও `/app/prod/…` রাখা, আর প্রতিটি role-কে শুধু নিজের path-এ allow করা
- B. সবার জন্য একটি path রাখা, আর code-এ environment যাচাই করা
- C. সব parameter একই KMS key দিয়ে encrypt করা
- D. প্রতিটি role-এর policy-তে প্রতিটি parameter-এর ARN লেখা

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Path-এর ওপর policy পরে যোগ হওয়া setting-ও ধরে। Code-এর যাচাই ভুল হতে পারে বা বাদ পড়তে পারে। সবার জন্য এক key environment আলাদা করে না, আর ARN-এর তালিকা প্রতিটি নতুন setting-এ বদলাতে হবে।

</details>

## Question 3

**Domain:** Troubleshooting and Optimization
**Topic:** Metric filters

একটি function JSON log লেখে এবং ভুল input নিজেই সামলায়, তাই Lambda-র `Errors` metric 0 থাকে। Developer `{ $.level = "ERROR" }`-এর জন্য একটি metric filter তৈরি করেন। গতকালের log-এ এমন অনেক line আছে, তবু metric কিছুই দেখায় না।

এর ব্যাখ্যা কী?

- A. Metric filter শুধু Lambda-র JSON log format-এ কাজ করে
- B. Function-এর `cloudwatch:PutMetricData` permission থাকতে হবে
- C. Metric filter শুধু সেই log event গোনে, যা filter তৈরির পরে আসে
- D. Log group-এ আগে retention period লাগবে

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Filter পেছনে তাকায় না, তাই metric-এ শুধু নতুন error দেখা যায়। গতকালের জন্য Logs Insights ব্যবহার করুন। বৈধ JSON হলে যেকোনো line মিলতে পারে, যেভাবেই লেখা হোক। Metric CloudWatch Logs নিজেই তৈরি করে, তাই function-এর কোনো permission লাগে না, আর retention-এর এতে কোনো প্রভাব নেই।

</details>

## Question 4

**Domain:** Development with AWS Services
**Topic:** Caching secrets

একটি function প্রতিটি invocation-এ একটি secret পড়ে। ব্যস্ত সময়ে latency ও Secrets Manager-এর খরচ দুটিই বাড়ে। Secret-টি মাসে একবার rotate হয়।

Developer-এর কী করা উচিত?

- A. Deployment-এর সময় secret-টি environment variable-এ কপি করা
- B. Execution environment-এ secret-টি কয়েক মিনিটের জন্য cache করা
- C. Function-এর timeout বাড়ানো
- D. Secret-টি `/tmp`-তে লেখা, আর কখনো আবার না পড়া

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Handler-এর বাইরের code দুই invocation-এর মাঝে মানটি ধরে রাখে, আর সময়সীমা নিশ্চিত করে যে rotate হওয়া secret ধরা পড়বে। Deployment-এর সময় করা কপি দেখা যায় এবং পুরোনো হয়ে যায়। বেশি timeout খরচ বা latency কোনোটিই বদলায় না। কখনো নতুন করে না পড়া কপি পরের rotation-এর পর কাজ করবে না।

</details>

## Question 5

**Domain:** Security
**Topic:** Masking log data

একটি log group-এ মাঝে মাঝে গ্রাহকদের email address আসে। Developer-দের log পড়া চালিয়ে যেতে হবে। আসল address দেখতে পারবেন শুধু security team-এর দুজন।

কোন দুটি পদক্ষেপ নেওয়া উচিত? (Select TWO.)

- A. Log group-টি customer managed key দিয়ে encrypt করা
- B. Email address ঢাকে এমন একটি data protection policy যোগ করা
- C. প্রতি রাতে log group মুছে ফেলা
- D. CloudTrail data event চালু করা
- E. শুধু ওই দুজনকে `logs:Unmask` দেওয়া

<details>
<summary>Answer</summary>

**Answer:** B, E

**Explanation:** Policy সবার জন্য address ঢেকে দেয়, আর permission-টি যাদের দরকার সেই অল্প কয়েকজনকে আসলটি দেখায়। Encryption রাখা data সুরক্ষিত করে, কিন্তু log group-এর পাঠকরা সাধারণ text-ই দেখে। Log মুছে ফেললে developer-রা তা আর পান না। CloudTrail API call লেখে, log বদলায় না।

</details>
