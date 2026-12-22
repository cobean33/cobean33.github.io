"""Why do laboratory tests get recalled? Analysis of public FDA device recall records.

    python analysis/recalls.py            use data/lab-recalls.csv
    python analysis/recalls.py --refresh  download current records from openFDA first

Standard library only. Source: https://open.fda.gov/apis/device/recall/
"""
import csv
import json
import math
import re
import sys
import urllib.parse
import urllib.request
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "lab-recalls.csv"
API = "https://api.fda.gov/device/recall.json"
SPECIALTIES = ("Clinical Chemistry", "Hematology", "Microbiology", "Immunology", "Pathology",
               "Clinical Toxicology", "Medical Genetics")
START, END = date(2015, 1, 1), date(2026, 9, 30)  # whole quarters only

# FDA files these under clinical chemistry, but patients use them at home or wear them.
NOT_LABORATORY = re.compile(r"infusion pump|over.the.counter|continuous glucose|at home", re.I)

# FDA's cause labels, grouped. Anything not listed counts as "not identified".
GROUPS = {
    "Software": ("Software design", "Software Design Change", "Software change control",
                 "Software Manufacturing/Software Deployment", "Software in the Use Environment",
                 "Software design (manufacturing process)"),
    "Materials and components": ("Nonconforming Material/Component", "Material/Component Contamination",
                                 "Mixed-up of materials/components", "Component design/selection",
                                 "Component change control", "Vendor change control",
                                 "Release of Material/Component prior to receiving test results",
                                 "Manufacturing material removal"),
    "Manufacturing process": ("Process control", "Process design", "Process change control", "Equipment maintenance",
                              "Environmental control", "Reprocessing Controls", "Storage"),
    "Device design": ("Device Design",),
    "Labeling and packaging": ("Error in labeling", "Labeling Change Control", "Labeling mix-ups", "Labeling design",
                               "Labeling False and Misleading", "Incorrect or no expiration date", "Packaging",
                               "Packaging process control", "Package design/selection", "Packaging change control"),
    "People and use": ("Employee error", "Use error"),
    "No FDA authorization": ("No Marketing Application",),
}
CAUSE_GROUP = {cause: group for group, causes in GROUPS.items() for cause in causes}
FIELDS = ("event", "started", "ended", "specialty", "device", "firm", "cause", "products")


def download():
    """Save one row per recall event. A single event can cover many products."""
    events, updated = {}, ""
    for specialty in SPECIALTIES:
        skip, total = 0, 1
        while skip < total:
            query = urllib.parse.urlencode({
                "search": f'openfda.medical_specialty_description:"{specialty}" AND '
                          f"event_date_initiated:[{START} TO {END}]", "limit": 1000, "skip": skip})
            request = urllib.request.Request(f"{API}?{query}", headers={"User-Agent": "lab-recall-study"})
            page = json.load(urllib.request.urlopen(request, timeout=60))
            total, updated = page["meta"]["results"]["total"], page["meta"]["last_updated"]
            for record in page["results"]:
                event = events.setdefault(record["res_event_number"], {
                    "event": record["res_event_number"], "started": record["event_date_initiated"],
                    "ended": record.get("event_date_terminated", ""), "specialty": specialty,
                    "device": record["openfda"]["device_name"], "firm": record["recalling_firm"],
                    "cause": record["root_cause_description"], "products": 0})
                event["products"] += 1
            skip += 1000
    DATA.parent.mkdir(exist_ok=True)
    with DATA.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(sorted(events.values(), key=lambda e: (e["started"], e["event"])))
    (DATA.parent / "source.json").write_text(json.dumps({"source": API, "fda_last_updated": updated}) + "\n")


def load():
    """Laboratory events only, and how many home-use events were left out."""
    with DATA.open(encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    lab = [row for row in rows if not NOT_LABORATORY.search(row["device"])]
    for row in lab:
        row["group"] = CAUSE_GROUP.get(row["cause"])
    return lab, len(rows) - len(lab)


def wilson(found, total, z=1.959964):
    p, zz = found / total, z * z
    middle = (p + zz / (2 * total)) / (1 + zz / total)
    half = z * math.sqrt(p * (1 - p) / total + zz / (4 * total * total)) / (1 + zz / total)
    return middle - half, middle + half


def survival(observations):
    """Kaplan-Meier share still open: [(days, share)]. observations: (days, closed?) pairs."""
    share, steps, at_risk = 1.0, [(0, 1.0)], len(observations)
    closed, left = Counter(d for d, done in observations if done), Counter(d for d, _ in observations)
    for day in sorted(left):
        if closed[day]:
            share *= 1 - closed[day] / at_risk
            steps.append((day, share))
        at_risk -= left[day]
    return steps


def median(steps):
    return next((day for day, share in steps if share <= 0.5), None)


def analyze(rows, today):
    known = [row for row in rows if row["group"]]
    causes = [(name, count, *wilson(count, len(known)))
              for name, count in Counter(row["group"] for row in known).most_common()]
    quarters = {f"{y} Q{q}": 0 for y in range(START.year, END.year + 1) for q in range(1, 5)
                if date(y, 3 * q - 2, 1) <= END}
    years = {str(y): [0, 0, 0] for y in range(START.year, END.year + 1)}  # events, cause known, software
    spans = []
    for row in rows:
        started = date.fromisoformat(row["started"])
        quarters[f"{started.year} Q{(started.month + 2) // 3}"] += 1
        year = years[str(started.year)]
        year[0] += 1
        year[1] += bool(row["group"])
        year[2] += row["group"] == "Software"
        ended = date.fromisoformat(row["ended"]) if row["ended"] else None
        spans.append((max(0, ((ended or today) - started).days), bool(ended)))
    mean = sum(quarters.values()) / len(quarters)
    return {"events": len(rows), "products": sum(int(r["products"]) for r in rows), "known": len(known),
            "causes": causes, "quarters": quarters, "mean": mean,
            "limits": (max(0, mean - 3 * math.sqrt(mean)), mean + 3 * math.sqrt(mean)), "years": years,
            "open": sum(not done for _, done in spans), "steps": survival(spans), "median_days": median(survival(spans))}


if __name__ == "__main__":
    if "--refresh" in sys.argv:
        download()
    source = json.loads((DATA.parent / "source.json").read_text())
    rows, excluded = load()
    result = analyze(rows, date.fromisoformat(source["fda_last_updated"]))
    print(f"{result['events']:,} laboratory recall events ({result['products']:,} products), "
          f"{START} to {END}; {excluded} home-use events left out")
    print(f"Cause identified for {result['known']:,}")
    for name, count, low, high in result["causes"]:
        print(f"  {name:<26}{count:>5}  {count / result['known']:.1%}  (95% {low:.1%} to {high:.1%})")
    low, high = result["limits"]
    print(f"Per quarter: mean {result['mean']:.1f}, 3-sigma limits {low:.1f} to {high:.1f}; outside:",
          {q: n for q, n in result["quarters"].items() if not low <= n <= high} or "none")
    print("Year: events, cause known, software", result["years"])
    print(f"Still open {result['open']}; median time to close {result['median_days']} days")
