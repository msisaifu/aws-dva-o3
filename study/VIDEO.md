# How to write a video script

One Markdown file becomes the slides, the voice, the subtitles, the chapters and the questions.

## Teaching

- Aim for 5 to 8 minutes: 8 to 11 scenes and 750 to 1,150 spoken words. Split a bigger subject into two videos.
- **Combine, don't concatenate.** Where both docs explain something, use the clearer explanation once. Take breadth and limits from `gemini` (DVA v1), and worked examples and the lab from `manus` (DVA v2).
- Take facts only from the source docs, which were checked. Don't add new figures.
- Open with the problem the topic solves, and end with a short recap. Add a question after every two or three scenes.
- The voice explains; the slide shows the key words. Don't read the slide aloud.

## Writing for the ear

- Use short sentences, usually under 20 words, with one idea each. Speak to "you".
- Say symbols as words: "one thousand requests per second", not "1,000 req/s". Avoid brackets, slashes, URLs, ARNs and code in narration.
- Write acronyms normally, such as SQS or IAM. Unusual ones are handled by `SPOKEN` in `video.py`.

## Format

````markdown
# AWS Lambda: the video lesson

**Sources:** gemini/day-03.md, manus/day-03.md

## Scene title, short enough for one line

- First point
- Second point

### Narration

An opening line, spoken while only the title shows.
+ This line reveals the first point.
This line adds detail, and reveals nothing new.
+ This line reveals the second point.

## Question 1

(the same format as in study/GUIDE.md)
````

- Each narration line is one paragraph. A line starting with `+ ` reveals the next item on the slide.
- An item is a list item, a table row, a row of a `flow` block, a code block, a paragraph or a `>` callout. The number of `+` lines must equal the number of items.
- Table headings are visible from the start. Keep to 3 to 6 items, and code to about 12 lines.
- A question pauses the video at the end of the scene above it. Number questions from 1.
