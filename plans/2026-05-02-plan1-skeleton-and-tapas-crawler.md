# Plan 1: 프로젝트 골격 + 타파스 파일럿 크롤러

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Python 프로젝트 골격을 세우고, 타파스(tapas.io) 한 곳에서 신작·인기·프로모션 JSON을 생성하는 end-to-end 크롤러를 작동시킨다. 다른 4개 플랫폼은 이후 Plan 3에서 같은 패턴으로 확장.

**Architecture:**
- Python 3.12 + uv (패키지 관리). Playwright(Chromium)로 SPA HTML 가져오기, BeautifulSoup으로 파싱.
- `crawlers/` 패키지: `_types.py`(Pydantic 스키마), `_base.py`(추상 인터페이스), `_utils.py`(공통 유틸), `tapas.py`(첫 구현체).
- 파서(HTML → 데이터)는 fixtures 기반 단위 테스트, 전체 흐름은 라이브 실행으로 검증.

**Tech Stack:**
- Python 3.12, uv (패키지 관리자)
- Playwright (Chromium 헤드리스 브라우저)
- BeautifulSoup4 (HTML 파싱)
- Pydantic v2 (스키마 검증)
- pytest + pytest-asyncio (테스트)
- ruff (린트 + 포맷)

---

## File Structure

| 파일 | 책임 |
|------|------|
| `pyproject.toml` | 의존성, 도구 설정 (ruff, pytest) |
| `crawlers/__init__.py` | 패키지 마커 |
| `crawlers/_types.py` | Pydantic 모델 (NewRelease, TopRankingItem, PromotionItem, MetaInfo, CrawlResult) |
| `crawlers/_base.py` | `BasePlatformCrawler` 추상 클래스 (인터페이스 정의) |
| `crawlers/_utils.py` | ISO 주차 계산, Playwright 세션 매니저, rate limit |
| `crawlers/tapas.py` | 타파스 구현 (fetch + parse + write JSON) |
| `tests/conftest.py` | pytest 공용 픽스처 |
| `tests/crawlers/test_types.py` | 스키마 검증 테스트 |
| `tests/crawlers/test_utils.py` | 유틸 함수 테스트 |
| `tests/crawlers/fixtures/tapas/*.html` | 타파스 응답 HTML 샘플 (테스트용) |
| `tests/crawlers/test_tapas_parsers.py` | 타파스 파서 단위 테스트 (HTML → data) |
| `Makefile` | 자주 쓰는 명령 단축 (선택) |

---

## Task 1: 프로젝트 의존성 설정 (pyproject.toml)

**Files:**
- Create: `/Users/watcha/Projects/2nd/pyproject.toml`

- [ ] **Step 1: uv 설치 확인**

Run: `which uv || curl -LsSf https://astral.sh/uv/install.sh | sh`
Expected: `/Users/watcha/.local/bin/uv` 또는 유사 경로 출력

- [ ] **Step 2: pyproject.toml 작성**

Create `/Users/watcha/Projects/2nd/pyproject.toml`:

```toml
[project]
name = "webtoon-trend-dashboard"
version = "0.1.0"
description = "Weekly webtoon/web novel trend dashboard for content promotion MD"
requires-python = ">=3.12"
dependencies = [
    "playwright>=1.48",
    "beautifulsoup4>=4.12",
    "lxml>=5.3",
    "pydantic>=2.9",
    "httpx>=0.27",
    "python-dateutil>=2.9",
]

[dependency-groups]
dev = [
    "pytest>=8.3",
    "pytest-asyncio>=0.24",
    "ruff>=0.7",
]

[tool.ruff]
line-length = 100
target-version = "py312"

[tool.ruff.lint]
select = ["E", "F", "W", "I", "N", "UP", "B", "A", "C4", "SIM"]
ignore = ["E501"]  # 라인 길이는 line-length 설정 따름

[tool.ruff.lint.per-file-ignores]
"tests/**" = ["N802"]  # 테스트 함수 스네이크케이스 허용

[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]
```

- [ ] **Step 3: 의존성 설치 + lockfile 생성**

Run: `uv sync && uv run playwright install chromium`
Expected: 의존성 설치 완료, Chromium 다운로드. `uv.lock` 생성됨

- [ ] **Step 4: 설치 검증**

Run: `uv run python -c "import playwright, bs4, pydantic; print('OK')"`
Expected: `OK` 출력

- [ ] **Step 5: 커밋**

```bash
git add pyproject.toml uv.lock
git commit -m "chore: initialize Python project with uv"
```

---

## Task 2: Pydantic 스키마 정의

**Files:**
- Create: `/Users/watcha/Projects/2nd/crawlers/__init__.py`
- Create: `/Users/watcha/Projects/2nd/crawlers/_types.py`
- Create: `/Users/watcha/Projects/2nd/tests/__init__.py`
- Create: `/Users/watcha/Projects/2nd/tests/crawlers/__init__.py`
- Create: `/Users/watcha/Projects/2nd/tests/crawlers/test_types.py`

- [ ] **Step 1: 빈 패키지 마커 생성**

```bash
touch crawlers/__init__.py tests/__init__.py tests/crawlers/__init__.py
```

- [ ] **Step 2: Failing test 작성**

Create `/Users/watcha/Projects/2nd/tests/crawlers/test_types.py`:

```python
from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from crawlers._types import (
    ContentType,
    CrawlResult,
    MetaInfo,
    NewRelease,
    PromotionItem,
    PromotionType,
    TopRankingItem,
)


def test_new_release_minimal():
    item = NewRelease(
        title_ko=None,
        title_en="Bloom of Time",
        author=None,
        genres=["romance"],
        url="https://tapas.io/series/bloom",
        thumbnail_url="https://...",
        published_at=datetime(2026, 4, 29, tzinfo=timezone.utc),
    )
    assert item.title_en == "Bloom of Time"
    assert item.title_ko is None


def test_new_release_requires_at_least_one_title():
    with pytest.raises(ValidationError):
        NewRelease(
            title_ko=None,
            title_en=None,
            author=None,
            genres=[],
            url="https://...",
            thumbnail_url="https://...",
            published_at=datetime.now(timezone.utc),
        )


def test_top_ranking_item_with_prev_rank():
    item = TopRankingItem(
        rank=1,
        prev_rank=4,
        title_ko=None,
        title_en="Bloom",
        author=None,
        genres=[],
        url="https://...",
        thumbnail_url="https://...",
    )
    assert item.rank_change == 3  # prev_rank - rank


def test_top_ranking_item_new_entry():
    item = TopRankingItem(
        rank=3,
        prev_rank=None,
        title_ko=None,
        title_en="New Series",
        author=None,
        genres=[],
        url="https://...",
        thumbnail_url="https://...",
    )
    assert item.is_new is True


def test_promotion_type_enum():
    assert PromotionType.DISCOUNT.value == "discount"
    assert PromotionType.FREE.value == "free"


def test_content_type_enum():
    assert ContentType.WEBCOMIC.value == "webcomic"
    assert ContentType.WEBNOVEL.value == "webnovel"


def test_meta_info_default_success_true():
    meta = MetaInfo(
        week="2026-W18",
        platform="tapas",
        content_type=ContentType.WEBCOMIC,
        crawled_at=datetime.now(timezone.utc),
        item_counts={"new_releases": 5, "top_rankings": 10, "promotions": 2},
    )
    assert meta.success is True
    assert meta.errors == []


def test_crawl_result_aggregates_all_sections():
    now = datetime.now(timezone.utc)
    result = CrawlResult(
        meta=MetaInfo(
            week="2026-W18",
            platform="tapas",
            content_type=ContentType.WEBCOMIC,
            crawled_at=now,
            item_counts={"new_releases": 0, "top_rankings": 0, "promotions": 0},
        ),
        new_releases=[],
        top_rankings=[],
        promotions=[],
    )
    assert result.meta.success is True
```

- [ ] **Step 3: Run tests — verify they fail**

Run: `uv run pytest tests/crawlers/test_types.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'crawlers._types'`

- [ ] **Step 4: 스키마 구현**

Create `/Users/watcha/Projects/2nd/crawlers/_types.py`:

```python
"""Pydantic schemas for crawler outputs."""

from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field, model_validator


class ContentType(str, Enum):
    WEBCOMIC = "webcomic"
    WEBNOVEL = "webnovel"


class PromotionType(str, Enum):
    DISCOUNT = "discount"
    FREE = "free"
    CASHBACK = "cashback"
    CURATED = "curated"
    SUBSCRIPTION = "subscription"
    OTHER = "other"


class PromotionScope(str, Enum):
    COMIC = "comic"
    NOVEL = "novel"
    ALL = "all"


class _TitleMixin(BaseModel):
    title_ko: str | None
    title_en: str | None

    @model_validator(mode="after")
    def _at_least_one_title(self) -> _TitleMixin:
        if not self.title_ko and not self.title_en:
            raise ValueError("at least one of title_ko or title_en must be provided")
        return self


class NewRelease(_TitleMixin):
    author: str | None
    genres: list[str] = Field(default_factory=list)
    url: str
    thumbnail_url: str
    published_at: datetime


class TopRankingItem(_TitleMixin):
    rank: int = Field(ge=1)
    prev_rank: int | None = None
    author: str | None
    genres: list[str] = Field(default_factory=list)
    url: str
    thumbnail_url: str
    view_count: int | None = None
    rating: float | None = None

    @property
    def rank_change(self) -> int | None:
        """Positive = went up, negative = went down, None = new or unchanged-without-prev."""
        if self.prev_rank is None:
            return None
        return self.prev_rank - self.rank

    @property
    def is_new(self) -> bool:
        return self.prev_rank is None


class PromotionItem(BaseModel):
    title: str
    description: str | None = None
    period_start: datetime | None = None
    period_end: datetime | None = None
    url: str
    banner_url: str | None = None
    scope: PromotionScope = PromotionScope.ALL
    promo_type: PromotionType = PromotionType.OTHER
    included_works_count: int = 0
    included_works_sample: list[str] = Field(default_factory=list)


class MetaInfo(BaseModel):
    week: str  # ISO week, e.g., "2026-W18"
    platform: str  # e.g., "tapas"
    content_type: ContentType
    crawled_at: datetime
    success: bool = True
    errors: list[str] = Field(default_factory=list)
    item_counts: dict[str, int]


class CrawlResult(BaseModel):
    meta: MetaInfo
    new_releases: list[NewRelease]
    top_rankings: list[TopRankingItem]
    promotions: list[PromotionItem]
```

- [ ] **Step 5: Run tests — verify they pass**

Run: `uv run pytest tests/crawlers/test_types.py -v`
Expected: 모든 테스트 PASS

- [ ] **Step 6: 커밋**

```bash
git add crawlers/__init__.py crawlers/_types.py tests/__init__.py tests/crawlers/__init__.py tests/crawlers/test_types.py
git commit -m "feat: add Pydantic schemas for crawler outputs"
```

---

## Task 3: 공통 유틸리티 — ISO 주차 + Playwright 세션

**Files:**
- Create: `/Users/watcha/Projects/2nd/crawlers/_utils.py`
- Create: `/Users/watcha/Projects/2nd/tests/crawlers/test_utils.py`

- [ ] **Step 1: Failing test 작성**

Create `/Users/watcha/Projects/2nd/tests/crawlers/test_utils.py`:

```python
from datetime import date, datetime, timezone

import pytest

from crawlers._utils import (
    iso_week_label,
    previous_iso_week,
    week_date_range,
)


def test_iso_week_label_basic():
    # 2026-05-04 (Mon) is start of W19 — but the just-completed week is W18
    d = date(2026, 5, 4)
    assert iso_week_label(d) == "2026-W19"


def test_iso_week_label_padding():
    # Week 5 should be "W05", not "W5"
    d = date(2026, 2, 2)  # Monday in W6
    assert iso_week_label(d) == "2026-W06"


def test_previous_iso_week():
    assert previous_iso_week("2026-W18") == "2026-W17"
    # Year boundary
    assert previous_iso_week("2026-W01") == "2025-W52"


def test_week_date_range():
    start, end = week_date_range("2026-W18")
    # ISO W18 of 2026 = 2026-04-27 (Mon) ~ 2026-05-03 (Sun)
    assert start == date(2026, 4, 27)
    assert end == date(2026, 5, 3)


def test_week_date_range_invalid_format():
    with pytest.raises(ValueError):
        week_date_range("2026-18")  # missing W
```

- [ ] **Step 2: Run tests — verify they fail**

Run: `uv run pytest tests/crawlers/test_utils.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'crawlers._utils'`

- [ ] **Step 3: 유틸 구현 (날짜 부분 먼저)**

Create `/Users/watcha/Projects/2nd/crawlers/_utils.py`:

```python
"""Crawler shared utilities: ISO week helpers + rate-limited Playwright session."""

from __future__ import annotations

import asyncio
import re
from contextlib import asynccontextmanager
from datetime import date, timedelta
from typing import AsyncIterator

from playwright.async_api import Browser, BrowserContext, Page, async_playwright

_WEEK_RE = re.compile(r"^(\d{4})-W(\d{2})$")
_USER_AGENT = (
    "WebtoonTrendDashboard/1.0 (+personal-research; contact via repo issues)"
)


def iso_week_label(d: date) -> str:
    """Return the ISO week label (e.g., '2026-W18') for the given date."""
    iso_year, iso_week, _ = d.isocalendar()
    return f"{iso_year}-W{iso_week:02d}"


def previous_iso_week(label: str) -> str:
    """Given '2026-W18', return '2026-W17' (handles year boundary)."""
    m = _WEEK_RE.match(label)
    if not m:
        raise ValueError(f"Invalid ISO week label: {label!r}")
    year, week = int(m.group(1)), int(m.group(2))
    monday = date.fromisocalendar(year, week, 1)
    prev = monday - timedelta(days=7)
    return iso_week_label(prev)


def week_date_range(label: str) -> tuple[date, date]:
    """Given '2026-W18', return (Monday, Sunday) of that week."""
    m = _WEEK_RE.match(label)
    if not m:
        raise ValueError(f"Invalid ISO week label: {label!r}")
    year, week = int(m.group(1)), int(m.group(2))
    monday = date.fromisocalendar(year, week, 1)
    return monday, monday + timedelta(days=6)


@asynccontextmanager
async def playwright_session(
    *, headless: bool = True, throttle_seconds: float = 2.0
) -> AsyncIterator[BrowserContext]:
    """Yield a Playwright Chromium browser context with a fixed UA + per-page rate limit.

    Each `page.goto()` waits at least `throttle_seconds` since the previous goto
    in the same context. Use this to be polite to crawled sites.
    """
    async with async_playwright() as pw:
        browser: Browser = await pw.chromium.launch(headless=headless)
        context = await browser.new_context(
            user_agent=_USER_AGENT,
            viewport={"width": 1280, "height": 900},
            locale="en-US",
        )
        # Track last goto time per context for rate limiting.
        last_goto_at: dict[int, float] = {}
        loop = asyncio.get_running_loop()

        original_new_page = context.new_page

        async def new_page_with_throttle() -> Page:
            page = await original_new_page()
            original_goto = page.goto

            async def throttled_goto(url: str, **kw):  # type: ignore[no-untyped-def]
                key = id(context)
                now = loop.time()
                last = last_goto_at.get(key, 0.0)
                wait = throttle_seconds - (now - last)
                if wait > 0:
                    await asyncio.sleep(wait)
                last_goto_at[key] = loop.time()
                return await original_goto(url, **kw)

            page.goto = throttled_goto  # type: ignore[assignment]
            return page

        context.new_page = new_page_with_throttle  # type: ignore[assignment]
        try:
            yield context
        finally:
            await context.close()
            await browser.close()
```

- [ ] **Step 4: Run date-related tests — verify they pass**

Run: `uv run pytest tests/crawlers/test_utils.py -v`
Expected: 모든 테스트 PASS

- [ ] **Step 5: 커밋**

```bash
git add crawlers/_utils.py tests/crawlers/test_utils.py
git commit -m "feat: add ISO week helpers and rate-limited Playwright session"
```

---

## Task 4: 베이스 크롤러 인터페이스

**Files:**
- Create: `/Users/watcha/Projects/2nd/crawlers/_base.py`

이 파일은 추상 인터페이스만 정의하므로 단위 테스트는 생략 (이후 구현체 테스트가 인터페이스 검증을 겸함).

- [ ] **Step 1: 베이스 크롤러 작성**

Create `/Users/watcha/Projects/2nd/crawlers/_base.py`:

```python
"""Base interface every platform crawler must implement."""

from __future__ import annotations

import json
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from pathlib import Path

from playwright.async_api import BrowserContext

from crawlers._types import (
    ContentType,
    CrawlResult,
    MetaInfo,
    NewRelease,
    PromotionItem,
    TopRankingItem,
)
from crawlers._utils import iso_week_label


class BasePlatformCrawler(ABC):
    """Each platform implements this. fetch+parse for each section, then save JSON."""

    platform: str  # subclasses set, e.g., "tapas"

    def __init__(self, context: BrowserContext, content_type: ContentType) -> None:
        self.context = context
        self.content_type = content_type

    @abstractmethod
    async def fetch_new_releases(self) -> list[NewRelease]: ...

    @abstractmethod
    async def fetch_top_rankings(self) -> list[TopRankingItem]: ...

    @abstractmethod
    async def fetch_promotions(self) -> list[PromotionItem]: ...

    async def crawl(self) -> CrawlResult:
        crawled_at = datetime.now(timezone.utc)
        errors: list[str] = []
        new_releases: list[NewRelease] = []
        top_rankings: list[TopRankingItem] = []
        promotions: list[PromotionItem] = []

        for label, runner, target in (
            ("new_releases", self.fetch_new_releases, lambda v: new_releases.extend(v)),
            ("top_rankings", self.fetch_top_rankings, lambda v: top_rankings.extend(v)),
            ("promotions", self.fetch_promotions, lambda v: promotions.extend(v)),
        ):
            try:
                target(await runner())
            except Exception as e:  # noqa: BLE001
                errors.append(f"{label}: {type(e).__name__}: {e}")

        meta = MetaInfo(
            week=iso_week_label(crawled_at.date()),
            platform=self.platform,
            content_type=self.content_type,
            crawled_at=crawled_at,
            success=not errors,
            errors=errors,
            item_counts={
                "new_releases": len(new_releases),
                "top_rankings": len(top_rankings),
                "promotions": len(promotions),
            },
        )
        return CrawlResult(
            meta=meta,
            new_releases=new_releases,
            top_rankings=top_rankings,
            promotions=promotions,
        )

    def write_json(self, result: CrawlResult, root: Path) -> Path:
        """Save result to data/{week}/{platform}/{content_type}/*.json. Returns the dir."""
        out_dir = root / result.meta.week / result.meta.platform / result.meta.content_type.value
        out_dir.mkdir(parents=True, exist_ok=True)
        for name, payload in (
            ("meta.json", result.meta.model_dump(mode="json")),
            (
                "new_releases.json",
                {
                    "week": result.meta.week,
                    "platform": result.meta.platform,
                    "content_type": result.meta.content_type.value,
                    "items": [m.model_dump(mode="json") for m in result.new_releases],
                },
            ),
            (
                "top_rankings.json",
                {
                    "week": result.meta.week,
                    "platform": result.meta.platform,
                    "content_type": result.meta.content_type.value,
                    "items": [m.model_dump(mode="json") for m in result.top_rankings],
                },
            ),
            (
                "promotions.json",
                {
                    "week": result.meta.week,
                    "platform": result.meta.platform,
                    "content_type": result.meta.content_type.value,
                    "items": [m.model_dump(mode="json") for m in result.promotions],
                },
            ),
        ):
            (out_dir / name).write_text(
                json.dumps(payload, ensure_ascii=False, indent=2, default=str),
                encoding="utf-8",
            )
        return out_dir
```

- [ ] **Step 2: 임포트 검증**

Run: `uv run python -c "from crawlers._base import BasePlatformCrawler; print('OK')"`
Expected: `OK`

- [ ] **Step 3: 커밋**

```bash
git add crawlers/_base.py
git commit -m "feat: add BasePlatformCrawler abstract interface"
```

---

## Task 5: 타파스 파서 — 신작 (HTML → NewRelease)

타파스 페이지(예: `https://tapas.io/comics?browse=NEW&pageNumber=1`)는 SPA이지만, 콘텐츠가 일정 시점 이후엔 DOM에 렌더된다. 우리는 **렌더된 HTML을 fixture로 저장**해 파서를 단위 테스트한다. 라이브 fetch는 별도 통합 단계.

**Files:**
- Create: `/Users/watcha/Projects/2nd/tests/crawlers/fixtures/tapas/new_releases.html`
- Create: `/Users/watcha/Projects/2nd/crawlers/tapas.py` (with `parse_new_releases` only)
- Create: `/Users/watcha/Projects/2nd/tests/crawlers/test_tapas_parsers.py`

- [ ] **Step 1: 신작 fixture HTML 생성**

Create `/Users/watcha/Projects/2nd/tests/crawlers/fixtures/tapas/new_releases.html`:

```html
<!DOCTYPE html>
<html lang="en">
<body>
<ul class="series-list">
  <li class="series-item">
    <a class="series-link" href="/series/bloom-of-time">
      <img class="series-thumb" src="https://img.tapas.io/bloom.jpg" alt="cover" />
      <div class="series-meta">
        <span class="series-title">Bloom of Time</span>
        <span class="series-creator">by Jane Doe</span>
        <span class="series-genre">Romance</span>
        <time class="series-pubdate" datetime="2026-04-29T03:00:00Z">Apr 29</time>
      </div>
    </a>
  </li>
  <li class="series-item">
    <a class="series-link" href="/series/silver-vein">
      <img class="series-thumb" src="https://img.tapas.io/silver.jpg" alt="cover" />
      <div class="series-meta">
        <span class="series-title">Silver Vein</span>
        <span class="series-creator">by John Smith</span>
        <span class="series-genre">Drama</span>
        <span class="series-genre">Mystery</span>
        <time class="series-pubdate" datetime="2026-04-28T06:00:00Z">Apr 28</time>
      </div>
    </a>
  </li>
</ul>
</body>
</html>
```

> 참고: 실제 타파스 HTML 셀렉터는 라이브 fetch 시 바뀔 수 있다. fixture는 우리 파서 계약(contract)을 정의하는 역할이며, 라이브에서 셀렉터가 다르면 fixture를 갱신하고 파서를 다시 맞춘다.

- [ ] **Step 2: Failing test 작성**

Create `/Users/watcha/Projects/2nd/tests/crawlers/test_tapas_parsers.py`:

```python
from pathlib import Path

from crawlers.tapas import parse_new_releases

FIXTURE_DIR = Path(__file__).parent / "fixtures" / "tapas"


def _fixture(name: str) -> str:
    return (FIXTURE_DIR / name).read_text(encoding="utf-8")


def test_parse_new_releases_returns_two_items():
    items = parse_new_releases(_fixture("new_releases.html"))
    assert len(items) == 2


def test_parse_new_releases_first_item_fields():
    items = parse_new_releases(_fixture("new_releases.html"))
    first = items[0]
    assert first.title_en == "Bloom of Time"
    assert first.title_ko is None
    assert first.author == "Jane Doe"
    assert first.url == "https://tapas.io/series/bloom-of-time"
    assert first.thumbnail_url == "https://img.tapas.io/bloom.jpg"
    assert first.genres == ["Romance"]


def test_parse_new_releases_supports_multiple_genres():
    items = parse_new_releases(_fixture("new_releases.html"))
    second = items[1]
    assert second.genres == ["Drama", "Mystery"]
```

- [ ] **Step 3: Run test — verify it fails**

Run: `uv run pytest tests/crawlers/test_tapas_parsers.py::test_parse_new_releases_returns_two_items -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'crawlers.tapas'`

- [ ] **Step 4: parse_new_releases 구현**

Create `/Users/watcha/Projects/2nd/crawlers/tapas.py`:

```python
"""Tapas (tapas.io) crawler."""

from __future__ import annotations

from datetime import datetime
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from crawlers._types import NewRelease

_BASE_URL = "https://tapas.io"


def parse_new_releases(html: str) -> list[NewRelease]:
    soup = BeautifulSoup(html, "lxml")
    items: list[NewRelease] = []
    for li in soup.select(".series-list .series-item"):
        link_el = li.select_one("a.series-link")
        if not link_el or not link_el.get("href"):
            continue
        title_el = li.select_one(".series-title")
        thumb_el = li.select_one("img.series-thumb")
        creator_el = li.select_one(".series-creator")
        time_el = li.select_one("time.series-pubdate")
        if not (title_el and thumb_el and time_el):
            continue
        author_text = (creator_el.get_text(strip=True) if creator_el else "") or None
        if author_text and author_text.lower().startswith("by "):
            author_text = author_text[3:].strip()
        items.append(
            NewRelease(
                title_ko=None,
                title_en=title_el.get_text(strip=True),
                author=author_text,
                genres=[g.get_text(strip=True) for g in li.select(".series-genre")],
                url=urljoin(_BASE_URL, link_el["href"]),
                thumbnail_url=thumb_el["src"],
                published_at=datetime.fromisoformat(
                    time_el["datetime"].replace("Z", "+00:00")
                ),
            )
        )
    return items
```

- [ ] **Step 5: Run tests — verify they pass**

Run: `uv run pytest tests/crawlers/test_tapas_parsers.py -v`
Expected: 3개 테스트 모두 PASS

- [ ] **Step 6: 커밋**

```bash
git add crawlers/tapas.py tests/crawlers/test_tapas_parsers.py tests/crawlers/fixtures/tapas/new_releases.html
git commit -m "feat: add Tapas new_releases parser"
```

---

## Task 6: 타파스 파서 — 인기 랭킹 TOP 10

**Files:**
- Create: `/Users/watcha/Projects/2nd/tests/crawlers/fixtures/tapas/top_rankings.html`
- Create: `/Users/watcha/Projects/2nd/tests/crawlers/fixtures/tapas/top_rankings_prev.json`
- Modify: `/Users/watcha/Projects/2nd/crawlers/tapas.py` (add `parse_top_rankings`)
- Modify: `/Users/watcha/Projects/2nd/tests/crawlers/test_tapas_parsers.py`

- [ ] **Step 1: TOP 랭킹 fixture HTML 생성**

Create `/Users/watcha/Projects/2nd/tests/crawlers/fixtures/tapas/top_rankings.html`:

```html
<!DOCTYPE html>
<html lang="en">
<body>
<ol class="ranking-list">
  <li class="ranking-item" data-rank="1">
    <a class="ranking-link" href="/series/bloom-of-time">
      <img class="ranking-thumb" src="https://img.tapas.io/bloom.jpg" />
      <span class="ranking-title">Bloom of Time</span>
      <span class="ranking-genre">Romance</span>
      <span class="ranking-rating">4.7</span>
    </a>
  </li>
  <li class="ranking-item" data-rank="2">
    <a class="ranking-link" href="/series/crimson-note">
      <img class="ranking-thumb" src="https://img.tapas.io/crimson.jpg" />
      <span class="ranking-title">Crimson Note</span>
      <span class="ranking-genre">Fantasy</span>
      <span class="ranking-genre">Action</span>
      <span class="ranking-rating">4.5</span>
    </a>
  </li>
  <li class="ranking-item" data-rank="3">
    <a class="ranking-link" href="/series/echo-lane">
      <img class="ranking-thumb" src="https://img.tapas.io/echo.jpg" />
      <span class="ranking-title">Echo Lane</span>
      <span class="ranking-genre">Drama</span>
    </a>
  </li>
</ol>
</body>
</html>
```

- [ ] **Step 2: 지난 주 랭킹 fixture (prev_rank 비교용)**

Create `/Users/watcha/Projects/2nd/tests/crawlers/fixtures/tapas/top_rankings_prev.json`:

```json
{
  "week": "2026-W17",
  "platform": "tapas",
  "content_type": "webcomic",
  "items": [
    {"rank": 1, "url": "https://tapas.io/series/echo-lane"},
    {"rank": 2, "url": "https://tapas.io/series/bloom-of-time"},
    {"rank": 3, "url": "https://tapas.io/series/lily-fade"}
  ]
}
```

- [ ] **Step 3: Failing test 추가**

Append to `/Users/watcha/Projects/2nd/tests/crawlers/test_tapas_parsers.py`:

```python
from crawlers.tapas import parse_top_rankings


def test_parse_top_rankings_assigns_ranks_in_order():
    items = parse_top_rankings(_fixture("top_rankings.html"), prev_rankings=None)
    assert [it.rank for it in items] == [1, 2, 3]
    assert items[0].title_en == "Bloom of Time"


def test_parse_top_rankings_extracts_rating_when_present():
    items = parse_top_rankings(_fixture("top_rankings.html"), prev_rankings=None)
    assert items[0].rating == 4.7
    assert items[2].rating is None  # missing on Echo Lane fixture


def test_parse_top_rankings_computes_prev_rank_from_url_match():
    import json
    prev = json.loads(_fixture("top_rankings_prev.json"))
    items = parse_top_rankings(_fixture("top_rankings.html"), prev_rankings=prev["items"])
    # Bloom: prev=2 -> rank=1 -> change up 1
    assert items[0].prev_rank == 2
    assert items[0].rank_change == 1
    # Echo: prev=1 -> rank=3 -> change down 2
    assert items[2].prev_rank == 1
    assert items[2].rank_change == -2
    # Crimson: not in prev_rankings -> NEW
    assert items[1].is_new is True
```

- [ ] **Step 4: Run tests — verify failure**

Run: `uv run pytest tests/crawlers/test_tapas_parsers.py -v`
Expected: 3개 새 테스트 FAIL with `ImportError: cannot import name 'parse_top_rankings'`

- [ ] **Step 5: parse_top_rankings 구현**

Append to `/Users/watcha/Projects/2nd/crawlers/tapas.py`:

```python
from crawlers._types import TopRankingItem


def parse_top_rankings(
    html: str, *, prev_rankings: list[dict] | None
) -> list[TopRankingItem]:
    """Parse Tapas ranking page. prev_rankings (a list of {rank, url, ...}) used to
    compute prev_rank for the change indicator."""
    soup = BeautifulSoup(html, "lxml")
    prev_url_to_rank = {row["url"]: row["rank"] for row in (prev_rankings or [])}

    items: list[TopRankingItem] = []
    for li in soup.select(".ranking-list .ranking-item"):
        rank_attr = li.get("data-rank")
        link_el = li.select_one("a.ranking-link")
        title_el = li.select_one(".ranking-title")
        thumb_el = li.select_one("img.ranking-thumb")
        rating_el = li.select_one(".ranking-rating")
        if not (rank_attr and link_el and title_el and thumb_el and link_el.get("href")):
            continue
        url = urljoin(_BASE_URL, link_el["href"])
        rating = float(rating_el.get_text(strip=True)) if rating_el else None
        items.append(
            TopRankingItem(
                rank=int(rank_attr),
                prev_rank=prev_url_to_rank.get(url),
                title_ko=None,
                title_en=title_el.get_text(strip=True),
                author=None,
                genres=[g.get_text(strip=True) for g in li.select(".ranking-genre")],
                url=url,
                thumbnail_url=thumb_el["src"],
                view_count=None,
                rating=rating,
            )
        )
    return items
```

- [ ] **Step 6: Run tests — verify pass**

Run: `uv run pytest tests/crawlers/test_tapas_parsers.py -v`
Expected: 모든 테스트 PASS (총 6개)

- [ ] **Step 7: 커밋**

```bash
git add crawlers/tapas.py tests/crawlers/test_tapas_parsers.py tests/crawlers/fixtures/tapas/top_rankings.html tests/crawlers/fixtures/tapas/top_rankings_prev.json
git commit -m "feat: add Tapas top_rankings parser with prev_rank diff"
```

---

## Task 7: 타파스 파서 — 프로모션

**Files:**
- Create: `/Users/watcha/Projects/2nd/tests/crawlers/fixtures/tapas/promotions.html`
- Modify: `/Users/watcha/Projects/2nd/crawlers/tapas.py` (add `classify_promo_type`, `parse_promotions`)
- Modify: `/Users/watcha/Projects/2nd/tests/crawlers/test_tapas_parsers.py`

- [ ] **Step 1: 프로모션 fixture HTML 생성**

Create `/Users/watcha/Projects/2nd/tests/crawlers/fixtures/tapas/promotions.html`:

```html
<!DOCTYPE html>
<html lang="en">
<body>
<section class="promo-list">
  <article class="promo-card">
    <a class="promo-link" href="/event/may-cashback">
      <h3 class="promo-title">$5 Cashback Campaign</h3>
      <p class="promo-desc">Earn $5 back when you spend $30 on any series.</p>
      <span class="promo-period">2026-04-28 ~ 2026-05-12</span>
      <img class="promo-banner" src="https://img.tapas.io/cashback.jpg" />
      <span class="promo-scope">All</span>
      <span class="promo-count">All series</span>
    </a>
  </article>
  <article class="promo-card">
    <a class="promo-link" href="/event/may-free-3">
      <h3 class="promo-title">First 3 Episodes Free on New Series</h3>
      <p class="promo-desc">Read the first 3 chapters of new releases for free.</p>
      <span class="promo-period">2026-05-02 ~ 2026-05-16</span>
      <img class="promo-banner" src="https://img.tapas.io/free3.jpg" />
      <span class="promo-scope">Comics</span>
      <span class="promo-count">8 series</span>
    </a>
  </article>
</section>
</body>
</html>
```

- [ ] **Step 2: Failing test 추가**

Append to `/Users/watcha/Projects/2nd/tests/crawlers/test_tapas_parsers.py`:

```python
from crawlers._types import PromotionScope, PromotionType
from crawlers.tapas import classify_promo_type, parse_promotions


def test_classify_promo_type_keywords():
    assert classify_promo_type("$5 Cashback Campaign", "") == PromotionType.CASHBACK
    assert classify_promo_type("Spring 50% Discount", "") == PromotionType.DISCOUNT
    assert classify_promo_type("First 3 chapters Free", "") == PromotionType.FREE
    assert classify_promo_type("BL Curated Featured", "") == PromotionType.CURATED
    assert classify_promo_type("Premium Membership", "") == PromotionType.SUBSCRIPTION
    assert classify_promo_type("Random text", "") == PromotionType.OTHER


def test_classify_promo_type_korean_keywords():
    assert classify_promo_type("이번 주 무료", "") == PromotionType.FREE
    assert classify_promo_type("신작 50% 할인", "") == PromotionType.DISCOUNT
    assert classify_promo_type("회귀물 특집", "") == PromotionType.CURATED


def test_parse_promotions_extracts_two_cards():
    items = parse_promotions(_fixture("promotions.html"))
    assert len(items) == 2


def test_parse_promotions_first_is_cashback_all_scope():
    items = parse_promotions(_fixture("promotions.html"))
    cb = items[0]
    assert cb.title == "$5 Cashback Campaign"
    assert cb.promo_type == PromotionType.CASHBACK
    assert cb.scope == PromotionScope.ALL
    assert cb.url == "https://tapas.io/event/may-cashback"


def test_parse_promotions_second_is_free_comics_scope():
    items = parse_promotions(_fixture("promotions.html"))
    f = items[1]
    assert f.promo_type == PromotionType.FREE
    assert f.scope == PromotionScope.COMIC
    assert f.included_works_count == 8
```

- [ ] **Step 3: Run tests — verify failure**

Run: `uv run pytest tests/crawlers/test_tapas_parsers.py -v`
Expected: 새 테스트들 FAIL

- [ ] **Step 4: 분류기 + 파서 구현**

Append to `/Users/watcha/Projects/2nd/crawlers/tapas.py`:

```python
import re

from crawlers._types import PromotionItem, PromotionScope

_PROMO_KEYWORDS = {
    PromotionType.CASHBACK: ["cashback", "캐시백", "포인트 적립"],
    PromotionType.DISCOUNT: ["discount", "% off", "할인"],
    PromotionType.FREE: ["free", "무료", "1화 무료", "first chapter"],
    PromotionType.CURATED: ["featured", "curated", "기획전", "특집", "collection"],
    PromotionType.SUBSCRIPTION: ["membership", "subscription", "premium", "멤버십"],
}


def classify_promo_type(title: str, description: str) -> PromotionType:
    text = f"{title} {description}".lower()
    for ptype, keywords in _PROMO_KEYWORDS.items():
        if any(k.lower() in text for k in keywords):
            return ptype
    return PromotionType.OTHER


_SCOPE_MAP = {
    "comic": PromotionScope.COMIC,
    "comics": PromotionScope.COMIC,
    "novel": PromotionScope.NOVEL,
    "novels": PromotionScope.NOVEL,
    "all": PromotionScope.ALL,
    "전체": PromotionScope.ALL,
    "코믹": PromotionScope.COMIC,
    "소설": PromotionScope.NOVEL,
}


def _parse_period(text: str) -> tuple[datetime | None, datetime | None]:
    # Expects "YYYY-MM-DD ~ YYYY-MM-DD" or similar; falls back to (None, None).
    m = re.search(
        r"(\d{4}-\d{2}-\d{2})\s*[~\-–]\s*(\d{4}-\d{2}-\d{2})", text
    )
    if not m:
        return None, None
    return datetime.fromisoformat(m.group(1)), datetime.fromisoformat(m.group(2))


_COUNT_RE = re.compile(r"(\d+)\s*(series|works|개|작품)", re.IGNORECASE)


def parse_promotions(html: str) -> list[PromotionItem]:
    soup = BeautifulSoup(html, "lxml")
    items: list[PromotionItem] = []
    for card in soup.select(".promo-list .promo-card"):
        link_el = card.select_one("a.promo-link")
        title_el = card.select_one(".promo-title")
        if not (link_el and title_el and link_el.get("href")):
            continue
        desc_el = card.select_one(".promo-desc")
        period_el = card.select_one(".promo-period")
        banner_el = card.select_one("img.promo-banner")
        scope_el = card.select_one(".promo-scope")
        count_el = card.select_one(".promo-count")

        title = title_el.get_text(strip=True)
        description = desc_el.get_text(strip=True) if desc_el else None
        period_start, period_end = _parse_period(period_el.get_text(" ", strip=True)) if period_el else (None, None)
        scope_raw = (scope_el.get_text(strip=True).lower() if scope_el else "all")
        scope = _SCOPE_MAP.get(scope_raw, PromotionScope.ALL)
        count = 0
        if count_el:
            cm = _COUNT_RE.search(count_el.get_text(strip=True))
            if cm:
                count = int(cm.group(1))

        items.append(
            PromotionItem(
                title=title,
                description=description,
                period_start=period_start,
                period_end=period_end,
                url=urljoin(_BASE_URL, link_el["href"]),
                banner_url=banner_el["src"] if banner_el else None,
                scope=scope,
                promo_type=classify_promo_type(title, description or ""),
                included_works_count=count,
            )
        )
    return items
```

- [ ] **Step 5: Run tests — verify pass**

Run: `uv run pytest tests/crawlers/test_tapas_parsers.py -v`
Expected: 모든 테스트 PASS (총 13개)

- [ ] **Step 6: 커밋**

```bash
git add crawlers/tapas.py tests/crawlers/test_tapas_parsers.py tests/crawlers/fixtures/tapas/promotions.html
git commit -m "feat: add Tapas promotions parser with promo_type classification"
```

---

## Task 8: 타파스 크롤러 클래스 (fetcher 통합)

**Files:**
- Modify: `/Users/watcha/Projects/2nd/crawlers/tapas.py` (add `TapasCrawler` class)

이 클래스는 `BasePlatformCrawler`를 상속해 fetch+parse를 묶는다. 라이브 fetch 로직은 별도 검증(Task 10)에서 다룬다. 여기서는 클래스 골격과 fetch 메서드의 시그니처만 갖춘다.

- [ ] **Step 1: TapasCrawler 클래스 추가**

Append to `/Users/watcha/Projects/2nd/crawlers/tapas.py`:

```python
import json
from pathlib import Path

from crawlers._base import BasePlatformCrawler
from crawlers._types import ContentType
from crawlers._utils import iso_week_label, previous_iso_week
from datetime import datetime, timezone


class TapasCrawler(BasePlatformCrawler):
    platform = "tapas"

    URLS = {
        ContentType.WEBCOMIC: {
            "new_releases": f"{_BASE_URL}/comics?browse=NEW",
            "top_rankings": f"{_BASE_URL}/comics?browse=POPULAR",
            "promotions": f"{_BASE_URL}/events",
        },
        ContentType.WEBNOVEL: {
            "new_releases": f"{_BASE_URL}/novels?browse=NEW",
            "top_rankings": f"{_BASE_URL}/novels?browse=POPULAR",
            "promotions": f"{_BASE_URL}/events",
        },
    }

    def __init__(self, context, content_type: ContentType, *, prev_data_root: Path | None = None) -> None:
        super().__init__(context, content_type)
        self._prev_data_root = prev_data_root

    async def _fetch_html(self, url: str) -> str:
        page = await self.context.new_page()
        try:
            await page.goto(url, wait_until="networkidle", timeout=30_000)
            return await page.content()
        finally:
            await page.close()

    async def fetch_new_releases(self):
        html = await self._fetch_html(self.URLS[self.content_type]["new_releases"])
        return parse_new_releases(html)

    async def fetch_top_rankings(self):
        html = await self._fetch_html(self.URLS[self.content_type]["top_rankings"])
        prev_rankings = self._load_prev_rankings()
        return parse_top_rankings(html, prev_rankings=prev_rankings)

    async def fetch_promotions(self):
        html = await self._fetch_html(self.URLS[self.content_type]["promotions"])
        return parse_promotions(html)

    def _load_prev_rankings(self) -> list[dict] | None:
        if not self._prev_data_root:
            return None
        this_week = iso_week_label(datetime.now(timezone.utc).date())
        prev_week = previous_iso_week(this_week)
        path = (
            self._prev_data_root
            / prev_week
            / self.platform
            / self.content_type.value
            / "top_rankings.json"
        )
        if not path.exists():
            return None
        return json.loads(path.read_text(encoding="utf-8"))["items"]
```

- [ ] **Step 2: 임포트 검증**

Run: `uv run python -c "from crawlers.tapas import TapasCrawler; print(TapasCrawler.platform)"`
Expected: `tapas`

- [ ] **Step 3: 커밋**

```bash
git add crawlers/tapas.py
git commit -m "feat: add TapasCrawler class wiring fetchers to parsers"
```

---

## Task 9: CLI 진입점

**Files:**
- Create: `/Users/watcha/Projects/2nd/crawlers/__main__.py`

- [ ] **Step 1: CLI 작성**

Create `/Users/watcha/Projects/2nd/crawlers/__main__.py`:

```python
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
    print(f"[{result.meta.success and 'OK' or 'FAIL'}] {platform}/{content_type.value} -> {out_dir}")
    if result.meta.errors:
        for e in result.meta.errors:
            print(f"  ! {e}")
    return 0 if result.meta.success else 1


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--platform", required=True, choices=sorted(_PLATFORMS))
    parser.add_argument("--type", dest="content_type", required=True, choices=[t.value for t in ContentType])
    parser.add_argument("--data-dir", default="data")
    args = parser.parse_args()

    return asyncio.run(_run(args.platform, ContentType(args.content_type), Path(args.data_dir)))


if __name__ == "__main__":
    raise SystemExit(main())
```

- [ ] **Step 2: CLI 도움말 동작 확인**

Run: `uv run python -m crawlers --help`
Expected: usage 텍스트 출력 (`--platform`, `--type`, `--data-dir`)

- [ ] **Step 3: 커밋**

```bash
git add crawlers/__main__.py
git commit -m "feat: add CLI entry point (python -m crawlers)"
```

---

## Task 10: 라이브 검증 + fixture 갱신

타파스의 실제 HTML 셀렉터는 fixture에 있는 가상 셀렉터와 다를 수 있다. 라이브에서 한 번 돌려보고, 셀렉터가 안 맞으면 fixture를 실제 HTML로 갱신하고 파서를 다시 맞춘다. **이 단계는 한 번에 끝나지 않을 수 있다 — 인내심 필요.**

- [ ] **Step 1: 라이브 실행 (webcomic)**

Run: `uv run python -m crawlers --platform tapas --type webcomic --data-dir data`
Expected: `[OK] tapas/webcomic -> data/{week}/tapas/webcomic` 또는 일부 섹션 실패 시 `[FAIL]`과 에러 목록

- [ ] **Step 2: 결과 확인**

Run: `ls data/*/tapas/webcomic/ && cat data/*/tapas/webcomic/meta.json`
Expected: 4개 JSON 파일 존재, `meta.success` 확인

- [ ] **Step 3: 실패 항목 분석**

`meta.json`에 errors가 있으면, 그 섹션의 실제 HTML을 디버그용으로 저장:

```python
# 임시 디버그 — 한 번 쓰고 지움
from playwright.async_api import async_playwright
import asyncio

async def dump():
    async with async_playwright() as pw:
        b = await pw.chromium.launch(headless=True)
        ctx = await b.new_context(user_agent="WebtoonTrendDashboard/1.0 (debug)")
        p = await ctx.new_page()
        await p.goto("https://tapas.io/comics?browse=NEW", wait_until="networkidle")
        html = await p.content()
        with open("/tmp/tapas-new.html", "w") as f:
            f.write(html)
        await b.close()

asyncio.run(dump())
```

Run: `uv run python /tmp/dump.py`
실제 HTML을 `/tmp/tapas-new.html`에서 확인 후, 진짜 셀렉터를 식별.

- [ ] **Step 4: fixture와 파서 갱신 (필요 시)**

실제 셀렉터가 fixture와 다르면:
1. fixture HTML을 실제 응답에서 발췌한 최소 샘플로 교체 (PII/저작권 보호 위해 작품 2~3개로 축약)
2. 파서의 CSS 셀렉터를 실제 구조에 맞게 수정
3. 단위 테스트 다시 실행 → PASS 확인
4. 라이브 실행 다시 → 성공 확인

- [ ] **Step 5: webnovel 라이브 실행도 검증**

Run: `uv run python -m crawlers --platform tapas --type webnovel --data-dir data`
Expected: `[OK]` 또는 디버그 후 통과

- [ ] **Step 6: 데이터 파일 커밋**

```bash
git add data/ tests/crawlers/fixtures/tapas/  # fixtures 갱신됐으면 포함
git commit -m "feat: verify Tapas crawler end-to-end with live data"
```

---

## Task 11: 문서화 + README

**Files:**
- Create: `/Users/watcha/Projects/2nd/README.md`
- Create: `/Users/watcha/Projects/2nd/CLAUDE.md`

- [ ] **Step 1: README.md 작성**

Create `/Users/watcha/Projects/2nd/README.md`:

```markdown
# 웹툰·웹소설 트렌드 대시보드

5개 플랫폼(리디·타파스·태피툰·레진US·네이버시리즈)의 주간 트렌드를 자동으로 수집해 한 화면에서 비교하는 개인용 대시보드.

## 현재 상태 (Plan 1 완료)

- [x] 프로젝트 골격 (uv, ruff, pytest)
- [x] Pydantic 스키마
- [x] 베이스 크롤러 인터페이스
- [x] 타파스 크롤러 (신작 / TOP 10 / 프로모션)
- [ ] 정적 빌더 + 대시보드 (Plan 2)
- [ ] 나머지 플랫폼 4곳 + Pages 배포 (Plan 3)
- [ ] AI 인사이트 + GitHub Actions 자동화 (Plan 4)

## 사용법

```bash
# 의존성 설치
uv sync && uv run playwright install chromium

# 크롤러 실행
uv run python -m crawlers --platform tapas --type webcomic --data-dir data

# 테스트
uv run pytest -v

# 린트
uv run ruff check . && uv run ruff format .
```

## 구조

- `specs/` — 설계 문서
- `plans/` — 구현 계획서 (단계별)
- `crawlers/` — 플랫폼별 크롤러
- `data/` — 주차별 수집 데이터 (자동 누적)
- `tests/` — 단위 테스트 + HTML fixtures
```

- [ ] **Step 2: CLAUDE.md 작성** (다음 세션의 Claude에게 전하는 메모)

Create `/Users/watcha/Projects/2nd/CLAUDE.md`:

```markdown
# 프로젝트 협업 메모

## 사용자 정보
- 콘텐츠 프로모션 MD (개발 경험 없음)
- 한국어로만 소통, 비개발자 눈높이로 설명

## 기술 스택
- Python 3.12 + uv (`uv run` 으로 모든 명령 실행)
- Playwright (Chromium) — SPA 크롤링
- BeautifulSoup4 + lxml — HTML 파싱
- Pydantic v2 — 스키마 검증
- pytest + pytest-asyncio — 테스트
- ruff — 린트/포맷

## 작업 규칙
- 모든 변경은 작은 단위 커밋
- 새 크롤러 추가 시 fixture 기반 단위 테스트 → 라이브 검증 순
- `data/`, `notes/`, `docs/` 는 자동 생성/갱신되지만 git에 커밋 (시계열 누적 목적)

## 다음 단계
- Plan 2: 빌더 + 대시보드 템플릿 (Liquid Glass)
- Plan 3: 나머지 4개 크롤러 + GitHub Pages
- Plan 4: AI 인사이트 + GitHub Actions cron

## 설계 근거
- 자세한 내용은 `specs/2026-05-02-webtoon-trend-dashboard-design.md` 참고
```

- [ ] **Step 3: 커밋**

```bash
git add README.md CLAUDE.md
git commit -m "docs: add README and CLAUDE.md project notes"
```

---

## Task 12: 최종 검증

- [ ] **Step 1: 전체 테스트 통과 확인**

Run: `uv run pytest -v`
Expected: 모든 테스트 PASS, 0 failures

- [ ] **Step 2: 린트 통과 확인**

Run: `uv run ruff check . && uv run ruff format --check .`
Expected: `All checks passed.`

- [ ] **Step 3: 라이브 크롤링 마지막 확인**

Run: `uv run python -m crawlers --platform tapas --type webcomic --data-dir data && uv run python -m crawlers --platform tapas --type webnovel --data-dir data`
Expected: 두 번 모두 `[OK]`, `data/{week}/tapas/{webcomic,webnovel}/*.json` 4종씩 존재

- [ ] **Step 4: 결과 요약**

Run: `find data -name "*.json" | head -10 && echo "---" && python3 -c "import json; m=json.load(open('data/'+__import__('os').listdir('data')[0]+'/tapas/webcomic/meta.json')); print(json.dumps(m, indent=2, ensure_ascii=False))"`
Expected: JSON 파일 목록 + 1주차 webcomic의 meta 출력 (success: true 확인)

- [ ] **Step 5: 최종 커밋 (필요시)**

```bash
git status
# 변경사항 없으면 스킵, 있으면 git add & commit
```

---

## 완료 정의 (Definition of Done)

이 Plan이 완료된 상태:
- `uv run pytest -v` → 모두 PASS
- `uv run python -m crawlers --platform tapas --type webcomic --data-dir data` → `[OK]` 출력
- `data/{현재 주차}/tapas/webcomic/` 폴더에 `new_releases.json`, `top_rankings.json`, `promotions.json`, `meta.json` 4개 파일 존재
- 각 JSON에 의미 있는 데이터(작품 1개 이상) 포함
- git log에 11~12개 커밋 (Task 1~12) 기록

이 시점부터 Plan 2 (빌더 + 대시보드 템플릿)로 진행 가능.
