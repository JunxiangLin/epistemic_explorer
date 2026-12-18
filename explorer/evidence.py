"""Counting what backs each side, and checking whether the strong evidence agrees.

Two things the report should make visible, beyond the sources themselves:

- How widely supported each side is and by what kind of source. Shah &
  Bender (2022) argue that showing a range of viewpoints without this does
  little for the reader.
- Whether the strongest sources found largely agree. If they do, the verdict
  should say so instead of hedging (Huemer 2005: where experts agree, defer
  to the consensus).

Both are plain counts over the assessor's labels, no extra model calls.
"""

from collections import Counter

SIDES = ("supports", "opposes", "mixed")

# A consensus needs at least this many relevant quality-4+ sources, and this
# share of them on one side. With the 14 eval claims this flags MMR-autism,
# AI detectors, and nuclear safety, and nothing that's actually contested.
CONSENSUS_MIN_STRONG = 3
CONSENSUS_SHARE = 0.75


def side_profile(docs):
    """For each side: how many sources, how many are strong, and what types they are."""
    out = {}
    for side in SIDES:
        ds = [d for d in docs if d.get("stance") == side]
        out[side] = {
            "n": len(ds),
            "strong": sum(d["evidence_quality"] >= 4 for d in ds),
            "types": dict(Counter(d["source_type"] for d in ds).most_common()),
        }
    return out


def strong_evidence(candidates):
    """Stance counts among every relevant quality-4+ source found, picked or not."""
    strong = [d for d in candidates
              if d.get("relevance", 0) >= 2 and d["evidence_quality"] >= 4]
    counts = Counter(d["stance"] for d in strong if d["stance"] in SIDES)
    n = sum(counts.values())
    consensus = None
    if n >= CONSENSUS_MIN_STRONG:
        side, top = max(((s, counts[s]) for s in ("supports", "opposes")), key=lambda x: x[1])
        if top / n >= CONSENSUS_SHARE:
            consensus = {"side": side, "share": round(top / n, 2)}
    return {"n": n, "counts": {s: counts[s] for s in SIDES}, "consensus": consensus}


def consensus_note(strong):
    """The paragraph handed to the writer about what the strong evidence says."""
    c = strong["counts"]
    tally = (f"{c['supports']} support the claim, {c['opposes']} oppose it, "
             f"and {c['mixed']} are mixed")
    if strong["n"] < CONSENSUS_MIN_STRONG:
        # Too few strong sources to say anything either way. Telling the writer
        # "the evidence isn't clear" here made it hedge on claims that are fine
        # (the chatbot-citations claim had only two strong sources, both agreeing).
        return ""
    if strong["consensus"]:
        side = strong["consensus"]["side"]
        verdict = "well_supported" if side == "supports" else "contradicted"
        return (f"\nAcross everything found for this claim (not only the sources below), "
                f"{strong['n']} relevant high-quality (4+/5) sources were found: {tally}. "
                f"That is a clear consensus among the strongest evidence. Your overall "
                f"leaning should reflect it ('{verdict}') unless the sources below give a "
                f"specific, strong reason not to. If you depart from it, say exactly why in "
                f"the summary. Still present the minority evidence fairly and explain why it "
                f"carries less weight.\n")
    # No consensus: give the counts and nothing else. An earlier version added
    # "don't present it as settled", and that alone made the writer hedge on
    # claims where most strong sources agreed and none disagreed.
    return (f"\nAcross everything found for this claim (not only the sources below), "
            f"{strong['n']} relevant high-quality (4+/5) sources were found: {tally}.\n")
