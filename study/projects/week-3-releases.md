# Week 3 project: releases that don't wake you at night

**Domains:** Testing and Deployment, Troubleshooting and Optimization, Development with AWS Services

A shop asks one small function for its prices. The code is five lines long, and it isn't the problem. The problem is each **change**: in this project, five harmless-looking changes reach the customers and do damage. After each one, you build the part of a release process that would have stopped it.

```flow
You change the code
**CodeBuild**: runs the tests on a clean computer, and stores one package
**SAM** and **CloudFormation**: the same template for test and production
**Version** and **alias**: a canary first, and a way back in one second
**Parameter Store**: a flag switches the new feature on, without a release
```

> **How to use a project:** every stage has the same four parts. **Build it simply**, **Watch it break**, **Fix it**, **Prove it**. Before you read the fix, say aloud what you would do.

## Objectives

- [ ] Take back a bad release in one second
- [ ] Show a new version to a few customers first, and let a script decide
- [ ] Create test and production from one template
- [ ] Make sure that no release can skip the tests
- [ ] Switch a feature on and off without a deployment

## Stage 0: Get ready

### What you need

- An AWS account that you use for learning, never one that runs real systems
- An IAM identity that can manage Lambda, S3, CodeBuild, CloudFormation, Systems Manager, IAM and CloudWatch Logs. Don't use the root user.
- AWS CLI version 2, `zip`, `curl`, and a terminal running bash or zsh. On Windows, use WSL.

The code is in **Node.js** and runs on AWS, so you don't have to install it, unless a stage says so.

### Step 0.1: Make a folder

```bash
mkdir -p ~/dva-releases && cd ~/dva-releases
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

Stages 3 to 5 also need the [AWS SAM CLI](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html). Check that it is there:

```bash
sam --version
```

> **Cost:** a few cents. CodeBuild has 100 free build minutes a month, and the rest stays within the free usage of most accounts. Finish with the clean-up.

## Stage 1: The way back is missing

**Goal:** undo a release faster than a customer can complain.

### Build it simply

Orders of 100 dollars or more get 10% off. Amounts are in cents.

Save this as `price.mjs`:

```javascript
export const handler = async ({ cents }) => {
  const off = cents >= 10000 ? Math.floor(cents / 10) : 0;
  return { cents: cents - off, version: process.env.AWS_LAMBDA_FUNCTION_VERSION };
};
```

Create the function:

```bash
./role.sh price
./deploy.sh price
```

Ask for a price:

```bash
./invoke.sh price '{"cents": 20000}'
```

200 dollars become 180. The shop calls `dva-lab-price` directly, so every `./deploy.sh price` reaches the customers at once.

### Watch it break

Somebody tidies up the code and makes a typing mistake:

```bash
perl -pi -e 's/Math\.floor/Math.flor/' price.mjs
./deploy.sh price
```

The next customer wants to pay:

```bash
./invoke.sh price '{"cents": 20000}'
```

The shop is down. Now count what you need to repair it: find the mistake, or find the old code on somebody's laptop, pack it, upload it, and hope that it is really the old code. Lambda has kept **nothing** of the previous state, because `$LATEST` is overwritten each time.

### Fix it: versions and an alias

Repair the code first:

```bash
perl -pi -e 's/Math\.flor/Math.floor/' price.mjs
./deploy.sh price
```

From now on, each release becomes a **version**: a photo of code and settings that never changes.

Save this as `publish.sh`. It uploads the code and prints the number of the new version:

```bash
#!/bin/bash
set -e
./deploy.sh price > /dev/null
aws lambda publish-version --function-name dva-lab-price --query Version --output text
```

Publish version 1:

```bash
chmod +x publish.sh
./publish.sh
```

The customers use an **alias**, a name that points to one version:

```bash
aws lambda create-alias --function-name dva-lab-price --name live \
  --function-version 1 --query AliasArn
```

Save this as `switch.sh`. It points the alias to another version:

```bash
#!/bin/bash
aws lambda update-alias --function-name dva-lab-price --name live \
  --function-version "$1" --routing-config 'AdditionalVersionWeights={}' --query FunctionVersion
```

### Prove it

Make the same mistake again, and release it as version 2:

```bash
chmod +x switch.sh
perl -pi -e 's/Math\.floor/Math.flor/' price.mjs
./publish.sh
```

The customers don't notice yet, because `live` still points to version 1:

```bash
./invoke.sh price:live '{"cents": 20000}'
```

Switch to version 2, and the shop is down again:

```bash
./switch.sh 2
./invoke.sh price:live '{"cents": 20000}'
```

Go back:

```bash
./switch.sh 1
./invoke.sh price:live '{"cents": 20000}'
```

The way back took one command and no upload. You can look for the mistake **afterwards**, in peace.

Correct the code:

```bash
perl -pi -e 's/Math\.flor/Math.floor/' price.mjs
```

- [ ] You can say why uploading a version and releasing it are two different things

> **For the exam:** callers must use the alias's ARN. Permissions, event source mappings and API integrations belong to the alias too. Somebody who calls the function without a name after the colon still gets `$LATEST`.

## Stage 2: It worked when I tried it

**Goal:** let a mistake hit few customers, and let a script stop it.

### Build it simply

Customers with the coupon WELCOME should get 5 dollars off.

```bash
cat > price.mjs <<'EOF'
export const handler = async ({ cents, coupon }) => {
  const code = coupon.toUpperCase();
  const off = (cents >= 10000 ? Math.floor(cents / 10) : 0) + (code === "WELCOME" ? 500 : 0);
  return { cents: cents - off, version: process.env.AWS_LAMBDA_FUNCTION_VERSION };
};
EOF
./publish.sh
```

The developer tries version 3 before the release:

```bash
./invoke.sh price:3 '{"cents": 20000, "coupon": "welcome"}'
```

175 dollars. It works.

### Watch it break

Save this as `traffic.sh`. It plays your customers. Only one in four has a coupon:

```bash
#!/bin/bash
customer() {
  payload='{"cents": 20000}'
  if [ $(($1 % 4)) = 0 ]; then payload='{"cents": 20000, "coupon": "welcome"}'; fi
  aws lambda invoke --function-name dva-lab-price:live --payload "$payload" \
    --cli-binary-format raw-in-base64-out \
    --query '[ExecutedVersion, FunctionError]' --output text /dev/null
}
export -f customer
seq "$1" | xargs -P 5 -I{} bash -c 'customer {}' | sort | uniq -c
```

Release version 3 to everybody, and let 40 customers in:

```bash
chmod +x traffic.sh
./switch.sh 3
./traffic.sh 40
```

The columns are the number of customers, the version and the error. 30 of 40 customers get an error, because without a coupon, `coupon` is `undefined`. The developer only tried it **with** one.

Go back:

```bash
./switch.sh 1
```

You were quick, but 30 customers were hit. Real traffic always contains cases that nobody thought of. So the question isn't how to prevent every mistake, but how many people meet it.

### Fix it: a canary

An alias can split the traffic between two versions. The new one first gets a small part, and a script watches it.

Save this as `canary.sh`:

```bash
#!/bin/bash
new=$1
aws lambda update-alias --function-name dva-lab-price --name live \
  --routing-config "AdditionalVersionWeights={$new=0.2}" --query RoutingConfig --output text > /dev/null
echo "version $new gets 20% of the customers"
./traffic.sh 60 | tee canary.txt
errors=$(awk -v new="$new" '$2 == new && $3 != "None" {sum += $1} END {print sum + 0}' canary.txt)
if [ "$errors" -gt 0 ]; then
  aws lambda update-alias --function-name dva-lab-price --name live \
    --routing-config 'AdditionalVersionWeights={}' --query FunctionVersion > /dev/null
  echo "version $new made $errors errors: everybody is back on the old version"
  exit 1
fi
./switch.sh "$new" > /dev/null
echo "version $new is live for everybody"
```

In real life, your customers make the traffic, and the script reads the `Errors` metric of the new version for 5 or 10 minutes.

### Prove it

Release version 3 again, with the canary:

```bash
chmod +x canary.sh
./canary.sh 3
```

About 9 customers were hit instead of 45, and nobody had to be awake. Correct the mistake, and publish version 4:

```bash
perl -pi -e 's/coupon\.toUpperCase/coupon?.toUpperCase/' price.mjs
./publish.sh
```

Release it the same way:

```bash
./canary.sh 4
```

- [ ] You can say what the canary needs in order to find a mistake

> **For the exam:** CodeDeploy does this job for Lambda. `Canary10Percent5Minutes` gives 10% for 5 minutes, and then everything. `Linear10PercentEvery1Minute` grows in steps. `AllAtOnce` is the quickest. A CloudWatch **alarm** triggers the rollback.

## Stage 3: But it runs in the test environment

**Goal:** make test and production equal, and keep them equal.

### Build it simply

The discount should no longer be a fixed number in the code. It moves into an environment variable:

```bash
cat > price.mjs <<'EOF'
export const handler = async ({ cents, coupon }) => {
  const code = coupon?.toUpperCase();
  const percent = Number(process.env.PERCENT);
  const off = (cents >= 10000 ? Math.floor((cents * percent) / 100) : 0) + (code === "WELCOME" ? 500 : 0);
  return { cents: cents - off, version: process.env.AWS_LAMBDA_FUNCTION_VERSION };
};
EOF
```

You have learned your lesson and try it in a test environment first. You make one by hand, and set the variable:

```bash
cp price.mjs price-try.mjs
./role.sh price-try
./deploy.sh price-try PERCENT=10
```

Somebody finds it slow, and gives it more memory:

```bash
aws lambda update-function-configuration --function-name dva-lab-price-try \
  --memory-size 1024 --query MemorySize
aws lambda wait function-updated-v2 --function-name dva-lab-price-try
```

Try it:

```bash
./invoke.sh price-try '{"cents": 20000}'
```

Correct: 180 dollars.

### Watch it break

So you release it to production, even with the canary:

```bash
./publish.sh
./canary.sh 5
```

No errors. Ask for a price as a customer:

```bash
./invoke.sh price:live '{"cents": 20000}'
```

The price is **`null`**. In production, nobody set `PERCENT`. And the canary found nothing, because a wrong answer isn't an error.

Compare the two environments:

```bash
for name in price price-try; do
  aws lambda get-function-configuration --function-name "dva-lab-$name" \
    --query "[FunctionName, MemorySize, Environment.Variables.PERCENT]" --output text
done
```

They differ in two places, and that is only what you **know** of. Each manual change makes the gap wider. Your test tests something that doesn't exist in production.

Go back:

```bash
./switch.sh 4
```

### Fix it: one template, two stages

Describe the function **with** its settings in a file, and create both environments from it.

Save this as `template.yaml`:

```yaml
AWSTemplateFormatVersion: "2010-09-09"
Transform: AWS::Serverless-2016-10-31
Description: DVA lab - the price function of a shop

Parameters:
  Stage:
    Type: String
    AllowedValues: [test, prod]

Resources:
  Price:
    Type: AWS::Serverless::Function
    Properties:
      FunctionName: !Sub dva-lab-shop-${Stage}
      CodeUri: price.zip
      Handler: price.handler
      Runtime: nodejs24.x
      Architectures: [arm64]
      MemorySize: 256
      Timeout: 10
      AutoPublishAlias: live
      Environment:
        Variables:
          PERCENT: "10"
```

`AutoPublishAlias` publishes a version and moves the alias `live` whenever the code changes. That is your `publish.sh` and `switch.sh` in one line.

Create a bucket for the packages:

```bash
echo 'export BUCKET=dva-lab-releases-${ACCOUNT_ID}' >> lab.env
source lab.env
aws s3api create-bucket --bucket "$BUCKET" --query Location \
  --create-bucket-configuration "LocationConstraint=$AWS_REGION"
```

Save this as `stack.sh`. It creates or updates one environment:

```bash
#!/bin/bash
if ! sam deploy --stack-name "dva-lab-shop-$1" --region "$AWS_REGION" --s3-bucket "$BUCKET" \
  --capabilities CAPABILITY_IAM --no-confirm-changeset --no-fail-on-empty-changeset \
  --parameter-overrides "Stage=$1" > "$1.log" 2>&1; then
  tail -n 15 "$1.log"
  exit 1
fi
aws cloudformation describe-stacks --stack-name "dva-lab-shop-$1" \
  --query "Stacks[0].[StackName, StackStatus]" --output text
```

Create the test environment:

```bash
chmod +x stack.sh
./stack.sh test
```

Try it there:

```bash
./invoke.sh shop-test:live '{"cents": 20000}'
```

Create production from the same file:

```bash
./stack.sh prod
```

### Prove it

Ask production for the price:

```bash
./invoke.sh shop-prod:live '{"cents": 20000}'
```

Compare the two:

```bash
for stage in test prod; do
  aws lambda get-function-configuration --function-name "dva-lab-shop-$stage" \
    --query "[FunctionName, MemorySize, Environment.Variables.PERCENT]" --output text
done
```

Only the name differs, and that is written in the template. A forgotten variable would now be missing in **test** as well, where you notice it. And the whole history of your settings is in Git, next to the code.

- [ ] You can say where you would change the memory now

> **For the exam:** differences that you **want**, such as a smaller size in test, belong in `Parameters`, `Mappings` or `Conditions`. **Drift detection** finds changes that somebody made by hand. Without `AutoPublishAliasAllProperties`, SAM publishes a new version only when the **code** changes, not for a new variable alone.

## Stage 4: Friday, 5 pm, no time for tests

**Goal:** make the tests impossible to forget.

### Build it simply

The team writes tests. Save this as `price.test.mjs`:

```javascript
import assert from "node:assert/strict";
import { test } from "node:test";
import { handler } from "./price.mjs";

process.env.PERCENT = "10";

test("below 100 dollars, there is no discount", async () => {
  assert.equal((await handler({ cents: 9999 })).cents, 9999);
});

test("from exactly 100 dollars, 10% is off", async () => {
  assert.equal((await handler({ cents: 10000 })).cents, 9000);
});

test("the coupon takes off 5 dollars", async () => {
  assert.equal((await handler({ cents: 20000, coupon: "welcome" })).cents, 17500);
});
```

The rule says: "Please run the tests before each release."

### Watch it break

Mia changes one character on Friday at 5 pm. Such a small change can't break anything, so the tests can wait until Monday:

```bash
perl -pi -e 's/cents >= 10000/cents > 10000/' price.mjs
zip -q price.zip price.mjs
./stack.sh prod
```

A customer buys for exactly 100 dollars:

```bash
./invoke.sh shop-prod:live '{"cents": 10000}'
```

They pay the full price. The test for this case **exists**. It just didn't run. A rule that people can forget will be forgotten, usually on a Friday.

### Fix it: CodeBuild decides

A clean computer runs the tests. Only if they pass does it store a package, and only such a package gets released.

Save this as `buildspec.yml`:

```yaml
version: 0.2
phases:
  install:
    runtime-versions:
      nodejs: 24
  build:
    on-failure: ABORT
    commands:
      - node --test price.test.mjs
artifacts:
  files:
    - price.mjs
```

Write the trust policy and the permissions of the build:

```bash
cat > build-trust.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": { "Service": "codebuild.amazonaws.com" },
      "Action": "sts:AssumeRole"
    }
  ]
}
EOF
cat > build-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["logs:CreateLogGroup", "logs:CreateLogStream", "logs:PutLogEvents"],
      "Resource": "arn:aws:logs:${AWS_REGION}:${ACCOUNT_ID}:log-group:/aws/codebuild/dva-lab-price*"
    },
    {
      "Effect": "Allow",
      "Action": ["s3:GetObject", "s3:GetObjectVersion", "s3:PutObject"],
      "Resource": "arn:aws:s3:::${BUCKET}/*"
    },
    {
      "Effect": "Allow",
      "Action": ["s3:GetBucketAcl", "s3:GetBucketLocation"],
      "Resource": "arn:aws:s3:::${BUCKET}"
    }
  ]
}
EOF
```

Create the role:

```bash
aws iam create-role --role-name dva-lab-build-role --query Role.RoleName \
  --assume-role-policy-document file://build-trust.json
aws iam put-role-policy --role-name dva-lab-build-role --policy-name access \
  --policy-document file://build-policy.json
sleep 10
```

Create the project. Each build stores its package under its own ID:

```bash
cat > project.json <<EOF
{
  "name": "dva-lab-price",
  "source": { "type": "S3", "location": "${BUCKET}/source.zip" },
  "artifacts": {
    "type": "S3",
    "location": "${BUCKET}",
    "path": "builds",
    "namespaceType": "BUILD_ID",
    "name": "price.zip",
    "packaging": "ZIP"
  },
  "environment": {
    "type": "ARM_CONTAINER",
    "image": "aws/codebuild/amazonlinux-aarch64-standard:4.0",
    "computeType": "BUILD_GENERAL1_SMALL"
  },
  "serviceRole": "arn:aws:iam::${ACCOUNT_ID}:role/dva-lab-build-role"
}
EOF
aws codebuild create-project --cli-input-json file://project.json --query project.name
```

The template no longer takes a file from a laptop. It takes the **place** of a package:

```bash
perl -pi -e 's/^Resources:/  Bucket:\n    Type: String\n  Package:\n    Type: String\n\nResources:/; s/^( *)CodeUri: price.zip/$1CodeUri:\n$1  Bucket: !Ref Bucket\n$1  Key: !Ref Package/' template.yaml
```

Save this as `stack.sh`. The second value is the package:

```bash
#!/bin/bash
if ! sam deploy --stack-name "dva-lab-shop-$1" --region "$AWS_REGION" --s3-bucket "$BUCKET" \
  --capabilities CAPABILITY_IAM --no-confirm-changeset --no-fail-on-empty-changeset \
  --parameter-overrides "Stage=$1" "Bucket=$BUCKET" "Package=$2" > "$1.log" 2>&1; then
  tail -n 15 "$1.log"
  exit 1
fi
aws cloudformation describe-stacks --stack-name "dva-lab-shop-$1" \
  --query "Stacks[0].[StackName, StackStatus]" --output text
```

Save this as `ship.sh`. It is now the **only** way to production:

```bash
#!/bin/bash
set -e
rm -f source.zip
zip -q source.zip buildspec.yml price.mjs price.test.mjs
aws s3 cp source.zip "s3://$BUCKET/source.zip" --quiet
id=$(aws codebuild start-build --project-name dva-lab-price --query build.id --output text)
status=IN_PROGRESS
while [ "$status" = IN_PROGRESS ]; do
  sleep 5
  status=$(aws codebuild batch-get-builds --ids "$id" --query "builds[0].buildStatus" --output text)
done
echo "build: $status"
if [ "$status" != SUCCEEDED ]; then
  aws logs get-log-events --log-group-name /aws/codebuild/dva-lab-price --log-stream-name "${id#*:}" \
    --query "events[].[message]" --output text | grep -E "^(not ok|✖)" | sort -u
  exit 1
fi
./stack.sh test "builds/${id#*:}/price.zip"
./stack.sh prod "builds/${id#*:}/price.zip"
```

### Prove it

Mia ships the same change with the new script:

```bash
chmod +x ship.sh
./ship.sh
```

The build fails and names the test. Nothing was released. Correct the character and ship again:

```bash
perl -pi -e 's/cents > 10000/cents >= 10000/' price.mjs
./ship.sh
```

The customer with 100 dollars gets the discount again:

```bash
./invoke.sh shop-prod:live '{"cents": 10000}'
```

Test and production got **the same package**. It was built once, and tested before. If you built it again for production, you would release something that nobody has tested.

- [ ] You can say how Mia could still go around `ship.sh`, and what would prevent it

> **For the exam:** in a team, **CodePipeline** does the work of `ship.sh` after each push, and a **manual approval** can stand before production. People then lose the permission `lambda:UpdateFunctionCode` in production. Only the pipeline's role keeps it.

## Stage 5: Switch it off, now!

**Goal:** separate "the code is there" from "the customers see it".

### Build it simply

Marketing wants a summer sale with 10% more, starting on Monday at 9 am. The simplest way is to write it into the code and release it on time:

```bash
cp price.mjs price.before.mjs
perl -pi -e 's/Number\(process\.env\.PERCENT\)/Number(process.env.PERCENT) + 10/' price.mjs
perl -pi -e 's/, 9000\)/, 8000)/; s/, 17500\)/, 15500)/' price.test.mjs
time ./ship.sh
```

Ask for a price:

```bash
./invoke.sh shop-prod:live '{"cents": 20000}'
```

160 dollars. The sale is on.

### Watch it break

At 9:20 the boss calls: the sale was agreed for members only, switch it off **now**. You have to change code **and** tests back, and release again:

```bash
mv price.before.mjs price.mjs
perl -pi -e 's/, 8000\)/, 9000)/; s/, 15500\)/, 17500)/' price.test.mjs
time ./ship.sh
```

On AWS, this takes some minutes while the sale goes on. You could move the alias back, but that would also take back every other change in the release. And you can't show the sale to only some customers.

### Fix it: a feature flag

The new code goes to production early, but **switched off**. A parameter says what percentage of the customers sees it.

```bash
for stage in test prod; do
  aws ssm put-parameter --name "/dva-lab/$stage/summer" --type String --value 0 --query Version
done
```

Save this as `price.mjs`:

```javascript
import { createHash } from "node:crypto";

let flag = { until: 0 };

const summerShare = async () => {
  if (!process.env.FLAG) return 0;
  if (flag.until < Date.now()) {
    const { GetParameterCommand, SSMClient } = await import("@aws-sdk/client-ssm");
    const { Parameter } = await new SSMClient({}).send(new GetParameterCommand({ Name: process.env.FLAG }));
    flag = { share: Number(Parameter.Value), until: Date.now() + 30_000 };
  }
  return flag.share;
};

// The same customer always gets the same number from 0 to 99.
const numberOf = (customer) => createHash("sha256").update(customer).digest().readUInt32BE(0) % 100;

export const handler = async ({ cents, coupon, customer = "" }) => {
  const code = coupon?.toUpperCase();
  const summer = numberOf(customer) < (await summerShare());
  const percent = Number(process.env.PERCENT) + (summer ? 10 : 0);
  const off = (cents >= 10000 ? Math.floor((cents * percent) / 100) : 0) + (code === "WELCOME" ? 500 : 0);
  return { cents: cents - off, version: process.env.AWS_LAMBDA_FUNCTION_VERSION };
};
```

- **The flag is read again after 30 seconds**, so a change reaches everybody quickly, without a call for each request.
- **`numberOf`** makes sure that Ana doesn't see the sale on one page and lose it on the next.
- **The SDK is loaded only when it is needed.** So the tests run without it, and without AWS.

Tell the function where its flag is, and allow it to read it:

```bash
cat >> template.yaml <<'EOF'
          FLAG: !Sub /dva-lab/${Stage}/summer
      Policies:
        - Version: "2012-10-17"
          Statement:
            - Effect: Allow
              Action: ssm:GetParameter
              Resource: !Sub arn:aws:ssm:${AWS::Region}:${AWS::AccountId}:parameter/dva-lab/${Stage}/summer
EOF
```

Ship it, in the middle of an ordinary day:

```bash
./ship.sh
```

### Prove it

Save this as `shop.sh`. Ten customers ask for the price of the same 200 dollars:

```bash
#!/bin/bash
for customer in ana ben carla dina emil farah gita hugo ida jon; do
  aws lambda invoke --function-name dva-lab-shop-prod:live --cli-binary-format raw-in-base64-out \
    --payload "{\"cents\": 20000, \"customer\": \"$customer\"}" reply.json > /dev/null
  echo "$customer $(sed -E 's/.*"cents": ?([0-9]+).*/\1/' reply.json)"
done | paste -s -d ',' -
```

Save this as `flag.sh`. It changes the flag in production, and waits until everybody has read it:

```bash
#!/bin/bash
aws ssm put-parameter --name /dva-lab/prod/summer --overwrite --value "$1" --query Version > /dev/null
sleep 35
```

The code is live, but the sale isn't:

```bash
chmod +x shop.sh flag.sh
./shop.sh
```

Show it to 40% of the customers:

```bash
./flag.sh 40
./shop.sh
```

Ask again. The same customers see the sale:

```bash
./shop.sh
```

Show it to everybody:

```bash
./flag.sh 100
./shop.sh
```

The boss calls. Switch it off:

```bash
./flag.sh 0
./shop.sh
```

No build, no release, and nothing else was taken back.

- [ ] You can say what should happen with the flag when the sale is over for good

> **For the exam:** **AWS AppConfig** is the service made for feature flags. It checks a new value before it goes live, spreads it step by step, and rolls back when an alarm rings. Parameter Store is enough for simple cases.

## What you built

| It broke because | You added | Remember |
| --- | --- | --- |
| The old code was gone | Versions and an alias | First the way back, then the release |
| Everybody got the new version at once | A canary with a script | Few people should meet a mistake |
| Test and production were made by hand | One SAM template | What isn't in the template doesn't exist |
| Somebody skipped the tests | CodeBuild before each release | Build once, release the same package |
| A feature hung on a release | A feature flag | Released isn't the same as switched on |

### Go further

- [ ] Add `DeploymentPreference` with `Canary10Percent5Minutes` and an alarm to the template. Then CodeDeploy does the work of `canary.sh`.
- [ ] Replace `ship.sh` with a CodePipeline that waits for your approval before production.
- [ ] Move the flag to AWS AppConfig.

## Clean up

Delete both stacks:

```bash
source lab.env
for stage in test prod; do
  aws cloudformation delete-stack --stack-name "dva-lab-shop-$stage"
  aws cloudformation wait stack-delete-complete --stack-name "dva-lab-shop-$stage"
  aws ssm delete-parameter --name "/dva-lab/$stage/summer"
  aws logs delete-log-group --log-group-name "/aws/lambda/dva-lab-shop-$stage"
done
```

Delete the build project and its role:

```bash
aws codebuild delete-project --name dva-lab-price
aws logs delete-log-group --log-group-name /aws/codebuild/dva-lab-price
aws iam delete-role-policy --role-name dva-lab-build-role --policy-name access
aws iam delete-role --role-name dva-lab-build-role
```

Delete the two functions that you made by hand:

```bash
for name in price price-try; do
  aws lambda delete-function --function-name "dva-lab-$name"
  aws logs delete-log-group --log-group-name "/aws/lambda/dva-lab-$name"
  aws iam detach-role-policy --role-name "dva-lab-$name-role" \
    --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
  aws iam delete-role --role-name "dva-lab-$name-role"
done
```

Empty and delete the bucket:

```bash
aws s3 rm "s3://$BUCKET" --recursive --quiet
aws s3api delete-bucket --bucket "$BUCKET"
```

Check that nothing is left. All four lists should be empty:

```bash
aws lambda list-functions --query "Functions[?starts_with(FunctionName, 'dva-lab')].FunctionName"
aws cloudformation list-stacks --stack-status-filter CREATE_COMPLETE UPDATE_COMPLETE \
  --query "StackSummaries[?starts_with(StackName, 'dva-lab')].StackName"
aws iam list-roles --query "Roles[?starts_with(RoleName, 'dva-lab')].RoleName"
aws s3api list-buckets --query "Buckets[?starts_with(Name, 'dva-lab')].Name"
```

- [ ] All four lists are empty

## Flashcards

- What is a Lambda version? :: A fixed copy of a function's code and settings, with a number.
- How do you roll back a function that is called through an alias? :: Point the alias to the previous version.
- Between how many versions can an alias split traffic? :: Two, and both must be published.
- What does `AutoPublishAlias` do in a SAM template? :: It publishes a version when the code changes, and moves the alias to it.
- Why should test and production use the same package? :: Only that package was tested. A second build could be different.
- A canary shows no errors, but customers get wrong prices. Why? :: The canary watched only errors. You also have to measure correct results.
- What is a feature flag? :: A setting that switches code on or off while it runs, without a deployment.
- Which AWS service manages feature flags, with validation and rollback? :: AWS AppConfig.

## Sources

- [Lambda function versions](https://docs.aws.amazon.com/lambda/latest/dg/configuration-versions.html)
- [Implement Lambda canary deployments using a weighted alias](https://docs.aws.amazon.com/lambda/latest/dg/configuring-alias-routing.html)
- [Deploying serverless applications gradually with AWS SAM](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/automating-updates-to-serverless-apps.html)
- [Build specification reference for CodeBuild](https://docs.aws.amazon.com/codebuild/latest/userguide/build-spec-ref.html)
- [What is AWS AppConfig?](https://docs.aws.amazon.com/appconfig/latest/userguide/what-is-appconfig.html)

## Question 1

**Domain:** Testing and Deployment
**Topic:** AWS Lambda

A developer wants to send 10% of the requests to a new version of a Lambda function, and the rest to the current one. Going back must be possible at once.

Which solution needs the LEAST effort?

- A. Create a second function, and let the client choose at random
- B. Use an alias with a weighted routing configuration
- C. Put an Application Load Balancer in front of two functions
- D. Deploy the new code to `$LATEST` for 10% of the time

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** An alias can split traffic between two published versions, and one command takes it back. A and C also split traffic, but need more parts and changes. With D, all customers get the new code while it is there.

</details>

## Question 2

**Domain:** Testing and Deployment
**Topic:** AWS SAM

A function works in the test environment and fails in production, because an environment variable is missing there. Both were set up by hand.

What prevents this kind of mistake in the future?

- A. A checklist for the person who makes the release
- B. More memory for the production function
- C. One SAM template for both environments, with parameters for wanted differences
- D. Copying the production function to test once a month

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Both environments come from the same description, so a missing variable is missing in test too. People forget checklists (A), memory isn't the problem (B), and a copy (D) is soon out of date.

</details>

## Question 3

**Domain:** Testing and Deployment
**Topic:** AWS AppConfig

A team wants to release new code during the day, but show the new feature to customers only on a later date, gradually, and with an automatic rollback if errors rise.

Which service fits BEST?

- A. AWS AppConfig with a feature flag and a deployment strategy
- B. An environment variable of the function
- C. AWS CodeBuild with a scheduled build
- D. Amazon S3 with a versioned settings file

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** AppConfig spreads a new value step by step and goes back when a CloudWatch alarm rings. Changing a variable (B) is a deployment for everybody at once. C releases code, not features. With D, you would have to write the gradual change and the rollback yourself.

</details>
