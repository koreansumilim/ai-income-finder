/* ==========================================================================
   AI 부수익 루트 1분 진단 — 사이트 설정
   --------------------------------------------------------------------------
   이 파일만 수정하면 사이트에 바로 반영됩니다. (빌드 과정 없음)

   1) 유료 「실행 스타터 키트」 연결 방법
      - kitLinks 안에 유형별 상품 URL(크티·와디즈·크몽 등)을 넣으면
        결과 화면의 키트 버튼이 바로 활성 구매 버튼으로 바뀝니다.
      - 링크가 비어 있는 유형은 자동으로 "준비 중" 상태로 표시되고,
        kitFallbackUrl(기본: KJI 출판 플레이스) 안내 버튼이 붙습니다.
      - 전체 키트를 한 번에 준비 중으로 두고 싶으면 kitComingSoon: true.

   2) 유형 ID (kitLinks의 키)
      quiet_file           → 01 조용한 디지털 파일 제작자
      global_niche         → 02 얼굴 없는 글로벌 틈새 셀러
      micro_webtool        → 03 검색 유입형 마이크로 웹툴 메이커
      automation_sheet     → 04 생활밀착 자동화 시트·템플릿 크리에이터
      digital_stationery   → 05 디지털 문구·플래너 디자이너

   3) 배포 후 siteUrl에는 실제 주소(예: https://아이디.github.io/ai-income-finder/)
      를 넣어 주세요. 비워 두면 공유 링크는 현재 접속 주소를 그대로 사용합니다.

   4) 쿠팡 파트너스 배너 (coupangBanner)
      - enabled: false 로 두면 꺼집니다.
      - 쿠팡 파트너스 사이트 목록에 배포 주소(https://koreansumilim.github.io/ai-income-finder/)를
        등록한 뒤, url에 파트너스 링크(https://...)를 넣고 enabled: true 로 바꾸면
        결과 화면 하단에 배너가 바로 표시됩니다. (현재 1팀 파트너스 추천 링크로 활성화됨)
      - 배너가 표시될 때는 「이 포스팅은 쿠팡 파트너스 활동의 일환으로, 이에 따른
        일정액의 수수료를 제공받습니다.」 필수 안내 문구가 항상 함께 렌더링됩니다.
      - enabled가 true여도 url이 비어 있거나 http(s) 주소가 아니면 배너를 표시하지 않습니다.
   ========================================================================== */

window.AI_INCOME_FINDER_CONFIG = {
  brandName: 'AI 부수익 루트 진단',
  publisherName: 'KJI 출판',

  /* 실행 스타터 키트 가격 표시 (실제 결제는 연결한 마켓 페이지에서 이뤄집니다) */
  kitPriceLabel: '12,900원',
  kitPriceNote: '출시 기념 런칭가 · 가격은 정식 오픈 시 달라질 수 있어요',

  /* true로 바꾸면 연결된 URL이 있어도 모든 키트를 "준비 중"으로 표시합니다. */
  kitComingSoon: false,

  /* 유형별 실행 스타터 키트 상품 URL. 예: 'https://ctee.kr/item/store/000000' */
  kitLinks: {
    quiet_file: 'https://ctee.kr/item/store/130780',
    global_niche: 'https://ctee.kr/item/store/130780',
    micro_webtool: 'https://ctee.kr/item/store/130780',
    automation_sheet: 'https://ctee.kr/item/store/130780',
    digital_stationery: 'https://ctee.kr/item/store/130780'
  },

  /* 키트 링크가 아직 없을 때 보여 줄 안내 페이지 */
  kitFallbackUrl: 'https://ctee.kr/place/kjibooks',
  kitFallbackLabel: 'KJI 출판 플레이스 둘러보기',

  /* 쿠팡 파트너스 배너 (1팀 쿠팡 파트너스 사이트 등록 완료 · 추천 링크 연결로 활성화) */
  coupangBanner: {
    enabled: true,
    title: '이 루트 시작할 때 많이 보는 AI 실전 입문서',
    description: '「된다! 하루 만에 끝내는 챗GPT 활용법」 — 비전공자·초보자도 바로 따라 하는 실무 활용서',
    url: 'https://link.coupang.com/a/jB6jzQKUcS',
    ctaLabel: '쿠팡에서 보기'
  },

  /* 배포 주소 (OG/공유 링크용) */
  siteUrl: 'https://koreansumilim.github.io/ai-income-finder/'
};
