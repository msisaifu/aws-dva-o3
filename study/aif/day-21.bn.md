# দিন 21: Foundation model ও তার application মূল্যায়ন

**Domain:** Applications of Foundation Models (28%)

একটি chatbot শুনতে চমৎকার হয়েও ভুল, ধীর বা ব্যবসার জন্য অকাজের হতে পারে। আজ শিখবেন কে বা কী model বিচার করতে পারে, কোন কাজে কোন text metric মানায়, আর পুরো application কীভাবে যাচাই করতে হয়।

## Objectives

- [ ] মানুষ, benchmark data set ও judge model-এর মধ্যে বেছে নেওয়া
- [ ] ROUGE, BLEU ও BERTScore-কে কাজের সঙ্গে মেলানো
- [ ] LLM-as-a-judge ও তার সীমা ব্যাখ্যা করা
- [ ] RAG application, agent ও workflow-তে কী মাপতে হবে তা বলা
- [ ] ব্যবসার লক্ষ্য পূরণ হচ্ছে কি না, তা দেখায় এমন metric বাছা

## Core concepts

### মূল্যায়নের তিনটি স্তর

```flow
**Model:** উত্তরগুলো কি ভালো?
**Application:** search, tool, ধাপ ও উত্তর কি একসঙ্গে কাজ করে?
**ব্যবসা:** এটি কি customer ও company-র উপকার করে?
```

এক স্তরে ভালো ফল মানে পরের স্তরেও ভালো, তা নয়। তিনটিই যাচাই করুন।

### কে বিচার করে?

| পদ্ধতি | কীভাবে কাজ করে | যেখানে ভালো | যেখানে দুর্বল |
| --- | --- | --- | --- |
| **Human-in-the-loop** | মানুষ উত্তর পড়ে rating দেয় | লেখার সুর, উপযোগিতা, বিশেষজ্ঞ জ্ঞান, স্পর্শকাতর বিষয় | ধীর ও ব্যয়বহুল; মানুষ একমত হয় না |
| **Benchmark data set** | Model নির্দিষ্ট কিছু প্রশ্নের উত্তর দেয়, আর program score হিসাব করে | Model-গুলোর দ্রুত ও পুনরাবৃত্তিযোগ্য তুলনা | আপনার নিজের use case-এর মতো না-ও হতে পারে |
| **LLM-as-a-judge** | দ্বিতীয় একটি LLM আপনার মানদণ্ডে উত্তরে score দেয় ও কারণ বলে | নির্দিষ্ট সঠিক উত্তর ছাড়াই বড় পরিসরে মান বিচার | ভুল করতে পারে, bias থাকতে পারে |

Public benchmark দিয়ে সংক্ষিপ্ত তালিকা বানান। **নিজের** প্রশ্নের data set দিয়ে সিদ্ধান্ত নিন।

### Amazon Bedrock Model Evaluation

এই feature **Amazon Bedrock Evaluations**-এর অংশ। এতে এই ধরনের job আছে:

| Job | কখন বাছবেন |
| --- | --- |
| **Automatic** (programmatic) | Built-in বা নিজের data set দিয়ে accuracy, robustness বা toxicity-র হিসাব করা score চান |
| **Human workers** | কর্মী বা বিশেষজ্ঞকে ধরন, উপযোগিতা বা brand voice বিচার করতে হবে |
| **Judge model** | বেশি reviewer ছাড়াই অনেক উত্তরের score ও ব্যাখ্যা চান |
| **RAG evaluation** | একটি knowledge base বা অন্য RAG উৎস পরীক্ষা করতে চান |

**Robustness** মানে ছোট পরিবর্তনে, যেমন prompt-এ একটি typing ভুলে, মান তেমন বদলায় না। **Toxicity** মানে আপত্তিকর বা ক্ষতিকর content।

আপনি উত্তরগুলো দিলে judge model-এর job Amazon Bedrock-এর বাইরের model-এর উত্তরেও score দিতে পারে।

### Text metric

ROUGE, BLEU ও BERTScore model-এর লেখাকে একটি **reference**-এর সঙ্গে তুলনা করে। Reference হলো মানুষের লেখা একটি ভালো উত্তর। Score বেশি হলে ভালো।

| Metric | প্রধান ব্যবহার | কী তুলনা করে |
| --- | --- | --- |
| **ROUGE** | **সারাংশ** (summarisation) | মিলে যাওয়া শব্দ ও শব্দগুচ্ছ। **Reference**-এর কতটা model-এর লেখায় আছে? (recall) |
| **BLEU** | **অনুবাদ** (translation) | মিলে যাওয়া শব্দ ও শব্দগুচ্ছ। **Model-এর লেখার** কতটা reference-এ আছে? (precision) বেশি ছোট লেখার score এটি কমিয়ে দেয়। |
| **BERTScore** | সারাংশ ও অন্য লেখা, যেখানে শব্দ আলাদা হতে পারে | **অর্থ**, embedding তুলনা করে |

একক শব্দ দিয়ে ছোট একটি উদাহরণ:

- Reference: "The parcel arrives on Monday" (5টি শব্দ)
- Model: "The parcel arrives on Monday before noon" (7টি শব্দ)
- ROUGE-এর প্রশ্ন: reference-এর 5টি শব্দের 5টিই আছে, তাই recall 100%।
- BLEU-এর প্রশ্ন: model-এর 7টি শব্দের 5টি reference-এ আছে, তাই precision প্রায় 71%।

আসল metric আরও লম্বা শব্দগুচ্ছও তুলনা করে। পরীক্ষায় এগুলো হিসাব করতে হবে না।

এবার model লিখল "Your package will come at the start of the week"। ROUGE ও BLEU প্রায় কোনো মিল পায় না। BERTScore বুঝতে পারে যে অর্থ কাছাকাছি।

> এই metric-গুলোর কোনোটিই তথ্যের সত্যতা যাচাই করে না। "The parcel arrives on **Sunday**"-এর বেশির ভাগ শব্দ reference-এর সঙ্গে মেলে, কিন্তু এটি ভুল।

### LLM-as-a-judge

অনেক প্রশ্নের একটিমাত্র সঠিক উত্তর নেই। Judge model প্রশ্ন, উত্তর ও স্পষ্ট মানদণ্ড পায়, যেমন "সহায়ক" বা "সম্পূর্ণ"। সে একটি score ও কারণ ফেরত দেয়।

সাবধানে ব্যবহার করুন:

- আগে তার কিছু score মানুষের score-এর সঙ্গে মিলিয়ে দেখুন।
- অন্য model family থেকে judge বাছুন। Model নিজের মতো উত্তর বেশি পছন্দ করতে পারে।
- গুরুত্বপূর্ণ সিদ্ধান্তে, যেমন চিকিৎসার পরামর্শে, মানুষকে রাখুন।

### Application মূল্যায়ন

Model ভালো হলেও application ব্যর্থ হতে পারে। **কোন অংশ** ব্যর্থ হচ্ছে, তা খুঁজে বের করুন।

| Application | কী যাচাই করবেন | সাধারণ মাপ |
| --- | --- | --- |
| **RAG** | আগে search, তারপর উত্তর | **Context relevance**: উপযুক্ত লেখা পেয়েছি? **Faithfulness**: উত্তর কি ওই লেখা থেকে আসে? **Correctness**: উত্তর কি সঠিক? |
| **Agent** | লক্ষ্যে পৌঁছেছে? পথটি কি যুক্তিসংগত? | লক্ষ্যে সফলতার হার, সঠিক tool, সঠিক tool input, ধাপের সংখ্যা |
| **Workflow** | প্রতিটি ধাপ, আর পুরো শৃঙ্খল | প্রতিটি ধাপের সফলতার হার, মোট সময়, মোট খরচ |

- **RAG:** search ভুল লেখা আনলে document বা search উন্নত করুন। আরও ভালো model-এ লাভ হবে না। লেখা ঠিক, কিন্তু উত্তরে বানানো তথ্য থাকলে সমস্যাটি faithfulness-এর।
- **Agent:** **Amazon Bedrock AgentCore Evaluations** deployment-এর আগে ও পরে agent-কে score দেয়। এর built-in evaluator-এর মধ্যে goal success rate ও tool selection accuracy আছে।
- **Workflow:** ছোট ভুল জমতে থাকে। পাঁচটি ধাপের প্রতিটি যদি 95% ক্ষেত্রে কাজ করে আর ধাপগুলো পরস্পর স্বাধীন হয়, তবে পাঁচটিই কাজ করে মাত্র প্রায় 77% ক্ষেত্রে।

### ব্যবসার লক্ষ্য কি পূরণ হচ্ছে?

| লক্ষ্য | Metric | উদাহরণ |
| --- | --- | --- |
| Productivity | বাঁচানো সময়, জনপ্রতি কাজ | উত্তর লিখতে 10 মিনিটের বদলে 4 মিনিট লাগে |
| User engagement | সক্রিয় user, আবার ফিরে আসা | 60% user এক সপ্তাহের মধ্যে ফিরে আসেন |
| কাজ শেষ হওয়া | **Task completion rate** | 100 জনের মধ্যে 82 জন customer সাহায্য ছাড়াই booking বদলান |
| সন্তুষ্ট user | **User satisfaction**, যেমন rating | 5-এর মধ্যে 4.4 star |
| যুক্তিসংগত খরচ | **Cost per interaction** | প্রতি chat-এ AU$0.03 |

Exam guide **task engineering**-এর নামও নেয়, কিন্তু সংজ্ঞা দেয় না। যুক্তিসংগত অর্থ হলো: কাজকে model-এর জন্য কীভাবে স্পষ্ট task-এ ভাগ করা হয়, আর model সেগুলো ভালো করে কি না।

চালুর **আগে** লক্ষ্য ঠিক করুন ও শুরুর অবস্থা মাপুন। পুরোনো সংখ্যা না থাকলে কেউ উন্নতি প্রমাণ করতে পারবে না। চালুর পরে আবার মাপুন, কারণ user, ডেটা ও model বদলায়।

## Exam traps and keywords

| প্রশ্নে যা দেখবেন | যা ভাববেন |
| --- | --- |
| "Quality of a summary against a reference" | ROUGE |
| "Quality of a machine translation" | BLEU |
| "Same meaning, different words", "semantic similarity" | BERTScore |
| "Score thousands of open answers without many reviewers" | LLM-as-a-judge |
| "Brand voice", "expert opinion" | মানুষের মূল্যায়ন |
| "Compare models quickly on standard tasks" | Benchmark data set, automatic evaluation |
| "The answer isn't supported by the retrieved documents" | Faithfulness কম |
| "Do users finish what they came for?" | Task completion rate |

- **ফাঁদ: accuracy, F1 score ও ROUGE একটির বদলে অন্যটি চলে।** Accuracy ও F1 score classification-এর জন্য। ROUGE ও BLEU তৈরি করা লেখার জন্য।
- **ফাঁদ: বেশি benchmark score ব্যবসার মূল্য প্রমাণ করে।** এটি শুধু ওই benchmark-এ সক্ষমতা দেখায়।
- **ফাঁদ: judge model সব মানুষের জায়গা নেয়।** এটি তাঁদের কাজ কমায়। এটি ভুল বা biased-ও হতে পারে।
- **ফাঁদ: খারাপ RAG উত্তর মানেই খারাপ model।** আগে search যাচাই করুন।

## Hands-on lab

`aif-evaluation` lab-এর Level 5 থেকে 8 করুন: **text metric**, **judge হিসেবে model**, Amazon Bedrock-এর evaluation, আর ব্যবসায়িক মূল্য।

- [ ] শুরুর আগে একটি ছোট খবরের এক বাক্যের reference সারাংশ লিখুন। তারপর একই শব্দে কিন্তু একটি ভুল তথ্যসহ একটি version লিখুন, আর আলাদা শব্দে কিন্তু সঠিক অর্থে আরেকটি।
- [ ] Level 5-এ কোন version বেশি score পাবে, আগে অনুমান করুন। তারপর মিলিয়ে দেখুন।
- [ ] এমন একটি ঘটনা খুঁজুন, যেখানে বেশি score একটি ভুল তথ্য আড়াল করে।
- [ ] Level 6-এ judge যে মানদণ্ড পায় তা পড়ুন। আগে নিজে কয়েকটি উত্তরে rating দিন, তারপর judge-এর সঙ্গে মেলান।
- [ ] যেখানে মত মেলে না, সেখানে judge ভুল নাকি মানদণ্ড অস্পষ্ট, তা ঠিক করুন।
- [ ] একটি hotel chatbot-এর জন্য প্রতিটি স্তরে (model, application, ব্যবসা) একটি করে metric বাছুন।

> নমুনা উত্তর: model: correctness, যাতে judge score দেয় ও মানুষ যাচাই করে। Application: hotel-এর document-এর প্রতি faithfulness। ব্যবসা: কত ভাগ অতিথি সাহায্য ছাড়াই booking বদল শেষ করেন।

- [ ] Lab-এর বর্ণনা অনুযায়ী পরিষ্কার করুন।

## Flashcards

- ROUGE মূলত কী মূল্যায়ন করে? :: সারাংশ, reference লেখার সঙ্গে মিলে যাওয়া শব্দ দিয়ে।
- BLEU মূলত কী মূল্যায়ন করে? :: Machine translation, reference অনুবাদের সঙ্গে মিলে যাওয়া শব্দ দিয়ে।
- BERTScore কী তুলনা করে? :: অর্থ, embedding তুলনা করে।
- ROUGE, BLEU ও BERTScore তিনটিরই কী লাগে? :: একটি reference লেখা।
- LLM-as-a-judge কী? :: দ্বিতীয় একটি LLM ঠিক করা মানদণ্ডে model-এর উত্তরে score দেয় ও ব্যাখ্যা করে।
- মানুষের মূল্যায়ন কখন সেরা? :: লেখার সুর, brand voice, বিশেষজ্ঞ জ্ঞান ও স্পর্শকাতর সিদ্ধান্তে।
- Benchmark data set কী? :: একইভাবে model তুলনা করার জন্য নির্দিষ্ট কিছু কাজের set।
- RAG-এ faithfulness কী মাপে? :: উত্তরটি খুঁজে আনা লেখা দিয়ে সমর্থিত কি না।
- Context relevance কী মাপে? :: খুঁজে আনা লেখা প্রশ্নের উপযুক্ত কি না।
- Robustness মানে কী? :: Input-এ ছোট পরিবর্তন হলে মান তেমন বদলায় না।
- Task completion rate কী? :: কত ভাগ user বা কাজ লক্ষ্যে পৌঁছায়।
- Cost per interaction কীভাবে হিসাব করবেন? :: মোট খরচকে interaction-এর সংখ্যা দিয়ে ভাগ করুন।

## Sources

- [Exam guide: Domain 3](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/ai-practitioner-01-domain3.html)
- [Amazon Bedrock evaluations](https://docs.aws.amazon.com/bedrock/latest/userguide/evaluation.html)
- [Automatic evaluation: task types](https://docs.aws.amazon.com/bedrock/latest/userguide/model-evaluation-tasks.html)
- [Automatic evaluation: report metrics](https://docs.aws.amazon.com/bedrock/latest/userguide/model-evaluation-report-programmatic.html)
- [LLM as a judge](https://docs.aws.amazon.com/bedrock/latest/userguide/evaluation-judge.html)
- [RAG evaluation](https://docs.aws.amazon.com/bedrock/latest/userguide/evaluation-kb.html)
- [RAG evaluation metrics](https://docs.aws.amazon.com/bedrock/latest/userguide/knowledge-base-evaluation-metrics.html)
- [AgentCore Evaluations](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/evaluations.html)
- [AgentCore built-in evaluators](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/prompt-templates-builtin.html)
- [Accuracy metrics in SageMaker AI](https://docs.aws.amazon.com/sagemaker/latest/dg/clarify-accuracy-evaluation.html)
- [Evaluating quality in generated outputs](https://docs.aws.amazon.com/prescriptive-guidance/latest/gen-ai-lifecycle-operational-excellence/dev-experimenting-quality.html)

## Question 1

**Domain:** Applications of Foundation Models
**Topic:** Text metrics

একটি প্রকাশনা সংস্থা বই অনুবাদ করতে একটি model ব্যবহার করে। সম্পাদকদের কাছে 500টি বাক্যের reference অনুবাদ আছে। সংস্থাটি অনুবাদের মানের জন্য একটি প্রচলিত automatic metric চায়।

তাদের কোন metric বাছা উচিত?

- A. একটি classifier-এর recall
- B. Mean squared error
- C. Cost per interaction
- D. BLEU

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** BLEU machine translation-কে reference অনুবাদের সঙ্গে তুলনা করে। Classifier-এর recall গোনে কতগুলো positive ঘটনা ধরা পড়েছে। Mean squared error অনুমান করা সংখ্যার ভুল মাপে। Cost per interaction ব্যবসার metric, অনুবাদের মান নিয়ে কিছু বলে না।

</details>

## Question 2

**Domain:** Applications of Foundation Models
**Topic:** LLM-as-a-judge

একটি company-কে তার assistant-এর 20,000টি খোলা উত্তর কতটা সহায়ক, তার rating দিতে হবে। কোনো প্রশ্নেরই একটিমাত্র সঠিক উত্তর নেই, আর reviewer আছেন মাত্র দুজন। Company প্রতিটি score-এর কারণও চায়।

কোন পদ্ধতি সবচেয়ে ভালো (BEST) মানায়?

- A. দুজন reviewer-কে সব উত্তর পড়তে দেওয়া
- B. LLM-কে judge হিসেবে ব্যবহার করা, আর reviewer-দের একটি নমুনা যাচাই করতে দেওয়া
- C. প্রতিটি উত্তরের BLEU score হিসাব করা
- D. প্রতিটি উত্তরের token সংখ্যা গোনা

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Judge model ঠিক করা মানদণ্ডে অনেক উত্তরে score দেয় ও প্রতিটির ব্যাখ্যা দেয়। মানুষের যাচাই করা নমুনা দেখায় তাকে বিশ্বাস করা যায় কি না। দুজন মানুষ যুক্তিসংগত সময়ে 20,000 উত্তর পড়তে পারেন না। BLEU-তে reference লেখা লাগে, যা এখানে নেই। Token সংখ্যা দৈর্ঘ্য দেখায়, উপযোগিতা নয়।

</details>

## Question 3

**Domain:** Applications of Foundation Models
**Topic:** Evaluating RAG

একটি RAG assistant প্রশ্নের জন্য সঠিক policy document খুঁজে পায়। তবু তার উত্তরে এমন একটি নিয়ম থাকে, যা document-এ নেই।

কোন মাপ এই সমস্যা দেখায়?

- A. Faithfulness
- B. Context relevance
- C. Response latency
- D. User engagement

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Faithfulness মাপে উত্তরটি খুঁজে আনা লেখা দিয়ে সমর্থিত কি না। Context relevance search বিচার করে, যা এখানে ভালো কাজ করেছে। Latency সময় মাপে। Engagement দেখায় মানুষ assistant কত ব্যবহার করে, উত্তর কেন ভুল তা নয়।

</details>

## Question 4

**Domain:** Applications of Foundation Models
**Topic:** Business metrics

একটি telephone company একটি assistant চালু করে, যাতে customer-রা কর্মীকে phone না করেই plan বদলাতে পারেন। Model-টির benchmark score চমৎকার। ব্যবস্থাপনা জানতে চায়, assistant তার লক্ষ্যে পৌঁছাচ্ছে কি না।

কোন metric সবচেয়ে সরাসরি (MOST) এই প্রশ্নের উত্তর দেয়?

- A. একটি public benchmark-এ model-এর score
- B. Model-এর parameter-এর সংখ্যা
- C. Plan বদলের task completion rate
- D. উত্তরের গড় দৈর্ঘ্য

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** লক্ষ্য হলো customer নিজেই plan বদল শেষ করবেন, আর task completion rate ঠিক সেটিই মাপে। Benchmark সাধারণ সক্ষমতা দেখায়। Parameter-এর সংখ্যা model-এর আকার বলে। উত্তরের দৈর্ঘ্য দেখায় না customer সফল হয়েছেন কি না।

</details>

## Question 5

**Domain:** Applications of Foundation Models
**Topic:** Evaluation approaches

একটি fashion company Amazon Bedrock-এ দুটি model তুলনা করছে। তারা জানতে চায় কোনটি তাদের brand voice-এর সঙ্গে মেলে, আর prompt-এ typing ভুল থাকলে কোনটির মান ঠিক থাকে।

তাদের কোন দুটি মূল্যায়ন চালানো উচিত? (Select TWO.)

- A. নিজেদের brand team দিয়ে মানুষের মূল্যায়ন
- B. Robustness-এর automatic evaluation
- C. Model-গুলোর training খরচের তুলনা
- D. শুধু toxicity-র মূল্যায়ন
- E. প্রতিটি model কতটি ভাষা support করে তা গোনা

<details>
<summary>Answer</summary>

**Answer:** A, B

**Explanation:** যাঁরা brand চেনেন, তাঁরা তার voice বিচার করতে পারেন। আর robustness দেখায় typing ভুলের মতো ছোট পরিবর্তন মানকে কতটা প্রভাবিত করে। Training খরচ ও ভাষার সংখ্যা এই দুটি চাহিদা নিয়ে কিছু বলে না। Toxicity আপত্তিকর content খুঁজে, brand voice বা ভুলের প্রভাব নয়।

</details>
