"""Turning a set of assessed documents into an epistemic exploration."""

from .evidence import consensus_note
from .llm import ask

SYSTEM = (
    "You write epistemic explorations of claims. Your job is to map the "
    "evidence, not to deliver a verdict dressed up as certainty. Weigh "
    "sources by the quality of their evidence, say plainly when one side's "
    "case is weak, and separate disagreements about facts from "
    "disagreements about methods, definitions, or values."
)

_points = {
    "type": "array",
    "items": {
        "type": "object",
        "properties": {
            "point": {"type": "string"},
            "source_ids": {"type": "array", "items": {"type": "integer"}},
            "strength": {"type": "string", "enum": ["weak", "moderate", "strong"]},
        },
        "required": ["point", "source_ids", "strength"],
    },
}

SCHEMA = {
    "type": "object",
    "properties": {
        "overall": {
            "type": "object",
            "properties": {
                "summary": {"type": "string"},
                "confidence": {"type": "string", "enum": ["low", "moderate", "high"]},
                "leaning": {"type": "string", "enum": [
                    "well_supported", "partly_supported", "contested",
                    "weakly_supported", "contradicted", "insufficient_evidence"]},
            },
            "required": ["summary", "confidence", "leaning"],
        },
        "supporting": _points,
        "opposing": _points,
        "source_reliability": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "source_id": {"type": "integer"},
                    "note": {"type": "string"},
                },
                "required": ["source_id", "note"],
            },
        },
        "disagreements": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "issue": {"type": "string"},
                    "positions": {"type": "array", "items": {
                        "type": "object",
                        "properties": {
                            "position": {"type": "string"},
                            "source_ids": {"type": "array", "items": {"type": "integer"}},
                        },
                        "required": ["position", "source_ids"],
                    }},
                    "kind": {"type": "string", "enum": [
                        "empirical", "methodological", "definitional", "values"]},
                    "why": {"type": "string"},
                },
                "required": ["issue", "positions", "kind", "why"],
            },
        },
        "unresolved_questions": {"type": "array", "items": {"type": "string"}},
        "what_would_change_the_picture": {"type": "array", "items": {"type": "string"}},
        "limits_of_this_evidence_set": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["overall", "supporting", "opposing", "source_reliability",
                 "disagreements", "unresolved_questions",
                 "what_would_change_the_picture", "limits_of_this_evidence_set"],
}


def _source_block(i, d):
    meta = (f"[{i}] {d['title']} ({d['domain']})\n"
            f"type: {d['source_type']} | stance: {d['stance']} | "
            f"evidence quality: {d['evidence_quality']}/5 | basis: {d['evidence_basis']}\n"
            f"concerns: {d['concerns']}\n")
    body = (d.get("text") or d["snippet"])[:3500]
    return meta + body


def synthesize(claim, docs, excluded=None, strong=None):
    """strong is evidence.strong_evidence() over all candidates. The baselines
    leave it out, so their prompts (and cached reports) stay the same."""
    sources = "\n\n".join(_source_block(i, d) for i, d in enumerate(docs))
    excluded_note = ""
    if excluded and excluded.get("below_quality_floor"):
        counts = ", ".join(f"{n} {s}" for s, n in excluded["below_quality_floor"].items())
        excluded_note = (f"\nFor context: {counts} other document(s) were found but left out "
                         "because their evidence quality was too low. If that matters, note it under 'limits of this evidence set'.\n")
    if strong is not None:
        excluded_note += consensus_note(strong)

    prompt = f"""CLAIM: {claim}

Using ONLY the sources below, write an epistemic exploration of this claim.
Cite sources by their [number]. Every point needs at least one source id.
Weight sources by evidence quality: a strong study outweighs several
opinion pieces. Where sources disagree, explain why they disagree.
{excluded_note}
SOURCES:

{sources}"""
    return ask(prompt, schema=SCHEMA, model="sonnet", system=SYSTEM)


def synthesize_unaided(claim):
    """Second baseline: the model answers from its own knowledge, no retrieval."""
    prompt = f"""CLAIM: {claim}

Write an epistemic exploration of this claim from your own knowledge.
You have no sources to cite, so leave every source_ids list empty and
leave source_reliability empty."""
    return ask(prompt, schema=SCHEMA, model="sonnet", system=SYSTEM)
