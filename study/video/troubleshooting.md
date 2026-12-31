# Troubleshooting DynamoDB, queues and events

**Sources:** manus/day-24.md, gemini/day-22-24.md

## Quiet failures

- A write is **refused**, with capacity to spare
- An order is processed **twice**
- An event **disappears**

### Narration

Some systems fail with a loud crash. Systems built from tables, queues and events usually fail quietly, and somebody notices three days later.
+ Perhaps DynamoDB refuses a write, although you're paying for plenty of capacity.
+ Perhaps a customer is charged twice for one order.
+ Or an event was sent, and it simply never arrived.
Let's solve these cases one by one. None of them is really a mystery, once you know where to look.

## Throttled, but why?

| What you see | Cause |
| --- | --- |
| At the table's own limit | **Too little capacity** |
| Far below the limit, one busy key | **Hot partition** |
| Only an **index** is at its limit | The index **slows the table** |

### Narration

DynamoDB is throttling your writes. That means it's refusing some, because they come too fast. Before you buy more capacity, compare three pictures.
+ If the whole table is at its limit, you really do need more. Use auto scaling, or on-demand mode.
+ If the table is far below its limit, look for one very busy key.
+ And if only a global index is at its limit, that index is holding back the table. Give the index more write capacity, or a better key.
The numbers decide. So look at the consumed capacity of the table, and of each index.

## Spreading one busy key

```flow
All votes go to **`final`**: one partition, throttled
Add a suffix: **`final#1`**, **`final#2`**, **`final#3`**
**Writes** spread over several partitions
**Reads** ask for every suffix, and add up the results
```

### Narration

Here's the busy key. A television show counts votes, and everyone votes for the final at the same moment.
+ Every write goes to the same partition. One partition accepts a thousand write units per second, and not more. On-demand mode doesn't lift that limit.
+ So give the key a small suffix, such as a number.
+ Now the votes land in different places. This is called write sharding.
+ It has a price. To count the votes, you ask for each suffix, and add the results.
What if the problem is reading, and not writing? If the same few items are read all the time, a cache such as DAX is the better cure.

## The query that finds nothing

| Symptom | Reason |
| --- | --- |
| `Query condition missed key schema element` | A condition isn't on the right **key** |
| An empty page, but the item exists | There are **more pages** |
| Missing from an index | The item has **no value** for the index key |

### Narration

Next case. The item is in the table. You can see it in the console. But your query doesn't return it.
+ If you get an error about the key schema, look at the condition. A query must name the partition key, with an equals sign. Other attributes belong in a filter, or in an index.
+ If you get an empty page, look for the last evaluated key in the answer. DynamoDB reads one megabyte, and only then applies your filter. Perhaps nothing on this page matched. The key means, please come back, there's more.
+ And if an item is missing from an index, check whether it has the attribute that the index uses. No attribute, no entry.

## Question 1

**Domain:** Troubleshooting and Optimization
**Topic:** Empty query results

A developer queries a large DynamoDB table with a filter expression. The response contains no items, but it does contain a `LastEvaluatedKey`. The developer knows that matching items exist.

What should the developer do?

- A. Repeat the query with that key as the starting point, until no key is returned
- B. Repeat the same query with exponential backoff, until it returns some items
- C. Move the filter's attribute into the key condition expression
- D. Raise the table's read capacity, and send the query again

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The key shows that the query has read only one page. The matching items may be on a later one. The same request gives the same empty page, however often it is sent. A non-key attribute in the key condition causes an error, and capacity doesn't change which page is read.

</details>

## Try again, or fix it?

| Error | Reaction |
| --- | --- |
| **Throttling**, or 5xx | **Retry**, and wait longer each time |
| **Condition failed** | **Don't retry**. Often a normal answer |
| **Validation** or access denied | **Don't retry**. Fix it |

### Narration

When a call fails, your first instinct is to send it again. Sometimes that helps. Sometimes it's pointless.
+ If the service is busy, wait and repeat. The SDK does this for you. After a server error, be careful. The write may have worked anyway, so it must be safe to do twice.
+ If your condition failed, DynamoDB did its job. You said, create this order only if it doesn't exist. And it does exist. That's an answer, not an accident.
+ And a wrong request, or a missing permission, stays wrong until somebody fixes it.
A useful question to ask is this. Would the same request succeed a second later? If not, don't retry.

## Charged twice

```flow
The function **charges** the customer
It **crashes** before the message is deleted
The message **comes back**
The next run sees the **order ID**, and skips it
```

### Narration

Now the customer who paid twice. No setting on the queue was wrong. Watch what happened.
+ The function charged the card.
+ Then it crashed, one moment before the message was deleted.
+ So the queue did the right thing, and delivered the message again. A FIFO queue would do the same here.
+ The cure is in your code. It must notice that this order was already handled.
This is called idempotency. Doing something twice has the same effect as doing it once. You can't prevent every repeat, but you can make repeats harmless.

## Remembering, safely

- Use the **order ID**, not the message ID
- **Check and write** in one conditional step
- Pass the ID to the **payment provider** too

### Narration

How does the code remember? There are good ways, and there's a popular bad way.
+ Use an ID from the business, such as the order number. If the shop sends the same order again, it gets a new message ID, and you'd miss the repeat.
+ The bad way is to look first, and write later. Two copies of your function can look at the same moment, and both find nothing. So do both in one step. Write this record, but only if it doesn't exist.
+ And when you call a payment provider, send your ID along. Then the provider can recognise a repeat as well.
You don't have to build it all yourself. Powertools for AWS Lambda has idempotency ready to use.

## Question 2

**Domain:** Development with AWS Services
**Topic:** Idempotency

Two copies of a consumer sometimes receive the same booking at nearly the same time. Each one reads the table, finds no booking, and then writes one.

How should the developer prevent the double booking?

- A. Read the table with strong consistency before writing
- B. Wait for one second between the read and the write
- C. Write with a condition that the booking ID doesn't exist yet
- D. Use the SQS message ID as the table's partition key

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** A conditional write checks and saves in one step, so only one copy can succeed. Between a separate read and write there is always a gap, even with strong consistency, and a pause makes it wider. If the sender sends a booking twice, the message IDs differ.

</details>

## The message that always fails

```flow
**Alarm** when the dead-letter queue isn't empty
**Read** the message, and compare it with the log
**Correct** the code or the data
**Redrive:** send it back to the first queue
```

### Narration

Some messages fail every single time. The text is broken, for example. We call that a poison message, and after a few attempts, it should land in a dead-letter queue. But that isn't the end of the story.
+ If nobody watches that queue, you've only moved the problem. So set an alarm.
+ Then read the message. Is it broken, or is your code?
+ Correct the cause.
+ And only then, send the messages back. That's called a redrive. If you do it too early, they all fail again.
One more thing. In a standard queue, a message keeps its original age when it moves. So let the dead-letter queue keep messages for longer than the first queue does.

## The event that never arrived

| Service | Gives up after |
| --- | --- |
| **EventBridge** | 24 hours, up to 185 attempts |
| **SNS** to SQS or Lambda | 23 days |
| **Missing permission** | **At once**, without a retry |

### Narration

Our last case. An EventBridge rule matches an order, but the queue stays empty.
+ If the target was down for a while, EventBridge keeps trying for a day by default.
+ SNS is even more patient, when it delivers to SQS or Lambda.
+ But a missing permission isn't a short interruption. Neither service will try again. The event is gone, unless there's a dead-letter queue.
So check two things. Does the queue's policy allow EventBridge to send messages? And does the rule's target have a dead-letter queue? The metric called Failed Invocations tells you that the rule matched, and the delivery failed. If nothing matched at all, compare the event with the pattern. Even one capital letter makes a difference.

## Question 3

**Domain:** Troubleshooting and Optimization
**Topic:** Undelivered events

An EventBridge rule should send events to a new SQS queue. The queue stays empty, and the rule's `FailedInvocations` metric rises with every event.

What is the MOST likely cause?

- A. The rule's event pattern uses the wrong capital letters
- B. The queue's policy doesn't allow EventBridge to send messages
- C. The queue's visibility timeout is shorter than the work
- D. The event arrives twice, and the queue removes both copies

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The metric counts events that matched the rule but couldn't be delivered, which points to a missing permission. With a wrong pattern, nothing would match, so there would be no failed deliveries. The visibility timeout matters only after a message has arrived, and queues never remove both copies.

</details>

## Recap

- **Capacity left, still throttled:** hot partition
- **Same order twice:** idempotent code
- **Dead-letter queue:** alarm, correct, redrive
- **No permission:** no retry

### Narration

So, those quiet failures have clear explanations.
+ Throttled with capacity to spare? One key is too busy. Spread it.
+ Repeats will happen. Write code that doesn't mind.
+ A dead-letter queue is a waiting room, not a rubbish bin. Watch it, and empty it.
+ And if an event is lost straight away, check the permission.
In the lab, you send the same order twice, and then a broken one. Before you look at the table, write down what you expect to find.
