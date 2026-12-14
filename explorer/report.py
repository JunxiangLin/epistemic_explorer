"""Render a run as Markdown, for reading, pasting into the paper, or appendices."""

LEANING = {
    "well_supported": "Well supported",
    "partly_supported": "Partly supported",
    "contested": "Genuinely contested",
    "weakly_supported": "Weakly supported",
    "contradicted": "Contradicted by the evidence",
    "insufficient_evidence": "Not enough evidence to say",
}


def _cite(ids):
    return " " + "".join(f"[{i + 1}]" for i in ids) if ids else ""


def to_markdown(claim, report, sources):
    o = report["overall"]
    lines = [f"# {claim}", "",
             f"**{LEANING.get(o['leaning'], o['leaning'])}** (confidence: {o['confidence']})", "",
             o["summary"], ""]

    for title, key in [("Evidence for", "supporting"), ("Evidence against", "opposing")]:
        lines.append(f"## {title}")
        items = report[key]
        if not items:
            lines.append("_None found in this evidence set._")
        for p in items:
            lines.append(f"- *({p['strength']})* {p['point']}{_cite(p['source_ids'])}")
        lines.append("")

    if report["disagreements"]:
        lines.append("## Where sources disagree")
        for d in report["disagreements"]:
            lines.append(f"### {d['issue']} _({d['kind']})_")
            for pos in d["positions"]:
                lines.append(f"- {pos['position']}{_cite(pos['source_ids'])}")
            lines.append(f"\n{d['why']}\n")

    for title, key in [("Unresolved questions", "unresolved_questions"),
                       ("What would change the picture", "what_would_change_the_picture"),
                       ("Limits of this evidence set", "limits_of_this_evidence_set")]:
        if report[key]:
            lines.append(f"## {title}")
            lines += [f"- {q}" for q in report[key]]
            lines.append("")

    if sources:
        notes = {r["source_id"]: r["note"] for r in report["source_reliability"]}
        lines.append("## Sources")
        for i, s in enumerate(sources):
            lines.append(f"{i + 1}. [{s['title']}]({s['url']}) | {s['source_type']}, "
                         f"{s['stance']}, quality {s['evidence_quality']}/5")
            if i in notes:
                lines.append(f"   - {notes[i]}")
    return "\n".join(lines) + "\n"
