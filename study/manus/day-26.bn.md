# দিন 26: AI-সহায়ক development ও optimization

**Domain:** Development with AWS Services (30%), Testing and Deployment (22%), Troubleshooting and Optimization (22%)

DVA-C03 চারটি domain-এর তিনটিতে AI tool নিয়ে প্রশ্ন করে: code লেখা, test ও release করা, আর error খোঁজা। প্রশ্নগুলো tool-এর নামের চেয়ে একটি মনোভাব নিয়ে বেশি: **AI পরামর্শ দেয়, দায়িত্ব আপনারই থাকে।** আজ ঠিক সেটিই অনুশীলন করবেন, এমন একটি পরামর্শ দিয়ে যা দেখতে নিখুঁত, কিন্তু ভুল।

## Objectives

- [ ] একটি development-এর কাজের সঙ্গে AI tool মেলানো
- [ ] Spec-driven development, আর Kiro-তে steering ও hook কী করে, ব্যাখ্যা করা
- [ ] নির্দিষ্ট checklist দিয়ে AI-এর লেখা code review করা
- [ ] কিছুই যাচাই করে না এমন AI-এর লেখা test চেনা
- [ ] Pipeline ও incident-এ AI-কে নিরাপদ জায়গায় রাখা
- [ ] AI tool ব্যবহার করা আর AI platform design করা আলাদা করা

## Core concepts

### Exam যা আশা করে

| আওতায় | আওতার বাইরে |
| --- | --- |
| AI tool দিয়ে code লেখা, review ও refactor করা | Foundation model বেছে নেওয়া |
| Test তৈরি করা ও ফল বিশ্লেষণ করা | Prompt engineering |
| CI/CD-তে AI: approval, environment, release-এর পরের যাচাই | RAG architecture design করা |
| AI দিয়ে error বিশ্লেষণ ও optimization-এর পরামর্শ | AI safety framework design করা |
| Application থেকে managed AI service call করা | Model train করা |

সহজ একটি পরীক্ষা: আপনি কি নিজের development-এর কাজে tool-টি **ব্যবহার** করছেন, নাকি অন্যদের জন্য একটি AI system **বানাচ্ছেন**? প্রথমটিই আজকের বিষয়।

AI service-এর তালিকায় exam guide **Kiro**, **Amazon Bedrock**, **Amazon Bedrock AgentCore** ও **Amazon Quick**-এর নাম দেয়।

### কোন কাজে কোন tool?

| কাজ | Tool |
| --- | --- |
| Code লেখা, ব্যাখ্যা, refactor ও test করা | **Kiro**, editor হিসেবে, command line-এ ও web-এ |
| একটি বাক্য থেকে log query লেখা | স্বাভাবিক ভাষা-সহ **CloudWatch Logs Insights** |
| Alarm-এর কারণ খোঁজা | **CloudWatch investigations**, বা **AWS Ops Agent** |
| Security-র জন্য code ও pull request review | **AWS Security Agent**, এখন AWS Continuum-এর অংশ |
| Function ও instance-এর সঠিক মাপ খোঁজা | **AWS Compute Optimizer** |
| Java বা Python code-এ ব্যয়বহুল line খোঁজা | **Amazon CodeGuru Profiler** |

> **নাম দ্রুত বদলায়।** AWS 30 এপ্রিল 2027-এ **Amazon Q Developer**-এর IDE plugin-এর support শেষ করছে এবং Kiro-র দিকে নির্দেশ করছে। AWS console-এর chat-এর নাম এখন AWS assistant। AWS DevOps Agent এখন AWS Ops Agent। পুরোনো প্রশ্নে আগের নাম থাকতে পারে, তাই শুধু নাম নয়, কাজটি শিখুন।

### Kiro দিয়ে spec-driven development

ছোট chat-এ tool অনুমান করে আপনি কী চান। **Spec**-এ আগে একমত হন, তারপর code লেখা হয়:

```flow
**Requirements:** কী সত্য হতে হবে, acceptance criteria-সহ। আপনি review করেন
**Design:** component, ডেটা ও error। আপনি review করেন
**Tasks:** ছোট ছোট ধাপ, প্রতিটি একটি requirement-এর সঙ্গে যুক্ত
**Code ও test:** আপনি প্রতিটি পরিবর্তন review করেন
```

| Kiro feature | যা করে |
| --- | --- |
| **Spec** | Requirements, design ও tasks রাখে |
| **Steering** | পুরো project-এর নিয়ম, যেমন "সব সময় আমাদের logger ব্যবহার করো" |
| **Hook** | নিজে থেকে একটি কাজ শুরু করে, যেমন ফাইল বদলালে test |
| **Permissions** | জিজ্ঞেস না করে agent কী করতে পারে, তা ঠিক করে |
| **MCP** | অন্য tool ও ডেটার উৎস যুক্ত করে |

### AI-এর লেখা code review করুন

Code প্রায়ই ভালো হয়, আর সব সময় আত্মবিশ্বাসী শোনায়। তাই একটি নির্দিষ্ট checklist দরকার:

| যাচাই | সাধারণ ভুল |
| --- | --- |
| **Requirement** | সামান্য ভিন্ন একটি সমস্যার সমাধান করে। সীমা, rounding ও error বাদ পড়ে |
| **Permission** | "কাজ করানোর জন্য" `"Resource": "*"`-সহ `"Action": "dynamodb:*"` |
| **Secret** | Code, test বা উদাহরণের ফাইলে একটি key |
| **Dependency** | পুরোনো, ঝুঁকিপূর্ণ বা **অস্তিত্বহীন** একটি package। আক্রমণকারীরা এমন বানানো নাম register করে |
| **AWS-এর তথ্য** | বানানো parameter, পুরোনো runtime, ভুল সীমা |
| **Error** | খালি `except`, বা শেষ নেই এমন retry |
| **ডেটা** | Log-এ ব্যক্তিগত ডেটা |

যা বেরিয়ে আসে তার যাচাইয়ের মতোই, যা ভেতরে যায় তার নিয়মও জরুরি:

- Secret, customer-এর ডেটা বা production log এমন tool-কে দেবেন না, যেটি তার জন্য অনুমোদিত নয়।
- শুধু আপনার প্রতিষ্ঠান অনুমোদিত tool ব্যবহার করুন, আর দেখে নিন আপনার content tool উন্নত করতে ব্যবহার হতে পারে কি না।
- বাইরের লেখায়, যেমন issue বা web page-এ, agent-এর জন্য নির্দেশ থাকতে পারে। এটিই **prompt injection** (দিন 13)।
- Agent পায় **নিজের একটি সংকীর্ণ role**, কখনো আপনার administrator অধিকার নয়। সে production-এ লিখতে পারবে না।

### Security scanning

AI এমন সম্পর্ক খুঁজে পায় যা নির্দিষ্ট নিয়ম ধরতে পারে না। নিয়মভিত্তিক scanner জানা pattern **নির্ভরযোগ্যভাবে, প্রতিবার** খুঁজে পায়। দুটিই ব্যবহার করুন, আর pipeline দিয়ে বাধ্যতামূলক করুন:

| Scan | যা খুঁজে পায় |
| --- | --- |
| **SAST** | আপনার নিজের code-এর দুর্বলতা, যেমন SQL injection |
| **SCA** | Dependency-র জানা দুর্বলতা |
| **Secret scan** | Code-এ key ও password |
| **IaC scan** | Template-এ খোলা bucket, ব্যাপক policy |

### AI-এর লেখা test

যে tool আপনার **code** পড়ে, সে code যা **করে** তার test লেখে। Code ভুল হলে test ভুলটিকেই নিশ্চিত করে। তাই:

1. Code থেকে নয়, **requirement** থেকে test বানাতে দিন।
2. সীমানা খুঁজুন: ঠিক সীমায়, তার একটু নিচে, খালি, ঋণাত্মক।
3. **ইচ্ছা করে code নষ্ট করুন।** কোনো test ব্যর্থ না হলে test-গুলো মূল্যহীন।
4. শুধু coverage-এ ভরসা করবেন না। এটি দেখায় কোন line চলেছে, ফল কেউ যাচাই করেছে কি না তা নয়।

**Regression**-এর জন্য ঠিক করা প্রতিটি error-এর test রেখে দিন, আর প্রতিটি পরিবর্তনে সবগুলো নিজে থেকে চালান। AI ব্যর্থতাগুলো দলে ভাগ করে কারণের পরামর্শ দিতে পারে। প্রত্যাশিত মান বদলে সে লাল test "মেরামত" করতে পারবে না।

### Release-এ AI

```flow
AI পরিবর্তনটি **review** করে ঝুঁকির সারাংশ দেয়
**নির্দিষ্ট যাচাই** সিদ্ধান্ত নেয়: test, scan, policy-র নিয়ম
একজন **মানুষ** production-এ release অনুমোদন করেন
Release অল্প traffic দিয়ে শুরু হয়
**Alarm** roll back করে। AI ব্যাখ্যা করে কী ঘটেছে
```

- AI একটি approval-কে **সহায়তা** করতে পারে, যেমন সারাংশ দিয়ে। Production-এর ক্ষেত্রে সিদ্ধান্ত নেয় একটি নির্দিষ্ট নিয়ম বা একজন মানুষ।
- Rollback **deterministic** রাখুন: পরিষ্কার সীমার একটি CloudWatch alarm, model-এর মতামত নয়।
- Release-এর পরে AI আগের সময়ের সঙ্গে log ও metric তুলনা করতে পারে। এটিই post-deployment validation।

### Error ও optimization-এর জন্য AI

প্রতিটি উত্তরকে একটি **অনুমান** হিসেবে ধরুন। প্রমাণ চান: কোন log line, কোন metric, কোন পরিবর্তন? তারপর নিজে যাচাই করুন, আর একবারে একটি জিনিস বদলান।

"Memory 1,769 MB করুন"-এর মতো পরামর্শ মাপা যায়। দিন 23-এর মতো আগে ও পরে মাপুন।

## Exam traps and keywords

| প্রশ্নে যা দেখবেন | যা ভাববেন |
| --- | --- |
| "Structured requirements before code" | Kiro spec |
| "The same rules in every AI suggestion" | Steering |
| "Run tests automatically when a file is saved" | Hook |
| "AI-generated IAM policy" | Review করুন, আর least privilege-এ নামিয়ে আনুন |
| "Generated tests pass, but errors reach production" | Requirement ধরে test করুন, সীমানা যাচাই করুন |
| "AI suggests a new package" | আছে কি না, উৎস, version ও দুর্বলতা যাচাই করুন |
| "Least effort to find an incident's cause" | CloudWatch investigations বা AWS Ops Agent |

- **ফাঁদ: test সবুজ বলে পরামর্শ নিজে থেকে গ্রহণ করা।** হয়তো ওই test-ও tool-টিই লিখেছে।
- **ফাঁদ: AI security scan-এর বদলি।** এটি তার সঙ্গে যোগ হয়।
- **ফাঁদ: production log একটি public chat-এ paste করা।** এটি ডেটা ফাঁস।
- **ফাঁদ: যে উত্তর একটি RAG system design করে।** একজন developer-এর দৈনন্দিন কাজের জন্য তা প্রায় সব সময়ই অতিরিক্ত।

## Hands-on lab

আপনি একটি assistant-এর পরামর্শ যাচাই করবেন। অনুমোদিত tool থাকলে তাকেও নিজের version লিখতে দিন। না থাকলে নিচের তৈরি উত্তরটি **mock workflow** হিসেবে ব্যবহার করুন। ল্যাবটি আপনার computer-এ চলে, কোনো খরচ নেই।

**Requirement:** `discount(total, code)` পূর্ণ cent নিয়ে কাজ করে। `SAVE10` code 10% কমায়, কিন্তু শুধু total 5,000 cent বা তার বেশি হলে। ফল একটি পূর্ণ সংখ্যা, নিচের দিকে round করা। Code-এ বড় ও ছোট হাতের অক্ষর আলাদা। ঋণাত্মক total হলে `ValueError` হয়।

- [ ] Assistant-এর code `discount.py` নামে save করুন:

```python
def discount(total, code):
    if code == "SAVE10":
        return total * 0.9
    return total
```

- [ ] তার test `test_ai.py` নামে save করুন:

```python
from discount import discount


def test_discount():
    assert discount(10000, "SAVE10") == 10000 * 0.9


def test_no_code():
    assert discount(10000, "") == 10000
```

- [ ] চালান:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install pytest pytest-cov
pytest --cov=discount test_ai.py
```

- [ ] দুটি test পাস করে, **100% coverage**-সহ। এগোনোর আগে code-কে requirement-এর সঙ্গে মিলিয়ে চারটি ভুল খুঁজুন।
- [ ] এবার requirement-টি test করুন। এটি `test_spec.py` নামে save করে `pytest test_spec.py` চালান:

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

- [ ] ছয়টির পাঁচটি ব্যর্থ হয়। সর্বনিম্ন সীমা, rounding, পূর্ণ সংখ্যা ও ঋণাত্মক total বাদ পড়েছে। প্রথম test-গুলো কেন টের পায়নি? (সেগুলো code-এর নিজের সূত্রই আবার লেখে।)
- [ ] নিজে `discount.py` ঠিক করুন, বা tool-কে করতে দিন, আর বদলানো প্রতিটি line পড়ুন:

```python
def discount(total, code):
    if total < 0:
        raise ValueError("total can't be negative")
    if code == "SAVE10" and total >= 5000:
        return total * 9 // 10
    return total
```

- [ ] `pytest` চালান। আটটি test-ই পাস করে। এবার `>=` বদলে `>` করে আবার চালান, আর দেখুন কোন test সীমাটি রক্ষা করে। তারপর আগের মতো করুন।
- [ ] শুধু **একটি order পড়ে** এমন function-এর জন্য assistant এই policy-ও দিয়েছে। সবচেয়ে ছোট সঠিক version লিখুন:

```json
{
  "Effect": "Allow",
  "Action": "dynamodb:*",
  "Resource": "*"
}
```

- [ ] মিলিয়ে দেখুন: ওই একটি table-এর ARN-এ `dynamodb:GetItem`।
- [ ] Pull request-এ যেমন লিখতেন, তেমন ছোট একটি যাচাইয়ের রেকর্ড লিখুন:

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

- [ ] পরিষ্কার করুন: `deactivate`, আর folder-টি মুছুন।

## Flashcards

- AI-এর লেখা code-এর দায়িত্ব কার? :: যে developer তা গ্রহণ করেন।
- Kiro spec-এর ধাপগুলো কী? :: Requirements, design ও tasks।
- Steering কী করে? :: Tool-কে project-এর স্থায়ী নিয়ম দেয়।
- Hook কী করে? :: নিজে থেকে একটি কাজ শুরু করে, যেমন ফাইল বদলানোর পরে।
- Code থেকে তৈরি test কেন ঝুঁকিপূর্ণ? :: Code ভুল হলেও সেটি যা করে, test তা-ই নিশ্চিত করে।
- 100% coverage কী প্রমাণ করে? :: শুধু প্রতিটি line চলেছে, ফল যাচাই হয়েছে তা নয়।
- পরামর্শ দেওয়া package-এ কী যাচাই করবেন? :: আছে কি না, উৎস, version ও জানা দুর্বলতা।
- AI-এর লেখা IAM policy নিয়ে কী করবেন? :: প্রয়োজনীয় action ও resource-এ নামিয়ে আনবেন।
- কী দিয়ে নিজে থেকে rollback শুরু হওয়া উচিত? :: পরিষ্কার সীমার একটি CloudWatch alarm।
- Prompt-এ কী কখনো থাকবে না? :: Secret, ব্যক্তিগত ডেটা, আর যে ডেটার জন্য tool অনুমোদিত নয়।
- Error নিয়ে AI-এর ব্যাখ্যাকে কীভাবে ধরবেন? :: প্রমাণ দরকার এমন একটি অনুমান হিসেবে।
- RAG architecture design করা কি DVA-C03-এর আওতায়? :: না।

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

একটি AI assistant একটি Lambda function ও তার IAM policy লেখে। Function একটি S3 bucket থেকে object পড়ে। Policy সব resource-এ `s3:*` allow করে। তৈরি করা সব test পাস করে।

Release-এর আগে developer-এর কী করা উচিত?

- A. Release করা, কারণ test পাস করেছে
- B. Policy-কে ওই bucket-এর object-এ `s3:GetObject`-এ সীমিত করা, আর code review করা
- C. Assistant-কে জিজ্ঞেস করা policy নিরাপদ কি না, আর তার উত্তর মেনে নেওয়া
- D. Policy-টি একটি permissions boundary-তে সরানো

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** AI-এর লেখা permission প্রায়ই অতিরিক্ত ব্যাপক হয়, আর পাস করা test তা দেখায় না। Developer সেগুলো প্রয়োজনে নামিয়ে আনেন। Assistant-এর নিজের মতামত স্বাধীন যাচাই নয়। একই বিষয়ের permissions boundary কিছুই সীমিত করত না।

</details>

## Question 2

**Domain:** Testing and Deployment
**Topic:** Generated tests

একটি team তাদের বর্তমান code থেকে AI tool দিয়ে unit test তৈরি করায়। Coverage 95%, তবু shipping খরচের হিসাবের error production-এ পৌঁছায়।

কোন পরিবর্তন test-গুলো সবচেয়ে বেশি (MOST) উন্নত করে?

- A. আবশ্যক coverage 100% করা
- B. Pipeline-এ একই test দুবার চালানো
- C. Unit test-এর বদলে load test ব্যবহার করা
- D. সীমানা-সহ লিখিত requirement থেকে test বানানো, আর code ভুল হলে সেগুলো ব্যর্থ হয় কি না দেখা

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Code থেকে আসা test তার ভুলগুলোই নিশ্চিত করে। কোনটি ঠিক, তা শুধু requirement বলে। Coverage চলা line গোনে, সঠিক ফল নয়। একই test আবার চালালে একই ফল আসে। Load test গতি মাপে।

</details>

## Question 3

**Domain:** Development with AWS Services
**Topic:** Development tools

একটি team চায় তাদের AI coding tool code তৈরির আগে review-র জন্য requirement ও design লিখুক। প্রতিটি session-এ সেটি team-এর coding নিয়মও মেনে চলবে।

কোন সমন্বয় মানানসই?

- A. Kiro-তে spec ও steering
- B. Amazon Bedrock Guardrails ও Knowledge Bases
- C. CloudWatch investigations ও alarm
- D. Cache-সহ AWS CodeBuild

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Spec-এ থাকে requirement, design ও task, আর steering স্থায়ী নিয়ম দেয়। Guardrail ও knowledge base আপনার বানানো model-ভিত্তিক application-এর বিষয়। CloudWatch investigations incident-এ সাহায্য করে। CodeBuild code build ও test করে।

</details>

## Question 4

**Domain:** Testing and Deployment
**Topic:** AI in the pipeline

একটি company চায় AI তাদের release দ্রুত করুক। একটি ভুল সিদ্ধান্ত সব customer-এর কাছে পৌঁছানো চলবে না।

কোন design সবচেয়ে ভালো (BEST)?

- A. Administrator অধিকার-সহ একটি AI agent প্রতিটি পরিবর্তন অনুমোদন ও deploy করে
- B. Release-এর পরে customer-দের মন্তব্য দেখে AI ঠিক করে roll back হবে কি না
- C. AI ঝুঁকির সারাংশ দেয়, একজন মানুষ অনুমোদন করেন, traffic ধীরে ধীরে সরে, আর একটি alarm roll back করে
- D. Pipeline যাতে না থামে, AI ব্যর্থ test বন্ধ করে দেয়

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** এখানে AI সিদ্ধান্তে সহায়তা করে, আর একজন মানুষ ও নির্দিষ্ট সীমা release নিয়ন্ত্রণ করে। Administrator অধিকার-সহ agent least privilege ভাঙে। Rollback-এর জন্য মন্তব্য অনেক ধীর ও অস্পষ্ট। ব্যর্থ test না থাকলে error সরাসরি production-এ যায়।

</details>

## Question 5

**Domain:** Troubleshooting and Optimization
**Topic:** AI-assisted error analysis

একটি alarm জানায় একটি serverless application-এ latency বাড়ছে। একজন developer AI-সহায়ক investigation ব্যবহার করেন, যা কারণ হিসেবে DynamoDB-তে একটি index না থাকার কথা বলে।

এরপর কোন দুটি ধাপ নেওয়া উচিত? (Select TWO.)

- A. Trace ও metric দিয়ে অনুমানটি যাচাই করা
- B. সঙ্গে সঙ্গে সব table-এ index তৈরি করা
- C. দ্বিতীয় মতামতের জন্য সম্পূর্ণ production log একটি public chatbot-এ পাঠানো
- D. Tool-কে নিজে থেকে production বদলানোর permission দেওয়া
- E. Template-এ পরিবর্তনটি করা, test environment-এ deploy করা, আর আগে ও পরের latency তুলনা করা

<details>
<summary>Answer</summary>

**Answer:** A, E

**Explanation:** Tool-এর উত্তর একটি অনুমান: আগে প্রমাণ, তারপর ছোট ও মাপা একটি পরিবর্তন। সব table-এ index কারণ ছাড়াই খরচ বাড়ায়। Production log-এ ব্যক্তিগত ডেটা থাকতে পারে। নিয়ন্ত্রণ ছাড়া production বদলায় এমন agent নতুন একটি ঝুঁকি।

</details>
