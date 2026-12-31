# Production incidents: six cases to diagnose

**Sources:** manus/day-25.md

## Be the detective

```flow
**1. Component:** which part fails first?
**2. Evidence:** which log, metric or event shows it?
**3. Cause:** what explains **every** detail?
**4. Fix:** the smallest safe change
**5. Proof:** how do you see that it works?
```

### Narration

The phone rings. Orders are failing, and everybody has a theory. Your job is to be the calm one, with a method.
+ First, find the part that fails first. The page that shows the error is often only the last in line.
+ Then collect evidence. Not opinions.
+ Now name a cause. A good one explains all the details, and not just some of them.
+ Change as little as possible.
+ And prove that it worked.
In this lesson, you'll get six cases. After each description, stop for a moment, and say your own answer first.

## Before you investigate

- A **release** came just before? **Roll back first**
- It worked until yesterday? Look for a **change**
- **CloudTrail** shows **who** changed what

### Narration

There's one exception to that calm method.
+ If the trouble began right after a release, go back to the old version now. Your customers don't want to wait while you study the logs. You can look for the cause afterwards.
+ What if there was no release, but it did work until yesterday? Then something else has changed. Systems rarely break out of boredom.
+ CloudTrail can tell you who changed a policy, or deleted a queue, and when.
So if a question asks what to do first, look for the answer that helps the users, or the one that collects evidence.

## Case 1: half of the reads fail

```text
orders-role is not authorized to perform: dynamodb:Query
on resource: table/orders/index/by-status
because no identity-based policy allows the action
```

- **Who, what, where, why:** all in the message
- The policy names the **table**, not its **index**

### Narration

Case one. After a release, a function can still read single orders. But the new list of open orders gets access denied.
+ Read the message slowly. It's the best witness that you have. It names the role, the action, and the resource. Look at the end of that resource. It's an index.
+ It even tells you why. No policy allows it. If the message said explicit deny, adding another permission would be useless. You'd have to find the policy that forbids it.
+ So the role was allowed to use the table, but nobody mentioned the index. The smallest fix is one action, on that one index. Allowing everything on every table would also silence the error, and it would be the wrong answer.

## Question 1

**Domain:** Security
**Topic:** Reading an error message

A role has a policy that allows `sqs:SendMessage` on a queue. The call still fails, and the message ends with "with an explicit deny in a resource-based policy".

What should the developer do?

- A. Add `sqs:*` on all queues to the role's policy
- B. Attach the same policy to the role a second time
- C. Find the deny in the queue's policy, and check why it applies
- D. Create a new role with the same permissions

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** An explicit deny always wins, so no additional permission can help. The message names a resource-based policy, and for a queue that is the queue's own access policy. A new role with the same permissions would only avoid the real question of why the deny is there.

</details>

## Case 2: errors, but no logs

| Who stopped it? | Sign |
| --- | --- |
| **Throttling** | `Throttles` rises, clients get 429 |
| **API Gateway** | The authoriser says no: 401 or 403 |
| **No permission to invoke** | API Gateway returns **500** |

### Narration

Case two. Some users get errors, and you open the function's log. Nothing. The successful requests are there, but there's no trace of the failed ones.
What does an empty log tell you? The code never ran. So stop reading the code. Somebody stopped the request before it arrived.
+ Perhaps the function has reached its limit. Then the Throttles metric goes up.
+ Perhaps API Gateway turned the request away, because the authoriser said no.
+ Or perhaps API Gateway isn't allowed to call the function at all. But then every request would fail, and not just some of them.
In our case, only some fail, and only at noon. Which cause explains every detail? Throttling at peak time.

## Case 3: the partner can't download

```flow
Your partner can **list** the bucket
Every **download** fails: `AccessDenied`
The files are encrypted with **`aws/s3`**
That key **can't be shared** with another account
```

### Narration

Case three. A partner company needs your reports.
+ They can see all the file names. So the connection works, and the bucket lets them in.
+ But every download is refused.
+ What's different about a download? The file must be decrypted. And here, S3 uses the key that AWS manages for you.
+ You can't change the policy of that key, so you can't share it with another account.
The way out is a customer managed key. Its policy allows the partner, and the partner's own role needs permission to decrypt. Then encrypt the files again with the new key.
The lesson here? When S3 says access denied, the bucket may be innocent. Ask about the key.

## Case 4: a new task every two minutes

```flow
A task **starts**. It needs **90 seconds** to get ready
The load balancer **checks** it, and gets no answer
ECS **stops** the task, and starts another
```

### Narration

Case four. An application on ECS never becomes stable. The service starts a container, stops it, and starts the next one, all day long.
+ The application is slow in the morning, like many of us. It needs ninety seconds before it can answer.
+ But the load balancer asks earlier. Are you healthy? Silence.
+ So ECS decides that the task is broken, and replaces it. And the new one gets no more time than the last.
The evidence is in the service events. They say, failed health checks. The fix is a health check grace period, longer than those ninety seconds.
But if it still fails after that, look for something else. A wrong port, a wrong path, or a security group that blocks the check.

## Why did the container stop?

| The task says | Think of |
| --- | --- |
| **`failed ELB health checks`** | Port, path, or a slow start |
| **Exit code 137** | **Out of memory** |
| **Exit code 1** | The application **crashed**: read its log |
| **`CannotPullContainerError`** | Image name, network or **execution role** |

### Narration

ECS writes down why each task stopped. It's called the stopped reason, and it's worth reading before anything else.
+ You've just met the first one.
+ Exit code one hundred and thirty-seven means that the container was killed, very often because it used too much memory.
+ Exit code one is your own application giving up. ECS can't tell you more, but the application's log can.
+ And if the image can't be pulled, the words after it matter. Not found? Check the name and the tag. A timeout? Check the network. Four oh three? Check the execution role.

## Question 2

**Domain:** Troubleshooting and Optimization
**Topic:** Stopped tasks

A task on Amazon ECS runs well for about an hour, and then stops with exit code 137. The memory chart rises steadily until that moment. A new task repeats the same pattern.

What is the MOST likely cause?

- A. The application has a memory leak, and reaches the task's limit
- B. The load balancer checks the wrong port of the container
- C. The execution role may not pull the image from Amazon ECR
- D. The application needs longer to start than the grace period

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Exit code 137 together with steadily rising memory means that the container was killed at its limit. A wrong port or a slow start would show as failed health checks soon after the start. Without permission to pull the image, the task would never have run for an hour.

</details>

## Case 5: the release that won't stay

- Every canary is **rolled back** at once
- The new version's log shows **no errors**
- The alarm has been **on since last week**

### Narration

Case five. A team has tried to release the same change three times. Each time, a small share of traffic moves to the new version, and moments later, everything goes back.
+ The rollback is automatic. So somebody, or something, is ringing a bell.
+ But the new code is clean.
+ Then look at the bell itself. The alarm watches the whole API, and an old problem set it off a week ago. No new version ever had a chance.
The fix isn't to remove the alarm. Then nothing would protect you. Point it at the new version of the function. And to prove it, release a small mistake on purpose, and see whether it still goes back.

## Case 6: the check that never answers

| The sign | Look at |
| --- | --- |
| **`BeforeAllowTraffic`** fails | The check's log. Did it **report a result**? |
| Many events **skipped** on EC2 | The CodeDeploy **agent**, and its permissions |
| `Resource creation cancelled` | The **first** failure in the stack |
| **`DELETE_FAILED`** | Often a bucket that **isn't empty** |

### Narration

Our last case. A deployment runs a small check before the users arrive. The check finds no problem, and its log looks perfect. But the deployment fails.
+ CodeDeploy can't read minds. The check must tell it the result, with a special call. If nobody calls, the answer counts as no. So this check did its work, and forgot to report it.
Other failed releases have their own favourite signs.
+ If a server skips nearly every step, the agent on it probably isn't running.
+ If CloudFormation shows twelve red lines, most of them only say cancelled. That's never the cause. Go back to the first failure, and read its reason.
+ And if a stack can't be deleted, look for a bucket with files in it. Empty it, or keep it, and delete the stack again.

## Question 3

**Domain:** Testing and Deployment
**Topic:** Deployment hooks

CodeDeploy releases a Lambda function and runs a validation function in the `BeforeAllowTraffic` hook. The validation function's log shows that all its checks passed, but the deployment still fails at this step.

What is the MOST likely cause?

- A. The new version of the function has too little memory
- B. The CodeDeploy agent isn't running on the server
- C. The alarm watches the old version of the function
- D. The validation function doesn't report its result to CodeDeploy

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** The validation function must call `PutLifecycleEventHookExecutionStatus`. Without that call, CodeDeploy never learns that the checks passed. The memory of the new version would affect the checks themselves, a Lambda deployment has no agent on a server, and an alarm doesn't make this hook fail.

</details>

## Recap

- After a release: **roll back first**
- **Read** the whole error message
- **No log?** The code never ran
- The fix is **small**, and you can **prove** it

### Narration

Six cases, one method.
+ Help the users first, and be curious afterwards.
+ Error messages are full of clues. Read them to the end.
+ An empty log is a clue as well.
+ And be suspicious of big solutions. Full access, a public bucket or a very long timeout can hide the symptom, and create the next incident.
The lesson has more cases on paper, with solutions. Give yourself three minutes for each one, and write down your answer before you look.
