# Context engineering and AI agents

**Sources:** aif/day-10.md, aif/day-17.md

## What's on the desk?

- **Instructions** and the user's **request**
- The **conversation** so far
- **Documents** that were found
- **Tools** and their results
- **Memory** from earlier

### Narration

Picture a very clever assistant who has just walked into your office. They know a lot about the world, but nothing about you. They can use only the papers on the desk in front of them.
That desk is the context window. It holds everything that a model can use for one answer.
+ Your instructions are there, and the question.
+ So is the conversation up to now.
+ You can add documents, such as the page about hotels in the travel policy.
+ You can describe tools, such as a flight search, and add what they found.
+ And you can add a note from last month. This traveller likes an aisle seat.
Choosing the right papers at the right time is called context engineering.

## Why not send everything?

- **Quality:** the important fact gets lost
- **Cost:** you pay for every input token
- **Speed:** more text takes longer

### Narration

Modern models have big desks. So why not put the whole filing cabinet on it?
+ Because the one important rule can disappear among five hundred pages. And old papers can mislead the model.
+ You also pay for all of it, with every question.
+ And everybody waits longer.
So send only the sections that matter. Summarise old messages, and take away what's out of date.
How is that different from prompt engineering? Prompt engineering asks, how do I word this? Context engineering asks, what should the model know right now? The first is one part of the second.

## Question 1

**Domain:** Fundamentals of GenAI
**Topic:** Context engineering

A support assistant keeps every message of a chat in its context. After an hour, its answers are slow, and it sometimes follows an address that the customer has already corrected.

Which change is MOST likely to help?

- A. Allow the model to write longer answers
- B. Summarise old messages and remove outdated facts
- C. Add the complete product catalogue to the context
- D. Raise the temperature after each message

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** A shorter, current context is faster to process, and the old address can't mislead the model any more. Longer answers take more time and don't fix the input. A complete catalogue adds even more text that may not matter. A higher temperature makes answers more varied, not more careful.

</details>

## From answering to acting

```flow
**Goal:** book a trip to Perth under AU$900
**Reason:** what is the next step?
**Act:** ask for a tool
**Observe:** read the result
**Finished**, or go back to **Reason**
```

### Narration

A guide book tells you about flights. A travel agent books one. That's the difference between a chatbot and an AI agent.
+ You give an agent a goal, and not a list of steps.
+ It thinks about what to do first.
+ It asks for a tool, such as the flight search.
+ It looks at what came back. The morning flight is full, and that changes the plan.
+ So it goes around again, until the job is done. And if something is unclear or risky, it should stop, and ask a person.
Agentic AI is the general name for systems that work like this.

## Tools and memory

| | What to remember |
| --- | --- |
| **Tools** | The model **asks**, the application **runs** them |
| **Short-term memory** | **One** session |
| **Long-term memory** | **Many** sessions |

### Narration

An agent without tools can only talk. An agent without memory starts from zero each time.
+ Here's a detail that surprises people. The model doesn't run the tool itself. It asks, and your application runs it. That's good news, because your application is the place to check permissions.
+ Short-term memory holds this conversation. When you say, and what about tomorrow, the agent knows what you mean.
+ Long-term memory survives until next month. It keeps your preferences, and facts about you.
Long-term memory doesn't mean that the model was trained again. The notes are stored outside the model, and put back on the desk when they're needed.

## One plug for every tool

- **MCP:** connects an agent to **tools and data**
- **Agent2Agent:** connects **agents** to each other

### Narration

Suppose you have five agents, and ten systems that they need. Must you write special code for every pair? No.
+ Model Context Protocol, or MCP, is an open standard. Think of a USB plug. Many devices, but one shape. Each system offers its tools through an MCP server, and any agent that speaks MCP can use them.
+ A second open protocol is called Agent to Agent. As the name says, it helps agents talk to each other.
MCP isn't a model, and it isn't an AWS service. And a standard plug doesn't make a device safe. You still decide which servers you trust, and what they may do.

## Question 2

**Domain:** Fundamentals of GenAI
**Topic:** Tool use

A clinic's assistant must be able to cancel appointments. A manager asks where the clinic should check that the assistant is allowed to cancel a certain appointment.

Which answer is correct?

- A. In the application that runs the tool
- B. In the training data of the model
- C. In the patient's long-term memory
- D. In the temperature setting of the model

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** The model only asks for a tool with certain values, and the application runs it, so permissions are checked there. Training data shapes what a model has learned, but doesn't control access. Long-term memory stores preferences and facts. Temperature changes how varied the answers are.

</details>

## When one agent isn't enough

| Pattern | How it works |
| --- | --- |
| **Supervisor** | One plans, specialists do the work |
| **Routing** | Send it to the right specialist |
| **Sequential** | One after another |
| **Parallel** | At the same time |
| **Peers** | Equals, with no boss |

### Narration

Give one agent thirty tools and ten pages of instructions, and it can get confused. Then you can split the work between several agents.
+ A supervisor works like the head chef in a kitchen. It makes the plan, gives out the jobs, and puts the plate together.
+ Routing is the person at the front desk. Is this about a visa, or a booking? This way, please.
+ In a sequence, each agent continues what the last one finished.
+ In parallel, one looks for flights while another looks for hotels.
+ And peers discuss a plan as equals.
But every extra agent costs more, takes time, and can make mistakes. Start with one. Split it only when you have a clear reason.

## Agent or workflow?

| | Workflow | Agent |
| --- | --- | --- |
| **Who picks the next step?** | Your code | The model |
| **Best for** | Known steps | Each case is different |
| **Easy to predict?** | More | Less |
| **Cost** | Usually lower | Usually higher |

### Narration

This is the decision that matters most in business. An agent sounds modern, but it isn't always the better choice.
+ In a workflow, your code fixes the order. A model may do one of the steps.
+ An invoice arrives. Read it, check the total, save it. That never changes, so build a workflow. Now compare this. Find out why the customer's deliveries are late, and fix it. Nobody knows the steps yet. That's work for an agent.
+ A workflow is easier to test, because it always takes the same path.
+ And an agent calls the model again and again, so it often costs more.
Ask yourself one question. Can I draw all the steps before the work starts? If you can, choose the workflow.

## Agents at work, safely

- **Good uses:** service, claims, IT support, research
- **Few permissions**, and clear **limits**
- A **person approves** important steps
- On AWS: **Amazon Bedrock AgentCore**

### Narration

An agent that only talks can give you a wrong answer. An agent that acts can do real damage.
+ The good uses have something in common. The work crosses several systems, and no two cases are the same. An insurance agent can collect documents, check the policy, and prepare a decision.
+ Notice that it prepares the decision. Give it only the permissions that it needs, and a maximum number of steps.
+ And before it pays, deletes or books something, let a person approve. This is called a human in the loop.
+ To build and run agents on AWS, use Amazon Bedrock AgentCore. Older courses teach Amazon Bedrock Agents. That's now called Agents Classic, and it's closed to new customers.

## Question 3

**Domain:** Applications of Foundation Models
**Topic:** Agents in business

A shop's AI agent answers complaints and can pay refunds. Last week, it misunderstood a message and paid a large refund to the wrong customer.

Which change reduces this risk MOST directly?

- A. Give the agent access to more tools
- B. Add a second agent that writes friendlier replies
- C. Require a person's approval before large refunds
- D. Store the refund amounts in long-term memory

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** A person who approves large refunds can stop a wrong payment before it happens. More tools give the agent more ways to do damage. Friendlier replies don't change what the agent pays. Memory helps the agent to recall facts, but doesn't stop a wrong action.

</details>

## Recap

- **Context:** the right papers, not all of them
- **Agent:** a goal, tools and a loop
- **MCP:** agents to tools
- **Steps known?** Use a workflow

### Narration

Let's clear the desk.
+ A model works better with a few good papers than with a full cabinet.
+ An agent reasons, acts and looks at the result, until it reaches the goal. The model asks for a tool, and the application runs it.
+ MCP is the common plug between agents and tools.
+ And if you can draw every step in advance, you don't need an agent.
For practice, design a small agent for a travel desk on paper. Give it four tools, and then decide which one must never run without a person saying yes.
