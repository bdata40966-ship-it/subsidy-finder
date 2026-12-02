/* ===== cert-v3 엔진 (자동 생성: work-cert-v3/build_cert_v3.py) =====
 * 손으로 고치지 말고 work-cert-v3/engine_v3.js 를 고친 뒤 빌드를 다시 돌리세요.
 * cert.html 과 index.html 의 자격증 모듈은 이 블록 하나에서 나옵니다.
 * ------------------------------------------------------------- */

/* ---- 순위 근거 데이터 (subsidy-finder/ranking_evidence.json 을 빌드 때 인라인) ----
 * 필드: jobId, certId(slug), sampleSize, mentionRequired, mentionPreferred, relevance,
 *       legalRequirement, legalNote, targetGroup, collectedAt, source, note
 */
const RANKING_EVIDENCE = __RANKING_EVIDENCE__;

/* 전국 채용공고 활용 통계(고용노동부·한국산업인력공단, 2023년 고용24 공고 분석).
 * 직무별 표본과 모수가 달라 티어 계산에는 쓰지 않고, 카드와 /method 에 참고로만 표시합니다. */
const NATIONAL_USAGE = __NATIONAL_USAGE__;

/* 근거 데이터의 certId(slug) → 자격증명. 카드와 조인할 때 씁니다. */
const CERT_SLUG_TO_NAME = __CERT_SLUG_MAP__;

/* ---- 티어 규칙 설정: 이 객체 한 곳에서만 관리합니다 ----
 * 근거
 *  - MIN_SAMPLE 20: 표본이 20건 미만이면 비율(30%/10%)이 한두 건 차이로 뒤집혀 순위로 쓰기 어렵습니다.
 *    20건은 '비율을 문구에 써도 되는 최소선'으로 잡은 초기값입니다.
 *  - TIER1_RATIO 0.30: 공고 10건 중 3건 이상이 언급하면 1순위 후보로 보는 기준(초기값).
 *  - TIER2_RATIO 0.10: 공고 10건 중 1건 이상이면 2순위 후보로 보는 기준(초기값).
 *  - FALLBACK_MODE true: 근거가 아직 없는 조합은 기존 추천 순서를 유지하고 카드에 '근거 집계 중'을 표시.
 * 세 값 모두 편집 기준의 초기값이며, 근거가 쌓이면 실측 분포를 보고 조정해야 합니다.
 */
const TIER_CONFIG = __TIER_CONFIG__;

const QNET_2025 = __QNET__;
const QNET_STATS_TITLE = __QNET_TITLE__;

/* ---- 기준 상수: cert_data.json 의 constants 한 곳에서만 관리합니다 ---- */
const MIN_SAMPLE = __MIN_SAMPLE__;          /* 필기·실기 각각 이 응시자 수 미만이면 합격률 수치를 숨김 */
const SHORT_TERM_MAX_WEEKS = __SHORT_WEEKS__;  /* 준비 기간 최대 주가 이 값 이하면 '단기' */

/* ---------------------------------------------------------------
 * 1) 순위 근거 검증 (빌드 검증과 같은 규칙을 브라우저에서 한 번 더)
 *    문제가 있으면 그 항목은 순위에 쓰지 않고 콘솔에만 경고를 남깁니다.
 * ------------------------------------------------------------- */
function validateEvidence(entries, jobs, certs) {
  const errors = [];
  const slugSet = {};
  Object.keys(certs || {}).forEach(function (name) { slugSet[certs[name].slug] = name; });
  const seen = {};
  (entries || []).forEach(function (e, i) {
    const at = '근거 ' + (i + 1) + '(' + (e.jobId || '?') + ' / ' + (e.certId || '?') + ')';
    if (!jobs[e.jobId]) errors.push(at + ': 없는 jobId');
    if (!slugSet[e.certId]) errors.push(at + ': 없는 certId');
    const s = Number(e.sampleSize), r = Number(e.mentionRequired), p = Number(e.mentionPreferred);
    if (!(s >= 0)) errors.push(at + ': sampleSize 는 0 이상이어야 함');
    if (!(r >= 0) || !(p >= 0)) errors.push(at + ': mentionRequired/mentionPreferred 는 0 이상이어야 함');
    if (r + p > s) errors.push(at + ': mentionRequired+mentionPreferred 가 sampleSize 보다 큼');
    if (e.legalRequirement === true && !e.legalNote) errors.push(at + ': legalRequirement=true 인데 legalNote 없음');
    if (e.legalRequirement !== true && s === 0) errors.push(at + ': 표본도 없고 법령 근거도 아니면 근거 항목이 될 수 없음');
    if (!/^\d{4}-(0[1-9]|1[0-2])$/.test(String(e.collectedAt))) errors.push(at + ': collectedAt 형식(YYYY-MM) 오류');
    const key = e.jobId + '|' + e.certId + '|' + e.targetGroup;
    if (seen[key]) errors.push(at + ': 같은 조합 중복');
    seen[key] = 1;
  });
  return errors;
}

const RANKING_EVIDENCE_ERRORS = (function () {
  const jobs = {};
  MAJORS.forEach(function (m) { jobs[m.id] = 1; });
  const errs = validateEvidence(RANKING_EVIDENCE, jobs, CERTS);
  if (errs.length && typeof console !== 'undefined' && console.warn) {
    console.warn('[cert] 순위 근거 데이터 검증 경고', errs);
  }
  return errs;
})();

/* ---------------------------------------------------------------
 * 2) 목표 방향 → 근거 targetGroup
 *    화면의 목표에 맞는 근거를 먼저 쓰고, 없으면 'all' 근거로 대체합니다.
 *    '단기·기초 스펙'(quick)은 기업 규모와 무관하므로 'all' 근거를 씁니다.
 * ------------------------------------------------------------- */
const GOAL_TARGET_GROUP = { all: 'all', major_corp: 'large', mid_corp: 'mid', public: 'public', quick: 'all' };
const RELEVANCE_RANK = { high: 0, mid: 1, low: 2 };

let EVIDENCE_INDEX = null;
function evidenceIndex() {
  if (EVIDENCE_INDEX) return EVIDENCE_INDEX;
  const idx = {};
  RANKING_EVIDENCE.forEach(function (e) {
    const certName = CERT_SLUG_TO_NAME[e.certId];
    if (!certName) return;
    if (!idx[e.jobId]) idx[e.jobId] = {};
    if (!idx[e.jobId][certName]) idx[e.jobId][certName] = {};
    idx[e.jobId][certName][e.targetGroup] = e;
  });
  EVIDENCE_INDEX = idx;
  return idx;
}

/* 목표 방향에 맞는 근거 한 건. 없으면 null(= 근거 없음) */
function evidenceFor(jobId, certName, goal) {
  const bucket = (evidenceIndex()[jobId] || {})[certName];
  if (!bucket) return null;
  const want = GOAL_TARGET_GROUP[goal] || 'all';
  return bucket[want] || bucket.all || null;
}

/* ---------------------------------------------------------------
 * 3) 티어 판정 — 순수 함수. 합격률은 보지 않습니다.
 *    반환: { tier: 1 | 2 | 3 | 'insufficient', reason, ratio }
 *    ratio: 0~1 비율을 0.1%p 단위(소수 넷째 자리)로 반올림해 둡니다(0.29 = 29.0%).
 *           표시 문구는 정수 퍼센트(Math.round(ratio*100)%)이고, 표본이 없으면 null.
 * ------------------------------------------------------------- */
function computeTier(evidence, options) {
  options = options || {};
  const cfg = options.config || TIER_CONFIG;
  const jobName = options.jobName || '';
  if (!evidence) {
    /* 근거 자체가 없는 조합은 추측해서 올리지 않습니다. */
    return { tier: 'insufficient', reason: '표본 0건 · 참고용', ratio: null };
  }
  const sampleSize = Math.max(0, Number(evidence.sampleSize) || 0);
  const sum = Math.max(0, (Number(evidence.mentionRequired) || 0) + (Number(evidence.mentionPreferred) || 0));
  const ratio = sampleSize > 0 ? Math.round((sum / sampleSize) * 1000) / 1000 : null;

  /* 법령상 선임·배치 요건은 표본 수와 무관하게 1순위 근거로 둡니다. */
  if (evidence.legalRequirement === true) {
    return { tier: 1, reason: '법령상 선임 요건 · ' + (evidence.legalNote || '법령 조항 확인'), ratio: ratio };
  }
  /* 표본이 최소선보다 적으면 비율을 문구에 쓰지 않고 '근거 부족'으로 내립니다. */
  if (sampleSize < cfg.MIN_SAMPLE) {
    return { tier: 'insufficient', reason: '표본 ' + sampleSize + '건 · 참고용', ratio: ratio };
  }

  const pct = Math.round(ratio * 100);
  const reason = (jobName ? jobName + ' ' : '') + '공고 ' + sampleSize + '건 중 ' + sum + '건(' + pct + '%) 언급 · '
    + (evidence.collectedAt || '-') + ' 기준';
  const relevanceOk = evidence.relevance === 'high' || evidence.relevance === 'mid';
  if (ratio >= cfg.TIER1_RATIO && relevanceOk) return { tier: 1, reason: reason, ratio: ratio };
  if (evidence.relevance === 'high' || ratio >= cfg.TIER2_RATIO) return { tier: 2, reason: reason, ratio: ratio };
  return { tier: 3, reason: reason, ratio: ratio };
}

/* ---------------------------------------------------------------
 * 4) 순위 계산
 * 같은 티어 안 정렬 기준(고정)
 *   ① 언급 비율 내림차순(ratio, 근거 없는 항목은 뒤)
 *   ② 연관성 높은 순(high > mid > low)
 *   ③ 자격증명 가나다순
 *   ④ 그래도 같으면 원래 편집 순서
 * 목표가 '단기·기초 스펙'(quick)이면 티어는 그대로 두고
 *   같은 티어 안에서 준비 기간 짧은 순 → 응시자격이 열려 있는 순으로 먼저 정렬합니다.
 * 폴백 모드(FALLBACK_MODE=true)에서 근거가 없는 항목은 기존 prio 순서를 그대로 지킵니다.
 * ------------------------------------------------------------- */
function rankItems(items, jobId, goal, edu, jobName) {
  const ranked = items.map(function (it, idx) {
    const ev = evidenceFor(jobId, it.cert, goal);
    const res = computeTier(ev, { jobName: jobName });
    const fallback = !ev && TIER_CONFIG.FALLBACK_MODE === true;
    const w = prepWeeks(it.cert);
    const v = eligibilityVerdict(CERTS[it.cert], edu);
    return {
      cert: it.cert,
      note: it.note,
      rankReason: it.rankReason,
      prio: it.prio,
      idx: idx,
      evidence: ev,
      tier: res.tier,
      tierNum: fallback ? it.prio : (res.tier === 'insufficient' ? 3 : res.tier),
      reason: res.reason,
      ratio: res.ratio,
      fallback: fallback,
      hasEvidence: !!ev,
      prep: w ? w.max : 9999,
      eligible: v ? (v.ok ? 0 : 1) : 0
    };
  });

  function compare(a, b) {
    if (a.tierNum !== b.tierNum) return a.tierNum - b.tierNum;
    if (goal === 'quick') {
      if (a.prep !== b.prep) return a.prep - b.prep;
      if (a.eligible !== b.eligible) return a.eligible - b.eligible;
    }
    if (a.hasEvidence !== b.hasEvidence) return a.hasEvidence ? -1 : 1;
    if (!a.hasEvidence) return a.idx - b.idx;          /* 폴백: 기존 순서 유지 */
    const ar = a.ratio === null ? -1 : a.ratio;
    const br = b.ratio === null ? -1 : b.ratio;
    if (ar !== br) return br - ar;
    const ra = RELEVANCE_RANK[(a.evidence && a.evidence.relevance) || 'low'];
    const rb = RELEVANCE_RANK[(b.evidence && b.evidence.relevance) || 'low'];
    if (ra !== rb) return ra - rb;
    const cmp = String(a.cert).localeCompare(String(b.cert), 'ko');
    if (cmp !== 0) return cmp;
    return a.idx - b.idx;
  }

  return ranked.slice().sort(compare);
}

/* 대기업 목표 안내: 근거가 있는 자격증의 최대 언급 비율이 TIER2_RATIO 미만일 때만 한 줄 표시 */
function goalNoticeText(ranked, goal) {
  if (goal !== 'major_corp') return '';
  const ratios = ranked.filter(function (x) { return x.hasEvidence && x.ratio !== null; })
    .map(function (x) { return x.ratio; });
  if (!ratios.length) return '';
  const max = Math.max.apply(null, ratios);
  if (max >= TIER_CONFIG.TIER2_RATIO) return '';
  return '이 직군은 자격증보다 어학·직무 경험의 비중이 큰 편이에요';
}

function renderGoalNotice(ranked, goal) {
  const el = $('#certGoalNotice');
  if (!el) return;
  const text = goalNoticeText(ranked, goal);
  el.textContent = text;
  el.hidden = !text;
}

/* 카드 순위 배지
   - 근거로 계산한 항목: 1·2·3순위
   - 근거 부족: '3순위 · 참고'로 내려 표시
   - 폴백(근거 없음): 근거로 매긴 순위가 아니므로 '기존 N순위'로 표시 */
function tierBadge(item) {
  if (item.fallback) return { cls: 'badge-prio-' + item.tierNum, label: '기존 ' + item.tierNum + '순위' };
  if (item.tier === 'insufficient') return { cls: 'badge-prio-3', label: '3순위 · 참고' };
  if (item.tierNum === 1) return { cls: 'badge-prio-1', label: '1순위 핵심' };
  if (item.tierNum === 2) return { cls: 'badge-prio-2', label: '2순위 직무 스펙' };
  return { cls: 'badge-prio-3', label: '3순위 가산점·참고' };
}

/* 순위 배지 바로 아래 한 줄: 근거(또는 근거 부족·집계 중)를 글자와 아이콘으로 함께 표시 */
function evidenceLineHtml(item) {
  let chip;
  let text;
  if (item.fallback) {
    chip = '<span class="cert-ev-chip is-pending"><span aria-hidden="true">⋯</span> 근거 집계 중</span>';
    text = '기존 추천 순서 유지';
  } else if (item.tier === 'insufficient') {
    chip = '<span class="cert-ev-chip is-insufficient"><span aria-hidden="true">ⓘ</span> 근거 부족</span>';
    text = item.reason;
  } else if (item.evidence && item.evidence.legalRequirement === true) {
    chip = '<span class="cert-ev-chip is-legal"><span aria-hidden="true">§</span> 법령 요건</span>';
    text = item.reason;
  } else {
    chip = '';
    text = item.reason;
  }
  return '<p class="cert-evidence-line">' + chip + '<span class="cert-ev-text">' + text + '</span></p>';
}

/* 준비 기간 문자열('2~3개월', '2~4주', '1.5개월')을 주 단위 최소·최대로 바꾸는 순수 함수.
   'BLS 1일 · 국시 3개월'처럼 구간이 섞이거나 형식이 다르면 null을 돌려줍니다(단기로 분류하지 않음). */
function parsePrepWeeks(prep) {
  if (typeof prep !== 'string') return null;
  const s = prep.replace(/\s/g, '');
  if (!s) return null;
  const m = s.match(/^(\d+(?:\.\d+)?)(?:~(\d+(?:\.\d+)?))?(개월|주|일)$/);
  if (!m) return null;
  const toWeeks = (n, unit) => unit === '개월' ? n * 4 : (unit === '주' ? n : n / 7);
  const min = toWeeks(parseFloat(m[1]), m[3]);
  const max = toWeeks(parseFloat(m[2] || m[1]), m[3]);
  const round = n => Math.round(n * 10) / 10;
  return { min: round(min), max: round(max), unit: m[3] };
}

const PREP_WARNED = {};
/* 준비 기간을 해석하지 못하면 단기로 보지 않고 콘솔에 한 번만 남깁니다. */
function prepWeeks(certName) {
  const c = CERTS[certName];
  const w = parsePrepWeeks(c && c.prep);
  if (!w && c && !PREP_WARNED[certName]) {
    PREP_WARNED[certName] = true;
    console.warn('[cert] 준비 기간을 해석하지 못해 단기 분류에서 제외:', certName, '(', c.prep, ')');
  }
  return w;
}

/* 단기 판정: 최대 주가 SHORT_TERM_MAX_WEEKS 이하일 때만 true (카드 배지·요약 칩·단기 필터가 모두 이 함수를 씁니다) */
function isShortTerm(certName) {
  const w = prepWeeks(certName);
  return !!(w && w.max <= SHORT_TERM_MAX_WEEKS);
}

function fmtWeeks(w) {
  const f = n => (Number.isInteger(n) ? String(n) : n.toFixed(1));
  return w.min === w.max ? f(w.max) + '주' : f(w.min) + '~' + f(w.max) + '주';
}

/* 카드의 '준비 N' 배지: 같은 정규화 결과를 쓰고, 원문은 툴팁에 남깁니다. */
function prepBadge(certName) {
  const c = CERTS[certName];
  if (!c) return '';
  const w = prepWeeks(certName);
  const text = w ? '준비 ' + fmtWeeks(w) : '준비 ' + c.prep;
  return '<span class="tag" title="편집 기준 평균 준비 기간 ' + c.prep + '">' + text + '</span>';
}

/* 합격률: 필기·실기 각각 응시자 수가 MIN_SAMPLE 이상일 때만 수치를 노출합니다.
   합격률은 순위 계산에 쓰지 않고 카드 하단 '난이도 참고' 영역에만 표시합니다.
   qnet_2025 항목은 두 단계(two)와 단일 시험(single)을 모두 담습니다.
   tag·src·year 는 종목별 출처 표기입니다(없으면 2025 큐넷 통계연보). */
const SAMPLE_HIDDEN_TEXT = '응시자 적어 통계 참고 어려움';
function rateInfo(certName) {
  const q = QNET_2025[certName];
  if (!q) return null;
  const enough = n => typeof n === 'number' && n >= MIN_SAMPLE;
  const meta = {
    mode: q.mode === 'single' ? 'single' : 'two',
    year: q.year || 2025,
    tag: q.tag || '2025 큐넷',
    src: q.src || QNET_STATS_TITLE
  };
  if (meta.mode === 'single') {
    meta.single = { rate: q.p, applicants: q.pe, shown: enough(q.pe) };
    meta.final = q.f;
    return meta;
  }
  meta.p = { rate: q.p, applicants: q.pe, shown: enough(q.pe) };
  meta.s = { rate: q.s, applicants: q.se, shown: enough(q.se) };
  meta.final = q.f;
  return meta;
}

/* 합격률 태그(난이도 참고 영역에서만 사용) */
function certRateTags(certName) {
  const r = rateInfo(certName);
  if (!r) return '';
  if (r.mode === 'single') {
    if (r.single.shown) {
      return '<span class="tag" style="background:#F2F4F6;color:#333D4B" title="출처: ' + r.src + '">합격률 '
        + r.single.rate + '% · 응시 ' + r.single.applicants.toLocaleString() + '명 · ' + r.tag + '</span>';
    }
    return '<span class="tag" style="background:#FFF4E5;color:#B45309;font-weight:700" title="응시자 수가 '
      + MIN_SAMPLE + '명 미만이라 합격률을 표시하지 않습니다">' + SAMPLE_HIDDEN_TEXT + '</span>';
  }
  const tags = [];
  if (r.p.shown && r.s.shown) {
    tags.push('<span class="tag" style="background:#F2F4F6;color:#333D4B" title="출처: ' + r.src + '">필기 ' + r.p.rate + '% · 실기 ' + r.s.rate + '% · ' + r.tag + '</span>');
    return tags.join('');
  }
  const shown = [];
  if (r.p.shown) shown.push('필기 ' + r.p.rate + '%');
  if (r.s.shown) shown.push('실기 ' + r.s.rate + '%');
  if (shown.length) {
    tags.push('<span class="tag" style="background:#F2F4F6;color:#333D4B" title="출처: ' + r.src + '">' + shown.join(' · ') + ' · ' + r.tag + '</span>');
  }
  const hidden = [];
  if (!r.p.shown) hidden.push('필기');
  if (!r.s.shown) hidden.push('실기');
  tags.push('<span class="tag" style="background:#FFF4E5;color:#B45309;font-weight:700" title="응시자 수가 ' + MIN_SAMPLE + '명 미만이라 합격률을 표시하지 않습니다">' + hidden.join('·') + ' ' + SAMPLE_HIDDEN_TEXT + '</span>');
  return tags.join('');
}

/* 전국 채용공고 활용 통계 한 건(참고용) */
function nationalUsageFor(certName) {
  if (!NATIONAL_USAGE || !NATIONAL_USAGE.certs) return null;
  const c = CERTS[certName];
  if (!c || !c.slug) return null;
  for (let i = 0; i < NATIONAL_USAGE.certs.length; i++) {
    if (NATIONAL_USAGE.certs[i].certId === c.slug) return NATIONAL_USAGE.certs[i];
  }
  return null;
}

/* 카드 하단 '난이도 참고' 영역: 합격률(참고)과 난이도를 순위와 분리해 보여줍니다. */
function certDifficultyHtml(certName) {
  const c = CERTS[certName];
  if (!c) return '';
  const rate = certRateTags(certName);
  return '<div class="cert-diff">' +
    '<span class="cert-diff-label">난이도 참고</span>' +
    '<div class="cert-diff-body">' +
      '<span class="cert-diff-k">합격률(참고)</span>' +
      (rate || '<span class="cert-diff-none">통계 미확인</span>') +
      (c.difficulty ? '<span class="cert-diff-k">난이도</span><span class="cert-diff-v">' + c.difficulty + '</span>' : '') +
    '</div>' +
  '</div>';
}

/* 상세 시트의 합격률 문단 */
function certRateHtml(certName, c) {
  const r = rateInfo(certName);
  if (r) {
    const hiddenNote = '<br><span style="font-size:12.5px;color:#B45309;font-weight:700">※ 응시자 수가 ' + MIN_SAMPLE + '명 미만인 구분은 합격률을 표시하지 않습니다(응시자가 적어 통계 참고가 어려움).</span>';
    if (r.mode === 'single') {
      const line = r.single.shown
        ? r.single.rate + '% (응시 ' + r.single.applicants.toLocaleString() + '명)'
        : '응시 ' + r.single.applicants.toLocaleString() + '명 · 수치 미표시';
      return '<b>' + r.src + ' 기준</b> 단일 시험 합격률 ' + line + ' · 합격(취득) ' + r.final.toLocaleString() + '명'
        + '<br><span style="font-size:12.5px;color:var(--sub)">출처: ' + r.src + ' (' + r.tag + ').</span>'
        + (r.single.shown ? '' : hiddenNote);
    }
    const line = part => part.shown
      ? part.rate + '% (응시 ' + part.applicants.toLocaleString() + '명)'
      : '응시 ' + part.applicants.toLocaleString() + '명 · 수치 미표시';
    return '<b>' + r.src + ' 기준</b> 필기 ' + line(r.p) + ' · 실기 ' + line(r.s) + ' · ' + r.year + '년 최종 취득 ' + r.final.toLocaleString() + '명'
      + '<br><span style="font-size:12.5px;color:var(--sub)">출처: ' + r.src + ' (' + r.tag + '). 회차·지역별 난이도 차이가 있어요.</span>'
      + ((!r.p.shown || !r.s.shown) ? hiddenNote : '');
  }
  if (c.examNote) return '<b>합격률</b> ' + c.examNote;
  return '<b>합격률</b> 공식 통계 미확인 · 주관기관(' + c.issuer + ') 공지 확인';
}

/* 접수처 이름: 카드 하단 버튼 하나로만 외부에 나갑니다. */
function scheduleSiteName(c) {
  return c.scheduleSite || 'Q-Net';
}
function scheduleButtonHtml(c) {
  const href = c.scheduleUrl || c.url;
  return '<a class="apply" href="' + href + '" target="_blank" rel="noopener noreferrer" title="' + scheduleSiteName(c) + ' 공식 시험 일정">' + scheduleSiteName(c) + '에서 일정 확인</a>';
}

/* 응시료 한 줄 */
function feeText(c) {
  return c.fee ? c.fee.total.toLocaleString() + '원' : '';
}

/* 다음 접수 기간: 날짜 회차는 오늘 기준으로 지난 일정을 숨기고, 상시·매월 접수는 문구로 안내합니다. */
function todayISO() {
  const d = new Date();
  const p = n => String(n).padStart(2, '0');
  return d.getFullYear() + '-' + p(d.getMonth() + 1) + '-' + p(d.getDate());
}
function mmdd(iso) {
  return iso ? iso.slice(5, 7) + '.' + iso.slice(8, 10) : '';
}
function nextWindowText(c) {
  const nw = c.nextWindow;
  if (!nw) return '';
  if (nw.mode === 'rolling') return nw.text;
  if (!nw.end || nw.end < todayISO()) return '';
  return (nw.label ? nw.label + ' ' : '') + mmdd(nw.start) + '~' + mmdd(nw.end) + ' 접수';
}

/* 내 조건 응시 가능 여부: 3번 단계 학력·경력과 종목별 응시자격(eduRule)을 비교합니다.
   '가능'은 응시 제한이 없는 종목(open·craft)이거나, 4년제 졸업(예정)이면 전공을 보지 않는
   종목(engineer-no-major)에 한해 표시합니다. 관련학과·경력 인정이 필요한 종목은
   데이터만으로 확정할 수 없으므로 항상 '응시 요건 확인 필요'로 둡니다. */
function eligibilityVerdict(c, edu) {
  if (!edu) return null;
  const rule = c.eduRule || 'custom';
  if (rule === 'open' || rule === 'craft') {
    return { ok: true, text: '내 조건: 응시 가능 ✓', why: '응시 제한이 없는 종목이에요' };
  }
  if (rule === 'engineer-no-major') {
    if (edu === 'univ_4') return { ok: true, text: '내 조건: 응시 가능 ✓', why: '4년제 졸업(예정)이면 전공과 무관하게 응시할 수 있어요' };
    return { ok: false, text: '응시 요건 확인 필요', why: '4년제 졸업(예정) 또는 그에 준하는 경력이 필요해요' };
  }
  if (rule === 'engineer') {
    return { ok: false, text: '응시 요건 확인 필요', why: '관련학과 이수 여부를 기관 기준으로 확인해야 해요' };
  }
  if (rule === 'industrial') {
    return { ok: false, text: '응시 요건 확인 필요', why: '관련학과·수료 학년 요건을 확인해야 해요' };
  }
  return { ok: false, text: '응시 요건 확인 필요', why: '주관기관 응시자격을 직접 확인해야 해요' };
}

function verdictHtml(c, edu) {
  const v = eligibilityVerdict(c, edu);
  if (!v) return '';
  return '<p class="cert-verdict ' + (v.ok ? 'is-ok' : 'is-check') + '"><span aria-hidden="true">' + (v.ok ? '✓' : '!') + '</span><span>' + v.text + ' <span class="why">· ' + v.why + '</span></span></p>';
}

/* ---------------------------------------------------------------
 * 추천 학습 순서 (2~4단계)
 * 대상: 1순위(tier 1) 자격을 먼저 보고, 1순위가 2개 미만이면 2·3순위까지 포함합니다.
 * 정렬 규칙: ① 준비 기간이 짧은 것(최대 주 오름차순, 해석 실패는 맨 뒤)
 *            ② 응시자격이 열려 있는 것(내 조건 기준 가능 → 확인 필요)
 *            ③ 순위(tier)가 높은 것
 * 대안 자격(오픽·토익스피킹)은 앞에 나온 하나만 경로에 넣습니다.
 * '꼭', '필수' 같은 단정 표현 없이 순서만 제안합니다.
 * ------------------------------------------------------------- */
const ROADMAP_ALT_GROUPS = [['오픽(OPIc)', '토익스피킹(TOEIC Speaking)']];
function roadmapAltKey(certName) {
  for (let i = 0; i < ROADMAP_ALT_GROUPS.length; i++) {
    if (ROADMAP_ALT_GROUPS[i].indexOf(certName) >= 0) return 'alt' + i;
  }
  return '';
}

function buildRoadmap(items, edu) {
  const valid = items.filter(it => CERTS[it.cert]);
  const keyOf = (it, idx) => {
    const w = prepWeeks(it.cert);
    const v = eligibilityVerdict(CERTS[it.cert], edu);
    return { it: it, idx: idx, w: w ? w.max : 9999, ok: v ? (v.ok ? 0 : 1) : 0, tier: it.tierNum };
  };
  const sortKey = (a, b) => a.w - b.w || a.ok - b.ok || a.tier - b.tier || a.idx - b.idx;

  const pickUnique = (keyed) => {
    const used = {};
    const out = [];
    keyed.slice().sort(sortKey).forEach(x => {
      const k = roadmapAltKey(x.it.cert);
      if (k && used[k]) return;
      if (k) used[k] = true;
      out.push(x.it);
    });
    return out;
  };

  let pool = valid.filter(it => it.tierNum === 1);
  if (pool.length < 2) pool = valid;
  let steps = pickUnique(pool.map((it, i) => keyOf(it, i)));
  if (steps.length < 2) {
    steps = pickUnique(valid.map((it, i) => keyOf(it, i)));
  }
  return steps.slice(0, 4);
}

function renderRoadmap(items, edu) {
  const box = $('#certRoadmap');
  const listEl = $('#certRoadmapList');
  if (!box || !listEl) return;
  const steps = buildRoadmap(items, edu);
  if (steps.length < 2) { box.hidden = true; listEl.innerHTML = ''; return; }
  const marks = ['①', '②', '③', '④'];
  listEl.innerHTML = steps.map((it, i) => {
    const w = prepWeeks(it.cert);
    const v = eligibilityVerdict(CERTS[it.cert], edu);
    const wk = w ? fmtWeeks(w) + ' · ' + (v ? (v.ok ? '응시 가능' : '요건 확인') : '응시자격 확인') : '응시자격 확인';
    return '<li><span class="step" aria-hidden="true">' + marks[i] + '</span><span class="nm">' + it.cert + '<span class="wk">' + wk + '</span></span></li>';
  }).join('');
  box.hidden = false;
}

/* 응시료·다음 접수·난이도: 값이 있는 줄만 그립니다. */
function certFactsHtml(c, certName) {
  const rows = [];
  if (c.fee) {
    rows.push('<div class="cert-fact"><span class="k">응시료</span><span class="v">' + feeText(c) + '</span><span class="sub">' + c.fee.parts + ' · ' + c.fee.asOf + ' 확인</span></div>');
  }
  const nw = nextWindowText(c);
  if (nw) rows.push('<div class="cert-fact"><span class="k">다음 접수</span><span class="v">' + nw + '</span></div>');
  const nat = nationalUsageFor(certName);
  if (nat && NATIONAL_USAGE) {
    const pctNat = Math.round(nat.share * 1000) / 10;
    rows.push('<div class="cert-fact"><span class="k">전국 채용공고</span><span class="v">' + nat.count.toLocaleString()
      + '건 · ' + pctNat.toFixed(1) + '%</span><span class="sub">' + NATIONAL_USAGE.period + '년 고용24 공고 중 자격 요건·우대 '
      + NATIONAL_USAGE.certifiedPostings.toLocaleString() + '건 기준 · ' + NATIONAL_USAGE.publisher + '</span></div>');
  }
  return rows.length ? '<div class="cert-facts">' + rows.join('') + '</div>' : '';
}

function certKindTag(item, c) {
  if (/오픽|OPIc|토익스피킹|TOEIC/i.test(item.cert)) return '어학';
  if (/Q-Net|대한상공회의소|한국산업인력공단/.test(c.issuer) && /기사|산업기사|기능사|컴퓨터활용능력/.test(item.cert)) return '국가기술';
  return '국가공인 민간';
}

/* 편집 때 적은 '왜 N순위' 문장은 그 순위가 근거로 바뀌면 숫자가 어긋납니다.
   순위가 바뀐 항목은 문장 안의 'N순위'를 '추천'으로 바꿔 근거와 모순되지 않게 합니다. */
function neutralizeRankText(text) {
  return String(text || '').replace(/([123])순위/g, '추천');
}

function rankReasonLabel(item) {
  if (item.fallback || (item.tier !== 'insufficient' && item.tierNum === item.prio)) return '왜 ' + item.tierNum + '순위';
  return '참고';
}

function renderCertResults() {
  const head = $('#certResultHead');
  if (!certState.searched || !certState.majorId) {
    head.hidden = true;
    return;
  }
  const major = MAJORS.find(m => m.id === certState.majorId);
  const rawList = MAJOR_RECS[certState.majorId] || [];
  const sqfBox = $('#sqfInfoBox');
  if (sqfBox) {
    if (certState.sqfJob) {
      const s = certState.sqfJob;
      const tasksHtml = (s.tasks || []).map(t => '<span class="ptag">' + t + '</span>').join('');
      const qualfHtml = (s.qualfs && s.qualfs.length)
        ? '<p style="font-size:12.5px;color:var(--primary);margin-top:8px;font-weight:600">공식 요구 자격: ' + s.qualfs.join(' · ') + '</p>'
        : '';
      sqfBox.innerHTML =
        '<div style="font-size:12px;color:var(--primary);font-weight:700;margin-bottom:4px">SQF 공식 직무 정보 · ' + s.ncs + ' &gt; ' + s.fld + '</div>' +
        '<div style="font-size:16px;font-weight:800;margin-bottom:6px">' + s.job + ' <span style="font-size:12px;font-weight:500;color:var(--sub)">(세부 직무 ' + s.dutiesCount + '개)</span></div>' +
        '<p style="font-size:13px;color:var(--sub);line-height:1.5;margin-bottom:8px">' + (s.def || '국가직무능력표준(NCS/SQF) 공식 등록 직종이에요.') + '</p>' +
        '<div class="ptags">' + tasksHtml + '</div>' + qualfHtml;
      sqfBox.hidden = false;
    } else {
      sqfBox.hidden = true;
      sqfBox.innerHTML = '';
    }
  }

  /* 목표 방향: '단기' 목표는 준비 기간에서 계산한 isShortTerm() 하나로 판정합니다. */
  const goalFiltered = rawList.filter(item => {
    if (!CERTS[item.cert]) return false;
    if (certState.goal === 'all') return true;
    if (certState.goal === 'quick') return isShortTerm(item.cert);
    return item.goals.includes(certState.goal);
  });

  const jobName = certState.sqfJob ? certState.sqfJob.job : (major ? major.name : '전공');
  const ranked = rankItems(goalFiltered, certState.majorId, certState.goal, certState.edu, jobName);
  const finalList = ranked.filter(item => {
    if (certState.prioFilter === 'all') return true;
    return String(item.tierNum) === certState.prioFilter;
  });

  $('#certMajorTitle').textContent = jobName;
  $('#certCountNum').textContent = String(finalList.length);
  $('#certStatPrio1').textContent = String(ranked.filter(x => x.tierNum === 1).length);
  $('#certStatQuick').textContent = String(goalFiltered.filter(x => isShortTerm(x.cert)).length);

  const leadEl = $('#certSummaryLead');
  if (leadEl) {
    leadEl.textContent = ranked.some(x => x.fallback)
      ? '공고 근거가 있는 자격증은 근거로, 아직 근거가 없는 자격증은 기존 추천 순서로 정리했어요'
      : '공고·법령 근거로 계산한 순위 순서로 정리했어요';
  }

  renderGoalNotice(ranked, certState.goal);
  renderRoadmap(ranked, certState.edu);

  const listEl = $('#certList');
  listEl.innerHTML = '';

  if (!finalList.length) {
    listEl.innerHTML = '<div class="card" style="padding:28px 16px;text-align:center;color:var(--sub);font-size:14px">선택한 조건에 맞는 추천 자격증이 없어요. 목표나 순위 필터를 전체로 넓혀 보세요!</div>';
  } else {
    finalList.forEach(item => {
      const c = CERTS[item.cert];
      if (!c) return;
      const badge = tierBadge(item);
      const rankText = item.rankReason
        ? (item.tierNum === item.prio ? item.rankReason : neutralizeRankText(item.rankReason))
        : '';
      const reasonLabel = rankReasonLabel(item);

      const card = document.createElement('article');
      card.className = 'card policy';
      card.setAttribute('data-tier', String(item.tierNum));
      card.setAttribute('data-evidence', item.fallback ? 'pending' : (item.tier === 'insufficient' ? 'insufficient' : 'ranked'));
      card.innerHTML =
        '<div class="policy-top">' +
          '<span class="org">' + c.issuer + '</span>' +
          '<div class="policy-badges"><span class="badge ' + badge.cls + '">' + badge.label + '</span></div>' +
        '</div>' +
        evidenceLineHtml(item) +
        '<h3>' + item.cert + '</h3>' +
        '<p class="benefit">' + item.note + '</p>' +
        (rankText ? '<p class="cert-rank-reason"><b>' + reasonLabel + '</b> · ' + rankText + '</p>' : '') +
        '<div class="ptags">' +
          '<span class="tag">' + certKindTag(item, c) + '</span>' +
          (/전기기사|전기산업기사|전기공사기사|소방설비기사|산업안전기사|산업안전산업기사|건설안전기사|건축기사|토목기사|대기환경기사|수질환경기사|위험물산업기사|위험물기능사|간호사|임상병리사|방사선사|물리치료사|영양사|위생사/.test(item.cert) ? '<span class="tag" style="background:#EEF2FF;color:#3730A3;font-weight:700">법정·선임</span>' : '') +
          prepBadge(item.cert) +
        '</div>' +
        verdictHtml(c, certState.edu) +
        certFactsHtml(c, item.cert) +
        certDifficultyHtml(item.cert) +
        '<div class="policy-foot">' +
          '<button class="more" type="button">자세히 보기</button>' +
          scheduleButtonHtml(c) +
        '</div>';
      card.querySelector('.more').addEventListener('click', () => openCertModal(item.cert, item.note, item.tierNum));
      listEl.appendChild(card);
    });
  }
  head.hidden = false;
}

