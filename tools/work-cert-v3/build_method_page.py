"""method.html (자격증 추천 기준) 생성기.

- 추천 단계는 10초컷 편집 기준이며, 채용공고 집계로 계산한 순위가 아니라는 점을 그대로 적습니다.
- ranking_evidence.json 의 법령 요건 항목(조항·출처·확인 시점)을 표로 옮깁니다.
- 합격률·전국 채용공고 통계는 참고 자료로만 소개합니다(추천 단계 계산에 쓰지 않음).
- JS 없이도 본문 전체가 HTML 로 들어갑니다(스크립트는 푸터 링크·메뉴 접기용뿐).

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

# 애드센스 게시자 ID: tools/adsense/apply_adsense.py 와 같은 값(광고 코드를 재생성 후에도 유지하기 위함)
ADSENSE_PUB = "ca-pub-1273808382519924"
ADS_TAG = ('<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=%s" '
           'crossorigin="anonymous"></script>\n' % ADSENSE_PUB)


OUT = os.path.join(SITE, "method.html")


def pct(ratio):
    return "%d%%" % round(ratio * 100)


def legal_rows():
    """법령 요건이 확인된 조합 → (직무, 자격증, 법령상 근거, 출처) 행."""
    doc, entries, errors = build_evidence.load_and_validate(B.EVIDENCE_PATH)
    if errors:
        raise SystemExit("근거 데이터 검증 실패: %s" % errors[:3])
    cert_data = build_evidence.load_cert_data()
    job_name = {m["id"]: m["name"] for m in cert_data["majors"]}
    slug_name = {c["slug"]: n for n, c in cert_data["certs"].items()}
    order = {m["id"]: i for i, m in enumerate(cert_data["majors"])}
    rows = []
    for e in entries:
        if not e.get("legalRequirement"):
            continue
        rows.append((order.get(e["jobId"], 999), job_name.get(e["jobId"], e["jobId"]),
                     slug_name.get(e["certId"], e["certId"]), e.get("legalNote", ""), e.get("source", "")))
    rows.sort(key=lambda r: (r[0], r[2]))
    return [r[1:] for r in rows], entries


def main():
    rows, entries = legal_rows()
    updated = datetime.date.today().strftime("%Y.%m")

    legal_html = "\n".join(
        "      <li><b>%s</b> <span class=\"job\">· %s</span><br>%s<small>출처: %s</small></li>"
        % (htmllib.escape(cert), htmllib.escape(job), htmllib.escape(note), htmllib.escape(src))
        for job, cert, note, src in rows)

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
<title>자격증 추천 기준 — 편집 기준·법령 요건·참고 통계 | 10초컷</title>
<meta name="description" content="10초컷 자격증 추천 순서는 10초컷 편집 기준입니다. 법령상 선임·배치 요건 표시와 조항, 합격률·전국 채용공고 통계를 참고 자료로 쓰는 방법과 한계를 공개합니다.">
<meta name="naver-site-verification" content="4a668fde5800d53f3c9af4f6eaf57ca4bc2584d5">
<link rel="canonical" href="https://www.check10.kr/method">
<meta property="og:type" content="article">
<meta property="og:title" content="자격증 추천 기준 — 10초컷">
<meta property="og:description" content="추천 단계는 10초컷 편집 기준이고, 법령 요건은 조항과 함께 표시합니다. 합격률·채용공고 통계는 참고용입니다.">
<meta property="og:url" content="https://www.check10.kr/method">
<meta property="og:image" content="https://www.check10.kr/og-cert.png">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="자격증 추천 기준 — 10초컷">
<meta name="twitter:description" content="추천 단계는 10초컷 편집 기준이고, 법령 요건은 조항과 함께 표시합니다. 합격률·채용공고 통계는 참고용입니다.">
<meta name="twitter:image" content="https://www.check10.kr/og-cert.png">
<link rel="icon" href="/favicon.ico" sizes="48x48" />
<link rel="icon" href="/favicon.svg" type="image/svg+xml" />
<link rel="apple-touch-icon" href="/apple-touch-icon.png" />
<style>
  :root{{
    --bg:#F4F6F9; --card:#FFFFFF; --ink:#191F28; --ink-2:#333D4B;
    --sub:#5B6675; --muted:#636E7B; --line:#E5E8EB; --line-2:#F2F4F6;
    --blue:#3182F6; --blue-deep:#1B64DA; --blue-bg:#E8F3FF;
    --radius:20px; --shadow:0 2px 14px rgba(17,24,39,.05);
  }}
  *{{box-sizing:border-box}}
  body{{margin:0;min-height:100dvh;display:flex;flex-direction:column;background:var(--bg);color:var(--ink);font-family:-apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo","Pretendard","Noto Sans KR",sans-serif;-webkit-font-smoothing:antialiased;line-height:1.7}}
  a{{color:inherit;text-decoration:none}}
  .topbar{{position:sticky;top:0;z-index:40;background:rgba(255,255,255,.92);backdrop-filter:blur(12px);border-bottom:1px solid var(--line)}}
  .topbar-in{{max-width:720px;margin:0 auto;height:52px;padding:0 16px;display:flex;align-items:center;justify-content:space-between;gap:12px}}
  .brand{{display:flex;align-items:center;gap:9px;font-weight:800;font-size:17px;letter-spacing:-.02em}}
  .brand-mark{{width:28px;height:28px;flex:none;display:block}}.brand-mark svg{{width:100%;height:100%;display:block}}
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
  h1{{margin:0 0 10px;font-size:24px;line-height:1.3;letter-spacing:-.03em;font-weight:900;word-break:keep-all}}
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
  .legal-list{{list-style:none;margin:10px 0 14px;padding:0}}
  .legal-list li{{margin:0 0 8px;padding:12px 14px;border:1px solid var(--line);border-radius:14px;background:#FCFDFE;font-size:14px;line-height:1.6}}
  .legal-list .job{{color:var(--sub);font-size:13px}}
  .legal-list small{{display:block;margin-top:3px;color:var(--sub);font-size:12.5px}}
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
      <span class="brand-mark"><svg aria-hidden="true" focusable="false" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" ><defs><mask id="logo-cut" maskUnits="userSpaceOnUse" x="0" y="0" width="64" height="64"><rect width="64" height="64" fill="#fff"/><line x1="58.4" y1="7.1" x2="26.6" y2="57.9" stroke="#000" stroke-width="3.4"/></mask></defs><rect width="64" height="64" rx="15" fill="#3182F6"/><path d="M15.5 26 23.5 20V45.5" fill="none" stroke="#fff" stroke-width="6.2" stroke-linecap="round" stroke-linejoin="round"/><ellipse cx="42.5" cy="32.5" rx="9" ry="13" fill="none" stroke="#fff" stroke-width="6.2" mask="url(#logo-cut)"/></svg></span>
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
    <a class="drawer-item" href="/subsidy"><span>💰 청년 지원금 찾기</span><span>›</span></a>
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
    <h1>자격증 추천, 어떤 기준으로 정리하나요</h1>
    <p class="lead">10초컷 자격증 탭의 추천 순서는 <b>10초컷 편집 기준</b>입니다. 채용공고를 집계해 계산한 순위가 아닙니다. 법령이 자격자를 두도록 정한 자리는 <b>‘법령 요건’</b> 표시와 조항을 카드에 따로 달았고, 합격률·전국 채용공고 통계는 <b>참고 자료</b>로만 보여드립니다.</p>

    <div class="box warn">
      <b>참고용 안내입니다.</b> 추천 단계는 정부 통계나 기업 인사담당자 설문에 근거한 <b>공식 통계가 아닙니다</b>. 지원하는 회사의 공고와 기관 안내를 함께 보고, 본인 상황에 맞게 조정해 주세요.
    </div>

    <h2>1. 추천 단계 3가지</h2>
    <div class="table-wrap">
      <table>
        <caption>추천 단계와 카드 표시 · 단계는 10초컷 편집 기준</caption>
        <thead>
          <tr><th scope="col">단계</th><th scope="col">의미</th><th scope="col">카드 표시</th></tr>
        </thead>
        <tbody>
          <tr><th scope="row">핵심 추천</th><td>해당 직무와 직접 연결된다고 보고 먼저 살펴보라고 정한 자격증. 법령 요건이 확인된 자격증도 여기에 둡니다.</td><td>배지 ‘핵심 추천’ · 법령 요건이면 ‘법령 요건’ 표시와 조항</td></tr>
          <tr><th scope="row">직무 스펙 추천</th><td>직무 역량을 보여 주는 데 도움이 될 수 있다고 보고 정한 자격증.</td><td>배지 ‘직무 스펙 추천’</td></tr>
          <tr><th scope="row">보조 추천</th><td>있으면 도움이 될 수 있는 보조 자격증.</td><td>배지 ‘보조 추천’</td></tr>
        </tbody>
      </table>
    </div>
    <p>단계는 편집자가 직무와의 연관성과 일반적인 취득 순서를 참고해 정했으며, 채용공고 언급 비율 같은 수치로 계산한 값이 아닙니다. 같은 단계 안에서는 법령 요건이 확인된 자격증을 먼저 보여주고, 나머지는 편집 순서를 따릅니다. 목표를 <b>단기·기초 스펙</b>으로 고르면 같은 단계 안에서 <b>준비 기간이 짧은 순 → 응시자격이 열려 있는 순</b>으로 다시 줄 세웁니다.</p>

    <h2>2. ‘법령 요건’ 표시는 이렇게 붙입니다</h2>
    <p>전기안전관리자·안전관리자·위험물안전관리자·환경기술인처럼 <b>법령이 특정 자격자를 선임·배치하거나 등록기준의 기술인력으로 정한 경우</b>는, 법령 조항을 확인한 경우에만 ‘법령 요건’ 표시를 달고 핵심 추천으로 둡니다. 현재 표시가 붙은 조합은 <b>{len(rows)}개</b>이며, 근거 조항과 확인 시점은 아래와 같습니다.</p>
    <ul class="legal-list" aria-label="법령 요건 표시가 붙은 직무·자격증 조합">
{legal_html}
    </ul>
    <p style="font-size:13px;color:var(--sub)">자격증만으로 해당 자리에 바로 선임되는 것은 아닙니다. 사업장 규모·업종, 자격 취득 후 실무경력 등 별도 요건에 따라 적용이 달라지니 최신 조문은 국가법령정보센터에서 확인해 주세요.</p>

    <h2>3. 합격률은 추천 단계에 쓰지 않습니다</h2>
    <p>합격률이 높다는 것은 시험이 쉽다는 뜻에 가깝고, 그 직무에서 자격증이 얼마나 요구되는지와는 다른 이야기입니다. 그래서 합격률은 카드 하단 <b>난이도 참고</b> 영역에 <b>합격률(참고)</b>로만 표시하고, 추천 단계에는 넣지 않습니다.</p>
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

    <h2>4. 전국 채용공고 활용 통계 (참고)</h2>
    <p>아래 표는 고용노동부·한국산업인력공단이 발표한 <b>「채용시장에서의 국가기술자격 활용도」</b>의 종목별 채용공고 건수입니다. 2023년 고용24 전체 채용공고 {pop}건 가운데 국가기술자격을 채용요건·우대로 적은 <b>{cert}건(7.62%)</b>을 분모로 한 비중입니다.</p>
    <div class="table-wrap">
      <table>
        <caption>{nat_title} · {pub} · {period}년 공고 기준</caption>
        <thead>
          <tr><th scope="col">발표 자료 내 순위</th><th scope="col">자격증</th><th scope="col" class="num">채용공고</th><th scope="col" class="num">자격공고 중 비중</th></tr>
        </thead>
        <tbody>
{nat_html}
        </tbody>
      </table>
    </div>
    <p style="font-size:13px;color:var(--sub)">표의 순위는 발표 자료 전체 TOP20 안에서의 순위이고, 이 사이트가 다루는 종목만 옮겼습니다. 이 수치는 <b>전국·전 업종 합계</b>라서 직무별 모수와 다릅니다. 그래서 추천 단계에는 반영하지 않고, 카드의 <b>전국 채용공고</b> 줄과 이 표에만 참고로 표시합니다. 출처: <a href="{nat_url}" target="_blank" rel="noopener noreferrer" style="color:var(--blue-deep);font-weight:700">{pub} 보도자료</a>({published_at}).</p>

    <h2>5. 한계</h2>
    <ul>
      <li>추천 단계는 편집 기준이라 사람마다 다르게 판단할 수 있고, 전수조사나 설문에 근거하지 않습니다.</li>
      <li>직무별 채용공고 언급 비율은 이 사이트에서 집계하지 않았습니다. 위 전국 통계는 직무와 무관한 합계입니다.</li>
      <li>법령 요건 표시는 조항 확인 시점(2026-12) 기준입니다. 법령이 바뀌면 달라질 수 있습니다.</li>
      <li>직무별 정적 페이지(<code>/cert/직무</code>)의 순서는 편집 순서이며, 자격증 탭에서는 법령 요건이 확인된 자격증이 같은 단계 안에서 먼저 나오는 등 일부 다를 수 있습니다.</li>
    </ul>

    <h2>6. 앞으로</h2>
    <p>채용공고 표본을 직접 집계하게 되면, 대상·방법·표본 수·기간을 이 페이지에 먼저 공개한 뒤 반영합니다. 그 전까지는 위 기준만 사용합니다.</p>

    <h2>7. 오류 제보</h2>
    <p>법령 조항이 바뀌었거나, 합격률·통계가 실제와 다르거나, 폐지된 자격증이 남아 있으면 <a href="/contact" style="color:var(--blue-deep);font-weight:700">문의하기</a>로 알려 주세요. 오류 제보를 받으면 해당 카드와 이 페이지를 함께 고칩니다.</p>

    <p class="updated">최종 업데이트: {updated}</p>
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
    <p class="footer-copy">10초컷 · 입력한 조건은 브라우저 안에서 처리돼요 (지원금 조회 땐 선택한 시·도만 서버 요청에 포함). 방문 통계(GA4)와 광고는 별도로 쓰일 수 있어요.</p>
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
            {"@type": "ListItem", "position": 3, "name": "자격증 추천 기준", "item": ld_base + "/method"}]},
    ]
    ld_blocks = "\n".join(
        '<script type="application/ld+json">' + json.dumps(o, ensure_ascii=False) + "</script>" for o in ld_objs)
    assert html.count("</head>") == 1
    html = html.replace("</head>", ld_blocks + "\n" + ADS_TAG + "</head>", 1)

    with open(OUT, "w", encoding="utf-8") as f:
        f.write(html)
    print("저장 %s — 법령 요건 조합 %d개" % (OUT, len(rows)))


if __name__ == "__main__":
    main()
