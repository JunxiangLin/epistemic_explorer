"""Run every claim in claims.json through the explorer and both baselines.

    python -m eval.run_eval              # all claims
    python -m eval.run_eval --limit 3    # first few, for a quick check

Each claim's full run is saved under runs/. LLM calls are cached, so
re-running after a crash picks up where it left off.
"""

import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from explorer import explore

HERE = Path(__file__).resolve().parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int)
    ap.add_argument("--parallel", type=int, default=2)
    args = ap.parse_args()

    claims = json.loads((HERE / "claims.json").read_text(encoding="utf-8"))[:args.limit]

    def run(item):
        claim = item["claim"]
        try:
            r = explore(claim, with_baselines=True,
                        progress=lambda m: print(f"[{claim[:40]}] {m}", flush=True))
            return claim, r["saved_to"]
        except Exception as e:
            print(f"[{claim[:40]}] FAILED: {e}", flush=True)
            return claim, None

    with ThreadPoolExecutor(args.parallel) as pool:
        done = list(pool.map(run, claims))

    failed = [c for c, path in done if not path]
    print(f"\n{len(done) - len(failed)}/{len(done)} claims finished")
    for c in failed:
        print("  failed:", c)


if __name__ == "__main__":
    main()
