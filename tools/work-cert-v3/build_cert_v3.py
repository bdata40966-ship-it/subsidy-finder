"""자격증 탭 v3 빌드 — 추천 단계(핵심 추천·직무 스펙 추천·가산점·참고)와 근거 표시를 반영합니다.

하는 일
  1) ranking_evidence.json 검증 (build_evidence.py 와 같은 규칙)
  2) engine_v3.js 에 근거·설정·데이터를 채워 cert.html · index.html 의 자격증 엔진 블록을 교체
  3) 결과 화면 문구(배지·FAQ·안내·목표 안내 자리)와 CSS 를 맞춤
  4) 두 파일이 같은 내용인지 확인하고 치환 횟수를 출력

실행: cd work-cert-v3 && python3 build_cert_v3.py
"""
import json
import os
import re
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
  /* ===================== 추천 근거 표시 ===================== */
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

# ---- 문구 치환: 각 항목은 (키, [이전 문구들], 최종 문구). 최종 문구가 이미 있으면 건너뜁니다. ----
# 이전 문구를 여러 개 두는 이유: 저장소 파일이 어느 단계에서 멈춰 있어도 같은 결과로 수렴하게 하려는 것입니다.

BADGE_PREV = ['<span class="pill pill-gray">추천 순서 · 합격률 참고</span>',
              '<span class="pill pill-gray">추천 순서 · 공고 근거 기반</span>']
BADGE_NEW = '<span class="pill pill-gray">추천 순서 · 편집 기준</span>'

_NOTICE_ORIG = ('<div><b>큐넷 국가기술자격 통계와 10초컷 편집 기준</b>을 바탕으로 정리한 추천 로드맵이에요. '
                '세부 응시자격은 Q-Net 등 공식 사이트를 확인해 주세요.</div>')
_NOTICE_V3 = ('<div><b>채용공고 언급 비율과 법령 요건</b>으로 순위를 계산하고, 합격률은 난이도 참고로만 보여드려요. '
              '계산 방법은 <a href="/method" style="color:var(--primary);text-decoration:underline">순위 산정 방법</a>에서, '
              '세부 응시자격은 Q-Net 등 기관 안내에서 확인해 주세요.</div>')
NOTICE_NEW = ('<div><b>10초컷 편집 기준</b>으로 정리한 추천 순서예요. 법령상 선임·배치 요건이 확인된 자격증에는 ‘법령 요건’ 표시를 달았고, '
              '합격률은 난이도 참고로만 보여드려요. 기준은 '
              '<a href="/method" style="color:var(--primary);text-decoration:underline">자격증 추천 기준</a>에서, '
              '세부 응시자격은 Q-Net 등 기관 안내에서 확인해 주세요.</div>')

LEAD_ROW = """        <div class="lead-row">
          <p class="lead" id="certSummaryLead">취업에 유리한 추천 순서대로 정리했어요</p>
        </div>"""

LEAD_ROW_NEW = """        <div class="lead-row">
          <p class="lead" id="certSummaryLead">취업에 유리한 추천 순서대로 정리했어요</p>
        </div>
        <p class="cert-goal-notice" id="certGoalNotice" hidden></p>"""

_FAQ_ORIG = """          순위는 <b>10초컷 편집 기준</b>으로 정했어요. 공개된 채용공고에서 해당 자격증을 우대·가산으로 적은 빈도, 전공 연관성, 취준생들이 먼저 취득하는 순서를 참고했지만 <b>공식 통계나 기업 인사담당자 설문에 근거한 순위는 아니에요.</b> 지원하는 회사·직무의 공고를 함께 보시고, <b>1순위 핵심</b>부터 잡은 뒤 <b>2순위 직무 스펙</b>과 <b>3순위 가산점</b>으로 넓혀 가는 걸 추천해요."""

_FAQ_V3 = """          순위는 <b>채용공고 근거</b>로 계산해요. 공고에서 자격증을 필수·우대로 적은 비율(표본 20건 이상), 전공 연관성, 법령상 선임·배치 요건을 기준으로 1·2·3순위를 정하고, 카드 배지 아래에 근거를 한 줄로 적었어요. 표본이 아직 모자란 자격증은 순위를 올리지 않고 <b>근거 부족</b>·<b>근거 집계 중</b>으로 표시합니다. <b>공식 통계나 기업 인사담당자 설문에 근거한 순위는 아니에요.</b> 자세한 계산 방법은 <a href="/method" style="color:var(--primary);text-decoration:underline">순위 산정 방법</a>에서 확인해 주세요."""

FAQ_NEW = """          추천 단계는 <b>10초컷 편집 기준</b>이에요. 직무와의 연관성과 일반적인 취득 순서를 참고해 <b>핵심 추천</b>, <b>직무 스펙 추천</b>, <b>가산점·참고</b>로 나눴고, <b>채용공고 통계나 기업 설문으로 계산한 순위는 아니에요.</b> 법령상 선임·배치 요건이 확인된 자격증에는 카드에 <b>법령 요건</b> 표시와 조항을 적었어요. 합격률은 난이도를 가늠하는 참고값으로만 보여드리고 추천 단계에는 반영하지 않아요. 지원하는 회사·직무의 공고를 함께 보시고 <b>핵심 추천</b>부터 잡은 뒤 넓혀 가는 걸 권해요. 자세한 기준은 <a href="/method" style="color:var(--primary);text-decoration:underline">자격증 추천 기준</a>에서 확인해 주세요."""

STAT_PREV = ['<b id="certStatPrio1">0</b> 1순위 핵심', '<b id="certStatPrio1">0</b> 1순위권']
STAT_NEW = '<b id="certStatPrio1">0</b> 핵심 추천'

MODAL_PREV = ["<h3>합격률 · 준비 팁</h3>",
              '<h3>합격률(참고) · 준비 팁</h3><p style="font-size:12px;color:var(--sub);margin-bottom:6px">합격률은 난이도를 가늠하는 참고값이며 추천 순위에는 쓰지 않아요.</p>']
MODAL_NEW = ('<h3>합격률(참고) · 준비 팁</h3>'
             '<p style="font-size:12px;color:var(--sub);margin-bottom:6px">합격률은 난이도를 가늠하는 참고값이며 추천 단계에는 쓰지 않아요.</p>')

# 단순 문구 치환(이미 바뀌어 있으면 건너뜀): (키, 이전, 최종, 기대 횟수)
WORDING = [
    ("roadmapNote",
     "→ 추천 순위 순으로 정렬했어요. 순서는 편집 기준 제안이고,",
     "→ 추천 단계 순으로 정렬했어요. 순서는 10초컷 편집 기준 제안이고,", 1),
    ("chipsAria", 'aria-label="추천 순위 필터"', 'aria-label="추천 단계 필터"', 1),
    ("chip1", 'data-prio="1" aria-pressed="false">1순위 핵심</button>', 'data-prio="1" aria-pressed="false">핵심 추천</button>', 1),
    ("chip2", 'data-prio="2" aria-pressed="false">2순위 직무 스펙</button>', 'data-prio="2" aria-pressed="false">직무 스펙 추천</button>', 1),
    ("chip3", 'data-prio="3" aria-pressed="false">3순위 가산점·참고</button>', 'data-prio="3" aria-pressed="false">가산점·참고</button>', 1),
    ("faqQ", "<span>추천 순위(1·2·3순위)는 어떤 기준으로 정해지나요?</span>",
     "<span>추천 단계(핵심·직무 스펙·가산점)는 어떤 기준으로 정해지나요?</span>", 1),
    ("modalPrio", "const prioLabel = prio === 1 ? '1순위 핵심' : prio === 2 ? '2순위 직무 스펙' : '3순위 가산점·참고';",
     "const prioLabel = prio === 1 ? '핵심 추천' : prio === 2 ? '직무 스펙 추천' : '가산점·참고';", 1),
    ("noteQA", 'note: "제조업 QA/QC·생산관리에서 1순위로 보는 자격"',
     'note: "제조업 QA/QC·생산관리 직무와 관련이 깊은 자격"', 1),
]

# subsidy.html 안에 남아 있는 예전 자격증 화면(prio 직접 표시) 문구
SUBSIDY_FILE = "subsidy.html"
SUBSIDY_WORDING = [
    ("s_stat", '<b id="certStatPrio1">0</b> 1순위 핵심</span>', '<b id="certStatPrio1">0</b> 핵심 추천</span>', 1),
    ("s_chipsAria", 'aria-label="추천 순위 필터"', 'aria-label="추천 단계 필터"', 1),
    ("s_chip1", 'data-prio="1" aria-pressed="false">1순위 핵심</button>', 'data-prio="1" aria-pressed="false">핵심 추천</button>', 1),
    ("s_chip2", 'data-prio="2" aria-pressed="false">2순위 직무 스펙</button>', 'data-prio="2" aria-pressed="false">직무 스펙 추천</button>', 1),
    ("s_chip3", 'data-prio="3" aria-pressed="false">3순위 가산점·참고</button>', 'data-prio="3" aria-pressed="false">가산점·참고</button>', 1),
    ("s_faqQ", "<span>추천 순위(1·2·3순위)는 어떤 기준으로 정해지나요?</span>",
     "<span>추천 단계(핵심·직무 스펙·가산점)는 어떤 기준으로 정해지나요?</span>", 1),
    ("s_faqA",
     "전공별 실제 채용공고 우대 빈도, 전공 연관성, 그리고 취준생들이 가장 많이 먼저 취득하는 흐름을 바탕으로 정리했어요. <b>1순위 핵심</b>부터 먼저 잡고, <b>2순위 직무 스펙</b>과 <b>3순위 가산점</b>으로 넓혀 가는 걸 추천해요.",
     "10초컷 편집 기준으로 직무와의 연관성과 일반적인 취득 순서를 참고해 정리했어요. 채용공고 통계로 계산한 순위는 아니에요. <b>핵심 추천</b>부터 먼저 잡고, <b>직무 스펙 추천</b>과 <b>가산점·참고</b>로 넓혀 가는 걸 권해요.", 1),
    ("s_prioLabel1", "const prioLabel = prio === 1 ? '1순위 핵심' : prio === 2 ? '2순위 직무 스펙' : '3순위 가산점·참고';",
     "const prioLabel = prio === 1 ? '핵심 추천' : prio === 2 ? '직무 스펙 추천' : '가산점·참고';", 1),
    ("s_prioLabel2", "const prioLabel = item.prio === 1 ? '1순위 핵심' : item.prio === 2 ? '2순위 직무 스펙' : '3순위 가산점·참고';",
     "const prioLabel = item.prio === 1 ? '핵심 추천' : item.prio === 2 ? '직무 스펙 추천' : '가산점·참고';", 1),
    ("s_empty", "목표나 순위 필터를 전체로 넓혀 보세요!", "목표나 추천 단계 필터를 전체로 넓혀 보세요!", 1),
    ("s_noteQA", "note: '제조업 QA/QC·생산관리 1순위 핵심 자격'", "note: '제조업 QA/QC·생산관리 직무와 관련이 깊은 자격'", 1),
]


# 예전 '왜 N순위' 편집 문장(화면에서 쓰지 않고, 근거 없는 빈도 표현이 섞여 있음)을 데이터에서 제거합니다.
RANK_REASON_RE = re.compile(r'(note: "(?:[^"\\]|\\.)*"),\n\s+rankReason: "(?:[^"\\]|\\.)*"\n')


def strip_rank_reason(text, counts):
    text, n = RANK_REASON_RE.subn(r"\1\n", text)
    if n:
        counts["rankReasonRemoved"] = n
    if re.search(r'^\s+rankReason: "', text, re.M):
        raise SystemExit("rankReason 데이터가 남아 있습니다(형식이 다른 항목)")
    return text


def apply_wording(text, rules, counts):
    for key, old, new, expect in rules:
        n = text.count(old)
        if n == 0:
            if new not in text:
                raise SystemExit("치환 대상을 찾지 못했습니다: %s" % key)
            continue
        if n != expect:
            raise SystemExit("치환 횟수가 다릅니다: %s (기대 %d, 실제 %d)" % (key, expect, n))
        text = text.replace(old, new)
        counts[key] = n
    return text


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
        ("badge", BADGE_PREV, BADGE_NEW),
        ("notice", [_NOTICE_ORIG, _NOTICE_V3], NOTICE_NEW),
        ("goalNotice", [LEAD_ROW], LEAD_ROW_NEW),
        ("faq", [_FAQ_ORIG, _FAQ_V3], FAQ_NEW),
        ("stat", STAT_PREV, STAT_NEW),
        ("modal", MODAL_PREV, MODAL_NEW),
    ]
    for key, olds, new in swaps:
        if new in text:
            continue
        for old in olds:
            if old in text:
                text = text.replace(old, new, 1)
                counts[key] = 1
                break
        else:
            raise SystemExit("치환 대상을 찾지 못했습니다: %s" % key)

    # 4) 단순 문구
    text = apply_wording(text, WORDING, counts)

    # 5) 쓰지 않는 rankReason 데이터 제거
    text = strip_rank_reason(text, counts)
    return text, counts


def main():
    block = engine_block()
    for name in HTML_FILES:
        path = os.path.join(SITE, name)
        src = open(path, encoding="utf-8").read()
        out, counts = apply(src, block)
        open(path, "w", encoding="utf-8").write(out)
        print(name, counts)

    # subsidy.html 의 예전 자격증 화면 문구
    sp = os.path.join(SITE, SUBSIDY_FILE)
    ssrc = open(sp, encoding="utf-8").read()
    sc = {}
    sout = apply_wording(ssrc, SUBSIDY_WORDING, sc)
    open(sp, "w", encoding="utf-8").write(sout)
    print(SUBSIDY_FILE, sc)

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
