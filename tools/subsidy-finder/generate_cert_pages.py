"""cert_data.json 으로 직무별·자격증별 정적 페이지(/cert/*.html)를 만듭니다. (v2)

- /cert/{major_id}.html : 직무별 추천 자격증 페이지 (30개)
    H1 "{직무} 취업 자격증 추천 (2026)", 자격증 목록 표(구분·합격률·준비 기간·응시자격·응시료),
    추천 단계별 이유 해설(직무당 800자 이상, major_copy_*.py 의 직접 작성 원고),
    학년·시기별 학습 경로, 출처 표기(SOURCE_NOTE 상수), /subsidy·/guide 내부 링크,
    고유 title/meta description/canonical/OG, FAQPage·BreadcrumbList·ItemList JSON-LD
- /cert/{cert_slug}.html : 자격증 상세 페이지
    응시자격·합격률(MIN_SAMPLE 충족 시만)·준비 기간·응시료·난이도·일정·추천 직무

생성 후 cert/ 안에서 데이터에 없는 이전 페이지(예: 묶음 카드 시절 슬러그)는 지웁니다.
"""
import html
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "work-cert-v2"))

import cert_rules as R  # noqa: E402

from major_copy_a import COPY_A  # noqa: E402
from major_copy_b import COPY_B  # noqa: E402
from major_copy_c import COPY_C  # noqa: E402
from major_copy_close import CLOSING  # noqa: E402

MAJOR_COPY = {}
MAJOR_COPY.update(COPY_A)
MAJOR_COPY.update(COPY_B)
MAJOR_COPY.update(COPY_C)

OUT_DIR = os.path.join(HERE, "cert")
# 애드센스 게시자 ID: tools/adsense/apply_adsense.py 와 같은 값(광고 코드를 재생성 후에도 유지하기 위함)
ADSENSE_PUB = "ca-pub-1273808382519924"
ADS_TAG = ('<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=%s" '
           'crossorigin="anonymous"></script>\n' % ADSENSE_PUB)
BASE_URL = "https://www.check10.kr"
TODAY = "2026-12-02"

# ---- 출처·업데이트 표기: 이 두 상수만 고치면 모든 정적 페이지에 반영됩니다 ----
SOURCE_NOTE = (
    "합격률과 응시자 수는 자격증마다 해당 통계의 출처가 달라서(한국산업인력공단 국가기술자격 통계, 주관기관이 공개한 통계, 민간자격정보서비스 자격취득현황 등) "
    "각 자격증 페이지의 합격률 항목에 출처를 적었습니다. "
    "응시자격·시험 일정·응시료는 각 주관기관(큐넷·KCA·KDATA·한국TOEIC위원회 등) 공식 안내를 2026년 12월에 확인해 정리했고, 항목별 확인일은 자격증 페이지에 적었습니다. "
    "공공데이터는 공공누리 제1유형(출처표시) 조건에 따라 출처를 밝혀 이용하며, 수치는 회차·지역·응시 인원에 따라 달라질 수 있으니 응시 전 주관기관 공지에서 다시 확인해 주세요."
)
UPDATED_LABEL = "최종 업데이트: 2026.12"

# 자격증 상세 페이지 추가 본문(시험 과목·관련 직무·비슷한 자격증과의 차이·준비 순서·응시 전 확인할 점)
# cert_body.json 에 slug 가 있는 종목만 붙습니다. 근거 확인이 끝나지 않은 종목은 이 파일에 넣지 않습니다.
_BODY_PATH = os.path.join(HERE, "cert_body.json")
CERT_BODY = {}
if os.path.exists(_BODY_PATH):
    with open(_BODY_PATH, encoding="utf-8") as _f:
        CERT_BODY = {k: v for k, v in json.load(_f).items() if not k.startswith("_")}

# 법령 요건·전국 채용공고 통계: /method 에 이미 공개된 근거(ranking_evidence.json)를 해당 자격증 페이지에도 보여 줍니다.
# legalNote·source·nationalUsage 의 공개된 필드만 씁니다(편집용 note 필드는 쓰지 않음).
_EVID_PATH = os.path.join(HERE, "ranking_evidence.json")
LEGAL_BY_CERT = {}      # slug -> [{"note":..., "source":...}]  (같은 출처 조항은 한 번만)
NATIONAL_META = {}
NATIONAL_BY_CERT = {}   # slug -> {"rank","count","share"}
if os.path.exists(_EVID_PATH):
    with open(_EVID_PATH, encoding="utf-8") as _f:
        _EVID = json.load(_f)
    for _e in _EVID.get("entries", []):
        if not _e.get("legalRequirement") or not _e.get("legalNote") or not _e.get("source"):
            continue
        _lst = LEGAL_BY_CERT.setdefault(_e["certId"], [])
        if _e["source"] not in [x["source"] for x in _lst]:
            _lst.append({"note": _e["legalNote"], "source": _e["source"]})
    _NU = _EVID.get("nationalUsage") or {}
    NATIONAL_META = {k: v for k, v in _NU.items() if k != "certs"}
    NATIONAL_BY_CERT = {x["certId"]: x for x in _NU.get("certs", [])}

DATA = R.DATA
MAJORS = DATA["majors"]
CERTS = DATA["certs"]
RECS = DATA["major_recs"]
QNET = DATA["qnet_2025"]
QNET_TITLE = DATA["qnet_stats_title"]


def stat_label(name):
    """합격률 통계의 출처 라벨. 통계가 없으면 None. 큐넷 연보 값이면 연보 제목, 그 밖에는 '2025 KCA 통계'처럼 태그."""
    r = R.rate_parts(name)
    if not r:
        return None
    return QNET_TITLE if not r["src"] else f"{r['tag']} 통계"


def cert_source_note(name, c):
    """자격증 페이지 하단 출처 문구: 이 자격증의 합격률 출처만 적는다(다른 기관 통계를 한국산업인력공단 통계로 적지 않음)."""
    r = R.rate_parts(name)
    if not r:
        stat = "이 자격증은 합격률 수치를 표기하지 않았습니다(사유는 합격률 항목 참고). "
        pd_note = ""
    elif not r["src"]:
        stat = "합격률과 응시자 수는 한국산업인력공단 국가기술자격 통계(2025년 시행 회차, 공공데이터포털)를 기준으로 했습니다. "
        pd_note = "공공데이터는 공공누리 제1유형(출처표시) 조건에 따라 출처를 밝혀 이용하며, "
    else:
        stat = f"합격률과 응시자 수는 {r['src']}를 기준으로 했습니다. "
        pd_note = ""
    return (stat
            + f"응시자격·시험 일정·응시료는 {c['issuer']} 등 주관기관 공식 안내를 2026년 12월에 확인해 정리했고, 항목별 확인일은 본문에 적었습니다. "
            + pd_note + ("수치는 회차·지역·응시 인원에 따라 달라질 수 있으니 응시 전 주관기관 공지에서 다시 확인해 주세요." if r
                         else "내용은 회차에 따라 달라질 수 있으니 응시 전 주관기관 공지에서 다시 확인해 주세요."))


def _rate_label(name):
    """카드·메타 설명에 쓰는 출처 표기(종목별 tag, 없으면 큐넷 통계연보)."""
    r = R.rate_parts(name)
    return (r or {}).get("tag") or "2025 큐넷"

MAJOR_BY_ID = {m["id"]: m for m in MAJORS}
CERT_MAJORS = {}
for mid, items in RECS.items():
    for it in items:
        CERT_MAJORS.setdefault(it["cert"], [])
        if mid not in CERT_MAJORS[it["cert"]]:
            CERT_MAJORS[it["cert"]].append(mid)

GUIDE_LINKS = {
    "semi": [("guide-engineer-eligibility", "기사 응시자격 총정리")],
    "semi_equip": [("guide-engineer-eligibility", "기사 응시자격 총정리")],
    "osat": [("guide-engineer-eligibility", "기사 응시자격 총정리")],
    "elec": [("guide-engineer-eligibility", "기사 응시자격 총정리")],
    "mech": [("guide-engineer-eligibility", "기사 응시자격 총정리")],
    "chem": [("guide-engineer-eligibility", "기사 응시자격 총정리")],
    "arch": [("guide-engineer-eligibility", "기사 응시자격 총정리")],
    "safety": [("guide-engineer-eligibility", "기사 응시자격 총정리")],
    "energy_nuclear": [("guide-engineer-eligibility", "기사 응시자격 총정리")],
    "qa_prod": [("guide-engineer-eligibility", "기사 응시자격 총정리")],
    "cs": [("guide-toeic-opic-toss", "토익·오픽·토스 비교")],
    "data_ai": [("guide-toeic-opic-toss", "토익·오픽·토스 비교")],
    "sec": [("guide-toeic-opic-toss", "토익·오픽·토스 비교")],
    "public": [("guide-toeic-opic-toss", "토익·오픽·토스 비교")],
    "biz": [("guide-toeic-opic-toss", "토익·오픽·토스 비교")],
    "fin": [("guide-toeic-opic-toss", "토익·오픽·토스 비교")],
    "trade": [("guide-toeic-opic-toss", "토익·오픽·토스 비교")],
    "mkt": [("guide-toeic-opic-toss", "토익·오픽·토스 비교")],
    "hotel": [("guide-toeic-opic-toss", "토익·오픽·토스 비교")],
    "design": [("guide-naeilbaeum-univ", "국민내일배움카드 조건")],
    "hr": [("guide-naeilbaeum-univ", "국민내일배움카드 조건")],
}
DEFAULT_GUIDES = [("guide", "핵심 가이드 전체"), ("guide-engineer-eligibility", "기사 응시자격 총정리")]

PRIO_LABEL = {1: "핵심 추천", 2: "직무 스펙 추천", 3: "보조 추천"}


def esc(s):
    return html.escape(str(s), quote=True)


def josa(word, with_final, without_final):
    """받침 유무에 따라 조사를 고릅니다(한글이 아닌 글자로 끝나면 '은(는)'처럼 둘 다 적습니다)."""
    ch = str(word).rstrip()[-1:]
    if "가" <= ch <= "힣":
        return with_final if (ord(ch) - 0xAC00) % 28 else without_final
    return f"{with_final}({without_final})"


CSS = """
  :root{--bg:#F4F6F9;--card:#fff;--ink:#191F28;--ink2:#333D4B;--sub:#5B6675;--muted:#636E7B;--line:#E5E8EB;--line2:#F2F4F6;--blue:#3182F6;--deep:#1B64DA;--bluebg:#E8F3FF;--r:20px;--shadow:0 2px 14px rgba(17,24,39,.05)}
  *{box-sizing:border-box}
  body{margin:0;min-height:100dvh;display:flex;flex-direction:column;background:var(--bg);color:var(--ink);font-family:-apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo","Pretendard","Noto Sans KR",sans-serif;-webkit-font-smoothing:antialiased;line-height:1.68}
  a{color:inherit;text-decoration:none}
  .topbar{position:sticky;top:0;z-index:40;background:rgba(255,255,255,.92);backdrop-filter:blur(12px);border-bottom:1px solid var(--line)}
  .topbar-in{max-width:760px;margin:0 auto;height:52px;padding:0 16px;display:flex;align-items:center;justify-content:space-between;gap:12px}
  .brand{display:flex;align-items:center;gap:9px;font-weight:800;font-size:17px;letter-spacing:-.02em}
  .brand-mark{width:28px;height:28px;flex:none;display:block}.brand-mark svg{width:100%;height:100%;display:block}
  .menu-btn{width:40px;height:40px;border:none;background:transparent;border-radius:12px;display:grid;place-items:center;color:var(--ink);cursor:pointer;padding:0}
  .menu-btn:hover{background:var(--line2)}
  .drawer-backdrop{position:fixed;inset:0;background:rgba(17,24,39,.42);z-index:90;opacity:0;transition:opacity .2s ease}
  .drawer-backdrop.show{opacity:1}
  .drawer{position:fixed;top:0;right:0;bottom:0;width:min(300px,84vw);background:#fff;z-index:91;padding:18px 16px 24px;box-shadow:-12px 0 36px rgba(15,23,42,.12);transform:translateX(100%);transition:transform .22s ease;display:flex;flex-direction:column}
  .drawer.show{transform:translateX(0)}
  .drawer-head{display:flex;align-items:center;justify-content:space-between;padding-bottom:14px;border-bottom:1px solid var(--line2);margin-bottom:12px}
  .drawer-title{font-size:15px;font-weight:800;color:var(--ink)}
  .drawer-close{width:34px;height:34px;border-radius:10px;border:none;background:var(--line2);color:var(--ink);font-size:16px;cursor:pointer}
  .drawer-list{display:flex;flex-direction:column;gap:8px}
  .drawer-item{display:flex;align-items:center;justify-content:space-between;padding:13px 14px;border-radius:14px;background:var(--line2);color:var(--ink);font-size:14.5px;font-weight:800}
  .drawer-item:hover{background:var(--bluebg);color:var(--deep)}
  .wrap{max-width:760px;width:100%;margin:0 auto;padding:20px 16px 32px;flex:1}
  .crumb{font-size:12.5px;color:var(--muted);margin-bottom:12px;display:flex;flex-wrap:wrap;gap:6px;align-items:center}
  .crumb a:hover{color:var(--blue)}
  .article{background:var(--card);border:1px solid var(--line);border-radius:var(--r);padding:24px 20px;box-shadow:var(--shadow);word-break:keep-all;overflow-wrap:break-word}
  .badge-row{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:12px}
  .tag{font-size:12px;font-weight:800;padding:4px 10px;border-radius:999px;background:var(--bluebg);color:var(--deep)}
  .tag.gray{background:var(--line2);color:var(--ink2)}
  .tag.warn{background:#FFF4E5;color:#B45309}
  h1{margin:0 0 10px;font-size:22px;line-height:1.38;letter-spacing:-.03em;font-weight:900;word-break:keep-all}
  .lead{margin:0 0 18px;font-size:15px;color:var(--ink2)}
  .meta{font-size:12.5px;color:var(--muted);padding-bottom:16px;border-bottom:1px solid var(--line2);margin-bottom:20px}
  .summary-box{background:#F8FAFC;border:1px solid #DBEAFE;border-radius:16px;padding:16px 18px;margin:0 0 22px}
  .summary-box-title{font-size:13px;font-weight:900;color:var(--deep);margin-bottom:8px}
  .summary-box dl{margin:0;display:grid;grid-template-columns:88px minmax(0,1fr);gap:6px 12px;font-size:14px}
  .summary-box dt{color:var(--sub);font-weight:700}
  .summary-box dd{margin:0;color:var(--ink);overflow-wrap:anywhere}
  h2{margin:28px 0 10px;font-size:18px;font-weight:800;letter-spacing:-.02em}
  h3{margin:18px 0 6px;font-size:15.5px;font-weight:800;color:var(--ink2)}
  p{margin:0 0 12px;font-size:14.5px;color:var(--ink2)}
  ul{margin:6px 0 14px;padding-left:20px;font-size:14.5px;color:var(--ink2)}
  li{margin-bottom:6px}
  .callout{background:#F8FAFC;border:1px solid var(--line);border-left:4px solid var(--blue);border-radius:12px;padding:14px 16px;margin:16px 0;font-size:14px;color:var(--ink2)}
  .callout b{color:var(--deep)}
  .callout.warn{border-left-color:#F59E0B;background:#FFFBF2}
  .table-wrap{overflow-x:auto;margin:14px 0 18px;border:1px solid var(--line);border-radius:14px}
  table{width:100%;border-collapse:collapse;font-size:13.5px;min-width:560px;background:#fff}
  th{background:var(--line2);text-align:left;padding:10px 12px;font-weight:800;border-bottom:1px solid var(--line)}
  td{padding:10px 12px;border-bottom:1px solid var(--line2);color:var(--ink2);vertical-align:top}
  tr:last-child td{border-bottom:none}
  .row-note{display:block;font-size:12px;color:var(--sub);margin-top:2px}
  .table-hint{display:none;font-size:12px;color:var(--sub);margin:6px 0 -4px}
  @media (max-width:600px){.table-hint{display:block}}
  .cta-box{margin-top:26px;padding:18px;border-radius:16px;background:linear-gradient(135deg,#E8F3FF 0%,#F4F8FF 100%);border:1px solid #C9E0FF;display:flex;flex-direction:column;gap:10px}
  .cta-box strong{font-size:16px}
  .cta-box p{margin:0;font-size:13.5px;color:var(--sub)}
  .cta-btn{display:inline-flex;align-items:center;justify-content:center;gap:6px;padding:12px 16px;border-radius:12px;background:#1B64DA;color:#fff;font-size:14.5px;font-weight:800;width:fit-content}
  .cta-btn:hover{background:#1550B8}
  .rel-list{display:flex;flex-direction:column;gap:8px}
  .rel-link{display:flex;align-items:center;justify-content:space-between;gap:10px;padding:12px 14px;border-radius:14px;background:var(--line2);font-size:14px;font-weight:700}
  .rel-link:hover{background:var(--bluebg);color:var(--deep)}
  .rel-link small{font-weight:600;color:var(--sub);font-size:12.5px}
  .src-list{margin:0;padding-left:18px;font-size:13px;color:var(--sub)}
  .src-list a{color:var(--deep);text-decoration:underline;font-weight:600}
  .route{display:flex;flex-wrap:wrap;gap:8px;margin:10px 0 16px;padding:0;list-style:none}
  .route li{background:#F7F9FC;border:1px solid var(--line);border-radius:12px;padding:10px 12px;font-size:13.5px;font-weight:700;flex:1 1 160px}
  .route .wk{display:block;font-size:12px;font-weight:600;color:var(--sub);margin-top:2px}
  .source-note{margin-top:26px;padding-top:16px;border-top:1px solid var(--line2);font-size:12px;line-height:1.65;color:var(--sub)}
  .updated{font-size:12px;font-weight:700;color:var(--muted);margin-top:6px}
  .site-footer{margin:auto 2px 10px;padding-top:24px;text-align:center}
  .footer-links{display:flex;flex-wrap:wrap;justify-content:center;align-items:center;gap:6px 14px;margin-bottom:8px}
  .footer-link{font-size:12px;font-weight:700;color:var(--sub);padding:4px 6px}
  .footer-sep{font-size:11px;color:var(--muted)}
  .footnote{font-size:11.5px;color:var(--muted)}
  .sr-only{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}
"""

GA = """<!-- Google tag (gtag.js) -->
<script async src="https://www.googletagmanager.com/gtag/js?id=G-RMCE30HKHN"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){dataLayer.push(arguments);}
  gtag('js', new Date());
  gtag('config', 'G-RMCE30HKHN');
</script>"""


def head(title, desc, canonical, extra_ld, og_type="article", image="/og-cert.png"):
    ld = "\n".join(
        '<script type="application/ld+json">%s</script>' % json.dumps(x, ensure_ascii=False)
        for x in extra_ld
    )
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
{GA}
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{BASE_URL}{canonical}">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="10초컷">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{BASE_URL}{canonical}">
<meta property="og:image" content="{BASE_URL}{image}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{BASE_URL}{image}">
<link rel="icon" href="/favicon.ico" sizes="48x48" />
<link rel="icon" href="/favicon.svg" type="image/svg+xml" />
<link rel="apple-touch-icon" href="/apple-touch-icon.png" />
<link rel="preload" as="style" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css" integrity="sha384-GIdEBaqGN9mNkDkMkzMHW8EKUqtpPIe/sLj1X7DIrnc9uPtLROJgmuDlh+3rBw0j" crossorigin="anonymous" onload="this.onload=null;this.rel='stylesheet'"><noscript><link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css" integrity="sha384-GIdEBaqGN9mNkDkMkzMHW8EKUqtpPIe/sLj1X7DIrnc9uPtLROJgmuDlh+3rBw0j" crossorigin="anonymous"></noscript>
<style>{CSS}</style>
{ld}
{ADS_TAG}</head>"""


def topbar():
    return """<body>
<header class="topbar">
  <div class="topbar-in">
    <a class="brand" href="/">
      <span class="brand-mark" aria-hidden="true"><svg aria-hidden="true" focusable="false" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" ><defs><mask id="logo-cut" maskUnits="userSpaceOnUse" x="0" y="0" width="64" height="64"><rect width="64" height="64" fill="#fff"/><line x1="58.4" y1="7.1" x2="26.6" y2="57.9" stroke="#000" stroke-width="3.4"/></mask></defs><rect width="64" height="64" rx="15" fill="#3182F6"/><path d="M15.5 26 23.5 20V45.5" fill="none" stroke="#fff" stroke-width="6.2" stroke-linecap="round" stroke-linejoin="round"/><ellipse cx="42.5" cy="32.5" rx="9" ry="13" fill="none" stroke="#fff" stroke-width="6.2" mask="url(#logo-cut)"/></svg></span>
      <span>10초컷</span>
    </a>
    <button class="menu-btn" type="button" id="openMenu" aria-label="전체 메뉴 열기">
      <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><path d="M4 6h16M4 12h16M4 18h16"/></svg>
    </button>
  </div>
</header>"""


FOOTER = """<footer data-shared-footer class="site-footer">
    <nav class="footer-links" aria-label="사이트 정보">
      <a class="footer-link" href="/about">소개</a>
      <span class="footer-sep" aria-hidden="true">·</span>
      <a class="footer-link" href="/privacy">개인정보처리방침</a>
      <span class="footer-sep" aria-hidden="true">·</span>
      <a class="footer-link" href="/terms">이용약관</a>
      <span class="footer-sep" aria-hidden="true">·</span>
      <a class="footer-link" href="/contact">문의하기</a>
    </nav>
    <p class="footnote">10초컷 · 입력한 조건은 브라우저 안에서 처리돼요 (지원금 조회 땐 선택한 시·도만 서버 요청에 포함). 방문 통계(GA4)와 광고는 별도로 쓰일 수 있어요.</p>
  </footer>
<div class="drawer-backdrop" id="drawerBackdrop" hidden></div>
<aside class="drawer" id="drawer" aria-label="전체 메뉴" hidden>
  <div class="drawer-head"><span class="drawer-title">10초컷 메뉴</span><button class="drawer-close" type="button" id="closeMenu" aria-label="메뉴 닫기">✕</button></div>
  <nav class="drawer-list">
    <a class="drawer-item" href="/"><span>홈</span><span>›</span></a>
    <details class="drawer-group" data-group="money">
      <summary>받을 수 있는 돈</summary>
      <div class="drawer-group-body">
        <a class="drawer-item" href="/subsidy"><span>내 지원금 찾기</span><span>›</span></a>
        <a class="drawer-item" href="/unemployment"><span>실업급여 계산기</span><span>›</span></a>
        <a class="drawer-item" href="/severance"><span>퇴직금 계산기</span><span>›</span></a>
        <a class="drawer-item" href="/rent-tax"><span>월세 세액공제 계산기</span><span>›</span></a>
      </div>
    </details>
    <details class="drawer-group" open data-group="job">
      <summary>취업 준비</summary>
      <div class="drawer-group-body">
        <a class="drawer-item active" href="/cert"><span>직무별 자격증</span><span>›</span></a>
      </div>
    </details>
    <details class="drawer-group" data-group="board">
      <summary>게시판</summary>
      <div class="drawer-group-body">
        <a class="drawer-item" href="/guide"><span>핵심 가이드</span><span>›</span></a>
        <a class="drawer-item" href="/notice"><span>공지사항</span><span>›</span></a>
      </div>
    </details>
    <div class="drawer-sub">
      <a class="drawer-item" href="/about"><span>소개</span><span>›</span></a>
      <a class="drawer-item" href="/contact"><span>문의하기</span><span>›</span></a>
    </div>
  </nav>
</aside>
<script>
(function(){var o=document.getElementById('openMenu'),c=document.getElementById('closeMenu'),d=document.getElementById('drawer'),b=document.getElementById('drawerBackdrop');
function s(v){if(v){b.hidden=false;d.hidden=false;requestAnimationFrame(function(){b.classList.add('show');d.classList.add('show');});}else{b.classList.remove('show');d.classList.remove('show');setTimeout(function(){b.hidden=true;d.hidden=true;},220);}}
o.onclick=function(){s(true)};c.onclick=function(){s(false)};b.onclick=function(){s(false)};document.addEventListener('keydown',function(e){if(e.key==='Escape'&&!d.hidden)s(false)});})();
</script>
  <script src="/footer.js" defer></script>
</body>
</html>
"""


def breadcrumb_ld(name, url):
    return {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "홈", "item": BASE_URL + "/"},
            {"@type": "ListItem", "position": 2, "name": "직무별 자격증", "item": BASE_URL + "/cert"},
            {"@type": "ListItem", "position": 3, "name": name, "item": BASE_URL + url},
        ],
    }


def faq_ld(pairs):
    return {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
            for q, a in pairs
        ],
    }


def crumb_html(name, url):
    return f"""<nav class="crumb" aria-label="현재 위치">
      <a href="/">홈</a><span aria-hidden="true">›</span><a href="/cert">직무별 자격증</a><span aria-hidden="true">›</span><span>{esc(name)}</span>
    </nav>"""


def _unique_by_href(items):
    """같은 주소가 한 상자 안에 두 번 나오지 않게 첫 항목만 남깁니다."""
    seen, out = set(), []
    for href, label in items:
        if href not in seen:
            seen.add(href)
            out.append((href, label))
    return out


def related_block(items, title="관련 링크"):
    lis = "\n".join(
        f'      <a class="rel-link" href="{href}"><span>{esc(label)}</span><small>바로가기</small></a>'
        for href, label in _unique_by_href(items)
    )
    return f"""<div class="cta-box">
      <strong>{esc(title)}</strong>
      <p>같은 주제의 다른 페이지도 함께 확인해 보세요.</p>
      <div class="rel-list">
{lis}
      </div>
    </div>"""


def source_block(note=None):
    return f"""<div class="source-note">
      <b>자료 출처·이용 조건</b><br>{esc(note or SOURCE_NOTE)}
      <p class="updated">{esc(UPDATED_LABEL)} · 10초컷 편집팀</p>
    </div>"""


def internal_link_block(mid):
    """같은 직무·다른 직무·지원금·가이드로 가는 내부 링크 묶음."""
    guides = GUIDE_LINKS.get(mid, DEFAULT_GUIDES)
    links = [("", "지원금 10초 조회")] if False else []
    lis = [
        ("/subsidy", "내 지원금 10초 조회"),
        ("/guide", "핵심 가이드 전체"),
    ] + [(f"/{g}", label) for g, label in guides]
    body = "\n".join(
        f'      <a class="rel-link" href="{href}"><span>{esc(label)}</span><small>바로가기</small></a>'
        for href, label in _unique_by_href(lis)
    )
    return f"""<div class="cta-box">
      <strong>함께 보면 좋은 페이지</strong>
      <p>지원금과 가이드도 같은 기준으로 정리해 두었어요.</p>
      <div class="rel-list">
{body}
      </div>
    </div>"""


# 기사·산업기사·기능사(큐넷 응시자격 규정이 적용되는 종목). 그 밖의 민간·공인·전문자격은 종목 공식 안내를 따른다.
TECH_EDU = ("engineer", "engineer-no-major", "industrial", "craft")


# ---------------------------------------------------------------- 자격증 페이지
def cert_faq(name, c):
    q1 = f"{name} 응시자격은 어떻게 되나요?"
    if c.get("eduRule") == "craft":
        a1 = f"{c['eligibility']}. 접수 전에 큐넷 응시자격서류안내에서 다시 확인하세요."
    elif c.get("eduRule") in TECH_EDU:
        a1 = f"{c['eligibility'].rstrip().rstrip('.')}. 세부 기준(학점 이수·경력 인정 범위)은 주관기관 공지에서 확인해야 합니다."
    else:
        a1 = f"{c['eligibility']}. 접수 전에 {c.get('scheduleSite') or '주관기관'} 공식 안내에서 다시 확인하세요."
    r = R.rate_parts(name)
    if r:
        q2 = f"{name} 합격률은 어느 정도인가요?"
        if r.get("mode") == "single":
            rate, applicants, shown = r["single"]
            body = (f"합격률 {rate}%(응시 {applicants:,}명)" if shown
                    else f"응시 {applicants:,}명으로 표본이 적어 수치를 표시하지 않음")
            a2 = (f"{r['tag']} 기준 단일 시험 " + body + f"이고 합격(취득)자는 {r['final']:,}명입니다. "
                  + f"출처는 {r['src'] or QNET_TITLE}입니다. "
                  + f"응시자 수가 {R.MIN_SAMPLE}명 미만이면 통계 참고가 어려워 수치를 숨깁니다.")
        else:
            parts = []
            for label, key in (("필기", "p"), ("실기", "s")):
                rate, applicants, shown = r[key]
                if shown:
                    parts.append(f"{label} {rate}%(응시 {applicants:,}명)")
                else:
                    parts.append(f"{label}은 응시 {applicants:,}명으로 표본이 적어 수치를 표시하지 않음")
            a2 = (f"{r['tag']} 기준 " + ", ".join(parts)
                  + f"이고 최종 취득자는 {r['final']:,}명입니다. 출처는 {r['src'] or QNET_TITLE}입니다. "
                  + f"응시자 수가 {R.MIN_SAMPLE}명 미만인 구분은 통계 참고가 어려워 수치를 숨깁니다.")
    else:
        q2 = f"{name} 합격률은 공개되나요?"
        a2 = (f"{c['examNote']}." if c.get("examNote")
              else f"{c['issuer']}가 합격률을 공식 통계로 공개하지 않아 수치를 표기하지 않습니다. 회차별 공지에서 확인해 주세요.")
    q3 = f"{name} 시험 일정과 응시료는 어디서 확인하나요?"
    fee = R.fee_detail(c)
    a3 = (f"시행 일정은 '{c['schedule']}'이고, " + (f"응시료는 {fee}입니다. " if fee else "응시료는 확인하지 못해 표기하지 않았습니다. ")
          + f"정확한 접수 기간과 시험일은 {c['issuer']} 공식 일정에서 확인해야 합니다.")
    faqs = [(q1, a1), (q2, a2), (q3, a3)]
    slug = c["slug"]
    legal = LEGAL_BY_CERT.get(slug)
    if legal:
        faqs.append((
            f"{name}{josa(name, '은', '는')} 법령에서 요구하는 자리가 있나요?",
            "법령이 특정 자격자를 두도록 정한 자리 중 이 자격증이 포함된 것을 조항까지 확인했습니다: "
            + " / ".join(x["note"] for x in legal)
            + ". 다만 자격증만으로 해당 자리에 바로 배치되는 것은 아니고, 사업장 규모·업종과 실무경력 같은 별도 요건이 붙을 수 있어 "
            "최신 조문은 국가법령정보센터에서 확인해야 합니다.",
        ))
    nat = NATIONAL_BY_CERT.get(slug)
    if nat and NATIONAL_META:
        faqs.append((
            f"{name}{josa(name, '을', '를')} 적은 채용공고는 얼마나 되나요?",
            f"고용노동부·한국산업인력공단이 {NATIONAL_META['publishedAt']} 발표한 「채용시장에서의 국가기술자격 활용도」에서 "
            f"{NATIONAL_META['period']}년 고용24 공고 기준 {nat['count']:,}건(자격을 요건·우대로 적은 공고 중 {nat['share'] * 100:.1f}%)으로 "
            f"발표 자료 TOP20 중 {nat['rank']}위였습니다. 전국·전 업종 합계이고 해당 연도 공고 기준이라 지금 지원하려는 직무의 요구와는 다를 수 있습니다.",
        ))
    return faqs


def rate_table_html(name):
    r = R.rate_parts(name)
    if not r:
        note = DATA["certs"][name].get("examNote")
        if note:
            return f"""<p>{esc(note)}.</p>
      <div class="callout">이 종목은 합격률 개념이 적용되지 않는 방식으로 운영됩니다.</div>"""
        return f"""<p>이 종목은 {esc(DATA['certs'][name]['issuer'])}가 합격률을 공식 통계로 공개하지 않아 수치를 표기하지 않습니다.</p>
      <div class="callout warn"><b>공식 통계 미확인.</b> 합격률을 임의로 추정해 넣지 않았습니다. 응시 전 주관기관의 회차별 결과 공지를 확인해 주세요.</div>"""

    rows = []
    if r.get("mode") == "single":
        rate, applicants, shown = r["single"]
        body = f"<b>{rate}%</b>" if shown else f"<b>{R.SAMPLE_HIDDEN_TEXT}</b>"
        warn = "" if shown else (
            f"\n      <div class=\"callout warn\"><b>표본이 적습니다.</b> 응시자 수가 {R.MIN_SAMPLE}명 미만이라 "
            "합격률 수치를 표시하지 않습니다. 응시 인원이 적으면 한두 명 차이로 합격률이 크게 흔들리기 때문입니다.</div>")
        _lead = (DATA["certs"][name].get("stats") or {}).get("leadNote") or "단일 시험으로 합격이 결정되는 종목이라 필기·실기 구분이 없습니다."
        return f"""<p><b>{esc(r['tag'])} 기준</b>입니다. {esc(_lead)} 회차별 난이도 차이가 있어 절대적인 수치로 보기는 어렵습니다.</p>
      <div class="table-wrap"><table>
        <caption class="sr-only">{esc(name)} 합격률</caption>
        <thead><tr><th scope="col">구분</th><th scope="col">응시자 수</th><th scope="col">합격률</th></tr></thead>
        <tbody>
          <tr><td>단일 시험</td><td>{applicants:,}명</td><td>{body}</td></tr>
          <tr><td>합격(취득)</td><td colspan="2"><b>{r['final']:,}명</b></td></tr>
        </tbody>
      </table></div>
      <p class="src-list">출처: {esc(r['src'] or r['tag'])} · {esc(DATA['certs'][name]['issuer'])}</p>{warn}"""

    for label, key in (("필기", "p"), ("실기", "s")):
        rate, applicants, shown = r[key]
        if shown:
            rows.append(f"<tr><td>{label}</td><td>{applicants:,}명</td><td><b>{rate}%</b></td></tr>")
        else:
            rows.append(f"<tr><td>{label}</td><td>{applicants:,}명</td><td><b>{R.SAMPLE_HIDDEN_TEXT}</b></td></tr>")
    rows.append(f"<tr><td>2025년 최종 취득</td><td colspan=\"2\"><b>{r['final']:,}명</b></td></tr>")
    hidden = [label for label, key in (("필기", "p"), ("실기", "s")) if not r[key][2]]
    warn = ""
    if hidden:
        warn = (f"""
      <div class="callout warn"><b>표본이 적은 구분이 있습니다.</b> {'·'.join(hidden)} 응시자 수가 {R.MIN_SAMPLE}명 미만이라
      합격률 수치를 표시하지 않습니다. 응시 인원이 적으면 한두 명 차이로 합격률이 크게 흔들리기 때문입니다.</div>""")
    return f"""<p><b>{esc(stat_label(name))} 기준</b>입니다. 합격률은 회차와 응시 인원에 따라 달라지므로 절대적인 수치로 보기는 어렵습니다.</p>
      <div class="table-wrap"><table>
        <caption class="sr-only">{esc(name)} 합격률</caption>
        <thead><tr><th scope="col">구분</th><th scope="col">응시자 수</th><th scope="col">합격률</th></tr></thead>
        <tbody>
          {''.join(rows)}
        </tbody>
      </table></div>
      <p class="src-list">출처: {esc(r['src'] or QNET_TITLE)} ({esc(r['tag'])})</p>{warn}"""


def body_block(c):
    """cert_body.json 의 추가 본문. 소제목별 문단 + 출처 링크(확인일 TODAY)."""
    b = CERT_BODY.get(c["slug"])
    if not b:
        return ""
    parts = []
    for sec in b["sections"]:
        h, t = sec[0], sec[1]
        block = f"<h2>{esc(h)}</h2>\n    <p>{esc(t)}</p>"
        if len(sec) > 2 and sec[2]:  # 선택: 원문 항목 목록(번호 목록)
            lis = "\n".join(f"      <li>{esc(x)}</li>" for x in sec[2])
            block += f"\n    <ol>\n{lis}\n    </ol>"
        parts.append(block)
    links = " · ".join(
        f'<a href="{esc(u)}" target="_blank" rel="noopener noreferrer">{esc(label)}</a>' for label, u in b["sources"]
    )
    parts.append(f'<div class="callout"><b>본문 출처(확인일 {b.get("asOf", TODAY)}):</b> {links}</div>')
    return "\n\n    " + "\n    ".join(parts)


def evidence_block(name, c):
    """법령 요건(조항·출처·확인 시점)과 전국 채용공고 통계. 해당 자료가 있는 종목에만 붙습니다."""
    slug = c["slug"]
    out = []
    legal = LEGAL_BY_CERT.get(slug)
    if legal:
        items = "\n".join(
            f'      <li>{esc(x["note"])}<span class="row-note">출처: {esc(x["source"])}</span></li>' for x in legal
        )
        out.append(f"""<h2>법령에서 이 자격증을 요구하는 곳</h2>
    <p>법령이 특정 자격을 가진 사람을 두도록 정한 자리 가운데 이 자격증이 포함된 것을, 조항까지 확인한 것만 적었습니다.</p>
    <ul>
{items}
    </ul>
    <div class="callout warn"><b>자격증만으로 바로 배치되는 것은 아닙니다.</b> 사업장 규모·업종, 자격 취득 후 실무경력 같은 별도 요건에 따라 적용이 달라질 수 있어요. 최신 조문은 <a href="https://www.law.go.kr" target="_blank" rel="noopener noreferrer">국가법령정보센터</a>에서 확인해 주세요. 이 표시를 붙이는 기준은 <a href="/method">추천 기준</a>에 정리해 두었습니다.</div>""")
    nat = NATIONAL_BY_CERT.get(slug)
    if nat and NATIONAL_META:
        m = NATIONAL_META
        out.append(f"""<h2>전국 채용공고에서의 비중(참고)</h2>
    <p>고용노동부·한국산업인력공단이 {esc(m['publishedAt'])} 발표한 「채용시장에서의 국가기술자격 활용도」에 따르면, {esc(m['period'])}년 고용24 전체 채용공고 {m['populationPostings']:,}건 가운데 국가기술자격을 채용요건·우대로 적은 공고는 {m['certifiedPostings']:,}건입니다. 이 자격증이 적힌 공고는 <b>{nat['count']:,}건</b>(그 {m['certifiedPostings']:,}건 중 {nat['share'] * 100:.1f}%)으로, 발표 자료 TOP20 안에서 {nat['rank']}위입니다.</p>
    <div class="callout">전국·전 업종 합계라서 지원하려는 직무에서 이 자격증이 얼마나 필요한지와는 다를 수 있습니다. 지원할 회사의 공고를 함께 확인하세요. 출처: <a href="{esc(m['url'])}" target="_blank" rel="noopener noreferrer">고용노동부·한국산업인력공단 보도자료</a>({esc(m['publishedAt'])})</div>""")
    if not out:
        return ""
    return "\n\n    " + "\n\n    ".join(out)


def cert_page(name, c):
    url = f"/cert/{c['slug']}"
    major_ids = CERT_MAJORS.get(name, [])
    major_names = [MAJOR_BY_ID[m]["name"] for m in major_ids if m in MAJOR_BY_ID]
    title = f"{name} 응시자격·합격률·응시료·시험일정 총정리 (2026) | 10초컷"
    desc = (f"{name}({c.get('grade', '')}) 응시자격과 "
            + (f"{_rate_label(name)} 공식 합격률" if QNET.get(name) else "시험 정보")
            + f", 예상 준비 기간({c['prep']}, 편집 기준), 응시료, 시험 일정과 접수처, 이 자격증이 유리한 직무를 "
            + (f"주관기관 공식 안내와 {stat_label(name)} 기준으로 정리했습니다." if stat_label(name) else "주관기관 공식 안내 기준으로 정리했습니다."))

    rate_html = rate_table_html(name)

    if major_names:
        majors_html = "\n".join(
            f'        <a class="rel-link" href="/cert/{mid}"><span>{esc(MAJOR_BY_ID[mid]["name"])}</span><small>자격증 추천 보기</small></a>'
            for mid in major_ids if mid in MAJOR_BY_ID
        )
        majors_section = f"""<h2>이 자격증이 유리한 직무</h2>
      <p>아래 직무의 추천 목록에 이 자격증이 들어 있습니다. 직무별 추천 목록에서 함께 준비하면 좋은 자격증을 확인해 보세요.</p>
      <div class="rel-list">
{majors_html}
      </div>"""
    else:
        majors_section = ""

    sibling = []
    for mid in major_ids:
        for it in RECS.get(mid, []):
            if it["cert"] != name and it["cert"] in CERTS and it["cert"] not in [s[1] for s in sibling]:
                sibling.append((f"/cert/{CERTS[it['cert']]['slug']}", it["cert"]))
    related_items = [("/cert", "직무별 자격증 전체 보기")] + sibling[:4]
    for g, label in GUIDE_LINKS.get(major_ids[0], DEFAULT_GUIDES) if major_ids else DEFAULT_GUIDES:
        related_items.append((f"/{g}", label))

    faq_pairs = cert_faq(name, c)
    faq_html = "\n".join(
        f"""      <div style="margin-bottom:14px">
        <h3>{esc(qq)}</h3>
        <p>{esc(aa)}</p>
      </div>""" for qq, aa in faq_pairs
    )

    note = f'<div class="callout">※ {esc(c["note"])}</div>' if c.get("note") else ""
    fee_row = R.fee_detail(c) or "공식 금액 미확인"
    difficulty_row = (f'<dt>난이도</dt><dd>{esc(c["difficulty"])} <span class="tag gray" style="margin-left:4px">편집 기준</span></dd>'
                      if c.get("difficulty") else "")
    if c.get("eduRule") == "craft":
        # 기능사는 응시자격 제한이 없다(큐넷 응시자격서류안내). 학점·경력 인정 설명은 기사·산업기사용이라 넣지 않는다.
        elig_extra = ('<div class="callout"><b>확인 링크:</b> 기능사 응시자격은 <a href="https://www.q-net.or.kr/inf/inf04_0120_p.htm" '
                      'target="_blank" rel="noopener noreferrer">큐넷 응시자격서류안내</a>에서 확인하세요.</div>')
    elif c.get("eduRule") in TECH_EDU:
        elig_extra = (""" <p>국가기술자격은 등급(기사·산업기사·기능사)마다 학력·경력 인정 기준이 다르고, 같은 등급이라도 종목별로 관련학과 범위가 다릅니다. 학점은행제 학점으로 응시자격을 만드는 경우에는 별도 요건(새로 취득한 18학점 이상 등)이 붙으니 접수 전에 주관기관의 응시자격 자가진단을 이용해 확인하세요.</p>
    <div class="callout"><b>확인 링크:</b> <a href="https://www.q-net.or.kr/crf005.do?id=crf00501&gSite=Q" target="_blank" rel="noopener noreferrer">큐넷 국가자격 종목별 상세정보</a> · <a href="/guide-engineer-eligibility">기사 응시자격 총정리</a></div>""").strip()
    else:
        _site_url = c.get("scheduleUrl") or c["url"]
        elig_extra = (f'<div class="callout"><b>확인 링크:</b> 응시자격과 접수 방법은 <a href="{esc(_site_url)}" target="_blank" rel="noopener noreferrer">'
                      f'{esc(c.get("scheduleSite") or "주관기관")} 공식 안내</a>에서 확인하세요.</div>')
    short_prep = R.prep_weeks_text(name) or c["prep"]

    return head(title, desc, url, [
        breadcrumb_ld(name, url),
        faq_ld(faq_pairs),
        {
            "@context": "https://schema.org",
            "@type": "EducationalOccupationalCredential",
            "name": name,
            "credentialCategory": c.get("grade", "자격증"),
            "recognizedBy": {"@type": "Organization", "name": c["issuer"]},
            "url": BASE_URL + url,
            "description": c["why"],
        },
        {
            "@context": "https://schema.org",
            "@type": "Article",
            "headline": title,
            "dateModified": TODAY,
            "author": {"@type": "Organization", "name": "10초컷 편집팀"},
        },
    ]) + topbar() + f"""
<main class="wrap">
  {crumb_html(name, url)}
  <article class="article">
    <div class="badge-row">
      <span class="tag">{esc(c.get('grade', '자격증'))}</span>
      <span class="tag gray">{esc(c['issuer'])}</span>
      <span class="tag gray">준비 {esc(short_prep)}</span>
      {f'<span class="tag gray">응시료 {esc(R.fee_text(c))}</span>' if c.get('fee') else ''}
    </div>
    <h1>{esc(name)} 응시자격·합격률·시험일정</h1>
    <p class="lead">{esc(c['why'])}</p>
    <p class="meta">10초컷 편집팀 · {esc(UPDATED_LABEL)} · 자료: {esc(c['issuer'])} 공식 안내{esc(', ' + stat_label(name)) if stat_label(name) else ''}</p>

    <div class="summary-box">
      <div class="summary-box-title">30초 요약</div>
      <dl>
        <dt>응시자격</dt><dd>{esc(c['eligibility'])}</dd>
        <dt>합격률</dt><dd>{esc(R.rate_summary(name))}</dd>
        <dt>준비 기간</dt><dd>{esc(c['prep'])} <span class="tag gray" style="margin-left:4px">편집 기준</span></dd>
        <dt>응시료</dt><dd>{esc(fee_row)}</dd>
        {difficulty_row}
        <dt>시험 일정</dt><dd>{esc(c['schedule'])} · <a href="{esc(c.get('scheduleUrl') or c['url'])}" target="_blank" rel="noopener noreferrer" style="color:var(--deep);text-decoration:underline">{esc(c.get('scheduleSite', 'Q-Net'))}에서 확인</a></dd>
      </dl>
    </div>

    <h2>응시자격</h2>
    <p>{esc(c['eligibility'])}</p>
    {elig_extra}

    <h2>합격률</h2>
    {rate_html}

    <h2>준비 기간과 공부 전략</h2>
    <p><b>예상 준비 기간은 {esc(c['prep'])}</b> 정도로 보고 있어요(편집 기준, 전공 기초에 따라 달라짐).</p>
    <p>{esc(c['tip'])}</p>

    <h2>응시료와 시험 일정</h2>
    <p><b>응시료:</b> {esc(fee_row)}{f' · 출처: {esc(c["fee"]["src"])}' if c.get('fee') else ''}</p>
    <p><b>시행 일정:</b> {esc(c['schedule'])}. 정확한 접수 기간과 시험일은 {esc(c['issuer'])} 공식 일정에서 확인하세요.</p>
    <p><a class="cta-btn" href="{esc(c.get('scheduleUrl') or c['url'])}" target="_blank" rel="noopener noreferrer">{esc(c.get('scheduleSite', 'Q-Net'))}에서 일정 확인 ↗</a></p>
    {note}{body_block(c)}{evidence_block(name, c)}

    {majors_section}

    <h2>자주 묻는 질문</h2>
{faq_html}

    {related_block(related_items, '함께 보면 좋은 페이지')}
    {internal_link_block(major_ids[0] if major_ids else 'public')}
    {source_block(cert_source_note(name, c))}
  </article>
</main>
""" + FOOTER


# ---------------------------------------------------------------- 직무 페이지
def major_faq(m):
    mid = m["id"]
    items = sorted(RECS[mid], key=lambda x: x["prio"])
    top = [it["cert"] for it in items if it["prio"] == 1][:3]
    first = top or [items[0]["cert"]]
    q1 = f"{m['name']} 준비에는 어떤 자격증을 먼저 보면 되나요?"
    a1 = (f"10초컷 편집 기준으로는 {', '.join(first)} 등을 먼저 봅니다. "
          "직무와의 연관성과 일반적인 취득 순서를 참고한 편집 기준이며, 채용공고 통계나 기업 설문으로 계산한 순위는 아닙니다. "
          "준비 기간이 짧고 응시자격이 열려 있는 자격부터 시작하면 학습 순서를 잡기 쉽습니다.")
    q2 = "대학생인데 지금 바로 응시할 수 있나요?"
    a2 = ("기사 등급은 관련학과 4년제 재학(졸업예정)부터, 산업기사는 관련학과 2년제 졸업(예정)이나 4년제 2학년 수료부터 응시할 수 있습니다. "
          "응시 제한이 없는 SQLD·ADsP·컴퓨터활용능력·한국사·오픽 같은 종목은 1~3학년 때 먼저 준비하기 좋습니다. "
          "관련학과 범위와 경력 인정 기준은 종목마다 달라 접수 전 자가진단을 권합니다.")
    q3 = "합격률과 응시료는 어디서 확인한 값인가요?"
    a3 = (f"합격률은 공식 통계에 수치가 있는 종목만 표시하며(통계 출처는 자격증마다 달라 각 자격증 페이지에 적었습니다), 필기·실기 각각 응시자 {R.MIN_SAMPLE}명 이상일 때만 수치를 보여 드립니다. "
          "표본이 작으면 '응시자 적어 통계 참고 어려움'으로만 표시합니다. "
          "응시료는 주관기관 공식 안내에서 확인한 필기+실기 합계이며(확인일은 각 자격증 페이지에 적었습니다), 확인하지 못한 종목은 비워 두었습니다.")
    return [(q1, a1), (q2, a2), (q3, a3)]


def major_table_rows(items):
    rows = []
    for it in items:
        c = CERTS.get(it["cert"])
        if not c:
            continue
        rows.append(f"""          <tr>
            <td><a href="/cert/{c['slug']}" style="color:var(--deep);font-weight:800;text-decoration:underline">{esc(it['cert'])}</a>
              <span class="row-note">{esc(PRIO_LABEL.get(it['prio'], ''))} · {esc(it['note'])}</span></td>
            <td>{esc(c.get('grade', ''))}</td>
            <td>{esc(R.rate_summary(it['cert']))}</td>
            <td>{esc(c['prep'])}</td>
            <td>{esc(R.eligibility_short(c))}</td>
            <td>{esc(R.fee_text(c))}</td>
          </tr>""")
    return "\n".join(rows)


def major_page(m):
    mid = m["id"]
    copy = MAJOR_COPY[mid]
    url = f"/cert/{mid}"
    items = sorted(RECS[mid], key=lambda x: x["prio"])
    names = [it["cert"] for it in items if it["cert"] in CERTS]
    title = f"{m['name']} 취업 자격증 추천 (2026) | 10초컷"
    desc = (f"{m['name']} 취업을 준비할 때 먼저 보는 자격증 {len(names)}개를 정리했습니다. "
            f"2025 큐넷 공식 합격률(응시자 {R.MIN_SAMPLE}명 이상만)·준비 기간·응시자격·응시료와 "
            f"단계별 추천 이유, 학년·시기별 학습 경로를 한 페이지에 담았습니다.")

    reasons_html = "\n".join(
        f"""      <h3>{PRIO_LABEL.get(it['prio'], '')} · {esc(it['cert'])}</h3>
      <p>{esc(copy['reasons'][it['cert']])}</p>"""
        for it in items if it["cert"] in copy["reasons"]
    )
    reasons_html += f"\n      <h3>정리 · 무엇을 먼저 끝낼까</h3>\n      <p>{esc(CLOSING[mid])}</p>"

    route = R.build_roadmap(items, "univ_4")
    route_items = "\n".join(
        f'        <li>{i + 1}. {esc(it["cert"])}<span class="wk">{esc(R.prep_weeks_text(it["cert"]) or CERTS[it["cert"]]["prep"])} · {esc(R.eligibility_short(CERTS[it["cert"]]))}</span></li>'
        for i, it in enumerate(route)
    )

    faq_pairs = major_faq(m)
    faq_html = "\n".join(
        f"""      <div style="margin-bottom:14px">
        <h3>{esc(qq)}</h3>
        <p>{esc(aa)}</p>
      </div>""" for qq, aa in faq_pairs
    )

    related_items = [("/cert", "직무별 자격증 전체 보기")]
    for other in MAJORS:
        if other["id"] != mid and len(related_items) < 4:
            related_items.append((f"/cert/{other['id']}", other["name"]))
    for it in items[:4]:
        c = CERTS.get(it["cert"])
        if c:
            related_items.append((f"/cert/{c['slug']}", f"{it['cert']} 상세"))

    ld = [
        breadcrumb_ld(m["name"], url),
        faq_ld(faq_pairs),
        {
            "@context": "https://schema.org",
            "@type": "ItemList",
            "name": f"{m['name']} 추천 자격증",
            "itemListElement": [
                {"@type": "ListItem", "position": i + 1, "name": it["cert"],
                 "url": BASE_URL + "/cert/" + CERTS[it["cert"]]["slug"]}
                for i, it in enumerate(items) if it["cert"] in CERTS
            ],
        },
        {
            "@context": "https://schema.org",
            "@type": "Article",
            "headline": title,
            "dateModified": TODAY,
            "author": {"@type": "Organization", "name": "10초컷 편집팀"},
        },
    ]

    summary = ", ".join(names[:3])
    prior1 = sum(1 for it in items if it["prio"] == 1)

    return head(title, desc, url, ld, og_type="website") + topbar() + f"""
<main class="wrap">
  {crumb_html(m['name'], url)}
  <article class="article">
    <div class="badge-row">
      <span class="tag">직무별 자격증</span>
      <span class="tag gray">추천 {len(names)}개</span>
      <span class="tag gray">핵심 추천 {prior1}개</span>
    </div>
    <h1>{esc(m['name'])} 취업 자격증 추천 (2026)</h1>
    <p class="lead">{esc(copy['intro'])}</p>
    <p class="meta">10초컷 편집팀 · {esc(UPDATED_LABEL)} · 자료: 각 주관기관 공식 안내와 자격증별 공식 통계</p>

    <div class="summary-box">
      <div class="summary-box-title">30초 요약</div>
      <dl>
        <dt>먼저 볼 자격증</dt><dd>{esc(summary)}</dd>
        <dt>추천 개수</dt><dd>{len(names)}개 (핵심 추천 {prior1}개)</dd>
        <dt>단기(4주 이내)</dt><dd>{sum(1 for n in names if R.is_short_term(n))}개</dd>
        <dt>합격률 출처</dt><dd>자격증마다 다름(각 자격증 페이지에 출처 표기) · 응시자 {R.MIN_SAMPLE}명 이상만 표시</dd>
        <dt>응시자격</dt><dd><a href="/guide-engineer-eligibility" style="color:var(--deep);text-decoration:underline">기사·산업기사 응시자격 총정리</a></dd>
      </dl>
    </div>

    <h2>추천 자격증 목록</h2>
    <p class="table-hint">표는 옆으로 밀어서 볼 수 있어요. 합격률은 응시자 {R.MIN_SAMPLE}명 이상인 구분만 표시합니다.</p>
    <div class="table-wrap"><table>
      <caption class="sr-only">{esc(m['name'])} 추천 자격증</caption>
      <thead><tr>
        <th scope="col">자격증명</th><th scope="col">구분</th><th scope="col">합격률(2025)</th>
        <th scope="col">준비 기간</th><th scope="col">응시자격</th><th scope="col">응시료</th>
      </tr></thead>
      <tbody>
{major_table_rows(items)}
      </tbody>
    </table></div>
    <p class="src-list">추천 단계와 준비 기간은 10초컷 편집 기준입니다(직무 연관성과 취득 순서 참고 — 채용공고 통계·공식 통계 아님). 합격률은 응시자 수가 {R.MIN_SAMPLE}명 이상인 구분만 표시합니다. 기준은 <a href="/method">자격증 추천 기준</a>에서 확인할 수 있습니다.</p>

    <h2>{esc(m['name'])} 추천 단계별 이유</h2>
    <p>아래 설명은 위 표의 추천 단계를 왜 그렇게 두었는지, 각 종목이 이 직무에서 어떤 장면에 쓰이는지를 정리한 것입니다. 추천 단계는 편집 기준이고, 지원하는 회사·직무의 공고를 함께 보면서 본인 상황에 맞게 조정하세요.</p>
{reasons_html}

    <h2>학년·시기별 학습 경로</h2>
    <p>{esc(copy['path'])}</p>
    <h3>준비 기간·응시자격 기준 추천 학습 순서</h3>
    <ul class="route">
{route_items}
    </ul>
    <p>준비 기간이 짧은 것 → 응시자격이 열려 있는 것 → 추천 단계가 높은 것 순으로 정렬한 제안입니다. 응시자격은 학과·이수 학점에 따라 달라지므로 접수 전 자가진단으로 확인하세요.</p>

    <h2>응시자격은 어떻게 되나요?</h2>
    <p>기사 등급은 관련학과 4년제 재학·졸업(예정)자가 기본이고, 산업기사는 2년제 이상 전문대 졸업(예정) 또는 4년제 2학년 수료, 기능사는 응시 제한이 없습니다. 종목마다 관련학과 범위와 경력 인정 기준이 다르므로 접수 전에 응시자격 자가진단을 해보세요.</p>
    <div class="callout"><b>확인 링크:</b> <a href="/guide-engineer-eligibility">기사 응시자격 총정리</a> · <a href="https://www.q-net.or.kr/crf005.do?id=crf00501&gSite=Q" target="_blank" rel="noopener noreferrer">큐넷 종목별 상세정보</a></div>

    <h2>시험 일정과 응시료 안내</h2>
    <p>국가기술자격 기사·산업기사는 보통 연 3회, 기능사는 연 4회 정기검정이 있고 종목별로 시행 회차가 다릅니다. 응시료는 등급과 실기 방식에 따라 달라지며(필기 19,400원·기능사 14,500원, 실기는 종목별 상이), 접수 기간과 시험일은 해마다 공고되므로 아래 공식 일정에서 확인하는 게 가장 정확합니다.</p>
    <p><a class="cta-btn" href="{esc(DATA['qnet_schedule_url'])}" target="_blank" rel="noopener noreferrer">큐넷 시험일정 확인 ↗</a></p>
    <div class="callout warn"><b>2027년 변경:</b> 정보처리기사·산업안전기사·건축기사는 2027년 1월 1일부터 필기 과목이 개편되고, 토목기사는 2028년 1월 1일부터 필기가 6과목에서 5과목으로 개편돼요(큐넷 공지 2026.10.08).</div>

    <h2>자주 묻는 질문</h2>
{faq_html}

    {related_block(related_items, '다른 직무·자격증 보기')}

    <div class="cta-box">
      <strong>{esc(m['name'])} 자격증을 조건으로 바로 조회하기</strong>
      <p>전공·목표·학년을 고르면 추천 단계별로 다시 정리해 드려요.</p>
      <a class="cta-btn" href="/cert">직무별 자격증 조회하기</a>
    </div>

    {internal_link_block(mid)}
    {source_block()}
  </article>
</main>
""" + FOOTER


def main():
    missing_copy = [m["id"] for m in MAJORS if m["id"] not in MAJOR_COPY or m["id"] not in CLOSING]
    if missing_copy:
        raise SystemExit("직무 원고 누락: %s" % missing_copy)
    os.makedirs(OUT_DIR, exist_ok=True)
    written = []
    for m in MAJORS:
        path = os.path.join(OUT_DIR, f"{m['id']}.html")
        with open(path, "w", encoding="utf-8") as f:
            f.write(major_page(m))
        written.append(path)
    for name, c in CERTS.items():
        path = os.path.join(OUT_DIR, f"{c['slug']}.html")
        with open(path, "w", encoding="utf-8") as f:
            f.write(cert_page(name, c))
        written.append(path)

    # 데이터에 없는 이전 페이지 정리(예: 묶음 카드 시절 opic-toeic-speaking)
    keep = {os.path.basename(p) for p in written}
    removed = []
    for fn in sorted(os.listdir(OUT_DIR)):
        if fn.endswith(".html") and fn not in keep:
            os.remove(os.path.join(OUT_DIR, fn))
            removed.append(fn)

    stems = [os.path.basename(p)[:-5] for p in written]
    dup = {s for s in stems if stems.count(s) > 1}
    print(f"generated {len(written)} pages ({len(MAJORS)} majors, {len(CERTS)} certs) dup_slugs={dup} removed_stale={removed}")


if __name__ == "__main__":
    main()
