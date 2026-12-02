"""method.html (순위 산정 방법) 생성기.

- TIER_CONFIG(build_cert_v3.py)와 ranking_evidence.json 을 그대로 읽어 표에 반영합니다.
- JS 없이도 본문 전체가 HTML 로 들어갑니다(스크립트는 푸터 링크·메뉴 접기용뿐).
- 숫자를 손으로 적지 않으므로, 근거가 쌓이면 다시 실행만 하면 표가 최신이 됩니다.

실행: cd work-cert-v3 && python3 build_method_page.py
"""
import datetime
import html as htmllib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(os.path.dirname(HERE), "subsidy-finder")
sys.path.insert(0, HERE)

import build_cert_v3 as B  # noqa: E402  (TIER_CONFIG 단일 출처)
import build_evidence  # noqa: E402

OUT = os.path.join(SITE, "method.html")


def pct(ratio):
    return "%d%%" % round(ratio * 100)


def coverage_rows():
    doc, entries, errors = build_evidence.load_and_validate(B.EVIDENCE_PATH)
    if errors:
        raise SystemExit("근거 데이터 검증 실패: %s" % errors[:3])
    cert_data = build_evidence.load_cert_data()
    certs = cert_data["certs"]
    have = {}
    for e in entries:
        have.setdefault((e["jobId"], e["certId"]), []).append(e)
    rows = []
    for m in cert_data["majors"]:
        combos = [it["cert"] for it in cert_data["major_recs"].get(m["id"], []) if it["cert"] in certs]
        ev_certs = [n for n in combos if (m["id"], certs[n]["slug"]) in have]
        samples = sum(s["sampleSize"] for (jid, _), evs in have.items() if jid == m["id"] for s in evs)
        months = sorted({s["collectedAt"] for (jid, _), evs in have.items() if jid == m["id"] for s in evs})
        rows.append((m["name"], len(ev_certs), len(combos), samples, ", ".join(months) if months else "-"))
    return rows, entries


def main():
    cfg = B.TIER_CONFIG
    rows, entries = coverage_rows()
    total_combos = sum(r[2] for r in rows)
    total_ev = sum(r[1] for r in rows)
    total_samples = sum(r[3] for r in rows)
    legal_count = sum(1 for e in entries if e["legalRequirement"])
    updated = datetime.date.today().strftime("%Y.%m")

    rule_rows = [
        ("1순위 핵심",
         "법령상 선임·배치 요건이 있는 자격증이거나, 공고 언급 비율이 %s 이상이면서 연관성이 높음·보통인 경우" % pct(cfg["TIER1_RATIO"]),
         "법령 조항 또는 “공고 N건 중 M건(X%) 언급 · YYYY-MM 기준” 한 줄"),
        ("2순위 직무 스펙",
         "1순위가 아니면서 연관성이 높음이거나, 공고 언급 비율이 %s 이상인 경우" % pct(cfg["TIER2_RATIO"]),
         "같은 형식의 근거 한 줄"),
        ("3순위 가산점·참고",
         "위 어디에도 해당하지 않는 경우",
         "같은 형식의 근거 한 줄"),
        ("근거 부족",
         "표본이 %d건 미만이고 법령 요건도 아닌 경우(비율을 문구에 쓰지 않음)" % cfg["MIN_SAMPLE"],
         "‘근거 부족’ 칩 + “표본 N건 · 참고용”"),
    ]
    rule_html = "\n".join(
        "          <tr><th scope=\"row\">%s</th><td>%s</td><td>%s</td></tr>" % r for r in rule_rows)

    cov_html = "\n".join(
        "          <tr><th scope=\"row\">%s</th><td>%d / %d</td><td>%s</td><td>%s</td></tr>"
        % (name, ev, total, ("%d건" % samples) if samples else "0건", months)
        for name, ev, total, samples, months in rows)

    cert_data = build_evidence.load_cert_data()
    slug_to_name = {c["slug"]: n for n, c in cert_data["certs"].items()}

    stats_rows = []
    for name, q in cert_data["qnet_2025"].items():
        tag = q.get("tag") or "2025 큐넷"
        if tag == "2025 큐넷":
            continue
        src = q.get("src") or tag
        if q.get("mode") == "single":
            stats_rows.append((name, "단일", f"{q['pe']:,}명", f"{q['p']}%", src, q["pe"]))
        else:
            stats_rows.append((name, "필기/실기", f"{q['pe']:,} / {q['se']:,}",
                               f"{q['p']}% / {q['s']}%", src, q["pe"] + q["se"]))
    stats_rows.sort(key=lambda r: -r[5])
    stats_html = "\n".join(
        "          <tr><th scope=\"row\">%s</th><td>%s</td><td class=\"num\">%s</td><td class=\"num\">%s</td><td>%s</td></tr>"
        % (htmllib.escape(n), kind, applied, rate, htmllib.escape(src))
        for n, kind, applied, rate, src, _ in stats_rows)

    with open(B.EVIDENCE_PATH, encoding="utf-8") as f:
        ev_doc = json.load(f)
    nat = ev_doc.get("nationalUsage") or {}
    nat_certs = sorted(nat.get("certs", []), key=lambda x: x["rank"])
    nat_html = "\n".join(
        "          <tr><th scope=\"row\">%d</th><td>%s</td><td class=\"num\">%s</td><td class=\"num\">%.1f%%</td></tr>"
        % (c["rank"], htmllib.escape(slug_to_name.get(c["certId"], c["certId"])),
           f"{c['count']:,}", c["share"] * 100)
        for c in nat_certs)
    pop = f"{nat.get('populationPostings', 0):,}"
    cert = f"{nat.get('certifiedPostings', 0):,}"
    nat_title = htmllib.escape(nat.get("title", ""))
    pub = htmllib.escape(nat.get("publisher", ""))
    period = nat.get("period", "")
    nat_url = nat.get("url", "")
    published_at = nat.get("publishedAt", "")

    fallback_line = ("근거가 아예 없는 조합은 기존 추천 순서를 그대로 두고, 배지를 ‘기존 N순위’로 바꾸고 카드에 ‘근거 집계 중’이라고 표시합니다."
                     if cfg["FALLBACK_MODE"] else
                     "근거가 없는 조합은 순위를 매기지 않고 ‘근거 부족’으로 표시합니다.")

    html = f"""<!DOCTYPE html>
<html lang="ko">
<head>
<!-- Google tag (gtag.js) -->
<script async src="https://www.googletagmanager.com/gtag/js?id=G-RMCE30HKHN"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){{dataLayer.push(arguments);}}
  gtag('js', new Date());
  gtag('config', 'G-RMCE30HKHN');
</script>

<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>자격증 추천 순위 산정 방법 — 공고 근거·티어 규칙 | 10초컷</title>
<meta name="description" content="10초컷 자격증 추천이 순위를 정하는 방법을 공개합니다. 채용공고 언급 비율, 연관성, 법령 요건, 표본 기준({cfg['MIN_SAMPLE']}건)과 한계, 직무별 표본 현황을 확인하세요.">
<meta name="naver-site-verification" content="4a668fde5800d53f3c9af4f6eaf57ca4bc2584d5">
<link rel="canonical" href="https://www.check10.kr/method">
<meta property="og:type" content="article">
<meta property="og:title" content="자격증 추천 순위 산정 방법 — 10초컷">
<meta property="og:description" content="공고 언급 비율·연관성·법령 요건으로 순위를 계산하는 규칙과 표본 기준, 한계를 공개합니다.">
<meta property="og:url" content="https://www.check10.kr/method">
<meta property="og:image" content="https://www.check10.kr/og-cert.png">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="자격증 추천 순위 산정 방법 — 10초컷">
<meta name="twitter:description" content="공고 언급 비율·연관성·법령 요건으로 순위를 계산하는 규칙과 표본 기준, 한계를 공개합니다.">
<meta name="twitter:image" content="https://www.check10.kr/og-cert.png">
<link rel="icon" href="/favicon.ico" sizes="48x48" />
<link rel="icon" href="/favicon.svg" type="image/svg+xml" />
<link rel="apple-touch-icon" href="/apple-touch-icon.png" />
<style>
  :root{{
    --bg:#F4F6F9; --card:#FFFFFF; --ink:#191F28; --ink-2:#333D4B;
    --sub:#6B7684; --muted:#8B95A1; --line:#E5E8EB; --line-2:#F2F4F6;
    --blue:#3182F6; --blue-deep:#1B64DA; --blue-bg:#E8F3FF;
    --radius:20px; --shadow:0 2px 14px rgba(17,24,39,.05);
  }}
  *{{box-sizing:border-box}}
  body{{margin:0;min-height:100dvh;display:flex;flex-direction:column;background:var(--bg);color:var(--ink);font-family:-apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo","Pretendard","Noto Sans KR",sans-serif;-webkit-font-smoothing:antialiased;line-height:1.7}}
  a{{color:inherit;text-decoration:none}}
  .topbar{{position:sticky;top:0;z-index:40;background:rgba(255,255,255,.92);backdrop-filter:blur(12px);border-bottom:1px solid var(--line)}}
  .topbar-in{{max-width:720px;margin:0 auto;padding:12px 16px;display:flex;align-items:center;justify-content:space-between;gap:12px}}
  .brand{{display:flex;align-items:center;gap:9px;font-weight:900;font-size:17px;letter-spacing:-.02em}}
  .brand-mark{{width:28px;height:28px;border-radius:9px;background:var(--blue);display:grid;place-items:center;color:#fff}}
  .menu-btn{{width:40px;height:40px;border:none;background:transparent;border-radius:12px;display:grid;place-items:center;color:var(--ink);cursor:pointer;padding:0}}
  .menu-btn:hover{{background:var(--line-2)}}
  .drawer-backdrop{{position:fixed;inset:0;background:rgba(17,24,39,.42);z-index:90;opacity:0;transition:opacity .2s ease}}
  .drawer-backdrop.show{{opacity:1}}
  .drawer{{position:fixed;top:0;right:0;bottom:0;width:min(300px,84vw);background:#fff;z-index:91;padding:18px 16px 24px;box-shadow:-12px 0 36px rgba(15,23,42,.12);transform:translateX(100%);transition:transform .22s ease;display:flex;flex-direction:column}}
  .drawer.show{{transform:translateX(0)}}
  .drawer-head{{display:flex;align-items:center;justify-content:space-between;padding-bottom:14px;border-bottom:1px solid var(--line-2);margin-bottom:12px}}
  .drawer-title{{font-size:15px;font-weight:800;color:var(--ink)}}
  .drawer-close{{width:34px;height:34px;border-radius:10px;border:none;background:var(--line-2);color:var(--ink);font-size:16px;cursor:pointer}}
  .drawer-list{{display:flex;flex-direction:column;gap:8px}}
  .drawer-item{{display:flex;align-items:center;justify-content:space-between;padding:13px 14px;border-radius:14px;background:var(--line-2);color:var(--ink);font-size:14.5px;font-weight:800}}
  .drawer-item:hover,.drawer-item.active{{background:var(--blue-bg);color:var(--blue-deep)}}

  .wrap{{max-width:720px;width:100%;margin:0 auto;padding:20px 16px 32px;flex:1;display:flex;flex-direction:column}}
  .card{{background:var(--card);border:1px solid var(--line);border-radius:var(--radius);padding:24px 20px;box-shadow:var(--shadow)}}
  h1{{margin:0 0 10px;font-size:24px;line-height:1.3;letter-spacing:-.03em;font-weight:900}}
  .lead{{margin:0 0 18px;font-size:15px;color:var(--sub)}}
  h2{{margin:26px 0 10px;font-size:18px;font-weight:800;color:var(--ink)}}
  p{{margin:0 0 12px;font-size:14.5px;color:var(--ink-2)}}
  ul,ol{{margin:8px 0 14px;padding-left:20px;font-size:14.5px;color:var(--ink-2)}}
  li{{margin-bottom:6px}}
  .box{{background:var(--line-2);border-radius:14px;padding:14px 16px;margin:14px 0;font-size:14px;color:var(--ink-2)}}
  .box.warn{{background:#FFF7E8;border:1px solid #FBE0B5;color:#8A5A00}}
  .table-wrap{{overflow-x:auto;margin:10px 0 16px}}
  table{{width:100%;border-collapse:collapse;font-size:13.5px;min-width:520px}}
  caption{{caption-side:top;text-align:left;font-size:12.5px;color:var(--sub);padding-bottom:6px}}
  th,td{{border:1px solid var(--line);padding:9px 10px;text-align:left;vertical-align:top}}
  thead th{{background:var(--line-2);font-weight:800;font-size:12.5px;color:var(--ink-2)}}
  tbody th{{background:#FCFDFE;font-weight:700;white-space:nowrap}}
  .num{{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}}
  .site-footer{{margin:auto 2px 10px;padding:24px 0 0;border-top:1px solid var(--line);display:flex;flex-direction:column;gap:6px;align-items:center;text-align:center}}
  .footer-links{{display:flex;flex-wrap:wrap;justify-content:center;gap:12px;font-size:12.5px;color:var(--sub)}}
  .footer-links a:hover{{color:var(--ink);text-decoration:underline}}
  .footer-copy{{margin:0;font-size:12px;color:var(--muted)}}
  .updated{{margin-top:18px;font-size:12.5px;color:var(--muted)}}
</style>
</head>
<body>
<header class="topbar">
  <div class="topbar-in">
    <a class="brand" href="/">
      <span class="brand-mark"><svg viewBox="0 0 24 24" width="16" height="16" fill="none"><path d="M13 2L4 14h7l-1 8 9-12h-7l1-8z" fill="#fff"/></svg></span>
      <span>10초컷</span>
    </a>
    <button class="menu-btn" type="button" id="menuBtn" aria-label="전체 메뉴 열기">
      <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><path d="M4 7h16M4 12h16M4 17h16"/></svg>
    </button>
  </div>
</header>
<div class="drawer-backdrop" id="drawerBackdrop" hidden></div>
<aside class="drawer" id="drawer" hidden aria-label="전체 메뉴">
  <div class="drawer-head">
    <span class="drawer-title">10초컷 메뉴</span>
    <button class="drawer-close" type="button" id="drawerClose" aria-label="닫기">✕</button>
  </div>
  <nav class="drawer-list">
    <a class="drawer-item" href="/"><span>🏠 홈</span><span>›</span></a>
    <a class="drawer-item" href="/subsidy"><span>💰 내 지원금 찾기</span><span>›</span></a>
    <a class="drawer-item active" href="/cert"><span>🎓 직무별 자격증</span><span>›</span></a>
    <a class="drawer-item" href="/unemployment"><span>💸 실업급여 계산기</span><span>›</span></a>
    <a class="drawer-item" href="/severance"><span>💼 퇴직금 계산기</span><span>›</span></a>
    <a class="drawer-item" href="/rent-tax"><span>🧾 월세 세액공제 계산기</span><span>›</span></a>
    <a class="drawer-item" href="/guide"><span>📘 핵심 가이드</span><span>›</span></a>
    <a class="drawer-item" href="/about"><span>ℹ️ 소개</span><span>›</span></a>
    <a class="drawer-item" href="/contact"><span>✉️ 문의하기</span><span>›</span></a>
  </nav>
</aside>

<main class="wrap">
  <article class="card">
    <h1>자격증 추천 순위, 어떻게 정하나요</h1>
    <p class="lead">10초컷의 자격증 탭은 <b>채용공고 근거</b>와 <b>법령 요건</b>으로 1·2·3순위를 계산합니다. 카드마다 그 근거를 한 줄로 붙여 두었고, 근거가 모자란 자격증은 순위를 올리지 않습니다.</p>

    <div class="box warn">
      <b>참고용 안내입니다.</b> 이 순위는 정부 통계나 기업 인사담당자 설문에 근거한 <b>공식 통계가 아닙니다</b>. 지원하는 회사의 공고와 기관 안내를 함께 보고, 본인 상황에 맞게 조정해 주세요.
    </div>

    <h2>1. 순위를 정하는 기준 4가지</h2>
    <ol>
      <li><b>채용공고 언급 비율</b> — 수집한 공고에서 해당 자격증을 필수 또는 우대로 적은 건수의 비율입니다. 표본이 {cfg['MIN_SAMPLE']}건 미만이면 비율을 순위에 쓰지 않습니다.</li>
      <li><b>전공·직무 연관성</b> — 그 직무에서 실제로 쓰이는 자격인지 높음·보통·낮음으로 나눕니다. 연관성이 높아도 공고 언급이 거의 없으면 2순위까지만 올라갑니다.</li>
      <li><b>법령상 선임·배치 요건</b> — 전기안전관리자, 안전관리자, 위험물안전관리자, 환경기술인처럼 법령이 자격자를 두도록 정한 자리는 표본과 무관하게 1순위 근거로 둡니다.</li>
      <li><b>표본 수</b> — 몇 건의 공고를 보고 계산했는지 함께 적습니다. 표본이 적으면 순위를 낮춰 <b>근거 부족</b>으로 표시합니다.</li>
    </ol>

    <h2>2. 합격률은 순위에 쓰지 않습니다</h2>
    <p>합격률이 높다는 것은 시험이 쉽다는 뜻에 가깝고, 그 직무에서 자격증이 얼마나 요구되는지와는 다른 이야기입니다. 그래서 합격률은 카드 하단 <b>난이도 참고</b> 영역에 <b>합격률(참고)</b>로만 표시하고, 순위 계산에는 넣지 않습니다.</p>
    <p>합격률 수치는 <b>주관기관의 1차 자료</b>에서 확인한 것만 넣습니다. 국가기술자격(큐넷·KCA)은 2025년 시행 회차 통계연보·자격검정통계를, 그 밖의 자격은 주관기관 발표와 민간자격정보서비스 자격취득현황을 씁니다. 응시자 100명 이상일 때만 수치를 표시하고, 그보다 적으면 ‘응시자 적어 통계 참고 어려움’으로 안내합니다. 필기·실기로 나뉘지 않는 단일 시험은 한 줄로 표시합니다.</p>
    <div class="table-wrap">
      <table>
        <caption>국가기술자격 통계연보(큐넷)가 아닌 출처로 넣은 합격률 · 2025년 시행 회차 기준</caption>
        <thead>
          <tr><th scope="col">종목</th><th scope="col">구분</th><th scope="col">응시자</th><th scope="col">합격률</th><th scope="col">출처</th></tr>
        </thead>
        <tbody>
{stats_html}
        </tbody>
      </table>
    </div>

    <h2>3. 티어 규칙 (현재 설정값)</h2>
    <div class="table-wrap">
      <table>
        <caption>표본 최소선 {cfg['MIN_SAMPLE']}건 · 1순위 기준 {pct(cfg['TIER1_RATIO'])} · 2순위 기준 {pct(cfg['TIER2_RATIO'])} (초기 설정값)</caption>
        <thead>
          <tr><th scope="col">순위</th><th scope="col">조건</th><th scope="col">카드 표시</th></tr>
        </thead>
        <tbody>
{rule_html}
        </tbody>
      </table>
    </div>
    <p>같은 순위 안에서는 <b>언급 비율 높은 순 → 연관성 높은 순 → 자격증명 가나다순</b>으로 정렬합니다. 목표를 <b>단기·기초 스펙</b>으로 고르면 순위는 그대로 두고 같은 순위 안에서 <b>준비 기간이 짧은 순 → 응시자격이 열려 있는 순</b>으로 다시 줄 세웁니다.</p>
    <p>목표 방향에 따라 <b>대기업·중견·공기업</b>은 그 목표의 근거를 먼저 쓰고, 없으면 기업 규모 구분이 없는(all) 근거를 씁니다. <b>전체 추천</b>은 all 근거를 기준으로 계산합니다.</p>
    <p>{fallback_line} 대기업을 목표로 골랐을 때, 근거가 있는 자격증의 최대 언급 비율이 {pct(cfg['TIER2_RATIO'])} 미만이면 “이 직군은 자격증보다 어학·직무 경험의 비중이 큰 편이에요”라는 안내를 한 줄 보여줍니다.</p>

    <h2>4. 전국 채용공고 활용 통계 (참고)</h2>
    <p>아래 표는 고용노동부·한국산업인력공단이 발표한 <b>「채용시장에서의 국가기술자격 활용도」</b>의 종목별 채용공고 건수입니다. 2023년 고용24 전체 채용공고 {pop}건 가운데 국가기술자격을 채용요건·우대로 적은 <b>{cert}건(7.62%)</b>을 분모로 한 비중입니다.</p>
    <div class="table-wrap">
      <table>
        <caption>{nat_title} · {pub} · {period}년 공고 기준</caption>
        <thead>
          <tr><th scope="col">순위</th><th scope="col">자격증</th><th scope="col" class="num">채용공고</th><th scope="col" class="num">자격공고 중 비중</th></tr>
        </thead>
        <tbody>
{nat_html}
        </tbody>
      </table>
    </div>
    <p style="font-size:13px;color:var(--sub)">표의 순위는 발표 자료 전체 TOP20 안에서의 순위이고, 이 사이트가 다루는 종목만 옮겼습니다. 이 수치는 <b>전국·전 업종 합계</b>라서 직무별 표본과 모수가 다릅니다. 그래서 1·2·3순위 계산에는 넣지 않고, 카드의 <b>전국 채용공고</b> 줄과 이 표에만 참고로 표시합니다. 직무별 공고 표본이 쌓이면 그 근거가 우선합니다. 출처: <a href="{nat_url}" target="_blank" rel="noopener noreferrer" style="color:var(--blue-deep);font-weight:700">{pub} 보도자료</a>({published_at}).</p>

    <h2>5. 표본은 어떻게 모으나요</h2>
    <ul>
      <li><b>대상</b> — 기업 채용 페이지와 공개 채용공고의 자격증 요건·우대 문구. 같은 공고가 여러 곳에 올라오면 한 번만 셉니다.</li>
      <li><b>방법</b> — 공고 원문에서 자격증 이름과 ‘필수/우대/가산’ 표현을 사람이 확인해 집계합니다. 자동 수집만으로는 ‘관련 자격증 보유자 우대’ 같은 뭉뚱그린 문구를 구분하기 어려워 원문 확인을 함께 합니다.</li>
      <li><b>기간</b> — 분기마다 다시 집계하고, 카드에 수집 기준월(YYYY-MM)을 적습니다.</li>
      <li><b>출처</b> — 법령 요건은 국가법령정보센터 원문, 합격률은 큐넷 국가기술자격통계연보입니다.</li>
    </ul>

    <h2>6. 한계</h2>
    <ul>
      <li>전수조사가 아닙니다. 수집한 공고 안에서의 비율이며, 모든 기업의 채용 방식을 대표하지 않습니다.</li>
      <li>‘관련 자격증 우대’처럼 자격증 이름이 없는 문구는 집계에서 빠지거나 해석이 갈릴 수 있습니다.</li>
      <li>직무별로 모인 공고 수가 달라, 표본이 적은 직무는 순위가 자주 바뀔 수 있습니다.</li>
      <li>비공개·수시 채용은 포함되지 않습니다. 법령 요건도 사업장 규모·업종에 따라 적용이 달라집니다.</li>
      <li>직무별 정적 페이지(<code>/cert/직무</code>)의 표 순서는 편집 순서이며, 이 탭의 근거 기반 순위와 다를 수 있습니다. 순위 근거는 자격증 탭 카드에 표시합니다.</li>
    </ul>

    <h2>7. 직무별 표본 현황</h2>
    <p>현재 근거가 있는 조합은 전체 {total_combos}개 중 <b>{total_ev}개</b>이고, 그중 법령 요건이 <b>{legal_count}개</b>, 수집한 공고 표본은 <b>{total_samples}건</b>입니다. 표본이 쌓이는 대로 이 표와 카드 근거가 함께 바뀝니다.</p>
    <div class="table-wrap">
      <table>
        <caption>직무별 근거 현황 · 수집 기준월은 근거 항목이 있는 직무만 표시</caption>
        <thead>
          <tr><th scope="col">직무</th><th scope="col">근거 있는 조합</th><th scope="col">수집 표본</th><th scope="col">수집 기준월</th></tr>
        </thead>
        <tbody>
{cov_html}
        </tbody>
      </table>
    </div>
    <p style="font-size:13px;color:var(--sub)">법령 요건만 있는 조합은 표본 수와 별개로 1순위 근거가 됩니다. 표본 0건인 직무는 아직 공고 집계 전이라는 뜻입니다.</p>

    <h2>8. 오류 제보</h2>
    <p>법령 조항이 바뀌었거나, 공고 집계가 실제와 다르거나, 폐지된 자격증이 남아 있으면 <a href="/contact" style="color:var(--blue-deep);font-weight:700">문의하기</a>로 알려 주세요. 오류 제보를 받으면 근거 데이터와 카드를 함께 고치고, 이 페이지의 표본 현황도 다시 계산합니다.</p>

    <p class="updated">최종 업데이트: {updated} · 규칙 설정값은 근거가 쌓이면 다시 조정합니다.</p>
  </article>

  <footer data-shared-footer class="site-footer">
    <nav class="footer-links" aria-label="사이트 정보">
      <a href="/about">소개</a>
      <span>·</span>
      <a href="/privacy">개인정보처리방침</a>
      <span>·</span>
      <a href="/terms">이용약관</a>
      <span>·</span>
      <a href="/contact">문의하기</a>
    </nav>
    <p class="footer-copy">10초컷 · 입력 조건은 브라우저 안에서 계산·필터링돼요 (지원금 조회 땐 선택한 시·도만 서버 요청에 포함 · 방문 통계 GA4·광고 AdSense 별도)</p>
  </footer>
</main>
<script>
(function(){{
  const btn=document.getElementById('menuBtn'),bg=document.getElementById('drawerBackdrop'),dr=document.getElementById('drawer'),cl=document.getElementById('drawerClose');
  function openD(){{bg.hidden=false;dr.hidden=false;requestAnimationFrame(()=>{{bg.classList.add('show');dr.classList.add('show');}});}}
  function closeD(){{bg.classList.remove('show');dr.classList.remove('show');setTimeout(()=>{{bg.hidden=true;dr.hidden=true;}},220);}}
  btn.addEventListener('click',openD);bg.addEventListener('click',closeD);cl.addEventListener('click',closeD);
}})();
</script>
  <script src="/footer.js" defer></script>
</body>
</html>
"""

    # 구조화 데이터(JSON-LD): Article + BreadcrumbList.
    # SEO 작업(저장소 커밋 4477e8b)에서 method.html 에 넣은 블록을, 이 스크립트로 다시 생성해도 사라지지 않게 같은 내용으로 만듭니다.
    # 제목·설명은 위 HTML 의 <title>·meta description 에서 그대로 읽어 항상 일치시킵니다.
    ld_title = re.search(r"<title>(.*?)</title>", html, re.S).group(1)
    ld_desc = htmllib.unescape(re.search(r'<meta name="description" content="(.*?)"', html, re.S).group(1))
    ld_base = "https://www.check10.kr"
    ld_objs = [
        {"@context": "https://schema.org", "@type": "Article",
         "headline": re.sub(r"\s*\|\s*10초컷\s*$", "", ld_title), "description": ld_desc,
         "image": ld_base + "/og-cert.png",
         "author": {"@type": "Organization", "name": "10초컷 편집팀", "url": ld_base + "/about"},
         "publisher": {"@type": "Organization", "name": "10초컷", "url": ld_base + "/"},
         "datePublished": "2026-12-02", "dateModified": datetime.date.today().isoformat(),
         "mainEntityOfPage": ld_base + "/method"},
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "홈", "item": ld_base + "/"},
            {"@type": "ListItem", "position": 2, "name": "직무별 자격증", "item": ld_base + "/cert"},
            {"@type": "ListItem", "position": 3, "name": "자격증 추천 순위 산정 방법", "item": ld_base + "/method"}]},
    ]
    ld_blocks = "\n".join(
        '<script type="application/ld+json">' + json.dumps(o, ensure_ascii=False) + "</script>" for o in ld_objs)
    assert html.count("</head>") == 1
    html = html.replace("</head>", ld_blocks + "\n</head>", 1)

    with open(OUT, "w", encoding="utf-8") as f:
        f.write(html)
    print("저장 %s — 직무 %d개 · 근거 조합 %d/%d · 표본 %d건"
          % (OUT, len(rows), total_ev, total_combos, total_samples))


if __name__ == "__main__":
    main()
