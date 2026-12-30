#!/usr/bin/env python3
"""Validate questions/*.md, write questions.js, and optionally open the app."""
import argparse
import json
import re
import sys
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "study"))
import offline  # noqa: E402

DOMAINS = {
    "Development with AWS Services",
    "Security",
    "Testing and Deployment",
    "Troubleshooting and Optimization",
}
# The domains of AWS Certified AI Practitioner (AIF-C01), used by the lessons in study/aif.
AIF_DOMAINS = {
    "Fundamentals of AI and ML",
    "Fundamentals of GenAI",
    "Applications of Foundation Models",
    "Guidelines for Responsible AI",
    "Security, Compliance, and Governance for AI Solutions",
}
COUNTS = {"TWO": 2, "THREE": 3}
DAY_QUESTIONS = 30


def field(name, text):
    match = re.search(rf"^\*\*{name}:\*\*[ \t]*(.+)$", text, re.M)
    return match.group(1).strip() if match else ""


def parse_question(number, block):
    errors = []
    body, _, answer_part = block.partition("<details>")
    options = re.findall(r"^- ([A-F])\. (.+)$", body, re.M)
    stem = re.split(r"^- A\. ", body, maxsplit=1, flags=re.M)[0]
    stem = re.sub(r"^\*\*(Domain|Topic|Day):\*\*.*$", "", stem, flags=re.M).strip()
    answer = re.findall(r"[A-F]", field("Answer", answer_part))
    match = re.search(r"\*\*Explanation:\*\*(.*?)(?:</details>|\Z)", answer_part, re.S)
    explanation = match.group(1).strip() if match else ""
    domain = field("Domain", body)
    letters = [letter for letter, _ in options]

    if domain not in DOMAINS | AIF_DOMAINS:
        errors.append(f"unknown domain '{domain}'")
    if not stem:
        errors.append("missing question text")
    if len(options) < 4 or letters != list("ABCDEF")[: len(letters)]:
        errors.append("needs at least four options, lettered in order from A")
    if len({text for _, text in options}) != len(options):
        errors.append("duplicate options")
    if not answer or len(set(answer)) != len(answer) or not set(answer) <= set(letters):
        errors.append("answer is missing or does not match the options")
    select = re.search(r"\(Select (\w+)\.\)", stem)
    if len(answer) != (COUNTS.get(select.group(1), 0) if select else 1):
        errors.append("number of answers does not match the '(Select ...)' wording")
    if len(answer) > 1 and len(options) < 5:
        errors.append("multiple response needs at least five options")
    if not explanation:
        errors.append("missing explanation")
    if re.search(r"\b[Oo]ptions? [A-F]\b", explanation):
        errors.append("explanation refers to an option letter, but options are shuffled")

    day = field("Day", body)
    return {
        "number": number,
        "domain": domain,
        "topic": field("Topic", body),
        **({"day": int(day)} if day.isdigit() else {}),
        "stem": stem,
        "options": [{"id": letter, "text": text.strip()} for letter, text in options],
        "answer": sorted(answer),
        "explanation": explanation,
    }, errors


def parse_set(path):
    text = path.read_text(encoding="utf-8")
    title = re.search(r"^# (.+)$", text, re.M)
    parts = re.split(r"^## Question (\d+)[ \t]*$", text, flags=re.M)
    errors = [] if title else [f"{path.name}: missing '# title'"]
    questions = []
    for number, block in zip(parts[1::2], parts[2::2]):
        question, problems = parse_question(int(number), block)
        questions.append(question)
        errors += [f"{path.name} question {number}: {p}" for p in problems]
    if not questions:
        errors.append(f"{path.name}: no questions found")
    if [q["number"] for q in questions] != list(range(1, len(questions) + 1)):
        errors.append(f"{path.name}: questions are not numbered 1, 2, 3, ...")
    return {
        "id": path.stem,
        "title": title.group(1).strip() if title else path.stem,
        "questions": questions,
    }, errors


def add_bangla(path, exam):
    """Add the Bangla explanations from <set>.bn.md, if that file exists."""
    if not path.exists():
        print(f"note: {exam['id']} has no Bangla explanations yet ({path.name})")
        return []
    parts = re.split(r"^## Question (\d+)[ \t]*$", path.read_text(encoding="utf-8"), flags=re.M)
    texts = {int(n): text.strip() for n, text in zip(parts[1::2], parts[2::2])}
    code = lambda text: set(re.findall(r"`([^`]+)`", text))
    errors = []
    for q in exam["questions"]:
        text = texts.pop(q["number"], "")
        if not re.search(r"[\u0980-\u09FF]", text):
            errors.append(f"{path.name} question {q['number']}: missing Bangla explanation")
        elif code(text) != code(q["explanation"]):
            errors.append(f"{path.name} question {q['number']}: code terms differ: {code(text) ^ code(q['explanation'])}")
        q["explanation_bn"] = text
    return errors + [f"{path.name} question {n}: no such question" for n in texts]


def day_errors(exam):
    """Check a day-NN set: 30 questions, each marked with this day or an earlier one."""
    match = re.fullmatch(r"day-(\d\d)", exam["id"])
    if not match:
        return []
    exam["day"] = int(match.group(1))
    errors = [f"{exam['id']}: has {len(exam['questions'])} questions, needs {DAY_QUESTIONS}"] \
        if len(exam["questions"]) != DAY_QUESTIONS else []
    return errors + [f"{exam['id']} question {q['number']}: needs '**Day:** N', from 1 to {exam['day']}"
                     for q in exam["questions"] if not 1 <= q.get("day", 0) <= exam["day"]]


def longest_answer_warning(exam):
    singles = [q for q in exam["questions"] if len(q["answer"]) == 1 and q["options"]]
    longest = sum(
        max(q["options"], key=lambda o: len(o["text"]))["id"] == q["answer"][0]
        for q in singles
    )
    if len(singles) >= 8 and longest / len(singles) > 0.5:
        print(f"warning: {exam['id']}: the correct option is the longest in "
              f"{longest} of {len(singles)} single-answer questions")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--open", nargs="?", const="", metavar="SET",
                        help="open the app, with this set selected (default: newest)")
    parser.add_argument("--check", metavar="SET", help="only check this set, and write nothing")
    args = parser.parse_args()

    exams, errors = [], []
    for path in sorted(p for p in (ROOT / "questions").glob("*.md") if not p.name.endswith(".bn.md")
                       and args.check in (None, p.stem)):
        exam, problems = parse_set(path)
        problems += add_bangla(path.with_suffix(".bn.md"), exam) + day_errors(exam)
        exams.append(exam)
        errors += problems
    if not exams:
        errors.append("no question sets in questions/")
    ids = [exam["id"] for exam in exams]
    selected = (args.open or "").removesuffix(".md") or (ids[-1] if ids else "")
    if ids and selected not in ids:
        errors.append(f"no set called '{selected}'; available: {', '.join(ids)}")
    if errors:
        sys.exit("\n".join(["Not built:"] + errors))

    for exam in exams:
        longest_answer_warning(exam)
        print(f"{exam['id']}: {len(exam['questions'])} questions")
    if args.check:
        return
    data = json.dumps({"selected": selected, "exams": exams}, ensure_ascii=False, separators=(",", ":"))
    (ROOT / "questions.js").write_text(
        f"// Generated by build.py from questions/*.md. Do not edit.\nwindow.EXAM_DATA = {data};\n",
        encoding="utf-8")
    offline.write()
    if args.open is not None:
        webbrowser.open((ROOT / "index.html").as_uri())


if __name__ == "__main__":
    main()
