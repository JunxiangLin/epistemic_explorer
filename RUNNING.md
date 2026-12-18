# Running Epistemic Explorer

Setup, commands, and file layout. For what the project is and what it found, see [README.md](README.md).

## Setup

Needs Python 3.11+ and the Claude Code CLI. The app calls `claude -p` in headless mode, so it runs on whatever account `claude` is logged into. No API key is needed.

```
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
claude auth login            # if the CLI isn't signed in already
```

Every LLM call is cached under `.cache/`, so re-running a claim you've already run costs nothing.

## Using it

```
.venv\Scripts\python app.py  # web UI at http://localhost:5000
.venv\Scripts\python cli.py "Remote work makes employees less productive"
```

One new claim takes about 2-4 minutes. Each run is saved as JSON in `runs/`, and the web UI can export a report as Markdown.

## Web evaluation

```
.venv\Scripts\python -m eval.run_eval     # 14 claims x 3 systems, saved to runs/
.venv\Scripts\python -m eval.summarize    # metrics, blind judge, citation check -> eval/results/
.venv\Scripts\python -m eval.reselect     # redo selection on saved runs after changing selection.py
.venv\Scripts\python -m eval.resynthesize # rewrite the explorer's reports on saved runs (same sources)
```

`eval/claims.json` holds the claims. `eval/METHODOLOGY.md` explains each measure and the paper it comes from.

To hand-check the citation checker:

```
.venv\Scripts\python -m eval.spot_check make     # writes eval/results/spot_check.csv
# fill in the human_support column (full / partial / none)
.venv\Scripts\python -m eval.spot_check score
```

## Offline FEVER experiment

Download these two files into `data/fever/` (about 1.7 GB total):

- https://fever.ai/download/fever/paper_dev.jsonl
- https://fever.ai/download/fever/wiki-pages.zip

Then:

```
.venv\Scripts\python -m offline.build_corpus --n 100
.venv\Scripts\python -m offline.run              # -> offline/results/
```

## Layout

```
explorer/   llm.py (CLI wrapper), retrieve.py, assess.py, selection.py, evidence.py,
            synthesize.py, report.py, pipeline.py
app.py      Flask UI       templates/index.html
cli.py      command line
eval/       claims.json, run_eval.py, judge.py, verify.py, reselect.py, resynthesize.py,
            spot_check.py, summarize.py, METHODOLOGY.md, results/
offline/    build_corpus.py, bm25.py, select.py, run.py, results/  (FEVER)
runs/       saved runs, one JSON per claim
```
