# Plan 2: 정적 빌더 + Liquid Glass 대시보드

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Plan 1에서 수집한 JSON을 읽어 시안 v5의 Liquid Glass 대시보드 HTML을 생성하는 정적 빌더를 만든다. 타파스 데이터로 한 주차 대시보드가 실제 브라우저에서 열려야 한다.

**Architecture:**
- `builder/` 패키지: 데이터 로더 + Jinja2 템플릿 렌더 + 정적 자산 복사
- 입력: `data/{week}/{platform}/{content_type}/*.json` (Plan 1 산출물)
- 출력: `docs/index.html` + `docs/static/{style.css, app.js}` + `docs/{week}/index.html` (주차별 페이지)
- 빈 데이터(`None`/빈 배열)는 일관되게 `—` 대시로 표기

**Tech Stack:**
- Python 3.12 + Jinja2 (템플릿)
- 바닐라 JS (콘텐츠 타입 토글, 펼치기 — 프레임워크 안 씀)
- CSS (Liquid Glass: backdrop-filter blur + radial gradient)
- 차트: Chart.js CDN (4-week trend mini bar) — 빌드 단계에서는 데이터만 JSON으로 임베드
- pytest로 빌더 단위 테스트 (템플릿 렌더 결과 검증)

---

## File Structure

| 파일 | 책임 |
|------|------|
| `builder/__init__.py` | 패키지 마커 |
| `builder/load.py` | `load_week(data_root, week)` — 주차별 모든 플랫폼/타입 데이터를 dict로 로드 |
| `builder/render.py` | `render_dashboard(week_data)` — Jinja2 환경 설정 + 템플릿 렌더 |
| `builder/build.py` | 빌드 진입점 — 로드 → 렌더 → docs/ 쓰기 |
| `builder/templates/dashboard.html` | 메인 Jinja2 템플릿 (시안 v5 구조 그대로) |
| `builder/static/style.css` | Liquid Glass CSS |
| `builder/static/app.js` | 토글, 펼치기 인터랙션 |
| `builder/__main__.py` | CLI: `python -m builder --week 2026-W18 --data-dir data --out docs` |
| `tests/builder/test_load.py` | 데이터 로더 테스트 |
| `tests/builder/test_render.py` | 템플릿 렌더 테스트 (HTML에 기대 문자열 포함 여부) |

---

## Task 1: Jinja2 의존성 추가

**Files:** Modify `pyproject.toml`

- [ ] **Step 1: pyproject.toml에 jinja2 추가**

`dependencies` 배열에 `"jinja2>=3.1",` 한 줄 추가.

- [ ] **Step 2: uv sync**

```bash
cd /Users/watcha/Projects/2nd
/Users/watcha/.local/bin/uv sync
```

- [ ] **Step 3: 임포트 검증**

```bash
/Users/watcha/.local/bin/uv run python -c "import jinja2; print(jinja2.__version__)"
```

- [ ] **Step 4: 커밋**

```bash
git add pyproject.toml uv.lock
git commit -m "chore: add jinja2 for dashboard templating"
```

---

## Task 2: 데이터 로더 (builder/load.py)

**Files:**
- Create `builder/__init__.py` (empty)
- Create `builder/load.py`
- Create `tests/builder/__init__.py` (empty)
- Create `tests/builder/test_load.py`

- [ ] **Step 1: 패키지 마커**

```bash
touch builder/__init__.py tests/builder/__init__.py
```

- [ ] **Step 2: Failing test**

Create `tests/builder/test_load.py`:

```python
import json
from pathlib import Path

import pytest

from builder.load import PLATFORMS, load_week


@pytest.fixture
def fake_data_root(tmp_path: Path) -> Path:
    """Build a minimal data tree mirroring Plan 1's output."""
    week = "2026-W18"
    base = tmp_path / week
    for platform in ("tapas",):
        for ctype in ("webcomic", "webnovel"):
            d = base / platform / ctype
            d.mkdir(parents=True)
            (d / "meta.json").write_text(
                json.dumps({
                    "week": week,
                    "platform": platform,
                    "content_type": ctype,
                    "crawled_at": "2026-05-03T00:00:00Z",
                    "success": True,
                    "errors": [],
                    "item_counts": {"new_releases": 1, "top_rankings": 1, "promotions": 0},
                })
            )
            (d / "new_releases.json").write_text(
                json.dumps({
                    "week": week, "platform": platform, "content_type": ctype,
                    "items": [{
                        "title_ko": None, "title_en": "Sample",
                        "author": None, "genres": [],
                        "url": "https://example.com/x",
                        "thumbnail_url": "https://example.com/thumb.jpg",
                        "published_at": "2026-05-03T00:00:00Z",
                    }],
                })
            )
            (d / "top_rankings.json").write_text(
                json.dumps({
                    "week": week, "platform": platform, "content_type": ctype,
                    "items": [{
                        "rank": 1, "prev_rank": None,
                        "title_ko": None, "title_en": "Top1",
                        "author": None, "genres": [],
                        "url": "https://example.com/t1",
                        "thumbnail_url": "https://example.com/thumb.jpg",
                        "view_count": None, "rating": None,
                    }],
                })
            )
            (d / "promotions.json").write_text(
                json.dumps({
                    "week": week, "platform": platform, "content_type": ctype,
                    "items": [],
                })
            )
    return tmp_path


def test_load_week_returns_dict_keyed_by_platform(fake_data_root: Path):
    week_data = load_week(fake_data_root, "2026-W18")
    assert "tapas" in week_data["platforms"]
    assert week_data["week"] == "2026-W18"


def test_load_week_includes_both_content_types(fake_data_root: Path):
    week_data = load_week(fake_data_root, "2026-W18")
    tapas = week_data["platforms"]["tapas"]
    assert "webcomic" in tapas
    assert "webnovel" in tapas


def test_load_week_each_section_present(fake_data_root: Path):
    week_data = load_week(fake_data_root, "2026-W18")
    wc = week_data["platforms"]["tapas"]["webcomic"]
    assert "new_releases" in wc
    assert "top_rankings" in wc
    assert "promotions" in wc
    assert "meta" in wc


def test_load_week_marks_missing_platform_unavailable(tmp_path: Path):
    """Platforms with no data folder should appear with available=False."""
    # Empty data root — no platforms at all
    week_data = load_week(tmp_path, "2026-W18")
    # All known platforms present in the result, with available flag
    for p in PLATFORMS:
        assert p in week_data["platforms"]
        assert week_data["platforms"][p]["available"] is False
```

- [ ] **Step 3: Run, verify FAIL**

```bash
/Users/watcha/.local/bin/uv run pytest tests/builder/test_load.py -v
```
Expected: ModuleNotFoundError on `builder.load`.

- [ ] **Step 4: Implement loader**

Create `builder/load.py`:

```python
"""Load all platform JSON data for a given ISO week into a single dict."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

# Order = display order in dashboard (left to right)
PLATFORMS: tuple[str, ...] = (
    "ridi",
    "tapas",
    "tappytoon",
    "lezhin_us",
    "naver_series",
)
CONTENT_TYPES: tuple[str, ...] = ("webcomic", "webnovel")
SECTIONS: tuple[str, ...] = ("new_releases", "top_rankings", "promotions")


def _load_json(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def load_week(data_root: Path, week: str) -> dict[str, Any]:
    """Return a nested dict suitable for the Jinja2 template:

    {
      "week": "2026-W18",
      "platforms": {
        "tapas": {
          "available": True,
          "webcomic": {"meta": ..., "new_releases": [...], "top_rankings": [...], "promotions": [...]},
          "webnovel": {...},
        },
        "ridi": {"available": False},
        ...
      }
    }
    """
    out: dict[str, Any] = {"week": week, "platforms": {}}
    week_root = data_root / week
    for platform in PLATFORMS:
        p_dir = week_root / platform
        if not p_dir.exists():
            out["platforms"][platform] = {"available": False}
            continue
        platform_data: dict[str, Any] = {"available": True}
        for ctype in CONTENT_TYPES:
            ct_dir = p_dir / ctype
            if not ct_dir.exists():
                platform_data[ctype] = None
                continue
            ct_data: dict[str, Any] = {}
            for section in SECTIONS:
                section_data = _load_json(ct_dir / f"{section}.json")
                ct_data[section] = (section_data or {}).get("items", [])
            ct_data["meta"] = _load_json(ct_dir / "meta.json") or {}
            platform_data[ctype] = ct_data
        out["platforms"][platform] = platform_data
    return out
```

- [ ] **Step 5: Run tests, verify PASS**

```bash
/Users/watcha/.local/bin/uv run pytest tests/builder/test_load.py -v
```
Expected: 4 PASS.

- [ ] **Step 6: 커밋**

```bash
git add builder/__init__.py builder/load.py tests/builder/__init__.py tests/builder/test_load.py
git commit -m "feat(builder): add data loader for week-aggregated platform JSON"
```

---

## Task 3: 빈 데이터 표시 헬퍼 + 통계 함수

**Files:**
- Create `builder/helpers.py`
- Create `tests/builder/test_helpers.py`

빈 데이터(None/빈 배열)를 일관되게 "—"로 표기하는 함수, 그리고 장르/프로모션 분포 같은 간단한 통계 함수를 모은다.

- [ ] **Step 1: Failing tests**

Create `tests/builder/test_helpers.py`:

```python
from builder.helpers import dash_if_empty, format_genres, format_period, promo_type_color


def test_dash_if_empty_for_none():
    assert dash_if_empty(None) == "—"


def test_dash_if_empty_for_empty_string():
    assert dash_if_empty("") == "—"


def test_dash_if_empty_for_value():
    assert dash_if_empty("Romance") == "Romance"


def test_format_genres_empty_returns_dash():
    assert format_genres([]) == "—"


def test_format_genres_joins_list():
    assert format_genres(["Romance", "Fantasy"]) == "Romance · Fantasy"


def test_format_period_full():
    assert format_period("2026-05-02T00:00:00Z", "2026-05-04T00:00:00Z") == "5/2 ~ 5/4"


def test_format_period_returns_dash_when_missing():
    assert format_period(None, None) == "—"


def test_promo_type_color_known():
    assert promo_type_color("discount").startswith("#")


def test_promo_type_color_other_uses_neutral():
    c = promo_type_color("other")
    assert c.startswith("#")
```

- [ ] **Step 2: Run, FAIL**

`/Users/watcha/.local/bin/uv run pytest tests/builder/test_helpers.py -v` → ModuleNotFoundError.

- [ ] **Step 3: Implement helpers**

Create `builder/helpers.py`:

```python
"""Display helpers for the dashboard template."""

from __future__ import annotations

from datetime import datetime

DASH = "—"

_PROMO_COLORS = {
    "discount": "#ff8a65",
    "free": "#4facfe",
    "cashback": "#fbbf24",
    "curated": "#a78bfa",
    "subscription": "#4ade80",
    "other": "#94a3b8",
}


def dash_if_empty(value) -> str:
    """Return DASH for None / empty string, else stringified value."""
    if value is None or value == "":
        return DASH
    return str(value)


def format_genres(genres: list[str]) -> str:
    """Join genres with separator, or DASH if empty."""
    if not genres:
        return DASH
    return " · ".join(genres)


def format_period(start: str | None, end: str | None) -> str:
    """Format ISO datetimes as 'M/D ~ M/D' or DASH if both missing."""
    if not start and not end:
        return DASH

    def fmt(s: str | None) -> str:
        if not s:
            return "?"
        # Pydantic emits e.g. "2026-05-02T00:00:00Z" with Z suffix
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        return f"{dt.month}/{dt.day}"

    return f"{fmt(start)} ~ {fmt(end)}"


def promo_type_color(promo_type: str) -> str:
    """Return hex color for the promo type accent stripe."""
    return _PROMO_COLORS.get(promo_type, _PROMO_COLORS["other"])
```

- [ ] **Step 4: Run, PASS**

`/Users/watcha/.local/bin/uv run pytest tests/builder/test_helpers.py -v` → 9 PASS.

- [ ] **Step 5: Commit**

```bash
git add builder/helpers.py tests/builder/test_helpers.py
git commit -m "feat(builder): add display helpers for empty data and formatting"
```

---

## Task 4: Liquid Glass CSS

**Files:** Create `builder/static/style.css`

시안 v5의 CSS를 추출해 별도 파일로. Color/spacing tokens는 변수화.

- [ ] **Step 1: CSS 작성**

Create `/Users/watcha/Projects/2nd/builder/static/style.css` with this complete content:

```css
*, *::before, *::after { box-sizing: border-box; }

html, body {
  margin: 0; padding: 0;
  font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Display', 'Pretendard', system-ui, sans-serif;
  color: #fff;
  overflow-x: hidden;
}

body {
  background: linear-gradient(135deg, #0c0a1f 0%, #1c0e2e 35%, #2a0d28 65%, #0e1c2a 100%);
  background-attachment: fixed;
  min-height: 100vh;
  position: relative;
}

body::before {
  content: '';
  position: fixed;
  inset: 0;
  background:
    radial-gradient(ellipse 60% 40% at 12% 18%, rgba(255, 105, 180, 0.22), transparent 60%),
    radial-gradient(ellipse 50% 50% at 88% 82%, rgba(100, 200, 255, 0.20), transparent 60%),
    radial-gradient(ellipse 50% 50% at 50% 50%, rgba(180, 100, 255, 0.12), transparent 60%);
  pointer-events: none;
  z-index: 0;
  animation: float 20s ease-in-out infinite;
}

@keyframes float {
  0%, 100% { transform: translate(0, 0); }
  50% { transform: translate(-20px, 20px); }
}

.wrap {
  position: relative;
  z-index: 1;
  max-width: 1440px;
  margin: 0 auto;
  padding: 30px 24px 44px;
}

.glass {
  background: rgba(255, 255, 255, 0.06);
  backdrop-filter: blur(40px) saturate(180%);
  -webkit-backdrop-filter: blur(40px) saturate(180%);
  border: 1px solid rgba(255, 255, 255, 0.13);
  border-radius: 26px;
  box-shadow:
    0 10px 36px rgba(0, 0, 0, 0.35),
    inset 0 1px 0 rgba(255, 255, 255, 0.22),
    inset 0 -1px 0 rgba(0, 0, 0, 0.15);
  position: relative;
  overflow: hidden;
}

.glass::before {
  content: '';
  position: absolute;
  inset: 0;
  background: linear-gradient(180deg, rgba(255,255,255,0.08), transparent 40%);
  pointer-events: none;
  border-radius: inherit;
}

/* Header */
header.glass {
  padding: 22px 30px;
  margin-bottom: 16px;
  display: grid;
  grid-template-columns: 1fr auto 1fr;
  align-items: center;
  gap: 28px;
}
.h-left .label, .h-right .label, .label-small {
  font-size: 10px;
  color: rgba(255,255,255,0.55);
  letter-spacing: 0.16em;
  text-transform: uppercase;
  font-weight: 600;
}
.h-left .title {
  font-size: 25px;
  font-weight: 700;
  letter-spacing: -0.02em;
  background: linear-gradient(135deg, #ffffff, rgba(255,255,255,0.65));
  -webkit-background-clip: text;
  background-clip: text;
  -webkit-text-fill-color: transparent;
  margin-top: 4px;
}
.h-left .sub { font-size: 11px; color: rgba(255,255,255,0.45); margin-top: 5px; }
.h-center { display: flex; flex-direction: column; gap: 9px; align-items: center; }

.pill {
  background: rgba(255,255,255,0.10);
  border: 1px solid rgba(255,255,255,0.18);
  padding: 9px 18px;
  border-radius: 17px;
  font-size: 13.5px;
  color: #fff;
  cursor: pointer;
}
.pill .week-label { font-weight: 700; margin-right: 7px; color: #f8c8e0; }

.seg {
  display: flex;
  background: rgba(255,255,255,0.06);
  border: 1px solid rgba(255,255,255,0.13);
  border-radius: 15px;
  padding: 4px;
}
.seg-btn {
  padding: 6px 14px;
  font-size: 12px;
  font-weight: 600;
  color: rgba(255,255,255,0.6);
  border-radius: 11px;
  cursor: pointer;
  background: none;
  border: none;
}
.seg-btn.active {
  background: linear-gradient(135deg, rgba(240,147,251,0.35), rgba(79,172,254,0.35));
  color: #fff;
}

.h-right { display: flex; flex-direction: column; align-items: flex-end; gap: 7px; }

/* Grid of platform cards */
.grid {
  display: grid;
  grid-template-columns: repeat(5, 1fr);
  gap: 14px;
  margin-bottom: 16px;
}

.platform { padding: 22px 17px; }
.platform-head {
  display: flex; align-items: center; gap: 8px;
  margin-bottom: 16px; padding-bottom: 12px;
  border-bottom: 1px solid rgba(255,255,255,0.08);
}
.platform-dot { width: 10px; height: 10px; border-radius: 50%; box-shadow: 0 0 10px currentColor; }
.platform-ridi .platform-dot { background: #5a8dee; color: #5a8dee; }
.platform-tapas .platform-dot { background: #ff6b9d; color: #ff6b9d; }
.platform-tappytoon .platform-dot { background: #c4a3ff; color: #c4a3ff; }
.platform-lezhin_us .platform-dot { background: #ffa845; color: #ffa845; }
.platform-naver_series .platform-dot { background: #4ade80; color: #4ade80; }
.platform-name { font-size: 14.5px; font-weight: 700; }

.platform-unavailable {
  text-align: center;
  color: rgba(255,255,255,0.5);
  font-size: 12px;
  padding: 60px 10px;
}

.section { margin-bottom: 16px; }
.section:last-child { margin-bottom: 0; }
.section-title {
  font-size: 10px;
  color: rgba(255,255,255,0.5);
  text-transform: uppercase;
  letter-spacing: 0.14em;
  margin-bottom: 8px;
  display: flex; justify-content: space-between;
  font-weight: 600;
}
.count {
  background: rgba(255,255,255,0.08);
  padding: 1.5px 8px; border-radius: 8px;
  font-size: 10px; color: rgba(255,255,255,0.7);
}

.item {
  background: rgba(255, 255, 255, 0.04);
  border: 1px solid rgba(255, 255, 255, 0.08);
  padding: 10px 11px;
  border-radius: 11px;
  margin-bottom: 6px;
  display: flex; gap: 10px;
  transition: all 0.2s;
}
.item:hover { background: rgba(255, 255, 255, 0.09); border-color: rgba(255, 255, 255, 0.18); }

.item-content { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 5px; }
.item-row { display: flex; align-items: center; gap: 6px; }
.type-icon { font-size: 11px; opacity: 0.85; width: 14px; text-align: center; }
.rank { font-weight: 700; color: rgba(255,255,255,0.95); font-size: 12.5px; min-width: 16px; text-align: center; }
.item-title {
  flex: 1; font-size: 12px; color: rgba(255,255,255,0.92);
  text-decoration: none;
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
  border-bottom: 1px solid transparent;
  min-width: 0;
}
.item-title:hover { border-bottom-color: rgba(255,255,255,0.5); }
.item-title .en { color: rgba(255,255,255,0.55); font-size: 10.5px; font-weight: 400; }
.rank-change {
  font-size: 9px; padding: 2px 6px; border-radius: 5px; font-weight: 700;
}
.up { background: rgba(74, 222, 128, 0.18); color: #6ee7a4; border: 1px solid rgba(74, 222, 128, 0.3); }
.down { background: rgba(248, 113, 113, 0.18); color: #fca5a5; border: 1px solid rgba(248, 113, 113, 0.3); }
.new { background: rgba(250, 204, 21, 0.18); color: #fde047; border: 1px solid rgba(250, 204, 21, 0.3); }

.tags { display: flex; gap: 4px; flex-wrap: wrap; }
.tag {
  font-size: 9px; padding: 2px 7px;
  border-radius: 5px;
  background: rgba(255,255,255,0.07);
  color: rgba(255,255,255,0.65);
  border: 1px solid rgba(255,255,255,0.06);
}
.tag-empty { font-style: italic; opacity: 0.45; }

.item-poster {
  width: 44px;
  aspect-ratio: 2 / 3;
  border-radius: 6px;
  flex-shrink: 0;
  background: linear-gradient(135deg, #444, #222);
  background-size: cover;
  background-position: center;
  box-shadow: 0 2px 10px rgba(0,0,0,0.4);
}

/* Promotions */
.promo-item {
  background: rgba(255,255,255,0.04);
  border: 1px solid rgba(255,255,255,0.1);
  border-left: 3px solid var(--accent, #ff6b9d);
  padding: 10px 12px;
  border-radius: 10px;
  margin-bottom: 6px;
}
.promo-type {
  font-size: 9px; font-weight: 700;
  text-transform: uppercase; letter-spacing: 0.08em;
  color: var(--accent);
  margin-bottom: 4px;
}
.promo-title { font-weight: 700; font-size: 11.5px; color: #fff; margin-bottom: 4px; }
.promo-period { font-size: 9.5px; color: rgba(255,255,255,0.55); }

/* Hidden state for content type filter */
.hide-comic .item-row[data-type="webcomic"],
.hide-novel .item-row[data-type="webnovel"] {
  display: none;
}
.hide-comic [data-type-section="webcomic"],
.hide-novel [data-type-section="webnovel"] {
  display: none;
}

/* Memo */
.memo.glass { padding: 24px 30px; }
.memo-head {
  display: flex; align-items: center; justify-content: space-between;
  margin-bottom: 14px; gap: 14px;
}
.memo-content {
  color: rgba(255,255,255,0.85);
  font-size: 14.5px; line-height: 1.7;
  font-weight: 300;
}
.memo-empty {
  color: rgba(255,255,255,0.4);
  font-style: italic;
}
```

- [ ] **Step 2: 커밋** (테스트는 빌드 후 통합 검증으로)

```bash
git add builder/static/style.css
git commit -m "feat(builder): add Liquid Glass CSS"
```

---

## Task 5: 인터랙션 JS

**Files:** Create `builder/static/app.js`

- [ ] **Step 1: JS 작성**

Create `builder/static/app.js`:

```javascript
// Content type filter (전체 / 웹코믹 / 웹소설)
function setupTypeFilter() {
  const buttons = document.querySelectorAll('.seg-btn[data-type-filter]');
  const grid = document.querySelector('.grid');
  if (!grid) return;
  buttons.forEach(btn => {
    btn.addEventListener('click', () => {
      buttons.forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      const v = btn.dataset.typeFilter;
      grid.classList.remove('hide-comic', 'hide-novel');
      if (v === 'webcomic') grid.classList.add('hide-novel');
      if (v === 'webnovel') grid.classList.add('hide-comic');
    });
  });
}

// "+N개 펼치기" toggles
function setupExpand() {
  document.querySelectorAll('.more').forEach(btn => {
    btn.addEventListener('click', () => {
      const section = btn.closest('.section');
      if (!section) return;
      section.querySelectorAll('.item.hidden-extra').forEach(it => it.classList.remove('hidden-extra'));
      btn.style.display = 'none';
    });
  });
}

document.addEventListener('DOMContentLoaded', () => {
  setupTypeFilter();
  setupExpand();
});
```

- [ ] **Step 2: 커밋**

```bash
git add builder/static/app.js
git commit -m "feat(builder): add interaction JS for filter and expand"
```

---

## Task 6: Jinja2 템플릿

**Files:** Create `builder/templates/dashboard.html`

시안 v5의 HTML 구조를 그대로 가져오되, 데이터는 Jinja2 변수로 치환. 빈 값은 `dash_if_empty` 사용.

- [ ] **Step 1: 템플릿 작성**

Create `/Users/watcha/Projects/2nd/builder/templates/dashboard.html`:

```html
<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<meta name="robots" content="noindex, nofollow" />
<title>웹툰·웹소설 트렌드 — {{ week }}</title>
<link rel="stylesheet" href="static/style.css" />
</head>
<body>
<div class="wrap">

  <header class="glass">
    <div class="h-left">
      <div class="label">Weekly Trend Pulse</div>
      <div class="title">웹툰·웹소설 트렌드</div>
      <div class="sub">{{ week }} · 5개 플랫폼 (현재 데이터: tapas만 활성)</div>
    </div>
    <div class="h-center">
      <div class="pill"><span class="week-label">{{ week }}</span></div>
      <div class="seg">
        <button class="seg-btn active" data-type-filter="all">전체</button>
        <button class="seg-btn" data-type-filter="webcomic">🎨 웹코믹</button>
        <button class="seg-btn" data-type-filter="webnovel">📖 웹소설</button>
      </div>
    </div>
    <div class="h-right">
      <div class="label">최근 4주 장르 변화</div>
      <div class="label-small" style="opacity:0.4">Plan 4에서 활성화</div>
    </div>
  </header>

  <div class="grid">
    {% for platform_key, platform_data in platforms.items() %}
    <div class="glass platform platform-{{ platform_key }}">
      <div class="platform-head">
        <span class="platform-dot"></span>
        <span class="platform-name">{{ platform_display_names[platform_key] }}</span>
      </div>

      {% if not platform_data.available %}
        <div class="platform-unavailable">
          준비 중<br/><span style="font-size:10px">(Plan 3에서 추가)</span>
        </div>
      {% else %}
        {# New releases — combine webcomic + webnovel #}
        <div class="section">
          <div class="section-title">
            <span>📅 신작</span>
            <span class="count">{{ platform_data.webcomic.new_releases|length + platform_data.webnovel.new_releases|length }}</span>
          </div>
          {% set combined_new = (platform_data.webcomic.new_releases[:2] + platform_data.webnovel.new_releases[:2])[:4] %}
          {% for it in combined_new %}
            {% set ctype = 'webcomic' if it in platform_data.webcomic.new_releases else 'webnovel' %}
            <div class="item" data-type-section="{{ ctype }}">
              <div class="item-content">
                <div class="item-row" data-type="{{ ctype }}">
                  <span class="type-icon">{{ '🎨' if ctype == 'webcomic' else '📖' }}</span>
                  <a class="item-title" href="{{ it.url }}" target="_blank" rel="noopener">
                    {% if it.title_ko %}{{ it.title_ko }}{% if it.title_en %} <span class="en">({{ it.title_en }})</span>{% endif %}
                    {% else %}<span class="en">{{ it.title_en }}</span>{% endif %}
                  </a>
                </div>
                <div class="tags">
                  {% if it.genres %}
                    {% for g in it.genres %}<span class="tag">{{ g }}</span>{% endfor %}
                  {% else %}
                    <span class="tag tag-empty">장르 —</span>
                  {% endif %}
                </div>
              </div>
              <div class="item-poster" style="background-image: url('{{ it.thumbnail_url }}')"></div>
            </div>
          {% endfor %}
          {% set total_new = platform_data.webcomic.new_releases|length + platform_data.webnovel.new_releases|length %}
          {% if total_new > combined_new|length %}
            <div class="more">+{{ total_new - combined_new|length }}개 펼치기</div>
          {% endif %}
        </div>

        {# Top rankings — limit to top 5 each, show interleaved #}
        <div class="section">
          <div class="section-title"><span>🏆 TOP 10</span></div>
          {% set combined_top = (platform_data.webcomic.top_rankings[:3] + platform_data.webnovel.top_rankings[:3])[:6] %}
          {% for it in combined_top %}
            {% set ctype = 'webcomic' if it in platform_data.webcomic.top_rankings else 'webnovel' %}
            <div class="item" data-type-section="{{ ctype }}">
              <div class="item-content">
                <div class="item-row" data-type="{{ ctype }}">
                  <span class="type-icon">{{ '🎨' if ctype == 'webcomic' else '📖' }}</span>
                  <span class="rank">{{ it.rank }}</span>
                  <a class="item-title" href="{{ it.url }}" target="_blank" rel="noopener">
                    {% if it.title_ko %}{{ it.title_ko }}{% if it.title_en %} <span class="en">({{ it.title_en }})</span>{% endif %}
                    {% else %}<span class="en">{{ it.title_en }}</span>{% endif %}
                  </a>
                  {% if it.prev_rank is none %}
                    <span class="rank-change new">NEW</span>
                  {% elif (it.prev_rank - it.rank) > 0 %}
                    <span class="rank-change up">↑{{ it.prev_rank - it.rank }}</span>
                  {% elif (it.prev_rank - it.rank) < 0 %}
                    <span class="rank-change down">↓{{ it.rank - it.prev_rank }}</span>
                  {% endif %}
                </div>
                <div class="tags">
                  {% if it.genres %}
                    {% for g in it.genres %}<span class="tag">{{ g }}</span>{% endfor %}
                  {% else %}
                    <span class="tag tag-empty">장르 —</span>
                  {% endif %}
                </div>
              </div>
              <div class="item-poster" style="background-image: url('{{ it.thumbnail_url }}')"></div>
            </div>
          {% endfor %}
        </div>

        {# Promotions — show all, color by promo_type #}
        <div class="section">
          <div class="section-title">
            <span>🎯 프로모션</span>
            <span class="count">{{ platform_data.webcomic.promotions|length + platform_data.webnovel.promotions|length }}</span>
          </div>
          {% set combined_promo = platform_data.webcomic.promotions + platform_data.webnovel.promotions %}
          {% for promo in combined_promo %}
          <div class="promo-item" style="--accent: {{ promo_type_color(promo.promo_type) }}">
            <div class="promo-type">{{ promo.promo_type }}</div>
            <div class="promo-title">{{ promo.title }}</div>
            <div class="promo-period">{{ format_period(promo.period_start, promo.period_end) }}</div>
          </div>
          {% else %}
          <div class="memo-empty" style="font-size:11px;padding:8px 0;">프로모션 정보 없음</div>
          {% endfor %}
        </div>
      {% endif %}
    </div>
    {% endfor %}
  </div>

  <div class="memo glass">
    <div class="memo-head">
      <div>
        <div class="label-small">💭 {{ week }} 인사이트 메모</div>
      </div>
    </div>
    <div class="memo-content memo-empty">
      AI 인사이트 자동 생성은 Plan 4에서 활성화됩니다. 지금은 빈 슬롯이에요.
    </div>
  </div>

</div>
<script src="static/app.js"></script>
</body>
</html>
```

- [ ] **Step 2: 커밋**

```bash
git add builder/templates/dashboard.html
git commit -m "feat(builder): add Jinja2 dashboard template (Liquid Glass v5)"
```

---

## Task 7: 렌더 함수

**Files:** Create `builder/render.py`, `tests/builder/test_render.py`

- [ ] **Step 1: Failing test**

Create `tests/builder/test_render.py`:

```python
from pathlib import Path

from builder.render import render_dashboard


def _minimal_week_data(week="2026-W18"):
    return {
        "week": week,
        "platforms": {
            "ridi": {"available": False},
            "tapas": {
                "available": True,
                "webcomic": {
                    "meta": {"item_counts": {"new_releases": 1, "top_rankings": 1, "promotions": 0}},
                    "new_releases": [{
                        "title_ko": None, "title_en": "Sample Comic",
                        "author": None, "genres": [],
                        "url": "https://tapas.io/series/1",
                        "thumbnail_url": "https://example.com/t.jpg",
                        "published_at": "2026-05-03T00:00:00Z",
                    }],
                    "top_rankings": [{
                        "rank": 1, "prev_rank": None,
                        "title_ko": None, "title_en": "Top Comic",
                        "author": None, "genres": [],
                        "url": "https://tapas.io/series/2",
                        "thumbnail_url": "https://example.com/t.jpg",
                        "view_count": None, "rating": None,
                    }],
                    "promotions": [],
                },
                "webnovel": {
                    "meta": {"item_counts": {"new_releases": 0, "top_rankings": 0, "promotions": 0}},
                    "new_releases": [], "top_rankings": [], "promotions": [],
                },
            },
            "tappytoon": {"available": False},
            "lezhin_us": {"available": False},
            "naver_series": {"available": False},
        },
    }


def test_render_returns_html_with_doctype():
    html = render_dashboard(_minimal_week_data())
    assert html.startswith("<!DOCTYPE html>")


def test_render_includes_week_label():
    html = render_dashboard(_minimal_week_data("2026-W18"))
    assert "2026-W18" in html


def test_render_shows_unavailable_for_missing_platforms():
    html = render_dashboard(_minimal_week_data())
    assert "준비 중" in html


def test_render_includes_real_titles():
    html = render_dashboard(_minimal_week_data())
    assert "Sample Comic" in html
    assert "Top Comic" in html


def test_render_shows_dash_for_empty_genres():
    html = render_dashboard(_minimal_week_data())
    # "장르 —" 표기 확인
    assert "장르 —" in html


def test_render_shows_no_promotions_message_when_empty():
    html = render_dashboard(_minimal_week_data())
    assert "프로모션 정보 없음" in html
```

- [ ] **Step 2: Run, FAIL**

`/Users/watcha/.local/bin/uv run pytest tests/builder/test_render.py -v` → ModuleNotFoundError.

- [ ] **Step 3: Implement render**

Create `builder/render.py`:

```python
"""Render the dashboard HTML from week-aggregated data."""

from __future__ import annotations

from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from builder.helpers import dash_if_empty, format_genres, format_period, promo_type_color

PLATFORM_DISPLAY_NAMES = {
    "ridi": "리디",
    "tapas": "타파스",
    "tappytoon": "태피툰",
    "lezhin_us": "레진 US",
    "naver_series": "네이버시리즈",
}

_TEMPLATE_DIR = Path(__file__).parent / "templates"


def _make_env() -> Environment:
    env = Environment(
        loader=FileSystemLoader(_TEMPLATE_DIR),
        autoescape=select_autoescape(["html"]),
        trim_blocks=True,
        lstrip_blocks=True,
    )
    env.globals["dash_if_empty"] = dash_if_empty
    env.globals["format_genres"] = format_genres
    env.globals["format_period"] = format_period
    env.globals["promo_type_color"] = promo_type_color
    env.globals["platform_display_names"] = PLATFORM_DISPLAY_NAMES
    return env


def render_dashboard(week_data: dict) -> str:
    env = _make_env()
    template = env.get_template("dashboard.html")
    return template.render(**week_data)
```

- [ ] **Step 4: Run, PASS**

`/Users/watcha/.local/bin/uv run pytest tests/builder/test_render.py -v` → 6 PASS.

- [ ] **Step 5: 커밋**

```bash
git add builder/render.py tests/builder/test_render.py
git commit -m "feat(builder): add Jinja2 render function with helpers exposed"
```

---

## Task 8: 빌드 진입점 + CLI

**Files:** Create `builder/build.py`, `builder/__main__.py`

- [ ] **Step 1: build.py**

Create `builder/build.py`:

```python
"""Orchestrate full build: load data → render template → write static site."""

from __future__ import annotations

import shutil
from pathlib import Path

from builder.load import load_week
from builder.render import render_dashboard

_STATIC_DIR = Path(__file__).parent / "static"


def build(data_root: Path, out_dir: Path, week: str) -> Path:
    """Build the dashboard for one week. Returns the index.html path."""
    week_data = load_week(data_root, week)
    html = render_dashboard(week_data)

    out_dir.mkdir(parents=True, exist_ok=True)
    index = out_dir / "index.html"
    index.write_text(html, encoding="utf-8")

    # Copy static assets
    target_static = out_dir / "static"
    if target_static.exists():
        shutil.rmtree(target_static)
    shutil.copytree(_STATIC_DIR, target_static)

    # robots.txt to discourage indexing
    (out_dir / "robots.txt").write_text("User-agent: *\nDisallow: /\n", encoding="utf-8")

    return index
```

- [ ] **Step 2: CLI**

Create `builder/__main__.py`:

```python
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
```

- [ ] **Step 3: 임포트 검증**

```bash
/Users/watcha/.local/bin/uv run python -c "from builder.build import build; print('OK')"
/Users/watcha/.local/bin/uv run python -m builder --help
```

- [ ] **Step 4: 커밋**

```bash
git add builder/build.py builder/__main__.py
git commit -m "feat(builder): add build orchestrator and CLI entry"
```

---

## Task 9: 라이브 빌드 + 결과 확인

- [ ] **Step 1: 빌드**

```bash
cd /Users/watcha/Projects/2nd
/Users/watcha/.local/bin/uv run python -m builder --week 2026-W18 --data-dir data --out docs
```

Expected: `Built: docs/index.html`

- [ ] **Step 2: 파일 확인**

```bash
ls -la docs/
ls docs/static/
wc -l docs/index.html
```

Expected: `index.html`, `static/`, `robots.txt`. HTML이 200+ 줄.

- [ ] **Step 3: 브라우저로 열어보기**

```bash
open docs/index.html
```

(macOS에서 기본 브라우저로 열림)

확인 사항:
- [ ] Liquid Glass 분위기(반투명 + 그라데이션 배경)가 보임
- [ ] 5개 플랫폼 카드가 가로로 나란히
- [ ] tapas만 데이터 있고, 다른 4개는 "준비 중" 표시
- [ ] tapas 신작 4개, TOP 6개, 프로모션 7개 노출
- [ ] 장르 자리에 `장르 —` 대시 표시
- [ ] 작품 제목 클릭하면 새 탭에서 tapas.io 열림
- [ ] 상단 토글 [전체|🎨|📖] 클릭 시 필터링 동작
- [ ] 메모 자리에 "Plan 4에서 활성화" 안내

문제 발견 시 — CSS/JS 어디 깨졌는지 메모해서 보고. 컨트롤러가 후속 fix.

- [ ] **Step 4: 결과물 커밋**

```bash
git add docs/
git commit -m "feat(builder): build initial dashboard for 2026-W18 (tapas-only)"
```

---

## Task 10: 전체 검증 + 문서 갱신

- [ ] **Step 1: 모든 테스트**

```bash
/Users/watcha/.local/bin/uv run pytest -v
```

Expected: ≥ 39 pass (Plan 1의 24 + Plan 2의 15)

- [ ] **Step 2: 린트**

```bash
/Users/watcha/.local/bin/uv run ruff check . && /Users/watcha/.local/bin/uv run ruff format --check .
```

Expected: 깨끗.

- [ ] **Step 3: README 갱신** (Plan 2 항목 체크)

Modify `README.md`: Plan 2 라인을 `[x]`로 표시. 사용법 섹션에 빌더 명령 추가:

```markdown
# 대시보드 빌드
uv run python -m builder --week 2026-W18 --data-dir data --out docs
```

- [ ] **Step 4: CLAUDE.md 갱신**

Modify `CLAUDE.md`: "다음 단계" 섹션에서 Plan 2를 완료로 옮기고 Plan 3을 강조.

- [ ] **Step 5: 최종 커밋**

```bash
git add README.md CLAUDE.md
git commit -m "docs: update progress for Plan 2 completion"
```

---

## 완료 정의 (Definition of Done)

- 모든 unit 테스트 통과 (39+)
- ruff 깨끗
- `python -m builder --week 2026-W18 --data-dir data --out docs` 명령 성공
- `docs/index.html` 브라우저에서 열림
- tapas 카드에 실데이터, 나머지 4개는 "준비 중" 표시
- 빈 데이터(`장르`, `별점` 등)는 `—` 또는 "없음"으로 깔끔하게 표시
- 콘텐츠 타입 토글, 작품 링크 클릭, 펼치기 모두 작동

이후 Plan 3(나머지 4개 크롤러 + Pages 배포)로 진행 가능.
