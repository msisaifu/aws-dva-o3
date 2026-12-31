# AWS console-এ VPC ল্যাব

**Domains:** Security, Troubleshooting and Optimization, Development with AWS Services

এটি VPC ল্যাবের console সংস্করণ। আপনি একটি function-কে private network-এ আটকে দেবেন, দেখবেন প্রতিটি call ঝুলে থাকে, আর একটি একটি করে দরজা খুলবেন। Code কখনো বদলায় না। বদলায় শুধু route, endpoint ও security group, আর পরীক্ষায় ঠিক এটিই জিজ্ঞেস করা হয়। সবকিছু click করে বানাবেন, আর গুরুত্বপূর্ণ পর্দাগুলোর আসল screenshot দেওয়া আছে। **প্রতিটি লেভেল শুরু হয় তত্ত্ব দিয়ে, তারপর সেটি console-এ হাতে-কলমে করবেন।** সব code **Python ও Node.js**-এ আছে।

```flow
**লেভেল 1 থেকে 3:** যে function নিজের network পরীক্ষা করে, একটি private network, আর নীরবতা
**লেভেল 4 থেকে 5:** একটি gateway endpoint ও একটি interface endpoint
**লেভেল 6 থেকে 7:** দরজাগুলোর ওপর policy
**লেভেল 8:** Internet-এর জন্য একটি NAT gateway
**লেভেল 9:** একটি template থেকে network
```

লেভেলগুলোর নম্বর ও বিষয় [CLI সংস্করণের](vpc.bn.html) মতোই। দুটিই করলে ভালো অনুশীলন হয়, তবে একটি পরিষ্কার করে অন্যটি শুরু করুন, কারণ দুটিতে একই নাম ব্যবহার করা হয়েছে। প্রতিটি লেভেলের শেষে একটি checklist আছে, তাই সেখানে সহজেই থামতে পারেন।

## Objectives

- [ ] Private subnet, route table ও security group-সহ একটি VPC বানানো
- [ ] একটি function-কে তার সঙ্গে যুক্ত করা, আর function কী হারায় তা ব্যাখ্যা করা
- [ ] Gateway endpoint দিয়ে DynamoDB, আর interface endpoint দিয়ে Secrets Manager-এ পৌঁছানো
- [ ] বন্ধ network আর অনুপস্থিত অনুমতির পার্থক্য ধরতে পারা
- [ ] Policy দিয়ে একটি endpoint সীমিত করা, আর একটি secret-কে একটি endpoint-এ সীমিত করা
- [ ] কখন শুধু NAT gateway-ই কাজে লাগে, আর তার খরচ কত, তা বলতে পারা

## লেভেল 0: প্রস্তুতি

### যা যা লাগবে

- শেখার জন্য আলাদা একটি AWS account। যে account-এ আসল system চলে, সেটি কখনো নয়।
- এমন একটি IAM identity, যা VPC, Lambda, IAM, DynamoDB, Secrets Manager, S3 ও CloudFormation পরিচালনা করতে পারে। Root user ব্যবহার করবেন না।
- একটি web browser। কয়েকটি ধাপে **AWS CloudShell** লাগবে, যা console-এর ভেতরের একটি terminal।
- লেভেল 9-এর জন্য zip file বানানোর একটি উপায়

Lambda নতুন লাগছে? আগে [Lambda console ল্যাব](lambda-console.bn.html) করুন।

> যেকোনো code block-এর ওপরের ট্যাব থেকে **আপনার ভাষা বেছে নিন**: Python বা Node.js। শেষ পর্যন্ত সেটিই রাখুন।

> **খরচ:** VPC, subnet, route table, security group ও gateway endpoint বিনামূল্যে। দুটি জিনিসে **প্রতি ঘণ্টায় টাকা লাগে, কেউ ব্যবহার না করলেও**: একটি interface endpoint (লেভেল 5 ও 7, প্রতিটি Availability Zone-এর জন্য ঘণ্টায় এক US সেন্টের একটু বেশি), আর একটি NAT gateway (লেভেল 8, ঘণ্টায় প্রায় ছয় US সেন্ট, সঙ্গে তার public address ও data)।

> **প্রায় বিনা খরচেই এই ল্যাব করা যায়।** লেভেল 5, 7 ও 8 না বানিয়ে শুধু পড়ুন, আর বাকি সব করুন। ঘণ্টার খরচ এড়াতে আমরা এই তিনটি লেভেল শুধু ছবির form পর্যন্ত পরীক্ষা করেছি। সেগুলোর ফলাফল CLI সংস্করণে যেমন আছে তেমনই লেখা। বানাতে চাইলে এক বসায় করুন, আর শেষ হওয়ামাত্র মুছে ফেলুন।

### ধাপ 0.1: Region বেছে নিন

1. AWS console-এ sign in করুন, ওপরে ডান দিকের Region menu খুলে **Asia Pacific (Singapore)**, `ap-southeast-1` বেছে নিন।

Screenshot-গুলো 2026 সালের ডিসেম্বরে নেওয়া। AWS প্রায়ই console বদলায়, তাই কোনো বোতাম অন্য জায়গায় থাকতে পারে। ছবি ও লেখায় `111122223333` মানে আপনার account number। **এর জায়গায় নিজেরটি বসান।** ছবির অন্য ID-গুলোও আপনার থেকে আলাদা হবে।

### ধাপ 0.2: পৌঁছানোর মতো দুটি জিনিস তৈরি করুন

1. **DynamoDB**-তে **Create table** চাপুন। নাম দিন `dva-lab-orders`, আর partition key `id`, ধরন **String**। Default setting রেখে তৈরি করুন।
2. ওপরের CloudShell icon চাপুন, আর বানানো একটি মান দিয়ে একটি secret তৈরি করুন:

```bash
aws secretsmanager create-secret --name dva-lab/vpc-demo \
  --secret-string '{"password": "example-only"}' --query ARN
```

3. ARN-টি একটি text file-এ copy করে রাখুন। নিচে এর নাম `YOUR-SECRET-ARN`।

- [ ] আপনার একটি table ও একটি secret আছে

## লেভেল 1: যে function নিজের network পরীক্ষা করে

**লক্ষ্য:** VPC-র বাইরে থাকলে একটি function কোথায় কোথায় পৌঁছাতে পারে, তা দেখা।

### তত্ত্ব: Function সাধারণত কোথায় চলে

Default হিসেবে function চলে এমন একটি network-এ, যা **AWS পরিচালনা করে**। সে internet ও সব public AWS endpoint-এ পৌঁছাতে পারে। যেখানে পৌঁছাতে পারে না, তা হলো আপনার VPC-র private resource, যেমন একটি database।

ব্যর্থ call অনেক কিছু বলে দেয়:

- `AccessDeniedException` **network**-এর জন্য ভালো খবর। Request পৌঁছেছে, আর service না বলেছে।
- নীরবতা, তারপর timeout মানে request পৌঁছায়ইনি।

### ধাপ 1.1: Function তৈরি করুন

1. **IAM**-এ **AWS service**, **Lambda**-র জন্য একটি role তৈরি করুন। `AWSLambdaBasicExecutionRole` যোগ করুন, আর নাম দিন `dva-lab-probe-role`।

::: python
2. **Lambda**-তে `dva-lab-probe` function তৈরি করুন, runtime **Python 3.13** আর architecture **arm64**। **Custom execution role** চালু করে `dva-lab-probe-role` বেছে নিন।
:::

::: node
2. **Lambda**-তে `dva-lab-probe` function তৈরি করুন, runtime **Node.js 24.x** আর architecture **arm64**। **Custom execution role** চালু করে `dva-lab-probe-role` বেছে নিন।
:::

3. Code-এর জায়গায় এটি বসিয়ে **Deploy** চাপুন:

::: python
```python
import os
import socket

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

quick = Config(connect_timeout=2, read_timeout=2, retries={"total_max_attempts": 1})
dynamodb = boto3.client("dynamodb", config=quick)
secrets = boto3.client("secretsmanager", config=quick)


def read_table():
    dynamodb.get_item(TableName=os.environ["TABLE"], Key={"id": {"S": "1"}})


def read_secret():
    secrets.get_secret_value(SecretId=os.environ["SECRET_ID"])


def reach_internet():
    host, port = os.environ["PUBLIC_HOST"].split(":")
    socket.create_connection((host, int(port)), timeout=2).close()


def attempt(action):
    try:
        action()
        return "ok"
    except ClientError as error:
        return error.response["Error"]["Code"]
    except (BotoCoreError, OSError):
        return "no answer"


def lambda_handler(event, context):
    return {
        "dynamodb": attempt(read_table),
        "secret": attempt(read_secret),
        "internet": attempt(reach_internet),
    }
```
:::

::: node
```javascript
import { connect } from "node:net";
import { DynamoDBClient, GetItemCommand } from "@aws-sdk/client-dynamodb";
import { GetSecretValueCommand, SecretsManagerClient } from "@aws-sdk/client-secrets-manager";

const { PUBLIC_HOST, SECRET_ID, TABLE } = process.env;
const quick = { maxAttempts: 1, requestHandler: { connectionTimeout: 2000, socketTimeout: 2000 } };
const dynamodb = new DynamoDBClient(quick);
const secrets = new SecretsManagerClient(quick);

const readTable = () => dynamodb.send(new GetItemCommand({ TableName: TABLE, Key: { id: { S: "1" } } }));
const readSecret = () => secrets.send(new GetSecretValueCommand({ SecretId: SECRET_ID }));
const reachInternet = () =>
  new Promise((resolve, reject) => {
    const [host, port] = PUBLIC_HOST.split(":");
    const socket = connect({ host, port: Number(port), timeout: 2000 });
    socket.once("connect", () => resolve(socket.destroy()));
    socket.once("error", reject);
    socket.once("timeout", () => reject(socket.destroy()));
  });

const attempt = async (action) => {
  try {
    await action();
    return "ok";
  } catch (error) {
    return error?.$metadata?.httpStatusCode ? error.name : "no answer";
  }
};

export const handler = async () => {
  const actions = [readTable, readSecret, reachInternet];
  const [table, secret, internet] = await Promise.all(actions.map(attempt));
  return { dynamodb: table, secret, internet };
};
```
:::

Function তিনটি জিনিস চেষ্টা করে: DynamoDB, Secrets Manager, আর internet-এর একটি server। প্রতিটি চেষ্টা প্রায় দুই সেকেন্ড সময় পায়, আর দ্বিতীয়বার চেষ্টা হয় না, যাতে আপনাকে কয়েক মিনিট বসে থাকতে না হয়। Secret-টি সে কখনো ফেরত দেয় না।

4. **Configuration**, **General configuration**-এ memory 256 MB আর timeout 30 সেকেন্ড করুন।
5. **Environment variables**-এ এগুলো যোগ করুন:

| Key | মান |
| --- | --- |
| `TABLE` | `dva-lab-orders` |
| `SECRET_ID` | `dva-lab/vpc-demo` |
| `PUBLIC_HOST` | `checkip.amazonaws.com:443` |

6. `{}` event দিয়ে test করুন:

```text
{"dynamodb": "AccessDeniedException", "secret": "AccessDeniedException", "internet": "ok"}
```

### ধাপ 1.2: অনুমতি যোগ করুন

`dva-lab-probe-role`-এ `read` নামে এই inline policy যোগ করুন:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "dynamodb:GetItem",
      "Resource": "arn:aws:dynamodb:ap-southeast-1:111122223333:table/dva-lab-orders"
    },
    {
      "Effect": "Allow",
      "Action": "secretsmanager:GetSecretValue",
      "Resource": "YOUR-SECRET-ARN"
    }
  ]
}
```

তিনটিই `ok` না বলা পর্যন্ত আবার test করুন। **এতে কয়েক মিনিট লাগতে পারে।** আমাদের পরীক্ষায় secret 15 সেকেন্ড পরেই কাজ করেছে, কিন্তু DynamoDB আরও কয়েক মিনিট না বলেছে। কাজ না করা পর্যন্ত এগোবেন না, নইলে দুটি সমস্যা গুলিয়ে ফেলবেন।

- [ ] প্রথমে দুটি প্রত্যাখ্যান, তারপর তিনবার `ok`

> **পরীক্ষার সূত্র:** শুধু **private** resource-এ পৌঁছাতে হলেই function-এর VPC লাগে। "আরও নিরাপদ করতে VPC-তে রাখুন" সাধারণত ভুল উত্তর।

## লেভেল 2: একটি private network বানান

**লক্ষ্য:** দুটি private subnet, যেগুলো থেকে কোথাও যাওয়া যায় না।

### তত্ত্ব: VPC, subnet, route table

- **VPC** হলো আপনার নিজের একগুচ্ছ private address, এখানে `10.42.0.0/16`।
- **Subnet** হলো তার একটি অংশ, যা **একটি** Availability Zone-এ থাকে। আপনি দুটি zone নেন, যাতে একটি নষ্ট হলেও চলে।
- **Route table** বলে packet কোথায় যেতে পারে। কোনো route internet gateway-তে না গেলে subnet-টি **private**। নামে কিছু আসে-যায় না।
- **Security group** হলো একটি resource-এর চারপাশের firewall। নতুন group সবকিছু **বাইরে** যেতে দেয়, আর কিছুই **ভেতরে** আসতে দেয় না।

### ধাপ 2.1: VPC তৈরি করুন

1. **VPC** খুলে **Create VPC**, তারপর **VPC and more** বেছে নিন।
2. নাম দিন `dva-lab`, আর **IPv4 CIDR block**-এ `10.42.0.0/16`।
3. **2**টি Availability Zone, **0**টি public subnet আর **2**টি private subnet বেছে নিন।
4. **NAT gateways:** **None** বেছে নিন। এতে ঘণ্টা হিসেবে টাকা লাগে।
5. **VPC endpoints:** **None** বেছে নিন। লেভেল 4-এ নিজে যোগ করবেন।

![Preview-তে দেখা যায় কী পাবেন: দুটি private subnet, প্রতিটির নিজের route table।](images/vpc/wizard.webp)

6. দুটি **DNS options**-এই টিক রেখে দিন। লেভেল 5-এ এগুলো লাগবে। **Create VPC** চাপুন।

### ধাপ 2.2: Route-গুলো দেখুন

**Route tables** বেছে নিয়ে `dva-lab-rtb-private1-…` খুলুন। এতে একটি route আছে: `10.42.0.0/16` থেকে `local`। Packet VPC-র **ভেতরে** চলতে পারে, আর কোথাও নয়।

### ধাপ 2.3: দুটি security group তৈরি করুন

1. **Security groups**, তারপর **Create security group** চাপুন। নাম দিন `dva-lab-function`, আর যেকোনো description। Default VPC নয়, আপনার **dva-lab-vpc** বেছে নিন।
2. কোনো inbound rule যোগ করবেন না, আর সবকিছুর অনুমতি দেওয়া outbound rule-টি রেখে দিন। তৈরি করুন।
3. একইভাবে দ্বিতীয় একটি তৈরি করুন, `dva-lab-endpoint`। লেভেল 5-এ এটি লাগবে।

- [ ] Route table-গুলোতে শুধু local route আছে
- [ ] দুটি group-ই `dva-lab-vpc`-র

> **পরীক্ষার সূত্র:** **public** subnet-এ internet gateway-র দিকে একটি route থাকে। ওই route-টিই একমাত্র পার্থক্য।

## লেভেল 3: Function যুক্ত করুন, আর কিছুই শুনবেন না

**লক্ষ্য:** VPC-তে যোগ দিলে function কী হারায়, তা দেখা।

### তত্ত্ব: Network interface

VPC-তে যোগ দিতে Lambda আপনার subnet-এ **network interface** বসায়। এর জন্য সে function-এর role ব্যবহার করে, তাই role-এর `ec2:CreateNetworkInterface`-এর মতো অনুমতি লাগে। AWS-এর এর জন্য একটি managed policy আছে: `AWSLambdaVPCAccessExecutionRole`।

তখন থেকে function-এর **সব** traffic আপনার route table মেনে চলে।

### ধাপ 3.1: অনুমতি দিন, আর যুক্ত করুন

1. IAM-এ `dva-lab-probe-role`-এ `AWSLambdaVPCAccessExecutionRole` যোগ করুন। এটি ছাড়া save করলে এই error আসে: `The provided execution role does not have permissions to call CreateNetworkInterface on EC2`।
2. Function-এ **Configuration**, তারপর **VPC**, তারপর **Edit** চাপুন।
3. `dva-lab-vpc`, **দুটি** private subnet, আর security group `dva-lab-function` বেছে নিন। Save করুন। প্রথমবার প্রায় তিন মিনিট লাগে।

![Function-টি দুটি private subnet-এ আছে, আর তার group-এ কোনো inbound rule নেই।](images/vpc/function-vpc.webp)

### ধাপ 3.2: Function ডাকুন

আবার function test করুন:

```text
{"dynamodb": "no answer", "secret": "no answer", "internet": "no answer"}
```

একই code, একই role, আর কিছুই কাজ করে না। কীভাবে ব্যর্থ হচ্ছে খেয়াল করুন: কোনো service থেকে error message নেই, শুধু নীরবতা।

- [ ] Function যুক্ত হয়েছে, আর কিছুই শোনে না
- [ ] এখন role কেন সমস্যা নয়, তা বলতে পারেন

> **পরীক্ষার সূত্র:** সাধারণ ভুল উত্তর হলো "function-কে public subnet-এ সরান"। এতে লাভ হয় না, কারণ Lambda function-কে কখনো **public IP address** দেয় না, আর internet gateway-র সেটি লাগে।

## লেভেল 4: DynamoDB-র জন্য gateway endpoint

**লক্ষ্য:** প্রথম দরজা, বিনামূল্যে।

### তত্ত্ব: দুই ধরনের endpoint

| | Gateway endpoint | Interface endpoint |
| --- | --- | --- |
| কিসের জন্য | শুধু S3 ও DynamoDB | বেশির ভাগ AWS service |
| কীভাবে কাজ করে | একটি route | Private address-সহ একটি network interface |
| Security group | নেই | আছে |
| বাড়তি খরচ | নেই | প্রতি ঘণ্টা ও gigabyte-এর জন্য |
| আপনার অফিসের network থেকে ব্যবহার করা যায় | না | হ্যাঁ |

### ধাপ 4.1: তৈরি করুন

1. **VPC**-তে **Endpoints**, তারপর **Create endpoint** চাপুন। নাম দিন `dva-lab-dynamodb`, আর **AWS services** রেখে দিন।
2. `dynamodb` খুঁজুন। কয়েকটি ফল আসবে। যেটির type **Gateway**, সেটি বেছে নিন। অন্যগুলোতে টাকা লাগে।

![শুধু নাম নয়, type দেখুন। কেবল gateway-ই বিনামূল্যে।](images/vpc/gateway-type.webp)

3. `dva-lab-vpc` বেছে নিন, আর **দুটি private subnet-এরই** route table-এ টিক দিন।

![Endpoint শুধু সেই route table-গুলোর জন্য কাজ করে, যেগুলোতে এখানে টিক দেন।](images/vpc/route-tables.webp)

4. Policy **Full access** রেখে **Create endpoint** চাপুন।

### ধাপ 4.2: কী বদলেছে দেখুন

1. আবার `dva-lab-rtb-private1-…` route table খুলুন। নতুন একটি লাইন এসেছে:

![নতুন route DynamoDB-র address-গুলোকে endpoint-এ নিয়ে যায়।](images/vpc/route.webp)

**Prefix list** `pl-…` মানে এই Region-এ DynamoDB-র public address-গুলো।

2. Function test করুন। `dynamodb` বলে `ok`, আর বাকি দুটি এখনো কোনো উত্তর দেয় না।

- [ ] DynamoDB উত্তর দেয়, আর আপনি function-এ হাতও দেননি

> **পরীক্ষার সূত্র:** "সবচেয়ে কম খরচে S3 বা DynamoDB-তে private access" মানে gateway endpoint, আর সঠিক route table-এ একটি route।

## লেভেল 5: Secrets Manager-এর জন্য interface endpoint

**লক্ষ্য:** দ্বিতীয় দরজা, আর যে ভুলটি প্রায় সবাই করে।

### তত্ত্ব: নামওয়ালা একটি network interface

**Interface endpoint** আপনার subnet-এ private address-সহ একটি network interface বসায়। **Private DNS** থাকলে service-এর স্বাভাবিক নামটিই সেই address-এ নিয়ে যায়। তাই code বদলাতে হয় না।

এর একটি **security group** আছে, আর সেটিকে function-কে 443 port-এ **ভেতরে** আসতে দিতে হবে। উত্তরের জন্য আলাদা rule লাগে না। Security group **stateful**: যাকে ভেতরে আসতে দেওয়া হয়েছে, সে উত্তরও পায়। **Network ACL** stateless, সেখানে দুই দিকেই rule লাগত।

### ধাপ 5.1: তৈরি করুন

> **এতে প্রতি ঘণ্টায় টাকা লাগে।** আগে লেভেলটি পড়ুন। আজই মুছে ফেলবেন, শুধু এমন হলেই endpoint-টি তৈরি করুন।

1. `dva-lab-secrets` নামে আরেকটি endpoint তৈরি করুন। `secretsmanager` খুঁজুন, আর **Interface** type-এর `com.amazonaws.ap-southeast-1.secretsmanager` বেছে নিন।
2. `dva-lab-vpc` বেছে নিন। **Enable private DNS name**-এ টিক রেখে দিন।

![Private DNS চালু। যত zone-এ টিক দেবেন, প্রতিটির আলাদা খরচ।](images/vpc/interface-form.webp)

3. **একটি** Availability Zone-এ টিক দিন, আর তার private subnet বেছে নিন। আসল system-এ প্রতিটি zone-এ একটি থাকে।
4. Security group হিসেবে **শুধু** `dva-lab-endpoint` বেছে নিয়ে endpoint তৈরি করুন। Status **Available** হওয়া পর্যন্ত অপেক্ষা করুন।
5. Function test করুন। Secret এখনো বলে `no answer`।

### ধাপ 5.2: কারণ খুঁজুন

পথ ধরে এগোন, একবারে একটি প্রশ্ন:

```flow
নামটি কি endpoint-এ নিয়ে যায়? **Private DNS** চালু
Route কি আছে? Endpoint VPC-র **ভেতরেই**, তাই `local`-ই যথেষ্ট
Function কি পাঠাতে পারে? তার group সবকিছু **বাইরে** যেতে দেয়
Endpoint কি নিতে পারে? তার group কিছুই **ভেতরে** আসতে দেয় না: সমস্যা এখানেই
```

1. `dva-lab-endpoint` security group খুলে **Edit inbound rules** চাপুন।
2. **HTTPS** type-এর একটি rule যোগ করুন। Source হিসেবে `dva-lab-function` security group বেছে নিন। Save করে আবার test করুন।

`secret` বলে `ok`। Rule-টি address নয়, একটি **group**-এর নাম বলে। তাই address বদলালেও সেটি ঠিক থাকে, আর VPC-র অন্য কেউ ঢুকতে পারে না।

- [ ] চারটি প্রশ্ন ক্রমানুসারে বলতে পারেন
- [ ] Private DNS থাকায় কী বদলাতে হয় না, তা ব্যাখ্যা করতে পারেন

> **পরীক্ষার সূত্র:** "Private DNS-সহ একটি interface endpoint আছে, IAM ঠিক আছে, আর request timeout হচ্ছে" মানে endpoint-এর security group caller-কে **443** port-এ আসতে দেয় না।

## লেভেল 6: দরজার ওপর একটি policy

**লক্ষ্য:** endpoint দিয়ে কী যেতে পারবে, তা সীমিত করা।

### তত্ত্ব: পাহারাদারসহ একটি পথ

Endpoint একটি পথ, অনুমতি নয়। তবে পথে পাহারাদার থাকতে পারে: **endpoint policy**। একটি request-এর জন্য role-এর policy ও endpoint-এর policy, **দুটিরই** অনুমতি লাগে।

এতে কোম্পানির data বাইরে চলে যাওয়া ঠেকানো যায়। এই VPC-র function অন্য কারও account-এর table-এ কিছু copy করতে পারে না।

| যা দেখছেন | কোথায় খুঁজবেন |
| --- | --- |
| নীরবতা, তারপর timeout | Route table, endpoint, security group, network ACL |
| সঙ্গে সঙ্গে `AccessDeniedException` | Role, endpoint policy, resource policy, KMS key policy |

### ধাপ 6.1: শুধু অন্য একটি table-এ যেতে দিন

1. `dva-lab-dynamodb` endpoint বাছুন। **Actions**, তারপর **Manage policy**, তারপর **Custom** চাপুন। এটি বসিয়ে save করুন:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": "*",
      "Action": "dynamodb:GetItem",
      "Resource": "arn:aws:dynamodb:ap-southeast-1:111122223333:table/another-table"
    }
  ]
}
```

2. Function test করুন। এবার DynamoDB বলে `AccessDeniedException`, আর সঙ্গে সঙ্গেই বলে। Network কাজ করছে, একটি policy না বলছে।

নতুন policy সব জায়গায় কাজ শুরু করতে কয়েক মিনিট লাগতে পারে। উত্তর না বদলালে অপেক্ষা করে আবার test করুন।

### ধাপ 6.2: ঠিক করুন

`another-table` বদলে `dva-lab-orders` করুন, save করুন, আর `ok` না বলা পর্যন্ত test করুন। আমাদের পরীক্ষায় এতে পাঁচ মিনিট লেগেছে।

- [ ] একই call-এ দুই ধরনের ব্যর্থতাই দেখেছেন

> **পরীক্ষার সূত্র:** "এই VPC থেকে শুধু আমাদের নিজেদের bucket বা table-এ যাওয়া যাবে" মানে endpoint policy।

## লেভেল 7: শুধু একটি দরজার জন্য একটি secret

**লক্ষ্য:** চুরি হওয়া credential আপনার network-এর বাইরে অকেজো করে দেওয়া।

### তত্ত্ব: aws:SourceVpce

Condition key `aws:SourceVpce`-তে থাকে সেই endpoint-এর ID, যার ভেতর দিয়ে request এসেছে। অন্য পথে আসা প্রতিটি request একটি resource policy ফিরিয়ে দিতে পারে। **Bucket policy**-তে একই condition দিলে একটি S3 bucket শুধু আপনার VPC থেকেই পড়া যায়।

### ধাপ 7.1: Secret-এ condition বসান

এর জন্য লেভেল 5-এর endpoint লাগে। **সেটি না থাকলে এই লেভেল শুধু পড়ুন**, কারণ তখন আর কেউই secret-টি পড়তে পারবে না।

1. `dva-lab-secrets` endpoint-এর ID copy করুন। এটি `vpce-` দিয়ে শুরু হয়।
2. **Secrets Manager**-এ `dva-lab/vpc-demo` খুলুন। **Resource permissions**-এ **Edit permissions** চাপুন, আর এটি বসান:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Deny",
      "Principal": "*",
      "Action": "secretsmanager:GetSecretValue",
      "Resource": "*",
      "Condition": { "StringNotEquals": { "aws:SourceVpce": "YOUR-ENDPOINT-ID" } }
    }
  ]
}
```

3. **Retrieve secret value** চাপুন। Administrator হয়েও আপনি প্রত্যাখ্যাত হবেন, কারণ আপনার browser internet দিয়ে আসে। Function এখনো বলে `ok`।

এমন `Deny` নিয়ে সাবধান। এটি শুধু `GetSecretValue` আটকায়, তাই policy বদলানো ও secret মোছা এখনো সম্ভব। `"Action": "secretsmanager:*"` দিলে আপনি নিজেই বাইরে আটকে যেতেন।

- [ ] Function কেন secret পড়তে পারে আর আপনি কেন পারেন না, তা ব্যাখ্যা করতে পারেন

> **পরীক্ষার সূত্র:** `aws:SourceVpce` একটি endpoint বোঝায়, আর `aws:SourceVpc` পুরো একটি VPC। `aws:SourceIp` এখানে কাজে লাগে না, কারণ endpoint দিয়ে আসা request-এর address private।

## লেভেল 8: Internet-এর জন্য একটি NAT gateway

**লক্ষ্য:** যেখানে কোনো endpoint যায় না, সেখানে পৌঁছাতে কী লাগে তা জানা।

### তত্ত্ব: বাইরে যাওয়া যায়, ভেতরে আসা যায় না

Internet-এর একটি payment provider-এর জন্য আপনার account-এ কোনো VPC endpoint নেই। এর জন্য লাগে একটি **NAT gateway**। এর একটি public address আছে, আর এটি private resource-এর হয়ে connection খোলে। বাইরের কেউ এটি দিয়ে ভেতরে আসতে পারে না। IPv6-এর জন্য এই কাজ করে **egress-only internet gateway**।

```flow
Function, একটি **private** subnet-এ
`0.0.0.0/0` route যায় **NAT gateway**-তে, যেটি একটি **public** subnet-এ
`0.0.0.0/0` route যায় **internet gateway**-তে
Internet
```

এটি চিরচেনা **zonal** NAT gateway। Console-এ এখন একটি **regional** ধরনও আছে, যা VPC-র সব Availability Zone জুড়ে কাজ করে। পরীক্ষায় সাধারণত zonal ধরনটিই বোঝায়, প্রতিটি zone-এ একটি করে, যাতে একটি zone নষ্ট হলে অন্যগুলো বিচ্ছিন্ন না হয়।

NAT gateway থাকলেও endpoint রাখা লাভজনক:

- Traffic public পথে যায় না, আর একটি policy তা বাধ্যতামূলক করতে পারে।
- Gateway endpoint দিয়ে DynamoDB ও S3-তে যাওয়া data-র জন্য NAT gateway টাকা নেয় না। Data বেশি হলে পুরো ল্যাবের মধ্যে এটিই সবচেয়ে বড় সাশ্রয়।

### ধাপ 8.1: বানাতে চাইলে

**এটি ল্যাবের সবচেয়ে ব্যয়বহুল অংশ।** বেশির ভাগ পাঠকের লেভেল 9-এ চলে যাওয়া উচিত।

1. **Internet gateways:** `dva-lab-internet` তৈরি করে `dva-lab-vpc`-র সঙ্গে যুক্ত করুন।
2. **Subnets:** `dva-lab-vpc`-তে `10.42.0.0/20` range দিয়ে `dva-lab-public` তৈরি করুন।
3. **Route tables:** `dva-lab-rtb-public` তৈরি করুন। Internet gateway-র দিকে `0.0.0.0/0` route যোগ করুন, আর `dva-lab-public`-এর সঙ্গে যুক্ত করুন।
4. **NAT gateways:** `dva-lab-nat` তৈরি করুন। **Zonal** ধরন, subnet `dva-lab-public`, আর **Allocate Elastic IP** বেছে নিন। **Available** হওয়া পর্যন্ত অপেক্ষা করুন।
5. **দুটি** private route table-এই NAT gateway-র দিকে `0.0.0.0/0` route যোগ করুন, আর function test করুন। `internet` বলে `ok`।

তারপর **এখনই** মুছুন, পরে নয়:

6. NAT gateway-র দিকের দুটি route সরান। NAT gateway মুছুন, আর state **Deleted** হওয়া পর্যন্ত অপেক্ষা করুন।
7. **Elastic IPs**-এ এই ল্যাবের address বেছে নিয়ে **Release** চাপুন। কেউ ব্যবহার না করলেও একটি address-এ টাকা লাগে।

- [ ] Private subnet থেকে internet পর্যন্ত পথটি আঁকতে পারেন
- [ ] বানিয়ে থাকলে: NAT gateway মোছা হয়েছে, আর তার address ছেড়ে দেওয়া হয়েছে

> **পরীক্ষার সূত্র:** AWS service হলে endpoint। Internet-এর অন্য যেকোনো address হলে NAT gateway। কোনোটিই না লাগলে, আর private resource-ও না লাগলে, function-কে VPC-র বাইরেই রাখুন।

## লেভেল 9: একটি template থেকে আবার তৈরি করুন

**লক্ষ্য:** private network ও তার দরজাগুলো একটি file-এ বর্ণনা করা।

### তত্ত্ব: Network-এর জায়গা template-এ

Click করে network বানাতে অনেক ধাপ লাগে, আর একটি ভুল টিক পরে খুঁজে পাওয়া কঠিন। Template সবসময় একই network বানায়, আর পুরোটা মুছেও ফেলে।

- `AWSLambdaVPCAccessExecutionRole` আপনাকে লিখতে হয় না। Function-এ `VpcConfig` থাকলে SAM নিজেই যোগ করে।
- Interface endpoint-এর একটি **condition** আছে। `PaidEndpoint` parameter-এর মান `no`, তাই stack-এ ঘণ্টার কোনো খরচ নেই।
- Template-এ NAT gateway নেই, তাই internet-এর জন্য function বলে `no answer`। এটি ইচ্ছাকৃত।

### ধাপ 9.1: File-গুলো প্রস্তুত করুন

::: python
নিজের computer-এ ধাপ 1.1-এর code দিয়ে `probe.zip` বানান। এতে `lambda_function.py` নামে একটি file থাকবে, zip-এর একেবারে ওপরে, কোনো folder-এর ভেতরে নয়।
:::

::: node
নিজের computer-এ ধাপ 1.1-এর code দিয়ে `probe.zip` বানান। এতে `index.mjs` নামে একটি file থাকবে, zip-এর একেবারে ওপরে, কোনো folder-এর ভেতরে নয়।
:::

এটি `template.yaml` নামে save করুন:

```yaml
AWSTemplateFormatVersion: "2010-09-09"
Transform: AWS::Serverless-2016-10-31
Description: DVA lab - a function in a private network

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
  PaidEndpoint:
    Description: An interface endpoint costs money for each hour
    Type: String
    Default: "no"
    AllowedValues: ["no", "yes"]

Conditions:
  WithPaidEndpoint: !Equals [!Ref PaidEndpoint, "yes"]

Resources:
  Network:
    Type: AWS::EC2::VPC
    Properties:
      CidrBlock: 10.43.0.0/16
      EnableDnsSupport: true
      EnableDnsHostnames: true

  SubnetA:
    Type: AWS::EC2::Subnet
    Properties:
      VpcId: !Ref Network
      CidrBlock: 10.43.1.0/24
      AvailabilityZone: !Select [0, !GetAZs ""]

  SubnetB:
    Type: AWS::EC2::Subnet
    Properties:
      VpcId: !Ref Network
      CidrBlock: 10.43.2.0/24
      AvailabilityZone: !Select [1, !GetAZs ""]

  PrivateRoutes:
    Type: AWS::EC2::RouteTable
    Properties:
      VpcId: !Ref Network

  RoutesA:
    Type: AWS::EC2::SubnetRouteTableAssociation
    Properties:
      SubnetId: !Ref SubnetA
      RouteTableId: !Ref PrivateRoutes

  RoutesB:
    Type: AWS::EC2::SubnetRouteTableAssociation
    Properties:
      SubnetId: !Ref SubnetB
      RouteTableId: !Ref PrivateRoutes

  FunctionGroup:
    Type: AWS::EC2::SecurityGroup
    Properties:
      GroupDescription: The function
      VpcId: !Ref Network

  EndpointGroup:
    Type: AWS::EC2::SecurityGroup
    Properties:
      GroupDescription: HTTPS from the function only
      VpcId: !Ref Network
      SecurityGroupIngress:
        - IpProtocol: tcp
          FromPort: 443
          ToPort: 443
          SourceSecurityGroupId: !Ref FunctionGroup

  DynamoDbEndpoint:
    Type: AWS::EC2::VPCEndpoint
    Properties:
      VpcEndpointType: Gateway
      VpcId: !Ref Network
      ServiceName: !Sub "com.amazonaws.${AWS::Region}.dynamodb"
      RouteTableIds: [!Ref PrivateRoutes]
      PolicyDocument:
        Version: "2012-10-17"
        Statement:
          - Effect: Allow
            Principal: "*"
            Action: dynamodb:GetItem
            Resource: !GetAtt Orders.Arn

  SecretsEndpoint:
    Type: AWS::EC2::VPCEndpoint
    Condition: WithPaidEndpoint
    Properties:
      VpcEndpointType: Interface
      VpcId: !Ref Network
      ServiceName: !Sub "com.amazonaws.${AWS::Region}.secretsmanager"
      SubnetIds: [!Ref SubnetA]
      SecurityGroupIds: [!Ref EndpointGroup]
      PrivateDnsEnabled: true

  Orders:
    Type: AWS::Serverless::SimpleTable

  Demo:
    Type: AWS::SecretsManager::Secret
    Properties:
      Name: !Sub "${AWS::StackName}-demo"
      GenerateSecretString: {}

  Probe:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri:
        Bucket: !Ref CodeBucket
        Key: probe.zip
      Handler: !Ref Handler
      Runtime: !Ref Runtime
      Architectures: [arm64]
      MemorySize: 256
      Timeout: 30
      VpcConfig:
        SubnetIds: [!Ref SubnetA, !Ref SubnetB]
        SecurityGroupIds: [!Ref FunctionGroup]
      Environment:
        Variables:
          TABLE: !Ref Orders
          SECRET_ID: !Ref Demo
          PUBLIC_HOST: checkip.amazonaws.com:443
      Policies:
        - Version: "2012-10-17"
          Statement:
            - Effect: Allow
              Action: dynamodb:GetItem
              Resource: !GetAtt Orders.Arn
            - Effect: Allow
              Action: secretsmanager:GetSecretValue
              Resource: !Ref Demo

Outputs:
  Function:
    Value: !Ref Probe
```

**S3**-তে Singapore-এ একটি bucket তৈরি করুন, যার নাম `dva-lab-code-` দিয়ে শুরু, আর তারপরে কয়েকটি এলোমেলো অক্ষর। বাকি সব setting যেমন আছে রাখুন। দুটি file-ই bucket-এর একেবারে ওপরের স্তরে upload করুন।

### ধাপ 9.2: CloudFormation-এর জন্য একটি role তৈরি করুন

1. IAM-এ একটি role তৈরি করুন। **AWS service** রেখে **CloudFormation** বাছুন, আর তার নিচে use case **CloudFormation** বেছে নিন। নাম দিন `dva-lab-cfn-role`।
2. `build-vpc` নামে এই inline policy যোগ করুন:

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
        "dynamodb:*", "secretsmanager:*", "lambda:*"
      ],
      "Resource": [
        "arn:aws:dynamodb:ap-southeast-1:*:table/dva-lab-vpc-*",
        "arn:aws:secretsmanager:ap-southeast-1:*:secret:dva-lab-vpc-*",
        "arn:aws:lambda:ap-southeast-1:*:function:dva-lab-vpc-*"
      ]
    },
    {
      "Sid": "MakeAPassword",
      "Effect": "Allow",
      "Action": "secretsmanager:GetRandomPassword",
      "Resource": "*"
    },
    {
      "Sid": "BuildTheNetwork",
      "Effect": "Allow",
      "Action": [
        "ec2:Describe*", "ec2:CreateTags", "ec2:CreateVpc", "ec2:ModifyVpcAttribute",
        "ec2:CreateSubnet", "ec2:CreateRouteTable", "ec2:AssociateRouteTable",
        "ec2:CreateSecurityGroup", "ec2:AuthorizeSecurityGroupIngress",
        "ec2:AuthorizeSecurityGroupEgress", "ec2:CreateVpcEndpoint"
      ],
      "Resource": "*"
    },
    {
      "Sid": "ChangeOnlyTheLabNetwork",
      "Effect": "Allow",
      "Action": [
        "ec2:DeleteVpc", "ec2:DeleteSubnet", "ec2:DeleteRouteTable",
        "ec2:DisassociateRouteTable", "ec2:DeleteSecurityGroup",
        "ec2:RevokeSecurityGroupIngress", "ec2:RevokeSecurityGroupEgress",
        "ec2:ModifyVpcEndpoint", "ec2:DeleteVpcEndpoints"
      ],
      "Resource": "*",
      "Condition": {
        "StringLike": {
          "aws:ResourceTag/aws:cloudformation:stack-name": "dva-lab-vpc-*"
        }
      }
    },
    {
      "Sid": "ManageTheRole",
      "Effect": "Allow",
      "Action": [
        "iam:CreateRole", "iam:DeleteRole", "iam:GetRole", "iam:PassRole",
        "iam:AttachRolePolicy", "iam:DetachRolePolicy", "iam:GetRolePolicy", "iam:PutRolePolicy",
        "iam:DeleteRolePolicy", "iam:TagRole", "iam:UntagRole"
      ],
      "Resource": "arn:aws:iam::*:role/dva-lab-vpc-*"
    }
  ]
}
```

**ChangeOnlyTheLabNetwork** অংশটি দেখুন। নতুন VPC-র এখনো কোনো নাম বা ID নেই, তাই policy-তে সেটি লেখা যায় না। কিন্তু CloudFormation প্রতিটি resource-এ তার stack-এর নামসহ একটি **tag** দেয়। Role শুধু সেই tag-ওয়ালা resource বদলাতে ও মুছতে পারে, আপনার অন্য network নয়।

ল্যাব শেষ হওয়ামাত্র এই role মুছে ফেলুন।

### ধাপ 9.3: Stack তৈরি করুন

1. এই **quick create** link খুলুন। দুই জায়গায় `YOUR-BUCKET` বদলান:

```text
https://ap-southeast-1.console.aws.amazon.com/cloudformation/home?region=ap-southeast-1#/stacks/create/review?templateURL=https://YOUR-BUCKET.s3.ap-southeast-1.amazonaws.com/template.yaml&stackName=dva-lab-vpc-test&param_CodeBucket=YOUR-BUCKET
```

::: python
2. Bucket আগে থেকেই বসানো আছে। `lambda_function.lambda_handler`, `python3.13` আর **PaidEndpoint** `no` যেমন আছে রাখুন।
:::

::: node
2. Bucket আগে থেকেই বসানো আছে। `index.handler` ও `nodejs24.x` বেছে নিন, আর **PaidEndpoint** `no` রাখুন।
:::

3. **Permissions**-এ `dva-lab-cfn-role` বাছুন।
4. শেষের box-গুলো পড়ুন, টিক দিন, আর **Create stack** চাপুন। প্রায় পাঁচ মিনিট লাগে, বেশির ভাগটাই function-এর network interface-এর জন্য।

![VPC, subnet, route ও endpoint একটি file থেকেই আসে। আপনার stack-এর নাম `dva-lab-vpc-test`।](images/vpc/stack.webp)

5. **Outputs** tab-এ function-এর নাম copy করুন, আর Lambda-য় `{}` দিয়ে test করুন। DynamoDB বলে `ok`, আর বাকি দুটি কোনো উত্তর দেয় না।

- [ ] Stack সম্পূর্ণ হয়েছে, আর শুধু DynamoDB উত্তর দেয়
- [ ] `PaidEndpoint` `yes` হলে কী বদলাত, তা বলতে পারেন

## কোনো সমস্যা হলে

| যা দেখছেন | সম্ভাব্য কারণ | কী করবেন |
| --- | --- | --- |
| Function VPC-তে যোগ দেওয়ার পর `Task timed out` | সে যাকে ডাকে, তার দিকে কোনো route নেই | AWS service-এর জন্য endpoint, internet-এর জন্য NAT gateway |
| Role `CreateNetworkInterface` ডাকতে পারে না | VPC-র অনুমতি নেই | `AWSLambdaVPCAccessExecutionRole` যোগ করুন |
| Policy ঠিক, তবু `AccessDeniedException` | নতুন অনুমতি এখনো service-এ পৌঁছায়নি | দশ মিনিট পর্যন্ত অপেক্ষা করে আবার test করুন |
| Gateway endpoint আছে, তবু DynamoDB timeout হয় | সেটি অন্য route table-এ আছে | **Function-এর** subnet-গুলোর table যোগ করুন |
| Interface endpoint আছে, তবু call timeout হয় | তার security group 443 port-এর অনুমতি দেয় না | Function-এর security group থেকে অনুমতি দিন |
| Interface endpoint: নামটি এখনো public address-এ যায় | Private DNS বন্ধ, অথবা VPC-র DNS setting বন্ধ | তিনটিই চালু করুন |
| Public subnet-এর function internet-এ পৌঁছাতে পারে না | তার public address নেই | Private subnet ও NAT gateway |
| Security group বা subnet মোছা যায় না | Lambda-র network interface এখনো সেটি ব্যবহার করছে | Function মোছার পর 20 মিনিট পর্যন্ত অপেক্ষা করুন |
| VPC মোছা যায় না | ভেতরে এখনো কিছু আছে | আগে function ও endpoint-গুলো মুছুন |

## Clean up

শুধু এই ল্যাবে তৈরি জিনিস মুছবেন। নিশ্চিত করার আগে প্রতিটি পাতায় নাম পড়ে নিন। কোনো লেভেল বাদ দিয়ে থাকলে এখানে তার জিনিসও বাদ দিন। **যেগুলোতে ঘণ্টা হিসেবে টাকা লাগে, সেগুলো দিয়ে শুরু করুন।**

1. **NAT gateway**, লেভেল 8 বানিয়ে থাকলে: সেটি মুছুন, তারপর তার Elastic IP address ছেড়ে দিন।
2. **Endpoint:** VPC-তে `dva-lab-secrets` ও `dva-lab-dynamodb` মুছুন।
3. **Stack:** CloudFormation-এ `dva-lab-vpc-test` stack মুছুন। 20 মিনিট লাগতে পারে, কারণ Lambda-র network interface ধীরে মোছে। এর জন্য `dva-lab-cfn-role` লাগে, তাই সেটি আগে মুছবেন না।
4. **Function:** Lambda-য় `dva-lab-probe` মুছুন।
5. **Table ও bucket:** DynamoDB-তে `dva-lab-orders` মুছুন। S3-তে আপনার `dva-lab-code-` bucket-এর জন্য **Empty**, তারপর **Delete** চাপুন।
6. **Secret:** এখনই মুছতে CloudShell ব্যবহার করুন। এটি **আর ফেরানো যায় না**:

```bash
aws secretsmanager delete-secret --secret-id dva-lab/vpc-demo \
  --force-delete-without-recovery --query Name
```

7. **Network interface:** এটি কিছুই না দেখানো পর্যন্ত অপেক্ষা করুন। 20 মিনিট লাগতে পারে। ততক্ষণ Lambda-র role-টি লাগতে পারে, তাই সেটি রেখে দিন:

```bash
aws ec2 describe-network-interfaces --region ap-southeast-1 --output text \
  --filters "Name=group-name,Values=dva-lab-function" \
  --query "NetworkInterfaces[].Description"
```

8. **Security group:** আগে `dva-lab-endpoint` মুছুন, কারণ তার rule অন্য group-টির নাম বলে।
9. **VPC:** **Your VPCs**-এ `dva-lab-vpc` বেছে নিয়ে **Actions**, তারপর **Delete VPC** চাপুন। তালিকাটি পড়ুন। সেখানে শুধু ল্যাবের subnet, route table ও security group থাকার কথা।
10. **Role:** IAM-এ `dva-lab-probe-role` ও `dva-lab-cfn-role` মুছুন।
11. **Log:** CloudWatch-এ `/aws/lambda/dva-lab-probe` বা `/aws/lambda/dva-lab-vpc` দিয়ে শুরু হওয়া log group-গুলো মুছুন।

- [ ] **Endpoints**, **NAT gateways** ও **Elastic IPs**-এ ল্যাবের কিছু আর নেই
- [ ] `dva-lab-vpc` আর নেই

## Flashcards

- একটি subnet কীসে public হয়? :: তার route table-এ internet gateway-র route থাকলে।
- VPC-তে যোগ দিলে function কী হারায়? :: Internet access। সব traffic আপনার route মেনে চলে।
- Public subnet কি function-কে internet access দেয়? :: না। Function public IP address পায় না। Private subnet ও NAT gateway ব্যবহার করুন।
- কোন service-এর gateway endpoint আছে? :: শুধু S3 ও DynamoDB।
- Interface endpoint-এর security group-এ কী লাগে? :: Caller থেকে port 443 inbound।
- Private DNS কী করে? :: Service-এর সাধারণ নামটিই endpoint-এ নিয়ে যায়, তাই code বদলাতে হয় না।
- Timeout, না `AccessDenied`: কোনটি network-এর সমস্যা? :: Timeout। `AccessDenied` মানে request পৌঁছেছে।
- VPC-তে যোগ দিতে function-এর কোন permission লাগে? :: `ec2:CreateNetworkInterface` ও সংশ্লিষ্ট কয়েকটি, যা `AWSLambdaVPCAccessExecutionRole`-এ আছে।
- Security group, না network ACL: কোনটি stateful? :: Security group। Network ACL-এ প্রতিটি দিকের জন্য rule লাগে।
- একটি address-এর পরিসর কীভাবে আটকাবেন? :: Network ACL-এর deny rule দিয়ে।
- কোন condition একটি request-কে একটি endpoint-এর সঙ্গে বাঁধে? :: `aws:SourceVpce`
- NAT gateway কোথায় থাকে? :: Public subnet-এ। Private route table সেটিতে নিয়ে যায়।

## Sources

- [Giving Lambda functions access to a VPC](https://docs.aws.amazon.com/lambda/latest/dg/configuration-vpc.html)
- [Internet access for functions in a VPC](https://docs.aws.amazon.com/lambda/latest/dg/configuration-vpc-internet.html)
- [Gateway endpoints](https://docs.aws.amazon.com/vpc/latest/privatelink/gateway-endpoints.html)
- [Gateway endpoints for DynamoDB](https://docs.aws.amazon.com/vpc/latest/privatelink/vpc-endpoints-ddb.html)
- [Interface endpoints](https://docs.aws.amazon.com/vpc/latest/privatelink/create-interface-endpoint.html)
- [Endpoint policies](https://docs.aws.amazon.com/vpc/latest/privatelink/vpc-endpoints-access.html)
- [Secrets Manager and VPC endpoints](https://docs.aws.amazon.com/secretsmanager/latest/userguide/vpc-endpoint-overview.html)
- [NAT gateways](https://docs.aws.amazon.com/vpc/latest/userguide/vpc-nat-gateway.html)
- [Security groups](https://docs.aws.amazon.com/vpc/latest/userguide/vpc-security-groups.html)

## Question 1

**Domain:** Troubleshooting and Optimization
**Topic:** Lambda in a VPC

একটি function ঠিকমতো চলছিল। Database-এ পৌঁছাতে একজন developer এটিকে দুটি private subnet-এ যুক্ত করলেন। এখন Amazon DynamoDB-তে তার write timeout হয়। Role বদলায়নি।

কোন সমাধান সবচেয়ে কম খরচে (LOWEST cost) access ফিরিয়ে আনে?

- A. একটি private subnet-এ NAT gateway
- B. Subnet-গুলোর route table-এ DynamoDB-র জন্য gateway endpoint
- C. প্রতিটি subnet-এ DynamoDB-র জন্য interface endpoint
- D. Function-এর role-এ `AmazonDynamoDBFullAccess`

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Function VPC-র route মেনে চলে, আর gateway endpoint বাড়তি খরচ ছাড়াই বাদ পড়া route-টি যোগ করে। NAT gateway-র খরচ আছে, আর সেটি public subnet-এ থাকতে হয়। Interface endpoint-ও কাজ করে, কিন্তু ঘণ্টা ধরে খরচ হয়। Timeout মানে permission না থাকা নয়।

</details>

## Question 2

**Domain:** Troubleshooting and Optimization
**Topic:** Endpoint security groups

একজন developer AWS Secrets Manager-এর জন্য private DNS-সহ একটি interface endpoint তৈরি করেন। একই VPC-র একটি function তবু timeout হয়। দুটি security group-ই সদ্য তৈরি, কোনোটিতে inbound rule নেই।

Developer-এর কী করা উচিত?

- A. Function-এর security group-এ endpoint থেকে port 443 inbound allow করা
- B. Route table-এ endpoint-এর জন্য একটি route যোগ করা
- C. Private DNS বন্ধ করা
- D. Endpoint-এর security group-এ function-এর security group থেকে port 443 inbound allow করা

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Connection খোলে function, তাই endpoint-কে সেটি নিতে হবে। Security group stateful বলে উত্তর নিজে থেকেই allow হয়, তাই function-এর group-এ inbound rule লাগে না। Interface endpoint-এ local route দিয়েই পৌঁছানো যায়। Private DNS না থাকলে service-এর নাম তার public address-এ নিয়ে যেত।

</details>

## Question 3

**Domain:** Security
**Topic:** Endpoint policies

একটি function gateway endpoint দিয়ে Amazon S3-এ পৌঁছায়। নিরাপত্তার নিয়ম বলে, এই VPC-র code যেন company-র বাইরের কোনো bucket-এ data কপি করতে না পারে, তার role যা-ই allow করুক।

Developer-এর কী করা উচিত?

- A. এমন একটি endpoint policy যোগ করা, যা শুধু company-র bucket allow করে
- B. Company-র bucket-গুলো customer managed key দিয়ে encrypt করা
- C. Network ACL-এ S3-এর জন্য একটি deny rule যোগ করা
- D. Function-কে VPC-র বাইরে সরানো

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Endpoint দিয়ে যাওয়া প্রতিটি request-কে role-এর পাশাপাশি endpoint policy-রও allow করতে হয়। Company-র নিজের bucket encrypt করলে অন্য bucket-এ কপি করা থামে না। Network ACL address চেনে, bucket চেনে না, তাই S3 পুরোপুরি আটকে যেত। VPC-র বাইরে গেলে endpoint-টি ব্যবহারই হতো না।

</details>

## Question 4

**Domain:** Development with AWS Services
**Topic:** When to use a VPC

একটি নতুন function Amazon DynamoDB থেকে পড়ে এবং একটি public weather API call করে। তার কোনো private resource লাগে না, আর network-এর পথ নিয়ে কোনো নিয়মও নেই।

কোন network configuration সবচেয়ে ভালো (BEST)?

- A. Internet gateway-সহ একটি public subnet
- B. NAT gateway ও gateway endpoint-সহ private subnet
- C. কোনো VPC configuration নয়
- D. Weather API-র জন্য interface endpoint-সহ private subnet

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** VPC ছাড়া function দুটিতেই পৌঁছায়, কোনো বাড়তি খরচ নেই, আর TLS ও IAM সুরক্ষা দেয়। Public subnet-এ তার public address থাকে না, বের হওয়ার পথও না। NAT gateway কাজ করে, কিন্তু শুধু শুধু খরচ হয়। Weather API endpoint দিয়ে পাওয়া যায় না।

</details>

## Question 5

**Domain:** Security
**Topic:** Restricting access to an endpoint

একটি S3 bucket শুধু একটি নির্দিষ্ট VPC endpoint দিয়ে আসা request পড়তে পারবে। Credentials ফাঁস হলে অন্য কোথাও থেকে তা অকেজো হতে হবে।

Developer bucket policy-তে কী যোগ করবেন?

- A. Function-এর private IP address-এর জন্য একটি allow statement
- B. TLS ছাড়া আসা request-এর জন্য একটি deny statement
- C. `aws:SourceIp`-এ VPC-র address-এর পরিসর দেওয়া একটি allow statement
- D. `aws:SourceVpce` endpoint-এর সঙ্গে না মিললে `s3:GetObject`-এর জন্য একটি deny statement

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Condition-টিতে endpoint-এর ID থাকে, আর explicit deny সব allow-এর চেয়ে শক্তিশালী। `aws:SourceIp`-এ public address থাকে, আর VPC endpoint দিয়ে আসা request-এ এটি পাওয়া যায় না, তাই private পরিসর সেখানে কাজ করে না। TLS বাধ্যতামূলক করা ভালো অভ্যাস, কিন্তু request কোথা থেকে আসছে তা দেখে না।

</details>
