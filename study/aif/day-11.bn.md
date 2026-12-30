# দিন 11: শক্তি, সীমাবদ্ধতা, model বাছাই ও ব্যবসায়িক মূল্য

**Domain:** Fundamentals of GenAI (24%)

Generative AI প্রায় যেকোনো বিষয়ে খসড়া লিখতে, সারাংশ করতে আর কথা বলতে পারে। আবার পুরো আত্মবিশ্বাস নিয়ে ভুলও বলতে পারে। আজ আপনি এর শক্তি ও সীমাবদ্ধতার নাম বলতে, কোনো প্রয়োজনের জন্য model-এর ধরন বাছতে, আর টাকাটা কাজে লেগেছে কি না তা ব্যবসার ভাষায় বলতে শিখবেন।

## Objectives

- [ ] Generative AI-এর চারটি সুবিধা ও চারটি অসুবিধার নাম বলা
- [ ] Hallucination, inaccuracy ও nondeterminism আলাদা করা
- [ ] Model বাছাইয়ের বিষয়গুলো বলা, আর আবশ্যিক শর্ত ও পছন্দ আলাদা করা
- [ ] ব্যবসার লক্ষ্যের সঙ্গে সঠিক metric মেলানো
- [ ] সহজ একটি return on investment হিসাব করা

## Core concepts

### Generative AI যা ভালো পারে

| সুবিধা | অর্থ | দৈনন্দিন উদাহরণ |
| --- | --- | --- |
| **Adaptability** | নতুন training ছাড়াই একটি model অনেক কাজ ও বিষয় সামলায় | একই model সকালে পণ্যের বিবরণ লেখে, বিকেলে অভিযোগ ভাগ করে |
| **Responsiveness** | যেকোনো সময় কয়েক মুহূর্তে উত্তর দেয় | গ্রাহক রাত 2টায় প্রথম উত্তর পান |
| **Conversational ability** | সাধারণ ভাষা ও পরের প্রশ্ন বোঝে | "আর নীলটার কী খবর?" |
| **Content generation** | নতুন text, ছবি, audio, video বা code তৈরি করে | Newsletter-এর প্রথম খসড়া |

প্রচলিত machine learning-এ সাধারণত প্রতিটি কাজের জন্য আলাদা model লাগে। Foundation model শুরু থেকেই সাধারণ কাজের জন্য তৈরি, আর আপনি prompt দিয়ে সেটিকে চালান।

### যা খারাপ পারে

| অসুবিধা | অর্থ | যা সাহায্য করে |
| --- | --- | --- |
| **Hallucination** | মিথ্যা বা বানানো উত্তর, যা নিশ্চিত শোনায়, যেমন এমন একটি আইন যা আসলে নেই | উত্তরকে নিজের document-এর ওপর দাঁড় করান, উৎস চান, আর একজন মানুষকে দিয়ে যাচাই করান |
| **Limited interpretability** | Model কেন এই উত্তর দিল, কেউ পুরোপুরি ব্যাখ্যা করতে পারে না | আইনে কারণ দেখানো বাধ্যতামূলক হলে সহজ, ব্যাখ্যাযোগ্য model |
| **Inaccuracy** | উত্তর ভুল, অসম্পূর্ণ বা পুরোনো | নিজের উদাহরণ দিয়ে পরীক্ষা করুন, আর model-কে হালনাগাদ ডেটা দিন |
| **Nondeterminism** | একই prompt-এ ভিন্ন উত্তর আসতে পারে | কম temperature পার্থক্য কমায়। প্রতিবার হুবহু একই ফল চাইলে নিয়ম বা সাধারণ code ব্যবহার করুন। |

Hallucination হলো এক ধরনের inaccuracy: model কিছু একটা বানিয়ে বলে। Training data পুরোনো হলেও model ভুল বলতে পারে। এর কোনোটিই **nondeterminism** নয়। দুটি ভিন্ন উত্তরের দুটিই সঠিক হতে পারে।

> আত্মবিশ্বাসী সুর থেকে বোঝা যায় না উত্তরটি সত্য কি না। Model সম্ভাব্য শব্দ অনুমান করে। কোনো উৎসের সঙ্গে যুক্ত না করলে এটি তথ্য খুঁজে দেখে না।

Temperature আছে দিন 15-তে, RAG দিয়ে grounding দিন 16-তে, আর ব্যাখ্যাযোগ্য model দিন 25-এ।

### Model বাছাই

যা ছাড়া চলবে না, তা দিয়ে শুরু করুন। তারপর বাকিগুলো তুলনা করুন।

```flow
কাজ, ব্যবহারকারী ও ডেটার বর্ণনা লিখুন
**আবশ্যিক শর্ত**: input ও output-এর ধরন, ভাষা, compliance, Region
যে model কোনো আবশ্যিক শর্ত পূরণ করে না, সেটি বাদ দিন
নিজের উদাহরণে মান, latency ও খরচ **তুলনা করুন**
যথেষ্ট ভালো model-গুলোর মধ্যে সবচেয়ে সরলটি বেছে নিন
Model, দাম বা প্রয়োজন বদলালে আবার যাচাই করুন
```

| বিষয় | যা জিজ্ঞেস করবেন |
| --- | --- |
| **Model type** | Text, ছবি, speech, embeddings, নাকি multi-modal? |
| **Performance requirements** | *আমাদের* উদাহরণে উত্তর কতটা ভালো হতে হবে? |
| **Capabilities** | এটি কি আমাদের ভাষা জানে, tool ব্যবহার করে, বা কয়েক ধাপে যুক্তি করে? |
| **Constraints** | এক request-এ কতটা text ধরে? আমাদের team কী চালাতে পারবে? |
| **Compliance** | ডেটা কোথায় process করা যাবে? Licence কি আমাদের ব্যবহার অনুমোদন করে? |
| **Cost** | প্রতি request-এর খরচ কত, আর সব request মিলিয়ে কত? |
| **Latency** | ব্যবহারকারী কতক্ষণ অপেক্ষা করতে পারেন? |
| **Model complexity** | বড় model লাগবে, নাকি ছোটটিতেই চলবে? |

বড় model প্রায়ই বেশি সক্ষম, কিন্তু সাধারণত খরচ বেশি আর উত্তর ধীর। যে ছোট model ঠিকমতো message ভাগ করে, message ভাগ করার জন্য সেটিই ভালো পছন্দ। প্রকাশ্য ranking দেখে একটি ছোট তালিকা বানানো যায়। কিন্তু আপনার কাজে model কেমন করবে, তা সেখানে দেখা যায় না।

### ব্যবসায়িক মূল্য মাপা

একটি model পরীক্ষায় ভালো করেও ব্যবসার কোনো লাভ না-ও করতে পারে। লক্ষ্য দেখে metric বাছুন:

| Metric | যে প্রশ্নের উত্তর দেয় | উদাহরণ |
| --- | --- | --- |
| **Return on investment (ROI)** | যা খরচ করেছি, তার চেয়ে বেশি কি ফেরত পেলাম? | (লাভ − খরচ) ÷ খরচ |
| **Efficiency** | একই কাজ কি কম সময়ে বা কম টাকায় হচ্ছে? | প্রতি support case-এ কত মিনিট |
| **Conversion rate** | কতজন visitor আমাদের চাওয়া কাজটি করেন? | 1,000 visitor-এর মধ্যে 30 জন ক্রেতা = 3% |
| **Average revenue per user (ARPU)** | একটি সময়কালে প্রতি user থেকে কত আয় হয়? | AU$50,000 ÷ 2,000 user = AU$25 |
| **Customer lifetime value (CLV)** | পুরো সম্পর্কজুড়ে একজন গ্রাহকের মূল্য কত? | গ্রাহক দুই বছরের বদলে তিন বছর থাকেন |
| **Accuracy** | Output কতবার সঠিক? | যাচাই করা 100টি উত্তরের 94টি সঠিক |
| **Cross-domain performance** | ভিন্ন বিষয় বা বিভাগে কি এটি ভালো কাজ করে? | Sales-এর প্রশ্নে ভালো, HR ও আইনের প্রশ্নেও |

**একটি হিসাব।** একটি assistant-এর মোট খরচ বছরে AU$20,000। এটি AU$50,000 মূল্যের কাজ বাঁচায়। ROI হলো (50,000 − 20,000) ÷ 20,000 = 1.5, অর্থাৎ **150%**।

চালুর আগেই মাপুন, নইলে তুলনা করার কিছু থাকবে না। দুটি দল নিয়ে পরীক্ষা করুন, একটির কাছে assistant আছে, অন্যটির কাছে নেই। তাতে বোঝা যায় পরিবর্তনটি assistant-এর কারণেই হয়েছে কি না।

## Exam traps and keywords

| প্রশ্নে যা দেখবেন | যা ভাববেন |
| --- | --- |
| "Invents a source", "confident but false" | Hallucination |
| "Different answers to the same prompt" | Nondeterminism |
| "Can't explain how the model decided" | Limited interpretability |
| "One model for many tasks" | Adaptability |
| "More visitors complete a purchase" | Conversion rate |
| "Revenue for each user this month" | Average revenue per user |
| "Value over the whole relationship" | Customer lifetime value |
| "Data must stay in a certain country" | Compliance: অনুপযুক্ত model আগে বাদ দিন |

- **ফাঁদ: সবচেয়ে বড় model-ই সেরা পছন্দ।** প্রয়োজন মেটায় এমন সবচেয়ে সরল model-ই সেরা পছন্দ।
- **ফাঁদ: কম temperature hallucination থামায়।** এটি উত্তরকে আরও একরকম করে। একরকম উত্তর প্রতিবারই ভুল হতে পারে।
- **ফাঁদ: technical metric ব্যবসায়িক মূল্য প্রমাণ করে।** Accuracy মাপে output। ROI ও conversion rate মাপে ব্যবসার ফল।
- **ফাঁদ: compliance আর দামের মধ্যে আপস করা যায়।** আইনি শর্ত আবশ্যিক। যে সস্তা model তা ভাঙে, সেটি বাদ।

## Hands-on lab

এটি প্রায় 30 মিনিটের কাগজ-কলমের অনুশীলন। পদ্ধতি শেখার জন্য নম্বরগুলো বানানো।

**ঘটনা।** একটি telephone company প্রতিটি support chat-এর দুই বাক্যের সারাংশ চায়। দিনে 50,000টি chat, English ও বাংলায়। Agent প্রায় দুই সেকেন্ডের মধ্যে সারাংশ দেখেন। ডেটা একটি অনুমোদিত ভৌগোলিক এলাকার মধ্যে থাকতে হবে। Team-এ কোনো machine learning engineer নেই।

- [ ] আবশ্যিক শর্তগুলো লিখুন। যে model একটিও পূরণ করে না, সেটি বাদ।
- [ ] এই তিন ধরনের model-কে প্রতিটি বিষয়ে 1 থেকে 5 নম্বর দিন, যেখানে 5 আপনার জন্য সবচেয়ে ভালো: একটি বড় reasoning model, একটি ছোট text model, আর একটি open-weight model যা আপনি নিজে fine-tune ও host করেন।
- [ ] প্রতিটি নম্বরকে তার গুরুত্ব (weight) দিয়ে গুণ করুন, তারপর যোগ করুন।
- [ ] এক বাক্যে আপনার পছন্দ ও তার কারণ লিখুন।
- [ ] প্রকল্পের জন্য একটি ব্যবসায়িক metric বাছুন, আর চালুর আগে ও পরে কীভাবে মাপবেন তা বলুন।
- [ ] আপনার table-টি নমুনা উত্তরের সঙ্গে মিলিয়ে দেখুন।

**নমুনা উত্তর।** আবশ্যিক শর্ত হলো text input ও output, English ও বাংলা, আর অনুমোদিত এলাকায় process করা। ধরে নিন, তিন ধরনের model-ই এগুলো পূরণ করে।

| বিষয় (গুরুত্ব) | বড় reasoning model | ছোট text model | নিজে host করা fine-tuned model |
| --- | ---: | ---: | ---: |
| সারাংশের মান (×3) | 5 | 4 | 4 |
| Latency (×2) | 2 | 5 | 4 |
| দিনে 50,000টির খরচ (×2) | 1 | 5 | 3 |
| Team-এর কাজ কম (×1) | 5 | 5 | 1 |
| **মোট** | **26** | **37** | **27** |

**পছন্দ:** ছোট text model। ছোট chat-এর সারাংশ একটি সহজ কাজ, আর এত বেশি সংখ্যায় গতি ও খরচ গুরুত্বপূর্ণ। চালুর আগে দুই ভাষাতেই কয়েকশ আসল chat দিয়ে পরীক্ষা করুন, কারণ গড় নম্বর বাংলার দুর্বল ফল আড়াল করতে পারে। উপযুক্ত একটি metric হলো **efficiency**: একটি case সামলাতে গড়ে কত সময় লাগে, আগে ও পরে।

আপনার নম্বর কি আলাদা? যুক্তি দিতে পারলে সমস্যা নেই। কী হলে পছন্দ বদলাত, তা খেয়াল করুন। দিনে মাত্র 50টি document-এর জটিল আইনি বিশ্লেষণে মানের গুরুত্ব বাড়ত, খরচের গুরুত্ব কমত, আর বড় model জিততে পারত।

## Flashcards

- Hallucination কী? :: মিথ্যা বা বানানো উত্তর, যা model সত্য হিসেবে উপস্থাপন করে।
- Nondeterminism কী? :: একই prompt-এ ভিন্ন উত্তর আসতে পারে।
- Limited interpretability কী? :: Model কেন একটি উত্তর দিল, তা পুরোপুরি ব্যাখ্যা করা যায় না।
- একটি model অনেক কাজ করে, এটি কোন সুবিধা? :: Adaptability।
- কম temperature কি hallucination থামায়? :: না। উত্তর আরও একরকম হয়, আরও সত্য হয় না।
- Model বাছাইয়ে প্রথমে কী দেখবেন? :: আবশ্যিক শর্ত, যেমন modality, ভাষা, compliance ও Region।
- কোন আকারের model বেছে নেবেন? :: কাজের জন্য যথেষ্ট ভালো এমন সবচেয়ে ছোট বা সরলটি।
- ROI কীভাবে হিসাব করবেন? :: (লাভ − খরচ) ÷ খরচ।
- Conversion rate কী? :: যত ভাগ visitor আপনার চাওয়া কাজটি করেন, যেমন কেনা।
- Average revenue per user কী? :: একটি সময়কালের আয়কে user-এর সংখ্যা দিয়ে ভাগ।
- Customer lifetime value কী? :: পুরো সম্পর্কজুড়ে একজন গ্রাহকের মূল্য।
- Cross-domain performance কী? :: ভিন্ন বিষয় বা বিভাগে একটি solution কতটা ভালো কাজ করে।

## Sources

- [Exam guide: Fundamentals of GenAI](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/ai-practitioner-01-domain2.html)
- [What is generative AI?](https://aws.amazon.com/what-is/generative-ai/)
- [What are AI hallucinations?](https://aws.amazon.com/what-is/ai-hallucinations/)
- [Choosing a generative AI service](https://docs.aws.amazon.com/decision-guides/latest/generative-ai-on-aws-how-to-choose/guide.html)
- [Generative AI Lens](https://docs.aws.amazon.com/wellarchitected/latest/generative-ai-lens/generative-ai-lens.html)

## Question 1

**Domain:** Fundamentals of GenAI
**Topic:** Limits of GenAI

একজন আইনজীবী একটি generative AI assistant-এর কাছে এমন মামলার উদাহরণ চান, যা তাঁর যুক্তিকে সমর্থন করে। Assistant নাম, তারিখ ও বিচারকসহ তিনটি মামলা দেয়। আইনজীবী দেখেন, তার একটি মামলা কখনো ছিলই না।

এটি generative AI-এর কোন সীমাবদ্ধতা?

- A. Nondeterminism
- B. Hallucination
- C. Limited interpretability
- D. High latency

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Model একটি মামলা বানিয়ে সেটিকে সত্য হিসেবে দেখিয়েছে, এটিই hallucination। Nondeterminism মানে একেক request-এ একেক উত্তর। Limited interpretability মানে উত্তরটি কীভাবে এল তা কেউ ব্যাখ্যা করতে পারে না। Latency অপেক্ষার সময়ের বিষয়, সত্যতার নয়।

</details>

## Question 2

**Domain:** Fundamentals of GenAI
**Topic:** Business metrics

একটি online shop এমন একটি generative AI assistant যোগ করে, যা visitor-দের পণ্য খুঁজতে সাহায্য করে। Shop জানতে চায়, visitor-দের আরও বড় একটি অংশ এখন কেনাকাটা শেষ করেন কি না।

চালুর আগে ও পরে shop-এর কোন metric তুলনা করা উচিত?

- A. Customer lifetime value
- B. Average revenue per user
- C. Cross-domain performance
- D. Conversion rate

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** যত ভাগ visitor চাওয়া কাজটি শেষ করেন, এখানে কেনাকাটা, সেটিই conversion rate। Lifetime value দেখে গ্রাহকের সঙ্গে পুরো সম্পর্ক। কম মানুষ কিনলেও কয়েকজন বেশি খরচ করলে average revenue per user বাড়তে পারে। Cross-domain performance বলে, ভিন্ন বিষয়ে একটি solution কতটা ভালো কাজ করে।

</details>

## Question 3

**Domain:** Fundamentals of GenAI
**Topic:** Model selection

একটি company-কে দিনে 20 লাখ ছোট গ্রাহক-message পাঁচটি category-তে ভাগ করতে হয়। Company-র নিজের message দিয়ে করা পরীক্ষায় একটি ছোট text model ও একটি বড় reasoning model দুটিই প্রয়োজনীয় accuracy পেয়েছে। Company কম খরচ ও দ্রুত উত্তর চায়।

Company-র কোন model বেছে নেওয়া উচিত?

- A. ছোট text model, কারণ এটি কম খরচ ও latency-তে প্রয়োজন মেটায়
- B. বড় reasoning model, কারণ বড় model সব সময় বেশি accurate
- C. বড় reasoning model, কারণ message ভাগ করতে কয়েক ধাপের যুক্তি লাগে
- D. একটি image generation model, কারণ এটি বিপুল content-এর জন্য তৈরি

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** দুটি model-ই যথেষ্ট ভালো, তাই খরচ ও গতি সিদ্ধান্ত দেয়, আর সেখানে সাধারণত ছোট model এগিয়ে। আকার বড় হলেই সব কাজে ফল ভালো হয় না, আর পরীক্ষায় কাজে লাগার মতো পার্থক্য দেখা যায়নি। ছোট message ভাগ করা সহজ কাজ। Image generation model ছবি তৈরি করে, text-এর category নয়।

</details>

## Question 4

**Domain:** Fundamentals of GenAI
**Topic:** Cross-domain performance

একটি ব্যাংকের generative AI assistant finance team-এর প্রশ্নের উত্তর খুব ভালো দেয়। ব্যাংক এখন একই assistant legal ও HR team-কেও দিতে চায়। তার আগে জানতে চায়, তাদের বিষয়েও উত্তর সমান ভালো হয় কি না।

ব্যাংকের কোন metric দেখা উচিত?

- A. Conversion rate
- B. Customer lifetime value
- C. Cross-domain performance
- D. Average revenue per user

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** একটি সমাধান ভিন্ন ভিন্ন বিষয় বা বিভাগে কতটা ভালো কাজ করে, cross-domain performance তা দেখায়। Conversion rate হলো দর্শকদের কত ভাগ চাওয়া কাজটি করেন, যেমন কেনা। Customer lifetime value হলো পুরো সম্পর্কের সময়ে একজন গ্রাহকের মূল্য। Average revenue per user হলো একটি সময়ের আয়কে user-এর সংখ্যা দিয়ে ভাগ।

</details>

## Question 5

**Domain:** Fundamentals of GenAI
**Topic:** Advantages of GenAI

একটি company কয়েকটি এক-কাজের language tool বাদ দিয়ে একটি foundation model নেয়। Marketing team এটি দিয়ে নতুন campaign-এর লেখার খসড়া করে। HR team বাড়তি training ছাড়াই একই model দিয়ে policy-র সারাংশ করে।

এতে generative AI-এর কোন দুটি (TWO) সুবিধা দেখা যায়? (Select TWO.)

- A. Adaptability
- B. Interpretability
- C. Determinism
- D. Content generation
- E. নিশ্চিত accuracy

<details>
<summary>Answer</summary>

**Answer:** A, D

**Explanation:** নতুন training ছাড়াই একটি model ভিন্ন ভিন্ন কাজ করে, এটি adaptability, আর এটি campaign-এর নতুন লেখা তৈরি করে, এটি content generation। Interpretability ও determinism generative AI-এর দুর্বল দিক, সুবিধা নয়। কোনো generative model সঠিক উত্তরের নিশ্চয়তা দেয় না।

</details>
