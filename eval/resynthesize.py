"""Rewrite the explorer's report on saved runs after adding the consensus check.

    python -m eval.resynthesize

The sources stay the same. Only the report is rewritten, now with the
strong-evidence counts in the prompt (explorer/evidence.py). The earlier
report is kept under "explorer_before_consensus" so the two can be compared.
The baselines aren't touched.
"""

import json
from concurrent.futures import ThreadPoolExecutor

from explorer.evidence import side_profile, strong_evidence
from explorer.pipeline import RUNS_DIR
from explorer.retrieve import attach_text
from explorer.synthesize import synthesize


def redo(f):
    run = json.loads(f.read_text(encoding="utf-8"))
    if "explorer_before_consensus" not in run:
        run["explorer_before_consensus"] = {"report": run["report"]}

    # saved runs don't keep page text, so read the chosen pages again (cached)
    docs = [dict(d) for d in run["selected"]]
    attach_text(docs)
    strong = strong_evidence(run["candidates"])

    run["strong_evidence"] = strong
    run["profile"] = side_profile(run["selected"])
    if "baseline_relevance" in run:
        run["baseline_relevance"]["profile"] = side_profile(run["baseline_relevance"]["selected"])
    run["report"] = synthesize(run["claim"], docs, run.get("excluded"), strong=strong)
    f.write_text(json.dumps(run, indent=2), encoding="utf-8")

    before = run["explorer_before_consensus"]["report"]["overall"]["leaning"]
    after = run["report"]["overall"]["leaning"]
    return f"{run['claim'][:60]:62} {before:>20} -> {after}"


def main():
    with ThreadPoolExecutor(max_workers=4) as pool:
        for line in pool.map(redo, sorted(RUNS_DIR.glob("*.json"))):
            print(line, flush=True)


if __name__ == "__main__":
    main()
