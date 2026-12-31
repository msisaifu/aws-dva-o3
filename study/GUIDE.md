# How to create study material

Shared instructions for the `/manus`, `/gemini` and `/aif` skills. Run commands from the project root.

The builder makes the layout: the rules are in `study/DESIGN.md`. Pages show `gemini` as **DVA v1** and `manus` as **DVA v2**, so use those names in anything the reader sees.

## Steps

1. **Plan.** Run `python3 study/study.py plan <track> <days>`. It prints each lesson's file, whether it already exists, and the exact source text for those days. If no days were given, ask which ones.
2. **Write** each lesson marked `NEW` to the path shown. For one marked `EXISTS`, skip writing and just rebuild, unless the user said "refresh" or asked for changes.
3. **Build.** Run `python3 study/study.py build <track> <days> --open`. This checks the lessons, then writes the interactive `.html` and the `.pdf` beside each `.md`. Fix any errors and run it again.
4. **Translate.** The site is in English and Bangla. Write each new lesson's `.bn.md` by following `study/BANGLA.md`, and update it when the English changes. Then build again.
5. **Report** the PDF and HTML paths for each lesson, any days without a topic, and anything you couldn't verify.

For several days, finish and build one lesson before starting the next, so that finished work survives an interruption.

## Content

- Cover every item in the source text for that day, including its lab and any "Include in PDF" item. Don't drift into other days' topics.
- Teach for the exam: say what the thing does, when to choose it, and what the exam contrasts it with. Aim for 1,200 to 2,500 words, plus questions.
- Include core concepts, at least one comparison table where services or options get confused, exam traps with scenario keywords, a lab, 6 to 12 flashcards and 5 practice questions.
- Verify limits, defaults, prices and anything that may have changed against AWS documentation, and list the pages used under `## Sources`. Leave out what you can't confirm, or say plainly that it is unconfirmed. A wrong fact here gets memorised.
- Labs use least privilege, warn about anything that costs money, and end with a clean-up step.
- Write original questions; never reproduce real exam questions or dumps.
- Use Australian English, but keep AWS product names and exam domain names as AWS spells them.

**Review, mini-project and exam days** (such as Manus days 7, 14, 21 and 27–30) need a different shape: a project brief or checklist, a recall sheet for that week, and flashcards. Point to `/mock-exam` for the full practice tests instead of writing one here.

## AI Practitioner lessons

Lessons in `study/aif/` prepare for AIF-C01, a foundational exam for people who use AI but don't have to build it. The rules above apply, with these differences:

- **Level.** Explain what something is, what it is for, and when to choose it, in plain words with an everyday example. Explain each AI term the first time. No formulas beyond the simple metrics, no model code, and nothing from the exam's out-of-scope list except to say what it is.
- **Length.** 900 to 1,600 words, plus questions. The reader has 60 to 90 minutes a day.
- **Domains.** The first line is `**Domain:** Fundamentals of GenAI (24%)` or another AIF-C01 domain, and each question uses one of these names exactly: `Fundamentals of AI and ML`, `Fundamentals of GenAI`, `Applications of Foundation Models`, `Guidelines for Responsible AI`, `Security, Compliance, and Governance for AI Solutions`.
- **Exercise.** On days without a CLI lab, `## Hands-on lab` holds a paper exercise with a model answer. On lab days it names the lab and its levels, and says what to look for. Don't copy the lab's commands.
- **Names and status.** AI services change quickly. Check in the AWS documentation that each service or feature still exists, is open to new customers and has this name. Say so when a feature is closed to new customers, but still teach it if the exam guide names it.
- **Review days** (14, 22, 29 and 30) have a recall sheet, comparison tables, flashcards and 5 mixed questions. There is no mock exam for this exam yet, so don't point to one: use the official AWS practice question set.
- Questions are short scenarios at foundational level: "Which AWS service meets this requirement?"

## Lesson format

`study.py` parses this format, so keep the structure:

````markdown
# Day 3: AWS Lambda fundamentals

**Domain:** Development with AWS Services (30%)

One short introductory paragraph.

## Objectives

- [ ] Checkable goal

## Core concepts

### Subtopic

Paragraphs, lists, tables, fenced code, **bold**, `code`, [links](https://docs.aws.amazon.com/), and > callouts.

```flow
A step
Outcome one | Outcome two
A later step
```

## Exam traps and keywords

## Hands-on lab

- [ ] Checkable step

## Flashcards

- Question or prompt :: Answer

## Sources

- [Page title](https://docs.aws.amazon.com/...)

## Question 1

**Domain:** Development with AWS Services
**Topic:** Lambda

Scenario and question.

- A. Option
- B. Option
- C. Option
- D. Option

<details>
<summary>Answer</summary>

**Answer:** B

**Explanation:** Why it is right and why the others fail, without using option letters.

</details>
````

- `- [ ]` items become checkboxes whose state is remembered.
- A `flow` block draws a flowchart: one box per line, with ` | ` putting alternatives side by side.
- Lists are single-level. Put a blank line before a list, table or code block.
- Questions come last and use the same format as `mock-exams/questions/`. For multiple response, use five or more options, end the question with "(Select TWO.)" and write `**Answer:** B, D`. Vary which letter is correct.
