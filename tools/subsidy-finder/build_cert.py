"""cert_data.json 을 cert.html / index.html 의 자격증 모듈에 동일하게 반영합니다.

두 파일은 자격증 탭 코드가 같으므로, 같은 치환을 양쪽에 적용하고
치환 횟수를 세어 둘 다 정확히 한 번씩 바뀌었는지 확인합니다.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jsdata  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
FILES = ["cert.html", "index.html"]

QNET_SCHEDULE = "https://www.q-net.or.kr/man001.do?gbn=1&gSite=Q"


def load_data():
    with open(os.path.join(HERE, "cert_data.json"), encoding="utf-8") as f:
        return json.load(f)


def render_certs_js(data):
    return "const CERTS = " + jsdata.js_dump(data["certs"]) + ";"


def render_recs_js(data):
    return "const MAJOR_RECS = " + jsdata.js_dump(data["major_recs"]) + ";"


def render_mapping_js(data):
    rules = ",\n".join(
        "  [%s, %s]" % (json.dumps(pat, ensure_ascii=False), json.dumps(mid, ensure_ascii=False))
        for pat, mid in data["sqf_keyword_rules"]
    )
    tpl = """const NCS_TO_MAJOR = __NCS__;

/* SQF 직무 → 전공 대표키. MAJOR_RECS 에 실제로 있는 키만 돌려주고,
   표에 없는 NCS·키워드는 가장 가까운 기본값으로 안전하게 떨어뜨립니다. */
const MAJOR_FALLBACK = __FB__;
const SQF_KEYWORD_RULES = [
__RULES__
];

function resolveMajorId(id) {
  if (id && Object.prototype.hasOwnProperty.call(MAJOR_RECS, id) && Array.isArray(MAJOR_RECS[id]) && MAJOR_RECS[id].length) return id;
  return MAJOR_FALLBACK;
}

function mapSqfJobToMajor(sqf) {
  if (!sqf) return MAJOR_FALLBACK;
  // 직무명·세부분야만 봅니다. 수행업무(tasks)까지 넣으면 'UI 디자인' 같은 단어 때문에
  // SW개발이 디자인 직무로 끌려가는 식의 오분류가 생깁니다.
  const txt = ((sqf.job || '') + ' ' + (sqf.fld || '')).toLowerCase();
  for (const [pattern, majorId] of SQF_KEYWORD_RULES) {
    if (new RegExp(pattern, 'i').test(txt)) return resolveMajorId(majorId);
  }
  return resolveMajorId(NCS_TO_MAJOR[sqf.ncs]);
}"""
    return (tpl.replace("__NCS__", jsdata.js_dump(data["ncs_to_major"]))
               .replace("__FB__", json.dumps(data["major_fallback"], ensure_ascii=False))
               .replace("__RULES__", rules))


def render_qnet_js(data):
    tpl = """const QNET_2025 = __QNET__;
const QNET_STATS_TITLE = __TITLE__;

/* 카드에 붙는 합격률 태그: 큐넷 통계연보 수치가 있는 종목만 표시합니다. */
function certRateTags(certName) {
  const q = QNET_2025[certName];
  if (!q) return '';
  const small = q.f < 100
    ? `<span class="tag" style="background:#FFF4E5;color:#B45309;font-weight:700">표본 적음(${q.f}명)</span>`
    : '';
  return `<span class="tag" style="background:#F2F4F6;color:#333D4B" title="출처: ${QNET_STATS_TITLE}">필기 ${q.p}% · 실기 ${q.s}% · 2025 큐넷</span>${small}`;
}

/* 상세 시트의 합격률 문단: 출처·연도와 응시 인원을 함께 적습니다. */
function certRateHtml(certName, c) {
  const q = QNET_2025[certName];
  if (q) {
    const small = q.f < 100
      ? `<br><span style="font-size:12.5px;color:#B45309;font-weight:700">※ 2025년 최종 취득이 ${q.f}명뿐인 소규모 표본이라 합격률을 그대로 일반화하기는 어려워요(응시 인원이 적어 회차별 변동이 큽니다).</span>`
      : '';
    return `<b>${QNET_STATS_TITLE} 기준</b> 필기 ${q.p}% (응시 ${q.pe.toLocaleString()}명) · 실기 ${q.s}% (응시 ${q.se.toLocaleString()}명) · 2025년 최종 취득 ${q.f.toLocaleString()}명`
      + `<br><span style="font-size:12.5px;color:var(--sub)">출처: ${QNET_STATS_TITLE}(2025년 시행 회차). 회차·지역별 난이도 차이가 있어요.</span>`
      + small;
  }
  if (c.examNote) return `<b>합격률</b> ${c.examNote}`;
  return `<b>합격률</b> 공식 통계 미확인 · 주관기관(${c.issuer}) 공지 확인`;
}

/* 접수 배지: 2026년 날짜를 하드코딩하지 않고 공식 일정으로 연결합니다. */
function getScheduleBadge(c) {
  const sched = c.schedule || '';
  if (sched.includes('상시')) return { text: '상시 접수', href: c.scheduleUrl || c.url };
  if (sched.includes('매월')) return { text: '매월 접수', href: c.scheduleUrl || c.url };
  return { text: '공식 일정 확인', href: c.scheduleUrl || c.url };
}

/* 응시자격 배지: 이름이 '기사'로 끝난다는 이유로 큐넷 기준을 붙이지 않고
   종목마다 정해 둔 eduRule(기사/산업기사/기능사/제한없음/기관 확인)을 씁니다. */
function eduBadge(certName, c) {
  if (!certState.edu) return '';
  const rule = c.eduRule || 'open';
  const edu = certState.edu;
  let msg = '응시자격 확인';
  let ok = true;
  if (rule === 'open' || rule === 'craft') {
    msg = '누구나 응시 가능';
  } else if (rule === 'engineer' || rule === 'engineer-no-major') {
    if (edu === 'univ_4') msg = rule === 'engineer' ? '지금 응시 가능' : '지금 응시 가능(전공 무관)';
    else if (edu === 'univ_low') { msg = '4학년부터 응시 가능'; ok = false; }
    else if (edu === 'assoc') { msg = '졸업 후 경력 2년↑ 필요'; ok = false; }
    else if (edu === 'hs') { msg = '경력 4년 또는 학점 필요'; ok = false; }
    else if (edu === 'exp_2') { msg = '경력 4년↑ 시 응시 가능'; ok = false; }
  } else if (rule === 'industrial') {
    if (edu === 'univ_4' || edu === 'assoc' || edu === 'exp_2') msg = '지금 응시 가능';
    else if (edu === 'univ_low') msg = '2학년 수료 시 응시 가능';
    else if (edu === 'hs') { msg = '경력 2년 또는 학점 필요'; ok = false; }
  } else {
    msg = '전공·선수 자격 확인';
    ok = false;
  }
  const style = ok
    ? 'background:#E8FAF1;color:#008A4E;font-weight:700'
    : 'background:#FFF4E5;color:#B45309;font-weight:700';
  return `<span class="tag" style="${style}">${msg}</span>`;
}"""
    return tpl.replace("__QNET__", jsdata.js_dump(data["qnet_2025"])).replace(
        "__TITLE__", json.dumps(data["qnet_stats_title"], ensure_ascii=False))


def find_block(text, start_marker):
    """start_marker 위치부터 괄호 짝이 맞는 곳까지 잘라냅니다."""
    i = text.index(start_marker)
    j = i + len(start_marker)
    depth = 0
    while j < len(text):
        ch = text[j]
        if ch in "'\"":
            q = ch
            j += 1
            while j < len(text):
                if text[j] == "\\":
                    j += 2
                    continue
                if text[j] == q:
                    break
                j += 1
            j += 1
            continue
        if ch in "{[(":
            depth += 1
        elif ch in "}])":
            depth -= 1
            if depth == 0 and ch == "}":
                return i, j + 1
            if depth < 0:
                raise ValueError("unbalanced block for " + start_marker[:40])
        j += 1
    raise ValueError("unbalanced block for " + start_marker[:40])


def replace_var_block(text, var_name, new_text, counts):
    start = "const %s = " % var_name
    i, j = find_block(text, start)
    old = text[i:j]
    if new_text == old:
        counts[var_name] = "unchanged"
        return text
    counts[var_name] = counts.get(var_name, 0) + 1
    if new_text.endswith(";") and text[j:j + 1] == ";":
        j += 1  # 원본의 `};` 뒤 세미콜론 중복 방지
    return text[:i] + new_text + text[j:]


def replace_between(text, start_marker, end_marker, new_text, counts, key):
    i = text.index(start_marker)
    j = text.index(end_marker, i) + len(end_marker)
    counts[key] = counts.get(key, 0) + 1
    return text[:i] + new_text + text[j:]


MODAL_RATE_OLD_START = "      <div>\n        <h3>합격률 · 준비 팁</h3>"
MODAL_SCHED_END = "<p>${c.eligibility} (${c.schedule})</p>\n      </div>"

MODAL_NEW = """      <div>
        <h3>합격률 · 준비 팁</h3>
        <p>${certRateHtml(certName, c)}<br><b>추천 전략:</b> ${c.tip}</p>
      </div>
      <div>
        <h3>응시자격 · 시험 일정</h3>
        <p><b>응시자격</b> ${c.eligibility}<br><b>시험 일정</b> ${c.schedule} · <a href="${c.scheduleUrl || c.url}" target="_blank" rel="noopener noreferrer" style="color:var(--primary);text-decoration:underline">공식 일정 확인 ↗</a>${c.note ? `<br><span style="font-size:12.5px;color:var(--sub)">※ ${c.note}</span>` : ''}</p>
      </div>"""


def patch_select_sqf(text, counts):
    start = "function selectSqfJob(sqf) {"
    i, _ = find_block(text, start)
    end = text.index("\n}\n", i) + 3
    new = """function selectSqfJob(sqf) {
  certState.sqfJob = sqf;
  if (certState.searched) { certState.needsRefresh = true; if (window.updateCertActionBtn) window.updateCertActionBtn(); }
  certState.majorId = mapSqfJobToMajor(sqf);
  $$('#majorChips [data-major]').forEach(btn => btn.setAttribute('aria-pressed', String(btn.dataset.major === certState.majorId)));
  $('#majorSearch').value = sqf.job;
  $('#majorClear').hidden = false;
  $('#majorSuggest').hidden = true;
}
"""
    counts["selectSqfJob"] = counts.get("selectSqfJob", 0) + 1
    return text[:i] + new + text[end:]


def patch_render(text, counts):
    # 1) 접수 배지 함수
    text = replace_between(
        text,
        "    const getRegBadgeText = (name, c) => {",
        "      return c.schedule;\n    };",
        "",
        counts,
        "badgeFn",
    )
    text = text.replace(
        "      const regBadge = getRegBadgeText(item.cert, c);\n",
        "      const schedBadge = getScheduleBadge(c);\n",
        1,
    )
    # 빈 줄 정리 (배지 함수가 있던 자리)
    text = text.replace("    };\n\n\n\n    finalList.forEach", "    };\n\n    finalList.forEach")
    # 2) 배지 HTML
    text = text.replace(
        '            <span class="badge badge-closed">${regBadge}</span>',
        '            <a class="badge badge-schedule" href="${schedBadge.href}" target="_blank" rel="noopener noreferrer" title="주관기관 공식 시험 일정">${schedBadge.text} ↗</a>',
        1,
    )
    # 3) 합격률 태그
    text = replace_between(
        text,
        "${QNET_2025[item.cert] ? `<span class=\"tag\"",
        "</span>` : ''}",
        "${certRateTags(item.cert)}",
        counts,
        "rateTag",
    )
    # 4) 응시자격 배지
    text = replace_between(
        text,
        "${(() => {\n            if (!certState.edu) return '';",
        "return `<span class=\"tag\" style=\"${style}\">${msg}</span>`;\n          })()}",
        "${eduBadge(item.cert, c)}",
        counts,
        "eduBadge",
    )
    # 5) 추정 합격률 태그 제거
    text = text.replace(
        "          ${!QNET_2025[item.cert] && c.passRate ? `<span class=\"tag\">합격률 ${c.passRate}</span>` : ''}\n",
        "",
        1,
    )
    return text


FAQ1_OLD_START = '<span>추천 순위(1·2·3순위)는 어떤 기준으로 정해지나요?</span>'
FAQ1_NEW_ANSWER = """          순위는 <b>10초컷 편집 기준</b>으로 정했어요. 공개된 채용공고에서 해당 자격증을 우대·가산으로 적은 빈도, 전공 연관성, 취준생들이 먼저 취득하는 순서를 참고했지만 <b>공식 통계나 기업 인사담당자 설문에 근거한 순위는 아니에요.</b> 지원하는 회사·직무의 공고를 함께 보시고, <b>1순위 핵심</b>부터 잡은 뒤 <b>2순위 직무 스펙</b>과 <b>3순위 가산점</b>으로 넓혀 가는 걸 추천해요."""

FAQ4_OLD_START = '<span>합격률과 준비기간은 실제와 같나요?</span>'
FAQ4_NEW_ANSWER = """          <b>합격률은 2025 큐넷 국가기술자격통계연보(2025년 시행 회차)</b>에 수치가 있는 종목만 표시하고, 출처와 연도·응시 인원을 함께 적었어요. 큐넷 통계가 없는 종목(민간·국가공인·국가전문자격 등)은 <b>추정치를 넣지 않고 ‘공식 통계 미확인’</b>으로 안내합니다. <b>준비기간은 편집 기준의 대략적인 기간</b>이라 전공 기초와 학습량에 따라 달라질 수 있어요. 정확한 응시자격·일정·출제기준은 각 카드의 ‘공식 일정 확인’과 ‘공식 안내’에서 확인해 주세요."""

FAQ5_ITEM = """
      <div class="faq-item">
        <button class="faq-q" type="button" aria-expanded="false" aria-controls="cfaq-a-5" id="cfaq-q-5">
          <span>폐지되거나 이름이 바뀐 자격증도 있나요?</span>
          <span class="chev" aria-hidden="true">▾</span>
        </button>
        <div class="faq-a" id="cfaq-a-5" role="region" aria-labelledby="cfaq-q-5" hidden>
          있어요. <b>반도체 설계 기사</b> 종목은 폐지되어 지금은 시험을 볼 수 없어서 이 목록에서도 뺐어요. 대신 현행 종목인 <b>전자기사</b>, <b>반도체커스텀레이아웃산업기사</b>(구 반도체설계산업기사, 2026년 1월 1일 명칭 변경), <b>반도체설비보전기능사</b>로 안내합니다. 식품 쪽은 <b>식품기사</b>가 2025년부터 <b>식품안전기사</b>로 개편됐어요. 종목명·등급은 2026년 12월 2일 큐넷 종목별 상세정보에서 확인했습니다.
        </div>
      </div>
"""


def patch_faq(text, counts):
    """자격증 FAQ: 1번·4번 답변을 정직한 문구로 바꾸고 5번 문항을 certFaq 안에 추가."""
    # 1번 답변
    i = text.index(FAQ1_OLD_START)
    a_start = text.index("<div class=\"faq-a\"", i)
    a_end = text.index("</div>", a_start)
    text = text[:a_start] + '<div class="faq-a" id="cfaq-a-1" role="region" aria-labelledby="cfaq-q-1">\n' + FAQ1_NEW_ANSWER + "\n        " + text[a_end:]

    # 4번 문항 전체(답변 + 문항 닫힘)를 새 답변 + 5번 문항으로 교체
    q4 = text.index('id="cfaq-q-4"')
    item_start = text.rindex('<div class="faq-item">', 0, q4)
    a_start = text.index("<div class=\"faq-a\"", q4)
    a_end = text.index("</div>", a_start) + len("</div>")
    item_end = text.index("</div>", a_end) + len("</div>")  # faq-item 닫힘
    q4_new = (
        '<div class="faq-item">\n'
        '        <button class="faq-q" type="button" aria-expanded="false" aria-controls="cfaq-a-4" id="cfaq-q-4">\n'
        '          <span>합격률과 준비기간은 실제와 같나요?</span>\n'
        '          <span class="chev" aria-hidden="true">▾</span>\n'
        '        </button>\n'
        '        <div class="faq-a" id="cfaq-a-4" role="region" aria-labelledby="cfaq-q-4" hidden>\n'
        + FAQ4_NEW_ANSWER
        + "\n        </div>\n      </div>"
    )
    text = text[:item_start] + q4_new + FAQ5_ITEM.rstrip("\n") + text[item_end:]
    counts["faq"] = counts.get("faq", 0) + 1
    counts["faq5"] = counts.get("faq5", 0) + 1
    return text


META_BLOCK = """  const pageDescs = {
    home: '로그인·회원가입 없이 10초 만에 내 지원금, 직무별 추천 자격증, 핵심 가이드를 한 번에 확인하세요.',
    subsidy: '나이·지역·상태·소득 구간만 고르면 온통청년 공공데이터로 내가 받을 수 있는 청년 지원금·보조금(정부·지자체)을 10초 만에 찾아드려요.',
    cert: '내 취업 분야와 목표 기업에 맞는 필수·우대 자격증을 10초 만에 추천해 드려요.',
    guide: '중위소득, 기사 응시자격, 실업급여·퇴직금, 월세 지원 등 헷갈리는 기준을 2026 최신 기준으로 정리했어요.'
  };"""


def patch_meta_logic(text, counts, is_index):
    """탭 전환 시 description·og·twitter 메타를 함께 갱신."""
    if "const pageDescs = {" not in text:
        anchor = "  const pathMap = { home: '/', subsidy: '/subsidy', cert: '/cert', guide: '/guide' };"
        text = text.replace(anchor, META_BLOCK + "\n" + anchor, 1)
        counts["pageDescs"] = counts.get("pageDescs", 0) + 1

    if is_index:
        old = """  const fullUrl = 'https://www.check10.kr' + pathMap[tab];
  const canon = $('#canonicalLink');
  if (canon) canon.setAttribute('href', fullUrl);
  const metaDesc = $('meta[name="description"]');
  if (metaDesc) metaDesc.setAttribute('content', pageDescs[tab]);
  const ogTitle = $('meta[property="og:title"]');
  if (ogTitle) ogTitle.setAttribute('content', pageTitles[tab]);
  const ogDesc = $('meta[property="og:description"]');
  if (ogDesc) ogDesc.setAttribute('content', pageDescs[tab]);
  const ogUrl = $('meta[property="og:url"]');
  if (ogUrl) ogUrl.setAttribute('content', fullUrl);"""
        new = """  const fullUrl = 'https://www.check10.kr' + pathMap[tab];
  const canon = $('#canonicalLink');
  if (canon) canon.setAttribute('href', fullUrl);
  const metaDesc = $('meta[name="description"]');
  if (metaDesc) metaDesc.setAttribute('content', pageDescs[tab]);
  const ogTitle = $('meta[property="og:title"]');
  if (ogTitle) ogTitle.setAttribute('content', pageTitles[tab]);
  const ogDesc = $('meta[property="og:description"]');
  if (ogDesc) ogDesc.setAttribute('content', pageDescs[tab]);
  const ogUrl = $('meta[property="og:url"]');
  if (ogUrl) ogUrl.setAttribute('content', fullUrl);
  const twTitle = $('meta[name="twitter:title"]');
  if (twTitle) twTitle.setAttribute('content', pageTitles[tab]);
  const twDesc = $('meta[name="twitter:description"]');
  if (twDesc) twDesc.setAttribute('content', pageDescs[tab]);
  const twImage = $('meta[name="twitter:image"]');
  if (twImage && tab === 'cert') twImage.setAttribute('content', 'https://www.check10.kr/og-cert.png');"""
    else:
        old = """  $('#brandText').textContent = brandNames[tab];
  document.title = pageTitles[tab];
  const canon = $('#canonicalLink');
  if (canon) canon.setAttribute('href', 'https://www.check10.kr' + pathMap[tab]);"""
        new = """  $('#brandText').textContent = brandNames[tab];
  document.title = pageTitles[tab];
  const fullUrl = 'https://www.check10.kr' + pathMap[tab];
  const canon = $('#canonicalLink');
  if (canon) canon.setAttribute('href', fullUrl);
  const metaDesc = $('meta[name="description"]');
  if (metaDesc) metaDesc.setAttribute('content', pageDescs[tab]);
  const ogTitle = $('meta[property="og:title"]');
  if (ogTitle) ogTitle.setAttribute('content', pageTitles[tab]);
  const ogDesc = $('meta[property="og:description"]');
  if (ogDesc) ogDesc.setAttribute('content', pageDescs[tab]);
  const ogUrl = $('meta[property="og:url"]');
  if (ogUrl) ogUrl.setAttribute('content', fullUrl);
  const twTitle = $('meta[name="twitter:title"]');
  if (twTitle) twTitle.setAttribute('content', pageTitles[tab]);
  const twDesc = $('meta[name="twitter:description"]');
  if (twDesc) twDesc.setAttribute('content', pageDescs[tab]);
  const twImage = $('meta[name="twitter:image"]');
  if (twImage) twImage.setAttribute('content', 'https://www.check10.kr/og-cert.png');"""
    if old in text:
        text = text.replace(old, new, 1)
        counts["metaTab"] = counts.get("metaTab", 0) + 1
    return text


def patch_cert_head(text, counts):
    """cert.html 정적 메타: 지원금 문구 → 직무별 자격증 문구."""
    old_og = '<meta property="og:description" content="나이·지역·상태·소득 구간만 고르면 온통청년 공공데이터로 내가 받을 수 있는 청년 지원금·보조금(정부·지자체)을 10초 만에 찾아드려요." />'
    new_og = '<meta property="og:description" content="취업 분야를 고르면 필수·우대 자격증과 2025 큐넷 공식 합격률, 응시자격, 준비 기간을 10초 만에 정리해 드려요." />'
    old_tw = '<meta name="twitter:description" content="로그인·회원가입 없이 내가 받을 수 있는 청년 지원금·보조금을 10초 만에 조회하세요." />'
    new_tw = '<meta name="twitter:description" content="취업 분야를 고르면 필수·우대 자격증과 2025 큐넷 공식 합격률, 응시자격, 준비 기간을 10초 만에 정리해 드려요." />'
    old_desc = '<meta name="description" content="취업 분야와 목표만 고르면 필수·우대 자격증과 2025 큐넷 공식 합격률을 10초 만에 추천해 드려요." />'
    new_desc = '<meta name="description" content="취업 분야를 고르면 필수·우대 자격증과 2025 큐넷 공식 합격률, 응시자격, 준비 기간, 공식 일정을 10초 만에 정리해 드려요." />'
    for old, new, key in ((old_og, new_og, "ogDesc"), (old_tw, new_tw, "twDesc"), (old_desc, new_desc, "metaDesc")):
        if old in text:
            text = text.replace(old, new, 1)
            counts[key] = counts.get(key, 0) + 1
    return text


CSS_ANCHOR = "  .badge-closed{background:#F2F4F6;color:var(--sub-2)}"
CSS_NEW = CSS_ANCHOR + "\n  .badge-schedule{display:inline-flex;align-items:center;gap:2px;background:#E8F3FF;color:var(--blue-strong);font-weight:700}\n  .badge-schedule:hover{background:#D6E9FF}"


def patch_css(text, counts):
    if ".badge-schedule{" not in text and CSS_ANCHOR in text:
        text = text.replace(CSS_ANCHOR, CSS_NEW, 1)
        counts["css"] = counts.get("css", 0) + 1
    return text


def main():
    data = load_data()
    certs_js = render_certs_js(data)
    recs_js = render_recs_js(data)
    map_js = render_mapping_js(data)
    qnet_js = render_qnet_js(data)

    for name in FILES:
        path = os.path.join(HERE, name)
        with open(path, encoding="utf-8") as f:
            text = f.read()
        counts = {}

        text = replace_var_block(text, "CERTS", certs_js, counts)
        text = replace_var_block(text, "MAJOR_RECS", recs_js, counts)
        text = replace_var_block(text, "NCS_TO_MAJOR", map_js, counts)
        text = replace_var_block(text, "QNET_2025", qnet_js, counts)
        text = patch_select_sqf(text, counts)
        text = patch_render(text, counts)
        text = replace_between(text, MODAL_RATE_OLD_START, MODAL_SCHED_END, MODAL_NEW, counts, "modal")
        text = patch_faq(text, counts)
        text = patch_meta_logic(text, counts, is_index=(name == "index.html"))
        if name == "cert.html":
            text = patch_cert_head(text, counts)
        text = patch_css(text, counts)

        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        print(name, counts)


if __name__ == "__main__":
    main()
