# Day 5: DynamoDB

**Domain:** Development with AWS Services (30%)

DynamoDB rewards planning: decide how you will read the data, then design the keys. Today you extend the notes API from Day 4 with an index, safe updates and pagination.

## Objectives

- [ ] Design partition and sort keys from a list of access patterns
- [ ] Explain why a Query is usually better than a Scan
- [ ] Choose between a GSI and an LSI
- [ ] Write a conditional update and handle its failure
- [ ] Page through results correctly

## Core concepts

### Design keys from access patterns

Start with the questions your application asks. For the notes application:

| Access pattern | Key design that answers it |
| --- | --- |
| Get one note by its ID | Partition key `id` on the table |
| List one user's notes, newest first | GSI with partition key `userId` and sort key `createdAt` |

- The **partition key** decides where an item is stored. Choose one with many different values and evenly spread traffic.
- The **sort key** orders items that share a partition key, and allows range queries.
- An item can be up to **400 KB**. Keep large files in S3 and store the object key in the item.

Sort keys can hold a hierarchy. With values such as `2026-12-29#note-17`, `begins_with` can find a whole day or month.

### Query versus Scan

```flow
Do you know the full primary key?
Yes: **GetItem** | No: keep going
Do you know a partition key value, on the table or an index?
Yes: **Query** | No: keep going
Is this a frequent access pattern?
Yes: add a **GSI**, then Query | No: a **Scan** may be acceptable
```

A Scan reads every item and charges for all of it, even if a filter discards most of the results. Its cost and duration grow with the table. A Query reads only the items that match the key condition.

A Scan is reasonable for small tables, one-off exports, or jobs that really do need every item.

### Key conditions and filters

| | Key condition expression | Filter expression |
| --- | --- | --- |
| Runs | Before the read | After the read |
| Reduces capacity used | Yes | **No** |
| Can use | Partition key with `=`, sort key with `=`, `<`, `>`, `BETWEEN` or `begins_with` | Non-key attributes, in a Query |

```python
from boto3.dynamodb.conditions import Attr, Key

response = table.query(
    IndexName="userId-createdAt-index",
    KeyConditionExpression=Key("userId").eq("u-42") & Key("createdAt").begins_with("2026-12"),
    FilterExpression=Attr("archived").eq(False),
    ScanIndexForward=False,      # newest first
    Limit=20,
)
```

`Limit` applies **before** the filter, so this can return fewer than 20 items even when more matches exist.

### GSI or LSI?

| | GSI | LSI |
| --- | --- | --- |
| Partition key | Any suitable attribute | Same as the table |
| When you can create it | Any time | Only with the table |
| Strongly consistent reads | No | Yes |
| Capacity | Its own | Shared with the table |

Choose a GSI unless you need strongly consistent reads and share the table's partition key.

**Projection** controls which attributes are copied to the index: `KEYS_ONLY`, `INCLUDE` or `ALL`. Copying more costs more storage and write capacity. Copying less may need an extra read from the table.

### Consistency

- **Eventually consistent** reads are the default and cost half as much. They may miss a very recent write.
- **Strongly consistent** reads show all earlier successful writes. Set `ConsistentRead=True`. They aren't available on a GSI.

"I wrote an item, then queried the GSI and it wasn't there" is normal behaviour, because GSIs update asynchronously.

### Safe writes

`PutItem` replaces the whole item without warning. `UpdateItem` changes only the attributes you name, and creates the item if it doesn't exist. Conditions make both safer.

| Goal | Condition |
| --- | --- |
| Create only, never overwrite | `attribute_not_exists(id)` |
| Update only if it exists | `attribute_exists(id)` |
| Prevent lost updates (**optimistic locking**) | `version = :expected` |
| Don't let stock go negative | `stock >= :quantity` |

```flow
Two users read a note at version 3
User A saves with the condition `version = 3`: it succeeds, and the version becomes 4
User B saves with the condition `version = 3`: **ConditionalCheckFailedException**
The application tells user B that the note changed, and reloads it
```

For a simple count, an update such as `ADD views :one` is atomic and needs no version. It isn't idempotent, though, so a retry can count twice.

### Transactions

`TransactWriteItems` groups up to 100 actions into an all-or-nothing change, across tables in the same account and Region. It costs twice as much write capacity as standard writes. Use it for changes that must succeed together, such as creating an order and reducing stock.

### Pagination, TTL and streams

| Feature | Key facts |
| --- | --- |
| Pagination | Each Query or Scan call reads up to 1 MB. If `LastEvaluatedKey` is returned, send it as `ExclusiveStartKey`. |
| TTL | A Number attribute with a Unix time in seconds. Items are deleted later, typically within a few days, at no write cost. |
| Streams | A record of item changes, kept for 24 hours. Often used to trigger Lambda. |

### Capacity

| Mode | Choose it when |
| --- | --- |
| On-demand | Traffic is new, unpredictable or spiky. This is AWS's default recommendation. |
| Provisioned, with auto scaling | Traffic is steady and predictable, and cost matters |

**Quick calculation:** one RCU is one strongly consistent read per second of up to 4 KB, or two eventually consistent reads. One WCU is one write per second of up to 1 KB. Round the item size up first.

```text
Items of 5 KB, 30 strongly consistent reads per second
5 / 4 rounds up to 2;   2 x 30 = 60 RCU
Eventually consistent:  60 / 2 = 30 RCU

Items of 2.5 KB, 10 writes per second
2.5 / 1 rounds up to 3;   3 x 10 = 30 WCU
```

## Exam traps and keywords

| If you see | Think |
| --- | --- |
| "Find items by a different attribute" | GSI |
| "Prevent overwriting another user's change" | Conditional write with a version |
| "`ProvisionedThroughputExceededException`" | Backoff, then check for hot keys and capacity |
| "Read immediately after write must be current" | Strongly consistent read on the table |
| "React to changes in a table" | DynamoDB Streams with Lambda |
| "Expire sessions automatically" | TTL |

- **Trap: an empty page means no more results.** Only a missing `LastEvaluatedKey` means that.
- **Trap: retrying a failed condition.** The data has changed, so read it again first.
- **Trap: a strongly consistent read on a GSI.** It isn't supported.
- **Trap: a Boolean or date as a partition key.** Too few values, or all traffic on one value, creates a hot partition.

## Hands-on lab

Extend the notes table and API from Day 4. If you deleted them, create an on-demand table called `notes` with a partition key called `id`.

**Part 1: add an index**

- [ ] Add a GSI called `userId-createdAt-index`, with `userId` as the partition key and `createdAt` as the sort key. Wait for it to become active.
- [ ] Add 30 notes for two users, with `createdAt` in ISO 8601 format and `version` set to 1.
- [ ] Add `GET /users/{userId}/notes` to the API, using a Query on the GSI. Allow `dynamodb:Query` on the **index ARN**, which ends in `/index/userId-createdAt-index`.

**Part 2: conditional update**

- [ ] Use this function for `PUT /notes/{id}`, and return 409 Conflict when it returns false.
- [ ] Update a note with the right version, then repeat the same request. Confirm that the second one gets 409.

```python
from botocore.exceptions import ClientError

def update_title(table, note_id, title, expected_version):
    try:
        table.update_item(
            Key={"id": note_id},
            UpdateExpression="SET title = :t, version = :next",
            ConditionExpression="version = :expected",
            ExpressionAttributeValues={
                ":t": title, ":next": expected_version + 1, ":expected": expected_version,
            },
        )
        return True
    except ClientError as err:
        if err.response["Error"]["Code"] == "ConditionalCheckFailedException":
            return False
        raise
```

**Part 3: pagination and Scan**

- [ ] Query with `Limit=5` and loop until there is no `LastEvaluatedKey`. Count the pages.
- [ ] Run a Query and a filtered Scan for the same user, both with `ReturnConsumedCapacity="TOTAL"`. Write one sentence that explains the difference.
- [ ] Keep the table for the Day 7 project, or delete it.

## Flashcards

- What is the maximum item size? :: 400 KB, including attribute names.
- What must a Query always include? :: An equality condition on the partition key.
- When is a filter expression applied? :: After the items are read, so it doesn't save capacity.
- Can you add an LSI to an existing table? :: No. It must be created with the table.
- How do you sort a Query in descending order? :: Set `ScanIndexForward` to false.
- Which condition stops `PutItem` from overwriting an item? :: `attribute_not_exists` on the key.
- What should you do after `ConditionalCheckFailedException`? :: Read the item again and decide. Don't simply retry.
- How do you know that a Query has finished? :: The response has no `LastEvaluatedKey`.
- How much does a transactional write cost? :: Twice the capacity of a standard write.
- Why might a GSI query miss a new item? :: GSIs are updated asynchronously and are eventually consistent.

## Sources

- [DynamoDB read and write operations](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/read-write-operations.html)
- [DynamoDB constraints](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/Constraints.html)
- [Partition key design](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/bp-partition-key-design.html)
- [Global secondary indexes](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/GSI.html)
- [Query filter expressions](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/Query.FilterExpression.html)
- [Query pagination](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/Query.Pagination.html)
- [Read consistency](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/HowItWorks.ReadConsistency.html)
- [TransactWriteItems](https://docs.aws.amazon.com/amazondynamodb/latest/APIReference/API_TransactWriteItems.html)
- [Time to Live](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/TTL.html)

## Question 1

**Domain:** Troubleshooting and Optimization
**Topic:** Query and Scan

A dashboard scans a 20 GB table with a filter expression to show one customer's 15 orders. The page is slow and uses a lot of read capacity. The table's partition key is `orderId`.

What is the BEST fix?

- A. Add more conditions to the filter expression
- B. Run the Scan with strongly consistent reads
- C. Add a GSI on `customerId` and use a Query
- D. Run the Scan in parallel with more segments

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** A GSI on the customer ID lets a Query read only that customer's orders. A filter runs after the read, so extra conditions don't reduce the cost. Strong consistency doubles the read cost. A parallel scan may finish sooner, but it still reads the whole table and uses capacity faster.

</details>

## Question 2

**Domain:** Development with AWS Services
**Topic:** Conditional writes

A registration function uses `PutItem` with `username` as the partition key. If someone registers a username that is already taken, the existing account is overwritten.

What should the developer change?

- A. Add a condition of `attribute_not_exists(username)`
- B. Use `BatchWriteItem` to write one item at a time
- C. Read the item first with an eventually consistent read
- D. Turn on TTL for the `username` attribute

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The condition is checked as part of the write, so an existing item can't be replaced. `BatchWriteItem` doesn't support conditions and also overwrites. Reading first leaves a gap in which someone else can register the name. TTL deletes items after a set time.

</details>

## Question 3

**Domain:** Development with AWS Services
**Topic:** Pagination

A function runs one Query and returns its results. A customer with a long history sees only part of their data, and no error is logged.

What should the developer do?

- A. Increase the function's memory allocation
- B. Add a sort key condition to the query
- C. Replace the Query with a `GetItem` call
- D. Keep querying while `LastEvaluatedKey` is returned

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** A single Query call reads up to 1 MB, and `LastEvaluatedKey` shows that there may be more. The code must pass it to the next call. Memory doesn't affect the page size. A sort key condition would narrow the results further. `GetItem` returns only one item.

</details>

## Question 4

**Domain:** Development with AWS Services
**Topic:** Transactions

When an order is placed, the application must create the order item and reduce the stock count in another table. Neither change may happen without the other.

Which operation should the developer use?

- A. `BatchWriteItem` with both changes in one request
- B. `TransactWriteItems` with both changes in one request
- C. Two `UpdateItem` calls with exponential backoff
- D. `PutItem`, followed by a stream that updates the stock

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** `TransactWriteItems` applies all of its actions or none, and works across tables. `BatchWriteItem` can partly succeed and can't update a count. Two separate calls can leave one change done and the other not. A stream updates the stock later, so the order could exist without a matching reduction.

</details>

## Question 5

**Domain:** Development with AWS Services
**Topic:** Capacity calculation

A table in provisioned mode receives 25 writes per second. Each item is 3.2 KB, and the writes are standard, not transactional.

How many WCUs are needed?

- A. 25
- B. 80
- C. 100
- D. 200

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Writes round up to the next 1 KB, so 3.2 KB becomes 4 units, and 4 x 25 = 100. The figure of 25 applies the 4 KB read unit to a write. The figure of 80 comes from not rounding up. The figure of 200 is the cost of transactional writes.

</details>
