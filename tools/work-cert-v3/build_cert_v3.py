"""자격증 탭 v3 빌드 — 순위를 근거 기반 티어 규칙으로 전환합니다.

하는 일
  1) ranking_evidence.json 검증 (build_evidence.py 와 같은 규칙)
  2) engine_v3.js 에 근거·설정·데이터를 채워 cert.html · index.html 의 자격증 엔진 블록을 교체
  3) 결과 화면 문구(배지·FAQ·안내·목표 안내 자리)와 CSS 를 맞춤
  4) 두 파일이 같은 내용인지 확인하고 치환 횟수를 출력

실행: cd work-cert-v3 && python3 build_cert_v3.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(os.path.dirname(HERE), "subsidy-finder")
sys.path.insert(0, HERE)

import build_evidence  # noqa: E402

HTML_FILES = ["cert.html", "index.html"]

EVIDENCE_PATH = os.path.join(SITE, "ranking_evidence.json")
ENGINE_TEMPLATE = os.path.join(HERE, "engine_v3.js")

ENGINE_START = "/* ===== cert-v3 엔진"
ENGINE_START_FALLBACK = "const QNET_2025 = "
ENGINE_END = "function bindCertView() {"

CSS_START = "  /* ===== cert-v3 CSS (자동 생성: work-cert-v3/build_cert_v3.py) ===== */"
CSS_END = "  /* ===== cert-v3 CSS 끝 ===== */"

CSS = CSS_START + """
  /* ===================== 순위 근거 표시 ===================== */
  .cert-evidence-line{display:flex;flex-wrap:wrap;align-items:center;gap:6px;margin-top:7px;font-size:12px;line-height:1.5;color:var(--sub)}
  .cert-ev-text{font-weight:600;color:var(--sub)}
  .cert-ev-chip{display:inline-flex;align-items:center;gap:4px;padding:2px 8px;border-radius:999px;
    font-size:11px;font-weight:800;line-height:1.6;border:1px solid transparent;flex:none}
  .cert-ev-chip.is-insufficient{background:#FFF4E5;color:#B45309;border-color:#FBE0B5}
  .cert-ev-chip.is-pending{background:#EEF2F7;color:#4E5968;border-color:#DCE1E8}
  .cert-ev-chip.is-legal{background:#EEF2FF;color:#3730A3;border-color:#C7D2FE}
  .cert-diff{margin-top:10px;padding:9px 11px;border-radius:10px;background:#F7F9FC;border:1px dashed var(--border,#E5E8EB)}
  .cert-diff-label{display:block;font-size:11px;font-weight:800;color:var(--sub-2);letter-spacing:.01em;margin-bottom:5px}
  .cert-diff-body{display:flex;flex-wrap:wrap;align-items:center;gap:5px 8px;font-size:12px;line-height:1.5}
  .cert-diff-k{font-size:11.5px;font-weight:800;color:var(--sub-2);flex:none}
  .cert-diff-v{font-weight:600;color:var(--ink)}
  .cert-diff-none{font-size:12px;font-weight:600;color:var(--sub)}
  .cert-goal-notice{margin-top:10px;padding:9px 11px;border-radius:10px;background:#EEF6FF;border:1px solid #D6E6FB;
    font-size:12.5px;font-weight:700;line-height:1.5;color:#1B64DA}
""" + CSS_END

# ---- 티어 규칙 설정: 단일 출처. 웹(JS)과 /method 페이지가 모두 이 값을 씁니다. ----
# 근거: MIN_SAMPLE 20건은 비율(30%·10%)이 한두 건 차이로 뒤집히지 않는 최소선,
#       TIER1/TIER2 비율은 공고 10건 중 3건/1건을 후보선으로 잡은 편집 기준 초기값입니다.
TIER_CONFIG = {
    "MIN_SAMPLE": 20,
    "TIER1_RATIO": 0.30,
    "TIER2_RATIO": 0.10,
    "FALLBACK_MODE": True,
}

BADGE_OLD = '<span class="pill pill-gray">추천 순서 · 합격률 참고</span>'
BADGE_NEW = '<span class="pill pill-gray">추천 순서 · 공고 근거 기반</span>'

NOTICE_OLD = ('<div><b>큐넷 국가기술자격 통계와 10초컷 편집 기준</b>을 바탕으로 정리한 추천 로드맵이에요. '
              '세부 응시자격은 Q-Net 등 공식 사이트를 확인해 주세요.</div>')
NOTICE_NEW = ('<div><b>채용공고 언급 비율과 법령 요건</b>으로 순위를 계산하고, 합격률은 난이도 참고로만 보여드려요. '
              '계산 방법은 <a href="/method" style="color:var(--primary);text-decoration:underline">순위 산정 방법</a>에서, '
              '세부 응시자격은 Q-Net 등 기관 안내에서 확인해 주세요.</div>')

LEAD_ROW = """        <div class="lead-row">
          <p class="lead" id="certSummaryLead">취업에 유리한 추천 순서대로 정리했어요</p>
        </div>"""

LEAD_ROW_NEW = """        <div class="lead-row">
          <p class="lead" id="certSummaryLead">취업에 유리한 추천 순서대로 정리했어요</p>
        </div>
        <p class="cert-goal-notice" id="certGoalNotice" hidden></p>"""

FAQ_OLD = """          순위는 <b>10초컷 편집 기준</b>으로 정했어요. 공개된 채용공고에서 해당 자격증을 우대·가산으로 적은 빈도, 전공 연관성, 취준생들이 먼저 취득하는 순서를 참고했지만 <b>공식 통계나 기업 인사담당자 설문에 근거한 순위는 아니에요.</b> 지원하는 회사·직무의 공고를 함께 보시고, <b>1순위 핵심</b>부터 잡은 뒤 <b>2순위 직무 스펙</b>과 <b>3순위 가산점</b>으로 넓혀 가는 걸 추천해요."""

FAQ_NEW = """          순위는 <b>채용공고 근거</b>로 계산해요. 공고에서 자격증을 필수·우대로 적은 비율(표본 20건 이상), 전공 연관성, 법령상 선임·배치 요건을 기준으로 1·2·3순위를 정하고, 카드 배지 아래에 근거를 한 줄로 적었어요. 표본이 아직 모자란 자격증은 순위를 올리지 않고 <b>근거 부족</b>·<b>근거 집계 중</b>으로 표시합니다. <b>공식 통계나 기업 인사담당자 설문에 근거한 순위는 아니에요.</b> 자세한 계산 방법은 <a href="/method" style="color:var(--primary);text-decoration:underline">순위 산정 방법</a>에서 확인해 주세요."""

STAT_OLD = '<b id="certStatPrio1">0</b> 1순위 핵심'
STAT_NEW = '<b id="certStatPrio1">0</b> 1순위권'

MODAL_OLD = "<h3>합격률 · 준비 팁</h3>"
MODAL_NEW = ('<h3>합격률(참고) · 준비 팁</h3>'
             '<p style="font-size:12px;color:var(--sub);margin-bottom:6px">합격률은 난이도를 가늠하는 참고값이며 추천 순위에는 쓰지 않아요.</p>')


def load_evidence():
    doc, entries, errors = build_evidence.load_and_validate(EVIDENCE_PATH)
    if errors:
        print("근거 데이터 검증 실패 %d건" % len(errors))
        for e in errors:
            print("  -", e)
        raise SystemExit(1)
    return doc, entries


def slug_map(cert_data):
    return {c["slug"]: name for name, c in cert_data["certs"].items()}


def engine_block():
    doc, entries = load_evidence()
    cert_data = build_evidence.load_cert_data()
    consts = cert_data["constants"]
    national = doc.get("nationalUsage") or {}
    slugs = {c["slug"] for c in cert_data["certs"].values()}
    for item in national.get("certs", []):
        if item.get("certId") not in slugs:
            raise SystemExit("nationalUsage 에 없는 certId: %r" % item.get("certId"))
    tpl = open(ENGINE_TEMPLATE, encoding="utf-8").read()
    return (tpl
            .replace("__RANKING_EVIDENCE__", json.dumps(entries, ensure_ascii=False, indent=0).replace("\n", " "))
            .replace("__NATIONAL_USAGE__", json.dumps(national, ensure_ascii=False, indent=0).replace("\n", " "))
            .replace("__CERT_SLUG_MAP__", json.dumps(slug_map(cert_data), ensure_ascii=False, indent=0).replace("\n", " "))
            .replace("__TIER_CONFIG__", json.dumps(TIER_CONFIG, ensure_ascii=False))
            .replace("__QNET__", json.dumps(cert_data["qnet_2025"], ensure_ascii=False, indent=0).replace("\n", " "))
            .replace("__QNET_TITLE__", json.dumps(cert_data["qnet_stats_title"], ensure_ascii=False))
            .replace("__MIN_SAMPLE__", str(consts["MIN_SAMPLE"]))
            .replace("__SHORT_WEEKS__", str(consts["SHORT_TERM_MAX_WEEKS"])))


def apply(text, block):
    counts = {}

    # 1) 엔진 블록 통째 교체 (v3 마커가 없던 첫 빌드는 QNET_2025 부터)
    if ENGINE_START in text:
        i = text.index(ENGINE_START)
    else:
        i = text.index(ENGINE_START_FALLBACK)
    j = text.index(ENGINE_END, i)
    if text[i:j].strip() != block.strip():
        text = text[:i] + block + "\n" + text[j:]
        counts["engine"] = 1

    # 2) CSS (마커 사이 교체)
    if CSS_START in text and CSS_END in text:
        i = text.index(CSS_START)
        j = text.index(CSS_END) + len(CSS_END)
        if text[i:j] != CSS:
            text = text[:i] + CSS + text[j:]
            counts["css"] = 1
    else:
        anchor = "  /* ===== cert-v2 CSS"
        if anchor not in text:
            raise SystemExit("CSS 삽입 위치를 찾지 못했습니다")
        text = text.replace(anchor, CSS + "\n" + anchor, 1)
        counts["css"] = 1

    # 3) 문구·구조
    swaps = [
        ("badge", BADGE_OLD, BADGE_NEW),
        ("notice", NOTICE_OLD, NOTICE_NEW),
        ("goalNotice", LEAD_ROW, LEAD_ROW_NEW),
        ("faq", FAQ_OLD, FAQ_NEW),
        ("stat", STAT_OLD, STAT_NEW),
        ("modal", MODAL_OLD, MODAL_NEW),
    ]
    for key, old, new in swaps:
        if new in text:
            continue
        if old not in text:
            raise SystemExit("치환 대상을 찾지 못했습니다: %s" % key)
        text = text.replace(old, new, 1)
        counts[key] = 1
    return text, counts


def main():
    block = engine_block()
    for name in HTML_FILES:
        path = os.path.join(SITE, name)
        src = open(path, encoding="utf-8").read()
        out, counts = apply(src, block)
        open(path, "w", encoding="utf-8").write(out)
        print(name, counts)

    # 두 파일의 엔진 블록 동일성 확인
    blocks = []
    for name in HTML_FILES:
        s = open(os.path.join(SITE, name), encoding="utf-8").read()
        i = s.index(ENGINE_START)
        j = s.index(ENGINE_END, i)
        blocks.append(s[i:j])
    if blocks[0] != blocks[1]:
        raise SystemExit("cert.html / index.html 엔진 블록이 다릅니다")
    print("엔진 블록 %d자 · 두 파일 동일" % len(blocks[0]))


if __name__ == "__main__":
    main()
