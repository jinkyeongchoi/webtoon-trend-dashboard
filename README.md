# 웹툰·웹소설 트렌드 대시보드

5개 플랫폼(리디·타파스·태피툰·레진US·네이버시리즈)의 주간 트렌드를 자동으로 수집해 한 화면에서 비교하는 개인용 대시보드.

## 현재 상태 (Plan 1 완료)

- [x] 프로젝트 골격 (uv, ruff, pytest)
- [x] Pydantic 스키마
- [x] 베이스 크롤러 인터페이스
- [x] 타파스 크롤러 (신작 / TOP 10 / 프로모션) — 라이브 검증 완료
- [x] 정적 빌더 + 대시보드 (Plan 2)
- [ ] 나머지 플랫폼 4곳 + Pages 배포 (Plan 3)
- [ ] AI 인사이트 + GitHub Actions 자동화 (Plan 4)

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
