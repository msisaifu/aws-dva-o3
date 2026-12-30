# Day 13: Infrastructure and cost trade-offs

**Domain:** Fundamentals of GenAI (24%)

Yesterday you chose a service. Today you look underneath it: what the AWS infrastructure gives you, and what you pay for speed, capacity and location. The exam rarely asks for a price. It asks which option costs less, or answers faster, in a given situation.

## Objectives

- [ ] Explain what AWS infrastructure adds in security, compliance, responsibility and safety
- [ ] Match a traffic pattern to on-demand, a service tier, batch or Provisioned Throughput
- [ ] Explain how custom models change the cost
- [ ] Choose between in-Region, geographic and global inference
- [ ] Estimate a monthly token bill

## Core concepts

### What the AWS infrastructure adds

| Benefit | What AWS provides | What you still do |
| --- | --- | --- |
| **Security** | Protected data centres, encryption, and access control with IAM | Give each user and application only the permissions it needs |
| **Compliance** | Audits against standards such as ISO and SOC, and services that are eligible for HIPAA | Make sure that *your* application follows the rules |
| **Responsibility** | Documents such as AI Service Cards, which describe intended uses and limits | Use the model for a suitable purpose, and test it for fairness |
| **Safety** | Tools such as Amazon Bedrock Guardrails, which filter harmful content | Switch them on and configure them |

ISO publishes international standards. A SOC report is an independent auditor's report on a company's controls. HIPAA is a US law that protects health data.

This follows the **shared responsibility model**. AWS protects the infrastructure, and you protect what you put on it. A certified service doesn't make your application compliant by itself.

Two facts about Bedrock come up often:

- AWS and the model companies **don't use your prompts and answers to train** the base models.
- For the models that Bedrock runs, the **model companies don't see** your prompts and answers.

Day 26 covers the security services.

### Ways to pay for a model

Day 9 introduced tokens. On-demand is the normal price for each input and output token. The other options exchange something for a lower price or a firmer promise.

| Option | You pay | You get | You give up |
| --- | --- | --- | --- |
| **On-demand** (Standard tier) | For each token | Flexibility, and no cost when idle | Capacity is shared and has quotas |
| **Priority tier** | A higher price for each token | The fastest responses, with no reservation | Money |
| **Flex tier** | A lower price for each token | Savings | Speed: requests may take longer |
| **Reserved tier** | A fixed price for reserved tokens per minute, for 1 or 3 months | Prioritised capacity for critical applications | Flexibility |
| **Batch** | A lower price, 50% less for selected models | Many prompts in one job, with results in Amazon S3 | An immediate answer |
| **Provisioned Throughput** | By the hour, used or not | A fixed level of throughput | Money when traffic is low |

Not every model supports every option. The exam guide names **token-based pricing**, **provisioned throughput** and **custom models**, so learn those first.

```flow
Can the users wait hours for the result?
**Yes**: batch | **No**: the next question
Is the traffic high, steady and predictable?
**Yes**: compare Provisioned Throughput or the Reserved tier | **No**: on-demand
```

### Custom models cost more than their training

A custom model is a model that you adapted with your own data. Count four costs: preparing the data, training, storing the model, and running it.

In Bedrock, custom models traditionally run on **Provisioned Throughput**, so you pay by the hour even when nobody asks a question. Many courses teach this as a fixed rule. Today, some custom models can also run **on demand**, but only for certain base models, training methods and Regions.

Try a better prompt or RAG first. They need no trained model at all. Day 17 compares these choices.

### The other trade-offs

| You want | It usually means | It costs you |
| --- | --- | --- |
| **Responsiveness** | A small model, the Priority tier, or a Region near the users | Some quality, or a higher price |
| **Availability and redundancy** | More than one Region, or a second model as a backup | More work, more testing, and sometimes duplicate resources |
| **Performance** (quality) | A larger model or a longer prompt | More money and more waiting |
| **Regional coverage** | A model that is offered where you need it | Fewer models to choose from |

You can seldom have all of them. Ask which one the scenario puts first.

Two easy savings lose little: limit the length of the answer, and use **prompt caching** when a long part of the prompt repeats. Cached text costs less and speeds up the answer.

### Cross-Region inference

At busy times, one Region may not have enough capacity for your requests. **Cross-Region inference** lets Bedrock send a request to another Region for processing. It uses an *inference profile*, which names a model and the Regions that a request may go to.

| | In-Region | Geographic | Global |
| --- | --- | --- | --- |
| Where is the request processed? | Only in your Region | In Regions of one geography, such as the US, EU or APAC | In any supported commercial Region in the world |
| Capacity | One Region | More | The most |
| Price | Standard | Standard | About 10% lower than geographic |
| Choose it when | Data must stay in one Region | Data must stay in one geography | Location doesn't matter, and cost does |

- There is no extra charge for the routing. The price depends on the Region that you call **from**.
- The data travels encrypted on the AWS network, not on the public internet.
- AWS CloudTrail records in your source Region where each request was processed.
- Not every model is offered in every way. Check the model first.
- Provisioned Throughput doesn't work through these inference profiles.

> **Data residency** means that data must stay in a certain place. If the law says "only in Sydney", a geographic profile isn't enough, because the Asia Pacific geography includes other countries.

## Exam traps and keywords

| If you see | Think |
| --- | --- |
| "Unpredictable traffic, pay only for use" | On-demand |
| "Overnight", "not urgent", "thousands of documents" | Batch inference |
| "Steady, high volume, guaranteed throughput" | Provisioned Throughput |
| "Data must stay in the EU" | Geographic cross-Region inference |
| "Data must stay in one Region" | In-Region inference |
| "More capacity at the lowest cost, any location" | Global cross-Region inference |
| "Reduce the cost of a long, repeated prompt" | Prompt caching |
| "AWS is certified, so are we compliant?" | No: shared responsibility |

- **Trap: Provisioned Throughput always saves money.** It costs money every hour. It suits steady, high use.
- **Trap: batch makes a chat assistant cheaper.** The user would have to wait for the job to finish.
- **Trap: cross-Region inference is a backup plan for the whole application.** It routes model requests only. Your database and code still run in one Region.
- **Trap: cost means only tokens.** Storage, search, logs and people's time are part of the bill too.

## Hands-on lab

This is a paper exercise of about 30 minutes. **All prices are invented** and chosen to make the arithmetic easy. For a real estimate, use the Bedrock pricing page.

**The case.** A chat assistant has 1,000 conversations a day. One conversation uses 2,000 input tokens and 500 output tokens in total. A month has 30 days. The model costs AU$1 for each million input tokens and AU$4 for each million output tokens.

- [ ] Calculate the input tokens and the output tokens for one month.
- [ ] Calculate the monthly cost, and the cost of one conversation.
- [ ] Start again from the basic case each time, and change only one factor:

| Change | What changes |
| --- | --- |
| A | Answers are twice as long: 1,000 output tokens |
| B | Each conversation includes a long document: 6,000 input tokens |
| C | A small model costs a tenth of the price |
| D | Global inference reduces both token prices by 10% |
| E | Batch reduces both token prices by 50% |
| F | Provisioned Throughput costs AU$20 an hour, all day, every day |

- [ ] For each change, write down what the company gains and what it gives up.
- [ ] Name two costs that this estimate leaves out.
- [ ] Compare your results with the model answer.

**Model answer.** There are 30,000 conversations a month. That is 60 million input tokens (AU$60) and 15 million output tokens (AU$60). The total is **AU$120 a month**, or AU$0.004 for each conversation.

| Change | Monthly cost | What it teaches |
| --- | ---: | --- |
| A | AU$180 | Output tokens are often dearer than input tokens, so long answers add up |
| B | AU$240 | Everything that you put in the prompt is paid for each time |
| C | AU$12 | The choice of model often has the largest effect. Test the quality first. |
| D | AU$108 | A small saving, but only if data may be processed anywhere |
| E | AU$60 | Cheap, but a chat user can't wait. It would suit a nightly report. |
| F | AU$14,400 | 120 times the basic cost at this traffic. It needs much higher, steady use. |

Costs that are missing: the web application, a vector store, logs, monitoring, and the people who check the answers.

## Flashcards

- What does on-demand pricing charge for? :: Each input and output token, with no cost when idle.
- When does batch inference fit? :: For many prompts that can wait, such as an overnight job.
- How are you billed for Provisioned Throughput? :: By the hour, whether you use it or not.
- Which traffic suits Provisioned Throughput? :: High, steady and predictable traffic.
- Which Bedrock tier gives the fastest responses for a higher price? :: Priority.
- Which Bedrock tier lowers the price if requests may take longer? :: Flex.
- What is cross-Region inference? :: Bedrock processes a request in another Region to provide more capacity.
- Geographic or global inference when data must stay in the EU? :: Geographic.
- What do you gain with global inference? :: The most capacity, at about 10% less than geographic inference.
- Does Bedrock use your prompts to train the base models? :: No.
- Does a compliant AWS service make your application compliant? :: No. You are responsible for what you build on it.
- How does prompt caching save money? :: A repeated part of the prompt isn't processed in full each time.

## Sources

- [Exam guide: Fundamentals of GenAI](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/ai-practitioner-01-domain2.html)
- [Amazon Bedrock pricing](https://aws.amazon.com/bedrock/pricing/)
- [Bedrock service tiers](https://docs.aws.amazon.com/bedrock/latest/userguide/service-tiers-inference.html)
- [Batch inference](https://docs.aws.amazon.com/bedrock/latest/userguide/batch-inference.html)
- [Provisioned Throughput](https://docs.aws.amazon.com/bedrock/latest/userguide/prov-throughput.html)
- [Custom models on demand](https://docs.aws.amazon.com/bedrock/latest/userguide/deploy-custom-model-on-demand.html)
- [Cross-Region inference](https://docs.aws.amazon.com/bedrock/latest/userguide/cross-region-inference.html)
- [Global cross-Region inference](https://docs.aws.amazon.com/bedrock/latest/userguide/global-cross-region-inference.html)
- [Prompt caching](https://docs.aws.amazon.com/bedrock/latest/userguide/prompt-caching.html)
- [Bedrock data protection](https://docs.aws.amazon.com/bedrock/latest/userguide/data-protection.html)
- [Bedrock FAQs](https://aws.amazon.com/bedrock/faqs/)
- [Shared responsibility model](https://aws.amazon.com/compliance/shared-responsibility-model/)

## Question 1

**Domain:** Fundamentals of GenAI
**Topic:** Provisioned Throughput

A bank's assistant on Amazon Bedrock receives about the same high number of requests every hour, day and night. The bank needs a fixed level of throughput that is kept for it, and it can commit for six months. The model supports all the options below.

Which option meets this need?

- A. On-demand inference with the Standard tier
- B. Provisioned Throughput
- C. On-demand inference with the Flex tier
- D. Batch inference

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Provisioned Throughput gives a fixed level of throughput at an hourly price, which suits high and steady use. On-demand capacity in the Standard tier is shared and has quotas. The Flex tier lowers the price, but requests may take longer. Batch returns its results later, so an assistant can't use it to answer waiting users.

</details>

## Question 2

**Domain:** Fundamentals of GenAI
**Topic:** Cross-Region inference

A company in Germany uses Amazon Bedrock. Its customer data may be processed in any EU country, but must not leave the EU. At busy times, requests are refused because the Region's limit is reached.

Which solution increases capacity and meets the requirement?

- A. Global cross-Region inference
- B. In-Region inference with longer prompts
- C. Batch inference in a Region in the United States
- D. Geographic cross-Region inference with an EU profile

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** An EU profile spreads requests over several Regions and keeps the processing in that geography. Global inference may process requests anywhere in the world. Longer prompts use more of the quota and make the problem worse. A Region in the United States breaks the rule about location.

</details>

## Question 3

**Domain:** Fundamentals of GenAI
**Topic:** Pricing models

A start-up launches a chat assistant on Amazon Bedrock with a base model. Traffic is low and unpredictable, and there are often no users at night. The start-up doesn't want to pay when nobody uses the assistant.

Which pricing option should the start-up choose?

- A. On-demand, token-based pricing
- B. Provisioned Throughput without a commitment
- C. Provisioned Throughput with a one-month commitment
- D. The Reserved tier for three months

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** On-demand charges only for the tokens that are used, so quiet nights cost nothing. Provisioned Throughput is billed by the hour, even without a commitment. The Reserved tier charges a fixed price for capacity during the whole period, used or not.

</details>

## Question 4

**Domain:** Fundamentals of GenAI
**Topic:** Shared responsibility

A clinic plans an assistant on Amazon Bedrock. A manager says: "AWS has compliance certificates for the service, so our assistant is compliant too."

Which reply is correct?

- A. That is right, because AWS takes over all duties for AI applications
- B. That is right, provided that the clinic uses a model made by Amazon
- C. That is wrong, because the clinic is still responsible for its own data, access and use
- D. That is wrong, because AWS services can't be used for health data

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** Compliance is shared: AWS is responsible for the infrastructure, and the customer for what it builds and how it uses data. AWS doesn't take over the customer's duties, whichever company made the model. Bedrock is HIPAA eligible, so health data isn't excluded in general, but the clinic must set up and use the service correctly.

</details>

## Question 5

**Domain:** Fundamentals of GenAI
**Topic:** Cost trade-offs

A company pays for its Amazon Bedrock assistant by the token. Each request contains the same 5,000-token product manual, and the model writes long answers. Users complain about slow answers, and the bill is too high.

Which TWO changes reduce both the cost and the waiting time? (Select TWO.)

- A. Add a second product manual to each request
- B. Use prompt caching for the repeated manual
- C. Move every request to the Priority tier
- D. Ask for shorter answers and limit the output length
- E. Switch to the largest model available

<details>
<summary>Answer</summary>

**Answer:** B, D

**Explanation:** Caching means that the repeated manual isn't processed in full each time, and shorter answers use fewer output tokens and finish sooner. A second manual adds input tokens to each request. The Priority tier is faster, but costs more. The largest model usually costs more and answers more slowly.

</details>
