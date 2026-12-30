# দিন 2: AI-এর শব্দ আর সেগুলোর পারস্পরিক সম্পর্ক

**Domain:** Fundamentals of AI and ML (20%)

প্রতিটি শব্দের সঠিক অর্থ জানলে পরীক্ষার অনেক প্রশ্ন সহজ হয়ে যায়। আজ শিখবেন মূল শব্দগুলো, কোনটি কোনটির ভেতরে পড়ে, আর কীভাবে আলাদা করবেন।

## Objectives

- [ ] AI, machine learning, deep learning, neural network, generative AI ও agentic AI-এর সংজ্ঞা দেওয়া
- [ ] এই শব্দগুলো একটি আরেকটির ভেতরে কীভাবে থাকে, তা আঁকা
- [ ] Computer vision, NLP ও large language model ব্যাখ্যা করা
- [ ] Model ও algorithm, আর training ও inferencing আলাদা করা
- [ ] Bias, fairness ও fit ব্যাখ্যা করা

## Core concepts

### AI থেকে generative AI

বাক্সের ভেতরে বাক্স ভাবুন। প্রতিটি ধাপ তার আগেরটির একটি বিশেষ ধরন:

```flow
**Artificial intelligence (AI)**: এমন machine, যা সাধারণত মানুষের বুদ্ধি লাগে এমন কাজ করে
**Machine learning (ML)**: এমন AI, যা মানুষের লেখা নিয়ম থেকে নয়, ডেটা থেকে pattern শেখে
**Deep learning**: এমন ML, যা অনেক layer-এর neural network ব্যবহার করে
**Generative AI (GenAI)**: এমন deep learning model, যা নতুন content তৈরি করে
```

- **AI** সবচেয়ে বড় শব্দ। স্থির নিয়মের system-ও এর মধ্যে পড়ে, যেমন "তাপমাত্রা 30-এর বেশি হলে এটি করো" মেনে চলা program। তাই সব ML-ই AI, কিন্তু সব AI ML নয়।
- **ML** নিজে নিয়ম খুঁজে নেয়। আপনি তাকে "spam" বা "not spam" চিহ্ন দেওয়া হাজার হাজার email দেখান, আর সে পার্থক্য শেখে।
- **Neural network** মানুষের মস্তিষ্ক থেকে অনুপ্রাণিত একটি model। এর node-গুলো layer-এ সাজানো ও পরস্পর যুক্ত: একটি input layer, কিছু hidden layer ও একটি output layer।
- **Deep learning**-এ অনেক hidden layer থাকে। এটি ছবি, শব্দ ও ভাষায় ভালো কাজ করে, আর দরকারি feature নিজেই খুঁজে নেয়। সাধারণত সরল ML-এর চেয়ে এতে বেশি ডেটা ও computing power লাগে।
- **Generative AI** লেখা, ছবি, audio, video বা code তৈরি করে। অন্য ML সাধারণত অনুমান করে বা বাছাই করে: "এই email-টি spam"।

### Agentic AI

**Agentic AI** এমন একটি system, যা অল্প তদারকিতে একটি লক্ষ্যের দিকে কাজ করে। এটি ধাপের পরিকল্পনা করে, tool ব্যবহার করে, ফলাফল দেখে, আর এরপর কী করবে তা ঠিক করে।

Agentic AI generative AI-এর ভেতরের আরেকটি বাক্স নয়। এটি **system তৈরির একটি ধরন**। আজকাল চিন্তার কাজটি প্রায়ই করে একটি large language model, আর কাজগুলো করে tool।

| আপনি বলেন | Generative AI উত্তর দেয় | Agentic AI কাজ করে |
| --- | --- | --- |
| "শুক্রবার আমাকে Melbourne যেতে হবে" | একটি ভ্রমণ পরিকল্পনা লিখে দেয় | আপনার calendar দেখে, flight তুলনা করে, অনুমোদন চায় ও booking দেয় |

দিন 10-এ agent নিয়ে বিস্তারিত আছে।

### শব্দগুলো পাশাপাশি

| শব্দ | মূল কথা | সাধারণ ফলাফল | রোজকার উদাহরণ |
| --- | --- | --- | --- |
| Rule-based AI | মানুষ নিয়ম লেখে | স্থির একটি সিদ্ধান্ত | বাঁধা উত্তরের menu সহ chatbot |
| Machine learning | ডেটা থেকে শেখে | একটি অনুমান বা একটি দল | Spam filter |
| Deep learning | অনেক layer-এর neural network | জটিল ডেটা থেকে অনুমান | মুখ দেখিয়ে phone খোলা |
| Generative AI | নতুন content তৈরি করে | লেখা, ছবি, audio, video, code | Email-এর খসড়া লেখে এমন assistant |
| Agentic AI | Tool দিয়ে একটি লক্ষ্যের দিকে কাজ করে | সম্পন্ন করা কয়েকটি ধাপ | ভ্রমণের booking দেয় এমন assistant |

এদের মিল কোথায়? সবার লক্ষ্য এমন কাজ করা, যাতে সাধারণত মানুষের বুদ্ধি লাগে। Rule-based ধরনটি ছাড়া বাকি সবই training data-র ওপর নির্ভর করে, তাই খারাপ ডেটা খারাপ ফল দেয়।

### AI কী নিয়ে কাজ করে, তার তিনটি শব্দ

- **Computer vision** দিয়ে computer ছবি ও video বোঝে। উদাহরণ: machine-এর যন্ত্রাংশে ফাটল খোঁজা, বা গাড়ি গোনা।
- **Natural language processing (NLP)** দিয়ে computer মানুষের ভাষা নিয়ে কাজ করে। উদাহরণ: একটি review-এর মেজাজ বোঝা, বা একটি message অনুবাদ করা।
- **Large language model (LLM)** খুব বড় একটি deep learning model, যা বিপুল পরিমাণ লেখা দিয়ে train করা। এটি ভাষা বুঝতে ও তৈরি করতে পারে। Chat assistant-গুলো LLM দিয়ে তৈরি।

NLP হলো **ক্ষেত্র**। LLM সেই ক্ষেত্রে ব্যবহার করা **এক ধরনের model**। LLM আসার অনেক আগে থেকেই NLP ছিল।

### Algorithm, model, training ও inferencing

রান্নার একটি উদাহরণ এখানে কাজে লাগে:

| শব্দ | অর্থ | রান্নাঘরে |
| --- | --- | --- |
| **Algorithm** | ডেটা থেকে শেখার পদ্ধতি | Cake বানানোর পদ্ধতি |
| **Training** | Pattern খুঁজতে ডেটার ওপর algorithm চালানো | Cake বানানো |
| **Model** | Training-এর ফল | তৈরি cake |
| **Inferencing** (inference) | নতুন ডেটায় train করা model ব্যবহার করা | এক টুকরা পরিবেশন করা |

```flow
Training data ও একটি algorithm
**Training** pattern খুঁজে বের করে
একটি **model** তৈরি
**Inferencing**: নতুন ডেটা ঢোকে, আর একটি অনুমান বা উত্তর বের হয়
```

Training-এ প্রায়ই অনেক সময় ও computing power লাগে, কিন্তু তা হয় মাঝে মাঝে। কেউ model ব্যবহার করলেই প্রতিবার inferencing হয়। সাধারণ ব্যবহারে আপনার প্রশ্ন থেকে model **শেখে না**।

### Bias, fairness ও fit

- **Bias** মানে ফলাফল বারবার একই দিকে ভুল হওয়া। একটি সাধারণ কারণ হলো এমন ডেটা, যাতে সবার প্রতিনিধিত্ব নেই। নিয়োগের model যদি মূলত পুরুষদের record থেকে শেখে, তবে সে নারীদের কম নম্বর দিতে পারে।
- **Fairness** হলো এই লক্ষ্য যে, লিঙ্গ বা বয়সের মতো কোনো দলের সদস্য হওয়ার কারণে system কারও সঙ্গে খারাপ আচরণ করবে না।
- **Fit** বলে model তার ডেটার pattern কতটা ভালো শিখেছে।

| Fit | Training data-য় | নতুন ডেটায় | যেমন ছাত্র |
| --- | --- | --- | --- |
| **Underfitting** | খারাপ | খারাপ | যথেষ্ট পড়েনি |
| **Good fit** | ভালো | ভালো | বিষয়টি বুঝেছে |
| **Overfitting** | খুব ভালো | খারাপ | পুরোনো প্রশ্নপত্র মুখস্থ করেছে |

Metric থেকে fit কীভাবে বোঝা যায়, তা দিন 7-এ আছে। দিন 23-এ bias ও fairness আবার আসবে।

## Exam traps and keywords

| প্রশ্নে যা দেখবেন | যা ভাববেন |
| --- | --- |
| "Learns patterns from data without explicit rules" | Machine learning |
| "Neural network with many layers" | Deep learning |
| "Creates new text, images or code" | Generative AI |
| "Plans and completes several steps, uses tools" | Agentic AI |
| "Understands images or video" | Computer vision |
| "Understands human language" | NLP |
| "Uses a trained model on new data" | Inferencing |
| "Great on training data, poor on new data" | Overfitting |
| "Results are worse for one group of people" | Bias, অর্থাৎ fairness-এর সমস্যা |

- **ফাঁদ: AI ও ML একই কথা।** ML হলো AI-এর একটি অংশ।
- **ফাঁদ: সব chatbot-ই generative AI।** বাঁধা menu ও উত্তরের chatbot নিয়ম মেনে চলে।
- **ফাঁদ: algorithm মানেই model।** Algorithm হলো পদ্ধতি, আর model হলো ফল।
- **ফাঁদ: model প্রতিটি প্রশ্ন থেকে শেখে।** শেখা হয় training-এ। Inferencing শুধু model ব্যবহার করে।
- **ফাঁদ: overfitting মানে model চমৎকার।** সে নিজের ডেটা মুখস্থ করেছে, আর নতুন ডেটায় ব্যর্থ হয়।

## Hands-on lab

এটি কাগজে করার অনুশীলন। প্রায় 25 মিনিট নিন।

- [ ] প্রতিটি product-এর জন্য **সবচেয়ে নির্দিষ্ট** শব্দটি বাছুন: rule-based AI, ML, deep learning, GenAI বা agentic AI। একটি করে কারণ লিখুন।
- [ ] দশটিই শেষ না হওয়া পর্যন্ত নমুনা উত্তর ঢেকে রাখুন।
- [ ] উত্তর মিলিয়ে দেখুন। একটি product কয়েকভাবে তৈরি হতে পারে, তাই ভালো কারণ থাকলে ভিন্ন উত্তরও ঠিক হতে পারে।
- [ ] মন থেকে বাক্সের ভেতরের বাক্সগুলো আঁকুন, আর প্রতিটিতে একটি করে product বসান।
- [ ] আজকের শব্দগুলো নিজের ভাষায় glossary-তে যোগ করুন।

| Product | নমুনা উত্তর | কারণ |
| --- | --- | --- |
| 18 °C-এর নিচে চালু হয় এমন thermostat | Rule-based | একটি স্থির নিয়ম, কিছুই শেখা হয় না |
| Phone menu: "sales-এর জন্য 1 চাপুন" | Rule-based | বাঁধা পছন্দ ও বাঁধা উত্তর |
| Email-এর spam filter | ML | Spam চিহ্ন দেওয়া email থেকে শেখে |
| আয়তন ও এলাকা থেকে বাড়ির দামের অনুমান | ML | আগের বিক্রির table থেকে একটি সংখ্যা অনুমান করে |
| Phone-এ face unlock | Deep learning | ছবির জটিল pattern চেনে |
| Meeting-এর কথা থেকে লেখা | Deep learning | শব্দের pattern চেনে |
| একটি বাক্য থেকে ছবি বানায় এমন tool | GenAI | নতুন ছবি তৈরি করে |
| Product-এর বর্ণনা লেখে এমন assistant | GenAI | LLM দিয়ে নতুন লেখা তৈরি করে |
| দেরি হওয়া parcel খুঁজে courier-এর সঙ্গে যোগাযোগ করে বদলি পাঠানোর ব্যবস্থা করে এমন assistant | Agentic AI | Tool দিয়ে কয়েক ধাপে একটি লক্ষ্যের দিকে যায় |
| File বদলায়, test চালায় ও নিজের ভুল ঠিক করে এমন coding assistant | Agentic AI | কাজ করে, ফল দেখে ও পরের ধাপ ঠিক করে |

## Flashcards

- AI, ML ও deep learning-এর সম্পর্ক কী? :: Deep learning হলো ML-এর অংশ, আর ML হলো AI-এর অংশ।
- Neural network কী? :: মস্তিষ্ক থেকে অনুপ্রাণিত একটি model, যার যুক্ত node-গুলো layer-এ সাজানো।
- Deep learning "deep" কেন? :: Neural network-এ অনেক hidden layer থাকে বলে।
- Generative AI এমন কী করে, যা অন্য ML সাধারণত করে না? :: নতুন content তৈরি করে।
- একটি system কখন agentic? :: যখন অল্প তদারকিতে লক্ষ্যের দিকে কাজ করে, ধাপের পরিকল্পনা করে ও tool ব্যবহার করে।
- NLP কী? :: AI-এর যে ক্ষেত্র মানুষের ভাষা নিয়ে কাজ করে।
- LLM কী? :: খুব বড় একটি deep learning model, যা ভাষা বুঝতে ও তৈরি করতে বিপুল লেখা দিয়ে train করা।
- Algorithm না model: training-এর ফল কোনটি? :: Model।
- Inferencing কী? :: নতুন ডেটায় train করা model ব্যবহার করা।
- Overfitting কী? :: Training data-য় খুব ভালো ফল, কিন্তু নতুন ডেটায় খারাপ ফল।
- Underfitting কী? :: Training data-তেও খারাপ ফল।
- Model-এ bias-এর একটি সাধারণ কারণ কী? :: এমন training data, যাতে সবার প্রতিনিধিত্ব নেই।

## Sources

- [Exam guide: domain 1](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/ai-practitioner-01-domain1.html)
- [AI and machine learning compared](https://aws.amazon.com/compare/the-difference-between-artificial-intelligence-and-machine-learning/)
- [Machine learning and deep learning compared](https://aws.amazon.com/compare/the-difference-between-machine-learning-and-deep-learning/)
- [Choosing an AWS machine learning service](https://docs.aws.amazon.com/decision-guides/latest/decision-guides/ml-guide.html)
- [What is a neural network?](https://aws.amazon.com/what-is/neural-network/)
- [What is generative AI?](https://aws.amazon.com/what-is/generative-ai/)
- [What is agentic AI?](https://aws.amazon.com/what-is/agentic-ai/)
- [What are large language models?](https://aws.amazon.com/what-is/large-language-model/)
- [What is NLP?](https://aws.amazon.com/what-is/nlp/)
- [What is computer vision?](https://aws.amazon.com/what-is/computer-vision/)
- [Underfitting and overfitting](https://docs.aws.amazon.com/machine-learning/latest/dg/model-fit-underfitting-vs-overfitting.html)

## Question 1

**Domain:** Fundamentals of AI and ML
**Topic:** AI, ML and deep learning

একজন ছাত্র জানতে চায় artificial intelligence, machine learning ও deep learning-এর সম্পর্ক কী।

কোন বক্তব্যটি সঠিক?

- A. Machine learning সবচেয়ে বড় শব্দ, আর AI তার একটি অংশ
- B. Deep learning হলো machine learning-এর অংশ, যা আবার AI-এর অংশ
- C. AI ও deep learning আলাদা ক্ষেত্র, এদের কোনো পদ্ধতি এক নয়
- D. Deep learning সবচেয়ে বড় শব্দ, আর এর মধ্যে পুরো AI পড়ে

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** AI সবচেয়ে বড় শব্দ। AI-এর যে অংশ ডেটা থেকে শেখে তা ML, আর ML-এর যে অংশ অনেক layer-এর neural network ব্যবহার করে তা deep learning। অন্য বক্তব্যগুলো এই ক্রম উল্টে দেয়, বা একসঙ্গে থাকা ক্ষেত্রকে আলাদা করে।

</details>

## Question 2

**Domain:** Fundamentals of GenAI
**Topic:** Agentic AI

একটি company এমন system চায়, যাকে লক্ষ্য দেওয়া হবে "এই delivery-র অভিযোগটি মেটাও"। System-কে অল্প তদারকিতে order দেখতে হবে, courier-এর সঙ্গে যোগাযোগ করতে হবে, উত্তর দেখে পরের ধাপ ঠিক করতে হবে, আর বদলি পাঠানোর ব্যবস্থা করতে হবে।

কোন শব্দটি এই system-কে সবচেয়ে ভালো (BEST) বর্ণনা করে?

- A. Computer vision
- B. Rule-based automation
- C. Supervised learning
- D. Agentic AI

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** System-টি একটি লক্ষ্যের দিকে যায়, tool ব্যবহার করে ও ফল দেখে পরের ধাপ বাছে, এটিই agentic AI। Computer vision ছবি নিয়ে। Rule-based automation বাঁধা পথে চলে, মুক্ত উত্তর দেখে সিদ্ধান্ত নেয় না। Supervised learning হলো model train করার একটি উপায়, কাজ করে এমন system নয়।

</details>

## Question 3

**Domain:** Fundamentals of AI and ML
**Topic:** Training and inferencing

একটি bank গত মাসে আগের card payment দিয়ে একটি model train করেছে। আজ model-টি প্রতিটি নতুন payment নেয়, আর fraud হওয়ার সম্ভাবনা জানায়।

Model আজ কী করছে?

- A. Inferencing
- B. Training
- C. Labelling
- D. Overfitting

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Inferencing মানে নতুন ডেটায় train করা model ব্যবহার করা। Training হয়েছে গত মাসে, যখন model আগের payment থেকে শিখেছে। Labelling মানে training-এর আগে ডেটায় সঠিক উত্তর যোগ করা। Overfitting বলে এমন model-এর কথা, যা নিজের training data মুখস্থ করেছে।

</details>

## Question 4

**Domain:** Fundamentals of AI and ML
**Topic:** Model fit

একটি model তার training data-র প্রায় সব উদাহরণ ঠিক অনুমান করে। Team নতুন ডেটা দিয়ে test করলে বেশির ভাগ অনুমান ভুল হয়।

কোন শব্দটি এই সমস্যা বর্ণনা করে?

- A. Underfitting
- B. Fairness
- C. Overfitting
- D. Inferencing

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Model নিজের training data মুখস্থ করেছে, আর যা শিখেছে তা নতুন উদাহরণে লাগাতে পারে না, এটিই overfitting। Underfitting হলে training data-তেও ফল খারাপ হতো। Fairness হলো মানুষের বিভিন্ন দলের সঙ্গে কেমন আচরণ হয় তা নিয়ে। Inferencing model-এর স্বাভাবিক ব্যবহার, সমস্যা নয়।

</details>

## Question 5

**Domain:** Fundamentals of AI and ML
**Topic:** NLP and LLMs

একটি hotel group এমন software চায়, যা অতিথিদের লেখা হাজার হাজার review পড়ে জানাবে প্রতিটি ইতিবাচক না নেতিবাচক।

এই কাজটি AI-এর কোন ক্ষেত্রে পড়ে?

- A. Computer vision
- B. Natural language processing
- C. Speech synthesis
- D. Reinforcement learning

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** লেখার মেজাজ বোঝা একটি natural language processing-এর কাজ। Computer vision ছবি ও video নিয়ে কাজ করে। Speech synthesis লেখাকে শব্দে বদলায়। Reinforcement learning হলো পুরস্কারের মাধ্যমে train করার একটি উপায়, review বোঝার ক্ষেত্র নয়।

</details>
