# Cognito and secure access: users, APIs and files

**Sources:** labs/cognito.md, manus/day-09.md, gemini/day-04.md

## Letting the right people in

1. **Who** is this user?
2. May they **call this API**?
3. May they **open this file**?

### Narration

IAM is for people and services inside AWS. But your application has customers. They won't have AWS accounts, and you still need to know who they are, and what they can do.
+ So first, how do users sign in?
+ Second, how does your API decide whether to accept a request?
+ And third, how do you share private files safely?

## User pool or identity pool?

| | User pool | Identity pool |
| --- | --- | --- |
| Answers | **Who are you?** | **What may you use in AWS?** |
| Gives your app | **Tokens** | **Temporary AWS credentials** |
| Choose it for | Sign-up and sign-in | Direct access to S3 and others |

### Narration

Amazon Cognito has two parts, with confusingly similar names.
+ A user pool answers the question, who are you? An identity pool answers, what may you use in AWS?
+ A user pool gives your application tokens. An identity pool gives it temporary AWS credentials.
+ So choose a user pool for sign-up and sign-in. Choose an identity pool when the app itself talks to an AWS service, such as uploading straight to S3. It can even give limited access to guests, who haven't signed in.
They often work together. The user signs in with the user pool, and the identity pool exchanges the token for credentials.

## Three tokens

- **ID token:** who the user is
- **Access token:** what the user may do
- **Refresh token:** gets new tokens without signing in again

### Narration

After signing in, your app receives three tokens.
+ The ID token describes the user, with details such as their name and email.
+ The access token describes what they're allowed to do. It's the usual choice for calling an API.
+ Those two last for an hour by default. The refresh token lasts for thirty days by default, and gets new ones without asking the user to sign in again.
Remember that these tokens are signed, but they aren't encrypted. Anyone holding one can read it. They just can't change it without being noticed. So never put a secret inside.

## Question 1

**Domain:** Security
**Topic:** Cognito

A web application needs sign-up, sign-in and password reset for its customers. After signing in, customers call the company's own API. They never call AWS services directly.

What does the developer need?

- A. An IAM user for each customer
- B. A Cognito identity pool only
- C. An API key for each customer
- D. A Cognito user pool

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** A user pool manages sign-up, sign-in and password resets, and issues tokens that the API can check. An identity pool provides AWS credentials, which these customers don't need. IAM users are for people who work with the AWS account. API keys identify clients for usage limits and have no sign-in.

</details>

## Choosing an authoriser

| The caller has | Choose |
| --- | --- |
| **AWS credentials** | IAM |
| A **Cognito** token | Cognito authoriser, or JWT on an HTTP API |
| A token from **another OIDC provider** | JWT authoriser on an HTTP API |
| Anything **unusual** | Lambda authoriser |

### Narration

Now the request reaches API Gateway. An authoriser decides whether it gets any further. Look at what the caller has.
+ If it has AWS credentials, use IAM. That suits other AWS services, and other accounts.
+ If it has a token from Cognito, a REST API has a Cognito authoriser. An HTTP API uses its JWT authoriser.
+ That same JWT authoriser accepts tokens from other standard sign-in providers as well.
+ And for anything unusual, such as a partner's own token format, write a Lambda authoriser. Turn on caching, so that it doesn't run for every request.
An API key isn't on this list. It identifies a client, so you can limit their usage. It doesn't prove who they are.

## A valid token isn't enough

```flow
The authoriser checks the **token**: valid
The function reads the **user ID from the token**
It returns **only that user's** data
```

### Narration

Here's a mistake that causes real security breaches.
+ The authoriser checks the token, and it's valid. The user is who they say they are. But that doesn't mean that they own the data they're asking for.
+ So your function must take the user ID from the verified token. Never take it from the request body, or the address, because the caller can type anything there.
+ Then return only the data that belongs to that user.
If someone can see another customer's orders by changing a number, this is the step that's missing.

## Question 2

**Domain:** Security
**Topic:** Lambda authorisers

A partner calls a REST API with a token that only the partner's own service can check. The developer wants to avoid calling that service on every request.

Which solution should the developer use?

- A. A Cognito authoriser with a shorter token lifetime
- B. A Lambda authoriser with caching turned on
- C. IAM authorisation with shared access keys
- D. A usage plan with an API key for the partner

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** A Lambda authoriser can call the partner's service, and caching reuses the result for a set time. A Cognito authoriser accepts tokens from its own user pool. Shared access keys are long-term credentials and leave the token unchecked. An API key limits usage and doesn't check a token.

</details>

## Sharing private files

| You need | Choose |
| --- | --- |
| One upload or download, straight to S3 | **S3 presigned URL** |
| One file, delivered fast worldwide | **CloudFront signed URL** |
| Many files at once | **CloudFront signed cookies** |

### Narration

Next, private files. There are three ways to share them for a limited time.
+ For a simple upload or download, use an S3 presigned URL.
+ If users are spread around the world, and speed matters, use CloudFront with a signed URL.
+ And if a user needs lots of files, such as a streaming video or a members' area, use signed cookies. The addresses don't change, and one set of cookies covers them all.

## Closing the side door

- Keep the bucket **private**
- Let in only your distribution, with **origin access control**
- Origin access control replaces the older origin access **identity**

### Narration

There's a catch with CloudFront. You've protected the front door, but what about the bucket behind it? If people can reach the bucket directly, they can skip all your checks.
+ So keep the bucket private.
+ Then use origin access control, which lets only your distribution read from it.
+ You may also see origin access identity in older questions. It did the same job, and origin access control is its replacement.

## AWS WAF: filtering bad traffic

- **Managed rules:** block common attacks, such as SQL injection
- **Rate-based rules:** limit requests from one address
- Works with **REST APIs**, but not directly with **HTTP APIs**

### Narration

Some traffic shouldn't reach your application at all. AWS WAF is a firewall that looks inside web requests.
+ Managed rules block common attacks, such as SQL injection and cross-site scripting. You don't write any code.
+ Rate-based rules limit how many requests can come from one address.
+ It works with CloudFront, load balancers and REST APIs. It doesn't attach directly to an HTTP API, so you'd put CloudFront in front.
WAF doesn't know your users, though. It works alongside your authoriser, and doesn't replace it.

## Question 3

**Domain:** Security
**Topic:** Private content

A company serves members' files from Amazon S3 through Amazon CloudFront with signed cookies. A security test shows that files can also be opened with their S3 addresses.

What should the developer do?

- A. Make the bucket private and allow only the distribution with origin access control
- B. Replace the signed cookies with a signed URL for every file
- C. Add an AWS WAF rate-based rule to the distribution
- D. Give every file a long, random name in the bucket

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Origin access control makes CloudFront the only way to reach the files, so the signed cookies can't be bypassed. Signed URLs would leave the bucket open in the same way. A rate limit slows requests but doesn't block them. Random names only hide the files, and anyone with the address can still open them.

</details>

## Recap

- **Who?** A user pool gives tokens
- **API?** An authoriser checks the token, and your code checks the data
- **Files?** Signed links, and a bucket with no side door

### Narration

Back to our three questions.
+ Who is this user? A user pool signs them in, and gives your app tokens. An identity pool gives AWS credentials.
+ May they call this API? The authoriser checks the token. Then your own code checks that the data is theirs.
+ May they open this file? Use a presigned URL, a signed URL or signed cookies, and keep the bucket private.
In the lab, you'll create two users, and prove that neither can see the other's notes. That one test will teach you more than any slide.
