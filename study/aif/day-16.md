# Day 16: Retrieval Augmented Generation (RAG) and vector stores

**Domain:** Applications of Foundation Models (28%)

A foundation model knows what was in its training data. It doesn't know your leave policy, yesterday's prices or a customer's contract. **Retrieval Augmented Generation (RAG)** solves this: find the right text first, then let the model answer with it.

## Objectives

- [ ] Explain RAG in two sentences, and the problem that it solves
- [ ] Put the steps from document to answer in order
- [ ] Recognise business cases for RAG
- [ ] Explain what Amazon Bedrock Knowledge Bases does for you
- [ ] Match a vector store to a need

## Core concepts

### What RAG is

Compare two exams. In a closed-book exam, a student answers from memory and sometimes guesses. In an **open-book exam**, the student looks up the right page and answers from it. RAG turns a closed-book model into an open-book one.

The name lists the three steps:

- **Retrieval**: search your documents for passages that fit the question.
- **Augmented**: add these passages to the prompt.
- **Generation**: the model writes the answer from them.

RAG **doesn't change the model**. It changes what the model gets to read for each question.

### From document to answer

RAG has two phases. The first prepares the documents. It runs once, and again when the documents change. This is called **ingestion**.

```flow
**Documents** in a data source, such as an Amazon S3 bucket
Split the text into **chunks**: short passages
An **embedding model** turns each chunk into a **vector**: numbers that stand for its meaning
Save the vectors in a **vector store**, with a link to the original text
```

The second phase runs for every question:

```flow
The user asks a **question**
The **same embedding model** turns the question into a vector
**Search** the vector store for the chunks with the most similar meaning
Add these chunks to the **prompt**, beside the question
The foundation model writes an **answer**, with its sources
```

The search compares meaning, not letters. The question "Can I work from home?" finds a passage about "remote work arrangements", although they share almost no words. This is **semantic search**. Day 8 explains embeddings and similarity.

The **chunk size** matters. Large chunks bring in text that has nothing to do with the question. Very small chunks lose the context. An **overlap** between chunks keeps a sentence from being cut off from its neighbour.

### Why companies use RAG

| Business need | How RAG helps |
| --- | --- |
| Staff ask about internal rules | Answers come from the company's own documents |
| Prices or rules change every week | Update the document and sync it. No training is needed. |
| Users must be able to check an answer | The answer can **cite its sources** |
| The assistant makes things up | The facts are in the prompt, so **hallucinations** are less likely |
| A new product needs support quickly | Add its manual to the data source |

RAG reduces hallucinations, but it doesn't rule them out. If the search finds the wrong passage, or the document is wrong or old, the answer is wrong too. So quality depends on the documents and on the search.

RAG isn't the answer to every problem. It adds **knowledge**. If the model should learn a special **style or behaviour**, look at prompts and fine-tuning. Day 17 compares them.

### Amazon Bedrock Knowledge Bases

You could build all of these steps yourself. **Amazon Bedrock Knowledge Bases** is the managed way. It reads the data source, splits the text, creates the embeddings, saves them, searches, and adds the results to the prompt. It can return only the passages it finds, or a finished answer with citations.

There are two types:

| | Managed knowledge base | Customer-managed knowledge base |
| --- | --- | --- |
| Vector store | Amazon Bedrock runs it for you | You choose, set up and pay for it |
| Control | Less, but simpler | Full control of storage and settings |
| Choose it when | You want to start quickly with little operation | You already have a vector store, or need special settings |

AWS now recommends the managed type for most cases. Older material describes only the customer-managed type, where you always choose a vector store.

- A managed knowledge base can read **Amazon S3**, websites, Confluence, Microsoft SharePoint and more. A customer-managed one reads Amazon S3 or a custom source.
- When documents change, you **sync** the data source. Until then, answers use the old version.
- A knowledge base can also ask questions of **structured data**, such as tables in Amazon Redshift. It turns the question into SQL, so it needs no embeddings.

### Where vectors can be stored

A **vector store**, or vector database, saves embeddings and finds the most similar ones quickly. You usually choose the one that fits the data and skills that you already have.

| Service | What it is | Choose it when |
| --- | --- | --- |
| **Amazon OpenSearch Service** | A search and analytics engine with vector search | You need fast search at large scale, or keyword and semantic search together |
| **Amazon Aurora** (PostgreSQL) | A relational database, with the extension `pgvector` | Your data is already in Aurora, and you want SQL and vectors together |
| **Amazon RDS for PostgreSQL** | A managed PostgreSQL database, with `pgvector` | You already use PostgreSQL on RDS |
| **Amazon Neptune** (Neptune Analytics) | A graph database | **Relationships** matter: who is connected to what |

- **`pgvector`** is an extension that lets PostgreSQL store and search vectors.
- **GraphRAG** combines vector search with a graph of connected facts. It helps when the answer lies across several documents. Knowledge Bases supports it with Neptune Analytics.
- **Amazon S3 Vectors** isn't in the exam guide's examples, but the documentation recommends it for very many vectors at low cost, when searches are less frequent.
- A customer-managed knowledge base works with OpenSearch, Aurora, Neptune Analytics, S3 Vectors and some products from other companies. The list doesn't name RDS for PostgreSQL. There, you build the RAG application yourself.

Vectors aren't a replacement for the documents. The store keeps a link to the original, so the application can show the source.

## Exam traps and keywords

| If you see | Think |
| --- | --- |
| "Answer questions from company documents" | RAG |
| "Up-to-date information without retraining" | RAG |
| "Show the source of each answer" | RAG with citations |
| "Managed RAG", "least operational effort" | Amazon Bedrock Knowledge Bases |
| "Store and search embeddings" | Vector store |
| "Keyword and semantic search", "search engine" | Amazon OpenSearch Service |
| "Already uses PostgreSQL" | Aurora or RDS for PostgreSQL with `pgvector` |
| "Relationships between entities", "graph" | Amazon Neptune |
| "Documents changed, but answers are old" | Sync the data source |

- **Trap: RAG trains the model.** The model stays the same. Only the prompt gets more context.
- **Trap: RAG removes all hallucinations.** It makes them less likely.
- **Trap: the vector store writes the answer.** It only finds passages. The foundation model writes.
- **Trap: any database is a vector store.** Look for vector search, such as `pgvector`. The usual exam distractor is Amazon S3 as plain file storage: a normal bucket holds the documents, but doesn't search by meaning.

## Hands-on lab

Use the lab `aif-rag`. You did Levels 1 to 3 on Day 8. Continue with Levels 4 to 7: **chunks, search, grounded answers**, and the same at scale.

- [ ] Before you start, draw both phases of RAG from memory.
- [ ] Do Level 4, which splits a document into chunks. Look for a chunk that is cut in a bad place, and see what the overlap changes.
- [ ] Do Level 5, the search. Ask a question that uses different words from the document, and check that the right chunk still comes first.
- [ ] Do Level 6, which builds a grounded answer. Look at the full prompt: find the instruction, the retrieved chunks and the question.
- [ ] Ask something that isn't in the documents. A good application says that it doesn't know.
- [ ] If you use a simulator, the model's text and vectors may be made up. Then look at the order of the steps and at the prompt.
- [ ] Do the clean-up at the end of the lab.

## Flashcards

- What does RAG do? :: It finds relevant passages in your data and adds them to the prompt before the model answers.
- Does RAG change the foundation model? :: No. It changes only the context in the prompt.
- What are the steps of ingestion? :: Split into chunks, create embeddings, save them in a vector store.
- Why must the question use the same embedding model as the documents? :: Only vectors from the same model can be compared.
- What is semantic search? :: Search by meaning instead of by matching words.
- Which AWS feature gives you managed RAG? :: Amazon Bedrock Knowledge Bases.
- What must you do when documents in a knowledge base change? :: Sync the data source.
- What is `pgvector`? :: A PostgreSQL extension that stores and searches vectors.
- Which vector store fits data with many relationships? :: Amazon Neptune (Neptune Analytics).
- Which vector store fits keyword and semantic search at large scale? :: Amazon OpenSearch Service.
- Why does RAG help users to trust an answer? :: It can cite the source passages.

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

A company's HR assistant uses a foundation model. It must answer from the current leave policy, which changes several times a year, and name the document that it used. The company doesn't want to train a model.

Which approach meets these requirements?

- A. Pre-train a new model on the policy
- B. Fine-tune the model after each change
- C. Raise the model's temperature
- D. Use Retrieval Augmented Generation

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** RAG looks up the current policy for each question, adds it to the prompt and can cite it, all without training. Pre-training and fine-tuning are both training, and the model can't name the document that a fact came from. A higher temperature only makes answers more varied.

</details>

## Question 2

**Domain:** Applications of Foundation Models
**Topic:** Knowledge Bases

A small team wants an assistant that answers from product manuals in Amazon S3. It doesn't want to write code for chunking, embeddings and search.

Which AWS feature should the team use?

- A. Amazon Bedrock Guardrails
- B. Amazon Bedrock Knowledge Bases
- C. Amazon Bedrock Model Evaluation
- D. Amazon Bedrock Prompt Management

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Knowledge Bases connects to the bucket and handles splitting, embedding, storing and searching. Guardrails filters unwanted content. Model Evaluation compares the quality of models. Prompt Management stores and versions prompts. None of these three searches documents.

</details>

## Question 3

**Domain:** Applications of Foundation Models
**Topic:** Vector stores

A bank wants a RAG application that finds hidden connections between people, companies and accounts. The relationships are as important as the text.

Which service should store the embeddings?

- A. Amazon Neptune
- B. Amazon RDS for PostgreSQL
- C. Amazon S3 Glacier Deep Archive
- D. Amazon Polly

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Neptune is a graph service, and Neptune Analytics combines vector search with following relationships. RDS for PostgreSQL can store vectors, but it is a relational database and isn't built for following connections. S3 Glacier Deep Archive keeps rarely used files and has no vector search. Polly turns text into speech.

</details>

## Question 4

**Domain:** Applications of Foundation Models
**Topic:** RAG steps

In a RAG application, a user types a question. The documents have already been split, embedded and stored.

What happens NEXT?

- A. The foundation model is trained on the question
- B. All documents are embedded again
- C. The question is converted into an embedding
- D. The vector store writes the answer

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The question must become a vector before it can be compared with the stored vectors. RAG doesn't train the model. The documents are embedded again only when they change. The vector store returns matching passages, and the foundation model writes the answer later.

</details>

## Question 5

**Domain:** Applications of Foundation Models
**Topic:** Benefits of RAG

A company adds RAG to its customer assistant.

Which TWO benefits can the company expect? (Select TWO.)

- A. New information is available without retraining the model
- B. The foundation model becomes smaller
- C. Hallucinations can no longer occur
- D. Answers can refer to their source documents
- E. The prompts contain fewer input tokens

<details>
<summary>Answer</summary>

**Answer:** A, D

**Explanation:** RAG reads the current documents at the time of the question, and it knows which passages it used, so it can cite them. The model stays the same size. Hallucinations become less likely, but they still occur. The added passages make prompts longer, not shorter.

</details>
