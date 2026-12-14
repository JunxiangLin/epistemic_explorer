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
  │                    Quality-1 sources never make it in, so "balance" can't
  │                    put an anecdote level with a meta-analysis.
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
.venv\Scripts\python -m eval.summarize    # metrics + blind judge -> eval/results/
```

`eval/claims.json` mixes genuinely contested claims, settled ones that are still publicly disputed (to test for false balance), and claims where the honest answer is "we don't know yet".

`summarize` reports:
- **evidence set metrics**: mean evidence quality, share of strong and weak sources, how many sides are represented, stance entropy, and outlet and source-type diversity
- **report structure**: counts of points for and against, disagreements, and open questions
- **blind judge**: the three reports, shuffled and judged twice in different orders, scored 1-5 on proportioned belief, charitable treatment of opposing views, diagnosing disagreement, source transparency, open questions, and overall usefulness

### Known limitations

- The same assessor labels quality and stance for both systems. That assessor also drives the explorer's selection, so the evidence-set metrics are partly circular.
- The judge is the same model family that wrote the reports.
- Web search results change over time. The cached runs in `runs/` are the record of what was actually retrieved.
- Paywalled pages and PDFs can't be read, so those are judged from their search snippet and weighted down.

## Layout

```
explorer/   llm.py (CLI wrapper), retrieve.py, assess.py, selection.py,
            synthesize.py, report.py, pipeline.py
app.py      Flask UI       templates/index.html
cli.py      command line
eval/       claims.json, run_eval.py, judge.py, summarize.py, results/
runs/       saved runs, one JSON per claim
```
