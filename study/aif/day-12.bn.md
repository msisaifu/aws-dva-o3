# দিন 12: Generative AI-এর জন্য AWS service

**Domain:** Fundamentals of GenAI (24%)

AWS-এর অনেক generative AI service আছে, আর সেগুলোর নাম প্রায়ই বদলায়। পরীক্ষার প্রশ্নটি সহজ: এই প্রয়োজনে কোনটি মানায়? আজ আপনি একটি ধারণা দিয়ে এগুলো সাজাতে শিখবেন, আর তা হলো আপনি নিজে কতটা তৈরি ও পরিচালনা করতে চান।

## Objectives

- [ ] Exam guide-এর প্রতিটি generative AI service কীসের জন্য, তা এক বাক্যে বলা
- [ ] তৈরি assistant, Amazon Bedrock ও Amazon SageMaker AI-এর মধ্যে বেছে নেওয়া
- [ ] Strands Agents ও Amazon Bedrock AgentCore আলাদা করা
- [ ] Service-এর পুরোনো ও নতুন নাম চেনা
- [ ] AWS generative AI service-এর ছয়টি সুবিধা ব্যাখ্যা করা

## Core concepts

### নিয়ন্ত্রণের তিনটি স্তর

রাতের খাবারের কথা ভাবুন। আপনি restaurant-এ যেতে পারেন, আধা-প্রস্তুত উপকরণ এনে রান্না করতে পারেন, কিংবা নিজেই সবজি ফলাতে পারেন। প্রতি ধাপে নিয়ন্ত্রণ বাড়ে, কাজও বাড়ে।

```flow
আপনার কী দরকার?
তৈরি assistant **ব্যবহার করুন**: Amazon Quick, Kiro, AWS Transform | তৈরি model-এর ওপর app বা agent **বানান**: Amazon Bedrock, AgentCore | Model ও তার hosting **নিয়ন্ত্রণ করুন**: Amazon SageMaker AI, JumpStart
প্রয়োজন মেটায় এমন সবচেয়ে managed option বেছে নিন
```

### তৈরি assistant: বানাতে হয় না, ব্যবহার করুন

| Service | কে ব্যবহার করেন | কী করে |
| --- | --- | --- |
| **Amazon Quick** | ব্যবসার কর্মীরা | Company-র ডেটা থেকে উত্তর দেয়, dashboard বানায়, গবেষণা করে, আর নিয়মিত কাজ স্বয়ংক্রিয় করে |
| **Kiro** | Software developer | AI agent দিয়ে code-এর পরিকল্পনা, লেখা, test ও review করে |
| **AWS Transform** | যেসব team পুরোনো system আধুনিক করে | Mainframe, VMware ও অন্য server, আর .NET application migrate ও আধুনিক করতে সাহায্য করে |

**Amazon Quick** এসেছে Amazon QuickSight থেকে। Dashboard-এর অংশটির নাম এখন Quick Sight, আর এটি Quick-এর ভেতরের একটি feature। অন্যগুলো হলো automation-এর জন্য Quick Flows ও Quick Automate, company-র জ্ঞানের জন্য Quick Index, আর উৎসসহ report-এর জন্য Quick Research।

**Kiro** editor-এ, command line-এ ও browser-এ চলে। এর একটি পরিচিত feature হলো **spec**: Kiro আগে requirements, design ও task-এর তালিকা লেখে, তারপর code লেখে।

**AWS Transform** বড় প্রকল্পে AI agent ব্যবহার করে: পুরোনো system বোঝে, স্থানান্তরের পরিকল্পনা করে, আর তা করতে সাহায্য করে। গুরুত্বপূর্ণ ধাপগুলো মানুষ অনুমোদন করেন।

> **নাম।** Exam guide-এ লেখা *Amazon Quick*। বর্তমান user guide-এ লেখা *AWS Quick*, আর AWS-এর কিছু page-এ এখনো *Amazon Quick Suite* লেখা। তিনটি একই service।

### Amazon Bedrock: তৈরি model-এর ওপর বানান

**Amazon Bedrock** একটি fully managed, serverless service। এই একটি service-ই Amazon ও অন্য company-র foundation model দেয়। আপনাকে server সামলাতে হয় না। On-demand ব্যবহারে যত token ব্যবহার করেন তার দাম দেন, আর application বসে থাকলে কোনো খরচ নেই।

| Bedrock-এর feature | কাজ | বিস্তারিত |
| --- | --- | --- |
| **Knowledge Bases** | নিজের document থেকে উত্তর দেওয়া (RAG) | দিন 16 |
| **Guardrails** | ক্ষতিকর content, বিষয় ও ব্যক্তিগত ডেটা filter করা | দিন 23 |
| **Model evaluation** | নিজের উদাহরণে model তুলনা করা | দিন 21 |
| **Prompt management** | Prompt সংরক্ষণ, version ও পুনর্ব্যবহার | দিন 19 |
| **Model customisation** | নিজের ডেটা দিয়ে model fine-tune করা, বা distil করা: ছোট একটি model-কে বড় model-এর মতো উত্তর দিতে শেখানো | দিন 20 |
| **Flows** | Prompt, model ও service চোখে দেখে যুক্ত করা | |

**Amazon Nova** হলো Amazon-এর নিজের foundation model-এর পরিবার, আর Bedrock-এ তা পাওয়া যায়। একেক Nova model একেক কাজ করে: text, ছবি ও video পড়ে, কথায় কথোপকথন চালায়, বা embeddings বানায়। যেসব model ছবি ও video বানাত (Nova Canvas ও Nova Reel), সেগুলো 30 সেপ্টেম্বর 2026-এ বন্ধ হয়েছে। পার্থক্যটি মনে রাখুন: **Nova একটি model পরিবার, আর Bedrock সেই service** যার মাধ্যমে আপনি model call করেন। 2026 সালের ডিসেম্বরে Amazon coding ও agent-এর জন্য Amazon Ergo নামে আরেকটি model যোগ করেছে। বর্তমান exam guide-এ এর নাম নেই।

### Agent: Strands Agents ও AgentCore

Agent কী, তা দিন 10-এ আছে। Agent বানাতে দুটি জিনিস সাহায্য করে:

| | Strands Agents | Amazon Bedrock AgentCore |
| --- | --- | --- |
| এটি কী? | একটি **open-source SDK**, অর্থাৎ code library | একটি **managed AWS platform** |
| কীসের জন্য? | Agent-এর logic লেখা: model, prompt ও tool | Agent বড় পরিসরে নিরাপদে চালানো ও monitor করা |
| কোথায় চলে? | আপনার code যেখানে চলে | AWS-এ |
| অন্যটি কি লাগে? | না | না। যেকোনো framework ও যেকোনো model-এর সঙ্গে কাজ করে। |

দুটি একসঙ্গে ভালো মানায়: Strands দিয়ে agent লিখুন, আর AgentCore-এ চালান।

AgentCore-এর আলাদা আলাদা অংশ আছে, যেগুলো একা বা একসঙ্গে ব্যবহার করা যায়: **Runtime** agent চালায়, **Memory** মনে রাখে, **Gateway** API-কে agent-এর tool বানায়, **Identity** access নিয়ন্ত্রণ করে, **Policy** নিয়মের সঙ্গে tool call মিলিয়ে দেখে, আর **Observability** দেখায় agent কী করেছে।

> **পুরোনো course**-এ *Agents for Amazon Bedrock* শেখানো হয়। Feature-টির নাম এখন Amazon Bedrock Agents Classic, আর 30 জুলাই 2026 থেকে এটি নতুন গ্রাহকের জন্য বন্ধ। নতুন agent-এর জন্য AWS AgentCore ব্যবহারের পরামর্শ দেয়।

### SageMaker AI ও JumpStart: model নিয়ন্ত্রণ করুন

**Amazon SageMaker AI** সেসব team-এর জন্য, যারা নিজেরা model তৈরি, train, customise ও host করে। Instance আপনি বাছেন, নিয়ন্ত্রণ অনেক বেশি, কাজও বেশি।

**SageMaker JumpStart** হলো SageMaker AI-এর ভেতরের একটি hub। এতে pre-trained model থাকে, যা কয়েক ধাপে evaluate, fine-tune ও deploy করা যায়। এরপর model আপনার নিজের account-এর endpoint-এ চলে। তাই সাধারণত instance যতক্ষণ চলে ততক্ষণের দাম দিতে হয়, request না এলেও।

### Bedrock নাকি SageMaker AI?

| প্রশ্ন | Bedrock | SageMaker AI ও JumpStart |
| --- | --- | --- |
| Infrastructure কে সামলায়? | AWS | আপনার বাছা instance AWS চালায় |
| সাধারণত কীসের দাম | Token | Instance-এর সময় |
| Hosting-এর ওপর নিয়ন্ত্রণ | কম | বেশি |
| সবচেয়ে মানায় | Application-এ দ্রুত generative AI যোগ করতে | Bedrock-এ নেই এমন model, বা গভীর customisation |
| Team-এর দক্ষতা | Application development | Machine learning |

### এ কাজে AWS service কেন?

| সুবিধা | অর্থ |
| --- | --- |
| **Accessibility** | API দিয়ে অনেক model পাওয়া যায়, প্রতিটি company-র সঙ্গে আলাদা চুক্তি লাগে না |
| **Lower barrier to entry** | Machine learning বিশেষজ্ঞ ছাড়াই team শুরু করতে পারে |
| **Efficiency** | AWS infrastructure চালায়, তাই আপনার team পণ্য নিয়ে কাজ করে |
| **Cost-effectiveness** | যতটুকু ব্যবহার ততটুকু দাম, hardware কিনতে হয় না |
| **Speed to market** | কয়েক দিন বা সপ্তাহে প্রথম version, কারণ model আগে থেকেই আছে |
| **Meeting business objectives** | লক্ষ্য অনুযায়ী model ও feature বাছা বা বদলানো যায় |

এসব সুবিধা থাকলেই প্রতিটি প্রকল্প সস্তা বা ভালো হয় না। পরিষ্কার লক্ষ্য, উপযুক্ত ডেটা ও খরচের সীমা তবু লাগে।

## Exam traps and keywords

| প্রশ্নে যা দেখবেন | যা ভাববেন |
| --- | --- |
| "Several foundation models through an API, no servers" | Amazon Bedrock |
| "Pre-trained models in a hub, deploy to our own endpoint" | SageMaker JumpStart |
| "Train and host our own model with full control" | Amazon SageMaker AI |
| "Business users, dashboards, company data, no code" | Amazon Quick |
| "Developers, code, specs, IDE" | Kiro |
| "Modernise mainframe, VMware or .NET" | AWS Transform |
| "Open-source SDK for building agents" | Strands Agents |
| "Run agents securely at scale, any framework" | Amazon Bedrock AgentCore |
| "Amazon's own foundation models" | Amazon Nova |

- **ফাঁদ: উত্তরে Amazon Q।** পুরোনো উপকরণে Amazon Q Business ও Amazon Q Developer আছে। Q Business নতুন গ্রাহকের জন্য বন্ধ, আর AWS Quick দেখায়। Q Developer-এ নতুন sign-up বন্ধ, এর IDE plugin শেষ হবে 30 এপ্রিল 2027-এ, আর AWS Kiro দেখায়।
- **ফাঁদ: AgentCore শুধু Strands বা Bedrock model-এর সঙ্গে চলে।** এটি যেকোনো framework ও যেকোনো model-এর সঙ্গে চলে।
- **ফাঁদ: Kiro ও Transform একই।** Kiro দৈনন্দিন development-এ সাহায্য করে। Transform বড় পুরোনো system সরায় ও আধুনিক করে।
- **ফাঁদ: JumpStart আলাদা একটি model provider।** এটি SageMaker AI-এর একটি feature।

## Hands-on lab

এটি প্রায় 25 মিনিটের কাগজ-কলমের অনুশীলন।

- [ ] নিচের নমুনা উত্তর ঢেকে রাখুন।
- [ ] এই বারোটি প্রয়োজনের প্রতিটির পাশে একটি service বা feature লিখুন:

| নং | প্রয়োজন |
| ---: | --- |
| 1 | একটি web app কয়েকটি company-র foundation model call করে, আর কেউ server সামলাতে চায় না |
| 2 | একজন sales manager company-র ডেটা নিয়ে প্রশ্ন করেন ও একটি dashboard পান |
| 3 | একজন developer চান AI agent requirements থেকে পরিকল্পনা ও code বানাক |
| 4 | একটি bank তার mainframe application আধুনিক করতে চায় |
| 5 | একজন developer Python-এ agent লেখার জন্য open-source library চান |
| 6 | একটি agent তৈরি আছে, এখন memory ও monitoring-সহ হাজারো user-এর জন্য নিরাপদে চালাতে হবে |
| 7 | Data scientist-রা নিজেদের model train করতে ও তার hosting নিয়ন্ত্রণ করতে চান |
| 8 | একটি team pre-trained model ঘেঁটে দেখে একটি নিজের endpoint-এ deploy করতে চায় |
| 9 | একটি app-এর Amazon-এর নিজের multi-modal model দরকার |
| 10 | একটি chat assistant-কে company-র নিজের document থেকে উত্তর দিতে হবে |
| 11 | একটি chat assistant যেন বিনিয়োগের পরামর্শ নিয়ে কথা না বলে |
| 12 | একটি team বাছাইয়ের আগে নিজের উদাহরণে দুটি model তুলনা করতে চায় |

- [ ] উত্তর মিলিয়ে দেখুন। যেগুলো ভুল হয়েছে চিহ্নিত করুন, যেগুলোতে দ্বিধা হয়েছে সেগুলোও।
- [ ] প্রতিটি চিহ্নিত উত্তরের জন্য এই ধাঁচে একটি বাক্য লিখুন: "এটি ___, ___ নয়, কারণ ___।"
- [ ] চিহ্নিত service-গুলো আপনার error log-এ যোগ করুন।

**নমুনা উত্তর**

| নং | Service | যে শব্দে সিদ্ধান্ত হয় |
| ---: | --- | --- |
| 1 | Amazon Bedrock | কয়েকটি company-র model, server নেই |
| 2 | Amazon Quick | ব্যবসার user, company-র ডেটা, dashboard |
| 3 | Kiro | Developer, পরিকল্পনা ও code |
| 4 | AWS Transform | আধুনিক করা, mainframe |
| 5 | Strands Agents | Open-source library |
| 6 | Amazon Bedrock AgentCore | চালানো, নিরাপত্তা, বড় পরিসর, memory, monitoring |
| 7 | Amazon SageMaker AI | Train, hosting নিয়ন্ত্রণ |
| 8 | SageMaker JumpStart | Pre-trained model ঘাঁটা, নিজের endpoint |
| 9 | Amazon Nova, Bedrock-এর মাধ্যমে | Amazon-এর নিজের model |
| 10 | Bedrock Knowledge Bases | নিজের document |
| 11 | Bedrock Guardrails | একটি বিষয়ে কথা বলা যাবে না |
| 12 | Bedrock model evaluation | নিজের উদাহরণে তুলনা |

বাক্যটির একটি ভালো উদাহরণ: "6 নম্বরটি AgentCore, Strands Agents নয়, কারণ agent আগেই লেখা আছে, দরকার এটি চালানো।"

## Flashcards

- Amazon Bedrock কী? :: একটি fully managed, serverless service, যা অনেক company-র foundation model ও তার ওপর বানানোর tool দেয়।
- Amazon Nova কী? :: Amazon-এর নিজের foundation model-এর পরিবার, যা Bedrock-এ পাওয়া যায়।
- SageMaker JumpStart কী? :: SageMaker AI-এর একটি hub, যেখানে pre-trained model evaluate, fine-tune ও deploy করা যায়।
- কখন Bedrock-এর বদলে SageMaker AI বাছবেন? :: যখন model train করতে হবে, বা model ও তার hosting-এ গভীর নিয়ন্ত্রণ লাগবে।
- Amazon Quick কীসের জন্য? :: ব্যবসার user-দের জন্য: company-র ডেটা থেকে উত্তর, dashboard, গবেষণা ও automation।
- Kiro কীসের জন্য? :: Developer-দের জন্য: AI agent দিয়ে code-এর পরিকল্পনা, লেখা, test ও review।
- AWS Transform কীসের জন্য? :: Mainframe, VMware ও .NET-এর মতো পুরোনো system migrate ও আধুনিক করা।
- Strands Agents কী? :: Agent লেখার একটি open-source SDK।
- Amazon Bedrock AgentCore কী? :: যেকোনো framework ও model-এর agent deploy, চালানো ও monitor করার managed platform।
- নতুন গ্রাহক Bedrock Agents Classic-এর বদলে কী ব্যবহার করবেন? :: Amazon Bedrock AgentCore।
- "Lower barrier to entry" মানে কী? :: Machine learning বিশেষজ্ঞ বা নিজের hardware ছাড়াই team শুরু করতে পারে।
- Bedrock কেন speed to market বাড়ায়? :: Model আগে থেকেই call করার জন্য তৈরি, তাই আগে train বা host করতে হয় না।

## Sources

- [Exam guide: Fundamentals of GenAI](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/ai-practitioner-01-domain2.html)
- [Exam guide: in-scope services](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/aif-01-in-scope-services.html)
- [Choosing a generative AI service](https://docs.aws.amazon.com/decision-guides/latest/generative-ai-on-aws-how-to-choose/guide.html)
- [What is Amazon Bedrock?](https://docs.aws.amazon.com/bedrock/latest/userguide/what-is-bedrock.html)
- [Amazon models in Bedrock](https://docs.aws.amazon.com/bedrock/latest/userguide/model-cards-amazon.html)
- [Bedrock Agents Classic maintenance mode](https://docs.aws.amazon.com/bedrock/latest/userguide/agents-classic-maintenance-mode.html)
- [What is Amazon Nova 2?](https://docs.aws.amazon.com/nova/latest/nova2-userguide/what-is-nova-2.html)
- [What is Amazon Bedrock AgentCore?](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/what-is-bedrock-agentcore.html)
- [Strands Agents documentation](https://strandsagents.com/docs/)
- [What is AWS Quick?](https://docs.aws.amazon.com/quick/latest/userguide/what-is.html)
- [Kiro documentation](https://kiro.dev/docs/)
- [What is AWS Transform?](https://docs.aws.amazon.com/transform/latest/userguide/what-is-service.html)
- [SageMaker JumpStart](https://docs.aws.amazon.com/sagemaker/latest/dg/studio-jumpstart.html)
- [Amazon Q Developer IDE plugins: end of support](https://docs.aws.amazon.com/amazonq/latest/qdeveloper-ug/q-developer-ide-end-of-support.html)

## Question 1

**Domain:** Fundamentals of GenAI
**Topic:** Amazon Bedrock

একটি ছোট company তার web application-এ text-এর সারাংশ যোগ করতে চায়। কয়েকটি company-র foundation model পরখ করে দেখতে চায়। তাদের কোনো machine learning engineer নেই, আর তারা server সামলাতে চায় না।

কোন AWS service এই শর্তগুলো পূরণ করে?

- A. Amazon SageMaker AI
- B. Amazon EC2
- C. Amazon Bedrock
- D. AWS Transform

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Bedrock serverless, আর অনেক company-র foundation model দেয়। SageMaker AI-তে নিয়ন্ত্রণ বেশি, কিন্তু team-কেই model endpoint বাছতে, deploy করতে ও চালাতে হতো। EC2-তে company-কে server ও model-এর software সামলাতে হতো। AWS Transform পুরোনো system আধুনিক করে, application-কে বাছার মতো model দেয় না।

</details>

## Question 2

**Domain:** Fundamentals of GenAI
**Topic:** Agents on AWS

একটি team open-source framework দিয়ে একটি agent লিখেছে। এখন তাদের এমন একটি managed AWS service দরকার, যা হাজারো user-এর জন্য agent-টি নিরাপদে চালাবে, session আলাদা রাখবে, আর agent কী করেছে তা দেখাবে।

Team-এর কোন service ব্যবহার করা উচিত?

- A. Amazon Bedrock AgentCore
- B. Strands Agents
- C. Amazon Nova
- D. Kiro

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** AgentCore হলো agent চালানো ও monitor করার managed platform, আর এটি যেকোনো framework নেয়। Strands Agents হলো agent লেখার library, অথচ এই agent আগেই লেখা। Nova একটি model পরিবার। Kiro developer-দের software লিখতে সাহায্য করে, company-র agent তার user-দের জন্য host করে না।

</details>

## Question 3

**Domain:** Fundamentals of GenAI
**Topic:** AI assistants

একটি finance বিভাগের কর্মীরা সাধারণ ভাষায় company-র ডেটা নিয়ে প্রশ্ন করতে, ফল dashboard-এ দেখতে, আর একটি সাপ্তাহিক report স্বয়ংক্রিয় করতে চান। তাঁরা code লেখেন না।

কোন service সবচেয়ে ভালো (BEST) মানায়?

- A. Kiro
- B. Amazon SageMaker JumpStart
- C. Strands Agents
- D. Amazon Quick

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Quick ব্যবসার user-দের জন্য তৈরি assistant, যাতে dashboard, company-র ডেটা থেকে উত্তর ও automation আছে। Kiro software developer-দের জন্য। JumpStart যে model দেয়, কাউকে তা deploy করে তার ওপর বানাতে হয়। Strands Agents একটি code library, আর এই user-রা code লেখেন না।

</details>

## Question 4

**Domain:** Fundamentals of GenAI
**Topic:** SageMaker JumpStart

একটি data science team একটি catalogue থেকে pre-trained open-source model বাছতে, সেটি fine-tune করতে, আর নিজেদের বাছা instance type-এর endpoint-এ deploy করতে চায়।

AWS-এর কোনটি এই শর্তগুলো পূরণ করে?

- A. Amazon Quick
- B. Amazon SageMaker JumpStart
- C. Amazon Bedrock Guardrails
- D. AWS Transform

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** JumpStart হলো SageMaker AI-এর model hub, যেখানে team একটি pre-trained model fine-tune করে নিজের নিয়ন্ত্রণের endpoint-এ deploy করতে পারে। Quick ব্যবসার user-দের assistant। Guardrails prompt ও উত্তর filter করে। Transform পুরোনো system migrate ও আধুনিক করার জন্য।

</details>

## Question 5

**Domain:** Fundamentals of GenAI
**Topic:** Advantages of AWS GenAI services

চারজন application developer-এর একটি start-up প্রতিযোগীদের আগে একটি লেখার assistant চালু করতে চায়। শুরুতে টাকা কম, আর কত user আসবেন তা জানা নেই। Start-up on-demand দামে Amazon Bedrock বেছে নেয়।

এই পছন্দে start-up কোন দুটি (TWO) সুবিধা পায়? (Select TWO.)

- A. Model-এর প্রতিটি উত্তর সঠিক হওয়ার নিশ্চয়তা
- B. প্রতিটি model-এর training data-র মালিকানা
- C. তৈরি model-এর কারণে বাজারে আসার সময় কমে
- D. Model যে server-এ চলে তার ওপর পূর্ণ নিয়ন্ত্রণ
- E. আগে hardware না কিনে যতটুকু ব্যবহার ততটুকুর দাম

<details>
<summary>Answer</summary>

**Answer:** C, E

**Explanation:** Model আগে থেকেই call করার জন্য তৈরি, তাই team তাড়াতাড়ি চালু করতে পারে, আর on-demand দাম আসল ব্যবহারের সঙ্গে চলে। কোনো service সঠিক উত্তরের নিশ্চয়তা দেয় না। Model ব্যবহার করলে তার training data-র মালিকানা পাওয়া যায় না। Bedrock-এ hosting AWS সামলায়, তাই server-এর ওপর নিয়ন্ত্রণ ঠিক সেই জিনিস যা start-up পায় না।

</details>
