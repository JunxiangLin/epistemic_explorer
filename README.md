# Claim Explorer

Give it a claim, and it builds an epistemic map of the claim instead of an answer. The map covers the strongest evidence on each side, how far each source can be trusted, where informed sources disagree and why, and what's still unresolved.

Final project for PHIL 1300, Knowledge in a Digital World (Fall 2026).

## The idea

Search engines rank by relevance, and chatbots generate one fluent answer. Neither is built to show you the *shape* of the evidence. This tool tests whether retrieval that deliberately aims for diversity and evidence quality produces a more epistemically useful picture of a claim than:

1. **relevance-only retrieval**: the top search results for the claim as typed, and
2. **no retrieval**: a language model answering from its own knowledge.

## How it works

```
claim
  └─ plan queries ──── 6 searches aimed at different angles (support, criticism,
  │                    reviews, primary data, methods critiques, fact-checks),
  │                    plus the claim as typed
  └─ search ────────── Claude web search, ~50 candidate documents
  └─ read ──────────── fetch and extract each page's main text
  └─ assess ────────── per document: relevance, stance, evidence quality (1-5
  │                    rubric), source type, what the evidence rests on
  └─ select ────────── greedy pick of 8: quality x relevance, plus bonuses for a
  │                    new stance / source type / outlet, minus redundancy.
  │                    Quality-1 sources never make it in, and the missing-
  │                    stance bonus needs quality 3+, so "balance" can't put
  │                    an anecdote level with a meta-analysis.
  └─ synthesize ────── structured report: for/against, reliability notes,
                       typed disagreements (empirical, methodological,
                       definitional, values), open questions, limits
```

The LLM is the locally installed Claude Code CLI in headless mode (`claude -p`), so it runs on whatever account `claude` is logged into, and no API key is needed. Every call is cached under `.cache/`.

## Running it

```
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
claude auth login            # if the CLI isn't signed in already

.venv\Scripts\python app.py  # web UI at http://localhost:5000
.venv\Scripts\python cli.py "Remote work makes employees less productive"
```

One claim takes about 2-4 minutes.

## Evaluation

```
.venv\Scripts\python -m eval.run_eval     # 14 claims x 3 systems, saved to runs/
.venv\Scripts\python -m eval.summarize    # metrics, blind judge, citation check -> eval/results/
.venv\Scripts\python -m eval.reselect     # redo selection on saved runs after changing selection.py
```

`eval/claims.json` mixes genuinely contested claims, settled ones that are still publicly disputed (to test for false balance), and claims where the honest answer is "we don't know yet".

`summarize` reports:
- **evidence set metrics**: mean evidence quality, share of strong and weak sources, how many sides are represented, stance entropy, and outlet and source-type diversity
- **proportionality**: how far the set's for/against split is from the split among the strong (quality 4+) sources found, and how many sides are held up only by weak sources. This is the false-balance check (Boykoff & Boykoff 2004).
- **report structure**: counts of points for and against, disagreements, and open questions
- **blind judge**: the three reports, shuffled and judged twice in different orders, scored 1-5 on proportioned belief, charitable treatment of opposing views, diagnosing disagreement, source transparency, open questions, and overall usefulness. It also reports how much the scores move when only the order changes (Zheng et al. 2023).
- **citation check**: every cited point is checked against the text of the sources it cites, giving citation recall and precision in the style of Liu, Zhang & Liang (2023)
- **before/after the stance-bonus gate**: for claims where gating the bonus changed the evidence set, the old and new sets and verdicts side by side

`eval/METHODOLOGY.md` goes through each measure, the paper it comes from, and where this project's version differs. To hand-check the citation checker, run `python -m eval.spot_check make`, fill in the `human_support` column of `eval/results/spot_check.csv`, then run `python -m eval.spot_check score`.

### Known limitations

- The same assessor labels quality and stance for both systems. That assessor also drives the explorer's selection, so the evidence-set metrics are partly circular.
- The judge is the same model family that wrote the reports, and models tend to prefer their own writing (Panickssery et al. 2024). The citation check is also done by that model, though it at least looks at the source text.
- Web search results change over time. The cached runs in `runs/` are the record of what was actually retrieved.
- Paywalled pages and PDFs can't be read, so those are judged from their search snippet and weighted down.

## Offline experiment (FEVER, no web search)

The web experiment relies on Claude for searching, judging quality, and judging the result. The offline experiment removes all of that from retrieval and scoring:

- **Corpus**: the June 2017 Wikipedia dump that FEVER (Thorne et al. 2018) was built on. Pages whose title appears in one of the sampled claims are kept, and every sentence goes into one shared index.
- **Retrieval**: BM25 keyword search pulls 40 candidate sentences per claim.
- **Selection** (5 sentences each): `top_k` (plain relevance ranking), `mmr` (Carbonell & Goldstein, no LLM), and `stance_aware` (MMR plus a bonus for a missing supporting/refuting stance, with stance labeled by Claude).
- **Scoring**: FEVER's human labels. Evidence recall (is a full human-marked evidence set among the 5?), label accuracy, and FEVER score.
- **LLM behavior**: a closed-book verdict from memory alone, how often the model gets the label right when the gold evidence wasn't in its 5 sentences, how often it admits NOT ENOUGH INFO, whether it cites the right sentence, and confidence when right vs. wrong.

```
# download into data/fever/ (about 1.7 GB):
#   https://fever.ai/download/fever/paper_dev.jsonl
#   https://fever.ai/download/fever/wiki-pages.zip
.venv\Scripts\python -m offline.build_corpus --n 100
.venv\Scripts\python -m offline.run              # -> offline/results/
```

## Layout

```
explorer/   llm.py (CLI wrapper), retrieve.py, assess.py, selection.py,
            synthesize.py, report.py, pipeline.py
app.py      Flask UI       templates/index.html
cli.py      command line
eval/       claims.json, run_eval.py, judge.py, verify.py, reselect.py,
            spot_check.py, summarize.py, METHODOLOGY.md, results/
offline/    build_corpus.py, bm25.py, select.py, run.py, results/  (FEVER)
runs/       saved runs, one JSON per claim
```
