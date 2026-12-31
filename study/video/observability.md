# Observability: metrics, logs, traces and alarms

**Sources:** manus/day-22.md, gemini/day-22-24.md

## It's slow, but where?

- **Metric:** how many, how fast, since when?
- **Trace:** where in the chain?
- **Log:** what exactly happened?

### Narration

It's Friday evening, and customers say that the checkout is slow. Six services are involved. Which one do you open first?
+ A metric is a number over time. It tells you that something is wrong, and since when.
+ A trace follows one request from service to service. It shows you where the time went.
+ A log is a message that your code wrote. It tells you why.
That, where, and why. If you can hear which of the three a question is asking for, you've nearly answered it.

## From alarm to cause

```flow
An **alarm** says that something is wrong
A **trace** shows the slow or failing call
The **logs** of that request show the cause
**Repair** it, then check the same metric again
```

### Narration

Let's go back to Friday evening, and do it in order.
+ The alarm wakes you up. It knows that latency is high, but it doesn't know why.
+ So you open a trace of one slow request. The payment call took four seconds. Everything else was quick.
+ Now you know which logs to read, and which request to look for. The payment service was waiting for a lock.
+ You fix it, and then you look at the metric that started all this. If that number hasn't moved, you aren't finished.

## Metrics that tell the truth

- **Percentiles** for latency, not averages
- **Dimensions** split a metric, such as by function
- Never use a **user ID** as a dimension

### Narration

A metric is only useful if it shows what your users feel.
+ Imagine a hundred requests. Ninety-nine are fast, and one takes five seconds. The average still looks fine. The ninety-ninth percentile doesn't hide it. So for latency, choose a percentile.
+ A dimension divides a metric into parts. One line for each function, for example.
+ But every combination becomes its own metric, and you pay for each one. A user ID would give you thousands. Put it in the log instead.

## Three ways to make your own metric

| Way | Choose it when |
| --- | --- |
| **`PutMetricData`** | Any code can make an API call |
| **Embedded metric format** | Lambda, with **no extra call** |
| **Metric filter** | You **can't change** the code |

### Narration

AWS doesn't know how many orders you lost today. That's your number, so you have to send it. There are three ways.
+ You can call the CloudWatch API. It's simple, but every request then waits for that call.
+ In Lambda, there's something better. Write a log line in the embedded metric format, and CloudWatch turns it into a metric afterwards. Your user doesn't wait for it.
+ And if you can't touch the code, let a metric filter count matching lines in the log.
So listen for the clue. No added latency means the embedded format. No code changes means the filter.

## Question 1

**Domain:** Troubleshooting and Optimization
**Topic:** Percentiles

The average latency of an API is 180 ms, and the dashboard looks healthy. Still, a few customers complain every day that a page takes several seconds.

What should the developer add to the dashboard?

- A. The highest number of requests per minute
- B. The average latency over a longer period
- C. The 99th percentile of the latency
- D. The number of log events per minute

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** A high percentile shows what the slowest requests experience, while an average mixes them with many fast ones. A longer period hides them even better. The number of requests or log events says nothing about how long a request takes.

</details>

## Alarms that don't cry wolf

- **3 of 5** minutes over the limit, not one peak
- **Missing data:** decide what silence means
- **Composite alarm:** several signs, one message
- **Anomaly detection:** learns what is normal

### Narration

An alarm that rings every night gets ignored, and then it rings on the night that matters. So make it careful.
+ Ask for several bad minutes, such as three out of five. One short peak won't wake anybody.
+ Then think about silence. If a metric exists only when there's an error, no data is good news. So treat it as not breaching. But for a heartbeat that must arrive every minute, silence is the problem. There, missing data should count as breaching.
+ A composite alarm combines others. Ten alarms for one failure become a single message.
+ And if your traffic changes with the time of day, a fixed limit never fits. Anomaly detection learns the normal pattern.

## One ID through every service

```flow
The API takes a **correlation ID**, or creates one
The function **logs** it, and passes it on
The **SQS message** carries it as an attribute
The second function **logs the same ID**
```

### Narration

An order goes through an API, a function, a queue, and another function. That's three log groups. How do you find one order in all of them?
+ Give the request a label at the front door. That's a correlation ID.
+ Write it in every log line, and hand it to the next service.
+ A queue doesn't pass it on by magic. You have to attach it to the message.
+ Then the last function logs it as well.
Now one search in CloudWatch Logs Insights shows the whole story. Logs Insights charges for the data it scans, so choose a short time range. Showing fewer results doesn't make it cheaper.

## X-Ray: reading a trace

| Word | Meaning |
| --- | --- |
| **Trace** | Everything about **one request** |
| **Segment** | The work of **one service** |
| **Subsegment** | One part of it, such as a **DynamoDB call** |
| **Trace map** | A drawing of all the services |

### Narration

AWS X-Ray collects the traces. Think of a parcel that's scanned at every stop.
+ The trace is the whole journey.
+ A segment is one stop, such as your Lambda function.
+ A subsegment is one thing that happened there. To see your own calls to DynamoDB, you have to instrument the AWS SDK in your code.
+ And the map shows every stop, with errors and waiting times.
For Lambda, turn on active tracing, and allow the role to send the data. For API Gateway, remember that REST APIs support X-Ray, and HTTP APIs don't.
One update. The X-Ray SDKs and the daemon are in maintenance mode, and AWS now recommends OpenTelemetry for new code. X-Ray itself stays.

## Find it, or only read it?

| | Annotation | Metadata |
| --- | --- | --- |
| Can you **search** for it? | **Yes** | No |
| What can it hold? | Text, number, true or false | Anything, even whole objects |
| Example | Customer type | The full response |

### Narration

You can attach your own information to a trace, in two ways. This pair is an exam favourite.
+ Annotations are indexed, so you can search for them. Metadata isn't.
+ But an annotation is small and simple. Metadata can hold nearly anything.
+ So, show me all the traces of gold customers? That needs an annotation. Keep the whole response, in case I want to look? That's metadata.

## Where did my trace go?

- **Default:** the first request each second, and **5%** of the rest
- The **first service** decides for the whole trace
- X-Ray is **not** an audit log

### Narration

You send twenty requests, and X-Ray shows you only a few. Nothing's broken. That's called sampling.
+ By default, X-Ray records the first request each second, and five percent of the others. You can write rules, for example to record every payment, and hardly any health checks.
+ But the decision is made once, at the start of the chain. If the API has already said no, a rule for the service behind it changes nothing.
+ And that's why you can't use traces as a complete record. For every request, use your logs. For who called which AWS API, use CloudTrail.

## Question 2

**Domain:** Troubleshooting and Optimization
**Topic:** Annotations and metadata

A team releases a new version of a service every day. When an error appears, the developer wants to list only the X-Ray traces that were handled by one version.

What should the developer do?

- A. Record the version number as an annotation
- B. Record the version number as metadata
- C. Write the version number in the function's description
- D. Create a sampling rule with a higher rate

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Annotations are indexed, so a filter expression can select traces by version. Metadata is visible only after a trace is opened. A description isn't part of a trace, and a higher rate records more traces without making them easier to select.

</details>

## The zero that lies

- Your code **catches** the error and returns 500
- Lambda counts a **success**: `Errors` stays at 0
- API Gateway counts it in **`5XXError`**
- **`Throttles`** aren't errors either

### Narration

Here's one last surprise. Customers see failures, but the function's error count is zero. How?
+ The code catches the problem, and politely returns a status of five hundred.
+ For Lambda, that was a normal run. It got an answer, so it counts a success.
+ API Gateway looks at the status code, so its metric shows the truth.
+ And a throttled request never even starts. It's in its own metric, called Throttles, and not in the errors.
So never trust one number alone. Measure at the place where the user is.

## Question 3

**Domain:** Troubleshooting and Optimization
**Topic:** Missing data

A small device sends a custom metric to CloudWatch every minute to show that it is working. If the device loses power, the team must be alerted.

How should the developer configure the alarm?

- A. Treat missing data as `notBreaching`
- B. Combine it with an alarm on errors in the logs
- C. Use the average instead of a percentile
- D. Treat missing data as `breaching`

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** A device without power sends nothing, so silence itself must set off the alarm. Counting missing data as good would hide the failure. A device that is off writes no error logs, and the choice of statistic doesn't matter when there is no data.

</details>

## Recap

- **That:** metric and alarm
- **Where:** trace
- **Why:** log, with a correlation ID
- **To search traces:** annotation

### Narration

So, the next time something is slow on a Friday evening, you know the way.
+ A metric tells you that it happened.
+ A trace shows you where.
+ And the logs explain why, if every service writes the same ID.
+ If you want to find a trace again, use an annotation.
In the lab, you break a small API yourself, and then you hunt for the failed request with nothing but its ID.
