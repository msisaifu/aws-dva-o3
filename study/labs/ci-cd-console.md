# CI/CD lab in the AWS console

**Domains:** Testing and Deployment, Development with AWS Services, Troubleshooting and Optimization

This is the console version of the CI/CD lab. You build a pipeline that tests a function, waits for your approval, and gives a new version to only a few customers first. Then you release a mistake that no test notices, and watch an alarm bring the old version back. You need nothing but a browser, and the important screens are shown in real screenshots. **Every level starts with the theory, then you do it.** All the code is in **Python and Node.js**.

```flow
**Levels 1 to 2:** versions, an alias, and a canary by hand
**Level 3:** CodeBuild runs your tests
**Level 4:** a pipeline with an approval
**Levels 5 to 6:** a good release, and one that the alarm stops
**Level 7:** the ways back
```

The levels have the same numbers and topics as in the [CLI version](ci-cd.html). Doing both is good practice, but clean up one before you start the other, because they use the same names. Every level ends with a checklist, which is a good place to stop.

## Objectives

- [ ] Explain why an alias makes releases and rollbacks quick
- [ ] Write a `buildspec.yml`, and find out which phase failed
- [ ] Connect source, build, approval and deployment in CodePipeline
- [ ] Release to a small part of the traffic, with an alarm as the safety net
- [ ] Bring back an earlier release
- [ ] Choose between all-at-once, canary, linear, rolling and blue/green

## Level 0: Get ready

### What you need

- An AWS account that you use for learning, never one that runs real systems
- An IAM identity that can manage Lambda, IAM roles, S3, CodeBuild, CodePipeline, CloudWatch and logs, and use CloudShell. Don't use the root user.
- A web browser. Nothing has to be installed. CloudShell, a terminal in the console, already has the tools.

New to Lambda? Do the [Lambda console lab](lambda-console.html) first.

> **Choose your language** with the tabs on any code block: Python or Node.js. Stay with it until the end.

> **Cost:** Every month, the first 100 build minutes and the first 100 minutes of pipeline actions are free. This lab uses about half of that. After that, a minute costs less than one US cent. Waiting for an approval is free. The alarm would cost about US$0.10 for a whole month, and you delete it today.

### Step 0.1: Choose your Region

1. Sign in to the AWS console, open the Region menu at the top right, and choose **Asia Pacific (Singapore)**, `ap-southeast-1`.

The screenshots were taken in December 2026. AWS changes the console often, so a button may have moved. In the pictures and the text, `111122223333` stands for your account number. **Replace it with your own.**

### Step 0.2: A bucket with versions

In a company, your code would be in GitHub or GitLab. In this lab, a zip file in S3 plays the repository.

1. In **S3**, create a bucket in Singapore with a name that starts with `dva-lab-code-`, followed by a few random characters.
2. Under **Bucket Versioning**, choose **Enable**. A pipeline needs it, because it must know exactly which upload it is working on.

### Step 0.3: The function, its tests and its build

The function calculates a price. Orders from AU$100 get a discount of 10%.

1. Open **CloudShell** with the icon at the top of the page. Paste this block, and replace `YOUR-BUCKET`. When CloudShell asks about pasting several lines, choose **Paste**:

```bash
mkdir -p ~/dva-cicd-lab
cd ~/dva-cicd-lab
echo 'export BUCKET=YOUR-BUCKET' > lab.env
```

2. Paste this block. It writes the code, its tests, and two small scripts:

::: python
```bash
cd ~/dva-cicd-lab
cat > lambda_function.py <<'EOF'
import os

PERCENT = 10


def lambda_handler(event, context):
    cents = event["cents"]
    if cents >= 10000:
        cents -= cents * PERCENT // 100
    return {"version": os.environ.get("AWS_LAMBDA_FUNCTION_VERSION"), "cents": cents}
EOF
cat > test_price.py <<'EOF'
import unittest

from lambda_function import lambda_handler


class PriceTest(unittest.TestCase):
    def test_small_order(self):
        self.assertEqual(lambda_handler({"cents": 9999}, None)["cents"], 9999)

    def test_big_order(self):
        self.assertEqual(lambda_handler({"cents": 10000}, None)["cents"], 9000)
EOF
cat > test.sh <<'EOF'
#!/bin/bash
set -e
python3 -m unittest
EOF
cat > build.sh <<'EOF'
#!/bin/bash
set -e
rm -rf dist
mkdir dist
cp lambda_function.py dist/
EOF
chmod +x test.sh build.sh
```

Run the tests and the build:

```bash
./test.sh && ./build.sh && ls dist
```
:::

::: node
```bash
cd ~/dva-cicd-lab
cat > index.mjs <<'EOF'
const PERCENT = 10;

export const handler = async ({ cents }) => {
  const off = cents >= 10000 ? Math.floor((cents * PERCENT) / 100) : 0;
  return { version: process.env.AWS_LAMBDA_FUNCTION_VERSION, cents: cents - off };
};
EOF
cat > price.test.mjs <<'EOF'
import assert from "node:assert/strict";
import { test } from "node:test";
import { handler } from "./index.mjs";

test("a small order", async () => {
  assert.equal((await handler({ cents: 9999 })).cents, 9999);
});

test("a big order", async () => {
  assert.equal((await handler({ cents: 10000 })).cents, 9000);
});
EOF
cat > test.sh <<'EOF'
#!/bin/bash
set -e
node --test
EOF
cat > build.sh <<'EOF'
#!/bin/bash
set -e
rm -rf dist
mkdir dist
cp index.mjs dist/
EOF
chmod +x test.sh build.sh
```

Run the tests and the build:

```bash
./test.sh && ./build.sh && ls dist
```
:::

- [ ] The tests pass, and `dist` contains the function

## Level 1: Versions and an alias

**Goal:** give your callers an address that never changes.

### Theory: Three names for one function

- A **version** is a photo of code and settings. It never changes again.
- **`$LATEST`** is the only place where you can edit.
- An **alias** is a name that points to a version. Your callers use `dva-lab-price:live`, and never notice which version is behind it.

So a release means: publish a version, and point the alias to it. A rollback means: point the alias back.

### Step 1.1: Create the function

1. In **IAM**, create a role for **AWS service**, **Lambda**. Attach `AWSLambdaBasicExecutionRole`, and name it `dva-lab-price-role`.

::: python
2. In **Lambda**, create the function `dva-lab-price` with the runtime **Python 3.13** and the architecture **arm64**. Turn on **Custom execution role**, and choose `dva-lab-price-role`.
3. Replace the code in `lambda_function.py` with this, and choose **Deploy**:

```python
import os

PERCENT = 10


def lambda_handler(event, context):
    cents = event["cents"]
    if cents >= 10000:
        cents -= cents * PERCENT // 100
    return {"version": os.environ.get("AWS_LAMBDA_FUNCTION_VERSION"), "cents": cents}
```
:::

::: node
2. In **Lambda**, create the function `dva-lab-price` with the runtime **Node.js 24.x** and the architecture **arm64**. Turn on **Custom execution role**, and choose `dva-lab-price-role`.
3. Replace the code in `index.mjs` with this, and choose **Deploy**:

```javascript
const PERCENT = 10;

export const handler = async ({ cents }) => {
  const off = cents >= 10000 ? Math.floor((cents * PERCENT) / 100) : 0;
  return { version: process.env.AWS_LAMBDA_FUNCTION_VERSION, cents: cents - off };
};
```
:::

### Step 1.2: Publish it, and give it a name

1. Open the tab **Versions**. Choose **Publish new version**, and publish. You get version `1`.
2. Go back to the function, and open the tab **Aliases**. Choose **Create alias**. Name it `live`, and choose version `1`.

- [ ] The alias `live` points to version 1

> **Exam link:** clients should call the ARN of an **alias**. Then a new version needs no change in any client.

## Level 2: A canary by hand

**Goal:** give a new version only a small part of the traffic.

### Theory: Weights

An alias can split the traffic between **two** versions at most. Each gets a **weight** in percent. Chance decides for every single request, so 25% of 40 requests are about 10, and not exactly 10.

Both versions must be published. `$LATEST` isn't allowed, because it could change at any moment.

### Step 2.1: Some customers

This script plays the part of your customers, and counts who answered. Paste it into CloudShell:

```bash
cd ~/dva-cicd-lab
cat > traffic.sh <<'EOF'
#!/bin/bash
seq "$1" | xargs -P 5 -I{} aws lambda invoke --function-name dva-lab-price:live \
  --payload '{"cents": 20000}' --cli-binary-format raw-in-base64-out \
  --query '[ExecutedVersion, FunctionError]' --output text /dev/null | sort | uniq -c
EOF
chmod +x traffic.sh
```

Send 10 requests:

```bash
./traffic.sh 10
```

The columns are the number of answers, the version and the error. `None` is good news.

### Step 2.2: A quarter of the traffic

1. In the function, open **Configuration**, **General configuration**, and set the memory to `512` MB.
2. Publish a new version. It has the number `2`.
3. Open the tab **Aliases**, select `live`, and choose **Edit**. Keep version 1. Open **Weighted alias**, choose version `2` as the additional version, enter the weight `25`, and save.
4. In CloudShell, run:

```bash
cd ~/dva-cicd-lab && ./traffic.sh 40
```

In our run, version 1 answered 30 times and version 2 answered 10 times.

### Step 2.3: Everything to version 2

1. Edit the alias again. Choose version `2` as the main version, remove the additional version, and save.
2. Run `./traffic.sh 10`. Only version 2 answers.

A rollback would be the same click with version 1. Nothing is built or uploaded, so it takes a second. That's why every deployment tool for Lambda works with an alias.

- [ ] For a moment, two versions answered
- [ ] You can say what a rollback would be

> **Exam link:** "send 10% of the requests to the new version, with the LEAST effort" means a **weighted alias**.

## Level 3: CodeBuild runs your tests

**Goal:** let a clean computer decide whether your code is good.

### Theory: Phases and artifacts

**CodeBuild** starts a new container for every build, runs your commands and throws the container away. The commands are in the file **`buildspec.yml`**, at the root of your source:

- **`runtime-versions`** in `install` chooses the language's version.
- **`pre_build`** tests here. If it fails, `build` never starts.
- **`artifacts`** says what is left at the end: the files in `dist`, without the folder itself.

| If this phase fails | What happens next |
| --- | --- |
| `install` or `pre_build` | The build ends |
| `build` | **`post_build` still runs** |

So don't publish anything in `post_build` without checking the variable `CODEBUILD_BUILD_SUCCEEDING`, or set `on-failure: ABORT`.

### Step 3.1: The recipe, and an upload

Paste this block into CloudShell. It writes the recipe and a script that uploads the source:

::: python
```bash
cd ~/dva-cicd-lab
cat > buildspec.yml <<'EOF'
version: 0.2
phases:
  install:
    runtime-versions:
      python: 3.13
  pre_build:
    commands:
      - ./test.sh
  build:
    commands:
      - ./build.sh
artifacts:
  base-directory: dist
  files:
    - "**/*"
EOF
cat > upload.sh <<'EOF'
#!/bin/bash
. ./lab.env
rm -f app.zip
zip -q app.zip buildspec.yml test.sh build.sh lambda_function.py test_price.py
aws s3 cp app.zip "s3://$BUCKET/app.zip"
EOF
chmod +x upload.sh
```

Upload the source:

```bash
./upload.sh
```
:::

::: node
```bash
cd ~/dva-cicd-lab
cat > buildspec.yml <<'EOF'
version: 0.2
phases:
  install:
    runtime-versions:
      nodejs: 24
  pre_build:
    commands:
      - ./test.sh
  build:
    commands:
      - ./build.sh
artifacts:
  base-directory: dist
  files:
    - "**/*"
EOF
cat > upload.sh <<'EOF'
#!/bin/bash
. ./lab.env
rm -f app.zip
zip -q app.zip buildspec.yml test.sh build.sh index.mjs price.test.mjs
aws s3 cp app.zip "s3://$BUCKET/app.zip"
EOF
chmod +x upload.sh
```

Upload the source:

```bash
./upload.sh
```
:::

### Step 3.2: A role for the build

The build may write its own logs and use your lab bucket, nothing else.

1. In IAM, create a role for **AWS service**, **CodeBuild**. Attach no policy, and name it `dva-lab-build-role`.
2. Add this inline policy with the name `build`. Replace the account number:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "logs:CreateLogGroup",
        "logs:CreateLogStream",
        "logs:PutLogEvents"
      ],
      "Resource": "arn:aws:logs:ap-southeast-1:111122223333:log-group:/aws/codebuild/dva-lab-price*"
    },
    {
      "Effect": "Allow",
      "Action": [
        "s3:GetObject",
        "s3:GetObjectVersion",
        "s3:PutObject"
      ],
      "Resource": "arn:aws:s3:::dva-lab-code-*/*"
    },
    {
      "Effect": "Allow",
      "Action": [
        "s3:GetBucketAcl",
        "s3:GetBucketLocation"
      ],
      "Resource": "arn:aws:s3:::dva-lab-code-*"
    }
  ]
}
```

### Step 3.3: The project

1. Open **CodeBuild**, and choose **Create build project**. Name it `dva-lab-price`.
2. **Source:** choose **Amazon S3**, your bucket, and the object key `app.zip`.
3. **Environment:** choose **EC2** as the compute. The first choice, Lambda MicroVM, is newer, but the exam asks about this one. Keep **On-demand**, **Managed image**, **Container** and **Amazon Linux**.
4. Choose the image `aws/codebuild/amazonlinux-aarch64-standard:4.0`. It has an ARM processor, like your function.
5. **Service role:** choose **Existing service role**, then `dva-lab-build-role`. If there is a box that allows CodeBuild to change this role, clear it.
6. **Buildspec:** choose **Use a buildspec file**. Leave the name empty.
7. **Artifacts:** keep **No artifacts** for now, and create the project.

### Step 3.4: The first build

1. Choose **Start build**.
2. Wait until the status is **Succeeded**, and open the tab **Phase details**.

![Every phase has its own result. When a build fails, look here first.](images/ci-cd/phases.webp)

3. Open the tab **Build logs**, and find the result of your tests.

A new computer was started for you, and it's already gone.

- [ ] All phases say **Succeeded**

> **Exam link:** the file is called **`buildspec.yml`**, and it's at the root of the source. A build that can't reach another AWS service needs a permission in the **project's** service role.

## Level 4: A pipeline with an approval

**Goal:** one upload, and everything else happens in order.

### Theory: Stages and artifacts

**CodePipeline** connects the steps. A pipeline has **stages**, and a stage has **actions**. The actions hand files to each other as **artifacts**, through a bucket:

```flow
**Source:** takes `app.zip`, and hands over the source
**Build:** tests it, and hands over a package
**Approve:** waits for a person, for up to 7 days
**Deploy:** uses exactly **this package**
```

Nothing is built twice. So what you deploy is what was tested.

The deployment is a **canary**: 20% of the requests for 5 minutes, then the rest. If the alarm fires in this time, everything goes back.

### Step 4.1: The safety net

1. In **CloudWatch**, open **All alarms**, and choose **Create alarm**, then **Select metric**.
2. Choose **Lambda**, then **By Resource**. Find the line with the resource `dva-lab-price:live` and the metric **Errors**, and select it.
3. Set the statistic to **Sum** and the period to **1 minute**. The condition is **Greater/Equal** than `1`.
4. Under **Additional configuration**, choose **Treat missing data as good**.
5. Remove the notification, name the alarm `dva-lab-price-errors`, and create it.

It counts only errors that come through the alias, so only those that customers see. One error in a minute is enough. That's right for a lab, but too nervous for a big system.

### Step 4.2: A role for the pipeline

1. In IAM, create a role. Choose **Custom trust policy**, and paste this:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": { "Service": "codepipeline.amazonaws.com" },
      "Action": "sts:AssumeRole"
    }
  ]
}
```

2. Attach no policy, and name the role `dva-lab-pipeline-role`.
3. Add this inline policy with the name `pipeline`. Replace the account number everywhere:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "s3:GetObject",
        "s3:GetObjectVersion",
        "s3:GetObjectTagging",
        "s3:GetObjectVersionTagging",
        "s3:PutObject",
        "s3:PutObjectAcl"
      ],
      "Resource": "arn:aws:s3:::dva-lab-code-*/*"
    },
    {
      "Effect": "Allow",
      "Action": [
        "s3:GetBucketVersioning",
        "s3:GetBucketAcl",
        "s3:GetBucketLocation"
      ],
      "Resource": "arn:aws:s3:::dva-lab-code-*"
    },
    {
      "Effect": "Allow",
      "Action": [
        "codebuild:StartBuild",
        "codebuild:BatchGetBuilds"
      ],
      "Resource": "arn:aws:codebuild:ap-southeast-1:111122223333:project/dva-lab-price*"
    },
    {
      "Effect": "Allow",
      "Action": [
        "lambda:GetAlias",
        "lambda:GetFunctionConfiguration",
        "lambda:GetProvisionedConcurrencyConfig",
        "lambda:PublishVersion",
        "lambda:UpdateAlias",
        "lambda:UpdateFunctionCode"
      ],
      "Resource": "arn:aws:lambda:ap-southeast-1:111122223333:function:dva-lab-price*"
    },
    {
      "Effect": "Allow",
      "Action": "cloudwatch:DescribeAlarms",
      "Resource": "arn:aws:cloudwatch:ap-southeast-1:111122223333:alarm:*"
    },
    {
      "Effect": "Allow",
      "Action": [
        "logs:CreateLogGroup",
        "logs:CreateLogStream",
        "logs:PutLogEvents"
      ],
      "Resource": "arn:aws:logs:ap-southeast-1:111122223333:log-group:/*/codepipeline/dva-lab-price*"
    }
  ]
}
```

### Step 4.3: The pipeline

1. Open **CodePipeline**, and choose **Create pipeline**. Choose **Build custom pipeline**.
2. **Settings:** name it `dva-lab-price`. Keep the mode **Queued**. Choose **Existing service role**, then `dva-lab-pipeline-role`.
3. Open **Advanced settings**. Choose **Custom location**, and select your lab bucket. Otherwise, CodePipeline creates one more bucket.
4. **Source:** choose **Amazon S3**, your bucket, and the key `app.zip`. Clear **Create EventBridge rule**, because you will start each run yourself. In a real system, leave it on: then every upload starts the pipeline.
5. On every page, clear the boxes for **automatic retry** and **automatic rollback**. You want to see the failures yourself.
6. **Build:** choose **Other build providers**, **AWS CodeBuild**, and the project `dva-lab-price`. Skip the test stage.
7. **Deploy:** choose **AWS Lambda**. As the input artifact, choose **BuildArtifact**, and remove **SourceArtifact**. Select the function `dva-lab-price` and the alias `live`.
8. Choose the strategy **Canary deployment** with `20` percent and `5` minutes. Add the alarm `dva-lab-price-errors`.

![The canary: 20% of the traffic for 5 minutes, while the alarm watches.](images/ci-cd/strategy.webp)

9. Check everything, and create the pipeline. It starts at once.

### Step 4.4: Watch the first run

1. When **Deploy** is in progress, open the function in Lambda, and look at the tab **Aliases**:

![During the canary, the alias splits the traffic. The pipeline set these weights, and not you.](images/ci-cd/canary.webp)

2. After 5 minutes, the run has succeeded, and all requests reach the new version.

The picture is from a later run, so the numbers of your versions are lower.

### Step 4.5: Add the approval

1. In the pipeline, choose **Edit**. Between **Build** and **Deploy**, choose **Add stage**, and name it `Approve`.
2. In this stage, choose **Add action group**. Name the action `Approve`, and choose the provider **Manual approval**. Choose **Done** twice, then **Save**.

- [ ] The pipeline has four stages, and `Approve` comes before `Deploy`

> **Exam link:** "a manager must agree before the release" means a **manual approval action**. It can send a message through SNS. Whoever approves needs `codepipeline:PutApprovalResult`.

## Level 5: Two releases

**Goal:** see the pipeline refuse, and then deliver.

### Theory: What a pipeline protects you from

A test protects you only if nobody can go around it. In this pipeline, the only way to the customers is through the build. If a test fails, the run stops there. Nobody is asked for approval, and the customers keep the old version.

### Step 5.1: A test says no

The discount rises to 20%. You change the code, and forget the test:

::: python
```bash
cd ~/dva-cicd-lab
sed -i 's/PERCENT = 10/PERCENT = 20/' lambda_function.py
```

Upload the source:

```bash
./upload.sh
```
:::

::: node
```bash
cd ~/dva-cicd-lab
sed -i 's/PERCENT = 10/PERCENT = 20/' index.mjs
```

Upload the source:

```bash
./upload.sh
```
:::

1. In the pipeline, choose **Release change**, and confirm.
2. **Build** fails. Choose the build's link, and look at **Phase details**: it failed in `PRE_BUILD`.
3. Run `./traffic.sh 5`. The customers still get the old version.

### Step 5.2: Correct the test

::: python
Change the price that the test expects:

```bash
cd ~/dva-cicd-lab
sed -i 's/9000/8000/' test_price.py
```

Upload the source:

```bash
./upload.sh
```
:::

::: node
Change the price that the test expects:

```bash
cd ~/dva-cicd-lab
sed -i 's/9000/8000/' price.test.mjs
```

Upload the source:

```bash
./upload.sh
```
:::

1. Choose **Release change** again. This time, the pipeline stops at **Approve**.

![Tested and packed. Now the pipeline waits for a person.](images/ci-cd/waiting.webp)

2. Choose the action **Approve**. In the window, choose **Approve**, write a comment, and submit. In a company, somebody would look at a test system first.
3. When **Deploy** is in progress, wait about 20 seconds, and send customers:

```bash
cd ~/dva-cicd-lab && ./traffic.sh 40
```

About a fifth of the answers come from the new version.

4. After 5 minutes, run `./traffic.sh 10`. The new version has everything.
5. Open the pipeline's tab **Executions**, and note the first characters of the ID of this run. It's your last good release, and you'll need it in Level 7.

- [ ] A wrong release stopped before the approval
- [ ] You saw the canary with your own eyes

> **Exam link:** a run that failed because of an accident, such as a network error, doesn't need a new release. Choose **Retry stage**.

## Level 6: The mistake that no test notices

**Goal:** let the alarm save you.

### Theory: Why tests aren't enough

A test finds only the mistakes that somebody thought of. A canary finds others, because real customers use the new version. But only a few of them do, and only for a short time.

An alarm needs **traffic**. Without requests there are no errors, and a bad version would pass. For a system with few customers at night, send your own test requests during the canary.

### Step 6.1: The coupon

Marketing wants a coupon: with `SUMMER`, customers pay AU$5 less. The new code and its tests are written quickly. All tests send a coupon, because that's what the change is about:

::: python
```bash
cd ~/dva-cicd-lab
cat > lambda_function.py <<'EOF'
import os

PERCENT = 20


def lambda_handler(event, context):
    cents = event["cents"]
    if cents >= 10000:
        cents -= cents * PERCENT // 100
    if event["coupon"].upper() == "SUMMER":
        cents -= 500
    return {"version": os.environ.get("AWS_LAMBDA_FUNCTION_VERSION"), "cents": cents}
EOF
cat > test_price.py <<'EOF'
import unittest

from lambda_function import lambda_handler


class PriceTest(unittest.TestCase):
    def test_coupon(self):
        order = {"cents": 9999, "coupon": "summer"}
        self.assertEqual(lambda_handler(order, None)["cents"], 9499)

    def test_other_coupon(self):
        order = {"cents": 10000, "coupon": "WINTER"}
        self.assertEqual(lambda_handler(order, None)["cents"], 8000)
EOF
```

Run the tests, and upload the source if they pass:

```bash
./test.sh && ./upload.sh
```
:::

::: node
```bash
cd ~/dva-cicd-lab
cat > index.mjs <<'EOF'
const PERCENT = 20;

export const handler = async ({ cents, coupon }) => {
  const off = cents >= 10000 ? Math.floor((cents * PERCENT) / 100) : 0;
  const extra = coupon.toUpperCase() === "SUMMER" ? 500 : 0;
  return { version: process.env.AWS_LAMBDA_FUNCTION_VERSION, cents: cents - off - extra };
};
EOF
cat > price.test.mjs <<'EOF'
import assert from "node:assert/strict";
import { test } from "node:test";
import { handler } from "./index.mjs";

test("a coupon", async () => {
  assert.equal((await handler({ cents: 9999, coupon: "summer" })).cents, 9499);
});

test("another coupon", async () => {
  assert.equal((await handler({ cents: 10000, coupon: "WINTER" })).cents, 8000);
});
EOF
```

Run the tests, and upload the source if they pass:

```bash
./test.sh && ./upload.sh
```
:::

Do you see the mistake? The tests don't.

### Step 6.2: Release it

1. Choose **Release change**, wait for **Approve**, and approve.
2. When **Deploy** is in progress, wait about 20 seconds, and send many customers:

```bash
cd ~/dva-cicd-lab && ./traffic.sh 60
```

Most customers have no coupon, and for them the new version crashes. You see `Unhandled` next to its number.

3. Watch the pipeline. After one or two minutes, **Deploy** fails.

![The alarm stopped the deployment. The old version answers all the requests again.](images/ci-cd/rolled-back.webp)

4. Run `./traffic.sh 20`. There are no errors any more, and only the old version answers. Look at the alias too: it has no weights.

About a fifth of the customers were affected for a minute or two. With an all-at-once release, it would have been **all** of them until somebody noticed.

### Step 6.3: Correct it

First the missing test, then the code:

::: python
```bash
cd ~/dva-cicd-lab
cat >> test_price.py <<'EOF'

    def test_no_coupon(self):
        self.assertEqual(lambda_handler({"cents": 9999}, None)["cents"], 9999)
EOF
```

Run the tests:

```bash
./test.sh
```

Correct the code:

```bash
sed -i 's/event\["coupon"\]/event.get("coupon", "")/' lambda_function.py
```

Run the tests again, and upload the source if they pass:

```bash
./test.sh && ./upload.sh
```
:::

::: node
```bash
cd ~/dva-cicd-lab
cat >> price.test.mjs <<'EOF'

test("no coupon", async () => {
  assert.equal((await handler({ cents: 9999 })).cents, 9999);
});
EOF
```

Run the tests:

```bash
./test.sh
```

Correct the code:

```bash
sed -i 's/cents, coupon }/cents, coupon = "" }/' index.mjs
```

Run the tests again, and upload the source if they pass:

```bash
./test.sh && ./upload.sh
```
:::

The first run fails: now a test knows the mistake. The second passes.

1. In CloudWatch, wait until the alarm says **OK** again. A deployment fails at once if its alarm is already firing.
2. Release, approve, and send 40 customers during the canary. This time, the new version stays.

- [ ] The alarm brought the old version back, without you
- [ ] The mistake now has a test

> **Exam link:** "roll back automatically when errors rise" means a deployment with a **CloudWatch alarm**.

## Level 7: The ways back

**Goal:** undo a release that is healthy, but unwanted.

### Theory: Choose the way back, and the strategy

| Situation | Way back |
| --- | --- |
| Errors during the canary | The alarm does it |
| Healthy, but unwanted | Roll the stage back, or point the alias to the old version |
| Broken after the canary | The same. Automatic: an **On Success** condition, which watches an alarm for a while longer |
| The `Deploy` stage itself fails | Automatic: the box **Configure automatic rollback on stage failure** |
| A step failed by accident, such as a network error | **Retry stage**, without a new release |

| Strategy | What happens | For |
| --- | --- | --- |
| **All at once** | Everything changes in one moment | Test systems |
| **Canary** | A small part, wait, then the rest | Lambda, ECS |
| **Linear** | Equal steps, such as 10% every minute | Lambda, ECS |
| **Rolling** | A few servers at a time, in place | EC2, ECS |
| **Blue/green** | The new version stands next to the old one, then the traffic switches | EC2, ECS. CodeDeploy also calls its Lambda deployments blue/green |

### Step 7.1: Roll back

There are no errors, but the coupon was announced for next week. No alarm can know that.

1. In the pipeline, choose the arrow at the top right of the stage **Deploy**, which starts a rollback.
2. Choose the run from Step 5.2, and start the rollback.

![You choose an earlier run, and the stage deploys its package again.](images/ci-cd/rollback.webp)

3. After the canary, run `./traffic.sh 10`.

The pipeline deployed the **old package** again, without a new build and without an approval. Lambda numbers versions only upwards, so the old code has a new number.

### Step 7.2: Where CodeDeploy fits

**CodeDeploy** shifts traffic in the same way for Lambda and ECS. On EC2 it updates servers instead: one at a time, half of them, or all at once. SAM uses CodeDeploy when you write `DeploymentPreference`. Instead of a pipeline setting, it has a file. Read it, you don't need to run it:

```yaml
version: 0.0
Resources:
  - price:
      Type: AWS::Lambda::Function
      Properties:
        Name: dva-lab-price
        Alias: live
        CurrentVersion: "4"
        TargetVersion: "5"
Hooks:
  - BeforeAllowTraffic: check-before
  - AfterAllowTraffic: check-after
```

- This is the AppSpec file. On EC2 it must be called **`appspec.yml`**. Don't confuse it with `buildspec.yml`.
- **Hooks** are functions that test the new version. `BeforeAllowTraffic` runs **before** a customer sees it, and `AfterAllowTraffic` after the switch. The first would have caught the coupon without a single unhappy customer.
- The strategy has a name such as `CodeDeployDefault.LambdaCanary10Percent5Minutes`.
- On EC2, hooks are scripts, such as `ApplicationStop`, `BeforeInstall`, `ApplicationStart` and `ValidateService`. `ApplicationStop` comes from the **previous** release.

- [ ] The old price is back, with a new version number
- [ ] You can say which file belongs to which service

> **Exam link:** `buildspec.yml` is for CodeBuild, `appspec.yml` for CodeDeploy.

## When something goes wrong

| What you see | Likely cause | What to do |
| --- | --- | --- |
| `YAML_FILE_ERROR` | `buildspec.yml` isn't at the root of the source | Look into `app.zip` with `unzip -l app.zip` |
| `no matching artifact paths found` | `base-directory` or `files` doesn't match | Run `./build.sh` yourself, and look into `dist` |
| `Permission denied` for `./test.sh` | The file isn't executable | `chmod +x test.sh build.sh`, then upload again |
| `AccessDenied` in the build | The **build's** role lacks a permission | Add it to `dva-lab-build-role`, not to the pipeline |
| `AccessDenied` in `Deploy` | The **pipeline's** role lacks it, or the account number is wrong | Check the policy of `dva-lab-pipeline-role` |
| Only one version answers during the canary | The canary hasn't started yet, or it's already over | Look at the weights in the tab **Aliases** |
| The new version answers `Runtime.ImportModuleError` | `Deploy` uses the source instead of the package | Edit the action, and choose **BuildArtifact** |
| The bad version passed the canary | No traffic, or an alarm on the wrong metric | Send requests, and check that the alarm watches `dva-lab-price:live` |
| The deployment fails at once | The alarm was already in `ALARM` | Wait until it says `OK` |
| Two uploads, and only one was released | The mode **Superseded** overtakes waiting runs | Use **Queued** if every run has to arrive |

## Clean up

Delete only what this lab created. Read the name on each page before you confirm. If you skipped a level, skip its items here.

1. **Pipeline:** in CodePipeline, delete `dva-lab-price`.
2. **Build project:** in CodeBuild, delete `dva-lab-price`.
3. **Alarm:** in CloudWatch, delete `dva-lab-price-errors`.
4. **Function:** in Lambda, delete `dva-lab-price`. Its versions and its alias go with it.
5. **Logs:** in CloudWatch, delete the log groups `/aws/lambda/dva-lab-price` and `/aws/codebuild/dva-lab-price`. If there is one whose name ends in `codepipeline/dva-lab-price`, delete it too.
6. **Bucket:** in S3, choose **Empty** and then **Delete** for your `dva-lab-code-` bucket. **Empty** also removes the old versions.
7. **Roles:** in IAM, delete `dva-lab-price-role`, `dva-lab-build-role` and `dva-lab-pipeline-role`.
8. **EventBridge rule:** if you left the rule on in Step 4.3, delete it in EventBridge. Its name starts with `codepipeline-`. Delete its role in IAM too.
9. **Files:** in CloudShell, delete the lab's folder:

```bash
cd ~ && rm -rf ~/dva-cicd-lab
```

- [ ] No pipeline, project, function, alarm, role or bucket of the lab is left

## Flashcards

- What is a Lambda alias? :: A name that points to a version. A release or a rollback only changes where it points.
- Between how many versions can an alias split traffic? :: Two, and both must be published.
- In which order do CodeBuild's phases run? :: `install`, `pre_build`, `build`, `post_build`
- Does `post_build` run after a failed `build`? :: Yes. Check `CODEBUILD_BUILD_SUCCEEDING`, or set `on-failure: ABORT`.
- What does `artifacts` in a buildspec say? :: Which files the build hands over
- Where does a pipeline keep its artifacts? :: In an S3 bucket, the artifact store
- How does a pipeline wait for a person? :: With a manual approval action, for up to 7 days by default
- What is a canary deployment? :: A small part of the traffic first, a wait, then the rest at once
- What is a linear deployment? :: The traffic moves in equal steps at equal intervals.
- How does a deployment notice that the new version is bad? :: A CloudWatch alarm fires, and the traffic goes back.
- `buildspec.yml` or `appspec.yml`? :: The first is for CodeBuild, the second for CodeDeploy.
- What are `BeforeAllowTraffic` hooks for? :: Testing the new version before customers reach it
- A step failed by accident. What now? :: `retry-stage-execution`, without a new release

## Sources

- [Lambda aliases with two versions](https://docs.aws.amazon.com/lambda/latest/dg/configuring-alias-routing.html)
- [buildspec reference](https://docs.aws.amazon.com/codebuild/latest/userguide/build-spec-ref.html)
- [How CodeBuild moves from phase to phase](https://docs.aws.amazon.com/codebuild/latest/userguide/view-build-details-phases.html)
- [Lambda deploy action](https://docs.aws.amazon.com/codepipeline/latest/userguide/action-reference-LambdaDeploy.html)
- [Approvals](https://docs.aws.amazon.com/codepipeline/latest/userguide/approvals-approve-or-reject.html)
- [Rolling back a stage](https://docs.aws.amazon.com/codepipeline/latest/userguide/stage-rollback.html)
- [Deployment configurations in CodeDeploy](https://docs.aws.amazon.com/codedeploy/latest/userguide/deployment-configurations.html)
- [AppSpec hooks](https://docs.aws.amazon.com/codedeploy/latest/userguide/reference-appspec-file-structure-hooks.html)

## Question 1

**Domain:** Testing and Deployment
**Topic:** Buildspec phases

A buildspec runs the tests in `build` and pushes the image to Amazon ECR in `post_build`. One day the tests fail, but the image is pushed anyway.

What is the reason?

- A. The tests ran in the wrong Region
- B. `post_build` also runs after a failed `build`
- C. The service role has too many permissions
- D. The artifact store was full

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** CodeBuild goes on to `post_build` even if `build` fails. Checking `CODEBUILD_BUILD_SUCCEEDING`, setting `on-failure: ABORT`, or testing in `pre_build` prevents it. The Region, the permissions and the artifact store don't decide which phases run.

</details>

## Question 2

**Domain:** Testing and Deployment
**Topic:** Canary

A team wants a new version of a Lambda function to get 10% of the traffic for 5 minutes, and then all of it. If errors rise, the old version must come back without anybody doing anything.

What should the team use?

- A. An all-at-once deployment and a dashboard
- B. A second function in another Region
- C. A canary deployment with a CloudWatch alarm
- D. A linear deployment with 10% every minute

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** A canary moves a small part first and the rest after a wait, and the alarm triggers the rollback. A linear deployment moves traffic in many equal steps. All at once affects everybody, and a dashboard needs somebody to look. Another Region doesn't split the traffic.

</details>

## Question 3

**Domain:** Testing and Deployment
**Topic:** Aliases

Clients call a Lambda function through the alias `live`. After a release, version 8 turns out to be wrong. Version 7 was fine.

What is the FASTEST way back?

- A. Point the alias `live` to version 7
- B. Upload the old code to `$LATEST`
- C. Delete version 8
- D. Give every client the ARN of version 7

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The alias change takes effect in moments, and nothing is built. The upload to `$LATEST` doesn't change what the alias points to. A version can't be deleted while an alias uses it. Changing every client is slow, and exactly what an alias avoids.

</details>

## Question 4

**Domain:** Security
**Topic:** Roles in a pipeline

The `Build` stage of a pipeline fails. The build log says `AccessDenied` for reading a parameter from Parameter Store. The developer can read the parameter.

Which identity needs the permission?

- A. The developer's IAM user
- B. The pipeline's service role
- C. The Lambda function's execution role
- D. The CodeBuild project's service role

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Commands in a build run with the project's service role. The pipeline's role only starts the build. The execution role belongs to the running function, and the developer isn't involved in the build at all.

</details>

## Question 5

**Domain:** Troubleshooting and Optimization
**Topic:** Canary without traffic

A canary deployment with an alarm on the function's errors ran at 3 am and succeeded. At 9 am, every request to the new version fails.

What is the MOST likely reason that the alarm didn't help?

- A. Alarms don't work at night
- B. There were hardly any requests during the canary, so there were no errors to count
- C. A canary always sends traffic only to the old version
- D. The function had too much memory

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Without requests, the metric stays empty and the alarm stays quiet. Test requests during the canary, or a `BeforeAllowTraffic` hook, would have found the mistake. A canary does send a part of the traffic to the new version. Memory and the time of day don't matter for the alarm.

</details>
