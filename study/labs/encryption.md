# Encryption and secrets lab: from zero to advanced

**Domains:** Security, Development with AWS Services, Troubleshooting and Optimization

In this lab you protect customer data with a key that never leaves AWS. You encrypt a phone number, then a large file, and decide exactly who may open them. After that your own code encrypts single fields, and a password changes itself every month without anybody seeing it. The code comes in **Python, Node.js and Rust**: choose the one you like.

```flow
**Levels 1 to 3:** a key, a label for each secret, and large files
**Levels 4 to 6:** who may use the key, S3, rotation and disabling
**Levels 7 to 8:** encryption in your code, and passwords that rotate
**Level 9:** all of it in one template
```

## Objectives

- [ ] Create a customer managed key, and encrypt and decrypt small data
- [ ] Use an encryption context
- [ ] Explain envelope encryption, and do it by hand once
- [ ] Combine key policies, IAM policies and grants
- [ ] Read an `AccessDenied` that comes from KMS and not from S3
- [ ] Encrypt a field in code
- [ ] Cache a secret, and rotate it with a Lambda function
- [ ] Choose between Secrets Manager and Parameter Store

## Level 0: Get ready

### What you need

- An AWS account that you use for learning, never one that runs real systems
- An IAM identity that may manage KMS, S3, Lambda, Secrets Manager, Parameter Store, IAM roles and logs. Don't use the root user.
- AWS CLI version 2, `zip`, `openssl`, and a terminal running bash or zsh. On Windows, use WSL.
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

> **Cost:** a customer managed key costs US$1 a month and a secret US$0.40 a month, both charged only for the time that they exist. If you clean up on the same day, that is a few cents. A key that is waiting for deletion costs nothing. The requests in this lab fit in the free tier or cost less than a cent.

### Step 0.1: Make a folder and a settings file

```bash
mkdir -p ~/dva-encryption-lab
cd ~/dva-encryption-lab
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

Choose a name for the bucket, and load the settings:

```bash
echo "export BUCKET=dva-lab-sealed-$(openssl rand -hex 5)" >> lab.env
source lab.env
```

Check which identity you are using:

```bash
aws sts get-caller-identity
```

If the ARN ends in `:root`, stop and switch to another identity.

> **Each time you open a new terminal**, run `cd ~/dva-encryption-lab` and then `source lab.env`.

- [ ] The command shows the account and identity you expected

## Level 1: Your first key

**Goal:** encrypt a phone number with a key that you can never see.

### Step 1.1: Create the key and its alias

Create the key, and keep its ARN in `lab.env`:

```bash
KEY_ARN=$(aws kms create-key --description "DVA lab key" \
  --query KeyMetadata.Arn --output text)
echo "export KEY_ARN=$KEY_ARN" >> lab.env
```

Give it an alias:

```bash
aws kms create-alias --alias-name alias/dva-lab-key --target-key-id "$KEY_ARN"
```

Look at the key's settings:

```bash
source lab.env
aws kms describe-key --key-id alias/dva-lab-key \
  --query "KeyMetadata.[KeyManager, KeySpec, KeyUsage, KeyState]" --output text
```

This is a **customer managed key**: you decide its policy, its rotation and its end. The **alias** is a friendly name. Your code can keep using it, even if you put another key behind it.

### Step 1.2: Encrypt and decrypt

Encrypt a phone number:

```bash
echo "0491 570 006" > phone.txt
aws kms encrypt --key-id alias/dva-lab-key --plaintext fileb://phone.txt \
  --query CiphertextBlob --output text | openssl base64 -d -A > phone.sealed
```

Look at the ciphertext:

```bash
openssl base64 -in phone.sealed
```

Decrypt it:

```bash
aws kms decrypt --ciphertext-blob fileb://phone.sealed \
  --query Plaintext --output text | openssl base64 -d -A
```

You didn't name a key when decrypting. The ciphertext of a symmetric key contains the key's ID. The key itself never left KMS: you sent the data to the key, not the key to the data.

### Step 1.3: Find the limit

Make a file of 5,000 bytes:

```bash
head -c 5000 /dev/zero > big.txt
```

Try to encrypt it:

```bash
aws kms encrypt --key-id alias/dva-lab-key --plaintext fileb://big.txt \
  --query KeyId
```

This fails, because `Encrypt` accepts at most **4,096 bytes**. Level 3 shows the way around it.

- [ ] You got the phone number back
- [ ] You know why `decrypt` didn't need the key's name

> **For the exam:** an AWS **managed** key, such as `aws/s3`, has no monthly fee, but you can't change its policy or use it from another account. If a question needs either, choose a customer managed key.

## Level 2: Put a label on it

**Goal:** make sure that Ana's data can't be passed off as Ben's.

An **encryption context** is a set of names and values that you give when encrypting. KMS binds it to the ciphertext, and decrypting works only with exactly the same context.

Encrypt the number for Ana:

```bash
aws kms encrypt --key-id alias/dva-lab-key --plaintext fileb://phone.txt \
  --encryption-context customer=ana \
  --query CiphertextBlob --output text | openssl base64 -d -A > ana.sealed
```

Encrypt it for Ben:

```bash
aws kms encrypt --key-id alias/dva-lab-key --plaintext fileb://phone.txt \
  --encryption-context customer=ben \
  --query CiphertextBlob --output text | openssl base64 -d -A > ben.sealed
```

Decrypt Ana's data with her name:

```bash
aws kms decrypt --ciphertext-blob fileb://ana.sealed \
  --encryption-context customer=ana --query Plaintext --output text | openssl base64 -d -A
```

Try to decrypt it with Ben's name:

```bash
aws kms decrypt --ciphertext-blob fileb://ana.sealed \
  --encryption-context customer=ben --query Plaintext
```

The last command fails with `InvalidCiphertextException`. If somebody copies Ana's ciphertext into Ben's record, your code notices it.

The context **isn't secret**. It is written to CloudTrail in plain text, which makes the log useful: you can see for which customer a key was used. Never put sensitive data in it.

- [ ] The right context works, and a wrong one doesn't

## Level 3: Large files

**Goal:** encrypt a file of any size with envelope encryption.

KMS creates a **data key** for you, and returns it twice: in plain text and encrypted. You encrypt the file on your own computer with the first, throw it away, and keep the second next to the file.

```flow
`GenerateDataKey` returns the data key **in plain text and encrypted**
Encrypt the file locally, then forget the plain text key
Store the encrypted file **with the encrypted data key**
To read it, send only the encrypted data key to `Decrypt`
```

Save this as `seal-file.sh`:

```bash
#!/bin/bash
umask 077
keys=$(aws kms generate-data-key --key-id alias/dva-lab-key --key-spec AES_256 \
  --encryption-context "file=$1" --query "[Plaintext, CiphertextBlob]" --output text) || exit 1
read -r plain sealed <<< "$keys"
hex=$(echo "$plain" | openssl base64 -d -A | od -An -v -tx1 | tr -d ' \n')
openssl rand -hex 16 > "$1.iv"
openssl enc -aes-256-cbc -K "$hex" -iv "$(cat "$1.iv")" -in "$1" -out "$1.sealed"
echo "$sealed" | openssl base64 -d -A > "$1.key"
echo "sealed: $1"
```

Save this as `open-file.sh`:

```bash
#!/bin/bash
plain=$(aws kms decrypt --ciphertext-blob "fileb://$1.key" \
  --encryption-context "file=$1" --query Plaintext --output text) || exit 1
hex=$(echo "$plain" | openssl base64 -d -A | od -An -v -tx1 | tr -d ' \n')
openssl enc -d -aes-256-cbc -K "$hex" -iv "$(cat "$1.iv")" -in "$1.sealed"
```

Allow the scripts to run, and make a large file:

```bash
chmod +x seal-file.sh open-file.sh
yes "customer record" | head -n 100000 > records.txt
```

Encrypt it:

```bash
./seal-file.sh records.txt
```

Compare the sizes:

```bash
ls -l records.txt records.txt.sealed records.txt.key
```

Decrypt it, and compare the result with the original:

```bash
./open-file.sh records.txt | cmp - records.txt && echo identical
```

The file has more than 1 MB, but KMS saw only the small key. This is faster, and there is no size limit. S3, EBS and other services work in the same way.

> **In real code**, use the **AWS Encryption SDK**. It does these steps for you, stores the key inside the encrypted file, and notices if somebody changed the data. Our script can't notice that, and a key in a command can be seen by other programs on the computer.

- [ ] The opened file is identical
- [ ] You can explain why the encrypted data key may lie next to the file

> **For the exam:** "encrypt a large file with KMS" means `GenerateDataKey`, encrypt locally, and store the encrypted data key. `GenerateDataKeyWithoutPlaintext` is for a key that you will only use later.

## Level 4: Who may use the key?

**Goal:** let a role open Ana's data only.

### Step 4.1: A role without permissions

Write the trust policy:

```bash
cat > trust.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": { "AWS": "arn:aws:iam::${ACCOUNT_ID}:root" },
      "Action": "sts:AssumeRole"
    }
  ]
}
EOF
```

Create the role:

```bash
aws iam create-role --role-name dva-lab-key-user \
  --assume-role-policy-document file://trust.json --query Role.Arn
```

Read the key's own policy:

```bash
aws kms get-key-policy --key-id "$KEY_ARN" --policy-name default \
  --query Policy --output text
```

Every key has a **key policy**. This one is the default. It names the account (`:root`) and allows `kms:*`. That doesn't let everybody in: it means that **IAM policies in this account may decide**. Without this statement, no IAM policy could give access, not even an administrator's.

### Step 4.2: Try, then allow

Save this as `as-user.sh`. It runs one command with the role's temporary credentials:

```bash
#!/bin/bash
keys=$(aws sts assume-role --role-arn "arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-key-user" \
  --role-session-name lab --output text \
  --query "Credentials.[AccessKeyId, SecretAccessKey, SessionToken]") || exit 1
read -r AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY AWS_SESSION_TOKEN <<< "$keys"
export AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY AWS_SESSION_TOKEN
unset AWS_PROFILE
"$@"
```

Save this as `open.sh`:

```bash
#!/bin/bash
aws kms decrypt --ciphertext-blob "fileb://$1.sealed" \
  --encryption-context "customer=$1" --query Plaintext --output text | openssl base64 -d -A
```

Try to open Ana's data as the role:

```bash
chmod +x as-user.sh open.sh
sleep 10
./as-user.sh ./open.sh ana
```

Write a policy that allows decrypting for Ana only:

```bash
cat > user-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "kms:Decrypt",
      "Resource": "${KEY_ARN}",
      "Condition": { "StringEquals": { "kms:EncryptionContext:customer": "ana" } }
    }
  ]
}
EOF
```

Attach it to the role, and give IAM a few seconds to apply it:

```bash
aws iam put-role-policy --role-name dva-lab-key-user \
  --policy-name open-ana --policy-document file://user-policy.json
sleep 10
```

Open Ana's data:

```bash
./as-user.sh ./open.sh ana
```

Try to open Ben's:

```bash
./as-user.sh ./open.sh ben
```

First nothing works. Then the role can open Ana's data, but not Ben's, because the policy looks at the encryption context.

> **A policy needs the key's ARN.** An alias in `Resource` doesn't give access to the key behind it.

### Step 4.3: Lend the key with a grant

Create a grant that allows encrypting, and give it a few seconds:

```bash
GRANT_ID=$(aws kms create-grant --key-id "$KEY_ARN" --operations Encrypt \
  --grantee-principal "arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-key-user" \
  --query GrantId --output text)
sleep 10
```

Encrypt as the role:

```bash
./as-user.sh aws kms encrypt --key-id alias/dva-lab-key \
  --plaintext fileb://phone.txt --query KeyId
```

Take the grant back, and wait again:

```bash
aws kms revoke-grant --key-id "$KEY_ARN" --grant-id "$GRANT_ID"
sleep 10
```

Try to encrypt again:

```bash
./as-user.sh aws kms encrypt --key-id alias/dva-lab-key \
  --plaintext fileb://phone.txt --query KeyId
```

A **grant** gives a few operations to one principal, without touching any policy, and you can take it back. AWS services use grants when they need your key for a while, for example EBS for an attached volume.

- [ ] The role opens Ana's data and not Ben's
- [ ] You can name three ways to get access to a key

> **For the exam:** to use a key from **another account**, you need both the key policy in the key's account and an IAM policy in the caller's account.

## Level 5: Encrypted files in S3

**Goal:** understand the most common KMS error.

### Step 5.1: Encrypt a bucket with your key

Create the bucket:

```bash
aws s3api create-bucket --bucket "$BUCKET" \
  --create-bucket-configuration "LocationConstraint=$AWS_REGION" --query Location
```

Write the encryption settings:

```bash
cat > bucket-encryption.json <<EOF
{
  "Rules": [
    {
      "ApplyServerSideEncryptionByDefault": {
        "SSEAlgorithm": "aws:kms",
        "KMSMasterKeyID": "${KEY_ARN}"
      },
      "BucketKeyEnabled": true
    }
  ]
}
EOF
```

Apply them to the bucket:

```bash
aws s3api put-bucket-encryption --bucket "$BUCKET" \
  --server-side-encryption-configuration file://bucket-encryption.json
```

Upload a file:

```bash
aws s3api put-object --bucket "$BUCKET" --key report.txt --body phone.txt \
  --query "[ServerSideEncryption, BucketKeyEnabled]"
```

New objects are now encrypted with your key, although the upload didn't ask for it. The **bucket key** lets S3 call KMS much less often, which can cut the cost of KMS requests by up to 99%.

### Step 5.2: Read it as the role

Write a policy that allows reading the files:

```bash
cat > files-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "s3:GetObject",
      "Resource": "arn:aws:s3:::${BUCKET}/*"
    }
  ]
}
EOF
```

Attach it to the role, and give IAM a few seconds to apply it:

```bash
aws iam put-role-policy --role-name dva-lab-key-user \
  --policy-name read-files --policy-document file://files-policy.json
sleep 10
```

Try to read the file as the role:

```bash
./as-user.sh aws s3api get-object --bucket "$BUCKET" --key report.txt copy.txt \
  --query ContentLength
```

The role may read the object, and still gets `AccessDenied`. Read the end of the message: the missing action is **`kms:Decrypt`**, not `s3:GetObject`. Allow it, but only through S3:

```bash
cat > files-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "s3:GetObject",
      "Resource": "arn:aws:s3:::${BUCKET}/*"
    },
    {
      "Effect": "Allow",
      "Action": "kms:Decrypt",
      "Resource": "${KEY_ARN}",
      "Condition": {
        "StringEquals": { "kms:ViaService": "s3.${AWS_REGION}.amazonaws.com" }
      }
    }
  ]
}
EOF
```

Replace the old policy, and give IAM a few seconds to apply it:

```bash
aws iam put-role-policy --role-name dva-lab-key-user \
  --policy-name read-files --policy-document file://files-policy.json
sleep 10
```

Read the file again:

```bash
./as-user.sh aws s3api get-object --bucket "$BUCKET" --key report.txt copy.txt \
  --query ContentLength
```

Try to open Ben's data directly:

```bash
./as-user.sh ./open.sh ben
```

The file can be read. Ben's ciphertext stays closed, because that request goes to KMS directly and not through S3.

- [ ] You found `kms:Decrypt` in the error message
- [ ] You can say what `kms:ViaService` does

> **For the exam:** to **upload** to a bucket with SSE-KMS, the caller needs `kms:GenerateDataKey`. To **download**, `kms:Decrypt`. A multipart upload needs both.

## Level 6: Rotate and switch off

**Goal:** renew a key without breaking old data, and stop it in an emergency.

Turn on rotation:

```bash
aws kms enable-key-rotation --key-id "$KEY_ARN"
```

Check that it is on:

```bash
aws kms get-key-rotation-status --key-id "$KEY_ARN" --query KeyRotationEnabled
```

Now switch the key off:

```bash
aws kms disable-key --key-id "$KEY_ARN"
sleep 5
```

Try to open Ana's data:

```bash
./open.sh ana
```

Switch the key on again:

```bash
aws kms enable-key --key-id "$KEY_ARN"
sleep 5
```

Open the data again:

```bash
./open.sh ana
```

- **Rotation** makes new key material once a year by default. The ID, ARN and alias stay the same, and KMS keeps the old material, so old data can still be opened. It **doesn't encrypt** old data again. If you can't wait a year, `aws kms rotate-key-on-demand` rotates a symmetric key now, up to 25 times for each key.
- **Disabling** stops every use at once, and you can undo it. While the key is off, everything encrypted with it can't be read.
- **Deleting** can't be undone, so KMS makes you wait 7 to 30 days. If you aren't sure, disable the key instead.

| Key | Automatic rotation |
| --- | --- |
| Customer managed, symmetric | Optional, every 90 to 2,560 days |
| AWS managed | Every year, always |
| Asymmetric or HMAC | No. Create a new key and move the alias. |

- [ ] Decrypting failed while the key was off
- [ ] You know what rotation doesn't do

## Level 7: Encrypt in your code

**Goal:** a function that seals one field before it is stored anywhere.

Encryption in a database protects the disks. Everybody who may read the table still sees the values. If only some code may see a phone number, encrypt that **field** in your application. This is client-side encryption.

### Step 7.1: Write the function

::: python
Save this as `seal.py`:

```python
import base64
import os

import boto3

kms = boto3.client("kms")
KEY_ID = os.environ["KEY_ID"]


def handler(event, context):
    label = {"customer": event["customer"]}
    if "phone" in event:
        reply = kms.encrypt(KeyId=KEY_ID, Plaintext=event["phone"].encode(), EncryptionContext=label)
        return {"sealed": base64.b64encode(reply["CiphertextBlob"]).decode()}
    try:
        reply = kms.decrypt(
            KeyId=KEY_ID,
            CiphertextBlob=base64.b64decode(event["sealed"]),
            EncryptionContext=label,
        )
    except kms.exceptions.InvalidCiphertextException:
        return {"problem": "This doesn't belong to " + event["customer"]}
    return {"phone": reply["Plaintext"].decode()}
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
Save this as `seal.mjs`:

```javascript
import { DecryptCommand, EncryptCommand, KMSClient } from "@aws-sdk/client-kms";

const kms = new KMSClient();
const KeyId = process.env.KEY_ID;

export const handler = async ({ customer, phone, sealed }) => {
  const EncryptionContext = { customer };
  if (phone) {
    const Plaintext = Buffer.from(phone);
    const reply = await kms.send(new EncryptCommand({ KeyId, Plaintext, EncryptionContext }));
    return { sealed: Buffer.from(reply.CiphertextBlob).toString("base64") };
  }
  try {
    const CiphertextBlob = Buffer.from(sealed, "base64");
    const reply = await kms.send(new DecryptCommand({ KeyId, CiphertextBlob, EncryptionContext }));
    return { phone: Buffer.from(reply.Plaintext).toString() };
  } catch (error) {
    if (error.name !== "InvalidCiphertextException") throw error;
    return { problem: `This doesn't belong to ${customer}` };
  }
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
name = "dva-encryption-lab"
version = "0.1.0"
edition = "2024"

[dependencies]
aws-config = "1"
aws-sdk-kms = "1"
aws-sdk-secretsmanager = "1"
base64 = "0.22"
lambda_runtime = "1"
serde = { version = "1", features = ["derive"] }
serde_json = "1"
tokio = { version = "1", features = ["macros", "sync"] }
```

Save this as `src/bin/seal.rs`:

```rust
use aws_config::BehaviorVersion;
use aws_sdk_kms::{Client, primitives::Blob};
use base64::{Engine, prelude::BASE64_STANDARD};
use lambda_runtime::{Error, LambdaEvent, run, service_fn};
use serde::Deserialize;
use serde_json::{Value, json};

#[derive(Deserialize)]
struct Request {
    customer: String,
    phone: Option<String>,
    sealed: Option<String>,
}

async fn handler(kms: &Client, key: &str, event: LambdaEvent<Request>) -> Result<Value, Error> {
    let Request { customer, phone, sealed } = event.payload;
    if let Some(phone) = phone {
        let reply = kms
            .encrypt()
            .key_id(key)
            .plaintext(Blob::new(phone))
            .encryption_context("customer", &customer)
            .send()
            .await?;
        let blob = reply.ciphertext_blob.ok_or("KMS sent no ciphertext")?;
        return Ok(json!({ "sealed": BASE64_STANDARD.encode(blob) }));
    }
    let sealed = BASE64_STANDARD.decode(sealed.ok_or("send phone or sealed")?)?;
    let reply = kms
        .decrypt()
        .key_id(key)
        .ciphertext_blob(Blob::new(sealed))
        .encryption_context("customer", &customer)
        .send()
        .await;
    match reply.map_err(|error| error.into_service_error()) {
        Ok(reply) => {
            let blob = reply.plaintext.ok_or("KMS sent no plaintext")?;
            Ok(json!({ "phone": String::from_utf8(blob.into_inner())? }))
        }
        Err(error) if error.is_invalid_ciphertext_exception() => {
            Ok(json!({ "problem": format!("This doesn't belong to {customer}") }))
        }
        Err(error) => Err(error.into()),
    }
}

#[tokio::main]
async fn main() -> Result<(), Error> {
    let kms = Client::new(&aws_config::load_defaults(BehaviorVersion::latest()).await);
    let key = std::env::var("KEY_ID")?;
    run(service_fn(|event| handler(&kms, &key, event))).await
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

The first build takes a few minutes, and later ones are quick.
:::

### Step 7.2: Create it

You will create three functions in this lab, so put the steps in a script. Save this as `create-function.sh`:

```bash
#!/bin/bash
file=${1//-/_}
aws iam create-role --role-name "dva-lab-$1-role" --query Role.Arn \
  --assume-role-policy-document file://lambda-trust.json
aws iam attach-role-policy --role-name "dva-lab-$1-role" \
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
aws iam put-role-policy --role-name "dva-lab-$1-role" \
  --policy-name work --policy-document "file://$1-policy.json"
sleep 10
aws lambda create-function --function-name "dva-lab-$1" --query FunctionName \
  --runtime "$RUNTIME" --architectures arm64 --handler "$file.handler" \
  --role "arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-$1-role" \
  --zip-file "fileb://dist/$file.zip" --timeout 30 --memory-size 256 \
  --environment "Variables={$2}"
aws lambda wait function-active-v2 --function-name "dva-lab-$1"
```

Save this as `call.sh`:

```bash
#!/bin/bash
aws lambda invoke --function-name "dva-lab-$1" --payload "$2" \
  --cli-binary-format raw-in-base64-out reply.json > /dev/null && cat reply.json && echo
```

Allow the scripts to run:

```bash
chmod +x build.sh create-function.sh call.sh
```

Write the trust policy:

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

Write a policy that allows encrypting and decrypting with your key:

```bash
cat > seal-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    { "Effect": "Allow", "Action": ["kms:Encrypt", "kms:Decrypt"], "Resource": "${KEY_ARN}" }
  ]
}
EOF
```

Package the code:

```bash
./build.sh
```

Create the function:

```bash
./create-function.sh seal "KEY_ID=alias/dva-lab-key"
```

### Step 7.3: Seal and open

Seal Ana's number:

```bash
./call.sh seal '{"customer": "ana", "phone": "0491 570 006"}'
```

Save the sealed text from the answer. This prints nothing:

```bash
SEALED=$(cut -d'"' -f4 reply.json)
```

Open it for Ana:

```bash
./call.sh seal "{\"customer\": \"ana\", \"sealed\": \"$SEALED\"}"
```

Try to open it for Ben:

```bash
./call.sh seal "{\"customer\": \"ben\", \"sealed\": \"$SEALED\"}"
```

The sealed text can be stored in any table or log. Opening it needs the function's role, the key **and** the right customer.

Each call makes one KMS request. If you encrypt thousands of fields a second, use the Encryption SDK with **data key caching**, or you may reach the KMS request quota.

- [ ] Ana's number comes back, and Ben's label is refused
- [ ] You can explain how this differs from encryption in the database

## Level 8: Passwords that change themselves

**Goal:** keep a password out of your code, and rotate it automatically.

### Step 8.1: Store it

Make a random password:

```bash
PASSWORD=$(aws secretsmanager get-random-password --password-length 24 \
  --exclude-punctuation --query RandomPassword --output text)
```

Store it in Secrets Manager, and keep the secret's ARN in `lab.env`:

```bash
SECRET_ARN=$(aws secretsmanager create-secret --name dva-lab/app-login \
  --kms-key-id alias/dva-lab-key \
  --secret-string "{\"user\": \"app\", \"password\": \"$PASSWORD\"}" --query ARN --output text)
echo "export SECRET_ARN=$SECRET_ARN" >> lab.env
source lab.env
```

Store a text in Parameter Store:

```bash
aws ssm put-parameter --name /dva-lab/greeting --type SecureString \
  --key-id alias/dva-lab-key --value "Hello from Parameter Store" --query Version
```

Read it as it is:

```bash
aws ssm get-parameter --name /dva-lab/greeting --query Parameter.Value
```

Read it decrypted:

```bash
aws ssm get-parameter --name /dva-lab/greeting --with-decryption --query Parameter.Value
```

Without `--with-decryption`, Parameter Store returns the ciphertext. Secrets Manager always decrypts, if you are allowed to.

| | Secrets Manager | Parameter Store |
| --- | --- | --- |
| Automatic rotation | Yes | No |
| Encryption | Always | With the type `SecureString` |
| Cost | US$0.40 a month for each secret, and requests | Standard parameters are free |
| Choose it for | Passwords and API keys that must rotate | Settings, and secrets that don't rotate |

### Step 8.2: Read it, and rotate it

Two more functions. The first uses the password and remembers it for a minute, because each request to Secrets Manager costs money and time. The second changes it. Secrets Manager calls that one **four times**, once for each step:

```flow
**createSecret:** make a new password, and save it with the label `AWSPENDING`
**setSecret:** change the password in the database
**testSecret:** sign in with the new password
**finishSecret:** move the label `AWSCURRENT` to the new version
```

::: python
Save this as `show_login.py`:

```python
import json
import os
import time

import boto3

secrets = boto3.client("secretsmanager")
cache = {"until": 0}


def handler(event, context):
    cached = time.monotonic() < cache["until"]
    if not cached:
        reply = secrets.get_secret_value(SecretId=os.environ["SECRET_ID"])
        cache.update(reply=reply, until=time.monotonic() + 60)
    login = json.loads(cache["reply"]["SecretString"])
    return {"user": login["user"], "version": cache["reply"]["VersionId"][:8], "cached": cached}
```

Save this as `rotate.py`:

```python
import json

import boto3

secrets = boto3.client("secretsmanager")


def handler(event, context):
    secret, token, step = event["SecretId"], event["ClientRequestToken"], event["Step"]
    new = {"SecretId": secret, "VersionId": token, "VersionStage": "AWSPENDING"}

    if step == "createSecret":
        try:
            secrets.get_secret_value(**new)
        except secrets.exceptions.ResourceNotFoundException:
            login = json.loads(secrets.get_secret_value(SecretId=secret)["SecretString"])
            reply = secrets.get_random_password(PasswordLength=24, ExcludePunctuation=True)
            login["password"] = reply["RandomPassword"]
            secrets.put_secret_value(
                SecretId=secret,
                ClientRequestToken=token,
                SecretString=json.dumps(login),
                VersionStages=["AWSPENDING"],
            )
    elif step == "setSecret":
        print("A real function changes the password in the database here")
    elif step == "testSecret":
        login = json.loads(secrets.get_secret_value(**new)["SecretString"])
        if len(login["password"]) != 24:
            raise ValueError("The new password doesn't work")
    elif step == "finishSecret":
        versions = secrets.describe_secret(SecretId=secret)["VersionIdsToStages"]
        current = next(v for v, labels in versions.items() if "AWSCURRENT" in labels)
        if current != token:
            secrets.update_secret_version_stage(
                SecretId=secret,
                VersionStage="AWSCURRENT",
                MoveToVersionId=token,
                RemoveFromVersionId=current,
            )
    print(f"{step} done")
```
:::

::: node
Save this as `show_login.mjs`:

```javascript
import { GetSecretValueCommand, SecretsManagerClient } from "@aws-sdk/client-secrets-manager";

const secrets = new SecretsManagerClient();
let reply;
let until = 0;

export const handler = async () => {
  const cached = Date.now() < until;
  if (!cached) {
    reply = await secrets.send(new GetSecretValueCommand({ SecretId: process.env.SECRET_ID }));
    until = Date.now() + 60_000;
  }
  const { user } = JSON.parse(reply.SecretString);
  return { user, version: reply.VersionId.slice(0, 8), cached };
};
```

Save this as `rotate.mjs`:

```javascript
import {
  DescribeSecretCommand,
  GetRandomPasswordCommand,
  GetSecretValueCommand,
  PutSecretValueCommand,
  SecretsManagerClient,
  UpdateSecretVersionStageCommand,
} from "@aws-sdk/client-secrets-manager";

const secrets = new SecretsManagerClient();

const read = async (input) => {
  const { SecretString } = await secrets.send(new GetSecretValueCommand(input));
  return JSON.parse(SecretString);
};

export const handler = async ({ SecretId, ClientRequestToken, Step }) => {
  const pending = { SecretId, VersionId: ClientRequestToken, VersionStage: "AWSPENDING" };

  if (Step === "createSecret") {
    try {
      await read(pending);
    } catch (error) {
      if (error.name !== "ResourceNotFoundException") throw error;
      const login = await read({ SecretId });
      const options = { PasswordLength: 24, ExcludePunctuation: true };
      const { RandomPassword } = await secrets.send(new GetRandomPasswordCommand(options));
      const SecretString = JSON.stringify({ ...login, password: RandomPassword });
      const VersionStages = ["AWSPENDING"];
      await secrets.send(
        new PutSecretValueCommand({ SecretId, ClientRequestToken, SecretString, VersionStages }),
      );
    }
  } else if (Step === "setSecret") {
    console.log("A real function changes the password in the database here");
  } else if (Step === "testSecret") {
    const { password } = await read(pending);
    if (password.length !== 24) throw new Error("The new password doesn't work");
  } else if (Step === "finishSecret") {
    const { VersionIdsToStages } = await secrets.send(new DescribeSecretCommand({ SecretId }));
    const [current] = Object.entries(VersionIdsToStages).find(([, labels]) => labels.includes("AWSCURRENT"));
    if (current !== ClientRequestToken) {
      await secrets.send(
        new UpdateSecretVersionStageCommand({
          SecretId,
          VersionStage: "AWSCURRENT",
          MoveToVersionId: ClientRequestToken,
          RemoveFromVersionId: current,
        }),
      );
    }
  }
  console.log(`${Step} done`);
};
```
:::

::: rust
Save this as `src/bin/show_login.rs`:

```rust
use std::time::{Duration, Instant};

use aws_config::BehaviorVersion;
use aws_sdk_secretsmanager::Client;
use lambda_runtime::{Error, LambdaEvent, run, service_fn};
use serde_json::{Value, json};
use tokio::sync::Mutex;

/// When the values stop being fresh, the user, and the version.
type Cache = Mutex<Option<(Instant, String, String)>>;

async fn handler(secrets: &Client, cache: &Cache, _: LambdaEvent<Value>) -> Result<Value, Error> {
    let mut cache = cache.lock().await;
    if let Some((until, user, version)) = cache.as_ref() {
        if Instant::now() < *until {
            return Ok(json!({ "user": user, "version": version, "cached": true }));
        }
    }
    let id = std::env::var("SECRET_ID")?;
    let reply = secrets.get_secret_value().secret_id(id).send().await?;
    let login: Value = serde_json::from_str(reply.secret_string().ok_or("no secret")?)?;
    let user = login["user"].as_str().ok_or("no user")?.to_string();
    let version: String = reply.version_id().ok_or("no version")?.chars().take(8).collect();
    let answer = json!({ "user": user, "version": version, "cached": false });
    *cache = Some((Instant::now() + Duration::from_secs(60), user, version));
    Ok(answer)
}

#[tokio::main]
async fn main() -> Result<(), Error> {
    let secrets = Client::new(&aws_config::load_defaults(BehaviorVersion::latest()).await);
    let cache = Cache::default();
    run(service_fn(|event| handler(&secrets, &cache, event))).await
}
```

Save this as `src/bin/rotate.rs`:

```rust
use aws_config::BehaviorVersion;
use aws_sdk_secretsmanager::Client;
use lambda_runtime::{Error, LambdaEvent, run, service_fn};
use serde::Deserialize;
use serde_json::Value;

#[derive(Deserialize)]
#[serde(rename_all = "PascalCase")]
struct Request {
    secret_id: String,
    client_request_token: String,
    step: String,
}

async fn handler(secrets: &Client, event: LambdaEvent<Request>) -> Result<(), Error> {
    let Request { secret_id, client_request_token: token, step } = event.payload;
    let current = secrets.get_secret_value().secret_id(&secret_id);
    let pending = current.clone().version_id(&token).version_stage("AWSPENDING");

    match step.as_str() {
        "createSecret" => {
            let found = pending.send().await.map_err(|error| error.into_service_error());
            match found {
                Ok(_) => {}
                Err(error) if error.is_resource_not_found_exception() => {
                    let reply = current.send().await?;
                    let mut login: Value = serde_json::from_str(reply.secret_string().ok_or("no secret")?)?;
                    let random = secrets.get_random_password().password_length(24).exclude_punctuation(true);
                    login["password"] = random.send().await?.random_password().ok_or("no password")?.into();
                    secrets
                        .put_secret_value()
                        .secret_id(&secret_id)
                        .client_request_token(&token)
                        .secret_string(login.to_string())
                        .version_stages("AWSPENDING")
                        .send()
                        .await?;
                }
                Err(error) => return Err(error.into()),
            }
        }
        "setSecret" => println!("A real function changes the password in the database here"),
        "testSecret" => {
            let reply = pending.send().await?;
            let login: Value = serde_json::from_str(reply.secret_string().ok_or("no secret")?)?;
            if login["password"].as_str().map(str::len) != Some(24) {
                return Err("The new password doesn't work".into());
            }
        }
        "finishSecret" => {
            let reply = secrets.describe_secret().secret_id(&secret_id).send().await?;
            let versions = reply.version_ids_to_stages().ok_or("no versions")?;
            let mut versions = versions.iter();
            let old = versions.find(|(_, labels)| labels.iter().any(|label| label == "AWSCURRENT"));
            let (old, _) = old.ok_or("no current version")?;
            if *old != token {
                secrets
                    .update_secret_version_stage()
                    .secret_id(&secret_id)
                    .version_stage("AWSCURRENT")
                    .move_to_version_id(&token)
                    .remove_from_version_id(old)
                    .send()
                    .await?;
            }
        }
        _ => return Err("unknown step".into()),
    }
    println!("{step} done");
    Ok(())
}

#[tokio::main]
async fn main() -> Result<(), Error> {
    let secrets = Client::new(&aws_config::load_defaults(BehaviorVersion::latest()).await);
    run(service_fn(|event| handler(&secrets, event))).await
}
```
:::

`createSecret` first checks whether the new version already exists. Secrets Manager may repeat a step, and a second password would break the rotation.

### Step 8.3: Create both functions

Write a policy for the function that reads the secret:

```bash
cat > show-login-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    { "Effect": "Allow", "Action": "secretsmanager:GetSecretValue", "Resource": "${SECRET_ARN}" },
    { "Effect": "Allow", "Action": "kms:Decrypt", "Resource": "${KEY_ARN}" }
  ]
}
EOF
```

Write a policy for the function that rotates it:

```bash
cat > rotate-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "secretsmanager:DescribeSecret",
        "secretsmanager:GetSecretValue",
        "secretsmanager:PutSecretValue",
        "secretsmanager:UpdateSecretVersionStage"
      ],
      "Resource": "${SECRET_ARN}"
    },
    { "Effect": "Allow", "Action": "secretsmanager:GetRandomPassword", "Resource": "*" },
    { "Effect": "Allow", "Action": ["kms:Decrypt", "kms:GenerateDataKey"], "Resource": "${KEY_ARN}" }
  ]
}
EOF
```

Package the code:

```bash
./build.sh
```

Create the reading function:

```bash
./create-function.sh show-login "SECRET_ID=$SECRET_ARN"
```

Create the rotation function:

```bash
./create-function.sh rotate "NOTE=none"
```

Let Secrets Manager call it:

```bash
aws lambda add-permission --function-name dva-lab-rotate \
  --statement-id allow-secrets-manager --action lambda:InvokeFunction \
  --principal secretsmanager.amazonaws.com --source-account "$ACCOUNT_ID" \
  --query Statement > /dev/null
```

Both roles need access to the **key** as well as the secret, because the secret uses your own key.

### Step 8.4: Rotate

Read the login:

```bash
./call.sh show-login '{}'
```

Read it again:

```bash
./call.sh show-login '{}'
```

Rotate the secret now, and again every 30 days. Then wait for it to finish:

```bash
aws secretsmanager rotate-secret --secret-id "$SECRET_ARN" \
  --rotation-lambda-arn "arn:aws:lambda:${AWS_REGION}:${ACCOUNT_ID}:function:dva-lab-rotate" \
  --rotation-rules AutomaticallyAfterDays=30 --query Name
sleep 20
```

Look at the versions:

```bash
aws secretsmanager describe-secret --secret-id "$SECRET_ARN" --query VersionIdsToStages
```

Read the login straight away:

```bash
./call.sh show-login '{}'
```

Wait a minute, then read it again:

```bash
sleep 60
./call.sh show-login '{}'
```

Read the rotation function's logs:

```bash
aws logs filter-log-events --log-group-name /aws/lambda/dva-lab-rotate \
  --filter-pattern done --query "events[].message" --output text
```

- The second call says `"cached": true`: it asked nobody.
- After the rotation there are two versions. The old one has the label `AWSPREVIOUS`, so you could go back.
- The third call can still show the **old** version, because of the cache. After a minute, the new one appears.

A function that caches must expect this. If signing in to the database fails, fetch the secret again and try once more.

> **Less code:** for Amazon RDS and some other databases, Secrets Manager can rotate without a function of yours, or with a ready-made one. The **AWS Parameters and Secrets Lambda Extension** gives any function a cache.

- [ ] The version changed after the rotation
- [ ] You can put the four steps in order

> **For the exam:** "rotate database credentials automatically" means Secrets Manager. "Reduce calls and cost" means caching, or the Lambda extension.

## Level 9: Rebuild it with AWS SAM

**Goal:** describe the key, the secret, its rotation and the functions in one file.

Save this as `template.yaml`:

```yaml
AWSTemplateFormatVersion: "2010-09-09"
Transform: AWS::Serverless-2016-10-31
Description: DVA lab - encryption and secrets

Parameters:
  Runtime:
    Type: String

Globals:
  Function:
    Runtime: !Ref Runtime
    Architectures: [arm64]
    MemorySize: 256
    Timeout: 30

Resources:
  Key:
    Type: AWS::KMS::Key
    Properties:
      EnableKeyRotation: true
      PendingWindowInDays: 7
      KeyPolicy:
        Version: "2012-10-17"
        Statement:
          - Effect: Allow
            Principal:
              AWS: !Sub "arn:aws:iam::${AWS::AccountId}:root"
            Action: kms:*
            Resource: "*"

  Login:
    Type: AWS::SecretsManager::Secret
    Properties:
      KmsKeyId: !GetAtt Key.Arn
      GenerateSecretString:
        SecretStringTemplate: '{"user": "app"}'
        GenerateStringKey: password
        PasswordLength: 24
        ExcludePunctuation: true

  Schedule:
    Type: AWS::SecretsManager::RotationSchedule
    DependsOn: AllowSecretsManager
    Properties:
      SecretId: !Ref Login
      RotationLambdaARN: !GetAtt Rotate.Arn
      RotationRules:
        AutomaticallyAfterDays: 30

  AllowSecretsManager:
    Type: AWS::Lambda::Permission
    Properties:
      FunctionName: !Ref Rotate
      Action: lambda:InvokeFunction
      Principal: secretsmanager.amazonaws.com
      SourceAccount: !Ref AWS::AccountId

  Seal:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri: dist/seal.zip
      Handler: seal.handler
      Environment:
        Variables:
          KEY_ID: !GetAtt Key.Arn
      Policies:
        - Version: "2012-10-17"
          Statement:
            - Effect: Allow
              Action: ["kms:Encrypt", "kms:Decrypt"]
              Resource: !GetAtt Key.Arn

  ShowLogin:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri: dist/show_login.zip
      Handler: show_login.handler
      Environment:
        Variables:
          SECRET_ID: !Ref Login
      Policies:
        - Version: "2012-10-17"
          Statement:
            - Effect: Allow
              Action: secretsmanager:GetSecretValue
              Resource: !Ref Login
            - Effect: Allow
              Action: kms:Decrypt
              Resource: !GetAtt Key.Arn

  Rotate:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri: dist/rotate.zip
      Handler: rotate.handler
      Policies:
        - Version: "2012-10-17"
          Statement:
            - Effect: Allow
              Action:
                - secretsmanager:DescribeSecret
                - secretsmanager:GetSecretValue
                - secretsmanager:PutSecretValue
                - secretsmanager:UpdateSecretVersionStage
              Resource: !Ref Login
            - Effect: Allow
              Action: secretsmanager:GetRandomPassword
              Resource: "*"
            - Effect: Allow
              Action: ["kms:Decrypt", "kms:GenerateDataKey"]
              Resource: !GetAtt Key.Arn

Outputs:
  ShowLogin:
    Value: !Ref ShowLogin
```

Check the template for mistakes:

```bash
source lab.env
sam validate --lint --region "$AWS_REGION"
```

Deploy the stack:

```bash
sam deploy --stack-name dva-lab-encryption --region "$AWS_REGION" --resolve-s3 \
  --capabilities CAPABILITY_IAM --no-confirm-changeset \
  --parameter-overrides "Runtime=$RUNTIME"
```

- The template contains **no password**. Secrets Manager makes one when the stack is created.
- If a template needs the value of a secret, use a **dynamic reference** such as `{{resolve:secretsmanager:NAME:SecretString:password}}`, never a parameter in plain text.
- Real systems add `DeletionPolicy: Retain` to a key, so that deleting the stack doesn't make data unreadable.

- [ ] The template passes validation, and the stack is created
- [ ] You can show that no password is in the template

## When something goes wrong

| What you see | Likely cause | What to do |
| --- | --- | --- |
| `AccessDenied` from S3 that names `kms:Decrypt` | The caller may read the object, but not use the key | Allow `kms:Decrypt` on the key's ARN |
| `because no resource-based policy allows the kms:… action` | The key policy allows neither the caller nor the account | Change the key policy |
| `InvalidCiphertextException` | A wrong encryption context, or damaged data | Use the same context as when encrypting |
| `IncorrectKeyException` | The data was encrypted with another key | Check the `KeyId` in the request |
| `DisabledException` | The key is switched off | `aws kms enable-key` |
| `KMSInvalidStateException` | The key is waiting for deletion | `aws kms cancel-key-deletion`, then enable it |
| `ThrottlingException` from KMS | Too many requests | Use S3 Bucket Keys or data key caching, and retry with backoff |
| A secret can't be read from another account | It uses the key `aws/secretsmanager` | Use a customer managed key, and allow the account in both policies |
| The rotation doesn't finish | One of the four steps failed | Read the function's log, then rotate again |
| The app uses an old password | It is cached | Fetch the secret again when signing in fails |

## Clean up

Run this from the `~/dva-encryption-lab` folder. It deletes only what the lab created. If you skipped a level, ignore the "not found" messages for it.

### Step 1: Delete the SAM system, the secret and the functions

```bash
source lab.env
sam delete --stack-name dva-lab-encryption --region "$AWS_REGION" --no-prompts
aws secretsmanager delete-secret --secret-id "$SECRET_ARN" \
  --force-delete-without-recovery --query Name
aws ssm delete-parameter --name /dva-lab/greeting
for name in seal show-login rotate; do
  aws lambda delete-function --function-name "dva-lab-$name"
  aws logs delete-log-group --log-group-name "/aws/lambda/dva-lab-$name"
  aws iam delete-role-policy --role-name "dva-lab-$name-role" --policy-name work
  aws iam detach-role-policy --role-name "dva-lab-$name-role" \
    --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
  aws iam delete-role --role-name "dva-lab-$name-role"
done
```

Without `--force-delete-without-recovery`, a secret can be restored for 30 days.

### Step 2: Delete the bucket, the role and the key

```bash
aws s3 rm "s3://$BUCKET" --recursive --quiet
aws s3api delete-bucket --bucket "$BUCKET"
for policy in open-ana read-files; do
  aws iam delete-role-policy --role-name dva-lab-key-user --policy-name "$policy"
done
aws iam delete-role --role-name dva-lab-key-user
aws kms delete-alias --alias-name alias/dva-lab-key
aws kms schedule-key-deletion --key-id "$KEY_ARN" --pending-window-in-days 7 --query KeyState
```

The key disappears after 7 days. Until then it costs nothing, and you could still save it with `aws kms cancel-key-deletion`.

### Step 3: Check that nothing is left

```bash
aws kms list-aliases --query "Aliases[?starts_with(AliasName, 'alias/dva-lab')].AliasName"
aws secretsmanager list-secrets --query "SecretList[?starts_with(Name, 'dva-lab')].Name"
aws lambda list-functions \
  --query "Functions[?starts_with(FunctionName, 'dva-lab')].FunctionName"
aws iam list-roles --query "Roles[?starts_with(RoleName, 'dva-lab')].RoleName"
rm -f lab.env phone.txt copy.txt reply.json records.txt records.txt.key
```

All four should come back empty, unless you still have resources from another lab. SAM keeps its own bucket for deployments, called `aws-sam-cli-managed-default…`. Leave it if you use SAM elsewhere.

- [ ] No lab aliases, secrets, functions or roles are left
- [ ] The key is `PendingDeletion`

## Flashcards

- How much data can `Encrypt` take? :: At most 4,096 bytes.
- What does `GenerateDataKey` return? :: The same data key twice: in plain text and encrypted.
- What do you store next to an envelope-encrypted file? :: The encrypted data key.
- What does an encryption context do? :: It must be the same when decrypting. It isn't secret, and appears in CloudTrail.
- What does `:root` in a key policy allow? :: IAM policies in that account may give access to the key.
- What is a grant? :: A permission for a few operations on a key, which can be taken back without changing a policy.
- Which KMS permission does an upload to an SSE-KMS bucket need? :: `kms:GenerateDataKey`
- Which condition allows a key only through one service? :: `kms:ViaService`
- Does key rotation encrypt old data again? :: No. The old key material is kept to read it.
- How long is the waiting period to delete a key? :: 7 to 30 days.
- What are the four rotation steps? :: `createSecret`, `setSecret`, `testSecret` and `finishSecret`.
- Which service rotates secrets automatically? :: AWS Secrets Manager. Parameter Store doesn't.

## Sources

- [Data keys](https://docs.aws.amazon.com/kms/latest/developerguide/data-keys.html)
- [Encryption context](https://docs.aws.amazon.com/kms/latest/developerguide/encrypt_context.html)
- [Default key policy](https://docs.aws.amazon.com/kms/latest/developerguide/key-policy-default.html)
- [Grants in AWS KMS](https://docs.aws.amazon.com/kms/latest/developerguide/grants.html)
- [Rotating KMS keys](https://docs.aws.amazon.com/kms/latest/developerguide/rotate-keys.html)
- [Deleting KMS keys](https://docs.aws.amazon.com/kms/latest/developerguide/deleting-keys.html)
- [S3 Bucket Keys](https://docs.aws.amazon.com/AmazonS3/latest/userguide/bucket-key.html)
- [AWS Encryption SDK](https://docs.aws.amazon.com/encryption-sdk/latest/developer-guide/introduction.html)
- [Lambda rotation functions](https://docs.aws.amazon.com/secretsmanager/latest/userguide/rotate-secrets_lambda-functions.html)
- [Parameters and Secrets Lambda Extension](https://docs.aws.amazon.com/systems-manager/latest/userguide/ps-integration-lambda-extensions.html)
- [AWS KMS pricing](https://aws.amazon.com/kms/pricing/)
- [AWS Secrets Manager pricing](https://aws.amazon.com/secrets-manager/pricing/)

## Question 1

**Domain:** Security
**Topic:** Envelope encryption

An application must encrypt documents of up to 200 MB before it stores them outside AWS. The company wants AWS KMS to protect the encryption keys.

What should the developer do?

- A. Call `Encrypt` with each document
- B. Split each document into parts of 4 KB, and call `Encrypt` for each part
- C. Call `GenerateDataKey`, encrypt the document locally, and store the encrypted data key with it
- D. Call `GenerateDataKey`, encrypt the document locally, and store the plaintext data key with it

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** This is envelope encryption. `Encrypt` accepts only 4,096 bytes, and thousands of calls for each document would be slow, costly and throttled. Storing the plaintext data key with the document would let anybody read it.

</details>

## Question 2

**Domain:** Troubleshooting and Optimization
**Topic:** SSE-KMS permissions

A Lambda function has `s3:GetObject` on a bucket. After the team turns on default encryption with a customer managed key, the function gets `AccessDenied` for new objects, but can still read old ones.

What should the developer do?

- A. Add `s3:GetEncryptionConfiguration` to the function's role
- B. Allow `kms:Decrypt` on the key for the function's role
- C. Turn on S3 Bucket Keys
- D. Add the header `x-amz-server-side-encryption` to each `GetObject` request

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Reading an SSE-KMS object needs permission for the object and for the key. The old objects still have their earlier encryption, so they work. Bucket Keys reduce the number of KMS requests, but don't give access. The header belongs to uploads.

</details>

## Question 3

**Domain:** Security
**Topic:** Secret rotation

A company must change the password of an Amazon RDS database every 30 days, without changing the application's code or configuration each time.

Which solution needs the least effort?

- A. A `SecureString` parameter in Parameter Store with a 30-day expiration policy
- B. An encrypted environment variable that a pipeline updates each month
- C. A file in an encrypted S3 bucket, with a lifecycle rule of 30 days
- D. AWS Secrets Manager with automatic rotation, and an application that reads the secret when it runs

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Secrets Manager changes the password in the database and in the secret on a schedule. A parameter policy can delete or report a parameter, but doesn't rotate a password. An environment variable means a deployment each month. A lifecycle rule only moves or deletes objects.

</details>

## Question 4

**Domain:** Security
**Topic:** Key policies

An administrator replaces the policy of a KMS key with one that allows only the role `app` to use it. A developer has an IAM policy that allows `kms:Decrypt` on this key, but every request is refused.

Why?

- A. The key policy no longer lets the account use IAM policies to give access
- B. IAM policies can never allow KMS actions
- C. The developer has to use the key's alias
- D. The key has to be rotated after its policy changes

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The default key policy has a statement for the account's `:root` principal, which makes IAM policies work for the key. Without it, only the principals in the key policy have access. With it, IAM policies can allow KMS actions. Aliases and rotation don't affect permissions.

</details>

## Question 5

**Domain:** Troubleshooting and Optimization
**Topic:** KMS throttling and caching

A busy application reads thousands of small SSE-KMS objects each second, and reads the same secret from AWS Secrets Manager on every request. It sees `ThrottlingException` from AWS KMS, and rising costs.

Which TWO changes help? (Select TWO.)

- A. Turn on S3 Bucket Keys for new objects
- B. Create a second alias for the key
- C. Cache the secret in the application for a few minutes
- D. Rotate the KMS key more often
- E. Move the secret into an environment variable in plain text

<details>
<summary>Answer</summary>

**Answer:** A, C

**Explanation:** With a bucket key, S3 calls KMS far less often. A cached secret removes most calls to Secrets Manager and the KMS requests behind them. An alias points to the same key and the same quota. Rotation doesn't lower the number of requests. A plain text variable would expose the secret.

</details>
