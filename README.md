# 🧭 AI 부수익 루트 1분 진단 (`projects/ai-income-finder`)

직장인·N잡러·프리랜서·육아맘·비전공 초보자가 **인스타·얼굴 노출 없이** 검색·마켓플레이스로 시작할 수 있는 AI 부수익 루트를
**6문항 · 1분** 만에 진단해 주는 무료 정적 웹툴입니다.

- 100% 정적 HTML/CSS/JS — 외부 LLM API·서버·회원가입·외부 폰트 호출 없음 (피클 한도 소모 0)
- 검색 유입용 랜딩 + FAQ(JSON-LD FAQPage) + Open Graph/Twitter 카드
- 결과 하단에 유형별 **유료 「실행 스타터 키트」(12,900원 런칭가 자리)** 카드 — `config.js`에 URL만 넣으면 구매 버튼 활성화

---

## 1. 로컬에서 바로 보기

```bash
cd projects/ai-income-finder
python3 -m http.server 8080
# 브라우저: http://localhost:8080/
```

빌드 과정이 없습니다. `index.html`을 더블클릭해 `file://`로 열어도 대부분 동작하지만, 공유 링크 복사는 로컬 서버(`http://localhost`)나 HTTPS 배포 환경에서 가장 안정적입니다.

## 2. 폴더 구조

```
projects/ai-income-finder/
├── index.html        랜딩 · 퀴즈 · 결과 · FAQ · JSON-LD · OG 메타
├── styles.css        웜톤 에디토리얼 카드 UI (모바일 390px ~ 데스크톱 1280px)
├── app.js            문항·점수표·5가지 결과 유형 콘텐츠·공유/복원 로직
├── config.js         ★ 키트 링크·가격·브랜드 설정 (배포 후 여기만 수정)
├── robots.txt / .nojekyll
├── previews/         대표 스크린샷 (landing·quiz·result·모바일·og)
└── tests/
    ├── verify.py     Playwright headless Chromium 전수 검증 스크립트
    └── report.json   최근 검증 결과 (통과 수치·지표)
```

## 3. 진단 구성

### 6문항
| # | 문항 | 선택지 |
|---|---|---|
| 1 | 하루 투자 가능 시간 | 30분 미만(`t30`) / 1시간(`t60`) / 2시간 이상(`t120`) |
| 2 | 작업 스타일 | 글·정리형(`write`) / 디자인·꾸미기형(`design`) / 계산·시트·툴형(`system`) |
| 3 | 사용 기기 | 스마트폰 위주(`mobile`) / PC·노트북 가능(`pc`) |
| 4 | 노출 허용 범위 | 얼굴·SNS 완전 비노출(`hidden`) / 닉네임·블로그만(`blog`) / 상관없음(`any`) |
| 5 | 목표 판매 시장 | 국내 크티·크몽·와디즈(`kr`) / 해외 Etsy·Gumroad·BOOTH(`global`) / 둘 다(`both`) |
| 6 | 선호 수익 형태 | 한 번 만든 디지털 파일(`file`) / 반복 쓰는 웹툴·구독(`tool`) / 템플릿·시트(`sheet`) |

진행률 바, 이전/다음(선택 유지), 퀴즈 중 '처음부터', 결과 화면 '다시 테스트하기', 키보드 화살표 이동을 지원합니다.

### 5가지 결과 유형 (`kitLinks` 키 이름과 동일)
| ID | 번호 | 유형 | 한 줄 설명 | 포인트 컬러 |
|---|---|---|---|---|
| `quiet_file` | 01 | 조용한 디지털 파일 제작자 | PDF 가이드·체크리스트 / 크티·크몽 | 테라코타 |
| `global_niche` | 02 | 얼굴 없는 글로벌 틈새 셀러 | 가이드·스티커·디지털 굿즈 / Etsy·Gumroad·BOOTH | 세이지 |
| `micro_webtool` | 03 | 검색 유입형 마이크로 웹툴 메이커 | 무료 웹툴 + 후원/구독·프리미엄 전환 | 블루 |
| `automation_sheet` | 04 | 생활밀착 자동화 시트·템플릿 크리에이터 | 가계부·일정 관리·업무/셀러 자동화 시트 / 크티·크몽·와디즈 | 골드 |
| `digital_stationery` | 05 | 디지털 문구·플래너 디자이너 | 굿노트 속지·한 줄 일기·습관 트래커 / 크티·Etsy·BOOTH | 플럼 |

각 결과 화면에 포함되는 것:
- 추천 이유 3가지 + 내 답변 6개 요약 칩
- 현실 수치 3개(첫 상품 완성까지 / 예상 첫 판매까지 / 현실적인 첫 가격대)
- **4주 현실 로드맵** (1~4주차, 주차별 할 일 4개)
- **필요한 무료 도구** 6개
- **피해야 할 실수** 4개
- **현실 체크** 문단 (과장 없는 초기 수익 현실)
- **유료 실행 스타터 키트 카드** (`config.js` 연동)
- **결과 링크 복사 / 공유하기(Web Share 지원 기기) / 다시 테스트하기**

### 점수 방식
- `app.js`의 `WEIGHTS[선택값][유형ID]` 합산, 동점이면 `TYPE_ORDER` 순서 우선.
- 486개(3×3×2×3×3×3) 전체 답변 조합 분포 — 2026-12-20 검증 기준:
  `quiet_file 109 / global_niche 83 / micro_webtool 98 / automation_sheet 64 / digital_stationery 132`
- 공유 결과 URL: `?r=<유형ID>&a=<시간>-<스타일>-<기기>-<노출>-<시장>-<수익형태>`
  예: `?r=quiet_file&a=t60-write-pc-hidden-kr-file`
  (주소의 `r`과 실제 점수 계산이 다르면 계산 결과를 신뢰하고, 잘못된 값이면 랜딩을 보여줍니다.)

## 4. ★ 유료 「실행 스타터 키트」 연결 방법 (`config.js`)

```js
window.AI_INCOME_FINDER_CONFIG = {
  brandName: 'AI 부수익 루트 진단',
  publisherName: 'KJI 출판',

  kitPriceLabel: '12,900원',
  kitPriceNote: '출시 기념 런칭가 · 가격은 정식 오픈 시 달라질 수 있어요',

  kitComingSoon: false,          // true → 연결 URL이 있어도 전체 "준비 중"

  kitLinks: {
    quiet_file: 'https://ctee.kr/item/store/130780',
    global_niche: 'https://ctee.kr/item/store/130780',
    micro_webtool: 'https://ctee.kr/item/store/130780',
    automation_sheet: 'https://ctee.kr/item/store/130780',
    digital_stationery: 'https://ctee.kr/item/store/130780'
  },

  kitFallbackUrl: 'https://ctee.kr/place/kjibooks',
  kitFallbackLabel: 'KJI 출판 플레이스 둘러보기',

  siteUrl: 'https://koreansumilim.github.io/ai-income-finder/',

  coupangBanner: {             // 쿠팡 파트너스 배너 (1팀 파트너스 추천 링크로 활성화)
    enabled: true,             // true + url(http/https) 이면 결과 화면 하단에 노출
    title: '이 루트 시작할 때 많이 보는 AI 실전 입문서',
    description: '「된다! 하루 만에 끝내는 챗GPT 활용법」 — 비전공자·초보자도 바로 따라 하는 실무 활용서',
    url: 'https://link.coupang.com/a/jB6jzQKUcS',
    ctaLabel: '쿠팡에서 보기'
  },

  wadizComingSoon: {           // 와디즈 #438300 오픈예정 알림신청 카드 — 키트 카드 아래 병행 노출
    enabled: true,
    projectId: '438300',
    badge: '1월 7일 오픈예정 · 알림신청',
    title: 'AI 부수입 실전 가이드북 — 5가지 중 1개, 오늘 바로 시작',
    openLabel: '1월 7일(목) 오전 10시 오픈 예정',
    rewards: [
      { name: '얼리버드', price: '19,900원', original: '24,900원', note: '가이드북 PDF 34쪽' },
      { name: '풀패키지', price: '29,900원', original: '34,900원', note: '가이드북 34쪽 + 정산 시트 + 보너스 프롬프트 20선' }
    ],
    ctaLabel: '알림신청 하러 가기',
    url: 'https://www.wadiz.io/web/wcomingsoon/rwd/438300'
  }
};
```

동작 규칙:
1. `kitLinks[유형ID]`에 `http(s)://` URL을 넣으면(`kitComingSoon: false`) 그 유형의 결과 화면 키트 카드가
   **`지금 바로 받아보기 · 12,900원 ↗`** 활성 버튼(새 탭, 현재 크티 130780)으로 바뀝니다. → 크티·와디즈 상품 URL만 넣으면 끝.
2. URL이 비어 있는 유형은 자동으로 **`준비 중`** 배지 + 비활성 버튼 + `kitFallbackUrl` 안내 링크
   (기본값: **KJI 출판 플레이스 `https://ctee.kr/place/kjibooks`**)가 표시됩니다.
3. `kitComingSoon: true`로 바꾸면 URL이 이미 들어가 있어도 모든 유형을 한 번에 "준비 중"으로 둘 수 있습니다.
4. 키트 가격·문구는 `kitPriceLabel` / `kitPriceNote`만 고치면 전체에 반영됩니다.
5. `wadizComingSoon`은 `enabled: true` + `url`(http/https)일 때 키트 카드 바로 아래에
   **「1월 7일 오픈예정 · 알림신청」** 카드(얼리버드 19,900원·풀패키지 29,900원·`알림신청 하러 가기` 새 탭)를
   병행 노출합니다. `enabled: false` 또는 빈 `url`이면 카드가 표시되지 않습니다.

> 현재 값: 5개 유형 모두 크티 상품(`https://ctee.kr/item/store/130780`, 12,900원)으로 연결되어 결과 화면 키트 카드가 **지금 바로 받아보기 즉시 구매 버튼**으로 표시되고,
> 그 아래에 와디즈 오픈예정 `#438300` **알림신청 카드**가 병행 노출됩니다.
> `coupangBanner`도 `enabled: true`로 활성화되어 결과 화면 최하단에 쿠팡 파트너스 배너와 필수 대가성 문구가 함께 표시됩니다.
> 실제 결제·환불은 연결한 마켓(크티·와디즈 등) 페이지에서 이뤄집니다.

## 5. SEO · 배포 메모

- 배포 주소: **https://koreansumilim.github.io/ai-income-finder/** (저장소 `koreansumilim/ai-income-finder`, GitHub Pages `main` root)
- `config.js`의 `siteUrl`과 `index.html`의 `canonical`·`og:url`은 `https://koreansumilim.github.io/ai-income-finder/`, `og:image`·`twitter:image`는 `https://koreansumilim.github.io/ai-income-finder/previews/og.png`로 설정되어 있습니다.
- 쿠팡 파트너스 배너: 쿠팡 파트너스 사이트 목록에 배포 주소 등록·추천 링크 수신 후 `config.js`의 `coupangBanner.url`에 파트너스 링크를 넣고 `enabled: true`로 설정해 두었습니다(현재 적용: `https://link.coupang.com/a/jB6jzQKUcS`). 결과 화면 하단에 배너와 필수 안내 문구(「이 포스팅은 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.」)가 함께 표시됩니다. `url`이 비어 있거나 `http(s)://`가 아니면 `enabled: true`여도 표시되지 않습니다.
- 와디즈 오픈예정 `#438300` 병행 노출(2026-12-24 추가): 《AI 부수입 실전 가이드북 — 5가지 중 1개, 오늘 바로 시작》 알림신청 URL `https://www.wadiz.io/web/wcomingsoon/rwd/438300`(HTTP 200, 페이지 제목·`1월 7일 오전 10시`·얼리버드 19,900원/정가 24,900원·풀패키지 29,900원/정가 34,900원 확인). 키트 카드(크티 130780 즉시 구매) 아래에 「1월 7일 오픈예정 · 알림신청」 카드로 병행 노출되며 `target="_blank" rel="noopener noreferrer"`를 사용합니다.

- `<title>` 47자(`직장인·N잡러·육아맘도 얼굴 없이 시작하는 AI 부업`), `meta description` 162자, `meta keywords`, Open Graph 5종, Twitter `summary_large_image`,
  JSON-LD `FAQPage` 8문항(화면 FAQ와 1:1 일치)이 들어가 있습니다.
- 결과 유형 5개의 예시·추천 이유·로드맵·키트 카드 items는 특정 대상(육아맘) 전용 표현 없이 **직장인·프리랜서·N잡러·육아맘 누구나** 읽히도록 범용 문구를 씁니다.
- 키트 카드 `kit.items`는 실제 크티 올인원 스타터 키트(130780) 구성과 일치합니다: `실전 실행 가이드 PDF 34쪽` · `복붙용 AI 프롬프트 30선` · `마켓 세팅 체크리스트 78항목` · `5가지 루트 4주 로드맵`.
- `<meta name="google-site-verification" content="mgAqCzNkf-Hafx-MFRhesnmiX5JUXHTx2pTtI01GIb0" />`(Search Console 소유권 확인)를 `<head>`에 보존합니다.
- FAQ 키워드: 본업·육아와 병행하며 하루 1시간 / 인스타·얼굴 공개 / 비전공자·코딩 / 정말 수익이 나나요 /
  스마트폰만 / 크티·크몽·Etsy·BOOTH / 사업자·세금 / 실행 스타터 키트.
- GitHub Pages로 배포할 때는 이 폴더를 저장소 루트에 두고 Pages 소스(`main` / root)로 지정하면 됩니다(`.nojekyll` 포함, 상대경로만 사용).

## 6. 검증 (`tests/verify.py`)

```bash
cd projects/ai-income-finder
python3 tests/verify.py
```

- 로컬 HTTP 서버를 임의 포트로 띄우고 **Playwright headless Chromium**으로 검사합니다.
- 결과는 콘솔과 `tests/report.json`에 기록, 실패가 있으면 종료 코드 1.
- 작업 환경에 번들된 Chromium 라이브러리(`/workspace/.local/chromium-deps/...`)가 있으면 스크립트가 자동으로 `LD_LIBRARY_PATH`에 추가합니다.
- 검사 항목(총 78개):
  - 정적/SEO: title·description·keywords·OG 5종·Twitter·canonical·JSON-LD FAQ 8문항·h1·유형 카드 5개·CTA
  - 데스크톱 1280: 랜딩/결과 가로 스크롤 0, 히어로 2단, 유형 카드 5열, 로드맵 4열
  - 퀴즈: 진행률(17%→33%…), 이전/다음, 선택 유지, '처음부터' 초기화
  - 5가지 결과 유형 UI 풀 플로우(대표 답변 5세트): 필수 섹션 수량, 결과 URL 파라미터, 문서 title
  - 공유: 결과 링크 복사 → 클립보드 값 = 현재 URL → 새 탭에서 같은 결과·답변 복원 → '다시 테스트하기'
  - 486개 전체 답변 조합 계산(5개 유형 모두 도달, 각 유형 10% 이상) + 유형별 콘텐츠 스키마
  - `config.js` 키트 상태: live(5개 유형 모두 크티 상품 URL 활성) / URL 연결 시 활성 버튼 / 준비 중 + KJI 폴백 / `kitComingSoon` 토글
  - `coupangBanner` 상태: live 활성(쿠팡 파트너스 링크·필수 대가성 문구·결과 최하단) / enabled:false+url / enabled:true+빈 url / 활성 렌더링(필수 안내 문구·CTA 새 탭·결과 최하단) / 모바일 390 가로 넘침 0
  - `siteUrl`·절대 OG/Twitter/canonical URL 일치
  - 모바일 390×844(iPhone 크기, 터치): 랜딩·전 문항·결과 가로 스크롤 0, 옵션 높이 44px↑, CTA·공유 버튼 48px↑, 다시 테스트
  - 콘솔 에러 0 · 페이지 예외 0 · 외부 네트워크 요청 0 · 로컬 리소스 로드 실패 0
  - 결과 화면에서 헤더 '5가지 루트' 클릭 → 랜딩 유형 섹션 복귀
  - `previews/og.png`(1200×630) 자동 생성 + 대표 스크린샷 존재 확인

### 최근 검증 결과 (2026-12-20 KST)
- **78 / 78 통과 · 실패 0건** (`tests/report.json`) — 2026-12-20 범용 타깃 문구 다듬기 후 재검증
- 새 검증: title/description/og:description/section-sub의 `직장인·N잡러·육아맘·비전공자` 순서, FAQ #1 새 제목·답변(직장인 퇴근 후·육아 낮잠), google-site-verification 태그 보존, 5개 유형 문구 범용화(육아 표현 0), 키트 카드 items 4종 일치
- 486 조합 분포: quiet_file 109 / global_niche 83 / micro_webtool 98 / automation_sheet 64 / digital_stationery 132
- 콘솔 에러 0, 페이지 예외 0, 외부 요청 0
- 모바일 390px: 랜딩/퀴즈/결과 모두 `scrollWidth = 390` (가로 스크롤 0)
- 데스크톱 1280px: 랜딩/결과 모두 `scrollWidth = 1280`

### 대표 스크린샷 (`previews/`)
| 파일 | 내용 |
|---|---|
| `landing.png` | 1280×860 랜딩 히어로 |
| `quiz.png` | 1280×860 퀴즈(Q2/6, 진행률 33%, 선택 상태) |
| `result.png` | 1280×860 결과 상단(유형 01) |
| `result_full.png` | 결과 페이지 전체(스크롤 전체 캡처) |
| `og.png` | 1200×630 Open Graph 공유 카드 |
| `landing_mobile.png` / `result_mobile.png` / `roadmap_mobile.png` / `kit_mobile.png` | 390px 모바일 화면 |
| `type_global_niche.png` / `type_micro_webtool.png` / `type_automation_sheet.png` | 다른 유형 결과 상단 예시 |
| `coupang_banner.png` / `coupang_banner_mobile.png` | 쿠팡 파트너스 배너 활성 상태 예시(테스트용 가상 설정) |

## 7. 콘텐츠 원칙 메모

- “무조건 월 1,000만 원” 같은 과장·보장 문구 없음. 초기 수익이 거의 없는 게 정상임을 먼저 밝힘.
- Etsy 개설비($15~19, 화면 표시 금액 확인 필요)·등록비 $0.20, 판매 수수료, BOOTH PayPal 정산,
  크티 생성형 AI 사용 표시 의무, 상표 이슈(예: 불렛저널) 등 실제 걸림돌을 로드맵·실수 항목에 반영.
- 세금·사업자 질문은 일반 정보로만 안내하고 세무사 상담을 권장(세무 조언 아님을 명시).
