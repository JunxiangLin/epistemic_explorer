"""Check whether a report's points are actually backed by the sources it cites.

This follows Liu, Zhang & Liang (2023), "Evaluating Verifiability in
Generative Search Engines", which found that only about half of the
sentences from commercial AI search engines were fully supported by their
citations. Two numbers come out of it:

- citation recall: share of points fully supported by the sources they cite
- citation precision: share of individual citations that back up their point
  at least partly

Unlike the blind judge, this looks at the source text itself, not just the
report. It's still an LLM doing the checking, so treat it as an estimate.
"""

import json

from explorer.llm import ask
from explorer.retrieve import fetch_page

SCHEMA = {
    "type": "object",
    "properties": {
        "points": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "integer"},
                    "support": {"type": "string", "enum": ["full", "partial", "none"]},
                    "citations": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "source_id": {"type": "integer"},
                                "supports": {"type": "boolean"},
                            },
                            "required": ["source_id", "supports"],
                        },
                    },
                },
                "required": ["id", "support", "citations"],
            },
        },
    },
    "required": ["points"],
}

SYSTEM = ("You check citations. You only count a statement as supported if "
          "the cited text actually says it. Background knowledge doesn't count.")


def report_points(report):
    """Every cited statement in a report, flattened into one list."""
    points = []
    for side in ("supporting", "opposing"):
        for p in report[side]:
            points.append({"text": p["point"], "source_ids": p["source_ids"]})
    for d in report["disagreements"]:
        for pos in d["positions"]:
            points.append({"text": f"{d['issue']}: {pos['position']}", "source_ids": pos["source_ids"]})
    return points


def _source_text(d):
    # The whole extracted page (up to 6000 chars), which is what the assessor
    # read. The report writer saw a shorter excerpt plus the assessor's notes,
    # so a detail can be real but only checkable against the full page.
    text, _ = fetch_page(d["url"])
    if text:
        return text, True
    return d.get("snippet", ""), False


def verify_report(claim, report, sources):
    points = report_points(report)
    if not points:
        return {"points": [], "readable": []}

    texts = [_source_text(d) for d in sources]
    src_block = "\n\n".join(
        f"[{i}] {d['title']} ({d['domain']}){'' if ok else '  (search snippet only, page could not be read)'}\n{t}"
        for i, (d, (t, ok)) in enumerate(zip(sources, texts)))
    pt_block = "\n".join(f"{i}. {p['text']}  [cites: {', '.join(map(str, p['source_ids'])) or 'nothing'}]"
                         for i, p in enumerate(points))

    prompt = f"""CLAIM UNDER DISCUSSION: {claim}

Below are statements from a report about this claim, each followed by the
source ids it cites. For each statement:
- support: is the statement fully supported by the text of the sources it
  cites (full), only partly (partial), or not at all (none)? A statement
  with no citations is "none".
- citations: for each cited source id, does that source's text support the
  statement at least partly?

Judge only against the source text shown here.

STATEMENTS:
{pt_block}

SOURCES:
{src_block}"""
    out = ask(prompt, schema=SCHEMA, model="sonnet", system=SYSTEM)
    return {"points": out["points"], "readable": [ok for _, ok in texts], "n_points": len(points)}


def verify_metrics(result):
    pts = result["points"]
    if not pts:
        return {}
    cites = [c for p in pts for c in p["citations"]]
    return {
        "citation_recall": sum(p["support"] == "full" for p in pts) / len(pts),
        "partly_or_fully_supported": sum(p["support"] != "none" for p in pts) / len(pts),
        "citation_precision": (sum(c["supports"] for c in cites) / len(cites)) if cites else 0.0,
        "share_sources_readable": sum(result["readable"]) / max(len(result["readable"]), 1),
    }


def verify_run(run):
    return {
        "explorer": verify_report(run["claim"], run["report"], run["selected"]),
        "relevance": verify_report(run["claim"], run["baseline_relevance"]["report"],
                                   run["baseline_relevance"]["selected"]),
    }


if __name__ == "__main__":
    import sys
    from explorer.pipeline import RUNS_DIR
    run = json.loads(next(RUNS_DIR.glob(sys.argv[1] + "*.json")).read_text(encoding="utf-8"))
    res = verify_run(run)
    for k, v in res.items():
        print(k, verify_metrics(v))
