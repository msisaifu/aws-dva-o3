# দিন 17: CodeCommit-এর বিকল্প, CodeBuild ও artifact ব্যবস্থাপনা

**Domain:** Testing and Deployment (22%)

গতকাল নিজের computer থেকে deploy করেছেন। আজ কাজটি করে একটি পরিষ্কার machine: সে code আনে, dependency install করে, test চালায়, আর এমন একটি package রেখে যায় যার ওপর সবাই ভরসা করতে পারে।

## Objectives

- [ ] Commit থেকে deployment পর্যন্ত ধাপগুলোর নাম বলা
- [ ] Source code কোথায় রাখবেন তা বেছে নেওয়া, আর AWS-এর সঙ্গে যুক্ত করা
- [ ] Test, report, cache ও artifact-সহ একটি `buildspec.yml` লেখা
- [ ] লিখে না রেখে build-কে তার secret দেওয়া
- [ ] AWS CodeArtifact কীসের জন্য, ব্যাখ্যা করা
- [ ] একটি build কেন ব্যর্থ হলো, খুঁজে বের করা

## Core concepts

### Commit থেকে deployment

```flow
**Source:** GitHub, GitLab, Bitbucket বা CodeCommit-এ একটি commit pipeline শুরু করে
**Build:** CodeBuild install, test ও package করে
**Artifact:** package যায় S3-তে, বা image যায় ECR-এ
**Deploy:** CodeDeploy, CloudFormation বা Amazon ECS সেই একই package ছাড়ে
```

**একবার build করুন, অনেকবার deploy করুন।** Test ও production একই artifact পায়। শুধু configuration আলাদা, আর তা আসে Parameter Store, AWS AppConfig বা stack parameter থেকে।

### Source কোথায় থাকে

| | যেভাবে যুক্ত হয় |
| --- | --- |
| GitHub, GitLab, Bitbucket | একটি **AWS CodeConnections** connection। Console-এ একবার অনুমোদন করেন, আর pipeline-এ কোনো token জমা থাকে না। |
| AWS CodeCommit | IAM। বাইরের কোনো account লাগে না। |
| Amazon S3 | **Versioning** চালু আছে এমন bucket |

**CodeCommit সম্পর্কে:** 2024 সালের জুলাইয়ে AWS নতুন গ্রাহকদের জন্য এটি বন্ধ করে। **2025 সালের নভেম্বরে আবার চালু হয়েছে**, পূর্ণ support-সহ। অনেক course এখনো বলে এটি আর নেই। এটি DVA-C03-র service-এর তালিকায় নেই, কিন্তু repository, branch ও tag আছে।

### AWS CodeBuild

**CodeBuild** প্রতিটি build-এর জন্য নতুন একটি container চালু করে, আর যতক্ষণ চলে তার খরচ নেয়। দেখাশোনার মতো কোনো server নেই। Source-এর root-এ থাকা **`buildspec.yml`** ফাইল বলে দেয় কী করতে হবে:

| অংশ | যা থাকে |
| --- | --- |
| `env` | `variables`, `parameter-store`, `secrets-manager`, `exported-variables` |
| `phases` | `install`, `pre_build`, `build`, `post_build` |
| `reports` | Console-এ দেখানোর জন্য test-এর ফলাফল ও coverage |
| `artifacts` | Build-এর পরে যে ফাইল রাখতে হবে |
| `cache` | পরের বার আবার ব্যবহারের folder |

- কোনো command error ফেরত দিলে তার phase থেমে যায়।
- **`build`** ব্যর্থ হলেও **`post_build` চলে**। তাই কিছু publish করার আগে `post_build`-এ `CODEBUILD_BUILD_SUCCEEDING` দেখতে হবে। `install` বা `pre_build` ব্যর্থ হলে build শেষ হয়ে যায়।
- `build` ব্যর্থ হওয়ার পরেও CodeBuild **artifact upload করার চেষ্টা করে**। তাই test-এর পরেই package বানান, যাতে upload করার মতো কিছু না থাকে।
- `finally`-র command phase-এর শেষে চলে, phase সফল হোক বা না হোক।
- CodeBuild কাজের কিছু variable দেয়, যেমন `CODEBUILD_RESOLVED_SOURCE_VERSION` (commit ID) ও `CODEBUILD_BUILD_NUMBER`।

### Variable ও secret

| ধরন | কোথায় | কে দেখতে পায় |
| --- | --- | --- |
| সাধারণ setting | `env: variables` | Source বা project পড়তে পারে এমন সবাই |
| Setting ও সাধারণ secret | `env: parameter-store` | Build-এর শুরুতে আনা হয় |
| Password ও key | `env: secrets-manager` | Build-এর শুরুতে আনা হয় |

- এগুলো পড়তে **CodeBuild service role**-এর permission লাগে। CloudWatch Logs, artifact bucket ও build যা যা ব্যবহার করে, সেগুলোরও লাগে।
- CodeBuild log-এ এই মানগুলো `***` দিয়ে লুকায়। তবু কোনো script অন্য রূপে ছাপিয়ে ফেলতে পারে, তাই কখনো echo করবেন না।
- যে মানুষ বা pull request buildspec বদলাতে পারে, সে role-টিও ব্যবহার করতে পারে। অবিশ্বস্ত code-এর build-কে প্রায় কোনো permission নেই এমন role দিন।

### Cache ও report

- **S3 cache:** সব build machine-এর মধ্যে ভাগ করা। যে dependency folder ধীরে download হয়, তার জন্য ভালো।
- **Local cache:** build machine-এই থাকে। দ্রুততর, কিন্তু পরের বার খালি থাকতে পারে। এর mode হলো source, custom ও **Docker layer** cache।
- **Test report** JUnit XML ও Cucumber JSON-এর মতো format নেয়, আর প্রবণতা দেখায়। **30 দিন** পরে মেয়াদ শেষ হয়। রাখতে চাইলে S3-তে export করুন।

CodeBuild-এর ভেতরে container image বানাতে project-এ **privileged mode** লাগে।

### AWS CodeArtifact

**CodeArtifact** হলো package-এর private ভাণ্ডার: npm, PyPI, Maven, NuGet ও আরও কিছু।

| শব্দ | অর্থ |
| --- | --- |
| Domain | প্রতিষ্ঠানের ভাগ করা storage ও encryption key |
| Repository | নিজস্ব address-সহ package-এর একটি সংগ্রহ |
| **Upstream** | এরপর খোঁজা হয় এমন আরেকটি repository |
| External connection | npmjs বা PyPI-র মতো public registry-র সঙ্গে যোগ |

```flow
`npm install` আপনার **repository**-তে খোঁজে
Package কি সেখানে আছে?
হ্যাঁ: ফেরত দেয় | না: **upstream** repository-তে খোঁজে
Upstream সেটি **npmjs** থেকে আনে, আর একটি কপি রাখে
```

- `aws codeartifact login --tool npm` package manager ঠিক করে দেয়। Token default-এ **12 ঘণ্টা** থাকে।
- সুবিধা: private package, public package উধাও হলেও থেকে যাওয়া কপি, আর team কী ব্যবহার করতে পারবে তার নিয়ন্ত্রণ।

| ভাণ্ডার | যার জন্য |
| --- | --- |
| **CodeArtifact** | অন্য code যে package-এর ওপর নির্ভর করে |
| **Amazon ECR** | Container image |
| **Amazon S3** | Build-এর ফলাফল, যেমন একটি .zip ফাইল |

## Exam traps and keywords

| প্রশ্নে যা দেখবেন | যা ভাববেন |
| --- | --- |
| "Run tests and package on each commit" | CodeBuild |
| "File that defines build commands" | `buildspec.yml` |
| "Speed up builds that download many packages" | Cache |
| "Password needed during the build" | Buildspec-এ `secrets-manager` |
| "Share private npm packages between teams" | CodeArtifact |
| "Docker command fails in CodeBuild" | Privileged mode |
| "`AccessDenied` during a build" | CodeBuild service role |

- **ফাঁদ: `post_build` শুধু সফল build-এর পরে চলে।** `build` ব্যর্থ হলেও চলে।
- **ফাঁদ: production-এর জন্য আবার build করা।** যে artifact test করেছেন, সেটিই এগিয়ে দিন।
- **ফাঁদ: image-এর জন্য CodeArtifact।** সেটি ECR।
- **ফাঁদ: CodeBuild-এ `appspec.yml`।** ওই ফাইলটি CodeDeploy-এর।

## Hands-on lab

ছোট machine-এ কয়েকটি ছোট build-এর খরচ বড়জোর কয়েক US cent, আর তার কিছুটা free tier-এ পড়তে পারে।

- [ ] দিন 15 ও 16-র project নিন: `template.yaml`, `src/app.py` ও `test_app.py`। একটি খালি `src/requirements.txt` যোগ করুন।
- [ ] এটি `buildspec.yml` নামে সেভ করুন:

```yaml
version: 0.2

env:
  variables:
    AWS_DEFAULT_REGION: ap-southeast-2

phases:
  install:
    runtime-versions:
      python: 3.13
    commands:
      - pip install aws-sam-cli boto3 "moto[dynamodb]" pytest pytest-cov
  pre_build:
    commands:
      - sam validate --lint
  build:
    commands:
      - PYTHONPATH=src pytest --junitxml=reports/tests.xml --cov=app
      - sam build
      - sam package --resolve-s3 --output-template-file packaged.yaml
  post_build:
    commands:
      - '[ "$CODEBUILD_BUILD_SUCCEEDING" = "1" ] || exit 1'
      - echo "Packaged commit $CODEBUILD_RESOLVED_SOURCE_VERSION"

reports:
  tests:
    files: [tests.xml]
    base-directory: reports
    file-format: JUNITXML

artifacts:
  files: [packaged.yaml]

cache:
  paths:
    - /root/.cache/pip/**/*
```

- [ ] আগে নিজের computer-এ একই command চালান। যে build এখানে ব্যর্থ, তা CodeBuild-এও ব্যর্থ হবে, শুধু আরও ধীরে।
- [ ] Source-এর জন্য একটি bucket তৈরি করুন, versioning চালু করুন, আর project-টি `source.zip` হিসেবে upload করুন। Artifact-এর জন্য দ্বিতীয় একটি bucket তৈরি করুন।
- [ ] Console-এ S3 source, এখনকার একটি Amazon Linux image, artifact bucket ও S3 cache দিয়ে একটি CodeBuild project তৈরি করুন। Service role তাকেই তৈরি করতে দিন।
- [ ] একটি build শুরু করুন। `AccessDenied` দিয়ে থামলে দেখুন কোন action নেই, আর role-এ **শুধু সেটিই** যোগ করুন। `sam package`-এর SAM bucket-এ access লাগে।
- [ ] Test report, artifact ও প্রতিটি phase-এর সময় খুঁজে বের করুন।
- [ ] ইচ্ছে করে একটি test নষ্ট করুন, source আবার upload করুন, আর build শুরু করুন। দেখুন কোনো artifact publish হয়নি।
- [ ] একটি ভালো build দুবার চালান, আর cache-সহ ও cache ছাড়া `install`-এর সময় তুলনা করুন।
- [ ] পরিষ্কার করুন: project, তার report, role ও log group এবং দুটি bucket-ই মুছুন। দিন 18-র জন্য source রেখে দিন।

## Flashcards

- কোন ফাইল CodeBuild-কে বলে কী করতে হবে? :: `buildspec.yml`
- Buildspec-এর চারটি phase কী? :: `install`, `pre_build`, `build` ও `post_build`।
- `build` ব্যর্থ হলে কি `post_build` চলে? :: হ্যাঁ। আগে `CODEBUILD_BUILD_SUCCEEDING` দেখুন।
- কোন role একটি build-কে AWS permission দেয়? :: CodeBuild service role।
- Build নিরাপদে password পায় কীভাবে? :: Secrets Manager থেকে, `env: secrets-manager` দিয়ে।
- Container image বানাতে CodeBuild-এর কী লাগে? :: Privileged mode।
- CodeBuild test report কত দিন থাকে? :: 30 দিন, যদি না S3-তে export করেন।
- CodeArtifact কী রাখে? :: Software package, যেমন npm ও PyPI package।
- Upstream repository কী? :: প্রথমটিতে package না থাকলে CodeArtifact যে repository-তে খোঁজে।
- CodeArtifact token default-এ কতক্ষণ থাকে? :: 12 ঘণ্টা।
- CodeCommit কি নতুন গ্রাহকদের জন্য খোলা? :: হ্যাঁ, 2025 সালের নভেম্বর থেকে আবার।
- একবার build করে অনেকবার deploy কেন? :: যাতে production ঠিক সেই package-ই পায় যা test করা হয়েছে।

## Sources

- [Buildspec reference](https://docs.aws.amazon.com/codebuild/latest/userguide/build-spec-ref.html)
- [Build phase transitions](https://docs.aws.amazon.com/codebuild/latest/userguide/view-build-details-phases.html)
- [Environment variables in builds](https://docs.aws.amazon.com/codebuild/latest/userguide/build-env-ref-env-vars.html)
- [Build caching](https://docs.aws.amazon.com/codebuild/latest/userguide/build-caching.html)
- [Test reports](https://docs.aws.amazon.com/codebuild/latest/userguide/test-reporting.html)
- [CodeArtifact concepts](https://docs.aws.amazon.com/codeartifact/latest/ug/codeartifact-concepts.html)
- [CodeArtifact tokens](https://docs.aws.amazon.com/codeartifact/latest/ug/tokens-authentication.html)
- [Upstream repositories](https://docs.aws.amazon.com/codeartifact/latest/ug/repos-upstream.html)
- [CodeCommit returns to general availability](https://aws.amazon.com/blogs/devops/aws-codecommit-returns-to-general-availability/)
- [Connections in CodePipeline](https://docs.aws.amazon.com/codepipeline/latest/userguide/connections.html)

## Question 1

**Domain:** Testing and Deployment
**Topic:** Buildspec phases

একটি build তার test চালায় `build` phase-এ, আর `post_build`-এ Amazon S3-তে package upload করে। একটি test ব্যর্থ হওয়ার পরেও bucket-এ নতুন package দেখা যায়।

Developer-এর কী করা উচিত?

- A. Test-গুলো `artifacts` section-এ সরানো
- B. Local cache চালু করা
- C. `post_build`-এ upload-এর আগে build সফল হচ্ছে কি না দেখা
- D. ফাইলটির নাম বদলে `appspec.yml` করা

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Build phase ব্যর্থ হলেও শেষ phase চলে, তাই CodeBuild যে variable দেয় সেটি দেখতে হবে। Artifacts section ফাইলের তালিকা দেয়, কিছু চালায় না। Cache শুধু গতিতে প্রভাব ফেলে। অন্য ফাইলের নামটি CodeDeploy-এর।

</details>

## Question 2

**Domain:** Security
**Topic:** Build secrets

একটি build-এর একটি private service-এর token লাগে। Token-টি এখন project-এ সাধারণ environment variable হিসেবে আছে, আর একজন reviewer console-এ তা দেখে ফেলেছেন।

সবচেয়ে নিরাপদ (MOST) সমাধান কোনটি?

- A. Token AWS Secrets Manager-এ রাখা, buildspec-এ তার উল্লেখ করা, আর service role-কে পড়তে দেওয়া
- B. Token-টি Base64 দিয়ে encode করে buildspec-এ রাখা
- C. Token একটি private branch-এ commit করা
- D. প্রতিবার build শুরুর সময় token-টি parameter হিসেবে দেওয়া

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Buildspec-এ থাকে শুধু secret-এর নাম, আর access নিয়ন্ত্রিত ও রেকর্ড করা হয়। পুরোনো token-ও বদলানো উচিত। Base64 এমন encoding যা যে কেউ উল্টাতে পারে। Private branch token-কে history-তে রেখে দেয়। শুরুতে দেওয়া parameter build-এর বিবরণে দেখা যায়।

</details>

## Question 3

**Domain:** Testing and Deployment
**Topic:** CodeArtifact

পাঁচটি team নিজেদের Python package ভাগাভাগি করে। PyPI থেকে কোনো public package সরে গেলেও তারা চায় build চলতে থাকুক।

কোন সমাধানে সবচেয়ে কম (LEAST) operational effort লাগে?

- A. একটি Amazon EC2 instance-এ PyPI server
- B. প্রতিটি Git repository-তে সব package-এর কপি
- C. প্রতিটি package-এর জন্য একটি Amazon ECR repository
- D. একটি CodeArtifact repository, যার upstream PyPI-র সঙ্গে যুক্ত

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** CodeArtifact private package রাখে, আর ব্যবহার করা public package-এর কপিও রাখে। নিজের server update ও backup করতে হয়। প্রতিটি repository-তে কপি রাখলে সেগুলো পুরোনো ও বড় হয়ে যায়। ECR container image রাখে।

</details>

## Question 4

**Domain:** Troubleshooting and Optimization
**Topic:** Build speed

প্রতিটি build একই 400 MB dependency download করে, তাতে চার মিনিট লাগে। Build চলে আলাদা আলাদা build machine-এ, কয়েক ঘণ্টা পর পর।

কোন পরিবর্তন সবচেয়ে নির্ভরযোগ্যভাবে (MOST) build-এর সময় কমায়?

- A. Build-এর timeout বাড়ানো
- B. Dependency folder-এর জন্য একটি Amazon S3 cache
- C. একটি local source cache
- D. দ্বিতীয় একটি `install` phase

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** S3-র cache প্রতিটি build machine পায়, কয়েক ঘণ্টা পরেও। Timeout বাড়ালে গতি বদলায় না। Local cache একটি machine-এ থাকে এবং কয়েক ঘণ্টা পরে প্রায়ই আর থাকে না, আর source mode শুধু Git-এর ডেটা রাখে। Buildspec-এ install phase একটিই।

</details>

## Question 5

**Domain:** Testing and Deployment
**Topic:** Container builds

একটি CodeBuild project-কে একটি container image বানিয়ে Amazon ECR-এ push করতে হবে। Build ব্যর্থ হয় "Cannot connect to the Docker daemon" দিয়ে। সেটি ঠিক করার পরে push ফিরিয়ে দেওয়া হয়।

কোন দুটি পরিবর্তন দরকার? (Select TWO.)

- A. Project-এ privileged mode চালু করা
- B. Image-টি CodeArtifact package হিসেবে রাখা
- C. Test report চালু করা
- D. Service role-কে ECR repository-তে push করার permission দেওয়া
- E. একটি `appspec.yml` ফাইল যোগ করা

<details>
<summary>Answer</summary>

**Answer:** A, D

**Explanation:** Docker daemon শুধু privileged mode-এ চলে, আর push ব্যবহার করে service role-এর permission। CodeArtifact package রাখে, image নয়। Report test-এর ফলাফল দেখায়। শেষ ফাইলটি একটি CodeDeploy deployment বর্ণনা করে।

</details>
