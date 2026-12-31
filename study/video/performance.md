# Performance: Lambda, APIs and caching

**Sources:** manus/day-23.md, gemini/day-22-24.md

## Slow is not a diagnosis

- Waiting for a **new environment**
- Waiting for the **processor**
- Waiting for **another service**
- Doing the **same work** again

### Narration

A doctor doesn't prescribe a tablet because you say, I feel bad. And you shouldn't add memory just because somebody says, it's slow.
+ A slow function may be waiting for Lambda to start a new environment.
+ It may need more processing power.
+ It may be waiting for a database, or for someone else's API.
+ Or it may be answering a question that it already answered a second ago.
Four causes, and four different cures. The exam puts all four cures in the options, so you have to find the cause first.

## Read the report line

```text
REPORT  Duration: 812 ms
        Billed Duration: 1105 ms
        Memory Size: 512 MB
        Max Memory Used: 96 MB
        Init Duration: 292 ms
```

- **`Init Duration`:** only after a cold start
- **`Max Memory Used`:** is it close to the limit?

### Narration

After each run, Lambda writes a small report in the log. It's your first piece of evidence.
+ Here, the code ran for about eight hundred milliseconds. But the customer waited longer than that.
+ Why? Because this was a cold start. The init duration is the time to load the code and start it. The normal duration metric doesn't include it, but your user feels it.
+ Then compare the memory. This function used less than a hundred megabytes, so it isn't running out. That still doesn't tell us whether it needs more processor, as you'll see in a moment.

## Curing a cold start

| Cure | Good to know |
| --- | --- |
| **Smaller package** | Free, so do it first |
| **SnapStart** | Java, Python and .NET. Published versions only |
| **Provisioned concurrency** | Any runtime. You pay while it's on |

### Narration

If only the first calls are slow, it's a cold start.
+ Begin with the free cure. Fewer libraries, and a smaller package, load faster. By the way, moving code into a layer doesn't help. The layer must be loaded too.
+ SnapStart starts your function from a saved picture of its memory. But there's a catch. Many environments share that picture, so create random IDs and network connections after the restore, not before.
+ Provisioned concurrency keeps environments ready. If you know that the rush begins at nine, schedule it for just before nine, and turn it down afterwards.
A question about Node.js and strict response times? SnapStart doesn't support it, so provisioned concurrency is what's left.

## Does it think, or does it wait?

| Memory | Resizing an image | Waiting for an API |
| --- | --- | --- |
| **128 MB** | 8 s | 1 s |
| **512 MB** | 2 s | 1 s |
| **1,024 MB** | 1 s | 1 s |

### Narration

In Lambda, more memory also means more processor. So does that make everything faster? Look at these two functions. The times are invented, but the pattern is real.
+ With little memory, resizing the image takes eight seconds.
+ With four times the memory, it takes two. Same price, because you pay for memory multiplied by time.
+ Double it again, and it takes one second. Still the same price, and eight times faster.
Now look at the last column. That function only waits. More memory changes nothing, except the bill.
So if it thinks, add memory. If it waits, fix what it's waiting for. AWS Lambda Power Tuning can measure your own function for you.

## Question 1

**Domain:** Troubleshooting and Optimization
**Topic:** Finding the cause

A Lambda function calls a partner's API and returns the answer. It takes 3 seconds. A developer doubles the memory twice, and it still takes 3 seconds.

What is the BEST next step?

- A. Double the memory again
- B. Trace the call to the partner, and see if the answer can be cached
- C. Set reserved concurrency for the function
- D. Move the partner's client library to a Lambda layer

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** The time didn't change with more CPU, so the function is waiting and not calculating. The cure is a faster dependency or fewer calls to it. Reserved concurrency controls how many copies run, and a layer only changes how the code is packaged.

</details>

## How many copies are running?

```flow
**Requests per second** × **average seconds** = **concurrency**
100 requests × 0.5 seconds = **50** environments
100 requests × 0.25 seconds = **25** environments
```

### Narration

One environment handles one request at a time. So how many do you need? There's a short sum for that, and it comes up in the exam.
+ Multiply the requests per second by the average time in seconds.
+ A hundred requests per second, half a second each. That's fifty environments at the same time.
+ Make the function twice as fast, and you need only half as many. So speed is also a way out of throttling.
If requests are throttled, you can shorten the duration, ask for a higher limit, or put a queue in front, if the user doesn't need the answer at once.

## The database is full

```flow
500 environments want **500 connections**
**Amazon RDS Proxy** shares a small pool
The database sees only a **few** connections
```

### Narration

Fifty copies of a function are no problem for Lambda. But each one opens its own connection to the database.
+ At a peak, five hundred environments want five hundred connections. A relational database can't take that, and it says, too many connections.
+ RDS Proxy stands in between, like a receptionist. It keeps a few lines open, and shares them.
+ The database sees a few connections, however many copies are running.
Would a pool inside the function help? Not much. An environment works on one request at a time, so it needs only one connection anyway. Open it outside the handler, and use it again.

## Question 2

**Domain:** Troubleshooting and Optimization
**Topic:** Concurrency

A Lambda function receives 200 requests per second, and each one takes 400 ms on average. The function's reserved concurrency is 50, and many requests are throttled.

Which change removes the throttling without raising the limit?

- A. Increase the function's timeout to 60 seconds
- B. Move the client's setup code into the handler
- C. Record more of the requests with X-Ray
- D. Shorten the average duration to 200 ms

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** At 400 ms, the function needs 200 x 0.4 = 80 environments. At 200 ms, it needs 200 x 0.2 = 40, which fits under 50. A longer timeout doesn't speed anything up. Setup inside the handler makes each request slower, and tracing only observes.

</details>

## Which cache?

| Cache | Choose it for |
| --- | --- |
| **CloudFront** | Files and pages, all over the world |
| **API Gateway cache** | The same `GET` on a **REST API** |
| **DAX** | **DynamoDB** only, in microseconds |
| **ElastiCache** | Database results, sessions, rankings |

### Narration

The fastest work is the work that you don't do. A cache keeps an answer, and gives it out again. The question is where to keep it.
+ CloudFront keeps copies close to your users, wherever they live.
+ API Gateway can answer a repeated request without calling your function at all. It's charged by the hour, even when nobody asks.
+ DAX sits in front of DynamoDB, and you change almost no code. But it can't help with a strongly consistent read. That goes straight through to the table.
+ ElastiCache works with anything. Choose Valkey or Redis for rankings, or if the cache must survive a failure. Choose Memcached for a simple cache that uses many processor cores.

## The old price problem

- **Lazy loading:** ask the cache first, fill it after a miss
- **Expiry time:** limits how old an answer can be
- When the data changes, **delete the key**
- Different answers need different **cache keys**

### Narration

Every cache has a dark side. A shop lowers a price, and customers still see the old one.
+ Most applications use lazy loading. If the answer isn't in the cache, read the database, and keep a copy.
+ Give each copy an expiry time, so it can't stay old forever.
+ And when the price changes, delete the copy at once. The next reader brings in the new price, and everything else stays fast.
+ There's a more dangerous mistake. If the answer depends on the user, the user must be part of the cache key. If not, Anna opens her orders, and she sees Ben's.

## Question 3

**Domain:** Troubleshooting and Optimization
**Topic:** Choosing a cache

A quiz application shows a ranking of its 100 best players, which changes every few seconds. If a cache node fails, the ranking must stay available.

Which solution fits BEST?

- A. ElastiCache for Valkey with replicas, and a sorted set
- B. ElastiCache for Memcached with several nodes
- C. An API Gateway cache with the default expiry time
- D. DynamoDB Accelerator with strongly consistent reads

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** A sorted set keeps the players in order, and a replica takes over if a node fails. Memcached has neither sorted sets nor replication. An API Gateway cache keeps an answer for 300 seconds by default, so the ranking would be old. DAX passes strongly consistent reads on to the table.

</details>

## Recap

- **First calls only:** cold start
- **It thinks:** memory. **It waits:** fix the other side
- **Too many connections:** RDS Proxy
- **Same question again:** cache

### Narration

Let's see your new prescription pad.
+ If only the first calls are slow, cure the cold start.
+ If it's thinking, give it memory. If it's waiting, look at what it waits for.
+ If the database is full, use RDS Proxy.
+ And if it's always the same question, keep the answer.
In the lab, guess first how much faster each function gets with more memory. Then measure it. The surprise is what you'll remember.
