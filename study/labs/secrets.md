# Secrets and logging lab: from zero to advanced

**Domains:** Security, Troubleshooting and Optimization, Development with AWS Services

In this lab you inherit a small payment function with a key in its code. You move the key to safety one step at a time, replace it as if it had leaked, and then turn the function's logs into something that wakes you up when it matters and tells nobody a customer's email address. The code comes in **Python, Node.js and Rust**: choose the one you like.

```flow
**Levels 1 to 2:** a key in the code, and why an environment variable isn't a safe
**Levels 3 to 5:** Parameter Store, Secrets Manager, and a leaked key
**Levels 6 to 8:** logs that you can search, an alarm, and masked personal data
**Level 9:** all of it in one template
```

## Objectives

- [ ] Find a secret in a package, in Git history and in a function's configuration
- [ ] Keep settings in a Parameter Store hierarchy, and limit a role to one branch
- [ ] Read a key from Secrets Manager, and cache it
- [ ] React to a leaked key in the right order
- [ ] Write structured logs with a request ID, and search them by field
- [ ] Turn log lines into a metric and an alarm
- [ ] Mask personal data in CloudWatch Logs

## Level 0: Get ready

### What you need

- An AWS account that you use for learning, never one that runs real systems
- An IAM identity that may manage Lambda, IAM roles, Secrets Manager, Parameter Store, CloudWatch and logs, and read CloudTrail. Don't use the root user.
- AWS CLI version 2, `git`, `zip`, `unzip`, and a terminal running bash or zsh. On Windows, use WSL.
- For Level 9 only, the [AWS SAM CLI](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html)

> **Choose your language** with the tabs on any code block: Python, Node.js or Rust. The code changes, and the AWS commands stay the same. Stay with one language until the end.

::: python
Nothing else to install. The Lambda runtime already includes `boto3`, the AWS SDK for Python.
:::

::: node
Nothing else to install. The Lambda runtime already includes version 3 of the AWS SDK for JavaScript.
:::

::: rust
Install [Rust](https://www.rust-lang.org/tools/install) and [Cargo Lambda](https://www.cargo-lambda.info/guide/installation.html). Check both with `cargo lambda --version`.
:::

> **Cost:** a secret costs US$0.40 a month and is charged only while it exists, so a day costs about one US cent. Standard parameters have no additional charge. One alarm, one metric and a few log lines cost a few cents at most, and usually fall in the free tier. Data protection charges a small amount for each gigabyte that it scans.

### Step 0.1: Make a folder and a settings file

```bash
mkdir -p ~/dva-secrets-lab
cd ~/dva-secrets-lab
```

::: python
Save this as `lab.env`:

```bash
export AWS_REGION=ap-southeast-1
export AWS_PAGER=""
export ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
export RUNTIME=python3.13
```
:::

::: node
Save this as `lab.env`:

```bash
export AWS_REGION=ap-southeast-1
export AWS_PAGER=""
export ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
export RUNTIME=nodejs24.x
```
:::

::: rust
Save this as `lab.env`:

```bash
export AWS_REGION=ap-southeast-1
export AWS_PAGER=""
export ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
export RUNTIME=provided.al2023
```
:::

Load the settings:

```bash
source lab.env
```

Check which identity you are using:

```bash
aws sts get-caller-identity
```

If the ARN ends in `:root`, stop and switch to another identity.

> **Each time you open a new terminal**, run `cd ~/dva-secrets-lab` and then `source lab.env`.

- [ ] The command shows the account and identity you expected

## Level 1: The mistake

**Goal:** see how easily a key in the code gets out.

A payment provider gives you an API key. Each request must be signed with it, so that the provider knows who is asking. The first version of the function does that with a key in the source.

### Step 1.1: Write the function

::: python
Save this as `pay.py`:

```python
import hashlib
import hmac

API_KEY = "demo-key-1111-2222-3333"


def handler(event, context):
    text = f"{event['orderId']}:{event['amount']}"
    signature = hmac.new(API_KEY.encode(), text.encode(), hashlib.sha256).hexdigest()
    return {"orderId": event["orderId"], "signature": signature[:12]}
```

Save this as `build.sh`:

```bash
#!/bin/bash
set -e
rm -rf dist
mkdir dist
for file in *.py; do zip -q "dist/${file%.py}.zip" "$file"; done
```
:::

::: node
Save this as `pay.mjs`:

```javascript
import { createHmac } from "node:crypto";

const API_KEY = "demo-key-1111-2222-3333";

export const handler = async ({ orderId, amount }) => {
  const signature = createHmac("sha256", API_KEY).update(`${orderId}:${amount}`).digest("hex");
  return { orderId, signature: signature.slice(0, 12) };
};
```

Save this as `build.sh`:

```bash
#!/bin/bash
set -e
rm -rf dist
mkdir dist
for file in *.mjs; do zip -q "dist/${file%.mjs}.zip" "$file"; done
```
:::

::: rust
Save this as `Cargo.toml`:

```toml
[package]
name = "dva-secrets-lab"
version = "0.1.0"
edition = "2024"

[dependencies]
aws-config = "1"
aws-sdk-secretsmanager = "1"
aws-sdk-ssm = "1"
hmac = "0.12"
lambda_runtime = "1"
serde_json = "1"
sha2 = "0.10"
tokio = { version = "1", features = ["macros", "sync"] }
```

Save this as `src/bin/pay.rs`:

```rust
use hmac::{Hmac, Mac};
use lambda_runtime::{Error, LambdaEvent, run, service_fn};
use serde_json::{Value, json};
use sha2::Sha256;

const API_KEY: &str = "demo-key-1111-2222-3333";

async fn handler(event: LambdaEvent<Value>) -> Result<Value, Error> {
    let api_key = API_KEY;
    let order = event.payload["orderId"].as_str().ok_or("no orderId")?;
    let text = format!("{order}:{}", event.payload["amount"]);
    let mut mac = Hmac::<Sha256>::new_from_slice(api_key.as_bytes())?;
    mac.update(text.as_bytes());
    let signature = format!("{:x}", mac.finalize().into_bytes());
    Ok(json!({ "orderId": order, "signature": &signature[..12] }))
}

#[tokio::main]
async fn main() -> Result<(), Error> {
    run(service_fn(handler)).await
}
```

Save this as `build.sh`:

```bash
#!/bin/bash
set -e
cargo lambda build --release --arm64 --output-format zip
rm -rf dist
mkdir dist
for file in src/bin/*.rs; do
  name=$(basename "$file" .rs)
  cp "target/lambda/$name/bootstrap.zip" "dist/$name.zip"
done
```

The first build takes a few minutes, and later ones are quick. Cargo may warn that some dependencies aren't used yet. Level 4 uses them.
:::

The function returns only the first 12 characters of the signature. That is enough to see whether the key has changed, and it gives nothing away.

### Step 1.2: Create it

These three scripts save typing in every level. The first creates a function and its role, the second updates the code and, if you give them, the environment variables. The third calls the function.

Save this as `create-function.sh`:

```bash
#!/bin/bash
file=${1//-/_}
aws iam create-role --role-name "dva-lab-$1-role" --query Role.Arn \
  --assume-role-policy-document file://lambda-trust.json
aws iam attach-role-policy --role-name "dva-lab-$1-role" \
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
sleep 10
aws lambda create-function --function-name "dva-lab-$1" --query FunctionName \
  --runtime "$RUNTIME" --architectures arm64 --handler "$file.handler" \
  --role "arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-$1-role" \
  --zip-file "fileb://dist/$file.zip" --timeout 30 --memory-size 256 \
  --environment "Variables={$2}"
aws lambda wait function-active-v2 --function-name "dva-lab-$1"
```

Save this as `update-function.sh`:

```bash
#!/bin/bash
file=${1//-/_}
aws lambda update-function-code --function-name "dva-lab-$1" \
  --zip-file "fileb://dist/$file.zip" --query LastUpdateStatus
aws lambda wait function-updated-v2 --function-name "dva-lab-$1"
[ -z "$2" ] && exit
aws lambda update-function-configuration --function-name "dva-lab-$1" \
  --environment "Variables={$2}" --query LastUpdateStatus
aws lambda wait function-updated-v2 --function-name "dva-lab-$1"
```

Save this as `call.sh`:

```bash
#!/bin/bash
aws lambda invoke --function-name "dva-lab-$1" --payload "$2" \
  --cli-binary-format raw-in-base64-out reply.json > /dev/null && cat reply.json && echo
```

```bash
cat > lambda-trust.json <<EOF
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
```

Package the code:

```bash
chmod +x build.sh create-function.sh update-function.sh call.sh
./build.sh
```

Create the function:

```bash
./create-function.sh pay "STAGE=dev"
```

Call it:

```bash
./call.sh pay '{"orderId": "42", "amount": 40}'
```

### Step 1.3: Find the key again

Anybody who can download the package has the key:

```bash
unzip -p dist/pay.zip | grep -a -o "demo-key-[0-9-]*" | sort -u
```

A compiled program doesn't hide it either. The same command finds it in a Rust binary.

Now do what most people do first: delete the line and commit again. This happens in a separate small repository:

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

The key is gone from the file, and still in both commits. Everyone who cloned the repository has it.

- [ ] You found the key in the package and in the history
- [ ] You can say why "delete the line" isn't enough

> **For the exam:** a key that was committed counts as leaked. **Revoke or rotate it first**, and clean up the code afterwards.

## Level 2: An environment variable isn't a safe

**Goal:** see who can read a function's configuration.

::: python
```bash
perl -pi -e 's|^API_KEY = .*|import os\n\nAPI_KEY = os.environ["API_KEY"]|' pay.py
```
:::

::: node
```bash
perl -pi -e 's|^const API_KEY = .*|const { API_KEY } = process.env;|' pay.mjs
```
:::

::: rust
```bash
perl -ni -e 'print unless /^const API_KEY/' src/bin/pay.rs
perl -pi -e 's|= API_KEY;|= std::env::var("API_KEY")?;|' src/bin/pay.rs
```
:::

Package the code:

```bash
./build.sh
```

Update the function, and give it the key as a variable:

```bash
./update-function.sh pay "API_KEY=demo-key-1111-2222-3333"
```

Call it:

```bash
./call.sh pay '{"orderId": "42", "amount": 40}'
```

Look for the key in the package:

```bash
unzip -p dist/pay.zip | grep -a -c "demo-key"
```

Look at the function's configuration:

```bash
aws lambda get-function-configuration --function-name dva-lab-pay \
  --query Environment.Variables
```

The package is clean: `grep` counts 0. But the last command prints the key. Lambda encrypts environment variables **at rest**, and decrypts them for everyone who may call `GetFunctionConfiguration`. Many read-only roles may do that. With a **customer managed key**, they would need access to that key too.

Environment variables are fine for names and addresses. For a secret, store only **where to find it**.

- [ ] The signature is the same as before, because the key is the same
- [ ] You read the key without being the function

## Level 3: Settings in Parameter Store

**Goal:** keep settings outside the code, one branch for each environment.

Create four settings for `dev` and four for `prod`:

```bash
for stage in dev prod; do
  aws ssm put-parameter --name "/dva-lab/pay/$stage/currency" --type String \
    --value AUD --query Version
  aws ssm put-parameter --name "/dva-lab/pay/$stage/max-amount" --type String \
    --value 500 --query Version
  aws ssm put-parameter --name "/dva-lab/pay/$stage/debug" --type String \
    --value off --query Version
  aws ssm put-parameter --name "/dva-lab/pay/$stage/support-code" --type SecureString \
    --value "code-for-$stage" --query Version
done
```

Read the `dev` branch:

```bash
aws ssm get-parameters-by-path --path /dva-lab/pay/dev \
  --query "Parameters[].[Name, Type, Value]" --output text
```

Read its encrypted value, decrypted:

```bash
aws ssm get-parameters-by-path --path /dva-lab/pay/dev --with-decryption \
  --query "Parameters[?Type=='SecureString'].Value" --output text
```

- The names form a **hierarchy**. One request reads a whole branch.
- A `SecureString` is stored encrypted, and comes back encrypted unless you ask with `--with-decryption`. Here it uses the AWS managed key `aws/ssm`.
- `GetParametersByPath` returns **at most 10** parameters for each request, and a `NextToken` if there are more. The CLI follows it by itself, and the code in Level 4 uses a **paginator**. It reads one level, unless you add `--recursive`.

| | Parameter Store, standard | Parameter Store, advanced | Secrets Manager |
| --- | --- | --- | --- |
| Largest value | 4 KB | 8 KB | 64 KB |
| Additional charge | None | For each parameter | For each secret and request |
| Automatic rotation | No | No | Yes |
| Good for | Settings | Large settings, expiry dates | Passwords and keys that change |

- [ ] You saw the same parameter with and without decryption

## Level 4: The key in Secrets Manager

**Goal:** the function reads its settings and its key at run time, and nothing else.

### Step 4.1: Store the key

```bash
SECRET_ARN=$(aws secretsmanager create-secret --name dva-lab/payment \
  --secret-string '{"apiKey": "demo-key-1111-2222-3333"}' --query ARN --output text)
echo "export SECRET_ARN=$SECRET_ARN" >> lab.env
source lab.env
```

In real life, don't type a secret into a command, because your shell remembers it. Put it in a file with `--secret-string file://…` and delete the file, or paste it in the console.

### Step 4.2: Write the real function

This version reads both, remembers them for a while, checks its input and writes structured logs. Levels 5 to 8 use all of that.

::: python
Save this as `pay.py`:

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


def handler(event, context):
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
Save this as `pay.mjs`:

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

`console.log` puts the time and the request ID in front of each line, and then the line is no longer JSON. `process.stdout.write` leaves it alone. The other way is Lambda's JSON log format, which wraps your object in one of its own.
:::

::: rust
Save this as `src/bin/pay.rs`:

```rust
use std::collections::HashMap;
use std::env;
use std::time::{Duration, Instant};

use aws_config::BehaviorVersion;
use aws_sdk_ssm::error::DisplayErrorContext;
use hmac::{Hmac, Mac};
use lambda_runtime::{Error, LambdaEvent, run, service_fn};
use serde_json::{Value, json};
use sha2::Sha256;
use tokio::sync::Mutex;

#[derive(Clone)]
struct Config {
    settings: HashMap<String, String>,
    key: String,
    until: Instant,
}

struct App {
    ssm: aws_sdk_ssm::Client,
    secrets: aws_sdk_secretsmanager::Client,
    cache: Mutex<Option<Config>>,
}

/// SDK errors print only "service error" unless you ask for the details.
fn details(error: impl std::error::Error) -> String {
    DisplayErrorContext(error).to_string()
}

impl App {
    async fn load(&self) -> Result<Config, Error> {
        let mut cache = self.cache.lock().await;
        if let Some(config) = cache.as_ref().filter(|config| Instant::now() < config.until) {
            return Ok(config.clone());
        }
        let path = env::var("SETTINGS_PATH")?;
        let request = self.ssm.get_parameters_by_path().path(path).with_decryption(true);
        let mut settings = HashMap::new();
        let mut pages = request.into_paginator().send();
        while let Some(page) = pages.next().await {
            for parameter in page.map_err(details)?.parameters() {
                let name = parameter.name().and_then(|name| name.rsplit('/').next());
                if let (Some(name), Some(value)) = (name, parameter.value()) {
                    settings.insert(name.to_string(), value.to_string());
                }
            }
        }
        let request = self.secrets.get_secret_value().secret_id(env::var("SECRET_ID")?);
        let reply = request.send().await.map_err(details)?;
        let secret: Value = serde_json::from_str(reply.secret_string().ok_or("no secret")?)?;
        let config = Config {
            settings,
            key: secret["apiKey"].as_str().ok_or("no apiKey")?.to_string(),
            until: Instant::now() + Duration::from_secs(env::var("CACHE_SECONDS")?.parse()?),
        };
        *cache = Some(config.clone());
        Ok(config)
    }

    async fn handler(&self, event: LambdaEvent<Value>) -> Result<Value, Error> {
        let (event, context) = event.into_parts();
        let id = context.request_id;
        let Config { settings, key, .. } = self.load().await?;
        let setting = |name: &str| settings.get(name).ok_or(format!("no setting {name}"));
        if setting("debug")? == "on" {
            println!("{}", json!({ "level": "DEBUG", "requestId": id, "event": event }));
        }
        let order = event["orderId"].as_str().unwrap_or_default();
        let amount = event["amount"].as_i64().unwrap_or_default();
        let digits = order.bytes().all(|byte| byte.is_ascii_digit());
        let problem = if !digits || !(1..=10).contains(&order.len()) {
            Some("InvalidOrderId")
        } else if !(1..=setting("max-amount")?.parse()?).contains(&amount) {
            Some("InvalidAmount")
        } else {
            None
        };
        if let Some(problem) = problem {
            println!("{}", json!({ "level": "ERROR", "requestId": id, "action": "pay", "error": problem }));
            return Ok(json!({ "problem": problem, "requestId": id }));
        }
        let mut mac = Hmac::<Sha256>::new_from_slice(key.as_bytes())?;
        mac.update(format!("{order}:{amount}").as_bytes());
        let signature = format!("{:x}", mac.finalize().into_bytes());
        println!("{}", json!({ "level": "INFO", "requestId": id, "action": "pay", "orderId": order }));
        Ok(json!({ "orderId": order, "currency": setting("currency")?, "signature": &signature[..12] }))
    }
}

#[tokio::main]
async fn main() -> Result<(), Error> {
    let config = aws_config::load_defaults(BehaviorVersion::latest()).await;
    let app = App {
        ssm: aws_sdk_ssm::Client::new(&config),
        secrets: aws_sdk_secretsmanager::Client::new(&config),
        cache: Mutex::new(None),
    };
    run(service_fn(|event| app.handler(event))).await
}
```
:::

### Step 4.3: Deploy it, and read the error

Keep the function's settings in `lab.env`:

```bash
echo 'export SETTINGS="SETTINGS_PATH=/dva-lab/pay/dev,SECRET_ID=dva-lab/payment,CACHE_SECONDS=5"' >> lab.env
source lab.env
```

Package the code:

```bash
./build.sh
```

Update the function:

```bash
./update-function.sh pay "$SETTINGS"
```

Call it:

```bash
./call.sh pay '{"orderId": "42", "amount": 40}'
```

The call fails with `AccessDeniedException`. The role may write logs, and nothing else. That's the best place to start: add exactly what the message asks for.

Write a policy for these settings and this secret only:

```bash
cat > pay-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "ssm:GetParametersByPath",
      "Resource": [
        "arn:aws:ssm:${AWS_REGION}:${ACCOUNT_ID}:parameter/dva-lab/pay/dev",
        "arn:aws:ssm:${AWS_REGION}:${ACCOUNT_ID}:parameter/dva-lab/pay/dev/*"
      ]
    },
    {
      "Effect": "Allow",
      "Action": "secretsmanager:GetSecretValue",
      "Resource": "${SECRET_ARN}"
    }
  ]
}
EOF
```

Attach it to the role, and give IAM a few seconds to apply it:

```bash
aws iam put-role-policy --role-name dva-lab-pay-role \
  --policy-name read-settings --policy-document file://pay-policy.json
sleep 15
```

Call the function again:

```bash
./call.sh pay '{"orderId": "42", "amount": 40}'
```

The signature is the same as in Level 1, so it's the same key. Now it's in neither the package nor the configuration.

You didn't need `kms:Decrypt`, because both services use their AWS managed keys here. With a **customer managed key**, the role needs it too.

### Step 4.4: Try the other environment

Point the function at `prod`:

```bash
./update-function.sh pay "SETTINGS_PATH=/dva-lab/pay/prod,SECRET_ID=dva-lab/payment,CACHE_SECONDS=5"
```

Call it:

```bash
./call.sh pay '{"orderId": "42", "amount": 40}'
```

Go back to `dev`:

```bash
./update-function.sh pay "$SETTINGS"
```

`AccessDeniedException` again: this role belongs to `dev`. A wrong setting can't reach production's values.

- [ ] The function works, and `get-function-configuration` shows only names
- [ ] The `dev` role can't read the `prod` branch

> **For the exam:** "limit each environment to its own parameters" means a hierarchy, and an IAM policy with the path in `Resource`.

## Level 5: The key has leaked

**Goal:** replace the key without a new release, and look for misuse.

```flow
**Replace** the key, so that the old one is useless
**Look** in CloudTrail for calls that you can't explain
**Clean up** the code and the history
**Prevent** the next one, with secret scanning before each commit
```

At a real provider, you create a new key first and store it. Then you revoke the old one. Here the provider is only imaginary:

Call the function, and note the signature:

```bash
./call.sh pay '{"orderId": "42", "amount": 40}'
```

Store the new key, and wait until the cache is old:

```bash
aws secretsmanager put-secret-value --secret-id dva-lab/payment \
  --secret-string '{"apiKey": "demo-key-7777-8888-9999"}' --query VersionStages
sleep 6
```

Call the function again:

```bash
./call.sh pay '{"orderId": "42", "amount": 40}'
```

The signature changed, without a deployment. For up to `CACHE_SECONDS` after a change, a running function may still use the old key. So a provider that accepts both keys for a few minutes makes this step painless. Five seconds is only for the lab, and five minutes is usual.

Now see who read the secret:

```bash
aws cloudtrail lookup-events \
  --lookup-attributes AttributeKey=EventName,AttributeValue=GetSecretValue \
  --max-items 5 --query "Events[].[EventName, Username]"
```

You should see `dva-lab-pay`, the name of the function's session. New events take some minutes to appear, so repeat the command later if the list is empty.

`GetSecretValue` is a **management event**. CloudTrail records it without any set-up, and shows it for 90 days. Reading an object in S3 is a **data event**. Those are off until you turn them on in a trail.

- [ ] The signature changed after the new key
- [ ] You found the function's name in CloudTrail

## Level 6: Logs that you can search

**Goal:** find one request among thousands.

Send a good order:

```bash
./call.sh pay '{"orderId": "43", "amount": 25}'
```

Send one with a wrong order ID:

```bash
./call.sh pay '{"orderId": "abc", "amount": 25}'
```

Send one with an amount that is too high:

```bash
./call.sh pay '{"orderId": "44", "amount": 9000}'
```

Find all errors:

```bash
aws logs filter-log-events --log-group-name /aws/lambda/dva-lab-pay \
  --filter-pattern '{ $.level = "ERROR" }' --query "events[].message" --output text
```

Find everything about order 43:

```bash
aws logs filter-log-events --log-group-name /aws/lambda/dva-lab-pay \
  --filter-pattern '{ $.orderId = "43" }' --query "events[].message" --output text
```

Each line is one JSON object, so you search by **field** and not by words. The caller of a failed request got a `requestId`. Take it from the answer and save it. This prints nothing:

```bash
REQUEST_ID=$(cut -d'"' -f8 reply.json)
```

Find all lines of that request:

```bash
aws logs filter-log-events --log-group-name /aws/lambda/dva-lab-pay \
  --filter-pattern "\"$REQUEST_ID\"" --query "events[].message" --output text
```

What does the client learn? That the amount was invalid, and a number to give to support. What does it not learn? Your settings, a stack trace, or the name of a table.

For more than a quick look, use **CloudWatch Logs Insights** in the console. Choose the log group, and run this query:

```text
fields @timestamp, action, error, requestId
| filter level = "ERROR"
| stats count() by error
```

Finally, decide how long to keep all this. A log group keeps everything **forever**, unless you say otherwise:

```bash
aws logs put-retention-policy --log-group-name /aws/lambda/dva-lab-pay \
  --retention-in-days 7
```

Check it:

```bash
aws logs describe-log-groups --log-group-name-prefix /aws/lambda/dva-lab-pay \
  --query "logGroups[].retentionInDays"
```

- [ ] You found one request by its ID
- [ ] Neither key is in the log: search for `"demo-key"` and see

```bash
aws logs filter-log-events --log-group-name /aws/lambda/dva-lab-pay \
  --filter-pattern '"demo-key"' --query "length(events)"
```

## Level 7: Let the log call you

**Goal:** an alarm when errors appear, without any code.

A **metric filter** counts matching lines, and an alarm watches the count:

Create the metric filter:

```bash
aws logs put-metric-filter --log-group-name /aws/lambda/dva-lab-pay \
  --filter-name dva-lab-pay-errors --filter-pattern '{ $.level = "ERROR" }' \
  --metric-transformations \
  metricName=PayErrors,metricNamespace=DvaLab,metricValue=1,defaultValue=0
```

Create the alarm:

```bash
aws cloudwatch put-metric-alarm --alarm-name dva-lab-pay-errors \
  --namespace DvaLab --metric-name PayErrors --statistic Sum --period 60 \
  --evaluation-periods 1 --threshold 0 --comparison-operator GreaterThanThreshold \
  --treat-missing-data notBreaching
```

Look at its state:

```bash
aws cloudwatch describe-alarms --alarm-names dva-lab-pay-errors \
  --query "MetricAlarms[].StateValue" --output text
```

Cause an error:

```bash
./call.sh pay '{"orderId": "45", "amount": -1}'
```

Wait two minutes, then look again:

```bash
sleep 120
aws cloudwatch describe-alarms --alarm-names dva-lab-pay-errors \
  --query "MetricAlarms[].StateValue" --output text
```

- The two errors from Level 6 don't count. A metric filter sees only lines that arrive **after** you created it.
- The state becomes `ALARM` after the new error. If it doesn't, wait another minute. A minute without errors brings it back to `OK`.
- To get a message, add `--alarm-actions` with the ARN of an SNS topic.

Notice that Lambda's own `Errors` metric stays at 0. The function handled the bad input and returned normally. Only your log knew about it.

- [ ] The alarm changed to `ALARM`

> **For the exam:** "alert on a pattern in the logs with the least effort" means a metric filter and an alarm. To **process** every matching line in near real time, use a subscription filter.

## Level 8: Personal data

**Goal:** a safety net for the day when somebody logs too much.

Something is wrong in `dev`, and a colleague turns on `debug`. The function now logs the whole event:

Turn on `debug`, and wait until the function notices:

```bash
aws ssm put-parameter --name /dva-lab/pay/dev/debug --type String \
  --value on --overwrite --query Version
sleep 6
```

Send an order with an email address:

```bash
./call.sh pay '{"orderId": "46", "amount": 30, "email": "ana@example.com"}'
```

Read the debug lines:

```bash
aws logs filter-log-events --log-group-name /aws/lambda/dva-lab-pay \
  --filter-pattern '{ $.level = "DEBUG" }' --query "events[].message" --output text
```

Ana's address is in the log, for everybody who may read it. Add a **data protection policy**:

Write the policy:

```bash
cat > mask.json <<EOF
{
  "Name": "dva-lab-mask",
  "Version": "2021-06-01",
  "Statement": [
    {
      "Sid": "audit",
      "DataIdentifier": ["arn:aws:dataprotection::aws:data-identifier/EmailAddress"],
      "Operation": { "Audit": { "FindingsDestination": {} } }
    },
    {
      "Sid": "mask",
      "DataIdentifier": ["arn:aws:dataprotection::aws:data-identifier/EmailAddress"],
      "Operation": { "Deidentify": { "MaskConfig": {} } }
    }
  ]
}
EOF
```

Apply it to the log group:

```bash
aws logs put-data-protection-policy --log-group-identifier /aws/lambda/dva-lab-pay \
  --policy-document file://mask.json --query logGroupIdentifier
sleep 5
```

Send another order with an address:

```bash
./call.sh pay '{"orderId": "47", "amount": 30, "email": "ben@example.com"}'
```

Read the debug lines again:

```bash
aws logs filter-log-events --log-group-name /aws/lambda/dva-lab-pay \
  --filter-pattern '{ $.level = "DEBUG" }' --query "events[].message" --output text
```

Read them unmasked, which needs a special permission:

```bash
aws logs filter-log-events --log-group-name /aws/lambda/dva-lab-pay --unmask \
  --filter-pattern '{ $.level = "DEBUG" }' --query "events[].message" --output text
```

- Ben's address is masked with asterisks. Ana's isn't, because the policy works only on lines that arrive **after** it.
- With `--unmask`, you see the original. That needs the permission **`logs:Unmask`**. Give it to very few people.
- The policy looks for patterns that it knows. It won't recognise your own customer numbers, unless you add a custom identifier.

Masking is the net, not the plan. Turn `debug` off, and log identifiers only:

```bash
aws ssm put-parameter --name /dva-lab/pay/dev/debug --type String \
  --value off --overwrite --query Version
```

- [ ] One address is masked, and you can say why the other isn't
- [ ] You know which permission shows the original

## Level 9: Rebuild it with AWS SAM

**Goal:** describe the settings, the secret, the log group and the alarm in one file.

Save this as `template.yaml`:

```yaml
AWSTemplateFormatVersion: "2010-09-09"
Transform: AWS::Serverless-2016-10-31
Description: DVA lab - secrets and logging

Parameters:
  Runtime:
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
      CodeUri: dist/pay.zip
      Handler: pay.handler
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

Check the template for mistakes:

```bash
source lab.env
sam validate --lint --region "$AWS_REGION"
```

Deploy the stack:

```bash
sam deploy --stack-name dva-lab-secrets --region "$AWS_REGION" --resolve-s3 \
  --capabilities CAPABILITY_IAM --no-confirm-changeset \
  --parameter-overrides "Runtime=$RUNTIME"
```

- The template holds **no key**. It creates a secret with a random value, and you put the provider's key in afterwards, by hand or from your password manager.
- The log group is part of the stack. So its retention and masking exist **before** the first line is written, and it disappears with the stack.
- If another resource needs the value of a secret, such as a database, use a **dynamic reference**: `{{resolve:secretsmanager:NAME:SecretString:password}}`. The template then contains only the reference. Don't use one to fill a Lambda environment variable, because the value would be visible there, as in Level 2.

- [ ] The template passes validation, and the stack is created
- [ ] You can show that no key is in the template

## When something goes wrong

| What you see | Likely cause | What to do |
| --- | --- | --- |
| `AccessDeniedException` for `ssm:GetParametersByPath` | The path in the policy doesn't match | Compare `SETTINGS_PATH` with the ARN in the policy |
| `AccessDeniedException` that names `kms:Decrypt` | The value uses a customer managed key | Allow `kms:Decrypt` on that key |
| A setting is missing, although it exists | More than 10 parameters, or a deeper level | Use a paginator, or add `--recursive` |
| A `SecureString` looks like random text | It wasn't decrypted | Ask with `WithDecryption` |
| The function uses the old key | It is cached | Wait for the cache to expire, or fetch again when the provider refuses the key |
| `{ $.level = "ERROR" }` finds nothing | The line isn't pure JSON | Look for text in front of the object |
| The metric stays empty | The filter is newer than the lines | Cause a new error, and wait a few minutes |
| Lambda's `Errors` metric is 0, but requests fail | Your code handles the error and returns | Count them with a metric filter |
| An address isn't masked | The line is older than the policy, or the pattern is unknown | Add a custom identifier, and stop logging it |
| `ResourceExistsException` when you create the secret again | It is waiting for deletion | Restore it, or delete it with `--force-delete-without-recovery` |

## Clean up

Run this from the `~/dva-secrets-lab` folder. It deletes only what the lab created. If you skipped a level, ignore the "not found" messages for it.

```bash
source lab.env
sam delete --stack-name dva-lab-secrets --region "$AWS_REGION" --no-prompts
aws cloudwatch delete-alarms --alarm-names dva-lab-pay-errors
aws lambda delete-function --function-name dva-lab-pay
aws logs delete-log-group --log-group-name /aws/lambda/dva-lab-pay
aws iam delete-role-policy --role-name dva-lab-pay-role --policy-name read-settings
aws iam detach-role-policy --role-name dva-lab-pay-role \
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
aws iam delete-role --role-name dva-lab-pay-role
aws secretsmanager delete-secret --secret-id dva-lab/payment \
  --force-delete-without-recovery --query Name
for stage in dev prod; do
  aws ssm delete-parameters --query DeletedParameters --output text \
    --names "/dva-lab/pay/$stage/currency" "/dva-lab/pay/$stage/max-amount" \
    "/dva-lab/pay/$stage/debug" "/dva-lab/pay/$stage/support-code"
done
```

The metric filter and the masking policy go with the log group. Old metric data disappears by itself, and costs nothing.

```bash
aws ssm get-parameters-by-path --path /dva-lab --recursive --query "Parameters[].Name"
aws secretsmanager list-secrets --query "SecretList[?starts_with(Name, 'dva-lab')].Name"
aws lambda list-functions \
  --query "Functions[?starts_with(FunctionName, 'dva-lab')].FunctionName"
aws iam list-roles --query "Roles[?starts_with(RoleName, 'dva-lab')].RoleName"
rm -rf leak-demo lab.env reply.json
```

All four should come back empty, unless you still have resources from another lab. SAM keeps its own bucket for deployments, called `aws-sam-cli-managed-default…`. Leave it if you use SAM elsewhere.

- [ ] No lab parameters, secrets, functions or roles are left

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
