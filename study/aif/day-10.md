# Day 10: Context engineering and agentic AI

**Domain:** Fundamentals of GenAI (24%)

A model knows only what it learned in training and what you send with the request. **Context engineering** decides what you send. **Agentic AI** goes one step further: the model can also choose actions and work towards a goal. Both topics are named in version 1.2 of the exam guide, and many older courses leave them out.

## Objectives

- [ ] Explain what goes into a context window, and why more isn't always better
- [ ] Say what an AI agent is, and how it differs from a chatbot and a fixed workflow
- [ ] Describe tool use, memory management and workflow orchestration
- [ ] Recognise the common multi-agent patterns and ways to communicate
- [ ] Explain what Model Context Protocol (MCP) is for

## Core concepts

### Context engineering

The **context window** is everything that a model can take into account for one answer. Think of a desk: only the papers on the desk can be used, and the desk has a fixed size.

**Context engineering** means choosing the right information for that desk, at the right time.

| What goes in | Example for a travel assistant |
| --- | --- |
| **Instructions** | "You help staff book travel. Follow the travel policy." |
| **The user's request** | "I need to be in Perth on Tuesday." |
| **Conversation history** | The traveller has already chosen a morning flight |
| **Retrieved information** | The section of the policy about hotels |
| **Tool descriptions and results** | A flight search tool, and the flights that it found |
| **Memory** | This traveller prefers an aisle seat |

Why not send everything?

- **Quality:** important facts can get lost among many unimportant ones. Old or conflicting text also misleads the model.
- **Cost:** every input token is paid for.
- **Speed:** more tokens take longer to process.
- **Limit:** the window has a maximum size.

Common techniques are to retrieve only the relevant sections, summarise old messages, remove what is out of date, and load a tool or a document only when it is needed.

| | Prompt engineering | Context engineering |
| --- | --- | --- |
| Question | How do I word the instruction? | What information should the model have now? |
| Covers | The prompt text | Prompt, history, documents, tools and memory |

Prompt engineering is one part of context engineering. Day 18 covers prompt techniques.

### What an agent is

An **AI agent** is software that receives a goal, decides which steps to take, uses tools, and checks the results. People set the goal, and the agent chooses the next action. **Agentic AI** is the general name for systems that work this way.

```flow
**Goal**: "Book a trip to Perth under AU$900"
**Reason**: the model decides the next step
**Act**: it asks for a tool, such as flight search
**Observe**: it reads the tool's result
Not finished: go back to **Reason** | Finished: give the **answer** | Unsure or risky: **ask a person**
```

| | Chatbot | Fixed workflow | Agent |
| --- | --- | --- | --- |
| Who chooses the steps? | There is usually one step: answer | The developer, in advance | The model, while it works |
| Good for | Questions and answers | The same process every time | Tasks where the steps change |
| Weak point | Can't act by itself | Can't handle surprises | Less predictable, more cost and risk |

If the steps never change, a fixed workflow is cheaper and easier to test. Day 17 covers this choice in business.

### Tools, memory and orchestration

**Tool use** lets an agent do more than write text. A tool can search a database, call an API or run code. The model doesn't run the tool itself. It **asks** for the tool with certain values, and the application runs it and returns the result. That is where you check permissions.

**Memory management** decides what the agent remembers. A model forgets everything between requests, unless the application sends it again.

| | Short-term memory | Long-term memory |
| --- | --- | --- |
| Lasts for | One session | Many sessions |
| Holds | The latest messages and results | Preferences, facts and summaries |
| Example | "What about tomorrow?" refers to the last question | "Prefers an aisle seat" |

**Workflow orchestration** coordinates the steps: their order, what runs in parallel, what happens after an error, and when a person must approve.

### Several agents together

One agent with too many tools and instructions can become confused. A **multi-agent system** gives each agent one speciality and its own context.

| Pattern | How it works | Travel example |
| --- | --- | --- |
| **Supervisor** (orchestrator) | One agent plans, gives work to specialists and combines the results | A lead agent uses a flight agent and a hotel agent |
| **Routing** | A first step sends the request to the right specialist | Visa question or booking question? |
| **Sequential** | Each agent works on the result of the one before it | Find, then check the policy, then write the itinerary |
| **Parallel** | Several agents work at the same time on independent parts | Flights and hotels are searched together |
| **Peer collaboration** | Equal agents exchange ideas without a central boss | Two agents criticise and improve a plan |

Agents can communicate in several ways:

- **Request and response**: one agent asks another and gets an answer.
- **Shared memory**: agents read and write in one common place.
- **Messages or events**: agents send messages through a queue, and others react.

More agents bring more cost, more waiting and more places for errors. Start with one agent, and split it only for a clear reason.

### Model Context Protocol (MCP)

Without a standard, each AI application needs special code for each system. **Model Context Protocol (MCP)** is an open standard for connecting AI applications and agents to external tools and data. Think of USB: one type of plug for many devices.

- The **MCP host** is the AI application, for example an assistant.
- An **MCP client** inside the host keeps the connection to one server.
- An **MCP server** offers tools and data, for example from a calendar or a database.

MCP isn't a model, and it doesn't decide what the agent does. It also doesn't make a server trustworthy: you still need permissions and approved servers.

**Agent2Agent (A2A)** is another open protocol, made for communication **between agents**. The simple rule is: MCP connects an agent to its tools and data, and A2A connects an agent to other agents. The border isn't strict, because MCP can also carry messages between agents. The exam guide names MCP.

### Where this runs on AWS

- **Amazon Bedrock AgentCore** runs and manages agents. Its parts include Runtime, Memory, and Gateway, which turns APIs and Lambda functions into MCP-compatible tools.
- **Strands Agents** is an open-source SDK for building agents in code.
- **Amazon Bedrock Agents** is now called **Amazon Bedrock Agents Classic**, and it is closed to new customers. Older courses still teach it as the main choice.

Day 12 compares these services.

## Exam traps and keywords

| If you see | Think |
| --- | --- |
| "Decide what information the model receives" | Context engineering |
| "Plans steps and uses tools to reach a goal" | AI agent |
| "Standard way to connect agents to external systems" | MCP |
| "Remember the customer's preferences next month" | Long-term memory |
| "Understand a follow-up question in the same chat" | Short-term memory |
| "One agent gives tasks to specialist agents" | Supervisor pattern |
| "Steps are always the same and must be predictable" | Fixed workflow, not an agent |
| "Must not pay or delete without approval" | Human in the loop |

- **Trap: a bigger context window solves everything.** Irrelevant text still costs money and can lower quality.
- **Trap: the model runs the tool.** It asks, and the application runs it.
- **Trap: long-term memory means the model was trained again.** The memory is stored outside the model and added to the context.
- **Trap: MCP is an AWS service or a model.** It is an open protocol.
- **Trap: more agents are always better.** They add cost, delay and complexity.

## Hands-on lab

Today is a paper exercise of about 25 minutes. Design an agent for a company's travel desk. It helps staff plan and book work trips.

- [ ] Write the **goal** in one sentence, with a measure of success.
- [ ] List three or four **tools**. For each one, write whether it only reads or also changes something.
- [ ] Decide what goes into **short-term** and **long-term memory**, and what must not be stored.
- [ ] Write three **limits**.
- [ ] Choose the step that needs a **human**, and say why.
- [ ] Decide: one agent or several? Give a reason.
- [ ] Compare your design with this model answer:

| Part | Model answer |
| --- | --- |
| Goal | Plan a trip that follows the travel policy, and have it ready for approval within 10 minutes |
| Tools | Search flights (reads), search hotels (reads), look up the travel policy (reads), book a trip (changes) |
| Short-term memory | Dates, city, options found and choices made in this conversation |
| Long-term memory | Seat preference and home airport. Don't store passport or card numbers. |
| Limits | A price limit for each trip, approved suppliers only, a maximum number of steps before it stops and asks |
| Human step | Approval before booking, because it spends money and may be hard to reverse |
| Number of agents | One. Four tools are easy to manage. Split it later if, for example, visa advice needs its own documents and rules. |

- [ ] Check your answer: could a wrong sentence from the model spend money? If yes, move the human step or tighten the limit.
- [ ] Optional extra: do the `bedrock` lab from the DVA-C03 track, which builds a small agent with tools. It is more technical than this exam needs.

## Flashcards

- What is context engineering? :: Choosing which information the model receives for each step, and when.
- Name four things that can be in a context window. :: For example instructions, conversation history, retrieved documents and tool results.
- Why is too much context a problem? :: It costs more, takes longer and can hide the important facts.
- What is an AI agent? :: Software that works towards a goal by choosing steps, using tools and checking results.
- Who runs a tool that the model asks for? :: The application, not the model.
- What is short-term memory? :: What the agent keeps during one session.
- What is long-term memory? :: Preferences, facts and summaries that are kept across sessions.
- What does workflow orchestration do? :: It coordinates the order of steps, parallel work, errors and approvals.
- What does a supervisor agent do? :: It plans, gives tasks to specialist agents and combines their results.
- What is MCP? :: An open protocol that connects AI applications and agents to external tools and data.
- What is the simple difference between MCP and A2A? :: MCP connects an agent to tools and data. A2A connects agents to each other.
- When is a fixed workflow better than an agent? :: When the steps are always the same and the result must be predictable.

## Sources

- [Exam guide: Fundamentals of GenAI](https://docs.aws.amazon.com/aws-certification/latest/ai-practitioner-01/ai-practitioner-01-domain2.html)
- [Context engineering for AI agents](https://aws.amazon.com/blogs/machine-learning/four-layers-of-context-engineering-for-production-ai-agents-how-deep-insight-applies-them-in-working-code/)
- [What are AI agents?](https://aws.amazon.com/what-is/ai-agents/)
- [What is agentic AI?](https://aws.amazon.com/what-is/agentic-ai/)
- [Multi-agent collaboration](https://docs.aws.amazon.com/prescriptive-guidance/latest/agentic-ai-patterns/multi-agent-collaboration.html)
- [Workflow for routing](https://docs.aws.amazon.com/prescriptive-guidance/latest/agentic-ai-patterns/workflow-for-routing.html)
- [Agent-to-agent protocols](https://docs.aws.amazon.com/prescriptive-guidance/latest/agentic-ai-frameworks/agent-to-agent-protocols.html)
- [MCP architecture](https://modelcontextprotocol.io/docs/learn/architecture)
- [What is Amazon Bedrock AgentCore?](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/what-is-bedrock-agentcore.html)
- [AgentCore Memory](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/memory.html)
- [Amazon Bedrock Agents Classic](https://docs.aws.amazon.com/bedrock/latest/userguide/agents-how.html)

## Question 1

**Domain:** Fundamentals of GenAI
**Topic:** Model Context Protocol

A company builds several AI agents with different frameworks. All of them must use the same calendar, ticket system and database. The company doesn't want to write a separate connection for each pair of agent and system.

What should it use?

- A. A diffusion model
- B. Model Context Protocol (MCP)
- C. A larger context window
- D. Fine-tuning of each agent's model

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** MCP is an open standard for connecting agents to external tools and data, so each system needs only one MCP server. A diffusion model creates images or video. A larger context window accepts more text but connects to nothing. Fine-tuning changes how a model behaves, and doesn't give it access to live systems.

</details>

## Question 2

**Domain:** Fundamentals of GenAI
**Topic:** Context engineering

An assistant receives the complete 500-page staff handbook with every question. The handbook fits in the context window, but answers are slow and expensive, and often miss the important rule.

Which change is MOST likely to help?

- A. Send only the handbook sections that relate to the question
- B. Send the handbook twice so that the model sees it better
- C. Raise the maximum length of the answer
- D. Raise the temperature so that the model looks further

<details>
<summary>Answer</summary>

**Answer:** A

**Explanation:** Fewer and more relevant tokens lower the cost, shorten the wait and make the important rule easier to use. Sending the handbook twice makes all three problems worse. A longer answer costs more and doesn't improve the input. Temperature makes the output more varied, not more careful.

</details>

## Question 3

**Domain:** Fundamentals of GenAI
**Topic:** Agent memory

A hotel's booking agent works well within one conversation. When a guest returns a month later, the guest must explain the same room preferences again.

What does the agent need?

- A. A lower temperature
- B. More output tokens
- C. Short-term memory
- D. Long-term memory

<details>
<summary>Answer</summary>

**Answer:** D

**Explanation:** Long-term memory keeps preferences and facts across sessions, so the agent can use them on the next visit. Temperature controls how varied the answers are. More output tokens only allow longer answers. Short-term memory covers one session, and that part already works.

</details>

## Question 4

**Domain:** Fundamentals of GenAI
**Topic:** Multi-agent patterns

A bank builds an assistant for loan questions. One agent receives each request, makes a plan, gives parts of the work to a credit agent and a document agent, and combines their results into one answer.

Which pattern is this?

- A. Peer collaboration without a central agent
- B. A single agent with several tools
- C. A supervisor with specialist agents
- D. A fixed workflow without any agents

<details>
<summary>Answer</summary>

**Answer:** C

**Explanation:** A central agent that plans, delegates and combines results is a supervisor. In peer collaboration, equal agents work together and no agent is in charge. A single agent would do the work itself and wouldn't delegate to other agents. A fixed workflow follows steps that a developer set in advance, but here an agent makes the plan.

</details>

## Question 5

**Domain:** Fundamentals of GenAI
**Topic:** Choosing an agent

A company processes every expense form in the same four steps. The steps never change, the rules are exact, and auditors want the same result for the same form each time.

Which approach fits BEST?

- A. An agent that plans the steps for each form
- B. A fixed workflow with the four steps
- C. Several agents that discuss each form
- D. A chatbot that explains the expense rules

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** When steps and rules are fixed, a workflow gives predictable results and is easier to audit. An agent that plans each time adds cost and variation without a benefit. Several agents add even more. A chatbot can explain the rules, but it doesn't process the forms.

</details>
