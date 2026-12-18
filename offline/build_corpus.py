"""Pick a sample of FEVER claims and pull the Wikipedia pages they could need.

    python -m offline.build_corpus --n 100

Inputs (download into data/fever/ first, see README):
    paper_dev.jsonl   FEVER dev claims with human labels and evidence
    wiki-pages.zip    the June 2017 Wikipedia dump FEVER was built on

Searching all 5.4 million pages for every claim would be slow in plain
Python, so this does what most FEVER systems do first: keep pages whose
title appears in a claim. "Soul Food" in a claim brings in "Soul Food",
"Soul Food (film)", "Soul Food (TV series)" and so on. Every sentence of
every kept page goes into one shared corpus, so BM25 still has to pick the
right sentences out of thousands of distractors from all the other claims.

Writes data/fever/sample.json and data/fever/corpus.jsonl.
"""

import argparse
import json
import random
import re
import zipfile
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data" / "fever"

STOP = set("""a an the of in on at to for from by with and or is was are were be
been it its as that this he she they his her their which who also not no""".split())

BRACKETS = {"-LRB-": "(", "-RRB-": ")", "-LSB-": "[", "-RSB-": "]", "-COLON-": ":"}


def clean_title(page_id):
    t = page_id.replace("_", " ")
    for k, v in BRACKETS.items():
        t = t.replace(k, v)
    return t


def base_title(page_id):
    """'Soul_Food_-LRB-film-RRB-' -> 'soul food'"""
    return re.sub(r"\s*\(.*\)$", "", clean_title(page_id)).strip().lower()


def clean_sentence(s):
    for k, v in BRACKETS.items():
        s = s.replace(k, v)
    return s.replace("``", '"').replace("''", '"').strip()


def claim_ngrams(claim, max_n=8):
    words = re.findall(r"[\w'.-]+", claim.lower())
    grams = set()
    for n in range(1, max_n + 1):
        for i in range(len(words) - n + 1):
            g = " ".join(words[i:i + n]).strip(".")
            # single stopwords or tiny tokens would match half of Wikipedia
            if len(g) >= 3 and g not in STOP:
                grams.add(g)
    return grams


def sample_claims(n, seed=1300):
    rows = [json.loads(line) for line in open(DATA / "paper_dev.jsonl", encoding="utf-8")]
    by_label = {}
    for r in rows:
        by_label.setdefault(r["label"], []).append(r)
    rng = random.Random(seed)
    # 40/40/20 split: the evidence metrics only apply to verifiable claims,
    # but NOT ENOUGH INFO claims test whether a system admits it can't tell
    quota = {"SUPPORTS": int(n * 0.4), "REFUTES": int(n * 0.4)}
    quota["NOT ENOUGH INFO"] = n - sum(quota.values())
    out = []
    for label, k in quota.items():
        out += rng.sample(by_label[label], k)
    rng.shuffle(out)
    for r in out:
        r["gold_sets"] = [
            [[e[2], e[3]] for e in group]
            for group in r["evidence"] if all(e[2] is not None for e in group)
        ]
    return out


ID_RE = re.compile(r'^\{"id": "((?:[^"\\]|\\.)*)"')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=100)
    args = ap.parse_args()

    claims = sample_claims(args.n)
    wanted = set()
    for c in claims:
        wanted |= claim_ngrams(c["claim"])
    # make sure the pages holding the gold evidence can be found at all, if
    # their title is in the claim. This doesn't add pages, it just reports.
    gold_pages = {p for c in claims for g in c["gold_sets"] for p, _ in g}

    kept, n_sent = 0, 0
    found_gold = set()
    with zipfile.ZipFile(DATA / "wiki-pages.zip") as z, \
            open(DATA / "corpus.jsonl", "w", encoding="utf-8") as out:
        files = sorted(n for n in z.namelist() if n.endswith(".jsonl") and "MACOSX" not in n)
        for name in files:
            with z.open(name) as f:
                for raw in f:
                    line = raw.decode("utf-8")
                    m = ID_RE.match(line)
                    if not m:
                        continue
                    page_id = json.loads(f'"{m.group(1)}"')
                    if not page_id or base_title(page_id) not in wanted:
                        continue
                    page = json.loads(line)
                    title = clean_title(page_id)
                    for row in page["lines"].split("\n"):
                        parts = row.split("\t")
                        if len(parts) < 2 or not parts[0].isdigit() or not parts[1].strip():
                            continue
                        out.write(json.dumps({"page": page_id, "title": title,
                                              "idx": int(parts[0]),
                                              "text": clean_sentence(parts[1])}) + "\n")
                        n_sent += 1
                    kept += 1
                    if page_id in gold_pages:
                        found_gold.add(page_id)
            print(f"  {name}: {kept} pages kept so far", flush=True)

    (DATA / "sample.json").write_text(json.dumps(claims, indent=1), encoding="utf-8")
    print(f"{len(claims)} claims, {kept} pages, {n_sent} sentences")
    print(f"gold evidence pages reachable by title match: {len(found_gold)}/{len(gold_pages)}")


if __name__ == "__main__":
    main()
