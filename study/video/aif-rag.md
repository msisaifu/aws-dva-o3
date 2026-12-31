# RAG: answers from your own documents

**Sources:** aif/day-16.md

## The open-book exam

- **Retrieval:** find the right text
- **Augmented:** add it to the prompt
- **Generation:** write the answer from it

### Narration

Remember exams at school? In a closed-book exam, you answer from memory, and sometimes you guess. In an open-book exam, you look up the right page first. A foundation model normally sits the closed-book kind. It has never seen your leave policy, so it guesses. Retrieval Augmented Generation, or RAG, hands it the book.
+ First, search your documents for the right passage.
+ Then add that passage to the prompt.
+ And now the model writes its answer with the page in front of it.
The model itself doesn't change at all. It just gets something better to read.

## Before the first question

```flow
**Documents**, for example in Amazon S3
Cut into **chunks:** short passages
An **embedding model** turns each chunk into a **vector**
Vectors are saved in a **vector store**
```

### Narration

Some work has to happen before anyone asks anything. It's called ingestion, and you can think of a librarian who prepares a new collection.
+ The documents arrive, often in an S3 bucket.
+ They're cut into short passages, called chunks. Nobody wants to be handed a whole book when one paragraph is enough.
+ Next, an embedding model turns each chunk into a list of numbers. That list is a vector, and it stands for the meaning of the text.
+ And the vectors go into a vector store, each with a link back to the original.

## When a question arrives

```flow
The **question** becomes a vector, with the **same** embedding model
**Search** for the chunks with the closest meaning
Add the chunks to the **prompt**
The foundation model **answers**, with its sources
```

### Narration

Now Amina, who's new in the company, types a question. Can I work from home?
+ Her question becomes a vector too. It has to be the same embedding model as before, or the numbers can't be compared.
+ The store looks for the closest meaning. It finds a passage about remote work arrangements.
+ That passage is placed in the prompt, beside her question.
+ And the foundation model writes the answer, and can name the document that it used.
Watch the roles here. The vector store finds. The foundation model writes. Questions like to mix those two up.

## Meaning, not matching words

- "Work from home" finds "**remote work** arrangements"
- **Chunks too large:** text that doesn't belong
- **Chunks too small:** the context is lost
- **Overlap** keeps neighbours together

### Narration

Did you notice something odd? Amina's question and the passage shared almost no words.
+ A search that compares meaning, instead of letters, is called semantic search. It's the reason for all those vectors.
+ The size of the chunks matters, though. A very large chunk drags in rules about parking and holidays.
+ A tiny one may say "this needs approval", and nobody can tell what "this" is.
+ So neighbouring chunks often share a little text. That's the overlap, and it stops a sentence from being cut off from the one before.

## Question 1

**Domain:** Applications of Foundation Models
**Topic:** RAG steps

A travel agency has built an assistant with RAG. A customer's question has just been turned into a vector, and the vector store has returned three matching passages.

What happens NEXT?

- A. The vector store writes an answer for the customer
- B. The foundation model is fine-tuned with the passages
- C. The passages are added to the prompt for the foundation model
- D. All documents are split into chunks again

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** The passages found by the search go into the prompt, beside the question, and then the foundation model writes the answer. The vector store only finds text. RAG doesn't train the model. Documents are split again only when they change, not for each question.

</details>

## When is RAG the right answer?

| The need | Why RAG fits |
| --- | --- |
| Facts **change** often | Update the document, not the model |
| Users want **proof** | It can cite its sources |
| The assistant **makes things up** | The facts are in the prompt |

### Narration

How do you recognise a RAG question? Listen for one of three needs.
+ The facts keep changing. If the prices are new every week, you update a file. Nobody has to train anything.
+ People want to check the answer. RAG knows which passages it used, so it can show them.
+ Or the assistant invents things. With the facts in front of it, that becomes less likely.
But RAG adds knowledge, not manners. If a company wants a special tone of voice, better prompts or fine-tuning are the place to look. Fine-tuning means training a model further, with examples.

## What RAG can't promise

- **Fewer** hallucinations, not **none**
- A wrong document gives a **wrong answer**
- The added text makes prompts **longer**

### Narration

It's a good tool, but it isn't magic, and the exam checks whether you know the limits.
+ An invented answer is called a hallucination. RAG reduces them. If an option says that it removes them completely, be suspicious.
+ The answer is only as good as the page. Suppose the search finds the leave policy from three years ago. Amina gets a polite, well written, and wrong answer.
+ And the passages aren't free. They're part of the prompt, so every question sends more text to the model.

## Knowledge Bases: RAG without the plumbing

- **Reads** the documents, splits and stores them
- **Searches**, and adds the results to the prompt
- Returns **passages**, or a finished **answer** with citations
- After a change: **sync** the data source

### Narration

You could build every one of those steps yourself. Or you could let AWS do it. Amazon Bedrock Knowledge Bases is the managed way.
+ It prepares the documents, just like our librarian.
+ It handles the search for every question.
+ And you choose what comes back: only the passages, or a complete answer with its sources.
+ There's one job left for you. When a document changes, sync the data source. Until you do, the assistant keeps answering from the old version.
Today, Bedrock can even run the vector store for you. Older courses describe only the type where you bring your own.

## Question 2

**Domain:** Applications of Foundation Models
**Topic:** Knowledge Bases

A shop uses Amazon Bedrock Knowledge Bases. This morning, an employee replaced the returns policy in the S3 bucket. In the afternoon, the assistant still quotes the old rule.

What is the MOST likely reason?

- A. The foundation model must be trained again
- B. The data source hasn't been synced
- C. The temperature is set too high
- D. The chunks overlap too much

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** A knowledge base answers from the vectors that it stored earlier. Until the data source is synced, they still belong to the old document. RAG needs no training of the model. Temperature changes how varied the wording is, and overlap only repeats a little text between neighbouring chunks.

</details>

## Which vector store?

| You read | Choose |
| --- | --- |
| **Keyword** and semantic search, large scale | Amazon OpenSearch Service |
| Data already in **PostgreSQL** | Aurora or RDS, with `pgvector` |
| **Relationships** between people or things | Amazon Neptune |

### Narration

If you build the search yourself, you have several choices. Don't learn them as a list. Look for the clue in the story.
+ Does it talk about a search engine, with keywords and meaning together? That's OpenSearch.
+ Does the company already keep its data in PostgreSQL? Then stay there. An extension called P.G. vector teaches the database to store and search vectors.
+ Is it about who is connected to whom? That's a graph, and the graph database is Neptune.
And an ordinary S3 bucket? It holds the documents very well. But it can't search them by meaning.

## Question 3

**Domain:** Applications of Foundation Models
**Topic:** Vector stores

A clinic runs its booking system on Amazon Aurora PostgreSQL. It now wants to build an assistant with RAG. The team knows SQL well, and doesn't want to introduce another database.

Where should the team store the embeddings?

- A. In a new Amazon Neptune graph
- B. In a normal Amazon S3 bucket, as text files
- C. In a new Amazon OpenSearch Service domain
- D. In Aurora, with the `pgvector` extension

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** The extension adds vector search to the database that the clinic already runs, and the team keeps working with SQL. Neptune and OpenSearch Service can search vectors too, but each one would be a new system to learn. Text files in a normal bucket can't be searched by meaning.

</details>

## Recap

- **Prepare:** chunk, embed, store
- **Answer:** search, add to the prompt, write
- **Least effort:** Knowledge Bases
- **Old answers:** sync

### Narration

Let's close the book again, and see what stays in your memory.
+ Before the question: cut the documents into chunks, turn them into vectors, and store them.
+ After the question: find the closest passages, put them in the prompt, and let the model write.
+ If somebody asks for managed RAG, it's Knowledge Bases.
+ And if the answers are old, check the sync before you blame the model.
And Amina? She got her answer, and she could check it herself, because the assistant showed her the page.
