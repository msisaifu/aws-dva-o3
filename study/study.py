#!/usr/bin/env python3
"""Plan and build study lessons for the manus and gemini tracks."""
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

STUDY = Path(__file__).resolve().parent
PROJECT = STUDY.parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(PROJECT / "mock-exams"))
from build import parse_question  # noqa: E402  Lessons and mock exams share one question format.

REQUIRED = ["Objectives", "Exam traps and keywords", "Flashcards", "Sources"]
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
    if track == "manus":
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
        part = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2">\1</a>', part)
        out.append(part)
    # Bold can wrap code, so apply it after the pieces are joined.
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", "".join(out))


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


BLOCK_START = re.compile(r"```|#{1,6} |\||> |- |\d+\. ")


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
                       else f"<pre><code>{html.escape(chr(10).join(body))}</code></pre>")
        elif match := re.match(r"(#{1,6}) (.+)", line):
            level = len(match.group(1))
            out.append(f"<h{level}>{inline(match.group(2))}</h{level}>")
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
            out.append("<ol>" + "".join(f"<li>{inline(re.sub(r'^[0-9]+[.] ', '', x))}</li>" for x in items) + "</ol>")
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
    for name in REQUIRED:
        if name not in dict(sections):
            errors.append(f"missing section '## {name}'")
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


def render_cards(cards):
    return '<div class="cards">' + "".join(
        f'<button type="button" class="flashcard" aria-expanded="false"><span class="front">{inline(front)}</span>'
        f'<span class="back">{inline(back)}</span></button>' for front, back in cards) + "</div>"


def render_question(q):
    kind = "checkbox" if len(q["answer"]) > 1 else "radio"
    options = "".join(
        f'<label class="option"><input type="{kind}" name="q{q["number"]}" value="{o["id"]}">'
        f'<span>{o["id"]}. {inline(o["text"])}</span></label>' for o in q["options"])
    return (f'<section class="question" data-answer="{",".join(q["answer"])}">'
            f'<h3>Question {q["number"]}</h3>{markdown(q["stem"])}{options}'
            f'<button type="button" class="check" disabled>Check answer</button>'
            f'<div class="explanation" hidden><p class="verdict" role="status"></p>{markdown(q["explanation"])}</div></section>')


def render(path, track, lesson):
    names = [name for name, _ in lesson["sections"]]
    if lesson["questions"]:
        names.insert(names.index("Sources"), "Practice questions")
    bodies = dict(lesson["sections"])
    content = []
    for number, name in enumerate(names):
        if name == "Flashcards":
            body = render_cards(lesson["cards"])
        elif name == "Practice questions":
            body = "".join(map(render_question, lesson["questions"])) + '<p id="quiz-score" class="muted"></p>'
        else:
            body = markdown(bodies[name])
        content.append(f'<section id="s{number}" class="part"><h2>{inline(name)}</h2>{body}</section>')
    if lesson["questions"]:  # Printed at the end of the PDF; hidden on screen.
        answers = "".join(f'<div class="key"><h3>Question {q["number"]}: {", ".join(q["answer"])}</h3>'
                          f'{markdown(q["explanation"])}</div>' for q in lesson["questions"])
        content.append(f'<section class="answer-key"><h2>Answers and explanations</h2>{answers}</section>')
    toc = "".join(f'<li><a href="#s{n}">{inline(name)}</a></li>' for n, name in enumerate(names))
    title = html.escape(lesson["title"])
    return f"""<!DOCTYPE html>
<html lang="en-AU">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>{(STUDY / "lesson.css").read_text(encoding="utf-8")}</style>
</head>
<body data-lesson="{track}/{path.stem}">
<header><a href="../index.html">All lessons</a><a href="{path.stem}.pdf">PDF</a><span id="progress"></span></header>
<div class="layout">
<nav aria-label="Contents"><ol>{toc}</ol></nav>
<main><p class="muted">DVA-C03 · {track.capitalize()} track</p><h1>{title}</h1>
{markdown(lesson["intro"])}
{"".join(content)}</main>
</div>
<script>{(STUDY / "lesson.js").read_text(encoding="utf-8")}</script>
</body>
</html>
"""


def write_pdf(source, target):
    browser = next((found for name in CHROME if (found := shutil.which(name))), None)
    if not browser:
        return "no Chrome, Edge or Chromium found; open the HTML page and use Print > Save as PDF"
    # Chrome can linger after printing, so wait for the file and then stop our own process.
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temp:
        draft = Path(temp) / "lesson.pdf"
        process = subprocess.Popen(
            [browser, "--headless=new", "--disable-gpu", "--no-first-run", "--no-pdf-header-footer",
             f"--user-data-dir={temp}/profile", f"--print-to-pdf={draft}", source.as_uri()],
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


def write_index():
    blocks = []
    for track in ("manus", "gemini"):
        rows = []
        for path in sorted((STUDY / track).glob("day-*.html")):
            title = re.search(r"<title>(.*?)</title>", path.read_text(encoding="utf-8")).group(1)
            pdf = path.with_suffix(".pdf")
            link = f' · <a href="{track}/{pdf.name}">PDF</a>' if pdf.exists() else ""
            rows.append(f'<li><a href="{track}/{path.name}">{title}</a>{link}</li>')
        listing = f"<ul>{''.join(rows)}</ul>" if rows else f"<p>No lessons yet. Run <code>/{track} day-1</code>.</p>"
        blocks.append(f"<section><h2>{track.capitalize()} track</h2>{listing}</section>")
    videos = "".join(
        f'<li><a href="video/{path.name}">{re.search(r"<title>(.*?)</title>", path.read_text(encoding="utf-8")).group(1)}</a></li>'
        for path in sorted((STUDY / "video").glob("*.html")))
    blocks.append("<section><h2>Video lessons</h2>"
                  + (f"<ul>{videos}</ul>" if videos else "<p>No videos yet. Run <code>/video lambda</code>.</p>") + "</section>")
    (STUDY / "index.html").write_text(f"""<!DOCTYPE html>
<html lang="en-AU"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>DVA-C03 study lessons</title><style>{(STUDY / "lesson.css").read_text(encoding="utf-8")}</style></head>
<body><div class="layout single"><main><h1>DVA-C03 study lessons</h1>{''.join(blocks)}</main></div></body></html>
""", encoding="utf-8")


# ---------- Commands ----------

def plan(track, chosen):
    for path, days, source in chosen:
        status = "EXISTS" if path.exists() else "NEW"
        print(f"\n===== {status}: {path.relative_to(PROJECT)} (Days {', '.join(map(str, days))}) =====\n{source}")


def build(track, chosen, open_after):
    failed, pages = False, []
    for path, _, _ in chosen:
        name = path.relative_to(PROJECT)
        if not path.exists():
            print(f"{name}: not written yet")
            failed = True
            continue
        lesson, errors = parse_lesson(path)
        if errors:
            print("\n".join(f"{name}: {e}" for e in errors))
            failed = True
            continue
        page, pdf = path.with_suffix(".html"), path.with_suffix(".pdf")
        page.write_text(render(path, track, lesson), encoding="utf-8")
        pages.append(page)
        print(f"wrote {page.relative_to(PROJECT)}")
        if problem := write_pdf(page, pdf):
            print(f"{name}: PDF not updated: {problem}")
            failed = True
        else:
            print(f"wrote {pdf.relative_to(PROJECT)}")
    write_index()
    if open_after and pages:
        webbrowser.open((pages[0] if len(pages) == 1 else STUDY / "index.html").as_uri())
    return failed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["plan", "build"])
    parser.add_argument("track", choices=["manus", "gemini"])
    parser.add_argument("days", nargs="+", help="for example day-1,2,3 or 4-6")
    parser.add_argument("--open", action="store_true", help="open the result in the browser")
    args = parser.parse_args()
    chosen = select(args.track, parse_days(args.days))
    if not chosen:
        sys.exit(1)
    if args.command == "plan":
        plan(args.track, chosen)
    elif build(args.track, chosen, args.open):
        sys.exit(1)


if __name__ == "__main__":
    main()
