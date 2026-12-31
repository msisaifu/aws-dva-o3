# IAM and STS lab in the AWS console

**Domains:** Security, Development with AWS Services, Troubleshooting and Optimization

This is the console version of the IAM lab. Two teams, red and blue, share one S3 bucket, and nobody may see the other team's files. You build the roles by clicking, with a real screenshot of each important screen. **Every level starts with the theory, then you do it in the console.** All the code is in **Python and Node.js**.

```flow
**Levels 1 to 3:** roles, least privilege, and explicit denies
**Levels 4 to 6:** narrow one session, use tags, and set a limit
**Level 7:** a function that switches roles for each team
**Levels 8 to 9:** outside companies, other accounts, and a template
```

The levels have the same numbers and topics as in the [CLI version](iam.html). Doing both is good practice, but clean up one before you start the other, because they use the same names. Every level ends with a checklist, which is a good place to stop.

## Objectives

- [ ] Explain the two sides of a role, and switch to one
- [ ] Write a least-privilege policy, and choose the right resource ARN
- [ ] Read an `AccessDenied` message and find the policy that caused it
- [ ] Test a policy without making the real request
- [ ] Use session policies, session tags and permissions boundaries
- [ ] Assume a role from code
- [ ] Protect a role with an external ID

## Level 0: Get ready

### What you need

- An AWS account that you use for learning, never one that runs real systems
- An IAM identity with administrator access in that account, because this lab creates roles and policies. Don't use the root user. The root user can't switch roles.
- A web browser. A few tests need commands, and you run them in **AWS CloudShell**, a terminal inside the console. You install nothing.
- For Level 9 only, a way to make a zip file on your computer

> **Choose your language** with the tabs on any code block: Python or Node.js. Only Levels 7 and 9 contain code.

> **Cost:** IAM, STS and CloudShell are free. The lab stores a few tiny files in S3 and runs a function a few times, so it costs almost nothing.

### Step 0.1: Choose your Region

1. Sign in to the AWS console.
2. Open the Region menu at the top right, and choose **Asia Pacific (Singapore)**, `ap-southeast-1`. IAM itself is global, so its pages show **Global** there.

The screenshots were taken in December 2026. AWS changes the console often, so a button may have moved. In the pictures and the text, `111122223333` stands for your account number, and `YOUR-BUCKET` for your bucket's name. **Replace both with your own.**

### Step 0.2: Create the bucket and three files

1. On your computer, make three small text files: `red/plan.txt` with the text `red plan`, `red/budget.txt` with `red budget`, and `blue/plan.txt` with `blue plan`. Use two folders, `red` and `blue`.
2. In **S3**, choose **Create bucket**. The name must be unique in the world, so use `dva-lab-teams-` and some random letters and digits. Keep every other setting, and create it.

![Only the name matters. Yours has other letters at the end.](images/iam/bucket.webp)

3. Open the bucket, choose **Upload**, then **Add folder**. Add `red`, then `blue`, and upload.

![The two red files, ready to upload.](images/iam/upload.webp)

- [ ] The bucket has a `red/` folder with two files, and a `blue/` folder with one

## Level 1: A role that can do nothing

**Goal:** use a role, and see that being trusted isn't the same as being allowed.

### Theory: The two sides of a role

An IAM **user** has long-term credentials. A **role** has none. Somebody **assumes** it, and AWS Security Token Service (STS) hands out temporary credentials: an access key ID, a secret access key and a session token.

| Side of a role | Question it answers |
| --- | --- |
| **Trust policy** | Who may assume this role? |
| **Permissions policies** | What may the role do? |

While you use a role, you have **only** its permissions, not your own as well. Nothing is allowed until a policy allows it. This is an **implicit deny**.

### Step 1.1: Create the role

1. In **IAM**, open **Roles**, and choose **Create role**.
2. Choose **AWS account**, and keep **This account**. Choose **Next**.

![The trusted entity answers the first question: who may assume the role?](images/iam/trust-account.webp)

3. Select no policy, and choose **Next**.
4. Name the role `dva-lab-reader`, and read the trust policy on the page. Then choose **Create role**.

![The trust policy names your account. Below it, the page says that no permissions were added.](images/iam/role-review.webp)

The account number as principal means **the whole account**: any identity in it whose own policy allows `sts:AssumeRole` on this role. Yours does, because you are an administrator. In other policies you will see the same thing written as `arn:aws:iam::111122223333:root`. That doesn't mean the root user either.

![A role with trust, and no permissions policy.](images/iam/role-empty.webp)

### Step 1.2: Switch to it

1. On the role's page, open the **Link to switch roles in console**. You can also open the account menu at the top right, and choose **Switch role**.
2. Enter your account number and `dva-lab-reader`, and choose **Switch Role**.

![The console calls AssumeRole for you.](images/iam/switch-role.webp)

3. The top right now shows the role's name. Open **S3**, then your bucket's address: `https://ap-southeast-1.console.aws.amazon.com/s3/buckets/YOUR-BUCKET?prefix=red/`.

![An administrator is behind this session, but the role can't list anything.](images/iam/list-refused.webp)

4. Open the account menu again, and choose **Switch back**.

![Switch back returns to your own permissions.](images/iam/switch-back.webp)

> **Always check the name at the top right** before you change anything. In the next steps you need your own identity to edit the role.

- [ ] You switched to the role, and it could do nothing
- [ ] You can name the two sides of a role

> **Exam link:** a role gives temporary credentials, and a session lasts 1 hour by default. You can ask for 15 minutes up to the role's maximum, which is at most 12 hours.

## Level 2: Exactly enough

**Goal:** let the role list and read the red files, and nothing else.

### Theory: Actions need the right resource

A permissions policy is a list of **statements**. Each has an **effect**, some **actions**, some **resources** and, if you like, **conditions**. An action works only on its own type of resource:

| Action | Works on | ARN |
| --- | --- | --- |
| `s3:ListBucket` | The bucket | `arn:aws:s3:::YOUR-BUCKET` |
| `s3:GetObject` | An object | `arn:aws:s3:::YOUR-BUCKET/red/*` |

If the ARN is of the wrong type, the statement is valid but never matches. This is one of the most common IAM mistakes, so you will make it on purpose.

### Step 2.1: A policy with a common mistake

1. Open the role `dva-lab-reader`. Choose **Add permissions**, then **Create inline policy**.
2. Choose **JSON**, and replace everything with this:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["s3:ListBucket", "s3:GetObject"],
      "Resource": "arn:aws:s3:::YOUR-BUCKET/red/*"
    }
  ]
}
```

![One statement for both actions. It looks right.](images/iam/policy-wrong.webp)

3. Choose **Next**, and name the policy `read-red`. Read the blue message before you go on.

![The console already knows that part of this policy does nothing.](images/iam/policy-warning.webp)

4. Choose **Create policy** anyway.

### Step 2.2: Set up a test bench

The S3 pages of the console send several requests at once, so they can't show you what **one** action does. For exact tests, open **CloudShell** with the terminal icon at the top. It has the AWS CLI, and it uses your own identity.

Paste this block. Use your bucket's name in the second line:

```bash
mkdir -p ~/dva-iam && cd ~/dva-iam
export AWS_PAGER="" BUCKET=YOUR-BUCKET
export ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
cat > session.sh <<'END'
#!/bin/bash
umask 077
rm -f session.env
role="dva-lab-$1"
shift
keys=$(aws sts assume-role --role-arn "arn:aws:iam::${ACCOUNT_ID}:role/$role" \
  --role-session-name lab "$@" --output text \
  --query "Credentials.[AccessKeyId, SecretAccessKey, SessionToken]") || exit 1
read -r key secret token <<< "$keys"
cat > session.env <<EOF
export AWS_ACCESS_KEY_ID="$key"
export AWS_SECRET_ACCESS_KEY="$secret"
export AWS_SESSION_TOKEN="$token"
EOF
echo "session ready: $role"
END
cat > as.sh <<'END'
#!/bin/bash
unset AWS_PROFILE
source session.env
"$@"
END
cat > read.sh <<'END'
#!/bin/bash
aws s3api get-object --bucket "$BUCKET" --key "$1" file.txt > /dev/null && cat file.txt
END
cat > list.sh <<'END'
#!/bin/bash
aws s3api list-objects-v2 --bucket "$BUCKET" --prefix "$1" --query "Contents[].Key" --output text
END
chmod +x *.sh
```

`session.sh` does what **Switch role** does: it assumes a role and keeps the three values. `as.sh` runs one command with them. If CloudShell closes later, run the first three lines again.

Assume the role:

```bash
./session.sh reader
```

Check who you are now:

```bash
./as.sh aws sts get-caller-identity
```

Read a red file:

```bash
./as.sh ./read.sh red/plan.txt
```

Try to list the red files:

```bash
./as.sh ./list.sh red/
```

The identity is now `assumed-role/dva-lab-reader/lab`: the role and the name of the session. Reading works. Listing fails, although `s3:ListBucket` is in the policy:

```text
User: arn:aws:sts::111122223333:assumed-role/dva-lab-reader/lab is not authorized to perform:
s3:ListBucket on resource: "arn:aws:s3:::YOUR-BUCKET"
because no identity-based policy allows the s3:ListBucket action
```

The message names **who**, **which action**, **which resource** and **which kind of policy**. The resource is the bucket itself, and our policy never mentions it. The console shows such messages too. This one appeared when the role tried to open IAM:

![The same four facts in a console message.](images/iam/denied-message.webp)

### Step 2.3: Correct it

On the role's page, open `read-red`, choose **Edit**, and replace everything with this. Then choose **Next** and **Save changes**.

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "s3:ListBucket",
      "Resource": "arn:aws:s3:::YOUR-BUCKET",
      "Condition": { "StringLike": { "s3:prefix": "red/*" } }
    },
    {
      "Effect": "Allow",
      "Action": "s3:GetObject",
      "Resource": "arn:aws:s3:::YOUR-BUCKET/red/*"
    }
  ]
}
```

![Two statements: one for the bucket, one for the objects.](images/iam/policy-right.webp)

The warning is gone. Test again in CloudShell:

```bash
./as.sh ./list.sh red/
```

Try to list the blue files:

```bash
./as.sh ./list.sh blue/
```

Try to read a blue file:

```bash
./as.sh ./read.sh blue/plan.txt
```

The red files are listed, and both blue requests are refused. You didn't need a new session, because AWS checks the role's policies on **every request**. The **condition** limits which prefix may be listed, because the bucket's ARN alone can't say that.

- [ ] Red works, and blue doesn't
- [ ] You know which ARN `ListBucket` needs, and which one `GetObject` needs

> **Exam link:** "can download, but listing returns `AccessDenied`" means that `s3:ListBucket` is missing on the **bucket's** ARN, the one without `/*`.

## Level 3: Deny, and test without trying

**Goal:** block one file, and predict decisions before they happen.

### Theory: How AWS decides

```flow
Does any policy that applies say **Deny**?
Yes: denied, whatever else is allowed | No: keep going
Do the boundary and session policy, if there are any, allow it?
No: denied | Yes: keep going
Does a policy **allow** it?
Yes: **allowed** | No: denied
```

An **explicit deny** always wins. Adding another allow never fixes it: you have to change or remove the deny. Two tools help you before anything happens:

- The **policy simulator** tells you what your policies **would** do.
- **IAM Access Analyzer** checks a policy for mistakes. It can also write one from CloudTrail activity, and find resources that are shared outside your account.

### Step 3.1: Let AWS review a risky policy

1. On the role's page, choose **Add permissions**, then **Create inline policy**, then **JSON**.
2. Type this, but **don't save it**:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    { "Effect": "Allow", "Action": "iam:PassRole", "Resource": "*" }
  ]
}
```

3. Below the editor, open **Security**.

![Access Analyzer reviews the policy while you type.](images/iam/passrole.webp)

Anyone with **`iam:PassRole`** on `*` could create a function with a powerful role, and act through it. Always name the roles that may be passed.

### Step 3.2: Add an explicit deny

Replace the text with this policy, choose **Next**, name it `protect-budget`, and create it:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Deny",
      "Action": "s3:*",
      "Resource": "arn:aws:s3:::YOUR-BUCKET/red/budget.txt"
    }
  ]
}
```

### Step 3.3: Ask the simulator

1. On the role's page, choose **Simulate**. It opens the policy simulator with this role and its policies.
2. Choose **Add actions**, then the service **S3**. Search for `GetObject`, tick it, and choose **Add actions**.
3. In the table, choose the value under **Resource**. Choose **Specific**, then the type **object**, and enter `arn:aws:s3:::YOUR-BUCKET/red/budget.txt`. Save.
4. If the page has a switch for **Service control policies**, turn it off, so that you see only your own policies.
5. Choose **Simulate**.

![An explicit deny, without sending one request to S3.](images/iam/explicit-deny.webp)

6. Change the resource to `red/plan.txt`, then to `blue/plan.txt`, and simulate each. The first is allowed. The second is denied too, but only because nothing allows it.

> The simulator used to be a separate website, `policysim.aws.amazon.com`. AWS retires it on 31 March 2027, so older guides may show it.

Now compare with the real thing:

```bash
./as.sh ./read.sh red/budget.txt
```

The message ends with `with an explicit deny in an identity-based policy`.

- [ ] You can explain the difference between the two kinds of deny
- [ ] You tested a decision without making the request

> **Exam link:** "test a policy without affecting anything" is the policy simulator. "Find resources shared with other accounts" or "generate a policy from activity" is IAM Access Analyzer.

## Level 4: Narrow one session

**Goal:** give away less than the role allows, for a short time.

### Theory: Session policies

Sometimes a role allows more than one task needs. You can pass a **session policy** with `AssumeRole`. The session then gets only what the role **and** the session policy both allow.

| | Role's policies | Session policy | Session |
| --- | --- | --- | --- |
| Read the red plan | Allow | Allow | **Allowed** |
| List the red files | Allow | Nothing | Denied |
| Read the blue plan | Nothing | Allow | Denied |

A session policy **never adds** a permission. The console's **Switch role** page can't pass one, so this level runs in CloudShell.

### Step 4.1: Pass a session policy

Write a session policy for one red and one blue file:

```bash
cat > one-file.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "s3:GetObject",
      "Resource": [
        "arn:aws:s3:::${BUCKET}/red/plan.txt",
        "arn:aws:s3:::${BUCKET}/blue/plan.txt"
      ]
    }
  ]
}
EOF
```

Start a session with it, for 15 minutes:

```bash
./session.sh reader --policy file://one-file.json --duration-seconds 900
```

Read the red plan:

```bash
./as.sh ./read.sh red/plan.txt
```

Try to list the red files:

```bash
./as.sh ./list.sh red/
```

Try to read the blue plan:

```bash
./as.sh ./read.sh blue/plan.txt
```

Ask for a session of two hours:

```bash
./session.sh reader --duration-seconds 7200
```

- The red plan works.
- Listing fails with `because no session policy allows the s3:ListBucket action`. The kind of policy is different this time.
- The blue plan fails too, because the role doesn't allow it.
- The last command is refused: `The requested DurationSeconds exceeds the MaxSessionDuration set for this role`.

You can see that limit on the role's page, under **Maximum session duration**. **Edit** beside **Summary** raises it to at most 12 hours. Leave it at 1 hour.

- [ ] You can explain why the blue file failed
- [ ] You found the role's maximum session duration

> **Exam link:** "give each caller less than the role allows, without creating more roles" is a session policy.

## Level 5: One role for every team

**Goal:** replace a role for each team with a single role that uses tags.

### Theory: Attribute-based access control

With 50 teams, you don't want 50 almost equal roles. Put the team's name on the **session** as a tag, and let one policy compare. This is **attribute-based access control** (ABAC).

`${aws:PrincipalTag/team}` is a **policy variable**. AWS replaces it with the session's tag for each request. Two things have to be in the **trust policy**:

- `sts:TagSession`, because passing a tag is a separate action
- A condition on `aws:RequestTag/team`. Without it, a caller could choose any value, and the whole idea would be unsafe.

### Step 5.1: Create the role

1. In IAM, choose **Create role**, then **Custom trust policy**. Replace everything with this:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": { "AWS": "arn:aws:iam::111122223333:root" },
      "Action": ["sts:AssumeRole", "sts:TagSession"],
      "Condition": { "StringEquals": { "aws:RequestTag/team": ["red", "blue"] } }
    }
  ]
}
```

![Only sessions tagged red or blue may start.](images/iam/trust-tags.webp)

2. Choose **Next**, then **Create inline policy**, and replace everything with this:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "s3:ListBucket",
      "Resource": "arn:aws:s3:::YOUR-BUCKET",
      "Condition": { "StringLike": { "s3:prefix": "${aws:PrincipalTag/team}/*" } }
    },
    {
      "Effect": "Allow",
      "Action": "s3:GetObject",
      "Resource": "arn:aws:s3:::YOUR-BUCKET/${aws:PrincipalTag/team}/*"
    }
  ]
}
```

![The same policy serves every team, present and future.](images/iam/team-policy.webp)

3. Choose **Next**. Name the role `dva-lab-team`, and change the inline policy's name to `own-files`. Create the role.

### Step 5.2: Two sessions, two views

**Switch role** can't pass tags, so use CloudShell:

Start a session for the red team:

```bash
./session.sh team --tags Key=team,Value=red
```

List the red files:

```bash
./as.sh ./list.sh red/
```

Try to read the blue plan:

```bash
./as.sh ./read.sh blue/plan.txt
```

Start a session for the blue team:

```bash
./session.sh team --tags Key=team,Value=blue
```

Read the blue plan again:

```bash
./as.sh ./read.sh blue/plan.txt
```

Ask for a team that isn't allowed:

```bash
./session.sh team --tags Key=team,Value=admin
```

Ask for a session without a tag:

```bash
./session.sh team
```

The same role shows red files to one session and blue files to the other. The last two commands fail. The one with `admin` isn't authorised for `sts:TagSession`, and the one without a tag isn't authorised for `sts:AssumeRole`.

- [ ] One policy served both teams
- [ ] You know why the trust policy must check the tag

> **Exam link:** "many teams or projects, and new ones shouldn't need new policies" means ABAC, with `aws:PrincipalTag` compared to a path or to `aws:ResourceTag`.

## Level 6: Set a limit

**Goal:** cap what a role can ever do, whatever policies somebody adds.

### Theory: Permissions boundaries

A **permissions boundary** is a managed policy that sets the maximum for one role or user. It grants nothing by itself. The role gets only what its own policies **and** the boundary both allow.

| Request | Role's policy | Boundary | Result |
| --- | --- | --- | --- |
| List buckets | Allows | Allows | Allowed |
| List queues | Allows | Doesn't | Denied: `because no permissions boundary allows` |
| Read a file | Doesn't | Allows | Denied: `because no identity-based policy allows` |

### Step 6.1: Create the boundary

1. In IAM, open **Policies**, and choose **Create policy**, then **JSON**. Use this:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    { "Effect": "Allow", "Action": ["s3:*", "logs:*"], "Resource": "*" }
  ]
}
```

2. Choose **Next**, name it `dva-lab-boundary`, and create it.

![A boundary is an ordinary managed policy. How you attach it makes the difference.](images/iam/boundary-policy.webp)

### Step 6.2: Create a role inside it

1. Create a role. Choose **AWS account** and **This account**, then **Next**.
2. Choose **Create inline policy**, and use this:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    { "Effect": "Allow", "Action": ["s3:ListAllMyBuckets", "sqs:ListQueues"], "Resource": "*" }
  ]
}
```

3. Below the editor, open **Set permissions boundary**. Choose **Use a permissions boundary to control the maximum role permissions**, search for `dva-lab-boundary`, and select it.

![The boundary is chosen separately from the role's own policies.](images/iam/boundary-choice.webp)

4. Choose **Next**. Name the role `dva-lab-limited`, and the inline policy `generous`. Create the role.

![The role's page lists its policy and its boundary in two places.](images/iam/boundary-role.webp)

### Step 6.3: Check the table

Start a session:

```bash
./session.sh limited
```

Count the buckets:

```bash
./as.sh aws s3api list-buckets --query "length(Buckets)"
```

Try to list the queues:

```bash
./as.sh aws sqs list-queues
```

Try to read a file:

```bash
./as.sh ./read.sh red/plan.txt
```

The results match the three rows of the table above.

Boundaries let you delegate safely. A developer may create roles, but only roles that carry your boundary. A policy for that developer looks like this. You don't have to create it:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "iam:CreateRole",
      "Resource": "*",
      "Condition": {
        "ArnLike": { "iam:PermissionsBoundary": "arn:aws:iam::*:policy/dva-lab-boundary" }
      }
    }
  ]
}
```

A complete version also stops the developer from removing the boundary or changing its policy.

- [ ] You can predict each row of the table
- [ ] You can say how a boundary differs from a normal policy

> **Exam link:** "developers must create roles, but never exceed certain permissions" means a permissions boundary. The same limit for whole accounts is a **service control policy** in AWS Organizations.

## Level 7: Let your code switch roles

**Goal:** a function that serves both teams, and can't mix them up.

### Theory: Roles in code

A Lambda function gets credentials from its **execution role**. This function's own role can't read any files. For each request it assumes `dva-lab-team` with the right tag. If the code has a bug and asks for the wrong file, IAM still refuses.

```flow
Request for the red team
The function calls `AssumeRole` with the tag `team=red`
A new S3 client uses those **temporary credentials**
A red file: allowed | A blue file: **AccessDenied**
```

A role that assumes another role is called **role chaining**, and such a session lasts **1 hour at most**.

### Step 7.1: Create the function's role

1. In IAM, create a role. Keep **AWS service**, and choose **Lambda** as the use case.

![This time a service is trusted, not an account.](images/iam/lambda-trust.webp)

2. Choose **Next**, search for `AWSLambdaBasicExecutionRole`, and tick it. It allows writing logs, and nothing else.
3. Name the role `dva-lab-team-files-role`, and create it.

### Step 7.2: Create the function

1. In **Lambda**, choose **Create function**, and name it `dva-lab-team-files`.

::: python
2. Choose the runtime **Python 3.13**.
:::

::: node
2. Choose the runtime **Node.js 24.x**.
:::

3. Open **Additional settings**. Turn on **ARM64 architecture**.
4. Turn on **Custom execution role**. In the panel, choose **Use existing role**, select `dva-lab-team-files-role`, and save. **Don't skip this**, or the console may create a role that can use most AWS services.

![Our narrow role is chosen, instead of an automatic one.](images/iam/function-role.webp)

5. Create the function. You passed a role to a service just now. That needs `iam:PassRole` as well as `lambda:CreateFunction`. An administrator has both, but a developer or a pipeline often misses the first.

### Step 7.3: Add the code

::: python
On the **Code** tab, replace everything in `lambda_function.py` with this, and choose **Deploy**:

```python
import os

import boto3
from botocore.exceptions import ClientError

BUCKET, ROLE_ARN = os.environ["BUCKET"], os.environ["ROLE_ARN"]
sts = boto3.client("sts")


def s3_for(team):
    keys = sts.assume_role(
        RoleArn=ROLE_ARN,
        RoleSessionName=f"team-{team}",
        DurationSeconds=900,
        Tags=[{"Key": "team", "Value": team}],
    )["Credentials"]
    return boto3.client(
        "s3",
        aws_access_key_id=keys["AccessKeyId"],
        aws_secret_access_key=keys["SecretAccessKey"],
        aws_session_token=keys["SessionToken"],
    )


def lambda_handler(event, context):
    team, key = event["team"], event.get("key")
    try:
        s3 = s3_for(team)
        if key:
            file = s3.get_object(Bucket=BUCKET, Key=key)
            return {"key": key, "text": file["Body"].read().decode().strip()}
        page = s3.list_objects_v2(Bucket=BUCKET, Prefix=f"{team}/")
        return {"team": team, "files": [item["Key"] for item in page.get("Contents", [])]}
    except ClientError as error:
        if error.response["Error"]["Code"] != "AccessDenied":
            raise
        print(error)
        return {"problem": "access denied"}
```
:::

::: node
On the **Code** tab, replace everything in `index.mjs` with this, and choose **Deploy**:

```javascript
import { GetObjectCommand, ListObjectsV2Command, S3Client } from "@aws-sdk/client-s3";
import { AssumeRoleCommand, STSClient } from "@aws-sdk/client-sts";

const { BUCKET: Bucket, ROLE_ARN: RoleArn } = process.env;
const sts = new STSClient();

const s3For = async (team) => {
  const { Credentials } = await sts.send(
    new AssumeRoleCommand({
      RoleArn,
      RoleSessionName: `team-${team}`,
      DurationSeconds: 900,
      Tags: [{ Key: "team", Value: team }],
    }),
  );
  return new S3Client({
    credentials: {
      accessKeyId: Credentials.AccessKeyId,
      secretAccessKey: Credentials.SecretAccessKey,
      sessionToken: Credentials.SessionToken,
    },
  });
};

export const handler = async ({ team, key }) => {
  try {
    const s3 = await s3For(team);
    if (key) {
      const { Body } = await s3.send(new GetObjectCommand({ Bucket, Key: key }));
      return { key, text: (await Body.transformToString()).trim() };
    }
    const { Contents = [] } = await s3.send(new ListObjectsV2Command({ Bucket, Prefix: `${team}/` }));
    return { team, files: Contents.map(({ Key }) => Key) };
  } catch (error) {
    if (error.name !== "AccessDenied") throw error;
    console.log(error.message);
    return { problem: "access denied" };
  }
};
```
:::

Then open **Configuration**:

1. Under **General configuration**, set the memory to 256 MB and the timeout to 30 seconds.
2. Under **Environment variables**, add these two:

| Key | Value |
| --- | --- |
| `BUCKET` | Your bucket's name |
| `ROLE_ARN` | `arn:aws:iam::111122223333:role/dva-lab-team` |

The function takes the team from the request to keep the lab short. In a real system, take it from a **verified token**, never from something that the caller can type.

### Step 7.4: Allow the switch

1. On the **Test** tab, enter `{"team": "red"}` as the event, and choose **Test**. The answer is `{"problem": "access denied"}`.

The team role trusts the account, but the function's role has no permission to assume it. With a trust in the whole account, **both sides** must say yes.

2. In IAM, open `dva-lab-team-files-role`, and add this inline policy. Name it `switch`:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["sts:AssumeRole", "sts:TagSession"],
      "Resource": "arn:aws:iam::111122223333:role/dva-lab-team"
    }
  ]
}
```

3. Wait about ten seconds, and test these events:

| Event | You should see |
| --- | --- |
| `{"team": "red"}` | The two red files |
| `{"team": "blue", "key": "blue/plan.txt"}` | `blue plan` |
| `{"team": "blue", "key": "red/plan.txt"}` | `access denied` |
| `{"team": "green"}` | `access denied` |

![The blue team asks for a red file. The code never checks that, and IAM refuses.](images/iam/test-denied.webp)

`green` is refused by the trust policy. Our code asks STS on every call. A busy function would keep each team's credentials until shortly before they expire.

- [ ] The function read files that its own role can't read
- [ ] You can name the two permissions that the switch needed

> **Exam link:** an SDK looks for credentials in a fixed order and stops at the first it finds: code, environment variables, then profiles and roles. Old keys in environment variables therefore win over a role on EC2. In your code, never write keys. Let the SDK find the role.

## Level 8: Outsiders and other accounts

**Goal:** let another company use a role, without letting it be tricked.

### Theory: The confused deputy

A monitoring company has many customers. Each customer creates a role that trusts the company. Another customer could give the company **your** role's ARN and see your data. This is the **confused deputy** problem. The company therefore gives each customer a different **external ID**, and you demand yours in the trust policy.

An external ID isn't a password, and AWS doesn't treat it as a secret.

### Step 8.1: Require an external ID

1. Create a role. Choose **AWS account**. We play both companies here, so keep **This account**. In real life, choose **Another AWS account**, and enter the company's number.
2. Tick **Require external ID**, and enter `customer-4711`.

![The console warns you that Switch Role can't send an external ID.](images/iam/external-id.webp)

3. Choose **Next** twice, without adding a policy. Name the role `dva-lab-partner`, and create it. The trust policy now has a condition on `sts:ExternalId`.

Test it in CloudShell:

Try without an external ID:

```bash
./session.sh partner
```

Try with the wrong one:

```bash
./session.sh partner --external-id customer-9999
```

Use the right one:

```bash
./session.sh partner --external-id customer-4711
```

Only the last one works.

### Step 8.2: Read the refusal in the console

The messages of the first two commands end with an address. Open one of them in the same browser.

![AWS explains one refused request: who asked, for what, and the values that were compared.](images/iam/authorization-details.webp)

The result is an **implicit deny**, because no statement matched. Under **Evaluation details** you find the values of this request that conditions can use.

### Step 8.3: Compare the ways to share

| You want | Use | Who must allow it |
| --- | --- | --- |
| Another account works in yours | A role that trusts that account | Your trust policy **and** the caller's own policy |
| Another account reads one bucket, queue or key | A resource-based policy that names the account | That policy **and** the caller's own policy |
| An AWS service reaches your resource | A resource-based policy with a `Service` principal | That policy, with `aws:SourceArn` or `aws:SourceAccount` |
| GitHub or another system without AWS keys | A role with an OpenID Connect provider | The trust policy, limited to your repository |

In the **same** account, one allow is usually enough: from the identity's policy or from the resource's. **Across** accounts, both are needed. KMS keys and role trust policies always have a say.

- [ ] You can explain the confused deputy in your own words
- [ ] You know when both sides must allow a request

> **Exam link:** "a third party needs access to our account" means a role with an external ID, never an IAM user with keys.

## Level 9: Rebuild it from a template

**Goal:** describe the team role, the limit and the function in one file.

### Theory: IAM in templates

You can't review clicks or repeat them exactly. **AWS SAM** describes the system in a template, and **AWS CloudFormation** creates it as one **stack**. For IAM, three things are special:

- SAM creates the function's role by itself, and calls it `TeamFilesRole`: the function's name plus `Role`.
- `${!aws:PrincipalTag/team}` has an exclamation mark because it is inside `!Sub`. It tells CloudFormation to leave the variable for IAM.
- You must confirm that a template may create roles. The CLI calls this `CAPABILITY_IAM`, or `CAPABILITY_NAMED_IAM` if the roles have fixed names.

### Step 9.1: Prepare the files

::: python
On your computer, save the code of Step 7.3 as `lambda_function.py`, and put it into a zip file called `team_files.zip`. The file must be at the top of the zip, not in a folder.
:::

::: node
On your computer, save the code of Step 7.3 as `index.mjs`, and put it into a zip file called `team_files.zip`. The file must be at the top of the zip, not in a folder.
:::

Save this as `template.yaml`:

```yaml
AWSTemplateFormatVersion: "2010-09-09"
Transform: AWS::Serverless-2016-10-31
Description: DVA lab - one role for every team

Parameters:
  Runtime:
    Type: String
    Default: python3.13
    AllowedValues:
      - python3.13
      - nodejs24.x
  Handler:
    Type: String
    Default: lambda_function.lambda_handler
    AllowedValues:
      - lambda_function.lambda_handler
      - index.handler
  CodeBucket:
    Type: String

Resources:
  Files:
    Type: AWS::S3::Bucket

  Limit:
    Type: AWS::IAM::ManagedPolicy
    Properties:
      PolicyDocument:
        Version: "2012-10-17"
        Statement:
          - Effect: Allow
            Action: ["logs:*", "sts:AssumeRole", "sts:TagSession"]
            Resource: "*"

  TeamFiles:
    Type: AWS::Serverless::Function
    Properties:
      Runtime: !Ref Runtime
      Architectures: [arm64]
      CodeUri:
        Bucket: !Ref CodeBucket
        Key: code/team_files.zip
      Handler: !Ref Handler
      Timeout: 30
      MemorySize: 256
      PermissionsBoundary: !Ref Limit
      Environment:
        Variables:
          BUCKET: !Ref Files
          ROLE_ARN: !GetAtt TeamRole.Arn

  TeamRole:
    Type: AWS::IAM::Role
    Properties:
      AssumeRolePolicyDocument:
        Version: "2012-10-17"
        Statement:
          - Effect: Allow
            Principal:
              AWS: !Sub "arn:aws:iam::${AWS::AccountId}:root"
            Action: ["sts:AssumeRole", "sts:TagSession"]
            Condition:
              StringEquals:
                aws:RequestTag/team: [red, blue]
      Policies:
        - PolicyName: own-files
          PolicyDocument:
            Version: "2012-10-17"
            Statement:
              - Effect: Allow
                Action: s3:ListBucket
                Resource: !GetAtt Files.Arn
                Condition:
                  StringLike:
                    s3:prefix: "${aws:PrincipalTag/team}/*"
              - Effect: Allow
                Action: s3:GetObject
                Resource: !Sub "${Files.Arn}/${!aws:PrincipalTag/team}/*"

  Switch:
    Type: AWS::IAM::RolePolicy
    Properties:
      RoleName: !Ref TeamFilesRole
      PolicyName: switch
      PolicyDocument:
        Version: "2012-10-17"
        Statement:
          - Effect: Allow
            Action: ["sts:AssumeRole", "sts:TagSession"]
            Resource: !GetAtt TeamRole.Arn

Outputs:
  TeamFiles:
    Value: !Ref TeamFiles
```

In S3, open your bucket, and create a folder named `code`. Upload both files into it.

![Both files belong in the folder code.](images/iam/code-upload.webp)

### Step 9.2: Make a role for CloudFormation

Without its own role, the stack would use all of your permissions. Make a narrow role first.

1. In IAM, create a role. Keep **AWS service**, choose **CloudFormation**, and select the use case **CloudFormation** below it.
2. Choose **Create inline policy**, and use this:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "ReadTheCode",
      "Effect": "Allow",
      "Action": "s3:GetObject",
      "Resource": "arn:aws:s3:::dva-lab-teams-*/code/*"
    },
    {
      "Sid": "UseTheSamTransform",
      "Effect": "Allow",
      "Action": "cloudformation:CreateChangeSet",
      "Resource": "arn:aws:cloudformation:ap-southeast-1:aws:transform/Serverless-2016-10-31"
    },
    {
      "Sid": "ManageTheBucketAndFunction",
      "Effect": "Allow",
      "Action": ["s3:CreateBucket", "s3:DeleteBucket", "lambda:*"],
      "Resource": [
        "arn:aws:s3:::dva-lab-teams-*",
        "arn:aws:lambda:ap-southeast-1:*:function:dva-lab-teams-*"
      ]
    },
    {
      "Sid": "ManageTheRolesAndTheLimit",
      "Effect": "Allow",
      "Action": [
        "iam:CreateRole", "iam:DeleteRole", "iam:GetRole", "iam:PassRole",
        "iam:AttachRolePolicy", "iam:DetachRolePolicy", "iam:GetRolePolicy",
        "iam:PutRolePolicy", "iam:DeleteRolePolicy", "iam:TagRole", "iam:UntagRole",
        "iam:PutRolePermissionsBoundary", "iam:CreatePolicy", "iam:DeletePolicy",
        "iam:GetPolicy", "iam:GetPolicyVersion", "iam:ListPolicyVersions"
      ],
      "Resource": [
        "arn:aws:iam::*:role/dva-lab-teams-*",
        "arn:aws:iam::*:policy/dva-lab-teams-*"
      ]
    }
  ]
}
```

3. Name the role `dva-lab-cfn-role`, and the inline policy `build-the-stack`.

Every resource starts with `dva-lab-teams-`, because CloudFormation begins its names with the stack's name. `iam:PassRole` is limited in the same way.

### Step 9.3: Create the stack

1. Open this address, with your bucket's name in it. It is a **quick create** link, which fills in the form for you:

```text
https://ap-southeast-1.console.aws.amazon.com/cloudformation/home?region=ap-southeast-1#/stacks/create/review?templateURL=https://YOUR-BUCKET.s3.ap-southeast-1.amazonaws.com/code/template.yaml&stackName=dva-lab-teams
```

::: python
2. Enter your bucket's name as **CodeBucket**. Keep `lambda_function.lambda_handler` and `python3.13`.
:::

::: node
2. Enter your bucket's name as **CodeBucket**. Choose `index.handler` and `nodejs24.x`.
:::

3. Under **Permissions**, select `dva-lab-cfn-role`.

![CloudFormation acts with this role, and not with your permissions.](images/iam/stack-role.webp)

4. Read the three boxes at the end, tick them, and choose **Create stack**.

![The console's version of the capabilities. Never tick these for a template that you haven't read.](images/iam/stack-ack.webp)

5. Open the **Resources** tab, and refresh it until everything is complete. It takes about a minute.

![Six resources from one file, and four of them belong to IAM.](images/iam/stack-resources.webp)

6. In Lambda, open the new function, and test it with `{"team": "red"}`. The answer is an empty list, because the stack made its own empty bucket. An empty list is a success: the switch worked.

- [ ] The stack is complete, and its function answers
- [ ] You can explain the exclamation mark

> **Exam link:** `InsufficientCapabilities` in a deployment means that the template creates IAM resources and nobody confirmed it. Add `CAPABILITY_IAM` or `CAPABILITY_NAMED_IAM`.

## When something goes wrong

| What you see | Likely cause | What to do |
| --- | --- | --- |
| You can't edit anything in IAM | You are still using the lab role | Choose **Switch back** in the account menu |
| `because no identity-based policy allows` | The action or the resource ARN is missing | Compare the resource in the message with your policy |
| `with an explicit deny in` | A deny applies | Change the deny. Another allow won't help. |
| `because no session policy allows` | The session was narrowed | Change the policy passed to `AssumeRole` |
| `because no permissions boundary allows` | The boundary is too small | Extend the boundary, if you are allowed to |
| `not authorized to perform: sts:AssumeRole` | The trust policy, its conditions, or the caller's policy | Check all three |
| `not authorized to perform: sts:TagSession` | The trust policy or the caller lacks this action, or the tag's value isn't allowed | Compare the tag with the trust policy |
| The simulator says `Denied by AWS Organizations` | It included service control policies | Turn that switch off to see your own policies |
| `Service or use case is required` | Only the service is chosen, not the use case below it | Select the use case |
| The CloudShell scripts say `Invalid bucket name` | CloudShell started again and forgot the variables | Run the first three lines of Step 2.2 |
| `ExpiredToken` | The temporary credentials are too old | Run `./session.sh` again |
| A change has no effect yet | IAM needs a few seconds to spread it | Wait and try again |

## Clean up

Delete only what this lab created. Read the name in each box before you confirm, because a deletion can't be undone. Check first that the top right shows your own identity, not a lab role.

1. **Stack:** in CloudFormation, open `dva-lab-teams`, and choose **Delete stack**. Wait until it has gone. It needs `dva-lab-cfn-role`, so don't delete that role first. If you put files into the stack's own bucket, empty it before.
2. **Function:** in Lambda, delete `dva-lab-team-files`.
3. **Logs:** in CloudWatch, delete the log groups that start with `/aws/lambda/dva-lab-team`.
4. **Bucket:** in S3, empty your `dva-lab-teams-` bucket, then delete it.
5. **Roles:** in IAM, delete `dva-lab-reader`, `dva-lab-team`, `dva-lab-limited`, `dva-lab-partner`, `dva-lab-team-files-role` and `dva-lab-cfn-role`.
6. **Boundary:** in IAM, under **Policies**, delete `dva-lab-boundary`. This works only after `dva-lab-limited` is gone.
7. **CloudShell:** run `rm -rf ~/dva-iam`. The folder holds the last session's temporary credentials.

- [ ] No `dva-lab` role, policy, stack, function, log group or bucket is left
- [ ] The account menu shows your own identity

## Flashcards

- What are the two sides of a role? :: The trust policy says who may assume it. The permissions policies say what it may do.
- Which three values make up temporary credentials? :: The access key ID, the secret access key and the session token.
- Which ARN does `s3:ListBucket` need? :: The bucket's own ARN, without `/*`.
- What is an implicit deny? :: Nothing allows the request, so it is refused.
- What beats every allow? :: An explicit deny.
- Can a session policy add permissions? :: No. The session gets only what the role and the session policy both allow.
- What does a permissions boundary grant? :: Nothing. It sets the most that identity-based policies can allow.
- Which extra action do session tags need? :: `sts:TagSession`, in the trust policy and for the caller.
- What does an external ID prevent? :: The confused deputy problem, where a third party is tricked into using your role for someone else.
- How long can a role chaining session last? :: 1 hour at most.
- Which permission is needed to give a role to a service? :: `iam:PassRole` on that role.
- Which side must allow a cross-account request? :: Both the caller's policy and the resource's policy or trust policy.

## Sources

- [Switch to a role in the console](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_use_switch-role-console.html)
- [Quick create links for stacks](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/cfn-console-create-stacks-quick-create-links.html)
- [AWS CloudShell](https://docs.aws.amazon.com/cloudshell/latest/userguide/welcome.html)
- [How IAM evaluates policies](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_evaluation-logic.html)
- [Explicit and implicit denies](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_evaluation-logic_policy-eval-denyallow.html)
- [Access denied messages](https://docs.aws.amazon.com/IAM/latest/UserGuide/troubleshoot_access-denied.html)
- [AssumeRole](https://docs.aws.amazon.com/STS/latest/APIReference/API_AssumeRole.html)
- [Session tags](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_session-tags.html)
- [ABAC tutorial](https://docs.aws.amazon.com/IAM/latest/UserGuide/tutorial_attribute-based-access-control.html)
- [Permissions boundaries](https://docs.aws.amazon.com/IAM/latest/UserGuide/access_policies_boundaries.html)
- [The policy simulator](https://docs.aws.amazon.com/IAM/latest/UserGuide/access_policies_testing-policies.html)
- [Access Analyzer policy validation](https://docs.aws.amazon.com/IAM/latest/UserGuide/access-analyzer-policy-validation.html)
- [External IDs](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_create_for-user_externalid.html)
- [The confused deputy problem](https://docs.aws.amazon.com/IAM/latest/UserGuide/confused-deputy.html)
- [Credential providers in the SDKs](https://docs.aws.amazon.com/sdkref/latest/guide/standardized-credentials.html)

## Question 1

**Domain:** Troubleshooting and Optimization
**Topic:** IAM policy resources

A function's role allows `s3:GetObject` and `s3:ListBucket` on `arn:aws:s3:::app-data/*`. The function can download objects, but `ListObjectsV2` returns `AccessDenied`.

What should the developer change?

- A. Add `s3:ListObjectsV2` to the policy
- B. Allow `s3:ListBucket` on `arn:aws:s3:::app-data`
- C. Turn off Block Public Access on the bucket
- D. Add an explicit allow to the role's trust policy

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Listing is an action on the bucket, so the statement needs the bucket's ARN without `/*`. There is no IAM action called `s3:ListObjectsV2`. Block Public Access concerns public access, not a role in the account. A trust policy says who may assume the role, not what it may do.

</details>

## Question 2

**Domain:** Security
**Topic:** Permissions boundaries

A platform team wants developers to create roles for their own functions. No such role may ever get access beyond Amazon S3 and Amazon CloudWatch Logs, even if a developer attaches `AdministratorAccess`.

What meets the requirement?

- A. Allow `iam:CreateRole` only when a specific permissions boundary is attached
- B. Give the developers a session policy that allows S3 and CloudWatch Logs
- C. Ask developers to use IAM Access Analyzer before each release
- D. Add the developers to a group with read-only access to IAM

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The boundary caps whatever policies are attached later, and the condition makes it compulsory. A session policy narrows one session of the developer, not the roles they create. Access Analyzer reports problems but doesn't stop them. Read-only access to IAM means that developers can't create roles at all.

</details>

## Question 3

**Domain:** Security
**Topic:** Third-party access

A company lets an external cost-reporting service read billing data through an IAM role. The service uses the same AWS account for all its customers. The company wants to make sure that other customers of the service can't use it to reach the company's data.

What should the developer do?

- A. Create an IAM user for the service and rotate its keys every month
- B. Require MFA in the role's trust policy
- C. Reduce the role's maximum session duration to 1 hour
- D. Add a condition on `sts:ExternalId` to the role's trust policy

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** An external ID that is unique for each customer stops the service from being tricked into using this role for somebody else. Long-term keys are less safe than a role. An automated service can't enter an MFA code. A shorter session limits the time, not who is served.

</details>

## Question 4

**Domain:** Troubleshooting and Optimization
**Topic:** Policy evaluation

A role has a policy that allows `dynamodb:*` on a table. Its permissions boundary allows `s3:*` and `dynamodb:Query`. The role calls `PutItem` on the table and is refused.

Which TWO statements are correct? (Select TWO.)

- A. A second policy that allows `dynamodb:PutItem` on the role would solve the problem
- B. The role can query the table
- C. The role can use every S3 action, because the boundary allows it
- D. The boundary has to allow `dynamodb:PutItem` before the role can use it
- E. The refusal is an explicit deny

<details>
<summary>Answer</summary>

**Answer:** B, D

**Explanation:** The role gets the overlap of its policies and its boundary, which is `dynamodb:Query` only. More allows in the role's policies don't change the boundary. A boundary grants nothing, so S3 isn't available either. Nothing says `Deny`, so the refusal is implicit.

</details>

## Question 5

**Domain:** Development with AWS Services
**Topic:** Attribute-based access control

A SaaS application stores each tenant's files under a prefix with the tenant's ID. New tenants join every day. One Lambda function serves all of them, and IAM must stop it from reading another tenant's files.

Which solution needs the least maintenance?

- A. Create one role for each tenant when the tenant signs up
- B. Check the tenant's ID in the function's code before each request
- C. Let the function assume one role with a session tag, and use `${aws:PrincipalTag/tenant}` in the role's policy
- D. Create one bucket and one function for each tenant

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The policy variable is filled in from the session's tag, so one role and one policy serve every tenant. A role, bucket or function for each tenant means constant changes and runs into quotas. A check in code is useful, but it isn't IAM, and a bug would remove the protection.

</details>
