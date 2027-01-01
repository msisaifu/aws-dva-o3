#!/usr/bin/env python3
"""Plan and build study lessons for the manus, gemini and aif tracks, and the hands-on labs."""
import argparse
import html
import re
import shutil
import subprocess
import sys
import tempfile
import time
import webbrowser
from pathlib import Path

import offline

STUDY = Path(__file__).resolve().parent
PROJECT = STUDY.parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(PROJECT / "mock-exams"))
from build import parse_question  # noqa: E402  Lessons and mock exams share one question format.

# Tab names. manus and gemini prepare for DVA-C03, aif for AWS Certified AI Practitioner (AIF-C01).
TRACKS = {"gemini": "DVA v1", "manus": "DVA v2", "aif": "AI Practitioner"}
# The names in the address of the index page, such as index.html#dva-v1/videos. tabs.js also knows the older ones.
PLAIN_BANGLA = {"lambda", "api-gateway"}  # Labs whose Bangla already uses the everyday English words in BANGLA.md.
TRACK_IDS = {"gemini": "dva-v1", "manus": "dva-v2", "aif": "aif"}
REQUIRED = ["Objectives", "Exam traps and keywords", "Flashcards", "Sources"]
REQUIRED_LAB = ["Objectives", "Clean up", "Flashcards", "Sources"]
# Lessons that have a full lab get a link to it in the header.
# Every lab is written in these three languages, in this order.
CODE = {"python": "Python", "node": "Node.js", "rust": "Rust"}
LABS = {
    "gemini/day-01-02": ["iam"], "manus/day-01": ["iam"], "manus/day-08": ["iam"], "manus/day-09": ["cognito"], "manus/day-10": ["encryption"],
    "gemini/day-03": ["lambda"], "manus/day-03": ["lambda"],
    "gemini/day-04": ["api-gateway", "cognito"], "manus/day-04": ["api-gateway"],
    "gemini/day-05-06": ["dynamodb", "s3"], "manus/day-05": ["dynamodb"], "manus/day-06": ["s3", "messaging"], "gemini/day-08-09": ["messaging"], "gemini/day-10-11": ["containers"],
    "manus/day-11": ["secrets", "encryption"], "manus/day-19": ["containers"], "gemini/day-15-16": ["cognito", "encryption"],
    "manus/day-12": ["vpc"], "manus/day-13": ["bedrock"], "gemini/day-12-13": ["bedrock"], "gemini/day-17": ["bedrock"],
    "manus/day-15": ["testing"], "gemini/day-20": ["testing"], "manus/day-16": ["iac"], "manus/day-17": ["ci-cd"], "manus/day-18": ["ci-cd"],
    "gemini/day-18-19": ["iac", "ci-cd"], "manus/day-20": ["eks"],
    "manus/day-21": ["iac", "ci-cd"], "manus/day-22": ["lambda"], "manus/day-23": ["lambda"], "manus/day-24": ["messaging", "dynamodb"], "gemini/day-22-24": ["lambda"],
    "aif/day-05": ["aif-ai-services"], "aif/day-07": ["aif-evaluation"], "aif/day-08": ["aif-rag"], "aif/day-09": ["aif-prompts"], "aif/day-10": ["bedrock"],
    "aif/day-15": ["aif-prompts"], "aif/day-16": ["aif-rag"], "aif/day-18": ["aif-prompts"], "aif/day-19": ["aif-prompts"], "aif/day-21": ["aif-evaluation"],
    "aif/day-23": ["aif-guardrails"], "aif/day-24": ["aif-evaluation"], "aif/day-26": ["aif-guardrails"], "aif/day-27": ["aif-guardrails"],
}
LAB_NAMES = {"api-gateway": "API Gateway", "cognito": "Cognito", "iam": "IAM", "dynamodb": "DynamoDB", "s3": "S3", "messaging": "Messaging", "encryption": "Encryption",
             "secrets": "Secrets", "iac": "Infrastructure as code", "ci-cd": "CI/CD"}   # shown when a lesson has more than one lab
# Two projects a week, for both DVA courses, in Node.js only. Each one links to the labs that explain its services.
PROJECTS = {
    "week-1-tickets": ["lambda", "dynamodb", "messaging"], "week-1-photos": ["s3", "messaging"],
    "week-2-tenants": ["cognito", "iam"], "week-2-payments": ["secrets", "encryption"],
    "week-3-releases": ["iac", "ci-cd"], "week-3-containers": ["containers"],
    "week-4-slow": ["lambda", "dynamodb"], "week-4-duplicates": ["messaging"],
}
# The review day at the end of each week links to that week's projects.
PROJECT_DAYS = {"manus/day-07": 1, "manus/day-14": 2, "manus/day-21": 3, "manus/day-28": 4}
# Interface text. In a Bangla lesson file (day-NN.bn.md) the structural headings stay in English
# so that they can be parsed, and are shown with these labels.
TEXT = {
    "en": {"all": "All lessons", "lesson": "Lesson", "video": "Video", "lab": "Hands-on lab", "project": "Project", "week": "Week", "ways": "Ways to do this lab", "console": "AWS console", "contents": "Contents", "question": "Question",
           "check": "Check answer", "answers": "Answers and explanations", "Practice questions": "Practice questions"},
    "bn": {"all": "সব পাঠ", "lesson": "পাঠ", "video": "ভিডিও (ইংরেজি)", "lab": "হাতে-কলমে ল্যাব", "project": "প্রজেক্ট", "week": "সপ্তাহ", "ways": "ল্যাবটি করার উপায়", "console": "AWS console", "Clean up": "পরিষ্কার করা", "contents": "সূচিপত্র", "question": "প্রশ্ন",
           "check": "উত্তর যাচাই করুন", "answers": "উত্তর ও ব্যাখ্যা", "Practice questions": "অনুশীলনী প্রশ্ন",
           "Objectives": "শেখার লক্ষ্য", "Core concepts": "মূল ধারণা", "Exam traps and keywords": "পরীক্ষার ফাঁদ ও কীওয়ার্ড",
           "Hands-on lab": "হাতে-কলমে ল্যাব", "Flashcards": "ফ্ল্যাশকার্ড", "Sources": "তথ্যসূত্র"},
}
CHROME = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "google-chrome", "chromium", "chromium-browser",
]


# ---------- Tracks ----------

def expand(text):
    """'1-3,5' or '1–2' -> [1, 2, 3, 5]"""
    days = []
    for first, last in re.findall(r"(\d+)(?:\s*[-–]\s*(\d+))?", text):
        start, end = int(first), int(last or first)
        if not 1 <= start <= end <= 30:
            sys.exit(f"Days must be between 1 and 30: {text}")
        days += range(start, end + 1)
    return sorted(set(days))


def parse_days(args):
    days = expand(re.sub(r"(?i)days?[\s_-]*", "", " ".join(args)))
    if not days:
        sys.exit("No days given. Example: day-1,2,3")
    return days


def topics(track):
    """Return [(days, source text)] for every topic in the track."""
    text = (PROJECT / f"{track.upper()}.md").read_text(encoding="utf-8")
    found = []
    if track in ("manus", "aif"):
        for match in re.finditer(r"^### Day (\d+) .*?(?=^#{2,3} |\Z)", text, re.M | re.S):
            found.append(([int(match.group(1))], match.group(0).strip()))
    else:
        for match in re.finditer(r"^## PDF \d+:.*?(?=^## |\Z)", text, re.M | re.S):
            days = re.search(r"^- \*\*Roadmap:\*\* (.+)$", match.group(0), re.M)
            if days:
                found.append((expand(days.group(1)), match.group(0).strip()))
    if not found:
        sys.exit(f"No topics found in {track.upper()}.md")
    return found


def lesson_path(track, days):
    name = "day-" + "-".join(f"{d:02}" for d in dict.fromkeys([days[0], days[-1]]))
    return STUDY / track / f"{name}.md"


def select(track, wanted):
    chosen = [(lesson_path(track, days), days, source)
              for days, source in topics(track) if set(days) & set(wanted)]
    covered = {day for _, days, _ in chosen for day in days}
    missing = [day for day in wanted if day not in covered]
    if missing:
        print(f"No topic in the {track} track for: " + ", ".join(f"Day {d}" for d in missing))
    return chosen


# ---------- Markdown ----------

def inline(text):
    parts = re.split(r"`([^`]+)`", text)
    out = []
    for i, part in enumerate(parts):
        part = html.escape(part)
        if i % 2:
            out.append(f"<code>{part}</code>")
            continue
        out.append(part)
    # Links and bold can wrap code, so apply them after the pieces are joined.
    text = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+|[\w-]+(?:\.bn)?\.html)\)", r'<a href="\2">\1</a>', "".join(out))
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)


def flow(lines):
    rows = []
    for line in filter(str.strip, lines):
        boxes = "".join(f"<div>{inline(box.strip())}</div>" for box in line.split(" | "))
        rows.append(f'<div class="flow-row">{boxes}</div>')
    return '<div class="flow">' + '<div class="flow-arrow">↓</div>'.join(rows) + "</div>"


def table(lines):
    rows = [[c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]
            for line in lines]
    head = "".join(f"<th>{inline(c)}</th>" for c in rows[0])
    body = "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in row) + "</tr>" for row in rows[2:])
    return f'<div class="scroll"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


BLOCK_START = re.compile(r"```|:::|!\[|#{1,6} |\||> |- |\d+\. ")


def picture_size(source):
    """' width="…" height="…"' of a lab's .webp picture. The browser then keeps its place free, so the text doesn't move when it loads."""
    path = STUDY / "labs" / source
    data = path.read_bytes()[:30] if path.suffix == ".webp" and path.exists() else b""
    number = lambda start, size: int.from_bytes(data[start:start + size], "little")
    if data[12:16] == b"VP8X":
        width, height = number(24, 3) + 1, number(27, 3) + 1
    elif data[12:16] == b"VP8 ":
        width, height = number(26, 2) & 0x3FFF, number(28, 2) & 0x3FFF
    elif data[12:16] == b"VP8L":
        width, height = (number(21, 4) & 0x3FFF) + 1, (number(21, 4) >> 14 & 0x3FFF) + 1
    else:
        return ""
    return f' width="{width}" height="{height}"'


def markdown(text):
    lines, out, i = text.splitlines(), [], 0

    def take(pattern):
        nonlocal i
        taken = []
        while i < len(lines) and re.match(pattern, lines[i]):
            taken.append(lines[i])
            i += 1
        return taken

    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
        elif line.startswith("```"):
            i += 1
            body = take(r"(?!```)")
            i += 1
            out.append(flow(body) if line[3:].strip() == "flow"
                       else f"<pre{' class=output' if line[3:].strip() == 'text' else ''}><code>{html.escape(chr(10).join(body))}</code></pre>")
        elif match := re.match(r"::: ?(python|node|rust)$", line):  # A part for one programming language.
            i += 1
            body = take(r"(?!:::$)")
            i += 1
            out.append(f'<div class="code-part" data-code="{match.group(1)}"><p class="code-name">{CODE[match.group(1)]}</p>'
                       f'{markdown(chr(10).join(body))}</div>')
        elif match := re.match(r"(#{1,6}) (.+)", line):
            level = len(match.group(1))
            out.append(f"<h{level}>{inline(match.group(2))}</h{level}>")
            i += 1
        elif match := re.match(r"!\[(.+)\]\(([\w./-]+)\)$", line):  # A screenshot, with its description as the caption.
            alt, source = match.groups()
            out.append(f'<figure><a href="{source}"><img src="{source}" alt="{html.escape(re.sub("[`*]", "", alt), quote=True)}"{picture_size(source)} loading="lazy"></a>'
                       f"<figcaption>{inline(alt)}</figcaption></figure>")
            i += 1
        elif line.startswith("|"):
            out.append(table(take(r"\|")))
        elif line.startswith("> "):
            out.append("<blockquote>" + inline(" ".join(x[2:] for x in take(r"> "))) + "</blockquote>")
        elif line.startswith("- "):
            items = []
            for item in take(r"- "):
                task = re.match(r"- \[[ x]\] (.+)", item)
                items.append(f'<li class="task"><label><input type="checkbox"><span>{inline(task.group(1))}</span></label></li>'
                             if task else f"<li>{inline(item[2:])}</li>")
            out.append("<ul>" + "".join(items) + "</ul>")
        elif re.match(r"\d+\. ", line):
            items = take(r"\d+\. ")
            first = int(items[0].split(".")[0])  # A list goes on counting after a picture.
            out.append((f'<ol start="{first}">' if first > 1 else "<ol>") + "".join(f"<li>{inline(re.sub(r'^[0-9]+[.] ', '', x))}</li>" for x in items) + "</ol>")
        else:
            paragraph = [line]
            i += 1
            while i < len(lines) and lines[i].strip() and not BLOCK_START.match(lines[i]):
                paragraph.append(lines[i])
                i += 1
            out.append(f"<p>{inline(' '.join(paragraph))}</p>")
    return "\n".join(out)


# ---------- Lessons ----------

def parse_lesson(path):
    text = path.read_text(encoding="utf-8")
    parts = re.split(r"^## Question (\d+)[ \t]*$", text, flags=re.M)
    errors, questions, cards = [], [], []
    for number, block in zip(parts[1::2], parts[2::2]):
        question, problems = parse_question(int(number), block)
        questions.append(question)
        errors += [f"question {number}: {p}" for p in problems]
    if [q["number"] for q in questions] != list(range(1, len(questions) + 1)):
        errors.append("questions are not numbered 1, 2, 3, ...")

    title = re.match(r"# (.+)\n", parts[0])
    if not title:
        errors.append("the first line must be '# title'")
    chunks = re.split(r"^## (.+)$", parts[0], flags=re.M)
    sections = [(name.strip(), body.strip()) for name, body in zip(chunks[1::2], chunks[2::2])]
    for name in REQUIRED_LAB if path.parent.name in ("labs", "projects") else REQUIRED:
        if name not in dict(sections):
            errors.append(f"missing section '## {name}'")
    if path.parent.name == "labs":
        errors += check_languages(parts[0])
    for source in re.findall(r"^!\[.+\]\((.+)\)$", parts[0], re.M):
        if not (path.parent / source).exists():
            errors.append(f"missing picture {source}")
    if parts[0].count("\n```") % 2:
        errors.append("a code block is not closed")
    for line in dict(sections).get("Flashcards", "").splitlines():
        if line.strip():
            front, separator, back = line.removeprefix("- ").partition(" :: ")
            if not line.startswith("- ") or not separator:
                errors.append(f"flashcard is not '- front :: back': {line[:50]}")
            cards.append((front, back))
    return {
        "title": title.group(1) if title else path.stem,
        "intro": chunks[0].partition("\n")[2],
        "sections": sections,
        "cards": cards,
        "questions": questions,
    }, errors


def lab_languages(text):
    """The languages of a lab: all three, or only Python and Node.js if it never uses Rust."""
    return CODE if re.search(r"^::: ?rust", text, re.M) else {key: CODE[key] for key in ("python", "node")}


def check_languages(text):
    """Each step with code for one language must have it for all of the lab's languages."""
    errors = []
    languages = lab_languages(text)
    markers = re.findall(r"^:::.*$", text, re.M)
    names = [m[3:].strip() for m in markers]
    if not names:
        errors.append("a lab needs '::: python' and '::: node' parts, and '::: rust' parts if it covers Rust")
    group = [name for key in languages for name in (key, "")]
    if names != group * (len(names) // len(group)):
        errors.append(f"language parts must come in this order, each closed with ':::': {', '.join(languages)}")
    for block in re.split(r"^#{2,3} .*$", text, flags=re.M):
        count = [len(re.findall(rf"^::: ?{name}$", block, re.M)) for name in languages]
        if len(set(count)) > 1:
            errors.append(f"a step doesn't cover every language: {block.strip()[:60]!r}")
    return errors


def render_cards(cards):
    return '<div class="cards">' + "".join(
        f'<button type="button" class="flashcard" aria-expanded="false"><span class="front">{inline(front)}</span>'
        f'<span class="back">{inline(back)}</span></button>' for front, back in cards) + "</div>"


def compare(english, bangla):
    """A translation must keep the English lesson's structure, code, links and answers."""
    errors = []
    parts = {
        "sections": lambda t: len(re.findall(r"^## (?!Question)", t, re.M)),
        "subheadings": lambda t: len(re.findall(r"^### ", t, re.M)),
        "table rows": lambda t: len(re.findall(r"^\|", t, re.M)),
        "tasks": lambda t: len(re.findall(r"^- \[ \] ", t, re.M)),
        "list items": lambda t: len(re.findall(r"^(?:- |\d+\. )", t, re.M)),
        "flashcards": lambda t: t.count(" :: "),
        "flow boxes": lambda t: [len(re.split(r"\n| \| ", b.strip())) for b in re.findall(r"^```flow\n(.*?)^```", t, re.M | re.S)],
        "language parts": lambda t: re.findall(r"^:::.*$", t, re.M),
        "code blocks": lambda t: re.findall(r"^```(?!flow)\w+\n.*?^```", t, re.M | re.S),
        "pictures": lambda t: re.findall(r"^!\[.+\]\((.+)\)$", t, re.M),
        "links": lambda t: re.findall(r"\]\((https?://[^)]+)\)", t),
        "question domains": lambda t: re.findall(r"^\*\*Domain:\*\* (.+)$", t.partition("## Question 1")[2], re.M),
        "answers": lambda t: re.findall(r"^\*\*Answer:\*\* (.+)$", t, re.M),
    }
    for name, count in parts.items():
        a, b = count(english), count(bangla)
        if a != b:
            detail = f": English {a}, Bangla {b}" if not name.startswith(("code", "links")) else ""
            errors.append(f"{name} differ from the English lesson{detail}")
    return errors


def render_question(q, lang="en"):
    text = TEXT[lang]
    kind = "checkbox" if len(q["answer"]) > 1 else "radio"
    options = "".join(
        f'<label class="option"><input type="{kind}" name="q{q["number"]}" value="{o["id"]}">'
        f'<span>{o["id"]}. {inline(o["text"])}</span></label>' for o in q["options"])
    return (f'<section class="question" data-answer="{",".join(q["answer"])}">'
            f'<h3>{text["question"]} {q["number"]}</h3>{markdown(q["stem"])}{options}'
            f'<button type="button" class="check" disabled>{text["check"]}</button>'
            f'<div class="explanation" hidden><p class="verdict" role="status"></p>{markdown(q["explanation"])}</div></section>')


def language_switch(en, bn, lang):
    link = lambda code, label, href: (f'<a href="{href}" lang="{code}" data-lang="{code}"'
                                      + (' aria-current="true"' if code == lang else "") + f">{label}</a>")
    return ('<span class="lang" role="group" aria-label="Language / ভাষা">'
            + link("en", "English", en) + link("bn", "বাংলা", bn) + "</span>")


def video_lessons(page):
    """The lessons that a video is made from, such as ['gemini/day-03', 'manus/day-03']."""
    sources = re.search(r"^\*\*Sources:\*\* (.+)$", page.with_suffix(".md").read_text(encoding="utf-8"), re.M)
    return [source.strip().removesuffix(".md") for source in sources.group(1).split(",")] if sources else []


def lesson_videos(track, base):
    """[(name, title)] of the finished videos about a lesson. The ones that are mainly about it come first."""
    found = []
    for page in (STUDY / "video").glob("*.html"):
        mine = [lesson for lesson in video_lessons(page) if lesson.startswith(f"{track}/")]
        if f"{track}/{base}" in mine:
            title = page.with_suffix(".md").read_text(encoding="utf-8").partition("\n")[0].removeprefix("# ")
            found.append((mine.index(f"{track}/{base}"), page.stem, title))
    return [(name, title) for _, name, title in sorted(found)]


def with_videos(main, videos, text):
    """Put a lesson and its videos in two tabs: (tabs, panels). watch.js opens the player, study/video/<name>.html, inside the page."""
    choose = "".join(f'<button type="button" data-video="{name}">{inline(title)}</button>' for name, title in videos)
    links = "".join(f'<p><a href="../video/{name}.html">{inline(title)}</a></p>' for name, title in videos)
    picker = f'<div class="videos" role="group" aria-label="{text["video"]}"{" hidden" if len(videos) == 1 else ""}>{choose}</div>'
    return (f'<div role="tablist" aria-label="{text["lesson"]} / {text["video"]}">'
            f'<button type="button" role="tab" id="tab-lesson" aria-controls="panel-lesson" aria-selected="true">{text["lesson"]}</button>'
            f'<button type="button" role="tab" id="tab-video" aria-controls="panel-video" aria-selected="false" tabindex="-1">{text["video"]}</button></div>',
            f'<div role="tabpanel" id="panel-lesson" aria-labelledby="tab-lesson">{main}</div>'
            f'<div role="tabpanel" id="panel-video" aria-labelledby="tab-video" hidden>{picker}<div id="player">{links}</div></div>')


def render(path, track, lesson, english=None):
    """Render a lesson page. For a Bangla lesson, pass the parsed English one as well."""
    base = path.name.split(".")[0]
    lang = "bn" if english else "en"
    text = TEXT[lang]
    hands_on = track in ("labs", "projects")
    if track == "projects" or track == "labs" and base.removesuffix("-console") in PLAIN_BANGLA:
        text = text | {"Clean up": "Cleanup"}
    label = lambda name: text.get(name, name)
    switch = language_switch(f"{base}.html", f"{base}.bn.html", lang) if (path.parent / f"{base}.bn.md").exists() else ""
    names = [name for name, _ in lesson["sections"]]
    if lesson["questions"]:
        names.insert(names.index("Sources"), "Practice questions")
    bodies = dict(lesson["sections"])
    content = []
    for number, name in enumerate(names):
        if name == "Flashcards":
            body = render_cards(lesson["cards"])
        elif name == "Practice questions":
            body = "".join(render_question(q, lang) for q in lesson["questions"]) + '<p id="quiz-score" class="muted"></p>'
        else:
            body = markdown(bodies[name])
        content.append(f'<section id="s{number}" class="part"><h2>{inline(label(name))}</h2>{body}</section>')
    if lesson["questions"]:  # Printed at the end of the PDF; hidden on screen.
        answers = "".join(f'<div class="key"><h3>{text["question"]} {q["number"]}: {", ".join(q["answer"])}</h3>'
                          f'{markdown(q["explanation"])}</div>' for q in lesson["questions"])
        content.append(f'<section class="answer-key"><h2>{text["answers"]}</h2>{answers}</section>')
    switcher = ""  # The tabs, or the two kinds of a lab.
    if track == "labs":
        # A lab can have a second page for the AWS console: <topic>-console.md
        topic = base.removesuffix("-console")
        if (path.parent / f"{topic}-console.md").exists():
            ending = ".bn.html" if english else ".html"
            link = lambda name, target: f'<a href="{target}{ending}"' + (' aria-current="page"' if target == base else "") + f">{name}</a>"
            switcher = (f'<nav class="ways" aria-label="{text["ways"]}">{link("AWS CLI", topic)}'
                      f'{link(text["console"], f"{topic}-console")}</nav>')
    toc = "".join(f'<li><a href="#s{n}">{inline(label(name))}</a></li>' for n, name in enumerate(names))
    title = html.escape(lesson["title"])
    kind = text["lab"] if track == "labs" else f'{text["project"]} · {text["week"]} {base.split("-")[1]}' if track == "projects" else TRACKS[track]
    part = "projects" if track == "projects" else "console" if base.endswith("-console") else "cli"
    back = TRACK_IDS[track] if track in TRACK_IDS else f"aif/{part}" if base.startswith("aif-") else part
    exam = "AIF-C01" if track == "aif" or base.startswith("aif-") else "DVA-C03"
    labs = PROJECTS.get(base, []) if track == "projects" else LABS.get(f"{track}/{base}", [])
    lab_link = "".join(f'<a href="../labs/{lab}{".bn" if english else ""}.html">{text["lab"]}{f": {LAB_NAMES.get(lab, lab.title())}" if len(labs) > 1 else ""}</a>'
                       for lab in labs)
    week = PROJECT_DAYS.get(f"{track}/{base}")
    lab_link += "".join(f'<a href="../projects/{name}{".bn" if english else ""}.html">{text["project"]} {number}</a>'
                        for number, name in enumerate((n for n in PROJECTS if n.startswith(f"week-{week}-")), 1)
                        if (STUDY / f"projects/{name}.html").exists())
    lab_script = f'<script>{(STUDY / "lab.js").read_text(encoding="utf-8")}</script>' if hands_on else ""
    styles = (STUDY / "lesson.css").read_text(encoding="utf-8")
    if hands_on:  # A copy button beside each name and value in the steps.
        styles += (STUDY / "values.css").read_text(encoding="utf-8")
        lab_script += f'<script>{(STUDY / "values.js").read_text(encoding="utf-8")}</script>'
    main = f"""{markdown(lesson["intro"])}
{"".join(content)}"""
    if english:  # Ticks are saved under the English wording, so both languages share progress.
        keys = iter(re.findall(r"^- \[[ x]\] (.+)$", "\n".join(body for _, body in english["sections"]), re.M))
        plain = lambda t: html.escape(re.sub(r"<[^>]+>", "", html.unescape(inline(t))), quote=True)
        main = re.sub(r'<input type="checkbox"><span>', lambda _: f'<input type="checkbox" data-key="{plain(next(keys))}"><span>', main)
    if not hands_on and (videos := lesson_videos(track, base)):
        switcher, main = with_videos(main, videos, text)
        lab_script += f'<script>{(STUDY / "watch.js").read_text(encoding="utf-8")}</script>'
    return f"""<!DOCTYPE html>
<html lang="{"bn" if english else "en-AU"}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>{styles}</style>
</head>
<body data-lesson="{track}/{base}">
<header><a href="../index.html#{back}">{text["all"]}</a><span id="progress"></span>{switch}</header>
<main class="layout">
<div class="top"><p class="muted">{exam} · {kind}</p><h1>{title}</h1>
<div class="bar">{switcher}<span class="files"><a href="{path.stem}.pdf">PDF</a>{lab_link}</span></div></div>
<nav aria-label="{text["contents"]}"><ol>{toc}</ol></nav>
<div class="text">{main}</div>
</main>
<script>{(STUDY / "lang.js").read_text(encoding="utf-8")}</script><script>{(STUDY / "lesson.js").read_text(encoding="utf-8")}</script>{lab_script}<script src="../../offline.js"></script>
</body>
</html>
"""


def source_name(source):
    """'manus/day-03.md' -> 'DVA v2, Day 3', and 'labs/iam.md' -> the lab's title."""
    folder, _, stem = source.removesuffix(".md").partition("/")
    if folder in TRACKS:
        return f"{TRACKS[folder]}, {days_label(stem)[0]}"
    return (STUDY / source).read_text(encoding="utf-8").partition("\n")[0].removeprefix("# ").partition(":")[0]


def video_page(name, title, sources, stage, transcript, data):
    """The page of a video. video.py makes the stage (player, questions and chapters), the transcript and the data."""
    read = lambda file: (STUDY / file).read_text(encoding="utf-8")
    ai = name.startswith("aif-")
    title = html.escape(title)
    links = "".join(f'<a href="../{html.escape(s.removesuffix(".md"))}.html">{html.escape(source_name(s))}</a>' for s in sources)
    return f"""<!DOCTYPE html>
<html lang="en-AU"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title><style>{read("lesson.css")}{read("player.css")}</style></head>
<body data-lesson="video/{name}">
<header><a href="../index.html#{"aif/videos" if ai else "videos"}">All lessons</a><span id="progress"></span></header>
<main class="watch"><div class="top"><p class="muted">{"AIF-C01" if ai else "DVA-C03"} · Video</p><h1>{title}</h1>
<div class="bar"><span class="files">{links}</span></div></div>
{stage}
<details><summary>Transcript (select a line to jump to it)</summary><div class="transcript">{transcript}</div></details>
</main>
<script>window.LESSON = {data};</script><script>{read("lang.js")}</script><script>{read("lesson.js")}</script><script>{read("player.js")}</script><script src="../../offline.js"></script>
</body></html>
"""


def refresh_pages():
    """Write every page again after a change to the design. The PDFs, videos and recordings stay as they are."""
    failed = False
    for track in ["projects", *TRACKS, "labs"]:
        paths = sorted(p for p in (STUDY / track).glob("*.md") if not p.name.endswith(".bn.md"))
        failed |= build(track, [(p, None, None) for p in paths], ["en", "bn"], False, pdf=False)
    for page in sorted((STUDY / "video").glob("*.html")):
        old = page.read_text(encoding="utf-8")
        part = lambda pattern: re.search(pattern, old, re.S).group(1)
        script = page.with_suffix(".md").read_text(encoding="utf-8")
        sources = [f"{lesson}.md" for lesson in video_lessons(page)]
        page.write_text(video_page(page.stem, script.partition("\n")[0].removeprefix("# "), sources, part(r'(<div class="stage">.*?</nav></div>)'),
                                   part(r'<div class="transcript">(.*?)</div></details>'), part(r"window\.LESSON = (.*?);</script>")), encoding="utf-8")
        print(f"wrote {page.relative_to(PROJECT)}")
    write_index()
    return failed


def print_copy(source, folder):
    """A copy of the page for printing. Links to local files would put this computer's folder names in the PDF."""
    page = source.read_text(encoding="utf-8")
    page = re.sub(r'(<a\b[^>]*?)\shref="(?!https?:|#)[^"]*"', r"\1", page)
    page = re.sub(r'(<(?:img|script|link)\b[^>]*?\s(?:src|href)=")(?!https?:|data:|#)([^"]*)"',
                  lambda m: f'{m[1]}{(source.parent / html.unescape(m[2])).resolve().as_uri()}"', page)
    copy = folder / source.name
    copy.write_text(page, encoding="utf-8")
    return copy


def write_pdf(source, target):
    browser = next((found for name in CHROME if (found := shutil.which(name))), None)
    if not browser:
        return "no Chrome, Edge or Chromium found; open the HTML page and use Print > Save as PDF"
    # Chrome can linger after printing, so wait for the file and then stop our own process.
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temp:
        draft = Path(temp) / "lesson.pdf"
        process = subprocess.Popen(
            [browser, "--headless=new", "--disable-gpu", "--no-first-run", "--no-pdf-header-footer",
             f"--user-data-dir={temp}/profile", f"--print-to-pdf={draft}", print_copy(source, Path(temp)).as_uri()],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        deadline = time.monotonic() + 60
        while time.monotonic() < deadline:
            finished = process.poll() is not None
            if draft.exists() and draft.read_bytes().rstrip().endswith(b"%%EOF"):
                break
            if finished:
                break
            time.sleep(0.2)
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
        if not draft.exists() or not draft.read_bytes().rstrip().endswith(b"%%EOF"):
            return "Chrome did not produce a PDF"
        shutil.copyfile(draft, target)
    return None


def both(en, bn):
    """The same text in both languages. The page shows the one that is selected."""
    return f'<span data-l="en">{en}</span><span data-l="bn" lang="bn">{bn}</span>'


def days_label(stem):
    """'day-05-06' -> ('Days 5–6', 'দিন 5–6')"""
    days = "–".join(str(int(n)) for n in stem.split("-")[1:])
    return f"{'Days' if '–' in days else 'Day'} {days}", f"দিন {days}"


def in_study_order(pages, track, lessons_of):
    """[(page, (English label, Bangla label))], by the first lesson that a page belongs to.

    A DVA page without a lesson in this track comes last, with the day of the other track."""
    other = {"gemini": "manus", "manus": "gemini"}.get(track)
    found = []
    for page in pages:
        for late, name in enumerate(filter(None, [track, other])):
            stems = [lesson.split("/")[1] for lesson in lessons_of(page) if lesson.startswith(f"{name}/")]
            if stems:
                label = days_label(stems[0])
                if late:
                    label = tuple(f"{TRACKS[name].removeprefix('DVA ')}, {text}" for text in label)
                found.append((late, stems[0], page.stem, page, label))
                break
        else:
            found.append((2, "", page.stem, page, ("", "")))
    return [(page, label) for *_, page, label in sorted(found, key=lambda item: item[:3])]


def write_index():
    page_title = lambda path: re.search(r"<title>(.*?)</title>", path.read_text(encoding="utf-8")).group(1)

    def entry(page):
        pdf = page.with_suffix(".pdf")
        link = f' · <a href="{page.parent.name}/{pdf.name}">PDF</a>' if pdf.exists() else ""
        day = page.stem.removesuffix(".bn")
        if page.parent.name == "manus" and (PROJECT / f"mock-exams/questions/{day}.md").exists():
            label = "মক পরীক্ষা" if page.stem.endswith(".bn") else "Mock exam"
            link += f' · <a href="../mock-exams/index.html#{day}">{label}</a>'
        title = re.sub(r"^(Days?|দিন) [\d–-]+: ", "", page_title(page))  # The day has its own column.
        return f'<a href="{page.parent.name}/{page.name}">{title}</a>{link}'

    def row(page, label=None, after=""):
        bangla = page.with_suffix(".bn.html")
        link = both(entry(page), entry(bangla) if bangla.exists() else entry(page) + ' <span class="muted">(ইংরেজি)</span>') + after
        return f"<li>{link}</li>" if label is None else f'<li><span class="day">{both(*label)}</span><span>{link}</span></li>'

    english = lambda folder, pattern="*.html": sorted(p for p in (STUDY / folder).glob(pattern) if not p.name.endswith(".bn.html"))
    topic = lambda page: page.stem.removesuffix("-console")
    lab_lessons = lambda page: [lesson for lesson in sorted(LABS) if topic(page) in LABS[lesson]]
    save = lambda page: f' <button type="button" class="save" data-save="study/video/{page.stem}.mp4" hidden></button>'

    def parts(track):
        """The tabs inside a track: (key, label, list items, command that makes the first item)."""
        # An AI Practitioner lesson can use a DVA lab. DVA shows every lab and video of its own.
        mine = (lambda p, lessons: any(l.startswith("aif/") for l in lessons(p))) if track == "aif" else (lambda p, lessons: not p.stem.startswith("aif-"))
        labs = in_study_order([p for p in english("labs") if mine(p, lab_lessons)], track, lab_lessons)
        videos = in_study_order([p for p in english("video") if mine(p, video_lessons)], track, video_lessons)
        console = lambda page: page.stem.endswith("-console")
        projects = [STUDY / f"projects/{name}.html" for name in PROJECTS] if track != "aif" else []
        week = lambda page: tuple(f'{TEXT[lang]["week"]} {page.stem.split("-")[1]}' for lang in ("en", "bn"))
        return [
            ("lessons", both("Lessons", "পাঠ"), [row(p, days_label(p.stem)) for p in english(track, "day-*.html")], f"<code>/{track} day-1</code>"),
            ("projects", both("Projects", "প্রজেক্ট"), [row(p, week(p)) for p in projects if p.exists()], ""),
            ("cli", both("CLI labs", "CLI ল্যাব"), [row(p, label) for p, label in labs if not console(p)], "<code>/lab lambda</code>"),
            ("console", both("Console labs", "Console ল্যাব"), [row(p, label) for p, label in labs if console(p)], "<code>/lab lambda</code>"),
            ("videos", both("Videos", "ভিডিও"), [row(p, label, save(p)) for p, label in videos], "<code>/video lambda</code>"),
        ]

    def tablist(name, items, style=""):
        buttons = "".join(f'<button type="button" role="tab" id="tab-{key}" aria-controls="panel-{key}">{label}</button>' for key, label, _ in items)
        panels = "".join(f'<section role="tabpanel" id="panel-{key}" aria-labelledby="tab-{key}">{body}</section>' for key, _, body in items)
        return f'<div role="tablist"{style} aria-label="{name}">{buttons}</div>{panels}'

    tracks = []
    for track, name in TRACKS.items():  # Tab order. The first tab opens by default.
        inside = [(f"{TRACK_IDS[track]}-{key}", label, f"<ul>{''.join(rows)}</ul>" if rows else f"<p>{both('Nothing here yet. Run', 'এখনো কিছু নেই। চালান')} {command}</p>")
                  for key, label, rows, command in parts(track) if rows or key == "lessons"]
        tracks.append((TRACK_IDS[track], name, tablist(name, inside, ' class="parts"')))
    read = lambda file: (STUDY / file).read_text(encoding="utf-8")
    (STUDY / "index.html").write_text(f"""<!DOCTYPE html>
<html lang="en-AU"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>AWS study lessons</title><style>{read("lesson.css")}</style></head>
<body><header><a href="../index.html">{both("Home", "হোম")}</a>{language_switch("#", "#", "en")}</header>
<div class="layout single"><main><h1>{both("AWS study lessons", "AWS পাঠসমূহ")}</h1>
{tablist("Courses / কোর্স", tracks)}</main></div><script>{read("lang.js")}</script><script>{read("tabs.js")}</script><script src="../offline.js"></script></body></html>
""", encoding="utf-8")
    offline.write()


# ---------- Commands ----------

def plan(track, chosen):
    for path, days, source in chosen:
        status = "EXISTS" if path.exists() else "NEW"
        bangla = "EXISTS" if path.with_suffix(".bn.md").exists() else "NEW"
        print(f"\n===== {status}: {path.relative_to(PROJECT)} (Days {', '.join(map(str, days))}; Bangla {bangla}) =====\n{source}")


def load(path):
    """Return (lesson, parsed English lesson or None, errors) for an English or Bangla file."""
    lesson, errors = parse_lesson(path)
    if not path.name.endswith(".bn.md"):
        return lesson, None, errors
    source = path.with_name(path.name.replace(".bn.md", ".md"))
    errors += compare(source.read_text(encoding="utf-8"), path.read_text(encoding="utf-8"))
    return lesson, parse_lesson(source)[0], errors


def build(track, chosen, langs, open_after, pdf=True):
    failed, pages = False, []
    paths = [p for path, _, _ in chosen for p in (path, path.with_suffix(".bn.md"))
             if (p.name.endswith(".bn.md") and "bn" in langs and p.exists()) or (p == path and "en" in langs)]
    for path in paths:
        name = path.relative_to(PROJECT)
        if not path.exists():
            print(f"{name}: not written yet")
            failed = True
            continue
        lesson, english, errors = load(path)
        if errors:
            print("\n".join(f"{name}: {e}" for e in errors))
            failed = True
            continue
        page, target = path.with_suffix(".html"), path.with_suffix(".pdf")
        page.write_text(render(path, track, lesson, english), encoding="utf-8")
        pages.append(page)
        print(f"wrote {page.relative_to(PROJECT)}")
        if not pdf:
            continue
        if problem := write_pdf(page, target):
            print(f"{name}: PDF not updated: {problem}")
            failed = True
        else:
            print(f"wrote {target.relative_to(PROJECT)}")
    write_index()
    if open_after and pages:
        webbrowser.open((pages[0] if len(pages) == 1 else STUDY / "index.html").as_uri())
    return failed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["plan", "build", "pages"], help="pages: write every page again after a change to the design, without PDFs")
    parser.add_argument("track", nargs="?", choices=[*TRACKS, "labs", "projects"])
    parser.add_argument("days", nargs="*", help="for example day-1,2,3 or 4-6; for labs and projects, a name such as lambda")
    parser.add_argument("--open", action="store_true", help="open the result in the browser")
    parser.add_argument("--lang", choices=["en", "bn"], help="build one language only")
    parser.add_argument("--no-pdf", action="store_true", help="update the web pages only")
    args = parser.parse_args()
    if args.command == "pages":
        sys.exit(refresh_pages())
    if not args.days:
        parser.error("give a track and days, for example: build manus day-1,2")
    if args.track in ("labs", "projects"):
        chosen = [(STUDY / args.track / f"{name}.md", [], "") for name in args.days]
    else:
        chosen = select(args.track, parse_days(args.days))
    if not chosen:
        sys.exit(1)
    if args.command == "plan":
        plan(args.track, chosen)
    elif build(args.track, chosen, [args.lang] if args.lang else ["en", "bn"], args.open, not args.no_pdf):
        sys.exit(1)


if __name__ == "__main__":
    main()
