# IAM and STS lab: from zero to advanced

**Domains:** Security, Development with AWS Services, Troubleshooting and Optimization

In this lab two teams, red and blue, share one S3 bucket, and nobody may see the other team's files. You start with a role that can do nothing, and give it exactly what it needs. Then you deny, narrow, tag and limit it, and finally let a Lambda function act for either team. You will meet `AccessDenied` many times, and learn to read what it says. The code comes in **Python, Node.js and Rust**: choose the one you like.

```flow
**Levels 1 to 3:** roles, least privilege, and explicit denies
**Levels 4 to 6:** narrow one session, use tags, and set a limit
**Level 7:** a function that switches roles for each team
**Levels 8 to 9:** outside companies, other accounts, and AWS SAM
```

## Objectives

- [ ] Explain the two sides of a role, and assume one
- [ ] Write a least-privilege policy, and choose the right resource ARN
- [ ] Read an `AccessDenied` message and find the policy that caused it
- [ ] Test a policy without making the real request
- [ ] Use session policies, session tags and permissions boundaries
- [ ] Assume a role from code
- [ ] Protect a role with an external ID

## Level 0: Get ready

### What you need

- An AWS account that you use for learning, never one that runs real systems
- An IAM identity with administrator access in that account, because this lab creates roles and policies. Don't use the root user.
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

> **Cost:** IAM and STS are free. The lab stores three tiny files in S3 and runs one function a few times, so it costs almost nothing.

### Step 0.1: Make a folder and a settings file

```bash
mkdir -p ~/dva-iam-lab
cd ~/dva-iam-lab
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
echo "export BUCKET=dva-lab-teams-$(openssl rand -hex 5)" >> lab.env
source lab.env
```

Check which identity you are using:

```bash
aws sts get-caller-identity
```

If the ARN ends in `:root`, stop and switch to another identity.

> **Each time you open a new terminal**, run `cd ~/dva-iam-lab` and then `source lab.env`.

### Step 0.2: Create the bucket and three files

Create the bucket:

```bash
aws s3api create-bucket --bucket "$BUCKET" \
  --create-bucket-configuration "LocationConstraint=$AWS_REGION" --query Location
```

Make three small files:

```bash
echo "red plan" > red-plan.txt
echo "red budget" > red-budget.txt
echo "blue plan" > blue-plan.txt
```

Upload two for the red team and one for the blue team:

```bash
aws s3 cp red-plan.txt "s3://$BUCKET/red/plan.txt" --quiet
aws s3 cp red-budget.txt "s3://$BUCKET/red/budget.txt" --quiet
aws s3 cp blue-plan.txt "s3://$BUCKET/blue/plan.txt" --quiet
```

List them:

```bash
aws s3 ls "s3://$BUCKET" --recursive
```

- [ ] The command shows the account and identity you expected
- [ ] The bucket has three files

## Level 1: A role that can do nothing

**Goal:** assume a role, and see that being trusted isn't the same as being allowed.

A role has two sides. The **trust policy** says who may use it. The **permissions policies** say what it may do. We write only the first one for now.

### Step 1.1: Create the role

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
aws iam create-role --role-name dva-lab-reader \
  --assume-role-policy-document file://trust.json --query Role.Arn
```

`:root` here doesn't mean the root user. It means **the whole account**: any identity in it whose own policy allows `sts:AssumeRole` on this role. Yours does, because you are an administrator.

### Step 1.2: Assume it

`AssumeRole` returns three values: an access key, a secret key and a **session token**. The first two scripts keep them in a file and use them for a single command, so that your terminal stays signed in as you. The third reads one file from the bucket.

Save this as `session.sh`:

```bash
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
```

Save this as `as.sh`:

```bash
#!/bin/bash
unset AWS_PROFILE
source session.env
"$@"
```

Save this as `read.sh`:

```bash
#!/bin/bash
aws s3api get-object --bucket "$BUCKET" --key "$1" file.txt > /dev/null && cat file.txt
```

Assume the role, once it is ready:

```bash
chmod +x session.sh as.sh read.sh
sleep 10
./session.sh reader
```

Check who you are now:

```bash
./as.sh aws sts get-caller-identity
```

Try to read a file:

```bash
./as.sh ./read.sh red/plan.txt
```

The ARN is now `assumed-role/dva-lab-reader/lab`: the role and the name of your session. That name appears in CloudTrail, so real sessions should say who is behind them.

The file is refused. While you use a role, you have **only** its permissions, not your own as well. Nothing is allowed until a policy allows it. This is an **implicit deny**.

> **In daily work**, let the CLI do this for you. Add a profile with `role_arn` and `source_profile` to `~/.aws/config`, and use `--profile`. The CLI then assumes the role and renews the session by itself.

- [ ] `get-caller-identity` shows an assumed role
- [ ] You can name the two sides of a role

> **For the exam:** `get-caller-identity` answers "which identity is this really?", and needs no permission. A session lasts 1 hour by default, from 15 minutes up to the role's maximum of at most 12 hours.

## Level 2: Exactly enough

**Goal:** let the role list and read the red files, and nothing else.

### Step 2.1: A policy with a common mistake

Write the policy:

```bash
cat > reader-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["s3:ListBucket", "s3:GetObject"],
      "Resource": "arn:aws:s3:::${BUCKET}/red/*"
    }
  ]
}
EOF
```

Attach it to the role, and give IAM a few seconds to apply it:

```bash
aws iam put-role-policy --role-name dva-lab-reader \
  --policy-name read-red --policy-document file://reader-policy.json
sleep 10
```

Read a red file:

```bash
./as.sh ./read.sh red/plan.txt
```

Try to list the red files:

```bash
./as.sh aws s3api list-objects-v2 --bucket "$BUCKET" --prefix red/ --query "Contents[].Key"
```

Reading works, and you didn't need a new session: AWS checks the role's policies on **every request**. Listing fails, although `s3:ListBucket` is in the policy. Read the message:

```text
User: arn:aws:sts::…:assumed-role/dva-lab-reader/lab is not authorized to perform:
s3:ListBucket on resource: "arn:aws:s3:::dva-lab-teams-…"
because no identity-based policy allows the s3:ListBucket action
```

It names **who**, **which action**, **which resource** and **which kind of policy**. The resource is the bucket itself, without `/red/*`. Listing is an action on the bucket, and our policy never mentions the bucket.

### Step 2.2: Correct it

Write the policy again, with one statement for each kind of resource:

```bash
cat > reader-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "s3:ListBucket",
      "Resource": "arn:aws:s3:::${BUCKET}",
      "Condition": { "StringLike": { "s3:prefix": "red/*" } }
    },
    {
      "Effect": "Allow",
      "Action": "s3:GetObject",
      "Resource": "arn:aws:s3:::${BUCKET}/red/*"
    }
  ]
}
EOF
```

Replace the old one, and give IAM a few seconds to apply it:

```bash
aws iam put-role-policy --role-name dva-lab-reader \
  --policy-name read-red --policy-document file://reader-policy.json
sleep 10
```

List the red files:

```bash
./as.sh aws s3api list-objects-v2 --bucket "$BUCKET" --prefix red/ --query "Contents[].Key"
```

Try to list the blue files:

```bash
./as.sh aws s3api list-objects-v2 --bucket "$BUCKET" --prefix blue/ --query "Contents[].Key"
```

Try to read a blue file:

```bash
./as.sh ./read.sh blue/plan.txt
```

The red files are listed. Both blue requests are refused. The **condition** limits which prefix may be listed, because the bucket's ARN alone can't say that.

- [ ] Red works, and blue doesn't
- [ ] You know which ARN `ListBucket` needs, and which one `GetObject` needs

## Level 3: Deny, and test without trying

**Goal:** block one file, and predict decisions before they happen.

### Step 3.1: Add an explicit deny

Write a policy that denies everything on one file:

```bash
cat > secret-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Deny",
      "Action": "s3:*",
      "Resource": "arn:aws:s3:::${BUCKET}/red/budget.txt"
    }
  ]
}
EOF
```

Attach it to the role:

```bash
aws iam put-role-policy --role-name dva-lab-reader \
  --policy-name protect-budget --policy-document file://secret-policy.json
```

Now ask IAM what would happen, instead of trying:

```bash
sleep 10
aws iam simulate-principal-policy \
  --policy-source-arn "arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-reader" \
  --action-names s3:GetObject \
  --resource-arns "arn:aws:s3:::${BUCKET}/red/plan.txt" \
    "arn:aws:s3:::${BUCKET}/red/budget.txt" "arn:aws:s3:::${BUCKET}/blue/plan.txt" \
  --query "EvaluationResults[].[EvalResourceName, EvalDecision]" --output text
```

Compare that with a real request:

```bash
./as.sh ./read.sh red/budget.txt
```

You see three different decisions: `allowed`, `explicitDeny` and `implicitDeny`. The real request agrees, and its message ends with `with an explicit deny in an identity-based policy`.

```flow
Does any policy that applies say **Deny**?
Yes: denied, whatever else is allowed | No: keep going
Do the boundary and session policy, if there are any, allow it?
No: denied | Yes: keep going
Does a policy **allow** it?
Yes: **allowed** | No: denied
```

Adding another allow never fixes an explicit deny. You have to change or remove the deny.

### Step 3.2: Let AWS review a policy

Save this as `risky-policy.json`:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    { "Effect": "Allow", "Action": "iam:PassRole", "Resource": "*" }
  ]
}
```

```bash
aws accessanalyzer validate-policy --policy-type IDENTITY_POLICY \
  --policy-document file://risky-policy.json --query "findings[].[findingType, issueCode]"
```

IAM Access Analyzer returns a security warning about passing any role. Anyone with **`iam:PassRole`** on `*` could create a function with a powerful role and act through it. Always name the roles that may be passed.

- [ ] You can explain the difference between the two kinds of deny
- [ ] You tested a decision without making the request

> **For the exam:** the policy simulator tells you what a policy **would** do. Access Analyzer **checks** a policy for mistakes, can **write** one from CloudTrail activity, and finds resources that are shared outside your account.

## Level 4: Narrow one session

**Goal:** give away less than the role allows, for a short time.

A **session policy** is passed with `AssumeRole`. The session gets only what the role **and** the session policy both allow.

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
./as.sh aws s3api list-objects-v2 --bucket "$BUCKET" --prefix red/ --query "Contents[].Key"
```

Try to read the blue plan:

```bash
./as.sh ./read.sh blue/plan.txt
```

Ask for a session of two hours:

```bash
./session.sh reader --duration-seconds 7200
```

- The red plan works, because both sides allow it.
- Listing fails, with `because no session policy allows the s3:ListBucket action`. The role allows it, but the session policy doesn't.
- The blue plan fails too. A session policy **never adds** a permission.
- The last command is refused, because this role's maximum session is 1 hour. You can raise it to 12 hours with `aws iam update-role --max-session-duration`.

- [ ] You can explain why the blue file failed

## Level 5: One role for every team

**Goal:** replace a role for each team with a single role that uses tags.

With 50 teams, you don't want 50 almost equal roles. Put the team's name on the **session** as a tag, and let the policy compare. This is called **attribute-based access control** (ABAC).

### Step 5.1: Trust, with tags

Write a trust policy that demands a team tag:

```bash
cat > team-trust.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": { "AWS": "arn:aws:iam::${ACCOUNT_ID}:root" },
      "Action": ["sts:AssumeRole", "sts:TagSession"],
      "Condition": { "StringEquals": { "aws:RequestTag/team": ["red", "blue"] } }
    }
  ]
}
EOF
```

Write a policy that uses the tag, and check that the variable is still in it:

```bash
cat > team-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "s3:ListBucket",
      "Resource": "arn:aws:s3:::${BUCKET}",
      "Condition": { "StringLike": { "s3:prefix": "\${aws:PrincipalTag/team}/*" } }
    },
    {
      "Effect": "Allow",
      "Action": "s3:GetObject",
      "Resource": "arn:aws:s3:::${BUCKET}/\${aws:PrincipalTag/team}/*"
    }
  ]
}
EOF
grep PrincipalTag team-policy.json
```

Create the role:

```bash
aws iam create-role --role-name dva-lab-team \
  --assume-role-policy-document file://team-trust.json --query Role.Arn
```

Attach the policy to it:

```bash
aws iam put-role-policy --role-name dva-lab-team \
  --policy-name own-files --policy-document file://team-policy.json
```

`${aws:PrincipalTag/team}` is a **policy variable**. AWS fills it in for each request. The backslash in the command only stops your shell from replacing it, and the `grep` shows that it is still there.

### Step 5.2: Two sessions, two views

Start a session for the red team:

```bash
sleep 10
./session.sh team --tags Key=team,Value=red
```

List the red files:

```bash
./as.sh aws s3api list-objects-v2 --bucket "$BUCKET" --prefix red/ --query "Contents[].Key"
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

The same role shows red files to one session and blue files to the other. The last two commands fail, because the trust policy demands a tag called `team` with one of two values. Without that condition, a caller could choose any value, and the whole idea would be unsafe.

- [ ] One policy served both teams
- [ ] You know why the trust policy must check the tag

> **For the exam:** "many teams or projects, and new ones shouldn't need new policies" means ABAC, with `aws:PrincipalTag` compared to a path or to `aws:ResourceTag`.

## Level 6: Set a limit

**Goal:** cap what a role can ever do, whatever policies somebody adds.

A **permissions boundary** is a managed policy that sets the maximum. It grants nothing by itself.

Write the boundary:

```bash
cat > boundary.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    { "Effect": "Allow", "Action": ["s3:*", "logs:*"], "Resource": "*" }
  ]
}
EOF
```

Write the role's own policy:

```bash
cat > generous-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    { "Effect": "Allow", "Action": ["s3:ListAllMyBuckets", "sqs:ListQueues"], "Resource": "*" }
  ]
}
EOF
```

Create the boundary as a managed policy:

```bash
aws iam create-policy --policy-name dva-lab-boundary \
  --policy-document file://boundary.json --query Policy.Arn
```

Create a role with this boundary:

```bash
aws iam create-role --role-name dva-lab-limited \
  --assume-role-policy-document file://trust.json \
  --permissions-boundary "arn:aws:iam::${ACCOUNT_ID}:policy/dva-lab-boundary" --query Role.Arn
```

Attach the role's own policy, and give IAM a few seconds to apply it:

```bash
aws iam put-role-policy --role-name dva-lab-limited \
  --policy-name generous --policy-document file://generous-policy.json
sleep 10
```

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

| Request | Role's policy | Boundary | Result |
| --- | --- | --- | --- |
| List buckets | Allows | Allows | Allowed |
| List queues | Allows | Doesn't | Denied: `because no permissions boundary allows` |
| Read a file | Doesn't | Allows | Denied: `because no identity-based policy allows` |

Boundaries let you delegate safely. A developer may create roles, but only roles that carry your boundary. Save this as `delegate-policy.json`:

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

Turn the policy into a list with one piece of text, which the next command expects:

```bash
sed -e 's/"/\\"/g' delegate-policy.json | tr -d '\n' \
  | sed -e 's/^/["/' -e 's/$/"]/' > policy-list.json
```

Ask IAM about a role with your boundary, then one with another policy:

```bash
for boundary in dva-lab-boundary AdministratorAccess; do
  aws iam simulate-custom-policy --policy-input-list file://policy-list.json \
    --action-names iam:CreateRole --query "EvaluationResults[0].EvalDecision" --context-entries \
    "ContextKeyName=iam:PermissionsBoundary,ContextKeyType=string,ContextKeyValues=arn:aws:iam::${ACCOUNT_ID}:policy/$boundary"
done
```

The first is `allowed` and the second is `implicitDeny`. A complete version also stops the developer from removing the boundary or changing its policy.

- [ ] You can predict each row of the table
- [ ] You can say how a boundary differs from a normal policy

> **For the exam:** "developers must create roles, but never exceed certain permissions" means a permissions boundary. The same limit for whole accounts is a **service control policy** in AWS Organizations.

## Level 7: Let your code switch roles

**Goal:** a function that serves both teams, and can't mix them up.

The function's own role can't read any files. For each request it assumes `dva-lab-team` with the right tag. If the code has a bug and asks for the wrong file, IAM still refuses.

```flow
Request for the red team
The function calls `AssumeRole` with the tag `team=red`
A new S3 client uses those **temporary credentials**
A red file: allowed | A blue file: **AccessDenied**
```

### Step 7.1: Write the function

::: python
Save this as `team_files.py`:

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


def handler(event, context):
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

Save this as `build.sh`:

```bash
#!/bin/bash
set -e
rm -rf dist
mkdir dist
zip -q dist/team_files.zip *.py
```
:::

::: node
Save this as `team_files.mjs`:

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

Save this as `build.sh`:

```bash
#!/bin/bash
set -e
rm -rf dist
mkdir dist
zip -q dist/team_files.zip *.mjs
```
:::

::: rust
Save this as `Cargo.toml`:

```toml
[package]
name = "dva-iam-lab"
version = "0.1.0"
edition = "2024"

[dependencies]
aws-config = "1"
aws-sdk-s3 = "1"
aws-sdk-sts = "1"
lambda_runtime = "1"
serde = { version = "1", features = ["derive"] }
serde_json = "1"
tokio = { version = "1", features = ["macros"] }
```

Save this as `src/bin/team_files.rs`:

```rust
use aws_config::{BehaviorVersion, SdkConfig};
use aws_sdk_s3::config::Credentials;
use aws_sdk_s3::error::{DisplayErrorContext, ProvideErrorMetadata};
use aws_sdk_sts::types::Tag;
use lambda_runtime::{Error, LambdaEvent, run, service_fn};
use serde::Deserialize;
use serde_json::{Value, json};

#[derive(Deserialize)]
struct Request {
    team: String,
    key: Option<String>,
}

/// Separates a refusal, which is an answer, from a failure.
enum Problem {
    Denied(String),
    Failed(Error),
}

fn sort<E: std::error::Error + ProvideErrorMetadata>(error: E) -> Problem {
    let text = DisplayErrorContext(&error).to_string();
    match error.code() {
        Some("AccessDenied") => Problem::Denied(text),
        _ => Problem::Failed(text.into()),
    }
}

async fn s3_for(config: &SdkConfig, team: &str) -> Result<aws_sdk_s3::Client, Problem> {
    let role = std::env::var("ROLE_ARN").map_err(|e| Problem::Failed(e.into()))?;
    let tag = Tag::builder().key("team").value(team).build().map_err(|e| Problem::Failed(e.into()))?;
    let reply = aws_sdk_sts::Client::new(config)
        .assume_role()
        .role_arn(role)
        .role_session_name(format!("team-{team}"))
        .duration_seconds(900)
        .tags(tag)
        .send()
        .await
        .map_err(sort)?;
    let keys = reply.credentials().ok_or_else(|| Problem::Failed("STS sent no credentials".into()))?;
    let credentials = Credentials::new(
        keys.access_key_id(),
        keys.secret_access_key(),
        Some(keys.session_token().into()),
        None,
        "team",
    );
    let settings = aws_sdk_s3::config::Builder::from(config).credentials_provider(credentials);
    Ok(aws_sdk_s3::Client::from_conf(settings.build()))
}

async fn answer(config: &SdkConfig, Request { team, key }: Request) -> Result<Value, Problem> {
    let bucket = std::env::var("BUCKET").map_err(|e| Problem::Failed(e.into()))?;
    let s3 = s3_for(config, &team).await?;
    if let Some(key) = key {
        let file = s3.get_object().bucket(bucket).key(&key).send().await.map_err(sort)?;
        let bytes = file.body.collect().await.map_err(|e| Problem::Failed(e.into()))?.into_bytes();
        return Ok(json!({ "key": key, "text": String::from_utf8_lossy(&bytes).trim() }));
    }
    let page = s3.list_objects_v2().bucket(bucket).prefix(format!("{team}/")).send().await.map_err(sort)?;
    let files: Vec<_> = page.contents().iter().filter_map(|item| item.key()).collect();
    Ok(json!({ "team": team, "files": files }))
}

async fn handler(config: &SdkConfig, event: LambdaEvent<Request>) -> Result<Value, Error> {
    match answer(config, event.payload).await {
        Ok(reply) => Ok(reply),
        Err(Problem::Denied(text)) => {
            println!("{text}");
            Ok(json!({ "problem": "access denied" }))
        }
        Err(Problem::Failed(error)) => Err(error),
    }
}

#[tokio::main]
async fn main() -> Result<(), Error> {
    let config = aws_config::load_defaults(BehaviorVersion::latest()).await;
    run(service_fn(|event| handler(&config, event))).await
}
```

Save this as `build.sh`:

```bash
#!/bin/bash
set -e
cargo lambda build --release --arm64 --output-format zip
rm -rf dist
mkdir dist
cp target/lambda/team_files/bootstrap.zip dist/team_files.zip
```

The first build takes a few minutes, and later ones are quick.
:::

The function takes the team from the request to keep the lab short. In a real system, take it from a **verified token**, never from something that the caller can type.

### Step 7.2: Create it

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

Create the role:

```bash
aws iam create-role --role-name dva-lab-team-files-role \
  --assume-role-policy-document file://lambda-trust.json --query Role.Arn
```

Let it write logs:

```bash
aws iam attach-role-policy --role-name dva-lab-team-files-role \
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
```

Package the code:

```bash
chmod +x build.sh
./build.sh
```

Create the function, once the new role is ready:

```bash
sleep 10
aws lambda create-function --function-name dva-lab-team-files \
  --runtime "$RUNTIME" --architectures arm64 --handler team_files.handler \
  --role "arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-team-files-role" \
  --zip-file fileb://dist/team_files.zip --timeout 30 --memory-size 256 \
  --environment "Variables={BUCKET=$BUCKET,ROLE_ARN=arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-team}" \
  --query FunctionName
```

Wait until the function is active:

```bash
aws lambda wait function-active-v2 --function-name dva-lab-team-files
```

You passed a role to a service just now. That needs `iam:PassRole` as well as `lambda:CreateFunction`. An administrator has both, but a developer or a pipeline often misses the first.

### Step 7.3: Allow the switch

Save this as `call.sh`:

```bash
#!/bin/bash
aws lambda invoke --function-name "dva-lab-$1" --payload "$2" \
  --cli-binary-format raw-in-base64-out reply.json > /dev/null && cat reply.json && echo
```

Call the function for the red team:

```bash
chmod +x call.sh
./call.sh team-files '{"team": "red"}'
```

Write a policy that allows the switch:

```bash
cat > switch-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["sts:AssumeRole", "sts:TagSession"],
      "Resource": "arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-team"
    }
  ]
}
EOF
```

Attach it to the function's role, and give IAM a few seconds to apply it:

```bash
aws iam put-role-policy --role-name dva-lab-team-files-role \
  --policy-name switch --policy-document file://switch-policy.json
sleep 10
```

Make the same call again:

```bash
./call.sh team-files '{"team": "red"}'
```

Let the blue team read its own file:

```bash
./call.sh team-files '{"team": "blue", "key": "blue/plan.txt"}'
```

Let the blue team try a red file:

```bash
./call.sh team-files '{"team": "blue", "key": "red/plan.txt"}'
```

Try a team that doesn't exist:

```bash
./call.sh team-files '{"team": "green"}'
```

- The first call is denied. The team role trusts the account, but the function's role had no permission to assume it. With a trust in the whole account, **both sides** must say yes.
- After the policy, the red list and the blue file work.
- The blue team can't read a red file, although the code never checks that.
- `green` is refused by the trust policy.

A role that assumes another role is called **role chaining**, and such a session lasts **1 hour at most**. Our code asks STS on every call. A busy function would keep each team's credentials until shortly before they expire.

### Step 7.4: Long lists, and busy services

AWS answers a long list in pages, and may answer a busy client with `Throttling`. The CLI and the SDKs handle both, if you tell them how:

Ask for five items only:

```bash
aws iam list-policies --scope AWS --max-items 5 \
  --query "[Policies[].PolicyName, NextToken]"
```

Get the whole list, in pages of 50:

```bash
aws iam list-policies --scope AWS --page-size 50 --query "length(Policies)"
```

Choose how the CLI retries:

```bash
AWS_RETRY_MODE=adaptive AWS_MAX_ATTEMPTS=5 aws sts get-caller-identity --query Account
```

- **`--max-items`** limits what **you** get. The `NextToken` continues the list with `--starting-token`.
- **`--page-size`** limits each **call to AWS**. You still get everything, in more and smaller calls. That helps when a large call times out.
- In code, use the SDK's **paginator**. The first page alone looks right in a test, and is wrong with real data.
- The retry mode **`standard`** tries 3 times by default, and waits a little longer each time, with a random part (**exponential backoff with jitter**). **`adaptive`** also slows the client down when AWS throttles it.

An error such as `AccessDenied` or `ValidationException` isn't tried again, because the answer would be the same.

- [ ] The function read files that its own role can't read
- [ ] You can tell `--max-items` from `--page-size`
- [ ] You can name the two permissions that the switch needed

> **For the exam:** an SDK looks for credentials in a fixed order and stops at the first it finds: code, environment variables, then profiles and roles. Old keys in environment variables therefore win over a role on EC2. In your code, never write keys. Let the SDK find the role.

## Level 8: Outsiders and other accounts

**Goal:** let another company use a role, without letting it be tricked.

### Step 8.1: Require an external ID

A monitoring company has many customers. Each customer creates a role that trusts the company. Another customer could give the company **your** role's ARN and see your data. This is the **confused deputy** problem. The company therefore gives each customer a different external ID, and you demand yours:

```bash
cat > partner-trust.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": { "AWS": "arn:aws:iam::${ACCOUNT_ID}:root" },
      "Action": "sts:AssumeRole",
      "Condition": { "StringEquals": { "sts:ExternalId": "customer-4711" } }
    }
  ]
}
EOF
```

Create the role with it, and give IAM a few seconds:

```bash
aws iam create-role --role-name dva-lab-partner \
  --assume-role-policy-document file://partner-trust.json --query Role.Arn
sleep 10
```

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

Only the last one works. We play both companies here, so the principal is your own account. In real life it is the company's account ID. An external ID isn't a password, and AWS doesn't treat it as a secret.

### Step 8.2: Compare the ways to share

| You want | Use | Who must allow it |
| --- | --- | --- |
| Another account works in yours | A role that trusts that account | Your trust policy **and** the caller's own policy |
| Another account reads one bucket, queue or key | A resource-based policy that names the account | That policy **and** the caller's own policy |
| An AWS service reaches your resource | A resource-based policy with a `Service` principal | That policy, with `aws:SourceArn` or `aws:SourceAccount` |
| GitHub or another system without AWS keys | A role with an OpenID Connect provider | The trust policy, limited to your repository |

In the **same** account, one allow is usually enough: from the identity's policy or from the resource's. **Across** accounts, both are needed. KMS keys and role trust policies always have a say.

- [ ] You can explain the confused deputy in your own words
- [ ] You know when both sides must allow a request

## Level 9: Rebuild it with AWS SAM

**Goal:** describe the team role, the limit and the function in one file.

Save this as `template.yaml`:

```yaml
AWSTemplateFormatVersion: "2010-09-09"
Transform: AWS::Serverless-2016-10-31
Description: DVA lab - one role for every team

Parameters:
  Runtime:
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
      CodeUri: dist/team_files.zip
      Handler: team_files.handler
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

Check the template for mistakes:

```bash
source lab.env
sam validate --lint --region "$AWS_REGION"
```

Deploy the stack:

```bash
sam deploy --stack-name dva-lab-teams --region "$AWS_REGION" --resolve-s3 \
  --capabilities CAPABILITY_IAM --no-confirm-changeset \
  --parameter-overrides "Runtime=$RUNTIME"
```

- SAM creates the function's role by itself and calls it `TeamFilesRole`: the function's name plus `Role`.
- `${!aws:PrincipalTag/team}` has an exclamation mark because it is inside `!Sub`. It tells CloudFormation to leave the variable for IAM.
- `--capabilities CAPABILITY_IAM` is your confirmation that this template may create roles. If a template gives them fixed names, you need `CAPABILITY_NAMED_IAM`.

- [ ] The template passes validation, and the stack is created
- [ ] You can explain the exclamation mark

## When something goes wrong

| What you see | Likely cause | What to do |
| --- | --- | --- |
| `because no identity-based policy allows` | The action or the resource ARN is missing | Compare the resource in the message with your policy |
| `with an explicit deny in` | A deny applies | Change the deny. Another allow won't help. |
| `because no session policy allows` | The session was narrowed | Change the policy passed to `AssumeRole` |
| `because no permissions boundary allows` | The boundary is too small | Extend the boundary, if you are allowed to |
| `not authorized to perform: sts:AssumeRole` | The trust policy, its conditions, or the caller's policy | Check all three |
| `not authorized to perform: sts:TagSession` | The trust policy or the caller lacks this action | Add it next to `sts:AssumeRole` |
| `not authorized to perform: iam:PassRole` | The caller may not give this role to a service | Allow it for that one role |
| `DurationSeconds exceeds` | It is above the role's maximum, or above 1 hour in a role chain | Ask for less, or raise the maximum |
| `ExpiredToken` | The temporary credentials are too old | Assume the role again |
| `InvalidClientTokenId` with temporary keys | The session token is missing | Set all three values |
| A change has no effect yet | IAM needs a few seconds to spread it | Wait and try again |

## Clean up

Run this from the `~/dva-iam-lab` folder. It deletes only what the lab created. If you skipped a level, ignore the "not found" messages for it.

### Step 1: Delete the SAM system, the function and the bucket

```bash
source lab.env
sam delete --stack-name dva-lab-teams --region "$AWS_REGION" --no-prompts
aws lambda delete-function --function-name dva-lab-team-files
aws logs delete-log-group --log-group-name /aws/lambda/dva-lab-team-files
aws s3 rm "s3://$BUCKET" --recursive --quiet
aws s3api delete-bucket --bucket "$BUCKET"
```

### Step 2: Delete the roles, the boundary and the session file

```bash
aws iam detach-role-policy --role-name dva-lab-team-files-role \
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
for role in reader team limited partner team-files-role; do
  for policy in $(aws iam list-role-policies --role-name "dva-lab-$role" \
    --query "PolicyNames[]" --output text); do
    aws iam delete-role-policy --role-name "dva-lab-$role" --policy-name "$policy"
  done
  aws iam delete-role --role-name "dva-lab-$role"
done
aws iam delete-policy --policy-arn "arn:aws:iam::${ACCOUNT_ID}:policy/dva-lab-boundary"
rm -f session.env
```

### Step 3: Check that nothing is left

```bash
aws s3api list-buckets --query "Buckets[?starts_with(Name, 'dva-lab')].Name"
aws iam list-roles --query "Roles[?starts_with(RoleName, 'dva-lab')].RoleName"
aws iam list-policies --scope Local \
  --query "Policies[?starts_with(PolicyName, 'dva-lab')].PolicyName"
```

All three should come back empty, unless you still have resources from another lab. SAM keeps its own bucket for deployments, called `aws-sam-cli-managed-default…`. Leave it if you use SAM elsewhere.

- [ ] No lab buckets, roles or policies are left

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
