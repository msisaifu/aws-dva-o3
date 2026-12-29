# Day 9: Cognito, API authorisation and secure access

**Domain:** Security (26%)

Yesterday was about identities inside AWS. Today is about your application's users: how they sign in, how an API checks them, and how they reach private files without AWS accounts of their own.

## Objectives

- [ ] Choose between a Cognito user pool and an identity pool
- [ ] Choose the right authoriser for an API
- [ ] Compare S3 presigned URLs with CloudFront signed URLs and cookies
- [ ] Say what AWS WAF can and can't protect
- [ ] Name the identity that is authorised at each step of a request

## Core concepts

### User pool or identity pool?

| | User pool | Identity pool |
| --- | --- | --- |
| Question it answers | **Who are you?** (authentication) | **Which AWS resources may you use?** (authorisation) |
| Gives the app | Tokens (JWTs) | Temporary AWS credentials |
| Features | Sign-up, sign-in, MFA, password reset, groups, social and SAML sign-in | Roles for signed-in users and guests |
| Choose it when | Users sign in to your application or API | The app calls AWS services directly, such as S3 |

They are often used together:

```flow
The user signs in to the **user pool**
The app receives JWTs
Call your own API: send a token to **API Gateway** | Call AWS directly: exchange the ID token at the **identity pool**
The authoriser checks the token | STS returns temporary credentials for an IAM role
```

### Tokens from a user pool

| Token | Contains | Use it for | Lasts |
| --- | --- | --- | --- |
| ID token | Who the user is: name, email, groups | Your app, and identity pools | 1 hour by default |
| Access token | What the user may do: scopes and groups | Authorising API calls | 1 hour by default |
| Refresh token | Nothing for your app to read | Getting new ID and access tokens | 30 days by default, from 60 minutes to 10 years |

- A JWT is **signed, not encrypted**. Anyone who holds one can read it, so don't put secrets in it.
- If you check a token yourself, verify its signature, expiry, issuer, audience or client ID, and `token_use`.
- **Lambda triggers** customise the flow. For example, use pre sign-up to check a user, and pre token generation to change the claims.
- For web and mobile apps, use the **authorisation code flow with PKCE**. A public client can't keep a client secret.

### Choosing an API authoriser

| Authoriser | API types | How the caller proves identity | Choose it when |
| --- | --- | --- | --- |
| IAM | REST, HTTP, WebSocket | Signs the request with SigV4 | Callers have AWS credentials |
| Cognito user pool | REST | Sends a user pool token | Your users are in Cognito |
| JWT | HTTP | Sends a JWT from any OIDC provider, including Cognito | You want simple token checks on an HTTP API |
| Lambda | REST, HTTP, WebSocket | Anything your code can check | You need custom logic or another token format |

**Lambda authorisers:**

- A **token** authoriser receives one header. A **request** authoriser can also use other headers, query strings and more.
- For a REST API, it returns an **IAM policy**. For an HTTP API, it can return a simple `isAuthorized` value instead.
- Results can be **cached**: for 300 seconds by default on REST APIs, and up to 3,600. If the policy covers only one path, a cached result can wrongly deny the next path.
- The optional **context** passes values, such as a tenant ID, to your backend.

> With a Cognito authoriser on a REST API, set scopes on the method to accept **access** tokens. Without scopes, API Gateway expects an **ID** token.

| Response | Usually means |
| --- | --- |
| 401 | The token is missing, expired or invalid |
| 403 | The caller is known but not allowed |

The authoriser checks that the caller may use the API. **Your code must still check that the data belongs to them.** Take the user ID from the verified claims, never from the request body:

```python
def handler(event, context):
    claims = event["requestContext"]["authorizer"]["claims"]    # REST API with Cognito
    user_id = claims["sub"]
```

### Private files: S3 or CloudFront?

| | S3 presigned URL | CloudFront signed URL | CloudFront signed cookies |
| --- | --- | --- | --- |
| Gives access to | One object and one operation | One file, or a path pattern | Many files at once |
| Signed with | AWS credentials | A private key from a trusted key group | A private key from a trusted key group |
| Can limit | Expiry | Expiry, start time and IP range | Expiry, start time and IP range |
| Choose it for | Simple uploads and downloads | Fast global delivery of single files | Streaming video or a members' area |

When you use CloudFront for private files, keep the bucket private and allow only the distribution, using **origin access control (OAC)**. Otherwise, users could go around CloudFront. OAC replaces the older origin access identity (OAI).

A presigned URL stops working when the credentials that signed it expire, so a URL signed by a Lambda function can end sooner than you set.

### AWS WAF

AWS WAF filters **HTTP requests** before they reach your application. You attach a **web ACL**, which the console now calls a protection pack, containing rules.

| Rule | Protects against |
| --- | --- |
| Managed rule groups | Common attacks, including SQL injection and cross-site scripting |
| Rate-based rule | Too many requests from one source |
| IP set or geographic match | Unwanted addresses or countries |

- It protects CloudFront, Application Load Balancers, API Gateway **REST** APIs, AppSync and Cognito user pools, among others.
- It **doesn't attach to an HTTP API**. Put CloudFront in front, or use a REST API.
- For CloudFront, the web ACL must be created in `us-east-1`.
- Start new rules in **Count** mode to see what they would block.

| Service | Protects against |
| --- | --- |
| AWS WAF | Harmful web requests |
| AWS Shield | Denial-of-service (DDoS) attacks. The Standard level is free and automatic. |
| Security groups | Unwanted network connections by port and source. They can't read a request. |

## Exam traps and keywords

| If you see | Think |
| --- | --- |
| "Sign-up and sign-in" | User pool |
| "Temporary AWS credentials for app users" or "guest access" | Identity pool |
| "Validate a token from a third party with custom rules" | Lambda authoriser |
| "Block SQL injection" or "limit requests by IP address" | AWS WAF |
| "Give subscribers access to many files" | CloudFront signed cookies |
| "Users must not bypass CloudFront" | OAC and a private bucket |
| "Reduce calls to the Lambda authoriser" | Authoriser caching |

- **Trap: a user pool gives AWS credentials.** That is the identity pool's job.
- **Trap: an API key secures an API.** It identifies a client for usage limits.
- **Trap: a valid token means that the user owns the data.** Check ownership in your code.
- **Trap: WAF replaces authorisation.** It filters traffic and doesn't know your users.

## Hands-on lab

You will protect the Day 7 API. If you didn't keep it, use any REST API with a Lambda function. A test user pool this small should be free, but check current pricing. This lab doesn't create a WAF web ACL, because those have a monthly charge.

- [ ] Create a user pool with email sign-in, and an app client **without** a secret that allows `ALLOW_USER_PASSWORD_AUTH`. That flow is for this test only.
- [ ] Create a user and set a permanent password with `aws cognito-idp admin-set-user-password --permanent`.
- [ ] Add a Cognito authoriser to `POST /notes` and deploy the API. Leave `GET /notes` open for now.
- [ ] Call `POST /notes` without a token. You should get 401.
- [ ] Get an ID token, then call the API with it:

```bash
TOKEN=$(aws cognito-idp initiate-auth --auth-flow USER_PASSWORD_AUTH \
  --client-id "$CLIENT_ID" \
  --auth-parameters USERNAME="$EMAIL",PASSWORD="$PASSWORD" \
  --query AuthenticationResult.IdToken --output text)

curl -i -X POST "$API_URL/notes" -H "Authorization: $TOKEN" -d '{"text": "Signed in"}'
```

- [ ] Change the function to use the `sub` claim as `userId`, then protect `GET /notes` as well.
- [ ] Create a second user. Check that each user sees only their own notes.
- [ ] Create a 60-second presigned URL for an attachment with `aws s3 presign --expires-in 60`. Open it, wait, then try again.
- [ ] Copy this table into your notes and fill in the last column for your project:

| Step | Identity being checked | Checked by | Your resource |
| --- | --- | --- | --- |
| Sign in | The user's email and password | User pool | |
| Call the API | The user's ID token | API Gateway authoriser | |
| Invoke the function | API Gateway | The function's resource-based policy | |
| Write to DynamoDB | The function's execution role | IAM | |
| Upload to S3 | The role that signed the URL | S3 and IAM | |

- [ ] Clean up: delete the user pool. Keep the rest for Day 10, or delete it using the Day 7 list.

## Flashcards

- What does a user pool give your app? :: Tokens (JWTs) that prove who the user is.
- What does an identity pool give your app? :: Temporary AWS credentials.
- Which token gets new tokens? :: The refresh token.
- Is a JWT encrypted? :: No. It is signed, so it can be read but not changed unnoticed.
- Which API type has a built-in JWT authoriser? :: HTTP APIs.
- What does a REST API's Lambda authoriser return? :: An IAM policy and a principal ID, with optional context.
- Where should your code get the user's ID? :: From the verified token claims, never from the request body.
- When do you choose signed cookies over a signed URL? :: When users need access to many files.
- What does OAC do? :: It lets only your CloudFront distribution read a private S3 bucket.
- Can AWS WAF attach to an HTTP API? :: No. It supports REST APIs, or you can put CloudFront in front.
- Where must a WAF web ACL for CloudFront be created? :: In `us-east-1`.

## Sources

- [Cognito user pool tokens](https://docs.aws.amazon.com/cognito/latest/developerguide/amazon-cognito-user-pools-using-tokens-with-identity-providers.html)
- [Cognito refresh tokens](https://docs.aws.amazon.com/cognito/latest/developerguide/amazon-cognito-user-pools-using-the-refresh-token.html)
- [Cognito identity pools](https://docs.aws.amazon.com/cognito/latest/developerguide/cognito-identity.html)
- [Cognito authorisers for REST APIs](https://docs.aws.amazon.com/apigateway/latest/developerguide/apigateway-integrate-with-cognito.html)
- [Lambda authorisers for REST APIs](https://docs.aws.amazon.com/apigateway/latest/developerguide/apigateway-use-lambda-authorizer.html)
- [JWT authorisers for HTTP APIs](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-jwt-authorizer.html)
- [CloudFront signed URLs or signed cookies](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/private-content-choosing-signed-urls-cookies.html)
- [Restricting access to an S3 origin](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/private-content-restricting-access-to-s3.html)
- [Resources that AWS WAF protects](https://docs.aws.amazon.com/waf/latest/developerguide/how-aws-waf-works-resources.html)

## Question 1

**Domain:** Security
**Topic:** API authorisation

A company's partners send requests to an API Gateway REST API with a token in the partner's own format. A company service must check each token, and the number of checks should be kept low.

Which solution should the developer use?

- A. A Cognito user pool authoriser with scopes
- B. A Lambda authoriser with caching turned on
- C. IAM authorisation with one shared access key
- D. An API key and usage plan for each partner

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Only a Lambda authoriser can run custom logic to check an unusual token, and caching reuses the result for later requests. A Cognito authoriser accepts tokens from its user pool. A shared access key is a long-term credential and doesn't check the token. API keys identify clients for usage limits and don't prove identity.

</details>

## Question 2

**Domain:** Security
**Topic:** CloudFront signed cookies

A training site streams video through Amazon CloudFront. Each video is made of hundreds of small files. Only signed-in members may watch, and the file addresses must not change.

What should the developer use?

- A. An S3 presigned URL for each video file
- B. A CloudFront signed URL for each video file
- C. A public S3 bucket with file names that are hard to guess
- D. CloudFront signed cookies

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Signed cookies give access to many files without changing their addresses. Signed and presigned URLs add a signature to each address, so the address of every file would change, and S3 presigned URLs would also go around CloudFront. A hidden name isn't access control, because anyone with the link can use it.

</details>

## Question 3

**Domain:** Security
**Topic:** Data ownership

An API uses a Cognito authoriser. The Lambda function reads `userId` from the request body and returns that user's orders. A tester signs in and sees another customer's orders by changing the value.

What should the developer change?

- A. Read the user ID from the token claims that the authoriser verified
- B. Shorten the lifetime of the user pool's access tokens
- C. Attach an AWS WAF web ACL to the API's stage
- D. Encrypt the `userId` value in the request body with AWS KMS

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The token is valid, so the authoriser lets the request through. The flaw is trusting an ID that the caller controls. The claims can't be changed without breaking the signature. Shorter tokens would still allow it. WAF looks for harmful request patterns, and this request looks normal. Encryption doesn't prove which user sent the value.

</details>

## Question 4

**Domain:** Security
**Topic:** AWS WAF

An API Gateway REST API is receiving thousands of requests a minute from a few IP addresses, along with attempts at SQL injection.

Which solution has the LEAST operational overhead?

- A. Add rules to the Lambda function's security group
- B. Write a Lambda authoriser that counts requests from each address
- C. Attach a web ACL with a rate-based rule and a managed rule group
- D. Move the API to a private endpoint inside a VPC

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** AWS WAF handles both problems with rules that need no code: rate-based rules limit each address, and managed rule groups detect SQL injection. API Gateway doesn't connect through the function's security group, and security groups can't inspect requests. Counting in an authoriser means building and storing the counts. A private endpoint would block all of the API's public users.

</details>

## Question 5

**Domain:** Security
**Topic:** Identity pools

A photo app lets people browse public images in Amazon S3 before they sign in. After signing in, they can also upload to their own folder. The app calls S3 directly.

Which steps should the developer take? (Select TWO.)

- A. Store an IAM user's access keys in the app
- B. Make the whole bucket public for reading and writing
- C. Set up an identity pool with a guest role that can read the public images
- D. Use a signed-in role with a policy variable that limits uploads to the user's folder
- E. Send the user pool's refresh token to Amazon S3

<details>
<summary>Answer</summary>

**Answer:** C, D

**Explanation:** An identity pool gives temporary credentials to guests and signed-in users through separate roles, and a policy variable limits each user to their own folder. Keys inside an app can be extracted. A bucket that anyone can write to is open to abuse. S3 needs requests signed with AWS credentials and doesn't accept a refresh token.

</details>
