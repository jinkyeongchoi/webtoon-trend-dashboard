# 웹툰·웹소설 트렌드 대시보드 — 설계 문서

| 항목 | 내용 |
|------|------|
| 작성일 | 2026-05-02 |
| 대상 사용자 | 콘텐츠 프로모션 MD (개인용 도구) |
| 상태 | 1차 설계 확정 (브레인스토밍 산출물) |

---

## 1. 목적

한국·북미 5개 웹툰·웹소설 플랫폼의 주간 트렌드를 한 화면에서 비교 가능한 **개인용 자동 대시보드**. 매주 월요일 새벽 KST에 자동 갱신되어, 출근 시점에는 직전 주 결산이 보일 수 있도록 한다.

**대상 플랫폼 (5개)**
- 리디 (Korea)
- 타파스 (North America)
- 태피툰 (North America)
- 레진 US (`us.lezhin.com`)
- 네이버시리즈 (Korea)

## 2. 핵심 가치

- **자동**: 사용자가 매주 일일이 사이트 5곳을 돌 필요 없음.
- **비교 가능**: 5개 플랫폼이 가로로 나란히 한 화면에 배치 (그리드 비교형).
- **시계열 누적**: 매주 데이터가 폴더별로 누적되어 과거 주차 대비 변동(↑↓ NEW)을 자동 표시.
- **AI 인사이트**: Claude Haiku 4.5가 매주 트렌드 요약 초안을 작성. 사용자가 편집 가능.
- **타입 분리**: 웹코믹과 웹소설을 구분 표시 + 토글로 필터링.

## 3. 시스템 구조

```
┌──────────────────────────────────────────────────────┐
│  GitHub Actions Cron — 매주 월요일 05:00 KST        │
└──────────────────────────────────────────────────────┘
                       │
                       ▼
┌──────────────────────────────────────────────────────┐
│  Crawlers (Python + Playwright)                      │
│   ├─ ridi.py / tapas.py / tappytoon.py               │
│   ├─ lezhin_us.py / naver_series.py                  │
│   └─ 각각 webcomic + webnovel 두 번 수집             │
└──────────────────────────────────────────────────────┘
                       │ 표준화된 JSON
                       ▼
┌──────────────────────────────────────────────────────┐
│  data/{ISO_WEEK}/{platform}/{content_type}/*.json    │
└──────────────────────────────────────────────────────┘
                       │
                       ▼
┌──────────────────────────────────────────────────────┐
│  AI Insight Generator (Claude Haiku 4.5 API)        │
│   → notes/{ISO_WEEK}-ai-draft.md                    │
└──────────────────────────────────────────────────────┘
                       │
                       ▼
┌──────────────────────────────────────────────────────┐
│  Static Site Builder (Python + Jinja2)              │
│   → docs/index.html, docs/{ISO_WEEK}/...            │
└──────────────────────────────────────────────────────┘
                       │
                       ▼
┌──────────────────────────────────────────────────────┐
│  GitHub Pages — 공개 URL (검색엔진 차단)            │
└──────────────────────────────────────────────────────┘
```

## 4. 수집 데이터

각 플랫폼당 콘텐츠 타입(`webcomic` / `webnovel`)별로 다음 4종 JSON 생성.

### 4.1 신작 목록 (`new_releases.json`)

지난 7일간 신규 등록된 작품.

```json
{
  "week": "2026-W18",
  "platform": "ridi",
  "content_type": "webcomic",
  "items": [
    {
      "title_ko": "달빛 마술사",
      "title_en": null,
      "author": "김민지",
      "genres": ["로맨스", "판타지"],
      "url": "https://ridibooks.com/...",
      "thumbnail_url": "https://...",
      "published_at": "2026-04-29T10:00:00+09:00"
    }
  ]
}
```

### 4.2 인기 랭킹 TOP 10 (`top_rankings.json`)

수집 시점의 랭킹 1~10위. `prev_rank` 비교로 변동 자동 계산.

```json
{
  "week": "2026-W18",
  "platform": "tapas",
  "content_type": "webcomic",
  "items": [
    {
      "rank": 1,
      "prev_rank": 4,
      "title_ko": "시간의 꽃",
      "title_en": "Bloom of Time",
      "author": null,
      "genres": ["로맨스"],
      "url": "https://tapas.io/...",
      "thumbnail_url": "https://...",
      "view_count": null,
      "rating": 4.7
    }
  ]
}
```

`rank_change` 표시 규칙:
- `prev_rank == null` → `NEW`
- `prev_rank > rank` → `↑(prev_rank - rank)`
- `prev_rank < rank` → `↓(rank - prev_rank)`
- 동일 → 표시 없음

### 4.3 프로모션 페이지 (`promotions.json`)

수집 시점에 활성된 프로모션 페이지 전체.

```json
{
  "week": "2026-W18",
  "platform": "naver_series",
  "items": [
    {
      "title": "회귀물 특집",
      "description": "이번 주 회귀물 신작 12편 한자리에",
      "period_start": "2026-04-29",
      "period_end": "2026-05-15",
      "url": "https://series.naver.com/event/...",
      "banner_url": "https://...",
      "scope": "novel",         // "comic" | "novel" | "all"
      "promo_type": "curated",  // discount | free | cashback | curated | subscription
      "included_works_count": 12,
      "included_works_sample": ["악역 영애의 책", "..."]
    }
  ]
}
```

`promo_type` 분류는 페이지 제목/설명 키워드 매칭:
- `할인`, `discount`, `% off` → `discount`
- `무료`, `free`, `1화 무료` → `free`
- `캐시백`, `cashback`, `포인트 적립` → `cashback`
- `기획전`, `특집`, `featured`, `collection` → `curated`
- `멤버십`, `member`, `subscription` → `subscription`
- 매칭 안 되면 `other`

### 4.4 메타데이터 (`meta.json`)

```json
{
  "week": "2026-W18",
  "platform": "ridi",
  "content_type": "webcomic",
  "crawled_at": "2026-05-04T05:00:00+09:00",
  "success": true,
  "errors": [],
  "item_counts": { "new_releases": 12, "top_rankings": 10, "promotions": 3 }
}
```

## 5. 데이터 저장 구조

```
data/
└── 2026-W18/
    ├── ridi/
    │   ├── webcomic/
    │   │   ├── new_releases.json
    │   │   ├── top_rankings.json
    │   │   ├── promotions.json
    │   │   └── meta.json
    │   └── webnovel/...
    ├── tapas/...
    ├── tappytoon/...
    ├── lezhin_us/...
    └── naver_series/...
```

ISO 주차 표기(`YYYY-Www`)로 폴더 구분. git history에 자연스럽게 시계열이 누적된다.

## 6. 대시보드 화면

### 6.1 디자인 시스템

- **Liquid Glass** (iOS 26 / macOS 26 디자인 언어)
- 반투명 + `backdrop-filter: blur(40px) saturate(180%)`
- 그라데이션 배경 (radial-gradient 3겹)
- 라운드 코너: 큰 컨테이너 24~26px, 개별 카드 10~11px
- 타이포: SF Pro Display + Pretendard (Korean fallback)
- 다크 테마 고정

### 6.2 레이아웃 (그리드 비교형 — 시안 v5 확정)

#### 헤더 (가로 3분할)

- **좌**: 타이틀 `웹툰·웹소설 트렌드` + 부제 (수집 시각, 플랫폼 수)
- **중**: 주차 선택 드롭다운 (`W18 결산 · 4/27 ~ 5/3 ▾`) + 콘텐츠 타입 토글 `[ 전체 | 🎨 웹코믹 | 📖 웹소설 ]`
- **우**: 최근 4주 장르 변화 미니 차트 (4 bar)

#### 메인 그리드 (5열, max-width 1440px)

각 플랫폼 카드 내부에 3개 섹션:
1. **📅 신작** — 기본 2개 표시 + `+N개 펼치기`
2. **🏆 TOP 10** — 기본 3개 표시 + 펼치기
3. **🎯 프로모션** — 전체 노출, 유형별 색상 구분

작품 아이템 구성 (좌→우):
- 타입 아이콘 (🎨 webcomic / 📖 webnovel)
- 랭킹 (TOP 섹션만)
- 제목 — `한국어 (English)` 형식, 클릭 → 새 탭으로 플랫폼 페이지
- 변동 표시 (↑N / ↓N / NEW, TOP 섹션만)
- 장르 태그 알약 (로맨스/판타지/액션/BL/회귀/드라마, 색상 구분)
- 표지 썸네일 우측 (44×66px, 2:3 비율)

프로모션 카드:
- 좌측 3px 액센트 스트라이프 (유형별 색상)
- 유형 라벨 → 제목 → 기간 → 적용 범위(코믹/소설/전체) → 작품 수
- 색상: 할인 #ff8a65 / 무료 #4facfe / 캐시백 #fbbf24 / 기획전 #a78bfa / 멤버십 #4ade80

#### 인사이트 영역 (하단)

- 헤더: `💭 W{N} 결산 인사이트` + `🤖 AI 초안` 배지 + 생성 시각/모델 + 버튼 [🔄 다시 생성] [✎ 편집]
- 본문 3문단 구조: ①지난 주 핵심 흐름 ②프로모션 패턴/변동 ③MD 관점 시사점
- 사용자 편집 시 `🤖 AI 초안` → `✓ 편집됨` 배지 변경, 자동 덮어쓰기 비활성

### 6.3 인터랙션

| 동작 | 결과 |
|------|------|
| 작품 제목 클릭 | 새 탭에서 플랫폼 작품 페이지 열림 |
| 프로모션 카드 클릭 | 새 탭에서 프로모션 페이지 열림 |
| `+N개 펼치기` | 섹션 내 전체 표시 (JS 토글) |
| 콘텐츠 타입 토글 | 모든 카드 동시 필터링 (JS) |
| 주차 드롭다운 | 과거 주차 페이지로 전환 |
| 메모 ✎ 편집 | 메모 편집 모드 (구체 동작은 §7.4 참고) |

## 7. AI 인사이트 생성

### 7.1 모델

- `claude-haiku-4-5-20251001` (Anthropic Claude Haiku 4.5)
- 이유: 짧은 요약 작업에 충분한 품질, 1회 약 $0.001로 매우 저렴

### 7.2 입력 (프롬프트)

다음을 system prompt + user message로 전달:
- 시스템: 콘텐츠 프로모션 MD를 위한 한국어 트렌드 분석가 역할 정의
- 입력 데이터:
  - 이번 주(W18) 5개 플랫폼 통계 요약 (작품 수, 장르 분포, 프로모션 유형 분포, TOP 10 변동)
  - 지난 주(W17) 동일 통계
  - 최근 4주 평균 (W15~W18)
- 요청: 한국어 3문단 마크다운 (① 핵심 흐름 ② 패턴/변동 ③ MD 시사점)

### 7.3 프롬프트 캐싱

- 시스템 프롬프트(~500토큰)는 캐싱 적용 → 재실행 시 90% 비용 절감
- `cache_control: {type: "ephemeral"}` 사용

### 7.4 출력 저장 + 사용자 편집 우선

- AI 결과 → `notes/{ISO_WEEK}-ai-draft.md` (고정, 사용자 직접 수정 금지)
- 사용자 메모 → `notes/{ISO_WEEK}-user-memo.md` (편집 모드에서 생성/덮어쓰기)
- 빌더 표시 우선순위: `user-memo.md` 존재 시 그것을 우선, 없으면 `ai-draft.md`

### 7.5 비용 추정

- 1회: ~$0.001 (input 3K + output 500 token, 캐시 90% 적용)
- 연간: ~$0.05 (52회)

### 7.6 실패 시

API 오류 발생 시 빈 메모 표시. 다음 주 재시도. 사용자 직접 입력은 항상 가능.

## 8. 자동화 (GitHub Actions)

### 8.1 스케줄

```yaml
on:
  schedule:
    - cron: "0 20 * * 0"  # UTC 일요일 20:00 = KST 월요일 05:00
  workflow_dispatch:        # 수동 트리거 가능
```

### 8.2 워크플로우 단계

1. **환경 준비**: Python 3.12, uv, Playwright Chromium 설치 (캐시 적용)
2. **크롤링**: 5개 플랫폼 × 2개 타입 = 10회 실행 (직렬 + 사이트별 2초 지연)
3. **데이터 검증**: Pydantic으로 스키마 검사. 실패 시 `meta.json`에 기록
4. **AI 인사이트**: Claude API 호출 (실패 시 빈 메모)
5. **빌드**: 정적 HTML 생성 (`docs/`)
6. **커밋 & 푸시**: `data/`, `notes/`, `docs/` 변경분 자동 커밋
7. **배포**: GitHub Pages 자동 트리거

### 8.3 시크릿

- `ANTHROPIC_API_KEY` — GitHub Actions Secret으로 등록
- 그 외 인증 정보 사용 안 함 (공개 페이지만 크롤링)

## 9. 호스팅 (GitHub Pages)

- **소스**: `main` 브랜치 `docs/` 폴더
- **검색엔진 차단**:
  - `docs/robots.txt` — `User-agent: *` `Disallow: /`
  - `<meta name="robots" content="noindex, nofollow">`
- **공유**: 공개 URL이지만 검색엔진엔 잡히지 않음. 회사 공유 시 직접 URL 전달.

## 10. 폴더 구조

```
2nd/
├── crawlers/
│   ├── _base.py             # 공통 인터페이스 (BasePlatformCrawler)
│   ├── _types.py            # Pydantic 스키마
│   ├── _utils.py            # rate limit, retry, image download
│   ├── ridi.py
│   ├── tapas.py
│   ├── tappytoon.py
│   ├── lezhin_us.py
│   └── naver_series.py
├── insight/
│   ├── prompt.py            # 프롬프트 템플릿
│   └── generate.py          # Claude API 호출
├── builder/
│   ├── build.py             # 정적 사이트 생성 진입점
│   ├── stats.py             # 장르/프로모션 분포 계산
│   ├── templates/
│   │   ├── dashboard.html   # Jinja2 템플릿
│   │   └── partials/
│   └── static/
│       ├── style.css        # Liquid Glass CSS
│       └── app.js           # 토글, 펼치기, 필터
├── data/                    # 자동 생성, 주차별 누적
├── notes/                   # AI 초안 + 사용자 메모
├── docs/                    # 빌드 결과 (GitHub Pages 소스)
├── specs/                   # 설계 문서 (이 파일 포함)
├── .github/workflows/
│   └── weekly.yml           # cron 정의
├── .gitignore
├── pyproject.toml           # 의존성 (uv)
├── README.md
└── CLAUDE.md                # 프로젝트 협업 메모
```

## 11. 기술 스택

| 구성 | 선택 | 이유 |
|------|------|------|
| 언어 | Python 3.12 | 크롤링 생태계, AI SDK 호환성 |
| 크롤러 | Playwright (Chromium) | 5개 플랫폼 모두 SPA, JS 렌더링 필수 |
| 스키마 검증 | Pydantic v2 | 런타임 검증 + 타입 힌트 |
| 빌더 템플릿 | Jinja2 | 표준 정적 템플릿 엔진 |
| 차트 | Chart.js (CDN) | 4 bar 미니 차트 정도면 충분 |
| AI | `anthropic` Python SDK | 공식 |
| 패키지 관리 | uv | 빠르고 lockfile 안정 |
| CI | GitHub Actions | 무료, cron 지원 |
| 호스팅 | GitHub Pages | 무료, 정적 호스팅 |

## 12. 운영 정책

### 12.1 크롤링 윤리

- `robots.txt` 자동 체크 (`urllib.robotparser`). Disallow 경로는 수집 안 함.
- 명시적 User-Agent: `WebtoonTrendDashboard/1.0 (+personal-research; contact via repo issues)` (개인 이메일 노출 방지)
- 페이지 간 지연 ≥ 2초
- 동시 접속 1
- 304/캐시 적극 활용

### 12.2 이미지 처리

- **1순위**: 플랫폼 이미지 URL 직접 참조 (저장 0)
- **차단 감지 시 폴백**: 자동 다운로드 → `docs/img/{ISO_WEEK}/{platform}/{hash}.jpg`
- 다운로드 시 가로 200px로 리사이즈 (썸네일이라 충분)
- 파일당 ≤ 100KB

### 12.3 데이터 보관

- 무기한 (git history 누적)
- 단일 주차 데이터 ~100KB → 연간 ~5MB
- 이미지 다운로드 폴백 발생 시 추가 ~5MB/주

## 13. MVP 범위

### 13.1 1차 출시 (포함)

- 5개 플랫폼 × 2개 콘텐츠 타입 크롤러
- 신작, TOP 10, 프로모션 데이터 수집
- 그리드 레이아웃 대시보드 (Liquid Glass)
- 콘텐츠 타입 필터 토글
- 장르 태그 색상 구분
- 표지 이미지 (44×66)
- 작품 / 프로모션 외부 링크
- 주차 변동 표시 (↑↓ NEW)
- AI 인사이트 자동 생성 + 사용자 편집
- 매주 월요일 05:00 KST 자동 실행
- 시계열: 4주 미니 차트 + 주차 드롭다운

### 13.2 1차 제외 (향후 검토)

- 댓글 본문 자동 수집 (차단 심함, 로그인 필수)
- 이미지 OCR (배너 안 텍스트)
- 작품별 회차별 캐시백/할인 조건 추적
- 모바일 전용 앱
- 사용자 인증
- 다국어 UI

### 13.3 향후 확장 후보

- 플랫폼 추가 (네이버웹툰, 카카오페이지, Webtoons.com 등)
- 키워드 알림 (Slack/이메일)
- 카테고리 한정 비교 (BL 등)
- 검색 / 즐겨찾기 / 작품 상세

## 14. 리스크 및 대응

| 리스크 | 영향 | 대응 |
|------|------|------|
| 플랫폼 HTML 구조 변경 | 크롤러 깨짐 | 플랫폼별 격리 (한 곳 깨져도 나머지 정상). `meta.json`에 실패 표시. 사용자에게 대시보드 상단 배너로 알림 |
| 차단 (HTTP 429/403) | 데이터 누락 | 재시도 + UA 회전 + 다음 주 시도. 4주 연속 실패 시 비활성화 권고 |
| ToS 변경 — 자동 수집 명시적 금지 | 합법성 | 해당 플랫폼 즉시 비활성화. 수동 메모 모드로 전환 옵션 |
| Claude API 장애 | 인사이트 부재 | 빈 메모. 사용자 직접 입력 가능 |
| GitHub Actions 무료 한도 초과 | 자동화 정지 | 월 2,000분 한도, 예상 사용 60~120분. 안전 마진 충분 |
| 이미지 핫링크 차단 | 표지 누락 | 자동 다운로드 폴백 |
| API 키 유출 | 비용 폭주 | GitHub Secrets만 사용. 코드에 절대 하드코딩 금지 |

## 15. 미해결 사항 (구현 단계 결정)

- **메모 편집 UI**: GitHub Issue 댓글 vs 직접 파일 편집 — 1차 시연 후 결정
- **주차 드롭다운 동작**: 페이지 전환 (정적 multipage) vs 같은 페이지 재로드 (JS) — multipage가 단순
- **"+N개 펼치기"**: 클라이언트 토글 vs 별도 페이지 — 토글이 빠르고 단순
- **프로모션 유형 분류 키워드 사전**: 1차는 단순 매칭, 오분류 발견 시 보강

## 16. 다음 단계

이 설계가 사용자 승인되면 **구현 계획서(implementation plan)** 별도 작성. 예상 구현 단계:

1. **프로젝트 골격**: pyproject.toml, GitHub 저장소 연결, 기본 워크플로우 골조
2. **Pilot 크롤러 1개**: 가장 단순한 1곳(예: 타파스)으로 end-to-end 검증
3. **빌더 + 대시보드 템플릿**: 정적 파일 생성, Liquid Glass 스타일
4. **나머지 크롤러 4개**: pilot 패턴 따라 확장
5. **AI 인사이트 통합**: Claude API + 프롬프트 캐싱
6. **시계열 / 주차 드롭다운**: 다중 주차 페이지
7. **이미지 폴백 + robots.txt + 검색엔진 차단**
8. **GitHub Pages 배포 검증**
9. **첫 자동 실행 (월요일 05:00 KST)** + 결과 검수

각 단계는 작은 PR로 분할하여 점진적으로 머지.
