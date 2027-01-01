# AWS console-এ Cognito ল্যাব

**Domains:** Security, Development with AWS Services, Troubleshooting and Optimization

এটি Cognito ল্যাবের console সংস্করণ। ছোট একটি notes service-এ আপনি sign-up ও sign-in যোগ করবেন। Ana ও Ben শুধু নিজের নিজের note দেখবেন, administrator সবগুলো দেখবেন, আর অচেনা কেউ কিছুই দেখবে না। সবকিছু click করে বানাবেন, আর গুরুত্বপূর্ণ পর্দাগুলোর আসল screenshot দেওয়া আছে। **প্রতিটি লেভেল শুরু হয় তত্ত্ব দিয়ে, তারপর সেটি console-এ হাতে-কলমে করবেন।** সব code **Python ও Node.js**-এ আছে।

```flow
**লেভেল 1 থেকে 2:** user, sign-in, আর token-এর ভেতরে কী আছে
**লেভেল 3 থেকে 5:** এমন API, যা token, মালিক ও group যাচাই করে
**লেভেল 6:** sign-up-এ আপনার নিজের নিয়ম
**লেভেল 7 থেকে 9:** user-দের AWS credentials, sign-out, আর একটি template
```

লেভেলগুলোর নম্বর ও বিষয় [CLI সংস্করণের](cognito.bn.html) মতোই। দুটিই করলে ভালো অনুশীলন হয়, তবে একটি পরিষ্কার করে অন্যটি শুরু করুন, কারণ দুটিতে একই নাম ব্যবহার করা হয়েছে। প্রতিটি লেভেলের শেষে একটি checklist আছে, তাই সেখানে সহজেই থামতে পারেন।

## Objectives

- [ ] User pool ও app client তৈরি করা, এবং user-দের sign-up ও sign-in করানো
- [ ] ID, access ও refresh token আলাদা করে চেনা
- [ ] JWT authoriser দিয়ে HTTP API সুরক্ষিত করা
- [ ] User-এর পরিচয় যাচাই করা claim থেকে নেওয়া, কখনো request থেকে নয়
- [ ] Group ও scope দিয়ে user কী করতে পারবে তা সীমিত করা
- [ ] Sign-up-এর সময় একটি Lambda trigger চালানো
- [ ] Identity pool দিয়ে token-এর বদলে temporary AWS credentials নেওয়া
- [ ] Sign-out কী করে আর কী করে না, ব্যাখ্যা করা

## লেভেল 0: প্রস্তুতি

### যা যা লাগবে

- শেখার জন্য আলাদা একটি AWS account। যে account-এ আসল system চলে, সেটি কখনো নয়।
- এমন একটি IAM identity, যা Cognito, Lambda, API Gateway, DynamoDB, S3, IAM ও CloudFormation পরিচালনা করতে পারে। Root user ব্যবহার করবেন না।
- একটি web browser। User-কে sign-in করায় একটি app, console নয়। সেই app-এর ভূমিকা আপনি নেবেন **AWS CloudShell**-এ, যা console-এর ভেতরের একটি terminal।
- লেভেল 9-এর জন্য zip file বানানোর একটি উপায়

Lambda বা API Gateway নতুন লাগছে? আগে [Lambda](lambda-console.bn.html) ও [API Gateway](api-gateway-console.bn.html) console ল্যাব দুটি করুন। এই ল্যাবে function ও route-এর অংশ দ্রুত এগিয়েছে।

> যেকোনো code block-এর ওপরের ট্যাব থেকে **আপনার ভাষা বেছে নিন**: Python বা Node.js। শেষ পর্যন্ত সেটিই রাখুন।

> **খরচ:** প্রায় শূন্য। Lite ও Essentials plan-এ যারা সরাসরি sign-in করেন, মাসে এমন প্রথম 10,000 সক্রিয় user-এর জন্য Cognito ফ্রি। নতুন user pool Essentials ব্যবহার করে। এখানে Plus plan বেছে নেবেন না, কারণ তাতে কোনো free tier নেই।

### ধাপ 0.1: Region বেছে নিন

AWS console-এ sign in করুন, ওপরে ডান দিকের Region menu খুলে **Asia Pacific (Singapore)**, `ap-southeast-1` বেছে নিন।

Screenshot-গুলো 2026 সালের ডিসেম্বরে নেওয়া। AWS প্রায়ই console বদলায়, তাই কোনো বোতাম অন্য জায়গায় থাকতে পারে। ছবি ও লেখায় `111122223333` মানে আপনার account number। **এর জায়গায় নিজেরটি বসান।** ছবির অন্য ID-গুলোও আপনার থেকে আলাদা হবে।

- [ ] আপনি Singapore Region-এ আছেন

## লেভেল 1: Sign-up ও sign-in

**লক্ষ্য:** একটি user pool তৈরি করা, এবং তাতে প্রথম user আনা।

### তত্ত্ব: User pool ও app client

**User pool** হলো user-দের একটি তালিকা, যা তাদের sign-in-ও করায়। **App client** হলো এর সঙ্গে একটি application-এর সংযোগ, যেখানে user কীভাবে sign-in করতে পারবে তার নিজস্ব নিয়ম থাকে।

- Web বা mobile app কোনো **client secret** লুকিয়ে রাখতে পারে না, তাই তার client-এ secret নেই। Server-এর client-এ থাকতে পারে।
- আসল app ব্যবহার করে Cognito-র sign-in পাতা, যার নাম **managed login**, সঙ্গে **authorisation code flow ও PKCE**। অথবা SRP, যা কখনো password পাঠায় না।
- `USER_PASSWORD_AUTH` HTTPS দিয়ে password Cognito-তে পাঠায়। Terminal থেকে এটিই সবচেয়ে সহজে চালানো যায়, তাই এই ল্যাবে এটি ব্যবহার করছি।

### ধাপ 1.1: Pool ও client তৈরি করুন

1. **Cognito**-তে **User pools**, তারপর **Create user pool** চাপুন।
2. **Single-page application (SPA)** বেছে নিন, আর নাম দিন `dva-lab-app`।
3. **Options for sign-in identifiers**-এ **Email**-এ টিক দিন।
4. **Enable self-registration** চালু রাখুন। **Required attributes for sign-up**-এ **email** select করুন।

![Application-এর ধরন, নাম ও sign-in-এর পরিচয়।](images/cognito/define-app.webp)

5. Return URL যেমন আছে রেখে **Create user directory** চাপুন।

আপনি শুধু app-এর নাম দিয়েছেন। Pool-এর নামটি console নিজেই বানিয়েছে। **User pools** খুলে নতুন pool-টিতে যান, **Rename** চাপুন, আর নাম দিন `dva-lab-users`।

> **Console যা যোগ করেছে:** sign-in পাতার জন্য একটি domain, প্রতিটি email ঠিকানা যাচাই, আর **deletion protection**। CLI দিয়ে বানানো pool-এ না চাইলে এগুলোর কোনোটিই থাকে না।

### ধাপ 1.2: Password দিয়ে sign-in চালু করুন

1. Pool-এ **App clients**, তারপর `dva-lab-app`, তারপর **Edit** চাপুন।
2. **Sign in with username and password: ALLOW_USER_PASSWORD_AUTH**-এ টিক দিন।

![App client-এর sign-in flow। টিক না দেওয়া পর্যন্ত password flow বন্ধ থাকে।](images/cognito/client-flows.webp)

3. **Save changes** চাপুন। পাতায় কোনো client secret নেই, কারণ আপনি single-page application বেছে নিয়েছেন।

### ধাপ 1.3: App হিসেবে sign-up করুন

ওপরের terminal icon দিয়ে **CloudShell** খুলুন, আর এটি paste করুন:

```bash
mkdir -p ~/dva-cognito && cd ~/dva-cognito
umask 077
cat > lab.env <<'END'
export AWS_REGION=ap-southeast-1 AWS_PAGER=""
export POOL_ID=$(aws cognito-idp list-user-pools --max-results 60 \
  --query "UserPools[?Name=='dva-lab-users'].Id" --output text)
export CLIENT_ID=$(aws cognito-idp list-user-pool-clients --user-pool-id $POOL_ID \
  --query "UserPoolClients[0].ClientId" --output text)
END
echo "export PASSWORD=Lab-$(openssl rand -hex 10)-Zz9" >> lab.env
source lab.env
```

দুজন user-কে sign up করান:

```bash
for name in ana ben; do
  aws cognito-idp sign-up --client-id "$CLIENT_ID" \
    --username $name@example.com --password "$PASSWORD" --query UserConfirmed
done
```

এটি দুইবার `false` দেখায়। পরীক্ষার দুজন user একই random password ব্যবহার করেন, যা এই folder-এই থাকে। `sign-up` একটি public operation: app এটি AWS credentials ছাড়াই call করে।

> **CloudShell আবার সংযুক্ত হলে** `cd ~/dva-cognito`, তারপর `source lab.env` চালান।

### ধাপ 1.4: User-দের confirm করুন

1. Pool-এ **Users** চাপুন। নতুন user **Unconfirmed** থাকেন, তাই এখনো sign-in করতে পারেন না।

![Ana অপেক্ষায় আছেন, Ben confirm হয়েছেন। User name একটি লম্বা ID, email ঠিকানা নয়।](images/cognito/users.webp)

2. আসল user-কে Cognito email-এ একটি code পাঠায়। `example.com`-এ কেউ mail পড়ে না, তাই কাজটি administrator হিসেবে করুন: user-টি খুলে **Actions**, তারপর **Confirm account**, তারপর **Confirm** চাপুন।
3. অন্য user-এর জন্যও তা-ই করুন।

লম্বা ID-টিই user-এর **`sub`**। Ana email ঠিকানা বদলালেও এটি কখনো বদলায় না, তাই তাঁর data-র key হিসেবে এটিই ব্যবহার করুন।

- [ ] দুজন user-ই **Confirmed**
- [ ] App client কী, ব্যাখ্যা করতে পারেন

> **পরীক্ষার সূত্র:** `Admin` দিয়ে শুরু হওয়া operation-এ IAM permission লাগে, আর সেগুলোর জায়গা আপনার server-এ। `SignUp` ও `InitiateAuth` একটি app call করতে পারে।

## লেভেল 2: Token-এর ভেতরে দেখুন

**লক্ষ্য:** sign-in-এর পরে Cognito একটি app-কে কী দেয়, তা দেখা।

### তত্ত্ব: তিনটি token

| | ID token | Access token | Refresh token |
| --- | --- | --- | --- |
| কাজ | কে sign-in করেছে, app-কে তা বলা | API call করা | নতুন token আনা |
| `token_use` | `id` | `access` | App পড়তে পারে না |
| Email ঠিকানা | আছে | নেই | |
| App client | `aud` | `client_id` | |
| Scope | নেই | আছে | |

JSON Web Token (JWT) **signed, encrypted নয়**। সবাই পড়তে পারে, কিন্তু ধরা না পড়ে কেউ বদলাতে পারে না। এতে কখনো গোপন কিছু রাখবেন না।

ID ও access token default-এ 1 ঘণ্টা টেকে, আর আপনি 5 মিনিট থেকে 1 দিন পর্যন্ত বেছে নিতে পারেন। Refresh token default-এ 30 দিন টেকে, তবে console-এর এই পাতা আমাদের app-এর জন্য 5 দিন দিয়েছে।

### ধাপ 2.1: Sign-in করে claim পড়ুন

এটি CloudShell-এ paste করুন। এতে ছোট দুটি tool তৈরি হয়:

```bash
cat > sign-in.sh <<'END'
#!/bin/bash
umask 077
tokens=$(aws cognito-idp initiate-auth --client-id "$CLIENT_ID" \
  --auth-flow USER_PASSWORD_AUTH --output text \
  --auth-parameters "USERNAME=$1@example.com,PASSWORD=$PASSWORD" \
  --query "AuthenticationResult.[IdToken, AccessToken, RefreshToken]") || exit 1
read -r id access refresh <<< "$tokens"
cat > "$1.tokens" <<EOF
ID_TOKEN="$id"
ACCESS_TOKEN="$access"
REFRESH_TOKEN="$refresh"
EOF
echo "signed in: $1"
END
cat > show.sh <<'END'
#!/bin/bash
source "$1.tokens" || exit 1
[ "$2" = id ] && token=$ID_TOKEN || token=$ACCESS_TOKEN
claims=$(echo "$token" | cut -d. -f2 | tr '_-' '/+')
while [ $(( ${#claims} % 4 )) -ne 0 ]; do claims="$claims="; done
echo "$claims" | openssl base64 -d -A | tr ',' '\n'
echo
END
chmod +x *.sh
```

Ana হিসেবে sign in করুন:

```bash
./sign-in.sh ana
```

Ana-র ID token পড়ুন:

```bash
./show.sh ana id
```

Ana-র access token পড়ুন:

```bash
./show.sh ana access
```

কোনো key ছাড়াই দুটি token পড়লেন। প্রতিটিতে `token_use`, `sub`, `iss` ও `exp` খুঁজুন। Access token-এ `aws.cognito.signin.user.admin` scope-ও আছে, যা দিয়ে Ana Cognito-তে নিজের profile পড়তে ও বদলাতে পারেন।

> **Token-কে password-এর মতোই আগলে রাখুন।** মেয়াদ শেষ না হওয়া পর্যন্ত যার কাছে এটি আছে, সে ওই user হয়ে কাজ করতে পারে। আসল token কোনো website-এ paste করে খুলবেন না।

- [ ] কোন claim দুটি token আলাদা করে, খুঁজে পেয়েছেন
- [ ] Token-এ কেন গোপন কিছু রাখা যায় না, বলতে পারেন

## লেভেল 3: Token যাচাই করে এমন API

**লক্ষ্য:** আপনার code চলার আগেই API Gateway-কে দিয়ে অচেনা কাউকে ফিরিয়ে দেওয়া।

### তত্ত্ব: JWT authoriser কী কী যাচাই করে

```flow
`Authorization: Bearer …` নিয়ে request আসে
API Gateway **signature, issuer, audience ও মেয়াদ** যাচাই করে
একটি যাচাই ব্যর্থ: 401 | সব ঠিক: claim নিয়ে function চলে
Function `sub` পড়ে, আর শুধু সেই user-এর item-এ হাত দেয়
```

Authoriser-এর দুটি setting জরুরি। **Issuer** বলে কার signature মানা হবে, আর API Gateway সেখান থেকেই public key আনে। **Audience** বলে token কোন app client-এর জন্য তৈরি হতে হবে।

### ধাপ 3.1: Table ও role তৈরি করুন

1. **DynamoDB**-তে `dva-lab-user-notes` table তৈরি করুন। Partition key `owner`, sort key `id`, দুটিই **String**।
2. **IAM**-এ **AWS service**, **Lambda**-র জন্য একটি role তৈরি করুন। `AWSLambdaBasicExecutionRole` যুক্ত করুন, আর নাম দিন `dva-lab-user-notes-role`।
3. Role-এ `notes` নামে এই inline policy যোগ করুন। নিজের account number বসান:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["dynamodb:PutItem", "dynamodb:Query", "dynamodb:Scan"],
      "Resource": "arn:aws:dynamodb:ap-southeast-1:111122223333:table/dva-lab-user-notes"
    }
  ]
}
```

### ধাপ 3.2: Function তৈরি করুন

::: python
1. **Lambda**-তে `dva-lab-user-notes` function তৈরি করুন, runtime **Python 3.13**, architecture **arm64**।
:::

::: node
1. **Lambda**-তে `dva-lab-user-notes` function তৈরি করুন, runtime **Node.js 24.x**, architecture **arm64**।
:::

2. **Custom execution role** চালু করুন, আর আগের তৈরি `dva-lab-user-notes-role` বেছে নিন।
3. Code-এর জায়গায় এটি বসান, আর **Deploy** চাপুন:

::: python
```python
import json
import os

import boto3
from boto3.dynamodb.conditions import Key

table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])


def reply(status, body):
    return {
        "statusCode": status,
        "headers": {"content-type": "application/json"},
        "body": json.dumps(body),
    }


def lambda_handler(event, context):
    claims = event["requestContext"]["authorizer"]["jwt"]["claims"]
    owner = claims["sub"]
    route = event["routeKey"]

    if route == "POST /notes":
        text = json.loads(event["body"])["text"]
        table.put_item(Item={"owner": owner, "id": event["requestContext"]["requestId"], "text": text})
        return reply(201, {"saved": text})

    if route == "GET /all-notes":
        groups = claims.get("cognito:groups", "").strip("[]").split()
        if "admins" not in groups:
            return reply(403, {"message": "Only for administrators"})
        items = table.scan()["Items"]
    else:
        items = table.query(KeyConditionExpression=Key("owner").eq(owner))["Items"]
    return reply(200, {"notes": sorted(item["text"] for item in items)})
```
:::

::: node
```javascript
import { DynamoDBClient } from "@aws-sdk/client-dynamodb";
import { DynamoDBDocumentClient, PutCommand, QueryCommand, ScanCommand } from "@aws-sdk/lib-dynamodb";

const table = DynamoDBDocumentClient.from(new DynamoDBClient());
const TableName = process.env.TABLE_NAME;

const reply = (statusCode, body) => ({
  statusCode,
  headers: { "content-type": "application/json" },
  body: JSON.stringify(body),
});

export const handler = async (event) => {
  const { claims } = event.requestContext.authorizer.jwt;
  const owner = claims.sub;

  if (event.routeKey === "POST /notes") {
    const { text } = JSON.parse(event.body);
    const Item = { owner, id: event.requestContext.requestId, text };
    await table.send(new PutCommand({ TableName, Item }));
    return reply(201, { saved: text });
  }

  let command = new QueryCommand({
    TableName,
    KeyConditionExpression: "#owner = :owner",
    ExpressionAttributeNames: { "#owner": "owner" },
    ExpressionAttributeValues: { ":owner": owner },
  });
  if (event.routeKey === "GET /all-notes") {
    const groups = (claims["cognito:groups"] ?? "").replace(/^\[|\]$/g, "").split(" ");
    if (!groups.includes("admins")) return reply(403, { message: "Only for administrators" });
    command = new ScanCommand({ TableName });
  }
  const { Items } = await table.send(command);
  return reply(200, { notes: Items.map(({ text }) => text).sort() });
};
```
:::

4. **Configuration**, **Environment variables**-এ `TABLE_NAME` যোগ করুন, মান `dva-lab-user-notes`। **General configuration**-এ timeout 15 সেকেন্ড করুন।

Function নিজে কোনো token যাচাই করে না। API Gateway তা করে ফেলেছে, আর **claim**-গুলো পাঠিয়ে দেয়। একটি note-এর মালিক সবসময় `sub` claim।

### ধাপ 3.3: API তৈরি করুন

1. **API Gateway**-তে **Create API** চাপুন, আর `dva-lab-user-notes` নামে একটি **HTTP API** বানান।
2. `dva-lab-user-notes` function দিয়ে একটি **Lambda** integration যোগ করুন।
3. এতে তিনটি route যোগ করুন: `POST /notes`, `GET /notes` ও `GET /all-notes`। স্বয়ংক্রিয় deployment-সহ `$default` stage রাখুন।

### ধাপ 3.4: Authoriser যোগ করুন

1. API-তে **Authorization**, তারপর **Manage authorizers**, তারপর **Create** চাপুন। **JWT** রাখুন।
2. নাম দিন `dva-lab-users`, আর identity source যেমন আছে রাখুন।
3. Issuer URL হলো `https://cognito-idp.ap-southeast-1.amazonaws.com/`, তার পরে আপনার **user pool ID**।
4. **Add audience** চাপুন, আর আপনার app client-এর **client ID** দিন।

![Authoriser। Issuer আপনার user pool, আর audience আপনার app client।](images/cognito/authorizer.webp)

5. **Create** চাপুন। এখনো কিছুই সুরক্ষিত নয়: **Attach authorizers to routes** খুলুন, `/all-notes`-এর নিচের **GET** বেছে নিন, `dva-lab-users` select করুন, আর **Attach authorizer** চাপুন।

![সুরক্ষিত route-এ JWT Auth লেখা থাকে।](images/cognito/attached.webp)

6. `/notes`-এর দুটি route-এও এটি যুক্ত করুন। **যে route-এ লেখাটি নেই, সেটি সবার জন্য খোলা।**

### ধাপ 3.5: Call করুন

এটি CloudShell-এ paste করুন:

```bash
cat >> lab.env <<'END'
export API_URL=$(aws apigatewayv2 get-apis \
  --query "Items[?Name=='dva-lab-user-notes'].ApiEndpoint" --output text)
END
source lab.env
cat > call.sh <<'END'
#!/bin/bash
source "$1.tokens" || exit 1
[ "$4" = id ] && token=$ID_TOKEN || token=$ACCESS_TOKEN
curl -s -w ' [%{http_code}]\n' -X "$2" "$API_URL$3" \
  -H "authorization: Bearer $token" -H "content-type: application/json" ${5:+-d "$5"}
END
chmod +x call.sh
```

Token ছাড়া API call করুন:

```bash
curl -s -w ' [%{http_code}]\n' "$API_URL/notes"
```

একটি নকল token দিয়ে call করুন:

```bash
curl -s -w ' [%{http_code}]\n' "$API_URL/notes" -H "authorization: Bearer not.a.token"
```

Ana হিসেবে একটি note সেভ করুন:

```bash
./call.sh ana POST /notes access '{"text": "Buy tea"}'
```

Ana-র note পড়ুন:

```bash
./call.sh ana GET /notes
```

প্রথম দুটি `401` ফেরত দেয়, আর function চলেইনি, তাই তার খরচও হয়নি। এরপর Ana নিজের note সেভ করেন ও পড়েন।

- [ ] তিনটি route-এই **JWT Auth** লেখা আছে
- [ ] বৈধ token ছাড়া request 401 পায়, আর Ana একটি note সেভ করতে পারেন

> **পরীক্ষার সূত্র:** HTTP API-এর **JWT authoriser** যেকোনো OpenID Connect provider-এর সঙ্গে কাজ করে। REST API-তে প্রচলিত পছন্দ হলো **Cognito user pool authoriser**।

## লেভেল 4: বৈধ token-ই যথেষ্ট নয়

**লক্ষ্য:** Ben যেন Ana-র note-এ পৌঁছাতে না পারেন, তা নিশ্চিত করা।

### তত্ত্ব: কে কী যাচাই করে

API Gateway জানে Ben একজন আসল user। কোন data তাঁর, সেটি জানে শুধু আপনার code। Code যদি request থেকে মালিক বা customer ID বিশ্বাস করে, তাহলে sign-in করা যে কেউ অন্যের data পড়তে পারে। ভুলটি এত সাধারণ যে এর আলাদা নাম আছে: **broken object level authorisation**, বা insecure direct object reference।

### ধাপ 4.1: ঠকানোর চেষ্টা করুন

Ben হিসেবে sign in করুন:

```bash
./sign-in.sh ben
```

Ana-র user ID (`sub`) সেভ করুন, যা Ben অপব্যবহার করবেন। এটি কিছু দেখাবে না:

```bash
ANA_SUB=$(./show.sh ana access | grep '"sub"' | cut -d'"' -f4)
```

Ben চেষ্টা করছেন Ana-র নামে একটি note সেভ করতে:

```bash
./call.sh ben POST /notes access "{\"text\": \"Ben was here\", \"owner\": \"$ANA_SUB\"}"
```

Ana-র list পড়ুন:

```bash
./call.sh ana GET /notes
```

Ben-এর list পড়ুন:

```bash
./call.sh ben GET /notes
```

Ana-র তালিকা বদলায়নি, আর note-টি Ben-এর হয়েছে। Function body-র `owner` উপেক্ষা করে claim ব্যবহার করেছে। Table-এ দেখতে চাইলে DynamoDB-তে **Explore table items** খুলুন: প্রতিটি item-এ আছে যিনি আসলে পাঠিয়েছেন তাঁর `sub`।

- [ ] Ben-এর note শুধু Ben-এর তালিকায় আছে
- [ ] কে কী যাচাই করে, বলতে পারেন: API Gateway token, আপনার code মালিক

## লেভেল 5: Group ও scope

**লক্ষ্য:** একজন user-কে বেশি অধিকার দেওয়া, আর শুধু সঠিক ধরনের token গ্রহণ করা।

### তত্ত্ব: Token-এর ভেতরের অধিকার

User pool-এর একটি **group** user-এর token-এ `cognito:groups` claim হিসেবে দেখা দেয়। Token কখনো বদলায় না, তাই নতুন group দেখা যায় শুধু পরের sign-in বা refresh-এর পরে। অধিকার **সরিয়ে নিলে** একই দেরি আপনার বিপক্ষে যায়।

**Scope** বলে একটি token কী কাজে ব্যবহার করা যাবে। Scope থাকে শুধু access token-এ। তাই যে route scope চায়, সে ID token ফিরিয়ে দেয়।

### ধাপ 5.1: Ana-কে administrator করুন

1. User pool-এ **Groups**, তারপর **Create group** চাপুন। `admins` নাম দিয়ে তৈরি করুন।
2. Group-টি খুলে **Add user to group** চাপুন, Ana-কে select করুন, আর **Add** চাপুন।

![Ana admins group-এ যোগ দিচ্ছেন।](images/cognito/add-to-group.webp)

3. CloudShell-এ চালিয়ে দেখুন:

```bash
./call.sh ana GET /all-notes
```

Ana হিসেবে আবার sign in করুন:

```bash
./sign-in.sh ana
```

নতুন token-এ group-টি খুঁজুন:

```bash
./show.sh ana access | grep groups
```

আবার সব note চান:

```bash
./call.sh ana GET /all-notes
```

এবার Ben হিসেবে চান:

```bash
./call.sh ben GET /all-notes
```

Ana-র প্রথম call `403` ফেরত দেয়, যদিও তিনি ততক্ষণে group-এ আছেন: তাঁর token তার চেয়ে পুরোনো। নতুন করে sign-in করলে কাজ করে। Ben এখনো `403` পান।

HTTP API তালিকাটি function-কে `[admins]` text হিসেবে পাঠায়, তাই code bracket সরিয়ে নেয়।

### ধাপ 5.2: শুধু access token গ্রহণ করুন

আগে `./call.sh ana GET /notes id` চালান। API ID token মেনে নেয়, অথচ নেওয়া উচিত নয়।

1. API Gateway-তে **Authorization** চাপুন, আর `/all-notes`-এর নিচের **GET** বেছে নিন।
2. **Authorization scopes**-এ **Add scope** চাপুন, `aws.cognito.signin.user.admin` দিন, আর **Save** চাপুন।

![Route এখন এমন একটি scope চায়, যা শুধু access token-এ আছে।](images/cognito/scope.webp)

3. `/notes`-এর দুটি route-এও তা-ই করুন, আর দুটি token দিয়েই চেষ্টা করুন:

```bash
./call.sh ana GET /notes id
```

এবার access token:

```bash
./call.sh ana GET /notes access
```

এখন ID token পায় `403`, আর access token কাজ করে। আসল system user pool-এর **Resource servers**-এ `notes/read`-এর মতো নিজের scope বানায়। Token সেগুলো পায় managed login বা OAuth endpoint দিয়ে, `InitiateAuth` দিয়ে নয়।

- [ ] নতুন group-এর জন্য কেন নতুন token লাগে, জানেন
- [ ] ID token ফিরিয়ে দেওয়া হয়

> **পরীক্ষার সূত্র:** `401` মানে "আপনার token মানছি না"। `403` মানে "token মানছি, কিন্তু আপনি এটি করতে পারেন না"।

## লেভেল 6: Sign-up-এ আপনার নিজের নিয়ম

**লক্ষ্য:** sign-up-এর সময় নিজের code চালিয়ে শুধু সহকর্মীদের গ্রহণ করা।

### তত্ত্ব: Lambda trigger

নির্দিষ্ট কিছু মুহূর্তে user pool Lambda function call করতে পারে। Function একটি event পায়, তার `response` অংশ বদলাতে পারে, আর পুরো event-টি ফেরত দিতে হয়। Cognito সর্বোচ্চ 5 সেকেন্ড অপেক্ষা করে।

| Trigger | যে কাজে লাগে |
| --- | --- |
| Pre sign-up | নতুন user-কে গ্রহণ, প্রত্যাখ্যান বা confirm করা |
| Post confirmation | Profile তৈরি করা, বা স্বাগত message পাঠানো |
| Pre token generation | Claim যোগ করা, বদলানো বা সরানো |
| Migrate user | Sign-in-এর সময় পুরোনো system থেকে user আনা |
| Define, create ও verify auth challenge | Sign-in-এর নিজস্ব ধাপ বানানো |

### ধাপ 6.1: Function তৈরি করুন

1. IAM-এ Lambda-র জন্য `dva-lab-user-check-sign-up-role` তৈরি করুন, শুধু `AWSLambdaBasicExecutionRole` দিয়ে।
2. Lambda-তে আগের runtime দিয়েই `dva-lab-check-sign-up` function তৈরি করুন। **Custom execution role** চালু করে নতুন role-টি বেছে নিন।
3. Code-এর জায়গায় এটি বসান, আর **Deploy** চাপুন:

::: python
```python
def lambda_handler(event, context):
    email = event["request"]["userAttributes"].get("email", "")
    if not email.endswith("@example.com"):
        raise ValueError("Please use your work email address")
    event["response"]["autoConfirmUser"] = True
    return event
```
:::

::: node
```javascript
export const handler = async (event) => {
  const { email = "" } = event.request.userAttributes;
  if (!email.endsWith("@example.com")) {
    throw new Error("Please use your work email address");
  }
  event.response.autoConfirmUser = true;
  return event;
};
```
:::

### ধাপ 6.2: Pool-এর সঙ্গে যুক্ত করুন

1. User pool-এ **Extensions**, তারপর **Add Lambda trigger** চাপুন।
2. **Sign-up** ও **Pre sign-up trigger** রাখুন। **Assign Lambda function**-এ `dva-lab-check-sign-up` select করুন।

![Trigger। নীল বাক্সে লেখা আছে যে console আপনার হয়ে permission যোগ করে।](images/cognito/trigger.webp)

3. **Add Lambda trigger** চাপুন। CLI-তে permission নিজেকেই যোগ করতে হতো।

### ধাপ 6.3: চালিয়ে দেখুন

অন্য company-র address দিয়ে Eve-কে sign up করানোর চেষ্টা করুন:

```bash
aws cognito-idp sign-up --client-id "$CLIENT_ID" \
  --username eve@other.example --password "$PASSWORD"
```

অনুমোদিত address দিয়ে Cara-কে sign up করান:

```bash
aws cognito-idp sign-up --client-id "$CLIENT_ID" \
  --username cara@example.com --password "$PASSWORD" --query UserConfirmed
```

Cara হিসেবে sign in করুন:

```bash
./sign-in.sh cara
```

Eve-কে `UserLambdaValidationException` ও আপনার message দিয়ে ফিরিয়ে দেওয়া হয়। Cara সঙ্গে সঙ্গে confirm হয়ে যান ও sign-in করতে পারেন।

> **শুধু ল্যাবে:** ঠিকানাটি Cara-র কি না, তা যাচাই না করেই তাঁকে confirm করছি। তাই যে কেউ যেকোনো `@example.com` ঠিকানা নিজের বলে দাবি করতে পারত। আসল pool-এ `autoConfirmUser` বন্ধ রাখুন, আর Cognito-কে code পাঠাতে দিন।

- [ ] Eve sign-up করতে পারে না, Cara পারেন
- [ ] Trigger-কে কী ফেরত দিতে হয়, জানেন

> **পরীক্ষার সূত্র:** "add a tenant ID to the token" মানে **pre token generation** trigger।

## লেভেল 7: User-দের জন্য AWS credentials

**লক্ষ্য:** প্রত্যেক user-কে আপনার API-র মধ্য দিয়ে না গিয়ে সরাসরি S3-তে file রাখতে দেওয়া।

### তত্ত্ব: Identity pool

User pool উত্তর দেয় "আপনি কে?" **Identity pool** উত্তর দেয় "কোন AWS resource আপনি ব্যবহার করতে পারেন?" এটি ID token-এর বদলে একটি IAM role-এর temporary credentials দেয়।

- Role-এর **trust policy**-র শুধু এই identity pool (`aud`) এবং শুধু sign-in করা user (`amr`) মেনে নেওয়া উচিত।
- Role-এর permission-এ `${cognito-identity.amazonaws.com:sub}`-এর জায়গায় প্রতিটি request-এ user-এর **identity ID** বসে। একটি role-এই সবার কাজ চলে, আর প্রত্যেকে নিজের folder পান।
- Identity pool **অতিথিদেরও** credentials দিতে পারে। এখানে আমরা তা চালু করছি না।

### ধাপ 7.1: Identity pool তৈরি করুন

1. **S3**-তে একটি bucket তৈরি করুন। নাম দিন `dva-lab-files-` আর এলোমেলো কিছু অক্ষর ও সংখ্যা। বাকি সব setting যেমন আছে রাখুন।
2. **Cognito**-তে **Identity pools**, তারপর **Create identity pool** চাপুন। **Authenticated access** ও **Amazon Cognito user pool**-এ টিক দিয়ে **Next** চাপুন।

![শুধু sign-in করা user, আর শুধু একটি user pool থেকে। অতিথিদের প্রবেশ বন্ধই থাকে।](images/cognito/identity-trust.webp)

3. **Role-এর জায়গায় থামুন।** Console হয়তো role-কে নিজে থেকেই permission দিতে চাইবে। এই পাতায় লেখা ছিল, এমন role "most other AWS services" ব্যবহার করতে পারে, আর আপনার app-এর প্রত্যেক user সেটি পেয়ে যেত। **Customize**, তারপর **Create new role** চাপুন, আর নাম দিন `dva-lab-user-files-role`।

![আপনার নিজের একটি role। App-এর user-দের জন্য automatic permission অনেক বেশি হয়ে যেত।](images/cognito/identity-role.webp)

4. নামের নিচে **Define parameters** চাপুন। Trust policy-তে identity pool-এর ID লাগে, অথচ সেটি এখনো তৈরিই হয়নি। এই ID দিন, যা কারও নয়, আর **Save** চাপুন:

```text
ap-southeast-1:00000000-0000-0000-0000-000000000000
```

![Identity pool-এর ID-র জায়গায় সাময়িক একটি মান। আপনি ঠিক না করা পর্যন্ত role-টি কেউ ব্যবহার করতে পারে না।](images/cognito/identity-param.webp)

5. Panel-এর শেষে গিয়ে **Create role** চাপুন। তারপর **Next** চাপুন।
6. আপনার user pool ও app client select করুন। **Use default authenticated role** রেখে **Next** চাপুন।

![Identity pool একটি user pool ও একটি app client-কে বিশ্বাস করে।](images/cognito/identity-provider.webp)

7. নাম দিন `dva-lab-identities`, **Next**, তারপর **Create identity pool** চাপুন। তালিকা থেকে **identity pool ID** কপি করুন।

### ধাপ 7.2: Role ঠিক করুন

1. **IAM**-এ `dva-lab-user-files-role` খুলুন, **Trust relationships**, তারপর **Edit trust policy** চাপুন। শূন্যে ভরা ID-র জায়গায় আপনার identity pool ID বসিয়ে **Update policy** চাপুন।

![App-এর user-দের role-এর trust policy।](images/cognito/trust.webp)

2. **Permissions** tab-এ `own-files` নামে এই inline policy যোগ করুন। আপনার bucket-এর নাম বসান:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["s3:GetObject", "s3:PutObject"],
      "Resource": "arn:aws:s3:::YOUR-BUCKET/private/${cognito-identity.amazonaws.com:sub}/*"
    }
  ]
}
```

### ধাপ 7.3: Token-এর বদলে credentials নিন

এটি CloudShell-এ paste করুন। প্রথম লাইনে আপনার bucket-এর নাম দিন:

```bash
echo "export BUCKET=YOUR-BUCKET" >> lab.env
cat >> lab.env <<'END'
export PROVIDER=cognito-idp.ap-southeast-1.amazonaws.com/$POOL_ID
export IDENTITY_POOL_ID=$(aws cognito-identity list-identity-pools --max-results 60 \
  --query "IdentityPools[?IdentityPoolName=='dva-lab-identities'].IdentityPoolId" --output text)
END
source lab.env
cat > get-keys.sh <<'END'
#!/bin/bash
umask 077
source "$1.tokens" || exit 1
login="$PROVIDER=$ID_TOKEN"
identity=$(aws cognito-identity get-id --identity-pool-id "$IDENTITY_POOL_ID" \
  --logins "$login" --query IdentityId --output text) || exit 1
keys=$(aws cognito-identity get-credentials-for-identity --identity-id "$identity" \
  --logins "$login" --output text \
  --query "Credentials.[AccessKeyId, SecretKey, SessionToken]") || exit 1
read -r key secret token <<< "$keys"
cat > "$1.keys" <<EOF
export IDENTITY_ID="$identity"
export AWS_ACCESS_KEY_ID="$key"
export AWS_SECRET_ACCESS_KEY="$secret"
export AWS_SESSION_TOKEN="$token"
EOF
echo "$1 has the identity $identity"
END
cat > files.sh <<'END'
#!/bin/bash
source "$2.keys" || exit 1
folder=$IDENTITY_ID
source "$1.keys" || exit 1
unset AWS_PROFILE
if [ "$3" = put ]; then
  aws s3api put-object --bucket "$BUCKET" --key "private/$folder/hello.txt" \
    --body hello.txt > /dev/null && echo saved
else
  aws s3api get-object --bucket "$BUCKET" --key "private/$folder/hello.txt" \
    copy.txt > /dev/null && cat copy.txt
fi
END
chmod +x *.sh
echo "Hello from S3" > hello.txt
```

`files.sh ben ana get` মানে: Ben হিসেবে Ana-র folder থেকে পড়া।

Token ছাড়া একটি identity চান:

```bash
aws cognito-identity get-id --identity-pool-id "$IDENTITY_POOL_ID"
```

দুজন user-কে sign in করান, আর তাদের জন্য temporary key নিন:

```bash
for name in ana ben; do ./sign-in.sh $name; ./get-keys.sh $name; done
```

Ana হিসেবে Ana-র folder-এ file-টি সেভ করুন:

```bash
./files.sh ana ana put
```

Ana হিসেবে file-টি পড়ুন:

```bash
./files.sh ana ana get
```

Ben হিসেবে এটি পড়ার চেষ্টা করুন:

```bash
./files.sh ben ana get
```

Token ছাড়া request-টি ফিরিয়ে দেওয়া হয়, কারণ এই pool অতিথি মানে না। Ana নিজের folder ব্যবহার করতে পারেন, আর সেখানে Ben পান `AccessDenied`। আপনার কোনো code চলেনি: সিদ্ধান্ত নিয়েছে IAM।

- [ ] Trust policy-তে আপনার আসল identity pool ID আছে
- [ ] Ana নিজের file সেভ করতে ও পড়তে পারেন, Ben সেটি পড়তে পারেন না

> **পরীক্ষার সূত্র:** "users upload directly to S3 or DynamoDB with temporary credentials" ও "guest access" দুটিরই মানে **identity pool**।

## লেভেল 8: Sign-out, আর সঠিক tool বাছাই

**লক্ষ্য:** sign-out-এর পরে token-এর কী হয়, তা দেখা।

### তত্ত্ব: Sign-out যা পারে না

User-কে sign-out করালে **refresh token** বাতিল হয়। কিন্তু API Gateway-র যা যা দরকার, সবই access token-এর ভেতরে আছে, তাই Cognito-কে কেউ জিজ্ঞেস করে না। মেয়াদ শেষ না হওয়া পর্যন্ত সেটি কাজ করতেই থাকে।

Access token-এর মেয়াদ কম রাখুন, যেমন 15 মিনিট, আর app-কে refresh করতে দিন। কাউকে সঙ্গে সঙ্গে আটকাতে হলে আপনার code-কে নিজের একটি তালিকা দেখতে হবে।

### ধাপ 8.1: Refresh করুন, তারপর sign-out

1. এটি CloudShell-এ paste করুন। Refresh password ছাড়াই নতুন token আনে:

```bash
cat > refresh.sh <<'END'
#!/bin/bash
source "$1.tokens" || exit 1
aws cognito-idp initiate-auth --client-id "$CLIENT_ID" \
  --auth-flow REFRESH_TOKEN_AUTH --auth-parameters "REFRESH_TOKEN=$REFRESH_TOKEN" \
  --query "AuthenticationResult.[TokenType, ExpiresIn]" --output text
END
chmod +x refresh.sh
```

Ana হিসেবে sign in করুন:

```bash
./sign-in.sh ana
```

Ana-র জন্য নতুন token নিন:

```bash
./refresh.sh ana
```

2. User pool-এ Ana-র পাতা খুলুন। **Actions**, তারপর **Sign out user** চাপুন ও নিশ্চিত করুন।

![একজন user-এর জন্য administrator যা যা করতে পারেন।](images/cognito/user-actions.webp)

3. দুটিই আবার চেষ্টা করুন:

```bash
./refresh.sh ana
```

Ana-র কাছে থাকা token দিয়েই API call করুন:

```bash
./call.sh ana GET /notes
```

Refresh ব্যর্থ হয় `Refresh Token has been revoked` দিয়ে। API call **এখনো কাজ করে**।

- [ ] Sign-out-এর পরেও একটি token কাজ করতে দেখেছেন
- [ ] কম মেয়াদের access token কেন নিরাপদ, ব্যাখ্যা করতে পারেন

### ধাপ 8.2: সঠিক tool বেছে নিন

| যা দরকার | যা বেছে নেবেন |
| --- | --- |
| App-এর sign-up ও sign-in | User pool |
| App-এর user বা অতিথিদের AWS credentials | Identity pool |
| HTTP API-তে token যাচাই | JWT authoriser |
| REST API-তে token যাচাই | Cognito user pool authoriser |
| নিজের নিয়ম, বা JWT নয় এমন token | Lambda authoriser |
| যেসব caller-এর AWS credentials আছে | IAM authorisation |
| একাধিক AWS account-এ আপনার কর্মীদের sign-in | IAM Identity Center |
| SQL injection, খারাপ IP address বা request-এর বন্যা আটকানো | AWS WAF |

AWS WAF একটি REST API ও একটি user pool সুরক্ষিত করতে পারে, কিন্তু HTTP API-তে যুক্ত হয় না। এখানে সেটি তৈরি করছি না, কারণ web ACL-এর মাসিক খরচ আছে।

- [ ] চার ধরনের authoriser-এর মধ্যে বেছে নিতে পারেন

## লেভেল 9: একটি template থেকে আবার বানান

**লক্ষ্য:** একটি file-এ user, trigger, API ও function-এর বর্ণনা দেওয়া।

### তত্ত্ব: Template-এ নিরাপদ default

- `DefaultAuthorizer` **প্রতিটি** route সুরক্ষিত করে, তাই ভুল করে নতুন কোনো route খোলা থেকে যায় না।
- `Cognito` event trigger-টি যুক্ত করে, আর function call করার permission-ও দেয়।
- `AccessTokenValidity: 15` ও একক `minutes` access token-এর মেয়াদ কম রাখে।
- `UsernameAttributes`-এর মতো কিছু পরিবর্তন pool-টিকেই **বদলে ফেলে**, আর user হারিয়ে যায়। আসল pool-এ `DeletionPolicy: Retain` দিন ও deletion protection চালু করুন।

### ধাপ 9.1: File-গুলো প্রস্তুত করুন

::: python
আপনার computer-এ ধাপ 3.2 ও 6.1-এর code দিয়ে `notes.zip` ও `check_sign_up.zip` বানান। প্রতিটিতে `lambda_function.py` নামে একটি file থাকবে, zip-এর একেবারে ওপরে, কোনো folder-এর ভেতরে নয়।
:::

::: node
আপনার computer-এ ধাপ 3.2 ও 6.1-এর code দিয়ে `notes.zip` ও `check_sign_up.zip` বানান। প্রতিটিতে `index.mjs` নামে একটি file থাকবে, zip-এর একেবারে ওপরে, কোনো folder-এর ভেতরে নয়।
:::

এটি `template.yaml` নামে সেভ করুন:

```yaml
AWSTemplateFormatVersion: "2010-09-09"
Transform: AWS::Serverless-2016-10-31
Description: DVA lab - notes with users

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
    Timeout: 5

Resources:
  Users:
    Type: AWS::Cognito::UserPool
    Properties:
      UsernameAttributes: [email]

  App:
    Type: AWS::Cognito::UserPoolClient
    Properties:
      UserPoolId: !Ref Users
      ExplicitAuthFlows: [ALLOW_USER_PASSWORD_AUTH, ALLOW_REFRESH_TOKEN_AUTH]
      PreventUserExistenceErrors: ENABLED
      AccessTokenValidity: 15
      TokenValidityUnits:
        AccessToken: minutes

  Table:
    Type: AWS::DynamoDB::Table
    Properties:
      BillingMode: PAY_PER_REQUEST
      AttributeDefinitions:
        - { AttributeName: owner, AttributeType: S }
        - { AttributeName: id, AttributeType: S }
      KeySchema:
        - { AttributeName: owner, KeyType: HASH }
        - { AttributeName: id, KeyType: RANGE }

  Api:
    Type: AWS::Serverless::HttpApi
    Properties:
      Auth:
        DefaultAuthorizer: Users
        Authorizers:
          Users:
            IdentitySource: $request.header.Authorization
            AuthorizationScopes: [aws.cognito.signin.user.admin]
            JwtConfiguration:
              issuer: !Sub "https://cognito-idp.${AWS::Region}.amazonaws.com/${Users}"
              audience: [!Ref App]

  Notes:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri:
        Bucket: !Ref CodeBucket
        Key: notes.zip
      Environment:
        Variables:
          TABLE_NAME: !Ref Table
      Policies:
        - Version: "2012-10-17"
          Statement:
            - Effect: Allow
              Action: ["dynamodb:PutItem", "dynamodb:Query", "dynamodb:Scan"]
              Resource: !GetAtt Table.Arn
      Events:
        Save:
          Type: HttpApi
          Properties: { ApiId: !Ref Api, Method: POST, Path: /notes }
        List:
          Type: HttpApi
          Properties: { ApiId: !Ref Api, Method: GET, Path: /notes }
        ListAll:
          Type: HttpApi
          Properties: { ApiId: !Ref Api, Method: GET, Path: /all-notes }

  CheckSignUp:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri:
        Bucket: !Ref CodeBucket
        Key: check_sign_up.zip
      Events:
        SignUp:
          Type: Cognito
          Properties:
            UserPool: !Ref Users
            Trigger: PreSignUp

Outputs:
  ApiUrl:
    Value: !Sub "https://${Api}.execute-api.${AWS::Region}.amazonaws.com"
  ClientId:
    Value: !Ref App
```

তিনটি file-ই আপনার `dva-lab-files-` bucket-এর একেবারে ওপরে upload করুন। App-এর user-রা এগুলো পড়তে পারেন না, কারণ তাঁদের role শুধু নিজের folder-এর অনুমতি দেয়।

### ধাপ 9.2: CloudFormation-এর জন্য role তৈরি করুন

নিজের role না থাকলে stack আপনার সব permission ব্যবহার করত। আগে আরও সীমিত একটি role বানান।

1. IAM-এ একটি role তৈরি করুন। **AWS service** রাখুন, **CloudFormation** বেছে নিন, আর এর নিচের **CloudFormation** use case select করুন। নাম দিন `dva-lab-cfn-role`।
2. `build-users` নামে এই inline policy যোগ করুন:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "ReadTheCode",
      "Effect": "Allow",
      "Action": "s3:GetObject",
      "Resource": "arn:aws:s3:::dva-lab-files-*/*.zip"
    },
    {
      "Sid": "UseTheSamTransform",
      "Effect": "Allow",
      "Action": "cloudformation:CreateChangeSet",
      "Resource": "arn:aws:cloudformation:ap-southeast-1:aws:transform/Serverless-2016-10-31"
    },
    {
      "Sid": "ManageTheUserPool",
      "Effect": "Allow",
      "Action": [
        "cognito-idp:CreateUserPool", "cognito-idp:DescribeUserPool",
        "cognito-idp:UpdateUserPool", "cognito-idp:DeleteUserPool",
        "cognito-idp:GetUserPoolMfaConfig", "cognito-idp:SetUserPoolMfaConfig",
        "cognito-idp:CreateUserPoolClient", "cognito-idp:DescribeUserPoolClient",
        "cognito-idp:UpdateUserPoolClient", "cognito-idp:DeleteUserPoolClient",
        "cognito-idp:ListTagsForResource", "cognito-idp:TagResource"
      ],
      "Resource": "*"
    },
    {
      "Sid": "ManageTheApi",
      "Effect": "Allow",
      "Action": [
        "apigateway:GET", "apigateway:POST", "apigateway:PUT",
        "apigateway:PATCH", "apigateway:DELETE", "apigateway:TagResource"
      ],
      "Resource": [
        "arn:aws:apigateway:ap-southeast-1::/apis",
        "arn:aws:apigateway:ap-southeast-1::/apis/*",
        "arn:aws:apigateway:ap-southeast-1::/tags/*"
      ]
    },
    {
      "Sid": "ManageTheTableAndFunctions",
      "Effect": "Allow",
      "Action": ["dynamodb:*", "lambda:*"],
      "Resource": [
        "arn:aws:dynamodb:ap-southeast-1:*:table/dva-lab-users-*",
        "arn:aws:lambda:ap-southeast-1:*:function:dva-lab-users-*"
      ]
    },
    {
      "Sid": "ManageTheRoles",
      "Effect": "Allow",
      "Action": [
        "iam:CreateRole", "iam:DeleteRole", "iam:GetRole", "iam:PassRole",
        "iam:AttachRolePolicy", "iam:DetachRolePolicy", "iam:GetRolePolicy",
        "iam:PutRolePolicy", "iam:DeleteRolePolicy", "iam:TagRole", "iam:UntagRole"
      ],
      "Resource": "arn:aws:iam::*:role/dva-lab-users-*"
    }
  ]
}
```

Table, function ও role নাম দিয়ে সীমিত করা হয়েছে। User pool-এর ARN-এ নামের বদলে এলোমেলো একটি ID থাকে, তাই ওই অংশটি একইভাবে সীমিত করা যায় না। ল্যাব শেষ হলেই role-টি মুছে ফেলুন।

### ধাপ 9.3: Stack তৈরি করুন

1. এই **quick create** link-টি খুলুন। `YOUR-BUCKET` দুইবার বদলান:

```text
https://ap-southeast-1.console.aws.amazon.com/cloudformation/home?region=ap-southeast-1#/stacks/create/review?templateURL=https://YOUR-BUCKET.s3.ap-southeast-1.amazonaws.com/template.yaml&stackName=dva-lab-users&param_CodeBucket=YOUR-BUCKET
```

::: python
2. Bucket আগে থেকে বসানো আছে। `lambda_function.lambda_handler` ও `python3.13` রাখুন।
:::

::: node
2. Bucket আগে থেকে বসানো আছে। `index.handler` ও `nodejs24.x` বেছে নিন।
:::

3. **Permissions**-এ `dva-lab-cfn-role` select করুন।
4. শেষের বাক্সগুলো পড়ে টিক দিন, আর **Create stack** চাপুন। প্রায় দুই মিনিট লাগে।

### ধাপ 9.4: চালিয়ে দেখুন

**Outputs** tab থেকে দুটি মান নিন, আর এটি CloudShell-এ paste করুন:

```bash
export API_URL=YOUR-API-URL CLIENT_ID=YOUR-CLIENT-ID
```

Sam-কে sign up করান:

```bash
aws cognito-idp sign-up --client-id "$CLIENT_ID" \
  --username sam@example.com --password "$PASSWORD" --query UserConfirmed
```

Sam হিসেবে sign in করুন:

```bash
./sign-in.sh sam
```

একটি note সেভ করুন:

```bash
./call.sh sam POST /notes access '{"text": "From the stack"}'
```

Access token দিয়ে note-টি পড়ুন:

```bash
./call.sh sam GET /notes
```

ID token দিয়ে চেষ্টা করুন:

```bash
./call.sh sam GET /notes id
```

প্রথম system-এর settings-এ ফিরে যান:

```bash
source lab.env
```

Trigger Sam-কে confirm করে, access token কাজ করে, আর ID token পায় `403`।

- [ ] Stack complete, আর Sam একটি note সেভ করতে পারেন
- [ ] Default authoriser কেন বেশি নিরাপদ, জানেন

## কোনো সমস্যা হলে

| যা দেখছেন | সম্ভাব্য কারণ | যা করবেন |
| --- | --- | --- |
| `UserNotConfirmedException` | User ঠিকানা confirm করেননি | Code দিয়ে, বা administrator হিসেবে confirm করুন |
| `NotAuthorizedException: Incorrect username or password` | ভুল password, বা অজানা user | কোনটি, pool ইচ্ছা করেই বলে না |
| `InvalidParameterException: USER_PASSWORD_AUTH flow not enabled` | App client এই flow অনুমোদন করে না | ধাপ 1.2-এ টিক দিন |
| নতুন token দিয়েও API থেকে `401` | Authoriser-এ ভুল issuer বা audience | Token-এর `iss` ও `client_id`-র সঙ্গে মেলান |
| এক ঘণ্টা পরে `401` | Token-এর মেয়াদ শেষ | আবার sign-in বা refresh করুন |
| API থেকে `500`, আর log-এ `jwt` বা `authorizer` | Route-এ authoriser নেই, তাই claim-ও নেই | ওই route-এ সেটি যুক্ত করুন |
| `Forbidden`-সহ `403` | Token-এ route-এর scope নেই | ID token নয়, access token পাঠান |
| Group-এ যোগ দেওয়ার পরে `403` | Token পরিবর্তনের আগের | আবার sign-in বা refresh করুন |
| `UserLambdaValidationException` | আপনার trigger user-কে ফিরিয়ে দিয়েছে | Message ও function-এর log পড়ুন |
| `Policy parameters incomplete` | নতুন role-এ identity pool ID নেই | ধাপ 7.1-এর **Define parameters** চাপুন |
| `InvalidIdentityPoolConfigurationException` | Role-এর trust policy-তে অন্য pool-এর নাম | ধাপ 7.2-এ ID ঠিক করুন |
| User pool মোছা যাচ্ছে না | Deletion protection চালু, বা domain রয়ে গেছে | Clean up-এর ধাপ 4 অনুসরণ করুন |

## Clean up

শুধু এই ল্যাবে যা তৈরি হয়েছে, তা-ই মুছুন। নিশ্চিত করার আগে প্রতিটি পাতার নাম পড়ুন, কারণ মুছে ফেললে আর ফেরানো যায় না। কোনো লেভেল বাদ দিয়ে থাকলে এখানেও সেটির জিনিস বাদ দিন।

1. **Stack:** CloudFormation-এ `dva-lab-users` stack খুলে **Delete stack** চাপুন। এটি চলে যাওয়া পর্যন্ত অপেক্ষা করুন। এর জন্য `dva-lab-cfn-role` লাগে, তাই সেই role আগে মুছবেন না।
2. **API:** API Gateway-তে `dva-lab-user-notes` মুছুন।
3. **Identity pool:** Cognito-তে `dva-lab-identities` মুছুন।
4. **User pool:** Cognito-তে `dva-lab-users` খুলে **Delete user pool** চাপুন। Domain ও deletion protection, দুটি বাক্সেই টিক দিন, আর pool-এর নাম লিখুন।
5. **Function ও table:** Lambda-তে `dva-lab-user-notes` ও `dva-lab-check-sign-up` function, আর DynamoDB-তে `dva-lab-user-notes` table মুছুন।
6. **Bucket:** S3-তে আপনার `dva-lab-files-` bucket select করুন। **Empty**, তারপর **Delete** চাপুন।
7. **Role ও policy:** IAM-এ `dva-lab-user-notes-role`, `dva-lab-user-check-sign-up-role`, `dva-lab-user-files-role` ও `dva-lab-cfn-role` মুছুন। **Policies**-এ `dva-lab-user-files-rolePolicy` মুছুন, যা console role-টির সঙ্গে বানিয়েছিল। API Gateway হয়তো `AWSServiceRoleForAPIGateway`-ও বানিয়েছে। এর কোনো খরচ নেই, তাই রেখে দিতে পারেন।
8. **Log:** CloudWatch-এ `/aws/lambda/dva-lab-` দিয়ে শুরু log group-গুলো মুছুন, যদি সেগুলো এই ল্যাবের হয়।
9. **Token ও password:** CloudShell-এ `rm -r ~/dva-cognito` চালান। CloudShell আপনার file রেখে দেয়, তাই এটি জরুরি।

- [ ] কোনো `dva-lab` pool, API, function, table, bucket, role, policy বা stack বাকি নেই
- [ ] Token-এর folder-টি আর নেই

## Flashcards

- User pool কী করে? :: User-দের রাখে, sign-in করায়, আর app-কে token দেয়।
- Identity pool কী করে? :: Token-এর বদলে একটি IAM role-এর temporary AWS credentials দেয়।
- API-র কোন token গ্রহণ করা উচিত? :: Access token।
- কোন claim ID token ও access token আলাদা করে? :: `token_use`।
- JWT কি encrypted? :: না। এটি signed: সবাই পড়তে পারে, কিন্তু ধরা না পড়ে কেউ বদলাতে পারে না।
- User-এর data-র key কোন claim হওয়া উচিত? :: `sub`, কারণ এটি কখনো বদলায় না।
- JWT authoriser কী যাচাই করে? :: Signature, issuer, audience বা client ID, সময়, আর route যে scope চায়।
- নতুন group সঙ্গে সঙ্গে কাজ করে না কেন? :: পুরোনো token-এ সেটি নেই। User-এর নতুন token লাগে।
- কোন trigger নতুন user-কে ফিরিয়ে দিতে পারে? :: Pre sign-up।
- কোন trigger token-এ claim যোগ করে? :: Pre token generation।
- Sign-out করলে কি API Gateway-তে access token থেমে যায়? :: না। মেয়াদ শেষ না হওয়া পর্যন্ত কাজ করে।
- কোন policy variable প্রত্যেক identity pool user-কে নিজের folder দেয়? :: `${cognito-identity.amazonaws.com:sub}`

## Sources

- [Amazon Cognito user pools](https://docs.aws.amazon.com/cognito/latest/developerguide/cognito-user-pools.html)
- [Authentication flows](https://docs.aws.amazon.com/cognito/latest/developerguide/amazon-cognito-user-pools-authentication-flow-methods.html)
- [ID tokens](https://docs.aws.amazon.com/cognito/latest/developerguide/amazon-cognito-user-pools-using-the-id-token.html)
- [Access tokens](https://docs.aws.amazon.com/cognito/latest/developerguide/amazon-cognito-user-pools-using-the-access-token.html)
- [Ending sessions with token revocation](https://docs.aws.amazon.com/cognito/latest/developerguide/token-revocation.html)
- [JWT authorisers for HTTP APIs](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-jwt-authorizer.html)
- [Lambda triggers](https://docs.aws.amazon.com/cognito/latest/developerguide/cognito-user-pools-working-with-lambda-triggers.html)
- [Pre sign-up trigger](https://docs.aws.amazon.com/cognito/latest/developerguide/user-pool-lambda-pre-sign-up.html)
- [Identity pools and IAM roles](https://docs.aws.amazon.com/cognito/latest/developerguide/iam-roles.html)
- [Identity pool authentication flow](https://docs.aws.amazon.com/cognito/latest/developerguide/authentication-flow.html)
- [Feature plans](https://docs.aws.amazon.com/cognito/latest/developerguide/cognito-sign-in-feature-plans.html)
- [Amazon Cognito pricing](https://aws.amazon.com/cognito/pricing/)

## Question 1

**Domain:** Security
**Topic:** User pools and identity pools

একটি mobile app-এ user-দের email ও password দিয়ে sign-up করতে দিতে হবে। Sign-in-এর পরে প্রত্যেক user সরাসরি একটি Amazon S3 bucket-এ নিজের prefix-এ ছবি upload করেন।

Developer-এর কোন সমন্বয়টি ব্যবহার করা উচিত?

- A. Sign-in-এর জন্য user pool, আর temporary AWS credentials-এর জন্য identity pool
- B. Sign-in-এর জন্য identity pool, আর temporary AWS credentials-এর জন্য user pool
- C. শুধু user pool, কারণ Amazon S3 তার access token গ্রহণ করে
- D. প্রত্যেকের জন্য একটি IAM user, যা একটি Lambda trigger তৈরি করে

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Sign-up ও sign-in সামলায় user pool। Identity pool ID token-এর বদলে একটি role-এর temporary credentials দেয়, আর সেই role-এর policy identity ID-কে prefix হিসেবে ব্যবহার করতে পারে। S3 user pool-এর token গ্রহণ করে না। IAM user আপনার account-এর মানুষ ও tool-এর জন্য, app-এর user-দের জন্য নয়।

</details>

## Question 2

**Domain:** Security
**Topic:** Authorisation in code

একটি HTTP API Amazon Cognito user pool-সহ JWT authoriser ব্যবহার করে। পরীক্ষায় দেখা গেল, sign-in করা user query string-এর `customerId` বদলে অন্য গ্রাহকের order পড়তে পারে।

Developer কীভাবে এটি ঠিক করবেন?

- A. Access token-এর মেয়াদ কমিয়ে 5 মিনিট করা
- B. Token-এর সঙ্গে API key-ও বাধ্যতামূলক করা
- C. Request context-এর `sub` claim-কে customer ID হিসেবে ব্যবহার করা, আর query string উপেক্ষা করা
- D. User pool-এ MFA চালু করা

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Authoriser প্রমাণ করে caller কে, কিন্তু কোন data তার, সেটি code-কে ঠিক করতে হয়। যাচাই করা claim caller বদলাতে পারে না। কম মেয়াদের token, API key বা MFA আসল একজন user-কে অন্যের data চাওয়া থেকে আটকায় না।

</details>

## Question 3

**Domain:** Development with AWS Services
**Topic:** Lambda triggers

একটি SaaS application-এর Amazon Cognito user pool যত token দেয়, তার প্রতিটিতে `tenant_id` claim দরকার। মানটি একটি DynamoDB table-এ আছে।

Developer-এর কোন সমাধান ব্যবহার করা উচিত?

- A. Token-এ claim লেখে এমন একটি pre sign-up trigger
- B. Table পড়ে claim যোগ করে এমন একটি pre token generation trigger
- C. `tenant_id` দিয়ে `AdminUpdateUserAttributes` call করে এমন একটি post confirmation trigger
- D. Token-এ claim যোগ করে এমন একটি Lambda authoriser

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Pre token generation trigger প্রতিবার token তৈরির সময় চলে, আর claim যোগ করতে, বদলাতে বা সরাতে পারে। Pre sign-up চলে user তৈরির আগে, token বদলাতে পারে না। User attribute শুধু ID token-এ custom attribute হিসেবে আসে, সব token-এ নয়। Authoriser context পাঠাতে পারে, কিন্তু signed token বদলাতে পারে না।

</details>

## Question 4

**Domain:** Troubleshooting and Optimization
**Topic:** Token revocation

একজন administrator `AdminUserGlobalSignOut` দিয়ে একজন user-কে সব device থেকে sign-out করান। User তারপরও কিছুক্ষণ company-র HTTP API call করতে পারেন। API-তে একটি JWT authoriser আছে।

এর ব্যাখ্যা কী?

- A. Authoriser token-এর signature ও মেয়াদ দেখে, কিন্তু সেটি বাতিল হয়েছে কি না তা দেখে না
- B. API Gateway function-এর response 1 ঘণ্টা cache করে
- C. User-এর refresh token এখনো বৈধ
- D. Global sign-out শুধু identity pool-এ খাটে

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Authoriser-এর যা দরকার সব token-এই আছে, তাই কেউ Cognito-কে জিজ্ঞেস করে না। মেয়াদ শেষ না হওয়া পর্যন্ত এটি কাজ করে, তাই access token-এর মেয়াদ কম রাখা ভালো। HTTP API response cache করে না। Global sign-out refresh token বাতিল করে, আর এটি user pool-এরই বিষয়।

</details>

## Question 5

**Domain:** Troubleshooting and Optimization
**Topic:** JWT authorisers

একজন developer একটি HTTP API-তে JWT authoriser যোগ করেন। এক মিনিট আগে পাওয়া token দিয়েও প্রতিটি request `401` ফেরত দেয়। Function-এর log খালি।

কোন দুটি কারণ সম্ভব? (Select TWO.)

- A. Function-এর role user pool পড়তে পারে না
- B. Authoriser-এর audience-এ app client-এর ID নেই
- C. User সঠিক group-এ নেই
- D. Authoriser-এর issuer URL অন্য একটি user pool-এর
- E. Function একটি error ফেরত দিয়েছে

<details>
<summary>Answer</summary>

**Answer:** B, D

**Explanation:** API Gateway token-এর সঙ্গে issuer এবং audience বা client ID মেলায়, আর না মিললে function চলার আগেই `401` দেয়। Log-ও সে কারণেই খালি। এই যাচাইয়ে function-এর role-এর কোনো ভূমিকা নেই। Group যাচাই করে আপনার code, আর function-এর error হলে `500` আসত।

</details>
