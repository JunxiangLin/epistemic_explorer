"""Scoring each candidate document: relevance, stance, and evidence quality."""

from concurrent.futures import ThreadPoolExecutor

from .llm import ask

SYSTEM = (
    "You assess documents as evidence for or against a claim. You judge the "
    "evidence a document actually offers, not how confident or official it "
    "sounds. Be strict and consistent across documents."
)

QUALITY_RUBRIC = """Evidence quality (1-5), judged on what the document itself provides:
5 = systematic review / meta-analysis, or a large well-designed study, with methods shown
4 = solid primary research or an institutional report that clearly cites its data
3 = careful secondary reporting that names and links its sources (good journalism, explainers)
2 = opinion or commentary with some references, or a single small/low-quality study
1 = assertion, anecdote, marketing, or no visible basis at all"""

SCHEMA = {
    "type": "object",
    "properties": {
        "assessments": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "integer"},
                    "relevance": {"type": "integer", "minimum": 0, "maximum": 3},
                    "stance": {"type": "string",
                               "enum": ["supports", "opposes", "mixed", "neutral"]},
                    "evidence_quality": {"type": "integer", "minimum": 1, "maximum": 5},
                    "source_type": {"type": "string", "enum": [
                        "peer_reviewed", "government_or_ngo", "news",
                        "fact_check", "advocacy", "industry", "blog_or_opinion",
                        "reference", "other"]},
                    "evidence_basis": {"type": "string"},
                    "main_point": {"type": "string"},
                    "concerns": {"type": "string"},
                },
                "required": ["id", "relevance", "stance", "evidence_quality",
                             "source_type", "evidence_basis", "main_point", "concerns"],
            },
        }
    },
    "required": ["assessments"],
}


def _doc_block(i, d):
    body = d.get("text") or f"(full text unavailable; search snippet only) {d['snippet']}"
    return f"--- DOCUMENT {i} ---\nTitle: {d['title']}\nURL: {d['url']}\n\n{body}\n"


def assess_batch(claim, batch):
    """batch is a list of (id, doc) pairs."""
    docs_text = "\n".join(_doc_block(i, d) for i, d in batch)
    prompt = f"""CLAIM: {claim}

For each document below, give:
- relevance (0-3): 0 off-topic, 1 tangential, 2 relevant, 3 directly addresses the claim
- stance toward the claim: supports / opposes / mixed / neutral (background only)
- evidence_quality (1-5) using the rubric below
- source_type
- evidence_basis: what the document's position rests on (e.g. "RCT, n=120", "cites CDC data", "author's experience")
- main_point: one sentence, in your own words
- concerns: conflicts of interest, weak methods, overreach, or "none"

{QUALITY_RUBRIC}

If only a snippet is available, be conservative about quality.

{docs_text}"""
    out = ask(prompt, schema=SCHEMA, model="sonnet", system=SYSTEM)
    return out["assessments"]


def assess_all(claim, docs, batch_size=5, workers=4):
    indexed = list(enumerate(docs))
    batches = [indexed[i:i + batch_size] for i in range(0, len(indexed), batch_size)]

    def run(batch):
        try:
            return assess_batch(claim, batch)
        except Exception as e:
            print(f"  assessment batch failed: {e}")
            return []

    with ThreadPoolExecutor(workers) as pool:
        results = [a for chunk in pool.map(run, batches) for a in chunk]

    by_id = {a["id"]: a for a in results}
    for i, d in indexed:
        a = by_id.get(i)
        if a:
            d.update({k: v for k, v in a.items() if k != "id"})
        else:
            d.update(relevance=0, stance="neutral", evidence_quality=1,
                     source_type="other", evidence_basis="", main_point="",
                     concerns="not assessed")
    return docs
