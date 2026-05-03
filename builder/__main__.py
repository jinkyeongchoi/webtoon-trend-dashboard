"""CLI: python -m builder --week 2026-W18 --data-dir data --out docs"""

from __future__ import annotations

import argparse
from pathlib import Path

from builder.build import build


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--week", required=True, help="ISO week label, e.g. 2026-W18")
    parser.add_argument("--data-dir", default="data")
    parser.add_argument("--out", default="docs")
    args = parser.parse_args()

    index = build(Path(args.data_dir), Path(args.out), args.week)
    print(f"Built: {index}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
