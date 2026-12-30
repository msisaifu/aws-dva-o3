# CloudFormation, AWS SAM and the CDK

**Sources:** manus/day-16.md, gemini/day-18-19.md

## From clicks to a file

- **Review** it, like any other code
- **Repeat** it, in another account or Region
- **Undo** it, when something goes wrong

### Narration

Somebody built your test environment last month, by clicking through the console. Now you need a second one. Can anyone remember what they clicked?
+ Infrastructure as code turns those clicks into a file that a colleague can review.
+ You can repeat it, as often as you like.
+ And when a change goes wrong, you can go back.
AWS offers three ways to write that file. All three end in the same place.

## Three tools, one engine

| | You write | Best for |
| --- | --- | --- |
| **CloudFormation** | YAML or JSON | Any resource, full control |
| **AWS SAM** | Shorter YAML | **Serverless**, local testing |
| **AWS CDK** | Python, TypeScript, Java and others | Developers who prefer **code** |

### Narration

Here are the three.
+ CloudFormation is the engine. You describe resources in YAML or JSON, and it creates them together as a stack.
+ SAM is a shorter language for serverless applications. A transform expands it into ordinary CloudFormation.
+ With the CDK, you write a program in a language that you already know. It produces a CloudFormation template, and that step is called synthesis.
So whichever one you choose, the result is a CloudFormation stack.

## Inside a template

| Section | Holds |
| --- | --- |
| **`Parameters`** | Values given at deployment |
| **`Mappings`** | A fixed table to look up |
| **`Conditions`** | Create it only when true |
| **`Resources`** | What to create. **Required** |
| **`Outputs`** | Values to show or share |

### Narration

A template has several sections, and the exam expects you to know what each one is for.
+ Parameters are questions that you answer when you deploy, such as the name of the stage.
+ Mappings are a small table. For example, how much memory each stage gets.
+ Conditions decide whether something is created at all, such as an alarm only in production.
+ Resources are the things themselves. It's the only section that you must have.
+ And outputs show you a result, such as the address of your API. Export one, and other stacks in the same account and Region can import it.

## Functions in a template

| Function | Gives you |
| --- | --- |
| **`!Ref`** | A parameter, or the main identifier |
| **`!GetAtt`** | An attribute, such as the **ARN** |
| **`!Sub`** | Text with values filled in |
| **`!ImportValue`** | An export from another stack |

### Narration

Inside the template, a few small functions connect everything.
+ Ref gives you the value of a parameter, or the main identifier of a resource. Often that's the name, not the ARN.
+ If you need the ARN, use Get Attribute.
+ Sub fills values into a piece of text.
+ And Import Value reads what another stack exported.
From these references, CloudFormation works out what to create first. You only need Depends On when there's a connection that it can't see.

## Question 1

**Domain:** Testing and Deployment
**Topic:** Intrinsic functions

An IAM policy in a CloudFormation template needs the ARN of a DynamoDB table called `Orders` that the same template creates.

Which expression should the developer use?

- A. `!Ref Orders`
- B. `!ImportValue Orders`
- C. `!GetAtt Orders.Arn`
- D. `!FindInMap [Orders, Arn]`

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** `!GetAtt` reads an attribute of a resource, such as its ARN. For a table, `!Ref` returns the name. `!ImportValue` reads an export from another stack, and `!FindInMap` reads a fixed table in the template.

</details>

## Look before you leap

- A **change set** shows what will happen
- **`Replacement: True`** means a **new** resource
- **`DeletionPolicy: Retain`** keeps the old one's data
- `cdk diff` does the same job for the **CDK**

### Narration

The most dangerous word in this topic is replacement.
+ Before you update a stack, create a change set. It's a preview, and it changes nothing until you execute it.
+ Some changes are harmless. But if you rename the key of a table, CloudFormation creates a new, empty table, and deletes the old one. The change set warns you.
+ To protect the data, tell CloudFormation to retain the resource when it's deleted. A similar setting protects it when it's replaced.
+ In the CDK, the diff command gives you that preview.

## When an update fails

```flow
An update starts, and a resource **fails**
CloudFormation **rolls back** to the last good state
**`UPDATE_ROLLBACK_FAILED`?** Fix the cause, then **continue the rollback**
```

### Narration

Sometimes an update fails halfway.
+ Perhaps a name is already taken, or a permission is missing.
+ CloudFormation then takes everything back to the last state that worked. You don't have to do anything.
+ Occasionally the rollback gets stuck as well. Correct what's blocking it, then continue the rollback.
One special case. If the very first creation fails, the stack ends as rollback complete. You can't update it. Delete it, and start again.

## Question 2

**Domain:** Testing and Deployment
**Topic:** Change sets

A developer must update a production stack that contains a DynamoDB table. Before anything changes, the developer needs to know whether the table would be replaced.

What should the developer do?

- A. Run drift detection on the stack
- B. Create a change set and read it
- C. Update the stack, and roll back if necessary
- D. Read the stack's outputs

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** A change set lists every change, including replacement, and changes nothing until it's executed. Drift detection shows changes that somebody made outside CloudFormation. Updating first is exactly the risk to avoid, and outputs don't describe future changes.

</details>

## Drift

- Somebody changed it in the **console**
- **Drift detection** shows the difference
- It **doesn't repair** anything

### Narration

Then there's the colleague who quickly changes something in the console.
+ Now the real resource and the template disagree. That's called drift.
+ Drift detection finds it, and shows you what's different.
+ But it only reports. To correct it, change the resource back, or put the change into the template.

## SAM and CDK essentials

| Step | SAM | CDK |
| --- | --- | --- |
| First time in a Region | A bucket for files | **`cdk bootstrap`** |
| Prepare | `sam build` | `cdk synth` |
| Release | `sam deploy` | `cdk deploy` |

### Narration

Let's put the two friendly tools next to each other.
+ Both need a place for your files. SAM can create a bucket for you. The CDK needs its bootstrap command, once for each account and Region. If you see an error about bootstrapping, that's why.
+ Sam build prepares your packages. CDK synth writes the template.
+ And both have a deploy command.
SAM also has a command called sync. It's fast, but it's for development, not for production. And when a template creates roles, you must confirm that with a capability. In the CDK, remember the levels. Level one is a single raw resource, level two adds sensible defaults, and level three is a whole pattern.

## Question 3

**Domain:** Testing and Deployment
**Topic:** Choosing a tool

A team is building a small API with three Lambda functions and a table. It wants the shortest template, and must run the functions on a laptop before deploying.

Which tool fits BEST?

- A. AWS SAM
- B. Plain CloudFormation
- C. AWS CodeDeploy
- D. The AWS CLI in a shell script

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** SAM has short resource types for functions, APIs and tables, and `sam local` runs functions on the laptop. Plain CloudFormation needs more lines and has no local run. CodeDeploy releases code but doesn't describe resources, and a script can't roll back a stack.

</details>

## Recap

- **Serverless:** SAM
- **A real language:** CDK
- **Preview:** change set
- **Console changes:** drift detection

### Narration

Let's sum up.
+ For a serverless application, SAM is the shortest way.
+ If you'd rather write a program, use the CDK.
+ Before an update, read the change set, and look for replacement.
+ And if somebody changed things by hand, detect the drift.
In the lab, you'll deploy a small application three times over, cause a failure on purpose, and watch CloudFormation clean up after you.
