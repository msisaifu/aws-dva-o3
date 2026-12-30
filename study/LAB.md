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

Every lab has all its code in **Python, Node.js and Rust**. The reader picks one at the top of the page and sees only that one. The PDF shows all three.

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
- **Keep everything else shared.** Commands, policies, results and explanations are written once, outside the parts. To make that possible, put the differences in files the reader makes at the start: `lab.env` sets `RUNTIME` and `SOURCE`, and `build.sh` puts one zip per function in `dist/`.
- All three must behave the same and return the same fields. Write each one the way an experienced developer in that language would, not as a translation of the Python.
- Say what is different where it matters for the exam: Python and Node.js have managed runtimes that include an AWS SDK, while Rust is compiled for the OS-only runtime `provided.al2023`.
- Explain a language's own surprises beside its code, such as Node.js modules in a layer, or Rust's error text.

## Commands

- They must work when pasted into **both bash and zsh**. Don't put `#` comments in command blocks. Write `${NAME}` with braces, because zsh reads `$NAME:t` differently.
- Keep values that later steps need in `lab.env`. A script started with `./` sees only exported variables.
- Files are introduced with "Save this as `name`:", straight before the code block. `study/lab.py` depends on those words.
- To change a line in a saved file, use a command, so that it can be tested.
- The short `op=…,value=…` form for AWS CLI options can't hold `{` or `}`. Put such values in a JSON file.
- `curl` calls to an API Gateway address are answered by `study/lab_gateway.py`, a small copy of API Gateway. If a lab needs a feature that it lacks, add it there, following the AWS documentation.
- Mark sample output as a `text` block. It gets no Copy button.

## Required sections

`## Objectives`, the levels, `## When something goes wrong`, `## Clean up`, `## Flashcards`, `## Sources`, then five questions in the format in `study/GUIDE.md`.

## A console version

`<topic>-console.md` is the same lab done by clicking in the AWS console, with screenshots. `study/labs/lambda-console.md` is the model. Both pages get a switch between **AWS CLI** and **AWS console**.

- It needs the reader's own AWS account, so **ask the user** before opening it, creating anything in it or deleting anything. Create only `dva-lab-…` items, and touch nothing else.
- Pictures go in `study/labs/images/<topic>/` as `.webp`, one line each: `![What the picture shows.](images/<topic>/name.webp)`. The words become the caption and the description for people who can't see it.
- **Look at every picture before publishing.** Hide the account number (use `111122223333`), account and user names, and anything else that belongs to the user, such as lists of their roles or tables.
- When you create a function, always turn on **Custom execution role** and choose a narrow role. With IAM role manager on, the default is a role with very broad access.
- The console has no commands to run, so test the code by copying it into a temporary lab file for `study/lab.py`.
- Don't use the clipboard to enter code while the user is working. Type it.
