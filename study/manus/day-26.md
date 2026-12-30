# Day 26: AI-assisted development and optimization

**Domain:** Development with AWS Services (30%), Testing and Deployment (22%), Troubleshooting and Optimization (22%)

DVA-C03 asks about AI tools in three of its four domains: writing code, testing and releasing it, and finding errors. The questions are less about the names of the tools than about one attitude: **AI suggests, and you stay responsible.** Today you practise exactly that, with a suggestion that looks perfect and is wrong.

## Objectives

- [ ] Match an AI tool to a development task
- [ ] Explain spec-driven development, and what steering and hooks do in Kiro
- [ ] Review AI-generated code with a fixed checklist
- [ ] Recognise AI-generated tests that check nothing
- [ ] Place AI safely in a pipeline and in an incident
- [ ] Tell using an AI tool from designing an AI platform

## Core concepts

### What the exam expects

| In scope | Out of scope |
| --- | --- |
| Generate, review and refactor code with AI tools | Choose a foundation model |
| Generate tests and analyse their results | Engineer prompts |
| Use AI in CI/CD: approvals, environments, checks after a release | Design a RAG architecture |
| Let AI analyse errors and suggest optimisations | Design an AI safety framework |
| Call managed AI services from your application | Train a model |

A simple test: do you **use** the tool for your own development work, or do you **build** an AI system for others? The first is the subject of today.

In its list of AI services, the exam guide names **Kiro**, **Amazon Bedrock**, **Amazon Bedrock AgentCore** and **Amazon Quick**.

### Which tool for which task?

| Task | Tool |
| --- | --- |
| Write, explain, refactor and test code | **Kiro**, as an editor, on the command line and on the web |
| Write a log query from a sentence | **CloudWatch Logs Insights** with natural language |
| Find the cause of an alarm | **CloudWatch investigations**, or **AWS Ops Agent** |
| Review code and pull requests for security | **AWS Security Agent**, now part of AWS Continuum |
| Find the right size for functions and instances | **AWS Compute Optimizer** |
| Find expensive lines in Java or Python code | **Amazon CodeGuru Profiler** |

> **Names change quickly.** AWS ends support for the IDE plugins of **Amazon Q Developer** on 30 April 2027 and points to Kiro. The chat in the AWS console is now called the AWS assistant. AWS DevOps Agent is now AWS Ops Agent. Older questions may use the earlier names, so learn the task and not only the name.

### Spec-driven development with Kiro

In a quick chat, the tool guesses what you mean. With a **spec**, you agree first, and then code is written:

```flow
**Requirements:** what must be true, with acceptance criteria. You review them
**Design:** components, data and errors. You review it
**Tasks:** small steps, each linked to a requirement
**Code and tests:** you review each change
```

| Kiro feature | Does |
| --- | --- |
| **Spec** | Holds requirements, design and tasks |
| **Steering** | Rules for the whole project, such as "always use our logger" |
| **Hook** | Starts an action by itself, such as tests after a file changes |
| **Permissions** | Decide what the agent may do without asking |
| **MCP** | Connects other tools and data sources |

### Review AI-generated code

The code is often good, and always sounds sure of itself. That is why you need a fixed checklist:

| Check | Typical mistake |
| --- | --- |
| **Requirement** | It solves a slightly different problem. Limits, rounding and errors are missing |
| **Permissions** | `"Action": "dynamodb:*"` with `"Resource": "*"`, "to make it work" |
| **Secrets** | A key in the code, in a test or in an example file |
| **Dependencies** | A package that is old, vulnerable, or **doesn't exist**. Attackers register such invented names |
| **AWS facts** | An invented parameter, an old runtime, a wrong limit |
| **Errors** | An empty `except`, or retries without an end |
| **Data** | Personal data in the log |

The rules for the way in are just as important as the check of the way out:

- Never give a tool secrets, customer data or production logs that it isn't approved for.
- Use only tools that your organisation allows, and check whether your content may be used to improve them.
- Text from outside, such as an issue or a web page, can contain instructions for the agent. That is **prompt injection** (Day 13).
- An agent gets **its own narrow role**, never your administrator rights. It must not write to production.

### Security scanning

AI finds connections that a fixed rule misses. A rule-based scanner finds known patterns **reliably, every time**. Use both, and let the pipeline enforce it:

| Scan | Finds |
| --- | --- |
| **SAST** | Weak points in your own code, such as SQL injection |
| **SCA** | Known vulnerabilities in dependencies |
| **Secret scan** | Keys and passwords in the code |
| **IaC scan** | Open buckets, broad policies in templates |

### AI-generated tests

A tool that reads your **code** writes tests for what the code **does**. If the code is wrong, the test confirms the mistake. So:

1. Let it derive tests from the **requirement**, not from the code.
2. Look for boundaries: exactly at the limit, just below it, empty, negative.
3. **Break the code on purpose.** If no test fails, the tests are worthless.
4. Don't trust coverage alone. It shows which lines ran, not whether anybody checked the result.

For **regression**, keep every test for a corrected error, and run all of them automatically with each change. AI can group failures and suggest the cause. It must not "repair" a red test by changing the expected value.

### AI in a release

```flow
AI **reviews** the change and summarises the risk
**Fixed checks** decide: tests, scans, policy rules
A **person** approves the release to production
The release starts with a small share of traffic
**Alarms** roll back. AI explains what happened
```

- AI may **support** an approval, for example with a summary. For production, a fixed rule or a person decides.
- Keep the rollback **deterministic**: a CloudWatch alarm with a clear limit, not the opinion of a model.
- After the release, AI can compare logs and metrics with the time before. That is post-deployment validation.

### AI for errors and optimisation

Treat every answer as a **hypothesis**. Ask for the evidence: which log line, which metric, which change? Then check it yourself, and change one thing at a time.

A suggestion such as "raise the memory to 1,769 MB" is measurable. Measure before and after, as on Day 23.

## Exam traps and keywords

| If you see | Think |
| --- | --- |
| "Structured requirements before code" | Kiro spec |
| "The same rules in every AI suggestion" | Steering |
| "Run tests automatically when a file is saved" | Hook |
| "AI-generated IAM policy" | Review it, and reduce it to least privilege |
| "Generated tests pass, but errors reach production" | Test against the requirement, check boundaries |
| "AI suggests a new package" | Check that it exists, its source, version and vulnerabilities |
| "Least effort to find an incident's cause" | CloudWatch investigations or AWS Ops Agent |

- **Trap: accept the suggestion automatically because the tests are green.** Perhaps the tool wrote those tests too.
- **Trap: AI replaces the security scan.** It adds to it.
- **Trap: paste a production log into a public chat.** That is a data leak.
- **Trap: an answer that designs a RAG system.** For a developer's daily task, that is nearly always too much.

## Hands-on lab

You check a suggestion from an assistant. If you have an approved tool, let it write its own version as well. If not, use the prepared answer below as a **mock workflow**. The lab runs on your computer and costs nothing.

**The requirement:** `discount(total, code)` works with whole cents. The code `SAVE10` takes off 10%, but only if the total is at least 5,000 cents. The result is a whole number, rounded down. Codes are case-sensitive. A negative total raises `ValueError`.

- [ ] Save the assistant's code as `discount.py`:

```python
def discount(total, code):
    if code == "SAVE10":
        return total * 0.9
    return total
```

- [ ] Save its tests as `test_ai.py`:

```python
from discount import discount


def test_discount():
    assert discount(10000, "SAVE10") == 10000 * 0.9


def test_no_code():
    assert discount(10000, "") == 10000
```

- [ ] Run them:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install pytest pytest-cov
pytest --cov=discount test_ai.py
```

- [ ] Two tests pass, with **100% coverage**. Before you go on, find four mistakes by comparing the code with the requirement.
- [ ] Now test the requirement. Save this as `test_spec.py`, and run `pytest test_spec.py`:

```python
import pytest

from discount import discount


@pytest.mark.parametrize("total, code, expected", [
    (10000, "SAVE10", 9000),
    (5000, "SAVE10", 4500),      # Exactly at the minimum.
    (4999, "SAVE10", 4999),      # Just below it.
    (5555, "SAVE10", 4999),      # 4999.5 is rounded down.
    (10000, "save10", 10000),    # Codes are case-sensitive.
])
def test_rules(total, code, expected):
    result = discount(total, code)
    assert result == expected
    assert isinstance(result, int)


def test_negative_total():
    with pytest.raises(ValueError):
        discount(-1, "SAVE10")
```

- [ ] Five of the six fail. The minimum, the rounding, the whole number and the negative total are missing. Why did the first tests not notice? (They repeat the code's own formula.)
- [ ] Correct `discount.py` yourself, or let your tool do it, and read every changed line:

```python
def discount(total, code):
    if total < 0:
        raise ValueError("total can't be negative")
    if code == "SAVE10" and total >= 5000:
        return total * 9 // 10
    return total
```

- [ ] Run `pytest`. All eight tests pass. Now change `>=` to `>`, run them again, and see which test protects the limit. Then change it back.
- [ ] The assistant also suggested this policy for a function that only **reads one order**. Write the smallest correct version:

```json
{
  "Effect": "Allow",
  "Action": "dynamodb:*",
  "Resource": "*"
}
```

- [ ] Compare: `dynamodb:GetItem`, on the ARN of the one table.
- [ ] Write a short verification record, as you would in a pull request:

```markdown
| Check | Result |
| --- | --- |
| Requirement compared line by line | 4 mistakes found and corrected |
| Tests written from the requirement | 6, including limits |
| Code broken on purpose, test failed | Yes, >= changed to > |
| Secrets in prompt, code or tests | None |
| New dependencies checked | pytest and pytest-cov, from PyPI |
| Permissions reduced | dynamodb:* to dynamodb:GetItem on one table |
| Accepted automatically | Nothing |
```

- [ ] Clean up: `deactivate`, and delete the folder.

## Flashcards

- Who is responsible for AI-generated code? :: The developer who accepts it.
- What are the steps of a Kiro spec? :: Requirements, design and tasks.
- What does steering do? :: It gives the tool lasting rules for the project.
- What does a hook do? :: It starts an action by itself, for example after a file changes.
- Why are tests generated from the code risky? :: They confirm what the code does, even when it is wrong.
- What does 100% coverage prove? :: Only that every line ran, not that the results were checked.
- What do you check in a suggested package? :: That it exists, its source, version and known vulnerabilities.
- What do you do with a generated IAM policy? :: Reduce it to the necessary actions and resources.
- What should trigger an automatic rollback? :: A CloudWatch alarm with a clear limit.
- What never belongs in a prompt? :: Secrets, personal data and data the tool isn't approved for.
- How do you treat an AI explanation of an error? :: As a hypothesis that needs evidence.
- Is designing a RAG architecture in scope for DVA-C03? :: No.

## Sources

- [Exam guide: development domain](https://docs.aws.amazon.com/aws-certification/latest/developer-associate-03/developer-associate-03-domain1.html)
- [Exam guide: testing and deployment domain](https://docs.aws.amazon.com/aws-certification/latest/developer-associate-03/developer-associate-03-domain3.html)
- [Exam guide: troubleshooting domain](https://docs.aws.amazon.com/aws-certification/latest/developer-associate-03/developer-associate-03-domain4.html)
- [Exam guide: services in scope](https://docs.aws.amazon.com/aws-certification/latest/developer-associate-03/dva-03-in-scope-services.html)
- [Kiro documentation](https://kiro.dev/docs/)
- [Kiro specs](https://kiro.dev/docs/specs/)
- [Kiro hooks](https://kiro.dev/docs/hooks/)
- [Amazon Q Developer and its end of support](https://docs.aws.amazon.com/amazonq/latest/qdeveloper-ug/what-is.html)
- [CloudWatch investigations](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/Investigations.html)
- [AWS Ops Agent](https://docs.aws.amazon.com/devopsagent/latest/userguide/about-aws-devops-agent.html)
- [AWS Security Agent](https://docs.aws.amazon.com/securityagent/latest/userguide/what-is.html)
- [AWS Compute Optimizer](https://docs.aws.amazon.com/compute-optimizer/latest/ug/what-is-compute-optimizer.html)

## Question 1

**Domain:** Development with AWS Services
**Topic:** Reviewing generated code

An AI assistant writes a Lambda function with its IAM policy. The function reads objects from one S3 bucket. The policy allows `s3:*` on all resources. All generated tests pass.

What should the developer do before the release?

- A. Release it, because the tests pass
- B. Limit the policy to `s3:GetObject` on the objects of that bucket, and review the code
- C. Ask the assistant whether the policy is safe, and accept its answer
- D. Move the policy to a permissions boundary

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Generated permissions are often too broad, and passing tests don't show that. The developer reduces them to what is necessary. The assistant's own judgement is no independent check. A permissions boundary with the same content would limit nothing.

</details>

## Question 2

**Domain:** Testing and Deployment
**Topic:** Generated tests

A team lets an AI tool generate unit tests from its existing code. The coverage is 95%, but errors in the calculation of shipping costs still reach production.

Which change improves the tests MOST?

- A. Raise the required coverage to 100%
- B. Run the same tests twice in the pipeline
- C. Replace the unit tests with load tests
- D. Derive tests from the written requirements, including limits, and check that they fail when the code is wrong

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Tests that come from the code confirm its mistakes. Only the requirement says what is right. Coverage counts lines that ran, not correct results. Repeating the same tests gives the same result. Load tests measure speed.

</details>

## Question 3

**Domain:** Development with AWS Services
**Topic:** Development tools

A team wants its AI coding tool to write down requirements and a design for review before it creates code. It should also follow the team's coding rules in every session.

Which combination fits?

- A. Specs and steering in Kiro
- B. Amazon Bedrock Guardrails and Knowledge Bases
- C. CloudWatch investigations and alarms
- D. AWS CodeBuild with a cache

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** A spec contains requirements, design and tasks, and steering gives lasting rules. Guardrails and knowledge bases belong to applications that you build on models. CloudWatch investigations help with incidents. CodeBuild builds and tests code.

</details>

## Question 4

**Domain:** Testing and Deployment
**Topic:** AI in the pipeline

A company wants AI to speed up its releases. A wrong decision must not reach all customers.

Which design is BEST?

- A. An AI agent with administrator rights approves and deploys each change
- B. AI decides after the release, from the customers' comments, whether to roll back
- C. AI summarises the risk, a person approves, traffic shifts gradually, and an alarm rolls back
- D. AI switches off failing tests so that the pipeline doesn't stop

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** AI supports the decision here, while a person and fixed limits control the release. An agent with administrator rights breaks least privilege. Comments are too slow and too vague for a rollback. Without the failing tests, errors go straight to production.

</details>

## Question 5

**Domain:** Troubleshooting and Optimization
**Topic:** AI-assisted error analysis

An alarm reports rising latency in a serverless application. A developer uses an AI-assisted investigation, which names a missing index in DynamoDB as the cause.

Which TWO steps should follow? (Select TWO.)

- A. Check the hypothesis with traces and metrics
- B. Create indexes on all tables immediately
- C. Send the complete production logs to a public chatbot for a second opinion
- D. Give the tool permission to change production by itself
- E. Make the change in the template, deploy it to a test environment, and compare the latency before and after

<details>
<summary>Answer</summary>

**Answer:** A, E

**Explanation:** The answer of a tool is a hypothesis: evidence first, then a small, measured change. Indexes on all tables cost money without a reason. Production logs can contain personal data. An agent that changes production without control is a new risk.

</details>
