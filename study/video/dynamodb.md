# DynamoDB: keys, indexes and capacity

**Sources:** labs/dynamodb.md, gemini/day-05-06.md, manus/day-05.md

## Start with the questions you will ask

1. How do I **find** my data?
2. How do I **protect** it when two people write?
3. How much **capacity** do I need?

### Narration

In a relational database, you design the tables first and work out the queries later. In DynamoDB, that approach gets you into trouble.
Here, you start with the questions your application will ask, and design the table to answer them.
+ So first, we'll look at how you find data, with keys and indexes.
+ Then, how you protect it when two people write at once.
+ And finally, how to calculate capacity, because the exam really does ask you to do the sums.

## Choosing keys

- **Partition key:** decides where an item is stored
- **Sort key:** orders items that share a partition key
- **Good partition key:** many values, evenly used

### Narration

Every table has a partition key, and many have a sort key as well.
+ The partition key decides where each item is stored.
+ The sort key puts items with the same partition key in order. For a notes application, the partition key could be the user, and the sort key could be the date. Then one query returns a user's notes in date order.
+ A good partition key has many different values, with traffic spread evenly across them. A customer ID is good. A status or today's date is poor, because all the traffic lands in one place.
That's called a hot partition. It gets throttled even when the table has plenty of capacity left, and that's exactly the clue the exam gives you.

## Get, query or scan?

```flow
Know the full key? **GetItem**
Know the partition key? **Query**
Know neither? Add an **index**, then query
Truly need every item? **Scan**
```

### Narration

How you read depends on what you know.
+ If you know the full key, get the item directly.
+ If you know only the partition key, use a query. It reads just the matching items.
+ If you know neither, and you'll ask this question often, add an index that has the right key.
+ A scan reads the whole table, and you pay for all of it. Keep it for small tables, or for jobs that really do need everything.
And here's a favourite trap. A filter expression runs after the read. It gives you fewer results, but it doesn't save any capacity.

## Question 1

**Domain:** Troubleshooting and Optimization
**Topic:** Query and Scan

A function scans a large orders table with a filter expression to find one customer's orders. The table's partition key is the order ID. Read costs are high.

What should the developer do?

- A. Add more conditions to the filter expression
- B. Create a global secondary index with the customer ID as its partition key
- C. Change the scan to use strongly consistent reads
- D. Run the scan in parallel with several workers

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** With an index on the customer ID, a query reads only that customer's orders. A filter runs after items are read, so extra conditions don't reduce the cost. Strongly consistent reads cost twice as much as eventually consistent ones. A parallel scan is faster but still reads the whole table.

</details>

## Global or local index?

| | Global (GSI) | Local (LSI) |
| --- | --- | --- |
| Partition key | Can be different | Same as the table |
| Create it | **Any time** | Only with the table |
| Strong consistency | **No** | Yes |
| Capacity | Its own | Shares the table's |

### Narration

There are two kinds of index, and four differences to remember.
+ A global index can use a different partition key. A local index keeps the table's partition key, and changes only the sort key.
+ You can add a global index whenever you like. A local index can only be created with the table. So if the question mentions an existing table, the answer is global.
+ A global index can't give you strongly consistent reads. If you write an item and it isn't in the index straight away, that's normal.
+ A global index has its own capacity. If it runs out of write capacity, writes to the main table are throttled too.

## Consistency and what it costs

| Read | Cost for 4 KB |
| --- | --- |
| Eventually consistent, the default | **Half** a unit |
| Strongly consistent | **One** unit |
| Transactional | **Two** units |

### Narration

You also choose how fresh each read must be.
+ By default, reads are eventually consistent. They might miss a very recent write, but they cost half as much.
+ A strongly consistent read shows every earlier write that succeeded, and it costs one full unit.
+ A transactional read costs two units.
If the scenario says that data must be current straight after a write, you want a strongly consistent read, on the table itself.

## Working out capacity

```text
Reads:  round each item up to 4 KB
Writes: round each item up to 1 KB

5 KB items, 30 strong reads a second
  5 / 4 rounds up to 2
  2 x 30 = 60 RCU     (eventual: 30)

2.5 KB items, 10 writes a second
  rounds up to 3
  3 x 10 = 30 WCU
```

### Narration

Now for the sums. Round first, then multiply. That's the whole secret.
+ Reads round up to four kilobytes, and writes round up to one.
Take the first example. Each item is five kilobytes, so it rounds up to two read units. Thirty strongly consistent reads per second needs sixty units. If eventual consistency is good enough, halve it to thirty.
Now the writes. Two and a half kilobytes rounds up to three. Ten writes per second needs thirty write units.
And check the time period. If the question gives you a rate per minute, divide by sixty before you start.

## Question 2

**Domain:** Development with AWS Services
**Topic:** Capacity units

An application makes 40 eventually consistent reads per second. Each item is 7 KB.

How many read capacity units does it need?

- A. 20
- B. 70
- C. 80
- D. 40

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Each 7 KB item rounds up to 8 KB, which is 2 units for a strongly consistent read. Eventually consistent reads cost half of that, so each read costs 1 unit, and 40 x 1 = 40. The figure of 80 is for strongly consistent reads. The figure of 20 ignores the item size, and 70 comes from skipping the rounding.

</details>

## When two people write at once

```flow
Two users read a note at **version 3**
The first saves, and it becomes **version 4**
The second saves, still expecting version 3: **rejected**
The app reloads the note, and the user tries again
```

### Narration

Next, protecting your data. Imagine two people editing the same note.
+ Both of them read it at version three.
+ The first person saves, on the condition that the version is still three. It succeeds, and the version becomes four.
+ The second person saves with the same condition. But the version is four now, so DynamoDB rejects it. Nobody's work is silently lost.
+ The application then reloads the note. Don't just send the same request again, because it will fail again.
This is called optimistic locking, and it's built on conditional writes. The same idea lets you create an item only if it doesn't already exist.

## Transactions and batches

- **Transaction:** all or nothing, up to 100 actions
- **Batch:** can **partly** succeed
- Retry only what was **unprocessed**, with backoff

### Narration

What if several changes belong together?
+ Use a transaction when they must all succeed or all fail, such as creating an order and reducing the stock. It costs twice the normal capacity.
+ A batch only saves you round trips. Some items can succeed while others fail.
+ So check the response for unprocessed items, and retry just those, waiting a little longer each time.

## Expiry and streams

- **TTL:** deletes old items, with no write cost
- Deletion can take **a few days**
- **Streams:** a 24-hour record of changes

### Narration

Two more features appear often.
+ Time to live deletes items after a time that you store on each one. It uses no write capacity, so it's ideal for old sessions.
+ But it isn't exact. An expired item can stay for a few days, so filter it out when you read.
+ A stream records every change for twenty-four hours, and it can trigger a Lambda function. When the question says react to changes in a table, think of streams.

## Question 3

**Domain:** Development with AWS Services
**Topic:** Conditional writes

Two sellers sometimes update the same product at the same time, and one update silently overwrites the other. The solution must not lock the item.

What should the developer do?

- A. Update the item only if its version number hasn't changed
- B. Switch the table to on-demand capacity mode
- C. Read the item with strong consistency before each write
- D. Turn on time to live for the product items

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** A condition on the version number rejects an update that is based on old data. This is optimistic locking. Capacity mode affects throughput and cost. A strongly consistent read still leaves a gap between the read and the write. Time to live deletes expired items.

</details>

## Recap

- **Find:** design keys from your queries, and use a GSI for new ones
- **Protect:** conditional writes and version numbers
- **Capacity:** round up first, then multiply

### Narration

Let's bring it together.
+ To find data, design your keys around your queries. For a new question on an existing table, add a global index.
+ To protect data, use conditional writes with a version number.
+ And for capacity, round the item size up first, then multiply.
Practise the sums until they feel easy, because they're quick marks in the exam. The study guides have more examples, and a lab where you can watch a conditional write fail for yourself.
