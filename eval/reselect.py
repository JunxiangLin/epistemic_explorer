"""Re-run source selection on the saved runs after a change to selection.py.

    python -m eval.reselect

Search and assessment results are already stored in each run, so this
only redoes the cheap part: picking the 8 sources, and rewriting the
report for any claim whose set actually changed. The earlier set and
report are kept under "explorer_ungated" so the paper can compare the two.
"""

import json

from explorer.pipeline import RUNS_DIR
from explorer.retrieve import attach_text
from explorer.selection import excluded_summary, select_diverse
from explorer.synthesize import synthesize


def main():
    for f in sorted(RUNS_DIR.glob("*.json")):
        run = json.loads(f.read_text(encoding="utf-8"))
        new = select_diverse(run["candidates"])
        old_urls = {d["url"] for d in run["selected"]}
        if {d["url"] for d in new} == old_urls:
            continue

        print(f"changed: {run['claim']}")
        if "explorer_ungated" not in run:
            run["explorer_ungated"] = {"selected": run["selected"], "report": run["report"]}

        # The saved runs don't keep page text, so read the chosen pages again
        new = [dict(d) for d in new]
        attach_text(new)
        excluded = excluded_summary(run["candidates"], new)
        run["report"] = synthesize(run["claim"], new, excluded)
        run["selected"] = [{k: v for k, v in d.items() if k != "text"} for d in new]
        run["excluded"] = excluded
        f.write_text(json.dumps(run, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
