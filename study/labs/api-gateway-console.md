# API Gateway lab in the AWS console

**Domains:** Development with AWS Services, Security, Testing and Deployment, Troubleshooting and Optimization

This is the console version of the API Gateway lab. You build the same notes API by clicking instead of typing AWS commands, with a real screenshot of each important screen. **Every level starts with a short explanation, then you do it in the console.** All the code is in **Python and Node.js**.

```flow
**Levels 1 to 3:** a first API, then Lambda and DynamoDB, then proper errors
**Levels 4 to 5:** check requests at the door, and separate test from live
**Levels 6 to 7:** who may call | how often they may call
**Levels 8 to 9:** a queue without a function | a web page on another origin
**Levels 10 to 12:** monitoring, HTTP APIs and a template
```

The levels have the same numbers and topics as in the [CLI version](api-gateway.html). Doing both is good practice, but clean up one before you start the other, because they use the same names. You don't have to finish in one day: every level ends with a checklist, which is a good place to stop.

New to Lambda? Do the [Lambda console lab](lambda-console.html) first. This one moves faster through roles and functions.

## Objectives

- [ ] Build a REST API and explain resources, methods, integrations, deployments and stages
- [ ] Tell from a status code whether API Gateway or your code refused a request
- [ ] Reject bad requests before they reach a function
- [ ] Send each stage to its own Lambda alias, and test a canary release
- [ ] Protect an API with a resource policy, a Lambda authoriser and IAM
- [ ] Accept slow work through SQS, and fix a CORS error
- [ ] Find slow and failing requests with access logs and an alarm
- [ ] Choose between a REST API and an HTTP API

## Level 0: Get ready

### What you need

- An AWS account that you use for learning, never one that runs real systems
- An IAM identity that can manage API Gateway, Lambda, IAM, DynamoDB, SQS, S3, CloudWatch and CloudFormation. Don't use the root user.
- A web browser
- A terminal with `curl` and `openssl`, to call your API. macOS and Linux have both. On Windows, use WSL. You don't need the AWS CLI.

> **Choose your language** with the tabs on any code block: Python or Node.js. The screenshots show Python, but the API Gateway screens are the same for both.

> **Cost:** API Gateway charges for each request, and this lab sends about a hundred. Everything else is also charged by use, in tiny amounts. **An API cache is different: it is charged for every hour it exists**, so this lab explains it but never turns it on. Finish with the clean-up.

### Step 0.1: Choose your Region

1. Sign in to the AWS console.
2. Open the Region menu at the top right, and choose **Asia Pacific (Singapore)**, `ap-southeast-1`. The addresses and policies in this lab use that Region.

The screenshots were taken in December 2026. AWS changes the console often, so a button may have moved. In the pictures and the text, `111122223333` stands for your account number, and `203.0.113.10` for your internet address. **Replace both with your own.**

- [ ] The Region menu shows Singapore

## Level 1: An API with no code

**Goal:** see every part of a REST API before you add a function.

### The parts of a REST API

Amazon API Gateway is a front door. It receives HTTP requests, checks them, passes them to something that does the work, and returns the answer.

| Part | What it is |
| --- | --- |
| Resource | A path, such as `/health` |
| Method | An HTTP verb on that path, such as `GET` |
| Integration | What answers the request: a Lambda function, another AWS service, an HTTP address or a mock |
| Deployment | A snapshot of all of it |
| Stage | A name, such as `dev`, that gives one snapshot an address |

Every request passes through four boxes. You will see them drawn on the screen:

```flow
**Method request:** check who is calling and what they sent
**Integration request:** change it into the form the backend expects
**Integration response:** change the backend's answer
**Method response:** say which statuses and headers the client can get
```

**Changes aren't live until you deploy them.** You edit one working copy, and each stage keeps serving its last snapshot.

There are three endpoint types. **Regional** serves clients from your Region. **Edge-optimised** goes through CloudFront, for clients around the world. **Private** can be reached only from inside a VPC.

### Step 1.1: Create the API

1. Type `API Gateway` in the search box at the top, and open it. Check that the Region is Singapore.
2. Choose to create an API. Find **REST API**, not the private one, and choose **Build**.
3. Keep **New API**. Name it `dva-lab-notes`, and keep **Regional**.

![A new REST API with a Regional endpoint.](images/api-gateway/api-form.webp)

4. Choose **Create API**.

### Step 1.2: Let in only your address

An API's address is public, so decide who can use it before it has one. A **resource policy** is attached to the API itself.

1. Open `https://checkip.amazonaws.com` in a new tab. It shows your internet address.
2. In the API's menu on the left, choose **Resource policy**, then **Create policy**.
3. Paste this. Replace `203.0.113.10` with your address, and keep `/32`, which means "only this one".

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": "*",
      "Action": "execute-api:Invoke",
      "Resource": "execute-api:/*"
    },
    {
      "Effect": "Deny",
      "Principal": "*",
      "Action": "execute-api:Invoke",
      "Resource": "execute-api:/*",
      "Condition": {
        "NotIpAddress": {
          "aws:SourceIp": "203.0.113.10/32"
        }
      }
    }
  ]
}
```

![The policy allows everyone, then denies every address except one.](images/api-gateway/resource-policy.webp)

4. Save it.

Why a `Deny`, and not just an `Allow` for your address? Later you will add other ways to be allowed in. An explicit `Deny` beats every `Allow`, so the address check always holds.

### Step 1.3: Add GET /health

1. In the menu, choose **Resources**, then **Create resource**. Keep the path `/`, name it `health`, and create it.

![A resource is one part of a path. Leave CORS off until Level 9.](images/api-gateway/resource-create.webp)

2. With `/health` selected, choose **Create method**. Choose the method type **GET** and the integration type **Mock**, then **Create method**.

![A mock integration lets API Gateway answer by itself, with no backend.](images/api-gateway/method-mock.webp)

3. The new method shows the four boxes. Open the **Integration response** tab, and choose **Edit** on the default response.

![The four boxes from above, now for GET /health.](images/api-gateway/method-execution.webp)

4. Open **Mapping templates**. If there is no template yet, add one. Set the content type to `application/json`, type this as the template body, and save:

```json
{"status": "ok"}
```

![The template is the whole answer, because nothing stands behind a mock.](images/api-gateway/mapping-template.webp)

### Step 1.4: Call it, then deploy it

The API ID is beside the API's name at the top of the page. In a terminal, save the API's address with your own ID in it. This prints nothing:

```bash
API=https://YOUR-API-ID.execute-api.ap-southeast-1.amazonaws.com
```

Now call the API:

```bash
curl -i "$API/dev/health"
```

You get **403** and `Forbidden`, because there is no `dev` stage yet. Now deploy:

1. Choose **Deploy API**. For the stage, choose **New stage**, and name it `dev`. Then choose **Deploy**.

![A deployment needs a stage. This one makes a new stage called dev.](images/api-gateway/deploy.webp)

2. The console opens **Stages**. The **Invoke URL** is the address of this stage.

![The dev stage, with its address and the deployment that it serves.](images/api-gateway/stage-url.webp)

3. Call it again, then call a path that doesn't exist:

```bash
curl -i "$API/dev/health"
```

Now the path that doesn't exist:

```bash
curl -i "$API/dev/nothing"
```

The first call returns 200 and `{"status": "ok"}`. The second returns 403 and `Missing Authentication Token`. That message is misleading: it often means that the **path or method isn't there**, not that you forgot a token.

Keep this terminal open. The lab uses `API`, and later a token, in the same window.

- [ ] `/health` returns 200
- [ ] You can explain both 403 responses

> **Exam link:** changes to a REST API aren't live until you **deploy** them to a stage. "It works in the console test but not on the URL" is the usual clue.

## Level 2: Add Lambda and DynamoDB

**Goal:** save a note and read it back.

### Proxy and non-proxy integrations

| | Proxy integration | Non-proxy integration |
| --- | --- | --- |
| What the backend gets | The whole request, as one event | Only what your mapping template builds |
| Who builds the answer | Your function: status, headers and body | API Gateway, from your settings |
| Best for | Most Lambda functions | Calling an AWS service, or changing the format without code |

This level uses a **Lambda proxy integration**. In the event, `httpMethod`, `pathParameters` and `body` describe the request. The function must return a `statusCode`, and a `body` that is **text**. Returning an object there is a classic cause of a 502.

**Two permissions meet here.** The function's **execution role** says what the function can do, such as write to a table. Its **resource-based policy** says who can call it, and API Gateway must be on it.

### Step 2.1: Create the table

1. Search for `DynamoDB`, open it, and choose **Create table**.
2. Name it `dva-lab-notes`, with the partition key `id` of type **String**. Keep the default settings, which charge for each request, and create it.

### Step 2.2: Create the role

1. In **IAM**, choose **Roles**, then **Create role**. Keep **AWS service**, choose **Lambda**, and choose **Next**.
2. Tick `AWSLambdaBasicExecutionRole`, and choose **Next**. Name the role `dva-lab-notes-role`, and create it.
3. Open the role. Choose **Add permissions**, then **Create inline policy**, then **JSON**. Paste this with your account number:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["dynamodb:PutItem", "dynamodb:GetItem", "dynamodb:DeleteItem"],
      "Resource": "arn:aws:dynamodb:ap-southeast-1:111122223333:table/dva-lab-notes"
    }
  ]
}
```

4. Choose **Next**, name the policy `use-notes`, and create it. The function may write logs, and use three actions on this one table.

### Step 2.3: Create the function

1. In **Lambda**, create an event function from scratch. Name it `dva-lab-notes`, and choose the runtime below.

::: python
Choose **Python 3.13**.
:::

::: node
Choose **Node.js 24.x**.
:::

2. Open **Additional settings**. Turn on **ARM64 architecture**, and turn on **Custom execution role**. Choose **Use existing role**, select `dva-lab-notes-role`, and save. Then create the function.

> **Don't skip Custom execution role.** In some accounts, the default is a new role that can use most AWS services.

3. On the **Code** tab, replace everything with this:

::: python
The file is `lambda_function.py`:

```python
import json
import os

import boto3

table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])


def lambda_handler(event, context):
    if event["httpMethod"] == "POST":
        data = json.loads(event["body"])
        note = {"id": event["requestContext"]["requestId"], "title": data["title"]}
        table.put_item(Item=note)
    else:
        note = table.get_item(Key={"id": event["pathParameters"]["id"]}).get("Item")
    return {
        "statusCode": 200,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(note),
    }
```
:::

::: node
The file is `index.mjs`:

```javascript
import { DynamoDBClient } from "@aws-sdk/client-dynamodb";
import { DynamoDBDocumentClient, GetCommand, PutCommand } from "@aws-sdk/lib-dynamodb";

const client = DynamoDBDocumentClient.from(new DynamoDBClient({}));
const TableName = process.env.TABLE_NAME;

export const handler = async (event) => {
  let note;
  if (event.httpMethod === "POST") {
    const { title } = JSON.parse(event.body);
    note = { id: event.requestContext.requestId, title };
    await client.send(new PutCommand({ TableName, Item: note }));
  } else {
    const { id } = event.pathParameters;
    ({ Item: note } = await client.send(new GetCommand({ TableName, Key: { id } })));
  }
  return {
    statusCode: 200,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(note ?? null),
  };
};
```
:::

4. Choose **Deploy**.
5. Open **Configuration**. Under **Environment variables**, add `TABLE_NAME` with the value `dva-lab-notes`. Under **General configuration**, set the memory to 256 MB and the timeout to 10 seconds.

`requestContext.requestId` is unique to each request, which makes it a handy ID for a new note.

### Step 2.4: Connect it to the API

1. Go back to the API's **Resources**. Select `/`, and create the resource `notes`.
2. Select `/notes`, and create a resource called `{id}` under it. The braces make it a **path parameter**: whatever the client puts there arrives as `pathParameters.id`.
3. Select `/notes`, and choose **Create method**. Choose **POST** and **Lambda function**, turn on **Lambda proxy integration**, and select `dva-lab-notes`. Then create the method.

![The blue box says that the console adds API Gateway to the function's resource-based policy. Below it is the integration timeout, 29 seconds.](images/api-gateway/method-lambda.webp)

4. Select `/{id}`, and create a **GET** method in the same way.

![The resources so far. The backend box now shows Lambda, with a proxy integration.](images/api-gateway/notes-tree.webp)

### Step 2.5: Test it before you deploy

1. Select the **POST** method under `/notes`, and open the **Test** tab.
2. Type this as the request body, and choose **Test**:

```json
{"title": "Buy milk"}
```

![The Test tab calls the working copy, not a stage. It also shows API Gateway's own log.](images/api-gateway/test-tab.webp)

The console's test works, but clients still can't use the route. To see that for yourself, first make a small shortcut named `call`. It runs `curl` with the right content type and shows the headers. This only saves the shortcut, so it prints nothing:

```bash
call() { curl -i -H "Content-Type: application/json" "$@"; echo; }
```

Now use the shortcut to save a note:

```bash
call "$API/dev/notes" -d '{"title": "Buy milk"}'
```

You get 403 and `Missing Authentication Token`. Choose **Deploy API**, select the stage `dev`, and run the same command again. Now you get 200 and the new note.

Copy the note's `id` from the answer, and save it. This prints nothing:

```bash
ID=PASTE-THE-ID-HERE
```

Read the note back:

```bash
call "$API/dev/notes/$ID"
```

- [ ] You saved a note and read it back
- [ ] You can say why the first call failed when the test had worked

> **Exam link:** a **500** with nothing in the function's log usually means that API Gateway may not invoke it. The console adds that permission for you, while the CLI and most templates need it written down.

## Level 3: Proper errors

**Goal:** return errors that help the caller, without showing them your internals.

### What the status codes mean

| Status | Who caused it | Usual reason |
| --- | --- | --- |
| 400 | The caller | The request is wrong |
| 401 or 403 | The caller | Not signed in, or not allowed |
| 404 | The caller | The item doesn't exist |
| 429 | The caller | Too many requests |
| 500 | Your side | Your code caught a fault, or API Gateway couldn't invoke the function |
| 502 | Your side | The function failed, or returned the wrong format |
| 504 | Your side | The backend was slower than the integration timeout |

A good API returns a **4xx** with a clear message when the caller can fix the problem. For a fault on your side it returns a **5xx** with a request ID, and keeps the detail in the log.

The integration timeout is 29 seconds by default, whatever the function's own timeout is.

### Step 3.1: Break it

Send text that isn't JSON:

```bash
call "$API/dev/notes" -d 'hello'
```

Ask for a note that doesn't exist:

```bash
call "$API/dev/notes/no-such-note"
```

- The first call returns **502** and `Internal server error`. The caller can't tell what to fix. An error that your code doesn't catch becomes a 502.
- The second returns 200 and `null`. That's wrong too: a missing note should be a 404.

To see the real reason for the 502, open the function's **Monitor** tab, and choose **View CloudWatch logs**.

### Step 3.2: Handle every case

Replace the function's code with this, and choose **Deploy**:

::: python
The file is `lambda_function.py`:

```python
import json
import logging
import os

import boto3

logger = logging.getLogger()
table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])
ORIGIN = os.environ.get("ALLOWED_ORIGIN")


class InvalidNote(Exception):
    pass


def save(note_id, data, replace=False):
    if not data.get("title"):
        raise InvalidNote("title is required")
    note = {"id": note_id, "title": data["title"], "content": data.get("content", "")}
    condition = {"ConditionExpression": "attribute_exists(id)"} if replace else {}
    try:
        table.put_item(Item=note, **condition)
    except table.meta.client.exceptions.ConditionalCheckFailedException:
        return None
    return note


def route(event):
    method = event["httpMethod"]
    request_id = event["requestContext"]["requestId"]
    note_id = (event["pathParameters"] or {}).get("id", request_id)
    if method == "GET":
        return 200, table.get_item(Key={"id": note_id}).get("Item")
    if method == "DELETE":
        reply = table.delete_item(Key={"id": note_id}, ReturnValues="ALL_OLD")
        return 200, reply.get("Attributes")
    data = json.loads(event["body"] or "{}")
    if method == "PUT":
        return 200, save(note_id, data, replace=True)
    return 201, save(note_id, data)


def lambda_handler(event, context):
    request_id = event["requestContext"]["requestId"]
    try:
        status, payload = route(event)
        if payload is None:
            status, payload = 404, {"message": "note not found"}
    except (InvalidNote, json.JSONDecodeError) as error:
        status, payload = 400, {"message": str(error)}
    except Exception:
        logger.exception("request %s failed", request_id)
        status, payload = 500, {"message": "something went wrong", "requestId": request_id}

    headers = {"Content-Type": "application/json", "X-Version": context.function_version}
    if ORIGIN:
        headers["Access-Control-Allow-Origin"] = ORIGIN
    return {"statusCode": status, "headers": headers, "body": json.dumps(payload)}
```
:::

::: node
The file is `index.mjs`:

```javascript
import { DynamoDBClient } from "@aws-sdk/client-dynamodb";
import { DeleteCommand, DynamoDBDocumentClient, GetCommand, PutCommand } from "@aws-sdk/lib-dynamodb";

const client = DynamoDBDocumentClient.from(new DynamoDBClient({}));
const TableName = process.env.TABLE_NAME;
const ORIGIN = process.env.ALLOWED_ORIGIN;

class InvalidNote extends Error {}

async function save(id, { title, content = "" }, { replace = false } = {}) {
  if (!title) throw new InvalidNote("title is required");
  const note = { id, title, content };
  try {
    await client.send(new PutCommand({
      TableName,
      Item: note,
      ConditionExpression: replace ? "attribute_exists(id)" : undefined,
    }));
  } catch (error) {
    if (error.name === "ConditionalCheckFailedException") return undefined;
    throw error;
  }
  return note;
}

async function find(id) {
  const { Item } = await client.send(new GetCommand({ TableName, Key: { id } }));
  return Item;
}

async function remove(id) {
  const { Attributes } = await client.send(
    new DeleteCommand({ TableName, Key: { id }, ReturnValues: "ALL_OLD" }),
  );
  return Attributes;
}

async function route({ httpMethod, pathParameters, requestContext, body }) {
  const id = pathParameters?.id ?? requestContext.requestId;
  const data = () => JSON.parse(body || "{}");
  switch (httpMethod) {
    case "GET": return [200, await find(id)];
    case "DELETE": return [200, await remove(id)];
    case "PUT": return [200, await save(id, data(), { replace: true })];
    default: return [201, await save(id, data())];
  }
}

export const handler = async (event, context) => {
  const { requestId } = event.requestContext;
  let status, payload;
  try {
    [status, payload] = await route(event);
    if (!payload) [status, payload] = [404, { message: "note not found" }];
  } catch (error) {
    if (error instanceof InvalidNote || error instanceof SyntaxError) {
      [status, payload] = [400, { message: error.message }];
    } else {
      console.error(`request ${requestId} failed`, error);
      [status, payload] = [500, { message: "something went wrong", requestId }];
    }
  }
  const headers = { "Content-Type": "application/json", "X-Version": context.functionVersion };
  if (ORIGIN) headers["Access-Control-Allow-Origin"] = ORIGIN;
  return { statusCode: status, headers, body: JSON.stringify(payload) };
};
```
:::

- A mistake by the caller gives a **4xx** status and a clear message.
- A fault on your side gives a **500**. The detail goes to the log, and the caller gets only a request ID to quote when they ask for help.
- `X-Version` and `ALLOWED_ORIGIN` are for Levels 5 and 9.

### Step 3.3: Add PUT, and try again

1. In the API's **Resources**, select `/{id}`, and create a **PUT** method with the same Lambda proxy integration.
2. Deploy the API to `dev`, then run:

```bash
call "$API/dev/notes" -d 'hello'
```

Send a note without a title:

```bash
call "$API/dev/notes" -d '{"content": "I forgot the title"}'
```

Ask for a note that doesn't exist:

```bash
call "$API/dev/notes/no-such-note"
```

Change your note:

```bash
call "$API/dev/notes/$ID" -X PUT -d '{"title": "Buy oat milk"}'
```

You should see 400, 400, 404 and 200. New function code is live as soon as Lambda updates. Only the new `PUT` route needed an API deployment.

- [ ] Every error now has a sensible status and message

> **Exam link:** with a Lambda proxy integration, a **502** means the function failed or returned the wrong format. A **504** means it didn't answer in time.

## Level 4: Reject bad requests at the door

**Goal:** stop invalid requests before they cost you a function call.

### Models, validators and gateway responses

- A **model** is a JSON schema that API Gateway knows by name. It describes a valid body.
- A **request validator** says what to check: the body, the parameters, or both.
- A **gateway response** is what API Gateway returns when it refuses a request itself, before any integration runs. You can change its status, headers and text.

The model is chosen by content type. If a client sends a content type that has no model, API Gateway skips the body check. So keep the check in your code as well.

### Step 4.1: Describe a valid note

1. In the API's menu, choose **Models**, then **Create model**. Name it `Note`, with the content type `application/json`.
2. Paste this schema, and create it:

```json
{
  "$schema": "http://json-schema.org/draft-04/schema#",
  "title": "Note",
  "type": "object",
  "required": ["title"],
  "properties": {
    "title": { "type": "string", "minLength": 1, "maxLength": 100 },
    "content": { "type": "string", "maxLength": 5000 }
  }
}
```

![The model: a title is required, and it can have 1 to 100 characters.](images/api-gateway/model.webp)

### Step 4.2: Use it on two methods

1. In **Resources**, select **POST** under `/notes`. On the **Method request** tab, choose **Edit**.
2. For **Request validator**, choose **Validate body**.
3. Open **Request body**, choose **Add model**, type `application/json`, and select `Note`. Save.

![The validator says what to check, and the model says what is valid.](images/api-gateway/method-validate.webp)

4. Do the same for **PUT** under `/{id}`.

### Step 4.3: Give a better message

By default, API Gateway says only `Invalid request body`.

1. In the menu, choose **Gateway responses**, select **Bad request body**, and choose **Edit**.
2. Replace the template body for `application/json` with this, and save:

```json
{"message": $context.error.messageString, "hint": "Send JSON. Every note needs a title of 1 to 100 characters"}
```

![The message that callers get when the body doesn't match the model.](images/api-gateway/bad-body.webp)

3. Deploy the API to `dev`, then run:

```bash
call "$API/dev/notes" -d '{"content": "I forgot the title"}'
```

Send a title that is a number:

```bash
call "$API/dev/notes" -d '{"title": 42}'
```

Send a good note:

```bash
call "$API/dev/notes" -d '{"title": "Second note"}'
```

Send a note without a title again, but as plain text:

```bash
curl -i -H "Content-Type: text/plain" "$API/dev/notes" -d '{"content": "No title"}'
```

The first two return 400 with your hint, and the function never ran. The third returns 201. The last one returns 400 with `title is required`: the content type had no model, so the function had to refuse it.

- [ ] An invalid note is refused without running the function

> **Exam link:** "reject invalid requests **before** they reach the backend" means request validation, which only REST APIs have.

## Level 5: Separate test from live

**Goal:** give `dev` and `prod` different versions of the code, then try a change on some of the live traffic.

### Stage variables, aliases and canaries

A **stage variable** is a setting that belongs to one stage. A **Lambda alias** is a name that points to a function version. Put the variable in the integration, and each stage calls its own alias:

```flow
Stage `dev` sets `alias=dev` | Stage `prod` sets `alias=prod`
Alias `dev` points to `$LATEST` | Alias `prod` points to version 1
```

A **canary** sends part of a stage's traffic to a newer deployment, or to other stage variables. If it looks good, you **promote** it. If it looks bad, you delete it, which is the rollback.

Each alias has its **own** resource-based policy, so each one must allow API Gateway.

### Step 5.1: Publish a version and make two aliases

1. In Lambda, open `dva-lab-notes`, and publish a new version from the **Versions** tab. It becomes version 1.
2. Go back to the function. On the **Aliases** tab, create the alias `dev`, pointing to `$LATEST`.
3. Create the alias `prod`, pointing to version 1.

### Step 5.2: Allow API Gateway to call each alias

Do this for `dev`, and then for `prod`:

1. Open the alias. Choose **Configuration**, then **Permissions**. Under **Resource-based policy statements**, choose **Add permissions**. If you see a policy editor, choose **Add individual permissions**.
2. Choose **AWS service**, then **API Gateway**. Fill in:

| Field | Value |
| --- | --- |
| Statement ID | `allow-notes-api` |
| Principal | `apigateway.amazonaws.com` |
| Source ARN | `arn:aws:execute-api:ap-southeast-1:111122223333:YOUR-API-ID/*/*/notes*` |
| Action | `lambda:InvokeFunction` |

![The permission for the alias prod. Check the alias in the path at the top.](images/api-gateway/alias-permission.webp)

The source ARN limits the permission to this API's `/notes` routes. Its parts are the API, the stage, the method and the path.

### Step 5.3: Let the stage choose the alias

1. In the API's **Stages**, select `dev`. On the **Stage variables** tab, add the variable `alias` with the value `dev`.

![One stage variable. It belongs only to this stage.](images/api-gateway/stage-variables.webp)

2. In **Resources**, open **POST** under `/notes`. On the **Integration request** tab, choose **Edit**.
3. Replace the Lambda function with this text, and save:

```text
dva-lab-notes:${stageVariables.alias}
```

![The console can't add the permission for you here, so it shows a warning. You did that in Step 5.2.](images/api-gateway/stage-variable-field.webp)

4. Do the same for **GET** and **PUT** under `/{id}`. Then deploy the API to `dev`.

### Step 5.4: Create the live stage

1. In **Stages**, choose **Create stage**. Name it `prod`, and select the newest deployment.

![The new stage serves the deployment that you choose here. Leave the cache off, because it is charged by the hour.](images/api-gateway/stage-prod.webp)

2. Give `prod` the stage variable `alias` with the value `prod`.
3. Compare the two stages:

```bash
call "$API/dev/notes/$ID"
```

Now `prod`:

```bash
call "$API/prod/notes/$ID"
```

Look at the `x-version` header. `dev` answers with `$LATEST`, and `prod` with `1`. From now on, new code reaches `dev` first. `prod` changes only when you move its alias.

Both stages use the same table here, to keep the lab small. Real systems keep test data and live data apart, usually in separate accounts.

### Step 5.5: Try a canary release

1. Select the stage `prod`, open the **Canary** tab, and create a canary. Set it to 50%, and set the canary override of `alias` to `dev`.

![Half of the live traffic will use the dev alias.](images/api-gateway/canary.webp)

![The canary is on. Promote and Delete are the two ways to end it.](images/api-gateway/canary-tab.webp)

2. Call `prod` ten times:

```bash
for i in 1 2 3 4 5 6 7 8 9 10; do
  curl -si "$API/prod/notes/$ID" | grep -i x-version
done
```

You should see a mixture of `1` and `$LATEST`. When this lab was tested, 13 calls out of 20 got version 1, so don't expect exactly half.

3. Choose **Delete** on the **Canary** tab. That is a rollback.

- [ ] The two stages run different versions
- [ ] You saw the canary share the traffic, then removed it

> **Exam link:** a canary on an **API stage** splits requests between API deployments. A weighted **Lambda alias** splits calls between function versions. Read which one the question is about.

## Level 6: Decide who can call

**Goal:** require a token, and protect the dangerous route with IAM.

### Four ways to protect a route

| Method | Use it when |
| --- | --- |
| IAM | Callers have AWS credentials, such as other AWS services |
| JWT authoriser | Users sign in through Cognito or another OpenID Connect provider |
| Cognito user pool authoriser | Users sign in through Cognito, on a REST API |
| Lambda authoriser | You need your own logic, or a token that isn't a JWT |

A **Lambda authoriser** is a function that answers one question: may this caller continue? It replies with an IAM policy. A **token** authoriser gets one header. A **request** authoriser gets all the headers and parameters.

API Gateway can **cache** that policy, for 5 minutes by default. It then reuses the policy for the caller's next request, which may be to another path. So the policy should cover every path that the caller may use.

> **Older material differs:** REST APIs have supported JWT authorisers since November 2026. Older courses and questions say that only HTTP APIs have them.

### Step 6.1: Make a token

In your terminal, make a random token and print its hash:

```bash
TOKEN=$(openssl rand -hex 32)
```

Print its hash:

```bash
printf %s "$TOKEN" | openssl dgst -sha256 -r | cut -d ' ' -f 1
```

Copy the hash. The function gets only the **hash**. Anyone who reads its settings learns nothing they can use, because a hash can't be turned back into the token. The token exists only in this terminal. If you close it, make a new one, and update the hash in the next step.

### Step 6.2: Create the authoriser function

1. In IAM, create another role for Lambda with only `AWSLambdaBasicExecutionRole`. Name it `dva-lab-authorizer-role`.
2. In Lambda, create the function `dva-lab-authorizer` with the same runtime and ARM64. Turn on **Custom execution role**, and choose `dva-lab-authorizer-role`.
3. Replace its code with this, and choose **Deploy**:

::: python
The file is `lambda_function.py`:

```python
import hashlib
import os


def lambda_handler(event, context):
    headers = {name.lower(): value for name, value in event["headers"].items()}
    token = headers["authorization"].removeprefix("Bearer ")
    known = hashlib.sha256(token.encode()).hexdigest() == os.environ["TOKEN_HASH"]
    api_and_stage = "/".join(event["methodArn"].split("/")[:2])
    return {
        "principalId": "lab-client",
        "policyDocument": {
            "Version": "2012-10-17",
            "Statement": [{
                "Action": "execute-api:Invoke",
                "Effect": "Allow" if known else "Deny",
                "Resource": f"{api_and_stage}/*",
            }],
        },
    }
```
:::

::: node
The file is `index.mjs`:

```javascript
import { createHash } from "node:crypto";

export const handler = async (event) => {
  const headers = new Headers(event.headers);
  const token = headers.get("authorization").replace(/^Bearer /, "");
  const known = createHash("sha256").update(token).digest("hex") === process.env.TOKEN_HASH;
  const apiAndStage = event.methodArn.split("/").slice(0, 2).join("/");
  return {
    principalId: "lab-client",
    policyDocument: {
      Version: "2012-10-17",
      Statement: [{
        Action: "execute-api:Invoke",
        Effect: known ? "Allow" : "Deny",
        Resource: `${apiAndStage}/*`,
      }],
    },
  };
};
```
:::

4. Add the environment variable `TOKEN_HASH`, with the hash as its value.

Header names can arrive in capitals or small letters, so the code ignores the difference. The policy covers the **whole stage**, so it works with the cache.

### Step 6.3: Attach it to the routes

1. In the API's menu, choose **Authorizers**, then **Create authorizer**. Name it `check-token`, choose **Lambda**, and select `dva-lab-authorizer`.

![The console adds the permission that lets API Gateway call this function.](images/api-gateway/authorizer.webp)

2. For the event payload, choose **Request**. For the identity source, choose **Header**, and type `Authorization`. Keep the caching at 300 seconds, and create it.

![If the identity source is missing, API Gateway refuses the request without running the function.](images/api-gateway/authorizer-payload.webp)

3. In **Resources**, edit the **Method request** of **POST** under `/notes`. Set **Authorization** to `check-token`, and save.

![The method now needs a token as well as a valid body.](images/api-gateway/method-authorizer.webp)

4. Do the same for **GET** and **PUT** under `/{id}`. Deploy the API to `dev`.
5. Change the `call` shortcut so that it also sends your token. It prints nothing:

```bash
call() { curl -i -H "Content-Type: application/json" -H "Authorization: Bearer $TOKEN" "$@"; echo; }
```

Now try the API three ways. First with no token, so use plain `curl` and not `call`:

```bash
curl -i "$API/dev/notes/$ID"
```

Then a wrong token:

```bash
curl -i -H "Authorization: Bearer wrong" "$API/dev/notes/$ID"
```

Then the right token, which `call` sends for you:

```bash
call "$API/dev/notes/$ID"
```

You should see **401**, **403** and **200**:

- **401:** the header named as the identity source was missing. API Gateway answered without running the authoriser.
- **403:** the authoriser ran and returned `Deny`.

If all three still return 200, wait a minute. A security change can take a short time to reach the stage after you deploy.

### Step 6.4: Let only AWS identities delete

1. Select `/{id}`, and create a **DELETE** method with a Lambda proxy integration. For the function, type `dva-lab-notes:${stageVariables.alias}`.
2. Under **Method request settings**, set **Authorization** to **AWS IAM**. Create the method, and deploy the API to `dev`.
3. Call it without a signature:

```bash
curl -i -X DELETE "$API/dev/notes/$ID"
```

You get 403 and `Missing Authentication Token`, and this time the message is accurate. A caller now has to **sign** the request with AWS credentials.

4. Now delete a note you don't need from the console. Create one with `call "$API/dev/notes" -d '{"title": "Delete me"}'`, and copy its ID. Open the **Test** tab of the **DELETE** method, and fill in the `id`. Set the stage variable `alias` to `dev`, and choose **Test**.

![The Test tab needs a value for the stage variable, because it doesn't use a stage.](images/api-gateway/delete-test.webp)

**The Test tab skips authorisation.** It proves that the integration works, not that the route is protected. To send a real signed request, use Step 6.4 of the [CLI version](api-gateway.html).

### Step 6.5: Don't forget the live stage

You deployed those changes to `dev` only. `prod` still serves its old snapshot, which needs no token:

```bash
curl -i "$API/prod/notes/$ID"
```

It returns 200. Deploy the API to `prod`, wait a minute, and run it again. Now it returns 401. A security change protects a stage only after you deploy it there.

- [ ] You saw 401 and 403, and can explain the difference
- [ ] You know why the Test tab can't prove that a route is protected

> **Exam link:** in the same account, an IAM caller needs an `Allow` from **either** their own policy or the API's resource policy. From another account, they need it from **both**.

## Level 7: Limit how often they call

**Goal:** give a client a key with a quota, and see a 429.

### API keys and usage plans

An **API key** says which client is calling. A **usage plan** sets how fast, and how often, that client may call.

| Setting | What it limits |
| --- | --- |
| Rate | The steady number of requests per second |
| Burst | How many requests can arrive at once |
| Quota | The total for each day, week or month |

Limits also exist for a whole stage, for one method and for the whole account in a Region. A request over any of them gets a **429**.

> An API key is **not** a security control. It identifies a client for limits and billing. That is why this route still needs the token.

### Step 7.1: Create a key and a small quota

1. In API Gateway's main menu, choose **API keys**, then **Create API key**. Name it `dva-lab-client`, keep **Auto generate**, and save.

![Let API Gateway generate the key.](images/api-gateway/api-key.webp)

2. Choose **Usage plans**, then **Create usage plan**. Name it `dva-lab-free`, and fill in the limits:

| Field | Value |
| --- | --- |
| Rate | 2 |
| Burst | 5 |
| Requests (under Quota) | 5, **Per day** |

Then choose **Create usage plan**.

![A very small plan, so that you can use it up.](images/api-gateway/plan.webp)

3. Open the plan. On **Associated stages**, add the stage `dev` of `dva-lab-notes`. On **Associated API keys**, add `dva-lab-client`.

![The plan now joins one key to one stage, with 5 requests left today.](images/api-gateway/plan-key.webp)

4. In the API's **Resources**, edit the **Method request** of **POST** under `/notes`. Tick **API key required**, and save. Deploy the API to `dev`.

### Step 7.2: Use it up

First call the API without the key:

```bash
call "$API/dev/notes" -d '{"title": "No key"}'
```

You get 403 and `Forbidden`, because this route now needs a key.

Now save your key in the terminal. Copy its value from the **API keys** page, then run this command. It waits for you and shows nothing:

```bash
read -rs KEY
```

Paste the key, and press Enter. You don't see the key while you paste it, and it stays out of your command history.

Change the `call` shortcut so that it also sends the key. It prints nothing:

```bash
call() { curl -i -H "Content-Type: application/json" -H "Authorization: Bearer $TOKEN" -H "x-api-key: $KEY" "$@"; echo; }
```

Save eight notes with it:

```bash
for i in 1 2 3 4 5 6 7 8; do
  call -s "$API/dev/notes" -d "{\"title\": \"Note $i\"}" | grep HTTP
  sleep 1
done
```

About five calls return 201, and then you see **429**. If a new key returns 403, wait a few minutes. Limits are applied on a best-effort basis, so a few extra calls may get through.

### Step 7.3: Raise the quota

Open the usage plan, edit it, and change the quota to 1,000 requests per day.

**This isn't immediate.** When this lab was tested, the console showed 995 requests left straight away, but calls still got 429 for about ten minutes. Go on to Level 8, which doesn't use the key.

- [ ] You used up the quota, saw a 429, and raised the limit

> **Exam link:** a client that gets a 429 should wait and retry with **exponential backoff and jitter**. "Different limits for each customer" means API keys and usage plans, which only REST APIs have.

## Level 8: Accept slow work without a function

**Goal:** put a request straight onto a queue, and answer at once.

### Asynchronous APIs and mapping templates

Importing many notes could take longer than the 29-second integration timeout. So accept the job, reply **202 Accepted**, and do the work later. API Gateway can call SQS itself, with no function in between.

```flow
Client sends `POST /imports`
API Gateway checks it and puts it on the **queue**
The client gets 202 straight away
The **importer** function reads the queue and saves the notes
```

This is a **non-proxy** integration, so you decide what is sent on and what comes back:

- A **mapping template** changes the format. It is written in VTL. `$input.body` is the client's body, and `$util.urlEncode` makes it safe to put in a form.
- **Passthrough** says what happens to a content type that has no template. **Never** refuses it with a **415**.
- The **execution role** is what API Gateway uses to call SQS.
- The **status pattern** on an integration response matches the backend's status. Without one, a failed call could look like a success.

### Step 8.1: Create two queues

1. In **SQS**, create a standard queue called `dva-lab-imports-dlq`. Keep the default settings.
2. Create another standard queue called `dva-lab-imports`. Set the visibility timeout to 60 seconds. Turn on **Dead-letter queue**, choose `dva-lab-imports-dlq`, and set the maximum receives to 3.

![A message that fails three times moves to the dead-letter queue.](images/api-gateway/queue-dlq.webp)

### Step 8.2: Let API Gateway send messages

1. In IAM, create a role. Keep **AWS service**, and choose **API Gateway** as the use case. IAM adds a policy that lets API Gateway write logs, which you will need in Level 10. Name the role `dva-lab-gateway-role`.
2. Open the role, and add this inline policy with your account number. Name it `send-imports`:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "sqs:SendMessage",
      "Resource": "arn:aws:sqs:ap-southeast-1:111122223333:dva-lab-imports"
    }
  ]
}
```

![One role with two jobs: write logs, and send messages to one queue.](images/api-gateway/gateway-role.webp)

### Step 8.3: Add the route

1. In the API's **Models**, create a model called `Import`, with the content type `application/json`:

```json
{
  "$schema": "http://json-schema.org/draft-04/schema#",
  "title": "Import",
  "type": "object",
  "required": ["notes"],
  "properties": {
    "notes": {
      "type": "array",
      "minItems": 1,
      "maxItems": 25,
      "items": {
        "type": "object",
        "required": ["title"],
        "properties": {
          "title": { "type": "string", "minLength": 1, "maxLength": 100 },
          "content": { "type": "string", "maxLength": 5000 }
        }
      }
    }
  }
}
```

2. In **Resources**, create the resource `/imports`, and create a **POST** method on it. Choose **AWS service**, and fill in:

| Field | Value |
| --- | --- |
| AWS Region | `ap-southeast-1` |
| AWS service | **Simple Queue Service (SQS)** |
| AWS subdomain | Leave it empty |
| HTTP method | **POST** |
| Action type | **Use path override** |
| Path override | `111122223333/dva-lab-imports` |
| Execution role | `arn:aws:iam::111122223333:role/dva-lab-gateway-role` |

![The path of an SQS queue is the account number and the queue's name.](images/api-gateway/sqs-integration.webp)

3. Choose **Create method**. The next steps edit this new method.
4. On the **Method request** tab, choose **Edit**. These settings check the client's request before it goes to the queue. Fill them in, and save:

| Field | Value |
| --- | --- |
| Authorization | `check-token` |
| Request validator | **Validate body** |
| Request body: content type | `application/json` |
| Request body: model | `Import` |

5. On the **Integration request** tab, choose **Edit**. These settings decide what API Gateway sends to SQS. For **Request body passthrough**, choose **Never**, so a request that has no matching template is refused.
6. On the same page, open **URL request headers parameters**, and choose **Add request header parameter**. In **Name**, type `Content-Type`. In **Mapped from**, type this value, with its single quotes:

```text
'application/x-www-form-urlencoded'
```

The single quotes tell API Gateway that this is fixed text, and not the name of something in the request.

![SQS expects a form, so API Gateway changes the content type.](images/api-gateway/sqs-header.webp)

7. Still on the same page, open **Mapping templates**. Type `application/json` as the content type, put this in the template body, and save:

```text
Action=SendMessage&MessageBody=$util.urlEncode($input.body)
```

![This one line turns the client's JSON into an SQS request.](images/api-gateway/sqs-template.webp)

### Step 8.4: Decide the answer

1. On the **Method response** tab, create a response with the status **202**.
2. On the **Integration response** tab, delete the default response, and create a new one. For the HTTP status regex, type `2\d{2}`, and choose the method response status **202**.

![Only a 2xx answer from SQS becomes a 202.](images/api-gateway/integration-response.webp)

3. Edit the new response. Add a mapping template for `application/json`, and save:

```json
{"status": "accepted", "importId": "$context.requestId"}
```

4. Deploy the API to `dev`.

### Step 8.5: Create the importer

1. In IAM, create a role for Lambda with `AWSLambdaSQSQueueExecutionRole`. Name it `dva-lab-importer-role`. Add this inline policy with your account number, and name it `save-notes`:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "dynamodb:PutItem",
      "Resource": "arn:aws:dynamodb:ap-southeast-1:111122223333:table/dva-lab-notes"
    }
  ]
}
```

2. In Lambda, create the function `dva-lab-importer` with the same runtime and ARM64. Turn on **Custom execution role**, and choose `dva-lab-importer-role`.
3. Replace its code with this, and choose **Deploy**:

::: python
The file is `lambda_function.py`:

```python
import json
import os

import boto3

table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])


def lambda_handler(event, context):
    for record in event["Records"]:
        for number, note in enumerate(json.loads(record["body"])["notes"]):
            note_id = f"{record['messageId']}-{number}"
            table.put_item(Item={"id": note_id, "title": note["title"], "content": note.get("content", "")})
            print("imported", note_id)
```
:::

::: node
The file is `index.mjs`:

```javascript
import { DynamoDBClient } from "@aws-sdk/client-dynamodb";
import { DynamoDBDocumentClient, PutCommand } from "@aws-sdk/lib-dynamodb";

const client = DynamoDBDocumentClient.from(new DynamoDBClient({}));

export const handler = async (event) => {
  for (const { messageId, body } of event.Records) {
    for (const [number, { title, content = "" }] of JSON.parse(body).notes.entries()) {
      const id = `${messageId}-${number}`;
      await client.send(new PutCommand({
        TableName: process.env.TABLE_NAME,
        Item: { id, title, content },
      }));
      console.log("imported", id);
    }
  }
};
```
:::

4. Add the environment variable `TABLE_NAME` with the value `dva-lab-notes`, and set the timeout to 10 seconds.
5. Choose **Add trigger**, then **SQS**. Select `dva-lab-imports`, set the batch size to 1, and add it. The function gets one import at a time, so one bad import can't hold up another.

SQS can deliver a message more than once. Each note's ID comes from the message ID and its position, so a repeat writes the same notes again and creates no duplicates.

### Step 8.6: Send an import

Send an import with two notes:

```bash
call "$API/dev/imports" -d '{"notes": [{"title": "Imported one"}, {"title": "Imported two"}]}'
```

Send an empty import:

```bash
call "$API/dev/imports" -d '{"notes": []}'
```

Send plain text instead of JSON:

```bash
curl -i -H "Authorization: Bearer $TOKEN" -H "Content-Type: text/plain" "$API/dev/imports" -d 'hello'
```

You should see **202** at once, then **400** for the empty import, then **415**. In DynamoDB, open **Explore items**, and choose `dva-lab-notes`. Both notes arrive a few seconds later.

![Imported one and Imported two are in the table. No function took part in accepting them.](images/api-gateway/imported-notes.webp)

- [ ] The client got 202, and the notes arrived afterwards
- [ ] You can explain why this route has no function

> **Exam link:** for work that takes longer than the integration timeout, don't raise the Lambda timeout. Return 202, and process the job through SQS or Step Functions.

## Level 9: Call it from a web page

**Goal:** cause a CORS error, and fix all of it.

### What CORS is

A browser lets a page call its own site freely. A call to a **different origin** (another domain, port or protocol) needs that server's permission, given through CORS headers. Tools such as `curl` don't check, which is why an API can work in the terminal and fail in a page.

Before many calls, the browser first sends a **preflight** request with the method `OPTIONS`. It asks which methods and headers are allowed. It never carries the token, so it must have **no authorisation**.

With a REST API and a proxy integration, three parties must send the header:

| The answer | Who adds `Access-Control-Allow-Origin` |
| --- | --- |
| The preflight | An `OPTIONS` method, usually a mock |
| A normal answer | Your function |
| An error from API Gateway itself, such as 401 or 429 | A gateway response |

Miss the last one, and the page sees a CORS error where the real problem is an expired token.

### Step 9.1: Make a small page

Save this as `page.html` in a new, empty folder:

```html
<!DOCTYPE html>
<html lang="en">
<meta charset="utf-8">
<title>Notes</title>
<h1>Add a note</h1>
<form>
  <p><label>Stage address <input name="url" size="70" required></label></p>
  <p><label>Token <input name="token" type="password" required></label></p>
  <p><label>API key <input name="key" type="password" required></label></p>
  <p><label>Title <input name="title"></label></p>
  <button>Save</button>
</form>
<pre></pre>
<script>
  const form = document.querySelector("form");
  const result = document.querySelector("pre");
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const { url, token, key, title } = Object.fromEntries(new FormData(form));
    try {
      const response = await fetch(`${url}/notes`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
          "x-api-key": key,
        },
        body: JSON.stringify({ title }),
      });
      result.textContent = `${response.status} ${await response.text()}`;
    } catch (error) {
      result.textContent = `The browser blocked the call: ${error.message}`;
    }
  });
</script>
</html>
```

The page never stores the token, and you should never write one into a page's code: every visitor could read it.

Open a **second terminal** in that folder, and start any small web server on port 8000. For example, `python3 -m http.server 8000 --bind 127.0.0.1`, or `npx http-server -p 8000 -a 127.0.0.1`. Then open `http://localhost:8000/page.html`.

Paste in your `dev` stage's address and the API key. For the token, run `echo "$TOKEN"` in the first terminal. Type a title, and press **Save**. The page says that the browser blocked the call, and the developer tools (F12) mention CORS.

### Step 9.2: Turn on CORS

1. In **Resources**, select `/notes`, and choose **Enable CORS**.
2. Tick all three gateway responses, and tick **POST**. Fill in the headers and the origin, and save:

| Field | Value |
| --- | --- |
| Access-Control-Allow-Headers | `Content-Type,Authorization,X-Api-Key` |
| Access-Control-Allow-Origin | `http://localhost:8000` |

![One form makes the OPTIONS method and adds the header to API Gateway's own errors.](images/api-gateway/cors.webp)

3. Do the same for `/{id}`, and tick **GET** and **PUT**.
4. Deploy the API to `dev`, and send a preflight yourself:

```bash
curl -i -X OPTIONS "$API/dev/notes" \
  -H "Origin: http://localhost:8000" \
  -H "Access-Control-Request-Method: POST"
```

It returns 200 with three `access-control-allow` headers. Before this step it returned 403, because there was no `OPTIONS` method.

Press **Save** in the page again. It is still blocked, but look at the table: the note **was** saved. The call ran, but the answer had no CORS header, so the browser hid it from the page.

### Step 9.3: Add the header in the function

With a proxy integration, the console can't add the header to normal answers. The code from Level 3 adds it when `ALLOWED_ORIGIN` is set.

1. In Lambda, open `dva-lab-notes`. Add the environment variable `ALLOWED_ORIGIN` with the value `http://localhost:8000`.
2. Press **Save** in the page once more, then try it with an empty title. You see 201, then a readable 400.
3. Check that a refusal has the header too:

```bash
curl -i "$API/dev/notes/$ID"
```

The 401 now carries `access-control-allow-origin`. Stop the web server with Ctrl+C.

- [ ] The page can save a note
- [ ] The page can also read an error message

> **Exam link:** "works in curl, fails in the browser" means CORS. With a REST API and a proxy integration, the **function** returns the header on real answers. With an HTTP API, API Gateway adds it from one setting.

## Level 10: Watch it work

**Goal:** find out which requests fail, and whether the API or the backend is slow.

### Logs, metrics and caching

| Tool | What it tells you |
| --- | --- |
| Access log | One line for each request, with the fields you choose |
| Execution log | Every step inside API Gateway, for finding faults |
| `Latency` metric | The time from receiving the request to answering it |
| `IntegrationLatency` metric | The part spent waiting for the backend |
| `4XXError` and `5XXError` metrics | Mistakes by callers, and faults on your side |
| X-Ray | A map of one request through each service |

If both latencies are high, look at the function. If only `Latency` is high, look at API Gateway, such as a slow authoriser.

**Caching.** A REST API stage can keep answers, and return them without calling the backend. By default it caches only `GET` methods, for 300 seconds. The most is 3,600 seconds, and 0 turns it off. If the answer depends on a header or a query string, add it to the **cache key**, or one user may see another's answer. The cache is charged by the hour, so this lab doesn't turn it on.

### Step 10.1: Let API Gateway write logs

One role serves every API in a Region.

1. In API Gateway's main menu, choose **Settings**, and look at the CloudWatch log role. **If there is already a role, leave it alone**, and skip the next step.
2. Edit the logging settings, type `arn:aws:iam::111122223333:role/dva-lab-gateway-role`, and save.

![This setting is for the whole account in this Region, not for one API.](images/api-gateway/log-role.webp)

### Step 10.2: Turn on access logs

1. In CloudWatch, create a log group called `dva-lab-api-access`, with a retention of 7 days.
2. In the API's **Stages**, select `dev`. Find **Logs and tracing**, and choose **Edit**.
3. For CloudWatch logs, choose **Errors only**. Turn on **Access logging**, and type this destination with your account number:

```text
arn:aws:logs:ap-southeast-1:111122223333:log-group:dva-lab-api-access
```

4. Paste this log format on one line, and save:

```json
{"requestId":"$context.requestId","route":"$context.httpMethod $context.resourcePath","status":"$context.status","total":"$context.responseLatency","backend":"$context.integrationLatency","error":"$context.error.message"}
```

![Each request will write one line of JSON to the log group.](images/api-gateway/access-log.webp)

Leave **X-Ray tracing** off here, because the console would create another IAM role for it. Never log the `Authorization` header or whole request bodies, which can contain secrets and personal data.

### Step 10.3: Ask the logs a question

Wait a minute, then make some traffic:

```bash
for i in 1 2 3; do call "$API/dev/notes/$ID"; done
```

Save a note:

```bash
call "$API/dev/notes" -d '{"title": "For the log"}'
```

Ask for a note that doesn't exist:

```bash
call "$API/dev/notes/no-such-note"
```

Call without a token:

```bash
curl -i "$API/dev/notes/$ID"
```

In CloudWatch, open **Logs Insights**, select `dva-lab-api-access`, and run this:

```sql
filter ispresent(route)
| stats count() as requests, avg(`total`) as totalMs, avg(backend) as backendMs by route, status
```

`total` is a reserved word in this query language, so it needs backticks. Without them, the average is empty.

![Four groups. The 401 has no backend time, because API Gateway answered it alone.](images/api-gateway/log-query.webp)

### Step 10.4: Raise an alarm

1. In CloudWatch, open **Alarms**, and create an alarm. Choose the metric **ApiGateway**, **By Stage**, then `5XXError` for `dva-lab-notes` and the stage `dev`.
2. Set the statistic to **Sum** and the period to 1 minute. Alarm when it is **Greater/Equal** to 1.

![One fault in one minute is enough. A real system would allow a few.](images/api-gateway/alarm-condition.webp)

3. Remove the notification, name the alarm `dva-lab-api-errors`, and create it.
4. Cause a fault on purpose. In Lambda, open `dva-lab-notes`, and choose **Throttle**, then **Confirm**.

![Throttle sets the function's reserved concurrency to 0, so every call fails.](images/api-gateway/throttle.webp)

5. Call the API three times:

```bash
for i in 1 2 3; do call "$API/dev/notes/$ID"; done
```

Each call returns 500. Wait a minute or two, and refresh the alarm.

![The alarm is on. It watches faults on your side, not mistakes by callers.](images/api-gateway/alarm-on.webp)

6. **Undo the throttle.** In the function's **Configuration**, open **Concurrency**, choose **Edit**, then **Use unreserved account concurrency**, and save. Check that the API answers 200 again.

Alarms on 4xx errors are noisy, because callers cause them. A real alarm would also notify someone through an SNS topic.

- [ ] Your query separated successful calls, missing notes and missing tokens
- [ ] The alarm went off, and you undid the throttle

> **Exam link:** compare the `Latency` and `IntegrationLatency` metrics to decide whether API Gateway or the backend is slow.

## Level 11: The same function behind an HTTP API

**Goal:** build the simpler, cheaper kind of API, and know when to choose it.

### REST API or HTTP API

| You need | REST API | HTTP API |
| --- | --- | --- |
| The lowest price for a simple proxy | No | Yes |
| Automatic deployment | No | Yes |
| Lambda, IAM and JWT authorisers | Yes | Yes |
| API keys, usage plans and per-client limits | Yes | No |
| Request validation and body mapping templates | Yes | No |
| Caching, canary releases and custom gateway responses | Yes | No |
| Resource policies, AWS WAF and private endpoints | Yes | No |

- In an HTTP API, a **route** joins the method and path in one step, and CORS is one setting.
- The event has two formats. `1.0` has the same shape as a REST API's, so your function works unchanged. New projects usually choose `2.0`, which is simpler but names things differently, such as `requestContext.http.method`.
- For two-way messages, such as chat or a live dashboard, there is a third kind: the **WebSocket API**.

### Step 11.1: Create an empty API

HTTP APIs have **no resource policy**, so your address check doesn't exist here. To be safe, protect the route **before** you connect the function.

1. In API Gateway, create an API, and choose **Build** under **HTTP API**. Name it `dva-lab-http`. Don't add an integration or a route. Keep the stage `$default` with automatic deployment, and create it.
2. Choose **Routes**, then **Create**. Choose **GET**, and type `/notes/{id}`.
3. Choose **Authorization**, select the route, and attach **IAM (built-in)**.

![The route needs an AWS signature before it leads anywhere.](images/api-gateway/http-iam.webp)

### Step 11.2: Connect the function

1. Choose **Integrations**, select the route, and create and attach an integration. Choose **Lambda function**, and type the function's ARN with `:dev` at the end:

```text
arn:aws:lambda:ap-southeast-1:111122223333:function:dva-lab-notes:dev
```

2. Open **Advanced settings**, and change the payload format version to **1.0**. The default is 2.0, which this function doesn't understand. Keep the setting that gives API Gateway permission to invoke the function, and create it.

![The same function and alias, with the older event format.](images/api-gateway/http-integration.webp)

![The route now has both an authoriser and an integration.](images/api-gateway/http-route.webp)

3. Copy the API's address from its main page, and save it. This prints nothing:

```bash
HTTP=https://YOUR-HTTP-API-ID.execute-api.ap-southeast-1.amazonaws.com
```

Now call it. There is no stage name in the address, and you didn't have to deploy.

```bash
curl -i "$HTTP/notes/$ID"
```

Call a route that doesn't exist:

```bash
curl -i "$HTTP/nothing"
```

You should see **403** and `Forbidden`, then **404** and `Not Found`. An HTTP API says 404 for an unknown route, which is clearer than a REST API's 403. To get the note itself, send a signed request, as in Step 11.2 of the [CLI version](api-gateway.html). That signed call wasn't run for this console lab.

- [ ] The route refuses a request with no signature
- [ ] You can name three features that only a REST API has

> **Exam link:** "lowest cost, simple proxy to Lambda" points to an HTTP API. If the question names a feature that only the REST column has, choose a REST API.

## Level 12: Rebuild it from a template

**Goal:** describe the API in one file, and let AWS create it.

### APIs in AWS SAM

You can't review clicks, repeat them exactly or undo them all. **AWS SAM** describes a serverless system in a short template, and **AWS CloudFormation** creates it as one **stack**.

| In the SAM template | What you get |
| --- | --- |
| `AWS::Serverless::Api` | A REST API, with a stage and a deployment |
| `AWS::Serverless::HttpApi` | An HTTP API |
| An entry in `Events` | A resource, a method, an integration **and** the Lambda permission |
| `DefaultAuthorizer` | An authoriser on every route, unless a route says otherwise |
| `RequestModel` | A model and a validator |
| `Cors` | The `OPTIONS` methods. The function still adds the header to real answers |

SAM deploys the API each time its definition changes, so you can't forget to. The `/imports` route isn't in this template, because SAM events cover Lambda functions only. To include it, you would write the API as an OpenAPI document in `DefinitionBody`.

### Step 12.1: Prepare the files

Make a folder with two folders inside it:

```bash
mkdir -p ~/dva-api-console/notes ~/dva-api-console/authorizer
cd ~/dva-api-console
```

::: python
Copy the code of `dva-lab-notes` from Step 3.2 into `notes/lambda_function.py`, and the authoriser's code from Step 6.2 into `authorizer/lambda_function.py`. Then make the zip files:

```bash
zip -j notes.zip notes/lambda_function.py
zip -j authorizer.zip authorizer/lambda_function.py
```
:::

::: node
Copy the code of `dva-lab-notes` from Step 3.2 into `notes/index.mjs`, and the authoriser's code from Step 6.2 into `authorizer/index.mjs`. Then make the zip files:

```bash
zip -j notes.zip notes/index.mjs
zip -j authorizer.zip authorizer/index.mjs
```
:::

`-j` leaves the folder names out, because Lambda expects the file at the top of the zip.

Save this as `template.yaml`:

```yaml
AWSTemplateFormatVersion: "2010-09-09"
Transform: AWS::Serverless-2016-10-31
Description: Notes API from the DVA-C03 API Gateway lab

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
  AllowedIp:
    Type: String
  TokenHash:
    Type: String
    NoEcho: true

Globals:
  Function:
    Runtime: !Ref Runtime
    Handler: !Ref Handler
    Architectures:
      - arm64
    MemorySize: 256
    Timeout: 10

Resources:
  NotesApi:
    Type: AWS::Serverless::Api
    Properties:
      StageName: live
      EndpointConfiguration:
        Type: REGIONAL
      Cors:
        AllowOrigin: "'http://localhost:8000'"
        AllowMethods: "'GET,POST,PUT,OPTIONS'"
        AllowHeaders: "'Content-Type,Authorization'"
      Auth:
        DefaultAuthorizer: TokenAuthorizer
        AddDefaultAuthorizerToCorsPreflight: false
        Authorizers:
          TokenAuthorizer:
            FunctionPayloadType: REQUEST
            FunctionArn: !GetAtt AuthorizerFunction.Arn
            Identity:
              Headers:
                - Authorization
        ResourcePolicy:
          CustomStatements:
            - Effect: Allow
              Principal: "*"
              Action: execute-api:Invoke
              Resource: execute-api:/*
            - Effect: Deny
              Principal: "*"
              Action: execute-api:Invoke
              Resource: execute-api:/*
              Condition:
                NotIpAddress:
                  aws:SourceIp: !Ref AllowedIp
      Models:
        Note:
          type: object
          required:
            - title
          properties:
            title:
              type: string
              minLength: 1
              maxLength: 100
            content:
              type: string
              maxLength: 5000
      GatewayResponses:
        DEFAULT_4XX:
          ResponseParameters:
            Headers:
              Access-Control-Allow-Origin: "'http://localhost:8000'"
        DEFAULT_5XX:
          ResponseParameters:
            Headers:
              Access-Control-Allow-Origin: "'http://localhost:8000'"

  NotesTable:
    Type: AWS::Serverless::SimpleTable
    Properties:
      PrimaryKey:
        Name: id
        Type: String

  AuthorizerFunction:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri:
        Bucket: !Ref CodeBucket
        Key: authorizer.zip
      Environment:
        Variables:
          TOKEN_HASH: !Ref TokenHash

  NotesFunction:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri:
        Bucket: !Ref CodeBucket
        Key: notes.zip
      AutoPublishAlias: live
      Environment:
        Variables:
          TABLE_NAME: !Ref NotesTable
          ALLOWED_ORIGIN: http://localhost:8000
      Policies:
        - DynamoDBCrudPolicy:
            TableName: !Ref NotesTable
      Events:
        Create:
          Type: Api
          Properties:
            RestApiId: !Ref NotesApi
            Path: /notes
            Method: POST
            RequestModel:
              Model: Note
              ValidateBody: true
        Read:
          Type: Api
          Properties:
            RestApiId: !Ref NotesApi
            Path: /notes/{id}
            Method: GET
        Replace:
          Type: Api
          Properties:
            RestApiId: !Ref NotesApi
            Path: /notes/{id}
            Method: PUT
            RequestModel:
              Model: Note
              ValidateBody: true
        Delete:
          Type: Api
          Properties:
            RestApiId: !Ref NotesApi
            Path: /notes/{id}
            Method: DELETE
            Auth:
              Authorizer: AWS_IAM
              InvokeRole: NONE

Outputs:
  Url:
    Value: !Sub "https://${NotesApi}.execute-api.${AWS::Region}.amazonaws.com/live"
```

### Step 12.2: Upload them

1. In **S3**, create a bucket in Singapore. Its name must be unique in the world, so use `dva-lab-code-` and some random letters. Keep **Block all public access** on.
2. Upload `notes.zip`, `authorizer.zip` and `template.yaml`.

![The template, and one zip file for each function.](images/api-gateway/bucket-upload.webp)

### Step 12.3: Make a role for CloudFormation

By default, the console may give the stack a role that can do almost anything in your account. Make a narrow one first.

1. In IAM, create a role. Keep **AWS service**, and choose **CloudFormation** as the use case. Add no policy, and name it `dva-lab-cfn-role`.
2. Open it, add this inline policy, and name it `build-the-stack`:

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
      "Sid": "ManageTheApi",
      "Effect": "Allow",
      "Action": "apigateway:*",
      "Resource": [
        "arn:aws:apigateway:ap-southeast-1::/restapis",
        "arn:aws:apigateway:ap-southeast-1::/restapis/*",
        "arn:aws:apigateway:ap-southeast-1::/tags/*"
      ]
    },
    {
      "Sid": "ManageFunctionsAndTable",
      "Effect": "Allow",
      "Action": ["lambda:*", "dynamodb:*"],
      "Resource": [
        "arn:aws:lambda:ap-southeast-1:*:function:dva-lab-api-*",
        "arn:aws:dynamodb:ap-southeast-1:*:table/dva-lab-api-*"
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
      "Resource": "arn:aws:iam::*:role/dva-lab-api-*"
    }
  ]
}
```

![Every statement is limited to names that start with dva-lab, or to this Region's APIs.](images/api-gateway/cfn-policy.webp)

### Step 12.4: Create the stack

1. In **CloudFormation**, choose **Create stack**. If it opens a menu, choose **With new resources**.
2. Keep **Amazon S3 URL**, and type the template's address with your bucket's name. Choose **Next**.

```text
https://YOUR-BUCKET.s3.ap-southeast-1.amazonaws.com/template.yaml
```

![CloudFormation reads the template from your bucket.](images/api-gateway/stack-url.webp)

3. Name the stack `dva-lab-api`, and fill in the parameters. For the hash, run the second command of Step 6.1 again.

::: python
| Parameter | Value |
| --- | --- |
| AllowedIp | Your internet address and `/32` |
| CodeBucket | Your bucket's name |
| Handler | `lambda_function.lambda_handler` |
| Runtime | `python3.13` |
| TokenHash | The hash, not the token |
:::

::: node
| Parameter | Value |
| --- | --- |
| AllowedIp | Your internet address and `/32` |
| CodeBucket | Your bucket's name |
| Handler | `index.handler` |
| Runtime | `nodejs24.x` |
| TokenHash | The hash, not the token |
:::

![Parameters let one template work for both languages. TokenHash is hidden, because the template marks it NoEcho.](images/api-gateway/stack-params.webp)

4. On the next page, find **Permissions**. If it says that the stack gets permission automatically, choose **Customize**, then **Use existing role**. Select `dva-lab-cfn-role`, and save.

![The narrow role, instead of automatic permissions.](images/api-gateway/stack-role.webp)

5. Read the three boxes at the end. They say that the template creates IAM roles and uses a transform. Tick them, and choose **Next**, then **Submit**.

![Never tick these for a template that you haven't read.](images/api-gateway/stack-ack.webp)

6. Open the **Resources** tab, and refresh it until everything is complete. It takes a minute or two.

![Fifteen resources from one file.](images/api-gateway/stack-resources.webp)

> **Just opening the options page** can create an admin role called `CloudFormationRoleManager-ap-southeast-1-stack`, even if you choose your own role. It happened when this lab was tested. The clean-up has a step for it.

### Step 12.5: Call the new API

Copy the address from the stack's **Outputs** tab, and save it. This prints nothing:

```bash
SAM=PASTE-THE-URL-HERE
```

Send a note to the new API:

```bash
call "$SAM/notes" -d '{"title": "From a template"}'
```

Send a note without a title:

```bash
call "$SAM/notes" -d '{}'
```

Call without a token:

```bash
curl -i "$SAM/notes/no-such-note"
```

You should see 201, then 400 from the validator, then 401. One file now describes what took you eleven levels, and you can create the same API in another account in minutes.

- [ ] One stack created the API, its functions and its table
- [ ] You can find the validator, the authoriser and the resource policy in the template

> **Exam link:** `AWS::Serverless::Api` is a REST API, and `AWS::Serverless::HttpApi` is an HTTP API. In a function's events, the matching types are `Api` and `HttpApi`.

## When something goes wrong

| What you see | Likely cause | What to do |
| --- | --- | --- |
| The API or function has disappeared | You are in another Region | Choose Singapore in the Region menu |
| 403 `Missing Authentication Token` | The path or method isn't on that stage, or an IAM route got an unsigned request | Check the address, then deploy the API |
| 403 `Forbidden` | No such stage, or a missing or wrong API key | Check the stage name. A new key can take a few minutes |
| 403 with `explicit deny` | Your internet address changed, or the authoriser refused the token | See the note below this table |
| 401 `Unauthorized` | The `Authorization` header is missing | Use `call`, and check that `TOKEN` isn't empty |
| 400 `Invalid request body` | The body doesn't match the model | Compare it with the model from Step 4.1 |
| 400 that mentions the function's ARN | The stage has no `alias` variable | Add the stage variable from Step 5.3 |
| `Invalid stage variable value` on the Test tab | The Test tab doesn't use a stage | Type `dev` for the stage variable `alias` |
| 429 long after you raised the quota | The new quota takes time | Wait ten minutes |
| 500 before the function runs | API Gateway may not invoke the alias, or the function is throttled | Check Step 5.2, and undo the throttle from Step 10.4 |
| 502 | The function failed or returned the wrong format | Read the function's log. `body` must be text |
| A change has no effect | The REST API wasn't deployed, or was deployed to the other stage | Deploy it, and wait a minute |
| `CloudWatch Logs role ARN must be set` | The account has no logging role | Do Step 10.1, wait, then try again |
| `A role must be selected` in CloudFormation | The box for the role is empty | Select `dva-lab-cfn-role` |

If your internet address changed, open **Resource policy** in the API's menu. Replace the old address with the one from `https://checkip.amazonaws.com`, save, and deploy the API to both stages.

## Clean up

Delete only what this lab created. Read the name in each box before you confirm, because a deletion can't be undone. Work in this order.

1. **Stack:** in CloudFormation, open `dva-lab-api`, and choose **Delete stack**. Wait until it has gone. It needs `dva-lab-cfn-role`, so don't delete that role first.
2. **Log setting:** if you filled in the log role in Step 10.1, open API Gateway's **Settings**, edit the logging settings, clear the box, and save. If a role was there before the lab, leave it.
3. **Usage plan:** open `dva-lab-free`. On **Associated stages**, select `dev`, and choose **Remove from usage plan**. Then delete the plan.
4. **API key:** delete `dva-lab-client`.
5. **APIs:** delete `dva-lab-notes` and `dva-lab-http`. Their stages, authorisers and models go with them.
6. **Trigger and functions:** in Lambda, delete the trigger of `dva-lab-importer`. Then delete `dva-lab-notes`, `dva-lab-authorizer` and `dva-lab-importer`.
7. **Queues:** in SQS, delete `dva-lab-imports` and `dva-lab-imports-dlq`.
8. **Table:** in DynamoDB, delete the table `dva-lab-notes`. You don't need a backup.
9. **Alarm:** in CloudWatch, delete `dva-lab-api-errors`.
10. **Logs:** in CloudWatch, delete the log groups whose names contain `dva-lab`, and the ones that start with `API-Gateway-Execution-Logs_` and your API's ID. If `/aws/apigateway/welcome` was created on the day of your lab, delete it too. API Gateway writes it when you set the log role.
11. **Bucket:** in S3, empty your `dva-lab-code-` bucket, then delete it.
12. **Roles:** in IAM, delete `dva-lab-notes-role`, `dva-lab-authorizer-role`, `dva-lab-importer-role`, `dva-lab-gateway-role` and `dva-lab-cfn-role`. Then look for `CloudFormationRoleManager-ap-southeast-1-stack`. If it was created on the day of your lab, and you have no other stacks in this Region, delete it too.

`AWSServiceRoleForAPIGateway` may also be new. AWS makes it with your first API, and it does no harm. You can keep it.

You can also delete the folder `dva-api-console` and `page.html` from your computer. Close the terminal to forget the token and the key.

- [ ] No `dva-lab` stack, API, key, plan, function, queue, table, alarm, log group, bucket or role is left
- [ ] You checked the billing page a day later

## Flashcards

- You changed a method, and the Test tab works but the URL doesn't. Why? :: The Test tab uses the working copy. The stage needs a deployment.
- Does the Test tab check the authoriser or IAM? :: No. It skips authorisation, so test protection from outside.
- Who adds the Lambda permission when you choose a function in the API Gateway console? :: The console, but not when the function's name contains a stage variable.
- A function's alias gets a 500 from API Gateway, but the function itself works. What is missing? :: The alias's own resource-based policy statement.
- When does API Gateway skip body validation, even with a validator? :: When no model matches the request's content type.
- What returns the 401 when the identity source is missing? :: API Gateway itself. The Lambda authoriser doesn't run.
- What does an authoriser's 5-minute cache mean for its policy? :: The policy must cover every path that the caller may use.
- What does passthrough **Never** return for a content type with no mapping template? :: 415 Unsupported Media Type.
- Why give an integration response a status pattern such as `2\d{2}`? :: So that a failed backend call isn't reported as a success.
- The console's Enable CORS form is saved, but normal answers have no CORS header. Why? :: With a proxy integration, the function must return it.
- Which setting lets API Gateway write to CloudWatch Logs? :: One role for the account in each Region, in API Gateway's settings.
- What does an HTTP API return for an unknown route? :: 404. A REST API returns 403, `Missing Authentication Token`.

## Sources

- [Choosing between REST and HTTP APIs](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-vs-rest.html)
- [Lambda proxy integrations](https://docs.aws.amazon.com/apigateway/latest/developerguide/set-up-lambda-proxy-integrations.html)
- [Mock integrations](https://docs.aws.amazon.com/apigateway/latest/developerguide/how-to-mock-integration.html)
- [Resource policies and authorisation](https://docs.aws.amazon.com/apigateway/latest/developerguide/apigateway-authorization-flow.html)
- [Request validation](https://docs.aws.amazon.com/apigateway/latest/developerguide/api-gateway-method-request-validation.html)
- [Gateway response types](https://docs.aws.amazon.com/apigateway/latest/developerguide/supported-gateway-response-types.html)
- [Stage variables](https://docs.aws.amazon.com/apigateway/latest/developerguide/stage-variables.html)
- [Canary releases](https://docs.aws.amazon.com/apigateway/latest/developerguide/create-canary-deployment.html)
- [Lambda authorisers](https://docs.aws.amazon.com/apigateway/latest/developerguide/apigateway-use-lambda-authorizer.html)
- [JWT authorisers for REST APIs](https://docs.aws.amazon.com/apigateway/latest/developerguide/rest-api-jwt-authorizer.html)
- [Usage plans and API keys](https://docs.aws.amazon.com/apigateway/latest/developerguide/api-gateway-api-usage-plans.html)
- [Mapping template reference](https://docs.aws.amazon.com/apigateway/latest/developerguide/api-gateway-mapping-template-reference.html)
- [CORS for REST APIs](https://docs.aws.amazon.com/apigateway/latest/developerguide/how-to-cors.html)
- [CloudWatch logs for REST APIs](https://docs.aws.amazon.com/apigateway/latest/developerguide/set-up-logging.html)
- [Lambda integrations for HTTP APIs](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-develop-integrations-lambda.html)
- [AWS::Serverless::Api](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/sam-resource-api.html)

## Question 1

**Domain:** Development with AWS Services
**Topic:** Service integrations

A REST API receives small JSON events. Each event must go to an SQS queue without any change to its content. The team wants to run and maintain as little code as possible.

Which solution meets these requirements?

- A. A Lambda proxy integration with a function that calls `SendMessage`
- B. An HTTP integration with the queue's address and an API key
- C. A mock integration with a mapping template that contains the queue's address
- D. An AWS service integration with SQS, using a mapping template and an execution role

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** API Gateway can call SQS directly. The mapping template builds the `SendMessage` request, and the execution role gives permission. A function would work, but it is code to maintain. A mock never calls a backend. SQS checks AWS signatures and permissions, and doesn't accept an API key.

</details>

## Question 2

**Domain:** Security
**Topic:** Resource policies

A REST API uses IAM authorisation. Callers in the same account have IAM policies that allow `execute-api:Invoke`. The API must accept calls only from the office's internet address range, even from callers whose own policy allows them.

What should the developer do?

- A. Create a usage plan that contains the office's address range
- B. Add a resource policy that denies requests from addresses outside the range
- C. Add a resource policy that only allows requests from the range
- D. Turn on CORS, and allow only the office's origin

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** An explicit `Deny` beats every `Allow`, so it stops all callers outside the range. With only an `Allow`, a caller in the same account can still get in through their own IAM policy. Usage plans limit how often clients call, not from where. CORS is a browser rule, and other clients ignore it.

</details>

## Question 3

**Domain:** Testing and Deployment
**Topic:** Canary releases

A team starts a canary on the `prod` stage of a REST API, with 10% of the traffic. Errors rise, but only for the canary's requests. The team wants all traffic back on the current deployment as quickly as possible.

What should they do?

- A. Promote the canary
- B. Deploy the API to the `dev` stage
- C. Delete the canary from the stage
- D. Delete the stage, and create it again

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Without the canary, every request goes to the stage's own deployment, which never changed. Promoting would send all the traffic to the faulty deployment. A deployment to `dev` doesn't affect `prod`. Deleting the stage would stop the whole API.

</details>

## Question 4

**Domain:** Troubleshooting and Optimization
**Topic:** Latency

For a REST API, the `Latency` metric is about 900 ms and `IntegrationLatency` is about 40 ms. The API uses a Lambda authoriser with caching turned off. Clients send many requests with the same token.

Which change will reduce the latency the MOST?

- A. Turn on caching for the authoriser
- B. Give the backend function more memory
- C. Raise the integration timeout
- D. Raise the usage plan's burst limit

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The backend takes only 40 ms, so the time is spent in API Gateway's part, which includes the authoriser. With caching, repeated tokens don't run it again. A faster backend could save 40 ms at most. A longer timeout doesn't make anything faster, and a burst limit affects how many requests are accepted.

</details>

## Question 5

**Domain:** Development with AWS Services
**Topic:** Usage plans

A company sells access to a REST API. Basic customers may make 1,000 requests per day, and premium customers 50,000. Requests over the limit must be refused.

Which TWO steps should the developer take? (Select TWO.)

- A. Create a usage plan for each level, and add each customer's API key to the right plan
- B. Create a stage for each customer, and set a stage variable with the limit
- C. Set the API methods to require an API key
- D. Turn on caching, with a different time to live for each level
- E. Set reserved concurrency on the backend function to the daily limit

<details>
<summary>Answer</summary>

**Answer:** A, C

**Explanation:** A usage plan holds the quota, and the API key joins a customer to a plan. The methods must require a key, or requests without one aren't counted. A stage variable is only a value, and limits nothing. Caching reduces backend calls, not client requests. Reserved concurrency limits how many calls run at once, for all the customers together.

</details>
