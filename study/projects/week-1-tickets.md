# Week 1 project: sell concert tickets without overselling

**Domains:** Development with AWS Services, Troubleshooting and Optimization

A band sells tickets for a small concert. There are only 5 seats, and hundreds of fans press "Buy" in the same second. You build the shop the way most people would at first. Then you watch it lose data, sell seats twice and send the same email again and again. Each time, you add the one AWS feature that solves it.

```flow
Fan: `POST /tickets`
**API Gateway** HTTP API
`buy` function: reserve a seat, save the ticket
**DynamoDB**: seats and tickets | **SQS**: emails to send
`mail` function, with a dead-letter queue
```

> **How to use a project:** every stage has the same four parts. **Build it simply**, **Watch it break**, **Fix it**, **Prove it**. Don't skip the second one. Before you read on, say aloud why it broke and what you would do.

## Objectives

- [ ] Explain why a function can't keep data in its own memory
- [ ] Stop two buyers from getting the last seat, with a conditional write
- [ ] Make a request safe to repeat, with an idempotency key
- [ ] Move slow work behind a queue
- [ ] Keep one bad message from harming the others
- [ ] Replace a Scan with a Query on an index

## Stage 0: Get ready

### What you need

- An AWS account that you use for learning, never one that runs real systems
- An IAM identity that can manage Lambda, API Gateway, DynamoDB, SQS, IAM and CloudWatch Logs. Don't use the root user.
- AWS CLI version 2, `zip`, `curl`, and a terminal running bash or zsh. On Windows, use WSL.

The code is in **Node.js** and runs on AWS, so you don't have to install it, unless a stage says so.

### Step 0.1: Make a folder

```bash
mkdir -p ~/dva-tickets && cd ~/dva-tickets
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

> **Cost:** everything here is charged per request, and the project makes a few thousand. Expect less than US$0.05. Finish with the clean-up.

## Stage 1: The shop forgets what it sold

**Goal:** see why a function's memory is no place for data.

### Build it simply

The fastest way to count seats is a variable.

Save this as `buy.mjs`:

```javascript
let seats = 5;

const reply = (statusCode, body) => ({ statusCode, body: JSON.stringify(body) });

export const handler = async (event) => {
  const { buyer } = JSON.parse(event.body);
  if (seats === 0) return reply(409, { message: "sold out" });
  seats -= 1;
  return reply(201, { buyer, seatsLeft: seats });
};
```

Create the function's role:

```bash
./role.sh buy
```

Create the function:

```bash
./deploy.sh buy
```

Create an HTTP API that sends every request to the function:

```bash
API_ID=$(aws apigatewayv2 create-api --name dva-lab-tickets \
  --protocol-type HTTP --query ApiId --output text)
echo "export API_ID=$API_ID" >> lab.env
echo "export API_URL=https://${API_ID}.execute-api.${AWS_REGION}.amazonaws.com" >> lab.env
source lab.env
```

Connect the function to it:

```bash
INTEGRATION_ID=$(aws apigatewayv2 create-integration --api-id "$API_ID" \
  --integration-type AWS_PROXY --payload-format-version 2.0 \
  --integration-uri "arn:aws:lambda:${AWS_REGION}:${ACCOUNT_ID}:function:dva-lab-buy" \
  --query IntegrationId --output text)
```

Add the route:

```bash
aws apigatewayv2 create-route --api-id "$API_ID" --route-key "POST /tickets" \
  --target "integrations/$INTEGRATION_ID" --query RouteKey
```

Create a stage that deploys every change by itself:

```bash
aws apigatewayv2 create-stage --api-id "$API_ID" \
  --stage-name '$default' --auto-deploy --query StageName
```

Let the API call the function:

```bash
aws lambda add-permission --function-name dva-lab-buy \
  --statement-id allow-api --action lambda:InvokeFunction \
  --principal apigateway.amazonaws.com \
  --source-arn "arn:aws:execute-api:${AWS_REGION}:${ACCOUNT_ID}:${API_ID}/*" --query Statement > /dev/null
```

Save this as `buy.sh`. It buys one ticket. The second value is optional, and you need it in Stage 3:

```bash
#!/bin/bash
curl -s -w ' [%{http_code}, %{time_total}s]\n' -X POST "$API_URL/tickets" \
  -H "Content-Type: application/json" ${2:+-H "Idempotency-Key: $2"} \
  -d "{\"buyer\": \"$1\"}"
```

Allow it to run, and buy a ticket for Ana:

```bash
chmod +x buy.sh
./buy.sh ana
```

Ana gets `"seatsLeft":4`. It works, so it goes live.

### Watch it break

A colleague corrects a spelling mistake and deploys the function again:

```bash
./deploy.sh buy
```

Ben buys a ticket:

```bash
./buy.sh ben
```

Ben also sees `"seatsLeft":4`. Ana's ticket is forgotten.

Save this as `rush.sh`. Many fans buy at the same time, and it counts the answers by status code:

```bash
#!/bin/bash
seq "$1" | xargs -P 20 -I{} curl -s -o /dev/null -w '%{http_code}\n' \
  -X POST "$API_URL/tickets" -H "Content-Type: application/json" \
  -d '{"buyer": "fan-{}"}' | sort | uniq -c
```

Let 20 fans in:

```bash
chmod +x rush.sh
./rush.sh 20
```

More than 5 of them get `201`. (A new AWS account may run only 10 functions at once. Then a few answers are `503`, which doesn't change the lesson.) Each copy of your function (an **execution environment**) has its **own** `seats` variable. Lambda starts more copies when it is busy, and throws them away when it likes.

### Fix it: keep the data in DynamoDB

One table holds the concert and its tickets. They share the partition key, so one Query can read them together:

```bash
aws dynamodb create-table --table-name dva-lab-tickets \
  --attribute-definitions AttributeName=pk,AttributeType=S AttributeName=sk,AttributeType=S \
  --key-schema AttributeName=pk,KeyType=HASH AttributeName=sk,KeyType=RANGE \
  --billing-mode PAY_PER_REQUEST --query TableDescription.TableStatus
```

Wait until it is ready:

```bash
aws dynamodb wait table-exists --table-name dva-lab-tickets
```

Save this as `reset.sh`. It empties the table, and puts 5 seats on sale again:

```bash
#!/bin/bash
aws dynamodb scan --table-name dva-lab-tickets --output text \
  --query "Items[].[pk.S, sk.S]" | while read -r pk sk; do
  [ -z "$sk" ] || aws dynamodb delete-item --table-name dva-lab-tickets \
    --key "{\"pk\": {\"S\": \"$pk\"}, \"sk\": {\"S\": \"$sk\"}}"
done
aws dynamodb put-item --table-name dva-lab-tickets \
  --item '{"pk": {"S": "CONCERT#rock"}, "sk": {"S": "INFO"}, "seats": {"N": "5"}}'
```

Save this as `count.sh`. It compares the seats left with the tickets that exist:

```bash
#!/bin/bash
aws dynamodb get-item --table-name dva-lab-tickets --consistent-read \
  --key '{"pk": {"S": "CONCERT#rock"}, "sk": {"S": "INFO"}}' \
  --query "{seatsLeft: Item.seats.N}" --output text | sed 's/^/seats left:   /'
aws dynamodb query --table-name dva-lab-tickets --consistent-read --select COUNT \
  --key-condition-expression "pk = :pk AND begins_with(sk, :sk)" \
  --expression-attribute-values '{":pk": {"S": "CONCERT#rock"}, ":sk": {"S": "TICKET#"}}' \
  --query Count --output text | sed 's/^/tickets sold: /'
```

Put the seats on sale:

```bash
chmod +x reset.sh count.sh
./reset.sh
```

Save this as `buy.mjs`. It reads the seats, charges the card, and saves the new number:

```javascript
import { randomUUID } from "node:crypto";
import { setTimeout as wait } from "node:timers/promises";
import { DynamoDBClient } from "@aws-sdk/client-dynamodb";
import { DynamoDBDocumentClient, GetCommand, PutCommand } from "@aws-sdk/lib-dynamodb";

const db = DynamoDBDocumentClient.from(new DynamoDBClient({}));
const TableName = process.env.TABLE;
const reply = (statusCode, body) => ({ statusCode, body: JSON.stringify(body) });
const chargeCard = () => wait(300); // stands in for a payment provider

export const handler = async (event) => {
  const { buyer } = JSON.parse(event.body);
  const { Item: concert } = await db.send(new GetCommand({
    TableName, Key: { pk: "CONCERT#rock", sk: "INFO" }, ConsistentRead: true,
  }));
  if (concert.seats === 0) return reply(409, { message: "sold out" });

  await chargeCard();
  const ticketId = randomUUID();
  await db.send(new PutCommand({ TableName, Item: { ...concert, seats: concert.seats - 1 } }));
  await db.send(new PutCommand({ TableName, Item: { pk: "CONCERT#rock", sk: `TICKET#${ticketId}`, buyer } }));
  return reply(201, { ticketId, buyer, seatsLeft: concert.seats - 1 });
};
```

Write the permissions. They allow two actions on one table, and nothing else:

```bash
cat > buy-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["dynamodb:GetItem", "dynamodb:PutItem"],
      "Resource": "arn:aws:dynamodb:${AWS_REGION}:${ACCOUNT_ID}:table/dva-lab-tickets"
    }
  ]
}
EOF
```

Give them to the role:

```bash
./role.sh buy
```

Deploy the new code:

```bash
./deploy.sh buy TABLE=dva-lab-tickets
```

### Prove it

Ana buys a ticket:

```bash
./buy.sh ana
```

Deploy again, as your colleague did:

```bash
./deploy.sh buy
```

Ben buys a ticket:

```bash
./buy.sh ben
```

Ben now sees `"seatsLeft":3`. The data survives every deployment.

- [ ] You can say when Lambda creates a new execution environment
- [ ] The seats are still right after a deployment

> **For the exam:** "stateless function" means that nothing in memory or in `/tmp` may be **needed** later. Keeping a database client outside the handler is fine, because losing it costs only time.

## Stage 2: Twenty people, five seats

**Goal:** stop two requests from selling the same seat.

### Watch it break

The data is safe now, so the tickets go on sale for real. Reset the seats:

```bash
./reset.sh
```

Let 20 fans in at once:

```bash
./rush.sh 20
```

Compare the seats with the tickets:

```bash
./count.sh
```

Far more than 5 tickets were sold, and the two numbers don't even add up to 5.

This is a **race condition**. Twenty functions read "5 seats" at the same time. All of them decide that there is a seat, and all write "4". `ConsistentRead` doesn't help: the value was right when it was read, and old 300 milliseconds later.

### Fix it: a conditional write

Don't read, decide and write in three steps. Let DynamoDB do it in **one**: "take a seat away, but only if there is one left". DynamoDB changes an item for one request at a time.

Save this as `buy.mjs`:

```javascript
import { randomUUID } from "node:crypto";
import { setTimeout as wait } from "node:timers/promises";
import { DynamoDBClient } from "@aws-sdk/client-dynamodb";
import { DynamoDBDocumentClient, PutCommand, UpdateCommand } from "@aws-sdk/lib-dynamodb";

const db = DynamoDBDocumentClient.from(new DynamoDBClient({}));
const TableName = process.env.TABLE;
const reply = (statusCode, body) => ({ statusCode, body: JSON.stringify(body) });
const chargeCard = () => wait(300); // stands in for a payment provider

export const handler = async (event) => {
  const { buyer } = JSON.parse(event.body);
  let seatsLeft;
  try {
    const { Attributes } = await db.send(new UpdateCommand({
      TableName,
      Key: { pk: "CONCERT#rock", sk: "INFO" },
      UpdateExpression: "SET seats = seats - :one",
      ConditionExpression: "seats >= :one",
      ExpressionAttributeValues: { ":one": 1 },
      ReturnValues: "UPDATED_NEW",
    }));
    seatsLeft = Attributes.seats;
  } catch (error) {
    if (error.name !== "ConditionalCheckFailedException") throw error;
    return reply(409, { message: "sold out" });
  }

  await chargeCard();
  const ticketId = randomUUID();
  await db.send(new PutCommand({ TableName, Item: { pk: "CONCERT#rock", sk: `TICKET#${ticketId}`, buyer } }));
  return reply(201, { ticketId, buyer, seatsLeft });
};
```

Allow `UpdateItem` in place of `GetItem`:

```bash
perl -pi -e 's/dynamodb:GetItem/dynamodb:UpdateItem/' buy-policy.json
./role.sh buy
```

Deploy it:

```bash
./deploy.sh buy
```

### Prove it

Reset the seats:

```bash
./reset.sh
```

Let 20 fans in again:

```bash
./rush.sh 20
```

Count:

```bash
./count.sh
```

Exactly 5 answers are `201`, and 15 are `409`. There are 0 seats left and 5 tickets.

- [ ] You can explain why a strongly consistent read didn't prevent the race

> **For the exam:** "prevent overselling", "two users update the same item" or "without locking the table" all lead to a **conditional write**. The error is `ConditionalCheckFailedException`. The SDK doesn't retry it, because the answer would be the same.

## Stage 3: One fan pays twice

**Goal:** make it safe to send the same request again.

### Watch it break

Reset the seats:

```bash
./reset.sh
```

Carla is on a train. She buys a ticket, but the answer never reaches her phone:

```bash
./buy.sh carla > /dev/null
```

Her app does what every good app does, and tries again:

```bash
./buy.sh carla
```

Count:

```bash
./count.sh
```

Carla has 2 tickets and was charged twice. The server can't know that the second request is the first one again. It could also be a second ticket for a friend.

### Fix it: an idempotency key in a transaction

Only the **client** knows that it is the same purchase. So the app creates a random key once per purchase, and sends the same key with every attempt. The server uses it as the ticket's ID.

Taking the seat and saving the ticket must also succeed **together**. Otherwise a crash between them loses a seat. That is a **transaction**.

Save this as `buy.mjs`:

```javascript
import { setTimeout as wait } from "node:timers/promises";
import { DynamoDBClient } from "@aws-sdk/client-dynamodb";
import { DynamoDBDocumentClient, GetCommand, TransactWriteCommand } from "@aws-sdk/lib-dynamodb";

const db = DynamoDBDocumentClient.from(new DynamoDBClient({}));
const TableName = process.env.TABLE;
const reply = (statusCode, body) => ({ statusCode, body: JSON.stringify(body) });

const takeSeat = async (ticket) => {
  for (let attempt = 1; ; attempt += 1) {
    try {
      await db.send(new TransactWriteCommand({
        TransactItems: [
          { Put: { TableName, Item: ticket, ConditionExpression: "attribute_not_exists(pk)" } },
          { Update: {
            TableName,
            Key: { pk: "CONCERT#rock", sk: "INFO" },
            UpdateExpression: "SET seats = seats - :one",
            ConditionExpression: "seats >= :one",
            ExpressionAttributeValues: { ":one": 1 },
          } },
        ],
      }));
      return "sold";
    } catch (error) {
      if (error.name !== "TransactionCanceledException") throw error;
      const [onTicket, onSeats] = error.CancellationReasons.map(({ Code }) => Code);
      if (onTicket === "ConditionalCheckFailed") return "repeated";
      if (onSeats === "ConditionalCheckFailed") return "sold out";
      if (attempt === 8) throw error;
      await wait(Math.random() * 50 * 2 ** attempt); // another buyer was in the way: back off, then try again
    }
  }
};

export const handler = async (event) => {
  const { buyer } = JSON.parse(event.body);
  const ticketId = event.headers["idempotency-key"];
  if (!ticketId) return reply(400, { message: "send an Idempotency-Key header" });

  const ticket = { pk: "CONCERT#rock", sk: `TICKET#${ticketId}`, buyer, ticketId };
  const result = await takeSeat(ticket);
  if (result === "sold out") return reply(409, { message: "sold out" });
  if (result === "sold") return reply(201, { ticketId, buyer });

  const { Item: first } = await db.send(new GetCommand({
    TableName, Key: { pk: ticket.pk, sk: ticket.sk }, ConsistentRead: true,
  }));
  return reply(200, { ticketId, buyer: first.buyer, repeated: true });
};
```

- **`attribute_not_exists(pk)`** on the ticket says "only if this purchase is new".
- **`CancellationReasons`** lists the reason for each part, in the same order. That is how the code tells "sold out" from "already bought".
- **`TransactionConflict`** is the third reason: another request was changing the same seats at that moment. It is temporary, so the code waits a random, growing time and tries again.

Write the new permissions. A transaction needs the permission of each part:

```bash
cat > buy-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["dynamodb:GetItem", "dynamodb:PutItem", "dynamodb:UpdateItem"],
      "Resource": "arn:aws:dynamodb:${AWS_REGION}:${ACCOUNT_ID}:table/dva-lab-tickets"
    }
  ]
}
EOF
./role.sh buy
```

Deploy it:

```bash
./deploy.sh buy
```

Real apps send the key too, so correct `rush.sh`:

```bash
perl -pi -e 's/-d .\{"buyer"/-H "Idempotency-Key: rush-{}" -d \x27{"buyer"/' rush.sh
```

### Prove it

Reset the seats:

```bash
./reset.sh
```

Carla buys with a key:

```bash
./buy.sh carla order-77
```

Her app sends the same request again:

```bash
./buy.sh carla order-77
```

The first answer is `201`, and the second is `200` with `"repeated":true` and the same ticket. Now the rush, with 4 seats left:

```bash
./rush.sh 20
```

Count:

```bash
./count.sh
```

Still exactly 5 tickets.

- [ ] You can say who creates the idempotency key, and when

> **For the exam:** **idempotent** means that doing it twice has the same result as doing it once. Every retry needs it: clients, SDKs, SQS, asynchronous Lambda calls and EventBridge can all deliver the same thing again.

## Stage 4: The email makes everybody wait

**Goal:** answer the fan first, and do the slow work later.

### Build it simply

Every buyer should get an email. The simple way is to send it before answering. The email provider needs 3 seconds, and sometimes it is down.

Add it to `buy.mjs`:

```bash
cat >> buy.mjs <<'EOF'

const sendMail = async () => {
  await wait(3000); // stands in for an email provider
  if (process.env.MAIL === "down") throw new Error("the email provider doesn't answer");
};
EOF
perl -pi -e 's/^  if \(result === "sold"\) return/  if (result === "sold") await sendMail();\n$&/' buy.mjs
```

Deploy it:

```bash
./deploy.sh buy TABLE=dva-lab-tickets
```

### Watch it break

Reset the seats, and buy a ticket:

```bash
./reset.sh
./buy.sh dina order-80
```

Look at the time: more than 3 seconds. Now the email provider has a problem:

```bash
./deploy.sh buy TABLE=dva-lab-tickets,MAIL=down
```

Emil buys a ticket:

```bash
./buy.sh emil order-81
```

Count:

```bash
./count.sh
```

Emil sees **500**, "Internal Server Error", but there is a ticket for him. A problem with an **email** has stopped the **sale**, and told the customer something wrong.

### Fix it: put a queue in between

The sale needs only one thing now: a promise that the email **will** be sent. Writing a message to SQS takes a few milliseconds.

Create the queue, and keep its address:

```bash
MAIL_URL=$(aws sqs create-queue --queue-name dva-lab-mail --query QueueUrl --output text)
echo "export MAIL_URL=$MAIL_URL" >> lab.env
source lab.env
```

Remove the slow email from the sale:

```bash
perl -0pi -e 's/\nconst sendMail = .*//s; s/await sendMail\(\)/await queueMail(ticket)/' buy.mjs
```

Send a message instead:

```bash
cat >> buy.mjs <<'EOF'

const sqs = new SQSClient({});
const queueMail = ({ ticketId, buyer }) => sqs.send(new SendMessageCommand({
  QueueUrl: process.env.MAIL_URL,
  MessageBody: JSON.stringify({ ticketId, email: `${buyer}@example.com` }),
}));
EOF
perl -0pi -e 's/^/import { SQSClient, SendMessageCommand } from "\@aws-sdk\/client-sqs";\n/' buy.mjs
```

Save this as `mail.mjs`, the function that reads the queue:

```javascript
import { setTimeout as wait } from "node:timers/promises";

const sendMail = async ({ ticketId, email }) => {
  if (!email?.includes("@")) throw new Error(`"${email}" is not an email address`);
  await wait(500); // stands in for an email provider
  console.log(`mail sent to ${email} for ${ticketId}`);
};

export const handler = async ({ Records }) => {
  for (const { body } of Records) await sendMail(JSON.parse(body));
};
```

Allow `buy` to send to the queue:

```bash
cat > buy-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["dynamodb:GetItem", "dynamodb:PutItem", "dynamodb:UpdateItem"],
      "Resource": "arn:aws:dynamodb:${AWS_REGION}:${ACCOUNT_ID}:table/dva-lab-tickets"
    },
    {
      "Effect": "Allow",
      "Action": "sqs:SendMessage",
      "Resource": "arn:aws:sqs:${AWS_REGION}:${ACCOUNT_ID}:dva-lab-mail"
    }
  ]
}
EOF
./role.sh buy
```

Allow `mail` to read it. Lambda reads the queue for you, with the function's role:

```bash
cat > mail-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["sqs:ReceiveMessage", "sqs:DeleteMessage", "sqs:GetQueueAttributes"],
      "Resource": "arn:aws:sqs:${AWS_REGION}:${ACCOUNT_ID}:dva-lab-mail"
    }
  ]
}
EOF
./role.sh mail
```

Deploy the sale:

```bash
./deploy.sh buy "TABLE=dva-lab-tickets,MAIL_URL=$MAIL_URL"
```

Deploy the mail function:

```bash
./deploy.sh mail
```

Connect the queue to it, and keep the connection's ID:

```bash
MAPPING_ID=$(aws lambda create-event-source-mapping --function-name dva-lab-mail \
  --event-source-arn "arn:aws:sqs:${AWS_REGION}:${ACCOUNT_ID}:dva-lab-mail" \
  --batch-size 10 --query UUID --output text)
echo "export MAPPING_ID=$MAPPING_ID" >> lab.env
```

### Prove it

Buy a ticket:

```bash
./buy.sh farah order-82
```

Wait half a minute, then read the mail function's log:

```bash
sleep 30
aws logs tail /aws/lambda/dva-lab-mail --since 5m --format short | grep "mail sent"
```

The fan gets an answer in well under a second, and the email follows. If the provider is down, the messages wait in the queue for up to 4 days by default.

> **Still a limit:** if `buy` crashes after the transaction and before the message, the ticket has no email. Systems that can't accept this read the new tickets from **DynamoDB Streams** instead: then saving the ticket **is** the message. The DynamoDB lab shows how.

- [ ] You can name the work that must finish before the answer, and the work that may wait

> **For the exam:** "slow third party", "must not lose requests" and "spikes" lead to SQS between the two parts. This is called **decoupling**.

## Stage 5: One bad address, a hundred emails

**Goal:** stop one broken message from repeating the good ones.

### Watch it break

An old client sends a message without a real email address.

Save this as `batch.json`:

```json
[
  { "Id": "a", "MessageBody": "{\"ticketId\": \"t-1\", \"email\": \"gita@example.com\"}" },
  { "Id": "b", "MessageBody": "{\"ticketId\": \"t-2\", \"email\": \"no address\"}" },
  { "Id": "c", "MessageBody": "{\"ticketId\": \"t-3\", \"email\": \"hugo@example.com\"}" }
]
```

Shorten the time before a retry from 30 to 20 seconds, so that you don't wait long:

```bash
aws sqs set-queue-attributes --queue-url "$MAIL_URL" --attributes VisibilityTimeout=20
```

Send the three messages together:

```bash
aws sqs send-message-batch --queue-url "$MAIL_URL" --entries file://batch.json \
  --query "length(Successful)"
```

Wait 90 seconds, then count the emails for each person:

```bash
sleep 90
aws logs tail /aws/lambda/dva-lab-mail --since 3m --format short \
  | grep -oE "sent to (gita|hugo)[^ ]*" | sort | uniq -c
```

Gita may get the same email several times, and Hugo may wait. The message in the middle throws an error, so Lambda puts the **whole batch** back, including Gita's finished one. The bad message itself comes back until it expires after 4 days. It is called a **poison message**.

The exact numbers vary, because Lambda sometimes puts the messages in different batches.

### Fix it: report the failures, and park them

Two features belong together. With **partial batch responses**, the function names only the messages that failed. A **dead-letter queue** takes them away after a few attempts.

Save this as `mail.mjs`:

```javascript
import { setTimeout as wait } from "node:timers/promises";

const sendMail = async ({ ticketId, email }) => {
  if (!email?.includes("@")) throw new Error(`"${email}" is not an email address`);
  await wait(500); // stands in for an email provider
  console.log(`mail sent to ${email} for ${ticketId}`);
};

export const handler = async ({ Records }) => {
  const results = await Promise.allSettled(Records.map(async ({ body }) => sendMail(JSON.parse(body))));
  const batchItemFailures = [];
  results.forEach(({ status, reason }, i) => {
    if (status === "fulfilled") return;
    console.error(`failed ${Records[i].messageId}: ${reason.message}`);
    batchItemFailures.push({ itemIdentifier: Records[i].messageId });
  });
  return { batchItemFailures };
};
```

Create the dead-letter queue. It keeps messages for 14 days, the maximum, so that somebody can look at them:

```bash
DLQ_URL=$(aws sqs create-queue --queue-name dva-lab-mail-dlq \
  --attributes MessageRetentionPeriod=1209600 --query QueueUrl --output text)
echo "export DLQ_URL=$DLQ_URL" >> lab.env
```

Tell the mail queue to use it after 2 attempts:

```bash
cat > redrive.json <<EOF
{
  "VisibilityTimeout": "60",
  "RedrivePolicy": "{\"deadLetterTargetArn\": \"arn:aws:sqs:${AWS_REGION}:${ACCOUNT_ID}:dva-lab-mail-dlq\", \"maxReceiveCount\": \"2\"}"
}
EOF
aws sqs set-queue-attributes --queue-url "$MAIL_URL" --attributes file://redrive.json
```

Deploy the new code:

```bash
./deploy.sh mail
```

Turn on partial batch responses. Without this setting, Lambda ignores the list:

```bash
aws lambda update-event-source-mapping --uuid "$MAPPING_ID" \
  --function-response-types ReportBatchItemFailures --query State
```

### Prove it

Empty the queue, so that the old messages don't disturb the test. Deleting them can take a minute:

```bash
aws sqs purge-queue --queue-url "$MAIL_URL"
sleep 60
```

Send the same kind of batch again, for Ida and Jon:

```bash
sed 's/gita/ida/; s/hugo/jon/' batch.json > batch-2.json
aws sqs send-message-batch --queue-url "$MAIL_URL" --entries file://batch-2.json \
  --query "length(Successful)"
```

Wait 3 minutes, then count the emails:

```bash
sleep 180
aws logs tail /aws/lambda/dva-lab-mail --since 5m --format short \
  | grep -oE "sent to (ida|jon)[^ ]*" | sort | uniq -c
```

Look into the dead-letter queue:

```bash
aws sqs receive-message --queue-url "$DLQ_URL" --max-number-of-messages 10 \
  --wait-time-seconds 5 --visibility-timeout 5 --query "Messages[].Body"
```

Ida and Jon get exactly one email each. The bad message is parked, where it harms nobody and waits for a person. You may also find messages from your first test there. They had already failed too often when you set the limit.

- [ ] You can name the two places where partial batch responses must be turned on: the code and the event source mapping

> **For the exam:** set the queue's visibility timeout to at least **six times** the function's timeout, and `maxReceiveCount` to at least 5 in real systems. Here it is 2 so that you don't wait long.

## Stage 6: "My tickets" gets slower every day

**Goal:** find one fan's tickets without reading everybody's.

### Build it simply

Save this as `mine.mjs`. It looks through the table for one buyer, and reports what that cost:

```javascript
import { DynamoDBClient } from "@aws-sdk/client-dynamodb";
import { DynamoDBDocumentClient, ScanCommand } from "@aws-sdk/lib-dynamodb";

const db = DynamoDBDocumentClient.from(new DynamoDBClient({}));

export const handler = async ({ buyer }) => {
  const { Count, ScannedCount, ConsumedCapacity } = await db.send(new ScanCommand({
    TableName: process.env.TABLE,
    FilterExpression: "buyer = :buyer",
    ExpressionAttributeValues: { ":buyer": buyer },
    ReturnConsumedCapacity: "TOTAL",
  }));
  return { tickets: Count, itemsRead: ScannedCount, readUnits: ConsumedCapacity.CapacityUnits };
};
```

Write its permission:

```bash
cat > mine-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "dynamodb:Scan",
      "Resource": "arn:aws:dynamodb:${AWS_REGION}:${ACCOUNT_ID}:table/dva-lab-tickets"
    }
  ]
}
EOF
./role.sh mine
```

Deploy it:

```bash
./deploy.sh mine TABLE=dva-lab-tickets
```

### Watch it break

With 5 tickets, this is fast. Save this as `load.sh`. It adds 500 older tickets, each with a small barcode:

```bash
#!/bin/bash
barcode=$(printf 'x%.0s' $(seq 400))
for page in $(seq 20); do
  for i in $(seq 25); do
    n=$(((page - 1) * 25 + i))
    printf '{"PutRequest": {"Item": {"pk": {"S": "CONCERT#jazz"}, "sk": {"S": "TICKET#%s"}, ' "$n"
    printf '"buyer": {"S": "fan-%s"}, "barcode": {"S": "%s"}}}}\n' "$((n % 100))" "$barcode"
  done | paste -sd, - | sed 's/^/{"dva-lab-tickets": [/; s/$/]}/' > page.json
  aws dynamodb batch-write-item --request-items file://page.json --query UnprocessedItems > /dev/null
done
```

Run it. It takes about half a minute:

```bash
chmod +x load.sh
./load.sh
```

Ask for one fan's tickets:

```bash
./invoke.sh mine '{"buyer": "fan-7"}'
```

It finds 5 tickets, but reads all 500 and pays for them. The filter runs **after** the reading. With a million tickets, this request would read a million items, in pages of 1 MB, and take minutes.

### Fix it: an index for this question

The table is sorted by concert, and the question is about a buyer. A **global secondary index** is a copy of the table, sorted by another key.

```bash
aws dynamodb update-table --table-name dva-lab-tickets \
  --attribute-definitions AttributeName=buyer,AttributeType=S AttributeName=sk,AttributeType=S \
  --global-secondary-index-updates '[{"Create": {
    "IndexName": "by-buyer",
    "KeySchema": [{"AttributeName": "buyer", "KeyType": "HASH"}, {"AttributeName": "sk", "KeyType": "RANGE"}],
    "Projection": {"ProjectionType": "KEYS_ONLY"}}}]' --query TableDescription.TableStatus
```

Wait until DynamoDB has filled it, which can take several minutes:

```bash
until [ "$(aws dynamodb describe-table --table-name dva-lab-tickets --output text \
  --query "Table.GlobalSecondaryIndexes[0].IndexStatus")" = ACTIVE ]; do sleep 15; done
echo ready
```

Change the Scan into a Query on the index:

```bash
perl -pi -e 's/ScanCommand/QueryCommand/g; s/FilterExpression:/IndexName: "by-buyer",\n    KeyConditionExpression:/' mine.mjs
```

Allow a Query on that index only:

```bash
perl -pi -e 's/dynamodb:Scan/dynamodb:Query/; s/(table\/dva-lab-tickets)/$1\/index\/by-buyer/' mine-policy.json
./role.sh mine
```

Deploy it:

```bash
./deploy.sh mine
```

### Prove it

Ask again:

```bash
./invoke.sh mine '{"buyer": "fan-7"}'
```

It reads 5 items and returns 5. The cost falls from dozens of read units to half of one, and stays there however many tickets you sell.

- [ ] You can say why the filter in the first version saved no money

> **For the exam:** a GSI can be added at any time and supports only **eventually consistent** reads. An LSI must be created with the table, and can read consistently.

## What you built

| It broke because | You added | Remember |
| --- | --- | --- |
| Each environment has its own memory | DynamoDB | Functions are stateless |
| Read, then decide, then write | A conditional write | Let the database decide |
| A retry looks like a new order | An idempotency key in a transaction | The client creates the key |
| Slow work blocked the sale | An SQS queue | Answer first, work later |
| One error returned the whole batch | Partial batch responses and a dead-letter queue | Park what you can't process |
| A filter runs after the reading | A global secondary index | Design keys for your questions |

### Go further

Try these without help. They are the kind of task you would get at work:

- [ ] Let a fan cancel a ticket. The seat must come back exactly once, even if the request is sent twice.
- [ ] Hold a seat for 2 minutes while the fan pays. Use a time in the item, and explain why **TTL** alone isn't exact enough.
- [ ] Describe the whole system in an AWS SAM template, and deploy it as a second stack.

## Clean up

Delete the connection and the functions:

```bash
source lab.env
aws lambda delete-event-source-mapping --uuid "$MAPPING_ID" --query State
for name in buy mail mine; do
  aws lambda delete-function --function-name "dva-lab-$name"
  aws logs delete-log-group --log-group-name "/aws/lambda/dva-lab-$name"
done
```

Delete the API, the table and the queues:

```bash
aws apigatewayv2 delete-api --api-id "$API_ID"
aws dynamodb delete-table --table-name dva-lab-tickets --query TableDescription.TableStatus
aws sqs delete-queue --queue-url "$MAIL_URL"
aws sqs delete-queue --queue-url "$DLQ_URL"
```

Delete the roles:

```bash
for name in buy mail mine; do
  aws iam delete-role-policy --role-name "dva-lab-$name-role" --policy-name access
  aws iam detach-role-policy --role-name "dva-lab-$name-role" \
    --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
  aws iam delete-role --role-name "dva-lab-$name-role"
done
```

Check that nothing is left. Both lists should be empty:

```bash
aws lambda list-functions --query "Functions[?starts_with(FunctionName, 'dva-lab')].FunctionName"
aws iam list-roles --query "Roles[?starts_with(RoleName, 'dva-lab')].RoleName"
```

- [ ] Both lists are empty

## Flashcards

- Why did the seats come back after a deployment? :: The number was in the memory of one execution environment, and a deployment starts new ones.
- Which feature prevents overselling the last item? :: A conditional write, such as `seats >= :one`.
- Why doesn't a strongly consistent read prevent a race? :: The value is right when it is read, but another request can change it before you write.
- Who creates an idempotency key? :: The client, once per purchase, and it sends the same key with each retry.
- How do you learn which part of a DynamoDB transaction failed? :: From `CancellationReasons`, which has one entry per part, in order.
- What happens to a batch when the function throws an error? :: The whole batch becomes visible again, including messages that were already processed.
- Two settings for partial batch responses? :: Return `batchItemFailures`, and set `ReportBatchItemFailures` on the event source mapping.
- Does a `FilterExpression` make a Scan cheaper? :: No. You pay for every item that is read, before the filter.

## Sources

- [Best practices for working with AWS Lambda functions](https://docs.aws.amazon.com/lambda/latest/dg/best-practices.html)
- [DynamoDB condition expressions](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/Expressions.ConditionExpressions.html)
- [DynamoDB transactions](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/transaction-apis.html)
- [Using Lambda with Amazon SQS](https://docs.aws.amazon.com/lambda/latest/dg/with-sqs.html)
- [Handling errors for an SQS event source](https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-errorhandling.html)
- [Using global secondary indexes](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/GSI.html)

## Question 1

**Domain:** Development with AWS Services
**Topic:** DynamoDB

An online shop sells limited products. A Lambda function reads the stock with a strongly consistent read, checks that it is above 0, and then writes the new value. During a sale, more items are sold than exist.

Which change solves the problem with the LEAST effort?

- A. Read the stock from a global secondary index
- B. Replace the read and the write with one `UpdateItem` that has a condition expression
- C. Increase the function's memory so that it finishes faster
- D. Use `BatchWriteItem` to write the stock

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The condition and the write happen as one step, so no other request can come between them. An index (A) is only eventually consistent, which is worse. A faster function (C) makes the race rarer, not impossible. `BatchWriteItem` (D) doesn't support condition expressions.

</details>

## Question 2

**Domain:** Troubleshooting and Optimization
**Topic:** SQS

A Lambda function processes SQS messages in batches of 10. When one message is invalid, customers of the other nine receive the same notification several times.

Which TWO changes fix this? (Select TWO.)

- A. Return the IDs of the failed messages in `batchItemFailures`
- B. Turn on long polling for the queue
- C. Add `ReportBatchItemFailures` to the event source mapping
- D. Shorten the queue's message retention period
- E. Increase the batch size to 100

<details>
<summary>Answer</summary>

**Answer:** A, C

**Explanation:** The function must name the failed messages, and the event source mapping must be told to read that list. Then only the invalid message comes back. Long polling (B) saves empty requests. A shorter retention (D) could lose good messages, and a larger batch (E) makes more customers suffer.

</details>

## Question 3

**Domain:** Development with AWS Services
**Topic:** Idempotency

A mobile app calls an API that creates payments. When the network is slow, the app sends the request again, and some customers pay twice.

What should the developer do?

- A. Turn off retries in the mobile app
- B. Compare the amount and the customer with the last payment, and ignore equal ones
- C. Let the app send a unique key per payment, and store the payment only if that key is new
- D. Put the payments into an SQS standard queue

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Only the client knows whether it is the same payment. With its key and a conditional write, a repeated request changes nothing. Without retries (A), payments get lost. Two equal payments (B) can both be wanted. A standard queue (D) can itself deliver a message more than once.

</details>
