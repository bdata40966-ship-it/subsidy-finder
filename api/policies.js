/* 온통청년(한국고용정보원) 청년정책API 중계 — Vercel Node.js Serverless Function
 *
  * 브라우저에서 온통청년 서버를 직접 부르면 Origin 헤더 때문에 403이 나므로
   * 이 함수가 서버에서 대신 호출해 JSON을 그대로 돌려줍니다.
    * 인증키는 서버 환경변수(YOUTHCENTER_API_KEY)에만 두고 클라이언트에는 내보내지 않습니다.
     *
      * 사용 예
       *   GET /api/policies?pageNum=1&pageSize=100
        *   GET /api/policies?pageNum=1&pageSize=100&plcyKywdNm=주거지원
         *   GET /api/policies?pageNum=1&pageSize=100&mclsfNm=취업
          */

const UPSTREAM = 'https://www.youthcenter.go.kr/go/ythip/getPlcy';
const API_KEY = process.env.YOUTHCENTER_API_KEY || 'a1980c09-f6d9-44b0-93dd-1d590b489a22';

// 업스트림으로 넘길 수 있는 파라미터만 허용합니다. (rtnType은 json 고정)
const PASS_THROUGH = ['plcyKywdNm', 'mclsfNm', 'lclsfNm', 'zipCd', 'plcyNo'];

function toInt(value, fallback, min, max) {
    const n = parseInt(value, 10);
    if (!Number.isFinite(n)) return fallback;
    return Math.min(max, Math.max(min, n));
}

function firstValue(value) {
    if (Array.isArray(value)) return value[0];
    return value;
}
module.exports = async function handler(req, res) {
    if (req.method && !['GET', 'HEAD'].includes(req.method)) {
          res.status(405).json({ resultCode: 405, resultMessage: 'GET 요청만 지원합니다.' });
          return;
    }

    const query = req.query || {};
    const params = new URLSearchParams();
    params.set('apiKeyNm', API_KEY);
    params.set('rtnType', 'json');
    params.set('pageNum', String(toInt(firstValue(query.pageNum), 1, 1, 500)));
    params.set('pageSize', String(toInt(firstValue(query.pageSize), 100, 1, 100)));

    PASS_THROUGH.forEach(function (key) {
          const value = firstValue(query[key]);
          if (value != null && String(value).trim()) params.set(key, String(value).trim());
    });
    try {
          const upstream = await fetch(UPSTREAM + '?' + params.toString(), {
                  headers: { Accept: 'application/json', 'User-Agent': 'check10.kr/1.0' },
          });
          const body = await upstream.text();

          if (!upstream.ok) {
                  res.status(502).json({
                            resultCode: 502,
                            resultMessage: '온통청년 API 응답 오류 (HTTP ' + upstream.status + ')',
                  });
                  return;
          }

          res.setHeader('Content-Type', 'application/json; charset=utf-8');
          res.setHeader('Cache-Control', 's-maxage=3600, stale-while-revalidate=86400');
          res.status(200).send(body);
    } catch (err) {
          res.status(502).json({
                  resultCode: 502,
                  resultMessage: '온통청년 API 호출에 실패했습니다: ' + (err && err.message ? err.message : '알 수 없는 오류'),
          });
    }
};
