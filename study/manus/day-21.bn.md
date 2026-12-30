# দিন 21: তৃতীয় সপ্তাহের deployment পুনরালোচনা

**Domain:** Testing and Deployment (22%)

আজ কোনো নতুন service নেই। আপনি 50টি deployment প্রশ্নের উত্তর দেবেন, সময় ধরে প্রথম পূর্ণ test দেবেন, আর খালি ফাইল থেকে একটি deployment আবার বানাবেন। সময় ধরা test-টিই সবচেয়ে জরুরি, কারণ সেটি আপনার জ্ঞানের পাশাপাশি চাপের মধ্যে কাজ করার ধরনও দেখায়।

## Objectives

- [ ] 50টি testing ও deployment প্রশ্ন শেষ করা এবং অন্তত 70% স্কোর করা
- [ ] 130 মিনিটে 65 প্রশ্নের একটি মিশ্র test শেষ করা, আর অন্তত 70% স্কোর করা
- [ ] প্রতিটি ভুলের জন্য চারটি কারণের একটি ঠিক করা
- [ ] Tutorial ছাড়া একটি infrastructure-as-code deployment আবার বানানো
- [ ] Scenario-র একটি বাক্য থেকে deployment strategy বেছে নেওয়া

## আজকের পরিকল্পনা

```flow
নোট ছাড়া testing ও deployment-এর **50টি প্রশ্ন**
Screen থেকে দূরে **সত্যিকারের বিরতি**
একবারে **65টি মিশ্র প্রশ্ন**, 130 মিনিটের timer-সহ
**প্রতিটি ভুল** চারটি কারণের একটিতে সাজান
খালি folder থেকে deployment **আবার বানান**
```

এক দিনে বেশি মনে হলে আবার বানানোর কাজটি আগামীকাল সকালে নিন। সময় ধরা test-টি ভাগ করবেন না। দুই ভাগে দিলে মনোযোগের অনুশীলন হয় না।

### সময় ধরা test-এর গতি

| যত সময় গেছে | যে প্রশ্নে পৌঁছানো উচিত |
| --- | --- |
| 30 মিনিট | 17 |
| 60 মিনিট | 34 |
| 90 মিনিট | 51 |
| 110 মিনিট | 65, প্রথম দফা শেষ |
| 130 মিনিট | দাগানো সব প্রশ্ন দেখা শেষ |

এই গতিতে প্রতি প্রশ্নে প্রায় 1 মিনিট 45 সেকেন্ড লাগে। দাগানো প্রশ্নের জন্য 20 মিনিট থাকে। কোনো প্রশ্নে আড়াই মিনিটের বেশি লাগলে সবচেয়ে ভালো মনে হওয়া উত্তরটি দিন, প্রশ্নটি দাগান, আর এগিয়ে যান। খালি উত্তর সব সময়ই ভুল, আর অনুমানে কোনো ক্ষতি নেই।

### ভুলের চারটি কারণ

| কারণ | যেভাবে চিনবেন | যা করবেন |
| --- | --- | --- |
| **জ্ঞান** | তথ্যটি জানতেন না, বা দুটি service গুলিয়ে ফেলেছেন | একটি flashcard বানান, আর ওই বিষয়ের ল্যাব আবার করুন |
| **শব্দ** | বিষয়টি জানতেন, কিন্তু LEAST, FIRST বা "without changing code"-এর মতো শব্দ চোখ এড়িয়েছে | শব্দটি লিখে রাখুন। Option পড়ার আগে চাহিদাটি নিজের ভাষায় বলুন |
| **হিসাব** | পদ্ধতি ঠিক ছিল, সংখ্যা ভুল | কাগজে একই ধরনের আরও পাঁচটি করুন |
| **সময় ব্যবস্থাপনা** | তাড়াহুড়ো করেছেন, বা আর ফিরে আসেননি | প্রথম দফার অনুশীলন করুন, আর আরও আগে প্রশ্ন দাগান |

অনুমানে ঠিক হওয়া উত্তরও দাগান। ভাগ্যে মেলা উত্তর হলো জ্ঞানের এমন একটি ফাঁক, যার জন্য এখনো নম্বর কাটা যায়নি।

## সংক্ষেপে তৃতীয় সপ্তাহ

### কোন deployment strategy?

| Scenario-তে যা বলা | যা বেছে নেবেন |
| --- | --- |
| "Test with 10% of users first, then the rest" | Canary |
| "Shift traffic in equal steps" | Linear |
| "Two full environments, and switch back at once" | Blue/green |
| "Replace a few tasks at a time, without extra infrastructure" | Rolling |
| "Fastest, and a short outage is fine" | All at once |
| "Release the code now, turn the feature on later" | AWS AppConfig-এ feature flag |

### কোন tool?

| যা দরকার | যা বেছে নেবেন |
| --- | --- |
| Code build, test ও package করা | CodeBuild, `buildspec.yml`-সহ |
| Traffic সরানো ও roll back করা | CodeDeploy, একটি AppSpec ফাইল-সহ |
| Source, build ও deployment জোড়া দেওয়া | CodePipeline |
| Private package রাখা | CodeArtifact |
| Container image রাখা | Amazon ECR |
| অল্প লাইনে serverless resource বর্ণনা করা | AWS SAM |
| Programming language-এ infrastructure বর্ণনা করা | AWS CDK |

### ব্যর্থ হলে কী হয়?

| ব্যর্থতা | AWS যা করে | আগে যা দেখবেন |
| --- | --- | --- |
| Stack তৈরি ব্যর্থ | Roll back করে, আর যা তৈরি করেছিল তা মুছে দেয় | শেষটি নয়, **প্রথম** ব্যর্থ event |
| Stack update ব্যর্থ | শেষ কার্যকর অবস্থায় ফেরে | প্রথম ব্যর্থ event |
| Rollback-ও ব্যর্থ | `UPDATE_ROLLBACK_FAILED` | কারণটি ঠিক করুন, তারপর rollback চালিয়ে যান |
| CodeDeploy-এর alarm বেজে ওঠে | শেষ ভালো revision আবার deploy করে, একটি **নতুন** deployment হিসেবে | Alarm-এর metric |
| ECS deployment কখনো healthy হয় না | চেষ্টা চালিয়ে যায়, যদি **circuit breaker** চালু না থাকে | Stopped task ও service event |
| Pipeline-এর একটি stage ব্যর্থ | সেখানেই থামে। পরের stage শুরু হয় না | ব্যর্থ action-এর log |

### যেসব হিসাব অনুশীলন করা দরকার

| প্রশ্ন | পদ্ধতি |
| --- | --- |
| Rolling update-এর সময় কতটি task চলে? | Desired count × minimum ও maximum percent। 4টি task, 50% ও 200% হলে 2 থেকে 8-এর মধ্যে |
| Canary-তে কত সময় লাগে? | `Canary10Percent5Minutes`: 10% সঙ্গে সঙ্গে, আর বাকি 90% 5 মিনিট পরে |
| Linear release-এ কত সময় লাগে? | `Linear10PercentEvery1Minute`: 10%-এর দশটি ধাপ, মাঝে 9টি অপেক্ষা, তাই প্রায় 9 মিনিট |
| একটি function-এর কত concurrency দরকার? | সেকেন্ডে request × সেকেন্ডে গড় duration। 200 × 0.3 = 60 |
| 2.5 KB item-এর জন্য কত write unit? | পরের 1 KB পর্যন্ত বাড়িয়ে নিন: প্রতি write-এ 3 unit |
| 6 KB item-এর জন্য কত read unit? | পরের 4 KB পর্যন্ত বাড়িয়ে নিন: strongly consistent হলে 2 unit, eventually consistent হলে 1 |

## Exam traps and keywords

ডান দিকের কলাম ঢেকে নিজেকে যাচাই করুন।

| প্রশ্নে যা দেখবেন | যা ভাববেন |
| --- | --- |
| "Preview what an update will change" | Change set |
| "Someone changed the resource by hand" | Drift detection |
| "Keep the database when the stack is deleted" | `DeletionPolicy: Retain`, বা `Snapshot` |
| "Validate the new version before it gets any traffic" | `BeforeAllowTraffic` hook |
| "Deploy the same image to test and production" | একবার build করুন, তারপর একই artifact এগিয়ে দিন |
| "A person must confirm the release" | Manual approval action |
| "Tests without calling AWS" | SDK-কে mock বা stub করুন |

- **ফাঁদ: production-এ image tag হিসেবে `latest`।** কী চলছে তা বোঝা যায় না, নির্ভরযোগ্যভাবে roll back-ও করা যায় না। আলাদা tag বা digest ব্যবহার করুন।
- **ফাঁদ: production-এর জন্য দ্বিতীয়বার build।** তাতে ভিন্ন dependency থাকতে পারে। Test করা artifact-টিই এগিয়ে দিন।
- **ফাঁদ: approval ধাপ release-এর পরের error খুঁজে পায়।** এটি আগে ঘটে। পরে কী হয়, তা শুধু alarm দেখে।
- **ফাঁদ: নতুন Lambda version নিজে থেকেই traffic পায়।** Alias-কে সেটির দিকে নির্দেশ করতে হবে।

## Hands-on lab

একটি **খালি folder** থেকে দিন 16-এর deployment আবার বানান। সব tutorial বন্ধ করুন। Official resource reference দেখা যাবে, কারণ কাজের সময়ও আপনি সেটি দেখতে পারেন। 90 মিনিটের timer দিন।

> **খরচ:** এই মাপে ছোট একটি serverless stack-এর খরচ প্রায় শূন্য। শেষে মুছে ফেলুন।

- [ ] একটি function, একটি API, একটি table ও environment-এর নামের একটি parameter-সহ template লিখুন।
- [ ] Function-কে শুধু ওই একটি table-এ access দিন।
- [ ] ধীরে ধীরে deployment ও একটি error alarm-সহ alias যোগ করুন।
- [ ] Template validate করুন, তারপর একটি **change set** তৈরি করে চালানোর আগে পড়ুন।
- [ ] একই template দুবার deploy করুন, `test` ও `prod` হিসেবে। এর কিছুই একটি environment-এ বাঁধা থাকবে না।
- [ ] ইচ্ছা করে একটি update নষ্ট করুন, যেমন ভুল memory size দিয়ে। প্রথম ব্যর্থ event খুঁজে জোরে জোরে ব্যাখ্যা করুন।
- [ ] Console-এ হাতে একটি setting বদলান, তারপর drift detection দিয়ে খুঁজে বের করুন।
- [ ] ব্যর্থ হয় এমন একটি version release করুন, আর দেখুন alarm কীভাবে পুরোনোটি ফিরিয়ে আনে।
- [ ] যে যে লাইন খুঁজে দেখতে হয়েছে, লিখে রাখুন। ওই তালিকাই আগামীকালের শুরুর অনুশীলন।
- [ ] দুটি stack-ই মুছুন। `Retain` policy-র কারণে কিছু থেকে গেছে কি না, দেখুন।

### শেষ করুন

- [ ] Claude Code-এ `/mock-exam 50 testing and deployment` চালান।
- [ ] 65 প্রশ্নের test-এর জন্য `/mock-exam full` চালান, আর নিজের 130 মিনিটের timer চালু করুন।
- [ ] প্রতিটি ভুল ও প্রতিটি অনুমান error log-এ যোগ করুন, চারটি কারণের একটি-সহ।
- [ ] কারণগুলো গুনুন। সবচেয়ে বড় দলটি ঠিক করবে এই সপ্তাহে আগে কী অনুশীলন করবেন।
- [ ] কোনো একটি test-এ 70%-এর কম? দিন 23-এর আগে সবচেয়ে দুর্বল দুটি বিষয় আবার করুন। এখনই আরেকটি পূর্ণ test দেবেন না।

## Flashcards

- প্রতিটি প্রশ্নের জন্য কত সময় থাকে? :: গড়ে দুই মিনিট: 65টি প্রশ্নের জন্য 130 মিনিট।
- ভুলের চারটি কারণ কী কী? :: জ্ঞান, শব্দ, হিসাব ও সময় ব্যবস্থাপনা।
- Update কী বদলাবে, কী দিয়ে দেখা যায়? :: Change set।
- CloudFormation-এর বাইরে করা পরিবর্তন কী খুঁজে পায়? :: Drift detection।
- Stack ব্যর্থ হলে কোন event আগে পড়বেন? :: প্রথম ব্যর্থ event। পরেরগুলো প্রায়ই শুধু তার ফল।
- CodeDeploy কীভাবে roll back করে? :: শেষ ভালো revision আবার deploy করে, একটি নতুন deployment হিসেবে।
- `Canary10Percent5Minutes` কী করে? :: 10% traffic সঙ্গে সঙ্গে সরায়, আর বাকিটা 5 মিনিট পরে।
- কোন strategy সমান ধাপে traffic সরায়? :: Linear।
- কখনো healthy হয় না এমন ECS deployment কী থামায়? :: Deployment circuit breaker, বা একটি alarm।
- একবার build করে অনেকবার deploy কেন? :: তাহলে production-এ ঠিক সেটিই চলে, যা আপনি test করেছেন।
- নতুন version traffic পাওয়ার আগে কোন hook চলে? :: `BeforeAllowTraffic`
- Lambda concurrency কীভাবে অনুমান করবেন? :: সেকেন্ডে request × সেকেন্ডে গড় duration।

## Sources

- [Exam guide for DVA-C03](https://docs.aws.amazon.com/aws-certification/latest/developer-associate-03/developer-associate-03.html)
- [Exam guide: testing and deployment domain](https://docs.aws.amazon.com/aws-certification/latest/developer-associate-03/developer-associate-03-domain3.html)
- [Redeploy and roll back with CodeDeploy](https://docs.aws.amazon.com/codedeploy/latest/userguide/deployments-rollback-and-redeploy.html)
- [Troubleshooting CloudFormation](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/troubleshooting.html)
- [Detecting drift](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/using-cfn-stack-drift.html)
- [Understanding Lambda concurrency](https://docs.aws.amazon.com/lambda/latest/dg/lambda-concurrency.html)
