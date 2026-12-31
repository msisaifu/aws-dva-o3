# How to translate a lesson into Bangla

Write `day-NN.bn.md` beside `day-NN.md`. Check it with
`python3 study/study.py build <track> <day> --lang bn`, which compares it with the English lesson.

## Language

- Write natural, clear Bangla for a software developer in Bangladesh. Use আপনি. Translate the meaning, not word by word, and keep sentences short.
- **Keep in English (Latin script):** AWS service and feature names, API operations, parameters, code, error names, status codes, sizes (KB, MB), and the terms the exam uses, such as Lambda function, IAM role, policy, bucket, queue, stage, timeout, throttling, cold start, partition key, visibility timeout, least privilege, idempotent. The reader will sit the exam in English.
- Add Bangla endings to English words with a hyphen where it reads well: `Lambda-র`, `S3-তে`, `queue-এ`.
- Use Western digits (0-9), and the Bangla full stop (।). A sentence that ends in code still takes ।
- In "If you see" tables, keep the quoted exam phrase in English and translate the advice.
- Write durations in Bangla: 30 মিনিট, 5 সেকেন্ড.
- Don't add, drop or change any fact, number or warning.

- **Prefer the everyday English word** where developers say it in Bangla speech too. Write cleanup, not পরিষ্কার; delete করুন, not মুছুন; fail করে, not ব্যর্থ হয়. In the same way: failed, failure, error, message, warning, permission, button, tab, page, list, screen, version, code block. Start a sentence, heading or table cell with a capital: "Failed event খুঁজুন".
  The Lambda and API Gateway labs (CLI and console) follow this and are the models. Other pages still have the older words: change them only when the user asks, then add the lab to `PLAIN_BANGLA` in `study/study.py`.

| English | Bangla |
| --- | --- |
| request / response | request / response |
| permission | permission |
| default | default |
| caller / client | caller / client |
| retry | retry, আবার চেষ্টা |
| error / failure | error / failure |
| Trap: | ফাঁদ: |
| Older material differs | পুরোনো উপকরণে ভিন্ন তথ্য আছে |
| Clean up | Cleanup, cleanup করুন |
| If you see / Think | প্রশ্নে যা দেখবেন / যা ভাববেন |
| Core concepts: X | মূল ধারণা: X |
| Checkpoint: | যাচাই: |
| Yes / No / keep going | হ্যাঁ / না / পরের ধাপে যান |

## Structure

Everything must line up with the English file: the same sections, tables, list items, tasks, flowchart boxes, flashcards, links and questions, in the same order.

- Keep these headings exactly in English, because the page shows its own Bangla labels: `## Objectives`, `## Core concepts`, `## Exam traps and keywords`, `## Hands-on lab`, `## Flashcards`, `## Sources`, `## Question N`. Translate all other headings, including the `#` title and `###` headings.
- Copy code blocks exactly, comments included. Translate the text in `flow` blocks.
- In `## Sources`, copy the list as it is.
- In questions, keep these markers in English: `**Domain:**`, `**Topic:**` and their values, `(Select TWO.)`, `<details>`, `<summary>Answer</summary>`, `**Answer:** B` and `**Explanation:**`. Translate the scenario, the question, the options and the explanation. Keep words such as LEAST, MOST and BEST in capitals after the Bangla, for example সবচেয়ে কম (LEAST).
