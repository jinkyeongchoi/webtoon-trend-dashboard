"""CLI: python -m crawlers --platform tapas --type webcomic --data-dir data"""

from __future__ import annotations

import argparse
import asyncio
from pathlib import Path

from crawlers._types import ContentType
from crawlers._utils import playwright_session
from crawlers.tapas import TapasCrawler

_PLATFORMS = {
    "tapas": TapasCrawler,
}


async def _run(platform: str, content_type: ContentType, data_dir: Path) -> int:
    crawler_cls = _PLATFORMS[platform]
    async with playwright_session() as ctx:
        crawler = crawler_cls(ctx, content_type, prev_data_root=data_dir)
        result = await crawler.crawl()
    out_dir = crawler.write_json(result, data_dir)
    status = "OK" if result.meta.success else "FAIL"
    print(f"[{status}] {platform}/{content_type.value} -> {out_dir}")
    if result.meta.errors:
        for e in result.meta.errors:
            print(f"  ! {e}")
    return 0 if result.meta.success else 1


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--platform", required=True, choices=sorted(_PLATFORMS))
    parser.add_argument(
        "--type",
        dest="content_type",
        required=True,
        choices=[t.value for t in ContentType],
    )
    parser.add_argument("--data-dir", default="data")
    args = parser.parse_args()

    return asyncio.run(
        _run(args.platform, ContentType(args.content_type), Path(args.data_dir))
    )


if __name__ == "__main__":
    raise SystemExit(main())
