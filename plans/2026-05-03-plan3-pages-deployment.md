# Plan 3: GitHub Pages 배포 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 현재 로컬에 있는 `docs/index.html` 대시보드를 GitHub Pages에 공개해, 매주 한 URL만 열면 트렌드를 바로 확인할 수 있는 라이브 환경을 구축한다.

**Architecture:**
- 새 소프트웨어 구성요소 없음. GitHub 저장소를 만들고 `main` 브랜치 `/docs` 폴더를 Pages 소스로 지정한다.
- 빌드는 로컬 `uv run python -m builder ...`이 담당 (Plan 8 cron 도입 전까지). `docs/`는 git에 커밋되어 그대로 서빙된다.
- 모든 GitHub 조작은 `gh` CLI를 우선 사용해 자동화하고, 미설치 또는 비인증 시 사용자에게 직접 실행을 요청하는 폴백 경로를 둔다.
- 라이브 검증은 `curl`로 자동, 시각 확인은 사용자에게 브라우저로 직접 열어 확인하도록 요청.

**Tech Stack:**
- 기존: Python 3.12, uv, Playwright, Pydantic, Jinja2 (Plan 1·2 그대로)
- 추가: `gh` CLI (GitHub 작업 자동화), curl (라이브 검증)
- 새 의존성/패키지 추가 없음

**Spec:** `specs/2026-05-03-plan3-pages-deployment-design.md`

---

## File Structure

| 파일 | 변경 유형 | 책임 |
|------|--------|------|
| `docs/.nojekyll` | Create (빈 파일) | GitHub Pages가 Jekyll 처리 시 `_`로 시작하는 파일/폴더를 무시하지 않게 하는 안전장치 |
| `README.md` | Modify | 라이브 URL + 매주 갱신 절차 섹션 추가 |
| `CLAUDE.md` | Modify | 다음 세션 Claude를 위해 라이브 URL과 갱신 절차 메모 |

새 코드는 없다. 운영 산출물(`.nojekyll`, README/CLAUDE.md 갱신)이 전부.

---

## 사전 확인 (선행 검사)

- [ ] **Step 1: 작업 디렉토리 확인**

Run: `pwd && git branch --show-current`
Expected: `/Users/watcha/Projects/2nd` 와 `main` 출력

- [ ] **Step 2: 워킹 트리 깨끗한지 확인**

Run: `git status`
Expected: `nothing to commit, working tree clean` (Plan 2 spec 커밋 이후 상태)

- [ ] **Step 3: 기존 테스트 통과 확인 (회귀 기준점)**

Run: `/Users/watcha/.local/bin/uv run pytest -v`
Expected: 43 passed (P1 24 + P2 19), 0 failed

- [ ] **Step 4: 린트 통과 확인**

Run: `/Users/watcha/.local/bin/uv run ruff check . && /Users/watcha/.local/bin/uv run ruff format --check .`
Expected: `All checks passed.` 그리고 `N files already formatted`

이 사전 검사가 모두 통과해야 Task 1로 진행한다. 하나라도 실패하면 멈추고 사용자에게 보고.

---

## Task 1: GitHub 저장소 생성

**Files:**
- 변경 파일 없음 (외부 GitHub 작업)

**목표:** `https://github.com/<user>/webtoon-trend-dashboard` 빈 public 저장소를 만들고 로컬 repo에 `origin` 원격을 추가한다.

- [ ] **Step 1: `gh` CLI 설치 여부 확인**

Run: `which gh && gh --version`
Expected (성공 시): `/opt/homebrew/bin/gh` 또는 유사 경로 + 버전 정보 출력
실패 시(미설치): 다음 메시지를 사용자에게 보여주고 대기:
> `gh` CLI가 설치되어 있지 않습니다. 다음 중 한 가지 방법으로 설치한 뒤 다시 진행해주세요.
> 1. `brew install gh` (Homebrew 사용자)
> 2. https://cli.github.com 에서 macOS 설치 파일 다운로드
> 설치 완료되면 "설치됨"이라고 알려주세요.

- [ ] **Step 2: `gh` 인증 상태 확인**

Run: `gh auth status`
Expected (성공 시): `✓ Logged in to github.com as <username>` 출력
실패 시(미인증): 다음을 사용자에게 안내:
> GitHub 인증이 필요합니다. 사용자 터미널에서 다음을 실행해주세요(브라우저가 열려 OAuth 인증 진행):
> ```
> ! gh auth login --web --hostname github.com
> ```
> 인증 끝나면 "인증됨" 알려주세요.

- [ ] **Step 3: 동일 이름 저장소 사전 점검**

Run: `gh repo view "$(gh api user --jq .login)/webtoon-trend-dashboard" 2>&1 | head -5`
Expected (없을 때): `GraphQL: Could not resolve to a Repository ...` 류의 에러 (정상)
Expected (이미 있을 때): repo 정보 출력 → **사용자 확인 필요**: 기존 repo 덮어쓸지 / 다른 이름으로 갈지 결정.
이미 있는데 이 프로젝트와 무관한 repo면 사용자에게 어떻게 할지 물어보고 진행 멈춤.

- [ ] **Step 4: 저장소 생성**

Run:
```bash
gh repo create webtoon-trend-dashboard \
  --public \
  --source=. \
  --remote=origin \
  --description="웹툰·웹소설 5개 플랫폼 주간 트렌드 대시보드 (개인용)"
```
Expected: `✓ Created repository <user>/webtoon-trend-dashboard on GitHub` + `✓ Added remote git@github.com:<user>/webtoon-trend-dashboard.git`

- [ ] **Step 5: 원격 연결 검증**

Run: `git remote -v`
Expected: `origin  git@github.com:<user>/webtoon-trend-dashboard.git (fetch)` 와 `(push)` 두 줄

- [ ] **Step 6: 저장소 정보 검증**

Run: `gh repo view --json name,visibility,url --jq '{name, visibility, url}'`
Expected:
```json
{"name":"webtoon-trend-dashboard","visibility":"PUBLIC","url":"https://github.com/<user>/webtoon-trend-dashboard"}
```

이 Task는 commit이 없다 (코드 변경 없음).

---

## Task 2: `docs/.nojekyll` 추가

**Files:**
- Create: `/Users/watcha/Projects/2nd/docs/.nojekyll`

**목표:** GitHub Pages가 docs/ 안의 `_`로 시작하는 파일/폴더를 Jekyll 규칙대로 무시하지 않도록 빈 마커 파일을 둔다. 현재는 underscore 파일이 없지만 향후 안전장치.

- [ ] **Step 1: 빈 파일 생성**

Run: `touch /Users/watcha/Projects/2nd/docs/.nojekyll`
Expected: 명령어 결과 없음 (성공 시 무출력)

- [ ] **Step 2: 파일 존재 + 0바이트 확인**

Run: `ls -la /Users/watcha/Projects/2nd/docs/.nojekyll`
Expected: `-rw-r--r-- ... 0 ... .nojekyll`

- [ ] **Step 3: 커밋**

Run:
```bash
git add docs/.nojekyll
git commit -m "chore: add docs/.nojekyll to disable Jekyll processing"
```
Expected: 1 file changed, 0 insertions(+), 0 deletions(-)

- [ ] **Step 4: working tree 확인**

Run: `git status`
Expected: `nothing to commit, working tree clean`

---

## Task 3: 첫 push

**Files:**
- 변경 파일 없음 (git remote에 push만 수행)

**목표:** 현재까지의 모든 commit history를 GitHub `origin/main`에 업로드한다.

- [ ] **Step 1: 현재 브랜치가 `main`인지 확인**

Run: `git branch --show-current`
Expected: `main`

만약 다른 이름이면: `git branch -M main`으로 변경 후 다시 확인.

- [ ] **Step 2: push (upstream 등록 포함)**

Run: `git push -u origin main`
Expected: `Branch 'main' set up to track remote branch 'main' from 'origin'.` 와 객체 전송 출력
실패 시 (인증 오류): `gh auth setup-git` 실행 후 재시도.

- [ ] **Step 3: 원격 브랜치 동기화 검증**

Run: `git rev-parse HEAD && git rev-parse origin/main`
Expected: 두 줄 SHA가 동일해야 함 (로컬 HEAD == 원격 main)

- [ ] **Step 4: GitHub 웹에서 코드 확인**

Run: `gh repo view --web` (브라우저가 열림)
Expected: 사용자가 GitHub 페이지에서 파일 트리(`crawlers/`, `builder/`, `docs/`, `data/`, `specs/`, `plans/`, `README.md` 등) 보임을 확인.
사용자가 "확인됨" 알려줄 때까지 대기.

이 Task는 commit이 없다 (push만).

---

## Task 4: GitHub Pages 활성화

**Files:**
- 변경 파일 없음 (GitHub API 호출)

**목표:** `main` 브랜치 `/docs` 폴더를 Pages 소스로 지정해 자동 배포 시작.

- [ ] **Step 1: 저장소 owner/name 변수 확인**

Run: `gh repo view --json nameWithOwner --jq .nameWithOwner`
Expected: `<user>/webtoon-trend-dashboard` 형태 출력. 다음 단계에서 사용.

- [ ] **Step 2: Pages API로 소스 등록**

Run:
```bash
OWNER_REPO="$(gh repo view --json nameWithOwner --jq .nameWithOwner)"
gh api -X POST "repos/$OWNER_REPO/pages" \
  -f 'source[branch]=main' \
  -f 'source[path]=/docs'
```
Expected: JSON 응답 (status, url 등) 출력. `"status":null` 또는 `"status":"queued"`이면 정상.
이미 활성화된 경우(409): 다음 단계로 넘어가도 됨.

- [ ] **Step 3: Pages 설정 확인**

Run: `gh api "repos/$(gh repo view --json nameWithOwner --jq .nameWithOwner)/pages" --jq '{html_url, source: .source, build_type, status}'`
Expected:
```json
{"html_url":"https://<user>.github.io/webtoon-trend-dashboard/","source":{"branch":"main","path":"/docs"},"build_type":"legacy","status":"queued"}
```
또는 빌드 진행에 따라 `"status":"building"` / `"built"`.

- [ ] **Step 4: 첫 빌드 완료 대기 (최대 10분)**

Run:
```bash
OWNER_REPO="$(gh repo view --json nameWithOwner --jq .nameWithOwner)"
for i in $(seq 1 60); do
  STATUS="$(gh api "repos/$OWNER_REPO/pages/builds/latest" --jq .status 2>/dev/null || echo 'pending')"
  echo "[$i] status=$STATUS"
  if [ "$STATUS" = "built" ]; then
    echo "BUILD READY"
    break
  fi
  sleep 10
done
```
Expected: 마지막에 `BUILD READY` 출력. 첫 빌드는 보통 1~3분, 최대 10분 안에 끝남.
10분 지나도 `built`가 안 되면 멈추고 사용자에게 보고.

이 Task는 commit이 없다.

---

## Task 5: 라이브 URL 시각 검증

**Files:**
- 변경 파일 없음

**목표:** 공개된 페이지가 정상 렌더링됨을 사람 눈으로 확인.

- [ ] **Step 1: Pages URL 추출**

Run:
```bash
PAGES_URL="$(gh api "repos/$(gh repo view --json nameWithOwner --jq .nameWithOwner)/pages" --jq .html_url)"
echo "$PAGES_URL"
```
Expected: `https://<user>.github.io/webtoon-trend-dashboard/` 출력. 다음 단계에서 사용.

- [ ] **Step 2: HTTP 200 응답 확인**

Run: `curl -sIL "$PAGES_URL" | head -1`
Expected: `HTTP/2 200` 또는 `HTTP/1.1 200 OK`

- [ ] **Step 3: index.html 본문에 핵심 마커 존재 확인**

Run: `curl -s "$PAGES_URL" | grep -c 'webtoon-trend\|타파스\|준비 중'`
Expected: 양수 (1 이상). 이 단어들 중 어느 하나라도 본문에 있다는 뜻 = 우리 빌드물이 서빙됨.

- [ ] **Step 4: 사용자에게 시각 확인 요청**

다음 메시지를 사용자에게 보여주고 대기:
> 브라우저에서 다음 URL을 열어주세요:
> ```
> <PAGES_URL>
> ```
> 다음 사항을 한 번 봐주시고 알려주세요:
> 1. 다크 테마(검정 + 보라 그라디언트) 배경이 보이는지
> 2. 상단에 "웹툰·웹소설 트렌드" 헤더가 보이는지
> 3. 5개 플랫폼 카드(타파스 + 리디·태피툰·레진US·네이버시리즈 "준비 중") 그리드가 보이는지
> 4. 콘텐츠 타입 토글(전체/웹코믹/웹소설) 클릭 시 카드 필터링이 동작하는지
>
> 모두 확인되면 "OK", 문제 있으면 어떤 부분이 이상한지 알려주세요.

사용자가 `OK` 신호를 보낼 때까지 진행 멈춤.

문제 보고 시: 어느 부분인지 따라 조사 — 보통 첫 빌드 직후 이미지 캐시 미스 또는 CSS 로드 지연이 있을 수 있음. 5분 후 새로고침 권장.

이 Task는 commit이 없다.

---

## Task 6: 검색엔진 차단 라이브 검증

**Files:**
- 변경 파일 없음

**목표:** 공개 URL에서도 `robots.txt`와 meta noindex가 정상 응답하는지 확인.

- [ ] **Step 1: `robots.txt` 응답 확인**

Run:
```bash
PAGES_URL="$(gh api "repos/$(gh repo view --json nameWithOwner --jq .nameWithOwner)/pages" --jq .html_url)"
curl -s "${PAGES_URL}robots.txt"
```
Expected:
```
User-agent: *
Disallow: /
```

- [ ] **Step 2: 메타 태그 응답 확인**

Run:
```bash
curl -s "$PAGES_URL" | grep -i 'meta name="robots"'
```
Expected: `<meta name="robots" content="noindex, nofollow" />` 한 줄 출력.

- [ ] **Step 3: 둘 다 통과했는지 명시적 확인**

두 출력이 모두 위와 일치하면 검색엔진 차단 OK. 한 쪽이라도 누락되면:
- robots.txt 누락: `docs/robots.txt` 파일이 git에 커밋되어 있는지 `git ls-files docs/robots.txt`로 확인
- meta 태그 누락: `builder/templates/dashboard.html`에 해당 태그가 있는지 확인

이 Task는 commit이 없다.

---

## Task 7: README 업데이트

**Files:**
- Modify: `/Users/watcha/Projects/2nd/README.md`

**목표:** 라이브 URL 섹션과 매주 갱신 절차를 README에 추가해 사용자 본인과 동료가 쉽게 따라할 수 있게 한다.

- [ ] **Step 1: 현재 README 확인**

Run: `cat /Users/watcha/Projects/2nd/README.md`
실제 내용을 보고 어디에 새 섹션을 끼워넣을지 위치 확인. 보통 `# 웹툰·웹소설 트렌드 대시보드` 제목 직후 또는 `## 현재 상태` 직전이 적절.

- [ ] **Step 2: Pages URL 변수 확보**

Run: `gh api "repos/$(gh repo view --json nameWithOwner --jq .nameWithOwner)/pages" --jq .html_url`
출력값을 다음 단계에서 사용. (예: `https://example.github.io/webtoon-trend-dashboard/`)

- [ ] **Step 3: README에 라이브 URL 섹션 + 갱신 절차 추가**

Edit 도구를 사용해 `README.md`의 최상단 제목 바로 아래(첫 번째 비어있는 줄)에 새 섹션을 추가한다.

`old_string`(현재 README의 시작부 — Step 1에서 본 내용 그대로):
~~~
# 웹툰·웹소설 트렌드 대시보드

5개 플랫폼(리디·타파스·태피툰·레진US·네이버시리즈)의 주간 트렌드를 자동으로 수집해 한 화면에서 비교하는 개인용 대시보드.
~~~

`new_string`(아래 블록을 그대로 사용. **`<PAGES_URL>`은 Step 2에서 얻은 실제 URL로 치환**. README 안에 들어갈 코드 블록은 4-백틱(`````)으로 감싸 nested fence 충돌을 피한다):
~~~
# 웹툰·웹소설 트렌드 대시보드

5개 플랫폼(리디·타파스·태피툰·레진US·네이버시리즈)의 주간 트렌드를 자동으로 수집해 한 화면에서 비교하는 개인용 대시보드.

## 라이브 URL

<PAGES_URL>

> 검색엔진 차단(`robots.txt` + `<meta name="robots">`) 적용. URL을 직접 아는 사람만 접근 가능. 첫 배포 후 1~3분간 404가 보일 수 있음 (GitHub Pages 빌드 대기) — 그땐 5~10분 기다려주세요.

## 매주 갱신 절차 (수동 — Plan 8 cron 도입 전)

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
~~~

위 `new_string`을 Edit 도구의 `new_string` 파라미터에 그대로 넣되, `<PAGES_URL>` 자리에는 실제 URL(예: `https://example.github.io/webtoon-trend-dashboard/`)을 박아둔다.

- [ ] **Step 4: 변경 결과 확인**

Run: `head -30 /Users/watcha/Projects/2nd/README.md`
Expected: 새로 추가한 `## 라이브 URL` 섹션과 `## 매주 갱신 절차` 섹션이 보임.

- [ ] **Step 5: 커밋**

Run:
```bash
git add README.md
git commit -m "docs: add live URL and weekly update procedure to README"
```
Expected: 1 file changed, 약 25 insertions(+), 0 deletions(-)

- [ ] **Step 6: push**

Run: `git push`
Expected: 정상 push. (Pages는 `docs/` 변경이 없어서 새 빌드는 안 일어나거나 즉시 끝남)

---

## Task 8: CLAUDE.md 갱신

**Files:**
- Modify: `/Users/watcha/Projects/2nd/CLAUDE.md`

**목표:** 다음 세션에서 Claude가 라이브 URL과 갱신 절차를 알 수 있게 협업 메모를 갱신.

- [ ] **Step 1: 현재 CLAUDE.md 확인**

Run: `cat /Users/watcha/Projects/2nd/CLAUDE.md`

- [ ] **Step 2: `## 다음 단계` 섹션 갱신 + 매주 운영 섹션 추가**

Edit 도구로 다음 부분을 교체한다.

`old_string` (CLAUDE.md의 현재 `## 다음 단계` 섹션 그대로 — Step 1 출력에서 복사):
~~~
## 다음 단계
- ✅ Plan 2 완료: 빌더 + Liquid Glass 대시보드 (`uv run python -m builder --week 2026-W18 --data-dir data --out docs`로 빌드)
- Plan 3 (다음): 나머지 4개 크롤러 (리디·태피툰·레진US·네이버시리즈) + GitHub Pages 배포
- Plan 4: AI 인사이트 + GitHub Actions cron 자동화
~~~

`new_string` (`<PAGES_URL>`은 Task 7 Step 2에서 얻은 실제 URL로 치환. 코드 블록은 4-백틱(`````)으로 감싸 nested fence 충돌을 피한다):
~~~
## 다음 단계
- ✅ Plan 2 완료: 빌더 + Liquid Glass 대시보드
- ✅ Plan 3 완료: GitHub Pages 배포 (라이브 URL: <PAGES_URL>)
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
~~~

- [ ] **Step 3: 변경 결과 확인**

Run: `cat /Users/watcha/Projects/2nd/CLAUDE.md | grep -A 2 "Plan 3 완료"`
Expected: 새 `Plan 3 완료` 줄과 라이브 URL 노출됨

- [ ] **Step 4: 커밋 + push**

Run:
```bash
git add CLAUDE.md
git commit -m "docs: update CLAUDE.md with Plan 3 completion and live URL"
git push
```
Expected: 정상 진행

---

## Task 9: 최종 검수

**Files:**
- 변경 파일 없음 (검증만)

**목표:** Plan 3 완료 정의(Definition of Done)를 모두 만족하는지 마지막 점검.

- [ ] **Step 1: 자동 테스트 통과**

Run: `/Users/watcha/.local/bin/uv run pytest -v`
Expected: `43 passed` (Plan 1·2 회귀 없음)

- [ ] **Step 2: 린트 통과**

Run: `/Users/watcha/.local/bin/uv run ruff check . && /Users/watcha/.local/bin/uv run ruff format --check .`
Expected: `All checks passed.` + `N files already formatted`

- [ ] **Step 3: 워킹 트리 정리됨**

Run: `git status`
Expected: `nothing to commit, working tree clean`

- [ ] **Step 4: 원격과 로컬 동기화됨**

Run: `git rev-parse HEAD && git rev-parse origin/main`
Expected: 두 SHA 동일

- [ ] **Step 5: Pages 빌드 상태 마지막 확인**

Run:
```bash
gh api "repos/$(gh repo view --json nameWithOwner --jq .nameWithOwner)/pages/builds/latest" --jq '{status, error: .error.message, updated_at}'
```
Expected:
```json
{"status":"built","error":null,"updated_at":"2026-05-..."}
```

- [ ] **Step 6: 라이브 URL 마지막 확인 + 결과 보고**

Run:
```bash
PAGES_URL="$(gh api "repos/$(gh repo view --json nameWithOwner --jq .nameWithOwner)/pages" --jq .html_url)"
echo "Live: $PAGES_URL"
curl -sIL "$PAGES_URL" | head -1
curl -s "${PAGES_URL}robots.txt"
```
Expected: URL 출력, `HTTP/.. 200`, `User-agent: *\nDisallow: /`

사용자에게 다음과 같이 보고:
> Plan 3 완료. 라이브 URL: `<PAGES_URL>`
> - HTTP 200 ✓
> - robots.txt 차단 ✓
> - 테스트 43/43 통과 ✓
> - 린트 통과 ✓
> - 워킹 트리 정리 ✓
>
> 다음은 Plan 4(첫 추가 크롤러). 시작 시 태피툰/네이버시리즈 중 어느 쪽부터 갈지 결정.

---

## 완료 정의 (Definition of Done)

이 Plan이 완료된 상태:
- GitHub에 `<user>/webtoon-trend-dashboard` public 저장소 존재
- `git remote -v`에 `origin` 등록되고 `origin/main`이 로컬과 동일 SHA
- Pages 활성화되어 `https://<user>.github.io/webtoon-trend-dashboard/`가 HTTP 200 응답
- 해당 URL이 다크 테마 + 타파스 카드 + 4개 "준비 중"이 보이는 대시보드를 렌더링
- `robots.txt`와 meta noindex 응답 모두 정상
- README.md / CLAUDE.md에 라이브 URL과 갱신 절차 기록됨
- 기존 43 테스트 회귀 없음, ruff clean
- Plan 3 신규 커밋 3개(`.nojekyll`, README 업데이트, CLAUDE.md 갱신) + 사전 spec 커밋(`d5e140a`) 모두 origin/main에 반영됨

이 시점부터 Plan 4(첫 추가 크롤러)로 진행 가능.
