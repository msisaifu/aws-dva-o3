# Day 9: Cognito, API authorisation and secure access

## Question 1

**Domain:** Security
**Topic:** Amazon Cognito
**Day:** 9

A web application keeps its users' password hashes in a DynamoDB table, and its own code handles sign-up and password resets. The team wants to add MFA and stop maintaining this code. The application doesn't call AWS services directly from the browser.

What should the team use?

- A. An IAM user for each person, with MFA turned on
- B. An Amazon Cognito user pool
- C. An Amazon Cognito identity pool with a guest role
- D. AWS Secrets Manager with one secret for each user

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** A user pool is a managed user directory with sign-up, sign-in, MFA and password resets. IAM users are for people and programs that work with AWS, not for an application's customers. An identity pool gives out temporary AWS credentials, which this application doesn't need, and it doesn't manage passwords. Secrets Manager stores secrets for applications, and has no sign-in features.

</details>

## Question 2

**Domain:** Security
**Topic:** User pool tokens
**Day:** 9

A mobile app uses a Cognito user pool with default token settings. Users complain that they must enter their password again every hour. They should stay signed in for up to 30 days.

What should the developer do?

- A. Store the password on the device, and sign in again each hour
- B. Send the ID token to the user pool to extend its expiry time
- C. Exchange the access token for AWS credentials at an identity pool
- D. Use the refresh token to get new ID and access tokens

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** ID and access tokens last 1 hour by default, and the refresh token, which lasts 30 days by default, gets new ones without a password. Storing the password on the device puts it at risk. A token's expiry is part of its signed content, so it can't be extended. AWS credentials from an identity pool don't keep the user signed in to the application.

</details>

## Question 3

**Domain:** Development with AWS Services
**Topic:** Application configuration
**Day:** 2

An application has 14 settings in AWS Systems Manager Parameter Store. Their names follow a pattern, such as `/shop/prod/db-host` and `/shop/prod/log-level`. The code must load all of the production settings when it starts, including any that are added later, with the fewest changes to the code.

Which approach should the developer use?

- A. Call `GetParametersByPath` with the path `/shop/prod`
- B. Call `GetParameter` once for each of the 14 names
- C. Call `GetParameters` with a list of all the names in the code
- D. Call `PutParameter` with the path `/shop/prod` when the code starts

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Reading by path returns every parameter below that level, so new settings are picked up without a code change. The code should follow the `NextToken`, because results come in pages. The two operations that take names need a code change whenever a setting is added. `PutParameter` writes a parameter and doesn't read any.

</details>

## Question 4

**Domain:** Security
**Topic:** Identities in a request
**Day:** 9

A signed-in user calls `POST /notes` on a REST API with a Cognito authoriser. The request reaches the Lambda function, which logs this error:

```text
AccessDeniedException: User: arn:aws:sts::111122223333:assumed-role/notes-fn/notes
is not authorized to perform: dynamodb:PutItem
```

What should the developer change?

- A. The user's group in the Cognito user pool
- B. The OAuth scopes on the `POST` method
- C. The permissions of the function's execution role
- D. The resource-based policy of the Lambda function

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The ARN in the message is the function's own role, which is the identity that calls DynamoDB. The user passed the authoriser, so their groups and the method's scopes aren't the problem. DynamoDB never sees the user's token. The function's resource-based policy decides who may invoke the function, and the invocation worked.

</details>

## Question 5

**Domain:** Security
**Topic:** User pool groups
**Day:** 9

An application's users sign in through one Cognito user pool. A Lambda function behind the API must allow only support staff to use `DELETE /orders`. Support staff change every few weeks, and the function's code shouldn't change when they do.

Which solution should the developer use?

- A. Keep a list of the staff's email addresses in the function's code
- B. Put staff in a user pool group, and check the group claim in the verified token
- C. Ask the client to send `"role": "support"` in the body of each request
- D. Create an API key for support staff, and check for it in the function

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** A user's groups appear in the token's `cognito:groups` claim, which the caller can't change without breaking the signature. An administrator can then manage the staff in the user pool alone. A list in the code needs a release for each change. Anything in the request body is under the caller's control. An API key identifies a client for usage limits and doesn't show who the person is.

</details>

## Question 6

**Domain:** Development with AWS Services
**Topic:** Reading function code
**Day:** 7

A function behind a REST API with proxy integration contains this code:

```python
try:
    text = json.loads(event["body"] or "{}")["text"]
except (KeyError, ValueError):
    return {"statusCode": 400, "body": json.dumps({"message": "text is required"})}
```

A client sends a `POST` request with no body at all. No request validation is configured. What does the client receive?

- A. A 502 response, because `json.loads` can't read a null value
- B. A 500 response, because API Gateway rejects an empty body
- C. A 200 response, because the missing text is treated as an empty note
- D. A 400 response, because the empty object has no `text` key

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** A missing body arrives as null, so the code parses `{}` in its place, and reading the key raises a `KeyError` that is caught and returned as a 400. The null value never reaches the parser, so the function doesn't crash. API Gateway passes on a request without a body when no validation is set. The code returns before it could save anything.

</details>

## Question 7

**Domain:** Security
**Topic:** OAuth flows
**Day:** 9

A single-page application signs users in through a Cognito user pool. All of its code runs in the browser, so anyone can read it.

Which sign-in configuration should the developer choose?

- A. The authorisation code flow with PKCE, and an app client without a secret
- B. The authorisation code flow, with the client secret in the JavaScript code
- C. The client credentials flow, with the client secret in the browser's storage
- D. A flow in which the page sends the password to the application's own API to check

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** A browser application is a public client that can't keep a secret, and PKCE protects the code exchange without one. A secret in the page's code or storage can be read by anyone. The client credentials flow is for one service calling another, and has no user. Sending passwords through the application's own API exposes them to code that has no need to see them.

</details>

## Question 8

**Domain:** Security
**Topic:** Choosing an authoriser
**Day:** 9

A chat application uses an API Gateway WebSocket API. Users have a JWT from a Cognito user pool, and don't have AWS credentials. Connections without a valid token must be refused.

What should the developer use?

- A. A Cognito user pool authoriser on the `$connect` route
- B. The built-in JWT authoriser on the `$connect` route
- C. A Lambda authoriser on the `$connect` route
- D. IAM authorisation, with the JWT in place of the signature

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** WebSocket APIs support IAM and Lambda authorisers, and a Lambda authoriser can verify the JWT in its own code. The Cognito authoriser is a REST API feature, and the JWT authoriser is an HTTP API feature. IAM authorisation needs a request signed with AWS credentials, which these users don't have, and a JWT can't replace the signature.

</details>

## Question 9

**Domain:** Troubleshooting and Optimization
**Topic:** S3 versioning
**Day:** 6

Versioning is turned on for a bucket. A script deletes `config/app.json` with a simple `DeleteObject` request that doesn't name a version. Requests for the file now return 404. The developer must bring back the last content.

What is the simplest way?

- A. Suspend versioning on the bucket, which makes the object visible again
- B. Remove the delete marker from the object
- C. Ask AWS Support to restore the object from a backup
- D. Add a lifecycle rule that restores objects that are not current

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** In a versioned bucket, a simple delete keeps every version and puts a delete marker on top. Removing the marker makes the previous version current again. Suspending versioning affects only later writes, and leaves the marker in place. The data is still in the bucket, so no backup is needed. Lifecycle rules can move or expire old versions, but don't restore them.

</details>

## Question 10

**Domain:** Security
**Topic:** Lambda triggers in Cognito
**Day:** 9

An API needs each user's `tenantId` as a claim in the tokens from a Cognito user pool. The value is kept in a DynamoDB table and can change between sign-ins.

What should the developer do?

- A. Add a pre sign-up trigger that writes the value to the user's profile
- B. Let the client add the claim to the token before it calls the API
- C. Add the value as an OAuth scope of the application's app client
- D. Add a pre token generation trigger that looks up the value

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** The pre token generation trigger runs when tokens are issued and can add claims, so each new token has the current value. The pre sign-up trigger runs only once, when the user registers, so later changes are missed. A token that the client changes no longer matches its signature. Scopes describe what an app client may request, and are the same for all of its users.

</details>

## Question 11

**Domain:** Troubleshooting and Optimization
**Topic:** Lambda authoriser output
**Day:** 9

A developer moves a Lambda authoriser from an HTTP API to a REST API without changing its code. Every request to the REST API now fails with a 500 error, and the authoriser's log shows no exception. This is what it returns:

```python
return {"isAuthorized": True, "context": {"plan": "gold"}}
```

What should the developer change?

- A. Return a principal ID and an IAM policy
- B. Return the string `"true"` in place of the Boolean value
- C. Give the authoriser permission to invoke the backend function
- D. Remove the `context` object, which REST APIs don't support

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The simple `isAuthorized` response works only with HTTP APIs. A REST API needs a principal ID and an IAM policy that allows or denies `execute-api:Invoke`, and it answers with 500 when the format is wrong. Changing the value's type keeps the wrong format. API Gateway calls the backend, not the authoriser. REST APIs do support the optional context.

</details>

## Question 12

**Domain:** Troubleshooting and Optimization
**Topic:** SNS messages in SQS
**Day:** 6

An SNS topic delivers messages to an SQS queue with default settings. A publisher sends `{"orderId": "42"}`. The consumer fails with `KeyError: 'orderId'`:

```python
order = json.loads(message["Body"])
process(order["orderId"])
```

Which change to the subscription fixes this without changing the consumer?

- A. Add a filter policy that matches `orderId`
- B. Add a dead-letter queue for the subscription
- C. Turn on raw message delivery
- D. Change the subscription's protocol from SQS to HTTPS

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** By default, SNS wraps the message in its own JSON, with the original text in a `Message` field, so the order ID isn't at the top level. Raw delivery puts the original message in the body. A filter policy decides which messages are delivered, not their format. A dead-letter queue only keeps messages that couldn't be delivered. HTTPS delivery would no longer reach the queue.

</details>

## Question 13

**Domain:** Troubleshooting and Optimization
**Topic:** Authorisation errors
**Day:** 9

A REST API uses a Lambda token authoriser, with `Authorization` as its token source. One partner always gets 401, and the authoriser's log has no entries for these calls. This is the partner's request:

```text
GET /prod/orders HTTP/1.1
Host: a1b2c3.execute-api.ap-southeast-2.amazonaws.com
X-Auth-Token: eyJraWQiOi...
```

What is the cause?

- A. The authoriser returned a policy that denies the partner
- B. The token isn't in the header that the authoriser reads
- C. The partner's token has expired, and must be refreshed
- D. The authoriser's cached result belongs to another partner

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** API Gateway looks for the token in the `Authorization` header. When the header is missing, it answers 401 without invoking the authoriser, which is why the log is empty. A deny policy gives 403, and the function would have run. The function would also have to run to find that a token has expired. Cached results are stored under the token, so another partner's result isn't used.

</details>

## Question 14

**Domain:** Security
**Topic:** OAuth scopes
**Day:** 9

A REST API has a Cognito user pool authoriser. A reporting app gets access tokens with the scope `notes/read` only. The app must be able to call `GET /notes`, but never `POST /notes`. Another app has both `notes/read` and `notes/write`.

What should the developer do?

- A. Create a second user pool for the reporting app, with the same users
- B. Set a shorter access token expiry for the reporting app than for the other app
- C. Give the reporting app an API key that belongs to a usage plan without `POST`
- D. Require `notes/read` on the `GET` method and `notes/write` on the `POST` method

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** With scopes set on a method, API Gateway accepts only an access token that contains one of them, so the reporting app is refused on `POST`. A second user pool duplicates the users and doesn't limit methods by itself. A shorter expiry limits time, not actions. API keys are for tracking and limiting usage, not for authorisation.

</details>

## Question 15

**Domain:** Security
**Topic:** Verifying JWTs
**Day:** 9

A service on Amazon EC2 receives access tokens from a Cognito user pool, without API Gateway in front of it. The service must verify each token itself.

Which checks should its code include? (Select TWO.)

- A. The signature is valid for one of the user pool's public keys
- B. The payload can be decrypted with the app client's secret
- C. The token is the same as the one that the user sent last time
- D. The expiry, issuer, client ID and `token_use` have the expected values
- E. The user's password in the token matches the one in the user pool

<details>
<summary>Answer</summary>

**Answer:** A, D

**Explanation:** The signature proves that the user pool issued the token and that nobody changed it. The claims show that it is still valid and is an access token for this application. A JWT is signed and not encrypted, so there is nothing to decrypt. Tokens change each time they are refreshed. A token never contains the user's password.

</details>

## Question 16

**Domain:** Development with AWS Services
**Topic:** Choosing a capacity mode
**Day:** 5

A team launches a new application with a DynamoDB table. Nobody can estimate the traffic: it may be near zero for hours and then jump within seconds. The team doesn't want to plan or adjust capacity.

Which configuration should the team choose for the table?

- A. Provisioned mode with a fixed capacity for the highest expected peak
- B. Provisioned mode with auto scaling and a low minimum capacity
- C. On-demand mode
- D. Provisioned mode with a scheduled capacity change each night

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** On-demand mode charges for each request and needs no capacity planning, which suits new and unpredictable traffic. A fixed capacity needs an estimate that nobody has, and it costs money during the quiet hours. Auto scaling reacts after the load has risen, so a jump within seconds can be throttled first. A schedule helps only when the times of the peaks are known.

</details>

## Question 17

**Domain:** Troubleshooting and Optimization
**Topic:** JWT authorisers
**Day:** 9

An HTTP API with a JWT authoriser answers 401 to a new web client. The user has just signed in, and the token's signature is valid:

```text
Authoriser:  issuer   = https://login.example.com/
             audience = mobile-app

Token:       iss = https://login.example.com/
             aud = web-app
             exp = 45 minutes from now
```

What should the developer do?

- A. Replace the issuer with the address of the HTTP API
- B. Add `web-app` to the authoriser's list of audiences
- C. Ask the identity provider for tokens that last longer
- D. Replace the JWT authoriser with a Cognito user pool authoriser

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The token was issued for `web-app`, and the authoriser accepts only `mobile-app`, so the audience check fails. An authoriser can have more than one audience. The issuer already matches, and it must be the identity provider and not the API. The token is valid for another 45 minutes, so its lifetime isn't the cause. HTTP APIs don't offer a Cognito user pool authoriser, and this token comes from another provider.

</details>

## Question 18

**Domain:** Testing and Deployment
**Topic:** AWS WAF rules
**Day:** 9

A team wants to add a managed rule group to the web ACL of a busy production API. They are worried that it might block valid customer requests, and want evidence from real traffic before it takes effect.

How should the team release the rule group?

- A. Set its rules to count, study the matches, and then let them block
- B. Set its rules to block, and turn them off if customers complain
- C. Attach it to a security group first, and compare the blocked requests
- D. Test it on a copy of the API that receives only the team's own requests

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** In count mode, AWS WAF records the requests that match but lets them through, so the team sees what would have been blocked without affecting anyone. Blocking at once risks turning customers away. Security groups filter connections by port and source, and can't use WAF rules. A copy with test requests doesn't show how the rules treat real customers.

</details>

## Question 19

**Domain:** Security
**Topic:** Bucket policy conditions
**Day:** 8

An administrator's role allows every S3 action. A script that uses the role sends requests to `http://` addresses and is denied. This is the bucket policy:

```json
{
  "Effect": "Deny",
  "Principal": "*",
  "Action": "s3:*",
  "Resource": [
    "arn:aws:s3:::amzn-s3-demo-bucket",
    "arn:aws:s3:::amzn-s3-demo-bucket/*"
  ],
  "Condition": { "Bool": { "aws:SecureTransport": "false" } }
}
```

What should the developer do?

- A. Add an allow for the administrator's role to the bucket policy
- B. Add a `Principal` element to the policy that is attached to the role
- C. Change the script to send its requests over HTTPS
- D. Remove the bucket's ARN from the resources, and keep the objects

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The policy denies every request that doesn't use TLS, and an explicit deny wins over any allow, including an administrator's. Using HTTPS means that the condition no longer matches, and the bucket stays protected. Another allow can't override the deny. A role's identity-based policy can't contain a principal. Removing the bucket's ARN would weaken the rule, and requests for objects would still be denied.

</details>

## Question 20

**Domain:** Security
**Topic:** Private content
**Day:** 9

A company delivers a large report to clients around the world through Amazon CloudFront. Each client gets a link to one file. The link must work only from the client's office IP range, and not before a set publishing time.

What should the developer create?

- A. An S3 presigned URL with an expiry time of 7 days
- B. An S3 presigned URL that is generated at the publishing time
- C. A CloudFront distribution with a geographic restriction
- D. A CloudFront signed URL with a custom policy

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** A CloudFront signed URL can limit the start time, the expiry and the IP range for one file. An S3 presigned URL has only an expiry of its own, and it goes to S3 directly and not through CloudFront. Generating the link later would handle the start time, but not the IP range. A geographic restriction works on whole countries, not on an office's addresses.

</details>

## Question 21

**Domain:** Testing and Deployment
**Topic:** Lambda layers
**Day:** 3

A developer publishes a layer with a Python library and attaches it to a function. The function fails with `ModuleNotFoundError: No module named 'requests'`. The layer's archive looks like this:

```text
layer.zip
  requests/__init__.py
  requests/api.py
  ...
```

What should the developer change?

- A. Put the library in a `python/` folder at the top of the archive
- B. Publish the layer again as `$LATEST`, so that the function finds it
- C. Give the function's execution role permission to read the layer
- D. Import the library inside the handler, not at the top of the file

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Lambda extracts a layer into `/opt`, and Python looks for libraries in `/opt/python`, so the archive needs that folder. Layers have numbered versions, and `$LATEST` applies to functions. The layer is already attached, and a function doesn't need a permission in its role to read an attached layer's files. Moving the import changes when the error happens, not whether the library is found.

</details>

## Question 22

**Domain:** Security
**Topic:** Authoriser caching
**Day:** 9

A REST API uses a Lambda authoriser that checks tokens against a list of revoked tokens. It uses the default cache settings. After a token is revoked, it still works for several minutes. Revoked tokens must stop working within 30 seconds, and the authoriser should still run as rarely as possible.

What should the developer do?

- A. Turn the authoriser's cache off
- B. Set the cache's time to live to 30 seconds
- C. Set the cache's time to live to 3,600 seconds
- D. Return a policy that covers only the requested path

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The default time to live is 300 seconds, so an allow can be reused for 5 minutes after the token is revoked. With 30 seconds, the limit is met and repeated calls still use the cache. Turning the cache off also meets the limit, but runs the authoriser for every request. A longer time makes the problem worse. A narrower policy would still be cached for the same time.

</details>

## Question 23

**Domain:** Security
**Topic:** CloudFront signing keys
**Day:** 9

A developer is setting up CloudFront signed URLs that an application will create. The setup must follow AWS recommendations.

How should the key pair be used?

- A. Store both of the keys in the S3 bucket, and let CloudFront read them when it needs them
- B. Upload the private key to CloudFront, and give the public key to each of the users
- C. Add the public key to a trusted key group, and let the application sign with the private key
- D. Use the access key and secret key of an IAM user as the key pair for the distribution

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The application signs each URL with the private key, which it keeps secret, and CloudFront checks the signature with the public key in the distribution's trusted key group. CloudFront doesn't read keys from the origin bucket. A private key must never be shared, and users only need the finished URL. An IAM user's access keys sign AWS API requests and S3 presigned URLs, not CloudFront URLs.

</details>

## Question 24

**Domain:** Troubleshooting and Optimization
**Topic:** DynamoDB pagination
**Day:** 5

A job reads all of a customer's failed payments, but sometimes misses some of them:

```python
args = {"KeyConditionExpression": Key("customerId").eq(cid),
        "FilterExpression": Attr("status").eq("FAILED")}
while True:
    page = table.query(**args)
    if not page["Items"]:
        break
    results += page["Items"]
    if "LastEvaluatedKey" not in page:
        break
    args["ExclusiveStartKey"] = page["LastEvaluatedKey"]
```

What is the cause?

- A. A filter expression can't be used together with `ExclusiveStartKey`
- B. The start key must be the first key of the page, not the last one
- C. A Query returns at most 1,000 items, however many pages are read
- D. The loop stops at a page where the filter removed every item

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** The filter runs after a page is read, so a page can be empty while more data follows. Only a missing `LastEvaluatedKey` means that the query is finished, so the check for empty items should be removed. Filters and start keys work together. The last evaluated key is the right place to continue from. Each page is limited to 1 MB, but there is no limit on the number of items over all pages.

</details>

## Question 25

**Domain:** Development with AWS Services
**Topic:** Lambda authoriser context
**Day:** 9

A Lambda authoriser looks up the caller's tenant in a database. The backend function, which uses proxy integration, then does the same lookup again. The team wants to remove the second lookup, and callers must not be able to fake the value.

What should the developer do?

- A. Return the tenant ID in the authoriser's context, and read it from the event
- B. Ask callers to send the tenant ID in a header, and compare it with a list
- C. Save the tenant ID in a global variable that both of the functions share
- D. Save the tenant ID in a stage variable each time the authoriser runs

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** API Gateway passes the authoriser's context to the backend, in the event's `requestContext`, so the function gets a value that the caller never touched. A header is under the caller's control. Two functions run in separate environments and can't share a global variable. A stage variable is a setting for the whole stage, and would be the same for all callers.

</details>

## Question 26

**Domain:** Security
**Topic:** Origin access control
**Day:** 9

A bucket is private, and its objects must be reachable only through one CloudFront distribution, which uses origin access control (OAC).

Which statement belongs in the bucket policy?

- A. Allow `s3:GetObject` to `*`, when the `Referer` header has the site's address
- B. Allow `s3:GetObject` to `*`, when the source IP address belongs to CloudFront
- C. Allow `s3:GetObject` to `cloudfront.amazonaws.com`, when `AWS:SourceArn` is the distribution
- D. Allow `s3:GetObject` to `cloudfront.amazonaws.com`, when `aws:PrincipalOrgID` is the company's ID

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** With OAC, CloudFront signs its requests as a service, and the condition on the source ARN limits access to this distribution. Anyone can send a false `Referer` header. CloudFront's IP addresses are shared by all of its customers, so another company's distribution would pass that check. An AWS service isn't a member of an organisation, so a condition on `aws:PrincipalOrgID` doesn't identify the distribution.

</details>

## Question 27

**Domain:** Troubleshooting and Optimization
**Topic:** API throttling
**Day:** 4

A team runs a load test against a test API. During the test, customers of a separate production API in the same account and Region get 429 errors. The production API's own traffic is normal, and its stage has no throttling limits of its own.

What should the developer do to prevent this at the next test?

- A. Raise the timeout of the production API's integration
- B. Turn on caching for the test API's `POST` methods
- C. Require an API key for the production API's methods
- D. Set a throttling limit on the test API's stage

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** All APIs in an account and Region share one request limit, so the test used up what production needed. A limit on the test stage keeps a share free. The production requests are refused before the integration runs, so its timeout doesn't matter. Caching reduces calls to the backend, but each request still counts towards the limit. An API key alone doesn't reserve any capacity.

</details>

## Question 28

**Domain:** Security
**Topic:** Identity pool roles
**Day:** 9

Signed-in users of a mobile app get credentials for one shared IAM role from a Cognito identity pool. Each user may read and write only their own folder in S3, which is named after their identity ID. This is part of the role's policy:

```json
"Action": ["s3:GetObject", "s3:PutObject"],
"Resource": "arn:aws:s3:::amzn-s3-demo-bucket/users/VARIABLE/*"
```

What should replace `VARIABLE`?

- A. `${aws:username}`
- B. `${cognito-identity.amazonaws.com:sub}`
- C. `${aws:PrincipalAccount}`
- D. `${cognito-identity.amazonaws.com:aud}`

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The `sub` variable of the identity pool holds the user's own identity ID, so one policy gives each user a separate folder. The IAM user name exists only for IAM users, and these callers use a role. The account ID is the same for every user. The `aud` variable holds the ID of the identity pool, which all of the users share too.

</details>

## Question 29

**Domain:** Security
**Topic:** Least-privilege policies
**Day:** 8

A Lambda function runs one Query on the index `byUser` of the table `notes`, and makes no other DynamoDB calls. Its role has this statement:

```json
{
  "Effect": "Allow",
  "Action": "dynamodb:*",
  "Resource": "*"
}
```

Which changes give the function least privilege? (Select TWO.)

- A. Change the action to `dynamodb:Scan` and `dynamodb:Query`
- B. Change the action to `dynamodb:Query`
- C. Change the resource to the ARN of the table `notes`
- D. Add a principal that names the Lambda function
- E. Change the resource to the table's ARN followed by `/index/byUser`

<details>
<summary>Answer</summary>

**Answer:** B, E

**Explanation:** The function needs one action on one resource, and a query on an index is authorised against the index's ARN. Adding the scan permission allows something that the function never does. The table's ARN alone doesn't cover the index, so the query would be denied. An identity-based policy has no principal, because it applies to the role that it is attached to.

</details>

## Question 30

**Domain:** Security
**Topic:** AWS WAF and API types
**Day:** 9

A public API Gateway HTTP API in `ap-southeast-2` is the target of SQL injection attempts. The team wants to use AWS WAF managed rules and has decided to keep the HTTP API.

Which steps should the developer take? (Select TWO.)

- A. Attach the web ACL to the HTTP API's `$default` stage
- B. Attach the web ACL to the security group of the backend function
- C. Create a CloudFront distribution with the HTTP API as its origin
- D. Create the web ACL in `ap-southeast-2`, and attach it to the distribution
- E. Create the web ACL in `us-east-1`, and attach it to the distribution

<details>
<summary>Answer</summary>

**Answer:** C, E

**Explanation:** AWS WAF doesn't attach to an HTTP API, so CloudFront goes in front of it and carries the web ACL. A web ACL for CloudFront must be created in `us-east-1`, wherever the API runs. That is why one in the API's own Region can't be attached to the distribution. Security groups filter network connections and can't hold a web ACL.

</details>
