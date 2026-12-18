"""End-to-end: claim in, exploration (and optionally the baselines) out."""

import hashlib
import json
import re
import time
from pathlib import Path

from .assess import assess_all
from .evidence import side_profile, strong_evidence
from .retrieve import attach_text, gather_candidates, plan_queries
from .selection import excluded_summary, relevance_only, select_diverse
from .synthesize import synthesize, synthesize_unaided

RUNS_DIR = Path(__file__).resolve().parent.parent / "runs"


def _slug(claim):
    s = re.sub(r"[^a-z0-9]+", "-", claim.lower()).strip("-")[:50]
    return f"{s}-{hashlib.md5(claim.encode()).hexdigest()[:6]}"


def _public(d):
    """Drop the full page text when saving, it's huge and not needed later."""
    return {k: v for k, v in d.items() if k != "text"}


def explore(claim, k=8, with_baselines=False, progress=print):
    t0 = time.time()

    progress("Planning search queries")
    # The claim as typed goes first so its results keep their original
    # ranking. That ranking is exactly what the relevance-only baseline uses.
    queries = [{"query": claim, "angle": "claim as written"}] + plan_queries(claim)

    progress(f"Searching {len(queries)} queries")
    docs = gather_candidates(queries)

    progress(f"Reading {len(docs)} pages")
    attach_text(docs)

    progress(f"Assessing {len(docs)} documents")
    assess_all(claim, docs)

    progress("Selecting a diverse, high-quality evidence set")
    chosen = select_diverse(docs, k=k)
    excluded = excluded_summary(docs, chosen)

    progress("Writing the exploration")
    strong = strong_evidence(docs)
    report = synthesize(claim, chosen, excluded, strong=strong)

    result = {
        "claim": claim,
        "queries": queries,
        "candidates": [_public(d) for d in docs],
        "selected": [_public(d) for d in chosen],
        "excluded": excluded,
        "strong_evidence": strong,
        "profile": side_profile(chosen),
        "report": report,
    }

    if with_baselines:
        progress("Running relevance-only baseline")
        top = relevance_only([d for d in docs if d["found_by"] == claim], k=k)
        result["baseline_relevance"] = {
            "selected": [_public(d) for d in top],
            "profile": side_profile(top),
            "report": synthesize(claim, top),
        }
        progress("Running no-retrieval baseline")
        result["baseline_unaided"] = {"selected": [], "report": synthesize_unaided(claim)}

    result["seconds"] = round(time.time() - t0, 1)
    RUNS_DIR.mkdir(exist_ok=True)
    out = RUNS_DIR / f"{_slug(claim)}.json"
    out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    result["saved_to"] = str(out)
    progress(f"Done in {result['seconds']}s")
    return result
