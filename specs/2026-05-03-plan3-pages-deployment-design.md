# Plan 3 — GitHub Pages 배포 설계

| 항목 | 내용 |
|------|------|
| 작성일 | 2026-05-03 |
| 대상 사용자 | 콘텐츠 프로모션 MD (개인용 도구) |
| 상태 | 1차 설계 확정 (브레인스토밍 산출물) |
| 선행 | Plan 1 (타파스 크롤러), Plan 2 (빌더 + Liquid Glass 대시보드) |

---

## 1. 목적

현재 로컬에 머물러 있는 `docs/index.html` 대시보드를 인터넷에 공개해, 매주 사용자가 한 URL만 열면 직전 주 트렌드를 바로 확인할 수 있게 만든다. 설계 문서(`specs/2026-05-02-webtoon-trend-dashboard-design.md` §9)와 같은 호스팅 방침을 유지하되, **"최소 동작" 단위**로 분리해 빠르게 라이브 환경을 확보하는 것이 핵심이다.

## 2. 범위

### 2.1 Plan 3에 포함

- GitHub 저장소 생성 + 첫 push
- GitHub Pages 활성화 (`main` 브랜치 `/docs` 폴더 소스)
- `robots.txt` + `<meta name="robots">` 동작 라이브 검증 (이미 구현됨, 동작 확인만)
- `README.md`에 라이브 URL + 매주 갱신 절차 추가
- `CLAUDE.md` 갱신 (다음 세션 Claude를 위한 메모)

### 2.2 Plan 3에서 명시적으로 제외

- 나머지 4개 크롤러(리디·태피툰·레진US·네이버시리즈) → 이후 Plan에서 1개씩 별도 진행
- AI 인사이트 (Claude Haiku 4.5 API) → 이후 Plan
- GitHub Actions 자동 빌드 / cron → 이후 Plan
- 주차별 archive 다중 페이지 → 사용자 요청 시점에 별도 결정 (현재는 단일 주차로 충분)
- 커스텀 도메인 → 기본 `*.github.io` URL 사용

## 3. 배경 결정 (브레인스토밍 결과)

| 결정 항목 | 선택 | 이유 |
|---|---|---|
| 빌드 위치 | 로컬 (`uv run python -m builder ...`) | Plan 4 cron 도입 전까지 단순함 우선. Actions 비용 0 |
| Pages 소스 모드 | `main` 브랜치 + `/docs` 폴더 | 현재 폴더 구조 그대로. 코드/데이터/사이트가 한 history에 누적 |
| 저장소 가시성 | Public | GitHub Pages 무료. `robots.txt`로 검색엔진 차단되어 URL 직접 모르면 접근 어려움 |
| 저장소 이름 | `webtoon-trend-dashboard` | `pyproject.toml`·`README.md`와 일치 |
| 첫 push 도구 | `gh` CLI 우선, 없으면 웹 UI 폴백 | 비개발자 사용자 친화적 |

## 4. 아키텍처

```
┌──────────────────────────────────────────┐
│  사용자 컴퓨터 (로컬)                       │
│   └─ uv run python -m builder            │
│      → docs/index.html 갱신              │
└──────────────────────────────────────────┘
              │  git add data/ docs/
              │  git commit
              │  git push
              ▼
┌──────────────────────────────────────────┐
│  GitHub: <user>/webtoon-trend-dashboard  │
│   (public, branch: main)                 │
└──────────────────────────────────────────┘
              │  Pages 자동 빌드 (1~3분)
              ▼
┌──────────────────────────────────────────┐
│  https://<user>.github.io/               │
│   webtoon-trend-dashboard/               │
│   (검색엔진 차단)                          │
└──────────────────────────────────────────┘
```

새로 작성하는 코드는 거의 없다. 운영 절차 + 한 번의 GitHub Pages 설정 + README/CLAUDE.md 업데이트가 전부.

## 5. 태스크 단위 (Plan 문서에서 상세 분해)

| # | 태스크 | 검증 방법 |
|---|---|---|
| 1 | GitHub repo 생성 (`gh repo create webtoon-trend-dashboard --public --source=. --remote=origin`) — `gh` 미설치 시 웹 UI 폴백 가이드 제공 | `gh repo view` 출력 |
| 2 | `docs/.nojekyll` 빈 파일 추가 — Jekyll 처리 회피용 안전장치 (Pages가 `_`로 시작하는 파일/폴더를 무시하지 않게). 함께 커밋 | `ls docs/.nojekyll` |
| 3 | 원격 연결 + 첫 push (`git push -u origin main`) | `git remote -v`, GitHub 웹에서 코드 보임 |
| 4 | Pages 활성화 (Settings → Pages → Source: `main` `/docs`) — 사용자 직접 웹 UI에서 수행, 단계별 가이드 제공 | Pages 탭 "Your site is live at..." 표시 |
| 5 | 라이브 URL 검증 — 브라우저로 접속해 다크 테마 + 타파스 카드 + 4개 "준비 중" 정상 표시 | 200 응답 + 시각 확인 |
| 6 | `robots.txt` 검증 — `curl <pages-url>/robots.txt` → `Disallow: /` 응답 확인 | curl 출력 |
| 7 | `README.md` 업데이트 — `## 라이브 URL` 섹션 + 매주 갱신 절차 문서화 | 파일 diff |
| 8 | `CLAUDE.md` 갱신 — 라이브 URL과 절차를 다음 세션 Claude에게 전달 | 파일 diff |
| 9 | 최종 검수 — 43 테스트 통과 + ruff clean + working tree clean | `uv run pytest -v && uv run ruff check . && git status` |

총 9태스크, 새 코드 거의 없음, 라이브 검증 위주. 예상 작업 시간 1~1.5시간 (대부분 GitHub UI 조작 + Pages 첫 빌드 대기).

## 6. 데이터 흐름 (반복 사용 시)

매주 사용자가 따라야 할 워크플로우. Plan 8(Actions cron) 도입 전까지 수동.

1. **크롤링** (현재는 타파스만):
   ```bash
   uv run python -m crawlers --platform tapas --type webcomic --data-dir data
   uv run python -m crawlers --platform tapas --type webnovel --data-dir data
   ```
2. **빌드**:
   ```bash
   uv run python -m builder --week <YYYY-Www> --data-dir data --out docs
   ```
3. **커밋 + push**:
   ```bash
   git add data/ docs/
   git commit -m "data: refresh <week>"
   git push
   ```
4. 1~3분 후 라이브 URL에서 갱신 확인.

향후 Plan 8(cron)이 도입되면 1~3번이 GitHub Actions에서 자동 실행되고 사용자는 결과만 확인한다.

## 7. 에러 / 엣지 케이스

| 케이스 | 대응 |
|---|---|
| `gh` CLI 미설치 | 웹 UI로 repo 생성하는 단계별 폴백 가이드(README + Plan 문서에 명시) |
| Pages 첫 빌드 5~10분 지연 | 정상 동작. README에 "처음엔 기다려야 한다" 안내 |
| 검색엔진 차단 미작동 | `<meta name="robots">` + `docs/robots.txt` 이중 안전장치 (둘 다 이미 구현). |
| Jekyll이 `_`로 시작하는 파일 무시 | Task 2에서 `docs/.nojekyll` 빈 파일 추가로 사전 차단 |
| 사용자가 빌드 안 한 상태로 push | `docs/index.html`이 단일 self-contained 파일이라 영향 없음. 단, `data/` 갱신 후 `builder` 실행을 잊으면 사이트가 옛 데이터로 머무름 → README 절차에 명시 |
| 동료에게 공유 | repo URL 또는 Pages URL 직접 전달. 검색엔진엔 안 잡힘 |
| 사용자가 commit 메시지에 `Co-Authored-By` 포함 | `CLAUDE.md`에 이미 금지 규칙 있음. 새 작업도 동일 규칙 준수 |

## 8. 테스트 및 검증

### 8.1 자동 테스트
- 새 단위 테스트 추가 없음 (배포는 일회성 작업, Pages 자체가 검증 대상).
- 회귀 방지: 기존 43 테스트(P1 24 + P2 19) 통과 유지 + `ruff check`/`ruff format --check` 통과 유지.

### 8.2 라이브 검증 (Task 5·6)
- 브라우저: `https://<user>.github.io/webtoon-trend-dashboard/` 접속, Liquid Glass 다크 테마 + 타파스 카드 + 4개 플랫폼 "준비 중" 메시지 시각 확인.
- `curl -s https://<user>.github.io/webtoon-trend-dashboard/robots.txt` → `User-agent: *\nDisallow: /` 응답 확인.
- 페이지 소스 보기로 `<meta name="robots" content="noindex, nofollow" />` 헤드에 존재 확인.

## 9. Plan 4 연결 지점

Plan 4(첫 추가 크롤러 — 태피툰 또는 네이버시리즈, 시작 시 결정)는 다음을 전제로 시작:

- 라이브 URL 동작 중
- `README.md`에 매주 갱신 절차 문서화 완료
- 새 크롤러 추가 시 `crawlers/__main__.py`의 `_PLATFORMS` 딕셔너리 한 줄 추가만으로 빌더가 자동 인식
- `data/{week}/{platform}/{type}/*.json`이 채워지면 빌더가 자동으로 "준비 중" 자리에 실데이터 표시

## 10. 미해결 / 향후 결정

- **첫 추가 플랫폼 선택**: 태피툰(영문 SPA, 타파스와 가장 유사 → 패턴 재사용 빠름) vs 네이버시리즈(한국어 + 메타데이터 풍부 → 데이터 품질 좋음) — Plan 4 시작 시 결정.
- **Actions 자동 빌드 도입 시점**: Plan 7(AI 인사이트) 또는 Plan 8(cron)과 묶어서 결정. Plan 3에선 손대지 않음.

## 11. 다음 단계

이 설계가 사용자 승인되면 `superpowers:writing-plans` 스킬로 **구현 계획서**(`plans/2026-05-03-plan3-pages-deployment.md`)를 별도 작성. Plan 문서는 위 §5 태스크 단위를 단계별 명령·검증·커밋 메시지까지 포함해 풀어서 기록한다.
