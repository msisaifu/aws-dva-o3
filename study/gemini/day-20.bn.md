# দিন 20: Testing strategy ও AI-র তৈরি test

**Domain:** Testing and Deployment (22%)

একটি AI tool এক মিনিটে পঞ্চাশটি test লিখতে পারে। পঞ্চাশটিই পাস করতে পারে, তবু গুরুত্বপূর্ণ কিছুই যাচাই না-ও হতে পারে। ভালো test কেমন, আজকের দিন তা নিয়ে, যাতে tool-কে দিয়ে লিখিয়েও ভরসা করতে পারেন।

## Objectives

- [ ] Serverless application-এর testing pyramid আঁকা
- [ ] কী mock করবেন আর কী AWS-এ test করবেন, ঠিক করা
- [ ] API Gateway-তে একটি mock integration তৈরি করা
- [ ] Local ও remote test-এ SAM CLI ব্যবহার করা
- [ ] AI tool-কে দিয়ে test লেখানো, আর তার মান যাচাই করা
- [ ] Pipeline-এ regression test স্বয়ংক্রিয় করা

## Core concepts

### Serverless application-এর pyramid

| স্তর | সংখ্যা | যা যাচাই করে | কোথায় |
| --- | --- | --- | --- |
| **End-to-end** (চূড়া) | অল্প | পুরো system জুড়ে একজন user-এর পথ | Deploy করা test stack |
| **Integration** (মাঝখান) | স্বাভাবিকের চেয়ে বেশি | Permission, event, query, configuration | Test stack-এ **আসল AWS service** |
| **Contract** (পাশে) | প্রতিটি interface-এর জন্য একটি | Request ও event-এর format | Build-এ |
| **Unit** (ভিত্তি) | অনেক | আপনার নিজের logic | আপনার computer-এ |

Serverless application-এ logic-এর অনেকটাই **configuration**: কে কাকে call করতে পারে, কোন event কী শুরু করে। তাই প্রচলিত application-এর চেয়ে মাঝখানটা চওড়া। সম্ভব হলেই AWS cloud-এ আসল service দিয়ে test করতে বলে।

### কী mock করব?

```flow
কী যাচাই করতে চান?
**আমার logic:** AWS mock করুন, নিজের computer-এ চালান | **Service-এর মধ্যের সংযোগ:** mock করবেন না, test stack ব্যবহার করুন
অন্য পক্ষ কি **তৈরি নয়**, বা প্রতিটি call-এ টাকা লাগে?
হ্যাঁ: mock ব্যবহার করুন, আর একটি contract test যোগ করুন | না: আসলটি ব্যবহার করুন
```

| Tool | যার জায়গা নেয় |
| --- | --- |
| Stubber, moto, `aws-sdk-client-mock` | Unit test-এ AWS SDK |
| DynamoDB Local | Query-র জন্য DynamoDB |
| **API Gateway mock integration** | তৈরি হয়নি এমন backend |
| `sam local` | Docker-এর ভেতরে Lambda runtime |
| Step Functions `TestState` | পুরো workflow, যখন একটি state যাচাই করতে চান |

### API Gateway mock integration

**REST API** কোনো backend ছাড়াই উত্তর দিতে পারে। এটি client developer-দের জন্য, CORS preflight request-এর জন্য, আর maintenance message-এর জন্য কাজে লাগে।

```yaml
/orders/{id}:
  get:
    responses:
      "200":
        description: A sample order
        content: {}
    x-amazon-apigateway-integration:
      type: mock
      requestTemplates:
        application/json: '{"statusCode": 200}'
      responses:
        default:
          statusCode: "200"
          responseTemplates:
            application/json: '{"id": "$input.params(''id'')", "status": "SENT"}'
```

- **Request template**-কে একটি `statusCode` ফেরত দিতেই হবে। কোন response যাবে, তা এটি ঠিক করে।
- **Response template**-এ থাকে নমুনা উত্তর।
- HTTP API-তে mock integration নেই।

### Contract test

Producer ও consumer format-এর একটি বর্ণনা ভাগ করে, যেমন একটি OpenAPI ফাইল বা JSON Schema। প্রত্যেকে নিজের build-এ সেটির সঙ্গে test করে। তাই field-এর নাম বদলালে ব্যর্থ হয় একটি build, গ্রাহক নয়।

Event-এর জন্য **EventBridge schema registry** schema রাখতে পারে। ঐচ্ছিক field যোগ করা নিরাপদ। Field সরানো বা নাম বদলানোর জন্য নতুন version লাগে।

### AI tool-এর লেখা test

| কাজ | AI যেভাবে সাহায্য করে | আপনি যা যাচাই করবেন |
| --- | --- | --- |
| Unit test | Case লেখে, সীমা ও error-এর জন্যও | Code ভুল হলে test কি **ব্যর্থ** হয়? |
| Integration test | প্রস্তুতি, test ও পরিষ্কার করা লেখে | Test stack ব্যবহার করে তো, কখনো production নয়? |
| Coverage | Test নেই এমন লাইন খুঁজে বের করে | নতুন test কি ফলাফল যাচাই করে? |
| ব্যর্থ build | Log-এর সারসংক্ষেপ করে ও কারণ প্রস্তাব করে | কারণটি কি ঠিক, নাকি শুধু test বদলানো হয়েছে? |
| Regression | ঠিক করা ভুলের জন্য test লেখে | ঠিক করার **আগে** কি এটি ব্যর্থ হয়েছিল? |

**Kiro** একটি spec-এর acceptance criteria থেকে test বানাতে পারে, আর একটি **hook** ফাইল সেভ করার পরে test শুরু করতে পারে। পুরোনো উপকরণে একই কাজে **Amazon Q Developer** দেখা যায়। AWS এর IDE plugin-এর support শেষ করছে 30 April 2027-এ।

তৈরি করা test-এর সাধারণ দুর্বলতা:

- Code **কী করে** তা-ই বর্ণনা করে, ভুলসহ, **কী করা উচিত** তা নয়। তাই tool-কে শুধু code নয়, requirement-ও দিন।
- এত কিছু mock করে যে শুধু mock-ই test হয়।
- গুরুত্বপূর্ণ কোনো assertion থাকে না, যেমন শুধু "খালি নয়"।
- বাস্তবের মতো ব্যক্তিগত ডেটা থাকে। বানানো ডেটা ব্যবহার করুন।

### Pipeline-এ regression test

```flow
**প্রতিটি commit:** CodeBuild-এ unit ও contract test, কয়েক মিনিটে
**Merge-এর পরে:** একটি test stack deploy, তারপর integration test
**Release-এর সময়:** একটি `BeforeAllowTraffic` hook নতুন version যাচাই করে
**প্রতি রাতে:** end-to-end ও load test
Production-এ কিছু ভাঙল? আগে এমন test লিখুন যা **ভুলটি দেখায়**, তারপর ঠিক করুন
```

মাঝে মাঝে ব্যর্থ হয় এমন test ঠিক করতে বা সরাতে হবে। মানুষ লাল build-এ অভ্যস্ত হয়ে গেলে pipeline কাউকে রক্ষা করে না।

### CLI cheat sheet

| লক্ষ্য | Command |
| --- | --- |
| নমুনা event তৈরি | `sam local generate-event s3 put > event.json` |
| Function একবার চালানো | `sam local invoke Orders -e event.json` |
| API চালানো | `sam local start-api` |
| Automated test-এর endpoint | `sam local start-lambda` |
| Variable ঠিক করা | `sam local invoke Orders --env-vars env.json` |
| Debugger যুক্ত করা | `sam local invoke Orders -d 5858` |
| AWS-এ invoke করা | `sam remote invoke Orders --stack-name dev --event-file event.json` |
| দ্রুত পরিবর্তন পাঠানো | `sam sync --watch --stack-name dev` |
| Log অনুসরণ করা | `sam logs --stack-name dev --tail` |
| Deploy না করেই REST API method যাচাই | `aws apigateway test-invoke-method` |
| Workflow-এর একটি state test করা | `aws stepfunctions test-state` |

## Exam traps and keywords

| প্রশ্নে যা দেখবেন | যা ভাববেন |
| --- | --- |
| "Clients need the API before the backend exists" | Mock integration |
| "Verify that the function can write to the table" | AWS-এ integration test |
| "Consumers broke after a field was renamed" | Contract test |
| "Generate unit tests quickly" | একটি AI coding tool, তারপর review |
| "Run tests automatically when a file is saved" | Kiro hook |
| "Make sure that a mistake never returns" | Pipeline-এ regression test |

- **ফাঁদ: `sam local` function-এর IAM role যাচাই করে।** এটি আপনার credentials ব্যবহার করে।
- **ফাঁদ: HTTP API-তে mock integration।** শুধু REST API-তে আছে।
- **ফাঁদ: AI-র তৈরি test প্রমাণ করে code ঠিক।** সেগুলো code-এর ভুলই আবার লিখতে পারে।
- **ফাঁদ: cloud-এ টাকা লাগে বলে শুধু `sam local` দিয়ে test করা।** Permission ও event এভাবে যাচাই করা যায় না।

## Hands-on lab

ইচ্ছে করে code ভেঙে দেখবেন, test-গুলো আদৌ ভালো কি না। এটি আপনার computer-এ চলে, কোনো খরচ নেই।

- [ ] এটি `discount.py` নামে সেভ করুন। **Requirement** হলো: AUD 100 বা তার বেশি order-এ 10% ছাড়, দাম কখনো শূন্যের নিচে নামে না, আর ঋণাত্মক total ফিরিয়ে দেওয়া হয়।

```python
def price(total):
    if total < 0:
        raise ValueError("total must not be negative")
    if total > 100:
        return round(total * 0.9, 2)
    return total
```

- [ ] শুধু code দেখেছে এমন একটি tool এই test-গুলো লিখেছে। `test_generated.py` নামে সেভ করে `pytest` দিয়ে চালান। সবগুলো পাস করে:

```python
from discount import price


def test_small_order():
    assert price(50) == 50


def test_boundary():
    assert price(100) == 100


def test_large_order():
    assert price(200) is not None
```

- [ ] Requirement-এর সঙ্গে মেলান। একটি test **একটি ভুলকে ঠিক বলে ধরে**, আর একটি প্রায় কিছুই যাচাই করে না। কোন দুটি?
- [ ] আরও ভালো test `test_requirement.py` নামে সেভ করুন। এগুলো এসেছে requirement থেকে:

```python
import pytest

from discount import price


@pytest.mark.parametrize("total, expected", [
    (0, 0),
    (99.99, 99.99),
    (100, 90),
    (200, 180),
])
def test_discount_from_100(total, expected):
    assert price(total) == expected


def test_refuses_negative_total():
    with pytest.raises(ValueError):
        price(-1)
```

- [ ] চালান। `test_discount_from_100` 100-এর জন্য ব্যর্থ হয়। `>=` দিয়ে code ঠিক করুন, আর ভুল তৈরি করা test-টি মুছুন।
- [ ] এটি `mutate.py` নামে সেভ করুন। এটি code-কে ছোট ছোট উপায়ে ভাঙে, আর দেখে আপনার test তা টের পায় কি না:

```python
import pathlib
import subprocess
import sys

FILE = pathlib.Path("discount.py")
CHANGES = [(">= 100", "> 100"), ("0.9", "0.8"), ("total < 0", "total < -5")]
original = FILE.read_text()

try:
    for old, new in CHANGES:
        assert old in original, f"{old} not found"
        FILE.write_text(original.replace(old, new))
        run = subprocess.run([sys.executable, "-B", "-m", "pytest", "-q", *sys.argv[1:]], capture_output=True)
        print(f"{old} -> {new}:", "noticed" if run.returncode == 1 else "NOT NOTICED")
finally:
    FILE.write_text(original)
```

- [ ] `python mutate.py test_requirement.py` চালান। তিনটি পরিবর্তনই ধরা পড়ে। তারপর এমন একটি ফাইল লিখুন যাতে শুধু 200-র test আছে আর তা বলে `is not None`, এবং তুলনা করুন।
- [ ] ঐচ্ছিক: নিজের একটি function-এর test লিখতে একটি AI coding tool-কে বলুন। তাকে requirement দিন, তারপর একই যাচাই চালান।
- [ ] পরিষ্কার করুন: folder-টি মুছুন।

## Flashcards

- Pyramid-এর কোন স্তরে সবচেয়ে বেশি test? :: Unit test।
- Serverless application-এ অনেক integration test লাগে কেন? :: তার logic-এর অনেকটাই configuration, যেমন permission ও event।
- কোন ধরনের API mock integration সমর্থন করে? :: REST API।
- Mock integration-এর request template-কে কী ফেরত দিতে হয়? :: একটি `statusCode`।
- Contract test কী ঠেকায়? :: Format বদলে consumer ভেঙে যাওয়া।
- `sam local start-lambda` কী দেয়? :: Automated test-এর জন্য একটি local Lambda endpoint।
- `sam remote invoke` কী test করে? :: AWS-এ deploy করা function।
- শুধু code দেখে লেখা test-এর মূল ঝুঁকি কী? :: সেগুলো code-এর ভুলকেই ঠিক বলে ধরে।
- Test-এর মান যাচাই করবেন কীভাবে? :: Code ভেঙে দেখুন, test ব্যর্থ হয় কি না।
- Regression test কখন লিখবেন? :: ভুল ঠিক করার আগে, যাতে তাকে ব্যর্থ হতে দেখেন।
- ফাইল সেভ করার পরে Kiro-তে কী test শুরু করতে পারে? :: একটি hook।
- User পৌঁছানোর আগে কোন hook নতুন Lambda version যাচাই করে? :: `BeforeAllowTraffic`

## Sources

- [Testing serverless functions](https://docs.aws.amazon.com/lambda/latest/dg/testing-guide.html)
- [Mock integrations](https://docs.aws.amazon.com/apigateway/latest/developerguide/how-to-mock-integration.html)
- [sam local invoke](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/using-sam-cli-local-invoke.html)
- [Automated tests with AWS SAM](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/serverless-sam-cli-using-automated-tests.html)
- [sam remote invoke](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/using-sam-cli-remote-invoke.html)
- [Step Functions TestState](https://docs.aws.amazon.com/step-functions/latest/dg/test-state-isolation.html)
- [EventBridge schemas](https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-schema.html)
- [Kiro hooks](https://kiro.dev/docs/hooks/)
- [Amazon Q Developer](https://docs.aws.amazon.com/amazonq/latest/qdeveloper-ug/what-is.html)
- [DVA-C03 Domain 3: testing and deployment](https://docs.aws.amazon.com/aws-certification/latest/developer-associate-03/developer-associate-03-domain3.html)

## Question 1

**Domain:** Testing and Deployment
**Topic:** Kinds of test

প্রতিটি release-এর পরে একটি Lambda function ব্যর্থ হয়, কারণ তার role-এ একটি permission নেই বা event source ভুলভাবে configure করা। প্রতিবারই সব unit test পাস করে।

Team-এর pipeline-এ কী যোগ করা উচিত?

- A. Mock-সহ আরও unit test
- B. বেশি coverage-এর লক্ষ্য
- C. Deploy করা একটি test stack-এ integration test
- D. `sam local invoke` দিয়ে test

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Permission ও event source শুধু AWS-এ থাকে, তাই সেখানকার test-ই তা যাচাই করতে পারে। যে অংশ ব্যর্থ হয়, mock ঠিক সেটিরই জায়গা নেয়। Coverage মাপে কোন লাইন চলেছে, configuration নয়। Local run function-এর role নয়, developer বা build-এর credentials ব্যবহার করে।

</details>

## Question 2

**Domain:** Testing and Deployment
**Topic:** AI-generated tests

একটি AI tool আগে থেকে থাকা একটি function-এর test লেখে। সবগুলো সঙ্গে সঙ্গে পাস করে। পরে গ্রাহকরা একটি ভুল হিসাব খুঁজে পান, যেটিকে একটি test ঠিক বলে বর্ণনা করেছে।

সবচেয়ে কার্যকরভাবে (MOST) এটি কী ঠেকাত?

- A. Requirement-এর ভিত্তিতে test, আর প্রত্যাশিত মানগুলোর review
- B. আরও বেশি সংখ্যক তৈরি করা test
- C. দ্রুততর একটি build machine
- D. একই test দুবার চালানো

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Code থেকে বানানো test তার ভুলই আবার লেখে। কোন ফলাফল ঠিক, তা বলে শুধু requirement। একই ধরনের বেশি test একই ভুল আবার করে। গতি বা কতবার চালানো হলো, তাতে test কী আশা করে তা বদলায় না।

</details>

## Question 3

**Domain:** Testing and Deployment
**Topic:** Mock integrations

একজন developer API Gateway-র একটি REST API-তে একটি mock integration যোগ করেন। Response template-এ সঠিক JSON থাকলেও প্রতিটি call internal server error দেয়।

সবচেয়ে সম্ভাব্য (MOST) কারণ কোনটি?

- A. Lambda function-এর timeout খুব কম
- B. API-র একটি usage plan লাগে
- C. Mock integration একটি VPC-তে deploy করতে হয়
- D. Request template কোনো `statusCode` ফেরত দেয় না

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Mock integration request template-এর status code দেখে response বেছে নেয়। সেটি না থাকলে API Gateway কোনো response খুঁজে পায় না। এখানে কোনো Lambda function নেই। Usage plan client-দের সীমা দেয়, আর key না থাকলে অন্য error আসে। Mock-এর সঙ্গে VPC-র কোনো সম্পর্ক নেই।

</details>

## Question 4

**Domain:** Testing and Deployment
**Topic:** Contract tests

দুটি team-এর একটির order service, অন্যটির shipping service। Order team তাদের event-এ একটি field-এর নাম বদলায়, আর shipping থেমে যায়। দুই team-এর নিজেদের test পাস করেছিল।

কোন ব্যবস্থা এটি সবচেয়ে আগে ধরে?

- A. প্রতি মাসে একটি load test
- B. Order service-এর build-এ ভাগ করা schema-র সঙ্গে একটি contract test
- C. Shipping queue-র দৈর্ঘ্যের ওপর একটি alarm
- D. প্রতিটি release-এর পরে হাতে যাচাই

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Contract test ব্যর্থ হয় build-এই, পরিবর্তন release হওয়ার আগে। Load test দেখে traffic, format নয়। Alarm বাজে গ্রাহক ক্ষতিগ্রস্ত হওয়ার পরে। হাতে যাচাই হয় দেরিতে, আর ভুলে যাওয়া সহজ।

</details>

## Question 5

**Domain:** Testing and Deployment
**Topic:** Regression tests

একটি team একটি গুরুতর ভুল ঠিক করেছে। তারা নিশ্চিত হতে চায়, হাতে কোনো কাজ ছাড়াই এই ভুল আর কখনো production-এ পৌঁছাবে না।

কোন দুটি ধাপ দরকার? (Select TWO.)

- A. এমন একটি test লেখা, যা পুরোনো code-এ ব্যর্থ হয় ও নতুন code-এ পাস করে
- B. ভুলটি wiki-তে লিখে রাখা
- C. Function-এর memory বাড়ানো
- D. প্রতিটি commit-এ CodeBuild-এ test চালানো, আর ব্যর্থ হলে pipeline থামানো
- E. স্বয়ংক্রিয় deployment বন্ধ করা

<details>
<summary>Answer</summary>

**Answer:** A, D

**Explanation:** Test প্রমাণ করে যে সে ভুলটি চেনে, আর কারও মনে রাখা ছাড়াই pipeline তা চালায়। Wiki-র পাতা কাজ করে শুধু মানুষ পড়লে। Logic-এর ভুলের সঙ্গে memory-র সম্পর্ক নেই। স্বয়ংক্রিয় deployment না থাকলে হাতের কাজ বাড়ে, কমে না।

</details>
