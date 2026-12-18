"""Hand-check a sample of the citation check's judgments.

Liu et al. and Zheng et al. both validated their measures against human
judgment. This makes that possible here on a small scale.

    python -m eval.spot_check make     # writes eval/results/spot_check.csv
    (fill in the human_support column: full, partial, or none)
    python -m eval.spot_check score    # agreement between you and the checker

The CSV includes the point, the cited source titles and URLs, and the
checker's verdict in a separate column so you can hide it while labeling.
"""

import csv
import json
import random
import sys
from pathlib import Path

from explorer.pipeline import RUNS_DIR

from .verify import report_points

RESULTS = Path(__file__).resolve().parent / "results"
SHEET = RESULTS / "spot_check.csv"


def make(n=20, seed=1300):
    verified = json.loads((RESULTS / "verification.json").read_text(encoding="utf-8"))
    runs = {}
    for f in RUNS_DIR.glob("*.json"):
        r = json.loads(f.read_text(encoding="utf-8"))
        runs[r["claim"]] = r

    items = []
    for claim, systems in verified.items():
        run = runs[claim]
        for name, res in systems.items():
            report = run["report"] if name == "explorer" else run["baseline_relevance"]["report"]
            sources = run["selected"] if name == "explorer" else run["baseline_relevance"]["selected"]
            points = report_points(report)
            for p in res["points"]:
                if 0 <= p["id"] < len(points):
                    pt = points[p["id"]]
                    cited = [sources[i] for i in pt["source_ids"] if 0 <= i < len(sources)]
                    items.append({
                        "claim": claim, "system": name, "point": pt["text"],
                        "cited_sources": " | ".join(f"{s['title']} <{s['url']}>" for s in cited),
                        "human_support": "", "checker_support": p["support"],
                    })
    random.Random(seed).shuffle(items)
    with open(SHEET, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(items[0]))
        w.writeheader()
        w.writerows(items[:n])
    print(f"wrote {n} items to {SHEET}")


def score():
    rows = [r for r in csv.DictReader(open(SHEET, encoding="utf-8")) if r["human_support"].strip()]
    if not rows:
        print("no human labels filled in yet")
        return
    exact = sum(r["human_support"].strip().lower() == r["checker_support"] for r in rows)
    print(f"{len(rows)} labeled, exact agreement {exact}/{len(rows)} ({exact / len(rows):.0%})")


if __name__ == "__main__":
    {"make": make, "score": score}[sys.argv[1] if len(sys.argv) > 1 else "make"]()
