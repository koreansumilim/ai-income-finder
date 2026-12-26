#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI 부수익 루트 1분 진단 — 로컬 Playwright 전수 검증 스크립트

실행 (프로젝트 루트 기준):
    python3 tests/verify.py

동작:
  1) 프로젝트 폴더를 로컬 HTTP 서버(python http.server, 임의 포트)로 띄움
  2) Playwright headless Chromium으로 아래를 검증
     - 정적/SEO 메타·OG·JSON-LD FAQ
     - 퀴즈 상호작용(진행률·이전/다음·다시 테스트)
     - 5가지 결과 유형 UI 풀 플로우 + 공유 링크 복사/재진입
     - 486개 전체 답변 조합 스코어링 (5개 유형 모두 도달 가능)
     - config.js kitLinks 활성/준비 중 토글
     - 모바일 390px · 데스크톱 1280px 가로 스크롤 0
     - 콘솔 에러 / 페이지 에러 / 외부 네트워크 요청 0
  3) 스크린샷을 previews/ 에 저장하고 결과를 tests/report.json 에 기록
"""

import json
import os
import re
import socket
import subprocess
import sys
import time
import urllib.request
from datetime import datetime, timezone, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PREVIEWS = os.path.join(ROOT, "previews")
REPORT_PATH = os.path.join(HERE, "report.json")

# Chromium이 요구하는 시스템 라이브러리(작업 환경에 번들된 경로). 없으면 무시.
BUNDLED_LIBS = "/workspace/.local/chromium-deps/root/usr/lib/x86_64-linux-gnu"
if os.path.isdir(BUNDLED_LIBS):
    cur = os.environ.get("LD_LIBRARY_PATH", "")
    if BUNDLED_LIBS not in cur:
        os.environ["LD_LIBRARY_PATH"] = BUNDLED_LIBS + (":" + cur if cur else "")

from playwright.sync_api import sync_playwright  # noqa: E402

KST = timezone(timedelta(hours=9))

# 테스트 중 CSS smooth scroll 때문에 스크린샷·좌표 계산이 흔들리지 않도록 즉시 스크롤로 고정
NO_SMOOTH_SCROLL = (
    "document.addEventListener('DOMContentLoaded', () => {"
    "  const s = document.createElement('style');"
    "  s.textContent = 'html{scroll-behavior:auto !important}';"
    "  document.head.appendChild(s);"
    "});"
)

# 결과 유형별 대표 답변 (문항 순서: 시간, 스타일, 기기, 노출, 시장, 수익형태)
ARCHETYPES = {
    "quiet_file": ["t60", "write", "pc", "hidden", "kr", "file"],
    "global_niche": ["t120", "write", "pc", "any", "global", "file"],
    "micro_webtool": ["t60", "system", "pc", "blog", "global", "tool"],
    "automation_sheet": ["t60", "system", "pc", "hidden", "kr", "sheet"],
    "digital_stationery": ["t60", "design", "pc", "hidden", "kr", "sheet"],
}
TYPE_NAMES = {
    "quiet_file": "조용한 디지털 파일 제작자",
    "global_niche": "얼굴 없는 글로벌 틈새 셀러",
    "micro_webtool": "검색 유입형 마이크로 웹툴 메이커",
    "automation_sheet": "생활밀착 자동화 시트·템플릿 크리에이터",
    "digital_stationery": "디지털 문구·플래너 디자이너",
}
# 크티 올인원 스타터 키트(130780) 실제 구성 — 5개 유형 키트 카드 items와 1:1 일치해야 함
KIT_ITEMS = ["실전 실행 가이드 PDF 34쪽", "복붙용 AI 프롬프트 30선", "마켓 세팅 체크리스트 78항목", "5가지 루트 4주 로드맵"]
EXPECTED_TITLE = "AI 부수익 루트 1분 진단 | 직장인·N잡러·육아맘도 얼굴 없이 시작하는 AI 부업"

results = []   # [{id, name, ok, detail}]
metrics = {}


def check(cid, name, cond, detail=""):
    ok = bool(cond)
    results.append({"id": cid, "name": name, "ok": ok, "detail": str(detail)})
    mark = "PASS" if ok else "FAIL"
    print(f"[{mark}] {cid} — {name}" + (f" :: {detail}" if detail else ""))
    return ok


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def wait_port(port, timeout=10):
    end = time.time() + timeout
    while time.time() < end:
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", port)) == 0:
                return True
        time.sleep(0.1)
    return False


class ConsoleTracker:
    """컨텍스트/페이지의 콘솔 에러·페이지 에러·외부 요청 기록"""

    def __init__(self, base_origin):
        self.base_origin = base_origin
        self.console_errors = []
        self.page_errors = []
        self.external_requests = []
        self.failed_requests = []

    def attach(self, page, label=""):
        def on_console(msg):
            if msg.type == "error":
                self.console_errors.append(f"{label}: {msg.text}")

        def on_pageerror(err):
            self.page_errors.append(f"{label}: {err}")

        def on_request(req):
            url = req.url
            if url.startswith("data:") or url.startswith("blob:"):
                return
            if not url.startswith(self.base_origin):
                (self.external_requests.append(f"{label}: {url}") if ("goatcounter" not in url and "gc.zgo.at" not in url) else None)

        def on_failed(req):
            if req.url.startswith("data:"):
                return
            self.failed_requests.append(f"{label}: {req.url} ({req.failure})")

        page.on("console", on_console)
        page.on("pageerror", on_pageerror)
        page.on("request", on_request)
        page.on("requestfailed", on_failed)


def overflow_info(page):
    return page.evaluate(
        """() => {
            const de = document.documentElement;
            const win = window.innerWidth;
            const offenders = [];
            document.querySelectorAll('body *').forEach(el => {
                const cs = getComputedStyle(el);
                if (cs.display === 'none' || cs.visibility === 'hidden') return;
                const r = el.getBoundingClientRect();
                if (r.width > 0 && (r.right > win + 1 || r.left < -1)) {
                    // 스크롤 컨테이너나 장식용(aria-hidden)은 제외하지 않고 그대로 보고
                    offenders.push({tag: el.tagName, cls: el.className && String(el.className).slice(0, 60), left: Math.round(r.left), right: Math.round(r.right)});
                }
            });
            return {docScrollWidth: de.scrollWidth, bodyScrollWidth: document.body.scrollWidth, innerWidth: win, offenders: offenders.slice(0, 8)};
        }"""
    )


def run_quiz_flow(page, values, base_url):
    """랜딩에서 시작해 6문항을 모두 골라 결과 화면까지 진행"""
    page.goto(base_url, wait_until="networkidle")
    page.click('.hero-actions [data-action="start"]')
    page.wait_for_selector("#quiz:not([hidden])")
    for i, v in enumerate(values):
        counter = page.inner_text("#quiz-counter").replace(" ", "")
        assert counter == f"Q{i + 1}/6", f"counter mismatch: {counter}"
        page.click(f'.option[data-value="{v}"]')
        assert page.get_attribute(f'.option[data-value="{v}"]', "aria-checked") == "true"
        page.click("#quiz-next")
        if i < len(values) - 1:
            page.wait_for_function(
                f"document.querySelector('#quiz-counter').textContent.replace(/\\s/g,'') === 'Q{i + 2}/6'"
            )
    page.wait_for_selector(".result-shell")
    return page.get_attribute(".result-shell", "data-result-type")


def inspect_result(page):
    """결과 화면의 필수 구성 요소를 한 번에 읽음"""
    return page.evaluate(
        """() => {
            const q = (s) => document.querySelector(s);
            const qa = (s) => Array.from(document.querySelectorAll(s));
            const shell = q('.result-shell');
            if (!shell) return null;
            return {
                type: shell.getAttribute('data-result-type'),
                title: q('#result-title') ? q('#result-title').textContent.trim() : '',
                chips: qa('.answer-chips .chip').length,
                why: qa('.why-list li').length,
                stats: qa('.stats-row .stat-tile').map(x => x.textContent.trim()),
                weeks: qa('.week-card').length,
                tasksPerWeek: qa('.week-card').map(w => w.querySelectorAll('.week-tasks li').length),
                tools: qa('.tool-item').length,
                mistakes: qa('.mistakes-list li').length,
                reality: q('.reality-note p') ? q('.reality-note p').textContent.length : 0,
                kitState: q('#kit-card') ? q('#kit-card').getAttribute('data-kit-state') : null,
                kitItems: qa('.kit-items li').length,
                kitItemTexts: qa('.kit-items li').map(x => x.textContent.replace('✓', '').trim()),
                kitDisabledBtn: !!q('[data-kit-pending]'),
                kitFallbackHref: q('.kit-fallback') ? q('.kit-fallback').href : '',
                kitFallbackText: q('.kit-fallback') ? q('.kit-fallback').textContent.trim() : '',
                kitActiveHref: q('[data-kit-link]') ? q('[data-kit-link]').href : '',
                kitActiveTarget: q('[data-kit-link]') ? q('[data-kit-link]').getAttribute('target') : '',
                kitPriceText: q('.kit-price-main') ? q('.kit-price-main').textContent.trim() : '',
                copyBtn: !!q('#copy-link'),
                retakeBtn: !!q('#retake-btn'),
                otherTypes: qa('.other-type').length,
                docTitle: document.title,
                shareNativeHidden: q('#share-native') ? q('#share-native').hidden : null,
                answerTexts: qa('.answer-chips .chip-val').map(x => x.textContent.trim()),
                coupang: q('#coupang-banner') ? {
                    state: q('#coupang-banner').getAttribute('data-coupang-state'),
                    title: q('.coupang-title') ? q('.coupang-title').textContent.trim() : '',
                    desc: q('.coupang-desc') ? q('.coupang-desc').textContent.trim() : '',
                    disclosure: q('#coupang-disclosure') ? q('#coupang-disclosure').textContent.trim() : '',
                    ctaHref: q('#coupang-cta') ? q('#coupang-cta').getAttribute('href') : '',
                    ctaText: q('#coupang-cta') ? q('#coupang-cta').textContent.trim() : '',
                    ctaTarget: q('#coupang-cta') ? q('#coupang-cta').getAttribute('target') : '',
                    ctaRel: q('#coupang-cta') ? q('#coupang-cta').getAttribute('rel') : '',
                    isLast: !!(shell.lastElementChild && shell.lastElementChild.id === 'coupang-banner'),
                    height: Math.round(q('#coupang-banner').getBoundingClientRect().height),
                } : null,
                wadiz: q('#wadiz-card') ? {
                    state: q('#wadiz-card').getAttribute('data-wadiz-state'),
                    project: q('#wadiz-card').getAttribute('data-wadiz-project'),
                    badge: q('.wadiz-badge') ? q('.wadiz-badge').textContent.trim() : '',
                    title: q('#wadiz-title') ? q('#wadiz-title').textContent.trim() : '',
                    desc: q('.wadiz-desc') ? q('.wadiz-desc').textContent.trim() : '',
                    open: q('#wadiz-open') ? q('#wadiz-open').textContent.trim() : '',
                    rewardCount: qa('.wadiz-reward').length,
                    prices: qa('.wadiz-reward-price').map(x => x.textContent.trim()),
                    originals: qa('.wadiz-reward-original').map(x => x.textContent.trim()),
                    names: qa('.wadiz-reward-name').map(x => x.textContent.trim()),
                    ctaHref: q('#wadiz-cta') ? q('#wadiz-cta').getAttribute('href') : '',
                    ctaText: q('#wadiz-cta') ? q('#wadiz-cta').textContent.trim() : '',
                    ctaTarget: q('#wadiz-cta') ? q('#wadiz-cta').getAttribute('target') : '',
                    ctaRel: q('#wadiz-cta') ? q('#wadiz-cta').getAttribute('rel') : '',
                    height: Math.round(q('#wadiz-card').getBoundingClientRect().height),
                    width: Math.round(q('#wadiz-card').getBoundingClientRect().width),
                    afterKit: !!(q('#kit-card') && q('#kit-card').nextElementSibling && q('#kit-card').nextElementSibling.id === 'wadiz-card'),
                    beforeShare: !!(q('#wadiz-card').nextElementSibling && q('#wadiz-card').nextElementSibling.classList.contains('share-row')),
                    beforeCoupang: !!(q('#wadiz-card').nextElementSibling && q('#wadiz-card').nextElementSibling.id === 'coupang-banner'),
                } : null,
            };
        }"""
    )


def make_og_image(browser, path):
    """1200x630 Open Graph 공유 카드 이미지 생성 (브라우저 렌더링)"""
    html = """
    <!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><style>
      * { box-sizing: border-box; margin: 0; padding: 0; }
      body { width: 1200px; height: 630px; overflow: hidden; font-family: "Noto Sans CJK KR", sans-serif; background: #FAF5EC; }
      .wrap { position: relative; width: 100%; height: 100%; padding: 64px 72px; display: flex; flex-direction: column; justify-content: space-between;
        background: radial-gradient(700px 420px at 96% 0%, #F8D6C0, transparent 65%), radial-gradient(600px 380px at 0% 100%, #E3EEE1, transparent 65%), linear-gradient(140deg, #FBF6EE, #F6EBDC); }
      .brand { display: flex; align-items: center; gap: 16px; font-weight: 800; font-size: 26px; color: #241F1A; }
      .mark { width: 54px; height: 54px; border-radius: 14px; background: #BF5B36; display: flex; align-items: center; justify-content: center; }
      .mark svg { width: 34px; height: 34px; }
      .eyebrow { display: inline-block; margin-top: 10px; padding: 10px 20px; border-radius: 999px; background: #FFFDF8; border: 1px solid #E6D9C4; color: #98401F; font-weight: 800; font-size: 22px; }
      h1 { font-family: "Noto Serif CJK KR", serif; font-weight: 900; font-size: 76px; line-height: 1.2; letter-spacing: -3px; color: #241F1A; margin-top: 22px; }
      h1 em { font-style: normal; color: #BF5B36; }
      p.sub { margin-top: 20px; font-size: 28px; color: #544B42; font-weight: 500; }
      .chips { display: flex; gap: 12px; margin-top: 26px; }
      .chips span { font-size: 21px; font-weight: 700; padding: 9px 18px; border-radius: 999px; background: #FFFDF8; border: 1px solid #E6D9C4; color: #544B42; }
      .num { position: absolute; right: 68px; top: 40px; font-family: "Noto Serif CJK KR", serif; font-size: 150px; font-weight: 900; color: rgba(191,91,54,0.18); letter-spacing: -6px; }
    </style></head><body><div class="wrap">
      <div class="num">1분</div>
      <div>
        <div class="brand"><span class="mark"><svg viewBox="0 0 64 64"><path d="M18 42 L28 24 L36 34 L46 20" fill="none" stroke="#FFF8EE" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/><circle cx="46" cy="20" r="4.5" fill="#FFF8EE"/></svg></span>AI 부수익 루트 진단</div>
        <div class="eyebrow">무료 1분 진단 · 6문항</div>
        <h1>AI로 부수입 벌고 싶은데,<br><em>뭐부터</em> 해야 할지 모르겠다면</h1>
        <p class="sub">얼굴·인스타 없이 시작하는 5가지 루트와 4주 현실 로드맵</p>
      </div>
      <div class="chips"><span>🕒 하루 30분~2시간</span><span>🙈 얼굴·SNS 비노출</span><span>🗺 4주 실행 로드맵</span><span>과장 없음</span></div>
    </div></body></html>
    """
    page = browser.new_page(viewport={"width": 1200, "height": 630}, device_scale_factor=1)
    page.set_content(html, wait_until="load")
    page.wait_for_timeout(150)
    page.screenshot(path=path)
    page.close()


def main():
    os.makedirs(PREVIEWS, exist_ok=True)
    port = free_port()
    base_url = f"http://127.0.0.1:{port}/"
    base_origin = f"http://127.0.0.1:{port}"
    srv = subprocess.Popen(
        [sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1", "--directory", ROOT],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    started_at = datetime.now(KST).isoformat(timespec="seconds")
    tracker = ConsoleTracker(base_origin)

    try:
        if not wait_port(port):
            raise RuntimeError("local http server did not start")

        # 로컬 서버가 실제 파일을 서빙하는지 확인
        with urllib.request.urlopen(base_url, timeout=5) as r:
            html_head = r.read().decode("utf-8", "ignore")
        check("server.serves", "로컬 HTTP 서버가 index.html을 서빙", "AI 부수익 루트 1분 진단" in html_head, base_url)

        DEPLOY_URL = "https://koreansumilim.github.io/ai-income-finder/"
        with urllib.request.urlopen(base_url + "config.js", timeout=5) as r:
            config_js = r.read().decode("utf-8", "ignore")
        m_site = re.search(r"siteUrl:\s*'([^']*)'", config_js)
        config_site_url = m_site.group(1) if m_site else ""
        check("config.siteUrl", "config.js siteUrl = 배포 주소", config_site_url == DEPLOY_URL, config_site_url)
        m_coupang = re.search(r"coupangBanner:\s*\{([^}]*)\}", config_js, re.S)
        coupang_block = m_coupang.group(1) if m_coupang else ""
        check("config.coupang_live", "config.js coupangBanner 활성(enabled:true · 쿠팡 파트너스 https 링크) + title/description/url/ctaLabel 필드",
              bool(m_coupang) and re.search(r"enabled:\s*true", coupang_block) is not None and re.search(r"url:\s*'https://link\.coupang\.com/[^']+'", coupang_block) is not None and all(k in coupang_block for k in ["title:", "description:", "url:", "ctaLabel:"]),
              coupang_block.strip().replace("\n", " ")[:140])
        m_coupang_mid = re.search(r"coupangMidBanner:\s*\{([^}]*)\}", config_js, re.S)
        coupang_mid_block = m_coupang_mid.group(1) if m_coupang_mid else ""
        check("config.coupang_mid_live", "config.js coupangMidBanner 활성(enabled:true) + kicker·title·description·url·ctaLabel·공식 대가성 문구",
              bool(m_coupang_mid) and re.search(r"enabled:\s*true", coupang_mid_block) is not None
              and re.search(r"url:\s*'https://link\.coupang\.com/[^']+'", coupang_mid_block) is not None
              and all(k in coupang_mid_block for k in ["kicker:", "title:", "description:", "url:", "ctaLabel:", "disclosure:"])
              and "badge:" not in coupang_mid_block,
              coupang_mid_block.strip().replace("\n", " ")[:160])
        m_kitlinks = re.search(r"kitLinks:\s*\{([^}]*)\}", config_js, re.S)
        kitlinks_block = m_kitlinks.group(1) if m_kitlinks else ""
        kitlinks_map = dict(re.findall(r"(\w+):\s*'([^']*)'", kitlinks_block))
        check("config.kitLinks5", "config.js kitLinks 5개 유형 모두 크티 상품 URL(https://ctee.kr/item/store/130780)로 설정",
              set(kitlinks_map) == {"quiet_file", "global_niche", "micro_webtool", "automation_sheet", "digital_stationery"}
              and all(v == "https://ctee.kr/item/store/130780" for v in kitlinks_map.values()),
              kitlinks_map)
        check("config.kitComingSoon_false", "config.js kitComingSoon:false (키트 구매 버튼 활성 상태)", re.search(r"kitComingSoon:\s*false", config_js) is not None, "")
        m_wadiz = re.search(r"wadizComingSoon:\s*\{(.*?)\n  \}", config_js, re.S)
        wadiz_block = m_wadiz.group(1) if m_wadiz else ""
        WADIZ_URL = "https://www.wadiz.io/web/wcomingsoon/rwd/438300"
        check("config.wadiz_live", "config.js wadizComingSoon 활성(enabled:true · 와디즈 #438300 오픈예정 알림신청 URL) + badge·title·description·openLabel·rewards·ctaLabel 필드",
              bool(m_wadiz) and re.search(r"enabled:\s*true", wadiz_block) is not None
              and "url: '%s'" % WADIZ_URL in wadiz_block
              and all(k in wadiz_block for k in ["badge:", "title:", "description:", "openLabel:", "rewards:", "ctaLabel:"])
              and "19,900원" in wadiz_block and "29,900원" in wadiz_block,
              wadiz_block.strip().replace("\n", " ")[:160])

        with sync_playwright() as p:
            browser = p.chromium.launch(args=["--no-sandbox"])

            # ================================================================
            # A. 데스크톱 1280 — 랜딩 · 정적/SEO
            # ================================================================
            ctx_d = browser.new_context(viewport={"width": 1280, "height": 860}, device_scale_factor=1)
            ctx_d.add_init_script(NO_SMOOTH_SCROLL)
            ctx_d.grant_permissions(["clipboard-read", "clipboard-write"], origin=base_origin)
            page = ctx_d.new_page()
            tracker.attach(page, "desktop")
            page.goto(base_url, wait_until="networkidle")

            seo = page.evaluate(
                """() => {
                    const m = (sel) => { const el = document.querySelector(sel); return el ? (el.getAttribute('content') || el.getAttribute('href') || el.textContent) : null; };
                    const ld = Array.from(document.querySelectorAll('script[type="application/ld+json"]')).map(s => { try { return JSON.parse(s.textContent); } catch(e) { return null; } }).filter(Boolean);
                    const faqLd = ld.find(x => x['@type'] === 'FAQPage');
                    return {
                        lang: document.documentElement.lang,
                        title: document.title,
                        desc: m('meta[name="description"]'),
                        keywords: m('meta[name="keywords"]'),
                        ogTitle: m('meta[property="og:title"]'),
                        ogDesc: m('meta[property="og:description"]'),
                        ogImage: m('meta[property="og:image"]'),
                        ogUrl: m('meta[property="og:url"]'),
                        twImage: m('meta[name="twitter:image"]'),
                        ogType: m('meta[property="og:type"]'),
                        ogLocale: m('meta[property="og:locale"]'),
                        twCard: m('meta[name="twitter:card"]'),
                        canonical: m('link[rel="canonical"]'),
                        viewport: m('meta[name="viewport"]'),
                        faqLdCount: faqLd ? faqLd.mainEntity.length : 0,
                        faqLdNames: faqLd ? faqLd.mainEntity.map(x => x.name) : [],
                        h1: document.querySelectorAll('h1').length,
                        h1Text: document.querySelector('h1') ? document.querySelector('h1').innerText.replace(/\\s+/g, ' ') : '',
                        faqDetails: document.querySelectorAll('.faq-item').length,
                        faqSummaries: Array.from(document.querySelectorAll('.faq-item summary')).map(x => x.textContent.trim()),
                        faqAnswers: Array.from(document.querySelectorAll('.faq-item .faq-answer')).map(x => x.textContent.replace(/\\s+/g, ' ').trim()),
                        faqLdAnswers: faqLd ? faqLd.mainEntity.map(x => (x.acceptedAnswer && x.acceptedAnswer.text) || '') : [],
                        googleSiteVerification: m('meta[name="google-site-verification"]'),
                        faqSectionSub: document.querySelector('.faq-section .section-sub') ? document.querySelector('.faq-section .section-sub').textContent.trim() : '',
                        typeCards: document.querySelectorAll('.type-card').length,
                        typeCardTexts: Array.from(document.querySelectorAll('.type-card')).map(x => x.textContent.replace(/\\s+/g, ' ').trim()),
                        startButtons: document.querySelectorAll('[data-action="start"]').length,
                        resultHidden: document.querySelector('#result').hidden,
                        quizHidden: document.querySelector('#quiz').hidden,
                        midSlotState: document.querySelector('#coupang-mid-slot') ? document.querySelector('#coupang-mid-slot').getAttribute('data-slot-state') : '',
                        midSlotHidden: document.querySelector('#coupang-mid-slot') ? document.querySelector('#coupang-mid-slot').hidden : null,
                        midVisible: !!(document.querySelector('#coupang-mid-slot .tip-pick') && document.querySelector('#coupang-mid-slot .tip-pick').offsetParent !== null),
                        midTag: document.querySelector('#coupang-mid-card') ? document.querySelector('#coupang-mid-card').tagName : '',
                        midKicker: document.querySelector('.tip-pick-kicker') ? document.querySelector('.tip-pick-kicker').textContent : '',
                        midTitle: document.querySelector('.tip-pick-title') ? document.querySelector('.tip-pick-title').textContent : '',
                        midDesc: document.querySelector('.tip-pick-desc') ? document.querySelector('.tip-pick-desc').textContent : '',
                        midCta: document.querySelector('#coupang-mid-cta') ? document.querySelector('#coupang-mid-cta').textContent.trim() : '',
                        midHref: document.querySelector('#coupang-mid-card') ? document.querySelector('#coupang-mid-card').getAttribute('href') : '',
                        midTarget: document.querySelector('#coupang-mid-card') ? document.querySelector('#coupang-mid-card').getAttribute('target') : '',
                        midRel: document.querySelector('#coupang-mid-card') ? document.querySelector('#coupang-mid-card').getAttribute('rel') : '',
                        midDisclosure: document.querySelector('#coupang-mid-disclosure') ? document.querySelector('#coupang-mid-disclosure').textContent : '',
                        midPartner: document.querySelector('#coupang-mid-card') ? document.querySelector('#coupang-mid-card').textContent.includes('쿠팡 파트너스') : false,
                        midBadgeCount: document.querySelectorAll('#coupang-mid-card .promo-badge').length,
                        midFootFont: document.querySelector('.tip-pick-foot') ? getComputedStyle(document.querySelector('.tip-pick-foot')).fontSize : '',
                        midRect: (() => { const el = document.querySelector('#coupang-mid-card'); if (!el) return null; const r = el.getBoundingClientRect(); return {top: Math.round(r.top + window.scrollY), bottom: Math.round(r.bottom + window.scrollY), w: Math.round(r.width), h: Math.round(r.height)}; })(),
                        typesBottom: (() => { const el = document.querySelector('#types'); if (!el) return null; const r = el.getBoundingClientRect(); return Math.round(r.bottom + window.scrollY); })(),
                        faqTop: (() => { const el = document.querySelector('#faq'); if (!el) return null; const r = el.getBoundingClientRect(); return Math.round(r.top + window.scrollY); })(),
                        landingBannerSlotState: document.querySelector('#coupang-banner-slot') ? document.querySelector('#coupang-banner-slot').getAttribute('data-slot-state') : '',
                        landingBanner: (() => { const b = document.querySelector('#coupang-banner-landing'); if (!b) return null; const r = b.getBoundingClientRect(); return {state: b.getAttribute('data-coupang-state'), visible: b.offsetParent !== null, top: Math.round(r.top + window.scrollY), title: document.querySelector('#coupang-banner-landing .coupang-title') ? document.querySelector('#coupang-banner-landing .coupang-title').textContent.trim() : '', desc: document.querySelector('#coupang-banner-landing .coupang-desc') ? document.querySelector('#coupang-banner-landing .coupang-desc').textContent.trim() : '', href: document.querySelector('#coupang-cta-landing') ? document.querySelector('#coupang-cta-landing').getAttribute('href') : '', rel: document.querySelector('#coupang-cta-landing') ? document.querySelector('#coupang-cta-landing').getAttribute('rel') : '', disclosure: document.querySelector('#coupang-disclosure-landing') ? document.querySelector('#coupang-disclosure-landing').textContent.trim() : ''}; })(),
                        ogImageExists: null,
                    };
                }"""
            )
            metrics["seo"] = seo

            check("seo.lang", "html lang=ko", seo["lang"] == "ko", seo["lang"])
            check("seo.title", "title = 범용 타깃 새 문구(직장인·N잡러·육아맘 순서) · 80자 이하", seo["title"] == EXPECTED_TITLE and len(seo["title"]) <= 80, f"{len(seo['title'])}자 · {seo['title']}")
            check("seo.desc", "meta description 80자 이상 + AI 부수익 + 직장인·N잡러·육아맘·비전공자 순서", len(seo["desc"] or "") >= 80 and "AI 부수익" in seo["desc"] and "직장인·N잡러·육아맘·비전공자" in seo["desc"], f"{len(seo['desc'] or '')}자")
            check("seo.og_desc", "og:description 에 직장인·N잡러·육아맘·비전공자 순서 포함", "직장인·N잡러·육아맘·비전공자" in (seo["ogDesc"] or ""), seo["ogDesc"])
            check("seo.keywords", "meta keywords 에 직장인·N잡러·육아맘·비전공자·크티·Etsy 포함", all(k in (seo["keywords"] or "") for k in ["AI 부수익", "직장인", "N잡러", "육아맘", "비전공자", "크티", "Etsy"]))
            check("seo.google_verification", "google-site-verification 메타 태그 보존", seo["googleSiteVerification"] == "mgAqCzNkf-Hafx-MFRhesnmiX5JUXHTx2pTtI01GIb0", seo["googleSiteVerification"])
            check("seo.faq_section_sub", "FAQ section-sub에 직장인·N잡러·육아맘·비전공자 순서 표현", "직장인·N잡러·육아맘·비전공자" in seo["faqSectionSub"], seo["faqSectionSub"])
            check("seo.type_card_general", "유형 04 카드 = 범용 자동화 시트 문구(육아 표현 없음)", len(seo["typeCardTexts"]) > 3 and "가계부·일정 관리·업무/셀러 자동화 시트로 크티·와디즈에서 팔기" in seo["typeCardTexts"][3] and not any("육아" in t for t in seo["typeCardTexts"]), seo["typeCardTexts"][3][:90] if len(seo["typeCardTexts"]) > 3 else seo["typeCardTexts"])
            check("seo.og", "Open Graph 5종(og:title/description/image/type/locale)", all([seo["ogTitle"], seo["ogDesc"], seo["ogImage"], seo["ogType"] == "website", seo["ogLocale"] == "ko_KR"]), f"og:image={seo['ogImage']}")
            check("seo.twitter", "Twitter card summary_large_image", seo["twCard"] == "summary_large_image", seo["twCard"])
            check("seo.canonical", "canonical 링크 존재", seo["canonical"] is not None, str(seo["canonical"]))
            check("seo.absolute_urls", "og:url · og:image · twitter:image · canonical = 배포 절대 URL",
                  seo["ogUrl"] == DEPLOY_URL and seo["ogImage"] == DEPLOY_URL + "previews/og.png" and seo["twImage"] == DEPLOY_URL + "previews/og.png" and seo["canonical"] == DEPLOY_URL,
                  f"og:url={seo['ogUrl']} og:image={seo['ogImage']} tw:image={seo['twImage']} canonical={seo['canonical']}")
            check("seo.faq_ld", "JSON-LD FAQPage 8문항 = 화면 FAQ 8개", seo["faqLdCount"] == 8 and seo["faqDetails"] == 8 and seo["faqLdNames"] == seo["faqSummaries"], f"LD {seo['faqLdCount']} / 화면 {seo['faqDetails']}")
            check("seo.faq_keywords", "FAQ #1 새 제목(본업·육아와 병행하며 하루 1시간) + 답변에 직장인 퇴근 후·육아 낮잠 예시 포함(화면·JSON-LD 모두) + 인스타·얼굴 / 비전공자·코딩 질문",
                  seo["faqSummaries"][0] == "본업·육아와 병행하며 하루 1시간으로 가능한가요?" and
                  "퇴근 후" in seo["faqAnswers"][0] and "낮잠" in seo["faqAnswers"][0] and
                  "퇴근 후" in seo["faqLdAnswers"][0] and "낮잠" in seo["faqLdAnswers"][0] and
                  any("인스타" in s and "얼굴" in s for s in seo["faqSummaries"]) and
                  any("비전공자" in s and "코딩" in s for s in seo["faqSummaries"]))
            check("landing.h1", "h1 1개 · 핵심 문구", seo["h1"] == 1 and "AI로 부수입" in seo["h1Text"], seo["h1Text"][:60])
            check("landing.types5", "5가지 루트 카드 5개", seo["typeCards"] == 5, seo["typeCards"])
            check("landing.cta", "진단 시작 버튼 4개 이상(헤더/히어로/유형/하단)", seo["startButtons"] >= 4, seo["startButtons"])
            check("landing.initial_hidden", "첫 화면에서 퀴즈·결과 숨김", seo["quizHidden"] and seo["resultHidden"])

            # 랜딩 쿠팡 파트너스: 중간 팁 카드(5가지 루트 아래 · 첫 로드부터 노출) + 랜딩 맨 아래 하단 배너
            check("coupang.mid_active", "랜딩 첫 로드부터 중간 쿠팡 팁 카드 노출(5가지 루트 아래) · 카드 전체 링크(_blank/sponsored) · 조용한 11px 공식 고지",
                  seo["midSlotState"] == "active" and seo["midSlotHidden"] is False and seo["midVisible"] is True
                  and seo["midTag"] == "A"
                  and seo["midKicker"] == "💡 집에서 작업할 때 같이 챙기기"
                  and seo["midTitle"] == "하루 1시간 앉아서 작업한다면, 노트북 거치대 하나쯤"
                  and seo["midDesc"] == "홈플래닛 와이드형 메탈 쿨링홀 노트북 거치대 — 높이와 각도를 조절할 수 있어 오래 앉아 작업할 때 한결 편해져요."
                  and seo["midHref"] == "https://link.coupang.com/a/jB6ogNBekS"
                  and seo["midTarget"] == "_blank" and "noopener" in (seo["midRel"] or "") and "sponsored" in (seo["midRel"] or "")
                  and seo["midCta"] == "거치대 살펴보기 →"
                  and seo["midPartner"] is True and seo["midBadgeCount"] == 0
                  and seo["midFootFont"] == "11px"
                  and seo["midDisclosure"] == "이 포스팅은 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.",
                  f"{seo['midTitle']} · {seo['midHref']} · {seo['midRel']}")
            check("coupang.mid_position", "중간 쿠팡 팁 카드는 5가지 루트 섹션 아래·FAQ 위(첫 스크롤 경로)에 배치",
                  seo["midRect"] and seo["typesBottom"] is not None and seo["faqTop"] is not None
                  and seo["midRect"]["top"] >= seo["typesBottom"] - 1
                  and seo["midRect"]["bottom"] <= seo["faqTop"] + 1,
                  f"types bottom={seo['typesBottom']} / mid={seo['midRect']} / faq top={seo['faqTop']}")
            lb = seo["landingBanner"]
            check("coupang.landing_banner", "랜딩 맨 아래 하단 쿠팡 배너도 첫 로드부터 노출(같은 coupangBanner 설정 · 공식 고지 포함)",
                  seo["landingBannerSlotState"] == "active" and lb is not None and lb["visible"] is True
                  and lb["state"] == "active"
                  and lb["title"] == "이 루트 시작할 때 많이 보는 AI 실전 입문서"
                  and lb["desc"] == "「된다! 하루 만에 끝내는 챗GPT 활용법」 — 비전공자·초보자도 바로 따라 하는 실무 활용서"
                  and lb["href"] == "https://link.coupang.com/a/jB6jzQKUcS"
                  and lb["rel"] and "noopener" in lb["rel"] and "sponsored" in lb["rel"]
                  and lb["disclosure"] == "이 포스팅은 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.",
                  f"{lb}")

            # 랜딩 데스크톱 레이아웃
            ov = overflow_info(page)
            metrics["desktop_landing_overflow"] = ov
            check("layout.desktop_1280_landing", "데스크톱 1280 랜딩 가로 스크롤 0", ov["docScrollWidth"] <= 1280 and ov["bodyScrollWidth"] <= 1280 and not ov["offenders"] and ov["innerWidth"] == 1280, f"scrollWidth={ov['docScrollWidth']}/{ov['innerWidth']}")
            cols = page.evaluate(
                """() => {
                    const c = document.querySelector('.hero-copy').getBoundingClientRect();
                    const v = document.querySelector('.hero-visual').getBoundingClientRect();
                    const t = Array.from(document.querySelectorAll('.type-card')).map(x => x.getBoundingClientRect());
                    return {copyRight: Math.round(c.right), visualLeft: Math.round(v.left), typeRows: new Set(t.map(x => Math.round(x.top))).size, typeCount: t.length};
                }"""
            )
            check("layout.desktop_hero_2col", "히어로 2단(좌 텍스트 · 우 미리보기 카드)", cols["visualLeft"] > cols["copyRight"] - 10 and cols["copyRight"] < 700, cols)
            check("layout.desktop_typegrid", "유형 카드 5개가 한 줄(1280)로 배치", cols["typeRows"] == 1 and cols["typeCount"] == 5, cols)

            # 랜딩 스크린샷
            page.evaluate("window.scrollTo(0, 0)")
            page.wait_for_timeout(150)
            page.screenshot(path=os.path.join(PREVIEWS, "landing.png"))

            # FAQ 토글 동작
            page.click(".faq-item:nth-of-type(2) summary")
            faq_open = page.evaluate("document.querySelectorAll('.faq-item')[1].open")
            check("landing.faq_toggle", "FAQ <details> 접기/펼치기 동작", faq_open is True)

            # ================================================================
            # B. 퀴즈 상호작용 (진행률 · 이전/다음 · 처음부터)
            # ================================================================
            page.click('.hero-actions [data-action="start"]')
            page.wait_for_selector("#quiz:not([hidden])")
            q1 = page.evaluate(
                """() => ({
                    counter: document.querySelector('#quiz-counter').textContent.replace(/\\s/g,''),
                    title: document.querySelector('#quiz-title').textContent,
                    options: document.querySelectorAll('#quiz-options .option').length,
                    prevDisabled: document.querySelector('#quiz-prev').disabled,
                    nextDisabled: document.querySelector('#quiz-next').disabled,
                    barWidth: document.querySelector('#quiz-progress-fill').getBoundingClientRect().width,
                    barAria: document.querySelector('#quiz-progress').getAttribute('aria-valuenow'),
                    quizHidden: document.querySelector('#quiz').hidden,
                    landingHidden: document.querySelector('#view-landing').hidden,
                })"""
            )
            check("quiz.start", "진단 시작 → 1/6 질문 표시, 이전·다음 비활성, 진행률 17%", q1["counter"] == "Q1/6" and q1["options"] == 3 and q1["prevDisabled"] and q1["nextDisabled"] and q1["barAria"] == "17" and q1["barWidth"] > 0 and q1["landingHidden"], q1)

            page.click('.option[data-value="t60"]')
            page.wait_for_timeout(60)
            sel = page.evaluate("""() => ({checked: document.querySelector('.option[data-value="t60"]').getAttribute('aria-checked'), nextDisabled: document.querySelector('#quiz-next').disabled, cls: document.querySelector('.option[data-value="t60"]').className})""")
            check("quiz.select", "옵션 선택 시 aria-checked=true · 다음 버튼 활성", sel["checked"] == "true" and not sel["nextDisabled"] and "is-selected" in sel["cls"], sel)

            # 중간 스크린샷용: 2번째 질문으로 이동해 선택 상태에서 촬영
            page.click("#quiz-next")
            page.wait_for_function("document.querySelector('#quiz-counter').textContent.replace(/\\s/g,'') === 'Q2/6'")
            page.click('.option[data-value="write"]')
            page.wait_for_timeout(120)
            page.screenshot(path=os.path.join(PREVIEWS, "quiz.png"))

            q2 = page.evaluate("""() => ({counter: document.querySelector('#quiz-counter').textContent.replace(/\\s/g,''), title: document.querySelector('#quiz-title').textContent, prevDisabled: document.querySelector('#quiz-prev').disabled, barAria: document.querySelector('#quiz-progress').getAttribute('aria-valuenow')})""")
            check("quiz.next_progress", "다음 질문(Q2/6) · 진행률 33% · 이전 활성", q2["counter"] == "Q2/6" and q2["barAria"] == "33" and not q2["prevDisabled"], q2)

            page.click("#quiz-prev")
            page.wait_for_function("document.querySelector('#quiz-counter').textContent.replace(/\\s/g,'') === 'Q1/6'")
            back = page.evaluate("""() => ({checked: document.querySelector('.option[data-value="t60"]').getAttribute('aria-checked'), nextDisabled: document.querySelector('#quiz-next').disabled})""")
            check("quiz.prev_keeps", "이전 버튼 → Q1로 돌아가도 선택 유지", back["checked"] == "true" and not back["nextDisabled"], back)

            page.click("#quiz-restart")
            page.wait_for_timeout(80)
            restart = page.evaluate("""() => ({counter: document.querySelector('#quiz-counter').textContent.replace(/\\s/g,''), selected: document.querySelectorAll('.option.is-selected').length, nextDisabled: document.querySelector('#quiz-next').disabled})""")
            check("quiz.restart_mini", "퀴즈 중 '처음부터' → 답변 초기화", restart["counter"] == "Q1/6" and restart["selected"] == 0 and restart["nextDisabled"], restart)

            # ================================================================
            # C. 5가지 결과 유형 UI 풀 플로우 + 공유 링크
            # ================================================================
            # 로컬 플로우 검증에서는 siteUrl을 로컬 주소로 치환해 공유 링크가 로컬 서버에서 열리도록 함
            with open(os.path.join(ROOT, "config.js"), "r", encoding="utf-8") as f:
                original_config = f.read()
            local_site_config = re.sub(r"siteUrl:\s*'[^']*'", "siteUrl: '%s'" % base_url, original_config)
            ctx_d.route("**/config.js", lambda route: route.fulfill(status=200, content_type="application/javascript; charset=utf-8", body=local_site_config))
            archetype_results = {}
            for type_id, answers in ARCHETYPES.items():
                reached = run_quiz_flow(page, answers, base_url)
                info = inspect_result(page)
                archetype_results[type_id] = {"reached": reached, "url": page.url, "title": info["title"] if info else None}
                ok = (
                    reached == type_id
                    and info is not None
                    and info["title"] == TYPE_NAMES[type_id]
                    and info["chips"] == 6
                    and info["why"] == 3
                    and len(info["stats"]) == 3
                    and info["weeks"] == 4
                    and all(n >= 3 for n in info["tasksPerWeek"])
                    and info["tools"] >= 5
                    and info["mistakes"] >= 3
                    and info["reality"] >= 60
                    and info["kitItems"] == 4
                    and info["kitItemTexts"] == KIT_ITEMS
                    and info["copyBtn"] and info["retakeBtn"]
                    and info["otherTypes"] == 4
                    and (type_id in page.url or TYPE_NAMES[type_id] in info["docTitle"])
                )
                check(f"result.{type_id}", f"[{type_id}] 퀴즈→결과: {TYPE_NAMES[type_id]} (로드맵 4주·도구·실수·키트·공유)", ok,
                      f"weeks={info['weeks']} tasks={info['tasksPerWeek']} tools={info['tools']} mistakes={info['mistakes']} kit={info['kitState']} url={page.url.split('?')[-1]}")
                # URL 파라미터 확인
                ok_url = f"r={type_id}" in page.url and f"a={'-'.join(answers)}" in page.url
                check(f"result.{type_id}.url", f"[{type_id}] 결과 URL에 r·a 파라미터 기록", ok_url, page.url)

                # 결과 화면 스크린샷 (desktop 1280×900) — 복사 클릭 전에 깨끗한 상단 화면 촬영
                if type_id in ("quiet_file",):
                    page.evaluate("const el = document.querySelector('.result-shell'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 84);")
                    page.wait_for_timeout(200)
                    page.screenshot(path=os.path.join(PREVIEWS, "result.png"))
                    page.screenshot(path=os.path.join(PREVIEWS, "result_full.png"), full_page=True)
                    # 데스크톱 결과 레이아웃
                    ovr = overflow_info(page)
                    metrics["desktop_result_overflow"] = ovr
                    check("layout.desktop_1280_result", "데스크톱 1280 결과 가로 스크롤 0", ovr["docScrollWidth"] <= 1280 and ovr["bodyScrollWidth"] <= 1280 and not ovr["offenders"], f"scrollWidth={ovr['docScrollWidth']}/{ovr['innerWidth']}")
                    wk = page.evaluate("Array.from(document.querySelectorAll('.week-card')).map(x => Math.round(x.getBoundingClientRect().top + window.scrollY))")
                    check("layout.desktop_roadmap_4col", "로드맵 4주 카드가 한 줄(4열)로 배치", len(set(wk)) == 1 and len(wk) == 4, wk)

                # 공유 링크 복사 → 클립보드 → 새 탭에서 동일 결과 복원
                if type_id == "quiet_file" or type_id == "micro_webtool":
                    page.click("#copy-link")
                    page.wait_for_function("document.querySelector('#copy-feedback').textContent.includes('복사')")
                    fb = page.inner_text("#copy-feedback")
                    clip = page.evaluate("navigator.clipboard.readText()")
                    check(f"share.{type_id}.copy", f"[{type_id}] 공유 링크 복사 → 클립보드에 현재 결과 URL", clip == page.url and fb.startswith("✓"), f"clipboard={clip}")

                    p2 = ctx_d.new_page()
                    tracker.attach(p2, f"shared-{type_id}")
                    p2.goto(clip, wait_until="networkidle")
                    shared_type = p2.get_attribute(".result-shell", "data-result-type")
                    shared_info = inspect_result(p2)
                    check(f"share.{type_id}.reopen", f"[{type_id}] 복사한 링크로 새 탭 진입 시 같은 결과·답변 복원",
                          shared_type == type_id and shared_info and shared_info["title"] == TYPE_NAMES[type_id] and shared_info["chips"] == 6,
                          f"type={shared_type} title={shared_info['title'] if shared_info else None}")
                    # 복원된 페이지에서 '다시 테스트하기' → Q1부터
                    p2.click("#retake-btn")
                    p2.wait_for_selector("#quiz:not([hidden])")
                    rt = p2.evaluate("""() => ({counter: document.querySelector('#quiz-counter').textContent.replace(/\\s/g,''), selected: document.querySelectorAll('.option.is-selected').length, search: location.search})""")
                    check(f"share.{type_id}.retake", f"[{type_id}] 결과 화면 '다시 테스트하기' → Q1 초기화·URL 정리", rt["counter"] == "Q1/6" and rt["selected"] == 0 and rt["search"] == "", rt)
                    p2.close()

            metrics["archetype_results"] = archetype_results

            # 결과 화면에서 헤더 '5가지 루트' 클릭 → 랜딩 유형 섹션으로 복귀
            page.goto(base_url + "?r=quiet_file&a=t60-write-pc-hidden-kr-file", wait_until="networkidle")
            page.click('.site-nav a[href="#types"]')
            page.wait_for_timeout(150)
            nav = page.evaluate("""() => ({view: document.body.getAttribute('data-view'), typesHidden: document.querySelector('#types').hidden, resultHidden: document.querySelector('#result').hidden, top: Math.round(document.querySelector('#types').getBoundingClientRect().top), search: location.search})""")
            check("nav.types_from_result", "결과 화면에서 헤더 '5가지 루트' 클릭 → 랜딩 유형 섹션으로 이동", nav["view"] == "landing" and not nav["typesHidden"] and nav["resultHidden"] and 0 <= nav["top"] <= 200 and nav["search"] == "", nav)

            # 결과 화면에서 공유 버튼(Web Share API 없는 headless) 숨김 확인 & 486 조합 전수 계산
            combo = page.evaluate(
                """() => {
                    const F = window.AIFinder;
                    const vals = F.questions.map(q => q.options.map(o => o.value));
                    const counts = {}; F.typeOrder.forEach(t => counts[t] = 0);
                    let total = 0; const combos = [];
                    const rec = (i, cur) => {
                        if (i === vals.length) {
                            const answers = {}; F.questions.forEach((q, k) => answers[q.id] = cur[k]);
                            const win = F.computeType(answers).type;
                            counts[win] += 1; total += 1; combos.push([cur.join('-'), win]);
                            return;
                        }
                        vals[i].forEach(v => rec(i + 1, cur.concat(v)));
                    };
                    rec(0, []);
                    // 유형 콘텐츠 스키마 검증
                    const schema = {};
                    F.typeOrder.forEach(t => {
                        const d = F.types[t];
                        schema[t] = {
                            name: d.name,
                            why: d.why.length,
                            weeks: d.roadmap.length,
                            tasksPerWeek: d.roadmap.map(w => w.tasks.length),
                            tools: d.tools.length,
                            mistakes: d.mistakes.length,
                            kitItems: d.kit.items.length,
                            hasStats: !!(d.stats.firstProduct && d.stats.firstSale && d.stats.priceRange),
                            hasReality: d.reality.length > 50,
                            kitName: d.kit.name,
                        };
                    });
                    const generalized = {};
                    F.typeOrder.forEach(t => {
                        const d = F.types[t];
                        const txt = JSON.stringify(d);
                        generalized[t] = {
                            hasParenting: /육아/.test(txt),
                            hasOldCounts: /프롬프트 (8종|6종|7종)|체크리스트 12항목|12항목/.test(txt),
                            kitItems: d.kit.items,
                        };
                    });
                    return {total, counts, schema, generalized, sample: combos.slice(0, 3)};
                }"""
            )
            metrics["combinations"] = {"total": combo["total"], "counts": combo["counts"]}
            check("scoring.486", "전체 486개 답변 조합 계산", combo["total"] == 486, combo["total"])
            check("scoring.reachable5", "5가지 결과 유형 모두 도달 가능(최소 1개 조합 이상)", all(combo["counts"][t] > 0 for t in combo["counts"]), combo["counts"])
            check("scoring.balance", "유형별 분포가 한쪽으로 쏠리지 않음(각 유형 10% 이상)", all(v >= 48 for v in combo["counts"].values()), combo["counts"])
            bad_schema = [t for t, s in combo["schema"].items() if not (s["why"] == 3 and s["weeks"] == 4 and all(n >= 3 for n in s["tasksPerWeek"]) and s["tools"] >= 5 and s["mistakes"] >= 3 and s["kitItems"] >= 4 and s["hasStats"] and s["hasReality"])]
            check("content.schema5", "5개 유형 콘텐츠 필수 항목(이유 3·4주 로드맵·도구 5+·실수 3+·키트 4+)", not bad_schema and len(combo["schema"]) == 5, bad_schema or "all ok")
            metrics["type_schema"] = combo["schema"]
            gen = combo["generalized"]
            check("content.generalized", "5개 유형 문구 범용화(육아 전용 표현 0) + 키트 items가 실제 크티 올인원 키트(130780) 구성 4종과 일치",
                  all((not g["hasParenting"]) and (not g["hasOldCounts"]) and g["kitItems"] == KIT_ITEMS for g in gen.values()),
                  {t: {"parenting": g["hasParenting"], "oldCounts": g["hasOldCounts"], "kit": g["kitItems"]} for t, g in gen.items()})
            metrics["generalized"] = gen

            # 486개 조합 중 UI로 도달 불가한 유형이 없는지: 이미 5개 유형 UI 검증 완료
            # ================================================================
            # D. config.js kitLinks 활성/준비 중 토글 검증
            # ================================================================
            with open(os.path.join(ROOT, "config.js"), "r", encoding="utf-8") as f:
                original_config = f.read()
            def config_variant(link_value, coming_soon):
                patched = re.sub(r"kitLinks:\s*\{[^}]*\}", "kitLinks: {\n    quiet_file: '',\n    global_niche: '',\n    micro_webtool: '%s',\n    automation_sheet: '',\n    digital_stationery: ''\n  }" % link_value, original_config)
                patched = re.sub(r"kitComingSoon:\s*(true|false)", "kitComingSoon: %s" % ("true" if coming_soon else "false"), patched)
                return patched

            # D-1: micro_webtool URL 채움 → 활성 버튼
            active_js = config_variant("https://ctee.kr/item/store/999001", False)
            ctx_k = browser.new_context(viewport={"width": 1280, "height": 860})
            ctx_k.add_init_script(NO_SMOOTH_SCROLL)
            pk = ctx_k.new_page()
            tracker.attach(pk, "kit-active")
            pk.route("**/config.js", lambda route: route.fulfill(status=200, content_type="application/javascript; charset=utf-8", body=active_js))
            pk.goto(base_url + "?r=micro_webtool&a=t60-system-pc-blog-global-tool", wait_until="networkidle")
            kit_active = inspect_result(pk)
            check("kit.active", "config.js에 kitLinks URL을 넣으면 구매 버튼 활성(가격 12,900원·새 탭)",
                  kit_active["kitState"] == "active" and kit_active["kitActiveHref"] == "https://ctee.kr/item/store/999001" and kit_active["kitActiveTarget"] == "_blank" and not kit_active["kitDisabledBtn"] and kit_active["kitPriceText"] == "12,900원",
                  f"state={kit_active['kitState']} href={kit_active['kitActiveHref']} price={kit_active['kitPriceText']}")
            # 링크가 빈 다른 유형은 준비 중 유지
            pk.goto(base_url + "?r=quiet_file&a=t60-write-pc-hidden-kr-file", wait_until="networkidle")
            kit_other = inspect_result(pk)
            check("kit.active_others_pending", "URL이 비어 있는 다른 유형은 '준비 중' + KJI 출판 플레이스 링크",
                  kit_other["kitState"] == "pending" and kit_other["kitDisabledBtn"] and kit_other["kitFallbackHref"] == "https://ctee.kr/place/kjibooks",
                  f"state={kit_other['kitState']} fallback={kit_other['kitFallbackHref']}")
            pk.close()

            # D-2: kitComingSoon true → URL이 있어도 준비 중
            soon_js = config_variant("https://ctee.kr/item/store/999001", True)
            pk2 = ctx_k.new_page()
            tracker.attach(pk2, "kit-soon")
            pk2.route("**/config.js", lambda route: route.fulfill(status=200, content_type="application/javascript; charset=utf-8", body=soon_js))
            pk2.goto(base_url + "?r=micro_webtool&a=t60-system-pc-blog-global-tool", wait_until="networkidle")
            kit_soon = inspect_result(pk2)
            check("kit.coming_soon_toggle", "kitComingSoon:true 토글 시 연결 URL이 있어도 전체 '준비 중'", kit_soon["kitState"] == "pending" and kit_soon["kitDisabledBtn"], kit_soon["kitState"])
            pk2.close()
            ctx_k.close()

            # ================================================================
            # D-2b. coupangBanner 배너 토글 검증
            # ================================================================
            COUPANG_DISCLOSURE = "이 포스팅은 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다."

            def coupang_variant(enabled, url):
                block = "coupangBanner: {\n    enabled: %s,\n    title: '준비물 모음',\n    description: '쿠팡에서 많이 찾는 아이템',\n    url: '%s',\n    ctaLabel: '쿠팡에서 보기'\n  }" % ("true" if enabled else "false", url)
                return re.sub(r"coupangBanner:\s*\{[^}]*\}", block, original_config, flags=re.S)

            ctx_c = browser.new_context(viewport={"width": 1280, "height": 860}, device_scale_factor=1)
            ctx_c.add_init_script(NO_SMOOTH_SCROLL)
            result_url = base_url + "?r=quiet_file&a=t60-write-pc-hidden-kr-file"

            # 실제 config.js — 쿠팡 배너 활성(쿠팡 파트너스 링크 + 필수 안내 문구)
            pc0 = ctx_c.new_page()
            tracker.attach(pc0, "coupang-default")
            pc0.goto(result_url, wait_until="networkidle")
            c0 = inspect_result(pc0)["coupang"]
            check("coupang.live_active", "실제 config.js: 결과 화면 하단에 쿠팡 배너 + 필수 대가성 문구 표시",
                  bool(c0) and c0["state"] == "active" and c0["title"] == "이 루트 시작할 때 많이 보는 AI 실전 입문서"
                  and c0["desc"] == "「된다! 하루 만에 끝내는 챗GPT 활용법」 — 비전공자·초보자도 바로 따라 하는 실무 활용서"
                  and c0["disclosure"] == COUPANG_DISCLOSURE and c0["ctaHref"] == "https://link.coupang.com/a/jB6jzQKUcS"
                  and c0["ctaTarget"] == "_blank" and "sponsored" in (c0["ctaRel"] or "")
                  and "쿠팡에서 보기" in c0["ctaText"] and c0["isLast"] and c0["height"] > 60,
                  c0)
            pc0.close()

            # enabled=false + url 있어도 숨김
            pc1 = ctx_c.new_page()
            tracker.attach(pc1, "coupang-off")
            pc1.route("**/config.js", lambda route: route.fulfill(status=200, content_type="application/javascript; charset=utf-8", body=coupang_variant(False, "https://link.coupang.com/a/test123")))
            pc1.goto(result_url, wait_until="networkidle")
            c1 = inspect_result(pc1)["coupang"]
            check("coupang.disabled_with_url", "enabled:false이면 url이 있어도 배너 없음", c1 is None, c1)
            pc1.close()

            # enabled=true + url 빈값 → 숨김
            pc2 = ctx_c.new_page()
            tracker.attach(pc2, "coupang-empty-url")
            pc2.route("**/config.js", lambda route: route.fulfill(status=200, content_type="application/javascript; charset=utf-8", body=coupang_variant(True, "")))
            pc2.goto(result_url, wait_until="networkidle")
            c2 = inspect_result(pc2)["coupang"]
            check("coupang.empty_url_hidden", "enabled:true지만 url이 비어 있으면 배너 없음", c2 is None, c2)
            pc2.close()

            # enabled=true + https url → 결과 하단에 배너 + 필수 안내 문구 렌더링
            pc3 = ctx_c.new_page()
            tracker.attach(pc3, "coupang-active")
            pc3.route("**/config.js", lambda route: route.fulfill(status=200, content_type="application/javascript; charset=utf-8", body=coupang_variant(True, "https://link.coupang.com/a/test123")))
            pc3.goto(result_url, wait_until="networkidle")
            c3 = inspect_result(pc3)["coupang"]
            ok_c3 = bool(c3) and (
                c3["state"] == "active" and c3["title"] == "준비물 모음" and c3["desc"] == "쿠팡에서 많이 찾는 아이템"
                and c3["disclosure"] == COUPANG_DISCLOSURE and c3["ctaHref"] == "https://link.coupang.com/a/test123"
                and c3["ctaTarget"] == "_blank" and "sponsored" in (c3["ctaRel"] or "")
                and "쿠팡에서 보기" in c3["ctaText"] and c3["isLast"] and c3["height"] > 60
            )
            check("coupang.active_render", "coupangBanner.enabled:true + url → 결과 하단 배너 + 필수 안내 문구 렌더링", ok_c3, c3)
            ovc = overflow_info(pc3)
            check("coupang.desktop_no_overflow", "쿠팡 배너 표시 상태 데스크톱 1280 가로 스크롤 0", ovc["docScrollWidth"] <= 1280 and not ovc["offenders"], f"scrollWidth={ovc['docScrollWidth']}")
            banner_box = pc3.evaluate("const el = document.querySelector('#coupang-banner'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 120); ({h: Math.round(el.getBoundingClientRect().height), bottom: Math.round(el.getBoundingClientRect().bottom)})")
            pc3.wait_for_timeout(200)
            pc3.screenshot(path=os.path.join(PREVIEWS, "coupang_banner.png"))
            pc3.close()
            ctx_c.close()

            # D-2c. wadizComingSoon 카드 (#438300) — 기본 config.js에서 키트 카드 아래 병행 노출
            ctx_w = browser.new_context(viewport={"width": 1280, "height": 860}, device_scale_factor=1)
            ctx_w.add_init_script(NO_SMOOTH_SCROLL)
            pw0 = ctx_w.new_page()
            tracker.attach(pw0, "wadiz-default")
            pw0.goto(result_url, wait_until="networkidle")
            w0 = inspect_result(pw0)
            wd0 = w0["wadiz"]
            check("wadiz.live_active", "실제 config.js: 결과 화면 키트 카드 바로 아래에 와디즈 #438300 알림신청 카드 병행 노출(뱃지·제목·오픈일·리워드 2종·알림신청 CTA)",
                  bool(wd0) and wd0["state"] == "active" and wd0["project"] == "438300"
                  and "1월 7일" in wd0["badge"] and "알림신청" in wd0["badge"]
                  and wd0["title"] == "AI 부수입 실전 가이드북 — 5가지 중 1개, 오늘 바로 시작"
                  and "1월 7일" in wd0["open"] and "오전 10시" in wd0["open"]
                  and wd0["rewardCount"] == 2 and wd0["names"] == ["얼리버드", "풀패키지"]
                  and wd0["prices"] == ["19,900원", "29,900원"]
                  and wd0["originals"] == ["정가 24,900원", "정가 34,900원"]
                  and wd0["ctaHref"] == WADIZ_URL and wd0["ctaTarget"] == "_blank"
                  and "noopener" in (wd0["ctaRel"] or "") and "noreferrer" in (wd0["ctaRel"] or "")
                  and "알림신청 하러 가기" in wd0["ctaText"] and wd0["height"] > 120,
                  f"{wd0}")
            check("wadiz.placement", "와디즈 카드는 키트(크티 130780) 카드 바로 아래·공유 섹션 앞에 배치, 쿠팡 배너는 여전히 결과 맨 아래",
                  bool(wd0) and wd0["afterKit"] and wd0["beforeShare"]
                  and w0["coupang"] and w0["coupang"]["state"] == "active" and w0["coupang"]["isLast"]
                  and w0["kitState"] == "active" and w0["kitActiveHref"] == "https://ctee.kr/item/store/130780"
                  and w0["kitDisabledBtn"] is False and w0["kitPriceText"] == "12,900원",
                  f"afterKit={wd0 and wd0['afterKit']} beforeShare={wd0 and wd0['beforeShare']} kit={w0['kitState']} coupangLast={w0['coupang'] and w0['coupang']['isLast']}")
            check("kit.cta_now", "크티 130780 버튼은 '지금 바로 받아보기' 즉시 구매 문구로 유지",
                  pw0.inner_text("[data-kit-link]").strip() == "지금 바로 받아보기 · 12,900원 ↗",
                  pw0.inner_text("[data-kit-link]").strip())
            ow = overflow_info(pw0)
            check("wadiz.desktop_no_overflow", "와디즈 카드 표시 상태 데스크톱 1280 가로 스크롤 0", ow["docScrollWidth"] <= 1280 and not ow["offenders"], f"scrollWidth={ow['docScrollWidth']}")
            pw0.evaluate("const el = document.querySelector('#wadiz-card'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 110);")
            pw0.wait_for_timeout(200)
            pw0.screenshot(path=os.path.join(PREVIEWS, "wadiz_card.png"))
            pw0.close()

            def wadiz_variant(enabled, url):
                block = "wadizComingSoon: {\n    enabled: %s,\n    badge: '1월 7일 오픈예정 · 알림신청',\n    title: '와디즈 테스트',\n    description: '테스트 설명',\n    openLabel: '1월 7일(목) 오전 10시 오픈 예정',\n    rewards: [{ name: '얼리버드', price: '19,900원', original: '24,900원', note: '테스트' }],\n    ctaLabel: '알림신청 하러 가기',\n    url: '%s'\n  }" % ("true" if enabled else "false", url)
                return re.sub(r"wadizComingSoon:\s*\{.*?\n  \}", block, original_config, flags=re.S)

            # enabled=false → 카드 없음
            pw1 = ctx_w.new_page()
            tracker.attach(pw1, "wadiz-off")
            pw1.route("**/config.js", lambda route: route.fulfill(status=200, content_type="application/javascript; charset=utf-8", body=wadiz_variant(False, WADIZ_URL)))
            pw1.goto(result_url, wait_until="networkidle")
            w1 = inspect_result(pw1)["wadiz"]
            check("wadiz.disabled", "wadizComingSoon.enabled:false이면 카드 없음", w1 is None, w1)
            pw1.close()

            # enabled=true + url 빈값 → 카드 없음
            pw2 = ctx_w.new_page()
            tracker.attach(pw2, "wadiz-empty-url")
            pw2.route("**/config.js", lambda route: route.fulfill(status=200, content_type="application/javascript; charset=utf-8", body=wadiz_variant(True, "")))
            pw2.goto(result_url, wait_until="networkidle")
            w2 = inspect_result(pw2)["wadiz"]
            check("wadiz.empty_url_hidden", "enabled:true지만 url이 비어 있으면 카드 없음", w2 is None, w2)
            pw2.close()

            # enabled=true + https url → 해당 url로 렌더링
            pw3 = ctx_w.new_page()
            tracker.attach(pw3, "wadiz-active")
            pw3.route("**/config.js", lambda route: route.fulfill(status=200, content_type="application/javascript; charset=utf-8", body=wadiz_variant(True, "https://www.wadiz.io/web/wcomingsoon/rwd/999999")))
            pw3.goto(result_url, wait_until="networkidle")
            w3 = inspect_result(pw3)["wadiz"]
            check("wadiz.active_render", "wadizComingSoon.enabled:true + https url → 테스트 제목·리워드·URL로 카드 렌더링",
                  bool(w3) and w3["state"] == "active" and w3["title"] == "와디즈 테스트" and w3["rewardCount"] == 1
                  and w3["ctaHref"] == "https://www.wadiz.io/web/wcomingsoon/rwd/999999" and w3["ctaTarget"] == "_blank"
                  and "noopener" in w3["ctaRel"] and "noreferrer" in w3["ctaRel"], w3)
            pw3.close()
            ctx_w.close()

            # D-3: 실제 config.js → 5개 유형 모두 크티 키트 구매 버튼 활성 + 12,900원
            default_kit_states = {}
            for type_id, answers in ARCHETYPES.items():
                page.goto(base_url + f"?r={type_id}&a={'-'.join(answers)}", wait_until="networkidle")
                inf = inspect_result(page)
                default_kit_states[type_id] = {"state": inf["kitState"], "href": inf["kitActiveHref"], "target": inf["kitActiveTarget"], "price": inf["kitPriceText"], "pendingBtn": inf["kitDisabledBtn"]}
            check("kit.live_active5", "실제 config.js: 5개 유형 모두 크티 키트 구매 버튼 활성(https://ctee.kr/item/store/130780 · 새 탭 · 12,900원)",
                  all(v["state"] == "active" and v["href"] == "https://ctee.kr/item/store/130780" and v["target"] == "_blank" and v["price"] == "12,900원" and not v["pendingBtn"] for v in default_kit_states.values()),
                  default_kit_states)
            metrics["default_kit_states"] = default_kit_states

            # 모바일 390에서도 쿠팡 배너(활성 시) 가로 넘침 없음
            ctx_cm = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
            ctx_cm.add_init_script(NO_SMOOTH_SCROLL)
            pcm = ctx_cm.new_page()
            tracker.attach(pcm, "coupang-mobile")
            pcm.route("**/config.js", lambda route: route.fulfill(status=200, content_type="application/javascript; charset=utf-8", body=coupang_variant(True, "https://link.coupang.com/a/test123")))
            pcm.goto(result_url, wait_until="networkidle")
            ovcm = overflow_info(pcm)
            cm = inspect_result(pcm)["coupang"]
            check("coupang.mobile390", "모바일 390에서 쿠팡 배너 표시 시 가로 스크롤 0 · 안내 문구 표시",
                  bool(cm) and cm["disclosure"] == COUPANG_DISCLOSURE and ovcm["docScrollWidth"] <= 390 and not ovcm["offenders"],
                  f"scrollWidth={ovcm['docScrollWidth']} offenders={ovcm['offenders'][:2]}")
            pcm.evaluate("const el = document.querySelector('#coupang-banner'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 90);")
            pcm.wait_for_timeout(200)
            pcm.screenshot(path=os.path.join(PREVIEWS, "coupang_banner_mobile.png"))
            pcm.close()
            ctx_cm.close()

            ctx_d.close()

            # ================================================================
            # E. 모바일 390px (iPhone 크기) — 가로 스크롤 0 · 터치 타깃 · 풀 플로우
            # ================================================================
            ctx_m = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
            ctx_m.add_init_script(NO_SMOOTH_SCROLL)
            pm = ctx_m.new_page()
            tracker.attach(pm, "mobile")
            pm.goto(base_url, wait_until="networkidle")

            ovm = overflow_info(pm)
            metrics["mobile_landing_overflow"] = ovm
            check("layout.mobile390_landing", "모바일 390 랜딩 가로 스크롤 0", ovm["docScrollWidth"] <= 390 and ovm["bodyScrollWidth"] <= 390 and not ovm["offenders"] and ovm["innerWidth"] == 390, f"scrollWidth={ovm['docScrollWidth']}/{ovm['innerWidth']} offenders={ovm['offenders'][:2]}")
            cta_box = pm.evaluate("""() => { const b = document.querySelector('.hero-actions .btn-primary').getBoundingClientRect(); return {w: Math.round(b.width), h: Math.round(b.height), full: Math.round(b.width) >= 300}; }""")
            check("mobile.cta_fullwidth", "모바일 히어로 CTA가 화면 폭에 맞게 꽉 차게 표시", cta_box["full"] and cta_box["h"] >= 48, cta_box)
            mob_mid = pm.evaluate("""() => {
                const m = document.querySelector('#coupang-mid-card');
                const b = document.querySelector('#coupang-banner-landing');
                if (!m || !b) return null;
                const mr = m.getBoundingClientRect(), br = b.getBoundingClientRect();
                return {mw: Math.round(mr.width), mh: Math.round(mr.height), mVis: m.offsetParent !== null, href: m.getAttribute('href'),
                        bw: Math.round(br.width), bh: Math.round(br.height), bVis: b.offsetParent !== null};
            }""")
            check("coupang.mobile_mid_landing", "모바일 390 랜딩에서도 중간 팁 카드·하단 배너가 첫 로드부터 노출(폭 390 이내)",
                  bool(mob_mid) and mob_mid["mVis"] and mob_mid["bVis"] and mob_mid["mw"] <= 390 and mob_mid["bw"] <= 390
                  and mob_mid["mh"] > 60 and mob_mid["bh"] > 60 and mob_mid["href"] == "https://link.coupang.com/a/jB6ogNBekS",
                  mob_mid)
            pm.screenshot(path=os.path.join(PREVIEWS, "landing_mobile.png"))

            # 모바일로 전체 진단 플로우 (digital_stationery)
            pm.click('.hero-actions [data-action="start"]')
            pm.wait_for_selector("#quiz:not([hidden])")
            m_ok = True
            m_detail = []
            for i, v in enumerate(ARCHETYPES["digital_stationery"]):
                ovq = overflow_info(pm)
                opt_h = pm.evaluate("Math.min(...Array.from(document.querySelectorAll('.option')).map(x => x.getBoundingClientRect().height))")
                if ovq["docScrollWidth"] > 390 or ovq["offenders"] or opt_h < 44:
                    m_ok = False
                    m_detail.append(f"Q{i+1}: sw={ovq['docScrollWidth']} optH={opt_h} off={ovq['offenders'][:1]}")
                pm.tap(f'.option[data-value="{v}"]')
                pm.tap("#quiz-next")
                if i < 5:
                    pm.wait_for_function(f"document.querySelector('#quiz-counter').textContent.replace(/\\s/g,'') === 'Q{i + 2}/6'")
            pm.wait_for_selector(".result-shell")
            check("layout.mobile390_quiz", "모바일 390 전 문항 가로 스크롤 0 · 옵션 터치 높이 44px 이상", m_ok and (pm.get_attribute(".result-shell", "data-result-type") == "digital_stationery"), m_detail or "6/6 ok")

            ovr = overflow_info(pm)
            metrics["mobile_result_overflow"] = ovr
            check("layout.mobile390_result", "모바일 390 결과 화면 가로 스크롤 0", ovr["docScrollWidth"] <= 390 and ovr["bodyScrollWidth"] <= 390 and not ovr["offenders"], f"scrollWidth={ovr['docScrollWidth']}/{ovr['innerWidth']} offenders={ovr['offenders'][:3]}")

            m_res = pm.evaluate(
                """() => {
                    const q = (s) => document.querySelector(s);
                    const r = q('.result-shell').getBoundingClientRect();
                    const kit = q('#kit-card').getBoundingClientRect();
                    const btns = Array.from(document.querySelectorAll('.share-actions .btn')).filter(b => !b.hidden && b.getBoundingClientRect().height > 0).map(b => Math.round(b.getBoundingClientRect().height));
                    const wide = Array.from(document.querySelectorAll('.result-shell *')).filter(el => { const b = el.getBoundingClientRect(); return b.width > 0 && b.right > 390.5; }).map(el => el.tagName + '.' + String(el.className).slice(0, 30));
                    return {shellLeft: Math.round(r.left), shellRight: Math.round(r.right), kitLeft: Math.round(kit.left), kitRight: Math.round(kit.right), shareBtnHeights: btns, wide: wide.slice(0, 5), weeks: document.querySelectorAll('.week-card').length};
                }"""
            )
            check("layout.mobile390_result_fit", "모바일 결과 카드·키트 카드가 390px 안에 들어옴 · 공유 버튼 48px 이상", m_res["wide"] == [] and m_res["kitLeft"] >= 0 and m_res["kitRight"] <= 390 and all(h >= 48 for h in m_res["shareBtnHeights"]) and m_res["weeks"] == 4, m_res)

            # 모바일 결과 스크린샷: 히어로 + 로드맵 + 키트 카드
            pm.evaluate("const el = document.querySelector('.result-shell'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 76);")
            pm.wait_for_timeout(200)
            pm.screenshot(path=os.path.join(PREVIEWS, "result_mobile.png"))
            pm.evaluate("const el = document.querySelector('.roadmap'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 84);")
            pm.wait_for_timeout(200)
            pm.screenshot(path=os.path.join(PREVIEWS, "roadmap_mobile.png"))
            pm.evaluate("const el = document.querySelector('#kit-card'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 110);")
            pm.wait_for_timeout(200)
            pm.screenshot(path=os.path.join(PREVIEWS, "kit_mobile.png"))

            # 모바일에서 와디즈 알림신청 카드도 390px 안에 맞게 표시되는지
            m_wadiz = pm.evaluate("""() => {
                const w = document.querySelector('#wadiz-card');
                if (!w) return null;
                const r = w.getBoundingClientRect();
                const cta = document.querySelector('#wadiz-cta').getBoundingClientRect();
                const wide = Array.from(w.querySelectorAll('*')).filter(el => { const b = el.getBoundingClientRect(); return b.width > 0 && (b.right > 390.5 || b.left < -0.5); }).map(el => el.tagName + '.' + String(el.className).slice(0, 30));
                return {left: Math.round(r.left), right: Math.round(r.right), w: Math.round(r.width), h: Math.round(r.height), ctaH: Math.round(cta.height), wide: wide.slice(0, 5)};
            }""")
            check("wadiz.mobile390", "모바일 390에서 와디즈 카드가 화면 안에 들어옴 · 알림신청 버튼 터치 높이 48px 이상",
                  bool(m_wadiz) and m_wadiz["left"] >= 0 and m_wadiz["right"] <= 390 and m_wadiz["w"] <= 390 and m_wadiz["h"] > 120 and m_wadiz["ctaH"] >= 48 and m_wadiz["wide"] == [],
                  m_wadiz)
            pm.evaluate("const el = document.querySelector('#wadiz-card'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 100);")
            pm.wait_for_timeout(200)
            pm.screenshot(path=os.path.join(PREVIEWS, "wadiz_card_mobile.png"))

            # 모바일에서 '다시 테스트하기'
            pm.evaluate("document.querySelector('#retake-btn').scrollIntoView({block:'center'});")
            pm.tap("#retake-btn")
            pm.wait_for_selector("#quiz:not([hidden])")
            rt_m = pm.evaluate("""() => ({counter: document.querySelector('#quiz-counter').textContent.replace(/\\s/g,''), selected: document.querySelectorAll('.option.is-selected').length})""")
            check("mobile.retake", "모바일 결과 '다시 테스트하기' → Q1 초기화", rt_m["counter"] == "Q1/6" and rt_m["selected"] == 0, rt_m)
            ctx_m.close()

            # ================================================================
            # F. OG 이미지 생성 + 존재 확인
            # ================================================================
            og_path = os.path.join(PREVIEWS, "og.png")
            make_og_image(browser, og_path)
            check("seo.og_image_file", "previews/og.png (1200×630) 실제 생성", os.path.exists(og_path) and os.path.getsize(og_path) > 10000, f"{os.path.getsize(og_path)} bytes")

            # 스크린샷 산출물 확인
            expected_shots = ["landing.png", "quiz.png", "result.png", "og.png", "landing_mobile.png", "result_mobile.png"]
            shots = {s: os.path.exists(os.path.join(PREVIEWS, s)) and os.path.getsize(os.path.join(PREVIEWS, s)) for s in expected_shots}
            check("previews.files", "대표 스크린샷 3장(landing·quiz·result)+모바일·OG 저장", all(shots.values()), shots)
            metrics["preview_files"] = shots

            # ================================================================
            # G. 콘솔 에러 0 · 외부 요청 0
            # ================================================================
            check("console.errors0", "전체 테스트 세션 콘솔 에러 0건", len(tracker.console_errors) == 0, tracker.console_errors[:5] or "0")
            check("console.pageerrors0", "전체 테스트 세션 페이지 에러(예외) 0건", len(tracker.page_errors) == 0, tracker.page_errors[:5] or "0")
            check("network.external0", "외부 서비스·LLM API 요청 0건 (100% 로컬 정적)", len(tracker.external_requests) == 0, tracker.external_requests[:5] or "0")
            check("network.failed0", "로컬 리소스 로드 실패 0건", len(tracker.failed_requests) == 0, tracker.failed_requests[:5] or "0")
            metrics["console_errors"] = tracker.console_errors
            metrics["page_errors"] = tracker.page_errors
            metrics["external_requests"] = tracker.external_requests

            browser.close()
    finally:
        srv.terminate()
        try:
            srv.wait(timeout=5)
        except Exception:
            srv.kill()

    passed = sum(1 for r in results if r["ok"])
    failed = [r for r in results if not r["ok"]]
    report = {
        "project": "projects/ai-income-finder",
        "started_at": started_at,
        "finished_at": datetime.now(KST).isoformat(timespec="seconds"),
        "base_url": base_url,
        "summary": {"total": len(results), "passed": passed, "failed": len(failed)},
        "checks": results,
        "metrics": metrics,
    }
    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    print("\n" + "=" * 60)
    print(f"결과: {passed}/{len(results)} 통과 · 실패 {len(failed)}건 · 리포트: {REPORT_PATH}")
    if failed:
        for r in failed:
            print(f"  FAIL {r['id']} :: {r['detail']}")
        sys.exit(1)


if __name__ == "__main__":
    main()
