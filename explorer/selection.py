"""Choosing which documents make it into the final evidence set.

Two ways to pick k documents from the candidate pool:

- relevance_only: what a plain search engine gives you, the top hits for
  the claim as typed. This is the baseline.
- select_diverse: greedy selection that values evidence quality and
  relevance, but also rewards covering stances, source types, and outlets
  not already in the set.

An even split between "for" and "against" isn't the goal. That would hand
a blog post the same weight as a meta-analysis. So there's a quality floor,
and a missing stance only gets a bonus if a document clears that floor.
"""

import re

QUALITY_FLOOR = 2
MIN_RELEVANCE = 2

STANCE_BONUS = 0.35
TYPE_BONUS = 0.12
DOMAIN_REPEAT_PENALTY = 0.3
REDUNDANCY_PENALTY = 0.25


# "neutral" means background material, so it isn't a side worth balancing
BALANCED_STANCES = {"supports", "opposes", "mixed"}


def base_value(d):
    v = (d["evidence_quality"] / 5) * (d["relevance"] / 3)
    # judged from a search snippet alone, so less trustworthy
    if not d.get("fetched", True):
        v *= 0.6
    return v


def _tokens(text):
    return set(re.findall(r"[a-z]{4,}", (text or "").lower()))


def _similarity(a, b):
    ta, tb = _tokens(a["main_point"]), _tokens(b["main_point"])
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / len(ta | tb)


def select_diverse(docs, k=8):
    pool = [d for d in docs
            if d["relevance"] >= MIN_RELEVANCE and d["evidence_quality"] >= QUALITY_FLOOR]
    chosen = []
    while pool and len(chosen) < k:
        stances = {d["stance"] for d in chosen}
        types = {d["source_type"] for d in chosen}
        domains = {d["domain"] for d in chosen}

        def score(d):
            s = base_value(d)
            if d["stance"] in BALANCED_STANCES and d["stance"] not in stances:
                s += STANCE_BONUS
            if d["source_type"] not in types:
                s += TYPE_BONUS
            if d["domain"] in domains:
                s -= DOMAIN_REPEAT_PENALTY
            if chosen:
                s -= REDUNDANCY_PENALTY * max(_similarity(d, c) for c in chosen)
            return s

        best = max(pool, key=score)
        chosen.append(best)
        pool.remove(best)
    return chosen


def excluded_summary(docs, chosen):
    """What got left out and why, so the report can be upfront about it."""
    chosen_urls = {d["url"] for d in chosen}
    out = {"off_topic": 0, "below_quality_floor": {}, "not_selected": 0}
    for d in docs:
        if d["url"] in chosen_urls:
            continue
        if d["relevance"] < MIN_RELEVANCE:
            out["off_topic"] += 1
        elif d["evidence_quality"] < QUALITY_FLOOR:
            out["below_quality_floor"][d["stance"]] = out["below_quality_floor"].get(d["stance"], 0) + 1
        else:
            out["not_selected"] += 1
    return out


def relevance_only(docs, k=8):
    """Baseline: top search results in rank order, no filtering."""
    return sorted(docs, key=lambda d: d["search_rank"])[:k]
