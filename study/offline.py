"""List the files that the site keeps for offline use, in offline-files.js.

The lesson, video and exam builders run this. Run it yourself after editing index.html,
a stylesheet or a script by hand:  python3 study/offline.py
"""
import hashlib
import json
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
PAGES = ["index.html", "offline.js", "offline-files.js", "manifest.webmanifest", "icons/*.png",
         "study/*.html", "study/*.css", "study/*.js", "study/*/*.html", "study/labs/images/*/*",
         "mock-exams/*.html", "mock-exams/*.css", "mock-exams/*.js"]
MEDIA = ["study/*/*.pdf", "study/video/*.mp4"]


def write():
    target = PROJECT / "offline-files.js"
    find = lambda patterns: {p.relative_to(PROJECT).as_posix(): p for pattern in patterns
                             for p in sorted(PROJECT.glob(pattern)) if p != target}
    digest = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()[:12]
    media = find(MEDIA)
    pages = {name: digest(path) for name, path in find(PAGES).items()}
    data = {"pages": pages, "media": {name: digest(path) for name, path in media.items()},
            "sizes": {name: path.stat().st_size for name, path in media.items()}}
    version = hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()[:12]
    pages[target.name] = version  # The list can't contain its own fingerprint.
    target.write_text("// Made by study/offline.py. Don't edit.\nself.OFFLINE = "
                      + json.dumps({"version": version, **data}, indent=1) + ";\n", encoding="utf-8")


if __name__ == "__main__":
    write()
    print("wrote offline-files.js")
