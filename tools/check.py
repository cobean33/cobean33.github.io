"""Rebuild search.json, then check links, metadata and private data. Run before every commit:

    python tools/check.py
"""
import json
import re
import sys
from datetime import date
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).parents[1]
PAGES = ["index.html", "recalls.html", "labtrace.html", "privacy.html", "terms.html", "404.html"]
SKIP = {"script", "style", "svg", "noscript", "form"}
VOID = {"img", "meta", "link", "br", "input", "source", "hr"}


class Page(HTMLParser):
    def __init__(self, name):
        super().__init__()
        self.name, self.ids, self.links, self.problems = name, set(), [], []
        self.entries, self.main, self.skip, self.heading, self.anchor = [], False, 0, None, ""
        self.names = set()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("id"):
            if a["id"] in self.ids:
                self.problems.append(f"duplicate id {a['id']}")
            self.ids.add(a["id"])
        self.names.add(a.get("name") or a.get("property") or a.get("rel") or "")
        self.links += [a[k] for k in ("href", "src") if a.get(k)]
        self.links += [part.split()[0] for part in (a.get("srcset") or "").split(",") if part.strip()]
        if tag == "img" and not a.get("alt"):
            self.problems.append(f"image without alt text: {a.get('src')}")
        if "style" in a or any(k.startswith("on") for k in a):
            self.problems.append(f"inline style or handler on <{tag}>, blocked by the CSP")
        if tag == "script" and not a.get("src"):
            self.problems.append("inline script")
        if tag == "main":
            self.main = True
        if tag in SKIP:
            self.skip += 1
        if tag in ("section", "h1", "h2") and a.get("id"):
            self.anchor = a["id"]
        if self.main and not self.skip and tag in ("h1", "h2"):
            self.entries.append({"title": "", "url": self.name + (f"#{self.anchor}" if self.anchor else ""), "text": ""})
            self.heading = tag

    def handle_endtag(self, tag):
        if tag == "main":
            self.main = False
        if tag in SKIP:
            self.skip -= 1
        if tag == self.heading:
            self.heading = None

    def handle_data(self, data):
        if self.main and not self.skip and self.entries:
            self.entries[-1]["title" if self.heading else "text"] += data if self.heading else data + " "


pages = {}
for name in PAGES:
    pages[name] = Page(name)
    pages[name].feed((ROOT / name).read_text(encoding="utf-8"))

problems = [f"{p.name}: {x}" for p in pages.values() for x in p.problems]
for page in pages.values():
    for need in ("description", "og:image", "viewport", "icon"):
        if need not in page.names:
            problems.append(f"{page.name}: missing {need}")
    for link in page.links:
        if link.startswith("http://"):
            problems.append(f"{page.name}: insecure link {link}")
        if re.match(r"https?:|data:", link):
            continue
        path, _, anchor = link.lstrip("/").partition("#")
        if path and not (ROOT / path).exists():
            problems.append(f"{page.name}: broken link {link}")
        target = pages.get(path or page.name)
        if anchor and target and anchor not in target.ids:
            problems.append(f"{page.name}: missing anchor {link}")

PRIVATE = re.compile(r"[\w.+-]+@(?!users\.noreply)[\w-]+\.(com|edu|net)|[A-Z]:\\Users|gh[pos]_\w{20}|-----BEGIN", re.I)
for file in ROOT.rglob("*"):
    if file.suffix in {".html", ".js", ".css", ".json", ".md", ".txt", ".xml", ".svg"} and ".git" not in file.parts:
        if hit := PRIVATE.search(file.read_text(encoding="utf-8")):
            problems.append(f"{file.name}: possible private data: {hit[0]}")

# The published recall numbers must match the data.
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "analysis"))
import recalls  # noqa: E402

rows, _ = recalls.load()
updated = json.loads((ROOT / "data" / "source.json").read_text())["fda_last_updated"]
result = recalls.analyze(rows, date.fromisoformat(updated))
software = next(cause for cause in result["causes"] if cause[0] == "Software")
for name in ("index.html", "recalls.html"):
    text = (ROOT / name).read_text(encoding="utf-8")
    for number in (f"{result['events']:,}", f"{result['known']:,}", f"<b>{100 * software[1] / result['known']:.0f}%</b>"):
        if number not in text:
            problems.append(f"{name}: {number} is in the data but not on the page")

index = [{key: " ".join(value.split()) for key, value in entry.items()}
         for name in PAGES[:-1] for entry in pages[name].entries]
(ROOT / "search.json").write_text(json.dumps(index, ensure_ascii=False, indent=0) + "\n", encoding="utf-8", newline="\n")
print(f"{len(index)} search entries")
print("\n".join(problems) or "No problems found")
sys.exit(bool(problems))
