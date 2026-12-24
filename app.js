/* ==========================================================================
   AI 부수익 루트 1분 진단 — app.js
   100% 브라우저 정적 동작 (외부 API·서버 호출 없음)
   ========================================================================== */
(function () {
  'use strict';

  var CFG = window.AI_INCOME_FINDER_CONFIG || {};

  /* ------------------------------------------------------------------------
     1) 문항 정의
     ------------------------------------------------------------------------ */
  var QUESTIONS = [
    {
      id: 'time',
      title: '하루에 AI 부수익에 쓸 수 있는 시간은?',
      hint: '실제로 꾸준히 낼 수 있는 시간을 골라 주세요. 많은 것보다 지속 가능한 쪽이 정답이에요.',
      options: [
        { value: 't30', label: '30분 미만', desc: '틈틈이 조금씩' },
        { value: 't60', label: '1시간 정도', desc: '하루 한 가지씩 꾸준히' },
        { value: 't120', label: '2시간 이상', desc: '제대로 만들어 보고 싶어요' }
      ]
    },
    {
      id: 'style',
      title: '작업할 때 가장 편한 스타일은?',
      hint: '잘해야 하는 것이 아니라, 덜 힘든 쪽을 고르세요.',
      options: [
        { value: 'write', label: '글·정리형', desc: '설명하고 정리하는 게 편해요' },
        { value: 'design', label: '디자인·꾸미기형', desc: '배치하고 꾸미는 게 좋아요' },
        { value: 'system', label: '계산·시트·툴형', desc: '숫자·표·도구 다루기가 편해요' }
      ]
    },
    {
      id: 'device',
      title: '주로 쓸 기기는?',
      hint: '상품을 만들고 등록할 때 실제로 쓰게 될 기기예요.',
      options: [
        { value: 'mobile', label: '스마트폰 위주', desc: 'PC는 거의 안 써요' },
        { value: 'pc', label: 'PC·노트북 사용 가능', desc: '정리하고 만들 시간이 있어요' }
      ]
    },
    {
      id: 'exposure',
      title: '얼굴·SNS 노출은 어디까지 가능한가요?',
      hint: '어느 루트든 얼굴과 인스타 없이 가능하지만, 가능 범위에 따라 방법이 달라져요.',
      options: [
        { value: 'hidden', label: '얼굴·SNS 완전 비노출', desc: '아무도 내 얼굴과 계정을 모르게' },
        { value: 'blog', label: '닉네임·블로그만 가능', desc: '얼굴 없이 글과 닉네임 정도' },
        { value: 'any', label: '상관없음', desc: '노출이 된다면 적극 활용' }
      ]
    },
    {
      id: 'market',
      title: '어느 시장에서 팔아보고 싶나요?',
      hint: '처음부터 넓게 가기보다 한 곳에서 먼저 반응을 보는 편이 안전해요.',
      options: [
        { value: 'kr', label: '국내 (크티·크몽·와디즈)', desc: '한국어로 편하게' },
        { value: 'global', label: '해외 (Etsy·Gumroad·BOOTH)', desc: '달러·엔화로 넓게' },
        { value: 'both', label: '둘 다', desc: '국내로 검증 후 해외까지' }
      ]
    },
    {
      id: 'form',
      title: '어떤 수익 형태가 끌리나요?',
      hint: '만들고 나서 어떻게 돈이 되는지가 마음에 드는 쪽을 고르세요.',
      options: [
        { value: 'file', label: '한 번 만든 디지털 파일', desc: 'PDF·가이드·스티커를 팔아요' },
        { value: 'tool', label: '반복 쓰는 웹툴·구독', desc: '무료 툴을 공개하고 후원·구독으로' },
        { value: 'sheet', label: '템플릿·시트', desc: '가계부·기록·관리 시트를 팔아요' }
      ]
    }
  ];

  /* 결과 화면 '내 답변' 칩에 표시할 이름 */
  var ANSWER_LABELS = {
    time: { t30: '하루 30분 미만', t60: '하루 1시간', t120: '하루 2시간 이상' },
    style: { write: '글·정리형', design: '디자인·꾸미기형', system: '계산·시트·툴형' },
    device: { mobile: '스마트폰 위주', pc: 'PC·노트북 가능' },
    exposure: { hidden: '얼굴·SNS 완전 비노출', blog: '닉네임·블로그만', any: '노출 상관없음' },
    market: { kr: '국내 마켓', global: '해외 마켓', both: '국내+해외' },
    form: { file: '한 번 만든 디지털 파일', tool: '웹툴·구독', sheet: '템플릿·시트' }
  };

  /* ------------------------------------------------------------------------
     2) 점수표 (486개 조합 전수 시뮬레이션으로 분포 조정 완료)
     ------------------------------------------------------------------------ */
  var TYPE_ORDER = ['quiet_file', 'global_niche', 'micro_webtool', 'automation_sheet', 'digital_stationery'];

  var WEIGHTS = {
    t30: { quiet_file: 1, global_niche: 1, micro_webtool: 0, automation_sheet: 1, digital_stationery: 2 },
    t60: { quiet_file: 1, global_niche: 1, micro_webtool: 1, automation_sheet: 1, digital_stationery: 1 },
    t120: { quiet_file: 1, global_niche: 2, micro_webtool: 2, automation_sheet: 1, digital_stationery: 1 },

    write: { quiet_file: 3, global_niche: 1, micro_webtool: 1, automation_sheet: 1, digital_stationery: 0 },
    design: { quiet_file: 1, global_niche: 2, micro_webtool: 0, automation_sheet: 0, digital_stationery: 4 },
    system: { quiet_file: 0, global_niche: 0, micro_webtool: 3, automation_sheet: 3, digital_stationery: 0 },

    mobile: { quiet_file: 2, global_niche: 1, micro_webtool: -3, automation_sheet: 1, digital_stationery: 2 },
    pc: { quiet_file: 1, global_niche: 1, micro_webtool: 2, automation_sheet: 2, digital_stationery: 1 },

    hidden: { quiet_file: 1, global_niche: 0, micro_webtool: 1, automation_sheet: 1, digital_stationery: 0 },
    blog: { quiet_file: 2, global_niche: 0, micro_webtool: 1, automation_sheet: 0, digital_stationery: 1 },
    any: { quiet_file: 0, global_niche: 1, micro_webtool: 1, automation_sheet: 0, digital_stationery: 1 },

    kr: { quiet_file: 2, global_niche: -2, micro_webtool: 0, automation_sheet: 2, digital_stationery: 3 },
    global: { quiet_file: -1, global_niche: 4, micro_webtool: 1, automation_sheet: -1, digital_stationery: 1 },
    both: { quiet_file: 1, global_niche: 2, micro_webtool: 1, automation_sheet: 1, digital_stationery: 1 },

    file: { quiet_file: 4, global_niche: 3, micro_webtool: 0, automation_sheet: 0, digital_stationery: 3 },
    tool: { quiet_file: 0, global_niche: 0, micro_webtool: 5, automation_sheet: 1, digital_stationery: 0 },
    sheet: { quiet_file: 1, global_niche: 1, micro_webtool: 1, automation_sheet: 4, digital_stationery: 3 }
  };

  /* ------------------------------------------------------------------------
     3) 결과 유형 5가지
     ------------------------------------------------------------------------ */
  var TYPES = {
    quiet_file: {
      id: 'quiet_file',
      num: '01',
      name: '조용한 디지털 파일 제작자',
      cardLine: 'PDF 가이드·체크리스트로 크티·크몽에서 팔기',
      sub: 'PDF 가이드 · 체크리스트 · 전자책 | 크티 · 크몽',
      tagline: '말 없이 파일 하나가 알아서 팔리게',
      desc: '내가 이미 겪어본 일을 AI로 정리해 15~30쪽 PDF 가이드나 체크리스트로 만들고, 크티(CTEE)·크몽에 올려두는 방식이에요. 얼굴도 인스타도 필요 없고, 상품 링크가 검색에 걸리면 자는 시간에도 조금씩 팔립니다.',
      why: [
        '손으로 정리하고 설명하는 일이 편한 스타일이라, PDF 가이드·체크리스트가 가장 빨리 완성되는 첫 상품이에요.',
        '크티·크몽은 팔로워보다 검색어와 카테고리로 유입되는 마켓이라 얼굴과 SNS 없이도 노출될 수 있어요.',
        '한 번 만든 파일은 수정할 일이 적어서, 하루 30분~1시간을 쪼개 써도 4주 안에 첫 상품을 올릴 수 있어요.'
      ],
      stats: {
        firstProduct: '2~3주',
        firstSale: '2~6주',
        priceRange: '3,000~9,900원'
      },
      roadmap: [
        {
          week: '1주차',
          title: '팔 주제 하나만 고르기',
          tasks: [
            '내가 남보다 조금 더 아는 것 3가지 적기 (업무 노하우, 가계부·생활 정리, 여행 준비, 공부법 등)',
            '크티·크몽에서 비슷한 상품 5개를 찾아 가격·구성·후기 수만 메모하기',
            'AI에게 "초보자용 15쪽 목차"를 뽑아 달라고 해서 목차 1장 만들기',
            '첫 상품 가격은 3,000~9,900원 중 부담 없는 금액으로 정하기'
          ]
        },
        {
          week: '2주차',
          title: '15~25쪽 PDF 초안 만들기',
          tasks: [
            '1주차 목차를 AI로 항목별 초안으로 늘리기 (각 항목 3~5줄)',
            '미리캔버스나 Canva 무료 버전으로 표지 + 본문 템플릿 만들기',
            '맨 뒤에 바로 쓰는 체크리스트 1장 넣기 (재방문·후기에 가장 중요)',
            'AI가 쓴 내용은 직접 읽으며 사실 확인·내 경험으로 고치기'
          ]
        },
        {
          week: '3주차',
          title: '크티·크몽에 등록하기',
          tasks: [
            '상품명을 "[무엇] [형식] [누구용]" 형태로 짓기 (예: 직장인·N잡러용 업무 정리 체크리스트 PDF)',
            '썸네일 3장 준비: 표지 / 미리보기 페이지 / 이 파일로 얻는 것',
            '상세 설명에 목차·대상·분량·환불 규정을 솔직하게 적기',
            '크티는 생성형 AI 사용 여부를 반드시 선택 (파일 기준으로 정직하게)'
          ]
        },
        {
          week: '4주차',
          title: '첫 반응 보고 다듬기',
          tasks: [
            '지인 1~2명에게 무료로 보내고 "어디가 이해 안 되는지" 물어보기',
            '질문이 많았던 부분을 보강하고 2판으로 다시 올리기',
            '다른 주제로 2번째 상품 기획 시작 (한 번 만든 템플릿 재사용)',
            '첫 후기가 달리면 가격을 20~30% 올려 보기'
          ]
        }
      ],
      tools: [
        { name: 'ChatGPT · Claude (무료)', use: '목차·초안 작성, 쉬운 말로 고치기' },
        { name: '미리캔버스 · Canva', use: '표지와 본문 페이지 디자인' },
        { name: '구글 문서', use: '원고 정리와 맞춤법 확인' },
        { name: '크티 (ctee.kr)', use: '국내 대표 디지털 파일 판매 마켓' },
        { name: '크몽', use: '검색 유입이 큰 재능·디지털 상품 마켓' },
        { name: 'PDF 내보내기', use: '문서를 판매용 PDF로 저장·용량 줄이기' }
      ],
      mistakes: [
        '완벽한 50쪽을 만들려다 등록을 못 하는 것 — 15쪽이어도 올려야 반응을 봅니다.',
        '제목을 멋있게만 짓고 사람들이 검색할 단어를 빼는 것.',
        'AI 초안을 검수 없이 그대로 올리는 것 — 틀린 정보는 환불 사유가 됩니다.',
        '시장 가격을 확인하지 않고 처음부터 3만 원 이상으로 부르는 것.'
      ],
      reality: '첫 상품 공개까지 2~3주, 첫 판매까지는 보통 2~6주가 걸려요. 처음 한 달은 판매 0건이어도 이상한 게 아니고, 월 0~3만 원대가 현실적인 출발선입니다. 후기가 2~3개 쌓였을 때 가격을 올리는 쪽이 훨씬 안전합니다.',
      kit: {
        name: 'PDF 첫 상품 실행 스타터 키트',
        desc: '목차 짜기부터 크티·크몽 등록까지, 빈 화면 앞에서 멈추지 않게 순서대로 따라 하는 묶음이에요.',
        items: [
          '실전 실행 가이드 PDF 34쪽',
          '복붙용 AI 프롬프트 30선',
          '마켓 세팅 체크리스트 78항목',
          '5가지 루트 4주 로드맵'
        ]
      }
    },

    global_niche: {
      id: 'global_niche',
      num: '02',
      name: '얼굴 없는 글로벌 틈새 셀러',
      cardLine: '서울 가이드·스티커·디지털 굿즈로 Etsy·BOOTH에서 팔기',
      sub: '가이드 PDF · 스티커 · 디지털 굿즈 | Etsy · Gumroad · BOOTH',
      tagline: '한국에서 만든 파일, 달러와 엔화로 팔리는',
      desc: '한국 시각의 여행 가이드 PDF, 한글 스티커, 디지털 굿즈를 번역기와 AI로 영어·일본어로 바꿔 Etsy·Gumroad·BOOTH에 올리는 방식이에요. 해외 구매자는 셀러의 얼굴보다 상품 사진과 설명을 보고 삽니다.',
      why: [
        '해외 마켓 구매자는 얼굴과 팔로워보다 검색 키워드·상품 사진을 봅니다. 노출 부담이 가장 적은 루트예요.',
        'Etsy는 검색으로, BOOTH는 취향 태그와 팬덤으로 유입되는 구조라 처음부터 유명하지 않아도 됩니다.',
        '한 번 만든 파일을 언어와 통화만 바꿔 여러 마켓에 올릴 수 있어, 하나의 작업으로 수익 줄기를 여러 개 만들 수 있어요.'
      ],
      stats: {
        firstProduct: '2~4주',
        firstSale: '3~8주',
        priceRange: 'USD 5~15 / JPY 500~1,500'
      },
      roadmap: [
        {
          week: '1주차',
          title: '팔 틈새 상품 하나 고르기',
          tasks: [
            'Etsy·BOOTH에서 잘 팔리는 한국 소재 찾기 (서울 여행, 한글 문구, K-다이어리 등)',
            '경쟁 상품 5개의 가격·구성·리뷰 수를 표로 정리하기',
            '첫 마켓은 한 곳만 고르기 (영어권 Etsy 또는 일본 BOOTH)',
            '내 상품 한 줄 소개를 한국어·영어(일본어)로 각각 적어 보기'
          ]
        },
        {
          week: '2주차',
          title: 'PDF·스티커 1종 제작',
          tasks: [
            'A4 15쪽 가이드 또는 PNG 스티커 세트 한 종류 만들기',
            'DeepL·파파고로 번역하고, AI에게 원어민이 자연스럽게 고쳐 달라고 하기',
            '상품 썸네일 5장 만들기 (표지·미리보기·사용 예시 사진)',
            '사용한 폰트·이미지의 상업용 라이선스 확인하기'
          ]
        },
        {
          week: '3주차',
          title: '마켓 계정 세팅 + 첫 등록',
          tasks: [
            'Etsy: Payoneer 연결 → 개설비 확인·결제 → 2단계 인증까지 마치기',
            'BOOTH: 계정 만들고 PayPal 정산 연결 확인하기',
            '상품 등록: 제목·설명·태그·가격(USD 5~15 / JPY 500~1,500) 입력',
            'AI로 만든 부분은 마켓 규정에 맞게 표기하고 사용 범위를 설명하기'
          ]
        },
        {
          week: '4주차',
          title: '검색어 다듬고 2종으로 늘리기',
          tasks: [
            'Etsy 태그 13칸을 실제 검색어로 채우기 (서울, Korea, printable 등)',
            'BOOTH 태그와 카테고리 점검, 리뷰 요청 메시지 준비',
            '반응이 좋은 1종의 색상·언어 변형을 추가 상품으로 올리기',
            '수수료(판매 6.5%+결제 수수료, 등록 $0.20 등)를 뺀 실제 수익 계산하기'
          ]
        }
      ],
      tools: [
        { name: 'Canva · 미리캔버스', use: '가이드 PDF·스티커 디자인' },
        { name: 'DeepL · 파파고', use: '영어·일본어 번역' },
        { name: 'ChatGPT · Claude (무료)', use: '원어민 느낌으로 설명·제목 다듬기' },
        { name: 'Etsy', use: '영어권 대표 디지털 상품 마켓' },
        { name: 'BOOTH', use: '일본 취향 상품 마켓 (PayPal 정산)' },
        { name: 'Payoneer · Gumroad', use: '해외 정산용 계정 / 수수료 낮은 대안 마켓' }
      ],
      mistakes: [
        '첫 주에 Etsy·BOOTH·Gumroad를 동시에 여는 것 — 한 곳을 먼저 익혀야 합니다.',
        '번역을 다듬지 않고 그대로 올리는 것 — 어색한 문장은 신뢰를 잃어요.',
        '캐릭터·브랜드·명품 로고처럼 상표권이 있는 소재를 쓰는 것.',
        '수수료와 환전 비용을 빼지 않고 가격을 정하는 것.'
      ],
      reality: 'Etsy는 한국 계정 기준 개설비(최근 사례 $15~19, 화면 표시 금액 확인 필요)와 상품당 $0.20 등록비가 먼저 나가요. 첫 3개월은 문의 응대와 번역 수정에 시간이 더 들고, 첫 판매까지 보통 3~8주가 걸립니다. BOOTH는 계정과 PayPal 정산 준비가 먼저 필요해요.',
      kit: {
        name: '글로벌 첫 판매 실행 스타터 키트',
        desc: 'Etsy·BOOTH 계정 세팅부터 영어·일본어 상품 등록까지, 막히기 쉬운 순서를 그대로 따라 하는 묶음이에요.',
        items: [
          '실전 실행 가이드 PDF 34쪽',
          '복붙용 AI 프롬프트 30선',
          '마켓 세팅 체크리스트 78항목',
          '5가지 루트 4주 로드맵'
        ]
      }
    },

    micro_webtool: {
      id: 'micro_webtool',
      num: '03',
      name: '검색 유입형 마이크로 웹툴 메이커',
      cardLine: '무료 웹툴을 공개하고 후원·구독으로 전환하기',
      sub: '한 가지 일만 잘하는 무료 웹툴 | 후원 · 구독 · 프리미엄',
      tagline: '검색으로 찾아오는 작은 도구 하나',
      desc: '배달비 나누기 계산기, 이미지 크기 변환기, 월세·정산 계산기처럼 한 가지 일만 잘하는 무료 웹툴을 만들어 공개하고, 하단의 후원이나 프리미엄 버전·구독으로 수익을 붙이는 방식이에요. AI에게 코드를 부탁하면 비전공자도 HTML 파일 하나로 시작할 수 있습니다.',
      why: [
        '계산·툴 다루기가 편한 스타일이라 직접 써보고 고치는 웹툴 제작이 오래 갑니다.',
        '사람들은 문제가 생길 때 검색해서 도구를 찾습니다. 광고비와 팔로워 없이도 유입이 생기는 구조예요.',
        '무료 툴은 하나씩 쌓일수록 검색 자산이 됩니다. 하나가 아니라 여러 개를 굴리는 복리형 루트예요.'
      ],
      stats: {
        firstProduct: '1~2주',
        firstSale: '1~3개월',
        priceRange: '후원 1,000~5,000원 / 프리미엄 9,900원~'
      },
      roadmap: [
        {
          week: '1주차',
          title: '작은 문제 하나로 좁히기',
          tasks: [
            '내가 자주 계산하거나 반복하는 일 5개 적기 (원가 계산, 시간표, 단위 변환 등)',
            '네이버·구글에 검색했을 때 사람들이 실제로 찾는 주제인지 확인하기',
            '"한 화면에서 버튼 몇 번이면 끝나는" 기능 하나로 줄이기',
            '비슷한 무료 툴 3개를 써보고 아쉬운 점 메모하기'
          ]
        },
        {
          week: '2주차',
          title: 'AI로 1차 버전 만들기',
          tasks: [
            'AI에게 화면 구성·기능·예외 경우를 설명하고 HTML/CSS/JS 한 파일로 받기',
            'PC 크롬에서 직접 클릭해 오류·잘못된 계산 확인하기',
            '스마트폰 크기(390px)에서 글자와 버튼이 넘치지 않는지 확인하기',
            '입력값이 서버로 전송되지 않는다는 개인정보 안내 문구 넣기'
          ]
        },
        {
          week: '3주차',
          title: '무료 공개 + 검색 세팅',
          tasks: [
            'GitHub Pages 또는 Netlify에 무료로 배포하기',
            '제목·설명·FAQ에 사람들이 검색할 표현을 자연스럽게 넣기',
            '사용법 3줄과 "이럴 때 쓰세요" 예시 넣기',
            '지인 3명에게 써보게 하고 어디서 멈추는지 보기'
          ]
        },
        {
          week: '4주차',
          title: '수익 버튼 달기',
          tasks: [
            '도구 아래에 작은 후원 버튼 붙이기 (Ko-fi·크티 후원 등)',
            '인기 기능은 무료, 저장·인쇄·자동화는 프리미엄(9,900원~)으로 나누기',
            '방문 기록을 보고 어떤 검색어로 들어오는지 확인하기',
            '반응 좋은 도구 주제로 2번째 웹툴 기획하기'
          ]
        }
      ],
      tools: [
        { name: 'ChatGPT · Claude (무료)', use: 'HTML/CSS/JS 코드 작성과 오류 수정' },
        { name: '크롬 브라우저', use: '내 PC에서 직접 클릭해 동작 확인 (개발자도구)' },
        { name: 'GitHub Pages · Netlify', use: '무료 웹 호스팅과 자동 배포' },
        { name: 'Canva', use: '작은 아이콘·미리보기 이미지 제작' },
        { name: 'Ko-fi · 크티 후원', use: '무료 툴 후원 받기' },
        { name: 'Gumroad', use: '프리미엄 버전·파일 판매 링크' }
      ],
      mistakes: [
        '기능 10개를 넣으려다 첫 버전을 공개하지 못하는 것 — 하나만 완벽하게.',
        '아무도 검색하지 않는 이름을 붙이는 것 — 결과 이름이 아니라 사람들이 찾는 말로.',
        '무료 툴 첫 화면에 후원 버튼을 크게 붙여 이탈하게 만드는 것.',
        '스마트폰 화면 확인 없이 공개하는 것 — 유입 대부분이 모바일입니다.'
      ],
      reality: '만드는 건 빨라도 첫 방문자가 검색에서 오기까지 1~3개월이 걸려요. 후원은 방문자 1,000명당 1~5명꼴로 드물기 때문에, 처음엔 "무료 도구로 검색 유입 만들기 → 반응이 좋은 도구에만 프리미엄·키트 붙이기" 순서가 현실적입니다.',
      kit: {
        name: '마이크로 웹툴 실행 스타터 키트',
        desc: '주제 고르기부터 무료 배포, 후원 버튼 붙이기까지 한 파일로 끝내는 웹툴 제작 묶음이에요.',
        items: [
          '실전 실행 가이드 PDF 34쪽',
          '복붙용 AI 프롬프트 30선',
          '마켓 세팅 체크리스트 78항목',
          '5가지 루트 4주 로드맵'
        ]
      }
    },

    automation_sheet: {
      id: 'automation_sheet',
      num: '04',
      name: '생활밀착 자동화 시트·템플릿 크리에이터',
      cardLine: '가계부·일정 관리·업무/셀러 자동화 시트로 크티·와디즈에서 팔기',
      sub: '가계부 · 일정 관리 · 업무/셀러 자동화 시트 | 크티 · 크몽 · 와디즈',
      tagline: '매달 쓰는 시트 하나가 반복 구매를 만든다',
      desc: '가계부, 일정·업무 관리, 셀러 주문·원가 관리처럼 매주·매달 반복해서 쓰는 구글 시트 템플릿을 만드는 방식이에요. 한 번 구조를 만들면 시즌별·버전별 상품을 계속 찍어낼 수 있습니다.',
      why: [
        '계산과 시트가 편한 스타일이라 자동 합계·조건부 서식 같은 기능을 상품의 무기로 만들 수 있어요.',
        '시트는 한 번 사서 계속 쓰는 상품이라, 만족하면 후기와 업데이트 버전 재구매가 붙습니다.',
        '국내 크티·크몽·와디즈 모두 시트 템플릿을 팔 수 있고, 가계부·업무 자동화·셀러 관리 시트 검색어가 꾸준히 검색돼요.'
      ],
      stats: {
        firstProduct: '2~3주',
        firstSale: '2~6주',
        priceRange: '5,000~15,000원'
      },
      roadmap: [
        {
          week: '1주차',
          title: '반복해서 쓰는 표 하나 고르기',
          tasks: [
            '내가 매주·매달 쓰는 표 3개 적기 (가계부, 일정·업무 기록, 주문·원가표 등)',
            '크티·크몽에서 비슷한 시트 5개 찾아 가격·포함 기능·후기 확인하기',
            '"무료로 쓸 수 있는 범위"와 "유료 업그레이드"를 나눠 구상하기',
            '시트 이름과 대상(예: 맞벌이 가계부, 초보 셀러 원가표) 정하기'
          ]
        },
        {
          week: '2주차',
          title: '구글 시트 템플릿 제작',
          tasks: [
            '입력 시트 / 요약 대시보드 / 예시 데이터 시트로 나눠 만들기',
            'SUMIF·피벗 테이블·체크박스·조건부 서식으로 자동 계산 넣기',
            '수식이 지워지지 않게 보호 범위를 설정하고 사용법 1장 쓰기',
            '스마트폰 구글 시트 앱에서도 입력이 되는지 확인하기'
          ]
        },
        {
          week: '3주차',
          title: '등록 + 데모 만들기',
          tasks: [
            '"복사해서 내 드라이브에 저장" 링크가 잘 작동하는지 확인하기',
            '크티·크몽·와디즈 중 한 곳에 등록하기',
            '썸네일 3장: 대시보드 화면 / 입력 화면 / 이 시트로 얻는 것',
            '30초 데모 영상(화면 녹화)과 상세 설명 작성하기'
          ]
        },
        {
          week: '4주차',
          title: '후기 받고 시즌 버전 늘리기',
          tasks: [
            '첫 구매자에게 "막히는 부분" 질문하고 사용법 보강하기',
            '시즌 버전 만들기 (연말 가계부 정산, 새학기 일정표, 새해 목표)',
            '모바일 입력 전용 버전이나 색상 변형 추가하기',
            '후기 2개가 쌓이면 가격을 20% 올려 보기'
          ]
        }
      ],
      tools: [
        { name: 'Google 스프레드시트', use: '템플릿 제작·공유 (무료)' },
        { name: 'Google 설문지', use: '스마트폰 입력용 폼 연결' },
        { name: 'Canva', use: '썸네일·표지 이미지' },
        { name: 'ChatGPT · Claude (무료)', use: '수식 작성과 사용 가이드 초안' },
        { name: '크티 · 크몽 · 와디즈', use: '국내 시트 템플릿 판매 마켓' },
        { name: '화면 녹화 (무료)', use: '30초 데모 영상 제작' }
      ],
      mistakes: [
        '수식은 많은데 사용 설명이 없는 템플릿 — 초보는 첫 화면에서 포기합니다.',
        '예시 데이터 없이 빈칸만 주는 것 — 어떻게 쓰는지 보여줘야 팔려요.',
        '엑셀·구글 시트 호환 안내를 빼는 것.',
        '1,000원대에 팔아서 수정·문의 응대 시간을 못 버는 것.'
      ],
      reality: '무료 가계부 앱이 많아 기능만으로는 잘 팔리지 않아요. "초보 세팅 + 3분 사용 가이드"가 붙어야 5,000~15,000원에 팔립니다. 첫 판매까지 2~6주가 흔하고, 연말 가계부·새학기 일정표처럼 시즌에 맞추면 유입이 커져요.',
      kit: {
        name: '자동화 시트 실행 스타터 키트',
        desc: '가계부·업무 자동화 시트 기획부터 수식, 마켓 등록 문구까지 초보 셀러가 바로 따라 하는 묶음이에요.',
        items: [
          '실전 실행 가이드 PDF 34쪽',
          '복붙용 AI 프롬프트 30선',
          '마켓 세팅 체크리스트 78항목',
          '5가지 루트 4주 로드맵'
        ]
      }
    },

    digital_stationery: {
      id: 'digital_stationery',
      num: '05',
      name: '디지털 문구·플래너 디자이너',
      cardLine: '굿노트 속지·스티커·다이어리 PDF로 크티·Etsy에서 팔기',
      sub: '굿노트 속지 · 한 줄 일기 · 습관 트래커 · 스티커 | 크티 · 크몽 · Etsy',
      tagline: '꾸미는 손이 그대로 파일 상품이 된다',
      desc: '태블릿 필기 앱에서 쓰는 다이어리 속지, 한 줄 일기, 습관 트래커, 스티커, 하이퍼링크 플래너를 PDF·PNG로 만들어 파는 방식이에요. 디자인 감각이 곧 상품 경쟁력이라 비전공자도 감각만 있으면 시작할 수 있습니다.',
      why: [
        '꾸미고 배치하는 걸 좋아하는 스타일이라 표지·속지 디자인 완성도가 그대로 무기가 됩니다.',
        '태블릿 필기 앱 사용자는 매달·매년 새 속지를 찾습니다. 한 줄 일기·습관 트래커 같은 검색어가 꾸준해요.',
        '한 세트로 여러 페이지를 만들기 때문에 색상 변형·세트 상품으로 재고 없이 계속 파생 상품을 만들 수 있어요.'
      ],
      stats: {
        firstProduct: '3~4주',
        firstSale: '3~6주',
        priceRange: '4,500~9,900원'
      },
      roadmap: [
        {
          week: '1주차',
          title: '테마와 속지 구성 정하기',
          tasks: [
            '내가 쓰고 싶은 속지 주제 1개 고르기 (한 줄 일기, 습관 트래커, 가계부, 스터디 플래너 등)',
            '크티·Etsy에서 인기 속지 10개를 저장해 공통점 찾기',
            '세트 구성 확정: 표지 + 속지 5~8종 + A4 프린트 버전',
            '색감·폰트 방향 1가지만 정하고 스와치 만들기'
          ]
        },
        {
          week: '2주차',
          title: '속지 디자인 제작',
          tasks: [
            'Canva·미리캔버스·Figma 무료 버전으로 A4/A5 속지 제작하기',
            '상업용 무료 폰트만 사용하기 (폰트 라이선스 표에 기록)',
            '굿노트용 탭 하이퍼링크와 페이지 번호 넣기',
            '표지 일러스트가 필요하면 AI 이미지로 분위기만 더하기'
          ]
        },
        {
          week: '3주차',
          title: '필기 테스트 + 등록',
          tasks: [
            '태블릿 필기 앱에 넣어 필기감·여백·링크 작동 확인하기',
            'PDF·PNG로 내보내고 파일 용량·페이지 순서 점검하기',
            '크티·크몽(또는 Etsy·BOOTH)에 등록하고 상세 이미지 5장 만들기',
            'AI 생성 표시가 필요한 부분을 마켓 규정대로 표기하기'
          ]
        },
        {
          week: '4주차',
          title: '변형·시즌 상품으로 늘리기',
          tasks: [
            '색상 3종·2027년 버전처럼 같은 디자인의 변형 상품 만들기',
            '구매자에게 사용 스크린샷을 부탁하고 후기 받기',
            '상품명에 상표 등록된 단어가 없는지 확인하기 (예: 불렛저널은 주의)',
            '2번째 테마 제작을 시작해 상품 2종으로 늘리기'
          ]
        }
      ],
      tools: [
        { name: 'Canva · 미리캔버스 · Figma', use: '속지·표지 디자인 (무료)' },
        { name: '굿노트 · 노타빌리티', use: '실제 필기감·링크 검수' },
        { name: '키노트 · 파워포인트', use: '여백 잡기 편한 페이지 제작 도구' },
        { name: 'AI 이미지 생성', use: '표지 일러스트·배경 패턴' },
        { name: '크티 · 크몽', use: '국내 디지털 문구 판매' },
        { name: 'Etsy · BOOTH', use: '해외·일본 디지털 굿즈 판매' }
      ],
      mistakes: [
        '폰트 라이선스를 확인하지 않고 상업용 폰트를 쓰는 것 — 상품이 내려갈 수 있어요.',
        '속지만 20종 만들고 표지·상세 이미지를 대충 하는 것.',
        '필기 테스트 없이 내보내 필기선이 깨지는 것.',
        '상표 등록된 단어를 상품명에 쓰는 것 (예: 불렛저널은 등록상표 이슈로 빼야 함).'
      ],
      reality: '디자인에 시간이 가장 많이 드는 유형이에요. 첫 세트 완성까지 3~4주, 첫 판매까지 3~6주가 흔합니다. 무료 속지가 많으니 "테마 통일감 + 사용 예시 이미지 + 4,500~9,900원"이 현실적인 첫 가격대입니다.',
      kit: {
        name: '디지털 문구 첫 판매 실행 스타터 키트',
        desc: '속지 세트 기획부터 필기 검수, 크티·Etsy 등록까지 디자인 초보가 순서대로 끝내는 묶음이에요.',
        items: [
          '실전 실행 가이드 PDF 34쪽',
          '복붙용 AI 프롬프트 30선',
          '마켓 세팅 체크리스트 78항목',
          '5가지 루트 4주 로드맵'
        ]
      }
    }
  };

  /* ------------------------------------------------------------------------
     4) 상태 및 DOM
     ------------------------------------------------------------------------ */
  var state = {
    index: 0,
    answers: {},
    currentType: null
  };

  function $(sel, root) { return (root || document).querySelector(sel); }
  function $all(sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); }

  var els = {
    body: document.body,
    landing: $('#view-landing'),
    types: $('#types'),
    quiz: $('#quiz'),
    result: $('#result'),
    faq: $('#faq'),
    progressFill: $('#quiz-progress-fill'),
    progressBar: $('#quiz-progress'),
    counter: $('#quiz-counter'),
    qTitle: $('#quiz-title'),
    qHint: $('#quiz-hint'),
    options: $('#quiz-options'),
    prevBtn: $('#quiz-prev'),
    nextBtn: $('#quiz-next'),
    restartMini: $('#quiz-restart')
  };

  /* ------------------------------------------------------------------------
     5) 점수 계산
     ------------------------------------------------------------------------ */
  function computeScores(answers) {
    var scores = {};
    TYPE_ORDER.forEach(function (t) { scores[t] = 0; });
    QUESTIONS.forEach(function (q) {
      var w = WEIGHTS[answers[q.id]];
      if (!w) return;
      TYPE_ORDER.forEach(function (t) { scores[t] += (w[t] || 0); });
    });
    return scores;
  }

  function computeType(answers) {
    var scores = computeScores(answers);
    var best = TYPE_ORDER[0];
    var bestScore = -Infinity;
    TYPE_ORDER.forEach(function (t) {
      // 동점이면 TYPE_ORDER 앞순서 우선 (안정적 결과)
      if (scores[t] > bestScore) { bestScore = scores[t]; best = t; }
    });
    return { type: best, scores: scores };
  }

  function answersAreComplete(answers) {
    return QUESTIONS.every(function (q) {
      return answers[q.id] && WEIGHTS[answers[q.id]] && Object.prototype.hasOwnProperty.call(ANSWER_LABELS[q.id], answers[q.id]);
    });
  }

  function orderedAnswers(answers) {
    var out = [];
    QUESTIONS.forEach(function (q) { out.push(answers[q.id]); });
    return out;
  }

  function normalizeAnswers(raw) {
    // raw: array of option values in question order
    if (!raw || raw.length !== QUESTIONS.length) return null;
    var answers = {};
    for (var i = 0; i < QUESTIONS.length; i++) {
      var q = QUESTIONS[i];
      var v = raw[i];
      var ok = q.options.some(function (o) { return o.value === v; });
      if (!ok) return null;
      answers[q.id] = v;
    }
    return answers;
  }

  /* ------------------------------------------------------------------------
     6) URL 공유 / 복원
     ------------------------------------------------------------------------ */
  function buildShareQuery(typeId, answers) {
    return '?r=' + encodeURIComponent(typeId) + '&a=' + encodeURIComponent(orderedAnswers(answers).join('-'));
  }

  function buildShareUrl(typeId, answers) {
    var base = (CFG.siteUrl && CFG.siteUrl.trim()) ? CFG.siteUrl.trim() : location.href.split(/[?#]/)[0];
    base = base.replace(/[?&]+$/, '');
    return base + buildShareQuery(typeId, answers);
  }

  function readSharedState() {
    var params;
    try { params = new URLSearchParams(location.search); } catch (e) { return null; }
    var a = params.get('a');
    if (!a) return null;
    var answers = normalizeAnswers(a.split('-'));
    if (!answers) return null;
    var computed = computeType(answers).type;
    var r = params.get('r');
    // 검증: 주소의 r이 실제 점수 계산과 다르면 계산 결과를 신뢰
    return { type: (r && TYPES[r] && r === computed) ? r : computed, answers: answers };
  }

  function syncUrl(typeId, answers) {
    try {
      // 주소창에는 현재 접속 주소 기준의 상대 쿼리만 붙인다 (siteUrl이 다른 도메인이어도 안전).
      history.replaceState({ view: 'result' }, '', buildShareQuery(typeId, answers));
    } catch (e) { /* file:// 등에서 실패해도 결과 표시에는 영향 없음 */ }
  }

  function clearUrl() {
    try { history.replaceState({ view: 'landing' }, '', location.href.split(/[?#]/)[0]); } catch (e) {}
  }

  /* ------------------------------------------------------------------------
     7) 화면 전환
     ------------------------------------------------------------------------ */
  var BASE_TITLE = document.title;

  function setView(view) {
    els.body.setAttribute('data-view', view);
    if (view === 'landing') {
      els.landing.hidden = false;
      els.types.hidden = false;
      els.quiz.hidden = true;
      els.result.hidden = true;
      document.title = BASE_TITLE;
    } else if (view === 'quiz') {
      els.landing.hidden = true;
      els.types.hidden = true;
      els.quiz.hidden = false;
      els.result.hidden = true;
    } else if (view === 'result') {
      els.landing.hidden = true;
      els.types.hidden = true;
      els.quiz.hidden = true;
      els.result.hidden = false;
      var t = TYPES[state.currentType];
      if (t) document.title = t.name + ' | ' + (CFG.brandName || BASE_TITLE);
    }
  }

  function scrollToEl(el, focusSel) {
    if (!el) return;
    try { el.scrollIntoView({ behavior: 'auto', block: 'start' }); } catch (e) { el.scrollIntoView(); }
    if (focusSel) {
      var f = $(focusSel, el);
      if (f && typeof f.focus === 'function') { try { f.focus({ preventScroll: true }); } catch (e2) { f.focus(); } }
    }
  }

  /* ------------------------------------------------------------------------
     8) 퀴즈
     ------------------------------------------------------------------------ */
  function startQuiz(reset) {
    if (reset) { state.answers = {}; state.index = 0; state.currentType = null; }
    clearUrl();
    setView('quiz');
    renderQuestion();
    scrollToEl(els.quiz, '#quiz-title');
  }

  function renderQuestion() {
    var q = QUESTIONS[state.index];
    var selected = state.answers[q.id];
    var total = QUESTIONS.length;
    var pct = Math.round(((state.index + 1) / total) * 100);

    els.counter.textContent = 'Q' + (state.index + 1) + ' / ' + total;
    els.qTitle.textContent = q.title;
    els.qHint.textContent = q.hint;
    els.progressFill.style.width = pct + '%';
    els.progressBar.setAttribute('aria-valuenow', String(pct));
    els.progressBar.setAttribute('aria-valuetext', (state.index + 1) + '번째 질문 / 전체 ' + total + '문항');

    var html = '';
    q.options.forEach(function (o, i) {
      var checked = selected === o.value;
      html += '<button type="button" class="option' + (checked ? ' is-selected' : '') + '" role="radio" aria-checked="' + (checked ? 'true' : 'false') + '" data-value="' + o.value + '" tabindex="' + (checked || (!selected && i === 0) ? '0' : '-1') + '">' +
        '<span class="option-radio" aria-hidden="true"></span>' +
        '<span class="option-text"><span class="option-label">' + o.label + '</span><span class="option-desc">' + o.desc + '</span></span>' +
        '</button>';
    });
    els.options.innerHTML = html;

    els.prevBtn.disabled = state.index === 0;
    els.nextBtn.disabled = !selected;
    els.nextBtn.textContent = state.index === total - 1 ? '결과 보기 →' : '다음 →';
    els.nextBtn.setAttribute('aria-label', state.index === total - 1 ? '진단 결과 보기' : '다음 질문');
    if (els.restartMini) {
      els.restartMini.hidden = Object.keys(state.answers).length === 0;
    }
  }

  function selectOption(btn) {
    var q = QUESTIONS[state.index];
    var value = btn.getAttribute('data-value');
    if (!q.options.some(function (o) { return o.value === value; })) return;
    state.answers[q.id] = value;
    $all('.option', els.options).forEach(function (el) {
      var on = el.getAttribute('data-value') === value;
      el.classList.toggle('is-selected', on);
      el.setAttribute('aria-checked', on ? 'true' : 'false');
      el.setAttribute('tabindex', on ? '0' : '-1');
    });
    els.nextBtn.disabled = false;
    if (els.restartMini) els.restartMini.hidden = false;
  }

  function goNext() {
    var q = QUESTIONS[state.index];
    if (!state.answers[q.id]) return;
    if (state.index >= QUESTIONS.length - 1) {
      finishQuiz();
    } else {
      state.index += 1;
      renderQuestion();
      scrollToEl(els.quiz, '#quiz-title');
    }
  }

  function goPrev() {
    if (state.index === 0) return;
    state.index -= 1;
    renderQuestion();
    scrollToEl(els.quiz, '#quiz-title');
  }

  function finishQuiz() {
    if (!answersAreComplete(state.answers)) return;
    var typeId = computeType(state.answers).type;
    state.currentType = typeId;
    renderResult(typeId, state.answers);
    syncUrl(typeId, state.answers);
    setView('result');
    scrollToEl(els.result, '#result-title');
  }

  /* ------------------------------------------------------------------------
     9) 결과 렌더링
     ------------------------------------------------------------------------ */
  function escapeHtml(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }

  function getKitState(typeId) {
    var links = CFG.kitLinks || {};
    var url = (links[typeId] || '').trim();
    var active = !CFG.kitComingSoon && /^https?:\/\//i.test(url);
    return {
      active: active,
      url: active ? url : '',
      fallbackUrl: CFG.kitFallbackUrl || '',
      fallbackLabel: CFG.kitFallbackLabel || '출시 소식 보기',
      price: CFG.kitPriceLabel || '12,900원',
      priceNote: CFG.kitPriceNote || ''
    };
  }

  function renderKit(type, typeId) {
    var k = getKitState(typeId);
    var kit = type.kit; // 크티 130780 · 지금 바로 받아보기
    var itemsHtml = kit.items.map(function (it) {
      return '<li><span class="kit-check" aria-hidden="true">✓</span><span>' + escapeHtml(it) + '</span></li>';
    }).join('');

    var side = '';
    if (k.active) {
      side =
        '<div class="kit-price"><span class="kit-price-main">' + escapeHtml(k.price) + '</span>' +
        (k.priceNote ? '<span class="kit-price-note">' + escapeHtml(k.priceNote) + '</span>' : '') + '</div>' +
        '<a class="btn kit-btn" data-kit-link href="' + escapeHtml(k.url) + '" target="_blank" rel="noopener">' +
        '지금 바로 받아보기 · ' + escapeHtml(k.price) + ' ↗</a>' +
        '<p class="kit-small">마켓 상품 페이지로 이동합니다. 결제·환불은 해당 마켓 규정을 따라요.</p>';
    } else {
      side =
        '<div class="kit-price"><span class="kit-price-main">' + escapeHtml(k.price) + '</span>' +
        '<span class="kit-state-pill">준비 중</span>' +
        (k.priceNote ? '<span class="kit-price-note">' + escapeHtml(k.priceNote) + '</span>' : '') + '</div>' +
        '<button type="button" class="btn kit-btn" disabled data-kit-pending>출시 준비 중이에요</button>' +
        (k.fallbackUrl ? '<a class="kit-fallback" href="' + escapeHtml(k.fallbackUrl) + '" target="_blank" rel="noopener">' + escapeHtml(k.fallbackLabel) + ' ↗</a>' : '') +
        '<p class="kit-small">키트가 출시되면 이 자리에서 바로 구매할 수 있어요.</p>';
    }

    return '<section class="kit-card" id="kit-card" data-kit-state="' + (k.active ? 'active' : 'pending') + '" aria-labelledby="kit-title">' +
      '<div class="kit-main">' +
        '<span class="kit-badge">지금 바로 받아보기 · 유료 실행 키트</span>' +
        '<h3 id="kit-title">' + escapeHtml(kit.name) + '</h3>' +
        '<p class="kit-desc">' + escapeHtml(kit.desc) + '</p>' +
        '<ul class="kit-items">' + itemsHtml + '</ul>' +
      '</div>' +
      '<div class="kit-buy">' + side + '</div>' +
    '</section>';
  }

  /* 와디즈 오픈예정 알림신청 카드 (#438300) — config.js의 wadizComingSoon.enabled가 true이고
     http(s) 링크가 있을 때만 키트 카드 아래에 병행 노출한다. (크티 130780 즉시 구매와 역할 구분) */
  function getWadizState() {
    var w = CFG.wadizComingSoon || {};
    var url = String(w.url || '').trim();
    var active = !!w.enabled && /^https?:\/\//i.test(url);
    var rewards = Array.isArray(w.rewards) ? w.rewards.filter(function (r) { return r && (r.name || r.price); }) : [];
    return {
      active: active,
      url: active ? url : '',
      badge: String(w.badge || '').trim() || '1월 7일 오픈예정 · 알림신청',
      title: String(w.title || '').trim(),
      description: String(w.description || '').trim(),
      openLabel: String(w.openLabel || '').trim(),
      rewards: rewards,
      ctaLabel: String(w.ctaLabel || '').trim() || '알림신청 하러 가기',
      small: String(w.small || '').trim()
    };
  }

  function renderWadizCard() {
    var w = getWadizState();
    if (!w.active) return '';
    var rewardsHtml = w.rewards.map(function (r) {
      return '<li class="wadiz-reward">' +
        '<span class="wadiz-reward-head"><span class="wadiz-reward-name">' + escapeHtml(r.name || '') + '</span>' +
        '<strong class="wadiz-reward-price">' + escapeHtml(r.price || '') + '</strong></span>' +
        (r.original ? '<span class="wadiz-reward-original">정가 ' + escapeHtml(r.original) + '</span>' : '') +
        (r.note ? '<span class="wadiz-reward-note">' + escapeHtml(r.note) + '</span>' : '') +
      '</li>';
    }).join('');
    return '<section class="wadiz-card" id="wadiz-card" data-wadiz-state="active" data-wadiz-project="438300" aria-labelledby="wadiz-title">' +
      '<div class="wadiz-main">' +
        '<span class="wadiz-badge">' + escapeHtml(w.badge) + '</span>' +
        '<h3 id="wadiz-title">' + escapeHtml(w.title) + '</h3>' +
        (w.description ? '<p class="wadiz-desc">' + escapeHtml(w.description) + '</p>' : '') +
        (rewardsHtml ? '<ul class="wadiz-rewards" aria-label="와디즈 리워드">' + rewardsHtml + '</ul>' : '') +
      '</div>' +
      '<div class="wadiz-buy">' +
        (w.openLabel ? '<p class="wadiz-open" id="wadiz-open">' + escapeHtml(w.openLabel) + '</p>' : '') +
        '<a class="btn wadiz-btn" id="wadiz-cta" data-wadiz-link href="' + escapeHtml(w.url) + '" target="_blank" rel="noopener noreferrer">' +
          escapeHtml(w.ctaLabel) + ' <span class="btn-arrow" aria-hidden="true">↗</span></a>' +
        (w.small ? '<p class="wadiz-small">' + escapeHtml(w.small) + '</p>' : '') +
      '</div>' +
    '</section>';
  }

  /* 쿠팡 파트너스 배너 — config.js의 coupangBanner.enabled가 true이고 http(s) 링크가 있을 때만 렌더링.
     필수 안내 문구는 설정과 무관하게 항상 함께 표시한다. */
  var COUPANG_DISCLOSURE = '이 포스팅은 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.';

  function getCoupangState() {
    var c = CFG.coupangBanner || {};
    var url = String(c.url || '').trim();
    var active = !!c.enabled && /^https?:\/\//i.test(url);
    return {
      active: active,
      title: String(c.title || '').trim(),
      description: String(c.description || '').trim(),
      url: active ? url : '',
      ctaLabel: String(c.ctaLabel || '').trim() || '자세히 보기',
      disclosure: COUPANG_DISCLOSURE
    };
  }

  function renderCoupangBanner() {
    var c = getCoupangState();
    if (!c.active) return '';
    return '<aside class="coupang-banner" id="coupang-banner" data-coupang-state="active" aria-label="쿠팡 파트너스 안내">' +
      '<div class="coupang-main">' +
        '<span class="coupang-badge">추천</span>' +
        (c.title ? '<h3 class="coupang-title">' + escapeHtml(c.title) + '</h3>' : '') +
        (c.description ? '<p class="coupang-desc">' + escapeHtml(c.description) + '</p>' : '') +
      '</div>' +
      '<a class="btn btn-primary coupang-cta" id="coupang-cta" href="' + escapeHtml(c.url) + '" target="_blank" rel="noopener sponsored nofollow">' +
        escapeHtml(c.ctaLabel) + ' <span class="btn-arrow" aria-hidden="true">↗</span>' +
      '</a>' +
      '<p class="coupang-disclosure" id="coupang-disclosure">' + escapeHtml(c.disclosure) + '</p>' +
    '</aside>';
  }

  /* 랜딩 하단 배너 — 결과 화면 배너와 같은 설정(coupangBanner)을 랜딩 페이지 맨 아래에도 노출 */
  function renderCoupangLandingBanner() {
    var slot = $('#coupang-banner-slot');
    if (!slot) return;
    var c = getCoupangState();
    if (!c.active) {
      slot.hidden = true;
      slot.setAttribute('data-slot-state', 'off');
      slot.innerHTML = '';
      return;
    }
    slot.innerHTML =
      '<aside class="coupang-banner" id="coupang-banner-landing" data-coupang-state="active" aria-label="쿠팡 파트너스 안내">' +
        '<div class="coupang-main">' +
          '<span class="coupang-badge">추천</span>' +
          (c.title ? '<h3 class="coupang-title">' + escapeHtml(c.title) + '</h3>' : '') +
          (c.description ? '<p class="coupang-desc">' + escapeHtml(c.description) + '</p>' : '') +
        '</div>' +
        '<a class="btn btn-primary coupang-cta" id="coupang-cta-landing" href="' + escapeHtml(c.url) + '" target="_blank" rel="noopener sponsored nofollow">' +
          escapeHtml(c.ctaLabel) + ' <span class="btn-arrow" aria-hidden="true">↗</span>' +
        '</a>' +
        '<p class="coupang-disclosure" id="coupang-disclosure-landing">' + escapeHtml(c.disclosure) + '</p>' +
      '</aside>';
    slot.hidden = false;
    slot.setAttribute('data-slot-state', 'active');
  }

  /* 쿠팡 파트너스 중간 추천 카드 — 랜딩 5가지 루트 아래 · 첫 로드부터 항상 노출
     사이트 팔레트에 맞춘 네이티브 팁 카드: 카드 전체가 링크이고, 쿠팡 파트너스 고지는
     카드 하단의 작은 회색 주석으로 조용히 표시한다. */
  function getCoupangMidState() {
    var c = CFG.coupangMidBanner || {};
    var url = String(c.url || '').trim();
    var active = !!c.enabled && /^https?:\/\//i.test(url);
    return {
      active: active,
      kicker: String(c.kicker || '').trim(),
      title: String(c.title || '').trim(),
      description: String(c.description || '').trim(),
      url: active ? url : '',
      ctaLabel: String(c.ctaLabel || '').trim() || '자세히 보기',
      disclosure: String(c.disclosure || '').trim() || COUPANG_DISCLOSURE
    };
  }

  function renderCoupangMid() {
    var slot = $('#coupang-mid-slot');
    if (!slot) return;
    var c = getCoupangMidState();
    if (!c.active) {
      slot.hidden = true;
      slot.setAttribute('data-slot-state', 'off');
      slot.innerHTML = '';
      return;
    }
    slot.innerHTML =
      '<a class="tip-pick" id="coupang-mid-card" href="' + escapeHtml(c.url) + '" target="_blank" rel="noopener sponsored">' +
        (c.kicker ? '<span class="tip-pick-kicker">' + escapeHtml(c.kicker) + '</span>' : '') +
        '<span class="tip-pick-title">' + escapeHtml(c.title) + '</span>' +
        (c.description ? '<span class="tip-pick-desc">' + escapeHtml(c.description) + '</span>' : '') +
        '<span class="tip-pick-more" id="coupang-mid-cta">' + escapeHtml(c.ctaLabel) + ' <span aria-hidden="true">→</span></span>' +
        '<span class="tip-pick-foot"><span class="tip-pick-partner">쿠팡 파트너스</span><span id="coupang-mid-disclosure">' + escapeHtml(c.disclosure) + '</span></span>' +
      '</a>';
    slot.hidden = false;
    slot.setAttribute('data-slot-state', 'active');
  }

  function renderResult(typeId, answers) {
    var t = TYPES[typeId];
    state.currentType = typeId;

    var chips = QUESTIONS.map(function (q) {
      return '<li class="chip"><span class="chip-key">' + escapeHtml(chipKey(q.id)) + '</span><span class="chip-val">' + escapeHtml(ANSWER_LABELS[q.id][answers[q.id]]) + '</span></li>';
    }).join('');

    var whyHtml = t.why.map(function (w, i) {
      return '<li><span class="why-num">' + (i + 1) + '</span><p>' + escapeHtml(w) + '</p></li>';
    }).join('');

    var roadmapHtml = t.roadmap.map(function (w) {
      var tasks = w.tasks.map(function (task) { return '<li>' + escapeHtml(task) + '</li>'; }).join('');
      return '<li class="week-card"><div class="week-top"><span class="week-tag">' + escapeHtml(w.week) + '</span></div>' +
        '<h4>' + escapeHtml(w.title) + '</h4><ul class="week-tasks">' + tasks + '</ul></li>';
    }).join('');

    var toolsHtml = t.tools.map(function (tool) {
      return '<li class="tool-item"><span class="tool-name">' + escapeHtml(tool.name) + '</span><span class="tool-use">' + escapeHtml(tool.use) + '</span></li>';
    }).join('');

    var mistakesHtml = t.mistakes.map(function (m) {
      return '<li><span class="mistake-mark" aria-hidden="true">✕</span><span>' + escapeHtml(m) + '</span></li>';
    }).join('');

    var otherTypes = TYPE_ORDER.filter(function (id) { return id !== typeId; }).map(function (id) {
      var o = TYPES[id];
      return '<li><button type="button" class="other-type" data-action="retake"><span class="other-num">' + o.num + '</span><span class="other-body"><b>' + escapeHtml(o.name) + '</b><span>' + escapeHtml(o.cardLine) + '</span></span></button></li>';
    }).join('');

    var html =
      '<article class="result-shell" data-result-type="' + typeId + '">' +
        '<header class="result-hero">' +
          '<div class="result-hero-top"><span class="result-kicker">당신에게 추천하는 AI 부수익 루트</span><span class="result-num" aria-hidden="true">' + t.num + '</span></div>' +
          '<h2 class="result-title" id="result-title" tabindex="-1">' + escapeHtml(t.name) + '</h2>' +
          '<p class="result-sub">' + escapeHtml(t.sub) + '</p>' +
          '<p class="result-tagline">“' + escapeHtml(t.tagline) + '”</p>' +
          '<p class="result-desc">' + escapeHtml(t.desc) + '</p>' +
          '<ul class="answer-chips" aria-label="선택한 답변 요약">' + chips + '</ul>' +
        '</header>' +

        '<section class="block why-block" aria-labelledby="why-title">' +
          '<div class="block-head"><span class="block-label">WHY THIS ROUTE</span><h3 id="why-title">이 루트가 잘 맞는 이유</h3></div>' +
          '<ul class="why-list">' + whyHtml + '</ul>' +
        '</section>' +

        '<section class="stats-row" aria-label="현실적인 숫자">' +
          '<div class="stat-tile"><span class="stat-label">첫 상품 완성까지</span><strong class="stat-value">' + escapeHtml(t.stats.firstProduct) + '</strong></div>' +
          '<div class="stat-tile"><span class="stat-label">예상 첫 판매까지</span><strong class="stat-value">' + escapeHtml(t.stats.firstSale) + '</strong></div>' +
          '<div class="stat-tile"><span class="stat-label">현실적인 첫 가격대</span><strong class="stat-value">' + escapeHtml(t.stats.priceRange) + '</strong></div>' +
        '</section>' +

        '<section class="block roadmap-block" aria-labelledby="roadmap-title">' +
          '<div class="block-head"><span class="block-label">4-WEEK ROADMAP</span><h3 id="roadmap-title">4주 현실 실행 로드맵</h3>' +
          '<p class="block-sub">한 주에 다 하지 않아도 돼요. 순서만 지키면 4주 안에 첫 상품이 마켓에 올라갑니다.</p></div>' +
          '<ol class="roadmap">' + roadmapHtml + '</ol>' +
        '</section>' +

        '<div class="two-col">' +
          '<section class="block tools-block" aria-labelledby="tools-title">' +
            '<div class="block-head"><span class="block-label">FREE TOOLS</span><h3 id="tools-title">필요한 무료 도구</h3></div>' +
            '<ul class="tools-list">' + toolsHtml + '</ul>' +
          '</section>' +
          '<section class="block mistakes-block" aria-labelledby="mistakes-title">' +
            '<div class="block-head"><span class="block-label">AVOID</span><h3 id="mistakes-title">피해야 할 실수</h3></div>' +
            '<ul class="mistakes-list">' + mistakesHtml + '</ul>' +
          '</section>' +
        '</div>' +

        '<section class="reality-note" aria-labelledby="reality-title">' +
          '<span class="reality-label">현실 체크</span>' +
          '<p id="reality-title">' + escapeHtml(t.reality) + '</p>' +
        '</section>' +

        renderKit(t, typeId) +

        renderWadizCard() +

        '<section class="share-row" aria-labelledby="share-title">' +
          '<div class="share-text"><h3 id="share-title">진단 결과 공유하기</h3><p>이 결과 링크를 친구에게 보내거나, 답을 바꿔 다시 진단해 볼 수 있어요.</p></div>' +
          '<div class="share-actions">' +
            '<button type="button" class="btn btn-primary" id="copy-link" data-action="copy">결과 링크 복사</button>' +
            '<button type="button" class="btn btn-outline" id="share-native" data-action="share" hidden>공유하기</button>' +
            '<button type="button" class="btn btn-outline" id="retake-btn" data-action="retake">다시 테스트하기</button>' +
          '</div>' +
          '<p class="copy-feedback" id="copy-feedback" role="status" aria-live="polite"></p>' +
        '</section>' +

        '<section class="other-types" aria-labelledby="other-title">' +
          '<h3 id="other-title">다른 루트도 궁금하다면</h3>' +
          '<ul class="other-list">' + otherTypes + '</ul>' +
        '</section>' +

        renderCoupangBanner() +
      '</article>';

    els.result.innerHTML = html;

    // Web Share API 지원 시 공유 버튼 노출
    var shareBtn = $('#share-native', els.result);
    if (shareBtn && typeof navigator.share === 'function') shareBtn.hidden = false;
  }

  function chipKey(id) {
    return { time: '시간', style: '스타일', device: '기기', exposure: '노출', market: '시장', form: '수익 형태' }[id] || id;
  }

  /* ------------------------------------------------------------------------
     10) 복사 / 공유
     ------------------------------------------------------------------------ */
  function copyText(text) {
    if (navigator.clipboard && window.isSecureContext) {
      return navigator.clipboard.writeText(text).then(function () { return true; }).catch(function () { return legacyCopy(text); });
    }
    return Promise.resolve(legacyCopy(text));
  }

  function legacyCopy(text) {
    try {
      var ta = document.createElement('textarea');
      ta.value = text;
      ta.setAttribute('readonly', '');
      ta.style.position = 'fixed';
      ta.style.top = '-1000px';
      ta.style.opacity = '0';
      document.body.appendChild(ta);
      ta.select();
      var ok = document.execCommand('copy');
      document.body.removeChild(ta);
      return ok;
    } catch (e) { return false; }
  }

  function currentShareUrl() {
    if (!state.currentType || !answersAreComplete(state.answers)) return location.href;
    return buildShareUrl(state.currentType, state.answers);
  }

  function handleCopy() {
    var url = currentShareUrl();
    var fb = $('#copy-feedback', els.result);
    var btn = $('#copy-link', els.result);
    copyText(url).then(function (ok) {
      if (!fb) return;
      if (ok) {
        fb.textContent = '✓ 결과 링크가 복사되었어요. 친구에게 붙여넣어 보내 보세요.';
        fb.className = 'copy-feedback is-ok';
        if (btn) {
          var original = btn.getAttribute('data-label') || btn.textContent;
          btn.setAttribute('data-label', original);
          btn.textContent = '복사됨 ✓';
          setTimeout(function () { btn.textContent = original; }, 2200);
        }
      } else {
        fb.textContent = '자동 복사가 막혀 있어요. 주소창의 링크를 직접 복사해 주세요.';
        fb.className = 'copy-feedback is-error';
      }
    });
  }

  function handleShare() {
    if (typeof navigator.share !== 'function') return;
    var url = currentShareUrl();
    var t = TYPES[state.currentType];
    navigator.share({
      title: 'AI 부수익 루트 1분 진단 결과',
      text: t ? ('내 AI 부수익 루트는 "' + t.name + '" — 1분 진단 해보기') : 'AI 부수익 루트 1분 진단',
      url: url
    }).catch(function () { /* 사용자가 취소한 경우 무시 */ });
  }

  /* ------------------------------------------------------------------------
     11) 이벤트 바인딩
     ------------------------------------------------------------------------ */
  document.addEventListener('click', function (e) {
    var navAnchor = e.target.closest ? e.target.closest('a[href="#types"]') : null;
    if (navAnchor && els.body.getAttribute('data-view') !== 'landing') {
      // 퀴즈·결과 화면에서는 유형 미리보기 섹션이 숨겨져 있으므로 랜딩으로 돌아간 뒤 이동
      e.preventDefault();
      state.answers = {};
      state.index = 0;
      state.currentType = null;
      clearUrl();
      setView('landing');
      scrollToEl(els.types);
      return;
    }
    var target = e.target.closest ? e.target.closest('[data-action], .option') : null;
    if (!target) return;

    if (target.classList.contains('option')) {
      selectOption(target);
      return;
    }
    var action = target.getAttribute('data-action');
    if (action === 'start') { e.preventDefault(); startQuiz(true); }
    else if (action === 'copy') { e.preventDefault(); handleCopy(); }
    else if (action === 'share') { e.preventDefault(); handleShare(); }
    else if (action === 'retake') { e.preventDefault(); startQuiz(true); }
    else if (action === 'home') { e.preventDefault(); state.answers = {}; state.index = 0; state.currentType = null; clearUrl(); setView('landing'); window.scrollTo(0, 0); }
  });

  if (els.nextBtn) els.nextBtn.addEventListener('click', goNext);
  if (els.prevBtn) els.prevBtn.addEventListener('click', goPrev);
  if (els.restartMini) els.restartMini.addEventListener('click', function () { startQuiz(true); });

  // 옵션 영역 키보드 이동 (좌우/상하 화살표, Enter/Space는 버튼 기본 동작)
  if (els.options) {
    els.options.addEventListener('keydown', function (e) {
      if (['ArrowDown', 'ArrowRight', 'ArrowUp', 'ArrowLeft'].indexOf(e.key) === -1) return;
      var opts = $all('.option', els.options);
      var idx = opts.indexOf(document.activeElement);
      if (idx === -1) return;
      e.preventDefault();
      var dir = (e.key === 'ArrowDown' || e.key === 'ArrowRight') ? 1 : -1;
      var next = opts[(idx + dir + opts.length) % opts.length];
      if (next) {
        opts.forEach(function (o) { o.setAttribute('tabindex', '-1'); });
        next.setAttribute('tabindex', '0');
        next.focus();
      }
    });
  }

  // 설정값(가격·브랜드명)을 정적 HTML에도 반영
  function applyConfigToStatic() {
    $all('[data-config="brandName"]').forEach(function (el) { el.textContent = CFG.brandName || el.textContent; });
    $all('[data-config="publisherName"]').forEach(function (el) { el.textContent = CFG.publisherName || el.textContent; });
    $all('[data-config="kitPriceLabel"]').forEach(function (el) { el.textContent = CFG.kitPriceLabel || el.textContent; });
    $all('[data-config="kitFallbackUrl"]').forEach(function (el) { el.href = CFG.kitFallbackUrl || '#'; });
    $all('[data-config="kitFallbackLabel"]').forEach(function (el) { el.textContent = (CFG.kitFallbackLabel || 'KJI 출판 플레이스') + ' ↗'; });
    if (CFG.siteUrl && CFG.siteUrl.trim()) {
      var link = $('link[rel="canonical"]');
      if (link) link.href = CFG.siteUrl.trim().replace(/\/?$/, '/');
    }
  }

  /* ------------------------------------------------------------------------
     12) 초기화
     ------------------------------------------------------------------------ */
  function init() {
    applyConfigToStatic();
    renderCoupangMid();
    renderCoupangLandingBanner();
    var shared = readSharedState();
    if (shared) {
      state.answers = shared.answers;
      state.currentType = shared.type;
      renderResult(shared.type, shared.answers);
      setView('result');
      // 공유 링크로 들어온 경우에도 주소는 유지 (복사 버튼이 같은 링크를 복사)
    } else {
      setView('landing');
    }
  }

  // 테스트·디버그용 공개 API (브라우저 콘솔 / Playwright 검증에서 사용)
  window.AIFinder = {
    questions: QUESTIONS,
    types: TYPES,
    typeOrder: TYPE_ORDER,
    answerLabels: ANSWER_LABELS,
    computeScores: computeScores,
    computeType: computeType,
    buildShareUrl: buildShareUrl,
    getKitState: getKitState,
    getCoupangState: getCoupangState,
    config: CFG
  };

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
