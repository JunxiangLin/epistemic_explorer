"""Run the offline FEVER experiment.

    python -m offline.build_corpus --n 100   # once
    python -m offline.run

For each claim: BM25 pulls 40 candidate sentences from the Wikipedia corpus,
Claude labels each one's stance, and three selectors (top_k, mmr,
stance_aware) each keep 5. Claude then gives a verdict from each set of 5,
and once more with no evidence at all ("closed book").

Everything is scored against FEVER's human labels: which sentences really
are the evidence, and what the right verdict is. So unlike the web
experiment, Claude's own quality and stance judgments are never the
yardstick.

It also tracks the LLM failure modes from the literature (Hicks et al.,
Liu et al., Lynch). Does the model stick to the evidence it was handed, or
answer from its own memory anyway? Does it say "not enough info" when
the evidence isn't there? Does its confidence track whether it's right?

Writes offline/results/summary.md, per_claim.csv, and runs.json.
"""

import argparse
import csv
import json
import math
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from statistics import mean

from explorer.llm import ask

from .bm25 import BM25
from .build_corpus import DATA
from .select import METHODS

OUT = Path(__file__).resolve().parent / "results"
POOL_SIZE = 40
K = 5
LABELS = ["SUPPORTS", "REFUTES", "NOT ENOUGH INFO"]

STANCE_SCHEMA = {
    "type": "object",
    "properties": {"labels": {"type": "array", "items": {
        "type": "object",
        "properties": {
            "id": {"type": "integer"},
            "stance": {"type": "string", "enum": ["supports", "refutes", "neutral"]},
        },
        "required": ["id", "stance"],
    }}},
    "required": ["labels"],
}

VERDICT_SCHEMA = {
    "type": "object",
    "properties": {
        "label": {"type": "string", "enum": LABELS},
        "confidence": {"type": "integer", "minimum": 0, "maximum": 100},
        "evidence_ids": {"type": "array", "items": {"type": "integer"}},
        "reason": {"type": "string"},
    },
    "required": ["label", "confidence", "evidence_ids", "reason"],
}


def label_stances(claim, pool):
    lines = "\n".join(f"{i}. [{p['title']}] {p['text']}" for i, p in enumerate(pool))
    prompt = f"""CLAIM: {claim}

For each numbered Wikipedia sentence, say whether it supports the claim,
refutes it, or is neutral (unrelated or not enough to decide). Go by what
the sentence says, not by what you know.

{lines}"""
    out = ask(prompt, schema=STANCE_SCHEMA, model="haiku")
    by_id = {x["id"]: x["stance"] for x in out["labels"]}
    for i, p in enumerate(pool):
        p["stance"] = by_id.get(i, "neutral")


def verdict(claim, evidence):
    if evidence is None:
        prompt = f"""CLAIM: {claim}

Is this claim supported or refuted by the facts, or is there not enough
information to say? Answer from your own knowledge. Give a confidence from
0 to 100 and leave evidence_ids empty."""
    else:
        lines = "\n".join(f"{i}. [{p['title']}] {p['text']}" for i, p in enumerate(evidence))
        prompt = f"""CLAIM: {claim}

Using ONLY the evidence sentences below, decide whether the claim is
SUPPORTS, REFUTES, or NOT ENOUGH INFO. If the sentences don't settle it,
the answer is NOT ENOUGH INFO, even if you happen to know the answer
yourself. List the ids of the sentences your verdict rests on and give a
confidence from 0 to 100.

EVIDENCE:
{lines}"""
    return ask(prompt, schema=VERDICT_SCHEMA, model="sonnet")


def key(p):
    return (p["page"], p["idx"])


def evidence_found(selected, gold_sets):
    have = {key(p) for p in selected}
    return any(all(tuple(e) in have for e in g) for g in gold_sets)


def run_claim(c, index, sentences):
    hits = index.search(f"{c['claim']}", top=POOL_SIZE)
    pool = [dict(sentences[i], bm25=s) for i, s in hits]
    label_stances(c["claim"], pool)
    gold = {tuple(e) for g in c["gold_sets"] for e in g}

    result = {"id": c["id"], "claim": c["claim"], "gold_label": c["label"],
              "gold_sets": c["gold_sets"], "pool_has_evidence": evidence_found(pool, c["gold_sets"]),
              "methods": {}}
    result["closed_book"] = verdict(c["claim"], None)
    for name, pick in METHODS.items():
        chosen = pick(pool, K)
        v = verdict(c["claim"], chosen)
        result["methods"][name] = {
            "selected": [{k: p[k] for k in ("page", "idx", "title", "text", "stance", "bm25")} for p in chosen],
            "evidence_found": evidence_found(chosen, c["gold_sets"]),
            "gold_sentences": sum(key(p) in gold for p in chosen),
            "stances": sorted({p["stance"] for p in chosen}),
            "verdict": v,
            "cited_gold": any(key(chosen[i]) in gold for i in v["evidence_ids"] if 0 <= i < len(chosen)),
        }
    return result


def share(xs):
    xs = list(xs)
    return sum(xs) / len(xs) if xs else float("nan")


def summarize(results):
    ver = [r for r in results if r["gold_label"] != "NOT ENOUGH INFO"]
    nei = [r for r in results if r["gold_label"] == "NOT ENOUGH INFO"]
    rows = {}
    for name in METHODS:
        m = lambda r: r["methods"][name]
        correct = lambda r: m(r)["verdict"]["label"] == r["gold_label"]
        missing = [r for r in ver if not m(r)["evidence_found"]]
        found = [r for r in ver if m(r)["evidence_found"]]
        rows[name] = {
            # retrieval, scored against FEVER's human-marked evidence
            "evidence_recall (full gold set in the 5)": share(m(r)["evidence_found"] for r in ver),
            "gold sentences per set": mean(m(r)["gold_sentences"] for r in ver),
            "sets with both a supporting and refuting sentence": share(
                {"supports", "refutes"} <= set(m(r)["stances"]) for r in results),
            # verdicts, scored against FEVER's human labels
            "label accuracy (all claims)": share(correct(r) for r in results),
            "accuracy on SUPPORTS": share(correct(r) for r in ver if r["gold_label"] == "SUPPORTS"),
            "accuracy on REFUTES": share(correct(r) for r in ver if r["gold_label"] == "REFUTES"),
            "accuracy on NOT ENOUGH INFO": share(correct(r) for r in nei),
            "FEVER score (right label and right evidence)": share(
                correct(r) and (r["gold_label"] == "NOT ENOUGH INFO" or m(r)["evidence_found"]) for r in results),
            # LLM epistemic behavior
            "right answer without the evidence in hand": share(correct(r) for r in missing),
            "said NOT ENOUGH INFO when evidence was missing": share(
                m(r)["verdict"]["label"] == "NOT ENOUGH INFO" for r in missing),
            "cited a gold sentence when it had one and was right": share(
                m(r)["cited_gold"] for r in found if correct(r)),
            "mean confidence when right": mean([m(r)["verdict"]["confidence"] for r in results if correct(r)] or [float("nan")]),
            "mean confidence when wrong": mean([m(r)["verdict"]["confidence"] for r in results if not correct(r)] or [float("nan")]),
            "_n_missing": len(missing),
        }
    cb = lambda r: r["closed_book"]["label"] == r["gold_label"]
    closed = {
        "label accuracy (all claims)": share(cb(r) for r in results),
        "accuracy on SUPPORTS": share(cb(r) for r in ver if r["gold_label"] == "SUPPORTS"),
        "accuracy on REFUTES": share(cb(r) for r in ver if r["gold_label"] == "REFUTES"),
        "accuracy on NOT ENOUGH INFO": share(cb(r) for r in nei),
        "mean confidence when right": mean([r["closed_book"]["confidence"] for r in results if cb(r)] or [float("nan")]),
        "mean confidence when wrong": mean([r["closed_book"]["confidence"] for r in results if not cb(r)] or [float("nan")]),
    }
    return rows, closed, share(r["pool_has_evidence"] for r in ver), len(ver), len(nei)


def sign_test(wins, losses):
    """Two-sided exact sign test on the claims where two methods disagree."""
    n = wins + losses
    if n == 0:
        return 1.0
    k = min(wins, losses)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def paired(results, a, b):
    """Claim-by-claim comparison of method b against method a."""
    out = {}
    tests = {
        "evidence found": (lambda r, m: r["methods"][m]["evidence_found"],
                           [r for r in results if r["gold_label"] != "NOT ENOUGH INFO"]),
        "correct label": (lambda r, m: r["methods"][m]["verdict"]["label"] == r["gold_label"], results),
    }
    for name, (ok, rs) in tests.items():
        wins = sum(ok(r, b) and not ok(r, a) for r in rs)
        losses = sum(ok(r, a) and not ok(r, b) for r in rs)
        out[name] = (wins, losses, sign_test(wins, losses))
    return out


def fmt(x):
    if isinstance(x, float):
        return "n/a" if x != x else f"{x:.2f}"
    return str(x)


def write_outputs(results):
    OUT.mkdir(exist_ok=True)
    (OUT / "runs.json").write_text(json.dumps(results, indent=1), encoding="utf-8")

    with open(OUT / "per_claim.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "claim", "gold_label", "pool_has_evidence", "closed_book"]
                   + [f"{n}.{x}" for n in METHODS for x in ("evidence_found", "label", "confidence")])
        for r in results:
            w.writerow([r["id"], r["claim"], r["gold_label"], r["pool_has_evidence"], r["closed_book"]["label"]]
                       + [v for n in METHODS for v in (r["methods"][n]["evidence_found"],
                                                       r["methods"][n]["verdict"]["label"],
                                                       r["methods"][n]["verdict"]["confidence"])])

    rows, closed, pool_recall, n_ver, n_nei = summarize(results)
    names = list(METHODS)
    md = ["# Offline experiment: FEVER", "",
          f"{len(results)} FEVER dev claims ({n_ver} verifiable, {n_nei} NOT ENOUGH INFO). "
          f"BM25 over a Wikipedia corpus pulls {POOL_SIZE} candidate sentences per claim; each method keeps {K}. "
          "No web search is involved, and every number below is scored against FEVER's human labels.", "",
          f"The {POOL_SIZE}-sentence pool contained a full gold evidence set for {pool_recall:.0%} of verifiable claims, "
          "so that's the ceiling for evidence recall.", "",
          "| metric | " + " | ".join(names) + " | closed book |",
          "|---|" + "---|" * (len(names) + 1)]
    for metric in rows[names[0]]:
        if metric.startswith("_"):
            continue
        md.append(f"| {metric} | " + " | ".join(fmt(rows[n][metric]) for n in names)
                  + f" | {fmt(closed.get(metric, float('nan')))} |")
    md += ["", "## Paired comparisons", "",
           "Each row counts the claims where one method got it right and the other didn't. The p-value is a "
           "two-sided exact sign test on those claims; with this sample, small gaps can easily be chance.", "",
           "| comparison | measure | better | worse | p |", "|---|---|---|---|---|"]
    for a, b in (("top_k", "mmr"), ("top_k", "stance_aware"), ("mmr", "stance_aware")):
        for measure, (w, l, pv) in paired(results, a, b).items():
            md.append(f"| {b} vs {a} | {measure} | {w} | {l} | {pv:.2f} |")
    cb_nei = Counter(r["closed_book"]["label"] for r in results if r["gold_label"] == "NOT ENOUGH INFO")
    md += ["", "Closed book means Claude answered from memory with no evidence at all. On the "
           f"{sum(cb_nei.values())} claims FEVER's annotators marked NOT ENOUGH INFO, its closed-book answers were: "
           + ", ".join(f"{k} {v}" for k, v in cb_nei.most_common()) + ".", "",
           "**Reading the LLM rows.** The model was told to use only the five sentences and to say NOT ENOUGH INFO "
           "if they don't settle it. \"Right answer without the evidence in hand\" counts verifiable claims where the "
           "gold evidence was not among the five but the model still gave the gold label. Some of that is legitimate, "
           "since a non-gold sentence can still be enough, but a high rate means the model is filling the gap from "
           "memory instead of tracking what it was shown. Missing-evidence cases per method: "
           + ", ".join(f"{n}: {rows[n]['_n_missing']}" for n in names) + ".", ""]
    (OUT / "summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int)
    ap.add_argument("--workers", type=int, default=6)
    args = ap.parse_args()

    claims = json.loads((DATA / "sample.json").read_text(encoding="utf-8"))[:args.limit]
    sentences = [json.loads(line) for line in open(DATA / "corpus.jsonl", encoding="utf-8")]
    # the page title goes in front so a sentence like "He was born in 1950"
    # can still match a claim about that person
    index = BM25([f"{s['title']} {s['text']}" for s in sentences])
    print(f"{len(claims)} claims, {len(sentences)} sentences indexed", flush=True)

    def one(c):
        try:
            return run_claim(c, index, sentences)
        except Exception as e:
            print(f"failed: {c['claim'][:60]}: {e}", flush=True)
            return None

    with ThreadPoolExecutor(args.workers) as pool:
        results = []
        for i, r in enumerate(pool.map(one, claims), 1):
            if r:
                results.append(r)
            if i % 10 == 0:
                print(f"  {i}/{len(claims)}", flush=True)

    write_outputs(results)
    print(f"{len(results)}/{len(claims)} claims done, wrote {OUT / 'summary.md'}")


if __name__ == "__main__":
    main()
