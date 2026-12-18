"""Render a run as Markdown, for reading, pasting into the paper, or appendices."""

import re

from .evidence import side_profile

LEANING = {
    "well_supported": "Well supported",
    "partly_supported": "Partly supported",
    "contested": "Genuinely contested",
    "weakly_supported": "Weakly supported",
    "contradicted": "Contradicted by the evidence",
    "insufficient_evidence": "Not enough evidence to say",
}


def _refs(text):
    """The model sees sources numbered from 0; the list here starts at 1."""
    return re.sub(r"\[(\d+)\]", lambda m: f"[{int(m.group(1)) + 1}]", text)


def _cite(ids):
    return " " + "".join(f"[{i + 1}]" for i in ids) if ids else ""


def backing(p):
    """One line on what backs a side, e.g. '3 sources (2 rated 4+/5): 2 peer_reviewed, 1 news'."""
    if not p["n"]:
        return "No sources in this set take this side."
    types = ", ".join(f"{n} {t.replace('_', ' ')}" for t, n in p["types"].items())
    noun = "source" if p["n"] == 1 else "sources"
    return f"{p['n']} {noun} ({p['strong']} rated 4+/5): {types}"


def to_markdown(claim, report, sources, strong=None):
    o = report["overall"]
    lines = [f"# {claim}", "",
             f"**{LEANING.get(o['leaning'], o['leaning'])}** (confidence: {o['confidence']})", "",
             _refs(o["summary"]), ""]
    if strong and strong["n"]:
        c = strong["counts"]
        line = (f"_Strongest evidence found (quality 4+/5, {strong['n']} sources): "
                f"{c['supports']} support, {c['opposes']} oppose, {c['mixed']} mixed.")
        if strong["consensus"]:
            line += " These largely agree."
        lines += [line + "_", ""]
    prof = side_profile(sources) if sources else None

    for title, key, side in [("Evidence for", "supporting", "supports"),
                             ("Evidence against", "opposing", "opposes")]:
        lines.append(f"## {title}")
        if prof:
            lines += [f"_{backing(prof[side])}_", ""]
        items = report[key]
        if not items:
            lines.append("_None found in this evidence set._")
        for p in items:
            lines.append(f"- *({p['strength']})* {_refs(p['point'])}{_cite(p['source_ids'])}")
        lines.append("")

    if report["disagreements"]:
        lines.append("## Where sources disagree")
        for d in report["disagreements"]:
            lines.append(f"### {_refs(d['issue'])} _({d['kind']})_")
            for pos in d["positions"]:
                lines.append(f"- {_refs(pos['position'])}{_cite(pos['source_ids'])}")
            lines.append(f"\n{_refs(d['why'])}\n")

    for title, key in [("Unresolved questions", "unresolved_questions"),
                       ("What would change the picture", "what_would_change_the_picture"),
                       ("Limits of this evidence set", "limits_of_this_evidence_set")]:
        if report[key]:
            lines.append(f"## {title}")
            lines += [f"- {_refs(q)}" for q in report[key]]
            lines.append("")

    if sources:
        notes = {r["source_id"]: r["note"] for r in report["source_reliability"]}
        lines.append("## Sources")
        for i, s in enumerate(sources):
            lines.append(f"{i + 1}. [{s['title']}]({s['url']}) | {s['source_type']}, "
                         f"{s['stance']}, quality {s['evidence_quality']}/5")
            if i in notes:
                lines.append(f"   - {_refs(notes[i])}")
    return "\n".join(lines) + "\n"
