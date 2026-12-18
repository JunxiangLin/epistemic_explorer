"""Finding candidate documents for a claim.

The explorer doesn't just search the claim as written. It first plans a set
of queries aimed at different angles (support, criticism, expert reviews,
primary research, fact-checks), so the candidate pool isn't only whatever
ranks highest for one phrasing.
"""

import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlparse

import requests
import trafilatura

from .llm import ask

QUERY_SCHEMA = {
    "type": "object",
    "properties": {
        "queries": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "query": {"type": "string"},
                    "angle": {"type": "string"},
                },
                "required": ["query", "angle"],
            },
        }
    },
    "required": ["queries"],
}

SEARCH_SCHEMA = {
    "type": "object",
    "properties": {
        "results": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "url": {"type": "string"},
                    "snippet": {"type": "string"},
                },
                "required": ["title", "url", "snippet"],
            },
        }
    },
    "required": ["results"],
}


def plan_queries(claim, n=6):
    prompt = f"""I want to investigate this claim from every serious angle, not just confirm or debunk it:

CLAIM: {claim}

Write {n} web search queries. Together they should surface:
- the strongest evidence FOR the claim
- the strongest evidence AGAINST it
- systematic reviews, meta-analyses, or expert/institutional assessments
- primary research or data
- critiques of the methods behind the popular evidence
- fact-checks or explainers that map out the debate

Phrase queries the way a researcher would type them. Don't make every
query a restatement of the claim. Label each with the angle it covers."""
    out = ask(prompt, schema=QUERY_SCHEMA, model="sonnet")
    return out["queries"][:n]


def web_search(query, max_results=8):
    prompt = f"""Run a web search for: {query}

Return up to {max_results} results exactly as found: title, the real URL,
and a short snippet of what the page says. Do not invent or guess URLs.
Skip results that are just search pages, login walls, or video links."""
    out = ask(prompt, schema=SEARCH_SCHEMA, model="haiku", tools=["WebSearch"])
    return out["results"][:max_results]


def normalize_url(url):
    p = urlparse(url.strip())
    host = p.netloc.lower().removeprefix("www.")
    return f"{host}{p.path.rstrip('/')}"


_TWO_PART_SUFFIXES = {"co.uk", "ac.uk", "gov.uk", "org.uk", "com.au", "edu.au", "gov.au", "co.jp"}


def domain_of(url):
    """Registered domain, so pmc.ncbi.nlm.nih.gov and ncbi.nlm.nih.gov count as one outlet."""
    host = urlparse(url).netloc.lower().removeprefix("www.").split(":")[0]
    parts = host.split(".")
    n = 3 if ".".join(parts[-2:]) in _TWO_PART_SUFFIXES else 2
    return ".".join(parts[-n:])


def gather_candidates(queries, workers=4):
    """Search every query and merge the results, dropping duplicate URLs."""
    with ThreadPoolExecutor(workers) as pool:
        per_query = list(pool.map(lambda q: _safe_search(q["query"]), queries))

    seen, docs = set(), []
    for q, results in zip(queries, per_query):
        for rank, r in enumerate(results):
            key = normalize_url(r["url"])
            if not r["url"].startswith("http") or key in seen:
                continue
            seen.add(key)
            docs.append({
                **r,
                "domain": domain_of(r["url"]),
                "found_by": q["query"],
                "angle": q.get("angle", ""),
                "search_rank": rank,
            })
    return docs


def _safe_search(query):
    try:
        return web_search(query)
    except Exception as e:  # one bad search shouldn't sink the whole run
        print(f"  search failed for {query!r}: {e}")
        return []


HEADERS = {"User-Agent": "Mozilla/5.0 (epistemic-explorer research tool)"}


PAGE_CACHE = Path(__file__).resolve().parent.parent / ".cache" / "pages"


def fetch_page(url, max_chars=6000):
    """Pull the main article text and the page's real title.

    Returns ("", None) if the page can't be read (paywall, PDF, blocked).
    Successful reads are cached so later steps (like the citation check)
    see the same text the report was written from.
    """
    cached = PAGE_CACHE / (hashlib.sha256(url.encode()).hexdigest()[:24] + ".json")
    if cached.exists():
        hit = json.loads(cached.read_text(encoding="utf-8"))
        return hit["text"], hit["title"]
    text, title = _fetch_page(url, max_chars)
    if text:
        PAGE_CACHE.mkdir(parents=True, exist_ok=True)
        cached.write_text(json.dumps({"url": url, "text": text, "title": title}), encoding="utf-8")
    return text, title


def _fetch_page(url, max_chars):
    try:
        resp = requests.get(url, headers=HEADERS, timeout=15)
        if resp.status_code != 200 or "html" not in resp.headers.get("content-type", ""):
            return "", None
        text = trafilatura.extract(resp.text, include_comments=False) or ""
        meta = trafilatura.extract_metadata(resp.text)
        title = meta.title if meta and meta.title else None
        return text[:max_chars], title
    except Exception:
        return "", None


def attach_text(docs, workers=8):
    with ThreadPoolExecutor(workers) as pool:
        pages = list(pool.map(lambda d: fetch_page(d["url"]), docs))
    for d, (text, title) in zip(docs, pages):
        d["text"] = text
        d["fetched"] = bool(text)
        # search result titles are sometimes junk like "Skip to navigation"
        if title and len(title) > 8:
            d["title"] = title
    return docs
