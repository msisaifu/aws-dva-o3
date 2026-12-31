# Page design

Every page of the site follows these rules. Read them before you change a page, a style or a builder.

## Names

| Folder and command | Name on the pages | Address in the index |
|---|---|---|
| `gemini` | DVA v1 | `study/index.html#dva-v1` |
| `manus` | DVA v2 | `study/index.html#dva-v2` |
| `aif` | AI Practitioner | `study/index.html#aif` |

Never show "Gemini" or "Manus" to the reader, in English or Bangla. Keep the folder names: links and saved progress depend on them. The names are in `TRACKS` and `TRACK_IDS` in `study/study.py`.

## The order on a page

1. **Header, one line:** the way back, the progress, and English / বাংলা. Nothing else goes here.
2. **A small line** with the exam and the kind of page, such as "DVA-C03 · Hands-on lab", and then the **title**.
3. **One row under the title** (`.bar`): first a switch between versions of the page, then links to its files and related pages.
   - Lesson: Lesson | Video, then PDF and the labs
   - Lab: AWS CLI | AWS console, then PDF. Labs have no Video tab.
   - Video page: links to its lessons and labs
4. **The contents.** On a computer they are on the left and scroll on their own. On a phone they are a box under the title, with its own scroll.
5. **The text.**

## The index

Each course has the tabs Lessons, CLI labs, Console labs and Videos. Every list has the day on the left and is in study order. The order comes from the file name of a lesson, `LABS` in `study/study.py` for a lab, and `**Sources:**` for a video. A lab or video without a lesson in that course comes last. Empty tabs are left out.

## Styles

- Colours, sizes and buttons are in `study/lesson.css`. Use its variables, never a new colour. `mock-exams/style.css` repeats the same colours and sizes, so change both.
- There are two levels of choice, and they look different. The **first** (a course, Lesson | Video, AWS CLI | AWS console) is underlined tabs. The **second** (a part of a course, which video) is small buttons, filled blue when chosen. Never put two rows of the same kind together.
- The **code language** is chosen on the code itself: small underlined tabs on top of each block, with Copy at the right. There is no switch for the whole page, but one click changes every block. `study/lab.js` adds the tabs.
- In the console labs listed in `COPY_VALUES` in `study/study.py`, each name or value in a step has a small copy icon. `study/values.js` adds it to numbered steps and to the text under a "Step 1.2" heading, so the Markdown needs nothing special.
- Links to the PDF, labs and lessons (`.files`) are plain blue links at the right end of the tab line. On a phone they are under it.
- Switching between English and বাংলা, or between code languages, keeps the reader at the same place (`study/lesson.js` and `study/lab.js`).
- An element with `hidden` must not get a `display` from the styles. Write `:not([hidden])`.
- Everything has to work at 390 px and 1280 px, in English and Bangla, in light and dark, with the keyboard, and opened straight from disk.

## After a change

`python3 study/study.py pages` writes every page and the index again in a few seconds. Styles and scripts are copied into each page, so a change shows only after this. PDFs, videos and recordings stay as they are. If the change shows in print, build the PDFs again too.

Then look at a lesson, a lab, a video page, the index and the mock exam at both widths. Check what is really visible, not only the code.
