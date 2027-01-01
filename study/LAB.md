# How to write a lab

One Markdown file becomes an interactive page and a PDF. `study/labs/lambda.md` is the model to follow.

## Teaching

- Build **one small, realistic system**, a level at a time. Start with the smallest thing that works and end with releases, monitoring and an AWS SAM template. Aim for 8 to 12 levels.
- Each level has a **goal**, numbered steps, what the reader **should see**, why it works, a short checklist, and an exam link where there is one.
- Let the reader meet real failures (a timeout, `AccessDenied`, a bad message), then fix them.
- Explain every new command, flag and file the first time. Assume no earlier AWS practice.
- Least privilege from the start. Never put access keys in code, and never leave an address open to everyone.
- Warn about cost before the step that causes it. Finish with a troubleshooting table and a clean-up that removes everything the lab created and nothing else.
- Use the **Singapore Region, `ap-southeast-1`**, in commands, code, sample output and screenshots, unless the user names another. If a service or feature isn't offered there, say so and use the nearest Region that has it.
- Name everything `dva-lab-…`, and use a learning account, not a work one.

## Three languages

Every lab has all its code in **Python, Node.js and Rust**, except console versions, which have only Python and Node.js. The reader picks one at the top of the page and sees only that one. The PDF shows all three.

```text
::: python
Save this as `app.py`:

(code block)
:::

::: node
...
:::

::: rust
...
:::
```

- Parts come in threes, in that order, under the same heading. The build fails if a language is missing.
- For a console version, or if the user asks for a lab without Rust, leave out every `::: rust` part. The page then shows only two languages, and parts come in pairs.
- The page puts language tabs on top of every code block in a part, and above a part that has only text. One click changes the whole page. Don't write "the buttons at the top".
- **Keep everything else shared.** Commands, policies, results and explanations are written once, outside the parts. To make that possible, put the differences in files the reader makes at the start: `lab.env` sets `RUNTIME` and `SOURCE`, and `build.sh` puts one zip per function in `dist/`.
- All three must behave the same and return the same fields. Write each one the way an experienced developer in that language would, not as a translation of the Python.
- Say what is different where it matters for the exam: Python and Node.js have managed runtimes that include an AWS SDK, while Rust is compiled for the OS-only runtime `provided.al2023`.
- Explain a language's own surprises beside its code, such as Node.js modules in a layer, or Rust's error text.

## AI Practitioner labs

Labs called `aif-<topic>` belong to AIF-C01 (see `AIF.md`). The rules on this page apply, with these differences:

- **Python and Node.js only**, with as many steps as possible in plain AWS CLI. The reader uses AI and may not be a programmer: keep each program under about 60 lines, and explain what it shows, not how to design software.
- 5 to 8 levels, 60 to 90 minutes in total. No Lambda functions or SAM template unless the topic needs them.
- Name everything `aif-lab-…`. Domains are the AIF-C01 domains.
- Test with `uv run study/lab.py aif-<topic>`. Ready-made AI services are simulated in `study/lab_aiservices.py`, Bedrock in `study/lab_bedrock.py`. The simulator has no model, so mark sample answers as examples, and say on the page that wording and scores will differ on real AWS.
- Pay-per-use services only, nothing billed by the hour, and nothing that needs an agreement to be accepted.

## Commands

- They must work when pasted into **both bash and zsh**. Don't put `#` comments in command blocks. Write `${NAME}` with braces, because zsh reads `$NAME:t` differently.
- **One command in each block**, with a short line above it that says what it does. The reader copies it, sees its result, then goes on. Keep commands together only when they are one action: a loop, `chmod` and the script it is for, a short `sleep` and the command that needs it, or a value and the line that saves it in `lab.env`. The clean-up, and a step that costs money while it is on, also stay in one block. A line that only saves a value or a shortcut in the shell, such as `ID=…` or `call() { … }`, gets its own block, and the text says that it prints nothing. The command that uses it goes in the next block. `lambda.md` and `api-gateway.md` are the models.
- Keep values that later steps need in `lab.env`. A script started with `./` sees only exported variables.
- Files are introduced with "Save this as `name`:", straight before the code block. `study/lab.py` depends on those words.
- To change a line in a saved file, use a command, so that it can be tested.
- The short `op=…,value=…` form for AWS CLI options can't hold `{` or `}`. Put such values in a JSON file.
- `curl` calls to an API Gateway address are answered by `study/lab_gateway.py`, a small copy of API Gateway. If a lab needs a feature that it lacks, add it there, following the AWS documentation.
- Mark sample output as a `text` block. It gets no Copy button.

## Required sections

`## Objectives`, the levels, `## When something goes wrong`, `## Clean up`, `## Flashcards`, `## Sources`, then five questions in the format in `study/GUIDE.md`.

## Projects

Two projects a week for the DVA course, in `study/projects/week-N-<name>.md` and `.bn.md`, **Node.js only**, CLI and code, no console. They join several services into one system and teach why each feature exists.

- Every stage has the same four parts: `### Build it simply`, `### Watch it break`, `### Fix it: …`, `### Prove it`, then a checklist and a "For the exam" note. Leave out the first part only if the stage breaks what is already there.
- **The simple version must really fail** when the commands run, for a reason that happens in real teams: a race, a closed app, a typing mistake, a forgotten check. Then add one feature that solves it, and repeat the same test.
- Say what the fix still can't do, if a later stage or another project solves it.
- Five or six stages, then `## What you built` with a table of causes and features, `### Go further`, and the sections that every lab needs.
- `role.sh`, `deploy.sh` and `invoke.sh` from stage 0 do the repeated work, so that the commands show what is new.
- Add the name and its related labs to `PROJECTS` in `study/study.py`. Test with `uv run study/lab.py week-N-<name>`, and read the output: each part must show what its text says.
- Build with `python3 study/study.py build projects <name>`.

## A console version

`<topic>-console.md` is the same lab done by clicking in the AWS console, with screenshots. `study/labs/lambda-console.md` and `study/labs/api-gateway-console.md` are the models. Both pages get a switch between **AWS CLI** and **AWS console**, and the index lists them under **CLI labs** and **Console labs**.

- Always work as **`saiful-admin`** in the user's Chrome. Check the name at the top right first. If it is another user, stop and ask.
- That user has administrator access to a real account. Create and delete only this lab's `dva-lab-…` items, and touch nothing else. **Ask the user** before anything that is billed by the hour or that changes something the lab didn't create.
- **Always clear the account at the end**, even if the lab stops early: take the last screenshot, follow the lab's own `## Clean up` steps, which also tests them, then check every list again. Keep a list of what you create as you go. If it isn't certain that the lab created an item, leave it and ask.
- **No Rust.** Use only `::: python` and `::: node`, and don't mention Rust in the text. `lambda-console.md` still has Rust from before this rule, so don't copy that part.
- Pictures go in `study/labs/images/<topic>/` as `.webp`, one line each: `![What the picture shows.](images/<topic>/name.webp)`. The words become the caption and the description for people who can't see it.
- **Look at every picture before publishing.** Hide the account number (use `111122223333`), account and user names, and anything else that belongs to the user, such as lists of their roles or tables.
- When you create a function, always turn on **Custom execution role** and choose a narrow role. With IAM role manager on, the default is a role with very broad access.
- Cover every level of the CLI lab, with the same numbers. **Start each level with a short explanation** under a plain heading such as `### What Lambda runs`, then do the console steps. Don't put "Theory:" in front of the heading. Older console labs still have it; `lambda-console.md` and `api-gateway-console.md` are the models.
- **Create nothing that is charged by the hour** (Fargate tasks, EKS clusters, load balancers, NAT gateways, provisioned capacity) for a console lab. Look for a free way first: an ECS service with 0 tasks, a container in CloudShell, a form that you only read. `containers-console.md` and `eks-console.md` are the models. If a paid step is still useful, mark it optional, give its price, and say that it wasn't run for the page.
- AWS makes some things by itself. Compare the lists of roles, log groups and buckets before and after, remove what the lab caused, and put it in the clean-up. Known ones: opening CloudFormation's stack options makes the admin role `CloudFormationRoleManager-<region>-stack`, API Gateway's log setting makes `/aws/apigateway/welcome`, and deleting only a layer's versions leaves an empty layer.
- In CloudFormation, choose a narrow role made for the stack, not automatic permissions.
- The console has no commands to run, so test the code by copying it into a temporary lab file for `study/lab.py`.
- Don't use the clipboard to enter code while the user is working. Type it.
