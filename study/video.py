# /// script
# requires-python = "==3.12.*"
# dependencies = ["kokoro-onnx==0.7.0", "soundfile==0.14.0", "playwright==1.66.1", "numpy"]
# ///
"""Turn a video script (study/video/<name>.md) into a narrated MP4, subtitles and an interactive page.

  uv run study/video.py check  <name>           validate, and draw every slide on one contact sheet
  uv run study/video.py build  <name> [--open]  make the .mp4, .srt and .html
  uv run --with faster-whisper study/video.py listen <name>   transcribe the voice and list doubtful lines
"""
import argparse
import difflib
import hashlib
import html
import json
import math
import re
import shutil
import subprocess
import sys
import textwrap
import urllib.request
import webbrowser
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import soundfile as sf

STUDY = Path(__file__).resolve().parent
sys.path.insert(0, str(STUDY))
sys.dont_write_bytecode = True
import study  # noqa: E402  Shares the lesson Markdown renderer, question format and index page.

OUT = STUDY / "video"
CACHE = Path.home() / ".cache" / "dva-video"
MODEL_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
FPS, RATE = 25, 24000            # RATE / FPS is a whole number, so sound and picture can't drift.
SENTENCE_GAP, LINE_GAP, SCENE_GAP = 0.28, 0.45, 0.9
LINE_CHARS = 42                  # Subtitles: at most two lines of 42 characters.

# How to say terms the voice gets wrong. Subtitles keep the written form.
SPOKEN = {
    "ARN": "A.R.N.", "ARNs": "A.R.N.s", "CLI": "C.L.I.", "STS": "S.T.S.", "TTL": "T.T.L.",
    "LSI": "L.S.I.", "GSI": "G.S.I.", "RCU": "R.C.U.", "WCU": "W.C.U.", "SAM": "Sam",
    "ECR": "E.C.R.", "ECS": "E.C.S.", "EKS": "E.K.S.", "ACM": "A.C.M.", "WAF": "waff",
    "CORS": "cors", "JSON": "jason", "YAML": "yammel", "OAuth": "oh auth", "MB": "megabytes",
    "GB": "gigabytes", "KB": "kilobytes", "ms": "milliseconds", ".NET": "dot net",
    "/tmp": "slash temp", "$LATEST": "dollar latest", "boto3": "boto three", "IaC": "I.A.C.",
    "400": "four hundred", "401": "four oh one", "403": "four oh three", "404": "four oh four",
    "OIDC": "O.I.D.C.", "JWT": "J.W.T.", "TLS": "T.L.S.", "RDS": "R.D.S.", "EBS": "E.B.S.", "NAT": "nat",
    "SaaS": "sass", "Kiro": "Keero", "buildspec": "build spec", "SSE-S3": "S.S.E. S3", "SSE-KMS": "S.S.E. K.M.S.",
    "RAG": "rag", "LLM": "L.L.M.", "LLMs": "L.L.M.s", "RLHF": "R.L.H.F.", "ROUGE": "roozh", "BLEU": "blue",
    "BERTScore": "Bert score", "A2I": "A. two I.", "MLOps": "M.L. ops", "MCP": "M.C.P.",
    "429": "four twenty-nine", "502": "five oh two", "504": "five oh four",
}
SPOKEN_RE = re.compile(r"(?<![\w.])(" + "|".join(map(re.escape, sorted(SPOKEN, key=len, reverse=True))) + r")(?!\w)")


# ---------- Script ----------

def sentences(line):
    return re.split(r"(?<=[.!?])\s+(?=[\"'A-Z0-9$/.])", line.replace("`", "").strip())


def parse(path):
    """Return (video, errors). Each scene has a body and lines of (reveals, text)."""
    text = path.read_text(encoding="utf-8")
    chunks = re.split(r"^## (.+)$", text, flags=re.M)
    title = re.match(r"# (.+)\n", chunks[0])
    sources = re.search(r"^\*\*Sources:\*\* (.+)$", chunks[0], re.M)
    errors = [] if title and sources else ["needs '# title' and '**Sources:** file, file' at the top"]
    scenes = []
    for name, block in zip(chunks[1::2], chunks[2::2]):
        if match := re.fullmatch(r"Question (\d+)", name.strip()):
            question, problems = study.parse_question(int(match.group(1)), block)
            errors += [f"{name}: {p}" for p in problems]
            if not scenes:
                errors.append(f"{name}: must come after a scene")
            else:
                scenes[-1]["questions"].append(question)
            continue
        body, marker, narration = block.partition("\n### Narration\n")
        lines = [(line.startswith("+ "), line.removeprefix("+ ").strip())
                 for line in narration.splitlines() if line.strip()]
        if not marker or not lines:
            errors.append(f"{name}: missing '### Narration'")
        scenes.append({"name": name.strip(), "body": body.strip(), "lines": lines, "questions": []})
    numbers = [q["number"] for s in scenes for q in s["questions"]]
    if numbers != list(range(1, len(numbers) + 1)):
        errors.append("questions are not numbered 1, 2, 3, ...")
    if not scenes:
        errors.append("no scenes")
    return {"title": title.group(1) if title else path.stem,
            "sources": [s.strip() for s in sources.group(1).split(",")] if sources else [],
            "scenes": scenes}, errors


# ---------- Slides ----------

SLIDE_CSS = """
* { box-sizing: border-box; margin: 0; }
body { width: 1920px; height: 1080px; overflow: hidden; background: #f7f8fa; color: #18212e; font-family: system-ui, sans-serif; }
#kicker { position: absolute; left: 120px; right: 120px; top: 56px; display: flex; justify-content: space-between; color: #566274; font-size: 26px; }
h1 { position: absolute; left: 120px; right: 120px; top: 108px; font-size: 68px; line-height: 1.1; letter-spacing: -.015em; }
#area { position: absolute; left: 120px; right: 120px; top: 232px; height: 640px; }
body::after { content: ""; position: absolute; left: 0; right: 0; top: 892px; bottom: 0; background: #18212e; }  /* Subtitles sit here. */
#content { font-size: 1em; line-height: 1.4; }
#content > * { margin: 0 0 .6em; }
#content > :last-child { margin-bottom: 0; }
ul, ol { padding-left: 1.1em; } li { margin: 0 0 .45em; } li::marker { color: #1f5fbf; font-weight: 700; }
table { width: 100%; border-collapse: collapse; background: #fff; } th, td { text-align: left; vertical-align: top; padding: .42em .7em; border: 2px solid #d3d9e2; }
th { background: #e8edf5; font-size: .85em; }
code { font-family: ui-monospace, Menlo, monospace; font-size: .88em; color: #174a96; }
pre { background: #18212e; border-radius: 14px; padding: .8em 1.1em; font-size: .78em; line-height: 1.5; } pre code { color: #eef2f8; font-size: 1em; }
blockquote { padding: .6em .9em; background: #fff2d6; border-radius: 12px; }
.flow { text-align: center; } .flow-row { display: flex; gap: 28px; justify-content: center; }
.flow-row div { flex: 0 1 780px; padding: .42em .8em; background: #fff; border: 3px solid #1f5fbf; border-radius: 14px; }
.flow-arrow { color: #566274; line-height: 1.15; }
.step { visibility: hidden; } .step.on { visibility: visible; }
li.now, blockquote.now { color: #123f85; } tr.now td { background: #e3edfd; } .flow-row.now div { background: #e3edfd; }
"""
# Marks what narration reveals: each list item, table row, flow row, code block, paragraph or callout.
SLIDE_JS = """() => {
  const steps = [...document.querySelectorAll('#content > p, #content > blockquote, #content > pre, #content li, #content tbody tr, .flow-row')];
  steps.forEach(s => s.classList.add('step'));
  window.steps = steps;
  const area = document.getElementById('area'), content = document.getElementById('content');
  let size = 56;
  const fits = () => { area.style.fontSize = size + 'px'; return content.scrollHeight <= area.clientHeight && content.scrollWidth <= area.clientWidth + 1; };
  while (!fits() && size > 28) size--;
  const heading = document.querySelector('h1');
  return { count: steps.length, fits: fits(), title: heading.scrollHeight < 90 };
}"""
SHOW_JS = """n => window.steps.forEach((s, i) => {
  s.classList.toggle('on', i < n); s.classList.toggle('now', i === n - 1);
  const arrow = s.previousElementSibling;
  if (arrow && arrow.className.startsWith('flow-arrow')) arrow.className = 'flow-arrow step' + (i < n ? ' on' : '');
})"""


def draw(video, folder, every_step):
    """Screenshot the slides. Returns ({(scene, shown): png}, errors)."""
    from playwright.sync_api import sync_playwright
    shots, errors, total = {}, [], len(video["scenes"])
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome")
        page = browser.new_page(viewport={"width": 1920, "height": 1080})
        for i, scene in enumerate(video["scenes"]):
            page.set_content(
                f"<!DOCTYPE html><style>{SLIDE_CSS}</style><div id=kicker><span>{html.escape(video['title'])}</span>"
                f"<span>{i + 1} / {total}</span></div><h1>{study.inline(scene['name'])}</h1>"
                f"<div id=area><div id=content>{study.markdown(scene['body'])}</div></div>")
            info = page.evaluate(SLIDE_JS)
            reveals = sum(r for r, _ in scene["lines"])
            if reveals != info["count"]:
                errors.append(f"{scene['name']}: {reveals} '+' lines but {info['count']} things to reveal")
            if not info["fits"]:
                errors.append(f"{scene['name']}: too much on the slide; split it into two scenes")
            if not info["title"]:
                errors.append(f"{scene['name']}: title is longer than one line")
            for shown in range(info["count"] + 1) if every_step else [info["count"]]:
                page.evaluate(SHOW_JS, shown)
                shots[i, shown] = folder / f"slide-{i:02}-{shown:02}.png"
                page.screenshot(path=shots[i, shown])
        browser.close()
    return shots, errors


# ---------- Voice ----------

def spoken(text):
    return SPOKEN_RE.sub(lambda m: SPOKEN[m.group(1)], text)


class Voice:
    def __init__(self, name, speed):
        self.name, self.speed, self.engine = name, speed, None
        (CACHE / "voice").mkdir(parents=True, exist_ok=True)

    def load(self):
        for file in ("kokoro-v1.0.onnx", "voices-v1.0.bin"):
            if not (CACHE / file).exists():
                print(f"downloading {file} (first run only)")
                part = CACHE / (file + ".part")
                urllib.request.urlretrieve(MODEL_URL + file, part)
                part.replace(CACHE / file)
        from kokoro_onnx import Kokoro
        self.engine = Kokoro(str(CACHE / "kokoro-v1.0.onnx"), str(CACHE / "voices-v1.0.bin"))

    def say(self, sentence):
        text = spoken(sentence)
        key = hashlib.sha256(f"{self.name}|{self.speed}|{text}".encode()).hexdigest()[:24]
        path = CACHE / "voice" / f"{key}.wav"
        if not path.exists():
            if not self.engine:
                self.load()
            lang = "en-gb" if self.name.startswith("b") else "en-us"
            audio, _ = self.engine.create(text, voice=self.name, speed=self.speed, lang=lang)
            draft = path.with_suffix(".part.wav")
            sf.write(draft, audio, RATE)
            draft.replace(path)  # An interrupted run can't leave a broken recording behind.
        return sf.read(path, dtype="float32")[0]


def caption_parts(sentence):
    """Split a sentence into subtitles of at most two lines, near punctuation where possible."""
    words, parts = sentence.split(), []
    while words:
        rest = " ".join(words)
        if len(textwrap.wrap(rest, LINE_CHARS, break_on_hyphens=False)) <= 2:
            parts.append(rest)
            break
        target = len(rest) / math.ceil(len(rest) / (LINE_CHARS * 1.8))
        best, best_score, length = 1, None, 0
        for n, word in enumerate(words[:-1], 1):
            length += len(word) + 1
            if len(textwrap.wrap(" ".join(words[:n]), LINE_CHARS, break_on_hyphens=False)) > 2:
                break
            score = abs(length - target) - (14 if word[-1] in ",;:" else 0)
            if best_score is None or score <= best_score:
                best, best_score = n, score
        parts.append(" ".join(words[:best]))
        words = words[best:]
    return parts


def narrate(video, voice):
    """Return (audio, segments, cues, transcript, chapters, checkpoints). Times are in seconds."""
    audio, segments, cues, transcript, chapters, checkpoints = [], [], [], [], [], []
    frames = 0
    silence = lambda seconds: np.zeros(round(seconds * RATE), dtype="float32")
    for i, scene in enumerate(video["scenes"]):
        chapters.append({"start": frames / FPS, "title": scene["name"].replace("`", "")})
        shown = 0
        for n, (reveal, text) in enumerate(scene["lines"]):
            shown += reveal
            start = frames / FPS
            pieces = [silence(0.5 if n == 0 else 0.1)]
            position = len(pieces[0])
            for sentence in sentences(text):
                sound = voice.say(sentence)
                parts, clock = caption_parts(sentence), position / RATE
                for part in parts:
                    length = len(sound) / RATE * len(part) / sum(map(len, parts))
                    cues.append({"start": start + clock, "end": start + clock + length,
                                 "text": "\n".join(textwrap.wrap(part, LINE_CHARS, break_on_hyphens=False))})
                    clock += length
                pieces += [sound, silence(SENTENCE_GAP)]
                position += len(sound) + len(pieces[-1])
            pieces.append(silence(SCENE_GAP if n == len(scene["lines"]) - 1 else LINE_GAP - SENTENCE_GAP))
            block = np.concatenate(pieces)
            count = math.ceil(len(block) * FPS / RATE)
            audio.append(np.pad(block, (0, count * RATE // FPS - len(block))))
            segments.append({"slide": (i, shown), "frames": count})
            transcript.append({"start": start, "scene": i, "text": text.replace("`", "")})
            frames += count
        for question in scene["questions"]:
            checkpoints.append({"time": frames / FPS, "number": question["number"]})
    return np.concatenate(audio), segments, cues, transcript, chapters, checkpoints


# ---------- Video ----------

def ffmpeg(*args):
    result = subprocess.run(["ffmpeg", "-y", "-v", "error", *map(str, args)], capture_output=True, text=True)
    if result.returncode:
        sys.exit(f"ffmpeg failed: {result.stderr.strip()[-600:]}")


def encode_segment(job):
    number, segment, previous, shots, folder = job
    target, length = folder / f"part-{number:03}.mp4", segment["frames"]
    still = lambda slide: ["-loop", 1, "-framerate", FPS, "-t", 0.4, "-i", shots[slide]]
    inputs, graph = still(segment["slide"]), "[0]null"
    if previous and previous["slide"] != segment["slide"]:  # A short fade from the previous slide.
        inputs += still(previous["slide"])
        graph = "[0]format=rgba,fade=in:st=0:d=0.32:alpha=1[new];[1][new]overlay"
    # Only the fade is blended; the last frame is then repeated, which is much faster.
    graph += f",scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,tpad=stop_mode=clone:stop={length}"
    ffmpeg(*inputs, "-filter_complex", graph, "-frames:v", length,
           "-c:v", "libx264", "-preset", "veryfast", "-tune", "stillimage",
           "-crf", 20, "-g", FPS * 2, "-threads", 2, "-colorspace", "bt709", "-color_primaries", "bt709",
           "-color_trc", "bt709", "-color_range", "tv", target)
    return target


def stamp(seconds, mark=","):
    ms = round(seconds * 1000)
    return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02}{mark}{ms % 1000:03}"


def build(name, video, voice, folder):
    # Slides and voice don't depend on each other, so make them at the same time.
    with ThreadPoolExecutor(1) as pool:
        drawing = pool.submit(draw, video, folder, True)
        audio, segments, cues, transcript, chapters, checkpoints = narrate(video, voice)
        shots, errors = drawing.result()
    if errors:
        return errors
    sf.write(folder / "voice.wav", audio, RATE)
    jobs = [(n, s, segments[n - 1] if n else None, shots, folder) for n, s in enumerate(segments)]
    with ThreadPoolExecutor(4) as pool:
        parts = list(pool.map(encode_segment, jobs))
    (folder / "parts.txt").write_text("".join(f"file '{p.name}'\n" for p in parts))
    srt = "".join(f"{n}\n{stamp(c['start'])} --> {stamp(c['end'])}\n{c['text']}\n\n" for n, c in enumerate(cues, 1))
    (OUT / f"{name}.srt").write_text(srt, encoding="utf-8")
    total = len(audio) / RATE
    meta = f";FFMETADATA1\ntitle={video['title']}\n"
    for n, chapter in enumerate(chapters):
        end = chapters[n + 1]["start"] if n + 1 < len(chapters) else total
        label = re.sub(r"([=;#\\])", r"\\\1", chapter["title"])
        meta += f"[CHAPTER]\nTIMEBASE=1/1000\nSTART={round(chapter['start'] * 1000)}\nEND={round(end * 1000)}\ntitle={label}\n"
    (folder / "meta.txt").write_text(meta, encoding="utf-8")
    draft = folder / "final.mp4"
    ffmpeg("-f", "concat", "-safe", 0, "-i", folder / "parts.txt", "-i", folder / "voice.wav",
           "-i", OUT / f"{name}.srt", "-i", folder / "meta.txt",
           "-map", "0:v", "-map", "1:a", "-map", "2:s", "-map_metadata", 3, "-map_chapters", 3,
           "-c:v", "copy", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", 48000, "-c:a", "aac", "-b:a", "80k",
           "-c:s", "mov_text", "-metadata:s:s:0", "language=eng", "-disposition:s:0", "default",
           "-movflags", "+faststart", draft)
    shutil.copyfile(draft, OUT / f"{name}.mp4")
    write_page(name, video, cues, transcript, chapters, checkpoints)
    print(f"wrote study/video/{name}.mp4 ({int(total // 60)}:{int(total % 60):02}), .srt and .html")
    return []


def source_name(source):
    """'manus/day-03.md' -> 'DVA v2, Day 3', and 'labs/iam.md' -> 'the lab's title'"""
    folder, _, stem = source.removesuffix(".md").partition("/")
    if folder in study.TRACKS:
        return f"{study.TRACKS[folder]}, {study.days_label(stem)[0]}"
    return (STUDY / source).read_text(encoding="utf-8").partition("\n")[0].removeprefix("# ").partition(":")[0]


def write_page(name, video, cues, transcript, chapters, checkpoints):
    read = lambda file: (STUDY / file).read_text(encoding="utf-8")
    questions = "".join(f'<div class="checkpoint" id="checkpoint-{q["number"]}" hidden>{study.render_question(q)}'
                        f'<button type="button" class="continue">Continue video</button></div>'
                        for scene in video["scenes"] for q in scene["questions"])
    clock = lambda t: f"{int(t // 60)}:{int(t % 60):02}"
    menu = "".join(f'<li><button type="button" class="seek" data-time="{c["start"]}">{html.escape(c["title"])}'
                   f'<span>{clock(c["start"])}</span></button></li>' for c in chapters)
    words = ""
    for i, chapter in enumerate(chapters):
        lines = "".join(f'<button type="button" class="line" data-time="{t["start"]}">{html.escape(t["text"])}</button>'
                        for t in transcript if t["scene"] == i)
        words += f'<h3>{html.escape(chapter["title"])}</h3>{lines}'
    sources = " · ".join(f'<a href="../{html.escape(s.removesuffix(".md"))}.html">{html.escape(source_name(s))}</a>' for s in video["sources"])
    back = "aif/videos" if name.startswith("aif-") else "videos"
    data = json.dumps({"cues": cues, "checkpoints": checkpoints}).replace("</", "<\\/")
    title = html.escape(video["title"])
    (OUT / f"{name}.html").write_text(f"""<!DOCTYPE html>
<html lang="en-AU"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title><style>{read("lesson.css")}{read("player.css")}</style></head>
<body data-lesson="video/{name}">
<header><a href="../index.html#{back}">All lessons</a><span id="progress"></span></header>
<main class="watch"><h1>{title}</h1>
<div class="stage"><div>
<video id="video" src="{name}.mp4" controls playsinline preload="metadata"></video>
<div id="checkpoints" aria-live="polite">{questions}</div>
<p id="quiz-score" class="muted"></p>
</div><nav aria-label="Chapters"><h2>Chapters</h2><ol>{menu}</ol></nav></div>
<p class="muted">Read more: {sources}</p>
<details><summary>Transcript (select a line to jump to it)</summary><div class="transcript">{words}</div></details>
</main>
<script>window.LESSON = {data};</script><script>{read("lang.js")}</script><script>{read("lesson.js")}</script><script>{read("player.js")}</script><script src="../../offline.js"></script>
</body></html>
""", encoding="utf-8")


# ---------- Checks ----------

def listen(video, voice):
    """Transcribe each line with speech recognition and print the ones that don't match the script."""
    from faster_whisper import WhisperModel
    model = WhisperModel("small.en", compute_type="int8", cpu_threads=2, num_workers=2)
    normal = lambda text: re.sub(r"[^a-z0-9]", "", text.lower())
    lines = [text for scene in video["scenes"] for _, text in scene["lines"]]
    sounds = [np.concatenate([voice.say(s) for s in sentences(text)]) for text in lines]

    def hear(sound):
        n = int(len(sound) * 16000 / RATE)
        sound = np.interp(np.arange(n) * RATE / 16000, np.arange(len(sound)), sound).astype("float32")
        return " ".join(s.text.strip() for s in model.transcribe(sound, beam_size=1)[0])

    match = lambda a, b: difflib.SequenceMatcher(None, normal(a), normal(b), autojunk=False).ratio()

    def check(job):
        line, sound = job
        result = hear(sound)
        if match(line, result) < 0.93:  # The recogniser can stop at a pause, so try each sentence alone.
            result = max(result, " ".join(hear(voice.say(s)) for s in sentences(line)), key=lambda r: match(line, r))
        return result

    with ThreadPoolExecutor(2) as pool:
        heard = list(pool.map(check, zip(lines, sounds)))
    scores = [match(a, b) for a, b in zip(lines, heard)]
    for score, line, result in sorted(zip(scores, lines, heard)):
        if score < 0.93:
            print(f"{score:.2f}\n  script: {line}\n  heard:  {result}")
    print(f"{len(lines)} lines, average match {sum(scores) / len(scores):.1%}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["check", "build", "listen"])
    parser.add_argument("name", help="script name in study/video, without .md")
    parser.add_argument("--voice", default="bf_emma", help="Kokoro voice: bf_emma (default), bm_george, af_heart ...")
    parser.add_argument("--speed", type=float, default=0.95)
    parser.add_argument("--open", action="store_true")
    args = parser.parse_args()
    path = OUT / f"{args.name.removesuffix('.md')}.md"
    if not path.exists():
        sys.exit(f"no script at {path}; available: {', '.join(p.stem for p in sorted(OUT.glob('*.md'))) or 'none'}")
    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg is needed: brew install ffmpeg")
    video, errors = parse(path)
    errors += [f"source not found: study/{s}" for s in video["sources"] if not (STUDY / s).exists()]
    voice = Voice(args.voice, args.speed)
    if not errors:
        folder = CACHE / "work" / path.stem
        if args.command != "listen":
            shutil.rmtree(folder, ignore_errors=True)
            folder.mkdir(parents=True)
        if args.command == "listen":
            listen(video, voice)
        elif args.command == "check":
            shots, errors = draw(video, folder, False)
            for n, shot in enumerate(shots.values()):
                shot.rename(folder / f"sheet-{n:03}.png")
            ffmpeg("-i", folder / "sheet-%03d.png", "-vf", f"scale=800:-1,tile=2x{math.ceil(len(shots) / 2)}:padding=12",
                   "-frames:v", 1, folder / "sheet.png")
            words = sum(len(t.split()) for s in video["scenes"] for _, t in s["lines"])
            print(f"{len(shots)} scenes, {words} words, about {words / 145:.1f} minutes\nslides: {folder / 'sheet.png'}")
        else:
            errors = build(path.stem, video, voice, folder)
            if not errors:
                study.write_index()
                if args.open:
                    webbrowser.open((OUT / f"{path.stem}.html").as_uri())
    if errors:
        sys.exit("\n".join(["Not finished:"] + errors))


if __name__ == "__main__":
    main()
