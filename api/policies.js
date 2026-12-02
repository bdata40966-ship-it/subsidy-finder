/* 온통청년(한국고용정보원) 청년정책API 중계 — Vercel Node.js Serverless Function
 *
 * 브라우저에서 온통청년 서버를 직접 부르면 Origin 헤더 때문에 403이 나므로
 * 이 함수가 서버에서 대신 호출해 JSON을 그대로 돌려줍니다.
 * 인증키는 서버 환경변수(YOUTHCENTER_API_KEY)에만 있고 클라이언트에는 내보내지 않습니다.
 *
 * [왜 여러 페이지를 모으나]
 * 온통청년 getPlcy 응답은 최신 등록순으로 3,997건(2026-12 기준)이고, 페이지당 최대 1,000건입니다.
 * 시·도별로 나눠 보려고 zipCd(법정동 5자리)를 넘겨 봤지만 2자리 시·도 코드는 무시되고,
 * 5자리 코드도 전국 정책의 코드 목록에 일부가 빠져 있어(예: 인천 남동구 28110 → 2건)
 * 지역 필터로는 실제 지역 정책을 다 볼 수 없습니다.
 * sido / sprvsnInstCd / schoolCd / jobCd / earnCndSeCd 파라미터도 서버에서 무시됩니다.
 * 그래서 이 함수가 전체 페이지를 병렬로 모아 한 번에 내려주고(6시간 엣지 캐시),
 * 나이·지역·상태·소득·마감 필터는 화면에서 계산합니다.
 *
 * 사용 예
 *   GET /api/policies?region=충남      → 전국 정책 + 충남 정책
 *   GET /api/policies                  → 전체
 *   GET /api/policies?plcyNo=2026...   → 정책 1건 원본(상세용)
 */

const UPSTREAM = 'https://www.youthcenter.go.kr/go/ythip/getPlcy';
const API_KEY = process.env.YOUTHCENTER_API_KEY;   // 키는 환경변수에서만 읽습니다.
const PAGE_SIZE = 1000;                            // 온통청년 API 최대 허용치
const MEMORY_TTL_MS = 10 * 60 * 1000;              // 같은 인스턴스에서 재사용하는 시간

/* 지역 판별 — 응답의 zipCd는 법정동 5자리 코드를 쉼표로 이은 값입니다.
 * 앞 두 자리가 시·도 코드이고, 전국 정책은 시군구 코드를 200개 이상 달고 옵니다.
 * (2026년 행정구역 기준: 광주·전남은 코드 '12'를 함께 씁니다)
 */
const REGION_CODE_PREFIX = {
  서울: '11', 광주: '12', 전남: '12', 부산: '26', 대구: '27', 인천: '28',
  대전: '30', 울산: '31', 세종: '36', 경기: '41', 충북: '43', 충남: '44',
  경북: '47', 경남: '48', 제주: '50', 강원: '51', 전북: '52',
};
const NATIONWIDE_CODE_MIN = 200;

const memory = { at: 0, rows: null };

function firstValue(value) {
  if (Array.isArray(value)) return value[0];
  return value;
}

/** 응답 1건의 시·도 목록. 'ALL'이면 전국 정책입니다. */
function sidoOf(item) {
  const codes = String(item.zipCd || '')
    .split(',').map(function (c) { return c.trim(); }).filter(Boolean);
  if (codes.length >= NATIONWIDE_CODE_MIN) return 'ALL';
  const found = [];
  for (const name in REGION_CODE_PREFIX) {
    const prefix = REGION_CODE_PREFIX[name];
    if (codes.some(function (c) { return c.indexOf(prefix) === 0; }) && found.indexOf(name) === -1) {
      found.push(name);
    }
  }
  return found.length ? found.join(',') : 'ALL';
}

/** 신청기간 문자열 → 종료일(YYYY-MM-DD). 상시·기간 미상은 null */
function deadlineOf(period) {
  const m = String(period || '').match(/(\d{4})[-.]?(\d{2})[-.]?(\d{2})\s*[~\-]\s*(\d{4})[-.]?(\d{2})[-.]?(\d{2})/);
  if (!m) return null;
  return m[4] + '-' + m[5] + '-' + m[6];
}

/** 한국 날짜(Asia/Seoul) YYYY-MM-DD */
function kstToday() {
  const now = new Date();
  const kst = new Date(now.getTime() + 9 * 60 * 60 * 1000);
  return kst.toISOString().slice(0, 10);
}

function clip(text, max) {
  return String(text == null ? '' : text)
    .replace(/<br\s*\/?>/gi, ' ')
    .replace(/\s+/g, ' ')
    .trim()
    .slice(0, max);
}

/** 원본 1건 → 화면이 쓰는 필드만 남긴 압축본 (긴 문장은 잘라 전송량을 줄입니다) */
function project(item) {
  const sido = sidoOf(item);
  const period = String(item.aplyYmd || '').trim();
  return {
    plcyNo: item.plcyNo || '',
    plcyNm: clip(item.plcyNm, 70),
    sprvsnInstCdNm: clip(item.sprvsnInstCdNm || item.rgtrInstCdNm, 34),
    rgtrInstCdNm: clip(item.rgtrInstCdNm, 34),
    plcyExplnCn: clip(item.plcyExplnCn, 110),
    plcySprtCn: clip(item.plcySprtCn, 300),
    plcyKywdNm: clip(item.plcyKywdNm, 30),
    lclsfNm: String(item.lclsfNm || ''),
    mclsfNm: String(item.mclsfNm || ''),
    aplyYmd: period.slice(0, 30),
    bizPrdEtcCn: clip(item.bizPrdEtcCn, 16),
    sprtTrgtMinAge: String(item.sprtTrgtMinAge || ''),
    sprtTrgtMaxAge: String(item.sprtTrgtMaxAge || ''),
    sprtTrgtAgeLmtYn: String(item.sprtTrgtAgeLmtYn || ''),
    aplyUrlAddr: clip(item.aplyUrlAddr, 90),
    refUrlAddr1: clip(item.refUrlAddr1, 90),
    refUrlAddr2: clip(item.refUrlAddr2, 90),
    addAplyQlfcCndCn: clip(item.addAplyQlfcCndCn, 220),
    ptcpPrpTrgtCn: clip(item.ptcpPrpTrgtCn, 160),
    sbmsnDcmntCn: clip(item.sbmsnDcmntCn, 180),
    schoolCd: String(item.schoolCd || ''),
    jobCd: String(item.jobCd || ''),
    earnCndSeCd: String(item.earnCndSeCd || ''),
    earnMinAmt: String(item.earnMinAmt || ''),
    earnMaxAmt: String(item.earnMaxAmt || ''),
    earnEtcCn: clip(item.earnEtcCn, 60),
    _sido: sido,
    _dl: deadlineOf(period),
  };
}

async function fetchPage(pageNum) {  const params = new URLSearchParams();
  params.set('apiKeyNm', API_KEY);
  params.set('rtnType', 'json');
  params.set('pageNum', String(pageNum));
  params.set('pageSize', String(PAGE_SIZE));

  const res = await fetch(UPSTREAM + '?' + params.toString(), {
    headers: { Accept: 'application/json', 'User-Agent': 'check10.kr/1.1' },
  });
  if (!res.ok) throw new Error('온통청년 API 응답 오류 (HTTP ' + res.status + ')');

  const data = await res.json();
  if (data.resultCode && String(data.resultCode) !== '200') {
    throw new Error('온통청년 API 오류: ' + (data.resultMessage || data.resultCode));
  }
  const result = data.result || {};
  const list = result.youthPolicyList || [];
  const total = (result.pagging && result.pagging.totCount) || list.length;
  return { list: Array.isArray(list) ? list : [list], total: total };
}

/** 전체 정책을 모아 압축본 배열로 만듭니다(인스턴스 메모리 캐시). */
async function loadAllRows() {
  if (memory.rows && Date.now() - memory.at < MEMORY_TTL_MS) return { rows: memory.rows, complete: true };

  const first = await fetchPage(1);
  const total = first.total;
  const pageCount = Math.max(1, Math.ceil(total / PAGE_SIZE));

  // 온통청년 쪽이 동시 요청에 한 번씩 실패하는 경우가 있어 조금씩 시차를 두고 받습니다.
  const rest = [];
  for (let p = 2; p <= pageCount; p++) rest.push({ pageNum: p, req: fetchPage(p) });
  const settled = await Promise.all(rest.map(function (item, index) {
    return item.req.then(function (page) { return { pageNum: item.pageNum, page: page }; },
      function () { return { pageNum: item.pageNum, page: null }; });
  }));

  const pages = [{ pageNum: 1, page: first }].concat(settled);
  const missing = pages.filter(function (p) { return !p.page; }).map(function (p) { return p.pageNum; });

  // 실패한 페이지는 잠시 뒤 한 번 더 시도합니다.
  if (missing.length) {
    await new Promise(function (resolve) { setTimeout(resolve, 250); });
    for (const pageNum of missing) {
      try {
        const page = await fetchPage(pageNum);
        const slot = pages.filter(function (p) { return p.pageNum === pageNum; })[0];
        if (slot) slot.page = page;
      } catch (err) {
        console.error('[policies] page ' + pageNum + ' 재시도 실패: ' + (err && err.message));
      }
    }
  }

  let all = [];
  pages.forEach(function (p) { if (p.page && p.page.list) all = all.concat(p.page.list); });

  const seen = {};
  const rows = [];
  all.forEach(function (item) {
    if (!item || !item.plcyNm) return;
    const key = item.plcyNo || item.plcyNm;
    if (seen[key]) return;
    seen[key] = true;
    rows.push(project(item));
  });

  const complete = rows.length >= total || pages.every(function (p) { return Boolean(p.page); });
  if (complete) {
    memory.rows = rows;
    memory.at = Date.now();
  }
  return { rows: rows, complete: complete, total: total };
}

async function fetchOne(plcyNo) {
  const params = new URLSearchParams();
  params.set('apiKeyNm', API_KEY);
  params.set('rtnType', 'json');
  params.set('pageNum', '1');
  params.set('pageSize', '10');
  params.set('plcyNo', plcyNo);

  const res = await fetch(UPSTREAM + '?' + params.toString(), {
    headers: { Accept: 'application/json', 'User-Agent': 'check10.kr/1.1' },
  });
  if (!res.ok) throw new Error('온통청년 API 응답 오류 (HTTP ' + res.status + ')');
  return res.text();
}

module.exports = async function handler(req, res) {
  res.setHeader('Content-Type', 'application/json; charset=utf-8');

  if (req.method && !['GET', 'HEAD'].includes(req.method)) {
    res.status(405).send(JSON.stringify({ resultCode: 405, resultMessage: 'GET 요청만 지원합니다.' }));
    return;
  }
  if (!API_KEY) {
    res.status(500).send(JSON.stringify({
      resultCode: 500,
      resultMessage: '서버에 YOUTHCENTER_API_KEY 환경변수가 설정되어 있지 않습니다.',
    }));
    return;
  }

  const query = req.query || {};

  try {
    // 1) 정책 1건 원본 (상세 화면용)
    const plcyNo = firstValue(query.plcyNo);
    if (plcyNo) {
      const body = await fetchOne(String(plcyNo).trim());
      res.setHeader('Cache-Control', 'public, s-maxage=3600, stale-while-revalidate=86400');
      res.status(200).send(body);
      return;
    }

    // 2) 전체 목록 (필요하면 시·도로 걸러서)
    const collected = await loadAllRows();
    let rows = collected.rows;
    const total = collected.total || rows.length;

    const today = kstToday();
    const includeClosed = String(firstValue(query.includeClosed) || '') === '1';
    if (!includeClosed) {
      rows = rows.filter(function (r) { return !r._dl || r._dl >= today; });
    }

    const region = String(firstValue(query.region) || '').trim();
    if (region) {
      rows = rows.filter(function (r) {
        return r._sido === 'ALL' || r._sido.split(',').indexOf(region) !== -1;
      });
    }

    // 시·도 필터를 안 쓰는 화면을 위해 원본 전체 건수도 함께 남깁니다.
    // 일부 페이지를 못 받아온 응답은 짧게만 캐시해서 다음 요청에서 다시 채웁니다.
    res.setHeader('Cache-Control', collected.complete
      ? 'public, max-age=600, s-maxage=21600, stale-while-revalidate=86400'
      : 'public, max-age=60, s-maxage=300, stale-while-revalidate=60');
    res.status(200).send(JSON.stringify({
      resultCode: 200,
      resultMessage: '성공적으로 데이터를 가지고 왔습니다.',
      result: {
        pagging: {
          totCount: rows.length,
          sourceCount: total,
          partial: !collected.complete,
          pageNum: 1,
          pageSize: rows.length,
        },
        youthPolicyList: rows,
      },
    }));
  } catch (err) {
    res.status(502).send(JSON.stringify({
      resultCode: 502,
      resultMessage: '온통청년 API 호출에 실패했습니다: ' + (err && err.message ? err.message : '알 수 없는 오류'),
    }));
  }
};
