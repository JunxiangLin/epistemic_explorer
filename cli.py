"""Explore a claim from the command line.

    python cli.py "Social media causes depression in teenagers"
    python cli.py "..." --baselines --out report.md
"""

import argparse
from pathlib import Path

from explorer import explore
from explorer.report import to_markdown


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("claim")
    ap.add_argument("-k", type=int, default=8, help="number of sources to keep")
    ap.add_argument("--baselines", action="store_true")
    ap.add_argument("--out", help="write the markdown report here")
    args = ap.parse_args()

    result = explore(args.claim, k=args.k, with_baselines=args.baselines,
                     progress=lambda m: print(f"> {m}", flush=True))
    md = to_markdown(args.claim, result["report"], result["selected"], result["strong_evidence"])
    if args.out:
        Path(args.out).write_text(md, encoding="utf-8")
        print(f"wrote {args.out}")
    else:
        print("\n" + md)


if __name__ == "__main__":
    main()
