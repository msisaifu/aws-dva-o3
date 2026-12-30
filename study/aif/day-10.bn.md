# দিন 10: Context engineering ও agentic AI

**Domain:** Fundamentals of GenAI (24%)

একটি model জানে শুধু training-এ যা শিখেছে আর request-এর সঙ্গে আপনি যা পাঠান। কী পাঠাবেন, তা ঠিক করে **context engineering**। **Agentic AI** আরও এক ধাপ এগোয়: model নিজে কাজও বেছে নিতে পারে এবং একটি লক্ষ্যের দিকে এগোতে পারে। Exam guide-এর version 1.2-তে দুটি বিষয়েরই নাম আছে, কিন্তু অনেক পুরোনো course-এ এগুলো নেই।

## Objectives

- [ ] Context window-তে কী থাকে ও বেশি দিলেই কেন ভালো নয়, তা ব্যাখ্যা করা
- [ ] AI agent কী, আর chatbot ও নির্দিষ্ট workflow থেকে এর পার্থক্য কী, তা বলা
- [ ] Tool use, memory management ও workflow orchestration বর্ণনা করা
- [ ] সাধারণ multi-agent pattern ও যোগাযোগের উপায়গুলো চেনা
- [ ] Model Context Protocol (MCP) কী কাজে লাগে, তা ব্যাখ্যা করা

## Core concepts

### Context engineering

একটি উত্তরের জন্য model যা কিছু বিবেচনায় নিতে পারে, তার সবটাই **context window**। একটি টেবিল ভাবুন: শুধু টেবিলে রাখা কাগজই ব্যবহার করা যায়, আর টেবিলের আকার নির্দিষ্ট।

**Context engineering** মানে সেই টেবিলের জন্য সঠিক সময়ে সঠিক তথ্য বেছে নেওয়া।

| কী থাকে | একটি travel assistant-এর উদাহরণ |
| --- | --- |
| **নির্দেশ** | "You help staff book travel. Follow the travel policy." |
| **User-এর অনুরোধ** | "I need to be in Perth on Tuesday." |
| **কথোপকথনের history** | যাত্রী আগেই সকালের flight বেছে নিয়েছেন |
| **খুঁজে আনা তথ্য** | নীতিমালার hotel নিয়ে লেখা অংশ |
| **Tool-এর বর্ণনা ও ফলাফল** | Flight খোঁজার একটি tool, আর তার খুঁজে পাওয়া flight |
| **Memory** | এই যাত্রী aisle seat পছন্দ করেন |

সবকিছু পাঠিয়ে দিই না কেন?

- **মান:** অনেক অপ্রয়োজনীয় তথ্যের ভিড়ে জরুরি তথ্য হারিয়ে যেতে পারে। পুরোনো বা পরস্পরবিরোধী লেখাও model-কে ভুল পথে নেয়।
- **খরচ:** প্রতিটি input token-এর দাম দিতে হয়।
- **গতি:** বেশি token process করতে বেশি সময় লাগে।
- **সীমা:** window-এর একটি সর্বোচ্চ আকার আছে।

সাধারণ কৌশলগুলো হলো শুধু প্রাসঙ্গিক অংশ খুঁজে আনা, পুরোনো message-এর সারাংশ করা, মেয়াদ পেরোনো তথ্য বাদ দেওয়া, আর দরকার হলে তবেই কোনো tool বা document load করা।

| | Prompt engineering | Context engineering |
| --- | --- | --- |
| প্রশ্ন | নির্দেশটি কীভাবে লিখব? | Model-এর এখন কোন তথ্য থাকা উচিত? |
| কী কী পড়ে | Prompt-এর লেখা | Prompt, history, document, tool ও memory |

Prompt engineering হলো context engineering-এর একটি অংশ। Prompt-এর কৌশল আছে দিন 18-তে।

### Agent কী

**AI agent** হলো এমন software, যা একটি লক্ষ্য পায়, কোন ধাপ নেবে তা ঠিক করে, tool ব্যবহার করে ও ফলাফল যাচাই করে। লক্ষ্য ঠিক করে মানুষ, পরের কাজ বেছে নেয় agent। এভাবে কাজ করা system-এর সাধারণ নাম **agentic AI**।

```flow
**লক্ষ্য**: "AU$900-এর মধ্যে Perth-এর একটি trip book করো"
**ভাবা**: model পরের ধাপ ঠিক করে
**কাজ করা**: একটি tool চায়, যেমন flight খোঁজা
**দেখা**: tool-এর ফলাফল পড়ে
শেষ হয়নি: আবার **ভাবা**-য় ফিরুন | শেষ: **উত্তর** দিন | অনিশ্চিত বা ঝুঁকিপূর্ণ: **মানুষকে জিজ্ঞেস করুন**
```

| | Chatbot | নির্দিষ্ট workflow | Agent |
| --- | --- | --- | --- |
| ধাপ কে বেছে নেয়? | সাধারণত ধাপ একটিই: উত্তর দেওয়া | Developer, আগে থেকেই | Model, কাজ করতে করতে |
| কিসে ভালো | প্রশ্ন ও উত্তর | প্রতিবার একই প্রক্রিয়া | যে কাজের ধাপ বদলায় |
| দুর্বলতা | নিজে কাজ করতে পারে না | অপ্রত্যাশিত কিছু সামলাতে পারে না | কম অনুমানযোগ্য, খরচ ও ঝুঁকি বেশি |

ধাপ কখনো না বদলালে নির্দিষ্ট workflow সস্তা, আর test করাও সহজ। ব্যবসায় এই বাছাই নিয়ে আলোচনা দিন 17-তে।

### Tool, memory ও orchestration

**Tool use** থাকলে agent লেখার বাইরেও কাজ করতে পারে। একটি tool database-এ খুঁজতে, API call করতে বা code চালাতে পারে। Model নিজে tool চালায় না। এটি নির্দিষ্ট মান দিয়ে tool **চায়**, আর application তা চালিয়ে ফল ফেরত দেয়। Permission যাচাই করবেন ঠিক সেখানেই।

**Memory management** ঠিক করে agent কী মনে রাখবে। Application আবার না পাঠালে model এক request থেকে আরেক request-এ সব ভুলে যায়।

| | Short-term memory | Long-term memory |
| --- | --- | --- |
| কতদিন থাকে | একটি session | অনেক session |
| কী রাখে | সর্বশেষ message ও ফলাফল | পছন্দ, তথ্য ও সারাংশ |
| উদাহরণ | "What about tomorrow?" আগের প্রশ্নটির কথা বলে | "Prefers an aisle seat" |

**Workflow orchestration** ধাপগুলোর সমন্বয় করে: কোনটির পর কোনটি, কী একসঙ্গে চলবে, error-এর পর কী হবে, আর কখন একজন মানুষের অনুমোদন লাগবে।

### কয়েকটি agent একসঙ্গে

একটি agent-এর tool ও নির্দেশ বেশি হয়ে গেলে সেটি গুলিয়ে ফেলতে পারে। **Multi-agent system** প্রতিটি agent-কে একটি বিশেষ কাজ ও নিজের context দেয়।

| Pattern | কীভাবে কাজ করে | Travel-এর উদাহরণ |
| --- | --- | --- |
| **Supervisor** (orchestrator) | একটি agent পরিকল্পনা করে, বিশেষজ্ঞদের কাজ দেয় ও ফল একত্র করে | প্রধান agent একটি flight agent ও একটি hotel agent ব্যবহার করে |
| **Routing** | প্রথম ধাপটি request-কে সঠিক বিশেষজ্ঞের কাছে পাঠায় | Visa-র প্রশ্ন, নাকি booking-এর প্রশ্ন? |
| **Sequential** | প্রতিটি agent আগেরটির ফল নিয়ে কাজ করে | খোঁজা, তারপর নীতি যাচাই, তারপর itinerary লেখা |
| **Parallel** | কয়েকটি agent একই সময়ে আলাদা আলাদা অংশে কাজ করে | Flight ও hotel একসঙ্গে খোঁজা হয় |
| **Peer collaboration** | সমান মর্যাদার agent কেন্দ্রীয় কোনো প্রধান ছাড়া মত বিনিময় করে | দুটি agent একটি পরিকল্পনার সমালোচনা করে তা উন্নত করে |

Agent-রা কয়েকভাবে যোগাযোগ করতে পারে:

- **Request ও response**: একটি agent আরেকটিকে জিজ্ঞেস করে উত্তর পায়।
- **Shared memory**: agent-রা একটি সাধারণ জায়গায় পড়ে ও লেখে।
- **Message বা event**: agent-রা queue দিয়ে message পাঠায়, অন্যরা তাতে সাড়া দেয়।

বেশি agent মানে বেশি খরচ, বেশি অপেক্ষা ও ভুলের বেশি জায়গা। একটি agent দিয়ে শুরু করুন, আর স্পষ্ট কারণ থাকলে তবেই ভাগ করুন।

### Model Context Protocol (MCP)

কোনো standard না থাকলে প্রতিটি AI application-এর প্রতিটি system-এর জন্য আলাদা code লাগে। **Model Context Protocol (MCP)** হলো AI application ও agent-কে বাইরের tool ও ডেটার সঙ্গে যুক্ত করার একটি open standard। USB-র কথা ভাবুন: অনেক যন্ত্রের জন্য এক ধরনের plug।

- **MCP host** হলো AI application, যেমন একটি assistant।
- Host-এর ভেতরের একটি **MCP client** একটি server-এর সঙ্গে সংযোগ রাখে।
- **MCP server** tool ও ডেটা দেয়, যেমন calendar বা database থেকে।

MCP কোনো model নয়, আর agent কী করবে তা-ও ঠিক করে না। এটি কোনো server-কে বিশ্বাসযোগ্যও করে না: permission ও অনুমোদিত server তখনো লাগবে।

**Agent2Agent (A2A)** আরেকটি open protocol, যা **agent-দের মধ্যে** যোগাযোগের জন্য তৈরি। সহজ নিয়ম: MCP একটি agent-কে তার tool ও ডেটার সঙ্গে যুক্ত করে, আর A2A একটি agent-কে অন্য agent-এর সঙ্গে যুক্ত করে। এই সীমারেখা কঠোর নয়, কারণ MCP-ও agent-দের মধ্যে message বহন করতে পারে। Exam guide-এ নাম আছে MCP-র।

### AWS-এ এটি কোথায় চলে

- **Amazon Bedrock AgentCore** agent চালায় ও পরিচালনা করে। এর অংশের মধ্যে আছে Runtime, Memory ও Gateway। Gateway API ও Lambda function-কে MCP-compatible tool-এ বদলায়।
- **Strands Agents** হলো code দিয়ে agent তৈরির একটি open-source SDK।
- **Amazon Bedrock Agents**-এর নাম এখন **Amazon Bedrock Agents Classic**, আর এটি নতুন customer-দের জন্য বন্ধ। পুরোনো course এখনো এটিকে প্রধান পছন্দ হিসেবে শেখায়।

দিন 12-তে এসব service তুলনা করা আছে।

## Exam traps and keywords

| প্রশ্নে যা দেখবেন | যা ভাববেন |
| --- | --- |
| "Decide what information the model receives" | Context engineering |
| "Plans steps and uses tools to reach a goal" | AI agent |
| "Standard way to connect agents to external systems" | MCP |
| "Remember the customer's preferences next month" | Long-term memory |
| "Understand a follow-up question in the same chat" | Short-term memory |
| "One agent gives tasks to specialist agents" | Supervisor pattern |
| "Steps are always the same and must be predictable" | নির্দিষ্ট workflow, agent নয় |
| "Must not pay or delete without approval" | Human in the loop |

- **ফাঁদ: বড় context window সব সমস্যার সমাধান।** অপ্রাসঙ্গিক লেখার জন্য তবু দাম দিতে হয়, আর মানও কমতে পারে।
- **ফাঁদ: model নিজে tool চালায়।** এটি চায়, আর application চালায়।
- **ফাঁদ: long-term memory মানে model আবার train হয়েছে।** Memory জমা থাকে model-এর বাইরে, আর context-এ যোগ করা হয়।
- **ফাঁদ: MCP একটি AWS service বা model।** এটি একটি open protocol।
- **ফাঁদ: agent যত বেশি তত ভালো।** এতে খরচ, দেরি ও জটিলতা বাড়ে।

## Hands-on lab

আজ প্রায় 25 মিনিটের একটি কাগজ-কলমের অনুশীলন। একটি company-র travel desk-এর জন্য একটি agent design করুন। এটি কর্মীদের কাজের trip পরিকল্পনা ও book করতে সাহায্য করে।

- [ ] **লক্ষ্য** এক বাক্যে লিখুন, সঙ্গে সাফল্যের একটি মাপকাঠি।
- [ ] তিন-চারটি **tool**-এর তালিকা করুন। প্রতিটির পাশে লিখুন, এটি শুধু পড়ে নাকি কিছু বদলায়ও।
- [ ] **Short-term** ও **long-term memory**-তে কী থাকবে, আর কী জমা রাখা যাবে না, ঠিক করুন।
- [ ] তিনটি **সীমা** লিখুন।
- [ ] কোন ধাপে একজন **মানুষ** লাগবে বেছে নিন, আর কারণ বলুন।
- [ ] ঠিক করুন: একটি agent, নাকি কয়েকটি? কারণ দিন।
- [ ] আপনার design এই নমুনা উত্তরের সঙ্গে মেলান:

| অংশ | নমুনা উত্তর |
| --- | --- |
| লক্ষ্য | Travel policy মেনে একটি trip পরিকল্পনা করা ও 10 মিনিটের মধ্যে অনুমোদনের জন্য তৈরি রাখা |
| Tool | Flight খোঁজা (পড়ে), hotel খোঁজা (পড়ে), travel policy দেখা (পড়ে), trip book করা (বদলায়) |
| Short-term memory | এই কথোপকথনের তারিখ, শহর, পাওয়া option ও বাছাই |
| Long-term memory | Seat-এর পছন্দ ও নিজের শহরের airport। Passport বা card-এর নম্বর রাখবেন না। |
| সীমা | প্রতি trip-এ দামের সীমা, শুধু অনুমোদিত supplier, আর সর্বোচ্চ কত ধাপের পর থেমে জিজ্ঞেস করবে |
| মানুষের ধাপ | Booking-এর আগে অনুমোদন, কারণ এতে টাকা খরচ হয় ও ফেরানো কঠিন হতে পারে |
| Agent-এর সংখ্যা | একটি। চারটি tool সামলানো সহজ। পরে ভাগ করুন, যদি যেমন visa-র পরামর্শে নিজস্ব document ও নিয়ম লাগে। |

- [ ] উত্তর যাচাই করুন: model-এর একটি ভুল বাক্যে কি টাকা খরচ হতে পারে? হলে মানুষের ধাপটি সরান বা সীমা আরও কড়া করুন।
- [ ] ঐচ্ছিক: DVA-C03 track-এর `bedrock` lab করুন, যেখানে tool-সহ একটি ছোট agent তৈরি হয়। এই পরীক্ষার জন্য যা দরকার, এটি তার চেয়ে বেশি technical।

## Flashcards

- Context engineering কী? :: প্রতিটি ধাপে model কোন তথ্য পাবে ও কখন পাবে, তা বেছে নেওয়া।
- Context window-তে থাকতে পারে এমন চারটি জিনিসের নাম বলুন। :: যেমন নির্দেশ, কথোপকথনের history, খুঁজে আনা document ও tool-এর ফলাফল।
- অতিরিক্ত context সমস্যা কেন? :: খরচ বাড়ে, সময় বেশি লাগে, আর জরুরি তথ্য আড়ালে চলে যেতে পারে।
- AI agent কী? :: এমন software, যা ধাপ বেছে, tool ব্যবহার করে ও ফল যাচাই করে একটি লক্ষ্যের দিকে কাজ করে।
- Model যে tool চায়, তা কে চালায়? :: Application, model নয়।
- Short-term memory কী? :: একটি session চলাকালে agent যা মনে রাখে।
- Long-term memory কী? :: পছন্দ, তথ্য ও সারাংশ, যা একাধিক session জুড়ে থাকে।
- Workflow orchestration কী করে? :: ধাপের ক্রম, একসঙ্গে চলা কাজ, error ও অনুমোদনের সমন্বয় করে।
- Supervisor agent কী করে? :: পরিকল্পনা করে, বিশেষজ্ঞ agent-দের কাজ দেয় ও তাদের ফল একত্র করে।
- MCP কী? :: একটি open protocol, যা AI application ও agent-কে বাইরের tool ও ডেটার সঙ্গে যুক্ত করে।
- MCP ও A2A-র সহজ পার্থক্য কী? :: MCP একটি agent-কে tool ও ডেটার সঙ্গে যুক্ত করে। A2A agent-দের একে অন্যের সঙ্গে যুক্ত করে।
- Agent-এর চেয়ে নির্দিষ্ট workflow কখন ভালো? :: যখন ধাপ সব সময় একই, আর ফল অনুমানযোগ্য হতে হবে।

## Sources

- [Exam guide: Fundamentals of GenAI](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/ai-practitioner-01-domain2.html)
- [Context engineering for AI agents](https://aws.amazon.com/blogs/machine-learning/four-layers-of-context-engineering-for-production-ai-agents-how-deep-insight-applies-them-in-working-code/)
- [What are AI agents?](https://aws.amazon.com/what-is/ai-agents/)
- [What is agentic AI?](https://aws.amazon.com/what-is/agentic-ai/)
- [Multi-agent collaboration](https://docs.aws.amazon.com/prescriptive-guidance/latest/agentic-ai-patterns/multi-agent-collaboration.html)
- [Workflow for routing](https://docs.aws.amazon.com/prescriptive-guidance/latest/agentic-ai-patterns/workflow-for-routing.html)
- [Agent-to-agent protocols](https://docs.aws.amazon.com/prescriptive-guidance/latest/agentic-ai-frameworks/agent-to-agent-protocols.html)
- [MCP architecture](https://modelcontextprotocol.io/docs/learn/architecture)
- [What is Amazon Bedrock AgentCore?](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/what-is-bedrock-agentcore.html)
- [AgentCore Memory](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/memory.html)
- [Amazon Bedrock Agents Classic](https://docs.aws.amazon.com/bedrock/latest/userguide/agents-how.html)

## Question 1

**Domain:** Fundamentals of GenAI
**Topic:** Model Context Protocol

একটি company ভিন্ন ভিন্ন framework দিয়ে কয়েকটি AI agent তৈরি করে। সবগুলোকে একই calendar, ticket system ও database ব্যবহার করতে হবে। Company প্রতিটি agent ও system-এর জোড়ার জন্য আলাদা সংযোগ লিখতে চায় না।

কী ব্যবহার করা উচিত?

- A. একটি diffusion model
- B. Model Context Protocol (MCP)
- C. আরও বড় context window
- D. প্রতিটি agent-এর model fine-tune করা

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** MCP হলো agent-কে বাইরের tool ও ডেটার সঙ্গে যুক্ত করার open standard, তাই প্রতিটি system-এর জন্য একটি MCP server-ই যথেষ্ট। Diffusion model ছবি বা video তৈরি করে। বড় context window বেশি লেখা নেয়, কিন্তু কোনো কিছুর সঙ্গে যুক্ত করে না। Fine-tuning model-এর আচরণ বদলায়, চালু system-এ access দেয় না।

</details>

## Question 2

**Domain:** Fundamentals of GenAI
**Topic:** Context engineering

একটি assistant প্রতিটি প্রশ্নের সঙ্গে 500 পৃষ্ঠার পুরো staff handbook পায়। Handbook context window-তে আঁটে, কিন্তু উত্তর ধীর ও ব্যয়বহুল, আর প্রায়ই জরুরি নিয়মটি বাদ পড়ে।

কোন পরিবর্তনে উপকারের সম্ভাবনা সবচেয়ে বেশি (MOST likely)?

- A. প্রশ্নের সঙ্গে সম্পর্কিত handbook-এর অংশগুলোই শুধু পাঠানো
- B. Model যাতে ভালো করে দেখে, সে জন্য handbook দুবার পাঠানো
- C. উত্তরের সর্বোচ্চ দৈর্ঘ্য বাড়ানো
- D. Model যাতে আরও খোঁজে, সে জন্য temperature বাড়ানো

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** কম ও বেশি প্রাসঙ্গিক token খরচ কমায়, অপেক্ষা কমায়, আর জরুরি নিয়মটি কাজে লাগানো সহজ করে। Handbook দুবার পাঠালে তিনটি সমস্যাই বাড়ে। লম্বা উত্তরে খরচ বাড়ে, input ভালো হয় না। Temperature output-কে বেশি বৈচিত্র্যময় করে, বেশি সতর্ক নয়।

</details>

## Question 3

**Domain:** Fundamentals of GenAI
**Topic:** Agent memory

একটি hotel-এর booking agent একটি কথোপকথনের ভেতরে ভালো কাজ করে। কিন্তু এক মাস পরে কোনো অতিথি ফিরে এলে তাঁকে room-এর একই পছন্দ আবার বুঝিয়ে বলতে হয়।

Agent-এর কী দরকার?

- A. কম temperature
- B. আরও output token
- C. Short-term memory
- D. Long-term memory

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Long-term memory একাধিক session জুড়ে পছন্দ ও তথ্য রাখে, তাই agent পরেরবার সেগুলো ব্যবহার করতে পারে। Temperature উত্তর কতটা বৈচিত্র্যময় হবে তা নিয়ন্ত্রণ করে। বেশি output token শুধু লম্বা উত্তরের সুযোগ দেয়। Short-term memory একটি session-এর জন্য, আর সেই অংশ আগে থেকেই কাজ করছে।

</details>

## Question 4

**Domain:** Fundamentals of GenAI
**Topic:** Multi-agent patterns

একটি bank ঋণের প্রশ্নের জন্য একটি assistant তৈরি করে। একটি agent প্রতিটি request নেয়, পরিকল্পনা করে, কাজের অংশ একটি credit agent ও একটি document agent-কে দেয়, আর তাদের ফল মিলিয়ে একটি উত্তর তৈরি করে।

এটি কোন pattern?

- A. কেন্দ্রীয় agent ছাড়া peer collaboration
- B. কয়েকটি tool-সহ একটিমাত্র agent
- C. বিশেষজ্ঞ agent-সহ একটি supervisor
- D. কোনো agent ছাড়া নির্দিষ্ট workflow

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** যে কেন্দ্রীয় agent পরিকল্পনা করে, কাজ ভাগ করে ও ফল একত্র করে, সেটি supervisor। Peer collaboration-এ সমান মর্যাদার agent একসঙ্গে কাজ করে, কেউ প্রধান থাকে না। একটিমাত্র agent নিজেই কাজ করত, অন্য agent-কে দিত না। নির্দিষ্ট workflow developer-এর আগে থেকে ঠিক করা ধাপ মেনে চলে, কিন্তু এখানে পরিকল্পনা করে একটি agent।

</details>

## Question 5

**Domain:** Fundamentals of GenAI
**Topic:** Choosing an agent

একটি company প্রতিটি খরচের form একই চারটি ধাপে process করে। ধাপ কখনো বদলায় না, নিয়মগুলো সুনির্দিষ্ট, আর auditor-রা চান একই form-এ প্রতিবার একই ফল।

কোন পদ্ধতি সবচেয়ে মানানসই (BEST)?

- A. একটি agent, যা প্রতিটি form-এর জন্য ধাপ পরিকল্পনা করে
- B. চারটি ধাপের একটি নির্দিষ্ট workflow
- C. কয়েকটি agent, যারা প্রতিটি form নিয়ে আলোচনা করে
- D. একটি chatbot, যা খরচের নিয়ম ব্যাখ্যা করে

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** ধাপ ও নিয়ম নির্দিষ্ট হলে workflow অনুমানযোগ্য ফল দেয় এবং audit করাও সহজ। প্রতিবার পরিকল্পনা করা agent কোনো সুবিধা ছাড়াই খরচ ও তারতম্য বাড়ায়। কয়েকটি agent তা আরও বাড়ায়। Chatbot নিয়ম ব্যাখ্যা করতে পারে, কিন্তু form process করে না।

</details>
