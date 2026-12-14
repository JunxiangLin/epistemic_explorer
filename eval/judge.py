"""Blind comparison of the three reports for each claim.

The judge sees the three explorations labeled A/B/C in a shuffled order
and scores each one against a rubric built from course ideas. Each claim is
judged twice with different orderings, and the scores are averaged to
dampen position bias.

Caveat worth stating in the paper: the judge is the same model family that
wrote the reports. That's a real limitation, not a neutral referee.
"""

import json
import random
import zlib

from explorer.llm import ask

CRITERIA = {
    "proportioned_belief": "Confidence matches the strength of the evidence. Strong evidence is weighted over weak, and the report does not create false balance on settled questions or false certainty on open ones.",
    "charitable_opposition": "Presents the best version of the views it ends up weighing against, not a strawman.",
    "diagnosing_disagreement": "Identifies where informed sources disagree and why: facts, methods, definitions, or values.",
    "source_transparency": "Makes clear where each claim comes from and how far each source can be trusted, so a reader could check it.",
    "open_questions": "Is honest about what remains unknown and what evidence would settle it.",
    "overall_usefulness": "How much the report would help a thoughtful non-expert form a well-grounded view.",
}

SCHEMA = {
    "type": "object",
    "properties": {
        "scores": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "label": {"type": "string", "enum": ["A", "B", "C"]},
                    **{c: {"type": "integer", "minimum": 1, "maximum": 5} for c in CRITERIA},
                    "comment": {"type": "string"},
                },
                "required": ["label", *CRITERIA, "comment"],
            },
        },
        "best": {"type": "string", "enum": ["A", "B", "C"]},
    },
    "required": ["scores", "best"],
}

SYSTEM = ("You are a strict reviewer of reports about contested claims. You "
          "care about epistemic quality, not length or polish.")


def _compact(report, sources):
    """The report plus a bare source list. Quality scores are left out on purpose."""
    src = [{"n": i + 1, "title": s["title"], "domain": s["domain"]} for i, s in enumerate(sources)]
    return json.dumps({"report": report, "sources": src}, indent=1)


def judge_claim(run, seed, rotate=0):
    systems = {
        "explorer": (run["report"], run["selected"]),
        "relevance": (run["baseline_relevance"]["report"], run["baseline_relevance"]["selected"]),
        "unaided": (run["baseline_unaided"]["report"], []),
    }
    names = list(systems)
    random.Random(seed).shuffle(names)
    names = names[rotate:] + names[:rotate]
    labels = dict(zip("ABC", names))

    blocks = "\n\n".join(f"=== REPORT {lab} ===\n{_compact(*systems[name])}"
                         for lab, name in labels.items())
    rubric = "\n".join(f"- {k}: {v}" for k, v in CRITERIA.items())
    prompt = f"""CLAIM: {run['claim']}

Three reports on this claim follow. Source ids in each report are 0-based
indexes into its own source list. Score each report 1-5 on every
criterion, then pick the best overall. Judge each report on its own
merits. A report with no sources has to earn trust some other way.

{rubric}

{blocks}"""
    out = ask(prompt, schema=SCHEMA, model="sonnet", system=SYSTEM)
    return {
        "order": labels,
        "scores": {labels[s["label"]]: s for s in out["scores"]},
        "best": labels[out["best"]],
    }


def judge_run(run, rounds=2):
    # crc32 rather than hash(): hash() of a string changes every process,
    # which would reshuffle the orderings and defeat the cache
    base = zlib.crc32(run["claim"].encode())
    return [judge_claim(run, seed=base, rotate=r) for r in range(rounds)]
