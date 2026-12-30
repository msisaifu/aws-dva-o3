# দিন 16: Retrieval Augmented Generation (RAG) ও vector store

**Domain:** Applications of Foundation Models (28%)

Foundation model শুধু তার training data-তে যা ছিল তা জানে। আপনার ছুটির নিয়ম, গতকালের দাম বা একজন customer-এর চুক্তি সে জানে না। **Retrieval Augmented Generation (RAG)** এই সমস্যার সমাধান করে: আগে সঠিক লেখাটি খুঁজে বের করুন, তারপর সেটি দিয়ে model-কে উত্তর দিতে দিন।

## Objectives

- [ ] দুই বাক্যে RAG ব্যাখ্যা করা, আর এটি কোন সমস্যার সমাধান তা বলা
- [ ] Document থেকে উত্তর পর্যন্ত ধাপগুলো ঠিক ক্রমে সাজানো
- [ ] ব্যবসায় RAG কোথায় কাজে লাগে তা চেনা
- [ ] Amazon Bedrock Knowledge Bases আপনার হয়ে কী করে তা ব্যাখ্যা করা
- [ ] প্রয়োজনের সঙ্গে vector store মেলানো

## Core concepts

### RAG কী

দুটি পরীক্ষার তুলনা করুন। বই বন্ধ রেখে পরীক্ষায় ছাত্র স্মৃতি থেকে উত্তর দেয়, কখনো আন্দাজও করে। **বই খোলা পরীক্ষায়** ছাত্র ঠিক পৃষ্ঠাটি খুঁজে সেখান থেকে উত্তর দেয়। RAG বই-বন্ধ model-কে বই-খোলা model বানায়।

নামেই তিনটি ধাপ আছে:

- **Retrieval**: প্রশ্নের সঙ্গে মেলে এমন অংশ আপনার document-এ খোঁজা।
- **Augmented**: সেই অংশগুলো prompt-এ যোগ করা।
- **Generation**: model সেগুলো থেকে উত্তর লেখে।

RAG **model বদলায় না**। প্রতিটি প্রশ্নে model কী পড়তে পাচ্ছে, শুধু সেটি বদলায়।

### Document থেকে উত্তর

RAG-এর দুটি পর্ব। প্রথমটি document প্রস্তুত করে। এটি একবার চলে, আর document বদলালে আবার চলে। একে বলে **ingestion**।

```flow
Data source-এ থাকা **document**, যেমন একটি Amazon S3 bucket
লেখা **chunk**-এ ভাগ করুন: ছোট ছোট অংশ
একটি **embedding model** প্রতিটি chunk-কে **vector** বানায়: অর্থ বোঝায় এমন কিছু সংখ্যা
Vector-গুলো **vector store**-এ রাখুন, সঙ্গে মূল লেখার link
```

দ্বিতীয় পর্ব প্রতিটি প্রশ্নে চলে:

```flow
User একটি **প্রশ্ন** করে
**একই embedding model** প্রশ্নটিকে vector বানায়
Vector store-এ সবচেয়ে কাছাকাছি অর্থের chunk **খোঁজা হয়**
প্রশ্নের পাশে এই chunk-গুলো **prompt**-এ যোগ হয়
Foundation model **উত্তর** লেখে, উৎসসহ
```

এই খোঁজা অর্থ মেলায়, অক্ষর নয়। "Can I work from home?" প্রশ্নটি "remote work arrangements" নিয়ে লেখা অংশ খুঁজে পায়, যদিও শব্দ প্রায় একটিও মেলে না। এটিই **semantic search**। Embedding ও similarity আছে দিন 8-এ।

**Chunk-এর আকার** গুরুত্বপূর্ণ। বড় chunk-এ প্রশ্নের সঙ্গে সম্পর্কহীন লেখা চলে আসে। খুব ছোট chunk প্রসঙ্গ হারায়। Chunk-গুলোর মধ্যে **overlap** থাকলে একটি বাক্য তার পাশের বাক্য থেকে আলাদা হয়ে যায় না।

### Company কেন RAG ব্যবহার করে

| ব্যবসার প্রয়োজন | RAG কীভাবে সাহায্য করে |
| --- | --- |
| কর্মীরা ভেতরের নিয়ম নিয়ে প্রশ্ন করেন | উত্তর আসে company-র নিজের document থেকে |
| দাম বা নিয়ম প্রতি সপ্তাহে বদলায় | Document বদলে sync করুন। Training লাগে না। |
| User-কে উত্তর যাচাই করতে পারতে হবে | উত্তর তার **উৎস উল্লেখ করতে পারে** |
| Assistant বানিয়ে কথা বলে | তথ্য prompt-এই থাকে, তাই **hallucination**-এর সম্ভাবনা কমে |
| নতুন product-এর support দ্রুত চাই | তার manual data source-এ যোগ করুন |

RAG hallucination কমায়, পুরোপুরি দূর করে না। খোঁজা ভুল অংশ আনলে, বা document ভুল বা পুরোনো হলে, উত্তরও ভুল হয়। তাই মান নির্ভর করে document ও খোঁজার ওপর।

RAG সব সমস্যার উত্তর নয়। এটি **জ্ঞান** যোগ করে। Model-কে বিশেষ **ধরন বা আচরণ** শেখাতে চাইলে prompt ও fine-tuning দেখুন। দিন 17-এ তুলনা আছে।

### Amazon Bedrock Knowledge Bases

এই সব ধাপ আপনি নিজে বানাতে পারেন। **Amazon Bedrock Knowledge Bases** হলো managed উপায়। এটি data source পড়ে, লেখা ভাগ করে, embedding বানায়, জমা রাখে, খোঁজে, আর ফলাফল prompt-এ যোগ করে। এটি শুধু খুঁজে পাওয়া অংশ দিতে পারে, অথবা উৎসসহ তৈরি উত্তর দিতে পারে।

দুটি ধরন আছে:

| | Managed knowledge base | Customer-managed knowledge base |
| --- | --- | --- |
| Vector store | Amazon Bedrock আপনার হয়ে চালায় | আপনি বাছেন, তৈরি করেন ও খরচ দেন |
| নিয়ন্ত্রণ | কম, তবে সহজ | Storage ও setting-এর পুরো নিয়ন্ত্রণ |
| কখন বাছবেন | কম দেখাশোনায় দ্রুত শুরু করতে চাইলে | আগে থেকেই vector store থাকলে, বা বিশেষ setting লাগলে |

AWS এখন বেশির ভাগ ক্ষেত্রে managed ধরনটি পরামর্শ দেয়। পুরোনো উপকরণে শুধু customer-managed ধরনটি আছে, যেখানে সবসময় আপনাকেই vector store বাছতে হয়।

- Managed knowledge base **Amazon S3**, website, Confluence, Microsoft SharePoint ও আরও কিছু উৎস পড়তে পারে। Customer-managed ধরনটি পড়ে Amazon S3 বা একটি custom source।
- Document বদলালে data source **sync** করতে হয়। তার আগে পর্যন্ত উত্তরে পুরোনো version ব্যবহার হয়।
- Knowledge base **structured data**-কেও প্রশ্ন করতে পারে, যেমন Amazon Redshift-এর table। এটি প্রশ্নকে SQL বানায়, তাই embedding লাগে না।

### Vector কোথায় রাখা যায়

**Vector store** বা vector database embedding জমা রাখে, আর সবচেয়ে কাছাকাছিগুলো দ্রুত খুঁজে দেয়। সাধারণত আপনার হাতে থাকা ডেটা ও দক্ষতার সঙ্গে যেটি মেলে সেটিই বাছবেন।

| Service | এটি কী | কখন বাছবেন |
| --- | --- | --- |
| **Amazon OpenSearch Service** | Vector search-সহ একটি search ও analytics engine | বড় পরিসরে দ্রুত search চাইলে, বা keyword ও semantic search একসঙ্গে লাগলে |
| **Amazon Aurora** (PostgreSQL) | `pgvector` extension-সহ একটি relational database | আপনার ডেটা আগে থেকেই Aurora-তে, আর SQL ও vector একসঙ্গে চাইলে |
| **Amazon RDS for PostgreSQL** | `pgvector`-সহ একটি managed PostgreSQL database | আপনি আগে থেকেই RDS-এ PostgreSQL ব্যবহার করলে |
| **Amazon Neptune** (Neptune Analytics) | একটি graph database | **সম্পর্ক** গুরুত্বপূর্ণ হলে: কে কার সঙ্গে যুক্ত |

- **`pgvector`** একটি extension, যা দিয়ে PostgreSQL vector রাখতে ও খুঁজতে পারে।
- **GraphRAG** vector search-এর সঙ্গে সংযুক্ত তথ্যের একটি graph মেলায়। উত্তর কয়েকটি document-এ ছড়িয়ে থাকলে এটি সাহায্য করে। Knowledge Bases এটি Neptune Analytics দিয়ে support করে।
- **Amazon S3 Vectors** exam guide-এর উদাহরণে নেই। তবে documentation এটি পরামর্শ দেয় যখন vector খুব বেশি, খরচ কম রাখতে হবে, আর search তুলনামূলক কম হয়।
- Customer-managed knowledge base কাজ করে OpenSearch, Aurora, Neptune Analytics, S3 Vectors ও অন্য company-র কিছু product-এর সঙ্গে। তালিকায় RDS for PostgreSQL-এর নাম নেই। সেখানে RAG application আপনি নিজে বানান।

Vector কখনো document-এর বিকল্প নয়। Store মূল লেখার link রাখে, তাই application উৎস দেখাতে পারে।

## Exam traps and keywords

| প্রশ্নে যা দেখবেন | যা ভাববেন |
| --- | --- |
| "Answer questions from company documents" | RAG |
| "Up-to-date information without retraining" | RAG |
| "Show the source of each answer" | উৎস উল্লেখসহ RAG |
| "Managed RAG", "least operational effort" | Amazon Bedrock Knowledge Bases |
| "Store and search embeddings" | Vector store |
| "Keyword and semantic search", "search engine" | Amazon OpenSearch Service |
| "Already uses PostgreSQL" | `pgvector`-সহ Aurora বা RDS for PostgreSQL |
| "Relationships between entities", "graph" | Amazon Neptune |
| "Documents changed, but answers are old" | Data source sync করুন |

- **ফাঁদ: RAG model-কে train করে।** Model একই থাকে। শুধু prompt-এ বেশি প্রসঙ্গ যোগ হয়।
- **ফাঁদ: RAG সব hallucination দূর করে।** এটি শুধু সম্ভাবনা কমায়।
- **ফাঁদ: vector store উত্তর লেখে।** এটি শুধু অংশ খুঁজে দেয়। লেখে foundation model।
- **ফাঁদ: যেকোনো database-ই vector store।** Vector search আছে কি না দেখুন, যেমন `pgvector`। পরীক্ষার সাধারণ ভুল option হলো সাধারণ file storage হিসেবে Amazon S3: সাধারণ bucket document রাখে, কিন্তু অর্থ দিয়ে খোঁজে না।

## Hands-on lab

`aif-rag` lab ব্যবহার করুন। Level 1 থেকে 3 দিন 8-এ করেছেন। এবার Level 4 থেকে 7 করুন: **chunk, search, grounded answer**, আর একই কাজ বড় পরিসরে।

- [ ] শুরু করার আগে RAG-এর দুটি পর্ব স্মৃতি থেকে আঁকুন।
- [ ] Level 4 করুন, যেখানে document-কে chunk-এ ভাগ করা হয়। খারাপ জায়গায় কাটা একটি chunk খুঁজুন, আর overlap কী বদলায় দেখুন।
- [ ] Level 5 করুন, search নিয়ে। Document-এর চেয়ে ভিন্ন শব্দে একটি প্রশ্ন করুন, আর দেখুন ঠিক chunk-টি তবুও প্রথমে আসে কি না।
- [ ] Level 6 করুন, যেখানে grounded answer বানানো হয়। পুরো prompt দেখুন: নির্দেশ, খুঁজে পাওয়া chunk ও প্রশ্ন চিনে নিন।
- [ ] Document-এ নেই এমন কিছু জিজ্ঞেস করুন। ভালো application বলে যে সে জানে না।
- [ ] Simulator ব্যবহার করলে model-এর লেখা ও vector বানানো হতে পারে। তখন ধাপের ক্রম ও prompt দেখুন।
- [ ] Lab-এর শেষের clean-up করুন।

## Flashcards

- RAG কী করে? :: আপনার ডেটায় প্রাসঙ্গিক অংশ খোঁজে, আর model উত্তর দেওয়ার আগে সেগুলো prompt-এ যোগ করে।
- RAG কি foundation model বদলায়? :: না। শুধু prompt-এর প্রসঙ্গ বদলায়।
- Ingestion-এর ধাপ কী কী? :: Chunk-এ ভাগ করা, embedding বানানো, vector store-এ রাখা।
- প্রশ্ন ও document-এ একই embedding model কেন লাগে? :: শুধু একই model-এর vector-ই তুলনা করা যায়।
- Semantic search কী? :: শব্দ না মিলিয়ে অর্থ দিয়ে খোঁজা।
- কোন AWS feature managed RAG দেয়? :: Amazon Bedrock Knowledge Bases।
- Knowledge base-এর document বদলালে কী করতে হয়? :: Data source sync করতে হয়।
- `pgvector` কী? :: PostgreSQL-এর একটি extension, যা vector রাখে ও খোঁজে।
- অনেক সম্পর্ক আছে এমন ডেটার জন্য কোন vector store? :: Amazon Neptune (Neptune Analytics)।
- বড় পরিসরে keyword ও semantic search-এর জন্য কোন vector store? :: Amazon OpenSearch Service।
- RAG কেন উত্তরে user-এর আস্থা বাড়ায়? :: এটি উৎসের অংশ উল্লেখ করতে পারে।

## Sources

- [Exam guide: domain 3](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/ai-practitioner-01-domain3.html)
- [What is RAG?](https://aws.amazon.com/what-is/retrieval-augmented-generation/)
- [Amazon Bedrock Knowledge Bases](https://docs.aws.amazon.com/bedrock/latest/userguide/knowledge-base.html)
- [How knowledge bases work](https://docs.aws.amazon.com/bedrock/latest/userguide/kb-how-it-works.html)
- [Data sources and vector stores](https://docs.aws.amazon.com/bedrock/latest/userguide/kb-how-data.html)
- [Managed knowledge bases](https://docs.aws.amazon.com/bedrock/latest/userguide/kb-build-managed.html)
- [Chunking](https://docs.aws.amazon.com/bedrock/latest/userguide/kb-chunking.html)
- [GraphRAG with Neptune Analytics](https://docs.aws.amazon.com/bedrock/latest/userguide/knowledge-base-build-graphs.html)
- [Vector database options](https://docs.aws.amazon.com/prescriptive-guidance/latest/choosing-an-aws-vector-database-for-rag-use-cases/vector-db-options.html)
- [Vector search in OpenSearch Service](https://docs.aws.amazon.com/opensearch-service/latest/developerguide/vector-search.html)
- [Aurora PostgreSQL as a knowledge base](https://docs.aws.amazon.com/AmazonRDS/latest/AuroraUserGuide/AuroraPostgreSQL.VectorDB.html)

## Question 1

**Domain:** Applications of Foundation Models
**Topic:** RAG

একটি company-র HR assistant একটি foundation model ব্যবহার করে। এটিকে বর্তমান ছুটির নিয়ম থেকে উত্তর দিতে হবে, যা বছরে কয়েকবার বদলায়, আর কোন document ব্যবহার করেছে তার নামও বলতে হবে। Company কোনো model train করতে চায় না।

কোন পদ্ধতি এই শর্তগুলো পূরণ করে?

- A. নিয়মটি দিয়ে নতুন একটি model pre-train করা
- B. প্রতিটি পরিবর্তনের পর model fine-tune করা
- C. Model-এর temperature বাড়ানো
- D. Retrieval Augmented Generation ব্যবহার করা

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** RAG প্রতিটি প্রশ্নে বর্তমান নিয়ম খুঁজে prompt-এ যোগ করে এবং উৎস উল্লেখ করতে পারে, কোনো training ছাড়াই। Pre-training ও fine-tuning দুটিই training, আর তথ্যটি কোন document থেকে এসেছে model তা বলতে পারে না। বেশি temperature শুধু উত্তরে বৈচিত্র্য আনে।

</details>

## Question 2

**Domain:** Applications of Foundation Models
**Topic:** Knowledge Bases

একটি ছোট team এমন assistant চায়, যেটি Amazon S3-তে রাখা product manual থেকে উত্তর দেবে। Chunking, embedding ও search-এর code তারা লিখতে চায় না।

Team-এর কোন AWS feature ব্যবহার করা উচিত?

- A. Amazon Bedrock Guardrails
- B. Amazon Bedrock Knowledge Bases
- C. Amazon Bedrock Model Evaluation
- D. Amazon Bedrock Prompt Management

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Knowledge Bases bucket-এর সঙ্গে যুক্ত হয়ে ভাগ করা, embedding বানানো, জমা রাখা ও খোঁজার কাজ সামলায়। Guardrails অবাঞ্ছিত content filter করে। Model Evaluation model-এর মান তুলনা করে। Prompt Management prompt জমা রাখে ও version করে। এই তিনটির কোনোটিই document খোঁজে না।

</details>

## Question 3

**Domain:** Applications of Foundation Models
**Topic:** Vector stores

একটি bank এমন RAG application চায়, যেটি মানুষ, company ও account-এর মধ্যে লুকানো সংযোগ খুঁজে পায়। এখানে সম্পর্কগুলো লেখার মতোই গুরুত্বপূর্ণ।

Embedding কোন service-এ রাখা উচিত?

- A. Amazon Neptune
- B. Amazon RDS for PostgreSQL
- C. Amazon S3 Glacier Deep Archive
- D. Amazon Polly

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Neptune একটি graph service, আর Neptune Analytics vector search-এর সঙ্গে সম্পর্ক ধরে এগোনো মেলায়। RDS for PostgreSQL vector রাখতে পারে, কিন্তু এটি relational database, সংযোগ ধরে এগোনোর জন্য তৈরি নয়। S3 Glacier Deep Archive কদাচিৎ লাগে এমন file রাখে, vector search নেই। Polly লেখাকে কথায় রূপ দেয়।

</details>

## Question 4

**Domain:** Applications of Foundation Models
**Topic:** RAG steps

একটি RAG application-এ user একটি প্রশ্ন লেখেন। Document-গুলো আগেই ভাগ করা, embed করা ও জমা রাখা হয়েছে।

এর ঠিক পরে (NEXT) কী হয়?

- A. প্রশ্নটি দিয়ে foundation model train করা হয়
- B. সব document আবার embed করা হয়
- C. প্রশ্নটিকে embedding-এ রূপান্তর করা হয়
- D. Vector store উত্তর লেখে

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** জমা রাখা vector-এর সঙ্গে তুলনা করতে হলে আগে প্রশ্নটিকে vector হতে হয়। RAG model train করে না। Document বদলালে তবেই আবার embed করা হয়। Vector store মিলে যাওয়া অংশ ফেরত দেয়, আর উত্তর পরে লেখে foundation model।

</details>

## Question 5

**Domain:** Applications of Foundation Models
**Topic:** Benefits of RAG

একটি company তার customer assistant-এ RAG যোগ করে।

Company কোন দুটি সুবিধা আশা করতে পারে? (Select TWO.)

- A. Model আবার train না করেই নতুন তথ্য পাওয়া যায়
- B. Foundation model ছোট হয়ে যায়
- C. Hallucination আর হতে পারে না
- D. উত্তর তার উৎস document উল্লেখ করতে পারে
- E. Prompt-এ input token কমে যায়

<details>
<summary>Answer</summary>

**Answer:** A, D

**Explanation:** RAG প্রশ্নের সময় বর্তমান document পড়ে, আর কোন অংশ ব্যবহার করেছে তা জানে, তাই উৎস উল্লেখ করতে পারে। Model-এর আকার একই থাকে। Hallucination-এর সম্ভাবনা কমে, তবে তবুও হতে পারে। যোগ করা অংশ prompt-কে লম্বা করে, ছোট নয়।

</details>
