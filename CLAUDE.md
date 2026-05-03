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
- ✅ Plan 2 완료: 빌더 + Liquid Glass 대시보드
- ✅ Plan 3 완료: GitHub Pages 배포 (라이브 URL: https://jinkyeongchoi.github.io/webtoon-trend-dashboard/)
- Plan 4 (다음): 첫 추가 크롤러 1개 (태피툰 또는 네이버시리즈, 시작 시 결정)
- Plan 5·6·7: 나머지 크롤러 + AI 인사이트
- Plan 8: GitHub Actions cron 자동화

## 매주 운영 (Plan 8 cron 도입 전까지 수동)

````bash
/Users/watcha/.local/bin/uv run python -m crawlers --platform tapas --type webcomic --data-dir data
/Users/watcha/.local/bin/uv run python -m crawlers --platform tapas --type webnovel --data-dir data
/Users/watcha/.local/bin/uv run python -m builder --week <YYYY-Www> --data-dir data --out docs
git add data/ docs/ && git commit -m "data: refresh <YYYY-Www>" && git push
````

push 1~3분 후 라이브 URL 갱신.

## Plan 3 메모 (2026-05-03 완료)
- GitHub repo: `jinkyeongchoi/webtoon-trend-dashboard` (public)
- Pages 소스: `main` 브랜치 `/docs` 폴더 + `docs/.nojekyll` 안전장치
- 첫 push는 macOS Terminal.app에서 수동 인증(PAT) 필요했음. 이후엔 macOS Keychain 캐시로 비대화 push 가능
- `gh` CLI는 미설치 — Plan 3 자동화는 웹 UI + curl로 대체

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
