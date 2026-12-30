# দিন 8: Generative AI কীভাবে কাজ করে

**Domain:** Fundamentals of GenAI (24%)

Generative AI নতুন content তৈরি করে: লেখা, ছবি, audio, video বা code। এটি কীভাবে তা করে, সেই বর্ণনার শব্দগুলো আজ শিখবেন। পরীক্ষায় গণিত আসে না। প্রতিটি অংশ কী কাজে লাগে, তা জানেন কি না সেটাই দেখা হয়।

## Objectives

- [ ] প্রতিদিনের উদাহরণ দিয়ে token, chunking, embedding ও vector ব্যাখ্যা করা
- [ ] Transformer কী করে এবং ভাষার জন্য কেন মানানসই, তা বলা
- [ ] Foundation model, LLM, multi-modal model ও diffusion model আলাদা করা
- [ ] একই prompt-এ ভিন্ন উত্তর কেন আসে, তা ব্যাখ্যা করা

## Core concepts

### Token: model যে টুকরোগুলো পড়ে

Language model পুরো বাক্য একসঙ্গে পড়ে না। আগে লেখাকে **token**-এ ভাগ করা হয়। একটি token হতে পারে একটি শব্দ, শব্দের অংশ বা একটি যতিচিহ্ন। "Unbelievable!" ভাগ হয়ে `un`, `believ`, `able` ও `!` হতে পারে।

- প্রতিটি model নিজের নিয়মে লেখা ভাগ করে। তাই একই লেখার token-সংখ্যা দুই model-এ আলাদা হতে পারে।
- ইংরেজির জন্য একটি মোটামুটি ধারণা: Amazon Titan Text Embeddings V2 model-এর ক্ষেত্রে AWS গড়ে প্রতি token-এ 4.7 character বলে। একই অর্থের জন্য অন্য ভাষায় বেশি token লাগতে পারে।
- একটি model একবারে সর্বোচ্চ যত token সামলাতে পারে, তা হলো **context window**।
- Model-এর দামও token ধরে হিসাব হয়। খরচ নিয়ে আলোচনা দিন 9-এ।

### Embedding ও vector: সংখ্যায় অর্থ

Computer সরাসরি অর্থ তুলনা করতে পারে না, তাই আমরা অর্থকে সংখ্যায় বদলাই।

- **Vector** হলো সংখ্যার একটি তালিকা, যেমন `[0.12, -0.48, 0.90]`।
- **Embedding** হলো এমন একটি vector, যা কোনো লেখা, ছবি বা অন্য কিছুর অর্থ বোঝায়। এটি তৈরি করে একটি **embedding model**।

শহরের একটি মানচিত্র ভাবুন। একই রাস্তার দুটি café-র স্থানাঙ্ক কাছাকাছি। একইভাবে, কাছাকাছি অর্থের জিনিসের embedding-ও কাছাকাছি থাকে। "How do I get my money back?" আর "refund policy"-তে কোনো শব্দ মেলে না, তবু এরা কাছাকাছি। এই নৈকট্য ব্যবহার করা search-এর নাম **semantic search**।

Amazon Titan Text Embeddings V2 default-এ 1,024টি সংখ্যা ফেরত দেয়। চাইলে 512 বা 256-ও নেওয়া যায়। Model শুধু vector বানায়। Vector জমা রাখা ও সবচেয়ে কাছেরগুলো খুঁজে বের করা **vector store**-এর কাজ।

### Chunking: document-কে কাজের টুকরোয় ভাগ করা

**Chunking** একটি লম্বা document-কে ছোট অংশে ভাগ করে, তারপর প্রতিটি অংশের নিজের embedding হয়। 200 পৃষ্ঠার manual-এর জন্য একটিমাত্র vector এতই অস্পষ্ট যে তা দিয়ে কিছু খুঁজে পাওয়া কঠিন। প্রতিটি section-এর আলাদা vector থাকলে সঠিকটি দেখানো যায়।

| Chunk-এর আকার | সুবিধা | অসুবিধা |
| --- | --- | --- |
| ছোট | নিখুঁত মিল | আশপাশের অর্থ হারাতে পারে |
| বড় | বেশি context থাকে | কম নিখুঁত, পরে বেশি token লাগে |

Chunk-গুলো প্রায়ই একটু **overlap** করে, যাতে সীমানায় থাকা কোনো ধারণা দুই ভাগ না হয়ে যায়। Chunking, embedding ও vector store একসঙ্গে কাজ করে Retrieval Augmented Generation (RAG)-এ, যা দিন 16-তে আছে।

| শব্দ | এটি কী | মনে রাখার সহজ উপায় |
| --- | --- | --- |
| Token | Model যে ছোট এককে লেখা পড়ে বা লেখে | শব্দের একটি টুকরো |
| Chunk | Document-এর একটি অংশ, প্রায়ই কয়েক শ token | বই থেকে কাটা একটি অনুচ্ছেদ |
| Vector | সংখ্যার একটি তালিকা | স্থানাঙ্ক |
| Embedding | অর্থ বোঝায় এমন vector | মানচিত্রে একটি ধারণার জায়গা |

### Transformer ও LLM

**Transformer** এক ধরনের neural network। এর মূল ধারণা হলো **self-attention**: প্রতিটি token-এর জন্য অন্য কোন token-গুলো সবচেয়ে গুরুত্বপূর্ণ, model তা বের করে।

এই বাক্যটি দেখুন: "The trophy didn't fit in the bag because it was too big." এখানে "it" মানে কী? Self-attention দিয়ে model "it"-কে "trophy"-র সঙ্গে জুড়তে পারে। পুরোনো network একটির পর একটি শব্দ পড়ত, তাই লম্বা লেখায় এই যোগসূত্র হারাতে পারত। Transformer পুরো sequence একসঙ্গে (parallel) process করে। তাই এটি লম্বা লেখা ভালো সামলায় এবং দ্রুত train হয়।

**Large language model (LLM)** হলো ভাষার জন্য খুব বড় একটি model, যা বিপুল পরিমাণ লেখা দিয়ে train করা। বেশির ভাগই transformer। LLM লেখে **একবারে একটি token** অনুমান করে:

```flow
আপনার prompt **token**-এ ভাগ হয়
প্রতিটি token একটি **embedding** হয়
**Self-attention** token-গুলোকে একে অন্যের সঙ্গে জোড়ে
Model সম্ভাব্য প্রতিটি পরের token-কে একটি **probability** দেয়
একটি token বেছে নিয়ে লেখায় যোগ করা হয়
উত্তর শেষ না হওয়া পর্যন্ত আবার করুন
```

অর্থাৎ LLM জমা রাখা কোনো উত্তর খুঁজে আনে না। এটি সম্ভাব্য লেখা তৈরি করে, আর সম্ভাব্য লেখা ভুলও হতে পারে। এই সীমাবদ্ধতার নাম hallucination, যা দিন 11-তে আছে।

### Foundation model ও তার ধরন

**Foundation model (FM)** হলো একটি বড় model, যা বিস্তৃত ও বৈচিত্র্যময় ডেটায় আগে থেকে train করা এবং অনেক কাজে ব্যবহার করা যায়। প্রচলিত ML model সাধারণত একটি কাজ করে। শূন্য থেকে FM তৈরি করা খুব ব্যয়বহুল, তাই বেশির ভাগ company তৈরি একটি model থেকে শুরু করে।

| ধরন | Input ও output | ব্যবহারের উদাহরণ |
| --- | --- | --- |
| **LLM** | লেখা দেয়, লেখা পায় | একটি চুক্তির সারাংশ করা |
| **Multi-modal model** | একাধিক ধরনের ডেটা, যেমন লেখার সঙ্গে ছবি, audio বা video | ভাঙা যন্ত্রাংশের ছবি নিয়ে প্রশ্ন করা |
| **Diffusion model** | সাধারণত text prompt দেয়, ছবি বা video পায় | বিজ্ঞাপনের জন্য ছবি বানানো |
| **Embedding model** | লেখা বা অন্য content দেয়, vector পায় | Semantic search ও recommendation |

এই ভাগগুলো একে অন্যের সঙ্গে মেশে। LLM এক ধরনের foundation model, আর LLM হিসেবে শুরু হওয়া অনেক model এখন ছবিও নেয়।

**Diffusion model** ছবিতে এলোমেলো noise যোগ করে, তারপর তা সরাতে শেখে। নতুন ছবি বানাতে এটি noise দিয়ে শুরু করে এবং আপনার prompt অনুসরণ করে প্রতি ধাপে একটু করে সরায়। ভাবুন, একটি রুক্ষ পাথর থেকে ধীরে ধীরে মূর্তি ফুটে উঠছে। Stable Diffusion একটি পরিচিত উদাহরণ।

### একই prompt-এ ভিন্ন উত্তর কেন আসে

প্রতি ধাপে model-এর সামনে কয়েকটি সম্ভাব্য token থাকে, প্রতিটির probability আলাদা। ধরুন এ পর্যন্ত লেখা হলো "I hear the hoof beats of"। Model হয়তো *horses*-কে 70%, *zebras*-কে 20% ও *unicorns*-কে 10% দিল। Model এগুলো থেকে **sample** করে। সাধারণত *horses* নেয়, তবে সব সময় নয়। একটি token আলাদা হলে পরের সবকিছু বদলে যায়।

এই আচরণের নাম **nondeterminism**। সৃজনশীল কাজে এটি সাহায্য করে, কিন্তু প্রতিবার হুবহু একই ফল দরকার হলে সমস্যা। **Temperature**-এর মতো setting ঠিক করে বাছাই কতটা সাহসী হবে: মান কম হলে উত্তর বেশি অনুমানযোগ্য হয়। কম মানে বেশি সত্য নয়। এসব setting দিন 15-তে আছে।

## Exam traps and keywords

| প্রশ্নে যা দেখবেন | যা ভাববেন |
| --- | --- |
| "Smallest unit of text that the model processes" | Token |
| "Numerical representation of meaning" | Embedding |
| "Find documents with similar meaning, not the same words" | Embedding ও semantic search |
| "Split long documents before indexing" | Chunking |
| "Weighs the importance of each word in a sequence" | Transformer-এর self-attention |
| "Create an image by removing noise" | Diffusion model |
| "Accepts both images and text" | Multi-modal model |
| "Different answers to the same prompt" | Nondeterminism, যা sampling থেকে আসে |

- **ফাঁদ: token মানেই একটি শব্দ।** এটি শব্দের অংশ বা যতিচিহ্নও হতে পারে।
- **ফাঁদ: chunking আর tokenisation একই।** Tokenisation লেখাকে model-এর জন্য তৈরি করে। Chunking document-কে retrieval-এর জন্য অংশে ভাগ করে।
- **ফাঁদ: embedding model উত্তর লেখে।** এটি vector ফেরত দেয়। উত্তর লেখে text model।
- **ফাঁদ: কম temperature উত্তরকে সঠিক করে।** এটি উত্তরকে বেশি অনুমানযোগ্য করে, কিন্তু ভুল উত্তরও বারবার আসতে পারে।
- **ফাঁদ: সব foundation model-ই LLM।** ছবি তৈরির model-ও foundation model হতে পারে।

## Hands-on lab

আজকের lab `aif-rag`। শুধু Level 1 থেকে 3 করুন: token, embedding ও similarity। Level 4 থেকে 7 দিন 16-র জন্য।

- [ ] শুরুর আগে আপনার অনুমান লিখুন: কোন দুটির অর্থ সবচেয়ে কাছাকাছি? "My parcel is late", "The delivery hasn't arrived", "I want to change my password"।
- [ ] Level 1 করুন, token নিয়ে। একটি ছোট ইংরেজি বাক্যের সঙ্গে একই অর্থের একটি বাংলা বাক্য তুলনা করুন। কোনটিতে বেশি token লাগে, দেখুন।
- [ ] Level 2 করুন, embedding নিয়ে। একটি vector-এ কতটি সংখ্যা আছে দেখুন, আর লক্ষ করুন যে লম্বা বাক্যে vector লম্বা হয় না।
- [ ] Level 3 করুন, similarity নিয়ে। প্রায় কোনো শব্দ মেলে না এমন দুটি বাক্যের মধ্যে বেশি score খুঁজুন।
- [ ] ফলাফল আপনার অনুমানের সঙ্গে মেলান, আর মানচিত্রের উদাহরণ দিয়ে জোরে বলে ব্যাখ্যা করুন।
- [ ] এখানেই থামলে lab-এর শেষের clean-up অনুসরণ করুন।

## Flashcards

- Token কী? :: Model যে ছোট এককে লেখা পড়ে বা লেখে: একটি শব্দ, শব্দের অংশ বা যতিচিহ্ন।
- Embedding কী? :: এমন একটি vector, যা লেখা, ছবি বা অন্য কিছুর অর্থ বোঝায়।
- Vector কী? :: সংখ্যার একটি তালিকা।
- দুটি embedding কাছাকাছি হলে কী বোঝায়? :: জিনিস দুটির অর্থ কাছাকাছি।
- Document chunk করি কেন? :: যাতে search সঠিক অংশটি খুঁজে পায়, পুরো document-এর একটি অস্পষ্ট vector-এর সঙ্গে তুলনা করতে না হয়।
- Self-attention কী করে? :: প্রতিটি token-এর জন্য অন্য কোন token সবচেয়ে গুরুত্বপূর্ণ, তা বের করে।
- LLM কীভাবে উত্তর লেখে? :: Probability থেকে একবারে একটি token অনুমান করে।
- Foundation model কী? :: বিস্তৃত ডেটায় আগে থেকে train করা একটি বড় model, যা অনেক কাজে ব্যবহার করা যায়।
- Multi-modal model কী? :: যে model একাধিক ধরনের ডেটা নিয়ে কাজ করে, যেমন লেখা ও ছবি।
- Diffusion model কীভাবে ছবি বানায়? :: এলোমেলো noise দিয়ে শুরু করে, prompt অনুসরণ করে ধাপে ধাপে তা সরায়।
- একই prompt-এ ভিন্ন উত্তর আসতে পারে কেন? :: Model কয়েকটি সম্ভাব্য token থেকে প্রতিটি পরের token sample করে।

## Sources

- [Exam guide: Fundamentals of GenAI](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/ai-practitioner-01-domain2.html)
- [Amazon Bedrock key terminology](https://docs.aws.amazon.com/bedrock/latest/userguide/key-definitions.html)
- [Amazon Titan Text Embeddings models](https://docs.aws.amazon.com/bedrock/latest/userguide/titan-embedding-models.html)
- [How content chunking works](https://docs.aws.amazon.com/bedrock/latest/userguide/kb-chunking.html)
- [Inference parameters](https://docs.aws.amazon.com/bedrock/latest/userguide/inference-parameters.html)
- [What are transformers?](https://aws.amazon.com/what-is/transformers-in-artificial-intelligence/)
- [What are embeddings?](https://aws.amazon.com/what-is/embeddings-in-machine-learning/)
- [What are foundation models?](https://aws.amazon.com/what-is/foundation-models/)
- [What is Stable Diffusion?](https://aws.amazon.com/what-is/stable-diffusion/)

## Question 1

**Domain:** Fundamentals of GenAI
**Topic:** Embeddings

একটি online shop চায়, customer "coat for rainy days" লিখলে search যেন "waterproof jacket" খুঁজে পায়। এখনকার search শুধু হুবহু শব্দ মেলায়।

কোন GenAI ধারণা নতুন search-টি সম্ভব করে?

- A. Diffusion, যা noise থেকে ফল তৈরি করে
- B. Embedding, যা অর্থকে vector হিসেবে প্রকাশ করে
- C. Tokenisation, যা লেখাকে ছোট এককে ভাগ করে
- D. Temperature, যা output কতটা বৈচিত্র্যময় হবে তা বদলায়

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Embedding কাছাকাছি অর্থের লেখাকে কাছাকাছি রাখে। তাই গুরুত্বপূর্ণ কোনো শব্দ না মিললেও phrase দুটি মেলে। Diffusion ছবি বা video তৈরির একটি উপায়। Tokenisation শুধু লেখা ভাগ করে, অর্থ তুলনা করে না। Temperature model-এর পরের token বাছাইয়ে প্রভাব ফেলে, search কীভাবে পণ্য খোঁজে তাতে নয়।

</details>

## Question 2

**Domain:** Fundamentals of GenAI
**Topic:** Nondeterminism

একটি marketing team একই prompt একটি LLM-এ তিনবার পাঠিয়ে তিনটি ভিন্ন slogan পায়। Prompt, model বা setting কেউ বদলায়নি।

সবচেয়ে সম্ভাব্য (MOST likely) কারণ কী?

- A. প্রতিটি request-এর পর model নিজেকে আবার train করে
- B. Prompt-টি context window-এর চেয়ে লম্বা ছিল
- C. Model প্রতিবার জমা রাখা ভিন্ন একটি উত্তর দেয়
- D. Model কয়েকটি সম্ভাব্য token থেকে প্রতিটি পরের token sample করে

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** LLM সম্ভাব্য প্রতিটি পরের token-কে একটি probability দেয় এবং সেখান থেকে sample করে, তাই প্রতিবার ভাষা বদলাতে পারে। Inference-এ model আবার train হয় না। Prompt বেশি লম্বা হলে error হয় বা লেখা বাদ পড়ে, তিনটি ঠিকঠাক slogan আসে না। LLM লেখা তৈরি করে, জমা রাখা উত্তরের তালিকা থেকে বেছে নেয় না।

</details>

## Question 3

**Domain:** Fundamentals of GenAI
**Topic:** Model types

একটি বীমা company এমন একটি model চায়, যা customer-এর লেখা বর্ণনা ও ক্ষতিগ্রস্ত গাড়ির ছবি একসঙ্গে পড়বে, তারপর দাবির একটি ছোট সারাংশ লিখবে।

কোন ধরনের model এই প্রয়োজনে মানায়?

- A. একটি multi-modal model
- B. একটি text embedding model
- C. শুধু লেখা বোঝে এমন language model
- D. একটি text-to-image diffusion model

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Input-এ লেখা ও ছবি দুটিই আছে। Multi-modal model এগুলো একসঙ্গে process করে সারাংশ লিখতে পারে। Text embedding model সারাংশ নয়, vector ফেরত দেয়। শুধু লেখা বোঝে এমন model ছবি পড়তে পারে না। Text-to-image diffusion model ছবি তৈরি করে, কিন্তু এখানে দরকার ছবি বোঝা।

</details>

## Question 4

**Domain:** Fundamentals of GenAI
**Topic:** Chunking

একটি team তাদের প্রতিটি 300 পৃষ্ঠার manual-এর জন্য একটি করে embedding তৈরি করেছে। Search সঠিক manual খুঁজে পায়, কিন্তু যে অংশে উত্তর আছে তা কখনো পায় না।

Team-এর প্রথমে কী করা উচিত?

- A. Text model-এর temperature বাড়ানো
- B. Manual-এর প্রতিটি পৃষ্ঠাকে ছবিতে বদলানো
- C. Manual-গুলো chunk-এ ভাগ করে প্রতিটি chunk embed করা
- D. Manual দিয়ে নতুন একটি foundation model train করা

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** প্রতিটি chunk-এর আলাদা embedding থাকলে search প্রশ্নের সঙ্গে মেলে এমন অংশটি দেখাতে পারে। Temperature লেখা তৈরির ধরন বদলায়, কী খুঁজে পাওয়া যাবে তা নয়। পৃষ্ঠার ছবি নিজে থেকে search-কে নিখুঁত করে না। Foundation model train করা খুব ব্যয়বহুল, আর তাতে retrieval-এর সমস্যা মেটে না।

</details>

## Question 5

**Domain:** Fundamentals of GenAI
**Topic:** Transformers

একজন manager জানতে চান, যে পুরোনো neural network একটির পর একটি শব্দ পড়ে, তার চেয়ে transformer-ভিত্তিক model লম্বা লেখা কেন ভালো সামলায়।

কোন ব্যাখ্যাটি সঠিক?

- A. এরা training-এর সব document জমা রাখে এবং প্রতিটি prompt-এর জন্য তা খোঁজে
- B. এরা self-attention দিয়ে লেখার সব অংশকে একে অন্যের সঙ্গে সম্পর্কিত করে
- C. এরা ভাষা বিশেষজ্ঞদের হাতে লেখা ব্যাকরণের নিয়ম মেনে চলে
- D. এরা অনেক ছোট ধাপে লেখা থেকে noise সরায়

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Self-attention দিয়ে model হিসাব করে একটি token অন্যগুলোর কাছে কতটা গুরুত্বপূর্ণ, এমনকি দূরে থাকলেও। Transformer pattern শেখে, training-এর document খোঁজে না। এর ভাষার দক্ষতা training থেকে আসে, হাতে লেখা নিয়ম থেকে নয়। ধাপে ধাপে noise সরানো diffusion model-এর বর্ণনা।

</details>
