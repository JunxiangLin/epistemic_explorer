"""Turn the saved runs into tables for the paper.

    python -m eval.summarize            # metrics, judge, and citation check (all cached)
    python -m eval.summarize --no-judge --no-verify

Writes eval/results/summary.md, per_claim.csv, judgments.json, and verification.json.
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
from .verify import verify_metrics, verify_run

HERE = Path(__file__).resolve().parent
OUT = HERE / "results"
SIDES = ("supports", "opposes", "mixed")


def stance_mix(docs):
    c = Counter(d["stance"] for d in docs if d["stance"] in SIDES)
    n = sum(c.values())
    return {s: c[s] / n for s in SIDES} if n else None


def set_metrics(docs, pool):
    """Properties of a selected evidence set, using the explorer's own assessments.

    pool is every candidate found for the claim. The strong evidence in it
    (relevant, quality 4+) is the reference for proportionality: a set that
    tracks the evidence should lean the way the strong sources lean, not sit
    at 50/50 (Boykoff & Boykoff's "balance as bias").
    """
    if not docs:
        return {}
    k = len(docs)
    stances = Counter(d["stance"] for d in docs)
    strong = [d for d in pool if d["relevance"] >= 2 and d["evidence_quality"] >= 4]
    picked, ref = stance_mix(docs), stance_mix(strong)
    # total variation distance: 0 = same mix as the strong evidence, 1 = opposite
    gap = 0.5 * sum(abs(picked[s] - ref[s]) for s in SIDES) if picked and ref else 0.0
    weak_only = sum(1 for s in SIDES if stances[s]
                    and all(d["evidence_quality"] <= 2 for d in docs if d["stance"] == s))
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
        "gap_from_strong_evidence": gap,
        "sides_backed_only_by_weak_sources": weak_only,
    }


def judge_consistency(judgments):
    """How stable the judge is when only the order of the reports changes (Zheng et al. 2023)."""
    same_best, diffs, label_wins = 0, [], Counter()
    for rounds in judgments.values():
        a, b = rounds[0], rounds[1]
        same_best += a["best"] == b["best"]
        for name in a["scores"]:
            for c in CRITERIA:
                diffs.append(abs(a["scores"][name][c] - b["scores"][name][c]))
        for rnd in rounds:
            label = next(lab for lab, name in rnd["order"].items() if name == rnd["best"])
            label_wins[label] += 1
    return {
        "same_best_both_orders": f"{same_best}/{len(judgments)}",
        "mean_score_change": mean(diffs),
        "share_scores_unchanged": sum(d == 0 for d in diffs) / len(diffs),
        "best_by_position": {lab: label_wins[lab] for lab in "ABC"},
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
    ap.add_argument("--no-verify", action="store_true")
    args = ap.parse_args()

    runs = load_runs()
    OUT.mkdir(exist_ok=True)
    print(f"{len(runs)} completed runs")

    rows, judgments = [], {}
    if not args.no_judge:
        print("judging...")
        with ThreadPoolExecutor(4) as pool:
            judged = dict(zip((r["claim"] for r in runs), pool.map(judge_run, runs)))
    verified = {}
    if not args.no_verify:
        print("checking citations...")
        with ThreadPoolExecutor(4) as pool:
            verified = dict(zip((r["claim"] for r in runs), pool.map(verify_run, runs)))

    for r in runs:
        row = {"claim": r["claim"], "kind": r["kind"], "candidates": len(r["candidates"])}
        for name, docs in [("explorer", r["selected"]), ("relevance", r["baseline_relevance"]["selected"])]:
            for m, v in set_metrics(docs, r["candidates"]).items():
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
        if verified:
            for name, res in verified[r["claim"]].items():
                for m, v in verify_metrics(res).items():
                    row[f"verify.{name}.{m}"] = v
        if "explorer_ungated" in r:
            for m, v in set_metrics(r["explorer_ungated"]["selected"], r["candidates"]).items():
                row[f"ungated.{m}"] = v
            row["ungated.leaning"] = r["explorer_ungated"]["report"]["overall"]["leaning"]
            row["ungated.confidence"] = r["explorer_ungated"]["report"]["overall"]["confidence"]
        rows.append(row)

    with open(OUT / "per_claim.csv", "w", newline="", encoding="utf-8") as f:
        keys = sorted({k for row in rows for k in row}, key=lambda k: (k != "claim", k != "kind", k))
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)
    if judgments:
        (OUT / "judgments.json").write_text(json.dumps(judgments, indent=2), encoding="utf-8")
    if verified:
        (OUT / "verification.json").write_text(json.dumps(verified, indent=2), encoding="utf-8")

    md = ["# Evaluation summary", "", f"{len(rows)} claims. Each system kept up to 8 sources.", ""]

    md += ["## Evidence sets (explorer vs. top search results)", "",
           "| metric | explorer | relevance-only |", "|---|---|---|"]
    for m in set_metrics(runs[0]["selected"], runs[0]["candidates"]):
        e = mean(row[f"explorer.{m}"] for row in rows)
        b = mean(row[f"relevance.{m}"] for row in rows)
        md.append(f"| {m} | {fmt(e)} | {fmt(b)} |")
    md += ["", "Quality and stance labels come from the same assessor the explorer uses "
           "to choose sources, so these numbers partly measure the explorer against its own yardstick.",
           "", "`gap_from_strong_evidence` compares the set's for/against/mixed split with the split among "
           "all relevant quality-4+ sources found for the claim (0 = same lean, 1 = opposite). "
           "`sides_backed_only_by_weak_sources` counts sides that appear in the set only through quality-2 "
           "or lower sources, a rough false-balance signal.", ""]

    gated = [row for row in rows if "ungated.mean_quality" in row]
    if gated:
        md += ["## Effect of the quality-gated stance bonus", "",
               "The first run gave any document on a missing side a bonus. Now the bonus needs quality 3+. "
               f"This changed the set for {len(gated)} of {len(rows)} claims; the rest were identical.", "",
               "| claim | metric | before | after |", "|---|---|---|---|"]
        for row in gated:
            for m in ("mean_quality", "share_quality_2orless", "sides_covered",
                      "gap_from_strong_evidence", "sides_backed_only_by_weak_sources"):
                md.append(f"| {row['claim']} | {m} | {fmt(row[f'ungated.{m}'])} | {fmt(row[f'explorer.{m}'])} |")
            md.append(f"| {row['claim']} | verdict | {row['ungated.leaning']} ({row['ungated.confidence']}) | "
                      f"{row['explorer.leaning']} ({row['explorer.confidence']}) |")
        md.append("")

    if verified:
        md += ["## Citation check (do the cited sources back each point?)", "",
               "Method adapted from Liu, Zhang & Liang (2023). Each cited statement in a report is checked "
               "against the text of the sources it cites. Liu et al. found 51.5% citation recall and 74.5% "
               "precision for commercial generative search engines.", "",
               "| metric | explorer | relevance-only |", "|---|---|---|"]
        for m in ("citation_recall", "partly_or_fully_supported", "citation_precision", "share_sources_readable"):
            vals = [mean(row[f"verify.{n}.{m}"] for row in rows if f"verify.{n}.{m}" in row)
                    for n in ("explorer", "relevance")]
            md.append(f"| {m} | " + " | ".join(fmt(v) for v in vals) + " |")
        md += ["", "The no-retrieval baseline cites nothing, so it has no verifiable statements at all. "
               "Unreadable sources were checked against their search snippet only.", ""]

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
        jc = judge_consistency(judgments)
        md += ["", "### Judge consistency across the two orderings", "",
               "Zheng et al. (2023) found LLM judges favor answers in certain positions. Each claim was judged "
               "twice with the reports in a different order, so disagreement between the two rounds shows "
               "how much order alone moves the scores.", "",
               f"- Same report picked best in both orders: {jc['same_best_both_orders']}",
               f"- Mean change in a score between orders: {jc['mean_score_change']:.2f} points (1-5 scale)",
               f"- Scores unchanged between orders: {jc['share_scores_unchanged']:.0%}",
               "- Times each position was picked best: " + ", ".join(f"{k}: {v}" for k, v in jc["best_by_position"].items()),
               "", "Order effects aren't the only bias. Panickssery et al. (2024) show models favor their own "
               "writing, and every report here was written by the same model that judges them, so the judge "
               "can't separate the three systems on that axis.", ""]

    md += ["", "## Per-claim verdicts", "", "| claim | kind | explorer | relevance-only | no retrieval |", "|---|---|---|---|---|"]
    for row in rows:
        md.append(f"| {row['claim']} | {row['kind']} | " + " | ".join(
            f"{row[f'{n}.leaning']} ({row[f'{n}.confidence']})" for n in ("explorer", "relevance", "unaided")) + " |")

    (OUT / "summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"wrote {OUT / 'summary.md'}")


if __name__ == "__main__":
    main()
