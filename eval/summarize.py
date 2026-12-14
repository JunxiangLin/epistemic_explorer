"""Turn the saved runs into tables for the paper.

    python -m eval.summarize            # metrics + judge (judge calls are cached)
    python -m eval.summarize --no-judge

Writes eval/results/summary.md, per_claim.csv, and judgments.json.
"""

import argparse
import csv
import json
import math
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from statistics import mean

from explorer.pipeline import RUNS_DIR

from .judge import CRITERIA, judge_run

HERE = Path(__file__).resolve().parent
OUT = HERE / "results"
SIDES = ("supports", "opposes", "mixed")


def set_metrics(docs):
    """Properties of a selected evidence set, using the explorer's own assessments."""
    if not docs:
        return {}
    k = len(docs)
    stances = Counter(d["stance"] for d in docs)
    probs = [n / k for n in stances.values()]
    entropy = -sum(p * math.log(p) for p in probs) / math.log(4)  # 4 possible stances
    return {
        "mean_quality": mean(d["evidence_quality"] for d in docs),
        "share_quality_4plus": sum(d["evidence_quality"] >= 4 for d in docs) / k,
        "share_quality_2orless": sum(d["evidence_quality"] <= 2 for d in docs) / k,
        "sides_covered": sum(1 for s in SIDES if stances[s]),
        "stance_entropy": entropy,
        "unique_domains": len({d["domain"] for d in docs}) / k,
        "source_types": len({d["source_type"] for d in docs}),
        "share_readable": sum(bool(d.get("fetched")) for d in docs) / k,
    }


def report_metrics(rep):
    return {
        "n_for": len(rep["supporting"]),
        "n_against": len(rep["opposing"]),
        "n_disagreements": len(rep["disagreements"]),
        "n_open_questions": len(rep["unresolved_questions"]),
        "leaning": rep["overall"]["leaning"],
        "confidence": rep["overall"]["confidence"],
    }


def load_runs():
    claims = json.loads((HERE / "claims.json").read_text(encoding="utf-8"))
    by_claim = {}
    for f in RUNS_DIR.glob("*.json"):
        r = json.loads(f.read_text(encoding="utf-8"))
        by_claim[r["claim"]] = r
    runs = []
    for c in claims:
        r = by_claim.get(c["claim"])
        if r and "baseline_relevance" in r:
            r["kind"] = c["kind"]
            runs.append(r)
    return runs


def fmt(x):
    return f"{x:.2f}" if isinstance(x, float) else str(x)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-judge", action="store_true")
    args = ap.parse_args()

    runs = load_runs()
    OUT.mkdir(exist_ok=True)
    print(f"{len(runs)} completed runs")

    rows, judgments = [], {}
    if not args.no_judge:
        print("judging...")
        with ThreadPoolExecutor(4) as pool:
            judged = dict(zip((r["claim"] for r in runs), pool.map(judge_run, runs)))

    for r in runs:
        row = {"claim": r["claim"], "kind": r["kind"], "candidates": len(r["candidates"])}
        for name, docs in [("explorer", r["selected"]), ("relevance", r["baseline_relevance"]["selected"])]:
            for m, v in set_metrics(docs).items():
                row[f"{name}.{m}"] = v
        for name, rep in [("explorer", r["report"]), ("relevance", r["baseline_relevance"]["report"]),
                          ("unaided", r["baseline_unaided"]["report"])]:
            for m, v in report_metrics(rep).items():
                row[f"{name}.{m}"] = v
        if not args.no_judge:
            j = judged[r["claim"]]
            judgments[r["claim"]] = j
            for name in ("explorer", "relevance", "unaided"):
                for c in CRITERIA:
                    row[f"judge.{name}.{c}"] = mean(rnd["scores"][name][c] for rnd in j)
                row[f"judge.{name}.wins"] = sum(rnd["best"] == name for rnd in j)
        rows.append(row)

    with open(OUT / "per_claim.csv", "w", newline="", encoding="utf-8") as f:
        keys = sorted({k for row in rows for k in row}, key=lambda k: (k != "claim", k != "kind", k))
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)
    if judgments:
        (OUT / "judgments.json").write_text(json.dumps(judgments, indent=2), encoding="utf-8")

    md = ["# Evaluation summary", "", f"{len(rows)} claims. Each system kept up to 8 sources.", ""]

    md += ["## Evidence sets (explorer vs. top search results)", "",
           "| metric | explorer | relevance-only |", "|---|---|---|"]
    for m in set_metrics(runs[0]["selected"]):
        e = mean(row[f"explorer.{m}"] for row in rows)
        b = mean(row[f"relevance.{m}"] for row in rows)
        md.append(f"| {m} | {fmt(e)} | {fmt(b)} |")
    md += ["", "Quality and stance labels come from the same assessor the explorer uses "
           "to choose sources, so these numbers partly measure the explorer against its own yardstick.", ""]

    md += ["## Report structure (mean counts)", "", "| | explorer | relevance-only | no retrieval |", "|---|---|---|---|"]
    for m in ("n_for", "n_against", "n_disagreements", "n_open_questions"):
        md.append(f"| {m} | " + " | ".join(fmt(mean(row[f'{n}.{m}'] for row in rows))
                                          for n in ("explorer", "relevance", "unaided")) + " |")

    if judgments:
        md += ["", "## Blind judge scores (1-5, averaged over 2 orderings)", "",
               "| criterion | explorer | relevance-only | no retrieval |", "|---|---|---|---|"]
        for c in CRITERIA:
            md.append(f"| {c} | " + " | ".join(fmt(mean(row[f'judge.{n}.{c}'] for row in rows))
                                              for n in ("explorer", "relevance", "unaided")) + " |")
        total = 2 * len(rows)
        md.append("| times picked best | " + " | ".join(
            f"{sum(row[f'judge.{n}.wins'] for row in rows)}/{total}"
            for n in ("explorer", "relevance", "unaided")) + " |")

    md += ["", "## Per-claim verdicts", "", "| claim | kind | explorer | relevance-only | no retrieval |", "|---|---|---|---|---|"]
    for row in rows:
        md.append(f"| {row['claim']} | {row['kind']} | " + " | ".join(
            f"{row[f'{n}.leaning']} ({row[f'{n}.confidence']})" for n in ("explorer", "relevance", "unaided")) + " |")

    (OUT / "summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"wrote {OUT / 'summary.md'}")


if __name__ == "__main__":
    main()
