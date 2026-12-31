# Encryption and secrets lab in the AWS console

**Domains:** Security, Development with AWS Services, Troubleshooting and Optimization

This is the console version of the encryption lab. You create a key in AWS KMS, decide who may use it, and encrypt files, a bucket and a single field with it. Then you store a password that changes itself. You build it by clicking, with real screenshots of the important screens. **Every level starts with the theory, then you do it in the console.** All the code is in **Python and Node.js**.

```flow
**Levels 1 to 3:** a key, a label for the data, and large files
**Levels 4 to 6:** who may use the key, encrypted buckets, and rotation
**Levels 7 to 8:** encryption in your code, and passwords that rotate
**Level 9:** the same system from a template
```

The levels have the same numbers and topics as in the [CLI version](encryption.html). Doing both is good practice, but clean up one before you start the other, because they use the same names. Every level ends with a checklist, which is a good place to stop.

## Objectives

- [ ] Create a customer managed key, and encrypt and decrypt with it
- [ ] Protect data with an encryption context
- [ ] Encrypt a large file with envelope encryption
- [ ] Control a key with its key policy, IAM policies and grants
- [ ] Find and fix the most common SSE-KMS error
- [ ] Rotate, disable and delete a key safely
- [ ] Store a secret, read it from a function, and rotate it automatically

## Level 0: Get ready

### What you need

- An AWS account that you use for learning, never one that runs real systems
- An IAM identity that can manage KMS, Secrets Manager, Systems Manager, Lambda, S3, IAM and CloudFormation. Don't use the root user.
- A web browser. The console can create and manage keys, but it has no button to encrypt or decrypt. You do that in **AWS CloudShell**, a terminal inside the console.
- For Level 9, a way to make a zip file

New to Lambda or S3? Do the [Lambda](lambda-console.html) and [S3](s3-console.html) console labs first.

> **Choose your language** with the tabs on any code block: Python or Node.js. Stay with it until the end.

> **Cost:** a few cents, if you clean up on the same day. A key costs US$1 a month and a secret US$0.40 a month, both charged by the hour. Each of the first two rotations of a key adds US$1 a month. A key that waits for its deletion is free.

### Step 0.1: Choose your Region and open CloudShell

1. Sign in to the AWS console, open the Region menu at the top right, and choose **Asia Pacific (Singapore)**, `ap-southeast-1`.
2. Choose the CloudShell icon at the top, and wait for the prompt.
3. Paste this:

```bash
mkdir -p ~/dva-encryption && cd ~/dva-encryption
cat > lab.env <<EOF
export AWS_REGION=ap-southeast-1
export AWS_PAGER=""
export ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
export BUCKET=dva-lab-sealed-$(openssl rand -hex 5)
EOF
source lab.env
echo "$BUCKET"
```

If CloudShell has closed in the meantime, run `cd ~/dva-encryption && source lab.env` first.

The screenshots were taken in December 2026. AWS changes the console often, so a button may have moved. In the pictures and the text, `111122223333` stands for your account number. **Replace it with your own.** The other IDs in the pictures will also differ from yours.

- [ ] You are in the Singapore Region, and you have a bucket name

## Level 1: Your first key

**Goal:** encrypt a phone number with a key that you can never see.

### Theory: KMS keys

A **KMS key** never leaves AWS KMS. You send the data to the key, not the key to the data.

| Kind of key | Who controls it | Monthly fee |
| --- | --- | --- |
| **Customer managed** | You: policy, rotation, deletion | US$1 |
| **AWS managed**, such as `aws/s3` | AWS. You can see it, but not change its policy. | None |
| **AWS owned** | AWS. You can't see it. | None |

An **alias** is a friendly name. Your code can keep using it, even if you put another key behind it.

### Step 1.1: Create the key

1. Open **Key Management Service**, choose **Customer-managed keys**, then **Create key**.
2. Keep **Symmetric** and **Encrypt and decrypt**, and choose **Next**.

![A symmetric key for encrypting and decrypting is the default.](images/encryption/create-key.webp)

3. Enter the alias `dva-lab-key`, and choose **Skip to Review**. That leaves out the lists of administrators and users. Level 4 explains why this is fine.
4. Choose **Finish**.
5. Open the key, and copy its **ARN** into a text file. You need it in several policies, where it is called `YOUR-KEY-ARN`.

### Step 1.2: Encrypt and decrypt

In CloudShell:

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

You didn't name a key when decrypting. The ciphertext of a symmetric key contains the key's ID.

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

> **Exam link:** you can't change the policy of an AWS managed key, or use it from another account. If a question needs either, choose a customer managed key.

## Level 2: Put a label on it

**Goal:** make sure that Ana's data can't be passed off as Ben's.

### Theory: The encryption context

An **encryption context** is a set of names and values that you give when encrypting. KMS binds it to the ciphertext, and decrypting works only with exactly the same context.

The context **isn't secret**. CloudTrail records it in plain text, so you can see later for which customer a key was used. Never put sensitive data in it.

### Step 2.1: Try two labels

Encrypt the number once for Ana and once for Ben:

```bash
for name in ana ben; do
  aws kms encrypt --key-id alias/dva-lab-key --plaintext fileb://phone.txt \
    --encryption-context "customer=$name" \
    --query CiphertextBlob --output text | openssl base64 -d -A > "$name.sealed"
done
```

Make a script that decrypts with the right name:

```bash
cat > open.sh <<'EOF'
#!/bin/bash
aws kms decrypt --ciphertext-blob "fileb://$1.sealed" \
  --encryption-context "customer=$1" --query Plaintext --output text | openssl base64 -d -A
EOF
chmod +x open.sh
```

Open Ana's data:

```bash
./open.sh ana
```

Try to decrypt it with Ben's name:

```bash
aws kms decrypt --ciphertext-blob fileb://ana.sealed \
  --encryption-context customer=ben --query Plaintext
```

The last command fails with `InvalidCiphertextException`. If somebody copies Ana's ciphertext into Ben's record, your code notices it.

- [ ] The right context works, and a wrong one doesn't

## Level 3: Large files

**Goal:** encrypt a file of any size.

### Theory: Envelope encryption

KMS creates a **data key** for you, and returns it twice: in plain text and encrypted.

```flow
`GenerateDataKey` returns the data key **in plain text and encrypted**
Encrypt the file locally, then forget the plain text key
Store the encrypted file **with the encrypted data key**
To read it, send only the encrypted data key to `Decrypt`
```

It is fast and has no size limit, because KMS sees only the small key. S3, EBS and other services work in the same way.

### Step 3.1: Seal and open a file

Make a script that encrypts a file:

```bash
cat > seal-file.sh <<'EOF'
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
EOF
```

Make another that decrypts it:

```bash
cat > open-file.sh <<'EOF'
#!/bin/bash
plain=$(aws kms decrypt --ciphertext-blob "fileb://$1.key" \
  --encryption-context "file=$1" --query Plaintext --output text) || exit 1
hex=$(echo "$plain" | openssl base64 -d -A | od -An -v -tx1 | tr -d ' \n')
openssl enc -d -aes-256-cbc -K "$hex" -iv "$(cat "$1.iv")" -in "$1.sealed"
EOF
chmod +x seal-file.sh open-file.sh
```

Make a large file:

```bash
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

The file has 1.6 MB, and the encrypted data key only 184 bytes.

> **In real code**, use the **AWS Encryption SDK**. It does these steps for you, stores the key inside the encrypted file, and notices if somebody changed the data. This script can't notice that.

- [ ] The opened file is identical
- [ ] You can explain why the encrypted data key may lie next to the file

> **Exam link:** "encrypt a large file with KMS" means `GenerateDataKey`, encrypt locally, and store the encrypted data key. `GenerateDataKeyWithoutPlaintext` is for a key that you will only use later.

## Level 4: Who may use the key?

**Goal:** let a role open Ana's data only.

### Theory: Key policy, IAM policy and grant

Every key has a **key policy**. The default one names the account (`:root`) and allows `kms:*`. That doesn't let everybody in. It means that **IAM policies in this account may decide**. Without this statement, no IAM policy could give access, not even an administrator's.

A **grant** gives a few operations to one principal, without touching any policy, and you can take it back. AWS services use grants when they need your key for a while.

### Step 4.1: Read the key policy

Open your key. On the tab **Key policy**, choose **Policy view (JSON)**.

![One statement: the account may do everything, so IAM policies decide.](images/encryption/key-policy.webp)

If you had chosen administrators or users in the wizard, there would be more statements here.

### Step 4.2: A role without permissions

1. In **IAM**, choose **Roles**, then **Create role**.
2. Choose **AWS account** and **This account**. Attach no policy, and name the role `dva-lab-key-user`.
3. In CloudShell, save a script that runs one command as this role:

```bash
cat > as-user.sh <<'EOF'
#!/bin/bash
keys=$(aws sts assume-role --role-arn "arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-key-user" \
  --role-session-name lab --output text \
  --query "Credentials.[AccessKeyId, SecretAccessKey, SessionToken]") || exit 1
read -r AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY AWS_SESSION_TOKEN <<< "$keys"
export AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY AWS_SESSION_TOKEN
unset AWS_PROFILE
"$@"
EOF
chmod +x as-user.sh
```

Try to open Ana's data as the role:

```bash
./as-user.sh ./open.sh ana
```

The answer is `AccessDeniedException`, `because no identity-based policy allows the kms:Decrypt action`. New messages also contain a link to a page with more details.

### Step 4.3: Allow Ana's data

Add this inline policy to the role with the name `open-ana`. Use your key's ARN:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "kms:Decrypt",
      "Resource": "YOUR-KEY-ARN",
      "Condition": { "StringEquals": { "kms:EncryptionContext:customer": "ana" } }
    }
  ]
}
```

Wait ten seconds, and try both:

```bash
./as-user.sh ./open.sh ana
```

Now Ben's:

```bash
./as-user.sh ./open.sh ben
```

The role can open Ana's data, but not Ben's, because the policy looks at the encryption context.

> **A policy needs the key's ARN.** An alias in `Resource` doesn't give access to the key behind it.

### Step 4.4: Lend the key with a grant

The console can't create grants, so use CloudShell:

Create a grant that allows encrypting, and give it a few seconds:

```bash
KEY_ARN=$(aws kms describe-key --key-id alias/dva-lab-key \
  --query KeyMetadata.Arn --output text)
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
sleep 15
```

Try to encrypt again:

```bash
./as-user.sh aws kms encrypt --key-id alias/dva-lab-key \
  --plaintext fileb://phone.txt --query KeyId
```

The first `encrypt` works. The second one fails, because you took the grant back.

- [ ] The role opens Ana's data and not Ben's
- [ ] You can name three ways to get access to a key

> **Exam link:** to use a key from **another account**, you need both the key policy in the key's account and an IAM policy in the caller's account.

## Level 5: Encrypted files in S3

**Goal:** understand the most common KMS error.

### Theory: SSE-KMS and bucket keys

S3 encrypts every new object. With **SSE-S3**, S3 owns the key, and nobody needs extra permissions. With **SSE-KMS**, S3 uses your KMS key **on behalf of the caller**, so the caller needs permission for the key too.

- To **upload**, the caller needs `kms:GenerateDataKey`. To **download**, `kms:Decrypt`. A multipart upload needs both.
- A **bucket key** lets S3 call KMS much less often. That can cut the cost of KMS requests by up to 99%.

### Step 5.1: Encrypt a bucket with your key

1. In **S3**, create a bucket with the name that CloudShell showed you, `dva-lab-sealed-` and ten characters. Keep all other settings.
2. Open the bucket, choose **Properties**, and find **Default encryption**. Choose **Edit**.
3. Choose **SSE-KMS**, then **Choose from your AWS KMS keys**, and select `dva-lab-key`.

![The console turns on the bucket key for you, as soon as you choose SSE-KMS.](images/encryption/bucket-encryption.webp)

4. Check that **Bucket Key** is on **Enable**, and choose **Save changes**.

**SSE-C**, where the caller sends a key with every request, is blocked in a new bucket. Leave it like that.

Upload a file from CloudShell:

```bash
aws s3api put-object --bucket "$BUCKET" --key report.txt --body phone.txt \
  --query "[ServerSideEncryption, BucketKeyEnabled]"
```

The answer is `aws:kms` and `true`, although the upload didn't ask for it.

### Step 5.2: Read it as the role

1. Add a second inline policy to `dva-lab-key-user`, with the name `read-files`. Use your bucket's name:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "s3:GetObject",
      "Resource": "arn:aws:s3:::YOUR-BUCKET/*"
    }
  ]
}
```

2. Wait ten seconds, and try it:

```bash
./as-user.sh aws s3api get-object --bucket "$BUCKET" --key report.txt copy.txt \
  --query ContentLength
```

The role may read the object, and still gets `AccessDenied`. Read the end of the message: the missing action is **`kms:Decrypt`**, not `s3:GetObject`.

3. Edit the policy `read-files`, and allow the key too, but only through S3:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "s3:GetObject",
      "Resource": "arn:aws:s3:::YOUR-BUCKET/*"
    },
    {
      "Effect": "Allow",
      "Action": "kms:Decrypt",
      "Resource": "YOUR-KEY-ARN",
      "Condition": {
        "StringEquals": { "kms:ViaService": "s3.ap-southeast-1.amazonaws.com" }
      }
    }
  ]
}
```

4. Wait ten seconds, and try again:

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

> **Exam link:** `AccessDenied` on an object, although `s3:GetObject` is allowed, usually means that `kms:Decrypt` is missing.

## Level 6: Rotate and switch off

**Goal:** renew a key without breaking old data, and stop it in an emergency.

### Theory: Rotate, disable, delete

- **Rotation** makes new key material. The ID, ARN and alias stay the same, and KMS keeps the old material, so old data can still be opened. It **doesn't encrypt** old data again.
- **Disabling** stops every use, and you can undo it.
- **Deleting** can't be undone, so KMS makes you wait 7 to 30 days. If you aren't sure, disable the key instead.

| Key | Automatic rotation |
| --- | --- |
| Customer managed, symmetric | Optional, every 90 to 2,560 days |
| AWS managed | Every year, always |
| Asymmetric or HMAC | No. Create a new key and move the alias. |

### Step 6.1: Rotate it

1. Open your key and the tab **Key material and rotations**.
2. Next to **Automatic key rotation**, choose **Edit**. Choose **Enable**, keep 365 days, and choose **Save**.
3. Next to **On-demand key rotation**, choose **Rotate now**, then **Rotate key**. You can do this 25 times for each key.
4. Wait a few minutes, and reload the page.

![Two key materials: the new one is current, and the old one stays to open old data.](images/encryption/key-rotated.webp)

Ana's data was encrypted before the rotation. Open it:

```bash
./open.sh ana
```

### Step 6.2: Switch it off, and on again

1. Choose **Key actions**, then **Disable**. Tick the box, and choose **Disable key**.

![Everything that was encrypted with this key can't be read while it is off.](images/encryption/disable-key.webp)

2. Run `./open.sh ana` again. It fails with `DisabledException`.
3. Choose **Key actions**, then **Enable**, and check that it works again.

- [ ] Ana's data can be opened after the rotation
- [ ] Decrypting failed while the key was off

> **Exam link:** "rotate the key without changing the application" means automatic rotation of a customer managed key. The ARN and alias don't change.

## Level 7: Encrypt in your code

**Goal:** a function that seals one field before it is stored anywhere.

### Theory: Client-side encryption

Encryption in a database protects the disks. Everybody who may read the table still sees the values. If only some code may see a phone number, encrypt that **field** in your application.

Each call makes one KMS request. If you encrypt thousands of fields a second, use the Encryption SDK with **data key caching**, or you may reach the KMS request quota.

### Step 7.1: Create the role

1. In **IAM**, create a role for **AWS service**, **Lambda**. Attach `AWSLambdaBasicExecutionRole`, and name it `dva-lab-seal-role`.
2. Add this inline policy with the name `work`:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["kms:Encrypt", "kms:Decrypt"],
      "Resource": "YOUR-KEY-ARN"
    }
  ]
}
```

### Step 7.2: Create the function

::: python
1. In **Lambda**, create the function `dva-lab-seal` with the runtime **Python 3.13** and the architecture **arm64**.
:::

::: node
1. In **Lambda**, create the function `dva-lab-seal` with the runtime **Node.js 24.x** and the architecture **arm64**.
:::

2. Turn on **Custom execution role**, and choose the existing role `dva-lab-seal-role`.
3. Replace the code with this, and choose **Deploy**:

::: python
```python
import base64
import os

import boto3

kms = boto3.client("kms")
KEY_ID = os.environ["KEY_ID"]


def lambda_handler(event, context):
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
:::

::: node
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
:::

4. Under **Configuration**, **Environment variables**, add `KEY_ID` with the value `alias/dva-lab-key`. Under **General configuration**, set the memory to 256 MB and the timeout to 30 seconds.

### Step 7.3: Seal and open

1. On the tab **Test**, send this event, and copy the long text from the answer:

```json
{ "customer": "ana", "phone": "0491 570 006" }
```

![The sealed phone number, as text that you can store anywhere.](images/encryption/seal-test.webp)

2. Send the text back. The phone number appears:

```json
{ "customer": "ana", "sealed": "THE-LONG-TEXT" }
```

3. Change `ana` to `ben`, and send it again. The answer is `This doesn't belong to ben`.

The sealed text can be stored in any table or log. Opening it needs the function's role, the key **and** the right customer.

- [ ] Ana's number comes back, and Ben's label is refused
- [ ] You can explain how this differs from encryption in the database

> **Exam link:** "even database administrators must not see the value" means client-side encryption.

## Level 8: Passwords that change themselves

**Goal:** keep a password out of your code, and rotate it automatically.

### Theory: Secrets Manager or Parameter Store

| | Secrets Manager | Parameter Store |
| --- | --- | --- |
| Automatic rotation | Yes | No |
| Encryption | Always | With the type `SecureString` |
| Cost | US$0.40 a month for each secret, and requests | Standard parameters are free |
| Choose it for | Passwords and API keys that must rotate | Settings, and secrets that don't rotate |

To rotate a secret, Secrets Manager calls a function **four times**, once for each step:

```flow
**createSecret:** make a new password, and save it with the label `AWSPENDING`
**setSecret:** change the password in the database
**testSecret:** sign in with the new password
**finishSecret:** move the label `AWSCURRENT` to the new version
```

### Step 8.1: Store a password

A password that you type in a web form can be seen by others. Let AWS make one, and store it directly from CloudShell:

```bash
aws secretsmanager create-secret --name dva-lab/app-login \
  --kms-key-id alias/dva-lab-key --query ARN --secret-string "$(
    aws secretsmanager get-random-password --password-length 24 \
      --exclude-punctuation --query RandomPassword --output text |
      sed 's/.*/{"user": "app", "password": "&"}/')"
```

1. Open **Secrets Manager**, and choose `dva-lab/app-login`. The page shows everything except the value. **Retrieve secret value** would show that too, if you may use the secret **and** the key.
2. Copy the **Secret ARN** into your text file. Below, it is called `YOUR-SECRET-ARN`.

Now put a parameter next to it:

1. Open **Systems Manager**, choose **Parameter Store**, then **Create parameter**.
2. Enter the name `/dva-lab/greeting`, and choose **Standard** and **SecureString**. Select the key `alias/dva-lab-key`, and enter the value `Hello from Parameter Store`.
3. Read it twice in CloudShell:

As it is:

```bash
aws ssm get-parameter --name /dva-lab/greeting --query Parameter.Value
```

Decrypted:

```bash
aws ssm get-parameter --name /dva-lab/greeting --with-decryption --query Parameter.Value
```

Without `--with-decryption`, Parameter Store returns the ciphertext. Secrets Manager always decrypts, if you are allowed to.

### Step 8.2: A function that reads the secret

1. Create a role for **Lambda** with `AWSLambdaBasicExecutionRole` and the name `dva-lab-show-login-role`. Add this inline policy with the name `work`:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    { "Effect": "Allow", "Action": "secretsmanager:GetSecretValue", "Resource": "YOUR-SECRET-ARN" },
    { "Effect": "Allow", "Action": "kms:Decrypt", "Resource": "YOUR-KEY-ARN" }
  ]
}
```

2. Create the function `dva-lab-show-login` as in Step 7.2, with this role. Its environment variable is `SECRET_ID`, with the value `dva-lab/app-login`. Set the timeout to 30 seconds. This is the code:

::: python
```python
import json
import os
import time

import boto3

secrets = boto3.client("secretsmanager")
cache = {"until": 0}


def lambda_handler(event, context):
    cached = time.monotonic() < cache["until"]
    if not cached:
        reply = secrets.get_secret_value(SecretId=os.environ["SECRET_ID"])
        cache.update(reply=reply, until=time.monotonic() + 60)
    login = json.loads(cache["reply"]["SecretString"])
    return {"user": login["user"], "version": cache["reply"]["VersionId"][:8], "cached": cached}
```
:::

::: node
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
:::

3. Test it twice with the event `{}`. The second answer says `"cached": true`: it asked nobody. The function remembers the secret for a minute, because each request costs money and time. It never returns the password.

### Step 8.3: A function that rotates it

1. Create a role for **Lambda** with `AWSLambdaBasicExecutionRole` and the name `dva-lab-rotate-role`. Add this inline policy with the name `work`:

```json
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
      "Resource": "YOUR-SECRET-ARN"
    },
    { "Effect": "Allow", "Action": "secretsmanager:GetRandomPassword", "Resource": "*" },
    {
      "Effect": "Allow",
      "Action": ["kms:Decrypt", "kms:GenerateDataKey"],
      "Resource": "YOUR-KEY-ARN"
    }
  ]
}
```

2. Create the function `dva-lab-rotate` with this role, a timeout of 30 seconds and this code. It needs no environment variables:

::: python
```python
import json

import boto3

secrets = boto3.client("secretsmanager")


def lambda_handler(event, context):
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

`createSecret` first checks whether the new version already exists. Secrets Manager may repeat a step, and a second password would break the rotation.

### Step 8.4: Turn on rotation, and read the error

1. Open the secret and the tab **Rotation**, and choose **Edit rotation**.
2. Turn on **Automatic rotation**. Choose **Days**, and enter 30. Keep **Rotate immediately** ticked.
3. Select the function `dva-lab-rotate`. **Check the name**, because the console selects any function at first.

![Every 30 days, and once right now.](images/encryption/rotation-setup.webp)

4. Choose **Save**. It fails:

![Secrets Manager may not call the function yet.](images/encryption/rotation-refused.webp)

Your role allows the function to use the secret. The other direction is missing: Secrets Manager needs permission to call the function.

5. Open the function `dva-lab-rotate`, and choose **Configuration**, then **Permissions**. Under **Resource-based policy statements**, choose **Edit**, and enter this with your account number twice:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "allow-secrets-manager",
      "Effect": "Allow",
      "Principal": { "Service": "secretsmanager.amazonaws.com" },
      "Action": "lambda:InvokeFunction",
      "Resource": "arn:aws:lambda:ap-southeast-1:111122223333:function:dva-lab-rotate",
      "Condition": { "StringEquals": { "aws:SourceAccount": "111122223333" } }
    }
  ]
}
```

![The condition allows requests for secrets in your own account only.](images/encryption/function-policy.webp)

6. Choose **Save**, and repeat points 1 to 4. This time, the message is **Rotating your secret**.

### Step 8.5: See the new version

1. Wait 20 seconds, reload the secret's page, and open the tab **Versions**.

![The new version is current. The old one is kept as the previous one.](images/encryption/secret-versions.webp)

2. Test `dva-lab-show-login` again. If you tested it less than a minute ago, you still see the **old** version, because of the cache. After a minute, the new one appears.
3. Look at the function's log in CloudWatch. It has one `done` line for each of the four steps.

A function that caches must expect this. If signing in to the database fails, fetch the secret again and try once more.

> **Less code:** for Amazon RDS and some other databases, Secrets Manager can rotate without a function of yours, or with a ready-made one. The **AWS Parameters and Secrets Lambda Extension** gives any function a cache.

- [ ] The version changed after the rotation
- [ ] You can put the four steps in order

> **Exam link:** "rotate database credentials automatically" means Secrets Manager. "Reduce calls and cost" means caching, or the Lambda extension.

## Level 9: Rebuild it from a template

**Goal:** describe the key, the secret, its rotation and the functions in one file.

### Theory: Secrets in templates

- The template contains **no password**. `GenerateSecretString` makes one when the stack is created.
- If a template needs the value of a secret, use a **dynamic reference** such as `{{resolve:secretsmanager:NAME:SecretString:password}}`, never a parameter in plain text.
- Real systems add `DeletionPolicy: Retain` to a key, so that deleting the stack doesn't make data unreadable.

### Step 9.1: Prepare the files

::: python
On your computer, make `seal.zip`, `show_login.zip` and `rotate.zip` with the code from Steps 7.2, 8.2 and 8.3. Each contains one file named `lambda_function.py`, at the top of the zip and not in a folder.
:::

::: node
On your computer, make `seal.zip`, `show_login.zip` and `rotate.zip` with the code from Steps 7.2, 8.2 and 8.3. Each contains one file named `index.mjs`, at the top of the zip and not in a folder.
:::

Save this as `template.yaml`:

```yaml
AWSTemplateFormatVersion: "2010-09-09"
Transform: AWS::Serverless-2016-10-31
Description: DVA lab - encryption and secrets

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

Globals:
  Function:
    Runtime: !Ref Runtime
    Handler: !Ref Handler
    Architectures: [arm64]
    MemorySize: 256
    Timeout: 30

Resources:
  Key:
    Type: AWS::KMS::Key
    Properties:
      EnableKeyRotation: true
      PendingWindowInDays: 7
      Tags:
        - { Key: lab, Value: dva-lab-encryption }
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
      Name: !Sub "${AWS::StackName}-login"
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
      CodeUri:
        Bucket: !Ref CodeBucket
        Key: seal.zip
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
      CodeUri:
        Bucket: !Ref CodeBucket
        Key: show_login.zip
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
      CodeUri:
        Bucket: !Ref CodeBucket
        Key: rotate.zip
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
  Seal:
    Value: !Ref Seal
  ShowLogin:
    Value: !Ref ShowLogin
```

Upload the four files to the top of your `dva-lab-sealed-` bucket.

### Step 9.2: Create a role for CloudFormation

Without its own role, the stack would use all of your permissions. Make a narrower role first.

1. In IAM, create a role. Keep **AWS service**, choose **CloudFormation**, and select the use case **CloudFormation** below it. Name it `dva-lab-cfn-role`.
2. Add this inline policy with the name `build-encryption`:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "ReadTheCode",
      "Effect": "Allow",
      "Action": "s3:GetObject",
      "Resource": "arn:aws:s3:::dva-lab-sealed-*/*"
    },
    {
      "Sid": "OpenTheCodeWithYourKey",
      "Effect": "Allow",
      "Action": "kms:Decrypt",
      "Resource": "*",
      "Condition": {
        "StringEquals": { "kms:ViaService": "s3.ap-southeast-1.amazonaws.com" },
        "ForAnyValue:StringEquals": { "kms:ResourceAliases": "alias/dva-lab-key" }
      }
    },
    {
      "Sid": "UseTheSamTransform",
      "Effect": "Allow",
      "Action": "cloudformation:CreateChangeSet",
      "Resource": "arn:aws:cloudformation:ap-southeast-1:aws:transform/Serverless-2016-10-31"
    },
    {
      "Sid": "MakeAKey",
      "Effect": "Allow",
      "Action": [
        "kms:CreateKey", "kms:TagResource", "kms:DescribeKey",
        "kms:EnableKeyRotation", "kms:GetKeyRotationStatus",
        "kms:GetKeyPolicy", "kms:ListResourceTags"
      ],
      "Resource": "*"
    },
    {
      "Sid": "UseAndDeleteOnlyTheLabKey",
      "Effect": "Allow",
      "Action": [
        "kms:GenerateDataKey", "kms:Decrypt", "kms:PutKeyPolicy",
        "kms:UntagResource", "kms:ScheduleKeyDeletion"
      ],
      "Resource": "*",
      "Condition": { "StringEquals": { "aws:ResourceTag/lab": "dva-lab-encryption" } }
    },
    {
      "Sid": "ManageTheSecretAndFunctions",
      "Effect": "Allow",
      "Action": ["secretsmanager:*", "lambda:*"],
      "Resource": [
        "arn:aws:secretsmanager:ap-southeast-1:*:secret:dva-lab-encryption-*",
        "arn:aws:lambda:ap-southeast-1:*:function:dva-lab-encryption-*"
      ]
    },
    {
      "Sid": "MakeAPassword",
      "Effect": "Allow",
      "Action": "secretsmanager:GetRandomPassword",
      "Resource": "*"
    },
    {
      "Sid": "ManageTheRoles",
      "Effect": "Allow",
      "Action": [
        "iam:CreateRole", "iam:DeleteRole", "iam:GetRole", "iam:PassRole",
        "iam:AttachRolePolicy", "iam:DetachRolePolicy", "iam:GetRolePolicy",
        "iam:PutRolePolicy", "iam:DeleteRolePolicy", "iam:TagRole", "iam:UntagRole"
      ],
      "Resource": "arn:aws:iam::*:role/dva-lab-encryption-*"
    }
  ]
}
```

Two parts are worth a look:

- **OpenTheCodeWithYourKey:** the bucket encrypts the zip files with your key, so the role needs `kms:Decrypt` as well. Without it, the stack fails with the error from Level 5. `kms:ResourceAliases` lets a policy name a key by its alias.
- **UseAndDeleteOnlyTheLabKey:** a new key has no known ARN yet. The template gives it a **tag**, and the role may use and delete only keys with that tag.

Delete this role as soon as the lab is finished.

### Step 9.3: Create the stack

1. Open this **quick create** link. Replace `YOUR-BUCKET` twice:

```text
https://ap-southeast-1.console.aws.amazon.com/cloudformation/home?region=ap-southeast-1#/stacks/create/review?templateURL=https://YOUR-BUCKET.s3.ap-southeast-1.amazonaws.com/template.yaml&stackName=dva-lab-encryption&param_CodeBucket=YOUR-BUCKET
```

::: python
2. The bucket is already filled in. Keep `lambda_function.lambda_handler` and `python3.13`.
:::

::: node
2. The bucket is already filled in. Choose `index.handler` and `nodejs24.x`.
:::

3. Under **Permissions**, select `dva-lab-cfn-role`.
4. Read the boxes at the end, tick them, and choose **Create stack**. It takes about three minutes.

### Step 9.4: Try it

1. On the tab **Outputs**, copy the name of the function `ShowLogin`, and test it in Lambda with `{}`.
2. In Secrets Manager, open `dva-lab-encryption-login`. It has a password that nobody has ever seen, and rotation is on.

- [ ] The stack is complete, and the function shows a version
- [ ] You can show that no password is in the template

## When something goes wrong

| What you see | Likely cause | What to do |
| --- | --- | --- |
| `AccessDenied` from S3 that names `kms:Decrypt` | The caller may read the object, but not use the key | Allow `kms:Decrypt` on the key's ARN |
| `because no resource-based policy allows the kms:… action` | The key policy allows neither the caller nor the account | Change the key policy |
| `InvalidCiphertextException` | A wrong encryption context, or damaged data | Use the same context as when encrypting |
| `InvalidArnException` when you enable a key | The command got an alias | Use the key's ID or ARN |
| `DisabledException` | The key is switched off | **Key actions**, then **Enable** |
| `KMSInvalidStateException` | The key is waiting for deletion | Cancel the deletion, then enable the key |
| `ThrottlingException` from KMS | Too many requests | Use S3 Bucket Keys or data key caching, and retry with backoff |
| `Secrets Manager can't invoke the specified Lambda function` | The function has no permission for Secrets Manager | Add the policy from Step 8.4 |
| The rotation doesn't finish | One of the four steps failed | Read the function's log, then rotate again |
| The app uses an old password | It is cached | Fetch the secret again when signing in fails |

## Clean up

Delete only what this lab created. Read the name on each page before you confirm. If you skipped a level, skip its items here.

1. **Stack:** in CloudFormation, delete the stack `dva-lab-encryption`, and wait until it has gone. It needs `dva-lab-cfn-role` and your first key, so don't delete those before it.
2. **Secret:** the console can only schedule a deletion, 7 to 30 days ahead. To delete it at once, use CloudShell. This **can't be undone**:

```bash
aws secretsmanager delete-secret --secret-id dva-lab/app-login \
  --force-delete-without-recovery --query Name
```

3. **Parameter:** in Parameter Store, delete `/dva-lab/greeting`.
4. **Functions:** in Lambda, delete `dva-lab-seal`, `dva-lab-show-login` and `dva-lab-rotate`.
5. **Bucket:** in S3, select your `dva-lab-sealed-` bucket. Choose **Empty**, then **Delete**.
6. **Roles:** in IAM, delete `dva-lab-key-user`, `dva-lab-seal-role`, `dva-lab-show-login-role`, `dva-lab-rotate-role` and `dva-lab-cfn-role`.
7. **Key:** in KMS, open `dva-lab-key`. Choose **Key actions**, then **Schedule key deletion**. Enter 7 days, and confirm. Everything encrypted with this key is lost after that.
8. **Logs:** in CloudWatch, delete the log groups that start with `/aws/lambda/dva-lab-`, if they belong to this lab.
9. **Files:** in CloudShell, run `rm -r ~/dva-encryption`.

You will see keys with the status **Pending deletion** for 7 days, one from the lab and one from the stack. They cost nothing, and until then you could still save them.

- [ ] No `dva-lab` secret, parameter, function, bucket, role or stack is left
- [ ] The lab's keys are **Pending deletion**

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
