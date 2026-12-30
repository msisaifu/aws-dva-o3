# Secrets, sensitive data and logging

**Sources:** manus/day-11.md, gemini/day-15-16.md

## How secrets get out

- A password in a **commit**
- A token in a **log line**
- A key inside a **container image**

### Narration

Most leaked secrets aren't stolen by a genius. They leave through the front door.
+ Somebody commits a password to Git.
+ Somebody prints a token while they're looking for a bug.
+ Somebody bakes a key into an image, and everyone who pulls the image has it.
This lesson closes those doors, and shows you how to write logs that help you without giving anything away.

## Two places to keep a secret

| | Secrets Manager | Parameter Store |
| --- | --- | --- |
| Rotates automatically | **Yes** | No |
| Largest value | 64 KB | 4 KB standard, 8 KB advanced |
| Cost | For each secret and call | Standard: no extra charge |
| Choose it for | Passwords that **change** | Settings, values that rarely change |

### Narration

AWS gives you two places to keep these values, and the exam loves to compare them.
+ Secrets Manager can rotate a password for you. Parameter Store can't. That one line answers most of the questions.
+ Secrets Manager also holds larger values.
+ But you pay for each secret, and for each call. Standard parameters come at no extra charge.
+ So a database password that must change goes into Secrets Manager. Two hundred ordinary settings go into Parameter Store.
Many systems use both, and that's often the best answer.

## Parameter Store details

- Names form a **hierarchy**: `/dva/prod/db-url`
- **`GetParametersByPath`** reads a whole branch
- A **`SecureString`** needs `WithDecryption`

### Narration

Three details about Parameter Store are worth remembering.
+ Names can look like folders, with the application first, then the environment, then the setting.
+ That lets your code read a whole branch in one request, and lets IAM limit a role to one environment.
+ A secure string is encrypted. It comes back encrypted too, unless you ask for decryption. And if it uses your own key, the caller needs permission to decrypt with that key.

## Question 1

**Domain:** Security
**Topic:** Choosing a store

A team has 150 configuration values that rarely change, and one database password that must rotate every 30 days without custom code. The team wants the lowest cost.

Where should the values go?

- A. Everything in Secrets Manager
- B. Settings in Parameter Store, and the password in Secrets Manager
- C. Everything in Parameter Store as `SecureString`
- D. Everything in Lambda environment variables

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Standard parameters have no additional charge, and Secrets Manager rotates the password. Putting every setting in Secrets Manager means paying for each one. Parameter Store doesn't rotate values, and environment variables show the password to anyone who may read the configuration.

</details>

## Not here, but there

| Place | Better |
| --- | --- |
| **Source code** | Read it at run time |
| **Environment variable** | Store only the secret's **name** |
| **Image** | Fetch the secret at start-up |
| **Template** | Use a **dynamic reference** |

### Narration

Now, let's walk through the usual hiding places, and fix each one.
+ Source code is the worst, because Git remembers everything. Read the value while the program runs.
+ Lambda environment variables are encrypted at rest. But anyone who may read the function's configuration can see them. So store the name of the secret there, not the secret.
+ Anything in an image can be read by whoever pulls it. Fetch the secret when the application starts.
+ And in CloudFormation, use a dynamic reference. The template then points to the secret, and never contains it.

## It leaked. What first?

```flow
**Rotate or revoke** it
**Check CloudTrail** for strange use
**Remove** it from the code
**Prevent** the next one with scanning
```

### Narration

And if it happens anyway? The order matters, and the exam will ask what you do first.
+ First, make the leaked copy useless. Rotate the secret, or revoke it.
+ Then look in CloudTrail for calls that you can't explain.
+ Now clean up the code, and read the value from Secrets Manager.
+ Finally, add secret scanning to your pipeline, so it gets caught before it's merged.
Deleting the line isn't enough. It's still in the history, and in every copy that someone cloned.

## Question 2

**Domain:** Security
**Topic:** Leaked secrets

A developer notices that an API key was pushed to a shared Git repository yesterday.

What should the developer do FIRST?

- A. Delete the key from the file and push again
- B. Make the repository private
- C. Encrypt the file with AWS KMS
- D. Revoke the key and create a new one

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Other people may already have the key, so it must stop working. Deleting it leaves the key in the history. Making the repository private or encrypting the file doesn't take back copies that were already made.

</details>

## CloudTrail or CloudWatch Logs?

| | Answers |
| --- | --- |
| **CloudTrail** | **Who** called which AWS API, and when? |
| **CloudWatch Logs** | What did my **application** do? |
| **Data events** | Who read this **object**? Off by default |

### Narration

Two services record what happened, and they answer different questions.
+ CloudTrail tells you who did something to your account. Who deleted that table?
+ CloudWatch Logs holds what your own code wrote. Why did order forty-two fail?
+ There's a catch in CloudTrail. Reading an object from S3, or invoking a function, is a data event. Those are off by default, because there are so many, and they cost extra.
So if an auditor asks who downloaded a file, you need data events turned on beforehand.

## Logs that help

```json
{"level": "ERROR", "requestId": "8f1c2f5e",
 "action": "createOrder", "error": "PaymentTimeout"}
```

- Always log the **request ID**
- Log **identifiers**, never contents
- Set a **retention period**

### Narration

A good log line is structured. It's a small piece of JSON, so you can search by field.
+ This one says how serious it is, which request it belongs to, and what went wrong.
+ The request ID ties together every line of one invocation. Give it to the client as well, and support can find the problem in seconds.
+ Log the customer's number, but never their name, their card, or the whole request.
+ And decide how long to keep it. By default, a log group keeps everything forever, and you pay for all of it.
As a safety net, CloudWatch Logs data protection can mask email addresses and credentials that slip through.

## From a log line to an alarm

```flow
A line with **`"level": "ERROR"`**
**Metric filter** adds 1 to a metric
**Alarm** when the sum is above 0
**SNS** tells the team
```

### Narration

Logs are only useful if somebody looks. So let AWS look for you.
+ Your function writes a line with the level error.
+ A metric filter matches it, and adds one to a metric.
+ An alarm watches that metric.
+ And SNS sends the message.
There's no code to maintain. But remember, a metric filter isn't retroactive. It counts only what arrives after you create it. For last week's errors, use Logs Insights.

## Question 3

**Domain:** Security
**Topic:** Sensitive data in logs

Support staff read a log group that sometimes contains customers' email addresses. They must keep their access to the logs, but must not see the addresses.

What should the developer do?

- A. Create a CloudWatch Logs data protection policy that masks email addresses
- B. Encrypt the log group with a customer managed key
- C. Shorten the retention period to one day
- D. Turn on CloudTrail data events

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The policy masks the addresses for everyone without the `logs:Unmask` permission. Encryption protects stored data, but readers of the log group still see plain text. A short retention period hides nothing on that day, and CloudTrail records API calls, not log contents.

</details>

## Recap

- **Must rotate:** Secrets Manager
- **Leaked:** revoke first, clean up later
- **Who did it:** CloudTrail
- **Alarm on a log line:** metric filter

### Narration

Let's put it together.
+ If it must rotate, it's Secrets Manager.
+ If it leaked, make it useless first. Then tidy up.
+ Who did it? That's CloudTrail. And who read the object? That's CloudTrail with data events.
+ To be told about errors in a log, use a metric filter and an alarm.
In the lab, you start with a key in the code and move it out, step by step. Then you search your own logs for it, and enjoy finding nothing.
