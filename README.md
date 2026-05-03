# 웹툰·웹소설 트렌드 대시보드

5개 플랫폼(리디·타파스·태피툰·레진US·네이버시리즈)의 주간 트렌드를 자동으로 수집해 한 화면에서 비교하는 개인용 대시보드.

## 라이브 URL

https://jinkyeongchoi.github.io/webtoon-trend-dashboard/

> 검색엔진 차단(`robots.txt` + `<meta name="robots">`) 적용. URL을 직접 아는 사람만 접근 가능. 첫 배포 직후 1~3분간 404가 보일 수 있음 — 그때는 5~10분 기다려주세요.

## 매주 갱신 절차 (수동 — Plan 8 cron 도입 전까지)

````bash
# 1. 크롤링 (현재는 타파스만)
/Users/watcha/.local/bin/uv run python -m crawlers --platform tapas --type webcomic --data-dir data
/Users/watcha/.local/bin/uv run python -m crawlers --platform tapas --type webnovel --data-dir data

# 2. 대시보드 빌드 (주차는 ISO week 형식)
/Users/watcha/.local/bin/uv run python -m builder --week 2026-W18 --data-dir data --out docs

# 3. 커밋 + push
git add data/ docs/
git commit -m "data: refresh 2026-W18"
git push
````

push 후 1~3분이면 라이브 URL이 갱신됩니다. 캐시가 남아있으면 강제 새로고침(Cmd+Shift+R).

## 현재 상태

- [x] Plan 1: 프로젝트 골격 + 타파스 크롤러
- [x] Plan 2: 정적 빌더 + Liquid Glass 대시보드
- [x] Plan 3: GitHub Pages 배포
- [ ] Plan 4: 첫 추가 크롤러 (태피툰 또는 네이버시리즈)
- [ ] Plan 5·6·7: 나머지 크롤러 + AI 인사이트
- [ ] Plan 8: GitHub Actions cron 자동화

## 사용법

```bash
# 의존성 설치 (Python 3.12 필요, uv가 설치)
uv sync && uv run playwright install chromium

# 크롤러 실행
uv run python -m crawlers --platform tapas --type webcomic --data-dir data
uv run python -m crawlers --platform tapas --type webnovel --data-dir data

# 대시보드 빌드
uv run python -m builder --week 2026-W18 --data-dir data --out docs

# 대시보드 보기 (macOS)
open docs/index.html

# 테스트
uv run pytest -v

# 린트
uv run ruff check .
```

## 구조

- `specs/` — 설계 문서
- `plans/` — 구현 계획서 (단계별)
- `crawlers/` — 플랫폼별 크롤러
- `data/` — 주차별 수집 데이터 (자동 누적)
- `tests/` — 단위 테스트 + HTML fixtures

## 라이센스/이용약관

이 도구는 콘텐츠 프로모션 MD의 개인 트렌드 모니터링 용도로 만들어졌습니다. 각 플랫폼의 robots.txt와 ToS를 존중하며, 요청 간 2초 이상 지연을 두고 폴리트하게 작동합니다.
