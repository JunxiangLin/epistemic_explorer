"""Three ways to pick k evidence sentences out of the BM25 pool.

- top_k: the k highest BM25 scores. Plain relevance ranking.
- mmr: Carbonell & Goldstein's maximal marginal relevance. Each pick trades
  relevance against similarity to what's already chosen. Still no LLM.
- stance_aware: MMR plus a bonus for a stance (supports / refutes) that the
  set doesn't have yet. This is the explorer's idea; the stance labels come
  from Claude.

Wikipedia is one source, so the explorer's quality and outlet terms don't
apply here. This isolates the diversity part of the design.
"""

from .bm25 import tokenize

MMR_LAMBDA = 0.7
STANCE_BONUS = 0.3


def _sim(a, b):
    ta, tb = set(tokenize(a["text"])), set(tokenize(b["text"]))
    return len(ta & tb) / len(ta | tb) if ta and tb else 0.0


def top_k(pool, k=5):
    return pool[:k]


def _greedy(pool, k, bonus):
    top = max(p["bm25"] for p in pool) or 1.0
    chosen, rest = [], list(pool)
    while rest and len(chosen) < k:
        def score(p):
            rel = p["bm25"] / top
            red = max((_sim(p, c) for c in chosen), default=0.0)
            return MMR_LAMBDA * rel - (1 - MMR_LAMBDA) * red + bonus(p, chosen)
        best = max(rest, key=score)
        chosen.append(best)
        rest.remove(best)
    return chosen


def mmr(pool, k=5):
    return _greedy(pool, k, lambda p, chosen: 0.0)


def stance_aware(pool, k=5):
    def bonus(p, chosen):
        have = {c.get("stance") for c in chosen}
        if p.get("stance") in ("supports", "refutes") and p["stance"] not in have:
            return STANCE_BONUS
        return 0.0
    return _greedy(pool, k, bonus)


METHODS = {"top_k": top_k, "mmr": mmr, "stance_aware": stance_aware}
