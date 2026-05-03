# 프로젝트 협업 메모

## 사용자 정보
- 콘텐츠 프로모션 MD (개발 경험 없음)
- 한국어로만 소통, 비개발자 눈높이로 설명

## 기술 스택
- Python 3.12 + uv (`uv run` 으로 모든 명령 실행)
- Playwright (Chromium) — SPA 크롤링
- BeautifulSoup4 + lxml — HTML 파싱
- Pydantic v2 — 스키마 검증 (HttpUrl, extra="forbid")
- pytest + pytest-asyncio — 테스트
- ruff — 린트/포맷

## 작업 규칙
- 모든 변경은 작은 단위 커밋
- 새 크롤러 추가 시 fixture 기반 단위 테스트 → 라이브 검증 순서
- `data/`, `notes/`, `docs/` 는 자동 생성/갱신되지만 git에 커밋 (시계열 누적 목적)
- 모든 import는 파일 상단에 (E402 회피)
- `Co-Authored-By` 라인은 커밋 메시지에 절대 포함하지 않음
- `--no-verify`로 hook 우회 금지

## 다음 단계
- ✅ Plan 2 완료: 빌더 + Liquid Glass 대시보드 (`uv run python -m builder --week 2026-W18 --data-dir data --out docs`로 빌드)
- Plan 3 (다음): 나머지 4개 크롤러 (리디·태피툰·레진US·네이버시리즈) + GitHub Pages 배포
- Plan 4: AI 인사이트 + GitHub Actions cron 자동화

## Plan 2 빌더 메모
- Jinja2 템플릿: `builder/templates/dashboard.html`
- 빈 데이터 표기: `dash_if_empty`/`format_genres`가 `—`로 통일
- 템플릿이 콘텐츠 타입별 데이터를 합쳐 표시 (webcomic[:3] + webnovel[:3] 등)
- 미가용 플랫폼은 "준비 중" 메시지로 자동 처리
- JS 토글: `seg-btn[data-type-filter]`이 `.grid` 클래스를 토글

## 타파스 크롤러 메모 (Plan 1에서 발견된 사항)
- URL 패턴: `/menu/1/subtab/{4=NEW, 3=POPULAR}?category=COMIC|NOVEL` (`?browse=` 쿼리 무효)
- 목록 카드는 작가/장르/발매일/별점이 노출 안 됨 → `published_at`은 크롤링 시각으로 placeholder 처리
- 이벤트(`/events`)는 개별 URL이 없어 모든 프로모션이 동일 URL을 가리킴
- SPA 처리 패턴: `domcontentloaded` + `wait_for_selector('a[href^="/series/"]')` + 4번 스크롤

## 설계 근거
- 자세한 내용은 `specs/2026-05-02-webtoon-trend-dashboard-design.md` 참고
- 구현 계획은 `plans/2026-05-02-plan1-skeleton-and-tapas-crawler.md` 참고
