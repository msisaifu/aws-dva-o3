# Amazon S3 lab in the AWS console

**Domains:** Development with AWS Services, Security, Testing and Deployment, Troubleshooting and Optimization

This is the console version of the S3 lab. You build an inbox for expense files. People upload a spreadsheet straight to a private bucket, without an AWS account. A function adds up each file and leaves a report. You build it by clicking, with real screenshots of the important screens. **Every level starts with the theory, then you do it in the console.** All the code is in **Python and Node.js**.

```flow
**Levels 1 to 3:** store files, keep them private, and undo mistakes
**Level 4:** links that let anyone upload or download for a few minutes
**Level 5:** a function that runs when a file arrives
**Levels 6 to 7:** uploads from a web page | large files in parts
**Levels 8 to 10:** automatic clean-up, access problems, and a template
```

The levels have the same numbers and topics as in the [CLI version](s3.html). Doing both is good practice, but clean up one before you start the other, because they use the same names. Every level ends with a checklist, which is a good place to stop.

## Objectives

- [ ] Store objects, and explain keys, prefixes and metadata
- [ ] Keep a bucket private and require encrypted connections
- [ ] Recover overwritten and deleted objects with versioning
- [ ] Make presigned links in code, and say when they stop working
- [ ] Process new files with Lambda, without loops or duplicates
- [ ] Configure CORS, multipart upload and lifecycle rules
- [ ] Find the cause of a 403

## Level 0: Get ready

### What you need

- An AWS account that you use for learning, never one that runs real systems
- An IAM identity that can manage S3, Lambda, IAM, CloudWatch Logs and CloudFormation. Don't use the root user.
- A web browser. A few steps need commands, and you run them in **AWS CloudShell**, a terminal inside the console.
- For Level 6, any small web server on your computer. Python's built-in one is enough.
- For Level 10, a way to make a zip file

New to Lambda? Do the [Lambda console lab](lambda-console.html) first. This one explains S3 in full and moves quickly through roles and functions.

> **Choose your language** with the tabs on any code block: Python or Node.js. Stay with it until the end.

> **Cost:** S3 charges for storage, requests and downloads. This lab stores about 20 MB and makes a few hundred requests, so it costs very little. The bucket keeps old versions, and you pay for those too, so always finish with the clean-up. Set up an AWS Budgets alert first.

### Step 0.1: Choose your Region and make two files

1. Sign in to the AWS console, open the Region menu at the top right, and choose **Asia Pacific (Singapore)**, `ap-southeast-1`.
2. On your computer, save this as `march.csv`:

```text
date,item,cents
2026-03-02,Train ticket,1250
2026-03-02,Lunch with client,3480
2026-03-05,Taxi,2215
```

3. Save this as `broken.csv`:

```text
date,item,cents
2026-03-09,Parking,900
2026-03-09,Snacks,about ten dollars
```

The screenshots were taken in December 2026. AWS changes the console often, so a button may have moved. In the pictures and the text, `111122223333` stands for your account number, and `YOUR-BUCKET` stands for your bucket's name. **Replace both with your own.**

- [ ] You are in the Singapore Region
- [ ] Both files are saved

## Level 1: Buckets, objects and keys

**Goal:** store files, and see that S3 has no folders.

### Theory: What S3 stores

A **bucket** holds **objects**. An object is a file together with its **key** and some information about it.

- The **key** is the object's full name, such as `demo/2026/march.csv`. The slashes are ordinary characters.
- **System metadata**, such as `Content-Type`, tells browsers what the file is.
- **User metadata** is made up by you, and its names start with `x-amz-meta-`. It can't be edited later, so changing it means copying the object.

The console draws folders, but it only groups keys by a **prefix** and a **delimiter**.

### Step 1.1: Create a bucket

1. In **S3**, choose **Create bucket**. Keep **General purpose** and **Global namespace**.
2. Names in the global namespace are shared by **every AWS account**, so yours needs a random ending. Enter `dva-lab-files-` and about ten random letters and digits.

![The name in the picture is taken. Choose your own ending.](images/s3/bucket-name.webp)

3. Leave everything else as it is, and choose **Create bucket**.

> **The recommended choice:** in an **Account Regional namespace**, only your account can ever use the bucket's name. AWS adds your account number and the Region to it. That stops other people from taking a name that you delete. This lab uses the global namespace, so that your account number doesn't appear in every link.

### Step 1.2: Upload a file with metadata

1. Open the bucket, and choose **Create folder**. Name it `demo`, open it, and create the folder `2026` inside it.
2. Open `2026`, choose **Upload**, then **Add files**, and choose `march.csv`.
3. Open **Properties** further down. Under **Metadata**, choose **Add metadata**, then the type **User defined**. Enter `owner` after `x-amz-meta-`, and the value `sam`.

![The console writes the x-amz-meta- part for you.](images/s3/metadata.webp)

4. Choose **Upload**, then **Close**.
5. In the same way, but without metadata, upload `march.csv` to the folder `demo`.

### Step 1.3: Look at the object

Open `demo/2026/march.csv`, and scroll down its **Properties**.

![You chose no encryption, but the object is encrypted. S3 also stored a checksum.](images/s3/object-encryption.webp)

S3 encrypts every new object with its own keys (**SSE-S3**) by default. Below that you find `Content-Type` and your own `x-amz-meta-owner`.

- [ ] You can say what a prefix is
- [ ] You found the encryption and the metadata

> **Exam link:** S3 is **strongly consistent**. After a successful write or delete, the next read or list shows it. Many older questions say otherwise.

## Level 2: Keep it private

**Goal:** prove that strangers can't read the file, and refuse unencrypted connections.

### Theory: Who may open the door

New buckets are private. **Block Public Access** is a second lock: it refuses public settings even if someone adds them by mistake. Leave all four switches on.

A **bucket policy** is attached to the bucket itself. It names two resources: the **bucket** for actions such as listing, and the bucket with `/*` for its **objects**. Forgetting one of them is a common mistake.

| Encryption | Who manages the key | Choose it when |
| --- | --- | --- |
| SSE-S3 | S3 | The default is enough |
| SSE-KMS | AWS KMS | You need to control or audit the key |
| DSSE-KMS | AWS KMS, two layers | A rule demands two layers |
| SSE-C | You send the key each time | You must hold the key; now blocked by default on new buckets |

### Step 2.1: Try it as a stranger

1. On the object's page, copy the **Object URL**.
2. Open it in a private browser window. You aren't signed in to AWS there, and S3 answers:

```text
<Error><Code>AccessDenied</Code><Message>Access Denied</Message>...</Error>
```

3. Open the bucket's tab **Permissions**.

![Block all public access is on, without any work from you.](images/s3/block-public.webp)

The button **Open** on the object's page does work, because the console adds a signature to the link. Level 4 explains how.

### Step 2.2: Refuse connections without HTTPS

1. On the same tab, find **Bucket policy**, and choose **Edit**.
2. Enter this policy, with your bucket's name in both places, and choose **Save changes**:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "HttpsOnly",
      "Effect": "Deny",
      "Principal": "*",
      "Action": "s3:*",
      "Resource": ["arn:aws:s3:::YOUR-BUCKET", "arn:aws:s3:::YOUR-BUCKET/*"],
      "Condition": { "Bool": { "aws:SecureTransport": "false" } }
    }
  ]
}
```

![A deny for everybody, but only when the connection isn't encrypted.](images/s3/bucket-policy.webp)

It refuses requests that don't use HTTPS, even from you. The console itself always uses HTTPS.

- [ ] A stranger gets `AccessDenied`
- [ ] You know why the policy has two resources

## Level 3: Undo mistakes

**Goal:** bring back an overwritten file and a deleted one.

### Theory: Versions and delete markers

With **versioning**, overwriting adds a version instead of replacing the file. The old one is still there, and you pay to store both.

```flow
Delete **without** a version ID: S3 adds a delete marker | Delete **with** a version ID: that version is gone for good
Remove the marker to restore the object | Nothing can bring that version back
```

### Step 3.1: Turn on versioning and overwrite a file

1. On the bucket's tab **Properties**, find **Bucket Versioning**, and choose **Edit**. Choose **Enable**, and save.

![Versioning can be suspended later, but never removed.](images/s3/versioning-on.webp)

2. On your computer, make the file `note.txt` with the text `first draft`. Upload it to the folder `demo`.
3. Change the text to `oops`, and upload it to the same place again.
4. In the folder `demo`, turn on **Show versions**.

![Two versions of one key. The older one is drawn below the current one.](images/s3/versions.webp)

Tick the older version and choose **Download**. It still says `first draft`.

### Step 3.2: Delete it

1. Turn **Show versions** off. Tick `note.txt`, and choose **Delete**.

![The blue box tells you that nothing is really deleted.](images/s3/delete-page.webp)

2. Enter `delete`, and choose **Delete objects**. The file has gone from the list.
3. Turn **Show versions** on again, and tick the new row.

![The delete marker has its own version ID, and no content.](images/s3/delete-marker.webp)

### Step 3.3: Bring it back

With only the marker ticked, choose **Delete**. This time the page asks for more:

![A delete with a version ID can't be undone, so the console asks for two words.](images/s3/delete-permanent.webp)

Check that the type is **Delete marker**. Enter `permanently delete`, and choose **Delete objects**. Turn **Show versions** off: the note is back.

- [ ] You read an old version
- [ ] You restored a deleted file

> **Exam link:** versioning can be **suspended** but never removed. "Protect against accidental deletes and overwrites" means versioning.

## Level 4: Links that expire

**Goal:** let someone without AWS access upload one file, and download one report.

### Theory: Presigned URLs

A **presigned URL** carries a signature made with your credentials. Whoever has the link can do that **one action on that one object** until it expires. The file goes straight to S3, not through your function, so it isn't held back by Lambda's 6 MB limit.

A link can never do more than its signer. The permissions of the function's role are therefore the limit of what its links can do.

| Made with | Longest life |
| --- | --- |
| The S3 console | 12 hours |
| The CLI or an SDK | 7 days |
| Any temporary credentials, such as a role's | Until the credentials expire, if that is sooner |

### Step 4.1: Make a link by hand

1. Open `demo/note.txt`. Choose **Object actions**, then **Share with a presigned URL**.

![The console offers downloads only, for up to 720 minutes.](images/s3/share-link.webp)

2. Enter 2 minutes, and choose **Create presigned URL**. The link is now on your clipboard.
3. Open it in the private window from Level 2. It works now, and after two minutes it doesn't.

An application can't click, and it needs links for **uploads** too. So let a function make them.

### Step 4.2: Create a role

1. In **IAM**, create a role for the service **Lambda**. Add the policy `AWSLambdaBasicExecutionRole`, and name the role `dva-lab-link-role`.
2. Open the role, choose **Add permissions**, then **Create inline policy**, then **JSON**. Enter this, and name it `use-files`:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    { "Effect": "Allow", "Action": "s3:PutObject", "Resource": "arn:aws:s3:::YOUR-BUCKET/incoming/*" },
    { "Effect": "Allow", "Action": "s3:GetObject", "Resource": "arn:aws:s3:::YOUR-BUCKET/reports/*" }
  ]
}
```

### Step 4.3: Create the function

::: python
1. In **Lambda**, choose **Create function**, then **Author from scratch**. Name it `dva-lab-make-link`, with the runtime **Python 3.13** and the architecture **arm64**.
:::

::: node
1. In **Lambda**, choose **Create function**, then **Author from scratch**. Name it `dva-lab-make-link`, with the runtime **Node.js 24.x** and the architecture **arm64**.
:::

2. Turn on **Custom execution role**, and choose `dva-lab-link-role`. Then create the function.
3. Replace the code with this, and choose **Deploy**:

::: python
```python
import os
import re

import boto3
from botocore.config import Config

BUCKET = os.environ["BUCKET"]
s3 = boto3.client("s3", config=Config(signature_version="s3v4", s3={"addressing_style": "virtual"}))


def lambda_handler(event, context):
    if event["action"] == "upload":
        if not re.fullmatch(r"[A-Za-z0-9 _.-]+\.csv", event["name"]):
            return {"problem": "use a simple name that ends in .csv"}
        operation, key, extra = "put_object", f"incoming/{event['name']}", {"ContentType": "text/csv"}
    else:
        if not event["key"].startswith("reports/"):
            return {"problem": "only reports can be downloaded"}
        operation, key, extra = "get_object", event["key"], {}
    url = s3.generate_presigned_url(
        operation,
        Params={"Bucket": BUCKET, "Key": key, **extra},
        ExpiresIn=event.get("seconds", 300),
    )
    return {"key": key, "url": url}
```

The `Config` line matters. Without it, `boto3` may sign in an older style and use S3's global address, which can redirect an upload to a new bucket and break it.
:::

::: node
```javascript
import { GetObjectCommand, PutObjectCommand, S3Client } from "@aws-sdk/client-s3";
import { getSignedUrl } from "@aws-sdk/s3-request-presigner";

const Bucket = process.env.BUCKET;
const s3 = new S3Client({ requestChecksumCalculation: "WHEN_REQUIRED" });

export const handler = async ({ action, name, key, seconds = 300 }) => {
  if (action === "upload") {
    if (!/^[A-Za-z0-9 _.-]+\.csv$/.test(name)) return { problem: "use a simple name that ends in .csv" };
    const Key = `incoming/${name}`;
    const command = new PutObjectCommand({ Bucket, Key, ContentType: "text/csv" });
    const url = await getSignedUrl(s3, command, {
      expiresIn: seconds,
      signableHeaders: new Set(["content-type"]),
    });
    return { key: Key, url };
  }
  if (!key.startsWith("reports/")) return { problem: "only reports can be downloaded" };
  return { key, url: await getSignedUrl(s3, new GetObjectCommand({ Bucket, Key: key }), { expiresIn: seconds }) };
};
```

Two settings matter here. By default this SDK puts a checksum of the file in the request, but at signing time there is no file yet, so the link would carry the checksum of an **empty** one. `WHEN_REQUIRED` leaves it out. `signableHeaders` makes the content type part of the signature.
:::

4. On the tab **Configuration**, open **Environment variables**, and add `BUCKET` with your bucket's name. Under **General configuration**, set the memory to 256 MB and the timeout to 30 seconds.

The function chooses the prefix and checks the name, so a caller can't ask for a link to somebody else's object. In a real system you would also put the signed-in user's ID in the key.

### Step 4.4: Upload with a link

1. On the tab **Test**, enter this event, and choose **Test**:

```json
{ "action": "upload", "name": "march trip.csv" }
```

2. Open the details, and copy the value of `url`, without the quotation marks.
3. Open **CloudShell** with its icon at the top. Make the file there:

```bash
mkdir -p ~/dva-s3 && cd ~/dva-s3
printf 'date,item,cents\n2026-03-02,Train ticket,1250\n2026-03-02,Lunch with client,3480\n2026-03-05,Taxi,2215\n' > march.csv
```

Put your link between the single quotes, and save it. This prints nothing:

```bash
URL='PASTE-YOUR-LINK-HERE'
```

Upload the file with the link:

```bash
curl -s -w 'HTTP %{http_code}\n' -T march.csv -H "Content-Type: text/csv" "$URL"
```

You get **200**, and `curl` used no AWS credentials. The file is in the new folder `incoming`. Look at the link: `X-Amz-Expires` is its life in seconds, `X-Amz-SignedHeaders` lists what was signed, and `X-Amz-Signature` protects all of it.

### Step 4.5: Try to misuse a link

Use another content type:

```bash
curl -s -w '\nHTTP %{http_code}\n' -T march.csv -H "Content-Type: text/html" "$URL"
```

Use another file name:

```bash
curl -s -w '\nHTTP %{http_code}\n' -T march.csv -H "Content-Type: text/csv" \
  "$(echo "$URL" | sed 's/march/other/')"
```

Then test the function with each of these events. Use the link from the first one after ten seconds:

```json
{ "action": "upload", "name": "late.csv", "seconds": 5 }
```

```json
{ "action": "upload", "name": "../secret.csv" }
```

```json
{ "action": "download", "key": "demo/note.txt" }
```

| What you tried | Answer |
| --- | --- |
| Another content type, or another name | 403, `SignatureDoesNotMatch` |
| The link after its time | 403, `Request has expired` |
| `../secret.csv` | `use a simple name that ends in .csv` |
| A file outside `reports/` | `only reports can be downloaded` |

> **Common trap:** a link signed with a **role**, as here, dies when the role's temporary credentials do, often within hours. That is true even if you asked for 7 days. A link can be used many times until then, so treat it like a password.

- [ ] You uploaded without AWS credentials
- [ ] You can name three reasons why a link returns 403

## Level 5: React to new files

**Goal:** add up each file as it arrives, exactly once.

### Theory: Events can repeat

```flow
Someone uploads to `incoming/`
S3 sends an **event** to the function, at least once
The function reads that exact **version** and adds up the amounts
It writes to `reports/`, unless the report already exists
```

Three details protect you from real problems:

- **The key arrives URL-encoded.** `march trip.csv` comes as `march+trip.csv`. Without decoding it, you get "no such key" for every file with a space.
- **Events can repeat, and can arrive out of order.** The report's name includes the version ID, and `IfNoneMatch: "*"` means "write only if nothing is there". A repeat gets **412** and changes nothing.
- **A bad file isn't an exception.** Lambda would try it again, and it would fail in the same way. A report that explains the problem is more useful.

### Step 5.1: Create the function

1. Create a second role for Lambda, as in Step 4.2. Name it `dva-lab-add-up-role`, and give it this inline policy with the name `use-files`:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    { "Effect": "Allow", "Action": "s3:GetObjectVersion", "Resource": "arn:aws:s3:::YOUR-BUCKET/incoming/*" },
    { "Effect": "Allow", "Action": "s3:PutObject", "Resource": "arn:aws:s3:::YOUR-BUCKET/reports/*" }
  ]
}
```

2. Create the function `dva-lab-add-up` with this role, as in Step 4.3. It needs 256 MB and 30 seconds too, but no environment variable. This is its code:

::: python
```python
import csv
import io
import json
import logging
from urllib.parse import unquote_plus

import boto3
from botocore.exceptions import ClientError

log = logging.getLogger()
log.setLevel("INFO")
s3 = boto3.client("s3")


def add_up(text):
    total = rows = 0
    for number, row in enumerate(csv.DictReader(io.StringIO(text)), start=1):
        cents = row.get("cents") or ""
        if not cents.isdecimal():
            return {"problem": f"row {number}: cents must be a whole number"}
        total += int(cents)
        rows = number
    return {"rows": rows, "totalCents": total}


def report_on(bucket, key, version):
    file = s3.get_object(Bucket=bucket, Key=key, VersionId=version)
    report = {"file": key, **add_up(file["Body"].read().decode("utf-8-sig"))}
    name = key.removeprefix("incoming/")
    try:
        s3.put_object(
            Bucket=bucket,
            Key=f"reports/{name}/{version}.json",
            Body=json.dumps(report),
            ContentType="application/json",
            IfNoneMatch="*",
        )
    except ClientError as error:
        if error.response["Error"]["Code"] != "PreconditionFailed":
            raise
        return "already done"
    return "reported"


def lambda_handler(event, context):
    results = []
    for record in event["Records"]:
        file = record["s3"]["object"]
        key = unquote_plus(file["key"])
        result = report_on(record["s3"]["bucket"]["name"], key, file["versionId"])
        log.info("%s: %s", key, result)
        results.append({"key": key, "result": result})
    return results
```
:::

::: node
```javascript
import { GetObjectCommand, PutObjectCommand, S3Client } from "@aws-sdk/client-s3";

const s3 = new S3Client({});

function addUp(text) {
  const [header, ...rows] = text.trim().split(/\r?\n/).map((line) => line.split(","));
  const column = header.indexOf("cents");
  let totalCents = 0;
  for (const [index, row] of rows.entries()) {
    if (!/^\d+$/.test(row[column] ?? "")) {
      return { problem: `row ${index + 1}: cents must be a whole number` };
    }
    totalCents += Number(row[column]);
  }
  return { rows: rows.length, totalCents };
}

async function reportOn(Bucket, Key, VersionId) {
  const file = await s3.send(new GetObjectCommand({ Bucket, Key, VersionId }));
  const report = { file: Key, ...addUp(await file.Body.transformToString()) };
  try {
    await s3.send(new PutObjectCommand({
      Bucket,
      Key: `reports/${Key.replace(/^incoming\//, "")}/${VersionId}.json`,
      Body: JSON.stringify(report),
      ContentType: "application/json",
      IfNoneMatch: "*",
    }));
  } catch (error) {
    if (error.name !== "PreconditionFailed") throw error;
    return "already done";
  }
  return "reported";
}

export const handler = async ({ Records }) => {
  const results = [];
  for (const { s3: { bucket, object } } of Records) {
    const key = decodeURIComponent(object.key.replaceAll("+", " "));
    const result = await reportOn(bucket.name, key, object.versionId);
    console.log(`${key}: ${result}`);
    results.push({ key, result });
  }
  return results;
};
```

`decodeURIComponent` leaves `+` alone, so the code turns it into a space first. This simple reader doesn't support commas inside quotes. Use a CSV library for files from real spreadsheets.
:::

### Step 5.2: Connect S3 to the function

1. On the bucket's tab **Properties**, find **Event notifications**, and choose **Create event notification**.
2. Name it `new-expense-file`. Enter the prefix `incoming/` and the suffix `.csv`, and tick **All object create events**.

![Prefix and suffix decide which files start the function.](images/s3/event-types.webp)

3. At the end, keep **Lambda function** as the destination, and choose `dva-lab-add-up`.

![S3 can also tell an SNS topic or an SQS queue.](images/s3/event-destination.webp)

4. Choose **Save changes**.

![The notification is saved. EventBridge has its own switch below.](images/s3/event-added.webp)

The blue box said that S3 needs permission to call the function. The console has just given it. Look in the function under **Configuration**, **Permissions**, at the **resource-based policy**. It names your bucket **and** your account, because a bucket ARN doesn't contain an account number. In code or with the CLI, you must add this permission yourself, and before the notification.

> **Avoid endless loops.** The function writes to the same bucket that starts it. The `incoming/` filter is what stops it from starting itself again and again, at your expense. If you can, use a second bucket.

### Step 5.3: Upload, and read the reports

**Wait five minutes first.** A new or changed notification doesn't work at once. In our test, files uploaded one to two minutes after saving were never reported, and a changed target took about five minutes. S3 doesn't send those events later.

1. In the bucket, open `incoming`, and upload `march.csv` and `broken.csv` there.
2. Go back, and open the new folder `reports`. Each file has a folder with one report in it. Open both:

```text
{"file": "incoming/march.csv", "rows": 3, "totalCents": 6945}
{"file": "incoming/broken.csv", "problem": "row 2: cents must be a whole number"}
```

No reports? Wait a little longer, and upload the files again.

### Step 5.4: Send the same event twice

1. Turn on **Show versions** in `incoming`, and copy the version ID of `march.csv`.
2. Test the function with this event. Fill in your bucket's name and the version ID:

```json
{ "Records": [{ "s3": {
  "bucket": { "name": "YOUR-BUCKET" },
  "object": { "key": "incoming/march.csv", "versionId": "YOUR-VERSION-ID" }
} }] }
```

It answers `already done`. The report wasn't written again.

- [ ] Both files have a report
- [ ] A repeated event did nothing

> **Exam link:** S3 can notify Lambda, SQS, SNS and EventBridge. SQS and SNS must be **standard**, not FIFO. Choose **EventBridge** for several targets, richer filters or an archive.

## Level 6: Upload from a web page

**Goal:** make a browser upload work by allowing its origin.

### Theory: CORS

An **origin** is the scheme, the host and the port of a page. A page from one origin may not freely call another one. For an upload, the browser first asks S3 with a **preflight** request whether this origin is welcome. **CORS** is S3's answer.

CORS gives nobody access. It only lets a **browser** make the request, which still needs a valid link.

### Step 6.1: See it fail

1. On your computer, save this as `page.html` in an empty folder:

```html
<!doctype html>
<meta charset="utf-8">
<title>Expense upload</title>
<p><label>Upload link <input id="link" size="60"></label></p>
<p><label>File <input id="file" type="file" accept=".csv"></label></p>
<button id="send">Upload</button>
<p id="result" role="status"></p>
<script>
  document.getElementById("send").onclick = async () => {
    const result = document.getElementById("result");
    const file = document.getElementById("file").files[0];
    try {
      const reply = await fetch(document.getElementById("link").value, {
        method: "PUT",
        headers: { "Content-Type": "text/csv" },
        body: file,
      });
      result.textContent = reply.ok ? "Uploaded" : `S3 refused it: ${reply.status}`;
    } catch (error) {
      result.textContent = `The browser blocked it: ${error.message}`;
    }
  };
</script>
```

2. Start a small web server in that folder. For example, use `python3 -m http.server 8000 --bind 127.0.0.1`, or `npx http-server -p 8000 -a 127.0.0.1`.
3. Test `dva-lab-make-link` with this event, and copy the link:

```json
{ "action": "upload", "name": "from page.csv" }
```

4. Open `http://localhost:8000/page.html`. Paste the link, choose `march.csv`, and press **Upload**.

![The link is good, but the browser never sends the file.](images/s3/page-blocked.webp)

### Step 6.2: Allow the origin

1. On the bucket's tab **Permissions**, find **Cross-origin resource sharing (CORS)** at the end, and choose **Edit**.
2. Enter this rule, and save it:

```json
[
  {
    "AllowedOrigins": ["http://localhost:8000"],
    "AllowedMethods": ["PUT", "GET"],
    "AllowedHeaders": ["content-type"],
    "MaxAgeSeconds": 600
  }
]
```

![Name your own site here instead of using a star.](images/s3/cors-rule.webp)

3. Make a new link, paste it, and press **Upload** again.

![The same page now works, and a new report appears.](images/s3/page-uploaded.webp)

Stop the web server with Ctrl+C.

> **Two formats:** the console wants the bare list. The CLI wants the same list inside `{ "CORSRules": [ … ] }`.

- [ ] The page uploads a file

## Level 7: Large files in parts

**Goal:** upload a file in parts, and find what an interrupted upload leaves behind.

### Theory: Multipart upload

**Multipart upload** sends parts separately, even at the same time, and repeats only the ones that fail. AWS suggests it from about 100 MB, and it is **required above 5 GB**. The console and `aws s3 cp` do it for you.

| Limit | Value |
| --- | --- |
| Largest single PUT | 5 GB |
| Parts | Up to 10,000, from 5 MiB to 5 GiB each; the last can be smaller |
| Largest upload in the console | 160 GB |
| Largest object | About 50 TB (5 TB in older material) |

### Step 7.1: Upload 12 MB

In CloudShell, go to the lab's folder:

```bash
cd ~/dva-s3; export AWS_PAGER=""
```

Save your bucket's name in place of `YOUR-BUCKET`. This prints nothing:

```bash
BUCKET=YOUR-BUCKET
```

Make a file of 12 MB:

```bash
head -c 12000000 /dev/urandom > video.bin
```

Upload it:

```bash
aws s3 cp video.bin "s3://$BUCKET/demo/video.bin"
```

Look at its ETag and size:

```bash
aws s3api head-object --bucket "$BUCKET" --key demo/video.bin --query '[ETag, ContentLength]'
```

The ETag ends in `-2`, the number of parts, so it **isn't the MD5** of the file. To check a file's content, use S3 checksums, such as SHA-256.

### Step 7.2: Leave an upload unfinished

Make a part of 6 MB:

```bash
head -c 6000000 video.bin > part
```

Start an upload:

```bash
UPLOAD=$(aws s3api create-multipart-upload --bucket "$BUCKET" --key demo/lost.bin \
  --query UploadId --output text)
```

Send the part, and nothing more:

```bash
aws s3api upload-part --bucket "$BUCKET" --key demo/lost.bin --upload-id "$UPLOAD" \
  --part-number 1 --body part --query ETag
```

Now look for `lost.bin` in the console.

![There is no lost.bin in the list, but its 6 MB are stored.](images/s3/no-lost-file.webp)

**You pay for it** until the upload is aborted. Only this command shows it:

```bash
aws s3api list-multipart-uploads --bucket "$BUCKET" --query "Uploads[].[Key, Initiated]" --output text
```

The next level removes such uploads automatically.

- [ ] The ETag ends in `-2`
- [ ] You found the unfinished upload

## Level 8: Let the bucket tidy itself

**Goal:** remove old versions, unfinished uploads and old files automatically.

### Theory: Lifecycle rules and storage classes

A **lifecycle rule** moves or deletes objects after a number of days. S3 runs the rules once a day. Without one, a versioned bucket only grows.

| Storage class | Choose it for | Shortest charge |
| --- | --- | --- |
| Standard | Frequent use | None |
| Intelligent-Tiering | Unknown or changing use | None |
| Standard-IA, One Zone-IA | Rare use, needed at once; One Zone for data you can recreate | 30 days |
| Glacier Instant Retrieval | Archives needed in milliseconds | 90 days |
| Glacier Flexible Retrieval | Archives that can wait minutes to hours | 90 days |
| Glacier Deep Archive | Long-term archives that can wait hours | 180 days |

### Step 8.1: Tidy everything

1. On the bucket's tab **Management**, choose **Create lifecycle rule**. Name it `tidy-everything`.
2. Choose **Apply to all objects in the bucket**, and tick the box that confirms it.
3. Tick **Permanently delete noncurrent versions of objects**, and **Delete expired object delete markers or incomplete multipart uploads**.

![Two of the five actions. Each one opens its own settings below.](images/s3/lifecycle-actions.webp)

4. Enter **30** days after objects become noncurrent. Tick **Delete incomplete multipart uploads**, and enter **7** days.
5. Choose **Create rule**.

### Step 8.2: Move and expire old uploads

1. Create a second rule, `old-expenses`. Keep the filter, and enter the prefix `incoming/`.
2. Tick **Transition current versions of objects between storage classes**, and **Expire current versions of objects**. Confirm that moving objects costs money.
3. Move to **Standard-IA** after **30** days, and expire after **365** days.

![Read the timeline before you save. It is the best check of a rule.](images/s3/lifecycle-review.webp)

4. Choose **Create rule**.

![Both rules are on. The page also shows the 128K limit.](images/s3/lifecycle-rules.webp)

- In a versioned bucket, expiry adds a **delete marker**. Then the first rule removes the old version.
- By default, objects **smaller than 128 KB aren't moved**, because the move would cost more than it saves. Our small files stay in Standard.

- [ ] Both rules are enabled
- [ ] You can say why a versioned bucket needs a lifecycle rule

## Level 9: Find the cause of a 403

**Goal:** have a method for the most common S3 error.

### Theory: Questions in the right order

```flow
Does the **error message** say "expired" or "signature"? Fix the link
Does an **explicit deny** apply? Look at the bucket policy, and rules for the whole organisation
Is there an **allow** for this action on this exact ARN? Bucket and `/*` are different
Is the object encrypted with **SSE-KMS**? The caller also needs `kms:Decrypt`
Does the object **exist**? Without `s3:ListBucket`, a missing key is a 403
```

### Step 9.1: Ask for a report that doesn't exist

1. Test `dva-lab-make-link` with this event:

```json
{ "action": "download", "key": "reports/nothing.json" }
```

2. Open the link in your private window.

You get `AccessDenied`, not "not found". The role doesn't have `s3:ListBucket`, so S3 won't even say whether the object exists. That is deliberate, but it misleads people. Giving the role `s3:ListBucket` on the bucket would turn it into a 404.

- [ ] You can explain a 403 for an object that doesn't exist

> **Exam link:** "`s3:GetObject` is allowed but access is still denied" and "encrypted with a customer managed key" together mean a missing `kms:Decrypt`.

## Level 10: Rebuild it from a template

**Goal:** describe the bucket, both functions and all settings in one file.

### Theory: Break the circle

**AWS SAM** describes the system in a template, and **AWS CloudFormation** creates it as one **stack**. The `S3` event adds the notification **and** the permission.

The bucket needs the function for its notification. If the function's settings used `!Ref Files`, the function would also need the bucket, and CloudFormation would stop with a **circular dependency**. Using the name as a parameter in both places breaks the circle.

An `S3` event works only with a bucket in the **same template**. For an existing bucket, use EventBridge.

### Step 10.1: Prepare the files

::: python
On your computer, make `make_link.zip` with the code from Step 4.3, and `add_up.zip` with the code from Step 5.1. Each contains one file named `lambda_function.py`, at the top of the zip and not in a folder.
:::

::: node
On your computer, make `make_link.zip` with the code from Step 4.3, and `add_up.zip` with the code from Step 5.1. Each contains one file named `index.mjs`, at the top of the zip and not in a folder.
:::

Save this as `template.yaml`:

```yaml
AWSTemplateFormatVersion: "2010-09-09"
Transform: AWS::Serverless-2016-10-31
Description: DVA lab - an inbox for expense files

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
  BucketName:
    Type: String

Globals:
  Function:
    Runtime: !Ref Runtime
    Handler: !Ref Handler
    Architectures: [arm64]
    Timeout: 30
    MemorySize: 256
    Environment:
      Variables:
        BUCKET: !Ref BucketName

Resources:
  Files:
    Type: AWS::S3::Bucket
    Properties:
      BucketName: !Ref BucketName
      VersioningConfiguration:
        Status: Enabled
      CorsConfiguration:
        CorsRules:
          - AllowedOrigins: ["http://localhost:8000"]
            AllowedMethods: [PUT, GET]
            AllowedHeaders: [content-type]
            MaxAge: 600
      LifecycleConfiguration:
        Rules:
          - Id: tidy-everything
            Status: Enabled
            NoncurrentVersionExpiration:
              NoncurrentDays: 30
            AbortIncompleteMultipartUpload:
              DaysAfterInitiation: 7

  HttpsOnly:
    Type: AWS::S3::BucketPolicy
    Properties:
      Bucket: !Ref Files
      PolicyDocument:
        Version: "2012-10-17"
        Statement:
          - Effect: Deny
            Principal: "*"
            Action: s3:*
            Resource:
              - !GetAtt Files.Arn
              - !Sub "${Files.Arn}/*"
            Condition:
              Bool:
                aws:SecureTransport: false

  MakeLink:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri:
        Bucket: !Ref CodeBucket
        Key: make_link.zip
      Policies:
        - Version: "2012-10-17"
          Statement:
            - Effect: Allow
              Action: s3:PutObject
              Resource: !Sub "arn:aws:s3:::${BucketName}/incoming/*"
            - Effect: Allow
              Action: s3:GetObject
              Resource: !Sub "arn:aws:s3:::${BucketName}/reports/*"

  AddUp:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri:
        Bucket: !Ref CodeBucket
        Key: add_up.zip
      Policies:
        - Version: "2012-10-17"
          Statement:
            - Effect: Allow
              Action: s3:GetObjectVersion
              Resource: !Sub "arn:aws:s3:::${BucketName}/incoming/*"
            - Effect: Allow
              Action: s3:PutObject
              Resource: !Sub "arn:aws:s3:::${BucketName}/reports/*"
      Events:
        NewExpenses:
          Type: S3
          Properties:
            Bucket: !Ref Files
            Events: s3:ObjectCreated:*
            Filter:
              S3Key:
                Rules:
                  - { Name: prefix, Value: incoming/ }
                  - { Name: suffix, Value: .csv }

Outputs:
  MakeLink:
    Value: !Ref MakeLink
```

In **S3**, create another bucket. Name it `dva-lab-files-code-` and some random letters and digits, and upload the three files into it. Below, `YOUR-CODE-BUCKET` stands for its name.

### Step 10.2: Make a role for CloudFormation

Without its own role, the stack would use all of your permissions. Make a narrow role first.

1. In IAM, create a role. Keep **AWS service**, choose **CloudFormation**, and select the use case **CloudFormation** below it. Name it `dva-lab-cfn-role`.
2. Add this inline policy with the name `build-files-stack`:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "ReadTheCode",
      "Effect": "Allow",
      "Action": "s3:GetObject",
      "Resource": "arn:aws:s3:::dva-lab-files-code-*/*"
    },
    {
      "Sid": "UseTheSamTransform",
      "Effect": "Allow",
      "Action": "cloudformation:CreateChangeSet",
      "Resource": "arn:aws:cloudformation:ap-southeast-1:aws:transform/Serverless-2016-10-31"
    },
    {
      "Sid": "ManageTheBucket",
      "Effect": "Allow",
      "Action": [
        "s3:CreateBucket", "s3:DeleteBucket", "s3:ListBucket", "s3:GetBucket*", "s3:PutBucket*",
        "s3:DeleteBucketPolicy", "s3:GetLifecycleConfiguration", "s3:PutLifecycleConfiguration"
      ],
      "Resource": "arn:aws:s3:::dva-lab-files-*-stack"
    },
    {
      "Sid": "ManageTheFunctions",
      "Effect": "Allow",
      "Action": "lambda:*",
      "Resource": "arn:aws:lambda:ap-southeast-1:*:function:dva-lab-files-*"
    },
    {
      "Sid": "ManageTheFunctionRoles",
      "Effect": "Allow",
      "Action": [
        "iam:CreateRole", "iam:DeleteRole", "iam:GetRole", "iam:PassRole",
        "iam:AttachRolePolicy", "iam:DetachRolePolicy", "iam:GetRolePolicy",
        "iam:PutRolePolicy", "iam:DeleteRolePolicy", "iam:TagRole", "iam:UntagRole"
      ],
      "Resource": "arn:aws:iam::*:role/dva-lab-files-*"
    }
  ]
}
```

It may manage only a bucket whose name ends in `-stack`, so your first bucket is safe from it.

### Step 10.3: Create the stack

1. Open this **quick create** link. Replace `YOUR-CODE-BUCKET` twice, and `YOUR-BUCKET` once. Keep the `-stack` after it:

```text
https://ap-southeast-1.console.aws.amazon.com/cloudformation/home?region=ap-southeast-1#/stacks/create/review?templateURL=https://YOUR-CODE-BUCKET.s3.ap-southeast-1.amazonaws.com/template.yaml&stackName=dva-lab-files&param_CodeBucket=YOUR-CODE-BUCKET&param_BucketName=YOUR-BUCKET-stack
```

::: python
2. Both buckets are already filled in. Keep `lambda_function.lambda_handler` and `python3.13`.
:::

::: node
2. Both buckets are already filled in. Choose `index.handler` and `nodejs24.x`.
:::

3. Under **Permissions**, select `dva-lab-cfn-role`.
4. Read the boxes at the end, tick them, and choose **Create stack**.
5. Open the **Resources** tab, and refresh it until everything is complete. It takes about two minutes.

![Seven resources. SAM added the roles and the permission for S3.](images/s3/stack-resources.webp)

### Step 10.4: Try it

Wait five minutes, as in Step 5.3. Then upload `march.csv` to a folder `incoming` in the new bucket. A report appears in `reports`.

- [ ] The stack is complete, and a report was written
- [ ] You can explain the circular dependency

## When something goes wrong

| What you see | Likely cause | What to do |
| --- | --- | --- |
| `BucketAlreadyExists` | Someone else has the name | Choose another random ending |
| 403 `AccessDenied` | No permission, a deny, or a missing object | Follow the questions in Level 9 |
| 403 `SignatureDoesNotMatch` | The method, key or a signed header differs | Send exactly the `Content-Type` that was signed |
| 403 `Request has expired` | The link or the signer's credentials are too old | Make a new link |
| 412 `PreconditionFailed` | The object already exists | Expected for a repeated event |
| `NoSuchKey` in the function, for a name with spaces | The key wasn't decoded | Decode it, with `+` as a space |
| `Unable to validate the following destination configurations` | S3 may not call the function | Choose the function from the list, so that the console adds the permission |
| The function never runs | The notification is only minutes old, or the filter doesn't match | Wait five minutes, upload again, and compare the key with the filter |
| CORS error in the browser | The origin, method or header isn't allowed | Compare it with the rule in Step 6.2 |
| The console refuses the CORS rule | It is inside `CORSRules` | Enter only the list |
| `BucketNotEmpty` | Files, old versions or delete markers are left | Choose **Empty** first |

## Clean up

Delete only what this lab created. Read the name on each page before you confirm, because a deletion can't be undone. If you skipped a level, skip its items here.

1. **Empty the buckets:** in S3, select your `dva-lab-files-` bucket, and choose **Empty**. Do the same for the bucket that ends in `-stack`, and for the `dva-lab-files-code-` bucket.

![Empty removes every object, old version and delete marker in this one bucket.](images/s3/empty-bucket.webp)

2. **Stack:** in CloudFormation, open `dva-lab-files`, and choose **Delete stack**. Wait until it has gone. It needs `dva-lab-cfn-role`, so don't delete that role first.
3. **Buckets:** delete your first bucket and the code bucket. The unfinished upload goes with the bucket.
4. **Functions:** in Lambda, delete `dva-lab-make-link` and `dva-lab-add-up`.
5. **Logs:** in CloudWatch, delete the log groups that start with `/aws/lambda/dva-lab-`, if they belong to this lab.
6. **Roles:** in IAM, delete `dva-lab-link-role`, `dva-lab-add-up-role` and `dva-lab-cfn-role`.
7. **CloudShell:** run `rm -rf ~/dva-s3`.

- [ ] No `dva-lab` bucket, function, role or stack is left
- [ ] You checked the billing page a day later

## Flashcards

- Does S3 have folders? :: No. Slashes are part of the key, and tools group keys by prefix.
- How are new objects encrypted by default? :: With SSE-S3, using keys that S3 manages.
- What does deleting an object without a version ID do in a versioned bucket? :: It adds a delete marker. Older versions stay.
- What can a presigned URL do? :: One action on one object until it expires, with the signer's permissions.
- A link was made for 7 days but failed after some hours. Why? :: It was signed with temporary credentials, which expired.
- Why must a function decode the key in an S3 event? :: It arrives URL-encoded, with spaces as `+`.
- How can a write succeed only if the object doesn't exist? :: Send `If-None-Match: *`. Otherwise S3 returns 412.
- How do you stop a function from starting itself through S3? :: Use a prefix filter, or write to a different bucket.
- When is multipart upload required? :: For objects above 5 GB. It is suggested from about 100 MB.
- What removes the parts of unfinished uploads? :: A lifecycle rule with `AbortIncompleteMultipartUpload`.
- Does CORS give access to a bucket? :: No. It only lets a browser make the request, which still needs permission.
- Why can a missing object return 403? :: The caller doesn't have `s3:ListBucket`, so S3 doesn't reveal that it is missing.

## Sources

- [Creating a bucket](https://docs.aws.amazon.com/AmazonS3/latest/userguide/create-bucket-overview.html)
- [Emptying a bucket](https://docs.aws.amazon.com/AmazonS3/latest/userguide/empty-bucket.html)
- [AWS CloudShell](https://docs.aws.amazon.com/cloudshell/latest/userguide/welcome.html)
- [Presigned URLs](https://docs.aws.amazon.com/AmazonS3/latest/userguide/using-presigned-url.html)
- [Uploading with presigned URLs](https://docs.aws.amazon.com/AmazonS3/latest/userguide/PresignedUrlUploadObject.html)
- [Conditional writes](https://docs.aws.amazon.com/AmazonS3/latest/userguide/conditional-writes.html)
- [Delete markers](https://docs.aws.amazon.com/AmazonS3/latest/userguide/DeleteMarker.html)
- [Event notifications](https://docs.aws.amazon.com/AmazonS3/latest/userguide/EventNotifications.html)
- [Event message structure](https://docs.aws.amazon.com/AmazonS3/latest/userguide/notification-content-structure.html)
- [Using Lambda with S3](https://docs.aws.amazon.com/lambda/latest/dg/with-s3.html)
- [CORS](https://docs.aws.amazon.com/AmazonS3/latest/userguide/cors.html)
- [Multipart upload](https://docs.aws.amazon.com/AmazonS3/latest/userguide/mpuoverview.html)
- [Multipart upload limits](https://docs.aws.amazon.com/AmazonS3/latest/userguide/qfacts.html)
- [Lifecycle transitions](https://docs.aws.amazon.com/AmazonS3/latest/userguide/lifecycle-transition-general-considerations.html)
- [Encryption with customer-provided keys](https://docs.aws.amazon.com/AmazonS3/latest/userguide/ServerSideEncryptionCustomerKeys.html)
- [Bucket naming rules](https://docs.aws.amazon.com/AmazonS3/latest/userguide/bucketnamingrules.html)
- [GetObject permissions](https://docs.aws.amazon.com/AmazonS3/latest/API/API_GetObject.html)
- [SAM S3 event](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/sam-property-function-s3.html)

## Question 1

**Domain:** Security
**Topic:** Presigned URLs

A Lambda function creates presigned download links that should work for 3 days. Users say that the links stop working on the same day. The links are created with an expiry of 259,200 seconds.

What is the cause?

- A. Presigned URLs can't last longer than 12 hours
- B. The bucket's CORS configuration has a short `MaxAgeSeconds`
- C. The links are signed with the function role's temporary credentials, which expire sooner
- D. A presigned URL can be used only once

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** A link stops working when the credentials that signed it expire, whatever its own expiry says. With the SDKs, the limit is 7 days; 12 hours is the console's limit. `MaxAgeSeconds` controls how long a browser remembers a preflight answer. A link can be used many times until it expires.

</details>

## Question 2

**Domain:** Troubleshooting and Optimization
**Topic:** S3 event notifications

A function makes a thumbnail of each image uploaded to a bucket and saves it in the same bucket. Soon after release, the number of invocations and the bill rise sharply, although few images are uploaded.

What should the developer do?

- A. Reduce the function's timeout
- B. Limit the notification to an `uploads/` prefix, and write thumbnails to another prefix
- C. Enable versioning on the bucket
- D. Send the notification to an SQS FIFO queue

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Each thumbnail is a new object, so it starts the function again in an endless loop. A prefix filter, or a separate bucket, breaks the loop. A shorter timeout may make each run cheaper, but they continue. Versioning doesn't affect which events are sent. FIFO queues aren't supported as S3 destinations, and a queue wouldn't end the loop.

</details>

## Question 3

**Domain:** Security
**Topic:** S3 encryption

An application's role allows `s3:GetObject` on `arn:aws:s3:::invoices/*`. It can read some objects, but gets `AccessDenied` for those encrypted with a customer managed KMS key. No bucket policy denies access.

What is missing?

- A. `s3:GetObjectAcl` on the objects
- B. `s3:ListBucket` on the bucket
- C. `kms:Encrypt` on the key
- D. `kms:Decrypt` on the key

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** To return an SSE-KMS object, S3 asks KMS to decrypt its data key on the caller's behalf, so the caller needs `kms:Decrypt`, and the key policy must allow it. `kms:Encrypt` doesn't help with reading. Reading an object doesn't need its ACL. `s3:ListBucket` affects whether a missing object gives a 404 or a 403, but these objects exist.

</details>

## Question 4

**Domain:** Development with AWS Services
**Topic:** Multipart upload

A mobile app uploads 8 GB videos to S3 over unreliable networks. Uploads often fail near the end and start again. The storage bill also grows faster than the number of finished videos.

Which TWO actions should the developer take? (Select TWO.)

- A. Use multipart upload, and retry only the failed parts
- B. Use a single PUT request with a longer timeout
- C. Add a lifecycle rule that aborts incomplete multipart uploads
- D. Store the videos in S3 Glacier Deep Archive
- E. Turn on Block Public Access

<details>
<summary>Answer</summary>

**Answer:** A, C

**Explanation:** Multipart upload is required above 5 GB and repeats only what failed. Parts of abandoned uploads are stored and charged until they are aborted, which a lifecycle rule can do. A single PUT is limited to 5 GB. A different storage class doesn't make uploads reliable or remove abandoned parts. Block Public Access is about access.

</details>

## Question 5

**Domain:** Development with AWS Services
**Topic:** Idempotency

S3 sometimes sends the same event twice, and two copies of a function then create a result for the same file. The developer wants the second write to be refused, with the least extra infrastructure.

What should the developer do?

- A. Write the result with the header `If-None-Match: *`, using a key based on the file and its version
- B. Check with `HeadObject` that the result is missing, and then write it
- C. Set the function's reserved concurrency to 1
- D. Add a DynamoDB table that stores a lock for every file

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The conditional write is checked by S3 itself, so only one write succeeds, and the other gets an error. With `HeadObject`, both copies can see that nothing is there and then both write. A concurrency of 1 stops overlaps, but the repeated event would still run and overwrite the result. A lock table can work, but it adds infrastructure.

</details>
